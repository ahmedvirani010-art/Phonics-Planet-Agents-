"""Draft 2020-12 JSON Schema and lifecycle transition validator for Phonics Planet OS."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from services.validation_service import validate_lifecycle_transition

__all__ = ["validate_lifecycle_transition", "validate_record"]

SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas"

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
    if (
        schema_name == "quality-review"
        and record.get("verdict") == "pass"
        and record.get("blocking_issues")
    ):
        raise ValueError(
            "QA pass record rejected: verdict='pass' cannot contain unresolved blocking_issues"
        )
