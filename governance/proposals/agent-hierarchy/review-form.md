# Human review form (#45, #69, #35)

**State: BLOCKED. No independent reviewer is named.** Two are needed: reviewer 1 for HR-01 to HR-20 (design and teaching content), reviewer 2 for HR-21 to HR-23 (code). No entry may be filled in by an AI or by an author. AI checks and the owner's own reading do not count.

| Reviewer record | Reviewer 1 | Reviewer 2 |
|---|---|---|
| Name and role (not on GitHub: role only) | | |
| Statement: "I wrote none of the reviewed files or code" | | |
| Ties to the owner or the project: family, work, money. "None" if none | | |
| Statement: "My pay, if any, does not depend on the verdict" | | |
| Helper used, and for what | | |
| Commit reviewed | | |
| Combined SHA-256 recomputed | | |
| Date | | |
| Verdict: PASS, CONDITIONAL PASS or FAIL | | |

Reviewer 1 and reviewer 2 are two different people. A tie does not exclude a reviewer by itself: the owner writes down why it is acceptable, and the reviewer still decides alone. The filled form is kept in Drive. GitHub gets the role, date, hash and result only.

Each criterion gets PASS, FAIL or BLOCKED, and the evidence seen: file, line or record. One FAIL on authority, permissions, QA independence or release control means no overall PASS.

"D" is [design.md](./design.md), "B" is [build-and-test-plan.md](./build-and-test-plan.md), "S" is [decisions-and-status.md](./decisions-and-status.md). The number is the section.

| ID | Criterion | Passes when | Look at | Result | Evidence, defect |
|---|---|---|---|---|---|
| HR-01 | Independence | the reviewer wrote none of the reviewed files and is a person, not an AI | statement by the reviewer | BLOCKED | |
| HR-02 | Hashes | every hash in the list is recomputed and equal | S 6 | BLOCKED | |
| HR-03 | Discovery and coverage | a sample of F1 to F21 and K-F1 to K-F3 is right against the source; none was dropped. A sample of the coverage table is right: the old rule is found at the new place, with the same meaning | [delta register](./archive/delta-register.md); [DISC-02](../../../docs/architecture/disc-02-knowledge-corpus-inventory.md); [coverage table](./archive/COVERAGE.md) | BLOCKED | |
| HR-04 | Package and QA report | F-01 to F-11 are each mapped and still true | [archive/01](./archive/01-source-material-digestion.md), [archive/04](./archive/04-consistency-and-conflict-register.md); the originals | BLOCKED | |
| HR-05 | PRD | `design.md` changes the owner's PRD 2.0 only where its change list says so; every other PRD statement is found in D or B | [PRD 2.0](./27-agent-hierarchy-prd-v2.md); D 16 | BLOCKED | |
| HR-06 | Roles | nine active, two planned; no Transformation Agent; same in both signed files | D 2; B 2 | BLOCKED | |
| HR-07 | Reporting | one line per role; no loop; QA reports to the Chief of Staff only | D 2 | BLOCKED | |
| HR-08 | Director | the limits of D3 are complete and nothing elsewhere in D or B goes past them; the box at the top of D says that nothing is in force until the signed build is live | D top, 3.1, 4.1; B 4.4 | BLOCKED | |
| HR-09 | RACI | one accountable role per row; none gives a planned role work | D 5 | BLOCKED | |
| HR-10 | Migration map | every old ID has one end state; history stays readable | B 2 | BLOCKED | |
| HR-11 | Stages | one order and one set of labels; 8 inactive, 8b and 8c mandatory | D 6; B 4.5 | BLOCKED | |
| HR-12 | File check | 5c inspects the exported files; a changed file loses its pass | D 6.2, 8.7 | BLOCKED | |
| HR-13 | QA rights | evidence, verdict and approval are apart; verdicts locked; QA writes only in its folder | D 8.3, 8.4, 10.2 | BLOCKED | |
| HR-14 | UFLI | every deviation field is there; no endorsement is implied | D 8.5, 12.1 | BLOCKED | |
| HR-15 | Access | each right is needed; nothing wider was given to get round K-F1 to K-F3 | D 10 | BLOCKED | |
| HR-16 | Owner decisions | reserved items stay with the owner; nothing unapproved is shown as approved; the list of owner-gated actions covers every gate in the two rule files | D 12, 12.2; S 2, 3.1 | BLOCKED | |
| HR-17 | Tests | every refusal has a test; untried ones say so | B 6; S 3 | BLOCKED | |
| HR-18 | Rollback | the limit on real records is stated; the synthetic set is complete | B 6.4, 8 | BLOCKED | |
| HR-19 | Limits | no claim about live behaviour or the full Drive without evidence | B 6.7; S 3 | BLOCKED | |
| HR-20 | Scope | no repeat of #15 to #22, #25 to #32, #36 to #39; no hierarchy code on any branch | D 15; S 1, 3 | BLOCKED | |
| HR-21 | #69 controls | each class 1 row is on the baseline and its tests pass there; every skipped test has a written answer | S 4.1 | BLOCKED | |
| HR-22 | Verdict lock | SIM-F39a to h give the required result | B 6.3 | BLOCKED | |
| HR-23 | Pull request #35 | code, permission changes and limits read; accepted or rejected | S 4.2 | BLOCKED | |

HR-21 to HR-23 do not hold up the design verdict in #45. They hold up the start of building.

If a signed file changes after the review, its hash changes and the review of it no longer counts. Older AI checks are in [archive/qa-checklist.md](./archive/qa-checklist.md); they are history, not evidence.
