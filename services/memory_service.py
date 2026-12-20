"""Governed persistent memory service over Google Drive transport."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, ClassVar

from core.exceptions import (
    ApprovalError,
    CheckpointError,
    ConcurrencyConflictError,
    DriveMemoryError,
    PermissionDeniedError,
    WriteVerificationError,
)
from integrations.google_drive.transport import DriveTransport
from services.approval_service import ApprovalService
from services.validation_service import ValidationService

MASTER_INDEX_PATH = "00 - Master Index and Context/Master-Memory-Index.json"
SHARED_KNOWLEDGE_PREFIX = "02 - Shared Business Knowledge/"
COMPILED_WIKI_LAYER = "02 - Shared Business Knowledge/Compiled Wiki"
ACTIVE_INITIATIVES_LAYER = "03 - Active Initiatives"
APPROVAL_QUEUE_LAYER = "05 - Decisions and Approvals/Owner Approval Queue"
CHECKPOINTS_LAYER = "07 - Agent Working Memory/Checkpoints"
RAW_RESEARCH_LAYER = "08 - Research and Evidence/Raw Research"
STAGING_LAYER = "11 - Staging and Review"


class DrivePathBuilder:
    """Centralized path construction and protected-layer guard for Drive records."""

    PROTECTED_LAYERS: ClassVar[frozenset[str]] = frozenset(
        {
            "01 - Business Constitution",
            "99 - Archive",
        }
    )

    @classmethod
    def normalize(cls, segment: str) -> str:
        cleaned = segment.strip().strip("/")
        if not cleaned or ".." in cleaned.split("/"):
            raise ValueError(f"Invalid Drive path segment: {segment!r}")
        return cleaned

    @classmethod
    def is_protected_layer(cls, layer: str) -> bool:
        normalized = cls.normalize(layer)
        return any(
            normalized == protected or normalized.startswith(f"{protected}/")
            for protected in cls.PROTECTED_LAYERS
        )

    @classmethod
    def record_path(cls, layer: str, record_id: str) -> str:
        norm_layer = cls.normalize(layer)
        norm_id = cls.normalize(record_id)
        if "/" in norm_id:
            raise ValueError(f"Invalid record_id containing '/': {record_id!r}")
        return f"{norm_layer}/{norm_id}.json"

    @classmethod
    def checkpoint_path(cls, checkpoint_id: str) -> str:
        return cls.record_path(CHECKPOINTS_LAYER, checkpoint_id)

    @classmethod
    def approval_path(cls, approval_id: str) -> str:
        return cls.record_path(APPROVAL_QUEUE_LAYER, approval_id)

    @classmethod
    def initiative_path(cls, initiative_id: str) -> str:
        return cls.record_path(ACTIVE_INITIATIVES_LAYER, initiative_id)

    @classmethod
    def wiki_page_path(cls, wiki_id: str) -> str:
        return cls.record_path(COMPILED_WIKI_LAYER, wiki_id)


@dataclass(frozen=True)
class WriteResult:
    """Structured result of a governed, post-write-verified memory mutation."""

    path: str
    record_id: str
    record_version: int
    verified: bool
    checkpoint_path: str | None = None


class MemoryService:
    """Governed memory client enforcing schema, version, checkpoint, protection, and write-verify rules."""

    PROTECTED_LAYERS: ClassVar[frozenset[str]] = DrivePathBuilder.PROTECTED_LAYERS

    def __init__(
        self,
        transport: DriveTransport,
        *,
        validator: ValidationService | None = None,
        approval_service: ApprovalService | None = None,
    ) -> None:
        self.transport = transport
        self._validator = validator or ValidationService()
        self._approvals = approval_service or ApprovalService(validator=self._validator)

    # --- Retrieval operations (read-only, strictly scoped) ---

    def get_master_index(self) -> dict[str, Any]:
        return self.transport.read_json(MASTER_INDEX_PATH)

    def get_record(self, layer: str, record_id: str) -> dict[str, Any]:
        return self.transport.read_json(DrivePathBuilder.record_path(layer, record_id))

    @staticmethod
    def _format_compiled_knowledge(page: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": page["id"],
            "title": page["title"],
            "page_type": page.get("page_type"),
            "category": page.get("category"),
            "status": page.get("status"),
            "is_derived_layer": True,
            "temporal": page.get("temporal"),
            "sources": page.get("sources", []),
            "facts": page.get("facts", []),
            "derived_summary": page.get("derived_summary"),
            "relationships": page.get("relationships", []),
            "backlinks": page.get("backlinks", []),
            "review_flags": page.get("review_flags", []),
            "authority_notice": (
                "Derived compiled knowledge; authoritative Drive sources always take precedence."
            ),
        }

    def get_context(
        self,
        agent_id: str,
        initiative_id: str | None = None,
        knowledge_ids: list[str] | None = None,
        *,
        include_compiled_wiki: bool = False,
    ) -> dict[str, Any]:
        """Retrieve a minimal task-specific context package (never full-Drive dumps)."""
        master_index = self.get_master_index()
        context: dict[str, Any] = {
            "master_index_version": master_index.get("schema_version"),
            "agent_id": agent_id,
            "initiative": None,
            "knowledge": [],
        }
        if include_compiled_wiki:
            context["compiled_wiki"] = []

        if initiative_id:
            init_path = DrivePathBuilder.initiative_path(initiative_id)
            if self.transport.exists(init_path):
                context["initiative"] = self.transport.read_json(init_path)

        loaded_wiki_ids: set[str] = set()
        if knowledge_ids:
            kb_paths = self.transport.list_paths(SHARED_KNOWLEDGE_PREFIX)
            for kid in knowledge_ids:
                norm_kid = DrivePathBuilder.normalize(kid)
                target_suffix = f"/{norm_kid}.json"
                for path in kb_paths:
                    if path.endswith(target_suffix):
                        rec = self.transport.read_json(path)
                        if norm_kid.startswith("WIKI-"):
                            if rec["id"] not in loaded_wiki_ids:
                                loaded_wiki_ids.add(rec["id"])
                                context.setdefault("compiled_wiki", []).append(
                                    self._format_compiled_knowledge(rec)
                                )
                        else:
                            context["knowledge"].append(rec)

        if include_compiled_wiki:
            wiki_prefix = f"{COMPILED_WIKI_LAYER}/"
            for path in self.transport.list_paths(wiki_prefix):
                if path.endswith(".json"):
                    rec = self.transport.read_json(path)
                    if (
                        rec.get("status") not in {"superseded", "archived"}
                        and rec["id"] not in loaded_wiki_ids
                    ):
                        loaded_wiki_ids.add(rec["id"])
                        context["compiled_wiki"].append(self._format_compiled_knowledge(rec))
        return context

    def get_pending_approvals(self) -> list[dict[str, Any]]:
        paths = self.transport.list_paths(f"{APPROVAL_QUEUE_LAYER}/")
        pending: list[dict[str, Any]] = []
        for path in paths:
            rec = self.transport.read_json(path)
            if rec.get("status") == "pending":
                pending.append(rec)
        return pending

    # --- Checkpoint & verification helpers ---

    def save_checkpoint(self, checkpoint_id: str, state: dict[str, Any]) -> str:
        path = DrivePathBuilder.checkpoint_path(checkpoint_id)
        try:
            self.transport.write_json(path, state)
        except DriveMemoryError as exc:
            raise CheckpointError(f"Failed to save checkpoint '{checkpoint_id}': {exc}") from exc
        return path

    def load_checkpoint(self, checkpoint_id: str) -> dict[str, Any]:
        return self.transport.read_json(DrivePathBuilder.checkpoint_path(checkpoint_id))

    def verify_write(
        self,
        path: str,
        expected_id: str,
        expected_version: int,
        expected_payload: dict[str, Any] | None = None,
    ) -> bool:
        persisted = self.transport.read_json(path)
        if persisted.get("id") != expected_id or persisted.get("record_version") != expected_version:
            raise WriteVerificationError(
                f"Write verification failed for {path}: expected {expected_id} v{expected_version}"
            )
        if expected_payload is not None and persisted != expected_payload:
            raise WriteVerificationError(
                f"Write verification payload mismatch for {path}: persisted content differs"
            )
        return True

    # --- Governed write operations ---

    def create_record(self, layer: str, schema_name: str, record: dict[str, Any]) -> WriteResult:
        if DrivePathBuilder.is_protected_layer(layer):
            raise PermissionDeniedError(f"Direct create prohibited in protected layer: {layer}")
        self._validator.validate_record(record, schema_name)
        path = DrivePathBuilder.record_path(layer, record["id"])
        if self.transport.exists(path):
            raise ConcurrencyConflictError(f"Record already exists: {path}")
        self.transport.write_json(path, record)
        verified = self.verify_write(path, record["id"], record["record_version"], record)
        return WriteResult(
            path=path,
            record_id=record["id"],
            record_version=record["record_version"],
            verified=verified,
        )

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
    ) -> WriteResult:
        if DrivePathBuilder.is_protected_layer(layer):
            raise PermissionDeniedError(
                f"Direct overwrite prohibited in protected layer '{layer}'; "
                "submit CHG-* via 11 - Staging and Review."
            )
        if updated_record.get("id") != record_id:
            raise ValueError(
                f"Updated record id '{updated_record.get('id')}' does not match target '{record_id}'"
            )

        path = DrivePathBuilder.record_path(layer, record_id)
        current = self.transport.read_json(path)
        if current.get("record_version") != expected_version:
            raise ConcurrencyConflictError(
                f"Version conflict on {path}: expected v{expected_version}, "
                f"found v{current.get('record_version')}"
            )
        if updated_record.get("record_version") != expected_version + 1:
            raise ValueError(
                f"Updated record must increment record_version to {expected_version + 1}"
            )

        self._validator.validate_record(updated_record, schema_name)

        # Save recoverable checkpoint before overwrite; abort safely if checkpoint fails.
        checkpoint_path = self.save_checkpoint(f"pre-update-{record_id}-v{expected_version}", current)
        self.transport.write_json(path, updated_record)
        verified = self.verify_write(
            path,
            record_id,
            updated_record["record_version"],
            updated_record,
        )
        return WriteResult(
            path=path,
            record_id=record_id,
            record_version=updated_record["record_version"],
            verified=verified,
            checkpoint_path=checkpoint_path,
        )

    def append_evidence(self, evidence_record: dict[str, Any]) -> WriteResult:
        return self.create_record(RAW_RESEARCH_LAYER, "evidence", evidence_record)

    def submit_change_proposal(self, proposal_record: dict[str, Any]) -> WriteResult:
        return self.create_record(STAGING_LAYER, "change-proposal", proposal_record)

    def verify_approval(
        self,
        approval_id: str,
        target_record_id: str,
        target_version: int,
        required_scope: str,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Load an APR-* record and delegate verification to ApprovalService."""
        path = DrivePathBuilder.approval_path(approval_id)
        rec = self.transport.read_json(path)
        try:
            return self._approvals.verify_approval(
                rec,
                required_scope=required_scope,
                target_record_id=target_record_id,
                target_version=target_version,
                now=now,
            )
        except ApprovalError as exc:
            raise PermissionDeniedError(str(exc)) from exc
