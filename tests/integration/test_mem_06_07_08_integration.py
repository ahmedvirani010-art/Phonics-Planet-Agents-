"""Cross-module integration, distributed concurrency, and failure-recovery tests (MEM-06..08)."""

from __future__ import annotations

import copy
import json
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
from services.consistency_service import CrossAgentConsistencyCoordinator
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

    lease = mem_a.consistency.acquire_lease(actor_id="agent-chief-of-staff-A", ttl_seconds=60.0)
    assert mem_a.transport is transport
    try:
        with pytest.raises(ConcurrencyConflictError, match="lease held"):
            coord_b.governed_write(
                layer="02 - Shared Business Knowledge",
                schema_name="knowledge",
                record=_make_kb("KB-000101", "Separate instance write should block."),
                actor=cos,
                expected_consistency_epoch=0,
            )
    finally:
        mem_a.consistency.release_lease(lease.lease_id, actor_id="agent-chief-of-staff-A")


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

    def fail_kb_write(path: str, payload: dict, *, fencing_token: int | None = None):
        if path.startswith("02 - Shared Business Knowledge/KB-"):
            raise DriveMemoryError("Simulated KB write failure")
        return orig_write(path, payload, fencing_token=fencing_token)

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
    _transport, _auth, _audit, mem_a, _mem_b = _setup_shared()
    coord = CrossAgentConsistencyCoordinator(mem_a)
    lease = coord.acquire_lease(actor_id="agent-chief-of-staff", ttl_seconds=60.0)

    with pytest.raises(PermissionDeniedError, match="another writer"):
        coord.renew_lease(lease.lease_id, actor_id="agent-customer-intelligence")

    with pytest.raises(PermissionDeniedError, match="another writer"):
        coord.release_lease(lease.lease_id, actor_id="agent-customer-intelligence")

    renewed = coord.renew_lease(
        lease.lease_id, actor_id="agent-chief-of-staff", extend_seconds=120.0
    )
    assert renewed["lease_id"] == lease.lease_id

    coord.release_lease(lease.lease_id, actor_id="agent-chief-of-staff")
    # Re-acquiring succeeds immediately after release
    next_lease = coord.acquire_lease(actor_id="agent-customer-intelligence", ttl_seconds=10.0)
    coord.release_lease(next_lease.lease_id, actor_id="agent-customer-intelligence")


def test_governed_resolve_conflict_hides_restricted_records():
    transport, auth, audit, mem_a, _mem_b = _setup_shared()
    cos = auth.issue("agent-chief-of-staff")
    owner = auth.issue("owner")

    kb_pub = _make_kb("KB-000610", "CVC lessons must always use sound boxes.")
    kb_res = _make_kb("KB-000611", "CVC lessons must never use sound boxes.")
    kb_res["classification"] = "owner_only"
    transport.write_json("02 - Shared Business Knowledge/KB-000610.json", kb_pub)
    transport.write_json("02 - Shared Business Knowledge/KB-000611.json", kb_res)
    transport.write_json(
        "02 - Shared Business Knowledge/Knowledge Graph/Conflicts/CNF-000610.json",
        {
            "conflict_id": "CNF-000610",
            "target_id": "KB-000610",
            "competing_claim_ids": ["KB-000610", "KB-000611"],
            "summary": "Conflicting policy note.",
            "status": "open",
            "detected_at": "2026-12-20T00:00:00Z",
            "resolved_at": None,
        },
    )

    # CoS gets opaque denial without leaking KB-000611
    with pytest.raises(PermissionDeniedError) as exc_info:
        mem_a.resolve_conflict(
            "CNF-000610",
            actor=cos,
            resolution_notes="Attempt resolution without clearance",
        )
    assert "KB-000611" not in str(exc_info.value)

    # Owner resolves conflict cleanly, supersedes KB-000611, advances epoch, and audits
    out = mem_a.resolve_conflict(
        "CNF-000610",
        actor=owner,
        resolution_notes="Owner confirmed KB-000610 is canonical.",
        winning_record_id="KB-000610",
        superseded_record_ids=["KB-000611"],
    )
    assert out["status"] == "resolved"
    assert out["conflict"]["status"] == "resolved"
    assert transport.read_json("02 - Shared Business Knowledge/KB-000611.json")["status"] == "superseded"
    assert any(e.operation == "resolve_conflict" and e.result == "allowed" for e in audit.list_events())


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




