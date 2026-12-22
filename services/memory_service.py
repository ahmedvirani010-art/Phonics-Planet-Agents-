"""Governed persistent memory service over Google Drive transport."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, ClassVar

from core.exceptions import (
    ApprovalError,
    CheckpointError,
    ClassificationError,
    ConcurrencyConflictError,
    DriveMemoryError,
    PermissionDeniedError,
    RolloutGateError,
    WriteVerificationError,
)
from core.identity import ActorAuthenticator, ActorPrincipal
from integrations.google_drive.transport import DriveTransport
from services.approval_service import ApprovalService
from services.graph_memory_service import GraphMemoryService, GraphTraversalResult, ResolutionResult
from services.knowledge_wiki_service import KnowledgeWikiService
from services.memory_audit import AppendOnlyMemoryAuditLogger
from services.memory_authz import PROPOSE_ACTION, WRITE_ACTION, MemoryAuthorizer
from services.memory_cache import MemoryCache
from services.memory_interfaces import MemoryAuditLogger, SessionMemoryStore
from services.memory_taxonomy import ORPHAN_MARKER, format_iso_utc
from services.session_memory import InMemorySessionStore
from services.validation_service import ValidationService

MASTER_INDEX_PATH = "00 - Master Index and Context/Master-Memory-Index.json"
SHARED_KNOWLEDGE_PREFIX = "02 - Shared Business Knowledge/"
ACTIVE_INITIATIVES_LAYER = "03 - Active Initiatives"
EPISODIC_MEMORY_PREFIX = "04 - Episodic Memory/"
APPROVAL_QUEUE_LAYER = "05 - Decisions and Approvals/Owner Approval Queue"
CHECKPOINTS_LAYER = "07 - Agent Working Memory/Checkpoints"
RAW_RESEARCH_LAYER = "08 - Research and Evidence/Raw Research"
STAGING_LAYER = "11 - Staging and Review"

DERIVED_SUBPREFIXES: tuple[str, ...] = (
    "02 - Shared Business Knowledge/Compiled Wiki/",
    "02 - Shared Business Knowledge/Compiled Wiki History/",
    "02 - Shared Business Knowledge/Knowledge Graph/",
)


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


@dataclass(frozen=True)
class RetrievalRequest:
    """Unified retrieval orchestration request across all authorized memory layers (MEM-01..05)."""

    query: str = ""
    agent_id: str | None = None  # informational only; permissions derive from authenticated caller
    initiative_id: str | None = None
    task_id: str | None = None
    task_type: str | None = None
    product_ids: list[str] | tuple[str, ...] = field(default_factory=list)
    persona_ids: list[str] | tuple[str, ...] = field(default_factory=list)
    knowledge_ids: list[str] | tuple[str, ...] = field(default_factory=list)
    entity_ids: list[str] | tuple[str, ...] = field(default_factory=list)
    relationship_types: list[str] | tuple[str, ...] = field(default_factory=list)
    time_horizon: str = "current"  # current | recent | historical | unrestricted
    include_wiki: bool = True
    include_graph: bool = True
    include_episodic: bool = True
    include_tasks: bool = True
    include_legacy_kb: bool = True
    include_review_items: bool = False
    depth: int = 1
    as_of: str | datetime | None = None
    valid_at: str | datetime | None = None
    limit: int = 50
    max_results: int | None = None
    max_context_tokens: int | None = None
    retrieval_profile: str | None = None


@dataclass(frozen=True)
class RetrievalItem:
    """Normalized item returned by unified retrieval."""

    record_id: str
    layer: str
    classification: str
    validation_status: str
    temporal_status: str
    provenance: list[dict[str, Any]]
    payload: dict[str, Any]


@dataclass(frozen=True)
class RetrievalResponse:
    """Normalized, classification-filtered response from unified retrieval."""

    reader_id: str | None
    authenticated: bool
    items: tuple[RetrievalItem, ...]
    cache_hit: bool = False
    truncated: bool = False


class MemoryService:
    """Governed memory client enforcing schema, version, checkpoint, protection, and write-verify rules."""

    PROTECTED_LAYERS: ClassVar[frozenset[str]] = DrivePathBuilder.PROTECTED_LAYERS

    def __init__(
        self,
        transport: DriveTransport,
        *,
        validator: ValidationService | None = None,
        approval_service: ApprovalService | None = None,
        authenticator: ActorAuthenticator | None = None,
        authorizer: MemoryAuthorizer | None = None,
        cache: MemoryCache | None = None,
        agent_clearances: dict[str, str] | None = None,
        wiki_service: KnowledgeWikiService | None = None,
        graph_service: GraphMemoryService | None = None,
        audit_logger: MemoryAuditLogger | None = None,
        session_store: SessionMemoryStore | None = None,
        strict_auth: bool = False,
        writer_lock: Any = None,
        coordination_lock_path: Any = None,
        lease_ttl_seconds: float = 30.0,
        lock_wait_timeout_seconds: float = 0.0,
        auto_renew_lease: bool = True,
        lease_renew_interval_seconds: float | None = None,
        transaction_timeout_seconds: float | None = None,
    ) -> None:
        self.transport = transport
        self._validator = validator or ValidationService()
        self._approvals = approval_service or ApprovalService(validator=self._validator)
        self.authenticator = authenticator or (
            authorizer.authenticator if authorizer is not None else ActorAuthenticator()
        )
        self.authz = authorizer or MemoryAuthorizer(
            authenticator=self.authenticator, clearances=agent_clearances
        )
        self.cache = cache
        self.strict_auth = strict_auth
        self.audit: MemoryAuditLogger = audit_logger or AppendOnlyMemoryAuditLogger()
        self.sessions: SessionMemoryStore = session_store or InMemorySessionStore(
            authorizer=self.authz
        )
        self.wiki = wiki_service or KnowledgeWikiService(
            transport, validator=self._validator, authorizer=self.authz
        )
        self.graph = graph_service or GraphMemoryService(
            transport,
            validator=self._validator,
            authorizer=self.authz,
            approvals=self._approvals,
        )
        from services.consistency_service import CrossAgentConsistencyCoordinator
        from services.observation_learning_service import ObservationLearningService

        self.consistency = CrossAgentConsistencyCoordinator(
            self,
            writer_lock=writer_lock,
            coordination_lock_path=coordination_lock_path,
            lease_ttl_seconds=lease_ttl_seconds,
            lock_wait_timeout_seconds=lock_wait_timeout_seconds,
            auto_renew_lease=auto_renew_lease,
            lease_renew_interval_seconds=lease_renew_interval_seconds,
            transaction_timeout_seconds=transaction_timeout_seconds,
        )
        self.wiki._consistency = self.consistency
        self.graph._consistency = self.consistency
        self.learning = ObservationLearningService(
            transport,
            validator=self._validator,
            authorizer=self.authz,
            approvals=self._approvals,
            graph_service=self.graph,
            audit_logger=self.audit,
            consistency_coordinator=self.consistency,
        )
        if self.cache is not None:
            self.wiki.add_listener(self.cache.invalidate)
            self.graph.add_listener(self.cache.invalidate)
            self.learning.add_listener(self.cache.invalidate)

    def _invalidate_cache(self, reason: str) -> None:
        if self.cache is not None:
            self.cache.invalidate(reason)

    def _audit(
        self,
        *,
        actor_id: str | None,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        result: str,
        reason_code: str,
        source_reference: str = "",
        record_version: int | None = None,
    ) -> None:
        self.audit.log_event(
            actor_id=actor_id or "anonymous",
            operation=operation,
            resource_type=resource_type,
            resource_id=resource_id,
            classification=classification,
            result=result,
            reason_code=reason_code,
            source_reference=source_reference,
            record_version=record_version,
        )

    # --- Retrieval operations (read-only, strictly scoped) ---

    def _can_read_direct(self, reader: Any, cls: str, *, omitted_caller: bool) -> bool:
        if not self.strict_auth and omitted_caller and cls in {"public", "internal"}:
            return True
        return self.authz.can_read(reader, cls)

    def get_master_index(self, *, caller: Any = None) -> dict[str, Any]:
        omitted = caller is None
        reader = self.authz.reader(caller)
        rec = self.transport.read_json(MASTER_INDEX_PATH)
        cls = self._effective_classification(rec, "internal") or "internal"
        if not self._can_read_direct(reader, cls, omitted_caller=omitted):
            self._audit(
                actor_id=reader.agent_id,
                operation="get_master_index",
                resource_type="master_index",
                resource_id="Master-Memory-Index",
                classification=cls,
                result="denied",
                reason_code="insufficient_clearance",
                source_reference=MASTER_INDEX_PATH,
            )
            raise PermissionDeniedError(
                f"Caller '{reader.agent_id}' lacks clearance for '{cls}' master index"
            )
        self._audit(
            actor_id=reader.agent_id,
            operation="get_master_index",
            resource_type="master_index",
            resource_id="Master-Memory-Index",
            classification=cls,
            result="allowed",
            reason_code="authorized",
            source_reference=MASTER_INDEX_PATH,
        )
        return rec

    def get_record(
        self,
        layer: str,
        record_id: str,
        *,
        caller: Any = None,
    ) -> dict[str, Any]:
        omitted = caller is None
        reader = self.authz.reader(caller)
        path = DrivePathBuilder.record_path(layer, record_id)
        rec = self.transport.read_json(path)
        raw_cls = rec.get("classification")
        if raw_cls is None:
            norm_layer = DrivePathBuilder.normalize(layer)
            if DrivePathBuilder.is_protected_layer(norm_layer):
                cls = "owner_only"
            elif norm_layer == "knowledge" or norm_layer.startswith("02 - Shared Business Knowledge"):
                cls = self.authz.taxonomy.layer_default_classification("knowledge")
            else:
                cls = self.authz.taxonomy.layer_default_classification(norm_layer) or "internal"
            if cls is None:
                self._audit(
                    actor_id=reader.agent_id,
                    operation="get_record",
                    resource_type=layer,
                    resource_id=record_id,
                    classification="missing",
                    result="denied",
                    reason_code="missing_classification",
                    source_reference=path,
                )
                raise PermissionDeniedError(
                    f"Record '{record_id}' in '{layer}' is missing classification; read denied (fail-closed)"
                )
        else:
            cls = self._effective_classification(rec, layer)
            if cls is None:
                self._audit(
                    actor_id=reader.agent_id,
                    operation="get_record",
                    resource_type=layer,
                    resource_id=record_id,
                    classification="invalid",
                    result="denied",
                    reason_code="invalid_classification",
                    source_reference=path,
                )
                raise PermissionDeniedError(
                    f"Record '{record_id}' has invalid classification; read denied (fail-closed)"
                )
        if not self._can_read_direct(reader, cls, omitted_caller=omitted):
            self._audit(
                actor_id=reader.agent_id,
                operation="get_record",
                resource_type=layer,
                resource_id=record_id,
                classification=cls,
                result="denied",
                reason_code="insufficient_clearance",
                source_reference=path,
            )
            raise PermissionDeniedError(
                f"Caller '{reader.agent_id}' lacks clearance for '{cls}' record '{record_id}'"
            )
        self._audit(
            actor_id=reader.agent_id,
            operation="get_record",
            resource_type=layer,
            resource_id=record_id,
            classification=cls,
            result="allowed",
            reason_code="authorized",
            source_reference=path,
            record_version=rec.get("record_version"),
        )
        return rec

    def get_entity(
        self,
        entity_id: str,
        *,
        caller: Any = None,
        agent_id: str | None = None,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
    ) -> dict[str, Any]:
        effective = caller if caller is not None else agent_id
        return self.graph.get_entity(
            entity_id, caller=effective, valid_at=valid_at, known_at=known_at
        )

    def resolve_entity(
        self,
        name_or_alias: str,
        *,
        entity_type: str | None = None,
        scope: str | None = None,
        attributes: dict[str, Any] | None = None,
        caller: Any = None,
        agent_id: str | None = None,
    ) -> ResolutionResult:
        effective = caller if caller is not None else agent_id
        return self.graph.resolve_entity(
            name_or_alias,
            entity_type=entity_type,
            scope=scope,
            attributes=attributes,
            caller=effective,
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
        caller: Any = None,
        agent_id: str | None = None,
        include_review_items: bool = False,
    ) -> GraphTraversalResult:
        effective = caller if caller is not None else agent_id
        return self.graph.get_relationships(
            entity_id,
            relationship_types=relationship_types,
            direction=direction,
            depth=depth,
            as_of=as_of,
            valid_at=valid_at,
            caller=effective,
            include_review_items=include_review_items,
        )

    def get_knowledge_page(
        self,
        page_id: str,
        *,
        caller: Any = None,
        agent_id: str | None = None,
    ) -> dict[str, Any]:
        effective = caller if caller is not None else agent_id
        return self.wiki.get_knowledge_page(page_id, caller=effective)

    def search_knowledge(
        self,
        query: str = "",
        *,
        filters: dict[str, Any] | None = None,
        as_of: str | datetime | None = None,
        caller: Any = None,
        agent_id: str | None = None,
        include_review_items: bool = False,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        effective = caller if caller is not None else agent_id
        return self.wiki.search_knowledge(
            query,
            filters=filters,
            as_of=as_of,
            caller=effective,
            include_review_items=include_review_items,
            limit=limit,
        )

    def get_history(
        self,
        record_id: str,
        *,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
        caller: Any = None,
        agent_id: str | None = None,
    ) -> list[dict[str, Any]]:
        effective = caller if caller is not None else agent_id
        return self.graph.get_history(
            record_id, valid_at=valid_at, known_at=known_at, caller=effective
        )

    def _effective_classification(self, record: dict[str, Any], layer: str) -> str | None:
        raw = record.get("classification")
        if raw is None:
            return self.authz.taxonomy.layer_default_classification(layer)
        try:
            return self.authz.taxonomy.normalize_classification(raw)
        except ClassificationError:
            return None

    def _read_legacy_kb(
        self,
        reader: Any,
        kid: str,
        *,
        include_review_items: bool = False,
    ) -> list[dict[str, Any]]:
        if kid.startswith("PAGE-"):
            try:
                page = self.wiki.get_knowledge_page(
                    kid,
                    caller=self.authz.system_reader
                    if reader is self.authz.system_reader
                    else reader.agent_id,
                )
            except FileNotFoundError:
                return []
            if not self.authz.can_read(reader, self.wiki._live_classification(page)):
                return []
            if not include_review_items and page.get("status") in {
                "proposed",
                "disputed",
                "superseded",
                "archived",
            }:
                return []
            return [page]

        results: list[dict[str, Any]] = []
        target_suffix = f"/{DrivePathBuilder.normalize(kid)}.json"
        for path in self.transport.list_paths(SHARED_KNOWLEDGE_PREFIX):
            if any(path.startswith(prefix) for prefix in DERIVED_SUBPREFIXES):
                continue
            if not path.endswith(target_suffix):
                continue
            rec = self.transport.read_json(path)
            # Fail closed: legacy knowledge records without valid classification are denied.
            cls = self._effective_classification(rec, "knowledge")
            if cls is None or not self.authz.can_read(reader, cls) or rec.get(ORPHAN_MARKER):
                continue
            if not include_review_items and (
                rec.get("status") in {"disputed", "superseded", "archived"}
                or rec.get("validation_status") in {"expired", "disputed", "unverified", "rejected"}
            ):
                continue
            results.append(rec)
        return results

    def retrieve_context(
        self,
        request: RetrievalRequest,
        caller: Any = None,
    ) -> RetrievalResponse:
        """Unified retrieval across wiki, graph, episodic memory, tasks/initiatives, and legacy KB."""
        reader = self.authz.reader(caller)
        clearance = self.authz.taxonomy.reader_clearance(reader, self.authz.clearances)
        as_of_iso = (
            format_iso_utc(request.as_of)
            if isinstance(request.as_of, datetime)
            else (str(request.as_of) if request.as_of is not None else None)
        )
        valid_at_iso = (
            format_iso_utc(request.valid_at)
            if isinstance(request.valid_at, datetime)
            else (str(request.valid_at) if request.valid_at is not None else None)
        )
        cache_key: str | None = None
        if self.cache is not None:
            cache_key = self.cache.make_key(
                reader,
                "retrieve_context",
                {
                    "query": request.query,
                    "initiative_id": request.initiative_id,
                    "task_id": request.task_id,
                    "knowledge_ids": sorted(request.knowledge_ids),
                    "entity_ids": sorted(request.entity_ids),
                    "include_wiki": request.include_wiki,
                    "include_graph": request.include_graph,
                    "include_episodic": request.include_episodic,
                    "include_tasks": request.include_tasks,
                    "include_legacy_kb": request.include_legacy_kb,
                    "include_review_items": request.include_review_items,
                    "depth": request.depth,
                    "limit": request.limit,
                },
                clearance=clearance,
                as_of=as_of_iso,
                valid_at=valid_at_iso,
            )
            hit, cached = self.cache.get(cache_key)
            if hit:
                return RetrievalResponse(
                    reader_id=cached.reader_id,
                    authenticated=cached.authenticated,
                    items=cached.items,
                    cache_hit=True,
                    truncated=cached.truncated,
                )

        items: list[RetrievalItem] = []
        seen: set[tuple[str, str]] = set()
        classes_seen: list[str] = []

        def add_item(item: RetrievalItem) -> None:
            if item.payload.get(ORPHAN_MARKER):
                return
            key = (item.layer, item.record_id)
            if key in seen:
                return
            seen.add(key)
            classes_seen.append(item.classification)
            items.append(item)

        effective_caller = caller

        # 1. Task / initiative state
        if request.include_tasks and request.initiative_id:
            init_path = DrivePathBuilder.initiative_path(request.initiative_id)
            if self.transport.exists(init_path):
                rec = self.transport.read_json(init_path)
                cls = self._effective_classification(rec, "initiative")
                if cls is not None and self.authz.can_read(reader, cls):
                    add_item(
                        RetrievalItem(
                            record_id=str(rec.get("id", request.initiative_id)),
                            layer="initiative",
                            classification=cls,
                            validation_status=str(rec.get("validation_status", "unverified")),
                            temporal_status=str(rec.get("status", "active")),
                            provenance=list(rec.get("provenance", [])),
                            payload=rec,
                        )
                    )
            if request.task_id:
                task_path = DrivePathBuilder.record_path(ACTIVE_INITIATIVES_LAYER, request.task_id)
                if self.transport.exists(task_path):
                    rec = self.transport.read_json(task_path)
                    cls = self._effective_classification(rec, "task")
                    if cls is not None and self.authz.can_read(reader, cls):
                        add_item(
                            RetrievalItem(
                                record_id=str(rec.get("id", request.task_id)),
                                layer="task",
                                classification=cls,
                                validation_status=str(rec.get("validation_status", "unverified")),
                                temporal_status=str(rec.get("status", "active")),
                                provenance=list(rec.get("provenance", [])),
                                payload=rec,
                            )
                        )

        # 2. Episodic memory
        if request.include_episodic and (request.initiative_id or request.task_id):
            for path in self.transport.list_paths(EPISODIC_MEMORY_PREFIX):
                rec = self.transport.read_json(path)
                if request.initiative_id and rec.get("initiative_id") != request.initiative_id:
                    continue
                if request.task_id and rec.get("task_id") != request.task_id:
                    continue
                cls = self._effective_classification(rec, "episodic")
                if cls is None or not self.authz.can_read(reader, cls):
                    continue
                add_item(
                    RetrievalItem(
                        record_id=str(rec.get("id", path)),
                        layer="episodic",
                        classification=cls,
                        validation_status=str(rec.get("validation_status", "unverified")),
                        temporal_status=str(rec.get("status", "active")),
                        provenance=list(rec.get("provenance", [])),
                        payload=rec,
                    )
                )

        # 3. Legacy KB (and explicit PAGE-* ids)
        if request.include_legacy_kb and request.knowledge_ids:
            for kid in request.knowledge_ids:
                if kid.startswith("PAGE-"):
                    if not request.include_wiki:
                        continue
                    try:
                        page = self.wiki.get_knowledge_page(kid, caller=effective_caller)
                    except FileNotFoundError:
                        continue
                    live_cls = self.wiki._live_classification(page)
                    if live_cls is None:
                        continue
                    if not request.include_review_items and page.get("status") in {
                        "proposed",
                        "disputed",
                        "superseded",
                        "archived",
                    }:
                        continue
                    add_item(
                        RetrievalItem(
                            record_id=page["id"],
                            layer="wiki",
                            classification=live_cls,
                            validation_status=str(page.get("validation_status", "unverified")),
                            temporal_status=str(page.get("status", "active")),
                            provenance=list(page.get("claims", [])),
                            payload=page,
                        )
                    )
                    continue
                for rec in self._read_legacy_kb(
                    reader, kid, include_review_items=request.include_review_items
                ):
                    cls = self._effective_classification(rec, "knowledge")
                    if cls is None:
                        continue
                    add_item(
                        RetrievalItem(
                            record_id=str(rec.get("id", kid)),
                            layer="knowledge",
                            classification=cls,
                            validation_status=str(rec.get("validation_status", "unverified")),
                            temporal_status=str(rec.get("status", "active")),
                            provenance=list(rec.get("provenance", [])),
                            payload=rec,
                        )
                    )

        # 4. Compiled wiki search
        if request.include_wiki and request.query:
            for page in self.wiki.search_knowledge(
                request.query,
                as_of=request.as_of,
                caller=effective_caller,
                include_review_items=request.include_review_items,
                limit=request.limit,
            ):
                live_cls = self.wiki._live_classification(page)
                if live_cls is None:
                    continue
                add_item(
                    RetrievalItem(
                        record_id=page["id"],
                        layer="wiki",
                        classification=live_cls,
                        validation_status=str(page.get("validation_status", "unverified")),
                        temporal_status=str(page.get("status", "active")),
                        provenance=list(page.get("claims", [])),
                        payload=page,
                    )
                )

        # 5. Knowledge graph entities and relationships
        if request.include_graph and request.entity_ids:
            for eid in request.entity_ids:
                try:
                    traversal = self.graph.get_relationships(
                        eid,
                        depth=request.depth,
                        as_of=request.as_of,
                        valid_at=request.valid_at,
                        caller=effective_caller,
                        include_review_items=request.include_review_items,
                    )
                except (PermissionDeniedError, FileNotFoundError):
                    continue
                for node in traversal.nodes:
                    add_item(
                        RetrievalItem(
                            record_id=node["entity_id"],
                            layer="graph_entity",
                            classification=node["classification"],
                            validation_status=str(node.get("validation_status", "unverified")),
                            temporal_status=str(node.get("status", "active")),
                            provenance=list(node.get("provenance", [])),
                            payload=node,
                        )
                    )
                for edge in traversal.edges:
                    add_item(
                        RetrievalItem(
                            record_id=edge["relationship_id"],
                            layer="graph_relationship",
                            classification=edge["classification"],
                            validation_status=str(edge.get("validation_status", "unverified")),
                            temporal_status=str(edge.get("status", "active")),
                            provenance=list(edge.get("provenance", [])),
                            payload=edge,
                        )
                    )

        truncated = len(items) > request.limit
        limited = tuple(items[: request.limit])
        response = RetrievalResponse(
            reader_id=reader.agent_id,
            authenticated=reader.authenticated,
            items=limited,
            cache_hit=False,
            truncated=truncated,
        )
        if self.cache is not None and cache_key is not None:
            self.cache.set(cache_key, response, classifications=classes_seen)
        return response

    def get_context(
        self,
        agent_id: Any,
        initiative_id: str | None = None,
        knowledge_ids: list[str] | None = None,
        *,
        task_id: str | None = None,
        entity_ids: list[str] | None = None,
        depth: int = 1,
        as_of: str | datetime | None = None,
        valid_at: str | datetime | None = None,
        include_review_items: bool = False,
    ) -> dict[str, Any]:
        """Retrieve a minimal task-specific context package (never full-Drive dumps).

        Backward-compatible with existing (agent_id, initiative_id, knowledge_ids) callers.
        Fails closed when a legacy knowledge record has a missing or invalid classification.
        """
        reader = self.authz.reader(agent_id)
        master_index = self.get_master_index(caller=agent_id)
        context: dict[str, Any] = {
            "master_index_version": master_index.get("schema_version"),
            "agent_id": reader.agent_id,
            "initiative": None,
            "knowledge": [],
        }
        if task_id is not None:
            context["task_id"] = task_id

        if initiative_id:
            init_path = DrivePathBuilder.initiative_path(initiative_id)
            if self.transport.exists(init_path):
                rec = self.transport.read_json(init_path)
                cls = self._effective_classification(rec, "initiative")
                if (
                    cls is not None
                    and self.authz.can_read(reader, cls)
                    and not rec.get(ORPHAN_MARKER)
                ):
                    context["initiative"] = rec

        if knowledge_ids:
            for kid in knowledge_ids:
                if kid.startswith("PAGE-"):
                    try:
                        page = self.wiki.get_knowledge_page(kid, caller=agent_id)
                    except FileNotFoundError:
                        continue
                    if not include_review_items and page.get("status") in {
                        "proposed",
                        "disputed",
                        "superseded",
                        "archived",
                    }:
                        continue
                    context["knowledge"].append(page)
                else:
                    context["knowledge"].extend(
                        self._read_legacy_kb(
                            reader, kid, include_review_items=include_review_items
                        )
                    )

        if entity_ids:
            nodes_by_id: dict[str, dict[str, Any]] = {}
            edges_by_id: dict[str, dict[str, Any]] = {}
            for eid in entity_ids:
                try:
                    traversal = self.graph.get_relationships(
                        eid,
                        depth=depth,
                        as_of=as_of,
                        valid_at=valid_at,
                        caller=agent_id,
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

    def get_pending_approvals(self, *, caller: Any = None) -> list[dict[str, Any]]:
        reader = self.authz.reader(caller)
        paths = self.transport.list_paths(f"{APPROVAL_QUEUE_LAYER}/")
        pending: list[dict[str, Any]] = []
        for path in paths:
            rec = self.transport.read_json(path)
            if rec.get("status") != "pending":
                continue
            cls = self._effective_classification(rec, "approval") or "restricted"
            if not self.authz.can_read(reader, cls):
                continue
            pending.append(rec)
        self._audit(
            actor_id=reader.agent_id,
            operation="get_pending_approvals",
            resource_type="approval_queue",
            resource_id="pending",
            classification="restricted",
            result="allowed",
            reason_code=f"returned_{len(pending)}",
            source_reference=APPROVAL_QUEUE_LAYER,
        )
        return pending

    # --- Checkpoint & verification helpers ---

    def _save_checkpoint(
        self, checkpoint_id: str, state: dict[str, Any], *, tx: Any = None
    ) -> str:
        path = DrivePathBuilder.checkpoint_path(checkpoint_id)
        try:
            if tx is not None:
                tx.write_json(path, state)
            else:
                self.transport.write_json(path, state)
        except DriveMemoryError as exc:
            raise CheckpointError(f"Failed to save checkpoint '{checkpoint_id}': {exc}") from exc
        return path

    def save_checkpoint(
        self,
        checkpoint_id: str,
        state: dict[str, Any],
        *,
        actor: ActorPrincipal,
    ) -> str:
        path = DrivePathBuilder.checkpoint_path(checkpoint_id)
        principal = self.authz.authorize_write(actor, action=WRITE_ACTION, resource=path)
        cls = str(state.get("classification") or "internal")
        saved, _ = self.consistency.execute_mutation(
            actor_id=principal.agent_id,
            operation="save_checkpoint",
            resource_type="checkpoint",
            resource_id=checkpoint_id,
            classification=cls,
            fn=lambda tx: self._save_checkpoint(checkpoint_id, state, tx=tx),
            advance_epoch=False,
            audit_on_commit=False,
            source_provenance=path,
        )
        self._audit(
            actor_id=principal.agent_id,
            operation="save_checkpoint",
            resource_type="checkpoint",
            resource_id=checkpoint_id,
            classification=cls,
            result="allowed",
            reason_code="saved",
            source_reference=saved,
        )
        return saved

    def load_checkpoint(self, checkpoint_id: str, *, caller: Any = None) -> dict[str, Any]:
        omitted = caller is None
        reader = self.authz.reader(caller)
        path = DrivePathBuilder.checkpoint_path(checkpoint_id)
        rec = self.transport.read_json(path)
        raw_cls = rec.get("classification")
        cls = (
            self._effective_classification(rec, CHECKPOINTS_LAYER)
            if raw_cls is not None
            else "internal"
        )
        if cls is None or not self._can_read_direct(reader, cls, omitted_caller=omitted):
            self._audit(
                actor_id=reader.agent_id,
                operation="load_checkpoint",
                resource_type="checkpoint",
                resource_id=checkpoint_id,
                classification=cls or "invalid",
                result="denied",
                reason_code="insufficient_clearance",
                source_reference=path,
            )
            raise PermissionDeniedError(
                f"Caller '{reader.agent_id}' lacks clearance for checkpoint '{checkpoint_id}'"
            )
        self._audit(
            actor_id=reader.agent_id,
            operation="load_checkpoint",
            resource_type="checkpoint",
            resource_id=checkpoint_id,
            classification=cls,
            result="allowed",
            reason_code="authorized",
            source_reference=path,
            record_version=rec.get("record_version"),
        )
        return rec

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

    def _validate_write_classification(self, value: Any) -> str | None:
        if value is None:
            return None
        return self.authz.taxonomy.normalize_classification(value)

    def _build_write_result(
        self,
        *,
        path: str,
        record_id: str,
        record_version: int,
        checkpoint_path: str | None = None,
    ) -> WriteResult:
        return WriteResult(
            path=path,
            record_id=record_id,
            record_version=record_version,
            verified=True,
            checkpoint_path=checkpoint_path,
        )

    def _persist_new_record(
        self,
        layer: str,
        schema_name: str,
        record: dict[str, Any],
        *,
        principal: ActorPrincipal,
        validated_cls: str | None,
        tx: Any,
    ) -> WriteResult:
        self._validator.validate_record(record, schema_name)
        path = DrivePathBuilder.record_path(layer, record["id"])
        if self.transport.exists(path):
            raise ConcurrencyConflictError(f"Record already exists: {path}")
        tx.write_json(path, record)
        verified = self.verify_write(path, record["id"], record["record_version"], record)
        self._audit(
            actor_id=principal.agent_id,
            operation="create_record",
            resource_type=schema_name,
            resource_id=str(record["id"]),
            classification=validated_cls or "internal",
            result="allowed",
            reason_code="verified",
            source_reference=path,
            record_version=record.get("record_version"),
        )
        return WriteResult(
            path=path,
            record_id=record["id"],
            record_version=record["record_version"],
            verified=verified,
        )

    def _persist_updated_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
        *,
        principal: ActorPrincipal,
        action: str,
        tx: Any,
    ) -> WriteResult:
        path = DrivePathBuilder.record_path(layer, record_id)
        current = self.transport.read_json(path)
        current_cls = self._validate_write_classification(current.get("classification"))
        new_cls = self._validate_write_classification(updated_record.get("classification"))
        if current_cls is not None:
            self.authz.authorize_write(
                principal, action=action, resource=path, classification=current_cls
            )
        if new_cls is not None:
            self.authz.authorize_write(
                principal, action=action, resource=path, classification=new_cls
            )
        if (
            current_cls is not None
            and (
                new_cls is None
                or self.authz.taxonomy.classification_rank(new_cls)
                < self.authz.taxonomy.classification_rank(current_cls)
            )
            and principal.agent_id != "owner"
        ):
            raise PermissionDeniedError("Declassification requires the owner")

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
        checkpoint_path = self._save_checkpoint(
            f"pre-update-{record_id}-v{expected_version}", current, tx=tx
        )
        tx.write_json(path, updated_record)
        verified = self.verify_write(
            path,
            record_id,
            updated_record["record_version"],
            updated_record,
        )
        self._audit(
            actor_id=principal.agent_id,
            operation="update_record",
            resource_type=schema_name,
            resource_id=record_id,
            classification=new_cls or current_cls or "internal",
            result="allowed",
            reason_code="verified",
            source_reference=path,
            record_version=updated_record.get("record_version"),
        )
        return WriteResult(
            path=path,
            record_id=record_id,
            record_version=updated_record["record_version"],
            verified=verified,
            checkpoint_path=checkpoint_path,
        )

    def create_record(
        self,
        layer: str,
        schema_name: str,
        record: dict[str, Any],
        *,
        actor: ActorPrincipal,
        action: str = WRITE_ACTION,
        sync_epoch: bool = True,
        expected_consistency_epoch: int | None = None,
        idempotency_key: str | None = None,
    ) -> WriteResult:
        outcome = self.consistency.governed_write(
            layer=layer,
            schema_name=schema_name,
            record=record,
            actor=actor,
            action=action,
            expected_consistency_epoch=expected_consistency_epoch,
            route_conflicts_for_review=False,
            idempotency_key=idempotency_key,
            advance_epoch=sync_epoch,
        )
        return outcome["write_result"]

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
        *,
        actor: ActorPrincipal,
        action: str = WRITE_ACTION,
        sync_epoch: bool = True,
        expected_consistency_epoch: int | None = None,
        idempotency_key: str | None = None,
    ) -> WriteResult:
        outcome = self.consistency.governed_update(
            layer=layer,
            schema_name=schema_name,
            record_id=record_id,
            updated_record=updated_record,
            expected_version=expected_version,
            actor=actor,
            action=action,
            expected_consistency_epoch=expected_consistency_epoch,
            idempotency_key=idempotency_key,
            advance_epoch=sync_epoch,
        )
        return outcome["write_result"]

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
        """Resolve a conflict record via CrossAgentConsistencyCoordinator."""
        return self.consistency.resolve_conflict(
            conflict_id,
            actor=actor,
            resolution_notes=resolution_notes,
            winning_record_id=winning_record_id,
            superseded_record_ids=superseded_record_ids,
            expected_consistency_epoch=expected_consistency_epoch,
        )

    def retrieve(self, request: RetrievalRequest, *, caller: Any = None) -> Any:
        """Serve retrieval according to the rollout state.

        `pilot` and `production` use hybrid retrieval; every other state, including
        no state, uses the legacy path. The two paths return different response types.
        """
        from services.rollout_controller import RolloutController

        mode = RolloutController(self).get_state().get("active_retrieval_mode")
        if mode == "hybrid":
            return self.retrieve_hybrid(request, caller=caller)
        return self.retrieve_context(request, caller=caller)

    def retrieve_hybrid(
        self,
        request: RetrievalRequest,
        *,
        caller: Any = None,
        semantic_retriever: Any = None,
    ) -> Any:
        """Delegate task-aware 9-stage hybrid retrieval (MEM-05) to HybridRetrievalService.

        Raises `RolloutGateError` unless the rollout phase is `pilot` or `production`.
        """
        from services.retrieval_service import HybridRetrievalService
        from services.rollout_controller import RolloutController

        state = RolloutController(self).get_state()
        if state.get("active_retrieval_mode") != "hybrid":
            raise RolloutGateError(
                f"Hybrid retrieval requires phase pilot or production, not '{state.get('phase')}'"
            )

        return HybridRetrievalService(
            self, semantic_retriever=semantic_retriever, cache=self.cache
        ).retrieve(request, caller=caller)

    def append_evidence(
        self,
        evidence_record: dict[str, Any],
        *,
        actor: ActorPrincipal,
    ) -> WriteResult:
        principal = self.authz.authenticator.verify(actor)
        action = (
            WRITE_ACTION
            if principal.agent_id in {"owner", "agent-chief-of-staff"}
            else "append_provisional_evidence"
        )
        return self.create_record(
            RAW_RESEARCH_LAYER, "evidence", evidence_record, actor=principal, action=action
        )

    def submit_change_proposal(
        self,
        proposal_record: dict[str, Any],
        *,
        actor: ActorPrincipal,
    ) -> WriteResult:
        return self.create_record(
            STAGING_LAYER, "change-proposal", proposal_record, actor=actor, action=PROPOSE_ACTION
        )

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
            verified = self._approvals.verify_approval(
                rec,
                required_scope=required_scope,
                target_record_id=target_record_id,
                target_version=target_version,
                now=now,
            )
        except ApprovalError as exc:
            self._audit(
                actor_id=str(rec.get("approved_by") or "unknown"),
                operation="verify_approval",
                resource_type="approval",
                resource_id=approval_id,
                classification=str(rec.get("classification") or "restricted"),
                result="denied",
                reason_code="approval_verification_failed",
                source_reference=path,
                record_version=target_version,
            )
            raise PermissionDeniedError(str(exc)) from exc
        self._audit(
            actor_id=str(verified.get("approved_by") or "owner"),
            operation="verify_approval",
            resource_type="approval",
            resource_id=approval_id,
            classification=str(verified.get("classification") or "restricted"),
            result="allowed",
            reason_code="approval_verified",
            source_reference=path,
            record_version=target_version,
        )
        return verified
