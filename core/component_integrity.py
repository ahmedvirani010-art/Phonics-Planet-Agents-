"""Skill, pipeline-contract and exception checks (SYS-04).

Each check returns error strings. Only structured fields and a few explicit
prose forms are checked; free prose is not.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from core.agent_integrity import is_str_list, read_mapping
from core.exceptions import RegistryError
from core.findings import RULES, WAIVABLE
from core.write_policy import REQUIRED_CONTENT

if TYPE_CHECKING:
    from core.agent_registry import AgentRegistry

LIFECYCLES = ("active", "deprecated")
_EXTERNAL_STAGE = re.compile(r"(?:^|_)(?:publish|post|release|upload|spend|purchase|buy|push|live|implementation)(?:_|$)")
MANDATORY_GATES = {
    "5_independent_educational_qa": "mandatory_pass_verdict",
    "8b_gtm_educational_claim_qa": "mandatory_pass_verdict_on_introduced_educational_claims",
    "8c_cos_deliverable_qa": (
        "independent_deliverable_completeness_and_formatting_recheck_before_owner_packet"
    ),
    "9_owner_approval": "explicit_level_3_owner_approval_required",
    "10_authorized_implementation": "verify_apr_scope_version_and_expiry",
}
# WorkflowRunner reads the QA or approval record behind each of these. Every other gate is manual.
RUNTIME_GATES = frozenset(MANDATORY_GATES.values())
STAGE_KEYS = frozenset({
    "stage", "owner", "inputs", "outputs", "depends_on", "skills", "gate", "on_fail",
    "on_missing_or_stale_approval", "conditional", "reviewed_by", "commissioned_by",
    "coordinated_by", "optional_depends_on", "required_records",
})
# Records the runner can look up after a stage. Deliverable types come from the write policy.
RECORD_KINDS = frozenset({"evidence", "decision", *REQUIRED_CONTENT})
HALT_ROUTE = "halt_and_mark_owner_action_required"
# These stages review several upstream stages, so the route names a role, not one stage.
NAMED_ROUTES = {
    "8b_gtm_educational_claim_qa": "return_to_offending_gtm_stage_and_block_owner_approval",
    "8c_cos_deliverable_qa": "return_to_author_and_block_owner_escalation",
}
EXCEPTION_KINDS = ("unused-skill", "no-runtime-caller", "unused-plugin", "declarative-workflow-steps",
                   "finding")
_SKILL_MENTION = re.compile(
    r"(?:[Ii]nvoke `([a-z]+(?:-[a-z]+)+)`|`([a-z]+(?:-[a-z]+)+)` skill\b)"
)
_BACKTICKED = re.compile(r"`([a-z]+(?:-[a-z]+)+)`")


def _frontmatter(path: Path) -> dict[str, Any]:
    match = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", path.read_text(encoding="utf-8"), re.DOTALL)
    try:
        data = yaml.safe_load(match.group(1)) if match else None
    except yaml.YAMLError:
        data = None
    if not isinstance(data, dict):
        raise RegistryError(f"{path} has no readable frontmatter")
    return data


def load_skills(root: Path) -> tuple[dict[str, dict[str, Any]], list[str]]:
    skills: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    for path in sorted((root / "skills").rglob("SKILL.md")):
        try:
            meta = _frontmatter(path)
        except RegistryError as exc:
            errors.append(str(exc))
            continue
        name = path.parent.name
        if meta.get("name") != name:
            errors.append(f"Skill '{name}' frontmatter name does not match its directory")
        if name in skills:
            errors.append(f"Duplicate skill name '{name}'")
        if not re.fullmatch(r"\d+\.\d+\.\d+", str(meta.get("version"))):
            errors.append(f"Skill '{name}' version is not MAJOR.MINOR.PATCH")
        if meta.get("status", "active") not in LIFECYCLES:
            errors.append(f"Skill '{name}' has invalid status '{meta.get('status')}'")
        skills[name] = meta
    return skills, errors


def schema_entries(root: Path) -> dict[str, dict[str, Any]]:
    return read_mapping(root / "schemas" / "schema-versions.yaml")["schemas"]


def required_fields(root: Path, schema: str) -> set[str]:
    """Fields every record of a schema must have, including the shared envelope."""
    data = json.loads((root / "schemas" / f"{schema}.schema.json").read_text(encoding="utf-8"))
    found = set(data.get("required") or ())
    for part in data.get("allOf") or ():
        name, _, pointer = str(part.get("$ref", "")).partition("#")
        if name != "_base.schema.json":
            continue
        node = json.loads((root / "schemas" / name).read_text(encoding="utf-8"))
        for key in pointer.strip("/").split("/"):
            node = node[key]
        found |= set(node.get("required") or ())
    return found


def check_skills(
    skills: Mapping[str, Mapping[str, Any]], registry: AgentRegistry
) -> list[str]:
    errors = []
    orchestrators = [
        a.agent_id for a in registry.list_agents() if a.authority_level == "orchestrator"
    ]
    for name, meta in skills.items():
        for key in ("description", "scope"):
            if not meta.get(key):
                errors.append(f"Skill '{name}' is missing frontmatter key '{key}'")
        if meta.get("scope") == "independent_on_demand" and (
            meta.get("commissioned_by") != orchestrators
        ):
            errors.append(f"Skill '{name}' is independent but not commissioned by {orchestrators}")
        allowed = meta.get("allowed_agents")
        if not is_str_list(allowed) or not allowed:
            errors.append(f"Skill '{name}' needs a non-empty allowed_agents list")
            continue
        for actor in allowed:
            if not registry.is_known_actor(actor):
                errors.append(f"Skill '{name}' allows unknown actor '{actor}'")
        if meta.get("scope") == "orchestrator_only" and allowed != orchestrators:
            errors.append(f"Skill '{name}' is orchestrator_only but allows {allowed}")
    return errors


def check_agent_skills(root: Path, skills: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Skills named in each agent's WORKFLOWS.yaml must exist and allow that agent."""
    errors = []
    for path in sorted((root / "agents").glob("*/WORKFLOWS.yaml")):
        data = read_mapping(path)
        where = path.relative_to(root).as_posix()
        agent = data.get("agent_id")
        named = list(data.get("skills") or ())
        for key in ("owned_workflows", "assigned_workflows"):
            for flow in data.get(key) or ():
                named += flow.get("skills") or ()
        for skill in sorted(set(named)):
            if skill not in skills:
                errors.append(f"{where} references missing skill '{skill}'")
            elif agent not in (skills[skill].get("allowed_agents") or ()):
                errors.append(f"{where} skill '{skill}' is not allowed for '{agent}'")
    return errors


