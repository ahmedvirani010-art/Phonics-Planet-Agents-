"""The one set of rules for who may write which record where.

``DriveMemoryClient`` and ``MemoryService`` both call this before every record write,
so neither can be used to get around the other. Where their rules differed, the
stricter one is kept.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from core.agent_actions import ActionTable, current_table
from core.canonical import canonical_content_hash, normalize_drive_path
from core.config import REPO_ROOT
from core.exceptions import ApprovalError, PermissionDeniedError
from core.pipeline_profiles import (
    CHIEF_OF_STAFF,
    DIRECTOR,
    INDEPENDENT_QA,
    OLD_QA_TYPES,
    PROFILES,
    RELEASE_PACKAGES,
    SPEC_REVIEWS,
    SWITCH_DATE,
    Profile,
    active_profile,
)
from core.pipeline_profiles import CURRENT as CURRENT_PIPELINE
from core.pipeline_profiles import QA_SKILL as QA_AGENT

WORKING_MEMORY = "07 - Agent Working Memory"
CHECKPOINTS = f"{WORKING_MEMORY}/Checkpoints"
_TRUSTED = frozenset({"owner", CHIEF_OF_STAFF})

SPECIALIST_PROTECTED_PREFIXES: tuple[str, ...] = (
    "00 - Master Index and Context",
    "01 - Business Constitution",
    "05 - Decisions and Approvals/Decision Ledger",
    "05 - Decisions and Approvals/Owner Approval Queue",
    "05 - Decisions and Approvals/Execution Ledger",
    "10 - Governance",
    "99 - Archive",
)
# Permission-contract verbs that let the Chief of Staff write, and the subfolder each covers.
CHIEF_OF_STAFF_WRITE_VERBS: dict[str, str] = {
    "maintain_index_and_id_register": "",
    "write": "",
    "write_delegated_dec": "",
    "manage_queue": "",
    "save_checkpoint": "Checkpoints",
    "consolidate": "",
    "coordinate_qa": "",
    "maintain_delegated": "",
    "review": "",
    "archive_controlled": "",
}
# Record types each folder accepts. A folder that is not listed accepts any type.
FOLDER_SCHEMAS: dict[str, frozenset[str]] = {
    "01 - Business Constitution": frozenset({"knowledge", "decision"}),
    "02 - Shared Business Knowledge": frozenset(
        {"knowledge", "knowledge-page", "entity", "relationship", "merge-proposal"}
    ),
    "03 - Active Initiatives": frozenset(
        {"initiative", "task", "agent-handoff", "owner-instruction"}
    ),
    "04 - Episodic Memory": frozenset({"memory-update", "observation", "agent-handoff"}),
    "05 - Decisions and Approvals": frozenset({"decision", "approval", "change-proposal"}),
    "06 - Performance and Learning": frozenset(
        {"observation", "evaluation-dataset", "evaluation-report", "memory-update"}
    ),
    "08 - Research and Evidence": frozenset({"evidence"}),
    "09 - Business Deliverables": frozenset({"deliverable", "quality-review", "weekly-briefing"}),
    "11 - Staging and Review": frozenset(
        {"change-proposal", "merge-proposal", "memory-update", "promotion-proposal"}
    ),
}
# Written only by their service, which enforces its own checks.
SERVICE_OWNED_PREFIXES: tuple[str, ...] = (
    "11 - Staging and Review/Observation Promotions/",
    "05 - Decisions and Approvals/Consumed Approvals/",
    "10 - Governance/Memory-Rollout-State.json",
    "10 - Governance/Memory-Epoch.json",
)
# The record ID fixes the schema. A caller cannot pick a looser one.
SCHEMA_BY_ID_PREFIX: dict[str, str] = {
    "AEO": "deliverable",
    "APR": "approval",
    "BRIEF": "weekly-briefing",
    "CHG": "change-proposal",
    "DEC": "decision",
    "DELIV": "deliverable",
    "ENT": "entity",
    "EVD": "evidence",
    "HOF": "agent-handoff",
    "INIT": "initiative",
    "INST": "owner-instruction",
    "KB": "knowledge",
    "LIST": "deliverable",
    "MEM": "memory-update",
    "MKT": "deliverable",
    "MRG": "merge-proposal",
    "OBS": "observation",
    "PAGE": "knowledge-page",
    "PRM": "promotion-proposal",
    "QA": "quality-review",
    "REL": "relationship",
    "SPEC": "deliverable",
    "TASK": "task",
}
# Where each kind of work is stored. A role may only be asked for what it can store.
DELIVERABLE_FOLDERS: dict[str, str] = dict(PROFILES[CURRENT_PIPELINE].folders)
# The least a deliverable must contain before anyone is asked to review it.
REQUIRED_CONTENT: dict[str, tuple[str, ...]] = {
    "customer_research": ("personas", "pains", "limitations"),
    "opportunity_assessment": ("options", "recommendation", "assumptions"),
    "product_specification": ("learner", "objective", "phonics_scope", "pages", "qa_criteria"),
    "listing_audit": ("listing", "findings", "limitations"),
    "listing_draft": ("title", "description", "tags"),
    "aeo_content": ("questions",),
    "marketing_campaign": ("channel", "drafts"),
    "executive_packet": ("decision_required", "recommendation", "risks"),
    "instructional_blueprint": ("learner", "objective", "taught_patterns", "items", "originality"),
    "product_file_manifest": (),  # its files are fields of the record itself
    "performance_review": ("period", "findings", "limitations"),
}
REVIEWABLE = frozenset({"submitted_for_review", "qa_passed", "accepted"})
_CLOSED_TASK = frozenset({"completed", "cancelled"})
# An approval in one of these scopes lets owner-level work begin.
_START_SCOPES = frozenset({"draft_preparation", "product_investment"})
_TIERS = ("level_1", "level_2", "level_3")
# What changes while an approved initiative progresses. Everything else is what the owner approved.
_PROGRESS_FIELDS = frozenset(
    {"status", "approval_status", "validation_status", "authority_tier", "priority_score",
     "assigned_agents", "blockers", "related_records", "evidence_refs", "updated_at",
     "record_version", "schema_version"}
)
# What the Chief of Staff asked for. The assignee reports against it and may not change it.
_TASK_BRIEF = (
    "initiative_id", "objective", "deliverable_type", "acceptance_criteria", "dependencies",
    "reviewer", "input_refs", "exclusions", "due_date", "reason",
)
_BOOKKEEPING = frozenset({"updated_at", "record_version"})
# What the Director may change on a task one of its reports holds.
_DIRECTOR_TASK_FIELDS = _BOOKKEEPING | {
    "assigned_to", "dependencies", "due_date", "reason", "input_refs", "related_records", "status",
}
_DIRECTOR_TASK_STATUSES = frozenset({"pending", "in_progress", "blocked"})
# Work goes on in an initiative with one of these.
_RUNNING_INITIATIVE = frozenset({"approved", "in_progress", "quality_review", "performance_review"})
_HANDOFF_ANSWERS = frozenset({"accepted", "rejected", "needs_revision"})
SERVICE_OWNED_SCHEMAS = frozenset({"promotion-proposal", "rollout-state"})
# review_due only follows validation, so claiming it claims the record was validated.
_SETTLED_STATUSES = frozenset({"validated", "authoritative", "review_due"})
# An initiative in one of these has passed approval.
_APPROVED_INITIATIVE = frozenset(
    {"approved", "in_progress", "quality_review", "completed", "performance_review"}
)
_DECISION_FOLDER = "05 - Decisions and Approvals/"
_DECISION_SCHEMAS = frozenset({"decision", "approval", "change-proposal"})
_WORK_SCHEMAS = frozenset({"initiative", "task"})
_DONE_INITIATIVE = frozenset({"completed", "performance_review"})
_NON_EDUCATIONAL_TYPES = frozenset({"operations", "analytics", "technical_governance"})
CLASSIFICATION_ORDER = ("public", "internal", "restricted", "owner_only")
DELIVERABLES = "09 - Business Deliverables"
QA_REPORTS = f"{DELIVERABLES}/Quality Assurance"
_EVIDENCE = "08 - Research and Evidence"
# A quality review in one of these has been issued. From then on nobody changes it.
_ISSUED = frozenset({"completed", "remediation_required"})
# What the Chief of Staff may change while triaging an owner's instruction.
_TRIAGE_FIELDS = frozenset(
    {"status", "target_initiative_id", "related_records", "updated_at", "record_version"}
)


def _settled_values(schema_name: str, record: dict[str, Any]) -> dict[str, Any]:
    """Fields that make a record count as approved or validated."""
    found: dict[str, Any] = {}
    if record.get("approval_status") == "approved":
        found["approval_status"] = "approved"
    if record.get("validation_status") in _SETTLED_STATUSES:
        found["validation_status"] = record["validation_status"]
    if schema_name in {"decision", "approval", "change-proposal"} and record.get("status") == "approved":
        found["status"] = "approved"
    return found

def within(path: str, folder: str) -> bool:
    return path == folder or path.startswith(f"{folder}/")


@lru_cache
def load_contract(root: Path = REPO_ROOT) -> dict[str, Any]:
    text = (root / "governance" / "permission-contract.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(text)


def chief_of_staff_folders(root: Path = REPO_ROOT) -> tuple[str, ...]:
    """Folders the permission contract lets the Chief of Staff write to."""
    return tuple(
        f"{layer}/{subfolder}" if subfolder else layer
        for layer, roles in load_contract(root)["drive_layers"].items()
        for verb in roles.get("chief_of_staff", ())
        if (subfolder := CHIEF_OF_STAFF_WRITE_VERBS.get(verb)) is not None
    )


def load_agent_tools(agents_dir: Path = REPO_ROOT / "agents") -> dict[str, dict[str, Any]]:
    """Load each agent's TOOLS.yaml configuration."""
    found: dict[str, dict[str, Any]] = {}
    for path in sorted(agents_dir.glob("*/TOOLS.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if isinstance(data.get("agent_id"), str) and data["agent_id"]:
            found[data["agent_id"]] = data
    return found


def missing_content(record: Mapping[str, Any]) -> list[str]:
    """Required content fields that are absent or empty."""
    content = record.get("content") or {}
    return [f for f in REQUIRED_CONTENT.get(str(record.get("deliverable_type")), ()) if not content.get(f)]


# What accepting a deliverable changes. Everything else is the work that was reviewed.
_ACCEPTANCE_FIELDS = frozenset(
    {"status", "approval_status", "reviewed_by", "review_notes", "updated_at", "record_version",
     "accepted_version"}
)


def _body_hash(record: Mapping[str, Any]) -> str:
    return canonical_content_hash({k: v for k, v in record.items() if k not in _ACCEPTANCE_FIELDS})


def acceptance_mark(record: dict[str, Any]) -> dict[str, Any]:
    """Names the exact version being accepted, so its QA stays valid and later edits do not."""
    return {
        "record_version": record.get("record_version"),
        "content_hash": canonical_content_hash(record),
        "body_hash": _body_hash(record),
    }


def _reviewed_state(record: dict[str, Any]) -> tuple[Any, str]:
    """The version and hash a review must match."""
    mark = record.get("accepted_version")
    if record.get("status") == "accepted" and mark and mark["body_hash"] == _body_hash(record):
        return mark["record_version"], mark["content_hash"]
    return record.get("record_version"), canonical_content_hash(record)


class WritePolicy:
    """Write rules and the Educational QA gate over one Drive store."""

    def __init__(
        self,
        transport: Any,
        agent_tools: Mapping[str, Any] | None = None,
        *,
        profile: Profile | None = None,
        table: ActionTable | None = None,
        switch_date: str | None = SWITCH_DATE,
    ) -> None:
        self.transport = transport
        self.profile = profile or active_profile()
        self.table = table or current_table()
        self.switch_date = switch_date
        self.agent_tools = load_agent_tools() if agent_tools is None else agent_tools

    def check(
        self,
        agent_id: str,
        path: str,
        *,
        record: dict[str, Any] | None = None,
        existing: dict[str, Any] | None = None,
        schema_name: str | None = None,
        assigned_initiatives: Collection[str] = (),
        assigned_tasks: Collection[str] = (),
    ) -> None:
        """Raise ``PermissionDeniedError`` unless every rule allows this write."""
        if agent_id not in self.table.active:
            raise PermissionDeniedError(f"'{agent_id}' is not an active actor and may write nothing")
        path = normalize_drive_path(path)
        if schema_name is None:
            # Recovery writes name no schema. The record ID still fixes it.
            source = record or existing or {}
            schema_name = SCHEMA_BY_ID_PREFIX.get(str(source.get("id", "")).split("-")[0])
        # Before every owner exemption: this lock holds for the owner too.
        if existing is not None and record != existing:
            self._refuse_locked(path, existing)
        if agent_id != "owner":
            _check_identity(path, record, existing)
            if existing is not None and not cleared_for(agent_id, existing):
                raise PermissionDeniedError(f"'{agent_id}' is not cleared to change '{path}'")
        if self.profile.target and _answers_handoff(agent_id, record, existing):
            return
        self._check_layer(
            agent_id, path, record, existing, schema_name, assigned_initiatives, assigned_tasks
        )
        if agent_id == CHIEF_OF_STAFF and not any(
            within(path, folder) for folder in chief_of_staff_folders()
        ):
            raise PermissionDeniedError(
                f"Permission contract gives '{agent_id}' no write to '{path}'"
            )
        if record is not None and schema_name is not None:
            self._check_target_record(agent_id, path, schema_name, record, existing)
            _check_record(agent_id, path, schema_name, record, existing, self.profile, self.table)
            self._check_work(agent_id, path, schema_name, record, existing)
            # Covers creation and recovery writes too, not only a normal update.
            if (
                schema_name == "initiative"
                and record.get("status") in _DONE_INITIATIVE
                and (existing or {}).get("status") not in _DONE_INITIATIVE
            ):
                self.check_completion(str(record["id"]), record)
            accepted = FOLDER_SCHEMAS.get(path.split("/")[0])
            own_evidence = (  # P-9: QA keeps its evidence beside its verdicts
                self.profile.target
                and schema_name == "evidence"
                and agent_id == INDEPENDENT_QA
                and within(path, QA_REPORTS)
            )
            if accepted is not None and schema_name not in accepted and not own_evidence:
                raise PermissionDeniedError(f"'{path}' does not accept {schema_name} records.")

    def _check_layer(
        self,
        agent_id: str,
        path: str,
        record: dict[str, Any] | None,
        existing: dict[str, Any] | None,
        schema_name: str | None,
        assigned_initiatives: Collection[str],
        assigned_tasks: Collection[str],
    ) -> None:
        # 1. Protected Constitution & Archive
        if agent_id != "owner":
            if within(path, "01 - Business Constitution"):
                raise PermissionDeniedError(
                    "Direct write prohibited in protected layer '01 - Business Constitution'; submit CHG-* via 11 - Staging and Review."
                )
            if within(path, "99 - Archive") and agent_id != "agent-chief-of-staff":
                raise PermissionDeniedError("Only owner or Chief of Staff can write to 99 - Archive")

        # 2. Protect Execution Ledger & Audit Log from direct non-enforcer / overwrite writes
        if within(path, "05 - Decisions and Approvals/Execution Ledger") and agent_id != "owner":
            raise PermissionDeniedError("Direct writes to Execution Ledger are prohibited; use GovernanceEnforcer lifecycle APIs")
        if within(path, "10 - Governance/Audit Log"):
            if existing is not None:
                raise PermissionDeniedError(f"Audit log record at '{path}' is immutable and cannot be overwritten")
            if agent_id != "owner":
                raise PermissionDeniedError("Direct writes to Audit Log are prohibited; use GovernanceEnforcer")

        # 3. Protect Owner Approval Queue from agent self-approval or forgery
        if (
            schema_name == "approval"
            or within(path, "05 - Decisions and Approvals/Owner Approval Queue")
        ) and agent_id != "owner":
            claims_owner = record is not None and record.get("approved_by") == "owner"
            if record is None or record.get("status") != "pending" or claims_owner:
                raise PermissionDeniedError(
                    "Only 'owner' may create or update approved APR-* records; agents may only queue 'pending' requests."
                )

        # 4. Protect Decision Ledger reserved decisions
        if (
            (
                schema_name == "decision"
                or within(path, "05 - Decisions and Approvals/Decision Ledger")
            )
            and agent_id == CHIEF_OF_STAFF
            and record is not None
            and record.get("approving_authority") == "owner"
            and record.get("status") == "approved"
        ):
            raise PermissionDeniedError(
                "Chief of Staff cannot mark owner-reserved decisions as approved"
            )

        # 5. Category B Knowledge vs Protected Owner Policies & Authoritative Knowledge (AUD-006)
        if within(path, "02 - Shared Business Knowledge"):
            new_val = (record or {}).get("validation_status")
            old_val = (existing or {}).get("validation_status")
            new_status = (record or {}).get("status")
            is_protected_policy = bool(
                (record or {}).get("protected_policy")
                or (existing or {}).get("protected_policy")
                or (record or {}).get("category") == "owner_policy"
                or (existing or {}).get("category") == "owner_policy"
            )
            if agent_id != "owner":
                if is_protected_policy:
                    raise PermissionDeniedError(
                        f"Only 'owner' may create, promote, modify, or archive protected owner policy at '{path}'"
                    )
                if new_val == "authoritative" or old_val == "authoritative":
                    raise PermissionDeniedError(
                        f"Only 'owner' may create, promote, modify, or archive authoritative knowledge at '{path}'"
                    )
            if agent_id not in {"owner", "agent-chief-of-staff"}:
                if new_val in {"validated", "authoritative"}:
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' cannot create or promote validated/authoritative knowledge at '{path}'"
                    )
                if old_val in {"validated", "authoritative"}:
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' cannot modify, archive, or overwrite validated/authoritative knowledge at '{path}'"
                    )
                if existing is not None and new_status in {"archived", "superseded"}:
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' cannot archive or supersede knowledge at '{path}'"
                    )

        # 6. Specialist-specific protected prefixes, TOOLS.yaml Drive scope, and resource ownership
        if agent_id not in {"owner", "agent-chief-of-staff"}:
            for prefix in SPECIALIST_PROTECTED_PREFIXES:
                if within(path, prefix):
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' is prohibited from writing to protected path '{path}'"
                    )

            # QA may only write to Quality Assurance deliverables, and the QA agent to its own notes
            if agent_id in {QA_AGENT, INDEPENDENT_QA}:
                if not (agent_id == INDEPENDENT_QA and self._own_memory(agent_id, path)) and not within(path, "09 - Business Deliverables/Quality Assurance"):
                    raise PermissionDeniedError(
                        f"QA skill may only write under '09 - Business Deliverables/Quality Assurance', not '{path}'"
                    )
            else:
                # Enforce TOOLS.yaml authorized Drive scopes (plus 11 - Staging and Review for change proposals & checkpoints)
                allowed_scopes = self._specialist_allowed_scopes(agent_id)
                staging_ok = schema_name == "change-proposal" and within(path, "11 - Staging and Review")
                checkpoint_ok = within(path, "07 - Agent Working Memory/Checkpoints")
                scope_ok = any(within(path, sc) for sc in allowed_scopes)
                if not staging_ok and not checkpoint_ok and not scope_ok:
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' is not authorized by TOOLS.yaml scope to write to '{path}'"
                    )

                # Enforce ownership & assigned-task restrictions on 03 - Active Initiatives
                if within(path, "03 - Active Initiatives"):
                    if schema_name == "task" or (existing and str(existing.get("id", "")).startswith("TASK-")):
                        if agent_id == DIRECTOR and (existing or {}).get("assigned_to") != DIRECTOR:
                            self._check_director_task(record, existing)
                            return
                        if existing is None:
                            raise PermissionDeniedError(
                                f"Specialist '{agent_id}' cannot create new TASK-* records; task delegation belongs to Chief of Staff"
                            )
                        if existing.get("assigned_to") != agent_id:
                            raise PermissionDeniedError(
                                f"Resource ownership violation: '{agent_id}' cannot modify {existing.get('id')} "
                                f"assigned to '{existing.get('assigned_to')}'"
                            )
                        if record is not None and record.get("assigned_to") != agent_id:
                            raise PermissionDeniedError(
                                f"Specialist '{agent_id}' cannot reassign task ownership"
                            )
                        if assigned_tasks and existing.get("id") not in assigned_tasks:
                            raise PermissionDeniedError(
                                f"Session scope violation: {existing.get('id')} is not in assigned_tasks"
                            )
                    elif schema_name == "initiative" or (existing and str(existing.get("id", "")).startswith("INIT-")):
                        if existing is None:
                            raise PermissionDeniedError(
                                f"Specialist '{agent_id}' cannot create new INIT-* records"
                            )
                        if self.profile.target:
                            raise PermissionDeniedError(
                                f"'{agent_id}' cannot change {existing.get('id')}; only the owner or "
                                "Chief of Staff changes an initiative"
                            )
                        init_id = existing.get("id", "")
                        assigned_agents = set(existing.get("assigned_agents") or [])
                        has_assignment = (
                            init_id in assigned_initiatives
                            or agent_id in assigned_agents
                            or self._has_assigned_task_for_initiative(agent_id, init_id)
                        )
                        if not has_assignment:
                            raise PermissionDeniedError(
                                f"Assigned-initiative violation: '{agent_id}' is not assigned to initiative '{init_id}'"
                            )
                    elif (
                        schema_name == "agent-handoff"
                        and record is not None
                        and record.get("from_agent") != agent_id
                    ):
                        raise PermissionDeniedError(
                            f"Specialist '{agent_id}' cannot forge a handoff from '{record.get('from_agent')}'"
                        )

                # Enforce deliverable ownership on updates under 09 - Business Deliverables
                if within(path, "09 - Business Deliverables") and existing is not None:
                    owner_id = existing.get("created_by") or existing.get("owner")
                    if owner_id != agent_id:
                        raise PermissionDeniedError(
                            f"Deliverable ownership violation: '{agent_id}' cannot overwrite deliverable owned by '{owner_id}'"
                        )

    def _own_memory(self, agent_id: str, path: str) -> bool:
        folder = self.table.rows.get(agent_id, {}).get("working_memory")
        return within(path, CHECKPOINTS) or bool(folder and within(path, f"{WORKING_MEMORY}/{folder}"))

    def _initiative(self, initiative_id: Any) -> dict[str, Any] | None:
        for path in self.transport.list_paths("03 - Active Initiatives"):
            if path.endswith(f"/{initiative_id}.json"):
                return self.transport.read_json(path)
        return None

    def _check_director_task(
        self, record: dict[str, Any] | None, existing: dict[str, Any] | None
    ) -> None:
        """P-1: the Director assigns work to its active reports, inside an approved initiative."""
        if record is None:
            raise PermissionDeniedError("The Director cannot remove a task")
        task_id, assignee = record.get("id"), record.get("assigned_to")
        reports = self.table.reports(DIRECTOR)
        if assignee not in reports or (existing and existing.get("assigned_to") not in reports):
            raise PermissionDeniedError(
                f"{task_id}: the Director assigns only to its own active reports, not '{assignee}'"
            )
        if existing is None:
            if record.get("created_by") != DIRECTOR or record.get("status") != "pending":
                raise PermissionDeniedError(
                    f"{task_id}: a task of the Director names it as author and starts as pending"
                )
            if not record.get("deliverable_type"):
                raise PermissionDeniedError(f"{task_id} must state its deliverable_type")
        else:
            if existing.get("status") in _CLOSED_TASK | {"owner_action_required"}:
                raise PermissionDeniedError(
                    f"{task_id} is '{existing['status']}' and closed to the Director"
                )
            changed = _changed(record, existing) - _DIRECTOR_TASK_FIELDS
            if changed:
                raise PermissionDeniedError(
                    f"{task_id}: the Director may not change {', '.join(sorted(changed))}"
                )
            status = record.get("status")
            if status != existing.get("status") and status not in _DIRECTOR_TASK_STATUSES:
                raise PermissionDeniedError(f"{task_id}: the Director may not set '{status}'")
        self._check_names_readable(record, existing or {})
        initiative = self._initiative(record.get("initiative_id"))
        if initiative is None or initiative.get("status") not in _RUNNING_INITIATIVE:
            raise PermissionDeniedError(
                f"{task_id}: {record.get('initiative_id')} is missing or not approved"
            )

    def _check_validated(self, task_id: Any, initiative_id: str) -> None:
        """SIM-F03: design work starts after the decision on the current business case."""
        folder = self.profile.folders["opportunity_assessment"]
        cases = [r for _, r in self.find_initiative_deliverables(folder, initiative_id)]
        for path in self.transport.list_paths("05 - Decisions and Approvals/Decision Ledger"):
            if path.endswith(".json") and "/DEC-" in path:
                decision = self.transport.read_json(path)
                if (
                    decision.get("status") == "approved"
                    and decision.get("approving_authority") in _TRUSTED
                    and decision.get("position") != "stop"
                    and any(binds(decision, case) for case in cases)
                ):
                    return
        raise PermissionDeniedError(
            f"{task_id}: {initiative_id} has no approved decision on its current business case"
        )

    def _check_names_readable(self, record: dict[str, Any], before: dict[str, Any]) -> None:
        """N2: the Director opens for a report only what it may read itself.

        Checked when the name is written: later a task shows only its author, not who added a name.
        """
        added = set(record.get("input_refs") or ()) - set(before.get("input_refs") or ())
        if not added:
            return
        from core.review_scope import NeedToKnow, layers_in_force  # that module imports this one

        contract = load_contract()
        whole = {
            layer for layer, roles in layers_in_force(contract, True).items()
            if "read" in (roles.get("product_director") or ())
        }
        opened = NeedToKnow(self.transport, contract, table=self.table).opened(DIRECTOR)
        for name in sorted(added):
            paths = [p for p in self.transport.list_paths("") if p.endswith(f"/{name}.json")]
            if not any(p in opened or p.split("/", 1)[0] in whole for p in paths):
                raise PermissionDeniedError(
                    f"{record.get('id')}: the Director names '{name}', which it may not read"
                )

    def _check_target_record(
        self,
        agent_id: str,
        path: str,
        schema_name: str,
        record: dict[str, Any],
        existing: dict[str, Any] | None,
    ) -> None:
        """Rules of the target hierarchy that depend on what the record is."""
        if not self.profile.target or agent_id == "owner":
            return
        if schema_name == "deliverable" and within(path, DELIVERABLES):
            kind = str(record.get("deliverable_type"))
            folder = self.profile.folders.get(kind, "")
            if agent_id == CHIEF_OF_STAFF and kind == "executive_packet":
                folder = DELIVERABLE_FOLDERS[kind]
            # An old record stays where it is. A new one has one place.
            if existing is None and not within(path, folder or "-"):
                raise PermissionDeniedError(f"'{kind}' is stored in '{folder}', not '{path}'")
        elif schema_name == "agent-handoff":
            if record.get("status") != "submitted":
                raise PermissionDeniedError(f"{record.get('id')}: only its recipient answers a handoff")
            if existing is not None and existing.get("status") in {"accepted", "rejected"}:
                raise PermissionDeniedError(f"{record.get('id')} was answered. Send a new handoff")

    def _check_work(
        self,
        agent_id: str,
        path: str,
        schema_name: str,
        record: dict[str, Any],
        existing: dict[str, Any] | None,
    ) -> None:
        """Work is complete, in order, approved and safe before its status may say so."""
        before = existing or {}
        if schema_name in {"evidence", "observation"}:
            from services.content_safety import inspect_new_text  # services imports this module

            inspect_new_text(record, existing, path)
        elif schema_name == "deliverable":
            self._check_deliverable(path, record, before)
        elif schema_name == "task":
            self._check_task(agent_id, record, before)
        elif schema_name == "initiative":
            self._check_start(agent_id, record, existing)
        elif schema_name == "approval":
            self._check_start_approval(record, before)
        elif schema_name == "quality-review" and record != existing and _is_issued(record):
            self._check_verdict(record)

    # --- issued quality reviews ---

    def check_delete(self, path: str) -> None:
        """An issued review and the evidence it cites stay in the audit trail."""
        path = normalize_drive_path(path)
        if self.transport.exists(path):
            self._refuse_locked(path, self.transport.read_json(path))

    def _issued_reviews(self) -> list[dict[str, Any]]:
        """Every issued review, also one stored outside the usual folder."""
        found = (
            self.transport.read_json(p)
            for p in self.transport.list_paths(DELIVERABLES)
            if p.endswith(".json") and p.rsplit("/", 1)[-1].startswith("QA-")
        )
        return [q for q in found if _is_issued(q)]

    def _refuse_locked(self, path: str, stored: dict[str, Any]) -> None:
        if within(path, WORKING_MEMORY):
            return
        record_id = str(stored.get("id", ""))
        if record_id.startswith("QA-") and _is_issued(stored):
            raise PermissionDeniedError(
                f"{record_id} is issued and cannot change. Correct it with a new review that names it."
            )
        if record_id.startswith("EVD-"):
            for review in self._issued_reviews():
                if record_id in _cited(review):
                    raise PermissionDeniedError(
                        f"{record_id} is cited by the issued review {review['id']} and cannot change. "
                        "Add new evidence instead."
                    )

    def _check_verdict(self, record: dict[str, Any]) -> None:
        """What a review must show at the moment it is issued."""
        record_id = record.get("id")
        unbound = _cited(record) - {c["record_id"] for c in record.get("cited_evidence") or []}
        if unbound:
            raise PermissionDeniedError(
                f"{record_id} cites {', '.join(sorted(unbound))} without version and hash in cited_evidence."
            )
        self._check_cited_evidence(record)
        if self.profile.target and record.get("verdict") == "pass":
            self._check_standards(record)
        others = {q["id"]: q for q in self._issued_reviews() if q.get("id") != record_id}
        named = record.get("corrects") or []
        for qa_id in named:
            earlier = others.get(qa_id)
            if earlier is None or any(
                earlier.get(f) != record.get(f) for f in ("target_record_id", "review_type")
            ):
                raise PermissionDeniedError(
                    f"{record_id} cannot correct {qa_id}: it is not an issued review of the same work and type."
                )
        if record.get("verdict") != "pass":
            return
        failed = _open_fails(others.values(), record)
        if not failed:
            return
        silent = sorted(q["id"] for q in failed if q["id"] not in named)
        if silent:
            raise PermissionDeniedError(
                f"{record_id} passes unchanged work that failed: name {', '.join(silent)} in 'corrects'."
            )
        # The Chief of Staff's own check needs no commission from itself.
        if record.get("review_type") != "deliverable_qa":
            self._check_commission(record, failed, others.values())

    def _check_commission(
        self, record: dict[str, Any], failed: list[dict[str, Any]], others: Collection[dict[str, Any]]
    ) -> None:
        task_id = record.get("commission_task")
        if any(q.get("commission_task") == task_id for q in others if task_id):
            raise PermissionDeniedError(f"{task_id} already commissioned another review.")
        task = next((t for t in self._tasks() if task_id and t.get("id") == task_id), {})
        about = {record.get("target_record_id"), *(q["id"] for q in failed)}
        if (
            task.get("assigned_to") != self.profile.qa_actor
            or task.get("created_by") not in _TRUSTED
            or task.get("status") == "cancelled"
            or not about & set(task.get("related_records") or [])
            or any(_when(task) <= _when(q) for q in failed)
        ):
            raise PermissionDeniedError(
                f"{record.get('id')} passes unchanged work that failed. That needs a Chief of Staff task for "
                "QA, made after the fail and naming the work, in 'commission_task'."
            )

    def _check_standards(self, review: dict[str, Any]) -> None:
        """Q5: a provisional record is a claim, not a standard. Its author may be the author under review."""
        for name in sorted(n for n in review.get("evidence_refs") or [] if n.startswith("KB-")):
            held = [
                self.transport.read_json(p)
                for p in self.transport.list_paths("02 - Shared Business Knowledge")
                if p.endswith(f"/{name}.json")
            ]
            if not held or any(k.get("validation_status") not in {"validated", "authoritative"} for k in held):
                raise PermissionDeniedError(
                    f"{review.get('id')} cannot pass by {name}: it is not validated. The verdict is 'blocked'."
                )

    def _check_cited_evidence(self, review: dict[str, Any]) -> None:
        folders = (_EVIDENCE, QA_REPORTS) if self.profile.target else (_EVIDENCE,)
        for cited in review.get("cited_evidence") or []:
            stored = [
                self.transport.read_json(p)
                for folder in folders
                for p in self.transport.list_paths(folder)
                if p.endswith(f"/{cited['record_id']}.json")
            ]
            if len(stored) != 1 or (
                stored[0].get("record_version"), canonical_content_hash(stored[0])
            ) != (cited["record_version"], cited["content_hash"]):
                raise PermissionDeniedError(
                    f"{review.get('id')} cites {cited['record_id']} v{cited['record_version']}, "
                    "which is missing or has changed."
                )

    def _check_deliverable(self, path: str, record: dict[str, Any], before: dict[str, Any]) -> None:
        status, was = record.get("status"), before.get("status")
        if status in REVIEWABLE and status != was and (missing := missing_content(record)):
            raise PermissionDeniedError(f"{record['id']} is missing content: {', '.join(missing)}")
        if (
            self.profile.target
            and within(path, RELEASE_PACKAGES)
            and status in REVIEWABLE
            and not record.get("bound_refs")
        ):
            raise PermissionDeniedError(f"{record['id']} must list its records in bound_refs")
        if status != "accepted":
            if "accepted_version" in record:
                raise PermissionDeniedError("Only an accepted deliverable carries accepted_version.")
            return
        if was == "accepted":
            if _body_hash(record) != _body_hash(before) or (
                record.get("accepted_version") != before.get("accepted_version")
            ):
                raise PermissionDeniedError(
                    "Changed content loses its review: set it to draft or submitted_for_review "
                    "without reviewed_by."
                )
            return
        if was not in {"submitted_for_review", "qa_passed"}:
            raise PermissionDeniedError(
                f"{record['id']} is '{was}'; only submitted_for_review work can be accepted"
            )
        if record.get("accepted_version") != acceptance_mark(before) or (
            _body_hash(record) != _body_hash(before)
        ):
            raise PermissionDeniedError("accepted_version must name the exact version under review.")
        if record.get("deliverable_type") == "product_specification":
            self.verify_specification(path)

    def _tasks(self) -> list[dict[str, Any]]:
        return [
            self.transport.read_json(p)
            for p in self.transport.list_paths("03 - Active Initiatives")
            if "/TASK-" in p and p.endswith(".json")
        ]

    def _check_task(self, agent_id: str, record: dict[str, Any], before: dict[str, Any]) -> None:
        task_id, status, was = record.get("id"), record.get("status"), before.get("status")
        assignee = str(record.get("assigned_to"))
        if assignee != before.get("assigned_to") and assignee not in self.table.active:
            raise PermissionDeniedError(f"{task_id}: '{assignee}' is not active and takes no work")
        if self.profile.target and agent_id == CHIEF_OF_STAFF:
            self._check_fallback(record, before)
        design_work = not before and record.get("deliverable_type") == "instructional_blueprint"
        if self.profile.target and agent_id != "owner" and design_work:
            self._check_validated(task_id, str(record.get("initiative_id")))
        if before and agent_id not in _TRUSTED and (
            agent_id != DIRECTOR or before.get("assigned_to") == DIRECTOR
        ):
            changed = [f for f in _TASK_BRIEF if record.get(f) != before.get(f)]
            if changed:
                raise PermissionDeniedError(
                    f"{task_id}: only the Chief of Staff may change {', '.join(changed)}"
                )
        kind = record.get("deliverable_type")
        if kind and (kind, assignee) != (before.get("deliverable_type"), before.get("assigned_to")):
            folder = self.profile.folders.get(kind, "")
            fits = assignee in _TRUSTED or (
                kind == "quality_review"
                if assignee == self.profile.qa_actor
                else any(within(folder, s) for s in self._specialist_allowed_scopes(assignee))
            )
            if not fits:
                raise PermissionDeniedError(f"{task_id}: '{kind}' is outside the role of '{assignee}'")
        if not before:
            same = _task_scope(record)
            for other in self._tasks():
                if (
                    other.get("id") != task_id
                    and other.get("status") not in _CLOSED_TASK
                    and _task_scope(other) == same
                ):
                    raise PermissionDeniedError(f"{task_id} duplicates {other.get('id')}")
        if status in {"in_progress", "quality_review", "completed"} and status != was:
            done = {t.get("id") for t in self._tasks() if t.get("status") == "completed"}
            waiting = [d for d in record.get("dependencies") or [] if d not in done]
            if waiting:
                raise PermissionDeniedError(f"{task_id} waits for {', '.join(waiting)}")
        if status == "completed" and was != "completed" and agent_id != "owner":
            if agent_id != CHIEF_OF_STAFF:
                raise PermissionDeniedError(
                    f"{task_id}: only the Chief of Staff completes a task; set it to quality_review"
                )
            named = {
                str(ref).rsplit("/", 1)[-1].removesuffix(".json")
                for key in ("deliverables", "evidence_refs", "related_records")
                for ref in record.get(key) or []
            }
            work = (
                p
                for folder in _WORK_FOLDERS
                for p in self.transport.list_paths(folder)
                if p.endswith(".json") and p.rsplit("/", 1)[-1].removesuffix(".json") in named
            )
            if not any(
                "/TASK-" not in p
                and "/INIT-" not in p
                and self._belongs(self.transport.read_json(p), str(record.get("initiative_id")))
                for p in work
            ):
                raise PermissionDeniedError(
                    f"{task_id} names no saved work for {record.get('initiative_id')}, "
                    "so it cannot be completed"
                )

    def _check_fallback(self, record: dict[str, Any], before: dict[str, Any]) -> None:
        """P-8: past its own reports, the Chief of Staff assigns only to a report's report, with a reason."""
        assignee = record.get("assigned_to")
        reports = self.table.reports(CHIEF_OF_STAFF)
        if assignee == before.get("assigned_to") or assignee in reports | _TRUSTED:
            return
        if self.table.reports_to.get(str(assignee)) not in reports:
            raise PermissionDeniedError(f"{record.get('id')}: '{assignee}' takes no work from the Chief of Staff")
        if not record.get("reason") or record.get("reason") == before.get("reason"):
            raise PermissionDeniedError(
                f"{record.get('id')}: going past the Director needs a reason in the task"
            )

    def _belongs(self, work: dict[str, Any], initiative_id: str) -> bool:
        """The work names the initiative, or reviews a deliverable that does."""
        if initiative_id in _initiative_links(work):
            return True
        target = work.get("target_record_id")
        return bool(target) and any(
            doc.get("id") == target
            for _p, doc in self.find_initiative_deliverables(DELIVERABLES, initiative_id)
        )

    def _check_start(
        self, agent_id: str, record: dict[str, Any], existing: dict[str, Any] | None
    ) -> None:
        before = existing or {}
        tiers = [t for t in (before.get("authority_tier"), record.get("authority_tier")) if t in _TIERS]
        if agent_id != "owner" and len(tiers) == 2 and _TIERS.index(tiers[1]) < _TIERS.index(tiers[0]):
            raise PermissionDeniedError("Only the owner may lower the authority tier of an initiative.")
        starts = record.get("status") in _APPROVED_INITIATIVE and (
            before.get("status") not in _APPROVED_INITIATIVE or tiers[:1] != ["level_3"]
        )
        if record.get("authority_tier") == "level_3" and starts and not self._approved_to_start(existing):
            raise PermissionDeniedError(
                f"{record.get('id')} needs a signed owner approval before work starts"
            )
        if (
            agent_id != "owner"
            and existing is not None
            and "level_3" in tiers
            and _scope(record) != _scope(existing)
            and (existing.get("status") in _APPROVED_INITIATIVE or self._approved_to_start(existing))
        ):
            raise PermissionDeniedError(
                f"{record.get('id')}: this would change what the owner approved. Ask for a new approval"
            )

    def _check_start_approval(self, record: dict[str, Any], before: dict[str, Any]) -> None:
        """An initiative that changed after approval was requested needs a new request."""
        target = str(record.get("target_record_id"))
        if (
            record.get("status") != "approved"
            or before.get("status") == "approved"
            or record.get("scope") not in _START_SCOPES
            or not target.startswith("INIT-")
        ):
            return
        for path in self.transport.list_paths("03 - Active Initiatives"):
            if path.endswith(f"/{target}.json"):
                held = self.transport.read_json(path)
                if (
                    record.get("target_record_version") == held.get("record_version")
                    and record.get("target_content_hash") == canonical_content_hash(held)
                ):
                    return
        raise PermissionDeniedError(
            f"{target} is not the version this approval names. Ask for a new approval"
        )

    def may_start(self, initiative: dict[str, Any]) -> bool:
        """Owner-level work may proceed: it already passed this check, or an approval is live."""
        return initiative.get("status") in _APPROVED_INITIATIVE or self._approved_to_start(initiative)

    def _approved_to_start(self, initiative: dict[str, Any] | None) -> bool:
        """A live, signed owner approval of this initiative, for this or an earlier version.

        An earlier version is enough because ``_check_start`` keeps what was approved unchanged.
        """
        if initiative is None:
            return False
        from services.approval_service import (
            require_owner_signature,  # services imports this module
        )

        for path in self.transport.list_paths("05 - Decisions and Approvals/Owner Approval Queue"):
            if not path.endswith(".json"):
                continue
            apr = self.transport.read_json(path)
            version = apr.get("target_record_version")
            if (
                apr.get("target_record_id") != initiative.get("id")
                or apr.get("status") != "approved"
                or apr.get("approved_by") != "owner"
                or apr.get("scope") not in _START_SCOPES
                or not isinstance(version, int)
                or version > initiative.get("record_version", 0)
                or (
                    version == initiative.get("record_version")
                    and apr.get("target_content_hash") != canonical_content_hash(initiative)
                )
            ):
                continue
            try:
                require_owner_signature(apr)
                expires = datetime.fromisoformat(str(apr.get("expires_at")))
            except (ApprovalError, ValueError):
                continue
            if expires.tzinfo and expires > datetime.now(UTC):
                return True
        return False

    def _specialist_allowed_scopes(self, agent_id: str) -> list[str]:
        tools_cfg = self.agent_tools.get(agent_id, {})
        raw_scope = tools_cfg.get("authorized_tools", {}).get("google_drive", {}).get("scope", [])
        if isinstance(raw_scope, str):
            raw_scope = [raw_scope]
        return [normalize_drive_path(s) for s in raw_scope if s and s.strip("/")]

    def _has_assigned_task_for_initiative(self, agent_id: str, initiative_id: str) -> bool:
        for p in self.transport.list_paths("03 - Active Initiatives"):
            if "/TASK-" in p and p.endswith(".json"):
                task = self.transport.read_json(p)
                if task.get("initiative_id") == initiative_id and task.get("assigned_to") == agent_id:
                    return True
        return False

    def verify_deliverable_qa(
        self,
        deliverable_path: str,
        review_type: str = "educational_qa",
    ) -> dict[str, Any]:
        """Independently verify a persisted QA-* pass record against the exact persisted deliverable ID, version, and hash."""
        path = normalize_drive_path(deliverable_path)
        deliv = self.transport.read_json(path)
        deliv_id = deliv.get("id")
        deliv_version, deliv_hash = _reviewed_state(deliv)

        qa_paths = self.transport.list_paths(QA_REPORTS)
        qa_records = [self.transport.read_json(p) for p in qa_paths if p.endswith(".json")]
        matching = [
            q
            for q in qa_records
            if _is_issued(q)
            and q.get("review_type") == review_type
            and q.get("target_record_id") == deliv_id
        ]
        if not matching:
            raise PermissionDeniedError(
                f"Educational QA gate failed: no issued '{review_type}' QA-* record targeting deliverable {deliv_id}"
            )

        latest = max(matching, key=lambda r: (r.get("updated_at", ""), r.get("id", "")))
        expected_reviewer = CHIEF_OF_STAFF if review_type == "deliverable_qa" else self.profile.qa_actor
        if self._old_verdict_counts(latest):
            expected_reviewer = QA_AGENT
        if latest.get("reviewer") != expected_reviewer:
            raise PermissionDeniedError(
                f"QA {latest.get('id')} ({review_type}) must be authored by '{expected_reviewer}', not '{latest.get('reviewer')}'"
            )
        if deliv.get("created_by") == latest.get("reviewer"):
            raise PermissionDeniedError("QA self-approval prohibited")
        if latest.get("verdict") != "pass":
            raise PermissionDeniedError(
                f"Educational QA gate blocked for {deliv_id}: latest {latest.get('id')} verdict is '{latest.get('verdict')}'"
            )
        if latest.get("blocking_issues"):
            raise PermissionDeniedError(
                f"Educational QA gate rejected {latest.get('id')}: verdict='pass' has unresolved blocking_issues"
            )
        if latest.get("target_record_version") != deliv_version:
            raise PermissionDeniedError(
                f"Stale Educational QA {latest.get('id')}: reviewed {deliv_id} v{latest.get('target_record_version')}, "
                f"persisted deliverable is v{deliv_version}"
            )
        if latest.get("target_content_hash") != deliv_hash:
            raise PermissionDeniedError(
                f"Stale Educational QA {latest.get('id')}: persisted deliverable {deliv_id} content hash changed since QA"
            )
        # Dates are written by the author, so an unanswered fail counts whatever its date.
        issued = self._issued_reviews()
        answered = {
            qa_id for q in matching if q.get("verdict") == "pass" for qa_id in q.get("corrects") or []
        }
        unanswered = sorted(q["id"] for q in _open_fails(issued, latest) if q["id"] not in answered)
        if unanswered:
            raise PermissionDeniedError(
                f"Educational QA gate blocked for {deliv_id}: {', '.join(unanswered)} failed this version "
                "and no later review names it"
            )
        self._check_cited_evidence(latest)
        return latest

    def _old_verdict_counts(self, review: dict[str, Any]) -> bool:
        """G-8: a verdict of the old QA skill, of its two types, from before the switch."""
        return bool(
            self.profile.target
            and review.get("reviewer") == QA_AGENT
            and review.get("review_type") in OLD_QA_TYPES
            and self.switch_date
            and _when(review) < datetime.fromisoformat(self.switch_date)
        )

    def verify_specification(self, path: str) -> None:
        """Every check a specification needs, and in the target every deviation decided."""
        if not self.profile.target:
            self.verify_deliverable_qa(path, review_type="educational_qa")
            return
        for review_type in SPEC_REVIEWS:
            self.verify_deliverable_qa(path, review_type=review_type)
        self.check_deviations(path)

    def check_deviations(self, path: str) -> None:
        """G-3: the owner has decided each deviation the current curriculum review lists."""
        spec = self.transport.read_json(normalize_drive_path(path))
        review = self.verify_deliverable_qa(path, review_type="curriculum_alignment_qa")
        entries = review.get("ufli_deviations") or []
        if not entries:
            return
        if any(e.get("reviewer_disposition") != "accept_with_mitigation" for e in entries):
            raise PermissionDeniedError(
                f"{review['id']} lists a deviation of {spec['id']} that must be corrected first"
            )
        decided = [
            d
            for d in (
                self.transport.read_json(p)
                for p in self.transport.list_paths("05 - Decisions and Approvals/Decision Ledger")
                if p.endswith(".json") and "/DEC-" in p
            )
            if d.get("status") == "approved"
            and d.get("approving_authority") == "owner"
            and binds(d, spec)
        ]
        if any(binds(d, review) for d in decided):
            return
        earlier = {
            d["id"]: [
                e
                for q in self._issued_reviews()
                if q.get("review_type") == "curriculum_alignment_qa" and binds(d, q)
                for e in q.get("ufli_deviations") or []
            ]
            for d in decided
        }
        for entry in entries:
            known = earlier.get(str(entry.get("decision_ref")), [])
            if not any(_same_deviation(entry, e) for e in known):
                raise PermissionDeniedError(
                    f"{review['id']}: the owner has not decided the deviation at "
                    f"'{entry.get('location')}' for this version of {spec['id']}"
                )

    def release_records(self, initiative_id: str) -> dict[str, list[tuple[str, dict[str, Any]]]]:
        """The current release records of an initiative, by kind. Archived ones are left out."""
        specs, others = self.split_deliverables(initiative_id)
        live = [(p, d) for p, d in others if d.get("status") != "archived"]
        return {
            "specifications": [(p, d) for p, d in specs if d.get("status") != "archived"],
            "manifests": [
                (p, d) for p, d in live if d.get("deliverable_type") == "product_file_manifest"
            ],
            "outward": [
                (p, d) for p, d in live if str(d.get("id", "")).split("-")[0] in _OUTWARD
            ],
            "packages": [(p, d) for p, d in live if within(p, RELEASE_PACKAGES)],
        }

    def check_package(self, initiative_id: str) -> str:
        """G-4: exactly one current package, which names every current release record as it is now."""
        kinds = self.release_records(initiative_id)
        if len(kinds["packages"]) != 1:
            raise PermissionDeniedError(
                f"{initiative_id} needs exactly one current release package, not {len(kinds['packages'])}"
            )
        path, package = kinds["packages"][0]
        current = {
            d["id"]: d for kind in ("specifications", "manifests", "outward") for _p, d in kinds[kind]
        }
        listed = package.get("bound_refs") or []
        missing = sorted(set(current) - {ref["record_id"] for ref in listed})
        if missing:
            raise PermissionDeniedError(f"{package['id']} leaves out {', '.join(missing)}")
        for ref in listed:
            record = current.get(ref["record_id"]) or self._named_record(ref["record_id"])
            if record is None or record.get("status") == "archived":
                raise PermissionDeniedError(
                    f"{package['id']} names {ref['record_id']}, which is missing or archived"
                )
            if not binds({"bound_refs": [ref]}, record):
                raise PermissionDeniedError(
                    f"{package['id']} names another version of {ref['record_id']}"
                )
        return path

    def _named_record(self, record_id: str) -> dict[str, Any] | None:
        """A verdict, decision or approval a package may list beside its release records."""
        folder = {"QA": QA_REPORTS, "DEC": _DECISION_FOLDER, "APR": _DECISION_FOLDER}.get(
            record_id.split("-")[0]
        )
        paths = self.transport.list_paths(folder) if folder else []
        return next(
            (self.transport.read_json(p) for p in paths if p.endswith(f"/{record_id}.json")), None
        )

    def check_release(self, initiative_id: str, *, accepted: bool = True) -> None:
        """G-1, G-2, G-3, G-4: every release record exists with all its current reviews."""
        kinds = self.release_records(initiative_id)
        listings = [d for _p, d in kinds["outward"] if str(d["id"]).startswith("LIST-")]
        for name, found in (
            ("product specification", kinds["specifications"]),
            ("file manifest", kinds["manifests"]),
            ("listing", listings),
        ):
            if not found:
                raise PermissionDeniedError(f"{initiative_id} has no current {name}")
        for path, _ in kinds["specifications"]:
            self.verify_specification(path)
        for path, _ in kinds["manifests"]:
            self.verify_deliverable_qa(path, review_type="final_file_qa")
        for path, _ in kinds["outward"]:
            self.verify_deliverable_qa(path, review_type="gtm_claim_qa")
        package = self.check_package(initiative_id)
        self.verify_deliverable_qa(package, review_type="release_acceptance_qa")
        if accepted:
            self.verify_deliverable_qa(package, review_type="deliverable_qa")

    def find_initiative_deliverables(self, folder: str, initiative_id: str) -> list[tuple[str, dict[str, Any]]]:
        matches: list[tuple[str, dict[str, Any]]] = []
        for path in self.transport.list_paths(folder):
            if not path.endswith(".json"):
                continue
            doc = self.transport.read_json(path)
            if doc.get("initiative_id") == initiative_id or initiative_id in (doc.get("related_records") or []):
                matches.append((path, doc))
        return matches

    def split_deliverables(
        self, initiative_id: str
    ) -> tuple[list[tuple[str, dict[str, Any]]], list[tuple[str, dict[str, Any]]]]:
        """An initiative's product specifications and its other content, whatever folder they use."""
        specs: list[tuple[str, dict[str, Any]]] = []
        others: list[tuple[str, dict[str, Any]]] = []
        for path, doc in self.find_initiative_deliverables(DELIVERABLES, initiative_id):
            prefix = str(doc.get("id", "")).split("-")[0]
            if SCHEMA_BY_ID_PREFIX.get(prefix, "deliverable") != "deliverable":
                continue
            is_spec = (
                prefix == "SPEC"
                or doc.get("deliverable_type") == "product_specification"
                or (
                    within(path, f"{DELIVERABLES}/Product Specifications")
                    # Stored beside specifications, but it holds no teaching content.
                    and doc.get("deliverable_type") != "opportunity_assessment"
                )
            )
            (specs if is_spec else others).append((path, doc))
        return specs, others

    def check_completion(self, initiative_id: str, updated_initiative: dict[str, Any]) -> None:
        """Enforce educational QA based on initiative_type and educational deliverables (AUD-002, AUD-009)."""
        prod_deliverables, gtm = self.split_deliverables(initiative_id)
        if self.profile.target:
            exempt = (
                updated_initiative.get("initiative_type") in _NON_EDUCATIONAL_TYPES
                and updated_initiative.get("requires_educational_qa") is False
            )
            if not exempt or any(self.release_records(initiative_id).values()):
                self.check_release(initiative_id)
            return
        for _, doc in gtm:
            if str(doc.get("id", "")).split("-")[0] in {"LIST", "AEO", "MKT"} and (
                "introduced_educational_claims" not in doc
            ):
                raise PermissionDeniedError(
                    f"{doc['id']} does not say whether it introduces educational claims"
                )
        gtm_with_claims = [
            (path, doc) for path, doc in gtm if doc.get("introduced_educational_claims")
        ]

        initiative_type = updated_initiative.get("initiative_type", "educational_product")
        requires_eqa = updated_initiative.get("requires_educational_qa")

        if (
            initiative_type in _NON_EDUCATIONAL_TYPES
            and requires_eqa is False
            and not prod_deliverables
            and not gtm_with_claims
        ):
            return

        if not prod_deliverables:
            raise PermissionDeniedError(
                f"Educational QA gate blocked completion of {initiative_id}: no product specification deliverable found to verify."
            )
        for dp, _ in prod_deliverables:
            self.verify_deliverable_qa(dp, review_type="educational_qa")

        for gp, _ in gtm_with_claims:
            self.verify_deliverable_qa(gp, review_type="gtm_claim_qa")


