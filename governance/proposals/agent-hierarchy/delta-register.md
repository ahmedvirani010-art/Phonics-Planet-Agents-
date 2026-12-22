# Agent Hierarchy: Delta Register (#41, #42, #43)

**Owner:** business owner.

**Status:** discovery output, not independently reviewed. Changes nothing.

- Discovery baseline (owner's answer in the planning session, 2026-12-22): `claude/sys-09-approval-authority` @ `6f9246e`.
  Provisional: its SYS/MEM work is unmerged.
- The [#41 comment](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/41) of 2026-12-22 names
  `feat/cos-baseline` @ `4d144ad` as canonical instead. `agents/` is identical at both; `workflows/` differs only by additions
  in the pipeline file. Which line is authoritative stays open (#62).
- Reused: [system design](../../../docs/architecture/system-overview.md), [MEM-01 inventory](../../../docs/architecture/mem-01-current-state-inventory.md),
  [MEM-01 to 03 plan](../../../docs/architecture/mem-01-03-integration-plan.md), memory work #15-#22.
- Date: 2026-12-22.
- `system-overview.md` blob `529c8f2b8508d5adbde8859b84c6829a5f7ed718` at that commit.
- `mem-01-current-state-inventory.md` blob `643197412ce9aa6745e8431a9d557cd01fef5051`. Marked historical.
- Baseline checks: validator passed (0 critical, high, medium), ruff clean, 480 tests passed.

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
| F17 | Drive workforce redesign page | #41 comment: a third model with eight numbered roles | owner | Third candidate roster | #41 comment D5 |
| F18 | Specialists are operational | All five specialist `AGENTS.md` say follow CoS `AGENTS.md` "at all times"; #41 comment: `main` forbids inheriting CoS authority | #27, #62 | Moved specialists would still take CoS instructions | `agents/product-innovation/AGENTS.md:3` |
| F19 | AEO is a conditional stage | CoS launch workflow has no AEO step; stage 9 does not depend on stage 7 | #28, #62 | Routing gap | `agents/chief-of-staff/WORKFLOWS.yaml`; `workflows/end-to-end-product-pipeline.yaml` |
| F21 | A new role could start as `planned` | `planned` agents can be delegated to and own stages (#41 comment D9) | #59 | `planned` is no safe holding state for a Director | `governance/agent-registry-policy.yaml:6` |

Rows F15-F17, the Drive part of F14 and the `main` part of F18 come from the #41 comment. They rest on Drive content or
`main`, which this register did not read. Treat them as reported, not verified here.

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

**Method:** read-only Drive metadata (`search_files`), owner-approved 2026-12-22, metadata only. No file opened, no write.
**Coverage:** 277 items visible to the connector under `Phonics Planet OS`: 71 folders (13 layers, 58 nested), 206 files.
Every parent resolved. Paged by modified time, so items sharing a boundary timestamp could be missed.
Top-level counts match the MEM-01 snapshot of 2026-12-20.

| Layer | Nested folders | Files | Types |
|---|---:|---:|---|
| Root (outside layers) | 0 | 12 | HTML |
| `00 - Master Index and Context` | 0 | 2 | JSON |
| `01 - Business Constitution` | 0 | 0 | none |
| `02 - Shared Business Knowledge` | 15 | 70 | PDF 37, JSON 11, MD 9, DOCX 7, TXT 4, other 2 |
| `03 - Active Initiatives` | 4 | 13 | JSON: 1 `INIT`, 7 `TASK`, 5 `HOF` |
| `04 - Episodic Memory` | 3 | 3 | PDF 2, JSON 1 |
| `05 - Decisions and Approvals` | 4 | 5 | JSON 4 (includes 2 `DEC`, 1 `APR`), PDF 1 |
| `06 - Performance and Learning` | 5 | 0 | none |
| `07 - Agent Working Memory` | 9 | 3 | JSON 2, MD 1 |
| `08 - Research and Evidence` | 3 | 3 | JSON: 3 `EVD` |
| `09 - Business Deliverables` | 10 | 43 | JSON 23, MD 6, PNG 6, CSV 5, TXT 3 |
| `10 - Governance` | 1 | 42 | JSON: 42 `AUD` |
| `11 - Staging and Review` | 3 | 3 | JSON 1, Doc 1, XLSX 1 |
| `99 - Archive` | 1 | 7 | MD 6, ZIP 1 |

- Source vs derived: no file is named `PAGE-*`, `ENT-*` or `REL-*`, so no compiled wiki or graph is visible by name.
- `01 - Business Constitution` is still empty (MEM-01 `RSK-01`).
- Working-memory folders exist for two roles with no agent at the baseline: Organic Reach Head and Educational QA (a skill here).
  Both are agents at `b0d1fae` (F14). No folder exists for a Product Director.

### Agent to source

Declared access, not actual use. "Scoped" is each `TOOLS.yaml`; "contract" is `governance/permission-contract.yaml`.

| Agent | Layer 02 subfolder | Layer 07 folder | Layer 09 subfolder | Also scoped | Retrieval tested |
|---|---|---|---|---|---|
| Chief of Staff | all | all | all | whole OS | yes |
| Customer intelligence | exists | exists | none scoped | 03, 08 | yes |
| Product innovation | **missing** | exists | exists (Product Specifications) | 03 | evaluation dataset only |
| SEO marketplace | **missing** | exists | **missing** (Marketplace Listings) | 03 | evaluation dataset only |
| AEO brand authority | **missing** | **missing** (F10) | **missing** | 03, 08 | writes only |
| Faceless marketing | **missing** | exists | **missing** | 03, 08 | writes only |
| Educational QA skill | no `TOOLS.yaml` | folder exists, no grant | read, create QA report | 06 by contract | QA write tested |

The contract also grants all specialists read on layers 01, 04, 05, 06, 09, 10, 11 and 99, with appends or proposals on
02-06, 08 and 11. No specialist `TOOLS.yaml` scopes 01, 04, 05, 06, 10, 11 or 99. The two sources disagree, and code follows
the contract: trace T4 reads layer 04.

**Domain register.** Layer steward, access class and review cadence are in
[MEM-01 section 2](../../../docs/architecture/mem-01-current-state-inventory.md). Layer counts above are current.
Retention rules are not recorded there (archive policy is an open approval item in MEM-01 section 7). Per-record steward,
classification, approval state and retention are **not delivered**: they need content access.

| ID | Finding | Owner issue | Evidence |
|---|---|---|---|
| F10 | Code and agent files say `AEO & Brand Authority`; Drive working-memory folder says `AEO and Brand Authority`. Code would treat the Drive folder as not the agent's own | #28 | `services/governance_service.py:124`; `agents/aeo-brand-authority/TOOLS.yaml:9` |
| F20 | `TOOLS.yaml` Drive scopes disagree with the permission contract | #27 | see paragraph above |
| F11 | 8 of 22 specialist scopes name a folder that does not exist. Layer 02 is organised by domain, not agent | #28 | `agents/*/TOOLS.yaml` against Drive folder list |

**Blocked (needs content access):** schema validity, orphan references, stale or superseded content, classification (#53),
per-record owner, approval state and retention. No duplicate paths were found.

## 3. Runtime context (#43)

Status: **PARTIAL**. Declared context and test coverage are mapped. What a model host actually loads was not observed.

### Context sources (the same for each active agent unless noted)

| Class | Source | Retrieval path | Evidence | Observed runtime |
|---|---|---|---|---|
| Always loaded (declared) | root `AGENTS.md`, own `AGENTS.md`; specialists also CoS `AGENTS.md` | agent host | declaration only | unverified |
| Conditional (declared) | skills named per pipeline stage | agent host | declaration only | unverified |
| Retrieved records | wiki, graph, episodic, task, initiative, knowledge | `MemoryService.retrieve()` | tests below | unverified |
| Tool-accessible | layers in the matrix in section 2 | `DriveTransport` | tests below (synthetic) | unverified |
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
| H1 | `test_history_and_read_failures.py::test_superseded_record_stays_readable_in_every_phase` | CoS direct and hybrid reads in each rollout phase | SYS-06 #30 |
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
| Drive content checks (#42 blocked) | business owner | content-read approval | approve or accept the gap |
| Drive decision records unread here | business owner | content-read approval | confirm none decides hierarchy (#41 comment found none) |
| Runtime unverified (#43) | #30 owner (business owner) | a runtime host | observe one delegated task |

## 5. Acceptance status

| Issue | Criterion | Status |
|---|---|---|
| #41 | No duplicate diagram; generic findings linked; no repeat of Transformation Agent work; nothing modified | PASS |
| #41 | Evidence per discrepancy | PARTIAL: F15-F17 cite the #41 comment, not re-verified |
| #42 | Snapshot reused; folders accounted for; permitted separated from proven; no Drive write; approval recorded | PASS |
| #42 | Source vs derived, steward and retention, duplicate, stale, orphan, schema list | BLOCKED (metadata only) |
| #43 | Existing tests mapped; no new suite; gaps marked unverified; synthetic reproducible traces; no runtime change | PASS |
| #43 | Source IDs, versions, filters and provenance for live agents | BLOCKED (no runtime host) |
| All | Independent reviewer sign-off | see [QA checklist](./qa-checklist.md) |

SYS issues #25-#32 are open, so their inputs are provisional.
