"""Contract test verifying schemas/schema-versions.yaml matches ValidationService.available_schemas()."""

from __future__ import annotations

import yaml

from core.config import REPO_ROOT
from services.validation_service import ValidationService


def test_schema_version_registry_matches_available_schemas() -> None:
    registry_path = REPO_ROOT / "schemas" / "schema-versions.yaml"
    data = yaml.safe_load(registry_path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    registered = set(data["schemas"].keys())
    actual = set(ValidationService().available_schemas())
    assert registered == actual
    for name, meta in data["schemas"].items():
        assert isinstance(meta.get("version"), str) and meta["version"].count(".") == 2, name
        assert meta.get("compatibility"), name
