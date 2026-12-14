---
name: knowledge-promotion
version: 1.0.0
scope: orchestrator_only
allowed_agents: [agent-chief-of-staff]
---
# Skill: Knowledge Promotion

## Purpose & Scope
Govern Category B promotion of provisional research (`08 - Research and Evidence/`) into authoritative `02 - Shared Business Knowledge/` (`KB-*`).

## Inputs
- Provisional finding, supporting `EVD-*` refs, contrary-evidence check, and `next_review_date`.

## Outputs
- Validated `knowledge.schema.json` (`KB-*`) record in `02 - Shared Business Knowledge/`.

## Strict Boundaries
- Specialist agents may propose promotions; only `agent-chief-of-staff` approves Category B promotions.
- Single positive experiment results must not be promoted into permanent business rules without replication.
