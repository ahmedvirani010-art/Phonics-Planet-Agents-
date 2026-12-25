# 10 — Package corrections

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.9 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED. A list only: no package file is edited or stored here |
| Sources | uploaded package, hash in [08](./08-source-and-evidence-index.md) |
| Depends on | [09](./09-target-specification.md), [11](./11-workflow-operating-model.md), [13](./13-decision-authority-matrix.md) |
| Unresolved | Q-15 (edition and date). Q-11, Q-17 and Q-24 are settled for design text; the signature in D2 confirms them ([07](./07-owner-decisions-and-open-questions.md)) |

Index: [00](./00-master-index.md).

Locations are `file:line` inside the package. Locations were found by pattern and hand selection. Re-read each line before editing it.

## Summary

| ID | Correction | Files | Reference |
|---|---|---|---|
| PC-01 | Approval inbox folder | 52 | AH-018, Q-11 |
| PC-02 | QA report folder | 3 | AH-017, Q-11 |
| PC-03 | QA commissioning by the Director, and "dotted-line" wording | 20 | AH-016, Q-05 |
| PC-04 | Specialist-to-specialist handoffs | 17 | AH-008, Q-10 |
| PC-05 | Approval for every action | 31 | AH-019, Q-06 |
| PC-06 | Stage numbers | 40 | AH-012, Q-07 |
| PC-07 | Optimizer named twice | 3 | AH-035 |
| PC-08 | Knowledge promotion | 19 | AH-022, Q-13 |
| PC-09 | UFLI deviation field | 6 | AH-027, Q-15 |
| PC-10 | Builder | 0 | AH-031, Q-16 |
| PC-11 | Owner name and business figures | 36 | AH-038, Q-17 |
| PC-12 | Learning Commons declaration | 5 | AH-024, Q-14 |
| PC-13 | Sign-off statements | 2 | AH-036 |
| PC-14 | "PR #3" labels | 10 | AH-035 |
| PC-15 | Director "complete control" | 2 | AH-014, AH-016 |
| PC-16 | Director publishing approval spelling | 1 | AH-002 |
| PC-17 | Screening as elimination | 2 | AH-039, AH-040, Q-22 |
| PC-18 | Decision records written by a specialist | 4 | AH-045 |
| PC-19 | `EXP` and `LL` drafts in layer `06` | 7 | AH-020, AH-021, Q-24 |
| PC-20 | One skill in three roles | 3 | AH-032 |
| PC-21 | Workflow IDs held by current agents | 3 | AH-051 |
| PC-22 | Layer `06` in Drive scopes | 2 | AH-020, AH-055 |
| PC-23 | Drive scopes against output folders | 8 | AH-072 |
| PC-24 | Approval skills declared for roles that may not use them | 9 | AH-086 |
| PC-25 | Read lists wider than need-to-know | 10 | AH-107 |

## PC-01 — Approval inbox folder

