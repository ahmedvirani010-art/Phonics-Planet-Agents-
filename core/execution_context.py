"""Immutable execution context propagated across backend services."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _new_id() -> str:
    return uuid.uuid4().hex


@dataclass(frozen=True)
class ExecutionContext:
    """Carries standardized execution metadata across memory, governance, and workflow calls."""

    agent_id: str
    task_id: str | None = None
    initiative_id: str | None = None
    execution_id: str = field(default_factory=_new_id)
    correlation_id: str = field(default_factory=_new_id)
    environment: str = "development"
    started_at: str = field(default_factory=_utc_now_iso)

    def __post_init__(self) -> None:
        if not self.agent_id or not self.agent_id.strip():
            raise ValueError("ExecutionContext.agent_id must be a non-empty string")

    def with_task(self, task_id: str, initiative_id: str | None = None) -> ExecutionContext:
        """Return a derived context bound to a specific task (preserving correlation_id)."""
        return replace(
            self,
            task_id=task_id,
            initiative_id=initiative_id if initiative_id is not None else self.initiative_id,
        )

    def for_agent(self, agent_id: str) -> ExecutionContext:
        """Return a child context for a delegated agent (preserving correlation_id)."""
        return replace(
            self,
            agent_id=agent_id,
            execution_id=_new_id(),
            started_at=_utc_now_iso(),
        )

    def to_log_extra(self) -> dict[str, Any]:
        """Return structured fields suitable for logging adapters."""
        return {
            "agent_id": self.agent_id,
            "task_id": self.task_id,
            "initiative_id": self.initiative_id,
            "execution_id": self.execution_id,
            "correlation_id": self.correlation_id,
            "environment": self.environment,
        }
