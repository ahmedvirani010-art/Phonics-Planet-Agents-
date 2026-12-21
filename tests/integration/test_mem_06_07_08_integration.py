"""Cross-module integration, distributed concurrency, and failure-recovery tests (MEM-06..08)."""

from __future__ import annotations

import copy
import fcntl
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from core.exceptions import (
    ConcurrencyConflictError,
    DriveMemoryError,
    ObservationPromotionError,
    PermissionDeniedError,
)
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.consistency_service import (
    WRITER_LEASE_PATH,
    CrossAgentConsistencyCoordinator,
)
from services.memory_audit import DriveAuditLogger
from services.memory_evaluation_suite import compare_against_baseline
from services.memory_service import MemoryService
from services.rollout_controller import RolloutController
from tests.fixtures.memory import seed_source


def _make_kb(kb_id: str, statement: str) -> dict:
    return {
        "id": kb_id,
        "schema_version": "1.1.0",
        "title": f"Knowledge {kb_id}",
        "status": "active",
        "created_at": "2026-06-01T00:00:00Z",
        "updated_at": "2026-06-01T00:00:00Z",
        "created_by": "agent-chief-of-staff",
        "owner": "agent-chief-of-staff",
        "approval_status": "approved",
        "validation_status": "validated",
        "related_records": [],
        "evidence_refs": ["EVD-000001"],
        "record_version": 1,
        "category": "educational_knowledge",
        "statement": statement,
        "confidence_level": "high",
        "next_review_date": "2027-01-01",
        "classification": "internal",
    }


def _setup_shared():
    auth = ActorAuthenticator(secret=b"mem060708-int-test-secret-0123456789abcd")
    transport = InMemoryTestDriveTransport()
    seed_source(
        transport,
        "EVD-000001",
        "08 - Research and Evidence/Raw Research/EVD-000001.json",
        classification="internal",
    )
    audit = DriveAuditLogger(transport)
    mem_a = MemoryService(transport, authenticator=auth, audit_logger=audit)
    mem_b = MemoryService(transport, authenticator=auth, audit_logger=audit)
    return transport, auth, audit, mem_a, mem_b


def test_writer_lease_blocks_competing_service_instance():
    transport, auth, _audit, mem_a, mem_b = _setup_shared()
    cos = auth.issue("agent-chief-of-staff")
    coord_b = CrossAgentConsistencyCoordinator(mem_b)

    # Simulate an active lease held by service instance A
    future_exp = (datetime.now(UTC) + timedelta(minutes=5)).isoformat().replace("+00:00", "Z")
    transport.write_json(
        WRITER_LEASE_PATH,
        {
            "lease_id": "LEASE-ACTIVE-A",
            "holder": "agent-chief-of-staff-A",
            "acquired_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "expires_at": future_exp,
        },
    )
    assert mem_a.transport is transport
    with pytest.raises(ConcurrencyConflictError, match="lease held"):
        coord_b.governed_write(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record=_make_kb("KB-000101", "Separate instance write should block."),
            actor=cos,
            expected_consistency_epoch=0,
        )


def test_cross_process_flock_serializes_concurrent_writers(tmp_path: Path):
    lock_file = tmp_path / "writer.lock"
    state_file = tmp_path / "counter.json"
    state_file.write_text(json.dumps({"epoch": 0}), encoding="utf-8")

    script = (
        "import fcntl, json, sys, time\n"
        "from pathlib import Path\n"
        "lock_p, state_p = Path(sys.argv[1]), Path(sys.argv[2])\n"
        "with lock_p.open('a+') as lf:\n"
        "    fcntl.flock(lf.fileno(), fcntl.LOCK_EX)\n"
        "    data = json.loads(state_p.read_text())\n"
        "    time.sleep(0.05)\n"
        "    data['epoch'] += 1\n"
        "    state_p.write_text(json.dumps(data))\n"
        "    fcntl.flock(lf.fileno(), fcntl.LOCK_UN)\n"
    )
    procs = [
        subprocess.Popen([sys.executable, "-c", script, str(lock_file), str(state_file)])
        for _ in range(4)
    ]
    for p in procs:
        assert p.wait(timeout=10) == 0

    final = json.loads(state_file.read_text(encoding="utf-8"))
    assert final["epoch"] == 4
    # Confirm lock is released
    with lock_file.open("a+") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


