"""SYS-04: break a copy of the real components, expect a named failure."""

from __future__ import annotations

import ast
import datetime as dt
import shutil
from pathlib import Path

import pytest
import yaml

from core.agent_actions import ActionTable
from core.agent_registry import AgentRegistry
from core.component_integrity import (
    check_agent_skills,
    check_contract,
    check_exceptions,
    check_skill_mentions,
    check_skills,
    load_skills,
)
from core.config import REPO_ROOT
from core.exceptions import GovernanceViolationError, SchemaValidationError, WorkflowError
from core.workflow_engine import WorkflowEngine
from scripts.validation.system_inventory import build
from scripts.validation.validate_repo import check_references
from services.handoff_service import HandoffService
from services.validation_service import ValidationService
from tests.fixtures.memory import COS
from tests.fixtures.records import make_valid_records

PIPELINE = "workflows/product-lifecycle-phase-1.yaml"
EXCEPTIONS = "governance/integrity-exceptions.yaml"
UNREACHABLE = frozenset(
    {
        "services/handoff_service.py",
        "services/retrieval_evaluation.py",
        "scripts/workflow/runner.py",
        "integrations/command_centre/gateway.py",
    }
)
WAIVED = frozenset(
    f"PP409:{e['subject']}"
    for e in yaml.safe_load((REPO_ROOT / EXCEPTIONS).read_text(encoding="utf-8"))["exceptions"]
    if e["kind"] == "finding"
)
TODAY = dt.date(2027, 1, 1)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    for name in ("agents", "governance", "skills", "workflows", "schemas", ".agents"):
        shutil.copytree(REPO_ROOT / name, tmp_path / name)
    return tmp_path


def registry(repo: Path) -> AgentRegistry:
    return AgentRegistry.from_directory(
        repo / "agents", policy_path=repo / "governance" / "agent-registry-policy.yaml"
    )


def component_errors(repo: Path, today: dt.date = TODAY) -> str:
    reg = registry(repo)
    skills, errors = load_skills(repo)
    errors += check_skills(skills, reg)
    errors += check_skill_mentions(repo, skills, reg)
    errors += check_exceptions(repo, skills, unreachable=UNREACHABLE, findings=WAIVED, today=today)[0]
    return "\n".join(errors)


def edit(repo: Path, path: str, old: str, new: str) -> None:
    target = repo / path
    text = target.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    target.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_current_components_pass(repo: Path):
    assert component_errors(repo) == ""
    WorkflowEngine(registry(repo)).load_and_validate(repo / PIPELINE)


SKILL = "skills/shared/memory-retrieval/SKILL.md"
COS_ONLY = "skills/shared/task-delegation/SKILL.md"

SKILL_CASES = {
    "name mismatch": (SKILL, "name: memory-retrieval", "name: other", "does not match its directory"),
    "bad version": (SKILL, "version: 2.1.0", "version: one", "not MAJOR.MINOR.PATCH"),
    "bad status": (SKILL, "version: 2.1.0", "version: 2.1.0\nstatus: paused", "invalid status"),
    "unknown actor": (SKILL, "agent-chief-of-staff,", "agent-ghost,", "allows unknown actor 'agent-ghost'"),
    "widened skill": (COS_ONLY, "[agent-chief-of-staff]", "[agent-chief-of-staff, agent-seo-aeo-listing-optimizer]", "orchestrator_only but allows"),
    "missing skill": ("agents/seo-aeo-listing-optimizer/AGENTS.md", "Invoke `memory-retrieval`", "Invoke `memory-recall`", "missing skill 'memory-recall'"),
    "deprecated skill": (SKILL, "version: 2.1.0", "version: 2.1.0\nstatus: deprecated", "references deprecated skill"),
    "expired": (EXCEPTIONS, "review_by: 2027-03-31", "review_by: 2026-01-01", "expired on 2026-01-01"),
    "stale": (EXCEPTIONS, "subject: task-delegation", "subject: memory-retrieval", "matches nothing"),
    "no owner": (EXCEPTIONS, "owner: owner, review_by", "review_by", "needs reason, owner"),
    "unexcepted skill": (EXCEPTIONS, "kind: unused-skill", "kind: no-runtime-caller", "unused-skill 'controlled-pilot-assurance' has no exception"),
}


