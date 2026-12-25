"""Synthetic integration tests for Google Drive MemoryService and transports (Phase 4)."""

from __future__ import annotations

import pytest

from core.exceptions import (
    CheckpointError,
    ConcurrencyConflictError,
    DriveUnavailableError,
    PermissionDeniedError,
    WriteVerificationError,
)
from integrations.google_drive.transport import GDriveCliTransport, InMemoryTestDriveTransport
from services.memory_service import DrivePathBuilder, MemoryService, RetrievalRequest
from tests.fixtures.memory import AUTH, COS, OWNER, PI
from tests.fixtures.records import FUTURE_ISO, NOW, PAST_ISO, make_valid_records, open_task
from tests.fixtures.roles import PRODUCT


def _make_memory() -> tuple[InMemoryTestDriveTransport, MemoryService]:
    records = make_valid_records()
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "project": "Phonics Planet OS",
            },
            "01 - Business Constitution/Business-Profile.json": {
                "id": "CONST-000001",
                "record_version": 1,
                "mission": "Phonics Planet Science of Reading printables",
            },
            "02 - Shared Business Knowledge/Customer Intelligence/KB-000001.json": records["knowledge"],
            "02 - Shared Business Knowledge/Other/KB-000099.json": {
                **records["knowledge"],
                "id": "KB-000099",
            },
        }
    )
    return transport, MemoryService(transport, authenticator=AUTH)


def test_memory_1_to_3_master_index_initiative_and_scoped_knowledge_retrieval():
    _, mem = _make_memory()
    records = make_valid_records()
    assert mem.get_master_index(caller=COS)["schema_version"] == "1.0.0"

    mem.create_record("03 - Active Initiatives", "initiative", records["initiative"], actor=COS)
    request = RetrievalRequest(initiative_id="INIT-000001", knowledge_ids=["KB-000001"])
    # Without open work in it, the agent does not see the initiative.
    assert {item.record_id for item in mem.retrieve_context(request, caller=PI).items} == {"KB-000001"}
    for path, record in open_task(PRODUCT).items():
        mem.transport.write_json(path, record)
    resp = mem.retrieve_context(request, caller=PI)
    # Context retrieval boundary: only requested KB-000001 is returned, never KB-000099
    assert {item.record_id for item in resp.items} == {"INIT-000001", "KB-000001"}


def test_memory_4_to_8_create_update_duplicate_version_mismatch_and_checkpoint():
    _, mem = _make_memory()
    init_v1 = make_valid_records()["initiative"]
    created = mem.create_record("03 - Active Initiatives", "initiative", init_v1, actor=COS)
    assert created.verified is True

    # Duplicate creation rejected
    with pytest.raises(ConcurrencyConflictError, match="already exists"):
        mem.create_record("03 - Active Initiatives", "initiative", init_v1, actor=COS)

    # Record ID mismatch rejected
    with pytest.raises(ValueError, match="does not match target"):
        mem.update_record(
            "03 - Active Initiatives",
            "initiative",
            "INIT-000001",
            {**init_v1, "id": "INIT-000999", "record_version": 2},
            expected_version=1,
            actor=COS,
        )

    # Non-incremented version rejected
    with pytest.raises(ValueError, match="must increment record_version"):
        mem.update_record(
            "03 - Active Initiatives",
            "initiative",
            "INIT-000001",
            {**init_v1, "record_version": 3},
            expected_version=1,
            actor=COS,
        )

    # Valid update creates recoverable pre-update checkpoint
    init_v2 = {**init_v1, "status": "validated", "record_version": 2}
    updated = mem.update_record(
        "03 - Active Initiatives",
        "initiative",
        "INIT-000001",
        init_v2,
        expected_version=1,
        actor=COS,
    )
    assert updated.verified is True
    assert updated.checkpoint_path is not None
    cp = mem.load_checkpoint("pre-update-INIT-000001-v1", caller=COS)
    assert cp["record_version"] == 1

    # Stale writer rejected
    with pytest.raises(ConcurrencyConflictError, match="Version conflict"):
        mem.update_record(
            "03 - Active Initiatives",
            "initiative",
            "INIT-000001",
            init_v2,
            expected_version=1,
            actor=COS,
        )


