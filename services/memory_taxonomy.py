"""Shared taxonomy loader, access classification rules, and bitemporal helpers for MEM-02/03."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from core.config import REPO_ROOT
from core.exceptions import ClassificationError, TemporalValidationError
from core.identity import Reader

DEFAULT_TAXONOMY_PATH = REPO_ROOT / "schemas" / "memory-taxonomy.yaml"

# Default max access classification readable per agent role.
AGENT_MAX_CLASSIFICATION: dict[str, str] = {
    "owner": "owner_only",
    "agent-chief-of-staff": "restricted",
    "agent-customer-intelligence": "internal",
    "agent-product-innovation": "internal",
    "agent-seo-marketplace": "internal",
    "agent-aeo-brand-authority": "internal",
    "agent-faceless-marketing": "internal",
    "agent-product-director": "internal",
    "agent-opportunity-intelligence": "internal",
    "agent-instructional-intelligence": "internal",
    "agent-product-architect": "internal",
    "agent-seo-aeo-listing-optimizer": "internal",
    "agent-performance-analyst": "internal",
    "agent-independent-qa": "internal",
    "agent-development": "internal",
    "agent-content-distribution": "internal",
    "skill-educational-quality-assurance": "internal",
}

DEFAULT_CLASSIFICATIONS: tuple[str, ...] = ("public", "internal", "restricted", "owner_only")


# Set on a record that a failed transaction created but could not delete.
ORPHAN_MARKER = "rolled_back_orphan"

def canonical_fingerprint(payload: Any) -> str:
    """Compute a deterministic SHA-256 hex digest for JSON-serializable content."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode(
        "utf-8"
    )
    return hashlib.sha256(encoded).hexdigest()


def slugify_id(value: str, *, max_len: int = 40) -> str:
    """Convert text into an uppercase ASCII identifier fragment."""
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", value.strip().upper()).strip("-")
    if not cleaned:
        cleaned = hashlib.sha256(value.encode("utf-8")).hexdigest()[:8].upper()
    return cleaned[:max_len].strip("-")


def parse_iso_datetime(value: str | datetime) -> datetime:
    """Parse an ISO 8601 date or datetime string into a timezone-aware UTC datetime."""
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise TemporalValidationError(f"Invalid ISO timestamp: {value!r}") from exc
    return dt.astimezone(UTC) if dt.tzinfo else dt.replace(tzinfo=UTC)


def validate_interval(
    start: str | None,
    end: str | None,
    *,
    label: str = "interval",
) -> None:
    """Validate a half-open [start, end) interval; reject end <= start."""
    if start is None and end is None:
        return
    if start is not None and end is not None:
        dt_start = parse_iso_datetime(start)
        dt_end = parse_iso_datetime(end)
        if dt_end <= dt_start:
            raise TemporalValidationError(
                f"Invalid {label}: end ({end}) must be strictly after start ({start})"
            )
    elif start is not None:
        parse_iso_datetime(start)
    elif end is not None:
        parse_iso_datetime(end)


def is_in_half_open_interval(
    instant: datetime,
    start: str | None,
    end: str | None,
) -> bool:
    """Return True if instant falls within half-open interval [start, end)."""
    if start is not None and instant < parse_iso_datetime(start):
        return False
    return not (end is not None and instant >= parse_iso_datetime(end))


def intervals_overlap(
    start_a: str | None,
    end_a: str | None,
    start_b: str | None,
    end_b: str | None,
) -> bool:
    """Return True if two half-open intervals [a0, a1) and [b0, b1) overlap."""
    a0 = parse_iso_datetime(start_a) if start_a is not None else None
    a1 = parse_iso_datetime(end_a) if end_a is not None else None
    b0 = parse_iso_datetime(start_b) if start_b is not None else None
    b1 = parse_iso_datetime(end_b) if end_b is not None else None

    if a1 is not None and b0 is not None and a1 <= b0:
        return False
    return not (b1 is not None and a0 is not None and b1 <= a0)


@dataclass(frozen=True)
class RelationshipRule:
    """Controlled definition of a relationship type."""

    name: str
    allowed_sources: frozenset[str]
    allowed_targets: frozenset[str]
    directionality: str
    inverse_label: str
    cardinality: str
    cycles_allowed: bool

    def allows_endpoints(self, source_type: str, target_type: str) -> bool:
        src_ok = "*" in self.allowed_sources or source_type in self.allowed_sources
        tgt_ok = "*" in self.allowed_targets or target_type in self.allowed_targets
        return src_ok and tgt_ok


