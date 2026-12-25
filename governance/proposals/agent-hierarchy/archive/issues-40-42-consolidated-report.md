# Issues #40, #41, #42: Consolidated Review Report

**Owner:** business owner.

Date: 2026-12-23. Review started from `claude/elegant-tesla-a0tgu9` @ `a0f62c0`. Baseline: `feat/cos-baseline` @ `0bd0561`.

**Result: none of the three issues can close.** #41 meets its own six criteria but lacks independent QA. #42 also has three
high findings open. #40 waits on both, and on the owner's approval of the hierarchy.

**Independence.** Every retest below was run by an AI agent working in the thread that wrote these documents. It is not
independent assurance. The "Independent retest" column therefore says NOT DONE on every row. Section 6 is the pack for a human reviewer.

Results: PASS, FAIL, PARTIAL, BLOCKED. "Agent retest" is a repeat check, not a sign-off.

## 1. Issue #41

| Criterion | Result | Evidence | Defect and remediation | Agent retest | Independent retest |
|---|---|---|---|---|---|
| Canonical branch and commit identified | PASS | Owner confirmed `0bd0561` on 2026-12-23, 10:24:42 UTC. `main`, `4d144ad`, `6f9246e`, `9b27883` are its ancestors | Documents named three baselines. Register and pack now name one | ancestry checked | NOT DONE |
| No duplicate hierarchy diagram | PASS | [Register](./delta-register.md) has none | none | read | NOT DONE |
| Each discrepancy has exact evidence | PASS | Register section 0.1; section 3 below | F15-F17 were second-hand. Read at source; F17 was wrong and is corrected | F14-F17 read at source | NOT DONE |
| Generic findings linked, not re-reported | PASS | Register section 0; #69 | none | read | NOT DONE |
| Transformation Agent not repeated | PASS | Register F2 | #36-#39 hold no evidence; owner decision | not reopened | NOT DONE |
| Unknown runtime state labelled | PASS | Register section 3 | none | read | NOT DONE |
| Nothing modified by discovery | PASS | Documents only; Drive calls were read-only | none | diff checked | NOT DONE |
| Mandatory: independent reviewer | **BLOCKED** | none exists | Needs a person. Section 6 | n/a | NOT DONE |
| Mandatory: criteria marked with evidence; QA report attached | PARTIAL | This report; [QA record](./qa-checklist.md) | Reviewer name and sign-off missing | n/a | NOT DONE |
| Mandatory: no duplication of #15-#22, #25-#32, #36-#39 | PASS | Register sections 0 and 2 | none | read | NOT DONE |
| Mandatory: runtime paths tested where in scope | PARTIAL | Register section 3 | Repository loaders and synthetic tests only. No model host was observed; that is #43 | 1030 tests passed | NOT DONE |

**N-07 and N-08: closed.** Both were already fixed in `a0f62c0`; no further edit was needed.

| Defect | Check |
|---|---|
| N-07 | Register row H1 names the no-state, `shadow` and `pilot` phases. The test runs exactly those: `tests/integration/test_history_and_read_failures.py:19` |
| N-08 | F21 is in [pack](./decision-pack.md) section 7 |

## 2. Issue #42

| Criterion | Result | Evidence | Defect and remediation | Agent retest | Independent retest |
|---|---|---|---|---|---|
| Top-level snapshot reused, differences explained | PASS | [DISC-02](../../../../docs/architecture/disc-02-knowledge-corpus-inventory.md) section 2 | none | same root counts | NOT DONE |
| Every accessible folder accounted for, or limit recorded | PASS | DISC-02 sections 2 and 9: 277 items, 71 folders, 206 files | none | full re-listing, identical in every layer | NOT DONE |
| Access distinct from proven retrieval | PASS | DISC-02 section 4 | No specialist retrieval is proven | read | NOT DONE |
| Source distinct from derived memory | PASS | DISC-02 sections 3 and 6 | none | read | NOT DONE |
| No live Drive write | PASS | No visible item created or modified since 2026-12-20 | Deletions would not show | query returned none | NOT DONE |
| No service, schema or validator rebuilt | PASS | Diff is documents only | none | diff checked | NOT DONE |
| Owner approval and read-only method evidenced | PASS | DISC-02 section 9: approved 2026-12-22, confirmed 2026-12-23 | Record said PASS, then BLOCKED, because the reviewer could not see the approval. The original answer was found and the owner confirmed it | session record read | NOT DONE |
| Subtask: steward, classification, retention mapped | PARTIAL | DISC-02 section 9 | Assessment done. The data is missing: 0 of 35 records classified, 0 with retention, 6 without an owner; 25 unopened files have no steward | counted | NOT DONE |
| Subtask: record-level coverage | PARTIAL | 77 of 206 files opened; 129 excluded, by category | Exclusions kept. Opening more needs owner approval | counted | NOT DONE |
| Subtask: duplicate, stale, orphan, schema issues | PARTIAL | DISC-02 section 5 | Legacy file contents not compared | F4, F5, F7, F8, F17 retested | NOT DONE |
| Mandatory: high findings resolved or risk accepted | **BLOCKED** | DISC-02 F1, F2, F3 open; F4, F5 fixed in code | Owner to fix or accept, with a review date. **Replaced 2026-12-25 by D9: K-F1 and K-F2 are fixed first; accepting the risk is not an option** | yes | NOT DONE |
| Mandatory: independent reviewer | **BLOCKED** | none exists | Needs a person. Section 6 | n/a | NOT DONE |

