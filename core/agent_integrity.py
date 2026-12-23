"""Cross-agent integrity rules, driven by governance/agent-registry-policy.yaml.

Each check returns error strings so one load reports every problem. Only
structured fields are checked; free prose is not.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from core.config import REPO_ROOT
from core.exceptions import RegistryError

if TYPE_CHECKING:
    from core.agent_registry import AgentDefinition

DEFAULT_POLICY_PATH = REPO_ROOT / "governance" / "agent-registry-policy.yaml"
ORCHESTRATION_TOOL = "subagent_orchestration"
_AGENT_REF = re.compile(r"`(agent-[a-z0-9]+(?:-[a-z0-9]+)*)`")
_VERSION = re.compile(r"\d+\.\d+\.\d+")


def read_mapping(path: Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise RegistryError(f"{path} could not be read as YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise RegistryError(f"{path} must be a YAML mapping")
    return data


def is_str_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) and v for v in value)


@dataclass(frozen=True)
class AgentPolicy:
    statuses: frozenset[str]
    non_delegable_statuses: frozenset[str]
    external_actors: Mapping[str, Mapping[str, Any]]
    authority_levels: Mapping[str, Mapping[str, Any]]
    drive_layers: frozenset[str]
    tools: Mapping[str, Mapping[str, Any]]

    @property
    def humans(self) -> frozenset[str]:
        return frozenset(k for k, v in self.external_actors.items() if v.get("kind") == "human")

    @classmethod
    def load(cls, path: Path = DEFAULT_POLICY_PATH) -> AgentPolicy:
        """Load the policy and its referenced files. Any gap is an error."""
        raw = read_mapping(path)
        root = path.resolve().parent.parent
        contract = read_mapping(path.parent / "permission-contract.yaml")
        try:
            policy = cls(
                statuses=frozenset(raw["statuses"]),
                non_delegable_statuses=frozenset(raw["non_delegable_statuses"]),
                external_actors=dict(raw["external_actors"]),
                authority_levels=dict(raw["authority_levels"]),
                drive_layers=frozenset(contract["drive_layers"]),
                tools=dict(raw["tools"]),
            )
            for tool, spec in policy.tools.items():
                if spec["status"] not in {"active", "deprecated"}:
                    raise RegistryError(f"{path}: tool '{tool}' has invalid status '{spec['status']}'")
            for actor, spec in policy.external_actors.items():
                if not spec.get("reason"):
                    raise RegistryError(f"{path}: external actor '{actor}' has no reason")
                if spec["kind"] == "skill" and not (root / spec["skill_path"]).is_file():
                    raise RegistryError(f"{path}: external actor '{actor}' skill file is missing")
            for level, spec in policy.authority_levels.items():
                unknown = [
                    s
                    for s in spec["drive_scopes"]
                    if s != "Phonics Planet OS/" and s not in policy.drive_layers
                ]
                if unknown:
                    raise RegistryError(f"{path}: level '{level}' names unknown Drive layers {unknown}")
                for key in ("may_delegate", "tools", "required_prohibitions", "required_owner_approvals"):
                    spec[key]
        except (KeyError, TypeError, AttributeError, ValueError) as exc:
            raise RegistryError(f"{path} is malformed: {exc!r}") from exc
        return policy


def check_metadata(agent: AgentDefinition, policy: AgentPolicy) -> list[str]:
    who = f"Agent '{agent.agent_id}'"
    errors = []
    if agent.agent_id != f"agent-{agent.directory.name}":
        errors.append(f"{who} ID does not match directory '{agent.directory.name}'")
    if agent.status not in policy.statuses:
        errors.append(f"{who} has invalid status '{agent.status}'")
    if agent.authority_level not in policy.authority_levels:
        errors.append(f"{who} has unknown authority_level '{agent.authority_level}'")
    if not _VERSION.fullmatch(agent.version):
        errors.append(f"{who} version '{agent.version}' is not MAJOR.MINOR.PATCH")
    return errors


def check_hierarchy(agents: Mapping[str, AgentDefinition], policy: AgentPolicy) -> list[str]:
    errors = []
    roots = [a for a in agents.values() if a.reports_to in policy.humans]
    if len(roots) != 1:
        errors.append(f"Hierarchy needs exactly one agent reporting to a human, found {len(roots)}")
    orchestrators = [a for a in agents.values() if a.authority_level == "orchestrator"]
    if len(orchestrators) != 1 or orchestrators != roots:
        errors.append("Hierarchy needs exactly one orchestrator, and it must be the root")
    for agent in orchestrators:
        if agent.status != "active":
            errors.append(f"Orchestrator '{agent.agent_id}' must be active, not '{agent.status}'")

    for agent in agents.values():
        who = f"Agent '{agent.agent_id}'"
        if agent.reports_to not in agents and agent.reports_to not in policy.humans:
            errors.append(f"{who} reports_to unknown actor '{agent.reports_to}'")
            continue
        seen = {agent.agent_id}
        current = agent.reports_to
        while current in agents:
            if current in seen:
                errors.append(f"{who} is in a reports_to cycle and has no path to a human")
                break
            seen.add(current)
            current = agents[current].reports_to
    return errors


def check_delegation(agents: Mapping[str, AgentDefinition], policy: AgentPolicy) -> list[str]:
    errors = []
    for agent in agents.values():
        who = f"Agent '{agent.agent_id}'"
        level = policy.authority_levels.get(agent.authority_level, {})
        may_delegate = bool(level.get("may_delegate"))
        if not may_delegate and (
            ORCHESTRATION_TOOL in agent.authorized_tools or agent.orchestration_targets
        ):
            errors.append(f"{who} is not allowed to delegate")

        reports = {
            a.agent_id
            for a in agents.values()
            if a.reports_to == agent.agent_id and a.status == "active"
        }
        for target in agent.orchestration_targets:
            if target not in agents:
                errors.append(f"{who} references unknown orchestration target '{target}'")
                continue
            if agents[target].reports_to != agent.agent_id:
                errors.append(f"{who} delegates to '{target}', which is not a direct report")
            if agents[target].status in policy.non_delegable_statuses:
                errors.append(f"{who} delegates to {agents[target].status} agent '{target}'")
        if may_delegate:
            for missing in sorted(reports - set(agent.orchestration_targets)):
                errors.append(f"{who} does not list active direct report '{missing}' as a target")

    state: dict[str, int] = {}

    def visit(node: str) -> None:
        state[node] = 1
        for target in agents[node].orchestration_targets:
            if state.get(target) == 1:
                errors.append(f"Delegation cycle through '{node}' -> '{target}'")
            elif target in agents and target not in state:
                visit(target)
        state[node] = 2

    for agent_id in sorted(agents):
        if agent_id not in state:
            visit(agent_id)
    return errors


def check_authority(
    agent: AgentDefinition, tools: Mapping[str, Any], policy: AgentPolicy
) -> list[str]:
    level = policy.authority_levels.get(agent.authority_level)
    if level is None:
        return []
    who = f"Agent '{agent.agent_id}'"
    errors = []

    for name, spec in tools.items():
        if name not in policy.tools:
            errors.append(f"{who} tool '{name}' is not defined in the registry policy")
        elif policy.tools[name]["status"] == "deprecated":
            errors.append(f"{who} uses deprecated tool '{name}'")
        allowed = level["tools"].get(name)
        if allowed is None:
            errors.append(f"{who} tool '{name}' is not allowed for level '{agent.authority_level}'")
            continue
        if not isinstance(spec, dict) or not is_str_list(spec.get("permissions")):
            errors.append(f"{who} tool '{name}' needs a list of permissions")
            continue
        for verb in sorted(set(spec["permissions"]) - set(allowed["permissions"])):
            errors.append(f"{who} tool '{name}' has unauthorized permission '{verb}'")
        restrictions = spec.get("restrictions") or []
        for needed in allowed.get("required_restrictions", []):
            if needed not in restrictions:
                errors.append(f"{who} tool '{name}' is missing restriction '{needed}'")

        if name == "google_drive":
            scope = spec.get("scope")
            scopes = [scope] if isinstance(scope, str) else scope
            if not is_str_list(scopes):
                errors.append(f"{who} tool 'google_drive' needs a scope")
                continue
            for entry in scopes:
                layer = entry if entry == "Phonics Planet OS/" else entry.split("/")[0]
                if layer not in level["drive_scopes"] or ".." in entry.split("/"):
                    errors.append(f"{who} Drive scope '{entry}' is not allowed")

    for category, spellings in level["required_prohibitions"].items():
        if not set(spellings) & set(agent.prohibited_actions):
            errors.append(f"{who} is missing a '{category}' prohibition")
    for category, spellings in level["required_owner_approvals"].items():
        if not set(spellings) & set(agent.owner_approval_required):
            errors.append(f"{who} is missing a '{category}' owner approval")
    return errors


def check_workflows(agent_id: str, data: Mapping[str, Any], seen: dict[str, str]) -> list[str]:
    who = f"Agent '{agent_id}'"
    errors = []
    for key in ("assigned_workflows", "owned_workflows"):
        entries = data.get(key)
        if entries is None:
            continue
        if not isinstance(entries, list):
            errors.append(f"{who} {key} must be a list")
            continue
        for entry in entries:
            wf_id = entry.get("id") if isinstance(entry, dict) else None
            if not isinstance(wf_id, str) or not wf_id:
                errors.append(f"{who} has a workflow without an id in {key}")
                continue
            if not is_str_list(entry.get("steps")) or not entry["steps"]:
                errors.append(f"{who} workflow '{wf_id}' has no steps")
            if wf_id in seen:
                errors.append(f"{who} workflow '{wf_id}' is already defined by '{seen[wf_id]}'")
            seen.setdefault(wf_id, agent_id)
    if not data.get("assigned_workflows") and not data.get("owned_workflows"):
        errors.append(f"{who} declares no workflows")
    return errors


def check_documents(
    agents: Mapping[str, AgentDefinition],
    policy: AgentPolicy,
    required_files: tuple[str, ...],
) -> list[str]:
    errors = []
    for agent in agents.values():
        who = f"Agent '{agent.agent_id}'"
        identity = agent.identity_path.read_text(encoding="utf-8")

        declared = re.findall(r"\*\*Identifier:\*\*\s*`([^`]+)`", identity)
        if declared != [agent.agent_id]:
            errors.append(f"{who} IDENTITY.md Identifier line does not match frontmatter")

        line = re.search(r"\*\*Reports To:\*\*(.*)", identity)
        expected = (
            "Business Owner" if agent.reports_to in policy.humans else f"`{agent.reports_to}`"
        )
        if line is None or expected not in line.group(1):
            errors.append(f"{who} IDENTITY.md 'Reports To' does not match frontmatter")

        section = re.search(r"\*\*Direct Reports[^\n]*\n((?:[ \t]+-[^\n]*\n)+)", identity)
        listed = set(_AGENT_REF.findall(section.group(1))) if section else set()
        actual = {
            a.agent_id
            for a in agents.values()
            if a.reports_to == agent.agent_id and a.status == "active"
        }
        if listed != actual:
            errors.append(f"{who} IDENTITY.md direct reports differ from reports_to declarations")

        readme = (agent.directory / "README.md").read_text(encoding="utf-8")
        for name in required_files:
            if name != "README.md" and f"](./{name})" not in readme:
                errors.append(f"{who} README.md does not link {name}")

        for doc in sorted(agent.directory.glob("*.md")):
            for ref in sorted(set(_AGENT_REF.findall(doc.read_text(encoding="utf-8")))):
                if ref not in agents:
                    errors.append(f"{who} {doc.name} references unregistered agent '{ref}'")
    return errors
