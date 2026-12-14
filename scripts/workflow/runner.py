"""Minimum reliable workflow runner executing the Phonics Planet product pipeline.

All stage gates independently verify persisted QA-* and APR-* records from Google Drive
rather than trusting handler-returned verdict dictionaries.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import yaml

from integrations.google_drive.drive_memory import (
    DriveMemoryClient,
    PermissionDeniedError,
    ScopedMemoryGateway,
    canonical_content_hash,
)
from scripts.governance.enforcer import GovernanceViolationError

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


class WorkflowRunner:
    """Executes workflows/end-to-end-product-pipeline.yaml with trusted principals and independent Drive gates."""

    def __init__(
        self,
        drive: DriveMemoryClient,
        pipeline_path: Path = PIPELINE_PATH,
    ):
        self.drive = drive
        self.pipeline = yaml.safe_load(pipeline_path.read_text(encoding="utf-8"))

    def _verify_stage_5_educational_qa(self, initiative_id: str) -> None:
        prod_deliverables = self.drive._find_initiative_deliverables(
            "09 - Business Deliverables/Product Specifications", initiative_id
        )
        if not prod_deliverables:
            raise PermissionDeniedError(
                f"Stage 5 QA gate failed: no persisted product specification found for {initiative_id}"
            )
        for dp, _ in prod_deliverables:
            self.drive.verify_deliverable_qa(dp, review_type="educational_qa")

    def _verify_stage_8b_gtm_claim_qa(self, initiative_id: str) -> None:
        for gtm_folder in (
            "09 - Business Deliverables/Listing Recommendations",
            "09 - Business Deliverables/Marketing Content",
        ):
            for gp, gtm_doc in self.drive._find_initiative_deliverables(gtm_folder, initiative_id):
                claims = gtm_doc.get("introduced_educational_claims") or []
                if claims:
                    self.drive.verify_deliverable_qa(gp, review_type="gtm_claim_qa")

    def _verify_stage_8c_deliverable_qa(self, initiative_id: str) -> None:
        """Verify Chief of Staff deliverable QA (separate from Educational QA) for GTM deliverables."""
        qa_paths = self.drive.transport.list_paths("09 - Business Deliverables/Quality Assurance")
        qa_records = [self.drive.transport.read_json(p) for p in qa_paths if p.endswith(".json")]
        deliv_qas = [q for q in qa_records if q.get("review_type") == "deliverable_qa"]
        for gtm_folder in (
            "09 - Business Deliverables/Listing Recommendations",
            "09 - Business Deliverables/Marketing Content",
        ):
            for _, gtm_doc in self.drive._find_initiative_deliverables(gtm_folder, initiative_id):
                gid = gtm_doc.get("id")
                matching = [q for q in deliv_qas if q.get("target_record_id") == gid]
                if not matching:
                    raise PermissionDeniedError(
                        f"Stage 8c Deliverable QA failed: no 'deliverable_qa' QA-* record targeting {gid}"
                    )
                latest = sorted(matching, key=lambda r: (r.get("updated_at", ""), r.get("id", "")))[-1]
                if latest.get("reviewer") != "agent-chief-of-staff":
                    raise PermissionDeniedError(
                        f"Deliverable QA {latest.get('id')} must be authored by 'agent-chief-of-staff'"
                    )
                if latest.get("verdict") != "pass" or latest.get("blocking_issues"):
                    raise PermissionDeniedError(
                        f"Deliverable QA blocked for {gid}: {latest.get('id')} verdict='{latest.get('verdict')}'"
                    )
                if latest.get("target_record_version") and latest.get("target_record_version") != gtm_doc.get("record_version"):
                    raise PermissionDeniedError(f"Stale Deliverable QA {latest.get('id')} for {gid}")
                if latest.get("target_content_hash") and latest.get("target_content_hash") != canonical_content_hash(gtm_doc):
                    raise PermissionDeniedError(f"Stale Deliverable QA {latest.get('id')} content hash mismatch for {gid}")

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
        auth = self.drive.enforcer.auth_authority
        cos_principal = auth.issue_principal(
            "agent-chief-of-staff",
            assigned_initiatives={initiative_id},
            now=now,
        )

        for stage_cfg in self.pipeline.get("stages", []):
            stage_id = stage_cfg["stage"]
            if stop_before_stage and stage_id == stop_before_stage:
                break

            if stage_cfg.get("conditional") and stage_id not in enabled_conditionals:
                skipped.append(stage_id)
                continue

            deps = stage_cfg.get("depends_on", [])
            missing_deps = [d for d in deps if d not in completed]
            if missing_deps:
                return PipelineRunResult(
                    initiative_id=initiative_id,
                    completed_stages=completed,
                    skipped_stages=skipped,
                    stage_outputs=outputs,
                    blocked_at=stage_id,
                    block_reason=f"Unmet dependencies: {missing_deps}",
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
                return PipelineRunResult(
                    initiative_id=initiative_id,
                    completed_stages=completed,
                    skipped_stages=skipped,
                    stage_outputs=outputs,
                    blocked_at=stage_id,
                    block_reason=f"No handler registered for stage '{stage_id}'",
                )

            ctx = self.drive.get_context(stage_principal, initiative_id=initiative_id)
            ctx["principal"] = stage_principal
            ctx["memory"] = ScopedMemoryGateway(self.drive, stage_principal)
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
                    return PipelineRunResult(
                        initiative_id=initiative_id,
                        completed_stages=completed,
                        skipped_stages=skipped,
                        stage_outputs=outputs,
                        blocked_at=stage_id,
                        block_reason="OWNER ACTION REQUIRED: Stage 10 missing verified approval_id, authorized_action, or target_path",
                    )
                try:
                    res = self.drive.enforcer.reserve_execution(
                        stage_principal,
                        action=action,
                        approval_id=approval_id,
                        target_path=target_path,
                        action_payload=action_payload,
                        now=now,
                    )
                    self.drive.enforcer.begin_execution(
                        stage_principal, approval_id, res["reservation_id"], now=now
                    )
                except GovernanceViolationError as exc:
                    return PipelineRunResult(
                        initiative_id=initiative_id,
                        completed_stages=completed,
                        skipped_stages=skipped,
                        stage_outputs=outputs,
                        blocked_at=stage_id,
                        block_reason=f"Approval gate failed at {stage_id}: {exc}",
                    )
                try:
                    result = handler(ctx, stage_cfg)
                    outcome = result.get("execution_outcome")
                    if outcome not in {"succeeded", "failed", "uncertain"}:
                        outcome = "uncertain"
                    if outcome == "succeeded" and not (result.get("external_ref") and str(result.get("external_ref")).strip()):
                        outcome = "uncertain"
                        result["error"] = result.get("error") or "Missing external_ref receipt for succeeded outcome"
                    self.drive.enforcer.record_execution_outcome(
                        stage_principal,
                        approval_id,
                        res["reservation_id"],
                        outcome,
                        external_ref=result.get("external_ref"),
                        error=result.get("error"),
                        now=now,
                    )
                    if outcome != "succeeded":
                        return PipelineRunResult(
                            initiative_id=initiative_id,
                            completed_stages=completed,
                            skipped_stages=skipped,
                            stage_outputs=outputs,
                            blocked_at=stage_id,
                            block_reason=f"Stage 10 execution ended with outcome='{outcome}'",
                        )
                except Exception as exc:
                    self.drive.enforcer.record_execution_outcome(
                        stage_principal,
                        approval_id,
                        res["reservation_id"],
                        "uncertain",
                        error=str(exc),
                        now=now,
                    )
                    return PipelineRunResult(
                        initiative_id=initiative_id,
                        completed_stages=completed,
                        skipped_stages=skipped,
                        stage_outputs=outputs,
                        blocked_at=stage_id,
                        block_reason=f"Stage 10 execution error (marked uncertain): {exc}",
                    )
            else:
                result = handler(ctx, stage_cfg)

                # Independent Drive-backed QA verification (never trust handler-returned verdict)
                if stage_id == "5_independent_educational_qa":
                    try:
                        self._verify_stage_5_educational_qa(initiative_id)
                    except (PermissionDeniedError, GovernanceViolationError) as exc:
                        return PipelineRunResult(
                            initiative_id=initiative_id,
                            completed_stages=completed,
                            skipped_stages=skipped,
                            stage_outputs=outputs,
                            blocked_at=stage_id,
                            block_reason=f"Independent QA gate failed at {stage_id}: {exc}",
                        )
                elif stage_id == "8b_gtm_educational_claim_qa":
                    try:
                        self._verify_stage_8b_gtm_claim_qa(initiative_id)
                    except (PermissionDeniedError, GovernanceViolationError) as exc:
                        return PipelineRunResult(
                            initiative_id=initiative_id,
                            completed_stages=completed,
                            skipped_stages=skipped,
                            stage_outputs=outputs,
                            blocked_at=stage_id,
                            block_reason=f"Independent GTM Claim QA gate failed at {stage_id}: {exc}",
                        )
                elif stage_id == "8c_post_draft_deliverable_qa":
                    try:
                        self._verify_stage_8c_deliverable_qa(initiative_id)
                    except (PermissionDeniedError, GovernanceViolationError) as exc:
                        return PipelineRunResult(
                            initiative_id=initiative_id,
                            completed_stages=completed,
                            skipped_stages=skipped,
                            stage_outputs=outputs,
                            blocked_at=stage_id,
                            block_reason=f"Deliverable QA gate failed at {stage_id}: {exc}",
                        )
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
                            now=now or datetime.now(timezone.utc),
                        )
                    except GovernanceViolationError as exc:
                        return PipelineRunResult(
                            initiative_id=initiative_id,
                            completed_stages=completed,
                            skipped_stages=skipped,
                            stage_outputs=outputs,
                            blocked_at=stage_id,
                            block_reason=f"Independent owner approval gate failed at {stage_id}: {exc}",
                        )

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
