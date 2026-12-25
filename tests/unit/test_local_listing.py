"""The local store lists what is there, and nothing hidden or outside it."""

from __future__ import annotations

import pytest

from integrations.google_drive.transport import LocalDirectoryDriveTransport


@pytest.mark.parametrize("prefix,found", [
    ("", ["a/b/1.json", "a/b/2.json", "a/bc/3.json", "top.json"]),
    ("a/b", ["a/b/1.json", "a/b/2.json", "a/bc/3.json"]),
    ("/a/b/", ["a/b/1.json", "a/b/2.json"]),
    ("a\\b\\1", ["a/b/1.json"]),
    ("a/b/1.json", ["a/b/1.json"]),
    ("missing/x", []),
    (".locks/", []),
    ("a/.hidden/y", []),
    ("../outside", []),
    ("a/../../outside/", []),
])
def test_the_local_store_lists_by_prefix(tmp_path, prefix, found):
    root = tmp_path / "store"
    for name in ("top.json", "a/b/1.json", "a/b/2.json", "a/b/.3.json", "a/b/note.txt", "a/bc/3.json",
                 ".locks/x.json", "a/.hidden/y.json"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("{}")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "secret.json").write_text("{}")
    assert LocalDirectoryDriveTransport(root).list_paths(prefix) == found
