"""Records written by one Drive client stay readable and updatable by the other.

Rolling back to a version with only ``DriveMemoryClient`` relies on this.
"""

from __future__ import annotations

from typing import Any

import pytest

from core.write_policy import SCHEMA_BY_ID_PREFIX
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from services.memory_service import MASTER_INDEX_PATH
from services.validation_service import ValidationService
from tests.fixtures.memory import P, make_stack
from tests.fixtures.records import make_valid_records, signed

OWNER = "owner"
FOLDERS = {
    "initiative": "03 - Active Initiatives",
    "task": "03 - Active Initiatives",
    "agent-handoff": "03 - Active Initiatives",
    "evidence": "08 - Research and Evidence",
    "knowledge": "02 - Shared Business Knowledge/Product Intelligence",
    "decision": "05 - Decisions and Approvals",
    "approval": "05 - Decisions and Approvals/Owner Approval Queue",
    "quality-review": "09 - Business Deliverables/Quality Assurance",
}
# Everyone else's records are written by the owner.
WRITERS = {
    "evidence": "agent-customer-intelligence",
    "quality-review": "skill-educational-quality-assurance",
}
ACTIONS = {"evidence": "append_provisional_evidence", "quality-review": "create_qa_report"}
# Work records may be updated only by moving to an allowed next status.
NEXT_STATUS = {"initiative": "blocked", "task": "blocked"}
INDEX = {MASTER_INDEX_PATH: {"schema_version": "1.0.0"}}


def record(kind: str) -> dict[str, Any]:
    item = dict(make_valid_records()[kind])
    if kind == "knowledge":
        item.setdefault("classification", "internal")
    if kind == "agent-handoff":
        item["to_agent"] = "agent-chief-of-staff"  # the only route for a specialist
    if kind == "evidence":
        item["validation_status"] = "captured"
    return signed(item) if kind == "approval" else item


def drive_client(
    files: dict[str, Any], agent: str = OWNER
) -> tuple[InMemoryTestDriveTransport, DriveMemoryClient, Any]:
    transport = InMemoryTestDriveTransport(initial_files=files)
    client = DriveMemoryClient(transport)
    return transport, client, client.enforcer.auth_authority.issue_principal(agent)


def files_of(transport: Any) -> dict[str, Any]:
    return {path: transport.read_json(path) for path in transport.list_paths("")}


@pytest.mark.parametrize("kind", FOLDERS)
def test_memory_service_record_is_read_and_updated_by_drive_client(kind: str) -> None:
    transport, memory, _ = make_stack(initial_files=INDEX)
    item = record(kind)
    action = {"action": ACTIONS[kind]} if kind in ACTIONS else {}
    memory.create_record(FOLDERS[kind], kind, item, actor=P(WRITERS.get(kind, OWNER)), **action)

    _, client, owner = drive_client(files_of(transport))
    stored = client.get_record(FOLDERS[kind], item["id"], owner)
    assert stored["id"] == item["id"]
    ValidationService().validate_record(stored, kind)
    if kind in WRITERS:
        return  # append-only, or written only by the QA skill
    version = stored["record_version"]
    changes = {"record_version": version + 1, "status": NEXT_STATUS.get(kind, stored["status"])}
    client.update_record(
        FOLDERS[kind], kind, item["id"], {**stored, **changes}, version, principal=owner
    )
    assert client.get_record(FOLDERS[kind], item["id"], owner)["record_version"] == version + 1


@pytest.mark.parametrize("kind", FOLDERS)
def test_drive_client_record_is_read_by_memory_service(kind: str) -> None:
    transport, client, writer = drive_client(INDEX, WRITERS.get(kind, OWNER))
    item = record(kind)
    client.create_record(FOLDERS[kind], kind, item, principal=writer)

    _, memory, _ = make_stack(initial_files=files_of(transport))
    assert memory.get_record(FOLDERS[kind], item["id"], caller=P(OWNER))["id"] == item["id"]


def test_every_folder_type_here_has_an_id_prefix() -> None:
    assert set(FOLDERS) <= set(SCHEMA_BY_ID_PREFIX.values())
