"""Repository-wide validation for YAML configs, agents, workflows, schemas, and secret leaks."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.agent_registry import AgentRegistry
from core.component_integrity import (
    check_exceptions,
    check_skill_mentions,
    check_skills,
    load_skills,
    schema_entries,
)
from core.config import REPO_ROOT
from core.doc_integrity import check_docs
from core.exceptions import RegistryError, WorkflowError
from core.workflow_engine import WorkflowEngine
from scripts.validation.system_inventory import build
from services.validation_service import ValidationService

SECRET_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"ghp_[0-9A-Za-z]{36}"),
    re.compile(r"sk-[0-9A-Za-z]{20,}"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


def check_references(root: Path, reports: dict) -> list[str]:
    """Unresolved references outside historical files, and calls to deprecated schemas."""
    errors = [
        f"Unresolved reference {f['subject']} at {', '.join(f['evidence'])}"
        for f in reports["findings.json"]
        if f["class"] == "unresolved-reference" and f["severity"] != "info"
    ]
    if not (root / "schemas" / "schema-versions.yaml").is_file():
        return errors
    deprecated = {
        f"schemas/{name}.schema.json"
        for name, meta in schema_entries(root).items()
        if meta.get("status") == "deprecated"
    }
    errors += [
        f"Deprecated schema {e['target']} is used at {e['source']}:{e['line']}"
        for e in reports["graph.json"]
        if e["target"] in deprecated
        and e["kind"] == "schema-validate"
        and not e["source"].startswith("tests/")
    ]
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
            registry = AgentRegistry.from_directory(
                agents_dir, policy_path=root / "governance" / "agent-registry-policy.yaml"
            )
        except RegistryError as exc:
            errors.append(str(exc))

    pipeline_path = root / "workflows" / "end-to-end-product-pipeline.yaml"
    if pipeline_path.is_file() and registry is not None:
        try:
            WorkflowEngine(registry=registry).load_and_validate(pipeline_path)
        except WorkflowError as exc:
            errors.append(str(exc))

    findings = build(root)
    if registry is not None:
        skills, skill_errors = load_skills(root)
        errors += skill_errors
        errors += check_skills(skills, registry)
        errors += check_skill_mentions(root, skills, registry)
        unreachable = frozenset(
            f["subject"] for f in findings["findings.json"] if f["class"] == "unreachable"
        )
        errors += check_exceptions(root, skills, unreachable=unreachable)
    errors += check_references(root, findings)
    errors += check_docs(root)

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
