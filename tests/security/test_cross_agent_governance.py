"""Security tests for MEM-08 write governance, stale epochs, conflicts, and audit completeness."""

from __future__ import annotations

import pytest

from core.exceptions import PermissionDeniedError, StaleContextError
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.consistency_service import CrossAgentConsistencyCoordinator
from services.memory_audit import DriveAuditLogger
from services.memory_service import MemoryService
from tests.fixtures.memory import seed_source


def test_unauthorized_stale_and_conflicting_writes_blocked_and_audited():
    auth = ActorAuthenticator(secret=b"mem08-sec-test-secret-0123456789abcdef!!")
    transport = InMemoryTestDriveTransport()
    seed_source(
        transport,
        "EVD-000001",
        "08 - Research and Evidence/Raw Research/EVD-000001.json",
        classification="internal",
    )
    audit = DriveAuditLogger(transport)
    mem = MemoryService(transport, authenticator=auth, audit_logger=audit)
    coord = CrossAgentConsistencyCoordinator(mem)
    cos = auth.issue("agent-chief-of-staff")
    ci = auth.issue("agent-customer-intelligence")

    base_kb = {
        "id": "KB-000010",
        "schema_version": "1.1.0",
        "title": "Blending Policy",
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
        "statement": "Phonics sheets must always use decodable words.",
        "confidence_level": "high",
        "next_review_date": "2027-01-01",
        "classification": "internal",
    }

    # 1. Unauthorized specialist write denied
    with pytest.raises(PermissionDeniedError):
        coord.governed_write(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record=base_kb,
            actor=ci,
        )

    # 2. Authorized CoS write succeeds & advances epoch to 1
    out = coord.governed_write(
        layer="02 - Shared Business Knowledge",
        schema_name="knowledge",
        record=base_kb,
        actor=cos,
        expected_consistency_epoch=0,
    )
    assert out["status"] == "written"

    # 3. Stale-epoch write rejected
    with pytest.raises(StaleContextError):
        coord.governed_write(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record={**base_kb, "id": "KB-000011"},
            actor=cos,
            expected_consistency_epoch=0,
        )

    # 4. Conflicting write routed for review (not silently overwriting)
    conflict_out = coord.governed_write(
        layer="02 - Shared Business Knowledge",
        schema_name="knowledge",
        record={
            **base_kb,
            "id": "KB-000012",
            "statement": "Phonics sheets must never use decodable words.",
        },
        actor=cos,
        expected_consistency_epoch=1,
        route_conflicts_for_review=True,
    )
    assert conflict_out["status"] == "routed_for_review"
    assert "KB-000010" in conflict_out["conflicting_record_ids"]

    # Durable audit trail records actor, record, source, timestamp, and decision
    events = audit.list_events(operation="governed_write")
    assert len(events) >= 4
    decisions = {e.decision for e in events}
    assert {"denied", "allowed", "routed_for_review"}.issubset(decisions)
    assert all(e.actor_id and e.resource_id and e.timestamp for e in events)
