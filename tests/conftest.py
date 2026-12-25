"""Shared test settings. Tests never reach a live service (SYS-06)."""

from __future__ import annotations

import json
import socket
from pathlib import Path

import pytest

from services import approval_service
from tests.fixtures.records import OWNER_KEY_FILE


class NetworkBlockedError(RuntimeError):
    pass


@pytest.fixture(scope="session")
def _owner_key_file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("owner") / "owner-approval-key.json"
    path.write_text(json.dumps(OWNER_KEY_FILE), encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def owner_key(monkeypatch: pytest.MonkeyPatch, _owner_key_file: Path) -> None:
    monkeypatch.setattr(approval_service, "OWNER_APPROVAL_KEY_FILE", _owner_key_file)


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Refuse IP connections and name lookups in the test process."""
    real_connect = socket.socket.connect

    def connect(sock: socket.socket, address: object) -> None:
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            raise NetworkBlockedError(f"Test tried to connect to {address}")
        real_connect(sock, address)

    def lookup(*args: object, **kwargs: object) -> None:
        raise NetworkBlockedError(f"Test tried to resolve {args[0]!r}")

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket, "getaddrinfo", lookup)
