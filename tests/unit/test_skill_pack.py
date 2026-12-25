"""Offline verification suite for PP-Agents-OS-2.1 skill pack, manifest bindings, arithmetic, and synthetic schemas."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = REPO_ROOT / "docs" / "releases" / "pp-agents-os-2.1" / "SKILL-MANIFEST.json"
SCHEMAS_DIR = REPO_ROOT / "schemas"
SYNTHETIC_RECORDS_PATH = REPO_ROOT / "tests" / "fixtures" / "synthetic-records.json"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_skill_manifest_inventory_paths_digests_and_frontmatter():
    manifest = _load_json(MANIFEST_PATH)
    rows = manifest["skills"]
    assert len(rows) == len({r["name"] for r in rows}) == 23

    manifest_paths = {REPO_ROOT / r["path"] for r in rows}
    actual_paths = set(REPO_ROOT.glob("skills/**/SKILL.md"))
    assert manifest_paths == actual_paths

    base_schema = _load_json(SCHEMAS_DIR / "_base.schema.json")
    known_agents = set(base_schema["$defs"]["agent_id"]["enum"])

    for row in rows:
        skill_path = REPO_ROOT / row["path"]
        raw = skill_path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == row["sha256"], f"SHA-256 mismatch for {skill_path}"

        head, meta, body = raw.decode("utf-8").split("---", 2)
        assert not head
        fm = yaml.safe_load(meta)
        assert skill_path.parent.name == fm["name"]
        for key in ("name", "scope", "description", "version"):
            assert fm[key] == row[key], f"Mismatch on {key} in {skill_path}"
        assert fm["allowed_agents"] == row["agents"]
        assert set(row["agents"]) <= known_agents
        assert "## Working row" in body
        assert "Synthetic check" in body

        if fm["scope"] == "orchestrator_only":
            assert row["agents"] == ["agent-chief-of-staff"]
        if fm["scope"] == "independent_on_demand":
            assert fm["commissioned_by"] == ["agent-chief-of-staff"]
            assert row["agents"] == ["skill-educational-quality-assurance", "agent-independent-qa"]
        if "eight governance fields" in body:
            for key in manifest["owner_packet_keys"]:
                assert f"`{key}`" in body


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([4, 4, 3, 3, 5, 2], (73, 0)),
        ([4, 4, 3, None, 5, 2], (64, 15)),
        ([None] * 6, (0, 100)),
        ([5] * 6, (100, 0)),
        ([0] * 6, (0, 0)),
    ],
)
def test_initiative_prioritization_scoring_invariants(values, expected):
    weights = [25, 20, 15, 15, 15, 10]
    score = sum(w * (v or 0) / 5 for w, v in zip(weights, values))
    unknown_weight = sum(w for w, v in zip(weights, values) if v is None)
    assert (score, unknown_weight) == expected


def test_commercial_break_even_and_pooled_conversion_invariants():
    assert (math.ceil(21 / 4), math.ceil(31 / 4)) == (6, 8)
    assert (1 + 1) / (10 + 90) == pytest.approx(0.02)


def test_synthetic_records_validate_against_repo_schemas():
    schema_names = ("_base", "task", "approval", "quality-review", "agent-handoff", "knowledge", "evidence")
    schemas = {k: _load_json(SCHEMAS_DIR / f"{k}.schema.json") for k in schema_names}
    registry = Registry().with_resources((v["$id"], Resource.from_contents(v)) for v in schemas.values())

    records = _load_json(SYNTHETIC_RECORDS_PATH)
    for schema_key, record in records.items():
        validator = Draft202012Validator(schemas[schema_key], registry=registry, format_checker=FormatChecker())
        validator.validate(record)
        assert not validator.is_valid(dict(record, status="PENDING_SYNC"))
        assert not validator.is_valid({k: v for k, v in record.items() if k != "record_version"})
