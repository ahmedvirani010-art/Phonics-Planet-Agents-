"""Reusable synthetic record fixtures for contract, integration, and security tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from services.approval_service import key_fingerprint, signed_bytes
from tests.fixtures.roles import PRODUCT, QA_ACTOR

NOW = datetime(2026, 12, 13, 16, 0, 0, tzinfo=UTC)
NOW_ISO = NOW.isoformat().replace("+00:00", "Z")
FUTURE_ISO = (NOW + timedelta(days=7)).isoformat().replace("+00:00", "Z")
PAST_ISO = (NOW - timedelta(days=1)).isoformat().replace("+00:00", "Z")


# Synthetic keys. tests/conftest.py puts the public half of OWNER_KEY in place for every test.
OWNER_KEY = Ed25519PrivateKey.from_private_bytes(b"synthetic owner key for tests 01")
OTHER_KEY = Ed25519PrivateKey.from_private_bytes(b"synthetic wrong key for tests 02")
_PUBLIC = OWNER_KEY.public_key().public_bytes_raw()
OWNER_KEY_FILE = {
    "algorithm": "Ed25519",
    "public_key": _PUBLIC.hex(),
    "fingerprint": key_fingerprint(_PUBLIC),
}


# What every Level 3 approval must carry besides its scope and target.
LEVEL_3 = {
    "authority_tier": "level_3",
    "authorized_action": "publish_live_listing",
    "approval_stage": "publishing_approval",
    "target_content_hash": "a" * 64,
}


def signed(record: dict[str, Any], key: Ed25519PrivateKey = OWNER_KEY) -> dict[str, Any]:
    """The approval with a valid owner signature over its current fields."""
    return {**record, "signature": key.sign(signed_bytes(record)).hex()}


def base_envelope(
    rec_id: str,
    status: str,
    agent: str = "agent-customer-intelligence",
    *,
    record_version: int = 1,
    schema_version: str = "1.0.0",
) -> dict[str, Any]:
    return {
        "id": rec_id,
        "schema_version": schema_version,
        "title": f"Synthetic {rec_id}",
        "status": status,
        "created_at": NOW_ISO,
        "updated_at": NOW_ISO,
        "created_by": agent,
        "owner": agent,
        "approval_status": "not_required",
        "related_records": [],
        "evidence_refs": [],
        "record_version": record_version,
    }


def make_valid_records() -> dict[str, dict[str, Any]]:
    """Return one valid synthetic record for every concrete schema family."""
    records = make_valid_records_base()
    records.update(_make_operational_records())
    records["approval"] = signed(records["approval"])
    return records


def _make_operational_records() -> dict[str, dict[str, Any]]:
    return {
        "tool-capability": {
            "schema_version": "1.0.0",
            "capability_id": "etsy.get_shop",
            "provider": "etsy",
            "operation": "get_shop",
            "mode": "read",
            "requires_approval": False,
            "description": "Read the shop.",
        },
        "tool-invocation": {
            "schema_version": "1.0.0",
            "capability_id": "etsy.get_shop",
            "provider": "etsy",
            "request_id": "REQ-000001",
            "agent_id": "agent-seo-marketplace",
            "status": "ok",
            "provenance": {
                "provider": "etsy",
                "capability_id": "etsy.get_shop",
                "request_id": "REQ-000001",
                "retrieved_at": NOW_ISO,
                "data_only": True,
            },
            "data": {},
        },
        "observation": {
            **base_envelope("OBS-000001", "captured", "agent-customer-intelligence"),
            "observation_type": "correction",
            "summary": "Parents ask for larger print.",
            "source_task_id": "TASK-000001",
            "source_run_id": "RUN-000001",
            "source_agent": "agent-customer-intelligence",
            "observed_at": NOW_ISO,
            "confidence": 0.8,
            "classification": "internal",
            "promotion_state": "captured",
            "target_layer": "02 - Shared Business Knowledge",
        },
        "promotion-proposal": {
            **base_envelope("PRM-000001", "proposed", "agent-chief-of-staff"),
            "observation_ids": ["OBS-000001"],
            "target_record_type": "knowledge",
            "target_layer": "02 - Shared Business Knowledge",
            "proposed_payload": {},
            "classification": "internal",
            "required_authority": "owner",
            "duplicate_check_summary": "No duplicate.",
            "conflict_check_summary": "No conflict.",
            "payload_hash": "a" * 64,
        },
        "rollout-state": {
            **base_envelope("ROL-000001", "legacy", "agent-chief-of-staff"),
            "phase": "legacy",
            "consistency_epoch": 0,
            "active_retrieval_mode": "legacy",
            "reconciliation_status": "pending",
            "transition_history": [],
        },
        "deliverable": {
            **base_envelope("SPEC-000001", "draft", PRODUCT),
            "initiative_id": "INIT-000001",
            "deliverable_type": "product_specification",
            "summary": "CVC blending mat specification.",
        },
        "owner-instruction": {
            **base_envelope("INST-000001", "submitted", "owner"),
            "instruction_text": "Prioritize the CVC blending pilot.",
            "priority": "normal",
        },
        "weekly-briefing": {
            **base_envelope("BRIEF-000001", "draft", "agent-chief-of-staff"),
            "period_start": "2026-12-07",
            "period_end": "2026-12-13",
            "executive_summary": "Pilot research is complete.",
            "pending_owner_decisions": [],
        },
        "evaluation-dataset": {
            "dataset_id": "synthetic",
            "dataset_version": "1.0.0",
            "synthetic_only": True,
            "owner_reviewed": False,
            "corpus": {},
            "cases": [{"case_id": "C1", "category": "exact", "role": "owner", "query": "q"}],
        },
        "evaluation-report": {
            "report_id": "EVR-1",
            "dataset_id": "synthetic",
            "dataset_hash": "a" * 64,
            "generated_at": NOW_ISO,
            "metrics": {},
            "gate_results": {},
            "all_gates_passed": True,
            "failures": [],
            "limitations": [],
        },
    }


def make_valid_records_base() -> dict[str, dict[str, Any]]:
    return {
        "agent-handoff": {
            **base_envelope("HOF-000001", "submitted", "agent-customer-intelligence"),
            "from_agent": "agent-customer-intelligence",
            "to_agent": PRODUCT,
            "initiative_id": "INIT-000001",
            "task_id": "TASK-000001",
            "outcome_summary": "Collected 5 verified buyer interviews on CVC blending.",
            "deliverable_refs": ["08 - Research and Evidence/EVD-000001.json"],
            "open_gaps": ["Actual search volume unverified"],
            "reversal_condition": "Free substitutes satisfy >80% of cases",
            "exit_test": "Product spec addresses blending transition",
        },
        "approval": {
            **base_envelope("APR-000001", "approved", "owner"),
            "scope": "live_listing_publish",
            **LEVEL_3,
            "target_record_id": "INIT-000001",
            "target_record_version": 1,
            "approved_by": "owner",
            "expires_at": FUTURE_ISO,
        },
        "change-proposal": {
            **base_envelope("CHG-000001", "proposed", "agent-chief-of-staff"),
            "affected_layer": "01 - Business Constitution",
            "target_file_id": "Business-Profile",
            "current_version": 1,
            "existing_information": "Legacy pricing corridor",
            "proposed_replacement": "Updated pricing corridor",
            "reason": "Reflect updated bundle tier",
            "required_authority": "owner",
        },
        "decision": {
            **base_envelope("DEC-000001", "proposed", "agent-chief-of-staff"),
            "decision_required": "Approve CVC blending pack pilot",
            "alternatives": ["Pilot single pack", "Build full bundle"],
            "recommended_option": "Pilot single pack",
            "approving_authority": "owner",
            "rationale": "Lower upfront effort while validating buyer conversion.",
        },
        "evidence": {
            **base_envelope("EVD-000001", "captured", "agent-customer-intelligence"),
            "source_type": "community_thread",
            "origin": "Reddit",
            "locator": "https://example.invalid/thread-1",
            "finding": "Parent reports child knows sounds but stalls on CVC blending.",
            "limitations": "Single thread, unverified identity.",
        },
        "initiative": {
            **base_envelope("INIT-000001", "researching", "agent-chief-of-staff"),
            "authority_tier": "level_2",
            "priority_score": 82,
            "acceptance_criteria": ["Verified buyer motivation"],
        },
        "knowledge": {
            **base_envelope("KB-000001", "active", "agent-chief-of-staff"),
            "category": "customer_intelligence",
            "statement": "Parents of 4-6yo learners struggle most with CVC blending.",
            "confidence_level": "medium",
            "validation_status": "validated",
            "next_review_date": "2027-06-01",
            "classification": "internal",
        },
        "memory-update": {
            **base_envelope("MEM-000001", "verified", "agent-chief-of-staff"),
            "update_category": "A",
            "target_layer": "03 - Active Initiatives",
            "target_record_id": "INIT-000001",
            "expected_version": 1,
            "operation": "update",
            "write_verified": True,
        },
        "quality-review": {
            **base_envelope("QA-000001", "completed", QA_ACTOR),
            "review_type": "educational_qa",
            "target_record_id": "INIT-000001",
            "target_record_version": 1,
            "target_content_hash": "a" * 64,
            "reviewer": QA_ACTOR,
            "verdict": "pass",
            "findings": ["100% decodable within target CVC scope."],
        },
        "task": {
            **base_envelope("TASK-000001", "in_progress", "agent-chief-of-staff"),
            "initiative_id": "INIT-000001",
            "assigned_to": "agent-customer-intelligence",
            "objective": "Gather verified parent pain points on CVC blending.",
            "acceptance_criteria": ["At least 5 evidence-tagged findings"],
        },
        "knowledge-page": {
            **base_envelope("PAGE-CON-KB-000001", "active", "agent-chief-of-staff"),
            "page_type": "concept",
            "summary": "CVC blending connects letter-sound mastery to word decoding.",
            "scope": "early-literacy",
            "classification": "internal",
            "tags": ["phonics", "cvc"],
            "claims": [
                {
                    "claim_id": "CLM-000001",
                    "claim_text": "Parents report CVC blending as the top hurdle for 4-6yo learners.",
                    "source_record_id": "KB-000001",
                    "drive_locator": "02 - Shared Business Knowledge/KB-000001.json",
                    "derivation_type": "verbatim",
                    "validation_status": "validated",
                    "confidence": 0.9,
                    "recorded_at": NOW_ISO,
                }
            ],
            "source_fingerprints": {"KB-000001": "a" * 64},
            "forward_links": [],
            "backlinks": [],
            "entity_refs": ["ENT-SKILL-000001"],
            "next_review_date": "2027-06-01",
        },
        "entity": {
            "entity_id": "ENT-SKILL-000001",
            "entity_type": "instructional_concept",
            "canonical_name": "CVC Blending",
            "aliases": ["Consonant-Vowel-Consonant Blending"],
            "description": "Blending three phonemes into a CVC word.",
            "status": "active",
            "owner": "agent-chief-of-staff",
            "created_by": "agent-chief-of-staff",
            "schema_version": "1.0.0",
            "record_version": 1,
            "source_refs": ["KB-000001"],
            "created_at": NOW_ISO,
            "updated_at": NOW_ISO,
            "valid_from": NOW_ISO,
            "valid_to": None,
            "recorded_from": NOW_ISO,
            "recorded_to": None,
            "confidence": 0.95,
            "validation_status": "validated",
            "classification": "internal",
        },
        "relationship": {
            "relationship_id": "REL-000001",
            "source_entity_id": "ENT-PROD-000001",
            "relationship_type": "teaches",
            "target_entity_id": "ENT-SKILL-000001",
            "directionality": "directed",
            "status": "active",
            "source_refs": ["KB-000001"],
            "confidence": 0.9,
            "validation_status": "validated",
            "valid_from": NOW_ISO,
            "valid_to": None,
            "recorded_from": NOW_ISO,
            "recorded_to": None,
            "schema_version": "1.0.0",
            "record_version": 1,
            "created_by": "agent-chief-of-staff",
            "updated_at": NOW_ISO,
            "classification": "internal",
        },
        "merge-proposal": {
            "proposal_id": "MRG-000001",
            "surviving_entity_id": "ENT-SKILL-000001",
            "candidate_entity_ids": ["ENT-SKILL-000002"],
            "rationale": "Duplicate canonical entries for CVC blending.",
            "evidence_refs": ["KB-000001"],
            "confidence": 0.92,
            "impact_analysis": {
                "affected_relationship_count": 1,
                "affected_relationship_ids": ["REL-000001"],
            },
            "status": "proposed",
            "proposed_by": "agent-chief-of-staff",
            "created_at": NOW_ISO,
            "updated_at": NOW_ISO,
            "applied_at": None,
            "schema_version": "1.0.0",
            "record_version": 1,
        },
    }


def open_task(agent: str, *names: str) -> dict[str, Any]:
    """An open task, by path. It lets the agent read INIT-000001 and the records it names."""
    record = {
        **base_envelope("TASK-000001", "in_progress", "agent-chief-of-staff"),
        "initiative_id": "INIT-000001", "assigned_to": agent, "input_refs": list(names),
        "classification": "internal",
    }
    return {"03 - Active Initiatives/TASK-000001.json": record}
