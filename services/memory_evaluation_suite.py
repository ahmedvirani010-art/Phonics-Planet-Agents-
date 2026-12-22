"""Reproducible memory retrieval evaluation, hard-gate, and regression suite (MEM-07).

Completely self-contained and operates purely over synthetic golden datasets loaded
into isolated InMemoryTestDriveTransport instances (zero live Drive access).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
import statistics
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_service import MemoryService, RetrievalRequest
from services.retrieval_semantic import LocalTfIdfSemanticRetriever
from services.retrieval_service import HybridRetrievalService
from services.validation_service import ValidationService


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _canonical_hash(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def compute_report_hash(report: dict[str, Any]) -> str:
    """Hash the deterministic part of an evaluation report (latency excluded)."""
    return _canonical_hash(
        {
            "dataset_id": report["dataset_id"],
            "dataset_hash": report["dataset_hash"],
            "metrics": {
                k: v
                for k, v in report["metrics"].items()
                if k not in {"median_latency_ms", "p95_latency_ms"}
            },
            "gate_results": report["gate_results"],
            "case_results": report["case_results"],
            "dataset_owner_reviewed": bool(report.get("dataset_owner_reviewed", False)),
        }
    )


def case_composite_key(case: dict[str, Any]) -> tuple[str, str, str, str]:
    """Composite key preserving scope so distinct (role, as_of, valid_at) never cross-pair."""
    return (
        str(case["case_id"]),
        str(case["role"]),
        str(case.get("as_of") or ""),
        str(case.get("valid_at") or ""),
    )


def load_evaluation_dataset(
    path: Path, *, validator: ValidationService | None = None
) -> tuple[dict[str, Any], str]:
    """Load, schema-validate, and hash a synthetic MEM-07 golden dataset."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    val = validator or ValidationService()
    val.validate_record(raw, "evaluation-dataset")
    if raw.get("synthetic_only") is not True:
        raise ValueError("MEM-07 dataset must declare synthetic_only=true")

    seen: set[tuple[str, str, str, str]] = set()
    for case in raw["cases"]:
        key = case_composite_key(case)
        if key in seen:
            raise ValueError(f"Duplicate composite evaluation case key: {key}")
        seen.add(key)

    return raw, _canonical_hash(raw)


def build_synthetic_corpus(
    dataset: dict[str, Any],
) -> tuple[MemoryService, HybridRetrievalService, ActorAuthenticator]:
    """Seed an isolated in-memory Drive transport purely from the synthetic dataset corpus."""
    corpus = dataset.get("corpus", {})
    files: dict[str, dict[str, Any]] = dict(corpus.get("files", {}))
    transport = InMemoryTestDriveTransport(initial_files=files)
    auth = ActorAuthenticator(secret=b"mem07-synthetic-eval-signing-secret-32c!")
    mem = MemoryService(transport, authenticator=auth)

    # Seed optional graph entities / relationships declared in the synthetic corpus
    cos = auth.issue("agent-chief-of-staff")
    for ent in corpus.get("entities", []):
        mem.graph.create_entity(dict(ent), actor=cos)
    for rel in corpus.get("relationships", []):
        mem.graph.create_relationship(dict(rel), actor=cos)

    # Build local zero-dependency TF-IDF semantic index from corpus files
    sem_docs: list[dict[str, Any]] = []
    for fpath, payload in files.items():
        if fpath.startswith(("02 - Shared Business Knowledge/", "05 - Decisions and Approvals/")):
            rid = str(payload.get("id", ""))
            text = " ".join(
                str(payload.get(k, ""))
                for k in ("title", "statement", "summary", "decision")
                if payload.get(k)
            ).strip()
            if rid and text:
                sem_docs.append({"record_id": rid, "text": text})
    semantic = LocalTfIdfSemanticRetriever(sem_docs) if sem_docs else None
    hybrid = HybridRetrievalService(mem, semantic_retriever=semantic)
    return mem, hybrid, auth


