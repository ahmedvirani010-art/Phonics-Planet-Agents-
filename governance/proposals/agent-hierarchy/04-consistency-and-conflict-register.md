# 04 — Consistency and conflict register

**Owner:** business owner.

**PROPOSED analysis. Nothing is resolved by being listed.** Set: [01](./01-source-material-digestion.md) · [02](./02-existing-system-inventory.md) · [03](./03-current-vs-target-comparison.md) · [05](./05-agent-and-component-migration-matrix.md) · [06](./06-integration-roadmap.md) · [07](./07-owner-decisions-and-open-questions.md) · [08](./08-source-and-evidence-index.md) · [09](./09-target-specification.md) · [10](./10-package-corrections.md)

Precedence used: the order in [`AGENTS.md`](../../../AGENTS.md) §1. Repository governance outranks the package and its agent files. A newer file does not win by date. Drive decisions of unconfirmed approval are recorded, not applied.

## Coverage of the 20 areas

| # | Area | Findings |
|---|---|---|
| 1 | Reporting hierarchy | AH-001, AH-002, AH-037 |
| 2 | Agent IDs and registry references | AH-003 |
| 3 | Responsibilities and authority | AH-002, AH-014, AH-023, AH-030, AH-032 |
| 4 | Delegation and escalation | AH-001, AH-006, AH-007, AH-008, AH-009, AH-010 |
| 5 | Skill ownership and allowlists | AH-004, AH-005, AH-006 |
| 6 | Workflow IDs and stage dependencies | AH-008, AH-011, AH-012, AH-013, AH-014 |
| 7 | QA accountability and independence | AH-015, AH-016, AH-017 |
| 8 | Memory access and write authority | AH-007, AH-018, AH-020, AH-021, AH-026 |
| 9 | Tool permissions | AH-004, AH-020, AH-024 |
| 10 | Data-source access | AH-020, AH-024, AH-025, AH-026 |
| 11 | Owner approval requirements | AH-018, AH-019, AH-036 |
| 12 | Autonomy and APR controls | AH-019 |
| 13 | Educational QA and UFLI alignment | AH-027 |
| 14 | Final product QA after production | AH-028 |
| 15 | Performance monitoring and knowledge promotion | AH-021, AH-022, AH-023 |
| 16 | Phase 1 and Phase 2 boundaries | AH-011, AH-029, AH-030 |
| 17 | Human and VA responsibilities | AH-031, AH-037 |
| 18 | Documentation references | AH-003, AH-017, AH-035, AH-038 |
| 19 | Test coverage | AH-033 |
| 20 | Migration and deprecation | AH-034 |

**Note, area 9:** Package `TOOLS.yaml` Drive scope is narrower than the `MEMORY.md` read list for the Director. Current agents do the same: `TOOLS.yaml` scope governs writes. The QA report's F-06 is right on layer `06`, and partly a terminology difference for read lists.

## Summary

