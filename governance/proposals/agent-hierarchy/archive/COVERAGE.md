# Coverage table

Shows where each part of the 34 old files went. "D" is [design.md](../design.md), "B" is [build-and-test-plan.md](../build-and-test-plan.md), "S" is [decisions-and-status.md](../decisions-and-status.md). The number is the section. Made and checked by the author, not by an independent person. A reviewer samples it (HR-03).

## 1. Old section to new section

| Old file | Section | Now |
|---|---|---|
| 05 | 1 agents, 2 end states; 1.1 duties; 1.2 and 7.4 workflow IDs; 2, 3 skills and workflows | B 2 |
| 05 | 4 permissions; 5 documentation and code | B 4 |
| 05 | 6 risk check | the controls: B 2, 4, 7; D 9, 10. The table itself stays here |
| 05 | 7 states, 7.1 drain; 7.2 rollback; 7.3 owners | B 7; B 8; B 5 |
| 06 | Phase A, B | done or dropped; S 1 |
| 06 | Phase C prerequisites; steps C1 to C6 | B 1, state in S 4; B 5 |
| 06 | Phase D tests T-01 to T-23; Phase E release | B 6.2; B 9 |
| 09 | 1, 2, 3 hierarchy, IDs, roles | D 2; B 2 |
| 09 | 4, 4.1 delegation, D3 | D 3, 4.1 |
| 09 | 5 stage map; 6 records | D 6; D 9 |
| 09 | 6.0 evidence, verdict, approval; 6.1.1 deviations; 6.1.2 language | D 8.4; D 8.5; D 8.6 |
| 09 | 6.1 `S-`, 6.2 `P-`, 6.3 `G-`, 6.4 places in the code | B 4.3, 4.4 |
| 09 | 7 approvals; 7.1 UFLI name | D 12; D 12.1 |
| 09 | 8, 9 skills, capabilities; 10 transfers; 11 scope | D 13; B 2.1; D 15 |
| 09 | 12 differences from an older draft | dropped, history |
| 10 | PC-01 to PC-25 | B 3; file and line list stays here |
| 11 | 1 catalogue; 1.1 runner limits; 1.2 shorter? | D 7; B 4.6; S 2.1 (Q-31) |
| 11 | 2 common rules; 3 screening and validation | D 6.1, 7; D 6.4, 6.5, 7 |
| 11 | 4 stage contracts, 25 tables; 4.1 context and instructions | D 6.2, 6.3, 7 |
| 11 | 5 QA checks, severity, checklists, file proof | D 8 |
| 11 | 6 checks that must hold | D 6.1; B 6.2 |
| 12 | Part A: data, checks, metrics, trends, cause, reports, grades | D 14.1 to 14.3 |
| 12 | Part B: principles, measures, owner time | D 14.4 |
| 13 | 1, 2 authority; 3 Director; 4 RACI; 5 absence, conflict | D 2, 4; D 4.1; D 5; D 4.2 |
| 13 | 6 conflicts with other sources | settled: S 2.2 (D3) |
| 14 | 1, 2, 3, 5 knowledge route and labels; 4 context transfer | D 11; D 3.2 |
| 14 | 6 read and write; 7 versions; 8 memory programme; 9 classes | D 10; D 9, 11; S 4; D 11 |
| 15 | 1 rules; 2 scenarios; 3, 3.1 migration tests; 4 thresholds; 6 coverage | B 6.1; B 6.3; B 6.4; B 9; B 6.2 |
| 15 | 5 known failures today | S 3, 4.1 |
| 21 | 1 to 5 registry, actions, skills, routes, access | B 4.1, 4.2, 4.4; D 10 |
| 22 | 1, 2 pipeline files and stage graph; 3 gates; 4 schemas; 5 UFLI; 6 pause and resume | B 4.5; B 4.4; B 4.3; D 12.1; B 4.6 |
| 22 | 7 manual in Phase 1; 8 code drift | D 14.1, B 4.6; S 3 |
| 23 | 1 what was tried; 2 change list; 3 existing tests; 4 tests per item | S 3; B 4.4, 5; B 5; B 6.3, 6.5 |
| 23 | 5 findings; 6 drain; 7 order; 8 before Phase C | stays here; B 7; B 5; S 4 |
| 25 | 1 read and write; 1.3 named records; 1.4 reasons; 2 context; 2.1 QA writing | D 10 |
| 25 | 1.5 before and after; 1.6 today's code; 3 restrictions; 5 tests | stays here; S 3; S 4; B 6.3 |
| 26 | 1 levels; 2, 3 tests; 4 live host | B 6.1; B 6.6; B 6.7 |
| 28 | PRD 2.1 draft: list of changes against 2.0 | D 16 |
| 28 | its 14 sections | D and B; the owner's PRD 2.0 stays whole, [27](../27-agent-hierarchy-prd-v2.md) |
| 00 | start page | S, top |
| 07, 17, 24, decision pack | decisions; levels, gates and hash list; issues, #69 and #35; approval form | S 2; S 1, 4, 6; S 1, 4; S 7. Evidence stays here |
| qa-checklist | human form HR-01 to HR-23 | [review-form.md](../review-form.md); AI entries stay here |
| 01, 02, 03, 04, 08, 16, 18, 19, 20, delta register, consolidated report, source register, `target-hierarchy-spec.md` | evidence and history | stay here |