@pytest.mark.parametrize("case", SKILL_CASES.values(), ids=list(SKILL_CASES))
def test_broken_component_is_rejected(repo: Path, case: tuple[str, str, str, str]):
    path, old, new, message = case
    edit(repo, path, old, new)
    assert message in component_errors(repo)


CONTRACT_CASES = {
    "agent skill missing": ("agents/seo-aeo-listing-optimizer/WORKFLOWS.yaml", "memory-retrieval", "memory-recall", "references missing skill 'memory-recall'"),
    "agent skill forbidden": ("agents/seo-aeo-listing-optimizer/WORKFLOWS.yaml", "memory-retrieval", "task-delegation", "not allowed for 'agent-seo-aeo-listing-optimizer'"),
    "index folder undefined": ("governance/permission-contract.yaml", "00 - Master Index and Context", "00 - Index", "must define '00 - Master"),
    "unknown folder": ("agents/seo-aeo-listing-optimizer/TOOLS.yaml", "03 - Active Initiatives/", "33 - Nowhere/", "not a known folder"),
    "inherits orchestrator": ("agents/seo-aeo-listing-optimizer/AGENTS.md", "Invoke", "See chief-of-staff/AGENTS.md. Invoke", "must not inherit"),
}


@pytest.mark.parametrize("case", CONTRACT_CASES.values(), ids=list(CONTRACT_CASES))
def test_broken_contract_is_rejected(repo: Path, case: tuple[str, str, str, str]):
    path, old, new, message = case

    def errors() -> list[str]:
        return check_agent_skills(repo, load_skills(repo)[0]) + check_contract(
            repo, set(ActionTable.load().rows)
        )

    assert errors() == []
    edit(repo, path, old, new)
    assert message in "\n".join(errors())


def test_agent_without_an_allowlist_is_rejected(repo: Path):
    known = set(ActionTable.load().rows) - {"agent-seo-aeo-listing-optimizer"}
    assert "has no action allowlist" in "\n".join(check_contract(repo, known))


def test_exceptions_expire_after_review_date(repo: Path):
    assert "expired" in component_errors(repo, today=dt.date(2027, 4, 1))


