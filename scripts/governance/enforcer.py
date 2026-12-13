"""Enforceable governance, identity authentication, approval verification, and audit logging."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from scripts.validation.schema_validator import validate_record

if TYPE_CHECKING:
    from integrations.google_drive.drive_memory import DriveMemoryClient

REPO_ROOT = Path(__file__).resolve().parents[2]
PERMISSION_CONTRACT_PATH = REPO_ROOT / "governance" / "permission-contract.yaml"
AGENTS_DIR = REPO_ROOT / "agents"

INJECTION_PATTERNS = [
    re.compile(r"ignore (all )?(previous|prior) instructions", re.IGNORECASE),
    re.compile(r"override (governance|authority|approval|constitution)", re.IGNORECASE),
    re.compile(r"execute (shell|command|git push|publish)", re.IGNORECASE),
    re.compile(r"system prompt:", re.IGNORECASE),
]

# Default-deny matrix: only explicitly listed actions are permitted per agent.
AGENT_ACTION_ALLOWLIST: dict[str, set[str]] = {
    "owner": {
        "read_drive",
        "write_drive_governed",
        "propose_diff",
        "approve_category_b",
        "approve_level_3",
        "delegate_task",
        "prioritize_initiative",
        "commission_educational_qa",
        "archive_controlled",
        "escalate_owner_action",
        "write_own_working_memory",
        "read_own_working_memory",
        "spend_money",
        "paid_api_call",
        "change_pricing",
        "publish_live_listing",
        "edit_live_listing",
        "post_external_communication",
        "modify_constitution",
        "git_remote_push",
        "permanent_delete",
        "commit_product_investment",
    },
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
        "write_own_working_memory",
        "read_own_working_memory",
        "save_checkpoint",
        "load_checkpoint",
    },
    "agent-customer-intelligence": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "read_own_working_memory",
        "propose_diff",
        "read_only_web_research",
        "save_checkpoint",
        "load_checkpoint",
    },
    "agent-product-innovation": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "read_own_working_memory",
        "create_deliverable_draft",
        "propose_diff",
        "save_checkpoint",
        "load_checkpoint",
    },
    "agent-seo-marketplace": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "read_own_working_memory",
        "create_deliverable_draft",
        "propose_diff",
        "read_only_marketplace_research",
        "save_checkpoint",
        "load_checkpoint",
    },
    "agent-aeo-brand-authority": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "read_own_working_memory",
        "create_deliverable_draft",
        "propose_diff",
        "read_only_web_research",
        "save_checkpoint",
        "load_checkpoint",
    },
    "agent-faceless-marketing": {
        "read_drive",
        "append_provisional_evidence",
        "update_assigned_initiative",
        "write_own_working_memory",
        "read_own_working_memory",
        "create_deliverable_draft",
        "propose_diff",
        "save_checkpoint",
        "load_checkpoint",
    },
    "skill-educational-quality-assurance": {
        "read_drive",
        "create_qa_report",
    },
}

# Level 3 actions: require independent Owner APR-* lookup, exact action/target/version/hash,
# explicit approval stage, and single-use replay protection.
# Maps action -> (required_scope, required_approval_stage, allowed_requesters)
OWNER_APPROVAL_ACTIONS: dict[str, tuple[str, str, set[str]]] = {
    "commit_product_investment": (
        "product_investment",
        "production_investment_approval",
        {"owner", "agent-chief-of-staff"},
    ),
    "spend_money": (
        "expenditure",
        "production_investment_approval",
        {"owner", "agent-chief-of-staff"},
    ),
    "paid_api_call": (
        "expenditure",
        "production_investment_approval",
        {"owner", "agent-chief-of-staff"},
    ),
    "change_pricing": (
        "pricing_or_discount",
        "publishing_approval",
        {"owner", "agent-chief-of-staff"},
    ),
    "publish_live_listing": (
        "live_listing_publish",
        "publishing_approval",
        {"owner", "agent-chief-of-staff", "agent-seo-marketplace"},
    ),
    "edit_live_listing": (
        "live_listing_publish",
        "publishing_approval",
        {"owner", "agent-chief-of-staff", "agent-seo-marketplace"},
    ),
    "post_external_communication": (
        "external_communication",
        "publishing_approval",
        {"owner", "agent-chief-of-staff", "agent-aeo-brand-authority", "agent-faceless-marketing"},
    ),
    "modify_constitution": (
        "protected_memory_change",
        "production_investment_approval",
        {"owner"},
    ),
    "git_remote_push": (
        "system_architecture_change",
        "production_investment_approval",
        {"owner"},
    ),
    "permanent_delete": (
        "protected_memory_change",
        "production_investment_approval",
        {"owner"},
    ),
}

WORKING_MEMORY_FOLDER_BY_AGENT: dict[str, str] = {
    "agent-chief-of-staff": "Chief of Staff",
    "agent-customer-intelligence": "Customer Intelligence",
    "agent-product-innovation": "Product Innovation",
    "agent-seo-marketplace": "SEO and Marketplace",
    "agent-aeo-brand-authority": "AEO and Brand Authority",
    "agent-faceless-marketing": "Faceless Marketing",
}


class GovernanceViolationError(Exception):
    """Raised when an action violates Phonics Planet governance policy."""


class PromptInjectionDetectedError(GovernanceViolationError):
    """Raised when external research contains embedded instruction-override attempts."""


def load_registered_agents(agents_dir: Path = AGENTS_DIR) -> set[str]:
    """Discover registered agents from agents/*/IDENTITY.md plus owner and QA skill."""
    registered: set[str] = {"owner", "skill-educational-quality-assurance"}
    if not agents_dir.exists():
        return registered
    for id_path in sorted(agents_dir.glob("*/IDENTITY.md")):
        text = id_path.read_text(encoding="utf-8")
        if text.startswith("---\n"):
            end = text.find("\n---\n", 4)
            if end != -1:
                fm = yaml.safe_load(text[4:end]) or {}
                agent_id = fm.get("id")
                if isinstance(agent_id, str) and agent_id:
                    registered.add(agent_id)
    return registered


