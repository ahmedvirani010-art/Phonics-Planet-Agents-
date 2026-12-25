"""Unit tests for the curriculum-sources MCP server. All page content is synthetic."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from core.config import load_config
from core.exceptions import ConfigurationError, PluginError
from integrations.curriculum_sources import ufli
from integrations.curriculum_sources.edreports import EdReportsImports
from integrations.curriculum_sources.server import PROTOCOL_VERSIONS, TOOLS, CurriculumServer
from integrations.plugins.registry import PluginRegistry

REPO_ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = REPO_ROOT / ".agents/plugins/curriculum-sources/server.py"
FULL_HEADER = (
    "Lesson", "Concept", "Slide Deck", "Decodable Passages", "Home Practice Activities",
    "Additional Activities",
)
START = datetime(2026, 1, 1, tzinfo=UTC)


def _page(header, rows) -> str:
    def row(tag, cells):
        return "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>"

    body = row("th", header) + "".join(row("td", r) for r in rows)
    return f"<html><body><h1>Synthetic</h1><table>{body}</table></body></html>"


def _numbered(*lessons) -> str:
    """Rows of (id, concept) with one slide link each."""
    return _page(
        FULL_HEADER,
        [
            (i, f"<b>{c}</b>", f'<a href="https://{ufli.HOST}/x/{i}.pptx">{i}&nbsp;PowerPoint</a>',
             "", "", "")
            for i, c in lessons
        ],
    )


def _section_page(section: str) -> str:
    if section == "a-j":
        return _page(
            ("Lesson", "Slide Deck"),
            [("Getting Ready A", '<a href="https://docs.google.com/presentation/d/x/copy">A</a>')],
        )
    first = section.split("-")[0]
    return _numbered((first, "zq /zq/" if section == "35-41" else "short z review"))


class FakeSite:
    def __init__(self) -> None:
        self.urls: list[str] = []
        self.sleeps: list[float] = []
        self.now = START
        self.error: Exception | None = None
        self.pages: dict[str, str] = {}

    def fetch(self, url: str, timeout: int) -> str:
        self.urls.append(url)
        if self.error:
            raise self.error
        section = url.rstrip("/").rsplit("/", 1)[1]
        return self.pages.get(section) or _section_page(section)

    def index(self, folder: Path) -> ufli.UfliIndex:
        return ufli.UfliIndex(
            folder, timeout=5, fetch=self.fetch, now=lambda: self.now, sleep=self.sleeps.append
        )


@pytest.fixture
def site() -> FakeSite:
    return FakeSite()


def test_parses_full_and_two_column_layouts():
    lesson = ufli.parse_section(_numbered(("35a", "zq /zq/")), "35-41")[0]
    assert (lesson["lesson"], lesson["concept"]) == ("35a", "zq /zq/")
    assert lesson["resources"]["slide_deck"] == [
        {"label": "35a PowerPoint", "url": f"https://{ufli.HOST}/x/35a.pptx"}
    ]
    assert lesson["resources"]["home_practice"] == []

    ready = ufli.parse_section(_section_page("a-j"), "a-j")[0]
    assert (ready["lesson"], ready["concept"]) == ("A", None)


@pytest.mark.parametrize(
    "page",
    [
        "<p>No table</p>",
        _page(("Lesson", "Topic"), [("1", "x")]),
        _page(("Lesson", "Concept", "Concept"), [("1", "x", "x")]),
        _page(("Lesson", "Concept"), []),
        _page(("Lesson", "Concept"), [("1",)]),
        _page(("Lesson", "Concept"), [("1", "")]),
        _page(("Lesson", "Concept"), [("1", "x"), ("1", "y")]),
        _page(("Lesson", "Concept"), [("99", "x")]),
        _page(("Lesson", "Concept"), [("Extra", "x")]),
        _numbered(("1", "x")) + _numbered(("2", "y")),
    ],
)
def test_changed_layout_is_an_error(page):
    with pytest.raises(PluginError):
        ufli.parse_section(page, "1-34")


@pytest.mark.parametrize(
    ("raw", "lesson", "section"),
    [("A", "A", "a-j"), ("getting ready j", "J", "a-j"), ("16", "16", "1-34"),
     ("35A", "35a", "35-41"), ("128", "128", "119-128")],
)
def test_lesson_ids_map_to_sections(raw, lesson, section):
    assert ufli.normalize_lesson_id(raw) == lesson
    assert ufli.section_for(lesson) == section


def test_sections_cover_every_lesson_once():
    numbers = [n for s in ufli.SECTIONS[1:] for n in range(*_bounds(s))]
    assert numbers == list(range(1, 129))


def _bounds(section: str) -> tuple[int, int]:
    low, high = section.split("-")
    return int(low), int(high) + 1


@pytest.mark.parametrize("raw", ["K", "0", "129", "16ab", "", "../1"])
def test_unknown_lessons_are_refused(raw):
    with pytest.raises(PluginError):
        ufli.section_for(ufli.normalize_lesson_id(raw))


def test_get_lesson_reads_one_page_then_the_cache(site, tmp_path):
    first = site.index(tmp_path).get_lesson("35")
    second = site.index(tmp_path).get_lesson("35")
    assert site.urls == ["https://ufli.education.ufl.edu/foundations/toolbox/35-41/"]
    assert first == second
    assert first["stale"] is False
    for key in ("source_url", "retrieved_at", "attribution", "usage_notice"):
        assert first[key]


def test_missing_lesson_names_the_known_ones(site, tmp_path):
    with pytest.raises(PluginError, match="Section 35-41 has: 35"):
        site.index(tmp_path).get_lesson("36")


def test_cache_expires_and_falls_back_to_the_old_copy(site, tmp_path):
    index = site.index(tmp_path)
    index.get_lesson("35")
    site.now = START + ufli.CACHE_TTL + timedelta(seconds=1)
    site.error = PluginError("UFLI returned HTTP 500")
    old = index.get_lesson("35")
    assert old["stale"] is True
    assert "HTTP 500" in old["refresh_error"]
    assert old["retrieved_at"] == START.isoformat(timespec="seconds")

    site.error = None
    assert index.get_lesson("35")["stale"] is False
    assert len(site.urls) == 3


def test_changed_layout_never_replaces_a_good_copy(site, tmp_path):
    index = site.index(tmp_path)
    index.get_lesson("35")
    site.now = START + ufli.CACHE_TTL
    site.pages["35-41"] = "<p>Redesigned</p>"
    old = index.get_lesson("35")
    assert old["stale"] is True
    assert "layout changed" in old["refresh_error"]


@pytest.mark.parametrize("content", ["not json", "{}", '{"version": 0}', "[]"])
def test_damaged_cache_is_fetched_again(site, tmp_path, content):
    (tmp_path / "35-41.json").write_text(content, encoding="utf-8")
    assert site.index(tmp_path).get_lesson("35")["concept"] == "zq /zq/"


def test_find_matches_short_words_whole_and_long_words_by_their_start(site, tmp_path):
    index = site.index(tmp_path)
    found = index.find_lessons("zq")
    assert [m["lesson"] for m in found["matches"]] == ["35"]
    assert found["complete"] is True
    assert index.find_lessons("z", "35-41")["matches"] == []
    assert len(index.find_lessons("SHORT revi")["matches"]) == 13
    assert index.find_lessons("eview")["matches"] == []
    assert len(site.urls) == 15
    assert site.sleeps == [ufli.REQUEST_GAP_SECONDS] * 14


def test_find_reports_sections_it_could_not_read(site, tmp_path):
    site.pages["1-34"] = "<p>Redesigned</p>"
    found = site.index(tmp_path).find_lessons("zq")
    assert [m["lesson"] for m in found["matches"]] == ["35"]
    assert found["complete"] is False
    assert [f["section"] for f in found["unavailable_sections"]] == ["1-34"]


def test_unreachable_site_is_tried_once(site, tmp_path):
    site.error = ufli.SourceUnreachableError("Could not reach UFLI")
    with pytest.raises(PluginError, match="Could not reach"):
        site.index(tmp_path).find_lessons("zq")
    assert len(site.urls) == 1


def test_expired_cache_is_used_after_one_failed_request(site, tmp_path):
    index = site.index(tmp_path)
    index.find_lessons("zq")
    site.urls.clear()
    site.now = START + ufli.CACHE_TTL
    site.error = ufli.SourceUnreachableError("Could not reach UFLI")
    found = index.find_lessons("zq")
    assert found["matches"][0]["stale"] is True
    assert found["complete"] is True
    assert len(site.urls) == 1


def test_edreports_lists_saved_pages_and_reports_no_ratings(tmp_path):
    imports = EdReportsImports(tmp_path / "edreports")
    assert imports.list_imports()["imports"] == []
    (tmp_path / "edreports").mkdir()
    (tmp_path / "edreports" / "demo.html").write_text(
        "<title>Demo &amp; Report</title><svg><title>icon</title></svg>", encoding="utf-8"
    )
    (tmp_path / "edreports" / "notes.txt").write_text("x", encoding="utf-8")
    (entry,) = imports.list_imports()["imports"]
    assert (entry["import_id"], entry["title"]) == ("demo.html", "Demo & Report")
    assert entry["parse_status"] == "not_configured"
    with pytest.raises(PluginError, match="not configured"):
        imports.get_report("demo.html")
    with pytest.raises(PluginError, match="No saved EdReports page"):
        imports.get_report("other.html")


def _server(site: FakeSite, folder: Path) -> CurriculumServer:
    return CurriculumServer(site.index(folder / "ufli"), EdReportsImports(folder / "edreports"))


def _ask(server: CurriculumServer, method: str, params=None, msg_id=1):
    message = {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}}
    return server.handle(json.dumps(message))


def test_initialize_negotiates_the_protocol_version(site, tmp_path):
    server = _server(site, tmp_path)
    old = _ask(server, "initialize", {"protocolVersion": "2024-11-05"})["result"]
    assert old["protocolVersion"] == "2024-11-05"
    new = _ask(server, "initialize", {"protocolVersion": "2099-01-01"})["result"]
    assert new["protocolVersion"] == PROTOCOL_VERSIONS[0]
    assert _ask(server, "ping")["result"] == {}


def test_every_tool_is_listed_read_only_and_answers(site, tmp_path):
    server = _server(site, tmp_path)
    tools = _ask(server, "tools/list")["result"]["tools"]
    assert [t["name"] for t in tools] == [t["name"] for t in TOOLS]
    assert all(t["annotations"]["readOnlyHint"] for t in tools)

    arguments = {
        "ufli_find_lessons": {"query": "zq", "section": "35-41"},
        "ufli_get_lesson": {"lesson": "35"},
        "edreports_list_imports": {},
        "edreports_get_report": {"import_id": "none"},
    }
    for name, args in arguments.items():
        result = _ask(server, "tools/call", {"name": name, "arguments": args})["result"]
        assert result["isError"] is (name == "edreports_get_report")
        if not result["isError"]:
            assert json.loads(result["content"][0]["text"]) == result["structuredContent"]


@pytest.mark.parametrize(
    ("line", "code"),
    [
        ("not json", -32700),
        ("[]", -32600),
        ('{"id": 1, "method": "ping"}', -32600),
        ('{"jsonrpc": "2.0", "id": 1}', -32600),
        ('{"jsonrpc": "2.0", "id": 1, "method": "ping", "params": [1]}', -32600),
        ('{"jsonrpc": "2.0", "id": 1, "method": "nope"}', -32601),
        ('{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "x"}}', -32602),
    ],
)
def test_protocol_errors(site, tmp_path, line, code):
    assert _server(site, tmp_path).handle(line)["error"]["code"] == code


@pytest.mark.parametrize(
    "arguments", [{}, {"lesson": 5}, {"lesson": ""}, {"lesson": "1", "more": 1}, ["1"]]
)
def test_bad_arguments_are_tool_errors(site, tmp_path, arguments):
    params = {"name": "ufli_get_lesson", "arguments": arguments}
    result = _ask(_server(site, tmp_path), "tools/call", params)["result"]
    assert result["isError"] is True
    assert "Invalid arguments" in result["content"][0]["text"]


def test_unexpected_failure_does_not_stop_the_server(site, tmp_path, capsys):
    site.error = RuntimeError("boom")
    stdin = io.StringIO(
        '{"jsonrpc":"2.0","method":"notifications/initialized"}\n\n'
        '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":'
        '{"name":"ufli_get_lesson","arguments":{"lesson":"35"}}}\n'
        '{"jsonrpc":"2.0","id":2,"method":"ping"}\n'
    )
    stdout = io.StringIO()
    _server(site, tmp_path).serve(stdin, stdout)
    failed, pong = (json.loads(line) for line in stdout.getvalue().splitlines())
    assert failed["error"] == {"code": -32603, "message": "Internal error"}
    assert pong == {"jsonrpc": "2.0", "id": 2, "result": {}}
    assert "boom" in capsys.readouterr().err


def test_launcher_runs_from_any_folder(tmp_path):
    done = subprocess.run(
        [sys.executable, str(LAUNCHER)],
        input='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n',
        capture_output=True, text=True, timeout=60, cwd=tmp_path, check=True,
        env={**os.environ, "PP_CURRICULUM_DATA_DIR": str(tmp_path / "data")},
    )
    assert len(json.loads(done.stdout)["result"]["tools"]) == len(TOOLS)


def test_registered_as_plugin_and_in_claude_code():
    plugin = PluginRegistry.from_directory().get("curriculum-sources")
    project = json.loads((REPO_ROOT / ".mcp.json").read_text(encoding="utf-8"))
    entry = project["mcpServers"]["curriculum-sources"]
    assert (entry["command"], tuple(entry["args"])) == (
        plugin.servers[0].command, plugin.servers[0].args
    )
    assert REPO_ROOT / entry["args"][0] == LAUNCHER


def test_data_folder_setting(tmp_path):
    folder = tmp_path / "data"
    config = load_config(env={"PP_CURRICULUM_DATA_DIR": str(folder)})
    assert config.curriculum_data_dir == folder.resolve()
    assert load_config(env={}).curriculum_data_dir.is_absolute()
    for bad in ("relative/folder", str(REPO_ROOT / "outputs")):
        with pytest.raises(ConfigurationError, match="PP_CURRICULUM_DATA_DIR"):
            load_config(env={"PP_CURRICULUM_DATA_DIR": bad})


@pytest.mark.parametrize("query", ["magic e", "Magic-E", "  SILENT   e ", "VCe", "cvce"])
def test_alias_adds_its_lessons(site, tmp_path, query):
    site.pages["54-62"] = _numbered(("54", "a_e /x/"), ("55", "i_e /x/"))
    found = site.index(tmp_path).find_lessons(query, "54-62")
    assert [m["lesson"] for m in found["matches"]] == ["54", "55"]
    assert found["matched_alias"]


def test_alias_needs_the_whole_query(site, tmp_path):
    site.pages["54-62"] = _numbered(("54", "a_e /x/"))
    found = site.index(tmp_path).find_lessons("magic e words", "54-62")
    assert found["matches"] == []
    assert found["matched_alias"] is None


def test_alias_lessons_exist():
    for lessons in ufli.ALIASES.values():
        assert all(1 <= int(lesson) <= 128 for lesson in lessons)