@pytest.mark.parametrize(
    "extra",
    [{}, {"superseded_record_ids": ["KB-000999"]}, {"winning_record_id": "KB-000999"}],
)
def test_resolve_conflict_rejects_missing_or_unrelated_records(extra):
    transport, auth, _audit, mem_a, _mem_b = _setup_shared()
    path = "02 - Shared Business Knowledge/Knowledge Graph/Conflicts/CNF-000700.json"
    target = "KB-000700" if not extra else "KB-000701"
    if extra:
        transport.write_json(
            "02 - Shared Business Knowledge/KB-000701.json", _make_kb("KB-000701", "Real.")
        )
    transport.write_json(
        path,
        {
            "conflict_id": "CNF-000700",
            "target_id": target,
            "competing_claim_ids": ["CLM-1", "CLM-2"],
            "summary": "s",
            "status": "open",
            "detected_at": "2026-12-20T00:00:00Z",
            "resolved_at": None,
        },
    )
    with pytest.raises(PermissionDeniedError):
        mem_a.resolve_conflict(
            "CNF-000700", actor=auth.issue("owner"), resolution_notes="n", **extra
        )
    assert transport.read_json(path)["status"] == "open"


def test_single_writer_delete_fails_loudly_and_rollback_reports_orphan(tmp_path):
    from core.exceptions import DriveUnavailableError
    from integrations.google_drive.transport import SingleWriterDriveTransport
    from services.consistency_service import TransactionCompensationLog
    from services.writer_lock import AtomicFileLeaseLock

    class _NoDelete:
        def __init__(self):
            self.files = {}

        def exists(self, path):
            return path in self.files

        def read_json(self, path):
            return self.files[path]

    backend = _NoDelete()
    writer = SingleWriterDriveTransport(
        backend,
        role="writer",
        write_executor=backend.files.__setitem__,
        writer_lock=AtomicFileLeaseLock(tmp_path / "lock.json"),
    )
    lease = writer.writer_lock.acquire("owner")
    tx = TransactionCompensationLog(writer, fencing_token=lease.fencing_token)
    tx.write_json("X/a.json", {"id": "a"})

    with pytest.raises(DriveUnavailableError, match="cannot delete"):
        writer.delete("X/a.json", fencing_token=lease.fencing_token)
    tx.rollback()
    assert tx.orphaned_paths == ["X/a.json"]


def _no_delete_memory(tmp_path, fail_suffix):
    """CLI-writer stand-in: writes work, deletes are impossible, one write fails."""
    from core.exceptions import DriveUnavailableError
    from integrations.google_drive.transport import SingleWriterDriveTransport
    from services.writer_lock import AtomicFileLeaseLock

    class _Backend:
        def __init__(self):
            self.files = {}

        def exists(self, path):
            return path in self.files

        def read_json(self, path):
            return json.loads(json.dumps(self.files[path]))

        def list_paths(self, prefix):
            return sorted(p for p in self.files if p.startswith(prefix))

    backend = _Backend()
    failing = [fail_suffix]

    def _write(path, payload):
        if failing and path.endswith(failing[0]):
            failing.clear()
            raise DriveUnavailableError("write failed")
        backend.files[path] = payload

    auth = ActorAuthenticator(secret=b"orphan-marker-test-secret-0123456789abc")
    writer = SingleWriterDriveTransport(
        backend,
        role="writer",
        write_executor=_write,
        writer_lock=AtomicFileLeaseLock(tmp_path / "lock.json"),
    )
    return backend, MemoryService(writer, authenticator=auth), auth


@pytest.mark.parametrize(
    "layer",
    ["02 - Shared Business Knowledge", "07 - Agent Working Memory/Episodic"],
)
def test_orphaned_record_is_archived_and_not_retrieved(tmp_path, layer):
    from core.exceptions import DriveUnavailableError
    from services.memory_service import RetrievalRequest
    from services.retrieval_service import HybridRetrievalService

    backend, mem, auth = _no_delete_memory(tmp_path, "Memory-Epoch.json")
    cos = auth.issue("agent-chief-of-staff")
    record = _make_kb("KB-000900", "Orphan vowel statement.")
    record["initiative_id"] = "INIT-000001"
    with pytest.raises(DriveUnavailableError):
        mem.create_record(layer, "knowledge", record, actor=auth.issue("owner"))

    stored = backend.files[f"{layer}/KB-000900.json"]
    assert stored["status"] == "archived"
    assert stored["rolled_back_orphan"] is True
    request = RetrievalRequest(
        query="orphan vowel",
        knowledge_ids=["KB-000900"],
        initiative_id="INIT-000001",
        include_review_items=True,
    )
    assert not HybridRetrievalService(mem).retrieve(request, caller=cos).results
    assert not mem.retrieve_context(request, caller=cos).items
    event = [e for e in mem.audit.list_events() if e.result == "error"][-1]
    assert event.reason_code == "ROLLBACK_INCOMPLETE_ORPHANED_RECORD"