- **Current:** `Owner-Approval-Inbox/` with four numbered subfolders
- **Corrected:** `05 - Decisions and Approvals/Owner Approval Queue`; record state by approval status, not subfolder
- **Reason:** Code protects and searches only the existing folder
- **Reference:** AH-018, Q-11

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 7, 16, 40, 43, 44, 45 |
| `chief-of-staff/EVALUATION.md` | 5 |
| `chief-of-staff/IDENTITY.md` | 32 |
| `chief-of-staff/MEMORY.md` | 7, 17, 18, 21 |
| `chief-of-staff/README.md` | 3 |
| `chief-of-staff/RESPONSIBILITIES.md` | 5, 18 |
| `content-distribution/AGENTS.md` | 11 |
| `content-distribution/EVALUATION.md` | 6 |
| `content-distribution/IDENTITY.md` | 25 |
| `content-distribution/MEMORY.md` | 6, 12 |
| `content-distribution/RESPONSIBILITIES.md` | 13 |
| `content-distribution/SOUL.md` | 8 |
| `customer-intelligence/AGENTS.md` | 16 |
| `customer-intelligence/IDENTITY.md` | 25 |
| `customer-intelligence/MEMORY.md` | 6, 13 |
| `customer-intelligence/RESPONSIBILITIES.md` | 13 |
| `development/AGENTS.md` | 3 |
| `development/EVALUATION.md` | 6 |
| `development/IDENTITY.md` | 24 |
| `development/MEMORY.md` | 6, 12 |
| `development/RESPONSIBILITIES.md` | 12 |
| `independent-qa/AGENTS.md` | 26 |
| `independent-qa/IDENTITY.md` | 24 |
| `independent-qa/MEMORY.md` | 6 |
| `independent-qa/SOUL.md` | 9 |
| `instructional-intelligence/AGENTS.md` | 3 |
| `instructional-intelligence/IDENTITY.md` | 26 |
| `instructional-intelligence/MEMORY.md` | 6, 12 |
| `opportunity-intelligence/AGENTS.md` | 6, 27 |
| `opportunity-intelligence/EVALUATION.md` | 6 |
| `opportunity-intelligence/IDENTITY.md` | 28 |
| `opportunity-intelligence/MEMORY.md` | 6 |
| `opportunity-intelligence/RESPONSIBILITIES.md` | 15 |
| `performance-analyst/AGENTS.md` | 17 |
| `performance-analyst/EVALUATION.md` | 5 |
| `performance-analyst/IDENTITY.md` | 23 |
| `performance-analyst/MEMORY.md` | 6, 12 |
| `performance-analyst/RESPONSIBILITIES.md` | 9 |
| `performance-analyst/SOUL.md` | 9 |
| `product-architect/AGENTS.md` | 16 |
| `product-architect/MEMORY.md` | 6, 12 |
| `product-director/AGENTS.md` | 6, 20, 26, 32 |
| `product-director/IDENTITY.md` | 36 |
| `product-director/MEMORY.md` | 6, 12 |
| `product-director/README.md` | 3 |
| `product-director/RESPONSIBILITIES.md` | 8, 22 |
| `seo-aeo-listing-optimizer/AGENTS.md` | 21 |
| `seo-aeo-listing-optimizer/EVALUATION.md` | 7 |
| `seo-aeo-listing-optimizer/IDENTITY.md` | 28 |
| `seo-aeo-listing-optimizer/MEMORY.md` | 6, 12 |
| `seo-aeo-listing-optimizer/RESPONSIBILITIES.md` | 15 |
| `seo-aeo-listing-optimizer/SOUL.md` | 10 |

## PC-02 — QA report folder

- **Current:** `09 - Business Deliverables/Quality Reviews/`
- **Corrected:** `09 - Business Deliverables/Quality Assurance`
- **Reason:** The gate reads only the existing folder
- **Reference:** AH-017, Q-11

| File | Lines |
|---|---|
| `independent-qa/AGENTS.md` | 16 |
| `independent-qa/MEMORY.md` | 7 |
| `independent-qa/TOOLS.yaml` | 12 |

## PC-03 — QA commissioning by the Director

- **Current:** Director commissions QA, and QA accepts that trigger
- **Corrected:** Director requests; only the Chief of Staff commissions. Remove the Director's commissioning tool. The Chief of Staff's own commissioning right stays. Replace every "dotted-line" phrase with "may read verdicts; no reporting or tasking authority"
- **Reason:** Reviewed party must not direct the reviewer
- **Reference:** AH-016, Q-05

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 38, 40 |
| `chief-of-staff/IDENTITY.md` | 31 |
| `chief-of-staff/RESPONSIBILITIES.md` | 7 |
| `chief-of-staff/SOUL.md` | 10 |
| `chief-of-staff/WORKFLOWS.yaml` | 40 |
| `independent-qa/AGENTS.md` | 8, 16 |
| `independent-qa/EVALUATION.md` | 5 |
| `independent-qa/IDENTITY.md` | 24 |
| `independent-qa/README.md` | 3 |
| `independent-qa/RESPONSIBILITIES.md` | 9 |
| `independent-qa/SOUL.md` | 9 |
| `independent-qa/WORKFLOWS.yaml` | 11, 21, 23 |
| `product-architect/AGENTS.md` | 13 |
| `product-director/AGENTS.md` | 18, 19, 20, 25 |
| `product-director/IDENTITY.md` | 34 |
| `product-director/README.md` | 3 |
| `product-director/RESPONSIBILITIES.md` | 7 |
| `product-director/SOUL.md` | 9 |
| `product-director/TOOLS.yaml` | 37 |
| `product-director/WORKFLOWS.yaml` | 22, 25 |

