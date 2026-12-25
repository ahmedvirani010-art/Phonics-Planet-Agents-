# Agent Hierarchy: Delta Register (#41, #42, #43)

**Owner:** business owner.

**Status:** discovery output, not independently reviewed. Changes nothing.

- Discovery baseline (owner's answer in the planning session, 2026-12-22): `claude/sys-09-approval-authority` @ `6f9246e`.
  Provisional: its SYS/MEM work is unmerged.
- The [#41 comment](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/41) of 2026-12-22 names
  `feat/cos-baseline` @ `4d144ad` as canonical instead. `agents/` is identical at both; `workflows/` differs only by additions
  in the pipeline file. Which line is authoritative stays open (#69, from #62).
- **Authoritative baseline, confirmed by the owner on 2026-12-23: `feat/cos-baseline` @ `0bd0561`.** It contains `main` @ `2554b4d`,
  `4d144ad`, `6f9246e` and `9b27883`. The three earlier candidates above are history. Section 0.1 gives the status there.
- Reused: [system design](../../../../docs/architecture/system-overview.md), [MEM-01 inventory](../../../../docs/architecture/mem-01-current-state-inventory.md),
  [MEM-01 to 03 plan](../../../../docs/architecture/mem-01-03-integration-plan.md), memory work #15-#22.
- Date: 2026-12-22.
- `system-overview.md` blob `529c8f2b8508d5adbde8859b84c6829a5f7ed718` at that commit.
- `mem-01-current-state-inventory.md` blob `643197412ce9aa6745e8431a9d557cd01fef5051`. Marked historical.
- Baseline checks: validator passed (0 critical, high, medium), ruff clean, 480 tests passed.

## 0. Recheck, 2026-12-23

Sections 1-5 record discovery at `6f9246e` and are unchanged unless marked. This section gives current status at
`claude/sys-11-integrity-gaps` @ `9b27883` (contains `main`; not merged). Checked by reading code; its validator passed
and 1024 tests passed. #25-#32 are now closed as completed, though most of their PRs are open (#51 merged into a feature branch, not `main`). #52-#54, #58, #59 and
#62-#68 were closed as duplicates on 2026-12-23. They are not resolved: #69 now tracks them. Read every reference to them below as #69.
#65 looks partly fixed (sender cannot be forged).

**Fourth roster model (D4 of 2026-12-23).** The owner sent a "Target Organisation": Owner, Chief of Staff, Product Director,
ten specialist functions. It is the draft target in the [specification](./target-hierarchy-spec.md). It is not a `DEC` record.

| ID | Status now | Note |
|---|---|---|
| F1 | open | no `product director` text in the code line |
| F2 | open | unchanged |
| F3 | open | levels are `orchestrator` and `operational` |
| F4 | open | delegation still limited to direct reports |
| F5 | open | `core/identity.py`, `schemas/_base.schema.json`, `services/governance_service.py`, `services/memory_taxonomy.py`, `scripts/governance/enforcer.py` |
| F6 | fixed, new limit | specialists hand off only to CoS (`core/write_policy.py`) |
| F7 | changed | a workflow runner and QA checks exist; runtime gates remain open in #69 (from #58) |
| F8 | open | no bottleneck evidence; owner exception needed |
| F9 | changed | `main` is contained in `9b27883`; still open in #69 (from #62) |
| F10 | fixed | folder paths say `AEO and Brand Authority`; names and headings keep `&` |
| F11 | open in part | `TOOLS.yaml` scopes changed for SEO; Drive not rechecked |
| F12 | fixed | a sender cannot forge `from_agent` |
| F13 | not retested | |
| F14-F17 | superseded | by the 2026-12-23 hierarchy, pending a `DEC` |
| F18 | fixed | specialists are told not to inherit CoS authority |
| F19 | fixed | AEO is in the CoS workflow and is an optional dependency |
| F20 | not retested | writes are checked against the contract and `TOOLS.yaml` scope; scope text may still differ |
| F21 | fixed | `planned` agents take no delegation, stage or handoff |

### 0.1 Status at the confirmed baseline `0bd0561`, 2026-12-23

`9b27883..0bd0561` changes six files (Drive write locking and its tests). None touches a finding above, so every status in the
table holds at `0bd0561`, with these updates:

| ID | Status at `0bd0561` | Evidence |
|---|---|---|
| F9 | closed for the baseline question | owner confirmation; `main` is an ancestor. Residual items stay in #69 |
| F13 | open, retested | CoS can store a `restricted` handoff; the recipient specialist is refused (synthetic stack) |
| F14 | verified at source | index `phase_1_context.agent_roster`: 8 roles, updated 2026-12-20T06:29:54Z |
| F15 | verified at source | checkpoint has no `phase_1_context`; index has. Two working-memory folders were added with it |
| F16 | verified at source | both documents, dated 2026-12-15: CoS plus five; QA on demand; no department managers in phase 1 |
| F17 | **corrected** | the page holds eight numbered *engines* (lines 660-667) and a separate six-agent roster (lines 771-876). It is not a third roster |

Source hashes are in the [consolidated report](./issues-40-42-consolidated-report.md), section 3.

The section 3 snippet runs only at `6f9246e`: at `9b27883` `validate_handoff` needs `caller=`. Reviewer retest with
`caller=`: T7 and T8 are denied. T6 is now denied by `TOOLS.yaml` scope.

## 1. Hierarchy delta (#41)

**The approved role roster is not settled (F14). Settle it before any target hierarchy.**

At the baseline the repository has CoS, five specialists under it, and Educational QA as a skill
(`docs/architecture/system-overview.md:133`, `agents/chief-of-staff/IDENTITY.md:25`, `governance/agent-registry-policy.yaml:13`).
That describes what runs. It does not show which roster the owner approved.

| ID | Documented or assumed | Verified | Owner issue | Hierarchy impact | Evidence |
|---|---|---|---|---|---|
| F1 | #40 names a Product Director | Proposal only. No match on any of 31 remote branches | #40 | Role must be built from nothing | `git grep -liE 'product[ _-]director'`; `agents/` |
| F2 | #40: reuse #36-#39 evidence | All four closed `not_planned`, no comments, boxes unticked. String search also finds no Transformation Agent | #36-#39 | Exclusion rests on absence, not a recorded verification | Issues #36-#39 |
| F3 | One delegator | Exactly one orchestrator, which is the root. `operational` cannot delegate. A third level with `may_delegate` passes the checks | #27 | Needs a policy change, no checker change | `core/agent_integrity.py:103`, `:110`, `:140`; `governance/agent-registry-policy.yaml:52` |
| F4 | CoS delegates to specialists | Delegation only to direct reports | #27 | CoS loses direct delegation to any moved specialist | `core/agent_integrity.py:152` |
| F5 | Registry defines agents | Identity also hardcoded in 4 places. Validator passes without them; only tests catch it | #28 | Extra edit points | `core/identity.py:23`, `schemas/_base.schema.json:19`, `services/governance_service.py:25`, `services/memory_taxonomy.py:22` |
| F6 | Authors cannot commission own QA | Handoff rule names `agent-product-innovation` only | #27 | A Product Director could send its team's work to QA | `services/handoff_service.py:51` |
| F7 | Stage gates | No executor; no code reads a QA verdict or approval at a gate | #58 | Director gate authority would be instructions only | `docs/architecture/system-overview.md:76`, `:196` |
| F8 | Expansion needs bottleneck evidence | None found in repo. Drive metadata shows one initiative record | #40 | Blocks a new agent without owner exception | `agents/chief-of-staff/RESPONSIBILITIES.md:26` |
| F9 | One line of controls | `main` holds controls this line lacks | #62 | Unsettled base for #47 | #62 |
| F14 | Repo: six agents, CoS plus five | `refactor/phase1-context-structure` @ `b0d1fae` has eight agent folders: adds `organic-reach-head` (SEO and AEO report to it) and `educational-qa`; faceless marketing is `deferred`, phase 2. #41 comment reports the Drive memory index lists eight too | owner; #31 | **Blocks the decision** | `git ls-tree b0d1fae agents/`; `IDENTITY.md` frontmatter there; #41 comment D2 |
| F15 | Index before that change | #41 comment: the 2026-12-20 checkpoint has no roster, and no approving decision was found | owner | Change is undated by any decision | #41 comment D3 |
| F16 | Older Drive governance documents | #41 comment: they describe CoS plus five, no department managers in phase 1 | owner | Conflicts with F14 and with a Director layer | #41 comment D4 |
| F17 | Drive workforce redesign page | Corrected 2026-12-23: eight numbered engines (work areas), plus the same six agents as the repository | owner | Not a competing roster | Section 0.1; #41 comment D5 is superseded |
| F18 | Specialists are operational | All five specialist `AGENTS.md` say follow CoS `AGENTS.md` "at all times"; #41 comment: `main` forbids inheriting CoS authority | #27, #62 | Moved specialists would still take CoS instructions | `agents/product-innovation/AGENTS.md:3` |
| F19 | AEO is a conditional stage | CoS launch workflow has no AEO step; stage 9 does not depend on stage 7 | #28, #62 | Routing gap | `agents/chief-of-staff/WORKFLOWS.yaml`; `workflows/end-to-end-product-pipeline.yaml` |
| F21 | A new role could start as `planned` | `planned` agents can be delegated to and own stages (#41 comment D9) | #59 | `planned` is no safe holding state for a Director | `governance/agent-registry-policy.yaml:6` |

Rows F15-F17 and the Drive part of F14 were first taken from the #41 comment. They were read at source on 2026-12-23
(section 0.1).

### Stale or contradictory references

| Reference | Problem | Owner issue |
|---|---|---|
| `README.md` at `4d144ad`, current-branch line | Names `feat/architecture-stabilization` (#41 comment D10) | #31 |
| `system-overview.md` section 5 | Says nothing of the eight-role roster | #31 |
| #38, #39 | Say to "retain" Product Director; nothing existed to retain | #40 |
| `AEO & Brand Authority` folder spelling | F10 | #28 |

Still authoritative for what runs: code, `agents/`, `workflows/`, `governance/`. For the roster: unresolved.

Pipeline stage owners today (`workflows/end-to-end-product-pipeline.yaml:47`-`:127`): customer intelligence 1;
product innovation 2-4; QA skill 5; SEO 6; AEO 7; faceless marketing 8; owner 9; CoS 10-11.

## 2. Live knowledge corpus (#42)

Superseded by the [DISC-02 inventory](../../../../docs/architecture/disc-02-knowledge-corpus-inventory.md), which read records
as well as metadata. The earlier metadata-only section was removed on 2026-12-23. F10, F11 and F20 came from that section.
DISC-02 numbers its own findings separately (written `K-F1` to `K-F20` here): F10 matches `K-F5`, F11 matches `K-F4`,
and F20 (`TOOLS.yaml` against the permission contract) is recorded only here.

## 3. Runtime context (#43)

Status: **PARTIAL**. Declared context and test coverage are mapped. What a model host actually loads was not observed.

### Context sources (the same for each active agent unless noted)

| Class | Source | Retrieval path | Evidence | Observed runtime |
|---|---|---|---|---|
| Always loaded (declared) | root `AGENTS.md`, own `AGENTS.md`; specialists also CoS `AGENTS.md` | agent host | declaration only | unverified |
| Conditional (declared) | skills named per pipeline stage | agent host | declaration only | unverified |
| Retrieved records | wiki, graph, episodic, task, initiative, knowledge | `MemoryService.retrieve()` | tests below | unverified |
| Tool-accessible | layers in the DISC-02 access table (section 4) | `DriveTransport` | tests below (synthetic) | unverified |
| Referenced only | governance files, `MEMORY.md` protocol | agent host | declaration only | unverified |
| Unavailable | layers outside contract grants; `restricted` and `owner_only` records for specialists | denied | T5; boundary tests | unverified |

### Agent coverage

| Agent | Paths exercised | Tests (ID) |
|---|---|---|
| CoS | direct, context, hybrid | R5, H1 |
| Customer intelligence | direct, context, hybrid | R1, R2, R3, R4, M1, E1 |
| Product innovation | evaluation, handoff write; direct read only in T3 | E1, P1 |
| SEO marketplace | handoff write, evaluation | E1, P1 |
| AEO, faceless marketing | handoff write; no retrieval test | P1 |
| CoS to Product Director to specialist | **not implemented** | none |

### Test crosswalk

The tests in R1-R5, H1, M1, S1, S2 and P1 files passed at the baseline code on 2026-12-22 (79 tests); E1 passed its gate (22 of 22; dataset not owner-reviewed).

| ID | Test | Proves | Issue |
|---|---|---|---|
| R1 | `test_retrieval_parity.py::test_requested_records_are_returned` | context and hybrid return requested records | SYS-02 #26 |
| R2 | `test_retrieval_benchmark.py::test_mem05_synthetic_benchmark_baseline` | retrieval quality baseline | MEM-05 #19 |
| R3 | `test_hybrid_retrieval.py::test_hybrid_retrieval_exact_keyword_conflict_budget_and_schema` | ranking, conflicts, context budget | MEM-05 #19 |
| R4 | `test_cross_agent_consistency.py::test_multi_agent_write_bumps_epoch_invalidates_cache_and_enforces_handoff_rules` | stale cache invalidation, handoff rules | MEM-08 #22 |
| R5 | `test_coordinator_concurrency.py::test_cross_instance_cache_invalidation_and_stale_context_detection` | CoS context retrieval, stale detection | MEM-08 #22 |
| H1 | `test_history_and_read_failures.py::test_superseded_record_stays_readable_in_every_phase` | CoS direct and hybrid reads in the no-state, `shadow` and `pilot` phases | SYS-06 #30 |
| M1 | `test_mem04_remediation.py::test_direct_read_methods_enforce_classification_and_log_audit` | classification on direct reads | MEM-04 #18 |
| S1 | `test_boundary_bypass.py::test_restricted_record_does_not_leak_through_reads_retrieval_or_audit` | denial without leakage | SYS-06 #30 |
| S2 | `test_retrieval_authorization.py::test_caller_cannot_spoof_owner_via_request_agent_id` | caller spoofing blocked | MEM-05 #19 |
| P1 | `test_pipeline_end_to_end.py::test_every_stage_runs_in_order_to_an_authorized_approval` | every stage owner writes its handoff | SYS-06 #30 |
| E1 | `memory_eval_v1.json` via `run_memory_eval.py`  | evaluation cases by role | MEM-07 #21 |

Not covered by any test found: handoff truncation and loss, recipient-specific context, a Director chain.

### Source and provenance detail

Observable only in the synthetic traces: record IDs `HOF-000011` to `HOF-000016`, version 1, classification `internal` or
`restricted`, locator `04 - Episodic Memory/<id>.json`, audit event with actor, result and reason. Retrieval filters,
timestamps and output provenance for live agents: not observed.

### Handoff traces (synthetic, in-memory transport)

| ID | Case | Result |
|---|---|---|
| T1-T3 | CoS validates and writes a handoff; recipient reads it | allowed |
| T4 | Non-recipient specialist reads an `internal` handoff | allowed (contract grants layer 04) |
| T5 | Recipient reads a `restricted` handoff | denied, but CoS could still write it |
| T6 | Specialist returns a handoff to CoS | allowed |
| T7 | Specialist hands off to a peer specialist | allowed by validator |
| T8 | Product innovation writes a handoff naming CoS as sender | **allowed** |
| T9-T10 | Handoff to, or identity for, `agent-product-director` | rejected |

| ID | Finding | Owner issue |
|---|---|---|
| F12 | The write path does not check `from_agent` against the writer (T8). Delegation chains cannot be trusted from records | #27 |
| F13 | A `restricted` handoff to a specialist is stored but unreadable by its recipient (T5) | #27 |

Reproduces T1-T10 from the repository root:

```python
import logging, sys; sys.path.insert(0, "."); logging.disable(logging.CRITICAL)
from tests.fixtures.memory import make_stack, COS, PI, P
from tests.fixtures.records import make_valid_records
from services.handoff_service import HandoffService
L = "04 - Episodic Memory"; C, I, S = "agent-chief-of-staff", "agent-product-innovation", "agent-seo-marketplace"
_, m, _ = make_stack(); h = HandoffService()

def hof(n, sender, to, cls="internal"):
    r = dict(make_valid_records()["agent-handoff"])
    r.update(id=f"HOF-{n:06d}", from_agent=sender, to_agent=to, created_by=sender, owner=sender, classification=cls)
    return r

def run(t, fn):
    try: fn(); print(t, "allowed")
    except Exception as e: print(t, type(e).__name__)

a, b = hof(11, C, I), hof(12, C, I, "restricted")
run("T1", lambda: h.validate_handoff(a))
run("T2", lambda: m.create_record(L, "agent-handoff", a, actor=COS))
run("T3", lambda: m.get_record(L, a["id"], caller=PI))
run("T4", lambda: m.get_record(L, a["id"], caller=P(S)))
m.create_record(L, "agent-handoff", b, actor=COS)
run("T5", lambda: m.get_record(L, b["id"], caller=PI))
run("T6", lambda: m.create_record(L, "agent-handoff", hof(13, I, C), actor=PI, action="append_provisional_evidence"))
run("T7", lambda: h.validate_handoff(hof(14, I, S)))
run("T8", lambda: m.create_record(L, "agent-handoff", hof(15, C, S), actor=PI, action="append_provisional_evidence"))
run("T9", lambda: h.validate_handoff(hof(16, C, "agent-product-director")))
run("T10", lambda: P("agent-product-director"))
```

## 4. Open items

| Item | Owner | Depends on | Next action |
|---|---|---|---|
| F14-F17 roster | business owner | none | name the approved roster; record a `DEC` |
| F2 no #36-#39 evidence | business owner | none | accept string search or reopen #36 |
| F8 no bottleneck evidence | business owner | roster | supply evidence or a written exception |
| F12, F13, F20 (not filed) | business owner to approve filing under #27 | none | file |
| Empty Constitution layer | business owner | none | confirm canonical location |
| Drive decision records unread here | business owner | content-read approval | confirm none decides hierarchy (#41 comment found none) |
| Runtime unverified (#43) | #30 owner (business owner) | a runtime host | observe one delegated task |

## 5. Acceptance status

| Issue | Criterion | Status |
|---|---|---|
| #41 | No duplicate diagram; generic findings linked; no repeat of Transformation Agent work; nothing modified | PASS |
| #41 | Evidence per discrepancy | PASS: F14-F17 read at source, F17 corrected (section 0.1) |
| #42 | Snapshot reused; folders accounted for; permitted separated from proven; no Drive write; approval recorded | PASS |
| #42 | Source vs derived, steward and retention, duplicate, stale, orphan, schema list | PARTIAL: source vs derived PASS (DISC-02 section 6); steward, retention, duplicate, stale, orphan and schema are only partly covered in DISC-02 sections 3 and 5 |
| #43 | Existing tests mapped; no new suite; gaps marked unverified; synthetic reproducible traces; no runtime change | PASS |
| #43 | Source IDs, versions, filters and provenance for live agents | BLOCKED (no runtime host) |
| All | Independent reviewer sign-off | see [QA checklist](./qa-checklist.md) |

SYS issues #25-#32 closed on 2026-12-23; their code is in `0bd0561` through PR #70.

## Addendum, 2026-12-24

Changes since the baseline. The rows above are not repeated or re-inventoried.

| Item | Change | Hierarchy impact |
|---|---|---|
| `feat/cos-baseline` | none; still `0bd0561` | none |
| `claude/stoic-einstein-7lpakf` `45b3889` | design set v0.7, documents only | is the #44 design; now on this branch |
| `claude/stoic-einstein-7lpakf` `ec4247a` | four code commits, unmerged | drift listed in [22](./22-phase-b-workflow-and-qa.md) section 8 |
| `claude/sys-69-read-limits` `12c61d7` | read-limit fix, unmerged | closes K-F3 if accepted |
| 15 December authority matrix | now read: agents may not assign tasks | the Director conflicts; needs supersession |

## Addendum, 2026-12-25

| Item | Change | Hierarchy impact |
|---|---|---|
| `feat/cos-baseline` | none; still `0bd0561` | none |
| `ec4247a` and `12c61d7` | merged into `claude/youthful-bohr-ewc15h`, with fixes; not on the baseline | K-F3 fixed on the branch only |
| Pull request #35 | none; still `c1ca1c4`, open | see [24](./24-issue-progress-register.md) section 4 |

Current state by issue: [24](./24-issue-progress-register.md).
