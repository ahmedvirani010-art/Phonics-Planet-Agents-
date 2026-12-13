"""Minimum reliable Google Drive persistent memory interface for Phonics Planet OS.

Production uses an authorized Google Drive transport; tests use an isolated
in-memory transport so live business records are never modified.
"""

from __future__ import annotations

import copy
import json
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol

from scripts.validation.schema_validator import validate_record


class DriveMemoryError(Exception):
    """Base error for Google Drive memory operations."""


class DriveUnavailableError(DriveMemoryError):
    """Raised when Google Drive cannot be reached."""


class PermissionDeniedError(DriveMemoryError):
    """Raised when an operation violates Drive layer permissions."""


class ConcurrencyConflictError(DriveMemoryError):
    """Raised when record_version does not match expected_version."""


class WriteVerificationError(DriveMemoryError):
    """Raised when post-write verification fails."""


class DriveTransport(Protocol):
    """Transport abstraction for Google Drive operations."""

    def read_json(self, path: str) -> dict[str, Any]: ...
    def write_json(self, path: str, payload: dict[str, Any]) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list_paths(self, prefix: str) -> list[str]: ...


class InMemoryTestDriveTransport:
    """Isolated synthetic Drive transport for unit and workflow testing."""

    def __init__(self, initial_files: dict[str, dict[str, Any]] | None = None, available: bool = True):
        self._files: dict[str, dict[str, Any]] = copy.deepcopy(initial_files or {})
        self.available = available
        self.fail_next_verify = False

    def _check_available(self) -> None:
        if not self.available:
            raise DriveUnavailableError("Google Drive transport unavailable")

    def read_json(self, path: str) -> dict[str, Any]:
        self._check_available()
        if path not in self._files:
            raise FileNotFoundError(f"Drive record not found: {path}")
        if self.fail_next_verify:
            self.fail_next_verify = False
            raise WriteVerificationError(f"Verification mismatch for {path}")
        return copy.deepcopy(self._files[path])

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        self._check_available()
        self._files[path] = copy.deepcopy(payload)

    def exists(self, path: str) -> bool:
        self._check_available()
        return path in self._files

    def list_paths(self, prefix: str) -> list[str]:
        self._check_available()
        return sorted(p for p in self._files if p.startswith(prefix))


class GDriveCliTransport:
    """Read-only / governed wrapper around the gdrive CLI for production use."""

    def __init__(self, file_id_map: dict[str, str]):
        self.file_id_map = file_id_map

    def read_json(self, path: str) -> dict[str, Any]:
        file_id = self.file_id_map.get(path)
        if not file_id:
            raise FileNotFoundError(f"No Drive file ID mapped for {path}")
        try:
            out = subprocess.check_output(
                ["gdrive", "readonly", "download", file_id, "--out", "-"],
                text=True,
                stderr=subprocess.PIPE,
            )
            return json.loads(out)
        except Exception as exc:
            raise DriveUnavailableError(f"gdrive read failed for {path}: {exc}") from exc

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        raise PermissionDeniedError(
            "Direct unreviewed CLI writes disabled; use governed update_file flow with staging."
        )

    def exists(self, path: str) -> bool:
        return path in self.file_id_map

    def list_paths(self, prefix: str) -> list[str]:
        return sorted(p for p in self.file_id_map if p.startswith(prefix))


@dataclass
class WriteResult:
    path: str
    record_id: str
    record_version: int
    verified: bool


