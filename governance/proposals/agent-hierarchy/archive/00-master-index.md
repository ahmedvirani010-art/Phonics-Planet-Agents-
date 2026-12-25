# 00 — Master index and executive summary

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.10 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED |
| Sources | [08](./08-source-and-evidence-index.md) |
| Depends on | all documents below |
| Unresolved | outstanding decisions in [07](./07-owner-decisions-and-open-questions.md) |

## Executive summary

**Start here:** the [decision pack](./decision-pack.md) (owner brief) and the [issue register](./24-issue-progress-register.md). Since version 0.8: the deviation record was widened (09 section 6.1.1), a canonical stage map was added (11 section 4), and code drift was recorded (22 section 8). On 2026-12-25 the PRD, package, QA report and customization note were compared; AH-088 to AH-095 record what was missing. Human QA is pending. There are now 114 findings: AH-096 to AH-114 come from the remediations of 2026-12-25 ([16](./16-cross-document-consistency-report.md) sections 6 and 7). D3 and D21 are approved, and not in force until the signed build is live. The PRD is now a [2.1.4 draft](./28-agent-hierarchy-prd-v2.1-draft.md); 2.0 is kept. The paragraphs below describe version 0.8 of this index.

**What this is.** A design to move from six agents and a QA skill to nine active and two planned agents. Planning only: no agent, skill, permission, workflow, record or issue has changed.

**What is new: Phase B design.** You closed Phase A on 2026-12-24 and let planning go on from version 0.5. That is design progression only, not approval of the specification or of building ([17](./17-implementation-readiness-assessment.md) section 1.1).

- [21](./21-phase-b-registry-and-permissions.md): levels, actions, skills and access for each role.
- [22](./22-phase-b-workflow-and-qa.md): the stage graph, gates and record changes.
- [23](./23-phase-b-migration-and-tests.md): what changes in each commit, the tests, and rollback.
- The design was tried on a copy of the repository. Old and new agents load together, and both rollbacks load.
- Seven errors were corrected in version 0.6. A check of that version then found six more gaps. The first trial had missed them, because no test asked about them. The two that matter most: the Product Director could have suspended an initiative, and a UFLI deviation could have passed on an unrelated decision.
- Version 0.7 of 05, 06, 09, 10, 11 and 15 closes them. Each refusal was tried on a rebuilt copy. **The new hashes need your approval** ([17](./17-implementation-readiness-assessment.md) section 5).
- Every "No" in the Director's rights now has a test ([23](./23-phase-b-migration-and-tests.md) section 4.1).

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

**What is unresolved at version 0.8.** All 87 findings stay open. The hierarchy PRD was missing then and has since been supplied ([27](../27-agent-hierarchy-prd-v2.md)); the Transformation and System Integrity PRDs were not found. Open work under old IDs, live host behaviour and Etsy export fields are unverified.

**What is still needed from the owner.** See the owner decision register in [07](./07-owner-decisions-and-open-questions.md).

**Ready for implementation:** nothing.

**Ready for the next step:** review of 21 to 23.

**Must not be implemented yet:** new agents, permissions, schemas, pipeline, skills, Drive folders, and any deprecation.

## Documents

