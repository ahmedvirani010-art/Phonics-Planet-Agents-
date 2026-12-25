"""Classification-aware, permission-scoped LRU cache for memory retrieval."""

from __future__ import annotations

import copy
import time
from collections import OrderedDict
from collections.abc import Iterable
from typing import Any

from core.identity import Reader
from services.memory_taxonomy import canonical_fingerprint


class MemoryCache:
    """In-process bounded LRU cache with TTL, epoch-based invalidation, and owner_only exclusion."""

    def __init__(self, *, max_entries: int = 256, ttl_seconds: float = 300.0) -> None:
        self.max_entries = max_entries
        self.ttl_seconds = ttl_seconds
        self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self.epoch: int = 0
        self.last_invalidation_reason: str | None = None
        self.invalidation_count: int = 0

    def make_key(
        self,
        reader: Reader,
        operation: str,
        params: dict[str, Any],
        *,
        clearance: str | None = None,
        as_of: str | None = None,
        valid_at: str | None = None,
    ) -> str:
        """Build a permission-aware cache key bound to identity, clearance, time, and epoch."""
        return canonical_fingerprint(
            {
                "agent_id": reader.agent_id,
                "authenticated": reader.authenticated,
                "review_records": sorted(reader.review_records),
                "clearance": clearance,
                "operation": operation,
                "params": params,
                "as_of": as_of,
                "valid_at": valid_at,
                "epoch": self.epoch,
            }
        )

    def get(self, key: str, *, now: float | None = None) -> tuple[bool, Any]:
        """Return (hit, deep-copied value); expired entries are evicted."""
        entry = self._store.get(key)
        if entry is None:
            return False, None
        expires_at, value = entry
        ts = time.monotonic() if now is None else now
        if ts >= expires_at:
            self._store.pop(key, None)
            return False, None
        self._store.move_to_end(key)
        return True, copy.deepcopy(value)

    def set(
        self,
        key: str,
        value: Any,
        *,
        classifications: Iterable[str] = (),
        now: float | None = None,
    ) -> bool:
        """Cache a response unless it contains owner_only data. Returns True if stored."""
        if "owner_only" in set(classifications):
            return False
        ts = time.monotonic() if now is None else now
        self._store[key] = (ts + self.ttl_seconds, copy.deepcopy(value))
        self._store.move_to_end(key)
        while len(self._store) > self.max_entries:
            self._store.popitem(last=False)
        return True

    def invalidate(self, reason: str = "manual") -> None:
        """Drop all cached entries and advance the epoch so in-flight keys cannot collide."""
        self._store.clear()
        self.epoch += 1
        self.last_invalidation_reason = reason
        self.invalidation_count += 1
