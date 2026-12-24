# 09 — Target specification (draft)

**Owner:** business owner.

**PROPOSED. NOT APPROVED. NOT IMPLEMENTED.** Version 0.2, 2026-12-24. Code baseline `feat/cos-baseline` @ `0bd0561`.
Set: [01](./01-source-material-digestion.md) · [02](./02-existing-system-inventory.md) · [03](./03-current-vs-target-comparison.md) · [04](./04-consistency-and-conflict-register.md) · [05](./05-agent-and-component-migration-matrix.md) · [06](./06-integration-roadmap.md) · [07](./07-owner-decisions-and-open-questions.md) · [08](./08-source-and-evidence-index.md) · [10](./10-package-corrections.md)

`Q-` answers marked here are **provisional**: recommendations the owner accepted for drafting. They are not the hash-bound approval that issue #46 requires.
The Hierarchy and Transformation PRDs were waived (Q-01), so compatibility with them is **Unverified**.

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

Independent QA has one reporting line, to the Chief of Staff. The Product Director may see its reports and has no authority over it (Q-05; AH-016). No Transformation Agent.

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

| Role | Decides | Writes | Must not |
|---|---|---|---|
| Owner | Every owner-gated action in section 7; each specification after QA | `APR` | - |
| Chief of Staff | Priority, QA commissioning, implementation decision, commercial acceptance, knowledge promotion | `INIT`, `TASK`, `KB`, deliverable `QA` | approve owner-gated actions |
| Product Director | Sequencing and rework inside an approved initiative; commercial validation for acceptance | `TASK` (approved initiatives only), commercial `DEC`, `HOF` | commission, alter or waive QA; promote knowledge; accept its own validation; spend, price, publish |
| Opportunity Intelligence | Recommends advance or stop | `OPP`, `HOF` | approve its own recommendation |
| Customer Intelligence | Recommends | `PER`, `PAIN`, `EVD`, `HOF` | broad research before triage without a task |
| Instructional Intelligence | Locks the instructional inventory, subject to QA | instructional blueprint in a `HOF` | write the product specification; self-review |
| Product Architect | Drafts structure, bundle and price proposal | `va_ready_spec`, `HOF` | set prices; self-review |
| SEO-AEO-Listing Optimizer | Drafts | `listing_audit`, `optimized_listing_draft`, `mockup_and_video_brief`, `AEO`, `authority_drafts`, keyword ledger, `HOF` | edit live listings; post externally |
| Performance Analyst | Drafts findings | `EXP` and `LL` drafts, `HOF` | promote knowledge; state unknown figures as fact |
| Independent QA | Pass, fail or needs-revision | educational and claim `QA` | review work it authored; edit the work under review |
| Development, Content Distribution | nothing while planned | nothing | take any task, stage or handoff |

One writer per output (AH-032). The three product roles share folders, never a record.

## 4. Delegation and handoffs (Q-09, Q-10; AH-006 to AH-009)

| From | To | Allowed |
|---|---|---|
| Chief of Staff | Director, Independent QA | yes |
| Chief of Staff | a Director's specialist | only as a logged fallback when the Director is unavailable |
| Director | its six active specialists | tasks and handoffs, inside an approved initiative |
| Specialist | Director or Chief of Staff | handoffs |
| Specialist | specialist | **no**; the Director relays |
| Independent QA | Chief of Staff | verdicts; the Director receives visibility only |
| Anyone | a planned role | no |

The keyword feed to Opportunity Intelligence is a Director task, optional for scoring (AH-010).
The Director's delegation right needs its own scoped skill, not the orchestrator-only set (AH-006).

## 5. Stage map (Q-07, Q-08; AH-011 to AH-015)

