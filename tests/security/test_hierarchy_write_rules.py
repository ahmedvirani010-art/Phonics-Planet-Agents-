"""C3: each write rule of the target hierarchy, allowed and refused. Not in force until the switch."""

from __future__ import annotations

from typing import Any

import pytest

from core.exceptions import PermissionDeniedError
from core.pipeline_profiles import CURRENT, PHASE_1, PROFILES, active_profile, profile_for
from core.write_policy import WritePolicy, check_handoff_route
from integrations.google_drive.drive_memory import InMemoryTestDriveTransport
from services.validation_service import ValidationService
from tests.fixtures import hierarchy as h
from tests.fixtures.hierarchy import (
    ARCHITECT,
    COS,
    DIRECTOR,
    LISTING,
    OLD,
    OLD_QA,
    PLANNED,
    QA,
    SPECIALISTS,
    TEACHING,
    World,
)

NEXT = {"record_version": 2}


def refused(world: World, agent: str, record: dict[str, Any], folder: str | None = None, match: str | None = None) -> None:
    """Refused, and no stored record changed."""
    before = world.files()
    with pytest.raises(PermissionDeniedError, match=match):
        world.write(agent, record, folder)
    assert world.files() == before


def test_the_target_rules_are_in_force():
    assert active_profile().workflow_id == PHASE_1 and active_profile().target
    assert WritePolicy(InMemoryTestDriveTransport()).profile.target
    assert not profile_for(CURRENT).target  # the old set stays for switching back
    assert profile_for("something-unknown").target  # unknown gets the strict set


def test_test_records_are_valid():
    kinds = {"INIT": "initiative", "QA": "quality-review"}
    for record in h.complete_release().values():
        ValidationService().validate_record(record, kinds.get(record["id"].split("-")[0], "deliverable"))


# --- P-6: only an active actor writes ---


@pytest.mark.parametrize("agent", [*OLD, *PLANNED, OLD_QA, "agent-unknown", ""])
def test_an_actor_that_is_not_active_writes_nothing(agent):
    world = World(h.initiative(), h.task(assignee=agent), h.handoff(DIRECTOR, agent))
    for record in (h.listing(created_by=agent), h.task(assignee=agent, **NEXT), h.handoff(DIRECTOR, agent, "accepted")):
        refused(world, agent, record, match="not an active actor")


# --- P-1: what the Director may assign ---


@pytest.mark.parametrize("agent", SPECIALISTS)
def test_director_assigns_to_each_report(agent):
    kind = {
        h.OPPORTUNITY: "opportunity_assessment", h.CUSTOMER: "customer_research",
        TEACHING: "instructional_blueprint", ARCHITECT: "product_specification",
        LISTING: "listing_draft", h.ANALYST: "performance_review",
    }[agent]
    case = h.deliverable("DELIV-000010", "opportunity_assessment", h.OPPORTUNITY)
    decided = h.decision(case, created_by=COS, approving_authority=COS)
    World(h.initiative(), case, decided).write(DIRECTOR, h.task(assignee=agent, deliverable_type=kind))


@pytest.mark.parametrize("agent", [QA, OLD_QA, COS, DIRECTOR, "owner", *PLANNED, *OLD, "agent-unknown"])
def test_director_assigns_to_nobody_else(agent):
    refused(World(h.initiative()), DIRECTOR, h.task(assignee=agent), match="active reports")


@pytest.mark.parametrize("status", ["identified", "awaiting_approval", "blocked", "completed", "cancelled", None])
def test_director_needs_an_approved_initiative(status):
    world = World(*([h.initiative(status)] if status else []))
    refused(world, DIRECTOR, h.task(), match="missing or not approved")


@pytest.mark.parametrize("changes", [
    {"author": COS}, {"status": "in_progress"}, {"status": "completed"}, {"deliverable_type": None},
])
def test_director_creates_only_a_plain_pending_task(changes):
    refused(World(h.initiative()), DIRECTOR, h.task(**changes))


