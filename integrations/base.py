"""Common adapter contract, typed envelopes, provenance, and retry utilities."""

from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal, TypeVar

from core.exceptions import (
    IntegrationRateLimitError,
    IntegrationTimeoutError,
    IntegrationUnavailableError,
)

T = TypeVar("T")

SCHEMA_VERSION = "1.0.0"
ToolMode = Literal["read", "write"]
HealthState = Literal["healthy", "degraded", "unavailable", "unconfigured"]
ResultStatus = Literal["ok", "partial", "unsupported", "error"]


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO 8601 format."""
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class ToolCapability:
    """Describes a single verified operation exposed by an integration adapter."""

    capability_id: str
    provider: str
    operation: str
    mode: ToolMode
    requires_approval: bool
    description: str
    limitations: tuple[str, ...] = ()
    rate_limit_hint: str | None = None
    required_scopes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "capability_id": self.capability_id,
            "provider": self.provider,
            "operation": self.operation,
            "mode": self.mode,
            "requires_approval": self.requires_approval,
            "description": self.description,
            "limitations": list(self.limitations),
            "rate_limit_hint": self.rate_limit_hint,
            "required_scopes": list(self.required_scopes),
        }


@dataclass(frozen=True)
class Provenance:
    """Structured provenance attached to every external tool result."""

    provider: str
    capability_id: str
    request_id: str
    retrieved_at: str
    query_params: dict[str, Any] = field(default_factory=dict)
    source_url: str | None = None
    source_id: str | None = None
    data_only: bool = True
    limitations: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "capability_id": self.capability_id,
            "request_id": self.request_id,
            "retrieved_at": self.retrieved_at,
            "query_params": dict(self.query_params),
            "source_url": self.source_url,
            "source_id": self.source_id,
            "data_only": self.data_only,
            "limitations": list(self.limitations),
        }


@dataclass(frozen=True)
class ToolRequest:
    """Typed request envelope passed from an agent/workflow to ToolRegistry."""

    capability_id: str
    agent_id: str
    arguments: dict[str, Any] = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: f"req-{uuid.uuid4().hex[:12]}")
    task_id: str | None = None
    idempotency_key: str | None = None
    timeout_seconds: float = 30.0
    approval_record_id: str | None = None
    approval_record: dict[str, Any] | None = None
    correlation_id: str | None = None


@dataclass(frozen=True)
class ToolResult:
    """Typed result envelope returned by an adapter and validated by ToolRegistry."""

    capability_id: str
    provider: str
    request_id: str
    agent_id: str
    status: ResultStatus
    data: dict[str, Any]
    provenance: Provenance
    idempotency_key: str | None = None
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "capability_id": self.capability_id,
            "provider": self.provider,
            "request_id": self.request_id,
            "agent_id": self.agent_id,
            "status": self.status,
            "idempotency_key": self.idempotency_key,
            "warnings": list(self.warnings),
            "provenance": self.provenance.to_dict(),
            "data": dict(self.data),
        }


@dataclass(frozen=True)
class HealthStatus:
    """Health report for a single provider adapter."""

    provider: str
    state: HealthState
    message: str
    checked_at: str = field(default_factory=utc_now_iso)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AuditRecord:
    """Immutable, tamper-evident audit log entry emitted for every governed tool invocation."""

    request_id: str
    agent_id: str
    capability_id: str
    provider: str
    status: str
    duration_ms: float
    timestamp: str
    task_id: str | None = None
    authorization_result: str = "allowed"
    approval_record_id: str | None = None
    evidence_ref: str | None = None
    error_type: str | None = None
    error_message: str | None = None
    previous_hash: str = ""
    record_hash: str = ""


class IntegrationAdapter(ABC):
    """Abstract base class for all governed external integration adapters."""

    @property
    @abstractmethod
    def provider(self) -> str:
        """Canonical provider identifier (e.g., 'etsy', 'playwright', 'canva', 'profittree')."""

    @abstractmethod
    def discover_capabilities(self) -> tuple[ToolCapability, ...]:
        """Return only verified capabilities currently exposed by this adapter."""

    @abstractmethod
    def health_check(self) -> HealthStatus:
        """Report current connectivity/configuration health without exposing secrets."""

    @abstractmethod
    def invoke(self, request: ToolRequest) -> ToolResult:
        """Execute a single typed tool request and return a provenance-tagged ToolResult."""


def call_with_retry(
    fn: Callable[[], T],
    *,
    max_retries: int = 2,
    base_delay_seconds: float = 0.05,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> T:
    """Execute a callable with bounded exponential backoff on transient integration errors."""
    attempt = 0
    while True:
        try:
            return fn()
        except (IntegrationRateLimitError, IntegrationTimeoutError, IntegrationUnavailableError) as exc:
            if attempt >= max_retries:
                raise
            delay = base_delay_seconds * (2**attempt)
            if isinstance(exc, IntegrationRateLimitError) and exc.retry_after_seconds is not None:
                delay = min(max(exc.retry_after_seconds, 0.0), 60.0)
            if delay > 0:
                sleep_fn(delay)
            attempt += 1
