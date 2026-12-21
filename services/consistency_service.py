"""Cross-agent memory consistency coordinator and shared epoch guard (MEM-08).

Ensures all agents observe a single canonical memory state, prevents stale-context
overwrites, detects duplicate entities and conflicting writes, routes conflicts for
review, and synchronously invalidates cached context on every mutation.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from core.exceptions import (
    ConcurrencyConflictError,
    DriveMemoryError,
    MemoryConflictError,
    PermissionDeniedError,
    StaleContextError,
)
from core.identity import ActorPrincipal
from services.memory_authz import WRITE_ACTION
from services.memory_service import SHARED_KNOWLEDGE_PREFIX, MemoryService
from services.observation_learning_service import _has_contradiction

MEMORY_EPOCH_PATH = "10 - Governance/Memory-Epoch.json"
WRITER_LEASE_PATH = "10 - Governance/Locks/consistency-writer.lock.json"
IDEMPOTENCY_PREFIX = "10 - Governance/Idempotency"
STAGING_PREFIX = "11 - Staging and Review"
DEFAULT_LEASE_TTL_SECONDS = 30.0


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _sanitize_key(key: str) -> str:
    cleaned = key.strip()
    if not cleaned or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
        raise ValueError(f"Invalid idempotency_key: {key!r}")
    return cleaned


def _record_payload_hash(record: dict[str, Any]) -> str:
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class CrossAgentConsistencyCoordinator:
    """Enforces cross-agent write consistency, epoch freshness, conflict routing, and audit.

    Concurrency model:
    - Uses a persisted writer lease record (`WRITER_LEASE_PATH`) in DriveTransport to coordinate
      separate service instances sharing the same transport.
    - Optionally acquires an OS-level `fcntl.flock` lock on `coordination_lock_path` for
      true multi-process serialization on a shared filesystem.
    - Does NOT rely on process-local `threading.Lock` as a substitute for distributed locking.
    - Because Google Drive via CLI does not provide native atomic compare-and-swap (CAS),
      multi-host distributed writes require an external single-writer orchestrator or lock service.
    """

    def __init__(
        self,
        memory_service: MemoryService,
        *,
        coordination_lock_path: Path | None = None,
        lease_ttl_seconds: float = DEFAULT_LEASE_TTL_SECONDS,
    ) -> None:
        self.memory = memory_service
        self.coordination_lock_path = coordination_lock_path
        self.lease_ttl_seconds = lease_ttl_seconds

    @contextmanager
    def _acquire_writer_coordination(self, actor_id: str) -> Iterator[str]:
        """Acquire optional cross-process OS lock + persisted DriveTransport writer lease."""
        lock_file = None
        if self.coordination_lock_path is not None:
            self.coordination_lock_path.parent.mkdir(parents=True, exist_ok=True)
            lock_file = self.coordination_lock_path.open("a+", encoding="utf-8")
            try:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            except Exception:
                lock_file.close()
                raise

        lease_id = f"LEASE-{uuid.uuid4().hex[:12].upper()}"
        now_dt = datetime.now(UTC)
        try:
            if self.memory.transport.exists(WRITER_LEASE_PATH):
                existing = self.memory.transport.read_json(WRITER_LEASE_PATH)
                exp_raw = existing.get("expires_at")
                if exp_raw:
                    exp_dt = datetime.fromisoformat(str(exp_raw))
                    if now_dt < exp_dt:
                        raise ConcurrencyConflictError(
                            f"Consistency writer lease held by '{existing.get('holder')}' "
                            f"until {exp_raw}"
                        )
            expires_at = (now_dt + timedelta(seconds=self.lease_ttl_seconds)).isoformat().replace(
                "+00:00", "Z"
            )
            self.memory.transport.write_json(
                WRITER_LEASE_PATH,
                {
                    "lease_id": lease_id,
                    "holder": actor_id,
                    "acquired_at": now_dt.isoformat().replace("+00:00", "Z"),
                    "expires_at": expires_at,
                },
            )
            verify = self.memory.transport.read_json(WRITER_LEASE_PATH)
            if verify.get("lease_id") != lease_id:
                raise ConcurrencyConflictError(
                    f"Writer lease race lost to '{verify.get('holder')}'"
                )
            yield lease_id
        finally:
            try:
                if self.memory.transport.exists(WRITER_LEASE_PATH):
                    cur = self.memory.transport.read_json(WRITER_LEASE_PATH)
                    if cur.get("lease_id") == lease_id:
                        delete_fn = getattr(self.memory.transport, "delete", None)
                        if callable(delete_fn):
                            delete_fn(WRITER_LEASE_PATH)
                        else:
                            # Expire immediately if transport does not support delete
                            self.memory.transport.write_json(
                                WRITER_LEASE_PATH,
                                {
                                    **cur,
                                    "expires_at": "1970-01-01T00:00:00Z",
                                },
                            )
            finally:
                if lock_file is not None:
                    try:
                        fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
                    finally:
                        lock_file.close()

    def current_epoch(self) -> int:
        if not self.memory.transport.exists(MEMORY_EPOCH_PATH):
            return 0
        raw = self.memory.transport.read_json(MEMORY_EPOCH_PATH)
        return int(raw.get("epoch", 0))

    def bump_epoch(
        self,
        *,
        actor_id: str,
        reason: str,
        record_id: str = "",
        expected_current_epoch: int | None = None,
    ) -> int:
        current = self.current_epoch()
        if expected_current_epoch is not None and current != expected_current_epoch:
            raise ConcurrencyConflictError(
                f"Epoch changed concurrently during commit: expected {expected_current_epoch}, found {current}"
            )
        new_epoch = current + 1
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
        persisted = self.memory.transport.read_json(MEMORY_EPOCH_PATH)
        if int(persisted.get("epoch", -1)) != new_epoch:
            raise DriveMemoryError(f"Epoch write verification failed: expected {new_epoch}")
        self.memory._invalidate_cache(f"epoch_{new_epoch}:{reason}")
        return new_epoch

    def renew_lease(
        self,
        lease_id: str,
        *,
        actor_id: str,
        extend_seconds: float | None = None,
    ) -> dict[str, Any]:
        """Renew an active writer lease only if caller matches both lease_id and holder."""
        if not self.memory.transport.exists(WRITER_LEASE_PATH):
            raise ConcurrencyConflictError("Cannot renew lease: no active lease exists.")
        cur = self.memory.transport.read_json(WRITER_LEASE_PATH)
        if cur.get("lease_id") != lease_id or cur.get("holder") != actor_id:
            raise PermissionDeniedError("Cannot renew another writer's lease.")
        now_dt = datetime.now(UTC)
        new_exp = (
            now_dt + timedelta(seconds=extend_seconds or self.lease_ttl_seconds)
        ).isoformat().replace("+00:00", "Z")
        renewed = {**cur, "expires_at": new_exp}
        self.memory.transport.write_json(WRITER_LEASE_PATH, renewed)
        return renewed

    def release_lease(self, lease_id: str, *, actor_id: str) -> None:
        """Release a writer lease only if caller matches both lease_id and holder."""
        if not self.memory.transport.exists(WRITER_LEASE_PATH):
            return
        cur = self.memory.transport.read_json(WRITER_LEASE_PATH)
        if cur.get("lease_id") != lease_id or cur.get("holder") != actor_id:
            raise PermissionDeniedError("Cannot release another writer's lease.")
        delete_fn = getattr(self.memory.transport, "delete", None)
        if callable(delete_fn):
            delete_fn(WRITER_LEASE_PATH)
        else:
            self.memory.transport.write_json(
                WRITER_LEASE_PATH, {**cur, "expires_at": "1970-01-01T00:00:00Z"}
            )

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

    def _detect_knowledge_conflicts(
        self,
        record: dict[str, Any],
        *,
        reader: Any = None,
    ) -> tuple[list[str], bool]:
        """Return (visible_conflict_ids, has_hidden_higher_cls_conflict).

        Records the reader is not cleared to access are never exposed by ID or content.
        """
        statement = str(record.get("statement") or record.get("decision") or "")
        if not statement:
            return [], False
        visible_conflicts: list[str] = []
        has_hidden_conflict = False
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
            cls = existing.get("classification")
            if not cls:
                # Fail closed: unclassified legacy records are never exposed
                continue
            other_text = str(existing.get("statement") or existing.get("summary") or "")
            if other_text and _has_contradiction(statement, other_text):
                if reader is None or self.memory.authz.can_read(reader, cls):
                    visible_conflicts.append(str(existing["id"]))
                else:
                    has_hidden_conflict = True
        return visible_conflicts, has_hidden_conflict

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

        safe_key = _sanitize_key(idempotency_key) if idempotency_key else None
        payload_hash = _record_payload_hash(record)

        with self._acquire_writer_coordination(principal.agent_id):
            if safe_key:
                idem_path = f"{IDEMPOTENCY_PREFIX}/{safe_key}.json"
                if self.memory.transport.exists(idem_path):
                    cached = self.memory.transport.read_json(idem_path)
                    if cached.get("actor_id") and cached.get("actor_id") != principal.agent_id:
                        self._audit(
                            actor_id=principal.agent_id,
                            operation="governed_write",
                            resource_type=schema_name,
                            resource_id=rid,
                            classification=cls,
                            result="denied",
                            reason_code="IDEMPOTENCY_ACTOR_MISMATCH",
                            decision="denied",
                        )
                        raise PermissionDeniedError(
                            "Idempotency key is bound to a different actor."
                        )
                    if cached.get("payload_hash") and cached.get("payload_hash") != payload_hash:
                        self._audit(
                            actor_id=principal.agent_id,
                            operation="governed_write",
                            resource_type=schema_name,
                            resource_id=rid,
                            classification=cls,
                            result="denied",
                            reason_code="IDEMPOTENCY_PAYLOAD_MISMATCH",
                            decision="denied",
                        )
                        raise ConcurrencyConflictError(
                            f"Idempotency key '{safe_key}' was already used with a different payload."
                        )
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
                reader = self.memory.authz.reader(principal)
                visible_conflicts, has_hidden_conflict = self._detect_knowledge_conflicts(
                    record, reader=reader
                )
                if visible_conflicts or has_hidden_conflict:
                    if route_conflicts_for_review:
                        review_id = f"CHG-{uuid.uuid4().int % 1_000_000:06d}"
                        now = _utc_now_iso()
                        req_authority = "owner" if has_hidden_conflict else "agent-chief-of-staff"
                        existing_info = (
                            f"Conflicts with existing record(s): {', '.join(visible_conflicts)}"
                            if visible_conflicts and not has_hidden_conflict
                            else "Higher-classification policy conflict requires owner review."
                            if not visible_conflicts
                            else f"Conflicts with accessible record(s): {', '.join(visible_conflicts)}; additional restricted review required."
                        )
                        chg_record: dict[str, Any] = {
                            "id": review_id,
                            "schema_version": "1.0.0",
                            "title": f"Conflict review for {rid}"[:200],
                            "status": "proposed",
                            "created_at": now,
                            "updated_at": now,
                            "created_by": principal.agent_id,
                            "owner": req_authority,
                            "approval_status": "pending",
                            "validation_status": "under_review",
                            "related_records": [rid, *visible_conflicts],
                            "evidence_refs": list(record.get("evidence_refs", [])),
                            "record_version": 1,
                            "affected_layer": layer,
                            "target_file_id": rid or "pending",
                            "current_version": int(record.get("record_version", 1)),
                            "existing_information": existing_info,
                            "proposed_replacement": str(
                                record.get("statement") or record.get("summary") or record.get("title") or "Pending"
                            ),
                            "reason": "Cross-agent conflict check routed write for review.",
                            "required_authority": req_authority,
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
                            source_provenance=",".join(visible_conflicts),
                            epoch=cur_epoch,
                        )
                        return {
                            "status": "routed_for_review",
                            "review_id": review_id,
                            "conflicting_record_ids": visible_conflicts,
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
                        source_provenance=",".join(visible_conflicts),
                        epoch=cur_epoch,
                    )
                    detail = (
                        f": {visible_conflicts}"
                        if visible_conflicts
                        else " (policy review required)."
                    )
                    raise MemoryConflictError(
                        f"Write for {rid} conflicts with existing authoritative records{detail}"
                    )

            write_res = None
            try:
                write_res = self.memory.create_record(
                    layer, schema_name, record, actor=principal, sync_epoch=False
                )
                new_epoch = self.bump_epoch(
                    actor_id=principal.agent_id,
                    reason=f"write:{schema_name}",
                    record_id=rid,
                    expected_current_epoch=cur_epoch,
                )
                if safe_key:
                    self.memory.transport.write_json(
                        f"{IDEMPOTENCY_PREFIX}/{safe_key}.json",
                        {
                            "idempotency_key": safe_key,
                            "actor_id": principal.agent_id,
                            "classification": cls,
                            "payload_hash": payload_hash,
                            "record_id": rid,
                            "consistency_epoch": new_epoch,
                            "recorded_at": _utc_now_iso(),
                        },
                    )
            except Exception as exc:
                # Compensating rollback if record was created before epoch/idempotency failure
                if write_res is not None:
                    delete_fn = getattr(self.memory.transport, "delete", None)
                    if callable(delete_fn) and self.memory.transport.exists(write_res.path):
                        delete_fn(write_res.path)
                self._audit(
                    actor_id=principal.agent_id,
                    operation="governed_write",
                    resource_type=schema_name,
                    resource_id=rid,
                    classification=cls,
                    result="error",
                    reason_code=f"WRITE_FAILED:{type(exc).__name__}",
                    decision="failed",
                    source_provenance=f"{layer}/{rid}.json",
                    epoch=cur_epoch,
                )
                raise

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

    def governed_update(
        self,
        *,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
        actor: ActorPrincipal,
        expected_consistency_epoch: int | None = None,
    ) -> dict[str, Any]:
        """Authorize, lock, epoch-check, conflict-check, update, and bump shared epoch."""
        cls = str(updated_record.get("classification", "internal"))
        try:
            principal = self.memory.authz.authorize_write(
                actor,
                action=WRITE_ACTION,
                resource=f"{layer}/{record_id}.json",
                classification=cls,
            )
        except PermissionDeniedError:
            self._audit(
                actor_id=getattr(actor, "agent_id", "unknown"),
                operation="governed_update",
                resource_type=schema_name,
                resource_id=record_id,
                classification=cls,
                result="denied",
                reason_code="UNAUTHORIZED_UPDATE",
                decision="denied",
            )
            raise

        with self._acquire_writer_coordination(principal.agent_id):
            cur_epoch = self.current_epoch()
            if expected_consistency_epoch is not None and expected_consistency_epoch < cur_epoch:
                self._audit(
                    actor_id=principal.agent_id,
                    operation="governed_update",
                    resource_type=schema_name,
                    resource_id=record_id,
                    classification=cls,
                    result="denied",
                    reason_code="STALE_CONSISTENCY_EPOCH",
                    decision="denied",
                    epoch=cur_epoch,
                )
                raise StaleContextError(
                    f"Stale context epoch {expected_consistency_epoch} < current epoch {cur_epoch}; "
                    "re-retrieve canonical memory before updating."
                )

            if schema_name == "knowledge":
                reader = self.memory.authz.reader(principal)
                visible_conflicts, has_hidden_conflict = self._detect_knowledge_conflicts(
                    updated_record, reader=reader
                )
                if visible_conflicts or has_hidden_conflict:
                    detail = (
                        f": {visible_conflicts}"
                        if visible_conflicts
                        else " (policy review required)."
                    )
                    self._audit(
                        actor_id=principal.agent_id,
                        operation="governed_update",
                        resource_type=schema_name,
                        resource_id=record_id,
                        classification=cls,
                        result="denied",
                        reason_code="CONFLICT_REJECTED",
                        decision="denied",
                        source_provenance=",".join(visible_conflicts),
                        epoch=cur_epoch,
                    )
                    raise MemoryConflictError(
                        f"Update for {record_id} conflicts with existing authoritative records{detail}"
                    )

            write_res = self.memory.update_record(
                layer,
                schema_name,
                record_id,
                updated_record,
                expected_version,
                actor=principal,
                sync_epoch=False,
            )
            new_epoch = self.bump_epoch(
                actor_id=principal.agent_id,
                reason=f"update:{schema_name}",
                record_id=record_id,
                expected_current_epoch=cur_epoch,
            )
            self._audit(
                actor_id=principal.agent_id,
                operation="governed_update",
                resource_type=schema_name,
                resource_id=record_id,
                classification=cls,
                result="allowed",
                reason_code="UPDATE_COMMITTED",
                decision="allowed",
                source_provenance=f"{layer}/{record_id}.json",
                epoch=new_epoch,
            )
            return {
                "status": "updated",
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
