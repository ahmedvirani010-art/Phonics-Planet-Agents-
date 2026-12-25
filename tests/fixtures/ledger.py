"""Run one approval through the real execution ledger on an in-memory Drive."""

from __future__ import annotations

from typing import Any

from core.canonical import canonical_content_hash
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from scripts.governance.enforcer import GovernanceEnforcer
from tests.fixtures.records import NOW, make_valid_records, signed
from tests.fixtures.roles import PUBLISHER

QUEUE = "05 - Decisions and Approvals/Owner Approval Queue"
TARGET_PATH = "03 - Active Initiatives/INIT-000001.json"


def target() -> dict[str, Any]:
    return make_valid_records()["initiative"]


def bound(approval: dict[str, Any]) -> dict[str, Any]:
    """The approval bound to ``target()`` and signed."""
    return signed({**approval, "target_content_hash": canonical_content_hash(target())})


def open_ledger(
    approval: dict[str, Any] | None = None, persisted: dict[str, Any] | None = None
) -> GovernanceEnforcer:
    files = {TARGET_PATH: persisted or target()}
    if approval is not None:
        files[f"{QUEUE}/{approval['id']}.json"] = approval
    return DriveMemoryClient(InMemoryTestDriveTransport(initial_files=files)).enforcer


def publish(
    ledger: GovernanceEnforcer,
    approval_id: str | None = "APR-000001",
    *,
    agent: str = PUBLISHER,
    path: str = TARGET_PATH,
) -> dict[str, Any]:
    """Reserve the right to publish. Nothing is published."""
    principal = ledger.auth_authority.issue_principal(agent, now=NOW)
    return ledger.reserve_execution(principal, "publish_live_listing", approval_id, path, now=NOW)
