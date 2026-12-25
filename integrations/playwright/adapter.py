"""Governed Playwright adapter for read-only public web research on pre-approved domains."""

from __future__ import annotations

import ipaddress
import re
import socket
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from core.config import (
    DEFAULT_PLAYWRIGHT_ALLOWED_DOMAINS,
    DEFAULT_PLAYWRIGHT_MAX_ACTIONS,
    DEFAULT_PLAYWRIGHT_TIMEOUT_SECONDS,
    AppConfig,
)
from core.exceptions import (
    IntegrationMalformedResponseError,
    IntegrationPermissionError,
    IntegrationUnavailableError,
    IntegrationUnsupportedError,
)
from integrations.base import (
    HealthStatus,
    IntegrationAdapter,
    Provenance,
    ToolCapability,
    ToolRequest,
    ToolResult,
    utc_now_iso,
)

PLAYWRIGHT_LIMITATIONS: tuple[str, ...] = (
    "Restricted to pre-approved public domains; authentication, CAPTCHAs, paywalls, and mutations are prohibited.",
    "Prefer official APIs (e.g., Etsy Open API) whenever an official API supports the operation.",
    "Internal/private/loopback/link-local/reserved IPs and local files are blocked.",
)

BLOCKED_HOSTNAMES: frozenset[str] = frozenset({"localhost", "localhost.localdomain", "ip6-localhost"})

BLOCKED_PATH_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"/(login|signin|sign-in|signup|sign-up|oauth|auth|account|checkout|cart|settings|admin)\b",
        re.IGNORECASE,
    ),
)

BLOCKED_CONTENT_SIGNALS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"(verify you are human|captcha|cloudflare turnstile|recaptcha|hcaptcha)",
        re.IGNORECASE,
    ),
    re.compile(r"(sign in to continue|subscribe to unlock|paywall)", re.IGNORECASE),
)

_ALT_IP_PATTERN = re.compile(r"^(0x[0-9a-f]+|0[0-7]+|\d+)$", re.IGNORECASE)


def _default_dns_resolver(hostname: str) -> list[str]:
    infos = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
    return sorted({str(info[4][0]) for info in infos if info[4]})


def _is_forbidden_ip(ip_str: str) -> bool:
    addr = ipaddress.ip_address(ip_str)
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
        or not addr.is_global
    )


@dataclass(frozen=True)
class BrowserFetchResult:
    """Structured result returned by an underlying BrowserRunner implementation."""

    final_url: str
    status_code: int
    title: str
    text_excerpt: str
    links: tuple[str, ...] = ()
    actions_used: int = 1
    screenshot_path: str | None = None
    redirect_chain: tuple[str, ...] = ()


class BrowserRunner(Protocol):
    """Protocol abstracting Playwright execution for unit/integration testing."""

    def is_available(self) -> bool: ...

    def fetch(
        self,
        url: str,
        *,
        max_actions: int,
        timeout_seconds: float,
        headless: bool,
        capture_screenshot: bool,
        request_guard: Callable[[str], None] | None = None,
    ) -> BrowserFetchResult: ...


