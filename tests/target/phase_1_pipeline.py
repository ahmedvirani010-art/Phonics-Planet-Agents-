"""The Phase 1 pipeline end to end on synthetic data. Runs only inside a switched copy.

``tests/integration/test_target_pipeline.py`` makes the copy and starts this file there.
Every record is written by its stage owner through the governed client. Nothing is published.
"""

from __future__ import annotations

import copy
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
import yaml

from core.agent_registry import AgentRegistry
from core.canonical import canonical_content_hash
from core.exceptions import GovernanceViolationError, PermissionDeniedError, WorkflowError
from core.pipeline_profiles import CURRENT, PHASE_1, PHASE_2, active_profile, pipeline_file
from core.workflow_engine import WorkflowEngine
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from scripts.workflow.runner import REPO_ROOT, WorkflowRunner
from services.memory_service import MASTER_INDEX_PATH
from tests.fixtures import hierarchy as h
from tests.fixtures.records import make_valid_records, signed

ORDER = list(active_profile().order)
OPTIONAL = {"0s_stop_confirmation", "7_aeo_assessment"}
MAIN = [s for s in ORDER if s not in OPTIONAL]
QUEUE = "05 - Decisions and Approvals/Owner Approval Queue"
SPEC_ACTION, PUBLISH = "commit_product_investment", "publish_live_listing"
CONTENT = {
    "opportunity_assessment": {"options": ["Build", "Stop"], "recommendation": "Build", "assumptions": ["x"]},
    "instructional_blueprint": {
        "learner": "K", "objective": "Blend", "taught_patterns": ["a"], "items": ["sat"],
        "adult_script": "Say it.", "originality": "Own work",
    },
    "customer_research": {"personas": ["Parent"], "pains": ["Stalls"], "limitations": ["Synthetic"]},
    "performance_review": {"period": "30 days", "findings": ["none"], "limitations": ["small sample"]},
}


