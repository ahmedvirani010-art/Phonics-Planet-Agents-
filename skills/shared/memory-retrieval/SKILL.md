---
name: memory-retrieval
version: 1.0.0
scope: shared
allowed_agents: [agent-chief-of-staff, agent-customer-intelligence, agent-product-innovation, agent-seo-marketplace, agent-aeo-brand-authority, agent-faceless-marketing, skill-educational-quality-assurance]
---
# Skill: Memory Retrieval

## Purpose & Scope
Retrieve a minimal, task-specific context package from Google Drive (`Phonics Planet OS/`) without loading unrelated history or duplicating completed research.

## Invocation Conditions
Mandatory before starting any `TASK-*` or `INIT-*` assignment.

## Inputs
- `agent_id`, optional `initiative_id` (`INIT-*`), optional `knowledge_ids` (`KB-*`)

## Outputs
- Structured context package (`master_index_version`, active `INIT-*` state, relevant `KB-*` records, applicable `DEC-*` constraints).

## Methodology
1. Fetch `00 - Master Index and Context/Master-Memory-Index.json`.
2. Locate only records relevant to the assigned `TASK-*` and check `validation_status` / `next_review_date`.
3. Flag any `REVIEW DUE`, `DISPUTED`, or `UNVERIFIED` records before relying on them.

## Strict Boundaries & Escalation
- Never load entire Drive folders into context by default.
- If Drive is unavailable (`DriveUnavailableError`), halt execution and escalate—never fabricate context from memory.
