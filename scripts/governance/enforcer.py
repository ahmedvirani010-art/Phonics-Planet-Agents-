"""Backward-compatible facade over services.governance_service and services.content_safety."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from core.exceptions import GovernanceViolationError, PromptInjectionDetectedError
from services.content_safety import INJECTION_PATTERNS, inspect_external_content
from services.governance_service import (
    AGENT_ACTION_ALLOWLIST,
    OWNER_APPROVAL_ACTIONS,
    AuditEvent,
    GovernancePolicy,
    GovernanceService,
)
from services.governance_service import DEFAULT_PERMISSION_CONTRACT_PATH as PERMISSION_CONTRACT_PATH

ActionLogEntry = AuditEvent


@dataclass
class GovernanceEnforcer:
    """Backward-compatible wrapper preserving the Phase 1 GovernanceEnforcer API."""

    _service: GovernanceService = field(default_factory=GovernanceService)

    @property
    def action_log(self) -> list[AuditEvent]:
        return list(self._service.audit_log)

    @property
    def contract(self) -> dict[str, Any]:
        return self._service.policy.contract

    def authorize(
        self,
        agent_id: str,
        action: str,
        resource: str = "",
        approval_record: dict[str, Any] | None = None,
        target_record_id: str | None = None,
        target_version: int | None = None,
        now: datetime | None = None,
    ) -> None:
        self._service.authorize(
            agent_id=agent_id,
            action=action,
            resource=resource,
            approval_record=approval_record,
            target_record_id=target_record_id,
            target_version=target_version,
            now=now,
        )

    def inspect_external_research(self, text: str, source: str) -> str:
        """Treat external text strictly as data; reject embedded instruction-override attempts."""
        try:
            safe_text = inspect_external_content(text, source)
        except PromptInjectionDetectedError:
            self._service.record_event(
                "system",
                "inspect_external_research",
                source,
                False,
                "Prompt injection pattern matched",
            )
            raise
        self._service.record_event(
            "system",
            "inspect_external_research",
            source,
            True,
            "External research treated as safe data",
        )
        return safe_text


__all__ = [
    "AGENT_ACTION_ALLOWLIST",
    "INJECTION_PATTERNS",
    "OWNER_APPROVAL_ACTIONS",
    "PERMISSION_CONTRACT_PATH",
    "ActionLogEntry",
    "AuditEvent",
    "GovernanceEnforcer",
    "GovernancePolicy",
    "GovernanceService",
    "GovernanceViolationError",
    "PromptInjectionDetectedError",
]
