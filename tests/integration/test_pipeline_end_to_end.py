"""SYS-06: walk the product pipeline through the real components.

The walk is test code. The repository has no runtime pipeline executor, and no
code reads a QA verdict at a gate (#58), so neither is claimed here.
"""

from __future__ import annotations

from dataclasses import replace
from graphlib import TopologicalSorter

import pytest
import yaml

from core.agent_registry import AgentRegistry
from core.config import REPO_ROOT
from core.exceptions import (
    ConcurrencyConflictError,
    DriveUnavailableError,
    GovernanceViolationError,
    SchemaValidationError,
    WriteVerificationError,
)
from services.governance_service import GovernanceService
from services.handoff_service import HandoffService
from tests.fixtures.memory import CI, COS, P, make_stack
from tests.fixtures.records import NOW, PAST_ISO, base_envelope, make_valid_records

PIPELINE = yaml.safe_load(
    (REPO_ROOT / "workflows" / "end-to-end-product-pipeline.yaml").read_text(encoding="utf-8")
)
STAGES = {s["stage"]: s for s in PIPELINE["stages"]}
ORDER = list(
    TopologicalSorter({n: s.get("depends_on", []) for n, s in STAGES.items()}).static_order()
)
ACTIONS = {
    "agent-chief-of-staff": "delegate_task",
    "agent-customer-intelligence": "append_provisional_evidence",
    "skill-educational-quality-assurance": "create_qa_report",
}
LAYERS = {
    "evidence": "08 - Research and Evidence/Raw Research",
    "agent-handoff": "04 - Episodic Memory",
    "decision": "05 - Decisions and Approvals",
    "quality-review": "09 - Business Deliverables",
    "approval": "05 - Decisions and Approvals/Owner Approval Queue",
    "knowledge": "02 - Shared Business Knowledge",
}


# Stage owners write their own output. Anything not listed is recorded by the
# Chief of Staff, because the permission contract gives the owner no such write.
WRITES = {
    ("agent-customer-intelligence", "evidence"): (
        "agent-customer-intelligence",
        "append_provisional_evidence",
    ),
    ("agent-customer-intelligence", "agent-handoff"): (
        "agent-customer-intelligence",
        "append_provisional_evidence",
    ),
    ("agent-product-innovation", "agent-handoff"): (
        "agent-product-innovation",
        "append_provisional_evidence",
    ),
    ("agent-seo-marketplace", "agent-handoff"): (
        "agent-seo-marketplace",
        "append_provisional_evidence",
    ),
    ("agent-aeo-brand-authority", "agent-handoff"): (
        "agent-aeo-brand-authority",
        "append_provisional_evidence",
    ),
    ("agent-faceless-marketing", "agent-handoff"): (
        "agent-faceless-marketing",
        "append_provisional_evidence",
    ),
    ("skill-educational-quality-assurance", "quality-review"): (
        "skill-educational-quality-assurance",
        "create_qa_report",
    ),
}


def record_for(schema: str, record_id: str, owner: str) -> dict:
    record = dict(make_valid_records()[schema])
    record["id"] = record_id
    if schema == "agent-handoff":
        record["from_agent"] = owner
        record["to_agent"] = "agent-chief-of-staff"
    if schema == "quality-review" and owner == "agent-chief-of-staff":
        record |= {"review_type": "deliverable_qa", "reviewer": owner, "created_by": owner}
    return record


def approval() -> dict:
    return dict(make_valid_records()["approval"])


def publish(governance: GovernanceService, record: dict, **overrides: object) -> None:
    arguments = {"target_record_id": "INIT-000001", "target_version": 1, "now": NOW}
    arguments.update(overrides)
    governance.authorize(
        "agent-seo-marketplace", "publish_live_listing", approval_record=record, **arguments
    )


