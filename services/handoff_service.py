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

    def validate_handoff(self, handoff: dict[str, Any]) -> dict[str, Any]:
        """Validate schema conformance, registered actors, and separation-of-duties rules."""
        self._validator.validate_record(handoff, "agent-handoff")

        from_agent = handoff["from_agent"]
        to_agent = handoff["to_agent"]

        if not self._registry.is_known_actor(from_agent):
            raise GovernanceViolationError(f"Unknown handoff source agent: '{from_agent}'")
        if not self._registry.is_known_actor(to_agent):
            raise GovernanceViolationError(f"Unknown handoff target agent: '{to_agent}'")
        if from_agent == to_agent:
            raise GovernanceViolationError(
                f"Self-handoff prohibited: '{from_agent}' cannot hand off to itself"
            )

        # Product authoring agent cannot bypass Chief of Staff to self-commission Educational QA
        if (
            from_agent == "agent-product-innovation"
            and to_agent in {"agent-educational-qa", "skill-educational-quality-assurance"}
        ):
            raise GovernanceViolationError(
                "Unauthorized handoff: 'agent-product-innovation' must route Educational QA "
                "through 'agent-chief-of-staff'"
            )

        return handoff
