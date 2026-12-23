"""Lifecycle-managed session and working memory store (MEM-04).

Explicitly separates ephemeral vs persistent state:
- **Session memory (`put_session` / `get_session`):** Strictly ephemeral, session-scoped
  execution context. Expires by TTL or process restart; never written to Google Drive.
- **Working memory (`put_working` / `get_working`):** Task-scoped structured intermediate
  artefacts. Ephemeral by default; when `persistent_transport` (a `DriveTransport`) is
  supplied, entries are persisted under `07 - Agent Working Memory/Task State/` so they
  survive process restarts and can be shared across worker processes with owner isolation
  and TTL enforcement.

Explicitly forbids persisting hidden chain-of-thought or unrestricted internal reasoning.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from core.exceptions import GovernanceViolationError, PermissionDeniedError
from core.identity import ActorPrincipal
from services.memory_authz import MemoryAuthorizer

FORBIDDEN_REASONING_KEYS: frozenset[str] = frozenset(
    {
        "chain_of_thought",
        "hidden_reasoning",
        "internal_monologue",
        "scratch_reasoning",
        "raw_thoughts",
    }
)


def _utc_now(now: datetime | None = None) -> datetime:
    return (now or datetime.now(UTC)).astimezone(UTC)


def _assert_no_hidden_reasoning(payload: dict[str, Any]) -> None:
    def _walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                norm = str(key).strip().lower()
                if norm in FORBIDDEN_REASONING_KEYS:
                    raise GovernanceViolationError(
                        f"Persisting hidden chain-of-thought field '{path}.{key}' is prohibited; "
                        "store structured task state, decisions, observations, or approved summaries."
                    )
                _walk(value, f"{path}.{key}")
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                _walk(item, f"{path}[{idx}]")

    _walk(payload, "$")


@dataclass(frozen=True)
class _ScopedEntry:
    scope_type: str  # "session" | "working"
    scope_id: str
    key: str
    owner_id: str
    value: dict[str, Any]
    created_at: datetime
    expires_at: datetime


DEFAULT_WORKING_PREFIX = "07 - Agent Working Memory/Task State"


class InMemorySessionStore:
    """Session-scoped (ephemeral) and task-scoped working memory with TTL expiry and cleanup."""

    def __init__(
        self,
        *,
        authorizer: MemoryAuthorizer | None = None,
        default_session_ttl_seconds: float = 3600.0,
        default_working_ttl_seconds: float = 86400.0,
        persistent_transport: Any = None,
        working_prefix: str = DEFAULT_WORKING_PREFIX,
    ) -> None:
        self._authz = authorizer or MemoryAuthorizer()
        self.default_session_ttl_seconds = default_session_ttl_seconds
        self.default_working_ttl_seconds = default_working_ttl_seconds
        self._persistent_transport = persistent_transport
        self._working_prefix = working_prefix.strip().strip("/")
        self._session_entries: dict[tuple[str, str], _ScopedEntry] = {}
        self._working_entries: dict[tuple[str, str], _ScopedEntry] = {}

    def _working_path(self, task_id: str, key: str) -> str:
        safe_task = task_id.strip().replace("/", "_")
        safe_key = key.strip().replace("/", "_")
        return f"{self._working_prefix}/{safe_task}__{safe_key}.json"

    def _persist_working(self, entry: _ScopedEntry) -> None:
        if self._persistent_transport is None:
            return
        self._persistent_transport.write_json(
            self._working_path(entry.scope_id, entry.key),
            {
                "scope_type": entry.scope_type,
                "scope_id": entry.scope_id,
                "key": entry.key,
                "owner_id": entry.owner_id,
                "value": copy.deepcopy(entry.value),
                "created_at": entry.created_at.isoformat().replace("+00:00", "Z"),
                "expires_at": entry.expires_at.isoformat().replace("+00:00", "Z"),
            },
        )

    def _load_persisted_working(self, task_id: str, key: str | None) -> list[_ScopedEntry]:
        if self._persistent_transport is None:
            return []
        loaded: list[_ScopedEntry] = []
        if key is not None:
            path = self._working_path(task_id, key)
            if self._persistent_transport.exists(path):
                raw = self._persistent_transport.read_json(path)
                loaded.append(
                    _ScopedEntry(
                        scope_type=str(raw["scope_type"]),
                        scope_id=str(raw["scope_id"]),
                        key=str(raw["key"]),
                        owner_id=str(raw["owner_id"]),
                        value=copy.deepcopy(raw["value"]),
                        created_at=datetime.fromisoformat(str(raw["created_at"])),
                        expires_at=datetime.fromisoformat(str(raw["expires_at"])),
                    )
                )
            return loaded
        prefix = f"{self._working_prefix}/{task_id.strip().replace('/', '_')}__"
        for path in self._persistent_transport.list_paths(prefix):
            raw = self._persistent_transport.read_json(path)
            loaded.append(
                _ScopedEntry(
                    scope_type=str(raw["scope_type"]),
                    scope_id=str(raw["scope_id"]),
                    key=str(raw["key"]),
                    owner_id=str(raw["owner_id"]),
                    value=copy.deepcopy(raw["value"]),
                    created_at=datetime.fromisoformat(str(raw["created_at"])),
                    expires_at=datetime.fromisoformat(str(raw["expires_at"])),
                )
            )
        return loaded

    def _put(
        self,
        store: dict[tuple[str, str], _ScopedEntry],
        scope_type: str,
        scope_id: str,
        key: str,
        value: dict[str, Any],
        *,
        actor: ActorPrincipal,
        ttl_seconds: float | None,
        default_ttl: float,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        principal = self._authz.authenticator.verify(actor, now=now)
        if not scope_id.strip() or not key.strip():
            raise ValueError(f"{scope_type} scope_id and key must be non-empty strings")
        if not isinstance(value, dict):
            raise TypeError(f"{scope_type} value must be a structured dict")
        _assert_no_hidden_reasoning(value)

        ttl = default_ttl if ttl_seconds is None else ttl_seconds
        if ttl <= 0:
            raise ValueError("ttl_seconds must be positive")

        ts = _utc_now(now)
        slot = (scope_id.strip(), key.strip())
        existing = store.get(slot)
        if existing is None and scope_type == "working":
            persisted = self._load_persisted_working(slot[0], slot[1])
            existing = persisted[0] if persisted else None
        if (
            existing is not None
            and existing.owner_id != principal.agent_id
            and principal.agent_id not in {"owner", "agent-chief-of-staff"}
        ):
            raise PermissionDeniedError(
                f"Agent '{principal.agent_id}' cannot overwrite {scope_type} entry owned by "
                f"'{existing.owner_id}'"
            )

        entry = _ScopedEntry(
            scope_type=scope_type,
            scope_id=scope_id.strip(),
            key=key.strip(),
            owner_id=principal.agent_id,
            value=copy.deepcopy(value),
            created_at=ts,
            expires_at=ts + timedelta(seconds=ttl),
        )
        store[slot] = entry
        if scope_type == "working":
            self._persist_working(entry)
        return copy.deepcopy(entry.value)

    def _get(
        self,
        store: dict[tuple[str, str], _ScopedEntry],
        scope_id: str,
        key: str | None,
        *,
        caller: Any = None,
        now: datetime | None = None,
    ) -> dict[str, Any] | None:
        reader = self._authz.reader(caller, now=now)
        ts = _utc_now(now)
        norm_scope = scope_id.strip()

        def _allowed(entry: _ScopedEntry) -> bool:
            if not reader.authenticated:
                return False
            return reader.agent_id in {entry.owner_id, "owner", "agent-chief-of-staff"}

        if key is not None:
            slot = (norm_scope, key.strip())
            entry = store.get(slot)
            if entry is None and store is self._working_entries:
                persisted = self._load_persisted_working(slot[0], slot[1])
                if persisted:
                    entry = persisted[0]
                    store[slot] = entry
            if entry is None:
                return None
            if ts >= entry.expires_at:
                store.pop(slot, None)
                return None
            if not _allowed(entry):
                raise PermissionDeniedError(
                    f"Caller '{reader.agent_id}' cannot read {entry.scope_type} entry "
                    f"'{norm_scope}:{key.strip()}'"
                )
            return copy.deepcopy(entry.value)

        if store is self._working_entries:
            for persisted_entry in self._load_persisted_working(norm_scope, None):
                slot = (persisted_entry.scope_id, persisted_entry.key)
                store.setdefault(slot, persisted_entry)

        result: dict[str, Any] = {}
        expired_slots: list[tuple[str, str]] = []
        for slot, entry in store.items():
            if slot[0] != norm_scope:
                continue
            if ts >= entry.expires_at:
                expired_slots.append(slot)
                continue
            if _allowed(entry):
                result[slot[1]] = copy.deepcopy(entry.value)
        for slot in expired_slots:
            store.pop(slot, None)
        return result or None

    def put_session(
        self,
        session_id: str,
        key: str,
        value: dict[str, Any],
        *,
        actor: ActorPrincipal,
        ttl_seconds: float | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        return self._put(
            self._session_entries,
            "session",
            session_id,
            key,
            value,
            actor=actor,
            ttl_seconds=ttl_seconds,
            default_ttl=self.default_session_ttl_seconds,
            now=now,
        )

    def get_session(
        self,
        session_id: str,
        key: str | None = None,
        *,
        caller: Any = None,
        now: datetime | None = None,
    ) -> dict[str, Any] | None:
        return self._get(self._session_entries, session_id, key, caller=caller, now=now)

    def put_working(
        self,
        task_id: str,
        key: str,
        value: dict[str, Any],
        *,
        actor: ActorPrincipal,
        ttl_seconds: float | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        return self._put(
            self._working_entries,
            "working",
            task_id,
            key,
            value,
            actor=actor,
            ttl_seconds=ttl_seconds,
            default_ttl=self.default_working_ttl_seconds,
            now=now,
        )

    def get_working(
        self,
        task_id: str,
        key: str | None = None,
        *,
        caller: Any = None,
        now: datetime | None = None,
    ) -> dict[str, Any] | None:
        return self._get(self._working_entries, task_id, key, caller=caller, now=now)

    def cleanup_expired(self, *, now: datetime | None = None) -> int:
        """Purge all expired session and working memory entries. Returns count removed."""
        ts = _utc_now(now)
        removed = 0
        for store in (self._session_entries, self._working_entries):
            expired = [slot for slot, entry in store.items() if ts >= entry.expires_at]
            for slot in expired:
                store.pop(slot, None)
                if (
                    store is self._working_entries
                    and self._persistent_transport is not None
                    and hasattr(self._persistent_transport, "delete")
                ):
                    self._persistent_transport.delete(self._working_path(slot[0], slot[1]))
            removed += len(expired)
        if self._persistent_transport is not None and hasattr(self._persistent_transport, "delete"):
            for path in self._persistent_transport.list_paths(f"{self._working_prefix}/"):
                raw = self._persistent_transport.read_json(path)
                expires_at = datetime.fromisoformat(str(raw["expires_at"]))
                if ts >= expires_at:
                    self._persistent_transport.delete(path)
                    removed += 1
        return removed