def check_contract(root: Path, known_agents: Collection[str]) -> list[str]:
    """Drive folders and action allowlist agree with the permission contract."""
    where = "governance/permission-contract.yaml"
    layers = set(read_mapping(root / where).get("drive_layers") or ())
    errors = []
    if "00 - Master Index and Context" not in layers:
        errors.append(f"{where} must define '00 - Master Index and Context'")
    for folder in sorted(p for p in (root / "agents").iterdir() if p.is_dir()):
        agent = _frontmatter(folder / "IDENTITY.md").get("id")
        if agent not in known_agents:
            errors.append(f"agents/{folder.name}/IDENTITY.md: '{agent}' has no action allowlist")
        guide = folder / "AGENTS.md"
        if folder.name != "chief-of-staff" and "chief-of-staff/AGENTS.md" in guide.read_text(
            encoding="utf-8"
        ):
            errors.append(f"agents/{folder.name}/AGENTS.md must not inherit chief-of-staff/AGENTS.md")
        tools = read_mapping(folder / "TOOLS.yaml").get("authorized_tools") or {}
        scope = (tools.get("google_drive") or {}).get("scope") or []
        if isinstance(scope, str):
            scope = [] if scope == "Phonics Planet OS/" else [scope]
        for item in scope:
            if item.strip("/").split("/")[0] not in layers:
                errors.append(f"agents/{folder.name}/TOOLS.yaml scope '{item}' is not a known folder")
    return errors


def check_skill_mentions(
    root: Path, skills: Mapping[str, Mapping[str, Any]], registry: AgentRegistry
) -> list[str]:
    errors = []
    for doc in sorted((root / "agents").glob("*/*.md")):
        text = doc.read_text(encoding="utf-8")
        where = doc.relative_to(root).as_posix()
        for match in _SKILL_MENTION.finditer(text):
            name = match.group(1) or match.group(2)
            if name not in skills:
                errors.append(f"{where} references missing skill '{name}'")
        for name in sorted(set(_BACKTICKED.findall(text))):
            if name in skills and skills[name].get("status") == "deprecated":
                errors.append(f"{where} references deprecated skill '{name}'")
    return errors


