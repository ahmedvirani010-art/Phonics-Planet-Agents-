# Agent Hierarchy: Delta Register (#41, #42, #43)

**Owner:** business owner.

**Status:** discovery output, not independently reviewed. Changes nothing.

- Baseline: `claude/sys-09-approval-authority` @ `6f9246e`. Provisional: SYS/MEM work there is unmerged.
- Date: 2026-12-22.
- `system-overview.md` blob `529c8f2b8508d5adbde8859b84c6829a5f7ed718` at that commit.
- `mem-01-current-state-inventory.md` blob `643197412ce9aa6745e8431a9d557cd01fef5051`. Marked historical.
- Baseline checks: validator passed (0 critical, high, medium), ruff clean, 480 tests passed.

## 1. Hierarchy delta (#41)

Verified as documented: `agent-chief-of-staff` reports to owner; five specialists report to it; Educational QA is a skill
(`docs/architecture/system-overview.md:133`, `agents/chief-of-staff/IDENTITY.md:25`, `governance/agent-registry-policy.yaml:13`).
The existing system design stays authoritative. No new current-state diagram.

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
- One working-memory folder matches no registered agent. No folder exists for a Product Director.

### Agent to source

Permitted access comes from each `TOOLS.yaml` and `governance/permission-contract.yaml`. It does not show actual use.

| Agent | Layer 02 subfolder | Layer 07 folder | Layer 09 subfolder | Also scoped | Retrieval tested |
|---|---|---|---|---|---|
| Chief of Staff | all | all | all | whole OS | yes |
| Customer intelligence | exists | exists | none scoped | 03, 08 | yes |
| Product innovation | **missing** | exists | exists (Product Specifications) | 03 | yes |
| SEO marketplace | **missing** | exists | **missing** (Marketplace Listings) | 03 | evaluation dataset only |
| AEO brand authority | **missing** | **missing** (F10) | **missing** | 03, 08 | no |
| Faceless marketing | **missing** | exists | **missing** | 03, 08 | no |

| ID | Finding | Owner issue | Evidence |
|---|---|---|---|
| F10 | Code and agent files say `AEO & Brand Authority`; Drive working-memory folder says `AEO and Brand Authority`. Code would treat the Drive folder as not the agent's own | #28 | `services/governance_service.py:124`; `agents/aeo-brand-authority/TOOLS.yaml:9` |
| F11 | 8 of 22 specialist scopes name a folder that does not exist. Layer 02 is organised by domain, not agent | #28 | `agents/*/TOOLS.yaml` against Drive folder list |

**Blocked (needs content access):** schema validity, orphan references, stale or superseded content, classification (#53),
per-record owner, approval state and retention. No duplicate paths were found.

## 3. Runtime context (#43)

| Agent | Retrieval path | Test evidence | Observed runtime |
|---|---|---|---|
| CoS | direct, context, hybrid | `test_retrieval_parity.py`, `test_retrieval_benchmark.py` | unverified |
| Customer intelligence | direct, hybrid | `test_hybrid_retrieval.py`, `test_cross_agent_consistency.py` | unverified |
| Product innovation | direct, evaluation | `test_mem04_remediation.py`, `memory_eval_v1.json` | unverified |
| SEO marketplace | evaluation | `memory_eval_v1.json` | unverified |
| AEO, faceless marketing | none specific | generic denial tests in `test_boundary_bypass.py` | unverified |
| CoS to Product Director to specialist | **not implemented** | none | none |

Prompt assembly and instruction loading happen outside this repository. Unverified.
`HandoffService` has no runtime caller.

### Handoff traces (synthetic, in-memory transport)

| ID | Case | Result |
|---|---|---|
| T1-T3 | CoS validates and writes a handoff; recipient reads it | allowed |
| T4 | Non-recipient specialist reads an `internal` handoff | allowed (layer 04 is readable by all specialists) |
| T5 | Recipient reads a `restricted` handoff | denied, but CoS could still write it |
| T6 | Specialist returns a handoff to CoS | allowed |
| T7 | Specialist hands off to a peer specialist | allowed by validator |
| T8 | Product innovation writes a handoff naming CoS as sender | **allowed** |
| T9-T10 | Handoff to, or identity for, `agent-product-director` | rejected |

| ID | Finding | Owner issue |
|---|---|---|
| F12 | The write path does not check `from_agent` against the writer (T8). Delegation chains cannot be trusted from records | #27 |
| F13 | A `restricted` handoff to a specialist is stored but unreadable by its recipient (T5) | #27 |

Reproduce from the repository root:

```python
import sys; sys.path.insert(0, ".")
from tests.fixtures.memory import make_stack, COS, PI, P
from tests.fixtures.records import make_valid_records
L = "04 - Episodic Memory"

def hof(n, sender, to, cls="internal"):
    r = dict(make_valid_records()["agent-handoff"])
    r.update(id=f"HOF-{n:06d}", from_agent=sender, to_agent=to,
             created_by=sender, owner=sender, classification=cls)
    return r

_, m, _ = make_stack()
m.create_record(L, "agent-handoff", hof(11, "agent-chief-of-staff", "agent-product-innovation"), actor=COS)
print(m.get_record(L, "HOF-000011", caller=P("agent-seo-marketplace"))["id"])  # T4
print(m.create_record(L, "agent-handoff", hof(15, "agent-chief-of-staff", "agent-seo-marketplace"),
      actor=PI, action="append_provisional_evidence").verified)  # T8
```

## 4. Acceptance status

| Issue | Criterion | Status |
|---|---|---|
| #41 | No duplicate diagram; evidence per discrepancy; generic findings linked; no repeat of Transformation Agent work; nothing modified | PASS |
| #42 | Snapshot reused; folders accounted for; permitted separated from proven; no Drive write; approval recorded | PASS |
| #42 | Source vs derived classification; duplicate, stale, orphan, schema list | BLOCKED (metadata only) |
| #43 | Gaps demonstrated or marked unverified; no new suite; no runtime change; traces synthetic | PASS |
| #43 | Full crosswalk to MEM/SYS test IDs | PARTIAL (mapped by file) |
| All | Independent reviewer sign-off | BLOCKED until #45 |

SYS issues #25-#32 are open, so their inputs are provisional.
