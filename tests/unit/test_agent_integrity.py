"""SYS-03: break one thing in a copy of the real definitions, expect a named failure."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from core.agent_registry import AgentRegistry
from core.config import REPO_ROOT
from core.exceptions import RegistryError

COS = "agents/chief-of-staff"
SEO = "agents/seo-aeo-listing-optimizer"
DIRECTOR = "agents/product-director"
CUSTOMER = "agents/customer-intelligence"
POLICY = "governance/agent-registry-policy.yaml"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    for name in ("agents", "governance", "skills"):
        shutil.copytree(REPO_ROOT / name, tmp_path / name)
    return tmp_path


def load(repo: Path) -> AgentRegistry:
    return AgentRegistry.from_directory(repo / "agents", policy_path=repo / POLICY)


def edit(repo: Path, path: str, old: str, new: str) -> None:
    target = repo / path
    text = target.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    target.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_current_definitions_pass(repo: Path):
    registry = load(repo)
    assert len(registry) == 15
    assert sum(a.status == "active" for a in registry.list_agents()) == 9
    assert "owner-approval-inbox-triage" in registry.get("agent-chief-of-staff").assigned_workflows


CASES = {
    # metadata
    "invalid status": (SEO, "IDENTITY.md", "status: active", "status: paused", "invalid status 'paused'"),
    "unknown level": (SEO, "IDENTITY.md", "authority_level: operational", "authority_level: admin", "unknown authority_level"),
    "wrong type": (SEO, "IDENTITY.md", "phase: 1", "phase: one", "'phase' must be a positive integer"),
    "bad version": (SEO, "IDENTITY.md", "version: 1.0.0", "version: latest", "not MAJOR.MINOR.PATCH"),
    "bad yaml shape": (SEO, "TOOLS.yaml", "authorized_tools:\n", "authorized_tools: []\nignored:\n", "authorized_tools must be a mapping"),
    # hierarchy
    "missing target": (SEO, "IDENTITY.md", "reports_to: agent-product-director", "reports_to: agent-ghost", "reports_to unknown actor"),
    "self reference": (SEO, "IDENTITY.md", "reports_to: agent-product-director", "reports_to: agent-seo-aeo-listing-optimizer", "reports_to cycle"),
    "cycle": (COS, "IDENTITY.md", "reports_to: owner", "reports_to: agent-seo-aeo-listing-optimizer", "reports_to cycle"),
    "two roots": (SEO, "IDENTITY.md", "reports_to: agent-product-director", "reports_to: owner", "exactly one agent reporting to a human, found 2"),
    "skill as manager": (SEO, "IDENTITY.md", "reports_to: agent-product-director", "reports_to: skill-educational-quality-assurance", "reports_to unknown actor"),
    "inactive orchestrator": (COS, "IDENTITY.md", "status: active", "status: retired", "must be active"),
    # delegation
    "unauthorized delegation": (SEO, "TOOLS.yaml", "authorized_tools:\n", "authorized_tools:\n  subagent_orchestration:\n    permissions: [delegate_task]\n    targets: [agent-customer-intelligence]\n", "is not allowed to delegate"),
    "unknown target": (DIRECTOR, "TOOLS.yaml", "      - agent-seo-aeo-listing-optimizer\n", "      - agent-ghost\n", "unknown orchestration target 'agent-ghost'"),
    "unlisted report": (DIRECTOR, "TOOLS.yaml", "      - agent-seo-aeo-listing-optimizer\n", "", "does not list active direct report"),
    "retired target": (SEO, "IDENTITY.md", "status: active", "status: retired", "delegates to retired agent"),
    "planned target": (SEO, "IDENTITY.md", "status: active", "status: planned", "delegates to planned agent"),
    "not a direct report": (SEO, "IDENTITY.md", "reports_to: agent-product-director", "reports_to: agent-customer-intelligence", "which is not a direct report"),
    "delegation cycle": (SEO, "TOOLS.yaml", "authorized_tools:\n", "authorized_tools:\n  subagent_orchestration:\n    permissions: [delegate_task]\n    targets: [agent-seo-aeo-listing-optimizer]\n", "Delegation cycle"),
    # authority
    "unknown tool": (SEO, "TOOLS.yaml", "  google_docs:", "  payment_gateway:", "tool 'payment_gateway' is not allowed"),
    "undefined tool": ("governance", "agent-registry-policy.yaml", "  etsy_read_only: {status: active", "  other: {status: active", "tool 'etsy_read_only' is not defined"),
    "deprecated tool": ("governance", "agent-registry-policy.yaml", "etsy_read_only: {status: active", "etsy_read_only: {status: deprecated", "uses deprecated tool 'etsy_read_only'"),
    "bad tool status": ("governance", "agent-registry-policy.yaml", "etsy_read_only: {status: active", "etsy_read_only: {status: gone", "invalid status 'gone'"),
    "self approval": (SEO, "TOOLS.yaml", "  - self_approval_of_educational_qa\n", "", "missing a 'self_approval' prohibition"),
    "escalated verb": (SEO, "TOOLS.yaml", "[read, create_draft_reports_and_listings]", "[read, publish]", "unauthorized permission 'publish'"),
    "missing restriction": (SEO, "TOOLS.yaml", "      - read_only_no_listing_edits", "      - none", "missing restriction 'read_only_no_listing_edits'"),
    "missing prohibition": (SEO, "TOOLS.yaml", "  - git_remote_push", "  - nothing", "missing a 'git_push' prohibition"),
    "missing approval": (SEO, "IDENTITY.md", "  - external-publishing\n", "", "missing a 'publishing' owner approval"),
    "protected scope": (SEO, "TOOLS.yaml", '"03 - Active Initiatives/"', '"01 - Business Constitution/"', "is not allowed"),
    "path escape": (SEO, "TOOLS.yaml", '"03 - Active Initiatives/"', '"03 - Active Initiatives/../01 - Business Constitution/"', "is not allowed"),
    # workflows
    "no steps": (COS, "WORKFLOWS.yaml", "    steps:", "    stages:", "has no steps"),
    "shared workflow id": (SEO, "WORKFLOWS.yaml", "id: optimizer-listing-audit-and-deliverable-verification", "id: owner-approval-inbox-triage", "already defined by"),
    # documents
    "identifier drift": (SEO, "IDENTITY.md", "**Identifier:** `agent-seo-aeo-listing-optimizer`", "**Identifier:** `agent-seo`", "Identifier line does not match"),
    "manager drift": (SEO, "IDENTITY.md", "**Reports To:** `agent-product-director`", "**Reports To:** `agent-customer-intelligence`", "'Reports To' does not match"),
    "direct report drift": (DIRECTOR, "IDENTITY.md", "  - `agent-seo-aeo-listing-optimizer`\n", "", "direct reports differ"),
    "readme gap": (SEO, "README.md", "](./SOUL.md)", "](SOUL)", "does not link SOUL.md"),
    "ghost mention": (SEO, "AGENTS.md", "`agent-chief-of-staff`", "`agent-ghost`", "unregistered agent 'agent-ghost'"),
}


@pytest.mark.parametrize("case", CASES.values(), ids=list(CASES))
def test_broken_definition_is_rejected(repo: Path, case: tuple[str, str, str, str, str]):
    directory, name, old, new, message = case
    edit(repo, f"{directory}/{name}", old, new)
    with pytest.raises(RegistryError, match=message):
        load(repo)


def test_duplicate_id_is_rejected(repo: Path):
    shutil.copytree(repo / CUSTOMER, repo / "agents" / "copy")
    with pytest.raises(RegistryError, match="Duplicate agent ID"):
        load(repo)


def test_directory_must_match_id(repo: Path):
    (repo / CUSTOMER).rename(repo / "agents" / "renamed")
    with pytest.raises(RegistryError, match="does not match directory"):
        load(repo)


def test_all_problems_are_reported_together(repo: Path):
    edit(repo, f"{SEO}/IDENTITY.md", "status: active", "status: paused")
    edit(repo, f"{CUSTOMER}/IDENTITY.md", "phase: 1", "phase: 0")
    with pytest.raises(RegistryError) as exc:
        load(repo)
    assert "invalid status" in str(exc.value)
    assert "'phase'" in str(exc.value)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("statuses:", "states:", "malformed"),
        ("    reason: Business owner.", "    note: Business owner.", "has no reason"),
        ("skills/educational-quality-assurance/SKILL.md", "skills/missing.md", "skill file is missing"),
        ('      - "09 - Business Deliverables"', '      - "42 - Nowhere"', "unknown Drive layers"),
    ],
)
def test_bad_policy_fails_closed(repo: Path, old: str, new: str, message: str):
    edit(repo, POLICY, old, new)
    with pytest.raises(RegistryError, match=message):
        load(repo)


def test_missing_policy_fails_closed(repo: Path):
    (repo / POLICY).unlink()
    with pytest.raises(RegistryError, match="could not be read"):
        load(repo)
