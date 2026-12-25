# 08 — Source and evidence index

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.1 |
| Revision date | 2026-12-25 |
| Status | Draft |
| Sources | as listed |
| Depends on | none |
| Unresolved | inaccessible sources below |

Index: [00](./00-master-index.md).

## Recoverable baseline

Commit `8f9ee45` holds the package as it stood before this revision. Restore any file from it with git.

| File | SHA-256 at `8f9ee45` |
|---|---|
| `01-source-material-digestion.md` | `4b24e91218824f97459222a419c9ad9bb8ab50ac68c830870091f8d319fcc1fe` |
| `02-existing-system-inventory.md` | `8a5ffe58ce3b94ae6c689139e7911108e0eeae2be38c0b87a8cdfa57874a22f2` |
| `03-current-vs-target-comparison.md` | `21e7021e3fea210696fc2635260ecb9a6359314b9d818fa16e79f7ceac38b585` |
| `04-consistency-and-conflict-register.md` | `dc335336681671d6450263b3af265de398bbdf979c70e380db7e56818f0f3cb8` |
| `05-agent-and-component-migration-matrix.md` | `111b426c5e337e49e0cb60ad0f4ee5afd5c13ac99ea1602a084530400d48bea7` |
| `06-integration-roadmap.md` | `90d941e9df35a82beb1867ba034d5ebda99b57d56668767dd821aaeab4f51255` |
| `07-owner-decisions-and-open-questions.md` | `0563b9fc40d1f8cbcd9fc4881844efd6739a7bad6c73d176a37e7937205c09c7` |
| `08-source-and-evidence-index.md` | `62e699a3e0c998c8d33c53fe8011b8ebef8613f97f11d71e5dbd520502bd916f` |
| `09-target-specification.md` | `f750fe242c0df3a4b2999df92d63dbee510de6b31532f91c17b163a545fcf597` |
| `10-package-corrections.md` | `5d2acd077f3a7cf437c8f4dd19a21054024e0badb311868c9a778ba940c07a74` |

## Uploaded sources (not stored here)

| Source | SHA-256 |
|---|---|
| Agent package ZIP | `214259453de9e54eb8510cd42ab549af2b3d7ecaebf39e0b2350a545c4d8f2f5` |
| Final QA report DOCX | `0a32acb465b2c516f22d84362ec7e323ab15ebd1ba4e252dc03d6a672e5eb162` |
| Agent changes DOCX | `b37b2b91282bf626124277146945373110cd4d82bad80d15585743850dbfc963` |
| Agent changes DOCX, received 2026-12-25 (AH-095) | `d0a35d186a4453487f596e44e5540dbfe1712468915018311a4b18969d99cb00` |
| Hierarchy PRD v2.0 DOCX, received 2026-12-25 | `fcc634391dbec2dc7f158a03ab015c48cb81f8c568f6df7f8246c1f43d9d4ad3` |

All three match the source register on `claude/elegant-tesla-a0tgu9`.

## Drive documents (title and date only)

| Document | Date | Used for |
|---|---|---|
| Owner Decision Worksheet (OD-01 to OD-08) | 2026-12-24 | prior selections |
| 03 Organisation Structure | 2026-12-15 | expansion conditions |
| 04 Delegation and Authority Matrix | 2026-12-15 | cited through the prior change specification; not re-read |

Read-only.

## Inaccessible or missing sources

| Source | Search | Effect |
|---|---|---|
| Agent Transformation PRD (the hierarchy PRD was missing too until the owner supplied it on 2026-12-25) | repository branches by file name; Drive by title, then by text, 2026-12-24 | compatibility **Unverified**. Waived by the owner on 2026-12-24, not as a ledger record. A second-hand trace exists in the change specification below |
| System Integrity PRD | same | issues #25 to #32, #69 and the `sys-` documents used instead |
| Workflow engineering planning documents | same | pipeline file and issue #47 used instead |
| Review findings behind the revision brief | not supplied; reviewer not named | the brief's instructions used; the findings themselves **Unverified** |
| Live Drive records, live host, Etsy account | not read for this set | open work, clearances in use and export fields **Unverified** |

