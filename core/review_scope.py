"""Which single records an agent may open, beyond the folders it reads as a whole.

Today: records that a deliverable under review names, for the QA skill only.
From the switch: need-to-know. A role opens its own records, and a record that somebody else
names for it in open work. Both Drive clients, search and context packages ask here, so a
record is open in all of them or in none.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from core.agent_actions import ActionTable, current_table
from core.exceptions import DriveMemoryError, GovernanceViolationError
from core.pipeline_profiles import (
    CHIEF_OF_STAFF,
    DIRECTOR,
    INDEPENDENT_QA,
    QA_SKILL,
    active_profile,
)
from core.write_policy import (
    CHECKPOINTS,
    DELIVERABLES,
    QA_AGENT,
    QA_REPORTS,
    REVIEWABLE,
    WORKING_MEMORY,
    cleared_for,
    within,
)

TRUSTED = frozenset({"owner", CHIEF_OF_STAFF})
QA_IDS = frozenset({QA_SKILL, INDEPENDENT_QA})
READ, OWN, NAMED, LINKED = "read", "read_own_records", "read_named_records", "read_linked_records"
_INITIATIVES = "03 - Active Initiatives"
_CLOSED_TASK = frozenset({"completed", "cancelled"})
_ANSWERED = frozenset({"accepted", "rejected"})
_NAMING_FIELDS = ("related_records", "evidence_refs", "deliverable_refs", "input_refs", "bound_refs", "based_on")


def contract_role(agent_id: str) -> str:
    """The agent's row in the permission contract."""
    if agent_id in QA_IDS:
        return "qa_skill"
    return {CHIEF_OF_STAFF: "chief_of_staff", DIRECTOR: "product_director"}.get(agent_id, "specialists")


def layers_in_force(
    contract: Mapping[str, Any], target: bool | None = None
) -> dict[str, dict[str, Any]]:
    """Rights per folder. From the switch, roles below the Chief of Staff have only ``from_switch``."""
    layers = contract["drive_layers"]
    if not (active_profile().target if target is None else target):
        return dict(layers)
    changed = contract.get("from_switch")
    if not isinstance(changed, dict):
        raise GovernanceViolationError("The permission contract has no 'from_switch' rights")
    kept = ("chief_of_staff", "owner")
    return {
        layer: {**{k: v for k, v in roles.items() if k in kept}, **(changed.get(layer) or {})}
        for layer, roles in layers.items()
    }


def records_opened(transport: Any, agent_id: str | None, contract: Mapping[str, Any]) -> frozenset[str]:
    """What this agent may open one by one: record IDs today, full paths from the switch."""
    if active_profile().target:
        return NeedToKnow(transport, contract).opened(agent_id)
    return records_named_for_review(transport, agent_id)


def records_named_for_review(transport: Any, agent_id: str | None) -> frozenset[str]:
    """IDs linked from deliverables under review. Empty for every agent except the QA skill."""
    if agent_id != QA_AGENT or transport is None:
        return frozenset()
    named: set[str] = set()
    for path in transport.list_paths(f"{DELIVERABLES}/"):
        if not path.endswith(".json") or within(path, QA_REPORTS):
            # QA writes there itself, so a link in those files must not widen what QA may read.
            continue
        try:
            doc = transport.read_json(path)
        except (DriveMemoryError, ValueError, OSError):
            continue  # an unreadable file opens nothing
        if not isinstance(doc, dict) or doc.get("status") not in REVIEWABLE:
            continue
        for key in ("related_records", "evidence_refs"):
            links = doc.get(key)
            named.update(str(link) for link in (links if isinstance(links, list) else ()))
        source = doc.get("based_on")
        if isinstance(source, dict) and source.get("record_id"):
            named.add(str(source["record_id"]))
    return frozenset(named)


