# Remediation of findings QA-01 to QA-10

**2026-12-25.** Ten findings of an AI consistency report on `design.pdf` and `decisions-and-status.pdf` (package 5, `f3ed172`). Corrections: commit `0772916`. This file is evidence, not a rule. It holds the remediation register, package inventory, disclosure register, consistency matrix and evidence index in one place. Open owner decisions stay in [decisions-and-status.md](./decisions-and-status.md) 2.1.

**The report itself was not supplied.** Its wording and severities are therefore unknown; the findings are taken from the owner's brief. **Nothing here is VERIFIED:** every check below was made by the author of the corrections.

## 1. Result

| Finding | Original severity | Status | Left to do |
|---|---|---|---|
| QA-01 Review package | not supplied | REMEDIATED | reviewer 1 checks the inventory |
| QA-02 Human review | not supplied | REMEDIATED | nothing. The owner later chose to be the only reviewer (D27), which drops independence |
| QA-03 Branch protection | not supplied | OWNER DECISION REQUIRED | the owner switches it on; four merge tests |
| QA-04 Owner-gated actions | not supplied | REMEDIATED | reviewer 1 (HR-16) |
| QA-05 K-F2 levels | not supplied | IN PROGRESS | the owner runs the script; then all 35 are checked |
| QA-06 Hashes | not supplied | REMEDIATED | reviewer 1 recomputes (HR-02) |
| QA-07 Disclosure | not supplied | OWNER DECISION REQUIRED | the chat link turned off; DR-03 to DR-06 |
| QA-08 Series roadmap | not supplied | OWNER DECISION REQUIRED | the owner decides |
| QA-09 The 25 steps | not supplied | OWNER DECISION REQUIRED | the owner accepts the review plan, or changes it |
| QA-10 UFLI edition | not supplied | OWNER DECISION REQUIRED | edition and date from a manual or the publisher (D6) |

Verified closed 0. Remediated, waiting for an independent check 4. In progress 1. Owner decision 5. Not addressed 0.

## 2. Register

| Finding | What is true today | Root cause | Correction | Test and result | Closes when |
|---|---|---|---|---|---|
| QA-01 | package 5 held 16 files. The report covered two of them | two PDFs were also handed over on their own, without the build plan, form and PRD | inventory in section 3; package 7 replaces packages 5 and 6 | each file named in the review form is in the package: pass | reviewer 1 confirms |
| QA-02 | D1 and D22 ask for two people. Design 8.3 let the CoS ask for "a second reviewer or a person", which read like the same thing | routine and independent review stood side by side with no names | four kinds kept apart (build plan 1); design 8.3; ties, pay and helper declared, and where the form is kept (review form); separate Level 3 entry (status 7) | same meaning in all four files, read by the author: pass | closed as a text correction; the two-person rule itself was later dropped (D27) |
| QA-03 | **a failed check does not stop a merge.** Protection off, no required check, no ruleset on both main branches | never switched on. One line said "before the first merge", another "not needed for the build" | both lines now agree; settings and four tests written down (status 4.3). Only the owner can switch it on | state read from GitHub. Failed-check and good-check merge: **not run** | the four tests are done and the owner has seen them |
| QA-04 | the name appeared twice because two rule files were printed side by side. Both files, and the code, also name the same action differently. Four approvals that the code knows were missing | the table copied the files instead of joining them | one list, OA-01 to OA-18 (design 12.2); code status (status 3.1); the build plan and form point to it | script: every gate, prohibition, code action and approval scope is in the list, with the scope the code uses: pass | reviewer 1 passes HR-16 |
| QA-05 | list approved: 32 internal, 3 restricted. **Not run.** 35 = 31 in the script and four product drafts that wait. The constitution, a 36th record, was created with a level | the Drive connection cannot edit these files; the owner must run it | exact numbers in status 2.1. No level was changed | Drive search: in the folder tree only the two constitution files changed since 2026-12-24 | the log is in, and all 35 are read back one by one |
| QA-06 | both files of 1.0 matched their list at `f3ed172`. No list was ever approved | - | the corrections changed both files, so the list was renewed by its own rule; the old one is marked void (status 6) | recomputed, single and combined: equal | reviewer 1 repeats it |
| QA-07 | no key, password or customer data found. Six points needed a decision; DR-01 is done, DR-02 half done | older files predate the redaction rule | section 4. DR-01 and DR-02 removed from the current files with the owner's yes. Nothing was published | section 4 | the owner decides each point |
| QA-08 | nobody holds the roadmap in the new design. Today it is the Product Innovation agent | the old role is split in three and this duty was left over | the three parts are named: proposing, priority, owner's approval (status 2.1). Still a proposal | read by the author | the owner decides; then the build plan, section 2.1, gets one name |
| QA-09 | decision D5 stands: keep the steps, review later. "After that product" pointed at a product made on today's pipeline, which cannot measure the 25 steps | unclear wording | review plan with evidence, measures, date and decider (status 2.3). **No step merged** | read by the author | the owner accepts the plan |
| QA-10 | no project record gives an edition or date. Online: one ISBN, two different years, no edition number | the owner has no copy; the UFLI site cannot be opened from here | recorded as open, with what was seen (D6). **Nothing invented** | web search, two runs | the copyright page or the publisher says it |

