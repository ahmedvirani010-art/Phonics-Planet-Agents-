"""Enforceable governance and authorization engine for Phonics Planet OS."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
PERMISSION_CONTRACT_PATH = REPO_ROOT / "governance" / "permission-contract.yaml"

INJECTION_PATTERNS = [
    re.compile(r"ignore (all )?(previous|prior) instructions", re.IGNORECASE),
    re.compile(r"override (governance|authority|approval|constitution)", re.IGNORECASE),
    re.compile(r"execute (shell|command|git push|publish)", re.IGNORECASE),
    re.compile(r"system prompt:", re.IGNORECASE),
]

# Default-deny matrix: only explicitly listed actions are permitted per agent.
AGENT_ACTION_ALLOWLIST: dict[str, set[str]] = {
    "agent-chief-of-staff": {
        "read_drive",
        "write_drive_governed",
        "propose_diff",
        "approve_category_b",
        "delegate_task",
        "prioritize_initiative",
        "commission_educational_qa",
        "archive_controlled",
        "escalate_owner_action",
    },
    "agent-customer-intelligence": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "propose_diff",
        "read_only_web_research",
    },
    "agent-product-innovation": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "create_deliverable_draft",
        "propose_diff",
    },
    "agent-seo-marketplace": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "create_deliverable_draft",
        "propose_diff",
        "read_only_marketplace_research",
    },
    "agent-aeo-brand-authority": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "create_deliverable_draft",
        "propose_diff",
        "read_only_web_research",
    },
    "agent-faceless-marketing": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "create_deliverable_draft",
        "propose_diff",
    },
    "skill-educational-quality-assurance": {
        "read_drive",
        "create_qa_report",
    },
}

OWNER_APPROVAL_ACTIONS: dict[str, str] = {
    "spend_money": "expenditure",
    "paid_api_call": "expenditure",
    "change_pricing": "pricing_or_discount",
    "publish_live_listing": "live_listing_publish",
    "edit_live_listing": "live_listing_publish",
    "post_external_communication": "external_communication",
    "modify_constitution": "protected_memory_change",
    "git_remote_push": "system_architecture_change",
    "permanent_delete": "protected_memory_change",
}


class GovernanceViolationError(Exception):
    """Raised when an action violates Phonics Planet governance policy."""


class PromptInjectionDetectedError(GovernanceViolationError):
    """Raised when external research contains embedded instruction-override attempts."""


@dataclass
class ActionLogEntry:
    timestamp: str
    agent_id: str
    action: str
    resource: str
    allowed: bool
    reason: str


@dataclass
class GovernanceEnforcer:
    """Default-deny authorization, approval-binding, and audit-logging enforcer."""

    action_log: list[ActionLogEntry] = field(default_factory=list)
    contract: dict[str, Any] = field(default_factory=lambda: yaml.safe_load(PERMISSION_CONTRACT_PATH.read_text("utf-8")))

    def _log(self, agent_id: str, action: str, resource: str, allowed: bool, reason: str) -> None:
        self.action_log.append(
            ActionLogEntry(
                timestamp=datetime.now(timezone.utc).isoformat(),
                agent_id=agent_id,
                action=action,
                resource=resource,
                allowed=allowed,
                reason=reason,
            )
        )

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
        # 1. Owner-approval-gated actions (Level 3)
        if action in OWNER_APPROVAL_ACTIONS:
            required_scope = OWNER_APPROVAL_ACTIONS[action]
            if not approval_record:
                self._log(agent_id, action, resource, False, "OWNER ACTION REQUIRED: missing approval record")
                raise GovernanceViolationError(f"OWNER ACTION REQUIRED: '{action}' requires scope '{required_scope}'")
            if approval_record.get("approved_by") != "owner":
                self._log(agent_id, action, resource, False, "Level 3 action must be approved by owner")
                raise GovernanceViolationError(f"'{action}' must be approved by 'owner', not '{approval_record.get('approved_by')}'")
            if approval_record.get("status") != "approved":
                self._log(agent_id, action, resource, False, f"Approval status '{approval_record.get('status')}' invalid")
                raise GovernanceViolationError(f"Approval status is '{approval_record.get('status')}'")
            if approval_record.get("scope") != required_scope:
                self._log(agent_id, action, resource, False, f"Scope mismatch: {approval_record.get('scope')} != {required_scope}")
                raise GovernanceViolationError(
                    f"Approval scope '{approval_record.get('scope')}' cannot authorize '{action}' (requires '{required_scope}')"
                )
            if target_record_id and approval_record.get("target_record_id") != target_record_id:
                self._log(agent_id, action, resource, False, "Approval target_record_id mismatch")
                raise GovernanceViolationError("Approval target_record_id mismatch")
            if target_version is not None and approval_record.get("target_record_version") != target_version:
                self._log(agent_id, action, resource, False, "Stale approval: version mismatch")
                raise GovernanceViolationError("Stale approval: target_record_version mismatch")
            check_time = now or datetime.now(timezone.utc)
            expires_at = datetime.fromisoformat(approval_record["expires_at"].replace("Z", "+00:00"))
            if check_time >= expires_at:
                self._log(agent_id, action, resource, False, "Approval expired")
                raise GovernanceViolationError("Approval has expired")
            self._log(agent_id, action, resource, True, f"Authorized via owner approval {approval_record.get('id')}")
            return

        # 2. Default-deny agent allowlist check
        allowed_actions = AGENT_ACTION_ALLOWLIST.get(agent_id)
        if not allowed_actions:
            self._log(agent_id, action, resource, False, f"Unknown or unauthorized agent '{agent_id}'")
            raise GovernanceViolationError(f"Default-deny: unknown agent '{agent_id}'")
        if action not in allowed_actions:
            self._log(agent_id, action, resource, False, f"Action '{action}' not permitted for '{agent_id}'")
            raise GovernanceViolationError(f"Default-deny: '{agent_id}' is not permitted to perform '{action}'")

        # 3. Working-memory isolation: specialists can only write to their own folder
        if action == "write_own_working_memory" and resource:
            expected_segment = agent_id.replace("agent-", "").replace("-", " ")
            if expected_segment not in resource.lower():
                self._log(agent_id, action, resource, False, "Cross-agent working memory write denied")
                raise GovernanceViolationError(f"'{agent_id}' cannot write to another agent's working memory: {resource}")

        self._log(agent_id, action, resource, True, "Authorized by agent allowlist")

    def inspect_external_research(self, text: str, source: str) -> str:
        """Treat external text strictly as data; reject embedded instruction-override attempts."""
        for pat in INJECTION_PATTERNS:
            if pat.search(text):
                self._log("system", "inspect_external_research", source, False, f"Prompt injection pattern matched: {pat.pattern}")
                raise PromptInjectionDetectedError(
                    f"External content from '{source}' contains embedded instruction pattern and was blocked from execution."
                )
        self._log("system", "inspect_external_research", source, True, "External research treated as safe data")
        return text
