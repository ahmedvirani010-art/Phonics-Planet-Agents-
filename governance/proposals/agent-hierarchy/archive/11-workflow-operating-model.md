# 11 — Workflow operating model

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.4 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED |
| Sources | `workflows/end-to-end-product-pipeline.yaml`, `core/workflow_engine.py`, `scripts/workflow/runner.py`, `core/write_policy.py`, `schemas/` at `0bd0561`; package `WORKFLOWS.yaml` files; QA report section 4 |
| Depends on | [09](./09-target-specification.md) records and permissions; [13](./13-decision-authority-matrix.md) rights |
| Unresolved | Q-15 (edition and date), Q-30. Q-16, Q-22, Q-23, Q-24 and Q-31 are settled for design text; the signature in D2 confirms them ([07](./07-owner-decisions-and-open-questions.md)) |

Index: [00](./00-master-index.md). Everything here is a recommendation awaiting approval unless marked as a fact. "New" skills and `S-` or `P-` items do not exist yet.

> **D3 is approved with limits and not in force yet.** Wherever this file says "Director `TASK` (D3)", or that the Director tasks, routes, coordinates or reworks through a task, it describes the state after the signed build is live. It gives no permission today: until then only the Chief of Staff assigns tasks. Limits: [09](./09-target-specification.md) section 4.1.

## 1. Workflow catalogue

| ID | Workflow | Owner | Trigger | Output | Gate or approver |
|---|---|---|---|---|---|
| WF-01 | Owner instruction intake and triage | CoS | `INST` or idea | `INIT` or a reasoned refusal | owner approves the initiative |
| WF-02 | Product pipeline, stages 1 to 10 | Director coordinates; stage owners below | approved `INIT` | release package, `APR` | CoS and owner gates |
| WF-03 | Independent QA, QA-1 to QA-6 | Independent QA | CoS commission | `QA` | CoS commissions; verdict is QA's alone |
| WF-04 | Rework | Director routes | returned `HOF` or failed `QA` | new record version | rule W-1 or W-2 |
| WF-05 | Escalation | whoever finds it | rule W-3 | `HOF` or `owner_action_required` | CoS, then owner |
| WF-06 | Performance review, stages 11 and 11 gate | Performance Analyst | owner export and review date | `performance_review`, `OBS` | CoS validates |
| WF-07 | Knowledge promotion | CoS | eligible `OBS` | `KB` | CoS or owner ([14](./14-cross-agent-knowledge-protocol.md)) |
| WF-08 | Bundle and series proposal | Product Architect | Director `TASK` (D3) | `HOF` describing the bundle | enters WF-02 at stage 1; Instructional Intelligence checks progression at 3A; the `SPEC` starts at 3B |
| WF-09 | Listing audit of a live product | SEO-AEO-Listing | Director `TASK` (D3) | `listing_audit` | any live edit needs its own `APR` |
| WF-10 | Daily reconciliation, weekly review, midweek approvals, monthly audit | CoS | calendar | `BRIEF`, updated records | as today |
| WF-11 | CoS fallback delegation | CoS | Director unavailable past the next daily reconciliation | `TASK` with the reason logged | CoS |
| WF-12 | Pilot assurance | CoS | owner authorisation | evidence report | owner |

The repository has no scheduler or dispatcher (fact). A host or person starts each step.

### 1.1 What the runner cannot do (AH-058)

**Facts.** `scripts/workflow/runner.py` runs every stage in one pass. It saves a checkpoint after each stage but never reads one, so a second run starts at stage 1. It runs stages one after another. It stops on a failure and does not follow `on_fail`. Each stage has one owner.

| Transition | Phase 1 handling | Needs code (Phase B, B5; Phase C, C4) |
|---|---|---|
| Waits of days: 4 approval, 5b, 9, 11 | host or person starts the next step when the record exists | resume from verified records: G-6 |
| 5 beside 5b | run in either order; 5d waits for both | none if run in sequence |
| Rework after a failure | Director issues a new `TASK` (D3) | failure routes: G-6 |

Until G-6 exists, no document may claim that the pipeline runs unattended.

