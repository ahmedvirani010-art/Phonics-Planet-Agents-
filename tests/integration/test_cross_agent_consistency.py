"""Integration tests for MEM-08 cross-agent consistency, redirects, and handoff guards."""

from __future__ import annotations

import pytest

from core.exceptions import CanonicalReferenceError
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.canonical_registry import CanonicalRegistry
from services.consistency_service import CrossAgentConsistencyCoordinator
from services.handoff_service import HandoffService
from services.memory_cache import MemoryCache
from services.memory_service import MemoryService, RetrievalRequest
from tests.fixtures.memory import make_entity, seed_source


def test_multi_agent_write_bumps_epoch_invalidates_cache_and_enforces_handoff_rules():
    auth = ActorAuthenticator(secret=b"mem08-int-test-secret-0123456789abcdef!!")
    transport = InMemoryTestDriveTransport()
    seed_source(
        transport,
        "EVD-000001",
        "08 - Research and Evidence/Raw Research/EVD-000001.json",
        classification="internal",
    )
    cache = MemoryCache()
    mem = MemoryService(transport, authenticator=auth, cache=cache)
    coord = CrossAgentConsistencyCoordinator(mem)
    cos = auth.issue("agent-chief-of-staff")
    ci = auth.issue("agent-customer-intelligence")

    # Populate cache via Agent B read
    mem.retrieve_context(RetrievalRequest(query=""), caller=ci)
    assert cache.epoch == 0
    assert coord.current_epoch() == 0

    kb1 = {
        "id": "KB-000001",
        "schema_version": "1.1.0",
        "title": "Approved Blend Rule",
        "status": "active",
        "created_at": "2026-04-01T00:00:00Z",
        "updated_at": "2026-04-01T00:00:00Z",
        "created_by": "agent-chief-of-staff",
        "owner": "agent-chief-of-staff",
        "approval_status": "approved",
        "validation_status": "validated",
        "related_records": [],
        "evidence_refs": ["EVD-000001"],
        "record_version": 1,
        "category": "educational_knowledge",
        "statement": "Teach short vowels before consonant digraphs.",
        "confidence_level": "high",
        "next_review_date": "2027-01-01",
        "classification": "internal",
    }
    res = coord.governed_write(
        layer="02 - Shared Business Knowledge",
        schema_name="knowledge",
        record=kb1,
        actor=cos,
        expected_consistency_epoch=0,
        idempotency_key="idem-kb-000001",
    )
    assert res["status"] == "written"
    assert res["consistency_epoch"] == 1
    assert cache.epoch >= 1  # Synchronously invalidated!

    replay = coord.governed_write(
        layer="02 - Shared Business Knowledge",
        schema_name="knowledge",
        record=kb1,
        actor=cos,
        expected_consistency_epoch=0,
        idempotency_key="idem-kb-000001",
    )
    assert replay["status"] == "idempotent_replay"
    assert replay["record_id"] == "KB-000001"
    assert coord.current_epoch() == 1

    # Unauthorized caller must be denied even when supplying a valid used idempotency_key
    from core.exceptions import PermissionDeniedError

    with pytest.raises(PermissionDeniedError):
        coord.governed_write(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record=kb1,
            actor=ci,
            idempotency_key="idem-kb-000001",
        )

    # Freshness check detects stale epoch held by Agent B
    fresh = coord.verify_context_freshness(held_epoch=0, record_ids=["KB-000001"], caller=ci)
    assert fresh["fresh"] is False

    # Superseded record triggers handoff guard unless explicitly acknowledged
    transport.write_json(
        "02 - Shared Business Knowledge/KB-000002.json",
        {**kb1, "id": "KB-000002", "status": "superseded"},
    )
    handoff_svc = HandoffService()
    handoff = {
        "id": "HOF-000001",
        "schema_version": "1.0.0",
        "title": "Handoff using superseded KB",
        "status": "submitted",
        "created_at": "2026-05-01T00:00:00Z",
        "updated_at": "2026-05-01T00:00:00Z",
        "created_by": "agent-customer-intelligence",
        "owner": "agent-customer-intelligence",
        "approval_status": "not_required",
        "related_records": ["KB-000002"],
        "evidence_refs": ["EVD-000001"],
        "record_version": 1,
        "from_agent": "agent-customer-intelligence",
        "to_agent": "agent-chief-of-staff",
        "initiative_id": "INIT-000001",
        "task_id": "TASK-000001",
        "outcome_summary": "Summary",
        "open_gaps": [],
        "exit_test": "All checks pass",
    }
    with pytest.raises(CanonicalReferenceError, match="superseded"):
        handoff_svc.validate_handoff(handoff, memory_service=mem, caller=ci)

    handoff["open_gaps"] = ["Acknowledged KB-000002 is superseded; using KB-000001 instead."]
    validated = handoff_svc.validate_handoff(handoff, memory_service=mem, caller=ci)
    assert validated["id"] == "HOF-000001"


def test_canonical_registry_hides_restricted_existence_and_validates_format():
    auth = ActorAuthenticator(secret=b"mem08-int-test-secret-0123456789abcdef!!")
    transport = InMemoryTestDriveTransport()
    seed_source(
        transport,
        "EVD-000001",
        "08 - Research and Evidence/Raw Research/EVD-000001.json",
        classification="internal",
    )
    mem = MemoryService(transport, authenticator=auth)
    cos = auth.issue("agent-chief-of-staff")
    ci = auth.issue("agent-customer-intelligence")

    mem.graph.create_entity(
        make_entity("ENT-000099", "product", "Secret Model", classification="restricted"),
        actor=cos,
    )
    reg = CanonicalRegistry.from_yaml()
    assert reg.validate_format("BAD_ID") is False
    hidden = reg.resolve_ref("ENT-000099", memory_service=mem, caller=ci)
    assert hidden.found is False
    assert hidden.warning_code == "NOT_FOUND_OR_UNAUTHORIZED"

    visible = reg.resolve_ref("ENT-000099", memory_service=mem, caller=cos)
    assert visible.found is True
    assert visible.canonical_id == "ENT-000099"