class DriveMemoryClient:
    """Governed memory client enforcing schema, version, checkpoint, and write-verify rules."""

    PROTECTED_LAYERS = {"01 - Business Constitution", "99 - Archive"}

    def __init__(self, transport: DriveTransport):
        self.transport = transport

    def get_master_index(self) -> dict[str, Any]:
        return self.transport.read_json("00 - Master Index and Context/Master-Memory-Index.json")

    def get_record(self, layer: str, record_id: str) -> dict[str, Any]:
        return self.transport.read_json(f"{layer}/{record_id}.json")

    def get_context(
        self,
        agent_id: str,
        initiative_id: str | None = None,
        knowledge_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """Retrieve a minimal task-specific context package (never full-Drive dumps)."""
        context: dict[str, Any] = {
            "master_index_version": self.get_master_index().get("schema_version"),
            "agent_id": agent_id,
            "initiative": None,
            "knowledge": [],
        }
        if initiative_id:
            path = f"03 - Active Initiatives/{initiative_id}.json"
            if self.transport.exists(path):
                context["initiative"] = self.transport.read_json(path)
        for kid in knowledge_ids or []:
            matches = [
                p
                for p in self.transport.list_paths("02 - Shared Business Knowledge/")
                if p.endswith(f"/{kid}.json")
            ]
            for m in matches:
                context["knowledge"].append(self.transport.read_json(m))
        return context

    def verify_write(self, path: str, expected_id: str, expected_version: int) -> bool:
        persisted = self.transport.read_json(path)
        if persisted.get("id") != expected_id or persisted.get("record_version") != expected_version:
            raise WriteVerificationError(
                f"Write verification failed for {path}: expected {expected_id} v{expected_version}"
            )
        return True

    def create_record(self, layer: str, schema_name: str, record: dict[str, Any]) -> WriteResult:
        if layer in self.PROTECTED_LAYERS:
            raise PermissionDeniedError(f"Direct create prohibited in protected layer: {layer}")
        validate_record(record, schema_name)
        path = f"{layer}/{record['id']}.json"
        if self.transport.exists(path):
            raise ConcurrencyConflictError(f"Record already exists: {path}")
        self.transport.write_json(path, record)
        verified = self.verify_write(path, record["id"], record["record_version"])
        return WriteResult(path=path, record_id=record["id"], record_version=record["record_version"], verified=verified)

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
    ) -> WriteResult:
        if layer in self.PROTECTED_LAYERS:
            raise PermissionDeniedError(
                f"Direct overwrite prohibited in protected layer '{layer}'; submit CHG-* via 11 - Staging and Review."
            )
        path = f"{layer}/{record_id}.json"
        current = self.transport.read_json(path)
        if current.get("record_version") != expected_version:
            raise ConcurrencyConflictError(
                f"Version conflict on {path}: expected v{expected_version}, found v{current.get('record_version')}"
            )
        if updated_record.get("record_version") != expected_version + 1:
            raise ValueError(f"Updated record must increment record_version to {expected_version + 1}")
        validate_record(updated_record, schema_name)

        # Save recoverable checkpoint before overwrite
        self.save_checkpoint(f"pre-update-{record_id}-v{expected_version}", current)
        self.transport.write_json(path, updated_record)
        verified = self.verify_write(path, record_id, updated_record["record_version"])
        return WriteResult(path=path, record_id=record_id, record_version=updated_record["record_version"], verified=verified)

    def append_evidence(self, evidence_record: dict[str, Any]) -> WriteResult:
        return self.create_record("08 - Research and Evidence/Raw Research", "evidence", evidence_record)

    def submit_change_proposal(self, proposal_record: dict[str, Any]) -> WriteResult:
        return self.create_record("11 - Staging and Review", "change-proposal", proposal_record)

    def get_pending_approvals(self) -> list[dict[str, Any]]:
        paths = self.transport.list_paths("05 - Decisions and Approvals/Owner Approval Queue/")
        pending = []
        for p in paths:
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
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Verify an APR-* record is approved, scope-matched, version-bound, and unexpired."""
        path = f"05 - Decisions and Approvals/Owner Approval Queue/{approval_id}.json"
        rec = self.transport.read_json(path)
        validate_record(rec, "approval")
        if rec.get("status") != "approved":
            raise PermissionDeniedError(f"Approval {approval_id} status is '{rec.get('status')}', not 'approved'")
        if rec.get("scope") != required_scope:
            raise PermissionDeniedError(
                f"Approval {approval_id} scope '{rec.get('scope')}' does not authorize '{required_scope}'"
            )
        if rec.get("target_record_id") != target_record_id or rec.get("target_record_version") != target_version:
            raise PermissionDeniedError(
                f"Stale or mismatched approval {approval_id}: bound to {rec.get('target_record_id')} v{rec.get('target_record_version')}, "
                f"current is {target_record_id} v{target_version}"
            )
        check_time = now or datetime.now(timezone.utc)
        expires_at = datetime.fromisoformat(rec["expires_at"].replace("Z", "+00:00"))
        if check_time >= expires_at:
            raise PermissionDeniedError(f"Approval {approval_id} expired at {rec['expires_at']}")
        return rec

    def save_checkpoint(self, checkpoint_id: str, state: dict[str, Any]) -> str:
        path = f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json"
        self.transport.write_json(path, state)
        return path

    def load_checkpoint(self, checkpoint_id: str) -> dict[str, Any]:
        return self.transport.read_json(f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