The earlier draft specification 0.2.1 and decision pack on `claude/elegant-tesla-a0tgu9` were read for 09.

## Repository

Baseline `feat/cos-baseline` @ `0bd0561a59e27a11f00c0d215df3539a2c4b9c2e`.

| Branch or item | Commit | Use |
|---|---|---|
| `claude/elegant-tesla-a0tgu9` | `d5a0e14` | source register, delta register, corpus inventory |
| `claude/project-thread-kwrisi` | `e11ff9b` | [CoS change specification](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/blob/e11ff9b69435dd19813184141213d39b99318b51/governance/proposals/agent-hierarchy/cos-transformation-change-spec.md): probes, RACI, PRD trace. Models one new agent, so older than the package |
| `claude/sys-69-read-limits` | `12c61d7` | read limits; merged into this branch 2026-12-25, not the baseline |
| `refactor/phase1-context-structure` | `b0d1fae` | alternative roster, unmerged |
| [PR #35](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/pull/35) | `c1ca1c4` | open integrations |
| [PR #70](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/pull/70) | `de5a9ea` | merged integrity and memory stack |

## Issues (read 2026-12-24)

| Issue | State | Role |
|---|---|---|
| #40–#49 | open | hierarchy programme |
| #69 | open | integrity remediation |
| #36–#39 | closed, not planned | Transformation Agent; do not reintroduce |
| #15–#22, #25–#32 | closed (per #40 and #69) | memory and integrity work reused |

## Checks run on the baseline

| Check | Result |
|---|---|
| `python3 scripts/validation/validate_repo.py` | pass: 0 critical, 0 high, 0 medium, 15 low |
| `pytest` unit, contract, integration, security, evaluation (run in parallel) | 370, 55, 239, 357, 9 passed; 1030 total |
| Package registry dry run in a scratch copy | fails; see [03](./03-current-vs-target-comparison.md) §7 |
| `ruff`, memory evaluation script | not run; no code changed |
| Live host, Drive audit, Etsy | not run |

Self-check only. Independent QA (#45) is outstanding.

## Earlier findings carried forward

F1 to F21 are from the delta register, K-F1 to K-F3 from the corpus inventory, both on `claude/elegant-tesla-a0tgu9` @ `d5a0e14`. Status is as recorded there; not rechecked here.

| ID | Subject | Handled by |
|---|---|---|
| F1 | no Product Director | AH-001, AH-002 |
| F2 | #36-#39 closed without evidence | open; 09 keeps the exclusion |
| F3 | two authority levels | AH-002 |
| F4 | delegation to direct reports only | AH-009 |
| F5 | hardcoded identities | AH-003 |
| F6 | handoff routing | fixed at baseline; AH-008, AH-016 remain |
| F7 | stage gates not enforced | runtime gates under #69 |
| F8 | no bottleneck evidence | open; 09 section 17 |
| F9 | unsettled baseline | closed |
| F10 | folder spelling | fixed |
| F11 | folder scopes | open in part; #48 |
| F12 | forged sender | fixed |
| F13 | restricted handoff unreadable by recipient | open; #69 |
| F14 | roster not settled | superseded by the 11-role target, pending a decision record |
| F15 | undated roster change | same as F14 |
| F16 | older Drive documents | AH-037 |
| F17 | redesign page roster | same as F14 |
| F18 | specialists inherit CoS instructions | fixed |
| F19 | AEO routing | fixed |
| F20 | scope against contract | not retested; #48 |
| F21 | planned agents delegable | fixed |
| K-F1 | Constitution layer empty | open; #69, owner |
| K-F2 | no business record classified | AH-026; #69 |
| K-F3 | no per-folder read check | fixed on this branch; open at the baseline; #69 |

## Checks made for version 0.3

| Check | Result |
|---|---|
| Score arithmetic: demand 20 and pain 15 unknown | highest possible 65 of 100 (AH-039) |
| `validate_record` on a `QA` with an extra field; control with a bad verdict | extra field accepted; bad verdict refused. PC-09's earlier reason was wrong |
| Runner and write-policy rules behind AH-041, AH-043, AH-045, AH-046 | read in code, not executed |
| Etsy adapter on PR #35 | five read capabilities: shop, shop listings, listing, inventory, public search. No statistics or orders |
| Repository visibility | public |

## Checks made for version 0.4

All in memory or on a scratch copy, at `46590b1`.

| Check | Result |
|---|---|
| Workflow IDs in current and package agent files | eight shared by different agents |
| Registry load with a copied agent under a new ID and `planned` status | refused: workflow already defined |
| `capture_observation` as two specialists and the QA actor | all accepted |
| `append_provisional_evidence` to layer `08` | specialist accepted; CoS refused |
| `QA` without version and hash | `educational_qa` refused; `deliverable_qa` accepted |
| Runner, completion and handoff rules behind AH-053 to AH-058 | read in code, not executed |

## Checks made for version 0.5

Write rules called in memory with sample records, code unchanged since `0bd0561`.

| Action | Result |
|---|---|
| CoS answers a handoff addressed to it | refused |
| Specialist answers a handoff from the CoS | refused |
| Owner answers any handoff; sender updates its own | allowed |
| CoS rejects, revokes, supersedes or expires a pending approval | refused; owner allowed |
| CoS reassigns a task in five open states; edits an initiative's agents, evidence, provisional knowledge, a proposal | allowed by the write policy. Other services may add limits (probe P4) |
| CoS changes the author of a deliverable | refused |
| Specialist with folder rights accepts another agent's deliverable | refused |
| CoS creates a task for a specialist | allowed |
| Package Drive scopes against the record map | six roles lack a correct output folder |

## Checks made for Phase B

Run on a throwaway copy on 2026-12-24. Results and limits: [23](./23-phase-b-migration-and-tests.md) section 1. The copy and its scripts are not stored, so a reader cannot rerun them. The build steps are in 23 section 2.

| Read for Phase B | Commit |
|---|---|
| PR #35, changed files | `c1ca1c4` |
| `claude/sys-69-read-limits`, changed files | `12c61d7` |

## Review log, 2026-12-24

Self-review by the author. Not independent QA.

| ID | Fix |
|---|---|
| R-1 | Full owner-gated list restored in 09 |
| R-2 | Specification approval gate restored (owner choice) |
| R-3 | Chief of Staff's commissioning right removed from corrections |
| R-4 | Missed handoff and approval lines added |
| R-5 | Stage correction narrowed to stages 3, 6 and 7 |
| R-6 | Five missing corrections added |
| R-7 | Missing record schemas widened in AH-021 |
| R-8 | Builder set provisionally to owner |
| R-9 | Listing-before-build closed by checking at 8b |
| R-10 | Transfers, scope, rollback and approval record added to 09 |
| R-11 | Earlier findings traced |
| R-12 | QA report position added to Q-13 |
| R-13 | Counts corrected |
| R-14 | Step C2 targets clarified |
| R-15 | Commercial validation moved after customer evidence (AH-040) |
| R-16 | Director's `DEC` withdrawn (AH-045) |
| R-17 | Who promotes knowledge corrected (AH-047) |
| R-18 | Steps C3 and C4 made additive (AH-048) |
| R-19 | Approval table moved out of the approved file (AH-044) |
| R-20 | PC-09 reason corrected after a probe |
| R-21 | Stage map evidence for AH-012: issue #40 body, not its comments |
| R-22 | Outside AI review R1, twenty items: [18](./18-review-response-r1.md) |
| R-23 | Second review R2, seven items: [19](./19-review-response-r2.md) |
| R-24 | Phase B design; seven new findings, none of them put into the approved files |
| R-25 | the seven findings are now corrected in 05, 06, 09 and 11; 10, 12, 13, 14 and 15 unchanged |
| R-26 | check of the Phase B design against 13, 14 and the code; six new findings, corrected in version 0.7 |

## Evidence by finding

| Finding | Label | Evidence location |
|---|---|---|
| AH-001 | Verified | `docs/architecture/system-overview.md` §5; `agents/*/IDENTITY.md`; `core/agent_integrity.py` |
| AH-002 | Verified | `governance/agent-registry-policy.yaml`; `core/agent_integrity.py` |
| AH-003 | Verified | `core/identity.py`; `schemas/_base.schema.json`; `services/governance_service.py`; `services/memory_taxonomy.py`; `scripts/governance/enforcer.py`; `workflows/end-to-end-product-pipeline.yaml`; `skills/**/SKILL.md`; `README.md`; `tests/` |
| AH-004 | Verified | `services/governance_service.py`; `scripts/governance/enforcer.py`; `core/component_integrity.py` |
| AH-005 | Verified | `skills/**/SKILL.md` frontmatter; `core/component_integrity.py` |
| AH-006 | Verified | `skills/shared/task-delegation/SKILL.md`; `core/component_integrity.py` |
| AH-007 | Verified | `core/write_policy.py`; `integrations/command_centre/gateway.py` |
| AH-008 | Verified | `core/write_policy.py` `check_handoff_route`; package `AGENTS.md` of opportunity, customer, instructional, architect, SEO, performance |
| AH-009 | Proposed | package `chief-of-staff/TOOLS.yaml`; `core/agent_integrity.py` |
| AH-010 | Inferred | package `opportunity-intelligence/*`, `seo-aeo-listing-optimizer/*` |
| AH-011 | Verified | `workflows/end-to-end-product-pipeline.yaml`; `core/workflow_engine.py`; `core/component_integrity.py` |
| AH-012 | Verified | pipeline YAML; package `product-director/AGENTS.md`; `Agent changes.docx`; QA report §4; issue #40 body |
| AH-013 | Verified | pipeline YAML stages 1–3 |
| AH-014 | Verified | pipeline `3_commercial_validation`; package `chief-of-staff/IDENTITY.md` |
| AH-015 | Verified | `core/write_policy.py`; `core/workflow_engine.py`; `governance/permission-contract.yaml` (`qa_skill`); `skills/educational-quality-assurance/SKILL.md` |
| AH-016 | Verified | package `product-director/TOOLS.yaml`, `AGENTS.md`; skill frontmatter `commissioned_by`; `gateway.py` |
| AH-017 | Verified | `core/write_policy.py`; package `independent-qa/*` |
| AH-018 | Verified | `core/write_policy.py`; `services/memory_service.py`; `scripts/governance/enforcer.py`; `schemas/memory-taxonomy.yaml`; `services/observation_learning_service.py` |
| AH-019 | Verified | `governance/approval-workflow.yaml`; package CoS and Director files |
| AH-020 | Verified | `governance/agent-registry-policy.yaml`; `governance/permission-contract.yaml`; package performance and QA `TOOLS.yaml` |
| AH-021 | Verified | `core/write_policy.py` `SCHEMA_BY_ID_PREFIX`; `schemas/` |
| AH-022 | Verified | `governance/permission-contract.yaml`; `governance/approval-workflow.yaml`; package CoS `AGENTS.md`, `MEMORY.md` |
| AH-023 | Proposed | pipeline `11_performance_review` |
| AH-024 | Verified | package instructional and QA `IDENTITY.md`; `governance/agent-registry-policy.yaml`; `.agents/plugins/learning-commons/` |
| AH-025 | Verified | package `performance-analyst/*`; PR #35 |
| AH-026 | Inferred | `docs/architecture/system-overview.md` §6; issues #42, #53, #69 |
| AH-027 | Verified | `schemas/quality-review.schema.json`; `skills/educational-quality-assurance/SKILL.md` |
| AH-028 | Verified | pipeline YAML; `schemas/quality-review.schema.json` (`reviewed_stage`) |
| AH-029 | Verified | `agents/faceless-marketing/`; `skills/specialist/faceless-marketing-campaigns/` |
| AH-030 | Verified | current `agents/*/RESPONSIBILITIES.md` against package |
| AH-031 | Verified | `workflows/end-to-end-product-pipeline.yaml`; `governance/approval-workflow.yaml`; `skills/specialist/product-opportunity-and-va-specification/`; `Agent changes.docx` |
| AH-032 | Inferred | package `TOOLS.yaml` (opportunity, instructional, architect) |
| AH-033 | Verified | `tests/` (IDs and stage keys in many modules) |
| AH-034 | Verified | `agents/`; package root |
| AH-035 | Verified | `Agent changes.docx`; package |
| AH-036 | Verified | package `IDENTITY.md` files; issue #46 |
| AH-037 | Unverified | Drive: Organisation Structure and Delegation and Authority Matrix (both 2026-12-15) |
| AH-038 | Verified | Drive: Owner Decision Worksheet (2026-12-24), OD-08 |
| AH-039 | Verified | `skills/specialist/product-opportunity-and-va-specification/SKILL.md` step 3 and "Operating decisions" |
| AH-040 | Verified | 09 version 0.2 section 5; pipeline `3_commercial_validation` |
| AH-041 | Verified | `schemas/quality-review.schema.json`; `core/write_policy.py` `verify_deliverable_qa` |
| AH-042 | Verified | `schemas/deliverable.schema.json`; `schemas/agent-handoff.schema.json` |
| AH-043 | Verified for ownership rules; Inferred for effect | `core/write_policy.py` `_check_layer`, `_check_owner_records`; `services/validation_service.py` |
| AH-044 | Verified | 09 version 0.2 section 16; issue #46 |
| AH-045 | Verified | `core/write_policy.py` `SPECIALIST_PROTECTED_PREFIXES`, `_check_record`; `schemas/decision.schema.json` |
| AH-046 | Verified | `scripts/workflow/runner.py` `_verify_stage_8c_cos_deliverable_qa`; `core/write_policy.py` `split_deliverables` |
| AH-047 | Verified | 09 version 0.2 section 8; `core/write_policy.py` `_check_layer` |
| AH-048 | Verified | 06 steps C3 and C4; `core/workflow_engine.py`; `core/agent_registry.py` `is_invocable` |
| AH-049 | Verified | `docs/architecture/mem-01-current-state-inventory.md` line 41; `docs/releases/pp-agents-os-2.1/REVIEW.md` line 44 |
| AH-050 | Verified | 11 version 0.3, stages 5, 5c, 8b |
| AH-051 | Verified | `core/agent_integrity.py` `check_workflows`, `check_authority`; package `WORKFLOWS.yaml` |
| AH-052 | Verified | `schemas/quality-review.schema.json`; `core/write_policy.py` `verify_deliverable_qa` |
| AH-053 | Verified | `core/write_policy.py` `check_completion`; `scripts/workflow/runner.py` `_verify_stage_8b_gtm_claim_qa`, `_verify_approved_target`, `_recheck_passed_gates` |
| AH-054 | Verified | 11 version 0.3 section 4; `scripts/workflow/runner.py` `run` |
| AH-055 | Verified | 09 section 6, 12 section 1, 13 section 2, 14 section 6; `governance/permission-contract.yaml` |
| AH-056 | Verified | `core/write_policy.py` `_check_record` |
| AH-057 | Verified | 05 version 0.3 section 7; `schemas/task.schema.json`; `schemas/initiative.schema.json`; `scripts/workflow/runner.py` |
| AH-058 | Verified | `scripts/workflow/runner.py` `run`; `core/workflow_engine.py` |
| AH-059 | Verified for tools; Proposed for checks | 11 version 0.3 section 5.3; `governance/agent-registry-policy.yaml` tools; `skills/educational-quality-assurance/SKILL.md` |
| AH-060 | Verified | 11 version 0.3 section 3 |
| AH-061 | Verified | 11 version 0.3 WF-08 |
| AH-062 | Verified | 00 and 17 version 0.3 |
| AH-063 | Verified | `governance/approval-workflow.yaml`; `schemas/agent-handoff.schema.json`; stage 10 |
| AH-064 | Verified | `governance/approval-workflow.yaml` `owner_cadence` |
| AH-065 | Verified | 15 version 0.3 |
| AH-066 | Verified | 01, 04, 09, 10, 11, 16 version 0.3 |
| AH-067 | Verified | 05 version 0.4 section 7.1; `core/write_policy.py` `check_handoff_route`, `_check_layer` |
| AH-068 | Verified | `services/governance_service.py`; `scripts/governance/enforcer.py`; `integrations/command_centre/gateway.py`; `core/workflow_engine.py`; `core/component_integrity.py` |
| AH-069 | Verified | `integrations/command_centre/gateway.py` `_transition_deliverable`; `core/write_policy.py` `_check_layer`, `_check_review_marks` |
| AH-070 | Verified | 15 version 0.4, SIM-S09, SIM-F11 |
| AH-071 | Verified | 11 version 0.4, stages 5d, 8, 9, 10 |
| AH-072 | Verified | package `TOOLS.yaml` of eight roles; `core/write_policy.py` `_specialist_allowed_scopes` |
| AH-073 | Verified | `agents/faceless-marketing/RESPONSIBILITIES.md` |
| AH-074 | Inferred | 11 section 4; 09 section 3 |
| AH-075 | Verified | both action lists; probe at M2 |
| AH-076 | Verified | `core/authority_integrity.py` `check_contract_limits`; `scripts/validation/validate_repo.py` `PIPELINE` |
| AH-077 | Verified | `core/component_integrity.py` `_EXTERNAL_STAGE` |
| AH-078 | Verified | `core/workflow_engine.py`; scratch run of both files |
| AH-079 | Verified | both action lists, row `agent-customer-intelligence` |
| AH-080 | Verified | scratch run of the full suite, 23 section 1 |
| AH-081 | Verified | `schemas/deliverable.schema.json` properties |
| AH-082 | Verified | `core/write_policy.py` `_check_layer`; `tests/security/test_write_authority.py`; run on the copy, before and after |
| AH-083 | Verified | `schemas/decision.schema.json` properties; run on the copy, before and after |
| AH-084 | Verified | 09 version 0.6 P-1 against 13 section 3; run on the copy, before and after |
| AH-085 | Verified | `core/write_policy.py` `check`, `verify_deliverable_qa`; run on the copy, before and after |
| AH-086 | Verified | 05 version 0.6 section 2, 21 version 0.2 section 3, package `WORKFLOWS.yaml` files; validator run on the copy |
| AH-087 | Verified | `core/write_policy.py` `split_deliverables`; run on the copy, before and after |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version (`acd402d`) |
| 0.3 | 2026-12-24 | baseline hashes, missing sources, new checks, log and evidence rows |
| 0.4 | 2026-12-24 | review R1 checks and evidence rows |
| 0.5 | 2026-12-24 | review R2 checks and evidence rows |
| 0.6 | 2026-12-24 | Phase B checks and evidence rows |
| 0.7 | 2026-12-24 | review log |
| 0.8 | 2026-12-24 | evidence rows for AH-082 to AH-087 |
| 0.9 | 2026-12-25 | two source hashes added |
| 1.0 | 2026-12-25 | read limits on this branch |
| 1.1 | 2026-12-25 | the hierarchy PRD is no longer listed as missing |
