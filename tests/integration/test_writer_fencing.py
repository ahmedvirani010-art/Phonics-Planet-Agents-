"""Stale-writer fencing on the production Google Drive path (MEM-08, PR #34).

A fake shared Drive and a fake `gdrive` runner stand in for the real service. Every test asks
one question: can a writer whose lease was lost still change Drive after failover?
"""

from __future__ import annotations

import copy
import json
import os
import signal
import subprocess
import sys
import textwrap
import threading
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import services.writer_lock as writer_lock_module
from core.exceptions import (
    ConcurrencyConflictError,
    DriveUnavailableError,
    PermissionDeniedError,
)
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import (
    GDriveCliWriteExecutor,
    GovernedGDriveWriter,
    SingleWriterDriveTransport,
)
from services.consistency_service import TransactionCompensationLog
from services.memory_service import MemoryService
from services.writer_lock import (
    AtomicFileLeaseLock,
    InMemoryAtomicLeaseLock,
    ManagedLeaseSession,
    TrackedLeaseLock,
    held_leases,
    writer_lease,
)

REPO = Path(__file__).resolve().parents[2]
AUDIT = "10 - Governance/Audit Log"
PATH = "02 - Shared Business Knowledge/KB-005001.json"
FOLDERS = {PATH.rsplit("/", 1)[0]: "folder-kb"}
OLD, NEW = {"by": "OLD"}, {"by": "NEW"}


class SharedDrive:
    """One remote Drive seen by every host. It applies whatever arrives, like the real CLI path."""

    def __init__(self) -> None:
        self.files: dict[str, dict[str, Any]] = {}
        self.log: list[tuple[str, Any]] = []
        self.during_delete: Any = None

    def read_json(self, path: str) -> dict[str, Any]:
        if path not in self.files:
            raise FileNotFoundError(path)
        return copy.deepcopy(self.files[path])

    def exists(self, path: str) -> bool:
        return path in self.files

    def list_paths(self, prefix: str) -> list[str]:
        return sorted(p for p in self.files if p.startswith(prefix))

    def delete(self, path: str, *, fencing_token: int | None = None) -> None:
        if self.during_delete is not None:
            self.during_delete()
        self.files.pop(path, None)

    def runner(self, during: Any = None) -> Any:
        """Fake `gdrive`; `during` runs after the command starts and before Drive applies it."""

        def run(cmd: list[str], **_kwargs: Any) -> Any:
            payload = json.loads(Path(cmd[cmd.index("--file") + 1]).read_text(encoding="utf-8"))
            if during is not None:
                during()
            self.files[cmd[3]] = payload
            self.log.append((cmd[3], payload))
            return SimpleNamespace(returncode=0, stdout="{}", stderr="")

        return run


class AnyId(dict):
    """File-ID map where every path is its own Drive ID."""

    def get(self, key: str, default: Any = None) -> str:
        return key


def writer_host(
    drive: SharedDrive, lock: Any, *, during: Any = None, timeout: int = 30
) -> SingleWriterDriveTransport:
    return SingleWriterDriveTransport(
        drive,
        role="writer",
        writer_lock=lock,
        write_executor=GDriveCliWriteExecutor(
            AnyId(), runner=drive.runner(during), timeout_seconds=timeout
        ),
    )


def in_other_thread(fn: Any) -> Any:
    """Run `fn` as a different writer: leases belong to the thread that acquired them."""
    box: list[Any] = []
    thread = threading.Thread(target=lambda: box.append(fn()))
    thread.start()
    thread.join(timeout=10)
    assert box, "helper thread failed"
    return box[0]


def failover(lock: Any) -> tuple[Any, Any]:
    """The old writer's lease expires, then a new writer takes over."""
    old = lock.acquire("old", ttl_seconds=0.05)
    time.sleep(0.08)
    return old, in_other_thread(lambda: lock.acquire("new", ttl_seconds=30))


@pytest.fixture(params=["file", "memory"])
def lock(request: pytest.FixtureRequest, tmp_path: Path) -> Any:
    if request.param == "file":
        return AtomicFileLeaseLock(tmp_path / "writer.lock")
    return InMemoryAtomicLeaseLock()


# --- Stale credentials after failover ---


def test_old_token_is_refused_on_another_host(lock: Any) -> None:
    drive = SharedDrive()
    old_host, new_host = writer_host(drive, lock), writer_host(drive, lock)
    old, new = failover(lock)
    new_host.write_json(PATH, NEW, fencing_token=new.fencing_token)
    with pytest.raises(ConcurrencyConflictError):
        old_host.write_json(PATH, OLD, fencing_token=old.fencing_token)
    assert drive.files[PATH] == NEW


def test_old_token_is_refused_before_the_new_writer_writes(lock: Any) -> None:
    drive = SharedDrive()
    host = writer_host(drive, lock)
    old, _new = failover(lock)
    with pytest.raises(ConcurrencyConflictError):
        host.write_json(PATH, OLD, fencing_token=old.fencing_token)
    assert drive.log == []


def test_old_lease_object_is_refused(lock: Any) -> None:
    drive = SharedDrive()
    old, _new = failover(lock)
    with pytest.raises(ConcurrencyConflictError):
        writer_host(drive, lock).write_json(PATH, OLD, lease=old)
    assert drive.log == []


def test_expired_token_is_refused_even_with_no_successor(lock: Any) -> None:
    drive = SharedDrive()
    old = lock.acquire("old", ttl_seconds=0.05)
    time.sleep(0.08)
    with pytest.raises(ConcurrencyConflictError):
        writer_host(drive, lock).write_json(PATH, OLD, fencing_token=old.fencing_token)
    assert drive.log == []


