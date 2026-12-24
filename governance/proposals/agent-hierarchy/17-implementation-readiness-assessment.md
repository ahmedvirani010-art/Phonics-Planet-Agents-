# 17 — Implementation-readiness assessment

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.1 |
| Revision date | 2026-12-24 |
| Status | Draft. Author's assessment, not the independent review |
| Sources | this set at the revision commit; issues #45, #46 |
| Depends on | [04](./04-consistency-and-conflict-register.md), [07](./07-owner-decisions-and-open-questions.md), [16](./16-cross-document-consistency-report.md) |
| Unresolved | Q-02, Q-03, Q-15, Q-18, Q-20, Q-21, Q-26, Q-27, Q-28 |

Index: [00](./00-master-index.md).

## 1. Verdict

**Not ready for implementation. Ready for human review.** (Proposed)

| Gate | State |
|---|---|
| Phase A drafting | done |
| Human review (#45) | not started; no reviewer named |
| Owner approval of the hash list (#46) | not given |
| Phase B design | not started |
| Phase C prerequisites | open: Q-20, Q-21, Q-27 |
| Simulations | specified; none run |

## 2. Can a reviewer reconstruct the design?

| # | Question | Where | Answer |
|---|---|---|---|
| 1 | The existing system | 02 | **Yes**, for the repository. Live use is unverified |
| 2 | The approved target system | 09 | **No.** A proposed target exists. None is approved |
| 3 | Why each change is needed | 03 section 8, 04 | **Partly.** No evidence of a recurring bottleneck for new roles (Q-26) |
| 4 | Who owns each responsibility | 09 sections 3 and 6, 13 | **Yes**, proposed |
| 5 | How each workflow works | 11 | **Yes** for the pipeline and QA. WF-01 and WF-08 to WF-12 are catalogue entries; today's instructions still define them |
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
| Stages and gates | complete | Q-07, Q-23; Phase B dependency graph |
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
| Open control gaps visible in a public repository | Q-17; make it private or move detail to Drive |

## 5. Hash list for approval

One signature covers all lines. If any file changes, its line and the approval are void. This file is not on the list, so adding a signature changes nothing approved.

| File | SHA-256 |
|---|---|
| `05-agent-and-component-migration-matrix.md` | `34a3b5f29dd9a81db3801cc11504dc0ee1971e3eb23bc715bd374276bdf12fb2` |
| `06-integration-roadmap.md` | `41812376abbdf8d17897b436133c1fb79a57928bebf28af30f6971233261338f` |
| `09-target-specification.md` | `10e404e7f3f3d652cf9f931116921505d1773ce6ec07433b4a91212d655c1c2d` |
| `10-package-corrections.md` | `6cb952cc14eecb6da6a6c67c1807546433ce6a105cbc656e8319cdd6173bdd3b` |
| `11-workflow-operating-model.md` | `be46920e7b626e3e938f2c3512e686b1c2492741d11326da852181349a89f8ac` |
| `12-agent-performance-framework.md` | `3b9ca8d360bde602ee387103e811537e1c419ab5ba6de709f6d3f51191c5a30d` |
| `13-decision-authority-matrix.md` | `230be0038e636f6a8bfad96a83cf61401b7e004e00f3e70a599be00288c9c067` |
| `14-cross-agent-knowledge-protocol.md` | `6810a0797bc09f32ff41df0c62dcfbd7b86f1c4e5193831b729ebe0fc0f333d6` |
| `15-simulation-and-acceptance-plan.md` | `29605ebd861614376180b8f14c6c29757077f062fa38f22adf3e6ab438037706` |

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
