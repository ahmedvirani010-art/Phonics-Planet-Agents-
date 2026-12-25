# 07 — Owner decisions and open questions

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.11 |
| Revision date | 2026-12-25 |
| Status | Draft. A recommendation is not an approval |
| Sources | Owner Decision Worksheet (Drive); QA report section 8; owner answers of 2026-12-24 |
| Depends on | [04](./04-consistency-and-conflict-register.md), [09](./09-target-specification.md) |
| Unresolved | the owner decision register below |

Index: [00](./00-master-index.md).

"Provisional" answers for Q-02 to Q-20 were accepted for drafting. Q-22 to Q-33 are new; where the set needs an answer it uses the recommendation, which you have not accepted item by item. They are not hash-bound approval. The Q-01 waiver now covers the Transformation PRD only; it is not proof of compatibility.

**Owner answers of 2026-12-24, on closing Phase A.** Given in chat; not a signed `DEC` or `APR`, and not permission to change code.

| Topic | Answer | Recorded as |
|---|---|---|
| Phase A | closed by the owner | Phase B design started |
| Design files at `a98433b` | "Approve v0.5 as is" | **Level 1, design progression only** ([17](./17-implementation-readiness-assessment.md) section 1.1; D17). Not approval of the content, the specification or building |
| Outside review | "Outside review is done" | reported by the owner. Role, independence and verdict **not supplied**; #45 stays open |
| UFLI name | "Factual mention allowed" | with a no-affiliation note and owner approval for each use. Edition and date **not supplied** |

**Later the same day, on Phase B.**

| Topic | Answer | Recorded as |
|---|---|---|
| Q-32 action table | "One shared table" | design accepted; code still needs approval |
| Q-33 corrections | "Correct in one new version" | version 0.6 of 05, 06, 09 and 11. The new hashes are **not yet approved** |
| Next step | "Review Phase B first" | review pack; no code |

**Later again, after a check of the Phase B design.** The owner approved a plan for version 0.7: six corrections (AH-082 to AH-087) and the open points in 15. That is approval to write it, not of the result. The new hashes are **not yet approved**.

"Prior" is a selection recorded in the Owner Decision Worksheet (Drive, 2026-12-24) by ID. It is not hash-bound and #46 is open, so it is treated as a recorded preference.

