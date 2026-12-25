"""Rights after the switch. A planned or retired agent is refused by every way in."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

import services.governance_service as governance
from core.agent_actions import DRIVE_CLIENT, MEMORY_SERVICE, ActionTable, agent_statuses
from core.agent_registry import AgentRegistry
from core.config import REPO_ROOT
from core.exceptions import PhonicsPlanetError, RegistryError
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from scripts.governance import enforcer
from services.memory_service import MASTER_INDEX_PATH
from tests.fixtures.hierarchy import stored_files
from tests.fixtures.memory import P, make_stack
from tests.fixtures.records import make_valid_records

BEFORE = json.loads((REPO_ROOT / "tests/fixtures/agent-actions-before.json").read_text(encoding="utf-8"))
AGENTS = {a.agent_id: a for a in AgentRegistry.from_directory().list_agents()}
PLANNED = sorted(a for a, d in AGENTS.items() if d.status == "planned")
RETIRED = sorted(a for a, d in AGENTS.items() if d.status == "deprecated")
OFF = [*PLANNED, *RETIRED]
WEB = ["agent-customer-intelligence", "agent-opportunity-intelligence"]
TABLE = ActionTable.load()
ALL_ACTIONS = sorted({x for row in TABLE.rows.values() for x in row["actions"]})
LAYERS = governance.GovernancePolicy.from_yaml().contract["drive_layers"]
EVIDENCE = "append_provisional_evidence"
OPEN = "02 - Shared Business Knowledge/Product Intelligence"
NOTE = {"id": "KB-000001", "classification": "internal", "text": "shared"}
FILES = {f"{OPEN}/KB-000001.json": NOTE, MASTER_INDEX_PATH: {"schema_version": "1.0.0"}}


def test_the_two_roles_that_stay_keep_what_they_had():
    """The Chief of Staff and Customer Intelligence lose nothing. The one addition is in the design."""
    added = {"agent-chief-of-staff": set(), "agent-customer-intelligence": {"create_deliverable_draft"}}
    for client, rows in (("memory", governance.AGENT_ACTION_ALLOWLIST), ("drive", enforcer.AGENT_ACTION_ALLOWLIST)):
        for agent, extra in added.items():
            assert set(rows[agent]) - set(BEFORE[client][agent]) == extra, (client, agent)
            assert set(BEFORE[client][agent]) <= set(rows[agent])


def test_only_the_active_roles_have_rights_or_a_folder():
    active = {a for a, d in AGENTS.items() if d.status == "active"}
    assert len(active) == 9
    for rows in (
        governance.AGENT_ACTION_ALLOWLIST, enforcer.AGENT_ACTION_ALLOWLIST,
        governance.AGENT_WORKING_MEMORY_FOLDERS, enforcer.WORKING_MEMORY_FOLDER_BY_AGENT,
    ):
        assert set(rows) - {"owner"} <= active
    assert set(governance.AGENT_ACTION_ALLOWLIST) == active


def test_two_agents_are_planned_and_nobody_delegates_to_them():
    assert PLANNED == ["agent-content-distribution", "agent-development"]
    for agent in AGENTS.values():
        assert not set(agent.orchestration_targets) & set(OFF)
    assert not enforcer.load_registered_agents() & set(OFF)


@pytest.mark.parametrize("agent", OFF)
def test_a_planned_agent_has_no_action_and_no_folder(agent):
    service = governance.GovernanceService()
    for layer in LAYERS:
        assert not service.may_read(agent, f"{layer}/X-1.json"), layer
    for action in ALL_ACTIONS:
        with pytest.raises(PhonicsPlanetError):
            service.authorize(agent, action, f"{OPEN}/KB-000001.json")


def _drive(agent: str) -> tuple[Any, Any, Any]:
    client = DriveMemoryClient(InMemoryTestDriveTransport(initial_files=FILES))
    return client, client.transport, lambda: client.enforcer.auth_authority.issue_principal(agent)


@pytest.mark.parametrize("agent", OFF)
def test_the_drive_client_refuses_a_planned_agent(agent):
    client, transport, principal = _drive(agent)
    before = stored_files(transport)
    record = make_valid_records()["evidence"] | {"created_by": agent, "owner": agent}
    with pytest.raises(PhonicsPlanetError):
        client.get_record(OPEN, "KB-000001", principal=principal())
    with pytest.raises(PhonicsPlanetError):
        client.create_record("08 - Research and Evidence", "evidence", record, principal=principal())
    after = stored_files(transport)
    audit = {p for p in after if p.startswith("10 - Governance/Audit Log/")}
    assert audit and all(after[p]["allowed"] is False for p in audit)
    assert before == {p: r for p, r in after.items() if p not in audit}


@pytest.mark.parametrize("agent", OFF)
def test_the_memory_service_refuses_a_planned_agent(agent):
    _, memory, _ = make_stack(initial_files=FILES)
    record = make_valid_records()["evidence"] | {"created_by": agent, "owner": agent}
    with pytest.raises(PhonicsPlanetError):
        memory.get_record(OPEN, "KB-000001", caller=P(agent))
    with pytest.raises(PhonicsPlanetError):
        memory.create_record("08 - Research and Evidence", "evidence", record, actor=P(agent), action=EVIDENCE)
    with pytest.raises(PhonicsPlanetError):
        memory.append_evidence(record, actor=P(agent))


# --- The table itself ---


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(REPO_ROOT / "agents", tmp_path / "agents")
    (tmp_path / "governance").mkdir()
    shutil.copy(REPO_ROOT / "governance/agent-actions.yaml", tmp_path / "governance")
    return tmp_path


def _status(repo: Path, name: str, old: str, new: str) -> None:
    path = repo / "agents" / name / "IDENTITY.md"
    text = path.read_text(encoding="utf-8")
    assert text.count(f"\nstatus: {old}\n") == 1
    path.write_text(text.replace(f"\nstatus: {old}\n", f"\nstatus: {new}\n"), encoding="utf-8")


def test_only_active_opens_a_row(repo):
    _status(repo, "product-director", "active", "planned")
    _status(repo, "product-innovation", "deprecated", "active")
    rows = ActionTable.load(repo).actions(MEMORY_SERVICE)
    assert "agent-product-director" not in rows
    assert "agent-product-innovation" in rows


def test_target_rows_match_the_design():
    new = sorted(a for a, d in AGENTS.items() if d.status == "active" and a != "agent-chief-of-staff")
    for client in (MEMORY_SERVICE, DRIVE_CLIENT):
        rows = TABLE.actions(client)
        assert [a for a in new if "delegate_task" in rows[a]] == ["agent-product-director"]
        assert [a for a in new if "create_qa_report" in rows[a]] == ["agent-independent-qa"]
        assert [a for a in new if "read_only_web_research" in rows[a]] == WEB
        for agent in new:
            assert not rows[agent] & {
                "commission_educational_qa", "approve_category_b", "write_drive_governed",
                "prioritize_initiative", "archive_controlled", *governance.OWNER_APPROVAL_ACTIONS,
            }
    assert "append_provisional_evidence" not in rows["agent-product-director"]
    assert not rows["agent-independent-qa"] & {"create_deliverable_draft", "update_assigned_initiative"}


def test_an_unreadable_definition_gives_no_rights(repo):
    path = repo / "agents/seo-aeo-listing-optimizer/IDENTITY.md"
    path.write_text("no frontmatter", encoding="utf-8")
    assert "agent-seo-aeo-listing-optimizer" not in agent_statuses(repo / "agents")
    assert "agent-seo-aeo-listing-optimizer" not in ActionTable.load(repo).actions(DRIVE_CLIENT)


@pytest.mark.parametrize("text", ["actors: []", "memory_service_only: []\ndrive_client_only: []\nactors: {a: {}}"])
def test_a_broken_table_stops_loading(repo, text):
    (repo / "governance/agent-actions.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(RegistryError):
        ActionTable.load(repo)


def test_the_same_calls_work_for_an_active_agent():
    """Control: the refusals above are about the agent, not about the record or folder."""
    agent = "agent-customer-intelligence"
    record = make_valid_records()["evidence"] | {"created_by": agent, "owner": agent}
    client, _, principal = _drive(agent)
    assert client.get_record(OPEN, "KB-000001", principal=principal())["text"] == "shared"
    client.create_record("08 - Research and Evidence", "evidence", record, principal=principal())
    _, memory, _ = make_stack(initial_files=FILES)
    assert memory.get_record(OPEN, "KB-000001", caller=P(agent))["text"] == "shared"
    memory.create_record("08 - Research and Evidence", "evidence", record, actor=P(agent), action=EVIDENCE)
