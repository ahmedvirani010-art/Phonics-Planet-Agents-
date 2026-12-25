# 13 — Decision authority matrix

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.9 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED |
| Sources | `governance/approval-workflow.yaml`, `governance/permission-contract.yaml`, `core/write_policy.py`, `core/agent_integrity.py` at `0bd0561`; package `RESPONSIBILITIES.md` files; owner choices in [07](./07-owner-decisions-and-open-questions.md) |
| Depends on | [09](./09-target-specification.md), [11](./11-workflow-operating-model.md) |
| Unresolved | Q-03 (signature), Q-26. Q-22 is settled for design text; the signature in D2 confirms it ([07](./07-owner-decisions-and-open-questions.md)) |

Index: [00](./00-master-index.md). If this file and the governance files differ on an owner-gated action, the governance files win.

## 1. Kinds of authority

| Kind | Meaning |
|---|---|
| Recommend | proposes; the proposal binds no one |
| Execute | does the work or writes the record |
| Approve | makes it effective |
| Verify | checks work it did not write |
| Escalate | must raise it, and to whom |

## 2. Authority by role

| Role | Recommend | Execute | Approve | Verify | Escalate to |
|---|---|---|---|---|---|
| Owner | - | builds files; performs live actions | everything reserved; may overrule any role | anything | - |
| Chief of Staff | strategy, priority, owner packets | `INIT`, `DEC`, briefings, knowledge custody, QA commissioning | commercial decision, screening stop, deliverable acceptance, validated knowledge | completeness (8c), approval validity (10) | owner |
| Product Director | commercial outcome, scope or schedule change, initiative suspension | product `TASK` (**D3, not in force yet**), sequencing, routing, release package | screening advance or hold; acceptance of a handoff addressed to it | handoff completeness | CoS |
| Opportunity Intelligence | advance, hold, stop; price corridor evidence | screening and commercial case | nothing | sources of its own figures | Director |
| Customer Intelligence | research conclusions | customer brief, `EVD` | nothing | evidence quality and duplicates | Director |
| Instructional Intelligence | instructional approach, deviations | blueprint | nothing | its originality check | Director |
| Product Architect | structure, bundle, price corridor draft | `SPEC`, manifest | nothing | rights list, file list | Director |
| SEO-AEO-Listing | keywords, copy, tests | `LIST`, `AEO`, ledger | nothing | claim sources | Director |
| Performance Analyst | improvements, experiments | export `EVD`, performance review, `OBS` | nothing | export quality | Director |
| Independent QA | corrections | own evidence, reports and verdicts, in the QA folder only | nothing. A verdict is a finding, not an approval | QA-1 to QA-6 | CoS |
| Development (planned) | nothing | nothing | nothing | nothing | - |
| Content Distribution (planned) | nothing | nothing | nothing | nothing | - |

## 3. Product Director decision rights

| Action | May the Director? | Condition or route |
|---|---|---|
| Assign tasks | **yes, by D3; not in force yet** | its six active direct reports only; inside an initiative the owner approved; under CoS authority; existing approval controls stay (P-1, [09](./09-target-specification.md) section 4.1) |
| Change task sequencing | **Yes** | no gate skipped, no dependency broken |
| Request additional research | **Yes** | inside scope and expiry; read-only sources |
| Return deliverables for rework | **Yes, by the handoff** | sets the `HOF` to `needs_revision` with named defects; W-1. The deliverable's own status is not the Director's to change |
| Reject incomplete deliverables | **Yes, by the handoff** | sets the `HOF` to `rejected`; missing required fields only. Educational correctness is QA's call |
| Pause a task | **Yes** | reason logged; CoS informed |
| Suspend an initiative | **No, recommends** | CoS decides; owner if owner-approved scope ends |
| Change approved specifications | **No** | new `SPEC` version, QA again, owner approval again |
| Change commercial assumptions | **No, recommends** | Opportunity Intelligence issues a new version; CoS decides; owner for price, spend or approved cost inputs |
| Change scope or deliverables | **No, recommends** | CoS inside the initiative; owner if the approval no longer covers it |
| Commission independent QA | **No** | asks the CoS |
| Create an agent, or change a role, right or reporting line | **No** | owner only |
| Override a CoS decision | **No** | escalates through the CoS to the owner |
| Change QA verdicts | **No** | nobody may, once issued (G-10); a dispute goes to the CoS for a new review |
| Choose or replace the QA reviewer | **No** | CoS |
| Approve owner-reserved decisions | **No** | owner only |
| Promote knowledge | **No** | CoS or owner |
| Set a deliverable to accepted or rejected | **No** | CoS or owner. Code already refuses another agent (probe, [08](./08-source-and-evidence-index.md)) |
| Write a `DEC` | **No** | code reserves the Decision Ledger from non-orchestrators (fact, AH-045); the Director recommends in a `HOF` |

