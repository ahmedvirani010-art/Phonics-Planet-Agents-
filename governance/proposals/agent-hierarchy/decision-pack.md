# Hierarchy Decision Pack (#44)

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.0 DRAFT |
| Revision date | 2026-12-24 (UTC) |
| Status | **DRAFT. Not for signature. Nothing approved or implemented** |
| Why draft | the PRD, the package ZIP and the two DOCX files have not been compared directly; no independent review |
| Code baseline | `feat/cos-baseline` @ `0bd0561` |
| Replaces | the 2026-12-23 pack (one new agent) |

## Owner brief

**Proposal.** Nine active and two planned roles. You → Chief of Staff → Product Director and Independent QA. The Director leads the specialists. QA never answers to the Director.

**Where it stands.** The design is written. No code has changed. Building is blocked until a person reviews it (#45) and you sign the exact version (#46).

**Not proven.** No agent has been observed running on a live host. No evidence shows today's six agents are a bottleneck.

### What you decide

| ID | Decision | Recommendation | Blocks |
|---|---|---|---|
| D1 | Name the human reviewer. Give role, independence statement, verdict. You said a review was done; none of the three is on record. An AI review does not count | name a person who did not write the design | #45 |
| D2 | Approve the exact version and hash, with each permission (`P-`), gate (`G-`) and record (`S-`) change | only after D1 passes | #46 |
| D3 | The 15 December organisation documents do not allow an agent to assign tasks. Supersede them? | yes, by a dated decision | #46 |
| D4 | Who accepts commercial validation? Your earlier worksheet said the Director | Director recommends, Chief of Staff decides | #46 |
| D5 | Your stage list is kept. The design adds control steps inside stages. Keep them? | keep; review after one product | #46 |
| D6 | UFLI reference edition and date | take them from your own copy | curriculum QA of any product |
| D7 | Four unreviewed code commits sit on another branch. Once merged, **every approval is refused until you add a public key** | review them separately, under #69 | #47 |
| D8 | Order before building | #69 fixes, then read limits, then pull request #35, then hierarchy | #47 |
| D9 | Memory gaps: empty constitution, unclassified records, no per-folder read check | fix first; or accept in writing with a review date | #48 |
| D10 | `APR-000001` was last recorded as pending and expires 2026-12-28 | decide or let it expire knowingly | - |

**Please also confirm two replacements.** Your earlier worksheet gave the Director "complete control" over product development (OD-02); your newer brief gives no control over QA, and this pack follows the newer one. It also said transformation documents stay in Drive only (OD-08); on 2026-12-24 you chose a redacted copy on GitHub.

## 1. Current and proposed hierarchy

Current: you → Chief of Staff → five specialist agents; Educational QA is a skill, not an agent.

```text
owner
└── agent-chief-of-staff
    ├── agent-product-director
    │   ├── agent-opportunity-intelligence
    │   ├── agent-customer-intelligence
    │   ├── agent-instructional-intelligence
    │   ├── agent-product-architect
    │   ├── agent-seo-aeo-listing-optimizer
    │   ├── agent-performance-analyst
    │   ├── agent-development               planned, Phase 2
    │   └── agent-content-distribution      planned, Phase 2
    └── agent-independent-qa
```

Source: [09](./09-target-specification.md) section 1. Current system: [02](./02-existing-system-inventory.md).

## 2. Roles: nine active, two planned

Active: Chief of Staff, Product Director, Opportunity Intelligence, Customer Intelligence, Instructional Intelligence, Product Architect, SEO-AEO-Listing Optimizer, Performance Analyst, Independent QA. Planned: Development, Content Distribution. No Transformation Agent. Mandates: [09](./09-target-specification.md) section 3.

## 3. Reporting and delegation

As the tree shows. The Chief of Staff is the only enterprise orchestrator. The Director assigns work only to its six active specialists, inside an approved initiative. If the Director is unavailable, the Chief of Staff may delegate directly, with the reason logged. Nothing goes to a planned role. Table: [09](./09-target-specification.md) section 4.

## 4. Responsibility boundaries

| Role | May not |
|---|---|
| Director | write decisions; commission, choose, change or waive QA; change approved specifications; accept deliverables; approve anything reserved to you |
| Specialists | approve; hand work to each other; write another role's records |
| Independent QA | write anything but verdicts |
| Planned roles | do anything |

All 13 refusals and the rights: [13](./13-decision-authority-matrix.md) sections 2 and 3.

## 5. RACI

[13](./13-decision-authority-matrix.md) section 4. One accountable role per activity.

## 6. Old-to-new mapping

| Today | Becomes |
|---|---|
| Chief of Staff, Customer Intelligence | unchanged |
| Product Innovation | Opportunity Intelligence, Instructional Intelligence, Product Architect |
| SEO Marketplace and AEO Brand Authority | SEO-AEO-Listing Optimizer |
| Faceless Marketing | Content Distribution (planned) |
| Educational QA actor | Independent QA agent; the skill stays as its method |
| none | Product Director, Performance Analyst, Development (planned) |

Old IDs stay readable. Detail: [05](./05-agent-and-component-migration-matrix.md) section 1.

## 7. Skills and workflows

One product skill splits into three. Eight package workflow IDs are renamed to avoid clashes. Retired items are deprecated, not deleted. [09](./09-target-specification.md) section 8; [05](./05-agent-and-component-migration-matrix.md) sections 2, 3 and 7.4.

## 8. Stage map

[11](./11-workflow-operating-model.md) section 4 puts your stages first and the control steps inside them. Stage labels follow the code, so numbers differ from your brief:

| Your brief | Design |
|---|---|
| Commercial Triage; Customer Pain; 3A; 3B | 1; 2; 3A; 3B |
| Independent Educational QA | 4 |
| SEO/AEO/Listing Draft | 5 |
| Build (owner); Final Artifact QA | 5b; 5c |
| GTM Claim QA; Completeness and Evidence QA | 8b; 8c |
| Owner Approval; Implementation; Performance Review | 9; 10; 11 |

Stage 8 is bypassed. 8b and 8c need no stage 8 output. 5c inspects the exported files. A changed file loses its pass.

## 9. Phase 1 and Phase 2

Phase 1: nine active roles, no content distribution, no delegation to planned roles. Phase 2: Development and Content Distribution, only after a new approval. Inactive capabilities: [09](./09-target-specification.md) section 9.

## 10. Independent QA authority

Reports to the Chief of Staff. Reads the exact target and its hash. Writes verdicts only. No agent may change a verdict; a dispute means a new review. A failed or stale verdict stops the pipeline. Every verdict names the target version and file hashes and the QA identity. [11](./11-workflow-operating-model.md) section 5.

## 11. UFLI deviation controls

Every deviation is a record with: reference and edition or date; sequence or skill; page and item; expected; actual; category; severity; instructional impact; rationale; correction or mitigation; reviewer disposition; owner approval status. Your decision is a separate record that the gate checks. No endorsement or affiliation is claimed. [09](./09-target-specification.md) section 6.1.1.

## 12. Memory and context

Least privilege. Clearance `internal` for every new role. Each role has its own working memory. No new memory service. [25](./25-role-access-matrix.md). Read limits are not enforced today (K-F3).

## 13. Decision register

D1 to D10 above. Full history with options: [07](./07-owner-decisions-and-open-questions.md).

## 14. Migration and rollback

Six commits. New roles stay `planned` until one atomic switch. Before the switch: finish or reassign open work. Rollback reverts that one commit; new IDs and records stay readable. Triggers: a gate bypass, a lost record, an extra right. **Rollback with real records is untested.** [05](./05-agent-and-component-migration-matrix.md) section 7; [23](./23-phase-b-migration-and-tests.md).

## 15. Target version and SHA-256

Target specification: [09](./09-target-specification.md) **version 0.8**. The approval set, each file's SHA-256 and one combined SHA-256 are in [17](./17-implementation-readiness-assessment.md) section 5. **They are provisional.** They become final after the supplied files are compared.

## Conflicts between sources

| Conflict | Resolution in the design |
|---|---|
| Package: QA has a dotted line to the Director. Your brief: no control | no dotted line (Q-05) |
| Package: eight workflow IDs clash with existing ones | renamed ([05](./05-agent-and-component-migration-matrix.md) 7.4) |
| Worksheet: VA builds. Brief and QA report: you build | you build in Phase 1 (Q-16) |
| Worksheet: Director has complete control | replaced, for you to confirm |
| 15 December matrix: agents may not assign tasks | open (D3) |
| QA report findings F-01 to F-11 | mapped in [01](./01-source-material-digestion.md) |
| Package text errors | [10](./10-package-corrections.md) |

These rest on the recorded digest of the package and documents. A direct comparison is outstanding.

## Blockers

| Gate | Blocker |
|---|---|
| Final hash | the four source files are not supplied |
| #45 | no human reviewer on record |
| #46 | #45; then your signature |
| #47, #48 | #46; D7, D8, D9 |
| #49 | #47, #48 |
| Operational claim | no live host |

## After approval: order of work

| Step | Content | Issue |
|---|---|---|
| 0 | #69 control gaps; read limits; pull request #35 | #69 |
| C1 | levels and IDs | #47 |
| C2 | new roles as `planned` | #47 |
| C3, C4 | write rules, record fields, two pipeline files | #47 |
| C5 | permissions and context | #48 |
| C6 | one switch | #47, #48 |
| then | independent QA | #49 |

Detail: [06](./06-integration-roadmap.md), [23](./23-phase-b-migration-and-tests.md).

## Reviewer sheet (#45)

| Field | Entry |
|---|---|
| Reviewer name and role | |
| Independence: did not write any reviewed file | |
| Commit and files reviewed | |
| Result per acceptance item of #41–#45 (PASS / FAIL / BLOCKED, with evidence) | |
| Defects and severity | |
| Verdict (PASS / CONDITIONAL PASS / FAIL) | |
| Date | |

## Approval form (#46)

Leave empty until #45 passes and the hash is final.

| Field | Entry |
|---|---|
| Specification version | |
| Combined SHA-256 | |
| Role roster and statuses | |
| Reporting structure | |
| Decision rights | |
| Delegation boundaries | |
| QA independence | |
| Workflow stage map | |
| Migration scope | |
| Exclusions | |
| Approved by, date, decision record | |
