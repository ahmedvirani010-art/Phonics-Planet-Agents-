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

    def _fail_epoch(path: str, payload: dict[str, Any], *, fencing_token: int | None = None) -> None:
        if path == MEMORY_EPOCH_PATH:
            raise DriveMemoryError("Simulated epoch write failure")
        return orig_write(path, payload, fencing_token=fencing_token)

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


# --- Finding 1: Lease auto-renewal, timeout, pre-commit check & fencing enforcement ---


def test_long_running_transaction_auto_renews_lease_past_original_ttl(tmp_path: Path):
    """A transaction exceeding original TTL (2.5x) commits cleanly when auto_renew_lease=True."""
    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    transport = LocalDirectoryDriveTransport(tmp_path / "renew_drive")
    mem = MemoryService(
        transport,
        authenticator=auth,
        lease_ttl_seconds=0.25,
        auto_renew_lease=True,
        lease_renew_interval_seconds=0.06,
    )
    mem.create_record(
        "02 - Shared Business Knowledge",
        "knowledge",
        _make_kb("KB-003001", "Initial record."),
        actor=cos,
    )

    def _slow_mutation(tx: Any) -> str:
        # Hold lease for >2.5x original TTL; heartbeat must keep it alive
        time.sleep(0.65)
        tx.write_json(
            "02 - Shared Business Knowledge/KB-003002.json",
            _make_kb("KB-003002", "Committed after automatic renewal."),
        )
        return "KB-003002"

    res, new_epoch = mem.consistency.execute_mutation(
        actor_id=cos.agent_id,
        operation="slow_write",
        resource_type="knowledge",
        resource_id="KB-003002",
        classification="internal",
        fn=_slow_mutation,
        advance_epoch=True,
    )
    assert res == "KB-003002"
    assert new_epoch == 2
    assert transport.exists("02 - Shared Business Knowledge/KB-003002.json")


def test_transaction_timeout_aborts_long_running_mutation(tmp_path: Path):
    """A mutation exceeding transaction_timeout_seconds is aborted and rolled back cleanly."""
    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    transport = LocalDirectoryDriveTransport(tmp_path / "timeout_drive")
    mem = MemoryService(
        transport,
        authenticator=auth,
        lease_ttl_seconds=1.0,
        auto_renew_lease=True,
        transaction_timeout_seconds=0.20,
    )

    def _too_slow(tx: Any) -> None:
        time.sleep(0.40)
        tx.write_json(
            "02 - Shared Business Knowledge/KB-003009.json",
            _make_kb("KB-003009", "Must never commit."),
        )

    with pytest.raises(ConcurrencyConflictError, match="maximum timeout"):
        mem.consistency.execute_mutation(
            actor_id=cos.agent_id,
            operation="slow_write",
            resource_type="knowledge",
            resource_id="KB-003009",
            classification="internal",
            fn=_too_slow,
            advance_epoch=True,
        )
    assert not transport.exists("02 - Shared Business Knowledge/KB-003009.json")
    assert mem.consistency.current_epoch() == 0


def test_expired_writer_cannot_commit_after_newer_writer_acquires_lease(tmp_path: Path):
    """Expired writer A (token=1) cannot commit or roll back over newer writer B (token=2)."""
    auth = ActorAuthenticator(secret=SECRET)
    cos = auth.issue("agent-chief-of-staff")
    transport = LocalDirectoryDriveTransport(tmp_path / "fenced_drive")
    mem_a = MemoryService(
        transport,
        authenticator=auth,
        lease_ttl_seconds=0.15,
        auto_renew_lease=False,
    )
    mem_b = MemoryService(
        transport,
        authenticator=auth,
        lease_ttl_seconds=5.0,
        auto_renew_lease=True,
    )
    mem_b.create_record(
        "02 - Shared Business Knowledge",
        "knowledge",
        _make_kb("KB-003010", "Initial v1."),
        actor=cos,
    )
    assert mem_b.consistency.current_epoch() == 1

    writer_a_paused = threading.Event()
    writer_b_committed = threading.Event()
    writer_a_error: list[BaseException] = []

    def _writer_a() -> None:
        try:
            def _mut(tx: Any) -> None:
                writer_a_paused.set()
                assert writer_b_committed.wait(timeout=5.0)
                # Attempt to overwrite B's newer commit using stale lease & fencing token
                tx.write_json(
                    "02 - Shared Business Knowledge/KB-003010.json",
                    _make_kb("KB-003010", "STALE WRITER A OVERWRITE", version=2),
                )

            mem_a.consistency.execute_mutation(
                actor_id=cos.agent_id,
                operation="stale_write",
                resource_type="knowledge",
                resource_id="KB-003010",
                classification="internal",
                fn=_mut,
                advance_epoch=True,
            )
        except BaseException as exc:  # noqa: BLE001
            writer_a_error.append(exc)

    t_a = threading.Thread(target=_writer_a)
    t_a.start()
    assert writer_a_paused.wait(timeout=5.0)
    # Wait past Writer A's 0.15s lease TTL
    time.sleep(0.25)

    # Writer B legitimately acquires a newer lease (higher fencing token) and commits v2
    kb_v1 = transport.read_json("02 - Shared Business Knowledge/KB-003010.json")
    mem_b.update_record(
        "02 - Shared Business Knowledge",
        "knowledge",
        "KB-003010",
        {**kb_v1, "record_version": 2, "statement": "NEW WRITER B CANONICAL V2"},
        expected_version=1,
        actor=cos,
    )
    writer_b_committed.set()
    t_a.join(timeout=5.0)

    assert len(writer_a_error) == 1
    assert isinstance(writer_a_error[0], ConcurrencyConflictError)
    # Writer B's canonical v2 and epoch remain intact
    final = transport.read_json("02 - Shared Business Knowledge/KB-003010.json")
    assert final["record_version"] == 2
    assert final["statement"] == "NEW WRITER B CANONICAL V2"
    assert mem_b.consistency.current_epoch() == 2


