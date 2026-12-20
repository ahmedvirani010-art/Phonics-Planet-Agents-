"""Compiled Knowledge Wiki service over governed Google Drive memory (MEM-02)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from core.exceptions import SchemaValidationError
from services.memory_service import (
    COMPILED_WIKI_LAYER,
    DrivePathBuilder,
    MemoryService,
    WriteResult,
)

VALID_PAGE_TYPES: frozenset[str] = frozenset(
    {"entity", "concept", "initiative", "decision", "process", "lesson"}
)
INACTIVE_SOURCE_STATUSES: frozenset[str] = frozenset(
    {"superseded", "archived", "expired", "rejected"}
)
_VOLATILE_HASH_KEYS: frozenset[str] = frozenset({"drive_file_id"})


def _utc_now_iso(now: datetime | None = None) -> str:
    ts = (now or datetime.now(UTC)).astimezone(UTC)
    return ts.isoformat().replace("+00:00", "Z")


def compute_source_hash(record: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hex digest for an authoritative source record."""
    normalized = {k: v for k, v in record.items() if k not in _VOLATILE_HASH_KEYS}
    canonical = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _source_layer_from_path(drive_path: str) -> str:
    norm = DrivePathBuilder.normalize(drive_path)
    return norm.split("/", 1)[0]


def _is_wiki_path(drive_path: str) -> bool:
    norm = DrivePathBuilder.normalize(drive_path)
    return norm == COMPILED_WIKI_LAYER or norm.startswith(f"{COMPILED_WIKI_LAYER}/")


@dataclass(frozen=True)
class CompiledFactInput:
    """Single cited source fact compiled into a wiki page."""

    fact_id: str
    statement: str
    source_refs: tuple[str, ...]
    confidence_level: str = "medium"

    def to_dict(self) -> dict[str, Any]:
        return {
            "fact_id": self.fact_id,
            "kind": "source_fact",
            "statement": self.statement,
            "source_refs": list(self.source_refs),
            "confidence_level": self.confidence_level,
        }


