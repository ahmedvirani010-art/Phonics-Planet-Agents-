"""Lightweight metadata registry indexing Phonics Planet agent definitions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from core.config import REPO_ROOT
from core.exceptions import RegistryError

DEFAULT_AGENTS_DIR = REPO_ROOT / "agents"
REQUIRED_AGENT_FILES: tuple[str, ...] = (
    "IDENTITY.md",
    "SOUL.md",
    "AGENTS.md",
    "RESPONSIBILITIES.md",
    "MEMORY.md",
    "TOOLS.yaml",
    "WORKFLOWS.yaml",
    "EVALUATION.md",
    "README.md",
)
REQUIRED_FRONTMATTER_KEYS: frozenset[str] = frozenset(
    {
        "id",
        "name",
        "version",
        "status",
        "reports_to",
        "department",
        "phase",
        "authority_level",
        "memory_provider",
    }
)
KNOWN_EXTERNAL_ACTORS: frozenset[str] = frozenset(
    {
        "owner",
        "skill-educational-quality-assurance",
    }
)


def parse_frontmatter(md_path: Path) -> dict[str, Any]:
    """Parse YAML frontmatter from an agent Markdown file."""
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise RegistryError(f"{md_path} missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise RegistryError(f"{md_path} has unterminated YAML frontmatter")
    try:
        parsed = yaml.safe_load(text[4:end]) or {}
    except yaml.YAMLError as exc:
        raise RegistryError(f"{md_path} has invalid YAML frontmatter: {exc}") from exc
    if not isinstance(parsed, dict):
        raise RegistryError(f"{md_path} YAML frontmatter must be a mapping")
    return parsed


@dataclass(frozen=True)
class AgentDefinition:
    """Normalized metadata for a Phonics Planet agent (references instruction files without duplicating prose)."""

    agent_id: str
    name: str
    version: str
    status: str
    reports_to: str
    department: str
    phase: int
    authority_level: str
    memory_provider: str
    directory: Path
    authorized_tools: tuple[str, ...]
    prohibited_actions: tuple[str, ...]
    assigned_workflows: tuple[str, ...]
    owner_approval_required: tuple[str, ...]
    orchestration_targets: tuple[str, ...] = ()

    @property
    def identity_path(self) -> Path:
        return self.directory / "IDENTITY.md"

    @property
    def instructions_path(self) -> Path:
        return self.directory / "AGENTS.md"

    @property
    def memory_protocol_path(self) -> Path:
        return self.directory / "MEMORY.md"


class AgentRegistry:
    """In-memory index of registered Phonics Planet agents with referential integrity checks."""

    def __init__(self, agents: dict[str, AgentDefinition]) -> None:
        self._agents = dict(agents)

    @classmethod
    def from_directory(cls, agents_dir: Path = DEFAULT_AGENTS_DIR) -> AgentRegistry:
        if not agents_dir.is_dir():
            raise RegistryError(f"Agents directory not found: {agents_dir}")

        agents: dict[str, AgentDefinition] = {}
        for agent_dir in sorted(p for p in agents_dir.iterdir() if p.is_dir()):
            for req in REQUIRED_AGENT_FILES:
                if not (agent_dir / req).is_file():
                    raise RegistryError(f"Agent '{agent_dir.name}' missing required file '{req}'")

            fm = parse_frontmatter(agent_dir / "IDENTITY.md")
            missing = REQUIRED_FRONTMATTER_KEYS - set(fm.keys())
            if missing:
                raise RegistryError(
                    f"Agent '{agent_dir.name}' IDENTITY.md missing frontmatter keys: {sorted(missing)}"
                )

            agent_id = str(fm["id"])
            if agent_id in agents:
                raise RegistryError(f"Duplicate agent ID detected: '{agent_id}'")

            tools_data = yaml.safe_load((agent_dir / "TOOLS.yaml").read_text(encoding="utf-8")) or {}
            if tools_data.get("agent_id") != agent_id:
                raise RegistryError(
                    f"{agent_dir / 'TOOLS.yaml'} agent_id '{tools_data.get('agent_id')}' "
                    f"does not match IDENTITY.md id '{agent_id}'"
                )

            wf_data = yaml.safe_load((agent_dir / "WORKFLOWS.yaml").read_text(encoding="utf-8")) or {}
            if wf_data.get("agent_id") != agent_id:
                raise RegistryError(
                    f"{agent_dir / 'WORKFLOWS.yaml'} agent_id '{wf_data.get('agent_id')}' "
                    f"does not match IDENTITY.md id '{agent_id}'"
                )

            auth_tools = tools_data.get("authorized_tools") or {}
            orch_targets = tuple(
                (auth_tools.get("subagent_orchestration") or {}).get("targets") or ()
            )
            assigned_wfs = tuple(
                w["id"] for w in (wf_data.get("assigned_workflows") or []) if isinstance(w, dict) and "id" in w
            )

            agents[agent_id] = AgentDefinition(
                agent_id=agent_id,
                name=str(fm["name"]),
                version=str(fm["version"]),
                status=str(fm["status"]),
                reports_to=str(fm["reports_to"]),
                department=str(fm["department"]),
                phase=int(fm["phase"]),
                authority_level=str(fm["authority_level"]),
                memory_provider=str(fm["memory_provider"]),
                directory=agent_dir.resolve(),
                authorized_tools=tuple(sorted(auth_tools.keys())),
                prohibited_actions=tuple(tools_data.get("prohibited_tools_or_actions") or ()),
                assigned_workflows=assigned_wfs,
                owner_approval_required=tuple(fm.get("owner_approval_required") or ()),
                orchestration_targets=orch_targets,
            )

        registry = cls(agents)
        registry.validate_references()
        return registry

    def validate_references(self) -> None:
        """Verify all reports_to and orchestration_targets refer to registered agents or known actors."""
        valid_actors = set(self._agents.keys()) | KNOWN_EXTERNAL_ACTORS
        for agent in self._agents.values():
            if agent.reports_to not in valid_actors:
                raise RegistryError(
                    f"Agent '{agent.agent_id}' reports_to unknown actor '{agent.reports_to}'"
                )
            for target in agent.orchestration_targets:
                if target not in self._agents:
                    raise RegistryError(
                        f"Agent '{agent.agent_id}' references unknown orchestration target '{target}'"
                    )

    def get(self, agent_id: str) -> AgentDefinition:
        if agent_id not in self._agents:
            raise RegistryError(f"Unknown agent ID: '{agent_id}'")
        return self._agents[agent_id]

    def is_known_actor(self, actor_id: str) -> bool:
        return actor_id in self._agents or actor_id in KNOWN_EXTERNAL_ACTORS

    def list_agents(self) -> tuple[AgentDefinition, ...]:
        return tuple(self._agents[k] for k in sorted(self._agents.keys()))

    def __len__(self) -> int:
        return len(self._agents)
