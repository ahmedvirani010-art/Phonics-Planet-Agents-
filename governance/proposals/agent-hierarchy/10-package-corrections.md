# 10 — Package corrections

**Owner:** business owner.

**PROPOSED. A list only.** No package file is edited or added to this repository. Locations are `file:line` inside the uploaded package (hash in [08](./08-source-and-evidence-index.md)). Basis: [09](./09-target-specification.md). Set: [01](./01-source-material-digestion.md) · [02](./02-existing-system-inventory.md) · [03](./03-current-vs-target-comparison.md) · [04](./04-consistency-and-conflict-register.md) · [05](./05-agent-and-component-migration-matrix.md) · [06](./06-integration-roadmap.md) · [07](./07-owner-decisions-and-open-questions.md)

Locations come from pattern matching. Re-read each line before editing it.

## Summary

| ID | Correction | Files | Reference |
|---|---|---|---|
| PC-01 | Approval inbox folder | 52 | AH-018, Q-11 |
| PC-02 | QA report folder | 3 | AH-017, Q-11 |
| PC-03 | QA commissioning by the Director | 21 | AH-016, Q-05 |
| PC-04 | Specialist-to-specialist handoffs | 9 | AH-008, Q-10 |
| PC-05 | Approval for every action | 23 | AH-019, Q-06 |
| PC-06 | Stage numbers | 61 | AH-012, Q-07 |
| PC-07 | Optimizer named twice | 3 | AH-035 |
| PC-08 | Knowledge promotion | 6 | AH-022, Q-13 |
| PC-09 | UFLI deviation field | 6 | AH-027, Q-15 |
| PC-10 | Builder | 17 | AH-031, Q-16 |
| PC-11 | Owner name and business figures | 36 | AH-038, Q-17 |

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

- **Current:** Director commissions QA by a dotted line; triggers accept it
- **Corrected:** Director requests; only the Chief of Staff commissions. Remove the Director's commissioning tool. Visibility only
- **Reason:** Reviewed party must not direct the reviewer
- **Reference:** AH-016, Q-05

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 38, 40 |
| `chief-of-staff/IDENTITY.md` | 31 |
| `chief-of-staff/RESPONSIBILITIES.md` | 7 |
| `chief-of-staff/SOUL.md` | 10 |
| `chief-of-staff/TOOLS.yaml` | 38 |
| `chief-of-staff/WORKFLOWS.yaml` | 40 |
| `independent-qa/AGENTS.md` | 8, 16 |
| `independent-qa/EVALUATION.md` | 5 |
| `independent-qa/IDENTITY.md` | 24 |
| `independent-qa/README.md` | 3 |
| `independent-qa/RESPONSIBILITIES.md` | 9 |
| `independent-qa/SOUL.md` | 9 |
| `independent-qa/WORKFLOWS.yaml` | 11, 21, 23 |
| `product-architect/AGENTS.md` | 13 |
| `product-director/AGENTS.md` | 18, 20 |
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
| `instructional-intelligence/AGENTS.md` | 17 |
| `instructional-intelligence/RESPONSIBILITIES.md` | 9 |
| `opportunity-intelligence/AGENTS.md` | 28 |
| `opportunity-intelligence/RESPONSIBILITIES.md` | 9 |
| `performance-analyst/AGENTS.md` | 16 |
| `product-architect/AGENTS.md` | 18 |
| `product-architect/RESPONSIBILITIES.md` | 9 |
| `seo-aeo-listing-optimizer/RESPONSIBILITIES.md` | 6 |

## PC-05 — Approval for every action

