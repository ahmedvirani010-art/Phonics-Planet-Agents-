"""Structured agent-to-agent handoff validation and boundary enforcement."""

from __future__ import annotations

from typing import Any

from core.agent_registry import AgentRegistry
from core.exceptions import GovernanceViolationError
from services.validation_service import ValidationService


class HandoffService:
    """Validates HOF-* handoffs against schema, agent registry, and specialist boundaries."""

    def __init__(
        self,
        *,
        registry: AgentRegistry | None = None,
        validator: ValidationService | None = None,
    ) -> None:
        self._registry = registry or AgentRegistry.from_directory()
        self._validator = validator or ValidationService()

    def validate_handoff(
        self,
        handoff: dict[str, Any],
        *,
        memory_service: Any = None,
        caller: Any = None,
    ) -> dict[str, Any]:
        """Validate schema conformance, registered actors, separation-of-duties, and canonical refs."""
        self._validator.validate_record(handoff, "agent-handoff")

        from_agent = handoff["from_agent"]
        to_agent = handoff["to_agent"]

        if not self._registry.is_known_actor(from_agent):
            raise GovernanceViolationError(f"Unknown handoff source agent: '{from_agent}'")
        if not self._registry.is_known_actor(to_agent):
            raise GovernanceViolationError(f"Unknown handoff target agent: '{to_agent}'")
        for actor in (from_agent, to_agent):
            if not self._registry.is_invocable(actor):
                raise GovernanceViolationError(f"Handoff involves inactive agent: '{actor}'")
        if from_agent == to_agent:
            raise GovernanceViolationError(
                f"Self-handoff prohibited: '{from_agent}' cannot hand off to itself"
            )

        # Product authoring agent cannot bypass Chief of Staff to self-commission Educational QA
        if (
            from_agent == "agent-product-innovation"
            and to_agent == "skill-educational-quality-assurance"
        ):
            raise GovernanceViolationError(
                "Unauthorized handoff: 'agent-product-innovation' must route Educational QA "
                "through 'agent-chief-of-staff'"
            )

        if memory_service is not None:
            from core.exceptions import CanonicalReferenceError
            from services.canonical_registry import CanonicalRegistry

            registry = CanonicalRegistry.from_yaml()
            ack_blob = " ".join(
                [
                    " ".join(str(g) for g in handoff.get("open_gaps", [])),
                    str(handoff.get("reversal_condition", "")),
                ]
            ).lower()
            refs = list(dict.fromkeys([*handoff.get("related_records", []), *handoff.get("evidence_refs", [])]))
            for ref in refs:
                if not registry.validate_format(ref):
                    raise CanonicalReferenceError(f"Invalid canonical reference format in handoff: '{ref}'")
                status = registry.resolve_ref(ref, memory_service=memory_service, caller=caller)
                if status.warning_code == "SUPERSEDED_INSTRUCTION" and ref.lower() not in ack_blob:
                    raise CanonicalReferenceError(
                        f"Handoff references superseded instruction '{ref}' without acknowledging it in open_gaps or reversal_condition"
                    )
            try:
                memory_service.audit.log_event(
                    actor_id=from_agent,
                    operation="validate_handoff",
                    resource_type="agent_handoff",
                    resource_id=str(handoff.get("id", "")),
                    classification="internal",
                    result="allowed",
                    reason_code="HANDOFF_VALIDATED",
                    decision="allowed",
                    source_reference=",".join(refs),
                )
            except TypeError:
                memory_service.audit.log_event(
                    actor_id=from_agent,
                    operation="validate_handoff",
                    resource_type="agent_handoff",
                    resource_id=str(handoff.get("id", "")),
                    classification="internal",
                    result="allowed",
                    reason_code="HANDOFF_VALIDATED",
                    source_reference=",".join(refs),
                )

        return handoff
