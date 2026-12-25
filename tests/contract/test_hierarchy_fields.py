"""New record fields S-1 to S-9: each new value accepted, each incomplete one refused."""

from __future__ import annotations

from typing import Any

import pytest

from core.exceptions import SchemaValidationError
from services.validation_service import ValidationService
from tests.fixtures import hierarchy as h

SPEC = h.specification()
QA = "quality-review"
CHECK = ValidationService().validate_record


def without(record: dict[str, Any], field: str) -> dict[str, Any]:
    return {k: v for k, v in record.items() if k != field}


UFLI = h.review(1, "curriculum_alignment_qa", SPEC, ufli_deviations=[h.deviation(decision_ref="DEC-000001")])
DEFECT = {"severity": "S2", "summary": "Wrong word", "location": "page 1"}
BOUND = h.ref(SPEC)
FILE = h.manifest()["files"][0]

GOOD = [
    ("deliverable", h.manifest()), ("deliverable", h.package(SPEC)),
    ("deliverable", h.deliverable("DELIV-000003", "instructional_blueprint", h.TEACHING)),
    ("deliverable", h.deliverable("DELIV-000004", "performance_review", h.ANALYST)),
    *((QA, h.review(1, kind, SPEC)) for kind in (
        "curriculum_alignment_qa", "specification_qa", "final_file_qa", "release_acceptance_qa")),
    (QA, h.review(1, "final_file_qa", SPEC, reviewed_stage="final_files")),
    (QA, h.review(1, "release_acceptance_qa", SPEC, reviewed_stage="release_package")),
    (QA, UFLI), (QA, h.review(1, "specification_qa", SPEC, "fail", defects=[DEFECT])),
    (QA, h.review(1, "specification_qa", SPEC, "blocked")),
    ("task", h.task(reviewer=h.QA, input_refs=["DELIV-000001"], exclusions=["No price"], due_date="2027-01-31", reason="x")),
    ("agent-handoff", h.handoff(h.ARCHITECT, h.DIRECTOR, bound_refs=[BOUND])),
    ("decision", h.decision(SPEC)),
]
BAD = [
    ("deliverable", h.deliverable("DELIV-000003", "unknown_type", h.TEACHING)),
    ("deliverable", without(h.manifest(), "files")), ("deliverable", h.manifest() | {"files": []}),
    ("deliverable", h.manifest() | {"files": [FILE | {"sha256": "abc"}]}),
    *(("deliverable", h.manifest() | {"files": [without(FILE, k)]}) for k in FILE),
    *((QA, without(h.review(1, kind, SPEC), field)) for kind in (
        "curriculum_alignment_qa", "specification_qa", "final_file_qa", "release_acceptance_qa")
      for field in ("target_record_version", "target_content_hash")),
    (QA, h.review(1, "final_file_qa", SPEC, reviewed_stage="unknown")),
    (QA, h.review(1, "unknown_qa", SPEC)), (QA, without(UFLI, "ufli_deviations")),
    *((QA, UFLI | {"ufli_deviations": [without(h.deviation(), k)]}) for k in h.deviation()),
    *((QA, UFLI | {"ufli_deviations": [h.deviation(**bad)]}) for bad in (
        {"category": "x"}, {"severity": "S9"}, {"owner_approval_status": "approved"},
        {"reviewer_disposition": "x"}, {"extra": "x"})),
    *((QA, h.review(1, "specification_qa", SPEC, "fail", defects=[without(DEFECT, k)])) for k in DEFECT),
    (QA, without(h.review(1, "specification_qa", SPEC, "blocked"), "blocked_reason")),
    ("task", h.task(reviewer="agent-nobody")), ("task", h.task(input_refs=["09/Path.json"])),
    ("task", h.task(due_date="soon")),
    ("agent-handoff", h.handoff("agent-nobody", h.DIRECTOR)),
    *(("agent-handoff", h.handoff(h.ARCHITECT, h.DIRECTOR, bound_refs=[without(BOUND, k)])) for k in BOUND),
    *(("decision", h.decision(bound_refs=[without(BOUND, k)])) for k in BOUND),
    ("deliverable", h.package(bound_refs=[without(BOUND, "content_hash")])),
]


@pytest.mark.parametrize("schema,record", GOOD)
def test_new_fields_are_accepted(schema, record):
    CHECK(record, schema)


@pytest.mark.parametrize("schema,record", BAD)
def test_incomplete_or_unknown_values_are_refused(schema, record):
    with pytest.raises(SchemaValidationError):
        CHECK(record, schema)
