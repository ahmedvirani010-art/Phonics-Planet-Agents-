"""A scratch copy of the repository, as it is or switched back to the six earlier agents.

``switch-undo.patch`` holds the exact reverse of the switch for the files that decide who acts:
agents, skills, workflows, action table, approval requesters and the active pipeline. If one of
those files changes later, make the patch again or retire it with the old agents.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from core.config import REPO_ROOT

UNDO = REPO_ROOT / "tests/fixtures/switch-undo.patch"


def edit(path: Path, *changes: tuple[str, str]) -> None:
    text = path.read_text(encoding="utf-8")
    for old, new in changes:
        assert text.count(old) == 1, f"{path}: {text.count(old)} x {old!r}"
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")


def copy_repository(root: Path) -> Path:
    """Only what git knows or would add: no test output, caches or private local files."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO_ROOT, capture_output=True, check=True,
    ).stdout.decode("utf-8")
    for name in filter(None, listed.split("\0")):
        source = REPO_ROOT / name
        if source.is_file():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, root / name)
    # The validator asks git which files are ignored.
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    return root


def switch_back(root: Path) -> Path:
    """Undo the switch in this copy."""
    done = subprocess.run(
        ["git", "apply", "--ignore-whitespace", str(UNDO)], cwd=root, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    return root
