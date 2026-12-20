"""Unit tests for MEM-04 remediation: governed Drive writer, interfaces, session store, audit, direct-read authz."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import (
    ConcurrencyConflictError,
    GovernanceViolationError,
    PermissionDeniedError,
    WriteVerificationError,
)
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import (
    GDriveCliTransport,
    GovernedGDriveWriter,
    InMemoryTestDriveTransport,
)
from services.memory_audit import AppendOnlyMemoryAuditLogger
from services.memory_authz import MemoryAuthorizer
from services.memory_interfaces import (
    GraphReader,
    KnowledgeReader,
    MemoryAuditLogger,
    MemoryReader,
    MemorySearcher,
    MemoryWriter,
    SessionMemoryStore,
)
from services.memory_service import MemoryService
from services.session_memory import InMemorySessionStore
from services.validation_service import ValidationService
from tests.fixtures.records import make_valid_records


def _make_service() -> tuple[
    InMemoryTestDriveTransport,
    ActorAuthenticator,
    AppendOnlyMemoryAuditLogger,
    MemoryService,
]:
    auth = ActorAuthenticator()
    audit = AppendOnlyMemoryAuditLogger()
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "classification": "internal",
            },
            "01 - Business Constitution/Secret-Strategy.json": {
                "id": "CONST-000001",
                "record_version": 1,
                "classification": "owner_only",
            },
            "05 - Decisions and Approvals/Owner Approval Queue/APR-000001.json": {
                "id": "APR-000001",
                "status": "pending",
                "classification": "owner_only",
            },
            "07 - Agent Working Memory/Checkpoints/pre-secret.json": {
                "id": "CHK-000001",
                "record_version": 1,
                "classification": "owner_only",
            },
            "03 - Active Initiatives/INIT-000001.json": {
                **make_valid_records()["initiative"],
                "classification": "internal",
            },
        }
    )
    mem = MemoryService(transport, authenticator=auth, audit_logger=audit)
    return transport, auth, audit, mem


def test_memory_service_satisfies_mem04_protocols():
    _, auth, audit, mem = _make_service()
    assert isinstance(mem, MemoryReader)
    assert isinstance(mem, MemoryWriter)
    assert isinstance(mem, MemorySearcher)
    assert isinstance(mem, GraphReader)
    assert isinstance(mem, KnowledgeReader)
    assert isinstance(audit, MemoryAuditLogger)
    assert isinstance(InMemorySessionStore(authorizer=MemoryAuthorizer(authenticator=auth)), SessionMemoryStore)


def test_direct_read_methods_enforce_classification_and_log_audit():
    _, auth, audit, mem = _make_service()
    owner = auth.issue("owner")
    ci = auth.issue("agent-customer-intelligence")

    # Protected/owner_only record denied to unauthenticated caller and specialist.
    with pytest.raises(PermissionDeniedError):
        mem.get_record("01 - Business Constitution", "Secret-Strategy")
    with pytest.raises(PermissionDeniedError):
        mem.get_record("01 - Business Constitution", "Secret-Strategy", caller=ci)

    # Owner can read owner_only record.
    assert mem.get_record("01 - Business Constitution", "Secret-Strategy", caller=owner)["id"] == "CONST-000001"

    # Pending approvals hide owner_only records from unauthenticated callers.
    assert mem.get_pending_approvals() == []
    assert len(mem.get_pending_approvals(caller=owner)) == 1

    # Owner_only checkpoint denied to specialist, allowed to owner.
    with pytest.raises(PermissionDeniedError):
        mem.load_checkpoint("pre-secret", caller=ci)
    assert mem.load_checkpoint("pre-secret", caller=owner)["id"] == "CHK-000001"

    # Audit events capture both denials and allows.
    events = audit.list_events()
    assert any(e.result == "denied" and e.resource_id == "Secret-Strategy" for e in events)
    assert any(e.result == "allowed" and e.resource_id == "Secret-Strategy" for e in events)


def test_governed_gdrive_writer_separates_readonly_and_enforces_controls():
    transport = InMemoryTestDriveTransport()
    auth = ActorAuthenticator()
    authz = MemoryAuthorizer(authenticator=auth)
    audit = AppendOnlyMemoryAuditLogger()
    validator = ValidationService()
    owner = auth.issue("owner")

    # Read-only CLI transport remains disabled for direct writes.
    cli = GDriveCliTransport(file_id_map={})
    with pytest.raises(PermissionDeniedError):
        cli.write_json("03 - Active Initiatives/INIT-000001.json", {})

    # Governed writer without write_executor fails explicitly and audits denial.
    unconfigured = GovernedGDriveWriter(
        transport, authorizer=authz, validator=validator, audit_logger=audit
    )
    init = make_valid_records()["initiative"]
    with pytest.raises(PermissionDeniedError, match="not configured"):
        unconfigured.write_governed(
            path="03 - Active Initiatives/INIT-000001.json",
            schema_name="initiative",
            payload=init,
            actor=owner,
        )
    assert audit.list_events(result_filter=None) if False else any(
        e.reason_code == "write_executor_unavailable" for e in audit.list_events()
    )

    # Configured governed writer validates, writes, reads back, checkpoints updates, and audits.
    writer = GovernedGDriveWriter(
        transport,
        write_executor=transport.write_json,
        authorizer=authz,
        validator=validator,
        audit_logger=audit,
    )
    res = writer.write_governed(
        path="03 - Active Initiatives/INIT-000001.json",
        schema_name="initiative",
        payload=init,
        actor=owner,
    )
    assert res["verified"] is True

    # Stale expected_version fails with ConcurrencyConflictError.
    with pytest.raises(ConcurrencyConflictError):
        writer.write_governed(
            path="03 - Active Initiatives/INIT-000001.json",
            schema_name="initiative",
            payload={**init, "record_version": 2},
            actor=owner,
            expected_version=99,
        )

    # Valid update creates checkpoint.
    upd = writer.write_governed(
        path="03 - Active Initiatives/INIT-000001.json",
        schema_name="initiative",
        payload={**init, "status": "validated", "record_version": 2},
        actor=owner,
        expected_version=1,
    )
    assert upd["checkpoint_path"] is not None
    assert transport.exists(upd["checkpoint_path"])

    # Corrupted persisted write fails read-back verification.
    def _corrupt_executor(path: str, payload: dict) -> None:
        if "/Checkpoints/" in path:
            transport.write_json(path, payload)
        else:
            transport.write_json(path, {**payload, "record_version": -1})

    corrupt_writer = GovernedGDriveWriter(
        transport,
        write_executor=_corrupt_executor,
        authorizer=authz,
        validator=validator,
        audit_logger=audit,
    )
    with pytest.raises(WriteVerificationError):
        corrupt_writer.write_governed(
            path="03 - Active Initiatives/INIT-000001.json",
            schema_name="initiative",
            payload={**init, "status": "prioritized", "record_version": 3},
            actor=owner,
            expected_version=2,
        )


def test_session_and_working_memory_lifecycle_and_cot_prohibition():
    auth = ActorAuthenticator()
    store = InMemorySessionStore(authorizer=MemoryAuthorizer(authenticator=auth))
    ci = auth.issue("agent-customer-intelligence")
    pi = auth.issue("agent-product-innovation")
    now = datetime(2026, 12, 20, 12, 0, 0, tzinfo=UTC)

    store.put_session("S1", "context", {"topic": "CVC"}, actor=ci, ttl_seconds=60, now=now)
    store.put_working("TASK-1", "draft", {"steps": 3}, actor=ci, ttl_seconds=3600, now=now)

    assert store.get_session("S1", "context", caller=ci, now=now) == {"topic": "CVC"}
    with pytest.raises(PermissionDeniedError):
        store.get_session("S1", "context", caller=pi, now=now)

    # Session expires after 60s, working memory still alive.
    later = now + timedelta(seconds=120)
    assert store.get_session("S1", "context", caller=ci, now=later) is None
    assert store.get_working("TASK-1", "draft", caller=ci, now=later) == {"steps": 3}

    # Hidden chain-of-thought keys are rejected.
    with pytest.raises(GovernanceViolationError, match="chain-of-thought"):
        store.put_working("TASK-1", "bad", {"chain_of_thought": "secret"}, actor=ci, now=now)

    assert store.cleanup_expired(now=now + timedelta(days=2)) == 1
