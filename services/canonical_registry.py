"""Shared canonical ID and cross-agent reference resolution service (MEM-08)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from core.config import REPO_ROOT

DEFAULT_TAXONOMY_PATH = REPO_ROOT / "schemas" / "memory-taxonomy.yaml"


@dataclass(frozen=True)
class CanonicalRefStatus:
    """Permission-safe resolution status of a canonical ID across memory layers."""

    record_id: str
    valid_format: bool
    prefix: str
    found: bool
    canonical_id: str
    status: str = ""
    layer: str = ""
    redirected_to: str | None = None
    warning_code: str = ""  # "", "INVALID_FORMAT", "NOT_FOUND_OR_UNAUTHORIZED", "MERGED_ENTITY_REDIRECT", "SUPERSEDED_INSTRUCTION", "DISPUTED_CLAIM"


class CanonicalRegistry:
    """Validates canonical ID formats and resolves cross-agent references safely."""

    def __init__(self, prefix_specs: dict[str, dict[str, str]]) -> None:
        self._specs = prefix_specs
        self._compiled = {
            prefix: re.compile(spec["pattern"]) for prefix, spec in prefix_specs.items()
        }

    @classmethod
    def from_yaml(cls, path: Path = DEFAULT_TAXONOMY_PATH) -> CanonicalRegistry:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        specs = raw.get("canonical_id_prefixes", {})
        return cls(specs)

    def prefix_of(self, record_id: str) -> str:
        return record_id.split("-", 1)[0] if "-" in record_id else ""

    def validate_format(self, record_id: str) -> bool:
        prefix = self.prefix_of(record_id)
        pat = self._compiled.get(prefix)
        if pat is None:
            return False
        return bool(pat.fullmatch(record_id))

    def expected_layer(self, record_id: str) -> str | None:
        spec = self._specs.get(self.prefix_of(record_id))
        return spec["layer"] if spec else None

    def resolve_ref(
        self,
        record_id: str,
        *,
        memory_service: Any,
        caller: Any = None,
    ) -> CanonicalRefStatus:
        """Resolve a canonical reference without leaking existence of unauthorized records."""
        prefix = self.prefix_of(record_id)
        if not self.validate_format(record_id):
            return CanonicalRefStatus(
                record_id=record_id,
                valid_format=False,
                prefix=prefix,
                found=False,
                canonical_id=record_id,
                warning_code="INVALID_FORMAT",
            )

        reader = memory_service.authz.reader(caller)
        layer = self.expected_layer(record_id) or ""

        # Graph entity lookup with transparent merged_into redirect following
        if prefix == "ENT":
            versions = memory_service.graph._load_entity_versions(record_id)
            if not versions:
                return CanonicalRefStatus(
                    record_id=record_id,
                    valid_format=True,
                    prefix=prefix,
                    found=False,
                    canonical_id=record_id,
                    layer=layer,
                    warning_code="NOT_FOUND_OR_UNAUTHORIZED",
                )
            latest = versions[-1]
            cls = latest.get("classification")
            visible = memory_service.authz.can_read_path(reader, f"{layer}/{record_id}.json")
            if not visible or not cls or not memory_service.authz.can_read(reader, cls):
                return CanonicalRefStatus(
                    record_id=record_id,
                    valid_format=True,
                    prefix=prefix,
                    found=False,
                    canonical_id=record_id,
                    layer=layer,
                    warning_code="NOT_FOUND_OR_UNAUTHORIZED",
                )
            status = str(latest.get("status", "active"))
            merged_into = latest.get("merged_into")
            if status == "merged" and merged_into:
                return CanonicalRefStatus(
                    record_id=record_id,
                    valid_format=True,
                    prefix=prefix,
                    found=True,
                    canonical_id=str(merged_into),
                    status=status,
                    layer=layer,
                    redirected_to=str(merged_into),
                    warning_code="MERGED_ENTITY_REDIRECT",
                )
            warning = (
                "SUPERSEDED_INSTRUCTION"
                if status == "superseded"
                else "DISPUTED_CLAIM"
                if status == "disputed"
                else ""
            )
            return CanonicalRefStatus(
                record_id=record_id,
                valid_format=True,
                prefix=prefix,
                found=True,
                canonical_id=record_id,
                status=status,
                layer=layer,
                warning_code=warning,
            )

        # Standard file-backed record lookup
        path = f"{layer}/{record_id}.json" if layer else ""
        if (
            not path
            or not memory_service.authz.can_read_path(reader, path)
            or not memory_service.transport.exists(path)
        ):
            return CanonicalRefStatus(
                record_id=record_id,
                valid_format=True,
                prefix=prefix,
                found=False,
                canonical_id=record_id,
                layer=layer,
                warning_code="NOT_FOUND_OR_UNAUTHORIZED",
            )
        rec = memory_service.transport.read_json(path)
        cls = memory_service._effective_classification(rec, prefix.lower())
        if cls is None or not memory_service.authz.can_read(reader, cls):
            return CanonicalRefStatus(
                record_id=record_id,
                valid_format=True,
                prefix=prefix,
                found=False,
                canonical_id=record_id,
                layer=layer,
                warning_code="NOT_FOUND_OR_UNAUTHORIZED",
            )
        status = str(rec.get("status", "active"))
        warning = (
            "SUPERSEDED_INSTRUCTION"
            if status == "superseded"
            else "DISPUTED_CLAIM"
            if status == "disputed"
            else ""
        )
        return CanonicalRefStatus(
            record_id=record_id,
            valid_format=True,
            prefix=prefix,
            found=True,
            canonical_id=record_id,
            status=status,
            layer=layer,
            warning_code=warning,
        )
