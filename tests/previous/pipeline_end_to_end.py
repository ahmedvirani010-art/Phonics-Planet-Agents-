"""The product pipeline end to end on synthetic data, through the real runner.

Every record is written by its stage owner through the governed client. Nothing is
published: the last stage returns a synthetic receipt.
"""

from __future__ import annotations

import shutil
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml

from core.agent_registry import AgentRegistry
from core.canonical import canonical_content_hash
from core.config import REPO_ROOT
from core.exceptions import (
    ConcurrencyConflictError,
    DriveUnavailableError,
    GovernanceViolationError,
    PermissionDeniedError,
    SchemaValidationError,
    WorkflowError,
    WriteVerificationError,
)
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from scripts.workflow.runner import WorkflowRunner
from services.governance_service import GovernanceService
from services.handoff_service import HandoffService
from services.memory_service import MASTER_INDEX_PATH
from tests.fixtures.memory import CI, COS, make_stack
from tests.fixtures.records import PAST_ISO, base_envelope, make_valid_records, signed

PIPELINE = yaml.safe_load(
    (REPO_ROOT / "workflows" / "end-to-end-product-pipeline.yaml").read_text(encoding="utf-8")
)
ORDER = [stage["stage"] for stage in PIPELINE["stages"]]
INITIATIVES = "03 - Active Initiatives"
SPECS = "09 - Business Deliverables/Product Specifications"
LISTINGS = "09 - Business Deliverables/Listing Recommendations"
MARKETING = "09 - Business Deliverables/Marketing Content"
QA_FOLDER = "09 - Business Deliverables/Quality Assurance"
QUEUE = "05 - Decisions and Approvals/Owner Approval Queue"
QA_SKILL = "skill-educational-quality-assurance"
STAGE_QA = {
    "5_independent_educational_qa": ("QA-000001", "educational_qa", f"{SPECS}/SPEC-000001.json"),
    "8b_gtm_educational_claim_qa": ("QA-000002", "gtm_claim_qa", f"{LISTINGS}/LIST-000001.json"),
    "8c_cos_deliverable_qa": ("QA-000003", "deliverable_qa", f"{LISTINGS}/LIST-000001.json"),
}
CONTENT = {
    "opportunity_assessment": {
        "options": ["Build", "Do nothing"], "recommendation": "Build", "assumptions": ["Synthetic"],
    },
    "product_specification": {
        "learner": "Knows single sounds",
        "objective": "Read a short sentence",
        "phonics_scope": ["a", "m", "s", "t"],
        "pages": [{"page": 1, "text": "Sam sat."}],
        "qa_criteria": ["Every word is taught"],
    },
    "listing_draft": {"title": "Synthetic", "description": "Synthetic", "tags": ["synthetic"]},
    "aeo_content": {"questions": [{"question": "Q?", "answer": "A."}]},
    "marketing_campaign": {"channel": "Pinterest", "drafts": ["Synthetic pin"]},
}


