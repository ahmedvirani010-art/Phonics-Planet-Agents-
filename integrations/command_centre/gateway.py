"""Minimal operational interface for the Google AI Studio Executive Command Centre.

All governed operations delegate directly to the existing DriveMemoryClient and
GovernanceEnforcer without introducing a secondary database or duplicating workflow logic.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from core.exceptions import ApprovalError
from core.write_policy import acceptance_mark
from integrations.google_drive.drive_memory import DriveMemoryClient, PermissionDeniedError
from scripts.governance.enforcer import (
    ExecutionPrincipal,
    GovernanceViolationError,
    canonical_content_hash,
)
from services.approval_service import require_owner_signature


class ExecutiveCommandCentre:
    """Stateless facade exposing the 15 Phase 1 Command Centre operations."""

    def __init__(self, drive: DriveMemoryClient):
        self.drive = drive

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat().replace("+00:00", "Z")

    def list_agents_and_tasks(self, principal: ExecutionPrincipal) -> dict[str, Any]:
        """List registered agents and their assigned TASK-* records."""
        verified = self.drive.enforcer.authenticate_agent(principal)
        self.drive.enforcer.authorize(verified, "read_drive", resource="03 - Active Initiatives")
        agents = sorted(self.drive.enforcer.registered_agents - {"owner"})
        tasks_by_agent: dict[str, list[dict[str, Any]]] = {a: [] for a in agents}
        for path in self.drive.transport.list_paths("03 - Active Initiatives"):
            if not path.endswith(".json"):
                continue
            doc = self.drive.transport.read_json(path)
            if str(doc.get("id", "")).startswith("TASK-"):
                assignee = doc.get("assigned_to", "unassigned")
                tasks_by_agent.setdefault(assignee, []).append(doc)
        return {"agents": agents, "tasks_by_agent": tasks_by_agent}

    def get_initiative_status(
        self,
        principal: ExecutionPrincipal,
        initiative_id: str,
        folder: str = "03 - Active Initiatives/Product Development",
    ) -> dict[str, Any]:
        """Retrieve a single initiative record from Google Drive."""
        return self.drive.get_record(folder, initiative_id, principal=principal)

    def submit_owner_instruction(
        self,
        principal: ExecutionPrincipal,
        instruction_id: str,
        title: str,
        instruction_text: str,
        priority: str = "normal",
        target_initiative_id: str | None = None,
    ) -> dict[str, Any]:
        """Submit an owner instruction (INST-*) to Drive."""
        verified = self.drive.enforcer.authenticate_agent(principal)
        if verified.agent_id != "owner":
            raise PermissionDeniedError("Only 'owner' may submit owner instructions")
        now_iso = self._now_iso()
        record: dict[str, Any] = {
            "id": instruction_id,
            "schema_version": "1.0.0",
            "title": title,
            "status": "submitted",
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": "owner",
            "owner": "owner",
            "approval_status": "not_required",
            "related_records": [target_initiative_id] if target_initiative_id else [],
            "evidence_refs": [],
            "record_version": 1,
            "instruction_text": instruction_text,
            "priority": priority,
        }
        if target_initiative_id:
            record["target_initiative_id"] = target_initiative_id
        res = self.drive.create_record(
            "03 - Active Initiatives/Owner Instructions",
            "owner-instruction",
            record,
            principal=verified,
        )
        return {"write_result": res, "record": record}

    def create_proposed_assignment(
        self,
        principal: ExecutionPrincipal,
        task_record: dict[str, Any],
        folder: str = "03 - Active Initiatives/Task Queue",
    ) -> dict[str, Any]:
        """Create a proposed TASK-* assignment (requires CoS or owner)."""
        verified = self.drive.enforcer.authorize(principal, "delegate_task", resource=folder)
        if not task_record.get("deliverable_type"):
            raise GovernanceViolationError(
                f"{task_record.get('id')} must state its deliverable_type, so its assignee can be checked"
            )
        res = self.drive.create_record(folder, "task", task_record, principal=verified)
        return {"write_result": res, "record": task_record}

    def delegate_authorized_task(
        self,
        principal: ExecutionPrincipal,
        task_id: str,
        assigned_to: str,
        expected_version: int,
        folder: str = "03 - Active Initiatives/Task Queue",
    ) -> dict[str, Any]:
        """Delegate or reassign an authorized TASK-* record."""
        verified = self.drive.enforcer.authorize(principal, "delegate_task", resource=f"{folder}/{task_id}.json")
        if assigned_to not in self.drive.enforcer.registered_agents:
            raise GovernanceViolationError(f"Cannot delegate to unknown agent '{assigned_to}'")
        current = self.drive.get_record(folder, task_id, principal=verified)
        updated = {
            **current,
            "assigned_to": assigned_to,
            "status": "in_progress" if current.get("status") == "pending" else current.get("status"),
            "updated_at": self._now_iso(),
            "record_version": expected_version + 1,
        }
        res = self.drive.update_record(folder, "task", task_id, updated, expected_version, principal=verified)
        return {"write_result": res, "record": updated}

    def retrieve_deliverables(
        self,
        principal: ExecutionPrincipal,
        initiative_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve deliverables under 09 - Business Deliverables/."""
        verified = self.drive.enforcer.authorize(principal, "read_drive", resource="09 - Business Deliverables")
        results: list[dict[str, Any]] = []
        for path in self.drive.transport.list_paths("09 - Business Deliverables"):
            if not path.endswith(".json"):
                continue
            doc = self.drive.read_path(path, principal=verified)
            if initiative_id is None or doc.get("initiative_id") == initiative_id:
                results.append({"path": path, "record": doc})
        return results

    def _transition_deliverable(
        self,
        principal: ExecutionPrincipal,
        folder: str,
        deliverable_id: str,
        expected_version: int,
        next_status: str,
        review_notes: str | None = None,
    ) -> dict[str, Any]:
        verified = self.drive.enforcer.authenticate_agent(principal)
        current = self.drive.get_record(folder, deliverable_id, principal=verified)
        updated = {
            **current,
            "status": next_status,
            "updated_at": self._now_iso(),
            "record_version": expected_version + 1,
        }
        if review_notes is not None:
            updated["review_notes"] = review_notes
        if next_status in {"accepted", "revision_requested", "rejected"}:
            if verified.agent_id not in {"owner", "agent-chief-of-staff"}:
                raise PermissionDeniedError(f"Only owner or Chief of Staff may set deliverable status '{next_status}'")
            updated["reviewed_by"] = verified.agent_id
        updated.pop("accepted_version", None)
        if next_status == "accepted":
            updated["accepted_version"] = acceptance_mark(current)
        res = self.drive.update_record(folder, "deliverable", deliverable_id, updated, expected_version, principal=verified)
        return {"write_result": res, "record": updated}

    def submit_deliverable_for_review(
        self,
        principal: ExecutionPrincipal,
        folder: str,
        deliverable_id: str,
        expected_version: int,
    ) -> dict[str, Any]:
        return self._transition_deliverable(principal, folder, deliverable_id, expected_version, "submitted_for_review")

    def accept_deliverable(
        self,
        principal: ExecutionPrincipal,
        folder: str,
        deliverable_id: str,
        expected_version: int,
        review_notes: str = "",
    ) -> dict[str, Any]:
        return self._transition_deliverable(
            principal, folder, deliverable_id, expected_version, "accepted", review_notes=review_notes
        )

    def request_deliverable_revision(
        self,
        principal: ExecutionPrincipal,
        folder: str,
        deliverable_id: str,
        expected_version: int,
        review_notes: str,
    ) -> dict[str, Any]:
        return self._transition_deliverable(
            principal, folder, deliverable_id, expected_version, "revision_requested", review_notes=review_notes
        )

    def reject_deliverable(
        self,
        principal: ExecutionPrincipal,
        folder: str,
        deliverable_id: str,
        expected_version: int,
        review_notes: str,
    ) -> dict[str, Any]:
        return self._transition_deliverable(
            principal, folder, deliverable_id, expected_version, "rejected", review_notes=review_notes
        )

    def commission_independent_qa(
        self,
        principal: ExecutionPrincipal,
        task_id: str,
        initiative_id: str,
        target_path: str,
        review_type: str = "educational_qa",
    ) -> dict[str, Any]:
        """Commission independent Educational QA for a target deliverable."""
        verified = self.drive.enforcer.authorize(principal, "commission_educational_qa", resource=target_path)
        target_doc = self.drive.read_path(target_path, principal=verified)
        now_iso = self._now_iso()
        qa_task = {
            "id": task_id,
            "schema_version": "1.0.0",
            "title": f"Independent {review_type} for {target_doc.get('id', target_path)}",
            "status": "pending",
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": verified.agent_id,
            "owner": verified.agent_id,
            "approval_status": "not_required",
            "related_records": [initiative_id, str(target_doc.get("id", ""))],
            "evidence_refs": [],
            "record_version": 1,
            "initiative_id": initiative_id,
            "assigned_to": "skill-educational-quality-assurance",
            "deliverable_type": "quality_review",
            "objective": f"Perform independent {review_type} on {target_path} (v{target_doc.get('record_version')}, hash={canonical_content_hash(target_doc)})",
            "acceptance_criteria": ["Persist QA-* record with exact target_record_version and target_content_hash"],
            "dependencies": [],
            "deliverables": [f"QA-* ({review_type})"],
        }
        res = self.drive.create_record("03 - Active Initiatives/Task Queue", "task", qa_task, principal=verified)
        return {"write_result": res, "task": qa_task}

    def submit_owner_approval_request(
        self,
        principal: ExecutionPrincipal,
        approval_record: dict[str, Any],
    ) -> dict[str, Any]:
        """Queue a pending APR-* request in 05 - Decisions and Approvals/Owner Approval Queue/."""
        if approval_record.get("status") != "pending":
            raise PermissionDeniedError("Submitted approval requests must have status='pending'")
        res = self.drive.create_record(
            "05 - Decisions and Approvals/Owner Approval Queue",
            "approval",
            approval_record,
            principal=principal,
        )
        return {"write_result": res, "record": approval_record}

    def prepare_owner_decision(
        self,
        principal: ExecutionPrincipal,
        approval_id: str,
        decision: str,
        expected_version: int,
        decided_at: str | None = None,
    ) -> dict[str, Any]:
        """The exact record the owner signs. Writes nothing."""
        verified = self.drive.enforcer.authenticate_agent(principal)
        if verified.agent_id != "owner":
            raise PermissionDeniedError("Only 'owner' may record owner approval decisions")
        if decision not in {"approved", "rejected"}:
            raise ValueError("decision must be 'approved' or 'rejected'")
        folder = "05 - Decisions and Approvals/Owner Approval Queue"
        current = self.drive.get_record(folder, approval_id, principal=verified)
        updated = {
            **current,
            "status": decision,
            "approval_status": decision,
            "approved_by": "owner",
            "updated_at": decided_at or self._now_iso(),
            "record_version": expected_version + 1,
        }
        updated.pop("signature", None)
        return updated

    def record_owner_decision(
        self,
        principal: ExecutionPrincipal,
        approval_id: str,
        decision: str,
        expected_version: int,
        decided_at: str | None = None,
        signature: str | None = None,
    ) -> dict[str, Any]:
        """Record an owner-only decision. An approval needs the signature over the prepared record."""
        updated = self.prepare_owner_decision(
            principal, approval_id, decision, expected_version, decided_at
        )
        if decision == "approved":
            updated["signature"] = signature
            try:
                require_owner_signature(updated)
            except ApprovalError as exc:
                raise PermissionDeniedError(str(exc)) from exc
        folder = "05 - Decisions and Approvals/Owner Approval Queue"
        verified = self.drive.enforcer.authenticate_agent(principal)
        res = self.drive.update_record(folder, "approval", approval_id, updated, expected_version, principal=verified)
        return {"write_result": res, "record": updated}

    def retrieve_weekly_executive_briefings(self, principal: ExecutionPrincipal) -> list[dict[str, Any]]:
        """Retrieve BRIEF-* weekly executive briefing records."""
        verified = self.drive.enforcer.authorize(principal, "read_drive", resource="09 - Business Deliverables/Executive Briefings")
        briefings: list[dict[str, Any]] = []
        for path in self.drive.transport.list_paths("09 - Business Deliverables/Executive Briefings"):
            if path.endswith(".json"):
                briefings.append(self.drive.read_path(path, principal=verified))
        return briefings

    def retrieve_memory_sync_status(self, principal: ExecutionPrincipal) -> dict[str, Any]:
        """Retrieve verified Google Drive memory synchronization and audit health status."""
        verified = self.drive.enforcer.authorize(principal, "read_drive", resource="00 - Master Index and Context")
        master_ok = False
        master_index: dict[str, Any] | None = None
        try:
            master_index = self.drive.get_master_index(verified)
            master_ok = True
        except Exception:  # noqa: BLE001 - health check reports failure
            master_ok = False
        return {
            "master_index_reachable": master_ok,
            "master_index_project": (master_index or {}).get("project"),
            "audit_degraded": self.drive.enforcer.audit_degraded,
            "failed_audit_entries_count": len(self.drive.enforcer.failed_audit_entries),
            "action_log_count": len(self.drive.enforcer.action_log),
        }
