"""Cross-platform atomic writer coordination and lease management (MEM-08).

Provides Windows- and POSIX-compatible atomic writer locking with zero unconditional
`fcntl` dependency and zero reliance on non-atomic read-then-write Drive JSON files:

1. `AtomicFileLeaseLock`:
   - Kernel-atomic lockfile creation (`os.open` with `O_CREAT | O_EXCL`).
   - Owner-aware control mutex (`guard_id`, `pid`, `hostname`, `acquired_at`) published
     atomically via temp-file + `os.fsync` + `os.link` (with `O_CREAT | O_EXCL` fallback).
     A live delayed process is **never** evicted by a naive age threshold; stale guard
     reclamation requires verified dead PID under a serialized `.reclaim` mutex with
     `guard_id` re-verification before unlink.
   - Monotonic fencing tokens persisted via Windows-safe `_atomic_replace`.
   - Lease renewal via atomic replace, owner-verified release, and `verify_ownership()`.
   - Lockfiles are closed immediately after `os.fsync` so Windows NTFS never raises
     `WinError 32` sharing violations on inspection, renewal, or reclamation.
2. `InMemoryAtomicLeaseLock`: Shared mutex-backed atomic lease lock attached to a single
   `InMemoryTestDriveTransport` instance for deterministic synthetic multi-instance tests.
3. `ManagedLeaseSession`: Automatic background heartbeat lease renewal for long-running
   transactions, explicit transaction timeout enforcement, immediate pre-commit ownership
   verification, and stale-safe release that never deletes a newer writer's lease.
"""

from __future__ import annotations

import contextlib
import errno
import functools
import json
import os
import socket
import threading
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, ClassVar, Protocol, runtime_checkable

from core.exceptions import (
    ConcurrencyConflictError,
    DriveMemoryError,
    DriveUnavailableError,
    PermissionDeniedError,
)
from core.timeutil import format_iso_utc as _format_utc


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _atomic_replace(src: Path, dst: Path, *, retries: int = 8) -> None:
    """Windows-safe atomic os.replace with bounded retry for transient NTFS contention."""
    delay = 0.002
    for attempt in range(retries):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if attempt == retries - 1:
                raise
            time.sleep(delay)
            delay = min(0.02, delay * 1.5)


def is_pid_alive(pid: int) -> bool:
    """Cross-platform process liveness check (Windows & POSIX)."""
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            process_query_limited_information = 0x1000
            still_active = 259
            handle = kernel32.OpenProcess(process_query_limited_information, False, int(pid))
            if not handle:
                return False
            try:
                exit_code = ctypes.c_ulong(0)
                ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
                if not ok:
                    return False
                return int(exit_code.value) == still_active
            finally:
                kernel32.CloseHandle(handle)
        except (OSError, AttributeError, ValueError):
            # Conservative fallback: if liveness cannot be disproved, treat as alive.
            return True

    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _try_platform_fd_lock(fd: int) -> None:
    """Acquire non-blocking OS file descriptor lock (Windows msvcrt or POSIX fcntl)."""
    if os.name == "nt":
        import msvcrt  # type: ignore[import-not-found]

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)  # type: ignore[attr-defined]
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextmanager
def blocking_fd_lock(fd: int, poll_seconds: float = 0.01) -> Iterator[None]:
    """Wait for an exclusive OS lock on ``fd`` and hold it for the block."""
    while True:
        try:
            _try_platform_fd_lock(fd)
            break
        except OSError as exc:
            if exc.errno not in {errno.EAGAIN, errno.EACCES, errno.EDEADLK}:
                raise
            time.sleep(poll_seconds)
    try:
        yield
    finally:
        _release_platform_fd_lock(fd)


def _release_platform_fd_lock(fd: int) -> None:
    """Release OS file descriptor lock (Windows msvcrt or POSIX fcntl)."""
    if os.name == "nt":
        import msvcrt  # type: ignore[import-not-found]

        with contextlib.suppress(OSError):
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)  # type: ignore[attr-defined]
    else:
        import fcntl

        with contextlib.suppress(OSError):
            fcntl.flock(fd, fcntl.LOCK_UN)


@dataclass(frozen=True)
class LeaseRecord:
    """Immutable metadata describing an active writer coordination lease."""

    lease_id: str
    holder: str
    pid: int
    hostname: str
    acquired_at: str
    expires_at: str
    fencing_token: int
    write_window_until: str = ""
    """End of the current remote write. A dead holder's lease is not reclaimed before this."""

    def write_window_open(self, now_dt: datetime) -> bool:
        if not self.write_window_until:
            return False
        try:
            return now_dt < datetime.fromisoformat(self.write_window_until)
        except ValueError:
            return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "lease_id": self.lease_id,
            "holder": self.holder,
            "pid": self.pid,
            "hostname": self.hostname,
            "acquired_at": self.acquired_at,
            "expires_at": self.expires_at,
            "fencing_token": self.fencing_token,
            "write_window_until": self.write_window_until,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> LeaseRecord:
        return cls(
            lease_id=str(raw["lease_id"]),
            holder=str(raw["holder"]),
            pid=int(raw.get("pid", 0)),
            hostname=str(raw.get("hostname", "")),
            acquired_at=str(raw["acquired_at"]),
            expires_at=str(raw["expires_at"]),
            fencing_token=int(raw.get("fencing_token", 1)),
            write_window_until=str(raw.get("write_window_until", "")),
        )