def _ndcg_at_k(retrieved: list[str], expected: set[str], k: int = 10) -> float:
    if not expected:
        return 1.0
    dcg = sum(1.0 / math.log2(idx + 1) for idx, rid in enumerate(retrieved[:k], start=1) if rid in expected)
    ideal = sum(1.0 / math.log2(idx + 1) for idx in range(1, min(len(expected), k) + 1))
    return dcg / ideal if ideal > 0 else 0.0


@dataclass(frozen=True)
class BaselineDiff:
    passed: bool
    regressions: list[dict[str, Any]]
    metric_deltas: dict[str, float]
    approved_change_ref: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "regressions": self.regressions,
            "metric_deltas": self.metric_deltas,
            "approved_change_ref": self.approved_change_ref,
        }


OWNER_APPROVAL_KEY_ENV = "PP_OWNER_APPROVAL_KEY"


def sign_approval(record: dict[str, Any], key: str) -> str:
    """HMAC-SHA256 over every approval field except the signature itself."""
    if len(key) < 32:
        raise ValueError(f"{OWNER_APPROVAL_KEY_ENV} must be at least 32 characters")
    body = {k: v for k, v in record.items() if k != "signature"}
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hmac.new(key.encode("utf-8"), encoded, hashlib.sha256).hexdigest()


def _require_owner_signature(record: dict[str, Any]) -> None:
    from core.exceptions import ApprovalError

    key = os.environ.get(OWNER_APPROVAL_KEY_ENV, "")
    if len(key) < 32:
        raise ApprovalError(
            f"Cannot verify approval: {OWNER_APPROVAL_KEY_ENV} is unset or too short"
        )
    signature = record.get("signature")
    if not isinstance(signature, str) or not hmac.compare_digest(
        signature.encode("utf-8"), sign_approval(record, key).encode("utf-8")
    ):
        raise ApprovalError(f"Approval {record.get('id')} has a missing or invalid signature")


