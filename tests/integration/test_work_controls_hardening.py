"""Ways round the approval, task and read controls. Synthetic data only."""

from __future__ import annotations

import pytest

from core.canonical import canonical_content_hash
from core.exceptions import GovernanceViolationError, PermissionDeniedError
from tests.fixtures.records import PAST_ISO, make_valid_records, signed
from tests.integration.test_workflow_safety import (
    CI_ID,
    COS_ID,
    INITIATIVES,
    PI_ID,
    QA_ID,
    QUEUE,
    SEO_ID,
    SPECS,
    Desk,
    approval,
)

INIT = "INIT-000001"


def edit(desk: Desk, agent: str = COS_ID, **changes) -> dict:
    return desk.move(INITIATIVES, "initiative", INIT, agent, **changes)


def test_an_approved_initiative_keeps_its_scope_until_work_starts() -> None:
    desk = Desk("level_3", "prioritized")
    approval(desk)
    with pytest.raises(PermissionDeniedError, match="what the owner approved"):
        edit(desk, status="awaiting_approval", acceptance_criteria=["Never seen by the owner"])
    edit(desk, status="awaiting_approval")
    with pytest.raises(PermissionDeniedError, match="what the owner approved"):
        edit(desk, status="approved", acceptance_criteria=["Never seen by the owner"])
    assert edit(desk, status="approved")["status"] == "approved"


def test_started_work_keeps_its_scope_and_can_resume_after_a_block() -> None:
    desk = Desk("level_3", "awaiting_approval")
    approval(desk)
    edit(desk, status="approved")
    with pytest.raises(PermissionDeniedError, match="what the owner approved"):
        edit(desk, status="in_progress", title="Another product")
    edit(desk, status="in_progress")
    edit(desk, status="blocked", blockers=["Waiting for a file"])
    with pytest.raises(PermissionDeniedError, match="what the owner approved"):
        edit(desk, status="in_progress", requires_educational_qa=False)
    assert edit(desk, status="in_progress", blockers=[])["status"] == "in_progress"


def test_the_owner_may_change_the_scope() -> None:
    desk = Desk("level_3", "awaiting_approval")
    approval(desk)
    assert edit(desk, "owner", status="approved", acceptance_criteria=["New"])["status"] == "approved"


def test_an_approval_requested_for_an_older_version_cannot_be_signed() -> None:
    desk = Desk("level_3", "prioritized")
    pending = {
        **make_valid_records()["approval"],
        "status": "pending", "approval_status": "pending", "approved_by": COS_ID,
        "scope": "product_investment", "authorized_action": "start_initiative",
        "approval_stage": "production_investment_approval", "target_record_id": INIT,
        "target_record_version": 1, "target_content_hash": canonical_content_hash(desk.initiative),
        "expires_at": "2099-01-01T00:00:00Z",
    }
    pending.pop("signature")
    desk.centre.submit_owner_approval_request(desk.as_(COS_ID), pending)

    def sign() -> dict:
        owner = desk.as_("owner")
        ready = signed(desk.centre.prepare_owner_decision(owner, pending["id"], "approved", 1, PAST_ISO))
        return desk.centre.record_owner_decision(
            owner, pending["id"], "approved", 1, PAST_ISO, ready["signature"]
        )["record"]

    changed = edit(desk, status="awaiting_approval", acceptance_criteria=["Never seen by the owner"])
    with pytest.raises(PermissionDeniedError, match="not the version this approval names"):
        sign()
    path = f"{INITIATIVES}/{INIT}.json"
    desk.drive.transport.write_json(path, desk.initiative)
    assert changed != desk.initiative
    assert sign()["status"] == "approved"


@pytest.mark.parametrize(
    "changes",
    [
        {"dependencies": []},
        {"acceptance_criteria": ["Anything"]},
        {"objective": "Something easier"},
        {"deliverable_type": None},
        {"initiative_id": "INIT-000002"},
    ],
)
def test_an_assignee_cannot_rewrite_its_own_task(changes: dict) -> None:
    desk = Desk()
    desk.task(1)
    if "dependencies" in changes:
        desk.task(2, dependencies=["TASK-000001"])
    else:
        desk.task(2, objective="Second")
    with pytest.raises(PermissionDeniedError, match="only the Chief of Staff may change"):
        desk.move(QUEUE, "task", "TASK-000002", CI_ID, status="in_progress", **changes)


def test_an_assignee_may_still_report_progress() -> None:
    desk = Desk()
    desk.task(1)
    moved = desk.move(
        QUEUE, "task", "TASK-000001", CI_ID, status="in_progress", evidence_refs=["EVD-000001"]
    )
    assert moved["status"] == "in_progress"


def test_an_author_cannot_mark_its_own_work_as_passed() -> None:
    desk = Desk()
    desk.spec("submitted_for_review")
    with pytest.raises(PermissionDeniedError):
        desk.move(SPECS, "deliverable", "SPEC-000001", PI_ID, status="qa_passed")


def test_a_task_names_work_from_its_own_initiative() -> None:
    desk = Desk()
    desk.task(1)
    desk.delegate(1)
    desk.move(QUEUE, "task", "TASK-000001", CI_ID, status="quality_review")
    other = {**make_valid_records()["evidence"], "related_records": ["INIT-000002"]}
    desk.drive.append_evidence(other, principal=desk.as_(CI_ID))
    with pytest.raises(PermissionDeniedError, match="names no saved work"):
        desk.move(
            QUEUE, "task", "TASK-000001", COS_ID, status="completed", evidence_refs=["EVD-000001"]
        )


@pytest.mark.parametrize("agent", [CI_ID, PI_ID, QA_ID])
def test_read_limits_hold_beside_the_work_controls(agent: str) -> None:
    desk = Desk()
    folder = "07 - Agent Working Memory/SEO-AEO-Listing Optimizer"
    desk.drive.transport.write_json(f"{folder}/NOTE-1.json", {"id": "NOTE-1", "classification": "internal"})
    with pytest.raises((PermissionDeniedError, GovernanceViolationError)):
        desk.drive.read_path(f"{folder}/NOTE-1.json", principal=desk.as_(agent))
    assert desk.drive.read_path(f"{folder}/NOTE-1.json", principal=desk.as_(SEO_ID))["id"] == "NOTE-1"