def opened_by_review(path: str, named: frozenset[str]) -> bool:
    """Whether an opened record sits at this path. Working memory never opens by its name."""
    clean = path.strip().strip("/")
    parts = clean.split("/")
    if not named or "\\" in clean or any(part.strip() in {"", ".", ".."} for part in parts):
        return False
    if len(parts) < 2 or not parts[-1].endswith(".json"):
        return False
    if clean in named:
        return True
    return not within(clean, WORKING_MEMORY) and parts[-1].removesuffix(".json") in named


@dataclass(frozen=True)
class _Record:
    path: str
    layer: str
    data: Mapping[str, Any]

    def get(self, key: str) -> Any:
        return self.data.get(key)

    @property
    def id(self) -> str:
        return str(self.data.get("id"))


def _ids(value: Any) -> set[str]:
    """Record IDs in one field: plain IDs, or references with version and hash."""
    items = value if isinstance(value, list) else [value]
    return {str(i.get("record_id")) if isinstance(i, dict) else str(i) for i in items if i}


def names_in(record: Any, fields: Iterable[str] = _NAMING_FIELDS) -> set[str]:
    return set().union(*(_ids(record.get(field)) for field in fields))


class NeedToKnow:
    """Rules N1 to N8 and Q1 to Q5 of the design, for one state of the store."""

    def __init__(
        self,
        transport: Any,
        contract: Mapping[str, Any],
        *,
        table: ActionTable | None = None,
    ) -> None:
        self.transport = transport
        self.layers = layers_in_force(contract, True)
        self.table = table or current_table()

    def opened(self, agent_id: str | None) -> frozenset[str]:
        if agent_id not in self.table.active or agent_id in TRUSTED or self.transport is None:
            return frozenset()  # the owner and Chief of Staff read whole folders
        self._load()
        actors = [a for a in self.table.active - TRUSTED if a.startswith("agent-")]
        found = {actor: self._own(actor) for actor in actors}
        names = [name for actor in actors for name in self._names(actor)]
        # N2: a name counts only if its writer may read the record, which may rest on another name.
        while True:
            added = False
            for reader, writer, record in names:
                if record.path not in found[reader] and self._reads(writer, record, found):
                    found[reader].add(record.path)
                    added = True
            if not added:
                return frozenset(found.get(agent_id, ()))

    # --- stored records ---

    def _load(self) -> None:
        self.records: list[_Record] = []
        self.by_id: dict[str, list[_Record]] = {}
        for path in self.transport.list_paths(""):
            layer = path.split("/", 1)[0]
            if layer not in self.layers or not path.endswith(".json"):
                continue
            if within(path, WORKING_MEMORY) and not within(path, CHECKPOINTS):
                continue  # a role reads its own folder as a whole
            try:
                data = self.transport.read_json(path)
            except (DriveMemoryError, ValueError, OSError):
                continue  # an unreadable file opens nothing
            if not isinstance(data, dict):
                continue
            record = _Record(path, layer, data)
            self.records.append(record)
            if layer != WORKING_MEMORY and record.id == path.rsplit("/", 1)[-1].removesuffix(".json"):
                self.by_id.setdefault(record.id, []).append(record)
        self.tasks = [r for r in self.records if r.layer == _INITIATIVES and r.id.startswith("TASK-")]
        self.handoffs = [r for r in self.records if r.layer == _INITIATIVES and r.id.startswith("HOF-")]

    def _verbs(self, agent: str, layer: str) -> Any:
        return (self.layers.get(layer) or {}).get(contract_role(agent)) or ()

    def _reads(self, agent: str, record: _Record, found: Mapping[str, set[str]]) -> bool:
        if not cleared_for(agent, dict(record.data)):
            return False
        if agent in TRUSTED:
            return True
        if agent not in found:
            return False  # an old, planned or unknown role reads nothing, so it opens nothing
        return READ in self._verbs(agent, record.layer) or record.path in found[agent]

    # --- what is the role's own ---

    def _own(self, agent: str) -> set[str]:
        authors = {agent, *(self.table.rows[agent].get("replaces") or ())}
        own = set()
        for record in self.records:
            if record.layer == WORKING_MEMORY:
                if record.get("saved_by") == agent:  # N6: a checkpoint is open to who saved it
                    own.add(record.path)
                continue
            mine = record.get("created_by") in authors or (
                record.layer == _INITIATIVES
                and agent in {record.get("assigned_to"), record.get("to_agent"), record.get("from_agent")}
            )
            if mine and OWN in self._verbs(agent, record.layer):
                own.add(record.path)
        if agent not in QA_IDS and agent != DIRECTOR:
            for task in self._open_tasks(agent):
                for record in self.by_id.get(str(task.get("initiative_id")), ()):
                    if OWN in self._verbs(agent, record.layer):
                        own.add(record.path)
        return own

    # --- what somebody else names for it ---

    def _open_tasks(self, agent: str) -> list[_Record]:
        return [
            t for t in self.tasks
            if t.get("assigned_to") == agent and t.get("status") not in _CLOSED_TASK
        ]

    def _names(self, reader: str) -> list[tuple[str, str, _Record]]:
        """(reader, writer, record) for every name that could open a record."""
        found: list[tuple[str, str, _Record]] = []

        def add(writer: Any, ids: Iterable[str], verb: str = NAMED) -> None:
            if writer == reader or not isinstance(writer, str):  # N1
                return
            for record in (r for i in ids for r in self.by_id.get(i, ())):
                # N5: no label, no opening. Clearance is checked on top.
                if (
                    verb in self._verbs(reader, record.layer)
                    and record.get("classification") is not None
                    and cleared_for(reader, dict(record.data))
                ):
                    found.append((reader, writer, record))

        for task in self.tasks:
            if task.get("assigned_to") != reader:
                continue
            if reader in QA_IDS:
                if task.get("created_by") not in TRUSTED:  # Q3
                    continue
                add(task.get("created_by"), {task.id})
            if task.get("status") not in _CLOSED_TASK:  # N4
                add(task.get("created_by"), names_in(task, ("input_refs",)))
        if reader in QA_IDS:
            for work in self._deliverables():
                if work.get("status") in REVIEWABLE:  # Q2
                    add(work.get("created_by"), names_in(work))
            return found
        for handoff in self.handoffs:
            if handoff.get("to_agent") == reader and self._open_handoff(handoff):
                add(handoff.get("created_by"), names_in(handoff))
        if reader == DIRECTOR:
            self._add_linked(add)
        return found

    def _deliverables(self) -> list[_Record]:
        return [r for r in self.records if r.layer == DELIVERABLES and not within(r.path, QA_REPORTS)]

    def _open_handoff(self, handoff: _Record) -> bool:
        about = [t for t in self.tasks if t.id == handoff.get("task_id")]
        if about:
            return all(t.get("status") not in _CLOSED_TASK for t in about)
        return handoff.get("status") not in _ANSWERED

    def _add_linked(self, add: Any) -> None:
        """Records of the Director's initiatives, and records that others name in their work there."""
        initiatives = {str(t.get("initiative_id")) for t in self.tasks if t.get("assigned_to") == DIRECTOR}
        initiatives |= {
            r.id for r in self.records
            if r.layer == _INITIATIVES and r.id.startswith("INIT-")
            and DIRECTOR in (r.get("assigned_agents") or ())
        }
        for record in self.records:
            about = {record.id, str(record.get("initiative_id")), *_ids(record.get("related_records"))}
            if not about & initiatives:
                continue
            author = record.get("created_by")
            # The record itself belongs to the initiative, whoever wrote it.
            add(CHIEF_OF_STAFF, {record.id}, LINKED)
            if record.id.startswith("TASK-"):
                # Only the brief: the holder of a task may edit its other links.
                add(author, names_in(record, ("input_refs",)), LINKED)
            elif record.id.startswith(("INIT-", "HOF-")) or record.layer == DELIVERABLES:
                add(author, names_in(record), LINKED)
