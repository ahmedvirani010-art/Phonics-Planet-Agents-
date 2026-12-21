"""Repository-wide validation for YAML configs, agents, workflows, schemas, and secret leaks."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.agent_registry import AgentRegistry, parse_frontmatter
from core.config import REPO_ROOT
from core.exceptions import RegistryError, WorkflowError
from core.workflow_engine import WorkflowEngine
from services.validation_service import ValidationService

SECRET_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"ghp_[0-9A-Za-z]{36}"),
    re.compile(r"sk-[0-9A-Za-z]{20,}"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


def extract_frontmatter(md_path: Path) -> dict:
    """Backward-compatible helper delegating to core.agent_registry.parse_frontmatter."""
    return parse_frontmatter(md_path)


def validate_external_integrations(root: Path = REPO_ROOT) -> list[str]:
    """Check permission alignment between permission-contract.yaml, agent TOOLS.yaml, and ToolRegistry."""
    errors: list[str] = []
    contract_path = root / "governance" / "permission-contract.yaml"
    if not contract_path.is_file():
        return errors

    contract = yaml.safe_load(contract_path.read_text(encoding="utf-8")) or {}
    ext = contract.get("external_integrations")
    if not isinstance(ext, dict):
        return errors

    from integrations.registry import DEFAULT_CAPABILITY_PERMISSIONS

    expected_by_provider: dict[str, set[str]] = {
        "etsy": set(ext.get("etsy", {}).get("authorized_agents", [])),
        "playwright": set(ext.get("playwright", {}).get("authorized_agents", [])),
        "profittree": set(ext.get("profittree", {}).get("authorized_agents", [])),
    }
    canva_read = set(ext.get("canva", {}).get("read_agents", []))
    canva_write = set(ext.get("canva", {}).get("write_agents_requiring_approval", []))

    for cap_id, agents in sorted(DEFAULT_CAPABILITY_PERMISSIONS.items()):
        provider = cap_id.split(".", 1)[0]
        if provider in expected_by_provider:
            expected = expected_by_provider[provider]
        elif cap_id == "canva.create_design":
            expected = canva_write
        elif provider == "canva":
            expected = canva_read
        else:
            errors.append(f"Unknown provider '{provider}' in DEFAULT_CAPABILITY_PERMISSIONS ({cap_id})")
            continue
        if set(agents) != expected:
            errors.append(
                f"Permission drift for '{cap_id}': registry={sorted(agents)} "
                f"vs permission-contract.yaml={sorted(expected)}"
            )

    # Verify each agent's TOOLS.yaml canonical_integrations matches DEFAULT_CAPABILITY_PERMISSIONS.
    agents_dir = root / "agents"
    if agents_dir.is_dir():
        for tools_path in sorted(agents_dir.glob("*/TOOLS.yaml")):
            data = yaml.safe_load(tools_path.read_text(encoding="utf-8")) or {}
            agent_id = data.get("agent_id")
            if not agent_id:
                continue
            auth_tools = data.get("authorized_tools") or {}
            declared = set(
                (auth_tools.get("canonical_integrations") or {}).get("capabilities") or []
            )
            expected_caps = {
                cap_id for cap_id, agents in DEFAULT_CAPABILITY_PERMISSIONS.items() if agent_id in agents
            }
            if declared != expected_caps:
                errors.append(
                    f"TOOLS.yaml drift for '{agent_id}': declared={sorted(declared)} "
                    f"vs registry={sorted(expected_caps)}"
                )

    # Detect unexpected duplicate legacy integration directories.
    integrations_dir = root / "integrations"
    allowed_dirs = {"google_drive", "plugins", "etsy", "playwright", "canva", "profittree", "__pycache__"}
    if integrations_dir.is_dir():
        for child in sorted(p for p in integrations_dir.iterdir() if p.is_dir()):
            if child.name not in allowed_dirs:
                errors.append(f"Unexpected or legacy integration directory detected: {child}")

    return errors


def validate_repository(root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []

    for yaml_path in sorted(root.rglob("*.yaml")):
        if ".venv" in yaml_path.parts or "node_modules" in yaml_path.parts:
            continue
        try:
            yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            errors.append(f"Invalid YAML {yaml_path}: {exc}")

    schemas_dir = root / "schemas"
    if schemas_dir.is_dir():
        for json_path in sorted(schemas_dir.glob("*.schema.json")):
            try:
                json.loads(json_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"Invalid JSON Schema {json_path}: {exc}")
        if not errors:
            errors.extend(ValidationService(schemas_dir=schemas_dir).validate_all_schemas())

    agents_dir = root / "agents"
    registry: AgentRegistry | None = None
    if agents_dir.is_dir():
        try:
            registry = AgentRegistry.from_directory(agents_dir)
        except RegistryError as exc:
            errors.append(str(exc))

    pipeline_path = root / "workflows" / "end-to-end-product-pipeline.yaml"
    if pipeline_path.is_file() and registry is not None:
        try:
            WorkflowEngine(registry=registry).load_and_validate(pipeline_path)
        except WorkflowError as exc:
            errors.append(str(exc))

    errors.extend(validate_external_integrations(root))

    for file_path in sorted(root.rglob("*")):
        if not file_path.is_file():
            continue
        if any(
            part in {".git", ".venv", "__pycache__", "node_modules"}
            for part in file_path.parts
        ):
            continue
        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pat in SECRET_PATTERNS:
            if pat.search(content):
                errors.append(f"Potential secret detected in {file_path}")

    return errors


if __name__ == "__main__":
    issues = validate_repository()
    if issues:
        for issue in issues:
            print(f"ERROR: {issue}")
        raise SystemExit(1)
    print("Repository validation passed.")