## PC-04 — Specialist-to-specialist handoffs

- **Current:** Handoffs sent straight to another specialist
- **Corrected:** Send to `agent-product-director`, who relays
- **Reason:** Peer routes are rejected and not wanted
- **Reference:** AH-008, Q-10

| File | Lines |
|---|---|
| `customer-intelligence/AGENTS.md` | 16 |
| `customer-intelligence/EVALUATION.md` | 6 |
| `customer-intelligence/WORKFLOWS.yaml` | 21 |
| `instructional-intelligence/AGENTS.md` | 17 |
| `instructional-intelligence/RESPONSIBILITIES.md` | 9 |
| `instructional-intelligence/WORKFLOWS.yaml` | 22, 31 |
| `opportunity-intelligence/AGENTS.md` | 28 |
| `opportunity-intelligence/EVALUATION.md` | 7 |
| `opportunity-intelligence/RESPONSIBILITIES.md` | 9 |
| `opportunity-intelligence/WORKFLOWS.yaml` | 35 |
| `performance-analyst/AGENTS.md` | 16 |
| `performance-analyst/WORKFLOWS.yaml` | 31 |
| `product-architect/AGENTS.md` | 18 |
| `product-architect/RESPONSIBILITIES.md` | 9 |
| `product-architect/WORKFLOWS.yaml` | 33 |
| `seo-aeo-listing-optimizer/RESPONSIBILITIES.md` | 6 |
| `seo-aeo-listing-optimizer/WORKFLOWS.yaml` | 22 |

## PC-05 — Approval for every action

- **Current:** Prior owner approval for every action
- **Corrected:** Initiative approval for research and drafting; approval of each specification after QA; separate approval for owner-gated actions
- **Reason:** Delegation stalls; conflicts with the approval tiers
- **Reference:** AH-019, Q-06

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 14, 17, 44 |
| `chief-of-staff/EVALUATION.md` | 5 |
| `chief-of-staff/IDENTITY.md` | 12, 33 |
| `chief-of-staff/MEMORY.md` | 8 |
| `chief-of-staff/README.md` | 3 |
| `chief-of-staff/RESPONSIBILITIES.md` | 5, 18 |
| `chief-of-staff/SOUL.md` | 8 |
| `content-distribution/IDENTITY.md` | 12, 25 |
| `content-distribution/RESPONSIBILITIES.md` | 13 |
| `customer-intelligence/IDENTITY.md` | 12, 25 |
| `customer-intelligence/RESPONSIBILITIES.md` | 13 |
| `development/IDENTITY.md` | 12 |
| `development/RESPONSIBILITIES.md` | 12 |
| `independent-qa/IDENTITY.md` | 12 |
| `instructional-intelligence/IDENTITY.md` | 12 |
| `instructional-intelligence/RESPONSIBILITIES.md` | 15 |
| `opportunity-intelligence/AGENTS.md` | 27 |
| `opportunity-intelligence/EVALUATION.md` | 6 |
| `opportunity-intelligence/IDENTITY.md` | 12, 28 |
| `opportunity-intelligence/RESPONSIBILITIES.md` | 15 |
| `performance-analyst/IDENTITY.md` | 12 |
| `performance-analyst/RESPONSIBILITIES.md` | 14 |
| `product-architect/IDENTITY.md` | 12 |
| `product-director/AGENTS.md` | 6, 32 |
| `product-director/IDENTITY.md` | 12, 36 |
| `product-director/MEMORY.md` | 12 |
| `product-director/README.md` | 3 |
| `product-director/RESPONSIBILITIES.md` | 22 |
| `product-director/SOUL.md` | 9 |
| `seo-aeo-listing-optimizer/IDENTITY.md` | 12, 28 |
| `seo-aeo-listing-optimizer/RESPONSIBILITIES.md` | 15 |

