# 16 — Cross-document consistency report

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.9 |
| Revision date | 2026-12-25 |
| Status | Draft. Author's check. Not independent QA |
| Sources | documents 00 to 28; `schemas/`, pipeline file at `0bd0561` |
| Depends on | the versions listed in [00](./00-master-index.md) |
| Unresolved | conflicts in section 4 |

Index: [00](./00-master-index.md). Checks marked **script** were run by a script that is not stored here. Checks marked **read** were done by reading.

## 1. Consistency

| Check | How | Result |
|---|---|---|
| Eleven role IDs, reporting lines and status agree between tree and role table | script | pass |
| Every agent ID used anywhere is a target or a current ID | script | pass |
| Stage labels and names in 09 equal 11 | script | pass, 25 of 25 |
| All 13 current code stages are mapped | script | pass |
| Deliverable and QA types exist today or are listed as additions | script | pass |
| Delegation and handoff rules agree in 09, 11, 13, 14 | read | pass. **Version 0.3 was wrong:** QA handoff right (AH-055) |
| Skills in 09 section 8 match the stage contracts | script and read | pass. **Version 0.4 was wrong:** stage 5d (AH-071) |
| Folder rights in 14 match the record map | read | pass. **Version 0.3 was wrong:** Director and CoS rights (AH-055) |
| Package Drive scopes, once corrected, match the record map | script | pass. **Not checked before 0.5** (AH-072) |
| Expected results in 15 follow the routes in 11 | script for file and claims QA; read for the rest | pass. **Version 0.4 was wrong** (AH-070) |
| Statements about who may write match the code | probes in 08 | pass for the rows listed there. **Version 0.4 was wrong** (AH-067) |
| Every function named in 09 section 6.4 exists | script | pass |
| Stage owners and current IDs in 22 equal 11 and the pipeline file | script | pass |
| Every `P-`, `G-` and `S-` item has a refusal test in 23 | script | pass; three are not tried in full |
| Every "No" in 13 section 3 has a refusal test in 23 | read | 13 of 13 named; the two rows added on 2026-12-25 are not tried. Before that: 11 of 11. **Not checked before 0.8:** two rows had no rule and no test (AH-082, AH-084) |
| Skill holders agree in 05, 09, 10 and 21 | read | pass. **Version 0.7 of this report missed a contradiction** (AH-086) |
| Files named in 21 to 23 exist, or are marked new | script | pass |
| 12, 13 and 14 are unchanged since `a98433b` | script | **no longer true:** 12, 13 and 14 changed on 2026-12-25 |
| AH-075 to AH-087 each have a changed line in 05, 06, 09, 10, 11 or 15 | script | pass |
| Knowledge rules match code and the runbook | read | pass |

## 2. Cross-document

| Check | How | Result |
|---|---|---|
| Every stage has exactly one actor and 15 filled fields | script | pass. **Version 0.3 was wrong:** the script then tested for at least one actor (AH-054) |
| Every stage input has a producer | read | pass; the first inputs and the build, proof and export come from the owner |
| No planned role is responsible outside stage 8 | script | pass |
| Every output names a writer | script and read | pass |
| Every gate names an approver | script | pass |
| Every RACI row has one accountable role | script | pass |
| Every migration dependency has an owner | read | pass; the implementer is a role, not a named person |
| Every finding has a correction, status and remaining dependency | script | pass, 87 of 87 |

## 3. Traceability

| Check | How | Result |
|---|---|---|
| The 38 original findings and their IDs are kept | script | pass |
| The 16 original corrections are kept | script | pass; PC-06, PC-08 and PC-09 reworded |
| Q-01 to Q-21 are kept | script | pass; Q-22 to Q-33 added |
| F-01 to F-11 of the QA report | read | all still outstanding; mapped in 01 and 04 |
| Every reference and link resolves | script | pass |
| No figure, email, Drive ID, owner name or secret | script | pass |
| Status claims are supported | read | no approval, simulation or implementation is claimed |

## 4. Conflicts between sources and the governing principles

Recorded, not resolved.