| Label | Stage | Owner | Current code ID | Gate |
|---|---|---|---|---|
| 1 | Commercial and build-time triage | Opportunity Intelligence | `2_opportunity_assessment` | conservative scoring |
| 1 gate | Commercial validation | Director; Chief of Staff accepts | `3_commercial_validation` | Chief of Staff acceptance; weak concepts stop |
| 2 | Targeted customer pain | Customer Intelligence | `1_customer_research` | evidence and duplicate check |
| 3A | Instructional design | Instructional Intelligence | none (new) | inventory locked |
| 3B | Product architecture | Product Architect | `4_product_specification` | specification complete |
| 4 | Educational and UFLI QA | Independent QA | `5_independent_educational_qa` | mandatory pass; fail returns to 3A or 3B |
| 4 gate | Implementation decision and specification approval | Chief of Staff decides; owner approves | none (new) | signed approval of the exact specification hash; blocks 5 |
| 5 | SEO, AEO and listing draft | SEO-AEO-Listing | `6_seo_assessment`, `7_aeo_assessment` | no live edit |
| 5b | Build of product files | Owner (Q-16) | none (new) | files, versions and hashes recorded |
| 5c | Final-file QA | Independent QA | none (new) | mandatory pass; fail returns to 5b |
| 8 | Marketing preparation | Content Distribution | `8_marketing_preparation` | Phase 2 only; optional |
| 8b | Claim QA | Independent QA | `8b_gtm_educational_claim_qa` | mandatory pass on claims |
| 8c | Deliverable QA | Chief of Staff | `8c_cos_deliverable_qa` | completeness |
| 9 | Owner approval | Owner | `9_owner_approval` | signed approval |
| 10 | Authorized implementation | Chief of Staff | `10_authorized_implementation` | verify scope, version, expiry |
| 11 | Performance review | Analyst drafts; Chief of Staff validates | `11_performance_review` | correlation is not causation |

- Stage names and labels may change; existing code IDs are kept where the meaning is unchanged.
- In Phase 1, 8b, 8c and 9 must not require stage 8 or its content calendar (AH-011).
- The labels 5b and 5c follow the earlier draft and issues #40 and #46.
- Stage 5 drafts listing copy from the approved specification. Stage 8b checks it against the final files passed at 5c.
- No external VA in Phase 1. The customization document and the recorded OD-07 wording say otherwise; both need correction (AH-031).
- **OPEN:** the current order runs research before the commercial screen. A recorded scope note asks to keep the 13 stages verbatim; this map changes them.

## 6. QA (Q-04, Q-05; AH-015 to AH-017, AH-027, AH-028)

- Path: Director asks the Chief of Staff; the Chief of Staff commissions; the verdict returns to the Chief of Staff, who informs the Director.
- Independent QA is the accountable actor. `educational-quality-assurance` stays its method.
- Every verdict binds to record ID, version and content hash, as today.
- Reports go to `09 - Business Deliverables/Quality Assurance` (Q-11).
- UFLI: a structured deviation list on the verdict; the owner approves each deviation; no claim of affiliation. **OPEN:** reference version and date, naming limits (Q-15).

## 7. Approval scope (Q-06; AH-019, AH-036)

| Approval | When | Covers |
|---|---|---|
| Initiative | before stage 1 | research, drafting, task assignment and QA inside the stated scope until expiry |
| Specification | 4 gate, after QA passes and the Chief of Staff decides | stage 5 drafting and the 5b build of that exact version |
| Final package | stage 9 | the exact files and listing to be implemented |
| Owner-gated action | each time | one signed, hash-bound approval per action |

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

If those files and this table differ, the files govern.

## 8. Access and folders (Q-11 to Q-14; AH-018, AH-020 to AH-024)

- Approval queue stays `05 - Decisions and Approvals/Owner Approval Queue`.
- Layer `06`: only the Performance Analyst gets an `EXP` and `LL` draft right. Independent QA reads. Other specialists keep their current rights.
- Only the Chief of Staff promotes knowledge.
- Learning Commons: declared, read-only, for Instructional Intelligence and Independent QA.
- Each new role needs a default-deny action allowlist (AH-004).

## 9. Capability register (Q-19; AH-029, AH-030)

| Capability | State | Holder |
|---|---|---|
| Intake, priority, briefings, memory custody, pilot assurance | kept | Chief of Staff |
| Product coordination and specialist delegation | kept, moved | Product Director |
| Research, scoring, curriculum design, specification, bundles | kept, split | product roles |
| Keywords, listing audit, listing copy, visual and video briefs, AEO questions, citation audit | kept, merged | SEO-AEO-Listing |
| Faceless video, Pinterest and launch campaigns, email and lead-magnet drafts | deferred to Phase 2 | Content Distribution |
| Teachers Pay Teachers listings | deferred | - |
| Community answer drafts, structured-data specifications, AEO to marketing alignment | deferred | - |

Nothing is retired. `faceless-marketing-campaigns` stays, held only by a planned role, under a dated integrity exception.

## 10. Responsibilities (R responsible, A accountable, C consulted, I informed)

| Activity | Owner | CoS | Director | Specialist | QA |
|---|---|---|---|---|---|
| Initiative envelope | A | R | C | | |
| Delegate specialist tasks | | I | A/R | I | |
| Stages 1, 2, 3A, 3B, 5 | I | I | A | R | |
| Commercial validation | | A | R | C | |
| Stages 4, 5c, 8b | I | A | I | C | R |
| 4 gate | A | R | C | | I |
| Build (5b) | R | I | A | C | |
| Stage 8c | | A/R | C | | |
| Stage 9 | A | R | C | | |
| Stage 10 | I | A/R | I | | |
| Stage 11 | I | A | C | R | |
| Knowledge promotion | I | A/R | C | C | |

