"""MEM-03: Canonical entity, typed relationship, bitemporal history, and graph retrieval service.

Security model (see docs/architecture/mem-01-03-integration-plan.md):
- Every mutation requires a verified `ActorPrincipal` (authentication) and is authorized through
  `GovernanceService` plus data-clearance checks (authorization).
- Reads accept a `caller` (principal | str | None); unknown/unclassified data fails closed and
  unreadable records are indistinguishable from missing ones.
- Entity merges require a persisted, version- and hash-bound approval, are replay protected,
  lease-locked, logged append-only, resumable and integrity verified.
"""

from __future__ import annotations

import contextlib
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from difflib import SequenceMatcher
from typing import Any

from core.exceptions import (
    ApprovalError,
    ClassificationError,
    ConcurrencyConflictError,
    EntityResolutionError,
    GraphIntegrityError,
    MemoryConflictError,
    PermissionDeniedError,
)
from core.identity import ActorPrincipal, Reader
from core.timeutil import format_iso_utc
from integrations.google_drive.transport import DriveTransport
from services.approval_service import ApprovalService
from services.memory_authz import (
    PROPOSE_ACTION,
    WRITE_ACTION,
    Listener,
    ListenerMixin,
    MemoryAuthorizer,
)
from services.memory_taxonomy import (
    MemoryTaxonomy,
    canonical_fingerprint,
    intervals_overlap,
    is_in_half_open_interval,
    parse_iso_datetime,
    provenance_errors,
    slugify_id,
    validate_interval,
)
from services.validation_service import ValidationService

GRAPH_ENTITIES_PREFIX = "02 - Shared Business Knowledge/Knowledge Graph/Entities"
GRAPH_RELATIONSHIPS_PREFIX = "02 - Shared Business Knowledge/Knowledge Graph/Relationships"
GRAPH_MERGES_PREFIX = "02 - Shared Business Knowledge/Knowledge Graph/Merge Proposals"
GRAPH_CONFLICTS_PREFIX = "02 - Shared Business Knowledge/Knowledge Graph/Conflicts"
GRAPH_LOCKS_PREFIX = "07 - Agent Working Memory/Locks"
GRAPH_MERGE_LOGS_PREFIX = "07 - Agent Working Memory/Merge Logs"
APPROVALS_PREFIX = "05 - Decisions and Approvals/Approvals"
CONSUMED_APPROVALS_PREFIX = "05 - Decisions and Approvals/Consumed Approvals"

LOCK_LEASE_SECONDS = 900
MERGEABLE_PROPOSAL_STATUSES = frozenset({"proposed", "under_review", "approved"})

DEFAULT_EXCLUDED_STATUSES = frozenset({"disputed", "superseded", "archived", "merged"})
DEFAULT_EXCLUDED_VALIDATION = frozenset({"expired", "disputed", "unverified", "rejected"})


def merge_payload_hash(proposal: dict[str, Any]) -> str:
    """Canonical hash of the approval-relevant merge payload (excludes mutable lifecycle fields)."""
    return canonical_fingerprint(
        {
            "proposal_id": proposal["proposal_id"],
            "surviving_entity_id": proposal["surviving_entity_id"],
            "candidate_entity_ids": sorted(proposal["candidate_entity_ids"]),
            "rationale": proposal["rationale"],
            "evidence_refs": sorted(proposal["evidence_refs"]),
            "impact_analysis": proposal["impact_analysis"],
        }
    )


@dataclass(frozen=True)
class ResolutionCandidate:
    """Candidate match produced by the 6-stage entity resolution pipeline."""

    entity_id: str
    canonical_name: str
    entity_type: str
    stage: str
    confidence: float
    reason: str
    exact_match: bool


@dataclass(frozen=True)
class ResolutionResult:
    """Structured result of entity resolution; fuzzy matches are never auto-merged."""

    status: str  # resolved | ambiguous | unresolved
    resolved_entity_id: str | None
    candidates: tuple[ResolutionCandidate, ...]


@dataclass(frozen=True)
class GraphTraversalResult:
    """Permission-filtered, bounded graph neighborhood result."""

    root_entity_id: str
    nodes: tuple[dict[str, Any], ...]
    edges: tuple[dict[str, Any], ...]
    depth: int
    truncated: bool


