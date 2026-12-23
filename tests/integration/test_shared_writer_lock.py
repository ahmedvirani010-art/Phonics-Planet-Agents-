"""``DriveMemoryClient`` and ``MemoryService`` updates to one record cannot overwrite each other."""

from __future__ import annotations

from typing import Any

import pytest

from core.exceptions import ConcurrencyConflictError
from integrations.google_drive.drive_memory import DriveMemoryClient
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_service import MASTER_INDEX_PATH, MemoryService
from services.writer_lock import AtomicFileLeaseLock
from tests.fixtures.memory import AUTH, COS
from tests.fixtures.records import make_valid_records

FOLDER = "03 - Active Initiatives/Product Development"
INITIATIVE = make_valid_records()["initiative"]
PATH = f"{FOLDER}/{INITIATIVE['id']}.json"


def _change(title: str) -> dict[str, Any]:
    return {**INITIATIVE, "title": title, "status": "deferred", "record_version": 2}


@pytest.mark.parametrize("explicit_lock", [False, True], ids=["store-lock", "explicit-lock"])
def test_memory_service_update_during_drive_update_is_refused(tmp_path, explicit_lock):
    transport = InMemoryTestDriveTransport(
        initial_files={MASTER_INDEX_PATH: {"schema_version": "1.0.0"}, PATH: INITIATIVE}
    )
    lock = AtomicFileLeaseLock(tmp_path / "writer.lock") if explicit_lock else None
    service = MemoryService(transport, authenticator=AUTH, writer_lock=lock)
    client = DriveMemoryClient(transport, **({"writer_lock": lock} if lock else {}))
    principal = client.enforcer.auth_authority.issue_principal("agent-chief-of-staff")
    refused: list[Exception] = []
    write = transport.write_json

    def update_in_between(path: str, payload: dict[str, Any], **kwargs: Any) -> None:
        # DriveMemoryClient has read the record and is about to replace it.
        if path == PATH and payload["title"] == "from-client" and not refused:
            try:
                service.update_record(
                    FOLDER, "initiative", INITIATIVE["id"], _change("from-service"), 1, actor=COS
                )
            except ConcurrencyConflictError as exc:
                refused.append(exc)
        write(path, payload, **kwargs)

    transport.write_json = update_in_between
    client.update_record(
        FOLDER, "initiative", INITIATIVE["id"], _change("from-client"), 1, principal=principal
    )

    assert len(refused) == 1
    assert transport.read_json(PATH)["title"] == "from-client"
