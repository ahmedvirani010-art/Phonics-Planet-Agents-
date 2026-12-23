"""Who may write where, and what counts as an owner approval.

Each denial here was possible before: the fields of an approval were trusted,
and an allowed action name opened every folder.
"""

from __future__ import annotations

import copy

import pytest

from core.exceptions import (
    GovernanceViolationError,
    PermissionDeniedError,
    SchemaValidationError,
)
from services.approval_service import OWNER_APPROVAL_KEY_ENV, sign_approval
from services.governance_service import AGENT_ACTION_ALLOWLIST, GovernanceService
from services.memory_service import DrivePathBuilder
from services.observation_learning_service import ObservationPromotionError, proposal_payload_hash
from services.write_guard import check_record_write
from tests.fixtures.memory import COS, P, make_stack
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
        # Unsettled, so only the folder rule can refuse it.
        record = copy.deepcopy(make_valid_records()["knowledge"])
        record.update(validation_status="captured", approval_status="pending")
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


PROMOTIONS = "11 - Staging and Review/Observation Promotions"
DELIVERABLES = "09 - Business Deliverables"


def approved_proposal() -> dict:
    record = {
        "id": "PRM-000901",
        "schema_version": "1.0.0",
        "record_version": 1,
        "title": "Forged",
        "observation_ids": ["OBS-000901"],
        "target_record_type": "knowledge",
        "target_layer": KNOWLEDGE,
        "proposed_payload": {"statement": "forged"},
        "required_authority": "owner",
        "status": "approved",
        "reviewer": "owner",
        "approval_id": "APR-000000",
        "approval_status": "approved",
        "validation_status": "validated",
        "classification": "internal",
        "created_by": "agent-chief-of-staff",
        "evidence_refs": [],
        "owner": "owner",
        "related_records": [],
        "duplicate_check_summary": "none",
        "conflict_check_summary": "none",
        "created_at": "2026-12-01T00:00:00Z",
        "updated_at": "2026-12-01T00:00:00Z",
    }
    record["payload_hash"] = proposal_payload_hash(record)
    return record


@pytest.mark.parametrize("agent", ["agent-product-innovation", "agent-chief-of-staff"])
def test_nobody_hand_writes_a_promotion_proposal(agent: str) -> None:
    transport, memory, _ = make_stack()
    with pytest.raises(PermissionDeniedError, match="owning service"):
        memory.create_record(
            PROMOTIONS, "promotion-proposal", approved_proposal(), actor=P(agent),
            action="propose_diff",
        )
    assert transport.list_paths(PROMOTIONS) == []


def test_planted_approved_proposal_is_not_promoted() -> None:
    record = approved_proposal()
    transport, memory, _ = make_stack(initial_files={f"{PROMOTIONS}/{record['id']}.json": record})
    with pytest.raises(ObservationPromotionError, match="never verified"):
        memory.learning.promote_approved_proposal(record["id"], actor=COS)
    assert transport.list_paths(KNOWLEDGE) == []


@pytest.mark.parametrize("agent", ["agent-product-innovation", "agent-chief-of-staff"])
def test_educational_qa_verdict_cannot_be_overturned(agent: str) -> None:
    qa = {
        **make_valid_records()["quality-review"],
        "review_type": "educational_qa",
        "verdict": "fail",
    }
    path = f"{DELIVERABLES}/{qa['id']}.json"
    transport, memory, _ = make_stack(initial_files={path: qa})
    action = "create_deliverable_draft" if agent != "agent-chief-of-staff" else "write_drive_governed"
    changed = {**qa, "verdict": "pass", "record_version": qa["record_version"] + 1}
    with pytest.raises(PermissionDeniedError):
        memory.update_record(
            DELIVERABLES, "quality-review", qa["id"], changed, qa["record_version"],
            actor=P(agent), action=action,
        )
    assert transport.read_json(path) == qa