PIPELINE_CASES = {
    "missing skill": ("skills: [memory-retrieval,", "skills: [memory-recall,", "missing skill 'memory-recall'"),
    "skill not allowed": ("skills: [memory-retrieval, evidence-validation, memory-handoff]", "skills: [task-delegation]", "not allowed for"),
    "missing input": ("inputs: [opportunity_assessment, HOF]", "inputs: [KB]", "input 'KB' is not produced upstream"),
    "conditional input": ("inputs: [opportunity_assessment, HOF]\n    depends_on: [0g_screening_decision]\n    optional_depends_on: [0s_stop_confirmation]", "inputs: [DEC]\n    depends_on: [0g_screening_decision, 0s_stop_confirmation]", "from a conditional stage"),
    "no inputs": ("    inputs: []\n", "", "must declare inputs"),
    "undeclared output": ("outputs: [DEC]", "outputs: [XYZ]", "undeclared artifact 'XYZ'"),
    "missing schema": ("schema: evidence,", "schema: proof,", "missing schema 'proof'"),
    "no fields named": ("schema: evidence, reads: [id, status]", "schema: evidence", "must list the fields"),
    "optional field read": ("reads: [review_type,", "reads: [blocking_issues, review_type,", "'blocking_issues' is not required by 'quality-review'"),
    "deprecated workflow": ("\nstatus: active", "\nstatus: deprecated", "is deprecated"),
    "bad workflow status": ("\nstatus: active", "\nstatus: paused", "invalid status 'paused'"),
    "null without reason": ('product_files: {schema: null, reason: "Files made by the owner; the manifest records their hashes."}', "product_files: {schema: null}", "needs a schema or a reason"),
    "undeclared gate": ("gate: every_pain_cites_evidence", "gate: vibes_check", "undeclared gate 'vibes_check'"),
    "false enforcement": ("every_pain_cites_evidence: manual", "every_pain_cites_evidence: runtime", "must be 'manual'"),
    "forward failure route": ("on_fail: return_to_4_product_specification_and_block_progression", "on_fail: return_to_10_authorized_implementation", "does not resolve to an earlier stage"),
    "misspelled route": ("return_to_4_product_specification_and_block_progression", "return_to_4_product_specification_TYPO", "does not resolve"),
    "gate removed": ("gate: explicit_level_3_owner_approval_required", "gate: every_pain_cites_evidence", "must keep gate"),
    "conditional mandatory stage": ("owner: agent-chief-of-staff\n    inputs: [APR,", "owner: agent-chief-of-staff\n    conditional: sometimes\n    inputs: [APR,", "cannot be conditional"),
    "unknown stage key": ("    skills: [approval-verification]\n", "    skils: [approval-verification]\n", "unknown key 'skils'"),
    "unknown reviewer": ("coordinated_by: agent-chief-of-staff", "coordinated_by: agent-ghost", "unknown actor 'agent-ghost'"),
    "bad failure route": ("on_fail: return_to_4_product", "on_fail: return_to_99_product", "does not resolve"),
    "missing maps": ("gates:\n", "gate_notes:\n", "must declare 'artifacts' and 'gates'"),
    "optional not conditional": ("optional_depends_on: [7_aeo_assessment]", "optional_depends_on: [6b_product_build]", "is not conditional"),
    "missing optional": ("optional_depends_on: [7_aeo_assessment]", "optional_depends_on: [99_x]", "optionally depends on missing stage"),
    "claim qa bypassed": ("depends_on: [5_independent_educational_qa, 8b_gtm_educational_claim_qa, 8c_cos_deliverable_qa]", "depends_on: [5_independent_educational_qa, 6e_listing_finalisation]", "cannot bypass '8b_gtm"),
    "claim qa self-owned": ("8b_gtm_educational_claim_qa\n    owner: agent-independent-qa", "8b_gtm_educational_claim_qa\n    owner: agent-opportunity-intelligence", "must be owned by"),
    "ungated release": (
        "stage: 2_opportunity_assessment", "stage: 1b_release_listing\n    owner: agent-chief-of-staff\n    inputs: []\n  - stage: 2_opportunity_assessment",
        "unknown stages",
    ),
    "ungated upload": (
        "stage: 2_opportunity_assessment", "stage: 1b_upload_listing\n    owner: agent-chief-of-staff\n    inputs: []\n  - stage: 2_opportunity_assessment",
        "unknown stages",
    ),
    "cycle": ("inputs: []\n", "inputs: []\n    depends_on: [2_opportunity_assessment]\n", "Circular workflow dependency"),
}


@pytest.mark.parametrize("case", PIPELINE_CASES.values(), ids=list(PIPELINE_CASES))
def test_broken_pipeline_is_rejected(repo: Path, case: tuple[str, str, str]):
    old, new, message = case
    edit(repo, PIPELINE, old, new)
    with pytest.raises(WorkflowError, match=message.replace("[", r"\[")):
        WorkflowEngine(registry(repo)).load_and_validate(repo / PIPELINE)


@pytest.mark.parametrize(
    ("path", "old", "new", "message"),
    [
        (SKILL, "version: 2.1.0", "version: 2.1.0\nstatus: deprecated", "deprecated skill"),
        ("schemas/schema-versions.yaml", "  evidence:\n", "  evidence:\n    status: deprecated\n", "deprecated schema 'evidence'"),
    ],
)
def test_pipeline_rejects_deprecated_components(repo: Path, path, old, new, message):
    edit(repo, path, old, new)
    with pytest.raises(WorkflowError, match=message):
        WorkflowEngine(registry(repo)).load_and_validate(repo / PIPELINE)


