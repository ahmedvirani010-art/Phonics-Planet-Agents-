"""Switching to the eleven roles and back, on made-up records. No live record is touched.

The scratch copy is this repository with the switch undone. The tests the six earlier agents
passed before the switch run there unchanged, and records travel both ways.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from core.canonical import canonical_content_hash
from core.exceptions import GovernanceViolationError, PermissionDeniedError
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from tests.fixtures import hierarchy as h
from tests.fixtures.records import make_valid_records
from tests.fixtures.switch import copy_repository, switch_back

PREVIOUS = sorted(
    p.stem for p in (Path(__file__).parents[1] / "previous").glob("*.py") if p.stem != "switch_records"
)
TASKS = "03 - Active Initiatives/Task Queue"
SPECS = h.FOLDER["SPEC"]
REPLACED_BY = {
    "agent-product-innovation": h.ARCHITECT, "agent-seo-marketplace": h.LISTING,
    "agent-aeo-brand-authority": h.LISTING, h.OLD_QA: h.QA,
}


def python(root: Path, *args: str, timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args], cwd=root, capture_output=True, text=True, timeout=timeout, check=False,
        env={**os.environ, "PYTHONPATH": str(root), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"},
    )


@pytest.fixture(scope="module")
def back(tmp_path_factory) -> Path:
    return switch_back(copy_repository(tmp_path_factory.mktemp("back") / "copy"))


@pytest.fixture(scope="module")
def old_records(back, tmp_path_factory) -> dict[str, Any]:
    out = tmp_path_factory.mktemp("records") / "old.json"
    done = python(back, "-m", "tests.previous.switch_records", "make", str(out))
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(out.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def previous_runs(back) -> dict:
    flags = ("-m", "pytest", "-q", "-p", "no:cacheprovider")
    pool = ThreadPoolExecutor(os.cpu_count() or 2)
    found = {name: pool.submit(python, back, *flags, f"tests/previous/{name}.py") for name in PREVIOUS}
    pool.shutdown(wait=False)
    return found


def client(files: dict[str, Any]) -> DriveMemoryClient:
    return DriveMemoryClient(InMemoryTestDriveTransport(initial_files=copy.deepcopy(files)))


def principal(drive: DriveMemoryClient, agent: str) -> Any:
    return drive.enforcer.auth_authority.issue_principal(agent, assigned_initiatives={h.INITIATIVE})


def listing(files: dict[str, Any]) -> dict[str, tuple]:
    """ID, version, author, status and hash of every record."""
    return {
        p: (r.get("id"), r.get("record_version"), r.get("created_by"), r.get("status"), canonical_content_hash(r))
        for p, r in files.items()
    }


# --- back to the six agents, nothing written since (rollback A) ---


@pytest.mark.parametrize("name", PREVIOUS)
def test_the_earlier_tests_pass_again(previous_runs, name):
    done = previous_runs[name].result()
    assert done.returncode == 0, done.stdout[-6000:] + done.stderr[-2000:]
    assert " passed" in done.stdout and "skipped" not in done.stdout


def test_the_copy_passes_the_validator(back):
    done = python(back, "scripts/validation/validate_repo.py")
    assert done.returncode == 0, done.stdout[-4000:]


# --- old records after the switch (history) ---


def test_the_set_holds_every_kind_of_old_record(old_records):
    kinds = {str(r.get("id", "")).split("-")[0] for r in old_records.values()}
    assert {"INIT", "TASK", "HOF", "EVD", "DEC", "SPEC", "LIST", "AEO", "MKT", "QA", "APR", "DELIV"} <= kinds
    authors = {r.get("created_by") for r in old_records.values()}
    assert {*h.OLD, h.OLD_QA} <= authors


def test_the_chief_of_staff_reads_every_old_record_unchanged(old_records):
    drive = client(old_records)
    before = listing(old_records)
    for path in old_records:
        assert drive.read_path(path, principal=principal(drive, h.COS)) == old_records[path]
    after = {p: r for p, r in h.stored_files(drive.transport).items() if p in old_records}
    assert listing(after) == before


@pytest.mark.parametrize("old,new", REPLACED_BY.items())
def test_the_new_role_reads_the_work_of_the_role_it_replaces(old_records, old, new):
    drive = client(old_records)
    paths = [
        p for p, r in old_records.items()
        if r.get("created_by") == old and p.startswith(h.DELIVERABLES)
    ]
    assert paths
    for path in paths:
        assert drive.read_path(path, principal=principal(drive, new))["id"]


@pytest.mark.parametrize("kind,target", [("educational_qa", "SPEC-000001"), ("gtm_claim_qa", "LIST-000001")])
def test_an_old_verdict_still_binds_to_its_exact_target(old_records, kind, target):
    drive = client(old_records)
    path = next(p for p, r in old_records.items() if r.get("id") == target)
    assert drive.verify_deliverable_qa(path, kind)["reviewer"] == h.OLD_QA
    drive.transport.write_json(path, {**old_records[path], "summary": "changed"})
    with pytest.raises(PermissionDeniedError):
        drive.verify_deliverable_qa(path, kind)


@pytest.mark.parametrize("agent", [*h.OLD, h.OLD_QA])
def test_an_old_agent_can_do_nothing_after_the_switch(old_records, agent):
    drive = client(old_records)
    evidence = {**make_valid_records()["evidence"], "id": "EVD-000900", "created_by": agent, "owner": agent}
    with pytest.raises((PermissionDeniedError, GovernanceViolationError)):
        drive.read_path(f"{SPECS}/SPEC-000001.json", principal=principal(drive, agent))
    with pytest.raises((PermissionDeniedError, GovernanceViolationError)):
        drive.create_record("08 - Research and Evidence", "evidence", evidence, principal=principal(drive, agent))


# --- open work under an old ID can be moved ---


def change(drive: DriveMemoryClient, agent: str, folder: str, schema: str, rec_id: str, **changes: Any) -> dict:
    held = drive.transport.read_json(f"{folder}/{rec_id}.json")
    new = {**held, **changes, "record_version": held["record_version"] + 1}
    drive.update_record(folder, schema, rec_id, new, held["record_version"], principal=principal(drive, agent))
    return new


def test_open_tasks_move_to_the_new_role(old_records):
    drive = client(old_records)
    move = {"assigned_to": h.ARCHITECT, "reason": "Moved from the retired role"}
    for number, status in ((11, "pending"), (12, "in_progress")):
        rec_id = f"TASK-{number:06}"
        assert old_records[f"{TASKS}/{rec_id}.json"]["status"] == status
        with pytest.raises(PermissionDeniedError, match="not active and takes no work"):
            change(drive, h.COS, TASKS, "task", rec_id, assigned_to="agent-seo-marketplace", reason="Wrong way")
        assert change(drive, h.COS, TASKS, "task", rec_id, **move)["assigned_to"] == h.ARCHITECT


def test_an_open_draft_and_handoff_are_closed_without_losing_them(old_records):
    drive = client(old_records)
    with pytest.raises((PermissionDeniedError, GovernanceViolationError)):
        change(drive, h.ARCHITECT, SPECS, "deliverable", "SPEC-000050", summary="Taken over")
    done = change(drive, h.COS, SPECS, "deliverable", "SPEC-000050", status="archived")
    assert done["created_by"] == "agent-product-innovation"
    with pytest.raises(PermissionDeniedError):  # only the owner closes it: its recipient is retired
        change(drive, h.COS, h.WORK, "agent-handoff", "HOF-000050", status="accepted")
    with pytest.raises(PermissionDeniedError):  # closing it is not sending it on
        change(drive, "owner", h.WORK, "agent-handoff", "HOF-000050", to_agent="agent-product-innovation")
    closed = change(drive, "owner", h.WORK, "agent-handoff", "HOF-000050", status="rejected")
    assert closed["to_agent"] == "agent-seo-marketplace"


# --- back again after the new roles have worked (rollback B) ---


@pytest.fixture(scope="module")
def after_both(old_records) -> dict[str, Any]:
    """The old records, and one evidence record or verdict by each new role."""
    drive = client(old_records)
    base = {**make_valid_records()["evidence"], "related_records": [h.INITIATIVE]}
    for number, agent in enumerate(h.SPECIALISTS, 1):
        record = {
            **base, "id": f"EVD-{700 + number:06}", "finding": f"New {number}", "created_by": agent,
            "owner": agent, "locator": f"https://example.invalid/new-{number}",
        }
        drive.create_record("08 - Research and Evidence", "evidence", record, principal=principal(drive, agent))
    task = h.task(60, h.ARCHITECT, h.DIRECTOR, objective="New work")
    drive.create_record(TASKS, "task", task, principal=principal(drive, h.DIRECTOR))
    spec = drive.transport.read_json(f"{SPECS}/SPEC-000001.json")
    verdict = h.review(60, "specification_qa", spec)
    drive.create_record(h.REVIEWS, "quality-review", verdict, principal=principal(drive, h.QA))
    files = h.stored_files(drive.transport)
    assert {*h.SPECIALISTS, h.DIRECTOR, h.QA} <= {r.get("created_by") for r in files.values()}
    return files


def test_after_switching_back_every_record_reads_and_only_the_old_agents_work(back, after_both, tmp_path):
    given = tmp_path / "both.json"
    given.write_text(json.dumps(after_both), encoding="utf-8")
    done = python(back, "-m", "tests.previous.switch_records", "check", str(given))
    assert done.returncode == 0, done.stderr[-3000:]
    found = json.loads(done.stdout.strip().splitlines()[-1])
    assert found["unread"] == {} and found["unchanged"]
    working = {a for a, answer in found["agents"].items() if answer == "ok"}
    assert {*h.OLD, h.CUSTOMER} <= working
    assert not working & {h.DIRECTOR, h.QA, h.OPPORTUNITY, h.TEACHING, h.ARCHITECT, h.LISTING, h.ANALYST, *h.PLANNED}
    assert found["verdicts"] and set(found["verdicts"].values()) == {"ok"}


# --- a signed approval ---


def test_a_signed_approval_holds_for_the_unchanged_target_only(old_records):
    files = {p: r for p, r in old_records.items() if "/Execution Ledger/" not in p}  # not used yet
    drive = client(files)
    path = f"{h.FOLDER['LIST']}/LIST-000001.json"
    ask = {"approval_id": "APR-000001", "target_path": path}
    assert drive.enforcer.authorize(principal(drive, h.COS), "publish_live_listing", **ask)
    drive.transport.write_json(path, {**files[path], "summary": "changed"})
    with pytest.raises(GovernanceViolationError):
        drive.enforcer.authorize(principal(drive, h.COS), "publish_live_listing", **ask)