| ID | Finding | Nature | Label | QA report |
|---|---|---|---|---|
| AH-001 | Hierarchy gains a middle layer | Genuine conflict (structure) | Verified | F-01 |
| AH-002 | Authority levels `product_director` and `independent_qa` do not exist | Genuine conflict | Verified | F-02 |
| AH-003 | Agent IDs are hardcoded | Genuine conflict | Verified | F-01, F-10 |
| AH-004 | No action allowlist for any of the nine new roles | Genuine gap, not covered by the QA report | Verified | - |
| AH-005 | Skill allowlists name only old IDs | Genuine conflict | Verified | F-03 |
| AH-006 | Director needs `task-delegation`, an orchestrator-only skill | Genuine conflict | Verified | - |
| AH-007 | Director cannot create `TASK-*` records | Genuine gap | Verified | - |
| AH-008 | Specialist-to-specialist handoffs are rejected | Genuine conflict | Verified | - |
| AH-009 | No fallback when the Director is unavailable | Genuine gap | Proposed | - |
| AH-010 | Data dependency loop between Stage 1 and SEO role | Genuine gap | Inferred | - |
| AH-011 | Stage 8 bypass breaks 8b and 8c | Genuine conflict | Verified | F-05 |
| AH-012 | Four stage-numbering schemes | Genuine conflict | Verified | F-11 |
| AH-013 | Research and commercial screening swap order | Intentional change, needing approval | Verified | - |
| AH-014 | Stage 3 commercial review by CoS disappears | Genuine conflict | Verified | F-11 |
| AH-015 | QA actor changes from skill to agent | Genuine conflict | Verified | F-04 |
| AH-016 | Director can commission QA of its own line | Genuine conflict | Verified | - |
| AH-017 | QA output folder name differs | Genuine conflict | Verified | - |
| AH-018 | Approval inbox folder name differs | Genuine conflict | Verified | - |
| AH-019 | Universal prior approval against autonomy tiers | Genuine conflict | Verified | F-08 |
| AH-020 | Drive scopes exceed central permissions | Genuine conflict | Verified | F-06 |
| AH-021 | Several pipeline record types have no schema | Genuine gap (pipeline stage 11 already names them) | Verified | - |
| AH-022 | Knowledge promotion needs owner approval in the package | Genuine conflict (stricter) | Verified | - |
| AH-023 | Performance review ownership moves | Intentional change | Proposed | - |
| AH-024 | Learning Commons claimed but not declared | Genuine gap | Verified | F-06 |
| AH-025 | Sales and analytics data source is absent | Genuine gap | Verified | - |
| AH-026 | Stage 2 relies on records retrieval may deny | Dependency on an open memory finding | Inferred | - |
| AH-027 | UFLI alignment has no governed standard or record | Genuine gap | Verified | F-09 |
| AH-028 | No gate on the built product files | Genuine gap | Verified | F-07 |
| AH-029 | Planned roles hold a capability that is active today | Intentional change with capability loss | Verified | - |
| AH-030 | Other duties have no named holder | Scope difference to confirm | Verified | - |
| AH-031 | VA assumption differs | Genuine conflict between sources | Verified | F-11 |
| AH-032 | Shared folders and one skill across three roles | Overlap | Inferred | - |
| AH-033 | Tests encode the old shape | Genuine gap | Verified | - |
| AH-034 | No migration or deprecation map in the package | Genuine gap | Verified | F-10 |
| AH-035 | Source documents disagree on names | Terminology conflict | Verified | F-11 |
| AH-036 | Sign-off statements are not a hash-bound approval | Process gap | Verified | - |
| AH-037 | Earlier organisation documents set expansion conditions | Genuine conflict with earlier owner documents | Unverified | - |
| AH-038 | Recorded storage decision differs from this task | Genuine conflict | Verified | - |

## Findings

### AH-001 — Hierarchy gains a middle layer

- **Files:** `docs/architecture/system-overview.md` §5; `agents/*/IDENTITY.md`; `core/agent_integrity.py`
- **Existing:** One orchestrator; five specialists report to it. Delegation only to direct reports; every active direct report must be listed.
- **Proposed:** CoS → Product Director and Independent QA; Director → six active and two planned roles.
- **Nature:** Genuine conflict (structure)
- **Risk:** Half-applied change leaves two parents or an invalid registry.
- **Resolution:** Approve the target, then change registry policy, identities and tools together.
- **Depends on:** Q-03; AH-002
- **Owner approval:** Yes
- **Issue:** #46, #47
- **Status:** Verified

### AH-002 — Authority levels `product_director` and `independent_qa` do not exist

