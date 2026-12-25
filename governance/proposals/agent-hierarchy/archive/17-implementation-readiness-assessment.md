# 17 — Implementation-readiness assessment

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.7 |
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
| **2 Specification approval** | the exact target and its full hash list become the approved design | Level 1; human PASS (#45); D3 answered (done 2026-12-25, in chat); signature (#46) | **Not given** |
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
| Decision rights | complete; Director assignment approved (D3), not in force yet | signature |
| Stages and gates | complete | `G-1` to `G-10`; `G-6` not tried; `G-10` built and tried on the branch, for the roles of today |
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
| Memory gaps carried into new roles | K-F1 done, K-F2 not yet written; both before the build (D9); no risk acceptance instead |
| Merge conflict with pull request #35 | #69 first, then #35 (D8) |
| An issued QA verdict is rewritten | `G-10`, built under #69 before the hierarchy |
| Open control gaps visible in a public repository | Q-17; make it private, recommended, or move detail to Drive |
| More steps than one owner can carry | baseline product and time limit (Q-30) |

## 5. Hash list for approval

**Waiting for human QA. Not approved. Do not sign yet.** The list grew from nine to eleven files on 2026-12-25: 25 (access) and 28 (PRD 2.1 draft) were added.

**One set, one signature.** The PRD, the target specification, the rights and access tables and the workflow are all on this list. The decision pack, the approval form and #46 cite its combined hash and nothing else. Any substantive change to a listed file voids the approval until a new human review and a new signature. A spelling fix changes the hash too, so it also needs the list renewed. This file and the pack are not on the list. `G-9` ends a right today's specialists have: to edit an initiative they are assigned to. `G-10` ends the owner's ability to edit an issued QA verdict.

| File | SHA-256 |
|---|---|
| `05-agent-and-component-migration-matrix.md` | `599fb48dfa39432f9446a9fa09c151ccde1761ee92613feb734d1a5d15ff2fe7` |
| `06-integration-roadmap.md` | `ea12eeca62e8ea3ad62596ba19bd1ee04332242947358df1a7576d3bfcdaecfe` |
| `09-target-specification.md` | `1ef5d5a3ba13b7d7e6bd5af2d7a2aa1fbaca14293131383de05880d088451506` |
| `10-package-corrections.md` | `57da35452ca331162fac7c2d720d73c1d1565553e6d774f7271626c6efd8f8ae` |
| `11-workflow-operating-model.md` | `46ac99c34827f0a32fdc44bb073d605dc6314239235fa1bbbcc896485b7a0964` |
| `12-agent-performance-framework.md` | `b4e0e5ade112335f0ac02823c62b3088e7d9c2112727d34174f21ccf15b80356` |
| `13-decision-authority-matrix.md` | `86267510203a74d6f2bcc2fd724429c2d09e7e628783a8db5fc02bd53e263b56` |
| `14-cross-agent-knowledge-protocol.md` | `0f4067c9cf201ce72fcbb9970e7a85daecbf79773f96010af292d42f5b3b4206` |
| `15-simulation-and-acceptance-plan.md` | `567477e9770832728b3b4da91623162d7a699f3cf5a19ec48f5398c4a0decfb6` |
| `25-role-access-matrix.md` | `ab933b29058cfc4d91bf1fa588a55d782dbf363edd2d78f0a155fa137dbeac89` |
| `28-agent-hierarchy-prd-v2.1-draft.md` | `134f0c3c0bebf38c30062bc46345c5334871e98f7700a77bc37e8e74abe78244` |

Combined SHA-256: `f986df50ec507b4993319e2199f51204e0ad60cdd6f5d332f6886ced4bb34cce`. It is the hash of the output of `sha256sum` on these files, in this order, run inside this folder.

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
| 1.4 | 2026-12-25 | need-to-know reads; hash list renewed |
| 1.5 | 2026-12-25 | five defects fixed; hash list renewed |
| 1.6 | 2026-12-25 | G-10 built on the branch; hash list unchanged |
| 1.7 | 2026-12-25 | D3, D21 and K-F1 approved; hash list renewed for review package 4 |