def test_persistence_boundary_rejects_stale_fencing_token_directly(tmp_path: Path):
    """Both InMemoryTestDriveTransport and LocalDirectoryDriveTransport reject stale fencing tokens."""
    for transport in (
        InMemoryTestDriveTransport(),
        LocalDirectoryDriveTransport(tmp_path / "hw_drive"),
    ):
        transport.write_json(
            "02 - Shared Business Knowledge/KB-003020.json",
            _make_kb("KB-003020", "Token 2 commit."),
            fencing_token=2,
        )
        assert transport.highwater_fencing_token == 2
        with pytest.raises(ConcurrencyConflictError, match="Stale fencing token"):
            transport.write_json(
                "02 - Shared Business Knowledge/KB-003020.json",
                _make_kb("KB-003020", "Stale token 1 overwrite."),
                fencing_token=1,
            )
        persisted = transport.read_json("02 - Shared Business Knowledge/KB-003020.json")
        assert persisted["statement"] == "Token 2 commit."


# --- Finding 2: Owner-aware control guard recovery ---


def test_control_mutex_preserves_live_delayed_process_past_5s(tmp_path: Path):
    """A live process holding a guard file older than 5 seconds MUST NOT lose ownership."""
    lock_path = tmp_path / "live_guard.lock"
    lock = AtomicFileLeaseLock(lock_path)

    with lock._control_mutex(timeout_seconds=1.0):
        # Backdate guard mtime by 15 seconds to simulate a live but delayed process
        old_time = time.time() - 15.0
        os.utime(lock._guard_path, (old_time, old_time))
        original_guard = lock._guard_path.read_text(encoding="utf-8")

        # Competing caller MUST respect live PID and fail with timeout instead of stealing guard
        competing = AtomicFileLeaseLock(lock_path)
        with (
            pytest.raises(ConcurrencyConflictError, match="Timed out acquiring lock control guard"),
            competing._control_mutex(timeout_seconds=0.15),
        ):
            pytest.fail("Competing caller must never steal a live process's control guard!")

        # Original live holder still owns its exact guard file
        assert lock._guard_path.is_file()
        assert lock._guard_path.read_text(encoding="utf-8") == original_guard

    assert not lock._guard_path.exists()


def test_control_mutex_reclaims_terminated_process_guard(tmp_path: Path):
    """If a process holding the control guard is killed, the next caller reclaims it cleanly."""
    import json
    import socket

    lock_path = tmp_path / "dead_guard.lock"
    lock = AtomicFileLeaseLock(lock_path)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    # Seed a guard owned by a guaranteed dead PID on this host
    dead_guard = {
        "guard_id": "GRD-DEADPROCESS1",
        "pid": 999999,
        "hostname": socket.gethostname(),
        "acquired_at": "2026-12-20T00:00:00Z",
    }
    lock._guard_path.write_text(json.dumps(dead_guard), encoding="utf-8")

    with lock._control_mutex(timeout_seconds=1.0):
        assert lock._guard_path.is_file()
        live_data = json.loads(lock._guard_path.read_text(encoding="utf-8"))
        assert live_data["pid"] == os.getpid()
        assert live_data["guard_id"] != "GRD-DEADPROCESS1"

    assert not lock._guard_path.exists()


