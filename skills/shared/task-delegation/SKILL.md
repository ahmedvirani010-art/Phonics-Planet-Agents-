---
name: task-delegation
version: 1.0.0
scope: orchestrator_only
allowed_agents: [agent-chief-of-staff]
---
# Skill: Task Delegation

## Purpose & Scope
Enable `agent-chief-of-staff` to assign unambiguous, schema-valid `TASK-*` work packages to Phase 1 specialist agents.

## Inputs
- `initiative_id` (`INIT-*`), target specialist `agent_id`, objective, `acceptance_criteria`, dependencies.

## Outputs
- Validated `task.schema.json` (`TASK-*`) record in `03 - Active Initiatives/`.

## Methodology
1. Verify target agent exists in `AGENTS` allowlist and is authorized for the requested work.
2. Attach minimal context package refs (`KB-*`, `DEC-*`) rather than full-Drive dumps.
3. Define measurable `acceptance_criteria` and explicit boundaries.

## Strict Boundaries & Escalation
- Specialist agents must not use this skill to delegate management authority.
- If no specialist matches the requirement, escalate to the Owner (`OWNER ACTION REQUIRED`) rather than spawning unauthorized permanent agents.
