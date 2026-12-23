"""Single authoritative approval-record verification service."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from datetime import UTC, datetime
from typing import Any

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

OWNER_APPROVAL_KEY_ENV = "PP_OWNER_APPROVAL_KEY"


def sign_approval(record: dict[str, Any], key: str) -> str:
    """HMAC-SHA256 over every approval field except the signature itself."""
    if len(key) < 32:
        raise ValueError(f"{OWNER_APPROVAL_KEY_ENV} must be at least 32 characters")
    body = {k: v for k, v in record.items() if k != "signature"}
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hmac.new(key.encode("utf-8"), encoded, hashlib.sha256).hexdigest()


def require_owner_signature(record: dict[str, Any]) -> None:
    """An owner approval is only as good as its signature: anyone can write the fields."""
    key = os.environ.get(OWNER_APPROVAL_KEY_ENV, "")
    if len(key) < 32:
        raise ApprovalError(
            f"Cannot verify approval: {OWNER_APPROVAL_KEY_ENV} is unset or too short"
        )
    signature = record.get("signature")
    if not isinstance(signature, str) or not hmac.compare_digest(
        signature.encode("utf-8"), sign_approval(record, key).encode("utf-8")
    ):
        raise ApprovalError(f"Approval {record.get('id')} has a missing or invalid signature")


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
