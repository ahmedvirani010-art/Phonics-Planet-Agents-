---
name: initiative-prioritization
version: 1.0.0
scope: orchestrator_only
allowed_agents: [agent-chief-of-staff]
---
# Skill: Initiative Prioritization

## Purpose & Scope
Rank active `INIT-*` records by commercial potential, customer pain severity, implementation effort, and owner-time cost.

## Inputs
- Active `INIT-*` backlog, `05 - Decisions and Approvals/` (including Rejected/Deferred), and `01 - Business Constitution/`.

## Outputs
- Ranked priority queue and `DEC-*` / `INIT-*` status updates (`prioritized` or `deferred`).

## Methodology
1. Deduplicate against existing `INIT-*` and `DEC-*` records.
2. Exclude unknown commercial factors from earned scores (conservative scoring).
3. Enforce a single prioritized execution queue to prevent owner context-switching.

## Strict Boundaries & Escalation
- Never reprioritize away from Constitution rules or owner-mandated holds without owner approval.