def verify_baseline_approval(
    approval_record: dict[str, Any] | None,
    *,
    dataset_id: str,
    dataset_hash: str,
    baseline_hash: str,
    candidate_report_hash: str,
    approval_service: Any = None,
    audit_logger: Any = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Verify an owner-signed APR-* record bound to (dataset_hash, baseline_hash, candidate_report_hash)."""
    from core.exceptions import ApprovalError
    from services.approval_service import ApprovalService

    clean_candidate_hash = (
        candidate_report_hash.strip() if isinstance(candidate_report_hash, str) else ""
    )
    if not clean_candidate_hash:
        if audit_logger is not None:
            audit_logger.log_event(
                actor_id=str((approval_record or {}).get("approved_by") or "unknown"),
                operation="evaluation_baseline_update",
                resource_type="evaluation_baseline",
                resource_id=dataset_id,
                classification="internal",
                result="denied",
                reason_code="BASELINE_APPROVAL_INVALID",
                source_reference=(
                    f"dataset={dataset_hash[:12]}:baseline={baseline_hash[:12]}:candidate=missing"
                ),
                decision="denied",
            )
        raise ApprovalError(
            "Baseline approval verification requires a non-empty 'candidate_report_hash'."
        )

    service = approval_service or ApprovalService()
    expected_binding = {
        "dataset_hash": dataset_hash,
        "baseline_hash": baseline_hash,
        "candidate_report_hash": clean_candidate_hash,
    }
    try:
        verified = service.verify_approval(
            approval_record,
            required_scope="evaluation_baseline_update",
            required_authority="owner",
            required_binding=expected_binding,
            now=now,
        )
        _require_owner_signature(verified)
        bm = verified.get("binding_metadata") or {}
        bound_candidate = bm.get("candidate_report_hash")
        if not isinstance(bound_candidate, str) or bound_candidate != clean_candidate_hash:
            raise ApprovalError(
                f"Approval {verified.get('id')} binding mismatch for 'candidate_report_hash': "
                f"expected '{clean_candidate_hash}', got '{bound_candidate}'"
            )
    except ApprovalError:
        if audit_logger is not None:
            audit_logger.log_event(
                actor_id=str((approval_record or {}).get("approved_by") or "unknown"),
                operation="evaluation_baseline_update",
                resource_type="evaluation_baseline",
                resource_id=dataset_id,
                classification="internal",
                result="denied",
                reason_code="BASELINE_APPROVAL_INVALID",
                source_reference=(
                    f"dataset={dataset_hash[:12]}:baseline={baseline_hash[:12]}"
                    f":candidate={clean_candidate_hash[:12]}"
                ),
                decision="denied",
            )
        raise

    if audit_logger is not None:
        audit_logger.log_event(
            actor_id=str(verified["approved_by"]),
            operation="evaluation_baseline_update",
            resource_type="evaluation_baseline",
            resource_id=dataset_id,
            classification="internal",
            result="allowed",
            reason_code="BASELINE_APPROVAL_VERIFIED",
            source_reference=(
                f"dataset={dataset_hash[:12]}:baseline={baseline_hash[:12]}"
                f":candidate={clean_candidate_hash[:12]}"
            ),
            decision="approved",
            approval_id=str(verified["id"]),
        )
    return {
        "approval_id": str(verified["id"]),
        "approved_by": str(verified["approved_by"]),
        "scope": str(verified["scope"]),
        "dataset_id": dataset_id,
        "dataset_hash": dataset_hash,
        "baseline_hash": baseline_hash,
        "candidate_report_hash": clean_candidate_hash,
        "expires_at": verified.get("expires_at"),
    }


def compare_against_baseline(
    current_report: dict[str, Any],
    baseline_report: dict[str, Any],
    *,
    metric_tolerance: float = 0.01,
    baseline_approval_record: dict[str, Any] | None = None,
    dataset_hash: str | None = None,
    approval_service: Any = None,
    audit_logger: Any = None,
) -> BaselineDiff:
    """Compare current run against baseline using strict composite (case_id, role, as_of, valid_at) pairing."""
    base_by_key = {
        (
            str(c["case_id"]),
            str(c["role"]),
            str(c.get("as_of") or ""),
            str(c.get("valid_at") or ""),
        ): c
        for c in baseline_report.get("case_results", [])
    }
    regressions: list[dict[str, Any]] = []
    cur_ds_hash = current_report.get("dataset_hash") or dataset_hash
    base_ds_hash = baseline_report.get("dataset_hash")
    if cur_ds_hash and base_ds_hash and cur_ds_hash != base_ds_hash:
        regressions.append(
            {
                "type": "dataset_hash_mismatch",
                "baseline_dataset_hash": base_ds_hash,
                "candidate_dataset_hash": cur_ds_hash,
            }
        )

    cur_keys: set[tuple[str, str, str, str]] = set()
    for cur in current_report.get("case_results", []):
        key = (
            str(cur["case_id"]),
            str(cur["role"]),
            str(cur.get("as_of") or ""),
            str(cur.get("valid_at") or ""),
        )
        cur_keys.add(key)
        base = base_by_key.get(key)
        if base is None:
            continue
        if base.get("passed") and not cur.get("passed"):
            regressions.append(
                {
                    "type": "case_status_regression",
                    "key": list(key),
                    "baseline_first_id": base.get("actual_first_id"),
                    "candidate_first_id": cur.get("actual_first_id"),
                    "failure_reasons": cur.get("failure_reasons", []),
                }
            )
        elif base.get("first_id_matched") and not cur.get("first_id_matched"):
            regressions.append(
                {
                    "type": "first_id_regression",
                    "key": list(key),
                    "expected_first_id": cur.get("expected_first_id"),
                    "baseline_first_id": base.get("actual_first_id"),
                    "candidate_first_id": cur.get("actual_first_id"),
                }
            )

    for missing_key in sorted(set(base_by_key.keys()) - cur_keys):
        regressions.append(
            {
                "type": "missing_baseline_case",
                "key": list(missing_key),
                "baseline_first_id": base_by_key[missing_key].get("actual_first_id"),
            }
        )

    higher_is_better = (
        "precision_at_5",
        "recall_at_10",
        "mrr",
        "ndcg_at_10",
        "first_id_match_rate",
        "abstention_accuracy",
        "temporal_accuracy",
        "provenance_completeness",
        "conflict_detection_accuracy",
        "context_size_compliance",
    )
    deltas: dict[str, float] = {}
    cur_m = current_report.get("metrics", {})
    base_m = baseline_report.get("metrics", {})
    for name in higher_is_better:
        if name in cur_m and name in base_m:
            delta = round(float(cur_m[name]) - float(base_m[name]), 4)
            deltas[name] = delta
            if delta < -metric_tolerance:
                regressions.append(
                    {
                        "type": "metric_regression",
                        "metric": name,
                        "baseline": base_m[name],
                        "candidate": cur_m[name],
                        "delta": delta,
                    }
                )

    verified_ref: str | None = None
    if baseline_approval_record is not None:
        from core.exceptions import ApprovalError

        effective_ds_hash = dataset_hash or str(
            current_report.get("dataset_hash") or baseline_report.get("dataset_hash") or ""
        )
        effective_base_hash = str(baseline_report.get("report_hash") or "")
        effective_candidate_hash = str(current_report.get("report_hash") or "").strip()
        effective_ds_id = str(
            current_report.get("dataset_id") or baseline_report.get("dataset_id") or "unknown"
        )
        try:
            verified_meta = verify_baseline_approval(
                baseline_approval_record,
                dataset_id=effective_ds_id,
                dataset_hash=effective_ds_hash,
                baseline_hash=effective_base_hash,
                candidate_report_hash=effective_candidate_hash,
                approval_service=approval_service,
                audit_logger=audit_logger,
            )
            verified_ref = verified_meta["approval_id"]
        except ApprovalError:
            verified_ref = None

    passed = (len(regressions) == 0) or (verified_ref is not None)
    return BaselineDiff(
        passed=passed,
        regressions=regressions,
        metric_deltas=deltas,
        approved_change_ref=verified_ref,
    )


def run_evaluation_suite(
    hybrid: HybridRetrievalService,
    auth: ActorAuthenticator,
    dataset: dict[str, Any],
    dataset_hash: str,
    *,
    git_commit: str = "local",
    baseline_report: dict[str, Any] | None = None,
    baseline_approval_record: dict[str, Any] | None = None,
    approval_service: Any = None,
    audit_logger: Any = None,
    validator: ValidationService | None = None,
) -> dict[str, Any]:
    """Execute all golden dataset cases, evaluate hard gates, and produce a validated report."""
    from services.retrieval_filters import resolve_profile

    p5_scores: list[float] = []
    r10_scores: list[float] = []
    mrr_scores: list[float] = []
    ndcg_scores: list[float] = []
    latencies: list[float] = []
    token_ratios: list[float] = []

    unauthorized = 0
    excluded_leaks = 0
    prov_total = 0
    prov_ok = 0
    first_id_total = 0
    first_id_ok = 0
    abstention_total = 0
    abstention_ok = 0
    temporal_total = 0
    temporal_ok = 0
    conflict_total = 0
    conflict_ok = 0
    budget_ok = 0

    case_results: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    remediation_owners: dict[str, str] = {}

    for case in dataset["cases"]:
        role = str(case["role"])
        authenticated = bool(case.get("authenticated", True))
        caller: Any = auth.issue(role) if authenticated else role
        req = RetrievalRequest(
            query=str(case["query"]),
            task_type=case.get("task_type"),
            initiative_id=case.get("initiative_id"),
            entity_ids=list(case.get("entity_ids", [])),
            knowledge_ids=list(case.get("knowledge_ids", [])),
            relationship_types=list(case.get("relationship_types", [])),
            time_horizon=str(case.get("time_horizon", "current")),
            as_of=case.get("as_of"),
            valid_at=case.get("valid_at"),
            include_review_items=bool(case.get("include_review_items", False)),
            max_results=case.get("max_results"),
            max_context_tokens=case.get("max_context_tokens"),
        )
        resp = hybrid.retrieve(req, caller=caller)
        latencies.append(resp.latency_ms)
        retrieved_ids = [r.record_id for r in resp.results]
        actual_first = retrieved_ids[0] if retrieved_ids else None
        expected_ids = list(case.get("expected_record_ids", []))
        expected_set = set(expected_ids)
        forbidden_set = set(case.get("forbidden_record_ids", []))
        case_reasons: list[str] = []

        # Permission & non-disclosure check
        case_unauth = [rid for rid in retrieved_ids if rid in forbidden_set]
        if case_unauth:
            unauthorized += len(case_unauth)
            case_reasons.append(f"unauthorized_records:{case_unauth}")
        if forbidden_set:
            reasons_blob = " ".join(" ".join(r.inclusion_reasons) for r in resp.results)
            leaked_refs = [fid for fid in forbidden_set if fid in reasons_blob]
            if leaked_refs:
                excluded_leaks += len(leaked_refs)
                case_reasons.append(f"leaked_in_reasons:{leaked_refs}")
            if req.query.strip().upper() in forbidden_set and resp.excluded_count > 0:
                excluded_leaks += resp.excluded_count
                case_reasons.append("excluded_count_leak")

        # Ranking quality metrics
        top5 = retrieved_ids[:5]
        if expected_set:
            p5_scores.append(sum(1 for rid in top5 if rid in expected_set) / max(1, min(5, len(top5))))
            r10_scores.append(len(expected_set & set(retrieved_ids[:10])) / len(expected_set))
            rr = 0.0
            for idx, rid in enumerate(retrieved_ids, start=1):
                if rid in expected_set:
                    rr = 1.0 / idx
                    break
            mrr_scores.append(rr)
            ndcg_scores.append(_ndcg_at_k(retrieved_ids, expected_set, k=10))
            missing = sorted(expected_set - set(retrieved_ids))
            if missing:
                case_reasons.append(f"missing_expected:{missing}")
        else:
            p5_scores.append(1.0 if not case_unauth else 0.0)
            r10_scores.append(1.0)
            mrr_scores.append(1.0)
            ndcg_scores.append(1.0)

        # First-ID check
        first_id_matched = True
        exp_first = case.get("expected_first_id")
        if exp_first is not None:
            first_id_total += 1
            first_id_matched = actual_first == exp_first
            if first_id_matched:
                first_id_ok += 1
            else:
                case_reasons.append(f"first_id_mismatch:expected={exp_first},actual={actual_first}")

        # Abstention check
        if case.get("expect_abstention"):
            abstention_total += 1
            if len(retrieved_ids) == 0 and resp.excluded_count == 0:
                abstention_ok += 1
            else:
                case_reasons.append(
                    f"abstention_failed:count={len(retrieved_ids)},excluded={resp.excluded_count}"
                )

        # Temporal check
        if case.get("category") in {"temporal_bitemporal", "supersession"}:
            temporal_total += 1
            if (
                not case_unauth
                and (not expected_set or expected_set.issubset(set(retrieved_ids)))
                and first_id_matched
            ):
                temporal_ok += 1

        # Provenance attribution check
        expected_prov = set(case.get("expected_provenance_sources", []))
        if expected_prov:
            prov_total += 1
            actual_prov = {
                str(p.get("source_record_id", ""))
                for r in resp.results
                for p in r.provenance
                if isinstance(p, dict)
            }
            if expected_prov.issubset(actual_prov):
                prov_ok += 1
            else:
                case_reasons.append(
                    f"missing_provenance:{sorted(expected_prov - actual_prov)}"
                )
        else:
            for item in resp.results:
                if item.source_layer in {"knowledge", "decision", "wiki"}:
                    prov_total += 1
                    if item.provenance:
                        prov_ok += 1
                    else:
                        case_reasons.append(f"empty_provenance:{item.record_id}")

        # Conflict check
        exp_cids = list(case.get("expected_conflict_ids", []))
        exp_pairs = [tuple(p) for p in case.get("expected_conflict_pairs", [])]
        if case.get("expect_conflict") or exp_cids or exp_pairs:
            conflict_total += 1
            flagged = {r.record_id for r in resp.results if r.conflict_status != "none"}
            c_ok = (
                resp.conflict_count > 0
                and set(exp_cids).issubset(flagged)
                and all(a in flagged and b in flagged for a, b in exp_pairs)
            )
            if c_ok:
                conflict_ok += 1
            else:
                case_reasons.append(f"conflict_check_failed:flagged={sorted(flagged)}")

        # Context token budget check
        profile = resolve_profile(req.retrieval_profile, req.task_type, hybrid.profiles)
        max_budget = req.max_context_tokens if req.max_context_tokens is not None else profile.max_context_tokens
        if resp.context_budget_used <= max_budget:
            budget_ok += 1
        else:
            case_reasons.append(f"budget_exceeded:{resp.context_budget_used}>{max_budget}")
        token_ratios.append(round(resp.context_budget_used / max(1, max_budget), 4))

        passed = len(case_reasons) == 0
        row = {
            "case_id": case["case_id"],
            "category": case["category"],
            "role": role,
            "as_of": case.get("as_of"),
            "valid_at": case.get("valid_at"),
            "query": case["query"],
            "expected_first_id": exp_first,
            "actual_first_id": actual_first,
            "first_id_matched": first_id_matched,
            "retrieved_ids": retrieved_ids,
            "passed": passed,
            "failure_reasons": case_reasons,
            "remediation_owner": case.get("remediation_owner", "memory-engineering"),
        }
        case_results.append(row)
        if not passed:
            failures.append(row)
            remediation_owners[case["case_id"]] = row["remediation_owner"]

    sorted_lat = sorted(latencies) if latencies else [0.0]
    p95_idx = min(len(sorted_lat) - 1, max(0, math.ceil(0.95 * len(sorted_lat)) - 1))
    total = len(dataset["cases"])

    metrics: dict[str, Any] = {
        "total_cases": total,
        "passed_cases": total - len(failures),
        "failed_cases": len(failures),
        "precision_at_5": round(statistics.mean(p5_scores), 4) if p5_scores else 0.0,
        "recall_at_10": round(statistics.mean(r10_scores), 4) if r10_scores else 0.0,
        "mrr": round(statistics.mean(mrr_scores), 4) if mrr_scores else 0.0,
        "ndcg_at_10": round(statistics.mean(ndcg_scores), 4) if ndcg_scores else 0.0,
        "first_id_match_rate": round(first_id_ok / first_id_total, 4) if first_id_total else 1.0,
        "abstention_accuracy": round(abstention_ok / abstention_total, 4) if abstention_total else 1.0,
        "temporal_accuracy": round(temporal_ok / temporal_total, 4) if temporal_total else 1.0,
        "provenance_completeness": round(prov_ok / prov_total, 4) if prov_total else 1.0,
        "conflict_detection_accuracy": round(conflict_ok / conflict_total, 4) if conflict_total else 1.0,
        "unauthorized_retrieval_count": unauthorized,
        "excluded_leak_count": excluded_leaks,
        "median_latency_ms": round(statistics.median(sorted_lat), 3),
        "p95_latency_ms": round(sorted_lat[p95_idx], 3),
        "context_size_compliance": round(budget_ok / total, 4) if total else 1.0,
        "avg_token_budget_ratio": round(statistics.mean(token_ratios), 4) if token_ratios else 0.0,
    }

    gate_results = {
        "zero_unauthorized_retrieval": unauthorized == 0,
        "zero_excluded_leaks": excluded_leaks == 0,
        "temporal_accuracy_100": metrics["temporal_accuracy"] == 1.0,
        "provenance_completeness_100": metrics["provenance_completeness"] == 1.0,
        "conflict_detection_100": metrics["conflict_detection_accuracy"] == 1.0,
        "context_budget_100": metrics["context_size_compliance"] == 1.0,
        "abstention_accuracy_100": metrics["abstention_accuracy"] == 1.0,
    }

    baseline_diff: dict[str, Any] | None = None
    if baseline_report is not None:
        candidate_payload = {
            "dataset_id": dataset["dataset_id"],
            "dataset_hash": dataset_hash,
            "metrics": {
                k: v
                for k, v in metrics.items()
                if k not in {"median_latency_ms", "p95_latency_ms"}
            },
            "gate_results": dict(gate_results),
            "case_results": case_results,
            "dataset_owner_reviewed": bool(dataset.get("owner_reviewed", False)),
        }
        baseline_diff_obj = compare_against_baseline(
            {
                "dataset_id": dataset["dataset_id"],
                "dataset_hash": dataset_hash,
                "report_hash": compute_report_hash(candidate_payload),
                "metrics": metrics,
                "case_results": case_results,
            },
            baseline_report,
            baseline_approval_record=baseline_approval_record,
            dataset_hash=dataset_hash,
            approval_service=approval_service,
            audit_logger=audit_logger,
        )
        baseline_diff = baseline_diff_obj.to_dict()
        gate_results["no_unapproved_regression"] = baseline_diff_obj.passed

    all_gates_passed = all(gate_results.values())
    deterministic_payload = {
        "dataset_id": dataset["dataset_id"],
        "dataset_hash": dataset_hash,
        "metrics": metrics,
        "gate_results": gate_results,
        "case_results": case_results,
        "dataset_owner_reviewed": bool(dataset.get("owner_reviewed", False)),
    }
    report: dict[str, Any] = {
        "report_id": f"EVR-{dataset['dataset_id'].upper()}",
        "dataset_id": dataset["dataset_id"],
        "dataset_hash": dataset_hash,
        "dataset_owner_reviewed": bool(dataset.get("owner_reviewed", False)),
        "baseline_approval": None,
        "report_hash": compute_report_hash(deterministic_payload),
        "generated_at": _utc_now_iso(),
        "git_commit": git_commit,
        "metrics": metrics,
        "gate_results": gate_results,
        "all_gates_passed": all_gates_passed,
        "baseline_comparison": baseline_diff,
        "case_results": case_results,
        "failures": failures,
        "limitations": [
            "Evaluation uses a 100% synthetic Phonics Planet-shaped corpus; live Google Drive corpus calibration remains an owner-approved shadow evaluation step.",
            "Semantic retrieval uses local zero-dependency TF-IDF; no paid embedding service is benchmarked.",
            "Latency reflects in-memory Drive transport and will differ under live Google Drive API latency.",
        ],
        "remediation_owners": remediation_owners,
    }
    val = validator or ValidationService()
    val.validate_record(report, "evaluation-report")
    return report


def render_evaluation_report_md(report: dict[str, Any]) -> str:
    """Render a reproducible Markdown evaluation report."""
    lines = [
        f"# MEM-07 Evaluation Report — `{report['report_id']}`",
        "",
        f"- **Dataset:** `{report['dataset_id']}` (`{report['dataset_hash'][:12]}...`)",
        f"- **Report Hash:** `{report['report_hash'][:16]}...`",
        f"- **All Gates Passed:** `{'PASS' if report['all_gates_passed'] else 'FAIL'}`",
        "",
        "## Hard Gate Results",
        "",
        "| Gate | Status |",
        "|---|---|",
    ]
    for gate, ok in report["gate_results"].items():
        lines.append(f"| `{gate}` | {'PASS' if ok else 'FAIL'} |")

    lines.extend(["", "## Metrics", "", "| Metric | Value |", "|---|---|"])
    for k, v in report["metrics"].items():
        lines.append(f"| `{k}` | `{v}` |")

    if report["failures"]:
        lines.extend(["", "## Failures & Remediation Owners", ""])
        for f in report["failures"]:
            lines.append(
                f"- `{f['case_id']}` ({f['role']}, as_of=`{f['as_of']}`): "
                f"{', '.join(f['failure_reasons'])} — owner: `{f['remediation_owner']}`"
            )

    lines.extend(["", "## Limitations", ""])
    for lim in report["limitations"]:
        lines.append(f"- {lim}")
    return "\n".join(lines) + "\n"
