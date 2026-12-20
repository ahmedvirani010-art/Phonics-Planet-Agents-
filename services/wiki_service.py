"""Compiled Knowledge Wiki service over governed Google Drive memory (MEM-02)."""

from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from core.exceptions import PermissionDeniedError, SchemaValidationError
from services.memory_service import (
    COMPILED_WIKI_LAYER,
    DrivePathBuilder,
    MemoryService,
    WriteResult,
)

VALID_PAGE_TYPES: frozenset[str] = frozenset(
    {"entity", "concept", "initiative", "decision", "process", "evidence", "lesson"}
)
_AUTHORITY_RANK: dict[str, int] = {
    "authoritative": 4,
    "validated": 3,
    "provisional": 2,
    "captured": 1,
}
_TOKEN_RE = re.compile(r"[a-z0-9]+")
VALID_ASSERTION_TYPES: frozenset[str] = frozenset(
    {"source_fact", "derived_conclusion", "hypothesis", "recommendation"}
)
DERIVED_ASSERTION_TYPES: frozenset[str] = frozenset(
    {"derived_conclusion", "hypothesis", "recommendation"}
)
AUTHORIZED_PUBLISHERS: frozenset[str] = frozenset({"agent-chief-of-staff", "owner"})
INACTIVE_SOURCE_STATUSES: frozenset[str] = frozenset(
    {"superseded", "archived", "expired", "rejected"}
)
_VOLATILE_HASH_KEYS: frozenset[str] = frozenset({"drive_file_id"})


def _utc_now(now: datetime | None = None) -> datetime:
    return (now or datetime.now(UTC)).astimezone(UTC)


def _utc_now_iso(now: datetime | None = None) -> str:
    return _utc_now(now).isoformat().replace("+00:00", "Z")


def _utc_today_iso(now: datetime | None = None) -> str:
    return _utc_now(now).date().isoformat()


