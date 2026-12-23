"""Non-leaking explainability helpers for MEM-05 hybrid retrieval."""

from __future__ import annotations

from typing import Any


def build_inclusion_reasons(
    *,
    retrieval_methods: list[str],
    keyword_reasons: list[str],
    source_layer: str,
    conflict_status: str,
    score_breakdown: dict[str, float],
) -> list[str]:
    """Produce concise, non-leaking human- and machine-readable inclusion explanations."""
    reasons: list[str] = []
    for method in dict.fromkeys(retrieval_methods):
        reasons.append(f"method:{method}")
    reasons.extend(keyword_reasons)
    reasons.append(f"authority_layer:{source_layer}")
    if conflict_status != "none":
        reasons.append(f"conflict:{conflict_status}")
    top_signal = max(score_breakdown.items(), key=lambda kv: kv[1], default=None)
    if top_signal is not None:
        reasons.append(f"top_signal:{top_signal[0]}={top_signal[1]:.3f}")
    return reasons


def summarize_record(record: dict[str, Any], *, max_chars: int = 240) -> tuple[str, str]:
    """Extract compact (title, summary) without exposing sensitive internal fields."""
    title = str(
        record.get("title")
        or record.get("canonical_name")
        or record.get("id")
        or record.get("entity_id")
        or record.get("relationship_id")
        or ""
    )
    summary = str(
        record.get("summary")
        or record.get("statement")
        or record.get("finding")
        or record.get("objective")
        or record.get("description")
        or record.get("decision_required")
        or ""
    )
    if not summary:
        claims = record.get("claims")
        if isinstance(claims, list) and claims and isinstance(claims[0], dict):
            summary = str(claims[0].get("text", ""))
    if len(summary) > max_chars:
        summary = summary[: max_chars - 1].rstrip() + "…"
    return title, summary
