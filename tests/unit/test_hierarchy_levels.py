"""C1: the Director and Independent QA levels, and the target agent names."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from core.agent_integrity import AgentPolicy, check_authority
from core.config import REPO_ROOT
from core.identity import KNOWN_PRINCIPALS
from services.memory_taxonomy import AGENT_MAX_CLASSIFICATION

POLICY = AgentPolicy.load()
TARGET = {
    "agent-product-director",
    "agent-opportunity-intelligence",
    "agent-instructional-intelligence",
    "agent-product-architect",
    "agent-seo-aeo-listing-optimizer",
    "agent-performance-analyst",
    "agent-independent-qa",
    "agent-development",
    "agent-content-distribution",
}
SAFE = ["never_overwrite_constitution", "never_delete_material_files", "never_modify_sharing_permissions"]


def errors(level: str, tools: dict, *, prohibited: list[str] | None = None) -> list[str]:
    spec = POLICY.authority_levels[level]
    agent = SimpleNamespace(
        agent_id="agent-under-test",
        authority_level=level,
        prohibited_actions=prohibited
        if prohibited is not None
        else [v[0] for v in spec["required_prohibitions"].values()],
        owner_approval_required=[v[0] for v in spec["required_owner_approvals"].values()],
    )
    return check_authority(agent, tools, POLICY)


def drive(scope: str, *verbs: str) -> dict:
    return {"google_drive": {"permissions": list(verbs or ["read"]), "scope": [scope], "restrictions": SAFE}}


def test_target_names_are_known_everywhere_and_capped_at_internal():
    enum = json.dumps(json.loads((REPO_ROOT / "schemas/_base.schema.json").read_text(encoding="utf-8")))
    for agent in TARGET:
        assert agent in KNOWN_PRINCIPALS
        assert AGENT_MAX_CLASSIFICATION[agent] == "internal"
        assert f'"{agent}"' in enum


def test_only_two_levels_may_delegate():
    assert {k for k, v in POLICY.authority_levels.items() if v["may_delegate"]} == {
        "orchestrator",
        "product_director",
    }


@pytest.mark.parametrize("level", ["product_director", "independent_qa"])
def test_new_levels_keep_every_specialist_prohibition(level):
    for key in ("required_prohibitions", "required_owner_approvals"):
        assert POLICY.authority_levels[level][key] == POLICY.authority_levels["operational"][key]


@pytest.mark.parametrize(
    ("level", "scope"),
    [
        ("product_director", "03 - Active Initiatives/"),
        ("product_director", "09 - Business Deliverables/Release Packages/"),
        ("independent_qa", "07 - Agent Working Memory/Independent QA/"),
        ("independent_qa", "09 - Business Deliverables/Quality Assurance/"),
    ],
)
def test_allowed_scopes(level, scope):
    assert errors(level, drive(scope)) == []


@pytest.mark.parametrize(
    ("level", "scope"),
    [
        ("product_director", "02 - Shared Business Knowledge/"),
        ("product_director", "05 - Decisions and Approvals/"),
        ("product_director", "08 - Research and Evidence/"),
        ("independent_qa", "03 - Active Initiatives/"),
        ("independent_qa", "08 - Research and Evidence/"),
        ("independent_qa", "Phonics Planet OS/"),
    ],
)
def test_refused_scopes(level, scope):
    assert any("is not allowed" in e for e in errors(level, drive(scope)))


@pytest.mark.parametrize(
    ("level", "tool", "verb"),
    [
        ("product_director", "web_research", "read_only_search_and_browse"),
        ("product_director", "etsy_read_only", "read_reviews_and_public_listings"),
        ("product_director", "subagent_orchestration", "commission_educational_qa"),
        ("product_director", "learning_commons", "read_standards"),
        ("independent_qa", "web_research", "read_only_search_and_browse"),
        ("independent_qa", "etsy_read_only", "read_reviews_and_public_listings"),
        ("independent_qa", "subagent_orchestration", "delegate_task"),
        ("operational", "subagent_orchestration", "delegate_task"),
        ("operational", "learning_commons", "write_standards"),
    ],
)
def test_refused_tools(level, tool, verb):
    spec = {tool: {"permissions": [verb], "restrictions": ["read_only_data_only"]}}
    assert any("not allowed" in e or "unauthorized" in e for e in errors(level, spec))


@pytest.mark.parametrize("level", ["independent_qa", "operational"])
def test_learning_commons_is_read_only(level):
    tool = {"permissions": ["read_standards"], "restrictions": ["read_only_data_only"]}
    assert errors(level, {"learning_commons": tool}) == []
    assert any("missing restriction" in e for e in errors(level, {"learning_commons": tool | {"restrictions": []}}))


@pytest.mark.parametrize("level", ["product_director", "independent_qa"])
def test_a_missing_prohibition_is_an_error(level):
    assert len([e for e in errors(level, {}, prohibited=[]) if "prohibition" in e]) == 5