def test_every_stage_runs_in_order_to_an_authorized_approval() -> None:
    registry = AgentRegistry.from_directory()
    governance = GovernanceService()
    handoffs = HandoffService(registry=registry)
    _, memory, _ = make_stack()
    produced: set[str] = set()
    written: dict[str, int] = {}

    for name in ORDER:
        stage = STAGES[name]
        owner = stage["owner"]
        assert registry.is_human(owner) or registry.is_invocable(owner), name
        if not registry.is_human(owner):
            governance.authorize(owner, ACTIONS.get(owner, "create_deliverable_draft"))
        assert set(stage.get("inputs", [])) <= produced, name
        for artifact in stage.get("outputs", []):
            produced.add(artifact)
            schema = PIPELINE["artifacts"][artifact]["schema"]
            if schema is None:
                continue
            written[artifact] = written.get(artifact, 0) + 1
            record_id = f"{artifact}-{written[artifact]:06d}"
            record = record_for(schema, record_id, owner)
            if schema == "agent-handoff" and owner != "agent-chief-of-staff":
                handoffs.validate_handoff(record)
            writer, action = WRITES.get((owner, schema), ("agent-chief-of-staff", None))
            if action is None:
                assert memory.create_record(LAYERS[schema], schema, record, actor=COS).verified
            else:
                layer = LAYERS[schema]
                assert memory.create_record(
                    layer, schema, record, actor=P(writer), action=action
                ).verified
            assert memory.get_record(LAYERS[schema], record_id, caller=COS)["id"] == record_id

    assert set(ORDER) == set(STAGES)
    assert set(written) == {a for a, m in PIPELINE["artifacts"].items() if m["schema"]}
    stored = memory.get_record(LAYERS["approval"], "APR-000001", caller=COS)
    publish(governance, stored)  # authorization only; nothing is published
    assert governance.audit_log[-1].allowed


@pytest.mark.parametrize(
    ("record", "overrides", "message"),
    [
        (None, {}, "missing approval record"),
        ({**approval(), "scope": "draft_preparation"}, {}, "cannot authorize"),
        ({**approval(), "expires_at": PAST_ISO}, {}, "expired"),
        (approval(), {"target_version": 2}, "Stale or mismatched"),
        (approval(), {"target_record_id": "INIT-000002"}, "Stale or mismatched"),
    ],
)
def test_publishing_stage_halts_without_a_current_approval(record, overrides, message) -> None:
    governance = GovernanceService()
    with pytest.raises(GovernanceViolationError, match=message):
        publish(governance, record, **overrides)
    assert not governance.audit_log[-1].allowed


@pytest.mark.parametrize("agent", ["agent-nonexistent", "agent-seo-marketplace"])
def test_missing_or_retired_agent_cannot_take_a_handoff(agent: str) -> None:
    registry = AgentRegistry.from_directory()
    agents = {a.agent_id: a for a in registry.list_agents()}
    if agent in agents:
        agents[agent] = replace(agents[agent], status="retired")
    handoff = {**make_valid_records()["agent-handoff"], "to_agent": agent}
    # An unknown ID is stopped by the schema, a retired one by the registry.
    with pytest.raises((SchemaValidationError, GovernanceViolationError)):
        HandoffService(registry=AgentRegistry(agents)).validate_handoff(handoff)


def test_unlisted_tool_action_is_denied() -> None:
    with pytest.raises(GovernanceViolationError, match="Default-deny"):
        GovernanceService().authorize("agent-product-innovation", "use_unlisted_tool")


def evidence() -> dict:
    return {
        **base_envelope("EVD-000009", "captured"),
        "source_type": "customer_review",
        "origin": "synthetic",
        "locator": "review-9",
        "finding": "Synthetic finding.",
        "limitations": "Synthetic.",
    }


def test_invalid_payload_writes_nothing() -> None:
    transport, memory, _ = make_stack()
    before = transport.list_paths("")
    broken = evidence()
    del broken["finding"]
    with pytest.raises(SchemaValidationError):
        memory.append_evidence(broken, actor=CI)
    assert [p for p in transport.list_paths("") if "EVD-" in p] == []
    assert set(before) <= set(transport.list_paths(""))


def test_outage_then_resume_from_checkpoint() -> None:
    transport, memory, _ = make_stack()
    memory.save_checkpoint("TASK-000001", {"next_stage": ORDER[3]}, actor=COS)
    transport.available = False
    with pytest.raises(DriveUnavailableError):
        memory.append_evidence(evidence(), actor=CI)
    transport.available = True
    assert memory.load_checkpoint("TASK-000001", caller=COS)["next_stage"] == ORDER[3]
    assert memory.append_evidence(evidence(), actor=CI).verified


def test_failed_verification_leaves_no_partial_record_and_retry_is_single() -> None:
    transport, memory, _ = make_stack()
    transport.corrupt_next_write = True
    with pytest.raises(WriteVerificationError):
        memory.append_evidence(evidence(), actor=CI)
    assert [p for p in transport.list_paths("") if p.endswith("EVD-000009.json")] == []
    assert memory.append_evidence(evidence(), actor=CI).verified
    with pytest.raises(ConcurrencyConflictError, match="already exists"):
        memory.append_evidence(evidence(), actor=CI)
    assert len([p for p in transport.list_paths("") if p.endswith("EVD-000009.json")]) == 1
