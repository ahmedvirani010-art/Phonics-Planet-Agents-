# Phonics Planet OS — Architecture Overview

## 1. Three-Environment Separation
1. **Google Drive (`Phonics Planet OS/`)** — Single authoritative persistent business memory (`00 - Master Index and Context/` through `99 - Archive/`).
2. **GitHub (`Phonics-Planet-Agents-`)** — Technical definitions, reusable skills, Draft 2020-12 JSON Schemas, governance contracts, Python validators, and synthetic tests.
3. **Local Workspace** — Temporary execution, processing, and draft preparation.

## 2. Phase 1 Progressive-Disclosure Org Chart
See [`CONTEXT_INDEX.md`](../../CONTEXT_INDEX.md) for the full routing table.

- **Orchestrator:** `agent-chief-of-staff` (reports to Owner) owns intake/triage, weighted `INIT-*` prioritization (35% commercial, 30% pain severity, 20% low owner-time, 15% low effort; unknown = 0), delegation, QA oversight, Master Memory Index governance, and consolidated Owner Approval Queue.
- **Direct Reports (Phase 1 Active):**
  1. `agent-customer-intelligence`
  2. `agent-product-innovation`
  3. `agent-educational-qa` (promoted independent Science of Reading gate — Stage 5)
  4. `agent-organic-reach-head` (coordinates & reviews Stages 6 & 7 before CoS & Owner Gate 3)
     - `agent-seo-marketplace` (Etsy only; TpT deferred to Phase 2)
     - `agent-aeo-brand-authority` (always run on Phase 1 products)
- **Deferred (Phase 2):**
  - `agent-faceless-marketing` (reports directly to CoS when activated; Stage 8 skipped in Phase 1).

## 3. Runtime Enforcement & Memory Controls
- **Data Contracts:** [`schemas/`](../../schemas/) (Draft 2020-12) validated by [`scripts/validation/schema_validator.py`](../../scripts/validation/schema_validator.py).
- **Drive Memory Interface:** [`integrations/google_drive/drive_memory.py`](../../integrations/google_drive/drive_memory.py) enforces optimistic concurrency (`record_version`), pre-update checkpoints, post-write verification (`verify_write`), protected-layer blocks, and version-bound/expiry-checked approvals.
- **Governance Enforcer:** [`scripts/governance/enforcer.py`](../../scripts/governance/enforcer.py) enforces default-deny agent allowlists, Level 3 Owner Approval gates, draft-vs-publish scope separation, external prompt-injection detection, and immutable action logging.
