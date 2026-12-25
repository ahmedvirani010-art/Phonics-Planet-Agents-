"""Stages, owners and QA gates of each pipeline, in order. The one place that says which is active.

The engine, validator, runner and write policy read this file. Rules marked ``target`` are in
force while a target pipeline is active. Going back is a change of ``ACTIVE_PIPELINE`` and
``SWITCH_DATE`` here, together with the agent files.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

CURRENT = "end-to-end-product-pipeline"
PHASE_1 = "product-lifecycle-phase-1"
PHASE_2 = "product-lifecycle-phase-2"

ACTIVE_PIPELINE = PHASE_1
# ISO date and time of the switch. A verdict of the old QA skill counts only if it is older.
SWITCH_DATE: str | None = "2026-12-25T14:14:12+00:00"

CHIEF_OF_STAFF = "agent-chief-of-staff"
DIRECTOR = "agent-product-director"
QA_SKILL = "skill-educational-quality-assurance"
INDEPENDENT_QA = "agent-independent-qa"
OLD_QA_TYPES = frozenset({"educational_qa", "gtm_claim_qa"})
SPEC_REVIEWS = ("educational_qa", "curriculum_alignment_qa", "specification_qa")

_OPPORTUNITY = "agent-opportunity-intelligence"
_CUSTOMER = "agent-customer-intelligence"
_ARCHITECT = "agent-product-architect"
_LISTING = "agent-seo-aeo-listing-optimizer"
_INNOVATION = "agent-product-innovation"

_FOLDERS = {
    "evidence": "08 - Research and Evidence",
    "quality_review": "09 - Business Deliverables/Quality Assurance",
    "opportunity_assessment": "09 - Business Deliverables/Product Specifications",
    "product_specification": "09 - Business Deliverables/Product Specifications",
    "listing_audit": "09 - Business Deliverables/Listing Recommendations",
    "listing_draft": "09 - Business Deliverables/Listing Recommendations",
    "aeo_content": "09 - Business Deliverables/Marketing Content",
    "marketing_campaign": "09 - Business Deliverables/Marketing Content",
    "executive_packet": "09 - Business Deliverables/Executive Packets",
}
RELEASE_PACKAGES = "09 - Business Deliverables/Release Packages"
_TARGET_FOLDERS = {
    **_FOLDERS,
    "opportunity_assessment": "09 - Business Deliverables/Opportunity Assessments",
    "customer_research": "09 - Business Deliverables/Customer Research",
    "instructional_blueprint": "09 - Business Deliverables/Instructional Blueprints",
    "product_file_manifest": "09 - Business Deliverables/File Manifests",
    "performance_review": "09 - Business Deliverables/Performance Reviews",
    # The Director's release package. The Chief of Staff's owner packet stays in Executive Packets.
    "executive_packet": RELEASE_PACKAGES,
}


@dataclass(frozen=True)
class Stage:
    """One stage. ``reviews`` are the QA types it issues, ``gate`` the runtime proof it needs.

    ``cites``: kinds of record its output must name at their current version and hash.
    ``shown_by``: the stage has no proof of its own; saved work of that later stage shows it is done.
    """

    owner: str
    after: tuple[str, ...] = ()
    reviews: tuple[str, ...] = ()
    gate: str = ""
    returns_to: str = ""
    cites: tuple[str, ...] = ()
    shown_by: str = ""


@dataclass(frozen=True)
class Profile:
    workflow_id: str
    stages: Mapping[str, Stage]
    target: bool
    qa_actor: str
    folders: Mapping[str, str] = field(default_factory=lambda: _TARGET_FOLDERS)

    @property
    def order(self) -> tuple[str, ...]:
        return tuple(self.stages)

    @property
    def gates(self) -> dict[str, str]:
        """Stages that must keep their gate and may not be optional."""
        return {name: s.gate for name, s in self.stages.items() if s.gate}

    @property
    def first_approved(self) -> str:
        """The first stage that needs an approved initiative. The target needs it from the start."""
        return self.order[0] if self.target else "4_product_specification"

    @property
    def reviews(self) -> dict[str, tuple[str, ...]]:
        return {name: s.reviews for name, s in self.stages.items() if s.reviews}


_CURRENT_STAGES = {
    "1_customer_research": Stage(_CUSTOMER),
    "2_opportunity_assessment": Stage(_INNOVATION, ("1_customer_research",)),
    "3_commercial_validation": Stage(_INNOVATION, ("2_opportunity_assessment",)),
    "4_product_specification": Stage(_INNOVATION, ("3_commercial_validation",)),
    "5_independent_educational_qa": Stage(
        QA_SKILL, ("4_product_specification",), ("educational_qa",),
        "mandatory_pass_verdict", "4_product_specification",
    ),
    "6_seo_assessment": Stage("agent-seo-marketplace", ("5_independent_educational_qa",)),
    "7_aeo_assessment": Stage("agent-aeo-brand-authority", ("5_independent_educational_qa",)),
    "8_marketing_preparation": Stage("agent-faceless-marketing", ("6_seo_assessment",)),
    "8b_gtm_educational_claim_qa": Stage(
        QA_SKILL, ("6_seo_assessment", "8_marketing_preparation"), ("gtm_claim_qa",),
        "mandatory_pass_verdict_on_introduced_educational_claims",
    ),
    "8c_cos_deliverable_qa": Stage(
        CHIEF_OF_STAFF, ("6_seo_assessment", "8_marketing_preparation", "8b_gtm_educational_claim_qa"),
        ("deliverable_qa",),
        "independent_deliverable_completeness_and_formatting_recheck_before_owner_packet",
    ),
    "9_owner_approval": Stage(
        "owner",
        ("5_independent_educational_qa", "8b_gtm_educational_claim_qa", "8c_cos_deliverable_qa"),
        gate="explicit_level_3_owner_approval_required",
    ),
    "10_authorized_implementation": Stage(
        CHIEF_OF_STAFF, ("9_owner_approval",), gate="verify_apr_scope_version_and_expiry"
    ),
    "11_performance_review": Stage(CHIEF_OF_STAFF, ("10_authorized_implementation",)),
}


def _target_stages(marketing: bool) -> dict[str, Stage]:
    stages = {
        "0_commercial_screening": Stage(_OPPORTUNITY),
        "0g_screening_decision": Stage(
            DIRECTOR, ("0_commercial_screening",), shown_by="1_customer_research"
        ),
        "0s_stop_confirmation": Stage(
            CHIEF_OF_STAFF, ("0g_screening_decision",), shown_by="1_customer_research"
        ),
        "1_customer_research": Stage(_CUSTOMER, ("0g_screening_decision",)),
        "2_opportunity_assessment": Stage(
            _OPPORTUNITY, ("1_customer_research",), cites=("customer_research",)
        ),
        "3_commercial_validation": Stage(
            CHIEF_OF_STAFF, ("2_opportunity_assessment",),
            cites=("opportunity_assessment", "customer_research"),
        ),
        "3a_instructional_design": Stage(
            "agent-instructional-intelligence", ("3_commercial_validation",)
        ),
        "4_product_specification": Stage(
            _ARCHITECT, ("3a_instructional_design",), cites=("instructional_blueprint",)
        ),
        "5_independent_educational_qa": Stage(
            INDEPENDENT_QA, ("4_product_specification",), SPEC_REVIEWS,
            "mandatory_pass_verdict_on_three_checks", "4_product_specification",
        ),
        "5g_build_decision": Stage(
            CHIEF_OF_STAFF, ("5_independent_educational_qa",),
            gate="current_verdicts_and_decided_deviations", returns_to="4_product_specification",
            cites=("product_specification",),
        ),
        "5h_owner_specification_approval": Stage(
            "owner", ("5g_build_decision",), gate="signed_owner_approval_of_exact_specification"
        ),
        "6_seo_assessment": Stage(
            _LISTING, ("5h_owner_specification_approval",), cites=("product_specification",)
        ),
        "7_aeo_assessment": Stage(_LISTING, ("5h_owner_specification_approval",)),
        "6b_product_build": Stage(
            "owner", ("5h_owner_specification_approval",), shown_by="6c_file_manifest"
        ),
        "6c_file_manifest": Stage(
            _ARCHITECT, ("6b_product_build",), cites=("product_specification",)
        ),
        "6d_final_file_qa": Stage(
            INDEPENDENT_QA, ("6c_file_manifest",), ("final_file_qa",),
            "mandatory_pass_verdict_on_final_files", "6b_product_build",
        ),
        "6e_listing_finalisation": Stage(
            _LISTING, ("6_seo_assessment", "6d_final_file_qa"),
            cites=("product_file_manifest", "product_specification"),
        ),
    }
    if marketing:
        stages["8_marketing_preparation"] = Stage(
            "agent-content-distribution", ("6e_listing_finalisation",)
        )
    stages |= {
        "8b_gtm_educational_claim_qa": Stage(
            INDEPENDENT_QA,
            ("8_marketing_preparation",) if marketing else ("6e_listing_finalisation",),
            ("gtm_claim_qa",), "mandatory_pass_verdict_on_every_listing_and_campaign",
        ),
        "8bp_package_assembly": Stage(DIRECTOR, ("8b_gtm_educational_claim_qa",)),
        "8br_package_acceptance_qa": Stage(
            INDEPENDENT_QA, ("8bp_package_assembly",), ("release_acceptance_qa",),
            "mandatory_pass_verdict_on_package", "8bp_package_assembly",
        ),
        "8c_cos_deliverable_qa": Stage(
            CHIEF_OF_STAFF, ("8br_package_acceptance_qa",), ("deliverable_qa",),
            "chief_of_staff_acceptance_of_complete_package",
        ),
        "9_owner_approval": Stage(
            "owner",
            ("5_independent_educational_qa", "8b_gtm_educational_claim_qa", "8c_cos_deliverable_qa"),
            gate="explicit_level_3_owner_approval_required",
        ),
        "10_authorized_implementation": Stage(
            CHIEF_OF_STAFF, ("9_owner_approval",), gate="verify_apr_scope_version_and_expiry"
        ),
        "11_performance_review": Stage(
            "agent-performance-analyst", ("10_authorized_implementation",)
        ),
        "11g_review_validation": Stage(CHIEF_OF_STAFF, ("11_performance_review",)),
    }
    return stages


PROFILES: dict[str, Profile] = {
    CURRENT: Profile(CURRENT, _CURRENT_STAGES, False, QA_SKILL, _FOLDERS),
    PHASE_1: Profile(PHASE_1, _target_stages(marketing=False), True, INDEPENDENT_QA),
    PHASE_2: Profile(PHASE_2, _target_stages(marketing=True), True, INDEPENDENT_QA),
}


def pipeline_file(workflow_id: str = "") -> str:
    """Path of a pipeline inside the repository; the active one by default."""
    return f"workflows/{workflow_id or ACTIVE_PIPELINE}.yaml"


def profile_for(workflow_id: str) -> Profile:
    """The rules of one pipeline. An unknown pipeline gets the strict set."""
    return PROFILES.get(workflow_id, PROFILES[PHASE_1])


def active_profile() -> Profile:
    return profile_for(ACTIVE_PIPELINE)
