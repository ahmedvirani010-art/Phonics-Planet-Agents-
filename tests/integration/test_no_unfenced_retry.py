"""A fenced write or delete is never retried without its fencing token (#69)."""

from __future__ import annotations

from typing import Any

import pytest

from core.exceptions import ConcurrencyConflictError
from services.consistency_service import TransactionCompensationLog

PATH = "X/a.json"


class Unfenced:
    """A transport with no notion of fencing tokens."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def exists(self, path: str) -> bool:
        return False

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        self.calls.append("write")

    def delete(self, path: str) -> None:
        self.calls.append("delete")


class FailsInside(Unfenced):
    """Fencing is supported, but the change itself raises TypeError."""

    def write_json(self, path: str, payload: dict[str, Any], *, fencing_token: int | None = None) -> None:
        self.calls.append(f"write:{fencing_token}")
        raise TypeError("internal")

    def delete(self, path: str, *, fencing_token: int | None = None) -> None:
        self.calls.append(f"delete:{fencing_token}")
        raise TypeError("internal")


@pytest.mark.parametrize("change", [lambda tx: tx.write_json(PATH, {}), lambda tx: tx.delete(PATH)],
                         ids=["write", "delete"])
def test_unsupported_transport_is_refused(change):
    transport = Unfenced()
    with pytest.raises(ConcurrencyConflictError, match="does not support fencing"):
        change(TransactionCompensationLog(transport, fencing_token=2))
    assert transport.calls == []


@pytest.mark.parametrize("operation", ["write", "delete"])
def test_internal_type_error_does_not_cause_an_unfenced_retry(operation):
    transport = FailsInside()
    tx = TransactionCompensationLog(transport, fencing_token=2)
    with pytest.raises(TypeError, match="internal"):
        tx.write_json(PATH, {}) if operation == "write" else tx.delete(PATH)
    assert transport.calls == [f"{operation}:2"]
