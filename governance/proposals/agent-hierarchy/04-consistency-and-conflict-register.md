# 04 — Consistency and conflict register

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.3 |
| Revision date | 2026-12-24 |
| Status | Draft. PROPOSED analysis. Nothing is resolved by being listed |
| Sources | files named in each finding, at `0bd0561`; package; QA report |
| Depends on | [01](./01-source-material-digestion.md) to [03](./03-current-vs-target-comparison.md) |
| Unresolved | every finding below: none is closed |

Index: [00](./00-master-index.md).

**Revised status**

| Status | Meaning |
|---|---|
| Owner decision | a design exists; it waits for the owner |
| Designed | a design exists; approval and implementation wait |
| Corrected in design | an error or name in the draft set is fixed; sources or code are unchanged |
| Tracked elsewhere | belongs to #53 or #69 |

**No finding is closed.** Closing needs approval, implementation and a passing test. "Label" is the strength of the evidence, not progress.

Precedence used: the order in [`AGENTS.md`](../../../AGENTS.md) §1. Repository governance outranks the package and its agent files. A newer file does not win by date. Drive decisions of unconfirmed approval are recorded, not applied.

## Coverage of the 20 areas

| # | Area | Findings |
|---|---|---|
| 1 | Reporting hierarchy | AH-001, AH-002, AH-037 |
| 2 | Agent IDs and registry references | AH-003 |
| 3 | Responsibilities and authority | AH-002, AH-014, AH-023, AH-030, AH-032, AH-039, AH-045 |
| 4 | Delegation and escalation | AH-001, AH-006, AH-007, AH-008, AH-009, AH-010 |
| 5 | Skill ownership and allowlists | AH-004, AH-005, AH-006 |
| 6 | Workflow IDs and stage dependencies | AH-008, AH-011, AH-012, AH-013, AH-014, AH-040, AH-046, AH-048 |
| 7 | QA accountability and independence | AH-015, AH-016, AH-017, AH-041 |
| 8 | Memory access and write authority | AH-007, AH-018, AH-020, AH-021, AH-026, AH-042, AH-045 |
| 9 | Tool permissions | AH-004, AH-020, AH-024 |
| 10 | Data-source access | AH-020, AH-024, AH-025, AH-026 |
| 11 | Owner approval requirements | AH-018, AH-019, AH-036, AH-044 |
| 12 | Autonomy and APR controls | AH-019 |
| 13 | Educational QA and UFLI alignment | AH-027 |
| 14 | Final product QA after production | AH-028, AH-042 |
| 15 | Performance monitoring and knowledge promotion | AH-021, AH-022, AH-023, AH-047 |
| 16 | Phase 1 and Phase 2 boundaries | AH-011, AH-029, AH-030 |
| 17 | Human and VA responsibilities | AH-031, AH-037 |
| 18 | Documentation references | AH-003, AH-017, AH-035, AH-038, AH-049 |
| 19 | Test coverage | AH-033 |
| 20 | Migration and deprecation | AH-034, AH-043, AH-048 |

**Note, area 9:** Package `TOOLS.yaml` Drive scope is narrower than the `MEMORY.md` read list for the Director. Current agents do the same: `TOOLS.yaml` scope governs writes. The QA report's F-06 is right on layer `06`, and partly a terminology difference for read lists.

## Summary

49 findings: 20 owner decision, 20 designed, 8 corrected in design, 1 tracked elsewhere.

