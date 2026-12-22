"""Who may write where, and what counts as an owner approval.

Each denial here was possible before: the fields of an approval were trusted,
and an allowed action name opened every folder.
"""

from __future__ import annotations

import copy

import pytest

from core.exceptions import GovernanceViolationError, PermissionDeniedError
from services.approval_service import OWNER_APPROVAL_KEY_ENV, sign_approval
from services.governance_service import AGENT_ACTION_ALLOWLIST, GovernanceService
from tests.fixtures.memory import P, make_stack
from tests.fixtures.records import NOW, OWNER_KEY, make_valid_records, signed

SPECIALISTS = sorted(set(AGENT_ACTION_ALLOWLIST) - {"agent-chief-of-staff"})
KNOWLEDGE = "02 - Shared Business Knowledge"


def publish(approval: dict) -> None:
    GovernanceService().authorize(
        "agent-seo-marketplace",
        "publish_live_listing",
        approval_record=approval,
        target_record_id="INIT-000001",
        target_version=1,
        now=NOW,
    )


def unsigned() -> dict:
    record = make_valid_records()["approval"]
    del record["signature"]
    return record


@pytest.mark.parametrize(
    "approval",
    [
        unsigned(),
        {**unsigned(), "signature": sign_approval(unsigned(), "x" * 32)},
        {**signed(unsigned()), "title": "changed after signing"},
    ],
    ids=["unsigned", "wrong-key", "edited"],
)
def test_owner_approval_needs_a_valid_signature(approval: dict) -> None:
    with pytest.raises(GovernanceViolationError, match="signature"):
        publish(approval)


@pytest.mark.parametrize("key", [None, "short"])
def test_no_usable_key_means_no_approval(monkeypatch, key) -> None:
    if key is None:
        monkeypatch.delenv(OWNER_APPROVAL_KEY_ENV)
    else:
        monkeypatch.setenv(OWNER_APPROVAL_KEY_ENV, key)
    with pytest.raises(GovernanceViolationError, match=OWNER_APPROVAL_KEY_ENV):
        publish(signed(unsigned()))


def test_signed_owner_approval_still_authorizes() -> None:
    assert sign_approval(unsigned(), OWNER_KEY)
    publish(signed(unsigned()))


FORBIDDEN = [
    "00 - Master Index and Context",
    "01 - Business Constitution",
    "05 - Decisions and Approvals",
    "05 - Decisions and Approvals/Approvals",
    "05 - Decisions and Approvals/Owner Approval Queue",
    "10 - Governance",
    "99 - Archive",
    f"{KNOWLEDGE}/Knowledge Graph/Entities",
    f"{KNOWLEDGE}/Compiled Wiki",
]


@pytest.mark.parametrize("agent", SPECIALISTS)
@pytest.mark.parametrize("folder", FORBIDDEN)
def test_no_action_name_opens_a_forbidden_folder(agent: str, folder: str) -> None:
    transport, memory, _ = make_stack()
    before = transport.list_paths(folder)
    for action in sorted(AGENT_ACTION_ALLOWLIST[agent]):
        record = copy.deepcopy(make_valid_records()["knowledge"])
        with pytest.raises(PermissionDeniedError):
            memory.create_record(folder, "knowledge", record, actor=P(agent), action=action)
    assert transport.list_paths(folder) == before


def test_specialist_cannot_write_another_agents_working_memory() -> None:
    governance = GovernanceService()
    with pytest.raises(GovernanceViolationError):
        governance.authorize_write(
            "agent-seo-marketplace",
            "write_own_working_memory",
            "07 - Agent Working Memory/Customer Intelligence/n.json",
        )
    governance.authorize_write(
        "agent-seo-marketplace",
        "write_own_working_memory",
        "07 - Agent Working Memory/SEO and Marketplace/n.json",
    )


@pytest.mark.parametrize(
    ("folder", "schema"),
    [(KNOWLEDGE, "knowledge"), ("08 - Research and Evidence/Raw Research", "evidence")],
)
def test_append_permission_cannot_overwrite(folder: str, schema: str) -> None:
    record = make_valid_records()[schema]
    path = f"{folder}/{record['id']}.json"
    transport, memory, _ = make_stack(initial_files={path: record})
    with pytest.raises(PermissionDeniedError):
        memory.update_record(
            folder,
            schema,
            record["id"],
            {**record, "record_version": 2, "title": "overwritten"},
            1,
            actor=P("agent-seo-marketplace"),
            action="append_provisional_evidence",
        )
    assert transport.read_json(path) == record