def test_idempotency_actor_payload_binding_and_path_traversal():
    _transport, auth, audit, mem_a, _mem_b = _setup_shared()
    cos = auth.issue("agent-chief-of-staff")
    owner = auth.issue("owner")
    coord = CrossAgentConsistencyCoordinator(mem_a)

    with pytest.raises(ValueError, match="Invalid idempotency_key"):
        coord.governed_write(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record=_make_kb("KB-000102", "Traversal attempt."),
            actor=cos,
            idempotency_key="../escape",
        )

    kb = _make_kb("KB-000102", "Bound idempotency record.")
    out = coord.governed_write(
        layer="02 - Shared Business Knowledge",
        schema_name="knowledge",
        record=kb,
        actor=cos,
        idempotency_key="bound-key-1",
    )
    assert out["status"] == "written"

    # Different authorized actor reusing same key is rejected
    with pytest.raises(PermissionDeniedError, match="different actor"):
        coord.governed_write(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record=kb,
            actor=owner,
            idempotency_key="bound-key-1",
        )

    # Same actor reusing key with altered payload is rejected
    altered = _make_kb("KB-000102", "Different altered statement.")
    with pytest.raises(ConcurrencyConflictError, match="different payload"):
        coord.governed_write(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record=altered,
            actor=cos,
            idempotency_key="bound-key-1",
        )
    assert any(e.reason_code == "IDEMPOTENCY_ACTOR_MISMATCH" for e in audit.list_events())
    assert any(e.reason_code == "IDEMPOTENCY_PAYLOAD_MISMATCH" for e in audit.list_events())


def test_failed_epoch_bump_rolls_back_record_and_audits_failure(monkeypatch):
    transport, auth, audit, mem_a, _mem_b = _setup_shared()
    cos = auth.issue("agent-chief-of-staff")
    coord = CrossAgentConsistencyCoordinator(mem_a)

    def boom(**_kwargs):
        raise DriveMemoryError("Simulated epoch persistence failure")

    monkeypatch.setattr(coord, "bump_epoch", boom)
    with pytest.raises(DriveMemoryError, match="Simulated epoch persistence failure"):
        coord.governed_write(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record=_make_kb("KB-000103", "Should rollback on epoch failure."),
            actor=cos,
        )

    assert not transport.exists("02 - Shared Business Knowledge/KB-000103.json")
    assert any(
        e.result == "error" and e.decision == "failed" and e.resource_id == "KB-000103"
        for e in audit.list_events()
    )


def test_baseline_comparator_detects_missing_case_and_dataset_hash_mismatch():
    baseline_path = Path("tests/evaluation/baselines/memory_eval_baseline_v1.json")
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    dropped = copy.deepcopy(baseline)
    dropped["case_results"] = dropped["case_results"][1:]
    dropped["dataset_hash"] = "0" * 64

    diff = compare_against_baseline(dropped, baseline)
    assert diff.passed is False
    types = {r["type"] for r in diff.regressions}
    assert "missing_baseline_case" in types
    assert "dataset_hash_mismatch" in types


