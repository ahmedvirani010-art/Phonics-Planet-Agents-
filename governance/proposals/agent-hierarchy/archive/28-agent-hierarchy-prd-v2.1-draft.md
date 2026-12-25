# 28 — Agent hierarchy PRD, version 2.1.4 DRAFT

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 2.1.4 |
| Revision date | 2026-12-25 |
| Status | **PROPOSED. Draft for the owner. Not approved.** Version 2.0 is the owner's own text and is kept unchanged in [27](../27-agent-hierarchy-prd-v2.md) |
| Replaces | 2.0 as the working draft, by the owner's choice of 2026-12-25 |
| Approval set | the hash list in [17](./17-implementation-readiness-assessment.md) section 5. This file is on it |

## Changes from version 2.0

Everything not listed is the owner's wording.

| Section | Why |
|---|---|
| title | version; status stays Proposed |
| 2.2 | the chart left out the two planned roles |
| 4 | "optional" here, "bypassed" in section 9: one wording. A changed file loses its pass |
| 5 | QA evidence, verdict and approval were not kept apart; no lock on an issued verdict |
| 6 | exact limits of the assignment right; approved by the owner on 2026-12-25 (D3), not in force until the signed build is live |
| 6 | the matching refusals |
| 6 | QA write rights (owner, 2026-12-25) |
| 6 | the matching refusals |
| 9 | same Stage 8 wording |
| 10 | the rollback limit was not disclosed |
| 11 | prerequisites and the live-host rule were missing |
| 3, 12 | specialist delegation by D3, not in force yet |
| 6, 12 | risk acceptance cannot replace the constitution and classification prerequisites (D9) |
| 7 | what least privilege means for reading (owner, 2026-12-25) |
| 7 | last paragraph: role-to-knowledge assignments are in 25 and 14 section 6, for #46; only code enforcement is left to #48. 2.0 left the assignments to the implementation workstream |
| 11 | exact prerequisites; three approval levels; the bar for pull request #35, checked by the code reviewer (D22) |
| 12 | testable wording |
| 12 | approval is tied to one document set; CI is not acceptance |

---

Product Requirements Document (PRD)

Phonics Planet — Agent Hierarchy Revision

Version: 2.1.4 DRAFT  
Date: 25 December 2026  
Status: Proposed — Pending Independent QA and Owner Approval  
Repository: Phonics-Planet-Agents-

## 1. Purpose

Establish a revised agent hierarchy that separates:

- Strategic coordination and governance.
- Product lifecycle management.
- Specialist research and execution.
- Independent quality assurance.
- Performance monitoring and organisational learning.

The revised structure must support autonomous, coordinated execution while retaining clear accountability, controlled delegation, independent QA and owner-level decision rights.

## 2. Target Organisational Structure

### 2.1 Reporting hierarchy

Project Owner

- Final strategic and business authority.
- Approves reserved decisions and controlled actions.
- Owns business direction and risk acceptance.

Chief of Staff (CoS)

- Enterprise-level orchestrator.
- Reports directly to Project Owner.
- Strategic coordination, portfolio governance, priority management and escalation.
- Supervises Product Director and Independent QA.

Product Director

- Reports to Chief of Staff.
- Accountable for product lifecycle execution.
- Manages specialist allocation, sequencing, dependencies and stage gates.
- Cannot override independent QA or owner-reserved decisions.

Product Director's direct reports:

- Opportunity Intelligence
- Customer Intelligence
- Instructional Intelligence
- Product Architect
- SEO-AEO-Listing Optimizer
- Performance Analyst

Independent QA

- Reports directly to Chief of Staff.
- Operates independently of Product Director and product authors.
- Provides independent QA verdicts and remediation findings.

### 2.2 Organisational chart

