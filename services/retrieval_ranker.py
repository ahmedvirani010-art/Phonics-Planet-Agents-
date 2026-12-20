"""Explainable ranking, deduplication, conflict detection, and context-budget assembly (MEM-05)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from services.retrieval_filters import DEFAULT_WEIGHTS, source_authority_score

CONFIDENCE_SCORES: dict[str, float] = {
    "high": 1.0,
    "medium": 0.65,
    "low": 0.30,
}

VALIDATION_SCORES: dict[str, float] = {
    "authoritative": 1.0,
    "validated": 0.90,
    "under_review": 0.60,
    "review_due": 0.55,
    "provisional": 0.45,
    "captured": 0.40,
    "disputed": 0.35,
    "unverified": 0.25,
    "expired": 0.10,
    "rejected": 0.0,
}

LAYER_PRIORITY: dict[str, int] = {
    "task": 1,
    "initiative": 1,
    "constitution": 2,
    "decision": 2,
    "knowledge": 3,
    "wiki": 3,
    "authoritative": 3,
    "graph_entity": 4,
    "graph_relationship": 4,
    "evidence": 4,
    "episodic": 5,
    "working": 5,
}


@dataclass(frozen=True)
class RankedCandidate:
    record_id: str
    record_type: str
    source_layer: str
    classification: str
    validation_status: str
    payload: dict[str, Any]
    provenance: list[dict[str, Any]]
    relationship_context: list[dict[str, Any]]
    retrieval_methods: list[str]
    keyword_score: float
    keyword_reasons: list[str]
    is_exact: bool
    is_graph_hit: bool
    temporal_score: float
    conflict_status: str = "none"


REQUIRED_WEIGHT_KEYS: frozenset[str] = frozenset(
    {
        "task_relevance",
        "source_authority",
        "exactness_or_relationship",
        "temporal_relevance",
        "validation_and_provenance",
        "confidence",
    }
)


def validate_weights(weights: dict[str, float]) -> dict[str, float]:
    """Validate ranking weights are non-negative, complete, and sum to ~1.0."""
    missing = REQUIRED_WEIGHT_KEYS - set(weights.keys())
    if missing:
        raise ValueError(f"Missing ranking weight keys: {sorted(missing)}")
    for key, val in weights.items():
        if val < 0.0 or val > 1.0:
            raise ValueError(f"Ranking weight '{key}' must be in [0, 1], got {val}")
    total = sum(weights[k] for k in REQUIRED_WEIGHT_KEYS)
    if not (0.99 <= total <= 1.01):
        raise ValueError(f"Ranking weights must sum to 1.0 (+/- 0.01), got {total:.4f}")
    return weights


def compute_recency_score(age_days: float | None, *, half_life_days: float = 90.0) -> float:
    """Exponential recency decay in [0, 1]; unknown age returns neutral 0.5."""
    if age_days is None:
        return 0.5
    if age_days <= 0:
        return 1.0
    return round(0.5 ** (age_days / half_life_days), 4)


def estimate_tokens(text: str) -> int:
    """Zero-dependency conservative token estimator (~4 chars per token)."""
    return max(1, (len(text) + 3) // 4)


def compute_score_breakdown(
    candidate: RankedCandidate,
    *,
    weights: dict[str, float] | None = None,
    authority_policy: dict[str, float] | None = None,
) -> tuple[float, dict[str, float]]:
    w = validate_weights(weights) if weights is not None else DEFAULT_WEIGHTS
    authority = source_authority_score(
        candidate.source_layer,
        candidate.validation_status,
        policy=authority_policy,
    )
    exactness_or_rel = 1.0 if candidate.is_exact else (0.75 if candidate.is_graph_hit else 0.20)
    task_rel = max(candidate.keyword_score, 0.85 if candidate.source_layer in {"task", "initiative"} else 0.0)
    if candidate.is_exact:
        task_rel = max(task_rel, 0.90)

    val_score = VALIDATION_SCORES.get(candidate.validation_status, 0.40)
    prov_bonus = 0.15 if candidate.provenance else 0.0
    val_and_prov = min(1.0, 0.85 * val_score + prov_bonus)

    raw_conf = str(candidate.payload.get("confidence_level") or candidate.payload.get("confidence") or "medium").lower()
    conf_score = CONFIDENCE_SCORES.get(raw_conf, 0.50)

    breakdown = {
        "task_relevance": round(task_rel * w.get("task_relevance", 0.30), 4),
        "source_authority": round(authority * w.get("source_authority", 0.25), 4),
        "exactness_or_relationship": round(
            exactness_or_rel * w.get("exactness_or_relationship", 0.15), 4
        ),
        "temporal_relevance": round(
            candidate.temporal_score * w.get("temporal_relevance", 0.15), 4
        ),
        "validation_and_provenance": round(
            val_and_prov * w.get("validation_and_provenance", 0.10), 4
        ),
        "confidence": round(conf_score * w.get("confidence", 0.05), 4),
    }
    total = min(1.0, round(sum(breakdown.values()), 4))
    return total, breakdown


def detect_conflicts(candidates: list[RankedCandidate]) -> tuple[dict[str, str], int]:
    """Identify disputed records and competing evidence across records sharing a topic/key."""
    statuses: dict[str, str] = {}
    by_topic: dict[str, list[RankedCandidate]] = defaultdict(list)

    for cand in candidates:
        rec_status = str(cand.payload.get("status", ""))
        val_status = cand.validation_status
        if rec_status == "disputed" or val_status == "disputed":
            statuses[cand.record_id] = "disputed"
        topic = cand.payload.get("topic") or cand.payload.get("conflict_group") or cand.payload.get("category")
        if topic and cand.source_layer in {"knowledge", "wiki", "decision", "evidence"}:
            by_topic[str(topic).lower()].append(cand)

    for group in by_topic.values():
        if len(group) < 2:
            continue
        statements = {
            str(c.payload.get("statement") or c.payload.get("summary") or "").strip().lower()
            for c in group
        }
        statements.discard("")
        if len(statements) > 1 and any(c.validation_status == "disputed" or c.payload.get("status") == "disputed" for c in group):
            for c in group:
                statuses.setdefault(c.record_id, "competing_evidence")

    conflict_ids = {rid for rid, st in statuses.items() if st != "none"}
    return statuses, len(conflict_ids)
