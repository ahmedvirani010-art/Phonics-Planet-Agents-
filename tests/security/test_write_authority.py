"""Who may write where, and what counts as an owner approval.

Each denial here was possible before: the fields of an approval were trusted,
and an allowed action name opened every folder.
"""

from __future__ import annotations

import copy
import json

import pytest

from core.exceptions import (
    ApprovalError,
    GovernanceViolationError,
    PermissionDeniedError,
    SchemaValidationError,
)
from core.write_policy import WritePolicy
from services import approval_service
from services.approval_service import ApprovalService
from services.governance_service import AGENT_ACTION_ALLOWLIST, GovernanceService
from services.memory_service import DrivePathBuilder
from services.observation_learning_service import ObservationPromotionError, proposal_payload_hash
from tests.fixtures.ledger import bound, open_ledger
from tests.fixtures.ledger import publish as reserve
from tests.fixtures.memory import COS, P, make_stack
from tests.fixtures.records import (
    NOW,
    OTHER_KEY,
    OWNER_KEY,
    OWNER_KEY_FILE,
    make_valid_records,
    signed,
)

SPECIALISTS = sorted(set(AGENT_ACTION_ALLOWLIST) - {"agent-chief-of-staff"})
KNOWLEDGE = "02 - Shared Business Knowledge"


def check_record_write(agent, path, schema, record, existing=None) -> None:
    """The shared policy, for an agent assigned to the work."""
    WritePolicy(make_stack()[0]).check(
        agent, path, record=record, existing=existing, schema_name=schema,
        assigned_initiatives={str(record["id"])},
    )


def publish(approval: dict) -> None:
    reserve(open_ledger(approval))


def unsigned() -> dict:
    record = bound(make_valid_records()["approval"])
    del record["signature"]
    return record


def _plain(record: dict) -> bytes:
    """The signed text without its label, as another tool might sign it."""
    return approval_service.signed_bytes(record).removeprefix(approval_service.SIGNING_LABEL)


@pytest.mark.parametrize(
    "approval",
    [
        unsigned(),
        signed(unsigned(), OTHER_KEY),
        {**signed(unsigned()), "title": "changed after signing"},
        {**unsigned(), "signature": OWNER_KEY.sign(_plain(unsigned())).hex()},
    ],
    ids=["unsigned", "wrong-key", "edited", "no-label"],
)
def test_owner_approval_needs_a_valid_signature(approval: dict) -> None:
    with pytest.raises(GovernanceViolationError, match="signature"):
        publish(approval)


@pytest.mark.parametrize(
    "content",
    [
        None,
        "not json",
        "[]",
        json.dumps({**OWNER_KEY_FILE, "public_key": "ab"}),
        json.dumps({**OWNER_KEY_FILE, "public_key": "11" * 32}),
        json.dumps({**OWNER_KEY_FILE, "algorithm": "HMAC"}),
    ],
    ids=["missing", "not-json", "not-object", "short", "other-fingerprint", "other-algorithm"],
)
def test_no_usable_key_means_no_approval(monkeypatch, tmp_path, content) -> None:
    path = tmp_path / "owner-approval-key.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    monkeypatch.setattr(approval_service, "OWNER_APPROVAL_KEY_FILE", path)
    with pytest.raises(GovernanceViolationError, match="is missing|is damaged"):
        publish(signed(unsigned()))


@pytest.mark.parametrize("signature", ["0" * 64, "zz" * 64, "", None, 5])
def test_malformed_signature_is_refused(signature) -> None:
    with pytest.raises(ApprovalError, match="signature"):
        approval_service.require_owner_signature({**unsigned(), "signature": signature})