| ID | Finding | Nature | Label | QA report | Revised status |
|---|---|---|---|---|---|
| AH-001 | Hierarchy gains a middle layer | Genuine conflict (structure) | Verified | F-01 | Owner decision |
| AH-002 | Authority levels `product_director` and `independent_qa` do not exist | Genuine conflict | Verified | F-02 | Owner decision |
| AH-003 | Agent IDs are hardcoded | Genuine conflict | Verified | F-01, F-10 | Designed |
| AH-004 | No action allowlist for any of the nine new roles | Genuine gap, not covered by the QA report | Verified | - | Designed |
| AH-005 | Skill allowlists name only old IDs | Genuine conflict | Verified | F-03 | Designed |
| AH-006 | Director needs `task-delegation`, an orchestrator-only skill | Genuine conflict | Verified | - | Designed |
| AH-007 | Director cannot create `TASK-*` records | Genuine gap | Verified | - | Designed |
| AH-008 | Specialist-to-specialist handoffs are rejected | Genuine conflict | Verified | - | Owner decision |
| AH-009 | No fallback when the Director is unavailable | Genuine gap | Proposed | - | Owner decision |
| AH-010 | Data dependency loop between Stage 1 and SEO role | Genuine gap | Inferred | - | Designed |
| AH-011 | Stage 8 bypass breaks 8b and 8c | Genuine conflict | Verified | F-05 | Designed |
| AH-012 | Four stage-numbering schemes | Genuine conflict | Verified | F-11 | Corrected in design |
| AH-013 | Research and commercial screening swap order | Intentional change, needing approval | Verified | - | Owner decision |
| AH-014 | Stage 3 commercial review by CoS disappears | Genuine conflict | Verified | F-11 | Owner decision |
| AH-015 | QA actor changes from skill to agent | Genuine conflict | Verified | F-04 | Designed |
| AH-016 | Director can commission QA of its own line | Genuine conflict | Verified | - | Owner decision |
| AH-017 | QA output folder name differs | Genuine conflict | Verified | - | Corrected in design |
| AH-018 | Approval inbox folder name differs | Genuine conflict | Verified | - | Corrected in design |
| AH-019 | Universal prior approval against autonomy tiers | Genuine conflict | Verified | F-08 | Owner decision |
| AH-020 | Drive scopes exceed central permissions | Genuine conflict | Verified | F-06 | Designed |
| AH-021 | Several pipeline record types have no schema | Genuine gap (pipeline stage 11 already names them) | Verified | - | Designed |
| AH-022 | Knowledge promotion needs owner approval in the package | Genuine conflict (stricter) | Verified | - | Owner decision |
| AH-023 | Performance review ownership moves | Intentional change | Proposed | - | Designed |
| AH-024 | Learning Commons claimed but not declared | Genuine gap | Verified | F-06 | Owner decision |
| AH-025 | Sales and analytics data source is absent | Genuine gap | Verified | - | Designed |
| AH-026 | Stage 2 relies on records retrieval may deny | Dependency on an open memory finding | Inferred | - | Tracked elsewhere |
| AH-027 | UFLI alignment has no governed standard or record | Genuine gap | Verified | F-09 | Owner decision |
| AH-028 | No gate on the built product files | Genuine gap | Verified | F-07 | Designed |
| AH-029 | Planned roles hold a capability that is active today | Intentional change with capability loss | Verified | - | Owner decision |
| AH-030 | Other duties have no named holder | Scope difference to confirm | Verified | - | Owner decision |
| AH-031 | VA assumption differs | Genuine conflict between sources | Verified | F-11 | Owner decision |
| AH-032 | Shared folders and one skill across three roles | Overlap | Inferred | - | Designed |
| AH-033 | Tests encode the old shape | Genuine gap | Verified | - | Designed |
| AH-034 | No migration or deprecation map in the package | Genuine gap | Verified | F-10 | Designed |
| AH-035 | Source documents disagree on names | Terminology conflict | Verified | F-11 | Corrected in design |
| AH-036 | Sign-off statements are not a hash-bound approval | Process gap | Verified | - | Owner decision |
| AH-037 | Earlier organisation documents set expansion conditions | Genuine conflict with earlier owner documents | Unverified | - | Owner decision |
| AH-038 | Recorded storage decision differs from this task | Genuine conflict | Verified | - | Owner decision |
| AH-039 | Screening before research uses a score built for validation | Genuine conflict | Verified | - | Owner decision |
| AH-040 | Commercial validation was placed before customer evidence | Error in version 0.2 | Verified | - | Corrected in design |
| AH-041 | Six QA workflows, three review types | Genuine gap | Verified | - | Designed |
| AH-042 | Blueprint and built files have no record | Genuine gap | Verified | - | Designed |
| AH-043 | Open work under an old ID is stranded at the switch | Genuine gap | Verified for ownership rules; Inferred for effect | - | Designed |
| AH-044 | One file hash no longer covers the design | Process gap | Verified | - | Owner decision |
| AH-045 | Director can neither write decisions nor answer handoffs | Genuine gap | Verified | - | Corrected in design |
| AH-046 | Acceptance and specification rules apply to every deliverable | Genuine conflict | Verified | - | Designed |
| AH-047 | Version 0.2 misstated who promotes knowledge | Error in version 0.2 | Verified | - | Corrected in design |
| AH-048 | Roadmap moved the QA actor and stage owners before roles are active | Error in version 0.1 of 06 | Verified | - | Corrected in design |
| AH-049 | Older tracked files hold a private Drive reference and a shared chat link | Existing exposure | Verified | - | Owner decision |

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
- **Label:** Verified
- **Correction:** Target hierarchy drafted
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §1, [05](./05-agent-and-component-migration-matrix.md) §1
- **Remaining dependencies:** Q-03; hash approval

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
- **Label:** Verified
- **Correction:** Two levels defined by rights
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §3, [13](./13-decision-authority-matrix.md)
- **Remaining dependencies:** Q-03; registry change in C1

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
- **Label:** Verified
- **Correction:** ID map and additive steps M0 to M5
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §2, [05](./05-agent-and-component-migration-matrix.md) §7
- **Remaining dependencies:** S-1; C1 to C6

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
- **Label:** Verified
- **Correction:** Rights per role listed; allowlists still to be written
- **Revised status:** Designed
- **Related documents:** [13](./13-decision-authority-matrix.md), [14](./14-cross-agent-knowledge-protocol.md) §6
- **Remaining dependencies:** B2; P-6; owner approval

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
- **Label:** Verified
- **Correction:** One holder per specialist skill
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §8, [05](./05-agent-and-component-migration-matrix.md) §2
- **Remaining dependencies:** B2; owner approval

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
- **Label:** Verified
- **Correction:** Separate scoped delegation skill
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §4
- **Remaining dependencies:** B2; owner approval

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
- **Label:** Verified
- **Correction:** Right limited to approved initiatives
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6.2, [13](./13-decision-authority-matrix.md) §3
- **Remaining dependencies:** P-1; P1 fix under #69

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
- **Label:** Verified
- **Correction:** Routes through the Director; recipient may answer
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §4
- **Remaining dependencies:** Q-10; P-2, P-3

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
- **Label:** Proposed
- **Correction:** Logged fallback; owner accepts when CoS shaped the work
- **Revised status:** Owner decision
- **Related documents:** [13](./13-decision-authority-matrix.md) §5
- **Remaining dependencies:** Q-09; P-8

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
- **Label:** Inferred
- **Correction:** Keyword feed optional, by Director task
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) stage 1
- **Remaining dependencies:** B5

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
- **Label:** Verified
- **Correction:** Stage 8 optional; not an input to 8b, 8b-R, 8c or 9
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) §4
- **Remaining dependencies:** B5; T-07

