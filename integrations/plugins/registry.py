"""Plugin manifest discovery and validation for Phonics Planet external integrations."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.config import REPO_ROOT
from core.exceptions import PluginError

DEFAULT_PLUGINS_DIR = REPO_ROOT / ".agents" / "plugins"


@dataclass(frozen=True)
class McpServerConfig:
    """Validated MCP server entry from mcp_config.json."""

    name: str
    command: str
    args: tuple[str, ...]


@dataclass(frozen=True)
class PluginDefinition:
    """Validated metadata and MCP server configuration for an installed plugin."""

    name: str
    description: str
    homepage: str
    directory: Path
    servers: tuple[McpServerConfig, ...]
    status: str = "active"


class PluginRegistry:
    """Discovers and validates plugin manifests under .agents/plugins/."""

    def __init__(self, plugins: dict[str, PluginDefinition]) -> None:
        self._plugins = dict(plugins)

    @classmethod
    def from_directory(cls, plugins_dir: Path = DEFAULT_PLUGINS_DIR) -> PluginRegistry:
        if not plugins_dir.is_dir():
            return cls({})

        plugins: dict[str, PluginDefinition] = {}
        for plugin_dir in sorted(p for p in plugins_dir.iterdir() if p.is_dir()):
            manifest_path = plugin_dir / "plugin.json"
            mcp_path = plugin_dir / "mcp_config.json"
            if not manifest_path.is_file() or not mcp_path.is_file():
                raise PluginError(
                    f"Plugin '{plugin_dir.name}' must contain both plugin.json and mcp_config.json"
                )

            try:
                manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
                mcp_cfg: dict[str, Any] = json.loads(mcp_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise PluginError(f"Invalid JSON in plugin '{plugin_dir.name}': {exc}") from exc

            name = str(manifest.get("name") or "").strip()
            if not name:
                raise PluginError(f"{manifest_path} missing required 'name'")
            status = str(manifest.get("status", "active"))
            if status not in {"active", "deprecated"}:
                raise PluginError(f"{manifest_path} has invalid status '{status}'")
            if name in plugins:
                raise PluginError(f"Duplicate plugin name: '{name}'")

            raw_servers = mcp_cfg.get("mcpServers")
            if not isinstance(raw_servers, dict) or not raw_servers:
                raise PluginError(f"{mcp_path} must define a non-empty 'mcpServers' object")

            servers: list[McpServerConfig] = []
            for server_name, spec in sorted(raw_servers.items()):
                if not isinstance(spec, dict) or not spec.get("command"):
                    raise PluginError(f"MCP server '{server_name}' in {mcp_path} missing 'command'")
                args = tuple(str(a) for a in (spec.get("args") or ()))
                servers.append(
                    McpServerConfig(name=server_name, command=str(spec["command"]), args=args)
                )

            plugins[name] = PluginDefinition(
                name=name,
                description=str(manifest.get("description") or ""),
                homepage=str(manifest.get("homepage") or ""),
                directory=plugin_dir.resolve(),
                servers=tuple(servers),
                status=status,
            )

        return cls(plugins)

    def get(self, name: str) -> PluginDefinition:
        if name not in self._plugins:
            raise PluginError(f"Unknown plugin: '{name}'")
        plugin = self._plugins[name]
        if plugin.status == "deprecated":
            raise PluginError(f"Plugin '{name}' is deprecated")
        return plugin

    def list_plugins(self) -> tuple[PluginDefinition, ...]:
        return tuple(self._plugins[name] for name in sorted(self._plugins))

    def __len__(self) -> int:
        return len(self._plugins)