@runtime_checkable
class WriterLockBackend(Protocol):
    """Mandatory atomic writer lock contract for governed memory mutations."""

    def acquire(
        self,
        holder: str,
        *,
        ttl_seconds: float = 30.0,
        wait_timeout_seconds: float = 0.0,
    ) -> LeaseRecord: ...

    def renew(
        self,
        lease_id: str,
        *,
        holder: str,
        ttl_seconds: float = 30.0,
    ) -> LeaseRecord: ...

    def release(self, lease_id: str, *, holder: str) -> None: ...

    def verify_ownership(self, lease: LeaseRecord) -> LeaseRecord: ...

    def current_lease(self) -> LeaseRecord | None: ...


def _extended(lease: LeaseRecord, now_dt: datetime, ttl_seconds: float) -> str:
    """Expiry after renewal. Renewing never shortens a lease."""
    current = datetime.fromisoformat(lease.expires_at)
    return _format_utc(max(current, now_dt + timedelta(seconds=ttl_seconds)))


def _renewed(
    lease: LeaseRecord, now_dt: datetime, ttl_seconds: float, window: bool | None, hostname: str
) -> LeaseRecord:
    """Copy of `lease` with a later expiry. `window` opens, closes or (None) keeps the mark."""
    until = lease.write_window_until
    if window is not None:
        until = _format_utc(now_dt + timedelta(seconds=ttl_seconds)) if window else ""
    return replace(
        lease,
        pid=os.getpid(),
        hostname=hostname,
        expires_at=_extended(lease, now_dt, ttl_seconds),
        write_window_until=until,
    )


DAMAGED_LOCK_WAIT_SECONDS = 60.0
"""Longer than the default CLI timeout plus margin, so an upload under a damaged lock has ended."""

_HELD: dict[tuple[Any, str], tuple[threading.Thread, LeaseRecord]] = {}
"""Lock and lease ID to the thread that took the lease. Entries end on release."""
_HELD_MUTEX = threading.Lock()


def _after_fork_in_child() -> None:
    """A forked child does not own its parent's leases, nor a mutex held during the fork."""
    global _HELD_MUTEX
    _HELD_MUTEX = threading.Lock()
    _HELD.clear()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_after_fork_in_child)


def _lock_key(lock: Any) -> Any:
    """Same value for every object that stands for the same underlying lock."""
    key = getattr(lock, "lock_key", None)
    return lock if key is None else key


def held_leases(lock: Any) -> list[LeaseRecord]:
    """Leases this thread took from `lock` and nobody has released. They may have expired since.

    Lets a write that carries no token use its own lease and never another writer's.
    """
    key, me = _lock_key(lock), threading.current_thread()
    with _HELD_MUTEX:
        return [lease for (k, _), (owner, lease) in _HELD.items() if owner is me and k == key]


def _remember(lock: Any, lease: LeaseRecord) -> LeaseRecord:
    key, me = _lock_key(lock), threading.current_thread()
    with _HELD_MUTEX:
        for old, (owner, _lease) in list(_HELD.items()):
            if not owner.is_alive() or (owner is me and old[0] == key):
                del _HELD[old]
        _HELD[key, lease.lease_id] = (me, lease)
    return lease


def _forget(lock: Any, lease_id: str, *, released: bool = False) -> None:
    """Drop a lease its own thread gives up, or that another thread really `released`.

    If another thread's release was refused, the lease was lost and its owner must still see that.
    """
    entry = (_lock_key(lock), lease_id)
    with _HELD_MUTEX:
        held = _HELD.get(entry)
        if held and (released or held[0] is threading.current_thread()):
            del _HELD[entry]