### AH-012 — Four stage-numbering schemes

- **Files:** pipeline YAML; package `product-director/AGENTS.md`; `Agent changes.docx`; QA report §4; issue #40 body
- **Existing:** IDs `1_…`–`11_…` hardcoded in engine, validator and runner.
- **Proposed:** Package: 1–7, 8c, 10. DOCX: 1–5, 8b, 8c. QA report: 1, 2, 3A, 3B, 4, 5, build check, 8b–11.
- **Nature:** Genuine conflict
- **Risk:** Gates enforced on the wrong stage.
- **Resolution:** Approve one map (the QA report map is the candidate). Keep code IDs for existing stages where meaning is unchanged.
- **Depends on:** Q-07
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Label:** Verified
- **Correction:** One stage map with current code IDs
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §5
- **Remaining dependencies:** Q-07 signed approval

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
- **Label:** Verified
- **Correction:** Screen first, by owner choice. Full validation after research
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) §3
- **Remaining dependencies:** Q-07 signed approval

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
- **Label:** Verified
- **Correction:** Director recommends, CoS decides
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) stage 2 gate, [13](./13-decision-authority-matrix.md) §3
- **Remaining dependencies:** Q-08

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
- **Label:** Verified
- **Correction:** Agent is the actor, skill is the method; both accepted until the switch
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) §5, [05](./05-agent-and-component-migration-matrix.md) §7
- **Remaining dependencies:** Q-04; C3, C6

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
- **Label:** Verified
- **Correction:** Director may ask only; may not choose the reviewer
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) §5.1, [13](./13-decision-authority-matrix.md) §3
- **Remaining dependencies:** Q-05; PC-03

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
- **Label:** Verified
- **Correction:** Existing folder name kept
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §6
- **Remaining dependencies:** PC-02; Q-11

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
- **Label:** Verified
- **Correction:** Existing queue kept
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §6
- **Remaining dependencies:** PC-01; Q-11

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
- **Label:** Verified
- **Correction:** Four approval points, mapped to existing `APR` scopes
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §7
- **Remaining dependencies:** Q-06; P1 fix under #69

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
- **Label:** Verified
- **Correction:** No wider layer `06` right needed
- **Revised status:** Designed
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §3, [09](./09-target-specification.md) §6
- **Remaining dependencies:** Q-12, Q-24; PC-19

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
- **Label:** Verified
- **Correction:** Names mapped to existing records; two new types and one for reviews
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6
- **Remaining dependencies:** S-2; P-4; Q-24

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
- **Label:** Verified
- **Correction:** CoS to `validated`, owner to `authoritative`, as in code
- **Revised status:** Owner decision
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §1
- **Remaining dependencies:** Q-13; PC-08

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
- **Label:** Proposed
- **Correction:** Analyst drafts, CoS validates
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) stage [11](./11-workflow-operating-model.md), [12](./12-agent-performance-framework.md)
- **Remaining dependencies:** B5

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
- **Label:** Verified
- **Correction:** Read-only for two roles
- **Revised status:** Owner decision
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §6, [09](./09-target-specification.md) §6.2
- **Remaining dependencies:** Q-14; P-7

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
- **Label:** Verified
- **Correction:** Owner export, data dictionary, unknowns kept
- **Revised status:** Designed
- **Related documents:** [12](./12-agent-performance-framework.md) Part A
- **Remaining dependencies:** Q-19; what Etsy can export is unverified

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
- **Label:** Inferred
- **Correction:** None here. Phase C prerequisite
- **Revised status:** Tracked elsewhere
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §8
- **Remaining dependencies:** #53, #69; Q-27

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
- **Label:** Verified
- **Correction:** QA-2 with fixed reference and deviation list
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) §5
- **Remaining dependencies:** Q-15; S-3, S-5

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
- **Label:** Verified
- **Correction:** 5b manifest and 5c final-file QA
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) stages 5b, 5c
- **Remaining dependencies:** S-2, S-3, S-6; Q-23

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
- **Label:** Verified
- **Correction:** Classed Deferred to Phase 2, with reactivation terms
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §9
- **Remaining dependencies:** Q-19, Q-25; dated exception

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
- **Label:** Verified
- **Correction:** Each duty classed, with owner and review point
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §9
- **Remaining dependencies:** Q-19, Q-25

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
- **Label:** Verified
- **Correction:** Owner builds; Architect records the files
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) stage 5b
- **Remaining dependencies:** Q-16; customization document and OD-07 wording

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
- **Label:** Inferred
- **Correction:** Skill split; own folder and record per role
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6, §8
- **Remaining dependencies:** B6; PC-20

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
- **Label:** Verified
- **Correction:** Scenarios, denied cases first
- **Revised status:** Designed
- **Related documents:** [15](./15-simulation-and-acceptance-plan.md)
- **Remaining dependencies:** Phase D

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
- **Label:** Verified
- **Correction:** States, drain, rollback per part
- **Revised status:** Designed
- **Related documents:** [06](./06-integration-roadmap.md) Phase C, [05](./05-agent-and-component-migration-matrix.md) §7, [15](./15-simulation-and-acceptance-plan.md) §3
- **Remaining dependencies:** Drive read for open items; MIG tests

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
- **Label:** Verified
- **Correction:** Package names used
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §2
- **Remaining dependencies:** customization document still uncorrected; PC-07, PC-14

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
- **Label:** Verified
- **Correction:** Hash list outside the approved files
- **Revised status:** Owner decision
- **Related documents:** [17](./17-implementation-readiness-assessment.md)
- **Remaining dependencies:** #45, #46; PC-13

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
- **Label:** Unverified
- **Correction:** Recorded, not resolved
- **Revised status:** Owner decision
- **Related documents:** [13](./13-decision-authority-matrix.md) §6
- **Remaining dependencies:** Q-02, Q-26; approval state of the Drive documents unknown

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
- **Label:** Verified
- **Correction:** Classes, redactions and provisional decision recorded
- **Revised status:** Owner decision
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §9
- **Remaining dependencies:** Q-17 decision record; PC-11

