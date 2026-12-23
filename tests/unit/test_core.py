"""Unit tests for Phase 1 core foundations: config, exceptions, execution context, and logging."""

from __future__ import annotations

import logging

import pytest

from core import (
    ConfigurationError,
    DriveMemoryError,
    DriveUnavailableError,
    ExecutionContext,
    GovernanceViolationError,
    PhonicsPlanetError,
    PromptInjectionDetectedError,
    get_logger,
    load_config,
    redact_secrets,
)


def test_config_loads_defaults_in_development():
    cfg = load_config(env={})
    assert cfg.environment == "development"
    assert cfg.log_level == "INFO"
    assert cfg.mcp_timeout_seconds == 30
    assert cfg.schemas_dir.is_dir()
    assert cfg.governance_dir.is_dir()
    assert cfg.agents_dir.is_dir()


def test_config_requires_drive_ids_in_production():
    with pytest.raises(ConfigurationError, match="PP_DRIVE_ROOT_FOLDER_ID"):
        load_config(env={"PP_ENV": "production"})

    cfg = load_config(
        env={
            "PP_ENV": "production",
            "PP_DRIVE_ROOT_FOLDER_ID": "folder-123",
            "PP_DRIVE_MASTER_INDEX_FILE_ID": "file-456",
            "PP_IDENTITY_SIGNING_SECRET": "x" * 32,
        }
    )
    assert cfg.environment == "production"
    assert cfg.drive_root_folder_id == "folder-123"
    assert cfg.drive_master_index_file_id == "file-456"


def test_config_rejects_invalid_values():
    with pytest.raises(ConfigurationError, match="PP_ENV"):
        load_config(env={"PP_ENV": "invalid-env"})

    with pytest.raises(ConfigurationError, match="PP_LOG_LEVEL"):
        load_config(env={"PP_LOG_LEVEL": "VERBOSE"})

    with pytest.raises(ConfigurationError, match="LC_MCP_URL"):
        load_config(env={"LC_MCP_URL": "ftp://bad.example"})

    with pytest.raises(ConfigurationError, match="PP_MCP_TIMEOUT_SECONDS"):
        load_config(env={"PP_MCP_TIMEOUT_SECONDS": "not-an-int"})

    with pytest.raises(ConfigurationError, match="PP_MCP_TIMEOUT_SECONDS"):
        load_config(env={"PP_MCP_TIMEOUT_SECONDS": "0"})


def test_config_redacts_secrets_in_repr_and_safe_dict():
    secret = "super-secret-lcommon-token-999"
    cfg = load_config(env={"LCOMMON_API_KEY": secret})
    assert secret not in repr(cfg)
    assert secret not in str(cfg.to_safe_dict())
    assert cfg.to_safe_dict()["lcommon_api_key"] == "***REDACTED***"
    assert secret in cfg.secret_values()


def test_logging_redacts_configured_and_pattern_secrets(caplog: pytest.LogCaptureFixture):
    raw_secret = "my-custom-secret-value-1234"
    logger = get_logger("phonics.test.redaction", level="INFO", extra_secrets=[raw_secret])
    logger.propagate = True

    with caplog.at_level(logging.INFO, logger="phonics.test.redaction"):
        logger.info("Using token %s and Authorization: Bearer abcdef1234567890", raw_secret)

    assert caplog.records
    rendered = caplog.records[-1].getMessage()
    assert raw_secret not in rendered
    assert "abcdef1234567890" not in rendered
    assert "***REDACTED***" in rendered


def test_redact_secrets_handles_known_key_formats():
    fake_api_key = "sk-" + "a1b2c3d4e5" * 3
    sample = f"key={fake_api_key} and Bearer tok_9876543210"
    cleaned = redact_secrets(sample)
    assert fake_api_key not in cleaned
    assert "tok_9876543210" not in cleaned


def test_execution_context_propagation():
    root_ctx = ExecutionContext(agent_id="agent-chief-of-staff", environment="test")
    task_ctx = root_ctx.with_task("TASK-000001", initiative_id="INIT-000001")
    child_ctx = task_ctx.for_agent("agent-customer-intelligence")

    assert task_ctx.correlation_id == root_ctx.correlation_id
    assert child_ctx.correlation_id == root_ctx.correlation_id
    assert child_ctx.execution_id != root_ctx.execution_id
    assert child_ctx.agent_id == "agent-customer-intelligence"
    assert child_ctx.task_id == "TASK-000001"
    assert child_ctx.initiative_id == "INIT-000001"
    assert child_ctx.to_log_extra()["agent_id"] == "agent-customer-intelligence"

    with pytest.raises(ValueError, match="agent_id"):
        ExecutionContext(agent_id="   ")


def test_exception_hierarchy_consistent():
    assert issubclass(ConfigurationError, PhonicsPlanetError)
    assert issubclass(DriveUnavailableError, DriveMemoryError)
    assert issubclass(DriveMemoryError, PhonicsPlanetError)
    assert issubclass(PromptInjectionDetectedError, GovernanceViolationError)
    assert issubclass(GovernanceViolationError, PhonicsPlanetError)
