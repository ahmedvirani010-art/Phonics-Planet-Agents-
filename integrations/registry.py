"""Canonical tool registry with RBAC, approval gating, schema validation, and audit logging."""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Mapping
from typing import Any

from core.exceptions import (
    IntegrationError,
    IntegrationMalformedResponseError,
    IntegrationPermissionError,
    IntegrationUnsupportedError,
    PromptInjectionDetectedError,
    SchemaValidationError,
)
from core.logging import get_logger, redact_secrets
from integrations.base import (
    AuditRecord,
    HealthStatus,
    IntegrationAdapter,
    ToolCapability,
    ToolRequest,
    ToolResult,
    utc_now_iso,
)
from services.content_safety import inspect_external_content
from services.validation_service import ValidationService

logger = get_logger("integrations.registry")

# Default capability-to-agent authorization map matching governance/permission-contract.yaml.
DEFAULT_CAPABILITY_PERMISSIONS: dict[str, frozenset[str]] = {
    "etsy.get_shop": frozenset(
        {"agent-customer-intelligence", "agent-product-innovation", "agent-seo-marketplace"}
    ),
    "etsy.list_shop_listings": frozenset(
        {"agent-customer-intelligence", "agent-product-innovation", "agent-seo-marketplace"}
    ),
    "etsy.get_listing": frozenset(
        {"agent-customer-intelligence", "agent-product-innovation", "agent-seo-marketplace"}
    ),
    "etsy.get_listing_inventory": frozenset(
        {"agent-customer-intelligence", "agent-product-innovation", "agent-seo-marketplace"}
    ),
    "etsy.search_public_listings": frozenset(
        {"agent-customer-intelligence", "agent-product-innovation", "agent-seo-marketplace"}
    ),
    "playwright.fetch_page": frozenset(
        {
            "agent-customer-intelligence",
            "agent-product-innovation",
            "agent-seo-marketplace",
            "agent-aeo-brand-authority",
            "agent-faceless-marketing",
        }
    ),
    "canva.list_designs": frozenset({"agent-product-innovation", "agent-aeo-brand-authority", "agent-faceless-marketing"}),
    "canva.get_design": frozenset({"agent-product-innovation", "agent-aeo-brand-authority", "agent-faceless-marketing"}),
    "canva.export_design": frozenset({"agent-product-innovation", "agent-aeo-brand-authority", "agent-faceless-marketing"}),
    "canva.create_design": frozenset({"agent-product-innovation", "agent-faceless-marketing"}),
    "profittree.search_keywords": frozenset(
        {"agent-customer-intelligence", "agent-product-innovation", "agent-seo-marketplace"}
    ),
    "profittree.analyze_listing": frozenset(
        {"agent-customer-intelligence", "agent-product-innovation", "agent-seo-marketplace"}
    ),
    "profittree.discover_products": frozenset(
        {"agent-customer-intelligence", "agent-product-innovation", "agent-seo-marketplace"}
    ),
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


class ToolRegistry:
    """Central registry dispatching governed external tool invocations."""

    def __init__(
        self,
        *,
        permissions: Mapping[str, frozenset[str]] | None = None,
        validation_service: ValidationService | None = None,
        approval_checker: Callable[[ToolRequest, ToolCapability], bool] | None = None,
        extra_secrets: tuple[str, ...] = (),
        enforce_content_safety: bool = True,
    ) -> None:
        self._adapters: dict[str, IntegrationAdapter] = {}
        self._capabilities: dict[str, ToolCapability] = {}
        self._permissions: dict[str, frozenset[str]] = dict(
            DEFAULT_CAPABILITY_PERMISSIONS if permissions is None else permissions
        )
        self._validator = validation_service or ValidationService()
        self._approval_checker = approval_checker
        self._extra_secrets = extra_secrets
        self._enforce_content_safety = enforce_content_safety
        self._audit_log: list[AuditRecord] = []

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

    def _record_audit(
        self,
        *,
        request: ToolRequest,
        provider: str,
        status: str,
        start_time: float,
        error: Exception | None = None,
    ) -> None:
        duration_ms = round((time.monotonic() - start_time) * 1000.0, 2)
        error_msg = (
            redact_secrets(str(error), self._extra_secrets) if error is not None else None
        )
        record = AuditRecord(
            request_id=request.request_id,
            agent_id=request.agent_id,
            capability_id=request.capability_id,
            provider=provider,
            status=status,
            duration_ms=duration_ms,
            timestamp=utc_now_iso(),
            approval_record_id=request.approval_record_id,
            error_type=type(error).__name__ if error is not None else None,
            error_message=error_msg,
        )
        self._audit_log.append(record)
        logger.info(
            "tool_invocation %s",
            json.dumps(
                {
                    "request_id": record.request_id,
                    "agent_id": record.agent_id,
                    "capability_id": record.capability_id,
                    "provider": record.provider,
                    "status": record.status,
                    "duration_ms": record.duration_ms,
                }
            ),
        )

    def _check_authorization(self, request: ToolRequest, capability: ToolCapability) -> None:
        allowed_agents = self._permissions.get(capability.capability_id, frozenset())
        if request.agent_id not in allowed_agents:
            raise IntegrationPermissionError(
                f"Agent '{request.agent_id}' is not authorized to invoke "
                f"'{capability.capability_id}'"
            )
        if capability.requires_approval or capability.mode == "write":
            if not request.approval_record_id:
                raise IntegrationPermissionError(
                    f"Capability '{capability.capability_id}' requires explicit approval "
                    "(missing approval_record_id)"
                )
            if self._approval_checker is not None and not self._approval_checker(
                request, capability
            ):
                raise IntegrationPermissionError(
                    f"Approval '{request.approval_record_id}' denied or invalid for "
                    f"'{capability.capability_id}'"
                )

    def invoke(self, request: ToolRequest) -> ToolResult:
        """Authorize, invoke, validate, inspect, and audit a governed tool call."""
        start = time.monotonic()
        provider = "unknown"
        try:
            capability = self.get_capability(request.capability_id)
            provider = capability.provider
            self._check_authorization(request, capability)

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
                _scan_payload_for_injection(result.data, source=f"{provider}:{capability.capability_id}")

            self._record_audit(
                request=request,
                provider=provider,
                status=result.status,
                start_time=start,
            )
            return result
        except (IntegrationError, PromptInjectionDetectedError) as exc:
            self._record_audit(
                request=request,
                provider=provider,
                status="error",
                start_time=start,
                error=exc,
            )
            raise
