#!/usr/bin/env python3
"""Minimal zero-dependency MCP stdio-to-Streamable-HTTP bridge for Learning Commons."""

import json
import os
import sys
import urllib.error
import urllib.request

MCP_URL = os.environ.get(
    "LC_MCP_URL", "https://kg.mcp.learningcommons.org/mcp"
)
API_KEY_ENV = "LCOMMON_API_KEY"


def post_jsonrpc(payload_bytes: bytes, api_key: str) -> list[str]:
    req = urllib.request.Request(
        MCP_URL,
        data=payload_bytes,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {api_key}",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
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


def main() -> None:
    api_key = os.environ.get(API_KEY_ENV, "")
    if not api_key:
        sys.stderr.write(f"Error: {API_KEY_ENV} environment variable is not set.\n")
        sys.stderr.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
            continue

        msg_id = msg.get("id")
        try:
            responses = post_jsonrpc(line.encode("utf-8"), api_key)
            for resp_line in responses:
                sys.stdout.write(resp_line + "\n")
                sys.stdout.flush()
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if msg_id is not None:
                err = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {
                        "code": -32000,
                        "message": f"HTTP {exc.code}: {body}",
                    },
                }
                sys.stdout.write(json.dumps(err) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            if msg_id is not None:
                err = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {"code": -32000, "message": str(exc)},
                }
                sys.stdout.write(json.dumps(err) + "\n")
                sys.stdout.flush()


if __name__ == "__main__":
    main()
