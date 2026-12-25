"""Shared authentication-resolution + authorization layer for the memory services.

Authentication is performed by `ActorAuthenticator` (signed principals); authorization is
performed here and by `GovernanceService` (default-deny allowlist). Services never trust a
caller-supplied agent-id string for writes, and never elevate string readers above `internal`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from typing import Any

from core.exceptions import GovernanceViolationError, PermissionDeniedError
from core.identity import ActorAuthenticator, ActorPrincipal, Reader, resolve_reader
from core.pipeline_profiles import active_profile
from core.review_scope import opened_by_review, records_opened
from core.write_policy import CHECKPOINTS, WORKING_MEMORY, within
from services.governance_service import GovernanceService
from services.memory_taxonomy import MemoryTaxonomy

WRITE_ACTION = "write_drive_governed"
PROPOSE_ACTION = "propose_diff"


class MemoryAuthorizer:
    """Resolves callers to readers and authorizes writes through the trusted governance layer."""

    def __init__(
        self,
        *,
        authenticator: ActorAuthenticator | None = None,
        governance: GovernanceService | None = None,
        taxonomy: MemoryTaxonomy | None = None,
        clearances: dict[str, str] | None = None,
    ) -> None:
        self.authenticator = authenticator or ActorAuthenticator()
        self.governance = governance or GovernanceService()
        self.taxonomy = taxonomy or MemoryTaxonomy.from_yaml()
        self.clearances = clearances
        # Internal, trusted reader used only by service code (never accepted from callers).
        self.system_reader = Reader("owner", True)

    # ``MemoryService(strict_auth=False)`` turns this off.
    strict = True
    # Set by the owning service. Without it, no record opens through a review.
    transport: Any = None

    def reader(self, caller: Any, *, now: datetime | None = None) -> Reader:
        if self.strict and isinstance(caller, str):
            caller = None  # an unsigned name proves nothing
        reader = resolve_reader(caller, self.authenticator, now=now)
        if not reader.authenticated:
            return reader
        named = records_opened(self.transport, reader.agent_id, self.governance.policy.contract)
        return replace(reader, review_records=named) if named else reader

    def can_read(self, reader: Reader, classification: Any) -> bool:
        if reader is self.system_reader:
            return True
        return self.taxonomy.can_read(reader, classification, self.clearances)

    def can_read_path(self, reader: Reader, path: str) -> bool:
        """Folder limits from the permission contract. Classification is checked separately."""
        if reader is self.system_reader:
            return True
        if reader.authenticated and reader.agent_id is not None:
            return self.governance.may_read(reader.agent_id, path) or opened_by_review(
                path, reader.review_records
            )
        if active_profile().target:
            return False  # need-to-know starts with knowing who asks
        # An unproven name owns no working-memory folder.
        return not within(path, WORKING_MEMORY) or within(path, CHECKPOINTS)

    def authorize_write(
        self,
        actor: Any,
        *,
        action: str = WRITE_ACTION,
        resource: str = "memory",
        classification: Any = None,
        owner_only: bool = False,
        now: datetime | None = None,
        update: bool = False,
    ) -> ActorPrincipal:
        """Verify the principal, run governance authorization, and check data clearance."""
        principal = self.authenticator.verify(actor, now=now)
        if owner_only and principal.agent_id != "owner":
            raise PermissionDeniedError(f"Action on '{resource}' requires the owner")
        if principal.agent_id != "owner":
            try:
                self.governance.authorize_write(
                    principal.agent_id, action, resource, update=update
                )
            except GovernanceViolationError as exc:
                raise PermissionDeniedError(str(exc)) from exc
        if classification is not None and not self.taxonomy.can_read(
            Reader(principal.agent_id, True), classification, self.clearances
        ):
            raise PermissionDeniedError(
                f"Agent '{principal.agent_id}' lacks clearance for '{classification}' data"
            )
        return principal


Listener = Callable[[str], None]


class ListenerMixin:
    """Cache-invalidation hook registry."""

    _listeners: list[Listener]

    def add_listener(self, listener: Listener) -> None:
        self._listeners.append(listener)

    def _notify(self, reason: str) -> None:
        for fn in self._listeners:
            fn(reason)
