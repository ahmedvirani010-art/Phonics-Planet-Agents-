"""Trusted actor identity.

Authentication (who is calling) is separated from authorization (what they may do):

- `ActorAuthenticator` is the only component able to mint an `ActorPrincipal`
  (HMAC-signed, expiring). Whoever holds the authenticator is the trusted runtime.
- Authorization stays in `GovernanceService` / the memory services, which always
  receive a *verified* principal, never a self-asserted agent-id string.
- Plain strings are treated as unauthenticated readers capped at `internal` clearance.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from core.exceptions import GovernanceViolationError
from core.timeutil import format_iso_utc as _iso

KNOWN_PRINCIPALS: frozenset[str] = frozenset(
    {
        "owner",
        "agent-chief-of-staff",
        "agent-customer-intelligence",
        "agent-product-innovation",
        "agent-seo-marketplace",
        "agent-aeo-brand-authority",
        "agent-faceless-marketing",
        "agent-product-director",
        "agent-opportunity-intelligence",
        "agent-instructional-intelligence",
        "agent-product-architect",
        "agent-seo-aeo-listing-optimizer",
        "agent-performance-analyst",
        "agent-independent-qa",
        "agent-development",
        "agent-content-distribution",
        "skill-educational-quality-assurance",
    }
)


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value)


@dataclass(frozen=True)
class ActorPrincipal:
    """Verified identity token. Construct only via `ActorAuthenticator.issue`."""

    agent_id: str
    issued_at: str
    expires_at: str
    signature: str = field(repr=False, compare=False)


@dataclass(frozen=True)
class Reader:
    """Effective read identity after authentication resolution."""

    agent_id: str | None
    authenticated: bool
    # Records a deliverable under review opens to the QA skill, fixed when the read starts.
    review_records: frozenset[str] = frozenset()


class ActorAuthenticator:
    """Issues and verifies HMAC-signed principals."""

    def __init__(
        self,
        secret: bytes | None = None,
        *,
        known_agents: frozenset[str] = KNOWN_PRINCIPALS,
    ) -> None:
        self._secret = secret or os.urandom(32)
        self._known = known_agents

    @classmethod
    def from_env(
        cls,
        env_var: str = "PP_IDENTITY_SIGNING_SECRET",
        *,
        require_configured: bool = False,
        known_agents: frozenset[str] = KNOWN_PRINCIPALS,
    ) -> ActorAuthenticator:
        """Create an ActorAuthenticator using a persistent signing secret from env."""
        from core.exceptions import ConfigurationError

        raw = os.environ.get(env_var, "").strip()
        if not raw:
            if require_configured:
                raise ConfigurationError(
                    f"Missing required identity signing secret environment variable: {env_var}"
                )
            return cls(known_agents=known_agents)
        if len(raw) < 32:
            raise ConfigurationError(
                f"Invalid {env_var}: signing secret must be at least 32 characters"
            )
        return cls(secret=raw.encode("utf-8"), known_agents=known_agents)

    @classmethod
    def from_config(
        cls,
        config: object,
        *,
        known_agents: frozenset[str] = KNOWN_PRINCIPALS,
    ) -> ActorAuthenticator:
        """Create an ActorAuthenticator from an AppConfig instance."""
        from core.exceptions import ConfigurationError

        raw = getattr(config, "identity_signing_secret", None)
        environment = getattr(config, "environment", "development")
        if not raw:
            if environment == "production":
                raise ConfigurationError(
                    "AppConfig.identity_signing_secret is required in production"
                )
            return cls(known_agents=known_agents)
        if len(str(raw)) < 32:
            raise ConfigurationError(
                "AppConfig.identity_signing_secret must be at least 32 characters"
            )
        return cls(secret=str(raw).encode("utf-8"), known_agents=known_agents)

    def _sign(self, agent_id: str, issued_at: str, expires_at: str) -> str:
        msg = f"{agent_id}|{issued_at}|{expires_at}".encode()
        return hmac.new(self._secret, msg, hashlib.sha256).hexdigest()

    def issue(
        self,
        agent_id: str,
        *,
        ttl_seconds: int = 3600,
        now: datetime | None = None,
    ) -> ActorPrincipal:
        if agent_id not in self._known:
            raise GovernanceViolationError(f"Cannot issue principal for unknown agent '{agent_id}'")
        issued = now or datetime.now(UTC)
        issued_at = _iso(issued)
        expires_at = _iso(issued + timedelta(seconds=ttl_seconds))
        return ActorPrincipal(
            agent_id=agent_id,
            issued_at=issued_at,
            expires_at=expires_at,
            signature=self._sign(agent_id, issued_at, expires_at),
        )

    def verify(self, actor: object, *, now: datetime | None = None) -> ActorPrincipal:
        if not isinstance(actor, ActorPrincipal):
            raise GovernanceViolationError(
                "Unauthenticated actor: a verified ActorPrincipal is required"
            )
        expected = self._sign(actor.agent_id, actor.issued_at, actor.expires_at)
        if not hmac.compare_digest(expected, str(actor.signature)):
            raise GovernanceViolationError("Invalid actor principal signature")
        if actor.agent_id not in self._known:
            raise GovernanceViolationError(f"Unknown agent '{actor.agent_id}'")
        if (now or datetime.now(UTC)) >= _parse(actor.expires_at):
            raise GovernanceViolationError("Actor principal expired")
        return actor


def resolve_reader(
    caller: object,
    authenticator: ActorAuthenticator,
    *,
    now: datetime | None = None,
) -> Reader:
    """Resolve a caller to a Reader. Strings/None are unauthenticated (never elevated)."""
    if isinstance(caller, ActorPrincipal):
        principal = authenticator.verify(caller, now=now)
        return Reader(principal.agent_id, True)
    if isinstance(caller, str) and caller.strip():
        return Reader(caller.strip(), False)
    return Reader(None, False)
