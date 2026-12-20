"""Deterministic content hashing and idempotency tracking for memory writes."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from typing import Any

from core.exceptions import IdempotencyConflictError
from integrations.google_drive.transport import DriveTransport
from services.memory_service import DrivePathBuilder, WriteResult

IDEMPOTENCY_LAYER = "07 - Agent Working Memory/Idempotency"


def canonical_fingerprint(payload: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hex digest of a JSON-serializable payload."""
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _safe_key_filename(idempotency_key: str) -> str:
    if not idempotency_key or not idempotency_key.strip():
        raise ValueError("idempotency_key must be a non-empty string")
    return hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class IdempotencyEntry:
    """Recorded result of a previously completed write keyed by idempotency_key."""

    idempotency_key: str
    fingerprint: str
    path: str
    record_id: str
    record_version: int
    verified: bool
    checkpoint_path: str | None = None

    def to_write_result(self) -> WriteResult:
        return WriteResult(
            path=self.path,
            record_id=self.record_id,
            record_version=self.record_version,
            verified=self.verified,
            checkpoint_path=self.checkpoint_path,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "idempotency_key": self.idempotency_key,
            "fingerprint": self.fingerprint,
            "path": self.path,
            "record_id": self.record_id,
            "record_version": self.record_version,
            "verified": self.verified,
            "checkpoint_path": self.checkpoint_path,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> IdempotencyEntry:
        return cls(
            idempotency_key=str(raw["idempotency_key"]),
            fingerprint=str(raw["fingerprint"]),
            path=str(raw["path"]),
            record_id=str(raw["record_id"]),
            record_version=int(raw["record_version"]),
            verified=bool(raw["verified"]),
            checkpoint_path=raw.get("checkpoint_path"),
        )


class IdempotencyStore:
    """Deduplicates repeated write/update/link calls via key + SHA-256 fingerprint."""

    def __init__(
        self,
        transport: DriveTransport | None = None,
        *,
        layer: str = IDEMPOTENCY_LAYER,
    ) -> None:
        self._transport = transport
        self._layer = DrivePathBuilder.normalize(layer)
        self._memory: dict[str, dict[str, Any]] = {}

    def _path(self, key_hash: str) -> str:
        return DrivePathBuilder.record_path(self._layer, f"IDEM-{key_hash[:24]}")

    def lookup(self, idempotency_key: str, fingerprint: str) -> WriteResult | None:
        """Return cached WriteResult on exact match, None on miss, or raise on conflict."""
        key_hash = _safe_key_filename(idempotency_key)
        raw: dict[str, Any] | None = None

        if self._transport is not None:
            path = self._path(key_hash)
            if self._transport.exists(path):
                raw = self._transport.read_json(path)
        else:
            raw = self._memory.get(key_hash)

        if raw is None:
            return None

        entry = IdempotencyEntry.from_dict(raw)
        if entry.fingerprint != fingerprint:
            raise IdempotencyConflictError(
                f"Idempotency key '{idempotency_key}' was already used with a different payload "
                f"(existing record '{entry.record_id}' v{entry.record_version})."
            )
        return entry.to_write_result()

    def record(
        self,
        idempotency_key: str,
        fingerprint: str,
        result: WriteResult,
    ) -> IdempotencyEntry:
        """Persist a completed WriteResult under idempotency_key."""
        key_hash = _safe_key_filename(idempotency_key)
        entry = IdempotencyEntry(
            idempotency_key=idempotency_key,
            fingerprint=fingerprint,
            path=result.path,
            record_id=result.record_id,
            record_version=result.record_version,
            verified=result.verified,
            checkpoint_path=result.checkpoint_path,
        )
        data = entry.to_dict()
        if self._transport is not None:
            self._transport.write_json(self._path(key_hash), data)
        else:
            self._memory[key_hash] = copy.deepcopy(data)
        return entry
