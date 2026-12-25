# Decisions and status

**Start here.** This is the only file that says what is decided, built, open or blocked. It is not signed, so a change here cancels no review. **As of 2026-12-25.**

| File | Holds | On the hash list to be signed |
|---|---|---|
| [design.md](./design.md) | what the system is: agents, limits, stages, QA, records, access | yes |
| [build-and-test-plan.md](./build-and-test-plan.md) | how it is built, tested, switched on and undone | yes |
| this file | decisions, open items, issue status, blockers, hashes, approval form | no |
| [review-form.md](./review-form.md) | what the human reviewers check and fill in | no |
| [qa-remediation.md](./qa-remediation.md) | findings QA-01 to QA-10: evidence, corrections, what is left. No rules | no |
| [implementation-qa.md](./implementation-qa.md) | #49: one result per test scenario, run by the author. No rules | no |
| [27-agent-hierarchy-prd-v2.md](./27-agent-hierarchy-prd-v2.md) | the owner's PRD 2.0, unchanged | no; kept as received |
| [archive/](./archive/README.md) | the 34 files these replace. History, not rules | no |

`04-…`, `28-…` and `decision-pack.md` are one-line pointers, so that older links still work.

If the files differ: `design.md` for what, `build-and-test-plan.md` for how, this file for the state. A rule found only in the archive is not in force; report it.

## 1. Where it stands

**The 11-role hierarchy is built and switched on, on the working branch only.** The baseline and `main` still hold the six earlier agents. Nothing of it is merged, independently checked or in real use. **No merge is approved.**

Four states are kept apart in every file and issue:

| State | 11-role hierarchy | #69 fixes | Pull request #35 |
|---|---|---|---|
| on the working branch | yes, C1 to C6 | yes | yes, fitted to the design (D30) |
| on the baseline | no | no | no |
| independently checked | no | no | no |
| in real use | no | no | no; every service off |

| Approval | State |
|---|---|
| Level 1, design progression | given 2026-12-24 for version 0.5, planning and documents only (D17) |
| Level 2, signature on the hash list | **not signed.** Version 1.3 approved in chat for work on the working branch only (D28, D29) |
| Level 3, the owner's yes to bring the hierarchy to the baseline | **not given** |

| Issue | Subject | Status | Outstanding | Next, by |
|---|---|---|---|---|
| #40 | programme | PARTIALLY COMPLETED | every gate from #45 on | keep this file current, agent |
| #41 | hierarchy delta | PARTIALLY COMPLETED | sample check of F1 to F21 in the owner's review | signature, owner |
| #42 | knowledge corpus | PARTIALLY COMPLETED | K-F2 written to Drive; K-F3 on the baseline; human check | run the level script, owner |
| #43 | runtime evidence | BLOCKED; runtime UNVERIFIED | traces L-1 to L-8 | provide a host before go-live, owner |
| #44 | decision pack | PARTIALLY COMPLETED | signature | signature, owner |
| #45 | review of the design | **PASS stated by the owner, not independent** (D27) | evidence per criterion was not given | signature (#46), owner |
| #46 | approval | version 1.3 approved for building (D28) and for the switch on the working branch only (D29), without a signed sheet | every merge needs its own yes | rows 1 to 7 of section 4, then each merge, owner |
| #47 | hierarchy build | BUILT ON THE WORKING BRANCH, C1 to C6: nine agents active, four old ones retired there. Tested by the author on made-up records. Not merged, not live | a check on real records and a real host; the merge | rows 2 to 7 of section 4, owner |
| #48 | memory and access build | BUILT ON THE WORKING BRANCH and in force there: need-to-know reads and folder rights. Not merged, not live | record levels; new Drive folders; reading speed on the live Drive | run the level script, owner |
| #49 | implementation QA | PARTIALLY COMPLETED: author-run evidence on made-up records ([implementation-qa.md](./implementation-qa.md)). Result today: BLOCKED | the owner's review; scored model runs; real files; real records | read the result page, owner |

**The owner reviewed the older set (package 4) on 2026-12-25** and found it too long, with a risk of inconsistency. That is owner feedback, not the independent review, and it is why this shorter set exists. Package 4 is void.

