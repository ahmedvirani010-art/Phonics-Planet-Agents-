"""Security and governance tests for MEM-06 observation promotion gates."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import ObservationPromotionError, PermissionDeniedError
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_service import MemoryService
from tests.fixtures.memory import seed_source
from tests.fixtures.records import signed


def _make_apr(proposal: dict, *, approved_by: str = "owner", apr_id: str = "APR-000050") -> dict:
    now = datetime.now(UTC)
    record = {
        "id": apr_id,
        "schema_version": "1.2.0",
        "title": f"Approve {proposal['id']}",
        "status": "approved",
        "created_at": now.isoformat().replace("+00:00", "Z"),
        "updated_at": now.isoformat().replace("+00:00", "Z"),
        "created_by": approved_by,
        "owner": approved_by,
        "approval_status": "approved",
        "related_records": [proposal["id"]],
        "evidence_refs": [],
        "record_version": 1,
        "scope": "observation_promotion",
        "authority_tier": "level_3",
        "target_record_id": proposal["id"],
        "target_record_version": int(proposal["record_version"]),
        "approved_by": approved_by,
        "expires_at": (now + timedelta(hours=2)).isoformat().replace("+00:00", "Z"),
        "target_payload_hash": proposal["payload_hash"],
    }
    return signed(record)


def test_material_observation_requires_owner_hash_bound_approval_and_blocks_replay():
    auth = ActorAuthenticator(secret=b"mem06-sec-test-secret-0123456789abcdef!!")
    transport = InMemoryTestDriveTransport()
    seed_source(
        transport,
        "EVD-000001",
        "08 - Research and Evidence/Raw Research/EVD-000001.json",
        classification="restricted",
    )
    mem = MemoryService(transport, authenticator=auth)
    owner = auth.issue("owner")
    cos = auth.issue("agent-chief-of-staff")
    ci = auth.issue("agent-customer-intelligence")

    # Specialist cannot inherit restricted classification silently
    with pytest.raises(PermissionDeniedError):
        mem.learning.capture_observation(
            actor=ci,
            observation_type="new_fact",
            title="Restricted leak attempt",
            summary="Attempt referencing restricted evidence.",
            source_task_id="TASK-000099",
            source_run_id="RUN-99",
            confidence=0.90,
            classification="internal",
            evidence_refs=["EVD-000001"],
        )

    obs = mem.learning.capture_observation(
        actor=cos,
        observation_type="correction",
        title="Constitution pricing rule diff",
        summary="Update minimum bundle floor policy guideline.",
        source_task_id="TASK-000020",
        source_run_id="RUN-20",
        confidence=0.95,
        target_layer="01 - Business Constitution",
        classification="internal",
        materiality="strategy_or_governance",
        evidence_refs=[],
    )
    # Attach verified internal evidence and replicate so it stages cleanly
    seed_source(
        transport,
        "EVD-000002",
        "08 - Research and Evidence/Raw Research/EVD-000002.json",
        classification="internal",
    )
    obs1 = mem.learning.capture_observation(
        actor=cos,
        observation_type="correction",
        title="Material business rule update 1",
        summary="Standardize decodable reader word-count target across Grade K packs.",
        source_task_id="TASK-000021",
        source_run_id="RUN-21",
        confidence=0.95,
        target_layer="01 - Business Constitution",
        classification="internal",
        materiality="material_business_rule",
        evidence_refs=["EVD-000002"],
    )
    obs2 = mem.learning.capture_observation(
        actor=cos,
        observation_type="correction",
        title="Material business rule update 2",
        summary="Standardize decodable reader word-count target across Grade K packs.",
        source_task_id="TASK-000022",
        source_run_id="RUN-22",
        confidence=0.95,
        target_layer="01 - Business Constitution",
        classification="internal",
        materiality="material_business_rule",
        evidence_refs=["EVD-000002"],
    )
    assert obs["id"] != obs1["id"]
    staged = mem.learning.evaluate_candidate(obs2["id"], actor=cos)
    assert staged["outcome"] == "staged"
    prm = staged["proposal"]
    assert prm["required_authority"] == "owner"

    # Specialist and CoS cannot approve Level 3 proposal
    with pytest.raises(PermissionDeniedError):
        mem.learning.review_promotion(prm["id"], decision="approved", actor=ci, notes="Self-approve")
    with pytest.raises(PermissionDeniedError):
        mem.learning.review_promotion(prm["id"], decision="approved", actor=cos, notes="CoS try")

    # Owner without APR-* rejected
    with pytest.raises(ObservationPromotionError):
        mem.learning.review_promotion(prm["id"], decision="approved", actor=owner, notes="No APR")

    # Valid hash-bound APR-* succeeds and promotes to CHG-* (never directly modifies Constitution!)
    apr = _make_apr(prm)
    mem.learning.review_promotion(
        prm["id"], decision="approved", actor=owner, notes="Approved diff", approval_record=apr
    )
    promoted = mem.learning.promote_approved_proposal(prm["id"], actor=owner)
    assert promoted["promoted_record_id"].startswith("CHG-")

    # Replaying the same APR-* is rejected
    with pytest.raises(ObservationPromotionError, match="replay"):
        mem.learning.review_promotion(
            prm["id"], decision="approved", actor=owner, notes="Replay", approval_record=apr
        )