def test_old_environment_key_is_ignored(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(approval_service, "OWNER_APPROVAL_KEY_FILE", tmp_path / "none.json")
    monkeypatch.setenv("PP_OWNER_APPROVAL_KEY", "k" * 40)
    with pytest.raises(GovernanceViolationError, match="is missing"):
        publish(signed(unsigned()))


def test_a_fraction_cannot_be_signed() -> None:
    with pytest.raises(ApprovalError, match="whole numbers"):
        approval_service.signed_bytes({"id": "APR-000001", "binding_metadata": {"n": [1.0]}})


def test_signed_owner_approval_still_authorizes() -> None:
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
            "agent-seo-aeo-listing-optimizer",
            "write_own_working_memory",
            "07 - Agent Working Memory/Customer Intelligence/n.json",
        )
    governance.authorize_write(
        "agent-seo-aeo-listing-optimizer",
        "write_own_working_memory",
        "07 - Agent Working Memory/SEO-AEO-Listing Optimizer/n.json",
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
            actor=P("agent-seo-aeo-listing-optimizer"),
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


@pytest.mark.parametrize("agent", ["agent-product-architect", "agent-chief-of-staff"])
def test_nobody_hand_writes_a_promotion_proposal(agent: str) -> None:
    transport, memory, _ = make_stack()
    with pytest.raises(PermissionDeniedError, match="owning service|TOOLS.yaml scope"):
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


@pytest.mark.parametrize("agent", ["agent-product-architect", "agent-chief-of-staff"])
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
    with pytest.raises(PermissionDeniedError, match="may approve this change|approved or validated|validated/authoritative|authoritative knowledge"):
        memory.create_record(
            f"{KNOWLEDGE}/Product Intelligence", "knowledge", record, actor=P("agent-product-architect"),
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
            actor=P("agent-product-architect"), action="propose_diff",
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
            folder, schema, record, actor=P("agent-product-architect"), action=action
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
        (f"{KNOWLEDGE}/Product Intelligence", "entity", "append_provisional_evidence", {"validation_status": "validated"}),
        (f"{KNOWLEDGE}/Product Intelligence", "evidence", "append_provisional_evidence", {"validation_status": "authoritative"}),
        (f"{KNOWLEDGE}/Product Intelligence", "entity", "append_provisional_evidence", {"approval_status": "approved"}),
        (
            "11 - Staging and Review",
            "change-proposal",
            "propose_diff",
            {"status": "approved"},
        ),
        (f"{KNOWLEDGE}/Product Intelligence", "knowledge", "append_provisional_evidence", {"validation_status": "review_due"}),
    ],
)
def test_specialist_cannot_settle_any_record_type(folder, schema, action, claim) -> None:
    _, service, _ = make_stack()
    record = {**make_valid_records()[schema], "classification": "internal", **claim}
    if schema == "entity":
        record["id"] = "ENT-PRODUCT-X"
    with pytest.raises(PermissionDeniedError, match="may approve this change|approved or validated|validated/authoritative|authoritative knowledge"):
        service.create_record(folder, schema, record, actor=P("agent-product-architect"), action=action)


@pytest.mark.parametrize("schema", ["initiative", "task"])
def test_assigned_work_stays_editable_but_approval_does_not_change(schema: str) -> None:
    record = {**make_valid_records()[schema], "approval_status": "approved"}
    record["classification"] = "internal"
    if schema == "task":
        record["assigned_to"] = "agent-product-architect"
    check = lambda new, old, agent="agent-product-architect": check_record_write(
        agent, f"03 - Active Initiatives/{new['id']}.json", schema, new, old
    )
    after = {**record, "title": "progress"}
    if schema == "initiative":  # from the switch no specialist writes an initiative
        with pytest.raises(PermissionDeniedError):
            check(after, record)
        check(after, record, "agent-chief-of-staff")
    else:
        check(after, record)
    with pytest.raises(PermissionDeniedError):
        check(record, {**record, "approval_status": "pending"})
    with pytest.raises(PermissionDeniedError):
        check(record, None)


@pytest.mark.parametrize("target", ["approved", "in_progress", "completed"])
def test_specialist_cannot_approve_an_initiative(target: str) -> None:
    record = {**make_valid_records()["initiative"], "status": "awaiting_approval"}
    with pytest.raises(PermissionDeniedError, match="only the owner or Chief of Staff changes an initiative"):
        check_record_write(
            "agent-product-architect",
            f"03 - Active Initiatives/{record['id']}.json",
            "initiative",
            {**record, "status": target},
            record,
        )


