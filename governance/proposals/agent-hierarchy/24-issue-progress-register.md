# 24 — Issue progress and evidence register (#40–#49)

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.4 |
| Revision date | 2026-12-25 |
| Status | Draft. Author's assessment, not independent QA |
| Sources | issues #40–#49 and #69; the branches in section 1 |
| Depends on | [delta register](./delta-register.md) |
| Unresolved | human QA; owner decisions D1, D2, D3, D6, D7 |

Statuses: COMPLETED, PARTIALLY COMPLETED, NOT STARTED, BLOCKED, UNVERIFIED, OWNER DECISION REQUIRED. A closed issue, a document or a merged change is not operational acceptance. All ten issues are open. None is COMPLETED.

## 1. Branches assessed

| Branch | Commit | State |
|---|---|---|
| `feat/cos-baseline` | `0bd0561` | code baseline; unchanged; CI passed |
| `claude/stoic-einstein-7lpakf` | `ec4247a` | 14 commits, no pull request; CI passed. Documents and four code commits, all merged into this branch |
| `claude/elegant-tesla-a0tgu9` | `d5a0e14` | discovery documents; CI failed on one medium validator finding |
| `claude/sys-69-read-limits` | `12c61d7` | read-limit fix for K-F3; CI passed; merged into this branch |
| `feat/int-01-integrations` | `c1ca1c4` | pull request #35, open |
| `claude/youthful-bohr-ewc15h` | this file's branch | `0bd0561`, the design documents, and the #69 code fixes. No hierarchy code |

Trial merge: this branch conflicts with #35 in `schemas/schema-versions.yaml`.

## 2. Summary

| Issue | Subject | Status | Next action | By |
|---|---|---|---|---|
| #40 | programme | PARTIALLY COMPLETED | keep this register current | agent |
| #41 | hierarchy delta | PARTIALLY COMPLETED | human QA | reviewer |
| #42 | knowledge corpus | PARTIALLY COMPLETED | K-F1 to K-F3 under #69 | owner, then agent |
| #43 | runtime evidence | BLOCKED (live host) | provide a host or accept the limit | owner |
| #44 | decision pack | PARTIALLY COMPLETED | human QA | reviewer |
| #45 | independent QA | BLOCKED, deferred by the owner | name a human reviewer when ready | owner |
| #46 | approval | OWNER DECISION REQUIRED | sign after #45 | owner |
| #47 | implement hierarchy | NOT STARTED | gated by #46 | - |
| #48 | memory and context | NOT STARTED | gated by #46 | - |
| #49 | implementation QA | NOT STARTED | gated by #47, #48 | reviewer |

## 3. Per issue

### #40 Programme

