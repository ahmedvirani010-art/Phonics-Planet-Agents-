# 09 — Target specification

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.5 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED |
| Sources | package, customization document, QA report ([01](./01-source-material-digestion.md)); repository at `0bd0561` ([02](./02-existing-system-inventory.md)); owner choices of 2026-12-24 ([07](./07-owner-decisions-and-open-questions.md)) |
| Depends on | [11](./11-workflow-operating-model.md), [12](./12-agent-performance-framework.md), [13](./13-decision-authority-matrix.md), [14](./14-cross-agent-knowledge-protocol.md) |
| Unresolved | Q-03 (signature), Q-15 (edition and date), Q-18, Q-26, Q-30 |

This file fixes structure, identifiers, records and access. Stage detail is in 11, rights in 13, knowledge rules in 14.

**Precedence.** If normative files differ: this file for structure, records and access; 11 for stages; 13 for rights; 14 for knowledge. Repository governance files outrank all of them.
 Index: [00](./00-master-index.md).

`Q-` answers are provisional: recommendations used for drafting. Later answers are in [07](./07-owner-decisions-and-open-questions.md). None is the hash-bound approval that issue #46 requires. The hierarchy PRD is [28](./28-agent-hierarchy-prd-v2.1-draft.md), draft 2.1. The Transformation and System Integrity PRDs were not found, so compatibility with them is **Unverified**.

## 1. Hierarchy (Q-03, Q-04; AH-001, AH-002)

```text
owner
└── agent-chief-of-staff                  orchestrator
    ├── agent-product-director            product_director
    │   ├── agent-opportunity-intelligence
    │   ├── agent-customer-intelligence
    │   ├── agent-instructional-intelligence
    │   ├── agent-product-architect
    │   ├── agent-seo-aeo-listing-optimizer
    │   ├── agent-performance-analyst
    │   ├── agent-development              planned
    │   └── agent-content-distribution     planned
    └── agent-independent-qa              independent_qa
```

Independent QA has one reporting line, to the Chief of Staff (CoS). The Director sees its verdicts and has no authority over it. No Transformation Agent.

## 2. Identifier map (AH-003, AH-034)

| Current ID | Target ID | Old ID after switch-over |
|---|---|---|
| `agent-chief-of-staff` | unchanged | - |
| `agent-customer-intelligence` | unchanged | - |
| `agent-product-innovation` | `agent-opportunity-intelligence`, `agent-instructional-intelligence`, `agent-product-architect` | deprecated, still readable |
| `agent-seo-marketplace` | `agent-seo-aeo-listing-optimizer` | deprecated, still readable |
| `agent-aeo-brand-authority` | `agent-seo-aeo-listing-optimizer` | deprecated, still readable |
| `agent-faceless-marketing` | `agent-content-distribution` | deprecated, still readable |
| `skill-educational-quality-assurance` (actor) | `agent-independent-qa` | actor deprecated; skill kept as method |

New: `agent-product-director`, `agent-performance-analyst`, `agent-development` (planned).

## 3. Roles

| Role | Reports to | Status | Mandate |
|---|---|---|---|
| `agent-chief-of-staff` | `owner` | active | Strategy, priority, governance, QA commissioning, acceptance |
| `agent-product-director` | `agent-chief-of-staff` | active | Operational coordination inside an approved initiative |
| `agent-opportunity-intelligence` | `agent-product-director` | active | Screening, commercial case, unit economics |
| `agent-customer-intelligence` | `agent-product-director` | active | Customer evidence, pains, language |
| `agent-instructional-intelligence` | `agent-product-director` | active | Instructional blueprint, word inventory, UFLI map |
| `agent-product-architect` | `agent-product-director` | active | Product specification, bundles, file manifest |
| `agent-seo-aeo-listing-optimizer` | `agent-product-director` | active | Keywords, listing audit and copy, AEO content |
| `agent-performance-analyst` | `agent-product-director` | active | Post-launch analysis |
| `agent-development` | `agent-product-director` | planned | None until activated |
| `agent-content-distribution` | `agent-product-director` | planned | None until activated |
| `agent-independent-qa` | `agent-chief-of-staff` | active | Independent verdicts |

Decision rights: [13](./13-decision-authority-matrix.md).

## 4. Delegation and handoffs (Q-09, Q-10; AH-006 to AH-009)

| From | To | Allowed |
|---|---|---|
| CoS | Director, Independent QA | yes |
| CoS | a Director's specialist (today's rule: the CoS assigns to every agent) | only as a logged fallback when the Director is unavailable |
| Director | its six active specialists | **D3, not in force yet:** yes, inside an initiative the owner approved; limits in 4.1 |
| Director | Independent QA | no; it asks the CoS |
| Specialist | Director or CoS | handoffs only |
| Specialist | specialist | no; the Director relays |
| Independent QA | CoS | verdicts, with their evidence and reports; the Director may read them |
| Anyone | a planned role | no |

### 4.1 Director's assignment right (D3)

