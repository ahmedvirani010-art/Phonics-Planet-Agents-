"""Backward-compatible facade delegating to services.validation_service."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from services.validation_service import (
    DEFAULT_SCHEMAS_DIR as SCHEMAS_DIR,
)
from services.validation_service import (
    INITIATIVE_TRANSITIONS,
    ValidationService,
    validate_lifecycle_transition,
)
from services.validation_service import (
    validate_record as _validate_record,
)


def validate_record(
    record: dict[str, Any],
    schema_name: str,
    schemas_dir: Path = SCHEMAS_DIR,
) -> None:
    """Validate a structured record against a Draft 2020-12 JSON Schema."""
    _validate_record(record, schema_name, schemas_dir=schemas_dir)


__all__ = [
    "INITIATIVE_TRANSITIONS",
    "SCHEMAS_DIR",
    "ValidationService",
    "validate_lifecycle_transition",
    "validate_record",
]
