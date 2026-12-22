"""SYS-08: the workflow runs every gate, and one job stands for all of them."""

from __future__ import annotations

import yaml

from core.config import REPO_ROOT

WORKFLOW = yaml.safe_load(
    (REPO_ROOT / ".github" / "workflows" / "memory-eval.yml").read_text(encoding="utf-8")
)
STEPS = WORKFLOW["jobs"]["verify"]["steps"]
COMMANDS = "\n".join(step.get("run", "") for step in STEPS)


def test_every_pull_request_is_checked() -> None:
    triggers = WORKFLOW[True]  # YAML reads the key `on` as True
    assert not (triggers["pull_request"] or {})


def test_every_test_folder_is_run() -> None:
    folders = {p.parent.name for p in (REPO_ROOT / "tests").glob("*/test_*.py")}
    assert not list((REPO_ROOT / "tests").glob("test_*.py"))
    for folder in folders:
        assert f"pytest -q tests/{folder} " in COMMANDS, folder


def test_lint_integrity_and_evaluation_are_run() -> None:
    for command in ("ruff check .", "validate_repo.py", "run_memory_eval.py"):
        assert command in COMMANDS


def test_no_gate_is_allowed_to_fail() -> None:
    for job in WORKFLOW["jobs"].values():
        assert not job.get("continue-on-error")
        assert not any(step.get("continue-on-error") for step in job["steps"])


def test_one_job_fails_unless_every_gate_passed() -> None:
    gate = WORKFLOW["jobs"]["integrity-gate"]
    assert gate["needs"] == ["verify"]
    assert gate["if"] == "always()"
    assert gate["steps"][0]["env"]["RESULT"] == "${{ needs.verify.result }}"
    assert gate["steps"][0]["run"] == 'test "$RESULT" = "success"'
