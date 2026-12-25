"""The target hierarchy, switched on in a scratch copy only: Phase 1 runs, Phase 2 loads."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import yaml

from core.config import REPO_ROOT
from core.exceptions import WorkflowError
from core.pipeline_profiles import PHASE_1, PHASE_2, PROFILES, pipeline_file
from core.workflow_engine import WorkflowEngine
from tests.fixtures.switch import _edit, switched_copy


def _python(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args], cwd=root, capture_output=True, text=True, timeout=300, check=False,
        env={**os.environ, "PYTHONPATH": str(root), "PYTHONDONTWRITEBYTECODE": "1"},
    )


@pytest.fixture(scope="module")
def switched(tmp_path_factory) -> Path:
    return switched_copy(tmp_path_factory.mktemp("target"))


@pytest.fixture(scope="module")
def target_runs(switched) -> dict:
    """Both target test files, side by side."""
    flags = ("-m", "pytest", "-q", "-p", "no:cacheprovider")
    with ThreadPoolExecutor(2) as pool:
        return {
            name: pool.submit(_python, switched, *flags, f"tests/target/{name}.py")
            for name in ("phase_1_pipeline", "need_to_know")
        }


@pytest.mark.parametrize("name", [PHASE_1, PHASE_2])
def test_the_new_pipelines_are_switched_off_here(name):
    with pytest.raises(WorkflowError, match="is planned"):
        WorkflowEngine().load_and_validate(REPO_ROOT / pipeline_file(name))


@pytest.mark.parametrize("name", ["phase_1_pipeline", "need_to_know"])
def test_the_target_in_the_switched_copy(target_runs, name):
    done = target_runs[name].result()
    assert done.returncode == 0, done.stdout[-6000:] + done.stderr[-2000:]
    assert " passed" in done.stdout and "skipped" not in done.stdout


def test_the_switched_copy_passes_the_validator(switched):
    done = _python(switched, "scripts/validation/validate_repo.py")
    assert done.returncode == 0, done.stdout[-4000:]


def test_phase_2_loads_once_content_distribution_is_active(tmp_path):
    root = switched_copy(tmp_path)
    _edit(root / "agents/content-distribution/IDENTITY.md", ("status: planned", "status: active"))
    _edit(root / "workflows/product-lifecycle-phase-2.yaml", ("status: planned", "status: active"))
    _edit(
        root / "agents/product-director/TOOLS.yaml",
        ("    targets:\n", "    targets:\n      - agent-content-distribution\n"),
    )
    _edit(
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