def test_orphaned_observation_is_not_replayed_or_promotable(tmp_path):
    from core.exceptions import DriveUnavailableError, ObservationPromotionError

    backend, mem, auth = _no_delete_memory(tmp_path, "never-matches")
    cos = auth.issue("agent-chief-of-staff")
    kwargs = {
        "actor": cos,
        "observation_type": "new_fact",
        "title": "t",
        "summary": "Orphan observation.",
        "source_task_id": "TASK-000900",
        "source_run_id": "RUN",
        "confidence": 0.9,
    }
    original = mem.learning._notify

    def _fail_after_write(event):
        raise DriveUnavailableError("failed after write")

    mem.learning._notify = _fail_after_write
    with pytest.raises(DriveUnavailableError):
        mem.learning.capture_observation(**kwargs)
    mem.learning._notify = original

    retried = mem.learning.capture_observation(**kwargs)
    orphan = "06 - Performance and Learning/Observations/OBS-000001.json"
    assert backend.files[orphan]["rolled_back_orphan"] is True
    assert retried["id"] == "OBS-000002"
    with pytest.raises(ObservationPromotionError, match="rolled back"):
        mem.learning.evaluate_candidate("OBS-000001", actor=cos)


def test_chief_of_staff_cannot_supersede_the_owners_knowledge():
    transport, auth, _audit, mem_a, _mem_b = _setup_shared()
    layer = "02 - Shared Business Knowledge"
    owned = {**_make_kb("KB-000801", "Owner rule."), "validation_status": "authoritative"}
    transport.write_json(f"{layer}/KB-000801.json", owned)
    transport.write_json(f"{layer}/KB-000802.json", _make_kb("KB-000802", "Other."))
    conflict = f"{layer}/Knowledge Graph/Conflicts/CNF-000800.json"
    transport.write_json(
        conflict,
        {
            "conflict_id": "CNF-000800",
            "target_id": "KB-000801",
            "competing_claim_ids": ["KB-000801", "KB-000802"],
            "summary": "s",
            "status": "open",
            "detected_at": "2026-12-20T00:00:00Z",
            "resolved_at": None,
        },
    )
    call = {"resolution_notes": "n", "winning_record_id": "KB-000802", "superseded_record_ids": ["KB-000801"]}
    with pytest.raises(PermissionDeniedError, match="Only 'owner'"):
        mem_a.resolve_conflict("CNF-000800", actor=auth.issue("agent-chief-of-staff"), **call)
    assert transport.read_json(f"{layer}/KB-000801.json") == owned
    assert transport.read_json(conflict)["status"] == "open"
    mem_a.resolve_conflict("CNF-000800", actor=auth.issue("owner"), **call)
    assert transport.read_json(f"{layer}/KB-000801.json")["status"] == "superseded"


@pytest.mark.parametrize("claim", [{"validation_status": "authoritative"}, {"category": "owner_policy"}])
def test_promotion_cannot_make_owner_level_knowledge_without_the_owner(claim):
    from services.observation_learning_service import proposal_payload_hash

    transport, auth, _audit, mem_a, _mem_b = _setup_shared()
    cos = auth.issue("agent-chief-of-staff")
    obs = mem_a.learning.capture_observation(
        actor=auth.issue("agent-customer-intelligence"),
        observation_type="new_fact",
        title="Blending strip note",
        summary="Elkonin sound boxes help segment CVC phonemes cleanly.",
        source_task_id="TASK-000091",
        source_run_id="RUN-91",
        confidence=0.90,
        evidence_refs=["EVD-000001"],
    )
    prm = mem_a.learning.evaluate_candidate(obs["id"], actor=cos)["proposal"]
    mem_a.learning.review_promotion(prm["id"], decision="approved", actor=cos, notes="ok")
    path = next(p for p in transport.list_paths("11 - Staging and Review") if prm["id"] in p)
    stored = transport.read_json(path)
    stored["proposed_payload"] = {**stored["proposed_payload"], **claim}
    stored["payload_hash"] = proposal_payload_hash(stored)
    transport.write_json(path, stored)
    before = transport.list_paths("02 - Shared Business Knowledge")
    with pytest.raises(PermissionDeniedError, match="Only 'owner'"):
        mem_a.learning.promote_approved_proposal(prm["id"], actor=cos)
    assert transport.list_paths("02 - Shared Business Knowledge") == before


def test_a_lease_cannot_block_writers_for_long():
    from datetime import UTC, datetime

    _transport, _auth, _audit, mem_a, _mem_b = _setup_shared()
    lease = mem_a.consistency.acquire_lease(actor_id="nobody", ttl_seconds=10**9)
    left = datetime.fromisoformat(lease.expires_at) - datetime.now(UTC)
    assert left.total_seconds() <= 300
    mem_a.consistency.release_lease(lease.lease_id, actor_id="nobody")
