---
name: memory-handoff
version: 1.0.0
scope: shared
allowed_agents: [agent-chief-of-staff, agent-customer-intelligence, agent-product-innovation, agent-seo-marketplace, agent-aeo-brand-authority, agent-faceless-marketing]
---
# Skill: Memory Handoff

## Purpose & Scope
Persist task deliverables, update `INIT-*`/`TASK-*` state, verify writes, and emit a schema-valid `HOF-*` handoff record.

## Invocation Conditions
Mandatory before marking any significant `TASK-*` complete.

## Inputs
- `from_agent`, `to_agent`, `initiative_id`, `task_id`, `outcome_summary`, `deliverable_refs`, `evidence_refs`, `open_gaps`, `exit_test`

## Outputs
- Verified Google Drive writes (`verify_write == True`) and a validated `agent-handoff.schema.json` (`HOF-*`) record.

## Methodology
1. Save deliverables to the authorized Drive layer (`08 - Research and Evidence/` or `09 - Business Deliverables/`).
2. Update `03 - Active Initiatives/` with `expected_version` concurrency check.
3. Create and validate `HOF-*` record (including canonical ID format checks and acknowledging any superseded instructions in `open_gaps` or `reversal_condition`).
4. Run `verify_write` on all persisted records.

## Strict Boundaries & Escalation
- Never mark a task complete if `verify_write` fails or Drive is unreachable; save a local checkpoint and mark `pending_sync`.
- Never silently pass superseded decisions/instructions in `related_records` or `evidence_refs`.
