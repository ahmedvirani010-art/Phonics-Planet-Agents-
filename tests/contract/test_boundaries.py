"""SYS-06 contract tests: what one component produces, the next accepts.

The boundary-to-test map is docs/architecture/sys-06-test-coverage.md.
"""

from __future__ import annotations

import ast
import json

import pytest
import yaml

from core.agent_registry import AgentRegistry
from core.config import REPO_ROOT
from services.governance_service import (
    AGENT_ACTION_ALLOWLIST,
    AGENT_WORKING_MEMORY_FOLDERS,
    OWNER_APPROVAL_ACTIONS,
)
from services.validation_service import ValidationService
from tests.fixtures.records import make_valid_records

QA_SKILL = "skill-educational-quality-assurance"


def _production_schemas() -> set[str]:
    """Schema names that production code passes to validate_record or create_record."""
    found: set[str] = set()
    for folder in ("core", "services", "integrations"):
        for path in (REPO_ROOT / folder).rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                    continue
                if node.func.attr not in {"validate_record", "create_record", "update_record"}:
                    continue
                for arg in node.args[:2]:
                    if isinstance(arg, ast.Constant) and arg.value in _available():
                        found.add(arg.value)
    return found


def _available() -> set[str]:
    return set(ValidationService().available_schemas())


def _schema(name: str) -> dict:
    path = REPO_ROOT / "schemas" / f"{name}.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_the_scan_finds_the_known_boundaries() -> None:
    assert {"agent-handoff", "approval", "evidence", "knowledge", "rollout-state"} <= (
        _production_schemas()
    )


@pytest.mark.parametrize("name", sorted(_production_schemas()))
def test_boundary_accepts_valid_and_rejects_broken_records(name: str) -> None:
    records = make_valid_records()
    assert name in records, f"add a fixture for '{name}' in tests/fixtures/records.py"
    service = ValidationService()
    service.validate_record(records[name], name)
    required = _schema(name)["required"]
    assert required
    for key in required:
        broken = {k: v for k, v in records[name].items() if k != key}
        assert not service.check_record(broken, name).valid, f"{name} accepts no '{key}'"


def test_agent_ids_match_between_registry_and_governance() -> None:
    agents = [a for a in AgentRegistry.from_directory().list_agents() if a.status == "active"]
    ids = {a.agent_id for a in agents}
    specialists = {a.agent_id for a in agents if a.authority_level != "orchestrator"}
    assert set(AGENT_ACTION_ALLOWLIST) == ids | {QA_SKILL}
    assert set(AGENT_WORKING_MEMORY_FOLDERS) == specialists


def test_approval_scopes_exist_in_the_approval_schema() -> None:
    scopes = set(_schema("approval")["properties"]["scope"]["enum"])
    assert set(OWNER_APPROVAL_ACTIONS.values()) <= scopes


def test_pipeline_artifact_prefixes_match_the_memory_taxonomy() -> None:
    pipeline = yaml.safe_load(
        (REPO_ROOT / "workflows" / "end-to-end-product-pipeline.yaml").read_text(encoding="utf-8")
    )
    taxonomy = yaml.safe_load(
        (REPO_ROOT / "schemas" / "memory-taxonomy.yaml").read_text(encoding="utf-8")
    )
    checked = 0
    for name, meta in pipeline["artifacts"].items():
        prefix = taxonomy["canonical_id_prefixes"].get(name)
        if prefix is None or not meta["schema"]:
            continue
        assert _schema(meta["schema"])["properties"]["id"]["pattern"] == prefix["pattern"], name
        checked += 1
    assert checked >= 6
