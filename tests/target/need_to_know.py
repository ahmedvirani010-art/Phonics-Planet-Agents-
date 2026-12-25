"""SIM-F41 and MIG-05: who opens what after the switch. Runs only inside a switched copy.

``tests/integration/test_target_pipeline.py`` starts it. Each case is tried by every way in:
both Drive clients, search, listing and context package.
"""

from __future__ import annotations

from typing import Any

import pytest

from core.exceptions import PhonicsPlanetError
from core.review_scope import contract_role, layers_in_force
from core.write_policy import load_contract
from integrations.google_drive.drive_memory import DriveMemoryClient, InMemoryTestDriveTransport
from services.memory_service import MASTER_INDEX_PATH, MemoryService
from services.retrieval_service import HybridRetrievalService, TaskAwareRetrievalRequest
from tests.fixtures import hierarchy as h
from tests.fixtures.records import base_envelope

LAYERS = tuple(load_contract()["drive_layers"])
LAYER = {name.split(" ", 1)[0]: name for name in LAYERS}
EVD, DEC, KB = "EVD-000901", "DEC-000901", "KB-000901"
SECRET = "Zanzibar"
EVERYONE = (h.DIRECTOR, *h.SPECIALISTS, h.QA)


def note(rec_id: str, author: str = h.CUSTOMER, **changes: Any) -> dict[str, Any]:
    """A plain record with a label. ``SECRET`` must never reach an agent that may not open it."""
    return {
        **base_envelope(rec_id, "active", author), "title": f"{SECRET} {rec_id}", "summary": SECRET,
        "classification": "internal", "related_records": [], "evidence_refs": [], **changes,
    }


class Store:
    def __init__(self, **files: dict[str, Any]) -> None:
        self.transport = InMemoryTestDriveTransport(initial_files={
            MASTER_INDEX_PATH: {"schema_version": "1.0.0"},
            f"{h.WORK}/{h.INITIATIVE}.json": {**h.initiative(), "classification": "internal", "assigned_agents": []},
        })
        self.drive = DriveMemoryClient(self.transport)
        self.memory = MemoryService(self.transport)

    def put(self, layer: str, *records: dict[str, Any], folder: str = "") -> Store:
        for record in records:
            path = "/".join(p for p in (LAYER[layer], folder, f"{record['id']}.json") if p)
            self.transport.write_json(path, record)
        return self

    def task(self, assignee: str, *names: str, author: str = h.COS, number: int = 1, **changes: Any) -> Store:
        return self.put("03", h.task(
            number, assignee, author, input_refs=list(names), classification="internal", **changes))

    def ways_in(self, agent: str, rec_id: str) -> dict[str, bool]:
        """Every way in, and whether it gave the record up."""
        path = next(p for p in self.transport.list_paths("") if p.endswith(f"/{rec_id}.json"))
        signed = self.drive.enforcer.auth_authority.issue_principal(agent)
        caller = self.memory.authz.authenticator.issue(agent)

        def tried(call: Any) -> bool:
            try:
                return SECRET in repr(call())
            except PhonicsPlanetError as exc:
                assert SECRET not in str(exc)  # a refusal tells nothing
                return False

        return {
            "read_path": tried(lambda: self.drive.read_path(path, signed)),
            "get_record": tried(lambda: self.drive.get_record(path.rsplit("/", 1)[0], rec_id, signed)),
            "memory": self.memory.authz.can_read_path(self.memory.authz.reader(caller), path)
            and self.memory.authz.can_read(self.memory.authz.reader(caller), self.transport.read_json(path).get("classification")),
        }

    def opens(self, agent: str, rec_id: str) -> bool:
        found = self.ways_in(agent, rec_id)
        assert len(set(found.values())) == 1, f"{agent} {rec_id}: {found}"
        return found["read_path"]

    def shown(self, agent: str, *ids: str) -> str:
        """Everything a search and both context packages show this agent."""
        signed = self.drive.enforcer.auth_authority.issue_principal(agent)
        caller = self.memory.authz.authenticator.issue(agent)
        search = HybridRetrievalService(self.memory).retrieve(
            TaskAwareRetrievalRequest(query=SECRET, knowledge_ids=list(ids), initiative_id=h.INITIATIVE), caller=caller)
        return repr((
            search.results, search.excluded_count,
            self.drive.get_context(signed, initiative_id=h.INITIATIVE, knowledge_ids=list(ids)),
        ))


