"""The file-hash script for the owner's build step."""

from __future__ import annotations

import hashlib

import pytest

from scripts.quality.hash_files import main


def test_it_lists_every_file_once_and_changes_none(tmp_path):
    pypdf = pytest.importorskip("pypdf")
    writer = pypdf.PdfWriter()
    for _ in range(3):
        writer.add_blank_page(width=612, height=792)
    writer.write(tmp_path / "mat.pdf")
    (tmp_path / "cover.png").write_bytes(b"picture")
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    for _ in range(2):  # the list never lists itself
        assert main([str(tmp_path)]) == 0
        lines = (tmp_path / "hash-list.txt").read_text(encoding="utf-8").splitlines()
        assert lines[0].split("\t") == ["name", "bytes", "pages", "sha256"]
        rows = {line.split("\t")[0]: line.split("\t")[1:] for line in lines[1:]}
        assert rows["mat.pdf"][1] == "3" and rows["cover.png"][1] == "-" and len(rows) == 2
        assert all(rows[n][2] == hashlib.sha256(b).hexdigest() for n, b in before.items())
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.name != "hash-list.txt"} == before


def test_it_reports_a_broken_file_and_overwrites_nothing_else(tmp_path):
    (tmp_path / "bad.pdf").write_bytes(b"not a pdf")
    assert main([str(tmp_path)]) == 1
    notes = tmp_path / "notes.txt"
    notes.write_text("mine", encoding="utf-8")
    assert main([str(tmp_path), str(notes)]) == 1
    assert notes.read_text(encoding="utf-8") == "mine"
    assert main([str(tmp_path / "missing")]) == 2
