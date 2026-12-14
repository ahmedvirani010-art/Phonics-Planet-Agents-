"""Consolidated remediation & audit control tests (AUD-002..AUD-011, REM-002..REM-013, and Command Centre)."""

from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from integrations.executive_command_centre.gateway import ExecutiveCommandCentreGateway
from integrations.google_drive.drive_memory import (
    ConcurrencyConflictError,
    DriveMemoryClient,
    GovernedMemoryWriter,
    InMemoryTestDriveTransport,
    PermissionDeniedError,
    ScopedMemoryGateway,
)
from scripts.governance.enforcer import (
    ApprovalReplayError,
    ExecutionPrincipal,
    GovernanceEnforcer,
    GovernanceViolationError,
    canonical_content_hash,
)
from scripts.validation.validate_repo import discover_skills, validate_repository
from scripts.workflow.runner import WorkflowRunner


def _env(rec_id: str, status: str, created_by: str, version: int = 1) -> dict:
    return {
        "id": rec_id,
        "schema_version": "1.0.0",
        "title": f"Record {rec_id}",
        "status": status,
        "created_at": "2026-12-14T00:00:00Z",
        "updated_at": "2026-12-14T00:00:00Z",
        "created_by": created_by,
        "owner": "agent-chief-of-staff",
        "approval_status": "not_required",
        "related_records": [],
        "evidence_refs": [],
        "record_version": version,
    }


def _setup_drive(tmp_path: Path | None = None):
    transport = InMemoryTestDriveTransport()
    transport.write_json(
        "00 - Master Index and Context/Master-Memory-Index.json",
        {"schema_version": "1.0.0", "updated_at": "2026-12-14T00:00:00Z", "authoritative_documents": []},
    )
    enforcer = GovernanceEnforcer()
    writer = GovernedMemoryWriter(
        store_namespace=f"rem-{id(transport)}",
        lock_dir=(tmp_path / "locks") if tmp_path else None,
    )
    drive = DriveMemoryClient(transport=transport, enforcer=enforcer, writer=writer)
    return transport, drive


def _p(drive: DriveMemoryClient, agent_id: str, **kwargs) -> ExecutionPrincipal:
    return drive.enforcer.auth_authority.issue_principal(agent_id, **kwargs)


def test_rem002_unknown_actor_and_forged_principal_denied():
    """REM-002 / AUD-003: Unknown actor and forged ExecutionPrincipal are denied before action."""
    _, drive = _setup_drive()
    rogue = _p(drive, "agent-rogue-external")
    with pytest.raises(GovernanceViolationError, match="(?i)unregistered"):
        drive.enforcer.authenticate_agent(rogue)

    forged = ExecutionPrincipal(
        agent_id="agent-chief-of-staff",
        session_id="SES-forged",
        issued_at="2026-12-14T00:00:00Z",
        expires_at="2099-01-01T00:00:00Z",
        assigned_initiatives=frozenset(),
        assigned_tasks=frozenset(),
        signature="0" * 64,
    )
    with pytest.raises(GovernanceViolationError, match="forged ExecutionPrincipal signature"):
        drive.enforcer.authenticate_agent(forged)


def test_rem002_concurrent_approval_consumption_and_payload_mismatch(tmp_path: Path):
    """REM-002 / AUD-004: Concurrent consumption allows only 1 winner; payload mismatch rejected."""
    transport, drive = _setup_drive(tmp_path)
    owner = _p(drive, "owner")
    cos = _p(drive, "agent-chief-of-staff")
    target_path = "09 - Business Deliverables/Listing Recommendations/LIST-000001.json"
    listing = {**_env("LIST-000001", "draft", "agent-seo-marketplace"), "initiative_id": "INIT-000001"}
    transport.write_json(target_path, listing)

    payload = {"title": "CVC Blending Pack", "price": 4.99}
    apr = {
        **_env("APR-000001", "approved", "owner"),
        "approval_status": "approved",
        "scope": "live_listing_publish",
        "authority_tier": "level_3",
        "target_record_id": "LIST-000001",
        "target_record_version": 1,
        "target_content_hash": canonical_content_hash(listing),
        "authorized_action": "publish_live_listing",
        "approval_stage": "publishing_approval",
        "action_payload_hash": canonical_content_hash(payload),
        "approved_by": "owner",
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat().replace("+00:00", "Z"),
    }
    drive.create_record("05 - Decisions and Approvals/Owner Approval Queue", "approval", apr, principal=owner)

    # Action payload mismatch rejected
    with pytest.raises(GovernanceViolationError, match="external action payload mismatch"):
        drive.enforcer.reserve_execution(
            cos,
            action="publish_live_listing",
            approval_id="APR-000001",
            target_path=target_path,
            action_payload={"title": "CVC Blending Pack", "price": 0.99},
        )

    # Concurrent reservation against single-use APR-000001: exactly 1 succeeds
    winners: list[str] = []
    errors: list[Exception] = []

    def _reserve() -> None:
        try:
            res = drive.enforcer.reserve_execution(
                cos,
                action="publish_live_listing",
                approval_id="APR-000001",
                target_path=target_path,
                action_payload=payload,
            )
            winners.append(res["reservation_id"])
        except Exception as exc:
            errors.append(exc)

    t1 = threading.Thread(target=_reserve)
    t2 = threading.Thread(target=_reserve)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    assert len(winners) == 1
    assert len(errors) == 1
    assert isinstance(errors[0], ApprovalReplayError)