**Approved by the owner with these limits on 2026-12-25. Not in force yet. Not an operational permission today.** It starts on the day the signed 11-role build is live, and replaces the 2026-12-15 rule that no agent assigns tasks from that day. **Until then only the Chief of Staff assigns.** Every mention in this set of a Director assigning, tasking, allocating, delegating or reworking through a `TASK` describes that later state.

The approval was given in chat. It is not the signature: the signature in D2 confirms it. "Not in force yet" in this set always means this, for D3 and for D21.

| The Director may | The Director may not |
|---|---|
| assign work to its six **active** direct reports | assign to Independent QA, a planned role, an old role, itself or anyone else |
| do so only inside an initiative the owner approved, within its scope and expiry | change the approved scope, or start or suspend an initiative |
| reorder, pause and return that work | create an agent, or change a role, right or reporting line |
| recommend to the CoS | override a CoS decision, or take a task the CoS has reserved |
| use the existing task, approval, identity and scope controls | approve anything reserved to the owner |

The CoS may stop, reassign or take back any such task at any time. All existing approval controls stay in force. Field limits: `P-1`.

The Director's delegation right needs its own scoped skill, not the orchestrator-only set (AH-006). The keyword feed to Opportunity Intelligence is an optional Director task (AH-010).

## 5. Stage map (Q-07, Q-08; AH-011 to AH-015, AH-040)

Full contracts: [11](./11-workflow-operating-model.md) section 4.

| Label | Stage | Actor | Current code ID |
|---|---|---|---|
| 1 | Preliminary commercial screening | Opportunity Intelligence | none (new) |
| 1 gate | Screening decision | Director | none (new) |
| 1 stop | Stop confirmation | CoS | none (new) |
| 2 | Customer evidence | Customer Intelligence | `1_customer_research` |
| 2b | Commercial case | Opportunity Intelligence | `2_opportunity_assessment` |
| 2 gate | Commercial validation | CoS | `3_commercial_validation` |
| 3A | Instructional design | Instructional Intelligence | none (new) |
| 3B | Product architecture | Product Architect | `4_product_specification` |
| 4 | Accuracy, UFLI and specification QA | Independent QA | `5_independent_educational_qa` |
| 4 gate | Implementation decision | CoS | none (new) |
| 4 approval | Specification approval | Owner | none (new) |
| 5 | Search, AEO and listing draft | SEO-AEO-Listing | `6_seo_assessment`, `7_aeo_assessment` |
| 5b | Build of product files | Owner | none (new) |
| 5b-M | File manifest | Product Architect | none (new) |
| 5c | Final-file QA | Independent QA | none (new) |
| 5d | Listing finalisation | SEO-AEO-Listing | none (new) |
| 8 | Marketing preparation | none in Phase 1 | `8_marketing_preparation` |
| 8b | Listing and claims QA | Independent QA | `8b_gtm_educational_claim_qa` |
| 8b-P | Release package | Director | none (new) |
| 8b-R | Release acceptance QA | Independent QA | none (new) |
| 8c | CoS deliverable acceptance | CoS | `8c_cos_deliverable_qa` |
| 9 | Owner approval | Owner | `9_owner_approval` |
| 10 | Authorised implementation | CoS | `10_authorized_implementation` |
| 11 | Performance review | Performance Analyst | `11_performance_review` |
| 11 gate | Review validation | CoS | none (new) |

- **Owner choice, 2026-12-24:** the commercial screen runs before research. Kept. Version 0.2 also put full validation before research; the revision brief asks for validation after customer evidence, so it moved to the 2 gate.
- All 13 current code IDs keep their meaning and their order. Screening is a new step placed before them. Version 0.3 wrongly put screening on `2_opportunity_assessment`; that ID now names stage 2b (AH-066).
- Each stage has one actor, because the runner signs in one owner per stage (AH-054). The seven added steps are 1 stop, 2b, 4 approval, 5b-M, 5d, 8b-P and 11 gate. They split work already described; they add no new owner approval.
- What the runner cannot do yet: [11](./11-workflow-operating-model.md) section 1.1.
- Phase 1 and Phase 2 each have their own pipeline file, because code refuses a stage whose owner is not active (AH-078). New code IDs: [22](./22-phase-b-workflow-and-qa.md) section 2; naming rule: 11 section 4.
- **Stage 8 is inactive in Phase 1. Stages 8b and 8c remain mandatory. Neither depends on stage 8 outputs. Activation of stage 8 requires separate Phase 2 approval.** The same holds for 8b-R and 9, which must not require its content calendar (AH-011, AH-098).
- No external VA in Phase 1. The customization document and the OD-07 wording say otherwise and need correction (AH-031).

## 6. Record map (AH-021, AH-042, AH-045)

One writer per record. No new memory system, folder family or ID prefix is proposed.