## PC-06 — Stage numbers

- **Current:** Package stages 3, 6 and 7
- **Corrected:** 3 becomes 3A and 3B (commercial validation becomes the 2 gate); 6 becomes 8b; 7 becomes 11. Stages 1, 2, 4, 5, 8c and 10 keep their numbers
- **Reason:** One stage map
- **Reference:** AH-012, Q-07

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 37, 38 |
| `chief-of-staff/IDENTITY.md` | 31, 32 |
| `content-distribution/AGENTS.md` | 11 |
| `content-distribution/EVALUATION.md` | 5 |
| `content-distribution/SOUL.md` | 8 |
| `content-distribution/WORKFLOWS.yaml` | 24 |
| `customer-intelligence/AGENTS.md` | 11 |
| `customer-intelligence/EVALUATION.md` | 3 |
| `customer-intelligence/IDENTITY.md` | 23 |
| `customer-intelligence/RESPONSIBILITIES.md` | 6 |
| `independent-qa/AGENTS.md` | 18 |
| `independent-qa/IDENTITY.md` | 24 |
| `independent-qa/README.md` | 3 |
| `independent-qa/RESPONSIBILITIES.md` | 4, 7 |
| `independent-qa/WORKFLOWS.yaml` | 22, 23 |
| `instructional-intelligence/AGENTS.md` | 9 |
| `instructional-intelligence/IDENTITY.md` | 23 |
| `instructional-intelligence/README.md` | 3 |
| `instructional-intelligence/RESPONSIBILITIES.md` | 13 |
| `instructional-intelligence/WORKFLOWS.yaml` | 12 |
| `opportunity-intelligence/IDENTITY.md` | 25 |
| `performance-analyst/AGENTS.md` | 8 |
| `performance-analyst/IDENTITY.md` | 21 |
| `performance-analyst/README.md` | 3 |
| `performance-analyst/RESPONSIBILITIES.md` | 6 |
| `performance-analyst/WORKFLOWS.yaml` | 10, 11 |
| `product-architect/AGENTS.md` | 6, 8 |
| `product-architect/IDENTITY.md` | 23, 25, 30 |
| `product-architect/README.md` | 3 |
| `product-architect/WORKFLOWS.yaml` | 12 |
| `product-director/AGENTS.md` | 14, 23, 24, 27 |
| `product-director/EVALUATION.md` | 3, 7 |
| `product-director/IDENTITY.md` | 34, 37 |
| `product-director/RESPONSIBILITIES.md` | 6, 7, 14, 15, 18 |
| `product-director/WORKFLOWS.yaml` | 21, 25, 44 |
| `seo-aeo-listing-optimizer/AGENTS.md` | 21 |
| `seo-aeo-listing-optimizer/EVALUATION.md` | 5 |
| `seo-aeo-listing-optimizer/IDENTITY.md` | 28 |
| `seo-aeo-listing-optimizer/SOUL.md` | 10 |
| `seo-aeo-listing-optimizer/WORKFLOWS.yaml` | 33, 65 |

## PC-07 — Optimizer named twice

- **Current:** Same agent listed as two steps or sources
- **Corrected:** Name it once
- **Reason:** Left over from the merge
- **Reference:** AH-035

| File | Lines |
|---|---|
| `content-distribution/RESPONSIBILITIES.md` | 4 |
| `customer-intelligence/IDENTITY.md` | 29 |
| `product-director/AGENTS.md` | 22 |

## PC-08 — Knowledge promotion

