"""Standardized structured logging with automatic secret redaction."""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable

SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"ghp_[0-9A-Za-z]{36}"),
    re.compile(r"sk-[0-9A-Za-z]{20,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+/=]{8,}", re.IGNORECASE),
)

REDACTED = "***REDACTED***"


def redact_secrets(text: str, extra_secrets: Iterable[str] = ()) -> str:
    """Scrub known token patterns and explicit secret strings from text."""
    cleaned = text
    for secret in extra_secrets:
        if secret and len(secret) >= 4:
            cleaned = cleaned.replace(secret, REDACTED)
    for pattern in SECRET_PATTERNS:
        if pattern.groups:
            cleaned = pattern.sub(rf"\1{REDACTED}", cleaned)
        else:
            cleaned = pattern.sub(REDACTED, cleaned)
    return cleaned


class SecretRedactingFilter(logging.Filter):
    """Logging filter that redacts secrets from formatted log records."""

    def __init__(self, extra_secrets: Iterable[str] = ()) -> None:
        super().__init__()
        self._extra_secrets = tuple(s for s in extra_secrets if s)

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg, self._extra_secrets)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: redact_secrets(v, self._extra_secrets) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    redact_secrets(a, self._extra_secrets) if isinstance(a, str) else a
                    for a in record.args
                )
        return True


def get_logger(
    name: str,
    *,
    level: str = "INFO",
    extra_secrets: Iterable[str] = (),
) -> logging.Logger:
    """Return a logger configured with secret redaction and consistent formatting."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
        )
        logger.addHandler(handler)

    # Replace any existing SecretRedactingFilter so updated secrets are always honored.
    logger.filters = [f for f in logger.filters if not isinstance(f, SecretRedactingFilter)]
    logger.addFilter(SecretRedactingFilter(extra_secrets=extra_secrets))
    return logger
