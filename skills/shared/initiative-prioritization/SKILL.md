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

## Scoring Weights (Conservative — Unknown Factors = 0)
| Factor | Weight | Guidance |
| :--- | :--- | :--- |
| Commercial potential | 35% | Evidence-backed Etsy demand, margin, bundle leverage |
| Customer pain severity | 30% | Frequency and urgency across homeschool parents, teachers, and tutors |
| Low owner-time cost | 20% | Higher score for lower owner review/execution hours |
| Low implementation effort | 15% | Faster build path within Phase 1 capabilities (Etsy SEO + AEO) |

## Methodology
1. Deduplicate against existing `INIT-*` and `DEC-*` records.
2. Exclude unknown commercial factors from earned scores (conservative scoring: unknown = 0).
3. Rank initiatives with the weighted rubric above and enforce a single prioritized execution queue to prevent owner context-switching.

## Strict Boundaries & Escalation
- Never reprioritize away from Constitution rules or owner-mandated holds without owner approval.
