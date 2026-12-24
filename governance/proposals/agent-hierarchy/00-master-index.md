# 00 — Master index and executive summary

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.5 |
| Revision date | 2026-12-24 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED |
| Sources | [08](./08-source-and-evidence-index.md) |
| Depends on | all documents below |
| Unresolved | outstanding decisions in [07](./07-owner-decisions-and-open-questions.md) |

## Executive summary

**What this is.** A design to move from six agents and a QA skill to nine active and two planned agents. Planning only: no agent, skill, permission, workflow, record or issue has changed.

**What changed in version 0.5** (after AI review R2, which failed version 0.4)

- Waiting handoffs can be closed only by their sender or you, and pending approvals only by you. Version 0.4 said otherwise.
- Each permission and gate change now names its file and function.
- The Director returns work through the handoff and never changes a deliverable's status.
- Each role may write only its own output folder.
- Visual briefs keep the rule: no person on camera, no child image.
- New: a test guide for you, [20](./20-owner-test-guide.md). About an hour.

**What changed in version 0.4** (after AI review R1, which failed version 0.3)

- Each stage has one actor. Seven steps were split out; no new owner approval was added.
- The 13 current pipeline stages keep their IDs and order. Screening is a new step in front.
- The listing is finalised after the built files pass QA.
- Claims QA runs on every listing. An author can no longer avoid it by declaring no claims.
- Old and new agent files can load together: eight workflow IDs change.
- Drain and rollback lists cover every open item type. A wrong statement about resuming runs is withdrawn.
- The performance analyst stores your exports, because code refuses that write to the Chief of Staff.
- You supply hashes, page images and one test print per product. No agent tool can do that.
- Owner time is now a measure, and one baseline product on today's pipeline is recommended first.

**What version 0.3 set:** screening apart from validation, listed Director rights, three product skills, six QA checks, stage contracts, one knowledge route, capability classes, migration states.

**What is unresolved.** All 74 findings stay open. The PRDs named in the brief were not found. Open work under old IDs, live host behaviour and Etsy export fields are unverified.

**What needs owner approval.** Outside reviewer or written exception (Q-18), UFLI edition and naming (Q-15), new-role exception (Q-26), baseline product (Q-30), number of steps (Q-31), repository visibility (Q-17), older organisation documents (Q-02), then the roster and hash list (Q-03, Q-28). The rest is in 07.

**Ready for implementation:** nothing.

**Ready for the next step:** your own test with 20, then the outside review under #45. Phase B design can be drafted in parallel, at the risk of rework.

**Must not be implemented yet:** new agents, permissions, schemas, pipeline, skills, Drive folders, and any deprecation.

## Documents

| No. | Document | Version | Role |
|---|---|---|---|
| 01 | [Source digestion](./01-source-material-digestion.md) | 0.4 | evidence |
| 02 | [Existing system inventory](./02-existing-system-inventory.md) | 0.4 | evidence |
| 03 | [Current against target](./03-current-vs-target-comparison.md) | 0.4 | analysis |
| 04 | [Conflict register](./04-consistency-and-conflict-register.md) | 0.5 | analysis |
| 05 | [Migration matrix](./05-agent-and-component-migration-matrix.md) | 0.5 | normative |
| 06 | [Integration roadmap](./06-integration-roadmap.md) | 0.5 | normative |
| 07 | [Owner decisions and outstanding decisions report](./07-owner-decisions-and-open-questions.md) | 0.5 | decisions |
| 08 | [Source and evidence index](./08-source-and-evidence-index.md) | 0.5 | evidence |
| 09 | [Target specification](./09-target-specification.md) | 0.5 | normative |
| 10 | [Package corrections](./10-package-corrections.md) | 0.5 | normative |
| 11 | [Workflow operating model](./11-workflow-operating-model.md) | 0.5 | normative |
| 12 | [Agent performance framework](./12-agent-performance-framework.md) | 0.4 | normative |
| 13 | [Decision authority matrix](./13-decision-authority-matrix.md) | 0.5 | normative |
| 14 | [Cross-agent knowledge protocol](./14-cross-agent-knowledge-protocol.md) | 0.5 | normative |
| 15 | [Simulation and acceptance plan](./15-simulation-and-acceptance-plan.md) | 0.5 | normative |
| 16 | [Cross-document consistency report](./16-cross-document-consistency-report.md) | 0.5 | report |
| 17 | [Implementation-readiness assessment](./17-implementation-readiness-assessment.md) | 0.5 | report, approval hash list |
| 18 | [Response to review R1](./18-review-response-r1.md) | 0.5 | report |
| 19 | [Response to review R2](./19-review-response-r2.md) | 0.5 | report |
| 20 | [Owner test guide](./20-owner-test-guide.md) | 0.5 | form |

"Normative" files form the design the owner would approve. If two of them differ, the precedence rule in 09 decides.

## Where each correction is

| Brief | Topic | Place |
|---|---|---|
| A | Screening and validation | 11 section 3 |
| B | Director authority | 13 section 3 |
| C | Shared skill | 09 section 8 |
| D | Performance Analyst | 12 Part A |
| E | Independent QA | 11 section 5 |
| F | Stage contracts | 11 section 4 |
| G | Knowledge governance | 14 sections 1 to 3 |
| H | Inactive capabilities | 09 section 9 |
| I | Migration and rollback | 05 section 7; 15 section 3 |
| J | Publication | 14 section 9 |

## Reading order for the reviewer

The owner starts with 20. An outside reviewer: 00, 19, 18, 03, 09, 11, 13, 14, 05, 15, then 04 and 07. Use 02 and 08 to check facts.

## Terms and IDs

| Prefix | Meaning | Defined in |
|---|---|---|
| `AH-` | finding | 04 |
| `F-` | QA report finding | 01 |
| `PC-` | package correction | 10 |
| `Q-` | owner decision | 07 |
| `S-`, `P-`, `G-` | schema, permission, and gate or engine changes | 09 |
| `R1-`, `R2-` | item of review R1 or R2 | 18, 19 |
| `T-` | roadmap test | 06 |
| `SIM-`, `MIG-` | scenarios and migration simulations | 15 |
| `W-`, `WF-` | workflow rules and workflows | 11 |
| `QA-1` to `QA-6` | QA workflows. Record IDs have six digits | 11 |
| P1 to P11 | probes from an earlier branch, not permission items | 15 section 5 |

Labels: **Verified** seen in the source; **Proposed** a recommendation; **Inferred** reasoned from verified facts; **Unverified** not checked or not checkable.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.3 | 2026-12-24 | first index; numbered with the set |
| 0.4 | 2026-12-24 | review R1 changes |
| 0.5 | 2026-12-24 | review R2 changes; owner test guide |