| Principle | Source that differs | State |
|---|---|---|
| Director manages operations | Drive documents of 2026-12-15 reserve assignment to the CoS | Q-02, AH-037 |
| Independent QA reports to the CoS | the PRD trace lists QA under the Director; the package adds a dotted line | Q-05, AH-016; PRD text not seen |
| CoS keeps strategic authority | package gives the Director "complete control" | PC-15 |
| Owner-reserved decisions | the package asks approval for every action | Q-06, AH-019 |
| No bypass of gates | code lets an initiative start without approval (probe P1) | Q-20, #69 |
| Governed promotion | the package sends every promotion to the owner | Q-13, AH-022 |
| Independent review | code lets the owner write a QA verdict, and lets the owner and QA rewrite an issued one | AH-096; `G-10`; #69 |

## 5. Implementation-readiness findings

| Question | Answer |
|---|---|
| Undefined handoffs? | none in the pipeline |
| Errors in the design files? | none known. AH-075 to AH-087 are corrected; MIG-03 in 15 now matches 06 |
| Missing scenarios in 15? | none known. The three named in version 0.7 are SIM-F32 to SIM-F34 |
| Unclear decision rights? | none in the draft; Q-02 and Q-22 may change them |
| Unresolved dependencies shown as done? | none found |
| Missing record schemas? | three deliverable types and four QA types, listed as `S-2` and `S-3` |
| Missing code behaviour? | yes: `G-1` to `G-10`; until `G-6`, people drive the waits and rework |
| Contradictory permissions? | none in the draft; today's code refuses `P-1` to `P-9` until changed, and reads more widely than `P-10` allows |

## 6. QA report on the remediation of 2026-12-25

Author's check. **Not independent QA.**

| # | Area checked | How | Result |
|---|---|---|---|
| 1 | PRD | read; compared line by line with 2.0 | 2.0 unchanged; 2.1 differs only where its list says |
| 2 | Decision pack | read | agrees with 07, 09, 13 and 17 |
| 3 | Authority and RACI | read | D3 is PROPOSED in 09, 13, 21, 25, pack and PRD |
| 4 | Role access matrix | read against 14 and 21 | **14 and 21 still gave QA the old wide read.** Corrected to D15 |
| 5 | Workflow model | script and read | one stage 8 wording; labels and order unchanged |
| 6 | Migration documents | read | real-record limit stated; synthetic set written; none run |
| 7 | Progress register | read against GitHub | commits and CI results current |
| 8 | Issues #40 to #49 | read | each had an old body and a later update that disagreed; rewritten, old text kept |
| 9 | #69 references | read | linked, not copied; one new gap reported there |
| 10 | Pull request #35 | trial merge in a throwaway copy | one conflict; see 24 section 4 |

| Looked for | Found | State |
|---|---|---|
| Contradictory authority | QA "verdicts only" against evidence and reports | corrected (AH-097) |
| Conflicting role counts | none: 9 active, 2 planned everywhere current | - |
| Wrong active or planned status | PRD 2.0 chart left out the planned roles | corrected in 2.1 |
| Stage numbering or names | three names for stage 8 in Phase 1 | corrected (AH-098) |
| Missing dependencies | public key, #35 and re-verification missing from #47 and #48 | corrected in 06 and the issues |
| Unsupported completion claims | "verdict cannot be overturned" test does not cover QA or the owner | corrected in 26; probe run (AH-096) |
| Wrong branch or merge status | 23 and 24 showed the read limits as a separate branch | corrected |
| Approval and hash | PRD and access matrix outside the list | added (AH-099) |
| Duplicate tasks | the same QA and evidence text in all ten issues; findings of #69 repeated in #42 | consolidated |
| Untestable criteria | "rollback is tested", "least privilege is confirmed" | replaced by named tests |
| Stale owner decisions | Q-20, Q-21 and Q-27 marked open after D8 and D9 | corrected in 07 |

**Outstanding after this work**

| Item | State |
|---|---|
| Issued QA verdict can be rewritten in code | fixed on the branch at `4dc5422`; still open on the baseline |
| Synthetic migration, rollback and history tests | not run |
| Rollback with real records | untested |
| `G-10`, `P-9`, S-9, UFLI field refusals, two Director refusals | designed, not tried |
| Open work under old IDs; which `09` folders exist in Drive | **UNVERIFIED** |
| Live host behaviour | **UNVERIFIED** |
| Transformation and System Integrity PRDs | not found; compatibility **UNVERIFIED** |
| Human review | not done |

