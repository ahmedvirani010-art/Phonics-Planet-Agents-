"""Governed, versioned LayeredMemoryService orchestrating all four memory tiers."""

from __future__ import annotations

import copy
from datetime import UTC, datetime
from typing import Any

from core.exceptions import (
    CheckpointError,
    ConcurrencyConflictError,
    DriveUnavailableError,
    GovernanceViolationError,
    IdempotencyConflictError,
    PermissionDeniedError,
    RecordNotFoundError,
    SchemaValidationError,
    WriteVerificationError,
)
from core.execution_context import ExecutionContext
from integrations.google_drive.transport import DriveTransport
from services.governance_service import GovernanceService
from services.memory.adapters import (
    DriveAuthoritativeAdapter,
    DriveCompiledKnowledgeAdapter,
    DriveWorkingStateAdapter,
    InMemorySessionAdapter,
)
from services.memory.audit import MemoryAuditLogger
from services.memory.contracts import (
    SERVICE_CONTRACT_VERSION,
    ArchiveResult,
    MemoryErrorCode,
    MemoryErrorDetail,
    MemoryOperation,
    MemoryResponse,
    MemoryTier,
    ProvenanceEntry,
    ProvenanceReport,
    SearchHit,
    SearchQuery,
)
from services.memory.idempotency import IdempotencyStore, canonical_fingerprint
from services.memory_service import (
    STAGING_LAYER,
    MemoryService,
    WriteResult,
)
from services.validation_service import ValidationService


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _extract_provenance(record: dict[str, Any]) -> tuple[ProvenanceEntry, ...]:
    entries: list[ProvenanceEntry] = []
    raw_prov = record.get("provenance")
    if isinstance(raw_prov, dict) and "source_record_id" in raw_prov:
        entries.append(ProvenanceEntry.from_dict(raw_prov))
    claims = record.get("claims")
    if isinstance(claims, list):
        for claim in claims:
            if isinstance(claim, dict) and isinstance(claim.get("provenance"), dict):
                entries.append(ProvenanceEntry.from_dict(claim["provenance"]))
    return tuple(entries)


def _error_from_exception(exc: Exception) -> MemoryErrorDetail:
    if isinstance(exc, SchemaValidationError):
        return MemoryErrorDetail(
            code=MemoryErrorCode.VALIDATION_FAILED,
            message=str(exc),
            field_path=exc.field_path,
            remediation="Fix the invalid field value or add missing required fields and retry.",
            retryable=False,
        )
    if isinstance(exc, (PermissionDeniedError, GovernanceViolationError)):
        return MemoryErrorDetail(
            code=MemoryErrorCode.PERMISSION_DENIED,
            message=str(exc),
            remediation=(
                "Verify agent allowlist, working-memory folder isolation, protected-layer rules, "
                "or attach a valid owner APR-* approval record."
            ),
            retryable=False,
        )
    if isinstance(exc, (RecordNotFoundError, FileNotFoundError)):
        return MemoryErrorDetail(
            code=MemoryErrorCode.NOT_FOUND,
            message=str(exc),
            remediation="Verify the record ID, memory tier, and layer path before retrying.",
            retryable=False,
        )
    if isinstance(exc, IdempotencyConflictError):
        return MemoryErrorDetail(
            code=MemoryErrorCode.IDEMPOTENCY_CONFLICT,
            message=str(exc),
            remediation="Use a new idempotency_key for a mutated payload, or resend the original payload.",
            retryable=False,
        )
    if isinstance(exc, ConcurrencyConflictError):
        msg = str(exc)
        is_dup = "already exists" in msg.lower()
        return MemoryErrorDetail(
            code=MemoryErrorCode.DUPLICATE_RECORD if is_dup else MemoryErrorCode.VERSION_CONFLICT,
            message=msg,
            remediation=(
                "Use update() with the current expected_version instead of create()."
                if is_dup
                else "Re-read the latest record_version and retry with updated expected_version."
            ),
            retryable=not is_dup,
        )
    if isinstance(exc, CheckpointError):
        return MemoryErrorDetail(
            code=MemoryErrorCode.CHECKPOINT_FAILED,
            message=str(exc),
            remediation="Resolve storage availability issues before retrying the update.",
            retryable=True,
        )
    if isinstance(exc, WriteVerificationError):
        return MemoryErrorDetail(
            code=MemoryErrorCode.WRITE_VERIFICATION_FAILED,
            message=str(exc),
            remediation="Do not treat the write as complete; inspect persisted state and retry safely.",
            retryable=True,
        )
    if isinstance(exc, DriveUnavailableError):
        return MemoryErrorDetail(
            code=MemoryErrorCode.STORAGE_UNAVAILABLE,
            message=str(exc),
            remediation="Halt and escalate; never fabricate missing memory context.",
            retryable=True,
        )
    return MemoryErrorDetail(
        code=MemoryErrorCode.INVALID_REQUEST,
        message=str(exc),
        remediation="Check the request arguments and try again.",
        retryable=False,
    )


