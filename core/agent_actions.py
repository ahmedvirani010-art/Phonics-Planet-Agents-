"""What each actor may do, read from governance/agent-actions.yaml.

Both Drive clients take their action and working-memory lists from here. Only an
agent whose IDENTITY.md says ``active`` gets its row, so a planned or deprecated
agent is refused everywhere without a second list to maintain.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from core.agent_integrity import is_str_list, read_mapping
from core.config import REPO_ROOT
from core.exceptions import RegistryError

ACTIONS = "governance/agent-actions.yaml"
MEMORY_SERVICE = "memory_service"
DRIVE_CLIENT = "drive_client"
WORKING_MEMORY = "07 - Agent Working Memory"
_UNSCOPED = frozenset({"owner", "agent-chief-of-staff"})


def agent_statuses(agents_dir: Path) -> dict[str, str]:
    """Agent ID to status. An unreadable definition is left out, so it gets no rights."""
    found: dict[str, str] = {}
    for path in sorted(agents_dir.glob("*/IDENTITY.md")):
        head, _, rest = path.read_text(encoding="utf-8").partition("---\n")
        front, end, _ = rest.partition("\n---\n")
        if head or not end:
            continue
        try:
            data = yaml.safe_load(front)
        except yaml.YAMLError:
            continue
        if isinstance(data, dict) and isinstance(data.get("id"), str):
            found[data["id"]] = str(data.get("status"))
    return found


@dataclass(frozen=True)
class ActionTable:
    rows: Mapping[str, Mapping[str, Any]]
    only: Mapping[str, frozenset[str]]
    active: frozenset[str]

    @classmethod
    def load(cls, root: Path = REPO_ROOT) -> ActionTable:
        raw = read_mapping(root / ACTIONS)
        rows = raw.get("actors")
        if not isinstance(rows, dict):
            raise RegistryError(f"{ACTIONS} needs an 'actors' mapping")
        only = {}
        for client in (MEMORY_SERVICE, DRIVE_CLIENT):
            if not is_str_list(raw.get(f"{client}_only")):
                raise RegistryError(f"{ACTIONS} needs a '{client}_only' list")
            only[client] = frozenset(raw[f"{client}_only"])
        for actor, row in rows.items():
            if not isinstance(row, dict) or not is_str_list(row.get("actions")):
                raise RegistryError(f"{ACTIONS}: '{actor}' needs a list of actions")
            if not is_str_list(row.get("drive_client_only", [])):
                raise RegistryError(f"{ACTIONS}: '{actor}' drive_client_only must be a list")
        statuses = agent_statuses(root / "agents")
        active = {
            actor
            for actor, row in rows.items()
            if (statuses.get(actor) if actor.startswith("agent-") else row.get("status", "active"))
            == "active"
        }
        return cls(rows, only, frozenset(active))

    def actions(self, client: str) -> dict[str, frozenset[str]]:
        """Allowed actions per active actor for one client. No row, no rights."""
        other = DRIVE_CLIENT if client == MEMORY_SERVICE else MEMORY_SERVICE
        found = {}
        for actor in sorted(self.active):
            row = self.rows[actor]
            allowed = frozenset(row["actions"]) - self.only[other]
            if client == MEMORY_SERVICE:
                allowed -= frozenset(row.get("drive_client_only", ()))
            if allowed:
                found[actor] = allowed
        return found

    def folders(self, client: str) -> dict[str, str]:
        """Own working-memory folder name of each active actor that may write one."""
        return {
            actor: self.rows[actor]["working_memory"]
            for actor, allowed in self.actions(client).items()
            if "write_own_working_memory" in allowed and "working_memory" in self.rows[actor]
        }

    @property
    def scoped_actors(self) -> frozenset[str]:
        """Every actor below the Chief of Staff, active or not."""
        return frozenset(self.rows) - _UNSCOPED