- **Current:** Promotion goes through the owner approval inbox
- **Corrected:** Chief of Staff approves `validated` knowledge; the owner alone approves `authoritative`, policy and Constitution changes
- **Reason:** Matches the permission contract
- **Reference:** AH-022, Q-13

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 45 |
| `chief-of-staff/MEMORY.md` | 17 |
| `chief-of-staff/WORKFLOWS.yaml` | 91 |
| `content-distribution/MEMORY.md` | 12 |
| `customer-intelligence/MEMORY.md` | 13 |
| `development/MEMORY.md` | 12 |
| `instructional-intelligence/MEMORY.md` | 12 |
| `opportunity-intelligence/MEMORY.md` | 12 |
| `performance-analyst/AGENTS.md` | 17 |
| `performance-analyst/EVALUATION.md` | 5 |
| `performance-analyst/IDENTITY.md` | 23 |
| `performance-analyst/RESPONSIBILITIES.md` | 9, 12 |
| `performance-analyst/SOUL.md` | 9 |
| `performance-analyst/WORKFLOWS.yaml` | 22 |
| `product-architect/MEMORY.md` | 12 |
| `product-director/AGENTS.md` | 28 |
| `product-director/MEMORY.md` | 13 |
| `product-director/WORKFLOWS.yaml` | 46 |
| `seo-aeo-listing-optimizer/MEMORY.md` | 12 |

## PC-09 — UFLI deviation field

- **Current:** `ufli_deviations` section with no schema field
- **Corrected:** Keep, after the quality-review schema defines it
- **Reason:** The schema accepts the unknown field but checks nothing in it, so a deviation could be malformed and still pass (probe, 2026-12-24)
- **Reference:** AH-027, Q-15

| File | Lines |
|---|---|
| `chief-of-staff/WORKFLOWS.yaml` | 42, 78 |
| `independent-qa/AGENTS.md` | 14, 16, 23, 26 |
| `independent-qa/MEMORY.md` | 12 |
| `independent-qa/WORKFLOWS.yaml` | 20 |
| `instructional-intelligence/WORKFLOWS.yaml` | 21 |
| `product-director/WORKFLOWS.yaml` | 23, 33 |

## PC-10 — Builder

- **Current:** No external VA; owner builds
- **Corrected:** **No package change.** It matches the provisional answer. Correct the customization document and the OD-07 wording
- **Reason:** Sources disagree
- **Reference:** AH-031, Q-16

## PC-11 — Owner name and business figures

- **Current:** Owner's first name and business figures in agent files
- **Corrected:** Replace with "business owner" and a reference to the Drive record that holds each figure
- **Reason:** This repository is public and holds no business memory
- **Reference:** AH-038, Q-17

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 8, 14, 27, 28, 44 |
| `chief-of-staff/EVALUATION.md` | 7, 9 |
| `chief-of-staff/IDENTITY.md` | 33, 34, 38 |
| `chief-of-staff/MEMORY.md` | 21 |
| `chief-of-staff/README.md` | 3 |
| `chief-of-staff/RESPONSIBILITIES.md` | 4, 19 |
| `chief-of-staff/SOUL.md` | 7, 11 |
| `content-distribution/AGENTS.md` | 9 |
| `content-distribution/EVALUATION.md` | 5 |
| `content-distribution/IDENTITY.md` | 25, 29 |
| `content-distribution/SOUL.md` | 8 |
| `development/IDENTITY.md` | 24 |
| `opportunity-intelligence/AGENTS.md` | 24, 25 |
| `opportunity-intelligence/EVALUATION.md` | 3, 6 |
| `opportunity-intelligence/IDENTITY.md` | 27, 28, 32 |
| `opportunity-intelligence/README.md` | 3 |
| `opportunity-intelligence/RESPONSIBILITIES.md` | 4, 7, 12 |
| `opportunity-intelligence/SOUL.md` | 7 |
| `performance-analyst/AGENTS.md` | 10 |
| `performance-analyst/EVALUATION.md` | 4 |
| `performance-analyst/IDENTITY.md` | 24, 28 |
| `performance-analyst/README.md` | 3 |
| `performance-analyst/RESPONSIBILITIES.md` | 6 |
| `performance-analyst/SOUL.md` | 7 |
| `product-architect/EVALUATION.md` | 3 |
| `product-architect/IDENTITY.md` | 26 |
| `product-architect/SOUL.md` | 6 |
| `product-director/AGENTS.md` | 9 |
| `product-director/EVALUATION.md` | 3 |
| `product-director/IDENTITY.md` | 36, 37, 41 |
| `product-director/README.md` | 3 |
| `product-director/RESPONSIBILITIES.md` | 5, 9, 12, 22 |
| `product-director/SOUL.md` | 6 |
| `seo-aeo-listing-optimizer/IDENTITY.md` | 28 |
| `seo-aeo-listing-optimizer/RESPONSIBILITIES.md` | 18 |
| `seo-aeo-listing-optimizer/SOUL.md` | 10 |

