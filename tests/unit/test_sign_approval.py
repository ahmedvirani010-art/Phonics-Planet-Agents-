"""The owner signing tool."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.evaluation import sign_approval as tool
from services.memory_evaluation_suite import OWNER_APPROVAL_KEY_ENV, sign_approval

KEY = "k" * 32


def run(monkeypatch: pytest.MonkeyPatch, path: Path, key: str) -> int:
    monkeypatch.setenv(OWNER_APPROVAL_KEY_ENV, key)
    monkeypatch.setattr("sys.argv", ["sign_approval.py", str(path)])
    return tool.main()


def test_signs_the_record(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = tmp_path / "apr.json"
    path.write_text(json.dumps({"id": "APR-000001"}), encoding="utf-8")
    assert run(monkeypatch, path, KEY) == 0
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["signature"] == sign_approval({"id": "APR-000001"}, KEY)


def test_short_key_leaves_the_file_alone(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "apr.json"
    path.write_text("{}", encoding="utf-8")
    assert run(monkeypatch, path, "short") == 2
    assert path.read_text(encoding="utf-8") == "{}"
