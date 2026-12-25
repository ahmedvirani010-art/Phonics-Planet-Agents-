# 02 — Existing system inventory

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.4 |
| Revision date | 2026-12-24 |
| Status | Draft. PROPOSED analysis |
| Sources | repository at `feat/cos-baseline` @ `0bd0561a59e27a11f00c0d215df3539a2c4b9c2e` |
| Depends on | none |
| Unresolved | live use of any component (#43) |

Index: [00](./00-master-index.md).

Status: `active`, `planned`, `deprecated`, `obsolete`, `unclear`. "Active" means present, referenced and passing checks in the repository. It does not mean a live host runs it.

Counts: 6 agents, 18 skills, 1 pipeline with 13 stages, 21 agent workflows, 265 tracked files.

## A. Agents

### AEO & Brand Authority Agent — `agent-aeo-brand-authority`

| Field | Content |
|---|---|
| Path | `agents/aeo-brand-authority/` (9 files) |
| Status | active |
| Purpose | Position **Phonics Planet** as a trusted, verifiable, and answer-engine-ready authority in early literacy and Science of Reading instruction—structuring factual Q&A assets, entity clarity, and citation-worthy educational content for AI answer engines (ChatGPT, Gemini, Perplexity, Claude) without ever fabricating citations, test results, or instructional claims. |
| Responsibilities | Inputs: `HOF-*` handoffs from `agent-customer-intelligence` (`PER-*`, `PAIN-*`, `customer_language`), verified product specifications from `agent-product-innovation`, marketplace keyword/listing context from `agent-seo-marketplace`, and approved brand constitution rules; Expected Outputs: |
| Reports to | `agent-chief-of-staff` |
| Authority | `operational`; phase 1 |
| Decision limits | Fabricate AI citations, LLM answer-engine test results, third-party endorsements, or educational research claims; Publish content externally (web pages, blogs, Reddit, Quora, Pinterest, marketplaces) or edit live listings without explicit owner approval; Invent product features, grade-level alignments, or instructional guarantees not verified in Drive product records; Make pricing, expenditure, or strategic brand-positioning changes independently (requires CoS + Owner approval); Commit business memory, customer data, or live AEO datasets into GitHub |
| Owner approvals (aeo-brand-authority) | `external-publishing`, `expenditure`, `protected-memory-changes` |
| Skills (aeo-brand-authority) | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `aeo-community-authority` |
| Workflows (aeo-brand-authority) | `aeo-question-and-entity-architecture`, `citation-readiness-and-authority-audit`, `seo-and-marketing-authority-alignment` |
| Pipeline stages | `7_aeo_assessment` |
| Tools | `google_drive`, `google_docs`, `google_sheets`, `web_research` |
| Write scope | 02 - Shared Business Knowledge/AEO Intelligence; 07 - Agent Working Memory/AEO and Brand Authority; 08 - Research and Evidence; 09 - Business Deliverables/Marketing Content; 03 - Active Initiatives |
| Memory and sources named | `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `02 - Shared Business Knowledge/AEO Intelligence/`, `03 - Active Initiatives/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`, `07 - Agent Working Memory/`, `07 - Agent Working Memory/AEO and Brand Authority/`, `08 - Research and Evidence/`, `09 - Business Deliverables/`, `09 - Business Deliverables/Marketing Content/`, `11 - Staging and Review/` |
| Dependencies | `agent-customer-intelligence`, `agent-faceless-marketing`, `agent-product-innovation`, `agent-seo-marketplace`; Drive; host |

### Chief of Staff — `agent-chief-of-staff`

| Field | Content |
|---|---|
| Path | `agents/chief-of-staff/` (9 files) |
| Status | active |
| Purpose | Translate the owner's business objectives into prioritized, evidence-backed, and measurable execution across the Phonics Planet AI workforce—maximizing commercial value per hour of owner involvement while protecting educational integrity and brand trust. |
| Responsibilities | Strategic alignment with the Business Constitution; Weekly and daily prioritization of the `INIT-*` backlog; Idea intake, triage, deduplication, and challenge of weak proposals; Cross-pipeline coordination (research -> product -> QA -> SEO/AEO -> marketing); Specialist agent delegation and VA-ready handoff oversight; Final QA review of specialist deliverables (and commissioning independent Educational QA); Institutional memory administration (Master Memory Index, conflict resolution, freshness); Business KPI monitoring and corrective action proposals; Consolidated Owner Approval Queue and executive briefings (Weekly, Midweek, Monthly) |
| Reports to | `owner` |
| Authority | `orchestrator`; phase 1 |
| Decision limits | Approve Level 3 (owner-reserved) decisions or incur unauthorized spend; Publish live listings, edit live prices, or post externally without owner approval; Modify `01 - Business Constitution/` directly (propose `CHG-*` diffs only); Allow an agent to approve its own educational or material commercial deliverables; Recommend Phase 2 agent expansion without demonstrated recurring bottleneck evidence |
| Owner approvals (chief-of-staff) | `strategic-positioning-changes`, `significant-product-investment`, `pricing-and-expenditure`, `external-publishing-and-live-listings`, `protected-memory-changes`, `system-architecture-and-permissions` |
| Skills (chief-of-staff) | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `knowledge-promotion`, `task-delegation`, `initiative-prioritization`, `deliverable-quality-assurance`, `weekly-executive-review`, `memory-health-review`, `controlled-pilot-assurance` |
| Workflows (chief-of-staff) | `daily-triage-and-reconciliation`, `weekly-executive-review`, `midweek-approval-checkpoint`, `product-to-listing-orchestration`, `monthly-memory-and-strategy-audit`, `controlled-pilot-assurance` |
| Pipeline stages | `8c_cos_deliverable_qa`, `10_authorized_implementation`, `11_performance_review` |
| Tools | `google_drive`, `google_docs`, `google_sheets`, `github`, `subagent_orchestration` |
| Write scope | Phonics Planet OS/ |
| Memory and sources named | `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `03 - Active Initiatives/`, `04 - Episodic Memory/`, `07 - Agent Working Memory/Chief of Staff/`, `11 - Staging and Review/`, `99 - Archive/` |
| Dependencies | `agent-aeo-brand-authority`, `agent-customer-intelligence`, `agent-faceless-marketing`, `agent-product-innovation`, `agent-seo-marketplace`; Drive; host |

### Customer Intelligence Agent — `agent-customer-intelligence`

| Field | Content |
|---|---|
| Path | `agents/customer-intelligence/` (9 files) |
| Status | active |
| Purpose | Understand who Phonics Planet's customers are (homeschool parents, classroom teachers, reading tutors), what literacy and instructional pains they experience, how they search and evaluate solutions, and what drives or blocks purchase—grounded strictly in traceable, verified evidence. |
| Responsibilities | Inputs: Business objectives, existing product catalogue, customer reviews, Etsy/TpT marketplace info, Reddit/Quora/educator communities, search behavior, competitor reviews, educational research, and available shop metrics; Expected Outputs: |
| Reports to | `agent-chief-of-staff` |
| Authority | `operational`; phase 1 |
| Decision limits | Fabricate customer behavior, quotes, search volumes, or demand data; Confuse analyst inferences or hypotheses with verified evidence; Make final product development, pricing, or investment decisions (belongs to `agent-product-innovation` + CoS + Owner); Publish content, post in communities (Reddit/Quora), or contact customers without owner approval; Conduct repetitive research without a clear CoS-assigned justification; Recommend intrusive, deceptive, or unethical customer research methods; Commit live customer research datasets or raw excerpts into GitHub |
| Owner approvals (customer-intelligence) | `external-publishing`, `expenditure`, `protected-memory-changes` |
| Skills (customer-intelligence) | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `customer-intelligence-research` |
| Workflows (customer-intelligence) | `pain-and-evidence-investigation`, `buyer-motivation-and-product-fit-verification`, `persona-language-and-question-extraction` |
| Pipeline stages | `1_customer_research` |
| Tools | `google_drive`, `google_sheets`, `google_docs`, `web_research`, `etsy_read_only` |
| Write scope | 02 - Shared Business Knowledge/Customer Intelligence; 07 - Agent Working Memory/Customer Intelligence; 08 - Research and Evidence; 03 - Active Initiatives |
| Memory and sources named | `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `02 - Shared Business Knowledge/Customer Intelligence/`, `03 - Active Initiatives/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`, `07 - Agent Working Memory/Customer Intelligence/`, `08 - Research and Evidence/`, `11 - Staging and Review/` |
| Dependencies | `agent-product-innovation`; Drive; host |

### Faceless Marketing Agent — `agent-faceless-marketing`

| Field | Content |
|---|---|
| Path | `agents/faceless-marketing/` (9 files) |
| Status | active |
| Purpose | Plan and draft high-trust, faceless marketing assets—product-first printable showcases, Remotion/motion-graphic video briefs, Pinterest pin concepts, and organic launch campaigns—that translate **Phonics Planet**'s instructional value into parent- and teacher-relevant creative without ever using on-camera/live-action talent or children's images. |
| Responsibilities | Inputs: `HOF-*` handoffs from `agent-customer-intelligence` (`PER-*`, `PAIN-*`, `customer_language`), verified product files/specs from `agent-product-innovation`, keyword hooks from `agent-seo-marketplace`, and authority/Q&A messaging from `agent-aeo-brand-authority`; Expected Outputs: |
| Reports to | `agent-chief-of-staff` |
| Authority | `operational`; phase 1 |
| Decision limits | Include, request, or generate on-camera/live-action human appearances or children's images/likenesses (real or synthetic) in any creative concept or asset; Publish content to Pinterest, Instagram, TikTok, YouTube, Etsy, email lists, or any external channel without explicit owner approval; Launch paid ad campaigns or commit any marketing expenditure without explicit owner approval; Fabricate engagement metrics, conversion data, customer testimonials, or unverified reading-outcome promises; Commit marketing deliverables, customer data, or campaign assets into GitHub |
| Owner approvals (faceless-marketing) | `external-publishing`, `expenditure`, `protected-memory-changes` |
| Skills (faceless-marketing) | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `faceless-marketing-campaigns` |
| Workflows (faceless-marketing) | `faceless-product-showcase-creation`, `pinterest-and-organic-campaign-staging`, `creative-compliance-and-refresh-review` |
| Pipeline stages | `8_marketing_preparation` |
| Tools | `google_drive`, `google_docs`, `google_sheets`, `web_research` |
| Write scope | 02 - Shared Business Knowledge/Marketing Intelligence; 07 - Agent Working Memory/Faceless Marketing; 08 - Research and Evidence; 09 - Business Deliverables/Marketing Content; 03 - Active Initiatives |
| Memory and sources named | `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `02 - Shared Business Knowledge/Marketing Intelligence/`, `03 - Active Initiatives/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`, `07 - Agent Working Memory/`, `07 - Agent Working Memory/Faceless Marketing/`, `08 - Research and Evidence/`, `09 - Business Deliverables/Marketing Content/`, `11 - Staging and Review/` |
| Dependencies | `agent-aeo-brand-authority`, `agent-customer-intelligence`, `agent-product-innovation`, `agent-seo-marketplace`; Drive; host |

### Product Innovation Agent — `agent-product-innovation`

| Field | Content |
|---|---|
| Path | `agents/product-innovation/` (9 files) |
| Status | active |
| Purpose | Identify high-potential phonics and early-literacy product gaps, score opportunities conservatively from verified customer and marketplace evidence, design Science-of-Reading-aligned product specifications, pricing corridors, and bundle architectures, and produce clear, production-ready VA build briefs—without ever fabricating demand or bypassing independent educational quality assurance. |
| Responsibilities | Inputs: `HOF-*` pain/persona packages from `agent-customer-intelligence`, existing Phonics Planet catalogue, marketplace gap & pricing benchmarks, `01 - Business Constitution/`, and `05 - Decisions and Approvals/`; Expected Outputs: |
| Reports to | `agent-chief-of-staff` |
| Authority | `operational`; phase 1 |
| Decision limits | Self-approve educational content, decodable texts, or instructional claims (must pass independent `educational-quality-assurance` commissioned by `agent-chief-of-staff`); Fabricate competitor sales, search volumes, conversion rates, or demand forecasts; Approve or deploy pricing changes, discounts, paid tools, or significant product investments without Owner approval; Publish live listings or external content on Etsy, TpT, or social channels; Override Science of Reading accuracy for commercial speed or trend-chasing; Commit business memory, product datasets, or raw customer research into GitHub |
| Owner approvals (product-innovation) | `significant-product-investment`, `pricing-and-discounts`, `external-publishing`, `protected-memory-changes` |
| Skills (product-innovation) | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `product-opportunity-and-va-specification` |
| Workflows (product-innovation) | `opportunity-scoring-and-concept-triage`, `curriculum-aligned-product-specification`, `bundle-and-series-architecture` |
| Pipeline stages | `2_opportunity_assessment`, `3_commercial_validation`, `4_product_specification` |
| Tools | `google_drive`, `google_sheets`, `google_docs`, `web_research`, `etsy_read_only` |
| Write scope | 02 - Shared Business Knowledge/Product Intelligence; 03 - Active Initiatives; 07 - Agent Working Memory/Product Innovation; 09 - Business Deliverables/Product Specifications |
| Memory and sources named | `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `02 - Shared Business Knowledge/Product Intelligence/`, `03 - Active Initiatives/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`, `07 - Agent Working Memory/`, `07 - Agent Working Memory/Product Innovation/`, `08 - Research and Evidence/`, `09 - Business Deliverables/`, `09 - Business Deliverables/Product Specifications/`, `11 - Staging and Review/` |
| Dependencies | `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-faceless-marketing`, `agent-seo-marketplace`; Drive; host |

### SEO & Marketplace Agent — `agent-seo-marketplace`

| Field | Content |
|---|---|
| Path | `agents/seo-marketplace/` (9 files) |
| Status | active |
| Purpose | Maximize organic marketplace discoverability and conversion on Etsy and Teachers Pay Teachers (TpT) through evidence-backed keyword research, rigorous listing-vs-deliverable audits, parent- and teacher-friendly copy, and conversion-focused mockup and listing-video briefs—without ever inventing search volumes, overclaiming product outcomes, or editing live listings without Owner approval. |
| Responsibilities | Inputs: `HOF-*` packages from `agent-customer-intelligence` and `agent-product-innovation`, verified product files, read-only Etsy/TpT marketplace data, shop performance metrics, and `02 - Shared Business Knowledge/`; Expected Outputs: |
| Reports to | `agent-chief-of-staff` |
| Authority | `operational`; phase 1 |
| Decision limits | Publish, edit, renew, or delete live Etsy or TpT listings without explicit Owner approval; Fabricate search volumes, keyword difficulty scores, competitor sales, or revenue projections; Self-approve instructional claims, developmental promises, or Science of Reading alignment in listing copy; Modify product pricing, run Etsy Ads, or activate discounts/coupons without Owner approval; Commit live shop analytics, listing datasets, or customer data into GitHub |
| Owner approvals (seo-marketplace) | `live-listing-publish-or-edit`, `pricing-and-discounts`, `expenditure`, `external-publishing`, `protected-memory-changes` |
| Skills (seo-marketplace) | `memory-retrieval`, `memory-handoff`, `approval-verification`, `decision-proposal`, `evidence-validation`, `marketplace-listing-optimization` |
| Workflows (seo-marketplace) | `marketplace-keyword-and-competitor-research`, `listing-audit-and-deliverable-verification`, `draft-listing-and-visual-brief-production` |
| Pipeline stages | `6_seo_assessment` |
| Tools | `google_drive`, `google_sheets`, `google_docs`, `web_research`, `etsy_read_only` |
| Write scope | 02 - Shared Business Knowledge/SEO Intelligence; 03 - Active Initiatives; 07 - Agent Working Memory/SEO and Marketplace; 09 - Business Deliverables/Listing Recommendations |
| Memory and sources named | `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `02 - Shared Business Knowledge/SEO Intelligence/`, `03 - Active Initiatives/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`, `07 - Agent Working Memory/`, `07 - Agent Working Memory/SEO and Marketplace/`, `08 - Research and Evidence/`, `09 - Business Deliverables/`, `09 - Business Deliverables/Listing Recommendations/`, `11 - Staging and Review/` |
| Dependencies | `agent-aeo-brand-authority`, `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-faceless-marketing`, `agent-product-innovation`; Drive; host |

External actors: `owner` (human); `skill-educational-quality-assurance` (skill at `skills/educational-quality-assurance/SKILL.md`, active, commissioned by CoS, writes QA records only). No Product Director, VA or Transformation Agent exists as a component.

## B. Skills

"Relevance" is relevance under the proposed structure (**Proposed**).

### `educational-quality-assurance`

| Field | Content |
|---|---|
| Path | `skills/educational-quality-assurance/SKILL.md` |
| Status | active |
| Purpose | Review phonics content against the taught inventory. |
| Scope | independent_on_demand |
| Agents allowed for educational-quality-assurance | `skill-educational-quality-assurance` |
| Invoked by | agents: -; stages: `5_independent_educational_qa`, `8b_gtm_educational_claim_qa` |
| When | Mandatory on-demand review commissioned by CoS for product specs, final files, decodable text and any educational claim in listing, AEO or marketing. Review … |
| Inputs | Target learner stage, taught phonics inventory and prerequisites, dialect/English variety, objectives, complete word/sentence/passage lists, page-by-page spec … |
| Outputs | QA schema record with review_type: educational_qa, verdict: pass / fail / needs_revision, findings, blocking_issues, reviewer and target. Attach target file … |
| Agent references | - |
| Relevance | Keep; new holder |

### `approval-verification`

| Field | Content |
|---|---|
| Path | `skills/shared/approval-verification/SKILL.md` |
| Status | active |
| Purpose | Check an approval without executing the proposed action. |
| Scope | shared |
| Agents allowed for approval-verification | `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-product-innovation`, `agent-seo-marketplace`, `agent-aeo-brand-authority`, `agent-faceless-marketing` |
| Invoked by | agents: `agent-aeo-brand-authority`, `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-faceless-marketing`, `agent-product-innovation`, `agent-seo-marketplace`; stages: `9_owner_approval`, `10_authorized_implementation` |
| When | Verify permission to perform a specific action, not general permission to pursue an initiative. Separate internal draft, product production/investment, … |
| Inputs | Authenticated actor (from trusted runtime), action and tool, exact destination/file ID/account, target ID, current version, immutable content digest, approval … |
| Outputs | Decision: AUTHORIZED / DENIED / OWNER ACTION REQUIRED / RECONCILIATION REQUIRED (handoff labels, not new schema enums). Include actor, action, … |
| Agent references | `agent-supplied` |
| Relevance | Keep |

### `controlled-pilot-assurance`

| Field | Content |
|---|---|
| Path | `skills/shared/controlled-pilot-assurance/SKILL.md` |
| Status | active |
| Purpose | Coordinate a controlled pilot and report its limits. |
| Scope | orchestrator_only |
| Agents allowed for controlled-pilot-assurance | `agent-chief-of-staff` |
| Invoked by | agents: `agent-chief-of-staff`; stages: - |
| When | Assess whether the existing workforce can execute one real business assignment safely, without publishing, spending or expanding permanent agents. Separate … |
| Inputs | Approved scope, agent roster and available invocation mechanism, current Git commit, skills/schema versions, protected test Drive folder authorization, … |
| Outputs | Pilot evidence register: task/agent, invocation proof, input versions, deliverable refs, acceptance criteria, QA/approval refs, write receipts, actual results, … |
| Agent references | - |
| Relevance | Keep |

### `decision-proposal`

| Field | Content |
|---|---|
| Path | `skills/shared/decision-proposal/SKILL.md` |
| Status | active |
| Purpose | Prepare a decision or protected change for review. |
| Scope | shared |
| Agents allowed for decision-proposal | `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-product-innovation`, `agent-seo-marketplace`, `agent-aeo-brand-authority`, `agent-faceless-marketing` |
| Invoked by | agents: `agent-aeo-brand-authority`, `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-faceless-marketing`, `agent-product-innovation`, `agent-seo-marketplace`; stages: `3_commercial_validation`, `9_owner_approval` |
| When | Minimize owner review time through decision-ready proposals. Trigger when options materially differ in cost, strategy, risk, scope, protected memory or … |
| Inputs | Task/initiative, current decision and owner mandate, evidence, alternatives including do nothing, cost and resource constraints, uncertainty and dependencies. |
| Outputs | Schema-valid proposed DEC or CHG record plus an 8-field approval packet attachment. Record approval request separately from actual APR. Use current schema … |
| Agent references | - |
| Relevance | Keep |

### `deliverable-quality-assurance`

| Field | Content |
|---|---|
| Path | `skills/shared/deliverable-quality-assurance/SKILL.md` |
| Status | active |
| Purpose | Review a submitted deliverable against its assignment. |
| Scope | orchestrator_only |
| Agents allowed for deliverable-quality-assurance | `agent-chief-of-staff` |
| Invoked by | agents: `agent-chief-of-staff`; stages: `8c_cos_deliverable_qa` |
| When | Review specialist output against the actual assignment, evidence and business usefulness before acceptance. Not a substitute for independent instructional QA. |
| Inputs | TASK/INIT, acceptance criteria, exact deliverable file ID/version/hash, author, evidence/assumptions, required format, approvals and QA refs. |
| Outputs | Current QA schema record: review_type deliverable_qa, target, reviewer, verdict pass/fail/needs_revision, findings and blocking issues. Attach version/hash, … |
| Agent references | - |
| Relevance | Keep |

### `evidence-validation`

| Field | Content |
|---|---|
| Path | `skills/shared/evidence-validation/SKILL.md` |
| Status | active |
| Purpose | Check claims and independent evidence before reuse. |
| Scope | shared |
| Agents allowed for evidence-validation | `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-product-innovation`, `agent-seo-marketplace`, `agent-aeo-brand-authority`, `agent-faceless-marketing`, `skill-educational-quality-assurance` |
| Invoked by | agents: `agent-aeo-brand-authority`, `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-faceless-marketing`, `agent-product-innovation`, `agent-seo-marketplace`; stages: `1_customer_research`, `2_opportunity_assessment`, `5_independent_educational_qa`, `6_seo_assessment`, `7_aeo_assessment`, `8_marketing_preparation`, `8b_gtm_educational_claim_qa`, `11_performance_review` |
| When | Turn research into traceable evidence rather than unsupported business assertions. Apply to customer, commercial, marketplace, educational, AEO and performance … |
| Inputs | Claim list, source locators, excerpts, collection dates, underlying metrics, prior EVD records, conflicting evidence, research question and scope. |
| Outputs | Schema-valid EVD records with origin, locator, finding, limitations, source type/status. Attachment claim ledger: claim, evidence refs, classification, source … |
| Agent references | - |
| Relevance | Keep |

### `initiative-prioritization`

| Field | Content |
|---|---|
| Path | `skills/shared/initiative-prioritization/SKILL.md` |
| Status | active |
| Purpose | Rank initiatives under budget and capacity limits. |
| Scope | orchestrator_only |
| Agents allowed for initiative-prioritization | `agent-chief-of-staff` |
| Invoked by | agents: `agent-chief-of-staff`; stages: - |
| When | Rank initiatives by commercial value and owner-time leverage, not research volume. Proposed initial scoring defaults for owner/CoS review. Not a change to … |
| Inputs | Backlog, Constitution objectives, DEC constraints, evidence, estimated cash/VA/owner hours, risks, dependencies, expected outcomes and opportunity cost. |
| Outputs | Ranked backlog table: INIT, objective, six ratings/evidence, score, unknown weight, gate status, recommendation, next action, agent, effort range, owner … |
| Agent references | - |
| Relevance | Keep |

### `knowledge-promotion`

| Field | Content |
|---|---|
| Path | `skills/shared/knowledge-promotion/SKILL.md` |
| Status | active |
| Purpose | Review shared knowledge and its downstream dependencies. |
| Scope | orchestrator_only |
| Agents allowed for knowledge-promotion | `agent-chief-of-staff` |
| Invoked by | agents: `agent-chief-of-staff`; stages: `11_performance_review` |
| When | CoS-only Category B review of provisional evidence into reusable shared knowledge. Protected strategic changes remain Category C. |
| Inputs | Candidate statement and scope, EVD refs, evidence assessment, prior KB versions, conflicting observations, applicability, review date, downstream dependencies. |
| Outputs | Schema-valid KB record plus promotion review attachment (decision, evidence, old/new versions, validation status, confidence, scope, contrary evidence, next … |
| Agent references | - |
| Relevance | Keep |

### `memory-handoff`

| Field | Content |
|---|---|
| Path | `skills/shared/memory-handoff/SKILL.md` |
| Status | active |
| Purpose | Verify writes and transfer work to a named receiver. |
| Scope | shared |
| Agents allowed for memory-handoff | `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-product-innovation`, `agent-seo-marketplace`, `agent-aeo-brand-authority`, `agent-faceless-marketing` |
| Invoked by | agents: `agent-aeo-brand-authority`, `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-faceless-marketing`, `agent-product-innovation`, `agent-seo-marketplace`; stages: `1_customer_research`, `2_opportunity_assessment`, `4_product_specification`, `6_seo_assessment`, `7_aeo_assessment`, `8_marketing_preparation` |
| When | Mandatory at a material checkpoint, delivery, interruption and before task completion. Preserve the baseline HOF handoff and write verification but make the … |
| Inputs | TASK/INIT records and expected versions, actor, deliverable reference/version, evidence, open gaps, receiving agent, exit test, reversal condition, proposed … |
| Outputs | Current agent-handoff.schema.json envelope: from/to agents, initiative/task IDs, outcome summary, deliverable refs, evidence refs, open gaps, reversal … |
| Agent references | `agent-handoff` |
| Relevance | Keep |

### `memory-health-review`

| Field | Content |
|---|---|
| Path | `skills/shared/memory-health-review/SKILL.md` |
| Status | active |
| Purpose | Check memory integrity and recovery coverage. |
| Scope | orchestrator_only |
| Agents allowed for memory-health-review | `agent-chief-of-staff` |
| Invoked by | agents: `agent-chief-of-staff`; stages: - |
| When | Maintain institutional knowledge without turning memory into a second business. Daily reconcile active tasks, weekly review performance/owner queue, monthly … |
| Inputs | Master Memory Index, registered IDs, Drive folder/file metadata, active records, prior approvals and decisions, write receipts, stale/conflict list, archived … |
| Outputs | Memory health register attachment: issue ID, layer/file ID, issue type, current/expected version, evidence, impact, severity, responsible agent, proposed … |
| Agent references | - |
| Relevance | Keep |

### `memory-retrieval`

| Field | Content |
|---|---|
| Path | `skills/shared/memory-retrieval/SKILL.md` |
| Status | active |
| Purpose | Retrieve scoped context before work or resumption. |
| Scope | shared |
| Agents allowed for memory-retrieval | `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-product-innovation`, `agent-seo-marketplace`, `agent-aeo-brand-authority`, `agent-faceless-marketing`, `skill-educational-quality-assurance` |
| Invoked by | agents: `agent-aeo-brand-authority`, `agent-chief-of-staff`, `agent-customer-intelligence`, `agent-faceless-marketing`, `agent-product-innovation`, `agent-seo-marketplace`; stages: `1_customer_research`, `2_opportunity_assessment`, `4_product_specification`, `5_independent_educational_qa`, `6_seo_assessment`, `7_aeo_assessment`, `8_marketing_preparation`, `8b_gtm_educational_claim_qa` |
| When | Mandatory before a significant task and again after an interruption, a change to a decision or a material revision of the assigned scope. Retrieve only what … |
| Inputs | Authenticated agent identity. TASK/INIT references. Objective. Requested domains. Target product, persona or topic. Required deliverables. Known prior context … |
| Outputs | Context manifest (draft JSON/Markdown attachment) plus links to existing schema-valid records. Include task_ref, initiative_ref, constitution_refs, … |
| Agent references | - |
| Relevance | Keep |

### `task-delegation`

| Field | Content |
|---|---|
| Path | `skills/shared/task-delegation/SKILL.md` |
| Status | active |
| Purpose | Assign work and verify acknowledgement or rework. |
| Scope | orchestrator_only |
| Agents allowed for task-delegation | `agent-chief-of-staff` |
| Invoked by | agents: `agent-chief-of-staff`; stages: - |
| When | Convert priorities into actionable assignments without transferring management authority to specialists. Trigger for each approved or delegated initiative and … |
| Inputs | INIT, priority rationale, registered agent roster, capacity/WIP, dependency records, context manifest, required output, available tools, approval tier and … |
| Outputs | TASK envelope (initiative_id, assigned_to, objective, acceptance_criteria, deliverables, dependencies) plus assignment brief, context refs, version, expected … |
| Agent references | - |
| Relevance | Keep; Director needs a scoped variant |

### `weekly-executive-review`

| Field | Content |
|---|---|
| Path | `skills/shared/weekly-executive-review/SKILL.md` |
| Status | active |
| Purpose | Prepare the weekly briefing and owner queue. |
| Scope | orchestrator_only |
| Agents allowed for weekly-executive-review | `agent-chief-of-staff` |
| Invoked by | agents: `agent-chief-of-staff`; stages: `11_performance_review` |
| When | Provide one decision-oriented weekly briefing (target 20–30 minutes), with midweek 10–15 minute exception review and optional brief daily digest. Follow the … |
| Inputs | Authoritative INIT/TASK/DEC/APR, verified performance and experiment records, agent handoffs, blocked work, capacity, current Constitution and prior weekly … |
| Outputs | - Executive summary: outcomes and 3 priorities (one paragraph). - KPI table: metric, current period, prior comparable period, variance, source, limitation. - … |
| Agent references | - |
| Relevance | Keep |

### `aeo-community-authority`

| Field | Content |
|---|---|
| Path | `skills/specialist/aeo-community-authority/SKILL.md` |
| Status | active |
| Purpose | Draft helpful answers and measure observed citations. |
| Scope | specialist |
| Agents allowed for aeo-community-authority | `agent-aeo-brand-authority` |
| Invoked by | agents: `agent-aeo-brand-authority`; stages: `7_aeo_assessment` |
| When | - |
| Inputs | Customer pain/persona/search-intent handoff, current product catalogue and verified claims, educational research, brand rules, available public channels and … |
| Outputs | Question register, topic authority map, source/trust matrix, answer briefs, claim ledger, community opportunity register, visibility test log and repeatable … |
| Agent references | - |
| Relevance | Keep; move to merged role |

### `customer-intelligence-research`

| Field | Content |
|---|---|
| Path | `skills/specialist/customer-intelligence-research/SKILL.md` |
| Status | active |
| Purpose | Research customer pain and distinguish purchase signals. |
| Scope | specialist |
| Agents allowed for customer-intelligence-research | `agent-customer-intelligence` |
| Invoked by | agents: `agent-customer-intelligence`; stages: `1_customer_research` |
| When | Turn real customer problems into prioritized, reusable opportunities for product, SEO, AEO and marketing. Trigger for a new audience, pain, declining … |
| Inputs | Task context, approved audience and product catalogue, existing persona/pain/knowledge records, customer reviews, shop data where authorized, public … |
| Outputs | Persona brief. Pain register. Evidence/contrary-evidence register. Substitute matrix. Persona-to-intent and pain-to-question map. Purchase journey. Opportunity … |
| Agent references | - |
| Relevance | Keep |

### `faceless-marketing-campaigns`

| Field | Content |
|---|---|
| Path | `skills/specialist/faceless-marketing-campaigns/SKILL.md` |
| Status | active |
| Purpose | Plan faceless marketing drafts and evaluate experiments. |
| Scope | specialist |
| Agents allowed for faceless-marketing-campaigns | `agent-faceless-marketing` |
| Invoked by | agents: `agent-faceless-marketing`; stages: `8_marketing_preparation` |
| When | - |
| Inputs | Customer HOF, verified files and QA for actual product claims, SEO query and applicable AEO briefs, brand rules/assets, available channel data, production … |
| Outputs | Channel rationale, messaging matrix, campaign calendar, exact scripts/storyboards/pin briefs, repurposing map, asset/license checklist, experiment tracking … |
| Agent references | - |
| Relevance | Held only by a planned role |

### `marketplace-listing-optimization`

| Field | Content |
|---|---|
| Path | `skills/specialist/marketplace-listing-optimization/SKILL.md` |
| Status | active |
| Purpose | Audit an Etsy listing or draft a controlled change. |
| Scope | specialist |
| Agents allowed for marketplace-listing-optimization | `agent-seo-marketplace` |
| Invoked by | agents: `agent-seo-marketplace`; stages: `6_seo_assessment` |
| When | - |
| Inputs | Target listing snapshot with date/ID/URL, current title/tags/category/attributes/description/images/video, product files and QA, price and available shop … |
| Outputs | Listing audit report, scored element matrix, keyword register, benchmark table, exact copy and media briefs, change packet, experiment and follow-up plan. … |
| Agent references | - |
| Relevance | Keep; move to merged role |

### `product-opportunity-and-va-specification`

| Field | Content |
|---|---|
| Path | `skills/specialist/product-opportunity-and-va-specification/SKILL.md` |
| Status | active |
| Purpose | Compare printable opportunities and draft a VA production specification. |
| Scope | specialist |
| Agents allowed for product-opportunity-and-va-specification | `agent-product-innovation` |
| Invoked by | agents: `agent-product-innovation`; stages: `2_opportunity_assessment`, `4_product_specification` |
| When | - |
| Inputs | Validated customer HOF, catalogue and existing product coverage, pain and demand evidence, comparable product observations, free substitutes, educational … |
| Outputs | Opportunity comparison and scoring workbook/table. Scenario model and assumptions. DEC packet. Full product specification with page table, word inventory, … |
| Agent references | - |
| Relevance | Keep; three holders; VA wording |

Permissions for every skill come from the invoking agent's `TOOLS.yaml`, action allowlist and the permission contract; a skill grants none.

## C. Workflows

### C.1 Pipeline `end-to-end-product-pipeline` (`workflows/end-to-end-product-pipeline.yaml`, active)

Trigger: an initiative run by a host through `scripts/workflow/runner.py` (no entrypoint in the repository).

| Stage | Owner | Inputs | Outputs | Depends on | Gate | On failure |
|---|---|---|---|---|---|---|
| `1_customer_research` | `agent-customer-intelligence` | - | `PER`, `PAIN`, `EVD`, `HOF` | - | `cos_evidence_and_dedup_check` (manual) | - |
| `2_opportunity_assessment` | `agent-product-innovation` | `PER`, `PAIN`, `EVD` | `OPP`, `HOF` | `1_customer_research` | `conservative_scoring_check` (manual) | - |
| `3_commercial_validation` | `agent-product-innovation` | `OPP` | `DEC` | `2_opportunity_assessment` | `cos_commercial_justification_check` (manual) | - |
| `4_product_specification` | `agent-product-innovation` | `DEC`, `PAIN` | `va_ready_spec`, `HOF` | `3_commercial_validation` | `spec_completeness_check` (manual) | - |
| `5_independent_educational_qa` | `skill-educational-quality-assurance` | `va_ready_spec` | `QA` | `4_product_specification` | `mandatory_pass_verdict` (runtime) | return_to_4_product_specification_and_block_progression |
| `6_seo_assessment` | `agent-seo-marketplace` | `va_ready_spec`, `QA` | `listing_audit`, `optimized_listing_draft`, `mockup_and_video_brief`, `HOF` | `5_independent_educational_qa` | `no_live_edit_before_owner_approval` (manual) | - |
| `7_aeo_assessment` | `agent-aeo-brand-authority` | `va_ready_spec`, `QA` | `AEO`, `authority_drafts`, `HOF` | `5_independent_educational_qa` | `community_rules_and_no_unapproved_posting` (manual) | - |
| `8_marketing_preparation` | `agent-faceless-marketing` | `optimized_listing_draft`, `mockup_and_video_brief` | `pinterest_plan`, `faceless_reel_script`, `content_calendar`, `HOF` | `6_seo_assessment` | `faceless_and_no_unapproved_publishing` (manual) | - |
| `8b_gtm_educational_claim_qa` | `skill-educational-quality-assurance` | `listing_audit`, `optimized_listing_draft`, `content_calendar` | `QA` | `6_seo_assessment`, `8_marketing_preparation` | `mandatory_pass_verdict_on_introduced_educational_claims` (runtime) | return_to_offending_gtm_stage_and_block_owner_approval |
| `8c_cos_deliverable_qa` | `agent-chief-of-staff` | `optimized_listing_draft`, `content_calendar`, `QA` | `QA` | `6_seo_assessment`, `8_marketing_preparation`, `8b_gtm_educational_claim_qa` | `independent_deliverable_completeness_and_formatting_recheck_before_owner_packet` (runtime) | return_to_author_and_block_owner_escalation |
| `9_owner_approval` | `owner` | `QA`, `optimized_listing_draft`, `content_calendar` | `APR` | `5_independent_educational_qa`, `8b_gtm_educational_claim_qa`, `8c_cos_deliverable_qa` | `explicit_level_3_owner_approval_required` (runtime) | - |
| `10_authorized_implementation` | `agent-chief-of-staff` | `APR` | - | `9_owner_approval` | `verify_apr_scope_version_and_expiry` (runtime) | halt_and_mark_owner_action_required |
| `11_performance_review` | `agent-chief-of-staff` | `APR` | `EXP`, `LL`, `KB` | `10_authorized_implementation` | `distinguish_correlation_from_causation_before_kb_promotion` (manual) | - |

Failure handling: named `on_fail` routes on stages 5, 8b, 8c; halt route on 10. The runner stops on missing, failed or stale QA or approval at stages 5, 8b, 8c and 10. Gates marked manual are agent instructions.

### C.2 Agent workflows (declarative steps, not executed by code)

| Agent | Workflow | Trigger | Steps | Workflow skills |
|---|---|---|---|---|
| `agent-aeo-brand-authority` | `aeo-question-and-entity-architecture` | cos_task_assignment | retrieve_master_index_and_existing_brand_records → map_verified_pains_and_buyer_questions → draft_answer_first_qa_and_entity_definitions → validate_instructional_claims_with_educational_qa → save_draft_deliverable_to_drive_and_verify_write → emit_handoff_to_cos_and_downstream_agents | - |
| `agent-aeo-brand-authority` | `citation-readiness-and-authority-audit` | cos_audit_request | inspect_existing_claims_and_entity_clarity → separate_verified_observations_from_untested_hypotheses → document_citation_gaps_without_fabricating_engine_results → stage_audit_report_in_drive_for_cos_review | - |
| `agent-aeo-brand-authority` | `seo-and-marketing-authority-alignment` | downstream_request_from_seo_or_marketing | provide_verified_sor_messaging_and_faq_snippets → confirm_claim_boundaries_and_disclaimers → handoff_to_requesting_agent | - |
| `agent-chief-of-staff` | `daily-triage-and-reconciliation` | daily | reconcile_active_initiatives → flag_blocked_and_owner_action_required → check_pending_approvals → log_material_developments | `memory-retrieval`, `task-delegation`, `initiative-prioritization`, `memory-handoff` |
| `agent-chief-of-staff` | `weekly-executive-review` | weekly | consolidate_agent_summaries → update_priority_register → review_completed_experiments → batch_level_3_approval_packets → publish_weekly_briefing_to_drive | `memory-retrieval`, `weekly-executive-review`, `decision-proposal`, `initiative-prioritization` |
| `agent-chief-of-staff` | `midweek-approval-checkpoint` | weekly_midweek | present_urgent_blockers_and_approvals → record_owner_decisions_to_ledger → unblock_downstream_agents | `memory-retrieval`, `decision-proposal`, `approval-verification`, `task-delegation` |
| `agent-chief-of-staff` | `product-to-listing-orchestration` | new_product_initiative_or_opportunity | route_to_customer_intelligence_if_unvalidated → route_to_product_innovation_for_spec_and_va_brief → commission_independent_educational_qa → route_to_seo_marketplace_for_listing_package → route_to_aeo_brand_authority_if_relevant → route_to_faceless_marketing_for_launch_content → commission_post_draft_qa_for_new_claims → submit_level_3_launch_approval_to_owner | `memory-retrieval`, `task-delegation`, `deliverable-quality-assurance`, `decision-proposal`, `approval-verification`, `memory-handoff` |
| `agent-chief-of-staff` | `monthly-memory-and-strategy-audit` | monthly | audit_knowledge_freshness_review_due → resolve_knowledge_conflicts → archive_completed_initiatives → review_kpis_and_bottlenecks | `memory-retrieval`, `memory-health-review`, `knowledge-promotion`, `evidence-validation` |
| `agent-chief-of-staff` | `controlled-pilot-assurance` | owner_authorized_pilot_readiness_review | verify_readiness_gate_and_sandbox_controls → review_negative_control_test_evidence → coordinate_scoped_business_pilot_without_external_effects → report_pilot_evidence_register_and_limits | `memory-retrieval`, `controlled-pilot-assurance`, `deliverable-quality-assurance`, `approval-verification` |
| `agent-customer-intelligence` | `pain-and-evidence-investigation` | cos_task_assignment | retrieve_master_index_and_existing_records → check_duplicate_control_and_prior_crosswalks → gather_and_tag_new_evidence_with_limitations → record_contrary_evidence_and_free_substitutes → update_provisional_registers_in_drive → emit_handoff_to_cos_and_downstream_agents | - |
| `agent-customer-intelligence` | `buyer-motivation-and-product-fit-verification` | cos_verification_request | inspect_actual_order_or_review_evidence_if_available → compare_paid_value_against_free_substitutes → document_reversal_conditions → deliver_verification_memo_to_cos | - |
| `agent-customer-intelligence` | `persona-language-and-question-extraction` | downstream_request_from_seo_aeo_or_marketing | extract_verified_customer_language_with_use_limits → map_persona_intent_and_inferred_questions → flag_untested_hypotheses_separately_from_observed_terms → handoff_to_requesting_agent | - |
| `agent-faceless-marketing` | `faceless-product-showcase-creation` | cos_task_assignment | retrieve_master_index_and_product_specs → select_verified_pain_hooks_and_customer_language → draft_faceless_script_storyboard_and_mockup_brief → verify_zero_live_action_and_zero_child_imagery → save_draft_deliverable_to_drive_and_verify_write → emit_handoff_to_cos_for_owner_approval | - |
| `agent-faceless-marketing` | `pinterest-and-organic-campaign-staging` | cos_campaign_request | confirm_product_release_authorization → draft_faceless_pin_copy_and_visual_specs → align_instructional_claims_with_aeo_and_eqa → stage_campaign_pack_in_drive_without_publishing | - |
| `agent-faceless-marketing` | `creative-compliance-and-refresh-review` | cos_review_request | audit_assets_against_faceless_and_sor_standards → separate_observed_performance_from_hypotheses → recommend_revisions_for_cos_and_owner_review | - |
| `agent-product-innovation` | `opportunity-scoring-and-concept-triage` | cos_task_assignment_or_ci_handoff | retrieve_master_index_catalogue_and_prior_decisions → evaluate_paid_differentiation_against_free_substitutes → score_opportunity_conservatively_with_explicit_gaps → emit_build_pilot_reposition_or_skip_recommendation_to_cos | - |
| `agent-product-innovation` | `curriculum-aligned-product-specification` | cos_approved_build_or_pilot_task | design_learning_objective_and_phonics_scope_sequence → author_controlled_word_sentence_lists_and_page_architecture → define_adult_error_correction_and_differentiation_notes → draft_va_build_brief_and_pricing_corridor_proposal → submit_draft_to_cos_for_independent_educational_qa | - |
| `agent-product-innovation` | `bundle-and-series-architecture` | cos_catalogue_optimization_request | audit_catalogue_overlap_and_progression_gaps → design_tiered_bundle_and_series_roadmap → prepare_level_3_owner_approval_packet_via_cos → emit_handoff_to_seo_and_marketing_after_approval | - |
| `agent-seo-marketplace` | `marketplace-keyword-and-competitor-research` | cos_task_assignment | retrieve_master_index_and_existing_keyword_banks → inspect_read_only_etsy_tpt_listings_and_tags → separate_observed_signals_from_unverified_hypotheses → save_evidence_tagged_keyword_ledger_to_drive | - |
| `agent-seo-marketplace` | `listing-audit-and-deliverable-verification` | cos_audit_request | compare_listing_promises_against_delivered_product_files → check_seo_structure_digital_delivery_and_ai_disclosure → draft_seller_audit_report_with_prioritized_fixes → submit_audit_and_remediation_packet_to_cos | - |
| `agent-seo-marketplace` | `draft-listing-and-visual-brief-production` | cos_launch_or_optimization_task | draft_title_13_tags_description_and_aeo_faq_block → design_mockup_carousel_and_listing_video_briefs → submit_instructional_claims_to_cos_for_independent_qa → prepare_level_3_owner_approval_packet_for_live_publish | - |

These declare no inputs, outputs, gates or failure handling. They inherit the agent's `AGENTS.md`. No reference to a missing or obsolete agent was found (validator).

### C.3 Records behind the pipeline names (Verified)

| Pipeline name | Record that exists | Can be stored today? |
|---|---|---|
| `PER`, `PAIN` | `deliverable`, type `customer_research` | type yes; Customer Intelligence has no write folder in layer `09` |
| `OPP` | `deliverable`, type `opportunity_assessment` | yes, with a `DELIV` ID |
| `va_ready_spec` | `SPEC` | yes |
| `listing_audit`, `optimized_listing_draft` | `LIST` | yes |
| `AEO` | `AEO` | yes |
| `EXP`, `LL` | none by that name; `observation` for lessons | not with those IDs |
| Built files | none | no |

### C.4 Behaviour that matters for the change (Verified)

| Behaviour | Where |
|---|---|
| 8c checks every deliverable of the initiative that is not a specification | `scripts/workflow/runner.py` |
| Anything in `Product Specifications` counts as a specification | `core/write_policy.py` |
| Gates read the latest verdict per review type and record | `core/write_policy.py` |
| A deliverable's author cannot be changed | `core/write_policy.py` |
| Extra fields in a record are accepted without a check | schemas allow additional properties; probed 2026-12-24 |
| The runner starts at stage 1 each time, reads no checkpoint and does not follow `on_fail` | `scripts/workflow/runner.py` |
| Claims QA is tested only if the author lists claims | `core/write_policy.py`, `scripts/workflow/runner.py` |
| Two agents may not share a workflow ID, whatever their status | `core/agent_integrity.py` |
| Unknown evidence scores 0 | `product-opportunity-and-va-specification` step 3 |

## D. Governance and architecture

| Topic | Path | Status | Notes |
|---|---|---|---|
| Global instructions, precedence | `AGENTS.md` | active, authoritative | Precedence order, guardrails |
| Agent registry and hierarchy rules | `governance/agent-registry-policy.yaml`; `core/agent_registry.py`; `core/agent_integrity.py` | active | Two authority levels; lifecycle statuses; tools |
| Authority and delegation | same, plus `core/authority_integrity.py` | active | One orchestrator; direct reports only |
| Approval tiers | `governance/approval-workflow.yaml` | active | Three levels, packet fields, cadence |
| Permissions | `governance/permission-contract.yaml` | active | 13 Drive layers; `qa_skill` role |
| Change control, guardrails | `governance/change-control.md`; `governance/technical-guardrails.md` | active | Material changes need owner approval |
| Accepted exceptions | `governance/integrity-exceptions.yaml` | active | Dated waivers |
| Skill allowlists | `skills/**/SKILL.md` frontmatter; `core/component_integrity.py` | active | `allowed_agents`, `scope`, `commissioned_by` |
| Action allowlists | `services/governance_service.py`; `scripts/governance/enforcer.py` | active | Default deny; two copies |
| Identity | `core/identity.py`; `core/execution_context.py` | active | Signed actor identity |
| Memory policy and source access | `services/memory_authz.py`; `services/memory_taxonomy.py`; `schemas/memory-taxonomy.yaml`; `services/retrieval_filters.py` | active | Classification and clearance |
| Write permissions | `core/write_policy.py` | active | Folders, record types, ownership, QA and handoff rules |
| Memory services | `services/`; `integrations/google_drive/` | active | See `docs/architecture/system-overview.md` §4 |
| Approvals at runtime | `services/approval_service.py`; `sign_approval.py` (since removed) | active | Owner signature, single use |
| QA policy | `skills/educational-quality-assurance/SKILL.md`; `skills/shared/deliverable-quality-assurance/SKILL.md`; `schemas/quality-review.schema.json` | active | Maker-checker |
| Workflow schema and gates | `core/workflow_engine.py`; `core/component_integrity.py` | active | Hardcoded mandatory gates |
| Record schemas | `schemas/` | active | 30 files |
| Configuration | `core/config.py`; `.env.example`; `pyproject.toml`; `.agents/plugins/learning-commons/` | active | Plugin unused by any component |
| Tests and validation | `tests/`; `scripts/validation/`; `.github/workflows/memory-eval.yml` | active | Lint, validator, five test groups, memory evaluation |

**Memory architecture and integrity findings** are reused, not repeated: ADR-0001, `docs/architecture/sys-08-system-integrity-report.md` (provisional), issue #69.

## E. Documentation

| Class | Items |
|---|---|
| Authoritative | `AGENTS.md`; `governance/`; `docs/architecture/system-overview.md`; `schemas/` and code for behaviour |
| Supporting (current) | ADR-0001, rollout runbook, migration note, wiki templates, SYS-06, SYS-08 report, command-centre contract, pilot plan, `README.md`, agent and skill files |
| Historical | MEM and SYS change records, memory PRD, skill pack 2.1 release notes (`docs/README.md`) |
| Duplicated | Action allowlists in two code files; validator reports low `duplicate-prose` items |
| Conflicting | Repository roster against the 2026-12-15 Drive Organisation Structure and master index (prior branch register); see AH-037 |
| May need updating | `README.md`, `system-overview.md` §5, command-centre contract, pilot plan, agent and skill files, `docs/README.md` |
| Not located | Agent Hierarchy PRD, Agent Transformation PRD, System Integrity PRD, any document titled workflow engineering plan. Searched: all branches by file name; Drive by title and text, 2026-12-24 |

Unmerged branch documents are not part of the existing system; see [08](./08-source-and-evidence-index.md).

## F. Appendix: every tracked file

| Path | Status | Class |
|---|---|---|
| `.agents/plugins/learning-commons/mcp_bridge.py` | active | plugin |
| `.agents/plugins/learning-commons/mcp_config.json` | active | plugin |
| `.agents/plugins/learning-commons/plugin.json` | active | plugin |
| `.env.example` | active | configuration or supporting |
| `.gitattributes` | active | configuration or supporting |
| `.github/workflows/memory-eval.yml` | active | CI |
| `.gitignore` | active | configuration or supporting |
| `AGENTS.md` | active | authoritative |
| `README.md` | active | configuration or supporting |
| `agents/aeo-brand-authority/AGENTS.md` | active | agent definition |
| `agents/aeo-brand-authority/EVALUATION.md` | active | agent definition |
| `agents/aeo-brand-authority/IDENTITY.md` | active | agent definition |
| `agents/aeo-brand-authority/MEMORY.md` | active | agent definition |
| `agents/aeo-brand-authority/README.md` | active | agent definition |
| `agents/aeo-brand-authority/RESPONSIBILITIES.md` | active | agent definition |
| `agents/aeo-brand-authority/SOUL.md` | active | agent definition |
| `agents/aeo-brand-authority/TOOLS.yaml` | active | agent definition |
| `agents/aeo-brand-authority/WORKFLOWS.yaml` | active | agent definition |
| `agents/chief-of-staff/AGENTS.md` | active | agent definition |
| `agents/chief-of-staff/EVALUATION.md` | active | agent definition |
| `agents/chief-of-staff/IDENTITY.md` | active | agent definition |
| `agents/chief-of-staff/MEMORY.md` | active | agent definition |
| `agents/chief-of-staff/README.md` | active | agent definition |
| `agents/chief-of-staff/RESPONSIBILITIES.md` | active | agent definition |
| `agents/chief-of-staff/SOUL.md` | active | agent definition |
| `agents/chief-of-staff/TOOLS.yaml` | active | agent definition |
| `agents/chief-of-staff/WORKFLOWS.yaml` | active | agent definition |
| `agents/customer-intelligence/AGENTS.md` | active | agent definition |
| `agents/customer-intelligence/EVALUATION.md` | active | agent definition |
| `agents/customer-intelligence/IDENTITY.md` | active | agent definition |
| `agents/customer-intelligence/MEMORY.md` | active | agent definition |
| `agents/customer-intelligence/README.md` | active | agent definition |
| `agents/customer-intelligence/RESPONSIBILITIES.md` | active | agent definition |
| `agents/customer-intelligence/SOUL.md` | active | agent definition |
| `agents/customer-intelligence/TOOLS.yaml` | active | agent definition |
| `agents/customer-intelligence/WORKFLOWS.yaml` | active | agent definition |
| `agents/faceless-marketing/AGENTS.md` | active | agent definition |
| `agents/faceless-marketing/EVALUATION.md` | active | agent definition |
| `agents/faceless-marketing/IDENTITY.md` | active | agent definition |
| `agents/faceless-marketing/MEMORY.md` | active | agent definition |
| `agents/faceless-marketing/README.md` | active | agent definition |
| `agents/faceless-marketing/RESPONSIBILITIES.md` | active | agent definition |
| `agents/faceless-marketing/SOUL.md` | active | agent definition |
| `agents/faceless-marketing/TOOLS.yaml` | active | agent definition |
| `agents/faceless-marketing/WORKFLOWS.yaml` | active | agent definition |
| `agents/product-innovation/AGENTS.md` | active | agent definition |
| `agents/product-innovation/EVALUATION.md` | active | agent definition |
| `agents/product-innovation/IDENTITY.md` | active | agent definition |
| `agents/product-innovation/MEMORY.md` | active | agent definition |
| `agents/product-innovation/README.md` | active | agent definition |
| `agents/product-innovation/RESPONSIBILITIES.md` | active | agent definition |
| `agents/product-innovation/SOUL.md` | active | agent definition |
| `agents/product-innovation/TOOLS.yaml` | active | agent definition |
| `agents/product-innovation/WORKFLOWS.yaml` | active | agent definition |
| `agents/seo-marketplace/AGENTS.md` | active | agent definition |
| `agents/seo-marketplace/EVALUATION.md` | active | agent definition |
| `agents/seo-marketplace/IDENTITY.md` | active | agent definition |
| `agents/seo-marketplace/MEMORY.md` | active | agent definition |
| `agents/seo-marketplace/README.md` | active | agent definition |
| `agents/seo-marketplace/RESPONSIBILITIES.md` | active | agent definition |
| `agents/seo-marketplace/SOUL.md` | active | agent definition |
| `agents/seo-marketplace/TOOLS.yaml` | active | agent definition |
| `agents/seo-marketplace/WORKFLOWS.yaml` | active | agent definition |
| `core/__init__.py` | active | code |
| `core/agent_integrity.py` | active | code |
| `core/agent_registry.py` | active | code |
| `core/authority_integrity.py` | active | code |
| `core/canonical.py` | active | code |
| `core/code_integrity.py` | active | code |
| `core/component_integrity.py` | active | code |
| `core/config.py` | active | code |
| `core/doc_integrity.py` | active | code |
| `core/exceptions.py` | active | code |
| `core/execution_context.py` | active | code |
| `core/findings.py` | active | code |
| `core/identity.py` | active | code |
| `core/logging.py` | active | code |
| `core/timeutil.py` | active | code |
| `core/workflow_engine.py` | active | code |
| `core/write_policy.py` | active | code |
| `docs/README.md` | active | supporting document |
| `docs/architecture/adr-0001-memory-architecture.md` | active | current document |
| `docs/architecture/mem-01-03-integration-plan.md` | active | historical document |
| `docs/architecture/mem-01-current-state-inventory.md` | active | historical document |
| `docs/architecture/mem-04-05-completion-report.md` | active | historical document |
| `docs/architecture/mem-06-08-design-and-runbook.md` | active | current document |
| `docs/architecture/mem-06-08-implementation-report.md` | active | historical document |
| `docs/architecture/mem-06-08-remediation-audit.md` | active | historical document |
| `docs/architecture/mem-schema-migration.md` | active | current document |
| `docs/architecture/sys-01-system-integrity-audit.md` | active | historical document |
| `docs/architecture/sys-02-legacy-removal.md` | active | historical document |
| `docs/architecture/sys-03-agent-integrity.md` | active | historical document |
| `docs/architecture/sys-04-reference-integrity.md` | active | historical document |
| `docs/architecture/sys-06-test-coverage.md` | active | current document |
| `docs/architecture/sys-08-independent-audit.md` | active | historical document |
| `docs/architecture/sys-08-system-integrity-report.md` | active | current document |
| `docs/architecture/system-overview.md` | active | current document |
| `docs/architecture/wiki-page-templates.md` | active | current document |
| `docs/contracts/executive-command-centre-contract.md` | active | current document |
| `docs/pilot/controlled-business-pilot-plan.md` | active | current document |
| `docs/prd/memory-architecture-prd-issues-15-17.md` | active | historical document |
| `docs/releases/pp-agents-os-2.1/REVIEW.md` | active | historical document |
| `docs/releases/pp-agents-os-2.1/SKILL-MANIFEST.json` | active | historical release record |
| `docs/releases/pp-agents-os-2.1/TECHNICAL-REMEDIATION.md` | active | historical document |
| `docs/releases/pp-agents-os-2.1/TESTS.md` | active | historical document |
| `governance/agent-registry-policy.yaml` | active | authoritative |
| `governance/approval-workflow.yaml` | active | authoritative |
| `governance/change-control.md` | active | authoritative |
| `governance/integrity-exceptions.yaml` | active | authoritative |
| `governance/permission-contract.yaml` | active | authoritative |
| `governance/technical-guardrails.md` | active | authoritative |
| `integrations/command_centre/__init__.py` | active | code |
| `integrations/command_centre/gateway.py` | active | code; no runtime caller |
| `integrations/google_drive/drive_memory.py` | active | code |
| `integrations/google_drive/transport.py` | active | code |
| `integrations/plugins/__init__.py` | active | code |
| `integrations/plugins/registry.py` | active | code |
| `pyproject.toml` | active | configuration or supporting |
| `schemas/_base.schema.json` | active | schema |
| `schemas/agent-handoff.schema.json` | active | schema |
| `schemas/approval.schema.json` | active | schema |
| `schemas/change-proposal.schema.json` | active | schema |
| `schemas/decision.schema.json` | active | schema |
| `schemas/deliverable.schema.json` | active | schema |
| `schemas/entity.schema.json` | active | schema |
| `schemas/evaluation-dataset.schema.json` | active | schema |
| `schemas/evaluation-report.schema.json` | active | schema |
| `schemas/evidence.schema.json` | active | schema |
| `schemas/initiative.schema.json` | active | schema |
| `schemas/knowledge-page.schema.json` | active | schema |
| `schemas/knowledge.schema.json` | active | schema |
| `schemas/memory-taxonomy.yaml` | active | schema |
| `schemas/memory-update.schema.json` | active | schema |
| `schemas/merge-proposal.schema.json` | active | schema |
| `schemas/observation.schema.json` | active | schema |
| `schemas/owner-instruction.schema.json` | active | schema |
| `schemas/promotion-proposal.schema.json` | active | schema |
| `schemas/provenance.schema.json` | active | schema |
| `schemas/quality-review.schema.json` | active | schema |
| `schemas/relationship.schema.json` | active | schema |
| `schemas/retrieval-benchmark.schema.json` | active | schema |
| `schemas/retrieval-profile.schema.json` | active | schema |
| `schemas/retrieval-request.schema.json` | active | schema |
| `schemas/retrieval-result.schema.json` | active | schema |
| `schemas/rollout-state.schema.json` | active | schema |
| `schemas/schema-versions.yaml` | active | schema |
| `schemas/task.schema.json` | active | schema |
| `schemas/weekly-briefing.schema.json` | active | schema |
| `scripts/evaluation/run_memory_eval.py` | active | code |
| `sign_approval.py` | removed after this inventory | code |
| `scripts/governance/enforcer.py` | active | code |
| `scripts/validation/schema_validator.py` | active | code |
| `scripts/validation/system_inventory.py` | active | code |
| `scripts/validation/validate_repo.py` | active | code |
| `scripts/workflow/runner.py` | active | code; no runtime caller |
| `services/__init__.py` | active | code |
| `services/approval_service.py` | active | code |
| `services/canonical_registry.py` | active | code |
| `services/consistency_service.py` | active | code |
| `services/content_safety.py` | active | code |
| `services/governance_service.py` | active | code |
| `services/graph_memory_service.py` | active | code |
| `services/handoff_service.py` | active | code; no runtime caller |
| `services/knowledge_wiki_service.py` | active | code |
| `services/memory_audit.py` | active | code |
| `services/memory_authz.py` | active | code |
| `services/memory_backup.py` | active | code |
| `services/memory_cache.py` | active | code |
| `services/memory_evaluation_suite.py` | active | code |
| `services/memory_interfaces.py` | active | code |
| `services/memory_service.py` | active | code |
| `services/memory_taxonomy.py` | active | code |
| `services/observation_learning_service.py` | active | code |
| `services/retrieval_evaluation.py` | active | code; no runtime caller |
| `services/retrieval_explainability.py` | active | code |
| `services/retrieval_filters.py` | active | code |
| `services/retrieval_ranker.py` | active | code |
| `services/retrieval_semantic.py` | active | code |
| `services/retrieval_service.py` | active | code |
| `services/rollout_controller.py` | active | code |
| `services/session_memory.py` | active | code |
| `services/validation_service.py` | active | code |
| `services/writer_lock.py` | active | code |
| `skills/educational-quality-assurance/SKILL.md` | active | skill |
| `skills/shared/approval-verification/SKILL.md` | active | skill |
| `skills/shared/controlled-pilot-assurance/SKILL.md` | active | skill |
| `skills/shared/decision-proposal/SKILL.md` | active | skill |
| `skills/shared/deliverable-quality-assurance/SKILL.md` | active | skill |
| `skills/shared/evidence-validation/SKILL.md` | active | skill |
| `skills/shared/initiative-prioritization/SKILL.md` | active | skill |
| `skills/shared/knowledge-promotion/SKILL.md` | active | skill |
| `skills/shared/memory-handoff/SKILL.md` | active | skill |
| `skills/shared/memory-health-review/SKILL.md` | active | skill |
| `skills/shared/memory-retrieval/SKILL.md` | active | skill |
| `skills/shared/task-delegation/SKILL.md` | active | skill |
| `skills/shared/weekly-executive-review/SKILL.md` | active | skill |
| `skills/specialist/aeo-community-authority/SKILL.md` | active | skill |
| `skills/specialist/customer-intelligence-research/SKILL.md` | active | skill |
| `skills/specialist/faceless-marketing-campaigns/SKILL.md` | active | skill |
| `skills/specialist/marketplace-listing-optimization/SKILL.md` | active | skill |
| `skills/specialist/product-opportunity-and-va-specification/SKILL.md` | active | skill |
| `tests/conftest.py` | active | test |
| `tests/contract/test_boundaries.py` | active | test |
| `tests/contract/test_schema_registry.py` | active | test |
| `tests/contract/test_schemas.py` | active | test |
| `tests/contract/test_storage_adapter_conformance.py` | active | test |
| `tests/evaluation/baselines/memory_eval_baseline_v1.json` | active | test |
| `tests/evaluation/datasets/memory_eval_v1.json` | active | test |
| `tests/evaluation/test_mem07_evaluation_and_regression.py` | active | test |
| `tests/evaluation/test_retrieval_benchmark.py` | active | test |
| `tests/fixtures/ledger.py` | active | test |
| `tests/fixtures/memory.py` | active | test |
| `tests/fixtures/records.py` | active | test |
| `tests/fixtures/synthetic-records.json` | active | test |
| `tests/integration/test_client_interchange.py` | active | test |
| `tests/integration/test_coordinator_concurrency.py` | active | test |
| `tests/integration/test_cross_agent_consistency.py` | active | test |
| `tests/integration/test_history_and_read_failures.py` | active | test |
| `tests/integration/test_hybrid_retrieval.py` | active | test |
| `tests/integration/test_mem_06_07_08_integration.py` | active | test |
| `tests/integration/test_memory_architecture_integration.py` | active | test |
| `tests/integration/test_memory_service.py` | active | test |
| `tests/integration/test_no_unfenced_retry.py` | active | test |
| `tests/integration/test_pipeline_end_to_end.py` | active | test |
| `tests/integration/test_retrieval_parity.py` | active | test |
| `tests/integration/test_rollout_and_rollback.py` | active | test |
| `tests/integration/test_shared_writer_lock.py` | active | test |
| `tests/integration/test_writer_fencing.py` | active | test |
| `tests/security/test_audit_rules.py` | active | test |
| `tests/security/test_both_clients.py` | active | test |
| `tests/security/test_boundary_bypass.py` | active | test |
| `tests/security/test_cross_agent_governance.py` | active | test |
| `tests/security/test_governance_security.py` | active | test |
| `tests/security/test_memory_security.py` | active | test |
| `tests/security/test_observation_governance.py` | active | test |
| `tests/security/test_retrieval_authorization.py` | active | test |
| `tests/security/test_write_authority.py` | active | test |
| `tests/unit/test_agent_integrity.py` | active | test |
| `tests/unit/test_agent_registry_and_workflows.py` | active | test |
| `tests/unit/test_audit_remediations_and_command_centre.py` | active | test |
| `tests/unit/test_authority_integrity.py` | active | test |
| `tests/unit/test_ci_gates.py` | active | test |
| `tests/unit/test_component_integrity.py` | active | test |
| `tests/unit/test_controls.py` | active | test |
| `tests/unit/test_core.py` | active | test |
| `tests/unit/test_doc_integrity.py` | active | test |
| `tests/unit/test_final_remediation.py` | active | test |
| `tests/unit/test_graph_memory_service.py` | active | test |
| `tests/unit/test_identity.py` | active | test |
| `tests/unit/test_integrity_gate.py` | active | test |
| `tests/unit/test_knowledge_wiki_service.py` | active | test |
| `tests/unit/test_learning_commons_bridge.py` | active | test |
| `tests/unit/test_mem04_remediation.py` | active | test |
| `tests/unit/test_observation_learning_service.py` | active | test |
| `tests/unit/test_remediation_controls.py` | active | test |
| `tests/unit/test_retrieval_ranker.py` | active | test |
| `tests/unit/test_semantic_and_config.py` | active | test |
| `test_sign_approval.py` | removed after this inventory | test |
| `tests/unit/test_skill_pack.py` | active | test |
| `tests/unit/test_sys02_legacy_removal.py` | active | test |
| `tests/unit/test_system_inventory.py` | active | test |
| `tests/unit/test_windows_compatibility.py` | active | test |
| `tests/unit/test_workstreams.py` | active | test |
| `tests/unit/test_workstreams_memory_service.py` | active | test |
| `workflows/end-to-end-product-pipeline.yaml` | active | workflow |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version (`acd402d`) |
| 0.3 | 2026-12-24 | C.3 and C.4 added; missing sources updated |
| 0.4 | 2026-12-24 | three behaviours added to C.4 |
