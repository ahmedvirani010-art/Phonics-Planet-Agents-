# 05 — Migration matrix

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.3 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED. No migration has been performed |
| Sources | repository at `0bd0561`; package; [09](./09-target-specification.md) |
| Depends on | [04](./04-consistency-and-conflict-register.md), [06](./06-integration-roadmap.md), [15](./15-simulation-and-acceptance-plan.md) |
| Unresolved | Q-03 (signature, D2). Q-21, Q-23 and Q-25 are settled for design text; the signature in D2 confirms them ([07](./07-owner-decisions-and-open-questions.md)) |

Index: [00](./00-master-index.md).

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

Deprecation evidence required before D: successor registered; every duty mapped (section 1.1); no live `TASK` or `HOF` assigned to the old ID. The last item needs a Drive read and is **Unverified**.

The old ID must remain in the schema enum and read paths. Removing it invalidates history. A deprecated agent may not be referenced by skills or pipeline, so every reference moves in the same change.

### 1.1 Duties of the roles that are split or merged (AH-108)

From the `RESPONSIBILITIES.md` of today's agents. One holder per duty. A duty without an active holder says so.

| Old role | Duty today | New holder | Record |
|---|---|---|---|
| Product Innovation | opportunity evaluation with evidence | Opportunity Intelligence; the CoS decides | `opportunity_assessment` |
| | learning objectives, scope and sequence, word and sentence lists, adult error-correction notes | Instructional Intelligence | `instructional_blueprint` |
| | differentiation by learner stage | Instructional Intelligence; the Architect lays it out | `instructional_blueprint` |
| | page architecture, build brief, asset checklist | Product Architect | `SPEC` |
| | price evidence | Opportunity Intelligence | `opportunity_assessment` |
| | price corridor | Product Architect, as a draft; the owner decides prices | `SPEC` |
| | bundles | Product Architect (WF-08) | `HOF`, then `SPEC` |
| | product-series roadmap | **no holder is named in the design.** Proposed: Product Director, by `HOF` to the CoS; the CoS keeps priority | `HOF` |
| SEO Marketplace | keyword and tag research | SEO-AEO-Listing | `EVD` |
| | listing audit, listing drafts, mockup and video briefs | SEO-AEO-Listing | `LIST` |
| | Teachers Pay Teachers listings | none; retained but inactive ([09](./09-target-specification.md) section 9) | - |
| AEO Brand Authority | question maps, FAQ, educational Q&A, brand messaging, citation audits | SEO-AEO-Listing | `AEO` |
| | structured-data specifications, community answer drafts | none; retained but inactive (09 section 9) | - |
| | alignment with marketing | none; deferred to Phase 2 | - |
| Faceless Marketing | video scripts, Pinterest, launch calendars, email and lead-magnet drafts | none; deferred to Phase 2, then Content Distribution | - |
| | check for faces and child images | SEO-AEO-Listing on its briefs; Independent QA at QA-5 | `LIST`, `QA` |

### 1.2 End state of every workflow ID (AH-108)

All 21 IDs of today's agents. "Kept by the old agent" means deprecated with it in C6 and still readable.

