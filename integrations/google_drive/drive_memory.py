"""Governed Google Drive persistent memory interface for Phonics Planet OS.

Production uses the authorized `gdrive` CLI transport (`GDriveCliTransport`)
against `Phonics Planet OS/` configured via environment variables (never hardcoded IDs);
tests use an isolated in-memory transport so live business records are never modified.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import json
import os
import subprocess
import tempfile
import threading
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, ClassVar, Protocol

from core.canonical import canonical_content_hash, normalize_drive_path
from core.exceptions import (
    ConcurrencyConflictError,
    DriveConfigurationError,
    DriveMemoryError,
    DriveUnavailableError,
    DuplicateEvidenceError,
    GovernanceViolationError,
    PermissionDeniedError,
    WriteVerificationError,
)
from core.pipeline_profiles import INDEPENDENT_QA
from core.write_policy import (
    CHECKPOINTS,
    QA_REPORTS,
    WORKING_MEMORY,
    WritePolicy,
    cleared_for,
    within,
)
from integrations.google_drive.transport import Availability
from scripts.governance.enforcer import (
    ExecutionPrincipal,
    GovernanceEnforcer,
)
from scripts.validation.schema_validator import validate_lifecycle_transition, validate_record
from services.writer_lock import blocking_fd_lock, shared_writer_leases


class GovernedMemoryWriter:
    """Single governed memory writer serializing writes across threads, clients, and OS processes."""

    _process_guard = threading.Lock()
    _process_locks: ClassVar[dict[str, threading.RLock]] = {}
    _instances: ClassVar[dict[tuple[str, str], GovernedMemoryWriter]] = {}

    def __new__(cls, store_namespace: str = "default", lock_dir: Path | None = None):
        env_lock_dir = os.environ.get("PP_WRITER_LOCK_DIR")
        base_dir = lock_dir or (Path(env_lock_dir) if env_lock_dir else Path(tempfile.gettempdir()) / "pp_governed_writer_locks")
        key = (store_namespace, str(base_dir.resolve()))
        with cls._process_guard:
            if key not in cls._instances:
                inst = super().__new__(cls)
                inst._initialized = False
                cls._instances[key] = inst
            return cls._instances[key]

    def __init__(self, store_namespace: str = "default", lock_dir: Path | None = None):
        if getattr(self, "_initialized", False):
            return
        self.store_namespace = store_namespace
        env_lock_dir = os.environ.get("PP_WRITER_LOCK_DIR")
        base_dir = lock_dir or (Path(env_lock_dir) if env_lock_dir else Path(tempfile.gettempdir()) / "pp_governed_writer_locks")
        self.lock_dir = base_dir
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        self._initialized = True

    def _thread_lock_for(self, key: str) -> threading.RLock:
        with self._process_guard:
            if key not in self._process_locks:
                self._process_locks[key] = threading.RLock()
            return self._process_locks[key]

    @contextlib.contextmanager
    def lock(self, resource_path: str) -> Iterator[None]:
        """Acquire both in-process and cross-process advisory locks for a resource path."""
        norm = normalize_drive_path(resource_path)
        key = f"{self.store_namespace}:{norm}"
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]
        lock_file_path = self.lock_dir / f"{digest}.lock"
        tlock = self._thread_lock_for(key)
        with tlock:
            fh = lock_file_path.open("a+", encoding="utf-8")
            try:
                with blocking_fd_lock(fh.fileno()):
                    yield
            finally:
                fh.close()


class DriveTransport(Protocol):
    """Transport abstraction for Google Drive operations."""

    def read_json(self, path: str) -> dict[str, Any]: ...
    def write_json(self, path: str, payload: dict[str, Any]) -> None: ...
    def delete_file(self, path: str) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list_paths(self, prefix: str) -> list[str]: ...


class InMemoryTestDriveTransport(Availability):
    """Isolated synthetic Drive transport for unit and workflow testing."""

    def __init__(
        self,
        initial_files: dict[str, dict[str, Any]] | None = None,
        available: bool = True,
        store_namespace: str | None = None,
    ):
        self._files: dict[str, dict[str, Any]] = {
            normalize_drive_path(k): copy.deepcopy(v)
            for k, v in (initial_files or {}).items()
        }
        self.available = available
        self.fail_next_verify = False
        self.fail_audit_writes = False
        self.corrupt_path: str | None = None
        self.store_namespace = store_namespace or f"mem-{id(self)}"
        self._io_lock = threading.RLock()

    def read_json(self, path: str) -> dict[str, Any]:
        norm = normalize_drive_path(path)
        with self._io_lock:
            self._check_available()
            if norm not in self._files:
                raise FileNotFoundError(f"Drive record not found: {norm}")
            if self.fail_next_verify:
                self.fail_next_verify = False
                raise WriteVerificationError(f"Verification read failed for {norm}")
            return copy.deepcopy(self._files[norm])

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        norm = normalize_drive_path(path)
        with self._io_lock:
            self._check_available()
            if self.fail_audit_writes and norm.startswith("10 - Governance/Audit Log/"):
                raise DriveUnavailableError(f"Simulated audit log write failure for {norm}")
            data = copy.deepcopy(payload)
            if self.corrupt_path == norm:
                self.corrupt_path = None
                data["_corrupted_tamper"] = True
            self._files[norm] = data

    def delete_file(self, path: str) -> None:
        norm = normalize_drive_path(path)
        with self._io_lock:
            self._check_available()
            if norm not in self._files:
                raise FileNotFoundError(f"Drive record not found: {norm}")
            del self._files[norm]

    def exists(self, path: str) -> bool:
        norm = normalize_drive_path(path)
        with self._io_lock:
            self._check_available()
            return norm in self._files

    def list_paths(self, prefix: str) -> list[str]:
        norm_prefix = normalize_drive_path(prefix) if prefix.strip("/") else ""
        with self._io_lock:
            self._check_available()
            if not norm_prefix:
                return sorted(self._files)
            return sorted(
                p for p in self._files if p == norm_prefix or p.startswith(f"{norm_prefix}/")
            )


class GDriveCliTransport:
    """Production Google Drive transport backed by the authenticated `gdrive` CLI.

    Requires `PP_DRIVE_ROOT_FOLDER_ID` in environment or an explicit `root_folder_id` argument.
    """

    def __init__(
        self,
        root_folder_id: str | None = None,
        file_id_map: dict[str, str] | None = None,
        allow_writes: bool = False,
        auto_create_folders: bool = False,
    ):
        resolved_root = root_folder_id or os.environ.get("PP_DRIVE_ROOT_FOLDER_ID", "").strip()
        if not resolved_root:
            raise DriveConfigurationError(
                "Missing Google Drive root folder ID: set PP_DRIVE_ROOT_FOLDER_ID in environment "
                "or pass root_folder_id explicitly."
            )
        self.root_folder_id = resolved_root
        self.store_namespace = f"gdrive-{resolved_root}"
        self.file_id_map: dict[str, str] = {
            normalize_drive_path(k): v for k, v in (file_id_map or {}).items()
        }
        master_index_id = os.environ.get("PP_DRIVE_MASTER_INDEX_FILE_ID", "").strip()
        if master_index_id and "00 - Master Index and Context/Master-Memory-Index.json" not in self.file_id_map:
            self.file_id_map["00 - Master Index and Context/Master-Memory-Index.json"] = master_index_id
        self._folder_id_cache: dict[str, str] = {"": resolved_root}
        self.allow_writes = allow_writes
        self.auto_create_folders = auto_create_folders
        self._io_lock = threading.RLock()

    def _run_gdrive(self, args: list[str]) -> str:
        try:
            return subprocess.check_output(
                ["gdrive", *args],
                text=True,
                stderr=subprocess.PIPE,
            )
        except FileNotFoundError as exc:
            raise DriveUnavailableError("gdrive CLI binary not found on PATH") from exc
        except subprocess.CalledProcessError as exc:
            raise DriveUnavailableError(f"gdrive command failed ({args}): {exc.stderr.strip()}") from exc

    def _list_folder(self, folder_id: str) -> list[dict[str, Any]]:
        out = self._run_gdrive(["readonly", "ls", folder_id, "--json"])
        return json.loads(out) if out.strip() else []

    def _resolve_folder_id(self, folder_path: str, create_missing: bool = False) -> str:
        norm = normalize_drive_path(folder_path) if folder_path.strip("/") else ""
        if norm in self._folder_id_cache:
            return self._folder_id_cache[norm]
        parts = norm.split("/") if norm else []
        current_id = self.root_folder_id
        built = ""
        for part in parts:
            built = f"{built}/{part}" if built else part
            if built in self._folder_id_cache:
                current_id = self._folder_id_cache[built]
                continue
            entries = self._list_folder(current_id)
            match = next(
                (
                    e
                    for e in entries
                    if e.get("name") == part
                    and e.get("mimeType") == "application/vnd.google-apps.folder"
                ),
                None,
            )
            if not match:
                if create_missing and self.allow_writes and self.auto_create_folders:
                    out = self._run_gdrive(["mutate", "mkdir", part, "--parent", current_id, "--json"])
                    new_id = None
                    if out.strip():
                        try:
                            new_id = json.loads(out).get("id")
                        except json.JSONDecodeError:
                            new_id = None
                    if not new_id:
                        refreshed = self._list_folder(current_id)
                        created_match = next(
                            (
                                e
                                for e in refreshed
                                if e.get("name") == part
                                and e.get("mimeType") == "application/vnd.google-apps.folder"
                            ),
                            None,
                        )
                        new_id = created_match["id"] if created_match else None
                    if not new_id:
                        raise DriveUnavailableError(f"Failed to create Drive folder: {built}")
                    current_id = new_id
                    self._folder_id_cache[built] = current_id
                    continue
                raise FileNotFoundError(f"Drive folder not found: {built}")
            current_id = match["id"]
            self._folder_id_cache[built] = current_id
        return current_id

    def resolve_file_id(self, path: str) -> str:
        norm = normalize_drive_path(path)
        if norm in self.file_id_map:
            return self.file_id_map[norm]
        parts = norm.split("/")
        parent_path = "/".join(parts[:-1])
        filename = parts[-1]
        parent_id = self._resolve_folder_id(parent_path)
        entries = self._list_folder(parent_id)
        match = next(
            (
                e
                for e in entries
                if e.get("name") == filename
                and e.get("mimeType") != "application/vnd.google-apps.folder"
            ),
            None,
        )
        if not match:
            raise FileNotFoundError(f"Drive file not found: {norm}")
        self.file_id_map[norm] = match["id"]
        return match["id"]

    def verify_live_connectivity(self) -> dict[str, Any]:
        """Read-only health check verifying Drive auth, root folder, and Master Index."""
        status_out = self._run_gdrive(["auth", "status"]).strip()
        root_entries = self._list_folder(self.root_folder_id)
        master_index = self.read_json("00 - Master Index and Context/Master-Memory-Index.json")
        id_register = self.read_json("00 - Master Index and Context/Central-ID-Register.json")
        return {
            "auth_status": status_out,
            "root_folder_id": self.root_folder_id,
            "root_item_count": len(root_entries),
            "master_index_project": master_index.get("project"),
            "master_index_updated_at": master_index.get("updated_at"),
            "id_register_custodian": id_register.get("custodian"),
        }

    def read_json(self, path: str) -> dict[str, Any]:
        norm = normalize_drive_path(path)
        with self._io_lock:
            file_id = self.resolve_file_id(norm)
            out = self._run_gdrive(["readonly", "download", file_id, "--out", "-"])
            try:
                return json.loads(out)
            except json.JSONDecodeError as exc:
                raise DriveMemoryError(f"Invalid JSON in Drive file {norm}: {exc}") from exc

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        if not self.allow_writes:
            raise PermissionDeniedError(
                "GDriveCliTransport writes disabled (read-only mode); set allow_writes=True for authorized writes."
            )
        norm = normalize_drive_path(path)
        with self._io_lock:
            tmp_fd, tmp_path = tempfile.mkstemp(suffix=".json", prefix="pp_drive_")
            try:
                with os.fdopen(tmp_fd, "w", encoding="utf-8") as fh:
                    json.dump(payload, fh, indent=2, ensure_ascii=False)
                if self.exists(norm):
                    file_id = self.resolve_file_id(norm)
                    self._run_gdrive(["mutate", "update", file_id, tmp_path])
                else:
                    parts = norm.split("/")
                    parent_id = self._resolve_folder_id("/".join(parts[:-1]), create_missing=True)
                    target_name = parts[-1]
                    out = self._run_gdrive(["mutate", "upload", tmp_path, "--parent", parent_id, "--json"])
                    uploaded = json.loads(out) if out.strip() else {}
                    new_id = uploaded.get("id")
                    if new_id:
                        self._run_gdrive(["mutate", "rename", new_id, target_name])
                        self.file_id_map[norm] = new_id
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

    def delete_file(self, path: str) -> None:
        if not self.allow_writes:
            raise PermissionDeniedError("GDriveCliTransport writes disabled (read-only mode).")
        norm = normalize_drive_path(path)
        with self._io_lock:
            file_id = self.resolve_file_id(norm)
            self._run_gdrive(["mutate", "trash", file_id])
            self.file_id_map.pop(norm, None)

    def exists(self, path: str) -> bool:
        norm = normalize_drive_path(path)
        with self._io_lock:
            try:
                self.resolve_file_id(norm)
                return True
            except FileNotFoundError:
                return False

    def list_paths(self, prefix: str) -> list[str]:
        norm_prefix = normalize_drive_path(prefix)
        with self._io_lock:
            try:
                folder_id = self._resolve_folder_id(norm_prefix)
            except FileNotFoundError:
                return []
            entries = self._list_folder(folder_id)
            paths: list[str] = []
            for entry in entries:
                name = entry.get("name", "")
                if not name:
                    continue
                full = f"{norm_prefix}/{name}"
                if entry.get("mimeType") == "application/vnd.google-apps.folder":
                    paths.extend(self.list_paths(full))
                else:
                    self.file_id_map[full] = entry["id"]
                    paths.append(full)
            return sorted(paths)


@dataclass
class WriteResult:
    path: str
    record_id: str
    record_version: int
    content_hash: str
    verified: bool


class DriveMemoryClient:
    """Governed memory client enforcing trusted auth, ownership, single writer locks, hash verify, and QA gates."""

    def __init__(
        self,
        transport: DriveTransport,
        enforcer: GovernanceEnforcer | None = None,
        writer: GovernedMemoryWriter | None = None,
        writer_lock: Any = None,
    ):
        """``writer_lock`` must be the lock given to ``MemoryService`` for this store, if any."""
        self.transport = transport
        self.enforcer = enforcer or GovernanceEnforcer()
        self.enforcer.drive_client = self
        ns = getattr(transport, "store_namespace", f"store-{id(transport)}")
        self.writer = writer or GovernedMemoryWriter(store_namespace=ns)
        self.policy = WritePolicy(transport, self.enforcer.agent_tools)
        self.writer_lock = writer_lock

    @contextlib.contextmanager
    def _record_lock(self, norm_path: str, holder: str) -> Iterator[Any]:
        """Path lock, then the writer lease shared with ``MemoryService``.

        Yields a check that the lease is still held; call it just before writing.
        """
        locks = (self.writer_lock, getattr(self.transport, "writer_lock", None))
        with (
            self.writer.lock(norm_path),
            shared_writer_leases(locks, holder, wait_timeout_seconds=30.0) as verify_lease,
        ):
            yield verify_lease

    def _authorize(
        self,
        principal: ExecutionPrincipal,
        action: str,
        resource: str = "",
        **kwargs: Any,
    ) -> ExecutionPrincipal:
        try:
            return self.enforcer.authorize(principal, action, resource=resource, **kwargs)
        except GovernanceViolationError as exc:
            raise PermissionDeniedError(str(exc)) from exc

    def _enforce_layer_write_policy(
        self,
        principal: ExecutionPrincipal,
        norm_path: str,
        record: dict[str, Any] | None = None,
        existing_record: dict[str, Any] | None = None,
        schema_name: str | None = None,
    ) -> None:
        self.policy.check(
            principal.agent_id,
            norm_path,
            record=record,
            existing=existing_record,
            schema_name=schema_name,
            assigned_initiatives=principal.assigned_initiatives,
            assigned_tasks=principal.assigned_tasks,
        )
        if within(norm_path, WORKING_MEMORY) and not within(norm_path, CHECKPOINTS):
            self._authorize(principal, "write_own_working_memory", resource=norm_path)

    def _enforce_layer_read_policy(self, principal: ExecutionPrincipal, norm_path: str) -> ExecutionPrincipal:
        verified = self._authorize(principal, "read_drive", resource=norm_path)
        if within(norm_path, CHECKPOINTS):
            self._authorize(verified, "load_checkpoint", resource=norm_path)
        elif within(norm_path, WORKING_MEMORY):
            self._authorize(verified, "read_own_working_memory", resource=norm_path)
        return verified

    @staticmethod
    def _is_cleared(agent_id: str, record: dict[str, Any]) -> bool:
        return cleared_for(agent_id, record)

    def _cleared(self, agent_id: str, record: dict[str, Any]) -> dict[str, Any]:
        if not self._is_cleared(agent_id, record):
            raise PermissionDeniedError(f"'{agent_id}' is not cleared to read this record")
        return record

    def get_master_index(self, principal: ExecutionPrincipal) -> dict[str, Any]:
        path = normalize_drive_path("00 - Master Index and Context/Master-Memory-Index.json")
        self._enforce_layer_read_policy(principal, path)
        return self.transport.read_json(path)

    def get_record(self, layer: str, record_id: str, principal: ExecutionPrincipal) -> dict[str, Any]:
        norm_path = normalize_drive_path(f"{layer}/{record_id}.json")
        verified = self._enforce_layer_read_policy(principal, norm_path)
        return self._cleared(verified.agent_id, self.transport.read_json(norm_path))

    def read_path(self, path: str, principal: ExecutionPrincipal) -> dict[str, Any]:
        norm_path = normalize_drive_path(path)
        verified = self._enforce_layer_read_policy(principal, norm_path)
        return self._cleared(verified.agent_id, self.transport.read_json(norm_path))

    @staticmethod
    def _compute_freshness(next_review_date: str | None, today: date | None = None) -> str:
        if not next_review_date:
            return "unknown"
        ref = today or datetime.now(UTC).date()
        review_d = date.fromisoformat(next_review_date)
        delta = (review_d - ref).days
        if delta < 0:
            return "stale"
        if delta <= 7:
            return "review_due"
        return "fresh"

    def get_context(
        self,
        principal: ExecutionPrincipal,
        initiative_id: str | None = None,
        knowledge_ids: list[str] | None = None,
        today: date | None = None,
    ) -> dict[str, Any]:
        """Retrieve a scoped, governance-aware task context package (never full-Drive dumps)."""
        verified = self._authorize(
            principal,
            "read_drive",
            resource="00 - Master Index and Context/Master-Memory-Index.json",
        )
        agent_id = verified.agent_id
        named = self.enforcer.review_records(agent_id)

        def readable(folder: str) -> list[str]:
            return [
                p
                for p in self.transport.list_paths(folder)
                if p.endswith(".json") and self.enforcer.may_read(agent_id, p, named)
            ]

        master_index = self.transport.read_json("00 - Master Index and Context/Master-Memory-Index.json")

        stored = [self.transport.read_json(p) for p in readable("01 - Business Constitution")]
        constitution_docs = [doc for doc in stored if self._is_cleared(agent_id, doc)]

        applicable_decisions = []
        for p in readable("05 - Decisions and Approvals/Decision Ledger"):
            dec = self.transport.read_json(p)
            if self._is_cleared(agent_id, dec) and dec.get("status") == "approved" and (
                not initiative_id or initiative_id in dec.get("related_records", [])
            ):
                applicable_decisions.append(dec)

        initiative = None
        tasks: list[dict[str, Any]] = []
        if initiative_id:
            init_paths = [
                p
                for p in readable("03 - Active Initiatives")
                if p.endswith(f"/{initiative_id}.json")
            ]
            if init_paths:
                initiative = self.transport.read_json(init_paths[0])
                if not self._is_cleared(agent_id, initiative):
                    initiative = None
            for p in readable("03 - Active Initiatives"):
                if "/TASK-" in p:
                    task = self.transport.read_json(p)
                    if task.get("initiative_id") == initiative_id and self._is_cleared(agent_id, task):
                        tasks.append(task)

        knowledge_items: list[dict[str, Any]] = []
        for kid in knowledge_ids or []:
            matches = [
                p
                for p in readable("02 - Shared Business Knowledge")
                if p.endswith(f"/{kid}.json")
            ]
            for m in matches:
                rec = self.transport.read_json(m)
                if not self._is_cleared(agent_id, rec):
                    continue
                rec["_freshness_status"] = self._compute_freshness(rec.get("next_review_date"), today=today)
                knowledge_items.append(rec)

        tools_cfg = self.enforcer.agent_tools.get(agent_id, {})
        authority_restrictions = {
            "prohibited_without_owner_approval": self.enforcer.contract.get(
                "prohibited_without_owner_approval", []
            ),
            "prohibited_tools_or_actions": tools_cfg.get("prohibited_tools_or_actions", []),
            "drive_scope": tools_cfg.get("authorized_tools", {}).get("google_drive", {}).get("scope", []),
        }

        return {
            "master_index_version": master_index.get("schema_version"),
            "agent_id": agent_id,
            "session_id": verified.session_id,
            "constitution": constitution_docs,
            "constitution_missing": not stored,
            # Withheld is not missing: the agent must know that rules exist which it may not read.
            "constitution_withheld": len(stored) - len(constitution_docs),
            "applicable_decisions": applicable_decisions,
            "initiative": initiative,
            "tasks": tasks,
            "acceptance_criteria": (initiative or {}).get("acceptance_criteria", []),
            "authority_restrictions": authority_restrictions,
            "knowledge": knowledge_items,
        }

    def verify_write(self, path: str, expected_payload: dict[str, Any]) -> bool:
        """Verify persisted record ID, version, AND full canonical content hash."""
        norm_path = normalize_drive_path(path)
        persisted = self.transport.read_json(norm_path)
        expected_id = expected_payload.get("id")
        expected_version = expected_payload.get("record_version")
        expected_hash = canonical_content_hash(expected_payload)
        actual_hash = canonical_content_hash(persisted)
        if (
            persisted.get("id") != expected_id
            or persisted.get("record_version") != expected_version
            or actual_hash != expected_hash
        ):
            raise WriteVerificationError(
                f"Write verification mismatch for {norm_path}: "
                f"expected {expected_id} v{expected_version} ({expected_hash[:12]}), "
                f"found {persisted.get('id')} v{persisted.get('record_version')} ({actual_hash[:12]})"
            )
        return True

    def reconcile_write(
        self,
        principal: ExecutionPrincipal,
        path: str,
        expected_payload: dict[str, Any],
        pre_checkpoint_id: str,
        expected_current_version: int | None = None,
    ) -> str:
        """Governed recovery: requires authorized principal, layer policy, writer lock, and version/content checks (AUD-007)."""
        norm_path = normalize_drive_path(path)
        verified = self._authorize(principal, "reconcile_write", resource=norm_path)
        with self._record_lock(norm_path, verified.agent_id) as verify_lease:
            current = None
            if self.transport.exists(norm_path):
                current = self.transport.read_json(norm_path)
                if expected_current_version is None:
                    raise ConcurrencyConflictError(
                        f"Reconcile requires expected_current_version when {norm_path} exists (found v{current.get('record_version')})"
                    )
                if current.get("record_version") != expected_current_version:
                    raise ConcurrencyConflictError(
                        f"Reconcile version conflict on {norm_path}: expected current v{expected_current_version}, "
                        f"found v{current.get('record_version')}"
                    )
            try:
                self.verify_write(norm_path, expected_payload)
                return "verified_persisted"
            except (WriteVerificationError, FileNotFoundError):
                checkpoint = self.load_checkpoint(pre_checkpoint_id, principal=verified)
                if current is not None:
                    cur_ver = current.get("record_version")
                    ckpt_ver = checkpoint.get("record_version")
                    if isinstance(cur_ver, int) and isinstance(ckpt_ver, int) and cur_ver > ckpt_ver + 1:
                        raise ConcurrencyConflictError(
                            f"Refusing rollback on {norm_path}: current v{cur_ver} is newer than in-flight checkpoint v{ckpt_ver}"
                        )
                self._enforce_layer_write_policy(
                    verified,
                    norm_path,
                    record=checkpoint,
                    existing_record=current,
                )
                verify_lease()
                self.transport.write_json(norm_path, checkpoint)
                self.verify_write(norm_path, checkpoint)
                return "rolled_back_to_checkpoint"

    def verify_deliverable_qa(
        self, deliverable_path: str, review_type: str = "educational_qa"
    ) -> dict[str, Any]:
        return self.policy.verify_deliverable_qa(deliverable_path, review_type)

    def create_record(
        self,
        layer: str,
        schema_name: str,
        record: dict[str, Any],
        principal: ExecutionPrincipal,
    ) -> WriteResult:
        norm_path = normalize_drive_path(f"{layer}/{record['id']}.json")
        verified = self.enforcer.authenticate_agent(principal)
        agent_id = verified.agent_id

        if schema_name == "quality-review":
            if record.get("review_type") == "deliverable_qa":
                self._authorize(verified, "write_drive_governed", resource=norm_path)
            else:
                self._authorize(verified, "create_qa_report", resource=norm_path)
        elif schema_name == "evidence":
            own_report = within(norm_path, QA_REPORTS)  # the write policy admits only QA there
            self._authorize(
                verified,
                "create_qa_report" if own_report else "append_provisional_evidence",
                resource=norm_path,
            )
        elif schema_name == "change-proposal":
            self._authorize(verified, "propose_diff", resource=norm_path)
        elif agent_id in {"owner", "agent-chief-of-staff"}:
            self._authorize(verified, "write_drive_governed", resource=norm_path)
        elif within(norm_path, "03 - Active Initiatives"):
            self._authorize(verified, "update_assigned_initiative", resource=norm_path)
        elif within(norm_path, "02 - Shared Business Knowledge"):
            self._authorize(verified, "append_provisional_evidence", resource=norm_path)
        else:
            self._authorize(verified, "create_deliverable_draft", resource=norm_path)

        self._enforce_layer_write_policy(verified, norm_path, record=record, schema_name=schema_name)
        validate_record(record, schema_name)

        with self._record_lock(norm_path, agent_id) as verify_lease:
            if self.transport.exists(norm_path):
                raise ConcurrencyConflictError(f"Record already exists: {norm_path}")
            verify_lease()
            self.transport.write_json(norm_path, record)
            verified_ok = self.verify_write(norm_path, record)
            return WriteResult(
                path=norm_path,
                record_id=record["id"],
                record_version=record["record_version"],
                content_hash=canonical_content_hash(record),
                verified=verified_ok,
            )

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
        principal: ExecutionPrincipal,
    ) -> WriteResult:
        if "/" in record_id:
            raise PermissionDeniedError(f"Invalid record ID: {record_id!r}")
        norm_path = normalize_drive_path(f"{layer}/{record_id}.json")
        verified = self.enforcer.authenticate_agent(principal)
        agent_id = verified.agent_id

        if agent_id in {"owner", "agent-chief-of-staff"}:
            self._authorize(verified, "write_drive_governed", resource=norm_path)
        elif schema_name in {"initiative", "task"}:
            self._authorize(verified, "update_assigned_initiative", resource=norm_path)
        elif agent_id == INDEPENDENT_QA and within(norm_path, QA_REPORTS):
            self._authorize(verified, "create_qa_report", resource=norm_path)
        elif within(norm_path, "02 - Shared Business Knowledge"):
            self._authorize(verified, "append_provisional_evidence", resource=norm_path)
        else:
            self._authorize(verified, "create_deliverable_draft", resource=norm_path)

        with self._record_lock(norm_path, agent_id) as verify_lease:
            current = self.transport.read_json(norm_path)
            self._enforce_layer_write_policy(
                verified,
                norm_path,
                record=updated_record,
                existing_record=current,
                schema_name=schema_name,
            )

            if current.get("record_version") != expected_version:
                raise ConcurrencyConflictError(
                    f"Version conflict on {norm_path}: expected v{expected_version}, found v{current.get('record_version')}"
                )
            if updated_record.get("record_version") != expected_version + 1:
                raise ValueError(
                    f"Updated record must increment record_version to {expected_version + 1}"
                )

            validate_record(updated_record, schema_name)

            if schema_name in {"initiative", "task"}:
                # From the switch, open work may change its due date, holder or inputs and keep its status.
                stays = (
                    self.policy.profile.target
                    and current["status"] == updated_record["status"]
                    and current["status"] not in {"completed", "cancelled", "rejected"}
                )
                if not stays:
                    validate_lifecycle_transition(
                        current["status"], updated_record["status"], record_type=schema_name
                    )
            checkpoint_id = f"pre-update-{record_id}-v{expected_version}"
            verify_lease()
            self.transport.write_json(f"{CHECKPOINTS}/{checkpoint_id}.json", current)
            self.transport.write_json(norm_path, updated_record)
            try:
                verified_ok = self.verify_write(norm_path, updated_record)
            except (WriteVerificationError, DriveUnavailableError) as exc:
                self.transport.write_json(
                    f"07 - Agent Working Memory/Checkpoints/reconcile-{record_id}-v{expected_version}.json",
                    {
                        "path": norm_path,
                        "expected_version": updated_record["record_version"],
                        "expected_hash": canonical_content_hash(updated_record),
                        "pre_checkpoint_id": checkpoint_id,
                        "error": str(exc),
                    },
                )
                raise WriteVerificationError(str(exc)) from exc

            return WriteResult(
                path=norm_path,
                record_id=record_id,
                record_version=updated_record["record_version"],
                content_hash=canonical_content_hash(updated_record),
                verified=verified_ok,
            )

    def delete_record(
        self,
        layer: str,
        record_id: str,
        principal: ExecutionPrincipal,
        approval_id: str,
        now: datetime | None = None,
    ) -> None:
        """Permanent deletion is strictly Level 3 Owner-only with verified approval and full lifecycle."""
        if "/" in record_id:
            raise PermissionDeniedError(f"Invalid record ID: {record_id!r}")
        norm_path = normalize_drive_path(f"{layer}/{record_id}.json")
        verified = self.enforcer.authenticate_agent(principal, now=now)
        if verified.agent_id != "owner":
            raise PermissionDeniedError("Permanent deletion is restricted exclusively to 'owner'")
        self.policy.check_delete(norm_path)
        res = self.enforcer.reserve_execution(
            verified,
            action="permanent_delete",
            approval_id=approval_id,
            target_path=norm_path,
            resource=norm_path,
            now=now,
        )
        self.enforcer.begin_execution(verified, approval_id, res["reservation_id"], now=now)
        try:
            with self._record_lock(norm_path, verified.agent_id) as verify_lease:
                verify_lease()
                self.transport.delete_file(norm_path)
            self.enforcer.record_execution_outcome(
                verified, approval_id, res["reservation_id"], "succeeded", external_ref=norm_path, now=now
            )
        except Exception as exc:
            self.enforcer.record_execution_outcome(
                verified, approval_id, res["reservation_id"], "failed", error=str(exc), now=now
            )
            raise

    @staticmethod
    def _evidence_fingerprint(record: dict[str, Any]) -> str:
        norm = {
            "source_type": (record.get("source_type") or "").strip().lower(),
            "origin": (record.get("origin") or "").strip().lower(),
            "locator": (record.get("locator") or "").strip().lower(),
            "finding": " ".join((record.get("finding") or "").strip().lower().split()),
        }
        return hashlib.sha256(json.dumps(norm, sort_keys=True).encode("utf-8")).hexdigest()

    def append_evidence(
        self,
        evidence_record: dict[str, Any],
        principal: ExecutionPrincipal,
    ) -> WriteResult:
        validate_record(evidence_record, "evidence")
        new_fp = self._evidence_fingerprint(evidence_record)
        for existing_path in self.transport.list_paths("08 - Research and Evidence"):
            if not existing_path.endswith(".json"):
                continue
            existing = self.transport.read_json(existing_path)
            if self._evidence_fingerprint(existing) == new_fp:
                raise DuplicateEvidenceError(
                    f"Duplicate evidence content detected: matches existing {existing.get('id')} at {existing_path}"
                )
        return self.create_record(
            "08 - Research and Evidence/Raw Research",
            "evidence",
            evidence_record,
            principal=principal,
        )

    def submit_change_proposal(
        self,
        proposal_record: dict[str, Any],
        principal: ExecutionPrincipal,
    ) -> WriteResult:
        return self.create_record(
            "11 - Staging and Review",
            "change-proposal",
            proposal_record,
            principal=principal,
        )

    def get_pending_approvals(self, principal: ExecutionPrincipal) -> list[dict[str, Any]]:
        verified = self._authorize(
            principal, "read_drive", resource="05 - Decisions and Approvals/Owner Approval Queue"
        )
        paths = self.transport.list_paths("05 - Decisions and Approvals/Owner Approval Queue")
        pending = []
        for p in paths:
            if not p.endswith(".json"):
                continue
            rec = self.transport.read_json(p)
            if rec.get("status") == "pending" and self._is_cleared(verified.agent_id, rec):
                pending.append(rec)
        return pending

    def save_checkpoint(
        self,
        checkpoint_id: str,
        state: dict[str, Any],
        principal: ExecutionPrincipal,
    ) -> str:
        path = normalize_drive_path(f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
        verified = self._authorize(principal, "save_checkpoint", resource=path)
        if within(path, CHECKPOINTS) and path.rsplit("/", 1)[-1].startswith(("pre-update-", "reconcile-")):
            raise PermissionDeniedError(f"'{checkpoint_id}' is reserved for record updates.")
        with self._record_lock(path, verified.agent_id) as verify_lease:
            if self.policy.profile.target:  # from the switch a checkpoint belongs to who saved it
                if self.transport.exists(path) and not self.enforcer.may_read(verified.agent_id, path):
                    raise PermissionDeniedError(f"'{checkpoint_id}' belongs to another agent")
                state = {**state, "saved_by": verified.agent_id}
            verify_lease()
            self.transport.write_json(path, state)
        return path

    def load_checkpoint(
        self,
        checkpoint_id: str,
        principal: ExecutionPrincipal,
    ) -> dict[str, Any]:
        path = normalize_drive_path(f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
        verified = self._authorize(principal, "load_checkpoint", resource=path)
        if self.policy.profile.target and not self.enforcer.may_read(verified.agent_id, path):
            raise PermissionDeniedError(f"'{verified.agent_id}' may not read this checkpoint")
        return self._cleared(verified.agent_id, self.transport.read_json(path))
