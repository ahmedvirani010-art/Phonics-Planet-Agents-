# 06 — Integration roadmap

**Owner:** business owner.

**PROPOSED. Each phase needs separate owner approval. Nothing is executed.** Set: [01](./01-source-material-digestion.md) · [02](./02-existing-system-inventory.md) · [03](./03-current-vs-target-comparison.md) · [04](./04-consistency-and-conflict-register.md) · [05](./05-agent-and-component-migration-matrix.md) · [07](./07-owner-decisions-and-open-questions.md) · [08](./08-source-and-evidence-index.md)

Issues #40–#49 carry the work. #69 keeps integrity defects. **No new issue is needed now.** One candidate is noted under Phase B.

## Phase A — Documentation and design reconciliation

**Prerequisites:** this set; answers in [07](./07-owner-decisions-and-open-questions.md). The PRDs were waived on 2026-12-24.

**State:** A1 to A4 are drafted with provisional answers in [09](./09-target-specification.md) and [10](./10-package-corrections.md). Nothing is complete until A5: human review and approval of the exact hash. The Drive documents and the package are unchanged.

| Task | Sub-tasks | Register | Issue |
|---|---|---|---|
| A1 Settle authority | Supersede or except the 2026-12-15 documents; confirm storage location | AH-037, AH-038 | #44 |
| A2 One vocabulary | One ID map; one stage map; builder; correct the DOCX | AH-012, AH-031, AH-035 | #44 |
| A3 Target specification | Roster, rights, QA commissioning, approval scope, capability keep/defer/retire | AH-013, AH-014, AH-016, AH-019, AH-022, AH-029, AH-030 | #41, #44 |
| A4 Correct the package | Folder names, handoffs, commissioning text, stage numbers | AH-008, AH-017, AH-018 | #44 |
| A5 Independent review and approval | Human reviewer; approve exact hash | AH-036 | #45, #46 |

- **Files:** `governance/proposals/agent-hierarchy/`; a corrected package copy, after approval.
- **Dependencies:** owner answers; reviewer named.
- **Risks:** target contradicts the unseen PRDs; decisions recorded without a hash.
- **Accept when:** every Q in 07 is answered or deferred with a date; reviewer passes; hash approved.
- **Evidence:** decision record, reviewer report, SHA-256.

## Phase B — Governance and architecture preparation

**Prerequisites:** Phase A gate.

| Task | Design | Register | Issue |
|---|---|---|---|
| B1 Registry | Two levels, delegation rules, fallback | AH-002, AH-009 | #47 |
| B2 Permissions | Allowlists (one source), skill matrix, delegation variant | AH-004, AH-005, AH-006 | #47 |
| B3 Records and routes | Task creation, handoff routes, ID compatibility | AH-007, AH-008, AH-003 | #47 |
| B4 Access | Per-agent read/write matrix, `EXP`/`LL`, Learning Commons, performance data hand-over | AH-020, AH-021, AH-024, AH-025 | #48 |
| B5 Workflow and QA | DAG for Phase 1 and 2, specification approval gate, file check, deviation object, QA actor | AH-010, AH-011, AH-015, AH-023, AH-027, AH-028 | #47 |
| B6 Migration and rollback | Switch-over list, revert steps | AH-032, AH-034 | #47 |
| B7 Sequencing with other work | Reconcile PR #35 and `claude/sys-69-read-limits`; classification approval | AH-026 | #69, #53 |

- **Files:** design only.
- **Risks:** privilege escalation; QA independence weakened.
- **Accept when:** diff-level plan agreed; each high finding has a design and a denied test.
- **Evidence:** design, permission matrix, DAG, rollback steps.
- **Candidate new issue:** performance data capture (AH-025), only if #48 scope excludes it.

## Phase C — Controlled implementation

**Prerequisites:** Phase B plan; PR #35 and read-limits decision; approval to implement.

One commit per step. Steps C1–C5 add without switching; old agents stay active.

