# 01 — Source material digestion

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.5 |
| Revision date | 2026-12-25 |
| Status | Draft. Analysis only |
| Sources | the three uploaded files; hashes in [08](./08-source-and-evidence-index.md) |
| Depends on | none |
| Unresolved | authorship of the review findings |

Index: [00](./00-master-index.md).

Business figures in the sources are left out: this repository is public. In identifiers, the budget figure reads `N`.

## 1. Sources

| Source | Read | Authority |
|---|---|---|
| Agent package ZIP (11 roles, 99 files) | all files | Proposal. Its sign-off statements are declarations, not an approval record |
| `Agent changes.docx` | all | Owner customization notes. Not hash-bound |
| Final QA report (24 December 2026) | all | Assessment. Advisory |
| Owner's revision brief (2026-12-24, in the working session) | all | Owner instruction for this set: ten correction areas, five new documents. It cites an independent review; the reviewer is not named, so it is not counted as the #45 review |

Hashes: [08](./08-source-and-evidence-index.md).

## 2. Package structure (Verified)

Each role folder holds `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml`. 22 YAML files parse. 32 workflow IDs, no duplicates. It contains no registry policy, skill, pipeline, schema, permission contract, code, test or migration map.

| Folder | ID | Version | Status | Phase | Reports to | Level |
|---|---|---|---|---|---|---|
| `chief-of-staff/` | `agent-chief-of-staff` | 2.1.0 | active | 1 | `owner` | `orchestrator` |
| `content-distribution/` | `agent-content-distribution` | 1.1.0 | planned | 2 | `agent-product-director` | `operational` |
| `customer-intelligence/` | `agent-customer-intelligence` | 2.1.0 | active | 1 | `agent-product-director` | `operational` |
| `development/` | `agent-development` | 0.2.0 | planned | 2 | `agent-product-director` | `operational` |
| `independent-qa/` | `agent-independent-qa` | 2.0.0 | active | 1 | `agent-chief-of-staff` | `independent_qa` |
| `instructional-intelligence/` | `agent-instructional-intelligence` | 2.0.0 | active | 1 | `agent-product-director` | `operational` |
| `opportunity-intelligence/` | `agent-opportunity-intelligence` | 2.0.0 | active | 1 | `agent-product-director` | `operational` |
| `performance-analyst/` | `agent-performance-analyst` | 2.0.0 | active | 1 | `agent-product-director` | `operational` |
| `product-architect/` | `agent-product-architect` | 2.0.0 | active | 1 | `agent-product-director` | `operational` |
| `product-director/` | `agent-product-director` | 2.1.0 | active | 1 | `agent-chief-of-staff` | `product_director` |
| `seo-aeo-listing-optimizer/` | `agent-seo-aeo-listing-optimizer` | 2.1.0 | active | 1 | `agent-product-director` | `operational` |

## 3. Role digest

#### Chief of Staff (`agent-chief-of-staff`)

| Field | Content |
|---|---|
| Responsibility | Primary Orchestrator, Portfolio Governor, QA Implementation Decider & Owner Approval Inbox Coordinator |
| Owner approvals of chief-of-staff | `all-proposed-tasks-and-actions`, `ufli-alignment-deviations`, `strategic-positioning-changes`, `significant-product-investment`, `marketing-spend-within-N-usd-budget`, `pricing-and-expenditure`, `external-publishing-and-live-listings`, `protected-memory-changes`, `system-architecture-and-permissions` |
| Tools | `google_drive`, `google_docs`, `google_sheets`, `github`, `subagent_orchestration` |
| Drive scope | Phonics Planet OS/ |
| Delegates to | `agent-product-director`, `agent-independent-qa` |
| Prohibited for chief-of-staff | `execute_any_action_without_prior_owner_approval`, `live_etsy_or_tpt_publishing`, `paid_api_or_tool_expenditure`, `marketing_spend_exceeding_N_usd_or_without_apr`, `external_social_posting` |
| Skills of chief-of-staff | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `knowledge-promotion`, `task-delegation`, `initiative-prioritization`, `deliverable-quality-assurance`, `weekly-executive-review`, `memory-health-review`, `controlled-pilot-assurance` |
| Workflows of chief-of-staff | `owner-approval-inbox-triage`, `qa-review-and-implementation-decision`, `weekly-executive-review`, `midweek-approval-checkpoint`, `stage-8c-and-10-executive-governance-gate`, `monthly-memory-and-strategy-audit`, `controlled-pilot-assurance` |

