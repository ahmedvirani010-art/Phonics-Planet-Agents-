"""Retrieval contract that replaced the pre-SYS-02 context API, including KB preservation."""

from __future__ import annotations

import json
from typing import Any

import pytest

from services.knowledge_wiki_service import SourceDocumentInput
from services.memory_service import MemoryService, RetrievalRequest
from services.retrieval_service import HybridRetrievalService
from tests.fixtures.memory import (
    CI,
    COS,
    OWNER,
    make_entity,
    make_relationship,
    make_stack,
    prov,
    seed_source,
)

KB_DIR = "02 - Shared Business Knowledge"
from tests.fixtures.records import open_task


def _kb(kid: str, **extra: Any) -> dict[str, Any]:
    return {
        "id": kid,
        "status": "active",
        "validation_status": "validated",
        "classification": "internal",
        **extra,
    }


def _seeded() -> tuple[MemoryService, str]:
    transport, svc, _ = make_stack(with_cache=False)
    transport.write_json(
        "03 - Active Initiatives/INIT-000001.json",
        {"id": "INIT-000001", "status": "researching", "validation_status": "validated"},
    )
    for path, record in open_task("agent-customer-intelligence").items():
        transport.write_json(path, record)
    transport.write_json(f"{KB_DIR}/KB-000001.json", _kb("KB-000001"))
    transport.write_json(f"{KB_DIR}/KB-000002.json", _kb("KB-000002", status="disputed"))
    unclassified = _kb("KB-000003")
    del unclassified["classification"]
    transport.write_json(f"{KB_DIR}/KB-000003.json", unclassified)

    loc = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    seed_source(transport, "EVD-000001", loc)
    compiled = svc.wiki.compile_sources(
        [
            SourceDocumentInput(
                source_record_id="EVD-000001",
                drive_locator=loc,
                page_type="concept",
                title="CVC Blending Guide",
                summary="Blending short vowels.",
                scope="K-1",
                claims=[prov("CLM-1", "EVD-000001", loc)],
            )
        ],
        actor=COS,
    )
    page_id = compiled.proposed_page_ids[0]
    svc.wiki.publish_proposed_page(page_id, 1, actor=COS)

    svc.graph.create_entity(make_entity("ENT-CVC", "instructional_concept", "CVC"), actor=COS)
    svc.graph.create_entity(make_entity("ENT-DIG", "instructional_concept", "Digraphs"), actor=COS)
    svc.graph.create_relationship(
        make_relationship("REL-CVC-DIG", "ENT-CVC", "prerequisite_for", "ENT-DIG"), actor=COS
    )
    return svc, page_id


@pytest.mark.parametrize("include_review", [False, True])
@pytest.mark.parametrize("caller", [OWNER, CI])
def test_requested_records_are_returned(caller: Any, include_review: bool) -> None:
    svc, page_id = _seeded()
    response = svc.retrieve_context(
        RetrievalRequest(
            initiative_id="INIT-000001",
            knowledge_ids=["KB-000001", "KB-000002", "KB-000003", page_id],
            entity_ids=["ENT-CVC"],
            include_review_items=include_review,
        ),
        caller=caller,
    )
    expected = {"INIT-000001", "KB-000001", page_id, "ENT-CVC", "ENT-DIG", "REL-CVC-DIG"}
    if include_review:
        expected.add("KB-000002")
    # KB-000003 is unclassified and must stay denied.
    assert {item.record_id for item in response.items} == expected


@pytest.mark.parametrize("phase_mode", ["context", "hybrid"])
def test_retrieval_leaves_stored_records_unchanged(phase_mode: str) -> None:
    svc, _ = _seeded()
    before = {p: svc.transport.read_json(p) for p in svc.transport.list_paths(f"{KB_DIR}/")}
    request = RetrievalRequest(knowledge_ids=["KB-000001"])
    if phase_mode == "context":
        ids = [i.record_id for i in svc.retrieve_context(request, caller=OWNER).items]
    else:
        ids = [
            r.record_id
            for r in HybridRetrievalService(svc).retrieve(request, caller=OWNER).results
        ]
    assert "KB-000001" in ids
    after = {p: svc.transport.read_json(p) for p in svc.transport.list_paths(f"{KB_DIR}/")}
    assert json.dumps(after, sort_keys=True) == json.dumps(before, sort_keys=True)


@pytest.mark.parametrize("caller", [OWNER, CI])
def test_hybrid_denies_unclassified_and_disputed_records(caller: Any) -> None:
    svc, _ = _seeded()
    request = RetrievalRequest(knowledge_ids=["KB-000001", "KB-000002", "KB-000003"])
    results = HybridRetrievalService(svc).retrieve(request, caller=caller).results
    assert {r.record_id for r in results} == {"KB-000001"}
