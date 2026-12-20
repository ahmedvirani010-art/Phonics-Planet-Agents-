"""Adversarial security tests for MEM-01..MEM-03 memory architecture."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import (
    ApprovalError,
    ConcurrencyConflictError,
    GovernanceViolationError,
    GraphIntegrityError,
    PermissionDeniedError,
)
from core.identity import ActorPrincipal
from services.knowledge_wiki_service import SourceDocumentInput
from services.memory_service import RetrievalRequest
from tests.fixtures.memory import (
    AUTH,
    CI,
    COS,
    OWNER,
    make_entity,
    make_merge_approval,
    make_relationship,
    make_stack,
    prov,
    seed_source,
)


def test_unclassified_legacy_kb_record_fails_closed() -> None:
    transport, svc, _ = make_stack()
    transport.write_json(
        "02 - Shared Business Knowledge/KB-999999.json",
        {
            "id": "KB-999999",
            "status": "active",
            "validation_status": "validated",
            "statement": "Missing classification must never be readable.",
        },
    )
    ctx = svc.get_context(OWNER, knowledge_ids=["KB-999999"])
    assert ctx["knowledge"] == []

    resp = svc.retrieve_context(RetrievalRequest(knowledge_ids=["KB-999999"]), caller=OWNER)
    assert resp.items == ()


def test_string_caller_cannot_elevate_above_internal() -> None:
    _, svc, _ = make_stack()
    svc.graph.create_entity(
        make_entity("ENT-REST", "instructional_concept", "Restricted Skill", classification="restricted"),
        actor=OWNER,
    )
    # Forged plain string "owner" is unauthenticated and capped at internal.
    with pytest.raises(FileNotFoundError):
        svc.graph.get_entity("ENT-REST", caller="owner")
    # Verified OWNER principal succeeds.
    assert svc.graph.get_entity("ENT-REST", caller=OWNER)["entity_id"] == "ENT-REST"


def test_forged_and_expired_principal_cannot_write_graph() -> None:
    _, svc, _ = make_stack()
    with pytest.raises(GovernanceViolationError):
        svc.graph.create_entity(make_entity("ENT-1", "instructional_concept", "Skill"), actor="owner")  # type: ignore[arg-type]

    forged = ActorPrincipal(
        agent_id="owner",
        issued_at="2026-01-01T00:00:00Z",
        expires_at="2099-01-01T00:00:00Z",
        signature="0" * 64,
    )
    with pytest.raises(GovernanceViolationError):
        svc.graph.create_entity(make_entity("ENT-1", "instructional_concept", "Skill"), actor=forged)

    expired = AUTH.issue("owner", ttl_seconds=1, now=datetime.now(UTC) - timedelta(seconds=10))
    with pytest.raises(GovernanceViolationError):
        svc.graph.create_entity(make_entity("ENT-1", "instructional_concept", "Skill"), actor=expired)


def test_unauthorized_agent_cannot_create_graph_entities() -> None:
    _, svc, _ = make_stack()
    with pytest.raises(PermissionDeniedError):
        svc.graph.create_entity(make_entity("ENT-1", "instructional_concept", "Skill"), actor=CI)


def test_relationship_to_restricted_entity_denied_without_existence_leakage() -> None:
    _, svc, _ = make_stack()
    svc.graph.create_entity(make_entity("ENT-PUB", "instructional_concept", "Public Skill"), actor=OWNER)
    svc.graph.create_entity(
        make_entity("ENT-RES", "instructional_concept", "Owner Skill", classification="owner_only"),
        actor=OWNER,
    )
    with pytest.raises(GraphIntegrityError) as exc_restricted:
        svc.graph.create_relationship(
            make_relationship("REL-1", "ENT-PUB", "prerequisite_for", "ENT-RES"), actor=COS
        )
    with pytest.raises(GraphIntegrityError) as exc_missing:
        svc.graph.create_relationship(
            make_relationship("REL-2", "ENT-PUB", "prerequisite_for", "ENT-NOPE"), actor=COS
        )
    assert "not found or not accessible" in str(exc_restricted.value)
    assert "not found or not accessible" in str(exc_missing.value)


def test_merge_approval_replay_tamper_wrong_scope_and_expiry_blocked() -> None:
    transport, svc, _ = make_stack()
    svc.graph.create_entity(
        make_entity("ENT-S", "instructional_concept", "Surv", classification="restricted"), actor=OWNER
    )
    svc.graph.create_entity(
        make_entity("ENT-D", "instructional_concept", "Dup", classification="internal"), actor=OWNER
    )
    proposal = svc.graph.propose_merge(
        "MRG-SEC",
        "ENT-S",
        ["ENT-D"],
        rationale="Security merge test",
        evidence_refs=["EVD-000001"],
        confidence=0.9,
        actor=OWNER,
    )

    # Wrong authority (CoS cannot approve restricted merge).
    make_merge_approval(transport, "APR-100001", proposal, approved_by="agent-chief-of-staff")
    with pytest.raises(ApprovalError):
        svc.graph.apply_approved_merge("MRG-SEC", approval_id="APR-100001", actor=OWNER)

    # Wrong scope.
    make_merge_approval(transport, "APR-100002", proposal, approved_by="owner", scope="wiki_publish")
    with pytest.raises(ApprovalError):
        svc.graph.apply_approved_merge("MRG-SEC", approval_id="APR-100002", actor=OWNER)

    # Expired.
    make_merge_approval(
        transport,
        "APR-100003",
        proposal,
        approved_by="owner",
        expires_at=datetime.now(UTC) - timedelta(minutes=1),
    )
    with pytest.raises(ApprovalError):
        svc.graph.apply_approved_merge("MRG-SEC", approval_id="APR-100003", actor=OWNER)

    # Payload hash mismatch after material edit.
    make_merge_approval(transport, "APR-100004", proposal, approved_by="owner", payload_hash="a" * 64)
    with pytest.raises(ApprovalError):
        svc.graph.apply_approved_merge("MRG-SEC", approval_id="APR-100004", actor=OWNER)

    # Valid approval succeeds once, then replay is rejected.
    make_merge_approval(transport, "APR-100005", proposal, approved_by="owner")
    svc.graph.apply_approved_merge("MRG-SEC", approval_id="APR-100005", actor=OWNER)

    # Create a second proposal pointing at the same consumed approval -> replay blocked.
    svc.graph.create_entity(make_entity("ENT-D2", "instructional_concept", "Dup2"), actor=OWNER)
    svc.graph.propose_merge(
        "MRG-SEC2",
        "ENT-S",
        ["ENT-D2"],
        rationale="Replay attempt",
        evidence_refs=["EVD-000001"],
        confidence=0.9,
        actor=OWNER,
    )
    with pytest.raises(ApprovalError):
        svc.graph.apply_approved_merge("MRG-SEC2", approval_id="APR-100005", actor=OWNER)


def test_overlapping_merge_lock_conflict() -> None:
    transport, svc, _ = make_stack()
    svc.graph.create_entity(make_entity("ENT-L1", "instructional_concept", "L1"), actor=COS)
    svc.graph.create_entity(make_entity("ENT-L2", "instructional_concept", "L2"), actor=COS)
    proposal = svc.graph.propose_merge(
        "MRG-LCK",
        "ENT-L1",
        ["ENT-L2"],
        rationale="Lock conflict",
        evidence_refs=["EVD-000001"],
        confidence=0.9,
        actor=COS,
    )
    make_merge_approval(transport, "APR-200001", proposal, approved_by="agent-chief-of-staff")
    # Simulate live lock held by another execution.
    transport.write_json(
        "07 - Agent Working Memory/Locks/entity-ENT-L2.lock.json",
        {
            "entity_id": "ENT-L2",
            "execution_id": "MEXEC-OTHER",
            "holder": "agent-chief-of-staff",
            "acquired_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "expires_at": (datetime.now(UTC) + timedelta(minutes=10)).isoformat().replace("+00:00", "Z"),
            "released": False,
        },
    )
    with pytest.raises(ConcurrencyConflictError):
        svc.graph.apply_approved_merge("MRG-LCK", approval_id="APR-200001", actor=COS)


def test_fabricated_source_and_live_classification_upgrade_on_wiki() -> None:
    transport, svc, _ = make_stack()
    fake_loc = "08 - Research and Evidence/Raw Research/EVD-FAKE.json"
    r_fake = svc.wiki.compile_sources(
        [
            SourceDocumentInput(
                source_record_id="EVD-FAKE",
                drive_locator=fake_loc,
                page_type="concept",
                title="Fabricated",
                summary="Should be rejected.",
                scope="test",
                claims=[prov("CLM-F", "EVD-FAKE", fake_loc)],
            )
        ],
        actor=COS,
    )
    assert len(r_fake.rejected_sources) == 1
    assert "not found" in r_fake.rejected_sources[0]["reason"]

    # Valid source upgraded to owner_only after wiki publication immediately hides page from CoS.
    real_loc = "08 - Research and Evidence/Raw Research/EVD-REAL.json"
    seed_source(transport, "EVD-REAL", real_loc, classification="internal")
    r_real = svc.wiki.compile_sources(
        [
            SourceDocumentInput(
                source_record_id="EVD-REAL",
                drive_locator=real_loc,
                page_type="concept",
                title="Real",
                summary="Real summary.",
                scope="test",
                claims=[prov("CLM-R", "EVD-REAL", real_loc)],
            )
        ],
        actor=COS,
    )
    pid = r_real.proposed_page_ids[0]
    svc.wiki.publish_proposed_page(pid, 1, actor=COS)
    assert svc.wiki.get_knowledge_page(pid, caller=COS)["id"] == pid

    # Upgrade source record to owner_only.
    seed_source(transport, "EVD-REAL", real_loc, classification="owner_only")
    with pytest.raises(FileNotFoundError):
        svc.wiki.get_knowledge_page(pid, caller=COS)
    assert svc.wiki.get_knowledge_page(pid, caller=OWNER)["id"] == pid


def test_multi_hop_traversal_never_leaks_restricted_nodes() -> None:
    _, svc, _ = make_stack()
    svc.graph.create_entity(make_entity("ENT-H1", "instructional_concept", "Hop 1"), actor=OWNER)
    svc.graph.create_entity(
        make_entity("ENT-H2", "instructional_concept", "Hop 2 Secret", classification="restricted"),
        actor=OWNER,
    )
    svc.graph.create_entity(make_entity("ENT-H3", "instructional_concept", "Hop 3"), actor=OWNER)
    svc.graph.create_relationship(
        make_relationship("REL-H1", "ENT-H1", "prerequisite_for", "ENT-H2"), actor=OWNER
    )
    svc.graph.create_relationship(
        make_relationship("REL-H2", "ENT-H2", "prerequisite_for", "ENT-H3"), actor=OWNER
    )

    # CI (internal) cannot traverse through ENT-H2 or discover ENT-H2/ENT-H3.
    ci_trav = svc.graph.get_relationships("ENT-H1", depth=2, caller=CI)
    assert [n["entity_id"] for n in ci_trav.nodes] == ["ENT-H1"]
    assert ci_trav.edges == ()

    # CoS (restricted) can traverse both hops.
    cos_trav = svc.graph.get_relationships("ENT-H1", depth=2, caller=COS)
    assert {n["entity_id"] for n in cos_trav.nodes} == {"ENT-H1", "ENT-H2", "ENT-H3"}


def test_classification_upgrade_propagates_to_incident_edges() -> None:
    _, svc, _ = make_stack()
    svc.graph.create_entity(make_entity("ENT-U1", "instructional_concept", "U1"), actor=OWNER)
    svc.graph.create_entity(make_entity("ENT-U2", "instructional_concept", "U2"), actor=OWNER)
    svc.graph.create_relationship(
        make_relationship("REL-U1", "ENT-U1", "prerequisite_for", "ENT-U2"), actor=OWNER
    )
    svc.graph.update_entity(
        "ENT-U2", {"classification": "restricted"}, expected_version=1, actor=OWNER
    )
    edge = svc.graph.get_history("REL-U1", caller=OWNER)[-1]
    assert edge["classification"] == "restricted"
    assert svc.graph.get_history("REL-U1", caller=CI) == []


def test_memory_service_write_paths_reject_unauthenticated_and_unauthorized_actors() -> None:
    from tests.fixtures.records import make_valid_records

    _, svc, _ = make_stack()
    init = make_valid_records()["initiative"]
    evd = make_valid_records()["evidence"]
    chg = make_valid_records()["change-proposal"]

    # Forged string actor rejected on create_record, update_record, save_checkpoint, append_evidence, submit_change_proposal.
    with pytest.raises(GovernanceViolationError):
        svc.create_record("03 - Active Initiatives", "initiative", init, actor="owner")  # type: ignore[arg-type]
    with pytest.raises(GovernanceViolationError):
        svc.update_record(
            "03 - Active Initiatives",
            "initiative",
            "INIT-000001",
            {**init, "record_version": 2},
            expected_version=1,
            actor="owner",  # type: ignore[arg-type]
        )
    with pytest.raises(GovernanceViolationError):
        svc.save_checkpoint("CHK-FORGED", {"x": 1}, actor="owner")  # type: ignore[arg-type]
    with pytest.raises(GovernanceViolationError):
        svc.append_evidence(evd, actor="owner")  # type: ignore[arg-type]
    with pytest.raises(GovernanceViolationError):
        svc.submit_change_proposal(chg, actor="owner")  # type: ignore[arg-type]

    # Unauthorized specialist cannot invoke governed create_record / update_record / save_checkpoint.
    with pytest.raises(PermissionDeniedError):
        svc.create_record("03 - Active Initiatives", "initiative", init, actor=CI)
    with pytest.raises(PermissionDeniedError):
        svc.save_checkpoint("CHK-CI", {"x": 1}, actor=CI)

    # Authorized write succeeds; unauthorized specialist cannot overwrite it.
    svc.create_record("03 - Active Initiatives", "initiative", init, actor=COS)
    with pytest.raises(PermissionDeniedError):
        svc.update_record(
            "03 - Active Initiatives",
            "initiative",
            "INIT-000001",
            {**init, "record_version": 2},
            expected_version=1,
            actor=CI,
        )

    # Expired principal rejected.
    expired = AUTH.issue("owner", ttl_seconds=1, now=datetime.now(UTC) - timedelta(seconds=10))
    with pytest.raises(GovernanceViolationError):
        svc.update_record(
            "03 - Active Initiatives",
            "initiative",
            "INIT-000001",
            {**init, "record_version": 2},
            expected_version=1,
            actor=expired,
        )


def test_memory_service_update_record_blocks_cross_clearance_and_declassification() -> None:
    from tests.fixtures.records import make_valid_records

    _, svc, _ = make_stack()
    kb_restricted = {**make_valid_records()["knowledge"], "classification": "restricted"}
    svc.create_record("02 - Shared Business Knowledge", "knowledge", kb_restricted, actor=OWNER)

    # CoS cannot declassify restricted -> internal.
    with pytest.raises(PermissionDeniedError, match="Declassification requires the owner"):
        svc.update_record(
            "02 - Shared Business Knowledge",
            "knowledge",
            "KB-000001",
            {**kb_restricted, "classification": "internal", "record_version": 2},
            expected_version=1,
            actor=COS,
        )

    # Owner_only record cannot be updated by CoS.
    kb_oo = {**make_valid_records()["knowledge"], "id": "KB-000002", "classification": "owner_only"}
    svc.create_record("02 - Shared Business Knowledge", "knowledge", kb_oo, actor=OWNER)
    with pytest.raises(PermissionDeniedError):
        svc.update_record(
            "02 - Shared Business Knowledge",
            "knowledge",
            "KB-000002",
            {**kb_oo, "statement": "tampered", "record_version": 2},
            expected_version=1,
            actor=COS,
        )


def test_record_conflict_blocks_inaccessible_owner_only_target() -> None:
    transport, svc, _ = make_stack()
    svc.graph.create_entity(
        make_entity("ENT-OO-CNF", "instructional_concept", "Secret", classification="owner_only"),
        actor=OWNER,
    )
    with pytest.raises(FileNotFoundError, match="not found or not accessible"):
        svc.graph.record_conflict("CNF-999", "ENT-OO-CNF", ["CLM-1", "CLM-2"], actor=COS)
    assert not transport.exists("02 - Shared Business Knowledge/Knowledge Graph/Conflicts/CNF-999.json")
    assert svc.graph.get_entity("ENT-OO-CNF", caller=OWNER)["status"] == "active"


def test_restore_snapshot_requires_verified_owner() -> None:
    from services.memory_backup import restore_snapshot, snapshot_prefixes

    transport, svc, _ = make_stack()
    svc.graph.create_entity(make_entity("ENT-BK", "instructional_concept", "Backup"), actor=OWNER)
    snap = snapshot_prefixes(transport)

    with pytest.raises(GovernanceViolationError):
        restore_snapshot(transport, snap, actor="owner", authorizer=svc.authz)  # type: ignore[arg-type]
    with pytest.raises(PermissionDeniedError):
        restore_snapshot(transport, snap, actor=COS, authorizer=svc.authz)
    with pytest.raises(PermissionDeniedError):
        restore_snapshot(transport, snap, actor=CI, authorizer=svc.authz)


def test_mark_missing_sources_stale_skips_unreadable_owner_only_pages() -> None:
    transport, svc, _ = make_stack()
    loc = "08 - Research and Evidence/Raw Research/EVD-OO.json"
    seed_source(transport, "EVD-OO", loc, classification="owner_only")
    report = svc.wiki.compile_sources(
        [
            SourceDocumentInput(
                source_record_id="EVD-OO",
                drive_locator=loc,
                page_type="concept",
                title="Owner Only Page",
                summary="Restricted.",
                scope="test",
                claims=[prov("CLM-OO", "EVD-OO", loc)],
            )
        ],
        actor=OWNER,
    )
    pid = report.proposed_page_ids[0]
    svc.wiki.publish_proposed_page(pid, 1, actor=OWNER)

    # CoS lacks clearance for owner_only page: must not mark it stale or disclose its ID.
    assert svc.wiki.mark_missing_sources_stale(set(), actor=COS) == []
    assert svc.wiki.get_knowledge_page(pid, caller=OWNER)["status"] == "active"