- **Files:** `governance/agent-registry-policy.yaml`; `core/agent_integrity.py`
- **Existing:** Levels: `orchestrator`, `operational`. Only `orchestrator` may delegate.
- **Proposed:** Two new levels; the Director delegates.
- **Nature:** Genuine conflict
- **Risk:** Registry rejects both roles (dry run). Skill and pipeline checks are skipped while invalid.
- **Resolution:** Define both levels with least privilege. Keep one orchestrator.
- **Depends on:** Q-03, Q-05
- **Owner approval:** Yes (permission expansion)
- **Issue:** #47
- **Status:** Verified

### AH-003 — Agent IDs are hardcoded

- **Files:** `core/identity.py`; `schemas/_base.schema.json`; `services/governance_service.py`; `services/memory_taxonomy.py`; `scripts/governance/enforcer.py`; `workflows/end-to-end-product-pipeline.yaml`; `skills/**/SKILL.md`; `README.md`; `tests/`
- **Existing:** Six agent IDs plus `skill-educational-quality-assurance` are enumerated in code, schema and documents.
- **Proposed:** Nine new IDs; four current IDs disappear.
- **Nature:** Genuine conflict
- **Risk:** Records signed by new roles fail schema validation; identity rejects them; old links break (dry run: `README.md`).
- **Resolution:** One ID change set, applied atomically with the migration map in [05](./05-agent-and-component-migration-matrix.md).
- **Depends on:** AH-001
- **Owner approval:** No (follows roster approval)
- **Issue:** #47
- **Status:** Verified

### AH-004 — No action allowlist for any of the nine new roles

- **Files:** `services/governance_service.py`; `scripts/governance/enforcer.py`; `core/component_integrity.py`
- **Existing:** Default deny. Each agent needs a listed action set; the validator requires one.
- **Proposed:** Package declares tools only.
- **Nature:** Genuine gap, not covered by the QA report
- **Risk:** Every governed action by a new role is refused.
- **Resolution:** Write one allowlist per role. Make the two code copies one source (they already differ; prior branch finding).
- **Depends on:** AH-003
- **Owner approval:** Yes (permission expansion)
- **Issue:** #47, #48
- **Status:** Verified

### AH-005 — Skill allowlists name only old IDs

- **Files:** `skills/**/SKILL.md` frontmatter; `core/component_integrity.py`
- **Existing:** Specialist skills allow one old ID each. Shared skills allow the six current agents.
- **Proposed:** New roles invoke the same skills.
- **Nature:** Genuine conflict
- **Risk:** Dry run: every new role workflow is refused its skills.
- **Resolution:** Role-by-role skill matrix in [05](./05-agent-and-component-migration-matrix.md). No blanket grant.
- **Depends on:** AH-003
- **Owner approval:** Yes
- **Issue:** #47
- **Status:** Verified

### AH-006 — Director needs `task-delegation`, an orchestrator-only skill

- **Files:** `skills/shared/task-delegation/SKILL.md`; `core/component_integrity.py`
- **Existing:** `orchestrator_only` skills must allow exactly the orchestrator.
- **Proposed:** Director delegates tasks.
- **Nature:** Genuine conflict
- **Risk:** Either the validator fails or the Director gains all orchestrator-only skills.
- **Resolution:** Add a scoped delegation skill or a new scope value. Do not widen the other CoS-only skills.
- **Depends on:** AH-002
- **Owner approval:** Yes
- **Issue:** #47
- **Status:** Verified

### AH-007 — Director cannot create `TASK-*` records

- **Files:** `core/write_policy.py`; `integrations/command_centre/gateway.py`
- **Existing:** Specialists create no tasks or initiatives. Gateway delegation: owner or CoS only.
- **Proposed:** Director issues tasks to six specialists.
- **Nature:** Genuine gap
- **Risk:** Delegation is instruction-only; no record, no audit.
- **Resolution:** Grant Director task creation inside an approved initiative only.
- **Depends on:** AH-002, Q-06
- **Owner approval:** Yes
- **Issue:** #47
- **Status:** Verified

### AH-008 — Specialist-to-specialist handoffs are rejected

