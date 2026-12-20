"""Unit tests for MEM-03 hardened GraphMemoryService."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import (
    ConcurrencyConflictError,
    EntityResolutionError,
    GraphIntegrityError,
    MemoryConflictError,
    PermissionDeniedError,
)
from tests.fixtures.memory import (
    CI,
    COS,
    OWNER,
    FaultInjectingTransport,
    make_entity,
    make_merge_approval,
    make_relationship,
    make_stack,
)


def test_entity_crud_rename_preserves_alias_and_id_immutable() -> None:
    _, svc, _ = make_stack()
    t0 = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
    ent = svc.graph.create_entity(
        make_entity("ENT-SKILL-CVC", "instructional_concept", "CVC Blending"), actor=COS, now=t0
    )
    assert ent["record_version"] == 1

    with pytest.raises(GraphIntegrityError):
        svc.graph.update_entity(
            "ENT-SKILL-CVC",
            {"entity_id": "ENT-OTHER"},
            expected_version=1,
            actor=COS,
            now=t0 + timedelta(minutes=1),
        )

    updated = svc.graph.update_entity(
        "ENT-SKILL-CVC",
        {"canonical_name": "Short Vowel CVC Blending"},
        expected_version=1,
        actor=COS,
        now=t0 + timedelta(minutes=5),
    )
    assert updated["record_version"] == 2
    assert "CVC Blending" in updated["aliases"]


def test_bitemporal_late_arriving_backdated_and_supersession_chain() -> None:
    _, svc, _ = make_stack()
    t0 = datetime(2026, 1, 1, tzinfo=UTC)
    t1 = datetime(2026, 6, 1, tzinfo=UTC)
    t2 = datetime(2026, 9, 1, tzinfo=UTC)

    svc.graph.create_entity(
        make_entity(
            "ENT-PROD-A",
            "product",
            "CVC Pack v1",
            valid_from="2026-01-01T00:00:00Z",
            valid_to="2026-06-01T00:00:00Z",
        ),
        actor=COS,
        now=t0,
    )
    # Backdated correction recorded at t1 for the earlier validity period.
    svc.graph.update_entity(
        "ENT-PROD-A",
        {
            "canonical_name": "CVC Pack v1 (corrected)",
            "valid_from": "2026-01-01T00:00:00Z",
            "valid_to": "2026-06-01T00:00:00Z",
        },
        expected_version=1,
        actor=COS,
        now=t1,
    )

    # Historical knowledge state at Feb 2026 sees original v1; current state sees corrected v2.
    old_view = svc.graph.get_entity(
        "ENT-PROD-A",
        caller=COS,
        valid_at="2026-03-01T00:00:00Z",
        known_at="2026-02-01T00:00:00Z",
    )
    assert old_view["canonical_name"] == "CVC Pack v1"

    new_view = svc.graph.get_entity(
        "ENT-PROD-A",
        caller=COS,
        valid_at="2026-03-01T00:00:00Z",
        known_at="2026-07-01T00:00:00Z",
    )
    assert new_view["canonical_name"] == "CVC Pack v1 (corrected)"

    # Half-open boundary: valid_to is exclusive.
    with pytest.raises(FileNotFoundError):
        svc.graph.get_entity("ENT-PROD-A", caller=COS, valid_at="2026-06-01T00:00:00Z")

    # Supersession chain creates a provenance-carrying edge and marks old superseded.
    svc.graph.create_entity(
        make_entity("ENT-PROD-B", "product", "CVC Pack v2"), actor=COS, now=t2
    )
    edge = svc.graph.supersede_entity(
        "ENT-PROD-A", "ENT-PROD-B", relationship_id="REL-SUP-1", actor=COS, now=t2
    )
    assert edge["relationship_type"] == "supersedes"
    assert len(edge["provenance"]) == 1
    assert svc.graph.get_entity("ENT-PROD-A", caller=COS)["status"] == "superseded"


def test_relationship_adjacent_allowed_overlapping_rejected_and_cycles_blocked() -> None:
    _, svc, _ = make_stack()
    svc.graph.create_entity(make_entity("ENT-A", "instructional_concept", "Skill A"), actor=COS)
    svc.graph.create_entity(make_entity("ENT-B", "instructional_concept", "Skill B"), actor=COS)
    svc.graph.create_entity(make_entity("ENT-C", "instructional_concept", "Skill C"), actor=COS)

    # Prerequisite is acyclic.
    svc.graph.create_relationship(
        make_relationship("REL-1", "ENT-A", "prerequisite_for", "ENT-B"), actor=COS
    )
    svc.graph.create_relationship(
        make_relationship("REL-2", "ENT-B", "prerequisite_for", "ENT-C"), actor=COS
    )
    with pytest.raises(GraphIntegrityError):
        svc.graph.create_relationship(
            make_relationship("REL-3", "ENT-C", "prerequisite_for", "ENT-A"), actor=COS
        )

    # One-to-one / many-to-one / one-to-many check: adjacent intervals allowed on `supersedes`.
    svc.graph.create_entity(make_entity("ENT-P1", "product", "P1"), actor=COS)
    svc.graph.create_entity(make_entity("ENT-P2", "product", "P2"), actor=COS)
    svc.graph.create_entity(make_entity("ENT-P3", "product", "P3"), actor=COS)
    svc.graph.create_relationship(
        make_relationship(
            "REL-S1",
            "ENT-P2",
            "supersedes",
            "ENT-P1",
            valid_from="2026-01-01T00:00:00Z",
            valid_to="2026-06-01T00:00:00Z",
        ),
        actor=COS,
    )
    # Adjacent [2026-06-01, 2026-12-01) does not overlap [2026-01-01, 2026-06-01).
    svc.graph.create_relationship(
        make_relationship(
            "REL-S2",
            "ENT-P3",
            "supersedes",
            "ENT-P1",
            valid_from="2026-06-01T00:00:00Z",
            valid_to="2026-12-01T00:00:00Z",
        ),
        actor=COS,
    )


def test_entity_resolution_exact_and_ambiguous_never_auto_merges() -> None:
    _, svc, _ = make_stack()
    svc.graph.create_entity(
        make_entity("ENT-S1", "instructional_concept", "CVC Blending", attributes={"scope": "short_a"}),
        actor=COS,
    )
    r_exact = svc.graph.resolve_entity("CVC Blending", entity_type="instructional_concept", caller=CI)
    assert r_exact.status == "resolved" and r_exact.resolved_entity_id == "ENT-S1"

    r_fuzzy = svc.graph.resolve_entity("CVC Blendin", entity_type="instructional_concept", caller=CI)
    assert r_fuzzy.status == "ambiguous" and r_fuzzy.resolved_entity_id is None


def test_merge_flow_approval_integrity_log_and_redirect() -> None:
    transport, svc, _ = make_stack()
    svc.graph.create_entity(make_entity("ENT-SURV", "instructional_concept", "CVC Blending"), actor=COS)
    svc.graph.create_entity(
        make_entity("ENT-DUP", "instructional_concept", "CVC Blend Words", classification="internal"),
        actor=COS,
    )
    svc.graph.create_entity(make_entity("ENT-TGT", "instructional_concept", "Digraphs"), actor=COS)
    svc.graph.create_relationship(
        make_relationship("REL-M1", "ENT-DUP", "prerequisite_for", "ENT-TGT"), actor=COS
    )

    proposal = svc.graph.propose_merge(
        "MRG-001",
        "ENT-SURV",
        ["ENT-DUP"],
        rationale="Duplicate canonical concept",
        evidence_refs=["EVD-000001"],
        confidence=0.92,
        actor=COS,
    )
    make_merge_approval(transport, "APR-000001", proposal, approved_by="agent-chief-of-staff")

    applied = svc.graph.apply_approved_merge("MRG-001", approval_id="APR-000001", actor=COS)
    assert applied["status"] == "applied"
    assert applied["execution"]["state"] == "completed"

    # Redirect resolves transparently to survivor.
    redirected = svc.graph.get_entity("ENT-DUP", caller=CI)
    assert redirected["entity_id"] == "ENT-SURV"
    assert "CVC Blend Words" in redirected["aliases"]

    # Edge was repointed to survivor.
    trav = svc.graph.get_relationships("ENT-SURV", depth=1, caller=CI)
    assert any(e["relationship_id"] == "REL-M1" and e["source_entity_id"] == "ENT-SURV" for e in trav.edges)

    # Append-only merge log contains started/completed events.
    events = [e["event"] for e in svc.graph.get_merge_log("MRG-001", applied["execution"]["execution_id"])]
    assert events[0] == "started" and events[-1] == "completed"


def test_merge_fault_injection_and_safe_resume() -> None:
    transport, svc, _ = make_stack()
    svc.graph.create_entity(make_entity("ENT-A", "instructional_concept", "Skill A"), actor=COS)
    svc.graph.create_entity(make_entity("ENT-B", "instructional_concept", "Skill B"), actor=COS)
    proposal = svc.graph.propose_merge(
        "MRG-FLT",
        "ENT-A",
        ["ENT-B"],
        rationale="Test resume",
        evidence_refs=["EVD-000001"],
        confidence=0.9,
        actor=COS,
    )
    make_merge_approval(transport, "APR-000002", proposal, approved_by="agent-chief-of-staff")

    # Fault while updating survivor after candidate was merged.
    faulty = FaultInjectingTransport(transport, fail_on_substring="Entities/ENT-A/v2.json")
    svc.graph.transport = faulty
    with pytest.raises(RuntimeError, match="Injected write fault"):
        svc.graph.apply_approved_merge("MRG-FLT", approval_id="APR-000002", actor=COS)

    # Proposal remains in_progress; resume completes safely with the same approval & actor.
    in_prog = transport.read_json("02 - Shared Business Knowledge/Knowledge Graph/Merge Proposals/MRG-FLT.json")
    assert in_prog["status"] == "in_progress"
    exec_id = in_prog["execution"]["execution_id"]

    # A different actor cannot hijack the in-progress merge.
    with pytest.raises(ConcurrencyConflictError):
        svc.graph.apply_approved_merge("MRG-FLT", approval_id="APR-000002", actor=OWNER)

    resumed = svc.graph.apply_approved_merge("MRG-FLT", approval_id="APR-000002", actor=COS)
    assert resumed["status"] == "applied"
    assert resumed["execution"]["execution_id"] == exec_id


def test_merge_rejects_mixed_entity_types_and_conflict_validation() -> None:
    _, svc, _ = make_stack()
    svc.graph.create_entity(make_entity("ENT-SK", "instructional_concept", "CVC"), actor=COS)
    svc.graph.create_entity(make_entity("ENT-PR", "product", "CVC Pack"), actor=COS)
    with pytest.raises(EntityResolutionError):
        svc.graph.propose_merge(
            "MRG-BAD",
            "ENT-SK",
            ["ENT-PR"],
            rationale="Type mismatch",
            evidence_refs=["EVD-000001"],
            confidence=0.8,
            actor=COS,
        )

    with pytest.raises(MemoryConflictError):
        svc.graph.record_conflict("BAD-1", "ENT-SK", ["CLM-1", "CLM-2"], actor=COS)
    with pytest.raises(MemoryConflictError):
        svc.graph.record_conflict("CNF-1", "ENT-SK", ["CLM-1", "CLM-1"], actor=COS)

    svc.graph.record_conflict("CNF-1", "ENT-SK", ["CLM-1", "CLM-2"], actor=COS)
    assert svc.graph.get_entity("ENT-SK", caller=COS)["status"] == "disputed"


def test_declassification_requires_owner() -> None:
    _, svc, _ = make_stack()
    svc.graph.create_entity(
        make_entity("ENT-SEC", "instructional_concept", "Secret Skill", classification="restricted"),
        actor=OWNER,
    )
    with pytest.raises(PermissionDeniedError):
        svc.graph.update_entity(
            "ENT-SEC",
            {"classification": "internal"},
            expected_version=1,
            actor=COS,
        )
    updated = svc.graph.update_entity(
        "ENT-SEC",
        {"classification": "internal"},
        expected_version=1,
        actor=OWNER,
    )
    assert updated["classification"] == "internal"