```text
Project Owner
├── Chief of Staff
│ ├── Product Director
│ │ ├── Opportunity Intelligence
│ │ ├── Customer Intelligence
│ │ ├── Instructional Intelligence
│ │ ├── Product Architect
│ │ ├── SEO-AEO-Listing Optimizer
│ │ ├── Performance Analyst
│ │ ├── Development (planned, Phase 2)
│ │ └── Content Distribution (planned, Phase 2)
│ │
│ └── Independent QA
│
└── Owner-reserved decisions and approvals
```

### 2.3 Phase 2 positions

These positions must remain registered as planned, non-delegable roles until formally activated:

- Development
- Content Distribution

No Phase 1 workflow may assume that these agents are available.

## 3. Role Responsibilities

| Role | Primary accountability |
|---|---|
| Chief of Staff | Enterprise orchestration, governance, prioritisation, escalation and owner coordination |
| Product Director | Product portfolio execution, specialist delegation (**D3, not in force yet**), lifecycle management and stage gates |
| Opportunity Intelligence | Commercial opportunity identification, competitor analysis and product opportunity triage |
| Customer Intelligence | Buyer pain points, customer language, unmet needs and competitor review gaps |
| Instructional Intelligence | Phonics pedagogy, instructional sequencing, skill progression and UFLI mapping |
| Product Architect | Product structure, specifications, instructional requirements and build-ready documentation |
| Independent QA | Independent educational, technical and deliverable quality assurance |
| SEO-AEO-Listing Optimizer | SEO, AEO, marketplace listing optimisation and listing content |
| Performance Analyst | Post-launch performance analysis, commercial monitoring and evidence-based recommendations |
| Development (Phase 2) | Product production and technical development |
| Content Distribution (Phase 2) | Marketing, distribution and external content execution |

Each role must have its own:

- Charter and scope.
- Reporting relationship.
- Authority and prohibitions.
- Knowledge/context requirements.
- Tool and skill permissions.
- Input/output contracts.
- Standard workflows.
- Escalation rules.
- QA requirements.

A workflow capability must not automatically be treated as a separate agent.

## 4. Canonical Product Lifecycle

The following workflow is the authoritative target process.

| Stage | Responsible role | Deliverable |
|---|---|---|
| 1. Commercial Triage | Opportunity Intelligence | Opportunity assessment and shortlist |
| 2. Targeted Customer Pain | Customer Intelligence | Buyer pain and competitor-gap brief |
| 3A. Instructional Design | Instructional Intelligence | Instructional framework and sequence |
| 3B. Product Architecture | Product Architect | Build-ready product specification |
| 4. Independent Educational QA | Independent QA | Version-bound QA verdict |
| 5. SEO/AEO/Listing Draft | SEO-AEO-Listing Optimizer | Optimised listing and discovery content |
| 5b. Build/Production | Project Owner (Phase 1) | Actual product files |
| 5c. Final Artifact QA | Independent QA | Final deliverable QA report |
| 8. Content Distribution | Content Distribution (Phase 2) | Marketing and distribution plan |
| 8b. Independent GTM Claim QA | Independent QA | Verification of educational claims |
| 8c. CoS Completeness QA | Chief of Staff | Completeness and evidence review |
| 9. Owner Approval | Project Owner | Approval decision |
| 10. Authorised Implementation | Authorised actor | Approved external action |
| 11. Post-launch Review | Performance Analyst | Performance report and recommendations |

Mandatory workflow rules

- Customer Intelligence is engaged only for opportunities selected at Stage 1.
- Stage 3A must precede Stage 3B.
- Stage 4 must be completed before progression to listing preparation.
- QA must assess the exact version and hash of the reviewed deliverable.
- Stage 5c must inspect actual exported product files, not merely the product specification.
- Stage 8 is inactive in Phase 1.
- Stages 8b and 8c remain mandatory.
- Neither depends on Stage 8 outputs.
- Activation of Stage 8 requires separate Phase 2 approval.
- Re-editing a reviewed file cancels its Stage 5c pass.
- Owner approval must precede actions reserved for the Project Owner.
- Performance analysis must feed back into product and commercial decisions.

