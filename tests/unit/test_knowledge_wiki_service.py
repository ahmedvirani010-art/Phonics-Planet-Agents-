"""Synthetic unit tests for MEM-02 KnowledgeWikiService."""

from __future__ import annotations

import copy
from datetime import UTC, datetime

import pytest

from core.exceptions import PermissionDeniedError
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.knowledge_wiki_service import KnowledgeWikiService, SourceDocumentInput

T0 = datetime(2026, 12, 20, 12, 0, 0, tzinfo=UTC)
T1 = datetime(2026, 12, 21, 12, 0, 0, tzinfo=UTC)


def _claim(
    claim_id: str,
    text: str,
    source_id: str = "KB-000001",
    *,
    derivation_type: str = "verbatim",
    validation_status: str = "validated",
    reviewer: str | None = None,
) -> dict:
    rec: dict = {
        "claim_id": claim_id,
        "claim_text": text,
        "source_record_id": source_id,
        "drive_locator": f"02 - Shared Business Knowledge/{source_id}.json",
        "derivation_type": derivation_type,
        "validation_status": validation_status,
        "confidence": 0.9,
        "recorded_at": "2026-12-20T12:00:00Z",
    }
    if reviewer:
        rec["reviewer"] = reviewer
    return rec


def _source(
    source_id: str = "KB-000001",
    page_type: str = "concept",
    *,
    summary: str = "CVC blending bridges phonemic awareness to decoding.",
    classification: str = "internal",
    claims: list[dict] | None = None,
    forward_links: list[str] | None = None,
    has_conflict: bool = False,
) -> SourceDocumentInput:
    return SourceDocumentInput(
        source_record_id=source_id,
        drive_locator=f"02 - Shared Business Knowledge/{source_id}.json",
        page_type=page_type,
        title=f"Page for {source_id}",
        summary=summary,
        scope="early-literacy",
        source_payload={"statement": summary},
        claims=claims if claims is not None else [_claim("CLM-001", summary, source_id)],
        classification=classification,
        tags=["phonics", page_type],
        forward_links=forward_links or [],
        has_conflict=has_conflict,
    )


def test_all_seven_page_types_compile_and_are_idempotent():
    transport = InMemoryTestDriveTransport()
    wiki = KnowledgeWikiService(transport)

    page_types = [
        "entity",
        "concept",
        "initiative",
        "decision",
        "process",
        "lesson",
        "evidence_source",
    ]
    sources = [
        _source(f"KB-00000{i}", pt) for i, pt in enumerate(page_types, start=1)
    ]

    r1 = wiki.compile_sources(sources, run_id="RUN-1", now=T0)
    assert r1.status == "completed"
    assert len(r1.created_page_ids) == 7
    assert r1.rejected_sources == ()

    # Idempotent recompile with identical inputs produces no new pages or versions.
    r2 = wiki.compile_sources(sources, run_id="RUN-2", now=T1)
    assert r2.created_page_ids == ()
    assert r2.proposed_page_ids == ()
    assert len(r2.unchanged_page_ids) == 7


def test_source_records_never_mutated_and_changed_source_stages_proposal():
    raw_source = {"id": "KB-000001", "statement": "Original statement"}
    source_snapshot = copy.deepcopy(raw_source)
    transport = InMemoryTestDriveTransport(
        initial_files={"02 - Shared Business Knowledge/KB-000001.json": raw_source}
    )
    wiki = KnowledgeWikiService(transport)

    src_v1 = _source("KB-000001", "concept", summary="Original statement")
    r1 = wiki.compile_sources([src_v1], run_id="RUN-1", now=T0)
    assert len(r1.created_page_ids) == 1
    pid = r1.created_page_ids[0]

    # Source changed -> creates proposed v2, marks published v1 stale.
    src_v2 = _source("KB-000001", "concept", summary="Updated statement")
    r2 = wiki.compile_sources([src_v2], run_id="RUN-2", now=T1)
    assert r2.proposed_page_ids == (pid,)
    assert r2.stale_page_ids == (pid,)

    assert wiki.get_knowledge_page(pid)["status"] == "stale"
    assert transport.read_json("02 - Shared Business Knowledge/KB-000001.json") == source_snapshot

    # Conflict change marks existing page disputed.
    src_conflict = _source(
        "KB-000001", "concept", summary="Conflicting statement", has_conflict=True
    )
    r3 = wiki.compile_sources([src_conflict], run_id="RUN-3", now=T1)
    assert r3.proposed_page_ids == (pid,)
    assert wiki.get_knowledge_page(pid)["status"] == "disputed"


def test_inferred_claims_cannot_be_promoted_without_reviewer():
    transport = InMemoryTestDriveTransport()
    wiki = KnowledgeWikiService(transport)

    bad_claim = _claim(
        "CLM-BAD",
        "Unreviewed inference",
        derivation_type="inferred",
        validation_status="authoritative",
        reviewer=None,
    )
    r = wiki.compile_sources([_source("KB-000010", "concept", claims=[bad_claim])], now=T0)
    assert r.created_page_ids == ()
    assert len(r.rejected_sources) == 1
    assert "cannot be 'authoritative'" in r.rejected_sources[0]["reason"]


