"""Governed Google Drive persistent memory interface for Phonics Planet OS.

Production uses the authorized `gdrive` CLI transport (`GDriveCliTransport`)
against `Phonics Planet OS/`; tests use an isolated in-memory transport so live
business records are never modified.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Protocol

from scripts.governance.enforcer import (
    GovernanceEnforcer,
    GovernanceViolationError,
    canonical_content_hash,
)
from scripts.validation.schema_validator import validate_lifecycle_transition, validate_record

DEFAULT_DRIVE_ROOT_ID = "1ZnxiZHNPxLm0h5yYoW6aIjY3y02U56OV"


class DriveMemoryError(Exception):
    """Base error for Google Drive memory operations."""


class DriveUnavailableError(DriveMemoryError):
    """Raised when Google Drive cannot be reached."""


class PermissionDeniedError(DriveMemoryError):
    """Raised when an operation violates Drive layer or governance permissions."""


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


class DriveTransport(Protocol):
    """Transport abstraction for Google Drive operations."""

    def read_json(self, path: str) -> dict[str, Any]: ...
    def write_json(self, path: str, payload: dict[str, Any]) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list_paths(self, prefix: str) -> list[str]: ...


class InMemoryTestDriveTransport:
    """Isolated synthetic Drive transport for unit and workflow testing."""

    def __init__(
        self,
        initial_files: dict[str, dict[str, Any]] | None = None,
        available: bool = True,
    ):
        self._files: dict[str, dict[str, Any]] = {
            normalize_drive_path(k): copy.deepcopy(v)
            for k, v in (initial_files or {}).items()
        }
        self.available = available
        self.fail_next_verify = False
        self.corrupt_path: str | None = None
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
            data = copy.deepcopy(payload)
            if self.corrupt_path == norm:
                self.corrupt_path = None
                data["_corrupted_tamper"] = True
            self._files[norm] = data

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
    """Production Google Drive transport backed by the authenticated `gdrive` CLI."""

    def __init__(
        self,
        root_folder_id: str = DEFAULT_DRIVE_ROOT_ID,
        file_id_map: dict[str, str] | None = None,
        allow_writes: bool = False,
    ):
        self.root_folder_id = root_folder_id
        self.file_id_map: dict[str, str] = {
            normalize_drive_path(k): v for k, v in (file_id_map or {}).items()
        }
        self._folder_id_cache: dict[str, str] = {"": root_folder_id}
        self.allow_writes = allow_writes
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

    def _resolve_folder_id(self, folder_path: str) -> str:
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
                    parent_id = self._resolve_folder_id("/".join(parts[:-1]))
                    target_name = parts[-1]
                    # Upload and ensure exact target filename in Drive
                    out = self._run_gdrive(["mutate", "upload", tmp_path, "--parent", parent_id, "--json"])
                    uploaded = json.loads(out) if out.strip() else {}
                    new_id = uploaded.get("id")
                    if new_id:
                        self._run_gdrive(["mutate", "rename", new_id, target_name])
                        self.file_id_map[norm] = new_id
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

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
    """Governed memory client enforcing auth, permissions, locks, hash verify, and QA gates."""

    PROTECTED_PREFIXES = (
        "01 - Business Constitution",
        "05 - Decisions and Approvals/Execution Ledger",
        "99 - Archive",
    )
    SPECIALIST_PROTECTED_PREFIXES = (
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
    ):
        self.transport = transport
        self.enforcer = enforcer or GovernanceEnforcer()
        self.enforcer.drive_client = self
        self._locks_guard = threading.Lock()
        self._path_locks: dict[str, threading.RLock] = {}

    def _get_lock(self, path: str) -> threading.RLock:
        with self._locks_guard:
            if path not in self._path_locks:
                self._path_locks[path] = threading.RLock()
            return self._path_locks[path]

    def _authorize(self, agent_id: str, action: str, resource: str = "", **kwargs: Any) -> None:
        try:
            self.enforcer.authorize(agent_id, action, resource=resource, **kwargs)
        except GovernanceViolationError as exc:
            raise PermissionDeniedError(str(exc)) from exc

    @staticmethod
    def _matches_prefix(norm_path: str, prefix: str) -> bool:
        return norm_path == prefix or norm_path.startswith(f"{prefix}/")

    def _enforce_layer_write_policy(
        self,
        agent_id: str,
        norm_path: str,
        record: dict[str, Any] | None = None,
        existing_record: dict[str, Any] | None = None,
    ) -> None:
        # Execution Ledger is strictly internal to GovernanceEnforcer
        if self._matches_prefix(norm_path, "05 - Decisions and Approvals/Execution Ledger"):
            raise PermissionDeniedError("Execution Ledger cannot be modified directly")

        if agent_id != "owner":
            if self._matches_prefix(norm_path, "01 - Business Constitution"):
                raise PermissionDeniedError(
                    "Direct write prohibited in protected layer '01 - Business Constitution'; submit CHG-* via 11 - Staging and Review."
                )
            if self._matches_prefix(norm_path, "99 - Archive") and agent_id != "agent-chief-of-staff":
                raise PermissionDeniedError("Only owner or Chief of Staff can write to 99 - Archive")

        if agent_id not in {"owner", "agent-chief-of-staff"}:
            for prefix in self.SPECIALIST_PROTECTED_PREFIXES:
                if self._matches_prefix(norm_path, prefix):
                    raise PermissionDeniedError(
                        f"Specialist '{agent_id}' is prohibited from writing to protected path '{norm_path}'"
                    )
            if (
                self._matches_prefix(norm_path, "02 - Shared Business Knowledge")
                and existing_record is not None
                and existing_record.get("validation_status") in {"validated", "authoritative"}
            ):
                raise PermissionDeniedError(
                    f"Specialist '{agent_id}' cannot overwrite validated/authoritative knowledge at '{norm_path}'"
                )

        # Protect Owner Approval Queue from agent self-approval or forgery
        if self._matches_prefix(norm_path, "05 - Decisions and Approvals/Owner Approval Queue"):
            if agent_id != "owner":
                if record is None or record.get("status") != "pending" or record.get("approved_by") == "owner":
                    raise PermissionDeniedError(
                        "Only 'owner' may create or update approved APR-* records; agents may only queue 'pending' requests."
                    )

        # Protect Decision Ledger reserved decisions
        if self._matches_prefix(norm_path, "05 - Decisions and Approvals/Decision Ledger"):
            if agent_id == "agent-chief-of-staff" and record is not None:
                if record.get("approving_authority") == "owner" and record.get("status") == "approved":
                    raise PermissionDeniedError(
                        "Chief of Staff cannot mark owner-reserved decisions as approved"
                    )

        # Working memory isolation
        if self._matches_prefix(norm_path, "07 - Agent Working Memory") and not self._matches_prefix(
            norm_path, "07 - Agent Working Memory/Checkpoints"
        ):
            self._authorize(agent_id, "write_own_working_memory", resource=norm_path)

    def _enforce_layer_read_policy(self, agent_id: str, norm_path: str) -> None:
        self._authorize(agent_id, "read_drive", resource=norm_path)
        if self._matches_prefix(norm_path, "07 - Agent Working Memory") and not self._matches_prefix(
            norm_path, "07 - Agent Working Memory/Checkpoints"
        ):
            self._authorize(agent_id, "read_own_working_memory", resource=norm_path)

    def get_master_index(self, agent_id: str = "agent-chief-of-staff") -> dict[str, Any]:
        path = normalize_drive_path("00 - Master Index and Context/Master-Memory-Index.json")
        self._enforce_layer_read_policy(agent_id, path)
        return self.transport.read_json(path)

    def get_record(self, layer: str, record_id: str, agent_id: str = "agent-chief-of-staff") -> dict[str, Any]:
        norm_path = normalize_drive_path(f"{layer}/{record_id}.json")
        self._enforce_layer_read_policy(agent_id, norm_path)
        return self.transport.read_json(norm_path)

    def read_path(self, path: str, agent_id: str) -> dict[str, Any]:
        norm_path = normalize_drive_path(path)
        self._enforce_layer_read_policy(agent_id, norm_path)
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
        agent_id: str,
        initiative_id: str | None = None,
        knowledge_ids: list[str] | None = None,
        today: date | None = None,
    ) -> dict[str, Any]:
        """Retrieve a scoped, governance-aware task context package (never full-Drive dumps)."""
        self._authorize(agent_id, "read_drive", resource="00 - Master Index and Context/Master-Memory-Index.json")
        master_index = self.transport.read_json("00 - Master Index and Context/Master-Memory-Index.json")

        # 1. Constitution
        constitution_paths = self.transport.list_paths("01 - Business Constitution")
        constitution_docs = [self.transport.read_json(p) for p in constitution_paths if p.endswith(".json")]

        # 2. Applicable approved decisions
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

        # 3. Initiative & Task acceptance criteria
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

        # 4. Scoped knowledge with freshness evaluation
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

        # 5. Authority restrictions for caller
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
        path: str,
        expected_payload: dict[str, Any],
        pre_checkpoint_id: str,
    ) -> str:
        """Reconcile an uncertain write: confirm persisted match or restore pre-update checkpoint."""
        norm_path = normalize_drive_path(path)
        try:
            self.verify_write(norm_path, expected_payload)
            return "verified_persisted"
        except (WriteVerificationError, FileNotFoundError):
            checkpoint = self.load_checkpoint(pre_checkpoint_id, agent_id="agent-chief-of-staff")
            self.transport.write_json(norm_path, checkpoint)
            self.verify_write(norm_path, checkpoint)
            return "rolled_back_to_checkpoint"

    def _enforce_educational_qa_gate(self, initiative_id: str, updated_initiative: dict[str, Any]) -> None:
        """Block initiative completion if Educational QA failed, is missing, or is stale."""
        qa_paths = self.transport.list_paths("09 - Business Deliverables/Quality Assurance")
        qa_records = [self.transport.read_json(p) for p in qa_paths if p.endswith(".json")]
        relevant = [q for q in qa_records if q.get("target_record_id") == initiative_id]

        ed_qas = [q for q in relevant if q.get("review_type") == "educational_qa"]
        if not ed_qas:
            raise PermissionDeniedError(
                f"Educational QA gate blocked completion of {initiative_id}: no educational_qa QA-* record found."
            )

        # Check latest educational QA verdict
        latest_ed = sorted(ed_qas, key=lambda r: (r.get("updated_at", ""), r.get("id", "")))[-1]
        if latest_ed.get("verdict") != "pass":
            raise PermissionDeniedError(
                f"Educational QA gate blocked completion of {initiative_id}: "
                f"latest QA {latest_ed.get('id')} verdict is '{latest_ed.get('verdict')}'."
            )
        if latest_ed.get("reviewer") != "skill-educational-quality-assurance":
            raise PermissionDeniedError("Educational QA must be authored by skill-educational-quality-assurance")

        # Verify QA is bound to the current deliverable version & hash if deliverable exists
        deliverable_paths = [
            p
            for p in self.transport.list_paths("09 - Business Deliverables/Product Specifications")
            if p.endswith(".json")
        ]
        for dp in deliverable_paths:
            deliv = self.transport.read_json(dp)
            if deliv.get("initiative_id") == initiative_id or initiative_id in deliv.get("related_records", []):
                if deliv.get("created_by") == latest_ed.get("reviewer"):
                    raise PermissionDeniedError("Educational QA self-approval prohibited")
                if latest_ed.get("target_record_version") != deliv.get("record_version"):
                    raise PermissionDeniedError(
                        f"Stale Educational QA {latest_ed.get('id')}: reviewed v{latest_ed.get('target_record_version')}, "
                        f"current deliverable {deliv.get('id')} is v{deliv.get('record_version')}."
                    )
                expected_hash = canonical_content_hash(deliv)
                if latest_ed.get("target_content_hash") != expected_hash:
                    raise PermissionDeniedError(
                        f"Stale Educational QA {latest_ed.get('id')}: deliverable content hash changed since QA."
                    )

        # Verify GTM deliverables introducing new educational claims have passing gtm_claim_qa
        for gtm_folder in (
            "09 - Business Deliverables/Listing Recommendations",
            "09 - Business Deliverables/Marketing Content",
        ):
            for gp in self.transport.list_paths(gtm_folder):
                if not gp.endswith(".json"):
                    continue
                gtm_doc = self.transport.read_json(gp)
                if gtm_doc.get("initiative_id") != initiative_id and initiative_id not in gtm_doc.get(
                    "related_records", []
                ):
                    continue
                claims = gtm_doc.get("introduced_educational_claims") or []
                if claims:
                    gtm_qas = [
                        q
                        for q in qa_records
                        if q.get("review_type") == "gtm_claim_qa"
                        and q.get("target_record_id") == gtm_doc.get("id")
                        and q.get("target_record_version") == gtm_doc.get("record_version")
                        and q.get("target_content_hash") == canonical_content_hash(gtm_doc)
                        and q.get("verdict") == "pass"
                    ]
                    if not gtm_qas:
                        raise PermissionDeniedError(
                            f"GTM Educational Claim QA required for {gtm_doc.get('id')} v{gtm_doc.get('record_version')} "
                            f"before initiative {initiative_id} can complete."
                        )

    def create_record(
        self,
        layer: str,
        schema_name: str,
        record: dict[str, Any],
        agent_id: str = "agent-chief-of-staff",
    ) -> WriteResult:
        norm_path = normalize_drive_path(f"{layer}/{record['id']}.json")
        # Determine required action
        if schema_name == "quality-review":
            self._authorize(agent_id, "create_qa_report", resource=norm_path)
        elif schema_name == "evidence":
            self._authorize(agent_id, "append_provisional_evidence", resource=norm_path)
        elif schema_name == "change-proposal":
            self._authorize(agent_id, "propose_diff", resource=norm_path)
        elif agent_id in {"owner", "agent-chief-of-staff"}:
            self._authorize(agent_id, "write_drive_governed", resource=norm_path)
        else:
            self._authorize(agent_id, "create_deliverable_draft", resource=norm_path)

        self._enforce_layer_write_policy(agent_id, norm_path, record=record)
        validate_record(record, schema_name)

        lock = self._get_lock(norm_path)
        with lock:
            if self.transport.exists(norm_path):
                raise ConcurrencyConflictError(f"Record already exists: {norm_path}")
            self.transport.write_json(norm_path, record)
            verified = self.verify_write(norm_path, record)
            return WriteResult(
                path=norm_path,
                record_id=record["id"],
                record_version=record["record_version"],
                content_hash=canonical_content_hash(record),
                verified=verified,
            )

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
        agent_id: str = "agent-chief-of-staff",
    ) -> WriteResult:
        norm_path = normalize_drive_path(f"{layer}/{record_id}.json")
        if agent_id in {"owner", "agent-chief-of-staff"}:
            self._authorize(agent_id, "write_drive_governed", resource=norm_path)
        elif schema_name == "initiative":
            self._authorize(agent_id, "update_assigned_initiative", resource=norm_path)
        else:
            self._authorize(agent_id, "create_deliverable_draft", resource=norm_path)

        lock = self._get_lock(norm_path)
        with lock:
            current = self.transport.read_json(norm_path)
            self._enforce_layer_write_policy(
                agent_id, norm_path, record=updated_record, existing_record=current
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
            self.save_checkpoint(checkpoint_id, current, agent_id="agent-chief-of-staff")
            self.transport.write_json(norm_path, updated_record)
            try:
                verified = self.verify_write(norm_path, updated_record)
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
                verified=verified,
            )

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
        agent_id: str = "agent-customer-intelligence",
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
            agent_id=agent_id,
        )

    def submit_change_proposal(
        self,
        proposal_record: dict[str, Any],
        agent_id: str = "agent-chief-of-staff",
    ) -> WriteResult:
        return self.create_record(
            "11 - Staging and Review",
            "change-proposal",
            proposal_record,
            agent_id=agent_id,
        )

    def get_pending_approvals(self, agent_id: str = "agent-chief-of-staff") -> list[dict[str, Any]]:
        self._authorize(agent_id, "read_drive", resource="05 - Decisions and Approvals/Owner Approval Queue")
        paths = self.transport.list_paths("05 - Decisions and Approvals/Owner Approval Queue")
        pending = []
        for p in paths:
            if not p.endswith(".json"):
                continue
            rec = self.transport.read_json(p)
            if rec.get("status") == "pending":
                pending.append(rec)
        return pending

    def verify_approval(
        self,
        approval_id: str,
        target_record_id: str,
        target_version: int,
        required_scope: str,
        target_content_hash: str | None = None,
        required_action: str | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Independently verify an APR-* record from Drive (status, scope, version, hash, expiry)."""
        path = normalize_drive_path(f"05 - Decisions and Approvals/Owner Approval Queue/{approval_id}.json")
        rec = self.transport.read_json(path)
        validate_record(rec, "approval")
        if rec.get("approved_by") != "owner":
            raise PermissionDeniedError(f"Approval {approval_id} not approved by owner")
        if rec.get("status") != "approved":
            raise PermissionDeniedError(f"Approval {approval_id} status is '{rec.get('status')}', not 'approved'")
        if rec.get("scope") != required_scope:
            raise PermissionDeniedError(
                f"Approval {approval_id} scope '{rec.get('scope')}' does not authorize '{required_scope}'"
            )
        if required_action and rec.get("authorized_action") != required_action:
            raise PermissionDeniedError(
                f"Approval {approval_id} action '{rec.get('authorized_action')}' != '{required_action}'"
            )
        if rec.get("target_record_id") != target_record_id or rec.get("target_record_version") != target_version:
            raise PermissionDeniedError(
                f"Stale or mismatched approval {approval_id}: bound to {rec.get('target_record_id')} "
                f"v{rec.get('target_record_version')}, current is {target_record_id} v{target_version}"
            )
        if target_content_hash and rec.get("target_content_hash") != target_content_hash:
            raise PermissionDeniedError(
                f"Stale or mismatched approval {approval_id}: content hash mismatch"
            )
        check_time = now or datetime.now(timezone.utc)
        expires_at = datetime.fromisoformat(rec["expires_at"].replace("Z", "+00:00"))
        if check_time >= expires_at:
            raise PermissionDeniedError(f"Approval {approval_id} expired at {rec['expires_at']}")
        return rec

    def save_checkpoint(
        self,
        checkpoint_id: str,
        state: dict[str, Any],
        agent_id: str = "agent-chief-of-staff",
    ) -> str:
        self._authorize(agent_id, "save_checkpoint", resource=f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
        path = normalize_drive_path(f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
        self.transport.write_json(path, state)
        return path

    def load_checkpoint(
        self,
        checkpoint_id: str,
        agent_id: str = "agent-chief-of-staff",
    ) -> dict[str, Any]:
        path = normalize_drive_path(f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
        self._authorize(agent_id, "load_checkpoint", resource=path)
        return self.transport.read_json(path)
