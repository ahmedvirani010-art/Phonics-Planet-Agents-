"""Agents read only the folders the permission contract gives them, in both Drive clients (#69)."""

from __future__ import annotations

from typing import Any

import pytest

from core.exceptions import GovernanceViolationError, PermissionDeniedError
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from services.governance_service import (
    AGENT_ACTION_ALLOWLIST,
    AGENT_WORKING_MEMORY_FOLDERS,
    GovernancePolicy,
    GovernanceService,
)
from services.knowledge_wiki_service import SourceVerificationError
from services.memory_service import RetrievalRequest
from services.retrieval_service import HybridRetrievalService, TaskAwareRetrievalRequest
from tests.fixtures.memory import P, make_stack

COS = "agent-chief-of-staff"
QA = "agent-independent-qa"
PI = "agent-product-architect"
SEO = "agent-seo-aeo-listing-optimizer"
WORKING = "07 - Agent Working Memory"
SEO_FOLDER = f"{WORKING}/SEO-AEO-Listing Optimizer"
CHECKPOINT = f"{WORKING}/Checkpoints"
CONTRACT = GovernancePolicy.from_yaml().contract
LAYERS = CONTRACT["drive_layers"]
ROLES = {COS: "chief_of_staff", QA: "qa_skill", "agent-product-director": "product_director"}
NOTE = {"id": "NOTE-1", "classification": "internal", "text": "private notes"}
SAVED = {**NOTE, "saved_by": PI}
FILES = {f"{SEO_FOLDER}/NOTE-1.json": NOTE, f"{CHECKPOINT}/NOTE-1.json": SAVED}


def memory_read(agent_id: str, folder: str) -> dict[str, Any]:
    _, memory, _ = make_stack(initial_files=FILES)
    return memory.get_record(folder, "NOTE-1", caller=P(agent_id))


def drive_read(agent_id: str, folder: str) -> dict[str, Any]:
    client = DriveMemoryClient(InMemoryTestDriveTransport(initial_files=FILES))
    return client.get_record(folder, "NOTE-1", principal=client.enforcer.auth_authority.issue_principal(agent_id))


both_clients = pytest.mark.parametrize("read", [memory_read, drive_read])


@both_clients
@pytest.mark.parametrize("agent_id", [SEO, COS, "owner"])
def test_working_memory_opens_for_its_agent_the_chief_of_staff_and_the_owner(read, agent_id) -> None:
    assert read(agent_id, SEO_FOLDER)["text"] == "private notes"


@both_clients
@pytest.mark.parametrize("agent_id", sorted({*AGENT_WORKING_MEMORY_FOLDERS, QA} - {SEO}))
def test_no_other_agent_reads_that_working_memory(read, agent_id) -> None:
    with pytest.raises(PermissionDeniedError):
        read(agent_id, SEO_FOLDER)


@both_clients
@pytest.mark.parametrize("agent_id", [SEO, QA])
def test_a_checkpoint_opens_only_for_the_agent_that_saved_it(read, agent_id) -> None:
    assert read(PI, CHECKPOINT) == SAVED
    with pytest.raises(PermissionDeniedError):
        read(agent_id, CHECKPOINT)


@pytest.mark.parametrize("folder", [WORKING, f"{WORKING}/SEO-AEO-Listing Optimizer Old", f"{WORKING}/Locks"])
def test_folders_that_only_look_like_the_agents_own_are_denied(folder) -> None:
    with pytest.raises(PermissionDeniedError):
        memory_read(SEO, folder)


def test_denial_is_audited_and_does_not_say_whether_the_record_exists() -> None:
    _, memory, _ = make_stack(initial_files=FILES)
    messages = []
    for record_id in ("NOTE-1", "NOTE-MISSING"):
        with pytest.raises(PermissionDeniedError) as denied:
            memory.get_record(SEO_FOLDER, record_id, caller=P(PI))
        messages.append(str(denied.value))
    assert messages[0] == messages[1]
    assert [e.reason_code for e in memory.audit.list_events()][-2:] == [
        "folder_not_permitted"
    ] * 2


def test_an_unsigned_name_cannot_open_working_memory_even_without_strict_auth() -> None:
    _, memory, _ = make_stack(initial_files=FILES)
    memory.strict_auth = memory.authz.strict = False
    for caller in (SEO, None):
        with pytest.raises(PermissionDeniedError):
            memory.get_record(SEO_FOLDER, "NOTE-1", caller=caller)


def test_a_wiki_source_cannot_point_into_another_agents_working_memory() -> None:
    _, memory, _ = make_stack(initial_files=FILES)
    path = f"{SEO_FOLDER}/NOTE-1.json"
    with pytest.raises(SourceVerificationError):
        memory.wiki._load_source(memory.authz.reader(P(PI)), "NOTE-1", path, None)
    assert memory.wiki._load_source(memory.authz.reader(P(SEO)), "NOTE-1", path, None).record == NOTE


