"""Minimum reliable workflow runner executing the Phonics Planet product pipeline.

All stage gates independently verify persisted QA-* and APR-* records from Google Drive
rather than trusting handler-returned verdict dictionaries.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any

import yaml
from jsonschema import ValidationError

from core.canonical import canonical_content_hash, normalize_drive_path
from core.pipeline_profiles import pipeline_file, profile_for
from core.workflow_engine import WorkflowEngine
from core.write_policy import acceptance_mark, binds, missing_content
from integrations.google_drive.drive_memory import DriveMemoryClient, PermissionDeniedError
from scripts.governance.enforcer import GovernanceViolationError
from scripts.validation.schema_validator import validate_record

REPO_ROOT = Path(__file__).resolve().parents[2]
PIPELINE_PATH = REPO_ROOT / pipeline_file()

StageHandler = Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]


@dataclass
class PipelineRunResult:
    initiative_id: str
    completed_stages: list[str]
    skipped_stages: list[str]
    stage_outputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    blocked_at: str | None = None
    block_reason: str | None = None
    # A person must act before the run can go on. Not a failure.
    waiting_at: str | None = None
    waiting_for: str | None = None
    # The stage that must redo its work after a failed review.
    return_to: str | None = None


# Research, assessment and commercial validation inform the owner. Work from here on needs approval.
FIRST_APPROVED_STAGE = "4_product_specification"
# Resume may trust saved work up to here. Approval and implementation always run again;
# the approval reservation stops a second execution.
_NEVER_RESUMED = frozenset(
    {"9_owner_approval", "10_authorized_implementation", "11_performance_review", "11g_review_validation"}
)
# In the target these two are done once the execution ledger shows the release of the current listing.
_RELEASED = frozenset({"9_owner_approval", "10_authorized_implementation"})
# After this many failed reviews of one deliverable, the Chief of Staff or owner decides how to go on.
MAX_RETURNS = 2
OPPOSITE = "Opposite positions"
_RECORD_FOLDERS = {
    "evidence": "08 - Research and Evidence",
    "decision": "05 - Decisions and Approvals",
    "handoff": "03 - Active Initiatives",
}
_RECORD_PREFIXES = {"evidence": "EVD", "decision": "DEC", "handoff": "HOF"}
_RECORD_SCHEMAS = {"handoff": "agent-handoff"}
_APPROVALS = "05 - Decisions and Approvals/Owner Approval Queue"
_LEDGER = "05 - Decisions and Approvals/Execution Ledger"
SPECIFICATION_ACTION = "commit_product_investment"

_NOT_PUBLISHABLE = frozenset(
    {
        "blocked", "owner_action_required", "awaiting_approval", "completed",
        "performance_review", "cancelled", "rejected", "deferred",
    }
)


class WorkflowRunner:
    """Executes one pipeline file with trusted principals and independent Drive gates."""

    def __init__(
        self,
        drive: DriveMemoryClient,
        pipeline_path: Path = PIPELINE_PATH,
    ):
        self.drive = drive
        # Refuses a pipeline that is deprecated or drops a mandatory gate.
        WorkflowEngine().load_and_validate(pipeline_path)
        self.pipeline = yaml.safe_load(pipeline_path.read_text(encoding="utf-8"))
        self.profile = profile_for(self.pipeline["id"])
        if self.profile != drive.policy.profile:
            raise PermissionDeniedError(
                f"'{self.pipeline['id']}' and the write rules in force are not of the same pipeline"
            )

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

    # --- gates of the target hierarchy, each read from stored records ---

    def _verify_specifications(self, initiative_id: str, decided: bool = False) -> None:
        """The three checks of every current specification, and with ``decided`` its deviations."""
        specs = self.drive.policy.release_records(initiative_id)["specifications"]
        if not specs:
            raise PermissionDeniedError(f"No current product specification for {initiative_id}")
        for path, _doc in specs:
            if decided:
                self.drive.policy.verify_specification(path)
                continue
            for review_type in self.profile.stages["5_independent_educational_qa"].reviews:
                self.drive.verify_deliverable_qa(path, review_type=review_type)

    def _verify_specification_approval(self, initiative_id: str, now: datetime | None = None) -> None:
        """A signed owner approval of the exact specification. It must hold now, or at the release."""
        self._verify_specifications(initiative_id, decided=True)
        executed = self._execution(initiative_id)
        moment = datetime.fromisoformat(executed["reserved_at"]) if executed else now
        principal = self.drive.enforcer.auth_authority.issue_principal(self.pipeline["orchestrator"])
        transport = self.drive.transport
        for path, spec in self.drive.policy.release_records(initiative_id)["specifications"]:
            problems = []
            for apr_path in transport.list_paths(_APPROVALS):
                approval = transport.read_json(apr_path)
                if approval.get("target_record_id") != spec["id"]:
                    continue
                if approval.get("authorized_action") != SPECIFICATION_ACTION:
                    continue
                try:
                    self.drive.enforcer.verify_level3_approval(
                        principal,
                        action=SPECIFICATION_ACTION,
                        approval_id=approval["id"],
                        target_path=path,
                        now=moment or datetime.now(UTC),
                    )
                    break
                except (GovernanceViolationError, ValidationError) as exc:
                    problems.append(str(exc).splitlines()[0])
            else:
                raise PermissionDeniedError(
                    f"OWNER ACTION REQUIRED: no valid signed approval of {spec['id']} as it stands. "
                    + "; ".join(problems)
                )

    def _verify_records(self, initiative_id: str, group: str, review_type: str) -> None:
        records = self.drive.policy.release_records(initiative_id)[group]
        if not records:
            raise PermissionDeniedError(f"{initiative_id} has no current {group}")
        for path, _doc in records:
            self.drive.verify_deliverable_qa(path, review_type=review_type)

    def _verify_package(self, initiative_id: str, review_type: str) -> None:
        path = self.drive.policy.check_package(initiative_id)
        self.drive.verify_deliverable_qa(path, review_type=review_type)

    def _gates(self, now: datetime | None = None) -> dict[str, tuple[str, Callable[[str], None]]]:
        """Stage to the name of its gate and the check of its stored proof, in order."""
        if not self.profile.target:
            return {
                "5_independent_educational_qa": ("Independent QA", self._verify_stage_5_educational_qa),
                "8b_gtm_educational_claim_qa": (
                    "Independent GTM Claim QA", self._verify_stage_8b_gtm_claim_qa,
                ),
                "8c_cos_deliverable_qa": (
                    "Chief of Staff Deliverable QA", self._verify_stage_8c_cos_deliverable_qa,
                ),
            }
        return {
            "5_independent_educational_qa": ("Independent QA", self._verify_specifications),
            "5g_build_decision": ("Build decision", partial(self._verify_specifications, decided=True)),
            "5h_owner_specification_approval": (
                "Owner specification approval", partial(self._verify_specification_approval, now=now),
            ),
            "6d_final_file_qa": (
                "Final-file QA",
                partial(self._verify_records, group="manifests", review_type="final_file_qa"),
            ),
            "8b_gtm_educational_claim_qa": (
                "Independent GTM Claim QA",
                partial(self._verify_records, group="outward", review_type="gtm_claim_qa"),
            ),
            "8br_package_acceptance_qa": (
                "Package acceptance QA",
                partial(self._verify_package, review_type="release_acceptance_qa"),
            ),
            "8c_cos_deliverable_qa": (
                "Chief of Staff Deliverable QA", partial(self._verify_package, review_type="deliverable_qa"),
            ),
        }

    def _execution(self, initiative_id: str) -> dict[str, Any] | None:
        """The successful release of a listing as it stands now, from the execution ledger."""
        if not self.profile.target:
            return None
        outward = {
            doc["id"]: canonical_content_hash(doc)
            for _p, doc in self.drive.policy.release_records(initiative_id)["outward"]
        }
        for path in self.drive.transport.list_paths(_LEDGER):
            entry = self.drive.transport.read_json(path)
            target = entry.get("target_record_id")
            if (
                entry.get("state") == "succeeded"
                and target in outward
                and entry.get("target_content_hash") == outward[target]
            ):
                return entry
        return None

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
            return [
                r for r in found
                if initiative_id in (r.get("related_records") or [])
                or (kind == "handoff" and r.get("initiative_id") == initiative_id)
            ]
        deliverables = self.drive.policy.split_deliverables(initiative_id)
        return [doc for group in deliverables for _p, doc in group if doc.get("deliverable_type") == kind]

    def failed_reviews(
        self, initiative_id: str, review_type: str | None = None
    ) -> list[tuple[dict[str, Any], dict[str, Any], int]]:
        """Deliverables whose latest review did not pass them as they stand: work, review, failures."""
        transport = self.drive.transport
        reviews = [
            transport.read_json(p)
            for p in transport.list_paths("09 - Business Deliverables/Quality Assurance")
            if p.endswith(".json")
        ]
        found = []
        specs, others = self.drive.policy.split_deliverables(initiative_id)
        for _path, doc in [*specs, *others]:
            for kind in self._review_types() if review_type is None else (review_type,):
                mine = [
                    r
                    for r in reviews
                    if r.get("target_record_id") == doc.get("id") and r.get("review_type") == kind
                ]
                if not mine:
                    continue
                latest = max(mine, key=lambda r: (r.get("updated_at", ""), r.get("id", "")))
                # "blocked" says the reviewer could not decide, not that the work is wrong.
                if latest.get("verdict") not in {"pass", "blocked"} and (
                    latest.get("target_content_hash") in {None, canonical_content_hash(doc)}
                ):
                    failures = sum(1 for r in mine if r.get("verdict") not in {"pass", "blocked"})
                    found.append((doc, latest, failures))
        return found

    def _review_types(self) -> tuple[str, ...]:
        return tuple(kind for kinds in self.profile.reviews.values() for kind in kinds)

    def _redo_stages(self, doc: dict[str, Any], review_type: str) -> list[str]:
        """The stages that must run again after this review failed this record, first one first."""
        author = self.author_stage(doc)
        if self.profile.target and review_type == "gtm_claim_qa" and author != "8_marketing_preparation":
            author = "6e_listing_finalisation"
        stages = [author] if author else []
        if self.profile.target and review_type == "final_file_qa":
            stages.insert(0, "6b_product_build")  # the owner corrects the files, then a new manifest
        return stages

    def author_stage(self, doc: dict[str, Any]) -> str | None:
        """The stage that produces this kind of deliverable."""
        if str(doc.get("id", "")).startswith("SPEC-"):
            return FIRST_APPROVED_STAGE
        kind = doc.get("deliverable_type")
        kind = "listing_draft" if kind == "listing_audit" else kind
        if self.profile.target and kind == "aeo_content":
            return "7_aeo_assessment"
        for stage in self.pipeline["stages"]:
            if kind in (stage.get("required_records") or ()):
                return stage["stage"]
        return None

    def _return_stage(self, initiative_id: str, stage_id: str) -> str | None:
        """The earliest stage that must redo work after this review failed."""
        order = [s["stage"] for s in self.pipeline["stages"]]
        stages = {
            stage
            for review_type in self.profile.stages[stage_id].reviews
            for doc, _r, _n in self.failed_reviews(initiative_id, review_type)
            for stage in self._redo_stages(doc, review_type)
        }
        return min(stages, key=order.index, default=None)

    def _undecided_return(self, initiative_id: str, stage_id: str) -> str | None:
        """Why this stage may not simply try again: too many failed reviews without a decision."""
        for doc, review, failures in self.failed_reviews(initiative_id):
            if failures < MAX_RETURNS or stage_id not in self._redo_stages(doc, review["review_type"]):
                continue
            if not self._decided(initiative_id, [doc["id"]], review.get("updated_at", "")):
                return (
                    f"{doc['id']} failed review {failures} times. The Chief of Staff or owner must "
                    f"record an approved decision that names {doc['id']} before another attempt"
                )
        return None

    def _decided(self, initiative_id: str, record_ids: list[str], since: str) -> bool:
        """An approved decision, no older than ``since``, names every one of these records."""
        return any(
            d.get("status") == "approved"
            and d.get("updated_at", "") >= since
            and set(record_ids) <= set(d.get("related_records") or [])
            for d in self._saved(initiative_id, "decision")
        )

    def outdated(self, initiative_id: str) -> list[dict[str, Any]]:
        """Deliverables written from a specification that has changed since."""
        specs, others = self.drive.policy.split_deliverables(initiative_id)
        current = {doc["id"]: acceptance_mark(doc)["body_hash"] for _p, doc in specs}
        return [
            doc for _p, doc in others
            if (base := doc.get("based_on")) and current.get(base["record_id"]) != base["body_hash"]
        ]

    def positions(self, initiative_id: str, stage_id: str = "") -> dict[str, str]:
        """What each current deliverable advises. Work that this stage will redo is left out."""
        specs, others = self.drive.policy.split_deliverables(initiative_id)
        old = {doc["id"] for doc in self.outdated(initiative_id)}
        return {
            doc["id"]: doc["position"]
            for _p, doc in [*specs, *others]
            if doc.get("position") and doc["id"] not in old and self.author_stage(doc) != stage_id
        }

    def _open_conflict(self, initiative_id: str, stage_id: str) -> str | None:
        """Opposite stated positions, until a decision takes one and overrules the others by name.

        Later work that agrees with the decision needs nothing. A new objection opens it again.
        """
        stated = self.positions(initiative_id, stage_id)
        decisions = [
            d for d in self._saved(initiative_id, "decision")
            if d.get("status") == "approved" and d.get("position")
        ]
        latest = max(decisions, key=lambda d: (d.get("updated_at", ""), d["id"]), default=None)
        if latest is not None:
            if latest["position"] == "stop":
                return f"{latest['id']} decided to stop. Only a newer decision can continue"
            overruled = latest.get("overruled_positions") or {}
            open_ids = [
                i for i, said in stated.items()
                if said != latest["position"] and overruled.get(i) != said
            ]
            if not open_ids:
                return None
        elif len(set(stated.values())) < 2:
            return None
        said = ", ".join(f"{i} says {position}" for i, position in sorted(stated.items()))
        return f"{OPPOSITE}: {said}. Record an approved decision with its position"

    def _already_done(self, initiative_id: str, stage_cfg: dict[str, Any]) -> bool:
        """Saved records, not checkpoints, show that a stage is finished and still valid."""
        stage_id = stage_cfg["stage"]
        rule = self.profile.stages[stage_id]
        reviewed_later = self.profile.target and stage_id == "11_performance_review"
        if stage_id in _NEVER_RESUMED and not reviewed_later:
            return stage_id in _RELEASED and self._execution(initiative_id) is not None
        if rule.shown_by:
            stages = {s["stage"]: s for s in self.pipeline["stages"]}
            return self._already_done(initiative_id, stages[rule.shown_by])
        if stage_id in self._gates():
            try:
                self._recheck_passed_gates(initiative_id, [stage_id])
            except (PermissionDeniedError, GovernanceViolationError):
                return False
            if not stage_cfg.get("required_records"):
                return True
        if self._missing_records(initiative_id, stage_cfg):
            return False
        kinds = {*(stage_cfg.get("required_records") or ())}
        returned = any(
            r.get("status") in {"revision_requested", "rejected"}
            for kind in kinds - set(_RECORD_PREFIXES)
            for r in self._saved(initiative_id, kind)
        )
        redo = {
            stage
            for doc, review, _n in self.failed_reviews(initiative_id)
            for stage in self._redo_stages(doc, review["review_type"])
        }
        redo |= {self.author_stage(doc) for doc in self.outdated(initiative_id)}
        return not returned and stage_id not in redo

    def _missing_records(self, initiative_id: str, stage_cfg: dict[str, Any]) -> str | None:
        """Why the stage has not left behind what its contract requires, if it has not."""
        stage_id = stage_cfg["stage"]
        authors = {stage_cfg["owner"], stage_cfg.get("reviewed_by")}
        for kind in stage_cfg.get("required_records") or ():
            records = [
                r for r in self._saved(initiative_id, kind)
                if r.get("created_by") in authors
                and not (self.profile.target and r.get("status") == "archived")
            ]
            if not records:
                return f"{stage_id} saved no {kind} for {initiative_id}"
            for record in records:
                schema = _RECORD_SCHEMAS.get(kind, kind if kind in _RECORD_PREFIXES else "deliverable")
                try:
                    validate_record(record, schema)
                except ValidationError as exc:
                    return f"{stage_id}: {record.get('id')} is not a valid {kind}: {exc.message}"
                if missing := missing_content(record):
                    return f"{stage_id}: {record['id']} is missing content: {', '.join(missing)}"
            if kind == "decision" and not any(r.get("status") == "approved" for r in records):
                return f"{stage_id}: no approved decision for {initiative_id}"
            if problem := self._uncited(initiative_id, stage_id, kind, records):
                return problem
        if self.profile.target and stage_id == "8bp_package_assembly":
            try:
                self.drive.policy.check_package(initiative_id)
            except PermissionDeniedError as exc:
                return f"{stage_id}: {exc}"
        return None

    def _uncited(
        self, initiative_id: str, stage_id: str, kind: str, records: list[dict[str, Any]]
    ) -> str | None:
        """W-4: the output names each record it rests on, at its current version and hash."""
        rule = self.profile.stages[stage_id]
        if not rule.cites or kind == "handoff":
            return None
        current = [
            r for cited in rule.cites for r in self._saved(initiative_id, cited)
            if r.get("status") != "archived"
        ]
        if kind == "decision":  # several decisions of one author: one of them must fit
            records = [r for r in records if r.get("status") == "approved"]
            if any(all(binds(r, c) for c in current) for r in records):
                return None
        for record in records:
            for cited in current:
                if not binds(record, cited):
                    return (
                        f"{stage_id}: {record['id']} does not name {cited['id']} "
                        "at its current version and hash"
                    )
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
        if self.profile.target:
            self.drive.policy.check_release(initiative_id)
            if target_path not in dict(self.drive.policy.release_records(initiative_id)["outward"]):
                raise PermissionDeniedError(
                    f"'{target_path}' is not a current listing or campaign of {initiative_id}"
                )
            return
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

    def _recheck_passed_gates(
        self, initiative_id: str, completed: list[str], now: datetime | None = None
    ) -> None:
        """A deliverable edited after its QA passed invalidates that QA."""
        for stage_id, (_name, verify) in self._gates(now).items():
            if stage_id in completed:
                verify(initiative_id)

    def run(
        self,
        initiative_id: str,
        handlers: dict[str, StageHandler],
        conditional_stages: set[str] | None = None,
        stop_before_stage: str | None = None,
        now: datetime | None = None,
        resume: bool = False,
    ) -> PipelineRunResult:
        """Run the stages in order. ``resume`` skips those that saved records show are finished."""
        enabled_conditionals = conditional_stages or set()
        completed: list[str] = []
        skipped: list[str] = []
        outputs: dict[str, dict[str, Any]] = {}

        def blocked(stage_id: str, reason: str) -> PipelineRunResult:
            return_to = None
            if self.profile.stages[stage_id].reviews:
                return_to = self._return_stage(initiative_id, stage_id)
            return PipelineRunResult(
                initiative_id,
                completed,
                skipped,
                outputs,
                blocked_at=stage_id,
                block_reason=reason,
                return_to=return_to,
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
                self._recheck_passed_gates(initiative_id, completed, now)
            except (PermissionDeniedError, GovernanceViolationError) as exc:
                return blocked(stage_id, f"QA no longer valid before {stage_id}: {exc}")

            if stage_id == self.profile.first_approved and self._needs_owner_approval(initiative_id):
                return blocked(
                    stage_id,
                    f"OWNER ACTION REQUIRED: {initiative_id} needs a signed owner approval before work starts",
                )

            if resume and self._already_done(initiative_id, stage_cfg):
                outputs[stage_id] = {"resumed": True}
                completed.append(stage_id)
                continue
            undecided = self._undecided_return(initiative_id, stage_id) or self._open_conflict(
                initiative_id, stage_id
            )
            if undecided:
                return blocked(stage_id, f"DECISION REQUIRED: {undecided}")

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
            ctx["rework"] = [
                review
                for doc, review, _n in self.failed_reviews(initiative_id)
                if self.author_stage(doc) == stage_id
            ]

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
                if waiting_for := result.get("waiting_for"):
                    return PipelineRunResult(
                        initiative_id,
                        completed,
                        skipped,
                        outputs,
                        waiting_at=stage_id,
                        waiting_for=str(waiting_for),
                    )
                problem = self._missing_records(initiative_id, stage_cfg)
                if problem:
                    return blocked(stage_id, problem)

                # Independent Drive-backed QA verification (never trust handler-returned verdict)
                if stage_id in (gates := self._gates(now)):
                    gate_name, verify = gates[stage_id]
                    try:
                        verify(initiative_id)
                    except (PermissionDeniedError, GovernanceViolationError) as exc:
                        return blocked(stage_id, f"{gate_name} gate failed at {stage_id}: {exc}")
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