def test_write_without_a_token_never_borrows_another_writers_lease(lock: Any) -> None:
    drive = SharedDrive()
    host = writer_host(drive, lock)
    failover(lock)
    with pytest.raises(ConcurrencyConflictError):
        host.write_json(PATH, OLD)
    assert drive.log == []


def test_write_without_a_token_uses_the_callers_own_live_lease(lock: Any) -> None:
    drive = SharedDrive()
    host = writer_host(drive, lock)
    lease = lock.acquire("me", ttl_seconds=30)
    host.write_json(PATH, NEW)
    assert drive.files[PATH] == NEW
    lock.release(lease.lease_id, holder="me")
    with pytest.raises(ConcurrencyConflictError):
        host.write_json(PATH, OLD)
    assert drive.files[PATH] == NEW


@pytest.mark.parametrize("give_token", [True, False])
def test_delete_is_fenced_like_a_write(lock: Any, give_token: bool) -> None:
    drive = SharedDrive()
    drive.files[PATH] = NEW
    old, new = failover(lock)
    host = writer_host(drive, lock)
    with pytest.raises(ConcurrencyConflictError):
        host.delete(PATH, fencing_token=old.fencing_token if give_token else None)
    assert drive.files[PATH] == NEW
    host.delete(PATH, fencing_token=new.fencing_token)
    assert PATH not in drive.files


# --- Failover while a write is in progress ---


@pytest.mark.parametrize("change", ["write", "delete"])
def test_lease_covers_the_whole_cli_call(lock: Any, change: str) -> None:
    """A lease shorter than the CLI call is extended first, so nobody can take over mid-upload."""
    drive = SharedDrive()
    takeovers: list[str] = []

    def rival() -> None:
        time.sleep(2.2)

        def attempt() -> str:
            try:
                lock.acquire("new", ttl_seconds=30)
            except ConcurrencyConflictError:
                return "refused"
            return "took over"

        takeovers.append(in_other_thread(attempt))

    drive.files[PATH] = NEW
    lock.acquire("old", ttl_seconds=2.0)
    if change == "write":
        writer_host(drive, lock, during=rival).write_json(PATH, OLD)
    else:
        drive.during_delete = rival
        writer_host(drive, lock).delete(PATH)
    assert takeovers == ["refused"]
    assert drive.files.get(PATH) == (OLD if change == "write" else None)
    assert not lock.current_lease().write_window_open(datetime.now(UTC)), "mark left behind"


@pytest.mark.parametrize("change", ["write", "delete"])
def test_lost_lease_during_the_call_is_never_reported_as_success(
    tmp_path: Path, change: str
) -> None:
    """KNOWN LIMIT: Drive has no conditional write, so an upload already sent cannot be recalled.

    The stale write lands here. What the code guarantees is that the caller is told.
    """
    lock_path = tmp_path / "writer.lock"
    lock = AtomicFileLeaseLock(lock_path)
    drive = SharedDrive()

    def lose_lease() -> None:
        lock_path.unlink()
        in_other_thread(lambda: AtomicFileLeaseLock(lock_path).acquire("new", ttl_seconds=30))
        drive.files[PATH] = NEW

    lease = lock.acquire("old", ttl_seconds=30)
    if change == "delete":
        drive.during_delete = lose_lease
        with pytest.raises(ConcurrencyConflictError, match="read back"):
            writer_host(drive, lock).delete(PATH)
        assert PATH not in drive.files
        return
    with pytest.raises(ConcurrencyConflictError, match="read back"):
        writer_host(drive, lock, during=lose_lease).write_json(PATH, OLD, lease=lease)
    assert drive.files[PATH] == OLD