| Old agent | Old workflow ID | End state |
|---|---|---|
| Chief of Staff | `weekly-executive-review`, `midweek-approval-checkpoint`, `monthly-memory-and-strategy-audit`, `controlled-pilot-assurance` | kept, same agent (WF-10, WF-12) |
| | `daily-triage-and-reconciliation` | replaced by `owner-approval-inbox-triage` (WF-01, WF-10) |
| | `product-to-listing-orchestration` | replaced by the Director's `product-lifecycle-orchestration-phase-1` (WF-02). Assigning in it is D3: approved, not in force yet |
| Customer Intelligence | `pain-and-evidence-investigation` | kept, narrower trigger. The package renames it `stage-2-targeted-pain-and-competitor-gap-brief`; the old ID stays, because the same agent holds it (7.4) |
| | `buyer-motivation-and-product-fit-verification`, `persona-language-and-question-extraction` | kept |
| Product Innovation | `opportunity-scoring-and-concept-triage` | kept by the old agent; work goes to `stage-1-commercial-and-build-time-triage` and `opportunity-cost-and-commercial-validation` (Opportunity Intelligence) |
| | `curriculum-aligned-product-specification` | kept by the old agent; work goes to `ufli-aligned-scope-and-decodable-inventory-design` (Instructional Intelligence) and `owner-executable-product-specification-authoring` (Product Architect) |
| | `bundle-and-series-architecture` | kept by the old agent; new ID in 7.4 |
| SEO Marketplace | `marketplace-keyword-and-competitor-research` | kept by the old agent; work goes to `marketplace-keyword-and-tag-competition-research` (SEO-AEO-Listing) |
| | `listing-audit-and-deliverable-verification`, `draft-listing-and-visual-brief-production` | kept by the old agent; new IDs in 7.4 |
| AEO Brand Authority | `aeo-question-and-entity-architecture`, `citation-readiness-and-authority-audit` | kept by the old agent; new IDs in 7.4 |
| | `seo-and-marketing-authority-alignment` | kept by the old agent; no successor in Phase 1 (09 section 9) |
| Faceless Marketing | `faceless-product-showcase-creation`, `pinterest-and-organic-campaign-staging`, `creative-compliance-and-refresh-review` | kept by the old agent; new IDs in 7.4, on a planned role |

**Records of a split role.** Its old records keep the old ID. Each new role that replaces it may read them as its own. Nobody may change them.

## 2. Skills

| Skill | Class | Target holders | Risk |
|---|---|---|---|
| `memory-retrieval`, `evidence-validation` | B | all active roles | - |
| `memory-handoff` | B | all active roles but Independent QA, which sends no `HOF` | - |
| `approval-verification`, `decision-proposal` | E | CoS and Customer Intelligence, as today. The package declares them for the new roles too; that line goes (PC-24, AH-086) | an agent file that names a skill it may not use stops the validator |
| `task-delegation` | B | CoS; Director through a scoped variant (**D3, not in force yet**) | authority bleed |
| `controlled-pilot-assurance`, `deliverable-quality-assurance`, `initiative-prioritization`, `knowledge-promotion`, `memory-health-review`, `weekly-executive-review` | E | CoS | - |
| `customer-intelligence-research` | E | Customer Intelligence | trigger wording |
| `product-opportunity-and-va-specification` | C then D | split into three skills, one holder each ([09](./09-target-specification.md) section 8) | two writers if split halfway; do it in one change |
| `marketplace-listing-optimization` | B | SEO-AEO-Listing | channel wording |
| `aeo-community-authority` | B | SEO-AEO-Listing | community drafts unnamed |
| `faceless-marketing-campaigns` | E, F | Content Distribution (planned) | orphaned in Phase 1 |
| `educational-quality-assurance` | B | Independent QA | must stay CoS-commissioned |
| Director delegation variant (**D3, not in force yet**) | A | Director | not built; part of #47 |
| `performance-review-method` | A | Performance Analyst | content from [12](./12-agent-performance-framework.md) |

## 3. Workflows