class Run:
    """One pipeline run. ``qa`` and ``approval`` override what those stages write."""

    def __init__(
        self,
        qa: dict[str, Any] | None = None,
        approval: dict[str, Any] | None = None,
        tier: str = "level_2",
    ):
        self.qa = qa or {}
        self.approval = approval or {}
        self.published = 0
        self.drive = DriveMemoryClient(
            InMemoryTestDriveTransport(initial_files={MASTER_INDEX_PATH: {"schema_version": "1.0.0"}})
        )
        self.authority = self.drive.enforcer.auth_authority
        self.drive.create_record(
            INITIATIVES,
            "initiative",
            {**make_valid_records()["initiative"], "status": "researching", "authority_tier": tier},
            principal=self.authority.issue_principal("agent-chief-of-staff"),
        )

    def deliverable(
        self,
        ctx: dict,
        folder: str,
        record_id: str,
        claims: list[str],
        kind: str | None = None,
        content: dict | None = None,
    ) -> dict:
        owner = ctx["principal"].agent_id
        record = {
            **make_valid_records()["deliverable"],
            "id": record_id,
            "deliverable_type": kind
            or ("listing_draft" if folder == LISTINGS else "product_specification"),
            "created_by": owner,
            "owner": owner,
            "initiative_id": "INIT-000001",
            "introduced_educational_claims": claims,
        }
        record["content"] = CONTENT[record["deliverable_type"]] if content is None else content
        self.drive.create_record(folder, "deliverable", record, principal=ctx["principal"])
        return {"id": record_id}

    def review(self, ctx: dict, cfg: dict) -> dict:
        record_id, review_type, path = STAGE_QA[cfg["stage"]]
        override = self.qa.get(cfg["stage"], {})
        if override is None:
            return {"verdict": "pass"}  # claims a pass, writes nothing
        reviewed = self.drive.transport.read_json(path)
        reviewer = ctx["principal"].agent_id
        record = {
            **make_valid_records()["quality-review"],
            "id": record_id,
            "created_by": reviewer,
            "reviewer": reviewer,
            "review_type": review_type,
            "verdict": "pass",
            "blocking_issues": [],
            "target_record_id": reviewed["id"],
            "target_record_version": reviewed["record_version"],
            "target_content_hash": canonical_content_hash(reviewed),
            **override,
        }
        self.drive.create_record(QA_FOLDER, "quality-review", record, principal=ctx["principal"])
        if review_type == "deliverable_qa":
            for number, target in ((4, "AEO-000001"), (5, "MKT-000001")):
                draft = self.drive.transport.read_json(f"{MARKETING}/{target}.json")
                self.drive.create_record(
                    QA_FOLDER,
                    "quality-review",
                    {
                        **record,
                        "id": f"QA-{number:06d}",
                        "verdict": "pass",
                        "target_record_id": target,
                        "target_record_version": draft["record_version"],
                        "target_content_hash": canonical_content_hash(draft),
                    },
                    principal=ctx["principal"],
                )
        return {"verdict": "pass"}

    def approve(self, ctx: dict, cfg: dict) -> dict:
        path = f"{LISTINGS}/LIST-000001.json"
        listing = self.drive.transport.read_json(path)
        record = {
            **make_valid_records()["approval"],
            "target_record_id": listing["id"],
            "target_record_version": listing["record_version"],
            "target_content_hash": canonical_content_hash(listing),
            # The runner checks sessions against the real clock, so this must be live.
            "expires_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
            **self.approval,
        }
        self.drive.create_record(QUEUE, "approval", signed(record), principal=ctx["principal"])
        return {
            "approval_id": record["id"],
            "authorized_action": "publish_live_listing",
            "target_path": path,
        }

    def publish(self, ctx: dict, cfg: dict) -> dict:
        self.published += 1
        return {"execution_outcome": "succeeded", "external_ref": "SYNTHETIC-RECEIPT"}

    def handlers(self) -> dict:
        found = dict.fromkeys(ORDER, lambda ctx, cfg: {})
        found |= dict.fromkeys(STAGE_QA, self.review)
        found["1_customer_research"] = self.research
        found["2_opportunity_assessment"] = lambda ctx, cfg: self.deliverable(
            ctx, SPECS, "DELIV-000001", [], "opportunity_assessment"
        )
        found["3_commercial_validation"] = self.decide
        found["7_aeo_assessment"] = lambda ctx, cfg: self.deliverable(
            ctx, MARKETING, "AEO-000001", [], "aeo_content"
        )
        found["8_marketing_preparation"] = lambda ctx, cfg: self.deliverable(
            ctx, MARKETING, "MKT-000001", [], "marketing_campaign"
        )
        found["4_product_specification"] = lambda ctx, cfg: self.deliverable(
            ctx, SPECS, "SPEC-000001", []
        )
        found["6_seo_assessment"] = lambda ctx, cfg: self.deliverable(
            ctx, LISTINGS, "LIST-000001", ["Supports continuous blending"]
        )
        found["9_owner_approval"] = self.approve
        found["10_authorized_implementation"] = self.publish
        return found

    def decide(self, ctx: dict, cfg: dict) -> dict:
        """The Chief of Staff reviews the assessment, so it writes the decision."""
        record = {
            **make_valid_records()["decision"],
            "status": "approved",
            "approving_authority": "agent-chief-of-staff",
            "related_records": ["INIT-000001"],
        }
        self.drive.create_record(
            "05 - Decisions and Approvals/Decision Ledger",
            "decision",
            record,
            principal=self.authority.issue_principal("agent-chief-of-staff"),
        )
        return {}

    def research(self, ctx: dict, cfg: dict) -> dict:
        self.drive.append_evidence(evidence(), principal=ctx["principal"])
        handoff = {
            **make_valid_records()["agent-handoff"],
            "from_agent": ctx["principal"].agent_id,
            "to_agent": "agent-chief-of-staff",
        }
        self.drive.create_record(INITIATIVES, "agent-handoff", handoff, principal=ctx["principal"])
        return {}

    def go(self, resume: bool = False, **changed: Any):
        return WorkflowRunner(self.drive).run(
            "INIT-000001",
            {**self.handlers(), **changed},
            conditional_stages={s["stage"] for s in PIPELINE["stages"] if s.get("conditional")},
            resume=resume,
        )


