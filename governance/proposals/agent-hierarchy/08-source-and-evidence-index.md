# 08 — Source and evidence index

**Owner:** business owner.

Set: [01](./01-source-material-digestion.md) · [02](./02-existing-system-inventory.md) · [03](./03-current-vs-target-comparison.md) · [04](./04-consistency-and-conflict-register.md) · [05](./05-agent-and-component-migration-matrix.md) · [06](./06-integration-roadmap.md) · [07](./07-owner-decisions-and-open-questions.md)

## Uploaded sources (not stored here)

| Source | SHA-256 |
|---|---|
| Agent package ZIP | `214259453de9e54eb8510cd42ab549af2b3d7ecaebf39e0b2350a545c4d8f2f5` |
| Final QA report DOCX | `0a32acb465b2c516f22d84362ec7e323ab15ebd1ba4e252dc03d6a672e5eb162` |
| Agent changes DOCX | `b37b2b91282bf626124277146945373110cd4d82bad80d15585743850dbfc963` |

All three match the source register on `claude/elegant-tesla-a0tgu9`.

## Drive documents (title and date only)

| Document | Date | Used for |
|---|---|---|
| Owner Decision Worksheet (OD-01 to OD-08) | 2026-12-24 | prior selections |
| 03 Organisation Structure | 2026-12-15 | expansion conditions |
| 04 Delegation and Authority Matrix | 2026-12-15 | cited through the prior change specification; not re-read |

Read-only. A title search found no Agent Hierarchy or Transformation PRD. The owner waived both on 2026-12-24, in the working session, not as a ledger record.

Later documents in this set: [09 target specification](./09-target-specification.md), [10 package corrections](./10-package-corrections.md). The earlier draft specification 0.2.1 and decision pack on `claude/elegant-tesla-a0tgu9` were read for 09.

## Repository

Baseline `feat/cos-baseline` @ `0bd0561a59e27a11f00c0d215df3539a2c4b9c2e`.

| Branch or item | Commit | Use |
|---|---|---|
| `claude/elegant-tesla-a0tgu9` | `d5a0e14` | source register, delta register, corpus inventory |
| `claude/project-thread-kwrisi` | `e11ff9b` | [CoS change specification](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/blob/e11ff9b69435dd19813184141213d39b99318b51/governance/proposals/agent-hierarchy/cos-transformation-change-spec.md): probes, RACI, PRD trace. Models one new agent, so older than the package |
| `claude/sys-69-read-limits` | `12c61d7` | unmerged read limits |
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
| K-F3 | no per-folder read check | open; #69 |

## Review log, 2026-12-24

Self-review of 09 and 10 by their author. Not independent QA.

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
| AH-012 | Verified | pipeline YAML; package `product-director/AGENTS.md`; `Agent changes.docx`; QA report §4; issue #40 comments |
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