## 7. Six-finding remediation, 2026-12-25

### 7.1 Report per finding

| # | Finding | Evidence read | Real? | Changed | Issues | Still blocking |
|---|---|---|---|---|---|---|
| 1 | D3 used as if approved | 05, 06, 07, 09, 11, 13, 15, 21 to 26, 28, pack | yes: about ten plain uses in 11, two in the PRD | 05, 09, 11, 13, 21, 23, 26, 28, pack | #44, #46, #47 | D3 is not approved |
| 2 | risk route beside D9 | D9 in 07: "Before the build", never changed; #42, #49, #69 | yes: #42 and #49; the PRD had no exception | 06, 07, 24, 28, pack | #42, #47, #48, #49 | K-F1, K-F2 |
| 3 | `G-10` had no single owner | `write_policy.py`, `memory_service.py`, QA schema and skill, tests; new probes | yes, and wider: a new pass can hide a fail; no evidence field | 09, 11, 13, 15, 21 to 23, 26 | #47, #69 | not built; owner yes needed |
| 4 | version 0.5 approval overstated | 07: the owner's words; owner's answer of 2026-12-25 | yes: 00, 07 and 17 | 00, 06, 07, 17, 28, pack | #44 to #47 | Levels 2 and 3 |
| 5 | #35 called reconciled after a trial | whole pull request, CI, its three reports | yes | 24 section 4.2, 06, 28 | #47, #48 | review, owner yes, merge |
| 6 | "#69 fixes" too vague | #69, #52 to #54, #58, #59, #62 to #68, #70; tests on two commits | yes | 24 section 4.1, 06 | #47, #48, #69 | the open rows of 4.1 |

### 7.2 Consistency, 18 checks

PASS means the documents agree. It does not mean the thing exists or is approved.

| # | Check | Result | Source |
|---|---|---|---|
| 1 | nine active, two planned | PASS | 09 section 3; 28 section 2; pack section 2 |
| 2 | reporting lines | PASS | 09 section 1; 28 section 2.2; pack section 1 |
| 3 | Chief of Staff is the only orchestrator | PASS | 09 section 4; 13; 28 section 6 |
| 4 | Director's assignment is conditional | PASS | 09 section 4.1; 11 header; 13; 28 sections 3, 6, 12; pack D3 |
| 5 | QA line and rights | PASS | 09 section 6.0; 14; 25 section 2.1 |
| 6 | no Transformation Agent | PASS | 09; 28; pack section 2 |
| 7 | stage 8 inactive in Phase 1 | PASS | 11 section 4; 28 sections 4 and 9 |
| 8 | 8b and 8c mandatory | PASS | same |
| 9 | owner gates | PASS | 09 section 7; 11 |
| 10 | D1, D2, D3 open | PASS as documents; **BLOCKED** as decisions | 07 register; pack; #46 |
| 11 | D9 with K-F1 and K-F2 | PASS as documents; **BLOCKED** as work | 07; 06; 28 section 11; #42 |
| 12 | `G-10` has one owner | PASS as documents; code: **FAIL** then, fixed on the branch at `4dc5422` | 23 section 4.2; 24 DEP-12; #69 |
| 13 | #69 boundary | PASS; DEP-23, 26 and 27 **UNVERIFIED** | 24 section 4.1 |
| 14 | #35 dependency | PASS as documents; **BLOCKED** as work | 24 section 4.2 |
| 15 | approval terms | PASS | 17 section 1.1; pack |
| 16 | rollback and synthetic limits | PASS; the tests **NOT RUN** | 05 section 7.2; 15 section 3.1 |
| 17 | approval tied to hashes | PASS | 17 section 5 |
| 18 | issues match the register | PASS | #40 to #49, #69; 24 |

**Update, version 1.7: settled by the owner (D3), from the day the build is live.** **Contradictions left between authoritative documents:** one, and it needs the owner. The 2026-12-15 authority documents in Drive do not let agents assign tasks; the proposed design does (D3). It is recorded, not settled.

### 7.3 Final QA report

