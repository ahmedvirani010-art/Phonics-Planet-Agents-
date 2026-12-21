"""CLI runner for MEM-07 synthetic memory retrieval evaluation & regression gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from services.memory_evaluation_suite import (
    build_synthetic_corpus,
    load_evaluation_dataset,
    render_evaluation_report_md,
    run_evaluation_suite,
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
    parser.add_argument("--approved-change-ref", default=None)
    parser.add_argument("--approved-by", default=None)
    args = parser.parse_args()

    dataset, dataset_hash = load_evaluation_dataset(args.dataset)
    _, hybrid, auth = build_synthetic_corpus(dataset)

    baseline = None
    if args.baseline.is_file() and not args.update_baseline:
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))

    report = run_evaluation_suite(
        hybrid,
        auth,
        dataset,
        dataset_hash,
        baseline_report=baseline,
        approved_change_ref=args.approved_change_ref,
    )

    if args.update_baseline:
        if args.baseline.is_file() and (
            not args.approved_change_ref or args.approved_by != "owner"
        ):
            print(
                "ERROR: Refusing to overwrite existing baseline without both "
                "--approved-change-ref DEC-XXXXXX and --approved-by owner.",
                file=sys.stderr,
            )
            return 2
        args.baseline.parent.mkdir(parents=True, exist_ok=True)
        args.baseline.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Updated baseline at {args.baseline}")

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
        f"hash={report['report_hash'][:16]}"
    )
    return 0 if report["all_gates_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
