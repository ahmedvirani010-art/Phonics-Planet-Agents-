# 05 — Migration matrix

**Owner:** business owner.

**PROPOSED. No migration has been performed.** Set: [01](./01-source-material-digestion.md) · [02](./02-existing-system-inventory.md) · [03](./03-current-vs-target-comparison.md) · [04](./04-consistency-and-conflict-register.md) · [06](./06-integration-roadmap.md) · [07](./07-owner-decisions-and-open-questions.md) · [08](./08-source-and-evidence-index.md)

Classes: **A** new, **B** modify, **C** migrate, **D** deprecate, **E** retain, **F** owner decision.

## 1. Agents

| Current | Target | Class | Status change | Records and memory | Depends |
|---|---|---|---|---|---|
| `agent-chief-of-staff` | same | B | stays active | keep | Q-03 |
| `agent-customer-intelligence` | same, under Director | B | stays active | keep | AH-008 |
| `agent-product-innovation` | `agent-opportunity-intelligence`, `agent-instructional-intelligence`, `agent-product-architect` | C then D | deprecated at switch-over | old ID stays valid for reading old records; working memory read-only | Q-03 |
| `agent-seo-marketplace` | `agent-seo-aeo-listing-optimizer` | C then D | deprecated | same | Q-19 |
| `agent-aeo-brand-authority` | `agent-seo-aeo-listing-optimizer` | C then D | deprecated | same | Q-19 |
| `agent-faceless-marketing` | `agent-content-distribution` (planned) | C then D | deprecated | same | Q-19 |
| `skill-educational-quality-assurance` (actor) | `agent-independent-qa` | C | actor deprecated; skill kept | old QA records stay valid | Q-04 |
| - | `agent-product-director` | A | active | new working folder | Q-03 |
| - | `agent-independent-qa` | A | active | new working folder | Q-04 |
| - | `agent-opportunity-intelligence`, `agent-instructional-intelligence`, `agent-product-architect`, `agent-performance-analyst` | A | active | new working folders | Q-03 |
| - | `agent-development` | A | planned | none until activated | Q-03 |

Deprecation evidence required before D: successor registered; every duty mapped ([03](./03-current-vs-target-comparison.md) §4); no live `TASK` or `HOF` assigned to the old ID. The last item needs a Drive read and is **Unverified**.

The old ID must remain in the schema enum and read paths. Removing it invalidates history. A deprecated agent may not be referenced by skills or pipeline, so every reference moves in the same change.

## 2. Skills

| Skill | Class | Target holders | Risk |
|---|---|---|---|
| `memory-retrieval`, `memory-handoff`, `evidence-validation`, `approval-verification`, `decision-proposal` | B | all roles that declare them, QA included | over-grant if added blindly |
| `task-delegation` | B | CoS; Director through a scoped variant | authority bleed |
| `controlled-pilot-assurance`, `deliverable-quality-assurance`, `initiative-prioritization`, `knowledge-promotion`, `memory-health-review`, `weekly-executive-review` | E | CoS | - |
| `customer-intelligence-research` | E | Customer Intelligence | trigger wording |
| `product-opportunity-and-va-specification` | B, F | Opportunity, Instructional, Architect | two writers; VA wording |
| `marketplace-listing-optimization` | B | SEO-AEO-Listing | channel wording |
| `aeo-community-authority` | B | SEO-AEO-Listing | community drafts unnamed |
| `faceless-marketing-campaigns` | E, F | Content Distribution (planned) | orphaned in Phase 1 |
| `educational-quality-assurance` | B | Independent QA | must stay CoS-commissioned |
| Director delegation variant | A | Director | - |
| Performance review method | F | Performance Analyst | role has no specialist skill |

## 3. Workflows

| Component | Class | Change | Upstream | Downstream |
|---|---|---|---|---|
| Pipeline stages 1–4 | B | reorder, new owners, split 3 | Q-07, Q-08 | engine, validator, runner, tests |
| Stage 5 QA | B | new owner | Q-04 | runner check |
| Stages 6, 7 | B | one owner | Q-07 | 8b inputs |
| Stage 8 | B | optional in Phase 1 | CONF-STG8 confirmation | 8b, 8c, 9 inputs |
| Post-build file check | A | new gate | Q-07 | 8b, 9, schema |
| Stages 8b, 8c, 9, 10 | B / E | 8b owner; 10 unchanged | Q-04 | runner |
| Stage 11 | B | Analyst drafts, CoS validates | Q-12 | schema |
| CoS `product-to-listing-orchestration` | C | to Director lifecycle workflow | Q-03 | pipeline |
| CoS `daily-triage-and-reconciliation` | C | to inbox triage | Q-06 | weekly review |
| Specialist `cos_*` triggers | C | to Director triggers | Q-03 | handoff routes |
| Weekly, midweek, monthly, pilot | E | wording | - | - |

## 4. Permissions

| Item | Class | Change |
|---|---|---|
| Authority levels | A | `product_director`, `independent_qa` |
| `operational` level | E | unchanged; per-role exceptions only |
| Permission contract | B | rename or add the QA role; Performance Analyst layer `06` draft right |
| Action allowlists | A | nine roles |
| Handoff routes | B | specialist↔Director, Director↔CoS |
| Task creation | B | Director, product initiatives |
| Skill allowlists | B | section 2 |
| Identity principals, `agent_id` enum | B | add new IDs, keep old |
| Owner-only actions | E | unchanged |

## 5. Documentation and code

| Component | Class | Change |
|---|---|---|
| `docs/architecture/system-overview.md` §5, `README.md`, command-centre contract, pilot plan | B | new hierarchy |
| `docs/README.md` | B | only if new `docs/` files appear |
| `core/agent_integrity.py`, `core/component_integrity.py`, `core/workflow_engine.py`, `core/write_policy.py`, `core/identity.py` | B | levels, gates, actor, routes, IDs |
| `services/governance_service.py`, `services/memory_taxonomy.py`, `scripts/governance/enforcer.py`, `scripts/workflow/runner.py`, `integrations/command_centre/gateway.py` | B | IDs, stages, commissioning |
| `schemas/_base.schema.json`, `schemas/quality-review.schema.json`, `schemas/memory-taxonomy.yaml` | B | enum, deviation object, stage values |
| Memory services (lock, consistency, retrieval, wiki, graph, rollout), approval service, canonical hashing | E | untouched |
| `governance/change-control.md`, `governance/technical-guardrails.md`, `AGENTS.md` | E | untouched |
| Historical documents, `.github/workflows/memory-eval.yml` | E | untouched |

## 6. Risk check

| Risk | Present? | Where | Control |
|---|---|---|---|
| Orphaned skills | Yes | faceless marketing | dated exception (Q-19) |
| Broken agent references | Yes | AH-003 | atomic change; validator |
| Duplicate responsibilities | Yes | pricing, shared folders, 8c against QA | one writer per output |
| Conflicting authority | Yes | QA commissioning, stage 3, KB promotion | Q-05, Q-08, Q-13 |
| Circular delegation | No in reporting. Data loop AH-010 | - | registry cycle check |
| Unintended memory access | Yes | widening `operational` | per-role scopes; denied tests |
| Uncontrolled writes | Yes | new inbox folder unprotected | keep existing names |
| Broken handoffs | Yes | AH-008 | route change and tests |
| Inconsistent global instructions | Yes | universal approval | Q-06 |
| Legacy left active | Yes under overlay install | AH-034 | replace, never overlay |
