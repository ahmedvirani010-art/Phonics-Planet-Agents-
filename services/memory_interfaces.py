"""Lightweight, storage-agnostic service protocols for the Phonics Planet memory layer (MEM-04)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Protocol, runtime_checkable

from core.identity import ActorPrincipal

MEMORY_SERVICE_CONTRACT_VERSION = "1.1.0"


@runtime_checkable
class MemoryReader(Protocol):
    """Read-only interface for fetching governed records."""

    def get_master_index(self, *, caller: Any = None) -> dict[str, Any]: ...

    def get_record(
        self,
        layer: str,
        record_id: str,
        *,
        caller: Any = None,
    ) -> dict[str, Any]: ...


@runtime_checkable
class MemoryWriter(Protocol):
    """Governed write interface requiring an authenticated ActorPrincipal."""

    def create_record(
        self,
        layer: str,
        schema_name: str,
        record: dict[str, Any],
        *,
        actor: ActorPrincipal,
    ) -> Any: ...

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
        *,
        actor: ActorPrincipal,
    ) -> Any: ...


@runtime_checkable
class MemorySearcher(Protocol):
    """Unified search / retrieval interface."""

    def retrieve_context(self, request: Any, caller: Any = None) -> Any: ...


@runtime_checkable
class GraphReader(Protocol):
    """Read interface over the bitemporal knowledge graph."""

    def get_entity(
        self,
        entity_id: str,
        *,
        caller: Any = None,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
    ) -> dict[str, Any]: ...

    def get_relationships(
        self,
        entity_id: str,
        *,
        relationship_types: list[str] | None = None,
        direction: str = "both",
        depth: int = 1,
        as_of: str | datetime | None = None,
        valid_at: str | datetime | None = None,
        caller: Any = None,
        include_review_items: bool = False,
    ) -> Any: ...


@runtime_checkable
class KnowledgeReader(Protocol):
    """Read interface over compiled knowledge wiki pages."""

    def get_knowledge_page(self, page_id: str, *, caller: Any = None) -> dict[str, Any]: ...

    def search_knowledge(
        self,
        query: str = "",
        *,
        filters: dict[str, Any] | None = None,
        as_of: str | datetime | None = None,
        caller: Any = None,
        include_review_items: bool = False,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...


@runtime_checkable
class SessionMemoryStore(Protocol):
    """Lifecycle-managed store separating session-scoped and task-scoped working memory."""

    def put_session(
        self,
        session_id: str,
        key: str,
        value: dict[str, Any],
        *,
        actor: ActorPrincipal,
        ttl_seconds: float | None = None,
    ) -> dict[str, Any]: ...

    def get_session(
        self,
        session_id: str,
        key: str | None = None,
        *,
        caller: Any = None,
    ) -> dict[str, Any] | None: ...

    def put_working(
        self,
        task_id: str,
        key: str,
        value: dict[str, Any],
        *,
        actor: ActorPrincipal,
        ttl_seconds: float | None = None,
    ) -> dict[str, Any]: ...

    def get_working(
        self,
        task_id: str,
        key: str | None = None,
        *,
        caller: Any = None,
    ) -> dict[str, Any] | None: ...

    def cleanup_expired(self, *, now: datetime | None = None) -> int: ...


@runtime_checkable
class MemoryAuditLogger(Protocol):
    """Append-only structured audit-event logger for memory reads, writes, and denials."""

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
    ) -> Any: ...

    def list_events(
        self,
        *,
        actor_id: str | None = None,
        resource_id: str | None = None,
        operation: str | None = None,
    ) -> tuple[Any, ...]: ...


@runtime_checkable
class ObservationLearner(Protocol):
    """MEM-06 observation capture, evaluation, review, and promotion interface."""

    def capture_observation(
        self,
        *,
        actor: ActorPrincipal,
        observation_type: str,
        title: str,
        summary: str,
        source_task_id: str,
        source_run_id: str,
        confidence: float,
        target_layer: str = "02 - Shared Business Knowledge",
        classification: str = "internal",
        evidence_refs: list[str] | None = None,
        related_records: list[str] | None = None,
        materiality: str = "routine",
        observation_id: str | None = None,
        provenance: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]: ...

    def evaluate_candidate(
        self,
        observation_id: str,
        *,
        actor: ActorPrincipal,
        target_record_type: str = "knowledge",
        proposed_payload: dict[str, Any] | None = None,
        retrieval_service: Any = None,
    ) -> dict[str, Any]: ...

    def promote_approved_proposal(
        self,
        proposal_id: str,
        *,
        actor: ActorPrincipal,
    ) -> dict[str, Any]: ...