class Run:
    """One initiative. Each handler does what its stage owner would do, once per call."""

    def __init__(self, initiative: dict[str, Any] | None = None) -> None:
        self.drive = DriveMemoryClient(
            InMemoryTestDriveTransport(initial_files={MASTER_INDEX_PATH: {"schema_version": "1.0.0"}})
        )
        self.authority = self.drive.enforcer.auth_authority
        self.calls: list[str] = []
        self.published = 0
        self.number = 0
        self.verdicts: dict[str, Any] = {}
        self.deviations: list[dict[str, Any]] = []
        self.spec_expires = datetime.now(UTC) + timedelta(days=60)
        self.save(h.COS, initiative or h.initiative())
        self.save(h.COS, h.task(1, h.DIRECTOR, h.COS, deliverable_type="executive_packet"))

    # --- storage ---

    def stored(self, record_id: str) -> dict[str, Any] | None:
        for path in self.drive.transport.list_paths(""):
            if path.endswith(f"/{record_id}.json"):
                return self.drive.transport.read_json(path)
        return None

    def save(self, agent: str, record: dict[str, Any], folder: str | None = None) -> dict[str, Any]:
        """Create the record, or write its next version, through the governed client."""
        prefix = record["id"].split("-")[0]
        schema = {
            "INIT": "initiative", "TASK": "task", "HOF": "agent-handoff", "DEC": "decision",
            "EVD": "evidence", "QA": "quality-review", "APR": "approval",
        }.get(prefix, "deliverable")
        principal = self.authority.issue_principal(agent, assigned_initiatives={h.INITIATIVE})
        folder = folder or (QUEUE if prefix == "APR" else h.path_of(record).rsplit("/", 1)[0])
        held = self.stored(record["id"])
        if held is None:
            self.drive.create_record(folder, schema, record, principal=principal)
        else:
            version = held["record_version"]
            self.drive.update_record(
                folder, schema, record["id"], {**record, "record_version": version + 1}, version,
                principal=principal,
            )
        return self.stored(record["id"])

    def edit(self, record_id: str, **changes: Any) -> dict[str, Any]:
        """The author writes a new version."""
        held = self.stored(record_id)
        return self.save(held["created_by"], {**held, **changes})

    def next(self, prefix: str) -> str:
        self.number += 1
        return f"{prefix}-{self.number:06}"

    def made(self, record: dict[str, Any], *cited: str) -> dict[str, Any]:
        if cited:
            record["bound_refs"] = [h.ref(self.stored(i)) for i in cited]
        if (kind := record["deliverable_type"]) in CONTENT:
            record["content"] = CONTENT[kind]
        return self.save(record["created_by"], record)

    # --- what each stage does ---

    def handoff(self, sender: str, recipient: str) -> None:
        self.save(sender, h.handoff(sender, recipient, id=self.next("HOF")))

    def assessment(self, *cited: str) -> None:
        self.made(h.deliverable("DELIV-000010", "opportunity_assessment", h.OPPORTUNITY), *cited)

    def decide(self, *cited: str) -> None:
        record = h.decision(
            *(self.stored(i) for i in cited), rec_id=self.next("DEC"), created_by=h.COS, owner=h.COS,
            approving_authority=h.COS, related_records=[h.INITIATIVE, *cited],
        )
        if not cited:
            del record["bound_refs"]
        self.save(h.COS, record)

    def research(self) -> None:
        evidence = {**make_valid_records()["evidence"], "related_records": [h.INITIATIVE]}
        self.save(h.CUSTOMER, evidence)
        self.made(h.deliverable("DELIV-000011", "customer_research", h.CUSTOMER))

    def specify(self) -> None:
        note = f"Version for blueprint {self.stored('DELIV-000012')['record_version']}, {self.number}"
        self.made(h.specification(summary=note), "DELIV-000012")

    def review(self, stage: str, kind: str, target: str, agent: str = h.QA) -> None:
        verdict = self.verdicts.get(kind, "pass")
        if isinstance(verdict, list):
            verdict = verdict.pop(0) if verdict else "pass"
        if verdict is None:
            return
        record = h.review(int(self.next("QA")[3:]), kind,
                          self.stored(target), verdict, agent)
        record["updated_at"] = datetime.now(UTC).isoformat()
        if kind == "curriculum_alignment_qa":
            record["ufli_deviations"] = copy.deepcopy(self.deviations)
        self.save(agent, record)

    def build_decision(self) -> None:
        if self.deviations:
            found = max(
                (self.drive.transport.read_json(p) for p in self.drive.transport.list_paths(h.REVIEWS)),
                key=lambda q: (q["review_type"] == "curriculum_alignment_qa", q["id"]),
            )
            self.save("owner", h.decision(self.stored("SPEC-000001"), found, rec_id=self.next("DEC")))
        self.decide("SPEC-000001")

    def approve(self, target: str, action: str, expires: datetime) -> str:
        record = self.stored(target)
        scope, stage, _ = self.drive.enforcer_actions[action]
        approval = {
            **make_valid_records()["approval"], "id": self.next("APR"), "scope": scope,
            "authorized_action": action, "approval_stage": stage, "target_record_id": target,
            "target_record_version": record["record_version"],
            "target_content_hash": canonical_content_hash(record), "expires_at": expires.isoformat(),
        }
        self.save("owner", signed(approval))
        return approval["id"]

    def finalise(self) -> None:
        self.made(h.listing(summary=f"Final {self.number}"), "DELIV-000001", "SPEC-000001")
        if self.stored("AEO-000001"):
            aeo = h.deliverable("AEO-000001", "aeo_content", h.LISTING, introduced_educational_claims=[])
            aeo["content"] = {"questions": ["Q?"]}
            self.made(aeo, "DELIV-000001")

    def draft_aeo(self) -> None:
        aeo = h.deliverable("AEO-000001", "aeo_content", h.LISTING, introduced_educational_claims=[])
        aeo["content"] = {"questions": ["Q?"]}
        self.made(aeo)

    def outward(self) -> list[str]:
        return [i for i in ("LIST-000001", "AEO-000001") if self.stored(i)]

    def assemble(self) -> None:
        names = ["SPEC-000001", "DELIV-000001", *self.outward()]
        self.save(h.DIRECTOR, h.package(*(self.stored(n) for n in names)))
        self.handoff(h.DIRECTOR, h.COS)

    def publish(self) -> dict[str, Any]:
        self.published += 1
        return {"execution_outcome": "succeeded", "external_ref": "SYNTHETIC-RECEIPT"}

    def performance(self) -> None:
        self.made(h.deliverable("DELIV-000013", "performance_review", h.ANALYST))

    def work(self, stage: str) -> dict[str, Any] | None:
        path = f"{h.FOLDER['LIST']}/LIST-000001.json"
        steps = {
            "0_commercial_screening": self.assessment,
            "0g_screening_decision": lambda: self.handoff(h.DIRECTOR, h.COS),
            "1_customer_research": self.research,
            "2_opportunity_assessment": lambda: self.assessment("DELIV-000011"),
            "3_commercial_validation": lambda: self.decide("DELIV-000010", "DELIV-000011"),
            "3a_instructional_design": lambda: self.made(
                h.deliverable("DELIV-000012", "instructional_blueprint", h.TEACHING)),
            "4_product_specification": self.specify,
            "5_independent_educational_qa": lambda: [
                self.review(stage, kind, "SPEC-000001") for kind in h.SPEC_CHECKS] and None,
            "5g_build_decision": self.build_decision,
            "5h_owner_specification_approval": lambda: self.approve(
                "SPEC-000001", SPEC_ACTION, self.spec_expires) and None,
            "6_seo_assessment": lambda: self.made(h.listing(status="draft"), "SPEC-000001"),
            "7_aeo_assessment": self.draft_aeo,
            "6b_product_build": lambda: None,
            "6c_file_manifest": lambda: self.made(h.manifest(summary=f"Files {self.number}"), "SPEC-000001"),
            "6d_final_file_qa": lambda: self.review(stage, "final_file_qa", "DELIV-000001"),
            "6e_listing_finalisation": self.finalise,
            "8b_gtm_educational_claim_qa": lambda: [
                self.review(stage, "gtm_claim_qa", i) for i in self.outward()] and None,
            "8bp_package_assembly": self.assemble,
            "8br_package_acceptance_qa": lambda: self.review(stage, "release_acceptance_qa", "DELIV-000002"),
            "8c_cos_deliverable_qa": lambda: self.review(stage, "deliverable_qa", "DELIV-000002", h.COS),
            "9_owner_approval": lambda: {
                "approval_id": self.approve("LIST-000001", PUBLISH, datetime.now(UTC) + timedelta(days=1)),
                "authorized_action": PUBLISH, "target_path": path,
            },
            "10_authorized_implementation": self.publish,
            "11_performance_review": self.performance,
            "11g_review_validation": lambda: None,
        }
        result = steps[stage]()
        return result if isinstance(result, dict) and "id" not in result else {}

    def go(self, resume: bool = False, optional: set[str] | None = None, now=None, **changed: Any):
        def handler(stage: str):
            def call(ctx: dict, cfg: dict):
                self.calls.append(stage)
                return changed[stage]() if stage in changed else self.work(stage)
            return call

        self.calls = []
        return WorkflowRunner(self.drive).run(
            h.INITIATIVE, {s: handler(s) for s in ORDER}, conditional_stages=optional or set(),
            resume=resume, now=now,
        )