def test_mem06_post_approval_tamper_and_failed_promotion_and_rollback_audit(monkeypatch):
    transport, auth, audit, mem_a, _mem_b = _setup_shared()
    cos = auth.issue("agent-chief-of-staff")
    owner = auth.issue("owner")
    ci = auth.issue("agent-customer-intelligence")

    obs = mem_a.learning.capture_observation(
        actor=ci,
        observation_type="new_fact",
        title="Tracking cue note",
        summary="Finger tracking arrows improve beginner CVC fluency.",
        source_task_id="TASK-000080",
        source_run_id="RUN-80",
        confidence=0.90,
        evidence_refs=["EVD-000001"],
    )
    prm = mem_a.learning.evaluate_candidate(obs["id"], actor=cos)["proposal"]
    approved = mem_a.learning.review_promotion(
        prm["id"], decision="approved", actor=cos, notes="Approved routine finding."
    )

    # 1. Tampering after approval invalidates promotion
    tampered = copy.deepcopy(approved)
    tampered["proposed_payload"]["statement"] = "TAMPERED STATEMENT"
    transport.write_json(f"11 - Staging and Review/Observation Promotions/{prm['id']}.json", tampered)
    with pytest.raises(ObservationPromotionError, match="hash mismatch"):
        mem_a.learning.promote_approved_proposal(prm["id"], actor=cos)

    # Restore untampered approved proposal
    transport.write_json(f"11 - Staging and Review/Observation Promotions/{prm['id']}.json", approved)

    # 2. Failed write during promotion leaves PRM-* and OBS-* unpromoted
    orig_write = transport.write_json

    def fail_kb_write(path: str, payload: dict):
        if path.startswith("02 - Shared Business Knowledge/KB-"):
            raise DriveMemoryError("Simulated KB write failure")
        return orig_write(path, payload)

    monkeypatch.setattr(transport, "write_json", fail_kb_write)
    with pytest.raises(DriveMemoryError, match="Simulated KB write failure"):
        mem_a.learning.promote_approved_proposal(prm["id"], actor=cos)

    monkeypatch.setattr(transport, "write_json", orig_write)
    prm_after = transport.read_json(f"11 - Staging and Review/Observation Promotions/{prm['id']}.json")
    obs_after = transport.read_json(f"06 - Performance and Learning/Observations/{obs['id']}.json")
    assert prm_after["status"] == "approved"
    assert obs_after["promotion_state"] == "approved"

    # 3. Clean promotion succeeds & audit survives rollback
    ctrl = RolloutController(mem_a)
    promoted = mem_a.learning.promote_approved_proposal(prm["id"], actor=cos)
    assert promoted["promoted_record_id"].startswith("KB-")

    snap, checksum = ctrl.capture_pre_rollout_snapshot()
    transport.write_json(
        "02 - Shared Business Knowledge/Compiled Wiki/PAGE-TEMP-BAD.json",
        {"id": "PAGE-TEMP-BAD", "status": "proposed"},
    )
    rb = ctrl.rollback(
        snap,
        expected_authoritative_checksum=checksum,
        actor=owner,
        reason="Verify audit preservation after rollback",
    )
    assert rb["authoritative_checksum_verified"] is True
    assert not transport.exists("02 - Shared Business Knowledge/Compiled Wiki/PAGE-TEMP-BAD.json")
    assert len(audit.list_events(operation="promote_observation")) >= 1


def test_classification_aware_conflict_detection_hides_owner_only_ids():
    transport, auth, audit, mem_a, _mem_b = _setup_shared()
    cos = auth.issue("agent-chief-of-staff")
    coord = CrossAgentConsistencyCoordinator(mem_a)

    # Seed an owner_only policy record that CoS cannot read
    owner_only_rec = _make_kb("KB-000777", "Pricing bundles must always stay confidential.")
    owner_only_rec["classification"] = "owner_only"
    transport.write_json("02 - Shared Business Knowledge/KB-000777.json", owner_only_rec)

    # CoS submits an internal write contradicting the owner_only record
    attempt = _make_kb("KB-000778", "Pricing bundles must never stay confidential.")
    res = coord.governed_write(
        layer="02 - Shared Business Knowledge",
        schema_name="knowledge",
        record=attempt,
        actor=cos,
        route_conflicts_for_review=True,
    )
    assert res["status"] == "routed_for_review"
    assert res["conflicting_record_ids"] == []
    chg = transport.read_json(f"11 - Staging and Review/{res['review_id']}.json")
    assert chg["required_authority"] == "owner"
    assert "KB-000777" not in json.dumps(chg)
    assert "KB-000777" not in json.dumps([e.source_provenance for e in audit.list_events()])