#### Content / Distribution Agent (`agent-content-distribution`)

| Field | Content |
|---|---|
| Responsibility | Planned Faceless Organic Marketing, Pinterest & Short-Form Video Distribution Specialist |
| Owner approvals of content-distribution | `all-proposed-tasks-and-actions`, `marketing-spend-within-N-usd-budget`, `external-publishing`, `expenditure`, `protected-memory-changes` |
| Tools | `google_drive`, `google_docs`, `google_sheets`, `web_research` |
| Drive scope | 02 - Shared Business Knowledge/Marketing Intelligence; 07 - Agent Working Memory/Content and Distribution; 08 - Research and Evidence; 09 - Business Deliverables/Marketing Content; 03 - Active Initiatives |
| Delegates to | - |
| Prohibited for content-distribution | `execute_any_action_without_prior_owner_approval`, `self_approval_of_educational_qa`, `on_camera_or_live_action_production`, `children_imagery_or_likeness_generation`, `external_social_or_community_posting`, `paid_ads_or_expenditure`, `live_etsy_or_tpt_publishing`, `git_remote_push` |
| Skills of content-distribution | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `faceless-marketing-campaigns` |
| Workflows of content-distribution | `faceless-product-showcase-creation`, `pinterest-and-organic-campaign-staging`, `creative-compliance-and-refresh-review` |

#### Customer Intelligence Agent (`agent-customer-intelligence`)

| Field | Content |
|---|---|
| Responsibility | Stage 2 Targeted Customer Pain, Competitor Gap & Demand-Evidence Specialist |
| Owner approvals of customer-intelligence | `all-proposed-tasks-and-actions`, `external-publishing`, `expenditure`, `protected-memory-changes` |
| Tools | `google_drive`, `google_sheets`, `google_docs`, `web_research`, `etsy_read_only` |
| Drive scope | 02 - Shared Business Knowledge/Customer Intelligence; 07 - Agent Working Memory/Customer Intelligence; 08 - Research and Evidence; 03 - Active Initiatives |
| Delegates to | - |
| Prohibited for customer-intelligence | `execute_any_action_without_prior_owner_approval`, `self_approval_of_educational_qa`, `live_etsy_or_tpt_publishing`, `external_community_posting`, `customer_direct_messaging`, `paid_api_or_tool_expenditure`, `git_remote_push` |
| Skills of customer-intelligence | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `customer-intelligence-research` |
| Workflows of customer-intelligence | `stage-2-targeted-pain-and-competitor-gap-brief`, `buyer-motivation-and-product-fit-verification`, `persona-language-and-question-extraction` |

#### Development Agent (`agent-development`)

| Field | Content |
|---|---|
| Responsibility | Planned Printable File Assembly, Template Build & Packaging Specialist |
| Owner approvals of development | `all-proposed-tasks-and-actions`, `significant-product-investment`, `expenditure`, `external-publishing`, `protected-memory-changes` |
| Tools | `google_drive`, `google_docs`, `google_sheets` |
| Drive scope | 03 - Active Initiatives; 07 - Agent Working Memory/Development; 09 - Business Deliverables/Product Specifications |
| Delegates to | - |
| Prohibited for development | `execute_any_action_without_prior_owner_approval`, `self_approval_of_educational_qa`, `live_etsy_or_tpt_publishing`, `pricing_or_discount_activation_without_owner_approval`, `paid_api_or_tool_expenditure`, `external_community_posting`, `git_remote_push` |
| Skills of development | `memory-retrieval`, `memory-handoff`, `approval-verification`, `evidence-validation` |
| Workflows of development | `planned-printable-asset-assembly` |

#### Independent QA Agent (`agent-independent-qa`)

