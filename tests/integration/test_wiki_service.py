"""Integration tests for MEM-02 Compiled Knowledge Wiki service (synthetic data only)."""

from __future__ import annotations

import copy
from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import PermissionDeniedError
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_service import (
    COMPILED_WIKI_LAYER,
    MASTER_INDEX_PATH,
    STAGING_LAYER,
    MemoryService,
)
from services.wiki_service import (
    CompiledFactInput,
    DerivedSummaryInput,
    RelationshipEdgeInput,
    WikiService,
)
from tests.fixtures.records import NOW, make_valid_records

KB_PATH = "02 - Shared Business Knowledge/Customer Intelligence/KB-000001.json"
EVD_PATH = "08 - Research and Evidence/Raw Research/EVD-000001.json"


def _setup_services() -> tuple[InMemoryTestDriveTransport, MemoryService, WikiService]:
    records = make_valid_records()
    initial = {
        KB_PATH: copy.deepcopy(records["knowledge"]),
        EVD_PATH: copy.deepcopy(records["evidence"]),
    }
    transport = InMemoryTestDriveTransport(initial_files=initial)
    memory = MemoryService(transport)
    wiki = WikiService(memory)
    return transport, memory, wiki


@pytest.mark.parametrize(
    "page_type",
    ["entity", "concept", "initiative", "decision", "process", "lesson"],
)
def test_compile_all_page_types_and_render_fact_vs_summary(page_type: str):
    transport, _, wiki = _setup_services()
    source_snapshot_kb = transport.read_json(KB_PATH)
    source_snapshot_evd = transport.read_json(EVD_PATH)

    result = wiki.compile_page(
        wiki_id="WIKI-000001",
        title=f"Synthetic {page_type} page",
        page_type=page_type,
        slug=f"{page_type}-cvc-blending",
        topic_key=f"{page_type}:cvc-blending",
        applicable_scope={
            "domains": ["customer_intelligence"],
            "agents": ["agent-chief-of-staff", "agent-product-innovation"],
        },
        source_paths=[KB_PATH, EVD_PATH],
        facts=[
            CompiledFactInput(
                fact_id="FACT-001",
                statement="Parents report learners stalling on CVC blending.",
                source_refs=("KB-000001", "EVD-000001"),
                confidence_level="medium",
            )
        ],
        derived_summary=DerivedSummaryInput(
            summary="Prioritize successive blending scaffolds in K-1 prototypes.",
            derived_from_fact_ids=("FACT-001",),
            limitations="Synthetic test summary.",
        ),
        next_review_date="2027-06-01",
        now=NOW,
    )

    assert result.changed is True
    assert result.record_version == 1
    assert result.path == f"{COMPILED_WIKI_LAYER}/WIKI-000001.json"

    page = wiki.get_page("WIKI-000001")
    md = wiki.render_markdown(page)
    assert "## Source Facts (Authoritative — Cited)" in md
    assert "## Derived Summary (Non-Authoritative)" in md
    assert "`KB-000001`" in md and "`EVD-000001`" in md

    # Authoritative sources must remain completely untouched.
    assert transport.read_json(KB_PATH) == source_snapshot_kb
    assert transport.read_json(EVD_PATH) == source_snapshot_evd


