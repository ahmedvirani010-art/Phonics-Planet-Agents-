# 25 — Role access and context matrix

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.7 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED. For issue #48 |
| Sources | [09](./09-target-specification.md) sections 6 and 6.2; [14](./14-cross-agent-knowledge-protocol.md) section 6; [21](./21-phase-b-registry-and-permissions.md) section 5; [DISC-02](../../../../docs/architecture/disc-02-knowledge-corpus-inventory.md); `governance/permission-contract.yaml` at `0bd0561` |
| Depends on | #46 approval; #69 findings K-F1 to K-F3 |
| Unresolved | the limits in section 3. Q-12, Q-14 and Q-24 are settled for design text; the signature in D2 confirms them ([07](./07-owner-decisions-and-open-questions.md)) |

No new Drive inventory and no new memory service or schema. If this file differs from 09 or 14, they hold.

## 1. Layer rights

**Need-to-know (D20, owner, 2026-12-25).** A role reads the index, the constitution, shared knowledge and its own work, plus the exact records its task or handoff names. This is a design. No code and no live right has changed.

### 1.1 Read

| Word | Meaning |
|---|---|
| read | the whole layer, within clearance |
| own | records the role made, tasks assigned to it, handoffs it sent or received. Also records made under the old ID it replaces ([05](./05-agent-and-component-migration-matrix.md) section 1) |
| named | one exact record, opened by the rules in 1.3 |
| linked | Director only: one exact record that belongs to an initiative it is assigned to, or that another writer names in that initiative, its tasks, handoffs or deliverables |

Planned roles (Development, Content Distribution) have **no access at all**.

| Layer | CoS | Director | Six specialists | Independent QA (D15; `02` by D21) |
|---|---|---|---|---|
| `00` index | read | read | read | read |
| `01` constitution | read | read | read | read |
| `02` shared knowledge | read | read | read | read (**D21, not in force yet**) |
| `03` initiatives | read | linked | own, and the initiative of its open task | named |
| `04` episodic | read | own, linked | own, named | named |
| `05` decisions | read | linked | named | named |
| `06` performance | read | own, linked | own, named | named |
| `07` working memory | read | own folder | own folder | own folder |
| `08` evidence | read | linked | own, named | read |
| `09` deliverables | read | own, linked; verdicts included | own, named | read |
| `10` governance | read | named | named | named |
| `11` staging | read | own, named | own, named | named |
| `99` archive | read | named | named | named |

The six specialists have the same rule. What differs is what each one owns and what its task names; see section 2.

### 1.2 Write

`p` propose or append provisional. `w` its own records. `-` none.

| Layer | CoS | Director | Six specialists | Independent QA |
|---|---|---|---|---|
| `00` | w | - | - | - |
| `01` | p | - | - | - |
| `02` | w | - | p, own area | - |
| `03` | w | `TASK` (**D3, not in force yet**), own `HOF` | own `TASK` progress, own `HOF` | - |
| `04` | w | - | p | - |
| `05` | `DEC`, pending `APR` | - | p, through a `HOF` | - |
| `06` | w | own `OBS` | own `OBS` | own `OBS` |
| `07` | checkpoints | own folder | own folder | own folder |
| `08` | validate | - | p | - |
| `09` | `deliverable_qa` | release packages | own output folders | own evidence, reports and verdicts in `Quality Assurance` only |
| `10` | delegated upkeep | - | - | - |
| `11` | review | p | p | - |
| `99` | archive | - | - | - |

Write rights are as before. Only the table was split.

### 1.3 Rules for a named or linked record

| # | Rule |
|---|---|
| N1 | The name comes from another writer: the input references of a task assigned to the role, or the references in a handoff addressed to it. A name the reader wrote itself opens nothing |
| N2 | The writer of the name may read the record itself. Nobody can open for others what is shut to them |
| N3 | The name is an exact record ID. No folder, no search term. A name does not open what the named record cites in turn |
| N4 | It holds while the task is open. It ends when the task is completed or cancelled. For a handoff without a task it ends when the handoff is closed |
| N5 | Clearance comes on top. A name never opens a `restricted` or unclassified record |
| N6 | Working memory never opens this way. Shared checkpoints are shut to every role but the CoS and the one that saved them |
| N7 | One rule for every way in: direct read, search, listing, context package and handoff. A refused record does not show its title, its text or a count |
| N8 | The input references are part of the task brief. The assignee cannot change them |

**Folder limit and record limit are two checks.** The folder limit is in the permission contract. The record limit needs the record's author, its assignee or a name. Both must pass.