def check_handoff_route(
    sender: str,
    from_agent: str,
    to_agent: str,
    profile: Profile | None = None,
    table: ActionTable | None = None,
) -> None:
    """A handoff names its real sender and goes along the reporting line."""
    if sender != "owner" and from_agent != sender:
        raise PermissionDeniedError(f"'{sender}' cannot forge a handoff from '{from_agent}'")
    if not (profile or active_profile()).target:
        if from_agent not in _TRUSTED and to_agent != CHIEF_OF_STAFF:
            raise PermissionDeniedError(
                f"'{from_agent}' must route handoffs through '{CHIEF_OF_STAFF}', not '{to_agent}'"
            )
        return
    table = table or current_table()
    if from_agent == INDEPENDENT_QA:
        raise PermissionDeniedError("Independent QA sends no handoff; its verdict is the result")
    allowed = {CHIEF_OF_STAFF, table.reports_to.get(from_agent), *table.reports(from_agent)}
    if to_agent not in table.active or (from_agent != "owner" and to_agent not in allowed):
        raise PermissionDeniedError(
            f"'{from_agent}' may hand over to its manager, its own active reports or the "
            f"Chief of Staff, not '{to_agent}'"
        )


def _changed(record: Mapping[str, Any], existing: Mapping[str, Any]) -> set[str]:
    return {k for k in {*existing, *record} if existing.get(k) != record.get(k)}


