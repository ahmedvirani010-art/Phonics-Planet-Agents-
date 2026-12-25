"""EdReports pages that the owner saved from a browser.

EdReports' terms forbid spiders and robots, so this module makes no network request.
Terms: https://edreports.org/privacy
"""

from __future__ import annotations

from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from core.exceptions import PhonicsPlanetError, PluginError
from services.content_safety import inspect_external_content

MAX_BYTES = 20_000_000
SUFFIXES = (".html", ".htm")
ATTRIBUTION = "EdReports.org"
USAGE_NOTICE = (
    "Internal research only. Do not sell EdReports materials, include them in other works or "
    "publish altered copies. Cite EdReports and link to the report. Automated access to the site "
    "is not allowed. Terms: https://edreports.org/privacy"
)
# No report parser yet: it needs one saved page to learn the layout from.
PARSE_STATUS = "not_configured"


class _TitleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._state = 0  # 0 before, 1 inside, 2 after the first <title>

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "title" and self._state == 0:
            self._state = 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "title" and self._state == 1:
            self._state = 2

    def handle_data(self, data: str) -> None:
        if self._state == 1:
            self.title += data


def _read_title(path: Path) -> str | None:
    if path.stat().st_size > MAX_BYTES:
        raise PluginError(f"Saved page is larger than {MAX_BYTES} bytes")
    parser = _TitleParser()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    title = " ".join(parser.title.split())
    return inspect_external_content(title, path.name) or None


class EdReportsImports:
    """Saved report pages in one folder. The file name is the import ID."""

    def __init__(self, import_dir: Path) -> None:
        self._dir = import_dir

    def _files(self) -> dict[str, Path]:
        if not self._dir.is_dir():
            return {}
        return {
            p.name: p
            for p in sorted(self._dir.iterdir())
            if p.suffix.lower() in SUFFIXES and p.is_file() and not p.is_symlink()
        }

    def list_imports(self) -> dict[str, Any]:
        imports = []
        for import_id, path in self._files().items():
            entry: dict[str, Any] = {
                "import_id": import_id,
                "title": None,
                "imported_at": datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat(
                    timespec="seconds"
                ),
                "parse_status": PARSE_STATUS,
            }
            try:
                entry["title"] = _read_title(path)
            except (PhonicsPlanetError, OSError) as exc:
                entry.update(parse_status="error", error=str(exc))
            imports.append(entry)
        return {
            "import_folder": str(self._dir),
            "imports": imports,
            "attribution": ATTRIBUTION,
            "usage_notice": USAGE_NOTICE,
        }

    def get_report(self, import_id: str) -> dict[str, Any]:
        # Only names found in the folder resolve, so a path in the ID cannot escape it.
        if import_id not in self._files():
            raise PluginError(
                f"No saved EdReports page '{import_id}'. Save the report page as HTML in {self._dir}"
            )
        raise PluginError(
            "The EdReports report parser is not configured yet. It needs a saved report page to "
            "be built from. No ratings were read."
        )
