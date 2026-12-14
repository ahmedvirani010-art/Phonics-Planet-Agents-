"""Governed Google Drive persistent memory interface for Phonics Planet OS.

Production uses the authorized `gdrive` CLI transport (`GDriveCliTransport`)
against `Phonics Planet OS/` configured via environment variables (never hardcoded IDs);
tests use an isolated in-memory transport so live business records are never modified.
"""

from __future__ import annotations

import contextlib
import copy
import fcntl
import hashlib
import json
import os
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Protocol

from scripts.governance.enforcer import (
    ExecutionPrincipal,
    GovernanceEnforcer,
    GovernanceViolationError,
    canonical_content_hash,
)
from scripts.validation.schema_validator import validate_lifecycle_transition, validate_record


class DriveMemoryError(Exception):
    """Base error for Google Drive memory operations."""


class DriveConfigurationError(DriveMemoryError):
    """Raised when required Google Drive environment configuration is missing."""


class DriveUnavailableError(DriveMemoryError):
    """Raised when Google Drive cannot be reached."""


class PermissionDeniedError(DriveMemoryError):
    """Raised when an operation violates Drive layer, ownership, or governance permissions."""


class ConcurrencyConflictError(DriveMemoryError):
    """Raised when record_version does not match expected_version."""


class DuplicateEvidenceError(DriveMemoryError):
    """Raised when semantically duplicate evidence is submitted under a new ID."""


class WriteVerificationError(DriveMemoryError):
    """Raised when post-write content or version verification fails."""


def normalize_drive_path(path: str) -> str:
    """Normalize a Drive-relative path and reject traversal or malformed segments."""
    if not path or not isinstance(path, str):
        raise PermissionDeniedError("Drive path must be a non-empty string")
    if "\\" in path or "\x00" in path:
        raise PermissionDeniedError(f"Invalid characters in Drive path: {path}")
    parts = [p for p in path.strip("/").split("/") if p != ""]
    if not parts or any(p in {".", ".."} for p in parts):
        raise PermissionDeniedError(f"Path traversal or empty segment rejected: {path}")
    return "/".join(parts)


class GovernedMemoryWriter:
    """Single governed memory writer serializing writes across threads, clients, and OS processes."""

    _process_guard = threading.Lock()
    _process_locks: dict[str, threading.RLock] = {}

    def __init__(self, store_namespace: str = "default", lock_dir: Path | None = None):
        self.store_namespace = store_namespace
        env_lock_dir = os.environ.get("PP_WRITER_LOCK_DIR")
        base_dir = lock_dir or (Path(env_lock_dir) if env_lock_dir else Path(tempfile.gettempdir()) / "pp_governed_writer_locks")
        self.lock_dir = base_dir
        self.lock_dir.mkdir(parents=True, exist_ok=True)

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
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
                yield
            finally:
                try:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
                finally:
                    fh.close()


class DriveTransport(Protocol):
    """Transport abstraction for Google Drive operations."""

    def read_json(self, path: str) -> dict[str, Any]: ...
    def write_json(self, path: str, payload: dict[str, Any]) -> None: ...
    def delete_file(self, path: str) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list_paths(self, prefix: str) -> list[str]: ...