## 2. Decisions

### 2.1 Still open

| ID | Decision | Recommendation | If missing |
|---|---|---|---|
| D2 | signature on the exact hash list. It confirms every decision below and every `P-`, `S-` and `G-` item | before the second merge | no merge of the hierarchy |
| D6 | UFLI edition and date. **Not established.** The owner has no copy of the manual and plans a website connector; not built. Seen online, not verified: ISBN 978-1-7320468-2-5, Ventris Learning; one library says 2022, sellers say 2023; no edition number | read edition, year and printing from the copyright page of a manual, or ask the publisher | stage 3A cannot start and QA-2 cannot pass a product |
| D7 | the owner's public key; then allow the #69 fixes onto the baseline. Owner: later | key first | every approval is refused after the merge |
| K-F2 | run the approved script that writes the access levels to Drive. Of the 35 records it covers 31; the four product drafts wait, because a change would cancel their QA pass. **Not run:** on 2026-12-25 none of the 35 had changed | check first, then run; before the verdict lock is live | seven records can no longer get a level |
| Level 3 | a separate yes to bring the hierarchy to the baseline (second merge) | last, after section 4 | the hierarchy stays on the working branch |
| #35 | accept the rights as fitted to the design: section 4.2 | accept; every service stays off | the second merge stays blocked |
| Branch protection | require the `integrity-gate` check on `feat/cos-baseline` and `main`; steps in section 4.3. The design does not make it a condition for building; the owner may | yes, before the first merge | a failed check does not stop a merge |
| Live host | a place to run the agents for L-1 to L-8 | before go-live | no go-live |
| Series roadmap | who holds the product-series roadmap. **Not decided** | the Director proposes it by `HOF`; the CoS sets the priority; the owner approves each initiative in it, and any change of strategy (OA-12) | one duty has no holder |
| Cost inputs | may a specialist see the owner's cost figures | one `internal` summary figure; the rest restricted | the case marks cost as unknown |
| `APR-000001` | pending; it lapses on 28 December 2026 | let it lapse, if no longer wanted | it lapses |
| Q-26 | one line: why add roles with no proof of a bottleneck | the owner's reason | exception not on record |
| Q-29, the rest | points DR-03 to DR-06 in [qa-remediation.md](./qa-remediation.md). The Drive folder ID and the shared chat link are removed from the current files. **The history still shows both: the owner must turn the chat link off** | turn the link off now; private repository | the old chat stays open to anyone who finds the link |
| Q-30 | run one product on today's pipeline first. Asked again on 2026-12-25, **not answered** | no: the new roles are built, and a trial on the old ones delays the merge | row 7 of section 4 stays open |
| Q-31 | merge some of the 25 steps | after the first product made on the 25 steps, by section 2.3. The product of Q-30 runs on today's pipeline: it gives a comparison, not a measure of the 25 steps | the steps stay |
| OD-02, OD-08 | confirm that two older worksheet answers are replaced | confirm | two answers on record |

### 2.2 Made

Given in chat. They settle the text. **They are not the signature;** D2 confirms them.