@pytest.fixture
def run(monkeypatch):
    from scripts.governance import enforcer

    monkeypatch.setattr(
        DriveMemoryClient, "enforcer_actions", enforcer.OWNER_APPROVAL_ACTIONS, raising=False
    )
    return Run()


def wait(what: str):
    return lambda: {"waiting_for": what}


# --- the switched state itself ---


def test_the_switch_leaves_nine_active_and_two_planned_roles():
    status = {a.agent_id: a.status for a in AgentRegistry.from_directory().list_agents()}
    assert {a for a, s in status.items() if s == "active"} == {h.COS, h.DIRECTOR, h.QA, *h.SPECIALISTS}
    assert {a for a, s in status.items() if s == "planned"} == set(h.PLANNED)
    assert {a for a, s in status.items() if s == "deprecated"} == set(h.OLD)


def test_only_the_phase_1_pipeline_loads():
    assert active_profile().workflow_id == PHASE_1
    WorkflowEngine().load_and_validate(REPO_ROOT / pipeline_file(PHASE_1))
    for other in (CURRENT, PHASE_2):
        with pytest.raises(WorkflowError):
            WorkflowEngine().load_and_validate(REPO_ROOT / pipeline_file(other))


RAW = yaml.safe_load((REPO_ROOT / pipeline_file()).read_text(encoding="utf-8"))


