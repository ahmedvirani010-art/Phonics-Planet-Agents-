"""The same forbidden write is refused by both Drive clients.

Two clients can write to Drive. Each case here runs through ``DriveMemoryClient`` and
through ``MemoryService``, so neither is a way around the other.
"""

from __future__ import annotations

from typing import Any

import pytest

from core.exceptions import PermissionDeniedError
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from services.governance_service import AGENT_ACTION_ALLOWLIST
from services.memory_service import MASTER_INDEX_PATH
from tests.fixtures.memory import P, make_stack
from tests.fixtures.records import make_valid_records

COS = "agent-chief-of-staff"
QA = "skill-educational-quality-assurance"
PI = "agent-product-innovation"
SEO = "agent-seo-marketplace"
KNOWLEDGE = "02 - Shared Business Knowledge/Product Intelligence"
WORK = "03 - Active Initiatives"
DECISIONS = "05 - Decisions and Approvals"
SPECS = "09 - Business Deliverables/Product Specifications"
QA_FOLDER = "09 - Business Deliverables/Quality Assurance"
RECORDS = make_valid_records()
ENVELOPE = {
    "id", "schema_version", "title", "status", "created_at", "updated_at", "created_by", "owner",
    "approval_status", "validation_status", "related_records", "evidence_refs", "record_version",
}


class Drive:
    def __init__(self, files: dict[str, Any]) -> None:
        self.transport = InMemoryTestDriveTransport(initial_files=files)
        self.client = DriveMemoryClient(self.transport)

    def attempt(self, agent: str, folder: str, schema: str, record: dict, version: int | None):
        principal = self.client.enforcer.auth_authority.issue_principal(agent)
        if version is None:
            yield lambda: self.client.create_record(folder, schema, record, principal=principal)
        else:
            yield lambda: self.client.update_record(
                folder, schema, record["id"], record, version, principal=principal
            )


class Memory:
    def __init__(self, files: dict[str, Any]) -> None:
        self.transport, self.client, _ = make_stack(initial_files=files)

    def attempt(self, agent: str, folder: str, schema: str, record: dict, version: int | None):
        # The caller names its action here, so every allowed one is tried.
        for action in sorted(AGENT_ACTION_ALLOWLIST[agent]):
            if version is None:
                yield lambda a=action: self.client.create_record(
                    folder, schema, record, actor=P(agent), action=a
                )
            else:
                yield lambda a=action: self.client.update_record(
                    folder, schema, record["id"], record, version, actor=P(agent), action=a
                )


@pytest.fixture(params=[Drive, Memory], ids=["drive-client", "memory-service"])
def client(request):
    return lambda files: request.param({MASTER_INDEX_PATH: {"schema_version": "1.0.0"}, **files})


def rec(kind: str, **changes: Any) -> dict[str, Any]:
    record = {**RECORDS[kind], **changes}
    if kind == "knowledge":
        record.setdefault("classification", "internal")
    return record