| ID | Decision | In force |
|---|---|---|
| D3 | the Director may assign work, with the limits of design section 3.1. Replaces the 2026-12-15 rule that no agent assigns tasks | when the signed build is live |
| D4 | commercial validation: the Director recommends, the CoS decides | with the build |
| D5 | the control steps stay inside the stages | with the build |
| D8 | order: #69 fixes, #35, then the hierarchy | now |
| D9 | constitution (K-F1) and classification (K-F2) reviewed, approved and in place before building. No risk acceptance instead | now |
| D10 | `APR-000001`: the owner asked what it covers; answered; not changed | - |
| D11 | the owner approves initiatives, specifications and reserved actions, not each research or drafting task | with the build |
| D12 | QA is fully independent; the Director may only read verdicts | with the build |
| D13 | stage 1 stops an idea only for a hard reason; a weak score means hold | with the build |
| D14 | the customization note as received is current | - |
| D15 | QA reads two folders plus the records a review names; index and constitution added | until the build is live, then D21 |
| D16 | a live-host test is required before go-live, not before building | now |
| D17 | "Approve v0.5 as is" meant Level 1 only | now |
| D18 | #35: code and permission changes accepted and merged after the #69 fixes; live services stay off until tested separately | now |
| D20 | need-to-know reading for the Director and specialists | with the build |
| D21 | QA reads `02` without a citation, and records the CoS names in the commission | when the signed build is live |
| D22 | two reviewers, not one. Replaces D19 | **replaced by D27** |
| D27 | **the owner is the only human reviewer, for design and code. Replaces D1 and D22.** Nobody independent has checked either. The owner directed the design and does not read code, so the code rests on the author's tests. Risk accepted by the owner on 2026-12-25. Look at it again before go-live, at the latest on 2027-03-25 (proposed date) | now |
| D28 | **build steps C1 to C5 may start now, on the working branch, with every new role switched off.** Version 1.3 (combined hash in section 6) is approved for this without a signed sheet. For these steps only, rows 2 to 7 of section 4 need not hold first; this changes D8 and D9 for building, not for switching on. **C6, every merge and every Drive change still need the owner's separate yes, and rows 2 to 7 hold before C6.** Given by approving the written build plan on 2026-12-25 | now |
| D29 | **the switch C6 may be made on the working branch.** No merge and no Drive change. Rows 2 to 7 of section 4 did not hold first; this changes D28 on that one point. **They still hold before any merge into the baseline or `main`.** Given in chat on 2026-12-25 | now |
| D30 | **pull request #35 is fitted to the design on the working branch** and reaches the baseline together with the hierarchy, after the #69 fixes. Rights only where the design gives them; Canva and ProfitTree for nobody; all services off. Changes D8 and D18: no merge of its own. #35 itself stays open and unchanged until the owner accepts section 4.2. Given on 2026-12-25 | now |
| D31 | **two merges:** first the #69 fixes and documents, then the hierarchy with #35. Each needs its own yes. Given on 2026-12-25 | now |
| D32 | #49: the owner alone does the final review (D27 stays). Recorded as not independent; best possible result CONDITIONAL PASS. Given on 2026-12-25 | now |
| D23 | the owner approves at stage 4 and at stage 9 | with the build |
| D24 | a mention of UFLI is approved with the final package at stage 9, not before stage 8b | with the build |
| D25 | web and Etsy pages only where a step needs them. Any other role asks the CoS, who has a role with that source collect it | with the build |
| D26 | eight points on which the older files disagreed. List: [archive/COVERAGE.md](./archive/COVERAGE.md) section 2 | with the build |
| `G-10` | nobody edits an issued verdict, the owner included | when merged |
| K-F1 | constitution version 2, 37 rules, approved; saved to Drive as `KB-000001` | now |
| K-F2 | 32 records internal, 3 restricted; approved | when written |
| Q-34 | Common Core ELA, 2010 | with the build |
| Q-29 | the Drive folder ID and the shared chat link are removed from the two older files | now, on the working branch |
| Q-35 | findings carry the labels of constitution rule 11: verified, observed, inferred, a guess to test, unknown (design 11). `AGENTS.md` and the Chief of Staff's `SOUL.md` still use older words; not aligned yet, wording only | with the build |
| Q-36 | the agent drafts the adult script; the owner writes the final words (design 8.6) | with the build |
| Q-37 | a dated owner `DEC` is enough for OA-12 and OA-13. It opens no QA gate | with the build |
| Files | this redacted set may be in the public repository (Q-17). A private repository is still recommended | now |

Q-04 to Q-14, Q-16, Q-19 to Q-25, Q-27, Q-28, Q-32 and Q-33 were answered as written into the design. Options and wording of every answer: [archive/07](./archive/07-owner-decisions-and-open-questions.md).

### 2.3 Review of the 25 steps after the first product (Q-31)

**Proposed, not approved.** No step is merged before this review.

