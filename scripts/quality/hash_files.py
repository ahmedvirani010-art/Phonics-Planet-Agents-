"""List finished files for the file manifest: name, size, pages, SHA-256. Page counts need pypdf.

    python scripts/quality/hash_files.py FOLDER [hash-list.txt]

Reads the files directly in FOLDER and writes one text file. It opens nothing on Drive or the web.
Run it after the last export: a file changed later no longer matches its hash.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path


def _pages(path: Path) -> str:
    if path.suffix.lower() != ".pdf":
        return "-"
    from pypdf import PdfReader

    try:
        return str(len(PdfReader(path).pages))
    except Exception:  # noqa: BLE001 - an unreadable file must show in the list
        return "unreadable"


def hash_list(folder: Path, out: Path) -> list[str]:
    """One tab-separated line per file, in name order. The list itself is left out."""
    files = sorted(p for p in folder.iterdir() if p.is_file() and p.resolve() != out.resolve())
    return [
        f"{p.name}\t{p.stat().st_size}\t{_pages(p)}\t{hashlib.sha256(p.read_bytes()).hexdigest()}"
        for p in files
    ]


def main(argv: list[str]) -> int:
    if len(argv) not in {1, 2} or not Path(argv[0]).is_dir():
        print(__doc__)
        return 2
    folder = Path(argv[0])
    out = Path(argv[1]) if len(argv) == 2 else folder / "hash-list.txt"
    lines = hash_list(folder, out)
    if not lines:
        print(f"No files in {folder}")
        return 1
    if out.exists() and not out.read_text(encoding="utf-8", errors="replace").startswith("name\tbytes\t"):
        print(f"{out} exists and is not a hash list. Nothing written")
        return 1
    out.write_text("\n".join(["name\tbytes\tpages\tsha256", *lines, ""]), encoding="utf-8")
    print(f"{len(lines)} files listed in {out}")
    return 1 if any("\tunreadable\t" in line for line in lines) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