def compute_source_hash(record: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hex digest for an authoritative source record."""
    normalized = {k: v for k, v in record.items() if k not in _VOLATILE_HASH_KEYS}
    canonical = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _source_layer_from_path(drive_path: str) -> str:
    norm = DrivePathBuilder.normalize(drive_path)
    return norm.split("/", 1)[0]


def _infer_source_type(source: dict[str, Any], source_id: str) -> str:
    explicit = source.get("source_type")
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()
    if source_id.startswith("KB-"):
        return "shared_knowledge"
    if source_id.startswith("EVD-"):
        return "evidence_record"
    if source_id.startswith("DEC-"):
        return "decision_record"
    if source_id.startswith("QA-"):
        return "quality_review"
    if source_id.startswith("INIT-"):
        return "initiative_record"
    if source_id.startswith("TASK-"):
        return "task_record"
    return "authoritative_record"


def _is_wiki_path(drive_path: str) -> bool:
    norm = DrivePathBuilder.normalize(drive_path)
    return norm == COMPILED_WIKI_LAYER or norm.startswith(f"{COMPILED_WIKI_LAYER}/")


def _require_publisher(actor_id: str, action: str) -> None:
    if actor_id not in AUTHORIZED_PUBLISHERS:
        raise PermissionDeniedError(
            f"Agent '{actor_id}' is not authorized to {action} compiled wiki pages. "
            f"Authorized publishers: {sorted(AUTHORIZED_PUBLISHERS)}. "
            "Use propose_wiki_update() to stage a CHG-* proposal in 11 - Staging and Review."
        )


@dataclass(frozen=True)
class CompiledFactInput:
    """Single cited knowledge assertion compiled into a wiki page."""

    fact_id: str
    statement: str
    source_refs: tuple[str, ...]
    confidence_level: str = "medium"
    kind: str = "source_fact"
    derivation_methodology: str | None = None
    original_statement: str | None = None

    def to_dict(self) -> dict[str, Any]:
        if self.kind not in VALID_ASSERTION_TYPES:
            raise ValueError(
                f"Invalid assertion kind {self.kind!r}. Must be one of {sorted(VALID_ASSERTION_TYPES)}"
            )
        if self.kind in DERIVED_ASSERTION_TYPES and not (
            self.derivation_methodology and self.derivation_methodology.strip()
        ):
            raise ValueError(
                f"Assertion '{self.fact_id}' with kind '{self.kind}' requires derivation_methodology."
            )
        payload: dict[str, Any] = {
            "fact_id": self.fact_id,
            "kind": self.kind,
            "statement": self.statement,
            "source_refs": list(self.source_refs),
            "confidence_level": self.confidence_level,
        }
        if self.original_statement:
            payload["original_statement"] = self.original_statement
        if self.derivation_methodology:
            payload["derivation_methodology"] = self.derivation_methodology
        return payload


@dataclass(frozen=True)
class DerivedSummaryInput:
    """Non-authoritative derived summary synthesized strictly from declared assertions."""

    summary: str
    derived_from_fact_ids: tuple[str, ...]
    limitations: str | None = None
    derivation_methodology: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "kind": "derived_summary",
            "is_derived": True,
            "summary": self.summary,
            "derived_from_fact_ids": list(self.derived_from_fact_ids),
        }
        if self.derivation_methodology is not None:
            payload["derivation_methodology"] = self.derivation_methodology
        if self.limitations is not None:
            payload["limitations"] = self.limitations
        return payload


@dataclass(frozen=True)
class RelationshipEdgeInput:
    """Typed relationship linking a compiled wiki page to another entity/record."""

    relation_type: str
    target_id: str
    target_type: str
    direction: str = "outbound"

    def to_dict(self) -> dict[str, Any]:
        return {
            "relation_type": self.relation_type,
            "target_id": self.target_id,
            "target_type": self.target_type,
            "direction": self.direction,
        }


@dataclass(frozen=True)
class ReviewFlag:
    """Structured staleness or conflict flag attached to a wiki page."""

    flag_type: str
    reason: str
    detected_at: str
    affected_source_ids: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "flag_type": self.flag_type,
            "reason": self.reason,
            "detected_at": self.detected_at,
            "affected_source_ids": list(self.affected_source_ids),
        }


@dataclass(frozen=True)
class WikiCompileResult:
    """Result of compiling or incrementally updating a wiki page."""

    wiki_id: str
    path: str
    record_version: int
    changed: bool
    write_result: WriteResult | None = None


@dataclass(frozen=True)
class StalenessReport:
    """Deterministic staleness evaluation for a single wiki page."""

    wiki_id: str
    is_stale: bool
    flags: tuple[ReviewFlag, ...]


@dataclass(frozen=True)
class ConflictReport:
    """Deterministic conflict evaluation for a single wiki page or topic group."""

    wiki_id: str
    has_conflict: bool
    flags: tuple[ReviewFlag, ...]


class WikiService:
    """Compiles and maintains non-destructive, provenance-verified wiki pages over MemoryService."""

    def __init__(self, memory: MemoryService) -> None:
        self._memory = memory

    # --- Source snapshot & provenance helpers ---

    def _build_source_snapshots(
        self,
        source_paths: list[str],
        *,
        extraction_date: str,
        source_sections: dict[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        if not source_paths:
            raise ValueError("A compiled wiki page must cite at least one authoritative source.")

        snapshots: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        sections = source_sections or {}
        for raw_path in source_paths:
            norm_path = DrivePathBuilder.normalize(raw_path)
            if _is_wiki_path(norm_path):
                raise ValueError(
                    f"Circular wiki provenance prohibited: cannot cite compiled wiki path {norm_path!r}"
                )
            source = self._memory.transport.read_json(norm_path)
            source_id = source.get("id")
            if not isinstance(source_id, str) or not source_id:
                raise ValueError(f"Source record at {norm_path!r} is missing a valid 'id'.")
            if "record_version" not in source or "updated_at" not in source:
                raise ValueError(
                    f"Source record '{source_id}' at {norm_path!r} is missing "
                    "'record_version' or 'updated_at'."
                )
            if source_id in seen_ids:
                continue
            seen_ids.add(source_id)
            snap: dict[str, Any] = {
                "source_id": source_id,
                "source_type": _infer_source_type(source, source_id),
                "source_layer": _source_layer_from_path(norm_path),
                "drive_path": norm_path,
                "source_record_version": int(source["record_version"]),
                "source_updated_at": str(source["updated_at"]),
                "extraction_date": extraction_date,
                "content_sha256": compute_source_hash(source),
            }
            section = sections.get(source_id) or sections.get(norm_path)
            if section:
                snap["source_section"] = section
            snapshots.append(snap)
        return sorted(snapshots, key=lambda s: s["source_id"])

    @staticmethod
    def _validate_provenance_links(
        sources: list[dict[str, Any]],
        facts: list[dict[str, Any]],
        derived_summary: dict[str, Any],
    ) -> None:
        source_ids = {s["source_id"] for s in sources}
        fact_ids: set[str] = set()

        for fact in facts:
            fid = fact["fact_id"]
            if fid in fact_ids:
                raise ValueError(f"Duplicate fact_id in wiki page: {fid!r}")
            fact_ids.add(fid)
            refs = fact.get("source_refs") or []
            if not refs:
                raise ValueError(f"Fact {fid!r} must cite at least one source_id.")
            missing = [r for r in refs if r not in source_ids]
            if missing:
                raise ValueError(
                    f"Fact {fid!r} references undeclared source_id(s): {missing}"
                )

        derived_refs = derived_summary.get("derived_from_fact_ids") or []
        if not derived_refs:
            raise ValueError("derived_summary must reference at least one fact_id.")
        missing_facts = [fid for fid in derived_refs if fid not in fact_ids]
        if missing_facts:
            raise ValueError(
                f"derived_summary references undeclared fact_id(s): {missing_facts}"
            )

    def _build_page_payload(
        self,
        *,
        wiki_id: str,
        title: str,
        category: str,
        page_type: str,
        slug: str,
        topic_key: str,
        applicable_scope: dict[str, Any],
        source_paths: list[str],
        facts: list[CompiledFactInput],
        derived_summary: DerivedSummaryInput,
        next_review_date: str,
        author_id: str,
        record_version: int,
        created_at: str,
        updated_at: str,
        extraction_date: str,
        valid_from: str,
        valid_until: str | None = None,
        reviewed_at: str | None = None,
        superseded_by: str | None = None,
        relationships: list[RelationshipEdgeInput] | None = None,
        backlinks: list[str] | None = None,
        source_sections: dict[str, str] | None = None,
        page_details: dict[str, Any] | None = None,
        status: str = "active",
        validation_status: str = "provisional",
        review_flags: list[dict[str, Any]] | None = None,
        owner_id: str = "agent-chief-of-staff",
    ) -> dict[str, Any]:
        if page_type not in VALID_PAGE_TYPES:
            raise ValueError(
                f"Unsupported wiki page_type {page_type!r}. Must be one of {sorted(VALID_PAGE_TYPES)}"
            )
        if not topic_key.startswith(f"{page_type}:"):
            raise ValueError(
                f"topic_key {topic_key!r} must start with page_type prefix '{page_type}:'"
            )
        sources = self._build_source_snapshots(
            source_paths,
            extraction_date=extraction_date,
            source_sections=source_sections,
        )
        fact_dicts = [f.to_dict() for f in facts]
        summary_dict = derived_summary.to_dict()
        self._validate_provenance_links(sources, fact_dicts, summary_dict)

        source_ids = [s["source_id"] for s in sources]
        evidence_refs = [sid for sid in source_ids if sid.startswith(("EVD-", "KB-", "DEC-", "QA-"))]
        rel_dicts = [r.to_dict() for r in (relationships or [])]
        backlink_ids = sorted(set(backlinks or []))

        payload: dict[str, Any] = {
            "id": wiki_id,
            "schema_version": "1.0.0",
            "title": title,
            "status": status,
            "created_at": created_at,
            "updated_at": updated_at,
            "created_by": author_id,
            "owner": owner_id,
            "approval_status": "not_required",
            "validation_status": validation_status,
            "related_records": source_ids,
            "evidence_refs": evidence_refs,
            "record_version": record_version,
            "category": category,
            "page_type": page_type,
            "slug": slug,
            "topic_key": topic_key,
            "applicable_scope": applicable_scope,
            "last_verified_at": updated_at,
            "next_review_date": next_review_date,
            "temporal": {
                "valid_from": valid_from,
                "valid_until": valid_until,
                "reviewed_at": reviewed_at,
                "superseded_by": superseded_by,
            },
            "sources": sources,
            "facts": fact_dicts,
            "derived_summary": summary_dict,
            "relationships": rel_dicts,
            "backlinks": backlink_ids,
            "review_flags": review_flags if review_flags is not None else [],
        }
        if page_details is not None:
            payload["page_details"] = page_details
        return payload

    # --- 5-stage pipeline: create, update, stage proposal, supersede ---

    def compile_page(
        self,
        *,
        wiki_id: str,
        title: str,
        page_type: str,
        slug: str,
        topic_key: str,
        applicable_scope: dict[str, Any],
        source_paths: list[str],
        facts: list[CompiledFactInput],
        derived_summary: DerivedSummaryInput,
        next_review_date: str,
        category: str | None = None,
        relationships: list[RelationshipEdgeInput] | None = None,
        backlinks: list[str] | None = None,
        source_sections: dict[str, str] | None = None,
        page_details: dict[str, Any] | None = None,
        valid_from: str | None = None,
        valid_until: str | None = None,
        validation_status: str = "validated",
        author_id: str = "agent-chief-of-staff",
        owner_id: str = "agent-chief-of-staff",
        now: datetime | None = None,
    ) -> WikiCompileResult:
        """Compile and publish a wiki page (authorized publishers only; sources stay read-only)."""
        _require_publisher(author_id, "publish")
        ts = _utc_now_iso(now)
        today = _utc_today_iso(now)
        resolved_category = category or str(applicable_scope["domains"][0])
        payload = self._build_page_payload(
            wiki_id=wiki_id,
            title=title,
            category=resolved_category,
            page_type=page_type,
            slug=slug,
            topic_key=topic_key,
            applicable_scope=applicable_scope,
            source_paths=source_paths,
            facts=facts,
            derived_summary=derived_summary,
            next_review_date=next_review_date,
            author_id=author_id,
            owner_id=owner_id,
            record_version=1,
            created_at=ts,
            updated_at=ts,
            extraction_date=today,
            valid_from=valid_from or today,
            valid_until=valid_until,
            reviewed_at=ts,
            relationships=relationships,
            backlinks=backlinks,
            source_sections=source_sections,
            page_details=page_details,
            validation_status=validation_status,
        )
        result = self._memory.create_record(COMPILED_WIKI_LAYER, "wiki-page", payload)
        return WikiCompileResult(
            wiki_id=wiki_id,
            path=result.path,
            record_version=result.record_version,
            changed=True,
            write_result=result,
        )

    def propose_wiki_update(
        self,
        *,
        proposal_id: str,
        target_wiki_id: str,
        proposing_agent: str,
        reason: str,
        existing_information: str,
        proposed_replacement: str,
        current_version: int = 1,
        now: datetime | None = None,
    ) -> WriteResult:
        """Stage a specialist-proposed wiki update as a CHG-* packet in 11 - Staging and Review."""
        ts = _utc_now_iso(now)
        proposal = {
            "id": proposal_id,
            "schema_version": "1.0.0",
            "title": f"Wiki Update Proposal for {target_wiki_id}",
            "status": "proposed",
            "created_at": ts,
            "updated_at": ts,
            "created_by": proposing_agent,
            "owner": "agent-chief-of-staff",
            "approval_status": "pending",
            "related_records": [target_wiki_id],
            "evidence_refs": [],
            "record_version": 1,
            "affected_layer": COMPILED_WIKI_LAYER,
            "target_file_id": target_wiki_id,
            "current_version": current_version,
            "existing_information": existing_information,
            "proposed_replacement": proposed_replacement,
            "reason": reason,
            "required_authority": "agent-chief-of-staff",
        }
        return self._memory.submit_change_proposal(proposal)

    def update_page(
        self,
        wiki_id: str,
        *,
        source_paths: list[str],
        facts: list[CompiledFactInput],
        derived_summary: DerivedSummaryInput,
        next_review_date: str | None = None,
        title: str | None = None,
        category: str | None = None,
        applicable_scope: dict[str, Any] | None = None,
        relationships: list[RelationshipEdgeInput] | None = None,
        backlinks: list[str] | None = None,
        author_id: str = "agent-chief-of-staff",
        now: datetime | None = None,
    ) -> WikiCompileResult:
        """Incrementally re-compile a wiki page (authorized publishers only; idempotent)."""
        _require_publisher(author_id, "update")
        path = DrivePathBuilder.wiki_page_path(wiki_id)
        current = self._memory.transport.read_json(path)
        current_version = int(current["record_version"])
        ts = _utc_now_iso(now)
        today = _utc_today_iso(now)
        cur_temporal = current.get("temporal") or {}

        candidate = self._build_page_payload(
            wiki_id=wiki_id,
            title=title if title is not None else str(current["title"]),
            category=category if category is not None else str(current["category"]),
            page_type=str(current["page_type"]),
            slug=str(current["slug"]),
            topic_key=str(current["topic_key"]),
            applicable_scope=(
                applicable_scope if applicable_scope is not None else current["applicable_scope"]
            ),
            source_paths=source_paths,
            facts=facts,
            derived_summary=derived_summary,
            next_review_date=(
                next_review_date if next_review_date is not None else str(current["next_review_date"])
            ),
            author_id=author_id,
            owner_id=str(current["owner"]),
            record_version=current_version + 1,
            created_at=str(current["created_at"]),
            updated_at=ts,
            extraction_date=today,
            valid_from=str(cur_temporal.get("valid_from") or today),
            valid_until=cur_temporal.get("valid_until"),
            reviewed_at=ts,
            superseded_by=cur_temporal.get("superseded_by"),
            relationships=(
                relationships
                if relationships is not None
                else [
                    RelationshipEdgeInput(**edge)
                    for edge in current.get("relationships", [])
                ]
            ),
            backlinks=backlinks if backlinks is not None else current.get("backlinks", []),
            status="active",
            validation_status=str(current.get("validation_status", "validated")),
            review_flags=[],
        )

        # Idempotency check ignores volatile extraction_date when hashes/versions/content match.
        def _strip_extraction_date(srcs: list[dict[str, Any]]) -> list[dict[str, Any]]:
            return [{k: v for k, v in s.items() if k != "extraction_date"} for s in srcs]

        unchanged = (
            current.get("status") == "active"
            and current.get("review_flags") == []
            and current.get("title") == candidate["title"]
            and current.get("category") == candidate["category"]
            and current.get("applicable_scope") == candidate["applicable_scope"]
            and current.get("next_review_date") == candidate["next_review_date"]
            and _strip_extraction_date(current.get("sources", []))
            == _strip_extraction_date(candidate["sources"])
            and current.get("facts") == candidate["facts"]
            and current.get("derived_summary") == candidate["derived_summary"]
            and current.get("relationships", []) == candidate["relationships"]
            and current.get("backlinks", []) == candidate["backlinks"]
        )
        if unchanged:
            return WikiCompileResult(
                wiki_id=wiki_id,
                path=path,
                record_version=current_version,
                changed=False,
                write_result=None,
            )

        result = self._memory.update_record(
            COMPILED_WIKI_LAYER,
            "wiki-page",
            wiki_id,
            candidate,
            expected_version=current_version,
        )
        return WikiCompileResult(
            wiki_id=wiki_id,
            path=result.path,
            record_version=result.record_version,
            changed=True,
            write_result=result,
        )

    def supersede_page(
        self,
        old_wiki_id: str,
        new_wiki_id: str,
        *,
        actor_id: str = "agent-chief-of-staff",
        now: datetime | None = None,
    ) -> WriteResult:
        """Non-destructively mark a wiki page superseded with valid_until and superseded_by."""
        _require_publisher(actor_id, "supersede")
        if old_wiki_id == new_wiki_id:
            raise ValueError(f"Wiki page '{old_wiki_id}' cannot supersede itself.")
        current = self.get_page(old_wiki_id)
        current_version = int(current["record_version"])
        ts = _utc_now_iso(now)
        today = _utc_today_iso(now)

        updated = dict(current)
        updated["status"] = "superseded"
        updated["validation_status"] = "superseded"
        updated["updated_at"] = ts
        updated["record_version"] = current_version + 1
        temporal = dict(current.get("temporal") or {"valid_from": today})
        temporal["valid_until"] = today
        temporal["reviewed_at"] = ts
        temporal["superseded_by"] = new_wiki_id
        updated["temporal"] = temporal

        return self._memory.update_record(
            COMPILED_WIKI_LAYER,
            "wiki-page",
            old_wiki_id,
            updated,
            expected_version=current_version,
        )

    def revalidate_page(
        self,
        wiki_id: str,
        *,
        next_review_date: str,
        actor_id: str = "agent-chief-of-staff",
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Revalidate a wiki page if sources are unchanged and conflict-free; else flag."""
        _require_publisher(actor_id, "revalidate")
        stale = self.check_staleness(wiki_id, now=now)
        conflict = self.detect_conflicts(wiki_id, now=now)
        if stale.is_stale or conflict.has_conflict:
            if stale.is_stale:
                self._apply_review_flags(wiki_id, new_status="stale", new_flags=stale.flags, now=now)
            if conflict.has_conflict:
                self._apply_review_flags(
                    wiki_id, new_status="conflicted", new_flags=conflict.flags, now=now
                )
            return {
                "wiki_id": wiki_id,
                "revalidated": False,
                "stale_flags": [f.to_dict() for f in stale.flags],
                "conflict_flags": [f.to_dict() for f in conflict.flags],
            }

        current = self.get_page(wiki_id)
        current_version = int(current["record_version"])
        ts = _utc_now_iso(now)
        updated = dict(current)
        updated["status"] = "active"
        updated["last_verified_at"] = ts
        updated["next_review_date"] = next_review_date
        updated["updated_at"] = ts
        updated["record_version"] = current_version + 1
        updated["review_flags"] = []
        temporal = dict(current["temporal"])
        temporal["reviewed_at"] = ts
        updated["temporal"] = temporal
        self._memory.update_record(
            COMPILED_WIKI_LAYER,
            "wiki-page",
            wiki_id,
            updated,
            expected_version=current_version,
        )
        return {"wiki_id": wiki_id, "revalidated": True, "reviewed_at": ts}

    # --- Retrieval & relationship queries ---

    def get_page(self, wiki_id: str) -> dict[str, Any]:
        return self._memory.transport.read_json(DrivePathBuilder.wiki_page_path(wiki_id))

    def list_pages(self) -> list[dict[str, Any]]:
        prefix = f"{COMPILED_WIKI_LAYER}/"
        pages: list[dict[str, Any]] = []
        for path in self._memory.transport.list_paths(prefix):
            if path.endswith(".json"):
                pages.append(self._memory.transport.read_json(path))
        return pages

    def get_backlinks(self, record_id: str) -> list[str]:
        """Return wiki page IDs referencing record_id via sources, relationships, or backlinks."""
        referrers: list[str] = []
        for page in self.list_pages():
            if page["id"] == record_id or page.get("status") in {"superseded", "archived"}:
                continue
            source_ids = {s["source_id"] for s in page.get("sources", [])}
            rel_targets = {r["target_id"] for r in page.get("relationships", [])}
            explicit_backlinks = set(page.get("backlinks", []))
            if record_id in source_ids or record_id in rel_targets or record_id in explicit_backlinks:
                referrers.append(page["id"])
        return sorted(referrers)

    def link_pages(
        self,
        source_wiki_id: str,
        relation_type: str,
        target_id: str,
        target_type: str,
        *,
        actor_id: str = "agent-chief-of-staff",
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Add a typed outbound edge on source_wiki_id and mirror inbound backlink if target is WIKI-*."""
        _require_publisher(actor_id, "link")
        if source_wiki_id == target_id:
            raise ValueError(f"Wiki page '{source_wiki_id}' cannot link to itself.")

        ts = _utc_now_iso(now)
        src_page = self.get_page(source_wiki_id)
        src_ver = int(src_page["record_version"])
        new_edge = RelationshipEdgeInput(
            relation_type=relation_type,
            target_id=target_id,
            target_type=target_type,
            direction="outbound",
        ).to_dict()
        rels = list(src_page.get("relationships", []))
        if new_edge not in rels:
            rels.append(new_edge)
            updated_src = dict(src_page)
            updated_src["relationships"] = rels
            updated_src["updated_at"] = ts
            updated_src["record_version"] = src_ver + 1
            self._memory.update_record(
                COMPILED_WIKI_LAYER,
                "wiki-page",
                source_wiki_id,
                updated_src,
                expected_version=src_ver,
            )

        backlink_updated = False
        if target_id.startswith("WIKI-"):
            target_path = DrivePathBuilder.wiki_page_path(target_id)
            if self._memory.transport.exists(target_path):
                tgt_page = self._memory.transport.read_json(target_path)
                backlinks = sorted(set(tgt_page.get("backlinks", [])) | {source_wiki_id})
                if backlinks != tgt_page.get("backlinks", []):
                    tgt_ver = int(tgt_page["record_version"])
                    updated_tgt = dict(tgt_page)
                    updated_tgt["backlinks"] = backlinks
                    updated_tgt["updated_at"] = ts
                    updated_tgt["record_version"] = tgt_ver + 1
                    self._memory.update_record(
                        COMPILED_WIKI_LAYER,
                        "wiki-page",
                        target_id,
                        updated_tgt,
                        expected_version=tgt_ver,
                    )
                    backlink_updated = True

        return {
            "source_wiki_id": source_wiki_id,
            "target_id": target_id,
            "relation_type": relation_type,
            "backlink_updated": backlink_updated,
        }

    def query_knowledge(
        self,
        *,
        wiki_id: str | None = None,
        topic_key: str | None = None,
        entity_id: str | None = None,
        related_to: str | None = None,
        max_hops: int = 1,
        keyword: str | None = None,
        semantic_scorer: Callable[[dict[str, Any], str], float] | None = None,
        as_of_date: str | None = None,
        include_historical: bool = False,
        page_types: set[str] | None = None,
        source_layers: set[str] | None = None,
        min_validation_status: str | None = None,
        exclude_stale: bool = False,
        exclude_conflicted: bool = False,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Graph-aware, temporal, keyword, semantic-hook, and authority-filtered retrieval (MEM-02C)."""
        all_pages = self.list_pages()
        by_id: dict[str, dict[str, Any]] = {p["id"]: p for p in all_pages}

        # Graph BFS neighborhood when related_to is provided
        allowed_graph_ids: set[str] | None = None
        if related_to is not None:
            adj: dict[str, set[str]] = {}
            for page in all_pages:
                pid = page["id"]
                neighbors: set[str] = set()
                for rel in page.get("relationships", []):
                    neighbors.add(rel["target_id"])
                for bl in page.get("backlinks", []):
                    neighbors.add(bl)
                for src in page.get("sources", []):
                    neighbors.add(src["source_id"])
                for nb in neighbors:
                    adj.setdefault(pid, set()).add(nb)
                    adj.setdefault(nb, set()).add(pid)
            visited: set[str] = {related_to}
            queue: deque[tuple[str, int]] = deque([(related_to, 0)])
            while queue:
                node, depth = queue.popleft()
                if depth >= max_hops:
                    continue
                for nb in adj.get(node, ()):
                    if nb not in visited:
                        visited.add(nb)
                        queue.append((nb, depth + 1))
            allowed_graph_ids = visited

        min_rank = _AUTHORITY_RANK.get(min_validation_status or "", 0)
        query_tokens = set(_TOKEN_RE.findall(keyword.lower())) if keyword else set()
        results: list[tuple[float, dict[str, Any]]] = []

        for page in all_pages:
            pid = page["id"]
            if wiki_id is not None and pid != wiki_id:
                continue
            if topic_key is not None and page.get("topic_key") != topic_key:
                continue
            if entity_id is not None:
                refs = (
                    {s["source_id"] for s in page.get("sources", [])}
                    | {r["target_id"] for r in page.get("relationships", [])}
                    | set(page.get("backlinks", []))
                    | {pid}
                )
                if entity_id not in refs:
                    continue
            if allowed_graph_ids is not None and pid not in allowed_graph_ids:
                continue
            if page_types is not None and page.get("page_type") not in page_types:
                continue
            if source_layers is not None:
                page_layers = {s.get("source_layer") for s in page.get("sources", [])}
                if not (page_layers & source_layers):
                    continue
            status = page.get("status")
            if not include_historical and status in {"superseded", "archived"}:
                continue
            if exclude_stale and status == "stale":
                continue
            if exclude_conflicted and status == "conflicted":
                continue

            val_rank = _AUTHORITY_RANK.get(str(page.get("validation_status", "")), 0)
            if min_validation_status is not None and val_rank < min_rank:
                continue

            if as_of_date is not None:
                temporal = page.get("temporal") or {}
                v_from = temporal.get("valid_from")
                v_until = temporal.get("valid_until")
                if v_from and v_from > as_of_date:
                    continue
                if v_until and v_until < as_of_date:
                    continue

            score = float(val_rank) * 0.25
            if query_tokens:
                blob_parts = [
                    str(page.get("title", "")),
                    str(page.get("topic_key", "")),
                    str(page.get("derived_summary", {}).get("summary", "")),
                ]
                for fact in page.get("facts", []):
                    blob_parts.append(str(fact.get("statement", "")))
                    blob_parts.append(str(fact.get("original_statement", "")))
                page_tokens = set(_TOKEN_RE.findall(" ".join(blob_parts).lower()))
                overlap = len(query_tokens & page_tokens)
                if overlap == 0 and semantic_scorer is None:
                    continue
                score += overlap / len(query_tokens)

            if semantic_scorer is not None and keyword:
                sem_score = float(semantic_scorer(page, keyword))
                if query_tokens and sem_score <= 0 and score <= float(val_rank) * 0.25:
                    continue
                score += sem_score

            results.append(
                (
                    score,
                    {
                        "id": pid,
                        "title": page["title"],
                        "page_type": page.get("page_type"),
                        "category": page.get("category"),
                        "topic_key": page.get("topic_key"),
                        "status": status,
                        "validation_status": page.get("validation_status"),
                        "score": round(score, 4),
                        "is_derived_layer": True,
                        "temporal": page.get("temporal"),
                        "sources": page.get("sources", []),
                        "relationships": page.get("relationships", []),
                        "backlinks": page.get("backlinks", []),
                        "review_flags": page.get("review_flags", []),
                        "authority_notice": (
                            "Derived compiled knowledge; authoritative Drive sources take precedence."
                        ),
                    },
                )
            )

        _ = by_id  # explicit clarity; ranked output stays bounded
        results.sort(key=lambda item: (-item[0], item[1]["id"]))
        return [item[1] for item in results[: max(0, limit)]]

    # --- Staleness & conflict workflows ---

    def check_staleness(
        self,
        wiki_id: str,
        *,
        now: datetime | None = None,
    ) -> StalenessReport:
        """Detect missing, drifted, inactive, or overdue sources for a compiled wiki page."""
        page = self.get_page(wiki_id)
        ts = _utc_now_iso(now)
        today = _utc_now(now).date()
        flags: list[ReviewFlag] = []

        for src in page.get("sources", []):
            src_id = src["source_id"]
            src_path = src["drive_path"]
            if not self._memory.transport.exists(src_path):
                flags.append(
                    ReviewFlag(
                        flag_type="source_missing",
                        reason=f"Source '{src_id}' not found at '{src_path}'.",
                        detected_at=ts,
                        affected_source_ids=(src_id,),
                    )
                )
                continue

            live = self._memory.transport.read_json(src_path)
            live_version = live.get("record_version")
            if live_version != src["source_record_version"]:
                flags.append(
                    ReviewFlag(
                        flag_type="source_version_drift",
                        reason=(
                            f"Source '{src_id}' version changed from v{src['source_record_version']} "
                            f"to v{live_version}."
                        ),
                        detected_at=ts,
                        affected_source_ids=(src_id,),
                    )
                )
            elif compute_source_hash(live) != src["content_sha256"]:
                flags.append(
                    ReviewFlag(
                        flag_type="source_hash_drift",
                        reason=f"Source '{src_id}' content hash changed without version increment.",
                        detected_at=ts,
                        affected_source_ids=(src_id,),
                    )
                )

            if live.get("status") in INACTIVE_SOURCE_STATUSES:
                flags.append(
                    ReviewFlag(
                        flag_type="source_inactive",
                        reason=f"Source '{src_id}' is now '{live.get('status')}'.",
                        detected_at=ts,
                        affected_source_ids=(src_id,),
                    )
                )

        review_date_raw = page.get("next_review_date")
        if isinstance(review_date_raw, str):
            try:
                review_date = date.fromisoformat(review_date_raw)
            except ValueError as exc:
                raise SchemaValidationError(
                    f"Invalid next_review_date on {wiki_id}: {review_date_raw!r}",
                    schema_name="wiki-page",
                    field_path="$.next_review_date",
                    expected="YYYY-MM-DD",
                    actual=review_date_raw,
                ) from exc
            if review_date < today:
                flags.append(
                    ReviewFlag(
                        flag_type="review_overdue",
                        reason=f"Page next_review_date '{review_date_raw}' is overdue.",
                        detected_at=ts,
                        affected_source_ids=(),
                    )
                )

        return StalenessReport(wiki_id=wiki_id, is_stale=bool(flags), flags=tuple(flags))

    def flag_if_stale(self, wiki_id: str, *, now: datetime | None = None) -> StalenessReport:
        """Persist 'stale' status and review flags on the wiki page if drift is detected."""
        report = self.check_staleness(wiki_id, now=now)
        if not report.is_stale:
            return report
        self._apply_review_flags(wiki_id, new_status="stale", new_flags=report.flags, now=now)
        return report

    def detect_conflicts(
        self,
        wiki_id: str,
        *,
        now: datetime | None = None,
    ) -> ConflictReport:
        """Detect disputed sources or divergent active wiki pages sharing the same topic_key."""
        page = self.get_page(wiki_id)
        ts = _utc_now_iso(now)
        flags: list[ReviewFlag] = []

        for src in page.get("sources", []):
            src_path = src["drive_path"]
            src_id = src["source_id"]
            if not self._memory.transport.exists(src_path):
                continue
            live = self._memory.transport.read_json(src_path)
            if live.get("status") == "disputed" or live.get("validation_status") == "disputed":
                flags.append(
                    ReviewFlag(
                        flag_type="source_disputed",
                        reason=f"Authoritative source '{src_id}' is marked disputed.",
                        detected_at=ts,
                        affected_source_ids=(src_id,),
                    )
                )

        topic_key = page.get("topic_key")
        page_fact_set = {f["statement"].strip().lower() for f in page.get("facts", [])}
        for other in self.list_pages():
            if other["id"] == wiki_id or other.get("status") in {"superseded", "archived"}:
                continue
            if other.get("topic_key") != topic_key:
                continue
            other_fact_set = {f["statement"].strip().lower() for f in other.get("facts", [])}
            if other_fact_set != page_fact_set:
                affected = tuple(sorted({s["source_id"] for s in other.get("sources", [])}))
                flags.append(
                    ReviewFlag(
                        flag_type="topic_conflict",
                        reason=(
                            f"Active page '{other['id']}' shares topic_key '{topic_key}' "
                            "with divergent compiled facts."
                        ),
                        detected_at=ts,
                        affected_source_ids=affected,
                    )
                )

        return ConflictReport(wiki_id=wiki_id, has_conflict=bool(flags), flags=tuple(flags))

    def flag_conflicts(self, wiki_id: str, *, now: datetime | None = None) -> ConflictReport:
        """Persist 'conflicted' status and review flags if conflicts are detected."""
        report = self.detect_conflicts(wiki_id, now=now)
        if not report.has_conflict:
            return report
        self._apply_review_flags(wiki_id, new_status="conflicted", new_flags=report.flags, now=now)
        return report

    def compare_conflicting_evidence(self, wiki_id: str) -> dict[str, Any]:
        """Return a structured comparison of conflicting sources and divergent topic pages."""
        page = self.get_page(wiki_id)
        topic_key = page["topic_key"]
        disputed_sources: list[dict[str, Any]] = []
        for src in page.get("sources", []):
            if not self._memory.transport.exists(src["drive_path"]):
                continue
            live = self._memory.transport.read_json(src["drive_path"])
            if live.get("status") == "disputed" or live.get("validation_status") == "disputed":
                disputed_sources.append(
                    {
                        "source_id": src["source_id"],
                        "drive_path": src["drive_path"],
                        "record_version": live.get("record_version"),
                        "validation_status": live.get("validation_status"),
                    }
                )

        divergent_pages = [
            {
                "wiki_id": other["id"],
                "facts": [f["statement"] for f in other.get("facts", [])],
                "sources": [s["source_id"] for s in other.get("sources", [])],
            }
            for other in self.list_pages()
            if other["id"] != wiki_id
            and other.get("status") not in {"superseded", "archived"}
            and other.get("topic_key") == topic_key
        ]
        return {
            "wiki_id": wiki_id,
            "topic_key": topic_key,
            "disputed_sources": disputed_sources,
            "divergent_pages": divergent_pages,
        }

    def escalate_conflict(
        self,
        wiki_id: str,
        *,
        proposal_id: str,
        actor_id: str = "agent-chief-of-staff",
        required_authority: str = "owner",
        now: datetime | None = None,
    ) -> WriteResult:
        """Flag conflicts and stage a CHG-* resolution packet in 11 - Staging and Review."""
        if self.get_page(wiki_id).get("status") != "conflicted":
            self.flag_conflicts(wiki_id, now=now)
        comparison = self.compare_conflicting_evidence(wiki_id)
        page = self.get_page(wiki_id)
        ts = _utc_now_iso(now)
        proposal = {
            "id": proposal_id,
            "schema_version": "1.0.0",
            "title": f"Conflict Escalation for {wiki_id} ({page['topic_key']})",
            "status": "proposed",
            "created_at": ts,
            "updated_at": ts,
            "created_by": actor_id,
            "owner": "owner" if required_authority == "owner" else "agent-chief-of-staff",
            "approval_status": "pending",
            "related_records": [wiki_id],
            "evidence_refs": [
                d["source_id"]
                for d in comparison["disputed_sources"]
                if d["source_id"].startswith(("EVD-", "KB-", "DEC-", "QA-"))
            ],
            "record_version": 1,
            "affected_layer": COMPILED_WIKI_LAYER,
            "target_file_id": wiki_id,
            "current_version": int(page["record_version"]),
            "existing_information": json.dumps(comparison, sort_keys=True),
            "proposed_replacement": "Resolve conflicting evidence and re-compile or supersede page.",
            "reason": f"Conflicting knowledge detected on topic '{page['topic_key']}'.",
            "required_authority": required_authority,
        }
        return self._memory.submit_change_proposal(proposal)

    def _apply_review_flags(
        self,
        wiki_id: str,
        *,
        new_status: str,
        new_flags: tuple[ReviewFlag, ...],
        now: datetime | None = None,
    ) -> None:
        current = self.get_page(wiki_id)
        current_version = int(current["record_version"])
        existing = list(current.get("review_flags") or [])
        seen = {
            (f["flag_type"], f["reason"], tuple(f.get("affected_source_ids", ())))
            for f in existing
        }
        for flag in new_flags:
            key = (flag.flag_type, flag.reason, flag.affected_source_ids)
            if key not in seen:
                existing.append(flag.to_dict())
                seen.add(key)

        updated = dict(current)
        updated["status"] = new_status
        updated["review_flags"] = existing
        updated["updated_at"] = _utc_now_iso(now)
        updated["record_version"] = current_version + 1
        self._memory.update_record(
            COMPILED_WIKI_LAYER,
            "wiki-page",
            wiki_id,
            updated,
            expected_version=current_version,
        )

    # --- Markdown rendering ---

    @staticmethod
    def render_markdown(page: dict[str, Any]) -> str:
        """Render a wiki page JSON record into a clean, assertion-separated Markdown view."""
        scope = page["applicable_scope"]
        temporal = page.get("temporal", {})
        lines = [
            f"# {page['title']} (`{page['id']}`)",
            "",
            (
                f"- **Type:** `{page['page_type']}` | **Category:** `{page['category']}` | "
                f"**Slug:** `{page['slug']}` | **Topic Key:** `{page['topic_key']}`"
            ),
            f"- **Status:** `{page['status']}` | **Version:** `v{page['record_version']}`",
            (
                f"- **Valid:** `{temporal.get('valid_from')}` → `{temporal.get('valid_until') or 'open'}` | "
                f"**Last Verified:** `{page['last_verified_at']}` | **Next Review:** `{page['next_review_date']}`"
            ),
            f"- **Scope:** domains=`{scope['domains']}`, agents=`{scope['agents']}`",
            "",
        ]

        flags = page.get("review_flags") or []
        if flags:
            lines.append("## Review Flags")
            for flag in flags:
                refs = ", ".join(f"`{r}`" for r in flag.get("affected_source_ids", [])) or "none"
                lines.append(f"- **`{flag['flag_type']}`**: {flag['reason']} *(affected: {refs})*")
            lines.append("")

        lines.append("## Source Facts (Authoritative — Cited)")
        for fact in page["facts"]:
            refs = ", ".join(f"`{r}`" for r in fact["source_refs"])
            meth = (
                f" *(method: {fact['derivation_methodology']})*"
                if fact.get("derivation_methodology")
                else ""
            )
            lines.append(
                f"- `[{fact['fact_id']}]` `{fact['kind']}` ({fact['confidence_level']}) "
                f"{fact['statement']}{meth} — **Sources:** {refs}"
            )
        lines.append("")

        summary = page["derived_summary"]
        derived_refs = ", ".join(f"`{fid}`" for fid in summary["derived_from_fact_ids"])
        lines.extend(
            [
                "## Derived Summary (Non-Authoritative)",
                (
                    "> **Notice:** Derived summary compiled from cited source facts. "
                    "Always verify against authoritative Drive sources before acting."
                ),
                "",
                summary["summary"],
                "",
                f"*Derived from:* {derived_refs}",
            ]
        )
        if summary.get("limitations"):
            lines.append(f"*Limitations:* {summary['limitations']}")
        lines.append("")

        lines.extend(
            [
                "## Authoritative Source Provenance",
                "| Source ID | Type | Layer | Drive Path | Version | Extracted | SHA-256 |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for src in page["sources"]:
            lines.append(
                f"| `{src['source_id']}` | `{src['source_type']}` | `{src['source_layer']}` | "
                f"`{src['drive_path']}` | `v{src['source_record_version']}` | "
                f"`{src['extraction_date']}` | `{src['content_sha256'][:12]}` |"
            )
        lines.append("")
        return "\n".join(lines)