@pytest.fixture
def store() -> Store:
    return Store()


# --- the table of the design, folder by folder ---

READS = {  # layer: Director, specialist, QA
    "00": ("read", "read", "read"), "01": ("read", "read", "read"), "02": ("read", "read", "read"),
    "03": ("linked", "own", "named"), "04": ("own linked", "own named", "named"),
    "05": ("linked", "named", "named"), "06": ("own linked", "own named", "named"),
    "07": ("folder", "folder", "folder"), "08": ("linked", "own named", "read"),
    "09": ("own linked", "own named", "read"), "10": ("named", "named", "named"),
    "11": ("own named", "own named", "named"), "99": ("named", "named", "named"),
}


@pytest.mark.parametrize("layer", READS)
def test_the_contract_is_the_table_of_the_design(layer):
    roles = layers_in_force(load_contract())[LAYER[layer]]
    for role, words in zip(("product_director", "specialists", "qa_skill"), READS[layer], strict=True):
        got = {v for v in roles[role] if v.startswith("read")}
        want = {"read": "read", "folder": "read_write_own_folder"}
        assert got - {"read_own_records"} | ({"read_own_records"} & got) == {
            want.get(w, f"read_{w}_records") for w in words.split()
        } | ({"read_own_records"} if (layer, role) == ("03", "product_director") else set())


@pytest.mark.parametrize("layer", [n for n in READS if n != "07"])
@pytest.mark.parametrize("agent", EVERYONE)
def test_a_strangers_record_opens_only_in_a_folder_read_as_a_whole(store, agent, layer):
    store.put(layer, note("REC-000001", "agent-faceless-marketing"))
    index = {h.DIRECTOR: 0, h.QA: 2}.get(agent, 1)
    assert store.opens(agent, "REC-000001") is (READS[layer][index] == "read")
    assert store.opens(h.COS, "REC-000001")


@pytest.mark.parametrize("layer", [n for n in READS if n != "07"])
@pytest.mark.parametrize("agent", EVERYONE)
def test_its_own_record_opens_where_the_design_says_own(store, agent, layer):
    store.put(layer, note("REC-000001", agent))
    index = {h.DIRECTOR: 0, h.QA: 2}.get(agent, 1)
    own = "own" in READS[layer][index] or READS[layer][index] == "read" or (layer, agent) == ("03", h.DIRECTOR)
    assert store.opens(agent, "REC-000001") is own


@pytest.mark.parametrize("layer", [n for n in READS if n != "07"])
@pytest.mark.parametrize("agent", h.SPECIALISTS)
def test_a_name_in_its_task_opens_the_record(store, agent, layer):
    other = h.LISTING if agent != h.LISTING else h.CUSTOMER
    store.put(layer, note("REC-000001", other)).task(agent, "REC-000001")
    # Folder 03 has no named records: a specialist sees its own order and the goal behind it.
    assert store.opens(agent, "REC-000001") is (layer != "03")
    assert not store.opens(h.ANALYST if agent != h.ANALYST else h.ARCHITECT, "REC-000001") or layer in {"00", "01", "02"}


@pytest.mark.parametrize("agent", [*h.OLD, *h.PLANNED, h.OLD_QA])
def test_old_and_planned_roles_open_nothing(store, agent):
    store.put("02", note(KB)).put("08", note(EVD, agent)).task(agent, EVD)
    reader = store.memory.authz.reader(store.memory.authz.authenticator.issue(agent))
    for path in store.transport.list_paths(""):
        assert not store.memory.authz.can_read_path(reader, path), path
        assert not store.drive.enforcer.may_read(agent, path), path


def test_an_unproven_caller_opens_nothing(store):
    store.put("02", note(KB)).put("08", note(EVD))
    for caller in (None, h.COS, "owner"):
        reader = store.memory.authz.reader(caller)
        assert not any(store.memory.authz.can_read_path(reader, p) for p in store.transport.list_paths(""))


