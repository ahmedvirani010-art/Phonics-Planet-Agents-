"""Runtime governance enforcer with trusted principal auth, execution ledger lifecycle, and recoverable audit logging."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
import secrets
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from core.canonical import canonical_content_hash
from core.exceptions import ApprovalError, GovernanceViolationError, PromptInjectionDetectedError
from core.review_scope import opened_by_review, records_named_for_review
from core.write_policy import load_agent_tools
from scripts.validation.schema_validator import validate_record
from services.approval_service import require_owner_signature
from services.content_safety import inspect_external_content
from services.governance_service import GovernancePolicy, GovernanceService

if TYPE_CHECKING:
    from integrations.google_drive.drive_memory import DriveMemoryClient

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
PERMISSION_CONTRACT_PATH = REPO_ROOT / "governance" / "permission-contract.yaml"
AGENTS_DIR = REPO_ROOT / "agents"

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
        "save_checkpoint",
        "load_checkpoint",
        "reconcile_write",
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
        "reconcile_write",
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

# Level 3 actions: require independent Owner APR-* lookup, persisted target binding,
# explicit approval stage, and full-lifecycle replay protection.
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

VALID_EXECUTION_OUTCOMES = {"succeeded", "failed", "uncertain"}
VALID_RECONCILIATION_STATES = {"reconciled_succeeded", "reconciled_failed"}


class ApprovalReplayError(GovernanceViolationError):
    """Raised when a single-use approval is replayed across any lifecycle state."""


class AuditPersistenceError(GovernanceViolationError):
    """Raised when strict audit logging fails to persist an authoritative audit record."""


def _ledger_path(approval_id: str) -> str:
    """One ledger file per approval. Any other spelling of the ID would allow a second use."""
    if not re.fullmatch(r"APR-[0-9]{6}", str(approval_id)):
        raise GovernanceViolationError(f"Invalid approval ID: {approval_id!r}")
    return f"05 - Decisions and Approvals/Execution Ledger/EXEC-{approval_id}.json"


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


canonical_json_digest = canonical_content_hash

SPECIALIST_AGENT_IDS: frozenset[str] = frozenset({
    "agent-customer-intelligence",
    "agent-product-innovation",
    "agent-seo-marketplace",
    "agent-aeo-brand-authority",
    "agent-faceless-marketing",
    "skill-educational-quality-assurance",
})

PRIVILEGED_CONNECTORS: frozenset[str] = frozenset({
    "principal_signing_authority",
    "gdrive_cli_raw",
    "etsy_write_api",
    "git_remote",
})


@dataclass(frozen=True)
class ExecutionPrincipal:
    """Cryptographically signed execution identity issued by the trusted runtime."""

    agent_id: str
    session_id: str
    issued_at: str
    expires_at: str
    assigned_initiatives: frozenset[str] = frozenset()
    assigned_tasks: frozenset[str] = frozenset()
    signature: str = ""


class TrustedExecutionAuthority:
    """Trusted runtime authority that mints and verifies ExecutionPrincipal tokens."""

    def __init__(self, signing_key: bytes | None = None):
        env_key = os.environ.get("PP_AUTH_SIGNING_KEY")
        if signing_key is not None:
            self._signing_key = signing_key
        elif env_key:
            self._signing_key = env_key.encode("utf-8")
        else:
            self._signing_key = secrets.token_bytes(32)

    def _sign_fields(
        self,
        agent_id: str,
        session_id: str,
        issued_at: str,
        expires_at: str,
        assigned_initiatives: frozenset[str],
        assigned_tasks: frozenset[str],
    ) -> str:
        canonical = json.dumps(
            {
                "agent_id": agent_id,
                "session_id": session_id,
                "issued_at": issued_at,
                "expires_at": expires_at,
                "assigned_initiatives": sorted(assigned_initiatives),
                "assigned_tasks": sorted(assigned_tasks),
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hmac.new(self._signing_key, canonical, hashlib.sha256).hexdigest()

    def issue_principal(
        self,
        agent_id: str,
        assigned_initiatives: set[str] | frozenset[str] | list[str] | None = None,
        assigned_tasks: set[str] | frozenset[str] | list[str] | None = None,
        ttl_seconds: int = 3600,
        now: datetime | None = None,
        caller_agent_id: str = "runtime_controller",
    ) -> ExecutionPrincipal:
        if caller_agent_id in SPECIALIST_AGENT_IDS:
            raise GovernanceViolationError(
                f"Runtime isolation violation: specialist '{caller_agent_id}' cannot access TrustedExecutionAuthority"
            )
        if caller_agent_id == "agent-chief-of-staff" and agent_id == "owner":
            raise GovernanceViolationError(
                "Runtime isolation violation: Chief of Staff cannot mint an 'owner' ExecutionPrincipal"
            )
        if not agent_id or not isinstance(agent_id, str):
            raise GovernanceViolationError("Cannot issue principal for empty or non-string agent_id")
        ts = now or datetime.now(UTC)
        exp = ts + timedelta(seconds=ttl_seconds)
        inits = frozenset(assigned_initiatives or ())
        tasks = frozenset(assigned_tasks or ())
        session_id = f"SES-{secrets.token_hex(8)}"
        issued_at = ts.isoformat()
        expires_at = exp.isoformat()
        sig = self._sign_fields(agent_id, session_id, issued_at, expires_at, inits, tasks)
        return ExecutionPrincipal(
            agent_id=agent_id,
            session_id=session_id,
            issued_at=issued_at,
            expires_at=expires_at,
            assigned_initiatives=inits,
            assigned_tasks=tasks,
            signature=sig,
        )

    def verify_principal(
        self,
        principal: Any,
        now: datetime | None = None,
    ) -> ExecutionPrincipal:
        if not isinstance(principal, ExecutionPrincipal):
            raise GovernanceViolationError(
                "Unauthenticated: caller-supplied agent_id alone does not confer authority; "
                "a signed ExecutionPrincipal from TrustedExecutionAuthority is required."
            )
        expected_sig = self._sign_fields(
            principal.agent_id,
            principal.session_id,
            principal.issued_at,
            principal.expires_at,
            principal.assigned_initiatives,
            principal.assigned_tasks,
        )
        if not principal.signature or not hmac.compare_digest(principal.signature, expected_sig):
            raise GovernanceViolationError(
                f"Unauthenticated: invalid or forged ExecutionPrincipal signature for '{principal.agent_id}'"
            )
        check_time = now or datetime.now(UTC)
        expires_at = datetime.fromisoformat(principal.expires_at)
        if check_time >= expires_at:
            raise GovernanceViolationError(
                f"Unauthenticated: ExecutionPrincipal session '{principal.session_id}' expired at {principal.expires_at}"
            )
        return principal


@dataclass
class ActionLogEntry:
    timestamp: str
    agent_id: str
    action: str
    resource: str
    allowed: bool
    reason: str
    approval_id: str | None = None
    session_id: str | None = None


@dataclass
class GovernanceEnforcer:
    """Default-deny authorization, trusted principal auth, execution ledger lifecycle, and recoverable audit logging."""

    action_log: list[ActionLogEntry] = field(default_factory=list)
    contract: dict[str, Any] = field(
        default_factory=lambda: yaml.safe_load(PERMISSION_CONTRACT_PATH.read_text("utf-8"))
    )
    registered_agents: set[str] = field(default_factory=load_registered_agents)
    agent_tools: dict[str, dict[str, Any]] = field(default_factory=load_agent_tools)
    auth_authority: TrustedExecutionAuthority = field(default_factory=TrustedExecutionAuthority)
    drive_client: DriveMemoryClient | None = None
    audit_spool_path: Path | None = None
    strict_audit_for_level_3: bool = True
    failed_audit_entries: list[dict[str, Any]] = field(default_factory=list)
    audit_degraded: bool = False
    _audit_seq: int = 0
    _readers: GovernanceService | None = None

    def _log(
        self,
        agent_id: str,
        action: str,
        resource: str,
        allowed: bool,
        reason: str,
        approval_id: str | None = None,
        session_id: str | None = None,
        strict_persist: bool = False,
    ) -> None:
        entry = ActionLogEntry(
            timestamp=datetime.now(UTC).isoformat(),
            agent_id=agent_id,
            action=action,
            resource=resource,
            allowed=allowed,
            reason=reason,
            approval_id=approval_id,
            session_id=session_id,
        )
        self.action_log.append(entry)
        if self.drive_client is not None:
            self._persist_audit_entry(entry, strict=strict_persist)

    def _persist_audit_entry(self, entry: ActionLogEntry, strict: bool = False) -> None:
        """Persist auditable action record to Google Drive 10 - Governance/Audit Log/ with unique IDs and overwrite protection."""
        if self.drive_client is None:
            return
        self._audit_seq += 1
        ts_compact = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        audit_id = f"AUD-{ts_compact}-{self._audit_seq:04d}-{secrets.token_hex(4)}"
        path = f"10 - Governance/Audit Log/{audit_id}.json"
        payload = {
            "id": audit_id,
            "timestamp": entry.timestamp,
            "agent_id": entry.agent_id,
            "session_id": entry.session_id,
            "action": entry.action,
            "resource": entry.resource,
            "allowed": entry.allowed,
            "reason": entry.reason,
            "approval_id": entry.approval_id,
        }
        try:
            if self.drive_client.transport.exists(path):
                raise AuditPersistenceError(f"Refusing to overwrite existing audit record at {path}")
            self.drive_client.transport.write_json(path, payload)
        except Exception as exc:
            self.audit_degraded = True
            failed_record = {
                "path": path,
                "payload": payload,
                "error": str(exc),
                "failed_at": datetime.now(UTC).isoformat(),
            }
            self.failed_audit_entries.append(failed_record)
            logger.error("Audit log persistence failed for %s: %s", path, exc)
            if self.audit_spool_path is not None:
                self.audit_spool_path.parent.mkdir(parents=True, exist_ok=True)
                with self.audit_spool_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(failed_record, sort_keys=True) + "\n")
            if strict:
                raise AuditPersistenceError(
                    f"Strict audit persistence failed for {path} during '{entry.action}': {exc}"
                ) from exc

    def retry_failed_audit_entries(self) -> dict[str, int]:
        """Recover and flush previously failed audit records once Drive transport is available."""
        if self.drive_client is None:
            return {"recovered": 0, "remaining": len(self.failed_audit_entries)}
        recovered = 0
        still_failed: list[dict[str, Any]] = []
        for item in self.failed_audit_entries:
            try:
                self.drive_client.transport.write_json(item["path"], item["payload"])
                recovered += 1
            except Exception as exc:  # noqa: BLE001 - kept in the queue for the next retry
                item["last_retry_error"] = str(exc)
                still_failed.append(item)
        self.failed_audit_entries = still_failed
        self.audit_degraded = len(still_failed) > 0
        return {"recovered": recovered, "remaining": len(still_failed)}

    def authenticate_agent(
        self,
        principal: Any,
        now: datetime | None = None,
    ) -> ExecutionPrincipal:
        """Verify signed ExecutionPrincipal issued by TrustedExecutionAuthority and confirm registration."""
        try:
            verified = self.auth_authority.verify_principal(principal, now=now)
        except GovernanceViolationError as exc:
            caller_label = principal.agent_id if isinstance(principal, ExecutionPrincipal) else str(principal)
            self._log(caller_label, "authenticate", "", False, str(exc))
            raise

        if verified.agent_id not in self.registered_agents or verified.agent_id not in AGENT_ACTION_ALLOWLIST:
            self._log(
                verified.agent_id,
                "authenticate",
                "",
                False,
                f"Unknown or unregistered agent '{verified.agent_id}'",
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(
                f"Default-deny: unknown or unregistered agent '{verified.agent_id}'"
            )
        return verified

    def _check_working_memory_scope(self, principal: ExecutionPrincipal, resource: str) -> None:
        if not resource:
            return
        if principal.agent_id in {"owner", "agent-chief-of-staff"}:
            return
        expected_folder = WORKING_MEMORY_FOLDER_BY_AGENT.get(principal.agent_id)
        if not expected_folder:
            self._log(
                principal.agent_id,
                "working_memory_scope",
                resource,
                False,
                "No working memory folder assigned",
                session_id=principal.session_id,
            )
            raise GovernanceViolationError(f"'{principal.agent_id}' has no working memory folder")
        normalized = resource.strip("/")
        allowed_prefix = f"07 - Agent Working Memory/{expected_folder}/"
        if not normalized.startswith(allowed_prefix):
            self._log(
                principal.agent_id,
                "working_memory_scope",
                resource,
                False,
                f"Cross-agent working memory access denied: expected prefix '{allowed_prefix}'",
                session_id=principal.session_id,
            )
            raise GovernanceViolationError(
                f"'{principal.agent_id}' cannot access another agent's working memory: {resource}"
            )

    def verify_level3_approval(
        self,
        principal: ExecutionPrincipal,
        action: str,
        approval_id: str | None = None,
        target_path: str | None = None,
        resource: str = "",
        approval_record: dict[str, Any] | None = None,
        action_payload: dict[str, Any] | None = None,
        satisfied_conditions: set[str] | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Read-only Level 3 approval verification bound to actual persisted target content and exact action."""
        verified = self.authenticate_agent(principal, now=now)
        agent_id = verified.agent_id

        if action not in OWNER_APPROVAL_ACTIONS:
            raise GovernanceViolationError(f"Action '{action}' is not a Level 3 owner-approval action")
        required_scope, required_stage, allowed_requesters = OWNER_APPROVAL_ACTIONS[action]

        if agent_id not in allowed_requesters:
            self._log(
                agent_id,
                action,
                resource,
                False,
                f"Agent '{agent_id}' is not authorized to request or execute '{action}'",
                session_id=verified.session_id,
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
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(
                "Untrusted caller-supplied approval_record rejected; supply approval_id for Drive ledger verification"
            )

        if not approval_id:
            self._log(
                agent_id,
                action,
                resource,
                False,
                "OWNER ACTION REQUIRED: missing approval_id",
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(
                f"OWNER ACTION REQUIRED: '{action}' requires owner approval (scope '{required_scope}')"
            )

        if not target_path:
            self._log(
                agent_id,
                action,
                resource,
                False,
                "Missing persisted target_path for approval binding",
                approval_id=approval_id,
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(
                "Approval verification requires target_path pointing to the actual persisted target record in Drive"
            )

        if self.drive_client is None:
            self._log(
                agent_id,
                action,
                resource,
                False,
                "DriveMemoryClient not attached; cannot independently verify approval",
                approval_id=approval_id,
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(
                "Cannot verify owner approval without an attached DriveMemoryClient"
            )

        _ledger_path(approval_id)  # refuses anything but a plain approval ID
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
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(
                f"Approval {approval_id} not found in protected Owner Approval Queue"
            ) from exc

        validate_record(apr, "approval")
        if apr["id"] != approval_id:
            raise GovernanceViolationError(f"Approval file {approval_id} holds {apr['id']}")

        # Load the ACTUAL persisted target content from Drive (never trust caller-supplied hashes/versions)
        try:
            persisted_target = self.drive_client.transport.read_json(target_path)
        except FileNotFoundError as exc:
            self._log(
                agent_id,
                action,
                resource or target_path,
                False,
                f"Persisted approval target not found at '{target_path}'",
                approval_id=approval_id,
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(
                f"Persisted target record not found at '{target_path}'"
            ) from exc

        persisted_id = persisted_target.get("id")
        persisted_version = persisted_target.get("record_version")
        persisted_hash = canonical_content_hash(persisted_target)

        if apr.get("approved_by") != "owner":
            self._log(agent_id, action, resource, False, "Level 3 action must be approved by owner", approval_id=approval_id, session_id=verified.session_id)
            raise GovernanceViolationError(
                f"'{action}' must be approved by 'owner', not '{apr.get('approved_by')}'"
            )
        if apr.get("status") != "approved":
            self._log(agent_id, action, resource, False, f"Approval status '{apr.get('status')}' invalid", approval_id=approval_id, session_id=verified.session_id)
            raise GovernanceViolationError(f"Approval {approval_id} status is '{apr.get('status')}', not 'approved'")
        if apr.get("authorized_action") != action:
            self._log(
                agent_id,
                action,
                resource,
                False,
                f"Action mismatch: '{apr.get('authorized_action')}' != '{action}'",
                approval_id=approval_id,
                session_id=verified.session_id,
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
                session_id=verified.session_id,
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
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(
                f"Approval scope '{apr.get('scope')}' cannot authorize '{action}' (requires '{required_scope}')"
            )
        if apr.get("target_record_id") != persisted_id or apr.get("target_record_version") != persisted_version:
            self._log(agent_id, action, resource or target_path, False, "Persisted target_record_id or version mismatch", approval_id=approval_id, session_id=verified.session_id)
            raise GovernanceViolationError(
                f"Stale or mismatched approval: bound to {apr.get('target_record_id')} v{apr.get('target_record_version')}, "
                f"persisted target at '{target_path}' is {persisted_id} v{persisted_version}"
            )
        if apr.get("target_content_hash") != persisted_hash:
            self._log(agent_id, action, resource or target_path, False, "Persisted target_content_hash mismatch", approval_id=approval_id, session_id=verified.session_id)
            raise GovernanceViolationError(
                "Stale or mismatched approval: persisted target content hash does not match approved hash"
            )

        expected_action_hash = apr.get("action_payload_hash")
        if expected_action_hash is None and action_payload is not None:
            self._log(agent_id, action, resource or target_path, False, "Approval does not cover a payload", approval_id=approval_id, session_id=verified.session_id)
            raise GovernanceViolationError(
                f"Approval {approval_id} names no action_payload_hash, so it cannot authorize this payload"
            )
        if expected_action_hash is not None:
            if action_payload is None:
                self._log(agent_id, action, resource or target_path, False, "Missing action_payload for payload-bound approval", approval_id=approval_id, session_id=verified.session_id)
                raise GovernanceViolationError(
                    f"Approval {approval_id} requires exact action_payload matching action_payload_hash"
                )
            actual_action_hash = canonical_content_hash(action_payload)
            if actual_action_hash != expected_action_hash:
                self._log(agent_id, action, resource or target_path, False, "External action_payload_hash mismatch", approval_id=approval_id, session_id=verified.session_id)
                raise GovernanceViolationError(
                    f"Approval {approval_id} external action payload mismatch"
                )

        check_time = now or datetime.now(UTC)
        expires_at = datetime.fromisoformat(apr["expires_at"])
        if check_time >= expires_at:
            self._log(agent_id, action, resource, False, "Approval expired", approval_id=approval_id, session_id=verified.session_id)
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
                    session_id=verified.session_id,
                )
                raise GovernanceViolationError(
                    f"Approval {approval_id} has unmet conditions: {sorted(missing_conds)}"
                )

        try:
            require_owner_signature(apr)
        except ApprovalError as exc:
            self._log(agent_id, action, resource or target_path, False, str(exc), approval_id=approval_id, session_id=verified.session_id)
            raise GovernanceViolationError(str(exc)) from exc

        self._log(
            agent_id,
            action,
            resource or target_path,
            True,
            f"Approval {approval_id} verified (read-only) against persisted target {persisted_id} v{persisted_version}",
            approval_id=approval_id,
            session_id=verified.session_id,
        )
        return {
            "approval": apr,
            "target_path": target_path,
            "target_record_id": persisted_id,
            "target_record_version": persisted_version,
            "target_content_hash": persisted_hash,
            "action_payload_hash": canonical_content_hash(action_payload) if action_payload is not None else expected_action_hash,
        }

    def reserve_execution(
        self,
        principal: ExecutionPrincipal,
        action: str,
        approval_id: str,
        target_path: str,
        resource: str = "",
        action_payload: dict[str, Any] | None = None,
        satisfied_conditions: set[str] | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Atomically verify and reserve a Level 3 execution with full-lifecycle replay protection."""
        if self.drive_client is None:
            raise GovernanceViolationError("Cannot reserve execution without an attached DriveMemoryClient")
        verified = self.authenticate_agent(principal, now=now)
        exec_path = _ledger_path(approval_id)
        check_time = now or datetime.now(UTC)

        with self.drive_client.writer.lock(exec_path):
            binding = self.verify_level3_approval(
                verified,
                action=action,
                approval_id=approval_id,
                target_path=target_path,
                resource=resource,
                action_payload=action_payload,
                satisfied_conditions=satisfied_conditions,
                now=check_time,
            )
            apr = binding["approval"]
            single_use = apr.get("single_use", True)
            if single_use and self.drive_client.transport.exists(exec_path):
                existing = self.drive_client.transport.read_json(exec_path)
                state = existing.get("state", "unknown")
                self._log(
                    verified.agent_id,
                    action,
                    resource or target_path,
                    False,
                    f"Approval replay blocked: {approval_id} already in state '{state}'",
                    approval_id=approval_id,
                    session_id=verified.session_id,
                )
                raise ApprovalReplayError(
                    f"Approval replay blocked: {approval_id} already in lifecycle state '{state}'"
                )

            reservation_id = f"RES-{secrets.token_hex(8)}"
            ledger_record = {
                "approval_id": approval_id,
                "reservation_id": reservation_id,
                "state": "reserved",
                "executed_by": verified.agent_id,
                "session_id": verified.session_id,
                "action": action,
                "target_path": target_path,
                "target_record_id": binding["target_record_id"],
                "target_record_version": binding["target_record_version"],
                "target_content_hash": binding["target_content_hash"],
                "action_payload_hash": binding["action_payload_hash"],
                "reserved_at": check_time.isoformat(),
                "reconciliation_required": False,
                "history": [
                    {
                        "state": "reserved",
                        "timestamp": check_time.isoformat(),
                        "actor": verified.agent_id,
                    }
                ],
            }
            self.drive_client.transport.write_json(exec_path, ledger_record)
            self._log(
                verified.agent_id,
                f"reserve:{action}",
                resource or target_path,
                True,
                f"Reserved execution {reservation_id} for approval {approval_id}",
                approval_id=approval_id,
                session_id=verified.session_id,
                strict_persist=self.strict_audit_for_level_3,
            )
            return ledger_record

    def check_connector_access(
        self,
        principal: ExecutionPrincipal,
        connector_name: str,
        now: datetime | None = None,
    ) -> ExecutionPrincipal:
        """Enforce trusted runtime isolation: block specialists from raw privileged connectors."""
        verified = self.authenticate_agent(principal, now=now)
        if verified.agent_id in SPECIALIST_AGENT_IDS and connector_name in PRIVILEGED_CONNECTORS:
            self._log(
                verified.agent_id,
                f"connector:{connector_name}",
                connector_name,
                False,
                f"Runtime isolation violation: specialist '{verified.agent_id}' denied raw connector '{connector_name}'",
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(
                f"Runtime isolation violation: specialist '{verified.agent_id}' cannot access raw connector '{connector_name}'"
            )
        return verified

    def begin_execution(
        self,
        principal: ExecutionPrincipal,
        approval_id: str,
        reservation_id: str,
        action: str | None = None,
        action_payload: dict[str, Any] | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Transition a reserved Level 3 execution into the 'executing' state with action/payload binding."""
        if self.drive_client is None:
            raise GovernanceViolationError("DriveMemoryClient required")
        verified = self.authenticate_agent(principal, now=now)
        exec_path = _ledger_path(approval_id)
        check_time = now or datetime.now(UTC)

        with self.drive_client.writer.lock(exec_path):
            if not self.drive_client.transport.exists(exec_path):
                raise GovernanceViolationError(f"No reservation found for approval {approval_id}")
            rec = self.drive_client.transport.read_json(exec_path)
            if rec.get("state") != "reserved":
                raise ApprovalReplayError(
                    f"Cannot begin execution for {approval_id}: current state is '{rec.get('state')}', expected 'reserved'"
                )
            if rec.get("reservation_id") != reservation_id or rec.get("executed_by") != verified.agent_id:
                raise GovernanceViolationError(
                    f"Reservation mismatch for {approval_id}: invalid reservation_id or actor"
                )
            if action is not None and rec.get("action") != action:
                raise GovernanceViolationError(
                    f"Action binding mismatch for {approval_id}: expected '{rec.get('action')}', got '{action}'"
                )
            if (
                rec.get("action_payload_hash") is not None
                and action_payload is not None
                and canonical_content_hash(action_payload) != rec.get("action_payload_hash")
            ):
                    raise GovernanceViolationError(
                        f"Payload binding mismatch for {approval_id}: execution payload does not match reserved hash"
                    )
            rec["state"] = "executing"
            rec["started_at"] = check_time.isoformat()
            rec.setdefault("history", []).append(
                {"state": "executing", "timestamp": check_time.isoformat(), "actor": verified.agent_id}
            )
            self.drive_client.transport.write_json(exec_path, rec)
            self._log(
                verified.agent_id,
                f"execute:{rec['action']}",
                rec.get("target_path", ""),
                True,
                f"Entered executing state for {approval_id} ({reservation_id})",
                approval_id=approval_id,
                session_id=verified.session_id,
                strict_persist=self.strict_audit_for_level_3,
            )
            return rec

    def record_execution_outcome(
        self,
        principal: ExecutionPrincipal,
        approval_id: str,
        reservation_id: str,
        outcome: str | None,
        external_ref: str | None = None,
        verified_result: dict[str, Any] | None = None,
        action_payload: dict[str, Any] | None = None,
        error: str | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Record terminal or uncertain outcome ('succeeded', 'failed', 'uncertain') for an executing action."""
        if self.drive_client is None:
            raise GovernanceViolationError("DriveMemoryClient required")
        if not outcome or outcome not in VALID_EXECUTION_OUTCOMES:
            raise GovernanceViolationError(
                f"Missing or invalid execution outcome '{outcome}'; missing outcomes never default to success"
            )
        if outcome == "succeeded" and not (external_ref and str(external_ref).strip()) and not verified_result:
            raise GovernanceViolationError(
                "Succeeded execution requires a non-empty external_ref receipt or independently verified_result"
            )
        verified = self.authenticate_agent(principal, now=now)
        exec_path = _ledger_path(approval_id)
        check_time = now or datetime.now(UTC)

        with self.drive_client.writer.lock(exec_path):
            if not self.drive_client.transport.exists(exec_path):
                raise GovernanceViolationError(f"No execution record found for approval {approval_id}")
            rec = self.drive_client.transport.read_json(exec_path)
            if rec.get("state") != "executing":
                raise GovernanceViolationError(
                    f"Cannot record outcome for {approval_id}: current state is '{rec.get('state')}', expected 'executing'"
                )
            if rec.get("reservation_id") != reservation_id or rec.get("executed_by") != verified.agent_id:
                raise GovernanceViolationError(
                    f"Reservation mismatch for {approval_id}: invalid reservation_id or actor"
                )
            if (
                rec.get("action_payload_hash") is not None
                and action_payload is not None
                and canonical_content_hash(action_payload) != rec.get("action_payload_hash")
            ):
                    raise GovernanceViolationError(
                        f"Payload binding mismatch for {approval_id} at outcome recording"
                    )
            rec["state"] = outcome
            rec["completed_at"] = check_time.isoformat()
            rec["external_ref"] = external_ref
            rec["verified_result"] = verified_result
            rec["error"] = error
            rec["reconciliation_required"] = outcome == "uncertain"
            rec.setdefault("history", []).append(
                {
                    "state": outcome,
                    "timestamp": check_time.isoformat(),
                    "actor": verified.agent_id,
                    "external_ref": external_ref,
                    "error": error,
                }
            )
            self.drive_client.transport.write_json(exec_path, rec)
            self._log(
                verified.agent_id,
                f"outcome:{rec['action']}:{outcome}",
                rec.get("target_path", ""),
                outcome == "succeeded",
                f"Execution {reservation_id} ended in state '{outcome}'",
                approval_id=approval_id,
                session_id=verified.session_id,
                strict_persist=self.strict_audit_for_level_3,
            )
            return rec

    def reconcile_uncertain_execution(
        self,
        principal: ExecutionPrincipal,
        approval_id: str,
        resolved_state: str,
        notes: str = "",
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Owner-only reconciliation of an 'uncertain' external execution state."""
        if self.drive_client is None:
            raise GovernanceViolationError("DriveMemoryClient required")
        if resolved_state not in VALID_RECONCILIATION_STATES:
            raise ValueError(
                f"Invalid resolved_state '{resolved_state}'; must be one of {sorted(VALID_RECONCILIATION_STATES)}"
            )
        verified = self.authenticate_agent(principal, now=now)
        if verified.agent_id != "owner":
            raise GovernanceViolationError("Only 'owner' may reconcile an uncertain execution state")
        exec_path = _ledger_path(approval_id)
        check_time = now or datetime.now(UTC)

        with self.drive_client.writer.lock(exec_path):
            rec = self.drive_client.transport.read_json(exec_path)
            if rec.get("state") != "uncertain":
                raise GovernanceViolationError(
                    f"Cannot reconcile {approval_id}: current state is '{rec.get('state')}', expected 'uncertain'"
                )
            rec["state"] = resolved_state
            rec["reconciliation_required"] = False
            rec["reconciled_at"] = check_time.isoformat()
            rec["reconciliation_notes"] = notes
            rec.setdefault("history", []).append(
                {
                    "state": resolved_state,
                    "timestamp": check_time.isoformat(),
                    "actor": verified.agent_id,
                    "notes": notes,
                }
            )
            self.drive_client.transport.write_json(exec_path, rec)
            self._log(
                verified.agent_id,
                f"reconcile:{rec['action']}:{resolved_state}",
                rec.get("target_path", ""),
                True,
                f"Owner reconciled uncertain execution {approval_id} to '{resolved_state}'",
                approval_id=approval_id,
                session_id=verified.session_id,
                strict_persist=self.strict_audit_for_level_3,
            )
            return rec

    def authorize(
        self,
        principal: Any,
        action: str,
        resource: str = "",
        approval_id: str | None = None,
        approval_record: dict[str, Any] | None = None,
        target_path: str | None = None,
        action_payload: dict[str, Any] | None = None,
        satisfied_conditions: set[str] | None = None,
        now: datetime | None = None,
    ) -> ExecutionPrincipal:
        """Authenticate principal and enforce default-deny allowlist or read-only Level 3 verification."""
        verified = self.authenticate_agent(principal, now=now)
        agent_id = verified.agent_id

        if action in OWNER_APPROVAL_ACTIONS:
            binding = self.verify_level3_approval(
                verified,
                action=action,
                approval_id=approval_id,
                target_path=target_path,
                resource=resource,
                approval_record=approval_record,
                action_payload=action_payload,
                satisfied_conditions=satisfied_conditions,
                now=now,
            )
            used = self.drive_client.transport.exists(_ledger_path(str(approval_id)))
            if used and binding["approval"].get("single_use", True):
                raise ApprovalReplayError(f"Approval replay blocked: {approval_id} is already used")
            return verified

        allowed_actions = AGENT_ACTION_ALLOWLIST[agent_id]
        if action not in allowed_actions:
            self._log(
                agent_id,
                action,
                resource,
                False,
                f"Action '{action}' not permitted for '{agent_id}'",
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(f"Default-deny: '{agent_id}' is not permitted to perform '{action}'")

        if action == "read_drive" and resource and not self.may_read(agent_id, resource):
            self._log(
                agent_id,
                action,
                resource,
                False,
                "Permission contract forbids this read",
                session_id=verified.session_id,
            )
            raise GovernanceViolationError(f"'{agent_id}' may not read this folder (permission-contract.yaml)")

        if action in {"write_own_working_memory", "read_own_working_memory"}:
            self._check_working_memory_scope(verified, resource)

        self._log(
            agent_id,
            action,
            resource,
            True,
            "Authorized by agent allowlist",
            session_id=verified.session_id,
        )
        return verified

    def may_read(self, agent_id: str, path: str, named: frozenset[str] | None = None) -> bool:
        """Folder limits from the permission contract, plus records a review opens to QA."""
        if self._readers is None:
            self._readers = GovernanceService(replace(GovernancePolicy.from_yaml(), contract=self.contract))
        if self._readers.may_read(agent_id, path):
            return True
        return opened_by_review(path, self.review_records(agent_id) if named is None else named)

    def review_records(self, agent_id: str) -> frozenset[str]:
        transport = self.drive_client.transport if self.drive_client else None
        return records_named_for_review(transport, agent_id)

    def inspect_external_research(self, text: str, source: str) -> str:
        """Treat external text strictly as data; reject embedded instruction-override attempts."""
        try:
            inspect_external_content(text, source)
        except PromptInjectionDetectedError as exc:
            self._log("system", "inspect_external_research", source, False, str(exc))
            raise
        self._log("system", "inspect_external_research", source, True, "External research treated as safe data")
        return text