def test_every_stage_runs_in_order_and_uses_the_approval_once() -> None:
    run = Run()
    result = run.go()
    assert result.block_reason is None
    assert result.completed_stages == ORDER
    assert run.published == 1
    ledger = run.drive.transport.read_json(
        "05 - Decisions and Approvals/Execution Ledger/EXEC-APR-000001.json"
    )
    assert ledger["state"] == "succeeded"


@pytest.mark.parametrize("stage", STAGE_QA)
@pytest.mark.parametrize(
    "override",
    [
        None,
        {"verdict": "fail"},
        {"target_record_version": 9},
        {"target_content_hash": "0" * 64},
        {"target_record_id": "SPEC-000099"},
    ],
    ids=["missing", "failed", "stale-version", "stale-content", "wrong-target"],
)
def test_unusable_qa_stops_the_pipeline(stage: str, override: dict | None) -> None:
    run = Run(qa={stage: override})
    result = run.go()
    assert result.blocked_at == stage
    assert run.published == 0


def test_spec_edited_after_qa_stops_the_next_stage() -> None:
    run = Run()

    def edit_spec(ctx: dict, cfg: dict) -> dict:
        path = f"{SPECS}/SPEC-000001.json"
        spec = run.drive.transport.read_json(path)
        run.drive.transport.write_json(path, {**spec, "title": "changed", "record_version": 2})
        return run.deliverable(ctx, MARKETING, "AEO-000001", [], "aeo_content")

    result = run.go(**{"7_aeo_assessment": edit_spec})
    assert result.blocked_at == ORDER[ORDER.index("7_aeo_assessment") + 1]
    assert "QA no longer valid" in result.block_reason
    assert run.published == 0


@pytest.mark.parametrize(
    ("approval", "message"),
    [
        ({"expires_at": PAST_ISO}, "expired"),
        ({"target_record_id": "LIST-000099"}, "Stale or mismatched"),
        ({"target_record_version": 2}, "Stale or mismatched"),
        ({"target_content_hash": "0" * 64}, "content hash"),
        ({"scope": "draft_preparation"}, "cannot authorize"),
        ({"authorized_action": "spend_money"}, "authorizes 'spend_money'"),
        ({"status": "pending"}, "not 'approved'"),
    ],
    ids=["expired", "target", "version", "content", "scope", "action", "pending"],
)
def test_unusable_approval_stops_before_publishing(approval: dict, message: str) -> None:
    run = Run(approval=approval)
    result = run.go()
    assert result.blocked_at == "9_owner_approval"
    assert message in result.block_reason
    assert run.published == 0


def test_missing_or_reused_approval_stops_before_publishing() -> None:
    run = Run()
    result = run.go(**{"9_owner_approval": lambda ctx, cfg: {"approval_id": "APR-000404"}})
    assert result.blocked_at == "9_owner_approval"
    assert run.published == 0

    used = Run()
    first = used.go()
    assert first.block_reason is None
    # A second run may not lean on the approval the first one spent.
    answer = first.stage_outputs["9_owner_approval"]
    keep = dict.fromkeys(ORDER, lambda ctx, cfg: {})
    again = WorkflowRunner(used.drive).run(
        "INIT-000001",
        {**keep, "9_owner_approval": lambda ctx, cfg: answer,
         "10_authorized_implementation": used.publish},
        conditional_stages={s["stage"] for s in PIPELINE["stages"] if s.get("conditional")},
    )
    assert again.blocked_at == "10_authorized_implementation"
    assert "replay blocked" in again.block_reason
    assert used.published == 1


def approve_other(run: Run, path: str, listing: dict) -> dict:
    """Handlers that add `listing` just before approval, then ask the owner to approve that one."""

    def approve(ctx: dict, cfg: dict) -> dict:
        run.drive.transport.write_json(path, listing)
        run.approval = {
            "target_record_id": listing["id"],
            "target_record_version": listing["record_version"],
            "target_content_hash": canonical_content_hash(listing),
        }
        return {**run.approve(ctx, cfg), "target_path": path}

    return {"9_owner_approval": approve}