@pytest.mark.parametrize("stage", ORDER)
@pytest.mark.parametrize("damage", ["removed", "other-owner", "bypassed"])
def test_a_damaged_pipeline_file_is_refused(stage, damage):
    raw = copy.deepcopy(RAW)
    found = next(s for s in raw["stages"] if s["stage"] == stage)
    if damage == "removed":
        raw["stages"].remove(found)
        for other in raw["stages"]:
            other["depends_on"] = [d for d in other.get("depends_on", []) if d != stage]
    elif damage == "other-owner":
        found["owner"] = h.LISTING if found["owner"] != h.LISTING else h.ARCHITECT
    elif not found.get("depends_on"):
        return  # the first stage waits for nothing
    else:
        found["depends_on"] = []
    with pytest.raises(WorkflowError):
        WorkflowEngine().validate_definition(raw)


# --- complete runs ---


@pytest.mark.parametrize("optional", [set(), {"7_aeo_assessment"}], ids=["listing", "listing-and-aeo"])
def test_phase_1_runs_from_idea_to_review_without_stage_8(run, optional):
    result = run.go(optional=optional)
    assert result.block_reason is None and result.waiting_at is None
    assert result.completed_stages == [s for s in ORDER if s not in OPTIONAL - optional]
    assert not any(s.startswith("8_") for s in ORDER)
    assert run.published == 1


def test_a_completed_run_may_complete_the_initiative(run):
    assert run.go().block_reason is None
    for status in ("quality_review", "completed"):
        run.save(h.COS, {**run.stored(h.INITIATIVE), "status": status})
    early = Run()
    early.go(**{"8c_cos_deliverable_qa": wait("CoS")})
    early.save(h.COS, {**early.stored(h.INITIATIVE), "status": "quality_review"})
    with pytest.raises(PermissionDeniedError):
        early.save(h.COS, {**early.stored(h.INITIATIVE), "status": "completed"})


# --- G-6: stop for days, resume ---


@pytest.mark.parametrize("stage", [
    "5h_owner_specification_approval", "6b_product_build", "6d_final_file_qa", "9_owner_approval",
    "11_performance_review", "11g_review_validation",
])
def test_a_run_waits_and_resumes_without_repeating_work(run, stage):
    first = run.go(**{stage: wait("someone")})
    assert (first.waiting_at, first.waiting_for, first.block_reason) == (stage, "someone", None)
    result = run.go(resume=True)
    assert result.block_reason is None and result.completed_stages == MAIN
    assert run.calls == MAIN[MAIN.index(stage):]
    assert run.published == 1


def test_a_hold_of_the_director_is_not_read_as_an_advance(run):
    def hold():
        run.handoff(h.DIRECTOR, h.COS)
        return {"waiting_for": "hold until spring"}

    assert run.go(**{"0g_screening_decision": hold}).waiting_at == "0g_screening_decision"
    again = run.go(resume=True, **{"0g_screening_decision": hold})
    assert again.waiting_at == "0g_screening_decision"
    assert run.calls == ["0g_screening_decision"]


def test_a_confirmed_stop_ends_the_run(run):
    def stop():
        run.save(h.COS, h.decision(
            rec_id="DEC-000900", created_by=h.COS, owner=h.COS, approving_authority=h.COS,
            related_records=[h.INITIATIVE], position="stop", bound_refs=[h.ref(run.stored("DELIV-000010"))],
        ))
        return {}

    result = run.go(optional={"0s_stop_confirmation"}, **{"0s_stop_confirmation": stop})
    assert result.blocked_at == "1_customer_research" and "decided to stop" in result.block_reason