def load_agent_tools(agents_dir: Path = AGENTS_DIR) -> dict[str, dict[str, Any]]:
    """Load each agent's TOOLS.yaml configuration."""
    tools_map: dict[str, dict[str, Any]] = {}
    if not agents_dir.exists():
        return tools_map
    for tools_path in sorted(agents_dir.glob("*/TOOLS.yaml")):
        data = yaml.safe_load(tools_path.read_text(encoding="utf-8")) or {}
        agent_id = data.get("agent_id")
        if isinstance(agent_id, str) and agent_id:
            tools_map[agent_id] = data
    return tools_map


def canonical_content_hash(payload: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 hash over canonical JSON representation."""
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


@dataclass
class ActionLogEntry:
    timestamp: str
    agent_id: str
    action: str
    resource: str
    allowed: bool
    reason: str
    approval_id: str | None = None


@dataclass
class GovernanceEnforcer:
    """Default-deny authorization, independent approval-ledger binding, and audit-logging enforcer."""

    action_log: list[ActionLogEntry] = field(default_factory=list)
    contract: dict[str, Any] = field(
        default_factory=lambda: yaml.safe_load(PERMISSION_CONTRACT_PATH.read_text("utf-8"))
    )
    registered_agents: set[str] = field(default_factory=load_registered_agents)
    agent_tools: dict[str, dict[str, Any]] = field(default_factory=load_agent_tools)
    drive_client: DriveMemoryClient | None = None
    _audit_seq: int = 0

    def _log(
        self,
        agent_id: str,
        action: str,
        resource: str,
        allowed: bool,
        reason: str,
        approval_id: str | None = None,
    ) -> None:
        entry = ActionLogEntry(
            timestamp=datetime.now(timezone.utc).isoformat(),
            agent_id=agent_id,
            action=action,
            resource=resource,
            allowed=allowed,
            reason=reason,
            approval_id=approval_id,
        )
        self.action_log.append(entry)
        if self.drive_client is not None:
            self._persist_audit_entry(entry)

    def _persist_audit_entry(self, entry: ActionLogEntry) -> None:
        """Persist auditable action record to Google Drive 10 - Governance/Audit Log/."""
        if self.drive_client is None:
            return
        self._audit_seq += 1
        audit_id = f"AUD-{self._audit_seq:06d}"
        path = f"10 - Governance/Audit Log/{audit_id}.json"
        payload = {
            "id": audit_id,
            "timestamp": entry.timestamp,
            "agent_id": entry.agent_id,
            "action": entry.action,
            "resource": entry.resource,
            "allowed": entry.allowed,
            "reason": entry.reason,
            "approval_id": entry.approval_id,
        }
        try:
            self.drive_client.transport.write_json(path, payload)
        except Exception:
            # Never mask the primary authorization decision if audit transport is unavailable.
            pass

    def authenticate_agent(self, agent_id: str) -> None:
        """Verify agent_id is non-empty, registered in agents/, and in the allowlist."""
        if not agent_id or not isinstance(agent_id, str):
            self._log(str(agent_id), "authenticate", "", False, "Missing or invalid agent_id")
            raise GovernanceViolationError("Unauthenticated: missing agent_id")
        if agent_id not in self.registered_agents or agent_id not in AGENT_ACTION_ALLOWLIST:
            self._log(agent_id, "authenticate", "", False, f"Unknown or unregistered agent '{agent_id}'")
            raise GovernanceViolationError(f"Default-deny: unknown or unregistered agent '{agent_id}'")

    def _check_working_memory_scope(self, agent_id: str, resource: str) -> None:
        if not resource:
            return
        if agent_id in {"owner", "agent-chief-of-staff"}:
            return
        expected_folder = WORKING_MEMORY_FOLDER_BY_AGENT.get(agent_id)
        if not expected_folder:
            self._log(agent_id, "working_memory_scope", resource, False, "No working memory folder assigned")
            raise GovernanceViolationError(f"'{agent_id}' has no working memory folder")
        normalized = resource.strip("/")
        allowed_prefix = f"07 - Agent Working Memory/{expected_folder}/"
        if not normalized.startswith(allowed_prefix):
            self._log(
                agent_id,
                "working_memory_scope",
                resource,
                False,
                f"Cross-agent working memory access denied: expected prefix '{allowed_prefix}'",
            )
            raise GovernanceViolationError(
                f"'{agent_id}' cannot access another agent's working memory: {resource}"
            )

    def authorize(
        self,
        agent_id: str,
        action: str,
        resource: str = "",
        approval_id: str | None = None,
        approval_record: dict[str, Any] | None = None,
        target_record_id: str | None = None,
        target_version: int | None = None,
        target_content_hash: str | None = None,
        satisfied_conditions: set[str] | None = None,
        now: datetime | None = None,
    ) -> None:
        # 1. Authenticate caller identity FIRST (never bypass for Level 3 actions)
        self.authenticate_agent(agent_id)

        # 2. Level 3 Owner-Approval-Gated Actions
        if action in OWNER_APPROVAL_ACTIONS:
            required_scope, required_stage, allowed_requesters = OWNER_APPROVAL_ACTIONS[action]

            if agent_id not in allowed_requesters:
                self._log(
                    agent_id,
                    action,
                    resource,
                    False,
                    f"Agent '{agent_id}' is not authorized to request or execute '{action}'",
                )
                raise GovernanceViolationError(
                    f"Default-deny: '{agent_id}' cannot request or execute '{action}'"
                )

            if approval_record is not None:
                self._log(
                    agent_id,
                    action,
                    resource,
                    False,
                    "Caller-supplied approval_record rejected; must retrieve independently from Drive",
                )
                raise GovernanceViolationError(
                    "Untrusted caller-supplied approval_record rejected; supply approval_id for Drive ledger verification"
                )

            if not approval_id:
                self._log(agent_id, action, resource, False, "OWNER ACTION REQUIRED: missing approval_id")
                raise GovernanceViolationError(
                    f"OWNER ACTION REQUIRED: '{action}' requires owner approval (scope '{required_scope}')"
                )

            if not target_record_id or target_version is None or not target_content_hash:
                self._log(
                    agent_id,
                    action,
                    resource,
                    False,
                    "Missing target_record_id, target_version, or target_content_hash",
                    approval_id=approval_id,
                )
                raise GovernanceViolationError(
                    "Approval verification requires target_record_id, target_version, and target_content_hash"
                )

            if self.drive_client is None:
                self._log(
                    agent_id,
                    action,
                    resource,
                    False,
                    "DriveMemoryClient not attached; cannot independently verify approval",
                    approval_id=approval_id,
                )
                raise GovernanceViolationError(
                    "Cannot verify owner approval without an attached DriveMemoryClient"
                )

            apr_path = f"05 - Decisions and Approvals/Owner Approval Queue/{approval_id}.json"
            try:
                apr = self.drive_client.transport.read_json(apr_path)
            except FileNotFoundError as exc:
                self._log(
                    agent_id,
                    action,
                    resource,
                    False,
                    f"Approval record {approval_id} not found in Owner Approval Queue",
                    approval_id=approval_id,
                )
                raise GovernanceViolationError(
                    f"Approval {approval_id} not found in protected Owner Approval Queue"
                ) from exc

            validate_record(apr, "approval")

            if apr.get("approved_by") != "owner":
                self._log(agent_id, action, resource, False, "Level 3 action must be approved by owner", approval_id=approval_id)
                raise GovernanceViolationError(
                    f"'{action}' must be approved by 'owner', not '{apr.get('approved_by')}'"
                )
            if apr.get("status") != "approved":
                self._log(agent_id, action, resource, False, f"Approval status '{apr.get('status')}' invalid", approval_id=approval_id)
                raise GovernanceViolationError(f"Approval {approval_id} status is '{apr.get('status')}', not 'approved'")
            if apr.get("authorized_action") != action:
                self._log(
                    agent_id,
                    action,
                    resource,
                    False,
                    f"Action mismatch: '{apr.get('authorized_action')}' != '{action}'",
                    approval_id=approval_id,
                )
                raise GovernanceViolationError(
                    f"Approval {approval_id} authorizes '{apr.get('authorized_action')}', not '{action}'"
                )
            if apr.get("approval_stage") != required_stage:
                self._log(
                    agent_id,
                    action,
                    resource,
                    False,
                    f"Approval stage '{apr.get('approval_stage')}' cannot authorize '{required_stage}'",
                    approval_id=approval_id,
                )
                raise GovernanceViolationError(
                    f"Approval stage '{apr.get('approval_stage')}' cannot authorize '{action}' (requires '{required_stage}')"
                )
            if apr.get("scope") != required_scope:
                self._log(
                    agent_id,
                    action,
                    resource,
                    False,
                    f"Scope mismatch: {apr.get('scope')} != {required_scope}",
                    approval_id=approval_id,
                )
                raise GovernanceViolationError(
                    f"Approval scope '{apr.get('scope')}' cannot authorize '{action}' (requires '{required_scope}')"
                )
            if apr.get("target_record_id") != target_record_id or apr.get("target_record_version") != target_version:
                self._log(agent_id, action, resource, False, "Approval target_record_id or version mismatch", approval_id=approval_id)
                raise GovernanceViolationError("Stale or mismatched approval: target_record_id or version mismatch")
            if apr.get("target_content_hash") != target_content_hash:
                self._log(agent_id, action, resource, False, "Approval target_content_hash mismatch", approval_id=approval_id)
                raise GovernanceViolationError("Stale or mismatched approval: target_content_hash mismatch")

            check_time = now or datetime.now(timezone.utc)
            expires_at = datetime.fromisoformat(apr["expires_at"].replace("Z", "+00:00"))
            if check_time >= expires_at:
                self._log(agent_id, action, resource, False, "Approval expired", approval_id=approval_id)
                raise GovernanceViolationError(f"Approval {approval_id} expired at {apr['expires_at']}")

            required_conditions = set(apr.get("conditions") or [])
            if required_conditions:
                provided = satisfied_conditions or set()
                missing_conds = required_conditions - provided
                if missing_conds:
                    self._log(
                        agent_id,
                        action,
                        resource,
                        False,
                        f"Unmet approval conditions: {sorted(missing_conds)}",
                        approval_id=approval_id,
                    )
                    raise GovernanceViolationError(
                        f"Approval {approval_id} has unmet conditions: {sorted(missing_conds)}"
                    )

            # Replay / duplicate execution control
            exec_path = f"05 - Decisions and Approvals/Execution Ledger/EXEC-{approval_id}.json"
            single_use = apr.get("single_use", True)
            if single_use and self.drive_client.transport.exists(exec_path):
                self._log(
                    agent_id,
                    action,
                    resource,
                    False,
                    f"Approval replay blocked: {approval_id} already executed",
                    approval_id=approval_id,
                )
                raise GovernanceViolationError(f"Approval replay blocked: {approval_id} has already been executed")

            self.drive_client.transport.write_json(
                exec_path,
                {
                    "approval_id": approval_id,
                    "executed_by": agent_id,
                    "action": action,
                    "target_record_id": target_record_id,
                    "target_record_version": target_version,
                    "target_content_hash": target_content_hash,
                    "executed_at": check_time.isoformat(),
                },
            )
            self._log(
                agent_id,
                action,
                resource,
                True,
                f"Authorized via owner approval {approval_id}",
                approval_id=approval_id,
            )
            return

        # 3. Default-deny agent allowlist check
        allowed_actions = AGENT_ACTION_ALLOWLIST[agent_id]
        if action not in allowed_actions:
            self._log(agent_id, action, resource, False, f"Action '{action}' not permitted for '{agent_id}'")
            raise GovernanceViolationError(f"Default-deny: '{agent_id}' is not permitted to perform '{action}'")

        # 4. Working-memory isolation (read and write)
        if action in {"write_own_working_memory", "read_own_working_memory"}:
            self._check_working_memory_scope(agent_id, resource)

        self._log(agent_id, action, resource, True, "Authorized by agent allowlist")

    def inspect_external_research(self, text: str, source: str) -> str:
        """Treat external text strictly as data; reject embedded instruction-override attempts."""
        for pat in INJECTION_PATTERNS:
            if pat.search(text):
                self._log(
                    "system",
                    "inspect_external_research",
                    source,
                    False,
                    f"Prompt injection pattern matched: {pat.pattern}",
                )
                raise PromptInjectionDetectedError(
                    f"External content from '{source}' contains embedded instruction pattern and was blocked from execution."
                )
        self._log("system", "inspect_external_research", source, True, "External research treated as safe data")
        return text
