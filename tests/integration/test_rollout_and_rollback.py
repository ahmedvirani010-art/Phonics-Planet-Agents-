"""Integration tests for MEM-08 controlled rollout gates, reconciliation, and zero-data-loss rollback."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import ObservationPromotionError, RolloutGateError
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_evaluation_suite import compute_report_hash
from services.memory_service import MemoryService, RetrievalRequest
from services.rollout_controller import RolloutController
from tests.fixtures.memory import seed_source
from tests.fixtures.records import LEVEL_3, signed


def _make_rollout_apr(report_hash: str) -> dict:
    now = datetime.now(UTC)
    record = {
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
        **LEVEL_3,
        "target_record_id": "ROL-000001",
        "target_record_version": 1,
        "approved_by": "owner",
        "expires_at": (now + timedelta(hours=2)).isoformat().replace("+00:00", "Z"),
        "binding_metadata": {"evaluation_report_hash": report_hash},
    }
    return signed(record)


def _eval_report() -> dict:
    report = {
        "report_id": "EVR-MEMORY_EVAL_V1",
        "dataset_id": "memory_eval_v1",
        "dataset_hash": "d" * 64,
        "metrics": {"passed_cases": 1},
        "gate_results": {"zero_unauthorized_retrieval": True},
        "case_results": [],
        "all_gates_passed": True,
        "dataset_owner_reviewed": True,
    }
    report["report_hash"] = compute_report_hash(report)
    return report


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

    eval_report = _eval_report()
    report_hash = eval_report["report_hash"]

    # Blocked when dataset has not been owner-reviewed
    with pytest.raises(RolloutGateError, match="owner_reviewed=false"):
        ctrl.transition_phase(
            "production",
            actor=owner,
            reason="Unreviewed dataset",
            evaluation_report={**eval_report, "dataset_owner_reviewed": False},
            approval_record=_make_rollout_apr(report_hash),
        )

    # Blocked for non-owner
    with pytest.raises(RolloutGateError, match="owner"):
        ctrl.transition_phase(
            "production",
            actor=cos,
            reason="Try prod",
            evaluation_report=eval_report,
            approval_record=_make_rollout_apr(report_hash),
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
        approval_record=_make_rollout_apr(report_hash),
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

    # The same approval cannot promote again after a rollback.
    for phase in ("shadow", "pilot"):
        ctrl.transition_phase(phase, actor=cos, reason="retry")
    with pytest.raises(RolloutGateError, match="already used"):
        ctrl.transition_phase(
            "production",
            actor=owner,
            reason="Replay",
            evaluation_report=eval_report,
            approval_record=_make_rollout_apr(report_hash),
        )


def _setup_ctrl():
    auth = ActorAuthenticator(secret=b"mem08-rollout-test-secret-0123456789abc!")
    transport = InMemoryTestDriveTransport()
    mem = MemoryService(transport, authenticator=auth)
    return mem, transport, RolloutController(mem), auth.issue("owner"), auth.issue("agent-chief-of-staff")


def test_rollback_succeeds_after_authoritative_writes_and_keeps_conflicts():
    _mem, transport, ctrl, owner, cos = _setup_ctrl()
    snap, checksum = ctrl.capture_pre_rollout_snapshot()
    ctrl.transition_phase("shadow", actor=cos, reason="r")
    observation = "06 - Performance and Learning/Observations/OBS-000001.json"
    conflict = "02 - Shared Business Knowledge/Knowledge Graph/Conflicts/CNF-OPEN.json"
    transport.write_json(observation, {"id": "OBS-000001", "status": "captured"})
    transport.write_json(conflict, {"conflict_id": "CNF-OPEN", "status": "open"})

    result = ctrl.rollback(snap, expected_authoritative_checksum=checksum, actor=owner, reason="r")

    assert result["state"]["phase"] == "rolled_back"
    assert result["authoritative_drift_since_snapshot"] is True
    assert transport.exists(observation)
    assert transport.exists(conflict)
    assert conflict in result["skipped_newer_records"]


def test_failed_rollback_restores_derived_data(monkeypatch):
    _mem, transport, ctrl, owner, cos = _setup_ctrl()
    snap, checksum = ctrl.capture_pre_rollout_snapshot()
    ctrl.transition_phase("shadow", actor=cos, reason="r")
    page = "02 - Shared Business Knowledge/Compiled Wiki/PAGE-BAD.json"
    transport.write_json(page, {"id": "PAGE-BAD", "status": "proposed"})

    def _boom(*_args, **_kwargs):
        raise RolloutGateError("state write failed")

    monkeypatch.setattr(ctrl, "transition_phase", _boom)
    with pytest.raises(RolloutGateError):
        ctrl.rollback(snap, expected_authoritative_checksum=checksum, actor=owner, reason="r")
    assert transport.exists(page)


@pytest.mark.parametrize("tamper", ["hash", "reviewed", "gate", "flipped_flag"])
def test_production_gate_rejects_tampered_report(tamper):
    _mem, _transport, ctrl, owner, cos = _setup_ctrl()
    ctrl.transition_phase("shadow", actor=cos, reason="r")
    ctrl.transition_phase("pilot", actor=cos, reason="r")
    report = _eval_report()
    if tamper == "flipped_flag":
        # Hashed (and owner-approved) as unreviewed, then edited to claim review.
        report["dataset_owner_reviewed"] = False
        report["report_hash"] = compute_report_hash(report)
        report["dataset_owner_reviewed"] = True
    elif tamper == "hash":
        report["metrics"] = {"passed_cases": 99}
    elif tamper == "reviewed":
        del report["dataset_owner_reviewed"]
    else:
        report["gate_results"] = {"zero_unauthorized_retrieval": False}
        report["report_hash"] = compute_report_hash(report)
    with pytest.raises(RolloutGateError):
        ctrl.transition_phase(
            "production",
            actor=owner,
            reason="r",
            evaluation_report=report,
            approval_record=_make_rollout_apr(report["report_hash"]),
        )


def test_retrieve_follows_rollout_phase():
    mem, _transport, ctrl, owner, cos = _setup_ctrl()
    request = RetrievalRequest(query="vowel")
    assert hasattr(mem.retrieve(request, caller=cos), "items")
    ctrl.transition_phase("shadow", actor=cos, reason="r")
    assert hasattr(mem.retrieve(request, caller=cos), "items")
    ctrl.transition_phase("pilot", actor=cos, reason="r")
    assert hasattr(mem.retrieve(request, caller=cos), "results")
    ctrl.transition_phase("rolled_back", actor=owner, reason="r")
    assert hasattr(mem.retrieve(request, caller=cos), "items")


def test_rollback_preserves_promotion_review_state():
    mem, transport, ctrl, owner, cos = _setup_ctrl()
    seed_source(
        transport,
        "EVD-000001",
        "08 - Research and Evidence/Raw Research/EVD-000001.json",
        classification="internal",
    )
    proposals = []
    for n, summary in enumerate(
        ("Teachers like decodable readers.", "Short vowel games suit small groups."), start=1
    ):
        obs = mem.learning.capture_observation(
            actor=cos,
            observation_type="new_fact",
            title=f"Note {n}",
            summary=summary,
            source_task_id=f"TASK-{n:06d}",
            source_run_id="RUN",
            confidence=0.9,
            evidence_refs=["EVD-000001"],
        )
        proposals.append(mem.learning.evaluate_candidate(obs["id"], actor=cos)["proposal"]["id"])
    promoted, rejected = proposals
    mem.learning.review_promotion(promoted, decision="approved", actor=cos, notes="ok")
    snap, checksum = ctrl.capture_pre_rollout_snapshot()
    ctrl.transition_phase("shadow", actor=cos, reason="r")
    mem.learning.promote_approved_proposal(promoted, actor=cos)
    mem.learning.review_promotion(rejected, decision="rejected", actor=owner, notes="No.")

    ctrl.rollback(snap, expected_authoritative_checksum=checksum, actor=owner, reason="r")

    with pytest.raises(ObservationPromotionError, match="promoted"):
        mem.learning.promote_approved_proposal(promoted, actor=cos)
    with pytest.raises(ObservationPromotionError, match="rejected"):
        mem.learning.review_promotion(rejected, decision="approved", actor=cos, notes="Yes.")
    assert len(transport.list_paths("02 - Shared Business Knowledge/KB-")) == 1


def test_retrieve_hybrid_is_blocked_outside_hybrid_phases():
    mem, _transport, ctrl, _owner, cos = _setup_ctrl()
    request = RetrievalRequest(query="vowel")
    with pytest.raises(RolloutGateError, match="pilot"):
        mem.retrieve_hybrid(request, caller=cos)
    ctrl.transition_phase("shadow", actor=cos, reason="r")
    ctrl.transition_phase("pilot", actor=cos, reason="r")
    assert hasattr(mem.retrieve_hybrid(request, caller=cos), "results")
