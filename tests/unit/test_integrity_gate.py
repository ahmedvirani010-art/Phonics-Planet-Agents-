"""SYS-05: break a copy of the repository, expect the rule, the file and the exit code."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from core.config import REPO_ROOT
from scripts.validation.validate_repo import collect, main

EXCEPTIONS = "governance/integrity-exceptions.yaml"
# Built at run time so this file holds nothing the gate matches.
FAKE_TOKEN = "github_" + "pat_" + "a" * 50
REMOVED_NAME = "extract_" + "frontmatter"
ORPHAN_MODULE = "services/{}.py".format("extra")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(
        REPO_ROOT,
        tmp_path / "repo",
        ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "node_modules", ".*_cache", "outputs"),
    )
    return tmp_path / "repo"


def write(repo: Path, name: str, text: str) -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def append(repo: Path, name: str, text: str) -> None:
    write(repo, name, (repo / name).read_text(encoding="utf-8") + text)


def hits(repo: Path, rule: str) -> list[str]:
    return [f.path for f in collect(repo) if f.rule == rule and not f.waived]


def exception(rule: str, subject: str, review_by: str = "2999-01-01") -> str:
    return (
        f"  - {{kind: finding, rule: {rule}, subject: {subject}, owner: owner,\n"
        f"     review_by: {review_by}, reason: Test.}}\n"
    )


def test_repository_passes_with_nothing_open() -> None:
    open_findings = [
        f for f in collect(REPO_ROOT)
        if not f.waived and f.severity in {"critical", "high", "medium"}
    ]
    assert open_findings == []


@pytest.mark.parametrize(
    ("name", "text", "rule"),
    [
        ("services/bad.py", f"TOKEN = '{FAKE_TOKEN}'\n", "PP001"),
        (".env.production", "A=1\n", "PP002"),
        ("broken.yaml", "a: [\n", "PP101"),
        ("schemas/bad.schema.json", "{", "PP102"),
        ("services/bad.py", "def (\n", "PP306"),
        ("services/bad.py", "from services.nope import x\n", "PP301"),
        ("services/bad.py", "import requests\n", "PP304"),
        ("services/bad.py", f"def {REMOVED_NAME}():\n    pass\n", "PP305"),
        ("integrations/google_drive/exceptions.py", "\n", "PP305"),
        ("docs/stray.md", "# Stray\n", "PP303"),
        (".agents/plugins/bad/plugin.json", "{}", "PP203"),
    ],
)
def test_blocking_rule(repo: Path, name: str, text: str, rule: str) -> None:
    write(repo, name, text)
    assert any(name.startswith(p) for p in hits(repo, rule))
    assert main(["--root", str(repo)]) == 1


def test_env_example_secret_is_blocked_and_not_printed(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    append(repo, ".env.example", "OTHER_API_KEY=hunter2value\n")
    assert hits(repo, "PP002") == [".env.example"]
    assert main(["--root", str(repo), "--format", "json"]) == 1
    assert "hunter2value" not in capsys.readouterr().out


def test_duplicate_schema_id(repo: Path) -> None:
    source = next(iter(sorted((repo / "schemas").glob("*.schema.json"))))
    shutil.copy(source, repo / "schemas" / "zz-copy.schema.json")
    assert hits(repo, "PP104") == ["schemas/zz-copy.schema.json"]


@pytest.mark.parametrize(
    ("name", "old", "new", "rule", "path"),
    [
        ("agents/seo-marketplace/IDENTITY.md", "status:", "state:", "PP201",
         "agents/seo-marketplace"),
        ("workflows/end-to-end-product-pipeline.yaml", "orchestrator: ", "orchestrator: x-",
         "PP202", "workflows/end-to-end-product-pipeline.yaml"),
        ("skills/shared/task-delegation/SKILL.md", "version:", "release:", "PP203", "skills"),
        ("governance/permission-contract.yaml", "  - financial_expenditure\n", "", "PP205",
         "governance/permission-contract.yaml"),
    ],
)
def test_component_rule(
    repo: Path, name: str, old: str, new: str, rule: str, path: str
) -> None:
    text = (repo / name).read_text(encoding="utf-8")
    assert old in text
    write(repo, name, text.replace(old, new, 1))
    assert any(p.startswith(path) for p in hits(repo, rule))


def test_broken_registry_says_what_was_skipped(repo: Path) -> None:
    (repo / "agents/seo-marketplace/SOUL.md").unlink()
    assert any("were skipped" in f.message for f in collect(repo))


def test_yaml_error_does_not_hide_schema_errors(repo: Path) -> None:
    write(repo, "broken.yaml", "a: [\n")
    write(repo, "schemas/zz.schema.json", '{"type": "nonsense"}')
    assert hits(repo, "PP101") and hits(repo, "PP103")


def test_medium_finding_warns_but_passes(repo: Path) -> None:
    write(repo, ORPHAN_MODULE, "VALUE = 1\n")
    append(repo, "docs/architecture/system-overview.md", f"\n`{ORPHAN_MODULE}`\n")
    assert ORPHAN_MODULE in hits(repo, "PP401")
    assert hits(repo, "PP405") == [ORPHAN_MODULE]
    assert main(["--root", str(repo)]) == 0

    append(repo, EXCEPTIONS, exception("PP405", ORPHAN_MODULE))
    assert hits(repo, "PP405") == []
    assert hits(repo, "PP204") == []


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        (exception("PP405", ORPHAN_MODULE, "2000-01-01"), "expired"),
        (exception("PP405", "services/none.py"), "matches nothing"),
        (exception("PP001", ORPHAN_MODULE), "cannot waive"),
        (exception("PP301", ORPHAN_MODULE), "cannot waive"),
    ],
)
def test_bad_exception_fails(repo: Path, entry: str, expected: str) -> None:
    write(repo, ORPHAN_MODULE, "VALUE = 1\n")
    append(repo, EXCEPTIONS, entry)
    assert any(expected in f.message for f in collect(repo) if f.rule == "PP204")


def test_dynamically_loaded_files_are_not_flagged(repo: Path) -> None:
    write(repo, "schemas/loaded-by-glob.schema.json",
          '{"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "loaded-by-glob"}')
    orphans = [f for f in collect(repo) if f.path == "schemas/loaded-by-glob.schema.json"]
    assert [f for f in orphans if f.severity in {"medium", "high", "critical"}] == []


def test_json_report_is_stable(repo: Path, tmp_path: Path) -> None:
    for name in ("one.json", "two.json"):
        assert main(["--root", str(repo), "--format", "json", "--out", str(tmp_path / name)]) == 0
    first = (tmp_path / "one.json").read_bytes()
    assert first == (tmp_path / "two.json").read_bytes()
    assert str(repo) not in first.decode()
    report = json.loads(first)
    assert report["passed"] and report["summary"]["high"] == 0


@pytest.mark.parametrize(
    ("name", "content", "rule"),
    [
        (EXCEPTIONS, b"a: [\n", "PP105"),
        (EXCEPTIONS, b"- 1\n", "PP105"),
        ("schemas/schema-versions.yaml", b"a: [\n", "PP105"),
        ("pyproject.toml", b"[[[\n", "PP105"),
        ("workflows/end-to-end-product-pipeline.yaml", b"a: [\n", "PP101"),
        ("services/bad.py", b"\xff\xfe", "PP306"),
    ],
)
def test_broken_input_is_a_finding_not_a_crash(
    repo: Path, name: str, content: bytes, rule: str
) -> None:
    (repo / name).write_bytes(content)
    write(repo, "services/leak.py", f"TOKEN = '{FAKE_TOKEN}'\n")
    assert rule in {f.rule for f in collect(repo)}
    assert hits(repo, "PP001") == ["services/leak.py"]
    assert main(["--root", str(repo)]) == 1


def test_uncalled_function_is_reported_by_the_gate(repo: Path) -> None:
    append(repo, "core/canonical.py", "\n\ndef {}():\n    return 1\n".format("idle_" + "helper"))
    assert hits(repo, "PP409") == ["core/canonical.py"]
