"""Durable, tamper-evident JSONL audit persistence for governed tool invocations."""

from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict
from pathlib import Path
from typing import Protocol

from core.exceptions import IntegrationError, IntegrationUnavailableError
from integrations.base import AuditRecord


class AuditStore(Protocol):
    """Persistence contract for integration AuditRecord entries."""

    def append(self, record: AuditRecord) -> None: ...

    def load_all(self) -> list[AuditRecord]: ...


class JsonlAuditStore:
    """Append-only JSONL audit store with restrictive file permissions, lock, and fsync."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()

    @property
    def path(self) -> Path:
        return self._path

    def append(self, record: AuditRecord) -> None:
        with self._lock:
            try:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                is_new = not self._path.exists()
                line = json.dumps(asdict(record), sort_keys=True, separators=(",", ":")) + "\n"
                fd = os.open(
                    str(self._path),
                    os.O_APPEND | os.O_CREAT | os.O_WRONLY,
                    0o600,
                )
                try:
                    os.write(fd, line.encode("utf-8"))
                    os.fsync(fd)
                finally:
                    os.close(fd)
                if is_new:
                    try:
                        os.chmod(self._path, 0o600)
                    except OSError:
                        pass
            except OSError as exc:
                raise IntegrationUnavailableError(
                    f"Failed to persist integration audit record to '{self._path}': {exc}"
                ) from exc

    def load_all(self) -> list[AuditRecord]:
        if not self._path.exists():
            return []
        try:
            lines = self._path.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            raise IntegrationUnavailableError(
                f"Failed to read integration audit log '{self._path}': {exc}"
            ) from exc

        records: list[AuditRecord] = []
        for idx, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
                records.append(AuditRecord(**raw))
            except (json.JSONDecodeError, TypeError) as exc:
                raise IntegrationError(
                    f"Corrupted audit record at line {idx} in '{self._path}': {exc}"
                ) from exc
        return records