class InMemoryTestDriveTransport:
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

    def _check_available(self) -> None:
        if not self.available:
            raise DriveUnavailableError("Google Drive transport unavailable")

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

    SPECIALIST_PROTECTED_PREFIXES = (
        "00 - Master Index and Context",
        "01 - Business Constitution",
        "05 - Decisions and Approvals/Decision Ledger",
        "05 - Decisions and Approvals/Owner Approval Queue",
        "05 - Decisions and Approvals/Execution Ledger",
        "10 - Governance",
        "99 - Archive",
    )

    def __init__(
        self,
        transport: DriveTransport,
        enforcer: GovernanceEnforcer | None = None,
        writer: GovernedMemoryWriter | None = None,
    ):
        self.transport = transport
        self.enforcer = enforcer or GovernanceEnforcer()
        self.enforcer.drive_client = self
        ns = getattr(transport, "store_namespace", f"store-{id(transport)}")
        self.writer = writer or GovernedMemoryWriter(store_namespace=ns)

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

    @staticmethod
    def _matches_prefix(norm_path: str, prefix: str) -> bool:
        return norm_path == prefix or norm_path.startswith(f"{prefix}/")

    def _specialist_allowed_scopes(self, agent_id: str) -> list[str]:
        tools_cfg = self.enforcer.agent_tools.get(agent_id, {})
        raw_scope = tools_cfg.get("authorized_tools", {}).get("google_drive", {}).get("scope", [])
        if isinstance(raw_scope, str):
            raw_scope = [raw_scope]
        return [normalize_drive_path(s) for s in raw_scope if s and s.strip("/")]

    def _has_assigned_task_for_initiative(self, agent_id: str, initiative_id: str) -> bool:
        for p in self.transport.list_paths("03 - Active Initiatives"):
            if "/TASK-" in p and p.endswith(".json"):
                task = self.transport.read_json(p)
                if task.get("initiative_id") == initiative_id and task.get("assigned_to") == agent_id:
                    return True
        return False

    def _enforce_layer_write_policy(
        self,
        principal: ExecutionPrincipal,
        norm_path: str,
        record: dict[str, Any] | None = None,
        existing_record: dict[str, Any] | None = None,
        schema_name: str | None = None,
    ) -> None:
        agent_id = principal.agent_id

        # 1. Protected Constitution & Archive
        if agent_id != "owner":
            if self._matches_prefix(norm_path, "01 - Business Constitution"):
                raise PermissionDeniedError(
                    "Direct write prohibited in protected layer '01 - Business Constitution'; submit CHG-* via 11 - Staging and Review."
                )
            if self._matches_prefix(norm_path, "99 - Archive") and agent_id != "agent-chief-of-staff":
                raise PermissionDeniedError("Only owner or Chief of Staff can write to 99 - Archive")

        # 1b. Protect Audit Log from overwrites (append-only)
        if self._matches_prefix(norm_path, "10 - Governance/Audit Log") and existing_record is not None:
            raise PermissionDeniedError("Audit log records are append-only and cannot be overwritten")

        # 2. Protect Execution Ledger from direct non-enforcer writes
        if self._matches_prefix(norm_path, "05 - Decisions and Approvals/Execution Ledger") and agent_id != "owner":
            raise PermissionDeniedError("Direct writes to Execution Ledger are prohibited; use GovernanceEnforcer lifecycle APIs")

        # 3. Protect Owner Approval Queue from agent self-approval or forgery
        if self._matches_prefix(norm_path, "05 - Decisions and Approvals/Owner Approval Queue"):
            if agent_id != "owner":
                if record is None or record.get("status") != "pending" or record.get("approved_by") == "owner":
                    raise PermissionDeniedError(
                        "Only 'owner' may create or update approved APR-* records; agents may only queue 'pending' requests."
                    )

        # 4. Protect Decision Ledger reserved decisions
        if self._matches_prefix(norm_path, "05 - Decisions and Approvals/Decision Ledger"):
            if agent_id == "agent-chief-of-staff" and record is not None:
                if record.get("approving_authority") == "owner" and record.get("status") == "approved":
                    raise PermissionDeniedError(
                        "Chief of Staff cannot mark owner-reserved decisions as approved"
                    )

        # 5. Validated & Authoritative Knowledge protection across ALL non-owner roles
        if self._matches_prefix(norm_path, "02 - Shared Business Knowledge"):
            new_val = (record or {}).get("validation_status")
            old_val = (existing_record or {}).get("validation_status")
            new_status = (record or {}).get("status")
            if agent_id != "owner":
                if new_val == "authoritative" or old_val == "authoritative":
                    raise PermissionDeniedError(
                        f"Only 'owner' may create, promote, modify, or archive authoritative knowledge at '{norm_path}'"
                    )
            if agent_id not in {"owner", "agent-chief-of-staff"}:
                if new_val in {"validated", "authoritative"}:
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' cannot create or promote validated/authoritative knowledge at '{norm_path}'"
                    )
                if old_val in {"validated", "authoritative"}:
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' cannot modify, archive, or overwrite validated/authoritative knowledge at '{norm_path}'"
                    )
                if existing_record is not None and new_status in {"archived", "superseded"}:
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' cannot archive or supersede knowledge at '{norm_path}'"
                    )

        # 6. Specialist-specific protected prefixes, TOOLS.yaml Drive scope, and resource ownership
        if agent_id not in {"owner", "agent-chief-of-staff"}:
            for prefix in self.SPECIALIST_PROTECTED_PREFIXES:
                if self._matches_prefix(norm_path, prefix):
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' is prohibited from writing to protected path '{norm_path}'"
                    )

            # QA skill may only write to Quality Assurance deliverables
            if agent_id == "skill-educational-quality-assurance":
                if not self._matches_prefix(norm_path, "09 - Business Deliverables/Quality Assurance"):
                    raise PermissionDeniedError(
                        f"QA skill may only write under '09 - Business Deliverables/Quality Assurance', not '{norm_path}'"
                    )
            else:
                # Enforce TOOLS.yaml authorized Drive scopes (plus 11 - Staging and Review for change proposals & checkpoints)
                allowed_scopes = self._specialist_allowed_scopes(agent_id)
                staging_ok = schema_name == "change-proposal" and self._matches_prefix(norm_path, "11 - Staging and Review")
                checkpoint_ok = self._matches_prefix(norm_path, "07 - Agent Working Memory/Checkpoints")
                if not staging_ok and not checkpoint_ok:
                    if not any(self._matches_prefix(norm_path, sc) for sc in allowed_scopes):
                        raise PermissionDeniedError(
                            f"Specialist '{agent_id}' is not authorized by TOOLS.yaml scope to write to '{norm_path}'"
                        )

                # Enforce ownership & assigned-task restrictions on 03 - Active Initiatives
                if self._matches_prefix(norm_path, "03 - Active Initiatives"):
                    if schema_name == "task" or (existing_record and str(existing_record.get("id", "")).startswith("TASK-")):
                        if existing_record is None:
                            raise PermissionDeniedError(
                                f"Specialist '{agent_id}' cannot create new TASK-* records; task delegation belongs to Chief of Staff"
                            )
                        if existing_record.get("assigned_to") != agent_id:
                            raise PermissionDeniedError(
                                f"Resource ownership violation: '{agent_id}' cannot modify {existing_record.get('id')} "
                                f"assigned to '{existing_record.get('assigned_to')}'"
                            )
                        if record is not None and record.get("assigned_to") != agent_id:
                            raise PermissionDeniedError(
                                f"Specialist '{agent_id}' cannot reassign task ownership"
                            )
                        if principal.assigned_tasks and existing_record.get("id") not in principal.assigned_tasks:
                            raise PermissionDeniedError(
                                f"Session scope violation: {existing_record.get('id')} is not in principal.assigned_tasks"
                            )
                    elif schema_name == "initiative" or (existing_record and str(existing_record.get("id", "")).startswith("INIT-")):
                        if existing_record is None:
                            raise PermissionDeniedError(
                                f"Specialist '{agent_id}' cannot create new INIT-* records"
                            )
                        init_id = existing_record.get("id", "")
                        assigned_agents = set(existing_record.get("assigned_agents") or [])
                        has_assignment = (
                            init_id in principal.assigned_initiatives
                            or agent_id in assigned_agents
                            or self._has_assigned_task_for_initiative(agent_id, init_id)
                        )
                        if not has_assignment:
                            raise PermissionDeniedError(
                                f"Assigned-initiative violation: '{agent_id}' is not assigned to initiative '{init_id}'"
                            )
                    elif schema_name == "agent-handoff" and record is not None:
                        if record.get("from_agent") != agent_id:
                            raise PermissionDeniedError(
                                f"Specialist '{agent_id}' cannot forge a handoff from '{record.get('from_agent')}'"
                            )

                # Enforce deliverable ownership on updates under 09 - Business Deliverables
                if self._matches_prefix(norm_path, "09 - Business Deliverables") and existing_record is not None:
                    owner_id = existing_record.get("created_by") or existing_record.get("owner")
                    if owner_id != agent_id:
                        raise PermissionDeniedError(
                            f"Deliverable ownership violation: '{agent_id}' cannot overwrite deliverable owned by '{owner_id}'"
                        )

        # 7. Working memory isolation
        if self._matches_prefix(norm_path, "07 - Agent Working Memory") and not self._matches_prefix(
            norm_path, "07 - Agent Working Memory/Checkpoints"
        ):
            self._authorize(principal, "write_own_working_memory", resource=norm_path)

    def _enforce_layer_read_policy(self, principal: ExecutionPrincipal, norm_path: str) -> ExecutionPrincipal:
        verified = self._authorize(principal, "read_drive", resource=norm_path)
        if self._matches_prefix(norm_path, "07 - Agent Working Memory") and not self._matches_prefix(
            norm_path, "07 - Agent Working Memory/Checkpoints"
        ):
            self._authorize(verified, "read_own_working_memory", resource=norm_path)
        return verified

    def get_master_index(self, principal: ExecutionPrincipal) -> dict[str, Any]:
        path = normalize_drive_path("00 - Master Index and Context/Master-Memory-Index.json")
        self._enforce_layer_read_policy(principal, path)
        return self.transport.read_json(path)

    def get_record(self, layer: str, record_id: str, principal: ExecutionPrincipal) -> dict[str, Any]:
        norm_path = normalize_drive_path(f"{layer}/{record_id}.json")
        self._enforce_layer_read_policy(principal, norm_path)
        return self.transport.read_json(norm_path)

    def read_path(self, path: str, principal: ExecutionPrincipal) -> dict[str, Any]:
        norm_path = normalize_drive_path(path)
        self._enforce_layer_read_policy(principal, norm_path)
        return self.transport.read_json(norm_path)

    @staticmethod
    def _compute_freshness(next_review_date: str | None, today: date | None = None) -> str:
        if not next_review_date:
            return "unknown"
        ref = today or datetime.now(timezone.utc).date()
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
        master_index = self.transport.read_json("00 - Master Index and Context/Master-Memory-Index.json")

        constitution_paths = self.transport.list_paths("01 - Business Constitution")
        constitution_docs = [self.transport.read_json(p) for p in constitution_paths if p.endswith(".json")]

        dec_paths = self.transport.list_paths("05 - Decisions and Approvals/Decision Ledger")
        applicable_decisions = []
        for p in dec_paths:
            if not p.endswith(".json"):
                continue
            dec = self.transport.read_json(p)
            if dec.get("status") == "approved" and (
                not initiative_id or initiative_id in dec.get("related_records", [])
            ):
                applicable_decisions.append(dec)

        initiative = None
        tasks: list[dict[str, Any]] = []
        if initiative_id:
            init_paths = [
                p
                for p in self.transport.list_paths("03 - Active Initiatives")
                if p.endswith(f"/{initiative_id}.json")
            ]
            if init_paths:
                initiative = self.transport.read_json(init_paths[0])
            for p in self.transport.list_paths("03 - Active Initiatives"):
                if "/TASK-" in p and p.endswith(".json"):
                    task = self.transport.read_json(p)
                    if task.get("initiative_id") == initiative_id:
                        tasks.append(task)

        knowledge_items: list[dict[str, Any]] = []
        for kid in knowledge_ids or []:
            matches = [
                p
                for p in self.transport.list_paths("02 - Shared Business Knowledge")
                if p.endswith(f"/{kid}.json")
            ]
            for m in matches:
                rec = self.transport.read_json(m)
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
            "constitution_missing": len(constitution_docs) == 0,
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
        expected_current_hash: str | None = None,
    ) -> str:
        """Governed recovery: requires authorized principal, layer policy, writer lock, and version/content checks."""
        norm_path = normalize_drive_path(path)
        verified = self._authorize(principal, "reconcile_write", resource=norm_path)
        with self.writer.lock(norm_path):
            current = None
            if self.transport.exists(norm_path):
                current = self.transport.read_json(norm_path)
                if expected_current_version is None and expected_current_hash is None:
                    raise ConcurrencyConflictError(
                        f"Reconcile requires expected_current_version or expected_current_hash when {norm_path} exists"
                    )
                if expected_current_version is not None and current.get("record_version") != expected_current_version:
                    raise ConcurrencyConflictError(
                        f"Reconcile version conflict on {norm_path}: expected current v{expected_current_version}, "
                        f"found v{current.get('record_version')}"
                    )
                if expected_current_hash is not None and canonical_content_hash(current) != expected_current_hash:
                    raise ConcurrencyConflictError(
                        f"Reconcile content hash mismatch on {norm_path}: persisted content changed"
                    )
            try:
                self.verify_write(norm_path, expected_payload)
                return "verified_persisted"
            except (WriteVerificationError, FileNotFoundError):
                checkpoint = self.load_checkpoint(pre_checkpoint_id, principal=verified)
                if current is not None:
                    cur_ver = current.get("record_version")
                    exp_ver = expected_payload.get("record_version")
                    ckpt_ver = checkpoint.get("record_version")
                    if isinstance(cur_ver, int) and isinstance(exp_ver, int) and cur_ver > exp_ver:
                        raise ConcurrencyConflictError(
                            f"Refusing to restore older checkpoint v{ckpt_ver} over newer valid record v{cur_ver} on {norm_path}"
                        )
                self._enforce_layer_write_policy(
                    verified,
                    norm_path,
                    record=checkpoint,
                    existing_record=current,
                )
                self.transport.write_json(norm_path, checkpoint)
                self.verify_write(norm_path, checkpoint)
                return "rolled_back_to_checkpoint"

    def verify_deliverable_qa(
        self,
        deliverable_path: str,
        review_type: str = "educational_qa",
    ) -> dict[str, Any]:
        """Independently verify a persisted QA-* pass record against the exact persisted deliverable ID, version, and hash."""
        norm_path = normalize_drive_path(deliverable_path)
        deliv = self.transport.read_json(norm_path)
        deliv_id = deliv.get("id")
        deliv_version = deliv.get("record_version")
        deliv_hash = canonical_content_hash(deliv)

        qa_paths = self.transport.list_paths("09 - Business Deliverables/Quality Assurance")
        qa_records = [self.transport.read_json(p) for p in qa_paths if p.endswith(".json")]
        matching = [
            q
            for q in qa_records
            if q.get("review_type") == review_type and q.get("target_record_id") == deliv_id
        ]
        if not matching:
            raise PermissionDeniedError(
                f"Educational QA gate failed: no '{review_type}' QA-* record targeting deliverable {deliv_id}"
            )

        latest = sorted(matching, key=lambda r: (r.get("updated_at", ""), r.get("id", "")))[-1]
        if latest.get("reviewer") != "skill-educational-quality-assurance":
            raise PermissionDeniedError(
                f"Educational QA {latest.get('id')} must be authored by 'skill-educational-quality-assurance'"
            )
        if deliv.get("created_by") == latest.get("reviewer"):
            raise PermissionDeniedError("Educational QA self-approval prohibited")
        if latest.get("verdict") != "pass":
            raise PermissionDeniedError(
                f"Educational QA gate blocked for {deliv_id}: latest {latest.get('id')} verdict is '{latest.get('verdict')}'"
            )
        if latest.get("blocking_issues"):
            raise PermissionDeniedError(
                f"Educational QA gate rejected {latest.get('id')}: verdict='pass' has unresolved blocking_issues"
            )
        if latest.get("target_record_version") != deliv_version:
            raise PermissionDeniedError(
                f"Stale Educational QA {latest.get('id')}: reviewed {deliv_id} v{latest.get('target_record_version')}, "
                f"persisted deliverable is v{deliv_version}"
            )
        if latest.get("target_content_hash") != deliv_hash:
            raise PermissionDeniedError(
                f"Stale Educational QA {latest.get('id')}: persisted deliverable {deliv_id} content hash changed since QA"
            )
        return latest

    def _find_initiative_deliverables(self, folder: str, initiative_id: str) -> list[tuple[str, dict[str, Any]]]:
        matches: list[tuple[str, dict[str, Any]]] = []
        for path in self.transport.list_paths(folder):
            if not path.endswith(".json"):
                continue
            doc = self.transport.read_json(path)
            if doc.get("initiative_id") == initiative_id or initiative_id in (doc.get("related_records") or []):
                matches.append((path, doc))
        return matches

    NON_EDUCATIONAL_INITIATIVE_TYPES = {
        "operational",
        "infrastructure",
        "seo_audit",
        "brand_authority_ops",
        "governance",
    }

    def _enforce_educational_qa_gate(self, initiative_id: str, updated_initiative: dict[str, Any]) -> None:
        """Block initiative completion if educational deliverables or GTM claims lack an exact, blocking-free QA pass."""
        initiative_type = str(updated_initiative.get("initiative_type") or "product_development")
        requires_educational_qa = updated_initiative.get("requires_educational_qa")
        prod_deliverables = self._find_initiative_deliverables(
            "09 - Business Deliverables/Product Specifications", initiative_id
        )
        is_educational_initiative = (
            bool(prod_deliverables)
            or requires_educational_qa is True
            or initiative_type not in self.NON_EDUCATIONAL_INITIATIVE_TYPES
        )
        if is_educational_initiative:
            if not prod_deliverables:
                raise PermissionDeniedError(
                    f"Educational QA gate blocked completion of {initiative_id}: no product specification deliverable found to verify."
                )
            for dp, _ in prod_deliverables:
                self.verify_deliverable_qa(dp, review_type="educational_qa")

        for gtm_folder in (
            "09 - Business Deliverables/Listing Recommendations",
            "09 - Business Deliverables/Marketing Content",
        ):
            for gp, gtm_doc in self._find_initiative_deliverables(gtm_folder, initiative_id):
                claims = gtm_doc.get("introduced_educational_claims") or []
                if claims:
                    self.verify_deliverable_qa(gp, review_type="gtm_claim_qa")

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
            if record.get("review_type") == "deliverable_qa" and agent_id in {"owner", "agent-chief-of-staff"}:
                self._authorize(verified, "write_drive_governed", resource=norm_path)
            else:
                self._authorize(verified, "create_qa_report", resource=norm_path)
        elif schema_name == "evidence":
            self._authorize(verified, "append_provisional_evidence", resource=norm_path)
        elif schema_name == "change-proposal":
            self._authorize(verified, "propose_diff", resource=norm_path)
        elif agent_id in {"owner", "agent-chief-of-staff"}:
            self._authorize(verified, "write_drive_governed", resource=norm_path)
        elif self._matches_prefix(norm_path, "03 - Active Initiatives"):
            self._authorize(verified, "update_assigned_initiative", resource=norm_path)
        elif self._matches_prefix(norm_path, "02 - Shared Business Knowledge"):
            self._authorize(verified, "append_provisional_evidence", resource=norm_path)
        else:
            self._authorize(verified, "create_deliverable_draft", resource=norm_path)

        self._enforce_layer_write_policy(verified, norm_path, record=record, schema_name=schema_name)
        validate_record(record, schema_name)

        with self.writer.lock(norm_path):
            if self.transport.exists(norm_path):
                raise ConcurrencyConflictError(f"Record already exists: {norm_path}")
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
        norm_path = normalize_drive_path(f"{layer}/{record_id}.json")
        verified = self.enforcer.authenticate_agent(principal)
        agent_id = verified.agent_id

        if agent_id in {"owner", "agent-chief-of-staff"}:
            self._authorize(verified, "write_drive_governed", resource=norm_path)
        elif schema_name in {"initiative", "task"}:
            self._authorize(verified, "update_assigned_initiative", resource=norm_path)
        elif self._matches_prefix(norm_path, "02 - Shared Business Knowledge"):
            self._authorize(verified, "append_provisional_evidence", resource=norm_path)
        else:
            self._authorize(verified, "create_deliverable_draft", resource=norm_path)

        with self.writer.lock(norm_path):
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
                validate_lifecycle_transition(
                    current["status"], updated_record["status"], record_type=schema_name
                )
            if schema_name == "initiative" and updated_record["status"] == "completed":
                self._enforce_educational_qa_gate(record_id, updated_record)

            checkpoint_id = f"pre-update-{record_id}-v{expected_version}"
            self.save_checkpoint(checkpoint_id, current, principal=verified)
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
        norm_path = normalize_drive_path(f"{layer}/{record_id}.json")
        verified = self.enforcer.authenticate_agent(principal, now=now)
        if verified.agent_id != "owner":
            raise PermissionDeniedError("Permanent deletion is restricted exclusively to 'owner'")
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
            with self.writer.lock(norm_path):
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
        self._authorize(principal, "read_drive", resource="05 - Decisions and Approvals/Owner Approval Queue")
        paths = self.transport.list_paths("05 - Decisions and Approvals/Owner Approval Queue")
        pending = []
        for p in paths:
            if not p.endswith(".json"):
                continue
            rec = self.transport.read_json(p)
            if rec.get("status") == "pending":
                pending.append(rec)
        return pending

    def save_checkpoint(
        self,
        checkpoint_id: str,
        state: dict[str, Any],
        principal: ExecutionPrincipal,
    ) -> str:
        path = normalize_drive_path(f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
        self._authorize(principal, "save_checkpoint", resource=path)
        with self.writer.lock(path):
            self.transport.write_json(path, state)
        return path

    def load_checkpoint(
        self,
        checkpoint_id: str,
        principal: ExecutionPrincipal,
    ) -> dict[str, Any]:
        path = normalize_drive_path(f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
        self._authorize(principal, "load_checkpoint", resource=path)
        return self.transport.read_json(path)


class ScopedMemoryGateway:
    """Isolated runtime gateway bound to a single ExecutionPrincipal without raw transport or signing authority."""

    def __init__(self, client: DriveMemoryClient, principal: ExecutionPrincipal):
        self._client = client
        self._principal = principal

    @property
    def agent_id(self) -> str:
        return self._principal.agent_id

    def get_context(self, initiative_id: str | None = None) -> dict[str, Any]:
        return self._client.get_context(self._principal, initiative_id=initiative_id)

    def read_path(self, path: str) -> dict[str, Any]:
        return self._client.read_path(path, self._principal)

    def get_record(self, layer: str, record_id: str) -> dict[str, Any]:
        return self._client.get_record(layer, record_id, self._principal)

    def create_record(self, layer: str, schema_name: str, record: dict[str, Any]) -> WriteResult:
        return self._client.create_record(layer, schema_name, record, principal=self._principal)

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
    ) -> WriteResult:
        return self._client.update_record(
            layer, schema_name, record_id, updated_record, expected_version, principal=self._principal
        )

    def append_evidence(self, evidence_record: dict[str, Any]) -> WriteResult:
        return self._client.append_evidence(evidence_record, principal=self._principal)

    def submit_change_proposal(self, proposal_record: dict[str, Any]) -> WriteResult:
        return self._client.submit_change_proposal(proposal_record, principal=self._principal)

    def save_checkpoint(self, checkpoint_id: str, state: dict[str, Any]) -> str:
        return self._client.save_checkpoint(checkpoint_id, state, principal=self._principal)

    def load_checkpoint(self, checkpoint_id: str) -> dict[str, Any]:
        return self._client.load_checkpoint(checkpoint_id, principal=self._principal)
