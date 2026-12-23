"""Controlled memory rollout, reconciliation, and zero-data-loss rollback controller (MEM-08)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from core.exceptions import ApprovalError, PermissionDeniedError, RolloutGateError
from core.identity import ActorPrincipal
from core.timeutil import utc_now_iso as _utc_now_iso
from services.graph_memory_service import CONSUMED_APPROVALS_PREFIX
from services.memory_backup import (
    ALLOWED_DERIVED_PREFIXES,
    compute_authoritative_checksum,
    restore_snapshot,
    snapshot_prefixes,
)
from services.memory_evaluation_suite import compute_report_hash
from services.memory_service import MemoryService

ROLLOUT_STATE_PATH = "10 - Governance/Memory-Rollout-State.json"
WIKI_PREFIX = "02 - Shared Business Knowledge/Compiled Wiki/"
# Review decisions live here; reverting them would undo owner rejections or allow
# an already promoted proposal to be promoted twice.
REVIEW_STATE_PREFIXES: tuple[str, ...] = (
    "02 - Shared Business Knowledge/Knowledge Graph/Conflicts/",
    "11 - Staging and Review/Observation Promotions/",
)

ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "legacy": frozenset({"shadow", "rolled_back"}),
    "shadow": frozenset({"pilot", "rolled_back"}),
    "pilot": frozenset({"production", "rolled_back"}),
    "production": frozenset({"rolled_back"}),
    "rolled_back": frozenset({"shadow", "legacy"}),
}


@dataclass(frozen=True)
class ReconciliationReport:
    status: str  # "clean" | "issues_detected"
    unclassified_kb_ids: list[str]
    dangling_entity_refs: list[str]
    open_conflict_ids: list[str]
    invalid_canonical_refs: list[str]
    total_issues: int


class RolloutController:
    """Manages legacy -> shadow -> pilot -> production transitions and safe rollback."""

    def __init__(self, memory_service: MemoryService) -> None:
        self.memory = memory_service

    def get_state(self) -> dict[str, Any]:
        if self.memory.transport.exists(ROLLOUT_STATE_PATH):
            return self.memory.transport.read_json(ROLLOUT_STATE_PATH)
        now = _utc_now_iso()
        return {
            "id": "ROL-000001",
            "schema_version": "1.0.0",
            "title": "Phonics Planet Memory Architecture Rollout",
            "status": "legacy",
            "created_at": now,
            "updated_at": now,
            "created_by": "owner",
            "owner": "owner",
            "approval_status": "not_required",
            "validation_status": "validated",
            "related_records": [],
            "evidence_refs": [],
            "record_version": 1,
            "phase": "legacy",
            "consistency_epoch": 0,
            "active_retrieval_mode": "legacy",
            "evaluation_report_id": None,
            "evaluation_report_hash": None,
            "owner_approval_id": None,
            "snapshot_id": None,
            "authoritative_checksum": None,
            "reconciliation_status": "pending",
            "transition_history": [],
        }

    def reconcile_memory_state(self) -> ReconciliationReport:
        """Scan for unclassified KB records, open conflicts, dangling edges, and invalid canonical refs."""
        from services.canonical_registry import CanonicalRegistry

        registry = CanonicalRegistry.from_yaml()
        unclassified: list[str] = []
        invalid_refs: list[str] = []
        for path in self.memory.transport.list_paths("02 - Shared Business Knowledge/"):
            if (
                "/Compiled Wiki/" in path
                or "/Compiled Wiki History/" in path
                or "/Knowledge Graph/" in path
                or not path.endswith(".json")
            ):
                continue
            rec = self.memory.transport.read_json(path)
            rid = str(rec.get("id", ""))
            if rid.startswith("KB-") and not rec.get("classification"):
                unclassified.append(rid)
            for ref in (*rec.get("related_records", []), *rec.get("evidence_refs", [])):
                if not registry.validate_format(str(ref)):
                    invalid_refs.append(f"{rid or path}:{ref}")

        open_conflicts: list[str] = []
        for path in self.memory.transport.list_paths(
            "02 - Shared Business Knowledge/Knowledge Graph/Conflicts/"
        ):
            if path.endswith(".json"):
                c = self.memory.transport.read_json(path)
                if c.get("status") in {"open", "under_review", "escalated"}:
                    open_conflicts.append(str(c.get("conflict_id", path)))

        dangling: list[str] = []
        for rel_id in self.memory.graph._list_all_rel_ids():
            versions = self.memory.graph._load_rel_versions(rel_id)
            if not versions:
                continue
            edge = versions[-1]
            if edge.get("status") != "active":
                continue
            for end_key in ("source_entity_id", "target_entity_id"):
                eid = str(edge.get(end_key, ""))
                if not self.memory.graph._load_entity_versions(eid):
                    dangling.append(f"{rel_id}:{eid}")

        total = len(unclassified) + len(open_conflicts) + len(dangling) + len(invalid_refs)
        return ReconciliationReport(
            status="clean" if total == 0 else "issues_detected",
            unclassified_kb_ids=sorted(unclassified),
            dangling_entity_refs=sorted(dangling),
            open_conflict_ids=sorted(open_conflicts),
            invalid_canonical_refs=sorted(invalid_refs),
            total_issues=total,
        )

    def transition_phase(
        self,
        target_phase: str,
        *,
        actor: ActorPrincipal,
        reason: str,
        evaluation_report: dict[str, Any] | None = None,
        approval_record: dict[str, Any] | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Transition rollout phase with hard reconciliation, MEM-07 eval, and owner APR-* gates."""
        principal = self.memory.authz.authenticator.verify(actor, now=now)
        if principal.agent_id not in {"owner", "agent-chief-of-staff"}:
            raise PermissionDeniedError(
                f"Agent '{principal.agent_id}' cannot change memory rollout phase"
            )

        state = self.get_state()
        current_phase = str(state["phase"])
        if target_phase not in ALLOWED_TRANSITIONS.get(current_phase, frozenset()):
            raise RolloutGateError(
                f"Invalid rollout transition: '{current_phase}' -> '{target_phase}'"
            )

        reconcile = self.reconcile_memory_state()
        auth_checksum = compute_authoritative_checksum(self.memory.transport)
        eval_id = state.get("evaluation_report_id")
        eval_hash = state.get("evaluation_report_hash")
        approved_id = state.get("owner_approval_id")

        if target_phase == "production":
            if principal.agent_id != "owner":
                raise RolloutGateError(
                    "Transition to 'production' requires an authenticated owner principal"
                )
            if reconcile.status != "clean":
                raise RolloutGateError(
                    f"Cannot promote to production: reconciliation detected {reconcile.total_issues} issue(s)"
                )
            if not evaluation_report or not evaluation_report.get("all_gates_passed"):
                raise RolloutGateError(
                    "Cannot promote to production: passing MEM-07 evaluation report required"
                )
            if evaluation_report.get("dataset_owner_reviewed") is not True:
                raise RolloutGateError(
                    "Cannot promote to production: evaluation dataset has not been owner-reviewed (owner_reviewed=false)"
                )
            gates = evaluation_report.get("gate_results")
            if not gates or not all(gates.values()):
                raise RolloutGateError(
                    "Cannot promote to production: evaluation report has failing or missing gates"
                )
            try:
                recomputed = compute_report_hash(evaluation_report)
            except KeyError as exc:
                raise RolloutGateError(
                    f"Cannot promote to production: evaluation report is missing {exc}"
                ) from exc
            if recomputed != evaluation_report.get("report_hash"):
                raise RolloutGateError(
                    "Cannot promote to production: evaluation report hash does not match contents"
                )
            eval_id = str(evaluation_report["report_id"])
            eval_hash = str(evaluation_report["report_hash"])
            try:
                verified = self.memory._approvals.verify_approval(
                    approval_record,
                    required_scope="memory_rollout",
                    target_record_id=str(state["id"]),
                    required_authority="owner",
                    required_binding={"evaluation_report_hash": eval_hash},
                    now=now,
                )
            except ApprovalError as exc:
                raise RolloutGateError(f"Owner rollout approval required: {exc}") from exc
            approved_id = str(verified["id"])
            if self.memory.transport.exists(f"{CONSUMED_APPROVALS_PREFIX}/{approved_id}.json"):
                raise RolloutGateError(f"Approval replay rejected: {approved_id} was already used")

        mode_map = {
            "legacy": "legacy",
            "shadow": "shadow",
            "pilot": "hybrid",
            "production": "hybrid",
            "rolled_back": "legacy",
        }
        ts = _utc_now_iso()
        history = list(state.get("transition_history", []))
        history.append(
            {
                "from_phase": current_phase,
                "to_phase": target_phase,
                "actor_id": principal.agent_id,
                "timestamp": ts,
                "reason": reason,
                "approval_id": approved_id if target_phase == "production" else None,
                "evaluation_report_hash": eval_hash if target_phase == "production" else None,
            }
        )
        new_state = {
            **state,
            "status": target_phase,
            "phase": target_phase,
            "active_retrieval_mode": mode_map[target_phase],
            "evaluation_report_id": eval_id,
            "evaluation_report_hash": eval_hash,
            "owner_approval_id": approved_id,
            "authoritative_checksum": auth_checksum,
            "reconciliation_status": reconcile.status,
            "updated_at": ts,
            "record_version": int(state["record_version"]) + 1,
            "approval_status": "approved" if target_phase == "production" else state["approval_status"],
            "transition_history": history,
        }
        self.memory._validator.validate_record(new_state, "rollout-state")

        def _persist_state(tx: Any) -> dict[str, Any]:
            if approved_id is not None:
                tx.write_json(
                    f"{CONSUMED_APPROVALS_PREFIX}/{approved_id}.json",
                    {"approval_id": approved_id, "consumed_at": ts, "consumed_by": principal.agent_id},
                )
            tx.write_json(ROLLOUT_STATE_PATH, new_state)
            return new_state

        self.memory.consistency.execute_mutation(
            actor_id=principal.agent_id,
            operation=f"rollout_{target_phase}",
            resource_type="rollout_state",
            resource_id=str(new_state["id"]),
            classification="internal",
            fn=_persist_state,
            advance_epoch=False,
        )
        self.memory._invalidate_cache(f"rollout:{current_phase}->{target_phase}")
        self._audit(principal.agent_id, f"rollout_{target_phase}", new_state, "allowed", approved_id or "")
        return new_state

    def capture_pre_rollout_snapshot(self) -> tuple[dict[str, dict[str, Any]], str]:
        snap = snapshot_prefixes(self.memory.transport, ALLOWED_DERIVED_PREFIXES)
        checksum = compute_authoritative_checksum(self.memory.transport)
        return snap, checksum

    def rollback(
        self,
        snapshot: dict[str, dict[str, Any]],
        *,
        expected_authoritative_checksum: str,
        actor: ActorPrincipal,
        reason: str,
        force_overwrite: bool = False,
    ) -> dict[str, Any]:
        """Restore derived prefixes & revert retrieval path to legacy with zero authoritative data loss."""
        def _do_rollback(tx: Any) -> dict[str, Any]:
            checksum_before = compute_authoritative_checksum(self.memory.transport)
            skipped_newer: list[str] = []
            effective_snapshot = dict(snapshot)
            if not force_overwrite:
                for prefix in ALLOWED_DERIVED_PREFIXES:
                    norm = prefix.strip().strip("/")
                    for path in self.memory.transport.list_paths(f"{norm}/"):
                        is_review_state = path.startswith(REVIEW_STATE_PREFIXES)
                        if path in snapshot and not is_review_state:
                            continue
                        cur = self.memory.transport.read_json(path)
                        if cur == snapshot.get(path):
                            continue
                        # Only unreviewed compiled wiki output is discarded.
                        if path.startswith(WIKI_PREFIX) and cur.get("status") == "proposed":
                            continue
                        skipped_newer.append(path)
                        effective_snapshot[path] = cur
            restore_stats = restore_snapshot(
                self.memory.transport,
                effective_snapshot,
                actor=actor,
                authorizer=self.memory.authz,
                prefixes=ALLOWED_DERIVED_PREFIXES,
                writer=tx,
            )
            actual_checksum = compute_authoritative_checksum(self.memory.transport)
            if actual_checksum != checksum_before:
                raise RolloutGateError(
                    "Authoritative data checksum changed during rollback! Immediate owner investigation required."
                )
            state = self.transition_phase("rolled_back", actor=actor, reason=reason)
            return {
                "state": state,
                "restore_stats": restore_stats,
                "skipped_newer_records": sorted(skipped_newer),
                "authoritative_checksum_verified": True,
                "authoritative_checksum": actual_checksum,
                "authoritative_drift_since_snapshot": actual_checksum
                != expected_authoritative_checksum,
            }

        result, _ = self.memory.consistency.execute_mutation(
            actor_id=actor.agent_id,
            operation="rollback",
            resource_type="rollout_state",
            resource_id="ROL-000001",
            classification="internal",
            fn=_do_rollback,
            advance_epoch=False,
        )
        self.memory._invalidate_cache("rollout_rollback")
        self._audit(actor.agent_id, "rollback", result["state"], "rolled_back", "")
        return result

    def _audit(
        self, actor_id: str, operation: str, state: dict[str, Any], decision: str, approval_id: str
    ) -> None:
        try:
            self.memory.audit.log_event(
                actor_id=actor_id,
                operation=operation,
                resource_type="rollout_state",
                resource_id=str(state["id"]),
                classification="internal",
                result="allowed",
                reason_code=operation.upper(),
                decision=decision,
                approval_id=approval_id,
                record_version=int(state["record_version"]),
            )
        except TypeError:
            self.memory.audit.log_event(
                actor_id=actor_id,
                operation=operation,
                resource_type="rollout_state",
                resource_id=str(state["id"]),
                classification="internal",
                result="allowed",
                reason_code=operation.upper(),
                record_version=int(state["record_version"]),
            )
