"""Centralized, validated configuration for Phonics Planet Agent OS."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.exceptions import ConfigurationError

VALID_ENVIRONMENTS = frozenset({"development", "test", "staging", "production"})
VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})
DEFAULT_LC_MCP_URL = "https://kg.mcp.learningcommons.org/mcp"
DEFAULT_MCP_TIMEOUT_SECONDS = 30
DEFAULT_ETSY_API_BASE_URL = "https://openapi.etsy.com/v3"
DEFAULT_ETSY_TOKEN_URL = "https://api.etsy.com/v3/public/oauth/token"
DEFAULT_PLAYWRIGHT_ALLOWED_DOMAINS: tuple[str, ...] = (
    "etsy.com",
    "teacherspayteachers.com",
    "pinterest.com",
    "reddit.com",
    "quora.com",
)
DEFAULT_PLAYWRIGHT_MAX_ACTIONS = 15
DEFAULT_PLAYWRIGHT_TIMEOUT_SECONDS = 30
SECRET_FIELD_NAMES = frozenset(
    {
        "lcommon_api_key",
        "etsy_api_key",
        "etsy_shared_secret",
        "etsy_access_token",
        "etsy_refresh_token",
        "canva_api_token",
        "profittree_api_token",
        "identity_signing_secret",
    }
)
MIN_SIGNING_SECRET_LENGTH = 32

REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class AppConfig:
    """Immutable application configuration separating defaults, env settings, and secrets."""

    environment: str
    log_level: str
    repo_root: Path
    drive_root_folder_id: str | None = None
    drive_master_index_file_id: str | None = None
    lc_mcp_url: str = DEFAULT_LC_MCP_URL
    mcp_timeout_seconds: int = DEFAULT_MCP_TIMEOUT_SECONDS
    lcommon_api_key: str | None = None
    identity_signing_secret: str | None = None
    # Etsy Open API v3 (Phase 1: read-only)
    etsy_api_base_url: str = DEFAULT_ETSY_API_BASE_URL
    etsy_token_url: str = DEFAULT_ETSY_TOKEN_URL
    etsy_shop_id: str | None = None
    etsy_api_key: str | None = None
    etsy_shared_secret: str | None = None
    etsy_access_token: str | None = None
    etsy_refresh_token: str | None = None
    # Playwright governed browser research
    playwright_headless: bool = True
    playwright_timeout_seconds: int = DEFAULT_PLAYWRIGHT_TIMEOUT_SECONDS
    playwright_max_actions: int = DEFAULT_PLAYWRIGHT_MAX_ACTIONS
    playwright_allowed_domains: tuple[str, ...] = DEFAULT_PLAYWRIGHT_ALLOWED_DOMAINS
    # Canva MCP connector (discovery-first)
    canva_mcp_url: str | None = None
    canva_api_token: str | None = None
    # ProfitTree MCP connector (discovery-first)
    profittree_mcp_url: str | None = None
    profittree_api_token: str | None = None
    # Durable integration audit trail (optional JSONL file path)
    integration_audit_log_path: str | None = None

    @property
    def schemas_dir(self) -> Path:
        return self.repo_root / "schemas"

    @property
    def governance_dir(self) -> Path:
        return self.repo_root / "governance"

    @property
    def agents_dir(self) -> Path:
        return self.repo_root / "agents"

    @property
    def plugins_dir(self) -> Path:
        return self.repo_root / ".agents" / "plugins"

    def secret_values(self) -> tuple[str, ...]:
        """Return non-empty secret values for log redaction."""
        values = [
            self.lcommon_api_key,
            self.identity_signing_secret,
            self.etsy_api_key,
            self.etsy_shared_secret,
            self.etsy_access_token,
            self.etsy_refresh_token,
            self.canva_api_token,
            self.profittree_api_token,
        ]
        return tuple(v for v in values if v)

    def to_safe_dict(self) -> dict[str, Any]:
        """Return a serializable dictionary with all secrets redacted."""
        return {
            "environment": self.environment,
            "log_level": self.log_level,
            "repo_root": str(self.repo_root),
            "drive_root_folder_id": self.drive_root_folder_id,
            "drive_master_index_file_id": self.drive_master_index_file_id,
            "lc_mcp_url": self.lc_mcp_url,
            "mcp_timeout_seconds": self.mcp_timeout_seconds,
            "lcommon_api_key": "***REDACTED***" if self.lcommon_api_key else None,
            "identity_signing_secret": "***REDACTED***" if self.identity_signing_secret else None,
            "etsy_api_base_url": self.etsy_api_base_url,
            "etsy_token_url": self.etsy_token_url,
            "etsy_shop_id": self.etsy_shop_id,
            "etsy_api_key": "***REDACTED***" if self.etsy_api_key else None,
            "etsy_shared_secret": "***REDACTED***" if self.etsy_shared_secret else None,
            "etsy_access_token": "***REDACTED***" if self.etsy_access_token else None,
            "etsy_refresh_token": "***REDACTED***" if self.etsy_refresh_token else None,
            "playwright_headless": self.playwright_headless,
            "playwright_timeout_seconds": self.playwright_timeout_seconds,
            "playwright_max_actions": self.playwright_max_actions,
            "playwright_allowed_domains": list(self.playwright_allowed_domains),
            "canva_mcp_url": self.canva_mcp_url,
            "canva_api_token": "***REDACTED***" if self.canva_api_token else None,
            "profittree_mcp_url": self.profittree_mcp_url,
            "profittree_api_token": "***REDACTED***" if self.profittree_api_token else None,
        }

    def __repr__(self) -> str:
        safe = self.to_safe_dict()
        fields_repr = ", ".join(f"{k}={v!r}" for k, v in safe.items())
        return f"AppConfig({fields_repr})"


def _parse_timeout(raw: str | None, *, env_name: str = "PP_MCP_TIMEOUT_SECONDS") -> int:
    if raw is None or raw.strip() == "":
        return DEFAULT_MCP_TIMEOUT_SECONDS
    try:
        timeout = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError(
            f"Invalid {env_name} value {raw!r}: must be a positive integer"
        ) from exc
    if timeout <= 0 or timeout > 300:
        raise ConfigurationError(
            f"Invalid {env_name} value {timeout}: must be between 1 and 300"
        )
    return timeout


def _parse_bool(raw: str | None, *, default: bool) -> bool:
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _validate_optional_url(url: str | None, *, env_name: str) -> str | None:
    if url is None:
        return None
    cleaned = url.strip()
    if not cleaned:
        return None
    if not cleaned.startswith(("https://", "http://")):
        raise ConfigurationError(
            f"Invalid {env_name} {cleaned!r}: must start with http:// or https://"
        )
    return cleaned


def load_config(
    env: Mapping[str, str] | None = None,
    *,
    repo_root: Path = REPO_ROOT,
) -> AppConfig:
    """Load and validate application configuration from environment variables."""
    source = os.environ if env is None else env

    environment = source.get("PP_ENV", "development").strip().lower()
    if environment not in VALID_ENVIRONMENTS:
        raise ConfigurationError(
            f"Invalid PP_ENV {environment!r}. Must be one of: {sorted(VALID_ENVIRONMENTS)}"
        )

    log_level = source.get("PP_LOG_LEVEL", "INFO").strip().upper()
    if log_level not in VALID_LOG_LEVELS:
        raise ConfigurationError(
            f"Invalid PP_LOG_LEVEL {log_level!r}. Must be one of: {sorted(VALID_LOG_LEVELS)}"
        )

    drive_root = source.get("PP_DRIVE_ROOT_FOLDER_ID", "").strip() or None
    drive_index = source.get("PP_DRIVE_MASTER_INDEX_FILE_ID", "").strip() or None
    signing_secret = source.get("PP_IDENTITY_SIGNING_SECRET", "").strip() or None

    if environment == "production":
        missing = []
        if not drive_root:
            missing.append("PP_DRIVE_ROOT_FOLDER_ID")
        if not drive_index:
            missing.append("PP_DRIVE_MASTER_INDEX_FILE_ID")
        if not signing_secret:
            missing.append("PP_IDENTITY_SIGNING_SECRET")
        if missing:
            raise ConfigurationError(
                f"Missing required production configuration: {', '.join(missing)}"
            )
    if signing_secret is not None and len(signing_secret) < MIN_SIGNING_SECRET_LENGTH:
        raise ConfigurationError(
            f"Invalid PP_IDENTITY_SIGNING_SECRET: must be at least {MIN_SIGNING_SECRET_LENGTH} characters"
        )

    lc_mcp_url = source.get("LC_MCP_URL", DEFAULT_LC_MCP_URL).strip() or DEFAULT_LC_MCP_URL
    if not lc_mcp_url.startswith(("https://", "http://")):
        raise ConfigurationError(
            f"Invalid LC_MCP_URL {lc_mcp_url!r}: must start with http:// or https://"
        )

    mcp_timeout = _parse_timeout(source.get("PP_MCP_TIMEOUT_SECONDS"))
    lcommon_api_key = source.get("LCOMMON_API_KEY", "").strip() or None

    etsy_api_base_url = (
        _validate_optional_url(
            source.get("ETSY_API_BASE_URL", DEFAULT_ETSY_API_BASE_URL),
            env_name="ETSY_API_BASE_URL",
        )
        or DEFAULT_ETSY_API_BASE_URL
    )
    etsy_token_url = (
        _validate_optional_url(
            source.get("ETSY_TOKEN_URL", DEFAULT_ETSY_TOKEN_URL),
            env_name="ETSY_TOKEN_URL",
        )
        or DEFAULT_ETSY_TOKEN_URL
    )
    playwright_timeout = _parse_timeout(
        source.get("PP_PLAYWRIGHT_TIMEOUT_SECONDS"),
        env_name="PP_PLAYWRIGHT_TIMEOUT_SECONDS",
    )
    raw_domains = source.get("PP_PLAYWRIGHT_ALLOWED_DOMAINS", "").strip()
    if raw_domains:
        playwright_domains = tuple(
            d.strip().lower() for d in raw_domains.split(",") if d.strip()
        )
        if not set(playwright_domains) <= set(DEFAULT_PLAYWRIGHT_ALLOWED_DOMAINS):
            raise ConfigurationError(
                "PP_PLAYWRIGHT_ALLOWED_DOMAINS may only narrow the approved list"
            )
    else:
        playwright_domains = DEFAULT_PLAYWRIGHT_ALLOWED_DOMAINS

    raw_max_actions = source.get("PP_PLAYWRIGHT_MAX_ACTIONS", "").strip()
    if raw_max_actions:
        try:
            playwright_max_actions = int(raw_max_actions)
        except ValueError as exc:
            raise ConfigurationError(
                f"Invalid PP_PLAYWRIGHT_MAX_ACTIONS value {raw_max_actions!r}: must be an integer"
            ) from exc
        if playwright_max_actions <= 0 or playwright_max_actions > 100:
            raise ConfigurationError(
                f"Invalid PP_PLAYWRIGHT_MAX_ACTIONS value {playwright_max_actions}: "
                "must be between 1 and 100"
            )
    else:
        playwright_max_actions = DEFAULT_PLAYWRIGHT_MAX_ACTIONS

    return AppConfig(
        environment=environment,
        log_level=log_level,
        repo_root=repo_root.resolve(),
        drive_root_folder_id=drive_root,
        drive_master_index_file_id=drive_index,
        lc_mcp_url=lc_mcp_url,
        mcp_timeout_seconds=mcp_timeout,
        lcommon_api_key=lcommon_api_key,
        identity_signing_secret=signing_secret,
        etsy_api_base_url=etsy_api_base_url,
        etsy_token_url=etsy_token_url,
        etsy_shop_id=source.get("ETSY_SHOP_ID", "").strip() or None,
        etsy_api_key=source.get("ETSY_API_KEY", "").strip() or None,
        etsy_shared_secret=source.get("ETSY_SHARED_SECRET", "").strip() or None,
        etsy_access_token=source.get("ETSY_ACCESS_TOKEN", "").strip() or None,
        etsy_refresh_token=source.get("ETSY_REFRESH_TOKEN", "").strip() or None,
        playwright_headless=_parse_bool(source.get("PP_PLAYWRIGHT_HEADLESS"), default=True),
        playwright_timeout_seconds=playwright_timeout,
        playwright_max_actions=playwright_max_actions,
        playwright_allowed_domains=playwright_domains,
        canva_mcp_url=_validate_optional_url(
            source.get("CANVA_MCP_URL"), env_name="CANVA_MCP_URL"
        ),
        canva_api_token=source.get("CANVA_API_TOKEN", "").strip() or None,
        profittree_mcp_url=_validate_optional_url(
            source.get("PROFITTREE_MCP_URL"), env_name="PROFITTREE_MCP_URL"
        ),
        profittree_api_token=source.get("PROFITTREE_API_TOKEN", "").strip() or None,
        integration_audit_log_path=source.get("PP_INTEGRATION_AUDIT_LOG_PATH", "").strip() or None,
    )