def _answers_handoff(
    agent_id: str, record: dict[str, Any] | None, existing: dict[str, Any] | None
) -> bool:
    """P-2: the recipient of an open handoff sets its answer and nothing else."""
    if record is None or existing is None or not str(existing.get("id", "")).startswith("HOF-"):
        return False
    return (
        agent_id == existing.get("to_agent")
        and existing.get("status") == "submitted"
        and record.get("status") in _HANDOFF_ANSWERS
        and not _changed(record, existing) - _BOOKKEEPING - {"status"}
    )


def binds(holder: Mapping[str, Any], record: dict[str, Any]) -> bool:
    """The holder names this record at its stored version and hash, or as it was accepted."""
    states = {(record.get("record_version"), canonical_content_hash(record)), _reviewed_state(record)}
    return any(
        ref.get("record_id") == record.get("id")
        and (ref.get("version"), ref.get("content_hash")) in states
        for ref in holder.get("bound_refs") or []
    )


def _same_deviation(one: Mapping[str, Any], other: Mapping[str, Any]) -> bool:
    fields = ("sequence_or_skill", "location", "expected", "actual", "category")
    return all(one.get(f) == other.get(f) for f in fields)


def _is_issued(review: Mapping[str, Any]) -> bool:
    return review.get("status") in _ISSUED