| Field | Content |
|---|---|
| Responsibility | Independent Science of Reading, UFLI Alignment & Educational Claim QA Gatekeeper |
| Owner approvals of independent-qa | `all-proposed-tasks-and-actions`, `ufli-alignment-deviations`, `external-publishing`, `expenditure`, `protected-memory-changes` |
| Tools | `google_drive`, `google_docs`, `google_sheets`, `web_research` |
| Drive scope | 06 - Performance and Learning; 07 - Agent Working Memory/Independent QA; 09 - Business Deliverables/Quality Reviews |
| Delegates to | - |
| Prohibited for independent-qa | `execute_any_action_without_prior_owner_approval`, `self_approval_of_educational_qa`, `author_product_specs_or_marketing_copy`, `live_etsy_or_tpt_publishing`, `external_community_posting`, `paid_api_or_tool_expenditure`, `git_remote_push` |
| Skills of independent-qa | `memory-retrieval`, `educational-quality-assurance`, `evidence-validation`, `memory-handoff`, `approval-verification` |
| Workflows of independent-qa | `stage-4-independent-educational-and-ufli-qa`, `stage-6-gtm-educational-and-ufli-claim-qa` |

#### Instructional Intelligence Agent (`agent-instructional-intelligence`)

| Field | Content |
|---|---|
| Responsibility | Stage 3 University of Florida Literacy Institute (UFLI)-Aligned Science of Reading Curriculum & Decodability Specialist |
| Owner approvals of instructional-intelligence | `all-proposed-tasks-and-actions`, `ufli-alignment-deviations`, `significant-product-investment`, `expenditure`, `external-publishing`, `protected-memory-changes` |
| Tools | `google_drive`, `google_sheets`, `google_docs`, `web_research` |
| Drive scope | 02 - Shared Business Knowledge/Product Intelligence; 03 - Active Initiatives; 07 - Agent Working Memory/Instructional Intelligence; 09 - Business Deliverables/Product Specifications |
| Delegates to | - |
| Prohibited for instructional-intelligence | `execute_any_action_without_prior_owner_approval`, `self_approval_of_educational_qa`, `live_etsy_or_tpt_publishing`, `pricing_or_discount_activation_without_owner_approval`, `paid_api_or_tool_expenditure`, `external_community_posting`, `git_remote_push` |
| Skills of instructional-intelligence | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `product-opportunity-and-va-specification` |
| Workflows of instructional-intelligence | `ufli-aligned-scope-and-decodable-inventory-design`, `instructional-qa-remediation` |

#### Opportunity Intelligence Agent (`agent-opportunity-intelligence`)

| Field | Content |
|---|---|
| Responsibility | Stage 1 Commercial Intelligence, Opportunity-Cost Modeling & Build-Time Triage Specialist |
| Owner approvals of opportunity-intelligence | `all-proposed-tasks-and-actions`, `significant-product-investment`, `marketing-spend-within-N-usd-budget`, `expenditure`, `external-publishing`, `protected-memory-changes` |
| Tools | `google_drive`, `google_sheets`, `google_docs`, `web_research`, `etsy_read_only` |
| Drive scope | 02 - Shared Business Knowledge/Product Intelligence; 03 - Active Initiatives; 07 - Agent Working Memory/Opportunity Intelligence; 08 - Research and Evidence |
| Delegates to | - |
| Prohibited for opportunity-intelligence | `execute_any_action_without_prior_owner_approval`, `self_approval_of_educational_qa`, `live_etsy_or_tpt_publishing`, `pricing_or_discount_activation_without_owner_approval`, `paid_api_or_tool_expenditure`, `external_community_posting`, `git_remote_push` |
| Skills of opportunity-intelligence | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `product-opportunity-and-va-specification` |
| Workflows of opportunity-intelligence | `stage-1-commercial-and-build-time-triage`, `opportunity-cost-and-commercial-validation` |

#### Performance Analyst Agent (`agent-performance-analyst`)

