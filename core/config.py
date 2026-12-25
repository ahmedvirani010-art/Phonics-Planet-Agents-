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
SECRET_FIELD_NAMES = frozenset({"lcommon_api_key", "identity_signing_secret"})
MIN_SIGNING_SECRET_LENGTH = 32
DEFAULT_CURRICULUM_DATA_DIR = Path("~/.phonics-planet/curriculum-sources")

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
    curriculum_data_dir: Path = DEFAULT_CURRICULUM_DATA_DIR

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
        values = [self.lcommon_api_key, self.identity_signing_secret]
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
            "curriculum_data_dir": str(self.curriculum_data_dir),
            "lcommon_api_key": "***REDACTED***" if self.lcommon_api_key else None,
            "identity_signing_secret": "***REDACTED***" if self.identity_signing_secret else None,
        }

    def __repr__(self) -> str:
        safe = self.to_safe_dict()
        fields_repr = ", ".join(f"{k}={v!r}" for k, v in safe.items())
        return f"AppConfig({fields_repr})"


def _parse_timeout(raw: str | None) -> int:
    if raw is None or raw.strip() == "":
        return DEFAULT_MCP_TIMEOUT_SECONDS
    try:
        timeout = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError(
            f"Invalid PP_MCP_TIMEOUT_SECONDS value {raw!r}: must be a positive integer"
        ) from exc
    if timeout <= 0 or timeout > 300:
        raise ConfigurationError(
            f"Invalid PP_MCP_TIMEOUT_SECONDS value {timeout}: must be between 1 and 300"
        )
    return timeout


def _parse_curriculum_data_dir(raw: str | None, repo_root: Path) -> Path:
    path = Path((raw or "").strip() or DEFAULT_CURRICULUM_DATA_DIR).expanduser()
    if not path.is_absolute():
        raise ConfigurationError(f"Invalid PP_CURRICULUM_DATA_DIR {raw!r}: must be an absolute path")
    path = path.resolve()
    if path.is_relative_to(repo_root.resolve()):
        raise ConfigurationError(
            f"Invalid PP_CURRICULUM_DATA_DIR {raw!r}: must be outside the repository"
        )
    return path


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
    curriculum_data_dir = _parse_curriculum_data_dir(
        source.get("PP_CURRICULUM_DATA_DIR"), repo_root
    )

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
        curriculum_data_dir=curriculum_data_dir,
    )