@pytest.mark.parametrize(
    "claim", [{"validation_status": "authoritative"}, {"approval_status": "approved"}]
)
def test_specialist_cannot_add_settled_knowledge(claim: dict) -> None:
    record = {**make_valid_records()["knowledge"], "validation_status": "captured", **claim}
    transport, memory, _ = make_stack()
    with pytest.raises(PermissionDeniedError, match="approved or validated"):
        memory.create_record(
            KNOWLEDGE, "knowledge", record, actor=P("agent-product-innovation"),
            action="append_provisional_evidence",
        )
    assert transport.list_paths(KNOWLEDGE) == []


def test_record_cannot_be_replaced_by_another_type() -> None:
    """The ID decides the schema."""
    layer = "03 - Active Initiatives"
    initiative = make_valid_records()["initiative"]
    path = f"{layer}/{initiative['id']}.json"
    transport, memory, _ = make_stack(initial_files={path: initiative})
    other = {**make_valid_records()["agent-handoff"], "id": initiative["id"], "record_version": 2}
    with pytest.raises(Exception, match="cannot be written as schema"):
        memory.update_record(
            layer, "agent-handoff", initiative["id"], other, initiative["record_version"],
            actor=COS,
        )
    assert transport.read_json(path) == initiative


@pytest.mark.parametrize(
    "layer",
    [
        "./01 - Business Constitution",
        "02 - Shared Business Knowledge/./Knowledge Graph/Entities",
        "02 - Shared Business Knowledge//Knowledge Graph/Entities",
        "01 - Business Constitution\\.",
        "02 - Shared Business Knowledge/.\\Knowledge Graph/Entities",
    ],
)
def test_dot_and_empty_segments_are_refused(layer: str) -> None:
    transport, memory, _ = make_stack()
    before = transport.list_paths("")
    with pytest.raises((ValueError, PermissionDeniedError)):
        memory.create_record(
            layer, "knowledge", make_valid_records()["knowledge"],
            actor=P("agent-product-innovation"), action="propose_diff",
        )
    assert transport.list_paths("") == before


@pytest.mark.parametrize(
    ("action", "path"),
    [
        ("append_provisional_evidence", "08 - Research and Evidence/Raw Research/EVD-000001.json"),
        ("record_observation", "06 - Performance and Learning/Observations/OBS-000001.json"),
    ],
)
def test_append_only_actions_never_update(action: str, path: str) -> None:
    governance = GovernanceService()
    governance.authorize_write("agent-customer-intelligence", action, path)
    with pytest.raises(GovernanceViolationError):
        governance.authorize_write("agent-customer-intelligence", action, path, update=True)


@pytest.mark.parametrize("schema", ["_base", "provenance", "entity"])
@pytest.mark.parametrize(
    ("folder", "kind", "action"),
    [
        (DELIVERABLES, "quality-review", "create_deliverable_draft"),
        (KNOWLEDGE, "knowledge", "append_provisional_evidence"),
    ],
)
def test_a_looser_schema_name_is_refused(schema: str, folder: str, kind: str, action: str) -> None:
    record = make_valid_records()[kind]
    transport, memory, _ = make_stack()
    # A strict schema refuses the fields first; a loose one reaches the ID rule.
    with pytest.raises((PermissionDeniedError, SchemaValidationError)):
        memory.create_record(
            folder, schema, record, actor=P("agent-product-innovation"), action=action
        )
    assert transport.list_paths(folder) == []


def test_record_that_fails_its_schema_can_be_repaired() -> None:
    good = make_valid_records()["knowledge"]
    broken = {k: v for k, v in good.items() if k != "next_review_date"}
    path = f"{KNOWLEDGE}/{good['id']}.json"
    transport, memory, _ = make_stack(initial_files={path: broken})
    memory.update_record(
        KNOWLEDGE,
        "knowledge",
        good["id"],
        {**good, "record_version": broken["record_version"] + 1},
        broken["record_version"],
        actor=COS,
    )
    assert transport.read_json(path)["next_review_date"] == good["next_review_date"]