class TrackedLeaseLock:
    """Adds lease tracking and write windows to a lock service that lacks them."""

    _windows: ClassVar[dict[tuple[Any, str], datetime]] = {}
    """Open write windows by lock and lease ID, shared because one service may be wrapped twice."""

    def __init__(self, backend: WriterLockBackend) -> None:
        self._backend = backend
        self.lock_key = _lock_key(backend)

    def _call(self, method: str, *args: Any, **kwargs: Any) -> Any:
        """Call the service; an unreachable one is a normal "unavailable" error."""
        try:
            return getattr(self._backend, method)(*args, **kwargs)
        except OSError as exc:
            raise DriveUnavailableError(f"Writer lock service is unreachable: {exc}") from exc

    def acquire(
        self, holder: str, *, ttl_seconds: float = 30.0, wait_timeout_seconds: float = 0.0
    ) -> LeaseRecord:
        return _remember(
            self,
            self._call(
                "acquire",
                holder,
                ttl_seconds=ttl_seconds,
                wait_timeout_seconds=wait_timeout_seconds,
            ),
        )

    def renew(self, lease_id: str, *, holder: str, ttl_seconds: float = 30.0) -> LeaseRecord:
        window = self._windows.get((self.lock_key, lease_id))
        if window is not None:  # a heartbeat must not cut an open write window short
            ttl_seconds = max(ttl_seconds, (window - _utc_now()).total_seconds())
        lease = self._call("renew", lease_id, holder=holder, ttl_seconds=ttl_seconds)
        opened = self._windows.get((self.lock_key, lease_id))
        if opened is not None and opened != window:
            # A window opened while this renewal was on its way and may have been cut short.
            left = (opened - _utc_now()).total_seconds()
            if left > ttl_seconds:
                lease = self._call("renew", lease_id, holder=holder, ttl_seconds=left)
        return lease

    def release(self, lease_id: str, *, holder: str) -> None:
        _forget(self, lease_id)
        self._windows.pop((self.lock_key, lease_id), None)
        self._call("release", lease_id, holder=holder)
        _forget(self, lease_id, released=True)

    def verify_ownership(self, lease: LeaseRecord) -> LeaseRecord:
        return self._call("verify_ownership", lease)

    def current_lease(self) -> LeaseRecord | None:
        return self._call("current_lease")

    def open_write_window(self, lease: LeaseRecord, *, seconds: float) -> LeaseRecord:
        # Set first, so a heartbeat arriving now cannot shorten the lease again.
        self._windows[self.lock_key, lease.lease_id] = _utc_now() + timedelta(seconds=seconds)
        try:
            return self.renew(lease.lease_id, holder=lease.holder, ttl_seconds=seconds)
        except BaseException:
            self._windows.pop((self.lock_key, lease.lease_id), None)
            raise

    def close_write_window(self, lease: LeaseRecord) -> LeaseRecord:
        self._windows.pop((self.lock_key, lease.lease_id), None)
        return self.verify_ownership(lease)


def tracked(lock: Any) -> Any:
    """Return `lock`, wrapped only if it does not already track leases."""
    if lock is None or callable(getattr(lock, "open_write_window", None)):
        return lock
    return TrackedLeaseLock(lock)


@contextmanager
def writer_lease(
    lock: Any, holder: str, *, wait_timeout_seconds: float = 0.0, renew: bool = False
) -> Iterator[ManagedLeaseSession | None]:
    """Hold `lock` for the block. Re-entrant: reuses a live lease this thread already holds.

    If this thread's lease was lost, the outer block's data is stale, so nested use fails.
    With ``renew``, a new lease is kept alive by heartbeat and its session is yielded, so the
    caller can verify ownership before writing. Otherwise, and when re-entered, yields None.
    """
    held = held_leases(lock) if lock is not None else []
    current = lock.current_lease() if held else None
    if lock is None or (current is not None and current.lease_id in {h.lease_id for h in held}):
        yield None
        return
    if held:
        raise ConcurrencyConflictError(
            f"Lease '{held[-1].lease_id}' was lost; refusing to continue under a new one."
        )
    lease = lock.acquire(holder, wait_timeout_seconds=wait_timeout_seconds)
    if not renew:
        try:
            yield None
        finally:
            lock.release(lease.lease_id, holder=holder)
        return
    session = ManagedLeaseSession(lock, lease, ttl_seconds=30.0)
    try:
        yield session
    finally:
        session.release_safely()


@contextmanager
def shared_writer_leases(
    locks: tuple[Any, ...], holder: str, *, wait_timeout_seconds: float = 0.0
) -> Iterator[Any]:
    """Hold each distinct lock in ``locks``; yields a check to call just before writing."""
    distinct: dict[Any, Any] = {}
    for lock in locks:
        if lock is not None:
            distinct.setdefault(_lock_key(lock), tracked(lock))
    with contextlib.ExitStack() as stack:
        sessions = [
            stack.enter_context(
                writer_lease(lock, holder, wait_timeout_seconds=wait_timeout_seconds, renew=True)
            )
            for lock in distinct.values()
        ]

        def verify() -> None:
            for session in sessions:
                if session is not None:
                    session.verify_before_commit()

        yield verify