def _cited(review: Mapping[str, Any]) -> set[str]:
    """IDs of the evidence records a review rests on."""
    refs = {str(r).rsplit("/", 1)[-1].removesuffix(".json") for r in review.get("evidence_refs") or []}
    return {r for r in refs if r.startswith("EVD-")} | {
        c["record_id"] for c in review.get("cited_evidence") or []
    }


def _open_fails(reviews: Collection[dict[str, Any]], review: dict[str, Any]) -> list[dict[str, Any]]:
    """Reviews that did not pass the same version of the same work. One without a version counts."""
    return [
        q
        for q in reviews
        if q.get("verdict") != "pass"
        and all(q.get(f) == review.get(f) for f in ("target_record_id", "review_type"))
        and all(
            q.get(f) in (None, review.get(f)) for f in ("target_record_version", "target_content_hash")
        )
    ]


def _when(record: Mapping[str, Any]) -> datetime:
    return datetime.fromisoformat(str(record["created_at"]))


def _check_owner_records(
    agent_id: str, schema_name: str, record: dict[str, Any], existing: dict[str, Any] | None
) -> None:
    """What nobody but the owner may create, rewrite, or undo."""
    before = existing or {}
    if schema_name == "owner-instruction":
        changed = {k for k in {*before, *record} if before.get(k) != record.get(k)}
        if agent_id != CHIEF_OF_STAFF or existing is None or changed - _TRIAGE_FIELDS:
            raise PermissionDeniedError("Only the owner may write or reword an owner instruction.")
    if schema_name == "approval" and existing is not None and before.get("status") != "pending":
        raise PermissionDeniedError("Only the owner may change a decided approval.")
    if schema_name in _RESERVED_BY:
        _check_reserved(schema_name, record, before)
    if schema_name == "initiative" and existing is not None:
        was_educational = (
            before.get("initiative_type", "educational_product") not in _NON_EDUCATIONAL_TYPES
            or before.get("requires_educational_qa") is not False
        )
        now_exempt = (
            record.get("initiative_type") in _NON_EDUCATIONAL_TYPES
            and record.get("requires_educational_qa") is False
        )
        if was_educational and now_exempt:
            raise PermissionDeniedError("Only the owner may exempt an initiative from educational QA.")
    if schema_name == "deliverable":
        if existing is None and record.get("created_by") != agent_id:
            raise PermissionDeniedError(f"'{agent_id}' cannot create a deliverable for another agent.")
        if existing is not None and record.get("created_by") != before.get("created_by"):
            raise PermissionDeniedError("The author of a deliverable cannot be changed.")
        if existing is not None and _initiative_links(before) - _initiative_links(record):
            raise PermissionDeniedError("Only the owner may move a deliverable off its initiative.")
        if agent_id != CHIEF_OF_STAFF:
            _check_review_marks(agent_id, record, before)
    order = CLASSIFICATION_ORDER
    if before.get("classification") in order and (
        record.get("classification") not in order
        or order.index(record["classification"]) < order.index(before["classification"])
    ):
        raise PermissionDeniedError("Declassification requires the owner")