@pytest.mark.parametrize("changes", [
    {"status": "blocked"}, {"status": "in_progress"}, {"due_date": "2027-01-01"}, {"reason": "Later"},
    {"input_refs": ["DELIV-000001"]}, {"dependencies": ["TASK-000009"]},
    {"assigned_to": TEACHING, "deliverable_type": "evidence"},
])
def test_director_reorders_pauses_and_reassigns(changes):
    start = h.task(**({"deliverable_type": "evidence"} if "assigned_to" in changes else {}))
    # An input it names must exist and be open to it (N2).
    named = h.deliverable(
        "DELIV-000001", "instructional_blueprint", TEACHING, classification="internal")
    World(h.initiative(), start, h.task(9, status="completed"), named).write(DIRECTOR, {**start, **changes, **NEXT})


@pytest.mark.parametrize("changes", [
    {"status": "completed"}, {"status": "cancelled"}, {"status": "quality_review"},
    {"status": "owner_action_required"}, {"objective": "Other"}, {"deliverables": ["X"]},
    {"acceptance_criteria": ["Less"]}, {"reviewer": DIRECTOR}, {"initiative_id": "INIT-000002"},
    {"deliverable_type": "listing_draft"}, {"created_by": COS}, {"assigned_to": QA},
    {"assigned_to": DIRECTOR}, {"exclusions": ["none"]},
])
def test_director_changes_nothing_else_on_a_task(changes):
    world = World(h.initiative(), h.task())
    refused(world, DIRECTOR, h.task(**{**changes, **NEXT}) if "created_by" not in changes else {**h.task(), **changes, **NEXT})


@pytest.mark.parametrize("held", [
    {"assignee": QA, "author": COS, "deliverable_type": "quality_review"}, {"assignee": COS, "author": COS},
    {"status": "completed"}, {"status": "cancelled"}, {"status": "owner_action_required"},
])
def test_director_leaves_closed_and_foreign_tasks_alone(held):
    start = h.task(**held)
    refused(World(h.initiative(), start), DIRECTOR, {**start, "assigned_to": ARCHITECT, "status": "in_progress", **NEXT})


def test_a_specialist_creates_no_task_and_cannot_rewrite_its_own():
    refused(World(h.initiative()), ARCHITECT, h.task(author=ARCHITECT))
    world = World(h.initiative(), h.task())
    world.write(ARCHITECT, h.task(status="in_progress", **NEXT))
    for field, value in {"input_refs": ["EVD-000001"], "reviewer": COS, "due_date": "2027-01-01", "reason": "x"}.items():
        refused(world, ARCHITECT, h.task(status="in_progress", record_version=3, **{field: value}), match=field)


# --- P-8: fallback of the Chief of Staff ---


def test_chief_of_staff_assigns_to_its_reports_and_past_them_only_with_a_reason():
    world = World(h.initiative())
    world.write(COS, h.task(1, DIRECTOR, COS, deliverable_type="executive_packet"))
    world.write(COS, h.task(2, QA, COS, deliverable_type="quality_review"))
    refused(world, COS, h.task(3, ARCHITECT, COS), match="reason")
    world.write(COS, h.task(3, ARCHITECT, COS, reason="Director unavailable"))
    for agent in (*PLANNED, *OLD, OLD_QA):
        refused(world, COS, h.task(4, agent, COS, reason="x"), match="not active")


def test_even_the_owner_cannot_give_work_to_a_role_that_is_not_active():
    refused(World(h.initiative()), "owner", h.task(1, PLANNED[0], "owner"), match="not active")


# --- P-2, P-3: handoffs ---


@pytest.mark.parametrize("sender,recipient", [
    (ARCHITECT, DIRECTOR), (ARCHITECT, COS), (DIRECTOR, ARCHITECT), (DIRECTOR, COS), (COS, DIRECTOR), (COS, QA),
])
def test_allowed_handoffs_are_sent_and_answered(sender, recipient):
    for answer in ("accepted", "rejected", "needs_revision"):
        world = World(h.initiative())
        world.write(sender, h.handoff(sender, recipient))
        world.write(recipient, h.handoff(sender, recipient, answer, **NEXT))


@pytest.mark.parametrize("sender,recipient", [
    (ARCHITECT, LISTING), (ARCHITECT, QA), (DIRECTOR, QA), (DIRECTOR, PLANNED[0]), (DIRECTOR, OLD[0]),
    (QA, COS), (QA, DIRECTOR), (COS, ARCHITECT), (DIRECTOR, "owner"),
])
def test_other_handoffs_are_refused(sender, recipient):
    refused(World(h.initiative()), sender, h.handoff(sender, recipient))
    with pytest.raises(PermissionDeniedError):
        check_handoff_route(sender, sender, recipient, PROFILES["product-lifecycle-phase-1"], h.switched_table())


