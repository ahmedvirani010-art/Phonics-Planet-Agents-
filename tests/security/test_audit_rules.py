"""Rules the independent audit found open, or enforced but protected by no test."""

from __future__ import annotations

from typing import Any

import pytest

from core.canonical import canonical_content_hash, normalize_drive_path
from core.exceptions import ApprovalError, GovernanceViolationError, PermissionDeniedError
from core.pipeline_profiles import CURRENT, PROFILES
from core.write_policy import CHECKPOINTS, WritePolicy
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from services.approval_service import ApprovalService
from tests.fixtures.ledger import TARGET_PATH, bound, open_ledger, publish
from tests.fixtures.records import FUTURE_ISO, NOW, make_valid_records, signed

COS = "agent-chief-of-staff"
QA = "agent-independent-qa"
PI = "agent-product-architect"
SEO = "agent-seo-aeo-listing-optimizer"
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
    principal = ledger.auth_authority.issue_principal(COS, now=NOW)
    return ledger.reserve_execution(
        principal, "publish_live_listing", record["id"], TARGET_PATH, now=NOW, **kwargs
    )


# --- Approvals ---


def test_a_valid_approval_is_accepted() -> None:
    assert reserve(approval())["state"] == "reserved"


@pytest.mark.parametrize("change", [{"signature": None}, {"signature": "0" * 64}, {"signature": "0" * 128}, {"title": "changed"}])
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
    principal = ledger.auth_authority.issue_principal(COS, now=NOW)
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


# --- Second audit recheck ---

DECISIONS = "05 - Decisions and Approvals/Decision Ledger"
STAGING = "11 - Staging and Review"


@pytest.mark.parametrize("name", ["QA-000002", "DEC-000001", "INST-000001", "INIT-000001"])
def test_content_without_the_records_id_cannot_erase_it(name: str) -> None:
    path = f"{QA_FOLDER}/{name}.json"
    for agent in (COS, PI):
        for existing in ({"id": name}, None):
            with pytest.raises(PermissionDeniedError, match="cannot (replace|be stored)"):
                policy().check(agent, path, record={"record_version": 1}, existing=existing)


def decision(**changes: Any) -> dict[str, Any]:
    return {**RECORDS["decision"], "approving_authority": "owner", "status": "proposed",
            "approval_status": "pending", **changes}


def write_as_cos(schema: str, folder: str, before: dict[str, Any], after: dict[str, Any]) -> None:
    policy().check(COS, f"{folder}/{before['id']}.json", record=after, existing=before, schema_name=schema)


@pytest.mark.parametrize(
    ("before", "change"),
    [
        ({}, {"status": "approved"}),
        ({}, {"approving_authority": COS}),
        ({"status": "rejected"}, {"status": "approved"}),
        ({"status": "rejected"}, {"rationale": "again"}),
        ({"status": "approved"}, {"rationale": "other"}),
    ],
)
def test_owner_reserved_decision_stays_with_the_owner(before: dict, change: dict) -> None:
    old = decision(**before)
    with pytest.raises(PermissionDeniedError, match="Only the owner|cannot mark owner-reserved"):
        write_as_cos("decision", DECISIONS, old, {**old, **change})


def proposal(**changes: Any) -> dict[str, Any]:
    return {**RECORDS["change-proposal"], "required_authority": "owner", "status": "proposed",
            "approval_status": "pending", **changes}


@pytest.mark.parametrize(
    ("before", "change"),
    [
        ({}, {"required_authority": COS}),
        ({}, {"status": "applied"}),
        ({"status": "approved"}, {"reason": "other"}),
    ],
)
def test_owner_reserved_proposal_stays_with_the_owner(before: dict, change: dict) -> None:
    old = proposal(**before)
    with pytest.raises(PermissionDeniedError, match="Only the owner"):
        write_as_cos("change-proposal", STAGING, old, {**old, **change})


def test_an_owner_approved_proposal_can_still_be_applied() -> None:
    old = proposal(status="approved")
    write_as_cos("change-proposal", STAGING, old, {**old, "status": "applied"})


def spec_record(**changes: Any) -> dict[str, Any]:
    return {**RECORDS["deliverable"], "created_by": PI, "owner": PI, **changes}


def write_spec(agent: str, before: dict[str, Any], after: dict[str, Any]) -> None:
    policy().check(agent, f"{SPECS}/{before['id']}.json", record=after, existing=before,
                   schema_name="deliverable")


@pytest.mark.parametrize("agent", [PI, COS])
def test_a_deliverable_cannot_leave_its_initiative(agent: str) -> None:
    before = spec_record(created_by=agent, owner=agent)
    with pytest.raises(PermissionDeniedError, match="off its initiative"):
        write_spec(agent, before, {**before, "initiative_id": "INIT-000999"})


SPEC_CONTENT = {"learner": "x", "objective": "x", "phonics_scope": ["a"], "pages": [1], "qa_criteria": ["x"]}


def test_changed_content_loses_its_review_and_can_be_resubmitted() -> None:
    before = spec_record(status="accepted", reviewed_by="owner")
    with pytest.raises(PermissionDeniedError, match="loses its review"):
        write_spec(PI, before, {**before, "summary": "swapped"})
    again = {k: v for k, v in before.items() if k != "reviewed_by"}
    write_spec(PI, before, {**again, "summary": "revised", "status": "submitted_for_review",
                                      "content": SPEC_CONTENT})