| Component | Class | Change | Upstream | Downstream |
|---|---|---|---|---|
| Pipeline stages 1–4 | B | screening, research, validation, design and specification; new owners; two new gates | Q-07, Q-08, Q-22 | engine, validator, runner, tests |
| Stage 5 QA | B | new owner; three review types | Q-04, Q-23 | runner check |
| Stages 6, 7 | B | one owner | Q-07 | 8b inputs |
| Stage 8 | B | inactive in Phase 1; Phase 2 approval to activate | CONF-STG8 confirmation | 8b, 8c, 9 inputs |
| Screening, commercial case, manifest, final-file QA, listing finalisation, release package and QA (1 to 1 stop, 5b, 5b-M, 5c, 5d, 8b-P, 8b-R) | A | new stages and review types | Q-07, Q-23 | 8b, 9, schema |
| `governance/approval-workflow.yaml` | B | Director and QA tiers; four approval points; owner build in place of VA wording | Q-06, Q-16 | governance services, tests |
| `schemas/agent-handoff.schema.json` | B | S-8 | - | handoff checks |
| Eight shared workflow IDs | C | new IDs, section 7.4 | - | registry, history |
| Two target pipeline files, one per phase, in `workflows/` | A | the Phase 1 file has no stage 8 (AH-078) | Q-07 | engine, validator, runner |
| Today's 13-stage pipeline file | D | `deprecated` in C6; restored by rollback | - | history |
| Stages 8b, 8c, 9, 10 | B / E | 8b owner; 8c scoped to the release package (AH-046); 10 unchanged | Q-04 | runner |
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
| Permission contract | B | rename or add the QA role; `P-1` to `P-10` in 09. No wider layer `06` right for the analyst |
| Initiative records | B | from C6 only the CoS or owner changes an `INIT` (`G-9`, AH-082). Today an assigned specialist may |
| Action allowlists | A | seven new active roles and two planned ones; one table replaces the two lists (Q-32); only `active` agents get actions (AH-075) |
| Customer Intelligence actions | B | may create its own deliverable (AH-079) |
| Handoff routes | B | specialist↔Director, Director↔CoS |
| Task creation (**D3, not in force yet**) | B | Director, product initiatives |
| Skill allowlists | B | section 2 |
| Identity principals, `agent_id` enum | B | add new IDs, keep old |
| Owner-only actions | E | unchanged |

## 5. Documentation and code

| Component | Class | Change |
|---|---|---|
| `docs/architecture/system-overview.md` §5, `README.md`, command-centre contract, pilot plan | B | new hierarchy |
| `docs/README.md` | B | only if new `docs/` files appear |
| `core/agent_integrity.py`, `core/component_integrity.py`, `core/workflow_engine.py`, `core/write_policy.py`, `core/identity.py` | B | levels, gates, actor, routes, IDs |
| `services/governance_service.py`, `services/memory_taxonomy.py`, `scripts/governance/enforcer.py`, `scripts/workflow/runner.py`, `integrations/command_centre/gateway.py` | B | IDs, stages, commissioning; function by function in 09 section 6.4 |
| `core/authority_integrity.py`, `scripts/validation/validate_repo.py` | B | new contract role; active pipeline path (AH-076) |
| New `agent-actions.yaml` in `governance/`; new `agent_actions.py` and `pipeline_profiles.py` in `core/` | A | action table and its reader; gate rules per pipeline |
| Existing tests that describe the old roster | B | moved to the new roles, none deleted, skipped or loosened (AH-080); list in [23](./23-phase-b-migration-and-tests.md) section 3 |
| `schemas/_base.schema.json`, `schemas/quality-review.schema.json`, `schemas/deliverable.schema.json`, `schemas/task.schema.json`, `schemas/memory-taxonomy.yaml` | B | `S-1` to `S-9` in 09. `S-8` also needs `schemas/decision.schema.json` and `schemas/agent-handoff.schema.json` |
| Memory services (lock, consistency, retrieval, wiki, graph, rollout), approval service, canonical hashing | E | untouched |
| `governance/change-control.md`, `governance/technical-guardrails.md`, `AGENTS.md` | E | untouched |
| Historical documents, `.github/workflows/memory-eval.yml` | E | untouched |

## 6. Risk check

| Risk | Present? | Where | Control |
|---|---|---|---|
| Orphaned skills | Yes | faceless marketing | dated exception (Q-19) |
| Broken agent references | Yes | AH-003 | atomic change; validator |
| Duplicate responsibilities | Yes | pricing, shared folders, 8c against QA | record map in 09; skill split |
| Hidden QA failure | Yes | three checks sharing one review type (AH-041) | one type per check |
| Work stranded on old IDs | Yes | open tasks and drafts (AH-043) | section 7 drain |
| Conflicting authority | Yes | QA commissioning, stage 3, KB promotion | Q-05, Q-08, Q-13 |
| Circular delegation | No in reporting. Data loop AH-010 | - | registry cycle check |
| Unintended memory access | Yes | widening `operational` | per-role scopes; denied tests |
| Uncontrolled writes | Yes | new inbox folder unprotected | keep existing names |
| Broken handoffs | Yes | AH-008 | route change and tests |
| Inconsistent global instructions | Yes | universal approval | Q-06 |
| Legacy left active | Yes under overlay install | AH-034 | replace, never overlay |