def test_memory_9_and_10_checkpoint_failure_and_verification_failure():
    transport, mem = _make_memory()
    init_v1 = make_valid_records()["initiative"]
    mem.create_record("03 - Active Initiatives", "initiative", init_v1, actor=COS)

    # Checkpoint write failure must abort update without overwriting original record
    transport.fail_checkpoint_writes = True
    with pytest.raises(CheckpointError, match="Failed to save checkpoint"):
        mem.update_record(
            "03 - Active Initiatives",
            "initiative",
            "INIT-000001",
            {**init_v1, "status": "validated", "record_version": 2},
            expected_version=1,
            actor=COS,
        )
    transport.fail_checkpoint_writes = False
    assert mem.get_record("03 - Active Initiatives", "INIT-000001", caller=COS)["record_version"] == 1

    # Corrupted/partial write caught by verify_write
    transport.corrupt_next_write = True
    with pytest.raises(WriteVerificationError, match="Write verification failed"):
        mem.append_evidence(make_valid_records()["evidence"], actor=COS)


def test_memory_11_transport_outage_and_missing_mapping():
    transport, mem = _make_memory()
    transport.available = False
    with pytest.raises(DriveUnavailableError):
        mem.get_master_index(caller=COS)

    cli = GDriveCliTransport(file_id_map={})
    with pytest.raises(FileNotFoundError, match="No Drive file ID mapped"):
        cli.read_json("00 - Master Index and Context/Master-Memory-Index.json")
    with pytest.raises(PermissionDeniedError, match="Direct unreviewed CLI writes disabled"):
        cli.write_json("03 - Active Initiatives/INIT-000001.json", {})


def test_memory_12_protected_layer_and_nested_path_rejection():
    _, mem = _make_memory()
    kb = make_valid_records()["knowledge"]

    for bad_layer in (
        "01 - Business Constitution",
        "01 - Business Constitution/Nested",
        "01 - Business Constitution/",
        "99 - Archive",
        "99 - Archive/2026",
    ):
        with pytest.raises(PermissionDeniedError):
            mem.create_record(bad_layer, "knowledge", kb, actor=COS)

    # Path traversal rejected
    with pytest.raises(ValueError, match="Invalid Drive path segment"):
        DrivePathBuilder.record_path("../01 - Business Constitution", "KB-000001")


QUEUE = "05 - Decisions and Approvals/Owner Approval Queue"


def test_memory_13_approval_verification_delegates_to_approval_service():
    _, mem = _make_memory()
    apr = make_valid_records()["approval"]
    mem.create_record(
        "05 - Decisions and Approvals/Owner Approval Queue", "approval", apr, actor=OWNER
    )

    verified = mem.verify_approval(
        "APR-000001", "INIT-000001", target_version=1, required_scope="live_listing_publish", now=NOW
    )
    assert verified["id"] == "APR-000001"

    # Regression for Phase 0 bug: non-owner approval for Level 3 scope rejected by MemoryService too
    non_owner = {**apr, "id": "APR-000002", "approved_by": "agent-chief-of-staff"}
    with pytest.raises(PermissionDeniedError, match="Only 'owner'"):
        mem.create_record(QUEUE, "approval", non_owner, actor=COS)
    mem.create_record(QUEUE, "approval", non_owner, actor=OWNER)
    with pytest.raises(PermissionDeniedError, match="approved by 'owner'"):
        mem.verify_approval(
            "APR-000002",
            "INIT-000001",
            target_version=1,
            required_scope="live_listing_publish",
            now=NOW,
        )

    expired = {**apr, "id": "APR-000003", "expires_at": PAST_ISO, "status": "approved"}
    mem.create_record(
        "05 - Decisions and Approvals/Owner Approval Queue", "approval", expired, actor=OWNER
    )
    with pytest.raises(PermissionDeniedError, match="expired"):
        mem.verify_approval(
            "APR-000003",
            "INIT-000001",
            target_version=1,
            required_scope="live_listing_publish",
            now=NOW,
        )
    assert FUTURE_ISO != PAST_ISO
