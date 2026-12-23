"""Canonical Drive paths and content hashes. Approvals, QA and write rules all bind to these."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from core.exceptions import PermissionDeniedError


def canonical_content_hash(payload: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 hash over canonical JSON representation."""
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def normalize_drive_path(path: str) -> str:
    """Normalize a Drive-relative path and reject traversal or malformed segments."""
    if not path or not isinstance(path, str):
        raise PermissionDeniedError("Drive path must be a non-empty string")
    # Also refuses invisible characters, which would make two folders look the same.
    if "\\" in path or not path.isprintable():
        raise PermissionDeniedError(f"Invalid characters in Drive path: {path}")
    parts = [p for p in path.strip("/").split("/") if p != ""]
    if not parts or any(p in {".", ".."} for p in parts):
        raise PermissionDeniedError(f"Path traversal or empty segment rejected: {path}")
    return "/".join(parts)