## PC-12 — Learning Commons declaration

- **Current:** Two roles use the plugin, but their `TOOLS.yaml` does not declare it
- **Corrected:** Declare it read-only in both `TOOLS.yaml` files and in the registry policy
- **Reason:** Undeclared tool
- **Reference:** AH-024, Q-14

| File | Lines |
|---|---|
| `independent-qa/IDENTITY.md` | 26 |
| `independent-qa/RESPONSIBILITIES.md` | 4 |
| `instructional-intelligence/AGENTS.md` | 7 |
| `instructional-intelligence/IDENTITY.md` | 27 |
| `instructional-intelligence/RESPONSIBILITIES.md` | 4 |

## PC-13 — Sign-off statements

- **Current:** Files state that owner decisions are signed off
- **Corrected:** Remove, or cite the hash-bound approval record once it exists
- **Reason:** A statement is not an approval
- **Reference:** AH-036

| File | Lines |
|---|---|
| `chief-of-staff/IDENTITY.md` | 34 |
| `product-director/IDENTITY.md` | 37 |

## PC-14 — "PR #3" labels

- **Current:** Activation tied to "PR #3"
- **Corrected:** Say "Phase 2 activation"
- **Reason:** The label is not a GitHub pull request
- **Reference:** AH-035

| File | Lines |
|---|---|
| `chief-of-staff/MEMORY.md` | 24 |
| `chief-of-staff/SOUL.md` | 11 |
| `development/AGENTS.md` | 1, 3, 7 |
| `development/EVALUATION.md` | 1 |
| `development/IDENTITY.md` | 22, 24, 28 |
| `development/MEMORY.md` | 1, 5 |
| `development/README.md` | 3 |
| `development/RESPONSIBILITIES.md` | 1, 3 |
| `development/SOUL.md` | 8 |
| `product-director/IDENTITY.md` | 33 |

## PC-15 — Director "complete control"

- **Current:** Director has complete operational control over product development
- **Corrected:** Control of sequencing and rework inside an approved initiative; no QA, acceptance or approval rights
- **Reason:** Wider than issue #46 allows
- **Reference:** AH-014, AH-016

| File | Lines |
|---|---|
| `product-director/IDENTITY.md` | 37 |
| `product-director/RESPONSIBILITIES.md` | 4 |

## PC-16 — Director publishing approval spelling

- **Current:** `external-publishing-and-live-listings`
- **Corrected:** `external-publishing`, or define both spellings on the new level
- **Reason:** The registry dry run rejected the Director
- **Reference:** AH-002

| File | Lines |
|---|---|
| `product-director/IDENTITY.md` | 17 |

## PC-17 — Screening as elimination

- **Current:** Concepts are killed at stage 1 on commercial grounds, before customer evidence
- **Corrected:** Advance, hold or stop; stop only on a hard disqualifier, confirmed by the Chief of Staff
- **Reason:** Early rejection on missing evidence
- **Reference:** AH-039, AH-040, Q-22

| File | Lines |
|---|---|
| `product-director/AGENTS.md` | 10 |
| `opportunity-intelligence/SOUL.md` | 7 |

## PC-18 — Decision records written by a specialist

- **Current:** Opportunity Intelligence produces the `DEC`
- **Corrected:** It writes the assessment; the Chief of Staff writes the `DEC`
- **Reason:** The Decision Ledger is closed to specialists
- **Reference:** AH-045

