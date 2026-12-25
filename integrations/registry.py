"""Canonical tool registry with RBAC, approval gating, schema validation, and audit logging."""

from __future__ import annotations

import contextlib
import hashlib
import json
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any

from core.agent_actions import MEMORY_SERVICE, current_table
from core.agent_integrity import read_mapping
from core.config import REPO_ROOT
from core.exceptions import (
    ApprovalError,
    IntegrationError,
    IntegrationMalformedResponseError,
    IntegrationPermissionError,
    IntegrationUnavailableError,
    IntegrationUnsupportedError,
    PromptInjectionDetectedError,
    SchemaValidationError,
)
from core.logging import get_logger, redact_secrets
from integrations.audit import AuditStore
from integrations.base import (
    AuditRecord,
    HealthStatus,
    IntegrationAdapter,
    ToolCapability,
    ToolRequest,
    ToolResult,
    utc_now_iso,
)
from integrations.plugins.registry import PluginDefinition, PluginRegistry
from services.approval_service import ApprovalService
from services.content_safety import inspect_external_content
from services.validation_service import ValidationService

logger = get_logger("integrations.registry")

GENESIS_AUDIT_HASH = "0" * 64

CONTRACT = "governance/permission-contract.yaml"
# The action an agent needs before the contract can give it a service. Canva and ProfitTree
# have none, because the design gives them to nobody.
PROVIDER_ACTION = {
    "etsy": "read_only_marketplace_research",
    "playwright": "read_only_web_research",
}


def _contract_section(root: Path) -> dict[str, Any]:
    section = read_mapping(root / CONTRACT).get("external_integrations")
    return section if isinstance(section, dict) else {}


def contract_permissions(root: Path = REPO_ROOT) -> dict[str, frozenset[str]]:
    """Capability to the agents the permission contract names for it, active or not."""
    found: dict[str, set[str]] = {}
    for provider, rules in _contract_section(root).items():
        for agent, operations in (rules.get("agents") or {}).items():
            for operation in operations:
                found.setdefault(f"{provider}.{operation}", set()).add(agent)
    return {capability: frozenset(agents) for capability, agents in found.items()}


def default_permissions() -> dict[str, frozenset[str]]:
    """The contract, less every agent that is not active or lacks the matching action."""
    actions = current_table().actions(MEMORY_SERVICE)
    return {
        capability: frozenset(
            agent
            for agent in agents
            if PROVIDER_ACTION.get(capability.partition(".")[0]) in actions.get(agent, frozenset())
        )
        for capability, agents in contract_permissions().items()
    }


def own_shop_agents() -> frozenset[str]:
    """Agents that may read the configured shop and no other."""
    return frozenset(_contract_section(REPO_ROOT).get("etsy", {}).get("own_shop_only") or ())


# Explicit scope and required approver authority per approval-gated capability.
CAPABILITY_APPROVAL_REQUIREMENTS: dict[str, tuple[str, str]] = {
    "canva.create_design": ("draft_preparation", "owner"),
}


def _scan_payload_for_injection(value: Any, *, source: str) -> None:
    """Recursively inspect string values returned by external tools for prompt injection."""
    if isinstance(value, str):
        inspect_external_content(value, source=source)
    elif isinstance(value, Mapping):
        for v in value.values():
            _scan_payload_for_injection(v, source=source)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _scan_payload_for_injection(item, source=source)


