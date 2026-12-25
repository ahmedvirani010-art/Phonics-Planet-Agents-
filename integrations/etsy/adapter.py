"""Read-only Etsy Open API v3 adapter with OAuth refresh, pagination, and rate-limit handling."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from core.config import DEFAULT_ETSY_API_BASE_URL, DEFAULT_ETSY_TOKEN_URL, AppConfig
from core.exceptions import (
    IntegrationAuthError,
    IntegrationMalformedResponseError,
    IntegrationPermissionError,
    IntegrationRateLimitError,
    IntegrationTimeoutError,
    IntegrationUnavailableError,
    IntegrationUnsupportedError,
)
from core.logging import redact_secrets
from integrations.base import (
    HealthStatus,
    IntegrationAdapter,
    Provenance,
    ToolCapability,
    ToolRequest,
    ToolResult,
    call_with_retry,
    utc_now_iso,
)

ETSY_LIMITATIONS: tuple[str, ...] = (
    "Phase 1 integration is strictly read-only; all write operations are disabled.",
    "Exact Etsy search volumes and competitor conversion rates are unavailable via Open API v3.",
)

BLOCKED_WRITE_OPERATIONS: frozenset[str] = frozenset(
    {
        "etsy.create_listing",
        "etsy.update_listing",
        "etsy.delete_listing",
        "etsy.update_inventory",
        "etsy.update_price",
        "etsy.publish_listing",
    }
)


@dataclass(frozen=True)
class EtsyHttpResponse:
    """Normalized HTTP response returned by an EtsyTransport."""

    status_code: int
    headers: dict[str, str]
    body: dict[str, Any] | list[Any] | str


class EtsyTransport(Protocol):
    """Protocol abstracting HTTP calls so unit/integration tests use mocks."""

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        params: dict[str, Any] | None = None,
        timeout_seconds: float = 30.0,
    ) -> EtsyHttpResponse: ...


class UrllibEtsyTransport:
    """Minimal stdlib HTTP transport for Etsy Open API v3."""

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        params: dict[str, Any] | None = None,
        timeout_seconds: float = 30.0,
    ) -> EtsyHttpResponse:
        full_url = url
        data: bytes | None = None
        if params:
            encoded = urllib.parse.urlencode(
                {k: v for k, v in params.items() if v is not None}, doseq=True
            )
            if encoded:
                if method.upper() == "POST":
                    data = encoded.encode("utf-8")
                else:
                    full_url = f"{url}?{encoded}"

        req = urllib.request.Request(full_url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
                raw = resp.read().decode("utf-8")
                parsed: dict[str, Any] | list[Any] | str
                try:
                    parsed = json.loads(raw)
                except json.JSONDecodeError:
                    parsed = raw
                return EtsyHttpResponse(
                    status_code=resp.status,
                    headers={k.lower(): v for k, v in resp.headers.items()},
                    body=parsed,
                )
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = raw
            return EtsyHttpResponse(
                status_code=exc.code,
                headers={k.lower(): v for k, v in exc.headers.items()},
                body=parsed,
            )
        except TimeoutError as exc:
            raise IntegrationTimeoutError(f"Etsy API request timed out: {exc}") from exc
        except urllib.error.URLError as exc:
            raise IntegrationUnavailableError(f"Etsy API unreachable: {exc}") from exc


def _path_id(value: Any, name: str) -> str:
    """An ID that goes into the address. Digits only, so it cannot name another resource."""
    text = str(value or "").strip()
    if not text:
        raise IntegrationMalformedResponseError(f"Missing required '{name}' argument.")
    if not (text.isascii() and text.isdigit()):
        raise IntegrationPermissionError(f"'{name}' must be a number.")
    return text


class EtsyReadOnlyAdapter(IntegrationAdapter):
    """Read-only Etsy Open API v3 adapter honoring least-privilege scopes and rate limits."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        shared_secret: str | None = None,
        access_token: str | None = None,
        refresh_token: str | None = None,
        shop_id: str | None = None,
        base_url: str = DEFAULT_ETSY_API_BASE_URL,
        token_url: str = DEFAULT_ETSY_TOKEN_URL,
        transport: EtsyTransport | None = None,
        token_refresher: Callable[[str], str] | None = None,
        token_store: Callable[[str, str | None, float | None], None] | None = None,
        max_retries: int = 2,
        sleep_fn: Callable[[float], None] = lambda _s: None,
    ) -> None:
        cleaned_key = api_key.strip() if api_key is not None else None
        cleaned_secret = shared_secret.strip() if shared_secret is not None else None
        if api_key is not None and not cleaned_key:
            raise IntegrationAuthError("ETSY_API_KEY cannot be empty or whitespace.")
        if shared_secret is not None and not cleaned_secret:
            raise IntegrationAuthError("ETSY_SHARED_SECRET cannot be empty or whitespace.")
        if cleaned_key and not cleaned_secret:
            raise IntegrationAuthError(
                "ETSY_SHARED_SECRET is required when ETSY_API_KEY is configured "
                "(Etsy Open API v3 requires 'x-api-key: keystring:shared_secret')."
            )
        if cleaned_secret and not cleaned_key:
            raise IntegrationAuthError(
                "ETSY_API_KEY is required when ETSY_SHARED_SECRET is configured."
            )
        if cleaned_key and any(c.isspace() or c == ":" for c in cleaned_key):
            raise IntegrationAuthError("ETSY_API_KEY is malformed (contains whitespace or ':').")
        if cleaned_secret and any(c.isspace() or c == ":" for c in cleaned_secret):
            raise IntegrationAuthError(
                "ETSY_SHARED_SECRET is malformed (contains whitespace or ':')."
            )

        self._api_key = cleaned_key
        self._shared_secret = cleaned_secret
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._shop_id = shop_id
        self._base_url = base_url.rstrip("/")
        self._token_url = token_url
        self._transport: EtsyTransport = transport or UrllibEtsyTransport()
        self._token_refresher = token_refresher
        self._token_store = token_store
        self._max_retries = max_retries
        self._sleep_fn = sleep_fn
        self._last_rate_limit: dict[str, str] = {}
        self._refresh_lock = threading.Lock()

    @classmethod
    def from_config(
        cls,
        config: AppConfig,
        *,
        transport: EtsyTransport | None = None,
        token_refresher: Callable[[str], str] | None = None,
        token_store: Callable[[str, str | None, float | None], None] | None = None,
    ) -> EtsyReadOnlyAdapter:
        return cls(
            api_key=config.etsy_api_key,
            shared_secret=config.etsy_shared_secret,
            access_token=config.etsy_access_token,
            refresh_token=config.etsy_refresh_token,
            shop_id=config.etsy_shop_id,
            base_url=config.etsy_api_base_url,
            token_url=config.etsy_token_url,
            transport=transport,
            token_refresher=token_refresher,
            token_store=token_store,
        )

    @property
    def provider(self) -> str:
        return "etsy"

    def discover_capabilities(self) -> tuple[ToolCapability, ...]:
        return (
            ToolCapability(
                capability_id="etsy.get_shop",
                provider="etsy",
                operation="get_shop",
                mode="read",
                requires_approval=False,
                description="Fetch authorised Etsy shop metadata (read-only).",
                limitations=ETSY_LIMITATIONS,
                rate_limit_hint="Respects x-limit-per-second and x-remaining-today headers.",
                required_scopes=("shops_r",),
            ),
            ToolCapability(
                capability_id="etsy.list_shop_listings",
                provider="etsy",
                operation="list_shop_listings",
                mode="read",
                requires_approval=False,
                description="List shop listings with offset/limit pagination (read-only).",
                limitations=ETSY_LIMITATIONS,
                rate_limit_hint="Respects x-limit-per-second and x-remaining-today headers.",
                required_scopes=("listings_r",),
            ),
            ToolCapability(
                capability_id="etsy.get_listing",
                provider="etsy",
                operation="get_listing",
                mode="read",
                requires_approval=False,
                description="Fetch a single Etsy listing's details and tags (read-only).",
                limitations=ETSY_LIMITATIONS,
                rate_limit_hint="Respects x-limit-per-second and x-remaining-today headers.",
                required_scopes=("listings_r",),
            ),
            ToolCapability(
                capability_id="etsy.get_listing_inventory",
                provider="etsy",
                operation="get_listing_inventory",
                mode="read",
                requires_approval=False,
                description="Fetch listing inventory and offerings (read-only).",
                limitations=ETSY_LIMITATIONS,
                rate_limit_hint="Respects x-limit-per-second and x-remaining-today headers.",
                required_scopes=("listings_r",),
            ),
            ToolCapability(
                capability_id="etsy.search_public_listings",
                provider="etsy",
                operation="search_public_listings",
                mode="read",
                requires_approval=False,
                description="Search public active Etsy listings with pagination (read-only).",
                limitations=ETSY_LIMITATIONS,
                rate_limit_hint="Respects x-limit-per-second and x-remaining-today headers.",
                required_scopes=("listings_r",),
            ),
        )

    def health_check(self) -> HealthStatus:
        if not self._api_key:
            return HealthStatus(
                provider=self.provider,
                state="unconfigured",
                message="ETSY_API_KEY is not configured; adapter is read-only and inactive.",
            )
        details: dict[str, Any] = {
            "read_only": True,
            "has_access_token": bool(self._access_token),
            "has_refresh_token": bool(self._refresh_token),
            "rate_limit": dict(self._last_rate_limit),
        }
        return HealthStatus(
            provider=self.provider,
            state="healthy" if self._access_token else "degraded",
            message=(
                "Etsy read-only adapter configured."
                if self._access_token
                else "ETSY_API_KEY present; OAuth access token missing (public reads only)."
            ),
            details=details,
        )

    def _build_headers(self) -> dict[str, str]:
        if not self._api_key or not self._shared_secret:
            raise IntegrationAuthError(
                "Both ETSY_API_KEY and ETSY_SHARED_SECRET are required for Etsy Open API v3 requests."
            )
        headers = {
            "x-api-key": f"{self._api_key}:{self._shared_secret}",
            "Accept": "application/json",
        }
        if self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        return headers

    def _record_rate_limit_headers(self, headers: dict[str, str]) -> None:
        for key in (
            "x-limit-per-second",
            "x-remaining-this-second",
            "x-limit-per-day",
            "x-remaining-today",
        ):
            if key in headers:
                self._last_rate_limit[key] = headers[key]

    def _redact(self, message: str) -> str:
        combined = (
            f"{self._api_key}:{self._shared_secret}"
            if self._api_key and self._shared_secret
            else None
        )
        secrets = [
            s
            for s in (
                combined,
                self._api_key,
                self._shared_secret,
                self._access_token,
                self._refresh_token,
            )
            if s
        ]
        return redact_secrets(message, secrets)

    def _persist_rotated_tokens(
        self,
        new_access: str,
        new_refresh: str | None,
        expires_in: float | None,
    ) -> None:
        """Persist rotated tokens before committing in-memory state; fail loudly on error."""
        if self._token_store is None:
            return
        try:
            self._token_store(new_access, new_refresh, expires_in)
        except Exception as exc:
            raise IntegrationUnavailableError(
                self._redact(f"Failed to persist rotated Etsy OAuth tokens: {exc}")
            ) from exc

    def _try_refresh_token(self, failed_access_token: str | None = None) -> bool:
        if not self._refresh_token:
            return False
        if self._token_refresher is None and not self._api_key:
            return False

        with self._refresh_lock:
            # Double-checked lock: if another thread already rotated the token, reuse it.
            if (
                failed_access_token is not None
                and self._access_token is not None
                and self._access_token != failed_access_token
            ):
                return True

            current_refresh = self._refresh_token
            if not current_refresh:
                return False

            if self._token_refresher is not None:
                try:
                    new_token = self._token_refresher(current_refresh)
                except Exception as exc:
                    raise IntegrationAuthError(
                        self._redact(f"Etsy OAuth token refresh failed: {exc}")
                    ) from exc
                if not new_token or not isinstance(new_token, str):
                    raise IntegrationAuthError("Etsy OAuth token refresh returned an empty token.")
                self._persist_rotated_tokens(new_token, self._refresh_token, None)
                self._access_token = new_token
                return True

            # Built-in OAuth 2.0 refresh_token grant against configured token_url.
            resp = self._transport.request(
                "POST",
                self._token_url,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json",
                },
                params={
                    "grant_type": "refresh_token",
                    "client_id": self._api_key,
                    "refresh_token": current_refresh,
                },
            )
            if resp.status_code in {400, 401, 403}:
                raise IntegrationAuthError(
                    f"Etsy OAuth refresh token rejected (HTTP {resp.status_code}); "
                    "re-authorization required."
                )
            if resp.status_code >= 500:
                raise IntegrationUnavailableError(
                    f"Etsy OAuth token endpoint unavailable (HTTP {resp.status_code})."
                )
            if resp.status_code >= 400:
                raise IntegrationAuthError(
                    f"Etsy OAuth token refresh failed (HTTP {resp.status_code})."
                )
            if not isinstance(resp.body, dict):
                raise IntegrationAuthError(
                    "Etsy OAuth token refresh returned a malformed non-object response."
                )
            new_access = resp.body.get("access_token")
            if not isinstance(new_access, str) or not new_access.strip():
                raise IntegrationAuthError(
                    "Etsy OAuth token refresh response missing valid 'access_token'."
                )
            new_refresh = resp.body.get("refresh_token")
            if new_refresh is not None and (
                not isinstance(new_refresh, str) or not new_refresh.strip()
            ):
                raise IntegrationAuthError(
                    "Etsy OAuth token refresh response contained invalid 'refresh_token'."
                )
            expires_in_raw = resp.body.get("expires_in")
            expires_in: float | None = None
            if expires_in_raw is not None:
                try:
                    expires_in = float(expires_in_raw)
                except (TypeError, ValueError) as exc:
                    raise IntegrationAuthError(
                        "Etsy OAuth token refresh response contained invalid 'expires_in'."
                    ) from exc

            rotated_access = new_access.strip()
            rotated_refresh = (
                new_refresh.strip()
                if isinstance(new_refresh, str) and new_refresh.strip()
                else self._refresh_token
            )
            self._persist_rotated_tokens(rotated_access, rotated_refresh, expires_in)
            self._access_token = rotated_access
            self._refresh_token = rotated_refresh
            return True

    def _get(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        timeout_seconds: float = 30.0,
    ) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        refreshed = False

        def _do_request() -> dict[str, Any]:
            nonlocal refreshed
            sent_token = self._access_token
            resp = self._transport.request(
                "GET",
                url,
                headers=self._build_headers(),
                params=params,
                timeout_seconds=timeout_seconds,
            )
            self._record_rate_limit_headers(resp.headers)

            if resp.status_code == 401:
                if not refreshed and self._try_refresh_token(failed_access_token=sent_token):
                    refreshed = True
                    resp = self._transport.request(
                        "GET",
                        url,
                        headers=self._build_headers(),
                        params=params,
                        timeout_seconds=timeout_seconds,
                    )
                    self._record_rate_limit_headers(resp.headers)
                if resp.status_code == 401:
                    raise IntegrationAuthError("Etsy API authentication failed (401 Unauthorized).")

            if resp.status_code == 403:
                raise IntegrationPermissionError(
                    f"Etsy API denied access (403 Forbidden) for path '{path}'."
                )

            if resp.status_code == 429:
                retry_after_raw = resp.headers.get("retry-after")
                retry_after: float | None = None
                if retry_after_raw:
                    try:
                        retry_after = float(retry_after_raw)
                    except ValueError:
                        retry_after = None
                raise IntegrationRateLimitError(
                    f"Etsy API rate limit exceeded (429) for path '{path}'.",
                    retry_after_seconds=retry_after,
                )

            if resp.status_code >= 500:
                raise IntegrationUnavailableError(
                    f"Etsy API outage ({resp.status_code}) for path '{path}'."
                )

            if resp.status_code >= 400:
                raise IntegrationMalformedResponseError(
                    f"Etsy API returned HTTP {resp.status_code} for path '{path}'."
                )

            if not isinstance(resp.body, dict):
                raise IntegrationMalformedResponseError(
                    f"Etsy API returned non-object payload for path '{path}'."
                )
            return resp.body

        return call_with_retry(
            _do_request,
            max_retries=self._max_retries,
            sleep_fn=self._sleep_fn,
        )

    def _get_paginated(
        self,
        path: str,
        *,
        params: dict[str, Any],
        timeout_seconds: float,
        max_pages: int = 5,
    ) -> dict[str, Any]:
        limit = min(max(int(params.get("limit", 25)), 1), 100)
        offset = max(int(params.get("offset", 0)), 0)
        collected: list[Any] = []
        total_count: int | None = None
        pages_fetched = 0

        for _ in range(max_pages):
            page_params = {**params, "limit": limit, "offset": offset}
            payload = self._get(path, params=page_params, timeout_seconds=timeout_seconds)
            results = payload.get("results")
            if not isinstance(results, list):
                raise IntegrationMalformedResponseError(
                    f"Etsy paginated response missing 'results' list for '{path}'."
                )
            collected.extend(results)
            if isinstance(payload.get("count"), int):
                total_count = payload["count"]
            pages_fetched += 1
            if len(results) < limit:
                break
            offset += limit
            if total_count is not None and offset >= total_count:
                break

        return {
            "results": collected,
            "count": total_count if total_count is not None else len(collected),
            "pages_fetched": pages_fetched,
            "next_offset": offset if (total_count is not None and offset < total_count) else None,
        }

    def invoke(self, request: ToolRequest) -> ToolResult:
        cap_id = request.capability_id
        args = request.arguments

        if cap_id in BLOCKED_WRITE_OPERATIONS:
            raise IntegrationPermissionError(
                f"Etsy write operation '{cap_id}' is disabled: Phase 1 Etsy integration is read-only."
            )

        if cap_id == "etsy.get_shop":
            shop_id = _path_id(args.get("shop_id") or self._shop_id, "shop_id")
            path = f"/application/shops/{shop_id}"
            data = self._get(path, timeout_seconds=request.timeout_seconds)
            source_id = shop_id
        elif cap_id == "etsy.list_shop_listings":
            shop_id = _path_id(args.get("shop_id") or self._shop_id, "shop_id")
            if args.get("state", "active") != "active":
                raise IntegrationPermissionError("Only public (active) listings may be read.")
            params = {
                "state": "active",
                "limit": args.get("limit", 25),
                "offset": args.get("offset", 0),
            }
            path = f"/application/shops/{shop_id}/listings"
            data = self._get_paginated(
                path,
                params=params,
                timeout_seconds=request.timeout_seconds,
                max_pages=int(args.get("max_pages", 5)),
            )
            source_id = shop_id
        elif cap_id == "etsy.get_listing":
            listing_id = _path_id(args.get("listing_id"), "listing_id")
            path = f"/application/listings/{listing_id}"
            data = self._get(path, timeout_seconds=request.timeout_seconds)
            if data.get("state") != "active":
                raise IntegrationPermissionError("Only public (active) listings may be read.")
            source_id = listing_id
        elif cap_id == "etsy.get_listing_inventory":
            listing_id = _path_id(args.get("listing_id"), "listing_id")
            path = f"/application/listings/{listing_id}/inventory"
            data = self._get(path, timeout_seconds=request.timeout_seconds)
            source_id = listing_id
        elif cap_id == "etsy.search_public_listings":
            keywords = str(args.get("keywords") or "").strip()
            if not keywords:
                raise IntegrationMalformedResponseError("Missing required 'keywords' argument.")
            params = {
                "keywords": keywords,
                "limit": args.get("limit", 25),
                "offset": args.get("offset", 0),
            }
            path = "/application/listings/active"
            data = self._get_paginated(
                path,
                params=params,
                timeout_seconds=request.timeout_seconds,
                max_pages=int(args.get("max_pages", 3)),
            )
            source_id = None
        else:
            raise IntegrationUnsupportedError(f"Unsupported Etsy capability '{cap_id}'.")

        provenance = Provenance(
            provider=self.provider,
            capability_id=cap_id,
            request_id=request.request_id,
            retrieved_at=utc_now_iso(),
            query_params=dict(args),
            source_url=f"{self._base_url}{path}",
            source_id=source_id,
            data_only=True,
            limitations=ETSY_LIMITATIONS,
        )
        return ToolResult(
            capability_id=cap_id,
            provider=self.provider,
            request_id=request.request_id,
            agent_id=request.agent_id,
            status="ok",
            data=data,
            provenance=provenance,
            idempotency_key=request.idempotency_key,
        )
