# Phonics Planet OS — Architecture Overview

## 1. Three-Environment Separation
1. **Google Drive (`Phonics Planet OS/`)** — Single authoritative persistent business memory across 13 top-level layer folders (`00 - Master Index and Context` through `11 - Staging and Review`, plus `99 - Archive`).
2. **GitHub (`Phonics-Planet-Agents-`)** — Technical definitions, reusable skills, Draft 2020-12 JSON Schemas, controlled vocabularies, governance contracts, Python services/validators, ADRs, and synthetic tests.
3. **Local Workspace** — Temporary execution, processing, and draft preparation.

## 2. Orchestrator + Phase 1 Sub-Agent Architecture
- **Orchestrator:** `agent-chief-of-staff` owns intake/triage, `INIT-*` prioritization, delegation, deliverable QA, Master Memory Index governance, and async Owner Approval Queue consolidation.
- **5 Phase 1 Specialists:**
  1. `agent-customer-intelligence`
  2. `agent-product-innovation`
  3. `agent-seo-marketplace`
  4. `agent-aeo-brand-authority`
  5. `agent-faceless-marketing`
- **Independent On-Demand Gate:** `skill-educational-quality-assurance` (commissioned by CoS; never self-approved by authoring agents).

## 3. Runtime Enforcement & Memory Controls
- **Data Contracts & Taxonomy:** [`schemas/`](../../schemas/) (Draft 2020-12) and [`schemas/memory-taxonomy.yaml`](../../schemas/memory-taxonomy.yaml) validated by [`services/validation_service.py`](../../services/validation_service.py) and [`scripts/validation/validate_repo.py`](../../scripts/validation/validate_repo.py).
- **Drive Memory Interface:** [`services/memory_service.py`](../../services/memory_service.py) and [`integrations/google_drive/transport.py`](../../integrations/google_drive/transport.py) enforce optimistic concurrency (`record_version`), pre-update checkpoints, post-write verification (`verify_write`), protected-layer blocks, and version-bound/expiry-checked approvals.
- **Compiled Knowledge Wiki (MEM-02):** [`services/knowledge_wiki_service.py`](../../services/knowledge_wiki_service.py) provides idempotent compilation, claim-level provenance validation, source-change fingerprinting, stale/conflict handling, integrity audits, and permission-filtered retrieval.
- **Entity, Relationship & Temporal Graph (MEM-03):** [`services/graph_memory_service.py`](../../services/graph_memory_service.py) provides canonical entities, controlled typed edges, bitemporal history, 6-stage entity resolution, merge proposals, supersession, and per-hop permission-filtered traversal.
- **Agent Integrity (SYS-03):** [`core/agent_registry.py`](../../core/agent_registry.py) rejects definitions that break [`governance/agent-registry-policy.yaml`](../../governance/agent-registry-policy.yaml). See [`sys-03-agent-integrity.md`](./sys-03-agent-integrity.md).
- **Reference Integrity (SYS-04):** skills, pipeline contracts and schema versions are checked. See [`sys-04-reference-integrity.md`](./sys-04-reference-integrity.md) and [`governance/integrity-exceptions.yaml`](../../governance/integrity-exceptions.yaml).
- **Governance Enforcer:** [`services/governance_service.py`](../../services/governance_service.py) enforces default-deny agent allowlists, Level 3 Owner Approval gates, draft-vs-publish scope separation, external prompt-injection detection, and immutable action logging.
- **Architecture Inventory & ADR:** [`mem-01-current-state-inventory.md`](./mem-01-current-state-inventory.md) and [`adr-0001-memory-architecture.md`](./adr-0001-memory-architecture.md).
