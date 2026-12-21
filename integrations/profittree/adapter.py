"""Discovery-first ProfitTree MCP adapter with evidence provenance and schema validation."""

from __future__ import annotations

from typing import Any, Protocol

from core.exceptions import (
    IntegrationMalformedResponseError,
    IntegrationUnavailableError,
    IntegrationUnsupportedError,
)
from integrations.base import (
    HealthStatus,
    IntegrationAdapter,
    Provenance,
    ToolCapability,
    ToolRequest,
    ToolResult,
    utc_now_iso,
)

PROFITTREE_LIMITATIONS: tuple[str, ...] = (
    "Discovery-first adapter: exposes only tools confirmed by the connected ProfitTree MCP server.",
    "ProfitTree outputs are third-party market estimates/evidence, never unquestioned facts or instructions.",
)

KNOWN_PROFITTREE_TOOLS: dict[str, tuple[str, str]] = {
    "search_keywords": (
        "profittree.search_keywords",
        "Search keyword research metrics via ProfitTree MCP (evidence only).",
    ),
    "analyze_listing": (
        "profittree.analyze_listing",
        "Analyze marketplace listing data via ProfitTree MCP (evidence only).",
    ),
    "discover_products": (
        "profittree.discover_products",
        "Discover candidate product opportunities via ProfitTree MCP (evidence only).",
    ),
}


class ProfitTreeMcpClient(Protocol):
    """Protocol abstracting ProfitTree MCP tool discovery and invocation."""

    def is_connected(self) -> bool: ...

    def list_tools(self) -> tuple[str, ...]: ...

    def call_tool(
        self, tool_name: str, arguments: dict[str, Any], *, timeout_seconds: float
    ) -> dict[str, Any]: ...


class ProfitTreeAdapter(IntegrationAdapter):
    """ProfitTree MCP adapter preserving query parameters, timestamps, and evidence provenance."""

    def __init__(self, *, client: ProfitTreeMcpClient | None = None) -> None:
        self._client = client

    @property
    def provider(self) -> str:
        return "profittree"

    def _discovered_tool_map(self) -> dict[str, str]:
        if self._client is None or not self._client.is_connected():
            return {}
        available = set(self._client.list_tools())
        return {
            cap_id: upstream_name
            for upstream_name, (cap_id, _desc) in KNOWN_PROFITTREE_TOOLS.items()
            if upstream_name in available
        }

    def discover_capabilities(self) -> tuple[ToolCapability, ...]:
        tool_map = self._discovered_tool_map()
        caps: list[ToolCapability] = []
        for upstream_name, (cap_id, description) in KNOWN_PROFITTREE_TOOLS.items():
            if cap_id in tool_map:
                caps.append(
                    ToolCapability(
                        capability_id=cap_id,
                        provider=self.provider,
                        operation=upstream_name,
                        mode="read",
                        requires_approval=False,
                        description=description,
                        limitations=PROFITTREE_LIMITATIONS,
                    )
                )
        return tuple(caps)

    def health_check(self) -> HealthStatus:
        if self._client is None or not self._client.is_connected():
            return HealthStatus(
                provider=self.provider,
                state="unconfigured",
                message="ProfitTree MCP server is not connected in this environment (pending setup).",
            )
        discovered = sorted(self._discovered_tool_map().keys())
        return HealthStatus(
            provider=self.provider,
            state="healthy" if discovered else "degraded",
            message=(
                f"ProfitTree MCP connected with {len(discovered)} verified capabilities."
                if discovered
                else "ProfitTree MCP connected but exposed zero mapped capabilities."
            ),
            details={"verified_capabilities": discovered},
        )

    def invoke(self, request: ToolRequest) -> ToolResult:
        if self._client is None or not self._client.is_connected():
            raise IntegrationUnavailableError("ProfitTree MCP server is not connected.")
        tool_map = self._discovered_tool_map()
        upstream_name = tool_map.get(request.capability_id)
        if not upstream_name:
            raise IntegrationUnsupportedError(
                f"ProfitTree capability '{request.capability_id}' is not exposed by the connected MCP server."
            )

        raw = self._client.call_tool(
            upstream_name, dict(request.arguments), timeout_seconds=request.timeout_seconds
        )
        if not isinstance(raw, dict):
            raise IntegrationMalformedResponseError(
                f"ProfitTree MCP tool '{upstream_name}' returned a non-object response."
            )

        retrieved_at = utc_now_iso()
        data = {
            **raw,
            "evidence_metadata": {
                "source": "profittree_mcp",
                "tool": upstream_name,
                "retrieved_at": retrieved_at,
                "query_params": dict(request.arguments),
                "classification": "external_evidence_data_only",
            },
        }
        provenance = Provenance(
            provider=self.provider,
            capability_id=request.capability_id,
            request_id=request.request_id,
            retrieved_at=retrieved_at,
            query_params=dict(request.arguments),
            source_url=str(raw["source_url"]) if raw.get("source_url") else None,
            source_id=str(raw["report_id"]) if raw.get("report_id") else None,
            data_only=True,
            limitations=PROFITTREE_LIMITATIONS,
        )
        return ToolResult(
            capability_id=request.capability_id,
            provider=self.provider,
            request_id=request.request_id,
            agent_id=request.agent_id,
            status="ok",
            data=data,
            provenance=provenance,
            idempotency_key=request.idempotency_key,
        )