def test_a_handoff_is_answered_only_by_its_recipient_and_only_its_status_changes():
    sent = h.handoff(ARCHITECT, DIRECTOR)
    for agent in (ARCHITECT, COS, LISTING, QA):
        refused(World(h.initiative(), sent), agent, {**sent, "status": "accepted", **NEXT})
    for change in ({"from_agent": LISTING}, {"outcome_summary": "Other"}, {"open_gaps": ["x"]}, {"to_agent": COS}):
        refused(World(h.initiative(), sent), DIRECTOR, {**sent, "status": "accepted", **NEXT, **change})
    done = {**sent, "status": "accepted"}
    refused(World(h.initiative(), done), DIRECTOR, {**done, "status": "rejected", **NEXT})
    refused(World(h.initiative(), done), ARCHITECT, {**done, "status": "submitted", "outcome_summary": "New", **NEXT})
    refused(World(h.initiative()), LISTING, sent, match="forge")


# --- P-4, P-5, P-9: one folder per writer ---

OUTPUT = {
    h.OPPORTUNITY: ("DELIV", "opportunity_assessment"), h.CUSTOMER: ("DELIV", "customer_research"),
    TEACHING: ("DELIV", "instructional_blueprint"), ARCHITECT: ("SPEC", "product_specification"),
    LISTING: ("LIST", "listing_draft"), h.ANALYST: ("DELIV", "performance_review"),
    DIRECTOR: ("DELIV", "executive_packet"),
}


@pytest.mark.parametrize("agent", OUTPUT)
def test_each_writer_stores_its_own_output_and_no_other(agent):
    for author, (prefix, kind) in OUTPUT.items():
        record = h.deliverable(f"{prefix}-000050", kind, agent, status="draft")
        world = World(h.initiative())
        if author == agent:
            world.write(agent, record)
            refused(World(h.initiative()), agent, record, f"{h.DELIVERABLES}/Marketing Campaigns")
        else:
            refused(world, agent, record)


def test_a_type_cannot_hide_in_the_writers_own_folder():
    record = h.deliverable("DELIV-000050", "performance_review", ARCHITECT, status="draft")
    refused(World(h.initiative()), ARCHITECT, record, h.FOLDER["SPEC"], match="is stored in")


def evidence(author: str) -> dict[str, Any]:
    return {
        **h.base_envelope("EVD-000001", "captured", author), "source_type": "test_table", "origin": "QA",
        "locator": "page 1", "finding": "Every word decodes.", "limitations": "None seen.",
    }


def test_qa_writes_only_in_its_folder_and_its_own_notes():
    world = World(h.initiative(), h.specification())
    world.write(QA, evidence(QA), h.REVIEWS)
    refused(world, QA, evidence(QA))  # 08
    refused(world, QA, {**h.specification(), "summary": "Better", **NEXT})
    for agent in (ARCHITECT, DIRECTOR, COS):
        refused(World(h.initiative()), agent, evidence(agent), h.REVIEWS)
    memory = "07 - Agent Working Memory"
    world.policy.check(QA, f"{memory}/Independent QA/notes.json", record={"text": "x"})
    with pytest.raises(PermissionDeniedError):
        world.policy.check(QA, f"{memory}/Product Architect/notes.json", record={"text": "x"})
    assert not any(world.policy.release_records(h.INITIATIVE)["outward"])


# --- G-5, G-8: who gives a verdict ---

NEW_TYPES = ("curriculum_alignment_qa", "specification_qa", "final_file_qa", "release_acceptance_qa")


@pytest.mark.parametrize("kind", ["educational_qa", "gtm_claim_qa", *NEW_TYPES])
def test_only_independent_qa_gives_a_verdict(kind):
    spec = h.specification()
    World(spec).write(QA, h.review(1, kind, spec))
    for agent in (COS, DIRECTOR, ARCHITECT):
        refused(World(spec), agent, h.review(1, kind, spec, reviewer=agent))
        refused(World(spec), agent, h.review(1, kind, spec))


