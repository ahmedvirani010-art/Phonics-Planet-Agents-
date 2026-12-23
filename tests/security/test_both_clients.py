"""The same forbidden write is refused by both Drive clients.

Two clients can write to Drive. Each case here runs through ``DriveMemoryClient`` and
through ``MemoryService``, so neither is a way around the other.
"""

from __future__ import annotations

from typing import Any

import pytest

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
    changed = {**stored, "status": "completed", "record_version": 2}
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
    "own-knowledge": (PI, KNOWLEDGE, "knowledge", rec("knowledge", **FRESH), "append_provisional_evidence"),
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
