"""SYS-06: bypass and leakage cases not covered by the other security tests."""

from __future__ import annotations

import pytest

from core.exceptions import GovernanceViolationError, PermissionDeniedError
from services.governance_service import (
    AGENT_ACTION_ALLOWLIST,
    OWNER_APPROVAL_ACTIONS,
    GovernanceService,
)
from services.memory_service import RetrievalRequest
from tests.fixtures.memory import CI, make_stack
from tests.fixtures.records import base_envelope

SPECIALISTS = sorted(set(AGENT_ACTION_ALLOWLIST) - {"agent-chief-of-staff"})
CANARY = "CANARY-pricing-floor"


@pytest.mark.parametrize("agent", SPECIALISTS)
@pytest.mark.parametrize(
    "action", ["delegate_task", "commission_educational_qa", "approve_category_b"]
)
def test_only_the_orchestrator_delegates_or_approves(agent: str, action: str) -> None:
    if (agent, action) == ("agent-product-director", "delegate_task"):
        assert GovernanceService().authorize(agent, action)  # D3: the one other delegator
        return
    with pytest.raises(GovernanceViolationError):
        GovernanceService().authorize(agent, action)


@pytest.mark.parametrize("agent", sorted(AGENT_ACTION_ALLOWLIST))
def test_no_agent_takes_an_owner_gated_action_without_approval(agent: str) -> None:
    governance = GovernanceService()
    for action in OWNER_APPROVAL_ACTIONS:
        with pytest.raises(GovernanceViolationError):
            governance.authorize(agent, action)
    assert not any(event.allowed for event in governance.audit_log)


def test_restricted_record_does_not_leak_through_reads_retrieval_or_audit() -> None:
    record = {
        **base_envelope("KB-000009", "active", "owner"),
        "title": CANARY,
        "statement": CANARY,
        "classification": "owner_only",
        "validation_status": "validated",
    }
    _, memory, _ = make_stack(
        initial_files={"02 - Shared Business Knowledge/KB-000009.json": record}
    )
    with pytest.raises(PermissionDeniedError) as denied:
        memory.get_record("02 - Shared Business Knowledge", "KB-000009", caller=CI)
    assert CANARY not in str(denied.value)
    response = memory.retrieve(
        RetrievalRequest(query=CANARY, knowledge_ids=["KB-000009"]), caller=CI
    )
    assert CANARY not in repr(response.items)
    events = memory.audit.list_events()
    assert any(e.resource_id == "KB-000009" and e.result == "denied" for e in events)
    assert CANARY not in repr(events)
