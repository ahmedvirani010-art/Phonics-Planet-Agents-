"""Unit tests for the Learning Commons MCP stdio-to-Streamable-HTTP bridge."""

import importlib.util
import io
import json
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

REPO_ROOT = Path(__file__).resolve().parents[2]
PLUGIN_DIR = REPO_ROOT / ".agents" / "plugins" / "learning-commons"
BRIDGE_PATH = PLUGIN_DIR / "mcp_bridge.py"


def _load_bridge():
    spec = importlib.util.spec_from_file_location("mcp_bridge", BRIDGE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_plugin_manifests_valid_json():
    plugin_json = json.loads((PLUGIN_DIR / "plugin.json").read_text(encoding="utf-8"))
    mcp_config = json.loads((PLUGIN_DIR / "mcp_config.json").read_text(encoding="utf-8"))

    assert plugin_json["name"] == "learning-commons"
    assert "Learning_Commons" in mcp_config["mcpServers"]
    server = mcp_config["mcpServers"]["Learning_Commons"]
    assert server["command"] == "python3"
    assert server["args"] == [".agents/plugins/learning-commons/mcp_bridge.py"]


def test_post_jsonrpc_parses_sse_response():
    bridge = _load_bridge()
    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.headers = {"Content-Type": "text/event-stream"}
    mock_resp.read.return_value = (
        b'event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"ok":true}}\n\n'
    )
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = lambda s, *args: None

    with patch("urllib.request.urlopen", return_value=mock_resp) as mock_open:
        result = bridge.post_jsonrpc(b'{"jsonrpc":"2.0","id":1,"method":"ping"}', "test-key")

    assert result == ['{"jsonrpc":"2.0","id":1,"result":{"ok":true}}']
    req = mock_open.call_args[0][0]
    assert req.get_header("Authorization") == "Bearer test-key"


def test_post_jsonrpc_handles_202_accepted():
    bridge = _load_bridge()
    mock_resp = MagicMock()
    mock_resp.status = 202
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = lambda s, *args: None

    with patch("urllib.request.urlopen", return_value=mock_resp):
        result = bridge.post_jsonrpc(
            b'{"jsonrpc":"2.0","method":"notifications/initialized"}', "test-key"
        )

    assert result == []


def test_main_handles_parse_error_and_http_error(monkeypatch):
    bridge = _load_bridge()
    stdin = io.StringIO('not-json\n{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n')
    stdout = io.StringIO()
    stderr = io.StringIO()

    monkeypatch.setenv("LCOMMON_API_KEY", "test-key")
    monkeypatch.setattr("sys.stdin", stdin)
    monkeypatch.setattr("sys.stdout", stdout)
    monkeypatch.setattr("sys.stderr", stderr)

    http_err = urllib.error.HTTPError(
        url="https://kg.mcp.learningcommons.org/mcp",
        code=401,
        msg="Unauthorized",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(b"bad token"),
    )
    with patch.object(bridge, "post_jsonrpc", side_effect=http_err):
        bridge.main()

    lines = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
    assert lines[0]["error"]["code"] == -32700
    assert lines[1]["id"] == 2
    assert lines[1]["error"]["code"] == -32000
    assert "HTTP 401: bad token" in lines[1]["error"]["message"]