class GraphMemoryService(ListenerMixin):
    """Versioned, append-only entity/relationship store with bitemporal semantics.

    Storage layout (one JSON document per version keeps history immutable & auditable):
    - `<entities_prefix>/<entity_id>/v<N>.json`
    - `<relationships_prefix>/<relationship_id>/v<N>.json`
    - `<merges_prefix>/<proposal_id>.json`
    - `<conflicts_prefix>/<conflict_id>.json`
    - `<locks_prefix>/entity-<entity_id>.lock.json` (lease locks)
    - `<merge_logs_prefix>/<proposal_id>/<execution_id>/<seq>-<event>.json` (append-only)
    """

    def __init__(
        self,
        transport: DriveTransport,
        *,
        taxonomy: MemoryTaxonomy | None = None,
        validator: ValidationService | None = None,
        authorizer: MemoryAuthorizer | None = None,
        approvals: ApprovalService | None = None,
        entities_prefix: str = GRAPH_ENTITIES_PREFIX,
        relationships_prefix: str = GRAPH_RELATIONSHIPS_PREFIX,
        merges_prefix: str = GRAPH_MERGES_PREFIX,
        conflicts_prefix: str = GRAPH_CONFLICTS_PREFIX,
        locks_prefix: str = GRAPH_LOCKS_PREFIX,
        merge_logs_prefix: str = GRAPH_MERGE_LOGS_PREFIX,
        approvals_prefix: str = APPROVALS_PREFIX,
        consumed_prefix: str = CONSUMED_APPROVALS_PREFIX,
        agent_clearances: dict[str, str] | None = None,
        consistency_coordinator: Any = None,
    ) -> None:
        self.transport = transport
        self.taxonomy = taxonomy or MemoryTaxonomy.from_yaml()
        self._validator = validator or ValidationService()
        self.authz = authorizer or MemoryAuthorizer(
            taxonomy=self.taxonomy, clearances=agent_clearances
        )
        self._approvals = approvals or ApprovalService(self._validator)
        self._consistency = consistency_coordinator
        self.entities_prefix = entities_prefix.strip("/")
        self.relationships_prefix = relationships_prefix.strip("/")
        self.merges_prefix = merges_prefix.strip("/")
        self.conflicts_prefix = conflicts_prefix.strip("/")
        self.locks_prefix = locks_prefix.strip("/")
        self.merge_logs_prefix = merge_logs_prefix.strip("/")
        self.approvals_prefix = approvals_prefix.strip("/")
        self.consumed_prefix = consumed_prefix.strip("/")
        self._listeners: list[Listener] = []
        self._sys = self.authz.system_reader

    def _run_locked(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        fn: Any,
        compensate: bool = True,
        advance_epoch: bool = False,
    ) -> Any:
        if compensate and self._consistency is not None:
            result, _ = self._consistency.execute_mutation(
                actor_id=actor_id,
                operation=operation,
                resource_type=resource_type,
                resource_id=resource_id,
                classification=classification,
                fn=lambda _tx: fn(),
                advance_epoch=advance_epoch,
            )
            return result
        if self._consistency is not None:
            with self._consistency._acquire_writer_coordination(actor_id):
                return fn()
        lock = getattr(self.transport, "writer_lock", None)
        lease = lock.acquire(actor_id) if lock is not None else None
        try:
            return fn()
        finally:
            if lease is not None and lock is not None:
                lock.release(lease.lease_id, holder=actor_id)

    # --- Path helpers ---

    def _entity_dir(self, entity_id: str) -> str:
        return f"{self.entities_prefix}/{entity_id}/"

    def _entity_version_path(self, entity_id: str, version: int) -> str:
        return f"{self.entities_prefix}/{entity_id}/v{version}.json"

    def _rel_dir(self, rel_id: str) -> str:
        return f"{self.relationships_prefix}/{rel_id}/"

    def _rel_version_path(self, rel_id: str, version: int) -> str:
        return f"{self.relationships_prefix}/{rel_id}/v{version}.json"

    def _merge_path(self, proposal_id: str) -> str:
        return f"{self.merges_prefix}/{proposal_id}.json"

    def _conflict_path(self, conflict_id: str) -> str:
        return f"{self.conflicts_prefix}/{conflict_id}.json"

    def _lock_path(self, entity_id: str) -> str:
        return f"{self.locks_prefix}/entity-{entity_id}.lock.json"

    def _consumed_path(self, approval_id: str) -> str:
        return f"{self.consumed_prefix}/{approval_id}.json"

    # --- Bitemporal version loaders ---

    def _load_entity_versions(self, entity_id: str) -> list[dict[str, Any]]:
        paths = self.transport.list_paths(self._entity_dir(entity_id))
        versions = [self.transport.read_json(p) for p in paths]
        return sorted(versions, key=lambda r: int(r.get("record_version", 0)))

    def _load_rel_versions(self, rel_id: str) -> list[dict[str, Any]]:
        paths = self.transport.list_paths(self._rel_dir(rel_id))
        versions = [self.transport.read_json(p) for p in paths]
        return sorted(versions, key=lambda r: int(r.get("record_version", 0)))

    def _list_all_entity_ids(self) -> list[str]:
        prefix = f"{self.entities_prefix}/"
        ids: set[str] = set()
        for path in self.transport.list_paths(prefix):
            remainder = path[len(prefix) :]
            if "/" in remainder:
                ids.add(remainder.split("/", 1)[0])
        return sorted(ids)

    def _list_all_rel_ids(self) -> list[str]:
        prefix = f"{self.relationships_prefix}/"
        ids: set[str] = set()
        for path in self.transport.list_paths(prefix):
            remainder = path[len(prefix) :]
            if "/" in remainder:
                ids.add(remainder.split("/", 1)[0])
        return sorted(ids)

    @staticmethod
    def _select_bitemporal_version(
        versions: list[dict[str, Any]],
        *,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
    ) -> dict[str, Any] | None:
        """Select the version matching valid_at and known_at using half-open [from, to) semantics."""
        if not versions:
            return None
        known_dt = parse_iso_datetime(known_at) if known_at is not None else None
        valid_dt = parse_iso_datetime(valid_at) if valid_at is not None else None

        candidates: list[dict[str, Any]] = []
        for rec in versions:
            if known_dt is not None:
                if not is_in_half_open_interval(
                    known_dt, rec.get("recorded_from"), rec.get("recorded_to")
                ):
                    continue
            else:
                if rec.get("recorded_to") is not None:
                    continue

            if valid_dt is not None and not is_in_half_open_interval(
                valid_dt, rec.get("valid_from"), rec.get("valid_to")
            ):
                continue
            candidates.append(rec)

        if not candidates:
            return None
        return max(candidates, key=lambda r: int(r.get("record_version", 0)))

    # --- Classification governance helpers ---

    def _max_cls(self, *records: dict[str, Any]) -> str | None:
        """Most restrictive classification across records; None if any is missing/invalid."""
        try:
            return self.taxonomy.most_restrictive(
                [self.taxonomy.normalize_classification(r.get("classification")) for r in records]
            )
        except ClassificationError:
            return None

    def _version_visible(
        self, reader: Reader, rec: dict[str, Any], versions: list[dict[str, Any]]
    ) -> bool:
        """Historical versions inherit the stricter of their own and the latest classification."""
        return self.authz.can_read(reader, self._max_cls(rec, versions[-1]))

    def _edge_visible(self, reader: Reader, edge: dict[str, Any]) -> bool:
        """Edge classification is the max of the edge and the live classification of endpoints."""
        recs = [edge]
        for eid in (edge.get("source_entity_id", ""), edge.get("target_entity_id", "")):
            versions = self._load_entity_versions(eid)
            if not versions:
                return False
            recs.append(versions[-1])
        return self.authz.can_read(reader, self._max_cls(*recs))

    def _principal_reader(self, principal: ActorPrincipal) -> Reader:
        return Reader(principal.agent_id, True)

    # --- Entity CRUD (append-only bitemporal history) ---

    def create_entity(
        self,
        entity: dict[str, Any],
        *,
        actor: ActorPrincipal,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Validate and persist a new canonical entity (version 1). Requires authorization."""
        etype = entity.get("entity_type")
        if etype not in self.taxonomy.entity_types:
            raise GraphIntegrityError(f"Unknown or unapproved entity_type: {etype!r}")
        cls = self.taxonomy.normalize_classification(entity.get("classification"))
        errs = provenance_errors(entity.get("provenance"))
        if errs:
            raise GraphIntegrityError("Entity provenance invalid: " + "; ".join(errs))
        self.authz.authorize_write(
            actor, action=WRITE_ACTION, resource=self.entities_prefix, classification=cls, now=now
        )

        eid = entity.get("entity_id", "")
        if self._load_entity_versions(eid):
            raise ConcurrencyConflictError(f"Duplicate canonical entity_id: {eid}")

        now_iso = format_iso_utc(now or datetime.now(UTC))
        record = dict(entity)
        record.setdefault("schema_version", "1.0.0")
        record.setdefault("record_version", 1)
        record.setdefault("created_at", now_iso)
        record.setdefault("updated_at", now_iso)
        record.setdefault("recorded_from", now_iso)
        record.setdefault("recorded_to", None)
        record.setdefault("valid_from", None)
        record.setdefault("valid_to", None)
        record.setdefault("aliases", [])
        record.setdefault("redirect_from", [])
        record.setdefault("merged_into", None)

        validate_interval(record["valid_from"], record["valid_to"], label="valid_time")
        validate_interval(record["recorded_from"], record["recorded_to"], label="recorded_time")
        self._validator.validate_record(record, "entity")

        def _write() -> dict[str, Any]:
            self.transport.write_json(self._entity_version_path(eid, record["record_version"]), record)
            self._notify("graph_entity_created")
            return record

        return self._run_locked(
            actor_id=actor.agent_id,
            operation="create_entity",
            resource_type="entity",
            resource_id=str(eid),
            classification=cls,
            fn=_write,
            compensate=False,
        )

    def update_entity(
        self,
        entity_id: str,
        updates: dict[str, Any],
        *,
        expected_version: int,
        actor: ActorPrincipal,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Authorized append of a new entity version (see `_update_entity`)."""
        versions = self._load_entity_versions(entity_id)
        principal = self.authz.authorize_write(
            actor, action=WRITE_ACTION, resource=self.entities_prefix, now=now
        )
        reader = self._principal_reader(principal)
        if not versions or not self._version_visible(reader, versions[-1], versions):
            raise FileNotFoundError(f"Entity not found or not accessible: {entity_id}")
        current_cls = self.taxonomy.normalize_classification(versions[-1].get("classification"))
        if "classification" in updates:
            new_cls = self.taxonomy.normalize_classification(updates["classification"])
            if (
                self.taxonomy.classification_rank(new_cls)
                < self.taxonomy.classification_rank(current_cls)
                and principal.agent_id != "owner"
            ):
                raise PermissionDeniedError("Declassification requires the owner")
            self.authz.authorize_write(
                actor, action=WRITE_ACTION, resource=self.entities_prefix,
                classification=new_cls, now=now,
            )
        return self._run_locked(
            actor_id=principal.agent_id,
            operation="update_entity",
            resource_type="entity",
            resource_id=entity_id,
            classification=current_cls,
            fn=lambda: self._update_entity(
                entity_id, updates, expected_version=expected_version, now=now
            ),
            compensate=False,
        )

    def _update_entity(
        self,
        entity_id: str,
        updates: dict[str, Any],
        *,
        expected_version: int,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Append a new entity version while closing the previous recorded-time version.

        Enforces immutable entity_id; renames automatically preserve prior name as alias.
        """
        if "entity_id" in updates and updates["entity_id"] != entity_id:
            raise GraphIntegrityError(
                f"Canonical entity_id is immutable: cannot change '{entity_id}' to "
                f"'{updates['entity_id']}'"
            )
        versions = self._load_entity_versions(entity_id)
        if not versions:
            raise FileNotFoundError(f"Entity not found: {entity_id}")
        current = versions[-1]
        if int(current["record_version"]) != expected_version:
            raise ConcurrencyConflictError(
                f"Version conflict for {entity_id}: expected v{expected_version}, "
                f"found v{current['record_version']}"
            )

        now_iso = format_iso_utc(now or datetime.now(UTC))
        prev_from = parse_iso_datetime(current["recorded_from"])
        now_dt = parse_iso_datetime(now_iso)
        if now_dt <= prev_from:
            now_iso = format_iso_utc(prev_from + timedelta(milliseconds=1))

        closed_prev = dict(current)
        closed_prev["recorded_to"] = now_iso

        new_rec = dict(current)
        new_rec.update(updates)
        new_rec["entity_id"] = entity_id
        if new_rec["entity_type"] not in self.taxonomy.entity_types:
            raise GraphIntegrityError(f"Unknown entity_type: {new_rec['entity_type']!r}")
        self.taxonomy.normalize_classification(new_rec.get("classification"))

        old_name = current.get("canonical_name")
        aliases = list(new_rec.get("aliases", []))
        if old_name and new_rec.get("canonical_name") != old_name and old_name not in aliases:
            aliases.append(old_name)
        new_rec["aliases"] = sorted(set(aliases))

        new_version = expected_version + 1
        new_rec["record_version"] = new_version
        new_rec["updated_at"] = now_iso
        new_rec["recorded_from"] = now_iso
        new_rec["recorded_to"] = None

        validate_interval(new_rec.get("valid_from"), new_rec.get("valid_to"), label="valid_time")
        validate_interval(
            new_rec.get("recorded_from"), new_rec.get("recorded_to"), label="recorded_time"
        )
        self._validator.validate_record(new_rec, "entity")

        self.transport.write_json(self._entity_version_path(entity_id, expected_version), closed_prev)
        self.transport.write_json(self._entity_version_path(entity_id, new_version), new_rec)

        # Classification upgrades propagate to incident edges immediately.
        old_rank = self.taxonomy.classification_rank(
            self.taxonomy.normalize_classification(current.get("classification"))
        )
        if self.taxonomy.classification_rank(new_rec["classification"]) > old_rank:
            self._propagate_classification(entity_id, new_rec["classification"], now)
        self._notify("graph_entity_updated")
        return new_rec

    def _propagate_classification(
        self, entity_id: str, classification: str, now: datetime | None
    ) -> None:
        for rid in self._list_all_rel_ids():
            versions = self._load_rel_versions(rid)
            edge = versions[-1] if versions else None
            if edge is None or entity_id not in (
                edge.get("source_entity_id"),
                edge.get("target_entity_id"),
            ):
                continue
            merged = self._max_cls(edge, {"classification": classification})
            if merged != edge.get("classification"):
                self._update_relationship_version(rid, {"classification": merged}, now=now)

    def _get_entity(
        self,
        reader: Reader,
        entity_id: str,
        *,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
        follow_redirects: bool = True,
        _depth: int = 0,
    ) -> dict[str, Any]:
        versions = self._load_entity_versions(entity_id)
        selected = self._select_bitemporal_version(versions, valid_at=valid_at, known_at=known_at)
        if selected is None or not self._version_visible(reader, selected, versions):
            raise FileNotFoundError(f"Entity '{entity_id}' not found or not accessible")

        if (
            follow_redirects
            and selected.get("status") == "merged"
            and selected.get("merged_into")
            and _depth < 10
        ):
            return self._get_entity(
                reader,
                selected["merged_into"],
                valid_at=valid_at,
                known_at=known_at,
                follow_redirects=True,
                _depth=_depth + 1,
            )
        return selected

    def get_entity(
        self,
        entity_id: str,
        *,
        caller: Any = None,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
        follow_redirects: bool = True,
    ) -> dict[str, Any]:
        """Retrieve one entity version, enforcing classification (fail closed)."""
        return self._get_entity(
            self.authz.reader(caller),
            entity_id,
            valid_at=valid_at,
            known_at=known_at,
            follow_redirects=follow_redirects,
        )

    def get_history(
        self,
        record_id: str,
        *,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
        caller: Any = None,
    ) -> list[dict[str, Any]]:
        """Return version history for an ENT-* or REL-* record filtered by permissions."""
        reader = self.authz.reader(caller)
        if record_id.startswith("ENT-"):
            versions = self._load_entity_versions(record_id)
        elif record_id.startswith("REL-"):
            versions = self._load_rel_versions(record_id)
        else:
            return []
        if not versions:
            return []
        latest = versions[-1]

        if valid_at is not None or known_at is not None:
            selected = self._select_bitemporal_version(
                versions, valid_at=valid_at, known_at=known_at
            )
            versions = [selected] if selected is not None else []

        out: list[dict[str, Any]] = []
        for v in versions:
            if record_id.startswith("ENT-"):
                ok = self.authz.can_read(reader, self._max_cls(v, latest))
            else:
                ok = self._edge_visible(reader, latest) and self.authz.can_read(
                    reader, self._max_cls(v, latest)
                )
            if ok:
                out.append(v)
        return out

    # --- Relationships (vocabulary, endpoint, cardinality, cycle, bitemporal) ---

    def _has_path(
        self,
        start_id: str,
        target_id: str,
        rel_type: str,
    ) -> bool:
        """Return True if target_id is reachable from start_id via active edges of rel_type."""
        visited: set[str] = set()
        queue: deque[str] = deque([start_id])
        while queue:
            curr = queue.popleft()
            if curr == target_id:
                return True
            if curr in visited:
                continue
            visited.add(curr)
            for rid in self._list_all_rel_ids():
                edge = self._select_bitemporal_version(self._load_rel_versions(rid))
                if edge is None or edge.get("status") != "active":
                    continue
                if edge.get("relationship_type") == rel_type and edge.get("source_entity_id") == curr:
                    nxt = edge.get("target_entity_id")
                    if nxt and nxt not in visited:
                        queue.append(nxt)
        return False

    def create_relationship(
        self,
        relationship: dict[str, Any],
        *,
        actor: ActorPrincipal,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Validate and persist a typed relationship edge (version 1). Requires authorization."""
        principal = self.authz.authorize_write(
            actor, action=WRITE_ACTION, resource=self.relationships_prefix, now=now
        )
        reader = self._principal_reader(principal)
        return self._run_locked(
            actor_id=principal.agent_id,
            operation="create_relationship",
            resource_type="relationship",
            resource_id=str(relationship.get("relationship_id", "")),
            classification=str(relationship.get("classification") or "internal"),
            fn=lambda: self._create_relationship(
                relationship, reader=reader, principal=principal, now=now
            ),
            compensate=False,
        )

    def _create_relationship(
        self,
        relationship: dict[str, Any],
        *,
        reader: Reader,
        principal: ActorPrincipal,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        rel_id = relationship.get("relationship_id", "")
        if self._load_rel_versions(rel_id):
            raise ConcurrencyConflictError(f"Duplicate relationship_id: {rel_id}")

        rel_type = relationship.get("relationship_type", "")
        rule = self.taxonomy.relationship_rules.get(rel_type)
        if rule is None:
            raise GraphIntegrityError(f"Unknown relationship_type: {rel_type!r}")

        errs = provenance_errors(relationship.get("provenance"))
        if errs:
            raise GraphIntegrityError("Relationship provenance invalid: " + "; ".join(errs))

        src_id = relationship.get("source_entity_id", "")
        tgt_id = relationship.get("target_entity_id", "")
        endpoints: list[dict[str, Any]] = []
        for eid in (src_id, tgt_id):
            versions = self._load_entity_versions(eid)
            # Missing and inaccessible endpoints are indistinguishable (no existence leakage).
            if not versions or not self._version_visible(reader, versions[-1], versions):
                raise GraphIntegrityError(
                    f"Dangling edge endpoint not found or not accessible: {eid}"
                )
            endpoints.append(versions[-1])
        src, tgt = endpoints
        if not rule.allows_endpoints(src["entity_type"], tgt["entity_type"]):
            raise GraphIntegrityError(
                f"Relationship '{rel_type}' does not allow {src['entity_type']} -> {tgt['entity_type']}"
            )

        now_iso = format_iso_utc(now or datetime.now(UTC))
        record = dict(relationship)
        record.setdefault("directionality", rule.directionality)
        record.setdefault("schema_version", "1.0.0")
        record.setdefault("record_version", 1)
        record.setdefault("recorded_from", now_iso)
        record.setdefault("recorded_to", None)
        record.setdefault("valid_from", None)
        record.setdefault("valid_to", None)
        record.setdefault("updated_at", now_iso)

        # Caller-supplied classification can only raise the inherited endpoint classification.
        inherited = [src, tgt]
        if record.get("classification") is not None:
            inherited.append({"classification": record["classification"]})
        final_cls = self._max_cls(*inherited)
        if final_cls is None:
            raise ClassificationError("Relationship classification could not be derived")
        record["classification"] = final_cls
        self.authz.authorize_write(
            principal, action=WRITE_ACTION, resource=self.relationships_prefix,
            classification=final_cls, now=now,
        )

        validate_interval(record["valid_from"], record["valid_to"], label="valid_time")
        validate_interval(record["recorded_from"], record["recorded_to"], label="recorded_time")
        self._validator.validate_record(record, "relationship")

        if (
            not rule.cycles_allowed
            and record.get("status") == "active"
            and (src["entity_id"] == tgt["entity_id"] or self._has_path(tgt["entity_id"], src["entity_id"], rel_type))
        ):
            raise GraphIntegrityError(
                f"Cycle prohibited for relationship '{rel_type}': {src_id} -> {tgt_id}"
            )

        if record.get("status") == "active" and rule.cardinality in {
            "one_to_one",
            "many_to_one",
            "one_to_many",
        }:
            for existing_rid in self._list_all_rel_ids():
                existing = self._select_bitemporal_version(self._load_rel_versions(existing_rid))
                if (
                    existing is None
                    or existing.get("status") != "active"
                    or existing.get("relationship_type") != rel_type
                ):
                    continue
                if not intervals_overlap(
                    record["valid_from"],
                    record["valid_to"],
                    existing.get("valid_from"),
                    existing.get("valid_to"),
                ):
                    continue
                if rule.cardinality in {"one_to_one", "many_to_one"} and (
                    existing.get("source_entity_id") == src_id
                ):
                    raise GraphIntegrityError(
                        f"Cardinality violation ({rule.cardinality}) for '{rel_type}' from {src_id}"
                    )
                if rule.cardinality in {"one_to_one", "one_to_many"} and (
                    existing.get("target_entity_id") == tgt_id
                ):
                    raise GraphIntegrityError(
                        f"Cardinality violation ({rule.cardinality}) for '{rel_type}' to {tgt_id}"
                    )

        self.transport.write_json(self._rel_version_path(rel_id, record["record_version"]), record)
        self._notify("graph_relationship_created")
        return record

    def _update_relationship_version(
        self,
        rel_id: str,
        updates: dict[str, Any],
        *,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        versions = self._load_rel_versions(rel_id)
        if not versions:
            raise FileNotFoundError(f"Relationship not found: {rel_id}")
        current = versions[-1]
        expected_version = int(current["record_version"])

        now_iso = format_iso_utc(now or datetime.now(UTC))
        prev_from = parse_iso_datetime(current["recorded_from"])
        if parse_iso_datetime(now_iso) <= prev_from:
            now_iso = format_iso_utc(prev_from + timedelta(milliseconds=1))

        closed_prev = dict(current)
        closed_prev["recorded_to"] = now_iso

        new_rec = dict(current)
        new_rec.update(updates)
        new_rec["relationship_id"] = rel_id
        new_version = expected_version + 1
        new_rec["record_version"] = new_version
        new_rec["updated_at"] = now_iso
        new_rec["recorded_from"] = now_iso
        new_rec["recorded_to"] = None

        self._validator.validate_record(new_rec, "relationship")
        self.transport.write_json(self._rel_version_path(rel_id, expected_version), closed_prev)
        self.transport.write_json(self._rel_version_path(rel_id, new_version), new_rec)
        self._notify("graph_relationship_updated")
        return new_rec

    # --- Supersession, Merge Proposals, and Conflicts ---

    def supersede_entity(
        self,
        old_entity_id: str,
        new_entity_id: str,
        *,
        relationship_id: str,
        actor: ActorPrincipal,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Mark old entity as superseded and create an explicit supersedes relationship."""
        principal = self.authz.authorize_write(
            actor, action=WRITE_ACTION, resource=self.entities_prefix, now=now
        )
        reader = self._principal_reader(principal)
        now_dt = now or datetime.now(UTC)
        old = self._get_entity(reader, old_entity_id, follow_redirects=False)
        self._get_entity(reader, new_entity_id, follow_redirects=False)
        now_iso = format_iso_utc(now_dt)
        provenance = [
            {
                "claim_id": f"CLM-SUP-{slugify_id(old_entity_id)}-{slugify_id(new_entity_id)}"[:60],
                "claim_text": f"{new_entity_id} supersedes {old_entity_id}",
                "source_record_id": new_entity_id,
                "drive_locator": self._entity_dir(new_entity_id),
                "derivation_type": "normalized",
                "validation_status": "validated",
                "confidence": 1.0,
                "reviewer": principal.agent_id,
                "recorded_at": now_iso,
            }
        ]
        # Create the edge first: a failure leaves an inert extra edge, never an orphan status.
        edge = self._create_relationship(
            {
                "relationship_id": relationship_id,
                "source_entity_id": new_entity_id,
                "relationship_type": "supersedes",
                "target_entity_id": old_entity_id,
                "directionality": "directed",
                "status": "active",
                "source_refs": [old_entity_id, new_entity_id],
                "confidence": 1.0,
                "validation_status": "validated",
                "created_by": principal.agent_id,
                "classification": old.get("classification"),
                "provenance": provenance,
            },
            reader=reader,
            principal=principal,
            now=now_dt,
        )
        self._update_entity(
            old_entity_id,
            {"status": "superseded"},
            expected_version=int(old["record_version"]),
            now=now_dt,
        )
        return edge

    def propose_merge(
        self,
        proposal_id: str,
        surviving_entity_id: str,
        candidate_entity_ids: list[str],
        *,
        rationale: str,
        evidence_refs: list[str],
        confidence: float,
        actor: ActorPrincipal,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Create a governed merge proposal without modifying either entity."""
        principal = self.authz.authorize_write(
            actor, action=PROPOSE_ACTION, resource=self.merges_prefix, now=now
        )
        reader = self._principal_reader(principal)
        if surviving_entity_id in candidate_entity_ids:
            raise EntityResolutionError("surviving_entity_id cannot also be in candidate_entity_ids")
        if self.transport.exists(self._merge_path(proposal_id)):
            raise ConcurrencyConflictError(f"Duplicate merge proposal: {proposal_id}")
        surv = self._get_entity(reader, surviving_entity_id, follow_redirects=False)
        for cid in candidate_entity_ids:
            cand = self._get_entity(reader, cid, follow_redirects=False)
            if cand["entity_type"] != surv["entity_type"]:
                raise EntityResolutionError(
                    f"Cannot merge different entity types: {cid} ({cand['entity_type']}) "
                    f"into {surviving_entity_id} ({surv['entity_type']})"
                )

        affected_rels: list[str] = []
        cand_set = set(candidate_entity_ids)
        for rid in self._list_all_rel_ids():
            edge = self._select_bitemporal_version(self._load_rel_versions(rid))
            if edge is None:
                continue
            if edge["source_entity_id"] in cand_set or edge["target_entity_id"] in cand_set:
                affected_rels.append(rid)

        now_iso = format_iso_utc(now or datetime.now(UTC))
        proposal: dict[str, Any] = {
            "proposal_id": proposal_id,
            "surviving_entity_id": surviving_entity_id,
            "candidate_entity_ids": list(candidate_entity_ids),
            "rationale": rationale,
            "evidence_refs": list(evidence_refs),
            "confidence": confidence,
            "impact_analysis": {
                "affected_relationship_count": len(affected_rels),
                "affected_relationship_ids": sorted(affected_rels),
            },
            "status": "proposed",
            "proposed_by": principal.agent_id,
            "created_at": now_iso,
            "updated_at": now_iso,
            "applied_at": None,
            "schema_version": "1.1.0",
            "record_version": 1,
        }
        proposal["payload_hash"] = merge_payload_hash(proposal)
        self._validator.validate_record(proposal, "merge-proposal")
        self.transport.write_json(self._merge_path(proposal_id), proposal)
        return proposal

    # --- Merge execution: locks, logs, approvals, integrity ---

    def _acquire_locks(
        self, entity_ids: list[str], execution_id: str, holder: str, now_dt: datetime
    ) -> list[str]:
        """Acquire per-entity lease locks (sorted order); roll back newly acquired on conflict."""
        newly: list[str] = []
        try:
            for eid in sorted(entity_ids):
                path = self._lock_path(eid)
                if self.transport.exists(path):
                    lock = self.transport.read_json(path)
                    live = (
                        not lock.get("released")
                        and parse_iso_datetime(lock["expires_at"]) > now_dt
                    )
                    if live and lock.get("execution_id") != execution_id:
                        raise ConcurrencyConflictError(
                            f"Entity {eid} is locked by execution {lock.get('execution_id')}"
                        )
                    if live:
                        continue  # already held by this execution (resume)
                self.transport.write_json(
                    path,
                    {
                        "entity_id": eid,
                        "execution_id": execution_id,
                        "holder": holder,
                        "acquired_at": format_iso_utc(now_dt),
                        "expires_at": format_iso_utc(now_dt + timedelta(seconds=LOCK_LEASE_SECONDS)),
                        "released": False,
                    },
                )
                if self.transport.read_json(path).get("execution_id") != execution_id:
                    raise ConcurrencyConflictError(f"Lost lock race on {eid}")
                newly.append(eid)
        except ConcurrencyConflictError:
            self._release_locks(newly, execution_id, now_dt)
            raise
        return newly

    def _release_locks(self, entity_ids: list[str], execution_id: str, now_dt: datetime) -> None:
        for eid in entity_ids:
            path = self._lock_path(eid)
            if not self.transport.exists(path):
                continue
            lock = self.transport.read_json(path)
            if lock.get("execution_id") == execution_id:
                lock["released"] = True
                lock["released_at"] = format_iso_utc(now_dt)
                self.transport.write_json(path, lock)

    def _log_event(
        self,
        proposal_id: str,
        execution_id: str,
        event: str,
        payload: dict[str, Any],
        now_dt: datetime,
    ) -> None:
        """Append one immutable log record; existing log files are never overwritten."""
        base = f"{self.merge_logs_prefix}/{proposal_id}/{execution_id}/"
        seq = len(self.transport.list_paths(base)) + 1
        path = f"{base}{seq:04d}-{event}.json"
        if self.transport.exists(path):
            raise GraphIntegrityError(f"Append-only merge log violation at {path}")
        self.transport.write_json(
            path,
            {
                "proposal_id": proposal_id,
                "execution_id": execution_id,
                "sequence": seq,
                "event": event,
                "at": format_iso_utc(now_dt),
                "payload": payload,
            },
        )

    def get_merge_log(self, proposal_id: str, execution_id: str) -> list[dict[str, Any]]:
        base = f"{self.merge_logs_prefix}/{proposal_id}/{execution_id}/"
        return [self.transport.read_json(p) for p in self.transport.list_paths(base)]

    def verify_merge_integrity(self, proposal: dict[str, Any]) -> None:
        """Post-merge invariant checks; raises GraphIntegrityError on any violation."""
        surv_id = proposal["surviving_entity_id"]
        cand_ids = list(proposal["candidate_entity_ids"])
        surv_versions = self._load_entity_versions(surv_id)
        if not surv_versions:
            raise GraphIntegrityError(f"Surviving entity missing: {surv_id}")
        surv = surv_versions[-1]
        if surv.get("status") == "merged":
            raise GraphIntegrityError(f"Surviving entity {surv_id} is itself merged")
        surv_cls = self._max_cls(surv)
        for cid in cand_ids:
            versions = self._load_entity_versions(cid)
            cand = versions[-1] if versions else None
            if cand is None or cand.get("status") != "merged" or cand.get("merged_into") != surv_id:
                raise GraphIntegrityError(f"Candidate {cid} not merged into {surv_id}")
            if cid not in surv.get("redirect_from", []):
                raise GraphIntegrityError(f"Survivor missing redirect for {cid}")
            if cand.get("canonical_name") not in surv.get("aliases", []):
                raise GraphIntegrityError(f"Survivor missing alias for {cid}")
            cand_cls = self._max_cls(cand)
            if (
                surv_cls is None
                or cand_cls is None
                or self.taxonomy.classification_rank(surv_cls)
                < self.taxonomy.classification_rank(cand_cls)
            ):
                raise GraphIntegrityError(f"Survivor classification weaker than candidate {cid}")
        cand_set = set(cand_ids)
        for rid in self._list_all_rel_ids():
            versions = self._load_rel_versions(rid)
            edge = versions[-1] if versions else None
            if edge is None or edge.get("status") != "active":
                continue
            if edge["source_entity_id"] in cand_set or edge["target_entity_id"] in cand_set:
                raise GraphIntegrityError(f"Active edge {rid} still references a merged entity")
            rule = self.taxonomy.relationship_rules.get(edge.get("relationship_type", ""))
            if (
                rule is not None
                and not rule.cycles_allowed
                and edge["source_entity_id"] == edge["target_entity_id"]
            ):
                raise GraphIntegrityError(f"Active self-loop edge {rid} after merge")

    def _merge_authority(self, entities: list[dict[str, Any]]) -> tuple[str | None, str | None]:
        """Return (max classification, required approval authority) for a tiered merge policy."""
        cls = self._max_cls(*entities)
        if cls is None:
            raise ClassificationError("Merge involves entities with missing/invalid classification")
        needs_owner = self.taxonomy.classification_rank(cls) >= self.taxonomy.classification_rank(
            "restricted"
        )
        return cls, "owner" if needs_owner else None

    def apply_approved_merge(
        self,
        proposal_id: str,
        *,
        approval_id: str,
        actor: ActorPrincipal,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Apply a merge that is covered by a persisted, hash-bound, single-use approval.

        Idempotent/resumable: a failed execution leaves the proposal `in_progress`; re-invoking with
        the same approval, actor and proposal resumes the same execution under the same locks.
        """
        now_dt = now or datetime.now(UTC)
        proposal = self.transport.read_json(self._merge_path(proposal_id))
        status = proposal.get("status")
        if status not in MERGEABLE_PROPOSAL_STATUSES | {"in_progress"}:
            raise EntityResolutionError(
                f"Merge proposal '{proposal_id}' cannot be applied (status: {status!r})"
            )

        surv_id = proposal["surviving_entity_id"]
        cand_ids = list(proposal["candidate_entity_ids"])
        entity_ids = [surv_id, *cand_ids]
        entities = []
        for eid in entity_ids:
            versions = self._load_entity_versions(eid)
            if not versions:
                raise EntityResolutionError(f"Merge entity not found: {eid}")
            entities.append(versions[-1])
        if len({e["entity_type"] for e in entities}) != 1:
            raise EntityResolutionError("Merge requires all entities to share one entity_type")

        # Content integrity: stored hash and recomputed hash must agree (tamper detection).
        payload_hash = merge_payload_hash(proposal)
        if proposal.get("payload_hash") not in (None, payload_hash):
            raise ApprovalError("Merge proposal payload was modified after approval binding")

        max_cls, required_authority = self._merge_authority(entities)
        principal = self.authz.authorize_write(
            actor,
            action=WRITE_ACTION,
            resource=self.entities_prefix,
            classification=max_cls,
            now=now_dt,
        )

        approval_path = f"{self.approvals_prefix}/{approval_id}.json"
        if not self.transport.exists(approval_path):
            raise ApprovalError(f"OWNER ACTION REQUIRED: approval {approval_id} not found")
        approval = self._approvals.verify_approval(
            self.transport.read_json(approval_path),
            required_scope="entity_merge",
            target_record_id=proposal_id,
            target_version=int(proposal["record_version"]),
            required_authority=required_authority,
            required_payload_hash=payload_hash,
            required_binding={
                "surviving_entity_id": surv_id,
                "candidate_entity_ids": sorted(cand_ids),
            },
            now=now_dt,
        )

        resuming = status == "in_progress"
        consumed_path = self._consumed_path(approval_id)
        if resuming:
            execution = proposal.get("execution") or {}
            if (
                execution.get("approval_id") != approval_id
                or execution.get("actor_id") != principal.agent_id
            ):
                raise ConcurrencyConflictError(
                    f"Merge {proposal_id} is in progress under a different approval/actor"
                )
            execution_id = execution["execution_id"]
        else:
            if self.transport.exists(consumed_path):
                raise ApprovalError(f"Approval {approval_id} has already been consumed (replay)")
            execution_id = f"MEXEC-{uuid.uuid4().hex[:12].upper()}"

        self._acquire_locks(entity_ids, execution_id, principal.agent_id, now_dt)

        if not resuming:
            if self.transport.exists(consumed_path):
                raise ApprovalError(f"Approval {approval_id} has already been consumed (replay)")
            self.transport.write_json(
                consumed_path,
                {
                    "approval_id": approval_id,
                    "proposal_id": proposal_id,
                    "execution_id": execution_id,
                    "actor_id": principal.agent_id,
                    "consumed_at": format_iso_utc(now_dt),
                },
            )
            proposal["status"] = "in_progress"
            proposal["payload_hash"] = payload_hash
            proposal["execution"] = {
                "execution_id": execution_id,
                "state": "in_progress",
                "actor_id": principal.agent_id,
                "approval_id": approval_id,
            }
            proposal["updated_at"] = format_iso_utc(now_dt)
            self.transport.write_json(self._merge_path(proposal_id), proposal)
            self._log_event(
                proposal_id,
                execution_id,
                "started",
                {
                    "approval_id": approval_id,
                    "payload_hash": payload_hash,
                    "snapshot": {
                        e["entity_id"]: {
                            "record_version": e["record_version"],
                            "status": e.get("status"),
                            "classification": e.get("classification"),
                        }
                        for e in entities
                    },
                },
                now_dt,
            )
        else:
            self._log_event(proposal_id, execution_id, "resumed", {}, now_dt)

        try:
            self._execute_merge_steps(proposal, execution_id, now_dt)
            self.verify_merge_integrity(proposal)
        except Exception as exc:
            with contextlib.suppress(Exception):  # logging must never mask the original failure
                self._log_event(
                    proposal_id,
                    execution_id,
                    "failed",
                    {"error": f"{type(exc).__name__}: {exc}"},
                    now_dt,
                )
            raise

        now_iso = format_iso_utc(now_dt)
        proposal["status"] = "applied"
        proposal["reviewer"] = approval["approved_by"]
        proposal["applied_at"] = now_iso
        proposal["updated_at"] = now_iso
        proposal["record_version"] = int(proposal["record_version"]) + 1
        proposal["execution"] = {**proposal["execution"], "state": "completed"}
        self._validator.validate_record(proposal, "merge-proposal")
        self.transport.write_json(self._merge_path(proposal_id), proposal)
        self._log_event(proposal_id, execution_id, "completed", {}, now_dt)
        self._release_locks(entity_ids, execution_id, now_dt)
        self._notify("graph_merge_applied")
        return proposal

    def _execute_merge_steps(
        self, proposal: dict[str, Any], execution_id: str, now_dt: datetime
    ) -> None:
        proposal_id = proposal["proposal_id"]
        surv_id = proposal["surviving_entity_id"]
        cand_ids = list(proposal["candidate_entity_ids"])
        cand_set = set(cand_ids)

        # Step 1: mark candidates merged (idempotent).
        for cid in cand_ids:
            cand = self._load_entity_versions(cid)[-1]
            if cand.get("status") == "merged" and cand.get("merged_into") == surv_id:
                continue
            self._update_entity(
                cid,
                {"status": "merged", "merged_into": surv_id},
                expected_version=int(cand["record_version"]),
                now=now_dt,
            )
            self._log_event(proposal_id, execution_id, "candidate_merged", {"entity_id": cid}, now_dt)

        # Step 2: update the survivor (aliases, redirects, strictest classification).
        surv = self._load_entity_versions(surv_id)[-1]
        aliases = set(surv.get("aliases", []))
        redirects = set(surv.get("redirect_from", []))
        records = [surv]
        for cid in cand_ids:
            cand = self._load_entity_versions(cid)[-1]
            aliases.add(cand["canonical_name"])
            aliases.update(cand.get("aliases", []))
            redirects.add(cid)
            records.append(cand)
        surv_updates = {
            "aliases": sorted(aliases),
            "redirect_from": sorted(redirects),
            "classification": self._max_cls(*records),
        }
        if any(surv.get(k) != v for k, v in surv_updates.items()):
            self._update_entity(
                surv_id, surv_updates, expected_version=int(surv["record_version"]), now=now_dt
            )
            self._log_event(proposal_id, execution_id, "survivor_updated", {}, now_dt)

        # Step 3: re-point active edges (self-loops of acyclic types are archived, not repointed).
        surv = self._load_entity_versions(surv_id)[-1]
        for rid in self._list_all_rel_ids():
            versions = self._load_rel_versions(rid)
            edge = versions[-1] if versions else None
            if edge is None or edge.get("status") != "active":
                continue
            if edge["source_entity_id"] not in cand_set and edge["target_entity_id"] not in cand_set:
                continue
            new_src = surv_id if edge["source_entity_id"] in cand_set else edge["source_entity_id"]
            new_tgt = surv_id if edge["target_entity_id"] in cand_set else edge["target_entity_id"]
            rule = self.taxonomy.relationship_rules.get(edge.get("relationship_type", ""))
            if new_src == new_tgt and rule is not None and not rule.cycles_allowed:
                self._update_relationship_version(rid, {"status": "archived"}, now=now_dt)
                action = "edge_archived_self_loop"
            else:
                self._update_relationship_version(
                    rid,
                    {
                        "source_entity_id": new_src,
                        "target_entity_id": new_tgt,
                        "classification": self._max_cls(edge, surv),
                    },
                    now=now_dt,
                )
                action = "edge_repointed"
            self._log_event(proposal_id, execution_id, action, {"relationship_id": rid}, now_dt)

    def record_conflict(
        self,
        conflict_id: str,
        target_id: str,
        competing_claim_ids: list[str],
        *,
        actor: ActorPrincipal,
        summary: str = "",
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Record a conflict and mark the target entity/relationship disputed."""
        principal = self.authz.authorize_write(
            actor, action=WRITE_ACTION, resource=self.conflicts_prefix, now=now
        )
        reader = self._principal_reader(principal)
        if not conflict_id.startswith("CNF-"):
            raise MemoryConflictError(
                f"Invalid conflict_id '{conflict_id}': must start with 'CNF-'"
            )
        unique_claims = sorted(set(competing_claim_ids))
        if len(unique_claims) < 2:
            raise MemoryConflictError("A conflict requires at least 2 distinct competing_claim_ids")

        target_ent: dict[str, Any] | None = None
        if target_id.startswith("ENT-"):
            target_ent = self._get_entity(reader, target_id, follow_redirects=False)
        elif target_id.startswith("REL-"):
            rel_versions = self._load_rel_versions(target_id)
            if not rel_versions or not self._edge_visible(reader, rel_versions[-1]):
                raise FileNotFoundError(f"Relationship '{target_id}' not found or not accessible")

        now_iso = format_iso_utc(now or datetime.now(UTC))
        conflict = {
            "conflict_id": conflict_id,
            "target_id": target_id,
            "competing_claim_ids": unique_claims,
            "summary": summary,
            "status": "open",
            "detected_at": now_iso,
            "resolved_at": None,
        }
        def _write_conflict() -> dict[str, Any]:
            self.transport.write_json(self._conflict_path(conflict_id), conflict)
            if target_ent is not None and target_ent.get("status") != "disputed":
                self._update_entity(
                    target_id,
                    {"status": "disputed"},
                    expected_version=int(target_ent["record_version"]),
                    now=now,
                )
            elif target_id.startswith("REL-"):
                self._update_relationship_version(target_id, {"status": "disputed"}, now=now)
            return conflict

        return self._run_locked(
            actor_id=principal.agent_id,
            operation="record_conflict",
            resource_type="conflict_record",
            resource_id=conflict_id,
            classification="internal",
            fn=_write_conflict,
            compensate=False,
        )

    # --- 6-Stage Entity Resolution ---

    def resolve_entity(
        self,
        name_or_alias: str,
        *,
        entity_type: str | None = None,
        scope: str | None = None,
        attributes: dict[str, Any] | None = None,
        caller: Any = None,
    ) -> ResolutionResult:
        """Resolve an entity through 6 governed stages without auto-merging fuzzy hits."""
        query = name_or_alias.strip()
        q_norm = query.lower()
        review_floor = self.taxonomy.resolution_thresholds.get("review_candidate_floor", 0.60)
        high_floor = self.taxonomy.resolution_thresholds.get("high_confidence_candidate", 0.85)

        reader = self.authz.reader(caller)
        visible_entities: list[dict[str, Any]] = []
        for eid in self._list_all_entity_ids():
            versions = self._load_entity_versions(eid)
            ent = self._select_bitemporal_version(versions)
            if ent is None or ent.get("status") == "merged":
                continue
            if not self._version_visible(reader, ent, versions):
                continue
            if entity_type and ent.get("entity_type") != entity_type:
                continue
            if scope and ent.get("attributes", {}).get("scope") != scope:
                continue
            visible_entities.append(ent)

        # Stage 1: Exact canonical ID
        for ent in visible_entities:
            if ent["entity_id"] == query:
                cand = ResolutionCandidate(
                    entity_id=ent["entity_id"],
                    canonical_name=ent["canonical_name"],
                    entity_type=ent["entity_type"],
                    stage="exact_id",
                    confidence=1.0,
                    reason="Exact canonical ID match",
                    exact_match=True,
                )
                return ResolutionResult(
                    status="resolved",
                    resolved_entity_id=ent["entity_id"],
                    candidates=(cand,),
                )

        # Stage 2: Exact normalized alias/name within entity type
        exact_name_hits: list[ResolutionCandidate] = []
        for ent in visible_entities:
            names = [ent["canonical_name"], *ent.get("aliases", [])]
            if any(n.strip().lower() == q_norm for n in names):
                exact_name_hits.append(
                    ResolutionCandidate(
                        entity_id=ent["entity_id"],
                        canonical_name=ent["canonical_name"],
                        entity_type=ent["entity_type"],
                        stage="exact_alias_or_name",
                        confidence=1.0,
                        reason="Exact normalized canonical name or alias match",
                        exact_match=True,
                    )
                )
        if len(exact_name_hits) == 1:
            return ResolutionResult(
                status="resolved",
                resolved_entity_id=exact_name_hits[0].entity_id,
                candidates=tuple(exact_name_hits),
            )
        if len(exact_name_hits) > 1:
            return ResolutionResult(
                status="ambiguous",
                resolved_entity_id=None,
                candidates=tuple(exact_name_hits),
            )

        # Stage 3: Deterministic attributes
        if attributes:
            attr_hits: list[ResolutionCandidate] = []
            for ent in visible_entities:
                ent_attrs = ent.get("attributes", {})
                if all(ent_attrs.get(k) == v for k, v in attributes.items()):
                    attr_hits.append(
                        ResolutionCandidate(
                            entity_id=ent["entity_id"],
                            canonical_name=ent["canonical_name"],
                            entity_type=ent["entity_type"],
                            stage="deterministic_attributes",
                            confidence=0.95,
                            reason="Matched deterministic attribute keys",
                            exact_match=True,
                        )
                    )
            if len(attr_hits) == 1:
                return ResolutionResult(
                    status="resolved",
                    resolved_entity_id=attr_hits[0].entity_id,
                    candidates=tuple(attr_hits),
                )
            if len(attr_hits) > 1:
                return ResolutionResult(
                    status="ambiguous",
                    resolved_entity_id=None,
                    candidates=tuple(attr_hits),
                )

        # Stage 4-5: Similarity candidate generation (NEVER auto-resolved)
        candidates: list[ResolutionCandidate] = []
        for ent in visible_entities:
            names = [ent["canonical_name"], *ent.get("aliases", [])]
            best = max(SequenceMatcher(None, q_norm, n.strip().lower()).ratio() for n in names)
            if best >= review_floor:
                reason = (
                    "High-confidence similarity candidate (requires review)"
                    if best >= high_floor
                    else "Low-confidence similarity candidate (requires review)"
                )
                candidates.append(
                    ResolutionCandidate(
                        entity_id=ent["entity_id"],
                        canonical_name=ent["canonical_name"],
                        entity_type=ent["entity_type"],
                        stage="similarity_candidate",
                        confidence=round(best, 3),
                        reason=reason,
                        exact_match=False,
                    )
                )
        candidates.sort(key=lambda c: c.confidence, reverse=True)
        if candidates:
            return ResolutionResult(
                status="ambiguous",
                resolved_entity_id=None,
                candidates=tuple(candidates),
            )
        return ResolutionResult(status="unresolved", resolved_entity_id=None, candidates=())

    # --- Permission-Filtered Bounded Traversal ---

    def get_relationships(
        self,
        entity_id: str,
        *,
        relationship_types: list[str] | None = None,
        direction: str = "both",
        depth: int = 1,
        as_of: str | datetime | None = None,
        valid_at: str | datetime | None = None,
        caller: Any = None,
        include_review_items: bool = False,
        max_results: int = 50,
    ) -> GraphTraversalResult:
        """Bounded graph traversal enforcing permissions at EVERY hop.

        Restricted nodes and edges are silently omitted so traversal never leaks
        their existence, IDs, names, or counts.
        """
        if depth < 0 or depth > 3:
            raise ValueError("Traversal depth must be between 0 and 3")

        reader = self.authz.reader(caller)
        # Root entity check: unreadable roots are indistinguishable from missing ones.
        root = self._get_entity(reader, entity_id, valid_at=valid_at, known_at=as_of)
        allowed_types = set(relationship_types) if relationship_types else None

        visited_nodes: dict[str, dict[str, Any]] = {root["entity_id"]: root}
        collected_edges: dict[str, dict[str, Any]] = {}
        frontier: deque[tuple[str, int]] = deque([(root["entity_id"], 0)])
        truncated = False

        # Preload visible active edges for the requested temporal snapshot.
        all_edges: list[dict[str, Any]] = []
        for rid in self._list_all_rel_ids():
            edge = self._select_bitemporal_version(
                self._load_rel_versions(rid), valid_at=valid_at, known_at=as_of
            )
            if edge is None:
                continue
            if not self._edge_visible(reader, edge):
                continue
            if not include_review_items and (
                edge.get("status") in DEFAULT_EXCLUDED_STATUSES
                or edge.get("validation_status") in DEFAULT_EXCLUDED_VALIDATION
            ):
                continue
            if allowed_types and edge.get("relationship_type") not in allowed_types:
                continue
            all_edges.append(edge)

        while frontier:
            curr_id, curr_depth = frontier.popleft()
            if curr_depth >= depth:
                continue
            for edge in all_edges:
                src = edge["source_entity_id"]
                tgt = edge["target_entity_id"]
                is_sym = edge.get("directionality") == "symmetric"
                neighbor_id: str | None = None
                if direction in {"out", "both"} and src == curr_id:
                    neighbor_id = tgt
                elif direction in {"in", "both"} and tgt == curr_id:
                    neighbor_id = src
                elif is_sym and src == curr_id:
                    neighbor_id = tgt
                elif is_sym and tgt == curr_id:
                    neighbor_id = src

                if neighbor_id is None:
                    continue

                # Per-hop node authorization: never disclose restricted node existence/counts.
                try:
                    neighbor = self._get_entity(
                        reader,
                        neighbor_id,
                        valid_at=valid_at,
                        known_at=as_of,
                    )
                except FileNotFoundError:
                    continue

                if not include_review_items and (
                    neighbor.get("status") in DEFAULT_EXCLUDED_STATUSES
                    or neighbor.get("validation_status") in DEFAULT_EXCLUDED_VALIDATION
                ):
                    continue

                if len(collected_edges) >= max_results:
                    truncated = True
                    break

                collected_edges[edge["relationship_id"]] = edge
                if neighbor["entity_id"] not in visited_nodes:
                    visited_nodes[neighbor["entity_id"]] = neighbor
                    frontier.append((neighbor["entity_id"], curr_depth + 1))

        return GraphTraversalResult(
            root_entity_id=root["entity_id"],
            nodes=tuple(visited_nodes.values()),
            edges=tuple(collected_edges.values()),
            depth=depth,
            truncated=truncated,
        )