| Point | Content |
|---|---|
| Which product | the first one made on the 25 steps |
| Finished when | its 11 gate is passed on a first owner export; all six QA types are on record; no gate was skipped |
| Evidence | the owner's hours log (design 14.4); task and handoff dates; returns; verdicts; gate stops |
| Measures | days worked and days waited per step; owner hours, build shown apart; rework rounds; first-pass QA; stale-approval stops; **for each step: what it caught or changed** |
| A step is a candidate when | it caught nothing, changed no decision, and its check can stand in a neighbouring step with the same actor |
| Never a candidate | the mandatory gates of PRD 2.0, the independence of QA, owner approval at 4 and 9 |
| When | at the first monthly review after that 11 gate |
| Who | the CoS proposes; **the owner decides** |
| Then | a merge changes `design.md`: new version, human review, signature, and a yes to build |

## 3. Built, tried, never tried

"Tested by the author" is not independent. None of the 11-role design or code has been checked by a person outside its authorship, and D27 no longer asks for it.

| Item | On the working branch | On the baseline | Independently tested | In real use |
|---|---|---|---|---|
| Design documents | yes | no | **no** | - |
| Reading limits per folder (K-F3), QA limits included | yes; author tests pass | **no** | **no** | **UNVERIFIED** |
| Approval, task and stale-work checks (#69) | yes; author tests pass | **no** | **no** | **UNVERIFIED** |
| Verdict lock (`G-10`), clearance check (DEP-13) | yes, `4dc5422`; author tests pass | **no** | **no** | **UNVERIFIED** |
| Owner's public key | no | no | - | - |
| Eleven-role hierarchy, C1 to C6 | yes, switched on (`52931bc`); author tests pass | **no** | **no** | **no** |
| Outside services (#35), fitted | yes (`c4aae41`); tested against stand-ins only | **no** | **no** | **no**; no accounts |
| Memory and integrity work, #15 to #22 and #25 to #32 | yes | yes | see those issues | **UNVERIFIED** |

**Tried on made-up records:** every scenario that code can answer, the whole Phase 1 path, stop and resume, going back at C3, C5 and C6. Results: [implementation-qa.md](./implementation-qa.md). The scratch trial that came before the build is replaced by it: [archive/23](./archive/23-phase-b-migration-and-tests.md).

**Never tried:**

- anything that needs a model's judgement, such as spotting a wrong page count (SIM-S18 and 11 of the 41 refusals);
- real exported product files; new Drive folders; live Drive; any live host;
- going back with real operational records; freezing all writing during a switch (MIG-09);
- any outside service with a real account.

**Known in the baseline's code:** QA and the owner can still rewrite an issued verdict there. On the working branch nobody can, but without the owner's public key it refuses every approval. Which statistics the owner's Etsy account exports, and whether open tasks name old agent IDs, is **UNVERIFIED**.

### 3.1 Owner-gated actions: what code does today

The list itself is design section 12.2.

| Actions | In today's code | Gap |
|---|---|---|
| OA-01 to OA-10 | the enforcer refuses them without a stored owner approval of the right scope, stage, target and hash. On the baseline | the signature is checked on the working branch only (DEP-01). On the baseline the SEO role may also ask for OA-05 and OA-06, and the AEO and Faceless roles for OA-07; on the working branch only the Chief of Staff asks (C6) |
| OA-14 to OA-17 | the memory service concerned asks for the approval. On the baseline | the same signature gap |
| OA-11 | an approval scope exists; no action in code | a rule in text only |
| OA-12, OA-13 | nothing | a rule in text only; an owner `DEC` (Q-37) |
| OA-18 | on the working branch the gate after curriculum QA refuses a deviation without an approved owner `DEC` for that exact version (G-3) | not on the baseline |

Tested by the author only. In real use: **UNVERIFIED**.

## 4. What blocks the merge

By D28 and D29 the build and the switch were made on the working branch before these rows were met. **First merge (#69 fixes): row 3 must hold and the access levels of row 4 be written, because the verdict lock comes with it; then the owner says yes. Second merge (hierarchy and #35): rows 1 to 7 all hold.** (D31) The conditions themselves are in the build plan, section 1.

| # | Condition | State | Who | Issue |
|---|---|---|---|---|
| 1 | Level 2: human PASS, then signature | PASS stated 2026-12-25, not independent (D27); approved for building without a signed sheet (D28) | owner | #45, #46 |
| 2 | every class 1 row below on the baseline, tested there, accepted by the owner | first merge prepared on `claude/sys-69-baseline` at `c6d51ae`; full suite 1,372 passed, 1 skipped. **Not merged** | agent; owner accepts and allows the merge | #69 |
| 3 | public key on the baseline | missing | owner | #69 |
| 4 | K-F1 and K-F2 in place | K-F1 in Drive; K-F2 approved, not written | owner | #69, #42 |
| 5 | rights of #35 accepted; it merges with the hierarchy (D30) | fitted on the working branch; **not accepted** | owner | #35 |
| 6 | baseline re-verified after 2 and 3 | cannot start | agent | #69 |
| 7 | answer on Q-30, then Level 3 | open | owner | #46 |

Not needed to build, but later: the migration and rollback tests (release), a live host (go-live), the UFLI edition (first product).

### 4.1 #69, finding by finding

Class 1: mandatory before the second merge. 2: needed, but not for this build. 3: not relevant. 4: owner decision. 5: unverified. A class 1 row closes when the control is on the baseline, its tests pass there, the owner has accepted it (D27), and any skipped test has a written answer. Test names per row: [archive/24](./archive/24-issue-progress-register.md) section 4.1.

| Finding | Control | #47 | #48 | On the baseline | Class |
|---|---|---|---|---|---|
| DEP-01, #63 | owner approvals checked with a public key | yes | yes | **no**; built on the branch | 1 and 4 |
| DEP-02, #58 | owner-level work needs a signed approval | yes | yes | **no**; built on the branch | 1 |
| DEP-03 | stale work is refused | yes | no | part; the rest built on the branch | 1 |
| DEP-04 | approved initiative keeps its scope | yes | no | **no**; built on the branch | 1 |
| DEP-05 | nobody rewrites their own task brief | yes | no | **no**; built on the branch | 1 |
| DEP-06 | a finished task names work from its own initiative | yes | no | **no**; built on the branch | 1 |
| DEP-07, K-F3 | folder limits on direct memory reads | no | yes | **no**; built on the branch | 1 |
| DEP-08, K-F3 | folder limits on search and context packages | no | yes | **no**; built on the branch | 1 |
| DEP-09, D15 | QA reads only what the owner chose | yes | yes | **no**; built on the branch | 1 |
| DEP-10, K-F1 | constitution text exists | yes | yes | in Drive | 1 and 4 |
| DEP-11, K-F2, #53 | business records have a classification | yes | yes | **not written** to Drive | 1 and 4 |
| DEP-12, `G-10` | issued QA verdict locked | yes | yes | **no**; built on the branch | 1 |
| DEP-13 | constitution documents checked against clearance in a context package | no | yes | **no**; built on the branch | 1 |
| DEP-14, #64 | approval names its target and works once | yes | no | yes | 1 |
| DEP-15, #65 | handoff has a real sender and a legal route | yes | no | yes | 1 |
| DEP-16, #67 | Chief of Staff keeps to its folders | yes | yes | yes | 1 |
| DEP-17, #68 | each folder takes only its record types | yes | yes | yes | 1 |
| DEP-18, #58 | pipeline gates read real QA and approvals | yes | no | yes | 1 |
| DEP-19, #59 | planned agents take no work | yes | yes | yes | 1 |
| DEP-20, #54 | a read without a caller is refused | no | yes | yes | 1 |
| DEP-21 | no write without its lock token | no | no | yes | 2 |
| DEP-22, #66 | validator finds secrets and wider rights | no | no | yes | 2 |
| DEP-23, #62 | controls once only on `main` | - | - | yes: `main` is fully contained; every test on `main` still exists and passes on `c6d51ae` (compared by name, 2026-12-25) | 2 |
| DEP-24, #52 | old retrieval path | no | no | open | 3 |
| DEP-25, #70 review, medium 3 | one Drive client does not refresh the other's cache | no | no | open | 2 |
| DEP-26, #70 review, medium 4 | two Drive clients call the tool differently | no | no | open | 2 and 5 |
| DEP-27, #70 review, medium 6 | single use of an approval across machines | no | no | open | 2 and 5 |
| DEP-28, #70 review, low 8 | approval conditions are taken on the caller's word | no | no | open | 2 |
| DEP-29 | failed checks stop a merge (section 4.3) | no | no | **no** | 4 |

Twenty class 1 rows: 7 on the baseline, 11 built on the branch only (DEP-03 partly on the baseline), 2 are owner texts. None has an independent human check. Write the levels (DEP-11) before the verdict lock (DEP-12) goes live. DEP-23 was compared on 2026-12-25; row 6 repeats it on the baseline; DEP-25 to DEP-28 before live Drive use.

### 4.2 Pull request #35

Read in full at `c1ca1c4`. It adds one governed tool layer for Etsy (read only), browser research, Canva and ProfitTree. On 2026-12-25 it was merged into the working branch and fitted to the design (`c4aae41`, D30). The pull request and its own branch are unchanged and still open.

| Role | May ask for | May not |
|---|---|---|
| Opportunity Intelligence | public Etsy shops and listings; public pages on five approved sites | anything private |
| Customer Intelligence | public pages on the same five sites | Etsy's data service |
| Listing Optimizer | public Etsy shops and listings | the browser |
| Performance Analyst | the public listings of the owner's own shop | any other shop |
| everyone else, the Chief of Staff included | nothing | - |
| Canva, ProfitTree | **nobody** | - |

| Field | State |
|---|---|
| One list of rights | `governance/permission-contract.yaml`, section `external_integrations`; the validator compares it with the action table and each agent's file |
| Fixed while fitting | a made-up listing number could reach private Etsy pages; a draft listing could be read; a setting could add web domains; four retired agents held rights; the guide called the Etsy secret optional |
| Tests | author-run, **all against stand-ins** |
| Known limits | nothing starts the services yet; whoever does must take the agent's identity from a signed session; the web client follows redirects; no safe store for login tokens; the audit file does not survive someone who can rewrite it all |
| Live accounts, start-up code, durable audit storage | **BLOCKED**: none exist |
| Review | none independent |
| Disposition | **waits for the owner's acceptance of the rights above.** That switches nothing on |

### 4.3 Branch protection (DEP-29)

**State on 2026-12-25: off.** GitHub reports `feat/cos-baseline` (`0bd0561`) and `main` (`2554b4d`) as not protected, with no required check and no ruleset. The checks run on every pull request and show a result. They stop nothing. Seven of the nine pull requests merged into these two branches show no check result at all; none was found merged with a failed one.

Only the owner can switch it on: GitHub, Settings, Rules, Rulesets, New branch ruleset.

| Setting | Value |
|---|---|
| Enforcement status | Active |
| Bypass list | empty, so that the owner cannot skip it by accident |
| Target branches | `feat/cos-baseline`, `main`, and `test/protection` for the test below |
| Restrict deletions; block force pushes | on |
| Require a pull request before merging | on. Required approvals: 0, as the owner is the only reviewer |
| Require status checks to pass | on; add `integrity-gate`; branches must be up to date |

**The test**, on `test/protection`, so that the baseline stays untouched. Not done.

| # | Try | Must happen |
|---|---|---|
| 1 | merge a pull request with one test broken on purpose | refused |
| 2 | merge it as the owner, by any route GitHub offers | refused |
| 3 | push straight to the branch | refused |
| 4 | repair the test and merge | accepted |

Record commit, pull request number and a picture of each result. DEP-29 closes only when the owner has seen them.

## 5. Main risks

| Risk | Control |
|---|---|
| a draft taken as approved | the box at the top of `design.md`; section 1 here |
| AI checks taken as independent | D27 says openly that nobody independent has checked |
| something lost in the shortening | [archive/COVERAGE.md](./archive/COVERAGE.md) maps every rule ID and section; a reviewer samples it (HR-03) |
| open control gaps readable in a public repository | make it private (recommended), or move the detail to Drive |
| the author's own tests taken as an outside check | every result page says AUTHOR-RUN; best result CONDITIONAL PASS (D32) |
| more steps than one owner can carry | baseline product and measured time (Q-30, Q-31) |
| Transformation and System Integrity PRDs were never found | no conclusion rests on them; the reviewer decides if it matters |

## 6. Hash list

**The owner stated PASS on 2026-12-25, for HR-02 to HR-20. Approved by the owner for C1 to C5 without a signed sheet (D28). Approved on the same day for the switch on the working branch only (D29). Not approved for a merge.** Changes since that statement: D27 only. One set, one signature. A change to a signed file, even a spelling fix, changes the hash; the list is then renewed. A change in substance also needs a new review and a new signature.

| File | SHA-256 |
|---|---|
| `design.md`, version 1.3 | `8622003cac1508fa09f73e43b70e05f303b83bff66e3777027262e820252155d` |
| `build-and-test-plan.md`, version 1.3 | `7b4a514358b03fe60f1388cffcfb7ae302c52768d0f544599829ca6bc39bc81f` |

Combined SHA-256: `2b238c973b95689528d7e379e7700d4e3c4279ab6c6d7fb4be0d4b72277db28c`

It is the hash of the output of `sha256sum design.md build-and-test-plan.md`, run inside this folder.

**Void:** version 1.0 at `f3ed172`, combined `59f4e6f2f0765eead679b4a5da8b01189e1304ea007607098c73019bca23a8dc`, review package 5; and version 1.1 at `f1005ac`, combined `88e115fb40d3ce2045535c6acc19bb4007464c769c1ecce147968d6664bbf83d`, review package 6; and version 1.2 at `7907e5c`, combined `ef2e83709dbdd3ee8eba82fec7b7fc0ed8dec7fce2682717c7ca1d4beeceb5d6`, review package 7. None was ever signed. Version 1.3 is the only one approved, within D28.

## 7. Approval form (#46)

Empty. Needed before the second merge.

| Field | Entry |
|---|---|
| Version of `design.md` and `build-and-test-plan.md` | |
| Combined SHA-256 | |
| Role roster and statuses (design 2) | |
| Reporting structure (design 2) | |
| Decision rights (design 4, 5) | |
| Delegation boundaries (design 3) | |
| QA independence (design 8) | |
| Workflow stage map (design 6) | |
| Migration scope (build plan 2, 5, 7) | |
| Exclusions (design 15) | |
| Review result (#45), not independent (D27) | |
| Approved by, date, decision record | |

**Level 3, the yes to bring the hierarchy to the baseline, is a separate entry.** Leave empty until rows 1 to 7 of section 4 are met.

| Field | Entry |
|---|---|
| Commit of the baseline | |
| Rows 1 to 7 of section 4 met, with evidence | |
| Combined SHA-256 of Level 2 | |
| Approved by, date, decision record | |

## 8. Changes of this set

| Date | Change |
|---|---|
| 2026-12-25 | statuses corrected: older lines still said that nothing was built. D30 to D32; #35 fitted; #49 evidence page. Signed files unchanged |
| 2026-12-25 | D29: the switch C6 made on the working branch only, with a rehearsal of going back on made-up records. The switch date in `core/pipeline_profiles.py` must be set again on the day of the real merge |
| 2026-12-25 | D28: build steps C1 to C5 started, everything switched off |
| 2026-12-25 | D27: the owner is the only reviewer and stated PASS for the design. Signed files to 1.3: who reviews (build plan 1, 5; design 8.3). Nothing else changed |
| 2026-12-25 | owner answers to Q-29, Q-35, Q-36, Q-37. Signed files to 1.2: one set of finding labels (design 11); the owner writes the final adult text, and how 5c checks it (design 8.6). No other rule changed |
| 2026-12-25 | findings QA-01 to QA-10. Signed files to 1.1: one list of owner-gated actions (design 12.2); four kinds of review and approval kept apart (build plan 1); a `DEC` on a failed check opens no gate (design 4.2); listings state US spelling and standards (design 8.6); step count explained. Here: sections 2.3, 3.1, 4.3, the Level 3 form, Q-35 to Q-37 |
| 2026-12-25 | 35 files became four working files and the owner's PRD. The rest moved to the archive. Earlier history: the change tables in the archive files |
