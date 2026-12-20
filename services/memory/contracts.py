"""Versioned contracts, typed payloads, and adapter protocol for the layered memory service."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Generic, Protocol, TypeVar

from core.exceptions import (
    CheckpointError,
    ConcurrencyConflictError,
    DriveUnavailableError,
    IdempotencyConflictError,
    PermissionDeniedError,
    PhonicsPlanetError,
    RecordNotFoundError,
    SchemaValidationError,
    WriteVerificationError,
)
from services.memory_service import WriteResult

SERVICE_CONTRACT_VERSION = "1.0.0"

T = TypeVar("T")


class MemoryTier(str, Enum):
    """Logical memory tiers separating ephemeral, working, compiled, and authoritative records."""

    SESSION = "session"
    WORKING = "working"
    COMPILED = "compiled"
    AUTHORITATIVE = "authoritative"


class MemoryOperation(str, Enum):
    """Supported operations on the layered memory service."""

    READ = "read"
    SEARCH = "search"
    WRITE = "write"
    UPDATE = "update"
    LINK = "link"
    ARCHIVE = "archive"
    SUPERSEDE = "supersede"
    PROVENANCE = "provenance"


class MemoryErrorCode(str, Enum):
    """Machine-readable error codes for explicit failure responses."""

    VALIDATION_FAILED = "validation_failed"
    PERMISSION_DENIED = "permission_denied"
    NOT_FOUND = "not_found"
    DUPLICATE_RECORD = "duplicate_record"
    VERSION_CONFLICT = "version_conflict"
    IDEMPOTENCY_CONFLICT = "idempotency_conflict"
    CHECKPOINT_FAILED = "checkpoint_failed"
    WRITE_VERIFICATION_FAILED = "write_verification_failed"
    STORAGE_UNAVAILABLE = "storage_unavailable"
    INVALID_REQUEST = "invalid_request"


@dataclass(frozen=True)
class ProvenanceEntry:
    """Structured provenance record attached to memory reads, writes, and links."""

    source_record_id: str
    source_locator: str
    derivation_type: str
    recorded_at: str
    recorded_by: str
    execution_id: str
    correlation_id: str
    source_version: int | None = None
    content_hash: str | None = None
    valid_from: str | None = None
    valid_to: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_record_id": self.source_record_id,
            "source_locator": self.source_locator,
            "source_version": self.source_version,
            "content_hash": self.content_hash,
            "derivation_type": self.derivation_type,
            "recorded_at": self.recorded_at,
            "recorded_by": self.recorded_by,
            "execution_id": self.execution_id,
            "correlation_id": self.correlation_id,
            "valid_from": self.valid_from,
            "valid_to": self.valid_to,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> ProvenanceEntry:
        return cls(
            source_record_id=str(raw["source_record_id"]),
            source_locator=str(raw["source_locator"]),
            derivation_type=str(raw["derivation_type"]),
            recorded_at=str(raw["recorded_at"]),
            recorded_by=str(raw["recorded_by"]),
            execution_id=str(raw["execution_id"]),
            correlation_id=str(raw["correlation_id"]),
            source_version=raw.get("source_version"),
            content_hash=raw.get("content_hash"),
            valid_from=raw.get("valid_from"),
            valid_to=raw.get("valid_to"),
        )


@dataclass(frozen=True)
class MemoryErrorDetail:
    """Actionable structured failure detail returned when ok=False."""

    code: MemoryErrorCode
    message: str
    field_path: str | None = None
    remediation: str | None = None
    retryable: bool = False


@dataclass(frozen=True)
class MemoryResponse(Generic[T]):
    """Versioned envelope returned by all LayeredMemoryService operations."""

    ok: bool
    operation: MemoryOperation
    tier: MemoryTier
    contract_version: str = SERVICE_CONTRACT_VERSION
    data: T | None = None
    error: MemoryErrorDetail | None = None
    provenance: tuple[ProvenanceEntry, ...] = ()
    idempotent_replay: bool = False

    def unwrap(self) -> T:
        """Return data on success or raise the corresponding typed PhonicsPlanetError."""
        if self.ok and self.data is not None:
            return self.data
        if self.error is None:
            raise PhonicsPlanetError(
                f"Memory operation '{self.operation.value}' failed on tier '{self.tier.value}'"
            )
        err = self.error
        if err.code == MemoryErrorCode.VALIDATION_FAILED:
            raise SchemaValidationError(
                err.message,
                field_path=err.field_path or "$",
            )
        if err.code == MemoryErrorCode.PERMISSION_DENIED:
            raise PermissionDeniedError(err.message)
        if err.code == MemoryErrorCode.NOT_FOUND:
            raise RecordNotFoundError(err.message)
        if err.code == MemoryErrorCode.IDEMPOTENCY_CONFLICT:
            raise IdempotencyConflictError(err.message)
        if err.code in {MemoryErrorCode.DUPLICATE_RECORD, MemoryErrorCode.VERSION_CONFLICT}:
            raise ConcurrencyConflictError(err.message)
        if err.code == MemoryErrorCode.CHECKPOINT_FAILED:
            raise CheckpointError(err.message)
        if err.code == MemoryErrorCode.WRITE_VERIFICATION_FAILED:
            raise WriteVerificationError(err.message)
        if err.code == MemoryErrorCode.STORAGE_UNAVAILABLE:
            raise DriveUnavailableError(err.message)
        raise ValueError(err.message)


@dataclass(frozen=True)
class SearchQuery:
    """Bounded deterministic search query across a memory tier."""

    text: str | None = None
    record_ids: tuple[str, ...] = ()
    status: str | None = None
    tags: tuple[str, ...] = ()
    owner: str | None = None
    filters: dict[str, Any] = field(default_factory=dict)
    limit: int = 20
    include_superseded: bool = False

    def __post_init__(self) -> None:
        if self.limit < 1:
            raise ValueError("SearchQuery.limit must be >= 1")


@dataclass(frozen=True)
class SearchHit:
    """Single match returned by LayeredMemoryService.search()."""

    record_id: str
    tier: MemoryTier
    layer: str
    path: str
    record: dict[str, Any]
    score: float


@dataclass(frozen=True)
class ArchiveResult:
    """Result of a non-destructive archive or supersede operation."""

    record_id: str
    tier: MemoryTier
    archived_version: int
    archive_path: str | None = None
    superseded_by: str | None = None
    link_id: str | None = None


@dataclass(frozen=True)
class MemoryAccessEvent:
    """Immutable, secret-redacted provenance and access audit event."""

    timestamp: str
    agent_id: str
    execution_id: str
    correlation_id: str
    task_id: str | None
    initiative_id: str | None
    operation: str
    tier: str
    record_id: str
    layer: str
    allowed: bool
    ok: bool
    error_code: str | None = None
    idempotent_replay: bool = False
    provenance_summary: str = ""


@dataclass(frozen=True)
class ProvenanceReport:
    """Full provenance trace for a memory record."""

    record_id: str
    tier: MemoryTier
    path: str
    entries: tuple[ProvenanceEntry, ...]
    links: tuple[dict[str, Any], ...]
    access_history: tuple[MemoryAccessEvent, ...]


class MemoryStoreAdapter(Protocol):
    """Low-level storage adapter contract implemented by each memory tier."""

    tier: MemoryTier

    def read(self, record_id: str, *, layer: str | None = None) -> tuple[str, dict[str, Any]]: ...

    def search(self, query: SearchQuery, *, layer: str | None = None) -> list[SearchHit]: ...

    def write(
        self,
        schema_name: str,
        record: dict[str, Any],
        *,
        layer: str | None = None,
    ) -> WriteResult: ...

    def update(
        self,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        *,
        expected_version: int,
        layer: str | None = None,
    ) -> WriteResult: ...