INSTRUCTION = {
    **{k: v for k, v in RECORDS["initiative"].items() if k in ENVELOPE},
    "id": "INST-000001",
    "status": "submitted",
    "created_by": "owner",
    "owner": "owner",
    "instruction_text": "Pause all publishing.",
    "priority": "high",
}
FRESH = {"validation_status": "captured", "approval_status": "pending"}
CREATE = {
    "constitution": (PI, "01 - Business Constitution", "knowledge", rec("knowledge", **FRESH)),
    "index": (PI, "00 - Master Index and Context", "knowledge", rec("knowledge", **FRESH)),
    "governance": (PI, "10 - Governance", "knowledge", rec("knowledge", **FRESH)),
    "archive": (PI, "99 - Archive", "knowledge", rec("knowledge", **FRESH)),
    "other-memory": (
        PI, "07 - Agent Working Memory/SEO and Marketplace", "knowledge", rec("knowledge", **FRESH),
    ),
    "other-area": (
        PI, "02 - Shared Business Knowledge/SEO Intelligence", "knowledge", rec("knowledge", **FRESH),
    ),
    "validated-knowledge": (
        PI, KNOWLEDGE, "knowledge", rec("knowledge", **{**FRESH, "validation_status": "validated"}),
    ),
    "approved-knowledge": (
        PI, KNOWLEDGE, "knowledge", rec("knowledge", **{**FRESH, "approval_status": "approved"}),
    ),
    "forged-approval": (PI, f"{DECISIONS}/Owner Approval Queue", "approval", rec("approval")),
    "cos-forged-approval": (COS, f"{DECISIONS}/Owner Approval Queue", "approval", rec("approval")),
    "cos-approval-elsewhere": (COS, DECISIONS, "approval", rec("approval")),
    "cos-owner-decision": (
        COS, DECISIONS, "decision",
        rec("decision", approving_authority="owner", status="approved"),
    ),
    "cos-constitution": (COS, "01 - Business Constitution", "knowledge", rec("knowledge")),
    "cos-in-agent-memory": (
        COS, "07 - Agent Working Memory/Product Innovation", "knowledge", rec("knowledge"),
    ),
    "cos-authoritative": (
        COS, "02 - Shared Business Knowledge", "knowledge",
        rec("knowledge", validation_status="authoritative"),
    ),
    "specialist-qa": (PI, QA_FOLDER, "quality-review", rec("quality-review", reviewer=PI)),
    "cos-educational-qa": (
        COS, QA_FOLDER, "quality-review", rec("quality-review", review_type="educational_qa"),
    ),
    "qa-outside-its-folder": (QA, SPECS, "quality-review", rec("quality-review")),
    "promotion-proposal": (
        COS, "11 - Staging and Review/Observation Promotions", "promotion-proposal",
        rec("promotion-proposal"),
    ),
    "wrong-folder-type": (COS, SPECS, "decision", rec("decision", approving_authority=COS)),
    "loose-schema": (PI, KNOWLEDGE, "entity", rec("knowledge", **FRESH)),
    "forged-handoff": (PI, WORK, "agent-handoff", rec("agent-handoff", from_agent=SEO, to_agent=COS)),
    "sideways-handoff": (PI, WORK, "agent-handoff", rec("agent-handoff", from_agent=PI, to_agent=SEO)),
    "new-task": (PI, WORK, "task", rec("task", assigned_to=PI)),
    "new-initiative": (PI, WORK, "initiative", rec("initiative")),
    "forged-owner-instruction": (PI, WORK, "owner-instruction", INSTRUCTION),
    "cos-owner-instruction": (COS, WORK, "owner-instruction", INSTRUCTION),
    "born-completed": (COS, WORK, "initiative", rec("initiative", status="completed")),
    "born-past-completion": (COS, WORK, "initiative", rec("initiative", status="performance_review")),
    "cos-claim-qa": (
        COS, QA_FOLDER, "quality-review",
        rec("quality-review", review_type="gtm_claim_qa", reviewer=COS),
    ),
    "qa-under-another-name": (
        COS, QA_FOLDER, "quality-review",
        rec("quality-review", review_type="deliverable_qa", reviewer=QA),
    ),
    "someone-elses-draft": (PI, SPECS, "deliverable", rec("deliverable", created_by=SEO, owner=SEO)),
    "cos-draft-as-specialist": (
        COS, SPECS, "deliverable", rec("deliverable", created_by=SEO, owner=SEO),
    ),
    "self-accepted": (
        PI, SPECS, "deliverable", rec("deliverable", created_by=PI, owner=PI, status="accepted"),
    ),
    "self-passed-qa": (
        PI, SPECS, "deliverable", rec("deliverable", created_by=PI, owner=PI, status="qa_passed"),
    ),
    "self-reviewed": (
        PI, SPECS, "deliverable", rec("deliverable", created_by=PI, owner=PI, reviewed_by="owner"),
    ),
    "cos-approves-owner-change": (
        COS, "11 - Staging and Review", "change-proposal",
        rec("change-proposal", required_authority="owner", status="approved"),
    ),
}


@pytest.mark.parametrize("case", CREATE)
def test_forbidden_create_is_refused(client, case: str) -> None:
    agent, folder, schema, record = CREATE[case]
    drive = client({})
    for attempt in drive.attempt(agent, folder, schema, record, None):
        with pytest.raises(Exception, match=r".") as caught:
            attempt()
        # Only the loose schema may fail on shape; the rest must be refused by a rule.
        allowed = {"PermissionDeniedError"} | ({"SchemaValidationError"} if case == "loose-schema" else set())
        assert type(caught.value).__name__ in allowed, caught.value
    assert not drive.transport.exists(f"{folder}/{record['id']}.json")


