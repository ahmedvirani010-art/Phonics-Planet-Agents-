"""The owner's signing page must agree with the checking code and stay offline."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from scripts.workflow.guided_run import SIGNING_PAGE
from services import approval_service
from services.approval_service import SIGNING_LABEL, key_fingerprint, signed_bytes

ROOT = Path(__file__).resolve().parents[2]
PAGE = (ROOT / SIGNING_PAGE).read_text(encoding="utf-8")


def test_page_uses_the_same_label() -> None:
    label = re.search(r'const LABEL = "(.*?)";', PAGE)
    assert label
    assert label[1].replace("\\n", "\n").encode() == SIGNING_LABEL


def test_page_cannot_load_or_send_anything() -> None:
    policy = re.search(r'Content-Security-Policy" content="(.*?)"', PAGE)
    assert policy
    assert policy[1] == (
        "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
        "form-action 'none'; base-uri 'none'"
    )
    assert not re.search(r"https?:|\bfetch\(|XMLHttp|WebSocket|sendBeacon|innerHTML|localStorage", PAGE)


def test_signed_text_is_fixed() -> None:
    record = {"id": "APR-000001", "title": "Größe 😀\x7f", "n": [1, True, None], "signature": "x"}
    assert signed_bytes(record) == SIGNING_LABEL + (
        rb'{"id":"APR-000001","n":[1,true,null],"title":"Gr\u00f6\u00dfe \ud83d\ude00\u007f"}'
    )


def test_fingerprint_format() -> None:
    assert key_fingerprint(b"\0" * 32) == "6668-7aad-f862-bd77-6c8f-c18b"


def test_committed_key_is_usable_when_present(monkeypatch: pytest.MonkeyPatch) -> None:
    path = ROOT / "governance" / "owner-approval-key.json"
    if not path.is_file():
        pytest.skip("The owner has not added a public key yet")
    monkeypatch.setattr(approval_service, "OWNER_APPROVAL_KEY_FILE", path)
    assert approval_service.owner_public_key()
