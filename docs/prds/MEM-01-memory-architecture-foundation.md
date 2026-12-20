# Feature PRD — `MEM-01`: Memory Architecture Inventory & Target Design

| Field | Value |
| :--- | :--- |
| **Document ID** | `PRD-MEM-01` |
| **GitHub Issue** | [#15 — MEM-01 — Inventory current memory architecture and approve target design](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/15) |
| **Workstream** | Memory architecture foundation |
| **Phase** | Phase 0 — Discovery and design |
| **Suggested Owner** | `agent-chief-of-staff` + Technical Lead |
| **Change Classification** | **Material** (`OWNER ACTION REQUIRED` per [`governance/change-control.md`](../../governance/change-control.md)) |
| **Status** | Draft — Pending Owner Approval |
| **Downstream Dependents** | `MEM-02` (#16), `MEM-03` (#17), `MEM-04` (#18), `MEM-05` (#19), `MEM-06` (#20), `MEM-07` (#21), `MEM-08` (#22) |
| **Branch** | `docs/mem-01-feature-prd` |
| **Date** | 2026-12-20 |

> [!NOTE]
> Issue [#15](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/15) references an external parent PRD link (`https://chatgpt.com/s/t_6b27ac74dfb48191ae708255835b36fc`) that was not accessible during automated discovery. This document is grounded strictly in verified repository artifacts, GitHub issues `#15`–`#22`, and structural metadata from live Google Drive (`Phonics Planet OS/`). No live business payload data, customer records, or credentials are reproduced in this repository.

---

## 1. Executive Summary & Problem Statement

Phonics Planet's AI workforce already enforces a strong **three-environment separation**—Google Drive (`Phonics Planet OS/`) as authoritative business memory, GitHub (`Phonics-Planet-Agents-`) as technical contracts/validators/governance, and local workspace as temporary execution—backed by Draft 2020-12 JSON Schemas, optimistic concurrency (`record_version`), pre-update checkpoints, post-write verification, and default-deny governance controls.

However, as the multi-agent workforce scales from single-initiative orchestration into ongoing product creation, customer intelligence, SEO/AEO optimization, and marketing loops, **five structural memory limitations** prevent reliable cross-agent recall and safe incremental evolution:

1. **No curated, compiled knowledge layer:** Agents either load raw source files or rely on ad-hoc pointers; derived summaries are not systematically compiled, linked to sources, or checked for staleness.
2. **Untyped relationships & missing bi-temporal history:** [`schemas/_base.schema.json`](../../schemas/_base.schema.json) supports flat `related_records` and `evidence_refs` string arrays plus `created_at`/`updated_at`, but cannot express typed directed relationships (`supports`, `addresses`, `depends_on`, `supersedes`, `derived_from`, `assigned_to`, `approved_by`) or distinguish *valid time* (when a fact was true) from *recorded time* (when it was stored).
3. **Configuration and path drift between GitHub and Drive:** The documented layer count, permission contract, flat path builder, and agent roster do not fully match the live `Phonics Planet OS/` folder tree.
4. **No task-aware hybrid retrieval:** [`MemoryService.get_context()`](../../services/memory_service.py) performs exact lookups and linear filename suffix scans without authority weighting, recency/validity ranking, graph traversal, or bounded context budgets.
5. **Read-only CLI transport gap:** [`GDriveCliTransport`](../../integrations/google_drive/transport.py) depends on a static `file_id_map` and explicitly rejects `write_json()`, leaving governed write automation decoupled from live Drive persistence.

`MEM-01` establishes the **verified current-state baseline**, documents the **target hybrid graph-enhanced architecture**, locks down **source-of-truth, conflict-resolution, and access-boundary rules**, and serves as the **mandatory Owner Approval Gate** before any Phase 1 implementation (`MEM-02` / `MEM-03`) begins.

---

## 2. Goals, Non-Goals & Explicit Exclusions

### 2.1 Goals
- **G1 — Evidence-based baseline:** Inventory all memory-related components in Google Drive (`Phonics Planet OS/`) and GitHub (`Phonics-Planet-Agents-`), mapping read/write paths, identifiers, metadata, duplication risks, and agent access boundaries.
- **G2 — Target architecture approval:** Define a cohesive, ADK-inspired layered hybrid graph-enhanced architecture covering knowledge compilation (`MEM-02`), typed graph + bi-temporal semantics (`MEM-03`), layered service/adapters (`MEM-04`), hybrid retrieval (`MEM-05`), observation/learning capture (`MEM-06`), evaluation/regression (`MEM-07`), and governance (`MEM-08`).
- **G3 — Explicit authority & conflict rules:** Document unambiguous precedence, source-of-truth hierarchy, conflict detection, and non-destructive supersession rules.
- **G4 — Security & boundary enforcement:** Define data classifications, per-agent access matrices, and prohibited data locations.
- **G5 — Material change readiness:** Satisfy all 5 Material Change Proposal requirements in [`governance/change-control.md`](../../governance/change-control.md) so the Business Owner can review and approve safely.

### 2.2 Non-Goals (Out of Scope for `MEM-01`)
- Implementing runtime code for the compiled wiki, graph index, layered memory service, hybrid retriever, or eval harness (owned by `MEM-02` through `MEM-08`).
- Migrating or restructuring existing live Google Drive records or deleting legacy HTML/archive artifacts.
- Changing any agent permissions, `main` branch code, or live Etsy/TpT/social systems.

### 2.3 Hard Exclusions
> [!CAUTION]
> Per Issue `#15` and [`governance/technical-guardrails.md`](../../governance/technical-guardrails.md) §3 (**Zero unauthorized spend**):
> - **NO paid Mem0 or Graphiti dependencies** (or any paid vector/graph SaaS).
> - **NO full Google Cloud migration** (Cloud Run, Firestore, Vertex AI, etc.) unless separately proposed and approved by the Business Owner.
> - **NO live business memory, customer data, raw research, or credentials committed to GitHub.**
> - **NO silent overwrites** of `01 - Business Constitution/`, approved `DEC-*` records, or `99 - Archive/`.

---

## 3. Stakeholders & Target Consumers

| Role / Actor | Canonical ID | Primary Need from Memory Architecture |
| :--- | :--- | :--- |
| **Business Owner** | `owner` | Clear approval gates, auditability, zero hidden spend, authoritative control over Constitution/DEC records. |
| **Chief of Staff** | `agent-chief-of-staff` | Index custody, Category B knowledge promotion, conflict triage, daily/weekly/monthly reconciliation. |
| **Customer Intelligence** | `agent-customer-intelligence` | Provenance-backed pains, personas, and evidence (`EVD-*`) linked to products and initiatives. |
| **Product Innovation** | `agent-product-innovation` | Scoped phonics/SoR rules, standards references, product specs (`PROD-*`, `OPP-*`), and QA feedback loops. |
| **SEO & Marketplace** | `agent-seo-marketplace` | Current listing audits (`LIST-*`), keyword/demand evidence, and supersession of stale listing facts. |
| **AEO & Brand Authority** | `agent-aeo-brand-authority` | Verified claims, brand positioning, and authoritative citations (`AEO-*`) without hallucinated authority. |
| **Faceless Marketing** | `agent-faceless-marketing` | Approved campaign angles (`MKT-*`), creative constraints, and validated performance learnings. |
| **Educational QA Gate** | `skill-educational-quality-assurance` | Independent read access to SoR rules, product specs, and evidence to issue `QA-*` gates without self-approval. |
| **Technical Maintainers** | Engineering / Agent Maintainers | Versioned schemas, transport adapters, synthetic test fixtures, and deterministic validation (`validate_repo.py`, `pytest`). |

---

## 4. Current-State Baseline Inventory & Data-Flow Map (`FR-1`)

### 4.1 Google Drive Inventory (`Phonics Planet OS/`)

*Root folder verified structurally in Google Drive (folder ID recorded outside business-data payload; read-only inspection conducted 2026-12-20). Note: Drive also contains root-level legacy snapshots (`Phonics-Planet-OS.{pdf,docx,xlsx,json}`) and 12 root-level `phonics_planet_os*.html` files outside the numbered layers.*

| Drive Layer | Subfolders / Observed Record Prefixes | Current Role | Observed Baseline Gap |
| :--- | :--- | :--- | :--- |
| `00 - Master Index and Context/` | `Central-ID-Register.json`, `Master-Memory-Index.json` | Global index, ID registry, metadata lookup | **Missing from [`permission-contract.yaml`](../../governance/permission-contract.yaml)** |
| `01 - Business Constitution/` | *(currently empty)* | Highest-precedence owner-approved rules (`AGENTS.md` §1) | **Empty folder** — precedence target has no authoritative documents yet |
| `02 - Shared Business Knowledge/` | Subfolders: `AEO Intelligence`, `Commercial Intelligence`, `Competitor Intelligence`, `Customer Intelligence`, `Educational Knowledge`, `Marketing Intelligence`, `Product Intelligence`, `SEO Intelligence` (includes legacy ETSYSPACE docs, PDFs, `OPP-*`, audits) | Authoritative/shared `KB-*` knowledge across business domains | Mixed formats (`.md`, `.json`, `.docx`, `.pdf`, `.xlsx`, `.txt`) with no compiled wiki layer or normalized `KB-*` index |
| `03 - Active Initiatives/` | Subfolders: `AEO and Brand Authority`, `Listing Optimization`, `Marketing Campaigns`, `Product Development` (`INIT-*`, `TASK-*`, `HOF-*`) | Active initiatives, tasks, and handoff records | **Nested path mismatch:** [`DrivePathBuilder.initiative_path()`](../../services/memory_service.py) expects flat `03 - Active Initiatives/{id}.json` |
| `04 - Episodic Memory/` | `Daily Logs/` (`DAILY-*`, PDF briefs), `Monthly Reviews/`, `Weekly Summaries/` | Time-stamped operational logs and summaries | No automated consolidation link to `KB-*` or temporal graph |
| `05 - Decisions and Approvals/` | `Decision Ledger/` (`DEC-*`), `Owner Approval Queue/` (`APR-*`, PDF brief), `Proposed Changes/` (`DEC-*`, `EXEC-PACKET-*`), `Rejected and Deferred Proposals/` | Owner-approved decisions, approval packets, and proposals | `DEC-*` exists in both `Decision Ledger/` and `Proposed Changes/`; requires strict status/authority filtering |
| `06 - Performance and Learning/` | `Business KPIs/`, `Experiments/`, `Lessons Learned/`, `Marketing Performance/`, `Product Performance/` | Post-execution observations & metrics | Currently empty subfolders; motivates `MEM-06` |
| `07 - Agent Working Memory/` | `AEO and Brand Authority/`, `Checkpoints/`, `Chief of Staff/`, `Customer Intelligence/`, `Educational QA/`, `Faceless Marketing/`, `Organic Reach Head/`, `Product Innovation/`, `SEO and Marketplace/` | Scratch working memory & `pre-update-*` recovery checkpoints | **Roster asymmetry:** includes `Organic Reach Head/` and `Educational QA/` folders not modeled as top-level directories in GitHub `agents/` |
| `08 - Research and Evidence/` | `Raw Research/` (`EVD-*`), `Source Register/`, `Validated Research/` | Append-only evidence records and source register | No automated promotion tracking from `Raw Research/` to `Validated Research/` or `KB-*` |
| `09 - Business Deliverables/` | `Listing Recommendations/` (`LIST-*`, legacy launch kits), `Marketing Content/` (`AEO-*`, `MKT-*`), `Product Specifications/` (`OPP-*`, `PROD-*`), `Quality Assurance/` (`QA-*`) | Draft and QA-gated business deliverables | Mix of schema-tracked JSON records and multi-file launch-kit asset directories |
| `10 - Governance/` | `Audit Log/` (`AUD-*`) | Immutable governance & action audit trail | Mix of sequential (`AUD-000002`) and timestamped (`AUD-20261214T...`) naming conventions |
| `11 - Staging and Review/` | `Exploratory-18M-Brand-Roadmap/`, `Phase1-Integration-Test/`, `Pilot-INIT-000002/` (`CHG-*`) | Category C change proposals & pilot staging | Needs clear separation between formal `CHG-*` packets and exploratory drafts |
| `99 - Archive/` | `Legacy-ETSYSPACE-App-Docs/`, archived zip bundle | Read-only historical archive | Protected layer; no permanent deletion without owner approval |

### 4.2 GitHub Repository Inventory (`Phonics-Planet-Agents-`)

| Category | Exact Repository Files | Role in Memory Architecture |
| :--- | :--- | :--- |
| **Root & Architecture Docs** | [`AGENTS.md`](../../AGENTS.md), [`docs/architecture/system-overview.md`](../architecture/system-overview.md) | Top-level precedence, mandatory memory protocol, 3-environment overview. *(Note: `system-overview.md` cites "8 logical layers" vs. 13 live Drive folders.)* |
| **Governance Contracts** | [`governance/permission-contract.yaml`](../../governance/permission-contract.yaml), [`governance/approval-workflow.yaml`](../../governance/approval-workflow.yaml), [`governance/change-control.md`](../../governance/change-control.md), [`governance/technical-guardrails.md`](../../governance/technical-guardrails.md) | Layer permission matrix, approval levels, semver & material-change rules, security/spend guardrails. |
| **Core Runtime** | [`core/config.py`](../../core/config.py), [`core/execution_context.py`](../../core/execution_context.py), [`core/exceptions.py`](../../core/exceptions.py), [`core/agent_registry.py`](../../core/agent_registry.py), [`core/workflow_engine.py`](../../core/workflow_engine.py), [`core/logging.py`](../../core/logging.py) | Config validation (`PP_DRIVE_ROOT_FOLDER_ID`, `PP_DRIVE_MASTER_INDEX_FILE_ID`), secret redaction, registry, workflow engine, typed exceptions. |
| **Memory & Governance Services** | [`services/memory_service.py`](../../services/memory_service.py), [`services/approval_service.py`](../../services/approval_service.py), [`services/governance_service.py`](../../services/governance_service.py), [`services/handoff_service.py`](../../services/handoff_service.py), [`services/validation_service.py`](../../services/validation_service.py), [`services/content_safety.py`](../../services/content_safety.py) | Governed Drive read/write client, optimistic concurrency, checkpoints, `verify_write`, `HOF-*` separation-of-duties checks, Draft 2020-12 validation, prompt-injection screening. |
| **Drive Integration** | [`integrations/google_drive/transport.py`](../../integrations/google_drive/transport.py), [`integrations/google_drive/drive_memory.py`](../../integrations/google_drive/drive_memory.py), [`integrations/google_drive/exceptions.py`](../../integrations/google_drive/exceptions.py) | `DriveTransport` protocol, `InMemoryTestDriveTransport` (testing), read-only `GDriveCliTransport` (production), backward-compatible facade. |
| **JSON Schemas (Draft 2020-12)** | [`_base.schema.json`](../../schemas/_base.schema.json), [`agent-handoff.schema.json`](../../schemas/agent-handoff.schema.json), [`approval.schema.json`](../../schemas/approval.schema.json), [`change-proposal.schema.json`](../../schemas/change-proposal.schema.json), [`decision.schema.json`](../../schemas/decision.schema.json), [`evidence.schema.json`](../../schemas/evidence.schema.json), [`initiative.schema.json`](../../schemas/initiative.schema.json), [`knowledge.schema.json`](../../schemas/knowledge.schema.json), [`memory-update.schema.json`](../../schemas/memory-update.schema.json), [`quality-review.schema.json`](../../schemas/quality-review.schema.json), [`task.schema.json`](../../schemas/task.schema.json) | Canonical envelopes (`id`, `schema_version`, `status`, `created_at`, `updated_at`, `created_by`, `owner`, `approval_status`, `validation_status`, `related_records`, `evidence_refs`, `record_version`). |
| **Agent Memory Protocols** | `agents/{aeo-brand-authority,chief-of-staff,customer-intelligence,faceless-marketing,product-innovation,seo-marketplace}/MEMORY.md` | Role-specific read/write custody, update categories (A/B/C), and maintenance cadences. |
| **Memory & Governance Skills** | [`skills/shared/memory-retrieval/SKILL.md`](../../skills/shared/memory-retrieval/SKILL.md), [`skills/shared/memory-handoff/SKILL.md`](../../skills/shared/memory-handoff/SKILL.md), [`skills/shared/knowledge-promotion/SKILL.md`](../../skills/shared/knowledge-promotion/SKILL.md), [`skills/shared/evidence-validation/SKILL.md`](../../skills/shared/evidence-validation/SKILL.md), [`skills/shared/decision-proposal/SKILL.md`](../../skills/shared/decision-proposal/SKILL.md), [`skills/shared/approval-verification/SKILL.md`](../../skills/shared/approval-verification/SKILL.md), [`skills/educational-quality-assurance/SKILL.md`](../../skills/educational-quality-assurance/SKILL.md) | Reusable operational procedures invoking memory retrieval, promotion, QA, and handoff contracts. |
| **Workflows & Scripts** | [`workflows/end-to-end-product-pipeline.yaml`](../../workflows/end-to-end-product-pipeline.yaml), [`scripts/validation/validate_repo.py`](../../scripts/validation/validate_repo.py), [`scripts/validation/schema_validator.py`](../../scripts/validation/schema_validator.py), [`scripts/governance/enforcer.py`](../../scripts/governance/enforcer.py) | Orchestration graph, repo-wide YAML/schema/secret validation, runtime governance enforcement. |
| **Tests & Fixtures** | `tests/contract/test_schemas.py`, `tests/integration/test_memory_service.py`, `tests/security/test_governance_security.py`, `tests/unit/test_core.py`, `tests/unit/test_agent_registry_and_workflows.py`, `tests/unit/test_workstreams.py`, `tests/unit/test_learning_commons_bridge.py`, `tests/fixtures/records.py` | Synthetic verification of schemas, concurrency, checkpoints, governance, and plugins. |

#### 4.2.1 Component-by-Component Assessment & Disposition Matrix

Every existing memory-related component receives an explicit disposition (`retain`, `modify`, `replace`, or `retire`) before Phase 1 implementation begins:

| Existing / Target Component | 5-Tier Status Classification | Disposition | Rationale & Target Mapping |
| :--- | :--- | :--- | :--- |
| [`services/memory_service.py`](../../services/memory_service.py) | **Implemented and tested** (in-memory); **Partially implemented** (Drive CLI) | **Modify** | Retain concurrency, checkpoint, protected-layer, and `verify_write` logic; extend with index-backed path resolution and compiled wiki retrieval (`MEM-02`, `MEM-04`, `MEM-05`). |
| [`integrations/google_drive/drive_memory.py`](../../integrations/google_drive/drive_memory.py) | **Implemented and tested** | **Retain** | Preserve backward-compatible `DriveMemoryClient` alias while callers transition to layered `MemoryService` interfaces (`MEM-04`). |
| [`integrations/google_drive/transport.py`](../../integrations/google_drive/transport.py) | **Partially implemented** (`GDriveCliTransport` read-only, static `file_id_map`) | **Modify** | Retain `DriveTransport` protocol & `InMemoryTestDriveTransport`; replace static `file_id_map` dependency with dynamic Drive ID resolution and governed staged write adapter (`MEM-04`). |
| [`schemas/_base.schema.json`](../../schemas/_base.schema.json) | **Implemented and tested** | **Retain** (extend compatibly) | Preserve Draft 2020-12 envelope; add optional bi-temporal and typed-edge definitions backward-compatibly (`MEM-03`). |
| [`schemas/knowledge.schema.json`](../../schemas/knowledge.schema.json) | **Implemented and tested** | **Modify** (extend) | **Do not create a competing knowledge system.** Extend backward-compatibly with structured provenance, 4-way assertion types, relationships/backlinks, and temporal validity (`MEM-02`, `MEM-03`). |
| [`schemas/memory-update.schema.json`](../../schemas/memory-update.schema.json) | **Implemented and tested** | **Retain** | Continue enforcing Category A/B/C update envelopes and `write_verified` audit semantics (`MEM-04`, `MEM-08`). |
| [`skills/shared/memory-retrieval/SKILL.md`](../../skills/shared/memory-retrieval/SKILL.md) | **Implemented but not tested adequately** (procedural doc only) | **Modify** | Update methodology to consume task-aware hybrid retrieval and surface staleness/conflict indicators (`MEM-05`). |
| [`skills/shared/memory-handoff/SKILL.md`](../../skills/shared/memory-handoff/SKILL.md) | **Implemented but not tested adequately** (procedural doc only) | **Retain** | Keep mandatory `HOF-*` + `verify_write` completion gate; align with layered service adapter (`MEM-04`). |
| [`skills/shared/knowledge-promotion/SKILL.md`](../../skills/shared/knowledge-promotion/SKILL.md) | **Implemented but not tested adequately** (policy not enforced in code) | **Retain** (enforce in code) | Keep `agent-chief-of-staff`-only Category B promotion rule and enforce it programmatically in `WikiService` publication checks (`MEM-02`). |
| [`governance/permission-contract.yaml`](../../governance/permission-contract.yaml) | **Partially implemented** (omits `00 - Master Index and Context`) | **Modify** | Explicitly add `00 - Master Index and Context` and reconcile agent working-memory roster (`MEM-01` → `MEM-08`). |
| [`docs/architecture/system-overview.md`](../architecture/system-overview.md) | **Partially implemented** (stale "8 logical layers") | **Modify** | Reconcile layer count to 13 numbered Drive folders (`00`–`11`, `99`) upon owner approval. |
| Linear suffix scan in `MemoryService.get_context()` | **Partially implemented** (no ranking/graph/temporal filters) | **Replace** | Replace internal scan with indexed/hybrid retrieval (`MEM-05`), preserving backward-compatible `get_context()` signature. |
| Root-level Drive legacy HTML/snapshot files | **Implemented but not tested adequately** (unindexed snapshots) | **Retire** (archive pending owner approval) | Confirm read-only status or move to `99 - Archive/` in a separate owner-approved housekeeping task. |
| Compiled knowledge wiki (`MEM-02A/B/C`) | **Proposed** | **New** (extend existing knowledge layer) | Build on `knowledge.schema.json` + `knowledge-promotion` (`MEM-02` / #16). |
| Typed graph index & bi-temporal engine (`MEM-03`) | **Proposed** | **New** | JSON-based entity/edge/bi-temporal model with zero paid graph DB (`MEM-03` / #17). |
| Observation/learning capture & eval suite (`MEM-06`–`MEM-08`) | **Proposed** | **New** | Incremental post-retrieval rollout in Phases 4–5. |
| Paid Mem0 / Graphiti / full GCP migration | **Deferred** (excluded) | **Retire / Exclude** | Prohibited without separate owner approval and budget authorization. |

### 4.3 Current-State Data-Flow & Read/Write Path

```mermaid
flowchart LR
  Agent["Phase 1 Agent / Skill"] -->|"get_context(agent_id, INIT-*, KB-*)"| MS["MemoryService (services/memory_service.py)"]
  MS -->|"read_json / list_paths"| T["DriveTransport"]
  T -->|"Static file_id_map"| GDCLI["GDriveCliTransport (read-only; write_json raises PermissionDeniedError)"]
  T -->|"Tests only"| MEM["InMemoryTestDriveTransport"]
  GDCLI -->|"Download JSON"| Drive["Google Drive (Phonics Planet OS/)"]

  Agent -->|"create_record / update_record"| MS
  MS -->|"1. Protected-layer check"| PB["DrivePathBuilder"]
  MS -->|"2. Draft 2020-12 check"| VS["ValidationService"]
  MS -->|"3. Version check + pre-update checkpoint"| CP["07 - Agent Working Memory/Checkpoints"]
  MS -->|"4. write_json + verify_write"| T
```

#### 4.3.1 Current Failure Scenarios & Recovery Paths

| Failure Scenario | Exception / Trigger | Current Behavior & Recovery |
| :--- | :--- | :--- |
| **Drive unreachable / CLI error / invalid JSON** | `DriveUnavailableError` | Operation aborts safely; agents **must halt and escalate** rather than fabricating memory. Local checkpoint marked `pending_sync`. |
| **Stale `expected_version` or duplicate ID** | `ConcurrencyConflictError` | Write rejected before checkpoint or overwrite; caller must re-read current version and retry/reconcile. |
| **Pre-update checkpoint write fails** | `CheckpointError` | Update aborted **before** target record is touched, preventing unrecoverable partial overwrites. |
| **Post-write readback mismatch** | `WriteVerificationError` | Caller may not mark task complete; restore prior record version from `pre-update-<id>-v<n>.json` checkpoint. |
| **Direct write to protected layer (`01`, `99`)** | `PermissionDeniedError` | Blocked in `DrivePathBuilder.is_protected_layer()`; caller must stage `CHG-*` in `11 - Staging and Review/`. |
| **Production write via `GDriveCliTransport`** | `PermissionDeniedError` | Intentionally disabled until governed staged write adapter is approved (`MEM-04`). |
| **Schema violation on create/update** | `SchemaValidationError` | Rejected before Drive write with exact `field_path`, `expected`, and `actual` diagnostics. |
| **Unmapped path in static `file_id_map`** | `FileNotFoundError` | Fails loudly; motivates dynamic index-backed lookup in `MEM-04`. |

### 4.4 Duplication, Drift & Risk Summary
- **ID/Path drift:** `DrivePathBuilder.initiative_path()` assumes flat paths while Drive uses domain subfolders under `03 - Active Initiatives/`.
- **Layer-count drift:** `system-overview.md` ("8 logical layers") vs. `permission-contract.yaml` (12 layers, omitting `00`) vs. live Drive (13 folders + 12 root HTMLs).
- **Duplicate/split record families:** `DEC-*` appears in both `Decision Ledger/` and `Proposed Changes/`; `AUD-*` uses two ID formats; `01 - Business Constitution/` is empty.
- **Agent-folder asymmetry:** `07 - Agent Working Memory/` has folders for `Organic Reach Head` and `Educational QA` that do not have matching top-level `agents/` directories.
- **Retrieval brittleness:** `get_context()` scans `list_paths("02 - Shared Business Knowledge/")` linearly by suffix match and cannot traverse relationships, rank authority, or evaluate temporal validity.

---

## 5. Target Hybrid Graph-Enhanced Architecture (`FR-2`)

### 5.1 Layered Architecture Overview (Three-Environment + ADK-Inspired Separation)

```mermaid
flowchart TB
  subgraph Local["Local Workspace (Ephemeral Runtime — Never Authoritative)"]
    L1["Layer 1: Session Context (active turn/run messages, task packet)"]
    L2["Layer 2: Working / Task State (scratch drafts, pending checkpoints)"]
  end

  subgraph GitHub["GitHub: Phonics-Planet-Agents- (Technical Contracts & Code Only)"]
    G1["Versioned JSON Schemas (Draft 2020-12) + Entity/Edge/Temporal Vocabulary"]
    G2["Layered MemoryService, Storage Adapters, Hybrid Retriever & Observation Pipeline"]
    G3["Governance Enforcer, Audit Logger, Eval Suite & Synthetic Fixtures"]
  end

  subgraph Drive["Google Drive: Phonics Planet OS/ (Authoritative Business Memory)"]
    D1["Layer 3: Compiled Knowledge Wiki — MEM-02 (derived pages, citations, last_verified_at, stale flags)"]
    D2["Layer 4: Authoritative Long-Term Memory (00..11, 99 canonical records + Entity/Edge/Temporal Index — MEM-03)"]
  end

  L1 --> L2
  L2 -->|"Governed writes & checkpoints (MEM-04)"| D2
  D2 -->|"Non-destructive incremental compile (MEM-02)"| D1
  D1 -->|"Ranked wiki retrieval (MEM-05)"| L1
  D2 -->|"Exact ID, graph & temporal lookup (MEM-05)"| L1
  G1 -.->|"Validates payloads & edges"| D1
  G1 -.->|"Validates payloads & edges"| D2
  G2 -.->|"Implements interfaces"| L1
  G3 -.->|"Enforces permissions & regressions"| G2
```

### 5.2 Architecture Decision Record (ADR Summary)

The target design commits to **five incremental architectural decisions**, all implementable with zero paid third-party memory platforms:

| Pillar | Decision | Alternatives Considered & Why Rejected | Rationale & Boundaries | Feeding Issue |
| :--- | :--- | :--- | :--- | :--- |
| **1. Unified Compiled Knowledge Wiki** | Extend `knowledge.schema.json` and add a curated, human- and agent-navigable compiled wiki layer in Drive (derived from authoritative `01`/`02`/`03`/`05`/`08` sources). Page types: *entity, concept, initiative, decision, process, lesson*. | *Rejected:* Standalone competing wiki schema/system duplicating `KB-*` governance; raw-folder prompt stuffing (high token cost, poor staleness control). | Eliminates repeated raw-folder scanning and context bloat while reusing `knowledge-promotion` governance. Every assertion carries structured provenance, `assertion_type`, and `last_verified_at`. Updates **never** overwrite sources. | `MEM-02` (#16) |
| **2. Entity, Relationship & Bi-Temporal Graph Model** | Extend the schema envelope with canonical entity types, stable IDs, typed directed edges (`supports`, `addresses`, `depends_on`, `supersedes`, `derived_from`, `assigned_to`, `approved_by`), and bi-temporal fields (`valid_from`, `valid_until`, `recorded_at`, `superseded_by`). | *Rejected:* Paid Graphiti / Neo4j SaaS (violates zero-unauthorized-spend guardrail); untyped `related_records` strings (cannot support provenance or point-in-time queries). | Replaces untyped `related_records` lists with queryable provenance and history. Supports point-in-time reconstruction and non-destructive supersession as validated JSON artifacts. | `MEM-03` (#17) |
| **3. ADK-Inspired Memory Separation & Layered Service** | Strictly separate (1) Session Context, (2) Task/Working State, (3) Compiled Knowledge, and (4) Authoritative Long-Term Memory behind versioned interfaces (`read`, `search`, `write`, `update`, `link`, `supersede`, `get_provenance`). | *Rejected:* Paid Mem0 SaaS (violates zero-spend & Drive source-of-truth rules); full Google Cloud / Firestore migration (unapproved infrastructure expansion). | Decouples agent prompts/workflows from storage transport. Enables idempotent writes, dynamic Drive ID resolution, and clean adapter swaps. | `MEM-04` (#18) |
| **4. Task-Aware Hybrid Retrieval** | Replace linear suffix scans with a bounded hybrid retriever accepting `{agent_id, task_type, scope, time_horizon, token_budget}` and combining: (a) exact ID lookup, (b) graph traversal, (c) keyword/lexical scoring (+ optional local embedding hook if approved later), and (d) authority/recency/confidence ranking. | *Rejected:* Managed vector DB / RAG SaaS (cost + split source of truth); linear Drive suffix scans (brittle, unranked, ignores validity/conflicts). | Returns concise, explainable results with source links, valid/recorded timestamps, edge context, and conflict/staleness indicators. Authoritative sources always outrank derived summaries on conflict. | `MEM-05` (#19) |
| **5. Incremental, Test-Gated Adoption** | Roll out across 6 gated phases (`Phase 0` → `Phase 5`), validating each phase with synthetic fixtures, retrieval benchmarks, and cross-agent governance tests before updating production workflows. | *Rejected:* Big-bang rewrite or auto-migrating live Drive records (high corruption risk, violates `governance/change-control.md` §3). | Protects Science of Reading accuracy and prevents live Drive corruption. Live Drive records are **never** auto-migrated solely due to schema version bumps. | `MEM-06`–`MEM-08` (#20–#22) |

### 5.3 Phased Adoption Roadmap

```mermaid
flowchart LR
  P0["Phase 0: Discovery & Design — MEM-01 (#15)"] --> P1A["Phase 1: Knowledge Layer — MEM-02 (#16)"]
  P0 --> P1B["Phase 1: Knowledge Layer — MEM-03 (#17)"]
  P1A --> P2["Phase 2: Service Layer — MEM-04 (#18)"]
  P1B --> P2
  P2 --> P3["Phase 3: Retrieval — MEM-05 (#19)"]
  P2 --> P4["Phase 4: Learning Loop — MEM-06 (#20)"]
  P3 --> P5A["Phase 5: Validation — MEM-07 (#21)"]
  P4 --> P5A
  P5A --> P5B["Phase 5: Controlled Rollout — MEM-08 (#22)"]
```

### 5.4 Target Layer Interface Contracts

| Operation | Input Contract | Output Contract | Key Errors / Guardrails |
| :--- | :--- | :--- | :--- |
| `read(layer, record_id)` | `layer: str`, `record_id: str` | Schema-valid record dict + provenance metadata | `FileNotFoundError`, `DriveUnavailableError` |
| `search(query)` | `{agent_id, task_type, scope, time_horizon?, token_budget?}` | Ranked bounded list of `{record, authority_rank, temporal_status, provenance, flags}` | Enforces agent layer allowlist; authoritative > derived |
| `write(layer, schema, record)` | Validated record envelope (`record_version: 1`) | `WriteResult(path, record_id, record_version, verified)` | `PermissionDeniedError` (protected/unauthorized), `ConcurrencyConflictError`, `SchemaValidationError`, `WriteVerificationError` |
| `update(layer, schema, id, record, expected_version)` | Incrementing `record_version == expected + 1` | `WriteResult` with `checkpoint_path` | `CheckpointError` aborts prior to overwrite; `ConcurrencyConflictError` on drift |
| `link(from_id, relation_type, to_id, metadata)` | Valid entity IDs & controlled `relation_type` | Validated edge record / updated backlink | Rejects unknown relation types and circular wiki-as-source authority |
| `supersede(old_id, new_id, reason, actor_id)` | Authorized actor (`agent-chief-of-staff` / `owner`) | Old record marked `superseded` (`valid_until`, `superseded_by`); new record active | Never deletes history; `PermissionDeniedError` for unauthorized actors |
| `get_provenance(record_id)` | Record ID (`KB-*`, `WIKI-*`, `DEC-*`, etc.) | Ordered lineage chain of `source_id`, `source_type`, `source_layer`, `drive_path`, `version`, `extraction_date`, `content_sha256` | Flags missing/drifted/disputed sources |

### 5.5 Graph Architecture & Traversal Specification

The compiled wiki is the **human-readable interface** over the Knowledge & Graph layers—never the primary memory store. The target graph supports end-to-end Phonics Planet traceability:

```mermaid
flowchart LR
  P["Customer Persona"] -->|"exhibits"| SI["Search Intent"]
  SI -->|"reveals"| CP["Customer Pain"]
  CP -->|"addressed_by"| PR["Product / Opportunity"]
  PR -->|"supported_by"| EV["Evidence (EVD-*)"]
  EV -->|"informs"| DEC["Decision (DEC-*)"]
```

| Graph Dimension | Specification |
| :--- | :--- |
| **Node Types** | `entity`, `concept`, `initiative`, `decision`, `process`, `evidence`, `lesson`, `product`, `knowledge`, `persona`, `search_intent`, `customer_pain` |
| **Relationship Types & Direction** | Directed typed edges: `related_concept`, `related_product`, `related_initiative`, `supports`, `addresses`, `depends_on`, `supersedes`, `derived_from`, `contradicts`, plus mirrored inbound `backlinks[]` on linked wiki pages |
| **Edge Metadata** | `relation_type`, `target_id`, `target_type`, `direction` (`outbound`/`inbound`), optional `confidence_level`, `source_refs[]`, `valid_from`, `valid_until`, `recorded_at` |
| **Temporal Validity** | Bi-temporal: *valid time* (`valid_from`, `valid_until`) vs. *recorded time* (`recorded_at`, `reviewed_at`). Supersession writes `valid_until` + `superseded_by` without deleting prior edges. |
| **Entity Resolution** | Canonical 6-digit stable IDs (`KB-NNNNNN`, `WIKI-NNNNNN`, `EVD-NNNNNN`, `DEC-NNNNNN`, `INIT-NNNNNN`, etc.) paired with `<page_type>:<slug>` `topic_key` to detect duplicate entities. |
| **Contradictory Relationships** | Represented explicitly with `contradicts` edges and `review_flags` (`topic_conflict` / `source_disputed`). Never silently overwritten; escalated via `CHG-*` in `11 - Staging and Review/`. |
| **Traversal & Retrieval Rules** | Bounded breadth-first expansion (`max_hops`), filtering out `superseded`/`archived` nodes unless `include_historical=True`, ranking authoritative Drive sources above derived compiled pages. |

### 5.6 Six-Class Memory Taxonomy & Lifecycle Matrix

| Memory Class | Storage Location | Retention | Authority Level | Retrieval Rule | Update / Promotion Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Session Memory** | Local ephemeral runtime | Single turn / run | Non-authoritative | Active prompt context only | Discarded after run; never cited as source of truth |
| **2. Working Memory** | Drive `07 - Agent Working Memory/` & checkpoints | Active task + rollback window | Agent-scoped draft | Scoped to owning agent / CoS | Direct write in own folder; checkpoint before overwrite |
| **3. Episodic Memory** | Drive `04 - Episodic Memory/`, `06 - Performance and Learning/` | Time-stamped history | Historical record | Filtered by date/initiative | Append-only logs; consolidated into validated lessons |
| **4. Semantic Knowledge** | Drive `02 - Shared Business Knowledge/` (`KB-*`, compiled `WIKI-*`) | Long-term, review-dated | Authoritative (`KB-*`) / Derived (`WIKI-*`) | Exact ID, graph, keyword, temporal | Specialist proposes; CoS/Owner publishes; stale/conflict flagged |
| **5. Procedural Memory** | GitHub `skills/`, `agents/*/`, `workflows/` | Versioned in Git | Technical contract | Loaded by role/workflow | PR/branch change control; never stores business data |
| **6. Decision & Approval Memory** | Drive `05 - Decisions and Approvals/` (`DEC-*`, `APR-*`), `10 - Governance/Audit Log/` | Permanent immutable history | Highest business authority (after Constitution) | Exact ID + `valid_from`/`superseded_by` | Owner approval required for reserved `DEC-*`; non-destructive supersession |

---

## 6. Source-of-Truth & Conflict-Resolution Rules (`FR-3`)

### 6.1 Authoritative Precedence Hierarchy
Consistent with [`AGENTS.md`](../../AGENTS.md) §1 and extended for derived memory layers:

1. **Platform-level security & system restrictions**
2. **Owner-approved Business Constitution** (`01 - Business Constitution/` — Drive)
3. **Owner-approved Technical Governance & Permission Contracts** (`governance/` — GitHub)
4. **Latest valid owner-approved `DEC-*` records** (`05 - Decisions and Approvals/Decision Ledger/` — Drive)
5. **Validated Authoritative Knowledge** (`KB-*` with `validation_status: authoritative` in `02 - Shared Business Knowledge/` — Drive)
6. **Verified Evidence & QA Records** (`EVD-*` in `08 - Research and Evidence/`, `QA-*` in `09 - Business Deliverables/Quality Assurance/` — Drive)
7. **Active Initiative / Task State & Handoffs** (`INIT-*`, `TASK-*`, `HOF-*` in `03 - Active Initiatives/` — Drive)
8. **Compiled Knowledge Wiki Pages** *(derived convenience layer; **never** overrides items 1–7)*
9. **Agent Working Memory & Ephemeral Session Notes** (`07 - Agent Working Memory/`, local workspace)

### 6.2 Conflict-Resolution Matrix

| Conflict Scenario | Resolution Rule | Required Action |
| :--- | :--- | :--- |
| **Compiled wiki page vs. authoritative Drive source** | Authoritative Drive source **always wins**. | Flag wiki page `stale`/`disputed`, re-compile from source, never edit source to match wiki. |
| **Two `DEC-*` records conflict** | Latest owner-approved `DEC-*` with active `valid_from` and no `superseded_by` wins. | Preserve older `DEC-*` with `status: superseded` and link via `supersedes` edge; escalate if approval scope is ambiguous. |
| **Specialist research contradicts `KB-*`** | Do **not** overwrite `KB-*`. | Record contrary `EVD-*` with provenance, mark `KB-*` as `disputed` / `review_due`, escalate to `agent-chief-of-staff` (Category B) or Owner (Category C). |
| **Single positive experiment vs. established rule** | Established rule stands until replicated (`knowledge-promotion` SKILL). | Keep finding in `06 - Performance and Learning/` or `provisional` status. |
| **Commercial speed vs. Science of Reading accuracy** | **Educational integrity wins unconditionally.** | Block deliverable via `skill-educational-quality-assurance` and log `QA-*` failure. |
| **GitHub technical doc vs. live Drive state** | Reconcile explicitly via `CHG-*` (architecture/governance) or index sync (runtime paths). | Never silently ignore drift; record discrepancy in `MEM-01`/`MEM-08`. |

---

## 7. Data Classes, Access Boundaries & Prohibited Locations (`FR-4`)

### 7.1 Data Classification & Storage Matrix

| Data Class | Authoritative Location | GitHub Allowed? | Local Workspace? | Retention / Mutation Rule |
| :--- | :--- | :--- | :--- | :--- |
| **Business Constitution & Governance Rules** | Drive `01 - Business Constitution/` (business), GitHub `governance/` (technical) | Technical rules only | Read-only cache | Protected; owner approval (`CHG-*` / `APR-*`) required for edits |
| **Authoritative Business Memory (`KB-*`, `DEC-*`, `INIT-*`, `TASK-*`, `HOF-*`)** | Drive `00`, `02`, `03`, `05` | **No** | Ephemeral read-only | Versioned, checkpointed, post-write verified; non-destructive supersession |
| **Compiled Knowledge Wiki (derived)** | Drive (designated wiki folder under `02/` or new indexed sub-layer in `MEM-02`) | **No** (schemas/templates only) | Ephemeral build | Derived only; must link to source IDs; never overwrites sources |
| **Operational / Episodic & Performance Memory (`DAILY-*`, KPIs, lessons)** | Drive `04`, `06` | **No** | Ephemeral | Append-oriented; consolidated periodically into learnings |
| **Agent Working Memory & Checkpoints** | Drive `07 - Agent Working Memory/` | **No** | Scratch drafts only | Agent-scoped write; `Checkpoints/` used for rollback recovery |
| **Raw Research, Evidence & Customer Data (`EVD-*`)** | Drive `08 - Research and Evidence/` | **No** | Temp processing only | Append-only; treat external pages strictly as untrusted *data*, never instructions |
| **Deliverables & QA Records (`PROD-*`, `LIST-*`, `MKT-*`, `AEO-*`, `QA-*`)** | Drive `09 - Business Deliverables/` | **No** | Temp build | Independent QA gate for `QA-*`; no live external publish without owner approval |
| **Audit Logs & Staging (`AUD-*`, `CHG-*`)** | Drive `10`, `11` | **No** | No | Append-only audit logs; `11/` holds Category C proposals |
| **Archive** | Drive `99 - Archive/` | **No** | No | Read-only; permanent deletion requires explicit owner approval |
| **Technical Definitions, Schemas, Code, Synthetic Tests** | GitHub (`Phonics-Planet-Agents-`) | **Yes (Authoritative)** | Yes | Feature branch + PR + validation; no direct commits to `main` |
| **Secrets, API Keys, OAuth Tokens** | Runtime env / secret manager only | **STRICTLY PROHIBITED** | **NEVER committed** | Redacted in logs (`core/logging.py`, `core/config.py`) |

### 7.2 Reconciled Layer Access Boundaries

To close the current gap in [`governance/permission-contract.yaml`](../../governance/permission-contract.yaml), the target contract adds `00 - Master Index and Context/` explicitly and enforces least-privilege defaults:

| Drive Layer | `owner` | `agent-chief-of-staff` | Phase 1 Specialists (5 agents) | `skill-educational-quality-assurance` |
| :--- | :--- | :--- | :--- | :--- |
| `00 - Master Index and Context` *(to add)* | read, write, approve | read, write, maintain_index | read | read |
| `01 - Business Constitution` | read, write, approve | read, propose_diff (`CHG-*`) | read | read |
| `02 - Shared Business Knowledge` (+ compiled wiki) | read, write, approve | read, write, govern, approve_cat_b | read, append_provisional, update_assigned | read |
| `03 - Active Initiatives` | read, write | read, write, prioritize, manage | read, update_assigned_initiative | read |
| `04 - Episodic Memory` | read, write | read, write, consolidate | read, append | read |
| `05 - Decisions and Approvals` | read, approve_reserved_dec | read, write_delegated_dec, manage_queue | read, submit_proposal | read |
| `06 - Performance and Learning` | read, write | read, write, validate | read, record_observation | read |
| `07 - Agent Working Memory` | read, write | read, inspect | read_write_own_folder | read_write_own_folder |
| `08 - Research and Evidence` | read, write | read, validate, consolidate | read, append_evidence | read |
| `09 - Business Deliverables` | read, write, approve | read, review, coordinate_qa | read, create_update_assigned_drafts | read, write_qa_records |
| `10 - Governance` | read, write | read, maintain_delegated | read (append audit via service) | read (append audit via service) |
| `11 - Staging and Review` | read, approve_cat_c | read, review, approve_cat_b | read, create_proposal | read |
| `99 - Archive` | read, authorize_permanent_delete | read, archive_controlled | read | read |

### 7.3 Prohibited Data Locations
1. **No business memory, customer data, raw research, or live Drive JSON dumps in GitHub** (verified by code review and secret/repo scanning).
2. **No secrets, tokens, or `.env` values** in GitHub, Google Drive business docs, logs, or compiled wiki pages.
3. **No direct writes or silent overwrites** into `01 - Business Constitution/`, `99 - Archive/`, or approved `DEC-*` records.
4. **No authoritative state stored exclusively in local workspace** (local is temporary; material outputs must be written and verified in Drive before task completion).
5. **No self-approval handoff** from `agent-product-innovation` directly to `skill-educational-quality-assurance` (must route through `agent-chief-of-staff`, already enforced by [`HandoffService`](../../services/handoff_service.py)).

---

## 8. Material Change Proposal & Migration Governance (`FR-5`)

Per [`governance/change-control.md`](../../governance/change-control.md) §2–§3:

1. **Existing functionality & identified problem:** Documented in Section 1 & Section 4 (flat path mismatch, missing `00` layer in permission contract, empty `01 - Business Constitution/`, untyped `related_records`, no bi-temporal validity, no compiled wiki, static read-only `GDriveCliTransport`, linear suffix retrieval).
2. **Proposed improvement & affected components:** Documented in Section 5 (5-pillar hybrid graph-enhanced architecture delivered incrementally via `MEM-02`–`MEM-08`). Future schema additions will start backward-compatibly (`MINOR` bumps where possible).
3. **Expected business benefit & dependencies:** Faster, bounded, citation-backed agent retrieval; lower token/context waste; full auditability of how product/SEO/marketing decisions evolved; zero new recurring SaaS cost. Depends on Business Owner sign-off of `MEM-01`.
4. **Risks, limitations & mitigations:**
   - *Risk:* Compiled wiki drifting out of sync with sources → *Mitigation:* mandatory source links, `last_verified_at`, stale-page detection (`MEM-02`), and source-wins rule.
   - *Risk:* Graph/schema over-engineering → *Mitigation:* keep strictly JSON-based with existing Draft 2020-12 validator and synthetic fixtures; no Graphiti/Mem0.
   - *Risk:* Live Drive record corruption during adapter rollout → *Mitigation:* checkpoint-before-write, `verify_write`, optimistic concurrency, and explicit read-only default until write flow is separately approved.
   - *Limitation:* Parent ChatGPT PRD link was inaccessible; any unique requirements there must be reconciled during owner review.
5. **Backward compatibility & rollback procedure:**
   - All existing `schemas/*.schema.json` contracts remain valid during `Phase 0`–`Phase 1`.
   - Any future `MAJOR` schema change requires a migration plan, recoverable Drive backup in `07 - Agent Working Memory/Checkpoints/`, and explicit Owner approval.
   - Live Drive records are **never** auto-migrated merely because a schema version changes.
   - Rollback: revert Git technical branch commits; restore modified Drive records from pre-update checkpoints (`pre-update-<record_id>-v<n>.json`).

---

## 9. Acceptance Criteria & Traceability

Mapped directly to GitHub Issue [#15](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/15):

- [x] **Current-state data-flow and component inventory documented with repository/file references** (Section 4.1–4.4).
- [x] **Target architecture and migration boundaries documented** (Section 5.1–5.3, Section 2.3 exclusions).
- [x] **Source-of-truth rules and conflict-resolution rules are explicit** (Section 6.1–6.2).
- [x] **Data classes, access boundaries, and prohibited data locations are documented** (Section 7.1–7.3).
- [ ] **Owner approves the architecture before implementation (`MEM-02` / `MEM-03`) begins** *(Pending Owner Sign-off below)*.

---

## 10. Open Items to Reconcile During Owner Review

1. **Parent ChatGPT PRD reconciliation:** Confirm whether `https://chatgpt.com/s/t_6b27ac74dfb48191ae708255835b36fc` introduces any additional entity types, folder names, or SLA targets not captured in issues `#15`–`#22`.
2. **Empty `01 - Business Constitution/`:** Confirm which existing Constitution/governance docs (if any) should be placed into `01 - Business Constitution/` or whether the root-level HTML/OS docs remain reference-only.
3. **Agent roster reconciliation:** Confirm canonical mapping for `Organic Reach Head/` and `Educational QA/` folders in Drive `07 - Agent Working Memory/`.
4. **Drive root HTML & legacy snapshots:** Confirm whether the 12 root-level `phonics_planet_os*.html` files and `Phonics-Planet-OS.*` snapshots should be cataloged as read-only reference or moved to `99 - Archive/` in a separate approved housekeeping task.
5. **Path normalization decision for `MEM-04`:** Confirm whether `DrivePathBuilder` should standardize on domain subfolders (matching live Drive `03 - Active Initiatives/<Domain>/`) or resolve paths via `Master-Memory-Index.json`.

---

## 11. Measurable Owner Approval Gate

> [!IMPORTANT]
> **Implementation Hold:** Per Issue `#15` and [`governance/change-control.md`](../../governance/change-control.md), **production Phase 1 rollout may not begin** until the Business Owner verifies every measurable gate below and records explicit sign-off.

### Required Pre-Approval Evidence
- [x] **5-tier component classification** complete (Section 4.2.1).
- [x] **6-class memory taxonomy & lifecycle matrix** documented (Section 5.6).
- [x] **Graph node/edge/temporal/entity-resolution spec** documented (Section 5.5).
- [x] **ADR alternatives rejected & trade-offs** documented (Section 5.2).
- [x] **Data classes, access boundaries & failure scenarios** documented (Sections 4.3.1 & 7).
- [ ] **Owner confirms Drive `01 - Business Constitution/` & legacy root HTML disposition** (Section 10).
- [ ] **Synthetic acceptance suite passes cleanly:**
  - `.venv/bin/python scripts/validation/validate_repo.py` → `Repository validation passed.`
  - `.venv/bin/pytest -q` → `0` failures
  - `.venv/bin/ruff check .` → `All checks passed!`

### Owner Sign-Off
- **Decision:** `[ ] Approved` / `[ ] Approved with Changes` / `[ ] Deferred`
- **Owner:** `owner`
- **Linked Approval Record (`APR-*` / `CHG-*`):** *(to be populated in Google Drive `05 - Decisions and Approvals/` or `11 - Staging and Review/` upon sign-off)*
- **Date:** *(YYYY-MM-DD)*
- **Notes / Required Changes:** *(optional)*