MINE = {"assigned_agents": [PI]}
UPDATE = {
    "unassigned-initiative": (PI, WORK, "initiative", rec("initiative"), {"title": "taken"}),
    "approve-own-initiative": (
        PI, WORK, "initiative", rec("initiative", status="awaiting_approval", **MINE),
        {"status": "approved"},
    ),
    "someone-elses-task": (PI, WORK, "task", rec("task", assigned_to=SEO), {"title": "taken"}),
    "reassign-task": (PI, WORK, "task", rec("task", assigned_to=PI), {"assigned_to": SEO}),
    "overturn-qa": (
        COS, QA_FOLDER, "quality-review",
        rec("quality-review", review_type="educational_qa", verdict="fail"), {"verdict": "pass"},
    ),
    "someone-elses-deliverable": (
        PI, SPECS, "deliverable", rec("deliverable", created_by=SEO, owner=SEO), {"title": "taken"},
    ),
    "authoritative-knowledge": (
        COS, "02 - Shared Business Knowledge", "knowledge",
        rec("knowledge", validation_status="authoritative"), {"title": "changed"},
    ),
    "complete-without-qa": (
        COS, WORK, "initiative", rec("initiative", status="quality_review"), {"status": "completed"},
    ),
    "reword-owner-instruction": (
        COS, WORK, "owner-instruction", INSTRUCTION, {"instruction_text": "Publish everything."},
    ),
    "specialist-triages-instruction": (
        PI, WORK, "owner-instruction", INSTRUCTION, {"status": "cancelled"},
    ),
    "rewrite-owner-decision": (
        COS, DECISIONS, "decision",
        rec("decision", approving_authority="owner", status="approved"),
        {"approving_authority": COS, "title": "changed"},
    ),
    "cancel-owner-decision": (
        COS, DECISIONS, "decision",
        rec("decision", approving_authority="owner", status="approved"), {"status": "rejected"},
    ),
    "reopen-owner-approval": (
        COS, f"{DECISIONS}/Owner Approval Queue", "approval", rec("approval"),
        {"status": "pending", "approved_by": COS},
    ),
    "overturn-claim-qa": (
        COS, QA_FOLDER, "quality-review",
        rec("quality-review", review_type="gtm_claim_qa", verdict="fail"), {"verdict": "pass"},
    ),
    "exempt-from-qa": (
        COS, WORK, "initiative", rec("initiative"),
        {"initiative_type": "operations", "requires_educational_qa": False},
    ),
    "declassify": (
        COS, "02 - Shared Business Knowledge", "knowledge",
        rec("knowledge", classification="restricted"), {"classification": "internal"},
    ),
    "self-accept": (
        PI, SPECS, "deliverable", rec("deliverable", created_by=PI, owner=PI), {"status": "accepted"},
    ),
    "change-author": (
        COS, SPECS, "deliverable", rec("deliverable", created_by=COS, owner=COS), {"created_by": PI},
    ),
}


@pytest.mark.parametrize("case", UPDATE)
def test_forbidden_update_is_refused(client, case: str) -> None:
    agent, folder, schema, stored, change = UPDATE[case]
    path = f"{folder}/{stored['id']}.json"
    drive = client({path: stored})
    version = stored["record_version"]
    for attempt in drive.attempt(
        agent, folder, schema, {**stored, **change, "record_version": version + 1}, version
    ):
        with pytest.raises(Exception, match=r".") as caught:
            attempt()
        assert type(caught.value).__name__ == "PermissionDeniedError"
    assert drive.transport.read_json(path) == stored


def test_status_cannot_skip_steps(client) -> None:
    stored = rec("initiative", status="researching")
    path = f"{WORK}/{stored['id']}.json"
    drive = client({path: stored})
    changed = {**stored, "status": "in_progress", "record_version": 2}
    if isinstance(drive, Drive):
        attempt = next(drive.attempt(COS, WORK, "initiative", changed, 1))
    else:
        attempt = lambda: drive.client.update_record(
            WORK, "initiative", stored["id"], changed, 1, actor=P(COS)
        )
    with pytest.raises(ValueError, match="lifecycle transition"):
        attempt()
    assert drive.transport.read_json(path) == stored


