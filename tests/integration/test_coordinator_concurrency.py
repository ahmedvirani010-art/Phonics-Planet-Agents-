"""Real CrossAgentConsistencyCoordinator concurrency, crash recovery, and compensation tests (MEM-08)."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from core.exceptions import (
    ConcurrencyConflictError,
    DriveMemoryError,
    PermissionDeniedError,
    StaleContextError,
)
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import (
    InMemoryTestDriveTransport,
    LocalDirectoryDriveTransport,
)
from services.consistency_service import MEMORY_EPOCH_PATH, CrossAgentConsistencyCoordinator
from services.memory_audit import DriveAuditLogger
from services.memory_cache import MemoryCache
from services.memory_service import MemoryService, RetrievalRequest
from services.writer_lock import AtomicFileLeaseLock
from tests.fixtures.memory import seed_source

SECRET = b"coordinator-concurrency-test-secret-012345"


def _make_kb(rec_id: str, statement: str, version: int = 1, cls: str = "internal") -> dict[str, Any]:
    return {
        "id": rec_id,
        "schema_version": "1.1.0",
        "title": f"Record {rec_id}",
        "status": "active",
        "created_at": "2026-12-20T00:00:00Z",
        "updated_at": "2026-12-20T00:00:00Z",
        "created_by": "agent-chief-of-staff",
        "owner": "agent-chief-of-staff",
        "approval_status": "approved",
        "validation_status": "validated",
        "related_records": [],
        "evidence_refs": [],
        "record_version": version,
        "category": "product_intelligence",
        "statement": statement,
        "confidence_level": "high",
        "next_review_date": "2027-01-01",
        "classification": cls,
    }


def _repo_root() -> str:
    return str(Path(__file__).resolve().parents[2])


def test_simultaneous_writers_multiple_service_instances_serialize_cleanly(tmp_path: Path):
    """8 separate MemoryService instances concurrently creating records advance epoch to 8 with zero loss."""
    drive_dir = tmp_path / "shared_drive"
    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    barrier = threading.Barrier(8)

    def _worker(idx: int) -> int:
        transport = LocalDirectoryDriveTransport(drive_dir)
        mem = MemoryService(transport, authenticator=auth, lock_wait_timeout_seconds=10.0)
        barrier.wait(timeout=5.0)
        rec = _make_kb(f"KB-00100{idx}", f"Distinct phonics observation number {idx}.")
        res = mem.consistency.governed_write(
            layer="02 - Shared Business Knowledge",
            schema_name="knowledge",
            record=rec,
            actor=cos,
        )
        return int(res["consistency_epoch"])

    with ThreadPoolExecutor(max_workers=8) as pool:
        epochs = sorted(pool.map(_worker, range(8)))

    assert epochs == list(range(1, 9))
    verifier = MemoryService(LocalDirectoryDriveTransport(drive_dir), authenticator=auth)
    assert verifier.consistency.current_epoch() == 8
    for idx in range(8):
        assert verifier.transport.exists(f"02 - Shared Business Knowledge/KB-00100{idx}.json")


def test_multiprocess_coordinator_governed_writes_serialize_epoch(tmp_path: Path):
    """4 separate OS processes running real MemoryService + CrossAgentConsistencyCoordinator."""
    drive_dir = tmp_path / "mp_drive"
    repo_root = _repo_root()
    worker_code = (
        "import sys\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {repo_root!r})\n"
        "from core.identity import ActorAuthenticator\n"
        "from integrations.google_drive.transport import LocalDirectoryDriveTransport\n"
        "from services.memory_service import MemoryService\n"
        "from services.memory_audit import DriveAuditLogger\n"
        "drive_dir, idx = Path(sys.argv[1]), sys.argv[2]\n"
        f"auth = ActorAuthenticator(secret={SECRET!r})\n"
        "cos = auth.issue('agent-chief-of-staff')\n"
        "t = LocalDirectoryDriveTransport(drive_dir)\n"
        "mem = MemoryService(t, authenticator=auth, audit_logger=DriveAuditLogger(t), lock_wait_timeout_seconds=10.0)\n"
        "rec = {\n"
        "  'id': f'KB-00200{idx}', 'schema_version': '1.1.0', 'title': f'MP {idx}',\n"
        "  'status': 'active', 'created_at': '2026-12-20T00:00:00Z', 'updated_at': '2026-12-20T00:00:00Z',\n"
        "  'created_by': 'agent-chief-of-staff', 'owner': 'agent-chief-of-staff',\n"
        "  'approval_status': 'approved', 'validation_status': 'validated',\n"
        "  'related_records': [], 'evidence_refs': [], 'record_version': 1,\n"
        "  'category': 'product_intelligence', 'statement': f'Unique multiprocess entry {idx}.',\n"
        "  'confidence_level': 'high', 'next_review_date': '2027-01-01', 'classification': 'internal',\n"
        "}\n"
        "mem.consistency.governed_write(layer='02 - Shared Business Knowledge', schema_name='knowledge', record=rec, actor=cos)\n"
    )
    procs = [
        subprocess.Popen([sys.executable, "-c", worker_code, str(drive_dir), str(i)])
        for i in range(4)
    ]
    for p in procs:
        assert p.wait(timeout=15) == 0

    t = LocalDirectoryDriveTransport(drive_dir)
    mem = MemoryService(t, authenticator=ActorAuthenticator(secret=SECRET))
    assert mem.consistency.current_epoch() == 4
    for i in range(4):
        assert t.exists(f"02 - Shared Business Knowledge/KB-00200{i}.json")


def test_multiprocess_same_record_concurrent_update_allows_single_winner(tmp_path: Path):
    """4 OS processes racing to update KB-000500 v1 at epoch 1 yield exactly 1 winner and 3 rejections."""
    drive_dir = tmp_path / "race_drive"
    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    t = LocalDirectoryDriveTransport(drive_dir)
    mem = MemoryService(t, authenticator=auth, lock_wait_timeout_seconds=10.0)
    mem.create_record(
        "02 - Shared Business Knowledge",
        "knowledge",
        _make_kb("KB-000500", "Initial v1 state."),
        actor=cos,
    )
    assert mem.consistency.current_epoch() == 1

    repo_root = _repo_root()
    racer_code = (
        "import sys\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {repo_root!r})\n"
        "from core.exceptions import ConcurrencyConflictError, StaleContextError\n"
        "from core.identity import ActorAuthenticator\n"
        "from integrations.google_drive.transport import LocalDirectoryDriveTransport\n"
        "from services.memory_service import MemoryService\n"
        "drive_dir, idx = Path(sys.argv[1]), sys.argv[2]\n"
        f"auth = ActorAuthenticator(secret={SECRET!r})\n"
        "cos = auth.issue('agent-chief-of-staff')\n"
        "t = LocalDirectoryDriveTransport(drive_dir)\n"
        "mem = MemoryService(t, authenticator=auth, lock_wait_timeout_seconds=10.0)\n"
        "rec = {\n"
        "  'id': 'KB-000500', 'schema_version': '1.1.0', 'title': 'Record KB-000500',\n"
        "  'status': 'active', 'created_at': '2026-12-20T00:00:00Z', 'updated_at': '2026-12-20T00:00:00Z',\n"
        "  'created_by': 'agent-chief-of-staff', 'owner': 'agent-chief-of-staff',\n"
        "  'approval_status': 'approved', 'validation_status': 'validated',\n"
        "  'related_records': [], 'evidence_refs': [], 'record_version': 2,\n"
        "  'category': 'product_intelligence', 'statement': f'Winning update from process {idx}.',\n"
        "  'confidence_level': 'high', 'next_review_date': '2027-01-01', 'classification': 'internal',\n"
        "}\n"
        "try:\n"
        "    mem.consistency.governed_update(\n"
        "        layer='02 - Shared Business Knowledge', schema_name='knowledge',\n"
        "        record_id='KB-000500', updated_record=rec, expected_version=1,\n"
        "        actor=cos, expected_consistency_epoch=1,\n"
        "    )\n"
        "    print('WON')\n"
        "except (StaleContextError, ConcurrencyConflictError) as exc:\n"
        "    print(f'REJECTED:{type(exc).__name__}')\n"
    )
    procs = [
        subprocess.Popen(
            [sys.executable, "-c", racer_code, str(drive_dir), str(i)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for i in range(4)
    ]
    results = []
    for p in procs:
        out, err = p.communicate(timeout=15)
        assert p.returncode == 0, err
        results.append(out.strip())

    assert results.count("WON") == 1
    assert sum(1 for r in results if r.startswith("REJECTED:")) == 3
    assert mem.consistency.current_epoch() == 2
    assert t.read_json("02 - Shared Business Knowledge/KB-000500.json")["record_version"] == 2


def test_terminated_writer_process_lease_recovered_immediately(tmp_path: Path):
    """If a writer OS process is killed (SIGKILL) while holding the lease, another instance recovers it."""
    drive_dir = tmp_path / "kill_drive"
    t = LocalDirectoryDriveTransport(drive_dir)
    repo_root = _repo_root()
    holder_code = (
        "import sys, time\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {repo_root!r})\n"
        "from integrations.google_drive.transport import LocalDirectoryDriveTransport\n"
        "t = LocalDirectoryDriveTransport(Path(sys.argv[1]))\n"
        "t.writer_lock.acquire('crashed-writer', ttl_seconds=60.0)\n"
        "print('LOCKED', flush=True)\n"
        "time.sleep(60)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", holder_code, str(drive_dir)],
        stdout=subprocess.PIPE,
        text=True,
    )
    assert proc.stdout is not None
    assert proc.stdout.readline().strip() == "LOCKED"

    # While alive, another writer is blocked
    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    mem = MemoryService(t, authenticator=auth)
    with pytest.raises(ConcurrencyConflictError, match="lease held"):
        mem.create_record(
            "02 - Shared Business Knowledge",
            "knowledge",
            _make_kb("KB-000600", "Should wait for lock."),
            actor=cos,
        )

    # Terminate writer process abruptly
    proc.kill()
    proc.wait(timeout=5)
    time.sleep(0.05)

    # Second writer reclaims dead-PID lease and commits cleanly
    res = mem.create_record(
        "02 - Shared Business Knowledge",
        "knowledge",
        _make_kb("KB-000600", "Committed after crashed writer recovery."),
        actor=cos,
    )
    assert res.verified is True
    assert mem.consistency.current_epoch() == 1


def test_failed_epoch_persistence_rolls_back_create_update_and_promotion(
    monkeypatch: pytest.MonkeyPatch,
):
    """If bump_epoch fails mid-commit, compensation restores exact prior state across create/update/promotion."""
    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    ci = auth.issue("agent-customer-intelligence")
    transport = InMemoryTestDriveTransport()
    seed_source(
        transport,
        "EVD-000001",
        "08 - Research and Evidence/Raw Research/EVD-000001.json",
        classification="internal",
    )
    audit = DriveAuditLogger(transport)
    mem = MemoryService(transport, authenticator=auth, audit_logger=audit)

    # 1. Fail epoch write on create -> KB-000701 must NOT remain persisted
    orig_write = transport.write_json

    def _fail_epoch(path: str, payload: dict[str, Any]) -> None:
        if path == MEMORY_EPOCH_PATH:
            raise DriveMemoryError("Simulated epoch write failure")
        return orig_write(path, payload)

    monkeypatch.setattr(transport, "write_json", _fail_epoch)
    with pytest.raises(DriveMemoryError, match="Simulated epoch write failure"):
        mem.create_record(
            "02 - Shared Business Knowledge",
            "knowledge",
            _make_kb("KB-000701", "Should roll back on epoch failure."),
            actor=cos,
        )
    assert not transport.exists("02 - Shared Business Knowledge/KB-000701.json")
    assert mem.consistency.current_epoch() == 0

    # 2. Seed v1 cleanly, then fail epoch write on update -> v1 must be restored
    monkeypatch.setattr(transport, "write_json", orig_write)
    kb_v1 = _make_kb("KB-000701", "Stable v1 statement.")
    mem.create_record("02 - Shared Business Knowledge", "knowledge", kb_v1, actor=cos)
    assert mem.consistency.current_epoch() == 1

    monkeypatch.setattr(transport, "write_json", _fail_epoch)
    with pytest.raises(DriveMemoryError, match="Simulated epoch write failure"):
        mem.update_record(
            "02 - Shared Business Knowledge",
            "knowledge",
            "KB-000701",
            {**kb_v1, "record_version": 2, "statement": "Should revert to v1."},
            expected_version=1,
            actor=cos,
        )
    reloaded = transport.read_json("02 - Shared Business Knowledge/KB-000701.json")
    assert reloaded["record_version"] == 1
    assert reloaded["statement"] == "Stable v1 statement."
    assert mem.consistency.current_epoch() == 1

    # 3. Fail epoch write on observation promotion -> KB-* deleted, PRM-* and OBS-* reverted
    monkeypatch.setattr(transport, "write_json", orig_write)
    obs = mem.learning.capture_observation(
        actor=ci,
        observation_type="new_fact",
        title="Compensation test obs",
        summary="Sound walls anchor phoneme-grapheme mapping reliably.",
        source_task_id="TASK-000701",
        source_run_id="RUN-701",
        confidence=0.92,
        evidence_refs=["EVD-000001"],
    )
    prm = mem.learning.evaluate_candidate(obs["id"], actor=cos)["proposal"]
    mem.learning.review_promotion(prm["id"], decision="approved", actor=cos, notes="Approved")

    monkeypatch.setattr(transport, "write_json", _fail_epoch)
    with pytest.raises(DriveMemoryError, match="Simulated epoch write failure"):
        mem.learning.promote_approved_proposal(prm["id"], actor=cos)

    prm_after = transport.read_json(f"11 - Staging and Review/Observation Promotions/{prm['id']}.json")
    obs_after = transport.read_json(f"06 - Performance and Learning/Observations/{obs['id']}.json")
    assert prm_after["status"] == "approved"
    assert obs_after["promotion_state"] == "approved"
    assert not transport.exists("02 - Shared Business Knowledge/KB-000702.json")


def test_cross_instance_cache_invalidation_and_stale_context_detection():
    """Mutations invalidate cache and verify_context_freshness catches stale epochs."""
    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    transport = InMemoryTestDriveTransport()
    shared_cache = MemoryCache()
    mem_a = MemoryService(transport, authenticator=auth, cache=shared_cache)
    mem_b = MemoryService(transport, authenticator=auth, cache=shared_cache)

    mem_a.create_record(
        "02 - Shared Business Knowledge",
        "knowledge",
        _make_kb("KB-000801", "Cached initial guidance."),
        actor=cos,
    )
    req = RetrievalRequest(query="Cached initial", knowledge_ids=["KB-000801"])
    r1 = mem_b.retrieve_context(req, caller=cos)
    assert r1.cache_hit is False
    r2 = mem_b.retrieve_context(req, caller=cos)
    assert r2.cache_hit is True
    held_epoch = mem_b.consistency.current_epoch()

    # Update via mem_a invalidates shared cache and advances epoch
    kb_v1 = transport.read_json("02 - Shared Business Knowledge/KB-000801.json")
    mem_a.update_record(
        "02 - Shared Business Knowledge",
        "knowledge",
        "KB-000801",
        {**kb_v1, "record_version": 2, "statement": "Fresh updated guidance."},
        expected_version=1,
        actor=cos,
    )
    r3 = mem_b.retrieve_context(req, caller=cos)
    assert r3.cache_hit is False

    freshness = mem_b.consistency.verify_context_freshness(
        held_epoch=held_epoch, record_ids=["KB-000801"], caller=cos
    )
    assert freshness["fresh"] is False
    assert freshness["current_epoch"] == held_epoch + 1


def test_non_atomic_transport_without_writer_lock_fails_closed():
    """A transport lacking an atomic WriterLockBackend fails closed on governed writes."""

    class _BareTransport:
        def __init__(self) -> None:
            self._data: dict[str, dict[str, Any]] = {}

        def exists(self, path: str) -> bool:
            return path in self._data

        def read_json(self, path: str) -> dict[str, Any]:
            return self._data[path]

        def write_json(self, path: str, payload: dict[str, Any]) -> None:
            self._data[path] = payload

        def list_paths(self, prefix: str) -> list[str]:
            return [p for p in self._data if p.startswith(prefix)]

    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    mem = MemoryService(_BareTransport(), authenticator=auth)  # type: ignore[arg-type]

    with pytest.raises(ConcurrencyConflictError, match="requires an atomic WriterLockBackend"):
        mem.create_record(
            "02 - Shared Business Knowledge",
            "knowledge",
            _make_kb("KB-000999", "Must fail closed without atomic lock."),
            actor=cos,
        )


def test_lease_expiration_and_foreign_release_rejection(tmp_path: Path):
    """Expired lease is reclaimed by another actor; foreign release of live lease is denied."""
    lock = AtomicFileLeaseLock(tmp_path / "exp.lock")
    lease_a = lock.acquire("agent-a", ttl_seconds=0.1)
    with pytest.raises(PermissionDeniedError, match="another writer"):
        lock.release(lease_a.lease_id, holder="agent-b")
    time.sleep(0.15)
    lease_b = lock.acquire("agent-b", ttl_seconds=5.0)
    assert lease_b.holder == "agent-b"
    assert lease_b.fencing_token > lease_a.fencing_token
    lock.release(lease_b.lease_id, holder="agent-b")


def test_stale_epoch_rejection_on_coordinator():
    """Updating with a stale epoch is denied with StaleContextError."""
    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    transport = InMemoryTestDriveTransport()
    mem = MemoryService(transport, authenticator=auth)
    kb = _make_kb("KB-000950", "Epoch guard test.")
    mem.create_record("02 - Shared Business Knowledge", "knowledge", kb, actor=cos)
    with pytest.raises(StaleContextError):
        mem.update_record(
            "02 - Shared Business Knowledge",
            "knowledge",
            "KB-000950",
            {**kb, "record_version": 2, "statement": "Stale attempt."},
            expected_version=1,
            actor=cos,
            expected_consistency_epoch=0,
        )
    # Explicit coordinator reference sanity
    assert isinstance(mem.consistency, CrossAgentConsistencyCoordinator)
    assert os.getpid() > 0
