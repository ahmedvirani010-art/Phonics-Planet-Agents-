"""Minimum reliable workflow runner executing the Phonics Planet product pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

from integrations.google_drive.drive_memory import DriveMemoryClient, PermissionDeniedError

REPO_ROOT = Path(__file__).resolve().parents[2]
PIPELINE_PATH = REPO_ROOT / "workflows" / "end-to-end-product-pipeline.yaml"

StageHandler = Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]


@dataclass
class PipelineRunResult:
    initiative_id: str
    completed_stages: list[str]
    skipped_stages: list[str]
    stage_outputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    blocked_at: str | None = None
    block_reason: str | None = None


class WorkflowRunner:
    """Executes workflows/end-to-end-product-pipeline.yaml with governance and QA gates."""

    def __init__(
        self,
        drive: DriveMemoryClient,
        pipeline_path: Path = PIPELINE_PATH,
    ):
        self.drive = drive
        self.pipeline = yaml.safe_load(pipeline_path.read_text(encoding="utf-8"))

    def run(
        self,
        initiative_id: str,
        handlers: dict[str, StageHandler],
        conditional_stages: set[str] | None = None,
        stop_before_stage: str | None = None,
    ) -> PipelineRunResult:
        enabled_conditionals = conditional_stages or set()
        completed: list[str] = []
        skipped: list[str] = []
        outputs: dict[str, dict[str, Any]] = {}

        for stage_cfg in self.pipeline.get("stages", []):
            stage_id = stage_cfg["stage"]
            if stop_before_stage and stage_id == stop_before_stage:
                break

            if stage_cfg.get("conditional") and stage_id not in enabled_conditionals:
                skipped.append(stage_id)
                continue

            deps = stage_cfg.get("depends_on", [])
            missing_deps = [d for d in deps if d not in completed]
            if missing_deps:
                return PipelineRunResult(
                    initiative_id=initiative_id,
                    completed_stages=completed,
                    skipped_stages=skipped,
                    stage_outputs=outputs,
                    blocked_at=stage_id,
                    block_reason=f"Unmet dependencies: {missing_deps}",
                )

            owner_agent = stage_cfg["owner"]
            self.drive.enforcer.authenticate_agent(owner_agent)

            handler = handlers.get(stage_id)
            if handler is None:
                return PipelineRunResult(
                    initiative_id=initiative_id,
                    completed_stages=completed,
                    skipped_stages=skipped,
                    stage_outputs=outputs,
                    blocked_at=stage_id,
                    block_reason=f"No handler registered for stage '{stage_id}'",
                )

            ctx = self.drive.get_context(owner_agent, initiative_id=initiative_id)
            ctx["upstream_outputs"] = {
                dep: outputs[dep]
                for dep in [*deps, *stage_cfg.get("optional_depends_on", [])]
                if dep in outputs
            }

            result = handler(ctx, stage_cfg)
            if stage_id in {"5_independent_educational_qa", "8b_gtm_educational_claim_qa"}:
                if result.get("verdict") != "pass":
                    return PipelineRunResult(
                        initiative_id=initiative_id,
                        completed_stages=completed,
                        skipped_stages=skipped,
                        stage_outputs=outputs,
                        blocked_at=stage_id,
                        block_reason=f"QA gate failed at {stage_id}: verdict={result.get('verdict')}",
                    )

            outputs[stage_id] = result
            completed.append(stage_id)
            self.drive.save_checkpoint(
                f"pipeline-{initiative_id}-{stage_id}",
                {"initiative_id": initiative_id, "stage": stage_id, "status": "completed"},
                agent_id="agent-chief-of-staff",
            )

        return PipelineRunResult(
            initiative_id=initiative_id,
            completed_stages=completed,
            skipped_stages=skipped,
            stage_outputs=outputs,
        )