def test_approved_initiative_can_still_progress() -> None:
    record = {**make_valid_records()["initiative"], "status": "approved"}
    path = f"03 - Active Initiatives/{record['id']}.json"
    after = {**record, "status": "in_progress"}
    check_record_write("agent-chief-of-staff", path, "initiative", after, record)
    with pytest.raises(PermissionDeniedError, match="only the owner or Chief of Staff"):
        check_record_write("agent-product-architect", path, "initiative", after, record)


def test_only_decision_records_go_in_the_decisions_folder() -> None:
    record = make_valid_records()["evidence"]
    with pytest.raises(PermissionDeniedError, match="TOOLS.yaml scope"):
        check_record_write(
            "agent-product-architect",
            f"05 - Decisions and Approvals/Proposals/{record['id']}.json",
            "evidence",
            record,
        )


@pytest.mark.parametrize(
    ("folder", "schema"),
    [
        ("09 - Business Deliverables/Product Specifications", "entity"),
        (KNOWLEDGE, "evidence"),
        ("08 - Research and Evidence", "knowledge"),
        ("03 - Active Initiatives", "decision"),
    ],
)
def test_folder_refuses_record_types_that_do_not_belong(folder: str, schema: str) -> None:
    record = make_valid_records()[schema]
    record["id"] = {"entity": "ENT-X"}.get(schema) or record["id"]
    if schema == "decision":
        record["approving_authority"] = "agent-chief-of-staff"
    with pytest.raises(PermissionDeniedError, match="does not accept"):
        check_record_write("agent-chief-of-staff", f"{folder}/{record['id']}.json", schema, record)


@pytest.mark.parametrize(
    "folder",
    [
        "01 - Business Constitution",
        "07 - Agent Working Memory/Customer Intelligence",
        "07 - Agent Working Memory",
        "12 - Unknown",
    ],
)
def test_chief_of_staff_is_held_to_the_contract(folder: str) -> None:
    record = make_valid_records()["knowledge"]
    with pytest.raises(PermissionDeniedError):
        check_record_write("agent-chief-of-staff", f"{folder}/{record['id']}.json", "knowledge", record)
    with pytest.raises(PermissionDeniedError):
        make_stack()[1].create_record(folder, "knowledge", record, actor=COS)


def test_chief_of_staff_cannot_file_an_owner_decision_anywhere() -> None:
    record = {
        **make_valid_records()["decision"], "approving_authority": "owner", "status": "approved",
    }
    with pytest.raises(PermissionDeniedError, match="owner-reserved"):
        check_record_write(
            "agent-chief-of-staff", f"05 - Decisions and Approvals/{record['id']}.json", "decision", record
        )


def test_owner_approval_is_not_checked_without_a_target() -> None:
    record = make_valid_records()["approval"]
    with pytest.raises(ApprovalError, match="without naming its target"):
        ApprovalService().verify_approval(record, required_scope="live_listing_publish", now=NOW)


@pytest.mark.parametrize("caller", [None, "agent-chief-of-staff"], ids=["omitted", "unsigned"])
def test_reads_without_a_verified_caller_are_denied_by_default(caller) -> None:
    layer = "03 - Active Initiatives"
    record = make_valid_records()["initiative"]
    _, memory, _ = make_stack(initial_files={f"{layer}/{record['id']}.json": record})
    memory.save_checkpoint("TASK-000001", {"step": 1}, actor=COS)
    for read in (
        lambda who: memory.get_record(layer, record["id"], caller=who),
        lambda who: memory.load_checkpoint("TASK-000001", caller=who),
        lambda who: memory.get_master_index(caller=who),
    ):
        with pytest.raises(PermissionDeniedError):
            read(caller)
        assert read(COS)