class LeasedService:
    """A service whose multi-write steps run under the writer lease."""

    _consistency: Any
    transport: Any

    def _run_locked(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        fn: Any,
        compensate: bool = True,
        advance_epoch: bool = False,
    ) -> Any:
        if compensate and self._consistency is not None:
            result, _ = self._consistency.execute_mutation(
                actor_id=actor_id,
                operation=operation,
                resource_type=resource_type,
                resource_id=resource_id,
                classification=classification,
                fn=lambda _tx: fn(),
                advance_epoch=advance_epoch,
            )
            return result
        if self._consistency is not None:
            with self._consistency._acquire_writer_coordination(actor_id):
                return fn()
        with writer_lease(getattr(self.transport, "writer_lock", None), actor_id):
            return fn()


def under_writer_lease(method: Any) -> Any:
    """Run a multi-write service method inside its service's `_run_locked` lease."""

    @functools.wraps(method)
    def run(self: Any, *args: Any, actor: Any, **kwargs: Any) -> Any:
        return self._run_locked(
            actor_id=str(getattr(actor, "agent_id", "unverified")),
            operation=method.__name__,
            resource_type="",
            resource_id="",
            classification="internal",
            fn=lambda: method(self, *args, actor=actor, **kwargs),
            compensate=False,
        )

    return run


class ManagedLeaseSession:
    """Manages heartbeat lease renewal, transaction timeout, and pre-commit ownership checks."""

    def __init__(
        self,
        backend: WriterLockBackend,
        lease: LeaseRecord,
        *,
        ttl_seconds: float,
        renew_interval_seconds: float | None = None,
        transaction_timeout_seconds: float | None = None,
        auto_renew: bool = True,
    ) -> None:
        self._backend = backend
        self._state_lock = threading.Lock()
        self._lease = _remember(backend, lease)
        self._ttl_seconds = ttl_seconds
        self._renew_interval = (
            renew_interval_seconds
            if renew_interval_seconds is not None
            else max(0.05, ttl_seconds / 3.0)
        )
        self._tx_timeout = transaction_timeout_seconds
        self._started_at = time.monotonic()
        self._stop_event = threading.Event()
        self._loss_reason: str | None = None
        self._released = False
        self._thread: threading.Thread | None = None
        if auto_renew:
            self._thread = threading.Thread(
                target=self._heartbeat_loop,
                name=f"lease-renew-{lease.lease_id}",
                daemon=True,
            )
            self._thread.start()

    @property
    def lease(self) -> LeaseRecord:
        with self._state_lock:
            return self._lease

    @property
    def fencing_token(self) -> int:
        with self._state_lock:
            return self._lease.fencing_token

    def _check_timeout_unlocked(self) -> None:
        if self._tx_timeout is not None and (time.monotonic() - self._started_at) >= self._tx_timeout:
            reason = (
                f"Transaction exceeded maximum timeout ({self._tx_timeout:.3f}s) "
                f"for lease '{self._lease.lease_id}'"
            )
            self._loss_reason = self._loss_reason or reason
            raise ConcurrencyConflictError(reason)

    def _heartbeat_loop(self) -> None:
        while not self._stop_event.wait(timeout=self._renew_interval):
            with self._state_lock:
                if self._released:
                    return
                if (
                    self._tx_timeout is not None
                    and (time.monotonic() - self._started_at) >= self._tx_timeout
                ):
                    self._loss_reason = (
                        f"Transaction exceeded maximum timeout ({self._tx_timeout:.3f}s); "
                        "stopping lease renewal"
                    )
                    return
                current = self._lease
            try:
                renewed = self._backend.renew(
                    current.lease_id,
                    holder=current.holder,
                    ttl_seconds=self._ttl_seconds,
                )
            except (DriveMemoryError, OSError) as exc:
                with self._state_lock:
                    self._loss_reason = (
                        f"Lease '{current.lease_id}' lost during heartbeat renewal: {exc}"
                    )
                return
            with self._state_lock:
                if self._released:
                    return
                self._lease = renewed

    def verify_before_commit(self) -> LeaseRecord:
        """Verify timeout, heartbeat health, and live backend ownership immediately before commit."""
        with self._state_lock:
            self._check_timeout_unlocked()
            if self._loss_reason is not None:
                raise ConcurrencyConflictError(self._loss_reason)
            current = self._lease
        verified = self._backend.verify_ownership(current)
        with self._state_lock:
            self._check_timeout_unlocked()
            self._lease = verified
            return verified

    def stop(self) -> None:
        """Stop the background heartbeat thread without releasing the lease."""
        self._stop_event.set()
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(timeout=2.0)

    def release_safely(self) -> None:
        """Stop renewal and release only if still owned; never delete a newer writer's lease."""
        with self._state_lock:
            if self._released:
                return
            self._released = True
            current = self._lease
        _forget(self._backend, current.lease_id)
        self.stop()
        with contextlib.suppress(DriveMemoryError, OSError):
            self._backend.release(current.lease_id, holder=current.holder)


