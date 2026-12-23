"""Documentation checks (SYS-07): document map, banners, links and component coverage."""

from __future__ import annotations

import re
from pathlib import Path

DOC_MAP = "docs/README.md"
OVERVIEW = "docs/architecture/system-overview.md"
BANNER = "> **Historical record.**"
CODE_DIRS = ("core", "services", "integrations")

_FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)
_DIAGRAM = re.compile(r"^```mermaid\n(.*?)^```", re.MULTILINE | re.DOTALL)
# snake_case or CamelCase with two humps.
_CODE_NAME = re.compile(r"\b(?:[a-z]+(?:_[a-z]+)+|(?:[A-Z][a-z]+){2,}[A-Za-z]*)\b")
_LINK = re.compile(r"\]\(([^)\s]+)\)")
_ROW = re.compile(r"^\|[^|]*\]\(([^)]+)\)[^|]*\|\s*(\w+)\s*\|", re.MULTILINE)


def _prose(path: Path) -> str:
    return _FENCE.sub("", path.read_text(encoding="utf-8"))


def _anchors(path: Path) -> set[str]:
    """Heading anchors as GitHub builds them."""
    found: set[str] = set()
    for title in re.findall(r"^#{1,6}\s+(.*)$", _prose(path), re.MULTILINE):
        slug = re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")
        unique, n = slug, 0
        while unique in found:
            n += 1
            unique = f"{slug}-{n}"
        found.add(unique)
    return found


def check_links(root: Path) -> list[str]:
    errors: list[str] = []
    for doc in sorted(root.rglob("*.md")):
        if any(p in {".git", ".venv", "node_modules"} for p in doc.relative_to(root).parts):
            continue
        for link in _LINK.findall(_prose(doc)):
            if re.match(r"[a-z][a-z0-9+.-]*:", link):
                continue
            target, _, anchor = link.partition("#")
            path = (doc.parent / target) if target else doc
            where = doc.relative_to(root).as_posix()
            if not path.exists():
                errors.append(f"{where}: broken link {link}")
            elif anchor and path.suffix == ".md" and anchor not in _anchors(path):
                errors.append(f"{where}: broken anchor {link}")
    return errors


def check_doc_map(root: Path) -> list[str]:
    doc_map = root / DOC_MAP
    if not doc_map.is_file():
        return [f"{DOC_MAP} is missing"]
    status = {
        (doc_map.parent / link).resolve(): value
        for link, value in _ROW.findall(doc_map.read_text(encoding="utf-8"))
    }
    errors: list[str] = []
    for doc in sorted((root / "docs").rglob("*.md")):
        if doc == doc_map:
            continue
        where = doc.relative_to(root).as_posix()
        value = status.get(doc.resolve())
        banner = BANNER in doc.read_text(encoding="utf-8")
        if value not in {"current", "historical"}:
            errors.append(f"{where}: not listed in {DOC_MAP} as current or historical")
        elif value == "historical" and not banner:
            errors.append(f"{where}: historical but has no banner")
        elif value == "current" and banner:
            errors.append(f"{where}: current but has a historical banner")
    return errors


def check_component_coverage(root: Path) -> list[str]:
    overview = root / OVERVIEW
    if not overview.is_file():
        return [f"{OVERVIEW} is missing"]
    text = overview.read_text(encoding="utf-8")
    return [
        f"{OVERVIEW}: does not name {path}"
        for folder in CODE_DIRS
        for source in sorted((root / folder).rglob("*.py"))
        if source.name != "__init__.py"
        and f"`{(path := source.relative_to(root).as_posix())}`" not in text
    ]


def check_diagrams(root: Path, doc: str = OVERVIEW) -> list[str]:
    """Class and function names in the system design's diagrams exist in the code."""
    path = root / doc
    if not path.is_file():
        return []
    source = "\n".join(
        p.read_text(encoding="utf-8")
        for folder in (*CODE_DIRS, "scripts")
        for p in sorted((root / folder).rglob("*.py"))
    )
    defined = set(re.findall(r"\b\w+\b", source))
    names = {
        name
        for block in _DIAGRAM.findall(path.read_text(encoding="utf-8"))
        for name in _CODE_NAME.findall(block)
    }
    return [f"{doc}: diagram names '{n}', which is not in the code" for n in sorted(names - defined)]


def check_docs(root: Path) -> list[str]:
    errors = check_links(root)
    if (root / "docs").is_dir():
        errors += check_doc_map(root) + check_component_coverage(root) + check_diagrams(root)
    return errors