| ID | Question | Options | Recommendation | Prior | Blocks | Provisional (2026-12-24) |
|---|---|---|---|---|---|---|
| Q-01 | Where are the Hierarchy and Transformation PRDs? | supply; waive | supply | - | PRD conclusions, A3 | PRDs waived 2026-12-24. The revision brief names them again; a second search found neither them nor a System Integrity PRD. **Hierarchy PRD supplied 2026-12-25** ([27](../27-agent-hierarchy-prd-v2.md)); the other two are still missing |
| Q-02 | Do the new roles supersede the 2026-12-15 organisation documents? | supersede; written exception; reduce roster | read the Delegation and Authority Matrix first, then supersede explicitly | - | A1 | supersede explicitly; **the Matrix has not been read for this set** |
| Q-03 | Approve 9 active and 2 planned roles, at which hash? | approve; amend; reject | approve after A2–A4 | OD-07 B (Development planned) | all | **answered 2026-12-24** for design work: 9 active, 2 planned, at `a98433b`. Signed approval open |
| Q-04 | QA as agent or skill? | agent using the skill; skill only | agent using the skill | OD-01 B | B5, C3 | agent using the skill |
| Q-05 | Who commissions QA? | CoS only; Director by dotted line | CoS only | - (package says dotted line) | B1 | CoS only |
| Q-06 | What needs prior approval? | every action; initiative envelope plus Level 3 | envelope plus Level 3 | - | B2, C3 | initiative approval, specification approval after QA, and each owner-gated action |
| Q-07 | Approve the canonical stage map and reorder? | QA report map; keep current order | QA report map | CONF-STG8 (bypass stage 8) | B5 | **Chosen 2026-12-24:** commercial screen before research. All 13 current stages keep their IDs and order; screening is an added step in front, so the "verbatim" note is departed from only by additions |
| Q-08 | Who accepts commercial validation? | CoS; Director | Director does, CoS accepts | OD-02, CONF-OD02 (Director owns) | B5 | Director recommends, CoS decides and writes the `DEC` |
| Q-09 | May the CoS delegate past an unavailable Director? | logged fallback; no | logged fallback | - | B1 | logged fallback |
| Q-10 | Handoff routes | via Director; peer | via Director | - | B3 | via Director |
| Q-11 | Folder names | keep code names; rename to package | keep | - | A4 | keep code names |
| Q-12 | Layer `06` rights and `EXP`/`LL` types | scoped drafts; observations only | scoped drafts for Analyst only | OD-03 B | B4 | was scoped drafts, Analyst only. **Change proposed in Q-24:** no layer `06` right needed |
| Q-13 | Who approves knowledge promotion? | CoS; owner | keep CoS unless you want the queue | OD-03 B (CoS-only promotion); package and QA report add owner approval | B4 | CoS to `validated`; owner to `authoritative` and policy |
| Q-14 | Learning Commons for two roles? | declare read-only; remove | declare read-only | - | B4 | read-only for two roles |
| Q-15 | UFLI reference version, deviation approver, IP and naming limits | - | fix version and date; owner approves deviations; no affiliation claim | - | B5 | **partly answered 2026-12-24:** owner approves deviations; factual mention allowed, with a no-affiliation note and approval for each use. This replaces the stricter recommendation and differs from the customization document only if a title or tag would carry the name: that case is not decided. **Edition and date open** |
| Q-16 | Who builds in Phase 1? | owner; VA; both | state one | OD-07 (VA-only wording) conflicts with package (no external VA) | A2 | owner builds, no VA in Phase 1, as #44, #46 and the QA report state |
| Q-17 | Where do transformation documents live, given a public repository? | Drive only; repository; repository redacted | make the repository private; otherwise Drive for control gaps and business detail | OD-08 B (Drive only) | A1 | repository, redacted, for this set. Differs from OD-08; needs a decision record |
| Q-18 | Who is the human independent reviewer? | name | required | - | A5, E2 | **reported done by the owner, 2026-12-24.** Reviewer role, independence and verdict not supplied, so #45 cannot be closed on this record |
| Q-19 | Accept Phase 1 loss: marketing, Teachers Pay Teachers, community drafts, structured data; how does sales data arrive? | keep holder; defer; retire | defer, recorded | OD-05 B, CONF-CH01 | A3 | deferred |
| Q-20 | Fix existing control gaps first (initiative start without approval, task completion without review)? | under #69 before hierarchy; together | before, under #69 | - | #69 | **settled 2026-12-25 (D8):** #69 first |
| Q-21 | PR #35 and `claude/sys-69-read-limits` before Phase C? | merge; rebase later; drop | decide before C1 | - | C | **settled 2026-12-25 (D8):** #69 fixes, then #35, then the hierarchy |
| Q-22 | Who may stop an idea at screening? | Director; CoS; owner | Director advances or holds; CoS confirms a stop | - | B5 | **answered 2026-12-24** for design work, with the v0.5 set (Q-22: as recommended) |
| Q-23 | Add four QA review types, a release check (8b-R) and claims QA on every listing? | all; final-file only; none | all | - | B5 | **answered 2026-12-24** for design work, with the v0.5 set (Q-23: as recommended) |
| Q-24 | Store `EXP` as a performance review and `LL` as an observation? | map to existing records; new record types | map | OD-03 B (scoped drafts) | B4 | **answered 2026-12-24** for design work, with the v0.5 set (Q-24: as recommended) |
| Q-25 | Review date for capabilities that are not active? | a date; the Phase 1 release decision | Phase 1 release decision | - | A3 | **answered 2026-12-24** for design work, with the v0.5 set (Q-25: as recommended) |
| Q-26 | Written exception for adding roles without evidence of a recurring bottleneck? | exception; supply evidence; six or seven active roles, with Independent QA and one search-and-listing role as the first changes | exception, with owner-time measures (12 section 11), reviewed after the first product cycle | - | A1, #46 | **answered 2026-12-24** for design work: nine active roles. The written exception with its reason is not supplied |
| Q-27 | Memory findings K-F1 to K-F3: when? | fix before Phase C; accept the risk; fix before approval | fix before Phase C, under #69 | - | C | **settled 2026-12-25 (D9):** before the build. The classification list (K-F2) is approved; the constitution text (K-F1) needs the final yes |
| Q-28 | Approve the design by a list of file hashes? | hash list; one merged file | hash list | - | A5 | **answered 2026-12-24** for design work: the listed files at `a98433b`. No signature |
| Q-29 | Redact the Drive folder ID and shared chat link in two older files? | redact; leave | redact, and turn the shared link off | - | - | **open** |
| Q-30 | Finish one product on today's pipeline before the new roles go live? | yes; no; start with six or seven roles | yes: approve the design, run one baseline product, then compare | - | C | **open** |
| Q-31 | Shorten the 25 steps? | keep; about 17; decide later | decide after the baseline product, with measured time (11 section 1.2) | - | C | **answered 2026-12-24** for design work: keep the steps in 11. May be reviewed after the baseline product |
| Q-32 | One action table for both services, in place of two copies? | one table; two copies with a test that compares them | one table | - | C2 | **answered 2026-12-24:** one shared table |
| Q-33 | Put the corrections AH-075 to AH-081 into the approved files? | one new version before Phase C; leave them in 21 to 23 | one new version, then sign the new hashes | - | C | **answered 2026-12-24:** one new version. Written as 0.6, corrected again as 0.7; new hashes wait for approval |

