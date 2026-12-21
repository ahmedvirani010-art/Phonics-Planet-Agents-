"""Cross-agent memory consistency coordinator and shared epoch guard (MEM-08).

Ensures all agents observe a single canonical memory state, prevents stale-context
overwrites, detects duplicate entities and conflicting writes, routes conflicts for
review, and synchronously invalidates cached context on every mutation.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from core.exceptions import (
    MemoryConflictError,
    PermissionDeniedError,
    StaleContextError,
)
from core.identity import ActorPrincipal
from services.memory_authz import WRITE_ACTION
from services.memory_service import SHARED_KNOWLEDGE_PREFIX, MemoryService
from services.observation_learning_service import _has_contradiction

MEMORY_EPOCH_PATH = "10 - Governance/Memory-Epoch.json"
STAGING_PREFIX = "11 - Staging and Review"


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


class CrossAgentConsistencyCoordinator:
    """Enforces cross-agent write consistency, epoch freshness, conflict routing, and audit."""

    def __init__(self, memory_service: MemoryService) -> None:
        self.memory = memory_service

    def current_epoch(self) -> int:
        if not self.memory.transport.exists(MEMORY_EPOCH_PATH):
            return 0
        raw = self.memory.transport.read_json(MEMORY_EPOCH_PATH)
        return int(raw.get("epoch", 0))

    def bump_epoch(self, *, actor_id: str, reason: str, record_id: str = "") -> int:
        new_epoch = self.current_epoch() + 1
        self.memory.transport.write_json(
            MEMORY_EPOCH_PATH,
            {
                "epoch": new_epoch,
                "updated_at": _utc_now_iso(),
                "updated_by": actor_id,
                "reason": reason,
                "record_id": record_id,
            },
        )
        self.memory._invalidate_cache(f"epoch_{new_epoch}:{reason}")
        return new_epoch

    def _audit(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        result: str,
        reason_code: str,
        decision: str,
        source_provenance: str = "",
        epoch: int | None = None,
    ) -> None:
        try:
            self.memory.audit.log_event(
                actor_id=actor_id,
                operation=operation,
                resource_type=resource_type,
                resource_id=resource_id,
                classification=classification,
                result=result,
                reason_code=reason_code,
                source_reference=source_provenance,
                decision=decision,
                source_provenance=source_provenance,
                consistency_epoch=epoch if epoch is not None else self.current_epoch(),
            )
        except TypeError:
            self.memory.audit.log_event(
                actor_id=actor_id,
                operation=operation,
                resource_type=resource_type,
                resource_id=resource_id,
                classification=classification,
                result=result,
                reason_code=reason_code,
                source_reference=source_provenance,
            )

    def _detect_knowledge_conflicts(self, record: dict[str, Any]) -> list[str]:
        statement = str(record.get("statement") or record.get("decision") or "")
        if not statement:
            return []
        conflicts: list[str] = []
        for path in self.memory.transport.list_paths(SHARED_KNOWLEDGE_PREFIX):
            if (
                "/Compiled Wiki/" in path
                or "/Compiled Wiki History/" in path
                or "/Knowledge Graph/" in path
                or not path.endswith(".json")
            ):
                continue
            existing = self.memory.transport.read_json(path)
            if existing.get("id") == record.get("id"):
                continue
            if existing.get("status") in {"superseded", "archived"}:
                continue
            other_text = str(existing.get("statement") or existing.get("summary") or "")
            if other_text and _has_contradiction(statement, other_text):
                conflicts.append(str(existing["id"]))
        return conflicts

    def governed_write(
        self,
        *,
        layer: str,
        schema_name: str,
        record: dict[str, Any],
        actor: ActorPrincipal,
        expected_consistency_epoch: int | None = None,
        route_conflicts_for_review: bool = True,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Authorize, epoch-check, conflict-check, persist, bump epoch, and invalidate caches."""
        cls = str(record.get("classification", "internal"))
        rid = str(record.get("id", ""))
        try:
            principal = self.memory.authz.authorize_write(
                actor,
                action=WRITE_ACTION,
                resource=f"{layer}/{rid}.json" if rid else layer,
                classification=cls,
            )
        except PermissionDeniedError:
            self._audit(
                actor_id=getattr(actor, "agent_id", "unknown"),
                operation="governed_write",
                resource_type=schema_name,
                resource_id=rid,
                classification=cls,
                result="denied",
                reason_code="UNAUTHORIZED_WRITE",
                decision="denied",
            )
            raise

        if idempotency_key:
            idem_path = f"10 - Governance/Idempotency/{idempotency_key}.json"
            if self.memory.transport.exists(idem_path):
                cached = self.memory.transport.read_json(idem_path)
                return {
                    "status": "idempotent_replay",
                    "consistency_epoch": cached.get("consistency_epoch"),
                    "record_id": cached.get("record_id"),
                }

        cur_epoch = self.current_epoch()
        if expected_consistency_epoch is not None and expected_consistency_epoch < cur_epoch:
            self._audit(
                actor_id=principal.agent_id,
                operation="governed_write",
                resource_type=schema_name,
                resource_id=rid,
                classification=cls,
                result="denied",
                reason_code="STALE_CONSISTENCY_EPOCH",
                decision="denied",
                epoch=cur_epoch,
            )
            raise StaleContextError(
                f"Stale context epoch {expected_consistency_epoch} < current epoch {cur_epoch}; "
                "re-retrieve canonical memory before writing."
            )

        if schema_name == "knowledge":
            conflicting = self._detect_knowledge_conflicts(record)
            if conflicting:
                if route_conflicts_for_review:
                    review_id = f"CHG-{uuid.uuid4().int % 1_000_000:06d}"
                    now = _utc_now_iso()
                    chg_record: dict[str, Any] = {
                        "id": review_id,
                        "schema_version": "1.0.0",
                        "title": f"Conflict review for {rid}"[:200],
                        "status": "proposed",
                        "created_at": now,
                        "updated_at": now,
                        "created_by": principal.agent_id,
                        "owner": "agent-chief-of-staff",
                        "approval_status": "pending",
                        "validation_status": "under_review",
                        "related_records": [rid, *conflicting],
                        "evidence_refs": list(record.get("evidence_refs", [])),
                        "record_version": 1,
                        "affected_layer": layer,
                        "target_file_id": rid or "pending",
                        "current_version": int(record.get("record_version", 1)),
                        "existing_information": f"Conflicts with existing record(s): {', '.join(conflicting)}",
                        "proposed_replacement": str(
                            record.get("statement") or record.get("summary") or record.get("title") or "Pending"
                        ),
                        "reason": "Cross-agent conflict check routed write for review.",
                        "required_authority": "agent-chief-of-staff",
                    }
                    self.memory._validator.validate_record(chg_record, "change-proposal")
                    self.memory.transport.write_json(
                        f"{STAGING_PREFIX}/{review_id}.json",
                        chg_record,
                    )
                    self._audit(
                        actor_id=principal.agent_id,
                        operation="governed_write",
                        resource_type=schema_name,
                        resource_id=rid,
                        classification=cls,
                        result="denied",
                        reason_code="CONFLICT_ROUTED_FOR_REVIEW",
                        decision="routed_for_review",
                        source_provenance=",".join(conflicting),
                        epoch=cur_epoch,
                    )
                    return {
                        "status": "routed_for_review",
                        "review_id": review_id,
                        "conflicting_record_ids": conflicting,
                    }
                self._audit(
                    actor_id=principal.agent_id,
                    operation="governed_write",
                    resource_type=schema_name,
                    resource_id=rid,
                    classification=cls,
                    result="denied",
                    reason_code="CONFLICT_REJECTED",
                    decision="denied",
                    source_provenance=",".join(conflicting),
                    epoch=cur_epoch,
                )
                raise MemoryConflictError(
                    f"Write for {rid} conflicts with existing authoritative records: {conflicting}"
                )

        write_res = self.memory.create_record(layer, schema_name, record, actor=principal)
        new_epoch = self.bump_epoch(
            actor_id=principal.agent_id, reason=f"write:{schema_name}", record_id=rid
        )
        if idempotency_key:
            self.memory.transport.write_json(
                f"10 - Governance/Idempotency/{idempotency_key}.json",
                {
                    "idempotency_key": idempotency_key,
                    "record_id": rid,
                    "consistency_epoch": new_epoch,
                    "recorded_at": _utc_now_iso(),
                },
            )
        self._audit(
            actor_id=principal.agent_id,
            operation="governed_write",
            resource_type=schema_name,
            resource_id=rid,
            classification=cls,
            result="allowed",
            reason_code="WRITE_COMMITTED",
            decision="allowed",
            source_provenance=f"{layer}/{rid}.json",
            epoch=new_epoch,
        )
        return {
            "status": "written",
            "write_result": write_res,
            "consistency_epoch": new_epoch,
        }

    def verify_context_freshness(self, *, held_epoch: int, record_ids: list[str], caller: Any) -> dict[str, Any]:
        """Detect stale epochs, superseded instructions, and merged entity redirects."""
        from services.canonical_registry import CanonicalRegistry

        cur_epoch = self.current_epoch()
        registry = CanonicalRegistry.from_yaml()
        warnings: list[dict[str, Any]] = []
        for rid in record_ids:
            status = registry.resolve_ref(rid, memory_service=self.memory, caller=caller)
            if status.warning_code:
                warnings.append(
                    {
                        "record_id": rid,
                        "warning_code": status.warning_code,
                        "canonical_id": status.canonical_id,
                        "status": status.status,
                    }
                )
        return {
            "fresh": (held_epoch >= cur_epoch) and not warnings,
            "held_epoch": held_epoch,
            "current_epoch": cur_epoch,
            "warnings": warnings,
        }