def test_ownership_is_checked_after_the_upload_is_prepared(
    lock: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A writer that stalls while preparing the upload must not send it."""
    drive = SharedDrive()
    host = writer_host(drive, lock)
    lease = lock.acquire("old", ttl_seconds=2.0)
    real_dump = json.dump
    prepared: list[bool] = []

    def slow_dump(*args: Any, **kwargs: Any) -> None:
        real_dump(*args, **kwargs)
        prepared.append(True)
        time.sleep(2.2)
        in_other_thread(lambda: lock.acquire("new", ttl_seconds=30))

    monkeypatch.setattr("integrations.google_drive.transport.json.dump", slow_dump)
    with pytest.raises(ConcurrencyConflictError):
        host.write_json(PATH, OLD, lease=lease)
    assert prepared and drive.log == []


def test_renewal_never_shortens_a_lease(lock: Any) -> None:
    lease = lock.acquire("me", ttl_seconds=60)
    renewed = lock.renew(lease.lease_id, holder="me", ttl_seconds=1)
    assert renewed.expires_at == lease.expires_at


def test_token_must_match_the_supplied_lease(lock: Any) -> None:
    drive = SharedDrive()
    lease = lock.acquire("me", ttl_seconds=30)
    with pytest.raises(ConcurrencyConflictError, match="does not match"):
        writer_host(drive, lock).write_json(PATH, OLD, lease=lease, fencing_token=99)
    assert drive.log == []


def test_lock_service_that_restarts_its_counter_is_refused() -> None:
    """The writer's own high-water mark still catches a lock backend that loses its counter."""
    drive = SharedDrive()
    host = writer_host(drive, InMemoryAtomicLeaseLock())
    for _ in range(2):
        lease = host.writer_lock.acquire("me", ttl_seconds=30)
        host.write_json(PATH, NEW, lease=lease)
        host.writer_lock.release(lease.lease_id, holder="me")
    host.writer_lock = InMemoryAtomicLeaseLock()
    with pytest.raises(ConcurrencyConflictError, match="high-water"):
        host.write_json(PATH, OLD, lease=host.writer_lock.acquire("me", ttl_seconds=30))
    assert drive.files[PATH] == NEW


class ExternalLock:
    """Lock service offering only the documented WriterLockBackend methods."""

    def __init__(self) -> None:
        inner = InMemoryAtomicLeaseLock()
        for name in ("acquire", "renew", "release", "verify_ownership", "current_lease"):
            setattr(self, name, getattr(inner, name))


class ShorteningLock(ExternalLock):
    """A service whose renew sets the expiry outright, as many do."""

    def __init__(self) -> None:
        super().__init__()
        inner_acquire, self._lease = self.acquire, None

        def acquire(holder: str, **kwargs: Any) -> Any:
            self._lease = inner_acquire(holder, **kwargs)
            return self._lease

        def renew(lease_id: str, *, holder: str, ttl_seconds: float = 30.0) -> Any:
            until = (datetime.now(UTC) + timedelta(seconds=ttl_seconds)).isoformat()
            self._lease = replace(self._lease, expires_at=until)
            return self._lease

        self.acquire, self.renew = acquire, renew
        self.current_lease = lambda: self._lease


def test_external_lock_service_is_fenced_too() -> None:
    drive, external = SharedDrive(), ExternalLock()
    old, new = failover(external)
    host = writer_host(drive, external)
    for stale in ({"fencing_token": old.fencing_token}, {"lease": old}, {}):
        with pytest.raises(ConcurrencyConflictError):
            host.write_json(PATH, OLD, **stale)
    host.write_json(PATH, NEW, fencing_token=new.fencing_token)
    assert drive.files[PATH] == NEW

    def lose_lease() -> None:
        external.release(new.lease_id, holder="new")
        in_other_thread(lambda: external.acquire("third", ttl_seconds=30))

    with pytest.raises(ConcurrencyConflictError, match="read back"):
        writer_host(drive, external, during=lose_lease).write_json(PATH, OLD, lease=new)


# --- GovernedGDriveWriter ---


def governed(drive: Any, host: Any, **kwargs: Any) -> GovernedGDriveWriter:
    return GovernedGDriveWriter(drive, write_executor=host, **kwargs)


def record(version: int, by: str) -> dict[str, Any]:
    return {"id": "KB-005001", "record_version": version, "by": by}


def test_governed_writer_refuses_after_failover_between_check_and_write(lock: Any) -> None:
    drive = SharedDrive()
    drive.files[PATH] = record(1, "BASE")
    reads = 0

    class StallsOnLastRead(SharedDrive):
        def read_json(self, path: str) -> dict[str, Any]:
            nonlocal reads
            result = drive.read_json(path)
            reads += 1
            if reads == 2:  # the version re-check just before the write
                current = lock.current_lease()
                in_other_thread(
                    lambda: (
                        lock.release(current.lease_id, holder=current.holder),
                        lock.acquire("new", ttl_seconds=30),
                    )
                )
                drive.files[path] = record(2, "NEW")
            return result

        def exists(self, path: str) -> bool:
            return drive.exists(path)

    writer = governed(
        StallsOnLastRead(), writer_host(drive, lock).write_json, writer_lock=lock
    )
    with pytest.raises(ConcurrencyConflictError):
        writer.write_governed(
            path=PATH,
            schema_name="knowledge",
            payload=record(2, "OLD"),
            actor="old",
            expected_version=1,
        )
    assert drive.files[PATH] == record(2, "NEW")


def test_governed_writer_writes_only_under_the_lease_it_verified(
    lock: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Failover right after its own check: it must not continue on the new writer's lease."""
    drive = SharedDrive()
    real_verify = ManagedLeaseSession.verify_before_commit

    def verify_then_lose(session: ManagedLeaseSession) -> Any:
        lease = real_verify(session)
        lock.release(lease.lease_id, holder=lease.holder)
        in_other_thread(lambda: lock.acquire("new", ttl_seconds=30))
        return lease

    monkeypatch.setattr(ManagedLeaseSession, "verify_before_commit", verify_then_lose)
    with pytest.raises(ConcurrencyConflictError):
        governed(drive, writer_host(drive, lock)).write_governed(
            path=PATH, schema_name="knowledge", payload=record(1, "OLD"), actor="old"
        )
    assert drive.log == []


def test_governed_writer_uses_the_production_writers_lock_and_passes_its_lease(lock: Any) -> None:
    drive = SharedDrive()
    drive.files[PATH] = record(1, "BASE")
    host = writer_host(drive, lock)
    result = governed(drive, host).write_governed(
        path=PATH,
        schema_name="knowledge",
        payload=record(2, "ME"),
        actor="me",
        expected_version=1,
    )
    assert result["verified"] and drive.files[PATH] == record(2, "ME")
    assert drive.files[result["checkpoint_path"]] == record(1, "BASE")
    assert host.highwater_fencing_token == 1
    assert lock.current_lease() is None


def test_governed_writer_with_a_different_lock_fails_closed(tmp_path: Path) -> None:
    drive = SharedDrive()
    host = writer_host(drive, AtomicFileLeaseLock(tmp_path / "a.lock"))
    writer = governed(drive, host, writer_lock=AtomicFileLeaseLock(tmp_path / "b.lock"))
    with pytest.raises(ConcurrencyConflictError):
        writer.write_governed(path=PATH, schema_name="knowledge", payload=record(1, "X"), actor="x")
    assert drive.log == []


# --- GDriveCliWriteExecutor ---


def test_unbound_executor_refuses_to_write() -> None:
    drive = SharedDrive()
    executor = GDriveCliWriteExecutor(AnyId(), runner=drive.runner())
    with pytest.raises(PermissionDeniedError):
        executor(PATH, OLD)
    assert drive.log == []


def test_timeout_is_reported_as_unknown_outcome(lock: Any) -> None:
    def times_out(cmd: list[str], **_kwargs: Any) -> Any:
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=1)

    host = SingleWriterDriveTransport(
        SharedDrive(),
        role="writer",
        writer_lock=lock,
        write_executor=GDriveCliWriteExecutor(AnyId(), runner=times_out),
    )
    lease = lock.acquire("me", ttl_seconds=30)
    with pytest.raises(DriveUnavailableError, match="outcome unknown"):
        host.write_json(PATH, OLD, lease=lease)


# --- Real processes sharing one lock file ---

_CHILD = """
import json, os, sys, time
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, {repo!r})
from integrations.google_drive.transport import GDriveCliWriteExecutor, SingleWriterDriveTransport
from services.writer_lock import AtomicFileLeaseLock
root = Path({root!r})
def runner(cmd, **_):
    if {hang!r}:
        (root / "uploading").touch()
        time.sleep(60)
    (root / "drive.json").write_text(Path(cmd[-1]).read_text())
    return SimpleNamespace(returncode=0, stdout="{{}}", stderr="")
lock = AtomicFileLeaseLock(root / "writer.lock")
host = SingleWriterDriveTransport(
    None, role="writer", writer_lock=lock,
    write_executor=GDriveCliWriteExecutor({{"X/a.json": "f"}}, runner=runner, timeout_seconds={timeout}),
)
lease = lock.acquire("old", ttl_seconds={ttl})
(root / "ready").touch()
while not {hang!r} and not (root / "go").exists():
    time.sleep(0.01)
try:
    host.write_json("X/a.json", {{"by": "OLD"}}, fencing_token=lease.fencing_token)
    print("WROTE")
except Exception as exc:
    print(type(exc).__name__)
"""


def _spawn(root: Path, *, hang: bool, ttl: float, timeout: float) -> subprocess.Popen[str]:
    code = textwrap.dedent(_CHILD).format(
        repo=str(REPO), root=str(root), hang=hang, ttl=ttl, timeout=timeout
    )
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True, env=env)