def test_aud004_missing_execution_outcome_never_defaults_to_succeeded():
    """AUD-004: Missing execution_outcome defaults to uncertain; succeeded without external_ref rejected."""
    transport, drive = _setup_drive()
    owner = _p(drive, "owner")
    cos = _p(drive, "agent-chief-of-staff")
    target_path = "09 - Business Deliverables/Listing Recommendations/LIST-000001.json"
    listing = {**_env("LIST-000001", "draft", "agent-seo-marketplace"), "initiative_id": "INIT-000001"}
    transport.write_json(target_path, listing)
    payload = {"listing_id": "LIST-000001"}
    apr = {
        **_env("APR-000001", "approved", "owner"),
        "approval_status": "approved",
        "scope": "live_listing_publish",
        "authority_tier": "level_3",
        "target_record_id": "LIST-000001",
        "target_record_version": 1,
        "target_content_hash": canonical_content_hash(listing),
        "authorized_action": "publish_live_listing",
        "approval_stage": "publishing_approval",
        "action_payload_hash": canonical_content_hash(payload),
        "approved_by": "owner",
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat().replace("+00:00", "Z"),
    }
    drive.create_record("05 - Decisions and Approvals/Owner Approval Queue", "approval", apr, principal=owner)

    res = drive.enforcer.reserve_execution(
        cos, action="publish_live_listing", approval_id="APR-000001", target_path=target_path, action_payload=payload
    )
    drive.enforcer.begin_execution(cos, "APR-000001", res["reservation_id"])
    with pytest.raises(GovernanceViolationError, match="external_ref"):
        drive.enforcer.record_execution_outcome(cos, "APR-000001", res["reservation_id"], "succeeded", external_ref=None)

    # Runner must mark missing execution_outcome as uncertain (never succeeded)
    init = {
        **_env("INIT-000001", "in_progress", "agent-chief-of-staff"),
        "authority_tier": "level_2",
        "priority_score": 80,
        "acceptance_criteria": ["Criteria"],
        "initiative_type": "operational",
    }
    drive.create_record("03 - Active Initiatives/Product Development", "initiative", init, principal=cos)
    apr2 = {**apr, "id": "APR-000002"}
    drive.create_record("05 - Decisions and Approvals/Owner Approval Queue", "approval", apr2, principal=owner)
    runner = WorkflowRunner(drive)
    handlers = {
        "1_customer_research": lambda ctx, cfg: {"ok": True},
        "2_opportunity_assessment": lambda ctx, cfg: {"ok": True},
        "3_commercial_validation": lambda ctx, cfg: {"ok": True},
        "4_product_specification": lambda ctx, cfg: {"ok": True},
        "5_independent_educational_qa": lambda ctx, cfg: {"ok": True},
        "6_seo_assessment": lambda ctx, cfg: {"ok": True},
        "8_marketing_preparation": lambda ctx, cfg: {"ok": True},
        "8b_gtm_educational_claim_qa": lambda ctx, cfg: {"ok": True},
        "8c_post_draft_deliverable_qa": lambda ctx, cfg: {"ok": True},
        "9_owner_approval": lambda ctx, cfg: {
            "approval_id": "APR-000002",
            "authorized_action": "publish_live_listing",
            "target_path": target_path,
            "action_payload": payload,
        },
        # Missing execution_outcome!
        "10_authorized_implementation": lambda ctx, cfg: {"note": "omitted outcome"},
    }
    # Bypass stage 5 product spec check by testing stage 10 outcome directly with operational init
    # (Here stage 5 checks PROD-* because _verify_stage_5_educational_qa checks Product Specifications)
    # So we create a valid PROD-000001 + QA-000001 and LIST-000001 + QA-000003 first
    prod_path = "09 - Business Deliverables/Product Specifications/PROD-000001.json"
    prod = {**_env("PROD-000001", "draft", "agent-product-innovation"), "initiative_id": "INIT-000001"}
    transport.write_json(prod_path, prod)
    qa_p = _p(drive, "skill-educational-quality-assurance")
    drive.create_record(
        "09 - Business Deliverables/Quality Assurance",
        "quality-review",
        {
            **_env("QA-000001", "completed", "skill-educational-quality-assurance"),
            "review_type": "educational_qa",
            "target_record_id": "PROD-000001",
            "target_record_version": 1,
            "target_content_hash": canonical_content_hash(prod),
            "reviewer": "skill-educational-quality-assurance",
            "verdict": "pass",
            "findings": ["OK"],
            "blocking_issues": [],
        },
        principal=qa_p,
    )
    drive.create_record(
        "09 - Business Deliverables/Quality Assurance",
        "quality-review",
        {
            **_env("QA-000002", "completed", "agent-chief-of-staff"),
            "review_type": "deliverable_qa",
            "target_record_id": "LIST-000001",
            "target_record_version": 1,
            "target_content_hash": canonical_content_hash(listing),
            "reviewer": "agent-chief-of-staff",
            "verdict": "pass",
            "findings": ["OK"],
            "blocking_issues": [],
        },
        principal=cos,
    )
    run_res = runner.run("INIT-000001", handlers=handlers)
    assert run_res.blocked_at == "10_authorized_implementation"
    assert "uncertain" in (run_res.block_reason or "")