def check_pipeline(raw: Mapping[str, Any], root: Path, registry: AgentRegistry) -> list[str]:
    """Contracts for one pipeline file. Assumes stages and dependencies are already valid."""
    skills, _ = load_skills(root)
    schemas = schema_entries(root)
    stages = {s["stage"]: s for s in raw["stages"]}
    artifacts = raw.get("artifacts")
    gates = raw.get("gates")
    if not isinstance(artifacts, dict) or not isinstance(gates, dict):
        return ["Pipeline must declare 'artifacts' and 'gates' maps"]
    errors: list[str] = []

    for name, spec in artifacts.items():
        schema = spec.get("schema") if isinstance(spec, dict) else None
        if schema is None:
            if not isinstance(spec, dict) or not spec.get("reason"):
                errors.append(f"Artifact '{name}' needs a schema or a reason")
        elif schema not in schemas:
            errors.append(f"Artifact '{name}' references missing schema '{schema}'")
        elif schemas[schema].get("status") == "deprecated":
            errors.append(f"Artifact '{name}' references deprecated schema '{schema}'")
        else:
            reads = spec.get("reads")
            if not is_str_list(reads) or not reads:
                errors.append(f"Artifact '{name}' must list the fields its consumers read")
                continue
            required = required_fields(root, schema)
            for missing in sorted(set(reads) - required):
                errors.append(f"Artifact '{name}' field '{missing}' is not required by '{schema}'")

    def ancestors(name: str) -> set[str]:
        found: set[str] = set()
        todo = list(stages[name].get("depends_on") or ())
        while todo:
            current = todo.pop()
            if current not in found:
                found.add(current)
                todo.extend(stages[current].get("depends_on") or ())
        return found

    used_gates = set()
    for name, stage in stages.items():
        where = f"Stage '{name}'"
        if _EXTERNAL_STAGE.search(name) and not any(
            stages[s].get("gate") == MANDATORY_GATES["9_owner_approval"] for s in ancestors(name)
        ):
            errors.append(f"{where} acts outside the system but does not follow owner approval")
        for key in sorted(set(stage) - STAGE_KEYS):
            errors.append(f"{where} has unknown key '{key}'")
        required = MANDATORY_GATES.get(name)
        if required and stage.get("gate") != required:
            errors.append(f"{where} must keep gate '{required}'")
        if required and stage.get("conditional"):
            errors.append(f"{where} is mandatory and cannot be conditional")
        for kind in stage.get("required_records") or ():
            if kind not in RECORD_KINDS:
                errors.append(f"{where} requires unknown record kind '{kind}'")
        outputs = stage.get("outputs") or []
        for output in outputs:
            if output not in artifacts:
                errors.append(f"{where} produces undeclared artifact '{output}'")

        upstream = ancestors(name)
        for optional in stage.get("optional_depends_on") or ():
            if optional not in stages:
                errors.append(f"{where} optionally depends on missing stage '{optional}'")
            elif not stages[optional].get("conditional"):
                errors.append(f"{where} optional dependency '{optional}' is not conditional")
            elif name in ancestors(optional) | {optional}:
                errors.append(f"{where} optional dependency '{optional}' is circular")
        if "inputs" not in stage:
            errors.append(f"{where} must declare inputs")
        for needed in stage.get("inputs") or ():
            producers = [a for a in upstream if needed in (stages[a].get("outputs") or ())]
            if not producers:
                errors.append(f"{where} input '{needed}' is not produced upstream")
            elif not stage.get("conditional") and all(
                stages[p].get("conditional") for p in producers
            ):
                errors.append(f"{where} requires '{needed}' from a conditional stage")

        gate = stage.get("gate")
        if gate:
            used_gates.add(gate)
            if gate not in gates:
                errors.append(f"{where} uses undeclared gate '{gate}'")

        for key in ("owner", "reviewed_by", "commissioned_by", "coordinated_by"):
            actor = stage.get(key)
            if actor and not registry.is_known_actor(actor):
                errors.append(f"{where} {key} references unknown actor '{actor}'")
            elif actor and not registry.is_invocable(actor):
                errors.append(f"{where} {key} references inactive agent '{actor}'")

        executor = stage.get("owner")
        if registry.is_human(executor):
            executor = stage.get("coordinated_by")
        for skill in stage.get("skills") or ():
            meta = skills.get(skill)
            if meta is None:
                errors.append(f"{where} references missing skill '{skill}'")
            elif meta.get("status") == "deprecated":
                errors.append(f"{where} references deprecated skill '{skill}'")
            elif executor not in (meta.get("allowed_agents") or ()):
                errors.append(f"{where} skill '{skill}' is not allowed for '{executor}'")

        for key in ("on_fail", "on_missing_or_stale_approval"):
            route = stage.get(key)
            allowed = {HALT_ROUTE, NAMED_ROUTES.get(name)} | {
                f"return_to_{s}{suffix}"
                for s in upstream
                for suffix in ("", "_and_block_progression")
            }
            if route and route not in allowed:
                errors.append(
                    f"{where} {key} route '{route}' does not resolve to an earlier stage"
                )

    for gate, mode in gates.items():
        if gate not in used_gates:
            errors.append(f"Gate '{gate}' is declared but unused")
        expected = "runtime" if gate in RUNTIME_GATES else "manual"
        if mode != expected:
            errors.append(f"Gate '{gate}' must be '{expected}', not '{mode}'")
    return errors