def _wait_for(path: Path) -> None:
    deadline = time.monotonic() + 20
    while not path.exists():
        assert time.monotonic() < deadline, f"timed out waiting for {path.name}"
        time.sleep(0.01)


def test_paused_process_cannot_write_after_another_process_takes_over(tmp_path: Path) -> None:
    child = _spawn(tmp_path, hang=False, ttl=0.3, timeout=5)
    _wait_for(tmp_path / "ready")
    new = AtomicFileLeaseLock(tmp_path / "writer.lock").acquire(
        "new", ttl_seconds=30, wait_timeout_seconds=10
    )
    (tmp_path / "go").touch()
    out, _ = child.communicate(timeout=20)
    assert out.strip() == "ConcurrencyConflictError"
    assert new.fencing_token == 2
    assert not (tmp_path / "drive.json").exists()


def test_killed_process_keeps_its_lease_until_the_upload_window_ends(tmp_path: Path) -> None:
    """Its `gdrive` child may still be running, so a dead PID alone must not allow takeover."""
    window = 1.0
    # Long enough for a slow machine to start the upload, but shorter than the upload window,
    # so only the window can keep the lease alive for as long as asserted below.
    child = _spawn(tmp_path, hang=True, ttl=5, timeout=window)
    _wait_for(tmp_path / "uploading")
    started = time.monotonic()
    child.kill()
    child.communicate(timeout=20)
    lock = AtomicFileLeaseLock(tmp_path / "writer.lock")
    with pytest.raises(ConcurrencyConflictError):
        lock.acquire("new", ttl_seconds=30)
    lock.acquire("new", ttl_seconds=30, wait_timeout_seconds=30)
    assert time.monotonic() - started >= window + SingleWriterDriveTransport.WRITE_MARGIN_SECONDS - 1


# --- Racing writers ---


def test_racing_writers_never_write_without_holding_the_lease(tmp_path: Path) -> None:
    """Every write Drive receives comes from the lease holder at that moment, in token order."""
    drive = SharedDrive()
    lock_path = tmp_path / "writer.lock"
    accepted: list[int] = []
    refused: list[int] = []
    holders: list[int] = []
    errors: list[BaseException] = []

    def work(name: str) -> None:
        lock = AtomicFileLeaseLock(lock_path)
        host = writer_host(
            drive, lock, timeout=1, during=lambda: holders.append(lock.current_lease().fencing_token)
        )
        try:
            for turn in range(6):
                stale = turn % 2 == 1
                lease = lock.acquire(
                    name, ttl_seconds=0.08 if stale else 10, wait_timeout_seconds=60
                )
                if stale:
                    time.sleep(0.12)  # let the lease expire before writing
                token = lease.fencing_token
                try:
                    host.write_json(PATH, {"token": token}, fencing_token=token)
                    accepted.append(token)
                except ConcurrencyConflictError:
                    refused.append(token)
                    continue
                assert not stale, "a write landed on an expired lease"
                lock.release(lease.lease_id, holder=name)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=work, args=(f"w{i}",)) for i in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=90)
    assert errors == []
    landed = [payload["token"] for _path, payload in drive.log]
    assert landed == sorted(landed), "an older writer landed after a newer one"
    assert holders == landed, "a write landed while someone else held the lease"
    assert sorted(accepted) == landed
    assert (len(accepted), len(refused)) == (12, 12)


# --- Services that write without passing a token ---


