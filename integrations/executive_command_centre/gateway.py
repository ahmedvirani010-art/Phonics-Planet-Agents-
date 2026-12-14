"""Minimal operational interface for the Google AI Studio Executive Command Centre.

All governed operations route exclusively through DriveMemoryClient and GovernanceEnforcer.
No separate database or duplicated business workflow logic is introduced.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from integrations.google_drive.drive_memory import (
    DriveMemoryClient,
    WriteResult,
    canonical_content_hash,
)
from scripts.governance.enforcer import ExecutionPrincipal, GovernanceViolationError


class ExecutiveCommandCentreGateway:
    """Thin governed facade over DriveMemoryClient & GovernanceEnforcer for the AI Studio UI."""

    def __init__(self, drive: DriveMemoryClient):
        self.drive = drive

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    def list_agents_and_tasks(self, principal: ExecutionPrincipal) -> dict[str, Any]:
        """1. List registered Phase 1 agents and their assigned tasks from Drive."""
        self.drive.enforcer.authenticate_agent(principal)
        self.drive._authorize(principal, "read_drive", resource="03 - Active Initiatives")
        agents = sorted(self.drive.enforcer.registered_agents)
        tasks: list[dict[str, Any]] = []
        for path in self.drive.transport.list_paths("03 - Active Initiatives"):
            if path.endswith(".json") and "/TASK-" in path:
                tasks.append(self.drive.transport.read_json(path))
        by_agent: dict[str, list[dict[str, Any]]] = {a: [] for a in agents}
        for t in tasks:
            assignee = t.get("assigned_to", "unassigned")
            by_agent.setdefault(assignee, []).append(t)
        return {"agents": agents, "tasks_by_agent": by_agent, "total_tasks": len(tasks)}

    def get_initiative_status(self, principal: ExecutionPrincipal, initiative_id: str) -> dict[str, Any]:
        """2. Retrieve initiative record, linked tasks, and blockers."""
        self.drive.enforcer.authenticate_agent(principal)
        ctx = self.drive.get_context(principal, initiative_id=initiative_id)
        return {
            "initiative_id": initiative_id,
            "initiative": ctx.get("initiative"),
            "tasks": ctx.get("tasks", []),
            "pending_approvals": ctx.get("pending_approvals", []),
        }

    def submit_owner_instruction(
        self,
        principal: ExecutionPrincipal,
        instruction_record: dict[str, Any],
    ) -> WriteResult:
        """3. Submit owner instructions (stored as governed staging/decision instruction in Drive)."""
        verified = self.drive.enforcer.authenticate_agent(principal)
        if verified.agent_id != "owner":
            raise GovernanceViolationError("Only 'owner' may submit owner instructions")
        return self.drive.create_record(
            "05 - Decisions and Approvals/Proposed Changes",
            "change-proposal",
            instruction_record,
            principal=verified,
        )

    def create_proposed_assignment(
        self,
        principal: ExecutionPrincipal,
        proposal_record: dict[str, Any],
    ) -> WriteResult:
        """4. Create a proposed task/initiative assignment in 11 - Staging and Review."""
        return self.drive.submit_change_proposal(proposal_record, principal=principal)

    def delegate_authorized_task(
        self,
        principal: ExecutionPrincipal,
        task_record: dict[str, Any],
        folder: str = "03 - Active Initiatives/Product Development",
    ) -> WriteResult:
        """5. Delegate an authorized TASK-* record (Chief of Staff or Owner only)."""
        verified = self.drive.enforcer.authenticate_agent(principal)
        self.drive._authorize(verified, "delegate_task", resource=f"{folder}/{task_record['id']}.json")
        return self.drive.create_record(folder, "task", task_record, principal=verified)

    def list_deliverables(
        self,
        principal: ExecutionPrincipal,
        initiative_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """6. Retrieve deliverables from 09 - Business Deliverables."""
        self.drive._authorize(principal, "read_drive", resource="09 - Business Deliverables")
        items: list[dict[str, Any]] = []
        for path in self.drive.transport.list_paths("09 - Business Deliverables"):
            if not path.endswith(".json"):
                continue
            doc = self.drive.transport.read_json(path)
            if initiative_id is None or doc.get("initiative_id") == initiative_id:
                items.append({"path": path, "record": doc})
        return items

    def submit_deliverable_for_review(
        self,
        principal: ExecutionPrincipal,
        layer: str,
        deliverable_id: str,
        updated_deliverable: dict[str, Any],
        expected_version: int,
    ) -> WriteResult:
        """7. Submit a deliverable for QA/CoS review (status='in_review')."""
        payload = {**updated_deliverable, "status": "in_review", "updated_at": self._now_iso()}
        return self.drive.update_record(
            layer,
            "deliverable",
            deliverable_id,
            payload,
            expected_version=expected_version,
            principal=principal,
        )

    def _record_deliverable_review(
        self,
        principal: ExecutionPrincipal,
        qa_record: dict[str, Any],
    ) -> WriteResult:
        verified = self.drive.enforcer.authenticate_agent(principal)
        if verified.agent_id not in {"agent-chief-of-staff", "owner"}:
            raise GovernanceViolationError("Only Chief of Staff or Owner may accept, revise, or reject deliverables")
        return self.drive.create_record(
            "09 - Business Deliverables/Quality Assurance",
            "quality-review",
            qa_record,
            principal=verified,
        )

    def accept_deliverable(self, principal: ExecutionPrincipal, qa_record: dict[str, Any]) -> WriteResult:
        """8. Accept deliverable via Chief of Staff deliverable_qa pass record."""
        rec = {**qa_record, "review_type": "deliverable_qa", "verdict": "pass", "blocking_issues": []}
        return self._record_deliverable_review(principal, rec)

    def request_deliverable_revision(self, principal: ExecutionPrincipal, qa_record: dict[str, Any]) -> WriteResult:
        """9. Request revisions on a deliverable via deliverable_qa needs_revision record."""
        rec = {**qa_record, "review_type": "deliverable_qa", "verdict": "needs_revision"}
        return self._record_deliverable_review(principal, rec)

    def reject_deliverable(self, principal: ExecutionPrincipal, qa_record: dict[str, Any]) -> WriteResult:
        """10. Reject a deliverable via deliverable_qa fail record."""
        rec = {**qa_record, "review_type": "deliverable_qa", "verdict": "fail"}
        return self._record_deliverable_review(principal, rec)

    def commission_independent_qa(
        self,
        principal: ExecutionPrincipal,
        qa_task_record: dict[str, Any],
        folder: str = "03 - Active Initiatives/Product Development",
    ) -> WriteResult:
        """11. Commission independent Educational QA (assigned_to='skill-educational-quality-assurance')."""
        verified = self.drive.enforcer.authenticate_agent(principal)
        if verified.agent_id not in {"agent-chief-of-staff", "owner"}:
            raise GovernanceViolationError("Only Chief of Staff or Owner may commission independent QA")
        if qa_task_record.get("assigned_to") != "skill-educational-quality-assurance":
            raise GovernanceViolationError("Independent QA task must be assigned_to 'skill-educational-quality-assurance'")
        return self.drive.create_record(folder, "task", qa_task_record, principal=verified)

    def submit_owner_approval_request(
        self,
        principal: ExecutionPrincipal,
        approval_record: dict[str, Any],
    ) -> WriteResult:
        """12. Submit a pending APR-* record to 05 - Decisions and Approvals/Owner Approval Queue."""
        pending = {**approval_record, "status": "pending", "approval_status": "pending"}
        return self.drive.create_record(
            "05 - Decisions and Approvals/Owner Approval Queue",
            "approval",
            pending,
            principal=principal,
        )

    def record_owner_decision(
        self,
        principal: ExecutionPrincipal,
        approval_id: str,
        decision_status: str,
        expected_version: int,
        conditions: list[str] | None = None,
    ) -> WriteResult:
        """13. Record owner decision (approved/rejected/deferred) on a pending APR-* record."""
        verified = self.drive.enforcer.authenticate_agent(principal)
        if verified.agent_id != "owner":
            raise GovernanceViolationError("Only 'owner' may record Level 3 approval decisions")
        if decision_status not in {"approved", "rejected", "deferred"}:
            raise ValueError(f"Invalid decision_status '{decision_status}'")
        layer = "05 - Decisions and Approvals/Owner Approval Queue"
        current = self.drive.get_record(layer, approval_id, verified)
        updated = {
            **current,
            "status": decision_status,
            "approval_status": decision_status,
            "approved_by": "owner",
            "conditions": conditions if conditions is not None else current.get("conditions", []),
            "updated_at": self._now_iso(),
            "record_version": expected_version + 1,
        }
        return self.drive.update_record(
            layer,
            "approval",
            approval_id,
            updated,
            expected_version=expected_version,
            principal=verified,
        )

    def get_weekly_executive_briefings(self, principal: ExecutionPrincipal) -> list[dict[str, Any]]:
        """14. Retrieve weekly executive briefings from 04 - Episodic Memory/Weekly Summaries."""
        self.drive._authorize(principal, "read_drive", resource="04 - Episodic Memory/Weekly Summaries")
        briefings = []
        for path in self.drive.transport.list_paths("04 - Episodic Memory/Weekly Summaries"):
            if path.endswith(".json"):
                briefings.append(self.drive.transport.read_json(path))
        return sorted(briefings, key=lambda r: r.get("updated_at", ""), reverse=True)

    def get_memory_sync_status(self, principal: ExecutionPrincipal) -> dict[str, Any]:
        """15. Retrieve verified Google Drive memory synchronization and audit status."""
        self.drive._authorize(principal, "read_drive", resource="00 - Master Index and Context")
        index = self.drive.get_master_index(principal)
        pending_approvals = self.drive.get_pending_approvals(principal)
        return {
            "drive_connected": True,
            "master_index_updated_at": index.get("updated_at"),
            "authoritative_documents_count": len(index.get("authoritative_documents", [])),
            "pending_approvals_count": len(pending_approvals),
            "audit_degraded": self.drive.enforcer.audit_degraded,
            "failed_audit_entries_count": len(self.drive.enforcer.failed_audit_entries),
            "checked_at": self._now_iso(),
        }