class PlaywrightResearchAdapter(IntegrationAdapter):
    """Controlled Playwright browser adapter enforcing domain allowlist and read-only rules."""

    def __init__(
        self,
        *,
        runner: BrowserRunner | None = None,
        allowed_domains: tuple[str, ...] = DEFAULT_PLAYWRIGHT_ALLOWED_DOMAINS,
        max_actions: int = DEFAULT_PLAYWRIGHT_MAX_ACTIONS,
        timeout_seconds: int = DEFAULT_PLAYWRIGHT_TIMEOUT_SECONDS,
        headless: bool = True,
        dns_resolver: Callable[[str], list[str]] | None = None,
        require_dns_validation: bool = True,
    ) -> None:
        self._runner = runner
        self._allowed_domains = tuple(d.lower().lstrip(".") for d in allowed_domains)
        self._max_actions = max_actions
        self._timeout_seconds = timeout_seconds
        self._headless = headless
        self._require_dns_validation = require_dns_validation
        if dns_resolver is not None:
            self._dns_resolver: Callable[[str], list[str]] | None = dns_resolver
        elif require_dns_validation:
            self._dns_resolver = _default_dns_resolver
        else:
            self._dns_resolver = None

    @classmethod
    def from_config(
        cls,
        config: AppConfig,
        *,
        runner: BrowserRunner | None = None,
        dns_resolver: Callable[[str], list[str]] | None = None,
    ) -> PlaywrightResearchAdapter:
        return cls(
            runner=runner,
            allowed_domains=config.playwright_allowed_domains,
            max_actions=config.playwright_max_actions,
            timeout_seconds=config.playwright_timeout_seconds,
            headless=config.playwright_headless,
            dns_resolver=dns_resolver,
            require_dns_validation=True,
        )

    @property
    def provider(self) -> str:
        return "playwright"

    @property
    def allowed_domains(self) -> tuple[str, ...]:
        return self._allowed_domains

    def discover_capabilities(self) -> tuple[ToolCapability, ...]:
        return (
            ToolCapability(
                capability_id="playwright.fetch_page",
                provider="playwright",
                operation="fetch_page",
                mode="read",
                requires_approval=False,
                description="Fetch a public page from an allowlisted domain in an ephemeral read-only browser context.",
                limitations=PLAYWRIGHT_LIMITATIONS,
                rate_limit_hint=f"Max {self._max_actions} actions per request; {self._timeout_seconds}s timeout.",
            ),
        )

    def health_check(self) -> HealthStatus:
        if self._runner is None or not self._runner.is_available():
            return HealthStatus(
                provider=self.provider,
                state="unconfigured",
                message="Playwright browser runner is not attached or browser binary is unavailable.",
                details={"allowed_domains": list(self._allowed_domains)},
            )
        return HealthStatus(
            provider=self.provider,
            state="healthy",
            message="Playwright governed research runner is ready.",
            details={
                "allowed_domains": list(self._allowed_domains),
                "headless": self._headless,
                "max_actions": self._max_actions,
            },
        )

    def _validate_host_ips(self, hostname: str) -> None:
        if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".localhost"):
            raise IntegrationPermissionError(
                f"Blocked loopback/local hostname '{hostname}' for Playwright navigation."
            )
        # Reject direct IP literals and alternate numeric/hex/octal representations.
        try:
            ipaddress.ip_address(hostname)
        except ValueError:
            if _ALT_IP_PATTERN.match(hostname):
                raise IntegrationPermissionError(
                    f"Blocked alternate IP literal '{hostname}' for Playwright navigation."
                )
        else:
            raise IntegrationPermissionError(
                f"Blocked direct IP literal '{hostname}' for Playwright navigation."
            )

        if self._dns_resolver is not None:
            try:
                resolved_ips = self._dns_resolver(hostname)
            except OSError as exc:
                raise IntegrationUnavailableError(
                    f"DNS resolution failed for '{hostname}': {exc}"
                ) from exc
            if not resolved_ips:
                raise IntegrationPermissionError(
                    f"DNS resolution returned no addresses for '{hostname}'."
                )
            for ip_str in resolved_ips:
                try:
                    forbidden = _is_forbidden_ip(ip_str)
                except ValueError:
                    forbidden = True
                if forbidden:
                    raise IntegrationPermissionError(
                        f"Blocked navigation to '{hostname}': resolved to non-public/reserved "
                        f"address '{ip_str}'."
                    )

    def _validate_url(self, raw_url: str) -> str:
        url = raw_url.strip()
        if not url:
            raise IntegrationMalformedResponseError("Missing required 'url' argument.")
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            raise IntegrationPermissionError(
                f"Blocked non-HTTP(S) URL scheme '{parsed.scheme}' for Playwright navigation."
            )
        hostname = (parsed.hostname or "").lower().rstrip(".")
        if not hostname:
            raise IntegrationMalformedResponseError(f"Invalid URL (missing hostname): '{url}'")
        self._validate_host_ips(hostname)
        if not any(hostname == d or hostname.endswith(f".{d}") for d in self._allowed_domains):
            raise IntegrationPermissionError(
                f"Domain '{hostname}' is not in the pre-approved Playwright allowlist: "
                f"{list(self._allowed_domains)}"
            )
        for pattern in BLOCKED_PATH_PATTERNS:
            if pattern.search(parsed.path or ""):
                raise IntegrationPermissionError(
                    f"Blocked restricted/auth path '{parsed.path}' on '{hostname}'."
                )
        return url

    def invoke(self, request: ToolRequest) -> ToolResult:
        if request.capability_id != "playwright.fetch_page":
            raise IntegrationUnsupportedError(
                f"Unsupported Playwright capability '{request.capability_id}'."
            )
        if request.arguments.get("submit_form") or request.arguments.get("mutate"):
            raise IntegrationPermissionError(
                "Playwright form submissions and state-mutating actions are prohibited."
            )

        url = self._validate_url(str(request.arguments.get("url") or ""))
        if self._runner is None or not self._runner.is_available():
            raise IntegrationUnavailableError(
                "Playwright browser runner is unavailable or not configured."
            )

        requested_actions = int(request.arguments.get("max_actions", self._max_actions))
        max_actions = min(max(requested_actions, 1), self._max_actions)
        timeout = min(float(request.timeout_seconds), float(self._timeout_seconds))
        capture_screenshot = bool(request.arguments.get("capture_screenshot", False))

        warnings: list[str] = []
        hostname = (urllib.parse.urlparse(url).hostname or "").lower()
        if hostname == "etsy.com" or hostname.endswith(".etsy.com"):
            warnings.append(
                "Prefer the official Etsy Open API adapter ('etsy.*') over browser automation when supported."
            )

        fetch_result = self._runner.fetch(
            url,
            max_actions=max_actions,
            timeout_seconds=timeout,
            headless=self._headless,
            capture_screenshot=capture_screenshot,
            request_guard=self._validate_url,
        )

        # Fail closed on any redirect hop or final URL outside allowlist / resolving to internal IPs.
        for hop_url in (*fetch_result.redirect_chain, fetch_result.final_url):
            self._validate_url(hop_url)
        for pattern in BLOCKED_CONTENT_SIGNALS:
            if pattern.search(fetch_result.text_excerpt):
                raise IntegrationPermissionError(
                    f"Navigation halted: target page at '{fetch_result.final_url}' presented a "
                    "bot-check, CAPTCHA, login wall, or paywall."
                )

        if fetch_result.actions_used > max_actions:
            raise IntegrationPermissionError(
                f"Playwright exceeded action budget ({fetch_result.actions_used} > {max_actions})."
            )

        provenance = Provenance(
            provider=self.provider,
            capability_id=request.capability_id,
            request_id=request.request_id,
            retrieved_at=utc_now_iso(),
            query_params={"url": url, "max_actions": max_actions},
            source_url=fetch_result.final_url,
            data_only=True,
            limitations=PLAYWRIGHT_LIMITATIONS,
        )
        return ToolResult(
            capability_id=request.capability_id,
            provider=self.provider,
            request_id=request.request_id,
            agent_id=request.agent_id,
            status="ok",
            data={
                "final_url": fetch_result.final_url,
                "status_code": fetch_result.status_code,
                "title": fetch_result.title,
                "text_excerpt": fetch_result.text_excerpt,
                "links": list(fetch_result.links),
                "actions_used": fetch_result.actions_used,
                "screenshot_path": fetch_result.screenshot_path if capture_screenshot else None,
            },
            provenance=provenance,
            idempotency_key=request.idempotency_key,
            warnings=tuple(warnings),
        )
