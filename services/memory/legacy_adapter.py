"""Backward-compatible adapter exposing the legacy MemoryService API over LayeredMemoryService."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from core.execution_context import ExecutionContext
from services.memory.contracts import MemoryTier
from services.memory.layered_service import LayeredMemoryService
from services.memory_service import (
    RAW_RESEARCH_LAYER,
    STAGING_LAYER,
    DrivePathBuilder,
    WriteResult,
)


class LegacyMemoryAdapter:
    """Drop-in replacement for MemoryService / DriveMemoryClient backed by LayeredMemoryService."""

    PROTECTED_LAYERS = DrivePathBuilder.PROTECTED_LAYERS

    def __init__(
        self,
        layered_service: LayeredMemoryService,
        *,
        default_agent_id: str = "agent-chief-of-staff",
    ) -> None:
        self._layered = layered_service
        self._default_agent_id = default_agent_id
        self.transport = layered_service.transport

    def _ctx(
        self,
        agent_id: str | None = None,
        *,
        initiative_id: str | None = None,
    ) -> ExecutionContext:
        return ExecutionContext(
            agent_id=agent_id or self._default_agent_id,
            initiative_id=initiative_id,
        )

    def get_master_index(self) -> dict[str, Any]:
        return self._layered.authoritative.memory_service.get_master_index()

    def get_record(self, layer: str, record_id: str) -> dict[str, Any]:
        resp = self._layered.read(
            self._ctx(),
            MemoryTier.AUTHORITATIVE,
            record_id,
            layer=layer,
            include_superseded=True,
        )
        return resp.unwrap()

    def get_context(
        self,
        agent_id: str,
        initiative_id: str | None = None,
        knowledge_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        ctx = self._ctx(agent_id, initiative_id=initiative_id)
        self._layered._governance.authorize(
            agent_id, "read_drive", resource="00 - Master Index and Context"
        )
        context = self._layered.authoritative.memory_service.get_context(
            agent_id=agent_id,
            initiative_id=initiative_id,
            knowledge_ids=knowledge_ids,
        )
        self._layered.audit_logger.record(
            ctx,
            operation="read",
            tier=MemoryTier.AUTHORITATIVE.value,
            record_id=initiative_id or "context",
            layer="00 - Master Index and Context",
            allowed=True,
            ok=True,
            provenance_summary=f"knowledge_count={len(context.get('knowledge', []))}",
        )
        return context

    def get_pending_approvals(self) -> list[dict[str, Any]]:
        return self._layered.authoritative.memory_service.get_pending_approvals()

    def save_checkpoint(self, checkpoint_id: str, state: dict[str, Any]) -> str:
        return self._layered.authoritative.memory_service.save_checkpoint(checkpoint_id, state)

    def load_checkpoint(self, checkpoint_id: str) -> dict[str, Any]:
        return self._layered.authoritative.memory_service.load_checkpoint(checkpoint_id)

    def verify_write(
        self,
        path: str,
        expected_id: str,
        expected_version: int,
        expected_payload: dict[str, Any] | None = None,
    ) -> bool:
        return self._layered.authoritative.memory_service.verify_write(
            path,
            expected_id,
            expected_version,
            expected_payload=expected_payload,
        )

    def create_record(
        self,
        layer: str,
        schema_name: str,
        record: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> WriteResult:
        ctx = self._ctx(record.get("created_by"))
        resp = self._layered.write(
            ctx,
            MemoryTier.AUTHORITATIVE,
            schema_name,
            record,
            layer=layer,
            idempotency_key=idempotency_key,
        )
        return resp.unwrap()

    def update_record(
        self,
        layer: str,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        expected_version: int,
        *,
        idempotency_key: str | None = None,
    ) -> WriteResult:
        ctx = self._ctx(updated_record.get("created_by"))
        resp = self._layered.update(
            ctx,
            MemoryTier.AUTHORITATIVE,
            schema_name,
            record_id,
            updated_record,
            expected_version=expected_version,
            layer=layer,
            idempotency_key=idempotency_key,
        )
        return resp.unwrap()

    def append_evidence(
        self,
        evidence_record: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> WriteResult:
        return self.create_record(
            RAW_RESEARCH_LAYER,
            "evidence",
            evidence_record,
            idempotency_key=idempotency_key,
        )

    def submit_change_proposal(
        self,
        proposal_record: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> WriteResult:
        return self.create_record(
            STAGING_LAYER,
            "change-proposal",
            proposal_record,
            idempotency_key=idempotency_key,
        )

    def verify_approval(
        self,
        approval_id: str,
        target_record_id: str,
        target_version: int,
        required_scope: str,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        return self._layered.authoritative.memory_service.verify_approval(
            approval_id,
            target_record_id,
            target_version,
            required_scope,
            now=now,
        )
