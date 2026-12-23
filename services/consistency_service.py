"""Cross-agent memory consistency coordinator and shared epoch guard (MEM-08).

Ensures all agents observe a single canonical memory state, enforces mandatory atomic
writer locking (`WriterLockBackend`), prevents stale-context overwrites, performs
classification-aware conflict detection and governed conflict resolution, routes
conflicts for review, compensates failed multi-step writes, and synchronously
invalidates cached context on every committed mutation.
"""

from __future__ import annotations

import copy
import hashlib
import inspect
import json
import threading
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from core.exceptions import (
    ConcurrencyConflictError,
    DriveMemoryError,
    DriveUnavailableError,
    MemoryConflictError,
    PermissionDeniedError,
    SchemaValidationError,
    StaleContextError,
)
from core.identity import ActorPrincipal
from core.timeutil import utc_now_iso as _utc_now_iso
from services.memory_authz import WRITE_ACTION
from services.memory_service import SHARED_KNOWLEDGE_PREFIX, MemoryService
from services.memory_taxonomy import ORPHAN_MARKER
from services.observation_learning_service import _has_contradiction
from services.writer_lock import (
    AtomicFileLeaseLock,
    LeaseRecord,
    ManagedLeaseSession,
    WriterLockBackend,
    _lock_key,
    shared_writer_leases,
    tracked,
)

MEMORY_EPOCH_PATH = "10 - Governance/Memory-Epoch.json"
IDEMPOTENCY_PREFIX = "10 - Governance/Idempotency"
STAGING_PREFIX = "11 - Staging and Review"
CONFLICTS_PREFIX = "02 - Shared Business Knowledge/Knowledge Graph/Conflicts"
DEFAULT_LEASE_TTL_SECONDS = 30.0


def _sanitize_key(key: str) -> str:
    cleaned = key.strip()
    if not cleaned or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
        raise ValueError(f"Invalid idempotency_key: {key!r}")
    return cleaned


def _record_payload_hash(record: dict[str, Any]) -> str:
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


MAX_LEASE_TTL_SECONDS = 300.0


def _require_fencing(operation: Callable[..., Any], path: str) -> None:
    """Refuse a transport that does not declare ``fencing_token``; never write unfenced instead."""
    try:
        declared = "fencing_token" in inspect.signature(operation).parameters
    except (TypeError, ValueError):
        declared = False
    if not declared:
        raise ConcurrencyConflictError(
            f"Transport does not support fencing tokens; refusing to change {path}."
        )


def _write_json_fenced(
    transport: Any, path: str, payload: dict[str, Any], fencing_token: int | None
) -> None:
    if fencing_token is None:
        transport.write_json(path, payload)
        return
    _require_fencing(transport.write_json, path)
    transport.write_json(path, payload, fencing_token=fencing_token)


def _delete_fenced(transport: Any, path: str, fencing_token: int | None) -> None:
    delete_fn = getattr(transport, "delete", None)
    if not callable(delete_fn):
        return
    if fencing_token is None:
        delete_fn(path)
        return
    _require_fencing(delete_fn, path)
    delete_fn(path, fencing_token=fencing_token)