## 7. Migration states and rollback (AH-034, AH-043, AH-048)

| State | After step | Who works | New roles |
|---|---|---|---|
| M0 | - | today's agents | unknown |
| M1 | C1 | today's agents | IDs valid in schemas; cannot act |
| M2 | C2 | today's agents | defined as `planned`; refused everywhere, because the action table gives rights to `active` agents only (AH-075) |
| M3 | C3 to C5 | today's agents | rules support them; still `planned`, so they own no stage |
| M4 | C6 | new roles | active; old roles `deprecated` in the same commit |
| M5 | drain check | new roles | no open work on an old ID |

### 7.1 Before the switch

**Facts.** Only its assignee or the CoS may change a specialist's task. A handoff can be changed only by its sender or the owner; not by its recipient, and not by the CoS, even when it is addressed to the CoS. Only the owner can end a pending approval. The CoS may correct another agent's evidence (probes, [08](./08-source-and-evidence-index.md)). Nobody may change the author of a deliverable. An in-progress task cannot be reassigned directly (probe P4, not rerun here). The runner starts every run at stage 1 and reads no checkpoint.

| Open item under an old ID | Handling |
|---|---|
| `TASK` `pending` | CoS reassigns |
| `TASK` `in_progress` or `quality_review` | finish it; or CoS sets `blocked` with a reason, then reassigns |
| `TASK` `blocked` or `owner_action_required` | clear the cause first, or CoS reassigns with the cause restated |
| `INIT` with old IDs in `assigned_agents` | CoS adds the new IDs and removes the old ones, in one new version. From the switch on, no other role can edit it |
| Pipeline run under way | finish it on the current pipeline before the switch. If it cannot finish, start a new run; records with a current hash are reused |
| Draft deliverable | finish it, or the new role writes a new record that cites the old one. The old one is archived by its author before the switch, or by the CoS after it. An archived record is no part of a release (AH-087) |
| `HOF` waiting | its sender marks it answered or withdraws it after the recipient reports the result; if the sender cannot, the owner does. After the switch, P-2 lets the recipient answer |
| Pending `APR` | the **owner** approves, rejects or revokes it. If still needed, the CoS queues a new request afterwards |
| Passed `QA` or approved `APR` | stays valid while the hash is unchanged. A verdict of the old QA skill counts only for `educational_qa` and `gtm_claim_qa`, and only if dated before the switch (AH-085) |
| Open `CHG` or `MRG` | decided, or withdrawn and proposed again by the new role |
| `OBS` or `PRM` not decided | decided by the CoS or owner through the memory service; otherwise deferred with a date. The observer's ID stays |
| Provisional `KB`, unverified `EVD` | CoS verifies, or names the new role that takes it over in a new version |

**Correction.** Version 0.4 said that the CoS could answer any waiting handoff. Code refuses that (AH-067).

Then freeze new product tasks, take a snapshot, switch, check, unfreeze. Whether open items exist is **Unverified**: it needs a Drive read.

### 7.2 Rollback

| Part | Before any record names a new ID | After |
|---|---|---|
| Code | revert C6; earlier steps may stay | revert C6 only |
| Agent registry | old roles `active`, new roles `planned` | old roles `active`; new roles `retired`; IDs kept |
| Permissions | revert with C6 | same; new roles lose every write right, because the write rules refuse a role that is not `active` |
| Workflow state | a new run on the current pipeline, from stage 1; records with a current hash are reused. Nothing resumes by itself | same. All 13 code IDs keep their order, so old records fit. Work from a step that exists only in the new map is kept as evidence, and the nearest old gate repeats |
| New records | none | kept, readable. Open `TASK`: CoS reassigns to an old role by the table above. Open `HOF`: sender or owner closes it **before** new roles lose write rights; after that, the owner. Pending `APR`: owner. Open deliverable: an old role issues a new record that cites it. `INIT.assigned_agents` returns to old IDs |
| Historical identity | unchanged | both old and new IDs stay valid for reading, for good |
| Issued verdicts and their evidence | unchanged | kept as issued. No rollback step edits, deletes or re-signs one (G-10) |

