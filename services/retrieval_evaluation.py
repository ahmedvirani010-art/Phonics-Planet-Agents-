"""Retrieval quality and latency evaluation framework (MEM-05)."""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Any

from services.retrieval_service import HybridRetrievalService, TaskAwareRetrievalRequest


@dataclass(frozen=True)
class BenchmarkCase:
    case_id: str
    category: str
    request: TaskAwareRetrievalRequest
    expected_record_ids: tuple[str, ...]
    forbidden_record_ids: tuple[str, ...] = ()
    expect_conflict: bool = False
    expected_conflict_ids: tuple[str, ...] = ()
    expected_conflict_pairs: tuple[tuple[str, str], ...] = ()
    caller: Any = None


@dataclass(frozen=True)
class EvaluationReport:
    total_cases: int
    precision_at_5: float
    recall_at_10: float
    mrr: float
    ndcg_at_10: float
    unauthorized_retrieval_count: int
    excluded_leak_count: int
    provenance_completeness: float
    conflict_detection_accuracy: float
    median_latency_ms: float
    p95_latency_ms: float
    context_size_compliance: float


def _ndcg_at_k(retrieved: list[str], expected: set[str], k: int = 10) -> float:
    if not expected:
        return 1.0
    dcg = 0.0
    for idx, rid in enumerate(retrieved[:k], start=1):
        if rid in expected:
            dcg += 1.0 / math.log2(idx + 1)
    ideal_hits = min(len(expected), k)
    idcg = sum(1.0 / math.log2(idx + 1) for idx in range(1, ideal_hits + 1))
    return dcg / idcg if idcg > 0 else 0.0


def evaluate_benchmarks(
    service: HybridRetrievalService,
    cases: list[BenchmarkCase],
) -> EvaluationReport:
    """Run synthetic benchmark cases and compute quality, security, and latency metrics."""
    from services.retrieval_filters import resolve_profile

    p5_scores: list[float] = []
    r10_scores: list[float] = []
    mrr_scores: list[float] = []
    ndcg_scores: list[float] = []
    latencies: list[float] = []
    unauthorized = 0
    excluded_leaks = 0
    prov_total = 0
    prov_present = 0
    conflict_checks = 0
    conflict_correct = 0
    budget_ok = 0

    for case in cases:
        resp = service.retrieve(case.request, caller=case.caller)
        latencies.append(resp.latency_ms)
        retrieved_ids = [r.record_id for r in resp.results]
        expected_set = set(case.expected_record_ids)
        forbidden_set = set(case.forbidden_record_ids)

        unauthorized += sum(1 for rid in retrieved_ids if rid in forbidden_set)
        if forbidden_set:
            reasons_blob = " ".join(" ".join(r.inclusion_reasons) for r in resp.results)
            excluded_leaks += sum(1 for fid in forbidden_set if fid in reasons_blob)
        if case.category == "permission_filtering" and case.request.query.strip().upper() in forbidden_set and resp.excluded_count > 0:
            excluded_leaks += resp.excluded_count

        # Precision@5
        top5 = retrieved_ids[:5]
        if expected_set:
            p5_scores.append(sum(1 for rid in top5 if rid in expected_set) / max(1, min(5, len(top5))))
            r10_scores.append(len(expected_set.intersection(retrieved_ids[:10])) / len(expected_set))
            rr = 0.0
            for idx, rid in enumerate(retrieved_ids, start=1):
                if rid in expected_set:
                    rr = 1.0 / idx
                    break
            mrr_scores.append(rr)
            ndcg_scores.append(_ndcg_at_k(retrieved_ids, expected_set, k=10))
        else:
            p5_scores.append(1.0 if not forbidden_set.intersection(top5) else 0.0)
            r10_scores.append(1.0)
            mrr_scores.append(1.0)
            ndcg_scores.append(1.0)

        for item in resp.results:
            if item.source_layer in {"wiki", "knowledge", "decision"}:
                prov_total += 1
                if item.provenance:
                    prov_present += 1

        # Exact conflict-ID and conflict-pair verification (no vague conflict_count > 0 pass).
        if case.expect_conflict or case.expected_conflict_ids or case.expected_conflict_pairs:
            conflict_checks += 1
            flagged_ids = {r.record_id for r in resp.results if r.conflict_status != "none"}
            ids_ok = set(case.expected_conflict_ids).issubset(flagged_ids)
            pairs_ok = all(
                a in flagged_ids and b in flagged_ids for a, b in case.expected_conflict_pairs
            )
            if resp.conflict_count > 0 and ids_ok and pairs_ok:
                conflict_correct += 1

        profile = resolve_profile(case.request.retrieval_profile, case.request.task_type, service.profiles)
        max_budget = (
            case.request.max_context_tokens
            if case.request.max_context_tokens is not None
            else profile.max_context_tokens
        )
        # Strict budget compliance: no len(results) <= 1 loophole.
        if resp.context_budget_used <= max_budget:
            budget_ok += 1

    sorted_lat = sorted(latencies) if latencies else [0.0]
    p95_idx = min(len(sorted_lat) - 1, max(0, math.ceil(0.95 * len(sorted_lat)) - 1))

    return EvaluationReport(
        total_cases=len(cases),
        precision_at_5=round(statistics.mean(p5_scores), 4) if p5_scores else 0.0,
        recall_at_10=round(statistics.mean(r10_scores), 4) if r10_scores else 0.0,
        mrr=round(statistics.mean(mrr_scores), 4) if mrr_scores else 0.0,
        ndcg_at_10=round(statistics.mean(ndcg_scores), 4) if ndcg_scores else 0.0,
        unauthorized_retrieval_count=unauthorized,
        excluded_leak_count=excluded_leaks,
        provenance_completeness=round(prov_present / prov_total, 4) if prov_total else 1.0,
        conflict_detection_accuracy=(
            round(conflict_correct / conflict_checks, 4) if conflict_checks else 1.0
        ),
        median_latency_ms=round(statistics.median(sorted_lat), 3),
        p95_latency_ms=round(sorted_lat[p95_idx], 3),
        context_size_compliance=round(budget_ok / len(cases), 4) if cases else 1.0,
    )
