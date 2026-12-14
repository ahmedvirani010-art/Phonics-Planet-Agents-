"""Repository-wide validation for YAML configs, agent frontmatter, schemas, and secret leaks."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
REQUIRED_AGENT_FILES = [
    "IDENTITY.md",
    "SOUL.md",
    "AGENTS.md",
    "RESPONSIBILITIES.md",
    "MEMORY.md",
    "TOOLS.yaml",
    "WORKFLOWS.yaml",
    "EVALUATION.md",
    "README.md",
]
REQUIRED_FRONTMATTER_KEYS = {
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
SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"ghp_[0-9A-Za-z]{36}"),
    re.compile(r"sk-[0-9A-Za-z]{20,}"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


REQUIRED_SKILL_FRONTMATTER_KEYS = {
    "name",
    "version",
    "description",
    "scope",
    "allowed_agents",
}


def extract_frontmatter(md_path: Path) -> dict:
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{md_path} missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError(f"{md_path} has unterminated YAML frontmatter")
    return yaml.safe_load(text[4:end]) or {}


def discover_skills(root: Path = REPO_ROOT) -> tuple[dict[str, dict], list[str]]:
    """Discover all skills/**/SKILL.md (shared, specialist, and independent) and validate frontmatter."""
    errors: list[str] = []
    registry: dict[str, dict] = {}
    skills_dir = root / "skills"
    if not skills_dir.exists():
        return registry, ["Missing skills/ directory"]

    base_schema_path = root / "schemas" / "_base.schema.json"
    known_agents: set[str] = set()
    if base_schema_path.exists():
        base_schema = json.loads(base_schema_path.read_text(encoding="utf-8"))
        known_agents = set(base_schema.get("$defs", {}).get("agent_id", {}).get("enum", []))

    for skill_md in sorted(skills_dir.rglob("SKILL.md")):
        try:
            fm = extract_frontmatter(skill_md)
        except (OSError, ValueError, yaml.YAMLError) as exc:
            errors.append(str(exc))
            continue

        missing = REQUIRED_SKILL_FRONTMATTER_KEYS - set(fm.keys())
        if missing:
            errors.append(f"{skill_md} missing skill frontmatter keys: {sorted(missing)}")
            continue

        name = fm["name"]
        if skill_md.parent.name != name:
            errors.append(f"{skill_md} directory '{skill_md.parent.name}' != frontmatter name '{name}'")
        if name in registry:
            errors.append(f"Duplicate skill name '{name}' at {skill_md}")
            continue

        allowed = fm.get("allowed_agents") or []
        if not isinstance(allowed, list) or not allowed:
            errors.append(f"{skill_md} must specify non-empty allowed_agents list")
        elif known_agents:
            unknown = set(allowed) - known_agents
            if unknown:
                errors.append(f"{skill_md} references unknown allowed_agents: {sorted(unknown)}")

        scope = fm.get("scope")
        if scope == "orchestrator_only" and allowed != ["agent-chief-of-staff"]:
            errors.append(f"{skill_md} orchestrator_only skill must restrict allowed_agents to ['agent-chief-of-staff']")
        if scope == "independent_on_demand" and fm.get("commissioned_by") != ["agent-chief-of-staff"]:
            errors.append(f"{skill_md} independent_on_demand skill must set commissioned_by: ['agent-chief-of-staff']")

        registry[name] = {
            "path": skill_md,
            "frontmatter": fm,
            "allowed_agents": set(allowed),
        }

    return registry, errors


def validate_repository(root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []

    for yaml_path in sorted(root.rglob("*.yaml")):
        if ".venv" in yaml_path.parts or "node_modules" in yaml_path.parts:
            continue
        try:
            yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid YAML {yaml_path}: {exc}")

    for json_path in sorted((root / "schemas").glob("*.schema.json")):
        try:
            json.loads(json_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON Schema {json_path}: {exc}")

    skill_registry, skill_errors = discover_skills(root)
    errors.extend(skill_errors)

    agents_dir = root / "agents"
    if agents_dir.exists():
        for agent_dir in sorted(p for p in agents_dir.iterdir() if p.is_dir()):
            for req in REQUIRED_AGENT_FILES:
                if not (agent_dir / req).exists():
                    errors.append(f"Agent {agent_dir.name} missing {req}")
            id_path = agent_dir / "IDENTITY.md"
            agent_id = None
            if id_path.exists():
                try:
                    fm = extract_frontmatter(id_path)
                    agent_id = fm.get("id")
                    missing = REQUIRED_FRONTMATTER_KEYS - set(fm.keys())
                    if missing:
                        errors.append(f"{id_path} missing frontmatter keys: {sorted(missing)}")
                except Exception as exc:
                    errors.append(str(exc))

            wf_path = agent_dir / "WORKFLOWS.yaml"
            if wf_path.exists():
                wf_data = yaml.safe_load(wf_path.read_text(encoding="utf-8")) or {}
                wf_agent_id = wf_data.get("agent_id") or agent_id
                referenced_skills: list[str] = list(wf_data.get("skills") or [])
                for wf_list_key in ("owned_workflows", "assigned_workflows"):
                    for wf in wf_data.get(wf_list_key) or []:
                        referenced_skills.extend(wf.get("skills") or [])
                for s_name in referenced_skills:
                    if s_name not in skill_registry:
                        errors.append(f"{wf_path} references unknown skill '{s_name}'")
                    elif wf_agent_id and wf_agent_id not in skill_registry[s_name]["allowed_agents"]:
                        errors.append(
                            f"{wf_path} references skill '{s_name}' not permitted for '{wf_agent_id}'"
                        )

    workflows_dir = root / "workflows"
    if workflows_dir.exists():
        for wf_file in sorted(workflows_dir.glob("*.yaml")):
            wf_data = yaml.safe_load(wf_file.read_text(encoding="utf-8")) or {}
            for stage in wf_data.get("stages") or []:
                stage_owner = stage.get("owner")
                stage_coordinator = stage.get("coordinated_by")
                for s_name in stage.get("skills") or []:
                    if s_name not in skill_registry:
                        errors.append(f"{wf_file} stage '{stage.get('stage')}' references unknown skill '{s_name}'")
                    else:
                        allowed = skill_registry[s_name]["allowed_agents"]
                        effective_actors = {a for a in (stage_owner, stage_coordinator) if a and a != "owner"}
                        if effective_actors and not (effective_actors & allowed):
                            errors.append(
                                f"{wf_file} stage '{stage.get('stage')}' binds skill '{s_name}' "
                                f"not permitted for {sorted(effective_actors)}"
                            )

    for file_path in sorted(root.rglob("*")):
        if not file_path.is_file():
            continue
        if any(part in {".git", ".venv", "__pycache__", "node_modules"} for part in file_path.parts):
            continue
        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pat in SECRET_PATTERNS:
            if pat.search(content):
                errors.append(f"Potential secret detected in {file_path}")

    # Cross-validate agent registration and Drive scopes against permission-contract.yaml
    contract_path = root / "governance" / "permission-contract.yaml"
    if contract_path.exists() and agents_dir.exists():
        from scripts.governance.enforcer import AGENT_ACTION_ALLOWLIST

        contract = yaml.safe_load(contract_path.read_text(encoding="utf-8")) or {}
        valid_layers = set((contract.get("drive_layers") or {}).keys())
        if "00 - Master Index and Context" not in valid_layers:
            errors.append(
                "governance/permission-contract.yaml must explicitly define '00 - Master Index and Context'"
            )
        for agent_dir in sorted(p for p in agents_dir.iterdir() if p.is_dir()):
            id_path = agent_dir / "IDENTITY.md"
            tools_path = agent_dir / "TOOLS.yaml"
            agents_md = agent_dir / "AGENTS.md"
            if agent_dir.name != "chief-of-staff" and agents_md.exists():
                agents_text = agents_md.read_text(encoding="utf-8")
                if "chief-of-staff/AGENTS.md" in agents_text:
                    errors.append(
                        f"{agents_md} must not inherit Chief of Staff management instructions (chief-of-staff/AGENTS.md)"
                    )
            if id_path.exists():
                fm = extract_frontmatter(id_path)
                aid = fm.get("id")
                if aid not in AGENT_ACTION_ALLOWLIST:
                    errors.append(f"Agent {aid} in {id_path} missing from enforcer.AGENT_ACTION_ALLOWLIST")
            if tools_path.exists():
                tools_cfg = yaml.safe_load(tools_path.read_text(encoding="utf-8")) or {}
                scope = tools_cfg.get("authorized_tools", {}).get("google_drive", {}).get("scope", [])
                if isinstance(scope, str):
                    scope = [] if scope == "Phonics Planet OS/" else [scope]
                for s in scope:
                    top_layer = s.strip("/").split("/")[0]
                    if top_layer not in valid_layers:
                        errors.append(f"{tools_path} Drive scope '{s}' references unknown layer '{top_layer}'")

    # Reject hardcoded Google Drive folder/file IDs in Python source code
    drive_id_pat = re.compile(r'DEFAULT_DRIVE_ROOT_ID\s*=\s*["\'][A-Za-z0-9_-]{20,}["\']')
    for py_path in sorted(root.rglob("*.py")):
        if any(part in {".git", ".venv", "__pycache__", "node_modules", "tests"} for part in py_path.parts):
            continue
        text = py_path.read_text(encoding="utf-8")
        if drive_id_pat.search(text):
            errors.append(f"Hardcoded Google Drive folder ID detected in {py_path}")

    return errors


if __name__ == "__main__":
    issues = validate_repository()
    if issues:
        for issue in issues:
            print(f"ERROR: {issue}")
        raise SystemExit(1)
    print("Repository validation passed.")
