"""Governed memory learning and observation capture pipeline (MEM-06).

Converts completed task/execution observations into reviewable, provenance-tracked
memory updates without automatically treating raw agent output as durable truth.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from collections.abc import Callable
from datetime import datetime
from difflib import SequenceMatcher
from typing import Any, Literal

from core.exceptions import (
    ApprovalError,
    DriveMemoryError,
    ObservationPromotionError,
    PermissionDeniedError,
    PromptInjectionDetectedError,
)
from core.identity import ActorAuthenticator, ActorPrincipal
from core.logging import redact_secrets
from core.timeutil import utc_now_iso as _utc_now_iso
from core.write_policy import WritePolicy
from integrations.google_drive.transport import DriveTransport
from services.approval_service import ApprovalService
from services.graph_memory_service import CONSUMED_APPROVALS_PREFIX, GraphMemoryService
from services.memory_authz import PROPOSE_ACTION, WRITE_ACTION, ListenerMixin, MemoryAuthorizer
from services.memory_taxonomy import (
    ORPHAN_MARKER,
    MemoryTaxonomy,
    canonical_fingerprint,
)
from services.validation_service import ValidationService

OBSERVATIONS_PREFIX = "06 - Performance and Learning/Observations"
PROMOTIONS_PREFIX = "11 - Staging and Review/Observation Promotions"
SHARED_KNOWLEDGE_PREFIX = "02 - Shared Business Knowledge"
STAGING_PREFIX = "11 - Staging and Review"

PROTECTED_TARGET_PREFIXES: tuple[str, ...] = (
    "01 - Business Constitution",
    "05 - Decisions and Approvals",
    "10 - Governance",
    "99 - Archive",
)

NON_AUTHORITATIVE_STATES: frozenset[str] = frozenset(
    {"captured", "candidate", "under_review", "rejected", "deferred", "duplicate"}
)

NEGATION_PAIRS: tuple[tuple[str, str], ...] = (
    ("must", "must not"),
    ("always", "never"),
    ("enable", "disable"),
    ("allow", "block"),
    ("approved", "rejected"),
    ("increase", "decrease"),
)

ReviewDecision = Literal["approved", "rejected", "deferred"]


def _normalize_text(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def _text_similarity(a: str, b: str) -> float:
    na = _normalize_text(a)
    nb = _normalize_text(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    seq_ratio = SequenceMatcher(None, na, nb).ratio()
    ta = set(na.split())
    tb = set(nb.split())
    jaccard = len(ta & tb) / max(1, len(ta | tb))
    return max(seq_ratio, jaccard)


def _has_contradiction(text_a: str, text_b: str) -> bool:
    """Detect deterministic polarity or numeric conflicts between two statements."""
    la = f" {text_a.lower()} "
    lb = f" {text_b.lower()} "
    ta = set(_normalize_text(text_a).split()) - {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "not",
        "must", "never", "always", "should", "can", "will", "use", "only",
    }
    tb = set(_normalize_text(text_b).split()) - {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "not",
        "must", "never", "always", "should", "can", "will", "use", "only",
    }
    shared = ta & tb
    if len(shared) < 2:
        return False

    for pos, neg in NEGATION_PAIRS:
        neg_a, neg_b = f" {neg} " in la, f" {neg} " in lb
        # Strip the negative phrase first so "must not" does not also count as "must".
        pos_a = f" {pos} " in la.replace(f" {neg} ", " ")
        pos_b = f" {pos} " in lb.replace(f" {neg} ", " ")
        if (pos_a and neg_b) or (neg_a and pos_b):
            return True

    # Detect conflicting explicit dollar/numeric amounts on shared topic statements
    prices_a = set(re.findall(r"\$\d+(?:\.\d+)?", text_a))
    prices_b = set(re.findall(r"\$\d+(?:\.\d+)?", text_b))
    return bool(prices_a and prices_b and prices_a != prices_b)


def _sanitize_payload(value: Any, screen: Callable[[str], str]) -> Any:
    """Apply `screen` to every string in a caller-supplied promotion payload."""
    if isinstance(value, str):
        return screen(value)
    if isinstance(value, dict):
        return {k: _sanitize_payload(v, screen) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize_payload(v, screen) for v in value]
    return value


def _payload_statement(payload: dict[str, Any]) -> str:
    return str(payload.get("statement") or payload.get("proposed_replacement") or "")


def proposal_payload_hash(proposal: dict[str, Any]) -> str:
    """Compute canonical SHA-256 hash binding approval to exact promotion proposal content."""
    material = {
        "id": proposal.get("id"),
        "observation_ids": sorted(proposal.get("observation_ids", [])),
        "target_record_type": proposal.get("target_record_type"),
        "target_layer": proposal.get("target_layer"),
        "proposed_payload": proposal.get("proposed_payload"),
        "classification": proposal.get("classification"),
        "required_authority": proposal.get("required_authority"),
        "materiality": proposal.get("materiality"),
        "record_version": proposal.get("record_version", 1),
    }
    encoded = json.dumps(material, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _content_hash(proposal: dict[str, Any]) -> str:
    """What an owner approved, independent of the record version."""
    return proposal_payload_hash({**proposal, "record_version": 0})


class ObservationLearningService(ListenerMixin):
    """Lifecycle-managed pipeline: observation -> candidate -> review -> durable promotion."""

    def __init__(
        self,
        transport: DriveTransport,
        *,
        validator: ValidationService | None = None,
        authorizer: MemoryAuthorizer | None = None,
        approvals: ApprovalService | None = None,
        graph_service: GraphMemoryService | None = None,
        audit_logger: Any = None,
        consistency_coordinator: Any = None,
        taxonomy: MemoryTaxonomy | None = None,
        min_confidence_for_promotion: float = 0.70,
        min_replications_for_rule: int = 2,
        duplicate_similarity_threshold: float = 0.85,
    ) -> None:
        self.transport = transport
        self._validator = validator or ValidationService()
        self.authz = authorizer or MemoryAuthorizer(authenticator=ActorAuthenticator())
        self._approvals = approvals or ApprovalService(validator=self._validator)
        self._graph = graph_service
        self._audit_logger = audit_logger
        self._consistency = consistency_coordinator
        self.taxonomy = taxonomy or self.authz.taxonomy
        self.min_confidence_for_promotion = min_confidence_for_promotion
        self.min_replications_for_rule = min_replications_for_rule
        self.duplicate_similarity_threshold = duplicate_similarity_threshold
        self._listeners: list[Any] = []

    def _run_coordinated(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        fn: Any,
        advance_epoch: bool = False,
        expected_consistency_epoch: int | None = None,
    ) -> Any:
        from services.consistency_service import TransactionCompensationLog

        if self._consistency is not None:
            result, _ = self._consistency.execute_mutation(
                actor_id=actor_id,
                operation=operation,
                resource_type=resource_type,
                resource_id=resource_id,
                classification=classification,
                fn=fn,
                expected_consistency_epoch=expected_consistency_epoch,
                advance_epoch=advance_epoch,
            )
            return result

        lock = getattr(self.transport, "writer_lock", None)
        lease = lock.acquire(actor_id) if lock is not None else None
        tx = TransactionCompensationLog(self.transport)
        try:
            return fn(tx)
        except Exception:
            tx.rollback()
            raise
        finally:
            if lease is not None and lock is not None:
                lock.release(lease.lease_id, holder=actor_id)

    def _audit(
        self,
        *,
        actor_id: str,
        operation: str,
        resource_type: str,
        resource_id: str,
        classification: str,
        result: str,
        reason_code: str,
        source_reference: str = "",
        record_version: int | None = None,
        decision: str = "",
        reviewer_id: str = "",
        approval_id: str = "",
    ) -> None:
        if self._audit_logger is None:
            return
        kwargs: dict[str, Any] = {
            "actor_id": actor_id,
            "operation": operation,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "classification": classification,
            "result": result,
            "reason_code": reason_code,
            "source_reference": source_reference,
            "record_version": record_version,
        }
        # Pass extended MEM-08 fields only if logger accepts them
        try:
            self._audit_logger.log_event(
                **kwargs,
                decision=decision,
                reviewer_id=reviewer_id,
                approval_id=approval_id,
            )
        except TypeError:
            self._audit_logger.log_event(**kwargs)

    def _screen_text(
        self, text: str, source: str, *, actor_id: str, operation: str, classification: str
    ) -> str:
        """Inspect untrusted text through governance, redact secrets, and memory-audit blocks."""
        try:
            return redact_secrets(self.authz.governance.inspect_external_research(text, source))
        except PromptInjectionDetectedError:
            self._audit(
                actor_id=actor_id,
                operation=operation,
                resource_type="external_content",
                resource_id=source,
                classification=classification,
                result="denied",
                reason_code="prompt_injection_detected",
            )
            raise

    def _obs_path(self, obs_id: str) -> str:
        return f"{OBSERVATIONS_PREFIX}/{obs_id}.json"

    def _prm_path(self, prm_id: str) -> str:
        return f"{PROMOTIONS_PREFIX}/{prm_id}.json"

    def _next_id(self, prefix: str, folder: str) -> str:
        existing_nums: list[int] = []
        pattern = re.compile(rf"/{prefix}-([0-9]{{6}})\.json$")
        for path in self.transport.list_paths(f"{folder}/"):
            m = pattern.search(path)
            if m:
                existing_nums.append(int(m.group(1)))
        nxt = max(existing_nums, default=0) + 1
        return f"{prefix}-{nxt:06d}"

    def _find_evidence_classification(self, ref_id: str) -> str | None:
        for layer in (
            "08 - Research and Evidence/Raw Research",
            "02 - Shared Business Knowledge",
            "05 - Decisions and Approvals",
            "09 - Business Deliverables",
        ):
            path = f"{layer}/{ref_id}.json"
            if self.transport.exists(path):
                rec = self.transport.read_json(path)
                cls = rec.get("classification")
                if cls:
                    return str(cls)
        return None

    def _is_protected_target(self, target_layer: str) -> bool:
        norm = target_layer.strip().strip("/")
        return any(norm == p or norm.startswith(f"{p}/") for p in PROTECTED_TARGET_PREFIXES)

    def _required_authority_for(
        self, obs: dict[str, Any], target_layer: str, classification: str
    ) -> str:
        materiality = obs.get("materiality", "routine")
        if (
            materiality in {"material_business_rule", "strategy_or_governance"}
            or self._is_protected_target(target_layer)
            or classification in {"restricted", "owner_only"}
        ):
            return "owner"
        return "agent-chief-of-staff"

    def _list_observations(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for path in sorted(self.transport.list_paths(f"{OBSERVATIONS_PREFIX}/")):
            if path.endswith(".json"):
                record = self.transport.read_json(path)
                if not record.get(ORPHAN_MARKER):
                    results.append(record)
        return results

    def _list_existing_durable_statements(self, reader: Any) -> list[tuple[str, str, str]]:
        """Return (record_id, layer, text) tuples from accessible durable records."""
        items: list[tuple[str, str, str]] = []
        for prefix, layer in (
            (SHARED_KNOWLEDGE_PREFIX, "knowledge"),
            ("05 - Decisions and Approvals", "decision"),
        ):
            for path in self.transport.list_paths(f"{prefix}/"):
                if (
                    "/Compiled Wiki/" in path
                    or "/Compiled Wiki History/" in path
                    or "/Knowledge Graph/" in path
                    or "/Owner Approval Queue/" in path
                    or "/Consumed Approvals/" in path
                    or not path.endswith(".json")
                ):
                    continue
                rec = self.transport.read_json(path)
                cls = rec.get("classification")
                if not cls or not self.authz.can_read(reader, cls):
                    continue
                if rec.get("status") in {"superseded", "archived"}:
                    continue
                rid = str(rec.get("id", ""))
                text = " ".join(
                    str(rec.get(k, "")) for k in ("title", "statement", "summary", "decision") if rec.get(k)
                ).strip()
                if rid and text:
                    items.append((rid, layer, text))
        return items

    # --- Stage 1: Capture observation (transient / non-authoritative) ---

    def capture_observation(
        self,
        *,
        actor: ActorPrincipal,
        observation_type: str,
        title: str,
        summary: str,
        source_task_id: str,
        source_run_id: str,
        confidence: float,
        target_layer: str = SHARED_KNOWLEDGE_PREFIX,
        proposed_memory_category: str | None = None,
        classification: str = "internal",
        evidence_refs: list[str] | None = None,
        related_records: list[str] | None = None,
        materiality: str = "routine",
        observation_id: str | None = None,
        provenance: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Capture an execution observation as a non-authoritative OBS-* record."""
        principal = self.authz.authorize_write(
            actor,
            action="record_observation",
            resource=OBSERVATIONS_PREFIX,
            classification=classification,
        )
        # Treat text as untrusted data and scrub secrets before persistence.
        clean_title, clean_summary = (
            self._screen_text(
                text,
                f"observation:{source_task_id}",
                actor_id=principal.agent_id,
                operation="capture_observation",
                classification=classification,
            )
            for text in (title, summary)
        )
        refs = list(evidence_refs or [])
        cls_candidates = [self.taxonomy.normalize_classification(classification)]
        for ref in refs:
            ref_cls = self._find_evidence_classification(ref)
            if ref_cls is None:
                raise ObservationPromotionError(
                    f"Referenced evidence record not found or missing classification: '{ref}'"
                )
            cls_candidates.append(self.taxonomy.normalize_classification(ref_cls))
        effective_cls = self.taxonomy.most_restrictive(cls_candidates)

        # Ensure caller has clearance for inherited classification
        if not self.authz.can_read(self.authz.reader(principal), effective_cls):
            raise PermissionDeniedError(
                f"Actor '{principal.agent_id}' lacks clearance for inherited classification '{effective_cls}'"
            )

        fingerprint = canonical_fingerprint({"text": _normalize_text(clean_summary)})
        def _persist_capture(tx: Any) -> dict[str, Any]:
            for existing in self._list_observations():
                if (
                    existing.get("source_task_id") == source_task_id
                    and existing.get("source_run_id") == source_run_id
                    and existing.get("statement_fingerprint") == fingerprint
                ):
                    self._audit(
                        actor_id=principal.agent_id,
                        operation="capture_observation",
                        resource_type="observation",
                        resource_id=str(existing["id"]),
                        classification=str(existing["classification"]),
                        result="allowed",
                        reason_code="IDEMPOTENT_REPLAY",
                        source_reference=source_task_id,
                        record_version=int(existing["record_version"]),
                        decision="allowed",
                    )
                    return existing

            now = _utc_now_iso()
            obs_id = observation_id or self._next_id("OBS", OBSERVATIONS_PREFIX)
            path = self._obs_path(obs_id)
            if self.transport.exists(path):
                raise ObservationPromotionError(f"Observation already exists: {obs_id}")

            record: dict[str, Any] = {
                "id": obs_id,
                "schema_version": "1.1.0",
                "title": clean_title[:200],
                "status": "captured",
                "created_at": now,
                "updated_at": now,
                "created_by": principal.agent_id,
                "owner": principal.agent_id,
                "approval_status": "not_required",
                "validation_status": "captured",
                "related_records": list(related_records or []),
                "evidence_refs": refs,
                "record_version": 1,
                "observation_type": observation_type,
                "summary": clean_summary,
                "source_task_id": source_task_id,
                "source_run_id": source_run_id,
                "source_agent": principal.agent_id,
                "observed_at": now,
                "confidence": float(confidence),
                "classification": effective_cls,
                "promotion_state": "captured",
                "target_layer": target_layer,
                "materiality": materiality,
                "replication_count": 1,
                "provenance": list(provenance or []),
                "duplicate_of": None,
                "conflict_ids": [],
                "statement_fingerprint": fingerprint,
                "promoted_record_id": None,
                "deferred_until": None,
            }
            if proposed_memory_category is not None:
                record["proposed_memory_category"] = proposed_memory_category
            self._validator.validate_record(record, "observation")
            tx.write_json(path, record)
            persisted = self.transport.read_json(path)
            if persisted.get("id") != obs_id:
                raise DriveMemoryError(f"Observation write verification failed for {obs_id}")

            self._notify("observation_captured")
            self._audit(
                actor_id=principal.agent_id,
                operation="capture_observation",
                resource_type="observation",
                resource_id=obs_id,
                classification=effective_cls,
                result="allowed",
                reason_code="CAPTURED",
                source_reference=source_task_id,
                record_version=1,
                decision="allowed",
            )
            return persisted

        return self._run_coordinated(
            actor_id=principal.agent_id,
            operation="capture_observation",
            resource_type="observation",
            resource_id=observation_id or source_task_id,
            classification=effective_cls,
            fn=_persist_capture,
            advance_epoch=False,
        )

    # --- Stage 2: Dedupe, conflict check, confidence floor, and candidate staging ---

    def evaluate_candidate(
        self,
        observation_id: str,
        *,
        actor: ActorPrincipal,
        target_record_type: str = "knowledge",
        proposed_payload: dict[str, Any] | None = None,
        retrieval_service: Any = None,
    ) -> dict[str, Any]:
        """Run duplicate/conflict checks and either keep candidate, block, or stage PRM-*."""
        principal = self.authz.authorize_write(
            actor, action=PROPOSE_ACTION, resource=PROMOTIONS_PREFIX
        )
        obs_path = self._obs_path(observation_id)
        if not self.transport.exists(obs_path):
            raise FileNotFoundError(f"Observation not found: {observation_id}")

        initial_obs = self.transport.read_json(obs_path)
        reader = self.authz.reader(principal)
        if not self.authz.can_read(reader, initial_obs["classification"]):
            raise PermissionDeniedError(f"Access denied to observation {observation_id}")

        def _evaluate_tx(tx: Any) -> dict[str, Any]:
            obs = self.transport.read_json(obs_path)
            if obs.get(ORPHAN_MARKER):
                raise ObservationPromotionError(
                    f"Cannot evaluate {observation_id}: its capture was rolled back"
                )
            state = str(obs.get("promotion_state", ""))
            if state in {"under_review", "approved", "rejected", "promoted"}:
                raise ObservationPromotionError(
                    f"Cannot re-evaluate {observation_id}: promotion_state is '{state}'"
                )
            summary = str(obs["summary"])
            now = _utc_now_iso()

            payload = {
                "category": obs.get("proposed_memory_category") or "product_intelligence",
                "statement": summary,
                "confidence_level": "high" if float(obs["confidence"]) >= 0.85 else "medium",
                "validation_status": "validated",
                "next_review_date": "2027-03-31",
                "classification": obs["classification"],
                **_sanitize_payload(
                    proposed_payload or {},
                    lambda text: self._screen_text(
                        text,
                        f"promotion:{observation_id}",
                        actor_id=principal.agent_id,
                        operation="evaluate_candidate",
                        classification=str(obs["classification"]),
                    ),
                ),
            }
            # Check the text that would actually be persisted, not only the observation.
            checked_texts = list(dict.fromkeys(t for t in (summary, _payload_statement(payload)) if t))

            # Optionally enrich lookup candidates via MEM-05 HybridRetrievalService
            durable_statements = self._list_existing_durable_statements(reader)
            if retrieval_service is not None:
                from services.memory_service import RetrievalRequest

                resp = retrieval_service.retrieve(
                    RetrievalRequest(query=summary, max_results=10), caller=principal
                )
                seen_ids = {rid for rid, _, _ in durable_statements}
                for item in resp.results:
                    if item.record_id not in seen_ids and item.source_layer in {
                        "knowledge",
                        "decision",
                        "wiki",
                    }:
                        durable_statements.append(
                            (
                                item.record_id,
                                item.source_layer,
                                f"{item.title} {item.summary}".strip(),
                            )
                        )

            # 1. Duplicate check against existing durable records & prior observations
            duplicate_of: str | None = None
            for rid, _, text in durable_statements:
                if any(
                    _text_similarity(t, text) >= self.duplicate_similarity_threshold
                    for t in checked_texts
                ):
                    duplicate_of = rid
                    break

            prior_replications = 1
            for other in self._list_observations():
                if other["id"] == observation_id:
                    continue
                if other.get("promotion_state") in {"rejected"}:
                    continue
                if (
                    _text_similarity(summary, str(other.get("summary", "")))
                    >= self.duplicate_similarity_threshold
                ):
                    if duplicate_of is None:
                        duplicate_of = other["id"]
                    if other.get("source_task_id") != obs.get("source_task_id"):
                        prior_replications += 1

            # 2. Contradiction / conflict check against durable records
            conflict_ids: list[str] = list(obs.get("conflict_ids", []))
            conflicting_targets: list[str] = []
            for rid, _, text in durable_statements:
                if any(_has_contradiction(t, text) for t in checked_texts):
                    conflicting_targets.append(rid)
                    if self._graph is not None:
                        cnf_id = f"CNF-{uuid.uuid4().hex[:8].upper()}"
                        tx.capture_pre_image(
                            f"02 - Shared Business Knowledge/Knowledge Graph/Conflicts/{cnf_id}.json"
                        )
                        self._graph.record_conflict(
                            conflict_id=cnf_id,
                            target_id=rid,
                            competing_claim_ids=[observation_id, rid],
                            summary=f"Observation {observation_id} conflicts with durable record {rid}.",
                            actor=principal,
                        )
                        conflict_ids.append(cnf_id)

            updated_obs = dict(obs)
            updated_obs["updated_at"] = now
            updated_obs["record_version"] = int(obs["record_version"]) + 1
            updated_obs["replication_count"] = max(
                int(obs.get("replication_count", 1)), prior_replications
            )
            updated_obs["conflict_ids"] = list(dict.fromkeys(conflict_ids))

            has_evidence = len(obs.get("evidence_refs", [])) > 0
            meets_confidence = float(obs["confidence"]) >= self.min_confidence_for_promotion
            is_rule = (
                obs.get("materiality") in {"material_business_rule", "strategy_or_governance"}
                or obs.get("observation_type") in {"process_improvement", "recurring_preference"}
            )
            meets_replication = (not is_rule) or (
                updated_obs["replication_count"] >= self.min_replications_for_rule
            )

            if (
                duplicate_of
                and duplicate_of.startswith(("KB-", "DEC-", "PAGE-"))
                and not conflicting_targets
            ):
                updated_obs["promotion_state"] = "duplicate"
                updated_obs["status"] = "duplicate"
                updated_obs["duplicate_of"] = duplicate_of
                self._validator.validate_record(updated_obs, "observation")
                tx.write_json(obs_path, updated_obs)
                self._audit(
                    actor_id=principal.agent_id,
                    operation="evaluate_observation",
                    resource_type="observation",
                    resource_id=observation_id,
                    classification=updated_obs["classification"],
                    result="allowed",
                    reason_code="DUPLICATE_DETECTED",
                    source_reference=duplicate_of,
                    record_version=updated_obs["record_version"],
                    decision="deferred",
                )
                return {
                    "outcome": "duplicate",
                    "observation": updated_obs,
                    "proposal": None,
                    "duplicate_of": duplicate_of,
                    "conflict_ids": updated_obs["conflict_ids"],
                }

            if conflicting_targets:
                updated_obs["promotion_state"] = "candidate"
                updated_obs["status"] = "candidate"
                updated_obs["validation_status"] = "disputed"
                self._validator.validate_record(updated_obs, "observation")
                tx.write_json(obs_path, updated_obs)
                self._audit(
                    actor_id=principal.agent_id,
                    operation="evaluate_observation",
                    resource_type="observation",
                    resource_id=observation_id,
                    classification=updated_obs["classification"],
                    result="denied",
                    reason_code="CONFLICT_BLOCKED",
                    source_reference=",".join(conflicting_targets),
                    record_version=updated_obs["record_version"],
                    decision="routed_for_review",
                )
                return {
                    "outcome": "conflict",
                    "observation": updated_obs,
                    "proposal": None,
                    "conflicting_targets": conflicting_targets,
                    "conflict_ids": updated_obs["conflict_ids"],
                }

            if (
                obs["observation_type"] == "unresolved_question"
                or not meets_confidence
                or not has_evidence
                or not meets_replication
            ):
                updated_obs["promotion_state"] = "candidate"
                updated_obs["status"] = "candidate"
                updated_obs["validation_status"] = "provisional"
                self._validator.validate_record(updated_obs, "observation")
                tx.write_json(obs_path, updated_obs)
                reason = (
                    "UNRESOLVED_QUESTION"
                    if obs["observation_type"] == "unresolved_question"
                    else "LOW_CONFIDENCE"
                    if not meets_confidence
                    else "MISSING_EVIDENCE"
                    if not has_evidence
                    else "INSUFFICIENT_REPLICATION"
                )
                self._audit(
                    actor_id=principal.agent_id,
                    operation="evaluate_observation",
                    resource_type="observation",
                    resource_id=observation_id,
                    classification=updated_obs["classification"],
                    result="allowed",
                    reason_code=reason,
                    record_version=updated_obs["record_version"],
                    decision="deferred",
                )
                return {
                    "outcome": "candidate",
                    "reason": reason,
                    "observation": updated_obs,
                    "proposal": None,
                }

            target_layer = str(obs["target_layer"])
            required_authority = self._required_authority_for(
                updated_obs, target_layer, updated_obs["classification"]
            )
            prm_id = self._next_id("PRM", PROMOTIONS_PREFIX)
            proposal: dict[str, Any] = {
                "id": prm_id,
                "schema_version": "1.0.0",
                "title": f"Promote {observation_id}: {obs['title']}"[:200],
                "status": "proposed",
                "created_at": now,
                "updated_at": now,
                "created_by": principal.agent_id,
                "owner": required_authority,
                "approval_status": "pending",
                "validation_status": "under_review",
                "related_records": [observation_id, *obs.get("related_records", [])],
                "evidence_refs": list(obs.get("evidence_refs", [])),
                "record_version": 1,
                "observation_ids": [observation_id],
                "target_record_type": target_record_type,
                "target_layer": target_layer,
                "proposed_payload": payload,
                "classification": obs["classification"],
                "required_authority": required_authority,
                "materiality": obs.get("materiality", "routine"),
                "duplicate_check_summary": (
                    f"Checked {len(durable_statements)} accessible durable record(s); no duplicate found."
                ),
                "conflict_check_summary": (
                    f"Checked {len(durable_statements)} durable record(s) with source-authority precedence; no conflict detected."
                ),
                "payload_hash": "",
                "approval_id": None,
                "promoted_record_id": None,
                "deferred_until": None,
            }
            proposal["payload_hash"] = proposal_payload_hash(proposal)
            self._validator.validate_record(proposal, "promotion-proposal")
            tx.write_json(self._prm_path(prm_id), proposal)

            updated_obs["promotion_state"] = "under_review"
            updated_obs["status"] = "under_review"
            self._validator.validate_record(updated_obs, "observation")
            tx.write_json(obs_path, updated_obs)
            self._notify("observation_staged")
            self._audit(
                actor_id=principal.agent_id,
                operation="stage_promotion",
                resource_type="promotion_proposal",
                resource_id=prm_id,
                classification=proposal["classification"],
                result="allowed",
                reason_code="STAGED_FOR_REVIEW",
                source_reference=observation_id,
                record_version=1,
                decision="routed_for_review",
            )
            return {
                "outcome": "staged",
                "observation": updated_obs,
                "proposal": proposal,
            }

        return self._run_coordinated(
            actor_id=principal.agent_id,
            operation="evaluate_observation",
            resource_type="observation",
            resource_id=observation_id,
            classification=str(initial_obs["classification"]),
            fn=_evaluate_tx,
            advance_epoch=False,
        )

    # --- Stage 3: Human / delegated review gate (approve / reject / defer) ---

    def review_promotion(
        self,
        proposal_id: str,
        *,
        decision: ReviewDecision,
        actor: ActorPrincipal,
        notes: str,
        approval_record: dict[str, Any] | None = None,
        deferred_until: str | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Review a staged PRM-* proposal enforcing Level 2 (CoS) vs Level 3 (Owner APR-*)."""
        principal = self.authz.authenticator.verify(actor, now=now)
        prm_path = self._prm_path(proposal_id)
        if not self.transport.exists(prm_path):
            raise FileNotFoundError(f"Promotion proposal not found: {proposal_id}")
        initial_proposal = self.transport.read_json(prm_path)

        required_authority = str(initial_proposal["required_authority"])
        if principal.agent_id not in {"owner", "agent-chief-of-staff"}:
            raise PermissionDeniedError(
                f"Agent '{principal.agent_id}' cannot review promotion proposals (requires {required_authority})"
            )
        if required_authority == "owner" and principal.agent_id != "owner":
            raise PermissionDeniedError(
                f"Promotion proposal {proposal_id} is material/protected and requires owner approval"
            )

        def _review_tx(tx: Any) -> dict[str, Any]:
            proposal = self.transport.read_json(prm_path)
            if (
                approval_record
                and approval_record.get("id")
                and self.transport.exists(
                    f"{CONSUMED_APPROVALS_PREFIX}/{approval_record['id']}.json"
                )
            ):
                raise ObservationPromotionError(
                    f"Approval replay rejected: {approval_record['id']} has already been consumed"
                )
            if proposal.get("status") not in {"proposed", "deferred"}:
                raise ObservationPromotionError(
                    f"Cannot review {proposal_id}: status is '{proposal.get('status')}'"
                )
            verified_approval_id: str | None = None
            if decision == "approved" and required_authority == "owner":
                expected_hash = proposal_payload_hash(proposal)
                if proposal.get("payload_hash") != expected_hash:
                    raise ObservationPromotionError(
                        f"Promotion proposal {proposal_id} payload hash mismatch; re-stage before approving"
                    )
                try:
                    verified = self._approvals.verify_approval(
                        approval_record,
                        required_scope="observation_promotion",
                        target_record_id=proposal_id,
                        target_version=int(proposal["record_version"]),
                        required_authority="owner",
                        required_payload_hash=expected_hash,
                        now=now,
                    )
                except ApprovalError as exc:
                    raise ObservationPromotionError(str(exc)) from exc
                verified_approval_id = str(verified["id"])
                consumed_path = f"{CONSUMED_APPROVALS_PREFIX}/{verified_approval_id}.json"
                if self.transport.exists(consumed_path):
                    raise ObservationPromotionError(
                        f"Approval replay rejected: {verified_approval_id} has already been consumed"
                    )
                tx.write_json(
                    consumed_path,
                    {
                        "approval_id": verified_approval_id,
                        "proposal_id": proposal_id,
                        "content_hash": _content_hash(proposal),
                        "consumed_at": _utc_now_iso(),
                        "consumed_by": principal.agent_id,
                    },
                )

            ts = _utc_now_iso()
            updated = dict(proposal)
            updated["status"] = decision
            updated["approval_status"] = decision
            updated["validation_status"] = (
                "validated"
                if decision == "approved"
                else "rejected"
                if decision == "rejected"
                else "under_review"
            )
            updated["reviewer"] = principal.agent_id
            updated["review_decision_notes"] = redact_secrets(notes)
            updated["approval_id"] = verified_approval_id
            updated["deferred_until"] = deferred_until
            updated["updated_at"] = ts
            updated["record_version"] = int(proposal["record_version"]) + 1
            updated["payload_hash"] = proposal_payload_hash(updated)
            self._validator.validate_record(updated, "promotion-proposal")
            tx.write_json(prm_path, updated)

            for obs_id in proposal["observation_ids"]:
                obs_path = self._obs_path(obs_id)
                if self.transport.exists(obs_path):
                    obs = self.transport.read_json(obs_path)
                    obs["promotion_state"] = decision
                    obs["status"] = decision
                    obs["reviewer"] = principal.agent_id
                    obs["review_decision_notes"] = redact_secrets(notes)
                    obs["deferred_until"] = deferred_until
                    obs["updated_at"] = ts
                    obs["record_version"] = int(obs["record_version"]) + 1
                    if decision == "rejected":
                        obs["validation_status"] = "rejected"
                    self._validator.validate_record(obs, "observation")
                    tx.write_json(obs_path, obs)

            self._notify(f"promotion_{decision}")
            self._audit(
                actor_id=principal.agent_id,
                operation="review_promotion",
                resource_type="promotion_proposal",
                resource_id=proposal_id,
                classification=updated["classification"],
                result="allowed",
                reason_code=f"PROMOTION_{decision.upper()}",
                source_reference=",".join(proposal["observation_ids"]),
                record_version=updated["record_version"],
                decision=decision,
                reviewer_id=principal.agent_id,
                approval_id=verified_approval_id or "",
            )
            return updated

        return self._run_coordinated(
            actor_id=principal.agent_id,
            operation="review_promotion",
            resource_type="promotion_proposal",
            resource_id=proposal_id,
            classification=str(initial_proposal["classification"]),
            fn=_review_tx,
            advance_epoch=False,
        )

    # --- Stage 4: Promote approved proposal to durable memory ---

    def promote_approved_proposal(
        self,
        proposal_id: str,
        *,
        actor: ActorPrincipal,
        expected_consistency_epoch: int | None = None,
    ) -> dict[str, Any]:
        """Promote an approved PRM-* proposal into durable memory with full provenance & compensation."""
        principal = self.authz.authorize_write(
            actor, action=WRITE_ACTION, resource=SHARED_KNOWLEDGE_PREFIX
        )
        prm_path = self._prm_path(proposal_id)
        if not self.transport.exists(prm_path):
            raise FileNotFoundError(f"Promotion proposal not found: {proposal_id}")
        initial_proposal = self.transport.read_json(prm_path)

        def _promote_tx(tx: Any) -> dict[str, Any]:
            proposal = self.transport.read_json(prm_path)
            if proposal.get("status") != "approved":
                raise ObservationPromotionError(
                    f"Cannot promote {proposal_id}: status is '{proposal.get('status')}', expected 'approved'"
                )
            if proposal.get("payload_hash") != proposal_payload_hash(proposal):
                raise ObservationPromotionError(
                    f"Cannot promote {proposal_id}: payload hash mismatch (stale or modified proposal)"
                )
            if proposal.get("required_authority") == "owner" and not proposal.get("approval_id"):
                raise ObservationPromotionError(
                    f"Cannot promote {proposal_id}: missing verified owner approval_id"
                )
            if proposal.get("required_authority") == "owner":
                # Only review_promotion writes this, after verifying the signature.
                used = f"{CONSUMED_APPROVALS_PREFIX}/{proposal['approval_id']}.json"
                marker = self.transport.read_json(used) if self.transport.exists(used) else {}
                if (marker.get("proposal_id"), marker.get("content_hash")) != (
                    proposal_id,
                    _content_hash(proposal),
                ):
                    raise ObservationPromotionError(
                        f"Cannot promote {proposal_id}: owner approval was never verified"
                    )

            ts = _utc_now_iso()
            target_type = str(proposal["target_record_type"])
            obs_records = [
                self.transport.read_json(self._obs_path(oid))
                for oid in proposal["observation_ids"]
                if self.transport.exists(self._obs_path(oid))
            ]
            for obs in obs_records:
                for cnf_id in obs.get("conflict_ids", []):
                    cnf_path = f"02 - Shared Business Knowledge/Knowledge Graph/Conflicts/{cnf_id}.json"
                    if self.transport.exists(cnf_path):
                        cnf = self.transport.read_json(cnf_path)
                        if cnf.get("status") in {"open", "under_review", "escalated"}:
                            raise ObservationPromotionError(
                                f"Cannot promote {proposal_id}: unresolved conflict {cnf_id} on {obs['id']}"
                            )
            # Never write directly to protected layers; always emit a CHG-* proposal instead.
            if target_type == "change_proposal" or self._is_protected_target(
                str(proposal["target_layer"])
            ):
                chg_id = self._next_id("CHG", STAGING_PREFIX)
                chg_rec: dict[str, Any] = {
                    "id": chg_id,
                    "schema_version": "1.0.0",
                    "title": proposal["title"],
                    "status": "proposed",
                    "created_at": ts,
                    "updated_at": ts,
                    "created_by": principal.agent_id,
                    "owner": "owner",
                    "approval_status": "pending",
                    "validation_status": "under_review",
                    "related_records": [proposal_id, *proposal["observation_ids"]],
                    "evidence_refs": list(proposal.get("evidence_refs", [])),
                    "record_version": 1,
                    "affected_layer": proposal["target_layer"],
                    "target_file_id": str(
                        proposal["proposed_payload"].get("target_file_id", "pending")
                    ),
                    "current_version": int(proposal["proposed_payload"].get("current_version", 1)),
                    "existing_information": str(
                        proposal["proposed_payload"].get("existing_information", "See target record.")
                    ),
                    "proposed_replacement": str(
                        proposal["proposed_payload"].get(
                            "proposed_replacement",
                            proposal["proposed_payload"].get("statement", ""),
                        )
                    ),
                    "reason": f"Promoted from {proposal_id} ({', '.join(proposal['observation_ids'])})",
                    "required_authority": "owner",
                }
                self._validator.validate_record(chg_rec, "change-proposal")
                out_path = f"{STAGING_PREFIX}/{chg_id}.json"
                tx.write_json(out_path, chg_rec)
                promoted_id = chg_id
                promoted_rec = chg_rec
            else:
                kb_id = self._next_id("KB", SHARED_KNOWLEDGE_PREFIX)
                src_obs = obs_records[0] if obs_records else {}
                payload = dict(proposal["proposed_payload"])
                statement = str(payload.get("statement", src_obs.get("summary", "")))
                # Durable memory may have changed since review; never name the other record.
                for _, _, text in self._list_existing_durable_statements(self.authz.system_reader):
                    if _has_contradiction(statement, text):
                        raise ObservationPromotionError(
                            f"Cannot promote {proposal_id}: conflict with durable memory"
                        )
                kb_rec: dict[str, Any] = {
                    "id": kb_id,
                    "schema_version": "1.1.0",
                    "title": proposal["title"][:200],
                    "status": "active",
                    "created_at": ts,
                    "updated_at": ts,
                    "created_by": principal.agent_id,
                    "owner": str(proposal["required_authority"]),
                    "approval_status": "approved",
                    "validation_status": str(payload.get("validation_status", "validated")),
                    "related_records": [proposal_id, *proposal["observation_ids"]],
                    "evidence_refs": list(proposal.get("evidence_refs", [])),
                    "record_version": 1,
                    "category": str(payload.get("category", "product_intelligence")),
                    "statement": str(payload.get("statement", src_obs.get("summary", ""))),
                    "confidence_level": str(payload.get("confidence_level", "medium")),
                    "next_review_date": str(payload.get("next_review_date", "2027-03-31")),
                    "classification": str(proposal["classification"]),
                    "provenance": [
                        {
                            "source_record_id": obs_id,
                            "source_task_id": src_obs.get("source_task_id", ""),
                            "source_run_id": src_obs.get("source_run_id", ""),
                            "source_agent": src_obs.get("source_agent", ""),
                            "promotion_proposal_id": proposal_id,
                            "reviewer": proposal.get("reviewer"),
                            "approval_id": proposal.get("approval_id"),
                            "recorded_at": ts,
                        }
                        for obs_id in proposal["observation_ids"]
                    ],
                }
                self._validator.validate_record(kb_rec, "knowledge")
                out_path = f"{SHARED_KNOWLEDGE_PREFIX}/{kb_id}.json"
                # An owner-approved proposal carries the owner's authority; any other, the promoter's.
                authority = (
                    "owner" if proposal["required_authority"] == "owner" else principal.agent_id
                )
                WritePolicy(self.transport).check(
                    authority, out_path, record=kb_rec, schema_name="knowledge"
                )
                tx.write_json(out_path, kb_rec)
                promoted_id = kb_id
                promoted_rec = kb_rec

            # Mark proposal & observations as promoted inside the same compensated transaction
            proposal["status"] = "promoted"
            proposal["promoted_record_id"] = promoted_id
            proposal["updated_at"] = ts
            proposal["record_version"] = int(proposal["record_version"]) + 1
            proposal["payload_hash"] = proposal_payload_hash(proposal)
            self._validator.validate_record(proposal, "promotion-proposal")
            tx.write_json(prm_path, proposal)

            for obs in obs_records:
                obs["promotion_state"] = "promoted"
                obs["status"] = "promoted"
                obs["promoted_record_id"] = promoted_id
                obs["updated_at"] = ts
                obs["record_version"] = int(obs["record_version"]) + 1
                self._validator.validate_record(obs, "observation")
                tx.write_json(self._obs_path(obs["id"]), obs)

            return {
                "promoted_record_id": promoted_id,
                "promoted_record": promoted_rec,
                "proposal": proposal,
            }

        outcome = self._run_coordinated(
            actor_id=principal.agent_id,
            operation="promote_observation",
            resource_type="promotion_proposal",
            resource_id=proposal_id,
            classification=str(initial_proposal["classification"]),
            fn=_promote_tx,
            advance_epoch=True,
            expected_consistency_epoch=expected_consistency_epoch,
        )
        promoted_id = str(outcome["promoted_record_id"])
        final_proposal = outcome["proposal"]
        self._notify("observation_promoted")
        self._audit(
            actor_id=principal.agent_id,
            operation="promote_observation",
            resource_type="knowledge" if promoted_id.startswith("KB-") else "change_proposal",
            resource_id=promoted_id,
            classification=final_proposal["classification"],
            result="allowed",
            reason_code="PROMOTED",
            source_reference=f"{proposal_id}:{','.join(final_proposal['observation_ids'])}",
            record_version=1,
            decision="approved",
            reviewer_id=str(final_proposal.get("reviewer") or ""),
            approval_id=str(final_proposal.get("approval_id") or ""),
        )
        return outcome