| Level | What it covers | Who |
|---|---|---|
| Operational discretion | order, assignment, rework, research inside scope. Assignment, and any rework or research that needs a `TASK`: **D3, not in force yet** | Director |
| Strategic authority | priority, commercial outcome, scope inside the initiative, QA commissioning | CoS |
| Owner-reserved | the list in [09](./09-target-specification.md) section 7 | Owner |

A change is **material** if it alters approved content, scope, price, cost inputs, learning claims or the file list. Material changes never stay at Director level.

## 4. RACI

R does the work. A answers for it, one per row. C is asked. I is told. Sp is the specialist named in the last column.

| Activity | Owner | CoS | PD | Sp | QA | Specialist |
|---|---|---|---|---|---|---|
| Strategy and reserved policy | A | R | C | I | I | all |
| Initiative approval | A | R | C | I | - | all |
| Task assignment to specialists (**D3, not in force yet**) | - | I | A/R | I | - | all active |
| 1 Screening | - | I | A | R | - | Opportunity |
| 1 gate, advance or hold | - | I | A/R | C | - | Opportunity |
| 1 stop | I | A/R | C | C | - | Opportunity |
| 2 Customer evidence | - | I | A | R | - | Customer |
| 2b Commercial case | - | I | A | R | - | Opportunity |
| 2 gate | C | A/R | C | C | - | Opportunity |
| 3A Instructional design | - | I | A | R | - | Instructional |
| 3B Product architecture | - | I | A | R | - | Architect |
| 4 QA-1 to QA-3 | I | A | I | C | R | authors |
| 4 gate | C | A/R | C | I | I | Architect |
| 4 approval | A/R | C | I | I | I | Architect |
| UFLI deviation decision | A | R | I | C | C | Instructional |
| 5 Listing and AEO drafts | - | I | A | R | - | SEO-AEO-Listing |
| 5b Build | A/R | I | C | C | - | Architect |
| 5b-M File manifest | C | I | A | R | - | Architect |
| 5c QA-4 | I | A | I | C | R | Architect |
| 5d Listing finalisation | - | I | A | R | - | SEO-AEO-Listing |
| 8b QA-5 | I | A | I | C | R | SEO-AEO-Listing |
| 8b-P Release package | - | I | A/R | C | - | all |
| 8b-R QA-6 | I | A | C | I | R | all |
| 8c Acceptance | I | A/R | C | I | C | - |
| 9 Owner approval | A/R | C | I | - | I | - |
| 10 Implementation | R, live action | A/R | I | - | - | - |
| 11 Performance review | C, export | I | A | R | - | Analyst |
| 11 gate | I | A/R | C | C | - | Analyst |
| Knowledge, validated | I | A/R | C | C | C | observer |
| Knowledge, authoritative | A/R | C | - | - | C | - |
| Agent, permission or architecture change | A | R | C | - | C | - |

**Fact:** code on the baseline also lets the owner write a QA verdict and rewrite an issued one. The design stops the rewriting for everyone (G-10, AH-096; built on the branch under #69). If the owner disagrees with a fail, the owner orders a new review or accepts a named risk in a `DEC`; the verdict itself stays as issued.

**D3 applies to the whole table.** Where PD has A for a specialist's stage, it answers for the stage result. It may assign that work once D3 is in force; until then the CoS assigns.

For QA rows, A means the CoS answers for the review taking place. The verdict belongs to Independent QA. Planned roles have no entry in any row.

## 5. Absence and conflict

| Case | Rule |
|---|---|
| Director unavailable | CoS delegates directly and logs why (P-8). The CoS does not then accept its own shaped content alone; the owner does |
| CoS unavailable | no commissioning, no gate; work waits. No one inherits the role |
| Independent QA unavailable | the gate stays shut |
| Owner unavailable | reserved items wait; approvals do not lapse into consent |
| CoS wrote or materially shaped the content | owner accepts at 8c |
| Two roles claim one record | Director names the writer from the record map; CoS decides a dispute |

## 6. Conflicts with other sources

| Source | Conflict | State |
|---|---|---|
| Drive Organisation Structure and Delegation and Authority Matrix, 2026-12-15 | they reserve task assignment to the CoS | **settled by the owner, 2026-12-25:** D3 replaces that rule from the day the signed build is live. Until then the rule holds. Q-02, AH-037 |
| Package | Director commissions QA by a dotted line and has "complete control" | corrected in [10](./10-package-corrections.md), Q-05 |
| Version 0.2 of 09 | gave the Director a commercial `DEC` | withdrawn, AH-045 |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.4 | 2026-12-24 | review R1: rows follow the one-actor stages |
| 0.5 | 2026-12-24 | review R2: Director returns work by the handoff, not by deliverable status |
| 0.6 | 2026-12-25 | D3 limits marked PROPOSED; two Director refusals written out; QA evidence and reports; verdict lock |
| 0.7 | 2026-12-25 | D3 note for the RACI table; G-10 owner |
| 0.8 | 2026-12-25 | D3 marked in the level table |
| 0.9 | 2026-12-25 | D3 approved, not in force yet; the 2026-12-15 rule settled; G-10 state |