def test_lease_renewal_and_owner_only_release():
    transport, _auth, _audit, mem_a, _mem_b = _setup_shared()
    coord = CrossAgentConsistencyCoordinator(mem_a)
    future_exp = (datetime.now(UTC) + timedelta(minutes=2)).isoformat().replace("+00:00", "Z")
    transport.write_json(
        WRITER_LEASE_PATH,
        {
            "lease_id": "LEASE-OWNER-A",
            "holder": "agent-chief-of-staff",
            "acquired_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "expires_at": future_exp,
        },
    )

    with pytest.raises(PermissionDeniedError, match="another writer"):
        coord.renew_lease("LEASE-OWNER-A", actor_id="agent-customer-intelligence")

    with pytest.raises(PermissionDeniedError, match="another writer"):
        coord.release_lease("LEASE-OWNER-A", actor_id="agent-customer-intelligence")

    renewed = coord.renew_lease("LEASE-OWNER-A", actor_id="agent-chief-of-staff", extend_seconds=60)
    assert renewed["lease_id"] == "LEASE-OWNER-A"

    coord.release_lease("LEASE-OWNER-A", actor_id="agent-chief-of-staff")
    assert not transport.exists(WRITER_LEASE_PATH)


def test_reconciliation_detects_invalid_canonical_references():
    transport, _auth, _audit, mem_a, _mem_b = _setup_shared()
    bad_kb = _make_kb("KB-000888", "Has bad ref.")
    bad_kb["related_records"] = ["INVALID_REF_123"]
    transport.write_json("02 - Shared Business Knowledge/KB-000888.json", bad_kb)

    report = RolloutController(mem_a).reconcile_memory_state()
    assert report.status == "issues_detected"
    assert any("INVALID_REF_123" in item for item in report.invalid_canonical_refs)


def test_memory_service_and_promotion_advance_shared_epoch():
    from core.exceptions import StaleContextError

    _transport, auth, _audit, mem_a, _mem_b = _setup_shared()
    cos = auth.issue("agent-chief-of-staff")
    ci = auth.issue("agent-customer-intelligence")

    assert mem_a.consistency.current_epoch() == 0

    # Direct create_record advances epoch to 1
    kb = _make_kb("KB-000901", "Initial phonics cue guidance.")
    mem_a.create_record("02 - Shared Business Knowledge", "knowledge", kb, actor=cos)
    assert mem_a.consistency.current_epoch() == 1

    # Direct update_record advances epoch to 2
    kb_v2 = {**kb, "record_version": 2, "statement": "Updated phonics cue guidance."}
    mem_a.update_record("02 - Shared Business Knowledge", "knowledge", "KB-000901", kb_v2, 1, actor=cos)
    assert mem_a.consistency.current_epoch() == 2

    # governed_update rejects stale epoch and succeeds on current epoch -> 3
    kb_v3 = {**kb_v2, "record_version": 3, "statement": "Refined phonics cue guidance."}
    with pytest.raises(StaleContextError):
        mem_a.consistency.governed_update(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record_id="KB-000901",
            updated_record=kb_v3,
            expected_version=2,
            actor=cos,
            expected_consistency_epoch=1,
        )
    upd = mem_a.consistency.governed_update(
        layer="02 - Shared Business Knowledge",
        schema_name="knowledge",
        record_id="KB-000901",
        updated_record=kb_v3,
        expected_version=2,
        actor=cos,
        expected_consistency_epoch=2,
    )
    assert upd["consistency_epoch"] == 3
    assert mem_a.consistency.current_epoch() == 3

    # MEM-06 promotion also advances shared epoch -> 4
    obs = mem_a.learning.capture_observation(
        actor=ci,
        observation_type="new_fact",
        title="Blending strip note",
        summary="Elkonin sound boxes help segment CVC phonemes cleanly.",
        source_task_id="TASK-000091",
        source_run_id="RUN-91",
        confidence=0.90,
        evidence_refs=["EVD-000001"],
    )
    prm = mem_a.learning.evaluate_candidate(obs["id"], actor=cos)["proposal"]
    mem_a.learning.review_promotion(prm["id"], decision="approved", actor=cos, notes="Looks good")
    mem_a.learning.promote_approved_proposal(prm["id"], actor=cos)
    assert mem_a.consistency.current_epoch() == 4