def test_missing_source_flagged_stale_and_integrity_audit_detects_orphans_and_broken_links():
    transport = InMemoryTestDriveTransport()
    wiki = KnowledgeWikiService(transport)

    wiki.compile_sources(
        [
            _source("KB-000001", "concept", forward_links=["PAGE-CON-MISSING"]),
            _source("KB-000002", "lesson"),
        ],
        run_id="RUN-1",
        now=T0,
    )
    report = wiki.audit_wiki_integrity()
    assert "PAGE-LES-KB-000002" in report.orphan_pages
    assert {"page_id": "PAGE-CON-KB-000001", "target_id": "PAGE-CON-MISSING"} in report.broken_links

    stale = wiki.mark_missing_sources_stale(existing_source_ids={"KB-000002"}, now=T1)
    assert stale == ["PAGE-CON-KB-000001"]
    assert wiki.get_knowledge_page("PAGE-CON-KB-000001")["status"] == "stale"


def test_permissions_enforced_on_compilation_and_retrieval():
    transport = InMemoryTestDriveTransport()
    wiki = KnowledgeWikiService(transport)

    restricted = _source("KB-000099", "decision", classification="restricted")
    # Specialist lacks clearance to compile restricted source.
    r_denied = wiki.compile_sources(
        [restricted], agent_id="agent-product-innovation", now=T0
    )
    assert r_denied.created_page_ids == ()
    assert len(r_denied.rejected_sources) == 1

    # CoS compiles restricted page.
    r_ok = wiki.compile_sources([restricted], agent_id="agent-chief-of-staff", now=T0)
    pid = r_ok.created_page_ids[0]

    # Specialist cannot read or discover restricted page via search.
    with pytest.raises(PermissionDeniedError):
        wiki.get_knowledge_page(pid, agent_id="agent-product-innovation")
    assert wiki.search_knowledge("KB-000099", agent_id="agent-product-innovation") == []
    assert len(wiki.search_knowledge("KB-000099", agent_id="agent-chief-of-staff")) == 1


def test_classification_inheritance_is_monotonic_on_update():
    transport = InMemoryTestDriveTransport()
    wiki = KnowledgeWikiService(transport)

    wiki.compile_sources(
        [_source("KB-000005", "process", classification="restricted")],
        agent_id="agent-chief-of-staff",
        now=T0,
    )
    # Recompile with lower classification; proposal must inherit 'restricted'.
    wiki.compile_sources(
        [_source("KB-000005", "process", summary="Updated", classification="internal")],
        agent_id="agent-chief-of-staff",
        now=T1,
    )
    proposal = transport.read_json(
        "11 - Staging and Review/Wiki Proposals/PAGE-PRC-KB-000005-v2.json"
    )
    assert proposal["classification"] == "restricted"


def test_interrupted_run_recovery_is_idempotent():
    class FlakyTransport(InMemoryTestDriveTransport):
        def __init__(self) -> None:
            super().__init__()
            self.writes = 0
            self.fail_on_write = 2

        def write_json(self, path: str, payload: dict) -> None:
            self.writes += 1
            if self.writes == self.fail_on_write:
                raise RuntimeError("Simulated mid-run interruption")
            super().write_json(path, payload)

    transport = FlakyTransport()
    wiki = KnowledgeWikiService(transport)
    sources = [_source("KB-000001", "concept"), _source("KB-000002", "lesson")]

    with pytest.raises(RuntimeError, match="interruption"):
        wiki.compile_sources(sources, run_id="RUN-FAIL", now=T0)

    # Retrying after interruption skips already-written page and finishes cleanly.
    transport.fail_on_write = -1
    r_retry = wiki.compile_sources(sources, run_id="RUN-RECOVER", now=T1)
    assert r_retry.status == "completed"
    assert r_retry.unchanged_page_ids == ("PAGE-CON-KB-000001",)
    assert r_retry.created_page_ids == ("PAGE-LES-KB-000002",)


def test_integrity_audit_flags_unreviewed_inferred_authoritative_claim():
    transport = InMemoryTestDriveTransport()
    wiki = KnowledgeWikiService(transport)
    wiki.compile_sources([_source("KB-000020", "concept")], run_id="RUN-1", now=T0)
    path = wiki._page_path("PAGE-CON-KB-000020")
    page = transport.read_json(path)
    page["claims"].append(
        _claim(
            "CLM-INF",
            "Injected unreviewed inference",
            derivation_type="inferred",
            validation_status="authoritative",
            reviewer=None,
        )
    )
    transport.write_json(path, page)
    report = wiki.audit_wiki_integrity()
    assert {"page_id": "PAGE-CON-KB-000020", "claim_id": "CLM-INF"} in report.unsupported_claims