**Independent QA.** The owner's first choice (D15) is in force until the build is live: `00`, `01`, `08`, `09`, and the records a deliverable under review names. That leaves a hole: QA can open a brand rule or a scope record only if the author it checks has cited it. An author who forgets one, or cites the wrong one, decides what QA can see.

**Amendment D21. Approved by the owner on 2026-12-25, in chat; the signature in D2 confirms it. Not in force until the signed build is live:**

| # | Rule for QA |
|---|---|
| Q1 | QA reads layer `02`, as every specialist does. It needs no citation |
| Q2 | In every other `named` layer, a record opens if a deliverable under review names it **or** the Chief of Staff's commissioning `TASK` does. So QA can see a `DEC` in `05` on a second review. The commission itself is always open to QA |
| Q3 | Only the Chief of Staff writes the input references of that `TASK`. The Director, the author and QA cannot add one. QA asks the Chief of Staff for a missing record |
| Q4 | N2 to N7 hold: exact ID, clearance, open task only, never working memory, one rule for every way in |
| Q5 | QA judges against `validated` or `authoritative` knowledge. A provisional record is a claim, not a standard: the author may have written it |

Until then QA stays at D15 and must report BLOCKED when a standard it needs is not cited.

### 1.4 Why each role needs what is left

| Layer | Director | Specialists | Independent QA |
|---|---|---|---|
| `00`, `01` | find records; rules | same | same |
| `02` | catalogue, brand, scope and sequence | same: every stage input list in [11](./11-workflow-operating-model.md) uses it | the scope `KB`, brand and print rules that QA-1 to QA-3 judge by (11 section 5) |
| `03` | runs the stages | its order and the goal behind it | context of the target |
| `04`, `06` | past lessons for its initiative | its own, and one it is told to use | same |
| `05` | the commercial and approval state it must follow | the decision that starts stages 3A and 3B; the approval for 5 | the decision behind a deviation |
| `08` | evidence behind a recommendation | what it collected; the keyword ledger or export it is given | checks sources against claims |
| `09` | accepts, returns and packs work; reads verdicts | its output; the brief, blueprint, `SPEC`, manifest or verdict its stage starts from | the target |
| `10`, `99` | none by default | none by default | none by default |
| `11` | its proposals | its proposals | none by default |

Checked against section 4.1 of 11: every "Context to load" item is open to its stage, if the task names it. So **a task must name its inputs**. A task that forgets one stops, and the role asks for it.

### 1.5 Before and after

"Before" is version 0.4 of this file. Not listed means unchanged. Nothing was widened for the Director or the specialists.

| Layer | Director before | Now | Specialists before | Now |
|---|---|---|---|---|
| `03` | read | linked | read | own, and the initiative of its task |
| `04` | read | own, linked | read | own, named |
| `05` | read | linked | read | named |
| `06` | read | own, linked | read | own, named |
| `08` | read | linked | read | own, named |
| `09` | release packages; "read" in 14 | own, linked | own folder; "read" in 14 | own, named |
| `10`, `99` | read | named | read | named |
| `11` | read | own, named | read | own, named |

The CoS is unchanged. QA gains `02` and names from its commission, both by D21, not in force yet. `06` holds observations only. Sales figures are the Analyst's own records in `08` and `09`, so the Analyst needs no wider right there.

### 1.6 What today's code does

| Fact | Effect |
|---|---|
| `governance/permission-contract.yaml` gives every specialist read on every layer but `07` | wider than this matrix. Changing it is item P-10, under #48 |
| `may_read` in `services/governance_service.py` opens shared checkpoints to every role with a working folder | against N6. Part of P-10 |
| Records opened by name exist for the QA skill only, and only from a deliverable (`core/review_scope.py`) | the pattern for P-10; not enough for it, nor for D21 |
| The contract gives `qa_skill` no right on `02` | D21 needs a new entry there, under #48 |
| A task has no input references yet | item S-7 |
| Folder limits for reads are on this branch, not on the baseline (K-F3) | #69 |

## 2. Records, classification and context

Clearance is `internal` for every new role. `restricted` stays with the CoS and owner.

