"""Guide one session through the product pipeline, one role at a time, up to owner approval.

    guided_run.py start    --folder DIR --request request.json
    guided_run.py next     --folder DIR
    guided_run.py save     --folder DIR --record record.json
    guided_run.py files    --folder DIR --manifest manifest.json
    guided_run.py approval --folder DIR --out approval.json
    guided_run.py approve  --folder DIR --signed approval.json
    guided_run.py status   --folder DIR

The run folder holds business data, so it must be outside this repository. Every save goes through
the normal write rules. Nothing here publishes: the run ends when the owner packet is ready.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from jsonschema import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.canonical import canonical_content_hash
from core.exceptions import ApprovalError, PhonicsPlanetError
from core.write_policy import DELIVERABLE_FOLDERS, REQUIRED_CONTENT
from integrations.command_centre.gateway import ExecutiveCommandCentre
from integrations.google_drive.drive_memory import DriveMemoryClient
from integrations.google_drive.transport import LocalDirectoryDriveTransport
from scripts.quality.check_decodable import check as check_words
from scripts.quality.check_files import check_manifest
from scripts.workflow.runner import (
    FIRST_APPROVED_STAGE,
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
SETTINGS = "run-settings.json"
AEO_STAGE = "7_aeo_assessment"
APPROVAL_STAGE = "9_owner_approval"
SIGNING_PAGE = "scripts/approval/owner-signing-page.html"
# More evidence may still be added while the idea is being judged.
RESEARCH_STAGES = ("1_customer_research", "2_opportunity_assessment", "3_commercial_validation")
PREFIX = {
    "opportunity_assessment": "DELIV",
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
# QA stage -> review type and the pipeline stage it reports on.
REVIEW = {
    "5_independent_educational_qa": "educational_qa",
    "8b_gtm_educational_claim_qa": "gtm_claim_qa",
    "8c_cos_deliverable_qa": "deliverable_qa",
}
REVIEWED_STAGE = {
    "product_specification": "product_specification",
    "listing_audit": "seo_assessment",
    "listing_draft": "seo_assessment",
    "aeo_content": "aeo_assessment",
    "marketing_campaign": "marketing_preparation",
}


class GuidedRunError(PhonicsPlanetError):
    """The requested step is not possible now."""


class GuidedRun:
    def __init__(self, folder: Path) -> None:
        self.folder = folder.resolve()
        if self.folder == REPO_ROOT or REPO_ROOT in self.folder.parents:
            raise GuidedRunError("Keep the run folder outside the repository: it holds business data")
        self.drive = DriveMemoryClient(LocalDirectoryDriveTransport(self.folder / "records"))
        self.runner = WorkflowRunner(self.drive)
        self.centre = ExecutiveCommandCentre(self.drive)
        self.stages = {s["stage"]: s for s in self.runner.pipeline["stages"]}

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

    def _position(self) -> PipelineRunResult:
        """Where the run stands, worked out from the saved records."""
        self._initiative()
        settings = json.loads((self.folder / SETTINGS).read_text(encoding="utf-8"))

        def wait(ctx: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
            return {"waiting_for": cfg["owner"]}

        return self.runner.run(
            INITIATIVE,
            handlers=dict.fromkeys(self.stages, wait),
            conditional_stages={AEO_STAGE} if settings["aeo"] else set(),
            resume=True,
        )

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
        self.drive.create_record(INITIATIVES, "initiative", record, principal=self._as(COS))
        settings = {"aeo": bool(request.get("aeo"))}
        (self.folder / SETTINGS).write_text(json.dumps(settings), encoding="utf-8")
        self._log("start", title=request["title"])
        return self.next()

    def next(self) -> dict[str, Any]:
        """The one thing to do now."""
        result = self._position()
        done = result.completed_stages
        stage = result.waiting_at or result.blocked_at or ""
        base = {"done": done, "step": stage}
        if "5_independent_educational_qa" in done and (problem := self._files_problem()):
            return {
                "done": done,
                "step": FILES_STEP,
                "role": "person",
                "do": "Build the files, look at every page and a test print, then run 'files'",
                "why": problem,
            }
        if result.blocked_at:
            answer = {**base, "blocked": result.block_reason}
            if "signed owner approval" in (result.block_reason or ""):
                answer["do"] = "Run 'approval'. The owner signs that file. Then run 'approve'"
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
        cfg = self.stages[stage]
        answer = {
            **base,
            "role": cfg["owner"],
            "skills": [s for s in cfg["skills"] if s not in {"memory-retrieval", "memory-handoff"}],
            "inputs": [
                p for p in self.drive.transport.list_paths("")
                if re.search(r"/(EVD|DEC|DELIV|SPEC|LIST|AEO|MKT|QA)-[0-9]{6}\.json$", p)
                and "/Checkpoints/" not in p
            ],
            "save": self._wanted(stage),
        }
        if stage in PROMPTS:
            answer["prompt"] = f"docs/prompts/{PROMPTS[stage]}"
        rework = [
            {"record": doc["id"], "review": review["id"], "findings": review["findings"],
             "blocking_issues": review.get("blocking_issues", [])}
            for doc, review, _n in self.runner.failed_reviews(INITIATIVE)
            if self.runner.author_stage(doc) == stage
        ]
        if rework:
            answer["rework"] = rework
        return answer

    def _wanted(self, stage: str) -> dict[str, Any]:
        if stage in REVIEW:
            fields = ["verdict", "findings", "blocking_issues"]
            if stage != "8c_cos_deliverable_qa":
                fields.append("human_reviewer")
            return {
                "kind": "quality_review",
                "fields": fields,
                "targets": [d["id"] for _p, d in self._to_review(stage)],
            }
        kind = self.stages[stage]["required_records"][0]
        if kind == "evidence":
            return {"kind": kind, "fields": ["source_type", "origin", "locator", "finding", "limitations"]}
        if kind == "decision":
            return {
                "kind": kind,
                "fields": ["status", "decision_required", "alternatives", "recommended_option", "rationale"],
            }
        return {"kind": kind, "fields": ["summary", "content"], "content": list(REQUIRED_CONTENT[kind])}

    def _to_review(self, stage: str) -> list[tuple[str, dict[str, Any]]]:
        """Deliverables that still need a passing review at this stage."""
        specs, others = self.drive.policy.split_deliverables(INITIATIVE)
        if stage == "5_independent_educational_qa":
            targets = specs
        else:
            targets = [
                (p, d) for p, d in others
                if d.get("deliverable_type") != "opportunity_assessment"
                and (stage != "8b_gtm_educational_claim_qa" or d.get("introduced_educational_claims"))
            ]
        waiting = []
        for path, doc in targets:
            try:
                self.drive.verify_deliverable_qa(path, review_type=REVIEW[stage])
            except PhonicsPlanetError:
                waiting.append((path, doc))
        return waiting

    def save(self, given: dict[str, Any]) -> dict[str, Any]:
        """Save one record as the role whose turn it is."""
        step = self.next()
        stage = step["step"]
        if "DECISION REQUIRED" in step.get("blocked", "") and "decision_required" in given:
            saved = self._save_decision(given)
        elif "finding" in given and "source_type" in given and stage in RESEARCH_STAGES:
            saved = self._save_evidence(given)
        elif "blocked" not in step and (author := self._revises(stage, given)):
            saved = self._save_deliverable(author, given["deliverable_type"], given)
        elif stage in {FILES_STEP, APPROVAL_STAGE} or "blocked" in step:
            raise GuidedRunError(f"Nothing can be saved at '{stage}': {step.get('do') or step['blocked']}")
        elif stage in REVIEW:
            saved = self._save_review(stage, given)
        elif step["save"]["kind"] == "evidence":
            saved = self._save_evidence(given)
        elif step["save"]["kind"] == "decision":
            saved = self._save_decision(given)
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

    def _save_evidence(self, given: dict[str, Any]) -> str:
        agent = self.stages[RESEARCH_STAGES[0]]["owner"]
        record = self._envelope(given, self._next_id("EVD"), agent, "captured")
        self.drive.append_evidence(record, principal=self._as(agent))
        return record["id"]

    def _save_decision(self, given: dict[str, Any]) -> str:
        record = {
            "approving_authority": COS,
            **self._envelope(given, self._next_id("DEC"), COS, given.get("status", "proposed")),
        }
        self.drive.create_record(LEDGER, "decision", record, principal=self._as(COS))
        return record["id"]

    def _save_deliverable(self, stage: str, kind: str, given: dict[str, Any]) -> str:
        agent = self.stages[stage]["owner"]
        if kind == "product_specification":
            self._refuse_false_decodable_claim(given.get("content") or {})
        elif kind != "opportunity_assessment" and "introduced_educational_claims" not in given:
            raise GuidedRunError("List introduced_educational_claims, or [] if there are none")
        folder = DELIVERABLE_FOLDERS[kind]
        held = next((d for _p, d in self._deliverables() if d.get("deliverable_type") == kind), None)
        body = {**given, "initiative_id": INITIATIVE, "deliverable_type": kind}
        # Saved as submitted, so the write rules check that the content is complete.
        record = self._envelope(
            body, held["id"] if held else self._next_id(PREFIX[kind]), agent, "submitted_for_review"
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
        if stage != "8c_cos_deliverable_qa" and not person:
            raise GuidedRunError(
                "human_reviewer must name the person who did this review. The session that wrote the "
                "work cannot pass it"
            )
        waiting = {d["id"]: d for _p, d in self._to_review(stage)}
        target_id = given.get("target_record_id") or next(iter(waiting), None)
        if target_id not in waiting:
            raise GuidedRunError(f"target_record_id must be one of {sorted(waiting)}")
        target = waiting[target_id]
        # A review of an older version must not pass a newer one.
        if given.get("target_content_hash", canonical_content_hash(target)) != canonical_content_hash(target):
            raise GuidedRunError(f"{target_id} changed since this review was written")
        verdict = given.get("verdict")
        record = {
            "blocking_issues": [],
            **self._envelope(
                given,
                self._next_id("QA"),
                agent,
                "completed" if verdict == "pass" else "remediation_required",
            ),
            "review_type": REVIEW[stage],
            "reviewer": agent,
            "target_record_id": target_id,
            "target_record_version": target["record_version"],
            "target_content_hash": canonical_content_hash(target),
            "reviewed_stage": REVIEWED_STAGE[target["deliverable_type"]],
        }
        self.drive.create_record(QA_FOLDER, "quality-review", record, principal=self._as(agent))
        return record["id"]

    def files(self, manifest: dict[str, Any], base: Path) -> dict[str, Any]:
        """Check the finished files against the specification that passed QA."""
        if self.next()["step"] != FILES_STEP:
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
        self._log("files", passed=report["passed"])
        return {"passed": report["passed"], "files": report["files"], "next": self.next()}

    def approval(self) -> dict[str, Any]:
        """The exact record the owner signs to let product work begin."""
        step = self.next()
        if step["step"] != FIRST_APPROVED_STAGE or "signed owner approval" not in step.get("blocked", ""):
            raise GuidedRunError("No start approval is needed now")
        path = f"{QUEUE}/{APPROVAL}.json"
        if not self.drive.transport.exists(path):
            initiative = self._initiative()
            expires = (datetime.now(UTC) + timedelta(days=30)).isoformat().replace("+00:00", "Z")
            request = {
                **self._envelope({"title": f"Start work on {INITIATIVE}"}, APPROVAL, COS, "pending"),
                "approval_status": "pending",
                "scope": "product_investment",
                "authority_tier": "level_3",
                "authorized_action": "start_initiative",
                "approval_stage": "production_investment_approval",
                "target_record_id": INITIATIVE,
                "target_record_version": initiative["record_version"],
                "target_content_hash": canonical_content_hash(initiative),
                "approved_by": COS,
                "expires_at": expires,
            }
            self.centre.submit_owner_approval_request(self._as(COS), request)
        held = self.drive.transport.read_json(path)
        if held["status"] != "pending":
            raise GuidedRunError(f"{APPROVAL} is '{held['status']}' and cannot be asked again")
        return self.centre.prepare_owner_decision(
            self._as("owner"), APPROVAL, "approved", held["record_version"]
        )

    def approve(self, signed: dict[str, Any]) -> dict[str, Any]:
        """Store the owner's signed approval. An unsigned or changed one is refused."""
        self.centre.record_owner_decision(
            self._as("owner"),
            APPROVAL,
            "approved",
            expected_version=signed["record_version"] - 1,
            decided_at=signed["updated_at"],
            signature=signed.get("signature"),
        )
        self._log("approve", record=APPROVAL)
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
    }.items():  # fmt: skip
        sub = commands.add_parser(name)
        sub.add_argument("--folder", required=True, type=Path)
        if extra:
            sub.add_argument(extra, required=True, dest="file")
    args = parser.parse_args(argv)
    try:
        run = GuidedRun(args.folder)
        if args.command == "files":
            answer = run.files(_read(args.file), Path(args.file).resolve().parent)
        elif args.command == "approval":
            record = run.approval()
            Path(args.file).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            answer = {"to_sign": args.file, "tool": SIGNING_PAGE, "owner_key": _owner_key()}
        elif args.command in {"start", "save", "approve"}:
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
