"""UFLI Foundations Toolbox lesson index.

Reads the 15 public toolbox pages and keeps lesson numbers, concepts and links.
It never downloads slides, passages or other files, and never reads the manual.
Usage terms: https://ufli.education.ufl.edu/copyright/
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from core.exceptions import PhonicsPlanetError, PluginError
from services.content_safety import inspect_external_content

HOST = "ufli.education.ufl.edu"
TOOLBOX_PATH = "/foundations/toolbox/"
SECTIONS = (
    "a-j", "1-34", "35-41", "42-53", "54-62", "63-68", "69-76", "77-83", "84-88", "89-94",
    "95-98", "99-106", "107-110", "111-118", "119-128",
)
ALLOWED_PATHS = frozenset(f"{TOOLBOX_PATH}{s}{end}" for s in SECTIONS for end in ("", "/"))
LINK_HOSTS = frozenset({HOST, "docs.google.com", "drive.google.com"})
USER_AGENT = "curriculum-sources-mcp/1.0"
MAX_BYTES = 2_000_000
CACHE_TTL = timedelta(days=7)
REQUEST_GAP_SECONDS = 2.0
CACHE_VERSION = 1

ATTRIBUTION = "University of Florida Literacy Institute (UFLI), UFLI Foundations Toolbox"
USAGE_NOTICE = (
    "Internal research only. Do not copy, alter, repost or sell UFLI materials, and do not use "
    "manual content. UFLI asks for written authorization for any use of its content or name. "
    "Original products must state that they contain only original content and are not created or "
    "endorsed by UFLI. Say 'created to align with UFLI's scope and sequence', never "
    "'UFLI-aligned'. Terms: https://ufli.education.ufl.edu/copyright/"
)

# Page header -> output field. Any other header means the layout changed.
COLUMNS = {
    "lesson": "lesson",
    "concept": "concept",
    "slide deck": "slide_deck",
    "decodable passages": "decodable_passages",
    "home practice activities": "home_practice",
    "additional activities": "additional_activities",
}
RESOURCE_FIELDS = ("slide_deck", "decodable_passages", "home_practice", "additional_activities")
_LESSON_ID = re.compile(r"(?:getting ready )?([a-j]|[1-9]\d{0,2}[a-z]?)", re.IGNORECASE)
_TOKEN_SPLIT = re.compile(r"[\s,;:/()]+")


# Teacher terms that UFLI's concept text does not use. The grouping is ours, not UFLI's.
_ALIAS_GROUPS: tuple[tuple[tuple[str, ...], tuple[int, ...]], ...] = (
    (("magic e", "silent e", "vce", "cvce"), (*range(54, 63),)),
    (("digraph", "digraphs"), (*range(44, 54),)),
    (("r controlled", "bossy r"), (*range(77, 84),)),
    (("vowel team", "vowel teams"), (*range(84, 95),)),
    (("diphthong", "diphthongs"), (*range(95, 98),)),
    (("silent letters",), (98, 118)),
    (("prefix", "prefixes"), (103, 104, 105, 127)),
    (("suffix", "suffixes"), (*range(99, 103), *range(119, 127))),
)
ALIASES = {term: frozenset(map(str, ids)) for terms, ids in _ALIAS_GROUPS for term in terms}


class SourceUnreachableError(PluginError):
    """The site could not be reached at all, so further requests are pointless."""


class _TableParser(HTMLParser):
    """Collect tables as rows of (text, links) cells."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[dict[str, Any]]]] = []
        self._depth = 0
        self._cell: dict[str, Any] | None = None
        self._link: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self._depth += 1
            if self._depth > 1:
                raise PluginError("UFLI page layout changed: nested table")
            self.tables.append([])
        elif not self._depth:
            return
        elif tag == "tr":
            self.tables[-1].append([])
        elif tag in ("td", "th"):
            if not self.tables[-1]:
                raise PluginError("UFLI page layout changed: cell outside a row")
            self._cell = {"text": "", "links": []}
            self.tables[-1][-1].append(self._cell)
        elif tag == "a" and self._cell is not None:
            self._link = {"label": "", "url": dict(attrs).get("href") or ""}
            self._cell["links"].append(self._link)
        elif tag == "br" and self._cell is not None:
            self._cell["text"] += " "

    def handle_endtag(self, tag: str) -> None:
        if tag == "table" and self._depth:
            self._depth -= 1
        elif tag in ("td", "th"):
            self._cell = self._link = None
        elif tag == "a":
            self._link = None

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell["text"] += data
        if self._link is not None:
            self._link["label"] += data


def _squash(text: str) -> str:
    return " ".join(text.split())


def normalize_lesson_id(raw: str) -> str:
    """'Getting Ready A' -> 'A', '35A' -> '35a'."""
    match = _LESSON_ID.fullmatch(_squash(raw))
    if match is None:
        raise PluginError(f"Unknown UFLI lesson '{raw}'. Use A to J, or 1 to 128 such as 16 or 35a")
    value = match.group(1)
    return value.upper() if value.isalpha() else value.lower()


