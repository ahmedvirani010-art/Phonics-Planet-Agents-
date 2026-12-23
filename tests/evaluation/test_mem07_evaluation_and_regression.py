"""MEM-07 evaluation suite determinism, baseline regression, and reporting tests."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from core.exceptions import ApprovalError
from services.approval_service import sign_approval
from services.memory_audit import AppendOnlyMemoryAuditLogger
from services.memory_evaluation_suite import (
    build_synthetic_corpus,
    compare_against_baseline,
    load_evaluation_dataset,
    render_evaluation_report_md,
    run_evaluation_suite,
    verify_baseline_approval,
)
from tests.fixtures.records import LEVEL_3

SIGNING_KEY = "test-owner-approval-key-0123456789abcdef"


@pytest.fixture(autouse=True)
def _owner_signing_key(monkeypatch):
    monkeypatch.setenv("PP_OWNER_APPROVAL_KEY", SIGNING_KEY)


DATASET_PATH = Path("tests/evaluation/datasets/memory_eval_v1.json")
BASELINE_PATH = Path("tests/evaluation/baselines/memory_eval_baseline_v1.json")


def _make_baseline_apr(
    *,
    dataset_hash: str,
    baseline_hash: str,
    approved_by: str = "owner",
    status: str = "approved",
    scope: str = "evaluation_baseline_update",
    expires_delta: timedelta = timedelta(hours=2),
    candidate_report_hash: str | None = None,
) -> dict:
    now = datetime.now(UTC)
    binding = {"dataset_hash": dataset_hash, "baseline_hash": baseline_hash}
    if candidate_report_hash is not None:
        binding["candidate_report_hash"] = candidate_report_hash
    record = {
        "id": "APR-000701",
        "schema_version": "1.2.0",
        "title": "Approve MEM-07 baseline update",
        "status": status,
        "created_at": now.isoformat().replace("+00:00", "Z"),
        "updated_at": now.isoformat().replace("+00:00", "Z"),
        "created_by": approved_by,
        "owner": "owner",
        "approval_status": "approved" if status == "approved" else "pending",
        "related_records": [],
        "evidence_refs": [],
        "record_version": 1,
        "scope": scope,
        **LEVEL_3,
        "target_record_id": "EVR-MEMORY-EVAL-V1",
        "target_record_version": 1,
        "approved_by": approved_by,
        "expires_at": (now + expires_delta).isoformat().replace("+00:00", "Z"),
        "binding_metadata": binding,
    }
    record["signature"] = sign_approval(record, SIGNING_KEY)
    return record


def test_golden_dataset_valid_and_reproducible_zero_regression():
    dataset, dataset_hash = load_evaluation_dataset(DATASET_PATH)
    assert dataset["owner_reviewed"] is False
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    _, h1, a1 = build_synthetic_corpus(dataset)
    r1 = run_evaluation_suite(h1, a1, dataset, dataset_hash, baseline_report=baseline)
    _, h2, a2 = build_synthetic_corpus(dataset)
    r2 = run_evaluation_suite(h2, a2, dataset, dataset_hash, baseline_report=baseline)

    assert r1["all_gates_passed"] is True
    assert r2["all_gates_passed"] is True
    assert r1["dataset_owner_reviewed"] is False
    assert r1["report_hash"] == r2["report_hash"]
    assert r1["baseline_comparison"]["passed"] is True
    assert r1["baseline_comparison"]["regressions"] == []

    md = render_evaluation_report_md(r1)
    assert "PASS" in md
    assert "## Limitations" in md


def test_temporal_first_id_regression_is_caught_by_baseline_comparator():
    _, dataset_hash = load_evaluation_dataset(DATASET_PATH)
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    degraded = copy.deepcopy(baseline)

    # Simulate candidate retriever wrongly returning KB-000004 (policy v1) on current as_of 2026-06-10
    for row in degraded["case_results"]:
        if row["case_id"] == "temporal-policy-curr":
            row["actual_first_id"] = "KB-000004"
            row["first_id_matched"] = False
            row["passed"] = False
            row["failure_reasons"] = ["first_id_mismatch:expected=KB-000005,actual=KB-000004"]
    degraded["report_hash"] = "a" * 64

    diff = compare_against_baseline(degraded, baseline)
    assert diff.passed is False
    assert len(diff.regressions) >= 1
    assert any(
        r["key"][0] == "temporal-policy-curr" and r["key"][2] == "2026-06-10T00:00:00Z"
        for r in diff.regressions
    )

    # Non-owner approval cannot override regressions
    non_owner_apr = _make_baseline_apr(
        dataset_hash=dataset_hash,
        baseline_hash=baseline["report_hash"],
        candidate_report_hash=degraded["report_hash"],
        approved_by="agent-chief-of-staff",
    )
    assert (
        compare_against_baseline(
            degraded, baseline, baseline_approval_record=non_owner_apr, dataset_hash=dataset_hash
        ).passed
        is False
    )

    # Approval missing candidate_report_hash cannot override regressions
    missing_cand_apr = _make_baseline_apr(
        dataset_hash=dataset_hash,
        baseline_hash=baseline["report_hash"],
    )
    assert (
        compare_against_baseline(
            degraded, baseline, baseline_approval_record=missing_cand_apr, dataset_hash=dataset_hash
        ).passed
        is False
    )

    # Approval bound to a different candidate_report_hash cannot be reused
    other_cand_apr = _make_baseline_apr(
        dataset_hash=dataset_hash,
        baseline_hash=baseline["report_hash"],
        candidate_report_hash="b" * 64,
    )
    assert (
        compare_against_baseline(
            degraded, baseline, baseline_approval_record=other_cand_apr, dataset_hash=dataset_hash
        ).passed
        is False
    )

    # Verifiable owner APR-* bound to (dataset_hash, baseline_hash, candidate_report_hash) succeeds
    owner_apr = _make_baseline_apr(
        dataset_hash=dataset_hash,
        baseline_hash=baseline["report_hash"],
        candidate_report_hash=degraded["report_hash"],
    )
    approved = compare_against_baseline(
        degraded, baseline, baseline_approval_record=owner_apr, dataset_hash=dataset_hash
    )
    assert approved.passed is True
    assert approved.approved_change_ref == "APR-000701"

    # Reusing that same approval against a different candidate report is rejected
    degraded_v2 = copy.deepcopy(degraded)
    degraded_v2["report_hash"] = "c" * 64
    reused = compare_against_baseline(
        degraded_v2, baseline, baseline_approval_record=owner_apr, dataset_hash=dataset_hash
    )
    assert reused.passed is False
    assert reused.approved_change_ref is None


def test_verify_baseline_approval_rejects_mismatched_hashes_and_expired():
    audit = AppendOnlyMemoryAuditLogger()
    ds_hash = "1" * 64
    base_hash = "2" * 64
    cand_hash = "3" * 64
    other_cand_hash = "4" * 64

    with pytest.raises(ApprovalError, match="approved by 'owner'"):
        verify_baseline_approval(
            _make_baseline_apr(
                dataset_hash=ds_hash,
                baseline_hash=base_hash,
                candidate_report_hash=cand_hash,
                approved_by="agent-chief-of-staff",
            ),
            dataset_id="memory_eval_v1",
            dataset_hash=ds_hash,
            baseline_hash=base_hash,
            candidate_report_hash=cand_hash,
            audit_logger=audit,
        )

    with pytest.raises(ApprovalError, match="dataset_hash"):
        verify_baseline_approval(
            _make_baseline_apr(
                dataset_hash="0" * 64,
                baseline_hash=base_hash,
                candidate_report_hash=cand_hash,
            ),
            dataset_id="memory_eval_v1",
            dataset_hash=ds_hash,
            baseline_hash=base_hash,
            candidate_report_hash=cand_hash,
            audit_logger=audit,
        )

    with pytest.raises(ApprovalError, match="baseline_hash"):
        verify_baseline_approval(
            _make_baseline_apr(
                dataset_hash=ds_hash,
                baseline_hash="9" * 64,
                candidate_report_hash=cand_hash,
            ),
            dataset_id="memory_eval_v1",
            dataset_hash=ds_hash,
            baseline_hash=base_hash,
            candidate_report_hash=cand_hash,
            audit_logger=audit,
        )

    # Missing candidate_report_hash in approval metadata MUST fail closed
    with pytest.raises(ApprovalError, match="candidate_report_hash"):
        verify_baseline_approval(
            _make_baseline_apr(dataset_hash=ds_hash, baseline_hash=base_hash),
            dataset_id="memory_eval_v1",
            dataset_hash=ds_hash,
            baseline_hash=base_hash,
            candidate_report_hash=cand_hash,
            audit_logger=audit,
        )

    # Empty candidate_report_hash argument MUST fail closed
    with pytest.raises(ApprovalError, match="non-empty 'candidate_report_hash'"):
        verify_baseline_approval(
            _make_baseline_apr(
                dataset_hash=ds_hash,
                baseline_hash=base_hash,
                candidate_report_hash=cand_hash,
            ),
            dataset_id="memory_eval_v1",
            dataset_hash=ds_hash,
            baseline_hash=base_hash,
            candidate_report_hash="",
            audit_logger=audit,
        )

    # Mismatched candidate_report_hash MUST fail closed
    with pytest.raises(ApprovalError, match="candidate_report_hash"):
        verify_baseline_approval(
            _make_baseline_apr(
                dataset_hash=ds_hash,
                baseline_hash=base_hash,
                candidate_report_hash=other_cand_hash,
            ),
            dataset_id="memory_eval_v1",
            dataset_hash=ds_hash,
            baseline_hash=base_hash,
            candidate_report_hash=cand_hash,
            audit_logger=audit,
        )

    with pytest.raises(ApprovalError, match="expired"):
        verify_baseline_approval(
            _make_baseline_apr(
                dataset_hash=ds_hash,
                baseline_hash=base_hash,
                candidate_report_hash=cand_hash,
                expires_delta=timedelta(hours=-1),
            ),
            dataset_id="memory_eval_v1",
            dataset_hash=ds_hash,
            baseline_hash=base_hash,
            candidate_report_hash=cand_hash,
            audit_logger=audit,
        )

    valid_apr = _make_baseline_apr(
        dataset_hash=ds_hash,
        baseline_hash=base_hash,
        candidate_report_hash=cand_hash,
    )
    meta = verify_baseline_approval(
        valid_apr,
        dataset_id="memory_eval_v1",
        dataset_hash=ds_hash,
        baseline_hash=base_hash,
        candidate_report_hash=cand_hash,
        audit_logger=audit,
    )
    assert meta["approval_id"] == "APR-000701"
    assert meta["candidate_report_hash"] == cand_hash

    # Reusing the same approval against a different candidate report hash MUST fail closed
    with pytest.raises(ApprovalError, match="candidate_report_hash"):
        verify_baseline_approval(
            valid_apr,
            dataset_id="memory_eval_v1",
            dataset_hash=ds_hash,
            baseline_hash=base_hash,
            candidate_report_hash=other_cand_hash,
            audit_logger=audit,
        )

    assert any(e.reason_code == "BASELINE_APPROVAL_INVALID" for e in audit.list_events())
    assert any(e.reason_code == "BASELINE_APPROVAL_VERIFIED" for e in audit.list_events())


def test_cli_update_baseline_requires_verifiable_approval_file(tmp_path: Path):
    dataset, dataset_hash = load_evaluation_dataset(DATASET_PATH)
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    _, hybrid, auth = build_synthetic_corpus(dataset)
    expected_candidate_hash = run_evaluation_suite(hybrid, auth, dataset, dataset_hash)["report_hash"]

    tmp_baseline = tmp_path / "baseline.json"
    tmp_baseline.write_text(json.dumps(baseline), encoding="utf-8")

    # Missing --approval-file fails closed with exit code 2
    res_missing = subprocess.run(
        [
            sys.executable,
            "scripts/evaluation/run_memory_eval.py",
            "--dataset",
            str(DATASET_PATH),
            "--baseline",
            str(tmp_baseline),
            "--update-baseline",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_missing.returncode == 2
    assert "verifiable owner APR-*" in res_missing.stderr

    # Approval missing candidate_report_hash fails closed with exit code 2
    missing_cand_file = tmp_path / "apr_missing_cand.json"
    missing_cand_file.write_text(
        json.dumps(
            _make_baseline_apr(
                dataset_hash=dataset_hash,
                baseline_hash=baseline["report_hash"],
            )
        ),
        encoding="utf-8",
    )
    res_missing_cand = subprocess.run(
        [
            sys.executable,
            "scripts/evaluation/run_memory_eval.py",
            "--dataset",
            str(DATASET_PATH),
            "--baseline",
            str(tmp_baseline),
            "--update-baseline",
            "--approval-file",
            str(missing_cand_file),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_missing_cand.returncode == 2
    assert "candidate_report_hash" in res_missing_cand.stderr

    # Approval with mismatched candidate_report_hash fails closed with exit code 2
    mismatch_cand_file = tmp_path / "apr_mismatch_cand.json"
    mismatch_cand_file.write_text(
        json.dumps(
            _make_baseline_apr(
                dataset_hash=dataset_hash,
                baseline_hash=baseline["report_hash"],
                candidate_report_hash="f" * 64,
            )
        ),
        encoding="utf-8",
    )
    res_mismatch = subprocess.run(
        [
            sys.executable,
            "scripts/evaluation/run_memory_eval.py",
            "--dataset",
            str(DATASET_PATH),
            "--baseline",
            str(tmp_baseline),
            "--update-baseline",
            "--approval-file",
            str(mismatch_cand_file),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_mismatch.returncode == 2
    assert "candidate_report_hash" in res_mismatch.stderr

    # Valid owner APR-* file with matching dataset, baseline, and candidate hashes succeeds
    apr_file = tmp_path / "apr.json"
    apr_file.write_text(
        json.dumps(
            _make_baseline_apr(
                dataset_hash=dataset_hash,
                baseline_hash=baseline["report_hash"],
                candidate_report_hash=expected_candidate_hash,
            )
        ),
        encoding="utf-8",
    )
    audit_out = tmp_path / "audit.json"
    res_ok = subprocess.run(
        [
            sys.executable,
            "scripts/evaluation/run_memory_eval.py",
            "--dataset",
            str(DATASET_PATH),
            "--baseline",
            str(tmp_baseline),
            "--update-baseline",
            "--approval-file",
            str(apr_file),
            "--audit-log-out",
            str(audit_out),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_ok.returncode == 0, res_ok.stderr
    assert audit_out.is_file()
    updated = json.loads(tmp_baseline.read_text(encoding="utf-8"))
    assert updated["baseline_approval"]["approval_id"] == "APR-000701"
    assert updated["baseline_approval"]["candidate_report_hash"] == expected_candidate_hash




@pytest.mark.parametrize("attack", ["unsigned", "edited", "wrong_key", "no_key"])
def test_baseline_approval_requires_owner_signature(attack, monkeypatch):
    apr = _make_baseline_apr(
        dataset_hash="a" * 64, baseline_hash="b" * 64, candidate_report_hash="c" * 64
    )
    if attack == "unsigned":
        del apr["signature"]
    elif attack == "edited":
        apr["title"] = "Edited after signing"
    elif attack == "wrong_key":
        apr["signature"] = sign_approval(apr, "not-the-owner-key-0123456789abcdefgh")
    else:
        monkeypatch.delenv("PP_OWNER_APPROVAL_KEY")
    with pytest.raises(ApprovalError, match="signature|PP_OWNER_APPROVAL_KEY"):
        verify_baseline_approval(
            apr,
            dataset_id="memory_eval_v1",
            dataset_hash="a" * 64,
            baseline_hash="b" * 64,
            candidate_report_hash="c" * 64,
        )