def test_provenance_validation_rejects_uncited_dangling_and_circular_refs():
    _, _, wiki = _setup_services()

    # Dangling source_ref
    with pytest.raises(ValueError, match="undeclared source_id"):
        wiki.compile_page(
            wiki_id="WIKI-000002",
            title="Bad source ref",
            page_type="concept",
            slug="bad-source-ref",
            topic_key="concept:bad-source",
            applicable_scope={"domains": ["educational_knowledge"], "agents": ["agent-chief-of-staff"]},
            source_paths=[KB_PATH],
            facts=[
                CompiledFactInput(
                    fact_id="FACT-001",
                    statement="Claims something from unknown source.",
                    source_refs=("EVD-999999",),
                )
            ],
            derived_summary=DerivedSummaryInput(
                summary="Summary",
                derived_from_fact_ids=("FACT-001",),
            ),
            next_review_date="2027-06-01",
            now=NOW,
        )

    # Dangling derived_from_fact_ids
    with pytest.raises(ValueError, match="undeclared fact_id"):
        wiki.compile_page(
            wiki_id="WIKI-000003",
            title="Bad fact ref",
            page_type="concept",
            slug="bad-fact-ref",
            topic_key="concept:bad-fact",
            applicable_scope={"domains": ["educational_knowledge"], "agents": ["agent-chief-of-staff"]},
            source_paths=[KB_PATH],
            facts=[
                CompiledFactInput(
                    fact_id="FACT-001",
                    statement="Valid cited fact.",
                    source_refs=("KB-000001",),
                )
            ],
            derived_summary=DerivedSummaryInput(
                summary="Summary referencing missing fact.",
                derived_from_fact_ids=("FACT-999",),
            ),
            next_review_date="2027-06-01",
            now=NOW,
        )

    # Valid page, then reject circular wiki-as-source
    wiki.compile_page(
        wiki_id="WIKI-000010",
        title="Base wiki",
        page_type="concept",
        slug="base-wiki",
        topic_key="concept:base",
        applicable_scope={"domains": ["educational_knowledge"], "agents": ["agent-chief-of-staff"]},
        source_paths=[KB_PATH],
        facts=[CompiledFactInput("FACT-001", "Base fact.", ("KB-000001",))],
        derived_summary=DerivedSummaryInput("Base summary.", ("FACT-001",)),
        next_review_date="2027-06-01",
        now=NOW,
    )
    with pytest.raises(ValueError, match="Circular wiki provenance prohibited"):
        wiki.compile_page(
            wiki_id="WIKI-000011",
            title="Circular wiki",
            page_type="concept",
            slug="circular-wiki",
            topic_key="concept:circular",
            applicable_scope={"domains": ["educational_knowledge"], "agents": ["agent-chief-of-staff"]},
            source_paths=[f"{COMPILED_WIKI_LAYER}/WIKI-000010.json"],
            facts=[CompiledFactInput("FACT-001", "Derived from wiki.", ("WIKI-000010",))],
            derived_summary=DerivedSummaryInput("Bad summary.", ("FACT-001",)),
            next_review_date="2027-06-01",
            now=NOW,
        )


def test_incremental_update_is_idempotent_and_preserves_sources():
    transport, _, wiki = _setup_services()
    facts = [CompiledFactInput("FACT-001", "Initial fact.", ("KB-000001",))]
    summary = DerivedSummaryInput("Initial summary.", ("FACT-001",))

    wiki.compile_page(
        wiki_id="WIKI-000020",
        title="CVC Blending",
        page_type="concept",
        slug="cvc-blending",
        topic_key="concept:cvc-blending",
        applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
        source_paths=[KB_PATH],
        facts=facts,
        derived_summary=summary,
        next_review_date="2027-06-01",
        now=NOW,
    )

    # Re-run unchanged -> no-op
    noop = wiki.update_page(
        "WIKI-000020",
        source_paths=[KB_PATH],
        facts=facts,
        derived_summary=summary,
        now=NOW + timedelta(days=1),
    )
    assert noop.changed is False
    assert noop.record_version == 1

    # Update source record externally
    kb_v2 = transport.read_json(KB_PATH)
    kb_v2["record_version"] = 2
    kb_v2["statement"] = "Updated CVC blending finding with broader sample."
    kb_v2["updated_at"] = (NOW + timedelta(days=2)).isoformat().replace("+00:00", "Z")
    transport.write_json(KB_PATH, kb_v2)
    kb_v2_snapshot = copy.deepcopy(kb_v2)

    updated = wiki.update_page(
        "WIKI-000020",
        source_paths=[KB_PATH],
        facts=[CompiledFactInput("FACT-001", "Updated fact from broader sample.", ("KB-000001",))],
        derived_summary=DerivedSummaryInput("Updated summary.", ("FACT-001",)),
        now=NOW + timedelta(days=2),
    )
    assert updated.changed is True
    assert updated.record_version == 2
    assert updated.write_result is not None
    assert updated.write_result.checkpoint_path is not None
    assert transport.read_json(KB_PATH) == kb_v2_snapshot