def _warnings(
    root: Path, skills: Mapping[str, Any], unreachable: frozenset[str]
) -> dict[str, set[str]]:
    agent_text = "".join(
        p.read_text(encoding="utf-8") for p in sorted((root / "agents").glob("*/*.md"))
    )
    used = set(_BACKTICKED.findall(agent_text))
    flows = ""
    for path in sorted((root / "workflows").glob("*.yaml")):
        for stage in read_mapping(path).get("stages") or ():
            used.update(stage.get("skills") or ())
    for folder in ("agents", "skills", "workflows"):
        for path in sorted((root / folder).rglob("*")):
            if path.suffix in {".md", ".yaml"}:
                flows += path.read_text(encoding="utf-8")
    plugins = set()
    for manifest in sorted((root / ".agents" / "plugins").glob("*/plugin.json")):
        name = json.loads(manifest.read_text(encoding="utf-8")).get("name", manifest.parent.name)
        if name not in flows:
            plugins.add(name)
    declarative = any((root / "agents").glob("*/WORKFLOWS.yaml"))
    return {
        "unused-skill": set(skills) - used,
        "unused-plugin": plugins,
        "no-runtime-caller": set(unreachable),
        "declarative-workflow-steps": {"agents/*/WORKFLOWS.yaml"} if declarative else set(),
    }


def check_exceptions(
    root: Path,
    skills: Mapping[str, Any],
    *,
    unreachable: frozenset[str],
    findings: frozenset[str] = frozenset(),
    today: dt.date | None = None,
) -> tuple[list[str], set[tuple[str, str]]]:
    """Return the errors and the (kind, subject) pairs that validly waive something.

    Unused skills and plugins need an exception; every exception must still apply.
    """
    today = today or dt.datetime.now(dt.UTC).date()
    data = read_mapping(root / "governance" / "integrity-exceptions.yaml")
    warnings = _warnings(root, skills, unreachable)
    warnings["finding"] = set(findings)
    waived: set[tuple[str, str]] = set()
    errors: list[str] = []
    covered: dict[str, set[str]] = {kind: set() for kind in EXCEPTION_KINDS}
    for entry in data.get("exceptions") or ():
        kind, subject = entry.get("kind"), entry.get("subject")
        label = f"Exception {kind}:{subject}"
        if kind not in EXCEPTION_KINDS:
            errors.append(f"{label} has an unknown kind")
            continue
        if kind == "finding":
            rule = str(entry.get("rule"))
            if rule not in RULES or RULES[rule][0] not in WAIVABLE:
                errors.append(f"{label} cannot waive rule '{rule}'")
                continue
            subject = f"{rule}:{subject}"
        review_by = entry.get("review_by")
        if not entry.get("reason") or not entry.get("owner") or type(review_by) is not dt.date:
            errors.append(f"{label} needs reason, owner and a review_by date")
            continue
        if review_by < today:
            errors.append(f"{label} expired on {review_by}")
        if subject not in warnings[kind]:
            errors.append(f"{label} matches nothing; remove it")
        elif review_by >= today:
            waived.add((kind, subject))
        covered[kind].add(subject)
    for kind in ("unused-skill", "unused-plugin"):
        for subject in sorted(warnings[kind] - covered[kind]):
            errors.append(f"{kind} '{subject}' has no exception")
    return errors, waived