def _compute_audit_hash(
    *,
    previous_hash: str,
    request_id: str,
    agent_id: str,
    capability_id: str,
    provider: str,
    status: str,
    duration_ms: float,
    timestamp: str,
    task_id: str | None,
    authorization_result: str,
    approval_record_id: str | None,
    evidence_ref: str | None,
    error_type: str | None,
    error_message: str | None,
) -> str:
    payload = json.dumps(
        {
            "previous_hash": previous_hash,
            "request_id": request_id,
            "agent_id": agent_id,
            "capability_id": capability_id,
            "provider": provider,
            "status": status,
            "duration_ms": duration_ms,
            "timestamp": timestamp,
            "task_id": task_id,
            "authorization_result": authorization_result,
            "approval_record_id": approval_record_id,
            "evidence_ref": evidence_ref,
            "error_type": error_type,
            "error_message": error_message,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class ToolRegistry:
    """Central registry unifying plugin discovery and governed external tool invocations."""

    def __init__(
        self,
        *,
        permissions: Mapping[str, frozenset[str]] | None = None,
        validation_service: ValidationService | None = None,
        approval_service: ApprovalService | None = None,
        approval_loader: Callable[[str], dict[str, Any] | None] | None = None,
        plugin_registry: PluginRegistry | None = None,
        audit_store: AuditStore | None = None,
        require_durable_audit: bool = False,
        extra_secrets: tuple[str, ...] = (),
        enforce_content_safety: bool = True,
    ) -> None:
        if require_durable_audit and audit_store is None:
            raise IntegrationUnavailableError(
                "Durable audit storage (audit_store) is mandatory in production."
            )
        self._adapters: dict[str, IntegrationAdapter] = {}
        self._capabilities: dict[str, ToolCapability] = {}
        self._permissions: dict[str, frozenset[str]] = dict(
            default_permissions() if permissions is None else permissions
        )
        self._own_shop_agents = own_shop_agents()
        self._validator = validation_service or ValidationService()
        self._approval_service = approval_service or ApprovalService(validator=self._validator)
        self._approval_loader = approval_loader
        self._plugin_registry = (
            plugin_registry if plugin_registry is not None else PluginRegistry.from_directory()
        )
        self._audit_store = audit_store
        self._audit_lock = threading.Lock()
        self._extra_secrets = extra_secrets
        self._enforce_content_safety = enforce_content_safety
        self._audit_log: list[AuditRecord] = []
        self._consumed_approvals: set[str] = set()
        self._reserved_approvals: set[str] = set()
        self._approval_lock = threading.Lock()

        if self._audit_store is not None:
            loaded = self._audit_store.load_all()
            self._audit_log.extend(loaded)
            if not self.verify_audit_chain():
                raise IntegrationError(
                    "Audit log integrity check failed while loading persisted records."
                )
            for rec in loaded:
                if (
                    rec.approval_record_id
                    and rec.authorization_result == "allowed"
                    and rec.status == "ok"
                ):
                    self._consumed_approvals.add(rec.approval_record_id)

    def register(self, adapter: IntegrationAdapter) -> None:
        """Register an adapter and validate all of its discovered capabilities."""
        provider = adapter.provider
        if provider in self._adapters:
            raise ValueError(f"Adapter for provider '{provider}' is already registered")
        capabilities = adapter.discover_capabilities()
        for cap in capabilities:
            if cap.provider != provider:
                raise ValueError(
                    f"Capability '{cap.capability_id}' provider '{cap.provider}' "
                    f"does not match adapter provider '{provider}'"
                )
            if cap.capability_id in self._capabilities:
                raise ValueError(f"Duplicate capability_id registered: '{cap.capability_id}'")
            self._validator.validate_record(cap.to_dict(), "tool-capability")
        self._adapters[provider] = adapter
        for cap in capabilities:
            self._capabilities[cap.capability_id] = cap

    def list_plugins(self) -> tuple[PluginDefinition, ...]:
        """Expose discovered MCP plugin manifests through the single canonical registry."""
        return self._plugin_registry.list_plugins()

    def discover_all(self) -> dict[str, Any]:
        """Return unified discovery view across registered adapters and plugin manifests."""
        return {
            "providers": list(self.list_providers()),
            "capabilities": [c.to_dict() for c in self.list_capabilities()],
            "plugins": [
                {
                    "name": p.name,
                    "description": p.description,
                    "servers": [s.name for s in p.servers],
                }
                for p in self.list_plugins()
            ],
        }

    def list_providers(self) -> tuple[str, ...]:
        return tuple(sorted(self._adapters.keys()))

    def list_capabilities(self, *, provider: str | None = None) -> tuple[ToolCapability, ...]:
        caps = self._capabilities.values()
        if provider is not None:
            caps = [c for c in caps if c.provider == provider]
        return tuple(sorted(caps, key=lambda c: c.capability_id))

    def get_capability(self, capability_id: str) -> ToolCapability:
        if capability_id not in self._capabilities:
            raise IntegrationUnsupportedError(f"Capability '{capability_id}' is not registered")
        return self._capabilities[capability_id]

    def health_report(self) -> dict[str, HealthStatus]:
        """Collect health status across all registered adapters."""
        return {name: adapter.health_check() for name, adapter in sorted(self._adapters.items())}

    @property
    def audit_log(self) -> tuple[AuditRecord, ...]:
        return tuple(self._audit_log)

    def verify_audit_chain(self) -> bool:
        """Verify SHA-256 hash chaining across all recorded AuditRecord entries."""
        expected_prev = GENESIS_AUDIT_HASH
        for record in self._audit_log:
            if record.previous_hash != expected_prev:
                return False
            recomputed = _compute_audit_hash(
                previous_hash=record.previous_hash,
                request_id=record.request_id,
                agent_id=record.agent_id,
                capability_id=record.capability_id,
                provider=record.provider,
                status=record.status,
                duration_ms=record.duration_ms,
                timestamp=record.timestamp,
                task_id=record.task_id,
                authorization_result=record.authorization_result,
                approval_record_id=record.approval_record_id,
                evidence_ref=record.evidence_ref,
                error_type=record.error_type,
                error_message=record.error_message,
            )
            if record.record_hash != recomputed:
                return False
            expected_prev = record.record_hash
        return True

    def _record_audit(
        self,
        *,
        request: ToolRequest,
        provider: str,
        status: str,
        start_time: float,
        authorization_result: str = "allowed",
        evidence_ref: str | None = None,
        error: Exception | None = None,
    ) -> None:
        duration_ms = round((time.monotonic() - start_time) * 1000.0, 2)
        timestamp = utc_now_iso()
        error_type = type(error).__name__ if error is not None else None
        error_msg = redact_secrets(str(error), self._extra_secrets) if error is not None else None
        with self._audit_lock:
            prev_hash = self._audit_log[-1].record_hash if self._audit_log else GENESIS_AUDIT_HASH
            record_hash = _compute_audit_hash(
                previous_hash=prev_hash,
                request_id=request.request_id,
                agent_id=request.agent_id,
                capability_id=request.capability_id,
                provider=provider,
                status=status,
                duration_ms=duration_ms,
                timestamp=timestamp,
                task_id=request.task_id,
                authorization_result=authorization_result,
                approval_record_id=request.approval_record_id,
                evidence_ref=evidence_ref,
                error_type=error_type,
                error_message=error_msg,
            )
            record = AuditRecord(
                request_id=request.request_id,
                agent_id=request.agent_id,
                capability_id=request.capability_id,
                provider=provider,
                status=status,
                duration_ms=duration_ms,
                timestamp=timestamp,
                task_id=request.task_id,
                authorization_result=authorization_result,
                approval_record_id=request.approval_record_id,
                evidence_ref=evidence_ref,
                error_type=error_type,
                error_message=error_msg,
                previous_hash=prev_hash,
                record_hash=record_hash,
            )
            if self._audit_store is not None:
                self._audit_store.append(record)
            self._audit_log.append(record)
        logger.info(
            "tool_invocation %s",
            json.dumps(
                {
                    "request_id": record.request_id,
                    "task_id": record.task_id,
                    "agent_id": record.agent_id,
                    "capability_id": record.capability_id,
                    "provider": record.provider,
                    "authorization_result": record.authorization_result,
                    "status": record.status,
                    "duration_ms": record.duration_ms,
                    "record_hash": record.record_hash[:12],
                }
            ),
        )

    def _check_authorization(self, request: ToolRequest, capability: ToolCapability) -> str:
        allowed_agents = self._permissions.get(capability.capability_id, frozenset())
        if request.agent_id not in allowed_agents:
            raise IntegrationPermissionError(
                f"Agent '{request.agent_id}' is not authorized to invoke "
                f"'{capability.capability_id}'"
            )

        if request.agent_id in self._own_shop_agents and "shop_id" in request.arguments:
            raise IntegrationPermissionError(
                f"Agent '{request.agent_id}' may read only the configured shop"
            )

        if not (capability.requires_approval or capability.mode == "write"):
            return "allowed"

        # Approval-gated or write capability: always fail closed.
        approval_id = request.approval_record_id or (
            str(request.approval_record.get("id"))
            if isinstance(request.approval_record, Mapping) and request.approval_record.get("id")
            else None
        )
        if not approval_id:
            raise IntegrationPermissionError(
                f"approval_missing: Capability '{capability.capability_id}' requires explicit "
                "owner approval (missing approval_record_id)."
            )

        if approval_id in self._consumed_approvals:
            raise IntegrationPermissionError(
                f"approval_invalid: Approval '{approval_id}' has already been consumed "
                "(reused approval rejected)."
            )

        # NEVER trust caller-supplied approval records as proof of authenticity.
        if self._approval_loader is None:
            raise IntegrationPermissionError(
                f"approval_invalid: Authoritative approval loader is unavailable to verify "
                f"approval '{approval_id}' for '{capability.capability_id}' (fail-closed)."
            )

        try:
            trusted_record = self._approval_loader(approval_id)
        except Exception as exc:
            raise IntegrationPermissionError(
                f"approval_invalid: Authoritative approval service failed while loading "
                f"'{approval_id}': {exc}"
            ) from exc

        if trusted_record is None:
            raise IntegrationPermissionError(
                f"approval_invalid: Approval '{approval_id}' not found in authoritative "
                "approval store."
            )

        if (
            request.approval_record is not None
            and request.approval_record != trusted_record
        ):
            raise IntegrationPermissionError(
                f"approval_invalid: Caller-supplied approval record for '{approval_id}' "
                "does not match authoritative store record."
            )

        required_scope, required_authority = CAPABILITY_APPROVAL_REQUIREMENTS.get(
            capability.capability_id, ("live_listing_publish", "owner")
        )
        try:
            self._approval_service.verify_approval(
                trusted_record,
                required_scope=required_scope,
                required_authority=required_authority,
                required_binding={
                    "agent_id": request.agent_id,
                    "capability_id": capability.capability_id,
                    "provider": capability.provider,
                },
            )
        except ApprovalError as exc:
            raise IntegrationPermissionError(
                f"approval_invalid: Approval '{approval_id}' failed verification: {exc}"
            ) from exc
        return "allowed"

    @contextlib.contextmanager
    def _approval_claim(self, approval_id: str | None) -> Iterator[Callable[[], None]]:
        """Hold an approval for one call at a time; yields the function that marks it used.

        A call that does not succeed releases the hold and leaves the approval unused.
        """
        if approval_id is None:
            yield lambda: None
            return
        with self._approval_lock:
            if approval_id in self._consumed_approvals or approval_id in self._reserved_approvals:
                raise IntegrationPermissionError(
                    f"approval_invalid: Approval '{approval_id}' is already used or in use."
                )
            self._reserved_approvals.add(approval_id)

        def consume() -> None:
            with self._approval_lock:
                self._consumed_approvals.add(approval_id)

        try:
            yield consume
        finally:
            with self._approval_lock:
                self._reserved_approvals.discard(approval_id)

    def invoke(self, request: ToolRequest) -> ToolResult:
        """Authorize, invoke, validate, inspect, and audit a governed tool call."""
        start = time.monotonic()
        provider = "unknown"
        auth_result = "allowed"
        try:
            capability = self.get_capability(request.capability_id)
            provider = capability.provider
            try:
                auth_result = self._check_authorization(request, capability)
            except IntegrationPermissionError as exc:
                msg = str(exc)
                if msg.startswith("approval_missing:"):
                    auth_result = "approval_missing"
                elif msg.startswith("approval_invalid:"):
                    auth_result = "approval_invalid"
                else:
                    auth_result = "denied"
                raise

            claim_id = None
            if capability.requires_approval or capability.mode == "write":
                claim_id = request.approval_record_id or str((request.approval_record or {})["id"])
            with self._approval_claim(claim_id) as consume:
                adapter = self._adapters[provider]
                result = adapter.invoke(request)

                if not isinstance(result, ToolResult):
                    raise IntegrationMalformedResponseError(
                        f"Adapter '{provider}' returned unexpected result type {type(result).__name__}"
                    )

                try:
                    self._validator.validate_record(result.to_dict(), "tool-invocation")
                except SchemaValidationError as exc:
                    raise IntegrationMalformedResponseError(
                        f"Tool result from '{provider}' failed schema validation: {exc}"
                    ) from exc

                if self._enforce_content_safety:
                    _scan_payload_for_injection(
                        result.data, source=f"{provider}:{capability.capability_id}"
                    )
                if result.status == "ok":
                    consume()

            evidence_ref = result.provenance.source_url or result.provenance.source_id
            self._record_audit(
                request=request,
                provider=provider,
                status=result.status,
                start_time=start,
                authorization_result=auth_result,
                evidence_ref=evidence_ref,
            )
            return result
        except (IntegrationError, PromptInjectionDetectedError) as exc:
            self._record_audit(
                request=request,
                provider=provider,
                status="error",
                start_time=start,
                authorization_result=auth_result,
                error=exc,
            )
            raise