def test_staleness_detection_and_flagging():
    transport, _, wiki = _setup_services()
    wiki.compile_page(
        wiki_id="WIKI-000030",
        title="Stale Check",
        page_type="concept",
        slug="stale-check",
        topic_key="concept:stale-check",
        applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
        source_paths=[KB_PATH, EVD_PATH],
        facts=[CompiledFactInput("FACT-001", "Initial fact.", ("KB-000001", "EVD-000001"))],
        derived_summary=DerivedSummaryInput("Initial summary.", ("FACT-001",)),
        next_review_date="2026-12-20",
        now=NOW,
    )

    # Mutate KB version + archive EVD
    kb = transport.read_json(KB_PATH)
    kb["record_version"] = 2
    transport.write_json(KB_PATH, kb)
    evd = transport.read_json(EVD_PATH)
    evd["status"] = "archived"
    transport.write_json(EVD_PATH, evd)

    kb_snapshot = copy.deepcopy(kb)
    evd_snapshot = copy.deepcopy(evd)

    later = datetime(2027, 1, 10, 12, 0, 0, tzinfo=UTC)
    report = wiki.flag_if_stale("WIKI-000030", now=later)

    assert report.is_stale is True
    flag_types = {f.flag_type for f in report.flags}
    assert {"source_version_drift", "source_inactive", "review_overdue"}.issubset(flag_types)

    flagged_page = wiki.get_page("WIKI-000030")
    assert flagged_page["status"] == "stale"
    assert len(flagged_page["review_flags"]) == len(report.flags)
    # Sources remain untouched.
    assert transport.read_json(KB_PATH) == kb_snapshot
    assert transport.read_json(EVD_PATH) == evd_snapshot


def test_conflict_detection_for_disputed_source_and_topic_divergence():
    transport, _, wiki = _setup_services()
    wiki.compile_page(
        wiki_id="WIKI-000040",
        title="Blending A",
        page_type="concept",
        slug="blending-a",
        topic_key="concept:blending-rule",
        applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
        source_paths=[KB_PATH],
        facts=[CompiledFactInput("FACT-001", "Use continuous blending cues.", ("KB-000001",))],
        derived_summary=DerivedSummaryInput("Summary A.", ("FACT-001",)),
        next_review_date="2027-06-01",
        now=NOW,
    )
    wiki.compile_page(
        wiki_id="WIKI-000041",
        title="Blending B",
        page_type="concept",
        slug="blending-b",
        topic_key="concept:blending-rule",
        applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
        source_paths=[EVD_PATH],
        facts=[CompiledFactInput("FACT-001", "Use segmented onset-rime cues first.", ("EVD-000001",))],
        derived_summary=DerivedSummaryInput("Summary B.", ("FACT-001",)),
        next_review_date="2027-06-01",
        now=NOW,
    )

    kb = transport.read_json(KB_PATH)
    kb["validation_status"] = "disputed"
    transport.write_json(KB_PATH, kb)

    report = wiki.flag_conflicts("WIKI-000040", now=NOW)
    assert report.has_conflict is True
    flag_types = {f.flag_type for f in report.flags}
    assert {"source_disputed", "topic_conflict"}.issubset(flag_types)
    assert wiki.get_page("WIKI-000040")["status"] == "conflicted"


