"""Etsy Open API v3 read-only integration adapter (Phase 1)."""

from integrations.etsy.adapter import (
    ETSY_LIMITATIONS,
    EtsyHttpResponse,
    EtsyReadOnlyAdapter,
    EtsyTransport,
)

__all__ = [
    "ETSY_LIMITATIONS",
    "EtsyHttpResponse",
    "EtsyReadOnlyAdapter",
    "EtsyTransport",
]
