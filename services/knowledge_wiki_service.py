"""MEM-02: Compiled knowledge wiki service with claim-level provenance and idempotency."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from core.exceptions import (
    PermissionDeniedError,
    SchemaValidationError,
)
from integrations.google_drive.transport import DriveTransport
from services.memory_taxonomy import (
    MemoryTaxonomy,
    canonical_fingerprint,
    format_iso_utc,
    is_in_half_open_interval,
    parse_iso_datetime,
    slugify_id,
)
from services.validation_service import ValidationService

WIKI_PAGES_PREFIX = "02 - Shared Business Knowledge/Compiled Wiki"
WIKI_PROPOSALS_PREFIX = "11 - Staging and Review/Wiki Proposals"
COMPILATION_RUNS_PREFIX = "07 - Agent Working Memory/Compilation Runs"

INFERRED_DERIVATIONS = frozenset({"inferred", "model_generated"})
NON_AUTHORITATIVE_DEFAULT_EXCLUDED = frozenset({"expired", "disputed", "unverified", "rejected"})
AUTHORITATIVE_STATUSES = frozenset({"authoritative", "validated"})


@dataclass(frozen=True)
class SourceDocumentInput:
    """Normalized source record submitted to the idempotent wiki compiler."""

    source_record_id: str
    drive_locator: str
    page_type: str
    title: str
    summary: str
    scope: str
    source_payload: dict[str, Any]
    claims: list[dict[str, Any]]
    classification: str = "internal"
    source_version: int = 1
    source_type: str = "drive_record"
    source_date: str | None = None
    tags: list[str] = field(default_factory=list)
    forward_links: list[str] = field(default_factory=list)
    entity_refs: list[str] = field(default_factory=list)
    owner: str = "agent-chief-of-staff"
    next_review_date: str | None = None
    has_conflict: bool = False
    is_material_change: bool = False


@dataclass(frozen=True)
class CompilationRunReport:
    """Observable metadata for a single wiki compilation run."""

    run_id: str
    started_at: str
    finished_at: str
    status: str
    created_page_ids: tuple[str, ...]
    proposed_page_ids: tuple[str, ...]
    unchanged_page_ids: tuple[str, ...]
    stale_page_ids: tuple[str, ...]
    rejected_sources: tuple[dict[str, str], ...]
    errors: tuple[str, ...]


@dataclass(frozen=True)
class WikiIntegrityReport:
    """Result of orphan-page, broken-link, and unsupported-claim checks."""

    orphan_pages: tuple[str, ...]
    broken_links: tuple[dict[str, str], ...]
    unsupported_claims: tuple[dict[str, str], ...]


class KnowledgeWikiService:
    """Compiles authoritative Drive records into provenance-tracked derived wiki pages.

    Invariants:
    - Never edits or deletes authoritative source records.
    - Every material claim must carry claim-level provenance and a source locator.
    - Inferred or model-generated claims cannot be marked authoritative without review.
    - Recompiling unchanged sources is strictly idempotent (no duplicate pages/versions).
    - Derived pages inherit the most restrictive applicable source classification.
    """

    def __init__(
        self,
        transport: DriveTransport,
        *,
        taxonomy: MemoryTaxonomy | None = None,
        validator: ValidationService | None = None,
        pages_prefix: str = WIKI_PAGES_PREFIX,
        proposals_prefix: str = WIKI_PROPOSALS_PREFIX,
        runs_prefix: str = COMPILATION_RUNS_PREFIX,
        agent_clearances: dict[str, str] | None = None,
    ) -> None:
        self.transport = transport
        self.taxonomy = taxonomy or MemoryTaxonomy.from_yaml()
        self._validator = validator or ValidationService()
        self.pages_prefix = pages_prefix.strip("/")
        self.proposals_prefix = proposals_prefix.strip("/")
        self.runs_prefix = runs_prefix.strip("/")
        self._agent_clearances = agent_clearances

    def build_page_id(self, page_type: str, source_record_id: str) -> str:
        """Return a deterministic canonical page ID for a (page_type, source_record_id) pair."""
        if page_type not in self.taxonomy.wiki_page_types:
            raise ValueError(f"Unknown wiki page type: {page_type!r}")
        type_code = self.taxonomy.wiki_page_types[page_type]["code"]
        return f"PAGE-{type_code}-{slugify_id(source_record_id)}"

    def _page_path(self, page_id: str) -> str:
        return f"{self.pages_prefix}/{page_id}.json"

    def _proposal_path(self, page_id: str, version: int) -> str:
        return f"{self.proposals_prefix}/{page_id}-v{version}.json"

    def _run_path(self, run_id: str) -> str:
        return f"{self.runs_prefix}/{run_id}.json"

    def _validate_claims(self, claims: list[dict[str, Any]]) -> list[str]:
        """Validate claim-level provenance and block promotion of inferred claims."""
        errors: list[str] = []
        for idx, claim in enumerate(claims):
            cid = claim.get("claim_id", f"index-{idx}")
            if not claim.get("source_record_id") or not claim.get("drive_locator"):
                errors.append(f"Claim '{cid}' missing source_record_id or drive_locator")
            derivation = claim.get("derivation_type")
            val_status = claim.get("validation_status")
            if (
                derivation in INFERRED_DERIVATIONS
                and val_status in AUTHORITATIVE_STATUSES
                and not claim.get("reviewer")
            ):
                errors.append(
                    f"Claim '{cid}' is '{derivation}' and cannot be '{val_status}' "
                    "without an explicit reviewer"
                )
        return errors

    def _build_page_record(
        self,
        doc: SourceDocumentInput,
        *,
        page_id: str,
        version: int,
        status: str,
        fingerprint: str,
        run_id: str,
        now_iso: str,
        supersedes_page_id: str | None = None,
    ) -> dict[str, Any]:
        default_review = (parse_iso_datetime(now_iso) + timedelta(days=90)).date().isoformat()
        enriched_claims: list[dict[str, Any]] = []
        for claim in doc.claims:
            enriched = dict(claim)
            enriched.setdefault("source_record_id", doc.source_record_id)
            enriched.setdefault("drive_locator", doc.drive_locator)
            enriched.setdefault("source_version", doc.source_version)
            enriched.setdefault("content_fingerprint", fingerprint)
            enriched.setdefault("source_type", doc.source_type)
            if doc.source_date and "source_date" not in enriched:
                enriched["source_date"] = doc.source_date
            enriched.setdefault("recorded_at", now_iso)
            enriched_claims.append(enriched)

        return {
            "id": page_id,
            "schema_version": "1.0.0",
            "title": doc.title,
            "status": status,
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": "agent-chief-of-staff",
            "owner": doc.owner,
            "approval_status": "not_required" if status == "active" else "pending",
            "validation_status": "validated" if status == "active" else "under_review",
            "related_records": [doc.source_record_id],
            "evidence_refs": (
                [doc.source_record_id]
                if doc.source_record_id.startswith(("EVD-", "KB-", "DEC-", "QA-"))
                else []
            ),
            "record_version": version,
            "page_type": doc.page_type,
            "summary": doc.summary,
            "scope": doc.scope,
            "classification": doc.classification,
            "tags": sorted(set(doc.tags)),
            "claims": enriched_claims,
            "source_fingerprints": {doc.source_record_id: fingerprint},
            "forward_links": sorted(set(doc.forward_links)),
            "backlinks": [],
            "entity_refs": sorted(set(doc.entity_refs)),
            "next_review_date": doc.next_review_date or default_review,
            "compilation_run_id": run_id,
            "supersedes_page_id": supersedes_page_id,
        }

    def compile_sources(
        self,
        sources: list[SourceDocumentInput],
        *,
        run_id: str | None = None,
        agent_id: str = "agent-chief-of-staff",
        auto_publish: bool = True,
        now: datetime | None = None,
    ) -> CompilationRunReport:
        """Idempotently compile eligible sources into derived wiki pages.

        Never modifies source records. Interrupted runs can be safely retried
        with the same inputs without producing duplicate pages or versions.
        """
        started = now or datetime.now(UTC)
        started_iso = format_iso_utc(started)
        effective_run_id = run_id or f"RUN-{started.strftime('%Y%m%dT%H%M%SZ')}"

        created_ids: list[str] = []
        proposed_ids: list[str] = []
        unchanged_ids: list[str] = []
        stale_ids: list[str] = []
        rejected: list[dict[str, str]] = []
        errors: list[str] = []

        seen_source_ids: set[str] = set()
        for doc in sources:
            seen_source_ids.add(doc.source_record_id)
            if not self.taxonomy.can_agent_read(agent_id, doc.classification, self._agent_clearances):
                rejected.append(
                    {
                        "source_record_id": doc.source_record_id,
                        "reason": f"Agent '{agent_id}' lacks clearance for '{doc.classification}'",
                    }
                )
                continue

            if doc.page_type not in self.taxonomy.wiki_page_types:
                rejected.append(
                    {
                        "source_record_id": doc.source_record_id,
                        "reason": f"Unknown page_type '{doc.page_type}'",
                    }
                )
                continue

            claim_errors = self._validate_claims(doc.claims)
            if claim_errors:
                rejected.append(
                    {
                        "source_record_id": doc.source_record_id,
                        "reason": "; ".join(claim_errors),
                    }
                )
                continue

            page_id = self.build_page_id(doc.page_type, doc.source_record_id)
            fingerprint = canonical_fingerprint(
                {
                    "title": doc.title,
                    "summary": doc.summary,
                    "scope": doc.scope,
                    "source_payload": doc.source_payload,
                    "claims": doc.claims,
                    "tags": sorted(set(doc.tags)),
                    "forward_links": sorted(set(doc.forward_links)),
                    "entity_refs": sorted(set(doc.entity_refs)),
                    "classification": doc.classification,
                }
            )

            path = self._page_path(page_id)
            exists = self.transport.exists(path)
            if exists:
                current = self.transport.read_json(path)
                prev_fp = current.get("source_fingerprints", {}).get(doc.source_record_id)
                if prev_fp == fingerprint:
                    unchanged_ids.append(page_id)
                    continue

                # Source changed -> inherit most restrictive classification and stage proposal.
                next_version = int(current.get("record_version", 1)) + 1
                effective_cls = self.taxonomy.most_restrictive(
                    [current.get("classification", "internal"), doc.classification]
                )
                effective_doc = SourceDocumentInput(
                    **{**doc.__dict__, "classification": effective_cls}
                )
                proposal_status = "disputed" if doc.has_conflict else "proposed"
                proposal = self._build_page_record(
                    effective_doc,
                    page_id=page_id,
                    version=next_version,
                    status=proposal_status,
                    fingerprint=fingerprint,
                    run_id=effective_run_id,
                    now_iso=started_iso,
                    supersedes_page_id=page_id,
                )
                proposal["created_at"] = current.get("created_at", started_iso)
                try:
                    self._validator.validate_record(proposal, "knowledge-page")
                except SchemaValidationError as exc:
                    errors.append(f"{doc.source_record_id}: {exc}")
                    rejected.append({"source_record_id": doc.source_record_id, "reason": str(exc)})
                    continue

                self.transport.write_json(self._proposal_path(page_id, next_version), proposal)
                proposed_ids.append(page_id)

                # Mark existing published page stale or disputed without silently overwriting claims.
                updated_current = dict(current)
                updated_current["status"] = "disputed" if doc.has_conflict else "stale"
                updated_current["updated_at"] = started_iso
                updated_current["compilation_run_id"] = effective_run_id
                self.transport.write_json(path, updated_current)
                stale_ids.append(page_id)
                continue

            initial_status = (
                "disputed"
                if doc.has_conflict
                else ("active" if auto_publish and not doc.is_material_change else "proposed")
            )
            page = self._build_page_record(
                doc,
                page_id=page_id,
                version=1,
                status=initial_status,
                fingerprint=fingerprint,
                run_id=effective_run_id,
                now_iso=started_iso,
            )
            try:
                self._validator.validate_record(page, "knowledge-page")
            except SchemaValidationError as exc:
                errors.append(f"{doc.source_record_id}: {exc}")
                rejected.append({"source_record_id": doc.source_record_id, "reason": str(exc)})
                continue

            if initial_status == "active":
                self.transport.write_json(path, page)
                created_ids.append(page_id)
            else:
                self.transport.write_json(self._proposal_path(page_id, 1), page)
                proposed_ids.append(page_id)

        # Recompute backlinks across currently published pages.
        self._recompute_backlinks()

        finished_iso = format_iso_utc(now or datetime.now(UTC))
        run_status = "completed_with_errors" if errors else "completed"
        report = CompilationRunReport(
            run_id=effective_run_id,
            started_at=started_iso,
            finished_at=finished_iso,
            status=run_status,
            created_page_ids=tuple(created_ids),
            proposed_page_ids=tuple(proposed_ids),
            unchanged_page_ids=tuple(unchanged_ids),
            stale_page_ids=tuple(stale_ids),
            rejected_sources=tuple(rejected),
            errors=tuple(errors),
        )
        self.transport.write_json(
            self._run_path(effective_run_id),
            {
                "run_id": report.run_id,
                "started_at": report.started_at,
                "finished_at": report.finished_at,
                "status": report.status,
                "created_page_ids": list(report.created_page_ids),
                "proposed_page_ids": list(report.proposed_page_ids),
                "unchanged_page_ids": list(report.unchanged_page_ids),
                "stale_page_ids": list(report.stale_page_ids),
                "rejected_sources": list(report.rejected_sources),
                "errors": list(report.errors),
                "source_count": len(seen_source_ids),
            },
        )
        return report

    def mark_missing_sources_stale(
        self,
        existing_source_ids: set[str],
        *,
        now: datetime | None = None,
    ) -> list[str]:
        """Flag published wiki pages as stale if their source record was moved or deleted."""
        now_iso = format_iso_utc(now or datetime.now(UTC))
        stale_ids: list[str] = []
        for path in self.transport.list_paths(f"{self.pages_prefix}/"):
            page = self.transport.read_json(path)
            src_ids = set(page.get("source_fingerprints", {}).keys())
            if src_ids and not src_ids.issubset(existing_source_ids):
                if page.get("status") != "stale":
                    page["status"] = "stale"
                    page["updated_at"] = now_iso
                    self.transport.write_json(path, page)
                stale_ids.append(page["id"])
        return stale_ids

    def _recompute_backlinks(self) -> None:
        paths = self.transport.list_paths(f"{self.pages_prefix}/")
        pages: dict[str, tuple[str, dict[str, Any]]] = {}
        backlinks_map: dict[str, set[str]] = {}
        for path in paths:
            page = self.transport.read_json(path)
            pid = page["id"]
            pages[pid] = (path, page)
            backlinks_map.setdefault(pid, set())
        for pid, (_, page) in pages.items():
            for target in page.get("forward_links", []):
                if target in backlinks_map:
                    backlinks_map[target].add(pid)
        for pid, (path, page) in pages.items():
            expected = sorted(backlinks_map.get(pid, set()))
            if page.get("backlinks", []) != expected:
                page["backlinks"] = expected
                self.transport.write_json(path, page)

    def audit_wiki_integrity(self) -> WikiIntegrityReport:
        """Detect orphan pages, broken forward links, and unsupported claims."""
        paths = self.transport.list_paths(f"{self.pages_prefix}/")
        pages = {
            (p := self.transport.read_json(path))["id"]: p
            for path in paths
        }
        known_ids = set(pages.keys())
        broken: list[dict[str, str]] = []
        unsupported: list[dict[str, str]] = []
        orphans: list[str] = []

        for pid, page in sorted(pages.items()):
            for link in page.get("forward_links", []):
                if link.startswith("PAGE-") and link not in known_ids:
                    broken.append({"page_id": pid, "target_id": link})
            if not page.get("forward_links") and not page.get("backlinks"):
                orphans.append(pid)
            for claim in page.get("claims", []):
                cid = str(claim.get("claim_id", "unknown"))
                if (
                    not claim.get("source_record_id")
                    or not claim.get("drive_locator")
                    or (
                        claim.get("derivation_type") in INFERRED_DERIVATIONS
                        and claim.get("validation_status") in AUTHORITATIVE_STATUSES
                        and not claim.get("reviewer")
                    )
                ):
                    unsupported.append({"page_id": pid, "claim_id": cid})
        return WikiIntegrityReport(
            orphan_pages=tuple(orphans),
            broken_links=tuple(broken),
            unsupported_claims=tuple(unsupported),
        )

    def get_knowledge_page(
        self,
        page_id: str,
        *,
        agent_id: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve a compiled wiki page subject to classification permissions."""
        path = self._page_path(page_id)
        page = self.transport.read_json(path)
        cls = page.get("classification", "internal")
        if not self.taxonomy.can_agent_read(agent_id, cls, self._agent_clearances):
            raise PermissionDeniedError(f"Agent '{agent_id}' cannot access wiki page '{page_id}'")
        return page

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
        """Bounded keyword/metadata search across compiled wiki pages."""
        f = filters or {}
        q = query.strip().lower()
        as_of_dt = parse_iso_datetime(as_of) if as_of is not None else None
        results: list[dict[str, Any]] = []

        for path in self.transport.list_paths(f"{self.pages_prefix}/"):
            page = self.transport.read_json(path)
            if not self.taxonomy.can_agent_read(
                agent_id, page.get("classification", "internal"), self._agent_clearances
            ):
                continue

            status = page.get("status", "")
            val_status = page.get("validation_status", "")
            if not include_review_items and (
                status in {"disputed", "archived", "superseded"}
                or val_status in NON_AUTHORITATIVE_DEFAULT_EXCLUDED
            ):
                continue

            if f.get("page_type") and page.get("page_type") != f["page_type"]:
                continue
            if f.get("tag") and f["tag"] not in page.get("tags", []):
                continue
            if f.get("entity_id") and f["entity_id"] not in page.get("entity_refs", []):
                continue
            if f.get("status") and status != f["status"]:
                continue

            if as_of_dt is not None and not is_in_half_open_interval(
                as_of_dt, page.get("created_at"), None
            ):
                continue

            if q:
                haystack = " ".join(
                    [
                        page.get("id", ""),
                        page.get("title", ""),
                        page.get("summary", ""),
                        " ".join(page.get("tags", [])),
                        " ".join(c.get("claim_text", "") for c in page.get("claims", [])),
                    ]
                ).lower()
                if q not in haystack:
                    continue

            results.append(page)
            if len(results) >= limit:
                break

        return results