## 5. Independent Quality Assurance

Independent QA is a separate organisational function, not merely a skill invoked by the Product Director.

Reporting and commissioning

- Product Director identifies the need for QA.
- Product Director submits the review request to CoS.
- CoS commissions Independent QA.
- Independent QA reports its verdict to CoS.
- Product Director receives findings for remediation.
- Failed deliverables return for correction and re-review.

QA coverage

- Educational accuracy.
- Phonics skill progression.
- UFLI sequence alignment.
- Product completeness.
- Answer-key accuracy.
- File and formatting integrity.
- Listing and marketing claim accuracy.
- Final exported artifact verification.

Evidence, verdict and approval are different things

- QA evidence and reports: test results and the written report. They open no gate.
- QA verdict: the formal PASS, FAIL or BLOCKED. Only Independent QA issues it.
- Deliverable approval: Chief of Staff acceptance at Stage 8c and Project Owner approval at Stage 9. A PASS is not an approval.

A verdict is bound to the QA identity and to the exact version and hash reviewed. Once issued, nobody changes it. A correction is a new verdict that names the old one.

UFLI evidence requirements

Every recorded deviation must include:

- Exact UFLI reference, version and date.
- Relevant sequence or skill.
- Page/item reference.
- Expected versus actual sequence.
- Deviation category and severity.
- Instructional impact.
- Rationale.
- Proposed correction or mitigation.
- Reviewer disposition.
- Owner-approval status.

UFLI alignment must not be represented as endorsement, certification or affiliation.

The existing Educational QA skill remains the controlled QA method used by the Independent QA agent. Do not create parallel QA logic.

## 6. Authority and Delegation

Chief of Staff

Retains:

- Enterprise-level orchestration.
- Strategic prioritisation.
- Cross-agent coordination.
- Escalation management.
- Portfolio oversight.
- Owner Approval Inbox coordination.
- Final implementation decision coordination.

Product Director

May:

- **Approved by the Project Owner on 2026-12-25 (decision D3), not in force until the signed build is live; until then only the Chief of Staff assigns:** assign work to its six approved active direct reports, only inside an initiative the Project Owner approved, subject to Chief of Staff authority and existing approval controls.
- Coordinate product execution.
- Manage dependencies and product stage gates.
- Request independent QA through CoS.
- Return deficient deliverables for correction.
- Escalate unresolved matters to CoS.

May not:

- Override CoS strategic decisions.
- Direct or commission Independent QA independently.
- Approve its own work or specialist deliverables.
- Authorise owner-reserved actions.
- Promote governed knowledge without the required authority.
- Create agents or change organisational authority.
- Alter the approved scope.
- Assign work to Independent QA, a planned role or any other unauthorised role.

Independent QA

May:

- Review assigned deliverables.
- Create its own evidence, reports and verdict records, in the Quality Assurance folder only.
- Issue PASS, FAIL or BLOCKED verdicts.
- Identify deficiencies.
- Require remediation through the accountable management chain.

May not:

- Approve its own work.
- Modify the original deliverable to manufacture a passing result.
- Change an issued verdict, or file a new passing one over a failed one without a Chief of Staff commission that names it.
- Approve a deliverable or take any owner-reserved decision.
- Accept unresolved blocking findings on behalf of the owner.

Owner-reserved authority

The Project Owner retains decisions relating to:

- Business strategy and major product direction.
- Pricing and expenditure.
- Publishing and external commercial actions.
- Organisational architecture changes.
- Protected or authoritative knowledge.
- Git remote and other specifically reserved operations.
- Explicit risk acceptance. It cannot replace the constitution and classification prerequisites (section 11, item 4; decision D9).

Routine research and drafting should not require unnecessary per-task approval records. Existing approval controls must remain proportionate to action risk.

## 7. Agent Memory and Knowledge Architecture

The hierarchy must use the existing governed memory architecture.

