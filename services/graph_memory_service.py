"""MEM-03: Canonical entity, typed relationship, bitemporal history, and graph retrieval service."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from difflib import SequenceMatcher
from typing import Any

from core.exceptions import (
    ConcurrencyConflictError,
    EntityResolutionError,
    GraphIntegrityError,
    MemoryConflictError,
    PermissionDeniedError,
)
from integrations.google_drive.transport import DriveTransport
from services.memory_taxonomy import (
    MemoryTaxonomy,
    format_iso_utc,
    intervals_overlap,
    is_in_half_open_interval,
    parse_iso_datetime,
    validate_interval,
)
from services.validation_service import ValidationService

GRAPH_ENTITIES_PREFIX = "02 - Shared Business Knowledge/Knowledge Graph/Entities"
GRAPH_RELATIONSHIPS_PREFIX = "02 - Shared Business Knowledge/Knowledge Graph/Relationships"
GRAPH_MERGES_PREFIX = "02 - Shared Business Knowledge/Knowledge Graph/Merge Proposals"
GRAPH_CONFLICTS_PREFIX = "02 - Shared Business Knowledge/Knowledge Graph/Conflicts"

DEFAULT_EXCLUDED_STATUSES = frozenset({"disputed", "superseded", "archived", "merged"})
DEFAULT_EXCLUDED_VALIDATION = frozenset({"expired", "disputed", "unverified", "rejected"})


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


class GraphMemoryService:
    """Versioned, append-only entity/relationship store with bitemporal semantics.

    Storage layout (one JSON document per version keeps history immutable & auditable):
    - `<entities_prefix>/<entity_id>/v<N>.json`
    - `<relationships_prefix>/<relationship_id>/v<N>.json`
    - `<merges_prefix>/<proposal_id>.json`
    - `<conflicts_prefix>/<conflict_id>.json`
    """

    def __init__(
        self,
        transport: DriveTransport,
        *,
        taxonomy: MemoryTaxonomy | None = None,
        validator: ValidationService | None = None,
        entities_prefix: str = GRAPH_ENTITIES_PREFIX,
        relationships_prefix: str = GRAPH_RELATIONSHIPS_PREFIX,
        merges_prefix: str = GRAPH_MERGES_PREFIX,
        conflicts_prefix: str = GRAPH_CONFLICTS_PREFIX,
        agent_clearances: dict[str, str] | None = None,
    ) -> None:
        self.transport = transport
        self.taxonomy = taxonomy or MemoryTaxonomy.from_yaml()
        self._validator = validator or ValidationService()
        self.entities_prefix = entities_prefix.strip("/")
        self.relationships_prefix = relationships_prefix.strip("/")
        self.merges_prefix = merges_prefix.strip("/")
        self.conflicts_prefix = conflicts_prefix.strip("/")
        self._agent_clearances = agent_clearances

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

    # --- Entity CRUD (append-only bitemporal history) ---

    def create_entity(
        self,
        entity: dict[str, Any],
        *,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Validate and persist a new canonical entity (version 1)."""
        etype = entity.get("entity_type")
        if etype not in self.taxonomy.entity_types:
            raise GraphIntegrityError(f"Unknown or unapproved entity_type: {etype!r}")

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

        self.transport.write_json(self._entity_version_path(eid, record["record_version"]), record)
        return record

    def update_entity(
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
        # Ensure closed_prev recorded_to is strictly after recorded_from.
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

        # Rename preserves canonical ID and adds former canonical_name to aliases.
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
        return new_rec

    def get_entity(
        self,
        entity_id: str,
        *,
        agent_id: str | None = None,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
        follow_redirects: bool = True,
    ) -> dict[str, Any]:
        """Retrieve a single entity version, enforcing access classification permissions."""
        versions = self._load_entity_versions(entity_id)
        selected = self._select_bitemporal_version(versions, valid_at=valid_at, known_at=known_at)
        if selected is None:
            raise FileNotFoundError(f"Entity '{entity_id}' not found for requested temporal scope")

        if not self.taxonomy.can_agent_read(
            agent_id, selected.get("classification", "internal"), self._agent_clearances
        ):
            raise PermissionDeniedError(f"Agent '{agent_id}' cannot access entity '{entity_id}'")

        if follow_redirects and selected.get("status") == "merged" and selected.get("merged_into"):
            return self.get_entity(
                selected["merged_into"],
                agent_id=agent_id,
                valid_at=valid_at,
                known_at=known_at,
                follow_redirects=True,
            )
        return selected

    def get_history(
        self,
        record_id: str,
        *,
        valid_at: str | datetime | None = None,
        known_at: str | datetime | None = None,
        agent_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return version history for an ENT-* or REL-* record filtered by permissions."""
        if record_id.startswith("ENT-"):
            versions = self._load_entity_versions(record_id)
        elif record_id.startswith("REL-"):
            versions = self._load_rel_versions(record_id)
        else:
            return []

        if valid_at is not None or known_at is not None:
            selected = self._select_bitemporal_version(
                versions, valid_at=valid_at, known_at=known_at
            )
            versions = [selected] if selected is not None else []

        return [
            v
            for v in versions
            if self.taxonomy.can_agent_read(
                agent_id, v.get("classification", "internal"), self._agent_clearances
            )
        ]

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
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Validate and persist a typed relationship edge (version 1)."""
        rel_id = relationship.get("relationship_id", "")
        if self._load_rel_versions(rel_id):
            raise ConcurrencyConflictError(f"Duplicate relationship_id: {rel_id}")

        rel_type = relationship.get("relationship_type", "")
        rule = self.taxonomy.relationship_rules.get(rel_type)
        if rule is None:
            raise GraphIntegrityError(f"Unknown relationship_type: {rel_type!r}")

        src_id = relationship.get("source_entity_id", "")
        tgt_id = relationship.get("target_entity_id", "")
        src_versions = self._load_entity_versions(src_id)
        tgt_versions = self._load_entity_versions(tgt_id)
        if not src_versions:
            raise GraphIntegrityError(f"Dangling edge source entity not found: {src_id}")
        if not tgt_versions:
            raise GraphIntegrityError(f"Dangling edge target entity not found: {tgt_id}")

        src = src_versions[-1]
        tgt = tgt_versions[-1]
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

        # Inherit the most restrictive classification across endpoints and edge.
        record["classification"] = self.taxonomy.most_restrictive(
            [
                src.get("classification", "internal"),
                tgt.get("classification", "internal"),
                record.get("classification", "internal"),
            ]
        )

        validate_interval(record["valid_from"], record["valid_to"], label="valid_time")
        validate_interval(record["recorded_from"], record["recorded_to"], label="recorded_time")
        self._validator.validate_record(record, "relationship")

        # Cycle check for active edges where cycles are forbidden.
        if (
            not rule.cycles_allowed
            and record.get("status") == "active"
            and (src_id == tgt_id or self._has_path(tgt_id, src_id, rel_type))
        ):
            raise GraphIntegrityError(
                f"Cycle prohibited for relationship '{rel_type}': {src_id} -> {tgt_id}"
            )

        # Cardinality and temporal overlap check for active edges.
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
        return new_rec

    # --- 6-Stage Entity Resolution ---

    def resolve_entity(
        self,
        name_or_alias: str,
        *,
        entity_type: str | None = None,
        scope: str | None = None,
        attributes: dict[str, Any] | None = None,
        agent_id: str | None = None,
    ) -> ResolutionResult:
        """Resolve an entity through 6 governed stages without auto-merging fuzzy hits."""
        query = name_or_alias.strip()
        q_norm = query.lower()
        review_floor = self.taxonomy.resolution_thresholds.get("review_candidate_floor", 0.60)
        high_floor = self.taxonomy.resolution_thresholds.get("high_confidence_candidate", 0.85)

        visible_entities: list[dict[str, Any]] = []
        for eid in self._list_all_entity_ids():
            ent = self._select_bitemporal_version(self._load_entity_versions(eid))
            if ent is None or ent.get("status") == "merged":
                continue
            if not self.taxonomy.can_agent_read(
                agent_id, ent.get("classification", "internal"), self._agent_clearances
            ):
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

    # --- Supersession, Merge Proposals, and Conflicts ---

    def supersede_entity(
        self,
        old_entity_id: str,
        new_entity_id: str,
        *,
        relationship_id: str,
        created_by: str = "agent-chief-of-staff",
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Mark old entity as superseded and create an explicit supersedes relationship."""
        now_dt = now or datetime.now(UTC)
        old = self.get_entity(old_entity_id, follow_redirects=False)
        self.get_entity(new_entity_id, follow_redirects=False)
        self.update_entity(
            old_entity_id,
            {"status": "superseded"},
            expected_version=int(old["record_version"]),
            now=now_dt,
        )
        return self.create_relationship(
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
                "created_by": created_by,
                "classification": old.get("classification", "internal"),
            },
            now=now_dt,
        )

    def propose_merge(
        self,
        proposal_id: str,
        surviving_entity_id: str,
        candidate_entity_ids: list[str],
        *,
        rationale: str,
        evidence_refs: list[str],
        confidence: float,
        proposed_by: str = "agent-chief-of-staff",
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Create a governed merge proposal without modifying either entity."""
        if surviving_entity_id in candidate_entity_ids:
            raise EntityResolutionError("surviving_entity_id cannot also be in candidate_entity_ids")
        self.get_entity(surviving_entity_id, follow_redirects=False)
        for cid in candidate_entity_ids:
            self.get_entity(cid, follow_redirects=False)

        affected_rels: list[str] = []
        cand_set = set(candidate_entity_ids)
        for rid in self._list_all_rel_ids():
            edge = self._select_bitemporal_version(self._load_rel_versions(rid))
            if edge is None:
                continue
            if edge["source_entity_id"] in cand_set or edge["target_entity_id"] in cand_set:
                affected_rels.append(rid)

        now_iso = format_iso_utc(now or datetime.now(UTC))
        proposal = {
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
            "proposed_by": proposed_by,
            "created_at": now_iso,
            "updated_at": now_iso,
            "applied_at": None,
            "schema_version": "1.0.0",
            "record_version": 1,
        }
        self._validator.validate_record(proposal, "merge-proposal")
        self.transport.write_json(self._merge_path(proposal_id), proposal)
        return proposal

    def apply_approved_merge(
        self,
        proposal_id: str,
        *,
        reviewer: str,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Apply an approved merge: retain surviving ID, add aliases/redirects, re-point edges."""
        proposal = self.transport.read_json(self._merge_path(proposal_id))
        if proposal.get("status") != "approved":
            raise EntityResolutionError(
                f"Merge proposal '{proposal_id}' must be 'approved' before applying "
                f"(current status: {proposal.get('status')!r})"
            )
        if reviewer not in {"owner", "agent-chief-of-staff"}:
            raise PermissionDeniedError(
                f"Reviewer '{reviewer}' is not authorized to apply entity merges"
            )

        now_dt = now or datetime.now(UTC)
        surv_id = proposal["surviving_entity_id"]
        cand_ids = proposal["candidate_entity_ids"]
        surv = self.get_entity(surv_id, follow_redirects=False)

        merged_aliases = set(surv.get("aliases", []))
        redirects = set(surv.get("redirect_from", []))
        classifications = [surv.get("classification", "internal")]

        for cid in cand_ids:
            cand = self.get_entity(cid, follow_redirects=False)
            merged_aliases.add(cand["canonical_name"])
            merged_aliases.update(cand.get("aliases", []))
            redirects.add(cid)
            classifications.append(cand.get("classification", "internal"))
            self.update_entity(
                cid,
                {"status": "merged", "merged_into": surv_id},
                expected_version=int(cand["record_version"]),
                now=now_dt,
            )

        self.update_entity(
            surv_id,
            {
                "aliases": sorted(merged_aliases),
                "redirect_from": sorted(redirects),
                "classification": self.taxonomy.most_restrictive(classifications),
            },
            expected_version=int(surv["record_version"]),
            now=now_dt,
        )

        # Re-point relationships additively (old edge versions preserved in recorded history).
        cand_set = set(cand_ids)
        for rid in self._list_all_rel_ids():
            edge = self._select_bitemporal_version(self._load_rel_versions(rid))
            if edge is None or edge.get("status") != "active":
                continue
            new_src = surv_id if edge["source_entity_id"] in cand_set else edge["source_entity_id"]
            new_tgt = surv_id if edge["target_entity_id"] in cand_set else edge["target_entity_id"]
            if new_src != edge["source_entity_id"] or new_tgt != edge["target_entity_id"]:
                self._update_relationship_version(
                    rid,
                    {"source_entity_id": new_src, "target_entity_id": new_tgt},
                    now=now_dt,
                )

        now_iso = format_iso_utc(now_dt)
        proposal["status"] = "applied"
        proposal["reviewer"] = reviewer
        proposal["applied_at"] = now_iso
        proposal["updated_at"] = now_iso
        proposal["record_version"] = int(proposal["record_version"]) + 1
        self._validator.validate_record(proposal, "merge-proposal")
        self.transport.write_json(self._merge_path(proposal_id), proposal)
        return proposal

    def record_conflict(
        self,
        conflict_id: str,
        target_id: str,
        competing_claim_ids: list[str],
        *,
        summary: str = "",
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Record a conflict and mark the target entity/relationship disputed."""
        if not conflict_id.startswith("CNF-"):
            raise MemoryConflictError(
                f"Invalid conflict_id '{conflict_id}': must start with 'CNF-'"
            )
        unique_claims = sorted(set(competing_claim_ids))
        if len(unique_claims) < 2:
            raise MemoryConflictError(
                "A conflict requires at least 2 distinct competing_claim_ids"
            )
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
        self.transport.write_json(self._conflict_path(conflict_id), conflict)
        if target_id.startswith("ENT-"):
            ent = self.get_entity(target_id, follow_redirects=False)
            if ent.get("status") != "disputed":
                self.update_entity(
                    target_id,
                    {"status": "disputed"},
                    expected_version=int(ent["record_version"]),
                    now=now,
                )
        elif target_id.startswith("REL-"):
            self._update_relationship_version(target_id, {"status": "disputed"}, now=now)
        return conflict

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
        agent_id: str | None = None,
        include_review_items: bool = False,
        max_results: int = 50,
    ) -> GraphTraversalResult:
        """Bounded graph traversal enforcing permissions at EVERY hop.

        Restricted nodes and edges are silently omitted so traversal never leaks
        their existence, IDs, names, or counts.
        """
        if depth < 0 or depth > 3:
            raise ValueError("Traversal depth must be between 0 and 3")

        # Root entity check: deny silently or raise if unauthorized.
        root = self.get_entity(entity_id, agent_id=agent_id, valid_at=valid_at, known_at=as_of)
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
            if not self.taxonomy.can_agent_read(
                agent_id, edge.get("classification", "internal"), self._agent_clearances
            ):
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
                    neighbor = self.get_entity(
                        neighbor_id,
                        agent_id=agent_id,
                        valid_at=valid_at,
                        known_at=as_of,
                    )
                except (PermissionDeniedError, FileNotFoundError):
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
