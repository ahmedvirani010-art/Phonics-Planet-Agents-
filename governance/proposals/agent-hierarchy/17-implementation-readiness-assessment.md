# 17 — Implementation-readiness assessment

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.6 |
| Revision date | 2026-12-24 |
| Status | Draft. Author's assessment, not the independent review |
| Sources | this set at the revision commit; issues #45, #46 |
| Depends on | [04](./04-consistency-and-conflict-register.md), [07](./07-owner-decisions-and-open-questions.md), [16](./16-cross-document-consistency-report.md) |
| Unresolved | Q-02, Q-15, Q-18, Q-20, Q-21, Q-27, Q-30, Q-32, Q-33; signature for Q-03 and Q-28 |

Index: [00](./00-master-index.md).

## 1. Verdict

**Not ready for implementation. Phase B design is drafted and tried on a copy.** (Proposed)

Review R1 failed version 0.3 and review R2 failed version 0.4. The answers are in [18](./18-review-response-r1.md) and [19](./19-review-response-r2.md). The owner closed Phase A on 2026-12-24 and approved the version 0.5 design files as the basis for Phase B, in chat. Phase B is in [21](./21-phase-b-registry-and-permissions.md), [22](./22-phase-b-workflow-and-qa.md) and [23](./23-phase-b-migration-and-tests.md). No one has reviewed it.

| Gate | State |
|---|---|
| Phase A | closed by the owner, 2026-12-24 |
| AI review R1 | fail, on version 0.3 |
| AI review R2 | fail, on version 0.4 |
| Owner test | no result table supplied; the owner approved the files |
| Human review (#45) | reported done by the owner; role, independence and verdict not supplied |
| Owner approval of the hash list (#46) | given in chat for design work; no signature |
| Phase B design | drafted; tried on a copy; not reviewed |
| Phase C prerequisites | open: 23 section 8 |
| Simulations | none run. The copy tests rules, not the SIM and MIG scenarios |

## 2. Can a reviewer reconstruct the design?

| # | Question | Where | Answer |
|---|---|---|---|
| 1 | The existing system | 02 | **Yes**, for the repository. Live use is unverified |
| 2 | The approved target system | 09 | **No.** A target exists, approved in chat as a design basis. No signed approval |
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
| Decision rights | complete | Q-02, Q-22 |
| Stages and gates | complete | `G-1` to `G-8`; `G-6` and part of `G-4` not tried |
| QA | complete except UFLI reference | edition and date (Q-15) |
| Records and schemas | additions listed | approval; text tried on a copy |
| Permissions | additions listed, with file and function | approval of each |
| Knowledge | complete | K-F1 to K-F3 |
| Performance | complete on paper | export fields confirmed; first export |
| Skills | split defined | three skill texts, delegation and review skills |
| Migration | states and drain defined | Drive read; rollback with real records |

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

These are the files the owner approved in chat on 2026-12-24. They are unchanged. Seven corrections wait outside them (Q-33); if they go in, new hashes are needed.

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
| 0.6 | 2026-12-24 | Phase A closed by the owner; Phase B state |
