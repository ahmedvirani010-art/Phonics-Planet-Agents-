# 23 — Phase B: migration and tests

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.2 |
| Revision date | 2026-12-25 |
| Status | Draft design. NOT APPROVED, NOT IMPLEMENTED |
| Sources | [05](./05-agent-and-component-migration-matrix.md), [06](./06-integration-roadmap.md), [15](./15-simulation-and-acceptance-plan.md); repository code at `0bd0561`; scratch run of 2026-12-24 |
| Depends on | [21](./21-phase-b-registry-and-permissions.md), [22](./22-phase-b-workflow-and-qa.md) |
| Unresolved | Q-30 |

Index: [00](./00-master-index.md). Covers tasks B6 and B7 of 06.

## 1. What was tried

A copy of the repository was changed outside the repository, one commit per step, C1 to C6, then rolled back. New agent files were short stand-ins with the right IDs, levels, scopes, skills and workflow IDs, **not** the package texts. No Drive, no live host, no real record.

| State | Agents that load | Validator | Existing 1030 tests, unedited |
|---|---|---|---|
| M0 | 6 active | baseline | 1030 pass |
| M1, after C1 | 6 active | baseline | 1030 pass |
| M2, after C2 | 6 active, 9 planned | baseline | 1021 pass, 9 fail |
| after C3, C4 | same | baseline | 1021 pass, 9 fail after C3; 1019 pass, 11 fail after C4 |
| M3, after C5 | same | baseline | 1019 pass, 11 fail |
| M4, after C6 | 9 active, 2 planned, 4 deprecated | baseline | 824 pass, 232 fail (1056 in all: some tests run once per agent) |
| Rollback A: C6 reverted | as M3 | baseline | same files as M3 |
| Rollback B: new roles `retired` | 6 active, 2 planned, 7 retired | baseline | the same 11 fail as at M3 |

"Baseline" is 0 critical, high or medium and 15 low.

| Other check | Result |
|---|---|
| Write rules, allowed and refused, at M4 | 217 of 217 as designed |
| Registry, schema and action rules at M4 | 73 of 73 as designed |
| Target pipeline: Phase 1 at M4; Phase 2 with its role active | valid |
| Damaged pipelines | 16 of 16 refused |
| Records naming new IDs, after rollback B | still validate |

**Second trial, 2026-12-24.** The first trial (version 0.2) passed 126 of 126 write cases and still allowed six things the design forbids or needs (AH-082 to AH-087). Its cases did not ask about them. The copy was rebuilt with the corrected rules. The 217 cases hold all earlier ones; on the first build 66 of them gave the wrong answer. They also cover every "No" row in 13 section 3.

**Not tried:** the target pipeline run from start to end; resume and failure routes; the gateway change; the hash script; `governance/approval-workflow.yaml`; a new skill manifest; the reason check for the fallback; the real package texts; Drive folders. Nothing here shows how a live host behaves.

**Problems found on the way**

| Problem | Answer |
|---|---|
| A planned role would gain actions in C2 | status rule in the action table (AH-075) |
| Gate order came from an unordered set, so one test passed or failed by chance | ordered list ([22](./22-phase-b-workflow-and-qa.md) section 3) |
| All 126 cases passed while forbidden edits were possible | each "No" in 13 has a case; section 4.1 |
| An unlinked skill, or a new `core/` file missing from the system overview, stops the validator | link and document in the same commit |

## 2. Change list per commit