class TransactionCompensationLog:
    """Tracks pre-mutation file states so partial failures restore exact prior state safely."""

    def __init__(
        self,
        transport: Any,
        *,
        fencing_token: int | None = None,
        session: ManagedLeaseSession | None = None,
    ) -> None:
        self._transport = transport
        self._fencing_token = fencing_token
        self._session = session
        self._pre_images: dict[str, dict[str, Any] | None] = {}
        self._order: list[str] = []
        self.orphaned_paths: list[str] = []
        self.unmarked_paths: list[str] = []

    def capture_pre_image(self, path: str) -> None:
        """Record the existing JSON at `path` (or None if absent) before first mutation."""
        if path in self._pre_images:
            return
        if self._transport.exists(path):
            self._pre_images[path] = copy.deepcopy(self._transport.read_json(path))
        else:
            self._pre_images[path] = None
        self._order.append(path)

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        """Verify active lease ownership if attached, capture pre-image, and write fenced."""
        if self._session is not None:
            self._session.verify_before_commit()
        self.capture_pre_image(path)
        _write_json_fenced(self._transport, path, payload, self._fencing_token)

    def delete(self, path: str) -> None:
        """Verify ownership, capture the pre-image, and delete fenced."""
        if self._session is not None:
            self._session.verify_before_commit()
        self.capture_pre_image(path)
        _delete_fenced(self._transport, path, self._fencing_token)

    def rollback(self) -> bool:
        """Restore touched paths in reverse order; returns True if stale fencing blocked rollback."""
        skipped_stale = False
        for path in reversed(self._order):
            prior = self._pre_images[path]
            try:
                try:
                    self._restore(path, prior)
                except DriveUnavailableError:
                    self._restore(path, prior)  # restoring twice is harmless; retry once
            except ConcurrencyConflictError:
                # Never overwrite a newer writer's committed state during stale rollback.
                skipped_stale = True
            except DriveUnavailableError:
                # Keep compensating the rest; this one needs manual cleanup.
                self.orphaned_paths.append(path)
                if prior is None:
                    self._archive_orphan(path)
        return skipped_stale

    def _restore(self, path: str, prior: dict[str, Any] | None) -> None:
        if prior is not None:
            _write_json_fenced(self._transport, path, copy.deepcopy(prior), self._fencing_token)
        elif self._transport.exists(path):
            _delete_fenced(self._transport, path, self._fencing_token)

    def _archive_orphan(self, path: str) -> None:
        """Mark an undeletable new record as archived so nothing treats it as memory."""
        try:
            marked = {
                **self._transport.read_json(path),
                "status": "archived",
                ORPHAN_MARKER: True,
            }
            _write_json_fenced(self._transport, path, marked, self._fencing_token)
        except (DriveMemoryError, FileNotFoundError):
            self.unmarked_paths.append(path)

    @property
    def orphan_reason_code(self) -> str:
        if self.unmarked_paths:
            return "ROLLBACK_INCOMPLETE_UNMARKED_ORPHAN"
        return "ROLLBACK_INCOMPLETE_ORPHANED_RECORD"