def section_for(lesson: str) -> str:
    """Section whose range holds a normalized lesson ID."""
    if lesson.isalpha():
        return "a-j"
    number = int(re.match(r"\d+", lesson).group())  # type: ignore[union-attr]
    for section in SECTIONS[1:]:
        low, high = (int(part) for part in section.split("-"))
        if low <= number <= high:
            return section
    raise PluginError(f"UFLI lesson '{lesson}' is out of range (1 to 128)")


def section_url(section: str) -> str:
    return f"https://{HOST}{TOOLBOX_PATH}{section}/"


def _clean_link(url: str) -> str | None:
    """Return an https link to a known host, or None. Unwraps Outlook safe links."""
    if not url.strip():
        return None
    parts = urllib.parse.urlsplit(urllib.parse.urljoin(f"https://{HOST}/", url.strip()))
    if (parts.hostname or "").endswith(".safelinks.protection.outlook.com"):
        target = urllib.parse.parse_qs(parts.query).get("url", [""])[0]
        parts = urllib.parse.urlsplit(target)
    if parts.scheme not in ("https", "http") or parts.hostname not in LINK_HOSTS:
        return None
    return urllib.parse.urlunsplit(("https", parts.hostname, parts.path, parts.query, ""))


def parse_section(page: str, section: str) -> list[dict[str, Any]]:
    """Parse one toolbox page. Raises PluginError when the layout is not the known one."""
    parser = _TableParser()
    parser.feed(page)
    parser.close()
    tables = [
        t for t in parser.tables if t and t[0] and _squash(t[0][0]["text"]).lower() == "lesson"
    ]
    if len(tables) != 1:
        raise PluginError(
            f"UFLI page layout changed: section '{section}' has {len(tables)} lesson tables"
        )
    header, *rows = tables[0]
    names = [_squash(cell["text"]).lower() for cell in header]
    unknown = [n for n in names if n not in COLUMNS]
    if unknown or len(set(names)) != len(names):
        raise PluginError(f"UFLI page layout changed: section '{section}' headers {names}")
    fields = [COLUMNS[n] for n in names]
    if not rows:
        raise PluginError(f"UFLI page layout changed: section '{section}' has no lessons")

    lessons: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if len(row) != len(fields):
            raise PluginError(f"UFLI page layout changed: uneven row in section '{section}'")
        cells = dict(zip(fields, row, strict=True))
        lesson = normalize_lesson_id(cells["lesson"]["text"])
        if lesson in seen or section_for(lesson) != section:
            raise PluginError(f"UFLI page layout changed: lesson '{lesson}' in '{section}'")
        seen.add(lesson)
        concept = _squash(cells["concept"]["text"]) if "concept" in cells else None
        if concept == "":
            raise PluginError(f"UFLI page layout changed: lesson '{lesson}' has no concept")
        resources: dict[str, list[dict[str, str]]] = {}
        for field in RESOURCE_FIELDS:
            links = cells[field]["links"] if field in cells else []
            resources[field] = [
                {"label": _squash(link["label"]), "url": url}
                for link in links
                if _squash(link["label"]) and (url := _clean_link(link["url"]))
            ]
        lessons.append({"lesson": lesson, "concept": concept, "resources": resources})
    inspect_external_content(json.dumps(lessons, ensure_ascii=False), section_url(section))
    return lessons


def check_url(url: str) -> str:
    """Allow only the 15 toolbox pages."""
    parts = urllib.parse.urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.netloc != HOST
        or parts.path not in ALLOWED_PATHS
        or parts.query
    ):
        raise PluginError(f"Refused URL outside the UFLI toolbox pages: {url}")
    return url


class _CheckedRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_page(url: str, timeout: int) -> str:
    """GET one toolbox page."""
    request = urllib.request.Request(
        check_url(url), headers={"User-Agent": USER_AGENT, "Accept": "text/html"}
    )
    opener = urllib.request.build_opener(_CheckedRedirects)
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise PluginError(f"UFLI returned HTTP {exc.code} for {url}") from exc
    except OSError as exc:
        raise SourceUnreachableError(f"Could not reach UFLI: {exc}") from exc
    if len(raw) > MAX_BYTES:
        raise PluginError(f"UFLI page is larger than {MAX_BYTES} bytes: {url}")
    return raw.decode("utf-8", errors="replace")


def _tokens(text: str) -> set[str]:
    found = set()
    for token in _TOKEN_SPLIT.split(text.casefold()):
        found |= {token, token.strip("-")}
    return found - {""}


def _matches(word: str, tokens: set[str]) -> bool:
    """Whole match, or the start of a word when the query has 3 letters or more."""
    return word in tokens or (len(word) > 2 and any(t.startswith(word) for t in tokens))