| Item | Content |
|---|---|
| Run on the baseline `0bd0561` | 593 tests passed: security, contract and ten more files (24 section 4.1) |
| Run on this branch `286d356` | 846 passed, 1 skipped (needs the owner's key) |
| Run on the corrected documents, before commit | whole suite in four parts: 1,324 passed, 1 skipped. Validator: 0 critical, high or medium. Lint clean |
| Run on #35 `c1ca1c4` | its 27 integration tests passed |
| Probes | verdict edit by four identities and a new pass over a fail, on both commits |
| Not run | the eight verdict-lock tests; synthetic migration, rollback and history; live host; live Etsy, browser, Canva, ProfitTree; real-record rollback |
| Unresolved | DEP-12 and DEP-13 in code; DEP-23, 25 to 29; `P-9`, S-9 and UFLI field refusals not tried |
| Owner decisions | 07, owner decision register |
| Human QA | not done. Two people: #45, and the #69 rows with #35 (D22) |

These are the author's checks on made-up data. **They are not independent QA.**

### 7.4 Check of the human review register

The owner's AI-assisted register was compared with the files at `7e861fd`.

| Entry | Result of the check |
|---|---|
| HR-15 FAIL | right. Corrected in design (D20, P-10) |
| HR-05 version | right: the criterion said 2.1, the file 2.1.1 |
| HR-10 | right, and wider: 05 pointed to 03, outside the approval set (AH-108) |
| HR-01, HR-03, HR-04 | right: only a person can close them |
| HR-14, "UFLI name in titles and tags is unresolved" | not right: settled in 09 section 7.1 and SIM-F32. The edition and date are missing |
| HR-10, 12, 17, 18, test runs asked for now | not possible before the build. They belong to #47 to #49 |
| HR-15, K-F1 and K-F2 before design sign-off | stricter than D9, which says before building. D9 stands |
| HR-06 to 09, 11 to 13, 16, 19 | no contradiction found |
| HR-20 to HR-23 | not in the text received |

| Check of the new access design | Result |
|---|---|
| 25, 14 and 21 give the same rights | PASS, by script |
| no right wider than in 25 version 0.4 | PASS, by script |
| each "Context to load" in 11 section 4.1 can still be opened | PASS by reading, if the task names it |
| the rules in code | **NOT BUILT, NOT RUN** (SIM-F41) |

These are the author's checks, not independent QA.

### 7.5 Pre-review of `f8334c1`, five defects

The owner sent an adversarial pre-review. It is not the human review; #45 stays BLOCKED.

| # | Defect | Real? | Fixed in | Finding |
|---|---|---|---|---|
| 1 | QA sees a standard only if the author cites it | yes | 25, 14, 21, 11. **PROPOSED, D21: it amends the owner's D15** | AH-110 |
| 2 | the gate wanted a field in a locked verdict | yes, also in the stage 4 gate contract of 11 | 09, 11, 15, 22, 23 | AH-111 |
| 3 | 21 short of rights that 25 and 14 give | yes; 25 and 14 also differed on layer `10` | 21, 25, 14 | AH-112 |
| 4 | D3 unmarked in 06, 09, 13, 21 | yes, also in 09 sections 6.4 and 10, 12 and 23 | the same files | AH-113 |
| 5 | stale PRD, Q-27 and access lines | yes, also in 03, 08 and seven file headers | 03, 05, 06, 08, 10 to 15, 25, 28 | AH-114 |

**Earlier passes here that were wrong:** 7.2 rows 4 and 11, and 7.4 "25, 14 and 21 give the same rights". That script compared reading only.

| Check now | Result |
|---|---|
| 25, 14 section 6 and 21 section 5: read and write, 13 layers, three role columns | PASS, by script |
| Director's delegation unmarked in the eleven files, 21, 22 or 23 | none, by search and reading. 11 keeps one notice at its top that covers the whole file; 09 keeps one in 4.1 |
| hierarchy PRD called missing, or Q-27 open | none |
| text that fills `decision_ref` after issue | none |
| each QA input in 11 section 5 can be opened | PASS by reading, **only if D21 is approved**. Under D15 the scope `KB`, brand and print rules need a citation |
| PRD 2.0 against 2.1.3 | every change is on its list |
| the corrected rules in code | **NOT BUILT, NOT RUN** |

These are the author's checks, not independent QA.

### 7.6 After the review package: `G-10` and DEP-13, 2026-12-25

| Check | Result |
|---|---|
| earlier probes: QA and owner edit a fail; QA files an unnamed pass | all refused; before, allowed |
| each new rule broken on purpose, 23 ways (21 for `G-10`, 2 for DEP-13) | a test failed each time |
| existing tests | none removed or weakened |
| files under review | unchanged; combined hash `6ba06f04…70de3` |

The eleven files still say `G-10` is not built. That was true when they were hashed. A change would void the review package, so the state is kept in [24](./24-issue-progress-register.md).

### 7.7 Files under review renewed for D3 and D21, 2026-12-25

The owner asked for it. Package 3 is void. Its combined hash was `6ba06f0483632f297a7d1b31eb08d0d661a94d8c94783ce5514592b083470de3`.

| Check | Result |
|---|---|
| D3 or D21 called proposed, open or unapproved in the eleven files, 21, 23 or 26, history lines aside | none, by search |
| D3 or D21 shown as a right that holds today | none found, by search and reading. 09 section 4.1 and the notice at the top of 11 rule the whole set |
| 25, 14 section 6 and 21 section 5: read and write, 13 layers | equal, by script |
| PRD 2.0 against 2.1.4 | every change is on its list |
| rights, limits, stages, gates | none changed. Only state: approved or not, built or not |
| 10 | unchanged; same hash |

Author checks, not independent QA.

### 7.8 Agent cards, and three statements withdrawn, 2026-12-25

Decision pack 1.11 and file 07 version 1.10 were pushed with wrong statements. They are withdrawn:

| Statement | Fact |
|---|---|
| the stage 4 owner approval is new, waits for the owner and voids package 4 | 09, 11 and 13 had it when they were hashed. Package 4 is valid |
| the owner had not approved `G-10` as a rule | approved 2026-12-25: 07 |
| the owner's first brief numbered the stages 3, 4 and 5 | it uses the labels 5c, 8, 8b and 8c, as the PRD does. The numbers came from list formatting |

| Check of the cards in pack 1.12 | Result |
|---|---|
| eleven roles, status and reporting line against 09 section 3 | equal, by script |
| each refusal of the old section 4 still in section 2 | yes, by script |
| job, output and refusal against 09 sections 3 to 6, 13 sections 2 to 4 | no right added, by reading |
| the eleven files against their hash list | unchanged |

Author checks, not independent QA.

## 8. Limits

The author of the set made these checks. A script finds missing or unequal text, not wrong judgement. Review R1 proved the point: it found false statements that this report had passed. Review R2 found more in version 0.4. Version 0.6 of the design also passed here, with six gaps in it: these checks compared names and tables, and did not ask whether a forbidden act was still possible. The script is not stored in the repository, so a reader cannot rerun it. Nothing here tests code or a live host.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.4 | 2026-12-24 | false passes corrected; checks rerun on version 0.4 |
| 0.5 | 2026-12-24 | three more false passes corrected; four checks added |
| 0.6 | 2026-12-24 | Phase B checks added |
| 0.7 | 2026-12-24 | checks for version 0.6; open points in 15 |
| 0.8 | 2026-12-24 | a check that every refused right has a test; version 0.6 passed when it should have failed |
| 0.9 | 2026-12-24 | files 24 to 26 and the reissued pack added. Author checks only; section 1 results were not rerun except role count, links and UFLI fields |
| 1.0 | 2026-12-25 | PRD, package, note and QA report compared by reading, clause by clause. Eight findings the earlier checks had missed: AH-088 to AH-095 |
| 1.1 | 2026-12-25 | author rerun of links, versions, finding counts and hashes after the #69 merge. The version of 09 named in the pack was one behind; corrected |
| 1.2 | 2026-12-25 | QA report on the remediation of 2026-12-25; three stale results corrected |
| 1.3 | 2026-12-25 | six-finding report; 18 consistency checks; final QA report |
| 1.4 | 2026-12-25 | check of the human review register; access design |
| 1.5 | 2026-12-25 | five defects of the pre-review; three earlier passes withdrawn |
| 1.6 | 2026-12-25 | G-10 and DEP-13 checks |
| 1.7 | 2026-12-25 | D3 conflict settled by the owner; two reviewers (D22) |
| 1.8 | 2026-12-25 | files under review renewed; package 3 void |
| 1.9 | 2026-12-25 | agent cards checked; three wrong statements withdrawn |
