# Chief of Staff Transformation: Change Specification

**Owner:** business owner.

**PROPOSED. NOT APPROVED. NOT IMPLEMENTED.** Version 0.2.0, 2026-12-23. Discovery and specification only.
Code examined: `feat/cos-baseline` @ `0bd0561a59e27a11f00c0d215df3539a2c4b9c2e`.

This file extends the [target specification 0.2.1](./target-hierarchy-spec.md) (not edited, hash unchanged) and reuses the
[delta register](./delta-register.md), [decision pack](./decision-pack.md) and [report on #40-#42](./issues-40-42-consolidated-report.md).
If both this file and 0.2.1 are approved, this file wins where they differ (section 5 RACI, section 6 delegation).

## 0. Summary

| Question | Answer |
|---|---|
| Already implemented | Agent registry, five specialists under the Chief of Staff (CoS), independent educational QA gate, stage gates for QA and owner approval, signed single-use approvals, governed memory (#15-#22) |
| Needs modification | CoS charter and delegation; a Product Director; task acknowledgement and completion; initiative approval gate |
| Needs owner approval | Section 13 |
| Covered by issues | #40-#49 (hierarchy), #69 (integrity) |
| Uncovered | Section 11.2 |
| Consistent with the Transformation PRD | **Partly** (section 14). Direction matches; several PRD discovery deliverables are not done |

### 0.1 Conflicts and limits

| ID | Conflict or limit | Effect |
|---|---|---|
| C1 | The owner supplied the Transformation PRD after 0.1.0. It is not stored here. It does not authorise implementation and requires discovery and owner approval of the baseline first | Section 14. `B` references below are the task brief |
| C2 | The brief says "approved target hierarchy". None is approved (0.2.1 section 9 is empty) | Target below stays a proposal |
| C3 | Drive master index lists 8 roles; repository and the Drive Organisation Structure list CoS plus five (register F14-F16) | Roster decision open |
| C4 | Drive "03 Organisation Structure" and "04 Delegation and Authority Matrix" (2026-12-15) give task assignment, deliverable QA, VA delegation and capacity to the CoS, and no assignment right to agents | A Product Director needs a decision that supersedes them |
| C5 | The same Matrix requires owner validation for every active project and caps active projects. Code enforces neither (probes P1, P2) | Control gap |
| C6 | The Matrix says the CoS does final quality review. The brief requires independent QA | CoS review is acceptance, not independent assurance, when the CoS set the task |
| C7 | The Organisation Structure sets three conditions for any new agent, all required. No evidence that any is met (F8) | A new agent needs a written exception |

Drive documents were read, not changed. Whether they are formally approved was not established.

## 1. Current-state assessment (deliverable 1)

Status: **V** implemented and verified, **D** documented only, **P** partial, **I** planned under an issue, **M** missing,
**C** conflicting, **O** owner decision. "Verified" means code or repository tests. No live model host was observed (#43).
`CoS/` means `agents/chief-of-staff/`.

| ID | Requirement | Status | Evidence |
|---|---|---|---|
| R-01 | Translate owner objectives to priorities | D | `CoS/IDENTITY.md` Mission |
| R-02 | Strategic alignment across agents | D | `CoS/RESPONSIBILITIES.md` Direct Ownership |
| R-03 | Score competing initiatives | P | `skills/shared/initiative-prioritization`. No code computes the score; schema only bounds `priority_score` |
| R-04 | Challenge weak assumptions | D | `CoS/SOUL.md` Constructively Critical |
| R-05 | Recommend accept, reject, defer | P | `decision.schema.json`; `decision-proposal` skill |
| R-06 | Monitor business performance, KPIs, profit | M | `review_kpis_and_bottlenecks` is a step name. No KPI code or sales data source in the baseline |
| R-07 | Identify risks and opportunities | D | `CoS/AGENTS.md` section 1 |
| R-08 | Supervise a Product Director | M | No such agent (F1) |
| R-09 | Coordinate cross-functional work | P | Pipeline YAML; handoffs route through CoS (`core/write_policy.py` `check_handoff_route`) |
| R-10 | Resolve inter-agent conflicts | P | Memory conflicts: `consistency_service.py`, CoS or owner only. Task disputes: instruction only |
| R-11 | Resource allocation and capacity | C | WIP rule in `task-delegation` (per specialist) differs from the Matrix (per project). Neither is enforced |
| R-12 | Review significant deliverables | V | Stage `8c`; `verify_deliverable_qa` |
| R-13 | Escalate to owner | P | `escalate_owner_action` allowlisted; `APR-*` queue. Escalation timing is instruction only |
| R-14 | Owner time and efficiency | D | `CoS/EVALUATION.md` 1. No field records owner time |
| R-15 | Product portfolio review | M | No record or workflow |
| R-16 | Periodic executive reports | P | `weekly-executive-review`, `weekly-briefing.schema.json`, gateway read. No scheduler |
| R-17 | Enforce approval boundaries for external actions | V | `GovernanceEnforcer.reserve_execution`, stage 10 |
| R-18 | Enforce approval before work starts | M, C | P1: a `level_3` initiative moved `prioritized` to `in_progress` with no `APR` |
| R-19 | Evidence quality | P | `evidence-validation`; schema requires references only where stated |
| R-20 | Independent QA | P | Educational: V. Deliverable QA: CoS only. Produced files: no stage (F7) |
| R-21 | Decision traceability | V | `DEC-*` rules in `write_policy.py` (`_check_reserved`) |
| R-22 | Delegated authority | P | Allowlists and registry checks V. P8: CoS can approve a `DEC` naming itself; nothing limits its subject |
| R-23 | Report control breaches | P | Audit events; in memory unless a Drive logger is passed |
| R-24 | CoS is not every specialist's operations manager | C, O | CoS delegates to and coordinates all five today |

### 1.1 Probes

Synthetic in-memory run on `0bd0561` with `DriveMemoryClient` and `ExecutiveCommandCentre`, 2026-12-23.

| ID | Action | Result |
|---|---|---|
| P1 | CoS moves a `level_3` initiative `prioritized` to `in_progress`, no approval | allowed |
| P2 | CoS creates four more initiatives already `in_progress` | allowed |
| P3 | `delegate_authorized_task` on a `pending` task | status becomes `in_progress` with no acknowledgement |
| P4 | Reassign an `in_progress` task | rejected: `in_progress` to `in_progress` is invalid |
| P5 | Assign a production task to the QA skill | allowed |
| P6 | Delegate a task whose dependency does not exist | allowed |
| P7 | Create a task already `completed` | allowed |
| P8 | CoS writes an `approved` `DEC` with itself as authority | allowed |
| P9 | Specialist delegates | rejected |
| P10 | Assignee moves own task to `in_progress` | allowed |
| P11 | Assignee completes own task with no review | allowed |

Repository checks at the same code: 1030 tests passed; validator 0 critical, 0 high, 0 medium, 15 low.

## 2. Chief of Staff charter (deliverable 2)

**Mandate:** executive management and strategic coordination. Decides what should and should not be done, and whether it was
done under control. Does not run the product line.

| Area | Holds | Does not hold |
|---|---|---|
| A Strategy | Turn owner objectives into ranked priorities; alignment; compare initiatives; challenge assumptions; recommend accept, reject, defer, re-rank | Set or change strategy (owner) |
| B Coordination | Supervise the Director; cross-functional matters; disputes; capacity across the business; accept significant deliverables; escalate | Stage-by-stage product work |
| C Performance | KPI review, portfolio review, owner time, bottlenecks, weekly and monthly reports | Product-level performance analysis (Director) |
| D Governance | Approval boundaries, evidence standard, commissioning independent QA, decision log, delegated authority, breach escalation | Approve Level 3; review work it authored |

Unchanged: intake, `INIT-*` priority, owner queue, stage 3 review, stages 5, 8b, 8c commissioning or review, 9 coordination,
10, 11, knowledge promotion, master index, memory conflicts, non-product initiatives.

## 3. Product Director charter (deliverable 3)

### 3.1 Form

| Option | Meets the transfer | Cost and risk | Verdict |
|---|---|---|---|
| New agent `agent-product-director` | yes | New definition, routing and policy changes; needs the C4 and C7 decisions | **Recommended** |
| Role or skill held by CoS | no: nothing leaves the CoS | smallest | Fallback if no exception is granted |
| Role held by `agent-product-innovation` | partly | It would gate its own specifications | Rejected |
| Workflow role only | no: no holder to delegate or acknowledge | small | Rejected |

This matches option A of the decision pack. It adds one agent, no new tool, no publishing or spend right.

### 3.2 Charter

| Holds | Detail |
|---|---|
| Opportunity evaluation and pipeline | Gathers opportunities from the specialists; proposes order to the CoS |
| Lifecycle, stages 1-8 | Owner of stage entry, exit and handoff completeness |
| Delegation | Issues `TASK-*` to the five specialists and VA briefs within an approved initiative |
| Specifications | Accountable; `agent-product-innovation` still writes them |
| Quality coordination and launch readiness | Assembles the packet; sends it to the CoS for QA commissioning |
| Portfolio lifecycle and feedback | Proposes improve, bundle, retire from performance evidence |

Must not: commission, override or waive QA; approve any gate it prepared; open work without an approved initiative; approve
`DEC`, Category B or `APR`; spend, price, publish; delegate outside the five specialists and the VA.

## 4. Before and after (deliverable 4)

| Duty | Now | Proposed |
|---|---|---|
| Intake, priority, owner queue | CoS | CoS |
| Delegate product tasks | CoS | **Director** (CoS may bypass only when the Director is unavailable, and records why) |
| Stage 1-8 coordination, handoffs | CoS | **Director** |
| Product performance analysis | CoS | **Director** |
| Portfolio lifecycle | nobody | **Director** proposes, CoS ranks, owner approves |
| Non-product delegation (memory, audit, pilot) | CoS | CoS |
| Commission QA, deliverable QA, stages 10-11 | CoS | CoS |
| Business KPI review | CoS (unimplemented) | CoS |
| Specialist duties and IDs | unchanged | unchanged |

## 5. RACI (deliverable 5)

R does, A answers for (one per row), C consulted, I informed. `Own` owner, `PD` Director, `Sp` specialists, `QA` QA skill.

| Activity | Own | CoS | PD | Sp | QA | R specialist |
|---|---|---|---|---|---|---|
| Business strategy | A | R | C | I | | |
| Initiative prioritisation | C | A/R | C | I | | |
| Customer research | I | I | A | R | | customer intelligence |
| Product opportunity identification | I | I | A | R | | product innovation |
| Commercial validation (stage 3) | C | A | C | R | | product innovation |
| Product specifications | I | I | A | R | C | product innovation |
| Product development (VA production) | I | I | A | C | | VA does (R) |
| SEO | I | I | A | R | | SEO marketplace |
| AEO | I | I | A | R | | AEO |
| Marketing | I | I | A | R | | faceless marketing |
| Product QA, produced files | I | A | C | C | R | |
| Educational QA | I | A | I | C | R | |
| Deliverable acceptance (8c) | I | A/R | C | C | | |
| Launch approval | A | R | C | | I | |
| Performance monitoring, product | I | I | A/R | C | | |
| Performance monitoring, business | I | A/R | C | C | | |
| Memory management | C | A/R | C | C | | all write within scope |
| Budget approval | A | R | C | C | | |
| External publishing | A/R | C | C | C | | owner publishes |
| Risk escalation | I | A | R | R | R | anyone raises |

`A` for QA rows means accountable that the review happens. The verdict belongs to the QA skill alone.

| Overlap, gap or conflict | Treatment |
|---|---|
| CoS sets a task then accepts the result | Owner or QA skill reviews when CoS authored or materially shaped content |
| Director wants its own line to pass | Director cannot commission or judge QA |
| SEO and AEO overlap | Director assigns one writer per output |
| Produced-file review has no stage | Stage 5c (0.2.1 section 7) |
| Portfolio and business KPIs had no owner in practice | Rows above |
| The QA skill is a model reviewing model work | Not a substitute for a human reviewer on programme sign-off |

## 6. Delegation and orchestration (deliverable 6)

Reuses `WorkflowRunner`, `ExecutiveCommandCentre`, `TASK-*` and `HOF-*`. No new engine. The repository has no dispatcher:
a host or person must start the assignee. So three states stay separate: **instruction written** (`TASK` `pending`),
**dispatched** (host invoked the assignee; recorded as a `HOF` from the delegator), **acknowledged** (assignee itself moves
the task to `in_progress`).

| Step | Who | In, out | Exists now | Change |
|---|---|---|---|---|
| Request | owner, CoS | `INST-*` or idea | V (`submit_owner_instruction`) | none |
| Context | CoS, PD | records, context | V (`get_context`, retrieval) | none |
| Classify | CoS | `INIT-*`, tier | P (schema) | none |
| Prioritise, approve | CoS, owner | score, `APR-*` | M for approval | CH-07 |
| Assign | PD (product), CoS | `TASK-*` `pending` | P | CH-05, CH-09 |
| Acknowledge | assignee | `in_progress` | M: delegator sets it (P3); assignee can (P10) | CH-08 |
| Execute | assignee | drafts | host only | none |
| Submit | assignee | `HOF-*`, `quality_review` | V for records | none |
| QA | CoS commissions; QA skill | `QA-*` | V for product gates | CH-12 |
| Accept | CoS | accepted or revision | V (`accept_deliverable`) | none |
| Close | CoS | `completed` | M for tasks (P7, P11) | CH-08 |

| Rule | Contract |
|---|---|
| Ownership | One assignee per task, one writer per output |
| Authority | PD: five specialists, within approved initiatives. CoS: PD, and non-product work. Specialists: none |
| Required inputs | objective, initiative, input references and versions, acceptance criteria, exclusions, dependencies, reviewer, due date if real |
| Outputs | deliverable references, `HOF-*` with open gaps and exit test |
| Dependencies | Must exist and be `completed` before acknowledgement; no cycles |
| Timeout | No acknowledgement by the next daily reconciliation: mark `blocked`, escalate to CoS. No scheduler exists, so this is a check, not a timer |
| Reassign | `in_progress` to `blocked` with reason, then new assignee acknowledges |
| Rework | `quality_review` to `in_progress`; history kept by record versions |
| Failure | `blocked` or `owner_action_required` with cause; independent work continues |
| Audit | record versions, checkpoints, audit events (persist them: Drive logger) |

`TASK` lacks reviewer, input references, exclusions, due date and reason. Add as optional fields (CH-09).

## 7. Memory and knowledge (deliverable 7)

Existing layers, clearance and write policy stay (#15-#22, ADR-0001). No new service, schema family or retrieval path.

| Knowledge | CoS | Director | Specialists | Update authority |
|---|---|---|---|---|
| Executive: priority register, briefings, decisions, KPI snapshots | read, write | read | read per contract | CoS; owner for reserved |
| Product lifecycle: product `INIT`, `TASK`, `HOF`, specs, stage state | read | read, write its initiatives and tasks | assigned items | Director, assignee |
| Specialist domain folders | read | read through handoffs and specialist rights | own scope | specialist, Category B by CoS |
| Shared business knowledge | govern | read, append provisional | append provisional | CoS promotes |
| Decision records | propose, delegated `DEC` | propose | propose | owner or delegated CoS |
| Working memory | checkpoints | own folder (new) | own folder | holder |

Retrieval: task-scoped (`MemoryService.retrieve`), clearance `internal` for the Director, `restricted` stays CoS.
Conflicts: `resolve_conflict` stays CoS or owner. Versioning and provenance: existing record envelope.

Limits: unclassified records and an empty Constitution layer at the DISC-02 read (K-F1, K-F2); read folder limits are only
on the unmerged `claude/sys-69-read-limits` branch.

## 8. Permissions and decision rights (deliverable 8)

| Right | Owner | CoS (now = proposed unless noted) | Director (proposed) | Specialists |
|---|---|---|---|---|
| Read | all | all layers, `restricted` | operational layers, `internal` | per contract |
| Write | all | contract `chief_of_staff` verbs | specialist verbs plus create product `TASK` | assigned, own |
| Memory update | A, B, C | A, B; propose C | A | A |
| Invoke agents | any | five specialists; proposed: Director, specialists as fallback | five specialists | none |
| Run workflow | yes | runner principal | coordinate stages 1-8 | own stage |
| Product launch | approves | prepares | readiness only | none |
| External publishing | yes | with owner `APR` as requester | none | SEO, AEO, marketing as requester with `APR` |
| Financial commitment | yes | requester with `APR` | none | none |
| Approve `APR` | only | no | no | no |

Today code lets the CoS be named as requester for spend, price and publish actions. Every execution still needs a signed
owner `APR`. No change proposed.

### 8.1 Proposed escalations, each needs explicit approval

| ID | Escalation |
|---|---|
| X-1 | New authority level `director` with `may_delegate` |
| X-2 | Director may create and assign product `TASK-*` (new right for a non-orchestrator) |
| X-3 | CoS may delegate to indirect reports |
| X-4 | Specialists and Director may hand off to each other |
| X-5 | Director working-memory folder, clearance and identity |
| X-6 | A `VA` actor limited to stage 5b (0.2.1) |

## 9. Executive KPIs (deliverable 9)

No baseline or target is set here. Existing targets stay in the Drive Performance Management Framework.
"Now": **yes** computable from records that exist in the schema, **partly**, **no** (data absent). No live data was read for this.

| KPI | Formula | Source | Accountable | Frequency | Now | Limits |
|---|---|---|---|---|---|---|
| Strategic alignment | active `INIT` citing an approved objective / active `INIT` | `INIT` references | CoS | weekly | no | no objective record type |
| Initiative conversion | `INIT` reaching `completed` / `INIT` validated in period | `INIT` states | CoS | monthly | partly | small counts; history from versions |
| Delegation effectiveness | tasks accepted without reassignment / tasks closed | `TASK`, checkpoints | CoS | monthly | partly | needs CH-08 |
| On-time delivery | tasks closed by due date / tasks with a due date | `TASK` | PD, CoS | weekly | no | no due-date field |
| QA first-pass | first `QA` verdicts `pass` / deliverables reviewed | `QA` | PD | monthly | yes | only for gated types |
| Rework | `QA` `fail` or `needs_revision` / all `QA` | `QA` | PD | monthly | yes | ignores informal rework |
| Owner time leverage | contribution / owner hours | sales export, owner log | CoS | monthly | no | neither is captured |
| Profitability | revenue less fees, VA and tool cost | sales and cost export | CoS | monthly | no | no connector in baseline (PR 35 unmerged) |
| Portfolio performance | revenue, visits, orders/visits per product | sales export | PD | monthly | no | same; unknown if visits are zero |
| Cross-agent coordination | handoffs `accepted` / handoffs submitted | `HOF` status | CoS | weekly | partly | recipient response not enforced |
| Memory integrity | records with valid class and owner / records | DISC-02 method, validator | CoS | monthly | partly | live corpus needs approval to read |

Until data exists, report "unknown", not zero.

## 10. Change register (deliverable 10)

Rationale cites the brief (`B3`-`B9`) because no PRD exists. Every item needs independent review. Priority: C, H, M, L.

| ID | Component | Current | Target | Why | Depends | Risk | Approval | QA: passes when | Pri | Issue |
|---|---|---|---|---|---|---|---|---|---|---|
| CH-01 | `CoS/IDENTITY, SOUL, RESPONSIBILITIES, AGENTS, README` | operational orchestrator | charter of section 2 | B3 | CH-02 | duties lost | #46 | before and after map covers every current duty; validator passes | H | #46, #47 |
| CH-02 | new `agents/product-director/` | absent | charter of section 3, 9 files | B4 | D-3, D-4 | single point of failure | #46, X-1 | registry loads; no publish or spend tool | H | #47 |
| CH-03 | `agent-registry-policy.yaml`, `core/agent_integrity.py` | one orchestrator; direct reports only | `director` level; CoS reaches indirect reports | B6 | CH-02 | escalation | X-1, X-3 | cycle, invalid-level and specialist-delegates cases rejected | H | #47 |
| CH-04 | `core/write_policy.py` `check_handoff_route` | specialists to CoS only | specialist and Director, Director and CoS; never peer to peer | B6 | CH-02 | forged route | X-4 | allowed and denied pairs tested | H | #47 |
| CH-05 | `enforcer.py`, `governance_service.py`, `identity.py`, `memory_taxonomy.py`, `_base.schema.json` | IDs and allowlists hardcoded in two allowlists that already differ | add Director; one allowlist source | B9 | CH-02 | drift | X-2, X-5 | default-deny test per action for Director | H | #47, #48, #69 |
| CH-06 | pipeline YAML; `CoS/WORKFLOWS.yaml`, `TOOLS.yaml`, `AGENTS.md` section 2; specialist `IDENTITY.md` | CoS coordinates 1-8 | Director coordinates; specialists report to it | B4 | CH-02-04 | broken routing | #46 | pipeline end-to-end passes; all gates kept | H | #47 |
| CH-07 | `drive_memory.py`, `write_policy.py` | P1, P2 | no `in_progress` for `level_3` without a valid `APR`; enforce the active cap | B3-D | owner sets the rule | blocks live work | D-7 | P1, P2 rejected; approved case passes | **C** | #69 |
| CH-08 | `gateway.delegate_authorized_task`; write policy | P3, P4, P7, P11 | delegator leaves `pending`; assignee acknowledges; reassignment via `blocked`; `completed` only by CoS or owner after review | B6 | none | callers expect `in_progress` | none beyond #46 | P3, P4, P7, P11 behave as stated | **C** | #69 |
| CH-09 | `task.schema.json`; `task-delegation` skill | P5, P6; missing fields | optional reviewer, inputs, exclusions, due date, reason; assignee must be a production agent; dependencies checked | B6 | CH-08 | old records | Controlled change | old records still validate; P5, P6 rejected | H | #47 |
| CH-10 | `decision.schema.json`, `_check_reserved` | P8: CoS self-approves any `DEC` it names itself on | list of delegated decision subjects; rest `owner` | B3-D | D-8 | over-blocking | owner | out-of-list subject rejected | M | #69 |
| CH-11 | `skills/shared/initiative-prioritization`, `weekly-executive-review`, `CoS/EVALUATION.md` | no KPI definitions | section 9, unknowns shown | B8 | D-6 data | false precision | #46 | each KPI shows source or "unknown" | M | new (11.2) |
| CH-12 | stages 5b, 5c; QA skill; `quality-review.schema.json` | no produced-file review | as 0.2.1 section 7 | B3-D | CH-02 | delay | #46, X-6 | failed 5c blocks stage 6 | H | #47 |
| CH-13 | `skills/shared/task-delegation` and allowlists in skills | CoS only | add Director; scope by role | B6 | CH-02 | authority bleed | #46 | validator: `orchestrator_only` rule updated | M | #47 |
| CH-14 | `system-overview.md` section 5, tests of the old shape | five under CoS | approved shape | B13 | CH-03-06 | stale doc | none | doc and integrity checks pass | L | #47, #49 |

## 11. Sequencing (deliverable 11)

### 11.1 Stages and gates

| Stage | Content | State and exit gate |
|---|---|---|
| A Discovery | sections 0-1, #41-#43 | done by an AI agent; #45 independent review open |
| B Design approval | sections 2-9 | owner decisions 1-8 and hash approval (#46) |
| C Implementation planning | CH list, migration, rollback | exact diff plan agreed |
| D Implementation and independent QA | section 12 | #49, owner release acceptance |

CH-07 and CH-08 fix current defects and do not depend on the new hierarchy. They can go first under #69 once you approve.

Order: CH-07, CH-08; then CH-02-06, CH-13; then CH-09, CH-12; then CH-10, CH-11, CH-14. Merge or rebase PR #35 and
`claude/sys-69-read-limits` first, as both touch the same files.

- Registry and routing: CH-02 to CH-05. Workflow: CH-06, CH-12.
- Migration: none for live records; new fields optional. New Drive folder needs separate approval.
- Compatibility: existing agent IDs, record types and stages keep their names.
- Rollback: one commit per change. Before any record names the Director, revert. After, set it `retired`, restore
  `reports_to` and routing, keep records (0.2.1 section 8). Rollback is untested.

### 11.2 Issue coverage

| Requirement | Covered by |
|---|---|
| Director, roles, RACI | #44, #46 |
| Registry, routing, pipeline | #47 |
| Access, context | #48 |
| Hierarchy QA | #45, #49 |
| Runtime gates, allowlists, read limits, approvals | #69 |
| Runtime context proof | #43 |

| Not covered in any issue text | Recommendation |
|---|---|
| U-1 Initiative start without approval, no active cap (P1, P2) | add to #69 |
| U-2 Task acknowledgement and completion (P3, P4, P7, P11) | add to #69 |
| U-3 Assignee type and dependency checks (P5, P6) | add to #47 |
| U-4 Delegated decision subjects (P8) | add to #69 |
| U-5 Executive KPI data capture | one new issue, after D-6 |
| U-6 Specialist-to-specialist handoffs are instructed but rejected by `check_handoff_route` | add to #47 |
| U-7 PRD discovery deliverables (section 14) | under #40-#44; no new issue without your approval |

No issue was created, edited or closed.

## 12. QA and acceptance plan (deliverable 12)

| Test | Cases | Reuse |
|---|---|---|
| Functional | charter duties map to a holder | `validate_repo.py` |
| Delegation | P3-P7, P11 negatives; Director to specialist; fallback | `test_workstreams.py` |
| Permission | Director denied QA, `APR`, spend, publish; specialist denied delegation | `test_write_authority.py`, `test_cross_agent_governance.py` |
| Workflow failure | 5, 5c, 8b fail; missing and stale `APR`; Director unavailable | `test_pipeline_end_to_end.py` |
| Memory retrieval | Director cannot read `restricted` | `test_retrieval_authorization.py`, memory evaluation |
| Regression | full suite against 1030 | existing |
| Cross-agent | forged handoff, peer handoff, stale context | `test_cross_agent_consistency.py` |
| Owner approval | exact hash bound; no implied approval | `test_sign_approval.py`, record check |

Each CH row's "passes when" column is its acceptance criterion.

### 12.1 Consistency review

**Author self-check only. Not independent.** The required independent review is **BLOCKED**: you have ruled that an AI
reviewer does not count.

| # | Check | Self-check |
|---|---|---|
| 1 | No duplicated transformation or integrity work | pass, section 11.2 |
| 2 | No conflict with memory architecture | pass, section 7 |
| 3 | No specialist capability removed | pass, section 4 |
| 4 | No circular reporting or delegation | pass on paper: owner, CoS, Director, specialists |
| 5 | No conflicting approval authority | **fail today**: C4, C5; resolved only by D-3, D-7 |
| 6 | No unauthorised escalation | pass: section 8.1 lists all, none applied |
| 7 | No Transformation Agent | pass |
| 8 | No unverified runtime claim | pass: host dispatch stated as absent or unobserved |
| 9 | Every change traces to a PRD requirement | partial: section 14.1 |
| 10 | Every item testable | pass, section 10 |

## 13. Owner decision register (deliverable 13)

| ID | Decision | Recommendation |
|---|---|---|
| D-1 | Transformation PRD | **supplied**; no decision needed |
| D-2 | Roster: 6, 8, or the 2026-12-23 target | target (pack decisions 1, 2) |
| D-3 | Supersede the 2026-12-15 Matrix and Organisation Structure where they reserve assignment to the CoS | yes, if D-2 is the target |
| D-4 | Written exception to the new-agent conditions | yes, if D-3 is yes |
| D-5 | Approve X-1 to X-6 | each separately, at #46 |
| D-6 | How sales data reaches the Director and CoS | you export it, CoS passes it on |
| D-7 | Require owner `APR` before `level_3` work starts, and enforce the cap | yes |
| D-8 | Which decisions the CoS may approve | routine operational only |
| D-9 | CoS fallback delegation and specialist handoff to Director | yes (pack decisions 5, 6) |
| D-10 | Fix CH-07 and CH-08 ahead of the hierarchy | yes |
| D-11 | Name a human independent reviewer | required for #45, #49 and section 12.1 |
| D-12 | Approve a specification hash | after D-2 to D-11 |
| D-13 | Keep business knowledge registers in Drive, not this public repository | yes |

The other open decisions in the report on #40-#42 (section 5) still stand.

## 14. Consistency with the Transformation PRD

PRD section numbers, `FR`, `AC` and `NFR` below refer to the owner's document, which is not stored in this repository.

| PRD requirement | Result | Note |
|---|---|---|
| Discovery and baseline approval before implementation (s9, s16, AC-13) | consistent only if gated | Nothing implemented. CH-07 and CH-08 are #69 defect fixes, not PRD hierarchy work, and need their own approval |
| No implementation authority (s12) | consistent | specification only |
| Target: Director under CoS, specialists under Director (s2) | consistent, proposed | ten functions held by one new agent, five existing, two skills, one human role |
| No Transformation Agent (AC-12) | consistent | |
| Independent QA listed under the Director (s2) against independence (NFR 10) | **deviation** | QA stays outside the Director's line |
| Capability preservation (NFR 2, AC-11) | partial | duty-level map in section 4; no line-level register yet |
| Deliverables 1-16 and registers (s7, s8, s13) | **partial** | no `docs/transformation/`, no machine-readable registers |
| Agent context inventory (FR-04, AC-04 to AC-06) | partial | DISC-02 and delta register; observed use is blocked (#43) |
| Conflict and duplication analysis (FR-05) | partial | |
| Where records live (s7, s13 against root `AGENTS.md` section 2) | **conflict** | a knowledge register holds business memory; D-13 |

### 14.1 Change traceability

| Changes | PRD |
|---|---|
| CH-01, CH-02, CH-06 | s2, FR-02, FR-03, FR-08 |
| CH-03, CH-04, CH-05, CH-13 | FR-02, NFR 9, s9 Phase 6 |
| CH-09, CH-12 | FR-07, FR-08, NFR 10 |
| CH-11 | FR-03 (Performance Analyst mapping, s6); KPI detail is from the brief only |
| CH-14 | NFR 11, NFR 12 |
| CH-07, CH-08, CH-10 | brief only; integrity defects for #69 |
