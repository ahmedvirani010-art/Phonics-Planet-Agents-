"""Record-level rules for writes made through ``MemoryService``.

Folder limits say where an agent may write. These say what the record may claim,
and which records only their owning service may write.
"""

from __future__ import annotations

from typing import Any

from core.exceptions import PermissionDeniedError

# Written only by their service, which enforces its own checks.
SERVICE_OWNED_PREFIXES: tuple[str, ...] = (
    "11 - Staging and Review/Observation Promotions/",
    "05 - Decisions and Approvals/Consumed Approvals/",
    "10 - Governance/Memory-Rollout-State.json",
    "10 - Governance/Memory-Epoch.json",
)
# The record ID fixes the schema. A caller cannot pick a looser one.
SCHEMA_BY_ID_PREFIX: dict[str, str] = {
    "APR": "approval",
    "CHG": "change-proposal",
    "DEC": "decision",
    "ENT": "entity",
    "EVD": "evidence",
    "HOF": "agent-handoff",
    "INIT": "initiative",
    "KB": "knowledge",
    "MEM": "memory-update",
    "MRG": "merge-proposal",
    "OBS": "observation",
    "PAGE": "knowledge-page",
    "PRM": "promotion-proposal",
    "QA": "quality-review",
    "REL": "relationship",
    "TASK": "task",
}
SERVICE_OWNED_SCHEMAS = frozenset({"promotion-proposal", "rollout-state"})
QA_AGENT = "skill-educational-quality-assurance"
_TRUSTED = frozenset({"owner", "agent-chief-of-staff"})
_SETTLED_STATUSES = frozenset({"validated", "authoritative"})


def _is_settled(schema_name: str, record: dict[str, Any]) -> bool:
    if record.get("approval_status") == "approved":
        return True
    if schema_name == "knowledge":
        return record.get("validation_status") in _SETTLED_STATUSES
    return record.get("approving_authority") == "owner" and record.get("status") == "approved"


def check_record_write(
    agent_id: str,
    path: str,
    schema_name: str,
    record: dict[str, Any],
    existing: dict[str, Any] | None = None,
) -> None:
    """Raise ``PermissionDeniedError`` if this agent may not write this record."""
    record_id = str(record.get("id", ""))
    required = SCHEMA_BY_ID_PREFIX.get(record_id.split("-")[0])
    if required != schema_name:
        raise PermissionDeniedError(
            f"'{record_id}' cannot be written as schema '{schema_name}'."
        )
    if schema_name in SERVICE_OWNED_SCHEMAS or path.startswith(SERVICE_OWNED_PREFIXES):
        raise PermissionDeniedError(f"'{path}' is written only by its owning service.")
    versions = [item for item in (existing, record) if item is not None]
    if schema_name == "quality-review":
        if any(item.get("review_type") == "educational_qa" for item in versions):
            allowed = {QA_AGENT, "owner"}
        else:
            allowed = {QA_AGENT, *_TRUSTED}
        if agent_id not in allowed:
            raise PermissionDeniedError(f"'{agent_id}' may not write this quality review.")
    if (
        schema_name in {"knowledge", "decision"}
        and agent_id not in _TRUSTED
        and any(_is_settled(schema_name, item) for item in versions)
    ):
        raise PermissionDeniedError(
            f"'{agent_id}' may not create or change approved or validated {schema_name}."
        )
