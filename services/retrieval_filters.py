"""Request normalisation, source-authority policy, metadata & temporal filtering (MEM-05)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

# Configurable source-authority precedence (conflict-resolution policy, not universal relevance).
DEFAULT_SOURCE_AUTHORITY: dict[str, float] = {
    "constitution": 1.00,
    "decision": 0.95,
    "authoritative": 0.90,
    "initiative": 0.85,
    "task": 0.85,
    "knowledge": 0.80,
    "wiki": 0.75,
    "graph_entity": 0.72,
    "graph_relationship": 0.72,
    "evidence": 0.65,
    "episodic": 0.45,
    "working": 0.40,
    "hypothesis": 0.25,
}

# Controlled domain synonym expansion for Phonics Planet keyword retrieval (no external APIs).
CONTROLLED_SYNONYMS: dict[str, tuple[str, ...]] = {
    "cvc": ("consonant vowel consonant", "short vowel"),
    "blending": ("blend", "decoding", "sounding out"),
    "decodable": ("decodable reader", "controlled text", "phonics reader"),
    "sight": ("heart words", "high frequency"),
    "digraph": ("digraphs", "sh", "ch", "th", "wh"),
    "kindergarten": ("k", "ages 4-6", "early reader"),
    "homeschool": ("parent", "parents", "at home"),
    "etsy": ("listing", "marketplace", "printable"),
}

EXACT_ID_PATTERN = re.compile(
    r"\b(?:TASK|INIT|KB|PAGE|ENT|REL|DEC|EVD|CONST|HOF|QA|APR|CHG)-[A-Z0-9-]+\b"
)

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def parse_iso(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    raw = str(value).strip()
    if not raw:
        return None
    dt = datetime.fromisoformat(raw)
    return dt.astimezone(UTC) if dt.tzinfo else dt.replace(tzinfo=UTC)


def normalize_iso_str(value: str | datetime | None) -> str | None:
    dt = parse_iso(value)
    if dt is None:
        return None
    return dt.isoformat().replace("+00:00", "Z")


def extract_exact_ids(text: str) -> list[str]:
    """Extract canonical record/entity IDs (TASK-*, INIT-*, KB-*, PAGE-*, ENT-*, REL-*, DEC-*, EVD-*)."""
    if not text:
        return []
    return list(dict.fromkeys(EXACT_ID_PATTERN.findall(text.upper())))


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.lower())


def expand_query_terms(query: str) -> tuple[list[str], list[str]]:
    """Return (primary_tokens, expanded_synonym_terms) from a natural-language query."""
    tokens = tokenize(query)
    expanded: list[str] = []
    for tok in tokens:
        for syn in CONTROLLED_SYNONYMS.get(tok, ()):
            if syn not in expanded:
                expanded.append(syn)
    return tokens, expanded


def keyword_score(query: str, record: dict[str, Any]) -> tuple[float, list[str]]:
    """Score a record using tokenised terms, phrase match, title/claim weighting, tags, and synonyms."""
    q = query.strip().lower()
    if not q:
        return 0.0, []

    tokens, synonyms = expand_query_terms(q)
    if not tokens:
        return 0.0, []

    title = str(record.get("title") or record.get("canonical_name") or "").lower()
    summary = str(
        record.get("summary")
        or record.get("statement")
        or record.get("finding")
        or record.get("objective")
        or record.get("description")
        or ""
    ).lower()
    claims_text = ""
    claims = record.get("claims")
    if isinstance(claims, list):
        claims_text = " ".join(str(c.get("text", "")) for c in claims if isinstance(c, dict)).lower()
    tags_list = record.get("tags") or record.get("aliases") or []
    tags_text = " ".join(str(t) for t in tags_list).lower() if isinstance(tags_list, list) else ""

    score = 0.0
    reasons: list[str] = []

    if q in title:
        score += 0.45
        reasons.append("title_phrase_match")
    elif q in summary or q in claims_text:
        score += 0.30
        reasons.append("body_phrase_match")

    title_tokens = set(tokenize(title))
    summary_tokens = set(tokenize(summary))
    claims_tokens = set(tokenize(claims_text))
    tag_tokens = set(tokenize(tags_text))

    matched_tokens = 0
    for tok in tokens:
        hit = False
        if tok in title_tokens:
            score += 0.25 / len(tokens)
            hit = True
        if tok in claims_tokens:
            score += 0.20 / len(tokens)
            hit = True
        if tok in summary_tokens:
            score += 0.15 / len(tokens)
            hit = True
        if tok in tag_tokens:
            score += 0.15 / len(tokens)
            hit = True
        if hit:
            matched_tokens += 1

    if matched_tokens:
        reasons.append(f"keyword_terms:{matched_tokens}/{len(tokens)}")

    combined = f"{title} {summary} {claims_text} {tags_text}"
    syn_hits = sum(1 for syn in synonyms if syn in combined)
    if syn_hits:
        score += min(0.15, 0.05 * syn_hits)
        reasons.append(f"synonym_match:{syn_hits}")

    return min(1.0, score), reasons


def source_authority_score(
    source_layer: str,
    validation_status: str,
    policy: dict[str, float] | None = None,
) -> float:
    """Resolve configurable source-authority precedence in [0, 1]."""
    table = policy or DEFAULT_SOURCE_AUTHORITY
    if validation_status in {"unverified", "hypothesis"}:
        return table.get("hypothesis", 0.25)
    return table.get(source_layer, 0.50)


def is_temporally_valid(
    record: dict[str, Any],
    *,
    time_horizon: str = "current",
    valid_at: datetime | None = None,
    as_of: datetime | None = None,
) -> bool:
    """Evaluate bitemporal eligibility using half-open intervals [from, to)."""
    if time_horizon == "unrestricted":
        return True

    v_from = parse_iso(record.get("valid_from"))
    v_to = parse_iso(record.get("valid_to"))
    r_from = parse_iso(record.get("recorded_from") or record.get("created_at"))
    r_to = parse_iso(record.get("recorded_to"))

    if as_of is not None:
        if r_from is not None and r_from > as_of:
            return False
        if r_to is not None and r_to <= as_of:
            return False

    if valid_at is not None:
        if v_from is not None and v_from > valid_at:
            return False
        return not (v_to is not None and v_to <= valid_at)

    if time_horizon == "historical":
        return True

    # For "current" / "recent", exclude closed valid_to intervals unless as_of/valid_at is given.
    if v_to is not None and as_of is None:
        return v_to > datetime.now(UTC)
    return True


def matches_metadata_filters(
    record: dict[str, Any],
    *,
    product_ids: tuple[str, ...] = (),
    persona_ids: tuple[str, ...] = (),
    initiative_id: str | None = None,
    task_type: str | None = None,
) -> bool:
    """Apply optional product, persona, initiative, and task-type metadata filters."""
    if product_ids:
        rec_products = set(record.get("product_ids") or ())
        if record.get("product_id"):
            rec_products.add(str(record["product_id"]))
        if rec_products and not rec_products.intersection(product_ids):
            return False
    if persona_ids:
        rec_personas = set(record.get("persona_ids") or ())
        if record.get("persona_id"):
            rec_personas.add(str(record["persona_id"]))
        if rec_personas and not rec_personas.intersection(persona_ids):
            return False
    if initiative_id and record.get("initiative_id") not in {None, initiative_id}:
        return False
    return not (task_type and record.get("task_type") not in {None, task_type})


@dataclass(frozen=True)
class RetrievalProfile:
    """Configurable task-specific retrieval parameters and ranking weights."""

    profile_id: str
    task_types: tuple[str, ...]
    weights: dict[str, float]
    max_results: int = 20
    max_context_tokens: int = 4000
    graph_depth: int = 1
    relationship_types: tuple[str, ...] = (
        "supports",
        "addresses",
        "depends_on",
        "derived_from",
        "targets",
        "evidenced_by",
        "competes_with",
        "teaches",
        "prerequisite_for",
    )


DEFAULT_WEIGHTS: dict[str, float] = {
    "task_relevance": 0.30,
    "source_authority": 0.25,
    "exactness_or_relationship": 0.15,
    "temporal_relevance": 0.15,
    "validation_and_provenance": 0.10,
    "confidence": 0.05,
}

DEFAULT_PROFILES: dict[str, RetrievalProfile] = {
    "default": RetrievalProfile(
        profile_id="default",
        task_types=(),
        weights=DEFAULT_WEIGHTS,
        max_results=20,
        max_context_tokens=4000,
        graph_depth=1,
    ),
    "research": RetrievalProfile(
        profile_id="research",
        task_types=("research", "customer_intelligence"),
        weights={
            "task_relevance": 0.30,
            "source_authority": 0.20,
            "exactness_or_relationship": 0.20,
            "temporal_relevance": 0.15,
            "validation_and_provenance": 0.10,
            "confidence": 0.05,
        },
        max_results=25,
        max_context_tokens=5000,
        graph_depth=2,
    ),
    "decision": RetrievalProfile(
        profile_id="decision",
        task_types=("decision", "governance", "prioritization"),
        weights={
            "task_relevance": 0.20,
            "source_authority": 0.35,
            "exactness_or_relationship": 0.15,
            "temporal_relevance": 0.15,
            "validation_and_provenance": 0.10,
            "confidence": 0.05,
        },
        max_results=15,
        max_context_tokens=3500,
        graph_depth=1,
    ),
}


def resolve_profile(
    profile_id: str | None = None,
    task_type: str | None = None,
    profiles: dict[str, RetrievalProfile] | None = None,
) -> RetrievalProfile:
    registry = profiles or DEFAULT_PROFILES
    if profile_id and profile_id in registry:
        return registry[profile_id]
    if task_type:
        norm = task_type.strip().lower()
        for prof in registry.values():
            if norm in prof.task_types:
                return prof
    return registry["default"]