def cleared_for(agent_id: str, record: dict[str, Any]) -> bool:
    """Same clearance table as MemoryService. Records from before classification stay readable."""
    label = record.get("classification")
    if label is None:
        return True
    from services.memory_taxonomy import AGENT_MAX_CLASSIFICATION  # services imports this module

    order = CLASSIFICATION_ORDER
    limit = AGENT_MAX_CLASSIFICATION.get(agent_id)
    return label in order and limit in order and order.index(label) <= order.index(limit)


def _check_identity(path: str, record: dict[str, Any] | None, existing: dict[str, Any] | None) -> None:
    """A record file only ever holds the record its name says, so no other content can erase it."""
    if record is None or "/Checkpoints/" in path:
        return
    stem = path.rsplit("/", 1)[-1].removesuffix(".json")
    named = stem if stem.split("-")[0] in SCHEMA_BY_ID_PREFIX else None
    held = (existing or {}).get("id")
    if held and record.get("id") != held:
        raise PermissionDeniedError(f"'{record.get('id')}' cannot replace '{held}'.")
    if named and record.get("id") != named:
        raise PermissionDeniedError(f"'{record.get('id')}' cannot be stored as '{path}'.")


_OUTWARD = frozenset({"LIST", "AEO", "MKT"})
# Saved work a completed task can point to.
_WORK_FOLDERS = (
    "02 - Shared Business Knowledge",
    "03 - Active Initiatives",
    "05 - Decisions and Approvals",
    "08 - Research and Evidence",
    "09 - Business Deliverables",
)