| File | Lines |
|---|---|
| `opportunity-intelligence/RESPONSIBILITIES.md` | 7 |
| `opportunity-intelligence/README.md` | 3 |
| `opportunity-intelligence/AGENTS.md` | 21, 27 |
| `opportunity-intelligence/EVALUATION.md` | 3 |

## PC-19 — `EXP` and `LL` drafts in layer `06`

- **Current:** The analyst writes draft records with these IDs in layer `06`
- **Corrected:** `performance_review` in layer `09`, and `OBS` for each lesson
- **Reason:** Those IDs have no schema; the folder accepts observations only
- **Reference:** AH-020, AH-021, Q-24

| File | Lines |
|---|---|
| `performance-analyst/AGENTS.md` | 8, 13 |
| `performance-analyst/IDENTITY.md` | 23 |
| `performance-analyst/MEMORY.md` | 7, 11 |
| `performance-analyst/RESPONSIBILITIES.md` | 7 |
| `performance-analyst/SOUL.md` | 9 |
| `performance-analyst/WORKFLOWS.yaml` | 21, 26 |
| `product-director/AGENTS.md` | 28 |

## PC-20 — One skill in three roles

- **Current:** Three roles list `product-opportunity-and-va-specification`
- **Corrected:** One new skill each
- **Reason:** One writer per output
- **Reference:** AH-032

| File | Lines |
|---|---|
| `opportunity-intelligence/WORKFLOWS.yaml` | 9 |
| `instructional-intelligence/WORKFLOWS.yaml` | 9 |
| `product-architect/WORKFLOWS.yaml` | 9 |

## PC-21 — Workflow IDs held by current agents

- **Current:** eight IDs repeat those of current agents
- **Corrected:** the new IDs in [05](./05-agent-and-component-migration-matrix.md) section 7.4
- **Reason:** The registry refuses to load two definitions with one workflow ID
- **Reference:** AH-051

| File | Lines |
|---|---|
| `content-distribution/WORKFLOWS.yaml` | 11, 25, 36 |
| `product-architect/WORKFLOWS.yaml` | 23 |
| `seo-aeo-listing-optimizer/WORKFLOWS.yaml` | 23, 34, 44, 55 |

## PC-22 — Layer `06` in Drive scopes

- **Current:** two roles list layer `06`
- **Corrected:** remove it; observations go through the memory service
- **Reason:** The scope is refused by the registry policy and is not needed
- **Reference:** AH-020, AH-055

| File | Lines |
|---|---|
| `independent-qa/TOOLS.yaml` | 10 |
| `performance-analyst/TOOLS.yaml` | 12 |

## PC-23 — Drive scopes do not match the output folders

- **Current:** seven of the eight roles below either cannot write their own output or may write far more
- **Corrected:** the scopes in the table. The Chief of Staff keeps its wide scope, limited by the write policy
- **Reason:** The write policy allows a specialist only the folders in its `TOOLS.yaml`. These scopes limit writing, not reading
- **Reference:** AH-072, P-4

| File | Lines | Corrected scope | Change |
|---|---|---|---|
| `product-director/TOOLS.yaml` | 12 to 16 | `03`, `07` own, `09/Release Packages` | remove `02`, `08` and all of `09`; add one folder |
| `opportunity-intelligence/TOOLS.yaml` | 12 to 15 | `02/Product Intelligence`, `03`, `07` own, `08`, `09/Opportunity Assessments` | add output folder |
| `customer-intelligence/TOOLS.yaml` | 11 to 14 | `02/Customer Intelligence`, `03`, `07` own, `08`, `09/Customer Research` | add output folder |
| `instructional-intelligence/TOOLS.yaml` | 12 to 15 | `02/Product Intelligence`, `03`, `07` own, `08`, `09/Instructional Blueprints` | replace `Product Specifications`; add `08` |
| `product-architect/TOOLS.yaml` | 12 to 15 | `02/Product Intelligence`, `03`, `07` own, `08`, `09/Product Specifications`, `09/File Manifests` | add manifests and `08` |
| `seo-aeo-listing-optimizer/TOOLS.yaml` | 12 to 18 | `02/SEO Intelligence`, `02/AEO Intelligence`, `03`, `07` own, `08`, `09/Listing Recommendations`, `09/Marketing Content` | none |
| `performance-analyst/TOOLS.yaml` | 11 to 13 | `03`, `07` own, `08`, `09/Performance Reviews` | remove `06`; add `08` and output folder |
| `independent-qa/TOOLS.yaml` | 10 to 12 | `07` own, `09/Quality Assurance` | remove `06`; correct folder name (PC-02) |