def test_a_checkpoint_is_not_proof(run):
    run.go(**{"5_independent_educational_qa": wait("QA")})
    principal = run.authority.issue_principal(h.COS, assigned_initiatives={h.INITIATIVE})
    run.drive.save_checkpoint(
        f"pipeline-{h.INITIATIVE}-5_independent_educational_qa",
        {"initiative_id": h.INITIATIVE, "stage": "5_independent_educational_qa", "status": "completed"},
        principal=principal,
    )
    run.go(resume=True)
    assert run.calls[0] == "5_independent_educational_qa"


@pytest.mark.parametrize("record,first", [
    ("DELIV-000011", "2_opportunity_assessment"), ("DELIV-000012", "4_product_specification"),
    ("SPEC-000001", "5_independent_educational_qa"), ("DELIV-000001", "6d_final_file_qa"),
    ("LIST-000001", "8b_gtm_educational_claim_qa"), ("DELIV-000002", "8br_package_acceptance_qa"),
])
def test_a_record_changed_during_a_wait_sends_the_run_back(run, record, first):
    run.go(**{"9_owner_approval": wait("owner")})
    run.edit(record, summary="Changed while waiting")
    result = run.go(resume=True)
    assert run.calls[0] == first
    assert result.block_reason is None, result.block_reason
    assert run.published == 1


def test_a_changed_specification_repeats_everything_that_rests_on_it(run):
    run.go(**{"9_owner_approval": wait("owner")})
    run.edit("SPEC-000001", summary="Changed while waiting")
    run.go(resume=True)
    assert run.calls == MAIN[MAIN.index("5_independent_educational_qa"):]


# --- gates: a missing, failed, blocked or stale proof stops the run ---

GATES = {
    "educational_qa": "5_independent_educational_qa",
    "curriculum_alignment_qa": "5_independent_educational_qa",
    "specification_qa": "5_independent_educational_qa",
    "final_file_qa": "6d_final_file_qa",
    "gtm_claim_qa": "8b_gtm_educational_claim_qa",
    "release_acceptance_qa": "8br_package_acceptance_qa",
    "deliverable_qa": "8c_cos_deliverable_qa",
}
RETURNS = {
    "final_file_qa": "6b_product_build", "gtm_claim_qa": "6e_listing_finalisation",
    "release_acceptance_qa": "8bp_package_assembly", "deliverable_qa": "8bp_package_assembly",
}


@pytest.mark.parametrize("kind", GATES)
@pytest.mark.parametrize("verdict", [None, "fail", "needs_revision", "blocked"])
def test_every_check_is_needed(run, kind, verdict):
    run.verdicts[kind] = verdict
    result = run.go()
    assert result.blocked_at == GATES[kind] and run.published == 0
    returns = RETURNS.get(kind, "4_product_specification")
    assert result.return_to == (returns if verdict in {"fail", "needs_revision"} else None)


@pytest.mark.parametrize("kind", GATES)
def test_failed_work_goes_back_is_corrected_and_checked_again(run, kind):
    run.verdicts[kind] = ["needs_revision"]
    failed = run.go()
    result = run.go(resume=True)
    assert run.calls[0] == failed.return_to
    assert result.block_reason is None, result.block_reason
    assert run.published == 1


def test_after_two_failures_the_chief_of_staff_decides(run):
    run.verdicts["final_file_qa"] = ["fail", "fail"]
    run.go()
    run.go(resume=True)
    stuck = run.go(resume=True)
    assert stuck.blocked_at == "6b_product_build" and "DECISION REQUIRED" in stuck.block_reason


@pytest.mark.parametrize("stage", ["5h_owner_specification_approval", "9_owner_approval"])
def test_no_signature_no_progress(run, stage):
    result = run.go(**{stage: dict})
    assert result.blocked_at == stage and run.published == 0


def test_the_build_waits_for_a_valid_approval_of_the_exact_specification(run):
    def other_action():
        run.approve("SPEC-000001", "spend_money", run.spec_expires)

    result = run.go(**{"5h_owner_specification_approval": other_action})
    assert result.blocked_at == "5h_owner_specification_approval"
    assert "OWNER ACTION REQUIRED" in result.block_reason
    run.spec_expires = datetime.now(UTC) - timedelta(minutes=1)
    assert run.go(resume=True).blocked_at == "5h_owner_specification_approval"


