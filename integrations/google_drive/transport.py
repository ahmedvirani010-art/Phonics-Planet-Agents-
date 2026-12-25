"""Storage transport implementations for Google Drive persistent memory."""

from __future__ import annotations

import copy
import json
import re
import subprocess
from typing import Any, Protocol

from core.exceptions import (
    DriveUnavailableError,
    PermissionDeniedError,
    WriteVerificationError,
)


class DriveTransport(Protocol):
    """Transport abstraction for Google Drive operations."""

    def read_json(self, path: str) -> dict[str, Any]: ...
    def write_json(self, path: str, payload: dict[str, Any]) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list_paths(self, prefix: str) -> list[str]: ...


class _FencingHighWater:
    """Read access to the highest fencing token a transport has accepted."""

    @property
    def highwater_fencing_token(self) -> int:
        with self._fence_mutex:
            return self._highwater_fencing_token


class Availability:
    """Lets a test transport simulate Drive being unreachable."""

    available: bool

    def _check_available(self) -> None:
        if not self.available:
            raise DriveUnavailableError("Google Drive transport unavailable")


class InMemoryTestDriveTransport(Availability, _FencingHighWater):
    """Isolated synthetic Drive transport for unit and integration testing."""

    def __init__(
        self,
        initial_files: dict[str, dict[str, Any]] | None = None,
        available: bool = True,
    ) -> None:
        import threading

        from services.writer_lock import InMemoryAtomicLeaseLock

        self._files: dict[str, dict[str, Any]] = copy.deepcopy(initial_files or {})
        self.available = available
        self.fail_next_verify = False
        self.fail_checkpoint_writes = False
        self.corrupt_next_write = False
        self.writer_lock = InMemoryAtomicLeaseLock()
        self._fence_mutex = threading.Lock()
        self._highwater_fencing_token = 0

    def _enforce_fencing_token(self, fencing_token: int | None) -> None:
        if fencing_token is None:
            return
        from core.exceptions import ConcurrencyConflictError

        with self._fence_mutex:
            if fencing_token < self._highwater_fencing_token:
                raise ConcurrencyConflictError(
                    f"Stale fencing token {fencing_token} < persisted high-water "
                    f"{self._highwater_fencing_token}; refusing mutation."
                )
            self._highwater_fencing_token = max(self._highwater_fencing_token, fencing_token)

    def read_json(self, path: str) -> dict[str, Any]:
        self._check_available()
        if path not in self._files:
            raise FileNotFoundError(f"Drive record not found: {path}")
        if self.fail_next_verify:
            self.fail_next_verify = False
            raise WriteVerificationError(f"Verification mismatch for {path}")
        return copy.deepcopy(self._files[path])

    def write_json(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        fencing_token: int | None = None,
    ) -> None:
        self._check_available()
        self._enforce_fencing_token(fencing_token)
        if self.fail_checkpoint_writes and "/Checkpoints/" in path:
            raise DriveUnavailableError(f"Simulated checkpoint write failure for {path}")
        stored = copy.deepcopy(payload)
        if self.corrupt_next_write:
            self.corrupt_next_write = False
            stored = {"id": stored.get("id"), "record_version": -1}
        self._files[path] = stored

    def exists(self, path: str) -> bool:
        self._check_available()
        return path in self._files

    def list_paths(self, prefix: str) -> list[str]:
        self._check_available()
        return sorted(p for p in self._files if p.startswith(prefix))

    def delete(self, path: str, *, fencing_token: int | None = None) -> None:
        """Remove a synthetic file (test transport only; used by governed rollback)."""
        self._check_available()
        self._enforce_fencing_token(fencing_token)
        self._files.pop(path, None)


