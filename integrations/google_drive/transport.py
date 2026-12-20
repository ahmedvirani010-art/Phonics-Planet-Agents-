"""Storage transport implementations for Google Drive persistent memory."""

from __future__ import annotations

import copy
import json
import subprocess
from typing import Any, Protocol

from integrations.google_drive.exceptions import (
    DriveUnavailableError,
    PermissionDeniedError,
    WriteVerificationError,
)


class DriveTransport(Protocol):
    """Transport abstraction for Google Drive operations."""

    def read_json(self, path: str) -> dict[str, Any]: ...
    def write_json(self, path: str, payload: dict[str, Any]) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list_paths(self, prefix: str) -> list[str]: ...


class InMemoryTestDriveTransport:
    """Isolated synthetic Drive transport for unit and integration testing."""

    def __init__(
        self,
        initial_files: dict[str, dict[str, Any]] | None = None,
        available: bool = True,
    ) -> None:
        self._files: dict[str, dict[str, Any]] = copy.deepcopy(initial_files or {})
        self.available = available
        self.fail_next_verify = False
        self.fail_checkpoint_writes = False
        self.corrupt_next_write = False

    def _check_available(self) -> None:
        if not self.available:
            raise DriveUnavailableError("Google Drive transport unavailable")

    def read_json(self, path: str) -> dict[str, Any]:
        self._check_available()
        if path not in self._files:
            raise FileNotFoundError(f"Drive record not found: {path}")
        if self.fail_next_verify:
            self.fail_next_verify = False
            raise WriteVerificationError(f"Verification mismatch for {path}")
        return copy.deepcopy(self._files[path])

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        self._check_available()
        if self.fail_checkpoint_writes and "/Checkpoints/" in path:
            raise DriveUnavailableError(f"Simulated checkpoint write failure for {path}")
        stored = copy.deepcopy(payload)
        if self.corrupt_next_write:
            self.corrupt_next_write = False
            stored = {"id": stored.get("id"), "record_version": -1}
        self._files[path] = stored

    def exists(self, path: str) -> bool:
        self._check_available()
        return path in self._files

    def list_paths(self, prefix: str) -> list[str]:
        self._check_available()
        return sorted(p for p in self._files if p.startswith(prefix))

    def delete(self, path: str) -> None:
        """Remove a synthetic file (test transport only; used by governed rollback)."""
        self._check_available()
        self._files.pop(path, None)


class GDriveCliTransport:
    """Read-only / governed wrapper around the gdrive CLI for production use."""

    def __init__(self, file_id_map: dict[str, str], timeout_seconds: int = 30) -> None:
        self.file_id_map = file_id_map
        self.timeout_seconds = timeout_seconds

    def read_json(self, path: str) -> dict[str, Any]:
        file_id = self.file_id_map.get(path)
        if not file_id:
            raise FileNotFoundError(f"No Drive file ID mapped for {path}")
        try:
            out = subprocess.check_output(
                ["gdrive", "readonly", "download", file_id, "--out", "-"],
                text=True,
                stderr=subprocess.PIPE,
                timeout=self.timeout_seconds,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            raise DriveUnavailableError(f"gdrive read failed for {path}: {exc}") from exc
        try:
            return json.loads(out)
        except json.JSONDecodeError as exc:
            raise DriveUnavailableError(f"Invalid JSON returned from gdrive for {path}: {exc}") from exc

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        raise PermissionDeniedError(
            "Direct unreviewed CLI writes disabled; use governed update_file flow with staging."
        )

    def exists(self, path: str) -> bool:
        return path in self.file_id_map

    def list_paths(self, prefix: str) -> list[str]:
        return sorted(p for p in self.file_id_map if p.startswith(prefix))
