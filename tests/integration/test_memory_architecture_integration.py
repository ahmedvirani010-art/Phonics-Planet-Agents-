"""Integration tests for unified MemoryService across MEM-02 wiki and MEM-03 graph."""

from __future__ import annotations

from datetime import UTC, datetime

from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.knowledge_wiki_service import SourceDocumentInput
from services.memory_service import MemoryService

NOW = datetime(2026, 12, 20, 12, 0, 0, tzinfo=UTC)


def test_memory_service_backward_compatible_and_scoped_graph_context():
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "project": "Phonics Planet OS",
            }
        }
    )
    mem = MemoryService(transport)

    # Legacy call shape still works identically.
    legacy = mem.get_context("agent-product-innovation")
    assert set(legacy.keys()) == {"master_index_version", "agent_id", "initiative", "knowledge"}

    # Seed entities & relationship.
    mem.graph.create_entity(
        {
            "entity_id": "ENT-PROD-010",
            "entity_type": "product",
            "canonical_name": "Blending Fluency Pack",
            "aliases": [],
            "description": "CVC blending pack",
            "status": "active",
            "owner": "agent-chief-of-staff",
            "created_by": "agent-chief-of-staff",
            "source_refs": ["KB-000001"],
            "confidence": 0.9,
            "validation_status": "validated",
            "classification": "internal",
        },
        now=NOW,
    )
    mem.graph.create_entity(
        {
            "entity_id": "ENT-SKILL-010",
            "entity_type": "instructional_concept",
            "canonical_name": "CVC Blending",
            "aliases": [],
            "description": "Blending consonant-vowel-consonant words",
            "status": "active",
            "owner": "agent-chief-of-staff",
            "created_by": "agent-chief-of-staff",
            "source_refs": ["KB-000001"],
            "confidence": 0.95,
            "validation_status": "validated",
            "classification": "internal",
        },
        now=NOW,
    )
    mem.graph.create_relationship(
        {
            "relationship_id": "REL-010",
            "source_entity_id": "ENT-PROD-010",
            "relationship_type": "teaches",
            "target_entity_id": "ENT-SKILL-010",
            "status": "active",
            "source_refs": ["KB-000001"],
            "confidence": 0.9,
            "validation_status": "validated",
            "created_by": "agent-chief-of-staff",
            "classification": "internal",
        },
        now=NOW,
    )

    # Extended context call returns graph neighborhood scoped to requested entity.
    ctx = mem.get_context(
        "agent-product-innovation",
        task_id="TASK-000001",
        entity_ids=["ENT-PROD-010"],
        depth=1,
    )
    assert ctx["task_id"] == "TASK-000001"
    assert {e["entity_id"] for e in ctx["entities"]} == {"ENT-PROD-010", "ENT-SKILL-010"}
    assert [r["relationship_id"] for r in ctx["relationships"]] == ["REL-010"]

    # Wiki compilation + retrieval via MemoryService wrapper.
    mem.wiki.compile_sources(
        [
            SourceDocumentInput(
                source_record_id="KB-000001",
                drive_locator="02 - Shared Business Knowledge/KB-000001.json",
                page_type="concept",
                title="CVC Blending Concept",
                summary="CVC blending connects letter-sound knowledge to reading words.",
                scope="early-literacy",
                source_payload={"statement": "CVC blending"},
                claims=[
                    {
                        "claim_id": "CLM-010",
                        "claim_text": "CVC blending connects sounds to words.",
                        "source_record_id": "KB-000001",
                        "drive_locator": "02 - Shared Business Knowledge/KB-000001.json",
                        "derivation_type": "verbatim",
                        "validation_status": "validated",
                        "confidence": 0.95,
                        "recorded_at": "2026-12-20T12:00:00Z",
                    }
                ],
                entity_refs=["ENT-SKILL-010"],
            )
        ],
        run_id="RUN-INT-1",
        now=NOW,
    )
    hits = mem.search_knowledge("blending", agent_id="agent-product-innovation")
    assert len(hits) == 1
    assert hits[0]["entity_refs"] == ["ENT-SKILL-010"]

    # Restricted wiki page must not leak via MemoryService.get_context(knowledge_ids=...).
    mem.wiki.compile_sources(
        [
            SourceDocumentInput(
                source_record_id="DEC-000099",
                drive_locator="05 - Decisions and Approvals/DEC-000099.json",
                page_type="decision",
                title="Restricted Pricing Decision",
                summary="Owner-only pricing strategy.",
                scope="pricing",
                source_payload={"decision": "restricted"},
                claims=[
                    {
                        "claim_id": "CLM-099",
                        "claim_text": "Restricted pricing note.",
                        "source_record_id": "DEC-000099",
                        "drive_locator": "05 - Decisions and Approvals/DEC-000099.json",
                        "derivation_type": "verbatim",
                        "validation_status": "validated",
                        "confidence": 1.0,
                        "recorded_at": "2026-12-20T12:00:00Z",
                    }
                ],
                classification="owner_only",
            )
        ],
        run_id="RUN-INT-2",
        agent_id="owner",
        now=NOW,
    )
    spec_ctx = mem.get_context(
        "agent-product-innovation", knowledge_ids=["PAGE-DEC-DEC-000099"]
    )
    assert spec_ctx["knowledge"] == []
    owner_ctx = mem.get_context("owner", knowledge_ids=["PAGE-DEC-DEC-000099"])
    assert len(owner_ctx["knowledge"]) == 1

    # Disputed/expired legacy KB records excluded by default unless include_review_items=True.
    transport.write_json(
        "02 - Shared Business Knowledge/KB-000077.json",
        {
            "id": "KB-000077",
            "status": "disputed",
            "validation_status": "disputed",
            "statement": "Disputed claim",
        },
    )
    default_kb = mem.get_context("agent-chief-of-staff", knowledge_ids=["KB-000077"])
    assert default_kb["knowledge"] == []
    review_kb = mem.get_context(
        "agent-chief-of-staff",
        knowledge_ids=["KB-000077"],
        include_review_items=True,
    )
    assert len(review_kb["knowledge"]) == 1


