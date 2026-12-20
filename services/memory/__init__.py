"""Layered memory service package (MEM-04, contract v1.0.0)."""

from services.memory.adapters import (
    DEFAULT_COMPILED_LAYER,
    DEFAULT_COS_WORKING_FOLDER,
    DEFAULT_LINKS_LAYER,
    DEFAULT_WORKING_ROOT,
    DriveAuthoritativeAdapter,
    DriveCompiledKnowledgeAdapter,
    DriveWorkingStateAdapter,
    InMemorySessionAdapter,
)
from services.memory.audit import MemoryAuditLogger
from services.memory.contracts import (
    SERVICE_CONTRACT_VERSION,
    ArchiveResult,
    MemoryAccessEvent,
    MemoryErrorCode,
    MemoryErrorDetail,
    MemoryOperation,
    MemoryResponse,
    MemoryStoreAdapter,
    MemoryTier,
    ProvenanceEntry,
    ProvenanceReport,
    SearchHit,
    SearchQuery,
)
from services.memory.idempotency import (
    IDEMPOTENCY_LAYER,
    IdempotencyEntry,
    IdempotencyStore,
    canonical_fingerprint,
)
from services.memory.layered_service import LayeredMemoryService
from services.memory.legacy_adapter import LegacyMemoryAdapter

__all__ = [
    "DEFAULT_COMPILED_LAYER",
    "DEFAULT_COS_WORKING_FOLDER",
    "DEFAULT_LINKS_LAYER",
    "DEFAULT_WORKING_ROOT",
    "IDEMPOTENCY_LAYER",
    "SERVICE_CONTRACT_VERSION",
    "ArchiveResult",
    "DriveAuthoritativeAdapter",
    "DriveCompiledKnowledgeAdapter",
    "DriveWorkingStateAdapter",
    "IdempotencyEntry",
    "IdempotencyStore",
    "InMemorySessionAdapter",
    "LayeredMemoryService",
    "LegacyMemoryAdapter",
    "MemoryAccessEvent",
    "MemoryAuditLogger",
    "MemoryErrorCode",
    "MemoryErrorDetail",
    "MemoryOperation",
    "MemoryResponse",
    "MemoryStoreAdapter",
    "MemoryTier",
    "ProvenanceEntry",
    "ProvenanceReport",
    "SearchHit",
    "SearchQuery",
    "canonical_fingerprint",
]