def test_an_expired_specification_approval_stops_the_build_but_not_the_later_review(run):
    # The clock below stands in for days of waiting.
    run.spec_expires = datetime.now(UTC) + timedelta(seconds=30)
    run.go(**{"6b_product_build": wait("files")})
    from scripts.workflow import runner as module

    gate = WorkflowRunner(run.drive)
    later = datetime.now(UTC) + timedelta(days=3)
    with pytest.raises((PermissionDeniedError, GovernanceViolationError), match="OWNER ACTION"):
        gate._verify_specification_approval(h.INITIATIVE, now=later)
    run.spec_expires = datetime.now(UTC) + timedelta(seconds=60)
    assert module.WorkflowRunner is WorkflowRunner
    done = run.go(resume=True)
    assert done.block_reason is None
    gate._verify_specification_approval(h.INITIATIVE, now=later)


def test_an_agent_cannot_sign_for_the_owner(run):
    run.go(**{"5h_owner_specification_approval": wait("owner")})
    spec = run.stored("SPEC-000001")
    forged = {
        **make_valid_records()["approval"], "id": "APR-000800", "target_record_id": spec["id"],
        "authorized_action": SPEC_ACTION, "target_record_version": spec["record_version"],
        "target_content_hash": canonical_content_hash(spec),
    }
    for agent in (h.COS, h.DIRECTOR, h.ARCHITECT, h.QA):
        with pytest.raises((PermissionDeniedError, GovernanceViolationError)):
            run.save(agent, {**forged, "created_by": agent})


@pytest.mark.parametrize("decided", [True, False])
def test_a_deviation_needs_the_owner(run, decided):
    run.deviations = [h.deviation()]
    changed = {} if decided else {"5g_build_decision": lambda: run.decide("SPEC-000001")}
    result = run.go(**changed)
    assert result.blocked_at == (None if decided else "5g_build_decision")
    assert run.published == int(decided)


@pytest.mark.parametrize("stage", ["2_opportunity_assessment", "3_commercial_validation", "4_product_specification",
                                   "5g_build_decision", "6_seo_assessment", "6c_file_manifest",
                                   "6e_listing_finalisation"])
def test_output_that_does_not_name_its_sources_is_refused(run, stage):
    made, decide = run.made, run.decide

    def careless():
        run.made = lambda record, *cited: made(record)
        run.decide = lambda *cited: decide()
        run.work(stage)
        return {}

    result = run.go(**{stage: careless})
    assert result.blocked_at == stage, result.block_reason


@pytest.mark.parametrize("stage", [s for s in MAIN if s not in {
    "0g_screening_decision", "6b_product_build", "10_authorized_implementation", "11g_review_validation"}])
def test_a_stage_that_leaves_nothing_behind_is_refused(run, stage):
    result = run.go(**{stage: dict})
    # The first assessment satisfies stage 2 only if it names the new customer brief.
    assert result.blocked_at == stage
    assert run.published == int(stage == "11_performance_review")


def test_a_role_that_fails_or_is_missing_stops_the_run(run):
    def broken():
        raise TimeoutError("no answer")

    result = run.go(**{"3a_instructional_design": broken})
    assert result.blocked_at == "3a_instructional_design" and "TimeoutError" in result.block_reason
    assert run.go(resume=True).block_reason is None


def test_a_stopped_initiative_does_no_more_work(run):
    run.go(**{"6b_product_build": wait("files")})
    run.save(h.COS, {**run.stored(h.INITIATIVE), "status": "cancelled"})
    assert "cancelled" in run.go(resume=True).block_reason and run.calls == []


def test_an_old_checked_record_is_not_enough_for_release(run):
    """Every release record is checked again at stage 10, whatever the approval names."""
    def approve_spec():
        return {
            "approval_id": run.approve("SPEC-000001", PUBLISH, datetime.now(UTC) + timedelta(days=1)),
            "authorized_action": PUBLISH, "target_path": h.path_of(h.specification()),
        }

    result = run.go(**{"9_owner_approval": approve_spec})
    assert result.blocked_at == "10_authorized_implementation" and run.published == 0