### AH-039 — Screening before research uses a score built for validation

- **Files:** `skills/specialist/product-opportunity-and-va-specification/SKILL.md` steps 3 and 5
- **Existing:** Unknown scores 0 with the full denominator. Demand and pain are 35 of 100 points; build needs 75; under 55 is skip or defer.
- **Proposed:** Version 0.2 of 09 ran this before customer research and let weak concepts stop.
- **Nature:** Genuine conflict
- **Risk:** Untested ideas are rejected because evidence was never collected.
- **Resolution:** Two decisions with different rules. Unknown can never reject.
- **Depends on:** AH-013
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Label:** Verified
- **Correction:** Screening criteria, disqualifiers and reopening rules
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) §3
- **Remaining dependencies:** Q-22; PC-17

### AH-040 — Commercial validation was placed before customer evidence

- **Files:** 09 version 0.2 section 5; pipeline `3_commercial_validation`
- **Existing:** Validation follows research and assessment.
- **Proposed:** Version 0.2 put validation at the 1 gate.
- **Nature:** Error in version 0.2
- **Risk:** Commercial case accepted without buyers' evidence.
- **Resolution:** Move it to the 2 gate. The owner's screen-first choice stays.
- **Depends on:** AH-039
- **Owner approval:** Yes, with Q-07
- **Issue:** #46
- **Label:** Verified
- **Correction:** 2 gate
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §5, [11](./11-workflow-operating-model.md) §4
- **Remaining dependencies:** Q-07 signed approval