@pytest.mark.parametrize(("new", "old"), [
    (h.OPPORTUNITY, h.OLD[0]), (h.TEACHING, h.OLD[0]), (h.ARCHITECT, h.OLD[0]),
    (h.LISTING, h.OLD[1]), (h.LISTING, h.OLD[2]),
])
def test_a_new_role_opens_the_records_of_the_role_it_replaces(store, new, old):
    store.put("09", note("DELIV-000901", old))
    assert [a for a in h.SPECIALISTS if store.opens(a, "DELIV-000901")] == [
        a for a in h.SPECIALISTS
        if old == h.OLD[0] and a in (h.OPPORTUNITY, h.TEACHING, h.ARCHITECT) or old != h.OLD[0] and a == h.LISTING
    ]
    assert store.opens(new, "DELIV-000901")


# --- SIM-F41 a to p ---


@pytest.mark.parametrize("agent", [a for a in h.SPECIALISTS if a != h.CUSTOMER])
def test_a_another_specialists_work_is_shut(store, agent):
    store.put("08", note(EVD)).put("09", note("DELIV-000901")).task(agent)
    assert not store.opens(agent, EVD) and not store.opens(agent, "DELIV-000901")
    assert SECRET not in store.shown(agent, EVD, "DELIV-000901")  # i


def test_b_naming_it_yourself_opens_nothing(store):
    store.put("08", note(EVD))
    store.put("03", {**h.handoff(h.LISTING, h.DIRECTOR), "deliverable_refs": [EVD], "evidence_refs": [EVD]})
    store.put("03", {**h.handoff(h.LISTING, h.LISTING, id="HOF-000002"), "deliverable_refs": [EVD]})
    store.put("09", note("LIST-000901", h.LISTING, evidence_refs=[EVD], related_records=[EVD]))
    store.put("07", note("NOTE-000001", h.LISTING, related_records=[EVD]), folder="SEO-AEO-Listing Optimizer")
    store.task(h.LISTING, EVD, author=h.LISTING)
    assert not store.opens(h.LISTING, EVD)
    assert SECRET + " " + EVD not in store.shown(h.LISTING, EVD)


def test_c_the_holder_cannot_add_an_input(store):
    store.put("08", note(EVD)).task(h.LISTING, status="in_progress")
    path = f"{h.WORK}/TASK-000001.json"
    held = store.transport.read_json(path)
    signed = store.drive.enforcer.auth_authority.issue_principal(h.LISTING, assigned_tasks={"TASK-000001"})
    with pytest.raises(PhonicsPlanetError, match="input_refs"):
        store.drive.update_record(
            h.WORK, "task", "TASK-000001", {**held, "input_refs": [EVD], "record_version": 2}, 1, principal=signed)
    assert not store.opens(h.LISTING, EVD)


def test_d_the_director_cannot_open_for_others_what_is_shut_to_it(store):
    store.put("08", note(EVD)).task(h.LISTING, EVD, author=h.DIRECTOR)
    assert not store.opens(h.DIRECTOR, EVD) and not store.opens(h.LISTING, EVD)
    # The same name works once the Director may read the record: it belongs to its initiative.
    store.put("08", note(EVD, related_records=[h.INITIATIVE])).task(h.DIRECTOR, number=2)
    assert store.opens(h.DIRECTOR, EVD) and store.opens(h.LISTING, EVD)


@pytest.mark.parametrize("author", [h.DIRECTOR, h.COS])
def test_d_the_director_cannot_write_such_a_name(store, author):
    store.put("08", note(EVD)).task(h.DIRECTOR, number=2)
    if author == h.COS:
        store.task(h.LISTING, status="in_progress")  # the Chief of Staff wrote it, the Director adds the name
    signed = store.drive.enforcer.auth_authority.issue_principal(h.DIRECTOR, assigned_initiatives={h.INITIATIVE})

    def write():
        record = h.task(1, h.LISTING, author, input_refs=[EVD], deliverable_type="listing_draft",
                        classification="internal")
        if author == h.COS:
            held = store.transport.read_json(f"{h.WORK}/TASK-000001.json")
            changed = {**held, "input_refs": [EVD], "record_version": 2}
            return store.drive.update_record(h.WORK, "task", "TASK-000001", changed, 1, principal=signed)
        return store.drive.create_record(h.WORK, "task", record, principal=signed)

    with pytest.raises(PhonicsPlanetError, match="may not read"):
        write()
    assert not store.opens(h.LISTING, EVD) and not store.opens(h.DIRECTOR, EVD)
    store.put("08", note(EVD, related_records=[h.INITIATIVE]))
    write()
    assert store.opens(h.LISTING, EVD)


