"""Integration tests for unified retrieval, classification-aware cache, and derived backup/restore."""

from __future__ import annotations

import pytest

from core.exceptions import PermissionDeniedError
from services.knowledge_wiki_service import SourceDocumentInput
from services.memory_backup import restore_snapshot, snapshot_prefixes
from services.memory_service import RetrievalRequest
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
from tests.fixtures.records import open_task


def test_unified_retrieval_across_wiki_graph_episodic_initiative_and_kb() -> None:
    transport, svc, cache = make_stack(with_cache=True)
    assert cache is not None

    # Seed initiative, task, episodic memory, legacy KB, source -> wiki, and graph.
    transport.write_json(
        "03 - Active Initiatives/INIT-000001.json",
        {"id": "INIT-000001", "status": "researching", "validation_status": "validated"},
    )
    transport.write_json(
        "03 - Active Initiatives/TASK-000001.json",
        {**next(iter(open_task("agent-customer-intelligence", "EP-000001").values())), "validation_status": "validated"},
    )
    transport.write_json(
        "04 - Episodic Memory/EP-000001.json",
        {
            "id": "EP-000001",
            "initiative_id": "INIT-000001",
            "task_id": "TASK-000001",
            "status": "active",
            "validation_status": "validated",
            "classification": "internal",
        },
    )
    transport.write_json(
        "02 - Shared Business Knowledge/KB-000001.json",
        {
            "id": "KB-000001",
            "status": "active",
            "validation_status": "validated",
            "classification": "internal",
        },
    )

    loc = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    seed_source(transport, "EVD-000001", loc, classification="internal")
    r = svc.wiki.compile_sources(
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
    svc.wiki.publish_proposed_page(r.proposed_page_ids[0], 1, actor=COS)

    svc.graph.create_entity(make_entity("ENT-CVC", "instructional_concept", "CVC"), actor=COS)
    svc.graph.create_entity(make_entity("ENT-DIG", "instructional_concept", "Digraphs"), actor=COS)
    svc.graph.create_relationship(
        make_relationship("REL-CVC-DIG", "ENT-CVC", "prerequisite_for", "ENT-DIG"), actor=COS
    )

    req = RetrievalRequest(
        query="blending",
        initiative_id="INIT-000001",
        task_id="TASK-000001",
        knowledge_ids=["KB-000001"],
        entity_ids=["ENT-CVC"],
    )
    resp1 = svc.retrieve_context(req, caller=CI)
    assert resp1.cache_hit is False
    layers = {item.layer for item in resp1.items}
    assert layers == {
        "initiative",
        "task",
        "episodic",
        "knowledge",
        "wiki",
        "graph_entity",
        "graph_relationship",
    }

    # Repeated identical call hits cache for same principal.
    resp2 = svc.retrieve_context(req, caller=CI)
    assert resp2.cache_hit is True

    # Different principal does NOT reuse CI's cache entry.
    resp_cos = svc.retrieve_context(req, caller=COS)
    assert resp_cos.cache_hit is False

    # Graph mutation invalidates the cache.
    svc.graph.update_entity("ENT-CVC", {"description": "Updated"}, expected_version=1, actor=COS)
    resp3 = svc.retrieve_context(req, caller=CI)
    assert resp3.cache_hit is False


def test_cache_never_stores_owner_only_responses() -> None:
    _, svc, cache = make_stack(with_cache=True)
    assert cache is not None
    svc.graph.create_entity(
        make_entity("ENT-OO", "instructional_concept", "Owner Only", classification="owner_only"),
        actor=OWNER,
    )
    req = RetrievalRequest(entity_ids=["ENT-OO"])
    r1 = svc.retrieve_context(req, caller=OWNER)
    r2 = svc.retrieve_context(req, caller=OWNER)
    assert len(r1.items) == 1
    assert r1.cache_hit is False
    assert r2.cache_hit is False


def test_derived_snapshot_and_restore_refuses_protected_layers() -> None:
    transport, svc, _ = make_stack()
    with pytest.raises(PermissionDeniedError):
        snapshot_prefixes(transport, ["01 - Business Constitution"])

    svc.graph.create_entity(make_entity("ENT-1", "instructional_concept", "Skill 1"), actor=COS)
    snap = snapshot_prefixes(transport)

    svc.graph.create_entity(make_entity("ENT-2", "instructional_concept", "Skill 2"), actor=COS)
    assert transport.exists("02 - Shared Business Knowledge/Knowledge Graph/Entities/ENT-2/v1.json")

    stats = restore_snapshot(transport, snap, actor=OWNER, authorizer=svc.authz)
    assert stats["deleted"] >= 1
    assert not transport.exists("02 - Shared Business Knowledge/Knowledge Graph/Entities/ENT-2/v1.json")
    assert transport.exists("02 - Shared Business Knowledge/Knowledge Graph/Entities/ENT-1/v1.json")