Requirements:

- Each agent receives role-specific knowledge and context.
- Shared knowledge remains centrally governed.
- Agents retrieve information according to their authorised scope.
- Specialist findings remain distinguishable from validated knowledge.
- Knowledge promotion follows existing approval controls.
- Provenance and source references must be preserved.
- Historical agent identifiers and records must remain traceable.
- Access permissions must follow least-privilege principles.
- The Product Director and each specialist read the index, the constitution, shared knowledge and their own work, plus the exact records their task, handoff or assigned initiative names. Independent QA keeps its own read scope.

The hierarchy project must not rebuild the memory services already covered under Issues #15–#22.

Which role may read and write which knowledge is specified in [25](./25-role-access-matrix.md) and [14](./14-cross-agent-knowledge-protocol.md) section 6. Both are part of the design approved under Issue #46. Enforcing it in code belongs to the implementation workstream, Issue #48.

## 8. Workflow Engineering Requirements

All standard workflows must use centrally governed, reusable prompts and execution contracts.

Each workflow must define:

- Trigger and eligibility conditions.
- Responsible agent.
- Required inputs.
- Context and memory retrieval.
- Execution instructions.
- Permitted tools.
- Output schema.
- Evidence requirements.
- Handoff destination.
- Failure and retry behaviour.
- Escalation conditions.
- QA requirements.
- Completion criteria.

Custom prompts may be used only where a genuine specialist requirement cannot be handled by the standard workflow.

Agents must not independently invent new workflow stages, bypass mandatory gates or delegate to unauthorised roles.

## 9. Phase Management

Phase 1 — Current operating model

- Nine active roles.
- Project Owner performs production/build activities.
- Product Director coordinates product execution.
- Independent QA operates under CoS.
- SEO, AEO and listing optimisation remain separate sub-workflows within one agent.
- Stage 8 (Content Distribution) is inactive. Stages 8b and 8c remain mandatory.
- Existing owner approval and governance controls remain active.

Phase 2 — Planned expansion

- Activate Development.
- Activate Content Distribution.
- Approve their charters, permissions, tools and workflows.
- Integrate them into the existing stage map.
- Perform regression and independent QA before activation.

Phase 2 activation requires explicit approval. Planned roles must not be treated as operational capabilities.

## 10. Migration and Compatibility

The implementation must:

- Map every existing agent ID to its new role, retained status or deprecated status.
- Split Product Innovation responsibilities into:
- Opportunity Intelligence.
- Instructional Intelligence.
- Product Architect.
- Consolidate SEO Marketplace and AEO Brand Authority into SEO-AEO-Listing Optimizer.
- Retain AEO as a distinct sub-workflow.
- Reconcile Faceless Marketing with planned Content Distribution.
- Preserve historical IDs, tasks, handoffs and memory records.
- Update registry references, skill allowlists and workflow ownership.
- Remove contradictory active reporting references.
- Maintain compatibility with existing memory and governance services.

No historical records are to be deleted as part of the migration.

Rollback with real operational records is untested. Before release, synthetic tests of migration, rollback and historical-record preservation must pass. The real-record limit stays disclosed until the Project Owner accepts it or approves a rehearsal on a copy.

No Transformation Agent is to be introduced.

## 11. Implementation Workstreams

| Issue | Deliverable |
|---|---|
| #40 | Overall hierarchy programme coordination |
| #41 | Existing hierarchy and implementation reconciliation |
| #42 | Residual knowledge-corpus and agent-to-source mapping |
| #43 | Runtime context and retrieval verification |
| #44 | Revised hierarchy decision pack and target specification |
| #45 | Independent QA of the proposed hierarchy |
| #46 | Owner approval of exact target specification |
| #47 | Registry, reporting and workflow routing implementation |
| #48 | Agent-specific knowledge and context assignments |
| #49 | Independent hierarchy implementation QA |

