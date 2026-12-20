"""Contract and regression tests for all Phonics Planet JSON Schemas (Phase 2)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from core.exceptions import SchemaValidationError
from services.validation_service import (
    ValidationService,
    clear_schema_cache,
    validate_lifecycle_transition,
)
from tests.fixtures.records import make_valid_records


def test_all_schemas_valid_draft_2020_12_and_refs_resolve():
    svc = ValidationService()
    errors = svc.validate_all_schemas()
    assert errors == []
    assert len(svc.available_schemas()) == 12


@pytest.mark.parametrize("schema_name,record", sorted(make_valid_records().items()))
def test_valid_records_pass_and_are_not_mutated(schema_name: str, record: dict):
    svc = ValidationService()
    snapshot = copy.deepcopy(record)
    svc.validate_record(record, schema_name)
    assert record == snapshot


def test_missing_required_field_fails_with_actionable_error():
    svc = ValidationService()
    record = make_valid_records()["initiative"]
    del record["acceptance_criteria"]

    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(record, "initiative")

    err = exc_info.value
    assert err.schema_name == "initiative"
    assert "acceptance_criteria" in str(err)


def test_invalid_data_type_identifies_exact_field():
    svc = ValidationService()
    record = make_valid_records()["initiative"]
    record["priority_score"] = "high"

    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(record, "initiative")

    assert exc_info.value.field_path == "$.priority_score"
    assert "number" in exc_info.value.expected


def test_invalid_schema_version_fails():
    svc = ValidationService()
    record = make_valid_records()["task"]
    record["schema_version"] = "v1"

    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(record, "task")

    assert exc_info.value.field_path == "$.schema_version"


def test_invalid_identifier_and_enum_fail():
    svc = ValidationService()
    bad_id = make_valid_records()["evidence"]
    bad_id["id"] = "BAD-123"
    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(bad_id, "evidence")
    assert exc_info.value.field_path == "$.id"

    bad_enum = make_valid_records()["approval"]
    bad_enum["scope"] = "unlimited_power"
    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(bad_enum, "approval")
    assert exc_info.value.field_path == "$.scope"


def test_non_dict_malformed_record_rejected():
    svc = ValidationService()
    res = svc.check_record(["not", "a", "dict"], "task")  # type: ignore[arg-type]
    assert res.valid is False
    assert res.issues[0].field_path == "$"


def test_unresolvable_schema_reference_detected(tmp_path: Path):
    bad_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://phonicsplanet.local/schemas/broken.schema.json",
        "allOf": [{"$ref": "nonexistent.schema.json#/$defs/missing"}],
    }
    (tmp_path / "broken.schema.json").write_text(json.dumps(bad_schema), encoding="utf-8")
    clear_schema_cache()
    try:
        errors = ValidationService(schemas_dir=tmp_path).validate_all_schemas()
        assert any("unresolvable $ref" in e for e in errors)
    finally:
        clear_schema_cache()


def test_lifecycle_transitions_regression():
    validate_lifecycle_transition("identified", "researching")
    validate_lifecycle_transition("quality_review", "in_progress")
    with pytest.raises(ValueError, match="Invalid lifecycle transition"):
        validate_lifecycle_transition("identified", "completed")
    with pytest.raises(ValueError, match="Unknown current status"):
        validate_lifecycle_transition("nonexistent_state", "researching")


def test_wiki_page_enforces_provenance_and_derived_summary_marker():
    svc = ValidationService()

    empty_sources = make_valid_records()["wiki-page"]
    empty_sources["sources"] = []
    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(empty_sources, "wiki-page")
    assert exc_info.value.field_path == "$.sources"

    uncited_fact = make_valid_records()["wiki-page"]
    uncited_fact["facts"][0]["source_refs"] = []
    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(uncited_fact, "wiki-page")
    assert exc_info.value.field_path == "$.facts[0].source_refs"

    unmarked_summary = make_valid_records()["wiki-page"]
    unmarked_summary["derived_summary"]["is_derived"] = False
    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(unmarked_summary, "wiki-page")
    assert exc_info.value.field_path == "$.derived_summary.is_derived"

    missing_method = make_valid_records()["wiki-page"]
    missing_method["facts"][0]["kind"] = "hypothesis"
    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(missing_method, "wiki-page")
    assert "derivation_methodology" in str(exc_info.value)

    missing_source_type = make_valid_records()["wiki-page"]
    del missing_source_type["sources"][0]["source_type"]
    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(missing_source_type, "wiki-page")
    assert "source_type" in str(exc_info.value)

    valid_evidence = make_valid_records()["wiki-page"]
    valid_evidence["page_type"] = "evidence"
    valid_evidence["topic_key"] = "evidence:competitor-audit"
    valid_evidence["page_details"] = {"origin": "Reddit", "evidence_status": "verified"}
    svc.validate_record(valid_evidence, "wiki-page")

    invalid_evidence = make_valid_records()["wiki-page"]
    invalid_evidence["page_type"] = "evidence"
    invalid_evidence["topic_key"] = "evidence:competitor-audit"
    invalid_evidence["page_details"] = {"origin": "Reddit"}
    with pytest.raises(SchemaValidationError) as exc_info:
        svc.validate_record(invalid_evidence, "wiki-page")
    assert "evidence_status" in str(exc_info.value)