Rollback triggers: any gate bypass, a lost or unreadable record, an extra right, or a failed SIM-F scenario. Decided by the owner; the CoS may halt work at once. Simulated by MIG-10.

**Rollback with real operational records has never been tested.** Only the code side was tried, on a scratch copy with made-up records: the registry loads after rollback A and B. The synthetic tests that must pass before release are in [15](./15-simulation-and-acceptance-plan.md) section 3.1. They do not prove that real records survive; that stays a named risk which the owner accepts, or tests on a copy, at #49.

**Correction.** Version 0.3 said that a run restarts at the last passed gate. The runner does not do that (AH-057).

### 7.3 Dependency owners

| Dependency | Owner |
|---|---|
| Approve hash list, permissions, Drive folders | business owner |
| Repository changes C1 to C6 | implementing engineer or coding agent, named at Phase C |
| Drain check and task reassignment | CoS |
| PR #35 and read-limits order | business owner |
| Memory findings under #69 | owner of #69 |
| Simulation verdict | human reviewer (Q-18) |

### 7.4 Workflow IDs that would clash (AH-051)

**Fact.** The registry refuses to load if two agent definitions share a workflow ID, whatever their status. A test copy confirmed it. The package reuses eight IDs that old agents hold, so old and new definitions could not load together at M2 or after a rollback.

| Existing ID, kept by the old agent | New ID |
|---|---|
| `bundle-and-series-architecture` | `architect-bundle-and-series-architecture` |
| `aeo-question-and-entity-architecture` | `optimizer-aeo-question-and-entity-architecture` |
| `citation-readiness-and-authority-audit` | `optimizer-citation-readiness-and-authority-audit` |
| `listing-audit-and-deliverable-verification` | `optimizer-listing-audit-and-deliverable-verification` |
| `draft-listing-and-visual-brief-production` | `optimizer-draft-listing-and-visual-brief-production` |
| `faceless-product-showcase-creation` | `distribution-faceless-product-showcase-creation` |
| `pinterest-and-organic-campaign-staging` | `distribution-pinterest-and-organic-campaign-staging` |
| `creative-compliance-and-refresh-review` | `distribution-creative-compliance-and-refresh-review` |

The Chief of Staff and Customer Intelligence keep their IDs, because the same agents keep their workflows. The two that the Chief of Staff replaces are in 1.2.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version (`acd402d`) |
| 0.3 | 2026-12-24 | skill split, record and permission additions, migration states, drain and rollback |
| 0.4 | 2026-12-24 | review R1: full drain and rollback lists, resume claim corrected, eight workflow IDs, two missing files |
| 0.5 | 2026-12-24 | review R2: who may close handoffs and approvals corrected; link to the code map |
| 0.6 | 2026-12-24 | Phase B: status rule for actions, two pipeline files, new files, test changes |
| 0.7 | 2026-12-24 | check of Phase B: two skills stay where they are, initiative edits, old verdicts, archived records |
| 0.8 | 2026-12-25 | stage 8 wording; rollback limit stated; verdicts kept; item ranges |
| 0.9 | 2026-12-25 | Director delegation marked as waiting for D3 |
| 1.0 | 2026-12-25 | duties of split and merged roles listed here (1.1), not by reference; P-10 |
| 1.1 | 2026-12-25 | end state of all 21 workflow IDs (1.2) |
| 1.2 | 2026-12-25 | header: settled questions no longer listed as open |
| 1.3 | 2026-12-25 | D3 approved by the owner, not in force yet |