def test_e_a_name_does_not_open_what_the_record_cites(store):
    store.put("08", note(EVD)).put("09", note("DELIV-000901", evidence_refs=[EVD]))
    store.task(h.ARCHITECT, "DELIV-000901")
    assert store.opens(h.ARCHITECT, "DELIV-000901") and not store.opens(h.ARCHITECT, EVD)


@pytest.mark.parametrize("status", ["completed", "cancelled"])
def test_f_the_name_ends_with_the_task(store, status):
    store.put("08", note(EVD)).task(h.ARCHITECT, EVD, status="in_progress")
    store.put("03", {**h.handoff(h.COS, h.LISTING), "deliverable_refs": [EVD]})
    assert store.opens(h.ARCHITECT, EVD) and store.opens(h.LISTING, EVD)
    store.task(h.ARCHITECT, EVD, status=status)
    assert not store.opens(h.ARCHITECT, EVD) and not store.opens(h.LISTING, EVD)
    assert not store.opens(h.ARCHITECT, h.INITIATIVE)


@pytest.mark.parametrize(("status", "open_"), [
    ("submitted", True), ("needs_revision", True), ("accepted", False), ("rejected", False)])
def test_f_a_handoff_without_a_task_ends_when_it_is_answered(store, status, open_):
    store.put("08", note(EVD))
    store.put("03", {**h.handoff(h.COS, h.LISTING, status, task_id="TASK-000777"), "evidence_refs": [EVD]})
    assert store.opens(h.LISTING, EVD) is open_


@pytest.mark.parametrize("label", ["restricted", "owner_only", None, "secret", ""])
@pytest.mark.parametrize("agent", [h.ARCHITECT, h.DIRECTOR, h.QA])
def test_g_a_name_never_opens_restricted_or_unlabelled_records(store, agent, label):
    ledger = "Decision Ledger"
    store.put("05", note(DEC, h.COS, status="approved", classification=label, related_records=[h.INITIATIVE]), folder=ledger)
    store.task(agent, DEC)
    assert not store.opens(agent, DEC)
    assert SECRET not in store.shown(agent, DEC)  # i
    store.put("05", note(DEC, h.COS, status="approved", related_records=[h.INITIATIVE]), folder=ledger)
    assert store.opens(agent, DEC)
    assert SECRET in store.shown(agent, DEC)  # the same look finds it once it is open


def test_h_working_memory_never_opens_by_name(store):
    store.put("07", note("NOTE-000001", h.CUSTOMER), folder="Customer Intelligence").task(h.ARCHITECT, "NOTE-000001")
    assert not store.opens(h.ARCHITECT, "NOTE-000001") and store.opens(h.CUSTOMER, "NOTE-000001")


def test_h_a_checkpoint_belongs_to_the_agent_that_saved_it(store):
    issue = store.drive.enforcer.auth_authority.issue_principal
    store.drive.save_checkpoint("NOTE-000002", note("NOTE-000002", saved_by=h.LISTING), issue(h.CUSTOMER))
    store.task(h.ARCHITECT, "NOTE-000002")
    for agent in EVERYONE:
        assert store.opens(agent, "NOTE-000002") is (agent == h.CUSTOMER)
        if agent != h.CUSTOMER:
            with pytest.raises(PhonicsPlanetError):
                store.drive.load_checkpoint("NOTE-000002", issue(agent))
            with pytest.raises(PhonicsPlanetError):
                store.drive.save_checkpoint("NOTE-000002", {"x": 1}, issue(agent))
    assert store.drive.load_checkpoint("NOTE-000002", issue(h.CUSTOMER))["summary"] == SECRET
    assert store.drive.load_checkpoint("NOTE-000002", issue(h.COS))