Dependencies and existing evidence from Issues #15–#22, #25–#32, #36–#39 and #69 must be reused.

Implementation (#47, #48) starts only when all of these hold:

1. Specification approval: #46 is signed for the exact hash list, after a human PASS in #45.
2. The mandatory #69 controls, listed one by one in the issue register, are on the baseline, tested there and independently checked. The verdict lock is one of them.
3. The Project Owner's public key is on the baseline.
4. The constitution text and the record classification are reviewed, approved and in place (D9). Risk acceptance does not replace this.
5. Pull request #35 is accepted by the code reviewer and merged. Its live services stay off and are tested separately.
6. The baseline and its permission controls are re-verified.
7. Implementation authorisation: the Project Owner gives a separate yes to start.

Three approval levels are kept apart: design progression, specification approval, implementation authorisation. Only the first has been given.

A live-host test (#43) is not needed to build. It must pass before go-live.

Do not duplicate existing memory, registry validation, dependency mapping or general system-integrity work.

## 12. Acceptance Criteria

The revised hierarchy is accepted only when the following conditions are met.

Organisational integrity

All nine active roles have approved definitions.

Two Phase 2 roles are correctly classified as planned.

Reporting lines are unambiguous.

CoS remains the sole enterprise orchestrator.

Independent QA reports directly to CoS.

Product Director has bounded delegation authority, within the limits of D3 in section 6.

Workflow integrity

All canonical stages have defined owners.

All handoffs have defined input/output contracts.

Mandatory QA gates cannot be bypassed.

Stage 5c verifies actual exported files.

Phase 1 operates without Stage 8.

Stage 8b and 8c remain executable without Stage 8.

Owner approval remains enforced.

Governance and memory

Agent IDs and permissions are reconciled.

Skill allowlists are updated.

Memory access is role-specific.

Historical records remain accessible.

No unauthorised knowledge promotion occurs.

No Transformation Agent is introduced.

Independent technical QA

Registry validation passes.

Reporting relationships are acyclic.

Delegation and identity checks pass.

Positive and negative workflow tests pass.

QA independence is tested.

Failed and stale QA verdicts are rejected.

UFLI deviation evidence is validated.

Synthetic migration, rollback and historical-record preservation tests pass. The real-record limit is disclosed.

An issued verdict cannot be changed. QA cannot write outside its folder.

Existing system-integrity regression tests pass.

Final approval

Independent reviewer issues a PASS verdict.

Critical and high-severity findings are resolved or explicitly risk-accepted. This route is closed for the constitution (K-F1) and classification (K-F2): both must be fixed first (D9).

Implementation matches the approved specification.

Exact specification version and SHA-256 are recorded. This PRD, the decision pack and the target specification are covered by the same hash list. Any substantive change to a listed file cancels the approval until a new review and signature.

A live-host test passes before go-live. A passing CI run alone is not acceptance.

Project Owner approves implementation.

## 13. Explicit Exclusions

This PRD does not authorise:

- Immediate deployment of all 11 roles.
- Direct copying of the proposed ZIP over existing agent directories.
- Unapproved registry or permission changes.
- Rebuilding the memory architecture.
- A new Transformation Agent.
- Phase 2 execution.
- Live Google Drive migration.
- External publishing, spending or other owner-reserved actions.
- Closing implementation issues solely because documentation or code has been completed.

## 14. Definition of Done

The agent hierarchy transformation is complete when:

- The approved organisational structure is implemented.
- All active roles have consistent charters and permissions.
- All workflows follow the canonical lifecycle.
- Independent QA operates through the approved reporting structure.
- Memory and knowledge assignments are integrated.
- Existing capabilities and historical records are preserved.
- System-integrity and hierarchy-specific regression tests pass.
- Independent final QA confirms implementation against the approved specification.
- Project Owner formally accepts the completed transformation.

Governing principle: One enterprise orchestrator, one product execution owner, clearly bounded specialist responsibilities, independent QA and explicit owner authority.