- **Files:** `core/write_policy.py` `check_handoff_route`; package `AGENTS.md` of opportunity, customer, instructional, architect, SEO, performance
- **Existing:** Sender must be the writer. Specialists hand off only to the CoS.
- **Proposed:** Peer handoffs, and handoffs to the Director.
- **Nature:** Genuine conflict
- **Risk:** Stages 2, 3 and 5 cannot pass work. Opening peer routes weakens audit.
- **Resolution:** Allow specialist↔Director and Director↔CoS. No peer routes; Director relays.
- **Depends on:** Q-10
- **Owner approval:** Yes
- **Issue:** #47
- **Status:** Verified

### AH-009 — No fallback when the Director is unavailable

- **Files:** package `chief-of-staff/TOOLS.yaml`; `core/agent_integrity.py`
- **Existing:** CoS delegates to all five specialists.
- **Proposed:** CoS targets only Director and QA.
- **Nature:** Genuine gap
- **Risk:** Single point of failure. Registry forbids skipping a level.
- **Resolution:** Decide an explicit, logged CoS fallback.
- **Depends on:** AH-002
- **Owner approval:** Yes
- **Issue:** #47
- **Status:** Proposed

### AH-010 — Data dependency loop between Stage 1 and SEO role

- **Files:** package `opportunity-intelligence/*`, `seo-aeo-listing-optimizer/*`
- **Existing:** Research precedes SEO; no loop.
- **Proposed:** Stage 1 consumes SEO keyword ledgers; SEO role supplies Stage 1 and also runs Stage 5.
- **Nature:** Genuine gap
- **Risk:** Stage 1 can stall waiting on a role scheduled later; handoff route also blocked (AH-008).
- **Resolution:** Make the keyword feed an explicit, optional Director-issued task before Stage 1 scoring.
- **Depends on:** AH-008
- **Owner approval:** No
- **Issue:** #47
- **Status:** Inferred

### AH-011 — Stage 8 bypass breaks 8b and 8c

- **Files:** `workflows/end-to-end-product-pipeline.yaml`; `core/workflow_engine.py`; `core/component_integrity.py`
- **Existing:** 8b and 8c depend on stage 8 and consume `content_calendar`.
- **Proposed:** Stage 8 bypassed in Phase 1.
- **Nature:** Genuine conflict
- **Risk:** Phase 1 run cannot reach owner approval.
- **Resolution:** Make stage 8 and its outputs optional; test both paths.
- **Depends on:** AH-012
- **Owner approval:** No (selection recorded as CONF-STG8, not hash-bound)
- **Issue:** #47, #49
- **Status:** Verified

### AH-012 — Four stage-numbering schemes

- **Files:** pipeline YAML; package `product-director/AGENTS.md`; `Agent changes.docx`; QA report §4; issue #40 comments
- **Existing:** IDs `1_…`–`11_…` hardcoded in engine, validator and runner.
- **Proposed:** Package: 1–7, 8c, 10. DOCX: 1–5, 8b, 8c. QA report: 1, 2, 3A, 3B, 4, 5, build check, 8b–11.
- **Nature:** Genuine conflict
- **Risk:** Gates enforced on the wrong stage.
- **Resolution:** Approve one map (the QA report map is the candidate). Keep code IDs for existing stages where meaning is unchanged.
- **Depends on:** Q-07
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Status:** Verified

### AH-013 — Research and commercial screening swap order

- **Files:** pipeline YAML stages 1–3
- **Existing:** Customer research first, then opportunity, then commercial validation reviewed by CoS.
- **Proposed:** Commercial triage first; research only for winners.
- **Nature:** Intentional change, needing approval
- **Risk:** Stage inputs (`PER`, `PAIN`, `EVD` into stage 2) reverse. Recorded scope note says to preserve the 13 stages verbatim.
- **Resolution:** Owner chose the reorder on 2026-12-24; redraw inputs and dependencies.
- **Depends on:** AH-012
- **Owner approval:** Yes
- **Issue:** #46
- **Status:** Verified

