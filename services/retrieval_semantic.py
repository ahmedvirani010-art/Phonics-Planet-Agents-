"""Zero-dependency local TF-IDF cosine-similarity semantic retriever (MEM-05).

Provides a free, deterministic, offline implementation of the SemanticRetriever
protocol with no paid vector database or external embedding API required.
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

from services.retrieval_filters import tokenize


def _doc_text(record: dict[str, Any]) -> str:
    parts = [
        str(record.get("title") or record.get("canonical_name") or ""),
        str(record.get("summary") or record.get("statement") or record.get("finding") or ""),
        str(record.get("objective") or record.get("description") or ""),
    ]
    claims = record.get("claims")
    if isinstance(claims, list):
        parts.extend(str(c.get("text", "")) for c in claims if isinstance(c, dict))
    tags = record.get("tags") or record.get("aliases") or []
    if isinstance(tags, list):
        parts.extend(str(t) for t in tags)
    return " ".join(parts)


class LocalTfIdfSemanticRetriever:
    """Pure-Python TF-IDF + cosine similarity retriever over indexed memory records."""

    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self._docs: list[dict[str, Any]] = []
        self._tf: list[Counter[str]] = []
        self._idf: dict[str, float] = {}
        self._norms: list[float] = []
        if documents:
            self.index(documents)

    def index(self, documents: list[dict[str, Any]]) -> None:
        """Build/rebuild the in-memory TF-IDF index from a list of record dicts."""
        self._docs = list(documents)
        self._tf = [Counter(tokenize(_doc_text(doc))) for doc in self._docs]
        n_docs = len(self._docs)
        df: Counter[str] = Counter()
        for counts in self._tf:
            for term in counts:
                df[term] += 1
        self._idf = {
            term: math.log((1 + n_docs) / (1 + freq)) + 1.0
            for term, freq in df.items()
        }
        self._norms = []
        for counts in self._tf:
            sq = sum((freq * self._idf.get(term, 0.0)) ** 2 for term, freq in counts.items())
            self._norms.append(math.sqrt(sq))

    def search(self, query: str, *, limit: int = 10) -> list[dict[str, Any]]:
        """Return top-k documents ranked by cosine similarity, attaching semantic_score."""
        if not self._docs or not query.strip() or limit < 1:
            return []
        q_counts = Counter(tokenize(query))
        if not q_counts:
            return []
        q_weights = {t: f * self._idf.get(t, 0.0) for t, f in q_counts.items() if t in self._idf}
        q_norm = math.sqrt(sum(w * w for w in q_weights.values()))
        if q_norm == 0.0:
            return []

        scored: list[tuple[float, int]] = []
        for idx, counts in enumerate(self._tf):
            d_norm = self._norms[idx]
            if d_norm == 0.0:
                continue
            dot = sum(
                q_w * counts[t] * self._idf[t]
                for t, q_w in q_weights.items()
                if t in counts
            )
            if dot > 0.0:
                sim = dot / (q_norm * d_norm)
                scored.append((sim, idx))

        scored.sort(key=lambda item: (-item[0], item[1]))
        results: list[dict[str, Any]] = []
        for sim, idx in scored[:limit]:
            doc = dict(self._docs[idx])
            doc["semantic_score"] = round(min(1.0, sim), 4)
            results.append(doc)
        return results