@pytest.mark.parametrize("agent_id", sorted(AGENT_ACTION_ALLOWLIST))
@pytest.mark.parametrize("layer", sorted(LAYERS))
def test_governance_reads_match_the_contract(agent_id, layer) -> None:
    rights = LAYERS if agent_id == COS else CONTRACT["from_switch"]
    expected = "read" in rights[layer].get(ROLES.get(agent_id, "specialists"), ())
    governance = GovernanceService()
    if expected:
        assert governance.authorize(agent_id, "read_drive", f"{layer}/X-1.json").allowed
        return
    with pytest.raises(GovernanceViolationError):
        governance.authorize(agent_id, "read_drive", f"{layer}/X-1.json")
    assert not governance.audit_log[-1].allowed


@pytest.mark.parametrize(
    "path", ["12 - Unlisted/X.json", "09 - Business Deliverables/../07 - Agent Working Memory/X.json", ""]
)
def test_unlisted_layers_and_traversal_are_denied(path) -> None:
    assert not GovernanceService().may_read(SEO, path)


def test_a_layer_the_contract_closes_is_closed() -> None:
    policy = GovernancePolicy.from_yaml()
    path = "02 - Shared Business Knowledge/KB-000001.json"
    assert GovernanceService(policy).may_read(SEO, path)
    policy.contract["from_switch"]["02 - Shared Business Knowledge"]["specialists"] = ["append_provisional"]
    assert not GovernanceService(policy).may_read(SEO, path)


# --- What the QA skill may read ---

INDEX = "00 - Master Index and Context"
INITIATIVES = "03 - Active Initiatives"
SPECS = "09 - Business Deliverables/Product Specifications"
QA_REPORTS = "09 - Business Deliverables/Quality Assurance"
KNOWLEDGE = "02 - Shared Business Knowledge/Product Intelligence"
BASE = {"classification": "internal", "status": "active", "validation_status": "validated", "created_by": COS}


def files(**target: Any) -> dict[str, Any]:
    """One record per layer, plus a deliverable that may name some of them."""
    docs = {f"{layer}/X-1.json": {**BASE, "id": "X-1", "title": "phonics"} for layer in LAYERS}
    docs |= {
        f"{INDEX}/Master-Memory-Index.json": {**BASE, "id": "INDEX"},
        f"{INITIATIVES}/INIT-000001.json": {**BASE, "id": "INIT-000001", "title": "phonics"},
        f"{INITIATIVES}/TASK-000001.json": {**BASE, "id": "TASK-000001", "initiative_id": "INIT-000001", "assigned_to": PI},
        f"{KNOWLEDGE}/KB-000001.json": {**BASE, "id": "KB-000001", "title": "phonics"},
        f"{SEO_FOLDER}/NOTE-1.json": NOTE,
        f"{CHECKPOINT}/NOTE-1.json": NOTE,
        f"{SPECS}/SPEC-000001.json": {**BASE, "id": "SPEC-000001", "status": "submitted_for_review", "created_by": PI, **target},
    }
    return docs


def memory_open(docs: dict[str, Any], folder: str, record_id: str, agent_id: str = QA) -> dict[str, Any]:
    _, memory, _ = make_stack(initial_files=docs)
    return memory.get_record(folder, record_id, caller=P(agent_id))


def drive_client(docs: dict[str, Any], agent_id: str = QA) -> tuple[DriveMemoryClient, Any]:
    client = DriveMemoryClient(InMemoryTestDriveTransport(initial_files=docs))
    return client, client.enforcer.auth_authority.issue_principal(agent_id)


def drive_open(docs: dict[str, Any], folder: str, record_id: str, agent_id: str = QA) -> dict[str, Any]:
    client, principal = drive_client(docs, agent_id)
    return client.get_record(folder, record_id, principal=principal)


each_client = pytest.mark.parametrize("open_record", [memory_open, drive_open])


@each_client
@pytest.mark.parametrize("layer", sorted(LAYERS))
def test_qa_opens_only_the_layers_the_owner_chose(open_record, layer) -> None:
    allowed = {
        INDEX,
        "01 - Business Constitution",
        "02 - Shared Business Knowledge",
        "08 - Research and Evidence",
        "09 - Business Deliverables",
    }
    if layer in allowed:
        assert open_record(files(), layer, "X-1")["id"] == "X-1"
        return
    with pytest.raises(PermissionDeniedError):
        open_record(files(), layer, "X-1")


@each_client
@pytest.mark.parametrize(
    "link",
    [
        {"related_records": ["INIT-000001"]},
        {"evidence_refs": ["INIT-000001"]},
        {"based_on": {"record_id": "INIT-000001"}},
    ],
)
def test_qa_opens_a_record_the_reviewed_deliverable_names(open_record, link) -> None:
    assert open_record(files(**link), INITIATIVES, "INIT-000001")["id"] == "INIT-000001"
    with pytest.raises(PermissionDeniedError):
        open_record(files(**link), INITIATIVES, "TASK-000001")