def test_aud005_audit_ids_unique_across_restarts_and_non_overwritable():
    """AUD-005: Separate GovernanceEnforcer sessions produce unique AUD-* IDs and never overwrite."""
    transport = InMemoryTestDriveTransport()
    e1 = GovernanceEnforcer()
    d1 = DriveMemoryClient(transport=transport, enforcer=e1)
    p1 = e1.auth_authority.issue_principal("agent-chief-of-staff")
    e1.authorize(p1, "read_drive", resource="00 - Master Index and Context")

    # Simulate process restart with a fresh GovernanceEnforcer against the same Drive transport
    e2 = GovernanceEnforcer()
    d2 = DriveMemoryClient(transport=transport, enforcer=e2)
    p2 = e2.auth_authority.issue_principal("agent-chief-of-staff")
    e2.authorize(p2, "read_drive", resource="00 - Master Index and Context")

    audit_files = [p for p in transport.list_paths("10 - Governance/Audit Log") if p.endswith(".json")]
    assert len(audit_files) == 2
    assert len(set(audit_files)) == 2

    # Attempting to overwrite an existing audit record is denied
    existing_id = Path(audit_files[0]).stem
    with pytest.raises(PermissionDeniedError, match="append-only"):
        d2._enforce_layer_write_policy(
            p2,
            audit_files[0],
            record={"id": existing_id},
            existing_record=transport.read_json(audit_files[0]),
        )


def test_aud007_reconcile_write_never_overwrites_newer_valid_version():
    """AUD-007: reconcile_write refuses to restore an older checkpoint over a newer valid version."""
    transport, drive = _setup_drive()
    cos = _p(drive, "agent-chief-of-staff")
    init = {
        **_env("INIT-000001", "identified", "agent-chief-of-staff"),
        "authority_tier": "level_2",
        "priority_score": 85,
        "acceptance_criteria": ["Scope defined"],
    }
    drive.create_record("03 - Active Initiatives/Product Development", "initiative", init, principal=cos)
    path = "03 - Active Initiatives/Product Development/INIT-000001.json"

    # Simulate valid v2 and v3 persisted
    v2 = {**init, "status": "researching", "record_version": 2}
    drive.update_record("03 - Active Initiatives/Product Development", "initiative", "INIT-000001", v2, 1, principal=cos)
    v3 = {**v2, "status": "validated", "record_version": 3}
    drive.update_record("03 - Active Initiatives/Product Development", "initiative", "INIT-000001", v3, 2, principal=cos)

    # Trying to reconcile stale v2 against persisted v3 must fail!
    with pytest.raises(ConcurrencyConflictError, match="newer valid record v3"):
        drive.reconcile_write(
            cos,
            path,
            v2,
            pre_checkpoint_id="pre-update-INIT-000001-v1",
            expected_current_version=3,
        )


