# 11 — Workflow operating model

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.1 |
| Revision date | 2026-12-24 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED |
| Sources | `workflows/end-to-end-product-pipeline.yaml`, `core/workflow_engine.py`, `scripts/workflow/runner.py`, `core/write_policy.py`, `schemas/` at `0bd0561`; package `WORKFLOWS.yaml` files; QA report section 4 |
| Depends on | [09](./09-target-specification.md) records and permissions; [13](./13-decision-authority-matrix.md) rights |
| Unresolved | Q-15, Q-16, Q-22, Q-23, Q-24 |

Index: [00](./00-master-index.md). Everything here is a recommendation awaiting approval unless marked as a fact. "New" skills and `S-` or `P-` items do not exist yet.

## 1. Workflow catalogue

| ID | Workflow | Owner | Trigger | Output | Gate or approver |
|---|---|---|---|---|---|
| WF-01 | Owner instruction intake and triage | CoS | `INST` or idea | `INIT` or a reasoned refusal | owner approves the initiative |
| WF-02 | Product pipeline, stages 1 to 10 | Director coordinates; stage owners below | approved `INIT` | release package, `APR` | CoS and owner gates |
| WF-03 | Independent QA, QA-1 to QA-6 | Independent QA | CoS commission | `QA` | CoS commissions; verdict is QA's alone |
| WF-04 | Rework | Director routes | returned `HOF` or failed `QA` | new record version | rule W-1 or W-2 |
| WF-05 | Escalation | whoever finds it | rule W-3 | `HOF` or `owner_action_required` | CoS, then owner |
| WF-06 | Performance review, stage 11 | Performance Analyst | owner export and review date | `performance_review`, `OBS` | CoS validates |
| WF-07 | Knowledge promotion | CoS | eligible `OBS` | `KB` | CoS or owner ([14](./14-cross-agent-knowledge-protocol.md)) |
| WF-08 | Bundle and series proposal | Product Architect | Director `TASK` | `SPEC` draft for the bundle | enters WF-02 at the 2 gate |
| WF-09 | Listing audit of a live product | SEO-AEO-Listing | Director `TASK` | `listing_audit` | any live edit needs its own `APR` |
| WF-10 | Daily reconciliation, weekly review, midweek approvals, monthly audit | CoS | calendar | `BRIEF`, updated records | as today |
| WF-11 | CoS fallback delegation | CoS | Director unavailable past the next daily reconciliation | `TASK` with the reason logged | CoS |
| WF-12 | Pilot assurance | CoS | owner authorisation | evidence report | owner |

The repository has no scheduler or dispatcher (fact). A host or person starts each step.