## 3. Verification of F14 to F17

Read-only, from Drive, 2026-12-23. SHA-256 is of the file as downloaded; Google documents are hashed as plain-text exports.

| Finding | Source | SHA-256 | Verdict |
|---|---|---|---|
| F14 | `Master-Memory-Index.json` | `233de8d611c61a883f51a07e39022f0a442d6e678ee96e3759e2d948cf86f4b5` | Verified: 8 roles |
| F15 | `Master-Memory-Index.checkpoint-2026-12-20.json` | `819dc7b1347c1ef6686981190ac31ff2ebd5b96ea78fe26a871a28e4709b32f4` | Verified: no roster in it |
| F16 | 03 Organisation Structure | `1ca85b2890febe4c286e38ae26cb40aadfa1c0ffd5bc95e7c78b48e276fe2697` | Verified: CoS plus five. Sets three conditions for any new agent, all required |
| F16 | Revised Master Context v2.0 | `4e34d13e615ea20ec7d9e5514ead4eccf665beac7f6c50857682cf54ff92e632` | Verified: no department managers in phase 1 |
| F17 | `phonics_planet_os_workforce_redesign.html` | `da1e546a39cd498f13004e3a34183307ab8d37905240ec882255760984ae788c` | **Not as reported.** Eight numbered engines, and a separate roster of the same six agents |

F16 matters to #46: a Product Director is a management layer that the 2026-12-15 documents defer. Approving it needs a decision
that supersedes them, as well as the F8 exception.

F15 also said no approving decision was found. That part was not re-searched here.

## 4. Issue #40

| Criterion | Result | Evidence | Remediation | Independent retest |
|---|---|---|---|---|
| Existing work reused and cited | PASS | Register header; pack header | none | NOT DONE |
| Residual gaps separate from #15-#22, #25-#32 | PASS | Register section 0; #69 | none | NOT DONE |
| Hierarchy not recreated; deltas only | PASS | Register section 1 | none | NOT DONE |
| No Drive or runtime claim without evidence | PASS | DISC-02 section 9; register section 3 | Live runtime stays unverified (#43) | NOT DONE |
| Owner approves exact target before implementation | **BLOCKED** | [Specification](./target-hierarchy-spec.md) section 9 is empty | Owner decision (#46), after QA passes | NOT DONE |
| Independent QA passes before closure | **BLOCKED** | [QA record](./qa-checklist.md): conditional, by AI agents | A human reviewer (#45, #49) | NOT DONE |

| Track | State |
|---|---|
| Discovery (#41, #42, #43) | #41: criteria met, QA outstanding. #42: high findings and QA outstanding. #43: live runtime BLOCKED, no host observed |
| Owner decisions (#44, #46) | Open. Section 5 |
| Implementation (#47, #48, #49) | Not started, by design |

## 5. Remaining owner decisions

| # | Decision | Blocks |
|---|---|---|
| 1 | Name the independent reviewer: a person who did not write or commission this | #40, #41, #42, #45 |
| 2 | High findings DISC-02 F1, F2, F3: fix, or accept in writing with a review date | #42 |
| 3 | Stewards for the 25 unassigned files; retention periods; classification of records (#69, from #53) | #42 |
| 4 | Whether any excluded file may be opened. Default: no | #42 coverage |
| 5 | Which roster is current, and whether the target supersedes the 2026-12-15 documents | #44, #46 |
| 6 | #36-#39 hold no evidence (F2): accept the string search, or reopen #36 | #40 |
| 7 | [Pack](./decision-pack.md) section 8, except decision 7, which is made | #46 |
| 8 | `APR-000001` is pending and expires 2026-12-28 | none |

Not approved: the specification hash. Its text was not edited, so its hash is unchanged. Its header still calls the baseline
unmerged; correct that in the next version, before approval.

## 6. Independent review pack

The reviewer must be a person outside the author and AI sessions, and preferably not the owner, who commissioned the work.
They need read access to this repository and to the Drive folder.

| Step | Check | Compare with |
|---|---|---|
| 1 | Hash the four documents | [QA record](./qa-checklist.md), latest entry |
| 2 | Open the five sources in section 3 | F14-F17 verdicts |
| 3 | Count items in any three Drive layers | DISC-02 section 2 |
| 4 | Open ten records of your choice and look for owner, classification and retention | DISC-02 section 9 |
| 5 | Run `python scripts/validation/validate_repo.py` and `python -m pytest -q` | Section 7 |
| 6 | Mark each row of sections 1, 2 and 4 | Independent retest column |

| Sign-off | |
|---|---|
| Name and role | |
| Relationship to the work | |
| Date and commit reviewed | |
| Verdict | |
| Defects found | |

## 7. Test evidence

Run on 2026-12-23 on this branch: the code of `0bd0561` plus these documents.

| Check | Result |
|---|---|
| `validate_repo.py` | passed: 0 critical, 0 high, 0 medium, 15 low |
| `ruff check .` | clean |
| `pytest -q` | 1030 passed |
| QA defect G2 (`docs/README.md` did not list DISC-02) | reproduced without the line, cleared with it |

These are repository loader, unit and synthetic integration tests. They do not show how a model host behaves.