| Output | Record and type | Writer | Folder | Schema today |
|---|---|---|---|---|
| Initiative | `INIT` | CoS | `03 - Active Initiatives` | yes |
| Product task | `TASK` | Director **(D3, not in force yet)**; until then the CoS | `03 - Active Initiatives` | yes; right missing (P-1) |
| Handoff | `HOF` | sender | `03 - Active Initiatives` | yes; route missing (P-3) |
| Screening and commercial case (`OPP`) | `DELIV`, `opportunity_assessment` | Opportunity Intelligence | `09 - Business Deliverables/Opportunity Assessments` | yes; folder right missing (P-4) |
| Customer brief (`PER`, `PAIN`) | `DELIV`, `customer_research` | Customer Intelligence | `09 - Business Deliverables/Customer Research` | yes; folder right missing (P-4) |
| Source evidence, keyword ledger, sales export | `EVD` | the collector; the Performance Analyst for the sales export | `08 - Research and Evidence` | yes |
| Screening stop, commercial decision | `DEC` | CoS; owner if reserved | `05 - Decisions and Approvals/Decision Ledger` | yes |
| Instructional blueprint | `DELIV`, `instructional_blueprint` | Instructional Intelligence | `09 - Business Deliverables/Instructional Blueprints` | **no** (S-2) |
| Product specification (`va_ready_spec`) | `SPEC`, `product_specification` | Product Architect | `09 - Business Deliverables/Product Specifications` | yes |
| Independent verdicts | `QA` | Independent QA | `09 - Business Deliverables/Quality Assurance` | partly (S-3 to S-5) |
| QA evidence and QA reports | `EVD` | Independent QA | `09 - Business Deliverables/Quality Assurance` | yes; folder right missing (P-9) |
| CoS acceptance | `QA`, `deliverable_qa` | CoS | same | yes |
| Listing audit, listing draft, visual brief | `LIST`, `listing_audit` or `listing_draft` | SEO-AEO-Listing | `09 - Business Deliverables/Listing Recommendations` | yes |
| AEO content | `AEO`, `aeo_content` | SEO-AEO-Listing | `09 - Business Deliverables/Marketing Content` | yes |
| Built-file list | `DELIV`, `product_file_manifest` | Product Architect, from the owner's files | `09 - Business Deliverables/File Manifests` | **no** (S-2, S-6) |
| Release package | `DELIV`, `executive_packet` | Director | `09 - Business Deliverables/Release Packages` | yes |
| Approval request and approval | `APR` | CoS queues `pending`; owner approves | `05 - Decisions and Approvals/Owner Approval Queue` | yes |
| Launch facts | `HOF`, with the execution ledger entry | CoS; the enforcer writes the ledger | `03 - Active Initiatives` | yes; bound hashes missing (S-8) |
| Performance review (`EXP`) | `DELIV`, `performance_review` | Performance Analyst | `09 - Business Deliverables/Performance Reviews` | **no** (S-2) |
| Lesson (`LL`) | `OBS` | the observer | `06 - Performance and Learning/Observations` | yes |
| Durable knowledge | `KB` | specialist provisional; CoS validated; owner authoritative | `02 - Shared Business Knowledge` | yes |

The blueprint, assessments and manifests must stay out of `Product Specifications`: code treats every deliverable there as a specification that needs its own QA (AH-046). New subfolders need separate approval for the Drive change.

### 6.0 Three different QA things (AH-096, AH-097)

| Thing | What it is | Who | Can it change? |
|---|---|---|---|
| QA evidence and reports | `EVD` records: test tables, page results, the written report. They inform; they open no gate | Independent QA | by QA, until a verdict cites them; then locked |
| QA verdict | the `QA` record. A gate reads it | Independent QA only | **never**, once issued. Not by QA, the CoS or the owner |
| Deliverable approval | CoS acceptance at 8c; owner `APR` at 4 approval and 9 | CoS; owner | by their own rules. A QA pass is not an approval |

- **Identity-bound:** the verdict names its reviewer, and only that signed-in identity can write it.
- **Version-bound:** it names record ID, version and content hash. Another version needs another verdict.
- **Immutable:** a correction is a new `QA` record under a new ID. It names the old one, and needs a new CoS commission. The old one stays readable.
- **Four separate rights:** create a report; issue a verdict; correct a verdict by a new record; approve a deliverable. Holding one gives none of the others.
- **Built under #69,** not #47. Rules and tests: [23](./23-phase-b-migration-and-tests.md) section 4.2.
- QA writes these only in `Quality Assurance`, plus its own working memory and observations. It never edits the deliverable, reviews its own work or takes an owner-reserved decision.

### 6.1 Schema additions for Phase C

All optional or new enum values. Old records stay valid.

