"""Single application bootstrap wiring all four providers into the canonical ToolRegistry."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.config import AppConfig, load_config
from core.execution_context import ExecutionContext
from integrations.audit import AuditStore, JsonlAuditStore
from integrations.base import HealthStatus, ToolCapability, ToolRequest, ToolResult
from integrations.canva import CanvaAdapter, CanvaMcpClient
from integrations.etsy import EtsyReadOnlyAdapter, EtsyTransport
from integrations.playwright import BrowserRunner, PlaywrightResearchAdapter
from integrations.plugins.registry import PluginRegistry
from integrations.profittree import ProfitTreeAdapter, ProfitTreeMcpClient
from integrations.registry import ToolRegistry
from services.approval_service import ApprovalService
from services.validation_service import ValidationService


@dataclass(frozen=True)
class IntegrationRuntime:
    """Unified runtime entry point ensuring all agent tool calls traverse ToolRegistry."""

    config: AppConfig
    registry: ToolRegistry

    def discover_for_agent(self, agent_id: str) -> tuple[ToolCapability, ...]:
        """Return only the capabilities authorized for the given agent identity."""
        allowed = self.registry._permissions
        return tuple(
            cap
            for cap in self.registry.list_capabilities()
            if agent_id in allowed.get(cap.capability_id, frozenset())
        )

    def execute_tool(
        self,
        context: ExecutionContext,
        capability_id: str,
        arguments: dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
        timeout_seconds: float = 30.0,
        approval_record_id: str | None = None,
        approval_record: dict[str, Any] | None = None,
    ) -> ToolResult:
        """Execute a governed tool call propagating agent identity, task_id, and correlation_id."""
        request = ToolRequest(
            capability_id=capability_id,
            agent_id=context.agent_id,
            arguments=dict(arguments or {}),
            task_id=context.task_id,
            idempotency_key=idempotency_key,
            timeout_seconds=timeout_seconds,
            approval_record_id=approval_record_id,
            approval_record=approval_record,
            correlation_id=context.correlation_id,
        )
        return self.registry.invoke(request)

    def health_report(self) -> dict[str, HealthStatus]:
        """Return health status for all registered provider adapters."""
        return self.registry.health_report()


def bootstrap_integrations(
    config: AppConfig | None = None,
    *,
    etsy_transport: EtsyTransport | None = None,
    etsy_token_refresher: Callable[[str], str] | None = None,
    etsy_token_store: Callable[[str, str | None, float | None], None] | None = None,
    playwright_runner: BrowserRunner | None = None,
    playwright_dns_resolver: Callable[[str], list[str]] | None = None,
    canva_client: CanvaMcpClient | None = None,
    profittree_client: ProfitTreeMcpClient | None = None,
    approval_service: ApprovalService | None = None,
    approval_loader: Callable[[str], dict[str, Any] | None] | None = None,
    approval_checker: Callable[[ToolRequest, ToolCapability], bool] | None = None,
    audit_store: AuditStore | None = None,
    plugin_registry: PluginRegistry | None = None,
    validation_service: ValidationService | None = None,
) -> IntegrationRuntime:
    """Instantiate and register all four provider adapters into one canonical ToolRegistry."""
    resolved_config = config or load_config()
    resolved_audit_store = audit_store
    if resolved_audit_store is None and resolved_config.integration_audit_log_path:
        resolved_audit_store = JsonlAuditStore(Path(resolved_config.integration_audit_log_path))

    registry = ToolRegistry(
        validation_service=validation_service,
        approval_service=approval_service,
        approval_loader=approval_loader,
        approval_checker=approval_checker,
        plugin_registry=plugin_registry,
        audit_store=resolved_audit_store,
        extra_secrets=resolved_config.secret_values(),
    )

    registry.register(
        EtsyReadOnlyAdapter.from_config(
            resolved_config,
            transport=etsy_transport,
            token_refresher=etsy_token_refresher,
            token_store=etsy_token_store,
        )
    )
    registry.register(
        PlaywrightResearchAdapter.from_config(
            resolved_config,
            runner=playwright_runner,
            dns_resolver=playwright_dns_resolver,
        )
    )
    registry.register(CanvaAdapter(client=canva_client))
    registry.register(ProfitTreeAdapter(client=profittree_client))

    return IntegrationRuntime(config=resolved_config, registry=registry)
