"""CLI runner for MEM-07 synthetic memory retrieval evaluation & regression gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.exceptions import ApprovalError
from services.memory_audit import AppendOnlyMemoryAuditLogger
from services.memory_evaluation_suite import (
    build_synthetic_corpus,
    load_evaluation_dataset,
    render_evaluation_report_md,
    run_evaluation_suite,
    verify_baseline_approval,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run MEM-07 memory evaluation suite.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("tests/evaluation/datasets/memory_eval_v1.json"),
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=Path("tests/evaluation/baselines/memory_eval_baseline_v1.json"),
    )
    parser.add_argument("--report-out", type=Path, default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--failure-dir", type=Path, default=None)
    parser.add_argument("--update-baseline", action="store_true")
    parser.add_argument(
        "--approval-file",
        type=Path,
        default=None,
        help="Path to owner-signed APR-* JSON record with scope='evaluation_baseline_update'.",
    )
    parser.add_argument(
        "--audit-log-out",
        type=Path,
        default=None,
        help="Optional path to append JSON audit events for baseline governance decisions.",
    )
    args = parser.parse_args()

    dataset, dataset_hash = load_evaluation_dataset(args.dataset)
    _, hybrid, auth = build_synthetic_corpus(dataset)
    audit_logger = AppendOnlyMemoryAuditLogger()

    baseline = None
    existing_baseline_hash = "initial"
    if args.baseline.is_file():
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        existing_baseline_hash = str(baseline.get("report_hash") or "missing")

    approval_record = None
    if args.approval_file is not None:
        if not args.approval_file.is_file():
            print(f"ERROR: Approval file not found: {args.approval_file}", file=sys.stderr)
            return 2
        approval_record = json.loads(args.approval_file.read_text(encoding="utf-8"))

    report = run_evaluation_suite(
        hybrid,
        auth,
        dataset,
        dataset_hash,
        baseline_report=None if args.update_baseline else baseline,
        baseline_approval_record=approval_record,
        audit_logger=audit_logger,
    )

    if args.update_baseline:
        if approval_record is None:
            print(
                "ERROR: Refusing to update baseline without a verifiable owner APR-* record "
                "(--approval-file <path>) with scope='evaluation_baseline_update'.",
                file=sys.stderr,
            )
            return 2
        try:
            verified_meta = verify_baseline_approval(
                approval_record,
                dataset_id=str(dataset["dataset_id"]),
                dataset_hash=dataset_hash,
                baseline_hash=existing_baseline_hash,
                candidate_report_hash=report["report_hash"],
                audit_logger=audit_logger,
            )
        except ApprovalError as exc:
            print(f"ERROR: Baseline approval verification failed: {exc}", file=sys.stderr)
            return 2
        report["baseline_approval"] = verified_meta
        args.baseline.parent.mkdir(parents=True, exist_ok=True)
        args.baseline.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Updated baseline at {args.baseline} (approval={verified_meta['approval_id']})")

    if args.audit_log_out:
        audit_events = audit_logger.list_events()
        if audit_events:
            args.audit_log_out.parent.mkdir(parents=True, exist_ok=True)
            events_payload = [
                {
                    "event_id": e.event_id,
                    "actor_id": e.actor_id,
                    "operation": e.operation,
                    "resource_type": e.resource_type,
                    "resource_id": e.resource_id,
                    "result": e.result,
                    "reason_code": e.reason_code,
                    "source_reference": e.source_reference,
                    "decision": e.decision,
                    "approval_id": e.approval_id,
                    "timestamp": e.timestamp,
                }
                for e in audit_events
            ]
            args.audit_log_out.write_text(
                json.dumps(events_payload, indent=2) + "\n", encoding="utf-8"
            )

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if args.failure_dir and report["failures"]:
        args.failure_dir.mkdir(parents=True, exist_ok=True)
        for failure in report["failures"]:
            fname = f"{failure['case_id']}-{failure['role']}.json".replace("/", "_")
            (args.failure_dir / fname).write_text(
                json.dumps(failure, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )

    md = render_evaluation_report_md(report)
    if args.report_out:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(md, encoding="utf-8")
    else:
        print(md)

    print(
        f"MEM-07 status={'PASS' if report['all_gates_passed'] else 'FAIL'} "
        f"passed={report['metrics']['passed_cases']}/{report['metrics']['total_cases']} "
        f"owner_reviewed={report['dataset_owner_reviewed']} "
        f"hash={report['report_hash'][:16]}"
    )
    return 0 if report["all_gates_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