Q-20 rests on probes recorded on `claude/project-thread-kwrisi` @ `e11ff9b`; not re-run here.

**Other recorded selections:** OD-04 retire the Organic Reach Head proposal; OD-06 Drive clean-up and audit. The worksheet's "PR #2" is an internal label, not the GitHub pull request of that number; its scope is on hold pending the Drive audit.

**QA report §8 decisions** map to Q-04, Q-05, Q-07, Q-06, Q-12, Q-14, AH-035 and Q-16.

## Owner decision register: still required

Status on 2026-12-25. A recommendation is not an approval. Chat answers settle design text only.

| ID | Decision | Recommendation | If missing |
|---|---|---|---|
| D1 (Q-18, D22) | two human reviewers: one for the design and teaching content (#45), one for the code (#69 fixes and #35). Name, role and independence of each | people who wrote none of it; the second must read code | without the first, #45 stays blocked, and all after it. Without the second, #69 and #35 are not accepted |
| D2 (Q-03, Q-28) | signature on the exact hash list, naming each `P-`, `S-` and `G-` item | after D1 passes | nothing may be built |
| D6 (Q-15) | UFLI edition and date. The owner has no copy of the manual | the owner plans a website connector to fetch the source; not built. Until then: attach the official file, or read the edition from a manual | curriculum QA cannot pass a product |
| D7 | public key; then allow the #69 fixes onto the baseline. Owner, 2026-12-25: **later** | key first | every approval is refused after the merge |
| Drive, K-F2 | write approved 2026-12-25. The owner runs a small script, because the connector may not edit these files | run it before the verdict lock is live; the agent then checks, read only | seven records can no longer get a level |
| Q-26 | one line: why add roles with no proof of a bottleneck | the owner's reason | exception not on record |
| Q-30 | run one product on today's pipeline first? | yes | no measure to compare with |
| Q-29 | redact a Drive folder ID and a shared link in two older files | redact; turn the link off | they stay public |
| OD-02, OD-08 | confirm two older worksheet answers are replaced | confirm | two answers on record |

| Level 3 | a separate yes to start building, after every row of [06](./06-integration-roadmap.md) Phase C is met | last | no code |
| #35 | accept its permission changes: new outside-service rights for five specialists | after the reviewer's report | #35 stays blocked |
| Branch protection | require the `integrity-gate` check on `feat/cos-baseline` | yes | a failed check does not stop a merge |
| Series roadmap | who holds the product-series roadmap? Today it is Product Innovation (AH-108) | the Director proposes, the Chief of Staff sets priority; confirm with D2 | one duty has no holder |
| Cost inputs | may a specialist see your cost figures for the business case? | give one `internal` summary figure; keep the rest restricted | the case marks cost as unknown |

**Settled on 2026-12-25, after version 1.6.**

| Item | Owner's answer |
|---|---|
| `G-10` | approved: "Build both". It ends the owner's own right to edit an issued verdict |
| K-F2 | list approved: 32 internal, 3 restricted. The eight records judged by title were then opened; no level changed. Not written to Drive |
| K-F1, A and B | one profit target and one total budget. Figures are only in the private draft |
| K-F1, C | no fixed number of owner hours; agents ask for as little as possible |
| K-F1, D | no helper in Phase 1. Agents leave helper cost out and never reject an idea because of it |
| K-F1, E | only the Chief of Staff assigns tasks unless the owner approves another role in writing. D3 was open at that time; approved later the same day, below |
| K-F1, F | US English and US standards for all buyers, stated in each listing |

**Settled on 2026-12-25, after version 1.7.** Given in chat. Not a signed `DEC` or `APR`, and not the #46 signature.

| Item | Owner's answer |
|---|---|
| D3 | **approved with limits.** The Director may assign work only to its six active specialists, only inside an initiative the owner approved, under the Chief of Staff. It may not create agents, change scope, assign QA or take an owner decision. Replaces the 2026-12-15 rule **from the day the signed 11-role build is live**. Until then only the Chief of Staff assigns |
| D21 | **approved.** Independent QA reads shared knowledge (`02`) without a citation, and records the Chief of Staff names when ordering the review. Amends D15 from the same day; until then D15 stays in force |
| K-F1 | **version 2 approved** (37 rules). Written to Drive layer `01` as `KB-000001` and a readable copy; read back and equal to the approved text. The ID register still offers `KB-000001`; the owner has a step to correct it |
| D22 Reviewers | two people, not one. Replaces D19. Neither is named yet |
| D23 Owner approval at stages 4 and 9 | **confirmed.** Not a change: [09](./09-target-specification.md) sections 5 and 7, [11](./11-workflow-operating-model.md) section 4 and [13](./13-decision-authority-matrix.md) section 4 already have both. Known gap for reviewer 1 (HR-05): [28](./28-agent-hierarchy-prd-v2.1-draft.md) names the approval at stage 9 only. It is corrected when 28 next changes; until then 09, 11 and 13 give the stage detail |

The files under review were renewed the same day, with the owner's yes. They now say: approved, not in force until the signed build is live. New hashes, review package 4. Package 3 is void; nobody had started on it.

Today's product skill still asks for helper hours. It is replaced in the 11-role build; not changed now.

**Evidence for the four main ones.** D1: "The Human QA is pending further development", 2026-12-25. D2: form empty. D3: "keep it proposed", then approved with limits, both 2026-12-25. D9: "Before the build", 2026-12-25; **never changed since**. So K-F1 and K-F2 must each be reviewed, approved and in place: K-F1 is, K-F2 is approved but not yet written. A general risk acceptance does not count.

**Settled for design text, to be confirmed by the one signature in D2:** D3, D21, D22, D4, D5, D8, D9, D11 to D20; Q-04 to Q-14, Q-16, Q-17, Q-19 to Q-25, Q-27, Q-31 to Q-34.

## Brief of 2026-12-24 (second)

Given in chat. Not a signed `DEC` or `APR`.

| Topic | Answer or effect |
|---|---|
| Where the pack is kept | owner chose: GitHub, redacted. Replaces worksheet OD-08 for these documents |
| PRD, ZIP and DOCX files | owner will attach them. Not yet received |
| Director and QA | no appointment, control, override or waiver. Read as replacing OD-02 "complete control"; **to confirm** |
| Q-02 | the 2026-12-15 Delegation and Authority Matrix has now been read: agents may not assign tasks. Superseded by D3, 2026-12-25, from the day the build is live |
| New choices | D5 control steps inside stages; D7 four unmerged code commits; D10 `APR-000001`. See the [decision pack](./decision-pack.md) |

## Files and answers of 2026-12-25

| Topic | Answer or effect |
|---|---|
| Source files | PRD v2.0, ZIP, QA report and customization note received and compared. ZIP and QA report match the recorded hashes; the note does not (AH-095) |
| Q-01 PRD | supplied: [27](../27-agent-hierarchy-prd-v2.md). It replaces the waiver for the hierarchy PRD. Status "Proposed"; not an approval |
| Q-18 Human QA | owner: "The Human QA is pending further development". **Replaces** the 2026-12-24 entry "done". #45 stays blocked; no signature before it |
| Q-34 | **answered:** Common Core ELA, 2010, Reading: Foundational Skills |
| D11 Approvals | owner chose the PRD: the owner approves initiatives, specifications and reserved actions, not each research or drafting task |
| D12 QA and Director | owner chose: no dotted line. The Director may only read verdicts |
| D13 Weak ideas | owner chose: hold. Stage 1 stops only for a hard reason |
| D14 Customization note | the received file is current |
| Fixes under #69 | owner chose: combine both fix branches here, review, fix, test. No merge to the baseline |
| D15 QA read scope | owner chose: two folders plus the records a review names. The folders are research (`08`) and deliverables (`09`). The contract listed performance (`06`) and deliverables (`09`), so it was changed; the index and constitution were added so a task can start. **In force until the build is live**; then D21 |
| D4 Commercial validation | owner chose: the Director recommends, the Chief of Staff decides. Replaces the worksheet answer |
| D5 Control steps | owner chose: keep them inside the stages |
| D8 Build order | owner chose: #69 fixes, pull request #35, then the hierarchy |
| D9 Memory gaps | owner chose: fix before the build. The agent drafts; Drive writes need a separate approval |
| D10 `APR-000001` | owner asked what it covers. Summary in the [decision pack](./decision-pack.md). Not changed |
| D3 Task assignment by the Director | asked again with exact limits. Owner: **keep it proposed**. Approved later the same day; see above |
| PRD | owner chose: a new 2.1 draft; 2.0 kept unchanged. [28](./28-agent-hierarchy-prd-v2.1-draft.md) |
| QA evidence and reports | owner chose: the Quality Assurance folder only |
| D16 Live host | owner chose: a live-host test is **required before go-live**. Design review and building may go on once their own gates pass. This is a decision, not a test result |
| D17 Version 0.5 | owner confirmed: "Approve v0.5 as is" meant Level 1 only |
| D18 Bar for #35 | owner chose: code and permission changes reviewed and accepted, then merged after the #69 fixes. Live services stay off and BLOCKED until tested separately. The hierarchy build does not wait for them |
| D19 Reviewer | **replaced by D22.** Owner first chose: the same human for #45, the #69 fixes and #35. Not named yet. An AI review does not count |
| D20 Reading rights | owner chose: need-to-know. The Director and specialists read the index, constitution, shared knowledge and their own work, plus records their task or handoff names. Design only; code later under #48. [25](./25-role-access-matrix.md) section 1 |

These answers settle the design text. They are **not** the #46 approval.

## Open questions that no decision settles

| Question | Status |
|---|---|
| Do live model hosts follow agent files and inject identity? | Unverified (#43) |
| Do open `TASK` or `HOF` records name old IDs? | Unverified (needs Drive read) |
| Recursive Drive audit complete? | Unverified here |
| Are the 2026-12-15 documents formally approved? | Unverified |
| Which statistics can the owner's Etsy account export? | Unverified |
| Who wrote the review findings behind the revision brief? | Not stated. Not counted as the #45 review |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version (`acd402d`) |
| 0.3 | 2026-12-24 | Q-22 to Q-29 added; Q-07, Q-08, Q-12, Q-13, Q-17 refined; outstanding decisions report |
| 0.4 | 2026-12-24 | review R1: Q-30 added; Q-02, Q-07, Q-15, Q-17, Q-18, Q-23, Q-26 updated |
| 0.5 | 2026-12-24 | review R2: Q-31 added; Q-18, Q-26 and Q-30 updated |
| 0.6 | 2026-12-24 | owner answers on closing Phase A recorded; Q-32 and Q-33 added |
| 0.7 | 2026-12-24 | Q-32 and Q-33 answered |
| 0.8 | 2026-12-24 | approval of the 0.7 plan recorded; G-9 named |
| 0.9 | 2026-12-24 | second brief recorded; Matrix read; pack decisions D1 to D10 |
| 1.0 | 2026-12-25 | supplied files; human QA deferred; Q-34 |
| 1.1 | 2026-12-25 | D11 to D14 and Q-34 answered; D15 added |
| 1.2 | 2026-12-25 | D4, D5, D8, D9 and D15 answered; D3 stays open |
| 1.3 | 2026-12-25 | decision register rebuilt; stale "open" marks on Q-20, Q-21 and Q-27 corrected; D16; D3 stays proposed |
| 1.4 | 2026-12-25 | D17 to D19; version 0.5 recorded at Level 1; D9 without a risk route; four owner actions added |
| 1.5 | 2026-12-25 | D20; two small owner items: series roadmap, cost inputs |
| 1.6 | 2026-12-25 | D21 PROPOSED, amends D15; hierarchy PRD shown as supplied |
| 1.7 | 2026-12-25 | G-10 and K-F2 approved; constitution conflicts settled |
| 1.8 | 2026-12-25 | D3, D21 and K-F1 approved; D22 two reviewers; D6 and D7 updated; K-F1 written to Drive |
| 1.9 | 2026-12-25 | files under review renewed for D3 and D21 |
| 1.10 | 2026-12-25 | D23 added. **Wrong:** it called the stage 4 approval a design change that waits for the owner and voids the package |
| 1.11 | 2026-12-25 | D23 corrected: the approval was already in the design. Nothing waits for the owner; package 4 stays valid |
