"""Records of the six earlier agents. Runs only in a copy that was switched back.

``make FILE`` writes one completed run plus open work, all under old IDs.
``check FILE`` reads records made after the switch and reports what the old agents can do with them.
``tests/integration/test_switch_back.py`` starts both. Made-up data only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from core.agent_registry import AgentRegistry
from core.exceptions import PhonicsPlanetError
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from services import approval_service
from tests.fixtures.records import OWNER_KEY_FILE, make_valid_records
from tests.previous.pipeline_end_to_end import CONTENT, INITIATIVES, LISTINGS, SPECS, Run
from tests.previous.workflow_safety import Desk

COS = "agent-chief-of-staff"
OLD = (
    "agent-product-innovation", "agent-seo-marketplace", "agent-aeo-brand-authority",
    "agent-faceless-marketing",
)

OWN_DRAFT = {
    OLD[0]: (SPECS, "product_specification", "SPEC-000090"),
    OLD[1]: (LISTINGS, "listing_draft", "LIST-000090"),
}


def stored(transport: Any) -> dict[str, Any]:
    return {p: transport.read_json(p) for p in transport.list_paths("")}


def make() -> dict[str, Any]:
    run = Run()
    done = run.go()
    assert done.block_reason is None, done.block_reason
    desk = Desk("level_2", "in_progress")
    desk.drive = run.drive
    desk.centre.drive = run.drive
    for status in ("validated", "prioritized", "in_progress"):
        desk.move(INITIATIVES, "initiative", "INIT-000001", COS, status=status)
    desk.task(11, OLD[0], objective="Waiting work")
    desk.task(12, OLD[0], objective="Started work")
    desk.delegate(12, OLD[0])
    draft = {**make_valid_records()["deliverable"], "id": "SPEC-000050", "status": "draft"}
    run.drive.create_record(SPECS, "deliverable", draft, principal=desk.as_(OLD[0]))
    handoff = {
        **make_valid_records()["agent-handoff"], "id": "HOF-000050", "from_agent": COS, "to_agent": OLD[1],
        "created_by": COS, "owner": COS,
    }
    run.drive.create_record(INITIATIVES, "agent-handoff", handoff, principal=desk.as_(COS))
    return stored(run.drive.transport)


def check(files: dict[str, Any]) -> dict[str, Any]:
    client = DriveMemoryClient(InMemoryTestDriveTransport(initial_files=files))

    def principal(agent: str) -> Any:
        return client.enforcer.auth_authority.issue_principal(agent, assigned_initiatives={"INIT-000001"})

    def works(call: Any) -> str:
        try:
            call()
        except PhonicsPlanetError as exc:
            return f"refused: {exc}"
        return "ok"

    unread = {
        path: answer for path in files
        if (answer := works(lambda p=path: client.read_path(p, principal=principal(COS)))) != "ok"
    }
    note = {**make_valid_records()["evidence"], "related_records": ["INIT-000001"]}
    agents = {}
    for number, agent in enumerate(a.agent_id for a in AgentRegistry.from_directory().list_agents()):
        record = {
            **note, "id": f"EVD-{800 + number:06}", "locator": f"https://example.invalid/{number}",
            "finding": f"Synthetic {number}", "created_by": agent, "owner": agent,
        }
        folder, schema = "08 - Research and Evidence", "evidence"
        if agent in OWN_DRAFT:  # these two may write only their own drafts
            folder, kind, rec_id = OWN_DRAFT[agent]
            schema = "deliverable"
            record = {
                **make_valid_records()["deliverable"], "id": rec_id, "deliverable_type": kind,
                "status": "draft", "created_by": agent, "owner": agent, "content": CONTENT[kind],
            }
        agents[agent] = works(
            lambda a=agent, r=record, f=folder, s=schema: client.create_record(f, s, r, principal=principal(a))
        )
    verdicts = {}
    for record in files.values():
        if record.get("reviewer") == "skill-educational-quality-assurance":
            target = next(p for p, r in files.items() if r.get("id") == record["target_record_id"])
            verdicts[record["id"]] = works(
                lambda t=target, r=record: client.verify_deliverable_qa(t, r["review_type"])
            )
    after = stored(client.transport)
    return {
        "unread": unread, "agents": agents, "verdicts": verdicts,
        "unchanged": all(after[p] == r for p, r in files.items()),
    }


if __name__ == "__main__":
    command, name = sys.argv[1:]
    key = Path(name).with_name("test-key.json")  # the made-up key of the tests, never the owner's
    key.write_text(json.dumps(OWNER_KEY_FILE), encoding="utf-8")
    approval_service.OWNER_APPROVAL_KEY_FILE = key
    if command == "make":
        Path(name).write_text(json.dumps(make()), encoding="utf-8")
    else:
        print(json.dumps(check(json.loads(Path(name).read_text(encoding="utf-8")))))