class CrossAgentConsistencyCoordinator:
    """Enforces cross-agent write consistency, atomic locking, fencing, epoch freshness, and audit.

    Concurrency & locking guarantees:
    - Mandatory atomic `WriterLockBackend` is required for every governed write.
    - Uses `AtomicFileLeaseLock` (`os.open` with `O_CREAT | O_EXCL`, Windows- and POSIX-safe)
      with owner-aware control guard recovery, heartbeat lease renewal (`ManagedLeaseSession`),
      transaction timeout enforcement, pre-commit ownership checks, and persistence-boundary
      fencing tokens.
    - Never treats read-then-write JSON checks on Drive as atomic locking: if a transport
      does not supply an atomic `WriterLockBackend` and no `coordination_lock_path` /
      `writer_lock` is configured, governed writes fail closed with `ConcurrencyConflictError`.
    - Because Google Drive via CLI lacks native multi-host atomic compare-and-swap (CAS),
      multi-host production deployments must route writes through a single-writer host
      (`SingleWriterDriveTransport(role="writer")`) or an external distributed lock backend
      implementing `WriterLockBackend`.
    """

    def __init__(
        self,
        memory_service: MemoryService,
        *,
        writer_lock: WriterLockBackend | None = None,
        coordination_lock_path: Path | None = None,
        lease_ttl_seconds: float = DEFAULT_LEASE_TTL_SECONDS,
        lock_wait_timeout_seconds: float = 0.0,
        auto_renew_lease: bool = True,
        lease_renew_interval_seconds: float | None = None,
        transaction_timeout_seconds: float | None = None,
    ) -> None:
        self.memory = memory_service
        self.coordination_lock_path = (
            Path(coordination_lock_path) if coordination_lock_path is not None else None
        )
        self.lease_ttl_seconds = lease_ttl_seconds
        self.lock_wait_timeout_seconds = lock_wait_timeout_seconds
        self.auto_renew_lease = auto_renew_lease
        self.lease_renew_interval_seconds = lease_renew_interval_seconds
        self.transaction_timeout_seconds = transaction_timeout_seconds
        self._writer_lock: WriterLockBackend | None = self._resolve_lock_backend(writer_lock)
        self._local = threading.local()

    def _resolve_lock_backend(
        self, explicit_lock: WriterLockBackend | None
    ) -> WriterLockBackend | None:
        if explicit_lock is not None:
            return tracked(explicit_lock)
        if self.coordination_lock_path is not None:
            return AtomicFileLeaseLock(self.coordination_lock_path)
        transport_lock = getattr(self.memory.transport, "writer_lock", None)
        if isinstance(transport_lock, WriterLockBackend):
            return transport_lock
        return None

    @property
    def writer_lock(self) -> WriterLockBackend | None:
        return self._writer_lock

    def require_writer_lock(self) -> WriterLockBackend:
        if self._writer_lock is None:
            raise ConcurrencyConflictError(
                "Governed write requires an atomic WriterLockBackend or coordination_lock_path; "
                "Google Drive transport does not provide native atomic locking."
            )
        return self._writer_lock

    @contextmanager
    def _acquire_writer_coordination(
        self,
        actor_id: str,
        *,
        wait_timeout_seconds: float | None = None,
    ) -> Iterator[ManagedLeaseSession]:
        """Acquire mandatory atomic writer lock with renewal session and re-entrancy."""
        active_session: ManagedLeaseSession | None = getattr(self._local, "active_session", None)
        active_depth: int = getattr(self._local, "active_depth", 0)
        if active_session is not None and active_depth > 0:
            self._local.active_depth = active_depth + 1
            try:
                yield active_session
            finally:
                self._local.active_depth -= 1
            return

        backend = self.require_writer_lock()
        # The store's own lock is the one DriveMemoryClient takes, so hold it too.
        store_lock = getattr(self.memory.transport, "writer_lock", None)
        if store_lock is not None and _lock_key(store_lock) == _lock_key(backend):
            store_lock = None
        timeout = (
            self.lock_wait_timeout_seconds
            if wait_timeout_seconds is None
            else wait_timeout_seconds
        )
        lease = backend.acquire(
            actor_id,
            ttl_seconds=self.lease_ttl_seconds,
            wait_timeout_seconds=timeout,
        )
        session = ManagedLeaseSession(
            backend,
            lease,
            ttl_seconds=self.lease_ttl_seconds,
            renew_interval_seconds=self.lease_renew_interval_seconds,
            transaction_timeout_seconds=self.transaction_timeout_seconds,
            auto_renew=self.auto_renew_lease,
        )
        self._local.active_session = session
        self._local.active_lease = lease
        self._local.active_depth = 1
        try:
            with shared_writer_leases((store_lock,), actor_id, wait_timeout_seconds=timeout):
                yield session
        finally:
            self._local.active_depth = 0
            self._local.active_lease = None
            self._local.active_session = None
            session.release_safely()

    def acquire_lease(
        self,
        *,
        actor_id: str,
        ttl_seconds: float | None = None,
        wait_timeout_seconds: float | None = None,
    ) -> LeaseRecord:
        """Take the writer lease, for at most MAX_LEASE_TTL_SECONDS so nobody can block writes."""
        backend = self.require_writer_lock()
        wanted = ttl_seconds if ttl_seconds is not None else self.lease_ttl_seconds
        return backend.acquire(
            actor_id,
            ttl_seconds=min(wanted, MAX_LEASE_TTL_SECONDS),
            wait_timeout_seconds=(
                self.lock_wait_timeout_seconds
                if wait_timeout_seconds is None
                else wait_timeout_seconds
            ),
        )

    def renew_lease(
        self,
        lease_id: str,
        *,
        actor_id: str,
        extend_seconds: float | None = None,
    ) -> dict[str, Any]:
        """Renew an active writer lease only if caller matches both lease_id and holder."""
        backend = self.require_writer_lock()
        renewed = backend.renew(
            lease_id,
            holder=actor_id,
            ttl_seconds=min(
                extend_seconds if extend_seconds is not None else self.lease_ttl_seconds,
                MAX_LEASE_TTL_SECONDS,
            ),
        )
        return renewed.to_dict()

    def release_lease(self, lease_id: str, *, actor_id: str) -> None:
        """Release a writer lease only if caller matches both lease_id and holder."""
        backend = self.require_writer_lock()
        backend.release(lease_id, holder=actor_id)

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
        fencing_token: int | None = None,
    ) -> int:
        current = 0
        persisted_token = 0
        if self.memory.transport.exists(MEMORY_EPOCH_PATH):
            raw = self.memory.transport.read_json(MEMORY_EPOCH_PATH)
            current = int(raw.get("epoch", 0))
            persisted_token = int(raw.get("fencing_token", 0))
        if expected_current_epoch is not None and current != expected_current_epoch:
            raise ConcurrencyConflictError(
                f"Epoch changed concurrently during commit: expected {expected_current_epoch}, found {current}"
            )
        if fencing_token is not None and fencing_token < persisted_token:
            raise ConcurrencyConflictError(
                f"Stale fencing token {fencing_token} < persisted epoch token {persisted_token}"
            )
        new_epoch = current + 1
        epoch_payload: dict[str, Any] = {
            "epoch": new_epoch,
            "updated_at": _utc_now_iso(),
            "updated_by": actor_id,
            "reason": reason,
            "record_id": record_id,
            "fencing_token": fencing_token if fencing_token is not None else persisted_token,
        }
        _write_json_fenced(self.memory.transport, MEMORY_EPOCH_PATH, epoch_payload, fencing_token)
        persisted = self.memory.transport.read_json(MEMORY_EPOCH_PATH)
        if int(persisted.get("epoch", -1)) != new_epoch:
            raise DriveMemoryError(f"Epoch write verification failed: expected {new_epoch}")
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
                # Fail closed: unclassified records are never exposed
                continue
            other_text = str(existing.get("statement") or existing.get("summary") or "")
            if other_text and _has_contradiction(statement, other_text):
                if reader is None or self.memory.authz.can_read(reader, cls):
                    visible_conflicts.append(str(existing["id"]))
                else:
                    has_hidden_conflict = True
        return visible_conflicts, has_hidden_conflict

    def execute_mutation(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        fn: Callable[[TransactionCompensationLog], Any],
        expected_consistency_epoch: int | None = None,
        advance_epoch: bool = True,
        audit_on_commit: bool = False,
        source_provenance: str = "",
    ) -> tuple[Any, int]:
        """Execute a multi-step durable mutation under mandatory writer lock & compensation."""
        is_outermost = getattr(self._local, "active_depth", 0) == 0
        with self._acquire_writer_coordination(actor_id) as session:
            cur_epoch = self.current_epoch()
            if expected_consistency_epoch is not None and expected_consistency_epoch < cur_epoch:
                self._audit(
                    actor_id=actor_id,
                    operation=operation,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    classification=classification,
                    result="denied",
                    reason_code="STALE_CONSISTENCY_EPOCH",
                    decision="denied",
                    epoch=cur_epoch,
                )
                raise StaleContextError(
                    f"Stale context epoch {expected_consistency_epoch} < current epoch {cur_epoch}; "
                    "re-retrieve canonical memory before mutating."
                )

            tx = TransactionCompensationLog(
                self.memory.transport,
                fencing_token=session.fencing_token,
                session=session,
            )
            try:
                result = fn(tx)
                session.verify_before_commit()
                if advance_epoch and is_outermost:
                    new_epoch = self.bump_epoch(
                        actor_id=actor_id,
                        reason=f"{operation}:{resource_type}",
                        record_id=resource_id,
                        expected_current_epoch=cur_epoch,
                        fencing_token=session.fencing_token,
                    )
                else:
                    new_epoch = self.current_epoch()
                    self.memory._invalidate_cache(f"{operation}:{resource_id}")
            except Exception as exc:
                skipped_stale = tx.rollback()
                reason_code = (
                    "ROLLBACK_SKIPPED_STALE_FENCING_TOKEN"
                    if skipped_stale
                    else f"MUTATION_FAILED:{type(exc).__name__}"
                )
                if tx.orphaned_paths:
                    reason_code = tx.orphan_reason_code
                self._audit(
                    actor_id=actor_id,
                    operation=operation,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    classification=classification,
                    result="error",
                    reason_code=reason_code,
                    decision="failed",
                    source_provenance=",".join(tx.orphaned_paths) or source_provenance,
                    epoch=cur_epoch,
                )
                raise

            if audit_on_commit:
                self._audit(
                    actor_id=actor_id,
                    operation=operation,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    classification=classification,
                    result="allowed",
                    reason_code="MUTATION_COMMITTED",
                    decision="allowed",
                    source_provenance=source_provenance,
                    epoch=new_epoch,
                )
            return result, new_epoch

    def governed_write(
        self,
        *,
        layer: str,
        schema_name: str,
        record: dict[str, Any],
        actor: ActorPrincipal,
        action: str = WRITE_ACTION,
        expected_consistency_epoch: int | None = None,
        route_conflicts_for_review: bool = True,
        idempotency_key: str | None = None,
        advance_epoch: bool = True,
    ) -> dict[str, Any]:
        """Full 10-step governed create: authz -> lock -> epoch -> conflict -> schema -> write/verify -> epoch -> cache -> audit -> compensate."""
        from services.memory_service import DrivePathBuilder

        cls = str(record.get("classification") or "internal")
        rid = str(record.get("id", "<missing>"))
        if DrivePathBuilder.is_protected_layer(layer):
            self._audit(
                actor_id=getattr(actor, "agent_id", "unknown"),
                operation="create_record",
                resource_type=schema_name,
                resource_id=rid,
                classification=str(record.get("classification") or "owner_only"),
                result="denied",
                reason_code="protected_layer_denied",
                decision="denied",
                source_provenance=layer,
            )
            raise PermissionDeniedError(f"Direct create prohibited in protected layer: {layer}")

        resource_path = (
            DrivePathBuilder.record_path(layer, rid) if rid != "<missing>" else DrivePathBuilder.normalize(layer)
        )
        validated_cls = self.memory._validate_write_classification(record.get("classification"))
        try:
            principal = self.memory.authz.authorize_write(
                actor,
                action=action,
                resource=resource_path,
                classification=validated_cls,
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
        is_outermost = getattr(self._local, "active_depth", 0) == 0

        with self._acquire_writer_coordination(principal.agent_id) as session:
            if safe_key:
                idem_path = f"{IDEMPOTENCY_PREFIX}/{safe_key}.json"
                if self.memory.transport.exists(idem_path) and not self.memory.transport.read_json(
                    idem_path
                ).get(ORPHAN_MARKER):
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
                    rec_path = str(cached.get("path") or f"{layer.strip().strip('/')}/{rid}.json")
                    return {
                        "status": "idempotent_replay",
                        "consistency_epoch": cached.get("consistency_epoch"),
                        "record_id": cached.get("record_id"),
                        "write_result": self.memory._build_write_result(
                            path=rec_path,
                            record_id=str(cached.get("record_id", rid)),
                            record_version=int(cached.get("record_version", record.get("record_version", 1))),
                        ),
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
                                record.get("statement")
                                or record.get("summary")
                                or record.get("title")
                                or "Pending"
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

            tx = TransactionCompensationLog(
                self.memory.transport,
                fencing_token=session.fencing_token,
                session=session,
            )
            try:
                write_res = self.memory._persist_new_record(
                    layer,
                    schema_name,
                    record,
                    principal=principal,
                    validated_cls=validated_cls,
                    tx=tx,
                )
                session.verify_before_commit()
                if advance_epoch and is_outermost:
                    new_epoch = self.bump_epoch(
                        actor_id=principal.agent_id,
                        reason=f"write:{schema_name}",
                        record_id=rid,
                        expected_current_epoch=cur_epoch,
                        fencing_token=session.fencing_token,
                    )
                else:
                    new_epoch = cur_epoch
                    self.memory._invalidate_cache(f"record_created:{rid}")

                if safe_key:
                    tx.write_json(
                        f"{IDEMPOTENCY_PREFIX}/{safe_key}.json",
                        {
                            "idempotency_key": safe_key,
                            "actor_id": principal.agent_id,
                            "classification": cls,
                            "payload_hash": payload_hash,
                            "record_id": rid,
                            "record_version": write_res.record_version,
                            "path": write_res.path,
                            "consistency_epoch": new_epoch,
                            "recorded_at": _utc_now_iso(),
                        },
                    )
            except Exception as exc:
                skipped_stale = tx.rollback()
                reason_code = (
                    "ROLLBACK_SKIPPED_STALE_FENCING_TOKEN"
                    if skipped_stale
                    else f"WRITE_FAILED:{type(exc).__name__}"
                )
                if tx.orphaned_paths:
                    reason_code = tx.orphan_reason_code
                self._audit(
                    actor_id=principal.agent_id,
                    operation="governed_write",
                    resource_type=schema_name,
                    resource_id=rid,
                    classification=cls,
                    result="error",
                    reason_code=reason_code,
                    decision="failed",
                    source_provenance=",".join(tx.orphaned_paths) or f"{layer}/{rid}.json",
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
                source_provenance=write_res.path,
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
        action: str = WRITE_ACTION,
        expected_consistency_epoch: int | None = None,
        idempotency_key: str | None = None,
        advance_epoch: bool = True,
    ) -> dict[str, Any]:
        """Full 10-step governed update with pre-image checkpoint compensation on any failure."""
        from services.memory_service import DrivePathBuilder

        cls = str(updated_record.get("classification") or "internal")
        if DrivePathBuilder.is_protected_layer(layer):
            self._audit(
                actor_id=getattr(actor, "agent_id", "unknown"),
                operation="update_record",
                resource_type=schema_name,
                resource_id=record_id,
                classification=str(updated_record.get("classification") or "owner_only"),
                result="denied",
                reason_code="protected_layer_denied",
                decision="denied",
                source_provenance=layer,
            )
            raise PermissionDeniedError(
                f"Direct overwrite prohibited in protected layer '{layer}'; "
                "submit CHG-* via 11 - Staging and Review."
            )

        if updated_record.get("id") != record_id:
            raise ValueError(
                f"Updated record id '{updated_record.get('id')}' does not match target '{record_id}'"
            )

        resource_path = DrivePathBuilder.record_path(layer, record_id)
        try:
            principal = self.memory.authz.authorize_write(
                actor,
                action=action,
                resource=resource_path,
                update=True,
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

        safe_key = _sanitize_key(idempotency_key) if idempotency_key else None
        payload_hash = _record_payload_hash(updated_record)
        is_outermost = getattr(self._local, "active_depth", 0) == 0

        with self._acquire_writer_coordination(principal.agent_id) as session:
            if safe_key:
                idem_path = f"{IDEMPOTENCY_PREFIX}/{safe_key}.json"
                if self.memory.transport.exists(idem_path) and not self.memory.transport.read_json(
                    idem_path
                ).get(ORPHAN_MARKER):
                    cached = self.memory.transport.read_json(idem_path)
                    if cached.get("actor_id") and cached.get("actor_id") != principal.agent_id:
                        raise PermissionDeniedError("Idempotency key is bound to a different actor.")
                    if cached.get("payload_hash") and cached.get("payload_hash") != payload_hash:
                        raise ConcurrencyConflictError(
                            f"Idempotency key '{safe_key}' was already used with a different payload."
                        )
                    rec_path = str(cached.get("path") or resource_path)
                    return {
                        "status": "idempotent_replay",
                        "consistency_epoch": cached.get("consistency_epoch"),
                        "record_id": record_id,
                        "write_result": self.memory._build_write_result(
                            path=rec_path,
                            record_id=record_id,
                            record_version=int(cached.get("record_version", expected_version + 1)),
                            checkpoint_path=cached.get("checkpoint_path"),
                        ),
                    }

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

            tx = TransactionCompensationLog(
                self.memory.transport,
                fencing_token=session.fencing_token,
                session=session,
            )
            try:
                write_res = self.memory._persist_updated_record(
                    layer,
                    schema_name,
                    record_id,
                    updated_record,
                    expected_version,
                    principal=principal,
                    action=action,
                    tx=tx,
                )
                session.verify_before_commit()
                if advance_epoch and is_outermost:
                    new_epoch = self.bump_epoch(
                        actor_id=principal.agent_id,
                        reason=f"update:{schema_name}",
                        record_id=record_id,
                        expected_current_epoch=cur_epoch,
                        fencing_token=session.fencing_token,
                    )
                else:
                    new_epoch = cur_epoch
                    self.memory._invalidate_cache(f"record_updated:{record_id}")

                if safe_key:
                    tx.write_json(
                        f"{IDEMPOTENCY_PREFIX}/{safe_key}.json",
                        {
                            "idempotency_key": safe_key,
                            "actor_id": principal.agent_id,
                            "classification": cls,
                            "payload_hash": payload_hash,
                            "record_id": record_id,
                            "record_version": write_res.record_version,
                            "path": write_res.path,
                            "checkpoint_path": write_res.checkpoint_path,
                            "consistency_epoch": new_epoch,
                            "recorded_at": _utc_now_iso(),
                        },
                    )
            except Exception as exc:
                skipped_stale = tx.rollback()
                reason_code = (
                    "ROLLBACK_SKIPPED_STALE_FENCING_TOKEN"
                    if skipped_stale
                    else f"UPDATE_FAILED:{type(exc).__name__}"
                )
                if tx.orphaned_paths:
                    reason_code = tx.orphan_reason_code
                self._audit(
                    actor_id=principal.agent_id,
                    operation="governed_update",
                    resource_type=schema_name,
                    resource_id=record_id,
                    classification=cls,
                    result="error",
                    reason_code=reason_code,
                    decision="failed",
                    source_provenance=",".join(tx.orphaned_paths) or f"{layer}/{record_id}.json",
                    epoch=cur_epoch,
                )
                raise

            self._audit(
                actor_id=principal.agent_id,
                operation="governed_update",
                resource_type=schema_name,
                resource_id=record_id,
                classification=cls,
                result="allowed",
                reason_code="UPDATE_COMMITTED",
                decision="allowed",
                source_provenance=write_res.path,
                epoch=new_epoch,
            )
            return {
                "status": "updated",
                "write_result": write_res,
                "consistency_epoch": new_epoch,
            }

    def resolve_conflict(
        self,
        conflict_id: str,
        *,
        actor: ActorPrincipal,
        resolution_notes: str,
        winning_record_id: str | None = None,
        superseded_record_ids: list[str] | None = None,
        expected_consistency_epoch: int | None = None,
    ) -> dict[str, Any]:
        """Governed conflict resolution enforcing clearance, schema, epoch, audit, and compensation."""
        principal = self.memory.authz.authorize_write(
            actor,
            action=WRITE_ACTION,
            resource=f"{CONFLICTS_PREFIX}/{conflict_id}.json",
        )
        if principal.agent_id not in {"owner", "agent-chief-of-staff"}:
            raise PermissionDeniedError("Only owner or agent-chief-of-staff may resolve conflicts.")
        if not resolution_notes or not resolution_notes.strip():
            raise ValueError("resolution_notes must be non-empty.")

        conflict_path = f"{CONFLICTS_PREFIX}/{conflict_id}.json"
        reader = self.memory.authz.reader(principal)

        def _locate_record(rec_id: str) -> tuple[str | None, dict[str, Any] | None]:
            if rec_id.startswith("KB-"):
                p = f"{SHARED_KNOWLEDGE_PREFIX.rstrip('/')}/{rec_id}.json"
                if self.memory.transport.exists(p):
                    return p, self.memory.transport.read_json(p)
            elif rec_id.startswith("OBS-"):
                p = f"06 - Performance and Learning/Observations/{rec_id}.json"
                if self.memory.transport.exists(p):
                    return p, self.memory.transport.read_json(p)
            elif rec_id.startswith("DEC-"):
                p = f"05 - Decisions and Approvals/{rec_id}.json"
                if self.memory.transport.exists(p):
                    return p, self.memory.transport.read_json(p)
            elif rec_id.startswith("ENT-"):
                versions = self.memory.graph._load_entity_versions(rec_id)
                if versions:
                    latest = versions[-1]
                    return self.memory.graph._entity_version_path(
                        rec_id, int(latest["record_version"])
                    ), latest
            return None, None

        def _apply(tx: TransactionCompensationLog) -> dict[str, Any]:
            if not self.memory.transport.exists(conflict_path):
                raise FileNotFoundError(f"Conflict record not found: {conflict_id}")
            conflict = self.memory.transport.read_json(conflict_path)
            if conflict.get("status") == "resolved":
                return conflict

            claimed = {
                str(conflict.get("target_id", "")),
                *(str(cid) for cid in conflict.get("competing_claim_ids", [])),
            }
            named_ids = [*([winning_record_id] if winning_record_id else []), *(superseded_record_ids or [])]
            if any(rid not in claimed for rid in named_ids):
                raise PermissionDeniedError("Winner and superseded records must belong to the conflict.")

            involved_ids = list(
                dict.fromkeys(
                    [
                        str(conflict.get("target_id", "")),
                        *(str(cid) for cid in conflict.get("competing_claim_ids", [])),
                        *([winning_record_id] if winning_record_id else []),
                        *(superseded_record_ids or []),
                    ]
                )
            )
            max_cls = "internal"
            located: dict[str, tuple[str, dict[str, Any]]] = {}
            for rid in involved_ids:
                if not rid:
                    continue
                rpath, rdoc = _locate_record(rid)
                if rdoc is None or rpath is None:
                    named = rid in {winning_record_id, *(superseded_record_ids or [])}
                    if named or rid.startswith(("KB-", "OBS-", "DEC-", "ENT-")):
                        # Same opaque error as a clearance failure: existence is not disclosed.
                        raise PermissionDeniedError("An involved record is unavailable.")
                    continue
                rcls = rdoc.get("classification")
                if not rcls or not self.memory.authz.can_read(reader, rcls):
                    # Opaque denial: never disclose restricted record IDs or content
                    raise PermissionDeniedError(
                        "Conflict resolution requires higher clearance."
                    )
                max_cls = self.memory.authz.taxonomy.most_restrictive([max_cls, str(rcls)])
                located[rid] = (rpath, rdoc)

            if (
                max_cls in {"restricted", "owner_only"}
                and principal.agent_id != "owner"
            ):
                raise PermissionDeniedError(
                    "Conflicts involving restricted or owner_only records require owner resolution."
                )

            now_iso = _utc_now_iso()
            resolved_conflict: dict[str, Any] = {
                "conflict_id": str(conflict["conflict_id"]),
                "target_id": str(conflict["target_id"]),
                "competing_claim_ids": list(conflict["competing_claim_ids"]),
                "summary": str(conflict.get("summary", "")),
                "status": "resolved",
                "reviewer": principal.agent_id,
                "resolution_notes": resolution_notes.strip(),
                "detected_at": str(conflict["detected_at"]),
                "resolved_at": now_iso,
            }
            # Validate against provenance.schema.json#/$defs/conflict_record invariants
            if (
                not resolved_conflict["conflict_id"].startswith("CNF-")
                or len(resolved_conflict["competing_claim_ids"]) < 2
            ):
                raise SchemaValidationError(
                    "Invalid conflict_record structure during resolution",
                    schema_name="provenance#conflict_record",
                )
            tx.write_json(conflict_path, resolved_conflict)

            # Transition losing KB records to superseded if specified
            for lose_id in superseded_record_ids or []:
                if lose_id in located and lose_id.startswith("KB-"):
                    lpath, ldoc = located[lose_id]
                    updated_loser = {
                        **ldoc,
                        "status": "superseded",
                        "validation_status": "superseded",
                        "updated_at": now_iso,
                        "record_version": int(ldoc.get("record_version", 1)) + 1,
                    }
                    self.memory._validator.validate_record(updated_loser, "knowledge")
                    self.memory.policy.check(
                        principal.agent_id,
                        lpath,
                        record=updated_loser,
                        existing=ldoc,
                        schema_name="knowledge",
                    )
                    tx.write_json(lpath, updated_loser)

            # Restore winning disputed KB record to active if specified
            if winning_record_id and winning_record_id in located and winning_record_id.startswith("KB-"):
                wpath, wdoc = located[winning_record_id]
                if wdoc.get("status") == "disputed" or wdoc.get("validation_status") == "disputed":
                    updated_winner = {
                        **wdoc,
                        "status": "active",
                        "validation_status": "validated",
                        "updated_at": now_iso,
                        "record_version": int(wdoc.get("record_version", 1)) + 1,
                    }
                    self.memory._validator.validate_record(updated_winner, "knowledge")
                    self.memory.policy.check(
                        principal.agent_id,
                        wpath,
                        record=updated_winner,
                        existing=wdoc,
                        schema_name="knowledge",
                    )
                    tx.write_json(wpath, updated_winner)

            persisted = self.memory.transport.read_json(conflict_path)
            if persisted.get("status") != "resolved":
                raise DriveMemoryError(f"Conflict resolution verification failed for {conflict_id}")
            return persisted

        resolved, new_epoch = self.execute_mutation(
            actor_id=principal.agent_id,
            operation="resolve_conflict",
            resource_type="conflict_record",
            resource_id=conflict_id,
            classification="internal",
            fn=_apply,
            expected_consistency_epoch=expected_consistency_epoch,
            advance_epoch=True,
            audit_on_commit=True,
            source_provenance=conflict_path,
        )
        return {
            "status": "resolved",
            "conflict": resolved,
            "consistency_epoch": new_epoch,
        }

    def verify_context_freshness(
        self, *, held_epoch: int, record_ids: list[str], caller: Any
    ) -> dict[str, Any]:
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