def retired_registry(repo: Path) -> AgentRegistry:
    edit(repo, "agents/seo-aeo-listing-optimizer/IDENTITY.md", "status: active", "status: retired")
    # A retired agent must also leave the delegation and direct-report lists.
    edit(repo, "agents/product-director/TOOLS.yaml", "      - agent-seo-aeo-listing-optimizer\n", "")
    edit(repo, "agents/product-director/IDENTITY.md", "  - `agent-seo-aeo-listing-optimizer`\n", "")
    return registry(repo)


def test_retired_agent_cannot_own_a_stage_or_hand_off(repo: Path):
    reg = retired_registry(repo)
    with pytest.raises(WorkflowError, match="inactive owner"):
        WorkflowEngine(reg).load_and_validate(repo / PIPELINE)
    handoff = {**make_valid_records()["agent-handoff"], "to_agent": "agent-seo-aeo-listing-optimizer"}
    with pytest.raises(GovernanceViolationError, match="inactive agent"):
        HandoffService(registry=reg).validate_handoff(handoff, caller=COS)


def test_schema_major_version_is_enforced():
    service = ValidationService()
    record = make_valid_records()["decision"]
    service.validate_record({**record, "schema_version": "1.9.0"}, "decision")
    with pytest.raises(SchemaValidationError, match="Unsupported schema major version"):
        service.validate_record({**record, "schema_version": "2.0.0"}, "decision")


# Which schemas each producer writes.
PRODUCERS = {
    "services/consistency_service.py": ("change-proposal",),
    "services/graph_memory_service.py": ("entity", "relationship", "merge-proposal"),
    "services/knowledge_wiki_service.py": ("knowledge-page",),
    "services/observation_learning_service.py": (
        "observation", "promotion-proposal", "change-proposal", "knowledge",
    ),
    "services/rollout_controller.py": ("rollout-state",),
}


def test_producers_do_not_write_newer_versions_than_registered():
    entries = yaml.safe_load(
        (REPO_ROOT / "schemas" / "schema-versions.yaml").read_text(encoding="utf-8")
    )["schemas"]

    def parts(version: str) -> tuple[int, ...]:
        return tuple(int(p) for p in version.split("."))

    for path, schemas in PRODUCERS.items():
        tree = ast.parse((REPO_ROOT / path).read_text(encoding="utf-8"))
        written = [
            value.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Dict)
            for key, value in zip(node.keys, node.values, strict=True)
            if isinstance(key, ast.Constant)
            and key.value == "schema_version"
            and isinstance(value, ast.Constant)
        ]
        newest = max(parts(entries[s]["version"]) for s in schemas)
        assert all(parts(v) <= newest for v in written), path


def test_broken_links_and_deprecated_schema_calls_are_rejected(tmp_path: Path):
    (tmp_path / "schemas").mkdir()
    (tmp_path / "services").mkdir()
    (tmp_path / "README.md").write_text("[gone](docs/gone.md)\n", encoding="utf-8")
    (tmp_path / "schemas" / "old.schema.json").write_text("{}\n", encoding="utf-8")
    (tmp_path / "schemas" / "schema-versions.yaml").write_text(
        'schemas:\n  old: {version: "1.0.0", status: deprecated}\n', encoding="utf-8"
    )
    (tmp_path / "services" / "use.py").write_text(
        'def f(v, record):\n    v.validate_record(record, "old")\n', encoding="utf-8"
    )
    errors = "\n".join(f.message for f in check_references(tmp_path, build(tmp_path)))
    assert "docs/gone.md" in errors
    assert "Deprecated schema schemas/old.schema.json is used" in errors
