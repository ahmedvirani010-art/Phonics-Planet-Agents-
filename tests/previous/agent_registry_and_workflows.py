"""Contract tests for AgentRegistry, WorkflowEngine, and HandoffService (Phase 5)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from core.agent_registry import AgentRegistry
from core.config import REPO_ROOT
from core.exceptions import (
    GovernanceViolationError,
    PermissionDeniedError,
    RegistryError,
    SchemaValidationError,
    WorkflowError,
)
from core.identity import ActorPrincipal
from core.pipeline_profiles import CURRENT
from core.workflow_engine import WorkflowEngine
from services.handoff_service import HandoffService
from tests.fixtures.memory import AUTH, CI, COS, make_stack
from tests.fixtures.records import make_valid_records


def test_all_six_agents_load_and_preserve_responsibilities():
    registry = AgentRegistry.from_directory()
    assert len(registry) == 15
    ids = {a.agent_id for a in registry.list_agents() if a.status == "active"}
    assert ids == {
        "agent-chief-of-staff",
        "agent-customer-intelligence",
        "agent-product-innovation",
        "agent-seo-marketplace",
        "agent-aeo-brand-authority",
        "agent-faceless-marketing",
    }
    cos = registry.get("agent-chief-of-staff")
    assert cos.reports_to == "owner"
    assert len(cos.orchestration_targets) == 5
    assert cos.instructions_path.is_file()


def test_duplicate_agent_id_rejected(tmp_path: Path):
    shutil.copytree(REPO_ROOT / "agents" / "customer-intelligence", tmp_path / "agent-a")
    shutil.copytree(REPO_ROOT / "agents" / "customer-intelligence", tmp_path / "agent-b")
    with pytest.raises(RegistryError, match="Duplicate agent ID"):
        AgentRegistry.from_directory(tmp_path)


def test_unknown_agent_reference_rejected(tmp_path: Path):
    target = tmp_path / "customer-intelligence"
    shutil.copytree(REPO_ROOT / "agents" / "customer-intelligence", target)
    id_file = target / "IDENTITY.md"
    id_file.write_text(
        id_file.read_text(encoding="utf-8").replace(
            "reports_to: agent-chief-of-staff", "reports_to: agent-ghost"
        ),
        encoding="utf-8",
    )
    with pytest.raises(RegistryError, match="unknown actor"):
        AgentRegistry.from_directory(tmp_path)


def test_end_to_end_pipeline_validates():
    engine = WorkflowEngine()
    wf = engine.load_and_validate()
    assert wf.workflow_id == "end-to-end-product-pipeline"
    assert wf.orchestrator == "agent-chief-of-staff"
    assert len(wf.stages) == 13


def test_workflow_rejects_missing_dependencies_and_cycles():
    engine = WorkflowEngine()
    with pytest.raises(WorkflowError, match="missing stage"):
        engine.validate_definition(
            {
                "id": "broken-deps",
                "name": "Broken",
                "orchestrator": "agent-chief-of-staff",
                "stages": [
                    {
                        "stage": "s1",
                        "owner": "agent-customer-intelligence",
                        "depends_on": ["nonexistent"],
                    }
                ],
            }
        )

    with pytest.raises(WorkflowError, match="Circular workflow dependency"):
        engine.validate_definition(
            {
                "id": "cyclic",
                "name": "Cyclic",
                "orchestrator": "agent-chief-of-staff",
                "stages": [
                    {"stage": "s1", "owner": "agent-customer-intelligence", "depends_on": ["s2"]},
                    {"stage": "s2", "owner": "agent-product-innovation", "depends_on": ["s1"]},
                ],
            }
        )


def test_workflow_prevents_educational_qa_and_owner_approval_bypass():
    engine = WorkflowEngine()

    # Self-approved QA by product author must fail
    with pytest.raises(WorkflowError, match="skill-educational-quality-assurance"):
        engine.validate_definition(
            {
                "id": CURRENT,
                "name": "Self QA",
                "orchestrator": "agent-chief-of-staff",
                "stages": [
                    {"stage": "4_product_specification", "owner": "agent-product-innovation"},
                    {
                        "stage": "5_independent_educational_qa",
                        "owner": "agent-product-innovation",
                        "depends_on": ["4_product_specification"],
                        "on_fail": "return_to_4",
                    },
                    {
                        "stage": "9_owner_approval",
                        "owner": "owner",
                        "depends_on": ["5_independent_educational_qa"],
                    },
                    {
                        "stage": "10_authorized_implementation",
                        "owner": "agent-chief-of-staff",
                        "depends_on": ["9_owner_approval"],
                    },
                ],
            }
        )

    # Implementation bypassing owner approval must fail
    with pytest.raises(WorkflowError, match="cannot bypass '9_owner_approval'"):
        engine.validate_definition(
            {
                "id": CURRENT,
                "name": "Bypass Approval",
                "orchestrator": "agent-chief-of-staff",
                "stages": [
                    {"stage": "4_product_specification", "owner": "agent-product-innovation"},
                    {
                        "stage": "5_independent_educational_qa",
                        "owner": "skill-educational-quality-assurance",
                        "depends_on": ["4_product_specification"],
                        "on_fail": "return_to_4",
                    },
                    {
                        "stage": "9_owner_approval",
                        "owner": "owner",
                        "depends_on": ["5_independent_educational_qa"],
                    },
                    {
                        "stage": "10_authorized_implementation",
                        "owner": "agent-chief-of-staff",
                        "depends_on": ["5_independent_educational_qa"],
                    },
                ],
            }
        )


def test_handoff_service_validates_schema_and_blocks_unauthorized_handoffs():
    svc = HandoffService(authenticator=AUTH)
    valid_hof = {
        **make_valid_records()["agent-handoff"],
        "from_agent": "agent-customer-intelligence",
        "to_agent": "agent-chief-of-staff",
    }
    assert svc.validate_handoff(valid_hof, caller=CI)["id"] == "HOF-000001"

    with pytest.raises(GovernanceViolationError, match="Self-handoff prohibited"):
        svc.validate_handoff({**valid_hof, "to_agent": valid_hof["from_agent"]}, caller=CI)

    bad_hof = dict(valid_hof)
    del bad_hof["exit_test"]
    with pytest.raises(SchemaValidationError):
        svc.validate_handoff(bad_hof, caller=CI)


@pytest.mark.parametrize(
    ("caller", "sender", "to_agent", "message"),
    [
        (CI, "agent-chief-of-staff", "agent-seo-marketplace", "forge"),
        (COS, "agent-customer-intelligence", "agent-chief-of-staff", "forge"),
        (CI, "agent-customer-intelligence", "agent-product-innovation", "must route"),
        (CI, "agent-customer-intelligence", "skill-educational-quality-assurance", "must route"),
        ("agent-customer-intelligence", "agent-customer-intelligence", "agent-chief-of-staff", "Unauthenticated"),
        (None, "agent-customer-intelligence", "agent-chief-of-staff", "Unauthenticated"),
    ],
    ids=["as-cos", "as-specialist", "to-specialist", "to-qa", "unsigned-caller", "no-caller"],
)
def test_handoff_sender_is_real_and_routed_through_cos(caller, sender, to_agent, message):
    handoff = {
        **make_valid_records()["agent-handoff"],
        "from_agent": sender,
        "to_agent": to_agent,
    }
    with pytest.raises(GovernanceViolationError, match=message):
        HandoffService(authenticator=AUTH).validate_handoff(handoff, caller=caller)
    if isinstance(caller, ActorPrincipal):
        with pytest.raises(PermissionDeniedError, match=message):
            make_stack()[1].create_record(
                "03 - Active Initiatives/Handoffs", "agent-handoff", handoff, actor=caller,
                action="update_assigned_initiative" if caller is CI else "write_drive_governed",
            )


def test_implementation_cannot_bypass_educational_qa():
    stages = [
        {"stage": "4_product_specification", "owner": "agent-product-innovation"},
        {
            "stage": "5_independent_educational_qa",
            "owner": "skill-educational-quality-assurance",
            "depends_on": ["4_product_specification"],
            "on_fail": "return_to_4",
        },
        {"stage": "9_owner_approval", "owner": "owner", "depends_on": ["4_product_specification"]},
        {
            "stage": "10_authorized_implementation",
            "owner": "agent-chief-of-staff",
            "depends_on": ["9_owner_approval"],
        },
    ]
    with pytest.raises(WorkflowError, match="cannot bypass '5_independent_educational_qa'"):
        WorkflowEngine().validate_definition(
            {
                "id": CURRENT,
                "name": "Skip QA",
                "orchestrator": "agent-chief-of-staff",
                "stages": stages,
            }
        )


def test_an_unknown_pipeline_gets_the_strict_rules():
    raw = yaml.safe_load((REPO_ROOT / "workflows/end-to-end-product-pipeline.yaml").read_text(encoding="utf-8"))
    WorkflowEngine().validate_definition(raw)
    with pytest.raises(WorkflowError, match="agent-independent-qa"):
        WorkflowEngine().validate_definition({**raw, "id": "my-own-pipeline"})