| Field | Content |
|---|---|
| Objective | coordinate only the residual work to approve and implement the hierarchy |
| Done | scope refreshed 2026-12-24; #41–#44 outputs written |
| Evidence | #40 comments; [00](./00-master-index.md); this file |
| Outstanding | every gate from #45 on; programme acceptance list |
| Reuse | DISC-01, DISC-02, MEM-01 to 08 (#15–#22), SYS-01 to 08 (#25–#32), #36–#39 |
| Depends on | #41–#49 |
| Contradictions | issue says #44 is still to write; a 27-file design set existed on an unlisted branch |
| Blockers | #45 |
| Next | update the status table |
| Acceptance still open | owner approval; independent QA; no capability loss proven |

### #41 Hierarchy discovery

| Field | Content |
|---|---|
| Objective | verify only hierarchy differences against existing documents and SYS output |
| Done | delta register F1–F18; baseline `0bd0561` confirmed by the owner |
| Evidence | [delta register](./delta-register.md); [report](./issues-40-42-consolidated-report.md) section 1; `b50a83f` |
| Outstanding | independent human verification |
| Reuse | the delta register, [02](./02-existing-system-inventory.md), [03](./03-current-vs-target-comparison.md) |
| Depends on | #45 |
| Contradictions | register wrote F17 as eight agents; corrected to six |
| Blockers | no human reviewer |
| Next | include in the #45 sample |
| Acceptance still open | the six criteria pass on an AI check only, which does not count |

### #42 Knowledge corpus

| Field | Content |
|---|---|
| Objective | finish only the recursive corpus and agent-to-source mapping |
| Done | DISC-02 inventory; 2026-12-24: per-role access mapping for #48 |
| Evidence | [inventory](../../../docs/architecture/disc-02-knowledge-corpus-inventory.md); [25](./25-role-access-matrix.md) |
| Outstanding | K-F1 constitution empty; K-F2 no classification; K-F3 no per-folder read check; independent QA |
| Reuse | the inventory. No new census; excluded records stay closed |
| Depends on | #69 |
| Contradictions | none |
| Blockers | K-F1 and K-F2 need the owner; K-F3 fix waits for the baseline merge |
| Next | owner reviews the constitution draft and the classification list (D9) |
| Acceptance still open | criterion-level independent QA; live retrieval unproven |

### #43 Runtime evidence

| Field | Content |
|---|---|
| Objective | trace only context and retrieval behaviour not already tested |
| Done | existing tests mapped to the target boundaries; gaps listed |
| Evidence | [26](./26-hierarchy-test-crosswalk.md) |
| Outstanding | live traces; per-role context traces on the target (needs code) |
| Reuse | MEM and SYS tests |
| Depends on | a model host; #47 for target traces |
| Contradictions | none |
| Blockers | no live host |
| Next | owner: host, or written acceptance of the limit |
| Acceptance still open | observed runtime behaviour: **unverified** |

### #44 Decision pack

| Field | Content |
|---|---|
| Objective | concise delta and owner decision pack |
| Done | pack reissued for 11 roles; design set 09–15, 21–23 |
| Evidence | [decision pack](./decision-pack.md); [17](./17-implementation-readiness-assessment.md) section 5 |
| Outstanding | independent QA |
| Reuse | design set from `45b3889` |
| Depends on | #45 |
| Contradictions | pack of 2026-12-23 proposed one new agent: superseded |
| Blockers | none for writing; #45 for closure |
| Next | done 2026-12-25: hashes checked, files compared, AH-088 to AH-095 logged. Wait for #45 |
| Acceptance still open | independent QA |

### #45 Independent QA of the design

| Field | Content |
|---|---|
| Objective | a person outside the authorship verifies discovery and design |
| Done | two AI reviews (both failed their versions); answered. These do not count |
| Evidence | [18](./18-review-response-r1.md), [19](./19-review-response-r2.md) |
| Outstanding | the whole criterion-level review |
| Reuse | [qa-checklist](./qa-checklist.md) |
| Depends on | #44 |
| Contradictions | "Outside review is done" (2026-12-24) is replaced by "The Human QA is pending further development" (2026-12-25) |
| Blockers | no qualified reviewer named |
| Next | owner names a reviewer when ready; use the sheet in the pack |
| Acceptance still open | all |

### #46 Approval

| Field | Content |
|---|---|
| Objective | approve the exact target and responsibility changes |
| Done | version 0.5 design approved in chat as a design basis only |
| Evidence | [07](./07-owner-decisions-and-open-questions.md) |
| Outstanding | signed approval of the exact hash |
| Reuse | approval form in the [decision pack](./decision-pack.md) |
| Depends on | #45 PASS |
| Contradictions | the 2026-12-15 authority matrix bars agents from assigning tasks; the Director needs an explicit supersession |
| Blockers | #45 |
| Next | owner decisions D1, D2, D3 |
| Acceptance still open | all |

### #47, #48, #49

| Field | #47 registry and routing | #48 memory and context | #49 implementation QA |
|---|---|---|---|
| Objective | implement the approved hierarchy only | role knowledge and context only | independent assurance of the change |
| Done | design and trial on a scratch copy | access matrix (preparation) | none |
| Evidence | [23](./23-phase-b-migration-and-tests.md) | [25](./25-role-access-matrix.md) | - |
| Outstanding | all code | all code and tests | all |
| Reuse | SYS validators and tests | MEM services | #47, #48 and SYS, MEM results |
| Depends on | #46, #69 items, #35 | #46, K-F1 to K-F3 | #47, #48 |
| Contradictions | code of #69 against the design: settled in [22](./22-phase-b-workflow-and-qa.md) section 8 | contract lets every specialist read every layer; QA is now limited | - |
| Blockers | #46 | #46 | #47, #48 |
| Next | none until approval | none until approval | none |
| Acceptance still open | all | all | all |

## 4. Dependencies on #69

| Item | Blocks |
|---|---|
| K-F1 constitution empty | #48; rules the Director is bound by. Draft written for owner review; Drive unchanged |
| K-F2 business records unclassified | #48 clearance. Proposed list written for owner review; Drive unchanged |
| K-F3 per-folder read check | #48; fixed on this branch, not the baseline |
| Approval, task and stale-work controls (`ec4247a` and later fixes) | #47 start; on this branch, not the baseline |
| Owner public key | every approval, once merged to the baseline |
| QA read scope (D15) | #48; settled and built on this branch, not the baseline |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-25 | source files compared; human QA deferred |
| 0.3 | 2026-12-25 | #69 fixes on this branch; D11 to D14 settled |
| 0.4 | 2026-12-25 | D4, D5, D8, D9, D15 settled; QA read limits built |
