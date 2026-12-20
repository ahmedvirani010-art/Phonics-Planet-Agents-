"""Integration tests for LayeredMemoryService and LegacyMemoryAdapter workflows (MEM-04)."""

from __future__ import annotations

import pytest

from core.exceptions import (
    CheckpointError,
    DriveUnavailableError,
    PermissionDeniedError,
    WriteVerificationError,
)
from core.execution_context import ExecutionContext
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory import (
    LayeredMemoryService,
    LegacyMemoryAdapter,
    MemoryAccessEvent,
    MemoryAuditLogger,
    MemoryErrorCode,
    MemoryTier,
)
from tests.fixtures.records import make_valid_records


def _make_stack() -> tuple[
    InMemoryTestDriveTransport,
    LayeredMemoryService,
    LegacyMemoryAdapter,
    list[MemoryAccessEvent],
]:
    records = make_valid_records()
    events: list[MemoryAccessEvent] = []
    audit = MemoryAuditLogger(sink=events.append)
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "project": "Phonics Planet OS",
            },
            "01 - Business Constitution/Business-Profile.json": {
                "id": "CONST-000001",
                "record_version": 1,
                "mission": "Synthetic test constitution",
            },
            "02 - Shared Business Knowledge/Customer Intelligence/KB-000001.json": records[
                "knowledge"
            ],
        }
    )
    layered = LayeredMemoryService(transport, audit_logger=audit)
    legacy = LegacyMemoryAdapter(layered)
    return transport, layered, legacy, events


def test_legacy_adapter_supports_memory_retrieval_and_handoff_workflow():
    _, _, legacy, events = _make_stack()
    records = make_valid_records()

    # 1. memory-retrieval workflow: create initiative and retrieve scoped context
    init_res = legacy.create_record("03 - Active Initiatives", "initiative", records["initiative"])
    assert init_res.verified is True

    ctx = legacy.get_context(
        "agent-customer-intelligence",
        initiative_id="INIT-000001",
        knowledge_ids=["KB-000001"],
    )
    assert ctx["master_index_version"] == "1.0.0"
    assert ctx["initiative"]["id"] == "INIT-000001"
    assert [k["id"] for k in ctx["knowledge"]] == ["KB-000001"]

    # 2. memory-handoff workflow: append evidence, update initiative, write HOF-*
    evd_res = legacy.append_evidence(records["evidence"], idempotency_key="evd-handoff-1")
    evd_replay = legacy.append_evidence(records["evidence"], idempotency_key="evd-handoff-1")
    assert evd_res.verified is True
    assert evd_replay == evd_res

    init_v2 = {**records["initiative"], "status": "validated", "record_version": 2}
    upd_res = legacy.update_record(
        "03 - Active Initiatives",
        "initiative",
        "INIT-000001",
        init_v2,
        expected_version=1,
    )
    assert upd_res.checkpoint_path is not None
    assert legacy.load_checkpoint("pre-update-INIT-000001-v1")["record_version"] == 1

    hof_res = legacy.create_record(
        "08 - Research and Evidence", "agent-handoff", records["agent-handoff"]
    )
    assert hof_res.verified is True

    # Protected layer writes remain strictly blocked through the legacy adapter.
    with pytest.raises(PermissionDeniedError):
        legacy.create_record("01 - Business Constitution", "knowledge", records["knowledge"])

    # Unknown agents are denied on legacy get_context().
    with pytest.raises(Exception, match="unknown agent"):
        legacy.get_context("agent-rogue", initiative_id="INIT-000001")

    assert any(e.record_id == "HOF-000001" and e.ok for e in events)
    assert any(e.record_id == "EVD-000001" and e.idempotent_replay for e in events)


def test_multi_tier_end_to_end_lifecycle_and_provenance_chain():
    _, layered, _, _ = _make_stack()
    records = make_valid_records()
    ci_ctx = ExecutionContext(
        agent_id="agent-customer-intelligence",
        initiative_id="INIT-000001",
        task_id="TASK-000001",
    )
    cos_ctx = ExecutionContext(
        agent_id="agent-chief-of-staff",
        initiative_id="INIT-000001",
        task_id="TASK-000001",
    )

    # Tier 1: ephemeral session capture
    ses = records["memory-session"]
    ses["expires_at"] = None
    assert layered.write(ci_ctx, MemoryTier.SESSION, "memory-session", ses).ok

    # Tier 2: working state saved under agent folder
    assert layered.write(ci_ctx, MemoryTier.WORKING, "memory-working-state", records["memory-working-state"]).ok

    # Tier 4: authoritative evidence appended
    assert layered.write(
        ci_ctx,
        MemoryTier.AUTHORITATIVE,
        "evidence",
        records["evidence"],
        layer="08 - Research and Evidence/Raw Research",
    ).ok

    # Tier 3: compiled knowledge page linked to authoritative evidence
    assert layered.write(
        cos_ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        records["memory-compiled-knowledge"],
    ).ok
    assert layered.link(cos_ctx, "CKB-000001", "EVD-000001", "derived_from").ok

    # Full provenance trace links compiled knowledge back to evidence and records audit trail
    assert layered.read(cos_ctx, MemoryTier.COMPILED, "CKB-000001").ok
    report = layered.get_provenance(cos_ctx, "CKB-000001", tier=MemoryTier.COMPILED).unwrap()
    assert report.entries[0].source_record_id == "EVD-000001"
    assert any(lnk["target_id"] == "EVD-000001" for lnk in report.links)
    assert len(report.access_history) >= 2


def test_transport_checkpoint_and_verification_failures_surface_cleanly():
    transport, layered, legacy, _ = _make_stack()
    records = make_valid_records()
    cos_ctx = ExecutionContext(agent_id="agent-chief-of-staff")

    legacy.create_record("03 - Active Initiatives", "initiative", records["initiative"])

    # Checkpoint failure aborts update safely
    transport.fail_checkpoint_writes = True
    cp_resp = layered.update(
        cos_ctx,
        MemoryTier.AUTHORITATIVE,
        "initiative",
        "INIT-000001",
        {**records["initiative"], "status": "validated", "record_version": 2},
        expected_version=1,
        layer="03 - Active Initiatives",
    )
    transport.fail_checkpoint_writes = False
    assert cp_resp.ok is False
    assert cp_resp.error is not None
    assert cp_resp.error.code == MemoryErrorCode.CHECKPOINT_FAILED
    assert cp_resp.error.retryable is True
    with pytest.raises(CheckpointError):
        cp_resp.unwrap()

    # Corrupted write fails post-write verification
    transport.corrupt_next_write = True
    ver_resp = layered.write(
        cos_ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        records["memory-compiled-knowledge"],
    )
    assert ver_resp.ok is False
    assert ver_resp.error is not None
    assert ver_resp.error.code == MemoryErrorCode.WRITE_VERIFICATION_FAILED
    with pytest.raises(WriteVerificationError):
        ver_resp.unwrap()

    # Transport outage returns explicit retryable STORAGE_UNAVAILABLE
    transport.available = False
    out_resp = layered.read(cos_ctx, MemoryTier.AUTHORITATIVE, "KB-000001")
    assert out_resp.ok is False
    assert out_resp.error is not None
    assert out_resp.error.code == MemoryErrorCode.STORAGE_UNAVAILABLE
    assert out_resp.error.retryable is True
    with pytest.raises(DriveUnavailableError):
        out_resp.unwrap()
