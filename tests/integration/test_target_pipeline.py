"""Phase 1 is on. Phase 2 stays off, and loads only in a scratch copy with its agent active."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from core.config import REPO_ROOT
from core.exceptions import WorkflowError
from core.pipeline_profiles import PHASE_1, PHASE_2, PROFILES, pipeline_file
from core.workflow_engine import WorkflowEngine
from tests.fixtures.switch import copy_repository, edit


def _python(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args], cwd=root, capture_output=True, text=True, timeout=300, check=False,
        env={**os.environ, "PYTHONPATH": str(root), "PYTHONDONTWRITEBYTECODE": "1"},
    )


def test_only_phase_1_is_switched_on():
    WorkflowEngine().load_and_validate(REPO_ROOT / pipeline_file(PHASE_1))
    with pytest.raises(WorkflowError, match="is planned"):
        WorkflowEngine().load_and_validate(REPO_ROOT / pipeline_file(PHASE_2))


def test_phase_2_loads_once_content_distribution_is_active(tmp_path):
    root = copy_repository(tmp_path / "copy")
    edit(root / "agents/content-distribution/IDENTITY.md", ("status: planned", "status: active"))
    edit(root / "workflows/product-lifecycle-phase-2.yaml", ("status: planned", "status: active"))
    edit(
        root / "agents/product-director/TOOLS.yaml",
        ("    targets:\n", "    targets:\n      - agent-content-distribution\n"),
    )
    edit(
        root / "agents/product-director/IDENTITY.md",
        ("- **Direct Reports:**\n", "- **Direct Reports:**\n  - `agent-content-distribution`\n"),
    )
    load = (
        "from core.workflow_engine import WorkflowEngine as W\n"
        "from core.config import REPO_ROOT as R\n"
        "print(len(W().load_and_validate(R/'workflows/product-lifecycle-phase-2.yaml').stages))"
    )
    assert "is not allowed for 'agent-content-distribution'" in _python(root, "-c", load).stderr
    for name in ("memory-retrieval", "evidence-validation", "memory-handoff", "faceless-marketing-campaigns"):
        skill = next((root / "skills").rglob(f"{name}/SKILL.md"))
        text = skill.read_text(encoding="utf-8")
        text = re.sub(r"allowed_agents:\n", "allowed_agents:\n  - agent-content-distribution\n", text, count=1)
        text = text.replace("allowed_agents: [", "allowed_agents: [agent-content-distribution, ", 1)
        skill.write_text(text, encoding="utf-8")
    done = _python(root, "-c", load)
    assert done.stdout.strip() == "26", done.stderr[-3000:]


def test_the_two_files_differ_only_by_stage_8():
    one, two = (
        yaml.safe_load((REPO_ROOT / pipeline_file(n)).read_text(encoding="utf-8")) for n in (PHASE_1, PHASE_2)
    )
    first, second = ({s["stage"]: s for s in p["stages"]} for p in (one, two))
    assert set(second) - set(first) == {"8_marketing_preparation"} and len(first) == 25
    changed = {name for name in first if first[name] != second[name]}
    assert changed == {"8b_gtm_educational_claim_qa", "8bp_package_assembly", "9_owner_approval"}
    for name, stages in ((PHASE_1, first), (PHASE_2, second)):
        assert tuple(stages) == PROFILES[name].order