class UfliIndex:
    """Lesson lookups over a polite on-disk cache."""

    def __init__(
        self,
        cache_dir: Path,
        *,
        timeout: int,
        fetch: Callable[[str, int], str] = fetch_page,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._cache_dir = cache_dir
        self._timeout = timeout
        self._fetch = fetch
        self._now = now
        self._sleep = sleep
        self._fetched_before = False

    def _read_cache(self, section: str) -> dict[str, Any] | None:
        try:
            data = json.loads((self._cache_dir / f"{section}.json").read_text(encoding="utf-8"))
            if data["version"] != CACHE_VERSION or not data["lessons"]:
                return None
            if datetime.fromisoformat(data["retrieved_at"]).tzinfo is None:
                return None
            return data
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def _write_cache(self, section: str, data: dict[str, Any]) -> None:
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        handle, name = tempfile.mkstemp(dir=self._cache_dir, suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                json.dump(data, out, ensure_ascii=False)
            os.replace(name, self._cache_dir / f"{section}.json")
        except OSError:
            Path(name).unlink(missing_ok=True)
            raise

    def _load(self, section: str, *, offline: str | None = None) -> dict[str, Any]:
        """Return a section. `offline` holds the reason not to try the network."""
        cached = self._read_cache(section)
        if cached:
            age = self._now() - datetime.fromisoformat(cached["retrieved_at"])
            if timedelta(0) <= age < CACHE_TTL:
                return {**cached, "stale": False}
        try:
            if offline:
                raise SourceUnreachableError(offline)
            if self._fetched_before:
                self._sleep(REQUEST_GAP_SECONDS)
            self._fetched_before = True
            lessons = parse_section(self._fetch(section_url(section), self._timeout), section)
        except PhonicsPlanetError as exc:
            if cached is None:
                raise
            unreachable = isinstance(exc, SourceUnreachableError)
            return {**cached, "stale": True, "refresh_error": str(exc), "unreachable": unreachable}
        data = {
            "version": CACHE_VERSION,
            "retrieved_at": self._now().isoformat(timespec="seconds"),
            "lessons": lessons,
        }
        self._write_cache(section, data)
        return {**data, "stale": False}

    @staticmethod
    def _source(section: str, data: dict[str, Any]) -> dict[str, Any]:
        source = {
            "source_url": section_url(section),
            "retrieved_at": data["retrieved_at"],
            "stale": data["stale"],
        }
        if data.get("refresh_error"):
            source["refresh_error"] = data["refresh_error"]
        return source

    def get_lesson(self, lesson: str) -> dict[str, Any]:
        wanted = normalize_lesson_id(lesson)
        section = section_for(wanted)
        data = self._load(section)
        for entry in data["lessons"]:
            if entry["lesson"] == wanted:
                return {
                    **entry,
                    "section": section,
                    **self._source(section, data),
                    "attribution": ATTRIBUTION,
                    "usage_notice": USAGE_NOTICE,
                }
        known = ", ".join(e["lesson"] for e in data["lessons"])
        raise PluginError(f"UFLI has no lesson '{wanted}'. Section {section} has: {known}")

    def find_lessons(self, query: str, section: str | None = None) -> dict[str, Any]:
        """Lessons whose concept holds every query word, plus those of a matching alias."""
        words = {w.strip("-") or w for w in _TOKEN_SPLIT.split(query.casefold()) if w}
        if not words:
            raise PluginError("Query needs at least one letter or number")
        term = " ".join(query.casefold().replace("-", " ").replace("_", " ").split())
        aliased = ALIASES.get(term, frozenset())
        matches: list[dict[str, Any]] = []
        failed: list[dict[str, str]] = []
        offline: str | None = None
        for name in (section,) if section else SECTIONS:
            try:
                data = self._load(name, offline=offline)
            except PhonicsPlanetError as exc:
                if isinstance(exc, SourceUnreachableError):
                    offline = offline or str(exc)
                failed.append({"section": name, "error": str(exc)})
                continue
            if data.get("unreachable"):
                offline = offline or data["refresh_error"]
            for entry in data["lessons"]:
                tokens = _tokens(entry["concept"] or "")
                if entry["lesson"] in aliased or all(_matches(w, tokens) for w in words):
                    matches.append(
                        {
                            "lesson": entry["lesson"],
                            "concept": entry["concept"],
                            "section": name,
                            **self._source(name, data),
                        }
                    )
        if failed and len(failed) == (1 if section else len(SECTIONS)):
            raise PluginError(failed[0]["error"])
        return {
            "query": query,
            "matched_alias": term if aliased else None,
            "matches": matches,
            "complete": not failed,
            "unavailable_sections": failed,
            "attribution": ATTRIBUTION,
            "usage_notice": USAGE_NOTICE,
        }
