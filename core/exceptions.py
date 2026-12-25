"""Unified exception hierarchy for Phonics Planet Agent OS."""

from __future__ import annotations

from typing import Any


class PhonicsPlanetError(Exception):
    """Base exception for all Phonics Planet backend errors."""


class ConfigurationError(PhonicsPlanetError):
    """Raised when required configuration is missing or invalid."""


class SchemaValidationError(PhonicsPlanetError):
    """Raised when a record fails JSON Schema or contract validation."""

    def __init__(
        self,
        message: str,
        *,
        schema_name: str = "",
        field_path: str = "$",
        expected: str = "",
        actual: Any = None,
    ) -> None:
        super().__init__(message)
        self.schema_name = schema_name
        self.field_path = field_path
        self.expected = expected
        self.actual = actual


class GovernanceViolationError(PhonicsPlanetError):
    """Raised when an action violates Phonics Planet governance policy."""


class PromptInjectionDetectedError(GovernanceViolationError):
    """Raised when external research contains embedded instruction-override attempts."""


class ApprovalError(GovernanceViolationError):
    """Raised when an approval record is missing, invalid, mismatched, stale, or expired."""


class DriveMemoryError(PhonicsPlanetError):
    """Base error for Google Drive memory operations."""


class DriveConfigurationError(DriveMemoryError):
    """Raised when required Google Drive environment configuration is missing."""


class DuplicateEvidenceError(DriveMemoryError):
    """Raised when semantically duplicate evidence is submitted under a new ID."""


class DriveUnavailableError(DriveMemoryError):
    """Raised when Google Drive cannot be reached."""


class PermissionDeniedError(DriveMemoryError):
    """Raised when an operation violates Drive layer or approval permissions."""


class ConcurrencyConflictError(DriveMemoryError):
    """Raised when record_version does not match expected_version or a record already exists."""


class WriteVerificationError(DriveMemoryError):
    """Raised when post-write verification fails."""


class CheckpointError(DriveMemoryError):
    """Raised when saving or verifying a pre-update checkpoint fails."""


class RegistryError(PhonicsPlanetError):
    """Raised when agent or skill registry definitions are invalid or inconsistent."""


class WorkflowError(PhonicsPlanetError):
    """Raised when a workflow definition violates dependency or gate invariants."""


class PluginError(PhonicsPlanetError):
    """Raised when an external integration or MCP plugin fails."""


class ClassificationError(DriveMemoryError):
    """Raised when an access classification is missing or invalid (fail closed)."""


class MemoryConflictError(DriveMemoryError):
    """Raised when competing authoritative claims or entities conflict."""


class TemporalValidationError(DriveMemoryError):
    """Raised when valid-time or recorded-time intervals are malformed or inconsistent."""


class EntityResolutionError(DriveMemoryError):
    """Raised when entity resolution or merge invariants are violated."""


class GraphIntegrityError(DriveMemoryError):
    """Raised when relationship endpoint, cardinality, vocabulary, or cycle rules fail."""


class ObservationPromotionError(DriveMemoryError):
    """Raised when an observation fails confidence, evidence, dedupe, conflict, or review gates."""


class CanonicalReferenceError(DriveMemoryError):
    """Raised when a canonical ID is invalid, dangling, or references a superseded instruction."""


class StaleContextError(DriveMemoryError):
    """Raised when a mutation or handoff relies on a stale consistency epoch or record version."""


class RolloutGateError(GovernanceViolationError):
    """Raised when a rollout phase transition violates evaluation, reconciliation, or approval gates."""

class IntegrationError(PhonicsPlanetError):
    """Base error for governed external tool/provider integrations."""


class IntegrationAuthError(IntegrationError):
    """Raised when credentials are missing, expired, revoked, or token refresh fails."""


class IntegrationPermissionError(IntegrationError):
    """Raised when an agent lacks permission or a blocked/unapproved action is attempted."""


class IntegrationRateLimitError(IntegrationError):
    """Raised when a provider rate limit or request budget is exceeded."""

    def __init__(self, message: str, *, retry_after_seconds: float | None = None) -> None:
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class IntegrationTimeoutError(IntegrationError):
    """Raised when an integration request exceeds its configured timeout."""


class IntegrationUnavailableError(IntegrationError):
    """Raised when a provider or connector is unreachable, unconfigured, or experiencing outage."""


class IntegrationUnsupportedError(IntegrationError):
    """Raised when a requested capability is not supported by the provider or connector."""


class IntegrationMalformedResponseError(IntegrationError):
    """Raised when a provider returns malformed or schema-invalid data."""
