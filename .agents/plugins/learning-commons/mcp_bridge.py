#!/usr/bin/env python3
"""Minimal zero-dependency MCP stdio-to-Streamable-HTTP bridge for Learning Commons.

Owner: owner
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass

DEFAULT_MCP_URL = "https://kg.mcp.learningcommons.org/mcp"
DEFAULT_TIMEOUT_SECONDS = 30
API_KEY_ENV = "LCOMMON_API_KEY"
MCP_URL = os.environ.get("LC_MCP_URL", DEFAULT_MCP_URL)

_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+/=]{4,}", re.IGNORECASE)
_REDACTED = "***REDACTED***"


@dataclass(frozen=True)
class BridgeConfig:
    """Runtime configuration for the Learning Commons MCP bridge."""

    mcp_url: str
    timeout_seconds: int
    api_key: str


def get_bridge_config() -> BridgeConfig:
    """Read bridge configuration at runtime with validated defaults."""
    url = os.environ.get("LC_MCP_URL", DEFAULT_MCP_URL).strip() or DEFAULT_MCP_URL
    raw_timeout = os.environ.get("PP_MCP_TIMEOUT_SECONDS", "").strip()
    timeout = DEFAULT_TIMEOUT_SECONDS
    if raw_timeout:
        try:
            parsed = int(raw_timeout)
            if 1 <= parsed <= 300:
                timeout = parsed
        except ValueError:
            timeout = DEFAULT_TIMEOUT_SECONDS
    api_key = os.environ.get(API_KEY_ENV, "").strip()
    return BridgeConfig(mcp_url=url, timeout_seconds=timeout, api_key=api_key)


def scrub_secret(text: str, api_key: str = "") -> str:
    """Prevent API keys or Bearer tokens from appearing in stderr or JSON-RPC error payloads."""
    cleaned = text
    if api_key:
        cleaned = cleaned.replace(api_key, _REDACTED)
    return _BEARER_RE.sub(rf"\1{_REDACTED}", cleaned)


def post_jsonrpc(
    payload_bytes: bytes,
    api_key: str,
    *,
    mcp_url: str | None = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> list[str]:
    target_url = mcp_url or os.environ.get("LC_MCP_URL", MCP_URL)
    req = urllib.request.Request(
        target_url,
        data=payload_bytes,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {api_key}",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
        if resp.status == 202:
            return []
        content_type = resp.headers.get("Content-Type", "")
        raw = resp.read().decode("utf-8", errors="replace")
        if not raw.strip():
            return []
        if "text/event-stream" in content_type:
            messages = []
            for line in raw.splitlines():
                if line.startswith("data:"):
                    data = line[5:].strip()
                    if data:
                        messages.append(data)
            return messages
        return [raw.strip()]


def _write_jsonrpc_error(msg_id: object, code: int, message: str) -> None:
    err = {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": code, "message": message},
    }
    sys.stdout.write(json.dumps(err) + "\n")
    sys.stdout.flush()


def main() -> None:
    cfg = get_bridge_config()
    if not cfg.api_key:
        sys.stderr.write(f"Error: {API_KEY_ENV} environment variable is not set.\n")
        sys.stderr.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            _write_jsonrpc_error(None, -32700, f"Parse error: {exc}")
            continue

        msg_id = msg.get("id")
        try:
            responses = post_jsonrpc(
                line.encode("utf-8"),
                cfg.api_key,
                mcp_url=cfg.mcp_url,
                timeout_seconds=cfg.timeout_seconds,
            )
            for resp_line in responses:
                sys.stdout.write(resp_line + "\n")
                sys.stdout.flush()
        except urllib.error.HTTPError as exc:
            body = scrub_secret(exc.read().decode("utf-8", errors="replace"), cfg.api_key)
            if msg_id is not None:
                _write_jsonrpc_error(msg_id, -32000, f"HTTP {exc.code}: {body}")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if msg_id is not None:
                _write_jsonrpc_error(
                    msg_id, -32000, scrub_secret(f"Connection error: {exc}", cfg.api_key)
                )


if __name__ == "__main__":
    main()
