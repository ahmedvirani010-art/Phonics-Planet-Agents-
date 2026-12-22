"""Cross-platform atomic writer coordination and lease management (MEM-08).

Provides Windows- and POSIX-compatible atomic writer locking with zero unconditional
`fcntl` dependency and zero reliance on non-atomic read-then-write Drive JSON files:

1. `AtomicFileLeaseLock`: Kernel-atomic lockfile creation (`os.open` with `O_CREAT | O_EXCL`),
   platform descriptor locking (`msvcrt` on Windows, `fcntl` on POSIX) for control-path
   mutual exclusion, monotonic fencing tokens, lease renewal via atomic `os.replace`,
   owner-verified release, and atomic stale-lease / terminated-process reclamation.
   Lockfiles are closed immediately after `os.fsync` so Windows NTFS never raises
   `WinError 32` sharing violations on inspection, renewal, or reclamation.
2. `InMemoryAtomicLeaseLock`: Shared mutex-backed atomic lease lock attached to a single
   `InMemoryTestDriveTransport` instance for deterministic synthetic multi-instance tests.
"""

from __future__ import annotations

import contextlib
import json
import os
import socket
import threading
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from core.exceptions import ConcurrencyConflictError, PermissionDeniedError


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _format_utc(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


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
            # Conservative fallback: if liveness cannot be disproved, rely on TTL expiry.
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

    def to_dict(self) -> dict[str, Any]:
        return {
            "lease_id": self.lease_id,
            "holder": self.holder,
            "pid": self.pid,
            "hostname": self.hostname,
            "acquired_at": self.acquired_at,
            "expires_at": self.expires_at,
            "fencing_token": self.fencing_token,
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

    def current_lease(self) -> LeaseRecord | None: ...


class AtomicFileLeaseLock:
    """Cross-platform filesystem atomic lease lock for multi-instance & multi-process writers."""

    def __init__(self, lock_path: Path) -> None:
        self.lock_path = Path(lock_path)
        self._ctl_path = self.lock_path.with_suffix(self.lock_path.suffix + ".ctl")
        self._fence_path = self.lock_path.with_suffix(self.lock_path.suffix + ".fence")
        self._hostname = socket.gethostname()

    @contextmanager
    def _control_mutex(self, *, timeout_seconds: float = 2.0) -> Iterator[None]:
        """Short-lived cross-process mutex guarding fencing-counter, renewal, and reclamation."""
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + max(0.05, timeout_seconds)
        fd: int | None = None
        locked_via_os = False
        guard_path = self._ctl_path.with_suffix(".guard")

        while True:
            try:
                guard_fd = os.open(
                    str(guard_path),
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                    0o600,
                )
                os.write(guard_fd, str(os.getpid()).encode("utf-8"))
                os.close(guard_fd)
                try:
                    fd = os.open(str(self._ctl_path), os.O_CREAT | os.O_RDWR, 0o600)
                    if os.fstat(fd).st_size == 0:
                        os.write(fd, b"0")
                    _try_platform_fd_lock(fd)
                    locked_via_os = True
                except OSError:
                    if fd is not None:
                        with contextlib.suppress(OSError):
                            os.close(fd)
                        fd = None
                break
            except FileExistsError:
                # Reclaim orphaned short-lived guard if older than 5 seconds
                with contextlib.suppress(OSError):
                    age = time.time() - guard_path.stat().st_mtime
                    if age > 5.0:
                        guard_path.unlink(missing_ok=True)
                        continue
                if time.monotonic() >= deadline:
                    raise ConcurrencyConflictError(
                        f"Timed out acquiring lock control guard for {self.lock_path}"
                    ) from None
                time.sleep(0.005)

        try:
            yield
        finally:
            if fd is not None:
                if locked_via_os:
                    _release_platform_fd_lock(fd)
                with contextlib.suppress(OSError):
                    os.close(fd)
            with contextlib.suppress(OSError):
                guard_path.unlink(missing_ok=True)

    def _next_fencing_token_locked(self) -> int:
        current = 0
        if self._fence_path.is_file():
            with contextlib.suppress(OSError, ValueError):
                current = int(self._fence_path.read_text(encoding="utf-8").strip() or "0")
        nxt = current + 1
        tmp = self._fence_path.with_suffix(f".tmp.{os.getpid()}.{uuid.uuid4().hex[:8]}")
        tmp.write_text(str(nxt), encoding="utf-8")
        os.replace(tmp, self._fence_path)
        return nxt

    def _read_existing_lease(self) -> LeaseRecord | None:
        if not self.lock_path.is_file():
            return None
        try:
            raw = json.loads(self.lock_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or "lease_id" not in raw:
                return None
            return LeaseRecord.from_dict(raw)
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            return None

    def _is_lease_stale(self, lease: LeaseRecord, now_dt: datetime) -> bool:
        try:
            exp_dt = datetime.fromisoformat(lease.expires_at)
        except ValueError:
            return True
        if now_dt >= exp_dt:
            return True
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

    def acquire(
        self,
        holder: str,
        *,
        ttl_seconds: float = 30.0,
        wait_timeout_seconds: float = 0.0,
    ) -> LeaseRecord:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be > 0")
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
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
                    # Corrupted or zero-byte partial lockfile older than grace window
                    with contextlib.suppress(OSError):
                        if (time.time() - self.lock_path.stat().st_mtime) > 1.0:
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
                        return lease
                    except FileExistsError:
                        existing = self._read_existing_lease()

            if time.monotonic() >= deadline:
                holder_name = existing.holder if existing is not None else "another writer"
                exp_info = existing.expires_at if existing is not None else "unknown"
                raise ConcurrencyConflictError(
                    f"Consistency writer lease held by '{holder_name}' until {exp_info}"
                )
            time.sleep(min(0.01, max(0.002, deadline - time.monotonic())))

    def renew(
        self,
        lease_id: str,
        *,
        holder: str,
        ttl_seconds: float = 30.0,
    ) -> LeaseRecord:
        if ttl_seconds <= 0:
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
            renewed = LeaseRecord(
                lease_id=existing.lease_id,
                holder=existing.holder,
                pid=os.getpid(),
                hostname=self._hostname,
                acquired_at=existing.acquired_at,
                expires_at=_format_utc(now_dt + timedelta(seconds=ttl_seconds)),
                fencing_token=existing.fencing_token,
            )
            tmp = self.lock_path.with_suffix(f".renew.{os.getpid()}.{uuid.uuid4().hex[:8]}")
            tmp.write_text(json.dumps(renewed.to_dict(), sort_keys=True), encoding="utf-8")
            os.replace(tmp, self.lock_path)
            return renewed

    def release(self, lease_id: str, *, holder: str) -> None:
        with self._control_mutex():
            existing = self._read_existing_lease()
            if existing is None:
                return
            if existing.lease_id != lease_id or existing.holder != holder:
                raise PermissionDeniedError("Cannot release another writer's lease.")
            with contextlib.suppress(OSError):
                self.lock_path.unlink(missing_ok=True)


class InMemoryAtomicLeaseLock:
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
                    return lease

                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ConcurrencyConflictError(
                        f"Consistency writer lease held by '{self._active.holder}' "
                        f"until {self._active.expires_at}"
                    )
                self._cond.wait(timeout=min(0.02, remaining))

    def renew(
        self,
        lease_id: str,
        *,
        holder: str,
        ttl_seconds: float = 30.0,
    ) -> LeaseRecord:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be > 0")
        with self._cond:
            if self._active is None:
                raise ConcurrencyConflictError("Cannot renew lease: no active lease exists.")
            if self._active.lease_id != lease_id or self._active.holder != holder:
                raise PermissionDeniedError("Cannot renew another writer's lease.")
            now_dt = _utc_now()
            if self._is_stale_locked(now_dt):
                raise ConcurrencyConflictError(f"Cannot renew expired lease '{lease_id}'.")
            self._active = LeaseRecord(
                lease_id=self._active.lease_id,
                holder=self._active.holder,
                pid=os.getpid(),
                hostname=self._hostname,
                acquired_at=self._active.acquired_at,
                expires_at=_format_utc(now_dt + timedelta(seconds=ttl_seconds)),
                fencing_token=self._active.fencing_token,
            )
            return self._active

    def release(self, lease_id: str, *, holder: str) -> None:
        with self._cond:
            if self._active is None:
                return
            if self._active.lease_id != lease_id or self._active.holder != holder:
                raise PermissionDeniedError("Cannot release another writer's lease.")
            self._active = None
            self._cond.notify_all()

    def force_inject_lease(self, lease: LeaseRecord) -> None:
        """Test helper for simulating active or expired leases on synthetic transport."""
        with self._cond:
            self._active = lease
            self._fencing_token = max(self._fencing_token, lease.fencing_token)
