"""Guided run of the eleven-role pipeline, on made-up data in a temporary folder.

The run of the earlier pipeline keeps its own tests in ``tests/previous``.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from jsonschema import ValidationError

from core.exceptions import PermissionDeniedError
from core.pipeline_profiles import active_profile
from scripts.workflow import guided_run
from scripts.workflow.guided_run import GuidedRun, GuidedRunError, open_run
from scripts.workflow.guided_target import OUTCOMES, TargetGuidedRun
from tests.fixtures.hierarchy import CUSTOMER, DIRECTOR, LISTING, REVIEWS, deviation
from tests.fixtures.records import signed

ORDER = list(active_profile().order)
OPTIONAL = {"0s_stop_confirmation", "7_aeo_assessment"}
FIVE, GATE, SIGN = "5_independent_educational_qa", "5g_build_decision", "5h_owner_specification_approval"
EVIDENCE = {
    "source_type": "owner_input", "origin": "synthetic", "locator": "Synthetic note 1",
    "finding": "Synthetic children lose their place", "limitations": "Made up",
}
DECISION = {
    "status": "approved", "decision_required": "Build it?", "alternatives": ["Build", "Do nothing"],
    "recommended_option": "Build", "rationale": "Synthetic",
}
CONTENT = {
    "opportunity_assessment": {"options": ["Build", "Stop"], "recommendation": "Build", "assumptions": ["x"]},
    "customer_research": {"personas": ["Parent"], "pains": ["Stalls"], "limitations": ["Synthetic"]},
    "instructional_blueprint": {
        "learner": "Knows single sounds", "objective": "Read a short sentence", "taught_patterns": ["a"],
        "items": ["sat"], "adult_script": "Say it.", "originality": "Own work",
    },
    "listing_draft": {"title": "Synthetic", "description": "Synthetic", "tags": ["synthetic"]},
    "aeo_content": {"questions": [{"question": "Q?", "answer": "A."}]},
    "executive_packet": {"decision_required": "Publish", "recommendation": "Yes", "risks": ["None seen"]},
}
SPEC = {
    "learner": "Knows single sounds", "objective": "Read a short sentence",
    "phonics_scope": ["a", "m", "s", "t"], "pages": [{"page": 1, "text": "Sam sat."}],
    "qa_criteria": ["Every word is taught"], "decodable": True, "taught_units": ["a", "m", "s", "t"],
    "taught_exceptions": [],
}
PASS = {"verdict": "pass", "findings": ["Checked"], "human_reviewer": "A. Teacher"}
FAIL = {**PASS, "verdict": "fail", "findings": ["S2 page 1: wrong order"], "blocking_issues": ["order"]}
FOUND = {
    "severity": "S2", "where": "page 1", "issue": "Untaught word", "evidence": "sat", "correction": "Teach it",
}


def work(content: dict[str, Any], **changes: Any) -> dict[str, Any]:
    return {"summary": "Synthetic", "content": content, "introduced_educational_claims": [], "position": "go", **changes}


def answer(outcome: str = "advance") -> dict[str, Any]:
    return {"outcome": outcome, "outcome_summary": "Enough to research"}


def reviewed(run: GuidedRun, *found: dict[str, Any]) -> dict[str, Any]:
    """Stand-in for the separate QA reviewer: the same findings for every record it was given."""
    task = json.loads((Path(run.review()["folder"]) / "TASK.json").read_text(encoding="utf-8"))
    run.findings({"reviews": [{**t, "findings": list(found), "not_checked": []} for t in task["targets"]]})
    return task


def judge(run: GuidedRun, record: dict[str, Any], **extra: Any) -> dict[str, Any]:
    """Every open review of this stage: first the separate reviewer, then the person."""
    stage = run.next()["step"]
    while (step := run.next())["step"] == stage:
        if "first" in step:
            reviewed(run)
            continue
        kind = step["save"].get("review_types", [None])[0]
        given = {**record, **({"ufli_deviations": []} if kind == "curriculum_alignment_qa" else {}), **extra}
        run.save(given)
    return step


@pytest.fixture
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TargetGuidedRun:
    def found(manifest: dict, base: Path) -> dict:
        """The PDF checker has its own tests; here it reports on a stand-in file."""
        digest = hashlib.sha256((base / "pack.pdf").read_bytes()).hexdigest()
        return {"files": [{"path": "pack.pdf", "pages": 1, "sha256": digest, "problems": []}], "passed": manifest["good"]}

    monkeypatch.setattr(guided_run, "check_manifest", found)
    guided = open_run(tmp_path / "run")
    guided.start({"title": "Synthetic pack", "acceptance_criteria": ["QA pass"]})
    return guided


def begin(run: GuidedRun) -> dict[str, Any]:
    return run.approve(signed(run.approval()))


def to_specification(run: GuidedRun) -> dict[str, Any]:
    begin(run)
    run.save(work(CONTENT["opportunity_assessment"]))
    run.save(answer())
    run.save(EVIDENCE)
    run.save(work(CONTENT["customer_research"]))
    run.save(work(CONTENT["opportunity_assessment"]))
    run.save(DECISION)
    return run.save(work(CONTENT["instructional_blueprint"]))["next"]


def to_build(run: GuidedRun) -> dict[str, Any]:
    to_specification(run)
    run.save(work(SPEC))
    assert judge(run, PASS)["step"] == GATE
    assert run.save(DECISION)["next"]["step"] == SIGN
    return run.approve(signed(run.approval()))


def build(run: GuidedRun, good: bool = True, body: bytes = b"synthetic") -> dict[str, Any]:
    (run.folder / "pack.pdf").write_bytes(body)
    manifest = {
        "files": [{"path": "pack.pdf"}], "viewed_by": "A. Person", "test_print": True,
        "proof_ref": "photo-1", "good": good,
    }
    return run.files(manifest, run.folder)["next"]


def to_owner(run: GuidedRun) -> dict[str, Any]:
    if run.next()["step"] == "0_commercial_screening":
        to_build(run)
    if run.next()["step"] == "6_seo_assessment":
        run.save(work(CONTENT["listing_draft"]))
    if run.next()["step"] == "7_aeo_assessment":
        run.save(work(CONTENT["aeo_content"]))
    assert build(run)["step"] == "6d_final_file_qa"
    assert judge(run, PASS)["step"] == "6e_listing_finalisation"
    run.save(work(CONTENT["listing_draft"], introduced_educational_claims=["Practises short a"]))
    assert judge(run, PASS)["step"] == "8bp_package_assembly"
    assert run.save(work(CONTENT["executive_packet"]))["next"]["step"] == "8br_package_acceptance_qa"
    assert judge(run, PASS)["step"] == "8c_cos_deliverable_qa"
    return judge(run, {"verdict": "pass", "findings": ["Complete"]})


@pytest.mark.parametrize("aeo", [False, True])
def test_a_whole_run_ends_at_the_owner(tmp_path: Path, run: GuidedRun, aeo: bool) -> None:
    if aeo:
        run = open_run(tmp_path / "with-aeo")
        run.start({"title": "Synthetic pack", "acceptance_criteria": ["QA pass"], "aeo": True})
    end = to_owner(run)
    assert end["step"] == "9_owner_approval" and end["role"] == "owner"
    skipped = {"0s_stop_confirmation"} | (set() if aeo else {"7_aeo_assessment"})
    assert end["done"] == [s for s in ORDER[: ORDER.index("9_owner_approval")] if s not in skipped]
    with pytest.raises(GuidedRunError, match="Nothing can be saved"):
        run.save(PASS)
    # A new session finds the same place from the saved records alone.
    again = open_run(run.folder)
    assert again.next() == end and again.status()["now"] == "9_owner_approval"
    # Nothing was published, and nobody outside the eleven roles wrote a record.
    read = run.drive.transport.read_json
    records = [read(p) for p in run.drive.transport.list_paths("") if "/APR-" not in p]
    authors = {r["created_by"] for r in records if "created_by" in r}
    assert authors == {s.owner for s in active_profile().stages.values()} - {"owner", "agent-performance-analyst"}
    assert not [p for p in run.drive.transport.list_paths("") if "Ledger/EXEC" in p]
    # A changed file or specification takes the run back.
    (run.folder / "pack.pdf").write_bytes(b"swapped")
    assert again.next()["step"] == "6b_product_build"
    revised = work({**SPEC, "objective": "Read two sentences"}, deliverable_type="product_specification")
    with pytest.raises(GuidedRunError, match="Nothing can be saved"):
        again.save(PASS)
    assert again.save(revised)["next"]["step"] == FIVE


def test_no_work_starts_before_the_owner_signs(run: GuidedRun) -> None:
    step = run.next()
    assert step["step"] == ORDER[0] and "signed owner approval" in step["blocked"]
    with pytest.raises(GuidedRunError, match="Nothing can be saved"):
        run.save(work(CONTENT["opportunity_assessment"]))
    record = run.approval()
    with pytest.raises(PermissionDeniedError, match="signature"):
        run.approve(record)
    with pytest.raises(PermissionDeniedError, match="signature"):
        run.approve({**signed(record), "updated_at": "2026-12-24T00:00:00Z"})
    assert run.approve(signed(record))["role"] == "agent-opportunity-intelligence"
    with pytest.raises(GuidedRunError, match="No owner approval"):
        run.approval()


def test_a_hold_waits_and_an_advance_goes_on(run: GuidedRun) -> None:
    begin(run)
    assert run.save(work(CONTENT["opportunity_assessment"]))["next"]["role"] == DIRECTOR
    with pytest.raises(GuidedRunError, match="Give outcome"):
        run.save({"outcome": "yes", "outcome_summary": "x"})
    assert run.next()["save"]["outcome"] == list(OUTCOMES)
    assert run.save(answer("hold"))["next"]["step"] == "0g_screening_decision"
    # New work on the idea needs a new answer.
    run.save(answer())
    kind = {"deliverable_type": "opportunity_assessment"}
    assert run.save(work(CONTENT["opportunity_assessment"], **kind))["next"]["step"] == "0g_screening_decision"
    assert run.save(answer())["next"]["step"] == "1_customer_research"


@pytest.mark.parametrize("position", ["stop", "go"])
def test_only_the_chief_of_staff_confirms_a_stop(run: GuidedRun, position: str) -> None:
    begin(run)
    run.save(work(CONTENT["opportunity_assessment"], position="stop"))
    step = run.save(answer("refer"))["next"]
    assert (step["step"], step["role"]) == ("0s_stop_confirmation", "agent-chief-of-staff")
    with pytest.raises(GuidedRunError, match="position"):
        run.save(DECISION)
    after = run.save({**DECISION, "position": position})["next"]
    if position == "stop":
        assert "decided to stop" in after["blocked"]
    else:
        assert after["step"] == "1_customer_research"


def test_failed_qa_goes_back_then_needs_a_decision(run: GuidedRun) -> None:
    to_specification(run)
    run.save(work(SPEC))
    step = run.save(FAIL)["next"]
    assert step["step"] == "4_product_specification"
    assert step["rework"][0]["findings"] == FAIL["findings"]
    assert run.save(work({**SPEC, "objective": "Second try"}))["next"]["step"] == FIVE
    stuck = run.save(FAIL)["next"]
    assert "DECISION REQUIRED" in stuck["blocked"] and "failed review 2 times" in stuck["blocked"]
    with pytest.raises(GuidedRunError):
        run.save(work({**SPEC, "objective": "Third try"}))
    run.save({**DECISION, "related_records": ["SPEC-000001"]})
    run.save(work({**SPEC, "objective": "Third try"}))
    assert judge(run, PASS)["step"] == GATE


def test_every_specification_needs_three_checks(run: GuidedRun) -> None:
    to_specification(run)
    left = run.save(work(SPEC))["next"]["save"]["review_types"]
    assert left == ["educational_qa", "curriculum_alignment_qa", "specification_qa"]
    seen = []
    for kind in left:
        seen.append(reviewed(run)["review_type"])
        extra = {"ufli_deviations": []} if kind == "curriculum_alignment_qa" else {}
        step = run.save({**PASS, "review_type": kind, **extra})["next"]
    assert seen == left and step["step"] == GATE
    with pytest.raises(GuidedRunError, match="Nothing is waiting for QA"):
        run.review()


def test_a_deviation_waits_for_the_owner_and_the_signature_names_it(run: GuidedRun) -> None:
    to_specification(run)
    run.save(work(SPEC))
    assert judge(run, PASS, ufli_deviations=[deviation()])["step"] == GATE
    assert "owner" in run.next()["first"]
    assert run.save(DECISION)["next"]["step"] == GATE
    ruling = {**DECISION, "approving_authority": "owner"}
    with pytest.raises(GuidedRunError, match="owner_confirmation"):
        run.save(ruling)
    saved = run.save({**ruling, "owner_confirmation": "Said yes in the call of 1 January"})
    assert saved["next"]["step"] == SIGN
    assert saved["saved"] in run.approval()["related_records"]


def test_the_owner_signs_the_exact_specification(run: GuidedRun) -> None:
    to_specification(run)
    run.save(work(SPEC))
    judge(run, PASS)
    run.save(DECISION)
    first = run.approval()
    assert (first["target_record_id"], first["authorized_action"]) == ("SPEC-000001", "commit_product_investment")
    with pytest.raises(PermissionDeniedError, match="signature"):
        run.approve(first)
    assert run.approval()["id"] == first["id"]
    # A changed specification needs new checks, a new decision and a new signature.
    run.save(work({**SPEC, "objective": "Changed"}, deliverable_type="product_specification"))
    judge(run, PASS)
    run.save(DECISION)
    second = run.approval()
    assert second["id"] != first["id"]
    assert second["target_content_hash"] != first["target_content_hash"]
    run.approve(signed(first))
    assert run.next()["step"] == SIGN
    assert run.approve(signed(second))["step"] == "6_seo_assessment"


def test_the_session_cannot_pass_its_own_work(run: GuidedRun) -> None:
    to_specification(run)
    run.save(work(SPEC))
    assert "independent-qa-reviewer" in run.next()["first"]
    with pytest.raises(GuidedRunError, match="has not checked this version"):
        run.save(PASS)
    reviewed(run)
    with pytest.raises(GuidedRunError, match="human_reviewer"):
        run.save({"verdict": "pass", "findings": ["Looks fine"]})
    with pytest.raises(GuidedRunError, match="changed since"):
        run.save({**PASS, "target_content_hash": "0" * 64})
    with pytest.raises(GuidedRunError, match="review_type must be"):
        run.save({**PASS, "review_type": "final_file_qa"})


def test_a_false_decodable_claim_is_refused(run: GuidedRun) -> None:
    to_specification(run)
    pages = [{"page": 1, "text": "Sam sat in the ship."}]
    with pytest.raises(GuidedRunError, match="ship"):
        run.save(work({**SPEC, "pages": pages}))
    with pytest.raises(GuidedRunError, match="decodable is true or false"):
        run.save(work({k: v for k, v in SPEC.items() if k != "decodable"}))
    assert run.save(work({**SPEC, "pages": pages, "decodable": False}))["saved"] == "SPEC-000001"


def test_files_need_a_person_a_proof_and_a_pass(run: GuidedRun) -> None:
    whole = {"files": [], "viewed_by": "A. Person", "test_print": True, "proof_ref": "photo-1"}
    begin(run)
    with pytest.raises(GuidedRunError, match="after educational QA"):
        run.files(whole, run.folder)


@pytest.mark.parametrize("missing", ["viewed_by", "test_print", "proof_ref"])
def test_a_file_check_without_proof_is_refused(run: GuidedRun, missing: str) -> None:
    to_build(run)
    run.save(work(CONTENT["listing_draft"]))
    whole = {"files": [], "viewed_by": "A. Person", "test_print": True, "proof_ref": "photo-1"}
    with pytest.raises(GuidedRunError, match=missing):
        run.files({k: v for k, v in whole.items() if k != missing}, run.folder)
    assert build(run, good=False)["step"] == "6b_product_build"
    assert not run.drive.transport.list_paths("09 - Business Deliverables/File Manifests")


def test_a_failed_file_goes_back_to_the_build(run: GuidedRun) -> None:
    to_build(run)
    run.save(work(CONTENT["listing_draft"]))
    build(run)
    step = run.save(FAIL)["next"]
    assert (step["step"], step["role"]) == ("6b_product_build", "person")
    assert build(run, body=b"corrected")["step"] == "6d_final_file_qa"


def test_the_command_line_refuses_the_repository_and_reports(tmp_path: Path, capsys: Any) -> None:
    request = tmp_path / "request.json"
    request.write_text(json.dumps({"title": "Synthetic", "acceptance_criteria": ["x"]}))
    inside = str(guided_run.REPO_ROOT / "tests")
    assert guided_run.main(["start", "--folder", inside, "--request", str(request)]) == 1
    assert "outside the repository" in capsys.readouterr().err
    folder = str(tmp_path / "run")
    assert guided_run.main(["next", "--folder", folder]) == 1
    assert guided_run.main(["start", "--folder", folder, "--request", str(request)]) == 0
    assert '"step": "0_commercial_screening"' in capsys.readouterr().out
    out = tmp_path / "approval.json"
    assert guided_run.main(["approval", "--folder", folder, "--out", str(out)]) == 0
    out.write_text(json.dumps(signed(json.loads(out.read_text()))))
    assert guided_run.main(["approve", "--folder", folder, "--signed", str(out)]) == 0
    record = tmp_path / "record.json"
    record.write_text(json.dumps({**EVIDENCE, "source_type": "gossip"}))
    capsys.readouterr()
    assert guided_run.main(["save", "--folder", folder, "--record", str(record)]) == 1
    assert "REFUSED: source_type: 'gossip'" in capsys.readouterr().err


def test_the_reviewer_sees_the_work_but_not_the_author(run: GuidedRun) -> None:
    to_specification(run)
    run.save(work(SPEC, summary="AUTHOR OPINION", review_notes="PLEASE PASS"))
    folder = Path(run.review()["folder"])
    assert sorted(p.name for p in folder.iterdir()) == [
        "SPEC-000001.json", "TASK.json", "source-DELIV-000003.json", "source-EVD-000001.json",
    ]
    seen = "".join(p.read_text(encoding="utf-8") for p in folder.iterdir())
    assert "Sam sat" in seen and "AUTHOR OPINION" not in seen and "PLEASE PASS" not in seen


def test_the_package_reviewer_sees_every_release_record_and_verdict(run: GuidedRun) -> None:
    to_owner(run)
    run.save(work({**CONTENT["executive_packet"], "risks": ["One"]}, deliverable_type="executive_packet"))
    seen = {p.name for p in Path(run.review()["folder"]).iterdir()}
    assert {"source-SPEC-000001.json", "source-LIST-000001.json", "file-1-pack.pdf"} <= seen
    assert len([n for n in seen if n.startswith("source-QA-")]) == 5
    assert not any(LISTING in p.read_text(errors="ignore") for p in (run.folder / "qa-review").iterdir())


def test_each_step_offers_only_the_records_it_needs(run: GuidedRun) -> None:
    to_specification(run)
    names = {p.rsplit("/", 1)[1][:-5] for p in run.next()["inputs"]}
    assert names == {"DELIV-000002", "DELIV-000003", "DEC-000001"}


def test_serious_findings_need_an_answer_from_a_person(run: GuidedRun) -> None:
    to_specification(run)
    run.save(work(SPEC))
    reviewed(run, FOUND, {**FOUND, "severity": "S4"})
    with pytest.raises(GuidedRunError, match=r"answer S1 and S2 findings \[1\]"):
        run.save(PASS)
    answers = [{"finding": 1, "answer": "The word is taught in lesson 2"}]
    # The session cannot replace what the reviewer said.
    run.save({**PASS, "answers": answers, "agent_findings": []})
    held = run.drive.transport.read_json(f"{REVIEWS}/QA-000001.json")
    assert [f["severity"] for f in held["agent_findings"]] == ["S2", "S4"]
    assert held["answers"] == answers


@pytest.mark.parametrize("change", ["hash", "record", "shape", "again"])
def test_a_reviewer_reply_must_fit_and_is_kept_once(run: GuidedRun, change: str) -> None:
    to_specification(run)
    run.save(work(SPEC))
    task = json.loads((Path(run.review()["folder"]) / "TASK.json").read_text(encoding="utf-8"))
    item = {**task["targets"][0], "findings": [FOUND], "not_checked": []}
    if change == "again":
        for _ in range(3):  # one reply for each of the three checks
            run.findings({"reviews": [item]})
        item["findings"] = []
    item |= {
        "hash": {"target_content_hash": "0" * 64},
        "record": {"target_record_id": "SPEC-000009"},
        "shape": {"findings": [{**FOUND, "severity": "fine"}]},
    }.get(change, {})
    with pytest.raises((GuidedRunError, ValidationError)):
        run.findings({"reviews": [item]})
    if change == "again":
        with pytest.raises(GuidedRunError, match="already checked"):
            run.review()


def test_work_goes_back_when_its_specification_changes(run: GuidedRun) -> None:
    to_build(run)
    run.save(work(CONTENT["listing_draft"], bound_refs=[], based_on={"record_id": "SPEC-000009"}))
    listing = run.drive.transport.read_json("09 - Business Deliverables/Listing Recommendations/LIST-000001.json")
    assert [r["record_id"] for r in listing["bound_refs"]] == ["SPEC-000001"]
    assert run.save(work({**SPEC, "objective": "Changed"}, deliverable_type="product_specification"))
    judge(run, PASS)
    run.save(DECISION)
    step = run.approve(signed(run.approval()))
    assert step["step"] == "6_seo_assessment" and step["rework"][0]["record"] == "LIST-000001"


def test_opposite_positions_wait_for_a_decision(run: GuidedRun) -> None:
    begin(run)
    with pytest.raises(GuidedRunError, match="State your position"):
        run.save({k: v for k, v in work(CONTENT["opportunity_assessment"]).items() if k != "position"})
    to_spec = work(CONTENT["opportunity_assessment"], position="stop")
    run.save(to_spec)
    run.save(answer())
    run.save(EVIDENCE)
    run.save(work(CONTENT["customer_research"], position="stop"))
    run.save(to_spec)
    run.save(DECISION)
    run.save({k: v for k, v in work(CONTENT["instructional_blueprint"]).items() if k != "position"})
    step = run.save(work(SPEC))["next"]
    assert "DELIV-000001 says stop" in step["blocked"] and "SPEC-000001 says go" in step["blocked"]
    assert run.report()["waiting_for"] == "decision"
    ruling = {**DECISION, "position": "go", "related_records": ["DELIV-000001", "DELIV-000002"]}
    with pytest.raises(GuidedRunError, match="overrules"):
        run.save({**ruling, "related_records": []})
    assert "blocked" not in run.save(ruling)["next"]


def test_the_report_is_built_from_saved_records(run: GuidedRun) -> None:
    to_specification(run)
    run.save(work(SPEC))
    reviewed(run, FOUND)
    run.save(FAIL)
    run.save(work({**SPEC, "objective": "Second try"}))
    judge(run, PASS)
    log = run.folder / guided_run.LOG
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    start = datetime(2026, 1, 1, tzinfo=UTC)
    for hour, line in enumerate(lines):
        line["at"] = (start + timedelta(hours=hour)).isoformat()
    log.write_text("\n".join(map(json.dumps, lines)), encoding="utf-8")
    report = run.report()
    spec = next(r for r in report["records"] if r["id"] == "SPEC-000001")
    assert spec == {"id": "SPEC-000001", "versions": 2, "reviews_passed": 3, "reviews_not_passed": 1}
    assert report["serious_findings_by_reviewer"] == 1
    assert (report["now"], report["waiting_for"], report["open_decisions"]) == (GATE, "agent-chief-of-staff", [])
    assert sum(report["elapsed_hours"].values()) == len(lines) - 1
    assert report["elapsed_hours"]["owner approval"] == 1


def test_evidence_belongs_to_the_role_that_found_it(run: GuidedRun) -> None:
    begin(run)
    run.save(EVIDENCE)
    run.save(work(CONTENT["opportunity_assessment"]))
    run.save(answer())
    run.save({**EVIDENCE, "locator": "Synthetic note 2", "finding": "Another synthetic finding"})
    held = [run.drive.transport.read_json(f"08 - Research and Evidence/Raw Research/EVD-00000{n}.json") for n in (1, 2)]
    assert [h["created_by"] for h in held] == ["agent-opportunity-intelligence", CUSTOMER]
    research = run.save(work(CONTENT["customer_research"]))["saved"]
    path = f"09 - Business Deliverables/Customer Research/{research}.json"
    assert run.drive.transport.read_json(path)["evidence_refs"] == ["EVD-000001", "EVD-000002"]


def test_the_reviewer_can_only_read() -> None:
    text = (guided_run.REPO_ROOT / guided_run.QA_AGENT_FILE).read_text(encoding="utf-8")
    assert "\ntools: Read, Grep, Glob\n" in text.split("---")[1]
