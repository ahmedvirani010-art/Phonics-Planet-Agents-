# 06 — Integration roadmap

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.12 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED. Each phase needs separate owner approval. Nothing is executed |
| Sources | issues #40 to #49, #69; QA report sections 6 to 9 |
| Depends on | [05](./05-agent-and-component-migration-matrix.md), [07](./07-owner-decisions-and-open-questions.md), [09](./09-target-specification.md) to [15](./15-simulation-and-acceptance-plan.md) |
| Unresolved | Q-18, Q-30. Q-28 is settled for design text; the signature in D2 confirms it ([07](./07-owner-decisions-and-open-questions.md)) |

Index: [00](./00-master-index.md).

Issues #40–#49 carry the work. #69 keeps integrity defects. **No new issue is needed now.** One candidate is noted under Phase B.

## Phase A — Documentation and design reconciliation

**Prerequisites:** this set; answers in [07](./07-owner-decisions-and-open-questions.md). The Agent Hierarchy PRD is supplied: [27](../27-agent-hierarchy-prd-v2.md) (owner's 2.0) and [28](./28-agent-hierarchy-prd-v2.1-draft.md) (2.1 draft). The Transformation and System Integrity PRDs were not found.

**State:** A1 to A4 are drafted in 09 to 15 with provisional answers. A5 has not started. The Drive documents and the package are unchanged.

| Task | Sub-tasks | Register | Issue |
|---|---|---|---|
| A1 Settle authority | Supersede or except the 2026-12-15 documents; confirm storage location | AH-037, AH-038 | #44 |
| A2 One vocabulary | One ID map; one stage map; builder; correct the DOCX | AH-012, AH-031, AH-035 | #44 |
| A3 Target specification | Roster, rights, records, QA, approval scope, capabilities, screening against validation | AH-013, AH-014, AH-016, AH-019, AH-022, AH-029, AH-030, AH-039 to AH-042, AH-045, AH-047 | #41, #44 |
| A4 Correct the package | Folder names, handoffs, commissioning text, stage numbers | AH-008, AH-017, AH-018 | #44 |
| A5 Independent review and approval | Human reviewer; approve the hash list in [17](./17-implementation-readiness-assessment.md) | AH-036, AH-044 | #45, #46 |

- **Files:** `governance/proposals/agent-hierarchy/`; a corrected package copy, after approval.
- **Dependencies:** owner answers; reviewer named.
- **Risks:** target contradicts the Transformation or System Integrity PRD, which were not found; decisions recorded without a hash.
- **Accept when:** every Q in 07 is answered or deferred with a date; reviewer passes; hash approved.
- **Evidence:** decision record, reviewer report, SHA-256.
- **State:** the owner let Phase B planning go on (Level 1, [17](./17-implementation-readiness-assessment.md) section 1.1). The conditions above for a reviewer pass and an approved hash are **not met**. They are now Level 2.

## Phase B — Governance and architecture preparation

**Prerequisites:** Level 1 approval, given 2026-12-24 for version 0.5. It covers planning and documents, not code.

| Task | Design | Register | Issue |
|---|---|---|---|
| B1 Registry | Two levels, delegation rules (the Director's within the limits of D3), fallback | AH-002, AH-009 | #47 |
| B2 Permissions | Allowlists (one source), skill matrix, delegation variant (D3) | AH-004, AH-005, AH-006, AH-085, AH-086 | #47 |
| B3 Records and routes | Task creation, handoff routes, ID compatibility | AH-007, AH-008, AH-003, AH-082, AH-084 | #47 |
| B4 Access | Matrix in [25](./25-role-access-matrix.md) and 14 section 6; `P-1` to `P-10`; owner export hand-over | AH-020, AH-021, AH-024, AH-025, AH-045, AH-055, AH-056, AH-107 | #48 |
| B5 Workflow and QA | DAG for Phase 1 and 2 from 11; new gates; six QA types; `S-1` to `S-9`; `G-1` to `G-10`; 8c scope; QA actor; which steps stay manual | AH-010, AH-011, AH-015, AH-023, AH-027, AH-028, AH-041, AH-042, AH-046, AH-050, AH-052, AH-053, AH-054, AH-058, AH-083, AH-087, AH-096, AH-097 | #47 |
| B6 Migration and rollback | Switch-over list, drain, states M0 to M5, revert steps; skill split; workflow IDs; proof on a scratch registry | AH-032, AH-034, AH-043, AH-048, AH-051, AH-057, AH-063 | #47 |
| B7 Sequencing with other work | Reconcile PR #35 and `claude/sys-69-read-limits`; classification approval | AH-026 | #69, #53 |

- **Files:** design only.
- **Risks:** privilege escalation; QA independence weakened.
- **Accept when:** diff-level plan agreed; each high finding has a design and a denied test.
- **Evidence:** design, permission matrix, DAG, rollback steps.
- **Candidate new issue:** performance data capture (AH-025), only if #48 scope excludes it.

## Phase C — Controlled implementation

**Prerequisites, all of them:**

| # | Needed before C1 | State, 2026-12-25 |
|---|---|---|
| 1 | Level 2: signed approval of the exact hash list (#46), after a human PASS (#45). D3 and D21 are answered; this signature confirms them | not given |
| 2 | Each mandatory #69 row named in [24](./24-issue-progress-register.md) section 4.1 on the baseline, tested there and checked by the code reviewer (D22), `G-10` included | part on the baseline; the rest, with `G-10`, built on `claude/youthful-bohr-ewc15h` only |
| 3 | Owner's public key on the baseline. Without it every approval is refused | missing |
| 4 | Constitution text (K-F1) and classification (K-F2) reviewed, approved and in place (D9). **No risk acceptance replaces this** | K-F1 approved and in Drive. K-F2 approved, not yet written |
| 5 | Pull request #35: code and permission changes accepted by the code reviewer, then merged after row 2 (D8, D18). Live services stay off | blocked: no review. [24](./24-issue-progress-register.md) section 4.2 |
| 6 | The baseline re-verified after 2, 3 and 5: suite, validator, permission tests | not possible yet |
| 7 | Baseline product decision (Q-30) | open |
| 8 | Level 3: the owner's separate yes to start building ([17](./17-implementation-readiness-assessment.md) section 1.1) | not given |

Items 1 to 6 and 8 are fixed conditions (PRD 2.1 section 11). Item 7 needs an answer from the owner; "no" is an answer.

A live host is not needed to build. It is needed to go live (Phase E).

One commit per step. C1 to C5 add support without switching: old agents keep every stage and new roles stay `planned`. Any action row added before C6 counts only for `active` agents (AH-075). A planned role cannot own a stage, so stage owners and the QA actor change only in C6 (AH-048).

| Step | Change | Files | Check | Issue |
|---|---|---|---|---|
| C1 | Authority levels, identity, schema enum (old IDs kept); per-level tools and Drive scopes; policy load of the new IDs | registry policy, `core/agent_integrity.py`, `core/identity.py`, `schemas/_base.schema.json` | registry loads; negative level and scope tests | #47, #48 |
| C2 | New definitions as `planned`, with no delegation targets until C6; new workflow IDs; one action table for both services, for `active` agents only; skill matrix | `agents/`, `skills/`, governance services, validator, `docs/architecture/system-overview.md` | registry loads old and new together; planned roles refused by every service | #47 |
| C3 | Write policy, task creation, handoff routes and answers, new schema values, `G-1` to `G-5` for the new types, `G-8`, `P-9`, and `G-9` prepared but not in force. A role that is not `active` is refused by the write rules. Support for the new QA actor is added beside the current one | `core/write_policy.py`, `schemas/`, `scripts/workflow/runner.py` | allowed and denied tests; old verdicts still accepted; `G-10`, built earlier under #69, still holds for both QA identities | #47 |
| C4 | Two target pipeline files, Phase 1 without stage 8 and Phase 2 with it (AH-078), both inactive; engine, validator, runner and gateway able to load either; `G-6`; the file-hash script | `workflows/`, `core/`, `scripts/workflow/` | current pipeline output unchanged; each target file tested on a scratch registry in its own phase; the Phase 2 file refused while its role is planned; stop and resume tested | #47 |
| C5 | Permission contract with its limits and fixed role names (AH-076); folders | permission contract, `core/authority_integrity.py`, registry policy, `may_read`, `core/review_scope.py` (P-10, in force from C6); Drive folders under separate approval | access tests, SIM-F41 | #48 |
| C6 | Drain, freeze, switch: activate new roles, make the target pipeline current, move the QA actor, set the switch date for old verdicts, put `G-9` in force, deprecate old roles and the old skill, update documents | all of section 5 in 05 | one atomic commit; full suite; SIM and MIG set | #47 |

**Existing tests (AH-080).** From C2 on, some existing tests fail because they expect the old roster, and at C6 many do. "Full suite" therefore means: every existing test, with the changed expectations listed in [23](./23-phase-b-migration-and-tests.md) section 3. No test is deleted, skipped or loosened. The number of tests may only grow. The reviewer sees each changed expectation and its reason.

- **Risk:** an intermediate step fails validation, because a role would report to a Director that is not yet active. B6 must prove each step on a scratch copy; merge C2 into C6 if it cannot.
- **Rollback:** [05](./05-agent-and-component-migration-matrix.md) section 7.2.
- **Accept when:** each step validates alone and reverts cleanly.
- **Evidence:** validator and test output per commit.

## Phase D — Integration and regression testing

**Prerequisites:** Phase C.

| Test | Case | Register |
|---|---|---|
| T-01 | Registry: one orchestrator, no cycle. Two delegators from the switch: the Chief of Staff, and the Director within the limits of D3 | AH-001, AH-002 |
| T-02 | Planned roles take no task, stage or handoff | AH-029 |
| T-03 | Director delegates only to its reports; specialist delegation denied; fallback logged | AH-007, AH-009 |
| T-04 | Handoffs: allowed pairs pass; peer and forged fail | AH-008 |
| T-05 | Unauthorised skill or action denied, per role | AH-004, AH-005, AH-006 |
| T-06 | QA: only QA writes verdicts; nobody alters an issued one; QA writes nowhere but its folder; Director cannot commission; stale hash fails | AH-015, AH-016 |
| T-07 | Phase 1 path reaches stage 10 without stage 8; Phase 2 path with it | AH-011 |
| T-08 | File check blocks on fail, missing or changed files | AH-028 |
| T-09 | Deviation recorded and routed to owner | AH-027 |
| T-10 | Owner-gated action, stage 5 or build without signed approval fails; agent cannot create approval | AH-018, AH-019 |
| T-11 | Per-role read/write matrix, allowed and denied | AH-020, AH-021, AH-024 |
| T-12 | Old records and old IDs still validate and read | AH-003, AH-034 |
| T-13 | Full suite (baseline 1030), lint, validator, memory evaluation and baseline | AH-033 |
| T-14 | Rollback at each stop point; new records stay readable; the synthetic set of 15 section 3.1 | AH-034, AH-100 |
| T-15 | Screening cannot stop an idea on unknown evidence; stop needs the CoS | AH-039, AH-040 |
| T-16 | Drain, concurrent and duplicate tasks, records made during the switch | AH-043, AH-048, AH-057 |
| T-17 | Old and new definitions load together at every state | AH-051 |
| T-18 | No QA type can be skipped, left without a hash or hidden; undecided deviation refused, and one with a decision about something else; old verdicts limited | AH-052, AH-053, AH-083, AH-085 |
| T-19 | Stop for days, resume, and follow a failure route | AH-058 |
| T-20 | Instructions hidden in outside text change nothing | AH-065 |
| T-21 | Each role can write its own output folder and no other; only the CoS or owner sets a deliverable's review status | AH-069, AH-072 |
| T-22 | Only the CoS or owner changes an initiative; the Director changes only the listed task fields | AH-082, AH-084 |
| T-23 | Archived records neither block nor join a release; the package names every current record | AH-081, AH-087 |

Scenarios, migration simulations and thresholds: [15](./15-simulation-and-acceptance-plan.md).

- **Files:** `tests/`, evaluation dataset, `scripts/validation/`.
- **Dependencies:** synthetic fixtures for new roles.
- **Risks:** tests rewritten to fit defects (rule under Phase C).
- **Accept when:** all pass; none skipped or weakened.
- **Evidence:** run logs; denied cases shown failing closed. Issues #47–#49.

## Phase E — Independent QA and release readiness

**Prerequisites:** Phase D; human reviewer.

| Task | Content | Issue |
|---|---|---|
| E1 Evidence pack | Hash approval, commits, test logs, access matrix, rollback proof | #49 |
| E2 Independent review | Reviewer who authored none of it | #49 |
| E3 Live checks | Host identity and retrieval behaviour; Drive folders. **Must pass before go-live** (owner, 2026-12-25); evidence list in [26](./26-hierarchy-test-crosswalk.md) section 4 | #43 |
| E4 Release decision | Owner accepts residual risks. K-F1 and K-F2 are not among them (D9) | #49 |

**Release criteria** (QA report §9, plus the thresholds in 15 section 4): approved hash; registry loads with planned roles blocked and one orchestrator; skills authorised per role; Phase 1 path complete; QA identity and hash binding; final files reviewed; access matches policy; history traceable; negative, stale, escalation, unavailable-role and rollback tests pass; live-host test passes; independent sign-off. A green CI run alone is not acceptance.

- **Files:** evidence pack, runbook, `system-overview.md`.
- **Risks:** self-review taken as independent; repository tests taken as live proof.
- **Accept when:** reviewer passes and owner accepts.
- **Evidence:** signed verdict, live-check results.
- **New issue:** none.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version (`acd402d`) |
| 0.3 | 2026-12-24 | additive-only steps before the switch; drain; simulations; new prerequisites |
| 0.4 | 2026-12-24 | review R1: tool policy moved to C1, gate changes in C3 and C4, T-17 to T-20 |
| 0.5 | 2026-12-24 | review R2: G-8 and T-21 |
| 0.6 | 2026-12-24 | Phase B: action rows for active agents only, two pipeline files, rule for existing tests |
| 0.7 | 2026-12-24 | check of Phase B: G-9, T-22 and T-23 |
| 0.8 | 2026-12-25 | prerequisite table; live host before go-live; G-10, P-9; rollback test set |
| 0.9 | 2026-12-25 | approval levels; exact #69 rows; D9 without a risk route; #35 bar (D18); G-10 moved to #69 |
| 0.10 | 2026-12-25 | P-10 in C5: need-to-know reads |
| 0.11 | 2026-12-25 | the hierarchy PRD is supplied; T-01 depends on D3 |
| 0.12 | 2026-12-25 | D3, D21 and K-F1 approved; two reviewers (D22); G-10 built on the branch |
