# 07 — Owner decisions and open questions

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.5 |
| Revision date | 2026-12-24 |
| Status | Draft. A recommendation is not an approval |
| Sources | Owner Decision Worksheet (Drive); QA report section 8; owner answers of 2026-12-24 |
| Depends on | [04](./04-consistency-and-conflict-register.md), [09](./09-target-specification.md) |
| Unresolved | listed in the outstanding decisions report below |

Index: [00](./00-master-index.md).

"Provisional" answers for Q-02 to Q-20 were accepted for drafting. Q-22 to Q-31 are new; where the set needs an answer it uses the recommendation, which you have not accepted item by item. They are not hash-bound approval. Q-01 is a waiver, not proof of compatibility.

"Prior" is a selection recorded in the Owner Decision Worksheet (Drive, 2026-12-24) by ID. It is not hash-bound and #46 is open, so it is treated as a recorded preference.

| ID | Question | Options | Recommendation | Prior | Blocks | Provisional (2026-12-24) |
|---|---|---|---|---|---|---|
| Q-01 | Where are the Hierarchy and Transformation PRDs? | supply; waive | supply | - | PRD conclusions, A3 | PRDs waived 2026-12-24. The revision brief names them again; a second search found neither them nor a System Integrity PRD |
| Q-02 | Do the new roles supersede the 2026-12-15 organisation documents? | supersede; written exception; reduce roster | read the Delegation and Authority Matrix first, then supersede explicitly | - | A1 | supersede explicitly; **the Matrix has not been read for this set** |
| Q-03 | Approve 9 active and 2 planned roles, at which hash? | approve; amend; reject | approve after A2–A4 | OD-07 B (Development planned) | all | 9 active, 2 planned; hash still to approve |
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
| Q-15 | UFLI reference version, deviation approver, IP and naming limits | - | fix version and date; owner approves deviations; no affiliation claim | - | B5 | owner approves deviations; no affiliation claim; **edition, date and naming open**. The customization document keeps the name out of titles and tags; the recommendation is stricter: out of the whole product and listing |
| Q-16 | Who builds in Phase 1? | owner; VA; both | state one | OD-07 (VA-only wording) conflicts with package (no external VA) | A2 | owner builds, no VA in Phase 1, as #44, #46 and the QA report state |
| Q-17 | Where do transformation documents live, given a public repository? | Drive only; repository; repository redacted | make the repository private; otherwise Drive for control gaps and business detail | OD-08 B (Drive only) | A1 | repository, redacted, for this set. Differs from OD-08; needs a decision record |
| Q-18 | Who is the human independent reviewer? | name | required | - | A5, E2 | **partly open.** Owner's route, 2026-12-24: AI review by Gemini (done twice, both fail), then the owner's own test ([20](./20-owner-test-guide.md)). Both shaped the package, so neither is independent under #45. An outside person, or a written exception, is still needed |
| Q-19 | Accept Phase 1 loss: marketing, Teachers Pay Teachers, community drafts, structured data; how does sales data arrive? | keep holder; defer; retire | defer, recorded | OD-05 B, CONF-CH01 | A3 | deferred |
| Q-20 | Fix existing control gaps first (initiative start without approval, task completion without review)? | under #69 before hierarchy; together | before, under #69 | - | #69 | fix first, under #69 |
| Q-21 | PR #35 and `claude/sys-69-read-limits` before Phase C? | merge; rebase later; drop | decide before C1 | - | C | **open** |
| Q-22 | Who may stop an idea at screening? | Director; CoS; owner | Director advances or holds; CoS confirms a stop | - | B5 | **open**; drafted as recommended |
| Q-23 | Add four QA review types, a release check (8b-R) and claims QA on every listing? | all; final-file only; none | all | - | B5 | **open**; drafted as recommended |
| Q-24 | Store `EXP` as a performance review and `LL` as an observation? | map to existing records; new record types | map | OD-03 B (scoped drafts) | B4 | **open**; drafted as recommended. Would replace the earlier Q-12 answer |
| Q-25 | Review date for capabilities that are not active? | a date; the Phase 1 release decision | Phase 1 release decision | - | A3 | **open**; drafted as recommended |
| Q-26 | Written exception for adding roles without evidence of a recurring bottleneck? | exception; supply evidence; six or seven active roles, with Independent QA and one search-and-listing role as the first changes | exception, with owner-time measures (12 section 11), reviewed after the first product cycle | - | A1, #46 | **open** |
| Q-27 | Memory findings K-F1 to K-F3: when? | fix before Phase C; accept the risk; fix before approval | fix before Phase C, under #69 | - | C | **open** |
| Q-28 | Approve the design by a list of file hashes? | hash list; one merged file | hash list | - | A5 | **open**; drafted as recommended |
| Q-29 | Redact the Drive folder ID and shared chat link in two older files? | redact; leave | redact, and turn the shared link off | - | - | **open** |
| Q-30 | Finish one product on today's pipeline before the new roles go live? | yes; no; start with six or seven roles | yes: approve the design, run one baseline product, then compare | - | C | **open** |
| Q-31 | Shorten the 25 steps? | keep; about 17; decide later | decide after the baseline product, with measured time (11 section 1.2) | - | C | **open** |

Q-20 rests on probes recorded on `claude/project-thread-kwrisi` @ `e11ff9b`; not re-run here.

**Other recorded selections:** OD-04 retire the Organic Reach Head proposal; OD-06 Drive clean-up and audit. The worksheet's "PR #2" is an internal label, not the GitHub pull request of that number; its scope is on hold pending the Drive audit.

**QA report §8 decisions** map to Q-04, Q-05, Q-07, Q-06, Q-12, Q-14, AH-035 and Q-16.

## Outstanding owner decisions report

Every answer above still needs signed approval through #46. The table orders what to decide.

### Blocks the close of Phase A

| Decision | Recommendation | If not decided |
|---|---|---|
| Q-18 Outside reviewer | someone who wrote neither the package, the QA report nor this set; or a written exception with a reason and a date before new agents go live | Phase A cannot close |
| Q-15 UFLI edition and naming | fix edition and date from your own copy; internal use only; name never in products or listings | reviewer can give only a conditional result on UFLI |
| Q-26 New-role exception | written exception, reviewed after one product cycle | conflicts with the 2026-12-15 documents stay open |
| Q-02 Older organisation documents | read the Matrix, then supersede by a dated decision | two rule sets in force |
| Q-28 then Q-03 Approve the roster and hash list | after the reviewer passes | nothing may be built |

### Blocks Phase C

| Decision | Recommendation |
|---|---|
| Q-21 PR #35 and `claude/sys-69-read-limits` | merge both first; they change the same files |
| Q-20 Existing control gaps | fix first, under #69 |
| Q-27 Memory findings | close before new roles go live |
| Q-30 Baseline product | one product on today's pipeline first; it gives the missing evidence on bottlenecks and owner time |
| Q-31 Number of steps | decide with the baseline result |
| `P-1` to `P-8`, `S-1` to `S-8`, `G-1` to `G-8` in 09 | approve each by name |

### Answer new questions, confirm provisional answers

| Topic | Decisions |
|---|---|
| Flow | Q-07, Q-08, Q-22, Q-23 |
| Authority | Q-04, Q-05, Q-06, Q-09, Q-10, Q-13 |
| Access and records | Q-11, Q-12, Q-14, Q-24 |
| Scope and people | Q-16, Q-19, Q-25 |
| Publication | Q-17, Q-29 |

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
