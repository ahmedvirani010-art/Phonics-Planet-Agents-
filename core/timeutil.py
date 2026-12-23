"""Canonical UTC timestamp formatting."""

from __future__ import annotations

from datetime import UTC, datetime


def format_iso_utc(dt: datetime) -> str:
    """Format a datetime as canonical UTC ISO-8601 with trailing 'Z'."""
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def utc_now_iso() -> str:
    return format_iso_utc(datetime.now(UTC))
