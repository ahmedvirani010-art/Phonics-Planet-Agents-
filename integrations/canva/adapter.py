"""Discovery-first Canva connector adapter exposing only verified MCP operations."""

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

CANVA_LIMITATIONS: tuple[str, ...] = (
    "Discovery-first adapter: exposes only operations confirmed by the connected Canva MCP toolset.",
    "Not every Canva UI or REST API operation is guaranteed to be available via the connector.",
)

# Canonical mapping from upstream MCP tool name -> Phonics Planet capability spec.
KNOWN_CANVA_TOOLS: dict[str, tuple[str, str, bool, str]] = {
    "list_designs": (
        "canva.list_designs",
        "read",
        False,
        "List Canva designs accessible to the connected account.",
    ),
    "get_design": (
        "canva.get_design",
        "read",
        False,
        "Retrieve metadata, version, and links for a Canva design.",
    ),
    "export_design": (
        "canva.export_design",
        "read",
        False,
        "Export a Canva design link/asset where supported by the connector.",
    ),
    "create_design": (
        "canva.create_design",
        "write",
        True,
        "Create a new Canva design (approval-gated write operation).",
    ),
}


class CanvaMcpClient(Protocol):
    """Protocol abstracting connected Canva MCP tool discovery and invocation."""

    def is_connected(self) -> bool: ...

    def list_tools(self) -> tuple[str, ...]: ...

    def call_tool(
        self, tool_name: str, arguments: dict[str, Any], *, timeout_seconds: float
    ) -> dict[str, Any]: ...


class CanvaAdapter(IntegrationAdapter):
    """Canva adapter preserving design IDs, source assets, versions, and output links."""

    def __init__(self, *, client: CanvaMcpClient | None = None) -> None:
        self._client = client

    @property
    def provider(self) -> str:
        return "canva"

    def _discovered_tool_map(self) -> dict[str, str]:
        """Return {capability_id: upstream_tool_name} for verified connected tools only."""
        if self._client is None or not self._client.is_connected():
            return {}
        available = set(self._client.list_tools())
        mapping: dict[str, str] = {}
        for upstream_name, (cap_id, _mode, _approval, _desc) in KNOWN_CANVA_TOOLS.items():
            if upstream_name in available:
                mapping[cap_id] = upstream_name
        return mapping

    def discover_capabilities(self) -> tuple[ToolCapability, ...]:
        tool_map = self._discovered_tool_map()
        caps: list[ToolCapability] = []
        for upstream_name, (cap_id, mode, requires_approval, description) in KNOWN_CANVA_TOOLS.items():
            if cap_id in tool_map:
                caps.append(
                    ToolCapability(
                        capability_id=cap_id,
                        provider=self.provider,
                        operation=upstream_name,
                        mode=mode,  # type: ignore[arg-type]
                        requires_approval=requires_approval,
                        description=description,
                        limitations=CANVA_LIMITATIONS,
                    )
                )
        return tuple(caps)

    def health_check(self) -> HealthStatus:
        if self._client is None or not self._client.is_connected():
            return HealthStatus(
                provider=self.provider,
                state="unconfigured",
                message="Canva MCP connector is not connected in this environment (pending setup).",
            )
        discovered = sorted(self._discovered_tool_map().keys())
        return HealthStatus(
            provider=self.provider,
            state="healthy" if discovered else "degraded",
            message=(
                f"Canva MCP connected with {len(discovered)} verified capabilities."
                if discovered
                else "Canva MCP connected but exposed zero mapped capabilities."
            ),
            details={"verified_capabilities": discovered},
        )

    def invoke(self, request: ToolRequest) -> ToolResult:
        if self._client is None or not self._client.is_connected():
            raise IntegrationUnavailableError("Canva MCP connector is not connected.")
        tool_map = self._discovered_tool_map()
        upstream_name = tool_map.get(request.capability_id)
        if not upstream_name:
            raise IntegrationUnsupportedError(
                f"Canva capability '{request.capability_id}' is not exposed by the connected MCP toolset."
            )

        raw = self._client.call_tool(
            upstream_name, dict(request.arguments), timeout_seconds=request.timeout_seconds
        )
        if not isinstance(raw, dict):
            raise IntegrationMalformedResponseError(
                f"Canva MCP tool '{upstream_name}' returned a non-object response."
            )

        design_id = raw.get("design_id") or raw.get("id")
        output_url = raw.get("url") or raw.get("edit_url") or raw.get("export_url")
        lineage = {
            "design_id": design_id,
            "source_assets": raw.get("source_assets", []),
            "version": raw.get("version"),
            "output_url": output_url,
        }
        data = {**raw, "lineage": lineage}

        provenance = Provenance(
            provider=self.provider,
            capability_id=request.capability_id,
            request_id=request.request_id,
            retrieved_at=utc_now_iso(),
            query_params=dict(request.arguments),
            source_url=str(output_url) if output_url else None,
            source_id=str(design_id) if design_id else None,
            data_only=True,
            limitations=CANVA_LIMITATIONS,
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
