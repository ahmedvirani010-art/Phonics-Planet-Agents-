"""Append-only structured audit-event logger for memory operations (MEM-04)."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime

from core.logging import get_logger, redact_secrets
from services.writer_lock import writer_lease


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class MemoryAuditEvent:
    """Structured, immutable audit event covering both successful and denied memory operations."""

    event_id: str
    timestamp: str
    actor_id: str
    operation: str
    resource_type: str
    resource_id: str
    classification: str
    result: str  # "allowed" | "denied" | "error"
    reason_code: str
    source_reference: str = ""
    correlation_id: str = ""
    record_version: int | None = None
    decision: str = ""
    reviewer_id: str = ""
    approval_id: str = ""
    source_provenance: str = ""
    consistency_epoch: int | None = None


class AppendOnlyMemoryAuditLogger:
    """In-process append-only audit logger with automatic secret redaction.

    Never logs credentials, API keys, session secrets, or raw payload contents.
    """

    def __init__(
        self,
        *,
        sink: Callable[[MemoryAuditEvent], None] | None = None,
        extra_secrets: Iterable[str] = (),
        logger_name: str = "phonics_planet.memory_audit",
    ) -> None:
        self._sink = sink
        self._extra_secrets = tuple(s for s in extra_secrets if s)
        self._logger = get_logger(logger_name, extra_secrets=self._extra_secrets)
        self._events: list[MemoryAuditEvent] = []

    def _scrub(self, value: str | None) -> str:
        if not value:
            return ""
        return redact_secrets(str(value), self._extra_secrets)

    def log_event(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        result: str,
        reason_code: str,
        source_reference: str = "",
        correlation_id: str = "",
        record_version: int | None = None,
        decision: str = "",
        reviewer_id: str = "",
        approval_id: str = "",
        source_provenance: str = "",
        consistency_epoch: int | None = None,
    ) -> MemoryAuditEvent:
        """Append a secret-redacted MemoryAuditEvent and forward to sink/logger."""
        event = MemoryAuditEvent(
            event_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
            timestamp=_utc_now_iso(),
            actor_id=self._scrub(actor_id) or "anonymous",
            operation=self._scrub(operation),
            resource_type=self._scrub(resource_type),
            resource_id=self._scrub(resource_id),
            classification=self._scrub(classification) or "unknown",
            result=self._scrub(result),
            reason_code=self._scrub(reason_code),
            source_reference=self._scrub(source_reference),
            correlation_id=self._scrub(correlation_id) or uuid.uuid4().hex[:12],
            record_version=record_version,
            decision=self._scrub(decision),
            reviewer_id=self._scrub(reviewer_id),
            approval_id=self._scrub(approval_id),
            source_provenance=self._scrub(source_provenance),
            consistency_epoch=consistency_epoch,
        )
        self._events.append(event)
        if self._sink is not None:
            self._sink(event)
        self._logger.info(
            "event_id=%s actor=%s op=%s type=%s resource=%s cls=%s result=%s reason=%s "
            "ref=%s corr=%s ver=%s decision=%s",
            event.event_id,
            event.actor_id,
            event.operation,
            event.resource_type,
            event.resource_id,
            event.classification,
            event.result,
            event.reason_code,
            event.source_reference or "-",
            event.correlation_id,
            event.record_version if event.record_version is not None else "-",
            event.decision or "-",
        )
        return event

    def list_events(
        self,
        *,
        actor_id: str | None = None,
        resource_id: str | None = None,
        operation: str | None = None,
    ) -> tuple[MemoryAuditEvent, ...]:
        """Return an immutable snapshot of matching audit events."""
        return tuple(
            e
            for e in self._events
            if (actor_id is None or e.actor_id == actor_id)
            and (resource_id is None or e.resource_id == resource_id)
            and (operation is None or e.operation == operation)
        )


DEFAULT_AUDIT_LOG_PREFIX = "10 - Governance/Audit Log"


def _event_to_dict(event: MemoryAuditEvent) -> dict[str, object]:
    return {
        "event_id": event.event_id,
        "timestamp": event.timestamp,
        "actor_id": event.actor_id,
        "operation": event.operation,
        "resource_type": event.resource_type,
        "resource_id": event.resource_id,
        "classification": event.classification,
        "result": event.result,
        "reason_code": event.reason_code,
        "source_reference": event.source_reference,
        "correlation_id": event.correlation_id,
        "record_version": event.record_version,
        "decision": event.decision,
        "reviewer_id": event.reviewer_id,
        "approval_id": event.approval_id,
        "source_provenance": event.source_provenance,
        "consistency_epoch": event.consistency_epoch,
    }


def _event_from_dict(raw: dict[str, object]) -> MemoryAuditEvent:
    raw_ver = raw.get("record_version")
    raw_epoch = raw.get("consistency_epoch")
    return MemoryAuditEvent(
        event_id=str(raw["event_id"]),
        timestamp=str(raw["timestamp"]),
        actor_id=str(raw["actor_id"]),
        operation=str(raw["operation"]),
        resource_type=str(raw["resource_type"]),
        resource_id=str(raw["resource_id"]),
        classification=str(raw["classification"]),
        result=str(raw["result"]),
        reason_code=str(raw["reason_code"]),
        source_reference=str(raw.get("source_reference") or ""),
        correlation_id=str(raw.get("correlation_id") or ""),
        record_version=int(raw_ver) if isinstance(raw_ver, int) else None,
        decision=str(raw.get("decision") or ""),
        reviewer_id=str(raw.get("reviewer_id") or ""),
        approval_id=str(raw.get("approval_id") or ""),
        source_provenance=str(raw.get("source_provenance") or ""),
        consistency_epoch=int(raw_epoch) if isinstance(raw_epoch, int) else None,
    )


class DriveAuditLogger(AppendOnlyMemoryAuditLogger):
    """Durable, append-only audit logger persisted to Google Drive via DriveTransport.

    Each event is written as an immutable JSON record (`<prefix>/<timestamp>-<event_id>.json`)
    after secret redaction. If Drive persistence fails, `DriveMemoryError` is raised when
    `fail_closed=True` so audit loss is never silently hidden.
    """

    def __init__(
        self,
        transport: object,
        *,
        audit_prefix: str = DEFAULT_AUDIT_LOG_PREFIX,
        fail_closed: bool = True,
        extra_secrets: Iterable[str] = (),
        logger_name: str = "phonics_planet.memory_audit",
    ) -> None:
        super().__init__(extra_secrets=extra_secrets, logger_name=logger_name)
        self._transport = transport
        self._prefix = audit_prefix.strip().strip("/")
        self._fail_closed = fail_closed
        self.write_failures: list[tuple[str, str]] = []

    def _event_path(self, event: MemoryAuditEvent) -> str:
        ts_slug = event.timestamp.replace(":", "").replace("-", "").replace(".", "")
        return f"{self._prefix}/{ts_slug}-{event.event_id}.json"

    def log_event(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        result: str,
        reason_code: str,
        source_reference: str = "",
        correlation_id: str = "",
        record_version: int | None = None,
        decision: str = "",
        reviewer_id: str = "",
        approval_id: str = "",
        source_provenance: str = "",
        consistency_epoch: int | None = None,
    ) -> MemoryAuditEvent:
        from core.exceptions import ConcurrencyConflictError, DriveMemoryError

        event = super().log_event(
            actor_id=actor_id,
            operation=operation,
            resource_type=resource_type,
            resource_id=resource_id,
            classification=classification,
            result=result,
            reason_code=reason_code,
            source_reference=source_reference,
            correlation_id=correlation_id,
            record_version=record_version,
            decision=decision,
            reviewer_id=reviewer_id,
            approval_id=approval_id,
            source_provenance=source_provenance,
            consistency_epoch=consistency_epoch,
        )
        path = self._event_path(event)
        try:
            if self._transport.exists(path):  # type: ignore[attr-defined]
                raise ConcurrencyConflictError(
                    f"Append-only audit violation: event path already exists: {path}"
                )
            # Denials and reads are logged outside any write, so no lease is held yet.
            lock = getattr(self._transport, "writer_lock", None)
            needs_lease = getattr(self._transport, "requires_lease", False)
            with writer_lease(
                lock if needs_lease else None,
                actor_id,
                wait_timeout_seconds=5.0,
                independent=True,
            ):
                self._transport.write_json(path, _event_to_dict(event))  # type: ignore[attr-defined]
            persisted = self._transport.read_json(path)  # type: ignore[attr-defined]
            if persisted.get("event_id") != event.event_id:
                raise DriveMemoryError(f"Audit write verification failed for {path}")
        except Exception as exc:
            self.write_failures.append((event.event_id, self._scrub(str(exc))))
            if self._fail_closed:
                raise DriveMemoryError(
                    f"Durable audit persistence failed for '{event.event_id}': {self._scrub(str(exc))}"
                ) from exc
        return event

    def list_events(
        self,
        *,
        actor_id: str | None = None,
        resource_id: str | None = None,
        operation: str | None = None,
    ) -> tuple[MemoryAuditEvent, ...]:
        """Reload immutable audit events from DriveTransport so history survives restarts."""
        paths = self._transport.list_paths(f"{self._prefix}/")  # type: ignore[attr-defined]
        events: list[MemoryAuditEvent] = []
        for path in paths:
            raw = self._transport.read_json(path)  # type: ignore[attr-defined]
            ev = _event_from_dict(raw)
            if (
                (actor_id is None or ev.actor_id == actor_id)
                and (resource_id is None or ev.resource_id == resource_id)
                and (operation is None or ev.operation == operation)
            ):
                events.append(ev)
        return tuple(events)