| ID | Schema | Addition |
|---|---|---|
| S-1 | `_base` | the new agent IDs; old IDs stay |
| S-2 | `deliverable` | types `instructional_blueprint`, `product_file_manifest`, `performance_review` |
| S-3 | `quality-review` | review types `curriculum_alignment_qa`, `specification_qa`, `final_file_qa`, `release_acceptance_qa`; version and hash required for all four, as for the two types that need them today |
| S-4 | `quality-review` | reviewed stages `final_files`, `release_package` |
| S-5 | `quality-review` | `ufli_deviations` and `defects` lists of objects; deviation fields in section 6.1.1 |
| S-6 | `deliverable` | `files` list: name, version, SHA-256, page count, who computed it, proof reference |
| S-7 | `task` | reviewer, input references, exclusions, due date, reason. Input references are record IDs. They belong to the brief: the assignee cannot change them (N8 in [25](./25-role-access-matrix.md)) |
| S-8 | `agent-handoff` | `bound_refs` list: record ID, version, hash. Also on `deliverable`, required for an `executive_packet` made after C6 (AH-081); and on `decision`, required for an owner decision on a UFLI deviation (AH-083) |
| S-9 | `quality-review` | verdict value `blocked`: the review could not be done; the reason is required. Every gate treats it as not passed (AH-094) |

#### 6.1.1 UFLI deviation record

One entry per deviation. All fields are required in a new entry. Old records have no list and stay valid. Alignment is not endorsement or affiliation.

| Field | Holds | Rule |
|---|---|---|
| `reference_name`, `reference_edition`, `reference_date` | the reference and its version or date | edition and date open (Q-15) |
| `sequence_or_skill` | the lesson sequence or skill mapped | - |
| `location` | exact page and item | - |
| `expected` | expected sequence | - |
| `actual` | actual sequence | - |
| `category` | `order`, `prerequisite`, `terminology`, `heart_word`, `untaught_pattern`, `other` | proposed list |
| `severity` | `S1` to `S4` (11 section 5.2) | the scale the QA skill already uses |
| `instructional_impact` | effect on the learner | - |
| `rationale` | why the deviation is made | - |
| `mitigation` | correction or mitigation | - |
| `reviewer_disposition` | `accept_with_mitigation` or `correction_required` | set by Independent QA only |
| `owner_approval_status` | always written as `pending` by QA | information only; the gate reads the `DEC`, never this field (G-3) |
| `decision_ref` | an owner `DEC` | **optional.** Absent on a first verdict. Filled only if an approved `DEC` for this deviation already exists when QA issues the verdict, as on a second review. Never added or changed after issue (G-10) |

**How the 4 gate finds the decision (G-3).** It does not look for `decision_ref`. It looks for an approved owner `DEC` whose `bound_refs` names the exact `SPEC`: ID, version and hash. So nobody has to touch the locked verdict.

The same `bound_refs` also names the `QA` verdict that lists the deviations. Otherwise a `DEC` about something else on the same `SPEC`, such as the commercial one, could open the gate (AH-083). After a second review of an unchanged `SPEC`, the new verdict names the earlier `DEC` in `decision_ref`, and only for a deviation that `DEC` already decided. A new deviation needs a new `DEC`.

`correction_required` keeps the 4 gate closed even with a `DEC`.

#### 6.1.2 Language and standards (AH-088, AH-089)

| Rule | Applies to | Checked by |
|---|---|---|
| US English spelling, pronunciation and letter-sound patterns in every product and listing | blueprint, `SPEC`, files, listing | QA-1, QA-4, QA-5 |
| Each objective names the matching US Common Core standard, or says "none" | blueprint, `SPEC` | QA-2 |
| UFLI sets the teaching order. A Common Core gap is reported, not hidden | blueprint | QA-2 |

The standards text and version are cited, never copied from memory. Cite the Common Core State Standards for English Language Arts, 2010, Reading: Foundational Skills (owner, 2026-12-25, Q-34). No claim of certification by either body.

### 6.2 Permission additions for Phase C

Each changes a right and needs owner approval at #46. P-10 takes rights away, except its QA part (D21); the others add them.

| ID | Addition |
|---|---|
| P-1 | **D3, not in force yet.** Director creates and reassigns product `TASK` inside an initiative the owner approved. It creates a task as `pending`. On a task a report holds, it may change the assignee, order, due date, reason, input references and related records, and set `pending`, `in_progress` or `blocked`. Nothing else: not `completed` or `cancelled`, not the objective, deliverables, acceptance criteria or reviewer (AH-084) |
| P-2 | Any `to_agent` may set `accepted`, `rejected` or `needs_revision` on a `HOF` addressed to it, and nothing else |
| P-3 | Handoff routes: specialist and Director, Director and CoS. Independent QA sends no `HOF`; its verdict record is the result |
| P-4 | One writable `09` subfolder per writer, as in the record map |
| P-5 | `agent-independent-qa` takes over the QA skill's write right, limited to `Quality Assurance`, own working memory and observations. What it may write there: section 6.0 |
| P-6 | Working-memory folder, `internal` clearance and default-deny action list for each new role. The write rules, not only the action list, refuse a role that is not `active` (AH-085) |
| P-7 | Learning Commons, read-only, for Instructional Intelligence and Independent QA |
| P-9 | Independent QA creates its own `EVD` (evidence and reports) in `Quality Assurance`. Not in layer `08`, and nowhere else (AH-097) |
| P-10 | **Narrows, does not add.** Need-to-know reads for the Director and the specialists: `own`, `named` and `linked` of [25](./25-role-access-matrix.md) section 1. Replaces read on every layer (D20). One part does add, for Independent QA, and is **D21, not in force yet**: read on `02`, and records its CoS commission names |
| P-8 | Logged CoS fallback delegation to the Director's reports, by `TASK` only. The CoS target list stays limited to its direct reports |