| No. | Document | Version | Role |
|---|---|---|---|
| 01 | [Source digestion](./01-source-material-digestion.md) | 0.5 | evidence |
| 02 | [Existing system inventory](./02-existing-system-inventory.md) | 0.4 | evidence |
| 03 | [Current against target](./03-current-vs-target-comparison.md) | 0.6 | analysis |
| 04 | [Conflict register](./04-consistency-and-conflict-register.md) | 1.4 | analysis |
| 05 | [Migration matrix](./05-agent-and-component-migration-matrix.md) | 1.3 | normative |
| 06 | [Integration roadmap](./06-integration-roadmap.md) | 0.12 | normative |
| 07 | [Owner decisions and outstanding decisions report](./07-owner-decisions-and-open-questions.md) | 1.11 | decisions |
| 08 | [Source and evidence index](./08-source-and-evidence-index.md) | 1.1 | evidence |
| 09 | [Target specification](./09-target-specification.md) | 1.5 | normative |
| 10 | [Package corrections](./10-package-corrections.md) | 0.9 | normative |
| 11 | [Workflow operating model](./11-workflow-operating-model.md) | 1.4 | normative |
| 12 | [Agent performance framework](./12-agent-performance-framework.md) | 0.7 | normative |
| 13 | [Decision authority matrix](./13-decision-authority-matrix.md) | 0.9 | normative |
| 14 | [Cross-agent knowledge protocol](./14-cross-agent-knowledge-protocol.md) | 0.10 | normative |
| 15 | [Simulation and acceptance plan](./15-simulation-and-acceptance-plan.md) | 0.12 | normative |
| 16 | [Cross-document consistency report](./16-cross-document-consistency-report.md) | 1.9 | report |
| 17 | [Implementation-readiness assessment](./17-implementation-readiness-assessment.md) | 1.7 | report, approval hash list |
| 18 | [Response to review R1](./18-review-response-r1.md) | 0.5 | report |
| 19 | [Response to review R2](./19-review-response-r2.md) | 0.5 | report |
| 20 | [Owner test guide](./20-owner-test-guide.md) | 0.5 | form |
| 21 | [Phase B: registry and permissions](./21-phase-b-registry-and-permissions.md) | 0.9 | design |
| 22 | [Phase B: workflow and QA](./22-phase-b-workflow-and-qa.md) | 1.0 | design |
| 23 | [Phase B: migration and tests](./23-phase-b-migration-and-tests.md) | 1.2 | design |
| 24 | [Issue progress register](./24-issue-progress-register.md) | 1.3 | report |
| 25 | [Role access matrix](./25-role-access-matrix.md) | 0.7 | design |
| 26 | [Test crosswalk](./26-hierarchy-test-crosswalk.md) | 0.9 | report |
| 27 | [Hierarchy PRD v2.0](../27-agent-hierarchy-prd-v2.md) | 2.0 | owner's source, unchanged |
| 28 | [Hierarchy PRD v2.1 draft](./28-agent-hierarchy-prd-v2.1-draft.md) | 2.1.4 | normative, PROPOSED |
| - | [Decision pack](./decision-pack.md) | 1.12 draft | owner brief |
| - | [Delta register](./delta-register.md) | - | evidence |
| - | [Discovery report](./issues-40-42-consolidated-report.md) | - | evidence |
| - | [QA checklist](./qa-checklist.md) | - | human review form; older AI entries |
| - | [Source register](./source-material-register-2026-12-24.md) | - | evidence |
| - | [Superseded draft of 2026-12-23](./target-hierarchy-spec.md) | - | history |

"Normative" files form the design; the owner let Phase B planning go on from version 0.5 (Level 1). No version has specification approval. "Design" files say how to build it. If they differ, the normative file holds. If two of them differ, the precedence rule in 09 decides.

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

For Phase B: 23, 21, 22. For the whole set, an outside reviewer: 00, 19, 18, 03, 09, 11, 13, 14, 05, 15, then 04 and 07. Use 02 and 08 to check facts.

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
| 0.6 | 2026-12-24 | Phase A closed; Phase B documents added |
| 0.7 | 2026-12-24 | seven corrections in the design files; Phase B review next |
| 0.8 | 2026-12-24 | check of Phase B; version 0.7 of six design files |
| 0.9 | 2026-12-24 | files 24 to 26, pack reissued, discovery files listed |
| 1.0 | 2026-12-25 | source files compared; PRD added; human QA pending |
| 1.1 | 2026-12-25 | D11 to D14 settled; #69 fixes on this branch |
| 1.2 | 2026-12-25 | D4, D5, D8, D9 and D15 settled |
| 1.3 | 2026-12-25 | remediation: PRD 2.1 draft, AH-096 to AH-100, versions |
| 1.4 | 2026-12-25 | six-finding remediation: approval levels, versions |
| 1.5 | 2026-12-25 | need-to-know reads; new hashes |
| 1.6 | 2026-12-25 | five defects fixed; new hashes |
| 1.7 | 2026-12-25 | G-10 and DEP-13 built on the branch under #69; hashes unchanged |
| 1.8 | 2026-12-25 | D3, D21 and K-F1 approved; D22 two reviewers; hashes unchanged |
| 1.9 | 2026-12-25 | eleven files renewed for D3 and D21; new hashes |
| 1.10 | 2026-12-25 | agent cards in the pack; hashes unchanged |
