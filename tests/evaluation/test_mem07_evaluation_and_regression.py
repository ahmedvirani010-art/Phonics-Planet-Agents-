"""MEM-07 evaluation suite determinism, baseline regression, and reporting tests."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from services.memory_evaluation_suite import (
    build_synthetic_corpus,
    compare_against_baseline,
    load_evaluation_dataset,
    render_evaluation_report_md,
    run_evaluation_suite,
)

DATASET_PATH = Path("tests/evaluation/datasets/memory_eval_v1.json")
BASELINE_PATH = Path("tests/evaluation/baselines/memory_eval_baseline_v1.json")


def test_golden_dataset_valid_and_reproducible_zero_regression():
    dataset, dataset_hash = load_evaluation_dataset(DATASET_PATH)
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    _, h1, a1 = build_synthetic_corpus(dataset)
    r1 = run_evaluation_suite(h1, a1, dataset, dataset_hash, baseline_report=baseline)
    _, h2, a2 = build_synthetic_corpus(dataset)
    r2 = run_evaluation_suite(h2, a2, dataset, dataset_hash, baseline_report=baseline)

    assert r1["all_gates_passed"] is True
    assert r2["all_gates_passed"] is True
    assert r1["report_hash"] == r2["report_hash"]
    assert r1["baseline_comparison"]["passed"] is True
    assert r1["baseline_comparison"]["regressions"] == []

    md = render_evaluation_report_md(r1)
    assert "PASS" in md
    assert "## Limitations" in md


def test_temporal_first_id_regression_is_caught_by_baseline_comparator():
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    degraded = copy.deepcopy(baseline)

    # Simulate candidate retriever wrongly returning KB-000004 (policy v1) on current as_of 2026-06-10
    for row in degraded["case_results"]:
        if row["case_id"] == "temporal-policy-curr":
            row["actual_first_id"] = "KB-000004"
            row["first_id_matched"] = False
            row["passed"] = False
            row["failure_reasons"] = ["first_id_mismatch:expected=KB-000005,actual=KB-000004"]

    diff = compare_against_baseline(degraded, baseline)
    assert diff.passed is False
    assert len(diff.regressions) >= 1
    assert any(
        r["key"][0] == "temporal-policy-curr" and r["key"][2] == "2026-06-10T00:00:00Z"
        for r in diff.regressions
    )

    # Approved change ref explicitly allows intentional gold-label changes
    approved = compare_against_baseline(degraded, baseline, approved_change_ref="DEC-000099")
    assert approved.passed is True