class _RenewableLock:
    """Renewal and write windows, shared by the built-in locks through their own `_renew`."""

    _renew: Any

    def renew(
        self,
        lease_id: str,
        *,
        holder: str,
        ttl_seconds: float = 30.0,
    ) -> LeaseRecord:
        return self._renew(lease_id, holder=holder, ttl_seconds=ttl_seconds)

    def open_write_window(self, lease: LeaseRecord, *, seconds: float) -> LeaseRecord:
        """Extend the lease over one remote write and mark that write as in flight."""
        return self._renew(lease.lease_id, holder=lease.holder, ttl_seconds=seconds, window=True)

    def close_write_window(self, lease: LeaseRecord) -> LeaseRecord:
        """Clear the in-flight mark once the remote write has returned."""
        return self._renew(lease.lease_id, holder=lease.holder, ttl_seconds=0.0, window=False)


class AtomicFileLeaseLock(_RenewableLock):
    """Cross-platform filesystem atomic lease lock for multi-instance & multi-process writers."""

    def __init__(self, lock_path: Path) -> None:
        self.lock_path = Path(lock_path)
        self.lock_key = ("file", str(self.lock_path.resolve()))
        self._ctl_path = self.lock_path.with_suffix(self.lock_path.suffix + ".ctl")
        self._fence_path = self.lock_path.with_suffix(self.lock_path.suffix + ".fence")
        self._guard_path = self._ctl_path.with_suffix(".guard")
        self._reclaim_path = self._ctl_path.with_suffix(".reclaim")
        self._hostname = socket.gethostname()

    def _read_guard_record(self, path: Path) -> dict[str, Any] | None:
        delay = 0.002
        for attempt in range(8):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(raw, dict) or "guard_id" not in raw:
                    return None
                return raw
            except PermissionError:
                if attempt == 7:
                    return None
                time.sleep(delay)
                delay = min(0.02, delay * 1.5)
            except (OSError, ValueError, json.JSONDecodeError):
                return None
        return None

    def _is_guard_owner_dead(self, guard: dict[str, Any]) -> bool:
        """Return True ONLY when ownership is on this host and OS confirms the PID is dead."""
        host = str(guard.get("hostname", ""))
        pid = int(guard.get("pid", 0))
        if not host or host != self._hostname:
            return False
        if pid <= 0:
            return True
        return not is_pid_alive(pid)

    def _publish_guard_atomically(self, target: Path, payload: dict[str, Any]) -> bool:
        """Publish a complete JSON guard file atomically via temp + fsync + os.link.

        Eliminates the zero-byte window between file creation and metadata write.
        """
        tmp = target.with_name(f".{target.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
        data = json.dumps(payload, sort_keys=True).encode("utf-8")
        try:
            fd = os.open(str(tmp), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            try:
                os.write(fd, data)
                os.fsync(fd)
            finally:
                os.close(fd)
            try:
                os.link(str(tmp), str(target))
                return True
            except FileExistsError:
                return False
            except OSError:
                # Fallback if filesystem disallows hard links (e.g., certain FAT/network mounts)
                try:
                    excl_fd = os.open(
                        str(target),
                        os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                        0o600,
                    )
                    try:
                        os.write(excl_fd, data)
                        os.fsync(excl_fd)
                    finally:
                        os.close(excl_fd)
                    return True
                except FileExistsError:
                    return False
        finally:
            with contextlib.suppress(OSError):
                tmp.unlink(missing_ok=True)

    def _unlink_guard_if_owner(self, target: Path, expected_guard_id: str) -> bool:
        """Unlink `target` only if its persisted `guard_id` still matches `expected_guard_id`.

        Retries transient Windows NTFS PermissionError (WinError 32) when competing
        readers briefly hold the guard file open, preventing an owner from leaking its
        own live-PID guard.
        """
        current = self._read_guard_record(target)
        if current is None or current.get("guard_id") != expected_guard_id:
            return False
        delay = 0.002
        for attempt in range(12):
            try:
                target.unlink(missing_ok=True)
                return True
            except PermissionError:
                if attempt == 11:
                    return False
                time.sleep(delay)
                delay = min(0.025, delay * 1.5)
            except OSError:
                return False
        return False

    def _try_reclaim_dead_guard(self, dead_guard_id: str) -> bool:
        """Serialize stale guard reclamation so simultaneous recoverers never delete a live guard."""
        reclaim_id = f"RECLAIM-{uuid.uuid4().hex[:12].upper()}"
        reclaim_payload = {
            "guard_id": reclaim_id,
            "pid": os.getpid(),
            "hostname": self._hostname,
            "acquired_at": _format_utc(_utc_now()),
            "target_guard_id": dead_guard_id,
        }
        if not self._publish_guard_atomically(self._reclaim_path, reclaim_payload):
            # Clean up an orphaned .reclaim ONLY if its owning PID is confirmed dead
            other_reclaim = self._read_guard_record(self._reclaim_path)
            if other_reclaim is not None and self._is_guard_owner_dead(other_reclaim):
                self._unlink_guard_if_owner(self._reclaim_path, str(other_reclaim["guard_id"]))
            return False
        try:
            # Re-read target guard under the serialized .reclaim mutex and verify BOTH id and dead PID
            current = self._read_guard_record(self._guard_path)
            if current is None:
                return False
            if current.get("guard_id") != dead_guard_id:
                return False
            if not self._is_guard_owner_dead(current):
                return False
            return self._unlink_guard_if_owner(self._guard_path, dead_guard_id)
        finally:
            self._unlink_guard_if_owner(self._reclaim_path, reclaim_id)

    @contextmanager
    def _control_mutex(self, *, timeout_seconds: float = 5.0) -> Iterator[None]:
        """Owner-aware cross-process mutex guarding fencing-counter, renewal, and reclamation.

        Never evicts a live delayed process based on file age alone; only reclaims guards
        whose owning PID on this host is confirmed dead via OS liveness check under a
        serialized, identity-verified `.reclaim` mutex.
        """
        import random

        try:
            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise DriveUnavailableError(f"Writer lock folder is unusable: {exc}") from exc
        deadline = time.monotonic() + max(0.05, timeout_seconds)
        my_guard_id = f"GRD-{uuid.uuid4().hex[:12].upper()}"
        guard_payload = {
            "guard_id": my_guard_id,
            "pid": os.getpid(),
            "hostname": self._hostname,
            "acquired_at": _format_utc(_utc_now()),
        }
        fd: int | None = None
        locked_via_os = False

        while True:
            if self._publish_guard_atomically(self._guard_path, guard_payload):
                try:
                    fd = os.open(str(self._ctl_path), os.O_CREAT | os.O_RDWR, 0o600)
                    if os.fstat(fd).st_size == 0:
                        os.write(fd, b"0")
                    _try_platform_fd_lock(fd)
                    locked_via_os = True
                    break
                except OSError:
                    if fd is not None:
                        with contextlib.suppress(OSError):
                            os.close(fd)
                        fd = None
                    # Release our guard before retrying if OS fd lock is temporarily held
                    self._unlink_guard_if_owner(self._guard_path, my_guard_id)
            else:
                existing_guard = self._read_guard_record(self._guard_path)
                if (
                    existing_guard is not None
                    and self._is_guard_owner_dead(existing_guard)
                    and self._try_reclaim_dead_guard(str(existing_guard["guard_id"]))
                ):
                    continue
            if time.monotonic() >= deadline:
                raise ConcurrencyConflictError(
                    f"Timed out acquiring lock control guard for {self.lock_path}"
                ) from None
            time.sleep(random.uniform(0.002, 0.01))

        try:
            yield
        finally:
            if fd is not None:
                if locked_via_os:
                    _release_platform_fd_lock(fd)
                with contextlib.suppress(OSError):
                    os.close(fd)
            self._unlink_guard_if_owner(self._guard_path, my_guard_id)

    def _read_state(self, path: Path) -> str | None:
        """Read a lock file. None means it does not exist; unreadable is an error, never empty."""
        delay = 0.002
        for attempt in range(8):
            try:
                return path.read_text(encoding="utf-8")
            except FileNotFoundError:
                return None
            except UnicodeDecodeError:
                return ""  # damaged, like any other unusable content
            except OSError as exc:
                if attempt == 7:
                    raise DriveUnavailableError(
                        f"Cannot read writer lock state {path.name}: {exc}"
                    ) from exc
                time.sleep(delay)
                delay = min(0.05, delay * 2)
        return None

    def _next_fencing_token_locked(self) -> int:
        raw = self._read_state(self._fence_path)
        try:
            nxt = 1 if raw is None else int(raw) + 1
        except ValueError as exc:
            raise ConcurrencyConflictError(
                f"Fencing counter {self._fence_path.name} is damaged; restore it before writing."
            ) from exc
        tmp = self._fence_path.with_suffix(f".tmp.{os.getpid()}.{uuid.uuid4().hex[:8]}")
        tmp.write_text(str(nxt), encoding="utf-8")
        _atomic_replace(tmp, self._fence_path)
        return nxt

    def _read_existing_lease(self) -> LeaseRecord | None:
        text = self._read_state(self.lock_path)
        if text is None:
            return None
        try:
            raw = json.loads(text)
            if not isinstance(raw, dict) or "lease_id" not in raw:
                return None
            lease = LeaseRecord.from_dict(raw)
            # An expiry that cannot be compared is damage too, not an expired lease.
            if datetime.fromisoformat(lease.expires_at).tzinfo is None:
                return None
            return lease
        except (ValueError, KeyError, TypeError):
            return None

    def _is_lease_stale(self, lease: LeaseRecord, now_dt: datetime) -> bool:
        try:
            exp_dt = datetime.fromisoformat(lease.expires_at)
        except ValueError:
            return True
        if now_dt >= exp_dt:
            return True
        if lease.write_window_open(now_dt):
            # Its remote write may still be running even if the process has died.
            return False
        return bool(
            lease.hostname == self._hostname and lease.pid > 0 and not is_pid_alive(lease.pid)
        )

    def current_lease(self) -> LeaseRecord | None:
        lease = self._read_existing_lease()
        if lease is None:
            return None
        if self._is_lease_stale(lease, _utc_now()):
            return None
        return lease

    def verify_ownership(self, lease: LeaseRecord) -> LeaseRecord:
        """Verify under control mutex that `lease` is still live, owned, and unfenced."""
        with self._control_mutex():
            existing = self._read_existing_lease()
            if existing is None:
                raise ConcurrencyConflictError(
                    f"Lease '{lease.lease_id}' is no longer active; aborting commit."
                )
            if (
                existing.lease_id != lease.lease_id
                or existing.holder != lease.holder
                or existing.fencing_token != lease.fencing_token
            ):
                raise ConcurrencyConflictError(
                    f"Lease '{lease.lease_id}' (token={lease.fencing_token}) was superseded "
                    f"by '{existing.lease_id}' (holder='{existing.holder}', token={existing.fencing_token})."
                )
            now_dt = _utc_now()
            if now_dt >= datetime.fromisoformat(existing.expires_at):
                raise ConcurrencyConflictError(
                    f"Lease '{lease.lease_id}' expired at {existing.expires_at}; aborting commit."
                )
            return existing

    def acquire(
        self,
        holder: str,
        *,
        ttl_seconds: float = 30.0,
        wait_timeout_seconds: float = 0.0,
    ) -> LeaseRecord:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be > 0")
        try:
            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise DriveUnavailableError(f"Writer lock folder is unusable: {exc}") from exc
        deadline = time.monotonic() + max(0.0, wait_timeout_seconds)

        while True:
            with self._control_mutex():
                now_dt = _utc_now()
                existing = self._read_existing_lease()
                if existing is not None and self._is_lease_stale(existing, now_dt):
                    with contextlib.suppress(OSError):
                        self.lock_path.unlink(missing_ok=True)
                    existing = None
                elif existing is None and self.lock_path.is_file():
                    # Damaged file. Its owner may still be uploading, so wait out a write window.
                    with contextlib.suppress(OSError):
                        if (time.time() - self.lock_path.stat().st_mtime) > DAMAGED_LOCK_WAIT_SECONDS:
                            self.lock_path.unlink(missing_ok=True)

                if existing is None:
                    token = self._next_fencing_token_locked()
                    lease = LeaseRecord(
                        lease_id=f"LEASE-{uuid.uuid4().hex[:12].upper()}",
                        holder=holder,
                        pid=os.getpid(),
                        hostname=self._hostname,
                        acquired_at=_format_utc(now_dt),
                        expires_at=_format_utc(now_dt + timedelta(seconds=ttl_seconds)),
                        fencing_token=token,
                    )
                    try:
                        fd = os.open(
                            str(self.lock_path),
                            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                            0o600,
                        )
                        try:
                            payload = json.dumps(lease.to_dict(), sort_keys=True).encode("utf-8")
                            os.write(fd, payload)
                            os.fsync(fd)
                        finally:
                            os.close(fd)
                        return _remember(self, lease)
                    except FileExistsError:
                        existing = self._read_existing_lease()

            if time.monotonic() >= deadline:
                holder_name = existing.holder if existing is not None else "another writer"
                exp_info = existing.expires_at if existing is not None else "unknown"
                raise ConcurrencyConflictError(
                    f"Consistency writer lease held by '{holder_name}' until {exp_info}"
                )
            time.sleep(min(0.01, max(0.002, deadline - time.monotonic())))

    def _renew(
        self,
        lease_id: str,
        *,
        holder: str,
        ttl_seconds: float,
        window: bool | None = None,
    ) -> LeaseRecord:
        if ttl_seconds <= 0 and window is not False:
            raise ValueError("ttl_seconds must be > 0")
        with self._control_mutex():
            existing = self._read_existing_lease()
            if existing is None:
                raise ConcurrencyConflictError("Cannot renew lease: no active lease exists.")
            if existing.lease_id != lease_id or existing.holder != holder:
                raise PermissionDeniedError("Cannot renew another writer's lease.")
            now_dt = _utc_now()
            if now_dt >= datetime.fromisoformat(existing.expires_at):
                raise ConcurrencyConflictError(f"Cannot renew expired lease '{lease_id}'.")
            renewed = _renewed(existing, now_dt, ttl_seconds, window, self._hostname)
            tmp = self.lock_path.with_suffix(f".renew.{os.getpid()}.{uuid.uuid4().hex[:8]}")
            tmp.write_text(json.dumps(renewed.to_dict(), sort_keys=True), encoding="utf-8")
            _atomic_replace(tmp, self.lock_path)
            return renewed

    def release(self, lease_id: str, *, holder: str) -> None:
        _forget(self, lease_id)
        with self._control_mutex():
            existing = self._read_existing_lease()
            if existing is None:
                return
            if existing.lease_id != lease_id or existing.holder != holder:
                raise PermissionDeniedError("Cannot release another writer's lease.")
            with contextlib.suppress(OSError):
                self.lock_path.unlink(missing_ok=True)
        _forget(self, lease_id, released=True)


class InMemoryAtomicLeaseLock(_RenewableLock):
    """Thread-safe in-process atomic lease lock attached to InMemoryTestDriveTransport."""

    def __init__(self) -> None:
        self._mutex = threading.Lock()
        self._cond = threading.Condition(self._mutex)
        self._active: LeaseRecord | None = None
        self._fencing_token = 0
        self._hostname = socket.gethostname()

    def _is_stale_locked(self, now_dt: datetime) -> bool:
        if self._active is None:
            return True
        return now_dt >= datetime.fromisoformat(self._active.expires_at)

    def current_lease(self) -> LeaseRecord | None:
        with self._mutex:
            if self._active is not None and not self._is_stale_locked(_utc_now()):
                return self._active
            return None

    def verify_ownership(self, lease: LeaseRecord) -> LeaseRecord:
        with self._mutex:
            if self._active is None:
                raise ConcurrencyConflictError(
                    f"Lease '{lease.lease_id}' is no longer active; aborting commit."
                )
            if (
                self._active.lease_id != lease.lease_id
                or self._active.holder != lease.holder
                or self._active.fencing_token != lease.fencing_token
            ):
                raise ConcurrencyConflictError(
                    f"Lease '{lease.lease_id}' (token={lease.fencing_token}) was superseded "
                    f"by '{self._active.lease_id}' (holder='{self._active.holder}', "
                    f"token={self._active.fencing_token})."
                )
            if self._is_stale_locked(_utc_now()):
                raise ConcurrencyConflictError(
                    f"Lease '{lease.lease_id}' expired at {self._active.expires_at}; aborting commit."
                )
            return self._active

    def acquire(
        self,
        holder: str,
        *,
        ttl_seconds: float = 30.0,
        wait_timeout_seconds: float = 0.0,
    ) -> LeaseRecord:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be > 0")
        deadline = time.monotonic() + max(0.0, wait_timeout_seconds)
        with self._cond:
            while True:
                now_dt = _utc_now()
                if self._active is None or self._is_stale_locked(now_dt):
                    self._fencing_token += 1
                    lease = LeaseRecord(
                        lease_id=f"LEASE-{uuid.uuid4().hex[:12].upper()}",
                        holder=holder,
                        pid=os.getpid(),
                        hostname=self._hostname,
                        acquired_at=_format_utc(now_dt),
                        expires_at=_format_utc(now_dt + timedelta(seconds=ttl_seconds)),
                        fencing_token=self._fencing_token,
                    )
                    self._active = lease
                    return _remember(self, lease)

                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ConcurrencyConflictError(
                        f"Consistency writer lease held by '{self._active.holder}' "
                        f"until {self._active.expires_at}"
                    )
                self._cond.wait(timeout=min(0.02, remaining))

    def _renew(
        self,
        lease_id: str,
        *,
        holder: str,
        ttl_seconds: float,
        window: bool | None = None,
    ) -> LeaseRecord:
        if ttl_seconds <= 0 and window is not False:
            raise ValueError("ttl_seconds must be > 0")
        with self._cond:
            if self._active is None:
                raise ConcurrencyConflictError("Cannot renew lease: no active lease exists.")
            if self._active.lease_id != lease_id or self._active.holder != holder:
                raise PermissionDeniedError("Cannot renew another writer's lease.")
            now_dt = _utc_now()
            if self._is_stale_locked(now_dt):
                raise ConcurrencyConflictError(f"Cannot renew expired lease '{lease_id}'.")
            self._active = _renewed(self._active, now_dt, ttl_seconds, window, self._hostname)
            return self._active

    def release(self, lease_id: str, *, holder: str) -> None:
        _forget(self, lease_id)
        with self._cond:
            if self._active is None:
                return
            if self._active.lease_id != lease_id or self._active.holder != holder:
                raise PermissionDeniedError("Cannot release another writer's lease.")
            self._active = None
            self._cond.notify_all()
        _forget(self, lease_id, released=True)