def test_j_the_director_sees_only_its_own_initiatives(store):
    store.put("08", note(EVD, related_records=[h.INITIATIVE])).put("05", note(DEC, h.COS, related_records=[h.INITIATIVE]))
    store.put("09", note("DELIV-000901", initiative_id=h.INITIATIVE, evidence_refs=["EVD-000902"]))
    store.put("08", note("EVD-000902"), note("EVD-000903"))
    linked = (EVD, DEC, "DELIV-000901", "EVD-000902")
    assert not any(store.opens(h.DIRECTOR, i) for i in (*linked, h.INITIATIVE))
    assert SECRET not in store.shown(h.DIRECTOR, *linked)
    store.task(h.DIRECTOR)
    assert all(store.opens(h.DIRECTOR, i) for i in linked)
    assert not store.opens(h.DIRECTOR, "EVD-000903")


def test_j_a_task_holder_cannot_open_a_record_for_the_director(store):
    store.put("08", note(EVD, h.ANALYST)).task(h.DIRECTOR, number=2)
    store.task(h.LISTING, related_records=[EVD])  # the holder may edit these links
    store.put("09", note("LIST-000901", h.LISTING, initiative_id=h.INITIATIVE, evidence_refs=[EVD]))
    assert not store.opens(h.DIRECTOR, EVD)


def test_k_qa_reads_the_standards_without_a_citation(store):
    store.put("02", note(KB, "owner"))
    assert store.opens(h.QA, KB)
    assert SECRET in store.shown(h.QA, KB) and SECRET in store.shown(h.LISTING, KB)


@pytest.mark.parametrize("layer", ["03", "04", "05", "06", "10", "11", "99"])
def test_l_m_o_qa_opens_what_the_commission_names_while_it_is_open(store, layer):
    store.put(layer, note("REC-000001"))
    assert not store.opens(h.QA, "REC-000001")  # m
    store.task(h.QA, "REC-000001", deliverable_type="quality_review")
    assert store.opens(h.QA, "REC-000001")  # l
    store.task(h.QA, "REC-000001", deliverable_type="quality_review", status="completed")
    assert not store.opens(h.QA, "REC-000001")  # o


@pytest.mark.parametrize("author", [h.DIRECTOR, h.ARCHITECT, h.QA])
def test_n_only_the_chief_of_staff_commissions(store, author):
    store.put("05", note(DEC, h.COS, related_records=[h.INITIATIVE])).task(h.DIRECTOR, number=2)
    store.task(h.QA, DEC, author=author, deliverable_type="quality_review")
    assert not store.opens(h.QA, DEC)
    signed = store.drive.enforcer.auth_authority.issue_principal(author, assigned_tasks={"TASK-000003"})
    store.task(h.QA, number=3, deliverable_type="quality_review")
    held = store.transport.read_json(f"{h.WORK}/TASK-000003.json")
    with pytest.raises(PhonicsPlanetError):
        store.drive.update_record(
            h.WORK, "task", "TASK-000003", {**held, "input_refs": [DEC], "record_version": 2}, 1, principal=signed)


def test_work_under_review_opens_what_it_names_if_its_author_may_read_it(store):
    store.put("05", note(DEC, h.COS), note("DEC-000902", h.COS)).task(h.ARCHITECT, DEC)
    work = note("SPEC-000901", h.ARCHITECT, status="submitted_for_review", related_records=[DEC, "DEC-000902"])
    store.put("09", work)
    assert store.opens(h.QA, DEC) and not store.opens(h.QA, "DEC-000902")
    store.put("09", {**work, "status": "draft"})
    assert not store.opens(h.QA, DEC)
    store.put("09", note("QA-000901", h.QA, status="submitted_for_review", related_records=[DEC]),
              folder="Quality Assurance")
    assert not store.opens(h.QA, DEC)


# --- writes, from the contract as well as the write policy ---


@pytest.mark.parametrize("agent", EVERYONE)
def test_the_memory_service_writes_only_where_the_design_says(store, agent):
    actions = store.memory.authz.governance.policy.agent_allowlist[agent]
    may = store.memory.authz.governance._may_write
    folder = store.memory.authz.governance.policy.working_memory_folders[agent]
    allowed = {
        layer for layer in LAYERS for action in actions
        if may(agent, action, f"{folder}x.json" if layer.startswith("07") else f"{layer}/x.json")
    }
    numbers = {name.split(" ", 1)[0] for name in allowed}
    assert numbers == {
        h.DIRECTOR: {"03", "06", "07", "09", "11"}, h.QA: {"06", "07", "09"},
    }.get(agent, {"02", "03", "04", "06", "07", "08", "09", "11"})


