"""Draft 2020-12 JSON Schema and lifecycle transition validator for Phonics Planet OS."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas"

INITIATIVE_TRANSITIONS: dict[str, set[str]] = {
    "identified": {"researching", "deferred", "rejected", "cancelled"},
    "researching": {"validated", "blocked", "owner_action_required", "deferred", "cancelled"},
    "validated": {"prioritized", "deferred", "rejected", "cancelled"},
    "prioritized": {"awaiting_approval", "in_progress", "blocked", "deferred", "cancelled"},
    "awaiting_approval": {"approved", "rejected", "deferred", "owner_action_required"},
    "approved": {"in_progress", "blocked", "cancelled"},
    "in_progress": {"quality_review", "blocked", "owner_action_required", "cancelled"},
    "quality_review": {"completed", "in_progress", "blocked", "owner_action_required"},
    "completed": {"performance_review"},
    "performance_review": set(),
    "blocked": {"researching", "prioritized", "in_progress", "quality_review", "cancelled"},
    "owner_action_required": {"researching", "prioritized", "approved", "in_progress", "rejected", "cancelled"},
    "deferred": {"identified", "prioritized", "cancelled"},
    "rejected": set(),
    "cancelled": set(),
}

TASK_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"in_progress", "blocked", "owner_action_required", "cancelled"},
    "in_progress": {"quality_review", "blocked", "owner_action_required", "cancelled"},
    "quality_review": {"completed", "in_progress", "blocked", "owner_action_required"},
    "completed": set(),
    "blocked": {"pending", "in_progress", "quality_review", "cancelled"},
    "owner_action_required": {"pending", "in_progress", "cancelled"},
    "cancelled": set(),
}


def _build_registry(schemas_dir: Path = SCHEMAS_DIR) -> Registry:
    resources = []
    for schema_path in sorted(schemas_dir.glob("*.schema.json")):
        data = json.loads(schema_path.read_text(encoding="utf-8"))
        schema_id = data.get("$id", schema_path.name)
        resource = Resource.from_contents(data)
        resources.append((schema_id, resource))
        resources.append((schema_path.name, resource))
    return Registry().with_resources(resources)


def validate_record(record: dict[str, Any], schema_name: str, schemas_dir: Path = SCHEMAS_DIR) -> None:
    """Validate a structured record against a Draft 2020-12 JSON Schema."""
    schema_path = schemas_dir / f"{schema_name}.schema.json"
    if not schema_path.exists():
        raise FileNotFoundError(f"Unknown schema: {schema_path}")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    registry = _build_registry(schemas_dir)
    validator = Draft202012Validator(schema, registry=registry)
    validator.validate(record)
    if schema_name == "quality-review":
        if record.get("verdict") == "pass" and (record.get("blocking_issues") or []):
            raise ValueError(
                "QA pass record rejected: verdict='pass' cannot contain unresolved blocking_issues"
            )


def validate_lifecycle_transition(
    current_status: str,
    next_status: str,
    record_type: str = "initiative",
) -> None:
    """Enforce permitted lifecycle transitions for Initiative or Task records."""
    transitions = INITIATIVE_TRANSITIONS if record_type == "initiative" else TASK_TRANSITIONS
    if current_status not in transitions:
        raise ValueError(f"Unknown current {record_type} status: {current_status}")
    allowed = transitions[current_status]
    if next_status not in allowed:
        raise ValueError(
            f"Invalid {record_type} lifecycle transition '{current_status}' -> '{next_status}'. "
            f"Allowed: {sorted(allowed)}"
        )