@pytest.mark.parametrize("setup", ["file-lock", "external-lock", "external-explicit", "same-path"])
def test_memory_services_work_through_the_production_transport(tmp_path: Path, setup: str) -> None:
    from integrations.google_drive.transport import InMemoryTestDriveTransport
    from services.memory_audit import DriveAuditLogger
    from tests.fixtures.memory import make_entity, seed_source
    from tests.integration.test_coordinator_concurrency import _make_kb
    from tests.unit.test_knowledge_wiki_service import _doc

    drive = SharedDrive()
    lock_path = tmp_path / "writer.lock"
    lock = ExternalLock() if setup.startswith("external") else AtomicFileLeaseLock(lock_path)
    host = writer_host(drive, lock)
    auth = ActorAuthenticator(secret=b"writer-fencing-test-secret-0123456789abc")
    cos = auth.issue("agent-chief-of-staff")
    audit = DriveAuditLogger(host)
    options = {
        "external-explicit": {"writer_lock": lock},
        "same-path": {"coordination_lock_path": lock_path},
    }.get(setup, {})
    memory = MemoryService(host, authenticator=auth, audit_logger=audit, **options)
    layer = "02 - Shared Business Knowledge"
    memory.create_record(layer, "knowledge", _make_kb("KB-005001", "v1"), actor=cos)
    memory.update_record(
        layer,
        "knowledge",
        "KB-005001",
        {**drive.read_json(PATH), "record_version": 2, "statement": "v2"},
        expected_version=1,
        actor=cos,
    )
    assert drive.files[PATH]["statement"] == "v2"
    assert memory.consistency.current_epoch() == 2

    memory.graph.create_entity(
        make_entity("ENT-SKILL-CVC", "instructional_concept", "CVC Blending"), actor=cos
    )
    assert memory.graph.get_entity("ENT-SKILL-CVC", caller=cos)["record_version"] == 1

    locator = "08 - Research and Evidence/Raw Research/EVD-000001.json"
    source = InMemoryTestDriveTransport()
    seed_source(source, "EVD-000001", locator)
    drive.files[locator] = source.read_json(locator)
    report = memory.wiki.compile_sources([_doc("EVD-000001", locator)], actor=cos, run_id="RUN-1")
    assert len(report.proposed_page_ids) == 1

    assert [e.reason_code for e in audit.list_events(resource_id="KB-005001")]

    # Denials and checkpoints are logged outside a write, when no lease is held.
    with pytest.raises(PermissionDeniedError):
        memory.create_record(
            "01 - Business Constitution",
            "knowledge",
            _make_kb("KB-005002", "not allowed"),
            actor=auth.issue("agent-seo-aeo-listing-optimizer"),
        )
    assert [e.result for e in audit.list_events(resource_id="KB-005002")] == ["denied"]
    assert memory.save_checkpoint("TASK-000001", {"step": 1}, actor=cos) in drive.files
    assert audit.list_events(operation="save_checkpoint")
    assert memory.get_pending_approvals(caller=cos) == []
    assert audit.list_events(operation="get_pending_approvals")
    assert audit.write_failures == []
    assert lock.current_lease() is None


def test_wiki_compile_and_entity_merge_wait_for_the_lease(tmp_path: Path) -> None:
    """These multi-write steps used to skip the lock, so they could run beside another writer."""
    from tests.fixtures.memory import COS, make_entity, make_stack

    transport, memory, _ = make_stack()
    for entity_id in ("ENT-SKILL-A", "ENT-SKILL-B"):
        memory.graph.create_entity(
            make_entity(entity_id, "instructional_concept", "CVC Blending"), actor=COS
        )
    memory.consistency.lock_wait_timeout_seconds = 0.05
    before = transport.list_paths("")
    in_other_thread(lambda: transport.writer_lock.acquire("rival", ttl_seconds=30))
    with pytest.raises(ConcurrencyConflictError, match="held by 'rival'"):
        memory.wiki.compile_sources([], actor=COS, run_id="RUN-1")
    with pytest.raises(ConcurrencyConflictError, match="held by 'rival'"):
        memory.wiki.publish_proposed_page("PAGE-1", 1, actor=COS)
    with pytest.raises(ConcurrencyConflictError, match="held by 'rival'"):
        memory.graph.propose_merge(
            "MRG-000001",
            "ENT-SKILL-A",
            ["ENT-SKILL-B"],
            rationale="duplicate",
            evidence_refs=["EVD-000001"],
            confidence=0.9,
            actor=COS,
        )
    with pytest.raises(ConcurrencyConflictError, match="held by 'rival'"):
        memory.graph.apply_approved_merge("MRG-000001", approval_id="APR-000001", actor=COS)
    assert transport.list_paths("") == before


def test_nested_lease_is_reused_not_deadlocked(lock: Any) -> None:
    with writer_lease(lock, "me"):
        first = lock.current_lease()
        with writer_lease(lock, "me"):
            assert lock.current_lease() == first
        assert lock.current_lease() == first
    assert lock.current_lease() is None


def test_nested_lease_fails_when_the_outer_one_was_lost(lock: Any) -> None:
    """The outer block read its data under the lost lease, so a fresh lease would hide staleness."""

    def rival() -> None:
        lease = lock.acquire("rival", ttl_seconds=30)
        lock.release(lease.lease_id, holder="rival")

    lock.acquire("me", ttl_seconds=0.05)
    time.sleep(0.08)
    in_other_thread(rival)
    with pytest.raises(ConcurrencyConflictError, match="was lost"), writer_lease(lock, "me"):
        pytest.fail("ran under a new lease")


# --- Damaged or unreadable lock state ---


@pytest.mark.parametrize("change", ["write", "delete"])
def test_reused_token_after_a_counter_reset_is_refused(tmp_path: Path, change: str) -> None:
    drive = SharedDrive()
    path = tmp_path / "writer.lock"
    lock = AtomicFileLeaseLock(path)
    host = writer_host(drive, lock)
    old = lock.acquire("old", ttl_seconds=30)
    for file in tmp_path.iterdir():
        file.unlink()
    new = in_other_thread(lambda: AtomicFileLeaseLock(path).acquire("new", ttl_seconds=30))
    assert new.fencing_token == old.fencing_token
    drive.files[PATH] = NEW
    with pytest.raises((ConcurrencyConflictError, PermissionDeniedError)):
        if change == "write":
            host.write_json(PATH, OLD, fencing_token=old.fencing_token)
        else:
            host.delete(PATH, fencing_token=old.fencing_token)
    assert drive.files[PATH] == NEW


