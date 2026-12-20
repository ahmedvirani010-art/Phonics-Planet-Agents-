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
    caller: Any = None


@dataclass(frozen=True)
class EvaluationReport:
    total_cases: int
    precision_at_5: float
    recall_at_10: float
    mrr: float
    ndcg_at_10: float
    unauthorized_retrieval_count: int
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
    p5_scores: list[float] = []
    r10_scores: list[float] = []
    mrr_scores: list[float] = []
    ndcg_scores: list[float] = []
    latencies: list[float] = []
    unauthorized = 0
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

        if case.expect_conflict:
            conflict_checks += 1
            if resp.conflict_count > 0:
                conflict_correct += 1

        max_budget = case.request.max_context_tokens or 4000
        if resp.context_budget_used <= max_budget or len(resp.results) <= 1:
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
        provenance_completeness=round(prov_present / prov_total, 4) if prov_total else 1.0,
        conflict_detection_accuracy=(
            round(conflict_correct / conflict_checks, 4) if conflict_checks else 1.0
        ),
        median_latency_ms=round(statistics.median(sorted_lat), 3),
        p95_latency_ms=round(sorted_lat[p95_idx], 3),
        context_size_compliance=round(budget_ok / len(cases), 4) if cases else 1.0,
    )
