"""Governed snapshot and rollback helpers restricted to derived memory prefixes."""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any

from core.exceptions import PermissionDeniedError
from core.identity import ActorPrincipal
from integrations.google_drive.transport import DriveTransport
from services.memory_authz import WRITE_ACTION, MemoryAuthorizer

PROTECTED_PREFIXES: tuple[str, ...] = (
    "01 - Business Constitution",
    "99 - Archive",
)

AUTHORITATIVE_PREFIXES: tuple[str, ...] = (
    "01 - Business Constitution",
    "05 - Decisions and Approvals",
    "06 - Performance and Learning/Observations",
    "08 - Research and Evidence",
    "99 - Archive",
)

ALLOWED_DERIVED_PREFIXES: tuple[str, ...] = (
    "02 - Shared Business Knowledge/Compiled Wiki",
    "02 - Shared Business Knowledge/Compiled Wiki History",
    "02 - Shared Business Knowledge/Knowledge Graph",
    "07 - Agent Working Memory/Compilation Runs",
    "11 - Staging and Review/Wiki Proposals",
    "11 - Staging and Review/Observation Promotions",
)


def _normalize(prefix: str) -> str:
    return prefix.strip().strip("/")


def _validate_derived_prefix(prefix: str) -> str:
    norm = _normalize(prefix)
    if any(norm == p or norm.startswith(f"{p}/") for p in PROTECTED_PREFIXES):
        raise PermissionDeniedError(f"Snapshot/restore prohibited on protected layer: {norm}")
    if not any(norm == a or norm.startswith(f"{a}/") for a in ALLOWED_DERIVED_PREFIXES):
        raise PermissionDeniedError(
            f"Snapshot/restore restricted to derived prefixes; rejected: {norm}"
        )
    return norm


def snapshot_prefixes(
    transport: DriveTransport,
    prefixes: list[str] | tuple[str, ...] = ALLOWED_DERIVED_PREFIXES,
) -> dict[str, dict[str, Any]]:
    """Capture a deep-copied snapshot of all JSON records under derived prefixes."""
    snap: dict[str, dict[str, Any]] = {}
    for prefix in prefixes:
        norm = _validate_derived_prefix(prefix)
        for path in transport.list_paths(f"{norm}/"):
            snap[path] = copy.deepcopy(transport.read_json(path))
    return snap


def restore_snapshot(
    transport: DriveTransport,
    snapshot: dict[str, dict[str, Any]],
    *,
    actor: ActorPrincipal,
    authorizer: MemoryAuthorizer,
    prefixes: list[str] | tuple[str, ...] = ALLOWED_DERIVED_PREFIXES,
) -> dict[str, int]:
    """Restore derived prefixes to a prior snapshot; requires verified owner authorization."""
    authorizer.authorize_write(
        actor,
        action=WRITE_ACTION,
        resource=",".join(_normalize(p) for p in prefixes),
        owner_only=True,
    )
    norm_prefixes = [_validate_derived_prefix(p) for p in prefixes]
    for path in snapshot:
        norm_path = _normalize(path)
        if not any(norm_path.startswith(f"{p}/") for p in norm_prefixes):
            raise PermissionDeniedError(
                f"Snapshot contains path outside allowed derived prefixes: {path}"
            )

    deleted = 0
    delete_fn = getattr(transport, "delete", None)
    if callable(delete_fn):
        for p in norm_prefixes:
            for existing in list(transport.list_paths(f"{p}/")):
                if existing not in snapshot:
                    delete_fn(existing)
                    deleted += 1

    restored = 0
    for path, payload in snapshot.items():
        transport.write_json(path, copy.deepcopy(payload))
        restored += 1

    return {"restored": restored, "deleted": deleted}


def compute_authoritative_checksum(
    transport: DriveTransport,
    prefixes: tuple[str, ...] = AUTHORITATIVE_PREFIXES,
) -> str:
    """Compute a deterministic SHA-256 checksum over authoritative Drive prefixes."""
    entries: dict[str, Any] = {}
    for prefix in sorted(prefixes):
        norm = _normalize(prefix)
        for path in sorted(transport.list_paths(f"{norm}/")):
            entries[path] = transport.read_json(path)
    encoded = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()

