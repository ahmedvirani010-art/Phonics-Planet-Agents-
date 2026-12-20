"""Unit tests for trusted actor identity and reader resolution."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from core.exceptions import GovernanceViolationError
from core.identity import ActorAuthenticator, ActorPrincipal, resolve_reader


def test_issue_and_verify_valid_principal() -> None:
    auth = ActorAuthenticator(secret=b"test-secret")
    now = datetime(2026, 12, 1, tzinfo=UTC)
    principal = auth.issue("agent-chief-of-staff", ttl_seconds=60, now=now)
    verified = auth.verify(principal, now=now + timedelta(seconds=30))
    assert verified.agent_id == "agent-chief-of-staff"


def test_unknown_agent_rejected() -> None:
    auth = ActorAuthenticator(secret=b"test-secret")
    with pytest.raises(GovernanceViolationError):
        auth.issue("rogue-agent")


def test_forged_string_and_tampered_principal_rejected() -> None:
    auth = ActorAuthenticator(secret=b"test-secret")
    with pytest.raises(GovernanceViolationError):
        auth.verify("owner")

    real = auth.issue("agent-customer-intelligence")
    forged = ActorPrincipal(
        agent_id="owner",
        issued_at=real.issued_at,
        expires_at=real.expires_at,
        signature=real.signature,
    )
    with pytest.raises(GovernanceViolationError):
        auth.verify(forged)

    other_auth = ActorAuthenticator(secret=b"different-secret")
    with pytest.raises(GovernanceViolationError):
        other_auth.verify(real)


def test_expired_principal_rejected() -> None:
    auth = ActorAuthenticator(secret=b"test-secret")
    now = datetime(2026, 12, 1, tzinfo=UTC)
    principal = auth.issue("owner", ttl_seconds=10, now=now)
    with pytest.raises(GovernanceViolationError):
        auth.verify(principal, now=now + timedelta(seconds=10))


def test_resolve_reader_distinguishes_authenticated_and_string_callers() -> None:
    auth = ActorAuthenticator(secret=b"test-secret")
    p = auth.issue("owner")
    r_auth = resolve_reader(p, auth)
    assert r_auth.agent_id == "owner" and r_auth.authenticated is True

    r_str = resolve_reader("owner", auth)
    assert r_str.agent_id == "owner" and r_str.authenticated is False

    r_none = resolve_reader(None, auth)
    assert r_none.agent_id is None and r_none.authenticated is False