@dataclass(frozen=True)
class DerivedSummaryInput:
    """Non-authoritative derived summary synthesized strictly from declared source facts."""

    summary: str
    derived_from_fact_ids: tuple[str, ...]
    limitations: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "kind": "derived_summary",
            "is_derived": True,
            "summary": self.summary,
            "derived_from_fact_ids": list(self.derived_from_fact_ids),
        }
        if self.limitations is not None:
            payload["limitations"] = self.limitations
        return payload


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

    def _build_source_snapshots(self, source_paths: list[str]) -> list[dict[str, Any]]:
        if not source_paths:
            raise ValueError("A compiled wiki page must cite at least one authoritative source.")

        snapshots: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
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
                    f"Source record '{source_id}' at {norm_path!r} is missing 'record_version' or 'updated_at'."
                )
            if source_id in seen_ids:
                continue
            seen_ids.add(source_id)
            snapshots.append(
                {
                    "source_id": source_id,
                    "source_layer": _source_layer_from_path(norm_path),
                    "drive_path": norm_path,
                    "source_record_version": int(source["record_version"]),
                    "source_updated_at": str(source["updated_at"]),
                    "content_sha256": compute_source_hash(source),
                }
            )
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
        status: str = "active",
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
        sources = self._build_source_snapshots(source_paths)
        fact_dicts = [f.to_dict() for f in facts]
        summary_dict = derived_summary.to_dict()
        self._validate_provenance_links(sources, fact_dicts, summary_dict)

        source_ids = [s["source_id"] for s in sources]
        evidence_refs = [sid for sid in source_ids if sid.startswith(("EVD-", "KB-", "DEC-", "QA-"))]

        return {
            "id": wiki_id,
            "schema_version": "1.0.0",
            "title": title,
            "status": status,
            "created_at": created_at,
            "updated_at": updated_at,
            "created_by": author_id,
            "owner": owner_id,
            "approval_status": "not_required",
            "validation_status": "provisional",
            "related_records": source_ids,
            "evidence_refs": evidence_refs,
            "record_version": record_version,
            "page_type": page_type,
            "slug": slug,
            "topic_key": topic_key,
            "applicable_scope": applicable_scope,
            "last_verified_at": updated_at,
            "next_review_date": next_review_date,
            "sources": sources,
            "facts": fact_dicts,
            "derived_summary": summary_dict,
            "review_flags": review_flags if review_flags is not None else [],
        }

    # --- Create & incremental update ---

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
        author_id: str = "agent-chief-of-staff",
        owner_id: str = "agent-chief-of-staff",
        now: datetime | None = None,
    ) -> WikiCompileResult:
        """Compile a new wiki page from authoritative Drive sources without modifying sources."""
        ts = _utc_now_iso(now)
        payload = self._build_page_payload(
            wiki_id=wiki_id,
            title=title,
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
        )
        result = self._memory.create_record(COMPILED_WIKI_LAYER, "wiki-page", payload)
        return WikiCompileResult(
            wiki_id=wiki_id,
            path=result.path,
            record_version=result.record_version,
            changed=True,
            write_result=result,
        )

    def update_page(
        self,
        wiki_id: str,
        *,
        source_paths: list[str],
        facts: list[CompiledFactInput],
        derived_summary: DerivedSummaryInput,
        next_review_date: str | None = None,
        title: str | None = None,
        applicable_scope: dict[str, Any] | None = None,
        author_id: str = "agent-chief-of-staff",
        now: datetime | None = None,
    ) -> WikiCompileResult:
        """Incrementally re-compile a wiki page; no-op when content and sources are unchanged."""
        path = DrivePathBuilder.wiki_page_path(wiki_id)
        current = self._memory.transport.read_json(path)
        current_version = int(current["record_version"])
        ts = _utc_now_iso(now)

        candidate = self._build_page_payload(
            wiki_id=wiki_id,
            title=title if title is not None else str(current["title"]),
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
            status="active",
            review_flags=[],
        )

        # Idempotency check: skip write if material wiki content & source hashes match.
        unchanged = (
            current.get("status") == "active"
            and current.get("review_flags") == []
            and current.get("title") == candidate["title"]
            and current.get("applicable_scope") == candidate["applicable_scope"]
            and current.get("next_review_date") == candidate["next_review_date"]
            and current.get("sources") == candidate["sources"]
            and current.get("facts") == candidate["facts"]
            and current.get("derived_summary") == candidate["derived_summary"]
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

    def get_page(self, wiki_id: str) -> dict[str, Any]:
        return self._memory.transport.read_json(DrivePathBuilder.wiki_page_path(wiki_id))

    def list_pages(self) -> list[dict[str, Any]]:
        prefix = f"{COMPILED_WIKI_LAYER}/"
        pages: list[dict[str, Any]] = []
        for path in self._memory.transport.list_paths(prefix):
            if path.endswith(".json"):
                pages.append(self._memory.transport.read_json(path))
        return pages

    # --- Staleness & conflict detection ---

    def check_staleness(
        self,
        wiki_id: str,
        *,
        now: datetime | None = None,
    ) -> StalenessReport:
        """Detect missing, drifted, inactive, or overdue sources for a compiled wiki page."""
        page = self.get_page(wiki_id)
        ts = _utc_now_iso(now)
        today = (now or datetime.now(UTC)).astimezone(UTC).date()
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
                affected = tuple(
                    sorted({s["source_id"] for s in other.get("sources", [])})
                )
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
        """Render a wiki page JSON record into a clean, fact-vs-summary-separated Markdown view."""
        scope = page["applicable_scope"]
        lines = [
            f"# {page['title']} (`{page['id']}`)",
            "",
            f"- **Type:** `{page['page_type']}` | **Slug:** `{page['slug']}` | **Topic Key:** `{page['topic_key']}`",
            f"- **Status:** `{page['status']}` | **Version:** `v{page['record_version']}`",
            f"- **Last Verified:** `{page['last_verified_at']}` | **Next Review:** `{page['next_review_date']}`",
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
            lines.append(
                f"- `[{fact['fact_id']}]` ({fact['confidence_level']}) {fact['statement']} — **Sources:** {refs}"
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
                "| Source ID | Layer | Drive Path | Version | Updated At | SHA-256 (prefix) |",
                "| :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for src in page["sources"]:
            lines.append(
                f"| `{src['source_id']}` | `{src['source_layer']}` | `{src['drive_path']}` | "
                f"`v{src['source_record_version']}` | `{src['source_updated_at']}` | "
                f"`{src['content_sha256'][:12]}` |"
            )
        lines.append("")
        return "\n".join(lines)