@each_client
@pytest.mark.parametrize("status", ["draft", "changes_requested", "archived"])
def test_a_deliverable_that_is_not_under_review_opens_nothing(open_record, status) -> None:
    with pytest.raises(PermissionDeniedError):
        open_record(files(related_records=["INIT-000001"], status=status), INITIATIVES, "INIT-000001")


@each_client
@pytest.mark.parametrize("folder", [SEO_FOLDER, CHECKPOINT])
def test_working_memory_stays_closed_to_qa_even_when_named(open_record, folder) -> None:
    with pytest.raises(PermissionDeniedError):
        open_record(files(related_records=["NOTE-1"]), folder, "NOTE-1")


@each_client
def test_qa_cannot_open_a_record_by_naming_it_in_its_own_report(open_record) -> None:
    report = {**BASE, "id": "QA-000001", "status": "submitted_for_review", "related_records": ["INIT-000001"]}
    with pytest.raises(PermissionDeniedError):
        open_record({**files(), f"{QA_REPORTS}/QA-000001.json": report}, INITIATIVES, "INIT-000001")


@each_client
def test_a_named_record_still_needs_clearance(open_record) -> None:
    docs = files(related_records=["INIT-000001"])
    docs[f"{INITIATIVES}/INIT-000001.json"]["classification"] = "owner_only"
    with pytest.raises(PermissionDeniedError):
        open_record(docs, INITIATIVES, "INIT-000001")


@each_client
def test_a_link_opens_nothing_more_for_other_agents(open_record) -> None:
    with pytest.raises(PermissionDeniedError):
        open_record(files(related_records=["NOTE-1"]), SEO_FOLDER, "NOTE-1", PI)


@pytest.mark.parametrize("named", [False, True])
def test_search_gives_qa_no_more_than_a_direct_read(named) -> None:
    links = {"related_records": ["INIT-000001"]} if named else {}
    _, memory, _ = make_stack(initial_files=files(**links))
    request = RetrievalRequest(
        query="phonics", initiative_id="INIT-000001", task_id="TASK-000001", knowledge_ids=["KB-000001"]
    )
    wanted = {"INIT-000001", "KB-000001"} if named else {"KB-000001"}
    for agent_id, extra in ((QA, set()), (PI, {"INIT-000001", "TASK-000001"})):
        items = memory.retrieve_context(request, caller=P(agent_id)).items
        assert {i.record_id for i in items} == wanted | extra


@pytest.mark.parametrize("named", [False, True])
def test_ranked_search_gives_qa_no_more_than_a_direct_read(named) -> None:
    links = {"related_records": ["INIT-000001"]} if named else {}
    _, memory, _ = make_stack(initial_files=files(**links))
    engine = HybridRetrievalService(memory)
    request = TaskAwareRetrievalRequest(
        query="phonics INIT-000001 TASK-000001", knowledge_ids=["KB-000001"], include_review_items=True
    )
    found = {r.record_id for r in engine.retrieve(request, caller=P(QA)).results}
    assert found & {"INIT-000001", "TASK-000001", "KB-000001"} == (
        {"INIT-000001", "KB-000001"} if named else {"KB-000001"}
    )
    assert engine.retrieve(request, caller=P(PI)).results


def test_a_removed_link_closes_the_search_result_too() -> None:
    transport, memory, _ = make_stack(initial_files=files(related_records=["INIT-000001"]))
    request = RetrievalRequest(initiative_id="INIT-000001")
    assert memory.retrieve_context(request, caller=P(QA)).items
    path = f"{SPECS}/SPEC-000001.json"
    transport.write_json(path, {**transport.read_json(path), "related_records": []})
    assert not memory.retrieve_context(request, caller=P(QA)).items


@pytest.mark.parametrize("named", [False, True])
def test_the_context_package_for_qa_holds_only_readable_records(named) -> None:
    links = {"related_records": ["INIT-000001"]} if named else {}
    client, principal = drive_client(files(**links))
    package = client.get_context(principal, initiative_id="INIT-000001", knowledge_ids=["KB-000001"])
    assert package["constitution"]
    assert (package["initiative"] is not None) == named
    assert package["tasks"] == package["applicable_decisions"] == []
    assert [k["id"] for k in package["knowledge"]] == ["KB-000001"]


def test_the_approval_queue_is_closed_to_qa_in_both_clients() -> None:
    queue = "05 - Decisions and Approvals/Owner Approval Queue"
    docs = {**files(), f"{queue}/APR-000009.json": {**BASE, "id": "APR-000009", "status": "pending"}}
    client, principal = drive_client(docs)
    with pytest.raises(PermissionDeniedError):
        client.get_pending_approvals(principal)
    _, memory, _ = make_stack(initial_files=docs)
    assert memory.get_pending_approvals(caller=P(QA)) == []
    assert memory.get_pending_approvals(caller=P(COS))
