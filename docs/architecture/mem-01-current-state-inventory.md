# MEM-01 — Current-State Memory Architecture Inventory & Approval Package

> **Historical record.** Snapshot of 2026-12-20; some components and diagrams have since changed. Not current instructions. See the [system design](./system-overview.md).

- **Status:** Proposed — Pending Owner Approval
- **Date:** 2026-12-20
- **Related issue:** [#15 MEM-01](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/15)
- **Consolidated PRD:** [`docs/prd/memory-architecture-prd-issues-15-17.md`](../prd/memory-architecture-prd-issues-15-17.md)
- **Architecture decision record:** [`adr-0001-memory-architecture.md`](./adr-0001-memory-architecture.md)
- **Decision authority:** Business owner (`owner`) for source-of-truth, storage, schema-breaking, and permission changes.

> [!IMPORTANT]
> This inventory reflects **verified repository files** and a **strictly read-only structural listing** of the top-level `Phonics Planet OS` Google Drive folder performed on 2026-12-20. No file contents, customer data, or credentials were copied into GitHub, and no Drive records were modified. Nested file counts and corpus content quality remain open owner/technical-lead validation items.

**Status legend:** `Active` / `Implemented` = verified in this Git repository via code and tests. `Pending Owner Validation` / `Gap` = live Google Drive state or owner-reserved decision not yet confirmed (see open items in Section 2).

---

## 1. Current-State Component Register

| Component | Path / System | Purpose | Owner | Inputs | Outputs | Read/Write Behavior | Schema / Contract | Permissions | Dependencies | Test Coverage | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Base record envelope | `schemas/_base.schema.json` | Common metadata envelope, IDs, versions, statuses | Technical Lead | Record payloads | JSON Schema `$defs` | Read-only contract | Draft 2020-12 | GitHub repo | None | `tests/contract/test_schemas.py` | Active |
| Business record schemas (10) | `schemas/*.schema.json` | Contracts for handoff, approval, change-proposal, decision, evidence, initiative, knowledge, memory-update, quality-review, task | Technical Lead | Record dicts | Validation pass/fail | Read-only contract | Draft 2020-12 | GitHub repo | `_base.schema.json` | `tests/contract/test_schemas.py` | Active |
| Validation service | `services/validation_service.py` | Centralized Draft 2020-12 validation and initiative lifecycle transition enforcement | Technical Lead | Record dict, schema name | `ValidationResult` / `SchemaValidationError` | Read-only | `schemas/*.schema.json` | All services | `jsonschema`, `referencing`, `core.exceptions` | `tests/contract/test_schemas.py` | Active |
| Memory service | `services/memory_service.py` | Governed Drive memory client (scoped read, create, optimistic-locked update, checkpoint, post-write verify, approval check) | Technical Lead / CoS | Layer, schema name, record payload, expected version | Record dict / `WriteResult` | Read + governed write (blocks protected layers) | `schemas/*.schema.json` | Layer-based (`DrivePathBuilder.PROTECTED_LAYERS`) | `DriveTransport`, `ValidationService`, `ApprovalService` | `tests/integration/test_memory_service.py` | Active |
| Drive transport layer | `integrations/google_drive/transport.py` | Storage abstraction (`DriveTransport` protocol, `InMemoryTestDriveTransport`, `GDriveCliTransport`) | Technical Lead | Drive path, JSON payload | JSON dict / path list | `InMemoryTestDriveTransport`: RW; `GDriveCliTransport`: read-only | JSON files | CLI OAuth; direct CLI writes disabled | `gdrive` CLI (prod) | `tests/integration/test_memory_service.py` | Active |
| Governance service | `services/governance_service.py` | Default-deny action allowlist, Level 3 approval verification, working-memory isolation, immutable audit log | Technical Lead / CoS | `agent_id`, `action`, `resource`, `approval_record` | `AuditEvent` / `GovernanceViolationError` | Read policy + append-only in-memory audit log | `governance/permission-contract.yaml` | Default-deny | `PyYAML`, `ApprovalService` | `tests/security/test_governance_security.py` | Active |
| Approval service | `services/approval_service.py` | Version-bound, scope-checked, expiry-checked approval verification | Technical Lead / Owner | `APR-*` record, scope, target ID/version | Verified approval dict | Read-only | `schemas/approval.schema.json` | Level 3 requires `owner` | `ValidationService` | `tests/integration/test_memory_service.py`, `tests/security/test_governance_security.py` | Active |
| Content safety | `services/content_safety.py` | Untrusted external content prompt-injection detection | Technical Lead | External text payload | Safety report / error | Read-only | Internal regex rules | All research ingestion | None | `tests/security/test_governance_security.py` | Active |
| Handoff service | `services/handoff_service.py` | Structured inter-agent handoff (`HOF-*`) creation and validation | CoS | Handoff metadata | Validated handoff dict | Pure / schema-validated | `schemas/agent-handoff.schema.json` | Agent handoff policy | `ValidationService` | `tests/unit/test_agent_registry_and_workflows.py` | Active |
| Agent & workflow core | `core/agent_registry.py`, `core/workflow_engine.py` | Parse agent definitions and validate workflow DAG/gates | Technical Lead | `agents/*`, `workflows/*.yaml` | Registry & validated workflow | Read-only | YAML + Markdown frontmatter | GitHub repo | `PyYAML` | `tests/unit/test_agent_registry_and_workflows.py` | Active |
| Repo validator | `scripts/validation/validate_repo.py` | Validates YAML, JSON Schemas, `$ref` resolution, agents, workflow, secret leak scan | Technical Lead | Repo tree | Exit code + error list | Read-only | All repo contracts | CI / local dev | `AgentRegistry`, `WorkflowEngine`, `ValidationService` | Manual / CI | Active |
| Knowledge wiki service (MEM-02) | `services/knowledge_wiki_service.py` | Idempotent compiler, claim-level provenance checks, stale/conflict queues, integrity audits, permission-filtered wiki retrieval | Technical Lead / CoS | Source records, `schemas/memory-taxonomy.yaml` | `KnowledgePage` records, `CompilationRunReport` | Read source (never mutates), write derived wiki & proposals | `knowledge-page`, `provenance` | Inherits most restrictive source classification | `DriveTransport`, `ValidationService`, `GovernanceService` | `tests/unit/test_knowledge_wiki_service.py` | Implemented (awaiting rollout approval) |
| Graph & temporal memory service (MEM-03) | `services/graph_memory_service.py` | Canonical entities, typed relationships, bitemporal history, 6-stage resolution, merge/supersession, conflicts, permission-filtered traversal | Technical Lead / CoS | Entities, edges, queries, merge proposals | Versioned graph records, bounded neighborhoods | Read + append-only versioned derived writes | `entity`, `relationship`, `merge-proposal`, `memory-taxonomy.yaml` | Per-node/per-edge auth with non-disclosure | `DriveTransport`, `ValidationService`, `GovernanceService` | `tests/unit/test_graph_memory_service.py` | Implemented (awaiting rollout approval) |

---

## 2. Google Drive Source Inventory (Read-Only Structural Snapshot)

Snapshot captured read-only on `2026-12-20` from root folder `Phonics Planet OS` (folder ID: `1ZnxiZHNPxLm0h5yYoW6aIjY3y02U56OV`).

| Layer / Folder | Direct Folders | Direct Files | Expected Record Types / IDs | Owner | Access Class | Validation Status | Review Cadence |
|---|---:|---:|---|---|---|---|---|
| `00 - Master Index and Context` | 0 | 2 | Master Memory Index (`Master-Memory-Index.json`), context manifest | `agent-chief-of-staff` | Internal / Core | Direct count verified; contents unverified in this audit | Weekly |
| `01 - Business Constitution` | 0 | 0 | Constitution docs, `CONST-*` | `owner` | Restricted / Protected | **Gap: 0 direct items found** — requires Owner validation | Quarterly / Owner change |
| `02 - Shared Business Knowledge` | 8 | 0 | `KB-*`, compiled wiki pages (`PAGE-*`), derived graph (`ENT-*`, `REL-*`) | `agent-chief-of-staff` | Internal | Direct folder count verified; nested record counts pending | Monthly / `next_review_date` |
| `03 - Active Initiatives` | 4 | 0 | `INIT-*`, `TASK-*` | `agent-chief-of-staff` | Internal | Direct folder count verified; nested record counts pending | Weekly |
| `04 - Episodic Memory` | 3 | 0 | Session logs, `HOF-*` history | `agent-chief-of-staff` | Internal | Direct folder count verified; nested record counts pending | Monthly |
| `05 - Decisions and Approvals` | 4 | 0 | `DEC-*`, `APR-*` | `owner` / CoS | Restricted (`APR-*` owner-bound) | Direct folder count verified; nested record counts pending | Weekly / per decision |
| `06 - Performance and Learning` | 5 | 0 | Observations, retrospectives, benchmarks | `agent-chief-of-staff` | Internal | Direct folder count verified; nested record counts pending | Monthly |
| `07 - Agent Working Memory` | 9 | 0 | Checkpoints, agent scratchpads, compilation run logs | Owning agent | Agent-isolated | Direct folder count verified; nested record counts pending | Continuous / cleanup policy TBD |
| `08 - Research and Evidence` | 3 | 0 | Raw research, `EVD-*` | Specialists / CoS | Internal (may contain untrusted external excerpts) | Direct folder count verified; nested record counts pending | Per initiative |
| `09 - Business Deliverables` | 4 | 0 | Product drafts, `QA-*` reports | Specialists / CoS | Internal | Direct folder count verified; nested record counts pending | Per deliverable |
| `10 - Governance` | 1 | 0 | Governance docs & policies | `owner` / CoS | Restricted | Direct folder count verified; nested record counts pending | Quarterly |
| `11 - Staging and Review` | 3 | 0 | `CHG-*`, wiki/merge proposals | CoS / `owner` | Restricted / Review | Direct folder count verified; nested record counts pending | Twice weekly |
| `99 - Archive` | 1 | 1 | Archived / superseded records | `owner` (delete) / CoS (archive) | Restricted / Protected | Direct count verified; contents unverified | Annual |

> **Open Validation Items (Drive):**
> - Root folder also contains 12 standalone HTML documentation/prototype files (`phonics_planet_os*.html`). Owner to confirm whether these should remain at root or move into documentation/archive.
> - `01 - Business Constitution` has 0 direct items. Confirm canonical location of owner-approved Constitution rules.
> - Full recursive record counts, orphan-reference checks, and schema-compliance scans against live Drive JSON files require a separate owner-approved read-only audit script run.
> - `docs/architecture/system-overview.md` previously referenced "8 logical layers"; updated to reflect the actual 13 folders (`00`–`11` + `99`).

---

## 3. Memory Data-Flow Diagrams

### 3.1 Retrieval Flow
```mermaid
flowchart LR
    A[Agent] --> B[MemoryService.get_context]
    B --> C[Load Master Index]
    B --> D{Requested scope}
    D -->|initiative_id| E[Read 03 - Active Initiatives]
    D -->|knowledge_ids| F[Read 02 - Shared Business Knowledge]
    D -->|entity_ids / depth| G[GraphMemoryService.get_relationships]
    D -->|page_id / query| H[KnowledgeWikiService.search_knowledge]
    G --> I[Per-hop permission filter]
    H --> I
    I --> J[Minimal, cited, provenance-tagged context]
    J --> A
```

### 3.2 Write Flow
```mermaid
flowchart LR
    A[Caller] --> B[MemoryService.create_record / update_record]
    B --> C{Protected layer?}
    C -->|Yes| X[Deny: PermissionDeniedError]
    C -->|No| D[Validate Draft 2020-12 Schema]
    D --> E{Update?}
    E -->|Yes| F[Check expected_version == current]
    F --> G[Save pre-update checkpoint]
    G --> H[Write JSON to DriveTransport]
    E -->|No| H
    H --> I[Post-write readback verify_write]
    I --> J[Return WriteResult]
```

### 3.3 Handoff Flow
```mermaid
flowchart LR
    A[Source Agent] --> B[HandoffService]
    B --> C[Validate HOF-* schema & open gaps]
    C --> D[Persist HOF-* via MemoryService]
    D --> E[Target Agent retrieves HOF-* + scoped context]
```

### 3.4 Compilation Flow (MEM-02)
```mermaid
flowchart LR
    A[Approved Source Layers] --> B[KnowledgeWikiService.compile_sources]
    B --> C[Check agent read permission & schema]
    C --> D[Compute canonical SHA-256 fingerprint]
    D --> E{Unchanged?}
    E -->|Yes| F[No-op / record run metric]
    E -->|No| G[Validate claim-level provenance]
    G --> H{Conflict or material change?}
    H -->|Yes| I[Stage proposal & mark conflict/stale]
    H -->|No| J[Write new derived PAGE-* version]
    I --> K[Persist compilation run metadata]
    J --> K
```

### 3.5 Approval Flow
```mermaid
flowchart LR
    A[Agent / CoS] --> B[Submit CHG-* / APR-* proposal to 11 - Staging]
    B --> C[Owner or CoS review per authority tier]
    C --> D[Approved APR-* bound to target ID + version + expiry]
    D --> E[ApprovalService.verify_approval]
    E --> F[Execute governed action + AuditEvent]
```

### 3.6 Archival Flow
```mermaid
flowchart LR
    A[Superseded / Expired Record] --> B[Create supersedes edge / close valid_to & recorded_to]
    B --> C[Mark status = superseded / archived]
    C --> D[Optional CoS controlled move to 99 - Archive]
    D --> E[Retain history; permanent delete requires Owner approval]
```

---

## 4. Agent Access Matrix

| Layer / Operation | `agent-chief-of-staff` | Phase 1 Specialists | `skill-educational-quality-assurance` | `owner` |
|---|---|---|---|---|
| `01 - Business Constitution` | Read, propose diff | Read | Read | Read, write, approve |
| `02 - Shared Business Knowledge` | Read, write, govern, approve Cat B | Read, append provisional, update assigned area | Read | Full |
| `03 - Active Initiatives` | Read, write, prioritize, manage | Read, update assigned initiative | Read | Full |
| `04 - Episodic Memory` | Read, write, consolidate | Read, append | Read | Full |
| `05 - Decisions and Approvals` | Read, write delegated `DEC-*`, manage queue | Read, submit proposal | Read | Approve reserved `DEC-*` / `APR-*` |
| `06 - Performance and Learning` | Read, write, validate | Read, record observation | Read | Full |
| `07 - Agent Working Memory` | Read, inspect | Read/write own folder only | Read | Full |
| `08 - Research and Evidence` | Read, validate, consolidate | Read, append evidence | Read | Full |
| `09 - Business Deliverables` | Read, review, coordinate QA | Read, create/update assigned drafts | Read, create QA report | Full |
| `10 - Governance` | Read, maintain delegated | Read | Read | Full |
| `11 - Staging and Review` | Read, review, approve Cat B | Read, create proposal | Read | Approve Cat C |
| `99 - Archive` | Read, archive controlled | Read | Read | Authorize permanent delete |
| Derived Wiki (`MEM-02`) | Read, compile, review | Read permitted pages; no direct source edits | Read permitted pages | Full |
| Derived Graph (`MEM-03`) | Read, curate, review merges | Read permitted nodes/edges; propose candidates | Read permitted nodes/edges | Full |

---

## 5. Source-of-Truth Precedence & Prohibited Locations

1. **Owner-approved Business Constitution & approved `DEC-*` records** (within stated scope).
2. **Approved authoritative business records & validated `EVD-*` evidence** in designated Drive layers.
3. **Validated shared knowledge pages (`PAGE-*`) and validated graph facts (`ENT-*`, `REL-*`)** compiled from sources.
4. **Provisional findings, working notes, inferred claims, and model-generated hypotheses.**

**Non-negotiable rules:**
- A derived page or graph edge never outranks its authoritative source.
- Conflicting authoritative sources are recorded as `disputed` and escalated; no silent resolution.
- Prohibited in GitHub: customer PII, credentials, tokens, live business memory, restricted source excerpts.
- Prohibited without owner approval: direct edits to `01 - Business Constitution` or `99 - Archive`, permanent deletions, spending, live publishing, git remote pushes.

---

## 6. Risk & Gap Register

| Risk ID | Category | Description | Likelihood | Impact | Mitigation | Status |
|---|---|---|---|---|---|---|
| `RSK-01` | Corpus | `01 - Business Constitution` appears empty at top level | High | High | Owner to verify canonical Constitution location before live compilation | Open |
| `RSK-02` | Schema drift | Existing `system-overview.md` cited 8 layers vs 13 actual folders | High | Low | Updated `system-overview.md` in this branch | Mitigated |
| `RSK-03` | Orphan refs | Live Drive JSON records not yet audited for dangling `related_records` / `evidence_refs` | Medium | Medium | Run approved read-only audit script in Stage 3; wiki & graph services detect orphans/dangling edges | Open |
| `RSK-04` | Provenance | Compiled summaries mistaken for source truth | Medium | High | Claim-level provenance schema, derivation labels, non-promotion of inferred claims | Mitigated in code |
| `RSK-05` | Leakage | Graph traversal exposes restricted node names/counts/existence | Medium | High | Per-hop node & edge authorization with strict non-disclosure filtering and tests | Mitigated in code |
| `RSK-06` | Entity merge | Fuzzy matching silently merges distinct concepts/products | Low | High | 6-stage resolution; candidate-only scoring; approved `MRG-*` proposal required | Mitigated in code |
| `RSK-07` | Temporal loss | Updates overwrite historical facts | Medium | High | Bitemporal `[from, to)` append-only versioning for entities & edges | Mitigated in code |
| `RSK-08` | Duplication | Repeated compilation creates duplicate pages | Low | Medium | Deterministic IDs + canonical SHA-256 fingerprints + idempotency tests | Mitigated in code |

---

## 7. Migration Boundary & Owner Approval Gate

- **In scope for this branch (code & synthetic verification only):** MEM-01 docs/ADR, MEM-02/03 schemas & controlled vocabularies, `KnowledgeWikiService`, `GraphMemoryService`, backward-compatible `MemoryService` extensions, synthetic tests.
- **Out of scope until explicit Owner approval:** Live Drive corpus writes, migration of existing `KB-*` records, deployment to production, paid databases/services, `git push` or merge to `main`.

### Owner Approval Checklist
- [ ] Confirm Drive storage layout for compiled wiki (`02 - Shared Business Knowledge/Compiled Wiki/`) and derived graph (`02 - Shared Business Knowledge/Knowledge Graph/`).
- [ ] Confirm canonical location of `01 - Business Constitution` content.
- [ ] Approve ADR-0001 (versioned JSON + typed indexes in Google Drive; no paid graph DB).
- [ ] Approve initial entity, relationship, and wiki page taxonomy (`schemas/memory-taxonomy.yaml`).
- [ ] Approve retention/archive policy for superseded fact versions and compilation run logs.
- [ ] Approve production rollout after synthetic tests and live read-only corpus audit pass.