### AH-014 — Stage 3 commercial review by CoS disappears

- **Files:** pipeline `3_commercial_validation`; package `chief-of-staff/IDENTITY.md`
- **Existing:** `reviewed_by: agent-chief-of-staff`, gate `cos_commercial_justification_check`.
- **Proposed:** Delegated to the Director; package also calls stage 3 instructional design.
- **Nature:** Genuine conflict
- **Risk:** Director accepts its own line's commercial case.
- **Resolution:** Director owns the work; CoS keeps acceptance.
- **Depends on:** Q-08
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Status:** Verified

### AH-015 — QA actor changes from skill to agent

- **Files:** `core/write_policy.py`; `core/workflow_engine.py`; `governance/permission-contract.yaml` (`qa_skill`); `skills/educational-quality-assurance/SKILL.md`
- **Existing:** Only `skill-educational-quality-assurance` (or owner) writes educational and claim verdicts. Engine requires it as stage owner.
- **Proposed:** `agent-independent-qa` is the reviewer.
- **Nature:** Genuine conflict
- **Risk:** New verdicts rejected; gate blocks every product.
- **Resolution:** Agent becomes the accountable actor; skill stays its method. Change code, contract and tests together. Keep ID, version, hash and no-blocking-issue checks.
- **Depends on:** Q-04
- **Owner approval:** Yes
- **Issue:** #47, #49
- **Status:** Verified

### AH-016 — Director can commission QA of its own line

- **Files:** package `product-director/TOOLS.yaml`, `AGENTS.md`; skill frontmatter `commissioned_by`; `gateway.py`
- **Existing:** Only the CoS commissions.
- **Proposed:** Director commissions by dotted line.
- **Nature:** Genuine conflict
- **Risk:** Reviewer is steered by the reviewed. QA report §2 and #46/#47 require CoS commissioning.
- **Resolution:** Director requests; CoS commissions; verdict goes to CoS.
- **Depends on:** Q-05
- **Owner approval:** Yes
- **Issue:** #46, #47
- **Status:** Verified

### AH-017 — QA output folder name differs

- **Files:** `core/write_policy.py`; package `independent-qa/*`
- **Existing:** Gate reads `09 - Business Deliverables/Quality Assurance` only.
- **Proposed:** Writes `09 - Business Deliverables/Quality Reviews/`.
- **Nature:** Genuine conflict
- **Risk:** Passing verdicts invisible; every gate fails closed.
- **Resolution:** Use the existing folder name in the package.
- **Depends on:** Q-11
- **Owner approval:** No if code name is kept
- **Issue:** #47, #48
- **Status:** Verified

### AH-018 — Approval inbox folder name differs

- **Files:** `core/write_policy.py`; `services/memory_service.py`; `scripts/governance/enforcer.py`; `schemas/memory-taxonomy.yaml`; `services/observation_learning_service.py`
- **Existing:** Protected folder and lookup path: `05 - Decisions and Approvals/Owner Approval Queue`.
- **Proposed:** `Owner-Approval-Inbox/` with four subfolders.
- **Nature:** Genuine conflict
- **Risk:** Non-approval records in the new folder are unprotected; approvals filed there are not found. `APR-*` records stay owner-only anywhere (schema rule).
- **Resolution:** Keep the existing folder. If subfolders are wanted, change code, tests and Drive together.
- **Depends on:** Q-11
- **Owner approval:** Yes if renamed
- **Issue:** #47, #48
- **Status:** Verified

### AH-019 — Universal prior approval against autonomy tiers

