"""Append-only structured audit-event logger for memory operations (MEM-04)."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime

from core.logging import get_logger, redact_secrets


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
        )
        self._events.append(event)
        if self._sink is not None:
            self._sink(event)
        self._logger.info(
            "event_id=%s actor=%s op=%s type=%s resource=%s cls=%s result=%s reason=%s "
            "ref=%s corr=%s ver=%s",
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
