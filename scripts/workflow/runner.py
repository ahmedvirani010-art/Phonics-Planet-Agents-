"""Minimum reliable workflow runner executing the Phonics Planet product pipeline.

All stage gates independently verify persisted QA-* and APR-* records from Google Drive
rather than trusting handler-returned verdict dictionaries.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from core.canonical import normalize_drive_path
from core.exceptions import SchemaValidationError
from core.workflow_engine import WorkflowEngine
from core.write_policy import missing_content
from integrations.google_drive.drive_memory import DriveMemoryClient, PermissionDeniedError
from scripts.governance.enforcer import GovernanceViolationError
from scripts.validation.schema_validator import validate_record

REPO_ROOT = Path(__file__).resolve().parents[2]
PIPELINE_PATH = REPO_ROOT / "workflows" / "end-to-end-product-pipeline.yaml"

StageHandler = Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]


@dataclass
class PipelineRunResult:
    initiative_id: str
    completed_stages: list[str]
    skipped_stages: list[str]
    stage_outputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    blocked_at: str | None = None
    block_reason: str | None = None


# Research, assessment and commercial validation inform the owner. Work from here on needs approval.
FIRST_APPROVED_STAGE = "4_product_specification"
_RECORD_FOLDERS = {"evidence": "08 - Research and Evidence", "decision": "05 - Decisions and Approvals"}
_RECORD_PREFIXES = {"evidence": "EVD", "decision": "DEC"}

_NOT_PUBLISHABLE = frozenset(
    {
        "blocked", "owner_action_required", "awaiting_approval", "completed",
        "performance_review", "cancelled", "rejected", "deferred",
    }
)


class WorkflowRunner:
    """Executes workflows/end-to-end-product-pipeline.yaml with trusted principals and independent Drive gates."""

    def __init__(
        self,
        drive: DriveMemoryClient,
        pipeline_path: Path = PIPELINE_PATH,
    ):
        self.drive = drive
        # Refuses a pipeline that is deprecated or drops a mandatory gate.
        WorkflowEngine().load_and_validate(pipeline_path)
        self.pipeline = yaml.safe_load(pipeline_path.read_text(encoding="utf-8"))

    def _verify_stage_5_educational_qa(self, initiative_id: str) -> None:
        specs, _ = self.drive.policy.split_deliverables(initiative_id)
        if not specs:
            raise PermissionDeniedError(
                f"Stage 5 QA gate failed: no persisted product specification found for {initiative_id}"
            )
        for path, _doc in specs:
            self.drive.verify_deliverable_qa(path, review_type="educational_qa")

    def _verify_stage_8b_gtm_claim_qa(self, initiative_id: str) -> None:
        for path, doc in self.drive.policy.split_deliverables(initiative_id)[1]:
            if doc.get("introduced_educational_claims"):
                self.drive.verify_deliverable_qa(path, review_type="gtm_claim_qa")

    def _verify_stage_8c_cos_deliverable_qa(self, initiative_id: str) -> None:
        for path, doc in self.drive.policy.split_deliverables(initiative_id)[1]:
            # Internal input to the commercial decision, never part of the owner packet.
            if doc.get("deliverable_type") != "opportunity_assessment":
                self.drive.verify_deliverable_qa(path, review_type="deliverable_qa")

    def _initiative(self, initiative_id: str) -> dict[str, Any] | None:
        for path in self.drive.transport.list_paths("03 - Active Initiatives"):
            if path.endswith(f"/{initiative_id}.json"):
                return self.drive.transport.read_json(path)
        return None

    def _initiative_status(self, initiative_id: str) -> str | None:
        return (self._initiative(initiative_id) or {}).get("status")

    def _needs_owner_approval(self, initiative_id: str) -> bool:
        initiative = self._initiative(initiative_id) or {}
        return initiative.get("authority_tier") == "level_3" and not self.drive.policy.may_start(
            initiative
        )

    def _saved(self, initiative_id: str, kind: str) -> list[dict[str, Any]]:
        """Every saved record of one kind that belongs to the initiative."""
        if kind in _RECORD_PREFIXES:
            transport = self.drive.transport
            found = [
                transport.read_json(p)
                for p in transport.list_paths(_RECORD_FOLDERS[kind])
                if p.endswith(".json") and f"/{_RECORD_PREFIXES[kind]}-" in p
            ]
            return [r for r in found if initiative_id in (r.get("related_records") or [])]
        deliverables = self.drive.policy.split_deliverables(initiative_id)
        return [doc for group in deliverables for _p, doc in group if doc.get("deliverable_type") == kind]

    def _missing_records(self, initiative_id: str, stage_cfg: dict[str, Any]) -> str | None:
        """Why the stage has not left behind what its contract requires, if it has not."""
        stage_id = stage_cfg["stage"]
        authors = {stage_cfg["owner"], stage_cfg.get("reviewed_by")}
        for kind in stage_cfg.get("required_records") or ():
            records = [r for r in self._saved(initiative_id, kind) if r.get("created_by") in authors]
            if not records:
                return f"{stage_id} saved no {kind} for {initiative_id}"
            for record in records:
                schema = kind if kind in _RECORD_PREFIXES else "deliverable"
                try:
                    validate_record(record, schema)
                except SchemaValidationError as exc:
                    return f"{stage_id}: {record.get('id')} is not a valid {kind}: {exc}"
                if missing := missing_content(record):
                    return f"{stage_id}: {record['id']} is missing content: {', '.join(missing)}"
            if kind == "decision" and not any(r.get("status") == "approved" for r in records):
                return f"{stage_id}: no approved decision for {initiative_id}"
        return None

    def _stopped_status(self, initiative_id: str) -> str | None:
        """The status that forbids further work, if the initiative has one."""
        status = self._initiative_status(initiative_id)
        return status if status in {"cancelled", "rejected", "deferred"} else None

    def _verify_approved_target(self, initiative_id: str, target_path: str) -> None:
        """What the owner approved must be this initiative's own content, and must have passed QA."""
        status = self._initiative_status(initiative_id)
        if status is None or status in _NOT_PUBLISHABLE:
            raise PermissionDeniedError(f"{initiative_id} is '{status}'; nothing may be published for it")
        specs, others = self.drive.policy.split_deliverables(initiative_id)
        if target_path in dict(specs):
            self.drive.verify_deliverable_qa(target_path, review_type="educational_qa")
            return
        doc = dict(others).get(target_path)
        if doc is None:
            raise PermissionDeniedError(
                f"'{target_path}' is not a deliverable of {initiative_id}"
            )
        if "introduced_educational_claims" not in doc:
            raise PermissionDeniedError(
                f"{doc['id']} does not say whether it introduces educational claims"
            )
        self.drive.verify_deliverable_qa(target_path, review_type="deliverable_qa")
        if doc["introduced_educational_claims"]:
            self.drive.verify_deliverable_qa(target_path, review_type="gtm_claim_qa")

    def _recheck_passed_gates(self, initiative_id: str, completed: list[str]) -> None:
        """A deliverable edited after its QA passed invalidates that QA."""
        gates = {
            "5_independent_educational_qa": self._verify_stage_5_educational_qa,
            "8b_gtm_educational_claim_qa": self._verify_stage_8b_gtm_claim_qa,
            "8c_cos_deliverable_qa": self._verify_stage_8c_cos_deliverable_qa,
        }
        for stage_id, verify in gates.items():
            if stage_id in completed:
                verify(initiative_id)

    def run(
        self,
        initiative_id: str,
        handlers: dict[str, StageHandler],
        conditional_stages: set[str] | None = None,
        stop_before_stage: str | None = None,
        now: datetime | None = None,
    ) -> PipelineRunResult:
        enabled_conditionals = conditional_stages or set()
        completed: list[str] = []
        skipped: list[str] = []
        outputs: dict[str, dict[str, Any]] = {}

        def blocked(stage_id: str, reason: str) -> PipelineRunResult:
            return PipelineRunResult(
                initiative_id, completed, skipped, outputs, blocked_at=stage_id, block_reason=reason
            )

        auth = self.drive.enforcer.auth_authority
        cos_principal = auth.issue_principal(
            "agent-chief-of-staff",
            assigned_initiatives={initiative_id},
            now=now,
        )

        for stage_cfg in self.pipeline.get("stages", []):
            stage_id = stage_cfg["stage"]
            stopped = self._stopped_status(initiative_id)
            if stopped:
                return blocked(stage_id, f"{initiative_id} is '{stopped}'")
            if stop_before_stage and stage_id == stop_before_stage:
                break

            if stage_cfg.get("conditional") and stage_id not in enabled_conditionals:
                skipped.append(stage_id)
                continue

            deps = stage_cfg.get("depends_on", [])
            missing_deps = [d for d in deps if d not in completed]
            if missing_deps:
                return blocked(stage_id, f"Unmet dependencies: {missing_deps}")

            try:
                self._recheck_passed_gates(initiative_id, completed)
            except (PermissionDeniedError, GovernanceViolationError) as exc:
                return blocked(stage_id, f"QA no longer valid before {stage_id}: {exc}")

            if stage_id == FIRST_APPROVED_STAGE and self._needs_owner_approval(initiative_id):
                return blocked(
                    stage_id,
                    f"OWNER ACTION REQUIRED: {initiative_id} needs a signed owner approval before work starts",
                )

            owner_agent = stage_cfg["owner"]
            stage_principal = auth.issue_principal(
                owner_agent,
                assigned_initiatives={initiative_id},
                now=now,
            )
            self.drive.enforcer.authenticate_agent(stage_principal, now=now)

            handler = handlers.get(stage_id)
            if handler is None:
                return blocked(stage_id, f"No handler registered for stage '{stage_id}'")

            ctx = self.drive.get_context(stage_principal, initiative_id=initiative_id)
            ctx["principal"] = stage_principal
            ctx["upstream_outputs"] = {
                dep: outputs[dep]
                for dep in [*deps, *stage_cfg.get("optional_depends_on", [])]
                if dep in outputs
            }

            if stage_id == "10_authorized_implementation":
                stage9 = outputs.get("9_owner_approval") or {}
                approval_id = stage9.get("approval_id")
                action = stage9.get("authorized_action")
                target_path = stage9.get("target_path")
                action_payload = stage9.get("action_payload")
                if not approval_id or not action or not target_path:
                    return blocked(stage_id, "OWNER ACTION REQUIRED: Stage 10 missing verified approval_id, authorized_action, or target_path")
                try:
                    self._verify_approved_target(initiative_id, normalize_drive_path(target_path))
                    res = self.drive.enforcer.reserve_execution(
                        stage_principal,
                        action=action,
                        approval_id=approval_id,
                        target_path=target_path,
                        action_payload=action_payload,
                        now=now,
                    )
                    self.drive.enforcer.begin_execution(
                        stage_principal,
                        approval_id,
                        res["reservation_id"],
                        action=action,
                        action_payload=action_payload,
                        now=now,
                    )
                except (PermissionDeniedError, GovernanceViolationError) as exc:
                    return blocked(stage_id, f"Approval gate failed at {stage_id}: {exc}")
                try:
                    result = handler(ctx, stage_cfg)
                    outcome = result.get("execution_outcome")
                    if outcome not in {"succeeded", "failed", "uncertain"}:
                        outcome = "uncertain"
                    self.drive.enforcer.record_execution_outcome(
                        stage_principal,
                        approval_id,
                        res["reservation_id"],
                        outcome,
                        external_ref=result.get("external_ref"),
                        verified_result=result.get("verified_result"),
                        action_payload=action_payload,
                        error=result.get("error") or ("Missing execution_outcome" if "execution_outcome" not in result else None),
                        now=now,
                    )
                    if outcome != "succeeded":
                        return blocked(stage_id, f"Stage 10 execution ended with outcome='{outcome}'")
                except Exception as exc:  # noqa: BLE001 - any failure leaves the outcome uncertain
                    self.drive.enforcer.record_execution_outcome(
                        stage_principal,
                        approval_id,
                        res["reservation_id"],
                        "uncertain",
                        error=str(exc),
                        now=now,
                    )
                    return blocked(stage_id, f"Stage 10 execution error (marked uncertain): {exc}")
            else:
                try:
                    result = handler(ctx, stage_cfg) or {}
                except Exception as exc:  # noqa: BLE001 - any failure stops the run with its reason
                    return blocked(stage_id, f"{stage_id} failed: {type(exc).__name__}: {exc}")
                problem = self._missing_records(initiative_id, stage_cfg)
                if problem:
                    return blocked(stage_id, problem)

                # Independent Drive-backed QA verification (never trust handler-returned verdict)
                if stage_id == "5_independent_educational_qa":
                    try:
                        self._verify_stage_5_educational_qa(initiative_id)
                    except (PermissionDeniedError, GovernanceViolationError) as exc:
                        return blocked(stage_id, f"Independent QA gate failed at {stage_id}: {exc}")
                elif stage_id == "8b_gtm_educational_claim_qa":
                    try:
                        self._verify_stage_8b_gtm_claim_qa(initiative_id)
                    except (PermissionDeniedError, GovernanceViolationError) as exc:
                        return blocked(stage_id, f"Independent GTM Claim QA gate failed at {stage_id}: {exc}")
                elif stage_id == "8c_cos_deliverable_qa":
                    try:
                        self._verify_stage_8c_cos_deliverable_qa(initiative_id)
                    except (PermissionDeniedError, GovernanceViolationError) as exc:
                        return blocked(stage_id, f"Chief of Staff Deliverable QA gate failed at {stage_id}: {exc}")
                elif stage_id == "9_owner_approval":
                    approval_id = result.get("approval_id")
                    action = result.get("authorized_action")
                    target_path = result.get("target_path")
                    action_payload = result.get("action_payload")
                    try:
                        self.drive.enforcer.verify_level3_approval(
                            stage_principal,
                            action=action or "",
                            approval_id=approval_id,
                            target_path=target_path,
                            action_payload=action_payload,
                            now=now or datetime.now(UTC),
                        )
                    except GovernanceViolationError as exc:
                        return blocked(stage_id, f"Independent owner approval gate failed at {stage_id}: {exc}")

            outputs[stage_id] = result
            completed.append(stage_id)
            self.drive.save_checkpoint(
                f"pipeline-{initiative_id}-{stage_id}",
                {"initiative_id": initiative_id, "stage": stage_id, "status": "completed"},
                principal=cos_principal,
            )

        return PipelineRunResult(
            initiative_id=initiative_id,
            completed_stages=completed,
            skipped_stages=skipped,
            stage_outputs=outputs,
        )