| Role | May create | Must be given (context) | Hands to | Provenance required |
|---|---|---|---|---|
| Director | `TASK` (**D3, not in force yet**), `HOF`, release package | approved `INIT`, stage status, returned `HOF`s, verdicts | CoS; specialists | `bound_refs` on the package |
| Opportunity | `opportunity_assessment`, `EVD` | idea, catalogue, public comparables, owner-approved cost inputs | Director | `EVD` per known rating; unknown stays unknown |
| Customer | `customer_research`, `EVD` | screening advance, customer records | Director | source, origin, locator, limits; no customer identity |
| Instructional | `instructional_blueprint` | customer brief, commercial `DEC`, scope and sequence, reference edition, Learning Commons (Q-14) | Director | mapped pattern per item; reference cited, not copied |
| Architect | `SPEC`, `product_file_manifest` | locked blueprint version and hash, `DEC`, brand and print rules | Director | blueprint version; rights per asset |
| SEO-AEO-Listing | `LIST`, `AEO`, keyword `EVD` | `SPEC`, buyer language, QA-passed claims | Director | claim sources |
| Analyst | sales export `EVD`, `performance_review`, `OBS` | owner export, initiative objectives, launch facts | Director | export name, period, fields; CoS validates |
| Independent QA | `QA` verdicts; `EVD` for its evidence and reports. All in `09 - Business Deliverables/Quality Assurance`, nowhere else | exact target version and hash, inputs listed in 11 section 5, earlier verdicts on the same target | CoS (verdict record; no `HOF`) | record ID, version, hash |
| Development (planned) | nothing | nothing | - | - |
| Content Distribution (planned) | nothing | nothing | - | - |

### 2.1 What Independent QA may write

| Record | Right | Not allowed |
|---|---|---|
| Evidence and reports (`EVD`) | create; correct until a verdict cites them (P-9) | layer `08`; any other folder |
| Verdict (`QA`) | create once per review; locked when issued (G-10) | change, delete or replace an issued one |
| Deliverable, `TASK`, `DEC`, `APR`, `INIT`, `HOF`, `KB` | none | every write, approval included |

This is the smallest right that meets #48. No layer or folder is added; the owner chose the QA folder on 2026-12-25. **Not built.** Today the code lets QA write `QA` records only, and lets it rewrite an issued one (AH-096).

Each role writes only its own working memory. Anything another role needs becomes a record.

## 3. Open restrictions

| Finding | Effect on this matrix | Owner |
|---|---|---|
| K-F1 constitution | approved by the owner and saved in `01` on 2026-12-25. No agent has been seen reading it | #69, business owner |
| K-F2 no business record classified | levels approved, **not yet written**. Until then clearance cannot be relied on; some evidence cannot be cited | #69 (from #53) |
| K-F3 no per-folder read check at the baseline | fixed on this branch for direct reads, search and context packages | #69 |
| DEP-13 constitution documents in a context package | on the baseline the folder is checked, the clearance is not. Fixed on this branch, with a refusal test. The folder was filled before the fix is live; the one record in it is `internal`, which every role may read. No `restricted` one may be added until then | #69 |
| Index `00` | every role reads it, so it shows that records exist. It may hold IDs and neutral titles only | #69, with K-F2 |
| Owner cost inputs (stage 2b) | if classified `restricted`, no specialist can read them. The owner gives an `internal` figure, or the assessment marks the cost unknown | business owner, with K-F2 |
| QA read scope | D15 is built on this branch. The amendment D21 is approved, not built and not in force. Links in QA's own reports open nothing. A record opens only if its file name is its ID | #69 |

No role is given wider access to work around these. K-F1 and K-F2 must be settled before building (D9).

## 4. Owner decisions

| ID | Question | State |
|---|---|---|
| D21 | QA reads `02`, and records its commission names | **approved** 2026-12-25. In force from the day the signed build is live; D2 confirms |
| Q-24 | Analyst: `EXP` as a performance review and `LL` as an observation, no layer `06` right | answered for design text; D2 confirms |
| Q-14 | Learning Commons read-only for Instructional and QA | answered for design text; D2 confirms |

## 5. Tests

Allowed and denied cases are P-1 to P-10 and G-10 in [23](./23-phase-b-migration-and-tests.md) section 4. Read denial per folder has no test at the baseline; tests exist on this branch: see [26](./26-hierarchy-test-crosswalk.md). The need-to-know cases are SIM-F41a to j, and k to p for QA, in 23 section 4.3. **None has been run.**

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-25 | read limits; QA read scope |
| 0.3 | 2026-12-25 | QA column follows D15 |
| 0.4 | 2026-12-25 | QA evidence, reports and verdicts (2.1); Director right marked PROPOSED |
| 0.5 | 2026-12-25 | need-to-know reads (D20): new read table, naming rules, reasons, before and after; DEP-13 and shared checkpoints added |
| 0.6 | 2026-12-25 | D21 PROPOSED: QA reads `02` and what its commission names; rows for `03` and `10` worded as in 14 |
| 0.7 | 2026-12-25 | D3 and D21 approved by the owner, not in force until the signed build is live; K-F1, K-F2 and DEP-13 state |
