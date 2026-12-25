"""Check finished PDFs: pages, paper size, fonts, text and file hash. Needs pypdf.

    python scripts/quality/check_files.py manifest.json

manifest.json: {"files": [{"path": "pack.pdf", "pages": 3, "paper": "letter", "text": ["Sam sat."]}]}
Paths are relative to the manifest. This cannot see pictures, layout or print quality: a person
must look at every page and at a test print.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PAPER = {"letter": (612.0, 792.0), "a4": (595.3, 841.9)}
TOLERANCE = 2.0  # points


def _plain(text: str) -> str:
    return "".join(text.replace("’", "'").replace("“", '"').replace("”", '"').split()).casefold()


def _unembedded(page: Any) -> set[str]:
    """Fonts the reader's computer would have to supply."""
    found = set()
    fonts = ((page.get("/Resources") or {}).get("/Font") or {}).values()
    for ref in fonts:
        font = ref.get_object()
        inner = [d.get_object() for d in font.get("/DescendantFonts") or [font]]
        for item in inner:
            descriptor = item.get("/FontDescriptor")
            held = descriptor.get_object() if descriptor else {}
            if font.get("/Subtype") != "/Type3" and not any(
                k in held for k in ("/FontFile", "/FontFile2", "/FontFile3")
            ):
                found.add(str(font.get("/BaseFont", "unnamed")).lstrip("/"))
    return found


def check_file(entry: dict[str, Any], base: Path) -> dict[str, Any]:
    from pypdf import PdfReader

    path = base / entry["path"]
    report: dict[str, Any] = {"path": entry["path"], "problems": []}
    problems = report["problems"]
    if not path.is_file():
        problems.append("file not found")
        return report
    report["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        pages = PdfReader(path).pages
        report["pages"] = len(pages)
        text = _plain("".join(page.extract_text() for page in pages))
        fonts = set().union(*(_unembedded(page) for page in pages))
        sizes = [(float(p.mediabox.width), float(p.mediabox.height)) for p in pages]
    except Exception as exc:  # noqa: BLE001 - an unreadable file is a finding
        problems.append(f"cannot be read as a PDF: {exc}")
        return report
    if len(pages) != entry.get("pages"):
        problems.append(f"has {len(pages)} pages, expected {entry.get('pages')}")
    want = PAPER.get(str(entry.get("paper", "")).lower())
    if want is None:
        problems.append("paper must be 'letter' or 'a4'")
    else:
        wrong = [
            n
            for n, size in enumerate(sizes, 1)
            if any(
                abs(a - b) > TOLERANCE for a, b in zip(sorted(size), sorted(want), strict=True)
            )
        ]
        if wrong:
            problems.append(f"pages {wrong} are not {entry['paper']} size")
    if fonts:
        problems.append(f"fonts not embedded: {', '.join(sorted(fonts))}")
    lines = [line for line in entry.get("text") or [] if _plain(line)]
    if lines and not text:
        problems.append("holds no readable text, so its words cannot be compared")
    else:
        problems += [f"text not found: {line}" for line in lines if _plain(line) not in text]
    return report


def check_manifest(manifest: dict[str, Any], base: Path) -> dict[str, Any]:
    files = [check_file(entry, base) for entry in manifest.get("files") or []]
    return {"files": files, "passed": bool(files) and not any(f["problems"] for f in files)}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: check_files.py <manifest.json>", file=sys.stderr)
        return 2
    path = Path(args[0])
    try:
        report = check_manifest(json.loads(path.read_text(encoding="utf-8")), path.parent)
    except ModuleNotFoundError:
        print("This check needs pypdf: pip install pypdf", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
