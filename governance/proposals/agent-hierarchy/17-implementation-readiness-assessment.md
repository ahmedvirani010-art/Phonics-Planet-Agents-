# 17 — Implementation-readiness assessment

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.2 |
| Revision date | 2026-12-25 |
| Status | Draft. Author's assessment, not the independent review |
| Sources | this set at the revision commit; issues #45, #46 |
| Depends on | [04](./04-consistency-and-conflict-register.md), [07](./07-owner-decisions-and-open-questions.md), [16](./16-cross-document-consistency-report.md) |
| Unresolved | the owner decision register in [07](./07-owner-decisions-and-open-questions.md) |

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
| Phase C prerequisites | open: seven listed in [06](./06-integration-roadmap.md) |
| Live host | never observed. Must pass before go-live (D16) |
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
| Memory gaps carried into new roles | fixed before the build (D9) |
| Merge conflict with pull request #35 | #69 first, then #35 (D8) |
| An issued QA verdict is rewritten | `G-10`; reported to #69 |
| Open control gaps visible in a public repository | Q-17; make it private, recommended, or move detail to Drive |
| More steps than one owner can carry | baseline product and time limit (Q-30) |

## 5. Hash list for approval

**Waiting for human QA. Not approved. Do not sign yet.** The list grew from nine to eleven files on 2026-12-25: 25 (access) and 28 (PRD 2.1 draft) were added.

**One set, one signature.** The PRD, the target specification, the rights and access tables and the workflow are all on this list. The decision pack, the approval form and #46 cite its combined hash and nothing else. Any substantive change to a listed file voids the approval until a new human review and a new signature. A spelling fix changes the hash too, so it also needs the list renewed. This file and the pack are not on the list. `G-9` ends a right today's specialists have: to edit an initiative they are assigned to. `G-10` ends the owner's ability to edit an issued QA verdict.

| File | SHA-256 |
|---|---|
| `05-agent-and-component-migration-matrix.md` | `69c5a060396c4a3065d192c572d96ecf161e0ae199adb6ed3e5dfb8485a160b4` |
| `06-integration-roadmap.md` | `846626c28ef1dec70abcb8f9a6813d17cb44ebae4f05b8100d5f57daf577505b` |
| `09-target-specification.md` | `b17949afb993e7bafce92d321b94ca41bf04679d39cb3a6a61f7b56d26275342` |
| `10-package-corrections.md` | `f873135550ec22966b57687a9dce47f2d68744fb58544c5f9145fbddaa5beeda` |
| `11-workflow-operating-model.md` | `75a8dcbfda4d0bbdb5cb12fc570cce9d15883ab2df85ab2364bb389106d06bdd` |
| `12-agent-performance-framework.md` | `39a3f91198b4e7d8872a782290571885e5106b865d31e32a21da9061bb067180` |
| `13-decision-authority-matrix.md` | `1175877b315ae341af8e5a81ffc2e2664ce7b5a06897a43ae4b5edda6b5325a3` |
| `14-cross-agent-knowledge-protocol.md` | `f5ccc1e9221e626df38b6cc35a40fbedaa1dc89e12593eb71cd7cb9c67d1975a` |
| `15-simulation-and-acceptance-plan.md` | `b83971ded60adfbb510f23e6dee00b669673cdeacaec3a4e1af1754b6cc6ea64` |
| `25-role-access-matrix.md` | `4034607ff06acde8e47029329ed81a3cc85771f6ab8c5c09f614c754d3771331` |
| `28-agent-hierarchy-prd-v2.1-draft.md` | `07b5e7c8134344f4191ff700c64cf4a31251ae37a12d7f31480969a73acef1d2` |

Combined SHA-256: `4a0a6897b6fe69ce0751962691bf0cc5cc5a66158f3a9c6fb14461806e5cbfc9`. It is the hash of the output of `sha256sum` on these files, in this order, run inside this folder.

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