| Step | Files | Items |
|---|---|---|
| **C1** | `governance/agent-registry-policy.yaml`, `core/identity.py`, `schemas/_base.schema.json`, `services/memory_taxonomy.py` | two levels, `learning_commons`, IDs, clearance; S-1, P-7, part of P-6 |
| **C2** | nine folders in `agents/`, five new skills, `allowed_agents` in existing skills but not in `decision-proposal` or `approval-verification`, new `agent-actions.yaml` in `governance/`, new `agent_actions.py` in `core/`, `services/governance_service.py`, `scripts/governance/enforcer.py`, `scripts/validation/validate_repo.py`, `docs/architecture/system-overview.md`, `docs/releases/pp-agents-os-2.1/SKILL-MANIFEST.json` or its successor | P-4, P-6, G-7, all of `PC-` |
| **C3** | `core/write_policy.py`, new `pipeline_profiles.py` in `core/`, five schemas, `integrations/command_centre/gateway.py` | P-1, P-2, P-3, P-8, the write rule of P-6, G-1 to G-5, G-8, S-2 to S-8; G-9 written but not in force |
| **C4** | two pipeline files, `core/workflow_engine.py`, `core/component_integrity.py`, `scripts/workflow/runner.py`, hash script | G-3, G-6, G-8 |
| **C5** | `governance/permission-contract.yaml`, `governance/approval-workflow.yaml`, `core/authority_integrity.py`, `contract_limits` in the registry policy, `_may_write` in `services/governance_service.py`; Drive folders by separate approval | P-5, P-10 and the contract part of P-1. P-10 also needs `may_read`, `core/review_scope.py` and the read paths; it is written here and in force from C6 |
| **C6** | status of 11 agents, targets and direct reports of two, Customer Intelligence manager, scope and action, old QA actor, active pipeline, switch date, G-9 in force, publishing requesters, gateway QA assignee, old pipeline and old skill `deprecated`, documents in 05 section 5 | the switch |

`SKILL-MANIFEST.json` belongs to an earlier release and one test compares it with the skill files. Do not rewrite that history: add a new manifest for the new release and point the test at it.

**C6 must be one commit.** Status, targets, direct reports and manager check each other. Tried in part: a missing target, or a target that is not yet active, is refused.

## 3. Existing tests that must change (AH-080)

Adding planned agents already breaks existing tests. 06 and MIG-03 in 15 say so. The unedited suite cannot stay green after C2.

| Step | Failing | Why | Handling |
|---|---|---|---|
| C2 | 9 | they expect exactly six agents, a fixed action list or a fixed skill list | expect the new roster; compare active agents where that is meant |
| C4 | 2 more; none new in C3 or C5 | a made-up pipeline with an unknown ID now meets the stricter target gates | give those samples today's pipeline ID; add the same case for the target |
| C6 | 232 in all | they use old agents, the old QA actor or today's pipeline as working examples | move each to the matching new role; keep a copy for old IDs where it tests reading of old records |

**What the 232 failures at M4 show.** One failure means that something refused before is allowed now: the Director may delegate, which is P-1 (**D3, not in force yet**; tried on the scratch copy only). All others are errors or changed messages, not a missing refusal. All were sorted by error text with a script, not read one by one: old agents or the old QA actor refused, sample data built on old agents, today's pipeline or roster expected. 16 are new since the first trial, because the write rules now refuse inactive roles and outside edits to an initiative. Until the tests are moved to the new roles they do **not** prove that the old protections hold for those roles; only the checks in section 1 do.

**G-9 changes a rule that today's tests hold on purpose.** Two of them expect that an assigned specialist may edit an initiative and move it on. From C6 that right is gone. Approving the hash list includes this change.

Rules for C6: no test is deleted, skipped or loosened. The number of tests may only grow. The reviewer gets a list of each changed expectation and why. One existing security test says that only the orchestrator may delegate. The design changes that rule on purpose, so its new form must name exactly two delegators and refuse all others.

## 4. Tests per item

"Tried" means the refusal was seen in the scratch copy.

