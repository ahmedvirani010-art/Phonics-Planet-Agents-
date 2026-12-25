"""An integration approval is used up only by a call that succeeds, and by only one call."""

from __future__ import annotations

from typing import Any

import pytest

from core.exceptions import IntegrationPermissionError, IntegrationTimeoutError
from integrations.audit import JsonlAuditStore
from integrations.base import ToolRequest
from integrations.canva import CanvaAdapter
from integrations.registry import ToolRegistry
from tests.integration.test_pr35_remediation import CANVA, _make_approval

APPROVAL = "APR-000301"
REQUEST = ToolRequest(
    "canva.create_design",
    "agent-product-architect",
    {"title": "Draft"},
    approval_record_id=APPROVAL,
)


class Client:
    def __init__(self) -> None:
        self.calls = 0
        self.fail = False
        self.during: Any = None

    def is_connected(self) -> bool:
        return True

    def list_tools(self) -> tuple[str, ...]:
        return ("create_design",)

    def call_tool(self, name: str, arguments: dict[str, Any], **_: Any) -> dict[str, Any]:
        self.calls += 1
        if self.during:
            self.during()
        if self.fail:
            raise IntegrationTimeoutError("provider timed out")
        return {"design_id": "DAG1", "version": 1}


def _registry(client: Client, record: dict[str, Any] | None = None, **kwargs: Any) -> ToolRegistry:
    record = record or _make_approval(APPROVAL)
    registry = ToolRegistry(approval_loader=lambda _id: record, permissions=CANVA, **kwargs)
    registry.register(CanvaAdapter(client=client))
    return registry


def test_unsigned_owner_approval_is_refused():
    client = Client()
    unsigned = {k: v for k, v in _make_approval(APPROVAL).items() if k != "signature"}
    with pytest.raises(IntegrationPermissionError, match="signature"):
        _registry(client, unsigned).invoke(REQUEST)
    assert client.calls == 0


def test_failed_call_leaves_the_approval_unused(tmp_path):
    client = Client()
    client.fail = True
    store = tmp_path / "audit.jsonl"
    registry = _registry(client, audit_store=JsonlAuditStore(store))
    with pytest.raises(IntegrationTimeoutError):
        registry.invoke(REQUEST)

    client.fail = False
    restarted = _registry(client, audit_store=JsonlAuditStore(store))
    assert restarted.invoke(REQUEST).status == "ok"
    with pytest.raises(IntegrationPermissionError, match="already been consumed"):
        _registry(client, audit_store=JsonlAuditStore(store)).invoke(REQUEST)


def test_second_call_is_refused_while_the_first_is_in_flight():
    client = Client()
    registry = _registry(client)
    refused: list[Exception] = []

    def again() -> None:
        client.during = None
        try:
            registry.invoke(REQUEST)
        except IntegrationPermissionError as exc:
            refused.append(exc)

    client.during = again
    assert registry.invoke(REQUEST).status == "ok"
    assert len(refused) == 1
    assert client.calls == 1
