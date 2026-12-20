"""Synthetic unit tests for MEM-03 GraphMemoryService."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import (
    ConcurrencyConflictError,
    EntityResolutionError,
    GraphIntegrityError,
    PermissionDeniedError,
    TemporalValidationError,
)
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.graph_memory_service import GraphMemoryService

T0 = datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)
T1 = T0 + timedelta(days=5)
T2 = T0 + timedelta(days=10)
T3 = T0 + timedelta(days=20)


def _entity(
    entity_id: str,
    entity_type: str,
    name: str,
    *,
    classification: str = "internal",
    aliases: list[str] | None = None,
    attributes: dict | None = None,
    valid_from: str | None = None,
    valid_to: str | None = None,
) -> dict:
    return {
        "entity_id": entity_id,
        "entity_type": entity_type,
        "canonical_name": name,
        "aliases": aliases or [],
        "description": f"Synthetic {name}",
        "status": "active",
        "owner": "agent-chief-of-staff",
        "created_by": "agent-chief-of-staff",
        "source_refs": ["KB-000001"],
        "attributes": attributes or {},
        "valid_from": valid_from,
        "valid_to": valid_to,
        "confidence": 0.95,
        "validation_status": "validated",
        "classification": classification,
    }


def _rel(
    rel_id: str,
    src: str,
    rel_type: str,
    tgt: str,
    *,
    classification: str = "internal",
    valid_from: str | None = None,
    valid_to: str | None = None,
) -> dict:
    return {
        "relationship_id": rel_id,
        "source_entity_id": src,
        "relationship_type": rel_type,
        "target_entity_id": tgt,
        "status": "active",
        "source_refs": ["KB-000001"],
        "confidence": 0.9,
        "validation_status": "validated",
        "created_by": "agent-chief-of-staff",
        "classification": classification,
        "valid_from": valid_from,
        "valid_to": valid_to,
    }


def test_entity_id_stability_rename_duplicate_and_unknown_type():
    graph = GraphMemoryService(InMemoryTestDriveTransport())
    graph.create_entity(_entity("ENT-PROD-001", "product", "CVC Starter Pack"), now=T0)

    with pytest.raises(ConcurrencyConflictError):
        graph.create_entity(_entity("ENT-PROD-001", "product", "Duplicate"), now=T0)

    with pytest.raises(GraphIntegrityError, match="entity_type"):
        graph.create_entity(_entity("ENT-BAD-001", "magic_unicorn", "Invalid"), now=T0)

    # Rename keeps canonical ID and preserves old name as alias.
    v2 = graph.update_entity(
        "ENT-PROD-001",
        {"canonical_name": "CVC Blending Starter Pack"},
        expected_version=1,
        now=T1,
    )
    assert v2["entity_id"] == "ENT-PROD-001"
    assert v2["record_version"] == 2
    assert "CVC Starter Pack" in v2["aliases"]

    # Attempting to mutate entity_id is blocked.
    with pytest.raises(GraphIntegrityError, match="immutable"):
        graph.update_entity("ENT-PROD-001", {"entity_id": "ENT-PROD-999"}, expected_version=2)


def test_relationship_dangling_endpoint_type_cardinality_and_cycle_validation():
    graph = GraphMemoryService(InMemoryTestDriveTransport())
    graph.create_entity(_entity("ENT-SKILL-A", "instructional_concept", "Letter Sounds"), now=T0)
    graph.create_entity(_entity("ENT-SKILL-B", "instructional_concept", "CVC Blending"), now=T0)
    graph.create_entity(_entity("ENT-SKILL-C", "instructional_concept", "Digraphs"), now=T0)
    graph.create_entity(_entity("ENT-TASK-1", "task", "Draft Pack"), now=T0)
    graph.create_entity(_entity("ENT-AGENT-1", "agent", "Product Innovation"), now=T0)
    graph.create_entity(_entity("ENT-AGENT-2", "agent", "SEO Agent"), now=T0)

    # Dangling edge rejected.
    with pytest.raises(GraphIntegrityError, match="Dangling edge"):
        graph.create_relationship(
            _rel("REL-DANG", "ENT-SKILL-A", "prerequisite_for", "ENT-MISSING"), now=T0
        )

    # Invalid endpoint type rejected.
    with pytest.raises(GraphIntegrityError, match="does not allow"):
        graph.create_relationship(
            _rel("REL-BADTYPE", "ENT-TASK-1", "prerequisite_for", "ENT-SKILL-A"), now=T0
        )

    # Cycle rejected on non-cyclic prerequisite_for.
    graph.create_relationship(
        _rel("REL-P1", "ENT-SKILL-A", "prerequisite_for", "ENT-SKILL-B"), now=T0
    )
    graph.create_relationship(
        _rel("REL-P2", "ENT-SKILL-B", "prerequisite_for", "ENT-SKILL-C"), now=T0
    )
    with pytest.raises(GraphIntegrityError, match="Cycle prohibited"):
        graph.create_relationship(
            _rel("REL-P3", "ENT-SKILL-C", "prerequisite_for", "ENT-SKILL-A"), now=T0
        )

    # Cardinality many_to_one enforced on assigned_to for overlapping valid time.
    graph.create_relationship(
        _rel("REL-A1", "ENT-TASK-1", "assigned_to", "ENT-AGENT-1"), now=T0
    )
    with pytest.raises(GraphIntegrityError, match="Cardinality violation"):
        graph.create_relationship(
            _rel("REL-A2", "ENT-TASK-1", "assigned_to", "ENT-AGENT-2"), now=T0
        )


def test_bitemporal_valid_time_and_known_at_queries_and_late_arriving_facts():
    graph = GraphMemoryService(InMemoryTestDriveTransport())
    # Recorded at T0, valid from T0.
    graph.create_entity(
        _entity(
            "ENT-PROD-T",
            "product",
            "Pack V1",
            valid_from="2026-12-01T00:00:00Z",
            valid_to=None,
        ),
        now=T0,
    )
    # Inverted interval rejected.
    with pytest.raises(TemporalValidationError):
        graph.create_entity(
            _entity(
                "ENT-PROD-INV",
                "product",
                "Bad Dates",
                valid_from="2026-12-10T00:00:00Z",
                valid_to="2026-12-01T00:00:00Z",
            ),
            now=T0,
        )

    # Late-arriving correction recorded at T2 (Dec 21) but valid from Dec 1.
    graph.update_entity(
        "ENT-PROD-T",
        {"canonical_name": "Pack V1 Corrected", "valid_from": "2026-12-01T00:00:00Z"},
        expected_version=1,
        now=T2,
    )

    # Current state reflects correction.
    assert graph.get_entity("ENT-PROD-T")["canonical_name"] == "Pack V1 Corrected"
    # What system knew as of T1 (before T2 correction) returns original v1.
    as_of_t1 = graph.get_entity("ENT-PROD-T", known_at=T1)
    assert as_of_t1["canonical_name"] == "Pack V1"
    # Full history preserves both versions.
    assert len(graph.get_history("ENT-PROD-T")) == 2


def test_six_stage_entity_resolution_never_auto_merges_fuzzy_matches():
    graph = GraphMemoryService(InMemoryTestDriveTransport())
    graph.create_entity(
        _entity(
            "ENT-PAIN-001",
            "customer_pain",
            "CVC blending difficulty",
            aliases=["stalls when blending CVC words"],
            attributes={"code": "PAIN-BLEND"},
        ),
        now=T0,
    )

    # Stage 1: Exact ID
    r1 = graph.resolve_entity("ENT-PAIN-001")
    assert r1.status == "resolved" and r1.resolved_entity_id == "ENT-PAIN-001"
    assert r1.candidates[0].stage == "exact_id"

    # Stage 2: Exact normalized alias
    r2 = graph.resolve_entity("Stalls When Blending CVC Words", entity_type="customer_pain")
    assert r2.status == "resolved" and r2.candidates[0].stage == "exact_alias_or_name"

    # Stage 3: Deterministic attributes
    r3 = graph.resolve_entity("unmatched label", attributes={"code": "PAIN-BLEND"})
    assert r3.status == "resolved" and r3.candidates[0].stage == "deterministic_attributes"

    # Stage 4-5: Similarity match returns ambiguous (NEVER auto-resolved).
    r4 = graph.resolve_entity("CVC blending difficulties")
    assert r4.status == "ambiguous"
    assert r4.resolved_entity_id is None
    assert r4.candidates[0].exact_match is False


def test_merge_proposal_supersession_and_conflict_handling():
    transport = InMemoryTestDriveTransport()
    graph = GraphMemoryService(transport)
    graph.create_entity(_entity("ENT-P-OLD", "product", "Old Pack"), now=T0)
    graph.create_entity(_entity("ENT-P-NEW", "product", "New Pack"), now=T0)
    graph.create_entity(_entity("ENT-SKILL-1", "instructional_concept", "Short A"), now=T0)
    graph.create_relationship(
        _rel("REL-T1", "ENT-P-OLD", "teaches", "ENT-SKILL-1"), now=T0
    )

    # Unapproved merge cannot be applied.
    prop = graph.propose_merge(
        "MRG-001",
        "ENT-P-NEW",
        ["ENT-P-OLD"],
        rationale="Duplicate product entry",
        evidence_refs=["EVD-000001"],
        confidence=0.92,
        now=T1,
    )
    assert prop["impact_analysis"]["affected_relationship_count"] == 1
    with pytest.raises(EntityResolutionError, match="approved"):
        graph.apply_approved_merge("MRG-001", reviewer="agent-chief-of-staff", now=T2)

    # Approve and apply merge.
    prop["status"] = "approved"
    transport.write_json(graph._merge_path("MRG-001"), prop)
    applied = graph.apply_approved_merge("MRG-001", reviewer="owner", now=T2)
    assert applied["status"] == "applied"

    surviving = graph.get_entity("ENT-P-NEW")
    assert "Old Pack" in surviving["aliases"]
    assert "ENT-P-OLD" in surviving["redirect_from"]
    # Old ID redirects cleanly to surviving ID.
    assert graph.get_entity("ENT-P-OLD")["entity_id"] == "ENT-P-NEW"
    # Relationship re-pointed to surviving entity.
    trav = graph.get_relationships("ENT-P-NEW", direction="out", depth=1)
    assert trav.edges[0]["source_entity_id"] == "ENT-P-NEW"

    # Supersession preserves old version & adds supersedes edge.
    graph.create_entity(_entity("ENT-DEC-1", "decision", "Dec V1"), now=T0)
    graph.create_entity(_entity("ENT-DEC-2", "decision", "Dec V2"), now=T1)
    sup = graph.supersede_entity(
        "ENT-DEC-1", "ENT-DEC-2", relationship_id="REL-SUP-1", now=T2
    )
    assert sup["relationship_type"] == "supersedes"
    assert graph.get_entity("ENT-DEC-1", follow_redirects=False)["status"] == "superseded"

    # Conflict marks target disputed.
    graph.record_conflict("CNF-001", "ENT-SKILL-1", ["CLM-A", "CLM-B"], summary="Scope dispute")
    assert graph.get_entity("ENT-SKILL-1")["status"] == "disputed"


def test_traversal_enforces_permissions_at_every_hop_with_zero_leakage():
    graph = GraphMemoryService(InMemoryTestDriveTransport())
    graph.create_entity(_entity("ENT-PUB", "product", "Public Pack", classification="internal"), now=T0)
    graph.create_entity(
        _entity("ENT-SEC", "decision", "Secret Strategy", classification="owner_only"), now=T0
    )
    graph.create_relationship(_rel("REL-LEAK", "ENT-PUB", "related_to", "ENT-SEC"), now=T0)

    # Specialist sees only public node and zero edges to owner_only node.
    trav_spec = graph.get_relationships(
        "ENT-PUB", depth=2, agent_id="agent-product-innovation"
    )
    assert [n["entity_id"] for n in trav_spec.nodes] == ["ENT-PUB"]
    assert trav_spec.edges == ()

    # Owner sees both nodes and edge.
    trav_owner = graph.get_relationships("ENT-PUB", depth=2, agent_id="owner")
    assert {n["entity_id"] for n in trav_owner.nodes} == {"ENT-PUB", "ENT-SEC"}
    assert len(trav_owner.edges) == 1

    # Direct access by specialist denied.
    with pytest.raises(PermissionDeniedError):
        graph.get_entity("ENT-SEC", agent_id="agent-product-innovation")


def test_non_overlapping_temporal_cardinality_and_valid_at_and_superseded_filtering():
    graph = GraphMemoryService(InMemoryTestDriveTransport())
    graph.create_entity(_entity("ENT-TASK-T", "task", "Task T"), now=T0)
    graph.create_entity(_entity("ENT-AG-1", "agent", "Agent 1"), now=T0)
    graph.create_entity(_entity("ENT-AG-2", "agent", "Agent 2"), now=T0)

    # Half-open [Dec 1, Dec 10) and [Dec 10, None) do NOT overlap -> allowed for many_to_one.
    graph.create_relationship(
        _rel(
            "REL-SPAN-1",
            "ENT-TASK-T",
            "assigned_to",
            "ENT-AG-1",
            valid_from="2026-12-01T00:00:00Z",
            valid_to="2026-12-10T00:00:00Z",
        ),
        now=T0,
    )
    graph.create_relationship(
        _rel(
            "REL-SPAN-2",
            "ENT-TASK-T",
            "assigned_to",
            "ENT-AG-2",
            valid_from="2026-12-10T00:00:00Z",
            valid_to=None,
        ),
        now=T1,
    )

    # valid_at Dec 5 returns Agent 1; valid_at Dec 12 returns Agent 2.
    t_dec5 = graph.get_relationships(
        "ENT-TASK-T", direction="out", valid_at="2026-12-05T00:00:00Z"
    )
    assert [e["target_entity_id"] for e in t_dec5.edges] == ["ENT-AG-1"]
    t_dec12 = graph.get_relationships(
        "ENT-TASK-T", direction="out", valid_at="2026-12-12T00:00:00Z"
    )
    assert [e["target_entity_id"] for e in t_dec12.edges] == ["ENT-AG-2"]

    # Superseded entities are excluded from default traversal but included when requested.
    graph.create_entity(_entity("ENT-D-OLD", "decision", "Old Dec"), now=T0)
    graph.create_entity(_entity("ENT-D-NEW", "decision", "New Dec"), now=T1)
    graph.supersede_entity("ENT-D-OLD", "ENT-D-NEW", relationship_id="REL-SUP-X", now=T2)

    default_trav = graph.get_relationships("ENT-D-NEW", direction="out", depth=1)
    assert default_trav.edges == ()
    review_trav = graph.get_relationships(
        "ENT-D-NEW", direction="out", depth=1, include_review_items=True
    )
    assert [e["relationship_id"] for e in review_trav.edges] == ["REL-SUP-X"]


def test_merge_reviewer_auth_conflict_validation_and_scope_resolution():
    from core.exceptions import MemoryConflictError

    transport = InMemoryTestDriveTransport()
    graph = GraphMemoryService(transport)
    graph.create_entity(
        _entity("ENT-SC-1", "product", "Phonics Pack", attributes={"scope": "k2"}), now=T0
    )
    graph.create_entity(
        _entity("ENT-SC-2", "product", "Phonics Pack", attributes={"scope": "preschool"}), now=T0
    )
    res_k2 = graph.resolve_entity("Phonics Pack", entity_type="product", scope="k2")
    assert res_k2.status == "resolved"
    assert res_k2.resolved_entity_id == "ENT-SC-1"

    prop = graph.propose_merge(
        "MRG-AUTH",
        "ENT-SC-1",
        ["ENT-SC-2"],
        rationale="Duplicate",
        evidence_refs=["KB-000001"],
        confidence=0.9,
        now=T1,
    )
    prop["status"] = "approved"
    transport.write_json(graph._merge_path("MRG-AUTH"), prop)
    with pytest.raises(PermissionDeniedError, match="not authorized"):
        graph.apply_approved_merge("MRG-AUTH", reviewer="agent-seo-marketplace", now=T2)

    with pytest.raises(MemoryConflictError, match="CNF-"):
        graph.record_conflict("BAD-1", "ENT-SC-1", ["CLM-1", "CLM-2"])
    with pytest.raises(MemoryConflictError, match="2 distinct"):
        graph.record_conflict("CNF-1", "ENT-SC-1", ["CLM-1", "CLM-1"])


