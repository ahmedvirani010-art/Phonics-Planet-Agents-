"""Unit tests for LayeredMemoryService, 4-tier adapters, idempotency, and audit redaction."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import (
    IdempotencyConflictError,
    PermissionDeniedError,
    RecordNotFoundError,
    SchemaValidationError,
)
from core.execution_context import ExecutionContext
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory import (
    LayeredMemoryService,
    MemoryAccessEvent,
    MemoryAuditLogger,
    MemoryErrorCode,
    MemoryOperation,
    MemoryTier,
    SearchQuery,
)
from tests.fixtures.records import make_valid_records


def _setup() -> tuple[InMemoryTestDriveTransport, LayeredMemoryService, list[MemoryAccessEvent]]:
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
        }
    )
    svc = LayeredMemoryService(transport, audit_logger=audit)
    return transport, svc, events


def test_session_tier_is_ephemeral_and_expires():
    transport, svc, _ = _setup()
    ctx = ExecutionContext(agent_id="agent-customer-intelligence", task_id="TASK-000001")
    session = make_valid_records()["memory-session"]
    # Use a dynamic far-future expiry so the test is clock-independent.
    session["expires_at"] = (datetime.now(UTC) + timedelta(hours=1)).isoformat().replace(
        "+00:00", "Z"
    )

    write_resp = svc.write(ctx, MemoryTier.SESSION, "memory-session", session)
    assert write_resp.ok is True
    assert write_resp.contract_version == "1.0.0"
    assert write_resp.data is not None
    # Session tier must NEVER write to Google Drive transport.
    assert not any("SES-000001" in p for p in transport.list_paths(""))

    read_resp = svc.read(ctx, MemoryTier.SESSION, "SES-000001")
    assert read_resp.ok is True
    assert read_resp.data is not None
    assert read_resp.data["entries"]["focus"] == "CVC blending parent interviews"

    # Expired session record must not be returned.
    expired_session = {
        **session,
        "id": "SES-000002",
        "expires_at": (datetime.now(UTC) - timedelta(minutes=5)).isoformat().replace("+00:00", "Z"),
    }
    svc.write(ctx, MemoryTier.SESSION, "memory-session", expired_session)
    exp_resp = svc.read(ctx, MemoryTier.SESSION, "SES-000002")
    assert exp_resp.ok is False
    assert exp_resp.error is not None
    assert exp_resp.error.code == MemoryErrorCode.NOT_FOUND
    with pytest.raises(RecordNotFoundError):
        exp_resp.unwrap()


def test_working_state_enforces_per_agent_folder_isolation():
    transport, svc, _ = _setup()
    ci_ctx = ExecutionContext(agent_id="agent-customer-intelligence")
    pi_ctx = ExecutionContext(agent_id="agent-product-innovation")
    wrk = make_valid_records()["memory-working-state"]

    ok_resp = svc.write(ci_ctx, MemoryTier.WORKING, "memory-working-state", wrk)
    assert ok_resp.ok is True
    assert ok_resp.data is not None
    assert ok_resp.data.path == (
        "07 - Agent Working Memory/Customer Intelligence/WRK-000001.json"
    )
    assert transport.exists(ok_resp.data.path)

    # Another specialist cannot write into Customer Intelligence's working memory folder.
    cross_resp = svc.write(
        pi_ctx,
        MemoryTier.WORKING,
        "memory-working-state",
        {**wrk, "id": "WRK-000002", "agent_id": "agent-customer-intelligence"},
    )
    assert cross_resp.ok is False
    assert cross_resp.error is not None
    assert cross_resp.error.code == MemoryErrorCode.PERMISSION_DENIED
    with pytest.raises(PermissionDeniedError):
        cross_resp.unwrap()


def test_invalid_write_fails_safely_with_actionable_error():
    _, svc, events = _setup()
    ctx = ExecutionContext(agent_id="agent-chief-of-staff")
    bad_ckb = make_valid_records()["memory-compiled-knowledge"]
    bad_ckb["claims"] = []  # violates minItems: 1

    resp = svc.write(ctx, MemoryTier.COMPILED, "memory-compiled-knowledge", bad_ckb)
    assert resp.ok is False
    assert resp.error is not None
    assert resp.error.code == MemoryErrorCode.VALIDATION_FAILED
    assert resp.error.field_path == "$.claims"
    assert resp.error.remediation is not None
    with pytest.raises(SchemaValidationError):
        resp.unwrap()

    assert events[-1].ok is False
    assert events[-1].error_code == MemoryErrorCode.VALIDATION_FAILED.value


def test_idempotent_write_update_and_link_prevent_duplicates():
    transport, svc, _ = _setup()
    ctx = ExecutionContext(agent_id="agent-chief-of-staff")
    ckb = make_valid_records()["memory-compiled-knowledge"]

    first = svc.write(
        ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        ckb,
        idempotency_key="compile-ckb-001",
    )
    replay = svc.write(
        ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        ckb,
        idempotency_key="compile-ckb-001",
    )
    assert first.ok is True and first.idempotent_replay is False
    assert replay.ok is True and replay.idempotent_replay is True
    assert replay.data == first.data
    assert len(transport.list_paths("02 - Shared Business Knowledge/Compiled/")) == 1

    # Reusing the same idempotency key with a mutated payload must fail explicitly.
    mutated = {**ckb, "summary": "Different summary text"}
    conflict = svc.write(
        ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        mutated,
        idempotency_key="compile-ckb-001",
    )
    assert conflict.ok is False
    assert conflict.error is not None
    assert conflict.error.code == MemoryErrorCode.IDEMPOTENCY_CONFLICT
    with pytest.raises(IdempotencyConflictError):
        conflict.unwrap()

    # Duplicate creation without an idempotency key must fail with DUPLICATE_RECORD.
    dup = svc.write(ctx, MemoryTier.COMPILED, "memory-compiled-knowledge", ckb)
    assert dup.ok is False
    assert dup.error is not None
    assert dup.error.code == MemoryErrorCode.DUPLICATE_RECORD

    # Idempotent link creation must not allocate a second LNK-* record.
    link1 = svc.link(ctx, "CKB-000001", "EVD-000001", "derived_from", idempotency_key="lnk-001")
    link2 = svc.link(ctx, "CKB-000001", "EVD-000001", "derived_from", idempotency_key="lnk-001")
    assert link1.ok is True and link2.ok is True
    assert link2.idempotent_replay is True
    assert link1.data is not None and link2.data is not None
    assert link1.data.record_id == link2.data.record_id
    assert len(transport.list_paths("02 - Shared Business Knowledge/Links/")) == 1


def test_supersede_archive_search_and_provenance():
    transport, svc, _ = _setup()
    cos_ctx = ExecutionContext(agent_id="agent-chief-of-staff")
    ci_ctx = ExecutionContext(agent_id="agent-customer-intelligence")

    ckb_v1 = make_valid_records()["memory-compiled-knowledge"]
    ckb_v2 = {
        **ckb_v1,
        "id": "CKB-000002",
        "title": "Updated CVC blending synthesis",
        "summary": "Updated summary with stronger classroom evidence.",
    }
    assert svc.write(cos_ctx, MemoryTier.COMPILED, "memory-compiled-knowledge", ckb_v1).ok

    sup_resp = svc.supersede(
        cos_ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        "CKB-000001",
        ckb_v2,
        expected_version=1,
        reason="Stronger evidence available",
    )
    assert sup_resp.ok is True
    assert sup_resp.data is not None
    assert sup_resp.data.superseded_by == "CKB-000002"
    assert sup_resp.data.link_id == "LNK-000001"

    # Default search excludes superseded records.
    hits_default = svc.search(
        cos_ctx, MemoryTier.COMPILED, SearchQuery(text="CVC blending")
    ).unwrap()
    assert [h.record_id for h in hits_default] == ["CKB-000002"]

    hits_all = svc.search(
        cos_ctx,
        MemoryTier.COMPILED,
        SearchQuery(text="CVC blending", include_superseded=True),
    ).unwrap()
    assert {h.record_id for h in hits_all} == {"CKB-000001", "CKB-000002"}

    # Specialists cannot archive controlled records; Chief of Staff can.
    denied = svc.archive(
        ci_ctx,
        MemoryTier.AUTHORITATIVE,
        "evidence",
        "EVD-000001",
        expected_version=1,
        reason="Attempted specialist archive",
        layer="08 - Research and Evidence/Raw Research",
    )
    assert denied.ok is False
    assert denied.error is not None
    assert denied.error.code == MemoryErrorCode.PERMISSION_DENIED

    evd = make_valid_records()["evidence"]
    svc.write(
        ci_ctx,
        MemoryTier.AUTHORITATIVE,
        "evidence",
        evd,
        layer="08 - Research and Evidence/Raw Research",
    )
    archived = svc.archive(
        cos_ctx,
        MemoryTier.AUTHORITATIVE,
        "evidence",
        "EVD-000001",
        expected_version=1,
        reason="Retiring synthetic fixture",
        layer="08 - Research and Evidence/Raw Research",
    )
    assert archived.ok is True
    assert archived.data is not None
    assert archived.data.archive_path == "99 - Archive/EVD-000001-v2.json"
    assert transport.exists(archived.data.archive_path)

    # Provenance report includes entries, links, and access history.
    prov = svc.get_provenance(cos_ctx, "CKB-000002", tier=MemoryTier.COMPILED).unwrap()
    assert len(prov.entries) >= 1
    assert any(lnk["link_type"] == "supersedes" for lnk in prov.links)
    assert len(prov.access_history) >= 1


def test_audit_logger_redacts_secrets_and_never_logs_payloads(caplog: pytest.LogCaptureFixture):
    fake_bearer = "Bearer sk_live_secret_token_9876543210"
    fake_gh = "ghp_" + "A" * 36
    events: list[MemoryAccessEvent] = []
    audit = MemoryAuditLogger(sink=events.append)
    transport = InMemoryTestDriveTransport()
    svc = LayeredMemoryService(transport, audit_logger=audit)

    ctx = ExecutionContext(
        agent_id="agent-chief-of-staff",
        task_id=f"TASK-{fake_bearer}",
    )
    with caplog.at_level(logging.INFO, logger="phonics_planet.memory_audit"):
        audit.record(
            ctx,
            operation=MemoryOperation.WRITE.value,
            tier=MemoryTier.COMPILED.value,
            record_id="CKB-000001",
            layer="02 - Shared Business Knowledge/Compiled",
            allowed=True,
            ok=True,
            provenance_summary=f"token={fake_gh}",
        )
    assert svc is not None
    assert len(events) == 1
    assert fake_gh not in events[0].provenance_summary
    assert "***REDACTED***" in events[0].provenance_summary
    assert "sk_live_secret_token_9876543210" not in (events[0].task_id or "")
    assert "***REDACTED***" in (events[0].task_id or "")
    assert fake_gh not in caplog.text
    assert "sk_live_secret_token_9876543210" not in caplog.text


def test_cos_working_state_tier_boundaries_and_supersede_idempotency():
    transport, svc, _ = _setup()
    cos_ctx = ExecutionContext(agent_id="agent-chief-of-staff")

    # 1. Chief of Staff can write to its own working memory folder.
    wrk = {
        **make_valid_records()["memory-working-state"],
        "id": "WRK-000010",
        "created_by": "agent-chief-of-staff",
        "owner": "agent-chief-of-staff",
        "agent_id": "agent-chief-of-staff",
    }
    cos_wrk = svc.write(cos_ctx, MemoryTier.WORKING, "memory-working-state", wrk)
    assert cos_wrk.ok is True
    assert cos_wrk.data is not None
    assert cos_wrk.data.path == "07 - Agent Working Memory/Chief of Staff/WRK-000010.json"

    # 2. Compiled tier cannot write outside compiled/links root folders.
    ckb = make_valid_records()["memory-compiled-knowledge"]
    escape_resp = svc.write(
        cos_ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        ckb,
        layer="08 - Research and Evidence/Raw Research",
    )
    assert escape_resp.ok is False
    assert escape_resp.error is not None
    assert escape_resp.error.code == MemoryErrorCode.PERMISSION_DENIED

    # 3. Working tier cannot write outside 07 - Agent Working Memory.
    wrk_escape = svc.write(
        cos_ctx,
        MemoryTier.WORKING,
        "memory-working-state",
        {**wrk, "id": "WRK-000011"},
        layer="03 - Active Initiatives",
    )
    assert wrk_escape.ok is False
    assert wrk_escape.error is not None
    assert wrk_escape.error.code == MemoryErrorCode.PERMISSION_DENIED

    # 4. supersede() preflights old_record_id before writing new_record (no orphan on failure).
    ckb_v2 = {**ckb, "id": "CKB-000002", "title": "V2"}
    missing_sup = svc.supersede(
        cos_ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        "CKB-999999",
        ckb_v2,
        expected_version=1,
        reason="Nonexistent old record",
    )
    assert missing_sup.ok is False
    assert missing_sup.error is not None
    assert missing_sup.error.code == MemoryErrorCode.NOT_FOUND
    assert not transport.exists("02 - Shared Business Knowledge/Compiled/CKB-000002.json")

    # 5. Repeated supersede() with the same idempotency_key replays cleanly without conflict.
    assert svc.write(cos_ctx, MemoryTier.COMPILED, "memory-compiled-knowledge", ckb).ok
    sup1 = svc.supersede(
        cos_ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        "CKB-000001",
        ckb_v2,
        expected_version=1,
        reason="Initial supersession",
        idempotency_key="sup-ckb-1-to-2",
    )
    sup2 = svc.supersede(
        cos_ctx,
        MemoryTier.COMPILED,
        "memory-compiled-knowledge",
        "CKB-000001",
        ckb_v2,
        expected_version=1,
        reason="Initial supersession",
        idempotency_key="sup-ckb-1-to-2",
    )
    assert sup1.ok is True and sup1.idempotent_replay is False
    assert sup2.ok is True and sup2.idempotent_replay is True
    assert sup2.data == sup1.data
