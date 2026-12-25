"""Applies the switch to a scratch copy of the repository, so the target can run before it is live.

Changes only what decides who acts: statuses, reporting lines, the active pipeline, skill holders
and approval requesters. Wording for people belongs to the real switch and is not touched here.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from core.config import REPO_ROOT

NEW = (
    "product-director", "independent-qa", "opportunity-intelligence", "instructional-intelligence",
    "product-architect", "seo-aeo-listing-optimizer", "performance-analyst",
)
OLD = ("product-innovation", "seo-marketplace", "aeo-brand-authority", "faceless-marketing")
OLD_IDS = [*(f"agent-{name}" for name in OLD), "skill-educational-quality-assurance"]
SPECIALISTS = tuple(f"agent-{name}" for name in ("customer-intelligence", *NEW[2:]))


def _edit(path: Path, *changes: tuple[str, str]) -> None:
    text = path.read_text(encoding="utf-8")
    for old, new in changes:
        assert text.count(old) == 1, f"{path}: {text.count(old)} x {old!r}"
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


def _copy_repository(root: Path) -> None:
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


def switched_copy(target: Path, date: str = "2026-12-01T00:00:00+00:00") -> Path:
    root = target / "switched"
    _copy_repository(root)
    _edit(
        root / "core/pipeline_profiles.py",
        ("ACTIVE_PIPELINE = CURRENT", "ACTIVE_PIPELINE = PHASE_1"),
        ("SWITCH_DATE: str | None = None", f'SWITCH_DATE: str | None = "{date}"'),
    )
    _edit(root / "workflows/product-lifecycle-phase-1.yaml", ("status: planned", "status: active"))
    _edit(root / "workflows/end-to-end-product-pipeline.yaml", ("status: active", "status: deprecated"))
    for name in NEW:
        _edit(root / f"agents/{name}/IDENTITY.md", ("status: planned", "status: active"))
    for name in OLD:
        _edit(root / f"agents/{name}/IDENTITY.md", ("status: active", "status: deprecated"))
        flows = root / f"agents/{name}/WORKFLOWS.yaml"  # keeps its workflow IDs, uses no skill
        text = re.sub(
            r"^( *)skills:(?: \[[^\]]*\]\n|\n(?:\1 *- .*\n)+)", r"\1skills: []\n",
            flows.read_text(encoding="utf-8"), flags=re.MULTILINE,
        )
        flows.write_text(text, encoding="utf-8")
    _edit(
        root / "agents/customer-intelligence/IDENTITY.md",
        ("reports_to: agent-chief-of-staff", "reports_to: agent-product-director"),
        ("- **Reports To:** `agent-chief-of-staff`", "- **Reports To:** `agent-product-director`"),
    )
    _edit(
        root / "agents/customer-intelligence/TOOLS.yaml",
        (
            '      - "08 - Research and Evidence/"\n',
            '      - "08 - Research and Evidence/"\n      - "09 - Business Deliverables/Customer Research/"\n',
        ),
    )
    _edit(
        root / "governance/agent-actions.yaml",
        ("\n  skill-educational-quality-assurance:\n",
         "\n  skill-educational-quality-assurance:\n    status: deprecated\n"),
        ("    working_memory: Customer Intelligence\n    actions:\n",
         "    working_memory: Customer Intelligence\n    actions:\n      - create_deliverable_draft\n"),
    )
    _edit(
        root / "agents/product-director/IDENTITY.md",
        ("- **Reports To:** `agent-chief-of-staff`\n",
         "- **Reports To:** `agent-chief-of-staff`\n- **Direct Reports:**\n"),
    )
    for manager, reports in (
        ("chief-of-staff", ("agent-product-director", "agent-independent-qa")),
        ("product-director", SPECIALISTS),
    ):
        tools = root / f"agents/{manager}/TOOLS.yaml"
        text = re.sub(
            r"    targets:(?: \[\])?\n(?:      - .*\n)*",
            "    targets:\n" + "".join(f"      - {a}\n" for a in reports),
            tools.read_text(encoding="utf-8"),
        )
        tools.write_text(text, encoding="utf-8")
        identity = root / f"agents/{manager}/IDENTITY.md"
        text = re.sub(
            r"(- \*\*Direct Reports[^\n]*\n)(?:  - [^\n]*\n)*",
            "\\1" + "".join(f"  - `{a}`\n" for a in reports),
            identity.read_text(encoding="utf-8"),
        )
        identity.write_text(text, encoding="utf-8")
    for skill in (root / "skills").rglob("SKILL.md"):
        text = skill.read_text(encoding="utf-8")
        head, body = text.split("\n---\n", 1)
        for old in OLD_IDS:
            head = re.sub(rf"\n  - {old}(?=\n|$)|(?<=\[){old}, |, {old}(?=[,\]])", "", head)
        if skill.parent.name == "product-opportunity-and-va-specification":
            head = text.split("\n---\n", 1)[0].replace("status: active", "status: deprecated")
        skill.write_text(f"{head}\n---\n{body}", encoding="utf-8")
    enforcer = root / "scripts/governance/enforcer.py"
    text = enforcer.read_text(encoding="utf-8")
    for old in OLD_IDS:
        text = text.replace(f', "{old}"', "")
    enforcer.write_text(text, encoding="utf-8")
    return root