| Step | Change | Files | Check | Issue |
|---|---|---|---|---|
| C1 | Authority levels, identity, schema enum (old IDs kept) | registry policy, `core/agent_integrity.py`, `core/identity.py`, `schemas/_base.schema.json` | registry loads; negative level tests | #47 |
| C2 | New definitions as `planned`, with no delegation targets until C6; allowlists; skill matrix | `agents/`, `skills/`, governance services | validator passes; planned roles refused | #47 |
| C3 | Write policy, task creation, handoff routes, QA actor, deviation schema | `core/write_policy.py`, `schemas/` | allowed and denied tests | #47 |
| C4 | Pipeline, engine, validator, runner, gateway, file check | `workflows/`, `core/`, `scripts/workflow/runner.py` | DAG tests both phases | #47 |
| C5 | Access matrix and folders | permission contract, `TOOLS.yaml`; Drive folders under separate approval | access tests | #48 |
| C6 | Switch: activate new roles, deprecate old, update documents | all of section 5 in 05 | one atomic commit; full suite | #47 |

- **Risk:** an intermediate step fails validation, because a role would report to a Director that is not yet active. B6 must prove each step on a scratch copy; merge C2 into C6 if it cannot.
- **Rollback:** revert C6 alone restores old routing. After any record names a new ID, keep the ID and set the role `retired`.
- **Accept when:** each step validates alone and reverts cleanly.
- **Evidence:** validator and test output per commit.

## Phase D — Integration and regression testing

**Prerequisites:** Phase C.

| Test | Case | Register |
|---|---|---|
| T-01 | Registry: one orchestrator, two delegators, no cycle | AH-001, AH-002 |
| T-02 | Planned roles take no task, stage or handoff | AH-029 |
| T-03 | Director delegates only to its reports; specialist delegation denied; fallback logged | AH-007, AH-009 |
| T-04 | Handoffs: allowed pairs pass; peer and forged fail | AH-008 |
| T-05 | Unauthorised skill or action denied, per role | AH-004, AH-005, AH-006 |
| T-06 | QA: only QA writes verdicts; Director cannot commission or alter; stale hash fails | AH-015, AH-016 |
| T-07 | Phase 1 path reaches stage 10 without stage 8; Phase 2 path with it | AH-011 |
| T-08 | File check blocks on fail, missing or changed files | AH-028 |
| T-09 | Deviation recorded and routed to owner | AH-027 |
| T-10 | Owner-gated action, stage 5 or build without signed approval fails; agent cannot create approval | AH-018, AH-019 |
| T-11 | Per-role read/write matrix, allowed and denied | AH-020, AH-021, AH-024 |
| T-12 | Old records and old IDs still validate and read | AH-003, AH-034 |
| T-13 | Full suite (baseline 1030), lint, validator, memory evaluation and baseline | AH-033 |
| T-14 | Rollback of C6 | - |

- **Files:** `tests/`, evaluation dataset, `scripts/validation/`.
- **Dependencies:** synthetic fixtures for new roles.
- **Risks:** tests rewritten to fit defects.
- **Accept when:** all pass; none skipped or weakened.
- **Evidence:** run logs; denied cases shown failing closed. Issues #47–#49.

## Phase E — Independent QA and release readiness

**Prerequisites:** Phase D; human reviewer.

| Task | Content | Issue |
|---|---|---|
| E1 Evidence pack | Hash approval, commits, test logs, access matrix, rollback proof | #49 |
| E2 Independent review | Reviewer who authored none of it | #49 |
| E3 Live checks | Host identity and retrieval behaviour; Drive folders | #43 |
| E4 Release decision | Owner accepts residual risks | #49 |

**Release criteria** (QA report §9): approved hash; registry loads with planned roles blocked and one orchestrator; skills authorised per role; Phase 1 path complete; QA identity and hash binding; final files reviewed; access matches policy; history traceable; negative, stale, escalation, unavailable-role and rollback tests pass; independent sign-off.

- **Files:** evidence pack, runbook, `system-overview.md`.
- **Risks:** self-review taken as independent; repository tests taken as live proof.
- **Accept when:** reviewer passes and owner accepts.
- **Evidence:** signed verdict, live-check results.
- **New issue:** none.
