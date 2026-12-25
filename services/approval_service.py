"""Single authoritative approval-record verification service."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from core.exceptions import ApprovalError, SchemaValidationError
from services.validation_service import ValidationService

LEVEL_3_OWNER_ONLY_SCOPES: frozenset[str] = frozenset(
    {
        "product_investment",
        "pricing_or_discount",
        "live_listing_publish",
        "external_communication",
        "expenditure",
        "protected_memory_change",
        "system_architecture_change",
        "memory_rollout",
        "evaluation_baseline_update",
    }
)

# Only the public half is here. The owner signs offline with scripts/approval/owner-signing-page.html,
# which must build the same bytes as signed_bytes().
OWNER_APPROVAL_KEY_FILE = (
    Path(__file__).resolve().parents[1] / "governance" / "owner-approval-key.json"
)
SIGNING_LABEL = b"phonics-planet/owner-approval/v1\n"


def _refuse_fractions(value: Any) -> None:
    """JavaScript and Python write 1.0 differently, so a fraction cannot be signed safely."""
    if isinstance(value, float):
        raise ApprovalError(f"An approval may hold only whole numbers, not {value!r}")
    if isinstance(value, dict | list):
        for item in value.values() if isinstance(value, dict) else value:
            _refuse_fractions(item)


def signed_bytes(record: dict[str, Any]) -> bytes:
    """What the owner signs: a fixed label, then every approval field except the signature."""
    body = {k: v for k, v in record.items() if k != "signature"}
    _refuse_fractions(body)
    return SIGNING_LABEL + json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")


def key_fingerprint(public_key: bytes) -> str:
    digest = hashlib.sha256(public_key).hexdigest()[:24]
    return "-".join(digest[i : i + 4] for i in range(0, 24, 4))


def owner_public_key() -> bytes:
    """The owner's public key. A missing or damaged file means no approval can be accepted."""
    name = OWNER_APPROVAL_KEY_FILE.name
    try:
        data = json.loads(OWNER_APPROVAL_KEY_FILE.read_text(encoding="utf-8"))
        key = bytes.fromhex(data["public_key"])
        intact = (
            data["algorithm"] == "Ed25519"
            and len(key) == 32
            and data["fingerprint"] == key_fingerprint(key)
        )
    except FileNotFoundError as exc:
        raise ApprovalError(f"Cannot check the owner signature: {name} is missing") from exc
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ApprovalError(f"Cannot check the owner signature: {name} is damaged") from exc
    if not intact:
        raise ApprovalError(f"Cannot check the owner signature: {name} is damaged")
    return key


def require_owner_signature(record: dict[str, Any]) -> None:
    """An owner approval is only as good as its signature: anyone can write the fields."""
    key = Ed25519PublicKey.from_public_bytes(owner_public_key())
    try:
        key.verify(bytes.fromhex(record["signature"]), signed_bytes(record))
    except (InvalidSignature, KeyError, TypeError, ValueError) as exc:
        raise ApprovalError(
            f"Approval {record.get('id')} has a missing or invalid signature"
        ) from exc


class ApprovalService:
    """Validates APR-* records for schema conformance, authority, scope, version, and expiry."""

    def __init__(self, validator: ValidationService | None = None) -> None:
        self._validator = validator or ValidationService()

    def verify_approval(
        self,
        approval_record: dict[str, Any] | None,
        *,
        required_scope: str,
        target_record_id: str | None = None,
        target_version: int | None = None,
        required_authority: str | None = None,
        required_payload_hash: str | None = None,
        required_binding: dict[str, Any] | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Verify an APR-* record; raises ApprovalError on any violation."""
        if not approval_record:
            raise ApprovalError(
                f"OWNER ACTION REQUIRED: missing approval record for scope '{required_scope}'"
            )

        try:
            self._validator.validate_record(approval_record, "approval")
        except SchemaValidationError as exc:
            raise ApprovalError(f"Invalid approval record schema: {exc}") from exc

        approval_id = approval_record.get("id", "<unknown>")
        expected_authority = required_authority or (
            "owner" if required_scope in LEVEL_3_OWNER_ONLY_SCOPES else None
        )
        if expected_authority and approval_record.get("approved_by") != expected_authority:
            raise ApprovalError(
                f"Approval {approval_id} for scope '{required_scope}' must be approved by "
                f"'{expected_authority}', not '{approval_record.get('approved_by')}'"
            )

        if expected_authority == "owner" and target_record_id is None and not required_binding:
            raise ApprovalError(f"Approval {approval_id} cannot be used without naming its target")

        if approval_record.get("status") != "approved":
            raise ApprovalError(
                f"Approval {approval_id} status is '{approval_record.get('status')}', not 'approved'"
            )

        if approval_record.get("scope") != required_scope:
            raise ApprovalError(
                f"Approval {approval_id} scope '{approval_record.get('scope')}' "
                f"cannot authorize '{required_scope}'"
            )

        if (
            target_record_id is not None
            and approval_record.get("target_record_id") != target_record_id
        ):
            raise ApprovalError(
                f"Stale or mismatched approval {approval_id}: bound to "
                f"{approval_record.get('target_record_id')}, expected {target_record_id}"
            )

        if (
            target_version is not None
            and approval_record.get("target_record_version") != target_version
        ):
            raise ApprovalError(
                f"Stale or mismatched approval {approval_id}: bound to "
                f"{approval_record.get('target_record_id')} "
                f"v{approval_record.get('target_record_version')}, "
                f"current is {target_record_id or approval_record.get('target_record_id')} "
                f"v{target_version}"
            )

        if (
            required_payload_hash is not None
            and approval_record.get("target_payload_hash") != required_payload_hash
        ):
            raise ApprovalError(
                f"Approval {approval_id} is bound to different content "
                "(payload hash mismatch); approval invalidated by material change"
            )

        if required_binding:
            actual = approval_record.get("binding_metadata") or {}
            for key, value in required_binding.items():
                if actual.get(key) != value:
                    raise ApprovalError(
                        f"Approval {approval_id} binding mismatch for '{key}'"
                    )

        check_time = now or datetime.now(UTC)
        expires_at = datetime.fromisoformat(approval_record["expires_at"])
        if check_time >= expires_at:
            raise ApprovalError(
                f"Approval {approval_id} expired at {approval_record['expires_at']}"
            )

        if expected_authority == "owner" or approval_record.get("approved_by") == "owner":
            require_owner_signature(approval_record)

        return approval_record
