"""Cross-platform and Windows compatibility tests for locking and MemoryService (PR #34)."""

from __future__ import annotations

import ast
import sys
import types
from pathlib import Path
from typing import Any

import pytest

from core.exceptions import ConcurrencyConflictError, PermissionDeniedError
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import LocalDirectoryDriveTransport
from services.memory_service import MemoryService
from services.writer_lock import AtomicFileLeaseLock

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_no_unconditional_top_level_fcntl_imports():
    """Verify no module in core/, services/, integrations/, scripts/, or tests/ imports fcntl unconditionally."""
    offenders: list[str] = []
    for folder in ("core", "services", "integrations", "scripts", "tests"):
        root = REPO_ROOT / folder
        if not root.is_dir():
            continue
        for py_file in sorted(root.rglob("*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in tree.body:
                if isinstance(node, ast.Import):
                    if any(alias.name == "fcntl" for alias in node.names):
                        offenders.append(f"{py_file.relative_to(REPO_ROOT)}:{node.lineno}")
                elif isinstance(node, ast.ImportFrom) and node.module == "fcntl":
                    offenders.append(f"{py_file.relative_to(REPO_ROOT)}:{node.lineno}")
    assert offenders == [], f"Found unconditional top-level fcntl imports: {offenders}"


def test_memory_service_and_atomic_lock_work_without_fcntl_simulated_windows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Simulate Windows (fcntl absent, os.name == 'nt', mock msvcrt) and exercise MemoryService."""
    # Block fcntl import completely
    monkeypatch.setitem(sys.modules, "fcntl", None)  # type: ignore[arg-type]

    # Provide minimal mock msvcrt module for Windows fd locking path
    locked_fds: set[int] = set()
    fake_msvcrt = types.ModuleType("msvcrt")
    fake_msvcrt.LK_NBLCK = 1  # type: ignore[attr-defined]
    fake_msvcrt.LK_UNLCK = 0  # type: ignore[attr-defined]

    def _fake_locking(fd: int, mode: int, _nbytes: int) -> None:
        if mode == fake_msvcrt.LK_NBLCK:
            if fd in locked_fds:
                raise OSError("already locked")
            locked_fds.add(fd)
        elif mode == fake_msvcrt.LK_UNLCK:
            locked_fds.discard(fd)

    fake_msvcrt.locking = _fake_locking  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "msvcrt", fake_msvcrt)

    # Patch platform lock dispatchers to exercise the mock msvcrt path without mutating global os.name
    # (mutating os.name breaks stdlib pathlib.Path instantiation on Linux).
    import os

    def _win_try_lock(fd: int) -> None:
        os.lseek(fd, 0, os.SEEK_SET)
        fake_msvcrt.locking(fd, fake_msvcrt.LK_NBLCK, 1)  # type: ignore[attr-defined]

    def _win_release_lock(fd: int) -> None:
        os.lseek(fd, 0, os.SEEK_SET)
        fake_msvcrt.locking(fd, fake_msvcrt.LK_UNLCK, 1)  # type: ignore[attr-defined]

    monkeypatch.setattr("services.writer_lock._try_platform_fd_lock", _win_try_lock)
    monkeypatch.setattr("services.writer_lock._release_platform_fd_lock", _win_release_lock)
    monkeypatch.setattr("services.writer_lock.is_pid_alive", lambda pid: pid == os.getpid())

    auth = ActorAuthenticator(secret=b"windows-compat-test-secret-0123456789abcd!")
    cos = auth.issue("agent-chief-of-staff")
    transport = LocalDirectoryDriveTransport(tmp_path / "drive")
    mem = MemoryService(transport, authenticator=auth)

    kb_v1: dict[str, Any] = {
        "id": "KB-000301",
        "schema_version": "1.1.0",
        "title": "Windows Compatibility KB",
        "status": "active",
        "created_at": "2026-12-20T00:00:00Z",
        "updated_at": "2026-12-20T00:00:00Z",
        "created_by": "agent-chief-of-staff",
        "owner": "agent-chief-of-staff",
        "approval_status": "approved",
        "validation_status": "validated",
        "related_records": [],
        "evidence_refs": [],
        "record_version": 1,
        "category": "product_intelligence",
        "statement": "Windows locking works without fcntl.",
        "confidence_level": "high",
        "next_review_date": "2027-01-01",
        "classification": "internal",
    }
    res1 = mem.create_record("02 - Shared Business Knowledge", "knowledge", kb_v1, actor=cos)
    assert res1.verified is True
    assert mem.consistency.current_epoch() == 1

    kb_v2 = {**kb_v1, "record_version": 2, "statement": "Updated on simulated Windows."}
    res2 = mem.update_record(
        "02 - Shared Business Knowledge",
        "knowledge",
        "KB-000301",
        kb_v2,
        expected_version=1,
        actor=cos,
    )
    assert res2.record_version == 2
    assert mem.consistency.current_epoch() == 2

    # Lease acquire, renew, foreign release denial, and release succeed without open handle conflicts
    lease = mem.consistency.acquire_lease(actor_id="agent-chief-of-staff", ttl_seconds=10.0)
    with pytest.raises(PermissionDeniedError, match="another writer"):
        mem.consistency.release_lease(lease.lease_id, actor_id="agent-customer-intelligence")
    renewed = mem.consistency.renew_lease(
        lease.lease_id, actor_id="agent-chief-of-staff", extend_seconds=20.0
    )
    assert renewed["lease_id"] == lease.lease_id
    mem.consistency.release_lease(lease.lease_id, actor_id="agent-chief-of-staff")


def test_atomic_file_lease_reclaims_dead_pid_and_expired_lease(tmp_path: Path):
    """Stale leases from dead PIDs or expired TTLs are reclaimed atomically."""
    lock_path = tmp_path / "writer.lock"
    lock = AtomicFileLeaseLock(lock_path)

    # Inject a dead-PID lease
    lock.acquire("ghost-agent", ttl_seconds=60.0)
    import json

    raw = json.loads(lock_path.read_text(encoding="utf-8"))
    raw["pid"] = 999999  # non-existent PID
    lock_path.write_text(json.dumps(raw), encoding="utf-8")

    # New writer reclaims dead-PID lease cleanly
    reclaimed = lock.acquire("live-agent", ttl_seconds=30.0)
    assert reclaimed.holder == "live-agent"
    assert reclaimed.fencing_token >= 2

    # Active lease blocks a competing writer
    with pytest.raises(ConcurrencyConflictError, match="lease held"):
        lock.acquire("competing-agent", ttl_seconds=30.0)

    lock.release(reclaimed.lease_id, holder="live-agent")
    assert not lock_path.exists()


def test_native_platform_memory_service_and_compensation(tmp_path: Path):
    """Native unmocked locking, MemoryService init, and compensation (runs natively on Windows CI)."""
    import json

    from core.exceptions import DriveMemoryError
    from services.consistency_service import MEMORY_EPOCH_PATH

    auth = ActorAuthenticator(secret=b"windows-native-ci-secret-0123456789abcdef!")
    cos = auth.issue("agent-chief-of-staff")
    transport = LocalDirectoryDriveTransport(tmp_path / "native_drive")
    mem = MemoryService(transport, authenticator=auth, lock_wait_timeout_seconds=10.0)

    kb_v1: dict[str, Any] = {
        "id": "KB-000401",
        "schema_version": "1.1.0",
        "title": "Native Cross-Platform KB",
        "status": "active",
        "created_at": "2026-12-20T00:00:00Z",
        "updated_at": "2026-12-20T00:00:00Z",
        "created_by": "agent-chief-of-staff",
        "owner": "agent-chief-of-staff",
        "approval_status": "approved",
        "validation_status": "validated",
        "related_records": [],
        "evidence_refs": [],
        "record_version": 1,
        "category": "product_intelligence",
        "statement": "Native locking and compensation work cleanly.",
        "confidence_level": "high",
        "next_review_date": "2027-01-01",
        "classification": "internal",
    }
    res = mem.create_record("02 - Shared Business Knowledge", "knowledge", kb_v1, actor=cos)
    assert res.verified is True
    assert mem.consistency.current_epoch() == 1

    # Verify compensation reverts v2 back to v1 on simulated epoch failure
    orig_write = transport.write_json

    def _fail_epoch(path: str, payload: dict[str, Any], *, fencing_token: int | None = None) -> None:
        if path == MEMORY_EPOCH_PATH:
            raise DriveMemoryError("Simulated native epoch failure")
        return orig_write(path, payload, fencing_token=fencing_token)

    transport.write_json = _fail_epoch  # type: ignore[method-assign]
    with pytest.raises(DriveMemoryError, match="Simulated native epoch failure"):
        mem.update_record(
            "02 - Shared Business Knowledge",
            "knowledge",
            "KB-000401",
            {**kb_v1, "record_version": 2, "statement": "Should roll back cleanly."},
            expected_version=1,
            actor=cos,
        )
    transport.write_json = orig_write  # type: ignore[method-assign]
    persisted = json.loads(
        (tmp_path / "native_drive" / "02 - Shared Business Knowledge" / "KB-000401.json").read_text(
            encoding="utf-8"
        )
    )
    assert persisted["record_version"] == 1
    assert mem.consistency.current_epoch() == 1