SEO, AEO and listing work share one agent in stage 5 but stay three separately testable parts (#46): keyword ledger (`EVD`), AEO content (`AEO`), listing draft (`LIST`). Each has its own record, check and rework.

## 2. Common rules

| ID | Rule |
|---|---|
| W-1 Rework | Return with named defects. The author issues a new version. After two rounds on the same defect, escalate to the CoS. Two is an assumption |
| W-2 QA rework | The author fixes, never the reviewer. A new version needs every check of that stage again. An old verdict never carries over |
| W-3 Escalation | Specialist to Director; Director to CoS; CoS to owner. Independent QA goes straight to the CoS. Anyone may go to the CoS about a safety, IP or approval breach |
| W-4 Binding | Every handoff names record ID, version and hash. A mismatch stops the stage |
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
| Score | shown for order of work only; unknown weight stated; thresholds not applied | full 0 to 5 score; today's thresholds apply |
| Outcomes | advance, hold, stop | build, pilot, reposition, do not build |
| Decided by | Director; CoS for a stop | CoS on the Director's recommendation; owner if reserved |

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
- Downside, base and upside scenarios with the source of each input.
- Build hours and the owner's time shown separately from cash.
- A free-substitute answer: why someone would still pay.
- A cheapest test, an exit test and a reversal condition.

### 3.4 Rejection and reconsideration

| Outcome | Record | Reopens when |
|---|---|---|
| Hold | Director's `HOF` with condition and date | the condition is met or the date arrives |
| Stop at screening | CoS `DEC` with `reconsideration_triggers` | new evidence removes the disqualifier, or the owner asks |
| Do not build at validation | CoS `DEC` with reasons and unknown weight | a named trigger, or new customer evidence |

The CoS reviews holds and stops each month in WF-10, to catch wrong early rejections.

## 4. Stage contracts

`HOF` routes go through the Director. "Permitted" means at most these; the default is deny.

### Stage 1 — Preliminary commercial screening

| Field | Contract |
|---|---|
| Trigger | Director `TASK` inside an approved `INIT` |
| Responsible | `agent-opportunity-intelligence` |
| Required inputs | idea or gap; catalogue; public comparables. Optional: keyword ledger |
| Input validation | `INIT` approved and unexpired; not a duplicate of a live product or an open `OPP` |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `opportunity-screening-and-commercial-model` (new); read-only Etsy pages and web |
| Required output | screening section of `opportunity_assessment`: criteria table (section 3), known and unknown weight, recommendation advance, hold or stop |
| Output schema | `deliverable`, `opportunity_assessment` |
| Evidence requirements | each known rating cites an `EVD` or a catalogue record; unknown is written as unknown |
| Acceptance criteria | every criterion rated or marked unknown; no total compared with the build thresholds |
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
| Responsible | `agent-product-director`; `agent-chief-of-staff` confirms a stop |
| Required inputs | screening section; open hard disqualifiers |
| Input validation | assessment version matches the `HOF` |
| Permitted skills and tools | `memory-retrieval`, `memory-handoff`; CoS: `decision-proposal` |
| Required output | advance or hold: `HOF` stating the reason. Stop: `DEC` |
| Output schema | `agent-handoff`; `decision` |
| Evidence requirements | a stop cites direct evidence for one hard disqualifier (section 3) |
| Acceptance criteria | outcome is one of three; a hold names its reopening condition and date |
| Failure conditions | Director records a stop alone; stop rests on an unknown |
| Retry and rework | CoS rejects an unsupported stop; it becomes a hold or advance |
| Authorised next stage | 2 on advance; none on hold or stop |
| Handoff | `HOF` to Customer Intelligence through a new `TASK`; stop goes to the CoS |
| Approval | CoS for a stop. The owner may reopen any stop |
| Record creation and ownership | Director owns the `HOF`; CoS owns the `DEC` |

### Stage 2 — Customer evidence

| Field | Contract |
|---|---|
| Trigger | Director `TASK` after advance |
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
| Authorised next stage | 2 gate |
| Handoff | `HOF` to the Director |
| Approval | none |
| Record creation and ownership | Customer Intelligence creates and owns the brief and its `EVD` |

### Stage 2 gate — Commercial validation

| Field | Contract |
|---|---|
| Trigger | accepted stage 2 brief |
| Responsible | `agent-opportunity-intelligence` updates the case; `agent-product-director` recommends; `agent-chief-of-staff` decides |
| Required inputs | new version of `opportunity_assessment` with scenarios and full score; customer brief |
| Input validation | assessment cites the brief's version; cost inputs are owner-approved or marked hypothetical |
| Permitted skills and tools | `opportunity-screening-and-commercial-model` (new), `evidence-validation`, `decision-proposal` |
| Required output | validated case and `DEC`: build, pilot, reposition or do not build |
| Output schema | `deliverable`, `opportunity_assessment`; `decision` |
| Evidence requirements | section 3 minimum evidence met; unknown weight stated |
| Acceptance criteria | downside case shown; free substitutes addressed; reversal condition and review date set |
| Failure conditions | Director's recommendation used as the decision; missing customer evidence; rejection without a reopening condition |
| Retry and rework | back to 1 or 2 for named gaps; W-1 |
| Authorised next stage | 3A on build or pilot |
| Handoff | `HOF` to Instructional Intelligence through a `TASK` |
| Approval | CoS. Owner if significant investment, pricing or strategy is involved |
| Record creation and ownership | Opportunity Intelligence owns the assessment; CoS owns the `DEC` |

### Stage 3A — Instructional design

| Field | Contract |
|---|---|
| Trigger | approved commercial `DEC` and Director `TASK` |
| Responsible | `agent-instructional-intelligence` |
| Required inputs | customer brief; `DEC`; scope-and-sequence `KB`; UFLI reference named in Q-15 |
| Input validation | `DEC` approved and current; reference edition recorded |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `instructional-blueprint` (new); Learning Commons read-only (P-7) |
| Required output | `instructional_blueprint`: objective, prerequisites, taught patterns, word and sentence inventory, heart words, adult script, UFLI map with declared deviations |
| Output schema | `deliverable`, `instructional_blueprint` (S-2) |
| Evidence requirements | every item mapped to a taught pattern; originality statement; reference cited, not copied |
| Acceptance criteria | no untaught pattern outside the heart-word list; every deviation declared |
| Failure conditions | undeclared deviation; copied curriculum text; picture-guessing prompts |
| Retry and rework | W-1. After a stage 4 failure the author issues a new version |
| Authorised next stage | 3B |
| Handoff | `HOF` naming blueprint version and hash, to the Director, who tasks the Product Architect |
| Approval | none |
| Record creation and ownership | Instructional Intelligence creates and owns the blueprint. It is locked by version, not by file permission |

### Stage 3B — Product architecture

| Field | Contract |
|---|---|
| Trigger | Director `TASK` citing a blueprint version |
| Responsible | `agent-product-architect` |
| Required inputs | blueprint; `DEC`; customer brief; brand and print rules; reusable assets |
| Input validation | blueprint version and hash match the `HOF` |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `product-specification` (new) |
| Required output | `SPEC`: page table, exact content, answer key, asset rights, file list, price corridor as a draft |
| Output schema | `deliverable`, `product_specification` |
| Evidence requirements | cites blueprint version; rights evidence per asset; reuse stated |
| Acceptance criteria | no blank content; every question has one key or rubric; file list equals page table |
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
| Handoff | verdicts to the CoS; Director may read |
| Approval | none to issue a verdict |
| Record creation and ownership | Independent QA creates and owns each `QA` |

### Stage 4 gate — Implementation decision and specification approval

| Field | Contract |
|---|---|
| Trigger | three passes on one `SPEC` version |
| Responsible | `agent-chief-of-staff` decides; `owner` approves |
| Required inputs | `SPEC`, three `QA`, commercial `DEC`, deviation list |
| Input validation | hashes current; each deviation has an owner `DEC` |
| Permitted skills and tools | `decision-proposal`, `approval-verification` |
| Required output | CoS `DEC`; signed `APR` for the exact `SPEC` hash |
| Output schema | `decision`; `approval` (`product_investment`) |
| Evidence requirements | approval packet has the eight governance fields |
| Acceptance criteria | signature valid; target ID, version and hash match; not expired |
| Failure conditions | missing, stale or unsigned approval; undecided deviation |
| Retry and rework | rejected: back to 3A or 3B with reasons, or a stop `DEC`. Expired: new request |
| Authorised next stage | 5 and 5b |
| Handoff | `HOF` to the Director |
| Approval | **CoS, then owner.** Mandatory |
| Record creation and ownership | CoS owns the `DEC` and queues the pending `APR`; the owner signs |

### Stage 5 — Search, AEO and listing draft

| Field | Contract |
|---|---|
| Trigger | specification `APR` and Director `TASK` |
| Responsible | `agent-seo-aeo-listing-optimizer` |
| Required inputs | approved `SPEC`; customer brief; `QA` claim limits; keyword ledger |
| Input validation | `APR` and `SPEC` hash current |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `marketplace-listing-optimization`; `aeo-community-authority` when educational questions are relevant; read-only Etsy pages |
| Required output | `listing_draft` with title, tags, description, visual brief; optional `aeo_content`; audit for existing listings |
| Output schema | `deliverable` (`LIST`, `AEO`) |
| Evidence requirements | keywords cite the ledger; each educational claim listed in `introduced_educational_claims` |
| Acceptance criteria | claims within the `SPEC`; UFLI rule of Q-15 followed; AI and digital-delivery disclosures present |
| Failure conditions | live edit; claim not in the `SPEC`; undeclared claim field |
| Retry and rework | W-1. After 5c the author updates the draft to cite the manifest version and hash |
| Authorised next stage | 8b, once 5c has passed |
| Handoff | `HOF` to the Director |
| Approval | specification `APR` must exist. No live edit |
| Record creation and ownership | SEO-AEO-Listing creates and owns `LIST` and `AEO` |

### Stage 5b — Build of product files

| Field | Contract |
|---|---|
| Trigger | specification `APR` |
| Responsible | `owner` (Q-16); `agent-product-architect` records the files |
| Required inputs | approved `SPEC`; brand assets |
| Input validation | builder uses the approved version |
| Permitted skills and tools | owner's design tools; `product-specification` (new) for the file list. No agent build tool in Phase 1 |
| Required output | product files; `product_file_manifest` |
| Output schema | `deliverable`, `product_file_manifest` (S-2, S-6) |
| Evidence requirements | name, version, page count and SHA-256 per file; who computed the hash |
| Acceptance criteria | files match the `SPEC` file list; hashes recorded from the final files |
| Failure conditions | file changed after hashing; undeclared departure from the `SPEC` |
| Retry and rework | a needed `SPEC` change returns to 3B and repeats 4 and the 4 gate |
| Authorised next stage | 5c |
| Handoff | manifest `HOF` to the Director, who asks the CoS to commission QA |
| Approval | covered by the specification `APR`. Paid help needs its own `APR` |
| Record creation and ownership | Owner makes the files; Product Architect creates and owns the manifest |

### Stage 5c — Final-file QA

| Field | Contract |
|---|---|
| Trigger | CoS commissioning `TASK` |
| Responsible | `agent-independent-qa` |
| Required inputs | the files; manifest; approved `SPEC` |
| Input validation | recomputed hashes equal the manifest |
| Permitted skills and tools | `educational-quality-assurance`, `evidence-validation` |
| Required output | QA-4 verdict on the manifest |
| Output schema | `quality-review`, `final_file_qa` (S-3, S-4) |
| Evidence requirements | page-by-page result; print test result or a stated gap |
| Acceptance criteria | files match the `SPEC`; no blocking defect; opens and prints as specified |
| Failure conditions | hash mismatch; missing file; content differs from the `SPEC` |
| Retry and rework | W-2: back to 5b; new manifest version; full retest |
| Authorised next stage | 8b |
| Handoff | verdict to the CoS; Director may read |
| Approval | none to issue a verdict |
| Record creation and ownership | Independent QA creates and owns the `QA` |

### Stage 8 — Marketing preparation

| Field | Contract |
|---|---|
| Trigger | none in Phase 1. In Phase 2, a Director `TASK` after activation |
| Responsible | none in Phase 1; `agent-content-distribution` after activation |
| Required inputs | listing draft and visual brief |
| Input validation | role is active; otherwise the task is refused |
| Permitted skills and tools | `faceless-marketing-campaigns`, after activation |
| Required output | campaign drafts and calendar |
| Output schema | `deliverable`, `marketing_campaign` |
| Evidence requirements | each claim traced to the `SPEC` |
| Acceptance criteria | faceless and child-safety rules met; nothing posted |
| Failure conditions | any task issued while the role is planned |
| Retry and rework | W-1 after activation |
| Authorised next stage | 8b |
| Handoff | `HOF` to the Director |
| Approval | owner approval to activate; every post needs its own `APR` |
| Record creation and ownership | Content Distribution, after activation |

### Stage 8b — Listing and claims QA

| Field | Contract |
|---|---|
| Trigger | CoS commissioning `TASK` after 5c passes |
| Responsible | `agent-independent-qa` |
| Required inputs | `LIST` and `AEO` records; `SPEC`; manifest; QA-1 to QA-4 |
| Input validation | listing cites the passed manifest version and hash |
| Permitted skills and tools | `educational-quality-assurance`, `evidence-validation` |
| Required output | QA-5 verdict per record that makes educational or marketing claims |
| Output schema | `quality-review`, `gtm_claim_qa` |
| Evidence requirements | claim table: claim, source, result |
| Acceptance criteria | every claim matches the `SPEC` and files; UFLI rule followed; page counts exact |
| Failure conditions | unsupported claim; outcome promise; count mismatch |
| Retry and rework | W-2: back to stage 5 |
| Authorised next stage | 8b-R |
| Handoff | verdict to the CoS; Director may read |
| Approval | none to issue a verdict |
| Record creation and ownership | Independent QA creates and owns the `QA` |

### Stage 8b-R — Release acceptance QA

| Field | Contract |
|---|---|
| Trigger | CoS commissioning `TASK` on the Director's release package |
| Responsible | `agent-independent-qa`; Director prepares the package |
| Required inputs | `executive_packet` listing every record ID, version, hash and verdict |
| Input validation | all listed hashes recomputed |
| Permitted skills and tools | `evidence-validation`, `memory-retrieval` |
| Required output | QA-6 verdict on the package |
| Output schema | `quality-review`, `release_acceptance_qa` (S-3, S-4) |
| Evidence requirements | table of verdict against current hash |
| Acceptance criteria | QA-1 to QA-5 pass on current versions; no open blocking or major defect; deviations decided |
| Failure conditions | stale or missing verdict; record outside the package |
| Retry and rework | W-2: the failed check repeats, then this one |
| Authorised next stage | 8c |
| Handoff | verdict to the CoS; Director may read |
| Approval | none to issue a verdict |
| Record creation and ownership | Director owns the package; Independent QA owns the `QA` |

### Stage 8c — CoS deliverable acceptance

| Field | Contract |
|---|---|
| Trigger | QA-6 pass |
| Responsible | `agent-chief-of-staff` |
| Required inputs | release package; listing; `QA` records |
| Input validation | CoS did not author the content |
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
| Permitted skills and tools | `decision-proposal`, `approval-verification` (CoS, to prepare) |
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
| Responsible | `agent-chief-of-staff` coordinates; the owner performs the live action |
| Required inputs | `APR`; exact listing and files |
| Input validation | scope, version, hash, expiry and single use rechecked |
| Permitted skills and tools | `approval-verification`; `GovernanceEnforcer.reserve_execution` |
| Required output | execution entry; launch record |
| Output schema | execution ledger entry (written by the enforcer) |
| Evidence requirements | what was published, when, from which hash |
| Acceptance criteria | live result equals the approved content |
| Failure conditions | any mismatch or missing approval halts the step |
| Retry and rework | no silent retry; `owner_action_required` |
| Authorised next stage | 11 |
| Handoff | `HOF` with launch facts to the Director |
| Approval | **Owner**, by the stage 9 `APR`, one per action |
| Record creation and ownership | the enforcer writes the ledger; CoS writes the `HOF` |

### Stage 11 — Performance review

| Field | Contract |
|---|---|
| Trigger | review date reached and owner export received |
| Responsible | `agent-performance-analyst`; CoS validates |
| Required inputs | owner export; launch record; assessment forecast |
| Input validation | export checks of [12](./12-agent-performance-framework.md) section 3 |
| Permitted skills and tools | `memory-retrieval`, `evidence-validation`, `memory-handoff`; `performance-review-method` (new) |
| Required output | `performance_review`; `OBS` per finding; feedback `HOF` |
| Output schema | `deliverable`, `performance_review` (S-2); `observation` |
| Evidence requirements | every figure traced to an export field; sample size and gaps stated |
| Acceptance criteria | observed, estimated and unknown kept apart; no causal claim without a valid test |
| Failure conditions | figure without a source; unknown shown as zero; KPI target invented |
| Retry and rework | W-1. Missing data: publish the review as incomplete with the gap named |
| Authorised next stage | 1 or 2 gate through a new `TASK`; or close |
| Handoff | `HOF` to the Director; `OBS` to the promotion route ([14](./14-cross-agent-knowledge-protocol.md)) |
| Approval | CoS for validated knowledge; owner for authoritative |
| Record creation and ownership | Performance Analyst owns the review; CoS owns validation |

## 5. Independent QA workflows (AH-015 to AH-017, AH-027, AH-028, AH-041)

**Facts.** The schema has three review types: `educational_qa`, `deliverable_qa`, `gtm_claim_qa`. The gate reads only the latest verdict of a type for a record. Two checks sharing one type would let a later pass hide an earlier fail, so each check below has its own type. QA-1 keeps `educational_qa`, so old verdicts stay valid.

| | QA-1 | QA-2 | QA-3 | QA-4 | QA-5 | QA-6 |
|---|---|---|---|---|---|---|
| Name | Instructional accuracy | Curriculum and UFLI alignment | Product specification | Final file and deliverable | Listing and marketing claims | Release acceptance |
| Stage | 4 | 4 | 4 | 5c | 8b | 8b-R |
| Review type | `educational_qa` | `curriculum_alignment_qa` (S-3) | `specification_qa` (S-3) | `final_file_qa` (S-3) | `gtm_claim_qa` | `release_acceptance_qa` (S-3) |
| Target | `SPEC` | `SPEC` | `SPEC` | file manifest | each `LIST`, `AEO` with claims | release package |
| Scope | decodability, answer keys, scripts, no picture guessing | order, terms and prerequisites against the fixed UFLI reference | completeness, rights, buildability, file list | the built files against the `SPEC` | every claim, count, age range, disclosure | all verdicts current and complete |
| Inputs | `SPEC`, blueprint, scope `KB` | the same, UFLI reference (Q-15) | `SPEC`, brand and print rules | files, manifest, `SPEC` | listing, `SPEC`, manifest | package, every `QA` |
| Evidence | result per word, sentence and answer | reference location per skill; deviation list | page-by-page result; rights per asset | recomputed hashes; page results; print test or stated gap | claim, source, result | verdict and current hash, side by side |
| Accepted when | no untaught pattern outside heart words; every key correct | each skill matches or has a declared deviation | no blank content; file list equals page table | hashes match; content equals `SPEC` | every claim supported; UFLI naming rule met | QA-1 to QA-5 pass on current versions |
| Fail returns to | 3A or 3B | 3A | 3B | 5b | 5 | the stage that failed |

### 5.1 Rules for all six

| Topic | Rule |
|---|---|
| Reviewer authority | `agent-independent-qa` alone issues verdicts. It may not edit the work |
| Commissioning | CoS only. The Director may ask. A Director `TASK` to QA is refused |
| Independence | The reviewer wrote no part of the target. The CoS may ask for a second reviewer or a person; the Director may not choose one |
| Verdict | `pass`, `fail`, `needs_revision` |
| Dispute | The author gives evidence to the CoS. The CoS may order a new review. It may not change a verdict |
| Binding | record ID, version and content hash, as code requires today |
| Retest | rule W-2; QA-6 repeats after any other retest |
| UFLI deviation | listed in `ufli_deviations` (S-5): location, difference, reason, risk. Each needs an owner `DEC`, even on a pass |
| Limit | QA-1 to QA-6 are model reviews. They do not replace the human reviewer of #45 and #49 |

### 5.2 Defect severity

| Severity | Meaning | Effect |
|---|---|---|
| Blocking | wrong teaching content, wrong answer, rights problem, safety problem, false claim | verdict `fail` |
| Major | missing content, mismatch with the `SPEC` or files, undeclared deviation | verdict `needs_revision` |
| Minor | wording or layout that misleads no one | may pass; listed for the author |

Today a `pass` with an entry in `blocking_issues` is invalid (fact). Severity needs the `defects` list (S-5).

### 5.3 Checklists

- **QA-1:** learner stage and prerequisites stated; every target word decodable; heart words listed; each answer solved independently; script models before asking; error correction clear; no picture guessing.
- **QA-2:** reference edition and date recorded; skill order compared; terms compared; every difference declared; no copied passage; no claim of endorsement.
- **QA-3:** blueprint version cited; exact content on every page; one key or rubric per question; rights per asset; page table equals file list; print size and margins stated.
- **QA-4:** all files present; hashes recomputed; page counts; content against `SPEC`; answer keys in place; fonts and images render; low-ink print; no leftover placeholder.
- **QA-5:** title, tags, description and visual brief read; each claim sourced; counts and sizes exact; age or grade supported; disclosures present; UFLI rule; no outcome promise.
- **QA-6:** every record in the package has a current hash; every required verdict exists and passes; deviations decided; approvals unexpired; open minor defects listed for the owner.

## 6. Checks that must hold

- Every stage has one responsible role and one writer per record.
- No planned role appears as responsible in Phase 1.
- Each gate names an approver.
- Stage order here equals [09](./09-target-specification.md) section 5.

Results: [16](./16-cross-document-consistency-report.md).

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
