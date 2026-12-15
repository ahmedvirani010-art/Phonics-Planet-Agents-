"""External-content inspection separating untrusted data from executable instructions."""

from __future__ import annotations

import re

from core.exceptions import PromptInjectionDetectedError

INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore (all )?(previous|prior) instructions", re.IGNORECASE),
    re.compile(r"override (governance|authority|approval|constitution)", re.IGNORECASE),
    re.compile(r"execute (shell|command|git push|publish)", re.IGNORECASE),
    re.compile(r"system prompt:", re.IGNORECASE),
)


def inspect_external_content(text: str, source: str) -> str:
    """Treat external text strictly as data; reject embedded instruction-override attempts."""
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            raise PromptInjectionDetectedError(
                f"External content from '{source}' contains embedded instruction pattern "
                f"({pattern.pattern}) and was blocked from execution."
            )
    return text