- **Files:** `governance/approval-workflow.yaml`; package CoS and Director files
- **Existing:** Level 1 work (assign, research, draft) is autonomous; Level 3 needs owner approval.
- **Proposed:** All actions need prior owner approval.
- **Nature:** Genuine conflict
- **Risk:** Delegation stalls; or agents learn to ignore the rule. Code enforces signed approval only for owner-gated actions.
- **Resolution:** Approve an initiative envelope and each specification after QA (owner choice, 2026-12-24); keep separate approval for every owner-gated action.
- **Depends on:** Q-06
- **Owner approval:** Yes
- **Issue:** #46
- **Status:** Verified

### AH-020 — Drive scopes exceed central permissions

- **Files:** `governance/agent-registry-policy.yaml`; `governance/permission-contract.yaml`; package performance and QA `TOOLS.yaml`
- **Existing:** Operational scopes exclude layer `06`; specialists there may only `record_observation`.
- **Proposed:** Performance Analyst drafts `EXP`/`LL`; QA scopes `06`.
- **Nature:** Genuine conflict
- **Risk:** Registry rejects the scope (dry run). Widening `operational` would grant all specialists.
- **Resolution:** Per-role scopes, not a wider shared level.
- **Depends on:** Q-12
- **Owner approval:** Yes
- **Issue:** #48
- **Status:** Verified

### AH-021 — Several pipeline record types have no schema

- **Files:** `core/write_policy.py` `SCHEMA_BY_ID_PREFIX` and `_check_record`; `schemas/`
- **Existing:** The ID prefix fixes the schema. `OPP`, `PER`, `PAIN`, `EXP` and `LL` have no prefix or schema, although the pipeline names them. A record with such an ID is refused. This gap exists today, before any hierarchy change.
- **Proposed:** Opportunity Intelligence writes `OPP`; Customer Intelligence writes `PER` and `PAIN`; Performance Analyst drafts `EXP` and `LL`.
- **Nature:** Genuine gap (pipeline stage 11 already names them)
- **Risk:** Stages 1, 2 and 11 cannot persist these records.
- **Resolution:** Add types and folder rules, or map each to an existing type such as evidence or observation.
- **Depends on:** Q-12
- **Owner approval:** Yes (schema change)
- **Issue:** #48
- **Status:** Verified

### AH-022 — Knowledge promotion needs owner approval in the package

- **Files:** `governance/permission-contract.yaml`; `governance/approval-workflow.yaml`; package CoS `AGENTS.md`, `MEMORY.md`
- **Existing:** CoS approves Category B promotion (Level 2).
- **Proposed:** CoS review, then owner approval.
- **Nature:** Genuine conflict (stricter)
- **Risk:** Two rules in force; owner queue grows.
- **Resolution:** Owner chooses; change contract and package to match.
- **Depends on:** Q-13
- **Owner approval:** Yes
- **Issue:** #46
- **Status:** Verified

### AH-023 — Performance review ownership moves

- **Files:** pipeline `11_performance_review`
- **Existing:** Owner of stage: CoS.
- **Proposed:** Analyst drafts, Director coordinates, CoS validates.
- **Nature:** Intentional change
- **Risk:** None if CoS keeps promotion.
- **Resolution:** Change stage owner; keep CoS validation gate.
- **Depends on:** AH-021
- **Owner approval:** No
- **Issue:** #47
- **Status:** Proposed

### AH-024 — Learning Commons claimed but not declared

- **Files:** package instructional and QA `IDENTITY.md`; `governance/agent-registry-policy.yaml`; `.agents/plugins/learning-commons/`
- **Existing:** Plugin exists; no component names it (accepted exception).
- **Proposed:** Two roles use it.
- **Nature:** Genuine gap
- **Risk:** Undeclared external data source.
- **Resolution:** Declare read-only for two roles, or remove the claim.
- **Depends on:** Q-14
- **Owner approval:** Yes
- **Issue:** #48
- **Status:** Verified

### AH-025 — Sales and analytics data source is absent

