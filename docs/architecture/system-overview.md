# Phonics Planet OS — Architecture Overview

## 1. Three-Environment Separation
1. **Google Drive (`Phonics Planet OS/`)** — Single authoritative persistent business memory across 8 logical layers (`00 - Master Index` through `99 - Archive`).
2. **GitHub (`Phonics-Planet-Agents-`)** — Technical definitions, reusable skills, Draft 2020-12 JSON Schemas, governance contracts, Python validators, and synthetic tests.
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
- **Data Contracts:** [`schemas/`](../../schemas/) (Draft 2020-12) validated by [`scripts/validation/schema_validator.py`](../../scripts/validation/schema_validator.py).
- **Drive Memory Interface:** [`integrations/google_drive/drive_memory.py`](../../integrations/google_drive/drive_memory.py) enforces optimistic concurrency (`record_version`), pre-update checkpoints, post-write verification (`verify_write`), protected-layer blocks, and version-bound/expiry-checked approvals.
- **Governance Enforcer:** [`scripts/governance/enforcer.py`](../../scripts/governance/enforcer.py) enforces default-deny agent allowlists, Level 3 Owner Approval gates, draft-vs-publish scope separation, external prompt-injection detection, and immutable action logging.

## 4. Architecture PRDs & Roadmap
- [`MEM-01 — Memory Architecture Inventory & Target Design`](../prds/MEM-01-memory-architecture-foundation.md) *(Draft — Pending Owner Approval; prerequisite for `MEM-02` through `MEM-08`)*