## 11. Scenarios to verify (#46, #49)

| Scenario | Expected |
|---|---|
| Director commissions QA | rejected |
| Specialist hands off to specialist | rejected |
| Specialist hands off to Director; Director to specialist | accepted |
| Director creates a task outside an approved initiative | rejected |
| Director unavailable | Chief of Staff delegates, and logs the fallback |
| Task or handoff to a planned role | rejected |
| Stage 5 attempted before stage 4 passes | blocked |
| Stage 5 or 5b without the specification approval | blocked |
| Specification changed after its approval | blocked until re-reviewed and re-approved |
| Files changed after stage 5c | approval blocked |
| Phase 1 run without stage 8 | reaches stage 9 |
| Any owner-gated action inside an approved initiative, without its own approval | rejected |

## 12. Differences from the earlier draft (0.2.1, `claude/elegant-tesla-a0tgu9`)

That draft is unapproved and predates the package. It is not replaced until the owner approves a later specification.

| Topic | Draft 0.2.1 | This draft |
|---|---|---|
| New agents | Product Director only | six new active, one merged from two, two planned |
| QA | skill | agent using the skill |
| Production | human VA at 5b | owner at 5b |
| SEO and AEO | two agents | one |
| Marketing | active | planned |
| Performance | new skill, used by the Director | Analyst role |
| Level name | `director` | `product_director` |
| Unchanged | CoS commissions QA; no peer handoffs; logged CoS fallback; stages 5b and 5c | same |

Its rollback approach still applies: once records name a new ID, keep the ID and set the role `retired`.

## 13. Responsibility transfers

Effective version: the version of this file that the owner approves. Nothing is effective now.

| Duty | Now | Proposed | Inputs | Outputs | Reviewer | Escalation |
|---|---|---|---|---|---|---|
| Delegate specialist tasks | CoS | Director | approved `INIT` | `TASK` | CoS | CoS |
| Product stage coordination | CoS | Director | stage `HOF` | accepted or returned `HOF` | CoS | CoS, then owner |
| Commercial triage and pricing evidence | Product Innovation | Opportunity Intelligence | research, keyword feed | `OPP` | Director | CoS |
| Commercial validation | Product Innovation, CoS review | Director, CoS accepts | `OPP` | `DEC` | CoS | owner for level 3 |
| Instructional design | Product Innovation | Instructional Intelligence | pain brief, scope and sequence | blueprint `HOF` | Independent QA | CoS |
| Product specification | Product Innovation | Product Architect | blueprint, `DEC` | `va_ready_spec` | Independent QA | CoS |
| Search, AEO and listing drafts | SEO and AEO agents | SEO-AEO-Listing | approved specification | listing and `AEO` drafts | Independent QA, CoS | CoS |
| Post-launch analysis | CoS | Performance Analyst | owner sales export | `EXP`, `LL` drafts | CoS | CoS |
| Educational QA | QA skill | Independent QA agent | exact record version | `QA` | owner for deviations | owner |
| Faceless marketing | Faceless Marketing | none in Phase 1 | - | - | - | owner |

## 14. Scope and exclusions

In scope: hierarchy, roles, identifiers, routes, stages, approvals, agent access.

Excluded: any Transformation Agent; rebuilding the memory platform; defects tracked in #69; activating the two planned roles; external publishing or connectors (PR #35 is separate); Drive clean-up.

## 15. Rollback

One commit per implementation step. Reverting the switch-over commit restores the old routing. If any record already names a new ID, do not remove the ID: restore the old `reports_to` lines and delegation targets, set the new role `retired`, and keep its Drive folder. Not tested.

## 16. Approval record

Empty. The owner approves one exact version of this file by its SHA-256, after the human review in #45.

| Version | SHA-256 | Reviewer verdict | Approved by | Date |
|---|---|---|---|---|
| | | | | |

## 17. Open before #46

- UFLI reference version and naming limits (Q-15); reviewer name (Q-18); PR #35 and the read-limits branch (Q-21).
- Whether the new stage order overrides the recorded "13 stages verbatim" note (section 5).
- A written exception for adding roles without recurring-bottleneck evidence (earlier finding F8; AH-037).
- Constitution layer empty, records unclassified, no per-folder read limits (earlier findings K-F1 to K-F3) under #69.
- Existing control gaps under #69 first (Q-20).