def test_source_hash_drift_missing_source_and_flag_merge_recovery():
    transport, _, wiki = _setup_services()
    wiki.compile_page(
        wiki_id="WIKI-000050",
        title="Hash Drift & Missing",
        page_type="lesson",
        slug="hash-drift-and-missing",
        topic_key="lesson:hash-drift",
        applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
        source_paths=[KB_PATH, EVD_PATH],
        facts=[CompiledFactInput("FACT-001", "Original fact.", ("KB-000001", "EVD-000001"))],
        derived_summary=DerivedSummaryInput("Original summary.", ("FACT-001",)),
        next_review_date="2027-06-01",
        now=NOW,
    )

    # Silent content mutation (same record_version) + disputed status on KB; remove EVD
    kb = transport.read_json(KB_PATH)
    kb["statement"] = "Silently edited statement without version bump."
    kb["validation_status"] = "disputed"
    transport.write_json(KB_PATH, kb)
    del transport._files[EVD_PATH]

    stale = wiki.flag_if_stale("WIKI-000050", now=NOW)
    assert {"source_hash_drift", "source_missing"}.issubset({f.flag_type for f in stale.flags})

    # Flagging conflicts afterward must preserve earlier staleness flags
    conflict = wiki.flag_conflicts("WIKI-000050", now=NOW)
    assert conflict.has_conflict is True
    merged_types = {f["flag_type"] for f in wiki.get_page("WIKI-000050")["review_flags"]}
    assert {"source_hash_drift", "source_missing", "source_disputed"}.issubset(merged_types)

    # Incremental re-compile against valid remaining source clears flags and restores active
    recovered = wiki.update_page(
        "WIKI-000050",
        source_paths=[KB_PATH],
        facts=[CompiledFactInput("FACT-001", "Recompiled fact.", ("KB-000001",))],
        derived_summary=DerivedSummaryInput("Recompiled summary.", ("FACT-001",)),
        now=NOW + timedelta(days=1),
    )
    assert recovered.changed is True
    assert wiki.get_page("WIKI-000050")["status"] == "active"
    assert wiki.get_page("WIKI-000050")["review_flags"] == []


def test_topic_key_must_match_page_type_prefix():
    _, _, wiki = _setup_services()
    with pytest.raises(ValueError, match="must start with page_type prefix"):
        wiki.compile_page(
            wiki_id="WIKI-000060",
            title="Mismatched topic key",
            page_type="entity",
            slug="mismatched-topic",
            topic_key="concept:wrong-prefix",
            applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
            source_paths=[KB_PATH],
            facts=[CompiledFactInput("FACT-001", "Fact.", ("KB-000001",))],
            derived_summary=DerivedSummaryInput("Summary.", ("FACT-001",)),
            next_review_date="2027-06-01",
            now=NOW,
        )


def test_publication_auth_and_specialist_staging():
    transport, _, wiki = _setup_services()
    with pytest.raises(PermissionDeniedError, match="not authorized to publish"):
        wiki.compile_page(
            wiki_id="WIKI-000070",
            title="Unauthorized publish",
            page_type="concept",
            slug="unauthorized-publish",
            topic_key="concept:auth-test",
            applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
            source_paths=[KB_PATH],
            facts=[CompiledFactInput("FACT-001", "Fact.", ("KB-000001",))],
            derived_summary=DerivedSummaryInput("Summary.", ("FACT-001",)),
            next_review_date="2027-06-01",
            author_id="agent-customer-intelligence",
            now=NOW,
        )

    staged = wiki.propose_wiki_update(
        proposal_id="CHG-000101",
        target_wiki_id="WIKI-000070",
        proposing_agent="agent-customer-intelligence",
        reason="Propose compiled concept page from verified evidence.",
        existing_information="None",
        proposed_replacement="Draft concept page content",
        now=NOW,
    )
    assert staged.verified is True
    assert staged.path == f"{STAGING_LAYER}/CHG-000101.json"
    assert transport.exists(staged.path)


