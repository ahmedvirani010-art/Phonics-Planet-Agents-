"""Lightweight metadata registry indexing Phonics Planet agent definitions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from core.agent_integrity import (
    DEFAULT_POLICY_PATH,
    ORCHESTRATION_TOOL,
    AgentPolicy,
    check_authority,
    check_delegation,
    check_documents,
    check_hierarchy,
    check_metadata,
    check_workflows,
    is_str_list,
    read_mapping,
)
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


def _external_actors() -> frozenset[str]:
    try:
        return frozenset(AgentPolicy.load().external_actors)
    except RegistryError:
        return frozenset()  # fail closed; from_directory reports the reason


KNOWN_EXTERNAL_ACTORS: frozenset[str] = _external_actors()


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


def _load_agent(
    agent_dir: Path,
) -> tuple[AgentDefinition, dict[str, Any], dict[str, Any]]:
    """Parse one agent directory, rejecting missing files and wrong types."""
    for req in REQUIRED_AGENT_FILES:
        if not (agent_dir / req).is_file():
            raise RegistryError(f"Agent '{agent_dir.name}' missing required file '{req}'")

    fm = parse_frontmatter(agent_dir / "IDENTITY.md")
    missing = REQUIRED_FRONTMATTER_KEYS - set(fm.keys())
    if missing:
        raise RegistryError(
            f"Agent '{agent_dir.name}' IDENTITY.md missing frontmatter keys: {sorted(missing)}"
        )
    for key in sorted(REQUIRED_FRONTMATTER_KEYS - {"phase"}):
        if not isinstance(fm[key], str) or not fm[key]:
            raise RegistryError(f"Agent '{agent_dir.name}' frontmatter '{key}' must be text")
    if type(fm["phase"]) is not int or fm["phase"] < 1:
        raise RegistryError(f"Agent '{agent_dir.name}' frontmatter 'phase' must be a positive integer")
    approvals = fm.get("owner_approval_required")
    if not is_str_list(approvals):
        raise RegistryError(f"Agent '{agent_dir.name}' 'owner_approval_required' must be a list")

    agent_id = fm["id"]
    tools_data = read_mapping(agent_dir / "TOOLS.yaml")
    wf_data = read_mapping(agent_dir / "WORKFLOWS.yaml")
    for name, data in (("TOOLS.yaml", tools_data), ("WORKFLOWS.yaml", wf_data)):
        if data.get("agent_id") != agent_id:
            raise RegistryError(
                f"{agent_dir / name} agent_id '{data.get('agent_id')}' "
                f"does not match IDENTITY.md id '{agent_id}'"
            )

    tools = tools_data.get("authorized_tools")
    if not isinstance(tools, dict):
        raise RegistryError(f"Agent '{agent_id}' authorized_tools must be a mapping")
    prohibited = tools_data.get("prohibited_tools_or_actions")
    if not is_str_list(prohibited):
        raise RegistryError(f"Agent '{agent_id}' prohibited_tools_or_actions must be a list")
    orchestration = tools.get(ORCHESTRATION_TOOL) or {}
    targets = orchestration.get("targets", []) if isinstance(orchestration, dict) else None
    if not is_str_list(targets):
        raise RegistryError(f"Agent '{agent_id}' orchestration targets must be a list")

    workflows = tuple(
        w["id"]
        for key in ("assigned_workflows", "owned_workflows")
        if isinstance(wf_data.get(key), list)
        for w in wf_data[key]
        if isinstance(w, dict) and isinstance(w.get("id"), str)
    )
    definition = AgentDefinition(
        agent_id=agent_id,
        name=fm["name"],
        version=fm["version"],
        status=fm["status"],
        reports_to=fm["reports_to"],
        department=fm["department"],
        phase=fm["phase"],
        authority_level=fm["authority_level"],
        memory_provider=fm["memory_provider"],
        directory=agent_dir.resolve(),
        authorized_tools=tuple(sorted(tools)),
        prohibited_actions=tuple(prohibited),
        assigned_workflows=workflows,
        owner_approval_required=tuple(approvals),
        orchestration_targets=tuple(targets),
    )
    return definition, tools, wf_data


class AgentRegistry:
    """In-memory index of registered Phonics Planet agents with referential integrity checks."""

    def __init__(
        self, agents: dict[str, AgentDefinition], *, policy: AgentPolicy | None = None
    ) -> None:
        self._agents = dict(agents)
        self._policy = policy or AgentPolicy.load()

    @classmethod
    def from_directory(
        cls,
        agents_dir: Path = DEFAULT_AGENTS_DIR,
        *,
        policy_path: Path = DEFAULT_POLICY_PATH,
    ) -> AgentRegistry:
        """Load and validate every agent. Raises RegistryError listing all problems."""
        if not agents_dir.is_dir():
            raise RegistryError(f"Agents directory not found: {agents_dir}")
        policy = AgentPolicy.load(policy_path)

        agents: dict[str, AgentDefinition] = {}
        workflow_owners: dict[str, str] = {}
        errors: list[str] = []
        for agent_dir in sorted(p for p in agents_dir.iterdir() if p.is_dir()):
            try:
                agent, tools, workflows = _load_agent(agent_dir)
            except RegistryError as exc:
                errors.append(str(exc))
                continue
            if agent.agent_id in agents:
                errors.append(f"Duplicate agent ID detected: '{agent.agent_id}'")
                continue
            agents[agent.agent_id] = agent
            errors += check_metadata(agent, policy)
            errors += check_authority(agent, tools, policy)
            errors += check_workflows(agent.agent_id, workflows, workflow_owners)

        registry = cls(agents, policy=policy)
        errors += registry._reference_errors()
        errors += check_documents(agents, policy, REQUIRED_AGENT_FILES)
        if errors:
            raise RegistryError("\n".join(errors))
        return registry

    def _reference_errors(self) -> list[str]:
        return check_hierarchy(self._agents, self._policy) + check_delegation(
            self._agents, self._policy
        )

    def validate_references(self) -> None:
        """Verify hierarchy and delegation integrity across registered agents."""
        errors = self._reference_errors()
        if errors:
            raise RegistryError("\n".join(errors))

    def get(self, agent_id: str) -> AgentDefinition:
        if agent_id not in self._agents:
            raise RegistryError(f"Unknown agent ID: '{agent_id}'")
        return self._agents[agent_id]

    def is_known_actor(self, actor_id: str) -> bool:
        return actor_id in self._agents or actor_id in self._policy.external_actors

    def is_human(self, actor_id: str | None) -> bool:
        return actor_id in self._policy.humans

    def is_invocable(self, actor_id: str) -> bool:
        """False for agents whose status forbids new work."""
        agent = self._agents.get(actor_id)
        return agent is None or agent.status not in self._policy.non_delegable_statuses

    def list_agents(self) -> tuple[AgentDefinition, ...]:
        return tuple(self._agents[k] for k in sorted(self._agents.keys()))

    def __len__(self) -> int:
        return len(self._agents)
