"""SYS-07: break a copy of the real docs, expect a named failure."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from core.config import REPO_ROOT
from core.doc_integrity import BANNER, OVERVIEW, check_docs


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(
        REPO_ROOT,
        tmp_path,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "node_modules"),
    )
    return tmp_path


def test_diagram_naming_missing_code_is_reported(repo: Path) -> None:
    edit(repo / OVERVIEW, "WR[WorkflowRunner]", "WR[WorkflowJogger]")
    assert any("diagram names 'WorkflowJogger'" in e for e in check_docs(repo))


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_repository_docs_pass() -> None:
    assert check_docs(REPO_ROOT) == []


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("(./adr-0001-memory-architecture.md)", "(./gone.md)", "broken link ./gone.md"),
        ("(../README.md)", "(../README.md#nowhere)", "broken anchor ../README.md#nowhere"),
        ("`services/writer_lock.py`", "writer lock", "does not name services/writer_lock.py"),
    ],
)
def test_broken_overview_fails(repo: Path, old: str, new: str, expected: str) -> None:
    edit(repo / OVERVIEW, old, new)
    assert any(expected in e for e in check_docs(repo))


def test_unlisted_document_fails(repo: Path) -> None:
    (repo / "docs" / "stray.md").write_text("# Stray\n", encoding="utf-8")
    assert any("docs/stray.md: not listed" in e for e in check_docs(repo))


def test_historical_document_needs_banner(repo: Path) -> None:
    doc = repo / "docs/architecture/mem-01-current-state-inventory.md"
    edit(doc, BANNER, "> Note.")
    assert any("historical but has no banner" in e for e in check_docs(repo))


def test_current_document_must_not_have_banner(repo: Path) -> None:
    doc = repo / "docs/architecture/wiki-page-templates.md"
    doc.write_text(doc.read_text(encoding="utf-8") + f"\n{BANNER}\n", encoding="utf-8")
    assert any("current but has a historical banner" in e for e in check_docs(repo))


def test_link_inside_code_fence_is_ignored(repo: Path) -> None:
    doc = repo / "docs/architecture/wiki-page-templates.md"
    doc.write_text(
        doc.read_text(encoding="utf-8") + "\n```\n[x](./gone.md)\n```\n", encoding="utf-8"
    )
    assert check_docs(repo) == []
