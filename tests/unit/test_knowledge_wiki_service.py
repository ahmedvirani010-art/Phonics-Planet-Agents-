"""Unit tests for MEM-02 hardened KnowledgeWikiService."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from core.exceptions import MemoryConflictError, PermissionDeniedError
from services.knowledge_wiki_service import KnowledgeWikiService, SourceDocumentInput
from services.memory_authz import MemoryAuthorizer
from tests.fixtures.memory import AUTH, CI, COS, OWNER, make_stack, prov, seed_source


def _doc(
    source_id: str,
    locator: str,
    *,
    page_type: str = "concept",
    title: str = "CVC Blending",
    summary: str = "Short vowel blending summary.",
    claims: list[dict] | None = None,
    classification: str | None = None,
    forward_links: list[str] | None = None,
    additional_sources: list[dict] | None = None,
    has_conflict: bool = False,
) -> SourceDocumentInput:
    return SourceDocumentInput(
        source_record_id=source_id,
        drive_locator=locator,
        page_type=page_type,
        title=title,
        summary=summary,
        scope="K-1 phonics",
        claims=(
            claims
            if claims is not None
            else [prov("CLM-1", source_id, locator, claim_text="CVC uses short vowels.")]
        ),
        classification=classification,
        forward_links=forward_links or [],
        additional_sources=additional_sources or [],
        has_conflict=has_conflict,
    )


def test_compile_stages_by_default_and_never_exposes_unpublished_page() -> None:
    transport, svc, _ = make_stack()
    loc = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    seed_source(transport, "EVD-000001", loc, classification="internal")

    report = svc.wiki.compile_sources([_doc("EVD-000001", loc)], actor=COS, run_id="RUN-1")
    assert report.status == "completed"
    assert report.created_page_ids == ()
    assert len(report.proposed_page_ids) == 1
    page_id = report.proposed_page_ids[0]

    # Unpublished proposal is never reachable via get or search.
    with pytest.raises(FileNotFoundError):
        svc.wiki.get_knowledge_page(page_id, caller=OWNER)
    assert svc.wiki.search_knowledge("blending", caller=OWNER) == []

    # Publish via authorized actor (CoS for internal).
    page = svc.wiki.publish_proposed_page(page_id, 1, actor=COS)
    assert page["status"] == "active"
    assert page["published_by"] == "agent-chief-of-staff"
    assert svc.wiki.get_knowledge_page(page_id, caller=CI)["id"] == page_id
    assert len(svc.wiki.search_knowledge("blending", caller=CI)) == 1


def test_auto_publish_denied_without_owner_approved_policy() -> None:
    transport, svc, _ = make_stack()
    loc = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    seed_source(transport, "EVD-000001", loc, classification="internal")
    with pytest.raises(PermissionDeniedError):
        svc.wiki.compile_sources([_doc("EVD-000001", loc)], actor=COS, auto_publish=True)


def test_auto_publish_allowed_only_when_policy_approved_and_internal() -> None:
    transport, _, _ = make_stack()
    loc = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    seed_source(transport, "EVD-000001", loc, classification="internal")
    wiki = KnowledgeWikiService(
        transport,
        authorizer=MemoryAuthorizer(authenticator=AUTH),
        auto_publish_policy_approved=True,
    )
    report = wiki.compile_sources([_doc("EVD-000001", loc)], actor=COS, auto_publish=True)
    assert len(report.created_page_ids) == 1


def test_compile_is_idempotent_and_rejects_unreviewed_inferred_claims() -> None:
    transport, svc, _ = make_stack()
    loc = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    seed_source(transport, "EVD-000001", loc, classification="internal")

    doc = _doc("EVD-000001", loc)
    r1 = svc.wiki.compile_sources([doc], actor=COS, run_id="RUN-1")
    r2 = svc.wiki.compile_sources([doc], actor=COS, run_id="RUN-2")
    assert r1.proposed_page_ids == r2.unchanged_page_ids

    inferred = _doc(
        "EVD-000001",
        loc,
        claims=[
            prov(
                "CLM-INF-1",
                "EVD-000001",
                loc,
                derivation_type="inferred",
                validation_status="validated",
            )
        ],
    )
    r3 = svc.wiki.compile_sources([inferred], actor=COS, run_id="RUN-3")
    assert len(r3.rejected_sources) == 1
    assert "reviewer" in r3.rejected_sources[0]["reason"]


def test_multi_source_inherits_most_restrictive_and_requires_owner_to_publish() -> None:
    transport, svc, _ = make_stack()
    loc1 = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    loc2 = "08 - Research and Evidence/Raw Research/EVD-000002.json"
    seed_source(transport, "EVD-000001", loc1, classification="internal")
    seed_source(transport, "EVD-000002", loc2, classification="restricted")

    doc = _doc(
        "EVD-000001",
        loc1,
        additional_sources=[{"source_record_id": "EVD-000002", "drive_locator": loc2}],
    )
    report = svc.wiki.compile_sources([doc], actor=OWNER, run_id="RUN-M")
    page_id = report.proposed_page_ids[0]

    # CoS cannot publish restricted pages; Owner can.
    with pytest.raises(PermissionDeniedError):
        svc.wiki.publish_proposed_page(page_id, 1, actor=COS)
    page = svc.wiki.publish_proposed_page(page_id, 1, actor=OWNER)
    assert page["classification"] == "restricted"

    # CI cannot see it; CoS (restricted clearance) can.
    with pytest.raises(FileNotFoundError):
        svc.wiki.get_knowledge_page(page_id, caller=CI)
    assert svc.wiki.get_knowledge_page(page_id, caller=COS)["id"] == page_id


def test_source_update_marks_existing_page_stale_and_blocks_stale_publish() -> None:
    transport, svc, _ = make_stack()
    loc = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    seed_source(transport, "EVD-000001", loc, classification="internal", statement="v1")

    r1 = svc.wiki.compile_sources([_doc("EVD-000001", loc)], actor=COS, run_id="RUN-1")
    page_id = r1.proposed_page_ids[0]
    svc.wiki.publish_proposed_page(page_id, 1, actor=COS)

    # Source changes after compilation -> recompilation stages v2 and marks v1 stale.
    seed_source(transport, "EVD-000001", loc, classification="internal", statement="v2")
    r2 = svc.wiki.compile_sources([_doc("EVD-000001", loc)], actor=COS, run_id="RUN-2")
    assert page_id in r2.stale_page_ids
    assert page_id in r2.proposed_page_ids
    assert svc.wiki.get_knowledge_page(page_id, caller=COS)["status"] == "stale"

    # Modify source again before publishing v2 -> publish refuses due to staleness.
    seed_source(transport, "EVD-000001", loc, classification="internal", statement="v3")
    with pytest.raises(MemoryConflictError):
        svc.wiki.publish_proposed_page(page_id, 2, actor=COS)


def test_disputed_proposal_cannot_be_published_and_missing_source_marks_stale() -> None:
    transport, svc, _ = make_stack()
    loc = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    seed_source(transport, "EVD-000001", loc, classification="internal")

    r1 = svc.wiki.compile_sources(
        [_doc("EVD-000001", loc, has_conflict=True)], actor=COS, run_id="RUN-C"
    )
    page_id = r1.proposed_page_ids[0]
    with pytest.raises(MemoryConflictError):
        svc.wiki.publish_proposed_page(page_id, 1, actor=COS)

    loc2 = "08 - Research and Evidence/Raw Research/EVD-000002.json"
    seed_source(transport, "EVD-000002", loc2, classification="internal")
    r2 = svc.wiki.compile_sources([_doc("EVD-000002", loc2)], actor=COS, run_id="RUN-2")
    pid2 = r2.proposed_page_ids[0]
    svc.wiki.publish_proposed_page(pid2, 1, actor=COS)

    stale = svc.wiki.mark_missing_sources_stale(set(), actor=COS, now=datetime.now(UTC))
    assert pid2 in stale
    assert svc.wiki.get_knowledge_page(pid2, caller=COS)["status"] == "stale"


def test_backlinks_and_integrity_audit() -> None:
    transport, svc, _ = make_stack()
    loc1 = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    loc2 = "08 - Research and Evidence/Raw Research/EVD-000002.json"
    seed_source(transport, "EVD-000001", loc1)
    seed_source(transport, "EVD-000002", loc2)

    pid2 = svc.wiki.build_page_id("concept", "EVD-000002")
    r = svc.wiki.compile_sources(
        [
            _doc("EVD-000001", loc1, forward_links=[pid2, "PAGE-CON-MISSING"]),
            _doc("EVD-000002", loc2),
        ],
        actor=COS,
        run_id="RUN-L",
    )
    for pid in r.proposed_page_ids:
        svc.wiki.publish_proposed_page(pid, 1, actor=COS)

    pid1 = svc.wiki.build_page_id("concept", "EVD-000001")
    assert pid1 in svc.wiki.get_knowledge_page(pid2, caller=COS)["backlinks"]
    audit = svc.wiki.audit_wiki_integrity()
    assert audit.broken_links == ({"page_id": pid1, "target_id": "PAGE-CON-MISSING"},)
    assert audit.unsupported_claims == ()
