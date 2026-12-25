"""Centralized default-deny governance policy and authorization engine."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from core.config import REPO_ROOT
from core.exceptions import (
    GovernanceViolationError,
    PromptInjectionDetectedError,
)
from core.write_policy import CHECKPOINTS, WORKING_MEMORY, within
from services.content_safety import inspect_external_content

DEFAULT_PERMISSION_CONTRACT_PATH = REPO_ROOT / "governance" / "permission-contract.yaml"

# Default-deny matrix: only explicitly listed actions are permitted per agent.
AGENT_ACTION_ALLOWLIST: dict[str, frozenset[str]] = {
    "agent-chief-of-staff": frozenset(
        {
            "read_drive",
            "write_drive_governed",
            "propose_diff",
            "approve_category_b",
            "delegate_task",
            "prioritize_initiative",
            "commission_educational_qa",
            "archive_controlled",
            "escalate_owner_action",
            "record_observation",
        }
    ),
    "agent-customer-intelligence": frozenset(
        {
            "read_drive",
            "append_provisional_evidence",
            "update_assigned_initiative",
            "write_own_working_memory",
            "propose_diff",
            "read_only_web_research",
            "record_observation",
        }
    ),
    "agent-product-innovation": frozenset(
        {
            "read_drive",
            "append_provisional_evidence",
            "update_assigned_initiative",
            "write_own_working_memory",
            "create_deliverable_draft",
            "propose_diff",
            "record_observation",
        }
    ),
    "agent-seo-marketplace": frozenset(
        {
            "read_drive",
            "append_provisional_evidence",
            "update_assigned_initiative",
            "write_own_working_memory",
            "create_deliverable_draft",
            "propose_diff",
            "read_only_marketplace_research",
            "record_observation",
        }
    ),
    "agent-aeo-brand-authority": frozenset(
        {
            "read_drive",
            "append_provisional_evidence",
            "update_assigned_initiative",
            "write_own_working_memory",
            "create_deliverable_draft",
            "propose_diff",
            "read_only_web_research",
            "record_observation",
        }
    ),
    "agent-faceless-marketing": frozenset(
        {
            "read_drive",
            "append_provisional_evidence",
            "update_assigned_initiative",
            "write_own_working_memory",
            "create_deliverable_draft",
            "propose_diff",
            "record_observation",
        }
    ),
    "skill-educational-quality-assurance": frozenset(
        {
            "read_drive",
            "create_qa_report",
            "record_observation",
        }
    ),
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
    "approve_observation_promotion_l3": "observation_promotion",
    "approve_memory_rollout": "memory_rollout",
}

AGENT_WORKING_MEMORY_FOLDERS: dict[str, str] = {
    "agent-customer-intelligence": "07 - Agent Working Memory/Customer Intelligence/",
    "agent-product-innovation": "07 - Agent Working Memory/Product Innovation/",
    "agent-seo-marketplace": "07 - Agent Working Memory/SEO and Marketplace/",
    "agent-aeo-brand-authority": "07 - Agent Working Memory/AEO and Brand Authority/",
    "agent-faceless-marketing": "07 - Agent Working Memory/Faceless Marketing/",
}

PROTECTED_DRIVE_LAYERS: frozenset[str] = frozenset(
    {
        "01 - Business Constitution",
        "99 - Archive",
    }
)

WRITE_ACTIONS: frozenset[str] = frozenset(
    {
        "write_drive_governed",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "create_deliverable_draft",
        "create_qa_report",
    }
)


# Contract verb -> (write action, subfolder it applies to). Verbs that grant no write are absent.
CONTRACT_WRITE_VERBS: dict[str, tuple[str, str]] = {
    "append": ("append_provisional_evidence", ""),
    "append_evidence": ("append_provisional_evidence", ""),
    "append_provisional": ("append_provisional_evidence", ""),
    "update_assigned_initiative": ("update_assigned_initiative", ""),
    "create_update_assigned_drafts": ("create_deliverable_draft", ""),
    "record_observation": ("record_observation", ""),
    "read_write_own_folder": ("write_own_working_memory", ""),
    "create_proposal": ("propose_diff", ""),
    "submit_proposal": ("propose_diff", "Proposals"),
    "submit_merge_proposal": ("propose_diff", "Knowledge Graph/Merge Proposals"),
    "create_qa_report": ("create_qa_report", ""),
}
# These add new records. They never change an existing one.
APPEND_ONLY_ACTIONS: frozenset[str] = frozenset(
    {"append_provisional_evidence", "record_observation"}
)
# Built only through governed services, never by a provisional append.
CURATED_FOLDERS: tuple[str, ...] = (
    "02 - Shared Business Knowledge/Knowledge Graph",
    "02 - Shared Business Knowledge/Compiled Wiki",
)
QA_SKILL_ID = "skill-educational-quality-assurance"


@dataclass(frozen=True)
class AuditEvent:
    """Immutable authorization audit decision record."""

    timestamp: str
    agent_id: str
    action: str
    resource: str
    allowed: bool
    reason: str


@dataclass(frozen=True)
class GovernancePolicy:
    """Loaded authorization policy backed by governance/permission-contract.yaml."""

    contract: dict[str, Any]
    agent_allowlist: dict[str, frozenset[str]] = None  # type: ignore[assignment]
    owner_approval_actions: dict[str, str] = None  # type: ignore[assignment]
    working_memory_folders: dict[str, str] = None  # type: ignore[assignment]
    protected_layers: frozenset[str] = PROTECTED_DRIVE_LAYERS

    def __post_init__(self) -> None:
        if self.agent_allowlist is None:
            object.__setattr__(self, "agent_allowlist", AGENT_ACTION_ALLOWLIST)
        if self.owner_approval_actions is None:
            object.__setattr__(self, "owner_approval_actions", OWNER_APPROVAL_ACTIONS)
        if self.working_memory_folders is None:
            object.__setattr__(self, "working_memory_folders", AGENT_WORKING_MEMORY_FOLDERS)

    @classmethod
    def from_yaml(cls, path: Path = DEFAULT_PERMISSION_CONTRACT_PATH) -> GovernancePolicy:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or "drive_layers" not in raw:
            raise GovernanceViolationError(f"Invalid permission contract at {path}")
        return cls(contract=raw)

    def is_known_agent(self, agent_id: str) -> bool:
        return agent_id in self.agent_allowlist

    def is_protected_resource(self, resource: str) -> bool:
        normalized = resource.strip().lstrip("/")
        return any(
            normalized == layer or normalized.startswith(f"{layer}/")
            for layer in self.protected_layers
        )


class GovernanceService:
    """Default-deny authorization, approval-binding, and immutable audit-logging service."""

    def __init__(
        self,
        policy: GovernancePolicy | None = None,
        audit_sink: Callable[[AuditEvent], None] | None = None,
    ) -> None:
        self.policy = policy or GovernancePolicy.from_yaml()
        self._audit_sink = audit_sink
        self._audit_events: list[AuditEvent] = []

    @property
    def audit_log(self) -> tuple[AuditEvent, ...]:
        """Immutable snapshot of recorded audit decisions."""
        return tuple(self._audit_events)

    def record_event(
        self,
        agent_id: str,
        action: str,
        resource: str,
        allowed: bool,
        reason: str,
    ) -> AuditEvent:
        """Record an immutable audit decision; fail safely if audit recording fails."""
        event = AuditEvent(
            timestamp=datetime.now(UTC).isoformat(),
            agent_id=agent_id,
            action=action,
            resource=resource,
            allowed=allowed,
            reason=reason,
        )
        if self._audit_sink is not None:
            try:
                self._audit_sink(event)
            except Exception as exc:
                raise GovernanceViolationError(
                    f"Fail-safe abort: failed to record authorization decision: {exc}"
                ) from exc
        self._audit_events.append(event)
        return event

    def inspect_external_research(self, text: str, source: str) -> str:
        """Inspect external text as data only, auditing both allow and block outcomes."""
        try:
            safe_text = inspect_external_content(text, source)
        except PromptInjectionDetectedError:
            self.record_event(
                "system",
                "inspect_external_research",
                source,
                False,
                "Prompt injection pattern matched",
            )
            raise
        self.record_event(
            "system",
            "inspect_external_research",
            source,
            True,
            "External research treated as safe data",
        )
        return safe_text

    def authorize_write(
        self, agent_id: str, action: str, resource: str, *, update: bool = False
    ) -> AuditEvent:
        """Authorize a memory write: the action must be allowed and permit that folder."""
        event = self.authorize(agent_id, action, resource)
        allowed = not (update and action in APPEND_ONLY_ACTIONS) and self._may_write(
            agent_id, action, resource
        )
        if agent_id == "agent-chief-of-staff" or allowed:
            return event
        self.record_event(
            agent_id, action, resource, False, "Permission contract forbids this write"
        )
        raise GovernanceViolationError(
            f"'{agent_id}' may not '{action}' into '{resource}' (permission-contract.yaml)"
        )

    def _may_write(self, agent_id: str, action: str, resource: str) -> bool:
        path = resource.strip().strip("/")
        if "\\" in path or any(part.strip() in {"", ".", ".."} for part in path.split("/")):
            return False
        role = "qa_skill" if agent_id == QA_SKILL_ID else "specialists"
        for layer, roles in self.policy.contract["drive_layers"].items():
            for verb in roles.get(role, ()):
                granted, subfolder = CONTRACT_WRITE_VERBS.get(verb, ("", ""))
                if granted != action:
                    continue
                folder = f"{layer}/{subfolder}" if subfolder else layer
                if action == "write_own_working_memory":
                    folder = self.policy.working_memory_folders.get(agent_id, "").rstrip("/")
                curated = action == "append_provisional_evidence" and any(
                    within(path, c) for c in CURATED_FOLDERS
                )
                if folder and within(path, folder) and not curated:
                    return True
        return False

    def may_read(self, agent_id: str, resource: str) -> bool:
        """Whether the permission contract lets this agent read that folder."""
        path = resource.strip().strip("/")
        if "\\" in path or any(part.strip() in {"", ".", ".."} for part in path.split("/")):
            return False
        if agent_id == "owner":
            return True
        if not self.policy.is_known_agent(agent_id):
            return False
        roles = self.policy.contract["drive_layers"].get(path.split("/", 1)[0])
        if roles is None:
            return False
        if agent_id == QA_SKILL_ID:
            # The contract lists only two layers for QA, but QA must also read the index and
            # its sources. Until the owner settles that, only working memory is closed to it.
            return not within(path, WORKING_MEMORY)
        role = "chief_of_staff" if agent_id == "agent-chief-of-staff" else "specialists"
        verbs = roles.get(role, ())
        if "read" in verbs:
            return True
        # Checkpoints are shared: agents hold ``load_checkpoint``, and clearance still applies.
        own_folder = self.policy.working_memory_folders.get(agent_id, "").rstrip("/")
        return "read_write_own_folder" in verbs and (
            within(path, CHECKPOINTS) or (bool(own_folder) and within(path, own_folder))
        )

    def authorize(
        self,
        agent_id: str,
        action: str,
        resource: str = "",
    ) -> AuditEvent:
        """Execute the mandatory authorization sequence; raises GovernanceViolationError on denial."""
        # 1. Identify agent (unknown agents are ALWAYS denied, even on Level 3 actions)
        if not self.policy.is_known_agent(agent_id):
            self.record_event(
                agent_id, action, resource, False, f"Unknown or unauthorized agent '{agent_id}'"
            )
            raise GovernanceViolationError(f"Default-deny: unknown agent '{agent_id}'")

        # 2. Check owner-approval-gated actions (Level 3)
        if action in self.policy.owner_approval_actions:
            reason = (
                f"OWNER ACTION REQUIRED: '{action}' runs only through "
                "GovernanceEnforcer.reserve_execution, which reads the approval from Drive"
            )
            self.record_event(agent_id, action, resource, False, reason)
            raise GovernanceViolationError(reason)

        # 3. Default-deny agent action allowlist check
        allowed_actions = self.policy.agent_allowlist[agent_id]
        if action not in allowed_actions:
            self.record_event(
                agent_id, action, resource, False, f"Action '{action}' not permitted for '{agent_id}'"
            )
            raise GovernanceViolationError(
                f"Default-deny: '{agent_id}' is not permitted to perform '{action}'"
            )

        # Folder limits on reads
        if action == "read_drive" and resource and not self.may_read(agent_id, resource):
            self.record_event(
                agent_id, action, resource, False, "Permission contract forbids this read"
            )
            raise GovernanceViolationError(
                f"'{agent_id}' may not read '{resource}' (permission-contract.yaml)"
            )

        # 4. Protected Drive layer restriction for non-owner-approved write actions
        if action in WRITE_ACTIONS and resource and self.policy.is_protected_resource(resource):
            self.record_event(
                agent_id,
                action,
                resource,
                False,
                f"Direct write to protected Drive layer denied: {resource}",
            )
            raise GovernanceViolationError(
                f"Protected Drive layer write denied for '{agent_id}' on '{resource}'"
            )

        # 5. Working-memory isolation: specialists can only write to their own folder
        if action == "write_own_working_memory" and resource:
            expected_prefix = self.policy.working_memory_folders.get(agent_id)
            normalized = resource.strip().lstrip("/")
            if not expected_prefix or not normalized.startswith(expected_prefix):
                self.record_event(
                    agent_id, action, resource, False, "Cross-agent working memory write denied"
                )
                raise GovernanceViolationError(
                    f"'{agent_id}' cannot write to another agent's working memory: {resource}"
                )

        return self.record_event(agent_id, action, resource, True, "Authorized by agent allowlist")
