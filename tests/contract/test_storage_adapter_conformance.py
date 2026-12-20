"""Storage adapter conformance tests for DriveTransport and GovernedGDriveWriter (MEM-04)."""

from __future__ import annotations

import pytest

from core.exceptions import (
    ConcurrencyConflictError,
    DriveUnavailableError,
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
from services.validation_service import ValidationService
from tests.fixtures.records import make_valid_records


def test_in_memory_transport_conformance_crud_and_outage():
    t = InMemoryTestDriveTransport()
    path = "03 - Active Initiatives/INIT-000001.json"
    payload = make_valid_records()["initiative"]

    assert t.exists(path) is False
    assert t.list_paths("03 - Active Initiatives/") == []
    with pytest.raises(FileNotFoundError):
        t.read_json(path)

    t.write_json(path, payload)
    assert t.exists(path) is True
    assert t.read_json(path) == payload
    assert t.list_paths("03 - Active Initiatives/") == [path]

    # Returned objects are deep copies (caller mutation must not corrupt store).
    copy_rec = t.read_json(path)
    copy_rec["status"] = "mutated_locally"
    assert t.read_json(path)["status"] == payload["status"]

    # Delete removes record cleanly.
    t.delete(path)
    assert t.exists(path) is False

    # Outage fails explicitly across all operations.
    t.available = False
    with pytest.raises(DriveUnavailableError):
        t.exists(path)
    with pytest.raises(DriveUnavailableError):
        t.list_paths("")
    with pytest.raises(DriveUnavailableError):
        t.read_json(path)
    with pytest.raises(DriveUnavailableError):
        t.write_json(path, payload)


def test_gdrive_cli_transport_is_strictly_read_only():
    cli = GDriveCliTransport(file_id_map={"00 - Master Index/index.json": "file-123"})
    assert cli.exists("00 - Master Index/index.json") is True
    assert cli.exists("missing.json") is False
    assert cli.list_paths("00 -") == ["00 - Master Index/index.json"]

    with pytest.raises(FileNotFoundError):
        cli.read_json("missing.json")
    with pytest.raises(PermissionDeniedError, match="Direct unreviewed CLI writes disabled"):
        cli.write_json("00 - Master Index/index.json", {"bad": True})


def test_governed_writer_conformance_auth_validation_concurrency_verify_audit():
    transport = InMemoryTestDriveTransport()
    auth = ActorAuthenticator()
    authz = MemoryAuthorizer(authenticator=auth)
    audit = AppendOnlyMemoryAuditLogger()
    validator = ValidationService()
    owner = auth.issue("owner")
    ci = auth.issue("agent-customer-intelligence")

    writer = GovernedGDriveWriter(
        transport,
        write_executor=transport.write_json,
        authorizer=authz,
        validator=validator,
        audit_logger=audit,
    )
    init = make_valid_records()["initiative"]
    path = "03 - Active Initiatives/INIT-000001.json"

    # Unauthenticated string actor rejected.
    with pytest.raises(PermissionDeniedError):
        writer.write_governed(path=path, schema_name="initiative", payload=init, actor="owner")

    # Unauthorized specialist rejected.
    with pytest.raises(PermissionDeniedError):
        writer.write_governed(path=path, schema_name="initiative", payload=init, actor=ci)

    # Schema-invalid write rejected before mutation.
    bad = {**init}
    del bad["acceptance_criteria"]
    with pytest.raises(Exception, match="acceptance_criteria"):
        writer.write_governed(path=path, schema_name="initiative", payload=bad, actor=owner)
    assert transport.exists(path) is False

    # Valid create verified & audited.
    created = writer.write_governed(path=path, schema_name="initiative", payload=init, actor=owner)
    assert created["verified"] is True

    # Version conflict rejected.
    with pytest.raises(ConcurrencyConflictError):
        writer.write_governed(
            path=path,
            schema_name="initiative",
            payload={**init, "record_version": 2},
            actor=owner,
            expected_version=5,
        )

    # Direct write to protected layer without approval scope is denied.
    with pytest.raises(PermissionDeniedError, match="protected layer"):
        writer.write_governed(
            path="01 - Business Constitution/Policy.json",
            schema_name="initiative",
            payload=init,
            actor=owner,
        )

    # Non-incremented record_version on update is rejected.
    with pytest.raises(ValueError, match="increment record_version to 2"):
        writer.write_governed(
            path=path,
            schema_name="initiative",
            payload={**init, "status": "validated", "record_version": 5},
            actor=owner,
            expected_version=1,
        )

    # Update with corrupt write fails post-write verification while keeping checkpoint intact.
    def _corrupt(p: str, data: dict) -> None:
        transport.write_json(p, data if "/Checkpoints/" in p else {**data, "record_version": 99})

    bad_writer = GovernedGDriveWriter(
        transport,
        write_executor=_corrupt,
        authorizer=authz,
        validator=validator,
        audit_logger=audit,
    )
    with pytest.raises(WriteVerificationError):
        bad_writer.write_governed(
            path=path,
            schema_name="initiative",
            payload={**init, "status": "validated", "record_version": 2},
            actor=owner,
            expected_version=1,
        )
    assert transport.exists("07 - Agent Working Memory/Checkpoints/pre-update-INIT-000001-v1.json")

    events = audit.list_events()
    assert any(e.result == "denied" and e.reason_code == "authorization_denied" for e in events)
    assert any(e.result == "denied" and e.reason_code == "schema_validation_failed" for e in events)
    assert any(e.result == "denied" and e.reason_code == "protected_layer_requires_approval" for e in events)
    assert any(e.result == "denied" and e.reason_code == "version_conflict" for e in events)
    assert any(e.result == "denied" and e.reason_code == "invalid_version_increment" for e in events)
    assert any(e.result == "error" and e.reason_code == "write_verification_failed" for e in events)
    assert any(e.result == "allowed" and e.reason_code == "verified" for e in events)