def test_four_way_assertions_relationships_backlinks_and_supersede():
    _, _, wiki = _setup_services()
    with pytest.raises(ValueError, match="requires derivation_methodology"):
        CompiledFactInput(
            "FACT-002",
            "Hypothesis missing methodology.",
            ("KB-000001",),
            kind="hypothesis",
        ).to_dict()

    wiki.compile_page(
        wiki_id="WIKI-000080",
        title="Blending Assertions v1",
        page_type="concept",
        slug="blending-assertions-v1",
        topic_key="concept:blending-assertions",
        applicable_scope={"domains": ["educational_knowledge"], "agents": ["agent-chief-of-staff"]},
        source_paths=[KB_PATH, EVD_PATH],
        facts=[
            CompiledFactInput("FACT-001", "Observed fact.", ("KB-000001",), kind="source_fact"),
            CompiledFactInput(
                "FACT-002",
                "Explicit blending aids decoding.",
                ("KB-000001", "EVD-000001"),
                kind="derived_conclusion",
                derivation_methodology="Cross-referenced KB and EVD statements.",
            ),
            CompiledFactInput(
                "FACT-003",
                "Visual arrows may reduce cognitive load.",
                ("EVD-000001",),
                kind="hypothesis",
                derivation_methodology="Single-source exploratory hypothesis.",
            ),
            CompiledFactInput(
                "FACT-004",
                "Include blending cues in pilot deck.",
                ("KB-000001", "EVD-000001"),
                kind="recommendation",
                derivation_methodology="Derived from pilot objective alignment.",
            ),
        ],
        derived_summary=DerivedSummaryInput(
            "All 4 assertion types represented cleanly.",
            ("FACT-001", "FACT-002", "FACT-003", "FACT-004"),
        ),
        relationships=[
            RelationshipEdgeInput("related_initiative", "INIT-000001", "initiative"),
            RelationshipEdgeInput("related_product", "PROD-000001", "product"),
        ],
        backlinks=["TASK-000001"],
        next_review_date="2027-06-01",
        now=NOW,
    )

    assert wiki.get_backlinks("INIT-000001") == ["WIKI-000080"]
    assert wiki.get_backlinks("PROD-000001") == ["WIKI-000080"]
    assert wiki.get_backlinks("TASK-000001") == ["WIKI-000080"]

    with pytest.raises(ValueError, match="cannot supersede itself"):
        wiki.supersede_page("WIKI-000080", "WIKI-000080", now=NOW)

    superseded = wiki.supersede_page("WIKI-000080", "WIKI-000081", now=NOW + timedelta(days=5))
    assert superseded.verified is True
    old_page = wiki.get_page("WIKI-000080")
    assert old_page["status"] == "superseded"
    assert old_page["temporal"]["superseded_by"] == "WIKI-000081"
    assert old_page["temporal"]["valid_until"] is not None
    assert wiki.get_backlinks("INIT-000001") == []


def test_revalidation_conflict_escalation_and_get_context_retrieval():
    transport, memory, wiki = _setup_services()
    transport.write_json(MASTER_INDEX_PATH, {"schema_version": "1.0.0"})

    wiki.compile_page(
        wiki_id="WIKI-000090",
        title="Retrieval & Escalation",
        page_type="concept",
        slug="retrieval-and-escalation",
        topic_key="concept:retrieval-escalation",
        applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
        source_paths=[KB_PATH],
        facts=[CompiledFactInput("FACT-001", "Fact A.", ("KB-000001",))],
        derived_summary=DerivedSummaryInput("Summary A.", ("FACT-001",)),
        next_review_date="2027-06-01",
        now=NOW,
    )

    # Clean revalidation succeeds
    reval = wiki.revalidate_page("WIKI-000090", next_review_date="2027-09-01", now=NOW)
    assert reval["revalidated"] is True
    assert wiki.get_page("WIKI-000090")["next_review_date"] == "2027-09-01"

    # Retrieve via existing MemoryService.get_context() — both combined and standalone
    ctx = memory.get_context(
        "agent-product-innovation",
        knowledge_ids=["KB-000001"],
        include_compiled_wiki=True,
    )
    assert len(ctx["knowledge"]) == 1
    assert len(ctx["compiled_wiki"]) == 1
    assert ctx["compiled_wiki"][0]["id"] == "WIKI-000090"
    assert ctx["compiled_wiki"][0]["is_derived_layer"] is True
    assert "authority_notice" in ctx["compiled_wiki"][0]

    # Disputed source: escalate_conflict directly flags page and stages CHG-*
    kb = transport.read_json(KB_PATH)
    kb["validation_status"] = "disputed"
    transport.write_json(KB_PATH, kb)

    escalated = wiki.escalate_conflict("WIKI-000090", proposal_id="CHG-000102", now=NOW)
    assert escalated.verified is True
    assert escalated.path == f"{STAGING_LAYER}/CHG-000102.json"
    assert wiki.get_page("WIKI-000090")["status"] == "conflicted"

    blocked = wiki.revalidate_page("WIKI-000090", next_review_date="2027-12-01", now=NOW)
    assert blocked["revalidated"] is False


