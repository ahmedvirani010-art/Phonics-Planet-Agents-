"""Workflow loader and DAG/gate validator for Phonics Planet pipelines."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from core.agent_registry import AgentRegistry
from core.component_integrity import PIPELINE_LIFECYCLES, check_pipeline
from core.config import REPO_ROOT
from core.exceptions import WorkflowError
from core.pipeline_profiles import pipeline_file, profile_for

DEFAULT_PIPELINE_PATH = REPO_ROOT / pipeline_file()


@dataclass(frozen=True)
class WorkflowStage:
    """Single stage in a Phonics Planet workflow pipeline."""

    stage: str
    owner: str
    depends_on: tuple[str, ...] = ()
    gate: str = ""
    on_fail: str = ""
    commissioned_by: str = ""
    conditional: str = ""


@dataclass(frozen=True)
class WorkflowDefinition:
    """Validated workflow pipeline definition."""

    workflow_id: str
    name: str
    orchestrator: str
    stages: tuple[WorkflowStage, ...]

    def stage_map(self) -> dict[str, WorkflowStage]:
        return {s.stage: s for s in self.stages}


class WorkflowEngine:
    """Validates workflow DAG integrity, actor registration, and non-bypassable QA/approval gates."""

    def __init__(self, registry: AgentRegistry | None = None) -> None:
        self.registry = registry or AgentRegistry.from_directory()

    def load_and_validate(self, path: Path = DEFAULT_PIPELINE_PATH) -> WorkflowDefinition:
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            raise WorkflowError(f"Failed to load workflow {path}: {exc}") from exc
        if not isinstance(raw, dict):
            raise WorkflowError(f"Workflow {path} must be a YAML mapping")
        definition = self.validate_definition(raw)
        # File-backed pipelines must also satisfy their component contracts.
        errors = check_pipeline(raw, path.resolve().parent.parent, self.registry)
        if errors:
            raise WorkflowError("\n".join(errors))
        return definition

    def validate_definition(self, raw: dict[str, Any]) -> WorkflowDefinition:
        workflow_id = str(raw.get("id") or "").strip()
        name = str(raw.get("name") or "").strip()
        orchestrator = str(raw.get("orchestrator") or "").strip()
        raw_stages = raw.get("stages")

        if not workflow_id or not orchestrator or not isinstance(raw_stages, list) or not raw_stages:
            raise WorkflowError("Workflow must define 'id', 'orchestrator', and non-empty 'stages'")

        status = raw.get("status", "active")
        if status not in PIPELINE_LIFECYCLES:
            raise WorkflowError(f"Workflow '{workflow_id}' has invalid status '{status}'")
        if status != "active":
            raise WorkflowError(f"Workflow '{workflow_id}' is {status}")
        if not self.registry.is_known_actor(orchestrator):
            raise WorkflowError(f"Unknown workflow orchestrator: '{orchestrator}'")

        stages: list[WorkflowStage] = []
        seen_names: set[str] = set()
        for entry in raw_stages:
            if not isinstance(entry, dict) or not entry.get("stage") or not entry.get("owner"):
                raise WorkflowError(f"Invalid workflow stage entry: {entry!r}")
            stage_name = str(entry["stage"])
            owner = str(entry["owner"])
            if stage_name in seen_names:
                raise WorkflowError(f"Duplicate workflow stage: '{stage_name}'")
            if not self.registry.is_known_actor(owner):
                raise WorkflowError(f"Stage '{stage_name}' has unknown owner '{owner}'")
            if not self.registry.is_invocable(owner):
                raise WorkflowError(f"Stage '{stage_name}' has inactive owner '{owner}'")
            seen_names.add(stage_name)
            deps = tuple(str(d) for d in (entry.get("depends_on") or ()))
            stages.append(
                WorkflowStage(
                    stage=stage_name,
                    owner=owner,
                    depends_on=deps,
                    gate=str(entry.get("gate") or ""),
                    on_fail=str(entry.get("on_fail") or ""),
                    commissioned_by=str(entry.get("commissioned_by") or ""),
                    conditional=str(entry.get("conditional") or ""),
                )
            )

        wf = WorkflowDefinition(
            workflow_id=workflow_id,
            name=name,
            orchestrator=orchestrator,
            stages=tuple(stages),
        )
        self._validate_dag(wf)
        self._validate_mandatory_gates(wf)
        return wf

    def _validate_dag(self, wf: WorkflowDefinition) -> None:
        stage_map = wf.stage_map()
        for stage in wf.stages:
            for dep in stage.depends_on:
                if dep not in stage_map:
                    raise WorkflowError(
                        f"Stage '{stage.stage}' depends on missing stage '{dep}'"
                    )

        # Three-color DFS cycle detection
        state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=visited

        def dfs(node: str) -> None:
            state[node] = 1
            for dep in stage_map[node].depends_on:
                dep_state = state.get(dep, 0)
                if dep_state == 1:
                    raise WorkflowError(
                        f"Circular workflow dependency detected involving '{node}' -> '{dep}'"
                    )
                if dep_state == 0:
                    dfs(dep)
            state[node] = 2

        for stage in wf.stages:
            if state.get(stage.stage, 0) == 0:
                dfs(stage.stage)

    def _ancestors(self, stage_map: dict[str, WorkflowStage], stage_name: str) -> set[str]:
        visited: set[str] = set()
        stack = list(stage_map[stage_name].depends_on)
        while stack:
            curr = stack.pop()
            if curr not in visited:
                visited.add(curr)
                stack.extend(stage_map[curr].depends_on)
        return visited

    def _validate_mandatory_gates(self, wf: WorkflowDefinition) -> None:
        stage_map = wf.stage_map()
        profile = profile_for(wf.workflow_id)

        # 1. Independent Educational QA gate cannot be bypassed or self-approved
        qa_stage = stage_map.get("5_independent_educational_qa")
        if qa_stage is None:
            raise WorkflowError("Pipeline missing mandatory '5_independent_educational_qa' gate")
        if qa_stage.owner != profile.qa_actor:
            raise WorkflowError(
                f"Independent Educational QA must be owned by '{profile.qa_actor}', "
                f"not '{qa_stage.owner}'"
            )
        if "4_product_specification" not in qa_stage.depends_on:
            raise WorkflowError(
                "'5_independent_educational_qa' must depend on '4_product_specification'"
            )
        if not qa_stage.on_fail:
            raise WorkflowError(
                "'5_independent_educational_qa' must define an 'on_fail' remediation route"
            )

        # 2. Level 3 Owner Approval cannot be bypassed before authorized implementation
        approval_stage = stage_map.get("9_owner_approval")
        impl_stage = stage_map.get("10_authorized_implementation")
        if approval_stage is None or impl_stage is None:
            raise WorkflowError(
                "Pipeline must include both '9_owner_approval' and '10_authorized_implementation'"
            )
        if approval_stage.owner != "owner":
            raise WorkflowError(
                f"'9_owner_approval' must be owned by 'owner', not '{approval_stage.owner}'"
            )
        impl_ancestors = self._ancestors(stage_map, "10_authorized_implementation")
        if "9_owner_approval" not in impl_ancestors:
            raise WorkflowError(
                "'10_authorized_implementation' cannot bypass '9_owner_approval'"
            )
        for gate_stage in [s for s in profile.gates if s != "10_authorized_implementation"]:
            if gate_stage not in impl_ancestors:
                raise WorkflowError(
                    f"'10_authorized_implementation' cannot bypass '{gate_stage}'"
                )
        if stage_map["8b_gtm_educational_claim_qa"].owner != qa_stage.owner:
            raise WorkflowError(
                f"'8b_gtm_educational_claim_qa' must be owned by '{qa_stage.owner}'"
            )
        if profile.target:
            # One actor per stage and no shortcut: every stage, owner and order as approved.
            if missing := [s for s in profile.order if s not in stage_map]:
                raise WorkflowError(f"Pipeline is missing stages: {missing}")
            if extra := [s for s in stage_map if s not in profile.stages]:
                raise WorkflowError(f"Pipeline has unknown stages: {extra}")
            for name, rule in profile.stages.items():
                if stage_map[name].owner != rule.owner:
                    raise WorkflowError(
                        f"'{name}' must be owned by '{rule.owner}', not '{stage_map[name].owner}'"
                    )
                if skipped := set(rule.after) - self._ancestors(stage_map, name):
                    raise WorkflowError(f"'{name}' cannot bypass {sorted(skipped)}")