No role gains publishing, spending, pricing, approval or deletion rights. No role needs layer `06` in its `TOOLS.yaml`: observations go through the memory service, which allows them today (probe, [18](./18-review-response-r1.md)).

### 6.3 Gate and engine changes for Phase C

These tighten or complete existing code. None may be left out of the switch. `G-10` repairs a defect in today's code, so **#69 builds it**; #47 only checks it again for the new QA identity.

| ID | Change | Why |
|---|---|---|
| G-1 | Completion, release and recheck code tests all six QA types | today it tests three (AH-053) |
| G-2 | Claims QA is required for every `LIST`, `AEO` and `MKT`, whatever the author declares | an empty claims list skips it today (AH-053) |
| G-3 | The 4 gate and 4 approval refuse a `ufli_deviations` entry marked `correction_required`, or without an approved owner `DEC` that names this `SPEC`, its version and hash in `bound_refs`, and covers the entry (6.1.1). `decision_ref` is not required | AH-052, AH-083, AH-111 |
| G-4 | 8c covers the records in the release package only, and refuses a package whose `bound_refs` omits a current release record, or names one that is archived or not current. Archived records are left out of completion and release checks | AH-046, AH-081, AH-087 |
| G-5 | Only the CoS or owner writes `deliverable_qa` | today the QA actor may also write one; it could block a gate, not pass it |
| G-6 | Resume from verified records, and failure routes | AH-058 |
| G-7 | New workflow IDs, so old and new definitions load together | AH-051 |
| G-8 | Gate code accepts `agent-independent-qa` as QA actor and knows the new stages. A verdict of the old skill counts only for `educational_qa` and `gtm_claim_qa`, and only if dated before the switch | the old actor is written into five places (AH-068); it never did the four new checks (AH-085) |
| G-9 | From the switch on, only the CoS or owner changes an `INIT`. Other roles report by `TASK` and `HOF` | 13 section 3 and 14 section 6 say so; code lets an assigned specialist edit one (AH-082) |
| G-10 | An issued verdict is locked for everyone, the owner included, and so is the `EVD` it cites. A new verdict on an unchanged target counts only if the CoS commissioned it and it names the old one. A gate counts only an issued verdict | on the baseline QA can turn its own `fail` into `pass`, and so can the owner; QA can also file a new `pass` on the same target without naming the `fail` (probes of 2026-12-25, AH-096, AH-103). Built on the branch under #69, not on the baseline |

### 6.4 Where each change goes (AH-068)

**Fact.** Every function below was found in the repository at `0bd0561`. **Recommendation:** Phase B turns each line into a diff and a test. A line missing here blocks approval of Phase C.

