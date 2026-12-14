"""Minimum reliable Google Drive persistent memory interface for Phonics Planet OS.

Production uses an authorized Google Drive transport; tests use an isolated
in-memory transport so live business records are never modified.
"""

from __future__ import annotations

import copy
import json
import subprocess
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from scripts.governance.enforcer import (
    GovernanceEnforcer,
    GovernanceViolationError,
    canonical_json_digest,
    normalize_drive_path,
)
from scripts.validation.schema_validator import validate_lifecycle_transition, validate_record


class DriveMemoryError(Exception):
    """Base error for Google Drive memory operations."""


class DriveUnavailableError(DriveMemoryError):
    """Raised when Google Drive cannot be reached."""


class PermissionDeniedError(DriveMemoryError):
    """Raised when an operation violates Drive layer permissions or QA/approval gates."""


class ConcurrencyConflictError(DriveMemoryError):
    """Raised when record_version does not match expected_version or duplicate record exists."""


class WriteVerificationError(DriveMemoryError):
    """Raised when post-write content or version verification fails."""


class DriveTransport(Protocol):
    """Transport abstraction for Google Drive operations."""

    def read_json(self, path: str) -> dict[str, Any]: ...
    def write_json(self, path: str, payload: dict[str, Any]) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list_paths(self, prefix: str) -> list[str]: ...


class InMemoryTestDriveTransport:
    """Isolated synthetic Drive transport for unit and workflow testing with thread-safe access."""

    def __init__(self, initial_files: dict[str, dict[str, Any]] | None = None, available: bool = True):
        self._files: dict[str, dict[str, Any]] = copy.deepcopy(initial_files or {})
        self.available = available
        self.fail_next_verify = False
        self.corrupt_next_write: dict[str, Any] | None = None
        self._lock = threading.Lock()

    def _check_available(self) -> None:
        if not self.available:
            raise DriveUnavailableError("Google Drive transport unavailable")

    def read_json(self, path: str) -> dict[str, Any]:
        with self._lock:
            self._check_available()
            if path not in self._files:
                raise FileNotFoundError(f"Drive record not found: {path}")
            if self.fail_next_verify:
                self.fail_next_verify = False
                raise WriteVerificationError(f"Verification mismatch for {path}")
            return copy.deepcopy(self._files[path])

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        with self._lock:
            self._check_available()
            stored = copy.deepcopy(payload)
            if self.corrupt_next_write is not None:
                stored.update(self.corrupt_next_write)
                self.corrupt_next_write = None
            self._files[path] = stored

    def exists(self, path: str) -> bool:
        with self._lock:
            self._check_available()
            return path in self._files

    def list_paths(self, prefix: str) -> list[str]:
        with self._lock:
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
            "Direct unreviewed CLI writes disabled; use governed update_file flow with authorized sandbox."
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
    content_digest: str = ""
    operation_id: str | None = None
    reconciled: bool = False