def test_rollback_after_a_counter_reset_keeps_the_new_writers_data(tmp_path: Path) -> None:
    drive = SharedDrive()
    drive.files[PATH] = {"by": "BASE"}
    path = tmp_path / "writer.lock"
    lock = AtomicFileLeaseLock(path)
    host = writer_host(drive, lock)
    lease = lock.acquire("old", ttl_seconds=30)
    log = TransactionCompensationLog(host, fencing_token=lease.fencing_token)
    log.write_json(PATH, OLD)
    for file in tmp_path.iterdir():
        file.unlink()
    in_other_thread(lambda: AtomicFileLeaseLock(path).acquire("new", ttl_seconds=30))
    drive.files[PATH] = NEW
    assert log.rollback() is True
    assert drive.files[PATH] == NEW


def _unreadable(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    real = Path.read_text

    def read_text(self: Path, *args: Any, **kwargs: Any) -> str:
        if self.name == name:
            raise PermissionError(f"{name} is busy")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)


def test_unreadable_or_damaged_counter_stops_new_leases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lock = AtomicFileLeaseLock(tmp_path / "writer.lock")
    lease = lock.acquire("me", ttl_seconds=30)
    lock.release(lease.lease_id, holder="me")
    counter = tmp_path / "writer.lock.fence"
    with monkeypatch.context() as patch:
        _unreadable(patch, counter.name)
        with pytest.raises(DriveUnavailableError, match="Cannot read"):
            lock.acquire("me", ttl_seconds=30)
    counter.write_text("", encoding="utf-8")
    with pytest.raises(ConcurrencyConflictError, match="damaged"):
        lock.acquire("me", ttl_seconds=30)


def test_unreadable_lock_file_is_not_a_free_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "writer.lock"
    lock = AtomicFileLeaseLock(path)
    lease = lock.acquire("me", ttl_seconds=30)
    os.utime(path, (1, 1))  # old enough to be cleaned up as debris
    with monkeypatch.context() as patch:
        _unreadable(patch, path.name)
        with pytest.raises(DriveUnavailableError):
            AtomicFileLeaseLock(path).acquire("rival", ttl_seconds=30)
    assert lock.verify_ownership(lease).lease_id == lease.lease_id


