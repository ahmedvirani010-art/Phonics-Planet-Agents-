"""Governed persistent memory service over Google Drive transport."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, ClassVar

from core.exceptions import (
    ApprovalError,
    CheckpointError,
    ConcurrencyConflictError,
    DriveMemoryError,
    PermissionDeniedError,
    WriteVerificationError,
)
from integrations.google_drive.transport import DriveTransport
from services.approval_service import ApprovalService
from services.graph_memory_service import GraphMemoryService, GraphTraversalResult, ResolutionResult
from services.knowledge_wiki_service import KnowledgeWikiService
from services.validation_service import ValidationService

MASTER_INDEX_PATH = "00 - Master Index and Context/Master-Memory-Index.json"
SHARED_KNOWLEDGE_PREFIX = "02 - Shared Business Knowledge/"
ACTIVE_INITIATIVES_LAYER = "03 - Active Initiatives"
APPROVAL_QUEUE_LAYER = "05 - Decisions and Approvals/Owner Approval Queue"
CHECKPOINTS_LAYER = "07 - Agent Working Memory/Checkpoints"
RAW_RESEARCH_LAYER = "08 - Research and Evidence/Raw Research"
STAGING_LAYER = "11 - Staging and Review"


class DrivePathBuilder:
    """Centralized path construction and protected-layer guard for Drive records."""

    PROTECTED_LAYERS: ClassVar[frozenset[str]] = frozenset(
        {
            "01 - Business Constitution",
            "99 - Archive",
        }
    )

    @classmethod
    def normalize(cls, segment: str) -> str:
        cleaned = segment.strip().strip("/")
        if not cleaned or ".." in cleaned.split("/"):
            raise ValueError(f"Invalid Drive path segment: {segment!r}")
        return cleaned

    @classmethod
    def is_protected_layer(cls, layer: str) -> bool:
        normalized = cls.normalize(layer)
        return any(
            normalized == protected or normalized.startswith(f"{protected}/")
            for protected in cls.PROTECTED_LAYERS
        )

    @classmethod
    def record_path(cls, layer: str, record_id: str) -> str:
        norm_layer = cls.normalize(layer)
        norm_id = cls.normalize(record_id)
        if "/" in norm_id:
            raise ValueError(f"Invalid record_id containing '/': {record_id!r}")
        return f"{norm_layer}/{norm_id}.json"

    @classmethod
    def checkpoint_path(cls, checkpoint_id: str) -> str:
        return cls.record_path(CHECKPOINTS_LAYER, checkpoint_id)

    @classmethod
    def approval_path(cls, approval_id: str) -> str:
        return cls.record_path(APPROVAL_QUEUE_LAYER, approval_id)

    @classmethod
    def initiative_path(cls, initiative_id: str) -> str:
        return cls.record_path(ACTIVE_INITIATIVES_LAYER, initiative_id)


@dataclass(frozen=True)
class WriteResult:
    """Structured result of a governed, post-write-verified memory mutation."""

    path: str
    record_id: str
    record_version: int
    verified: bool
    checkpoint_path: str | None = None


class MemoryService:
    """Governed memory client enforcing schema, version, checkpoint, protection, and write-verify rules."""

    PROTECTED_LAYERS: ClassVar[frozenset[str]] = DrivePathBuilder.PROTECTED_LAYERS

    def __init__(
        self,
        transport: DriveTransport,
        *,
        validator: ValidationService | None = None,
        approval_service: ApprovalService | None = None,
        wiki_service: KnowledgeWikiService | None = None,
        graph_service: GraphMemoryService | None = None,
    ) -> None:
        self.transport = transport
        self._validator = validator or ValidationService()
        self._approvals = approval_service or ApprovalService(validator=self._validator)
        self.wiki = wiki_service or KnowledgeWikiService(transport, validator=self._validator)
        self.graph = graph_service or GraphMemoryService(transport, validator=self._validator)

    # --- Retrieval operations (read-only, strictly scoped) ---

    def get_master_index(self) -> dict[str, Any]:
        return self.transport.read_json(MASTER_INDEX_PATH)

    def get_record(self, layer: str, record_id: str) -> dict[str, Any]:
        return self.transport.read_json(DrivePathBuilder.record_path(layer, record_id))

    def get_entity(
        self,
        entity_id: str,
        *,
        agent_id: str | None = None,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
    ) -> dict[str, Any]:
        return self.graph.get_entity(
            entity_id, agent_id=agent_id, valid_at=valid_at, known_at=known_at
        )

    def resolve_entity(
        self,
        name_or_alias: str,
        *,
        entity_type: str | None = None,
        scope: str | None = None,
        attributes: dict[str, Any] | None = None,
        agent_id: str | None = None,
    ) -> ResolutionResult:
        return self.graph.resolve_entity(
            name_or_alias,
            entity_type=entity_type,
            scope=scope,
            attributes=attributes,
            agent_id=agent_id,
        )

    def get_relationships(
        self,
        entity_id: str,
        *,
        relationship_types: list[str] | None = None,
        direction: str = "both",
        depth: int = 1,
        as_of: str | datetime | None = None,
        valid_at: str | datetime | None = None,
        agent_id: str | None = None,
        include_review_items: bool = False,
    ) -> GraphTraversalResult:
        return self.graph.get_relationships(
            entity_id,
            relationship_types=relationship_types,
            direction=direction,
            depth=depth,
            as_of=as_of,
            valid_at=valid_at,
            agent_id=agent_id,
            include_review_items=include_review_items,
        )

    def get_knowledge_page(
        self,
        page_id: str,
        *,
        agent_id: str | None = None,
    ) -> dict[str, Any]:
        return self.wiki.get_knowledge_page(page_id, agent_id=agent_id)

    def search_knowledge(
        self,
        query: str = "",
        *,
        filters: dict[str, Any] | None = None,
        as_of: str | datetime | None = None,
        agent_id: str | None = None,
        include_review_items: bool = False,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        return self.wiki.search_knowledge(
            query,
            filters=filters,
            as_of=as_of,
            agent_id=agent_id,
            include_review_items=include_review_items,
            limit=limit,
        )

    def get_history(
        self,
        record_id: str,
        *,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
        agent_id: str | None = None,
    ) -> list[dict[str, Any]]:
        return self.graph.get_history(
            record_id, valid_at=valid_at, known_at=known_at, agent_id=agent_id
        )

    def get_context(
        self,
        agent_id: str,
        initiative_id: str | None = None,
        knowledge_ids: list[str] | None = None,
        *,
        task_id: str | None = None,
        entity_ids: list[str] | None = None,
        depth: int = 1,
        as_of: str | datetime | None = None,
        include_review_items: bool = False,
    ) -> dict[str, Any]:
        """Retrieve a minimal task-specific context package (never full-Drive dumps).

        Backward-compatible with existing (agent_id, initiative_id, knowledge_ids) callers.
        When entity_ids or task_id are provided, includes permission-filtered graph context.
        """
        master_index = self.get_master_index()
        context: dict[str, Any] = {
            "master_index_version": master_index.get("schema_version"),
            "agent_id": agent_id,
            "initiative": None,
            "knowledge": [],
        }
        if task_id is not None:
            context["task_id"] = task_id

        if initiative_id:
            init_path = DrivePathBuilder.initiative_path(initiative_id)
            if self.transport.exists(init_path):
                context["initiative"] = self.transport.read_json(init_path)

        if knowledge_ids:
            kb_paths = self.transport.list_paths(SHARED_KNOWLEDGE_PREFIX)
            for kid in knowledge_ids:
                target_suffix = f"/{DrivePathBuilder.normalize(kid)}.json"
                for path in kb_paths:
                    if path.endswith(target_suffix):
                        rec = self.transport.read_json(path)
                        cls = rec.get("classification")
                        if cls and not self.wiki.taxonomy.can_agent_read(agent_id, cls):
                            continue
                        if not include_review_items and (
                            rec.get("status") in {"disputed", "superseded", "archived"}
                            or rec.get("validation_status")
                            in {"expired", "disputed", "unverified", "rejected"}
                        ):
                            continue
                        context["knowledge"].append(rec)

        if entity_ids:
            nodes_by_id: dict[str, dict[str, Any]] = {}
            edges_by_id: dict[str, dict[str, Any]] = {}
            for eid in entity_ids:
                try:
                    traversal = self.graph.get_relationships(
                        eid,
                        depth=depth,
                        as_of=as_of,
                        agent_id=agent_id,
                        include_review_items=include_review_items,
                    )
                except (PermissionDeniedError, FileNotFoundError):
                    continue
                for node in traversal.nodes:
                    nodes_by_id[node["entity_id"]] = node
                for edge in traversal.edges:
                    edges_by_id[edge["relationship_id"]] = edge
            context["entities"] = list(nodes_by_id.values())
            context["relationships"] = list(edges_by_id.values())
        return context

    def get_pending_approvals(self) -> list[dict[str, Any]]:
        paths = self.transport.list_paths(f"{APPROVAL_QUEUE_LAYER}/")
        pending: list[dict[str, Any]] = []
        for path in paths:
            rec = self.transport.read_json(path)
            if rec.get("status") == "pending":
                pending.append(rec)
        return pending

    # --- Checkpoint & verification helpers ---

    def save_checkpoint(self, checkpoint_id: str, state: dict[str, Any]) -> str:
        path = DrivePathBuilder.checkpoint_path(checkpoint_id)
        try:
            self.transport.write_json(path, state)
        except DriveMemoryError as exc:
            raise CheckpointError(f"Failed to save checkpoint '{checkpoint_id}': {exc}") from exc
        return path

    def load_checkpoint(self, checkpoint_id: str) -> dict[str, Any]:
        return self.transport.read_json(DrivePathBuilder.checkpoint_path(checkpoint_id))

    def verify_write(
        self,
        path: str,
        expected_id: str,
        expected_version: int,
        expected_payload: dict[str, Any] | None = None,
    ) -> bool:
        persisted = self.transport.read_json(path)
        if persisted.get("id") != expected_id or persisted.get("record_version") != expected_version:
            raise WriteVerificationError(
                f"Write verification failed for {path}: expected {expected_id} v{expected_version}"
            )
        if expected_payload is not None and persisted != expected_payload:
            raise WriteVerificationError(
                f"Write verification payload mismatch for {path}: persisted content differs"
            )
        return True

    # --- Governed write operations ---

    def create_record(self, layer: str, schema_name: str, record: dict[str, Any]) -> WriteResult:
        if DrivePathBuilder.is_protected_layer(layer):
            raise PermissionDeniedError(f"Direct create prohibited in protected layer: {layer}")
        self._validator.validate_record(record, schema_name)
        path = DrivePathBuilder.record_path(layer, record["id"])
        if self.transport.exists(path):
            raise ConcurrencyConflictError(f"Record already exists: {path}")
        self.transport.write_json(path, record)
        verified = self.verify_write(path, record["id"], record["record_version"], record)
        return WriteResult(
            path=path,
            record_id=record["id"],
            record_version=record["record_version"],
            verified=verified,
        )

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
    ) -> WriteResult:
        if DrivePathBuilder.is_protected_layer(layer):
            raise PermissionDeniedError(
                f"Direct overwrite prohibited in protected layer '{layer}'; "
                "submit CHG-* via 11 - Staging and Review."
            )
        if updated_record.get("id") != record_id:
            raise ValueError(
                f"Updated record id '{updated_record.get('id')}' does not match target '{record_id}'"
            )

        path = DrivePathBuilder.record_path(layer, record_id)
        current = self.transport.read_json(path)
        if current.get("record_version") != expected_version:
            raise ConcurrencyConflictError(
                f"Version conflict on {path}: expected v{expected_version}, "
                f"found v{current.get('record_version')}"
            )
        if updated_record.get("record_version") != expected_version + 1:
            raise ValueError(
                f"Updated record must increment record_version to {expected_version + 1}"
            )

        self._validator.validate_record(updated_record, schema_name)

        # Save recoverable checkpoint before overwrite; abort safely if checkpoint fails.
        checkpoint_path = self.save_checkpoint(f"pre-update-{record_id}-v{expected_version}", current)
        self.transport.write_json(path, updated_record)
        verified = self.verify_write(
            path,
            record_id,
            updated_record["record_version"],
            updated_record,
        )
        return WriteResult(
            path=path,
            record_id=record_id,
            record_version=updated_record["record_version"],
            verified=verified,
            checkpoint_path=checkpoint_path,
        )

    def append_evidence(self, evidence_record: dict[str, Any]) -> WriteResult:
        return self.create_record(RAW_RESEARCH_LAYER, "evidence", evidence_record)

    def submit_change_proposal(self, proposal_record: dict[str, Any]) -> WriteResult:
        return self.create_record(STAGING_LAYER, "change-proposal", proposal_record)

    def verify_approval(
        self,
        approval_id: str,
        target_record_id: str,
        target_version: int,
        required_scope: str,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Load an APR-* record and delegate verification to ApprovalService."""
        path = DrivePathBuilder.approval_path(approval_id)
        rec = self.transport.read_json(path)
        try:
            return self._approvals.verify_approval(
                rec,
                required_scope=required_scope,
                target_record_id=target_record_id,
                target_version=target_version,
                now=now,
            )
        except ApprovalError as exc:
            raise PermissionDeniedError(str(exc)) from exc