@pytest.mark.parametrize("path", ["01 - Business Constitution\\.", ".\\10 - Governance"])
def test_backslash_paths_are_refused(path: str) -> None:
    with pytest.raises(ValueError, match="Invalid Drive path segment"):
        DrivePathBuilder.normalize(path)


def test_owner_approval_does_not_carry_over_to_swapped_content() -> None:
    record = approved_proposal()
    marker = {"proposal_id": record["id"], "content_hash": "0" * 64}
    transport, memory, _ = make_stack(
        initial_files={
            f"{PROMOTIONS}/{record['id']}.json": record,
            f"05 - Decisions and Approvals/Consumed Approvals/{record['approval_id']}.json": marker,
        }
    )
    with pytest.raises(ObservationPromotionError, match="never verified"):
        memory.learning.promote_approved_proposal(record["id"], actor=COS)
    assert transport.list_paths(KNOWLEDGE) == []


@pytest.mark.parametrize(
    ("folder", "schema", "action", "claim"),
    [
        (KNOWLEDGE, "entity", "append_provisional_evidence", {"validation_status": "validated"}),
        (KNOWLEDGE, "evidence", "append_provisional_evidence", {"validation_status": "authoritative"}),
        (KNOWLEDGE, "entity", "append_provisional_evidence", {"approval_status": "approved"}),
        (
            "05 - Decisions and Approvals/Proposals",
            "decision",
            "propose_diff",
            {"status": "approved", "approving_authority": "agent-chief-of-staff"},
        ),
        (KNOWLEDGE, "knowledge", "append_provisional_evidence", {"validation_status": "review_due"}),
    ],
)
def test_specialist_cannot_settle_any_record_type(folder, schema, action, claim) -> None:
    _, service, _ = make_stack()
    record = {**make_valid_records()[schema], "classification": "internal", **claim}
    if schema == "entity":
        record["id"] = "ENT-PRODUCT-X"
    with pytest.raises(PermissionDeniedError, match="approved or validated"):
        service.create_record(folder, schema, record, actor=P("agent-product-innovation"), action=action)


@pytest.mark.parametrize("schema", ["initiative", "task"])
def test_assigned_work_stays_editable_but_approval_does_not_change(schema: str) -> None:
    record = {**make_valid_records()[schema], "approval_status": "approved"}
    record["classification"] = "internal"
    check = lambda new, old: check_record_write(
        "agent-product-innovation", "03 - Active Initiatives/x.json", schema, new, old
    )
    check({**record, "title": "progress"}, record)
    with pytest.raises(PermissionDeniedError):
        check(record, {**record, "approval_status": "pending"})
    with pytest.raises(PermissionDeniedError):
        check(record, None)


@pytest.mark.parametrize("target", ["approved", "in_progress", "completed"])
def test_specialist_cannot_approve_an_initiative(target: str) -> None:
    record = {**make_valid_records()["initiative"], "status": "awaiting_approval"}
    with pytest.raises(PermissionDeniedError, match="approve an initiative"):
        check_record_write(
            "agent-product-innovation",
            "03 - Active Initiatives/x.json",
            "initiative",
            {**record, "status": target},
            record,
        )


def test_approved_initiative_can_still_progress() -> None:
    record = {**make_valid_records()["initiative"], "status": "approved"}
    check_record_write(
        "agent-product-innovation",
        "03 - Active Initiatives/x.json",
        "initiative",
        {**record, "status": "in_progress"},
        record,
    )


def test_only_decision_records_go_in_the_decisions_folder() -> None:
    record = make_valid_records()["evidence"]
    with pytest.raises(PermissionDeniedError, match="may not write a evidence"):
        check_record_write(
            "agent-product-innovation",
            "05 - Decisions and Approvals/Proposals/x.json",
            "evidence",
            record,
        )