class LocalDirectoryDriveTransport:
    """Cross-platform filesystem-backed DriveTransport for local staging & multiprocess tests."""

    def __init__(self, root_dir: Any, *, lock_path: Any = None) -> None:
        import os
        from pathlib import Path

        from services.writer_lock import AtomicFileLeaseLock

        self.root_dir = Path(root_dir).resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)
        resolved_lock = (
            Path(lock_path).resolve()
            if lock_path is not None
            else self.root_dir / ".locks" / "consistency-writer.lock.json"
        )
        self.writer_lock = AtomicFileLeaseLock(resolved_lock)
        self._highwater_path = resolved_lock.parent / "fencing-highwater.json"
        self._os = os

    @property
    def highwater_fencing_token(self) -> int:
        if not self._highwater_path.is_file():
            return 0
        try:
            raw = json.loads(self._highwater_path.read_text(encoding="utf-8"))
            return int(raw.get("fencing_token", 0))
        except (OSError, ValueError, json.JSONDecodeError):
            return 0

    def _enforce_fencing_token(self, fencing_token: int | None) -> None:
        if fencing_token is None:
            return
        import uuid

        from core.exceptions import ConcurrencyConflictError
        from services.writer_lock import _atomic_replace

        self._highwater_path.parent.mkdir(parents=True, exist_ok=True)
        with self.writer_lock._control_mutex():
            current = self.highwater_fencing_token
            if fencing_token < current:
                raise ConcurrencyConflictError(
                    f"Stale fencing token {fencing_token} < persisted high-water {current}; "
                    "refusing mutation."
                )
            if fencing_token > current:
                tmp = self._highwater_path.with_name(
                    f".hw.{self._os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
                )
                tmp.write_text(
                    json.dumps({"fencing_token": fencing_token}, sort_keys=True),
                    encoding="utf-8",
                )
                _atomic_replace(tmp, self._highwater_path)

    def _resolve(self, path: str) -> Any:
        norm = path.strip().strip("/").replace("\\", "/")
        if not norm or ".." in norm.split("/"):
            raise ValueError(f"Invalid transport path: {path!r}")
        target = (self.root_dir / norm).resolve()
        target.relative_to(self.root_dir)
        return target

    def read_json(self, path: str) -> dict[str, Any]:
        target = self._resolve(path)
        if not target.is_file():
            raise FileNotFoundError(f"Drive record not found: {path}")
        return json.loads(target.read_text(encoding="utf-8"))

    def write_json(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        fencing_token: int | None = None,
    ) -> None:
        import uuid

        from services.writer_lock import _atomic_replace

        self._enforce_fencing_token(fencing_token)
        target = self._resolve(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(f".{target.name}.{self._os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
        tmp.write_text(json.dumps(payload, sort_keys=True, indent=2), encoding="utf-8")
        _atomic_replace(tmp, target)

    def exists(self, path: str) -> bool:
        return self._resolve(path).is_file()

    def list_paths(self, prefix: str) -> list[str]:
        norm_prefix = prefix.strip().lstrip("/").replace("\\", "/")
        folder = norm_prefix.rpartition("/")[0]
        if any(part.startswith(".") for part in folder.split("/")):
            return []
        root = str(self.root_dir)
        results: list[str] = []
        for place, folders, names in self._os.walk(self._os.path.join(root, folder) if folder else root):
            folders[:] = [f for f in folders if not f.startswith(".")]
            base = place[len(root):].replace("\\", "/").strip("/")
            for name in names:
                rel = f"{base}/{name}" if base else name
                if name.endswith(".json") and not name.startswith(".") and rel.startswith(norm_prefix):
                    results.append(rel)
        return sorted(results)

    def delete(self, path: str, *, fencing_token: int | None = None) -> None:
        self._enforce_fencing_token(fencing_token)
        target = self._resolve(path)
        if target.is_file():
            target.unlink(missing_ok=True)


class GDriveCliTransport:
    """Read-only / governed wrapper around the gdrive CLI for production use."""

    def __init__(self, file_id_map: dict[str, str], timeout_seconds: int = 30) -> None:
        self.file_id_map = file_id_map
        self.timeout_seconds = timeout_seconds

    def read_json(self, path: str) -> dict[str, Any]:
        file_id = self.file_id_map.get(path)
        if not file_id:
            raise FileNotFoundError(f"No Drive file ID mapped for {path}")
        try:
            out = subprocess.check_output(
                ["gdrive", "readonly", "download", file_id, "--out", "-"],
                text=True,
                stderr=subprocess.PIPE,
                timeout=self.timeout_seconds,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            raise DriveUnavailableError(f"gdrive read failed for {path}: {exc}") from exc
        try:
            return json.loads(out)
        except json.JSONDecodeError as exc:
            raise DriveUnavailableError(f"Invalid JSON returned from gdrive for {path}: {exc}") from exc

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        raise PermissionDeniedError(
            "Direct unreviewed CLI writes disabled; use governed update_file flow with staging."
        )

    def exists(self, path: str) -> bool:
        return path in self.file_id_map

    def list_paths(self, prefix: str) -> list[str]:
        return sorted(p for p in self.file_id_map if p.startswith(prefix))


class GovernedGDriveWriter:
    """Production-safe governed write pathway layered over a read-only Drive transport.

    Separates:
    1. Read-only Drive transport (for reads, version checks, and post-write read-back).
    2. Governed write executor callback (no unrestricted direct CLI mutation).
    3. Approval verification (for owner-gated / protected updates).
    4. Schema validation & expected-version checking.
    5. Pre-update checkpointing & read-back verification.
    6. Structured audit-event capture (both successes and denials).
    """

    def __init__(
        self,
        read_transport: DriveTransport,
        *,
        write_executor: Any = None,
        authorizer: Any = None,
        validator: Any = None,
        approvals: Any = None,
        audit_logger: Any = None,
        writer_lock: Any = None,
        require_writer_lock: bool = False,
        lease_ttl_seconds: float = 30.0,
        checkpoint_prefix: str = "07 - Agent Working Memory/Checkpoints",
    ) -> None:
        self.read_transport = read_transport
        self._write_executor = write_executor
        # The production writer checks the lease itself, so hand it over instead of only a payload.
        owner = getattr(write_executor, "__self__", write_executor)
        self._fenced_writer = owner if isinstance(owner, SingleWriterDriveTransport) else None
        if writer_lock is None and self._fenced_writer is not None:
            writer_lock = self._fenced_writer.writer_lock
        self._lease_ttl_seconds = lease_ttl_seconds
        self._authorizer = authorizer
        self._validator = validator
        self._approvals = approvals
        self._audit = audit_logger
        self.writer_lock = (
            writer_lock if writer_lock is not None else getattr(read_transport, "writer_lock", None)
        )
        from services.writer_lock import tracked

        self.writer_lock = tracked(self.writer_lock)
        self._require_writer_lock = require_writer_lock or isinstance(
            owner, (SingleWriterDriveTransport, GDriveCliWriteExecutor)
        )
        self._checkpoint_prefix = checkpoint_prefix.strip().strip("/")

    def _execute(self, path: str, payload: dict[str, Any], session: Any) -> None:
        """Verify the lease as the last step, then write."""
        lease = session.verify_before_commit() if session is not None else None
        if self._fenced_writer is not None:
            self._fenced_writer.write_json(path, payload, lease=lease)
        else:
            self._write_executor(path, payload)

    def _audit_event(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        result: str,
        reason_code: str,
        source_reference: str = "",
        correlation_id: str = "",
        record_version: int | None = None,
    ) -> None:
        if self._audit is not None:
            self._audit.log_event(
                actor_id=actor_id,
                operation=operation,
                resource_type=resource_type,
                resource_id=resource_id,
                classification=classification,
                result=result,
                reason_code=reason_code,
                source_reference=source_reference,
                correlation_id=correlation_id,
                record_version=record_version,
            )

    def write_governed(
        self,
        *,
        path: str,
        schema_name: str,
        payload: dict[str, Any],
        actor: Any,
        expected_version: int | None = None,
        approval_record: dict[str, Any] | None = None,
        required_approval_scope: str | None = None,
        action: str = "write_drive_governed",
        correlation_id: str = "",
    ) -> dict[str, Any]:
        """Execute a fully governed, verified, and audited write."""
        rec_id = str(payload.get("id", "<missing>"))
        classification = str(payload.get("classification") or "internal")
        actor_id = getattr(actor, "agent_id", None) or "unauthenticated"

        if self._write_executor is None:
            self._audit_event(
                actor_id=str(actor_id),
                operation="governed_write",
                resource_type=schema_name,
                resource_id=rec_id,
                classification=classification,
                result="denied",
                reason_code="write_executor_unavailable",
                source_reference=path,
                correlation_id=correlation_id,
                record_version=payload.get("record_version"),
            )
            raise PermissionDeniedError(
                "Governed write executor not configured; read-only Drive transport cannot mutate."
            )

        # 1. Authenticate actor, authorize action, and verify data classification clearance.
        if self._authorizer is not None:
            try:
                principal = self._authorizer.authorize_write(
                    actor,
                    action=action,
                    resource=path,
                    classification=payload.get("classification"),
                )
                actor_id = principal.agent_id
            except Exception as exc:
                self._audit_event(
                    actor_id=str(actor_id),
                    operation="governed_write",
                    resource_type=schema_name,
                    resource_id=rec_id,
                    classification=classification,
                    result="denied",
                    reason_code="authorization_denied",
                    source_reference=path,
                    correlation_id=correlation_id,
                    record_version=payload.get("record_version"),
                )
                raise PermissionDeniedError(str(exc)) from exc

        # 2. Validate payload against Draft 2020-12 JSON Schema.
        if self._validator is not None:
            try:
                self._validator.validate_record(payload, schema_name)
            except Exception:
                self._audit_event(
                    actor_id=str(actor_id),
                    operation="governed_write",
                    resource_type=schema_name,
                    resource_id=rec_id,
                    classification=classification,
                    result="denied",
                    reason_code="schema_validation_failed",
                    source_reference=path,
                    correlation_id=correlation_id,
                    record_version=payload.get("record_version"),
                )
                raise

        # 0. Block direct writes to protected layers without explicit approval scope.
        norm_path = path.strip().strip("/")
        is_protected = any(
            norm_path == layer or norm_path.startswith(f"{layer}/")
            for layer in ("01 - Business Constitution", "99 - Archive")
        )
        if is_protected and required_approval_scope is None:
            self._audit_event(
                actor_id=str(actor_id),
                operation="governed_write",
                resource_type=schema_name,
                resource_id=rec_id,
                classification=classification,
                result="denied",
                reason_code="protected_layer_requires_approval",
                source_reference=path,
                correlation_id=correlation_id,
                record_version=payload.get("record_version"),
            )
            raise PermissionDeniedError(
                f"Direct write to protected layer path '{path}' requires an approved scope."
            )

        # 3. Verify required owner/governance approval BEFORE any Drive write or checkpoint creation.
        if required_approval_scope is not None:
            if self._approvals is None:
                raise PermissionDeniedError("ApprovalService required to verify approval scope")
            try:
                self._approvals.verify_approval(
                    approval_record,
                    required_scope=required_approval_scope,
                    target_record_id=rec_id,
                    target_version=payload.get("record_version", 1),
                )
            except Exception as exc:
                self._audit_event(
                    actor_id=str(actor_id),
                    operation="governed_write",
                    resource_type=schema_name,
                    resource_id=rec_id,
                    classification=classification,
                    result="denied",
                    reason_code="approval_verification_failed",
                    source_reference=path,
                    correlation_id=correlation_id,
                    record_version=payload.get("record_version"),
                )
                raise PermissionDeniedError(str(exc)) from exc

        # 4. Acquire atomic writer lock (mandatory when require_writer_lock=True).
        if self._require_writer_lock and self.writer_lock is None:
            from core.exceptions import ConcurrencyConflictError

            self._audit_event(
                actor_id=str(actor_id),
                operation="governed_write",
                resource_type=schema_name,
                resource_id=rec_id,
                classification=classification,
                result="denied",
                reason_code="writer_lock_required",
                source_reference=path,
                correlation_id=correlation_id,
                record_version=payload.get("record_version"),
            )
            raise ConcurrencyConflictError(
                "Governed write requires an atomic WriterLockBackend; read-only Drive transport lacks atomic CAS."
            )

        session: Any = None
        if self.writer_lock is not None:
            from services.writer_lock import ManagedLeaseSession

            session = ManagedLeaseSession(
                self.writer_lock,
                self.writer_lock.acquire(str(actor_id), ttl_seconds=self._lease_ttl_seconds),
                ttl_seconds=self._lease_ttl_seconds,
            )
        checkpoint_path: str | None = None
        try:
            # 5. Verify expected version for updates and capture checkpoint under lock.
            if expected_version is not None:
                if not self.read_transport.exists(path):
                    self._audit_event(
                        actor_id=str(actor_id),
                        operation="governed_write",
                        resource_type=schema_name,
                        resource_id=rec_id,
                        classification=classification,
                        result="error",
                        reason_code="target_not_found",
                        source_reference=path,
                        correlation_id=correlation_id,
                        record_version=expected_version,
                    )
                    raise FileNotFoundError(f"Target record not found for update: {path}")
                current = self.read_transport.read_json(path)
                if current.get("record_version") != expected_version:
                    self._audit_event(
                        actor_id=str(actor_id),
                        operation="governed_write",
                        resource_type=schema_name,
                        resource_id=rec_id,
                        classification=classification,
                        result="denied",
                        reason_code="version_conflict",
                        source_reference=path,
                        correlation_id=correlation_id,
                        record_version=current.get("record_version"),
                    )
                    from core.exceptions import ConcurrencyConflictError

                    raise ConcurrencyConflictError(
                        f"Version conflict on {path}: expected v{expected_version}, "
                        f"found v{current.get('record_version')}"
                    )
                if payload.get("record_version") != expected_version + 1:
                    self._audit_event(
                        actor_id=str(actor_id),
                        operation="governed_write",
                        resource_type=schema_name,
                        resource_id=rec_id,
                        classification=classification,
                        result="denied",
                        reason_code="invalid_version_increment",
                        source_reference=path,
                        correlation_id=correlation_id,
                        record_version=payload.get("record_version"),
                    )
                    raise ValueError(
                        f"Updated record must increment record_version to {expected_version + 1}"
                    )
                checkpoint_path = (
                    f"{self._checkpoint_prefix}/pre-update-{rec_id}-v{expected_version}.json"
                )
                self._execute(checkpoint_path, copy.deepcopy(current), session)

            # 6. Version re-check, lease ownership verification, write, and read-back verify.
            try:
                if expected_version is not None:
                    latest = self.read_transport.read_json(path)
                    if latest.get("record_version") != expected_version:
                        from core.exceptions import ConcurrencyConflictError

                        raise ConcurrencyConflictError(
                            f"Concurrent modification detected on {path}: expected v{expected_version}, "
                            f"found v{latest.get('record_version')}"
                        )
                self._execute(path, copy.deepcopy(payload), session)
                persisted = self.read_transport.read_json(path)
                if (
                    persisted.get("id") != rec_id
                    or persisted.get("record_version") != payload.get("record_version")
                    or persisted != payload
                ):
                    raise WriteVerificationError(
                        f"Post-write verification failed for {path}: persisted content differs"
                    )
            except Exception as exc:
                from core.exceptions import ConcurrencyConflictError

                if isinstance(exc, ConcurrencyConflictError):
                    reason = "version_conflict"
                    res_status = "denied"
                elif isinstance(exc, WriteVerificationError):
                    reason = "write_verification_failed"
                    res_status = "error"
                else:
                    reason = "write_execution_failed"
                    res_status = "error"
                self._audit_event(
                    actor_id=str(actor_id),
                    operation="governed_write",
                    resource_type=schema_name,
                    resource_id=rec_id,
                    classification=classification,
                    result=res_status,
                    reason_code=reason,
                    source_reference=path,
                    correlation_id=correlation_id,
                    record_version=payload.get("record_version"),
                )
                raise
        finally:
            if session is not None:
                session.release_safely()

        self._audit_event(
            actor_id=str(actor_id),
            operation="governed_write",
            resource_type=schema_name,
            resource_id=rec_id,
            classification=classification,
            result="allowed",
            reason_code="verified",
            source_reference=path,
            correlation_id=correlation_id,
            record_version=payload.get("record_version"),
        )
        return {
            "path": path,
            "record_id": rec_id,
            "record_version": payload.get("record_version"),
            "verified": True,
            "checkpoint_path": checkpoint_path,
        }


class GDriveCliWriteExecutor:
    """Governed CLI write executor invoked ONLY by the designated writer (never directly by agents).

    Uses subprocess argv lists (no shell interpolation), explicit timeouts, and temporary
    files cleaned up in `finally`. Updates existing mapped Drive file IDs in place or
    uploads new files into an explicitly configured parent folder ID.

    An executor writes only for the `SingleWriterDriveTransport` it is bound to (or for a caller
    holding the configured `authorized_writer_token`). Unbound or direct calls fail closed with
    `PermissionDeniedError`, because nothing would check the writer's lease.
    """

    def __init__(
        self,
        file_id_map: dict[str, str],
        *,
        folder_id_map: dict[str, str] | None = None,
        timeout_seconds: int = 30,
        runner: Any = None,
        authorized_writer_token: str | None = None,
    ) -> None:
        self.file_id_map = file_id_map
        self.folder_id_map = folder_id_map or {}
        self.timeout_seconds = timeout_seconds
        self._runner = runner or subprocess.run
        self._authorized_writer_token = authorized_writer_token

    def bind_writer_token(self, token: str) -> None:
        """Bind this executor to a single `SingleWriterDriveTransport` instance."""
        if self._authorized_writer_token is not None and self._authorized_writer_token != token:
            raise PermissionDeniedError(
                "GDriveCliWriteExecutor is already bound to another designated writer."
            )
        self._authorized_writer_token = token

    def __call__(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        _writer_token: str | None = None,
        _before_send: Any = None,
    ) -> None:
        import hmac
        import os
        import tempfile

        if (
            self._authorized_writer_token is None
            or not _writer_token
            or not hmac.compare_digest(_writer_token, self._authorized_writer_token)
        ):
            raise PermissionDeniedError(
                "Direct GDriveCliWriteExecutor bypass denied; writes must route through "
                "SingleWriterDriveTransport."
            )

        norm_path = path.strip().strip("/")
        if not norm_path or ".." in norm_path.split("/"):
            raise ValueError(f"Invalid Drive path for governed write: {path!r}")
        file_id = self.file_id_map.get(norm_path)
        filename = norm_path.rsplit("/", 1)[-1]
        parent_layer = norm_path.rsplit("/", 1)[0] if "/" in norm_path else ""
        parent_id = self.folder_id_map.get(parent_layer)

        if not file_id and not parent_id:
            raise DriveUnavailableError(
                f"No Drive file ID or parent folder ID configured for governed write: {norm_path}"
            )

        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", encoding="utf-8", delete=False
            ) as tmp:
                json.dump(payload, tmp, sort_keys=True, indent=2)
                tmp_path = tmp.name

            if file_id:
                cmd = ["gdrive", "mutate", "update", file_id, "--file", tmp_path]
            else:
                cmd = [
                    "gdrive",
                    "mutate",
                    "upload",
                    tmp_path,
                    "--name",
                    filename,
                    "--parent",
                    str(parent_id),
                ]
            if _before_send is not None:
                _before_send()
            proc = self._runner(
                cmd,
                check=False,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
            if proc.returncode != 0:
                stderr = (getattr(proc, "stderr", "") or "").strip()
                raise DriveUnavailableError(
                    f"gdrive governed write failed for {norm_path} (exit {proc.returncode}): {stderr}"
                )
            if not file_id:
                stdout = (getattr(proc, "stdout", "") or "").strip()
                if stdout:
                    try:
                        parsed = json.loads(stdout)
                        new_id = parsed.get("id") or parsed.get("file_id")
                        if new_id:
                            self.file_id_map[norm_path] = str(new_id)
                    except json.JSONDecodeError:
                        pass
        except subprocess.TimeoutExpired as exc:
            raise DriveUnavailableError(
                f"gdrive write invocation failed for {norm_path}: timed out after "
                f"{self.timeout_seconds}s, outcome unknown. Drive may still apply it; read back "
                "before retrying."
            ) from exc
        except (subprocess.SubprocessError, OSError) as exc:
            raise DriveUnavailableError(
                f"gdrive write invocation failed for {norm_path}: {exc}"
            ) from exc
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)


class SingleWriterDriveTransport(_FencingHighWater):
    """Enforces the single-writer production topology over Google Drive CLI.

    Architecture & boundaries:
    - Google Drive CLI does NOT provide native multi-host atomic compare-and-swap (CAS).
    - Production deployments MUST designate exactly one writer host (`role="writer"`)
      backed by a mandatory `WriterLockBackend` (`AtomicFileLeaseLock` on that host or
      an external distributed lock service implementing `WriterLockBackend`).
    - All independent agents use `role="reader"` (read-only access to `read_transport`);
      direct writes fail closed with `PermissionDeniedError`.
    - When `write_executor` supports capability binding (`bind_writer_token`), this
      transport binds a private random token so independent agents cannot bypass the
      designated writer by calling the executor directly.
    - When `writer_available` is `False`, mutations fail closed with `DriveUnavailableError`
      (no uncoordinated fallback write is ever attempted).

    Fencing: every write and delete must hold the lease that is current in the lock backend at
    that moment. The lease is extended over the whole CLI call first and checked again after it.
    Drive itself cannot reject a stale upload, so one already sent cannot be recalled; the
    runbook lists what remains possible.
    """

    WRITE_MARGIN_SECONDS = 5.0

    def __init__(
        self,
        read_transport: DriveTransport,
        *,
        role: str = "reader",
        write_executor: Any = None,
        writer_lock: Any = None,
        writer_available: bool = True,
    ) -> None:
        import secrets
        import threading

        from services.writer_lock import tracked

        if role not in {"writer", "reader"}:
            raise ValueError(f"Invalid SingleWriterDriveTransport role: {role!r}")

        self.read_transport = read_transport
        self.role = role
        self.writer_available = writer_available
        self._fence_mutex = threading.Lock()
        self._send_mutex = threading.RLock()
        """One remote change at a time, so threads sharing a lease cannot end each other's window."""
        self._highwater_fencing_token = 0
        self._writer_token: str | None = None
        self._write_executor = write_executor
        self.writer_lock = tracked(writer_lock)

        if self.role == "writer":
            from core.exceptions import ConcurrencyConflictError

            if self.writer_lock is None:
                raise ConcurrencyConflictError(
                    "SingleWriterDriveTransport(role='writer') requires an atomic WriterLockBackend."
                )
            if self._write_executor is None:
                raise ValueError(
                    "SingleWriterDriveTransport(role='writer') requires a write_executor."
                )
            token = secrets.token_hex(32)
            self._writer_token = token
            bind_fn = getattr(self._write_executor, "bind_writer_token", None)
            if callable(bind_fn):
                bind_fn(token)

    def read_json(self, path: str) -> dict[str, Any]:
        return self.read_transport.read_json(path)

    def exists(self, path: str) -> bool:
        return self.read_transport.exists(path)

    def list_paths(self, prefix: str) -> list[str]:
        return self.read_transport.list_paths(prefix)

    def write_json(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        fencing_token: int | None = None,
        lease: Any = None,
    ) -> None:
        if self.role != "writer":
            raise PermissionDeniedError(
                "Independent agent transport is read-only; route mutations through the "
                "designated single-writer service."
            )
        if not self.writer_available:
            raise DriveUnavailableError(
                "Designated production writer is unavailable; refusing uncoordinated fallback write."
            )

        with self._send_mutex:
            held = self._current_lease_for(path, fencing_token=fencing_token, lease=lease)
            self._send(path, payload, before=lambda: self._open_window(held))
            self._close_window(held, path)

    def append_new(self, path: str, payload: dict[str, Any]) -> None:
        """Add a file that does not exist yet, without a lease.

        For audit events only: each has its own random name, so no write can replace another's,
        and recording a denial or a read must not wait for, or block, the current writer.
        """
        if self.role != "writer":
            raise PermissionDeniedError("Independent agent transport is read-only; write denied.")
        if not self.writer_available:
            raise DriveUnavailableError("Designated production writer is unavailable.")
        # The whole path must match, so no other spelling reaches an existing file.
        if not re.fullmatch(r"10 - Governance/Audit Log/([0-9TZ]+-)?AUD-[0-9A-F]+\.json", path):
            raise PermissionDeniedError(f"'{path}' is not an audit event; take a lease to write it.")
        if self.exists(path):
            raise PermissionDeniedError(f"'{path}' already exists; appending cannot replace it.")
        self._send(path, payload)

    def _send(self, path: str, payload: dict[str, Any], before: Any = None) -> None:
        if isinstance(self._write_executor, GDriveCliWriteExecutor):
            # The executor calls back right before it starts `gdrive`, after preparing the file.
            self._write_executor(
                path, payload, _writer_token=self._writer_token, _before_send=before
            )
            return
        if before is not None:
            before()
        self._write_executor(path, payload)

    def _current_lease_for(self, path: str, *, fencing_token: int | None, lease: Any) -> Any:
        """Return the live lease this caller holds, or refuse."""
        from core.exceptions import ConcurrencyConflictError
        from services.writer_lock import held_leases

        own = held_leases(self.writer_lock) if lease is None else []
        if fencing_token is not None:
            own = [item for item in own if item.fencing_token == fencing_token]
        if own:
            # Compare lease IDs, not only tokens: a reset counter can issue the same token twice.
            lease = own[-1]
        if lease is None and fencing_token is None:
            raise ConcurrencyConflictError(
                "SingleWriterDriveTransport requires an active lease and fencing token held "
                f"by the caller; refusing to change {path}."
            )
        if lease is not None:
            current = self.writer_lock.verify_ownership(lease)
            if fencing_token is not None and fencing_token != current.fencing_token:
                raise ConcurrencyConflictError(
                    f"Fencing token {fencing_token} does not match the supplied lease "
                    f"(token={current.fencing_token}); refusing to change {path}."
                )
        else:
            current = self.writer_lock.current_lease()
            if current is None or current.fencing_token != fencing_token:
                raise ConcurrencyConflictError(
                    f"Stale fencing token {fencing_token}: the current lease has token "
                    f"{getattr(current, 'fencing_token', None)}; refusing to change {path}."
                )

        with self._fence_mutex:
            if current.fencing_token < self._highwater_fencing_token:
                raise ConcurrencyConflictError(
                    f"Stale fencing token {current.fencing_token} < high-water "
                    f"{self._highwater_fencing_token}; refusing to change {path}."
                )
            self._highwater_fencing_token = current.fencing_token
        return current

    def _open_window(self, lease: Any) -> None:
        """Hold the lease for the whole remote call. Fails if it was lost in the meantime."""
        from core.exceptions import ConcurrencyConflictError

        seconds = (
            float(getattr(self._write_executor, "timeout_seconds", 30)) + self.WRITE_MARGIN_SECONDS
        )
        try:
            self.writer_lock.open_write_window(lease, seconds=seconds)
        except PermissionDeniedError as exc:
            raise ConcurrencyConflictError(
                f"Lease {lease.lease_id} now belongs to another writer; nothing was sent. ({exc})"
            ) from exc
        except OSError as exc:
            raise DriveUnavailableError(
                f"Writer lock could not be updated; nothing was sent. ({exc})"
            ) from exc

    def _close_window(self, lease: Any, path: str) -> None:
        """Confirm the lease survived the remote call; never report a doubtful write as done."""
        from core.exceptions import ConcurrencyConflictError, DriveMemoryError

        try:
            self.writer_lock.close_write_window(lease)
        except (DriveMemoryError, OSError) as exc:
            raise ConcurrencyConflictError(
                f"Lease {lease.lease_id} was lost or could not be confirmed after changing {path}. "
                f"The change may have replaced newer data; read back before continuing. ({exc})"
            ) from exc

    def delete(self, path: str, *, fencing_token: int | None = None) -> None:
        if self.role != "writer":
            raise PermissionDeniedError(
                "Independent agent transport is read-only; delete denied."
            )
        if not self.writer_available:
            raise DriveUnavailableError(
                "Designated production writer is unavailable; refusing uncoordinated delete."
            )
        delete_fn = getattr(self.read_transport, "delete", None)
        if not callable(delete_fn):
            raise DriveUnavailableError(
                f"Writer backend cannot delete; remove manually: {path}"
            )
        with self._send_mutex:
            held = self._current_lease_for(path, fencing_token=fencing_token, lease=None)
            self._open_window(held)
            delete_fn(path, fencing_token=held.fencing_token)
            self._close_window(held, path)

