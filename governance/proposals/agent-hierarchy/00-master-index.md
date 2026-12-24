# 00 — Master index and executive summary

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.3 |
| Revision date | 2026-12-24 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED |
| Sources | [08](./08-source-and-evidence-index.md) |
| Depends on | all documents below |
| Unresolved | outstanding decisions in [07](./07-owner-decisions-and-open-questions.md) |

## Executive summary

**What this is.** A design to move from six agents and a QA skill to nine active and two planned agents. Planning only: no agent, skill, permission, workflow, record or issue has changed.

**What changed in version 0.3**

- Commercial work is two decisions. Screening decides what to research and cannot reject on missing evidence. Validation follows customer evidence.
- The Director's rights are listed one by one. It runs operations; it does not control QA, scope, approved content or decisions.
- The shared product skill becomes three, with one writer per record.
- QA has six separate checks, each with its own verdict type.
- Every stage has a 15-field contract. Every output maps to a record; three need a new type value.
- Lessons and experiments use the existing memory route. No second memory system.
- The analyst works from the owner's manual exports. No automatic sales data is assumed.
- Inactive capabilities have a class, a future owner and reactivation terms. None is retired.
- Migration has six states, a drain step, ten simulations and rollback for each part.
- Eleven new findings, AH-039 to AH-049. Three of them correct errors in the earlier drafts.

**What is unresolved.** All 49 findings stay open. The PRDs named in the brief were not found. Open work under old IDs, live host behaviour and Etsy export fields are unverified.

**What needs owner approval.** Reviewer (Q-18), UFLI edition and naming (Q-15), new-role exception (Q-26), older organisation documents (Q-02), then the roster and hash list (Q-03, Q-28). The rest is in 07.

**Ready for implementation:** nothing.

**Ready for the next step:** the human review under #45. Phase B design can be drafted in parallel, at the risk of rework.

**Must not be implemented yet:** new agents, permissions, schemas, pipeline, skills, Drive folders, and any deprecation.

## Documents

| No. | Document | Version | Role |
|---|---|---|---|
| 01 | [Source digestion](./01-source-material-digestion.md) | 0.3 | evidence |
| 02 | [Existing system inventory](./02-existing-system-inventory.md) | 0.3 | evidence |
| 03 | [Current against target](./03-current-vs-target-comparison.md) | 0.3 | analysis |
| 04 | [Conflict register](./04-consistency-and-conflict-register.md) | 0.3 | analysis |
| 05 | [Migration matrix](./05-agent-and-component-migration-matrix.md) | 0.3 | normative |
| 06 | [Integration roadmap](./06-integration-roadmap.md) | 0.3 | normative |
| 07 | [Owner decisions and outstanding decisions report](./07-owner-decisions-and-open-questions.md) | 0.3 | decisions |
| 08 | [Source and evidence index](./08-source-and-evidence-index.md) | 0.3 | evidence |
| 09 | [Target specification](./09-target-specification.md) | 0.3 | normative |
| 10 | [Package corrections](./10-package-corrections.md) | 0.3 | normative |
| 11 | [Workflow operating model](./11-workflow-operating-model.md) | 0.1 | normative |
| 12 | [Agent performance framework](./12-agent-performance-framework.md) | 0.1 | normative |
| 13 | [Decision authority matrix](./13-decision-authority-matrix.md) | 0.1 | normative |
| 14 | [Cross-agent knowledge protocol](./14-cross-agent-knowledge-protocol.md) | 0.1 | normative |
| 15 | [Simulation and acceptance plan](./15-simulation-and-acceptance-plan.md) | 0.1 | normative |
| 16 | [Cross-document consistency report](./16-cross-document-consistency-report.md) | 0.1 | report |
| 17 | [Implementation-readiness assessment](./17-implementation-readiness-assessment.md) | 0.1 | report, approval hash list |

"Normative" files form the design the owner would approve. If two of them differ: 09 for structure, records and access; 11 for stages; 13 for rights; 14 for knowledge. Repository governance files outrank all of them.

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

00, 03, 09, 11, 13, 14, 05, 15, then 04 and 07. Use 02 and 08 to check facts.

## Terms and IDs

| Prefix | Meaning | Defined in |
|---|---|---|
| `AH-` | finding | 04 |
| `F-` | QA report finding | 01 |
| `PC-` | package correction | 10 |
| `Q-` | owner decision | 07 |
| `S-`, `P-` | schema and permission additions | 09 |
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