### AH-041 — Six QA workflows, three review types

- **Files:** `schemas/quality-review.schema.json`; `core/write_policy.py` `verify_deliverable_qa`
- **Existing:** Three types. The gate reads the latest verdict per type and record.
- **Proposed:** Six separate QA workflows.
- **Nature:** Genuine gap
- **Risk:** Two checks under one type: a later pass hides an earlier fail.
- **Resolution:** One type per check. Keep `educational_qa` for accuracy.
- **Depends on:** AH-015, AH-028
- **Owner approval:** Yes
- **Issue:** #47, #49
- **Label:** Verified
- **Correction:** QA-1 to QA-6 with types
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) §5
- **Remaining dependencies:** S-3 to S-5; Q-23

### AH-042 — Blueprint and built files have no record

- **Files:** `schemas/deliverable.schema.json`; `schemas/agent-handoff.schema.json`
- **Existing:** No type for either.
- **Proposed:** Version 0.2 kept the blueprint inside a handoff.
- **Nature:** Genuine gap
- **Risk:** No version or hash to bind QA and approval to.
- **Resolution:** Two deliverable types, one writer each.
- **Depends on:** AH-021, AH-028
- **Owner approval:** Yes
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** Record map
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6
- **Remaining dependencies:** S-2, S-6

### AH-043 — Open work under an old ID is stranded at the switch

- **Files:** `core/write_policy.py` `_check_layer`, `_check_owner_records`; `services/validation_service.py`
- **Existing:** Only the assignee or CoS changes a task. A deliverable's author cannot change.
- **Proposed:** Old IDs become deprecated in one commit.
- **Nature:** Genuine gap
- **Risk:** Tasks and drafts that no active role may finish.
- **Resolution:** Drain, then freeze, then switch.
- **Depends on:** AH-034
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified for ownership rules; Inferred for effect
- **Correction:** Drain table and MIG-07 to MIG-09
- **Revised status:** Designed
- **Related documents:** [05](./05-agent-and-component-migration-matrix.md) §7, [15](./15-simulation-and-acceptance-plan.md) §3
- **Remaining dependencies:** Drive read; P4 behaviour

### AH-044 — One file hash no longer covers the design

- **Files:** 09 version 0.2 section 16; issue #46
- **Existing:** Approval binds to one exact version.
- **Proposed:** Rules now sit in several files; the old approval table sat inside the approved file.
- **Nature:** Process gap
- **Risk:** Part of the design is unapproved, or signing changes the approved hash.
- **Resolution:** Approve a hash list kept in a separate file.
- **Depends on:** AH-036
- **Owner approval:** Yes
- **Issue:** #46
- **Label:** Verified
- **Correction:** Hash list in the readiness report
- **Revised status:** Owner decision
- **Related documents:** [17](./17-implementation-readiness-assessment.md)
- **Remaining dependencies:** Q-28

### AH-045 — Director can neither write decisions nor answer handoffs