def test_aud009_non_educational_initiative_does_not_require_product_qa():
    """AUD-009: Non-educational initiatives complete without Product Spec QA, unless GTM claims are introduced."""
    _, drive = _setup_drive()
    cos = _p(drive, "agent-chief-of-staff")
    init = {
        **_env("INIT-000002", "quality_review", "agent-chief-of-staff"),
        "authority_tier": "level_2",
        "priority_score": 70,
        "acceptance_criteria": ["SEO metadata audit completed"],
        "initiative_type": "seo_audit",
    }
    drive.create_record("03 - Active Initiatives/Listing Optimization", "initiative", init, principal=cos)
    res = drive.update_record(
        "03 - Active Initiatives/Listing Optimization",
        "initiative",
        "INIT-000002",
        {**init, "status": "completed", "record_version": 2},
        expected_version=1,
        principal=cos,
    )
    assert res.verified is True


def test_aud003_scoped_memory_gateway_isolates_specialists():
    """AUD-003: ScopedMemoryGateway exposes governed operations without auth_authority or raw transport."""
    _, drive = _setup_drive()
    ci = _p(drive, "agent-customer-intelligence", assigned_initiatives={"INIT-000001"})
    gw = ScopedMemoryGateway(drive, ci)
    assert not hasattr(gw, "auth_authority")
    assert not hasattr(gw, "transport")
    assert gw.agent_id == "agent-customer-intelligence"
    ctx = gw.get_context(initiative_id="INIT-000001")
    assert "master_index_version" in ctx


def test_executive_command_centre_gateway_operations():
    """Workstream 3: Command Centre routes all operations through DriveMemoryClient & GovernanceEnforcer."""
    _, drive = _setup_drive()
    gw = ExecutiveCommandCentreGateway(drive)
    owner = _p(drive, "owner")
    cos = _p(drive, "agent-chief-of-staff")
    seo = _p(drive, "agent-seo-marketplace")

    init = {
        **_env("INIT-000001", "in_progress", "agent-chief-of-staff"),
        "authority_tier": "level_2",
        "priority_score": 90,
        "acceptance_criteria": ["Done"],
    }
    drive.create_record("03 - Active Initiatives/Product Development", "initiative", init, principal=cos)

    # Specialist cannot delegate task
    task = {
        **_env("TASK-000001", "pending", "agent-chief-of-staff"),
        "initiative_id": "INIT-000001",
        "assigned_to": "agent-seo-marketplace",
        "objective": "Audit listing",
        "acceptance_criteria": ["Audit listing"],
    }
    with pytest.raises(PermissionDeniedError):
        gw.delegate_authorized_task(seo, task)

    gw.delegate_authorized_task(cos, task)
    agents_tasks = gw.list_agents_and_tasks(cos)
    assert agents_tasks["total_tasks"] == 1
    assert "agent-seo-marketplace" in agents_tasks["tasks_by_agent"]

    status = gw.get_initiative_status(cos, "INIT-000001")
    assert status["initiative"]["id"] == "INIT-000001"

    # Owner decision rejected for non-owner
    apr = {
        **_env("APR-000001", "pending", "agent-chief-of-staff"),
        "approval_status": "pending",
        "scope": "draft_preparation",
        "authority_tier": "level_3",
        "target_record_id": "INIT-000001",
        "target_record_version": 1,
        "target_content_hash": canonical_content_hash(init),
        "authorized_action": "publish_live_listing",
        "approval_stage": "publishing_approval",
        "approved_by": "agent-chief-of-staff",
        "expires_at": "2099-01-01T00:00:00Z",
    }
    gw.submit_owner_approval_request(cos, apr)
    with pytest.raises(GovernanceViolationError, match="Only 'owner'"):
        gw.record_owner_decision(cos, "APR-000001", "approved", expected_version=1)

    dec_res = gw.record_owner_decision(owner, "APR-000001", "approved", expected_version=1)
    assert dec_res.verified is True

    sync_status = gw.get_memory_sync_status(cos)
    assert sync_status["drive_connected"] is True


def test_skill_discovery_and_repo_validation_pass():
    """Skill discovery finds all 18 skills and repository validation passes."""
    registry, errors = discover_skills()
    assert errors == []
    assert len(registry) == 18
    assert validate_repository() == []
