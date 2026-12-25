# 17 — Implementation-readiness assessment

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.3 |
| Revision date | 2026-12-25 |
| Status | Draft. Author's assessment, not the independent review |
| Sources | this set at the revision commit; issues #45, #46 |
| Depends on | [04](./04-consistency-and-conflict-register.md), [07](./07-owner-decisions-and-open-questions.md), [16](./16-cross-document-consistency-report.md) |
| Unresolved | the owner decision register in [07](./07-owner-decisions-and-open-questions.md) |

Index: [00](./00-master-index.md).

## 1. Verdict

**Not ready for implementation. Phase B design is drafted and tried on a copy.** (Proposed)

Review R1 failed version 0.3 and review R2 failed version 0.4. The answers are in [18](./18-review-response-r1.md) and [19](./19-review-response-r2.md). The owner closed Phase A on 2026-12-24 and let Phase B planning go on from version 0.5, in chat. That is Level 1 below, nothing more. Phase B is in [21](./21-phase-b-registry-and-permissions.md), [22](./22-phase-b-workflow-and-qa.md) and [23](./23-phase-b-migration-and-tests.md). No one has reviewed it.

### 1.1 Three approval levels

One does not imply the next. This is the only place that defines them.

| Level | Allows | Needs | State |
|---|---|---|---|
| **1 Design progression** | more Phase B planning and documents | the owner's word | **Given** 2026-12-24 for version 0.5: "Approve v0.5 as is". On 2026-12-25 the owner confirmed it meant Level 1 only (D17) |
| **2 Specification approval** | the exact target and its full hash list become the approved design | Level 1; human PASS (#45); D3 answered; signature (#46) | **Not given** |
| **3 Implementation authorisation** | start of C1 (#47, #48) | Level 2; all rows of [06](./06-integration-roadmap.md) Phase C; the owner's separate yes | **Not given** |

### 1.2 Gates

| Gate | State |
|---|---|
| Phase A | closed by the owner, 2026-12-24 |
| AI review R1 | fail, on version 0.3 |
| AI review R2 | fail, on version 0.4 |
| Owner test | no result table supplied. Level 1 only |
| Human review (#45) | **pending**, deferred by the owner on 2026-12-25 |
| Owner approval of the hash list (#46) | Level 2 **not given**. The current list waits for human QA. No signature |
| Source files | compared 2026-12-25 |
| Phase B design | drafted, checked by its author, corrected, tried again on a copy; not reviewed by anyone else |
| Phase C prerequisites | open: eight listed in [06](./06-integration-roadmap.md) |
| Live host | never observed. Must pass before go-live (D16) |
| Simulations | none run. The copy tests rules, not the SIM and MIG scenarios |

## 2. Can a reviewer reconstruct the design?

| # | Question | Where | Answer |
|---|---|---|---|
| 1 | The existing system | 02 | **Yes**, for the repository. Live use is unverified |
| 2 | The approved target system | 09 | **No.** A proposed target exists. No Level 2 approval |
| 3 | Why each change is needed | 03 section 8, 04 | **Partly.** No evidence of a recurring bottleneck, and no measure of owner time (Q-26, Q-30) |
| 4 | Who owns each responsibility | 09 sections 3 and 6, 13 | **Yes**, proposed |
| 5 | How each workflow works | 11 | **Yes on paper** for the pipeline and QA. Waits and rework are driven by people until G-6 exists. WF-01 and WF-08 to WF-12 are catalogue entries; today's instructions still define them |
| 6 | Which agent can do each action | 13, 14 section 6 | **Yes** by role and layer. The code-level action lists are in 21 section 2 |
| 7 | Which approvals are mandatory | 09 section 7, 11 gates | **Yes**, proposed |
| 8 | How evidence and knowledge move | 14 | **Yes**, proposed. Old records without a classification limit it |
| 9 | How migration runs | 05 section 7, 06 | **Yes** as a plan. Change list per commit in 23 |
| 10 | How success is shown | 15 | **Yes** as a plan. No result exists |

## 3. Readiness by area

| Area | Design | Missing before code |
|---|---|---|
| Hierarchy and IDs | complete | approval |
| Decision rights | complete; Director assignment PROPOSED | D3 |
| Stages and gates | complete | `G-1` to `G-10`; `G-6` and `G-10` not tried |
| QA | complete except UFLI reference | edition and date (Q-15) |
| Records and schemas | additions listed | approval; text tried on a copy |
| Permissions | additions listed, with file and function | approval of each |
| Knowledge | complete | K-F1 to K-F3 |
| Performance | complete on paper | export fields confirmed; first export |
| Skills | split defined | three skill texts, delegation and review skills |
| Migration | states, drain and synthetic test set defined | Drive read; the synthetic tests; rollback with real records is untested |

## 4. Main risks

| Risk | Control |
|---|---|
| Draft taken as approved | status line in every file; no hash approved |
| This check taken as independent | #45 needs a person outside the authorship |
| Design built on missing PRDs | recorded as unverified; reviewer decides if it matters |
| Memory gaps carried into new roles | fixed before the build (D9); no risk acceptance instead |
| Merge conflict with pull request #35 | #69 first, then #35 (D8) |
| An issued QA verdict is rewritten | `G-10`, built under #69 before the hierarchy |
| Open control gaps visible in a public repository | Q-17; make it private, recommended, or move detail to Drive |
| More steps than one owner can carry | baseline product and time limit (Q-30) |

## 5. Hash list for approval

**Waiting for human QA. Not approved. Do not sign yet.** The list grew from nine to eleven files on 2026-12-25: 25 (access) and 28 (PRD 2.1 draft) were added.

**One set, one signature.** The PRD, the target specification, the rights and access tables and the workflow are all on this list. The decision pack, the approval form and #46 cite its combined hash and nothing else. Any substantive change to a listed file voids the approval until a new human review and a new signature. A spelling fix changes the hash too, so it also needs the list renewed. This file and the pack are not on the list. `G-9` ends a right today's specialists have: to edit an initiative they are assigned to. `G-10` ends the owner's ability to edit an issued QA verdict.

| File | SHA-256 |
|---|---|
| `05-agent-and-component-migration-matrix.md` | `a2c969f1cf027bf14e2585752c196a63c5efbf788c8f00758f4e5f00d6bff4dd` |
| `06-integration-roadmap.md` | `2bbbc142e6bf93d31e1f25d3ad01570a71095ed0928b2e0de9e9ce271a5ca03e` |
| `09-target-specification.md` | `145d25524d271d85b827f785b7c8b31e28f3a3f0793e5b06cea6efdeef655b23` |
| `10-package-corrections.md` | `f873135550ec22966b57687a9dce47f2d68744fb58544c5f9145fbddaa5beeda` |
| `11-workflow-operating-model.md` | `60e58836ee630b13d25c66024afe558462145ac15048720eb87c59b7fa81b157` |
| `12-agent-performance-framework.md` | `39a3f91198b4e7d8872a782290571885e5106b865d31e32a21da9061bb067180` |
| `13-decision-authority-matrix.md` | `c8310c7a125bd2b28340b8698615a26e1fd9c18a5153b25e43c76a1446470723` |
| `14-cross-agent-knowledge-protocol.md` | `f5ccc1e9221e626df38b6cc35a40fbedaa1dc89e12593eb71cd7cb9c67d1975a` |
| `15-simulation-and-acceptance-plan.md` | `39441ded67ba38d6734ca53de1cece7010db820ecc69969bf3dc5dfea358e17d` |
| `25-role-access-matrix.md` | `4034607ff06acde8e47029329ed81a3cc85771f6ab8c5c09f614c754d3771331` |
| `28-agent-hierarchy-prd-v2.1-draft.md` | `f9dd41237d4dd03335aa23a47e8f72b2c2bc3ee3f5567c556245e7114948483d` |

Combined SHA-256: `182463efb2b3f9999abb81868aa1c3a1c772e40c9e7aa405d59ca60528b49f57`. It is the hash of the output of `sha256sum` on these files, in this order, run inside this folder.

| Approval field | Value |
|---|---|
| Reviewer and role | |
| Independence statement | |
| Reviewer verdict | |
| Approved by | |
| Date | |
| Decision record | |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.4 | 2026-12-24 | review R1 result; gates and gaps updated; hashes renewed |
| 0.5 | 2026-12-24 | review R2 result; owner test; hashes renewed |
| 0.6 | 2026-12-24 | Phase A closed by the owner; Phase B state |
| 0.7 | 2026-12-24 | version 0.6 of four files; hashes renewed; new approval needed |
| 0.8 | 2026-12-24 | version 0.7 of six files; hashes renewed; new approval needed |
| 0.9 | 2026-12-24 | 09 and 11 version 0.8; hash list renewed, marked provisional; combined hash added |
| 1.0 | 2026-12-25 | source files compared; human QA pending; hash list renewed |
| 1.1 | 2026-12-25 | 09, 11 and 14 changed; hash list renewed |
| 1.2 | 2026-12-25 | eleven files; hash list renewed; void-on-change rule; live host |
| 1.3 | 2026-12-25 | three approval levels; hash list renewed |