- **Current:** Prior owner approval for every action
- **Corrected:** Initiative envelope for research, drafting and build; separate approval for owner-gated actions
- **Reason:** Delegation stalls; conflicts with the approval tiers
- **Reference:** AH-019, Q-06

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 14, 44 |
| `chief-of-staff/IDENTITY.md` | 12, 33 |
| `chief-of-staff/RESPONSIBILITIES.md` | 18 |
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
| `opportunity-intelligence/IDENTITY.md` | 12, 28 |
| `opportunity-intelligence/RESPONSIBILITIES.md` | 15 |
| `performance-analyst/IDENTITY.md` | 12 |
| `performance-analyst/RESPONSIBILITIES.md` | 14 |
| `product-architect/IDENTITY.md` | 12 |
| `product-director/AGENTS.md` | 6 |
| `product-director/IDENTITY.md` | 12, 36 |
| `product-director/RESPONSIBILITIES.md` | 22 |
| `seo-aeo-listing-optimizer/IDENTITY.md` | 12, 28 |
| `seo-aeo-listing-optimizer/RESPONSIBILITIES.md` | 15 |

## PC-06 — Stage numbers

- **Current:** Package numbering 1 to 7
- **Corrected:** 1 triage; 2 pain; package 3 becomes 3A and 3B; 4 QA; 5 listing; 5b build; 5c final-file QA; package 6 becomes 8b; package 7 becomes 11
- **Reason:** One stage map
- **Reference:** AH-012, Q-07

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 37, 38 |
| `chief-of-staff/IDENTITY.md` | 31, 32, 34 |
| `chief-of-staff/WORKFLOWS.yaml` | 32, 78 |
| `content-distribution/AGENTS.md` | 3, 8, 11 |
| `content-distribution/EVALUATION.md` | 3, 5 |
| `content-distribution/IDENTITY.md` | 24, 29 |
| `content-distribution/RESPONSIBILITIES.md` | 4, 12 |
| `content-distribution/SOUL.md` | 7, 8 |
| `content-distribution/WORKFLOWS.yaml` | 24 |
| `customer-intelligence/AGENTS.md` | 5, 6, 11, 12 |
| `customer-intelligence/EVALUATION.md` | 3 |
| `customer-intelligence/IDENTITY.md` | 21, 23, 29 |
| `customer-intelligence/README.md` | 3 |
| `customer-intelligence/RESPONSIBILITIES.md` | 4, 6, 11 |
| `customer-intelligence/SOUL.md` | 6 |
| `customer-intelligence/WORKFLOWS.yaml` | 11, 12, 14, 15, 18 |
| `development/RESPONSIBILITIES.md` | 4 |
| `development/WORKFLOWS.yaml` | 16 |
| `independent-qa/AGENTS.md` | 10, 18, 20 |
| `independent-qa/IDENTITY.md` | 24 |
| `independent-qa/README.md` | 3 |
| `independent-qa/RESPONSIBILITIES.md` | 4, 6, 7 |
| `independent-qa/WORKFLOWS.yaml` | 10, 11, 22, 23, 28, 30 |
| `instructional-intelligence/AGENTS.md` | 3, 6, 9, 13 |
| `instructional-intelligence/EVALUATION.md` | 6 |
| `instructional-intelligence/IDENTITY.md` | 23, 32 |
| `instructional-intelligence/README.md` | 3 |
| `instructional-intelligence/RESPONSIBILITIES.md` | 4, 8, 13 |
| `instructional-intelligence/SOUL.md` | 9 |
| `instructional-intelligence/WORKFLOWS.yaml` | 12, 14, 15, 24 |
| `opportunity-intelligence/AGENTS.md` | 9, 10, 28 |
| `opportunity-intelligence/EVALUATION.md` | 7 |
| `opportunity-intelligence/IDENTITY.md` | 23, 25, 26, 32 |
| `opportunity-intelligence/README.md` | 3 |
| `opportunity-intelligence/RESPONSIBILITIES.md` | 6, 9 |
| `opportunity-intelligence/WORKFLOWS.yaml` | 11, 12, 35 |
| `performance-analyst/AGENTS.md` | 6, 8, 11 |
| `performance-analyst/IDENTITY.md` | 21, 28 |
| `performance-analyst/README.md` | 3 |
| `performance-analyst/RESPONSIBILITIES.md` | 4, 6, 8 |
| `performance-analyst/SOUL.md` | 7 |
| `performance-analyst/WORKFLOWS.yaml` | 10, 11, 15, 18 |
| `product-architect/AGENTS.md` | 6, 8, 9, 11, 12, 13 |
| `product-architect/EVALUATION.md` | 3, 4, 5 |
| `product-architect/IDENTITY.md` | 23, 25, 30 |
| `product-architect/README.md` | 3 |
| `product-architect/RESPONSIBILITIES.md` | 4, 13 |
| `product-architect/SOUL.md` | 6, 7, 9 |
| `product-architect/WORKFLOWS.yaml` | 12, 15, 16, 20, 22 |
| `product-director/AGENTS.md` | 8, 11, 12, 13, 14, 16, 17, 21, 22, 23, 24, 27 |
| `product-director/EVALUATION.md` | 3, 4, 7 |
| `product-director/IDENTITY.md` | 34, 37 |
| `product-director/RESPONSIBILITIES.md` | 5, 6, 7, 12, 13, 14, 15, 16, 17, 18 |
| `product-director/WORKFLOWS.yaml` | 19, 20, 21, 22, 24, 25, 44 |
| `seo-aeo-listing-optimizer/AGENTS.md` | 6, 8, 9, 15, 19, 21 |
| `seo-aeo-listing-optimizer/EVALUATION.md` | 5 |
| `seo-aeo-listing-optimizer/IDENTITY.md` | 26, 28, 32 |
| `seo-aeo-listing-optimizer/README.md` | 3 |
| `seo-aeo-listing-optimizer/RESPONSIBILITIES.md` | 4, 6 |
| `seo-aeo-listing-optimizer/SOUL.md` | 7, 8, 10 |
| `seo-aeo-listing-optimizer/WORKFLOWS.yaml` | 13, 24, 27, 33, 56, 61, 65 |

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