- **Files:** `core/write_policy.py` `SPECIALIST_PROTECTED_PREFIXES`, `_check_record`; `schemas/decision.schema.json`
- **Existing:** The Decision Ledger is closed to all but owner and CoS. Only the sender or CoS changes a handoff.
- **Proposed:** Version 0.2 gave the Director a commercial `DEC`; the package has Opportunity Intelligence write one.
- **Nature:** Genuine gap
- **Risk:** Decisions refused, or a wide new right granted.
- **Resolution:** Director recommends in a handoff; CoS writes the `DEC`. Add a narrow right to answer handoffs addressed to it.
- **Depends on:** AH-007, AH-008
- **Owner approval:** Yes for the handoff right
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** No decision right; P-2 only
- **Revised status:** Corrected in design
- **Related documents:** [13](./13-decision-authority-matrix.md) §3, [09](./09-target-specification.md) §6.2
- **Remaining dependencies:** P-2; PC-18

### AH-046 — Acceptance and specification rules apply to every deliverable

- **Files:** `scripts/workflow/runner.py` `_verify_stage_8c_cos_deliverable_qa`; `core/write_policy.py` `split_deliverables`
- **Existing:** 8c needs CoS acceptance of every non-specification deliverable of the initiative. Anything in `Product Specifications` counts as a specification.
- **Proposed:** Assessments, briefs, blueprints, manifests and reviews become deliverables.
- **Nature:** Genuine conflict
- **Risk:** 8c blocks on working papers; a blueprint in the wrong folder blocks stage 5.
- **Resolution:** Limit 8c to records in the release package. Separate subfolders.
- **Depends on:** AH-042
- **Owner approval:** Yes (gate change)
- **Issue:** #47
- **Label:** Verified
- **Correction:** 8c scope and folders
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6, [05](./05-agent-and-component-migration-matrix.md) §3
- **Remaining dependencies:** B5; test that no release record escapes 8c

### AH-047 — Version 0.2 misstated who promotes knowledge

- **Files:** 09 version 0.2 section 8; `core/write_policy.py` `_check_layer`
- **Existing:** CoS may reach `validated`. Only the owner may set `authoritative` or touch owner policy.
- **Proposed:** "Only the Chief of Staff promotes knowledge."
- **Nature:** Error in version 0.2
- **Risk:** CoS expects a right that code refuses.
- **Resolution:** Six activities with separate authority.
- **Depends on:** AH-022
- **Owner approval:** No
- **Issue:** #48
- **Label:** Verified
- **Correction:** Text corrected
- **Revised status:** Corrected in design
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §1
- **Remaining dependencies:** Q-13

### AH-048 — Roadmap moved the QA actor and stage owners before roles are active

- **Files:** 06 steps C3 and C4; `core/workflow_engine.py`; `core/agent_registry.py` `is_invocable`
- **Existing:** A stage owner must be active. A planned role takes no stage.
- **Proposed:** C3 and C4 switched owners while roles stayed planned.
- **Nature:** Error in version 0.1 of 06
- **Risk:** Validation fails between steps, or both old and new roles act.
- **Resolution:** C1 to C5 add support only. Owners change in C6.
- **Depends on:** AH-034
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** Steps rewritten
- **Revised status:** Corrected in design
- **Related documents:** [06](./06-integration-roadmap.md) Phase C, [05](./05-agent-and-component-migration-matrix.md) §7
- **Remaining dependencies:** MIG-03

### AH-049 — Older tracked files hold a private Drive reference and a shared chat link

- **Files:** `docs/architecture/mem-01-current-state-inventory.md` line 41; `docs/releases/pp-agents-os-2.1/REVIEW.md` line 44
- **Existing:** Both are public now.
- **Proposed:** Not part of the package.
- **Nature:** Existing exposure
- **Risk:** A folder ID grants no access by itself, but it names a private location; a shared link may show a conversation.
- **Resolution:** Owner decides whether to redact and whether to disable the link. Git history keeps the old text.
- **Depends on:** AH-038
- **Owner approval:** Yes
- **Issue:** #69 or a separate fix
- **Label:** Verified
- **Correction:** Recorded only; files not changed
- **Revised status:** Owner decision
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §9
- **Remaining dependencies:** Q-29

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version (`acd402d`) |
| 0.3 | 2026-12-24 | status, correction, documents and dependencies added to all 38; AH-039 to AH-049 added |