def test_bidirectional_link_pages_and_query_knowledge():
    transport, _, wiki = _setup_services()
    kb_snap = transport.read_json(KB_PATH)
    evd_snap = transport.read_json(EVD_PATH)

    wiki.compile_page(
        wiki_id="WIKI-000101",
        title="Parent Persona",
        page_type="entity",
        slug="parent-persona",
        topic_key="entity:parent-persona",
        applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
        source_paths=[KB_PATH],
        source_sections={"KB-000001": "Section 2: Buyer Persona"},
        page_details={"entity_kind": "persona"},
        facts=[
            CompiledFactInput(
                "FACT-001",
                "Parents of ages 4-6 prioritize decodable blending practice.",
                ("KB-000001",),
                original_statement="Parents of 4-6yo learners struggle most with CVC blending.",
            )
        ],
        derived_summary=DerivedSummaryInput("Primary buyer persona.", ("FACT-001",)),
        validation_status="authoritative",
        valid_from="2026-12-01",
        next_review_date="2027-06-01",
        now=NOW,
    )
    wiki.compile_page(
        wiki_id="WIKI-000102",
        title="Reddit Blending Evidence",
        page_type="evidence",
        slug="reddit-blending-evidence",
        topic_key="evidence:reddit-blending",
        applicable_scope={"domains": ["customer_intelligence"], "agents": ["agent-chief-of-staff"]},
        source_paths=[EVD_PATH],
        page_details={"origin": "Reddit", "evidence_status": "captured"},
        facts=[CompiledFactInput("FACT-001", "Child stalls on CVC blending.", ("EVD-000001",))],
        derived_summary=DerivedSummaryInput("Supporting community signal.", ("FACT-001",)),
        validation_status="provisional",
        valid_from="2026-12-10",
        next_review_date="2027-06-01",
        now=NOW,
    )

    assert wiki.get_page("WIKI-000101")["sources"][0]["source_section"] == "Section 2: Buyer Persona"
    assert "original_statement" in wiki.get_page("WIKI-000101")["facts"][0]

    # Bidirectional link updates source relationships and target backlinks
    link_res = wiki.link_pages(
        "WIKI-000101",
        "supports",
        "WIKI-000102",
        "evidence",
        now=NOW,
    )
    assert link_res["backlink_updated"] is True
    assert "WIKI-000101" in wiki.get_page("WIKI-000102")["backlinks"]

    # MEM-02C query_knowledge: exact, entity, graph, keyword, semantic hook, temporal, authority
    assert len(wiki.query_knowledge(wiki_id="WIKI-000101")) == 1
    assert len(wiki.query_knowledge(topic_key="evidence:reddit-blending")) == 1
    graph_hits = wiki.query_knowledge(related_to="WIKI-000101", max_hops=1)
    assert {p["id"] for p in graph_hits} == {"WIKI-000101", "WIKI-000102"}

    kw_hits = wiki.query_knowledge(keyword="blending")
    assert kw_hits[0]["id"] == "WIKI-000101"  # authoritative ranks above provisional

    sem_hits = wiki.query_knowledge(
        keyword="early literacy",
        semantic_scorer=lambda page, _q: 0.9 if page["id"] == "WIKI-000102" else 0.1,
    )
    assert sem_hits[0]["id"] == "WIKI-000102"

    assert [p["id"] for p in wiki.query_knowledge(as_of_date="2026-12-05")] == ["WIKI-000101"]
    assert [p["id"] for p in wiki.query_knowledge(min_validation_status="authoritative")] == [
        "WIKI-000101"
    ]
    assert [p["id"] for p in wiki.query_knowledge(page_types={"evidence"})] == ["WIKI-000102"]

    # Authoritative sources remain untouched
    assert transport.read_json(KB_PATH) == kb_snap
    assert transport.read_json(EVD_PATH) == evd_snap



