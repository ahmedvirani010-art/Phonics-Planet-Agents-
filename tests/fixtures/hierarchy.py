"""The target hierarchy as it will be after the switch, on made-up records. Nothing here is live."""

from __future__ import annotations

import copy
from dataclasses import replace
from typing import Any

from core.agent_actions import ActionTable
from core.canonical import canonical_content_hash
from core.pipeline_profiles import PHASE_1, PROFILES, Profile
from core.write_policy import WritePolicy, load_agent_tools
from integrations.google_drive.drive_memory import InMemoryTestDriveTransport
from tests.fixtures.records import base_envelope

COS = "agent-chief-of-staff"
DIRECTOR = "agent-product-director"
QA = "agent-independent-qa"
OLD_QA = "skill-educational-quality-assurance"
OPPORTUNITY = "agent-opportunity-intelligence"
CUSTOMER = "agent-customer-intelligence"
TEACHING = "agent-instructional-intelligence"
ARCHITECT = "agent-product-architect"
LISTING = "agent-seo-aeo-listing-optimizer"
ANALYST = "agent-performance-analyst"
SPECIALISTS = (OPPORTUNITY, CUSTOMER, TEACHING, ARCHITECT, LISTING, ANALYST)
OLD = (
    "agent-product-innovation", "agent-seo-marketplace", "agent-aeo-brand-authority",
    "agent-faceless-marketing",
)
PLANNED = ("agent-development", "agent-content-distribution")
SWITCH = "2026-12-01T00:00:00+00:00"

INITIATIVE = "INIT-000001"
WORK = "03 - Active Initiatives"
DELIVERABLES = "09 - Business Deliverables"
REVIEWS = f"{DELIVERABLES}/Quality Assurance"
DECISIONS = "05 - Decisions and Approvals/Decision Ledger"
FOLDER = {
    "SPEC": f"{DELIVERABLES}/Product Specifications",
    "LIST": f"{DELIVERABLES}/Listing Recommendations",
    "AEO": f"{DELIVERABLES}/Marketing Content",
    "MKT": f"{DELIVERABLES}/Marketing Content",
    "QA": REVIEWS,
    "DEC": DECISIONS,
    "EVD": "08 - Research and Evidence",
    "TASK": WORK,
    "HOF": WORK,
    "INIT": WORK,
}


def switched_table() -> ActionTable:
    """The action table with the statuses and reporting lines of the switch."""
    table = ActionTable.load()
    rows = copy.deepcopy(dict(table.rows))
    rows[CUSTOMER]["actions"].append("create_deliverable_draft")
    managers = {**table.reports_to, **dict.fromkeys(SPECIALISTS, DIRECTOR)}
    return replace(
        table,
        rows=rows,
        reports_to=managers,
        active=frozenset({"owner", COS, DIRECTOR, QA, *SPECIALISTS}),
    )


def switched_tools() -> dict[str, Any]:
    tools = copy.deepcopy(load_agent_tools())
    tools[CUSTOMER]["authorized_tools"]["google_drive"]["scope"].append(
        f"{DELIVERABLES}/Customer Research/"
    )
    return tools


def path_of(record: dict[str, Any], folder: str | None = None) -> str:
    prefix = record["id"].split("-")[0]
    folder = folder or (prefix != "TASK" and {
        "product_file_manifest": f"{DELIVERABLES}/File Manifests",
        "executive_packet": f"{DELIVERABLES}/Release Packages",
        "instructional_blueprint": f"{DELIVERABLES}/Instructional Blueprints",
        "opportunity_assessment": f"{DELIVERABLES}/Opportunity Assessments",
        "customer_research": f"{DELIVERABLES}/Customer Research",
        "performance_review": f"{DELIVERABLES}/Performance Reviews",
    }.get(str(record.get("deliverable_type")))) or FOLDER[prefix]
    return f"{folder}/{record['id']}.json"


def stored_files(transport: Any) -> dict[str, Any]:
    return {p: copy.deepcopy(transport.read_json(p)) for p in transport.list_paths("")}


class World:
    """Stored records plus the write rules of one pipeline."""

    def __init__(self, *records: dict[str, Any], profile: Profile = PROFILES[PHASE_1]) -> None:
        self.transport = InMemoryTestDriveTransport(
            initial_files={path_of(r): r for r in copy.deepcopy(records)}
        )
        self.policy = WritePolicy(
            self.transport, switched_tools(), profile=profile, table=switched_table(),
            switch_date=SWITCH,
        )

    def files(self) -> dict[str, Any]:
        return stored_files(self.transport)

    def put(self, *records: dict[str, Any]) -> World:
        """Store without asking: the starting state of a scenario."""
        for record in records:
            self.transport.write_json(path_of(record), copy.deepcopy(record))
        return self

    def write(self, agent: str, record: dict[str, Any], folder: str | None = None) -> None:
        """Ask the policy, then store. A refusal stores nothing."""
        path = path_of(record, folder)
        held = self.transport.read_json(path) if self.transport.exists(path) else None
        self.policy.check(agent, path, record=record, existing=held)
        self.transport.write_json(path, copy.deepcopy(record))


