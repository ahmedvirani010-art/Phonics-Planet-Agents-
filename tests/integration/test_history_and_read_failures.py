"""SYS-06: history stays readable; read-side Drive failures fail closed."""

from __future__ import annotations

import subprocess

import pytest

from core.exceptions import DriveUnavailableError
from integrations.google_drive.transport import GDriveCliTransport
from services.memory_service import RetrievalRequest
from services.rollout_controller import RolloutController
from tests.fixtures.memory import COS, make_stack
from tests.fixtures.records import base_envelope

LAYER = "02 - Shared Business Knowledge"


@pytest.mark.parametrize("phases", [(), ("shadow",), ("shadow", "pilot")])
def test_superseded_record_stays_readable_in_every_phase(phases: tuple[str, ...]) -> None:
    record = {
        **base_envelope("KB-000007", "superseded", "agent-chief-of-staff"),
        "statement": "Old vowel guidance.",
        "classification": "internal",
        "validation_status": "validated",
    }
    _, memory, _ = make_stack(initial_files={f"{LAYER}/KB-000007.json": record})
    for phase in phases:
        RolloutController(memory).transition_phase(phase, actor=COS, reason="test")
    assert memory.get_record(LAYER, "KB-000007", caller=COS) == record
    response = memory.retrieve(
        RetrievalRequest(
            query="vowel",
            knowledge_ids=["KB-000007"],
            time_horizon="unrestricted",
            include_review_items=True,
        ),
        caller=COS,
    )
    found = response.results if phases[-1:] == ("pilot",) else response.items
    assert "KB-000007" in [item.record_id for item in found]


@pytest.mark.parametrize(
    "behaviour",
    [subprocess.TimeoutExpired("gdrive", 1), FileNotFoundError("gdrive"), "not json"],
)
def test_drive_read_failure_raises_unavailable(monkeypatch, behaviour) -> None:
    def fake(*args: object, **kwargs: object) -> str:
        if isinstance(behaviour, Exception):
            raise behaviour
        return behaviour

    monkeypatch.setattr(subprocess, "check_output", fake)
    with pytest.raises(DriveUnavailableError):
        GDriveCliTransport({"a.json": "id"}).read_json("a.json")