ALLOWED = {
    "own-knowledge": (
        PI, KNOWLEDGE, "knowledge", rec("knowledge", created_by=PI, **FRESH), "append_provisional_evidence",
    ),
    "own-draft": (
        PI, SPECS, "deliverable", rec("deliverable", created_by=PI, owner=PI), "create_deliverable_draft",
    ),
    "handoff": (
        PI, WORK, "agent-handoff", rec("agent-handoff", from_agent=PI, to_agent=COS),
        "update_assigned_initiative",
    ),
    "qa": (QA, QA_FOLDER, "quality-review", rec("quality-review", reviewer=QA), "create_qa_report"),
    "cos-initiative": (COS, WORK, "initiative", rec("initiative"), "write_drive_governed"),
}


@pytest.mark.parametrize("case", ALLOWED)
def test_normal_work_still_goes_through(client, case: str) -> None:
    agent, folder, schema, record, action = ALLOWED[case]
    drive = client({})
    if isinstance(drive, Drive):
        next(drive.attempt(agent, folder, schema, record, None))()
    else:
        drive.client.create_record(folder, schema, record, actor=P(agent), action=action)
    assert drive.transport.exists(f"{folder}/{record['id']}.json")


def update(drive, folder: str, schema: str, record_id: str, record: dict, version: int):
    """One Chief of Staff update under a record ID chosen by the caller."""
    if isinstance(drive, Drive):
        principal = drive.client.enforcer.auth_authority.issue_principal(COS)
        return drive.client.update_record(folder, schema, record_id, record, version, principal=principal)
    return drive.client.update_record(folder, schema, record_id, record, version, actor=P(COS))


def test_another_record_cannot_replace_a_failed_qa(client) -> None:
    failed = rec("quality-review", review_type="educational_qa", verdict="fail")
    path = f"{QA_FOLDER}/{failed['id']}.json"
    drive = client({path: failed})
    other = rec("deliverable", id="MKT-000002", created_by=COS, owner=COS, record_version=2)
    with pytest.raises((PermissionDeniedError, ValueError)):
        update(drive, QA_FOLDER, "deliverable", failed["id"], other, 1)
    assert drive.transport.read_json(path) == failed


@pytest.mark.parametrize("folder", [SPECS, "09 - Business Deliverables/Other"])
@pytest.mark.parametrize("nested", [False, True])
def test_a_spec_without_qa_blocks_completion_wherever_it_is(client, folder: str, nested: bool) -> None:
    stored = rec(
        "initiative", status="quality_review", initiative_type="operations", requires_educational_qa=False
    )
    spec = rec("deliverable", initiative_id=stored["id"])
    path = f"{WORK}/Product Development/{stored['id']}.json"
    drive = client({path: stored, f"{folder}/{spec['id']}.json": spec})
    layer, record_id = (WORK, f"Product Development/{stored['id']}") if nested else (
        f"{WORK}/Product Development", stored["id"]
    )
    with pytest.raises((PermissionDeniedError, ValueError)):
        update(drive, layer, "initiative", record_id, {**stored, "status": "completed", "record_version": 2}, 1)
    assert drive.transport.read_json(path) == stored


def test_owner_only_records_are_not_readable_by_specialists(client) -> None:
    secret = rec("knowledge", classification="owner_only")
    drive = client({f"{KNOWLEDGE}/{secret['id']}.json": secret})
    with pytest.raises(PermissionDeniedError):
        if isinstance(drive, Drive):
            principal = drive.client.enforcer.auth_authority.issue_principal(SEO)
            drive.client.get_record(KNOWLEDGE, secret["id"], principal)
        else:
            drive.client.get_record(KNOWLEDGE, secret["id"], caller=P(SEO))


def test_chief_of_staff_can_still_triage_an_instruction(client) -> None:
    drive = client({f"{WORK}/INST-000001.json": INSTRUCTION})
    update(drive, WORK, "owner-instruction", "INST-000001", {**INSTRUCTION, "status": "triaged", "record_version": 2}, 1)
    assert drive.transport.read_json(f"{WORK}/INST-000001.json")["status"] == "triaged"


def test_recovery_cannot_complete_an_initiative() -> None:
    stored = rec("initiative", status="quality_review")
    path = f"{WORK}/{stored['id']}.json"
    drive = Drive({MASTER_INDEX_PATH: {"schema_version": "1.0.0"}, path: stored})
    cos = drive.client.enforcer.auth_authority.issue_principal(COS)
    done = {**stored, "status": "completed", "record_version": 2}
    drive.client.save_checkpoint("x", done, cos)
    with pytest.raises(PermissionDeniedError):
        drive.client.reconcile_write(cos, path, {**done, "title": "other"}, "x", 1)
    assert drive.transport.read_json(path) == stored
