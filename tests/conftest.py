"""Shared test settings. Tests never reach a live service (SYS-06)."""

from __future__ import annotations

import socket

import pytest


class NetworkBlockedError(RuntimeError):
    pass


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
