"""Centralized Draft 2020-12 JSON Schema validation and lifecycle transition service."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from jsonschema import ValidationError as JsonSchemaValidationError
from referencing import Registry, Resource
from referencing.exceptions import Unresolvable

from core.config import REPO_ROOT
from core.exceptions import SchemaValidationError

DEFAULT_SCHEMAS_DIR = REPO_ROOT / "schemas"
DRAFT_2020_12_URI = "https://json-schema.org/draft/2020-12/schema"

INITIATIVE_TRANSITIONS: dict[str, frozenset[str]] = {
    "identified": frozenset({"researching", "deferred", "rejected", "cancelled"}),
    "researching": frozenset(
        {"validated", "blocked", "owner_action_required", "deferred", "cancelled"}
    ),
    "validated": frozenset({"prioritized", "deferred", "rejected", "cancelled"}),
    "prioritized": frozenset(
        {"awaiting_approval", "in_progress", "blocked", "deferred", "cancelled"}
    ),
    "awaiting_approval": frozenset({"approved", "rejected", "deferred", "owner_action_required"}),
    "approved": frozenset({"in_progress", "blocked", "cancelled"}),
    "in_progress": frozenset({"quality_review", "blocked", "owner_action_required", "cancelled"}),
    "quality_review": frozenset({"completed", "in_progress", "blocked", "owner_action_required"}),
    "completed": frozenset({"performance_review"}),
    "performance_review": frozenset(),
    "blocked": frozenset({"researching", "prioritized", "in_progress", "quality_review", "cancelled"}),
    "owner_action_required": frozenset(
        {"researching", "prioritized", "approved", "in_progress", "rejected", "cancelled"}
    ),
    "deferred": frozenset({"identified", "prioritized", "cancelled"}),
    "rejected": frozenset(),
    "cancelled": frozenset(),
}

TASK_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"in_progress", "blocked", "owner_action_required", "cancelled"}),
    "in_progress": frozenset({"quality_review", "blocked", "owner_action_required", "cancelled"}),
    "quality_review": frozenset({"completed", "in_progress", "blocked", "owner_action_required"}),
    "completed": frozenset(),
    "blocked": frozenset({"pending", "in_progress", "quality_review", "cancelled"}),
    "owner_action_required": frozenset({"pending", "in_progress", "cancelled"}),
    "cancelled": frozenset(),
}


@dataclass(frozen=True)
class ValidationIssue:
    """Actionable description of a single schema validation failure."""

    field_path: str
    message: str
    expected: str
    actual: Any = None


@dataclass(frozen=True)
class ValidationResult:
    """Structured result returned by non-raising validation calls."""

    valid: bool
    schema_name: str
    issues: tuple[ValidationIssue, ...] = ()


def _format_json_path(error: JsonSchemaValidationError) -> str:
    parts = ["$"]
    for elem in error.absolute_path:
        if isinstance(elem, int):
            parts.append(f"[{elem}]")
        else:
            parts.append(f".{elem}")
    return "".join(parts)


def _extract_expected(error: JsonSchemaValidationError) -> str:
    if error.validator == "required":
        return f"required fields: {error.validator_value}"
    if error.validator == "enum":
        return f"one of {error.validator_value}"
    if error.validator == "type":
        return f"type {error.validator_value}"
    if error.validator == "pattern":
        return f"pattern {error.validator_value!r}"
    return f"{error.validator}={error.validator_value!r}"


@lru_cache(maxsize=8)
def _load_schema_bundle(
    resolved_dir: Path,
) -> tuple[dict[str, dict[str, Any]], Registry]:
    schemas: dict[str, dict[str, Any]] = {}
    resources: list[tuple[str, Resource]] = []

    for schema_path in sorted(resolved_dir.glob("*.schema.json")):
        data = json.loads(schema_path.read_text(encoding="utf-8"))
        name = schema_path.name.removesuffix(".schema.json")
        schemas[name] = data
        schema_id = data.get("$id", schema_path.name)
        resource = Resource.from_contents(data)
        resources.append((schema_id, resource))
        resources.append((schema_path.name, resource))

    return schemas, Registry().with_resources(resources)


@lru_cache(maxsize=8)
def _registered_majors(resolved_dir: Path) -> dict[str, int]:
    """Major version per schema, from schema-versions.yaml when the directory has one."""
    path = resolved_dir / "schema-versions.yaml"
    if not path.is_file():
        return {}
    entries = yaml.safe_load(path.read_text(encoding="utf-8"))["schemas"]
    return {name: int(meta["version"].split(".")[0]) for name, meta in entries.items()}


def clear_schema_cache() -> None:
    """Clear cached schema bundles (useful in tests using temporary directories)."""
    _load_schema_bundle.cache_clear()
    _registered_majors.cache_clear()


def _collect_refs(node: Any) -> list[str]:
    refs: list[str] = []
    if isinstance(node, dict):
        if "$ref" in node and isinstance(node["$ref"], str):
            refs.append(node["$ref"])
        for value in node.values():
            refs.extend(_collect_refs(value))
    elif isinstance(node, list):
        for item in node:
            refs.extend(_collect_refs(item))
    return refs


class ValidationService:
    """Validates Phonics Planet business records against Draft 2020-12 JSON Schemas."""

    def __init__(self, schemas_dir: Path = DEFAULT_SCHEMAS_DIR) -> None:
        self.schemas_dir = schemas_dir.resolve()

    def available_schemas(self) -> list[str]:
        schemas, _ = _load_schema_bundle(self.schemas_dir)
        return sorted(schemas.keys())

    def check_record(self, record: dict[str, Any], schema_name: str) -> ValidationResult:
        """Validate a record without mutating it and return a structured ValidationResult."""
        if not isinstance(record, dict):
            issue = ValidationIssue(
                field_path="$",
                message="Record must be a JSON object (dict)",
                expected="type object",
                actual=type(record).__name__,
            )
            return ValidationResult(valid=False, schema_name=schema_name, issues=(issue,))

        schemas, registry = _load_schema_bundle(self.schemas_dir)
        if schema_name not in schemas:
            raise FileNotFoundError(
                f"Unknown schema: {self.schemas_dir / f'{schema_name}.schema.json'}"
            )

        validator = Draft202012Validator(schemas[schema_name], registry=registry)
        errors = sorted(
            validator.iter_errors(record),
            key=lambda e: (list(e.absolute_path), e.message),
        )
        version_issues: tuple[ValidationIssue, ...] = ()
        major = _registered_majors(self.schemas_dir).get(schema_name)
        version = record.get("schema_version")
        if major is not None and isinstance(version, str) and version.split(".")[0] != str(major):
            version_issues = (
                ValidationIssue(
                    field_path="$.schema_version",
                    message=f"Unsupported schema major version {version!r}",
                    expected=f"{major}.x.x",
                    actual=version,
                ),
            )
        if not errors and not version_issues:
            return ValidationResult(valid=True, schema_name=schema_name)

        issues = version_issues + tuple(
            ValidationIssue(
                field_path=_format_json_path(err),
                message=err.message,
                expected=_extract_expected(err),
                actual=err.instance,
            )
            for err in errors
        )
        return ValidationResult(valid=False, schema_name=schema_name, issues=issues)

    def validate_record(self, record: dict[str, Any], schema_name: str) -> None:
        """Validate a record and raise SchemaValidationError with field-level details on failure."""
        result = self.check_record(record, schema_name)
        if not result.valid:
            first = result.issues[0]
            summary = "; ".join(f"{i.field_path}: {i.message}" for i in result.issues)
            raise SchemaValidationError(
                f"Schema '{schema_name}' validation failed ({len(result.issues)} error(s)): {summary}",
                schema_name=schema_name,
                field_path=first.field_path,
                expected=first.expected,
                actual=first.actual,
            )

    def validate_all_schemas(self) -> list[str]:
        """Verify all schemas are valid Draft 2020-12 documents with resolvable $ref pointers."""
        errors: list[str] = []
        schemas, registry = _load_schema_bundle(self.schemas_dir)

        for name, schema in sorted(schemas.items()):
            if schema.get("$schema") != DRAFT_2020_12_URI:
                errors.append(f"Schema '{name}' does not declare Draft 2020-12 $schema URI")
            if not schema.get("$id"):
                errors.append(f"Schema '{name}' is missing $id")
            try:
                Draft202012Validator.check_schema(schema)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Schema '{name}' is not a valid Draft 2020-12 schema: {exc}")
                continue

            base_uri = schema.get("$id", f"{name}.schema.json")
            resolver = registry.resolver(base_uri=base_uri)
            for ref in _collect_refs(schema):
                try:
                    resolver.lookup(ref)
                except (Unresolvable, LookupError) as exc:
                    errors.append(f"Schema '{name}' has unresolvable $ref '{ref}': {exc}")

        return errors


def validate_record(
    record: dict[str, Any],
    schema_name: str,
    schemas_dir: Path = DEFAULT_SCHEMAS_DIR,
) -> None:
    """Module-level convenience wrapper for validating a single record."""
    ValidationService(schemas_dir=schemas_dir).validate_record(record, schema_name)


def validate_lifecycle_transition(
    current_status: str, next_status: str, record_type: str = "initiative"
) -> None:
    """Enforce permitted Initiative or Task lifecycle transitions."""
    transitions = TASK_TRANSITIONS if record_type == "task" else INITIATIVE_TRANSITIONS
    if current_status not in transitions:
        raise ValueError(f"Unknown current {record_type} status: {current_status}")
    allowed = transitions[current_status]
    if next_status not in allowed:
        raise ValueError(
            f"Invalid {record_type} lifecycle transition '{current_status}' -> '{next_status}'. "
            f"Allowed: {sorted(allowed)}"
        )
