"""Enforceable governance and authorization engine for Phonics Planet OS."""

from __future__ import annotations

import hashlib
import json
import posixpath
import re
import threading
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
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

ALWAYS_READ_ONLY_LAYERS = {"01 - Business Constitution", "99 - Archive"}
COS_ONLY_WRITE_LAYERS = {"05 - Decisions and Approvals", "10 - Governance"}


class GovernanceViolationError(Exception):
    """Raised when an action violates Phonics Planet governance policy."""


class PromptInjectionDetectedError(GovernanceViolationError):
    """Raised when external research contains embedded instruction-override attempts."""


def canonical_json_digest(payload: dict[str, Any]) -> str:
    """Return a deterministic SHA-256 digest of a JSON-serializable record."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def normalize_drive_path(path: str) -> str:
    """Normalize a Drive path and reject traversal, absolute paths, or control characters."""
    if not path or not isinstance(path, str):
        raise GovernanceViolationError("Drive path must be a non-empty string")
    if "\x00" in path or "\\" in path:
        raise GovernanceViolationError(f"Illegal characters in Drive path: {path!r}")
    if path.startswith("/"):
        raise GovernanceViolationError(f"Absolute Drive paths are prohibited: {path!r}")
    parts = path.split("/")
    if any(part in ("..", ".") or part == "" for part in parts):
        raise GovernanceViolationError(f"Path traversal or empty segment denied: {path!r}")
    normalized = posixpath.normpath(path)
    if normalized.startswith(("..", "/")):
        raise GovernanceViolationError(f"Normalized path escapes Drive root: {path!r}")
    return normalized


@dataclass
class ActionLogEntry:
    timestamp: str
    agent_id: str
    action: str
    resource: str
    allowed: bool
    reason: str


@dataclass
class ApprovalCheckResult:
    """Read-only approval verification finding (never executes or consumes an approval)."""

    decision: str  # AUTHORIZED | DENIED | OWNER ACTION REQUIRED | RECONCILIATION REQUIRED
    actor: str
    action: str
    reason: str
    approval_id: str | None = None
    target_record_id: str | None = None
    target_version: int | None = None
    content_hash: str | None = None
    destination: str | None = None
    remaining_uses: int | None = None
    execution_key: str | None = None


@dataclass
class GovernanceEnforcer:
    """Default-deny authorization, approval-binding, consumption-tracking, and audit-logging enforcer."""

    action_log: list[ActionLogEntry] = field(default_factory=list)
    contract: dict[str, Any] = field(default_factory=lambda: yaml.safe_load(PERMISSION_CONTRACT_PATH.read_text("utf-8")))
    consumption_ledger: dict[str, dict[str, Any]] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def _log(self, agent_id: str, action: str, resource: str, allowed: bool, reason: str) -> None:
        self.action_log.append(
            ActionLogEntry(
                timestamp=datetime.now(UTC).isoformat(),
                agent_id=agent_id,
                action=action,
                resource=resource,
                allowed=allowed,
                reason=reason,
            )
        )

    def _check_registered_actor(self, agent_id: str, action: str, resource: str) -> set[str]:
        allowed_actions = AGENT_ACTION_ALLOWLIST.get(agent_id)
        if not allowed_actions:
            self._log(agent_id, action, resource, False, f"Unknown or unauthorized agent '{agent_id}'")
            raise GovernanceViolationError(f"Default-deny: unknown agent '{agent_id}'")
        return allowed_actions

    def check_approval(
        self,
        agent_id: str,
        action: str,
        resource: str = "",
        approval_record: dict[str, Any] | None = None,
        target_record_id: str | None = None,
        target_version: int | None = None,
        content_hash: str | None = None,
        destination: str | None = None,
        execution_key: str | None = None,
        max_uses: int = 1,
        now: datetime | None = None,
        drive_client: Any | None = None,
        approval_id: str | None = None,
    ) -> ApprovalCheckResult:
        """Read-only approval verification (REM-002). Never consumes or executes the action."""
        if agent_id not in AGENT_ACTION_ALLOWLIST:
            reason = f"Default-deny: unknown agent '{agent_id}'"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=approval_id,
                target_record_id=target_record_id,
                target_version=target_version,
                content_hash=content_hash,
                destination=destination,
                execution_key=execution_key,
            )

        required_scope = OWNER_APPROVAL_ACTIONS.get(action)
        if not required_scope:
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=f"Action '{action}' is not a Level 3 approval-gated action",
                execution_key=execution_key,
            )

        # Prefer protected Drive ledger retrieval over caller-supplied record
        rec = approval_record
        if drive_client is not None:
            lookup_id = approval_id or (approval_record.get("id") if approval_record else None)
            if not lookup_id:
                reason = f"OWNER ACTION REQUIRED: '{action}' requires scope '{required_scope}'"
                self._log(agent_id, action, resource, False, reason)
                return ApprovalCheckResult(
                    decision="OWNER ACTION REQUIRED",
                    actor=agent_id,
                    action=action,
                    reason=reason,
                    execution_key=execution_key,
                )
            try:
                rec = drive_client.get_record("05 - Decisions and Approvals/Owner Approval Queue", lookup_id)
            except (FileNotFoundError, KeyError, OSError, GovernanceViolationError, ValueError, RuntimeError) as exc:
                reason = f"Protected approval ledger lookup failed for {lookup_id}: {exc}"
                self._log(agent_id, action, resource, False, reason)
                return ApprovalCheckResult(
                    decision="DENIED",
                    actor=agent_id,
                    action=action,
                    reason=reason,
                    approval_id=lookup_id,
                    execution_key=execution_key,
                )

        if not rec:
            reason = f"OWNER ACTION REQUIRED: '{action}' requires scope '{required_scope}'"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="OWNER ACTION REQUIRED",
                actor=agent_id,
                action=action,
                reason=reason,
                execution_key=execution_key,
            )

        apr_id = rec.get("id")
        if rec.get("approved_by") != "owner":
            reason = f"'{action}' must be approved by 'owner', not '{rec.get('approved_by')}'"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=apr_id,
                execution_key=execution_key,
            )
        if rec.get("status") != "approved":
            reason = f"Approval status is '{rec.get('status')}'"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=apr_id,
                execution_key=execution_key,
            )
        if rec.get("approval_status") in {"rejected", "revoked", "superseded", "pending"}:
            reason = f"Approval envelope status '{rec.get('approval_status')}' blocks execution"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=apr_id,
                execution_key=execution_key,
            )
        if rec.get("scope") != required_scope:
            reason = f"Approval scope '{rec.get('scope')}' cannot authorize '{action}' (requires '{required_scope}')"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=apr_id,
                execution_key=execution_key,
            )
        if target_record_id and rec.get("target_record_id") != target_record_id:
            reason = "Approval target_record_id mismatch"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=apr_id,
                target_record_id=target_record_id,
                execution_key=execution_key,
            )
        if target_version is not None and rec.get("target_record_version") != target_version:
            reason = "Stale approval: target_record_version mismatch"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=apr_id,
                target_record_id=target_record_id,
                target_version=target_version,
                execution_key=execution_key,
            )
        bound_hash = rec.get("content_hash")
        if bound_hash and content_hash != bound_hash:
            reason = "Approval content_hash mismatch or missing"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=apr_id,
                content_hash=content_hash,
                execution_key=execution_key,
            )
        bound_dest = rec.get("destination")
        if bound_dest and destination != bound_dest:
            reason = f"Approval destination mismatch: expected '{bound_dest}', got '{destination}'"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=apr_id,
                destination=destination,
                execution_key=execution_key,
            )

        check_time = now or datetime.now(UTC)
        expires_at = datetime.fromisoformat(rec["expires_at"])
        if check_time >= expires_at:
            reason = "Approval has expired"
            self._log(agent_id, action, resource, False, reason)
            return ApprovalCheckResult(
                decision="DENIED",
                actor=agent_id,
                action=action,
                reason=reason,
                approval_id=apr_id,
                execution_key=execution_key,
            )

        # Check consumption ledger keyed by (approval_id, action) independent of caller request key
        ledger_key = f"{apr_id}:{action}"
        entry = self.consumption_ledger.get(ledger_key)
        effective_max = int(rec.get("max_uses", max_uses))
        consumed = 0
        if entry:
            if entry.get("status") == "uncertain":
                reason = f"Approval {apr_id} has an uncertain prior execution; reconciliation required"
                self._log(agent_id, action, resource, False, reason)
                return ApprovalCheckResult(
                    decision="RECONCILIATION REQUIRED",
                    actor=agent_id,
                    action=action,
                    reason=reason,
                    approval_id=apr_id,
                    remaining_uses=0,
                    execution_key=execution_key,
                )
            consumed = int(entry.get("consumed", 0))
            if execution_key and execution_key in entry.get("execution_keys", []):
                reason = f"Replay denied: execution_key '{execution_key}' already consumed for {apr_id}"
                self._log(agent_id, action, resource, False, reason)
                return ApprovalCheckResult(
                    decision="DENIED",
                    actor=agent_id,
                    action=action,
                    reason=reason,
                    approval_id=apr_id,
                    remaining_uses=max(0, effective_max - consumed),
                    execution_key=execution_key,
                )
            if consumed >= effective_max:
                reason = f"Approval {apr_id} already consumed ({consumed}/{effective_max} uses)"
                self._log(agent_id, action, resource, False, reason)
                return ApprovalCheckResult(
                    decision="DENIED",
                    actor=agent_id,
                    action=action,
                    reason=reason,
                    approval_id=apr_id,
                    remaining_uses=0,
                    execution_key=execution_key,
                )

        return ApprovalCheckResult(
            decision="AUTHORIZED",
            actor=agent_id,
            action=action,
            reason=f"Authorized via owner approval {apr_id}",
            approval_id=apr_id,
            target_record_id=target_record_id or rec.get("target_record_id"),
            target_version=target_version if target_version is not None else rec.get("target_record_version"),
            content_hash=content_hash or bound_hash,
            destination=destination or bound_dest,
            remaining_uses=effective_max - consumed,
            execution_key=execution_key,
        )

    def consume_approval(
        self,
        agent_id: str,
        action: str,
        execution_key: str,
        resource: str = "",
        approval_record: dict[str, Any] | None = None,
        target_record_id: str | None = None,
        target_version: int | None = None,
        content_hash: str | None = None,
        destination: str | None = None,
        max_uses: int = 1,
        now: datetime | None = None,
        drive_client: Any | None = None,
        approval_id: str | None = None,
    ) -> ApprovalCheckResult:
        """Atomically verify and consume one use of an approval under lock (REM-002)."""
        if not execution_key:
            raise GovernanceViolationError("execution_key is required to consume an approval")
        with self._lock:
            result = self.check_approval(
                agent_id=agent_id,
                action=action,
                resource=resource,
                approval_record=approval_record,
                target_record_id=target_record_id,
                target_version=target_version,
                content_hash=content_hash,
                destination=destination,
                execution_key=execution_key,
                max_uses=max_uses,
                now=now,
                drive_client=drive_client,
                approval_id=approval_id,
            )
            if result.decision != "AUTHORIZED":
                raise GovernanceViolationError(result.reason)
            ledger_key = f"{result.approval_id}:{action}"
            entry = self.consumption_ledger.setdefault(
                ledger_key,
                {"consumed": 0, "max_uses": max_uses, "execution_keys": [], "status": "consumed"},
            )
            entry["consumed"] += 1
            entry["execution_keys"].append(execution_key)
            result.remaining_uses = max(0, entry["max_uses"] - entry["consumed"])
            self._log(
                agent_id,
                action,
                resource,
                True,
                f"Consumed approval {result.approval_id} ({entry['consumed']}/{entry['max_uses']}) key={execution_key}",
            )
            if drive_client is not None:
                ledger_path = f"05 - Decisions and Approvals/Consumption Ledger/{result.approval_id}-{action}.json"
                drive_client.transport.write_json(ledger_path, dict(entry))
            return result

    def authorize(
        self,
        agent_id: str,
        action: str,
        resource: str = "",
        approval_record: dict[str, Any] | None = None,
        target_record_id: str | None = None,
        target_version: int | None = None,
        content_hash: str | None = None,
        destination: str | None = None,
        execution_key: str | None = None,
        now: datetime | None = None,
        drive_client: Any | None = None,
        approval_id: str | None = None,
    ) -> None:
        # 1. Always verify registered actor first (REM-002 / REM-003)
        allowed_actions = self._check_registered_actor(agent_id, action, resource)

        # 2. Owner-approval-gated actions (Level 3)
        if action in OWNER_APPROVAL_ACTIONS:
            result = self.check_approval(
                agent_id=agent_id,
                action=action,
                resource=resource,
                approval_record=approval_record,
                target_record_id=target_record_id,
                target_version=target_version,
                content_hash=content_hash,
                destination=destination,
                execution_key=execution_key,
                now=now,
                drive_client=drive_client,
                approval_id=approval_id,
            )
            if result.decision != "AUTHORIZED":
                raise GovernanceViolationError(result.reason)
            self._log(agent_id, action, resource, True, result.reason)
            return

        # 3. Default-deny agent allowlist check
        if action not in allowed_actions:
            self._log(agent_id, action, resource, False, f"Action '{action}' not permitted for '{agent_id}'")
            raise GovernanceViolationError(f"Default-deny: '{agent_id}' is not permitted to perform '{action}'")

        # 4. Working-memory isolation: specialists can only write to their own folder
        if action == "write_own_working_memory" and resource:
            norm = normalize_drive_path(resource)
            expected_segment = agent_id.replace("agent-", "").replace("-", " ")
            if expected_segment not in norm.lower():
                self._log(agent_id, action, norm, False, "Cross-agent working memory write denied")
                raise GovernanceViolationError(f"'{agent_id}' cannot write to another agent's working memory: {norm}")

        self._log(agent_id, action, resource, True, "Authorized by agent allowlist")

    def authorize_drive_path(
        self,
        agent_id: str,
        operation: str,
        path: str,
        existing_record: dict[str, Any] | None = None,
    ) -> str:
        """Authorize a Drive read/create/update against normalized path & layer permissions (REM-004)."""
        norm = normalize_drive_path(path)
        allowed_actions = self._check_registered_actor(agent_id, f"drive_{operation}", norm)

        if operation == "read":
            if "read_drive" not in allowed_actions:
                self._log(agent_id, "drive_read", norm, False, "Agent lacks read_drive permission")
                raise GovernanceViolationError(f"'{agent_id}' is not permitted to read Drive: {norm}")
            self._log(agent_id, "drive_read", norm, True, "Authorized Drive read")
            return norm

        top_layer = norm.split("/", 1)[0]

        if top_layer in ALWAYS_READ_ONLY_LAYERS:
            self._log(agent_id, f"drive_{operation}", norm, False, f"Protected layer '{top_layer}' is read-only")
            raise GovernanceViolationError(
                f"Direct {operation} prohibited in protected layer '{top_layer}'; submit CHG-* via 11 - Staging and Review."
            )

        if agent_id != "agent-chief-of-staff":
            if top_layer in COS_ONLY_WRITE_LAYERS:
                self._log(agent_id, f"drive_{operation}", norm, False, f"Specialist denied write to '{top_layer}'")
                raise GovernanceViolationError(
                    f"Specialist '{agent_id}' cannot {operation} protected layer/subfolder '{norm}'"
                )
            if (
                top_layer == "02 - Shared Business Knowledge"
                and existing_record
                and (
                    existing_record.get("validation_status") == "validated"
                    or existing_record.get("status") == "validated"
                    or existing_record.get("approval_status") == "approved"
                )
            ):
                self._log(agent_id, f"drive_{operation}", norm, False, "Specialist cannot overwrite validated KB")
                raise GovernanceViolationError(
                    f"Specialist '{agent_id}' cannot overwrite validated KB record at '{norm}'"
                )
            if top_layer == "07 - Agent Working Memory":
                lower = norm.lower()
                expected_segment = agent_id.replace("agent-", "").replace("-", " ")
                if not lower.startswith("07 - agent working memory/checkpoints/") and expected_segment not in lower:
                    self._log(agent_id, f"drive_{operation}", norm, False, "Cross-agent working memory write denied")
                    raise GovernanceViolationError(
                        f"'{agent_id}' cannot write to another agent's working memory: {norm}"
                    )

        self._log(agent_id, f"drive_{operation}", norm, True, f"Authorized Drive {operation}")
        return norm

    def flush_action_log(self, drive_client: Any, log_id: str) -> str:
        """Persist the authorized governance action log to Drive (REM-013)."""
        path = normalize_drive_path(f"10 - Governance/Action Logs/{log_id}.json")
        payload = {
            "log_id": log_id,
            "flushed_at": datetime.now(UTC).isoformat(),
            "entries": [asdict(e) for e in self.action_log],
        }
        drive_client.transport.write_json(path, payload)
        return path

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
