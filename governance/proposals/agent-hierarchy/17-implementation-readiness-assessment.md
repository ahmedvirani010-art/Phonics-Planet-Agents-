# 17 — Implementation-readiness assessment

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.5 |
| Revision date | 2026-12-24 |
| Status | Draft. Author's assessment, not the independent review |
| Sources | this set at the revision commit; issues #45, #46 |
| Depends on | [04](./04-consistency-and-conflict-register.md), [07](./07-owner-decisions-and-open-questions.md), [16](./16-cross-document-consistency-report.md) |
| Unresolved | Q-02, Q-03, Q-15, Q-18, Q-20, Q-21, Q-26, Q-27, Q-28 |

Index: [00](./00-master-index.md).

## 1. Verdict

**Not ready for implementation. Ready for the owner's own test, then an outside person.** (Proposed)

Review R1 failed version 0.3 and review R2 failed version 0.4. The answers are in [18](./18-review-response-r1.md) and [19](./19-review-response-r2.md). No one has yet reviewed version 0.5. The owner's test form is [20](./20-owner-test-guide.md).

| Gate | State |
|---|---|
| Phase A drafting | done |
| AI review R1 | fail, on version 0.3 |
| AI review R2 | fail, on version 0.4 |
| Owner test | not started |
| Human review (#45) | not started; no outside reviewer named |
| Owner approval of the hash list (#46) | not given |
| Phase B design | not started |
| Phase C prerequisites | open: Q-20, Q-21, Q-27, Q-30, Q-31 |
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
| Stages and gates | complete | Q-07, Q-23; Phase B dependency graph; `G-1` to `G-8` |
| QA | complete except UFLI reference | Q-15 |
| Records and schemas | additions listed | schema text and tests |
| Permissions | additions listed, with file and function | action lists; approval of each |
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
| `05-agent-and-component-migration-matrix.md` | `9d979ea4c427f6defbbbdc52a91179d47ad0d9ca3ad2f1f1eba449d201644441` |
| `06-integration-roadmap.md` | `1833703d419cffa54319fc5e1210d0f22c662a375c9a0f9114b8eb818caa434d` |
| `09-target-specification.md` | `3328855c3822001d1440786e15ba98a8412f14bc916773d744905bd86b5e1268` |
| `10-package-corrections.md` | `4bb73f0e4c9db3db52105077849355065690877f52170cf17e849cf6cc98fb55` |
| `11-workflow-operating-model.md` | `da3a5abcb5321a9c87d305e799dbdbbfe44276de79e8a9c59b181c06195c344d` |
| `12-agent-performance-framework.md` | `695e52268e3f31a7ec8ceccc7bf7fa75074c403bd7815f05fe33d8c68d9ad8cf` |
| `13-decision-authority-matrix.md` | `606737446fcab082f7e004bbc61ba4557aa0fb81510c682b7e0a978771793d7c` |
| `14-cross-agent-knowledge-protocol.md` | `e92a3ba3cd6e420adbb5abadb777a67883b734b92177ef497fbdd496999930bd` |
| `15-simulation-and-acceptance-plan.md` | `eb8067a931b8358f3e8d9965dabb474bd2afef9f830ab99703886e64c7af4c41` |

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