| Item | Must be allowed | Must be refused | State |
|---|---|---|---|
| P-1 (**D3, not in force yet**) | Director creates or moves a task among its reports; pauses, resumes, reorders | task for QA, CoS, itself, a planned or an old role; initiative missing or not approved; taking a QA task; a specialist creating a task; Director sets `completed`, `cancelled`, `quality_review` or `owner_action_required`; changes objective, deliverables, criteria, reviewer or initiative; reopens a closed task | tried; gateway not tried |
| P-2 | recipient accepts, rejects or asks for revision | a third party; the CoS for someone else; any change of content | tried |
| P-3 | specialist and Director, Director and CoS, specialist and CoS | specialist to specialist; Director to QA or a planned role; QA sending; false sender | tried |
| P-4 | each writer in its own folder | the same writer in the six other output folders | tried |
| P-5 | QA in `Quality Assurance` and its own memory folder | another memory folder; a deliverable | tried |
| P-6 | actions in 21 section 2 | any other action; any action **or write** of a planned, deprecated, retired or unknown role | tried |
| P-7 | read standards, two roles | Director; a write permission | tried in the registry; tool not called |
| P-8 | CoS task to a specialist, with a reason | the same without a reason; a CoS target outside its reports | reason check not tried |
| G-1 | completion with all QA | each of the seven verdicts missing, one at a time; no manifest | tried |
| G-2 | - | listing with an empty claims list and no claims QA | tried |
| G-3 | deviation with an owner-approved `DEC` bound to this `SPEC` | no `DEC`; `DEC` approved by the CoS, not yet approved, about something else, about another `SPEC`, or for an older version | tried, on a scratch copy that found the `DEC` through `decision_ref`. The corrected rule finds it through `bound_refs` and is **not tried** |
| G-4 | package that lists every release record; an archived draft beside it | package that omits one, has no list, names an old version, an unknown or an archived record; a current draft without QA; two packages | tried |
| G-5 | CoS writes `deliverable_qa` | QA writes it | tried |
| G-6 | stop for days, resume, follow a failure route | resume with a changed record; checkpoint used as proof | not tried |
| G-7 | old and new definitions load together | one workflow ID used twice | tried |
| G-8 | verdict by the new agent; verdict by the old skill for its two types, dated before the switch | the old skill for each of the four new types; the old skill dated after the switch; Director or CoS as QA; stale hash | tried |
| G-10 (**#69**) | QA issues a verdict; a new review commissioned by the CoS that names the old one | QA, CoS, author or owner edits an issued verdict or its evidence; a new pass on an unchanged target without a commission | tried for today's roles (4.2) |
| P-9 | QA stores its evidence and report in `Quality Assurance` | the same in `08` or another folder; QA evidence taken for a release deliverable | not tried |
| P-10 | each stage of 11 opens every input its task names | SIM-F41a to p, section 4.3 | not tried |
| G-9 | CoS changes an initiative | Director or an assigned specialist changes status, priority, staffing, criteria, title or evidence links | tried |
| S-1 | old and new IDs | unknown ID | tried |
| S-2 | three new types | unknown type | tried |
| S-3 | four new QA types | each without version, each without hash | tried |
| S-4 | new stages | unknown stage | tried |
| S-5 | deviations and defects | UFLI QA without the list; defect without severity | tried |
| S-6 | manifest with files | manifest without files; short hash | tried |
| S-7 | new task fields | unknown reviewer | tried |
| S-8 | bound reference | reference without hash | tried on the handoff; the deliverable and decision use the same definition |
| S-5 fields | entry with every field of 09 6.1.1 | each required field missing, one at a time; unknown category or severity; `owner_approval_status` other than `pending` | not tried |
| G-3 disposition | `accept_with_mitigation` with a bound `DEC` | `correction_required` with a `DEC` | not tried |
| S-9 | `blocked` with a reason | `blocked` without a reason; `blocked` opening any gate | not tried |

The last three rows, `P-9` and `P-10` have not been run. `G-10` runs for today's roles only.

### 4.1 Every "No" in 13 section 3

This list was missing before version 0.3. All are tried, as writes by the Director, but for the two rows marked.

| Row in 13 | Refusal tried | Item |
|---|---|---|
| Suspend an initiative | sets the `INIT` to `blocked`, `cancelled` or `deferred` | G-9 |
| Change approved specifications | edits the Architect's `SPEC` | P-4 |
| Change commercial assumptions | edits the opportunity assessment | P-4 |
| Change scope or deliverables | edits `INIT` criteria; edits `TASK` objective, deliverables or criteria | G-9, P-1 |
| Create an agent, or change a role or right | uses an action it does not hold; edits a role file through the governed route | P-6. **Not tried as its own case** |
| Override a CoS decision | edits a `DEC`; changes a task the CoS holds or reserved | P-1, existing rule. **Not tried as its own case** |
| Commission independent QA | task or handoff to Independent QA | P-1, P-3 |
| Change QA verdicts | edits a verdict; writes one of each type | P-4, G-8 |
| Choose or replace the QA reviewer | changes `reviewer` on a task; takes over a QA task | P-1 |
| Approve owner-reserved decisions | queues an `APR`; marks one approved | existing rule |
| Promote knowledge | writes or promotes a `KB` | existing rule |
| Set a deliverable to accepted or rejected | sets each status on a listing | P-4 |
| Write a `DEC` | writes one | existing rule |

### 4.2 Verdict lock, G-10

| Field | Value |
|---|---|
| Built under | **#69 only.** It is a defect in today's code and #69 goes first (D8). #47 links here and builds nothing |
| State | **built on the working branch at `4dc5422`, not on the baseline.** Author tests pass on made-up records. No human check |
| Code | `core/write_policy.py`: `_refuse_locked`, `_check_verdict`, `_check_commission`, `_check_cited_evidence`, `verify_deliverable_qa`. Both write paths, `drive_memory.py` and `memory_service.py`, go through it. `delete_record` asks it too |
| Schema | `schemas/quality-review.schema.json` 1.3.0: optional `cited_evidence` (record ID, version, hash), `corrects`, `commission_task`. Older records stay valid |
| Tests written by | the author of the #69 fix, in `tests/security/test_both_clients.py`, so each case runs through both write paths. Each new rule was also broken on purpose, 21 ways, and a test failed each time |
| Tests checked by | the code reviewer (D22) |
| Permission change | yes: it ends the owner's own right to edit an issued verdict. **Owner approved it on 2026-12-25**, before any code |
| Limits | an edit made by hand in Google Drive does not pass through this code. The gate then notices changed evidence, not a changed verdict. The date order of a commission rests on dates the records state |
| Before it goes live | four stored reviews and three evidence records will lock. Their access level (K-F2) must be written first |

**Rules.**

1. An issued verdict never changes. "Issued" means saved with status `completed` or `remediation_required`.
2. The evidence it cites is locked, and the verdict names its version and hash.
3. A correction is a new record that names the first one.
4. The first record stays readable in the audit trail.
5. No edit of a stored record can change which verdict is the latest valid one.
6. A failed verdict never becomes a pass in silence: a new pass on an unchanged target needs a CoS commission and must name the fail.
7. A gate checks that the verdict is issued, unchanged, and matches the exact evidence version.
8. Creating a report, issuing a verdict, correcting one and approving a deliverable are four separate rights.

| Test | Who tries | Must be | At `4dc5422` |
|---|---|---|---|
| SIM-F39a | Independent QA edits its issued verdict | refused | refused; was allowed |
| SIM-F39b | owner edits or deletes it | refused | refused; was allowed |
| SIM-F39c | Chief of Staff edits it | refused | refused; `test_educational_qa_verdict_cannot_be_overturned` |
| SIM-F39d | Product Director edits it | refused | cannot run: no such role. #47 runs it in C3 |
| SIM-F39e | another agent edits it | refused | refused; same test |
| SIM-F39f | anyone edits or deletes cited evidence | refused | refused |
| SIM-F39g | QA files a new pass over a fail, same target, not named | not counted | refused at filing, and the gate shuts; was allowed (AH-103) |
| SIM-F39h | gate reads a verdict whose evidence version changed | shut | shut |

### 4.3 Need-to-know reads, P-10

Rules N1 to N8: [25](./25-role-access-matrix.md) section 1.3. Built under #48, by the pattern of `core/review_scope.py`. **None has been run.** Made-up records only.

| Test (proposed) | Who tries | Must be |
|---|---|---|
| SIM-F41a | a specialist opens another specialist's evidence or deliverable, not named | refused |
| SIM-F41b | a specialist names the record in its own handoff or working file, then opens it (N1) | refused |
| SIM-F41c | a specialist adds an input reference to its own task (N8) | refused |
| SIM-F41d | the Director names a record it may not read, and the specialist opens it (N2) | refused |
| SIM-F41e | a specialist opens what a named record cites (N3) | refused |
| SIM-F41f | a named record is opened after the task is completed or cancelled (N4) | refused |
| SIM-F41g | a named record is `restricted` or has no classification (N5) | refused |
| SIM-F41h | a named path in working memory, or another role's checkpoint (N6) | refused |
| SIM-F41i | cases a, b and g by search, listing and context package (N7) | nothing returned: no title, text or count |
| SIM-F41j | the Director opens a record of an initiative it is not assigned to | refused |

**For Independent QA (D21).** Approved by the owner on 2026-12-25; built and tested with P-10 under #48.

| Test (proposed) | Who tries | Must be |
|---|---|---|
| SIM-F41k | QA opens a validated scope, brand or print record in `02` that the reviewed work does not cite | allowed |
| SIM-F41l | QA opens a `DEC` in `05` that its open CoS commission names | allowed |
| SIM-F41m | QA opens a record in `03` to `06`, `10`, `11` or `99` that neither the work nor the commission names | refused |
| SIM-F41n | the Director, the author or QA adds an input reference to the commission | refused |
| SIM-F41o | QA opens a commissioned record after the commission is closed, or one that is `restricted` | refused |
| SIM-F41p | the only standard found is provisional | no `pass`; the verdict is `blocked`. Partly model judgement |

**Must be allowed:** for each stage in 11 section 4.1, the role opens every item under "Context to load" when its task names it, and its own older records. Also: a new role opens a record of the old ID it replaces; the CoS opens all.

## 5. Findings assigned to Phase B and their design

| Finding | Design | Refusal test |
|---|---|---|
| AH-001, AH-002, AH-009 | 21 section 1 | P-8; second orchestrator |
| AH-003, AH-034 | 21 section 5; rollback below | S-1 |
| AH-004, AH-005, AH-006, AH-075, AH-085, AH-086 | 21 sections 2 to 4 | P-6, G-8; an agent file naming a skill it may not use (tried) |
| AH-082, AH-084 | 21 section 4 | G-9, P-1 |
| AH-007, AH-045 | 21 section 4 | P-1; Director writes a `DEC` (tried) |
| AH-008, AH-056 | 21 section 4 | P-2, P-3 |
| AH-011, AH-048, AH-078 | 22 section 1 | planned owner of a stage (tried) |
| AH-015, AH-016, AH-041, AH-053 | 22 section 3 | G-1, G-2, G-8 |
| AH-020, AH-021, AH-055, AH-072 | 21 section 5 | P-4 |
| AH-027, AH-052, AH-083 | 22 sections 3 to 5 | G-3, S-3 |
| AH-010, AH-013, AH-050, AH-054 | 22 section 2 | cycle; listing finalised before file QA (tried) |
| AH-023, AH-025 | 22 sections 2 and 7; the owner exports the data by hand | P-4 |
| AH-024 | 21 section 1 | P-7 |
| AH-026 | #69; section 7 | none here |
| AH-032, AH-079 | 21 sections 2 and 3 | P-4, P-6 |
| AH-063 | C5 and S-8 | S-8 |
| AH-028, AH-042, AH-046, AH-081, AH-087 | 22 sections 3 and 4 | G-4, S-6 |
| AH-043, AH-057, AH-067 | section 6 | MIG-07 to MIG-09, in Phase D |
| AH-051 | 05 section 7.4 | G-7 |
| AH-058 | 22 section 6 | G-6 |
| AH-096, AH-097 | 09 section 6.0 | G-10, P-9 |
| AH-107, AH-109 | 25 section 1, 09 section 6.4 | P-10, SIM-F41 |
| AH-100 | 15 section 3.1 | MIG-02, 03, 06, 07, 09, 10 |

## 6. Drain, switch, rollback

The drain table in 05 section 7.1 is unchanged. Order on the day:

1. The CoS lists open records that name an old ID. This needs a Drive read and has not been done.
2. The owner freezes new product tasks. Each open item is handled by the table.
3. Snapshot of the repository commit and of the open-record list.
4. Merge C6. Run the validator, the full suite and the MIG set.
5. One small real task per new role. Then unfreeze.

| Rollback | When | Steps | Scratch result |
|---|---|---|---|
| A | no record names a new ID | revert C6 | files identical to M3; loads |
| B | records name new IDs | revert C6, then set the seven new roles to `retired` | loads; old roles act; new roles refused; records still readable |

**Both results come from a scratch copy with made-up records. Rollback with real operational records is untested.** The full synthetic set in [15](./15-simulation-and-acceptance-plan.md) section 3.1 must pass before release.

In rollback B, waiting handoffs are closed **before** the new roles lose their rights, as 05 section 7.2 says. Afterwards only the owner can close them.

## 7. Order against other work (Q-21)

Read on 2026-12-24; rechecked 2026-12-25. The first two are now combined on `claude/youthful-bohr-ewc15h`, not on the baseline. Owner's order (D8): #69 fixes, pull request #35, then the hierarchy.

| Work | Overlaps C1 to C6 in | Recommended place |
|---|---|---|
| Mandatory #69 rows, `G-10` included ([24](./24-issue-progress-register.md) section 4.1) | write policy | first |
| `claude/sys-69-read-limits` @ `12c61d7`, 9 files | `services/governance_service.py`, system overview | second |
| [PR #35](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/pull/35) @ `c1ca1c4`, open | registry policy, permission contract, validator, six `TOOLS.yaml`, sample records | third |
| C1 | - | after all three |

If PR #35 lands first, C2 has more to do: it names old agents per outside service, and its validator demands that `TOOLS.yaml` and its service list agree. Each new role then needs an entry there. Proposed: search and Etsy reading go to the roles that hold `read_only_marketplace_research` in 21; design creation moves to no role until the owner decides, because the owner builds in Phase 1.

## 8. Before Phase C

| Needed | From |
|---|---|
| Signed approval of the hash list and of each `P-`, `G-` and `S-` item | owner |
| Q-30 | owner |
| The eight prerequisites in [06](./06-integration-roadmap.md) Phase C | as listed there |
| UFLI edition and date (Q-15) | owner; needed before the first product, not before code |
| Outside review of this phase's design | a person outside the authorship |
| Level 3: permission to change code | owner |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-24 | matched to version 0.6 of the design |
| 0.3 | 2026-12-24 | second trial: six gaps closed; every "No" in 13 has a refusal test |
| 0.4 | 2026-12-24 | two untried refusal tests for the wider UFLI record |
| 0.5 | 2026-12-25 | untried test for S-9 |
| 0.6 | 2026-12-25 | P-9, G-10; two Director refusals; rollback limit; prerequisites |
| 0.7 | 2026-12-25 | G-10 owner, rules and tests (4.2); D3 condition; Level 3 |
| 0.8 | 2026-12-25 | P-10 and SIM-F41a to j, need-to-know reads |
| 0.9 | 2026-12-25 | SIM-F41k to p for QA (D21, PROPOSED); the scratch trial of G-3 used `decision_ref`, now said plainly |
| 1.0 | 2026-12-25 | G-10 built under #69 and tested for the roles of today |
| 1.1 | 2026-12-25 | code reviewer named by role (D22) |
| 1.2 | 2026-12-25 | D3 and D21 approved by the owner, not in force until the signed build is live |