| Item | File | Function or table | Change |
|---|---|---|---|
| P-1 | `core/write_policy.py` | `_check_layer` | **D3, not in force yet**: Director may create and reassign product `TASK`, with the field limits of P-1; today only the CoS or owner may |
| P-1 | the shared action table | row `agent-product-director` | **D3, not in force yet**: `delegate_task` |
| P-1 | `integrations/command_centre/gateway.py` | `create_proposed_assignment`, `delegate_authorized_task` | **D3, not in force yet**: check that the assignee is an active direct report and the initiative is approved; today any registered agent is accepted |
| P-1 | `governance/permission-contract.yaml` | layer `03` | **D3, not in force yet**: a Director entry with task creation |
| P-2 | `core/write_policy.py` | `_check_layer`, `check_handoff_route`, `_check_record` | recipient may change `status`, `updated_at`, `record_version` only. All three refuse it today, for the CoS too |
| P-3 | `core/write_policy.py` | `check_handoff_route` | routes through the Director |
| P-4 | `agents/*/TOOLS.yaml` | Drive scope | the scope table in PC-23 |
| P-5 | `governance/permission-contract.yaml` | `qa_skill` | own folder in layer `07` |
| P-1, P-5 | `core/authority_integrity.py`, `governance/agent-registry-policy.yaml` | fixed role names; `contract_limits` | accept `product_director`, with an upper limit for it (AH-076) |
| P-5 | `services/governance_service.py` | `QA_SKILL_ID`, `_may_write` | the new QA ID gets the QA role, not the specialist role |
| P-5 | `core/write_policy.py` | `QA_AGENT`, `_check_layer` | the new ID; own layer `07` folder beside `Quality Assurance` |
| P-6 | new `agent-actions.yaml` in `governance/`; new `agent_actions.py` in `core/`; `services/governance_service.py`, `scripts/governance/enforcer.py` | `AGENT_ACTION_ALLOWLIST`, `AGENT_WORKING_MEMORY_FOLDERS`, `WORKING_MEMORY_FOLDER_BY_AGENT`, `SPECIALIST_AGENT_IDS` | one table replaces both action lists and both folder lists (Q-32); the specialist list gains the new IDs. It returns actions for `active` agents only (AH-075) |
| P-6 | the shared action table | row `agent-customer-intelligence` | `create_deliverable_draft`, so it can store `customer_research` (AH-079) |
| P-6 | `services/memory_taxonomy.py`, `core/identity.py` | `AGENT_MAX_CLASSIFICATION`, principal list | `internal`; new IDs |
| P-6 | `scripts/governance/enforcer.py` | `OWNER_APPROVAL_ACTIONS` | remove retired roles as requesters at C6; add none. The CoS requests |
| P-6, P-5 | `core/write_policy.py` | `check` | refuse every actor that is not `active`, before any other rule |
| P-7 | `governance/agent-registry-policy.yaml` | tool list per level | Learning Commons, read-only |
| P-8 | none | - | no code needed for the record: the CoS may already assign a `TASK` to any registered agent. The reason must be logged |
| G-1, G-2 | `core/write_policy.py` | `check_completion` | six types; claims QA always |
| G-1, G-2 | `scripts/workflow/runner.py` | `_verify_stage_8b_gtm_claim_qa`, `_verify_approved_target`, `_recheck_passed_gates` | same |
| G-3 | `core/component_integrity.py`, `scripts/workflow/runner.py` | `MANDATORY_GATES`, a new check | deviation decisions, bound to the `SPEC`; the 4 gate and 4 approval |
| G-4 | `scripts/workflow/runner.py`, `core/write_policy.py` | `_verify_stage_8c_cos_deliverable_qa`, `split_deliverables` | release package only; archived records left out; contents list checked |
| G-5 | `core/write_policy.py` | `_check_record` | drop the QA actor for `deliverable_qa` |
| G-6 | `scripts/workflow/runner.py` | `run` | resume and failure routes |
| G-8 | `core/workflow_engine.py` | `_validate_mandatory_gates` | QA actor; new gates |
| G-8 | `core/write_policy.py` | `verify_deliverable_qa` | expected reviewer: new ID, or the old skill for its two types and before the switch date |
| G-8 | `integrations/command_centre/gateway.py` | `commission_independent_qa` | assignee |
| G-8 | `scripts/governance/enforcer.py` | `load_registered_agents` | the old skill stays readable. New agents are found from their files |
| G-9 | `core/write_policy.py` | `_check_layer` | refuse an `INIT` edit by any role but the CoS or owner, once the target pipeline is active |
| G-10 (**#69**) | `core/write_policy.py`; `schemas/quality-review.schema.json` | `_check_record`, `verify_deliverable_qa` | refuse any change to an issued `QA` and the `EVD` it cites; re-review rule; count issued verdicts only; a new field for evidence ID, version and hash |
| P-9 | `core/write_policy.py` | `_check_layer`, `DELIVERABLE_FOLDERS`, `split_deliverables` | `EVD` by the QA ID in `Quality Assurance` only; such an `EVD` is not a release deliverable |
| P-10 | `governance/permission-contract.yaml`, `contract_limits` in the registry policy | specialist and Director rows | read stays on `00`, `01`, `02`; the other layers get the record rule |
| P-10 | `services/governance_service.py` | `may_read` | record rule beside the folder rule; shared checkpoints shut |
| P-10 | `core/review_scope.py` | `records_named_for_review` | same idea for tasks and handoffs, with N1 to N8 |
| P-10 | `core/write_policy.py` | `_TASK_BRIEF` | input references added |
| P-10 | `drive_memory.py`, search and context builder | every read path | one shared check, as today for QA |
| P-10 | `governance/permission-contract.yaml`; `core/review_scope.py` | `qa_skill` on `02`; `records_named_for_review` | **D21, not in force yet:** read on `02`; names from the CoS commissioning `TASK` |
| G-1, G-3, G-8 | new `pipeline_profiles.py` in `core/` | - | gates, owners and order for each pipeline, read by engine, validator, runner and write policy; an unknown pipeline gets the strict set |
| all | `scripts/validation/validate_repo.py`, `docs/architecture/system-overview.md` | `PIPELINE`; list of `core/` files | the path of the active pipeline; each new `core/` file must be named (AH-076) |

**The Director and deliverables (AH-069).** The Director accepts or returns the `HOF`, not the deliverable. A deliverable's `accepted`, `revision_requested` and `rejected` status stays with the CoS and owner, and only its author may edit it. So the gateway rule needs no change and the Director gains no write right over other agents' work.

## 7. Approval scope (Q-06; AH-019, AH-036)

| Approval | When | Existing `APR` scope and stage | Covers |
|---|---|---|---|
| Initiative | before stage 1 | `draft_preparation`, `draft_approval` | research, drafting, assignment and QA in scope until expiry |
| Specification | 4 approval | `product_investment`, `production_investment_approval` | stage 5 drafting and the 5b build of that exact version |
| Final package | stage 9 | `live_listing_publish`, `publishing_approval` | the exact listing, which cites the manifest version and hash |
| Owner-gated action | each time | the matching scope | one signed, hash-bound approval per action |

A change of scope or version, or an expired approval, stops the work.

Owner-gated actions are **all** of those in force today, unchanged, plus UFLI deviations:

| From `governance/approval-workflow.yaml` level 3 | From `governance/permission-contract.yaml` |
|---|---|
| `strategic_positioning_or_philosophy_changes` | `financial_expenditure` |
| `significant_product_investment` | `pricing_or_discount_changes` |
| `pricing_discounts_or_paid_spend` | `live_listing_publish_or_edit` |
| `live_listing_publish_or_edit` | `external_social_or_community_post` |
| `external_public_communications` | `protected_memory_modification` |
| `new_paid_tools_or_architecture_changes` | `permanent_file_deletion` |
| `material_educational_ip_compliance_or_brand_risks` | `git_remote_push` |
| `category_c_protected_memory_diffs` | `architecture_or_permission_expansion` |

If those files and this table differ, the files govern. `governance/approval-workflow.yaml` itself needs an update for the new tiers and approval points (AH-063). A UFLI deviation has no `APR` scope; it is an owner-reserved `DEC`.

### 7.1 Use of the UFLI name (Q-15)

**Owner's answer, 2026-12-24:** a factual mention is allowed, with a no-affiliation note and owner approval for each use. The customization document keeps the name out of listing titles and tags. The owner has not changed that, so it stays. The edition and date of the reference are **missing**; until they are supplied, the curriculum and UFLI check (QA-2) cannot pass.

## 8. Skill split (AH-005, AH-032)

`product-opportunity-and-va-specification` serves one role today. It becomes three skills, one holder each. The old skill is deprecated, not deleted, at switch-over.

| | `opportunity-screening-and-commercial-model` | `instructional-blueprint` | `product-specification` |
|---|---|---|---|
| Holder | Opportunity Intelligence | Instructional Intelligence | Product Architect |
| Takes from the old skill | steps 1 to 5 | objectives, prerequisites and inventory of step 6; step 8 | the rest of step 6; steps 7 and 9 |
| May read | catalogue, own `EVD`, customer brief, keyword ledger, owner-approved cost inputs | customer brief, commercial `DEC`, scope and sequence `KB`, Learning Commons | blueprint, commercial `DEC`, customer brief, brand rules |
| Writes | `opportunity_assessment` | `instructional_blueprint` | `SPEC`, `product_file_manifest` |
| May not write | blueprint, `SPEC`, `DEC` | `SPEC`, prices | word lists, targets, UFLI map, `DEC` |
| Returns an error to | Director | Director | Director, for the blueprint's author |

| Shared part | Kept as |
|---|---|
| Synthetic arithmetic check and scoring conventions | one reference file, owned by Opportunity Intelligence |
| Page and item row format, asset rights fields | one reference file, owned by the Product Architect |
| Evidence tagging, handoff | existing shared skills `evidence-validation`, `memory-handoff` |
| Approval packet fields | `decision-proposal`, which stays with the CoS and Customer Intelligence. Other roles put a recommendation in a `HOF` (AH-086) |

Reference files hold method only. They are read-only to other roles, and no role stores results in them. A role that needs to change another role's record returns it through the Director.

## 9. Capability register (Q-19, Q-25; AH-029, AH-030)

| Capability | Class | Holder in Phase 1 |
|---|---|---|
| Intake, priority, briefings, memory custody, pilot assurance | Active | CoS |
| Product coordination and specialist delegation | Active with the CoS | Director: coordination; delegation **(D3, not in force yet)** |
| Research, screening, curriculum design, specification, bundles | Active | product roles |
| Keywords, listing audit and copy, visual and video briefs, AEO questions, citation audit | Active | SEO-AEO-Listing |
| Performance analysis | Active, limited by manual data | Performance Analyst |
| Automated Etsy statistics | Temporarily unavailable | none |
| Faceless video, Pinterest, launch campaigns, email and lead-magnet drafts | Deferred to Phase 2 | none |
| Faceless and child-image check on visual and video briefs | Active | SEO-AEO-Listing applies it; Independent QA checks it (QA-5) |
| AEO-to-marketing alignment | Deferred to Phase 2 | none |
| Teachers Pay Teachers listings | Retained but inactive | none |
| Community answer drafting | Retained but inactive | none |
| Structured-data specifications | Retained but inactive | none |

Nothing is permanently retired. Until switch-over, today's agents keep all of these.

| Capability not active | Owner today | Future owner | Depends on | Interim arrangement | Reactivation needs |
|---|---|---|---|---|---|
| Automated Etsy statistics | none | Performance Analyst | a source that offers them; PR #35 reads shop and listing data only | owner export ([12](./12-agent-performance-framework.md)) | owner approval of a connector; read-only proof |
| Faceless and launch marketing | `agent-faceless-marketing` | `agent-content-distribution` | role activation, stage 8 path test | visual brief from SEO-AEO-Listing; owner does any posting | #46-type approval, T-07 on the Phase 2 path |
| AEO-to-marketing alignment | `agent-aeo-brand-authority` | `agent-content-distribution`, fed by SEO-AEO-Listing | as above | AEO content stays in the listing package | with the marketing role |
| Teachers Pay Teachers | `agent-seo-marketplace` | `agent-seo-aeo-listing-optimizer` | channel decision | existing skill text kept; no tasks issued | owner channel decision, listing rules checked |
| Community answer drafting | `agent-aeo-brand-authority` | `agent-seo-aeo-listing-optimizer` | community rules, posting approval | none; questions are collected only | owner decision, named reviewer |
| Structured-data specifications | `agent-aeo-brand-authority` | `agent-seo-aeo-listing-optimizer` | a site the owner controls | none | owner confirms a site exists |

Review date for each: the Phase 1 release decision (E4), unless the owner sets a calendar date (Q-25). `faceless-marketing-campaigns` stays, under a dated integrity exception.

## 10. Responsibility transfers

Effective version: the one the owner approves. Nothing is effective now.

| Duty | Now | Proposed |
|---|---|---|
| Delegate specialist tasks | CoS | Director **(D3, not in force yet)** |
| Coordinate product stages | CoS | Director; any step that needs a `TASK` starts with D3 |
| Commercial screening and case | Product Innovation | Opportunity Intelligence |
| Commercial validation | Product Innovation, CoS review | Director recommends, CoS decides |
| Instructional design | Product Innovation | Instructional Intelligence |
| Product specification | Product Innovation | Product Architect |
| Search, AEO and listing drafts | SEO and AEO agents | SEO-AEO-Listing |
| Post-launch analysis | CoS | Performance Analyst drafts, CoS validates |
| Independent verdicts | QA skill | Independent QA agent, same method |
| Faceless marketing | Faceless Marketing | none in Phase 1 |

Inputs, outputs, reviewer and escalation for each: [11](./11-workflow-operating-model.md).

## 11. Scope and exclusions

In scope: hierarchy, roles, identifiers, routes, stages, records, approvals, agent access.

Excluded: any Transformation Agent; rebuilding the memory platform; defects tracked in #69; activating the planned roles; external publishing or connectors (PR #35 is separate); Drive clean-up.

## 12. Differences from the earlier draft (0.2.1, `claude/elegant-tesla-a0tgu9`)

That draft is unapproved and predates the package.

| Topic | Draft 0.2.1 | This draft |
|---|---|---|
| New agents | Product Director only | six new active, one merged from two, two planned |
| QA | skill | agent using the skill |
| Production | human VA at 5b | owner at 5b |
| SEO and AEO | two agents | one |
| Marketing | active | planned |
| Performance | new skill, used by the Director | Analyst role |
| Level name | `director` | `product_director` |

## 13. Rollback and approval

Rollback: [05](./05-agent-and-component-migration-matrix.md) section 7. Approval: one hash list covering the normative documents, kept in [17](./17-implementation-readiness-assessment.md) so that signing does not change an approved file (AH-044, Q-28).

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first draft |
| 0.2 | 2026-12-24 | self-review fixes, owner stage-order choice |
| 0.3 | 2026-12-24 | screening split from validation; record map; skill split; capability classes; detail moved to 11 to 14 |
| 0.4 | 2026-12-24 | review R1: one actor per stage, code IDs kept, S-8, G-1 to G-7, wider P-2, no QA handoff, precedence rule moved here |
| 0.5 | 2026-12-24 | review R2: code map (6.4), G-8, P-8 narrowed, Director answers handoffs only, faceless check |
| 0.6 | 2026-12-24 | Phase B: one action table, wider code map, `bound_refs` on the package, two pipeline files, UFLI naming rule |
| 0.7 | 2026-12-24 | check of Phase B: G-9; limits on P-1, P-6, G-3, G-4 and G-8; wider S-8; two skills not extended |
| 0.8 | 2026-12-24 | UFLI deviation record widened to the full field list (6.1.1); G-3 follows |
| 0.9 | 2026-12-25 | comparison with the PRD and the customization note: S-9; US English and Common Core rules (6.1.2) |
| 1.0 | 2026-12-25 | severity S1 to S4; Common Core ELA 2010; D11 to D13 settled |
| 1.1 | 2026-12-25 | D3 limits (4.1, PROPOSED); stage 8 wording; QA evidence, verdict and approval kept apart (6.0); P-9, G-10; stale PRD note corrected |
| 1.2 | 2026-12-25 | D3 is not an operational permission; G-10 built under #69, with its evidence field; four QA rights |
| 1.3 | 2026-12-25 | P-10: need-to-know reads (D20); input references belong to the brief (S-7) |
| 1.4 | 2026-12-25 | `decision_ref` optional and never filled later; how G-3 finds the decision; D3 marked at every delegation line; D21 PROPOSED |
| 1.5 | 2026-12-25 | D3 and D21 approved by the owner, not in force until the signed build is live; G-10 state |