Before Development is activated in Phase 2, it must lose `Product Specifications` too: that folder has one writer.

## PC-24 — Two approval skills in nine roles

- **Current:** `approval-verification` in nine roles, `decision-proposal` in seven of them
- **Corrected:** both lines removed. The CoS and Customer Intelligence keep them, as today
- **Reason:** The CoS prepares approvals and decisions; other roles recommend in a `HOF`. A skill that an agent file names but may not use stops the validator (tried, [23](./23-phase-b-migration-and-tests.md) section 1)
- **Reference:** AH-086

| File | Lines |
|---|---|
| `content-distribution/WORKFLOWS.yaml` | 6, 7 |
| `development/WORKFLOWS.yaml` | 6 |
| `independent-qa/WORKFLOWS.yaml` | 8 |
| `instructional-intelligence/WORKFLOWS.yaml` | 6, 7 |
| `opportunity-intelligence/WORKFLOWS.yaml` | 6, 7 |
| `performance-analyst/WORKFLOWS.yaml` | 6, 7 |
| `product-architect/WORKFLOWS.yaml` | 6, 7 |
| `product-director/WORKFLOWS.yaml` | 6, 7, 16 |
| `seo-aeo-listing-optimizer/WORKFLOWS.yaml` | 6, 7 |

Line 16 of the Director file is inside a workflow. That step becomes a recommendation in a `HOF` to the CoS.

## PC-25 — Read lists wider than need-to-know

- **Current:** the "Authorized Drive Locations" of each `MEMORY.md` give open reading of whole layers, such as `05` and `06`; the Director also `04`, `10`, `11` and `99`
- **Corrected:** the read lists follow [25](./25-role-access-matrix.md) section 1.1. Each file says that other records open only by name
- **Reason:** least privilege (D20). An agent file must not promise what the code refuses
- **Reference:** AH-107, P-10

Files: `MEMORY.md` of `product-director`, `opportunity-intelligence`, `customer-intelligence`, `instructional-intelligence`, `product-architect`, `seo-aeo-listing-optimizer`, `performance-analyst`, `independent-qa`; and of the planned `development` and `content-distribution`, which get no access until activated. The Chief of Staff's file is not affected.

## Not a text correction

| Item | Needed | Reference |
|---|---|---|
| Authority levels, action and skill allowlists | Registry, code and skill changes | AH-002, AH-004, AH-005 |
| Release acceptance QA, screening and validation gates | New pipeline stages | AH-040, AH-041 |
| Final-file QA stage | New pipeline stage; only the planned Development files mention checking assembled files | AH-028 |
| Specification approval gate after QA | New pipeline stage and runtime check | AH-019 |
| Migration map | Not in the package; see [09](./09-target-specification.md) section 2 | AH-034 |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version (`dd6985c`) |
| 0.3 | 2026-12-24 | PC-06, PC-08 and PC-09 corrected; PC-17 to PC-20 added |
| 0.4 | 2026-12-24 | review R1: PC-03 covers all "dotted-line" wording; PC-21 and PC-22 added |
| 0.5 | 2026-12-24 | review R2: PC-23 added; PC-03 gains one line |
| 0.7 | 2026-12-24 | check of Phase B: PC-24 added |
| 0.8 | 2026-12-25 | PC-25 added: read lists (D20) |
| 0.9 | 2026-12-25 | header: settled questions no longer listed as open |