## 2. Where the old files disagreed

The owner settled each one on 2026-12-25.

| # | Point | Old texts | Now |
|---|---|---|---|
| 1 | owner's yes to a mention of UFLI | 11 and 15: before 8b, or QA-5 fails. 22: with the stage 9 approval | stage 9. QA-5 checks fact, note and place, and lists the mention (D 12.1). SIM-F32 changed to match (D24) |
| 2 | who reads the web and Etsy | 11: only the steps that need it. 21: web for all six specialists. 12: the Analyst needs public listing pages | only the steps that need it; the Analyst only our own listings; any other role through the CoS (D 6.3, B 4.2; D25) |
| 3 | who receives the performance review | 11: Director, who passes it on. 12: Director and CoS together | Director, then CoS |
| 4 | who returns a failed blueprint to 3A | 11: Director. 22: CoS | Director; the CoS as logged fallback |
| 5 | failed 8b-R | 11: the stage that failed. 22: 8b-P | code returns to 8b-P; the Director sends the faulty part to the stage that failed |
| 6 | keyword ledger before the business case | 09: may be read. 11: optional at 1, an input at 2b | as 11 |
| 7 | handoff from a specialist to the CoS | P-3 in 09 leaves it out. 09 section 4, 21 and 23 allow it | allowed |
| 8 | when old roles are deprecated | 05: M4. 15: M5 | M4; M5 is the drain check |
| 9 | the answer on Q-30 as a condition to build | 06: yes. 24: not listed | yes |
| 10 | evidence records by Instructional Intelligence and the Product Architect | 14 and 25 section 1.2: yes. 25 section 2 leaves it out | yes, in their own field |

Points 3 to 10 are D26.

## 3. Left out on purpose

- Status marks beside single rules ("D3, not in force yet", "PROPOSED", "tried"). One box at the top of `design.md` and S 3 replace them.
- `AH-` finding numbers and change tables of the old files.
- Repeats of one rule in several files.
- Statements about a past day: trial counts, older versions, which draft replaced which.

## 4. How it was checked

| Check | Result |
|---|---|
| rule numbers `S-`, `P-`, `G-`, `N`, `Q`, `W-`, `WF-`, `QA-`, `PC-`, `T-`, `SIM-`, `MIG-`, `L-`, M, C, by script | every one has a home |
| tables, by script: RACI 31 rows, read 13, write 13, scenarios 60, owner actions, deviation fields | equal, except the status marks and SIM-F32 |
| 19 Director actions | read side by side; equal in meaning |
| 25 stage contracts, field by field | compared by script; every word not found again was read by hand; two small rules added, counted below |
| 358 sentences with "must", "only", "never", "may not", "refuse" and similar | matched by script; the weak matches read by hand; 10 missing or thin rules added |
| the web, UFLI and small points | section 2 |

These are the author's checks, not independent QA.