def test_one_lock_file_error_does_not_leave_a_rollback_half_done(
    lock: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    drive = SharedDrive()
    other = PATH.replace("5001", "5002")
    drive.files = {PATH: {"by": "BASE"}, other: {"by": "BASE"}}
    host = writer_host(drive, lock)
    lease = lock.acquire("me", ttl_seconds=30)
    log = TransactionCompensationLog(host, fencing_token=lease.fencing_token)
    log.write_json(PATH, OLD)
    log.write_json(other, OLD)
    real, failures = lock.open_write_window, [OSError("busy")]

    def flaky(*args: Any, **kwargs: Any) -> Any:
        if failures:
            raise failures.pop()
        return real(*args, **kwargs)

    monkeypatch.setattr(lock, "open_write_window", flaky)
    assert log.rollback() is False
    assert drive.files == {PATH: {"by": "BASE"}, other: {"by": "BASE"}}
    assert log.orphaned_paths == []


def test_lock_file_error_before_a_delete_sends_nothing(
    lock: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    drive = SharedDrive()
    drive.files[PATH] = NEW

    def busy(*_args: Any, **_kwargs: Any) -> Any:
        raise OSError("busy")

    lock.acquire("me", ttl_seconds=30)
    monkeypatch.setattr(lock, "open_write_window", busy)
    with pytest.raises(DriveUnavailableError, match="nothing was sent"):
        writer_host(drive, lock).delete(PATH)
    assert drive.files[PATH] == NEW


def test_audit_event_is_still_saved_after_the_writer_lost_its_lease(lock: Any) -> None:
    from services.memory_audit import DriveAuditLogger

    audit = DriveAuditLogger(writer_host(SharedDrive(), lock))
    lock.acquire("me", ttl_seconds=0.05)
    time.sleep(0.08)
    audit.log_event(
        actor_id="me",
        operation="write",
        resource_type="knowledge",
        resource_id="KB-005001",
        classification="internal",
        result="failed",
        reason_code="LEASE_LOST",
    )
    assert audit.write_failures == []
    assert len(audit.list_events(resource_id="KB-005001")) == 1
    # Logging must not make the thread forget that its lease was lost.
    with pytest.raises(ConcurrencyConflictError, match="was lost"), writer_lease(lock, "me"):
        pytest.fail("ran under a new lease")


def test_audit_event_neither_waits_for_nor_blocks_the_current_writer(lock: Any) -> None:
    from services.memory_audit import DriveAuditLogger

    drive = SharedDrive()
    host = writer_host(drive, lock)
    rival = in_other_thread(lambda: lock.acquire("rival", ttl_seconds=30))
    started = time.monotonic()
    DriveAuditLogger(host).log_event(
        actor_id="me",
        operation="read",
        resource_type="knowledge",
        resource_id="KB-005001",
        classification="internal",
        result="allowed",
        reason_code="ok",
    )
    assert time.monotonic() - started < 2
    assert lock.verify_ownership(rival).lease_id == rival.lease_id
    drive.files[f"{AUDIT}/AUD-1.json"] = NEW
    with pytest.raises(PermissionDeniedError, match="already exists"):
        host.append_new(f"{AUDIT}/AUD-1.json", OLD)
    for path in (
        PATH, f"/{AUDIT}/AUD-1.json", f" {AUDIT}/AUD-1.json", f"{AUDIT}/AUD-1.json\n",
        "01 - Business Constitution/AUD-1.json", f"{AUDIT}/KB-AUD-1.json", f"{AUDIT}//AUD-1.json",
    ):
        with pytest.raises(PermissionDeniedError, match="not an audit event"):
            host.append_new(path, OLD)
    with pytest.raises(PermissionDeniedError):
        SingleWriterDriveTransport(drive, role="reader").append_new(f"{AUDIT}/AUD-2.json", OLD)
    host.writer_available = False
    with pytest.raises(DriveUnavailableError):
        host.append_new(f"{AUDIT}/AUD-2.json", OLD)
    assert drive.files[f"{AUDIT}/AUD-1.json"] == NEW
    assert PATH not in drive.files and f"{AUDIT}/AUD-2.json" not in drive.files


# --- Write window ---


def test_coordinator_heartbeat_keeps_an_external_locks_window(tmp_path: Path) -> None:
    external = ShorteningLock()
    host = writer_host(SharedDrive(), external)
    auth = ActorAuthenticator(secret=b"writer-fencing-test-secret-0123456789abc")
    memory = MemoryService(host, authenticator=auth, writer_lock=external)
    heartbeat = memory.consistency.require_writer_lock()
    lease = heartbeat.acquire("me", ttl_seconds=3)
    host.writer_lock.open_write_window(lease, seconds=35)
    heartbeat.renew(lease.lease_id, holder="me", ttl_seconds=3)
    left = datetime.fromisoformat(external.current_lease().expires_at) - datetime.now(UTC)
    assert left.total_seconds() > 30


def test_heartbeat_does_not_shorten_an_external_locks_window() -> None:
    lock = TrackedLeaseLock(ShorteningLock())
    lease = lock.acquire("me", ttl_seconds=3)
    lock.open_write_window(lease, seconds=35)
    lock.renew(lease.lease_id, holder="me", ttl_seconds=3)
    left = datetime.fromisoformat(lock.current_lease().expires_at) - datetime.now(UTC)
    assert left.total_seconds() > 30


def test_threads_sharing_a_lease_do_not_end_each_others_window(lock: Any) -> None:
    drive = SharedDrive()
    active, overlaps = [], []

    def during() -> None:
        active.append(1)
        overlaps.append(len(active))
        time.sleep(0.05)
        overlaps.append(len(active))
        assert lock.current_lease().write_window_open(datetime.now(UTC))
        active.pop()

    host = writer_host(drive, lock, during=during)
    lease = lock.acquire("me", ttl_seconds=30)
    threads = [
        threading.Thread(target=lambda: host.write_json(PATH, NEW, lease=lease)) for _ in range(3)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert overlaps == [1] * 6
    assert len(drive.log) == 3


def test_heartbeat_during_window_opening_cannot_shorten_it() -> None:
    backend = ShorteningLock()
    lock = TrackedLeaseLock(backend)
    lease = lock.acquire("me", ttl_seconds=3)
    real, calls = backend.renew, []

    def renew(lease_id: str, *, holder: str, ttl_seconds: float = 30.0) -> Any:
        result = real(lease_id, holder=holder, ttl_seconds=ttl_seconds)
        if not calls:  # a heartbeat lands before open_write_window returns
            calls.append(1)
            lock.renew(lease_id, holder=holder, ttl_seconds=3)
        return result

    backend.renew = renew
    lock.open_write_window(lease, seconds=35)
    left = datetime.fromisoformat(lock.current_lease().expires_at) - datetime.now(UTC)
    assert left.total_seconds() > 30


def test_refused_window_leaves_no_trace() -> None:
    backend = ShorteningLock()
    lock = TrackedLeaseLock(backend)
    lease = lock.acquire("me", ttl_seconds=3)
    real = backend.renew

    def refuse(*_args: Any, **_kwargs: Any) -> Any:
        raise ConcurrencyConflictError("no")

    backend.renew = refuse
    with pytest.raises(ConcurrencyConflictError):
        lock.open_write_window(lease, seconds=500)
    backend.renew = real
    lock.renew(lease.lease_id, holder="me", ttl_seconds=3)
    left = datetime.fromisoformat(lock.current_lease().expires_at) - datetime.now(UTC)
    assert left.total_seconds() < 10


def test_governed_writer_tracks_an_external_lock() -> None:
    drive, external = SharedDrive(), ShorteningLock()
    writer = governed(drive, writer_host(drive, external), writer_lock=external)
    assert isinstance(writer.writer_lock, TrackedLeaseLock)


def test_lock_file_error_after_the_upload_is_not_a_success(
    lock: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    def busy(*_args: Any, **_kwargs: Any) -> Any:
        raise OSError("busy")

    lock.acquire("me", ttl_seconds=30)
    monkeypatch.setattr(lock, "close_write_window", busy)
    with pytest.raises(ConcurrencyConflictError, match="read back"):
        writer_host(SharedDrive(), lock).write_json(PATH, OLD)


# --- Which leases a thread counts as its own ---


def test_session_owns_its_lease_until_it_releases_it(lock: Any) -> None:
    lease = in_other_thread(lambda: lock.acquire("me", ttl_seconds=30))
    assert held_leases(lock) == []
    session = ManagedLeaseSession(lock, lease, ttl_seconds=30)
    assert [item.lease_id for item in held_leases(lock)] == [lease.lease_id]
    session.release_safely()
    assert held_leases(lock) == []


def test_lease_released_by_another_thread_is_not_a_lost_lease(lock: Any) -> None:
    lease = lock.acquire("me", ttl_seconds=30)
    in_other_thread(lambda: lock.release(lease.lease_id, holder="me") or True)
    with writer_lease(lock, "me"):
        assert lock.current_lease() is not None


def damaged_lease(expires_at: str) -> bytes:
    """A lock file that is complete except for an expiry nobody can compare."""
    lease = InMemoryAtomicLeaseLock().acquire("old").to_dict()
    return json.dumps({**lease, "expires_at": expires_at}).encode()


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"garbage",
        b"\xff\xfe\xfa",
        damaged_lease(""),
        damaged_lease("soon"),
        damaged_lease("2020-01-01T00:00:00"),
    ],
    ids=["empty", "garbage", "bytes", "no-expiry", "bad-expiry", "no-timezone"],
)
def test_damaged_lock_file_is_reclaimed_only_after_an_upload_must_have_ended(
    tmp_path: Path, content: bytes
) -> None:
    path = tmp_path / "writer.lock"
    AtomicFileLeaseLock(path).acquire("old", ttl_seconds=30)
    path.write_bytes(content)
    recent = time.time() - 40
    os.utime(path, (recent, recent))
    with pytest.raises(ConcurrencyConflictError):
        AtomicFileLeaseLock(path).acquire("rival", ttl_seconds=30)
    os.utime(path, (1, 1))
    assert AtomicFileLeaseLock(path).acquire("rival", ttl_seconds=30).fencing_token > 1


def test_executor_that_writes_through_the_same_transport_does_not_hang(lock: Any) -> None:
    done: list[str] = []

    def executor(path: str, payload: dict[str, Any]) -> None:
        if path == PATH:
            host.write_json("log.json", payload)
        done.append(path)

    host = SingleWriterDriveTransport(
        SharedDrive(), role="writer", writer_lock=lock, write_executor=executor
    )

    def write() -> None:
        host.write_json(PATH, NEW, lease=lock.acquire("me", ttl_seconds=30))

    thread = threading.Thread(target=write, daemon=True)
    thread.start()
    thread.join(timeout=10)
    assert done == ["log.json", PATH]


def test_unreachable_lock_service_is_reported_as_unavailable() -> None:
    class Unreachable:
        def __getattr__(self, name: str) -> Any:
            if name in {"open_write_window", "lock_key"}:
                raise AttributeError(name)

            def call(*_args: Any, **_kwargs: Any) -> Any:
                raise ConnectionError("no route")

            return call

    drive = SharedDrive()
    host = writer_host(drive, Unreachable())
    with pytest.raises(DriveUnavailableError, match="unreachable"):
        host.write_json(PATH, OLD, fencing_token=1)
    with pytest.raises(DriveUnavailableError, match="unreachable"):
        host.writer_lock.acquire("me")
    assert drive.files.get(PATH) != OLD


@pytest.mark.skipif(not hasattr(os, "fork"), reason="needs fork")
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_forked_child_does_not_own_its_parents_lease(lock: Any) -> None:
    lock.acquire("me", ttl_seconds=30)
    assert held_leases(lock)
    with writer_lock_module._HELD_MUTEX:  # must not stay locked in the child
        child = os.fork()
        if child == 0:
            signal.alarm(5)
            os._exit(1 if held_leases(lock) else 0)
    assert os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) == 0


def test_refused_release_by_another_thread_does_not_hide_the_loss(lock: Any) -> None:
    lease = lock.acquire("me", ttl_seconds=0.05)
    time.sleep(0.1)
    in_other_thread(lambda: lock.acquire("rival", ttl_seconds=30))

    def late_cleanup() -> bool:
        with pytest.raises(PermissionDeniedError):
            lock.release(lease.lease_id, holder="me")
        return True

    assert in_other_thread(late_cleanup)
    with pytest.raises(ConcurrencyConflictError, match="was lost"), writer_lease(lock, "me"):
        pytest.fail("ran under a new lease")


def test_window_opened_during_a_heartbeat_keeps_its_length() -> None:
    backend = ShorteningLock()
    lock = TrackedLeaseLock(backend)
    lease = lock.acquire("me", ttl_seconds=3)
    real, calls = backend.renew, []

    def renew(lease_id: str, *, holder: str, ttl_seconds: float = 30.0) -> Any:
        if not calls:  # the heartbeat is on its way; the window opens and lands first
            calls.append(1)
            lock.open_write_window(lease, seconds=35)
        return real(lease_id, holder=holder, ttl_seconds=ttl_seconds)

    backend.renew = renew
    lock.renew(lease.lease_id, holder="me", ttl_seconds=3)
    left = datetime.fromisoformat(lock.current_lease().expires_at) - datetime.now(UTC)
    assert left.total_seconds() > 30


def test_two_lock_services_may_use_the_same_lease_id() -> None:
    first, second = TrackedLeaseLock(ShorteningLock()), TrackedLeaseLock(ShorteningLock())
    lease = first.acquire("me")
    twin = replace(second.acquire("me"), lease_id=lease.lease_id)
    second._backend._lease = twin
    second._backend.release = lambda *_args, **_kwargs: None
    writer_lock_module._remember(second, twin)
    second.release(lease.lease_id, holder="me")
    assert [item.lease_id for item in held_leases(first)] == [lease.lease_id]


def test_heartbeat_records_an_unreachable_lock_service(lock: Any, monkeypatch: Any) -> None:
    def down(*_args: Any, **_kwargs: Any) -> Any:
        raise DriveUnavailableError("down")

    lease = lock.acquire("me", ttl_seconds=30)
    monkeypatch.setattr(lock, "renew", down)
    session = ManagedLeaseSession(lock, lease, ttl_seconds=30, renew_interval_seconds=0.01)
    time.sleep(0.3)
    monkeypatch.undo()  # the service is back, but the heartbeat has already stopped
    with pytest.raises(ConcurrencyConflictError, match="down"):
        session.verify_before_commit()
    session.stop()


def test_unusable_lock_folder_is_reported_as_unavailable(tmp_path: Path) -> None:
    (tmp_path / "file").write_text("x", encoding="utf-8")
    with pytest.raises(DriveUnavailableError, match="unusable"):
        AtomicFileLeaseLock(tmp_path / "file" / "writer.lock").acquire("me")
