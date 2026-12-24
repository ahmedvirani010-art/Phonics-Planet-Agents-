"""Guided run, resume, rework and waiting, on made-up data in a temporary folder."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from core.canonical import canonical_content_hash
from core.exceptions import PermissionDeniedError
from scripts.workflow import guided_run
from scripts.workflow.guided_run import GuidedRun, GuidedRunError
from tests.fixtures.records import signed
from tests.integration.test_pipeline_end_to_end import CONTENT, ORDER, QA_FOLDER, SPECS, Run

EVIDENCE = {
    "source_type": "owner_input",
    "origin": "synthetic",
    "locator": "Synthetic note 1",
    "finding": "Synthetic children lose their place between single words and sentences",
    "limitations": "Made up",
}
DECISION = {
    "status": "approved",
    "decision_required": "Build it?",
    "alternatives": ["Build", "Do nothing"],
    "recommended_option": "Build",
    "rationale": "Synthetic",
}
SPEC = {
    **CONTENT["product_specification"],
    "decodable": True,
    "taught_units": ["a", "m", "s", "t"],
    "taught_exceptions": [],
}
PASS = {"verdict": "pass", "findings": ["Checked"], "human_reviewer": "A. Teacher"}
FAIL = {**PASS, "verdict": "fail", "findings": ["S2 page 1: wrong order"], "blocking_issues": ["order"]}


@pytest.fixture
def run(tmp_path: Path) -> GuidedRun:
    guided = GuidedRun(tmp_path / "run")
    guided.start({"title": "Synthetic pack", "acceptance_criteria": ["QA pass"]})
    return guided


def work(content: dict[str, Any], **changes: Any) -> dict[str, Any]:
    return {"summary": "Synthetic", "content": content, "introduced_educational_claims": [], **changes}


def to_specification(run: GuidedRun) -> dict[str, Any]:
    run.save(EVIDENCE)
    run.save(work(CONTENT["opportunity_assessment"]))
    assert "signed owner approval" in run.save(DECISION)["next"]["blocked"]
    return run.approve(signed(run.approval()))


def clear_files(run: GuidedRun, monkeypatch: pytest.MonkeyPatch, passed: bool = True) -> dict[str, Any]:
    """The PDF checker has its own tests; here it reports on a stand-in file."""
    import hashlib

    base = run.folder
    (base / "pack.pdf").write_bytes(b"synthetic")
    found = {"path": "pack.pdf", "sha256": hashlib.sha256(b"synthetic").hexdigest(), "problems": []}
    monkeypatch.setattr(
        guided_run, "check_manifest", lambda manifest, folder: {"files": [dict(found)], "passed": passed}
    )
    manifest = {"files": [{"path": "pack.pdf"}], "viewed_by": "A. Person", "test_print": True}
    return run.files(manifest, base)


def test_a_whole_run_ends_at_the_owner(run: GuidedRun, monkeypatch: pytest.MonkeyPatch) -> None:
    assert to_specification(run)["step"] == "4_product_specification"
    assert run.save(work(SPEC))["next"]["step"] == "5_independent_educational_qa"
    assert run.save(PASS)["next"]["step"] == "final_files"
    assert clear_files(run, monkeypatch)["next"]["step"] == "6_seo_assessment"
    run.save(work(CONTENT["listing_draft"], introduced_educational_claims=["Practises short a"]))
    assert run.save(work(CONTENT["marketing_campaign"]))["next"]["step"] == "8b_gtm_educational_claim_qa"
    assert run.save(PASS)["next"]["save"]["targets"] == ["LIST-000001", "MKT-000001"]
    run.save({"verdict": "pass", "findings": ["Complete"]})
    end = run.save({"verdict": "pass", "findings": ["Complete"]})["next"]
    assert end["step"] == "9_owner_approval" and end["role"] == "owner"
    assert end["done"] == [s for s in ORDER[: ORDER.index("9_owner_approval")] if s != "7_aeo_assessment"]
    with pytest.raises(GuidedRunError, match="Nothing can be saved"):
        run.save(PASS)
    # A new session finds the same place from the saved records alone.
    again = GuidedRun(run.folder)
    assert again.next() == end
    assert again.status()["now"] == "9_owner_approval"
    # A changed file or specification takes the run back.
    (run.folder / "pack.pdf").write_bytes(b"swapped")
    assert again.next()["step"] == "final_files"
    revised = work({**SPEC, "objective": "Read two sentences"}, deliverable_type="product_specification")
    assert again.save(revised)["next"]["step"] == "5_independent_educational_qa"


def test_failed_qa_goes_back_then_needs_a_decision(run: GuidedRun) -> None:
    to_specification(run)
    run.save(work(SPEC))
    step = run.save(FAIL)["next"]
    assert step["step"] == "4_product_specification"
    assert step["rework"][0]["findings"] == FAIL["findings"]
    assert run.save(work({**SPEC, "objective": "Second try"}))["next"]["step"].startswith("5_")
    stuck = run.save(FAIL)["next"]
    assert "DECISION REQUIRED" in stuck["blocked"] and "failed review 2 times" in stuck["blocked"]
    with pytest.raises(GuidedRunError):
        run.save(work({**SPEC, "objective": "Third try"}))
    run.save({**DECISION, "related_records": ["SPEC-000001"]})
    run.save(work({**SPEC, "objective": "Third try"}))
    assert run.save(PASS)["next"]["step"] == "final_files"


def test_the_session_cannot_pass_its_own_work(run: GuidedRun) -> None:
    to_specification(run)
    run.save(work(SPEC))
    with pytest.raises(GuidedRunError, match="human_reviewer"):
        run.save({"verdict": "pass", "findings": ["Looks fine"]})
    with pytest.raises(GuidedRunError, match="changed since"):
        run.save({**PASS, "target_content_hash": "0" * 64})


def test_a_false_decodable_claim_is_refused(run: GuidedRun) -> None:
    to_specification(run)
    pages = [{"page": 1, "text": "Sam sat in the ship."}]
    with pytest.raises(GuidedRunError, match="ship"):
        run.save(work({**SPEC, "pages": pages}))
    with pytest.raises(GuidedRunError, match="decodable is true or false"):
        run.save(work(CONTENT["product_specification"]))
    assert run.save(work({**SPEC, "pages": pages, "decodable": False}))["saved"] == "SPEC-000001"


def test_an_unsigned_approval_is_refused(run: GuidedRun) -> None:
    run.save(EVIDENCE)
    run.save(work(CONTENT["opportunity_assessment"]))
    run.save(DECISION)
    record = run.approval()
    with pytest.raises(PermissionDeniedError, match="signature"):
        run.approve(record)
    with pytest.raises(PermissionDeniedError, match="signature"):
        run.approve({**signed(record), "updated_at": "2026-12-24T00:00:00Z"})
    assert run.approve(signed(record))["step"] == "4_product_specification"


def test_files_need_a_person_and_a_pass(run: GuidedRun, monkeypatch: pytest.MonkeyPatch) -> None:
    to_specification(run)
    run.save(work(SPEC))
    with pytest.raises(GuidedRunError, match="after educational QA"):
        run.files({}, run.folder)
    run.save(PASS)
    with pytest.raises(GuidedRunError, match="test print"):
        run.files({"files": [], "viewed_by": "A. Person"}, run.folder)
    assert clear_files(run, monkeypatch, passed=False)["next"]["step"] == "final_files"


def test_the_command_line_refuses_the_repository_and_reports(tmp_path: Path, capsys: Any) -> None:
    request = tmp_path / "request.json"
    request.write_text(json.dumps({"title": "Synthetic", "acceptance_criteria": ["x"]}))
    inside = str(guided_run.REPO_ROOT / "tests")
    assert guided_run.main(["start", "--folder", inside, "--request", str(request)]) == 1
    assert "outside the repository" in capsys.readouterr().err
    folder = str(tmp_path / "run")
    assert guided_run.main(["next", "--folder", folder]) == 1
    assert guided_run.main(["start", "--folder", folder, "--request", str(request)]) == 0
    assert '"step": "1_customer_research"' in capsys.readouterr().out
    record = tmp_path / "record.json"
    record.write_text(json.dumps({**EVIDENCE, "source_type": "gossip"}))
    assert guided_run.main(["save", "--folder", folder, "--record", str(record)]) == 1
    assert "REFUSED: source_type: 'gossip'" in capsys.readouterr().err


# --- the runner itself ---------------------------------------------------------------------------


def test_resume_skips_finished_work_and_still_publishes_once() -> None:
    run = Run()
    first = run.go(**{"6_seo_assessment": lambda ctx, cfg: {"waiting_for": "designer"}})
    assert (first.waiting_at, first.waiting_for, first.blocked_at) == ("6_seo_assessment", "designer", None)

    def never(ctx: dict, cfg: dict) -> dict:
        raise AssertionError("finished work ran again")

    done = dict.fromkeys(first.completed_stages, never)
    second = run.go(resume=True, **done)
    assert second.block_reason is None and second.completed_stages == ORDER
    assert run.published == 1
    third = run.go(resume=True)
    assert third.blocked_at in {"9_owner_approval", "10_authorized_implementation"}
    assert run.published == 1


def test_a_checkpoint_alone_proves_nothing() -> None:
    run = Run()
    run.go(**{"2_opportunity_assessment": lambda ctx, cfg: {"waiting_for": "x"}})
    for path in run.drive.transport.list_paths("08 - Research and Evidence"):
        run.drive.transport._files.pop(path)
    seen: list[str] = []
    run.go(resume=True, **{"1_customer_research": lambda ctx, cfg: seen.append("ran") or {}})
    assert seen == ["ran"]


def test_a_failed_review_names_the_stage_to_return_to() -> None:
    run = Run(qa={"5_independent_educational_qa": {"verdict": "fail", "blocking_issues": ["Synthetic"]}})
    result = run.go()
    assert result.blocked_at == "5_independent_educational_qa"
    assert result.return_to == "4_product_specification"
    path = f"{SPECS}/SPEC-000001.json"
    review = run.drive.transport.read_json(f"{QA_FOLDER}/QA-000001.json")
    assert review["target_content_hash"] == canonical_content_hash(run.drive.transport.read_json(path))
