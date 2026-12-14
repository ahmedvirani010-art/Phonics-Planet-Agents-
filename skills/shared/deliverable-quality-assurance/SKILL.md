---
name: deliverable-quality-assurance
version: 1.0.0
scope: orchestrator_only
allowed_agents: [agent-chief-of-staff]
---
# Skill: Deliverable Quality Assurance

## Purpose & Scope
Independent completeness, evidence, and commercial-alignment review of specialist deliverables before Owner presentation or execution.

## Inputs
- Deliverable ref, `TASK-*` acceptance criteria, `EVD-*` / `KB-*` citations, and `QA-*` educational review (if applicable).

## Outputs
- Schema-valid `quality-review.schema.json` (`QA-*`, `review_type: deliverable_qa`) with `pass`, `needs_revision`, or `fail`.

## Strict Boundaries
- An agent must never approve its own material deliverable.
- Any unverified claim or boundary violation triggers `needs_revision` or `fail`.
