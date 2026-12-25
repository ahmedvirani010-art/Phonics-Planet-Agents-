"""Guide one session through the product pipeline, one role at a time, up to owner approval.

    guided_run.py start    --folder DIR --request request.json
    guided_run.py next     --folder DIR
    guided_run.py save     --folder DIR --record record.json
    guided_run.py review   --folder DIR
    guided_run.py findings --folder DIR --reply reply.json
    guided_run.py files    --folder DIR --manifest manifest.json
    guided_run.py approval --folder DIR --out approval.json
    guided_run.py approve  --folder DIR --signed approval.json
    guided_run.py status   --folder DIR
    guided_run.py report   --folder DIR

The run folder holds business data, so it must be outside this repository. Every save goes through
the normal write rules. Nothing here publishes: the run ends when the owner packet is ready.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from typing import Any

from jsonschema import ValidationError, validate

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.canonical import canonical_content_hash
from core.exceptions import ApprovalError, PhonicsPlanetError
from core.pipeline_profiles import active_profile
from core.write_policy import REQUIRED_CONTENT, acceptance_mark
from integrations.command_centre.gateway import ExecutiveCommandCentre
from integrations.google_drive.drive_memory import DriveMemoryClient
from integrations.google_drive.transport import LocalDirectoryDriveTransport
from scripts.quality.check_decodable import check as check_words
from scripts.quality.check_files import check_manifest
from scripts.workflow.runner import (
    FIRST_APPROVED_STAGE,
    OPPOSITE,
    REPO_ROOT,
    PipelineRunResult,
    WorkflowRunner,
)
from services.approval_service import key_fingerprint, owner_public_key

INITIATIVE = "INIT-000001"
APPROVAL = "APR-000001"
COS = "agent-chief-of-staff"
INITIATIVES = "03 - Active Initiatives"
LEDGER = "05 - Decisions and Approvals/Decision Ledger"
QUEUE = "05 - Decisions and Approvals/Owner Approval Queue"
QA_FOLDER = "09 - Business Deliverables/Quality Assurance"
FILES_STEP = "final_files"
FILES_REPORT = "file-check.json"
LOG = "run-log.jsonl"
AGENT_REVIEWS = "qa-agent-reviews.json"
REVIEW_FOLDER = "qa-review"
QA_AGENT_FILE = ".claude/agents/independent-qa-reviewer.md"
SERIOUS = frozenset({"S1", "S2"})
# Kinds that must say go, change or stop, so opposite advice is noticed.
POSITIONED = frozenset(
    {"opportunity_assessment", "product_specification", "listing_audit", "listing_draft"}
)
# Kinds a buyer or reader sees. They list their claims and name the specification they rest on.
OUTWARD = frozenset({"listing_audit", "listing_draft", "aeo_content", "marketing_campaign"})
# What the reviewer sees of the work. The author's summary and notes are left out.
REVIEWED_FIELDS = (
    "id", "record_version", "deliverable_type", "content", "introduced_educational_claims", "based_on",
    "bound_refs", "files",
)
SETTINGS = "run-settings.json"
AEO_STAGE = "7_aeo_assessment"
APPROVAL_STAGE = "9_owner_approval"
SIGNING_PAGE = "scripts/approval/owner-signing-page.html"
# More evidence may still be added while the idea is being judged.
RESEARCH_STAGES = ("1_customer_research", "2_opportunity_assessment", "3_commercial_validation")
PREFIX = {
    "product_specification": "SPEC",
    "listing_audit": "LIST",
    "listing_draft": "LIST",
    "aeo_content": "AEO",
    "marketing_campaign": "MKT",
}
PROMPTS = {
    "1_customer_research": "customer-research.md",
    "4_product_specification": "specification.md",
    "5_independent_educational_qa": "qa-request.md",
    "8b_gtm_educational_claim_qa": "qa-request.md",
    "6_seo_assessment": "listing-audit.md",
}
OWNER_CHECK_STAGE = "8c_cos_deliverable_qa"
# The part of the pipeline a review of this kind of work reports on.
REVIEWED_STAGE = {
    "product_specification": "product_specification",
    "listing_audit": "seo_assessment",
    "listing_draft": "seo_assessment",
    "aeo_content": "aeo_assessment",
    "marketing_campaign": "marketing_preparation",
    "product_file_manifest": "final_files",
    "executive_packet": "release_package",
}


# The same shape the quality-review format stores.
_FINDINGS = json.loads(
    (REPO_ROOT / "schemas" / "quality-review.schema.json").read_text(encoding="utf-8")
)["properties"]["agent_findings"]


class GuidedRunError(PhonicsPlanetError):
    """The requested step is not possible now."""


class GuidedRun:
    """The earlier pipeline. ``guided_target.py`` changes what the eleven-role pipeline does otherwise."""

    research_stages = RESEARCH_STAGES
    prompts = PROMPTS
    files_step = FILES_STEP

    def __init__(self, folder: Path) -> None:
        self.folder = folder.resolve()
        if self.folder == REPO_ROOT or REPO_ROOT in self.folder.parents:
            raise GuidedRunError("Keep the run folder outside the repository: it holds business data")
        self.drive = DriveMemoryClient(LocalDirectoryDriveTransport(self.folder / "records"))
        self.runner = WorkflowRunner(self.drive)
        self.centre = ExecutiveCommandCentre(self.drive)
        self.stages = {s["stage"]: s for s in self.runner.pipeline["stages"]}
        self.reviews = self.runner.profile.reviews

    # --- helpers ---------------------------------------------------------------------------------

    def _as(self, agent: str) -> Any:
        return self.drive.enforcer.auth_authority.issue_principal(
            agent, assigned_initiatives={INITIATIVE}
        )

    def _log(self, event: str, **details: Any) -> None:
        with (self.folder / LOG).open("a", encoding="utf-8") as log:
            log.write(json.dumps({"at": ExecutiveCommandCentre.now_iso(), "event": event, **details}) + "\n")

    def _next_id(self, prefix: str) -> str:
        used = [
            int(m[1])
            for p in self.drive.transport.list_paths("")
            if (m := re.search(rf"/{prefix}-([0-9]{{6}})\.json$", p))
        ]
        return f"{prefix}-{max(used, default=0) + 1:06d}"

    def _envelope(self, record: dict[str, Any], record_id: str, agent: str, status: str) -> dict:
        now = ExecutiveCommandCentre.now_iso()
        return {
            "schema_version": "1.0.0",
            "title": f"{record_id} for {INITIATIVE}",
            "approval_status": "not_required",
            "evidence_refs": [],
            **record,
            "id": record_id,
            "status": status,
            "created_at": now,
            "updated_at": now,
            "created_by": agent,
            "owner": agent,
            "related_records": sorted({INITIATIVE, *(record.get("related_records") or [])}),
            "record_version": 1,
        }

    def _initiative(self) -> dict[str, Any]:
        try:
            return self.drive.transport.read_json(f"{INITIATIVES}/{INITIATIVE}.json")
        except FileNotFoundError:
            raise GuidedRunError("No run here yet. Use 'start' first") from None

    def _deliverables(self) -> list[tuple[str, dict[str, Any]]]:
        specs, others = self.drive.policy.split_deliverables(INITIATIVE)
        return [*specs, *others]

    def _spec(self) -> tuple[str, dict[str, Any]] | None:
        specs, _ = self.drive.policy.split_deliverables(INITIATIVE)
        return specs[0] if specs else None

    def _optional_stages(self) -> set[str]:
        settings = json.loads((self.folder / SETTINGS).read_text(encoding="utf-8"))
        return {AEO_STAGE} if settings["aeo"] else set()

    def _handle(self, ctx: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
        """Called for a stage that saved records do not show as finished."""
        return {"waiting_for": cfg["owner"]}

    def _position(self) -> PipelineRunResult:
        """Where the run stands, worked out from the saved records."""
        self._initiative()
        return self.runner.run(
            INITIATIVE,
            handlers=dict.fromkeys(self.stages, self._handle),
            conditional_stages=self._optional_stages(),
            resume=True,
        )

    def _files_step(self, result: PipelineRunResult) -> str | None:
        """Why a person must build or check the finished files now, if they must."""
        done = "5_independent_educational_qa" in result.completed_stages
        return self._files_problem() if done else None

    def _owner_step(self, stage: str) -> dict[str, Any] | None:
        """What the owner must do at this stage, before the end of the run."""
        return None

    def _files_problem(self) -> str | None:
        """Why the finished files are not cleared, if they are not."""
        path = self.folder / FILES_REPORT
        if not path.is_file():
            return "the finished files have not been checked"
        report = json.loads(path.read_text(encoding="utf-8"))
        _spec_path, spec = self._spec() or ("", {})
        if report["specification_hash"] != canonical_content_hash(spec):
            return "the specification changed after the files were checked"
        if not report["passed"]:
            return "the last file check did not pass"
        for item in report["files"]:
            held = Path(item["location"])
            if not held.is_file() or hashlib.sha256(held.read_bytes()).hexdigest() != item["sha256"]:
                return f"{item['path']} changed after it was checked"
        return None

    # --- commands --------------------------------------------------------------------------------

    def start(self, request: dict[str, Any]) -> dict[str, Any]:
        if (self.folder / "records" / INITIATIVES / f"{INITIATIVE}.json").exists():
            raise GuidedRunError("This folder already holds a run. Use a new folder")
        if not request.get("title") or not request.get("acceptance_criteria"):
            raise GuidedRunError("The request needs a title and acceptance_criteria")
        self.drive.transport.write_json(
            "00 - Master Index and Context/Master-Memory-Index.json",
            {"schema_version": "1.0.0", "project": "Guided run", "indexed_records": []},
        )
        record = {
            **self._envelope({"title": request["title"]}, INITIATIVE, COS, "researching"),
            # Always owner-level: nobody can check here who lowered it.
            "authority_tier": "level_3",
            "priority_score": request.get("priority_score", 0),
            "acceptance_criteria": request["acceptance_criteria"],
        }
        record["related_records"] = []
        record |= self._new_initiative()
        self.drive.create_record(INITIATIVES, "initiative", record, principal=self._as(COS))
        settings = {"aeo": bool(request.get("aeo"))}
        (self.folder / SETTINGS).write_text(json.dumps(settings), encoding="utf-8")
        self._log("start", title=request["title"])
        return self.next()

    def _new_initiative(self) -> dict[str, Any]:
        return {}

    def _inputs(self, stage: str) -> list[str]:
        """Paths of the saved records this stage may need."""
        return [
            p for p in self.drive.transport.list_paths("")
            if re.search(r"/(EVD|DEC|DELIV|SPEC|LIST|AEO|MKT|QA)-[0-9]{6}\.json$", p)
            and "/Checkpoints/" not in p
        ]

    def next(self) -> dict[str, Any]:
        """The one thing to do now."""
        result = self._position()
        done = result.completed_stages
        stage = result.waiting_at or result.blocked_at or ""
        base = {"done": done, "step": stage}
        if problem := self._files_step(result):
            return {
                "done": done,
                "step": self.files_step,
                "role": "person",
                "do": "Build the files, look at every page and a test print, then run 'files'",
                "why": problem,
            }
        if result.blocked_at:
            answer = {**base, "blocked": result.block_reason}
            if "signed owner approval" in (result.block_reason or ""):
                answer["do"] = "Run 'approval'. The owner signs that file. Then run 'approve'"
            elif OPPOSITE in (result.block_reason or ""):
                answer["do"] = (
                    "Save a decision with 'position' that names the records it overrules, "
                    "or a corrected version of one of these records"
                )
            elif "DECISION REQUIRED" in (result.block_reason or ""):
                answer["do"] = "Save a decision record that names the deliverable"
            return answer
        if stage == APPROVAL_STAGE:
            return {
                **base,
                "role": "owner",
                "do": "Owner decides. The guided run ends here and publishes nothing",
                "packet": [
                    {"id": d["id"], "version": d["record_version"], "hash": canonical_content_hash(d)}
                    for _p, d in self._deliverables()
                ],
            }
        if owner_step := self._owner_step(stage):
            return {**base, **owner_step}
        cfg = self.stages[stage]
        answer = {
            **base,
            "role": cfg["owner"],
            "skills": [s for s in cfg["skills"] if s not in {"memory-retrieval", "memory-handoff"}],
            "inputs": self._inputs(stage),
            "save": self._wanted(stage),
        }
        if stage in self.prompts:
            answer["prompt"] = f"docs/prompts/{self.prompts[stage]}"
        rework = [
            {"record": doc["id"], "review": review["id"], "findings": review["findings"],
             "blocking_issues": review.get("blocking_issues", [])}
            for doc, review, _n in self.runner.failed_reviews(INITIATIVE)
            if stage in self.runner.redo_stages(doc, review["review_type"])
        ]
        rework += [
            {"record": doc["id"], "findings": ["The specification changed after this was written"]}
            for doc in self.runner.outdated(INITIATIVE)
            if self.runner.author_stage(doc) == stage
        ]
        if rework:
            answer["rework"] = rework
        if stage in self.reviews and (unread := self._unread(stage)[1]):
            names = ", ".join(d["id"] for d in unread)
            answer["first"] = f"Run 'review' for {names}. Start {QA_AGENT_FILE}. Then 'findings'"
        return answer

    def _wanted(self, stage: str) -> dict[str, Any]:
        if stage in self.reviews:
            fields = ["verdict", "findings", "blocking_issues"]
            if stage != OWNER_CHECK_STAGE:
                fields.append("human_reviewer")
            fields.append("answers")
            waiting = self._to_review(stage)
            answer = {
                "kind": "quality_review",
                "fields": fields,
                "targets": list(dict.fromkeys(d["id"] for _t, d in waiting)),
            }
            if len(self.reviews[stage]) > 1:
                answer["review_types"] = list(dict.fromkeys(t for t, _d in waiting))
                fields.append("review_type")
            return answer
        kind = self._wanted_kind(stage)
        if kind == "evidence":
            return {"kind": kind, "fields": ["source_type", "origin", "locator", "finding", "limitations"]}
        if kind == "decision":
            return {
                "kind": kind,
                "fields": ["status", "decision_required", "alternatives", "recommended_option", "rationale"],
            }
        fields = ["summary", "content", *(["position"] if kind in POSITIONED else [])]
        return {"kind": kind, "fields": fields, "content": list(REQUIRED_CONTENT[kind])}

    def _wanted_kind(self, stage: str) -> str:
        return self.stages[stage]["required_records"][0]

    def _targets(self, stage: str) -> list[tuple[str, dict[str, Any]]]:
        """Deliverables this QA stage is about."""
        specs, others = self.drive.policy.split_deliverables(INITIATIVE)
        if stage == "5_independent_educational_qa":
            return specs
        return [
            (p, d) for p, d in others
            if d.get("deliverable_type") != "opportunity_assessment"
            and (stage != "8b_gtm_educational_claim_qa" or d.get("introduced_educational_claims"))
        ]

    def _to_review(self, stage: str) -> list[tuple[str, dict[str, Any]]]:
        """Each review type and deliverable that still needs a pass at this stage."""
        waiting = []
        for path, doc in self._targets(stage):
            for review_type in self.reviews[stage]:
                try:
                    self.drive.verify_deliverable_qa(path, review_type=review_type)
                except PhonicsPlanetError:
                    waiting.append((review_type, doc))
        return waiting

    def save(self, given: dict[str, Any]) -> dict[str, Any]:
        """Save one record as the role whose turn it is."""
        step = self.next()
        stage = step["step"]
        ruling = "decision_required" in given and (
            "position" in given or "DECISION REQUIRED" in step.get("blocked", "")
        )
        if ruling and stage != self.research_stages[0]:
            saved = self._save_decision(stage, given)
        elif "finding" in given and "source_type" in given and self._takes_evidence(stage):
            saved = self._save_evidence(stage, given)
        elif ("blocked" not in step or OPPOSITE in step["blocked"]) and (
            author := self._revises(stage, given)
        ):
            saved = self._save_deliverable(author, given["deliverable_type"], given)
        elif stage == APPROVAL_STAGE or step.get("role") in {"person", "owner"} or "blocked" in step:
            raise GuidedRunError(f"Nothing can be saved at '{stage}': {step.get('do') or step['blocked']}")
        elif stage in self.reviews:
            saved = self._save_review(stage, given)
        elif step["save"]["kind"] == "evidence":
            saved = self._save_evidence(stage, given)
        elif step["save"]["kind"] == "decision":
            saved = self._save_decision(stage, given)
        elif step["save"]["kind"] == "handoff":
            saved = self._save_handoff(stage, given)
        else:
            saved = self._save_deliverable(stage, step["save"]["kind"], given)
        self._log("save", stage=stage, record=saved, verdict=given.get("verdict"))
        return {"saved": saved, "next": self.next()}

    def _revises(self, stage: str, given: dict[str, Any]) -> str | None:
        """The author stage, when the record is a new version of an earlier deliverable.

        A new version loses its reviews, so the run goes back to them by itself.
        """
        kind = given.get("deliverable_type")
        held = next((d for _p, d in self._deliverables() if d.get("deliverable_type") == kind), None)
        author = self.runner.author_stage(held) if held else None
        return author if author != stage else None

    def _takes_evidence(self, stage: str) -> bool:
        return stage in self.research_stages

    def _researcher(self, stage: str) -> str:
        return self.stages[RESEARCH_STAGES[0]]["owner"]

    def _cited(self, kind: str, stage: str) -> dict[str, Any]:
        """What a new record of this kind must name. The earlier pipeline asks for nothing."""
        return {}

    def _save_handoff(self, stage: str, given: dict[str, Any]) -> str:
        raise GuidedRunError("This pipeline saves no handoff here")

    def _save_evidence(self, stage: str, given: dict[str, Any]) -> str:
        agent = self._researcher(stage)
        record = self._envelope(given, self._next_id("EVD"), agent, "captured")
        self.drive.append_evidence(record, principal=self._as(agent))
        return record["id"]

    def _save_decision(self, stage: str, given: dict[str, Any]) -> str:
        record = {
            "approving_authority": COS,
            **self._envelope(given, self._next_id("DEC"), COS, given.get("status", "proposed")),
            **self._cited("decision", stage),
        }
        if decided := given.get("position"):
            # Written here, so the decision cannot misstate what it overrules.
            others = {i: p for i, p in self.runner.positions(INITIATIVE).items() if p != decided}
            unnamed = sorted(set(others) - set(record["related_records"]))
            if unnamed:
                raise GuidedRunError(f"Name in related_records what this overrules: {unnamed}")
            record["overruled_positions"] = others
        self.drive.create_record(LEDGER, "decision", record, principal=self._as(COS))
        return record["id"]

    def _save_deliverable(self, stage: str, kind: str, given: dict[str, Any]) -> str:
        agent = self.stages[stage]["owner"]
        if kind == "product_specification":
            self._refuse_false_decodable_claim(given.get("content") or {})
        elif kind in OUTWARD and "introduced_educational_claims" not in given:
            raise GuidedRunError("List introduced_educational_claims, or [] if there are none")
        if kind in POSITIONED and "position" not in given:
            raise GuidedRunError("State your position: go, change or stop")
        folder = self.runner.profile.folders[kind]
        held = next((d for _p, d in self._deliverables() if d.get("deliverable_type") == kind), None)
        body = {**given, "initiative_id": INITIATIVE, "deliverable_type": kind, **self._cited(kind, stage)}
        body.pop("based_on", None)
        if kind in OUTWARD and (spec := self._spec()):
            mark = acceptance_mark(spec[1])
            body["based_on"] = {
                "record_id": spec[1]["id"],
                "record_version": mark["record_version"],
                "body_hash": mark["body_hash"],
            }
        # Saved as submitted, so the write rules check that the content is complete.
        record = self._envelope(
            body, held["id"] if held else self._next_id(PREFIX.get(kind, "DELIV")), agent, "submitted_for_review"
        )
        if held is None:
            self.drive.create_record(folder, "deliverable", record, principal=self._as(agent))
        else:
            record["created_at"] = held["created_at"]
            record["record_version"] = held["record_version"] + 1
            self.drive.update_record(
                folder, "deliverable", record["id"], record, held["record_version"],
                principal=self._as(agent),
            )
        return record["id"]

    @staticmethod
    def _refuse_false_decodable_claim(content: dict[str, Any]) -> None:
        if "decodable" not in content:
            raise GuidedRunError("Say whether content.decodable is true or false")
        if not content["decodable"]:
            return
        text = "\n".join(_page_lines(content))
        report = check_words(
            text, content.get("taught_units") or [], content.get("taught_exceptions") or []
        )
        if not report["decodable_claim_allowed"]:
            raise GuidedRunError(f"Not decodable as claimed. Untaught words: {report['untaught']}")

    def _save_review(self, stage: str, given: dict[str, Any]) -> str:
        agent = self.stages[stage]["owner"]
        person = str(given.get("human_reviewer") or "").strip()
        if stage != OWNER_CHECK_STAGE and not person:
            raise GuidedRunError(
                "human_reviewer must name the person who did this review. The session that wrote the "
                "work cannot pass it"
            )
        open_reviews = self._to_review(stage)
        review_type = given.get("review_type") or next((t for t, _d in open_reviews), None)
        if review_type not in {t for t, _d in open_reviews}:
            raise GuidedRunError(f"review_type must be one of {sorted({t for t, _d in open_reviews})}")
        waiting = {d["id"]: d for t, d in open_reviews if t == review_type}
        target_id = given.get("target_record_id") or next(iter(waiting), None)
        if target_id not in waiting:
            raise GuidedRunError(f"target_record_id must be one of {sorted(waiting)}")
        target = waiting[target_id]
        # A review of an older version must not pass a newer one.
        if given.get("target_content_hash", canonical_content_hash(target)) != canonical_content_hash(target):
            raise GuidedRunError(f"{target_id} changed since this review was written")
        verdict = given.get("verdict")
        checked = self._agent_reviews().get(self._review_key(review_type, target))
        given = {k: v for k, v in given.items() if k != "agent_findings"}
        if verdict == "pass":
            self._refuse_unchecked_pass(target_id, checked, given)
        if checked is not None:
            given["agent_findings"] = checked["findings"]
        record = {
            "blocking_issues": [],
            **self._envelope(
                given,
                self._next_id("QA"),
                agent,
                "completed" if verdict == "pass" else "remediation_required",
            ),
            "review_type": review_type,
            "reviewer": agent,
            "target_record_id": target_id,
            "target_record_version": target["record_version"],
            "target_content_hash": canonical_content_hash(target),
            "reviewed_stage": REVIEWED_STAGE[target["deliverable_type"]],
        }
        self.drive.create_record(QA_FOLDER, "quality-review", record, principal=self._as(agent))
        return record["id"]

    # --- the separate QA reviewer ----------------------------------------------------------------

    @staticmethod
    def _review_key(review_type: str, target: dict[str, Any]) -> str:
        return f"{review_type} {target['id']} {canonical_content_hash(target)}"

    def _agent_reviews(self) -> dict[str, Any]:
        path = self.folder / AGENT_REVIEWS
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}

    def _unread(self, stage: str) -> tuple[str, list[dict[str, Any]]]:
        """The next review type, and its records the separate reviewer has not seen."""
        held = self._agent_reviews()
        waiting = self._to_review(stage)
        unread = [(t, d) for t, d in waiting if self._review_key(t, d) not in held]
        first = (unread or waiting or [("", {})])[0][0]
        return first, [d for t, d in unread if t == first]

    def _sources(self, stage: str, targets: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Records the reviewer needs beside the work and its evidence."""
        spec = self._spec()
        if spec is None or stage == "5_independent_educational_qa":
            return []
        return [{k: spec[1][k] for k in REVIEWED_FIELDS if k in spec[1]}]

    def _shows_files(self, stage: str) -> bool:
        return stage != "5_independent_educational_qa"

    @staticmethod
    def _refuse_unchecked_pass(
        target_id: str, checked: dict[str, Any] | None, given: dict[str, Any]
    ) -> None:
        if checked is None:
            raise GuidedRunError(
                f"The separate QA reviewer has not checked this version of {target_id}. Run 'review'"
            )
        answered = {
            a.get("finding") for a in given.get("answers") or [] if str(a.get("answer") or "").strip()
        }
        serious = {n for n, f in enumerate(checked["findings"], 1) if f["severity"] in SERIOUS}
        if serious - answered:
            raise GuidedRunError(
                f"Correct {target_id}, or answer S1 and S2 findings {sorted(serious - answered)} in "
                "'answers' before a pass"
            )
        if serious and not str(given.get("human_reviewer") or "").strip():
            raise GuidedRunError("human_reviewer must name the person who answered the findings")

    def _qa_stage(self) -> str:
        stage = self.next()["step"]
        if stage not in self.reviews:
            raise GuidedRunError(f"Nothing is waiting for QA at '{stage}'")
        return stage

    def review(self) -> dict[str, Any]:
        """Lay out what the separate reviewer may see: the work, its sources and nothing else."""
        stage = self._qa_stage()
        place = self.folder / REVIEW_FOLDER
        if place.exists():
            shutil.rmtree(place)
        place.mkdir()

        def put(name: str, data: Any) -> None:
            (place / name).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

        review_type, targets = self._unread(stage)
        if not targets:
            raise GuidedRunError("The separate reviewer has already checked every waiting version")
        for doc in targets:
            put(f"{doc['id']}.json", {k: doc[k] for k in REVIEWED_FIELDS if k in doc})
        for path in self.drive.transport.list_paths("08 - Research and Evidence"):
            if re.search(r"/EVD-[0-9]{6}\.json$", path):
                source = self.drive.transport.read_json(path)
                keep = ("id", "source_type", "origin", "locator", "finding", "limitations")
                put(f"source-{source['id']}.json", {k: source[k] for k in keep if k in source})
        copied = []
        for source in self._sources(stage, targets):
            put(f"source-{source['id']}.json", source)
        if self._shows_files(stage):
            report = json.loads((self.folder / FILES_REPORT).read_text(encoding="utf-8"))
            for number, item in enumerate(report["files"], 1):
                name = f"file-{number}-{Path(item['path']).name}"
                shutil.copyfile(item["location"], place / name)
                copied.append(name)
        put(
            "TASK.json",
            {
                "review_type": review_type,
                "checklist": str(REPO_ROOT / "skills/educational-quality-assurance/SKILL.md"),
                "targets": [
                    {"target_record_id": d["id"], "target_content_hash": canonical_content_hash(d)}
                    for d in targets
                ],
                "finished_files": copied,
            },
        )
        self._log("review", stage=stage, targets=[d["id"] for d in targets])
        return {"folder": str(place), "agent": QA_AGENT_FILE, "targets": [d["id"] for d in targets]}

    def findings(self, reply: dict[str, Any]) -> dict[str, Any]:
        """Keep the reviewer's answer as given. One answer per version: it cannot be asked again."""
        stage = self._qa_stage()
        held = self._agent_reviews()
        review_type = self._unread(stage)[0]
        waiting = {d["id"]: d for t, d in self._to_review(stage) if t == review_type}
        reviews = reply.get("reviews")
        if not isinstance(reviews, list) or not reviews:
            raise GuidedRunError("The reply needs a list 'reviews'")
        for item in reviews:
            target = waiting.get(str(item.get("target_record_id")))
            if target is None or item.get("target_content_hash") != canonical_content_hash(target):
                raise GuidedRunError("The reply is about a record or version that is not waiting for QA")
            key = self._review_key(review_type, target)
            if key in held:
                raise GuidedRunError(f"{target['id']} already has a review of this version")
            for name in ("findings", "not_checked"):
                if not isinstance(item.get(name), list):
                    raise GuidedRunError(f"Each review needs the list '{name}', which may be empty")
            validate(item["findings"], _FINDINGS)
            held[key] = {
                "findings": item["findings"],
                "not_checked": item["not_checked"],
                "saved_at": ExecutiveCommandCentre.now_iso(),
            }
        (self.folder / AGENT_REVIEWS).write_text(
            json.dumps(held, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        self._log("findings", stage=stage, records=[i["target_record_id"] for i in reviews])
        return {
            "findings": [
                {"record": i["target_record_id"], "number": n, **f}
                for i in reviews for n, f in enumerate(i["findings"], 1)
            ],
            "not_checked": [text for i in reviews for text in i["not_checked"]],
            "next": self.next(),
        }

    def _save_manifest(self, manifest: dict[str, Any], report: dict[str, Any]) -> None:
        """The earlier pipeline keeps the file check beside the records, not among them."""

    def files(self, manifest: dict[str, Any], base: Path) -> dict[str, Any]:
        """Check the finished files against the specification that passed QA."""
        if self.next()["step"] != self.files_step:
            raise GuidedRunError("Files are checked after educational QA has passed")
        if not str(manifest.get("viewed_by") or "").strip() or manifest.get("test_print") is not True:
            raise GuidedRunError(
                "A person must view every page and a test print: set viewed_by and test_print"
            )
        _path, spec = self._spec() or ("", {})
        expected = list(_page_lines(spec["content"]))
        entries = manifest.get("files") or []
        for entry in entries:
            entry.setdefault("text", expected)
        report = check_manifest(manifest, base)
        for item in report["files"]:
            item["location"] = str((base / item["path"]).resolve())
        report |= {
            "specification_hash": canonical_content_hash(spec),
            "viewed_by": manifest["viewed_by"],
            "checked_at": ExecutiveCommandCentre.now_iso(),
        }
        (self.folder / FILES_REPORT).write_text(json.dumps(report, indent=2), encoding="utf-8")
        if report["passed"]:
            self._save_manifest(manifest, report)
        self._log("files", stage=self.files_step, passed=report["passed"])
        return {"passed": report["passed"], "files": report["files"], "next": self.next()}

    def _approval_asked(self, step: dict[str, Any]) -> dict[str, Any] | None:
        """What the owner is asked to sign at this step, if anything."""
        if step["step"] != FIRST_APPROVED_STAGE or "signed owner approval" not in step.get("blocked", ""):
            return None
        return {
            "title": f"Start work on {INITIATIVE}",
            "scope": "product_investment",
            "authorized_action": "start_initiative",
            "approval_stage": "production_investment_approval",
            "target": self._initiative(),
            "days": 30,
        }

    def _approval_id(self, target: dict[str, Any]) -> str:
        return APPROVAL

    def approval(self) -> dict[str, Any]:
        """The exact record the owner signs."""
        step = self.next()
        asked = self._approval_asked(step)
        if asked is None:
            raise GuidedRunError("No owner approval is needed now")
        target, days = asked.pop("target"), asked.pop("days")
        approval_id = self._approval_id(target)
        path = f"{QUEUE}/{approval_id}.json"
        if not self.drive.transport.exists(path):
            expires = (datetime.now(UTC) + timedelta(days=days)).isoformat().replace("+00:00", "Z")
            request = {
                **self._envelope(asked, approval_id, COS, "pending"),
                "approval_status": "pending",
                "authority_tier": "level_3",
                "target_record_id": target["id"],
                "target_record_version": target["record_version"],
                "target_content_hash": canonical_content_hash(target),
                "approved_by": COS,
                "expires_at": expires,
            }
            self.centre.submit_owner_approval_request(self._as(COS), request)
            self._log("approval", stage=step["step"], record=approval_id)
        held = self.drive.transport.read_json(path)
        if held["status"] != "pending":
            raise GuidedRunError(f"{approval_id} is '{held['status']}' and cannot be asked again")
        return self.centre.prepare_owner_decision(
            self._as("owner"), approval_id, "approved", held["record_version"]
        )

    def approve(self, signed: dict[str, Any]) -> dict[str, Any]:
        """Store the owner's signed approval. An unsigned or changed one is refused."""
        self.centre.record_owner_decision(
            self._as("owner"),
            signed["id"],
            "approved",
            expected_version=signed["record_version"] - 1,
            decided_at=signed["updated_at"],
            signature=signed.get("signature"),
        )
        self._log("approve", stage="owner approval", record=signed["id"])
        return self.next()

    def status(self) -> dict[str, Any]:
        log = self.folder / LOG
        lines = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
        step = self.next()
        return {
            "title": self._initiative()["title"],
            "owner_key": _owner_key(),
            "done": step["done"],
            "now": step["step"],
            "blocked": step.get("blocked"),
            "records": [
                {"id": d["id"], "status": d["status"], "version": d["record_version"]}
                for _p, d in self._deliverables()
            ],
            "log": [json.loads(line) for line in lines],
        }


    def report(self) -> dict[str, Any]:
        """Progress worked out from what was saved, never typed in."""
        step = self.next()
        read = self.drive.transport.read_json
        paths = self.drive.transport.list_paths("")
        reviews = [read(p) for p in paths if re.search(r"/QA-[0-9]{6}\.json$", p)]
        decisions = [read(p) for p in paths if re.search(r"/DEC-[0-9]{6}\.json$", p)]
        lines = (self.folder / LOG).read_text(encoding="utf-8").splitlines()
        log = [json.loads(line) for line in lines]
        hours: dict[str, float] = {}
        for before, after in pairwise(log):
            gap = datetime.fromisoformat(after["at"]) - datetime.fromisoformat(before["at"])
            name = after.get("stage", after["event"])
            hours[name] = hours.get(name, 0) + gap.total_seconds() / 3600
        serious = [
            f for held in self._agent_reviews().values() for f in held["findings"]
            if f["severity"] in SERIOUS
        ]
        return {
            "title": self._initiative()["title"],
            "stages_done": len(step["done"]),
            "now": step["step"],
            "waiting_for": "decision" if "DECISION REQUIRED" in step.get("blocked", "") else step.get("role", "owner"),
            "blocked": step.get("blocked"),
            "records": [
                {
                    "id": d["id"],
                    "versions": d["record_version"],
                    "reviews_passed": sum(
                        r["target_record_id"] == d["id"] and r["verdict"] == "pass" for r in reviews
                    ),
                    "reviews_not_passed": sum(
                        r["target_record_id"] == d["id"] and r["verdict"] != "pass" for r in reviews
                    ),
                }
                for _p, d in self._deliverables()
            ],
            "serious_findings_by_reviewer": len(serious),
            "open_decisions": [d["id"] for d in decisions if d["status"] != "approved"],
            # Clock time between saves, not hours worked.
            "elapsed_hours": {name: round(value, 2) for name, value in hours.items()},
        }


def open_run(folder: Path) -> GuidedRun:
    """The guided run of the active pipeline."""
    if not active_profile().target:
        return GuidedRun(folder)
    from scripts.workflow.guided_target import TargetGuidedRun  # that module builds on this one

    return TargetGuidedRun(folder)


def _owner_key() -> str:
    """The key fingerprint, for the owner to compare with their own."""
    try:
        return key_fingerprint(owner_public_key())
    except ApprovalError as exc:
        return str(exc)


def _page_lines(content: dict[str, Any]) -> list[str]:
    """The words the child reads: every page's text. Adult directions belong in other fields."""
    lines: list[str] = []
    for page in content.get("pages") or []:
        text = page.get("text") if isinstance(page, dict) else None
        lines += text if isinstance(text, list) else [text] if text else []
    return [str(line) for line in lines]


def _read(path: str) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise GuidedRunError(f"{path} must hold one JSON object")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="guided_run.py", description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, extra in {
        "start": "--request", "next": None, "save": "--record", "files": "--manifest",
        "approval": "--out", "approve": "--signed", "status": None,
        "review": None, "findings": "--reply", "report": None,
    }.items():  # fmt: skip
        sub = commands.add_parser(name)
        sub.add_argument("--folder", required=True, type=Path)
        if extra:
            sub.add_argument(extra, required=True, dest="file")
    args = parser.parse_args(argv)
    try:
        run = open_run(args.folder)
        if args.command == "files":
            answer = run.files(_read(args.file), Path(args.file).resolve().parent)
        elif args.command == "approval":
            record = run.approval()
            Path(args.file).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            answer = {"to_sign": args.file, "tool": SIGNING_PAGE, "owner_key": _owner_key()}
        elif args.command in {"start", "save", "approve", "findings"}:
            answer = getattr(run, args.command)(_read(args.file))
        else:
            answer = getattr(run, args.command)()
    except ValidationError as exc:
        print(f"REFUSED: {'/'.join(map(str, exc.path)) or 'record'}: {exc.message}", file=sys.stderr)
        return 1
    except (PhonicsPlanetError, ValueError, KeyError, OSError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(answer, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
