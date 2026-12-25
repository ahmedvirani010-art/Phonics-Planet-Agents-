# 17 — Implementation-readiness assessment

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.1 |
| Revision date | 2026-12-25 |
| Status | Draft. Author's assessment, not the independent review |
| Sources | this set at the revision commit; issues #45, #46 |
| Depends on | [04](./04-consistency-and-conflict-register.md), [07](./07-owner-decisions-and-open-questions.md), [16](./16-cross-document-consistency-report.md) |
| Unresolved | Q-02, Q-15, Q-18, Q-20, Q-21, Q-27, Q-30; approval of the hash list; signature for Q-03 and Q-28 |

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
| Human review (#45) | **pending**, deferred by the owner on 2026-12-25 |
| Owner approval of the hash list (#46) | version 0.5 given in chat for design work. The current list waits for human QA and is **not approved**. No signature |
| Source files | compared 2026-12-25 |
| Phase B design | drafted, checked by its author, corrected, tried again on a copy; not reviewed by anyone else |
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
| Stages and gates | complete | `G-1` to `G-9`; `G-6` not tried |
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

**Waiting for human QA. Not approved. Do not sign yet.** 09, 11, 12 and 14 changed on 2026-12-25.

One signature covers all lines. If any file changes, its line and the approval are void. This file is not on the list. `G-9` ends a right today's specialists have: to edit an initiative they are assigned to.

| File | SHA-256 |
|---|---|
| `05-agent-and-component-migration-matrix.md` | `f1600899edd86676bb01e482e4fd3f4dfc799455065ed827c3aeb77b2c4b83af` |
| `06-integration-roadmap.md` | `8dfddd84f2bec88ed44451075c76a6f924169f9b915c779f098d462050994e5c` |
| `09-target-specification.md` | `feda9463c788645c35800c8e0004789c7028011888b8be46c0de2db5fd63b145` |
| `10-package-corrections.md` | `f873135550ec22966b57687a9dce47f2d68744fb58544c5f9145fbddaa5beeda` |
| `11-workflow-operating-model.md` | `be92b61022ca7a0b7dff97da495d6426954ab7cc052636c3ebfcce5449f9c33d` |
| `12-agent-performance-framework.md` | `39a3f91198b4e7d8872a782290571885e5106b865d31e32a21da9061bb067180` |
| `13-decision-authority-matrix.md` | `606737446fcab082f7e004bbc61ba4557aa0fb81510c682b7e0a978771793d7c` |
| `14-cross-agent-knowledge-protocol.md` | `a2b4cc4f01e0bad563dd29c8fa613f4cf9fadb902256045588874fba896c967d` |
| `15-simulation-and-acceptance-plan.md` | `ae888a62c71ab716c83d60d37e78c22b0a7fd7f8b9cf66cc082fe8a90925bade` |

Combined SHA-256: `c46dad6268d5fd041aa8ae18a7f8bac580fc8b7848e33dd72ec8a68bf33aa81e`. It is the hash of the output of `sha256sum` on these files, in this order, run inside this folder.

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
