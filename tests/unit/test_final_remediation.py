"""Tests for PR #24 final remediation: durable Drive audit, CLI write executor, approval-before-checkpoint, session restart, and benchmark strictness."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from functools import partial
from types import SimpleNamespace

import pytest

from core.exceptions import (
    ConcurrencyConflictError,
    DriveMemoryError,
    DriveUnavailableError,
    PermissionDeniedError,
)
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import (
    GDriveCliTransport,
    GDriveCliWriteExecutor,
    GovernedGDriveWriter,
    InMemoryTestDriveTransport,
)
from services.approval_service import ApprovalService
from services.memory_audit import DriveAuditLogger
from services.memory_authz import MemoryAuthorizer
from services.memory_service import MemoryService, RetrievalRequest
from services.retrieval_evaluation import BenchmarkCase, evaluate_benchmarks
from services.retrieval_service import HybridRetrievalService
from services.session_memory import InMemorySessionStore
from services.validation_service import ValidationService
from tests.fixtures.records import make_valid_records


def test_drive_audit_logger_persistence_restart_redaction_and_failure_visibility():
    transport = InMemoryTestDriveTransport()
    secret = "ghp_" + "Z" * 36
    logger1 = DriveAuditLogger(transport, extra_secrets=(secret,))
    ev = logger1.log_event(
        actor_id="agent-chief-of-staff",
        operation="create_record",
        resource_type="initiative",
        resource_id="INIT-000001",
        classification="internal",
        result="allowed",
        reason_code="verified",
        source_reference=f"note={secret}",
        record_version=1,
    )
    assert secret not in ev.source_reference
    assert "***REDACTED***" in ev.source_reference

    # Simulated restart: a brand-new logger instance reloads events from DriveTransport.
    logger2 = DriveAuditLogger(transport)
    reloaded = logger2.list_events(resource_id="INIT-000001")
    assert len(reloaded) == 1
    assert reloaded[0].event_id == ev.event_id
    assert secret not in reloaded[0].source_reference

    # Outage failure visibility: fail_closed=True raises DriveMemoryError and records failure.
    transport.available = False
    with pytest.raises(DriveMemoryError, match="Durable audit persistence failed"):
        logger2.log_event(
            actor_id="owner",
            operation="get_record",
            resource_type="constitution",
            resource_id="CONST-1",
            classification="owner_only",
            result="denied",
            reason_code="insufficient_clearance",
        )
    assert len(logger2.write_failures) == 1

    # fail_closed=False still captures failure visibly without swallowing silently.
    soft_logger = DriveAuditLogger(transport, fail_closed=False)
    soft_logger.log_event(
        actor_id="owner",
        operation="get_record",
        resource_type="constitution",
        resource_id="CONST-2",
        classification="owner_only",
        result="denied",
        reason_code="insufficient_clearance",
    )
    assert len(soft_logger.write_failures) == 1


def test_governed_writer_approval_before_checkpoint_and_concurrent_update_guard():
    transport = InMemoryTestDriveTransport()
    auth = ActorAuthenticator()
    authz = MemoryAuthorizer(authenticator=auth)
    audit = DriveAuditLogger(transport)
    validator = ValidationService()
    approvals = ApprovalService(validator=validator)
    owner = auth.issue("owner")
    init = make_valid_records()["initiative"]
    path = "03 - Active Initiatives/INIT-000001.json"
    transport.write_json(path, init)

    writer = GovernedGDriveWriter(
        transport,
        write_executor=transport.write_json,
        authorizer=authz,
        validator=validator,
        approvals=approvals,
        audit_logger=audit,
    )

    # Unapproved write MUST fail before creating any checkpoint.
    with pytest.raises(PermissionDeniedError):
        writer.write_governed(
            path=path,
            schema_name="initiative",
            payload={**init, "status": "validated", "record_version": 2},
            actor=owner,
            expected_version=1,
            required_approval_scope="live_listing_publish",
            approval_record=None,
        )
    assert transport.list_paths("07 - Agent Working Memory/Checkpoints/") == []

    # Simulate concurrent modification happening right after checkpoint write.
    def _racy_executor(p: str, data: dict) -> None:
        if "/Checkpoints/" in p:
            transport.write_json(p, data)
            # Simulate another writer advancing INIT-000001 to v2 before our write lands.
            transport.write_json(path, {**init, "status": "blocked", "record_version": 2})
        else:
            transport.write_json(p, data)

    racy_writer = GovernedGDriveWriter(
        transport,
        write_executor=_racy_executor,
        authorizer=authz,
        validator=validator,
        audit_logger=audit,
    )
    with pytest.raises(ConcurrencyConflictError, match="Concurrent modification detected"):
        racy_writer.write_governed(
            path=path,
            schema_name="initiative",
            payload={**init, "status": "validated", "record_version": 2},
            actor=owner,
            expected_version=1,
        )
    # Concurrent writer's record is preserved, not overwritten.
    assert transport.read_json(path)["status"] == "blocked"


def test_gdrive_cli_write_executor_update_upload_and_failure():
    calls: list[list[str]] = []

    def bound(ids: dict[str, str], **kwargs):
        executor = GDriveCliWriteExecutor(ids, authorized_writer_token="test-writer", **kwargs)
        return partial(executor, _writer_token="test-writer")

    def _fake_runner(cmd: list[str], **kwargs):
        calls.append(cmd)
        if "upload" in cmd:
            return SimpleNamespace(returncode=0, stdout=json.dumps({"id": "new-file-id-99"}), stderr="")
        return SimpleNamespace(returncode=0, stdout="{}", stderr="")

    file_map = {"03 - Active Initiatives/INIT-000001.json": "existing-id-1"}
    folder_map = {"03 - Active Initiatives": "folder-id-init"}
    executor = bound(file_map, folder_id_map=folder_map, runner=_fake_runner)

    # Read-only transport stays read-only.
    cli_ro = GDriveCliTransport(file_map)
    with pytest.raises(PermissionDeniedError):
        cli_ro.write_json("03 - Active Initiatives/INIT-000001.json", {})

    # Existing mapped file uses `gdrive mutate update`.
    executor("03 - Active Initiatives/INIT-000001.json", {"id": "INIT-000001", "record_version": 2})
    assert calls[0][:4] == ["gdrive", "mutate", "update", "existing-id-1"]

    # New file in mapped parent folder uses `gdrive mutate upload` and records new file ID.
    executor("03 - Active Initiatives/INIT-000002.json", {"id": "INIT-000002", "record_version": 1})
    assert calls[1][:3] == ["gdrive", "mutate", "upload"]
    assert file_map["03 - Active Initiatives/INIT-000002.json"] == "new-file-id-99"

    # Non-zero CLI exit raises DriveUnavailableError explicitly.
    def _failing_runner(cmd: list[str], **kwargs):
        return SimpleNamespace(returncode=1, stdout="", stderr="quota exceeded")

    bad_exec = bound(file_map, runner=_failing_runner)
    with pytest.raises(DriveUnavailableError, match="quota exceeded"):
        bad_exec("03 - Active Initiatives/INIT-000001.json", {"id": "INIT-000001"})

    # Timeout raises DriveUnavailableError explicitly.
    def _timeout_runner(cmd: list[str], **kwargs):
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=1)

    timeout_exec = bound(file_map, runner=_timeout_runner)
    with pytest.raises(DriveUnavailableError, match="invocation failed"):
        timeout_exec("03 - Active Initiatives/INIT-000001.json", {"id": "INIT-000001"})

    # Path traversal is rejected before touching subprocess or temp files.
    with pytest.raises(ValueError, match="Invalid Drive path"):
        executor("../01 - Business Constitution/Policy.json", {"id": "BAD"})


def test_session_ephemeral_vs_persistent_working_memory_across_restarts():
    shared_transport = InMemoryTestDriveTransport()
    auth = ActorAuthenticator(secret=b"a" * 32)
    authz = MemoryAuthorizer(authenticator=auth)
    ci = auth.issue("agent-customer-intelligence")
    pi = auth.issue("agent-product-innovation")
    now = datetime(2026, 12, 20, 14, 0, 0, tzinfo=UTC)

    worker1 = InMemorySessionStore(authorizer=authz, persistent_transport=shared_transport)
    worker1.put_session("SES-1", "temp", {"turn": 1}, actor=ci, now=now)
    worker1.put_working("TASK-99", "plan", {"step": "research"}, actor=ci, ttl_seconds=60, now=now)

    # Simulated process restart / second worker sharing Drive transport.
    worker2 = InMemorySessionStore(authorizer=authz, persistent_transport=shared_transport)
    assert worker2.get_session("SES-1", "temp", caller=ci, now=now) is None
    assert worker2.get_working("TASK-99", "plan", caller=ci, now=now) == {"step": "research"}
    with pytest.raises(PermissionDeniedError):
        worker2.get_working("TASK-99", "plan", caller=pi, now=now)

    # Expired persisted working entry is removed by cleanup_expired on a fresh worker.
    from datetime import timedelta

    worker3 = InMemorySessionStore(authorizer=authz, persistent_transport=shared_transport)
    assert worker3.cleanup_expired(now=now + timedelta(seconds=120)) == 1
    assert shared_transport.list_paths("07 - Agent Working Memory/Task State/") == []


def test_benchmark_strict_budget_and_exact_conflict_pair_validation():
    auth = ActorAuthenticator()
    ci = auth.issue("agent-customer-intelligence")
    records = make_valid_records()
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "classification": "internal",
            },
            "02 - Shared Business Knowledge/KB-000001.json": {
                **records["knowledge"],
                "id": "KB-000001",
                "title": "A" * 200,
                "statement": "B" * 300,
                "classification": "internal",
                "provenance": [{"source_record_id": "EVD-1"}],
            },
        }
    )
    hybrid = HybridRetrievalService(MemoryService(transport, authenticator=auth))
    # Tiny 64-token budget: even 1 oversized item (>64 tokens) MUST fail strict compliance.
    report = evaluate_benchmarks(
        hybrid,
        [
            BenchmarkCase(
                case_id="oversized",
                category="exact_lookup",
                request=RetrievalRequest(query="KB-000001", max_context_tokens=64),
                expected_record_ids=("KB-000001",),
                caller=ci,
            ),
            BenchmarkCase(
                case_id="missing-conflict",
                category="conflicting_source",
                request=RetrievalRequest(query="KB-000001"),
                expected_record_ids=("KB-000001",),
                expected_conflict_pairs=(("KB-000001", "KB-999999"),),
                caller=ci,
            ),
        ],
    )
    assert report.context_size_compliance == 0.5
    assert report.conflict_detection_accuracy == 0.0