| Field | Content |
|---|---|
| Responsibility | Stage 7 Post-Launch KPI Measurement, Opportunity-Cost Payback & Lessons-Learned Specialist |
| Owner approvals of performance-analyst | `all-proposed-tasks-and-actions`, `external-publishing`, `expenditure`, `protected-memory-changes` |
| Tools | `google_drive`, `google_sheets`, `google_docs`, `etsy_read_only` |
| Drive scope | 03 - Active Initiatives; 06 - Performance and Learning; 07 - Agent Working Memory/Performance Analyst |
| Delegates to | - |
| Prohibited for performance-analyst | `execute_any_action_without_prior_owner_approval`, `category_b_kb_promotion`, `self_approval_of_educational_qa`, `live_etsy_or_tpt_publishing`, `pricing_or_discount_activation_without_owner_approval`, `paid_api_or_tool_expenditure`, `external_community_posting`, `git_remote_push` |
| Skills of performance-analyst | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation` |
| Workflows of performance-analyst | `stage-7-post-launch-performance-review`, `monthly-kpi-and-experiment-synthesis` |

#### Product Architect Agent (`agent-product-architect`)

| Field | Content |
|---|---|
| Responsibility | Stage 3 Owner-Executable Build Specification, Page Architecture & Bundle/Pricing Proposal Specialist |
| Owner approvals of product-architect | `all-proposed-tasks-and-actions`, `ufli-alignment-deviations`, `significant-product-investment`, `expenditure`, `external-publishing`, `protected-memory-changes` |
| Tools | `google_drive`, `google_sheets`, `google_docs`, `web_research`, `etsy_read_only` |
| Drive scope | 02 - Shared Business Knowledge/Product Intelligence; 03 - Active Initiatives; 07 - Agent Working Memory/Product Architect; 09 - Business Deliverables/Product Specifications |
| Delegates to | - |
| Prohibited for product-architect | `execute_any_action_without_prior_owner_approval`, `self_approval_of_educational_qa`, `live_etsy_or_tpt_publishing`, `pricing_or_discount_activation_without_owner_approval`, `paid_api_or_tool_expenditure`, `external_community_posting`, `git_remote_push` |
| Skills of product-architect | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `product-opportunity-and-va-specification` |
| Workflows of product-architect | `owner-executable-product-specification-authoring`, `bundle-and-series-architecture` |

#### Product Director (`agent-product-director`)

| Field | Content |
|---|---|
| Responsibility | End-to-End Product Lifecycle Director & Specialist Orchestrator |
| Owner approvals of product-director | `all-proposed-tasks-and-actions`, `ufli-alignment-deviations`, `significant-product-investment`, `marketing-spend-within-N-usd-budget`, `pricing-and-expenditure`, `external-publishing-and-live-listings`, `protected-memory-changes` |
| Tools | `google_drive`, `google_docs`, `google_sheets`, `subagent_orchestration` |
| Drive scope | 02 - Shared Business Knowledge; 03 - Active Initiatives; 07 - Agent Working Memory/Product Director; 08 - Research and Evidence; 09 - Business Deliverables |
| Delegates to | `agent-opportunity-intelligence`, `agent-customer-intelligence`, `agent-instructional-intelligence`, `agent-product-architect`, `agent-seo-aeo-listing-optimizer`, `agent-performance-analyst` |
| Prohibited for product-director | `execute_any_action_without_prior_owner_approval`, `self_approval_of_educational_qa`, `override_independent_qa_verdict`, `make_final_implementation_decision_after_qa`, `bypass_ufli_deviation_escalation`, `category_b_kb_promotion`, `live_etsy_or_tpt_publishing`, `pricing_or_discount_activation_without_owner_approval`, `paid_api_or_tool_expenditure`, `external_social_or_community_posting`, `git_remote_push` |
| Skills of product-director | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `task-delegation` |
| Workflows of product-director | `product-lifecycle-orchestration-phase-1`, `qa-rework-and-defect-resolution`, `post-launch-performance-handoff` |

#### SEO, AEO & Listing Optimizer Agent (`agent-seo-aeo-listing-optimizer`)

| Field | Content |
|---|---|
| Responsibility | Unified Etsy SEO, Tag Competition, Answer-Engine Optimization (AEO), Listing Audit, Conversion Copy & Mockup/Video Brief Specialist |
| Owner approvals of seo-aeo-listing-optimizer | `all-proposed-tasks-and-actions`, `marketing-spend-within-N-usd-budget`, `external-publishing`, `expenditure`, `protected-memory-changes` |
| Tools | `google_drive`, `google_sheets`, `google_docs`, `web_research`, `etsy_read_only` |
| Drive scope | 02 - Shared Business Knowledge/SEO Intelligence; 02 - Shared Business Knowledge/AEO Intelligence; 03 - Active Initiatives; 07 - Agent Working Memory/SEO AEO and Listing Optimizer; 08 - Research and Evidence; 09 - Business Deliverables/Listing Recommendations; 09 - Business Deliverables/Marketing Content |
| Delegates to | - |
| Prohibited for seo-aeo-listing-optimizer | `execute_any_action_without_prior_owner_approval`, `self_approval_of_educational_qa`, `external_web_or_cms_publishing`, `live_etsy_or_tpt_publishing_or_editing`, `pricing_or_discount_activation_without_owner_approval`, `etsy_ads_or_paid_tool_expenditure`, `external_community_posting`, `git_remote_push` |
| Skills of seo-aeo-listing-optimizer | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `marketplace-listing-optimization`, `aeo-community-authority` |
| Workflows of seo-aeo-listing-optimizer | `marketplace-keyword-and-tag-competition-research`, `aeo-question-and-entity-architecture`, `citation-readiness-and-authority-audit`, `listing-audit-and-deliverable-verification`, `draft-listing-and-visual-brief-production` |

### 3.1 Rules common to the package

| Topic | Package rule |
|---|---|
| Approval | Every action needs prior owner approval, filed in a four-folder approval inbox |
| Budget | A marketing budget cap and an owner opportunity-cost benchmark apply |
| Labour | No external VA; the owner builds in Phase 1 |
| Channel | Etsy, Etsy SEO and answer engines only in Phase 1 |
| Curriculum | Align to the University of Florida Literacy Institute (UFLI) sequence with original content; keep the name out of listing titles and tags |
| QA | Independent agent reports to CoS, dotted line to Director; CoS makes the implementation decision |
| Memory | Layered Drive scopes per role; no references to retired legacy folders |
| Planned roles | Development and Content Distribution take no tasks |

### 3.2 Outputs and memory needs

Record types named: `INIT`, `TASK`, `HOF`, `DEC`, `OPP`, `PER`, `PAIN`, `EVD`, `KB`, `QA`, `APR`, `AEO`, `EXP`, `LL`, `CHG`, `va_ready_spec`, `listing_audit`, `optimized_listing_draft`, `mockup_and_video_brief`. Gaps: [04](./04-consistency-and-conflict-register.md) AH-021, AH-027.

### 3.3 Who made what

As the owner stated on 2026-12-24.

| Item | Made by |
|---|---|
| First agent structure | Gemini |
| Review and customization of it | owner |
| Customized and expanded package; Final QA Report | ChatGPT |
| Documents 00 to 18 | Claude |

None of these is independent of the package under #45.

## 4. Customization document

| # | Content | Class | Carried into package |
|---|---|---|---|
| C-1 | Stage 1: commercial and build-time triage first; stop weak concepts | Explicit decision | Yes. **This set departs from it:** a weak score alone cannot stop an idea before research; only a hard disqualifier can (AH-039, Q-22) |
| C-2 | Stage 2: pain brief only for winners, from the existing knowledge base and low-star competitor reviews | Explicit | Yes |
| C-3 | Stage 3: instructional design then architecture, pains built in | Explicit | Yes (QA report splits it into 3A and 3B) |
| C-4 | Stage 4: independent QA → CoS implementation decision → owner approval inbox | Explicit | Yes |
| C-5 | Stage 5: SEO/AEO then listing optimizer, then 8b, 8c, owner | Explicit, with a naming conflict | Merged into one agent |
| C-6 | Estimate time as VA plus owner effort | Explicit, contradicts package | No (AH-031) |
| C-7 | "Yes adopt the suggested structure" | Explicit | Yes |
| C-8 | Align with UFLI; QA notes deviations for owner approval | Explicit | Yes |
| C-9 | Reference version, severity scale, who accepts a deviation | Unresolved | No (Q-15) |
| C-10 | Treatment of stages 6, 7 and 9–11, and of current agents | Unresolved | Partly (Q-07, [05](./05-agent-and-component-migration-matrix.md)) |

**Version received 2026-12-25** (`d0a35d18…`, not the recorded `b37b2b91…`; AH-095). It holds C-1 to C-8 and these items, some of which were known only through the package:

| # | Content | Where in the design |
|---|---|---|
| C-11 | every action needs prior owner approval; an inbox for proposed tasks | **conflicts with PRD section 6**; D11. Inbox: existing folder names kept (Q-11) |
| C-12 | marketing budget cap; owner opportunity cost in place of VA cost | 11 stage 2b; the figures stay in Drive |
| C-13 | no hard weekly cap; owner time stays limited | 12 section 11 |
| C-14 | QA reports to the CoS, dotted line to the Director; CoS decides on implementation | first and last parts yes; dotted line **conflicts with the PRD**; D12 |
| C-15 | remove one legacy folder name everywhere | no reference in this repository; package has none in its agent text |
| C-16 | conservative revenue; star listings discounted | AH-090 |
| C-17 | keyword research, tag competition, build hours, reuse | AH-091; hours and reuse were present |
| C-18 | US English | AH-088 |
| C-19 | UFLI and US Common Core | AH-089 |
| C-20 | grade each listing, give reasons, first assessment to the CoS | AH-092 |
| C-21 | merge listing, SEO and AEO | done |

The document also names the institute "Learning Institute". The package name, Literacy Institute, is the correct one. No item is worded as a mere suggestion.

**Deliberate changes from the current system:** commercial screen before research; research limited to winners; instructional design split from architecture; SEO, AEO and listing work merged; UFLI alignment with deviation reporting.

## 5. QA report

Verdict: **BLOCKED**. Operating model acceptable in principle. Status below is against `feat/cos-baseline` @ `0bd0561`.

| ID | Sev | Finding | Required action | Status | Evidence checked here | Register |
|---|---|---|---|---|---|---|
| F-01 | High | Hierarchy not integrated | Approve hash under #46, then #47, #48, #49 | Outstanding | Six agent folders; dry run fails | AH-001, AH-003 |
| F-02 | High | New authority levels absent | Least-privilege levels | Outstanding | Dry run: unknown level for both | AH-002 |
| F-03 | High | Skill allowlists name old IDs | Role-by-role matrix | Outstanding | Dry run: new roles refused skills | AH-005 |
| F-04 | High | Pipeline and QA code use the QA skill | Change actor, code, tests together | Outstanding | `core/write_policy.py`, `core/workflow_engine.py` | AH-015 |
| F-05 | High | Stage 8 bypass not wired | Optional stage 8 in the DAG | Outstanding | Pipeline 8b, 8c depend on 8 | AH-011 |
| F-06 | High | Memory and tool scopes conflict | Access matrix | Outstanding | Dry run: layer `06` scope refused | AH-020, AH-024 |
| F-07 | High | No final-file QA | Post-build gate | Outstanding in repository; package text partial | No such stage | AH-028 |
| F-08 | Medium | Universal approval against autonomy tiers | Owner decision | Outstanding | `governance/approval-workflow.yaml` | AH-019 |
| F-09 | Medium | Deviations not structured; skill text stale | Schema object; update skill | Outstanding | Schema requires hash; skill says it does not | AH-027 |
| F-10 | Medium | No migration map | Old-to-new map | Outstanding (draft in [05](./05-agent-and-component-migration-matrix.md), not approved) | - | AH-034 |
| F-11 | Medium | Naming and stage inconsistencies | One vocabulary | Outstanding | DOCX and package | AH-012, AH-014, AH-031, AH-035 |

**Other recommendations:** canonical stage map (report §4); UFLI controls (§5); nine-step remediation order (§6); test IDs PKG-01–04, INT-01–07, REL-01–02 (§7); eight owner decisions (§8, mapped in [07](./07-owner-decisions-and-open-questions.md)); ten release criteria (§9, reused in [06](./06-integration-roadmap.md) Phase E). Stated risks: duplicate ownership, over-grant, unreachable gates, untraceable history.

**Report limits:** no test run, no live Drive, host or Etsy check. This work ran the repository tests and a registry dry run; live checks remain unverified.

## 6. Appendix: package files (99)

| Folder | Count | Files |
|---|---|---|
| `chief-of-staff/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `content-distribution/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `customer-intelligence/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `development/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `independent-qa/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `instructional-intelligence/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `opportunity-intelligence/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `performance-analyst/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `product-architect/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `product-director/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |
| `seo-aeo-listing-optimizer/` | 9 | `AGENTS.md`, `EVALUATION.md`, `IDENTITY.md`, `MEMORY.md`, `README.md`, `RESPONSIBILITIES.md`, `SOUL.md`, `TOOLS.yaml`, `WORKFLOWS.yaml` |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version (`acd402d`) |
| 0.3 | 2026-12-24 | revision brief added as a source |
| 0.4 | 2026-12-24 | authorship; departure from C-1 recorded |
| 0.5 | 2026-12-25 | customization note received again in another version; C-11 to C-21 |
