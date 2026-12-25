# Hierarchy Decision Pack (#44)

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.12 DRAFT |
| Revision date | 2026-12-25 (UTC) |
| Status | **DRAFT. Not for signature. Nothing approved or implemented** |
| Why draft | human QA (#45) is pending, by your decision of 2026-12-25 |
| PRD | [2.1 draft](./28-agent-hierarchy-prd-v2.1-draft.md), PROPOSED. Your 2.0 is kept unchanged |
| Source files | PRD v2.0, ZIP, QA report and customization note: compared 2026-12-25 |
| Code baseline | `feat/cos-baseline` @ `0bd0561` |
| Replaces | the 2026-12-23 pack (one new agent) |

## Three approvals, kept apart

| Level | Means | State |
|---|---|---|
| 1 Design progression | planning and documents may go on | given 2026-12-24 for version 0.5; you confirmed this limit (D17) |
| 2 Specification approval | you sign the exact version and hashes, after human QA | **not given** |
| 3 Implementation authorisation | building may start, once every blocker below is cleared | **not given** |

## Owner brief

**Proposal.** Nine active and two planned roles. You → Chief of Staff → Product Director and Independent QA. The Director leads the specialists. QA never answers to the Director.

**Where it stands.** The design is written. No hierarchy code exists. Control fixes for today's six agents (#69) are on this branch and not live. Building is blocked until a person reviews it (#45) and you sign the exact version (#46).

**Not proven.** No agent has been observed running on a live host. No evidence shows today's six agents are a bottleneck.

### What you decide

| ID | Decision | Recommendation | Blocks |
|---|---|---|---|
| D1 | Two human reviewers, by your choice of 2026-12-25 (D22): one for the design and teaching content (#45), one for the code (#69 fixes and pull request #35). Name, role, independence. An AI review does not count | people who wrote none of it; the second must read code | #45 and all building |
| D2 | Approve the exact version and hash, with each permission (`P-`), gate (`G-`) and record (`S-`) change | only after D1 passes | #46 |
| D6 | UFLI reference edition and date. You have no copy; you plan a website connector to fetch it | until it exists, attach the official file, or read the edition from a manual | curriculum QA of any product |
| D7 | The control fixes are now on this branch, tested by the author. Once merged to the baseline, **every approval is refused until you add a public key** | make the key on your own device with the [signing page](../../../../scripts/approval/owner-signing-page.html); send only the public file; then allow the merge | #47 |

The full list, with smaller items: [07](./07-owner-decisions-and-open-questions.md), owner decision register.

**Settled by you on 2026-12-25** (design text only, not the #46 approval):

| ID | Your choice |
|---|---|
| D11 | You approve initiatives, specifications and reserved actions. Not each research or drafting task |
| D12 | QA is fully independent. The Director may only read verdicts |
| D13 | A weak idea is held. Stage 1 stops only for a hard reason |
| D14 | The note you sent is current. Products cite Common Core ELA, 2010 |
| D4 | The Director recommends on commercial validation. The Chief of Staff decides. Replaces your earlier worksheet answer |
| D5 | Your stage list stays, with the control steps inside it. Review after one product |
| D8 | Order: #69 fixes, then pull request #35, then the 11-role build |
| D9 | Fix the empty constitution and the missing classification **before** the build. The constitution is approved and in Drive. The record levels are approved; you run the script that writes them. **Accepting the risk instead is not an option** |
| D15 | Independent QA reads research (`08`), deliverables (`09`), the index and constitution, and the exact records a deliverable under review names. Nothing else. Replaced by D21 once the build is live |
| D16 | A live-host test must pass before go-live. Review and building may go on once their own gates pass |
| D17 | Your approval of version 0.5 was Level 1 only |
| D18 | Pull request #35 needs its code and permission changes accepted by the reviewer. Live services stay off until tested separately |
| D22 | Two human reviewers: design, and code. Replaces D19 |
| D3 | **Approved with limits.** The Director may assign work only to its six active specialists, only inside an initiative you approved, under the Chief of Staff and today's approval controls. It may not create agents, change approved scope, assign to anyone else or override the Chief of Staff. **Gives no permission until the signed build is live** |
| D21 | **Approved.** QA reads shared knowledge (`02`) itself, and records the Chief of Staff names when ordering the review. **Not in force until the signed build is live.** Amends D15 |
| D23 | You approve twice: the specification at stage 4, before listing work and the build; the release at stage 9, before implementation. **Already in the design** ([09](./09-target-specification.md), [11](./11-workflow-operating-model.md), [13](./13-decision-authority-matrix.md)); you confirmed it on 2026-12-25. PRD 2.1 names stage 9 only: a known gap for the reviewer |
| K-F1 | Constitution version 2 approved and saved in Drive |
| D20 | Need-to-know reading. A role opens its own work and the records its task or handoff names, not every folder. The first review form would have failed on this (HR-15) |
| QA folder | QA keeps its evidence, reports and verdicts in the Quality Assurance folder only |

**`APR-000001`** (D10) asks for paid production of one product. Its own packet advises holding that build, and its conditions are still open. It expires 2026-12-28, 01:08 UTC. Recommendation: let it expire. The product stays on hold, and a new request can be made later.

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

One line per agent, in plain words. If a line is shorter than the exact rule, the rule counts: [09](./09-target-specification.md) sections 3 to 6, [13](./13-decision-authority-matrix.md).

| Agent | Job | Makes | May not | Reports to |
|---|---|---|---|---|
| **Chief of Staff** | Runs the operation. Sets priority, orders QA, accepts finished work | initiatives, decision records, approval requests for you | take a decision reserved to you; change a QA verdict | you |
| **Product Director** | Moves a product through the stages, inside an initiative you approved | tasks for its six specialists (D3, once the signed build is live); the release package | create agents; override the Chief of Staff; write decisions; commission, choose, change or waive QA; change approved specifications; accept deliverables; approve anything reserved to you | Chief of Staff |
| **Opportunity Intelligence** | Checks if an idea is worth making | first screening; business case | stop an idea; it only recommends | Director |
| **Customer Intelligence** | Finds what buyers need, in their own words | customer brief, with evidence | decide on an idea; it only recommends | Director |
| **Instructional Intelligence** | Plans the teaching: order, words, UFLI map | teaching blueprint | approve a UFLI deviation | Director |
| **Product Architect** | Turns the teaching plan into a build-ready specification | product specification; list of the files you built | approve its own specification | Director |
| **SEO-AEO-Listing Optimizer** | Writes the listing so buyers and AI search find it | keywords, listing draft, AEO content | publish or edit a live listing | Director |
| **Performance Analyst** | Reads results after launch | performance review, with suggestions | change a product, price or listing | Director |
| **Independent QA** | Checks work it did not write | evidence, reports, verdicts | edit the deliverable; review its own work; change an issued verdict; approve a deliverable; take a decision reserved to you; write outside its folder | Chief of Staff |
| **Development**, **Content Distribution** (planned) | none until Phase 2 | nothing | do anything; no access | Director |

- **All six specialists** approve nothing, hand no work to each other and never write another role's records.
- **You** approve the specification at stage 4 and the release at stage 9. In Phase 1 you also build the files.
- **Reading:** section 12.

No Transformation Agent.

## 3. Reporting and delegation

As the tree shows. The Chief of Staff is the only enterprise orchestrator. **D3, approved with limits, not in force yet:** the Director assigns work only to its six active specialists, inside an initiative you approved. If the Director is unavailable, the Chief of Staff may delegate directly, with the reason logged. Nothing goes to a planned role. Table: [09](./09-target-specification.md) section 4.

## 4. Responsibility boundaries

The "May not" column in section 2, and the line on all specialists below it. All 13 Director refusals and the full rights: [13](./13-decision-authority-matrix.md) sections 2 and 3.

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

[11](./11-workflow-operating-model.md) section 4 puts your stages first and the control steps inside them. Stage labels are those of your PRD and of the code:

| Stage | Label |
|---|---|
| Commercial Triage; Customer Pain; 3A; 3B | 1; 2; 3A; 3B |
| Independent Educational QA, then your approval of the specification | 4 |
| SEO/AEO/Listing Draft | 5 |
| Build (owner); Final Artifact QA | 5b; 5c |
| GTM Claim QA; Completeness and Evidence QA | 8b; 8c |
| Owner Approval; Implementation; Performance Review | 9; 10; 11 |

**Stage 8 is inactive in Phase 1. Stages 8b and 8c remain mandatory. Neither depends on stage 8 outputs. Activation of stage 8 requires separate Phase 2 approval.** 5c inspects the exported files. A changed file loses its pass.

## 9. Phase 1 and Phase 2

Phase 1: nine active roles, stage 8 inactive, no delegation to planned roles. Phase 2: Development and Content Distribution, only after a new approval. Inactive capabilities: [09](./09-target-specification.md) section 9.

## 10. Independent QA authority

Reports to the Chief of Staff. Reads the exact target and its hash.

| Thing | Who | Effect |
|---|---|---|
| Evidence and reports | QA, in its folder | none on a gate |
| Verdict | QA only | opens or shuts a gate |
| Deliverable approval | Chief of Staff at 8c; you at stage 4 (the specification) and stage 9 (the release) | a QA pass is not an approval |

A verdict is tied to the QA identity and to one exact version and hash. Once issued, nobody changes it, you included. A dispute means a new review with a new record. You approved this lock (`G-10`) on 2026-12-25. It is built and tested on the working branch under **#69**. **It is not on the baseline yet:** there, QA or you can still rewrite an issued verdict (AH-096, AH-103).

A failed or stale verdict stops the pipeline. Every verdict names the target version and file hashes and the QA identity. [11](./11-workflow-operating-model.md) section 5.

## 11. UFLI deviation controls

Every deviation is a record with: reference and edition or date; sequence or skill; page and item; expected; actual; category; severity; instructional impact; rationale; correction or mitigation; reviewer disposition; owner approval status. Your decision is a separate record that the gate checks. No endorsement or affiliation is claimed. [09](./09-target-specification.md) section 6.1.1.

## 12. Memory and context

Need-to-know (D20). Clearance `internal` for every new role. Each role has its own working memory. No new memory service. [25](./25-role-access-matrix.md). Read limits, QA included, are built on this branch, not on the baseline (K-F3).

## 13. Decision register

D1 to D23 above. Full history with options: [07](./07-owner-decisions-and-open-questions.md).

## 14. Migration and rollback

Six commits. New roles stay `planned` until one atomic switch. Before the switch: finish or reassign open work. Rollback reverts that one commit; new IDs and records stay readable. Triggers: a gate bypass, a lost record, an extra right. **Rollback with your real records has never been tested.** Only a scratch copy with made-up records was tried, and only that it loads. Migration, rollback and history tests on made-up records must pass before release: [15](./15-simulation-and-acceptance-plan.md) section 3.1. [05](./05-agent-and-component-migration-matrix.md) section 7; [23](./23-phase-b-migration-and-tests.md).

## 15. Target version and SHA-256

Target specification: [09](./09-target-specification.md) **version 1.5**. PRD: **version 2.1.4 draft**. Both are on one list of eleven files, with this design set, in [17](./17-implementation-readiness-assessment.md) section 5.

Combined SHA-256: `f986df50ec507b4993319e2199f51204e0ad60cdd6f5d332f6886ced4bb34cce`

**Waiting for human QA. Not for signature yet.** The listed files now carry your answers on D3 and D21. Any substantive change to a listed file cancels an approval until a new review and a new signature. This pack explains the set; it is not on the list and approves nothing by itself.

## What the supplied files changed

| Item | Now in the design |
|---|---|
| US English in every product | 09 section 6.1.2 |
| US Common Core standard per objective | 09 section 6.1.2 |
| Conservative revenue; star listings left out or discounted | 11 section 3.3 |
| Keyword and tag competition in the business case | 11 section 3.3 |
| Each listing graded, with likely reasons | 12 section 7.1 |
| Context, instructions, escalation and QA per stage | 11 section 4.1 |
| QA verdict BLOCKED | 09 item `S-9` |

Findings AH-088 to AH-114 in [04](./04-consistency-and-conflict-register.md). PRD text: [27](../27-agent-hierarchy-prd-v2.md).

## Conflicts between sources

| Conflict | Resolution in the design |
|---|---|
| Package: QA has a dotted line to the Director. Your brief: no control | no dotted line (Q-05) |
| Package: eight workflow IDs clash with existing ones | renamed ([05](./05-agent-and-component-migration-matrix.md) 7.4) |
| Worksheet: VA builds. Brief and QA report: you build | you build in Phase 1 (Q-16) |
| Worksheet: Director has complete control | replaced, for you to confirm |
| Note against PRD: approvals, dotted line | PRD followed, confirmed by you (D11, D12) |
| PRD: stage 8 "optional" in section 4, "bypassed" in section 9 | one wording: inactive in Phase 1 (PRD 2.1) |
| PRD chart leaves out the two planned roles under the Director | kept there, planned |
| 15 December matrix: agents may not assign tasks | replaced by you (D3), from the day the build is live |
| Worksheet: the Director accepts commercial validation | replaced by you: the Chief of Staff decides (D4) |
| QA report findings F-01 to F-11 | mapped in [01](./01-source-material-digestion.md) |
| Package text errors | [10](./10-package-corrections.md) |

## Blockers

| Gate | Blocker |
|---|---|
| #45 | human QA deferred; no reviewer named (two needed) |
| #46 | #45; then your signature |
| #47, #48 | all of: Level 2 (#46); each mandatory #69 row on the baseline and checked, `G-10` included; your public key (D7); the approved classification levels written to Drive (D9; the constitution is in place); pull request #35 accepted and merged (D18); the baseline re-verified; then Level 3. Exact rows: [24](./24-issue-progress-register.md) section 4 |
| #49 | #47, #48; the synthetic migration, rollback and history tests |
| Go-live | live-host test passes (D16); no host yet |

## After approval: order of work

| Step | Content | Issue |
|---|---|---|
| 0 | mandatory #69 rows, `G-10` included; then pull request #35 | #69, #35 |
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
| Result per criterion: fill the list in the [QA checklist](./qa-checklist.md) (PASS / FAIL / BLOCKED, with evidence) | |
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