def test_only_the_chief_of_staff_accepts_a_deliverable():
    pack = h.package(h.specification())
    World(pack).write(COS, h.review(1, "deliverable_qa", pack, reviewer=COS))
    for agent in (QA, DIRECTOR):
        refused(World(pack), agent, h.review(1, "deliverable_qa", pack, reviewer=agent))


def test_old_verdicts_count_only_for_their_two_types_and_before_the_switch():
    spec = h.specification()
    early = {"reviewer": OLD_QA, "created_at": "2026-11-30T00:00:00Z"}
    path = h.path_of(spec)
    world = World(spec, h.review(1, "educational_qa", spec, **early))
    assert world.policy.verify_deliverable_qa(path)["id"] == "QA-000001"
    late = World(spec, h.review(1, "educational_qa", spec, reviewer=OLD_QA))
    with pytest.raises(PermissionDeniedError, match="must be authored"):
        late.policy.verify_deliverable_qa(path)
    for kind in NEW_TYPES:
        with pytest.raises(PermissionDeniedError, match="must be authored"):
            World(spec, h.review(1, kind, spec, **early)).policy.verify_deliverable_qa(path, kind)
    changed = World({**spec, "summary": "New"}, h.review(1, "educational_qa", spec, **early))
    with pytest.raises(PermissionDeniedError, match="hash changed"):
        changed.policy.verify_deliverable_qa(path)


@pytest.mark.parametrize("verdict", ["fail", "needs_revision", "blocked"])
def test_every_verdict_but_pass_keeps_a_gate_shut(verdict):
    spec = h.specification()
    with pytest.raises(PermissionDeniedError):
        World(spec, h.review(1, "educational_qa", spec, verdict)).policy.verify_deliverable_qa(h.path_of(spec))


# --- G-10 again, for the new identity ---


@pytest.mark.parametrize("agent", [QA, "owner", COS, DIRECTOR, ARCHITECT])
def test_nobody_changes_an_issued_verdict_or_its_evidence(agent):
    spec, proof = h.specification(), evidence(QA)
    issued = h.review(1, "curriculum_alignment_qa", spec, "fail", cited_evidence=[{
        "record_id": proof["id"], "record_version": 1, "content_hash": h.ref(proof)["content_hash"]}])
    world = World(h.initiative(), spec)
    world.write(QA, proof, h.REVIEWS)
    world.write(QA, issued)
    refused(world, agent, {**issued, "verdict": "pass", **NEXT})
    refused(world, agent, {**issued, "ufli_deviations": [h.deviation(decision_ref="DEC-000001")], **NEXT})
    refused(world, agent, {**proof, "finding": "Other", **NEXT}, h.REVIEWS)
    for path in (h.path_of(issued), f"{h.REVIEWS}/EVD-000001.json"):
        with pytest.raises(PermissionDeniedError):
            world.policy.check_delete(path)


def test_a_new_pass_over_a_fail_needs_a_commission_from_the_chief_of_staff():
    spec = h.specification()
    failed = h.review(1, "specification_qa", spec, "fail")
    again = h.review(2, "specification_qa", spec, corrects=["QA-000001"], commission_task="TASK-000007")
    later = {"created_at": "2026-12-14T00:00:00Z", "related_records": ["QA-000001"], "deliverable_type": "quality_review"}
    World(spec, failed, h.task(7, QA, COS, **later)).write(QA, again)
    refused(World(spec, failed, h.task(7, QA, DIRECTOR, **later)), QA, again)
    refused(World(spec, failed, h.task(7, ARCHITECT, COS, **later)), QA, again)
    refused(World(spec, failed), QA, again)
    refused(World(spec, failed, h.task(7, QA, COS, **later)), QA, h.review(2, "specification_qa", spec))


# --- G-3: deviations ---


def deviating(entry: dict[str, Any] | None = None) -> tuple[dict, dict, World]:
    spec = h.specification()
    found = h.review(2, "curriculum_alignment_qa", spec, ufli_deviations=[entry or h.deviation()])
    return spec, found, World(
        spec, h.review(1, "educational_qa", spec), found, h.review(3, "specification_qa", spec)
    )