def test_control_mutex_simultaneous_recovery_preserves_fencing_counter_integrity(tmp_path: Path):
    """6 simultaneous callers recovering a dead guard produce strictly monotonic unique fencing tokens."""
    import json
    import socket

    lock_path = tmp_path / "race_guard.lock"
    lock = AtomicFileLeaseLock(lock_path)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    dead_guard = {
        "guard_id": "GRD-DEADSIMUL001",
        "pid": 999998,
        "hostname": socket.gethostname(),
        "acquired_at": "2026-12-20T00:00:00Z",
    }
    lock._guard_path.write_text(json.dumps(dead_guard), encoding="utf-8")

    barrier = threading.Barrier(6)

    def _acquire_and_release(idx: int) -> int:
        local_lock = AtomicFileLeaseLock(lock_path)
        barrier.wait(timeout=5.0)
        lease = local_lock.acquire(f"recoverer-{idx}", ttl_seconds=5.0, wait_timeout_seconds=10.0)
        token = lease.fencing_token
        local_lock.release(lease.lease_id, holder=f"recoverer-{idx}")
        return token

    with ThreadPoolExecutor(max_workers=6) as pool:
        tokens = sorted(pool.map(_acquire_and_release, range(6)))

    assert tokens == [1, 2, 3, 4, 5, 6]
    assert not lock._guard_path.exists()
    assert not lock._reclaim_path.exists()


# --- Finding 3: Single-writer production topology ---


def test_single_writer_topology_blocks_independent_agent_bypass_and_unavailable_writer(
    tmp_path: Path,
):
    """Readers cannot write, executors cannot be bypassed directly, and unavailable writer fails closed."""
    from types import SimpleNamespace

    from integrations.google_drive.exceptions import DriveUnavailableError
    from integrations.google_drive.transport import (
        GDriveCliWriteExecutor,
        SingleWriterDriveTransport,
    )

    calls: list[list[str]] = []

    def _fake_runner(cmd: list[str], **_kwargs: Any) -> Any:
        calls.append(cmd)
        return SimpleNamespace(returncode=0, stdout="{}", stderr="")

    base_read = InMemoryTestDriveTransport(
        initial_files={"02 - Shared Business Knowledge/KB-004001.json": _make_kb("KB-004001", "v1")}
    )
    executor = GDriveCliWriteExecutor(
        file_id_map={"02 - Shared Business Knowledge/KB-004001.json": "drive-file-4001"},
        runner=_fake_runner,
    )
    lock = AtomicFileLeaseLock(tmp_path / "prod_writer.lock")

    # 1. Independent agent reader transport can read but cannot write or delete
    reader_transport = SingleWriterDriveTransport(base_read, role="reader")
    assert reader_transport.read_json("02 - Shared Business Knowledge/KB-004001.json")["id"] == "KB-004001"
    with pytest.raises(PermissionDeniedError, match="read-only"):
        reader_transport.write_json(
            "02 - Shared Business Knowledge/KB-004001.json",
            _make_kb("KB-004001", "illegal reader write"),
        )
    with pytest.raises(PermissionDeniedError, match="read-only"):
        reader_transport.delete("02 - Shared Business Knowledge/KB-004001.json")

    # 2. Designated writer binds capability token; direct executor bypass is denied
    writer_transport = SingleWriterDriveTransport(
        base_read,
        role="writer",
        write_executor=executor,
        writer_lock=lock,
    )
    with pytest.raises(PermissionDeniedError, match="bypass denied"):
        executor(
            "02 - Shared Business Knowledge/KB-004001.json",
            _make_kb("KB-004001", "direct bypass"),
        )

    # 3. Writer without active lease fails closed
    with pytest.raises(ConcurrencyConflictError, match="active lease"):
        writer_transport.write_json(
            "02 - Shared Business Knowledge/KB-004001.json",
            _make_kb("KB-004001", "no lease"),
        )

    # 4. Writer with active lease succeeds and enforces monotonic fencing tokens
    lease_1 = lock.acquire("prod-writer-host", ttl_seconds=10.0)
    writer_transport.write_json(
        "02 - Shared Business Knowledge/KB-004001.json",
        _make_kb("KB-004001", "valid fenced write"),
        lease=lease_1,
    )
    assert len(calls) == 1
    assert writer_transport.highwater_fencing_token == lease_1.fencing_token

    # Unavailable writer fails closed with DriveUnavailableError (no fallback write)
    writer_transport.writer_available = False
    with pytest.raises(DriveUnavailableError, match="unavailable"):
        writer_transport.write_json(
            "02 - Shared Business Knowledge/KB-004001.json",
            _make_kb("KB-004001", "while unavailable"),
            lease=lease_1,
        )
    assert len(calls) == 1
    lock.release(lease_1.lease_id, holder="prod-writer-host")