class LayeredMemoryService:
    """Unified, governed memory service separating session, working, compiled, and authoritative tiers."""

    CONTRACT_VERSION = SERVICE_CONTRACT_VERSION

    def __init__(
        self,
        transport: DriveTransport,
        *,
        governance: GovernanceService | None = None,
        validator: ValidationService | None = None,
        audit_logger: MemoryAuditLogger | None = None,
        session_adapter: InMemorySessionAdapter | None = None,
        working_adapter: DriveWorkingStateAdapter | None = None,
        compiled_adapter: DriveCompiledKnowledgeAdapter | None = None,
        authoritative_adapter: DriveAuthoritativeAdapter | None = None,
        idempotency_store: IdempotencyStore | None = None,
        session_idempotency_store: IdempotencyStore | None = None,
        memory_service: MemoryService | None = None,
    ) -> None:
        self.transport = transport
        self._validator = validator or ValidationService()
        self._governance = governance or GovernanceService()
        self._audit = audit_logger or MemoryAuditLogger()
        self._memory = memory_service or MemoryService(transport, validator=self._validator)

        self.session = session_adapter or InMemorySessionAdapter()
        self.working = working_adapter or DriveWorkingStateAdapter(
            transport,
            memory_service=self._memory,
            validator=self._validator,
        )
        self.compiled = compiled_adapter or DriveCompiledKnowledgeAdapter(
            transport,
            memory_service=self._memory,
            validator=self._validator,
        )
        self.authoritative = authoritative_adapter or DriveAuthoritativeAdapter(self._memory)
        self._idempotency = idempotency_store or IdempotencyStore(transport)
        self._session_idempotency = session_idempotency_store or IdempotencyStore(None)

    @property
    def audit_logger(self) -> MemoryAuditLogger:
        return self._audit

    def _adapter_for(
        self, tier: MemoryTier
    ) -> (
        InMemorySessionAdapter
        | DriveWorkingStateAdapter
        | DriveCompiledKnowledgeAdapter
        | DriveAuthoritativeAdapter
    ):
        if tier == MemoryTier.SESSION:
            return self.session
        if tier == MemoryTier.WORKING:
            return self.working
        if tier == MemoryTier.COMPILED:
            return self.compiled
        if tier == MemoryTier.AUTHORITATIVE:
            return self.authoritative
        raise ValueError(f"Unsupported memory tier: {tier!r}")

    def _idempotency_for(self, tier: MemoryTier) -> IdempotencyStore:
        return self._session_idempotency if tier == MemoryTier.SESSION else self._idempotency

    def _action_for(
        self,
        tier: MemoryTier,
        operation: MemoryOperation,
        *,
        agent_id: str | None = None,
        layer: str | None = None,
        schema_name: str | None = None,
    ) -> str:
        if operation in {MemoryOperation.READ, MemoryOperation.SEARCH, MemoryOperation.PROVENANCE}:
            return "read_drive"
        if operation == MemoryOperation.ARCHIVE:
            return "archive_controlled"
        if tier == MemoryTier.SESSION:
            return "read_drive"
        if tier == MemoryTier.WORKING:
            return (
                "write_drive_governed"
                if agent_id == "agent-chief-of-staff"
                else "write_own_working_memory"
            )
        if tier == MemoryTier.COMPILED:
            return "write_drive_governed"
        if agent_id == "agent-chief-of-staff":
            return "write_drive_governed"
        # Specialist authoritative tier action mapping aligns with GovernanceService allowlists.
        if schema_name == "evidence" or (layer and layer.startswith("08 - Research and Evidence")):
            return "append_provisional_evidence"
        if schema_name == "change-proposal" or (layer and layer.startswith(STAGING_LAYER)):
            return "propose_diff"
        if schema_name == "initiative" or (layer and layer.startswith("03 - Active Initiatives")):
            return "update_assigned_initiative"
        if schema_name == "quality-review":
            return "create_qa_report"
        if layer and layer.startswith("09 - Business Deliverables"):
            return "create_deliverable_draft"
        return "write_drive_governed"

    def _default_provenance(
        self,
        ctx: ExecutionContext,
        source_record_id: str,
        source_locator: str,
        *,
        source_version: int | None = None,
        content_hash: str | None = None,
        derivation_type: str = "direct_write",
    ) -> ProvenanceEntry:
        return ProvenanceEntry(
            source_record_id=source_record_id,
            source_locator=source_locator,
            source_version=source_version,
            content_hash=content_hash,
            derivation_type=derivation_type,
            recorded_at=_utc_now_iso(),
            recorded_by=ctx.agent_id,
            execution_id=ctx.execution_id,
            correlation_id=ctx.correlation_id,
        )

    def _fail(
        self,
        ctx: ExecutionContext,
        *,
        operation: MemoryOperation,
        tier: MemoryTier,
        record_id: str,
        layer: str,
        allowed: bool,
        exc: Exception,
    ) -> MemoryResponse[Any]:
        detail = _error_from_exception(exc)
        self._audit.record(
            ctx,
            operation=operation.value,
            tier=tier.value,
            record_id=record_id,
            layer=layer,
            allowed=allowed,
            ok=False,
            error_code=detail.code.value,
            provenance_summary=f"error={detail.code.value}",
        )
        return MemoryResponse(
            ok=False,
            operation=operation,
            tier=tier,
            contract_version=self.CONTRACT_VERSION,
            data=None,
            error=detail,
        )

    # --- Public operations (v1.0.0) ---

    def read(
        self,
        ctx: ExecutionContext,
        tier: MemoryTier,
        record_id: str,
        *,
        layer: str | None = None,
        include_superseded: bool = False,
    ) -> MemoryResponse[dict[str, Any]]:
        resource_layer = layer or tier.value
        action = self._action_for(tier, MemoryOperation.READ, layer=layer)
        try:
            self._governance.authorize(ctx.agent_id, action, resource=resource_layer)
        except GovernanceViolationError as exc:
            return self._fail(
                ctx,
                operation=MemoryOperation.READ,
                tier=tier,
                record_id=record_id,
                layer=resource_layer,
                allowed=False,
                exc=exc,
            )

        try:
            path, record = self._adapter_for(tier).read(record_id, layer=layer)
            if not include_superseded and record.get("status") in {"superseded", "archived"}:
                raise RecordNotFoundError(
                    f"Record '{record_id}' is {record.get('status')}; "
                    "pass include_superseded=True to inspect historical records."
                )
            prov = _extract_provenance(record)
            self._audit.record(
                ctx,
                operation=MemoryOperation.READ.value,
                tier=tier.value,
                record_id=record_id,
                layer=path.rsplit("/", 1)[0] if "/" in path else resource_layer,
                allowed=True,
                ok=True,
                provenance_summary=f"path={path},version={record.get('record_version')}",
            )
            return MemoryResponse(
                ok=True,
                operation=MemoryOperation.READ,
                tier=tier,
                contract_version=self.CONTRACT_VERSION,
                data=record,
                provenance=prov,
            )
        except Exception as exc:  # noqa: BLE001
            return self._fail(
                ctx,
                operation=MemoryOperation.READ,
                tier=tier,
                record_id=record_id,
                layer=resource_layer,
                allowed=True,
                exc=exc,
            )

    def search(
        self,
        ctx: ExecutionContext,
        tier: MemoryTier,
        query: SearchQuery,
        *,
        layer: str | None = None,
    ) -> MemoryResponse[list[SearchHit]]:
        resource_layer = layer or tier.value
        action = self._action_for(tier, MemoryOperation.SEARCH, layer=layer)
        try:
            self._governance.authorize(ctx.agent_id, action, resource=resource_layer)
        except GovernanceViolationError as exc:
            return self._fail(
                ctx,
                operation=MemoryOperation.SEARCH,
                tier=tier,
                record_id="*",
                layer=resource_layer,
                allowed=False,
                exc=exc,
            )

        try:
            hits = self._adapter_for(tier).search(query, layer=layer)
            self._audit.record(
                ctx,
                operation=MemoryOperation.SEARCH.value,
                tier=tier.value,
                record_id="*",
                layer=resource_layer,
                allowed=True,
                ok=True,
                provenance_summary=f"hits={len(hits)},limit={query.limit}",
            )
            return MemoryResponse(
                ok=True,
                operation=MemoryOperation.SEARCH,
                tier=tier,
                contract_version=self.CONTRACT_VERSION,
                data=hits,
            )
        except Exception as exc:  # noqa: BLE001
            return self._fail(
                ctx,
                operation=MemoryOperation.SEARCH,
                tier=tier,
                record_id="*",
                layer=resource_layer,
                allowed=True,
                exc=exc,
            )

    def write(
        self,
        ctx: ExecutionContext,
        tier: MemoryTier,
        schema_name: str,
        record: dict[str, Any],
        *,
        layer: str | None = None,
        idempotency_key: str | None = None,
        provenance: ProvenanceEntry | None = None,
    ) -> MemoryResponse[WriteResult]:
        record_id = str(record.get("id", "<missing>"))
        if tier == MemoryTier.WORKING:
            target_agent = str(record.get("agent_id", ctx.agent_id))
            target_layer = layer or self.working.folder_for_agent(target_agent)
        elif tier == MemoryTier.COMPILED:
            target_layer = (
                self.compiled.links_layer
                if schema_name == "memory-link"
                else (layer or self.compiled.compiled_layer)
            )
        elif tier == MemoryTier.AUTHORITATIVE:
            target_layer = layer or self.authoritative.default_layer
        else:
            target_layer = "session"

        action = self._action_for(
            tier,
            MemoryOperation.WRITE,
            agent_id=ctx.agent_id,
            layer=target_layer,
            schema_name=schema_name,
        )
        resource = (
            f"session://{record_id}"
            if tier == MemoryTier.SESSION
            else f"{target_layer}/{record_id}.json"
        )
        try:
            self._governance.authorize(ctx.agent_id, action, resource=resource)
        except GovernanceViolationError as exc:
            return self._fail(
                ctx,
                operation=MemoryOperation.WRITE,
                tier=tier,
                record_id=record_id,
                layer=target_layer,
                allowed=False,
                exc=exc,
            )

        try:
            payload = copy.deepcopy(record)
            self._validator.validate_record(payload, schema_name)
            fingerprint = canonical_fingerprint(payload)
            idem_store = self._idempotency_for(tier)

            if idempotency_key:
                cached = idem_store.lookup(idempotency_key, fingerprint)
                if cached is not None:
                    prov = provenance or self._default_provenance(
                        ctx,
                        cached.record_id,
                        cached.path,
                        source_version=cached.record_version,
                        content_hash=fingerprint,
                    )
                    self._audit.record(
                        ctx,
                        operation=MemoryOperation.WRITE.value,
                        tier=tier.value,
                        record_id=cached.record_id,
                        layer=target_layer,
                        allowed=True,
                        ok=True,
                        idempotent_replay=True,
                        provenance_summary=f"idempotent_replay=true,hash={fingerprint[:12]}",
                    )
                    return MemoryResponse(
                        ok=True,
                        operation=MemoryOperation.WRITE,
                        tier=tier,
                        contract_version=self.CONTRACT_VERSION,
                        data=cached,
                        provenance=(prov,),
                        idempotent_replay=True,
                    )

            result = self._adapter_for(tier).write(schema_name, payload, layer=layer)
            if idempotency_key:
                idem_store.record(idempotency_key, fingerprint, result)

            prov = provenance or self._default_provenance(
                ctx,
                result.record_id,
                result.path,
                source_version=result.record_version,
                content_hash=fingerprint,
            )
            self._audit.record(
                ctx,
                operation=MemoryOperation.WRITE.value,
                tier=tier.value,
                record_id=result.record_id,
                layer=target_layer,
                allowed=True,
                ok=True,
                provenance_summary=(
                    f"schema={schema_name},version={result.record_version},"
                    f"verified={result.verified},hash={fingerprint[:12]}"
                ),
            )
            return MemoryResponse(
                ok=True,
                operation=MemoryOperation.WRITE,
                tier=tier,
                contract_version=self.CONTRACT_VERSION,
                data=result,
                provenance=(prov,),
            )
        except Exception as exc:  # noqa: BLE001
            return self._fail(
                ctx,
                operation=MemoryOperation.WRITE,
                tier=tier,
                record_id=record_id,
                layer=target_layer,
                allowed=True,
                exc=exc,
            )

    def update(
        self,
        ctx: ExecutionContext,
        tier: MemoryTier,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        *,
        expected_version: int,
        layer: str | None = None,
        idempotency_key: str | None = None,
        provenance: ProvenanceEntry | None = None,
    ) -> MemoryResponse[WriteResult]:
        if tier == MemoryTier.WORKING:
            target_agent = str(updated_record.get("agent_id", ctx.agent_id))
            target_layer = layer or self.working.folder_for_agent(target_agent)
        elif tier == MemoryTier.COMPILED:
            target_layer = (
                self.compiled.links_layer
                if schema_name == "memory-link"
                else (layer or self.compiled.compiled_layer)
            )
        elif tier == MemoryTier.AUTHORITATIVE:
            target_layer = layer or self.authoritative.default_layer
        else:
            target_layer = "session"

        action = self._action_for(
            tier,
            MemoryOperation.UPDATE,
            agent_id=ctx.agent_id,
            layer=target_layer,
            schema_name=schema_name,
        )
        resource = (
            f"session://{record_id}"
            if tier == MemoryTier.SESSION
            else f"{target_layer}/{record_id}.json"
        )
        try:
            self._governance.authorize(ctx.agent_id, action, resource=resource)
        except GovernanceViolationError as exc:
            return self._fail(
                ctx,
                operation=MemoryOperation.UPDATE,
                tier=tier,
                record_id=record_id,
                layer=target_layer,
                allowed=False,
                exc=exc,
            )

        try:
            payload = copy.deepcopy(updated_record)
            self._validator.validate_record(payload, schema_name)
            fingerprint = canonical_fingerprint(payload)
            idem_store = self._idempotency_for(tier)

            if idempotency_key:
                cached = idem_store.lookup(idempotency_key, fingerprint)
                if cached is not None:
                    prov = provenance or self._default_provenance(
                        ctx,
                        cached.record_id,
                        cached.path,
                        source_version=cached.record_version,
                        content_hash=fingerprint,
                    )
                    self._audit.record(
                        ctx,
                        operation=MemoryOperation.UPDATE.value,
                        tier=tier.value,
                        record_id=cached.record_id,
                        layer=target_layer,
                        allowed=True,
                        ok=True,
                        idempotent_replay=True,
                        provenance_summary=f"idempotent_replay=true,hash={fingerprint[:12]}",
                    )
                    return MemoryResponse(
                        ok=True,
                        operation=MemoryOperation.UPDATE,
                        tier=tier,
                        contract_version=self.CONTRACT_VERSION,
                        data=cached,
                        provenance=(prov,),
                        idempotent_replay=True,
                    )

            result = self._adapter_for(tier).update(
                schema_name,
                record_id,
                payload,
                expected_version=expected_version,
                layer=layer,
            )
            if idempotency_key:
                idem_store.record(idempotency_key, fingerprint, result)

            prov = provenance or self._default_provenance(
                ctx,
                result.record_id,
                result.path,
                source_version=result.record_version,
                content_hash=fingerprint,
            )
            self._audit.record(
                ctx,
                operation=MemoryOperation.UPDATE.value,
                tier=tier.value,
                record_id=result.record_id,
                layer=target_layer,
                allowed=True,
                ok=True,
                provenance_summary=(
                    f"schema={schema_name},version={result.record_version},"
                    f"checkpoint={result.checkpoint_path or '-'},hash={fingerprint[:12]}"
                ),
            )
            return MemoryResponse(
                ok=True,
                operation=MemoryOperation.UPDATE,
                tier=tier,
                contract_version=self.CONTRACT_VERSION,
                data=result,
                provenance=(prov,),
            )
        except Exception as exc:  # noqa: BLE001
            return self._fail(
                ctx,
                operation=MemoryOperation.UPDATE,
                tier=tier,
                record_id=record_id,
                layer=target_layer,
                allowed=True,
                exc=exc,
            )

    def link(
        self,
        ctx: ExecutionContext,
        source_id: str,
        target_id: str,
        link_type: str,
        *,
        link_id: str | None = None,
        provenance: ProvenanceEntry | None = None,
        directionality: str = "directed",
        idempotency_key: str | None = None,
        valid_from: str | None = None,
        valid_to: str | None = None,
    ) -> MemoryResponse[WriteResult]:
        target_layer = self.compiled.links_layer
        action = self._action_for(
            MemoryTier.COMPILED,
            MemoryOperation.LINK,
            layer=target_layer,
            schema_name="memory-link",
        )
        try:
            self._governance.authorize(ctx.agent_id, action, resource=target_layer)
        except GovernanceViolationError as exc:
            return self._fail(
                ctx,
                operation=MemoryOperation.LINK,
                tier=MemoryTier.COMPILED,
                record_id=link_id or f"{source_id}->{target_id}",
                layer=target_layer,
                allowed=False,
                exc=exc,
            )

        try:
            # Check idempotency key before allocating a new sequential LNK-* ID.
            prov = provenance or self._default_provenance(
                ctx,
                source_id,
                f"link://{source_id}/{link_type}/{target_id}",
                derivation_type="direct_write",
            )
            semantic_payload = {
                "source_id": source_id,
                "target_id": target_id,
                "link_type": link_type,
                "directionality": directionality,
                "valid_from": valid_from,
                "valid_to": valid_to,
            }
            fingerprint = canonical_fingerprint(semantic_payload)
            if idempotency_key:
                cached = self._idempotency.lookup(idempotency_key, fingerprint)
                if cached is not None:
                    self._audit.record(
                        ctx,
                        operation=MemoryOperation.LINK.value,
                        tier=MemoryTier.COMPILED.value,
                        record_id=cached.record_id,
                        layer=target_layer,
                        allowed=True,
                        ok=True,
                        idempotent_replay=True,
                        provenance_summary=f"{source_id}-[{link_type}]->{target_id}",
                    )
                    return MemoryResponse(
                        ok=True,
                        operation=MemoryOperation.LINK,
                        tier=MemoryTier.COMPILED,
                        contract_version=self.CONTRACT_VERSION,
                        data=cached,
                        provenance=(prov,),
                        idempotent_replay=True,
                    )

            resolved_id = link_id or self.compiled.next_link_id()
            now_iso = _utc_now_iso()
            link_record: dict[str, Any] = {
                "id": resolved_id,
                "schema_version": self.CONTRACT_VERSION,
                "title": f"{source_id} {link_type} {target_id}",
                "status": "active",
                "created_at": now_iso,
                "updated_at": now_iso,
                "created_by": ctx.agent_id,
                "owner": ctx.agent_id,
                "approval_status": "not_required",
                "related_records": [source_id, target_id],
                "evidence_refs": [],
                "record_version": 1,
                "source_id": source_id,
                "target_id": target_id,
                "link_type": link_type,
                "directionality": directionality,
                "provenance": prov.to_dict(),
                "valid_from": valid_from,
                "valid_to": valid_to,
                "recorded_from": now_iso,
                "recorded_to": None,
            }
            self._validator.validate_record(link_record, "memory-link")
            result = self.compiled.write("memory-link", link_record)
            if idempotency_key:
                self._idempotency.record(idempotency_key, fingerprint, result)

            self._audit.record(
                ctx,
                operation=MemoryOperation.LINK.value,
                tier=MemoryTier.COMPILED.value,
                record_id=result.record_id,
                layer=target_layer,
                allowed=True,
                ok=True,
                provenance_summary=f"{source_id}-[{link_type}]->{target_id}",
            )
            return MemoryResponse(
                ok=True,
                operation=MemoryOperation.LINK,
                tier=MemoryTier.COMPILED,
                contract_version=self.CONTRACT_VERSION,
                data=result,
                provenance=(prov,),
            )
        except Exception as exc:  # noqa: BLE001
            return self._fail(
                ctx,
                operation=MemoryOperation.LINK,
                tier=MemoryTier.COMPILED,
                record_id=link_id or f"{source_id}->{target_id}",
                layer=target_layer,
                allowed=True,
                exc=exc,
            )

    def archive(
        self,
        ctx: ExecutionContext,
        tier: MemoryTier,
        schema_name: str,
        record_id: str,
        *,
        expected_version: int,
        reason: str,
        layer: str | None = None,
        approval_record: dict[str, Any] | None = None,
    ) -> MemoryResponse[ArchiveResult]:
        resource_layer = layer or tier.value
        try:
            self._governance.authorize(
                ctx.agent_id,
                "archive_controlled",
                resource=resource_layer,
                approval_record=approval_record,
                target_record_id=record_id,
                target_version=expected_version,
            )
        except GovernanceViolationError as exc:
            return self._fail(
                ctx,
                operation=MemoryOperation.ARCHIVE,
                tier=tier,
                record_id=record_id,
                layer=resource_layer,
                allowed=False,
                exc=exc,
            )

        try:
            path, current = self._adapter_for(tier).read(record_id, layer=layer)
            updated = copy.deepcopy(current)
            updated["status"] = "archived"
            updated["updated_at"] = _utc_now_iso()
            updated["record_version"] = expected_version + 1
            self._validator.validate_record(updated, schema_name)

            write_res = self._adapter_for(tier).update(
                schema_name,
                record_id,
                updated,
                expected_version=expected_version,
                layer=layer,
            )
            archive_path: str | None = None
            if tier == MemoryTier.AUTHORITATIVE:
                archive_path = self.authoritative.write_archive_copy(record_id, updated)

            prov = self._default_provenance(
                ctx,
                record_id,
                path,
                source_version=write_res.record_version,
                content_hash=canonical_fingerprint(updated),
            )
            self._audit.record(
                ctx,
                operation=MemoryOperation.ARCHIVE.value,
                tier=tier.value,
                record_id=record_id,
                layer=path.rsplit("/", 1)[0] if "/" in path else resource_layer,
                allowed=True,
                ok=True,
                provenance_summary=f"archived_v={write_res.record_version},reason={reason[:60]}",
            )
            return MemoryResponse(
                ok=True,
                operation=MemoryOperation.ARCHIVE,
                tier=tier,
                contract_version=self.CONTRACT_VERSION,
                data=ArchiveResult(
                    record_id=record_id,
                    tier=tier,
                    archived_version=write_res.record_version,
                    archive_path=archive_path,
                ),
                provenance=(prov,),
            )
        except Exception as exc:  # noqa: BLE001
            return self._fail(
                ctx,
                operation=MemoryOperation.ARCHIVE,
                tier=tier,
                record_id=record_id,
                layer=resource_layer,
                allowed=True,
                exc=exc,
            )

    def supersede(
        self,
        ctx: ExecutionContext,
        tier: MemoryTier,
        schema_name: str,
        old_record_id: str,
        new_record: dict[str, Any],
        *,
        expected_version: int,
        reason: str,
        layer: str | None = None,
        idempotency_key: str | None = None,
        provenance: ProvenanceEntry | None = None,
    ) -> MemoryResponse[ArchiveResult]:
        resource_layer = layer or tier.value
        action = self._action_for(
            tier,
            MemoryOperation.SUPERSEDE,
            agent_id=ctx.agent_id,
            layer=layer,
            schema_name=schema_name,
        )
        try:
            self._governance.authorize(ctx.agent_id, action, resource=resource_layer)
        except GovernanceViolationError as exc:
            return self._fail(
                ctx,
                operation=MemoryOperation.SUPERSEDE,
                tier=tier,
                record_id=old_record_id,
                layer=resource_layer,
                allowed=False,
                exc=exc,
            )

        try:
            new_id = str(new_record["id"])
            if new_id == old_record_id:
                raise ValueError("new_record.id must differ from old_record_id when superseding")

            # Preflight read + validation before mutating either record so failures leave no orphans.
            path, old_current = self._adapter_for(tier).read(old_record_id, layer=layer)

            # Support idempotent replay when the exact supersession already completed.
            if (
                idempotency_key
                and old_current.get("status") == "superseded"
                and old_current.get("record_version") == expected_version + 1
            ):
                new_payload = copy.deepcopy(new_record)
                self._validator.validate_record(new_payload, schema_name)
                cached_new = self._idempotency_for(tier).lookup(
                    f"{idempotency_key}:new", canonical_fingerprint(new_payload)
                )
                if cached_new is not None and cached_new.record_id == new_id:
                    links = self.compiled.list_links_for(old_record_id)
                    existing_link = next(
                        (
                            lnk["id"]
                            for lnk in links
                            if lnk.get("source_id") == new_id
                            and lnk.get("target_id") == old_record_id
                            and lnk.get("link_type") == "supersedes"
                        ),
                        None,
                    )
                    self._audit.record(
                        ctx,
                        operation=MemoryOperation.SUPERSEDE.value,
                        tier=tier.value,
                        record_id=old_record_id,
                        layer=path.rsplit("/", 1)[0] if "/" in path else resource_layer,
                        allowed=True,
                        ok=True,
                        idempotent_replay=True,
                        provenance_summary=f"idempotent_replay=true,superseded_by={new_id}",
                    )
                    return MemoryResponse(
                        ok=True,
                        operation=MemoryOperation.SUPERSEDE,
                        tier=tier,
                        contract_version=self.CONTRACT_VERSION,
                        data=ArchiveResult(
                            record_id=old_record_id,
                            tier=tier,
                            archived_version=int(old_current["record_version"]),
                            superseded_by=new_id,
                            link_id=existing_link,
                        ),
                        idempotent_replay=True,
                    )

            if old_current.get("record_version") != expected_version:
                raise ConcurrencyConflictError(
                    f"Version conflict on {path}: expected v{expected_version}, "
                    f"found v{old_current.get('record_version')}"
                )

            old_updated = copy.deepcopy(old_current)
            old_updated["status"] = "superseded"
            old_updated["updated_at"] = _utc_now_iso()
            old_updated["record_version"] = expected_version + 1
            if schema_name == "memory-compiled-knowledge":
                old_updated["superseded_by"] = new_id
            self._validator.validate_record(old_updated, schema_name)
            self._validator.validate_record(copy.deepcopy(new_record), schema_name)

            write_resp = self.write(
                ctx,
                tier,
                schema_name,
                new_record,
                layer=layer,
                idempotency_key=f"{idempotency_key}:new" if idempotency_key else None,
                provenance=provenance,
            )
            if not write_resp.ok:
                return MemoryResponse(
                    ok=False,
                    operation=MemoryOperation.SUPERSEDE,
                    tier=tier,
                    contract_version=self.CONTRACT_VERSION,
                    error=write_resp.error,
                )

            old_res = self._adapter_for(tier).update(
                schema_name,
                old_record_id,
                old_updated,
                expected_version=expected_version,
                layer=layer,
            )

            link_resp = self.link(
                ctx,
                new_id,
                old_record_id,
                "supersedes",
                idempotency_key=f"{idempotency_key}:link" if idempotency_key else None,
                provenance=provenance
                or self._default_provenance(
                    ctx,
                    old_record_id,
                    path,
                    source_version=old_res.record_version,
                    derivation_type="direct_write",
                ),
            )
            link_id = link_resp.data.record_id if (link_resp.ok and link_resp.data) else None

            self._audit.record(
                ctx,
                operation=MemoryOperation.SUPERSEDE.value,
                tier=tier.value,
                record_id=old_record_id,
                layer=path.rsplit("/", 1)[0] if "/" in path else resource_layer,
                allowed=True,
                ok=True,
                provenance_summary=(
                    f"superseded_by={new_id},link={link_id or '-'},reason={reason[:60]}"
                ),
            )
            return MemoryResponse(
                ok=True,
                operation=MemoryOperation.SUPERSEDE,
                tier=tier,
                contract_version=self.CONTRACT_VERSION,
                data=ArchiveResult(
                    record_id=old_record_id,
                    tier=tier,
                    archived_version=old_res.record_version,
                    superseded_by=new_id,
                    link_id=link_id,
                ),
                provenance=link_resp.provenance,
            )
        except Exception as exc:  # noqa: BLE001
            return self._fail(
                ctx,
                operation=MemoryOperation.SUPERSEDE,
                tier=tier,
                record_id=old_record_id,
                layer=resource_layer,
                allowed=True,
                exc=exc,
            )

    def get_provenance(
        self,
        ctx: ExecutionContext,
        record_id: str,
        *,
        tier: MemoryTier | None = None,
        layer: str | None = None,
    ) -> MemoryResponse[ProvenanceReport]:
        resolved_tier = tier or MemoryTier.AUTHORITATIVE
        resource_layer = layer or resolved_tier.value
        try:
            self._governance.authorize(ctx.agent_id, "read_drive", resource=resource_layer)
        except GovernanceViolationError as exc:
            return self._fail(
                ctx,
                operation=MemoryOperation.PROVENANCE,
                tier=resolved_tier,
                record_id=record_id,
                layer=resource_layer,
                allowed=False,
                exc=exc,
            )

        try:
            path, record = self._adapter_for(resolved_tier).read(record_id, layer=layer)
            entries = _extract_provenance(record)
            if not entries:
                entries = (
                    self._default_provenance(
                        ctx,
                        record_id,
                        path,
                        source_version=record.get("record_version"),
                        content_hash=canonical_fingerprint(record),
                    ),
                )
            links = tuple(self.compiled.list_links_for(record_id))
            history = self._audit.history_for_record(record_id)
            report = ProvenanceReport(
                record_id=record_id,
                tier=resolved_tier,
                path=path,
                entries=entries,
                links=links,
                access_history=history,
            )
            self._audit.record(
                ctx,
                operation=MemoryOperation.PROVENANCE.value,
                tier=resolved_tier.value,
                record_id=record_id,
                layer=path.rsplit("/", 1)[0] if "/" in path else resource_layer,
                allowed=True,
                ok=True,
                provenance_summary=f"entries={len(entries)},links={len(links)},events={len(history)}",
            )
            return MemoryResponse(
                ok=True,
                operation=MemoryOperation.PROVENANCE,
                tier=resolved_tier,
                contract_version=self.CONTRACT_VERSION,
                data=report,
                provenance=entries,
            )
        except Exception as exc:  # noqa: BLE001
            return self._fail(
                ctx,
                operation=MemoryOperation.PROVENANCE,
                tier=resolved_tier,
                record_id=record_id,
                layer=resource_layer,
                allowed=True,
                exc=exc,
            )
