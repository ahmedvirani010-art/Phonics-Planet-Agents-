# 17 — Implementation-readiness assessment

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.4 |
| Revision date | 2026-12-24 |
| Status | Draft. Author's assessment, not the independent review |
| Sources | this set at the revision commit; issues #45, #46 |
| Depends on | [04](./04-consistency-and-conflict-register.md), [07](./07-owner-decisions-and-open-questions.md), [16](./16-cross-document-consistency-report.md) |
| Unresolved | Q-02, Q-03, Q-15, Q-18, Q-20, Q-21, Q-26, Q-27, Q-28 |

Index: [00](./00-master-index.md).

## 1. Verdict

**Not ready for implementation. Ready for a second review of the changes, then the owner and an outside person.** (Proposed)

Review R1 failed version 0.3. Its items are answered in [18](./18-review-response-r1.md). No reviewer has yet checked the answers.

| Gate | State |
|---|---|
| Phase A drafting | done |
| AI review R1 | fail, on version 0.3 |
| Human review (#45) | not started; no outside reviewer named |
| Owner approval of the hash list (#46) | not given |
| Phase B design | not started |
| Phase C prerequisites | open: Q-20, Q-21, Q-27, Q-30 |
| Simulations | specified; none run |

## 2. Can a reviewer reconstruct the design?

| # | Question | Where | Answer |
|---|---|---|---|
| 1 | The existing system | 02 | **Yes**, for the repository. Live use is unverified |
| 2 | The approved target system | 09 | **No.** A proposed target exists. None is approved |
| 3 | Why each change is needed | 03 section 8, 04 | **Partly.** No evidence of a recurring bottleneck, and no measure of owner time (Q-26, Q-30) |
| 4 | Who owns each responsibility | 09 sections 3 and 6, 13 | **Yes**, proposed |
| 5 | How each workflow works | 11 | **Yes on paper** for the pipeline and QA. Waits and rework are driven by people until G-6 exists. WF-01 and WF-08 to WF-12 are catalogue entries; today's instructions still define them |
| 6 | Which agent can do each action | 13, 14 section 6 | **Yes** by role and layer. The code-level action lists are Phase B work (AH-004) |
| 7 | Which approvals are mandatory | 09 section 7, 11 gates | **Yes**, proposed |
| 8 | How evidence and knowledge move | 14 | **Yes**, proposed. Old records without a classification limit it |
| 9 | How migration runs | 05 section 7, 06 | **Yes** as a plan. Diff-level detail is Phase B |
| 10 | How success is shown | 15 | **Yes** as a plan. No result exists |

## 3. Readiness by area

| Area | Design | Missing before code |
|---|---|---|
| Hierarchy and IDs | complete | approval |
| Decision rights | complete | Q-02, Q-22 |
| Stages and gates | complete | Q-07, Q-23; Phase B dependency graph; `G-1` to `G-7` |
| QA | complete except UFLI reference | Q-15 |
| Records and schemas | additions listed | schema text and tests |
| Permissions | additions listed | action lists; approval of each |
| Knowledge | complete | K-F1 to K-F3 |
| Performance | complete on paper | export fields confirmed; first export |
| Skills | split defined | three skill texts, delegation and review skills |
| Migration | states and drain defined | Drive read; diff plan; rollback run |

## 4. Main risks

| Risk | Control |
|---|---|
| Draft taken as approved | status line in every file; no hash approved |
| This check taken as independent | #45 needs a person outside the authorship |
| Design built on missing PRDs | recorded as unverified; reviewer decides if it matters |
| Memory gaps carried into new roles | Q-27 before Phase C |
| Merge conflicts with two open branches | Q-21 before Phase C |
| Open control gaps visible in a public repository | Q-17; make it private, recommended, or move detail to Drive |
| More steps than one owner can carry | baseline product and time limit (Q-30) |

## 5. Hash list for approval

One signature covers all lines. If any file changes, its line and the approval are void. This file is not on the list, so adding a signature changes nothing approved.

| File | SHA-256 |
|---|---|
| `05-agent-and-component-migration-matrix.md` | `87aee70430bdbc4b9254cb94d37a7e4fbe51cc11ec0b6467ead3a2718ac1ccc7` |
| `06-integration-roadmap.md` | `308f851c3ca761e8a9a31f48c0fd2488f239286d724bd3a5023ae5aa594e3c03` |
| `09-target-specification.md` | `8b4417a839c1fcd042d65e22c95b29cf0f3c23ffa8fecd8f87ca264504e6fb86` |
| `10-package-corrections.md` | `a2bac13feb7466b11da165325bc201e2ad2f76152e9c3c09c867f9ffa34369ee` |
| `11-workflow-operating-model.md` | `915bc79719d734394e9420b1042d26b577eaa0cf9ef67059b1b43add20b06867` |
| `12-agent-performance-framework.md` | `695e52268e3f31a7ec8ceccc7bf7fa75074c403bd7815f05fe33d8c68d9ad8cf` |
| `13-decision-authority-matrix.md` | `54ec325d3bbcf4ff9bc75ab0f47e0a5f376099d6fc5321da0288bc7b1d84df94` |
| `14-cross-agent-knowledge-protocol.md` | `e2d4d36b93633c71ddbe5cd5b2f1415cb2384222d10f59d5b7ed63135a9b6753` |
| `15-simulation-and-acceptance-plan.md` | `e51aafe0cbf19a908b173d81992644ea0c33c0fbf7dd6465f74ce0a36fbf7c23` |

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
