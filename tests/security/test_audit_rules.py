"""Rules the independent audit found open, or enforced but protected by no test."""

from __future__ import annotations

from typing import Any

import pytest

from core.canonical import canonical_content_hash, normalize_drive_path
from core.exceptions import ApprovalError, GovernanceViolationError, PermissionDeniedError
from core.write_policy import CHECKPOINTS, WritePolicy
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from services.approval_service import ApprovalService
from tests.fixtures.ledger import TARGET_PATH, bound, open_ledger, publish
from tests.fixtures.records import FUTURE_ISO, NOW, make_valid_records, signed

COS = "agent-chief-of-staff"
QA = "skill-educational-quality-assurance"
PI = "agent-product-innovation"
SEO = "agent-seo-marketplace"
WORK = "03 - Active Initiatives"
SPECS = "09 - Business Deliverables/Product Specifications"
QA_FOLDER = "09 - Business Deliverables/Quality Assurance"
RECORDS = make_valid_records()


def policy(files: dict[str, Any] | None = None) -> WritePolicy:
    return WritePolicy(InMemoryTestDriveTransport(initial_files=files or {}))


def approval(**changes: Any) -> dict[str, Any]:
    return bound({**RECORDS["approval"], "expires_at": FUTURE_ISO, "target_record_id": "INIT-000001",
                  "target_record_version": 1, **changes})


def reserve(record: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
    ledger = open_ledger(record)
    principal = ledger.auth_authority.issue_principal(SEO, now=NOW)
    return ledger.reserve_execution(
        principal, "publish_live_listing", record["id"], TARGET_PATH, now=NOW, **kwargs
    )


# --- Approvals ---


def test_a_valid_approval_is_accepted() -> None:
    assert reserve(approval())["state"] == "reserved"


@pytest.mark.parametrize("change", [{"signature": None}, {"signature": "0" * 64}, {"title": "changed"}])
def test_approval_service_checks_the_owner_signature(change: dict[str, Any]) -> None:
    record = {**signed({**RECORDS["approval"], "expires_at": FUTURE_ISO}), **change}
    if record["signature"] is None:
        del record["signature"]
    with pytest.raises(ApprovalError, match="signature|signed"):
        ApprovalService().verify_approval(
            record, required_scope=record["scope"], target_record_id=record["target_record_id"], now=NOW
        )


def test_approval_for_an_earlier_stage_does_not_publish() -> None:
    with pytest.raises(GovernanceViolationError, match="stage"):
        reserve(approval(approval_stage="draft_approval"))


def test_unmet_condition_stops_publishing() -> None:
    record = approval(conditions=["price confirmed"])
    with pytest.raises(GovernanceViolationError, match="unmet conditions"):
        reserve(record)
    assert reserve(record, satisfied_conditions={"price confirmed"})["state"] == "reserved"


def test_payload_the_owner_did_not_approve_is_refused() -> None:
    payload = {"price": 5}
    with pytest.raises(GovernanceViolationError, match="names no action_payload_hash"):
        reserve(approval(), action_payload=payload)
    record = approval(action_payload_hash=canonical_content_hash(payload))
    with pytest.raises(GovernanceViolationError, match="payload mismatch"):
        reserve(record, action_payload={"price": 6})
    assert reserve(record, action_payload=payload)["state"] == "reserved"


def test_used_approval_no_longer_authorizes() -> None:
    ledger = open_ledger(approval())
    principal = ledger.auth_authority.issue_principal(SEO, now=NOW)
    call = {"approval_id": "APR-000001", "target_path": TARGET_PATH, "now": NOW}
    ledger.authorize(principal, "publish_live_listing", **call)
    publish(ledger)
    with pytest.raises(GovernanceViolationError, match="replay blocked"):
        ledger.authorize(principal, "publish_live_listing", **call)


# --- QA records ---


def qa_files(**qa: Any) -> dict[str, Any]:
    spec = {**RECORDS["deliverable"], "created_by": qa.pop("author", PI)}
    review = {
        **RECORDS["quality-review"], "review_type": "educational_qa", "reviewer": QA, "verdict": "pass",
        "blocking_issues": [], "target_record_id": spec["id"],
        "target_record_version": spec["record_version"],
        "target_content_hash": canonical_content_hash(spec), **qa,
    }
    return {f"{SPECS}/{spec['id']}.json": spec, f"{QA_FOLDER}/{review['id']}.json": review}


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({}, None),
        ({"reviewer": COS}, "must be authored by"),
        ({"author": QA}, "self-approval"),
        ({"blocking_issues": ["wrong phoneme"]}, "unresolved blocking_issues"),
    ],
    ids=["valid", "wrong-reviewer", "own-work", "blocking-issue"],
)
def test_stored_qa_record_is_checked_again(change: dict[str, Any], message: str | None) -> None:
    files = qa_files(**change)
    check = policy(files).verify_deliverable_qa
    if message is None:
        assert check(next(iter(files)))["verdict"] == "pass"
    else:
        with pytest.raises(PermissionDeniedError, match=message):
            check(next(iter(files)))


