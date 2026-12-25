"""The guided run of the eleven-role pipeline: the same commands, more steps.

``guided_run.py`` starts it when that pipeline is active. The owner signs twice before the end:
the start of the work, and the exact specification that passed QA.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any, ClassVar

from core.canonical import canonical_content_hash
from core.exceptions import PermissionDeniedError
from core.pipeline_profiles import CHIEF_OF_STAFF, DIRECTOR, INDEPENDENT_QA, RELEASE_PACKAGES
from core.write_policy import binds
from scripts.workflow.guided_run import (
    FILES_REPORT,
    INITIATIVE,
    INITIATIVES,
    LEDGER,
    QUEUE,
    REVIEWED_FIELDS,
    GuidedRun,
    GuidedRunError,
    PipelineRunResult,
)
from scripts.workflow.runner import SPECIFICATION_ACTION

SCREENING = "0_commercial_screening"
ADVANCE = "0g_screening_decision"
STOP = "0s_stop_confirmation"
RESEARCH = "1_customer_research"
BUILD_DECISION = "5g_build_decision"
SPEC_APPROVAL = "5h_owner_specification_approval"
BUILD = "6b_product_build"
MANIFEST = "6c_file_manifest"
OUTCOMES = ("advance", "hold", "refer")
TASK = "TASK-000001"
_PREFIXES = {"EVD", "DEC", "QA", "HOF", "APR", "SPEC", "LIST", "AEO"}
_VERDICT_FIELDS = (
    "id", "review_type", "target_record_id", "target_record_version", "target_content_hash",
    "reviewer", "verdict", "findings", "blocking_issues", "ufli_deviations",
)
_RELEASE = ("specifications", "manifests", "outward")


class TargetGuidedRun(GuidedRun):
    research_stages = (SCREENING, ADVANCE, STOP, RESEARCH, "2_opportunity_assessment", "3_commercial_validation")
    files_step = BUILD
    prompts: ClassVar = {
        RESEARCH: "customer-research.md",
        "4_product_specification": "specification.md",
        "5_independent_educational_qa": "qa-request.md",
        "6_seo_assessment": "listing-audit.md",
        "6d_final_file_qa": "qa-request.md",
        "6e_listing_finalisation": "listing-audit.md",
        "8b_gtm_educational_claim_qa": "qa-request.md",
        "8br_package_acceptance_qa": "qa-request.md",
    }

    # --- where the run stands --------------------------------------------------------------------

    def _kept(self, kind: str) -> list[dict[str, Any]]:
        return [r for r in self.runner.saved(INITIATIVE, kind) if r.get("status") != "archived"]

    def _screening(self) -> tuple[str, dict[str, Any]] | None:
        """The Director's latest answer about the idea as it stands: advance, hold or refer."""
        assessments = self._kept("opportunity_assessment")
        answers = [
            h for h in self._kept("handoff")
            if h.get("from_agent") == DIRECTOR and all(binds(h, a) for a in assessments)
        ]
        if not answers:
            return None
        latest = max(answers, key=lambda h: h["id"])
        return latest["outcome_summary"].split(":")[0], latest

    def _optional_stages(self) -> set[str]:
        optional = super()._optional_stages()
        screening = self._screening()
        return optional | {STOP} if screening and screening[0] == "refer" else optional

    def _handle(self, ctx: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
        screening = self._screening()
        if screening:
            outcome, handoff = screening
            if cfg["stage"] == ADVANCE and outcome != "hold":
                return {}
            names = [a["id"] for a in self._kept("opportunity_assessment")]
            if cfg["stage"] == STOP and self.runner.decided(INITIATIVE, names, handoff["updated_at"]):
                return {}
        return super()._handle(ctx, cfg)

    def _files_step(self, result: PipelineRunResult) -> str | None:
        if result.waiting_at == BUILD:
            return self._files_problem() or "the finished files must be corrected and checked again"
        return self._files_problem() if MANIFEST in result.completed_stages else None

    def _owner_step(self, stage: str) -> dict[str, Any] | None:
        if stage != SPEC_APPROVAL:
            return None
        return {"role": "owner", "do": "Run 'approval'. The owner signs that file. Then run 'approve'"}

    def _inputs(self, stage: str) -> list[str]:
        """Only the kinds of record this stage works from."""
        wanted = set(self.stages[stage]["inputs"])
        found = []
        for path in super()._inputs(stage):
            prefix = path.rsplit("/", 1)[1].split("-")[0]
            kind = "release_package" if path.startswith(RELEASE_PACKAGES) else (
                prefix if prefix in _PREFIXES
                else self.drive.transport.read_json(path).get("deliverable_type")
            )
            if kind in wanted:
                found.append(path)
        return found

    def next(self) -> dict[str, Any]:
        answer = super().next()
        if answer["step"] == BUILD_DECISION and "blocked" not in answer:
            for path, _doc in self._targets("5_independent_educational_qa"):
                try:
                    self.drive.policy.check_deviations(path)
                except PermissionDeniedError as exc:
                    answer["first"] = (
                        f"{exc}. Save the owner's decision with approving_authority 'owner' and "
                        "owner_confirmation, or a corrected specification"
                    )
        return answer

    def _wanted_kind(self, stage: str) -> str:
        kinds = self.stages[stage]["required_records"]
        return next((k for k in kinds if not self._kept(k)), kinds[0])

    def _wanted(self, stage: str) -> dict[str, Any]:
        if stage == ADVANCE:
            fields = ["outcome", "outcome_summary", "open_gaps", "exit_test", "reversal_condition"]
            return {"kind": "handoff", "fields": fields, "outcome": list(OUTCOMES)}
        answer = super()._wanted(stage)
        if "curriculum_alignment_qa" in answer.get("review_types", ()):
            answer["fields"].append("ufli_deviations")
        if stage == STOP:
            answer["fields"].append("position")
        return answer

    # --- what is saved ---------------------------------------------------------------------------

    def _new_initiative(self) -> dict[str, Any]:
        others = {"owner", CHIEF_OF_STAFF, INDEPENDENT_QA}
        owners = dict.fromkeys(s.owner for s in self.runner.profile.stages.values())
        return {
            "initiative_type": "educational_product",
            "assigned_agents": [a for a in owners if a not in others],
        }

    def _refs(self, records: list[dict[str, Any]]) -> dict[str, Any]:
        refs = [
            {"record_id": r["id"], "version": r["record_version"], "content_hash": canonical_content_hash(r)}
            for r in records
        ]
        return {"bound_refs": refs} if refs else {}

    def _release(self) -> list[dict[str, Any]]:
        groups = self.drive.policy.release_records(INITIATIVE)
        return [doc for group in _RELEASE for _p, doc in groups[group]]

    def _cited(self, kind: str, stage: str) -> dict[str, Any]:
        """Filled in here, so a record cannot name a version it was not written from."""
        if kind == "customer_research":
            return {"evidence_refs": [e["id"] for e in self._kept("evidence")]}
        if kind == "executive_packet":
            return self._refs(self._release())
        stages = [
            name for name, cfg in self.stages.items() if kind in (cfg.get("required_records") or ())
        ]
        if kind == "decision":
            stages = [stage] if stage in stages else []
        rules = self.runner.profile.stages
        cited = dict.fromkeys(c for name in stages for c in rules[name].cites)
        return self._refs([r for c in cited for r in self._kept(c)])

    def _takes_evidence(self, stage: str) -> bool:
        return super()._takes_evidence(stage) or stage == "6_seo_assessment"

    def _researcher(self, stage: str) -> str:
        agent = self.stages[stage]["owner"]
        return agent if agent not in {CHIEF_OF_STAFF, DIRECTOR} else self.stages[RESEARCH]["owner"]

    def _save_handoff(self, stage: str, given: dict[str, Any]) -> str:
        if given.get("outcome") not in OUTCOMES or not given.get("outcome_summary"):
            raise GuidedRunError(f"Give outcome ({', '.join(OUTCOMES)}) and outcome_summary with the reason")
        body = {k: v for k, v in given.items() if k != "outcome"}
        record = {
            "open_gaps": [],
            "exit_test": "The Chief of Staff can read the assessment it names",
            **self._envelope(body, self._next_id("HOF"), DIRECTOR, "submitted"),
            "outcome_summary": f"{given['outcome']}: {given['outcome_summary']}",
            "from_agent": DIRECTOR,
            "to_agent": CHIEF_OF_STAFF,
            "initiative_id": INITIATIVE,
            "task_id": TASK,
            **self._refs(self._kept("opportunity_assessment")),
        }
        self.drive.create_record(INITIATIVES, "agent-handoff", record, principal=self._as(DIRECTOR))
        return record["id"]

    def _save_decision(self, stage: str, given: dict[str, Any]) -> str:
        if given.get("approving_authority") == "owner":
            return self._save_deviation_decision(stage, given)
        if stage == STOP:
            if "position" not in given:
                raise GuidedRunError("State the decision: position go, change or stop")
            names = [a["id"] for a in self._kept("opportunity_assessment")]
            given = {**given, "related_records": [*(given.get("related_records") or []), *names]}
        return super()._save_decision(stage, given)

    def _save_deviation_decision(self, stage: str, given: dict[str, Any]) -> str:
        """The owner's answer about UFLI deviations. The approval they sign next names it."""
        if stage != BUILD_DECISION:
            raise GuidedRunError(f"The owner decides deviations at '{BUILD_DECISION}'")
        if not str(given.get("owner_confirmation") or "").strip():
            raise GuidedRunError("owner_confirmation must say when and how the owner decided this")
        bound = []
        for path, spec in self._targets("5_independent_educational_qa"):
            bound += [spec, self.drive.verify_deliverable_qa(path, review_type="curriculum_alignment_qa")]
        record = {
            **self._envelope(given, self._next_id("DEC"), "owner", given.get("status", "proposed")),
            **self._refs(bound),
        }
        self.drive.create_record(LEDGER, "decision", record, principal=self._as("owner"))
        return record["id"]

    def _save_manifest(self, manifest: dict[str, Any], report: dict[str, Any]) -> None:
        entries = {e["path"]: e for e in manifest["files"]}
        files = [
            {
                "name": f["path"],
                "version": str(entries[f["path"]].get("version", "1")),
                "sha256": f["sha256"],
                "page_count": f["pages"],
                "computed_by": "scripts/quality/check_files.py",
                "proof_ref": manifest["proof_ref"],
            }
            for f in report["files"]
        ]
        summary = f"{len(files)} finished files, viewed by {manifest['viewed_by']}"
        self._save_deliverable(MANIFEST, "product_file_manifest", {"summary": summary, "files": files})

    def files(self, manifest: dict[str, Any], base: Any) -> dict[str, Any]:
        if not str(manifest.get("proof_ref") or "").strip():
            raise GuidedRunError("proof_ref must say where the photo or scan of the test print is kept")
        return super().files(manifest, base)

    # --- QA --------------------------------------------------------------------------------------

    def _targets(self, stage: str) -> list[tuple[str, dict[str, Any]]]:
        group = {
            "5_independent_educational_qa": "specifications",
            "6d_final_file_qa": "manifests",
            "8b_gtm_educational_claim_qa": "outward",
        }.get(stage, "packages")
        return self.drive.policy.release_records(INITIATIVE)[group]

    def _sources(self, stage: str, targets: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Records the work names. For the release package also the verdicts on those records."""
        named = {ref["record_id"] for doc in targets for ref in doc.get("bound_refs") or []}
        names = named - {doc["id"] for doc in targets}
        found = [
            {k: doc[k] for k in REVIEWED_FIELDS if k in doc}
            for _p, doc in self._deliverables() if doc["id"] in names
        ]
        if stage == "8br_package_acceptance_qa":
            for path in self.drive.transport.list_paths(self.runner.profile.folders["quality_review"]):
                if path.endswith(".json"):
                    verdict = self.drive.transport.read_json(path)
                    if verdict.get("target_record_id") in names:
                        found.append({k: verdict[k] for k in _VERDICT_FIELDS if k in verdict})
        return found

    def _shows_files(self, stage: str) -> bool:
        return super()._shows_files(stage) and (self.folder / FILES_REPORT).is_file()

    # --- owner approval --------------------------------------------------------------------------

    def _approval_asked(self, step: dict[str, Any]) -> dict[str, Any] | None:
        if step["step"] == SCREENING and "signed owner approval" in step.get("blocked", ""):
            return {
                "title": f"Start work on {INITIATIVE}",
                "scope": "draft_preparation",
                "authorized_action": "start_initiative",
                "approval_stage": "draft_approval",
                "target": self._initiative(),
                "days": 30,
            }
        if step["step"] != SPEC_APPROVAL or "blocked" in step:
            return None
        _path, spec = self._targets("5_independent_educational_qa")[0]
        return {
            "title": f"Build {spec['id']} for {INITIATIVE}",
            "scope": "product_investment",
            "authorized_action": SPECIFICATION_ACTION,
            "approval_stage": "production_investment_approval",
            # The signature then covers which deviation decisions the owner confirmed.
            "related_records": [d["id"] for d in self._kept("decision") if binds(d, spec)],
            "target": spec,
            "days": 60,
        }

    def _approval_id(self, target: dict[str, Any]) -> str:
        """The request for this exact version, or a new number if there is none that still holds."""
        for path in reversed(self.drive.transport.list_paths(QUEUE)):
            if not re.search(r"/APR-[0-9]{6}\.json$", path):
                continue
            held = self.drive.transport.read_json(path)
            if (
                held.get("target_record_id") == target["id"]
                and held.get("target_content_hash") == canonical_content_hash(target)
                and datetime.fromisoformat(held["expires_at"]) > datetime.now(UTC)
            ):
                return held["id"]
        return self._next_id("APR")

    def approve(self, signed: dict[str, Any]) -> dict[str, Any]:
        answer = super().approve(signed)
        if signed["target_record_id"] == INITIATIVE and not self.drive.transport.exists(
            f"{INITIATIVES}/{TASK}.json"
        ):
            initiative = self._initiative()
            record = {
                **self._envelope({"title": initiative["title"]}, TASK, CHIEF_OF_STAFF, "pending"),
                "initiative_id": INITIATIVE,
                "assigned_to": DIRECTOR,
                "objective": f"Take {INITIATIVE} from screening to a complete release package",
                "acceptance_criteria": initiative["acceptance_criteria"],
                "deliverable_type": "executive_packet",
                "dependencies": [],
                "deliverables": [],
            }
            self.drive.create_record(INITIATIVES, "task", record, principal=self._as(CHIEF_OF_STAFF))
        return answer
