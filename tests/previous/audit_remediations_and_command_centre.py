"""Consolidated tests for AUD-002..AUD-011 remediations and Executive Command Centre."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from integrations.command_centre.gateway import ExecutiveCommandCentre
from integrations.google_drive.drive_memory import (
    ConcurrencyConflictError,
    DriveMemoryClient,
    GovernedMemoryWriter,
    InMemoryTestDriveTransport,
    PermissionDeniedError,
)
from scripts.governance.enforcer import (
    GovernanceEnforcer,
    GovernanceViolationError,
    canonical_content_hash,
)
from tests.fixtures.records import signed

NOW = datetime.now(UTC)
NOW_ISO = NOW.isoformat().replace("+00:00", "Z")
FUTURE_ISO = (NOW + timedelta(days=7)).isoformat().replace("+00:00", "Z")


def _env(rec_id: str, status: str, agent: str = "agent-chief-of-staff") -> dict:
    return {
        "id": rec_id,
        "schema_version": "1.0.0",
        "title": f"Test {rec_id}",
        "status": status,
        "created_at": NOW_ISO,
        "updated_at": NOW_ISO,
        "created_by": agent,
        "owner": agent,
        "approval_status": "not_required",
        "related_records": [],
        "evidence_refs": [],
        "record_version": 1,
    }


def _setup():
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "project": "Phonics Planet OS",
            }
        }
    )
    enforcer = GovernanceEnforcer()
    drive = DriveMemoryClient(transport, enforcer=enforcer)
    return transport, enforcer, drive


def test_aud003_runtime_isolation_specialist_cannot_mint_principal_or_use_raw_connectors():
    _, enforcer, _ = _setup()
    with pytest.raises(GovernanceViolationError, match="Runtime isolation violation"):
        enforcer.auth_authority.issue_principal(
            "agent-chief-of-staff",
            caller_agent_id="agent-customer-intelligence",
        )
    with pytest.raises(GovernanceViolationError, match="Runtime isolation violation"):
        enforcer.auth_authority.issue_principal(
            "owner",
            caller_agent_id="agent-chief-of-staff",
        )
    seo_p = enforcer.auth_authority.issue_principal("agent-seo-marketplace", now=NOW)
    for conn in ("principal_signing_authority", "gdrive_cli_raw", "etsy_write_api", "git_remote"):
        with pytest.raises(GovernanceViolationError, match="Runtime isolation violation"):
            enforcer.check_connector_access(seo_p, conn, now=NOW)


def test_aud004_missing_outcome_never_defaults_to_success_and_requires_receipt():
    _, enforcer, drive = _setup()
    owner = enforcer.auth_authority.issue_principal("owner", now=NOW)
    cos = enforcer.auth_authority.issue_principal("agent-chief-of-staff", assigned_initiatives={"INIT-000201"}, now=NOW)
    init_path = "03 - Active Initiatives/Product Development/INIT-000201.json"
    init_rec = {
        **_env("INIT-000201", "awaiting_approval", "agent-chief-of-staff"),
        "authority_tier": "level_3",
        "priority_score": 80,
        "acceptance_criteria": ["Test"],
    }
    drive.create_record("03 - Active Initiatives/Product Development", "initiative", init_rec, principal=cos)
    payload = {"listing_id": "123", "title": "CVC Cards"}
    apr = {
        **_env("APR-000201", "approved", "owner"),
        "scope": "live_listing_publish",
        "authority_tier": "level_3",
        "authorized_action": "publish_live_listing",
        "approval_stage": "publishing_approval",
        "target_record_id": "INIT-000201",
        "target_record_version": 1,
        "target_content_hash": canonical_content_hash(init_rec),
        "action_payload_hash": canonical_content_hash(payload),
        "approved_by": "owner",
        "expires_at": FUTURE_ISO,
    }
    drive.create_record("05 - Decisions and Approvals/Owner Approval Queue", "approval", signed(apr), principal=owner)

    res = enforcer.reserve_execution(
        cos, "publish_live_listing", "APR-000201", init_path, action_payload=payload, now=NOW
    )
    # Action or payload mismatch at begin_execution is rejected
    with pytest.raises(GovernanceViolationError, match="Payload binding mismatch"):
        enforcer.begin_execution(
            cos, "APR-000201", res["reservation_id"], action="publish_live_listing", action_payload={"listing_id": "999"}, now=NOW
        )
    enforcer.begin_execution(
        cos, "APR-000201", res["reservation_id"], action="publish_live_listing", action_payload=payload, now=NOW
    )
    # Missing outcome rejected
    with pytest.raises(GovernanceViolationError, match="never default to success"):
        enforcer.record_execution_outcome(cos, "APR-000201", res["reservation_id"], None, now=NOW)
    # Succeeded without external_ref or verified_result rejected
    with pytest.raises(GovernanceViolationError, match="external_ref receipt"):
        enforcer.record_execution_outcome(cos, "APR-000201", res["reservation_id"], "succeeded", now=NOW)
    # Succeeded with external_ref succeeds
    done = enforcer.record_execution_outcome(
        cos, "APR-000201", res["reservation_id"], "succeeded", external_ref="ETSY-RCPT-001", action_payload=payload, now=NOW
    )
    assert done["state"] == "succeeded"


def test_aud005_audit_ids_unique_across_restarts_and_immutable():
    transport, enforcer1, drive1 = _setup()
    enforcer2 = GovernanceEnforcer(drive_client=drive1)
    p1 = enforcer1.auth_authority.issue_principal("agent-chief-of-staff", now=NOW)
    p2 = enforcer2.auth_authority.issue_principal("agent-chief-of-staff", now=NOW)
    enforcer1.authorize(p1, "read_drive", resource="00 - Master Index and Context")
    enforcer2.authorize(p2, "read_drive", resource="00 - Master Index and Context")

    audit_paths = transport.list_paths("10 - Governance/Audit Log")
    assert len(audit_paths) == 2
    assert len(set(audit_paths)) == 2
    # Overwriting an audit log record is prohibited
    existing = transport.read_json(audit_paths[0])
    owner = enforcer1.auth_authority.issue_principal("owner", now=NOW)
    with pytest.raises(PermissionDeniedError, match="immutable"):
        drive1.update_record(
            "10 - Governance/Audit Log",
            "knowledge",
            existing["id"],
            {**existing, "record_version": 2},
            expected_version=1,
            principal=owner,
        )


def test_aud006_category_b_vs_protected_owner_policy():
    _, enforcer, drive = _setup()
    cos = enforcer.auth_authority.issue_principal("agent-chief-of-staff", now=NOW)
    owner = enforcer.auth_authority.issue_principal("owner", now=NOW)

    # Category B business knowledge: CoS CAN promote to validated
    kb_cat_b = {
        **_env("KB-000201", "active", "agent-chief-of-staff"),
        "category": "customer_intelligence",
        "statement": "Teachers prefer decodable CVC strips without distractor images",
        "confidence_level": "medium",
        "validation_status": "validated",
        "next_review_date": "2027-06-01",
    }
    res = drive.create_record("02 - Shared Business Knowledge/Customer Intelligence", "knowledge", kb_cat_b, principal=cos)
    assert res.verified is True

    # Protected owner policy: CoS CANNOT create or modify
    kb_policy = {
        **_env("KB-000202", "active", "owner"),
        "category": "owner_policy",
        "statement": "Minimum product price floor is $4.99",
        "confidence_level": "high",
        "validation_status": "validated",
        "next_review_date": "2027-06-01",
        "protected_policy": True,
    }
    with pytest.raises(PermissionDeniedError, match="protected owner policy"):
        drive.create_record("02 - Shared Business Knowledge/Commercial Intelligence", "knowledge", kb_policy, principal=cos)
    drive.create_record("02 - Shared Business Knowledge/Commercial Intelligence", "knowledge", kb_policy, principal=owner)


def test_aud007_reconcile_write_refuses_rollback_over_newer_valid_version():
    _transport, enforcer, drive = _setup()
    cos = enforcer.auth_authority.issue_principal("agent-chief-of-staff", now=NOW)
    init_path = "03 - Active Initiatives/Product Development/INIT-000202.json"
    v1 = {
        **_env("INIT-000202", "identified", "agent-chief-of-staff"),
        "authority_tier": "level_2",
        "priority_score": 75,
        "acceptance_criteria": ["Check version"],
    }
    drive.create_record("03 - Active Initiatives/Product Development", "initiative", v1, principal=cos)
    drive.save_checkpoint("ckpt-v1", v1, principal=cos)

    # Advance to v3 validly
    v2 = {**v1, "status": "researching", "record_version": 2}
    drive.update_record("03 - Active Initiatives/Product Development", "initiative", "INIT-000202", v2, 1, principal=cos)
    v3 = {**v2, "status": "validated", "record_version": 3}
    drive.update_record("03 - Active Initiatives/Product Development", "initiative", "INIT-000202", v3, 2, principal=cos)

    # Missing expected_current_version rejected
    with pytest.raises(ConcurrencyConflictError, match="expected_current_version"):
        drive.reconcile_write(cos, init_path, {**v1, "title": "Other"}, "ckpt-v1")

    # Attempting to roll back v3 to v1 checkpoint is rejected
    with pytest.raises(ConcurrencyConflictError, match="newer than in-flight checkpoint"):
        drive.reconcile_write(cos, init_path, {**v1, "title": "Other"}, "ckpt-v1", expected_current_version=3)


def test_aud008_single_authoritative_writer_singleton():
    w1 = GovernedMemoryWriter("shared-ns")
    w2 = GovernedMemoryWriter("shared-ns")
    assert w1 is w2


def test_aud009_non_educational_initiative_skips_product_qa_when_no_edu_deliverables():
    _, enforcer, drive = _setup()
    cos = enforcer.auth_authority.issue_principal("agent-chief-of-staff", assigned_initiatives={"INIT-000203"}, now=NOW)
    init_rec = {
        **_env("INIT-000203", "identified", "agent-chief-of-staff"),
        "authority_tier": "level_2",
        "priority_score": 60,
        "acceptance_criteria": ["Drive sync verified"],
        "initiative_type": "operations",
        "requires_educational_qa": False,
    }
    drive.create_record("03 - Active Initiatives/Product Development", "initiative", init_rec, principal=cos)
    for idx, nxt in enumerate(["researching", "validated", "prioritized", "in_progress", "quality_review", "completed"], start=2):
        init_rec = {**init_rec, "status": nxt, "record_version": idx}
        drive.update_record(
            "03 - Active Initiatives/Product Development",
            "initiative",
            "INIT-000203",
            init_rec,
            expected_version=idx - 1,
            principal=cos,
        )
    assert init_rec["status"] == "completed"


def test_aud002_aeo_claims_require_fresh_educational_qa():
    transport, enforcer, drive = _setup()
    cos = enforcer.auth_authority.issue_principal("agent-chief-of-staff", assigned_initiatives={"INIT-000204"}, now=NOW)
    qa_p = enforcer.auth_authority.issue_principal("skill-educational-quality-assurance", assigned_initiatives={"INIT-000204"}, now=NOW)
    init_rec = {
        **_env("INIT-000204", "quality_review", "agent-chief-of-staff"),
        "authority_tier": "level_2",
        "priority_score": 85,
        "acceptance_criteria": ["AEO claims QA"],
    }
    drive.create_record("03 - Active Initiatives/Product Development", "initiative", init_rec, principal=cos)
    prod = {**_env("PROD-000204", "draft", "agent-product-innovation"), "initiative_id": "INIT-000204"}
    transport.write_json("09 - Business Deliverables/Product Specifications/PROD-000204.json", prod)
    qa_prod = {
        **_env("QA-000204", "completed", "skill-educational-quality-assurance"),
        "review_type": "educational_qa",
        "target_record_id": "PROD-000204",
        "target_record_version": 1,
        "target_content_hash": canonical_content_hash(prod),
        "reviewed_stage": "product_specification",
        "reviewer": "skill-educational-quality-assurance",
        "verdict": "pass",
        "findings": ["OK"],
        "blocking_issues": [],
    }
    drive.create_record("09 - Business Deliverables/Quality Assurance", "quality-review", qa_prod, principal=qa_p)

    # Add AEO deliverable with an educational claim
    aeo = {
        **_env("AEO-000204", "draft", "agent-aeo-brand-authority"),
        "initiative_id": "INIT-000204",
        "introduced_educational_claims": ["Explicitly teaches consonant digraphs before long vowels"],
    }
    transport.write_json("09 - Business Deliverables/AEO Content/AEO-000204.json", aeo)

    # Completion blocked until gtm_claim_qa passes for AEO-000204
    with pytest.raises(PermissionDeniedError, match="AEO-000204"):
        drive.update_record(
            "03 - Active Initiatives/Product Development",
            "initiative",
            "INIT-000204",
            {**init_rec, "status": "completed", "record_version": 2},
            expected_version=1,
            principal=cos,
        )


def test_executive_command_centre_15_operations():
    _transport, enforcer, drive = _setup()
    ecc = ExecutiveCommandCentre(drive)
    owner = enforcer.auth_authority.issue_principal("owner", now=NOW)
    cos = enforcer.auth_authority.issue_principal("agent-chief-of-staff", assigned_initiatives={"INIT-000301"}, now=NOW)
    pi = enforcer.auth_authority.issue_principal("agent-product-innovation", assigned_initiatives={"INIT-000301"}, now=NOW)

    init_rec = {
        # Level 3 work cannot be in progress before the owner approves it below.
        **_env("INIT-000301", "awaiting_approval", "agent-chief-of-staff"),
        "authority_tier": "level_3",
        "priority_score": 90,
        "acceptance_criteria": ["ECC pilot"],
    }
    drive.create_record("03 - Active Initiatives/Product Development", "initiative", init_rec, principal=cos)

    # 3. Submit owner instruction
    inst = ecc.submit_owner_instruction(owner, "INST-000301", "Evaluate CVC cards", "Run pilot", priority="high", target_initiative_id="INIT-000301")
    assert inst["record"]["id"] == "INST-000301"

    # 4. Create proposed assignment & 5. Delegate authorized task
    task_rec = {
        **_env("TASK-000301", "pending", "agent-chief-of-staff"),
        "initiative_id": "INIT-000301",
        "assigned_to": "agent-product-innovation",
        "objective": "Draft CVC spec",
        "deliverable_type": "product_specification",
        "acceptance_criteria": ["VA-ready"],
        "dependencies": [],
        "deliverables": ["SPEC-000301"],
    }
    ecc.create_proposed_assignment(cos, task_rec)
    ecc.delegate_authorized_task(cos, "TASK-000301", "agent-product-innovation", expected_version=1)

    # 1. List agents and tasks & 2. Get initiative status
    agents_tasks = ecc.list_agents_and_tasks(owner)
    assert "agent-product-innovation" in agents_tasks["agents"]
    assert len(agents_tasks["tasks_by_agent"]["agent-product-innovation"]) == 1
    assert ecc.get_initiative_status(owner, "INIT-000301")["id"] == "INIT-000301"

    # 6-10. Deliverables: create, retrieve, submit, revision, accept, reject
    spec = {
        **_env("SPEC-000301", "draft", "agent-product-innovation"),
        "initiative_id": "INIT-000301",
        "deliverable_type": "product_specification",
        "summary": "CVC blending cards spec",
        "content": {
            "learner": "Knows single sounds",
            "objective": "Blend CVC words",
            "phonics_scope": ["a"],
            "pages": [{"page": 1}],
            "qa_criteria": ["Every word is taught"],
        },
    }
    drive.create_record("09 - Business Deliverables/Product Specifications", "deliverable", spec, principal=pi)
    assert len(ecc.retrieve_deliverables(cos, "INIT-000301")) == 1
    ecc.submit_deliverable_for_review(pi, "09 - Business Deliverables/Product Specifications", "SPEC-000301", 1)
    ecc.request_deliverable_revision(cos, "09 - Business Deliverables/Product Specifications", "SPEC-000301", 2, "Add word list")
    specs = "09 - Business Deliverables/Product Specifications"
    ecc.submit_deliverable_for_review(pi, specs, "SPEC-000301", 3)
    submitted = drive.transport.read_json(f"{specs}/SPEC-000301.json")
    drive.create_record(
        "09 - Business Deliverables/Quality Assurance",
        "quality-review",
        {
            **_env("QA-000301", "completed", "skill-educational-quality-assurance"),
            "review_type": "educational_qa",
            "target_record_id": "SPEC-000301",
            "target_record_version": 4,
            "target_content_hash": canonical_content_hash(submitted),
            "reviewed_stage": "product_specification",
            "reviewer": "skill-educational-quality-assurance",
            "verdict": "pass",
            "findings": ["Synthetic pass"],
            "blocking_issues": [],
        },
        principal=enforcer.auth_authority.issue_principal(
            "skill-educational-quality-assurance", assigned_initiatives={"INIT-000301"}, now=NOW
        ),
    )
    ecc.accept_deliverable(cos, specs, "SPEC-000301", 4, "Accepted")

    # 11. Commission independent QA
    qa_comm = ecc.commission_independent_qa(
        cos, "TASK-000302", "INIT-000301", "09 - Business Deliverables/Product Specifications/SPEC-000301.json"
    )
    assert qa_comm["task"]["assigned_to"] == "skill-educational-quality-assurance"

    # 12 & 13. Submit owner approval request & record owner decision
    apr = {
        **_env("APR-000301", "pending", "agent-chief-of-staff"),
        "scope": "product_investment",
        "authority_tier": "level_3",
        "authorized_action": "commit_product_investment",
        "approval_stage": "production_investment_approval",
        "target_record_id": "INIT-000301",
        "target_record_version": 1,
        "target_content_hash": canonical_content_hash(init_rec),
        "approved_by": "agent-chief-of-staff",
        "expires_at": FUTURE_ISO,
    }
    ecc.submit_owner_approval_request(cos, apr)
    with pytest.raises(PermissionDeniedError):
        ecc.record_owner_decision(cos, "APR-000301", "approved", expected_version=1)
    with pytest.raises(PermissionDeniedError, match="signature"):
        ecc.record_owner_decision(owner, "APR-000301", "approved", expected_version=1)
    prepared = ecc.prepare_owner_decision(owner, "APR-000301", "approved", expected_version=1)
    decided = ecc.record_owner_decision(
        owner,
        "APR-000301",
        "approved",
        expected_version=1,
        decided_at=prepared["updated_at"],
        signature=signed(prepared)["signature"],
    )
    assert decided["record"]["status"] == "approved"

    # 14 & 15. Weekly briefings & memory sync status
    brief = {
        **_env("BRIEF-000301", "published", "agent-chief-of-staff"),
        "period_start": "2026-12-07",
        "period_end": "2026-12-13",
        "executive_summary": "Phase 1 pilot ready",
        "pending_owner_decisions": [],
    }
    drive.create_record("09 - Business Deliverables/Executive Briefings", "weekly-briefing", brief, principal=cos)
    assert len(ecc.retrieve_weekly_executive_briefings(owner)) == 1
    sync = ecc.retrieve_memory_sync_status(owner)
    assert sync["master_index_reachable"] is True
    assert sync["audit_degraded"] is False
