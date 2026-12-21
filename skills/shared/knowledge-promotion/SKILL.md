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
- Provisional finding or staged `PRM-*` promotion proposal (from `OBS-*` records), supporting `EVD-*` refs, duplicate/conflict check summary, and `next_review_date`.

## Outputs
- Validated `knowledge.schema.json` (`KB-*`) record in `02 - Shared Business Knowledge/` (or staged `CHG-*` for protected layers), retaining full `OBS-*`/`PRM-*` provenance.

## Strict Boundaries
- Specialist agents may capture `OBS-*` observations and propose promotions; only `agent-chief-of-staff` approves Category B promotions (`public`/`internal` routine records).
- Material business rules, strategy/governance changes, protected layers, and `restricted`/`owner_only` records require owner-issued hash-bound `APR-*` approval (`scope: observation_promotion`).
- Single positive experiment results must not be promoted into permanent business rules without replication (`min_replications_for_rule: 2`).
