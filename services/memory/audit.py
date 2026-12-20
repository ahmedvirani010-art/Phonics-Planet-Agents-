"""Provenance and access audit logger with automatic secret redaction."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import UTC, datetime

from core.execution_context import ExecutionContext
from core.logging import get_logger, redact_secrets
from services.memory.contracts import MemoryAccessEvent


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


class MemoryAuditLogger:
    """Records immutable, secret-redacted access and mutation events with provenance."""

    def __init__(
        self,
        *,
        sink: Callable[[MemoryAccessEvent], None] | None = None,
        extra_secrets: Iterable[str] = (),
        logger_name: str = "phonics_planet.memory_audit",
    ) -> None:
        self._sink = sink
        self._extra_secrets = tuple(s for s in extra_secrets if s)
        self._logger = get_logger(logger_name, extra_secrets=self._extra_secrets)
        self._events: list[MemoryAccessEvent] = []

    def _scrub(self, value: str | None) -> str:
        if not value:
            return ""
        return redact_secrets(str(value), self._extra_secrets)

    def record(
        self,
        ctx: ExecutionContext,
        *,
        operation: str,
        tier: str,
        record_id: str,
        layer: str = "",
        allowed: bool,
        ok: bool,
        error_code: str | None = None,
        idempotent_replay: bool = False,
        provenance_summary: str = "",
    ) -> MemoryAccessEvent:
        """Emit and store a secret-redacted MemoryAccessEvent without logging raw payloads."""
        event = MemoryAccessEvent(
            timestamp=_utc_now_iso(),
            agent_id=self._scrub(ctx.agent_id),
            execution_id=self._scrub(ctx.execution_id),
            correlation_id=self._scrub(ctx.correlation_id),
            task_id=self._scrub(ctx.task_id) if ctx.task_id else None,
            initiative_id=self._scrub(ctx.initiative_id) if ctx.initiative_id else None,
            operation=self._scrub(operation),
            tier=self._scrub(tier),
            record_id=self._scrub(record_id),
            layer=self._scrub(layer),
            allowed=allowed,
            ok=ok,
            error_code=self._scrub(error_code) if error_code else None,
            idempotent_replay=idempotent_replay,
            provenance_summary=self._scrub(provenance_summary),
        )
        self._events.append(event)
        if self._sink is not None:
            self._sink(event)

        self._logger.info(
            "op=%s tier=%s record_id=%s layer=%s agent=%s exec=%s corr=%s "
            "allowed=%s ok=%s replay=%s error=%s provenance=%s",
            event.operation,
            event.tier,
            event.record_id,
            event.layer,
            event.agent_id,
            event.execution_id,
            event.correlation_id,
            event.allowed,
            event.ok,
            event.idempotent_replay,
            event.error_code or "-",
            event.provenance_summary or "-",
        )
        return event

    @property
    def events(self) -> tuple[MemoryAccessEvent, ...]:
        """Immutable snapshot of all recorded events."""
        return tuple(self._events)

    def history_for_record(self, record_id: str) -> tuple[MemoryAccessEvent, ...]:
        """Return all recorded access/write events matching record_id."""
        scrubbed = self._scrub(record_id)
        return tuple(e for e in self._events if e.record_id == scrubbed)
