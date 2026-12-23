"""Tests for the static system inventory (SYS-01)."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.validation.system_inventory import REPO_ROOT, build, list_files, main

HELPER = """def helper(values):
    total = 0
    for value in values:
        total += value * 2
    return total
"""


@pytest.fixture
def broken_repo(tmp_path: Path) -> Path:
    files = {
        "README.md": "[missing](docs/gone.md)\n",
        "scripts/run.py": "from services.used import helper\nimport services.gone\n\n"
        'if __name__ == "__main__":\n    helper([1])\n',
        "services/used.py": HELPER,
        "services/copy.py": "X = 1\n\n\n" + HELPER,
        "services/validation_service.py": "def f(v, record, name, schemas_dir):\n"
        "    v.validate_record(record, name)\n"
        "    return list(schemas_dir.glob('*.schema.json'))\n",
        "services/plug.py": "import importlib\n\n\ndef load(name):\n"
        "    return importlib.import_module(name)\n",
        "schemas/lonely.schema.json": '{"type": "object"}\n',
        "skills/shared/forgotten/SKILL.md": "---\nname: forgotten\n---\n",
        "workflows/flow.yaml": "orchestrator: agent-nobody\nstages:\n"
        "  - stage: a\n    owner: owner\n    skills: [absent]\n",
    }
    for name, body in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(body, encoding="utf-8")
    return tmp_path


def test_detects_broken_fixture_repository(broken_repo: Path) -> None:
    reports = build(broken_repo)
    found = {(f["class"], f["subject"]) for f in reports["findings.json"]}

    assert ("unresolved-reference", "docs/gone.md (link)") in found
    assert ("unresolved-reference", "services.gone (import)") in found
    assert ("unresolved-reference", "actor:agent-nobody (orchestrator)") in found
    assert ("unresolved-reference", "skill:absent (uses-skill)") in found
    assert ("orphan", "skills/shared/forgotten/SKILL.md") in found
    assert ("orphan", "schemas/lonely.schema.json") in found
    assert ("unreachable", "services/copy.py") in found
    assert ("unreachable", "services/used.py") not in found
    assert any(kind == "duplicate-code" for kind, _ in found)


def test_dynamic_loads_are_recorded(broken_repo: Path) -> None:
    edges = {(e["source"], e["target"], e["kind"]) for e in build(broken_repo)["graph.json"]}
    loader = "services/validation_service.py"

    assert (loader, "schemas/lonely.schema.json", "dynamic-load") in edges
    assert (loader, "dynamic:schema_name", "schema-dynamic") in edges


def test_computed_import_and_undefined_tool_are_reported(broken_repo: Path) -> None:
    (broken_repo / "agents/a").mkdir(parents=True)
    (broken_repo / "agents/a/TOOLS.yaml").write_text("authorized_tools:\n  hammer: {}\n")
    found = {(f["class"], f["subject"]) for f in build(broken_repo)["findings.json"]}
    assert ("dynamic-import", "services/plug.py:5") in found
    assert ("undefined-tool", "tool:hammer") in found


def test_every_finding_is_classified(broken_repo: Path) -> None:
    allowed = {"active", "historical", "duplicate", "stale", "broken", "unclear"}
    for root in (broken_repo, REPO_ROOT):
        assert {f["classification"] for f in build(root)["findings.json"]} <= allowed


def test_output_is_reproducible(broken_repo: Path, tmp_path_factory) -> None:
    first, second = tmp_path_factory.mktemp("a"), tmp_path_factory.mktemp("b")
    for out in (first, second):
        assert main(["--root", str(broken_repo), "--out", str(out)]) == 0

    for name in ("inventory.json", "graph.json", "findings.json"):
        assert (first / name).read_bytes() == (second / name).read_bytes()


def test_every_repository_file_is_inventoried() -> None:
    inventory = build(REPO_ROOT)["inventory.json"]
    assert [entry["path"] for entry in inventory] == list_files(REPO_ROOT)