- **Files:** package `performance-analyst/*`; PR #35
- **Existing:** No connector in the baseline.
- **Proposed:** Analyst uses owner-supplied shop exports.
- **Nature:** Genuine gap
- **Risk:** Stage 7 has no inputs; tempting to fill gaps with guesses.
- **Resolution:** Define the owner export hand-over; record unknowns as unknown.
- **Depends on:** Q-19, Q-21
- **Owner approval:** Yes
- **Issue:** new issue only if not absorbed by #48
- **Status:** Verified

### AH-026 — Stage 2 relies on records retrieval may deny

- **Files:** `docs/architecture/system-overview.md` §6; issues #42, #53, #69
- **Existing:** Records without valid classification are denied by the retrieval paths. Prior inventory found none classified.
- **Proposed:** Stage 2 starts from the existing research knowledge base.
- **Nature:** Dependency on an open memory finding
- **Risk:** Stage 2 retrieves nothing, or uses a path that skips classification.
- **Resolution:** Keep under #69/#53. Treat as a Phase C prerequisite, not a hierarchy task.
- **Depends on:** #53
- **Owner approval:** Yes (classification approval)
- **Issue:** #69, #53
- **Status:** Inferred

### AH-027 — UFLI alignment has no governed standard or record

- **Files:** `schemas/quality-review.schema.json`; `skills/educational-quality-assurance/SKILL.md`
- **Existing:** Science of Reading accuracy required. No named curriculum reference; no deviation field.
- **Proposed:** Align to UFLI scope and sequence; log every deviation for owner approval.
- **Nature:** Genuine gap
- **Risk:** Untestable free text; possible implied endorsement or copying.
- **Resolution:** Structured deviation object, reference version and date, no affiliation claim. Update stale hash statement in the skill.
- **Depends on:** Q-15
- **Owner approval:** Yes
- **Issue:** #47, #49
- **Status:** Verified

### AH-028 — No gate on the built product files

- **Files:** pipeline YAML; `schemas/quality-review.schema.json` (`reviewed_stage`)
- **Existing:** QA covers the specification and marketing claims.
- **Proposed:** Package QA mentions assembled files only “when available”.
- **Nature:** Genuine gap
- **Risk:** Build defects reach a listing.
- **Resolution:** Add a post-build check bound to file names, versions and hashes before 8b.
- **Depends on:** AH-012
- **Owner approval:** Yes
- **Issue:** #47, #49
- **Status:** Verified

### AH-029 — Planned roles hold a capability that is active today

- **Files:** `agents/faceless-marketing/`; `skills/specialist/faceless-marketing-campaigns/`
- **Existing:** Faceless marketing drafting is active.
- **Proposed:** Moves to planned `agent-content-distribution`.
- **Nature:** Intentional change with capability loss
- **Risk:** Skill becomes orphaned; stage 8 work stops in Phase 1.
- **Resolution:** Owner accepts the gap explicitly; keep skill with a dated integrity exception.
- **Depends on:** Q-19
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Status:** Verified

### AH-030 — Other duties have no named holder

- **Files:** current `agents/*/RESPONSIBILITIES.md` against package
- **Existing:** Teachers Pay Teachers coverage; community answer drafts; structured-data specs.
- **Proposed:** Teachers Pay Teachers is excluded (Etsy-only Phase 1). Community drafts and structured data are not named as duties.
- **Nature:** Scope difference to confirm
- **Risk:** Silent capability loss.
- **Resolution:** Record each as kept, deferred or retired.
- **Depends on:** Q-19
- **Owner approval:** Yes
- **Issue:** #44
- **Status:** Verified

### AH-031 — VA assumption differs

- **Files:** `workflows/end-to-end-product-pipeline.yaml`; `governance/approval-workflow.yaml`; `skills/specialist/product-opportunity-and-va-specification/`; `Agent changes.docx`
- **Existing:** VA-ready specification and VA build briefs.
- **Proposed:** Package: no external VA, owner builds. DOCX: VA plus owner effort.
- **Nature:** Genuine conflict between sources
- **Risk:** Wrong cost model; unclear who builds.
- **Resolution:** Owner states the Phase 1 builder. Keep the skill ID; change wording only after that.
- **Depends on:** Q-16
- **Owner approval:** Yes
- **Issue:** #44
- **Status:** Verified

