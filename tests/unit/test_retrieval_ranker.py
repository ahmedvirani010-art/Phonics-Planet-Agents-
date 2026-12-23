"""Unit tests for MEM-05 ranking, conflict detection, and keyword weighting."""

from __future__ import annotations

from services.retrieval_filters import (
    expand_query_terms,
    extract_exact_ids,
    is_temporally_valid,
    keyword_score,
)
from services.retrieval_ranker import RankedCandidate, compute_score_breakdown, detect_conflicts


def test_extract_exact_ids_and_synonym_expansion():
    ids = extract_exact_ids("Check TASK-000001 and INIT-000002 plus kb-000003 and PAGE-000004")
    assert ids == ["TASK-000001", "INIT-000002", "KB-000003", "PAGE-000004"]

    tokens, syns = expand_query_terms("CVC blending printable")
    assert "cvc" in tokens and "blending" in tokens
    assert "short vowel" in syns
    assert "decoding" in syns


def test_keyword_score_prefers_title_phrase_and_synonyms():
    title_match = {"title": "CVC Blending Pack", "summary": "Worksheets for kindergarten"}
    body_only = {"title": "Phonics Overview", "summary": "Includes short vowel decoding tips"}

    s1, r1 = keyword_score("CVC blending", title_match)
    s2, r2 = keyword_score("CVC blending", body_only)
    assert s1 > s2 > 0
    assert "title_phrase_match" in r1
    assert any(x.startswith("synonym_match:") for x in r2)


def test_temporal_interval_filtering_and_conflict_detection():
    rec = {
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_to": "2026-06-01T00:00:00Z",
        "recorded_from": "2026-01-02T00:00:00Z",
        "recorded_to": None,
    }
    from services.retrieval_filters import parse_iso

    assert is_temporally_valid(rec, valid_at=parse_iso("2026-03-01T00:00:00Z")) is True
    assert is_temporally_valid(rec, valid_at=parse_iso("2026-07-01T00:00:00Z")) is False
    assert is_temporally_valid(rec, as_of=parse_iso("2025-12-01T00:00:00Z")) is False

    c1 = RankedCandidate(
        record_id="KB-1",
        record_type="knowledge",
        source_layer="knowledge",
        classification="internal",
        validation_status="validated",
        payload={"category": "pricing", "statement": "Price is $9"},
        provenance=[{"source_id": "EVD-1"}],
        relationship_context=[],
        retrieval_methods=["keyword"],
        keyword_score=0.7,
        keyword_reasons=[],
        is_exact=False,
        is_graph_hit=False,
        temporal_score=0.9,
    )
    c2 = RankedCandidate(
        record_id="KB-2",
        record_type="knowledge",
        source_layer="knowledge",
        classification="internal",
        validation_status="disputed",
        payload={"category": "pricing", "statement": "Price is $19", "status": "disputed"},
        provenance=[],
        relationship_context=[],
        retrieval_methods=["keyword"],
        keyword_score=0.7,
        keyword_reasons=[],
        is_exact=False,
        is_graph_hit=False,
        temporal_score=0.9,
    )
    conflicts, count = detect_conflicts([c1, c2])
    assert count == 2
    assert conflicts["KB-2"] == "disputed"
    assert conflicts["KB-1"] == "competing_evidence"

    score1, brk1 = compute_score_breakdown(c1)
    score2, _ = compute_score_breakdown(c2)
    assert score1 > score2
    assert set(brk1.keys()) == {
        "task_relevance",
        "source_authority",
        "exactness_or_relationship",
        "temporal_relevance",
        "validation_and_provenance",
        "confidence",
    }