class DriveMemoryClient:
    """Governed memory client enforcing authorization, schema, CAS, digest verification, and QA/lifecycle gates."""

    PROTECTED_LAYERS: frozenset[str] = frozenset({"01 - Business Constitution", "99 - Archive"})

    def __init__(self, transport: DriveTransport, enforcer: GovernanceEnforcer | None = None):
        self.transport = transport
        self.enforcer = enforcer or GovernanceEnforcer()
        self._write_lock = threading.Lock()
        self._operation_receipts: dict[str, WriteResult] = {}

    def _authorize_path(
        self,
        actor_id: str,
        operation: str,
        path: str,
        existing_record: dict[str, Any] | None = None,
    ) -> str:
        try:
            return self.enforcer.authorize_drive_path(actor_id, operation, path, existing_record=existing_record)
        except GovernanceViolationError as exc:
            raise PermissionDeniedError(str(exc)) from exc

    def get_master_index(self, actor_id: str = "agent-chief-of-staff") -> dict[str, Any]:
        path = self._authorize_path(actor_id, "read", "00 - Master Index and Context/Master-Memory-Index.json")
        return self.transport.read_json(path)

    def get_record(self, layer: str, record_id: str, actor_id: str = "agent-chief-of-staff") -> dict[str, Any]:
        path = self._authorize_path(actor_id, "read", f"{layer}/{record_id}.json")
        return self.transport.read_json(path)

    def get_context(
        self,
        agent_id: str,
        initiative_id: str | None = None,
        knowledge_ids: list[str] | None = None,
        task_id: str | None = None,
        decision_ids: list[str] | None = None,
        require_constitution: bool = False,
    ) -> dict[str, Any]:
        """Retrieve a scoped context manifest (Constitution, task, decisions, approvals, freshness, knowledge)."""
        master_index = self.get_master_index(actor_id=agent_id)
        constitution_paths = self.transport.list_paths("01 - Business Constitution/")
        if require_constitution and not constitution_paths:
            raise DriveMemoryError("Critical dependency missing: 01 - Business Constitution unavailable")

        context: dict[str, Any] = {
            "master_index_version": master_index.get("schema_version"),
            "agent_id": agent_id,
            "constitution_refs": constitution_paths,
            "initiative": None,
            "task": None,
            "decisions": [],
            "pending_approvals": self.get_pending_approvals(actor_id=agent_id),
            "knowledge": [],
            "freshness_warnings": [],
        }

        if initiative_id:
            path = normalize_drive_path(f"03 - Active Initiatives/{initiative_id}.json")
            if self.transport.exists(path):
                context["initiative"] = self.transport.read_json(path)

        if task_id:
            path = normalize_drive_path(f"03 - Active Initiatives/{task_id}.json")
            if self.transport.exists(path):
                context["task"] = self.transport.read_json(path)

        for dec_id in decision_ids or []:
            matches = [
                p for p in self.transport.list_paths("05 - Decisions and Approvals/") if p.endswith(f"/{dec_id}.json")
            ]
            for m in matches:
                context["decisions"].append(self.transport.read_json(m))

        for kid in knowledge_ids or []:
            matches = [
                p
                for p in self.transport.list_paths("02 - Shared Business Knowledge/")
                if p.endswith(f"/{kid}.json")
            ]
            for m in matches:
                kb = self.transport.read_json(m)
                context["knowledge"].append(kb)
                if kb.get("status") == "review_due":
                    context["freshness_warnings"].append(f"{kid} marked review_due")

        return context

    def verify_write(
        self,
        path: str,
        expected_id: str,
        expected_version: int,
        expected_digest: str | None = None,
    ) -> bool:
        """Verify persisted ID, version, and canonical SHA-256 content digest (REM-009)."""
        persisted = self.transport.read_json(path)
        if persisted.get("id") != expected_id or persisted.get("record_version") != expected_version:
            raise WriteVerificationError(
                f"Write verification failed for {path}: expected {expected_id} v{expected_version}"
            )
        if expected_digest is not None:
            actual_digest = canonical_json_digest(persisted)
            if actual_digest != expected_digest:
                raise WriteVerificationError(
                    f"Content digest mismatch for {path}: expected {expected_digest}, got {actual_digest}"
                )
        return True

    def _reconcile_operation(
        self,
        operation_id: str | None,
        path: str,
        expected_id: str,
        expected_version: int,
        expected_digest: str,
    ) -> WriteResult | None:
        """Check prior operation receipt or persisted content for idempotent recovery (REM-009)."""
        if not operation_id:
            return None
        prior = self._operation_receipts.get(operation_id)
        if prior:
            if prior.path == path and prior.content_digest == expected_digest:
                return WriteResult(
                    path=prior.path,
                    record_id=prior.record_id,
                    record_version=prior.record_version,
                    verified=True,
                    content_digest=prior.content_digest,
                    operation_id=operation_id,
                    reconciled=True,
                )
            raise WriteVerificationError(
                f"Operation ID '{operation_id}' already committed different payload; reconciliation required"
            )
        if self.transport.exists(path):
            persisted = self.transport.read_json(path)
            if (
                persisted.get("id") == expected_id
                and persisted.get("record_version") == expected_version
                and canonical_json_digest(persisted) == expected_digest
            ):
                res = WriteResult(
                    path=path,
                    record_id=expected_id,
                    record_version=expected_version,
                    verified=True,
                    content_digest=expected_digest,
                    operation_id=operation_id,
                    reconciled=True,
                )
                self._operation_receipts[operation_id] = res
                return res
        return None

    def create_record(
        self,
        layer: str,
        schema_name: str,
        record: dict[str, Any],
        actor_id: str = "agent-chief-of-staff",
        operation_id: str | None = None,
    ) -> WriteResult:
        raw_path = f"{layer}/{record['id']}.json"
        path = self._authorize_path(actor_id, "create", raw_path)
        validate_record(record, schema_name)
        digest = canonical_json_digest(record)

        with self._write_lock:
            reconciled = self._reconcile_operation(operation_id, path, record["id"], record["record_version"], digest)
            if reconciled:
                return reconciled
            if self.transport.exists(path):
                raise ConcurrencyConflictError(f"Record already exists: {path}")
            self.transport.write_json(path, record)
            verified = self.verify_write(path, record["id"], record["record_version"], expected_digest=digest)
            result = WriteResult(
                path=path,
                record_id=record["id"],
                record_version=record["record_version"],
                verified=verified,
                content_digest=digest,
                operation_id=operation_id,
            )
            if operation_id:
                self._operation_receipts[operation_id] = result
            return result

    def _verify_independent_qa_gate(
        self,
        record_id: str,
        current_record: dict[str, Any],
        actor_id: str,
        qa_record_id: str | None,
        qa_layer: str = "09 - Business Deliverables/QA",
    ) -> None:
        """Require independent passing QA bound to exact target ID/version/hash before completion (REM-005)."""
        if not qa_record_id:
            raise PermissionDeniedError(
                f"QA gate blocked completion of {record_id}: missing independent QA-* record reference"
            )
        qa_path = normalize_drive_path(f"{qa_layer}/{qa_record_id}.json")
        if not self.transport.exists(qa_path):
            raise PermissionDeniedError(f"QA gate blocked completion of {record_id}: {qa_path} not found")
        qa_rec = self.transport.read_json(qa_path)
        validate_record(qa_rec, "quality-review")

        if qa_rec.get("verdict") != "pass":
            raise PermissionDeniedError(
                f"QA gate blocked completion of {record_id}: {qa_record_id} verdict is '{qa_rec.get('verdict')}'"
            )
        if qa_rec.get("target_record_id") != record_id:
            raise PermissionDeniedError(
                f"QA gate blocked completion of {record_id}: {qa_record_id} targets '{qa_rec.get('target_record_id')}'"
            )
        reviewer = qa_rec.get("reviewer")
        if reviewer in {current_record.get("created_by"), actor_id}:
            raise PermissionDeniedError(
                f"QA gate blocked completion of {record_id}: reviewer '{reviewer}' is not independent of author/actor"
            )
        expected_version = current_record.get("record_version")
        qa_target_ver = qa_rec.get("target_record_version")
        if qa_target_ver is not None and qa_target_ver != expected_version:
            raise PermissionDeniedError(
                f"Stale QA {qa_record_id}: reviewed v{qa_target_ver}, current target is v{expected_version}"
            )
        qa_target_hash = qa_rec.get("target_content_hash")
        if qa_target_hash is not None:
            current_hash = canonical_json_digest(current_record)
            if qa_target_hash != current_hash:
                raise PermissionDeniedError(
                    f"Stale QA {qa_record_id}: target content hash mismatch (content changed after QA)"
                )

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
        actor_id: str = "agent-chief-of-staff",
        operation_id: str | None = None,
        qa_record_id: str | None = None,
        qa_layer: str = "09 - Business Deliverables/QA",
    ) -> WriteResult:
        raw_path = f"{layer}/{record_id}.json"
        with self._write_lock:
            norm_path = normalize_drive_path(raw_path)
            # Check layer/path permission before reading protected layers
            top_layer = norm_path.split("/", 1)[0]
            if top_layer in self.PROTECTED_LAYERS:
                self._authorize_path(actor_id, "update", norm_path)

            current = self.transport.read_json(norm_path)
            path = self._authorize_path(actor_id, "update", norm_path, existing_record=current)

            digest = canonical_json_digest(updated_record)
            reconciled = self._reconcile_operation(
                operation_id, path, record_id, updated_record.get("record_version", -1), digest
            )
            if reconciled:
                return reconciled

            if current.get("record_version") != expected_version:
                raise ConcurrencyConflictError(
                    f"Version conflict on {path}: expected v{expected_version}, found v{current.get('record_version')}"
                )
            if updated_record.get("record_version") != expected_version + 1:
                raise ValueError(f"Updated record must increment record_version to {expected_version + 1}")

            validate_record(updated_record, schema_name)

            # REM-011: Enforce lifecycle transitions inside the governed update path
            if schema_name == "initiative" and current.get("status") != updated_record.get("status"):
                validate_lifecycle_transition(current["status"], updated_record["status"])
                # REM-005: Independent QA gate on completion
                if updated_record["status"] == "completed":
                    self._verify_independent_qa_gate(
                        record_id=record_id,
                        current_record=current,
                        actor_id=actor_id,
                        qa_record_id=qa_record_id,
                        qa_layer=qa_layer,
                    )

            # Save recoverable checkpoint before overwrite
            self.save_checkpoint(f"pre-update-{record_id}-v{expected_version}", current)
            self.transport.write_json(path, updated_record)
            verified = self.verify_write(path, record_id, updated_record["record_version"], expected_digest=digest)
            result = WriteResult(
                path=path,
                record_id=record_id,
                record_version=updated_record["record_version"],
                verified=verified,
                content_digest=digest,
                operation_id=operation_id,
            )
            if operation_id:
                self._operation_receipts[operation_id] = result
            return result

    def append_evidence(
        self,
        evidence_record: dict[str, Any],
        actor_id: str = "agent-chief-of-staff",
        operation_id: str | None = None,
    ) -> WriteResult:
        """Append evidence while detecting duplicate (origin, locator) clusters across different EVD IDs (REM-013)."""
        layer = "08 - Research and Evidence/Raw Research"
        origin = evidence_record.get("origin")
        locator = evidence_record.get("locator")
        if origin and locator:
            for existing_path in self.transport.list_paths(f"{layer}/"):
                existing = self.transport.read_json(existing_path)
                if (
                    existing.get("id") != evidence_record.get("id")
                    and existing.get("origin") == origin
                    and existing.get("locator") == locator
                ):
                    raise ConcurrencyConflictError(
                        f"Duplicate evidence locator detected: ({origin}, {locator}) already captured in {existing.get('id')}"
                    )
        return self.create_record(layer, "evidence", evidence_record, actor_id=actor_id, operation_id=operation_id)

    def submit_change_proposal(
        self,
        proposal_record: dict[str, Any],
        actor_id: str = "agent-chief-of-staff",
        operation_id: str | None = None,
    ) -> WriteResult:
        return self.create_record(
            "11 - Staging and Review",
            "change-proposal",
            proposal_record,
            actor_id=actor_id,
            operation_id=operation_id,
        )

    def get_pending_approvals(self, actor_id: str = "agent-chief-of-staff") -> list[dict[str, Any]]:
        self._authorize_path(actor_id, "read", "05 - Decisions and Approvals/Owner Approval Queue")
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
        content_hash: str | None = None,
        destination: str | None = None,
    ) -> dict[str, Any]:
        """Verify an APR-* record from protected Drive is approved, scope-matched, version/hash-bound, and unexpired."""
        path = normalize_drive_path(f"05 - Decisions and Approvals/Owner Approval Queue/{approval_id}.json")
        rec = self.transport.read_json(path)
        validate_record(rec, "approval")
        if rec.get("approved_by") != "owner":
            raise PermissionDeniedError(f"Approval {approval_id} must be approved by 'owner'")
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
        if rec.get("content_hash") and content_hash != rec.get("content_hash"):
            raise PermissionDeniedError(f"Approval {approval_id} content_hash mismatch")
        if rec.get("destination") and destination != rec.get("destination"):
            raise PermissionDeniedError(f"Approval {approval_id} destination mismatch")
        check_time = now or datetime.now(UTC)
        expires_at = datetime.fromisoformat(rec["expires_at"])
        if check_time >= expires_at:
            raise PermissionDeniedError(f"Approval {approval_id} expired at {rec['expires_at']}")
        return rec

    def save_checkpoint(self, checkpoint_id: str, state: dict[str, Any]) -> str:
        path = normalize_drive_path(f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
        self.transport.write_json(path, state)
        return path

    def load_checkpoint(self, checkpoint_id: str) -> dict[str, Any]:
        path = normalize_drive_path(f"07 - Agent Working Memory/Checkpoints/{checkpoint_id}.json")
        return self.transport.read_json(path)
