"""Task-aware 9-stage hybrid retrieval engine (MEM-05).

Reuses the existing MemoryService, KnowledgeWikiService, GraphMemoryService,
MemoryAuthorizer, MemoryCache, and AppendOnlyMemoryAuditLogger without introducing
any paid vector database or mandatory external embedding service.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from core.exceptions import PermissionDeniedError
from services.memory_cache import MemoryCache
from services.memory_service import (
    ACTIVE_INITIATIVES_LAYER,
    EPISODIC_MEMORY_PREFIX,
    RAW_RESEARCH_LAYER,
    SHARED_KNOWLEDGE_PREFIX,
    DrivePathBuilder,
    MemoryService,
    RetrievalRequest,
)
from services.memory_taxonomy import ORPHAN_MARKER
from services.retrieval_explainability import build_inclusion_reasons, summarize_record
from services.retrieval_filters import (
    DEFAULT_PROFILES,
    DEFAULT_SOURCE_AUTHORITY,
    RetrievalProfile,
    extract_exact_ids,
    is_temporally_valid,
    keyword_score,
    matches_metadata_filters,
    normalize_iso_str,
    parse_iso,
    resolve_profile,
    source_authority_score,
)
from services.retrieval_ranker import (
    LAYER_PRIORITY,
    RankedCandidate,
    compute_recency_score,
    compute_score_breakdown,
    detect_conflicts,
    estimate_tokens,
)

RETRIEVAL_VERSION = "1.0.0"
DECISIONS_PREFIX = "05 - Decisions and Approvals/"
CONSTITUTION_PREFIX = "01 - Business Constitution/"
# Semantic hits carry a layer name, not a path. An unknown layer is refused.
SEMANTIC_FOLDERS: dict[str, str] = {
    "constitution": CONSTITUTION_PREFIX.rstrip("/"),
    "knowledge": SHARED_KNOWLEDGE_PREFIX.rstrip("/"),
    "wiki": SHARED_KNOWLEDGE_PREFIX.rstrip("/"),
    "graph_entity": SHARED_KNOWLEDGE_PREFIX.rstrip("/"),
    "graph_relationship": SHARED_KNOWLEDGE_PREFIX.rstrip("/"),
    "initiative": ACTIVE_INITIATIVES_LAYER,
    "task": ACTIVE_INITIATIVES_LAYER,
    "episodic": EPISODIC_MEMORY_PREFIX.rstrip("/"),
    "decision": DECISIONS_PREFIX.rstrip("/"),
    "evidence": RAW_RESEARCH_LAYER,
}
DERIVED_SUBPREFIXES: tuple[str, ...] = (
    "02 - Shared Business Knowledge/Compiled Wiki/",
    "02 - Shared Business Knowledge/Compiled Wiki History/",
    "02 - Shared Business Knowledge/Knowledge Graph/",
)


class SemanticRetriever(Protocol):
    """Optional provider interface for free/local semantic retrieval (never mandatory)."""

    def search(self, query: str, *, limit: int = 10) -> list[dict[str, Any]]: ...


TaskAwareRetrievalRequest = RetrievalRequest


@dataclass(frozen=True)
class RetrievalResult:
    """Versioned, explainable result item returned by HybridRetrievalService."""

    record_id: str
    record_type: str
    source_layer: str
    title: str
    summary: str
    relevance_score: float
    source_authority: float
    validation_status: str
    classification: str
    valid_from: str | None
    valid_to: str | None
    recorded_from: str | None
    recorded_to: str | None
    provenance: list[dict[str, Any]]
    relationship_context: list[dict[str, Any]]
    retrieval_methods: list[str]
    inclusion_reasons: list[str]
    conflict_status: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "record_type": self.record_type,
            "source_layer": self.source_layer,
            "title": self.title,
            "summary": self.summary,
            "relevance_score": self.relevance_score,
            "source_authority": self.source_authority,
            "validation_status": self.validation_status,
            "classification": self.classification,
            "valid_from": self.valid_from,
            "valid_to": self.valid_to,
            "recorded_from": self.recorded_from,
            "recorded_to": self.recorded_to,
            "provenance": self.provenance,
            "relationship_context": self.relationship_context,
            "retrieval_methods": self.retrieval_methods,
            "inclusion_reasons": self.inclusion_reasons,
            "conflict_status": self.conflict_status,
        }


@dataclass(frozen=True)
class TaskAwareRetrievalResponse:
    """Overall versioned MEM-05 retrieval response envelope."""

    request_id: str
    retrieval_version: str
    reader_id: str | None
    results: tuple[RetrievalResult, ...]
    excluded_count: int
    conflict_count: int
    truncated: bool
    context_budget_used: int
    latency_ms: float
    cache_hit: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "retrieval_version": self.retrieval_version,
            "reader_id": self.reader_id,
            "results": [r.to_dict() for r in self.results],
            "excluded_count": self.excluded_count,
            "conflict_count": self.conflict_count,
            "truncated": self.truncated,
            "context_budget_used": self.context_budget_used,
            "latency_ms": self.latency_ms,
            "cache_hit": self.cache_hit,
        }


class HybridRetrievalService:
    """9-stage task-aware hybrid retrieval engine over Phonics Planet's memory layers."""

    def __init__(
        self,
        memory_service: MemoryService,
        *,
        semantic_retriever: SemanticRetriever | None = None,
        profiles: dict[str, RetrievalProfile] | None = None,
        authority_policy: dict[str, float] | None = None,
        cache: MemoryCache | None = None,
    ) -> None:
        self.memory = memory_service
        self.semantic = semantic_retriever
        self.profiles = profiles or DEFAULT_PROFILES
        self.authority_policy = authority_policy or DEFAULT_SOURCE_AUTHORITY
        self.cache = cache if cache is not None else memory_service.cache
        if self.cache is not None and self.cache is not memory_service.cache:
            memory_service.wiki.add_listener(self.cache.invalidate)
            memory_service.graph.add_listener(self.cache.invalidate)

    def _effective_cls(self, rec: dict[str, Any], default_layer: str) -> str | None:
        return self.memory._effective_classification(rec, default_layer)

    def _can_read_record(self, reader: Any, rec: dict[str, Any], default_layer: str) -> str | None:
        cls = self._effective_cls(rec, default_layer)
        if cls is None:
            return None
        if not self.memory.authz.can_read(reader, cls):
            return None
        return cls

    def retrieve(
        self,
        request: TaskAwareRetrievalRequest,
        *,
        caller: Any = None,
    ) -> TaskAwareRetrievalResponse:
        start_ns = time.perf_counter_ns()
        request_id = f"RET-{uuid.uuid4().hex[:12].upper()}"

        # Stage 1: Request normalisation & caller identity resolution
        if request.time_horizon not in {"current", "recent", "historical", "unrestricted"}:
            raise ValueError(f"Invalid time_horizon: {request.time_horizon!r}")
        reader = self.memory.authz.reader(caller)
        clearance = self.memory.authz.taxonomy.reader_clearance(reader, self.memory.authz.clearances)
        profile = resolve_profile(request.retrieval_profile, request.task_type, self.profiles)

        max_results = request.max_results if request.max_results is not None else profile.max_results
        max_tokens = (
            request.max_context_tokens
            if request.max_context_tokens is not None
            else profile.max_context_tokens
        )
        if max_results < 1:
            raise ValueError("max_results must be >= 1")
        if max_tokens < 64:
            raise ValueError("max_context_tokens must be >= 64")

        valid_at_dt = parse_iso(request.valid_at)
        as_of_dt = parse_iso(request.as_of)
        valid_at_iso = normalize_iso_str(valid_at_dt)
        as_of_iso = normalize_iso_str(as_of_dt)

        # Permission-aware cache check
        cache_key: str | None = None
        if self.cache is not None:
            cache_key = self.cache.make_key(
                reader,
                "hybrid_retrieve",
                {
                    "query": request.query,
                    "task_id": request.task_id,
                    "task_type": request.task_type,
                    "initiative_id": request.initiative_id,
                    "product_ids": list(request.product_ids),
                    "persona_ids": list(request.persona_ids),
                    "entity_ids": list(request.entity_ids),
                    "knowledge_ids": list(request.knowledge_ids),
                    "relationship_types": list(request.relationship_types),
                    "time_horizon": request.time_horizon,
                    "include_review_items": request.include_review_items,
                    "max_results": max_results,
                    "max_context_tokens": max_tokens,
                    "profile": profile.profile_id,
                },
                clearance=clearance,
                as_of=as_of_iso,
                valid_at=valid_at_iso,
            )
            hit, cached = self.cache.get(cache_key)
            if hit:
                elapsed_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 3)
                return TaskAwareRetrievalResponse(
                    request_id=request_id,
                    retrieval_version=RETRIEVAL_VERSION,
                    reader_id=cached.reader_id,
                    results=cached.results,
                    excluded_count=cached.excluded_count,
                    conflict_count=cached.conflict_count,
                    truncated=cached.truncated,
                    context_budget_used=cached.context_budget_used,
                    latency_ms=elapsed_ms,
                    cache_hit=True,
                )

        candidates: dict[str, RankedCandidate] = {}
        excluded_count = 0
        classes_seen: list[str] = []
        rel_context_by_entity: dict[str, list[dict[str, Any]]] = {}

        def _consider(
            *,
            record_id: str,
            record_type: str,
            source_layer: str,
            payload: dict[str, Any],
            method: str,
            is_exact: bool = False,
            is_graph_hit: bool = False,
            kw_score: float = 0.0,
            kw_reasons: list[str] | None = None,
            prov: list[dict[str, Any]] | None = None,
        ) -> None:
            nonlocal excluded_count
            if payload.get(ORPHAN_MARKER):
                return
            default_cls_layer = (
                "owner_only"
                if source_layer == "constitution"
                else source_layer
            )
            cls = self._can_read_record(reader, payload, default_cls_layer)
            if cls is None:
                # Never disclose restricted/inaccessible record existence or counts (PRD §6).
                return

            status = str(payload.get("status", "active"))
            val_status = str(payload.get("validation_status", "unverified"))
            promo_state = str(payload.get("promotion_state", ""))
            if not request.include_review_items and (
                status
                in {
                    "superseded",
                    "archived",
                    "proposed",
                    "disputed",
                    "captured",
                    "candidate",
                    "under_review",
                    "rejected",
                    "deferred",
                    "duplicate",
                }
                or promo_state
                in {
                    "captured",
                    "candidate",
                    "under_review",
                    "rejected",
                    "deferred",
                    "duplicate",
                }
                or val_status in {"expired", "rejected"}
            ):
                excluded_count += 1
                return

            if not is_temporally_valid(
                payload,
                time_horizon=request.time_horizon,
                valid_at=valid_at_dt,
                as_of=as_of_dt,
            ):
                excluded_count += 1
                return

            if not is_exact and not matches_metadata_filters(
                payload,
                product_ids=tuple(request.product_ids),
                persona_ids=tuple(request.persona_ids),
                initiative_id=request.initiative_id,
                task_type=request.task_type,
            ):
                excluded_count += 1
                return

            classes_seen.append(cls)
            if valid_at_dt or as_of_dt or request.time_horizon == "historical":
                temp_score = 1.0
            else:
                ref_dt = parse_iso(
                    payload.get("updated_at")
                    or payload.get("recorded_from")
                    or payload.get("created_at")
                )
                age_days = (
                    (datetime.now(UTC) - ref_dt).total_seconds() / 86400.0
                    if ref_dt is not None
                    else None
                )
                recency = compute_recency_score(age_days)
                temp_score = recency if status == "active" else round(0.75 * recency, 4)
            existing = candidates.get(record_id)
            if existing is not None:
                merged_methods = list(dict.fromkeys([*existing.retrieval_methods, method]))
                merged_reasons = list(dict.fromkeys([*existing.keyword_reasons, *(kw_reasons or [])]))
                candidates[record_id] = RankedCandidate(
                    record_id=record_id,
                    record_type=existing.record_type,
                    source_layer=existing.source_layer,
                    classification=cls,
                    validation_status=existing.validation_status,
                    payload=existing.payload,
                    provenance=existing.provenance or (prov or []),
                    relationship_context=rel_context_by_entity.get(record_id, existing.relationship_context),
                    retrieval_methods=merged_methods,
                    keyword_score=max(existing.keyword_score, kw_score),
                    keyword_reasons=merged_reasons,
                    is_exact=existing.is_exact or is_exact,
                    is_graph_hit=existing.is_graph_hit or is_graph_hit,
                    temporal_score=max(existing.temporal_score, temp_score),
                )
                return

            resolved_prov = list(prov) if prov is not None else []
            if not resolved_prov:
                raw_p = payload.get("provenance")
                if isinstance(raw_p, list):
                    resolved_prov = [p for p in raw_p if isinstance(p, dict)]
                elif isinstance(raw_p, dict):
                    resolved_prov = [raw_p]
                elif isinstance(payload.get("claims"), list):
                    resolved_prov = [c for c in payload["claims"] if isinstance(c, dict)]

            candidates[record_id] = RankedCandidate(
                record_id=record_id,
                record_type=record_type,
                source_layer=source_layer,
                classification=cls,
                validation_status=val_status,
                payload=payload,
                provenance=resolved_prov,
                relationship_context=rel_context_by_entity.get(record_id, []),
                retrieval_methods=[method],
                keyword_score=kw_score,
                keyword_reasons=list(kw_reasons or []),
                is_exact=is_exact,
                is_graph_hit=is_graph_hit,
                temporal_score=temp_score,
            )

        # Stage 2: Exact ID lookup (explicit IDs + IDs embedded in query text)
        exact_ids = list(
            dict.fromkeys(
                [
                    *([request.initiative_id] if request.initiative_id else []),
                    *([request.task_id] if request.task_id else []),
                    *request.knowledge_ids,
                    *request.entity_ids,
                    *extract_exact_ids(request.query),
                ]
            )
        )
        for eid in exact_ids:
            if eid.startswith("INIT-"):
                p = DrivePathBuilder.initiative_path(eid)
                if self.memory.authz.can_read_path(reader, p) and self.memory.transport.exists(p):
                    rec = self.memory.transport.read_json(p)
                    _consider(
                        record_id=eid,
                        record_type="initiative",
                        source_layer="initiative",
                        payload=rec,
                        method="exact_lookup",
                        is_exact=True,
                    )
            elif eid.startswith("TASK-"):
                p = DrivePathBuilder.record_path(ACTIVE_INITIATIVES_LAYER, eid)
                if self.memory.authz.can_read_path(reader, p) and self.memory.transport.exists(p):
                    rec = self.memory.transport.read_json(p)
                    _consider(
                        record_id=eid,
                        record_type="task",
                        source_layer="task",
                        payload=rec,
                        method="exact_lookup",
                        is_exact=True,
                    )
            elif eid.startswith("PAGE-"):
                try:
                    page = self.memory.wiki.get_knowledge_page(eid, caller=caller)
                    _consider(
                        record_id=eid,
                        record_type="knowledge_page",
                        source_layer="wiki",
                        payload=page,
                        method="exact_lookup",
                        is_exact=True,
                    )
                except (FileNotFoundError, PermissionDeniedError):
                    pass
            elif eid.startswith("ENT-"):
                try:
                    ent = self.memory.graph.get_entity(
                        eid, valid_at=valid_at_dt, known_at=as_of_dt, caller=caller
                    )
                    _consider(
                        record_id=eid,
                        record_type="entity",
                        source_layer="graph_entity",
                        payload=ent,
                        method="exact_lookup",
                        is_exact=True,
                    )
                except (FileNotFoundError, PermissionDeniedError):
                    pass
            elif eid.startswith("REL-"):
                try:
                    rel_history = self.memory.graph.get_history(
                        eid, valid_at=valid_at_dt, known_at=as_of_dt, caller=caller
                    )
                    for rel in rel_history:
                        _consider(
                            record_id=eid,
                            record_type="relationship",
                            source_layer="graph_relationship",
                            payload=rel,
                            method="exact_lookup",
                            is_exact=True,
                        )
                except (FileNotFoundError, PermissionDeniedError):
                    pass
            elif eid.startswith("KB-"):
                for rec in self.memory._read_knowledge_records(
                    reader, eid, include_review_items=request.include_review_items
                ):
                    _consider(
                        record_id=str(rec.get("id", eid)),
                        record_type="knowledge",
                        source_layer="knowledge",
                        payload=rec,
                        method="exact_lookup",
                        is_exact=True,
                    )
            elif eid.startswith("DEC-"):
                for p in self.memory.transport.list_paths(DECISIONS_PREFIX):
                    if p.endswith(f"/{eid}.json") and self.memory.authz.can_read_path(reader, p):
                        rec = self.memory.transport.read_json(p)
                        _consider(
                            record_id=eid,
                            record_type="decision",
                            source_layer="decision",
                            payload=rec,
                            method="exact_lookup",
                            is_exact=True,
                        )
            elif eid.startswith("EVD-"):
                p = DrivePathBuilder.record_path(RAW_RESEARCH_LAYER, eid)
                if self.memory.authz.can_read_path(reader, p) and self.memory.transport.exists(p):
                    rec = self.memory.transport.read_json(p)
                    _consider(
                        record_id=eid,
                        record_type="evidence",
                        source_layer="evidence",
                        payload=rec,
                        method="exact_lookup",
                        is_exact=True,
                    )

        # Stages 3 & 4: Metadata filtering + tokenised/weighted keyword retrieval
        has_metadata_filter = bool(request.product_ids or request.persona_ids or request.task_type)
        if request.query.strip() or has_metadata_filter:
            # Wiki pages
            if request.query.strip():
                try:
                    wiki_pages = self.memory.wiki.search_knowledge(
                        request.query,
                        as_of=as_of_dt,
                        caller=caller,
                        include_review_items=request.include_review_items,
                        limit=max_results * 2,
                    )
                except PermissionDeniedError:
                    wiki_pages = []
                for page in wiki_pages:
                    kw, reasons = keyword_score(request.query, page)
                    _consider(
                        record_id=str(page["id"]),
                        record_type="knowledge_page",
                        source_layer="wiki",
                        payload=page,
                        method="keyword_wiki",
                        kw_score=max(kw, 0.30),
                        kw_reasons=reasons,
                    )

            # Shared KB, Decisions, Evidence, Episodic, Constitution
            scan_specs = (
                (SHARED_KNOWLEDGE_PREFIX, "knowledge", "knowledge"),
                (DECISIONS_PREFIX, "decision", "decision"),
                (RAW_RESEARCH_LAYER + "/", "evidence", "evidence"),
                (EPISODIC_MEMORY_PREFIX, "episodic", "episodic"),
                (CONSTITUTION_PREFIX, "constitution", "constitution"),
            )
            for prefix, rec_type, layer in scan_specs:
                for path in self.memory.transport.list_paths(prefix):
                    if prefix == SHARED_KNOWLEDGE_PREFIX and any(
                        path.startswith(sub) for sub in DERIVED_SUBPREFIXES
                    ):
                        continue
                    if not path.endswith(".json"):
                        continue  # PDFs and Google Docs sit beside the records
                    if not self.memory.authz.can_read_path(reader, path):
                        continue
                    rec = self.memory.transport.read_json(path)
                    rec_id = str(rec.get("id") or path.rsplit("/", 1)[-1].removesuffix(".json"))
                    if request.query.strip():
                        kw, reasons = keyword_score(request.query, rec)
                        if kw <= 0:
                            continue
                        method = "keyword"
                    else:
                        kw, reasons = 0.5, ["metadata_filter_match"]
                        method = "metadata_filter"
                    _consider(
                        record_id=rec_id,
                        record_type=rec_type,
                        source_layer=layer,
                        payload=rec,
                        method=method,
                        kw_score=kw,
                        kw_reasons=reasons,
                    )

        # Stage 5: Graph retrieval (per-hop authorized traversal via GraphMemoryService)
        rel_types = list(request.relationship_types) if request.relationship_types else list(profile.relationship_types)
        for eid in request.entity_ids:
            if not eid.startswith("ENT-"):
                continue
            try:
                traversal = self.memory.graph.get_relationships(
                    eid,
                    relationship_types=rel_types,
                    depth=profile.graph_depth,
                    as_of=as_of_dt,
                    valid_at=valid_at_dt,
                    caller=caller,
                    include_review_items=request.include_review_items,
                )
            except (PermissionDeniedError, FileNotFoundError):
                continue

            for edge in traversal.edges:
                edge_summary = {
                    "relationship_id": edge.get("relationship_id"),
                    "relationship_type": edge.get("relationship_type"),
                    "source_entity_id": edge.get("source_entity_id"),
                    "target_entity_id": edge.get("target_entity_id"),
                }
                for key in (edge.get("source_entity_id"), edge.get("target_entity_id")):
                    if key:
                        rel_context_by_entity.setdefault(str(key), []).append(edge_summary)
                _consider(
                    record_id=str(edge["relationship_id"]),
                    record_type="relationship",
                    source_layer="graph_relationship",
                    payload=edge,
                    method="graph_traversal",
                    is_graph_hit=True,
                )
            for node in traversal.nodes:
                nid = str(node["entity_id"])
                kw, reasons = keyword_score(request.query, node) if request.query else (0.0, [])
                _consider(
                    record_id=nid,
                    record_type="entity",
                    source_layer="graph_entity",
                    payload=node,
                    method="graph_traversal",
                    is_graph_hit=True,
                    kw_score=kw,
                    kw_reasons=reasons,
                )

        # Stage 6: Optional semantic retrieval (zero mandatory external dependencies)
        if self.semantic is not None and request.query.strip():
            for hit in self.semantic.search(request.query, limit=max_results):
                rec_id = str(hit.get("id") or hit.get("record_id") or "")
                if not rec_id:
                    continue
                folder = SEMANTIC_FOLDERS.get(str(hit.get("source_layer", "knowledge")), "")
                if not self.memory.authz.can_read_path(reader, f"{folder}/{rec_id}.json"):
                    continue
                _consider(
                    record_id=rec_id,
                    record_type=str(hit.get("record_type", "knowledge")),
                    source_layer=str(hit.get("source_layer", "knowledge")),
                    payload=hit,
                    method="semantic",
                    kw_score=float(hit.get("semantic_score", 0.5)),
                )

        # Stage 7: Deduplication & conflict detection
        cand_list = list(candidates.values())
        conflict_map, conflict_count = detect_conflicts(cand_list)

        # Stage 8: Explainable ranking
        scored: list[tuple[float, int, RetrievalResult]] = []
        for cand in cand_list:
            conflict_st = conflict_map.get(cand.record_id, "none")
            total, breakdown = compute_score_breakdown(
                cand,
                weights=profile.weights,
                authority_policy=self.authority_policy,
            )
            authority = source_authority_score(
                cand.source_layer, cand.validation_status, policy=self.authority_policy
            )
            title, summary = summarize_record(cand.payload)
            reasons = build_inclusion_reasons(
                retrieval_methods=cand.retrieval_methods,
                keyword_reasons=cand.keyword_reasons,
                source_layer=cand.source_layer,
                conflict_status=conflict_st,
                score_breakdown=breakdown,
            )
            result_item = RetrievalResult(
                record_id=cand.record_id,
                record_type=cand.record_type,
                source_layer=cand.source_layer,
                title=title,
                summary=summary,
                relevance_score=total,
                source_authority=authority,
                validation_status=cand.validation_status,
                classification=cand.classification,
                valid_from=cand.payload.get("valid_from"),
                valid_to=cand.payload.get("valid_to"),
                recorded_from=cand.payload.get("recorded_from") or cand.payload.get("created_at"),
                recorded_to=cand.payload.get("recorded_to"),
                provenance=cand.provenance,
                relationship_context=rel_context_by_entity.get(cand.record_id, cand.relationship_context),
                retrieval_methods=cand.retrieval_methods,
                inclusion_reasons=reasons,
                conflict_status=conflict_st,
            )
            scored.append((total, LAYER_PRIORITY.get(cand.source_layer, 9), result_item))

        scored.sort(key=lambda item: (-item[0], item[1], item[2].record_id))

        # Stage 9: Context assembly under max_results and max_context_tokens budget
        selected: list[RetrievalResult] = []
        budget_used = 0
        truncated = False
        for _, _, res in scored:
            if len(selected) >= max_results:
                truncated = True
                break
            cost = estimate_tokens(f"{res.record_id} {res.title} {res.summary}")
            if selected and budget_used + cost > max_tokens:
                truncated = True
                break
            selected.append(res)
            budget_used += cost

        elapsed_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 3)
        response = TaskAwareRetrievalResponse(
            request_id=request_id,
            retrieval_version=RETRIEVAL_VERSION,
            reader_id=reader.agent_id,
            results=tuple(selected),
            excluded_count=excluded_count,
            conflict_count=conflict_count,
            truncated=truncated,
            context_budget_used=budget_used,
            latency_ms=elapsed_ms,
            cache_hit=False,
        )

        # Cache (never caches owner_only responses; MemoryCache enforces that invariant)
        if self.cache is not None and cache_key is not None:
            self.cache.set(cache_key, response, classifications=classes_seen)

        # Non-leaking audit event (never logs excluded record IDs or payloads)
        self.memory.audit.log_event(
            actor_id=reader.agent_id or "anonymous",
            operation="hybrid_retrieve",
            resource_type="retrieval",
            resource_id=request_id,
            classification=clearance or "internal",
            result="allowed",
            reason_code=f"returned_{len(selected)}_conflicts_{conflict_count}",
            source_reference=f"profile:{profile.profile_id}",
        )
        return response