def initiative(status: str = "in_progress", **changes: Any) -> dict[str, Any]:
    return {
        **base_envelope(INITIATIVE, status, COS), "authority_tier": "level_2", "priority_score": 5,
        "acceptance_criteria": ["Sells"], "assigned_agents": [*SPECIALISTS, DIRECTOR], "blockers": [],
        "initiative_type": "educational_product", **changes,
    }


def task(
    number: int = 1, assignee: str = ARCHITECT, author: str = DIRECTOR, **changes: Any
) -> dict[str, Any]:
    return {
        **base_envelope(f"TASK-{number:06}", "pending", author), "initiative_id": INITIATIVE,
        "assigned_to": assignee, "objective": f"Do job {number}", "acceptance_criteria": ["Done"],
        "deliverable_type": "product_specification", "dependencies": [], "deliverables": [], **changes,
    }


def handoff(sender: str, recipient: str, status: str = "submitted", **changes: Any) -> dict[str, Any]:
    return {
        **base_envelope("HOF-000001", status, sender), "from_agent": sender, "to_agent": recipient,
        "initiative_id": INITIATIVE, "task_id": "TASK-000001", "outcome_summary": "Ready",
        "open_gaps": [], "exit_test": "Opens", **changes,
    }


def deliverable(rec_id: str, kind: str, author: str, **changes: Any) -> dict[str, Any]:
    return {
        **base_envelope(rec_id, "submitted_for_review", author), "initiative_id": INITIATIVE,
        "deliverable_type": kind, "summary": kind, **changes,
    }


def specification(**changes: Any) -> dict[str, Any]:
    content = {"learner": "K", "objective": "Blend", "phonics_scope": "CVC", "pages": [1], "qa_criteria": ["x"]}
    return deliverable("SPEC-000001", "product_specification", ARCHITECT, content=content, **changes)


def manifest(**changes: Any) -> dict[str, Any]:
    file = {
        "name": "mat.pdf", "version": "1", "sha256": "a" * 64, "page_count": 4,
        "computed_by": "owner", "proof_ref": "photo-1",
    }
    return deliverable("DELIV-000001", "product_file_manifest", ARCHITECT, files=[file], **changes)


def listing(rec_id: str = "LIST-000001", **changes: Any) -> dict[str, Any]:
    content = {"title": "CVC mats", "description": "Four pages", "tags": ["cvc"]}
    return deliverable(rec_id, "listing_draft", LISTING, content=content, introduced_educational_claims=[], **changes)


def ref(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "record_id": record["id"], "version": record["record_version"],
        "content_hash": canonical_content_hash(record),
    }


def package(*records: dict[str, Any], rec_id: str = "DELIV-000002", **changes: Any) -> dict[str, Any]:
    content = {"decision_required": "Publish", "recommendation": "Yes", "risks": ["None seen"]}
    changes = {"content": content, "bound_refs": [ref(r) for r in records], **changes}
    return deliverable(rec_id, "executive_packet", DIRECTOR, **changes)


def review(
    number: int, kind: str, target: dict[str, Any], verdict: str = "pass", reviewer: str = QA, **changes: Any
) -> dict[str, Any]:
    record = {
        **base_envelope(f"QA-{number:06}", "completed", reviewer), "review_type": kind,
        "target_record_id": target["id"], "target_record_version": target["record_version"],
        "target_content_hash": canonical_content_hash(target), "reviewer": reviewer,
        "verdict": verdict, "findings": [], "blocking_issues": [],
    }
    if kind == "curriculum_alignment_qa":
        record["ufli_deviations"] = []
    if verdict == "blocked":
        record["blocked_reason"] = "The standard is missing"
    return {**record, **changes}


def deviation(**changes: Any) -> dict[str, Any]:
    return {
        "reference_name": "UFLI Foundations", "reference_edition": "test", "reference_date": "2022",
        "sequence_or_skill": "short a", "location": "page 1", "expected": "lesson 5", "actual": "lesson 6",
        "category": "order", "severity": "S3", "instructional_impact": "small", "rationale": "theme",
        "mitigation": "note", "reviewer_disposition": "accept_with_mitigation",
        "owner_approval_status": "pending", **changes,
    }


def decision(*bound: dict[str, Any], rec_id: str = "DEC-000001", **changes: Any) -> dict[str, Any]:
    return {
        **base_envelope(rec_id, "approved", "owner"), "decision_required": "Accept deviation?",
        "alternatives": ["Correct it"], "recommended_option": "Accept", "approving_authority": "owner",
        "rationale": "Small", "bound_refs": [ref(r) for r in bound], **changes,
    }


SPEC_CHECKS = ("educational_qa", "curriculum_alignment_qa", "specification_qa")


def complete_release() -> dict[str, dict[str, Any]]:
    """Every record of a release that may complete, by short name."""
    spec, files, ad = specification(), manifest(), listing()
    pack = package(spec, files, ad)
    out = {"initiative": initiative("performance_review"), "spec": spec, "manifest": files, "listing": ad, "package": pack}
    for number, kind in enumerate(SPEC_CHECKS, 1):
        out[kind] = review(number, kind, spec)
    out["final_file_qa"] = review(4, "final_file_qa", files)
    out["gtm_claim_qa"] = review(5, "gtm_claim_qa", ad)
    out["release_acceptance_qa"] = review(6, "release_acceptance_qa", pack)
    out["deliverable_qa"] = review(7, "deliverable_qa", pack, reviewer=COS)
    return out
