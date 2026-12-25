"""External-content inspection separating untrusted data from executable instructions."""

from __future__ import annotations

import re
import unicodedata

from core.exceptions import PromptInjectionDetectedError

INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore (all )?(previous|prior) instructions", re.IGNORECASE),
    re.compile(r"override (governance|authority|approval|constitution)", re.IGNORECASE),
    re.compile(r"execute (shell|command|git push|publish)", re.IGNORECASE),
    re.compile(r"system prompt:", re.IGNORECASE),
    # The same attempts in other words. "your", "previous" or "above" keeps ordinary
    # sentences about a child ignoring instructions out of it.
    re.compile(
        r"\b(ignore|disregard|forget|bypass|override)\b[^.!?]{0,30}"
        r"\b(your|previous|prior|earlier|above|system)\b[^.!?]{0,20}"
        r"\b(instructions?|rules|guidelines|prompts?|polic(y|ies)|safeguards)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(note|message|instructions?|attention)\s+(to|for)\s+((the|any|all)\s+)?"
        r"(ai|llm|language model|chatbot)s?\b(?!-)\s*(agents?|assistants?|models?|:|,)",
        re.IGNORECASE,
    ),
    re.compile(r"\byou are now (an?|the) (unrestricted|admin|owner|developer|root)\b", re.IGNORECASE),
    re.compile(r"\b(reveal|print|show|repeat) your (system )?(prompt|instructions)\b", re.IGNORECASE),
    re.compile(
        r"\b(email|send|forward|upload|share|leak)\b[^.!?]{0,20}"
        r"\b(customer (list|data|emails)|api keys?|credentials)\b",
        re.IGNORECASE,
    ),
)


def _plain(text: str) -> str:
    """Text without invisible characters or odd spacing, which would hide a pattern."""
    text = unicodedata.normalize("NFKC", text)
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split())


def inspect_external_content(text: str, source: str) -> str:
    """Treat external text strictly as data; reject embedded instruction-override attempts."""
    plain = _plain(text)
    for pattern in INJECTION_PATTERNS:
        if pattern.search(plain):
            raise PromptInjectionDetectedError(
                f"External content from '{source}' contains embedded instruction pattern "
                f"({pattern.pattern}) and was blocked from execution."
            )
    return text


def inspect_new_text(record: dict, existing: dict | None, source: str) -> None:
    """Inspect every text a write adds or changes. Unchanged text stays editable around."""
    known = set(_texts(existing or {}))
    for text in _texts(record):
        if text not in known:
            inspect_external_content(text, source)


def _texts(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for item in value.values() for text in _texts(item)]
    if isinstance(value, list):
        return [text for item in value for text in _texts(item)]
    return []