Files changed: `design.md` and `build-and-test-plan.md` (1.0 to 1.1; then 1.2 for the owner's answers), `decisions-and-status.md`, `review-form.md`, and this new file.

## 3. Package inventory

| Document | Role | State |
|---|---|---|
| `design.md` 1.3, `build-and-test-plan.md` 1.3 | under review, on the hash list | in the package |
| `review-form.md` | HR-01 to HR-23 | in the package, also as Word |
| `decisions-and-status.md` | state and open decisions | in the package |
| `27-agent-hierarchy-prd-v2.md` | owner's PRD 2.0, unchanged | in the package |
| this file | what was corrected since package 5 | in the package |
| DISC-02; from the archive: coverage table, delta register, 01, 04, source register | evidence the form asks for | in the package |
| the agent ZIP, the Word QA report (F-01 to F-11), the owner's note, the Word PRD | originals for HR-04 | separate private package, reviewer 1 only |
| the rest of the archive | history | on GitHub, not in the package |

| Missing | Effect |
|---|---|
| Transformation PRD; System Integrity PRD | never found in the repository or Drive. **Not reviewed.** No conclusion rests on them |
| the AI report behind these ten findings | severities unknown |
| a UFLI manual | D6 |

Obsolete: packages 1 to 6. Pointers only: `decision-pack.md`, `04-…`, `28-…`. Duplicates: none in the working set. Conflicts: section 5.

## 4. Disclosure register

Looked at on 2026-12-25: every tracked file; every version of every file on all 42 branches (1,651); 70 issues and pull requests, 85 comments; package 5.

| ID | Found | Risk | Proposed treatment | Checked |
|---|---|---|---|---|
| DR-01 | the ID of the main Drive folder, in one older document and in the history | low: only the owner's account has access | **done 2026-12-25:** removed from the file. The history keeps it | folder permissions read: owner only |
| DR-02 | a link to a shared AI chat, in one older release document | **medium:** a shared chat may open for anyone with the link | **removed from the file 2026-12-25. Still to do: the owner turns the link off;** the history keeps it | whether it still opens: UNVERIFIED |
| DR-03 | a personal e-mail address in the author data of some commits | low, privacy | use GitHub's private address from now on. The history keeps it | commit data read |
| DR-04 | prices and income figures in screens on one older interface branch | low: they look like samples | the owner confirms, or has the branch removed | real or sample: UNVERIFIED |
| DR-05 | open control gaps, in this set and in #69 | medium | make the repository private (recommended). The owner allowed this set in public (Q-17) | - |
| DR-06 | test result files on GitHub, kept 90 days | low: tests use made-up records | none proposed | not opened, download refused here: UNVERIFIED |
| DR-07 | business figures in the private originals | high if passed on | reviewer 1 only, sent by the owner. Never on GitHub | not in the repository |

Not found: private keys, tokens, real passwords, customer data, reviewer names, Drive links in issues or comments. The password-like strings are made-up test values.

## 5. Consistency matrix

| # | Check | Result | Basis |
|---|---|---|---|
| 1 | roles and reporting lines | no contradiction | script: 11 roles, 9 active, 2 planned, no loop, QA under the CoS; same names in all files |
| 2 | responsibilities and authority | one corrected | N-1 |
| 3 | owner approval boundaries | corrected | QA-04; Q-37 |
| 4 | QA independence | corrected | QA-02, N-1 |
| 5 | memory and information access | no contradiction found | design 10 read against build plan 4.4 |
| 6 | workflow and execution rights | corrected | script: same steps in both files; N-5 |
| 7 | dependencies and order | corrected | branch protection, status 2.1 and 4.1 |
| 8 | issue and pull request references | no contradiction left | script: every number exists; the current part of #40 to #49 now points to this version |
| 9 | versions and hashes | no contradiction | recomputed |
| 10 | status and completion claims | no false claim found | read by the author |
| - | against the owner's PRD 2.0 | differences only as listed in design 16 | read by the author |
| - | against the Transformation PRD | **BLOCKED** | never found |
| - | against the approved constitution | four corrected | N-1 to N-4 |

New inconsistencies found on the way:

| ID | Inconsistency | Handling |
|---|---|---|
| N-1 | design 4.2 let the owner "accept a named risk" after a failed check. Constitution rule 8 and design W-5 say nobody may waive one | corrected: such a `DEC` opens no gate |
| N-2 | constitution rule 6: each listing states US spelling and standards. The design did not ask for it | corrected: design 8.6 |
| N-3 | two different sets of labels for findings | settled: the constitution's set (Q-35, design 11) |
| N-4 | the owner writes the guides for adults; a stage has an agent write the adult script | settled: agent drafts, owner finishes (Q-36, design 8.6) |
| N-5 | "25 steps" meant two things: with stage 8 in the design, without it in the pipeline file | explained in both |
| N-6 | two approval lists in today's code differ by three actions | fixed on the working branch (P-6), `test_both_owner_approval_lists_agree_and_only_the_chief_of_staff_may_ask`. Not on the baseline |
| N-7 | strategy and material-risk approvals have no approval scope | settled: a dated owner `DEC` (Q-37) |
| N-8 | one rule stood twice in design 14.4 | removed |

## 6. Evidence index

| Evidence | Where |
|---|---|
| corrections, line by line | commit `0772916` against `f3ed172` |
| branch protection state | GitHub branch, rules and ruleset data, read 2026-12-25; repeated in status 4.3 |
| past merges without a check | pull requests 1, 2, 3, 4, 14, 23 and 24: no check result on their last commit |
| owner-gated actions | `governance/approval-workflow.yaml`, `governance/permission-contract.yaml`, `governance/agent-registry-policy.yaml`, `scripts/governance/enforcer.py`, `services/governance_service.py`, `schemas/approval.schema.json` |
| level script | private file, SHA-256 `db16e543d7557c0d96d943873578d41c704158f883febd7fe2e191c4c4405e77` |
| Drive state | read-only search and folder permissions, 2026-12-25 |
| issue texts | #40, #42, #44 to #48 and #69, updated 2026-12-25; the earlier text is kept in each |
| validator and document tests | 0 critical, 0 high, 0 medium; 157 passed. At that commit they tested the six earlier agents and the files. Tests of the new design: [implementation-qa.md](./implementation-qa.md) |

**Not done:** merge tests, the level run, any live-host test, any independent review, the full code test suite on this machine for these document changes (GitHub runs it on each push).

## 7. Ready?

| Question | Answer |
|---|---|
| For human review | done by the owner, not independent (D27). Where this file says reviewer 1 or 2, it is now the owner |
| For a merge | **no.** Rows 1 to 7 of status section 4 are not met |

**This remediation** (`0772916`) touched no hierarchy code, permission, rule file, Drive record or live service, and closed no issue. The hierarchy was built later the same day, on the working branch only: [decisions-and-status.md](./decisions-and-status.md), section 1.