@dataclass(frozen=True)
class MemoryTaxonomy:
    """Loaded controlled vocabulary for wiki page types, entities, and relationships."""

    schema_version: str
    access_classifications: tuple[str, ...]
    wiki_page_types: dict[str, dict[str, str]]
    entity_types: frozenset[str]
    relationship_rules: dict[str, RelationshipRule]
    resolution_thresholds: dict[str, float]
    layer_defaults: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_yaml(cls, path: Path = DEFAULT_TAXONOMY_PATH) -> MemoryTaxonomy:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise TypeError(f"Invalid memory taxonomy at {path}")
        classifications = tuple(raw.get("access_classifications", DEFAULT_CLASSIFICATIONS))
        page_types = dict(raw.get("wiki_page_types", {}))
        entity_types = frozenset(raw.get("entity_types", []))
        rules: dict[str, RelationshipRule] = {}
        for rel_name, cfg in raw.get("relationship_types", {}).items():
            rules[rel_name] = RelationshipRule(
                name=rel_name,
                allowed_sources=frozenset(cfg.get("allowed_sources", [])),
                allowed_targets=frozenset(cfg.get("allowed_targets", [])),
                directionality=cfg.get("directionality", "directed"),
                inverse_label=cfg.get("inverse_label", rel_name),
                cardinality=cfg.get("cardinality", "many_to_many"),
                cycles_allowed=bool(cfg.get("cycles_allowed", False)),
            )
        thresholds = {
            k: float(v) for k, v in raw.get("resolution_thresholds", {}).items()
        }
        return cls(
            schema_version=str(raw.get("schema_version", "1.0.0")),
            access_classifications=classifications,
            wiki_page_types=page_types,
            entity_types=entity_types,
            relationship_rules=rules,
            resolution_thresholds=thresholds,
            layer_defaults=dict(raw.get("layer_default_classification", {})),
        )

    def classification_rank(self, classification: str) -> int:
        if classification not in self.access_classifications:
            raise ValueError(f"Unknown access classification: {classification!r}")
        return self.access_classifications.index(classification)

    def most_restrictive(self, classifications: list[str] | tuple[str, ...]) -> str:
        """Derived records inherit the most restrictive applicable source classification."""
        if not classifications:
            return "internal"
        return max(classifications, key=self.classification_rank)

    def normalize_classification(self, value: Any) -> str:
        """Return a valid classification or raise (fail closed on missing/invalid)."""
        if not isinstance(value, str) or value not in self.access_classifications:
            raise ClassificationError(f"Missing or invalid classification: {value!r}")
        return value

    def reader_clearance(
        self,
        reader: Reader,
        clearances: dict[str, str] | None = None,
    ) -> str | None:
        """Maximum readable classification for a reader; None means deny-all.

        Unauthenticated (string) callers are capped at `internal`.
        """
        if reader.agent_id is None:
            return None
        table = clearances or AGENT_MAX_CLASSIFICATION
        max_cls = table.get(reader.agent_id)
        if max_cls is None:
            return None
        if not reader.authenticated:
            cap = "internal"
            if self.classification_rank(max_cls) > self.classification_rank(cap):
                return cap
        return max_cls

    def can_read(
        self,
        reader: Reader,
        classification: Any,
        clearances: dict[str, str] | None = None,
    ) -> bool:
        """Fail-closed classification check: missing/invalid classification denies."""
        try:
            cls = self.normalize_classification(classification)
        except ClassificationError:
            return False
        clearance = self.reader_clearance(reader, clearances)
        if clearance is None:
            return False
        return self.classification_rank(cls) <= self.classification_rank(clearance)

    def layer_default_classification(self, layer: str) -> str | None:
        """Default classification for a memory layer; None means fail closed."""
        return self.layer_defaults.get(layer)


INFERRED_DERIVATIONS = frozenset({"inferred", "model_generated"})
AUTHORITATIVE_STATUSES = frozenset({"validated", "authoritative"})


def provenance_errors(entries: Any) -> list[str]:
    """Shared provenance contract check across wiki, graph and retrieval records."""
    if not isinstance(entries, list) or not entries:
        return ["provenance must contain at least one entry"]
    errors: list[str] = []
    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"provenance[{idx}] must be an object")
            continue
        if not entry.get("source_record_id"):
            errors.append(f"provenance[{idx}] missing source_record_id")
        if not entry.get("drive_locator"):
            errors.append(f"provenance[{idx}] missing drive_locator")
        if (
            entry.get("derivation_type") in INFERRED_DERIVATIONS
            and entry.get("validation_status") in AUTHORITATIVE_STATUSES
            and not entry.get("reviewer")
        ):
            errors.append(f"provenance[{idx}] inferred claim cannot be authoritative without reviewer")
    return errors
