"""Core backend foundations for Phonics Planet Agent OS."""

from core.config import REPO_ROOT, AppConfig, load_config
from core.exceptions import (
    ApprovalError,
    CheckpointError,
    ConcurrencyConflictError,
    ConfigurationError,
    DriveMemoryError,
    DriveUnavailableError,
    GovernanceViolationError,
    PermissionDeniedError,
    PhonicsPlanetError,
    PluginError,
    PromptInjectionDetectedError,
    RegistryError,
    SchemaValidationError,
    WorkflowError,
    WriteVerificationError,
)
from core.execution_context import ExecutionContext
from core.logging import get_logger, redact_secrets

__all__ = [
    "REPO_ROOT",
    "AppConfig",
    "ApprovalError",
    "CheckpointError",
    "ConcurrencyConflictError",
    "ConfigurationError",
    "DriveMemoryError",
    "DriveUnavailableError",
    "ExecutionContext",
    "GovernanceViolationError",
    "PermissionDeniedError",
    "PhonicsPlanetError",
    "PluginError",
    "PromptInjectionDetectedError",
    "RegistryError",
    "SchemaValidationError",
    "WorkflowError",
    "WriteVerificationError",
    "get_logger",
    "load_config",
    "redact_secrets",
]
