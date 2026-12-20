"""Reusable synthetic record fixtures for contract, integration, and security tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

NOW = datetime(2026, 12, 13, 16, 0, 0, tzinfo=UTC)
NOW_ISO = NOW.isoformat().replace("+00:00", "Z")
FUTURE_ISO = (NOW + timedelta(days=7)).isoformat().replace("+00:00", "Z")
PAST_ISO = (NOW - timedelta(days=1)).isoformat().replace("+00:00", "Z")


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
    return {
        "agent-handoff": {
            **base_envelope("HOF-000001", "submitted", "agent-customer-intelligence"),
            "from_agent": "agent-customer-intelligence",
            "to_agent": "agent-product-innovation",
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
            "authority_tier": "level_3",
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
            **base_envelope("QA-000001", "completed", "skill-educational-quality-assurance"),
            "review_type": "educational_qa",
            "target_record_id": "INIT-000001",
            "reviewer": "skill-educational-quality-assurance",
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
        "wiki-page": {
            **base_envelope("WIKI-000001", "active", "agent-chief-of-staff"),
            "related_records": ["KB-000001"],
            "evidence_refs": ["KB-000001"],
            "category": "educational_knowledge",
            "validation_status": "validated",
            "page_type": "concept",
            "slug": "concept-cvc-blending",
            "topic_key": "concept:cvc-blending",
            "applicable_scope": {
                "domains": ["educational_knowledge"],
                "agents": ["agent-chief-of-staff", "agent-product-innovation"],
                "initiatives": ["INIT-000001"],
            },
            "last_verified_at": NOW_ISO,
            "next_review_date": "2027-06-01",
            "temporal": {
                "valid_from": "2026-12-13",
                "valid_until": None,
                "reviewed_at": NOW_ISO,
                "superseded_by": None,
            },
            "sources": [
                {
                    "source_id": "KB-000001",
                    "source_type": "shared_knowledge",
                    "source_layer": "02 - Shared Business Knowledge",
                    "drive_path": "02 - Shared Business Knowledge/KB-000001.json",
                    "source_record_version": 1,
                    "source_updated_at": NOW_ISO,
                    "extraction_date": "2026-12-13",
                    "content_sha256": "a" * 64,
                }
            ],
            "facts": [
                {
                    "fact_id": "FACT-001",
                    "kind": "source_fact",
                    "statement": "Parents of 4-6yo learners report stalling at CVC blending.",
                    "source_refs": ["KB-000001"],
                    "confidence_level": "medium",
                }
            ],
            "derived_summary": {
                "kind": "derived_summary",
                "is_derived": True,
                "summary": "CVC blending support is a high-signal early-reader focus area.",
                "derived_from_fact_ids": ["FACT-001"],
                "limitations": "Derived from synthetic fixture data.",
            },
            "relationships": [
                {
                    "relation_type": "related_initiative",
                    "target_id": "INIT-000001",
                    "target_type": "initiative",
                    "direction": "outbound",
                }
            ],
            "backlinks": ["INIT-000001"],
            "review_flags": [],
        },
    }