def _task_scope(task: dict[str, Any]) -> tuple[Any, Any, str]:
    objective = " ".join(str(task.get("objective", "")).split()).casefold()
    return task.get("initiative_id"), task.get("assigned_to"), objective


def _scope(initiative: Mapping[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in initiative.items() if k not in _PROGRESS_FIELDS}


def _initiative_links(record: dict[str, Any]) -> set[str]:
    links = [record.get("initiative_id"), *(record.get("related_records") or [])]
    return {str(item) for item in links if str(item).startswith("INIT-")}


_REVIEW_FIELDS = frozenset({"status", "reviewed_by", "updated_at", "record_version"})


def _check_review_marks(agent_id: str, record: dict[str, Any], before: dict[str, Any]) -> None:
    """Acceptance belongs to the content that was reviewed, and only a reviewer grants it."""
    status, mark = record.get("status"), record.get("reviewed_by")
    if (status in {"qa_passed", "accepted"} and status != before.get("status")) or (
        mark is not None and mark != before.get("reviewed_by")
    ):
        raise PermissionDeniedError(f"'{agent_id}' cannot review or accept a deliverable.")
    reviewed = before.get("reviewed_by") is not None or before.get("status") in {"qa_passed", "accepted"}
    changed = {k for k in {*before, *record} if before.get(k) != record.get(k)} - _REVIEW_FIELDS
    if reviewed and changed and (mark is not None or status not in {"draft", "submitted_for_review"}):
        raise PermissionDeniedError(
            "Changed content loses its review: set it to draft or submitted_for_review without reviewed_by."
        )


# The field naming who decides, per record type.
_RESERVED_BY = {"decision": "approving_authority", "change-proposal": "required_authority"}


def _check_reserved(schema_name: str, record: dict[str, Any], before: dict[str, Any]) -> None:
    """What the owner decides stays the owner's: before approval, after it and after rejection."""
    field = _RESERVED_BY[schema_name]
    if "owner" not in {before.get(field), record.get(field)}:
        return
    if before.get(field) == "owner" and record.get(field) != "owner":
        raise PermissionDeniedError("Only the owner may hand over an owner-reserved record.")
    was = {before.get("status"), before.get("approval_status")}
    now = {record.get("status"), record.get("approval_status")}
    changed = {k for k in {*before, *record} if before.get(k) != record.get(k)}
    if "approved" in was:
        applying = (
            schema_name == "change-proposal"
            and record.get("status") == "applied"
            and not changed - _REVIEW_FIELDS
        )
        if not applying:
            raise PermissionDeniedError(f"Only the owner may change an approved {schema_name}.")
    elif was & {"rejected", "applied"}:
        raise PermissionDeniedError(f"Only the owner may reopen a decided {schema_name}.")
    elif now & {"approved", "applied"}:
        raise PermissionDeniedError(f"Only the owner may approve this {schema_name}.")


def _check_record(
    agent_id: str,
    path: str,
    schema_name: str,
    record: dict[str, Any],
    existing: dict[str, Any] | None,
    profile: Profile,
    table: ActionTable,
) -> None:
    """What a record may claim, and which records only their own service writes."""
    record_id = str(record.get("id", ""))
    required = SCHEMA_BY_ID_PREFIX.get(record_id.split("-")[0])
    if required != schema_name:
        raise PermissionDeniedError(
            f"'{record_id}' cannot be written as schema '{schema_name}'."
        )
    if path.rsplit("/", 1)[-1] != f"{record_id}.json" and "/Checkpoints/" not in path:
        raise PermissionDeniedError(f"'{record_id}' cannot be stored as '{path}'.")
    if existing is not None and existing.get("id") not in (None, record_id):
        raise PermissionDeniedError(f"'{record_id}' cannot replace '{existing['id']}'.")
    if schema_name in SERVICE_OWNED_SCHEMAS or path.startswith(SERVICE_OWNED_PREFIXES):
        raise PermissionDeniedError(f"'{path}' is written only by its owning service.")
    if schema_name == "agent-handoff":
        route = (record.get("from_agent"), record.get("to_agent"))
        # The owner may close an old handoff even when its recipient is retired.
        closing = existing is not None and route == (existing.get("from_agent"), existing.get("to_agent"))
        if not (agent_id == "owner" and closing):
            check_handoff_route(agent_id, str(route[0]), str(route[1]), profile, table)
    versions = [item for item in (existing, record) if item is not None]
    if schema_name == "quality-review":
        types = {item.get("review_type") for item in versions}
        if types != {"deliverable_qa"}:
            allowed = {profile.qa_actor, "owner"}
        else:  # G-5: in the target QA does not accept deliverables
            allowed = {*_TRUSTED} if profile.target else {QA_AGENT, *_TRUSTED}
        if not profile.target and types - {*OLD_QA_TYPES, "deliverable_qa"}:
            raise PermissionDeniedError(f"'{record_id}' uses a review type of the target hierarchy.")
        if agent_id not in allowed:
            raise PermissionDeniedError(f"'{agent_id}' may not write this quality review.")
        if agent_id != "owner" and any(item.get("reviewer") != agent_id for item in versions):
            raise PermissionDeniedError(f"'{agent_id}' is not the reviewer of '{record_id}'.")
    if agent_id != "owner":
        _check_owner_records(agent_id, schema_name, record, existing)
    if agent_id in _TRUSTED or (
        agent_id == profile.qa_actor and schema_name == "quality-review"
    ):
        return
    author_field = {
        "agent-handoff": "from_agent", "evidence": "created_by", "knowledge": "created_by",
    }.get(schema_name)
    if author_field and existing is not None and existing.get(author_field) != agent_id:
        raise PermissionDeniedError(f"'{agent_id}' may not change another agent's {schema_name}.")
    # Retrieval ranks whatever sits here as a decision.
    if path.startswith(_DECISION_FOLDER) and schema_name not in _DECISION_SCHEMAS:
        raise PermissionDeniedError(f"'{agent_id}' may not write a {schema_name} to '{path}'.")
    if (
        schema_name == "initiative"
        and record.get("status") in _APPROVED_INITIATIVE
        and (existing is None or existing.get("status") not in _APPROVED_INITIATIVE)
    ):
        raise PermissionDeniedError(f"'{agent_id}' may not approve an initiative.")
    before = _settled_values(schema_name, existing) if existing else {}
    after = _settled_values(schema_name, record)
    if schema_name in _WORK_SCHEMAS:
        # Assigned work stays editable after approval; only the approval itself is protected.
        denied = bool(existing is None and after) or (existing is not None and after != before)
    else:
        denied = bool(before or after)
    if denied:
        raise PermissionDeniedError(
            f"'{agent_id}' may not create or change approved or validated {schema_name}."
        )
    if author_field and record.get(author_field) != agent_id:
        raise PermissionDeniedError(f"'{agent_id}' may not sign a {schema_name} as another agent.")