# --- Who may write what ---


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("05 - Decisions and Approvals/Execution Ledger/EXEC-APR-000001.json", "Execution Ledger"),
        ("10 - Governance/Audit Log/AUD-1.json", "Audit Log"),
    ],
)
def test_ledger_and_audit_log_take_no_direct_writes(path: str, message: str) -> None:
    with pytest.raises(PermissionDeniedError, match=message):
        policy().check(COS, path)


def test_session_reaches_only_its_assigned_tasks() -> None:
    task = {**RECORDS["task"], "assigned_to": PI}
    call = {"record": {**task, "title": "x"}, "existing": task, "schema_name": "task"}
    path = f"{WORK}/{task['id']}.json"
    policy().check(PI, path, assigned_tasks={task["id"]}, **call)
    with pytest.raises(PermissionDeniedError, match="Session scope"):
        policy().check(PI, path, assigned_tasks={"TASK-000999"}, **call)


@pytest.mark.parametrize(
    ("agent", "folder", "schema", "author"),
    [
        (PI, WORK, "agent-handoff", "from_agent"),
        ("agent-customer-intelligence", "08 - Research and Evidence", "evidence", "created_by"),
    ],
)
def test_specialist_cannot_replace_another_agents_record(
    agent: str, folder: str, schema: str, author: str
) -> None:
    mine = {**RECORDS[schema], author: agent, "created_by": agent}
    if schema == "agent-handoff":
        mine["to_agent"] = COS
    path = f"{folder}/{mine['id']}.json"
    policy().check(agent, path, record=mine, existing=mine, schema_name=schema)
    with pytest.raises(PermissionDeniedError):
        policy().check(agent, path, record=mine, existing={**mine, author: SEO}, schema_name=schema)


@pytest.mark.parametrize("name", ["pre-update-INIT-000001-v1", "reconcile-INIT-000001-v1"])
def test_recovery_checkpoints_cannot_be_planted(name: str) -> None:
    client = DriveMemoryClient(InMemoryTestDriveTransport(initial_files={}))
    principal = client.enforcer.auth_authority.issue_principal(SEO)
    with pytest.raises(PermissionDeniedError, match="reserved"):
        client.save_checkpoint(name, {"x": 1}, principal)
    assert client.transport.list_paths(CHECKPOINTS) == []
    client.save_checkpoint("my-notes", {"x": 1}, principal)


@pytest.mark.parametrize("char", ["\u202e", "\u200b", "\x07", "\n"])
def test_invisible_characters_in_a_path_are_refused(char: str) -> None:
    with pytest.raises(PermissionDeniedError, match="Invalid characters"):
        normalize_drive_path(f"{SPECS}/{char}/SPEC-000001.json")


def test_record_id_must_match_its_file_and_the_record_it_replaces() -> None:
    record = {**RECORDS["deliverable"], "created_by": COS, "owner": COS}
    path = f"{SPECS}/{record['id']}.json"
    policy().check(COS, path, record=record, existing=record, schema_name="deliverable")
    with pytest.raises(PermissionDeniedError, match="cannot be stored as"):
        policy().check(COS, f"{SPECS}/SPEC-000777.json", record=record, schema_name="deliverable")
    with pytest.raises(PermissionDeniedError, match="cannot replace"):
        policy().check(
            COS, path, record=record, existing={**record, "id": "SPEC-000777"}, schema_name="deliverable"
        )