def test_specification_and_claims_are_judged_by_content_not_id() -> None:
    mkt = spec_record(id="MKT-000001", deliverable_type="product_specification")
    listing = spec_record(id="LIST-000001", deliverable_type="listing_draft")
    listing.pop("introduced_educational_claims", None)
    files = {f"09 - Business Deliverables/Marketing/{mkt['id']}.json": mkt,
             f"09 - Business Deliverables/Listing Recommendations/{listing['id']}.json": listing}
    specs, others = policy(files).split_deliverables(mkt["initiative_id"])
    assert [doc["id"] for _, doc in specs] == ["MKT-000001"] and len(others) == 1
    # The old pipeline asks what a listing claims; the target checks every listing in any case.
    old = WritePolicy(InMemoryTestDriveTransport(initial_files=files), profile=PROFILES[CURRENT])
    with pytest.raises(PermissionDeniedError, match="does not say"):
        old.check_completion(mkt["initiative_id"], RECORDS["initiative"])
    with pytest.raises(PermissionDeniedError, match="no current file manifest"):
        policy(files).check_completion(mkt["initiative_id"], RECORDS["initiative"])


def secret_records() -> dict[str, Any]:
    hidden = {"classification": "owner_only"}
    return {
        f"{CHECKPOINTS}/pre-update-X.json": {**hidden, "id": "X"},
        "05 - Decisions and Approvals/Owner Approval Queue/APR-000001.json": {
            **approval(status="pending"), **hidden},
        "00 - Master Index and Context/Master-Memory-Index.json": {"schema_version": "1"},
        f"{WORK}/INIT-000001.json": {**RECORDS["initiative"], **hidden},
        f"{DECISIONS}/DEC-000001.json": {**decision(status="approved"), **hidden},
        "02 - Shared Business Knowledge/KB-000001.json": {**RECORDS["knowledge"], **hidden},
    }


def test_drive_client_reads_do_not_leak_owner_only_records() -> None:
    client = DriveMemoryClient(InMemoryTestDriveTransport(initial_files=secret_records()))
    seo = client.enforcer.auth_authority.issue_principal(SEO)
    with pytest.raises(PermissionDeniedError, match="may not read this checkpoint"):
        client.load_checkpoint("pre-update-X", seo)
    with pytest.raises(PermissionDeniedError, match="not cleared"):
        client.read_path("02 - Shared Business Knowledge/KB-000001.json", seo)
    with pytest.raises(PermissionDeniedError, match="may not read this folder"):
        client.get_pending_approvals(seo)
    found = client.get_context(seo, initiative_id="INIT-000001", knowledge_ids=["KB-000001"])
    assert not found["initiative"] and not found["applicable_decisions"]
    assert "KB-000001" not in str(found)


def test_the_context_package_withholds_an_uncleared_constitution_document() -> None:
    rule = {**RECORDS["knowledge"], "id": "KB-000009", "statement": "Owner rule text.", "classification": "restricted"}
    public = {**RECORDS["knowledge"], "id": "KB-000008", "classification": "internal"}
    files = {
        "00 - Master Index and Context/Master-Memory-Index.json": {"schema_version": "1"},
        **{f"01 - Business Constitution/{r['id']}.json": r for r in (rule, public)},
    }
    client = DriveMemoryClient(InMemoryTestDriveTransport(initial_files=files))
    found = {a: client.get_context(client.enforcer.auth_authority.issue_principal(a)) for a in (SEO, COS)}
    assert [d["id"] for d in found[SEO]["constitution"]] == ["KB-000008"]
    assert found[SEO]["constitution_withheld"] == 1 and "KB-000009" not in str(found[SEO])
    assert len(found[COS]["constitution"]) == 2 and found[COS]["constitution_withheld"] == 0
    # Rules that exist but are withheld are not reported as missing.
    client.transport.delete_file("01 - Business Constitution/KB-000008.json")
    seo = client.get_context(client.enforcer.auth_authority.issue_principal(SEO))
    assert not seo["constitution"] and not seo["constitution_missing"]


def test_uncleared_agent_cannot_overwrite_a_record_it_cannot_read() -> None:
    old = {**RECORDS["knowledge"], "classification": "owner_only"}
    with pytest.raises(PermissionDeniedError, match="not cleared"):
        policy().check(SEO, f"02 - Shared Business Knowledge/{old['id']}.json", record=old, existing=old)


@pytest.mark.parametrize(
    ("schema", "folder"),
    [("evidence", "08 - Research and Evidence"), ("knowledge", "02 - Shared Business Knowledge")],
)
def test_specialist_cannot_sign_or_edit_as_another_agent(schema: str, folder: str) -> None:
    agent = "agent-customer-intelligence"
    other = {**RECORDS[schema], "created_by": COS, "validation_status": "provisional"}
    other.pop("approval_status", None)
    path = f"{folder}/{other['id']}.json"
    with pytest.raises(PermissionDeniedError, match="as another agent|not authorized"):
        policy().check(agent, path, record=other, schema_name=schema)
    mine = {**other, "created_by": agent}
    with pytest.raises(PermissionDeniedError, match="another agent's|not authorized"):
        policy().check(agent, path, record=mine, existing=other, schema_name=schema)
