"""Integration tests for MEM-08 controlled rollout gates, reconciliation, and zero-data-loss rollback."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import RolloutGateError
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_service import MemoryService
from services.rollout_controller import RolloutController
from tests.fixtures.memory import seed_source


def _make_rollout_apr(report_hash: str) -> dict:
    now = datetime.now(UTC)
    return {
        "id": "APR-000100",
        "schema_version": "1.2.0",
        "title": "Approve Production Rollout",
        "status": "approved",
        "created_at": now.isoformat().replace("+00:00", "Z"),
        "updated_at": now.isoformat().replace("+00:00", "Z"),
        "created_by": "owner",
        "owner": "owner",
        "approval_status": "approved",
        "related_records": ["ROL-000001"],
        "evidence_refs": [],
        "record_version": 1,
        "scope": "memory_rollout",
        "authority_tier": "level_3",
        "target_record_id": "ROL-000001",
        "target_record_version": 1,
        "approved_by": "owner",
        "expires_at": (now + timedelta(hours=2)).isoformat().replace("+00:00", "Z"),
        "binding_metadata": {"evaluation_report_hash": report_hash},
    }


def test_rollout_gates_and_zero_data_loss_rollback():
    auth = ActorAuthenticator(secret=b"mem08-rollout-test-secret-0123456789abc!")
    transport = InMemoryTestDriveTransport()
    seed_source(
        transport,
        "EVD-000001",
        "08 - Research and Evidence/Raw Research/EVD-000001.json",
        classification="internal",
    )
    mem = MemoryService(transport, authenticator=auth)
    ctrl = RolloutController(mem)
    owner = auth.issue("owner")
    cos = auth.issue("agent-chief-of-staff")

    snap, checksum = ctrl.capture_pre_rollout_snapshot()

    # legacy -> shadow -> pilot allowed
    s1 = ctrl.transition_phase("shadow", actor=cos, reason="Start shadow eval")
    assert s1["phase"] == "shadow"
    s2 = ctrl.transition_phase("pilot", actor=cos, reason="Start pilot")
    assert s2["phase"] == "pilot"

    eval_report = {
        "report_id": "EVR-MEMORY_EVAL_V1",
        "report_hash": "a" * 64,
        "all_gates_passed": True,
        "dataset_owner_reviewed": True,
    }

    # Blocked when dataset has not been owner-reviewed
    with pytest.raises(RolloutGateError, match="owner_reviewed=false"):
        ctrl.transition_phase(
            "production",
            actor=owner,
            reason="Unreviewed dataset",
            evaluation_report={**eval_report, "dataset_owner_reviewed": False},
            approval_record=_make_rollout_apr("a" * 64),
        )

    # Blocked for non-owner
    with pytest.raises(RolloutGateError, match="owner"):
        ctrl.transition_phase(
            "production",
            actor=cos,
            reason="Try prod",
            evaluation_report=eval_report,
            approval_record=_make_rollout_apr("a" * 64),
        )

    # Blocked without owner approval record
    with pytest.raises(RolloutGateError, match="approval"):
        ctrl.transition_phase(
            "production",
            actor=owner,
            reason="No APR",
            evaluation_report=eval_report,
        )

    # Succeeds with clean reconciliation + passing eval + owner APR-* bound to report hash
    prod = ctrl.transition_phase(
        "production",
        actor=owner,
        reason="Owner approved pilot exit",
        evaluation_report=eval_report,
        approval_record=_make_rollout_apr("a" * 64),
    )
    assert prod["phase"] == "production"
    assert prod["active_retrieval_mode"] == "hybrid"

    # Mutate derived layer (one bad proposed page + one valid active page), then rollback
    transport.write_json(
        "02 - Shared Business Knowledge/Compiled Wiki/PAGE-BAD.json",
        {"id": "PAGE-BAD", "status": "proposed"},
    )
    valid_newer_path = "02 - Shared Business Knowledge/Compiled Wiki/PAGE-VALID-NEWER.json"
    transport.write_json(
        valid_newer_path,
        {"id": "PAGE-VALID-NEWER", "status": "active"},
    )
    rb = ctrl.rollback(
        snap,
        expected_authoritative_checksum=checksum,
        actor=owner,
        reason="Emergency rollback test",
    )
    assert rb["state"]["phase"] == "rolled_back"
    assert rb["state"]["active_retrieval_mode"] == "legacy"
    assert rb["authoritative_checksum_verified"] is True
    assert not transport.exists("02 - Shared Business Knowledge/Compiled Wiki/PAGE-BAD.json")
    assert valid_newer_path in rb["skipped_newer_records"]
    assert transport.exists(valid_newer_path)