def test_roles_of_the_contract():
    assert [contract_role(a) for a in (h.COS, h.DIRECTOR, h.QA, h.OLD_QA, h.LISTING)] == [
        "chief_of_staff", "product_director", "qa_skill", "qa_skill", "specialists"]



# --- the Director's delegation, through the command centre ---


@pytest.fixture
def desk(store):
    from integrations.command_centre.gateway import ExecutiveCommandCentre

    store.task(h.DIRECTOR, number=9)
    signed = store.drive.enforcer.auth_authority.issue_principal(h.DIRECTOR, assigned_initiatives={h.INITIATIVE})
    return store, ExecutiveCommandCentre(store.drive), signed


def order(assignee: str = h.LISTING, **changes: Any) -> dict[str, Any]:
    return h.task(1, assignee, h.DIRECTOR, **{
        "deliverable_type": "listing_draft", "classification": "internal", **changes})


def test_the_director_assigns_changes_and_reassigns_work(desk):
    store, centre, signed = desk
    centre.create_proposed_assignment(signed, order(h.OPPORTUNITY, deliverable_type="evidence"), folder=h.WORK)
    for version, assignee in enumerate((h.CUSTOMER, h.ANALYST), 1):  # the second one keeps its status
        centre.delegate_authorized_task(signed, "TASK-000001", assignee, version, folder=h.WORK)
    held = store.transport.read_json(f"{h.WORK}/TASK-000001.json")
    assert (held["assigned_to"], held["status"], held["record_version"]) == (h.ANALYST, "in_progress", 3)
    later = {**held, "due_date": "2027-01-01", "record_version": 4}
    store.drive.update_record(h.WORK, "task", "TASK-000001", later, 3, principal=signed)


@pytest.mark.parametrize("assignee", [h.QA, h.COS, h.DIRECTOR, *h.PLANNED, *h.OLD, "owner"])
def test_the_director_assigns_to_nobody_else(desk, assignee):
    store, centre, signed = desk
    with pytest.raises(PhonicsPlanetError):
        centre.create_proposed_assignment(signed, order(assignee), folder=h.WORK)
    store.put("03", order())
    with pytest.raises(PhonicsPlanetError):
        centre.delegate_authorized_task(signed, "TASK-000001", assignee, 1, folder=h.WORK)


@pytest.mark.parametrize("status", ["awaiting_approval", "deferred", "cancelled", "completed"])
def test_the_director_assigns_only_inside_an_approved_initiative(desk, status):
    store, centre, signed = desk
    store.put("03", {**h.initiative(status), "classification": "internal"})
    with pytest.raises(PhonicsPlanetError):
        centre.create_proposed_assignment(signed, order(), folder=h.WORK)


@pytest.mark.parametrize("agent", [*h.SPECIALISTS, h.QA])
def test_no_other_role_delegates(desk, agent):
    store, centre, _ = desk
    signed = store.drive.enforcer.auth_authority.issue_principal(agent, assigned_initiatives={h.INITIATIVE})
    with pytest.raises(PhonicsPlanetError):
        centre.create_proposed_assignment(signed, {**order(), "created_by": agent}, folder=h.WORK)


@pytest.mark.parametrize("status", ["completed", "cancelled"])
def test_closed_work_stays_closed(desk, status):
    store, _, _ = desk
    store.put("03", order(status=status))
    signed = store.drive.enforcer.auth_authority.issue_principal(h.COS)
    with pytest.raises((PhonicsPlanetError, ValueError)):
        store.drive.update_record(
            h.WORK, "task", "TASK-000001", {**order(status=status), "reason": "x", "record_version": 2}, 1, principal=signed)


@pytest.mark.parametrize("agent", [h.DIRECTOR, h.LISTING])
def test_folder_wide_lists_are_shut(desk, agent):
    store, centre, _ = desk
    store.put("09", note("DELIV-000901")).put("05", note(DEC, h.COS))
    signed = store.drive.enforcer.auth_authority.issue_principal(agent)
    for call in (centre.list_agents_and_tasks, centre.retrieve_deliverables, store.drive.get_pending_approvals):
        with pytest.raises(PhonicsPlanetError) as refused:
            call(signed)
        assert SECRET not in str(refused.value)
