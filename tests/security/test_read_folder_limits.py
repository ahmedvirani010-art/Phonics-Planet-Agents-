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
from tests.fixtures.memory import P, make_stack

COS = "agent-chief-of-staff"
QA = "skill-educational-quality-assurance"
PI = "agent-product-innovation"
SEO = "agent-seo-marketplace"
WORKING = "07 - Agent Working Memory"
SEO_FOLDER = f"{WORKING}/SEO and Marketplace"
CHECKPOINT = f"{WORKING}/Checkpoints"
LAYERS = GovernancePolicy.from_yaml().contract["drive_layers"]
NOTE = {"id": "NOTE-1", "classification": "internal", "text": "private notes"}
FILES = {f"{SEO_FOLDER}/NOTE-1.json": NOTE, f"{CHECKPOINT}/NOTE-1.json": NOTE}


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
def test_checkpoints_stay_readable_for_agents_but_not_for_the_qa_skill(read) -> None:
    assert read(PI, CHECKPOINT) == NOTE
    with pytest.raises(PermissionDeniedError):
        read(QA, CHECKPOINT)


@pytest.mark.parametrize("folder", [WORKING, f"{WORKING}/SEO and Marketplace Old", f"{WORKING}/Locks"])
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
    """QA is the known exception: see ``GovernanceService.may_read``."""
    role = "chief_of_staff" if agent_id == COS else "specialists"
    expected = layer != WORKING if agent_id == QA else "read" in LAYERS[layer][role]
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
    policy.contract["drive_layers"]["08 - Research and Evidence"]["specialists"] = ["append_evidence"]
    assert not GovernanceService(policy).may_read(SEO, "08 - Research and Evidence/EVD-000001.json")


def test_layers_without_their_own_check_are_open_to_every_specialist() -> None:
    """Search and ``DriveMemoryClient`` check only working memory. Closing another layer needs code."""
    closed = {layer for layer, roles in LAYERS.items() if "read" not in roles["specialists"]}
    assert closed == {WORKING}