@pytest.mark.parametrize(
    ("folder", "changes"),
    [
        ("09 - Business Deliverables/Drafts", {}),
        (LISTINGS, {"initiative_id": "INIT-000999"}),
        (LISTINGS, {}),
    ],
    ids=["drafts-folder", "another-initiative", "added-after-qa"],
)
def test_approved_listing_without_qa_is_not_published(folder: str, changes: dict) -> None:
    run = Run()
    listing = {
        **make_valid_records()["deliverable"],
        "id": "LIST-000002",
        "deliverable_type": "listing_draft",
        **changes,
    }
    result = run.go(**approve_other(run, f"{folder}/LIST-000002.json", listing))
    assert result.blocked_at == "10_authorized_implementation"
    assert run.published == 0


def test_listing_must_say_whether_it_makes_educational_claims() -> None:
    run = Run()

    def seo(ctx: dict, cfg: dict) -> dict:
        result = run.deliverable(ctx, LISTINGS, "LIST-000001", [])
        path = f"{LISTINGS}/LIST-000001.json"
        listing = run.drive.transport.read_json(path)
        del listing["introduced_educational_claims"]
        run.drive.transport.write_json(path, listing)
        return result

    result = run.go(**{"6_seo_assessment": seo})
    assert result.blocked_at == "10_authorized_implementation"
    assert "does not say whether" in result.block_reason
    assert run.published == 0


@pytest.mark.parametrize("status", ["cancelled", "rejected", "deferred"])
def test_stopped_initiative_does_not_run(status: str) -> None:
    run = Run()
    path = f"{INITIATIVES}/INIT-000001.json"
    run.drive.transport.write_json(path, {**make_valid_records()["initiative"], "status": status})
    result = run.go()
    assert result.blocked_at == ORDER[0]
    assert run.published == 0


@pytest.mark.parametrize("agent", ["agent-nonexistent", "agent-seo-marketplace"])
def test_missing_or_retired_agent_cannot_take_a_handoff(agent: str) -> None:
    registry = AgentRegistry.from_directory()
    agents = {a.agent_id: a for a in registry.list_agents()}
    if agent in agents:
        agents[agent] = replace(agents[agent], status="retired")
    handoff = {**make_valid_records()["agent-handoff"], "to_agent": agent}
    # An unknown ID is stopped by the schema, a retired one by the registry.
    with pytest.raises((SchemaValidationError, GovernanceViolationError)):
        HandoffService(registry=AgentRegistry(agents)).validate_handoff(handoff, caller=COS)


def test_unlisted_tool_action_is_denied() -> None:
    with pytest.raises(GovernanceViolationError, match="Default-deny"):
        GovernanceService().authorize("agent-product-innovation", "use_unlisted_tool")


def evidence() -> dict:
    return {
        **base_envelope("EVD-000009", "captured"),
        "source_type": "customer_review",
        "related_records": ["INIT-000001"],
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


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("\nstatus: active", "\nstatus: deprecated", "is deprecated"),
        ("    gate: mandatory_pass_verdict\n", "", "gate"),
    ],
    ids=["deprecated", "dropped-gate"],
)
def test_runner_refuses_an_invalid_pipeline(tmp_path, old: str, new: str, message: str) -> None:
    for name in ("workflows", "schemas", "skills"):
        shutil.copytree(REPO_ROOT / name, tmp_path / name)
    path = tmp_path / "workflows" / "end-to-end-product-pipeline.yaml"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(WorkflowError, match=message):
        WorkflowRunner(DriveMemoryClient(InMemoryTestDriveTransport()), pipeline_path=path)


@pytest.mark.parametrize(
    "status", ["blocked", "owner_action_required", "awaiting_approval", "completed", None]
)
def test_nothing_is_published_for_work_that_is_not_under_way(tmp_path: Path, status: str | None) -> None:
    drive = InMemoryTestDriveTransport(initial_files={})
    if status:
        drive.write_json("03 - Active Initiatives/INIT-000001.json", {"status": status})
    runner = WorkflowRunner(DriveMemoryClient(drive))
    with pytest.raises(PermissionDeniedError, match="nothing may be published"):
        runner._verify_approved_target("INIT-000001", f"{LISTINGS}/LIST-000001.json")