def test_a_deviation_with_a_bound_owner_decision_opens_the_gate():
    spec, found, world = deviating()
    with pytest.raises(PermissionDeniedError, match="has not decided"):
        world.policy.verify_specification(h.path_of(spec))
    world.put(h.decision(spec, found)).policy.verify_specification(h.path_of(spec))


@pytest.mark.parametrize("wrong", [
    {"approving_authority": COS}, {"status": "proposed"}, {"bound_refs": []}, "only_spec", "only_verdict",
    "other_spec", "old_version",
])
def test_any_other_decision_leaves_the_gate_shut(wrong):
    spec, found, world = deviating()
    record = h.decision(spec, found)
    if wrong == "only_spec":
        record["bound_refs"] = record["bound_refs"][:1]
    elif wrong == "only_verdict":
        record["bound_refs"] = record["bound_refs"][1:]
    elif wrong == "other_spec":
        record["bound_refs"][0]["record_id"] = "SPEC-000009"
    elif wrong == "old_version":
        record["bound_refs"][0]["content_hash"] = "b" * 64
    else:
        record |= wrong
    with pytest.raises(PermissionDeniedError):
        world.put(record).policy.verify_specification(h.path_of(spec))


def test_a_deviation_that_must_be_corrected_stays_shut_even_with_a_decision():
    spec, found, world = deviating(h.deviation(reviewer_disposition="correction_required"))
    with pytest.raises(PermissionDeniedError, match="corrected first"):
        world.put(h.decision(spec, found)).policy.verify_specification(h.path_of(spec))


def test_a_second_review_reuses_the_decision_only_for_the_same_deviation():
    spec, found, world = deviating()
    late = {"updated_at": "2026-12-20T00:00:00Z"}
    same = h.review(8, "curriculum_alignment_qa", spec, ufli_deviations=[h.deviation(decision_ref="DEC-000001")], **late)
    world.put(h.decision(spec, found), same).policy.verify_specification(h.path_of(spec))
    other = h.deviation(decision_ref="DEC-000001", location="page 3")
    world.put({**same, "ufli_deviations": [other]})
    with pytest.raises(PermissionDeniedError, match="page 3"):
        world.policy.verify_specification(h.path_of(spec))


# --- G-1, G-2, G-4: completion and release ---


def completing(records: dict[str, dict[str, Any]]) -> None:
    world = World(*records.values())
    # performance_review already counts as done, so start one step earlier.
    world.put(h.initiative("quality_review"))
    world.write(COS, h.initiative("completed", **NEXT))


def test_a_complete_release_completes():
    completing(h.complete_release())


@pytest.mark.parametrize("missing", [k for k in h.complete_release() if k != "initiative"])
def test_completion_is_refused_when_one_record_is_missing(missing):
    records = h.complete_release()
    del records[missing]
    with pytest.raises(PermissionDeniedError):
        completing(records)


@pytest.mark.parametrize("edited", ["spec", "manifest", "listing", "package"])
def test_completion_is_refused_when_a_record_changed_after_its_review(edited):
    records = h.complete_release()
    records[edited] = {**records[edited], "summary": "Changed later"}
    with pytest.raises(PermissionDeniedError):
        completing(records)


def test_claims_qa_runs_even_when_the_author_declares_no_claim():
    records = h.complete_release()
    assert records["listing"]["introduced_educational_claims"] == []
    del records["gtm_claim_qa"]
    with pytest.raises(PermissionDeniedError, match="gtm_claim_qa"):
        completing(records)


def package_check(*extra: dict[str, Any], pack: dict[str, Any] | None = None, **parts: Any) -> None:
    records = {**h.complete_release(), **parts}
    if pack is not None:
        records["package"] = pack
    World(*records.values(), *extra).policy.check_package(h.INITIATIVE)


def test_an_archived_draft_beside_a_package_is_ignored_and_a_live_one_blocks():
    package_check()
    package_check(h.listing("LIST-000002", status="archived"))
    with pytest.raises(PermissionDeniedError, match="leaves out LIST-000002"):
        package_check(h.listing("LIST-000002", status="draft"))


