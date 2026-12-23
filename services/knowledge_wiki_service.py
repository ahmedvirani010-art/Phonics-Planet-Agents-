"""MEM-02: Compiled knowledge wiki service with claim-level provenance and idempotency.

Security model:
- Compilation requires a verified `ActorPrincipal`; sources are re-read from the governed transport
  (existence, id, version, persisted classification, caller clearance) - caller-supplied payloads
  are never trusted.
- Derived pages inherit the most restrictive source classification (multi-source) and re-read the
  live source classification at access time, so upgrades take effect immediately.
- Compiled output is staged for review by default; publication is an authorized, separate step.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from core.exceptions import (
    ClassificationError,
    MemoryConflictError,
    PermissionDeniedError,
    SchemaValidationError,
)
from core.identity import ActorPrincipal, Reader
from integrations.google_drive.transport import DriveTransport
from services.memory_authz import WRITE_ACTION, Listener, ListenerMixin, MemoryAuthorizer
from services.memory_taxonomy import (
    AUTHORITATIVE_STATUSES,
    INFERRED_DERIVATIONS,
    MemoryTaxonomy,
    canonical_fingerprint,
    format_iso_utc,
    is_in_half_open_interval,
    parse_iso_datetime,
    provenance_errors,
    slugify_id,
)
from services.validation_service import ValidationService
from services.writer_lock import under_writer_lease, writer_lease

WIKI_PAGES_PREFIX = "02 - Shared Business Knowledge/Compiled Wiki"
WIKI_HISTORY_PREFIX = "02 - Shared Business Knowledge/Compiled Wiki History"
WIKI_PROPOSALS_PREFIX = "11 - Staging and Review/Wiki Proposals"
COMPILATION_RUNS_PREFIX = "07 - Agent Working Memory/Compilation Runs"

NON_AUTHORITATIVE_DEFAULT_EXCLUDED = frozenset({"expired", "disputed", "unverified", "rejected"})
DEFAULT_EXCLUDED_PAGE_STATUSES = frozenset({"proposed", "disputed", "archived", "superseded"})


@dataclass(frozen=True)
class SourceDocumentInput:
    """Source reference submitted to the idempotent wiki compiler.

    The compiler loads the authoritative record from Drive; only `classification` (which can
    only raise, never lower, the persisted classification) is taken from the caller.
    """

    source_record_id: str
    drive_locator: str
    page_type: str
    title: str
    summary: str
    scope: str
    claims: list[dict[str, Any]]
    classification: str | None = None
    source_version: int | None = None
    source_type: str = "drive_record"
    source_date: str | None = None
    tags: list[str] = field(default_factory=list)
    forward_links: list[str] = field(default_factory=list)
    entity_refs: list[str] = field(default_factory=list)
    owner: str = "agent-chief-of-staff"
    next_review_date: str | None = None
    has_conflict: bool = False
    is_material_change: bool = False
    additional_sources: list[dict[str, Any]] = field(default_factory=list)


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


class SourceVerificationError(Exception):
    """A cited source could not be authenticated against the governed Drive transport."""


@dataclass(frozen=True)
class _VerifiedSource:
    source_id: str
    locator: str
    record: dict[str, Any]
    classification: str
    fingerprint: str
    version: int | None


class KnowledgeWikiService(ListenerMixin):
    """Compiles authoritative Drive records into provenance-tracked derived wiki pages.

    Invariants:
    - Never edits or deletes authoritative source records.
    - Every material claim must carry claim-level provenance citing a verified source.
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
        authorizer: MemoryAuthorizer | None = None,
        pages_prefix: str = WIKI_PAGES_PREFIX,
        history_prefix: str = WIKI_HISTORY_PREFIX,
        proposals_prefix: str = WIKI_PROPOSALS_PREFIX,
        runs_prefix: str = COMPILATION_RUNS_PREFIX,
        agent_clearances: dict[str, str] | None = None,
        auto_publish_policy_approved: bool = False,
        consistency_coordinator: Any = None,
    ) -> None:
        self.transport = transport
        self.taxonomy = taxonomy or MemoryTaxonomy.from_yaml()
        self._validator = validator or ValidationService()
        self.authz = authorizer or MemoryAuthorizer(
            taxonomy=self.taxonomy, clearances=agent_clearances
        )
        self._consistency = consistency_coordinator
        self.pages_prefix = pages_prefix.strip("/")
        self.history_prefix = history_prefix.strip("/")
        self.proposals_prefix = proposals_prefix.strip("/")
        self.runs_prefix = runs_prefix.strip("/")
        self.auto_publish_policy_approved = auto_publish_policy_approved
        self._listeners: list[Listener] = []
        self._derived_prefixes = (
            self.pages_prefix,
            self.history_prefix,
            self.proposals_prefix,
            self.runs_prefix,
            "02 - Shared Business Knowledge/Knowledge Graph",
        )

    def _run_locked(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        fn: Any,
        compensate: bool = True,
        advance_epoch: bool = False,
    ) -> Any:
        if compensate and self._consistency is not None:
            result, _ = self._consistency.execute_mutation(
                actor_id=actor_id,
                operation=operation,
                resource_type=resource_type,
                resource_id=resource_id,
                classification=classification,
                fn=lambda _tx: fn(),
                advance_epoch=advance_epoch,
            )
            return result
        if self._consistency is not None:
            with self._consistency._acquire_writer_coordination(actor_id):
                return fn()
        with writer_lease(getattr(self.transport, "writer_lock", None), actor_id):
            return fn()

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

    def _history_path(self, page_id: str, version: int) -> str:
        return f"{self.history_prefix}/{page_id}-v{version}.json"

    def _run_path(self, run_id: str) -> str:
        return f"{self.runs_prefix}/{run_id}.json"

    # --- Source authenticity ---

    def _load_source(
        self,
        reader: Reader,
        source_id: str,
        locator: str,
        version: int | None,
    ) -> _VerifiedSource:
        """Authenticate a source against the governed transport; raises SourceVerificationError."""
        norm = locator.strip().lstrip("/")
        if ".." in norm.split("/") or any(
            norm.startswith(prefix + "/") for prefix in self._derived_prefixes
        ):
            raise SourceVerificationError("Source locator points to derived or invalid location")
        if not self.transport.exists(norm):
            raise SourceVerificationError("Source record not found")
        record = self.transport.read_json(norm)
        if record.get("id") != source_id:
            raise SourceVerificationError("Source record id mismatch")
        if version is not None and record.get("record_version") != version:
            raise SourceVerificationError("Source version mismatch")
        try:
            cls = self.taxonomy.normalize_classification(record.get("classification"))
        except ClassificationError as exc:
            raise SourceVerificationError("Source has no persisted valid classification") from exc
        if not self.authz.can_read(reader, cls):
            raise SourceVerificationError("Source not accessible to caller")
        return _VerifiedSource(
            source_id=source_id,
            locator=norm,
            record=record,
            classification=cls,
            fingerprint=canonical_fingerprint(record),
            version=record.get("record_version"),
        )

    def _source_refs(self, doc: SourceDocumentInput) -> list[tuple[str, str, int | None]]:
        refs: list[tuple[str, str, int | None]] = [
            (doc.source_record_id, doc.drive_locator, doc.source_version)
        ]
        for extra in doc.additional_sources:
            refs.append(
                (
                    str(extra.get("source_record_id", "")),
                    str(extra.get("drive_locator", "")),
                    extra.get("source_version"),
                )
            )
        return refs

    def _live_classification(self, page: dict[str, Any]) -> str | None:
        """Most restrictive of the stored page classification and current source classifications."""
        classes: list[dict[str, Any]] = [{"classification": page.get("classification")}]
        for locator in (page.get("source_locators") or {}).values():
            if not self.transport.exists(locator):
                continue  # missing source: staleness is handled separately; keep stored class
            classes.append({"classification": self.transport.read_json(locator).get("classification")})
        try:
            return self.taxonomy.most_restrictive(
                [self.taxonomy.normalize_classification(c["classification"]) for c in classes]
            )
        except ClassificationError:
            return None

    def _validate_claims(
        self, claims: list[dict[str, Any]], verified: dict[str, _VerifiedSource]
    ) -> list[str]:
        """Claim-level provenance: each claim must cite a verified source and matching locator."""
        errors = provenance_errors(claims)
        for idx, claim in enumerate(claims):
            cid = claim.get("claim_id", f"index-{idx}")
            src = verified.get(str(claim.get("source_record_id")))
            if src is None:
                errors.append(f"Claim '{cid}' cites an unverified source")
            elif claim.get("drive_locator", "").strip().lstrip("/") != src.locator:
                errors.append(f"Claim '{cid}' locator does not match the verified source")
        return errors

    def _build_page_record(
        self,
        doc: SourceDocumentInput,
        *,
        page_id: str,
        version: int,
        status: str,
        classification: str,
        verified: dict[str, _VerifiedSource],
        compile_fp: str,
        run_id: str,
        now_iso: str,
        created_by: str,
        supersedes_page_id: str | None = None,
    ) -> dict[str, Any]:
        default_review = (parse_iso_datetime(now_iso) + timedelta(days=90)).date().isoformat()
        enriched_claims: list[dict[str, Any]] = []
        for claim in doc.claims:
            enriched = dict(claim)
            src = verified[str(enriched["source_record_id"])]
            enriched.setdefault("source_version", src.version)
            enriched.setdefault("content_fingerprint", src.fingerprint)
            enriched.setdefault("source_type", doc.source_type)
            if doc.source_date and "source_date" not in enriched:
                enriched["source_date"] = doc.source_date
            enriched.setdefault("recorded_at", now_iso)
            enriched_claims.append(enriched)

        active = status == "active"
        return {
            "id": page_id,
            "schema_version": "1.1.0",
            "title": doc.title,
            "status": status,
            "created_at": now_iso,
            "updated_at": now_iso,
            "created_by": created_by,
            "owner": doc.owner,
            "approval_status": "not_required" if active else "pending",
            "validation_status": "validated" if active else "under_review",
            "related_records": sorted(verified),
            "evidence_refs": [
                sid for sid in sorted(verified) if sid.startswith(("EVD-", "KB-", "DEC-", "QA-"))
            ],
            "record_version": version,
            "page_type": doc.page_type,
            "summary": doc.summary,
            "scope": doc.scope,
            "classification": classification,
            "tags": sorted(set(doc.tags)),
            "claims": enriched_claims,
            "source_fingerprints": {sid: s.fingerprint for sid, s in sorted(verified.items())},
            "source_locators": {sid: s.locator for sid, s in sorted(verified.items())},
            "compile_fingerprint": compile_fp,
            "forward_links": sorted(set(doc.forward_links)),
            "backlinks": [],
            "entity_refs": sorted(set(doc.entity_refs)),
            "next_review_date": doc.next_review_date or default_review,
            "compilation_run_id": run_id,
            "supersedes_page_id": supersedes_page_id,
        }

    def _latest_proposal(self, page_id: str) -> dict[str, Any] | None:
        paths = self.transport.list_paths(f"{self.proposals_prefix}/{page_id}-v")
        proposals = [self.transport.read_json(p) for p in paths]
        if not proposals:
            return None
        return max(proposals, key=lambda p: int(p.get("record_version", 0)))

    # --- Compilation ---

    @under_writer_lease
    def compile_sources(
        self,
        sources: list[SourceDocumentInput],
        *,
        actor: ActorPrincipal,
        run_id: str | None = None,
        auto_publish: bool = False,
        now: datetime | None = None,
    ) -> CompilationRunReport:
        """Idempotently compile verified sources into *staged* wiki page proposals.

        Never modifies source records. Interrupted runs can be safely retried with the same
        inputs without producing duplicate pages or versions. Automatic publication is only
        possible when an approved auto-publish policy is configured on the service and the
        output is public/internal, uncontested and not a material change.
        """
        principal = self.authz.authenticator.verify(actor, now=now)
        if auto_publish and not self.auto_publish_policy_approved:
            raise PermissionDeniedError(
                "Automatic wiki publication requires an owner-approved publication policy"
            )
        reader = Reader(principal.agent_id, True)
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

            def reject(reason: str, _doc: SourceDocumentInput = doc) -> None:
                rejected.append({"source_record_id": _doc.source_record_id, "reason": reason})

            if doc.page_type not in self.taxonomy.wiki_page_types:
                reject(f"Unknown page_type '{doc.page_type}'")
                continue

            verified: dict[str, _VerifiedSource] = {}
            try:
                for sid, locator, version in self._source_refs(doc):
                    verified[sid] = self._load_source(reader, sid, locator, version)
            except SourceVerificationError as exc:
                reject(f"Source verification failed: {exc}")
                continue

            claim_errors = self._validate_claims(doc.claims, verified)
            if claim_errors:
                reject("; ".join(claim_errors))
                continue

            page_id = self.build_page_id(doc.page_type, doc.source_record_id)
            path = self._page_path(page_id)
            current = self.transport.read_json(path) if self.transport.exists(path) else None

            cls_inputs = [s.classification for s in verified.values()]
            try:
                if doc.classification is not None:
                    cls_inputs.append(self.taxonomy.normalize_classification(doc.classification))
                if current is not None:
                    cls_inputs.append(
                        self.taxonomy.normalize_classification(current.get("classification"))
                    )
            except ClassificationError as exc:
                reject(str(exc))
                continue
            effective_cls = self.taxonomy.most_restrictive(cls_inputs)

            try:
                self.authz.authorize_write(
                    principal,
                    action=WRITE_ACTION,
                    resource=self.pages_prefix,
                    classification=effective_cls,
                    now=now,
                )
            except PermissionDeniedError as exc:
                reject(f"Agent '{principal.agent_id}' not authorized: {exc}")
                continue

            compile_fp = canonical_fingerprint(
                {
                    "title": doc.title,
                    "summary": doc.summary,
                    "scope": doc.scope,
                    "claims": doc.claims,
                    "tags": sorted(set(doc.tags)),
                    "forward_links": sorted(set(doc.forward_links)),
                    "entity_refs": sorted(set(doc.entity_refs)),
                    "classification": effective_cls,
                    "sources": {sid: s.fingerprint for sid, s in sorted(verified.items())},
                }
            )
            latest_proposal = self._latest_proposal(page_id)
            if (current is not None and current.get("compile_fingerprint") == compile_fp) or (
                latest_proposal is not None and latest_proposal.get("compile_fingerprint") == compile_fp
            ):
                unchanged_ids.append(page_id)
                continue

            version = 1 + max(
                int(current.get("record_version", 0)) if current else 0,
                int(latest_proposal.get("record_version", 0)) if latest_proposal else 0,
            )
            direct_publish = (
                auto_publish
                and current is None
                and latest_proposal is None
                and not doc.has_conflict
                and not doc.is_material_change
                and effective_cls in {"public", "internal"}
            )
            status = (
                "active" if direct_publish else ("disputed" if doc.has_conflict else "proposed")
            )
            page = self._build_page_record(
                doc,
                page_id=page_id,
                version=version,
                status=status,
                classification=effective_cls,
                verified=verified,
                compile_fp=compile_fp,
                run_id=effective_run_id,
                now_iso=started_iso,
                created_by=principal.agent_id,
                supersedes_page_id=page_id if current is not None else None,
            )
            if current is not None:
                page["created_at"] = current.get("created_at", started_iso)
            try:
                self._validator.validate_record(page, "knowledge-page")
            except SchemaValidationError as exc:
                errors.append(f"{doc.source_record_id}: {exc}")
                reject(str(exc))
                continue

            if direct_publish:
                self.transport.write_json(path, page)
                created_ids.append(page_id)
                continue

            self.transport.write_json(self._proposal_path(page_id, version), page)
            proposed_ids.append(page_id)
            if current is not None:
                # Mark the published page stale/disputed without silently overwriting its claims.
                updated_current = dict(current)
                updated_current["status"] = "disputed" if doc.has_conflict else "stale"
                updated_current["updated_at"] = started_iso
                updated_current["compilation_run_id"] = effective_run_id
                self.transport.write_json(path, updated_current)
                stale_ids.append(page_id)

        self._recompute_backlinks()
        self._notify("wiki_compiled")

        finished_iso = format_iso_utc(now or datetime.now(UTC))
        report = CompilationRunReport(
            run_id=effective_run_id,
            started_at=started_iso,
            finished_at=finished_iso,
            status="completed_with_errors" if errors else "completed",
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
                "actor_id": principal.agent_id,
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

    @under_writer_lease
    def publish_proposed_page(
        self,
        page_id: str,
        version: int,
        *,
        actor: ActorPrincipal,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Publish a staged proposal. Owner is required for restricted/owner_only content."""
        proposal_path = self._proposal_path(page_id, version)
        if not self.transport.exists(proposal_path):
            raise FileNotFoundError(f"Wiki proposal not found: {page_id} v{version}")
        proposal = self.transport.read_json(proposal_path)
        cls = self.taxonomy.normalize_classification(proposal.get("classification"))
        needs_owner = self.taxonomy.classification_rank(cls) >= self.taxonomy.classification_rank(
            "restricted"
        )
        principal = self.authz.authorize_write(
            actor,
            action=WRITE_ACTION,
            resource=self.pages_prefix,
            classification=cls,
            owner_only=needs_owner,
            now=now,
        )
        if principal.agent_id not in {"owner", "agent-chief-of-staff"}:
            raise PermissionDeniedError("Only the owner or chief of staff may publish wiki pages")
        if proposal.get("status") != "proposed":
            raise MemoryConflictError(
                f"Wiki proposal {page_id} v{version} is '{proposal.get('status')}' and cannot be published"
            )

        path = self._page_path(page_id)
        current = self.transport.read_json(path) if self.transport.exists(path) else None
        if current is not None and int(current.get("record_version", 0)) >= version:
            raise MemoryConflictError(f"{page_id} v{version} is already published or superseded")

        # Source freshness + classification: re-verify against the live source records.
        for sid, fp in proposal.get("source_fingerprints", {}).items():
            locator = proposal.get("source_locators", {}).get(sid, "")
            if not self.transport.exists(locator):
                raise MemoryConflictError(f"Source {sid} no longer exists; recompile required")
            live = self.transport.read_json(locator)
            if canonical_fingerprint(live) != fp:
                raise MemoryConflictError(
                    f"Source {sid} changed since compilation; recompile before publishing"
                )
        live_cls = self._live_classification(proposal)
        if live_cls != cls:
            raise MemoryConflictError("Source classification changed; recompile before publishing")

        now_iso = format_iso_utc(now or datetime.now(UTC))
        def _publish() -> dict[str, Any]:
            if current is not None:
                self.transport.write_json(
                    self._history_path(page_id, int(current.get("record_version", 1))), current
                )
            page = dict(proposal)
            page.update(
                {
                    "status": "active",
                    "validation_status": "validated",
                    "approval_status": "approved",
                    "published_by": principal.agent_id,
                    "published_at": now_iso,
                    "updated_at": now_iso,
                }
            )
            self._validator.validate_record(page, "knowledge-page")
            self.transport.write_json(path, page)
            self._recompute_backlinks()
            self._notify("wiki_published")
            return page

        return self._run_locked(
            actor_id=principal.agent_id,
            operation="publish_proposed_page",
            resource_type="knowledge-page",
            resource_id=page_id,
            classification=cls,
            fn=_publish,
        )

    def mark_missing_sources_stale(
        self,
        existing_source_ids: set[str],
        *,
        actor: ActorPrincipal,
        now: datetime | None = None,
    ) -> list[str]:
        """Flag published wiki pages as stale if their source record was moved or deleted."""
        principal = self.authz.authorize_write(
            actor, action=WRITE_ACTION, resource=self.pages_prefix, now=now
        )
        reader = Reader(principal.agent_id, True)
        now_iso = format_iso_utc(now or datetime.now(UTC))
        def _mark() -> list[str]:
            stale_ids: list[str] = []
            for path in self.transport.list_paths(f"{self.pages_prefix}/"):
                page = self.transport.read_json(path)
                if not self.authz.can_read(reader, self._live_classification(page)):
                    continue
                src_ids = set(page.get("source_fingerprints", {}).keys())
                if src_ids and not src_ids.issubset(existing_source_ids):
                    if page.get("status") != "stale":
                        page["status"] = "stale"
                        page["updated_at"] = now_iso
                        self.transport.write_json(path, page)
                    stale_ids.append(page["id"])
            if stale_ids:
                self._notify("wiki_stale")
            return stale_ids

        return self._run_locked(
            actor_id=principal.agent_id,
            operation="mark_missing_sources_stale",
            resource_type="knowledge-page",
            resource_id="batch",
            classification="internal",
            fn=_mark,
        )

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
        pages = {(p := self.transport.read_json(path))["id"]: p for path in paths}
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

    def get_knowledge_page(self, page_id: str, *, caller: Any = None) -> dict[str, Any]:
        """Retrieve a published wiki page; staged proposals are never reachable here.

        Classification is re-derived from the live source records; unreadable pages are
        indistinguishable from missing ones.
        """
        reader = self.authz.reader(caller)
        path = self._page_path(page_id)
        if not self.transport.exists(path):
            raise FileNotFoundError(f"Wiki page '{page_id}' not found or not accessible")
        page = self.transport.read_json(path)
        if not self.authz.can_read(reader, self._live_classification(page)):
            raise FileNotFoundError(f"Wiki page '{page_id}' not found or not accessible")
        return page

    def search_knowledge(
        self,
        query: str = "",
        *,
        filters: dict[str, Any] | None = None,
        as_of: str | datetime | None = None,
        caller: Any = None,
        include_review_items: bool = False,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Bounded keyword/metadata search across published compiled wiki pages."""
        reader = self.authz.reader(caller)
        f = filters or {}
        q = query.strip().lower()
        as_of_dt = parse_iso_datetime(as_of) if as_of is not None else None
        results: list[dict[str, Any]] = []

        for path in self.transport.list_paths(f"{self.pages_prefix}/"):
            page = self.transport.read_json(path)
            if not self.authz.can_read(reader, self._live_classification(page)):
                continue

            status = page.get("status", "")
            val_status = page.get("validation_status", "")
            if not include_review_items and (
                status in DEFAULT_EXCLUDED_PAGE_STATUSES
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
