# 07 — Owner decisions and open questions

**Owner:** business owner.

**A recommendation is not an approval.** "Provisional" answers were accepted for drafting [09](./09-target-specification.md) and [10](./10-package-corrections.md); they are not hash-bound approval. Q-01 is settled: the owner waived the PRDs on 2026-12-24. Set: [01](./01-source-material-digestion.md) · [02](./02-existing-system-inventory.md) · [03](./03-current-vs-target-comparison.md) · [04](./04-consistency-and-conflict-register.md) · [05](./05-agent-and-component-migration-matrix.md) · [06](./06-integration-roadmap.md) · [08](./08-source-and-evidence-index.md)

"Prior" is a selection recorded in the Owner Decision Worksheet (Drive, 2026-12-24) by ID. It is not hash-bound and #46 is open, so it is treated as a recorded preference.

| ID | Question | Options | Recommendation | Prior | Blocks | Provisional (2026-12-24) |
|---|---|---|---|---|---|---|
| Q-01 | Where are the Hierarchy and Transformation PRDs? | supply; waive | supply | - | PRD conclusions, A3 | PRDs waived |
| Q-02 | Do the new roles supersede the 2026-12-15 organisation documents? | supersede; written exception; reduce roster | supersede explicitly | - | A1 | supersede explicitly |
| Q-03 | Approve 9 active and 2 planned roles, at which hash? | approve; amend; reject | approve after A2–A4 | OD-07 B (Development planned) | all | 9 active, 2 planned; hash still to approve |
| Q-04 | QA as agent or skill? | agent using the skill; skill only | agent using the skill | OD-01 B | B5, C3 | agent using the skill |
| Q-05 | Who commissions QA? | CoS only; Director by dotted line | CoS only | - (package says dotted line) | B1 | CoS only |
| Q-06 | What needs prior approval? | every action; initiative envelope plus Level 3 | envelope plus Level 3 | - | B2, C3 | initiative approval, specification approval after QA, and each owner-gated action |
| Q-07 | Approve the canonical stage map and reorder? | QA report map; keep current order | QA report map | CONF-STG8 (bypass stage 8) | B5 | **Chosen 2026-12-24:** commercial screen before research; overrides the "13 stages verbatim" note |
| Q-08 | Who accepts commercial validation? | CoS; Director | Director does, CoS accepts | OD-02, CONF-OD02 (Director owns) | B5 | Director validates, CoS accepts |
| Q-09 | May the CoS delegate past an unavailable Director? | logged fallback; no | logged fallback | - | B1 | logged fallback |
| Q-10 | Handoff routes | via Director; peer | via Director | - | B3 | via Director |
| Q-11 | Folder names | keep code names; rename to package | keep | - | A4 | keep code names |
| Q-12 | Layer `06` rights and `EXP`/`LL` types | scoped drafts; observations only | scoped drafts for Analyst only | OD-03 B | B4 | scoped drafts, Analyst only |
| Q-13 | Who approves knowledge promotion? | CoS; owner | keep CoS unless you want the queue | OD-03 B (CoS-only promotion); package and QA report add owner approval | B4 | CoS promotes |
| Q-14 | Learning Commons for two roles? | declare read-only; remove | declare read-only | - | B4 | read-only for two roles |
| Q-15 | UFLI reference version, deviation approver, IP and naming limits | - | fix version and date; owner approves deviations; no affiliation claim | - | B5 | owner approves deviations; no affiliation claim; **version and naming open** |
| Q-16 | Who builds in Phase 1? | owner; VA; both | state one | OD-07 (VA-only wording) conflicts with package (no external VA) | A2 | owner builds, no VA in Phase 1, as #44, #46 and the QA report state |
| Q-17 | Where do transformation documents live, given a public repository? | Drive only; repository; repository redacted | Drive for business detail | OD-08 B (Drive only) | A1 | repository, redacted, for this set |
| Q-18 | Who is the human independent reviewer? | name | required | - | A5, E2 | **open** |
| Q-19 | Accept Phase 1 loss: marketing, Teachers Pay Teachers, community drafts, structured data; how does sales data arrive? | keep holder; defer; retire | defer, recorded | OD-05 B, CONF-CH01 | A3 | deferred |
| Q-20 | Fix existing control gaps first (initiative start without approval, task completion without review)? | under #69 before hierarchy; together | before, under #69 | - | #69 | fix first, under #69 |
| Q-21 | PR #35 and `claude/sys-69-read-limits` before Phase C? | merge; rebase later; drop | decide before C1 | - | C | **open** |

Q-20 rests on probes recorded on `claude/project-thread-kwrisi` @ `e11ff9b`; not re-run here.

**Other recorded selections:** OD-04 retire the Organic Reach Head proposal; OD-06 Drive clean-up and audit. The worksheet's "PR #2" is an internal label, not the GitHub pull request of that number; its scope is on hold pending the Drive audit.

**QA report §8 decisions** map to Q-04, Q-05, Q-07, Q-06, Q-12, Q-14, AH-035 and Q-16.

## Open questions that no decision settles

| Question | Status |
|---|---|
| Do live model hosts follow agent files and inject identity? | Unverified (#43) |
| Do open `TASK` or `HOF` records name old IDs? | Unverified (needs Drive read) |
| Recursive Drive audit complete? | Unverified here |
| Are the 2026-12-15 documents formally approved? | Unverified |