def test_a_package_names_exactly_what_is_current():
    r = h.complete_release()
    three = (r["spec"], r["manifest"], r["listing"])
    package_check(pack=h.package(*three, r["educational_qa"]))
    old = {**r["listing"], "summary": "Earlier"}
    retired = h.listing("LIST-000002", status="archived")
    for pack, extra in (
        (h.package(*three[:2]), ()), (h.package(*three, bound_refs=[]), ()), (h.package(*three[:2], old), ()),
        (h.package(*three, h.listing("LIST-000009")), ()), (h.package(*three, retired), (retired,)),
        (h.package(*three), (h.package(*three, rec_id="DELIV-000009"),)),
    ):
        with pytest.raises(PermissionDeniedError):
            package_check(*extra, pack=pack)


def test_the_director_must_list_the_records_when_it_submits_a_package():
    pack = h.package(h.specification())
    World(h.initiative()).write(DIRECTOR, pack)
    del pack["bound_refs"]
    refused(World(h.initiative()), DIRECTOR, pack, match="bound_refs")


# --- G-9 and every "no" of the Director ---


@pytest.mark.parametrize("agent", [DIRECTOR, *SPECIALISTS, QA])
@pytest.mark.parametrize("changes", [
    {"status": "blocked"}, {"status": "cancelled"}, {"status": "deferred"}, {"priority_score": 1},
    {"assigned_agents": []}, {"acceptance_criteria": ["Less"]}, {"title": "x"}, {"evidence_refs": ["EVD-000009"]},
])
def test_only_the_chief_of_staff_or_owner_changes_an_initiative(agent, changes):
    refused(World(h.initiative()), agent, h.initiative(**{**changes, **NEXT}))


def test_the_chief_of_staff_changes_an_initiative():
    World(h.initiative()).write(COS, h.initiative("blocked", **NEXT))


def test_every_no_of_the_director():
    r = h.complete_release()
    case = h.deliverable("DELIV-000060", "opportunity_assessment", h.OPPORTUNITY, status="draft")
    dec = h.decision(created_by=COS, approving_authority=COS)
    world = World(*r.values(), case, dec)
    knowledge = {**h.base_envelope("KB-000001", "active", DIRECTOR), "statement": "x"}
    request = {**h.base_envelope("APR-000001", "pending", DIRECTOR), "scope": "x", "target_record_id": "SPEC-000001"}
    for record, folder in (
        ({**r["spec"], "summary": "x", **NEXT}, None), ({**case, "summary": "x", **NEXT}, None),
        ({**dec, "rationale": "x", **NEXT}, None), (h.decision(rec_id="DEC-000002", created_by=DIRECTOR), None),
        ({**r["listing"], "status": "accepted", **NEXT}, None), ({**r["listing"], "status": "rejected", **NEXT}, None),
        (knowledge, "02 - Shared Business Knowledge/Product Intelligence"),
        (request, "05 - Decisions and Approvals/Owner Approval Queue"),
        ({**request, "status": "approved", "approved_by": "owner"}, "05 - Decisions and Approvals/Owner Approval Queue"),
    ):
        refused(world, DIRECTOR, record, folder)


@pytest.mark.parametrize(("status", "verdict", "stands"), [
    ("provisional", "pass", False), (None, "pass", False), ("review_due", "pass", False),
    ("validated", "pass", True), ("authoritative", "pass", True), ("provisional", "blocked", True),
])
def test_qa_passes_only_by_a_validated_standard(status, verdict, stands):
    """SIM-F41p."""
    spec = h.specification()
    world = World(h.initiative(), spec)
    if status:
        world.transport.write_json(
            "02 - Shared Business Knowledge/KB-000001.json", {"id": "KB-000001", "validation_status": status})
    verdict = h.review(1, "educational_qa", spec, verdict, evidence_refs=["KB-000001"])
    world.write(QA, verdict) if stands else refused(world, QA, verdict)


def test_a_contract_without_target_rights_gives_none():
    from core.exceptions import GovernanceViolationError
    from core.review_scope import layers_in_force
    from core.write_policy import load_contract

    contract = load_contract()
    before = layers_in_force(contract, False)
    assert before == contract["drive_layers"] != layers_in_force(contract)
    later = layers_in_force({**contract, "from_switch": {}}, True)
    assert not any(set(roles) - {"chief_of_staff", "owner"} for roles in later.values())
    with pytest.raises(GovernanceViolationError):
        layers_in_force({"drive_layers": contract["drive_layers"]}, True)