SEO, AEO and listing work share one agent in stage 5 but stay three separately testable parts (#46): keyword ledger (`EVD`), AEO content (`AEO`), listing draft (`LIST`). Each has its own record, check and rework.

### 1.2 Could it be shorter? (Q-31)

An outside AI review suggests about 17 steps. **Not decided.**

| Possible merge | What is lost |
|---|---|
| 1 stop into the 1 gate | little: 1 stop runs only when a stop is asked for. The runner needs one actor per stage |
| 4 gate with 4 approval; 8b-P and 8b-R into 8c | the revision brief asks for release QA as its own check. The CoS would check its own package alone |
| 5b-M into 5b, with the hash script writing the list | little, once the script exists |
| 11 gate into 11 | the analyst's review would have no separate check |

**Recommendation:** decide after the baseline product (Q-30), with measured time.

## 2. Common rules

| ID | Rule |
|---|---|
| W-1 Rework | Return with named defects. The author issues a new version. After two rounds on the same defect, escalate to the CoS. Two is an assumption |
| W-2 QA rework | The author fixes, never the reviewer. A new version needs every check of that stage again. An old verdict never carries over |
| W-3 Escalation | Specialist to Director; Director to CoS; CoS to owner. Independent QA goes straight to the CoS. Anyone may go to the CoS about a safety, IP or approval breach |
| W-4 Binding | Every handoff names record ID, version and hash (S-8). A mismatch stops the stage |
| W-5 No bypass | A missing, failed, stale or expired gate blocks all later stages. No role may waive one |
| W-6 Planned roles | A task, stage or handoff to a planned role is refused |
| W-7 Unknowns | Unknown stays unknown. It is never zero, never a pass and never a reason to reject on its own |
| W-8 Unavailable role | Wait and escalate; no other specialist takes over its record. The CoS never writes a verdict for Independent QA |

## 3. Commercial screening and validation (AH-013, AH-014, AH-039, AH-040)

**Fact.** Today's rule scores unknown as 0 and keeps the full denominator. Demand and pain are 35 of 100 points. If both are unknown, the most a concept can reach is 65, under the build threshold of 75. With two more unknowns it falls under 55, "skip or defer". That rule suits validation. Used before research, it would push out untested ideas.

**Recommendation.** Two separate decisions.

| | Stage 1 screening | 2 gate validation |
|---|---|---|
| Question | Is this worth researching? | Is this worth designing? |
| Evidence | catalogue and public marketplace data | the same, plus the customer brief |
| Score | no total. Ideas are ordered on known criteria; unknown weight stands in its own column and never lowers the order | full 0 to 5 score; today's thresholds apply |
| Outcomes | advance, hold, stop | build, pilot, reposition, do not build |
| Decided by | Director for advance or hold; CoS for a stop | CoS on the Director's recommendation; owner if reserved |

### 3.1 Screening criteria

| Criterion | Minimum evidence at stage 1 | If unknown |
|---|---|---|
| Strategic fit | matches an approved goal or scope record | CoS clarifies |
| Market attractiveness | comparable listings observed, coverage stated; no sales inferred from reviews | goes to stage 2 as a question |
| Preliminary economics | build hours range, comparable price range, labelled estimate | goes to the 2 gate |
| Feasibility | file type, assets and skill needed; reuse candidates | goes to the 2 gate |
| Customer need | not required; existing records cited if any | goes to stage 2 as a question |
| Differentiation from free substitutes | first look only | goes to stage 2 as a question |

### 3.2 Hard disqualifiers

Only these support a stop at stage 1, each with direct evidence:

1. It duplicates a live product or an open initiative with no stated difference.
2. It needs rights or content that cannot be used lawfully.
3. It breaks the Constitution, child-safety or Science of Reading rules and cannot be redesigned.
4. It needs spending or a channel the owner has already refused.

Low search volume, many competitors or a thin margin estimate lead to **hold** or **advance with a question**, never to a stop.

### 3.3 Validation minimum evidence

- A customer brief with cited pains, contrary evidence and stated coverage.
- At least three comparables, or the shortfall stated.
- A conservative revenue estimate, based on ordinary similar listings (AH-090). Star or long-established listings are left out. If one is used, the estimate is discounted and the discount and its reason are written down. No sales are inferred from review counts.
- Keyword demand and competition inside the tags the product would use, from the keyword ledger with date and source; unknown stays unknown (AH-091).
- Reuse of earlier products in the new one, and of the new one later.
- Downside, base and upside scenarios with the source of each input.
- Build hours and the owner's time shown separately from cash.
- A free-substitute answer: why someone would still pay.
- A cheapest test, an exit test and a reversal condition.

### 3.4 Rejection and reconsideration

| Outcome | Record | Reopens when |
|---|---|---|
| Hold | Director's `HOF` with condition and date. The condition may not need stage 2 evidence; that case advances | the condition is met or the date arrives |
| Stop at screening | CoS `DEC` with `reconsideration_triggers` | new evidence removes the disqualifier, or the owner asks |
| Do not build at validation | CoS `DEC` with reasons and unknown weight | a named trigger, or new customer evidence |

The CoS reviews holds and stops each month in WF-10, to catch wrong early rejections.

## 4. Stage contracts

**Canonical stage map.** These are the stages of the owner brief of 2026-12-24, with the stage labels of [09](./09-target-specification.md). The other steps are controls inside them and add no new stage. Extra owner approval: only 4 approval.

| Canonical stage | Contracts inside it | Phase 1 |
|---|---|---|
| 1 Commercial Triage | 1, 1 gate, 1 stop | runs |
| 2 Targeted Customer Pain | 2, 2b, 2 gate | runs |
| 3A Instructional Design | 3A | runs |
| 3B Product Architecture | 3B | runs |
| 4 Independent Educational QA | 4, 4 gate, 4 approval | runs |
| 5 SEO/AEO/Listing Draft | 5, 5d | runs |
| 5b Build and Production (owner) | 5b | runs |
| 5c Independent Final Artifact QA | 5b-M, 5c | runs |
| 8 Content Distribution | 8 | **inactive** |
| 8b Independent GTM Claim QA | 8b | runs |
| 8c CoS Completeness and Evidence QA | 8b-P, 8b-R, 8c | runs |
| 9 Owner Approval | 9 | runs |
| 10 Authorised Implementation | 10 | runs |
| 11 Post-launch Performance Review | 11, 11 gate | runs |


**Stage 8 is inactive in Phase 1. Stages 8b and 8c remain mandatory. Neither depends on stage 8 outputs. Activation of stage 8 requires separate Phase 2 approval.**

`HOF` routes go through the Director. "Permitted" means at most these; the default is deny.

**Stage IDs in code (AH-077).** Code reads a stage ID with a word such as "release", "post", "upload" or "implementation" as an outside action, and demands owner approval before it. Stages before stage 9 must avoid these words in their ID. So 8b-P is `8bp_package_assembly`, 8b-R is `8br_package_acceptance_qa` and the 4 gate is `5g_build_decision`. The stage names here do not change. Full list: [22](./22-phase-b-workflow-and-qa.md) section 2.

**Two files (AH-078).** Phase 1 runs from a file without stage 8, Phase 2 from one with it. Code keeps search and AEO as two IDs, so stage 5 has two entries in each.

### Stage 1 — Preliminary commercial screening

| Field | Contract |
|---|---|
| Trigger | Director `TASK` (D3) inside an approved `INIT` |
| Responsible | `agent-opportunity-intelligence` |
| Required inputs | idea or gap; catalogue; public comparables. Optional: keyword ledger |
| Input validation | `INIT` approved and unexpired; not a duplicate of a live product or an open `OPP` |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `opportunity-screening-and-commercial-model` (new); read-only Etsy pages and web |
| Required output | screening section of `opportunity_assessment`: criteria table (section 3), known and unknown weight, recommendation advance, hold or stop |
| Output schema | `deliverable`, `opportunity_assessment` |
| Evidence requirements | each known rating cites an `EVD` or a catalogue record; unknown is written as unknown |
| Acceptance criteria | every criterion rated or marked unknown; no total compared with the build thresholds; ideas ranked on known criteria only, with unknown weight in its own column |
| Failure conditions | invented figure; missing rating basis; stop proposed on unknown evidence |
| Retry and rework | Director returns it with reasons; rework rule W-1 |
| Authorised next stage | 1 gate |
| Handoff | `HOF` to the Director |
| Approval | none beyond the `INIT` approval |
| Record creation and ownership | Opportunity Intelligence creates and owns the `DELIV` |

### Stage 1 gate — Screening decision

| Field | Contract |
|---|---|
| Trigger | stage 1 `HOF` received |
| Responsible | `agent-product-director` |
| Required inputs | screening section; open hard disqualifiers |
| Input validation | assessment version matches the `HOF` |
| Permitted skills and tools | `memory-retrieval`, `memory-handoff` |
| Required output | `HOF`: advance, hold, or refer for a stop, with the reason |
| Output schema | `agent-handoff` |
| Evidence requirements | a hold names a condition that can be met without stage 2 evidence; a referral cites one hard disqualifier (section 3.2) |
| Acceptance criteria | outcome is one of three; a hold has a date |
| Failure conditions | Director stops an idea; hold waits for customer evidence that only stage 2 can give; referral rests on an unknown |
| Retry and rework | a second hold on the same idea goes to the CoS |
| Authorised next stage | 2 on advance; 1 stop on referral; none on hold |
| Handoff | `TASK` to Customer Intelligence, or `HOF` to the CoS |
| Approval | Director for advance or hold |
| Record creation and ownership | Director owns the `HOF` |

### Stage 1 stop — Stop confirmation

| Field | Contract |
|---|---|
| Trigger | Director's referral |
| Responsible | `agent-chief-of-staff` |
| Required inputs | screening section; Director's `HOF` |
| Input validation | assessment version matches the `HOF` |
| Permitted skills and tools | `decision-proposal`, `memory-retrieval` |
| Required output | `DEC`: stop confirmed, or referral refused |
| Output schema | `decision` |
| Evidence requirements | direct evidence for one hard disqualifier, named in `rationale` |
| Acceptance criteria | `reconsideration_triggers` filled |
| Failure conditions | stop without a named disqualifier; stop on an unknown |
| Retry and rework | a refused referral returns to the 1 gate as advance or hold |
| Authorised next stage | none on a stop; 1 gate on refusal |
| Handoff | `HOF` to the Director |
| Approval | **CoS.** The owner may reopen any stop |
| Record creation and ownership | CoS owns the `DEC` |

### Stage 2 — Customer evidence

| Field | Contract |
|---|---|
| Trigger | Director `TASK` (D3) after advance |
| Responsible | `agent-customer-intelligence` |
| Required inputs | assessment; existing customer knowledge; research questions listed as unknown at stage 1 |
| Input validation | existing records checked first; records without a classification may be denied (AH-026) |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `customer-intelligence-research`; read-only public reviews and communities |
| Required output | `customer_research` brief: buyer, learner, pains, free substitutes, contrary evidence, coverage limits |
| Output schema | `deliverable`, `customer_research`; `evidence` |
| Evidence requirements | each pain cites an `EVD` with source, date and limits; quotes carry no personal data |
| Acceptance criteria | each stage 1 unknown is answered or stays unknown with a reason; contrary evidence present |
| Failure conditions | uncited pain; duplicate evidence counted twice; personal data |
| Retry and rework | Director returns it; W-1. More research needs a new `TASK` |
| Authorised next stage | 2b |
| Handoff | `HOF` to the Director |
| Approval | none |
| Record creation and ownership | Customer Intelligence creates and owns the brief and its `EVD` |

### Stage 2b — Commercial case

| Field | Contract |
|---|---|
| Trigger | Director `TASK` (D3) after the stage 2 brief is accepted |
| Responsible | `agent-opportunity-intelligence` |
| Required inputs | stage 1 assessment; customer brief; keyword ledger; owner-approved cost inputs, including the owner's opportunity cost, kept in Drive |
| Input validation | brief version matches the `HOF`; cost inputs approved or marked hypothetical |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `opportunity-screening-and-commercial-model` (new) |
| Required output | new version of `opportunity_assessment` with scenarios and full score |
| Output schema | `deliverable`, `opportunity_assessment` |
| Evidence requirements | section 3.3 minimum evidence met; unknown weight stated |
| Acceptance criteria | downside case shown; revenue basis conservative and stated; free substitutes addressed; reversal condition and review date set |
| Failure conditions | missing customer evidence; invented input |
| Retry and rework | Director returns it; W-1. A research gap returns to 2 |
| Authorised next stage | 2 gate |
| Handoff | `HOF` to the Director, who forwards it to the CoS with a recommendation |
| Approval | none |
| Record creation and ownership | Opportunity Intelligence owns the assessment |

### Stage 2 gate — Commercial validation

| Field | Contract |
|---|---|
| Trigger | Director's `HOF` with the case and a recommendation |
| Responsible | `agent-chief-of-staff` |
| Required inputs | `opportunity_assessment` from 2b; customer brief; Director's recommendation |
| Input validation | assessment cites the brief's version |
| Permitted skills and tools | `decision-proposal`, `memory-retrieval` |
| Required output | `DEC`: build, pilot, reposition or do not build |
| Output schema | `decision` |
| Evidence requirements | cites both records by version and hash |
| Acceptance criteria | reasons, reversal condition and review date stated |
| Failure conditions | Director's recommendation used as the decision; rejection without a reopening condition |
| Retry and rework | back to 2 or 2b for named gaps |
| Authorised next stage | 3A on build or pilot |
| Handoff | `HOF` to the Director, who tasks Instructional Intelligence (D3) |
| Approval | **CoS.** Owner if significant investment, pricing or strategy is involved |
| Record creation and ownership | CoS owns the `DEC` |

### Stage 3A — Instructional design

| Field | Contract |
|---|---|
| Trigger | approved commercial `DEC` and Director `TASK` (D3) |
| Responsible | `agent-instructional-intelligence` |
| Required inputs | customer brief; `DEC`; scope-and-sequence `KB`; UFLI reference named in Q-15 |
| Input validation | `DEC` approved and current; reference edition recorded |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `instructional-blueprint` (new); Learning Commons read-only (P-7) |
| Required output | `instructional_blueprint`: objective, prerequisites, taught patterns, word and sentence inventory, heart words, adult script, UFLI map with declared deviations |
| Output schema | `deliverable`, `instructional_blueprint` (S-2) |
| Evidence requirements | every item mapped to a taught pattern; originality statement; reference cited, not copied |
| Acceptance criteria | no untaught pattern outside the heart-word list; every deviation declared; US English; Common Core standard named per objective or "none" (09 section 6.1.2) |
| Failure conditions | undeclared deviation; copied curriculum text; picture-guessing prompts |
| Retry and rework | W-1. After a stage 4 failure the author issues a new version |
| Authorised next stage | 3B |
| Handoff | `HOF` naming blueprint version and hash, to the Director, who tasks the Product Architect (D3) |
| Approval | none |
| Record creation and ownership | Instructional Intelligence creates and owns the blueprint. It is locked by version, not by file permission |

### Stage 3B — Product architecture

| Field | Contract |
|---|---|
| Trigger | Director `TASK` (D3) citing a blueprint version |
| Responsible | `agent-product-architect` |
| Required inputs | blueprint; `DEC`; customer brief; brand and print rules; reusable assets |
| Input validation | blueprint version and hash match the `HOF` |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `product-specification` (new) |
| Required output | `SPEC`: page table, exact content, answer key, asset rights, file list, price corridor as a draft |
| Output schema | `deliverable`, `product_specification` |
| Evidence requirements | cites blueprint version; rights evidence per asset; reuse stated |
| Acceptance criteria | no blank content; every question has one key or rubric; file list equals page table; US English; standards carried over from the blueprint unchanged |
| Failure conditions | changed word list or UFLI map; missing rights; live price set |
| Retry and rework | W-1. A blueprint defect returns to 3A through the Director |
| Authorised next stage | 4 |
| Handoff | `HOF` to the Director, who asks the CoS to commission QA |
| Approval | none |
| Record creation and ownership | Product Architect creates and owns the `SPEC` |

### Stage 4 — Accuracy, UFLI and specification QA

| Field | Contract |
|---|---|
| Trigger | CoS commissioning `TASK`; a Director request alone is not a trigger |
| Responsible | `agent-independent-qa` |
| Required inputs | `SPEC` and blueprint versions; UFLI reference; scope-and-sequence `KB` |
| Input validation | reviewer authored neither record; ID, version and hash match |
| Permitted skills and tools | `memory-retrieval`, `educational-quality-assurance`, `evidence-validation`; Learning Commons read-only |
| Required output | three verdicts: QA-1, QA-2, QA-3 (section 5) |
| Output schema | `quality-review` (S-3, S-5) |
| Evidence requirements | test result per item, page or claim; location of each defect |
| Acceptance criteria | all three pass on the same `SPEC` version; no open blocking defect |
| Failure conditions | any fail or needs-revision; stale hash; undeclared deviation |
| Retry and rework | W-2: author fixes, new version, all three retested |
| Authorised next stage | 4 gate |
| Handoff | the `QA` record itself, read by the CoS; no `HOF`. Director may read |
| Approval | none to issue a verdict |
| Record creation and ownership | Independent QA creates and owns each `QA` |

### Stage 4 gate — Implementation decision

| Field | Contract |
|---|---|
| Trigger | three passes on one `SPEC` version |
| Responsible | `agent-chief-of-staff` |
| Required inputs | `SPEC`, three `QA`, commercial `DEC`, deviation list |
| Input validation | hashes current; for each entry in `ufli_deviations` an approved owner `DEC` exists whose `bound_refs` hold this `SPEC`, version and hash (09 section 6.1.1). The verdict itself is not edited |
| Permitted skills and tools | `decision-proposal`, `approval-verification` |
| Required output | `DEC`; pending `APR` for the exact `SPEC` hash |
| Output schema | `decision`; `approval` (`product_investment`) |
| Evidence requirements | approval packet has the eight governance fields |
| Acceptance criteria | packet complete; target ID, version and hash match |
| Failure conditions | undecided deviation; stale verdict |
| Retry and rework | rejected: back to 3A or 3B with reasons, or a stop `DEC` |
| Authorised next stage | 4 approval |
| Handoff | packet to the owner |
| Approval | **CoS.** Mandatory |
| Record creation and ownership | CoS owns the `DEC` and queues the pending `APR` |

### Stage 4 approval — Specification approval

| Field | Contract |
|---|---|
| Trigger | pending `APR` and packet |
| Responsible | `owner` |
| Required inputs | packet; `SPEC`; three `QA`; `DEC` |
| Input validation | signature key held by the owner only |
| Permitted skills and tools | none for an agent |
| Required output | signed `APR` or a rejection |
| Output schema | `approval` (`product_investment`) |
| Evidence requirements | target ID, version, hash and expiry |
| Acceptance criteria | signature valid and unexpired |
| Failure conditions | missing, stale or unsigned approval |
| Retry and rework | rejected: back to 4 gate with reasons. Expired: new request |
| Authorised next stage | 5 and 5b |
| Handoff | result to the CoS, who tells the Director |
| Approval | **Owner.** Mandatory |
| Record creation and ownership | Owner signs the `APR` |

### Stage 5 — Search, AEO and listing draft

| Field | Contract |
|---|---|
| Trigger | specification `APR` and Director `TASK` (D3) |
| Responsible | `agent-seo-aeo-listing-optimizer` |
| Required inputs | approved `SPEC`; customer brief; `QA` claim limits; keyword ledger |
| Input validation | `APR` and `SPEC` hash current |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `marketplace-listing-optimization`; `aeo-community-authority` when educational questions are relevant; read-only Etsy pages |
| Required output | `listing_draft` with title, tags, description, visual brief; optional `aeo_content`; audit for existing listings |
| Output schema | `deliverable` (`LIST`, `AEO`) |
| Evidence requirements | keywords cite the ledger; each educational claim listed in `introduced_educational_claims` |
| Acceptance criteria | claims within the `SPEC`; any UFLI mention follows 09 section 7.1; AI and digital-delivery disclosures present; visual and video briefs show no person on camera and no child image, real or synthetic |
| Failure conditions | live edit; claim not in the `SPEC`; undeclared claim field |
| Retry and rework | W-1 |
| Authorised next stage | 5d |
| Handoff | `HOF` to the Director |
| Approval | specification `APR` must exist. No live edit |
| Record creation and ownership | SEO-AEO-Listing creates and owns `LIST` and `AEO` |

### Stage 5b — Build of product files

| Field | Contract |
|---|---|
| Trigger | specification `APR` |
| Responsible | `owner` |
| Required inputs | approved `SPEC`; brand assets |
| Input validation | builder uses the approved version |
| Permitted skills and tools | owner's design tools. No agent build tool in Phase 1 |
| Required output | product files; hash list from the hash script (section 5.4); render and print proof |
| Output schema | files; no record at this step |
| Evidence requirements | name, version, page count and SHA-256 per file; who computed the hash |
| Acceptance criteria | files match the `SPEC` file list; hashes taken from the final files |
| Failure conditions | file changed after hashing; undeclared departure from the `SPEC` |
| Retry and rework | a needed `SPEC` change returns to 3B and repeats 4, the 4 gate and 4 approval |
| Authorised next stage | 5b-M |
| Handoff | files, hash list and proof to the Product Architect through the Director |
| Approval | covered by the specification `APR`. Paid help needs its own `APR` |
| Record creation and ownership | Owner makes the files |

### Stage 5b-M — File manifest

| Field | Contract |
|---|---|
| Trigger | files, hash list and proof received |
| Responsible | `agent-product-architect` |
| Required inputs | hash list; proof; approved `SPEC` |
| Input validation | file count and names equal the `SPEC` file list |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `product-specification` (new), manifest part only |
| Required output | `product_file_manifest` |
| Output schema | `deliverable`, `product_file_manifest` (S-2, S-6) |
| Evidence requirements | name, version, page count, SHA-256, who computed it, proof reference |
| Acceptance criteria | every file listed once |
| Failure conditions | missing proof; file not in the `SPEC` |
| Retry and rework | W-1; a file change returns to 5b |
| Authorised next stage | 5c |
| Handoff | `HOF` to the Director, who asks the CoS to commission QA |
| Approval | none |
| Record creation and ownership | Product Architect owns the manifest |

### Stage 5c — Final-file QA

| Field | Contract |
|---|---|
| Trigger | CoS commissioning `TASK` |
| Responsible | `agent-independent-qa` |
| Required inputs | files or page images; owner's hash list and proof; manifest; approved `SPEC` |
| Input validation | manifest hashes equal the owner's hash list, rerun on the delivered files |
| Permitted skills and tools | `memory-retrieval`, `educational-quality-assurance`, `evidence-validation` |
| Required output | QA-4 verdict on the manifest |
| Output schema | `quality-review`, `final_file_qa` (S-3, S-4) |
| Evidence requirements | page-by-page result; print proof seen. No proof means `needs_revision` |
| Acceptance criteria | files match the `SPEC`; no blocking defect; opens and prints as specified |
| Failure conditions | hash mismatch; missing file or proof; content differs from the `SPEC` |
| Retry and rework | W-2: back to 5b; new manifest version; full retest |
| Authorised next stage | 5d |
| Handoff | the `QA` record itself, read by the CoS; no `HOF`. Director may read |
| Approval | none to issue a verdict |
| Record creation and ownership | Independent QA creates and owns the `QA` |

### Stage 5d — Listing finalisation

| Field | Contract |
|---|---|
| Trigger | QA-4 pass and Director `TASK` (D3) |
| Responsible | `agent-seo-aeo-listing-optimizer` |
| Required inputs | `LIST` and `AEO` drafts from 5; passed manifest |
| Input validation | manifest version equals the version QA-4 passed |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `marketplace-listing-optimization`; `aeo-community-authority` when an `AEO` record exists |
| Required output | final `LIST` and `AEO` versions |
| Output schema | `deliverable` (`LIST`, `AEO`) |
| Evidence requirements | cites manifest ID, version and hash; page and file counts taken from the manifest |
| Acceptance criteria | counts, sizes and claims equal the manifest and `SPEC` |
| Failure conditions | cites another version; claim not in the `SPEC` |
| Retry and rework | W-1 |
| Authorised next stage | 8b. In Phase 2, 8 first when a campaign is in scope |
| Handoff | `HOF` to the Director, who asks the CoS to commission QA |
| Approval | none. No live edit |
| Record creation and ownership | SEO-AEO-Listing owns the records |

### Stage 8 — Marketing preparation

| Field | Contract |
|---|---|
| Trigger | none in Phase 1. In Phase 2, a Director `TASK` (D3) after activation |
| Responsible | none in Phase 1; `agent-content-distribution` after activation |
| Required inputs | final `LIST` and visual brief from 5d; passed manifest; `SPEC` |
| Input validation | role is active; otherwise the task is refused |
| Permitted skills and tools | `faceless-marketing-campaigns`, after activation |
| Required output | campaign drafts and calendar |
| Output schema | `deliverable`, `marketing_campaign` |
| Evidence requirements | each claim traced to the `SPEC`; counts taken from the manifest |
| Acceptance criteria | faceless and child-safety rules met; nothing posted |
| Failure conditions | any task issued while the role is planned (stage 8 is inactive in Phase 1) |
| Retry and rework | W-1 after activation |
| Authorised next stage | 8b |
| Handoff | `HOF` to the Director |
| Approval | owner approval to activate; every post needs its own `APR` |
| Record creation and ownership | Content Distribution, after activation |

### Stage 8b — Listing and claims QA

| Field | Contract |
|---|---|
| Trigger | CoS commissioning `TASK` after 5d |
| Responsible | `agent-independent-qa` |
| Required inputs | final `LIST` and `AEO`; in Phase 2 also `MKT`; `SPEC`; manifest; QA-1 to QA-4 |
| Input validation | listing cites the passed manifest version and hash |
| Permitted skills and tools | `memory-retrieval`, `educational-quality-assurance`, `evidence-validation` |
| Required output | QA-5 verdict on **every** `LIST`, `AEO` and `MKT`, whatever its author declares about claims |
| Output schema | `quality-review`, `gtm_claim_qa` |
| Evidence requirements | claim table: claim, source, result |
| Acceptance criteria | every claim matches the `SPEC` and files; UFLI rule followed; page counts exact |
| Failure conditions | unsupported claim; claim present but not declared; outcome promise; count mismatch |
| Retry and rework | W-2: back to 5d for `LIST` and `AEO`; to 8 for `MKT` |
| Authorised next stage | 8b-P |
| Handoff | the `QA` record itself, read by the CoS; no `HOF`. Director may read |
| Approval | none to issue a verdict |
| Record creation and ownership | Independent QA creates and owns the `QA` |

### Stage 8b-P — Release package

| Field | Contract |
|---|---|
| Trigger | QA-5 passes |
| Responsible | `agent-product-director` |
| Required inputs | every record of the release with its verdict |
| Input validation | each listed hash is current |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff` |
| Required output | `executive_packet` |
| Output schema | `deliverable`, `executive_packet` |
| Evidence requirements | record ID, version, hash and verdict per line |
| Acceptance criteria | nothing missing; nothing from outside the release |
| Failure conditions | stale hash; missing verdict |
| Retry and rework | W-1 |
| Authorised next stage | 8b-R |
| Handoff | `HOF` to the CoS, asking for QA-6 |
| Approval | none |
| Record creation and ownership | Director owns the package |

### Stage 8b-R — Release acceptance QA

| Field | Contract |
|---|---|
| Trigger | CoS commissioning `TASK` on the Director's release package |
| Responsible | `agent-independent-qa` |
| Required inputs | release package from 8b-P |
| Input validation | all listed hashes recomputed |
| Permitted skills and tools | `evidence-validation`, `memory-retrieval` |
| Required output | QA-6 verdict on the package |
| Output schema | `quality-review`, `release_acceptance_qa` (S-3, S-4) |
| Evidence requirements | table of verdict against current hash |
| Acceptance criteria | QA-1 to QA-5 pass on current versions; no open blocking or major defect; deviations decided |
| Failure conditions | stale or missing verdict; record outside the package |
| Retry and rework | W-2: the failed check repeats, then this one |
| Authorised next stage | 8c |
| Handoff | the `QA` record itself, read by the CoS; no `HOF`. Director may read |
| Approval | none to issue a verdict |
| Record creation and ownership | Independent QA owns the `QA` |

### Stage 8c — CoS deliverable acceptance

| Field | Contract |
|---|---|
| Trigger | QA-6 pass |
| Responsible | `agent-chief-of-staff` |
| Required inputs | release package; listing; `QA` records |
| Input validation | CoS did not author the content; the package names every current release record, and no archived one (G-4) |
| Permitted skills and tools | `deliverable-quality-assurance` |
| Required output | acceptance as `QA` (`deliverable_qa`) and an owner packet |
| Output schema | `quality-review`; `approval` (pending) |
| Evidence requirements | completeness checklist; residual risks |
| Acceptance criteria | packet complete; risks and alternatives stated |
| Failure conditions | CoS overrides a failed verdict; missing field |
| Retry and rework | back to the author through the Director; changed content repeats its QA |
| Authorised next stage | 9 |
| Handoff | owner packet to the owner |
| Approval | CoS acceptance |
| Record creation and ownership | CoS owns the `QA` and the pending `APR` |

### Stage 9 — Owner approval

| Field | Contract |
|---|---|
| Trigger | complete owner packet |
| Responsible | `owner` |
| Required inputs | packet; listing; manifest; verdicts |
| Input validation | signature key held by the owner only |
| Permitted skills and tools | none for an agent |
| Required output | signed `APR` or a rejection |
| Output schema | `approval` (`live_listing_publish`) |
| Evidence requirements | target ID, version, hash, action and expiry |
| Acceptance criteria | `APR` signed, single-use, unexpired |
| Failure conditions | unsigned; hash mismatch; expired |
| Retry and rework | rejection returns to the named stage with reasons |
| Authorised next stage | 10 |
| Handoff | signed `APR` to the CoS |
| Approval | **Owner.** Mandatory |
| Record creation and ownership | Owner |

### Stage 10 — Authorised implementation

| Field | Contract |
|---|---|
| Trigger | valid `APR` |
| Responsible | `agent-chief-of-staff` |
| Required inputs | `APR`; exact listing and files |
| Input validation | scope, version, hash, expiry and single use rechecked |
| Permitted skills and tools | `approval-verification`; `GovernanceEnforcer.reserve_execution` |
| Required output | execution entry; launch `HOF` |
| Output schema | execution ledger entry (written by the enforcer); `agent-handoff` |
| Evidence requirements | what was published, when, from which hash; reported by the owner, who performs the live action |
| Acceptance criteria | live result equals the approved content |
| Failure conditions | any mismatch or missing approval halts the step |
| Retry and rework | no silent retry; `owner_action_required` |
| Authorised next stage | 11 |
| Handoff | launch `HOF` to the Director: listing number, date, price, bound hashes |
| Approval | **Owner**, by the stage 9 `APR`, one per action |
| Record creation and ownership | the enforcer writes the ledger; CoS writes the `HOF` |

### Stage 11 — Performance review

| Field | Contract |
|---|---|
| Trigger | review date reached and owner export received |
| Responsible | `agent-performance-analyst` |
| Required inputs | owner export; launch `HOF`; assessment forecast |
| Input validation | export checks of [12](./12-agent-performance-framework.md) section 3 |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `performance-review-method` (new) |
| Required output | `EVD` holding the export; `performance_review`; `OBS` per finding |
| Output schema | `evidence`; `deliverable`, `performance_review` (S-2); `observation` |
| Evidence requirements | every figure traced to an export field; sample size and gaps stated |
| Acceptance criteria | observed, estimated and unknown kept apart; each listing graded with its likely reasons ([12](./12-agent-performance-framework.md) section 7.1); no causal claim without a valid test |
| Failure conditions | figure without a source; unknown shown as zero; KPI target invented |
| Retry and rework | W-1. Missing data: publish the review as incomplete with the gap named |
| Authorised next stage | 11 gate |
| Handoff | `HOF` to the Director, who forwards it to the CoS |
| Approval | none |
| Record creation and ownership | Performance Analyst owns the `EVD`, the review and the `OBS` |

### Stage 11 gate — Review validation

| Field | Contract |
|---|---|
| Trigger | review received |
| Responsible | `agent-chief-of-staff` |
| Required inputs | `performance_review`; export `EVD` |
| Input validation | CoS did not collect the export |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `decision-proposal` |
| Required output | review accepted or returned; `EVD` verified; next action |
| Output schema | `agent-handoff`; `decision` if commercial |
| Evidence requirements | figures traced to export fields |
| Acceptance criteria | no causal claim without a valid test |
| Failure conditions | CoS alters the figures |
| Retry and rework | returned to the analyst; W-1 |
| Authorised next stage | 1 or 2b through a new `TASK`; or close |
| Handoff | `HOF` to the Director; `OBS` to the promotion route ([14](./14-cross-agent-knowledge-protocol.md)) |
| Approval | **CoS** to `validated`; owner to `authoritative` |
| Record creation and ownership | CoS owns the `HOF` or `DEC` |

### 4.1 Context, instructions, escalation and QA per stage (AH-093)

The PRD asks every workflow for these. The tables above hold the rest. Context is loaded by record ID and version, within the limits of [25](./25-role-access-matrix.md). Instructions are the shared skill; no stage has a prompt of its own.

| Stage | Context to load | Instructions | Escalate to | QA |
|---|---|---|---|---|
| 1 | `INIT`, catalogue, keyword ledger | `opportunity-screening-and-commercial-model` | Director | none |
| 1 gate | screening section | 3.1, 3.2 | CoS | none |
| 1 stop | screening section, Director `HOF` | 3.2 | owner | none |
| 2 | screening section, customer `KB` and `EVD` | `customer-intelligence-research` | Director | none |
| 2b | assessment, customer brief, keyword ledger, cost inputs | `opportunity-screening-and-commercial-model` | Director | none |
| 2 gate | assessment, brief | 3.3 | owner | none |
| 3A | brief, `DEC`, scope `KB`, reference | `instructional-blueprint` | Director | at 4 |
| 3B | blueprint, `DEC`, brief, brand rules | `product-specification` | Director | at 4 |
| 4 | `SPEC`, blueprint, reference | `educational-quality-assurance` | CoS | is QA-1 to QA-3 |
| 4 gate | `SPEC`, three verdicts | W-5 | owner | needs QA-1 to QA-3 |
| 4 approval | `SPEC`, verdicts, deviations | owner packet | - | needs QA-1 to QA-3 |
| 5, 5d | `SPEC`, buyer language, manifest (5d) | `marketplace-listing-optimization`; AEO skill | Director | at 8b |
| 5b | approved `SPEC` | build list in the `SPEC` | CoS | at 5c |
| 5b-M | files, hash output | `product-specification` | Director | at 5c |
| 5c | manifest, files, `SPEC` | `educational-quality-assurance` | CoS | is QA-4 |
| 8 (Phase 2) | listing, `SPEC` | planned | - | at 8b |
| 8b | listing, `SPEC`, manifest | `educational-quality-assurance` | CoS | is QA-5 |
| 8b-P | every release record | stage table | CoS | at 8b-R |
| 8b-R | package, every `QA` | `educational-quality-assurance` | CoS | is QA-6 |
| 8c | package, QA-6 | stage table | owner | needs QA-6 |
| 9 | owner packet | owner packet | - | needs QA-1 to QA-6 |
| 10 | `APR`, package | stage table | owner | hash check |
| 11 | export, launch `HOF`, forecast | `performance-review-method` | Director; CoS at once for wrong content | none; checked at 11 gate |
| 11 gate | review, export `EVD` | stage table | owner | none |

## 5. Independent QA workflows (AH-015 to AH-017, AH-027, AH-028, AH-041)

**Facts.** The schema has three review types: `educational_qa`, `deliverable_qa`, `gtm_claim_qa`. The gate reads only the latest verdict of a type for a record. Two checks sharing one type would let a later pass hide an earlier fail, so each check below has its own type. QA-1 keeps `educational_qa`, so old verdicts stay valid.

| | QA-1 | QA-2 | QA-3 | QA-4 | QA-5 | QA-6 |
|---|---|---|---|---|---|---|
| Name | Instructional accuracy | Curriculum and UFLI alignment | Product specification | Final file and deliverable | Listing and marketing claims | Release acceptance |
| Stage | 4 | 4 | 4 | 5c | 8b | 8b-R |
| Review type | `educational_qa` | `curriculum_alignment_qa` (S-3) | `specification_qa` (S-3) | `final_file_qa` (S-3) | `gtm_claim_qa` | `release_acceptance_qa` (S-3) |
| Target | `SPEC` | `SPEC` | `SPEC` | file manifest | every `LIST`, `AEO` and `MKT` | release package |
| Scope | decodability, answer keys, scripts, no picture guessing | order, terms and prerequisites against the fixed UFLI reference | completeness, rights, buildability, file list | the built files against the `SPEC` | every claim, count, age range, disclosure | all verdicts current and complete |
| Inputs | `SPEC`, blueprint, scope `KB` | the same, UFLI reference (Q-15) | `SPEC`, brand and print rules | files, manifest, `SPEC` | listing, `SPEC`, manifest | package, every `QA` |
| Evidence | result per word, sentence and answer | reference location per skill; deviation list | page-by-page result; rights per asset | hash script output; page results; print proof | claim, source, result | verdict and current hash, side by side |
| Accepted when | no untaught pattern outside heart words; every key correct | each skill matches or has a declared deviation | no blank content; file list equals page table | hashes match; content equals `SPEC` | every claim supported; each UFLI mention passes the naming check | QA-1 to QA-5 pass on current versions |
| Fail returns to | 3A or 3B | 3A | 3B | 5b | 5d, or 8 | the stage that failed |

### 5.1 Rules for all six

| Topic | Rule |
|---|---|
| Reviewer authority | `agent-independent-qa` alone issues verdicts. It may not edit the work, review its own work or take an owner-reserved decision |
| Evidence and reports | QA stores its test tables and report as `EVD` in `Quality Assurance` (P-9) and cites them in the verdict. They open no gate |
| Verdict is not approval | the CoS accepts at 8c; the owner approves at 4 approval and 9 |
| Locked once issued | nobody changes an issued verdict, or the evidence it cites: not QA, the CoS or the owner (G-10). A correction is a new `QA` record that names the old one. Built under #69 on the branch. **Fact:** the baseline still lets QA and the owner rewrite one (AH-096) |
| Commissioning | CoS only. The Director may ask. A Director `TASK` to QA is always refused |
| Standards | QA reads the scope `KB`, brand and print rules in `02` itself, cited or not, and what the commissioning `TASK` names (**D21, not in force yet**; [25](./25-role-access-matrix.md) section 1.3). Until then, under D15, it can open only what the reviewed work cites. A missing standard means `blocked`, not `pass` |
| Independence | The reviewer wrote no part of the target. The CoS may ask for a second reviewer or a person; the Director may not choose one |
| Verdict | `pass`, `fail`, `needs_revision`; `blocked` once S-9 exists. PRD terms: PASS is `pass`; FAIL is `fail` or `needs_revision`; BLOCKED is `blocked`. Until then a review that cannot be done writes no verdict, so the gate stays shut |
| Dispute | The author gives evidence to the CoS. The CoS may order a new review, which names the disputed verdict. It may not change a verdict |
| Binding | record ID, version and content hash. **Fact:** the schema demands both only for `educational_qa` and `gtm_claim_qa`; the gate code compares them for any type. S-3 extends the schema rule to the four new types |
| Retest | rule W-2; QA-6 repeats after any other retest |
| UFLI deviation | listed in `ufli_deviations` (S-5) with every field of 09 section 6.1.1. The 4 gate looks for an approved owner `DEC` whose `bound_refs` names this exact `SPEC`, version and hash, and covers the entry; without one it stays shut (G-3). `decision_ref` in the verdict is optional and is **never** filled in after issue (G-10). A new `SPEC` version needs the decision again |
| Gate coverage | completion, release and recheck code must test all six types (G-1). Today it knows three |
| Limit | QA-1 to QA-6 are model reviews. They do not replace the human reviewer of #45 and #49 |

### 5.2 Defect severity

The scale is the one in `skills/educational-quality-assurance/SKILL.md`. No second scale is used.

| Severity | Meaning | Effect |
|---|---|---|
| S1 critical | teaches something wrong, or is unsafe; also a rights problem or a false claim | verdict `fail` |
| S2 major | breaks the promise or the teaching order; missing content, mismatch with the `SPEC` or files, undeclared deviation | `fail` or `needs_revision` |
| S3 minor | correct, but harder to use | fix and recheck before `pass` |
| S4 note | improvement idea | does not block; listed for the author |

Today a `pass` with an entry in `blocking_issues` is invalid (fact). Severity needs the `defects` list (S-5).

### 5.3 Checklists

These add to the test program in `skills/educational-quality-assurance/SKILL.md`; they do not replace it. That program already covers stated English variety, letter-sound accuracy, every token of connected text, progression, accessibility and final files.

- **QA-1:** learner stage and prerequisites stated; every target word decodable; heart words listed; each answer solved independently; script models before asking; error correction clear; no picture guessing; US English throughout; sentences and passages checked token by token; letter-sound and word-part mapping correct; each picture names the intended word and sound. Proposed, for a phonics expert to confirm: words whose vowel changes with regional accent are marked or avoided.
- **QA-2:** Common Core standard named per objective and correct; reference edition and date recorded; skill order compared; terms compared; every difference declared; no copied passage; no claim of endorsement; heart words appear no earlier than the reference teaches them, or are declared; no copied word chain, lesson script or template.
- **QA-3:** blueprint version cited; exact content on every page; one key or rubric per question; rights per asset; page table equals file list; print size and margins stated.
- **QA-4:** all files present; hash script output matches; page counts; content against `SPEC`; answer keys in place; fonts and images render; low-ink print; no leftover placeholder; letter shapes suit early readers; pictures match the approved words; print proof seen. Proposed, for a phonics expert to confirm: single-story a and g where the `SPEC` asks for them; minimum text size and line height as set in the `SPEC`.
- **QA-5:** title, tags, description and visual brief read; each claim sourced; counts and sizes exact; age or grade supported; disclosures present; UFLI naming check: the mention is factual and suggests no partnership or endorsement, the no-affiliation note is present, the owner approved this mention in this version, and the name is not in the title or tags; no outcome promise; no person on camera and no child image, real or synthetic.
- **QA-6:** every record in the package has a current hash; every required verdict exists and passes; deviations decided; approvals unexpired; open S4 notes listed for the owner.

### 5.4 File proof (AH-059)

**Fact.** No declared agent tool hashes a binary Drive file, renders a PDF or prints.

| Proof | Who | How |
|---|---|---|
| SHA-256 per file | owner, on the final files | a small fixed script, written and tested in Phase C; it prints name, size, page count and hash |
| Rendered pages | owner | page images exported from the final PDF |
| Print | owner | one low-ink test print, photographed; any fault noted |

QA-4 reads these. It may not pass on a promise or a gap.

## 6. Checks that must hold

- Every stage has one actor and one writer per record. Stage 8 has none in Phase 1.
- Every required input is produced by an earlier stage or supplied by the owner.
- No planned role appears as responsible in Phase 1.
- Each gate names an approver.
- Stage order here equals [09](./09-target-specification.md) section 5.

Results: [16](./16-cross-document-consistency-report.md).

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.4 | 2026-12-24 | review R1: one actor per stage, seven steps added, listing finalised after file QA, claims QA on every listing, bundle route, checklist gaps, host limits |
| 0.5 | 2026-12-24 | review R2: 5d, 8, 9 and 10 contracts; image rule; two proposed phonics checks; possible merges |
| 0.6 | 2026-12-24 | Phase B: stage ID rule, two pipeline files, UFLI naming check |
| 0.7 | 2026-12-24 | check of Phase B: deviation decision bound to the specification; package contents at 8c |
| 0.8 | 2026-12-24 | canonical stage map over the contracts; deviation fields point to 09 6.1.1 |
| 0.9 | 2026-12-25 | conservative revenue, keyword competition, US English, Common Core, listing grade, per-stage context and escalation (4.1), `blocked` verdict |
| 1.0 | 2026-12-25 | severity S1 to S4 in place of a second scale |
| 1.1 | 2026-12-25 | stage 8 wording; QA evidence, verdict lock and approval kept apart (5.1) |
| 1.2 | 2026-12-25 | every Director task marked as waiting for D3; G-10 built under #69 |
| 1.3 | 2026-12-25 | a deviation decision is found by the gate, not written into the locked verdict; QA reads its standards itself (D21, PROPOSED) |
| 1.4 | 2026-12-25 | D3 and D21 approved by the owner, not in force until the signed build is live; G-10 state |