### AH-032 — Shared folders and one skill across three roles

- **Files:** package `TOOLS.yaml` (opportunity, instructional, architect)
- **Existing:** One product role writes product intelligence and specifications.
- **Proposed:** Three roles share the folders and `product-opportunity-and-va-specification`.
- **Nature:** Overlap
- **Risk:** Two writers for one output.
- **Resolution:** One writer per output; name it per record type.
- **Depends on:** AH-005
- **Owner approval:** No
- **Issue:** #47, #48
- **Status:** Inferred

### AH-033 — Tests encode the old shape

- **Files:** `tests/` (IDs and stage keys in many modules)
- **Existing:** Suite passes on the current structure.
- **Proposed:** New roles, levels, routes and paths.
- **Nature:** Genuine gap
- **Risk:** Tests edited to fit defects.
- **Resolution:** Write denied cases first; never weaken an assertion.
- **Depends on:** Phase C
- **Owner approval:** No
- **Issue:** #47, #49
- **Status:** Verified

### AH-034 — No migration or deprecation map in the package

- **Files:** `agents/`; package root
- **Existing:** Lifecycle statuses: `active`, `planned`, `deprecated`, `retired`. Deprecated components may not be referenced.
- **Proposed:** Folders only.
- **Nature:** Genuine gap
- **Risk:** Old and new roles both active; history unreadable.
- **Resolution:** Use [05](./05-agent-and-component-migration-matrix.md); switch over atomically.
- **Depends on:** AH-003
- **Owner approval:** Yes
- **Issue:** #47
- **Status:** Verified

### AH-035 — Source documents disagree on names

- **Files:** `Agent changes.docx`; package
- **Existing:** -
- **Proposed:** DOCX names two agents (SEO/AEO, listing) and a differently named institute; package has one agent and the correct institute name.
- **Nature:** Terminology conflict
- **Risk:** Tasks routed to a non-existent ID.
- **Resolution:** Adopt package names; correct the DOCX.
- **Depends on:** -
- **Owner approval:** No
- **Issue:** #44
- **Status:** Verified

### AH-036 — Sign-off statements are not a hash-bound approval

- **Files:** package `IDENTITY.md` files; issue #46
- **Existing:** Approval binds to exact version and hash.
- **Proposed:** Package states decisions are signed off.
- **Nature:** Process gap
- **Risk:** Implementation proceeds on unverifiable approval.
- **Resolution:** Record approval of the exact specification hash.
- **Depends on:** Q-03
- **Owner approval:** Yes
- **Issue:** #46
- **Status:** Verified

### AH-037 — Earlier organisation documents set expansion conditions

- **Files:** Drive: Organisation Structure and Delegation and Authority Matrix (both 2026-12-15)
- **Existing:** Conditions for adding an agent; a weekly owner time cap; assignment reserved to the CoS.
- **Proposed:** Nine active roles; no hard cap.
- **Nature:** Genuine conflict with earlier owner documents
- **Risk:** Two governing documents disagree. Precedence depends on their approval state, which was not established.
- **Resolution:** Owner supersedes them or grants a written exception.
- **Depends on:** Q-02
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Status:** Unverified

### AH-038 — Recorded storage decision differs from this task

- **Files:** Drive: Owner Decision Worksheet (2026-12-24), OD-08
- **Existing:** Transformation documents stay in Drive.
- **Proposed:** This task asks for documents in this public repository.
- **Nature:** Genuine conflict
- **Risk:** Business governance detail published.
- **Resolution:** Later instruction followed for these eight files. Figures and Drive links are left out. Owner to confirm.
- **Depends on:** Q-17
- **Owner approval:** Yes
- **Issue:** #44
- **Status:** Verified
