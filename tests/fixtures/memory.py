"""Shared synthetic fixtures for MEM-01..MEM-03 unit, security, and integration tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from core.identity import ActorAuthenticator, ActorPrincipal
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.graph_memory_service import APPROVALS_PREFIX, merge_payload_hash
from services.memory_cache import MemoryCache
from services.memory_service import MASTER_INDEX_PATH, MemoryService
from tests.fixtures.records import LEVEL_3, signed
from tests.fixtures.roles import PRODUCT, QA_ACTOR

AUTH = ActorAuthenticator(secret=b"phonics-test-secret-key-0123456789")
OWNER = AUTH.issue("owner", ttl_seconds=86400 * 365)
COS = AUTH.issue("agent-chief-of-staff", ttl_seconds=86400 * 365)
CI = AUTH.issue("agent-customer-intelligence", ttl_seconds=86400 * 365)
PI = AUTH.issue(PRODUCT, ttl_seconds=86400 * 365)
EQA = AUTH.issue(QA_ACTOR, ttl_seconds=86400 * 365)


def P(agent_id: str, *, ttl_seconds: int = 86400 * 365, now: datetime | None = None) -> ActorPrincipal:
    """Issue a signed test principal from the shared test authenticator."""
    return AUTH.issue(agent_id, ttl_seconds=ttl_seconds, now=now)


def prov(
    claim_id: str = "CLM-TEST-1",
    source_record_id: str = "EVD-000001",
    drive_locator: str = "08 - Research and Evidence/Raw Research/EVD-000001.json",
    *,
    claim_text: str = "Synthetic verified claim.",
    derivation_type: str = "verbatim",
    validation_status: str = "validated",
    confidence: float = 0.9,
    reviewer: str | None = None,
    recorded_at: str = "2026-12-01T00:00:00Z",
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "claim_id": claim_id,
        "claim_text": claim_text,
        "source_record_id": source_record_id,
        "drive_locator": drive_locator,
        "derivation_type": derivation_type,
        "validation_status": validation_status,
        "confidence": confidence,
        "recorded_at": recorded_at,
    }
    if reviewer is not None:
        entry["reviewer"] = reviewer
    return entry


def seed_source(
    transport: InMemoryTestDriveTransport,
    source_id: str,
    locator: str,
    *,
    classification: str = "internal",
    record_version: int = 1,
    statement: str = "Verified synthetic source statement.",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "id": source_id,
        "schema_version": "1.0.0",
        "title": f"Source {source_id}",
        "status": "active",
        "created_at": "2026-12-01T00:00:00Z",
        "updated_at": "2026-12-01T00:00:00Z",
        "created_by": "agent-chief-of-staff",
        "owner": "agent-chief-of-staff",
        "approval_status": "not_required",
        "validation_status": "validated",
        "record_version": record_version,
        "classification": classification,
        "statement": statement,
    }
    if extra:
        record.update(extra)
    transport.write_json(locator, record)
    return record


def make_entity(
    entity_id: str,
    entity_type: str,
    canonical_name: str,
    *,
    classification: str = "internal",
    status: str = "active",
    aliases: list[str] | None = None,
    attributes: dict[str, Any] | None = None,
    valid_from: str | None = None,
    valid_to: str | None = None,
    provenance: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "entity_id": entity_id,
        "entity_type": entity_type,
        "canonical_name": canonical_name,
        "aliases": aliases or [],
        "description": f"{canonical_name} synthetic entity",
        "attributes": attributes or {},
        "status": status,
        "owner": "agent-chief-of-staff",
        "created_by": "agent-chief-of-staff",
        "schema_version": "1.0.0",
        "record_version": 1,
        "valid_from": valid_from,
        "valid_to": valid_to,
        "source_refs": ["EVD-000001"],
        "provenance": provenance if provenance is not None else [prov(f"CLM-{entity_id}")],
        "confidence": 0.9,
        "validation_status": "validated",
        "classification": classification,
    }


def make_relationship(
    rel_id: str,
    source_id: str,
    rel_type: str,
    target_id: str,
    *,
    classification: str = "internal",
    status: str = "active",
    valid_from: str | None = None,
    valid_to: str | None = None,
    provenance: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "relationship_id": rel_id,
        "source_entity_id": source_id,
        "relationship_type": rel_type,
        "target_entity_id": target_id,
        "status": status,
        "source_refs": [source_id, target_id],
        "confidence": 0.9,
        "validation_status": "validated",
        "created_by": "agent-chief-of-staff",
        "classification": classification,
        "valid_from": valid_from,
        "valid_to": valid_to,
        "provenance": provenance if provenance is not None else [prov(f"CLM-{rel_id}")],
    }


def make_merge_approval(
    transport: InMemoryTestDriveTransport,
    approval_id: str,
    proposal: dict[str, Any],
    *,
    approved_by: str = "owner",
    status: str = "approved",
    scope: str = "entity_merge",
    target_version: int | None = None,
    payload_hash: str | None = None,
    expires_at: datetime | None = None,
    binding_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now = datetime.now(UTC)
    exp = expires_at or (now + timedelta(hours=24))
    record: dict[str, Any] = {
        "id": approval_id,
        "schema_version": "1.1.0",
        "title": f"Merge approval for {proposal['proposal_id']}",
        "status": status,
        "created_at": now.isoformat().replace("+00:00", "Z"),
        "updated_at": now.isoformat().replace("+00:00", "Z"),
        "created_by": approved_by,
        "owner": "owner",
        "approval_status": "approved" if status == "approved" else "pending",
        "validation_status": "validated",
        "evidence_refs": ["EVD-000001"],
        "related_records": [proposal["surviving_entity_id"], *proposal["candidate_entity_ids"]],
        "record_version": 1,
        "scope": scope,
        **(LEVEL_3 if approved_by == "owner" else {"authority_tier": "level_2"}),
        "target_record_id": proposal["proposal_id"],
        "target_record_version": (
            proposal["record_version"] if target_version is None else target_version
        ),
        "approved_by": approved_by,
        "expires_at": exp.isoformat().replace("+00:00", "Z"),
        "target_payload_hash": (
            merge_payload_hash(proposal) if payload_hash is None else payload_hash
        ),
        "binding_metadata": (
            {
                "surviving_entity_id": proposal["surviving_entity_id"],
                "candidate_entity_ids": sorted(proposal["candidate_entity_ids"]),
            }
            if binding_metadata is None
            else binding_metadata
        ),
    }
    record = signed(record)
    transport.write_json(f"{APPROVALS_PREFIX}/{approval_id}.json", record)
    return record


def make_stack(
    *,
    with_cache: bool = True,
    initial_files: dict[str, dict[str, Any]] | None = None,
) -> tuple[InMemoryTestDriveTransport, MemoryService, MemoryCache | None]:
    transport = InMemoryTestDriveTransport(initial_files=initial_files)
    if not transport.exists(MASTER_INDEX_PATH):
        transport.write_json(MASTER_INDEX_PATH, {"schema_version": "1.0.0"})
    cache = MemoryCache() if with_cache else None
    svc = MemoryService(transport, authenticator=AUTH, cache=cache)
    return transport, svc, cache


class FaultInjectingTransport:
    """DriveTransport wrapper that raises once when write_json matches a path substring."""

    def __init__(self, inner: InMemoryTestDriveTransport, fail_on_substring: str) -> None:
        self._inner = inner
        self._fail_on = fail_on_substring
        self.armed = True

    def read_json(self, path: str) -> dict[str, Any]:
        return self._inner.read_json(path)

    def write_json(self, path: str, payload: dict[str, Any]) -> None:
        if self.armed and self._fail_on in path:
            self.armed = False
            raise RuntimeError(f"Injected write fault on {path}")
        self._inner.write_json(path, payload)

    def exists(self, path: str) -> bool:
        return self._inner.exists(path)

    def list_paths(self, prefix: str) -> list[str]:
        return self._inner.list_paths(prefix)

    def delete(self, path: str) -> None:
        self._inner.delete(path)