- **Current:** Owner approves each knowledge promotion
- **Corrected:** Chief of Staff approves; Constitution changes stay with the owner
- **Reason:** Matches the permission contract
- **Reference:** AH-022, Q-13

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 45 |
| `opportunity-intelligence/MEMORY.md` | 12 |
| `performance-analyst/AGENTS.md` | 17 |
| `product-director/AGENTS.md` | 28 |
| `product-director/MEMORY.md` | 13 |
| `product-director/WORKFLOWS.yaml` | 46 |

## PC-09 — UFLI deviation field

- **Current:** `ufli_deviations` section with no schema field
- **Corrected:** Keep, after the quality-review schema defines it
- **Reason:** A record with an unknown field fails validation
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
- **Corrected:** **OPEN.** Do not change until the builder is named
- **Reason:** Sources disagree
- **Reference:** AH-031, Q-16

| File | Lines |
|---|---|
| `chief-of-staff/AGENTS.md` | 8 |
| `chief-of-staff/IDENTITY.md` | 33, 38 |
| `chief-of-staff/RESPONSIBILITIES.md` | 4 |
| `development/IDENTITY.md` | 24 |
| `opportunity-intelligence/AGENTS.md` | 23 |
| `opportunity-intelligence/IDENTITY.md` | 27 |
| `opportunity-intelligence/README.md` | 3 |
| `opportunity-intelligence/RESPONSIBILITIES.md` | 7 |
| `opportunity-intelligence/SOUL.md` | 7 |
| `performance-analyst/IDENTITY.md` | 24 |
| `product-architect/AGENTS.md` | 17 |
| `product-architect/RESPONSIBILITIES.md` | 6 |
| `product-architect/SOUL.md` | 6 |
| `product-director/AGENTS.md` | 9, 16 |
| `product-director/IDENTITY.md` | 36 |
| `product-director/RESPONSIBILITIES.md` | 5 |
| `product-director/SOUL.md` | 6 |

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

## Not a text correction

| Item | Needed | Reference |
|---|---|---|
| Authority levels, action and skill allowlists | Registry, code and skill changes | AH-002, AH-004, AH-005 |
| Final-file QA stage | New pipeline stage; only the planned Development files mention checking assembled files | AH-028 |
| Migration map | Not in the package; see [09](./09-target-specification.md) section 2 | AH-034 |
