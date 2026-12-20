# Phonics Planet — Tier 1 Context Index (`CONTEXT_INDEX.md`)

Load **only** the specific file, skill, or Google Drive record needed for the active task. Do not bulk-read `agents/` or `skills/`.

---

## 1. Phase 1 Strategy Snapshot
- **Sales Channel:** Etsy only (TpT deferred to Phase 2).
- **Discovery Channels:** Etsy SEO + AEO only (Pinterest, social reels, and email deferred to Phase 2).
- **Target Buyers:** Homeschool parents, classroom teachers, and reading tutors (equal priority).
- **Non-Negotiable Guardrails:** Science of Reading (SoR) integrity first; strictly faceless (zero live-action humans or children's imagery); no spend/ads/live Etsy edits without owner approval; zero fabricated facts, citations, search volumes, or demand data.

---

## 2. Agent Roster & Org Chart

| Agent ID | Reports To | Phase / Status | Primary Responsibility | Entry File |
| :--- | :--- | :--- | :--- | :--- |
| `agent-chief-of-staff` | Owner | Phase 1 / Active | Orchestration, `INIT-*` prioritization (35/30/20/15), QA oversight, Owner Approval Queue | [`agents/chief-of-staff/IDENTITY.md`](./agents/chief-of-staff/IDENTITY.md) |
| `agent-customer-intelligence` | CoS | Phase 1 / Active | Personas (`PER-*`), pain points (`PAIN-*`), verbatim buyer language, contrary evidence | [`agents/customer-intelligence/IDENTITY.md`](./agents/customer-intelligence/IDENTITY.md) |
| `agent-product-innovation` | CoS | Phase 1 / Active | Opportunity scoring, SoR-aligned product specs, pricing corridors, VA/Canva briefs | [`agents/product-innovation/IDENTITY.md`](./agents/product-innovation/IDENTITY.md) |
| `agent-educational-qa` | CoS | Phase 1 / Active | Independent Stage 5 SoR quality gate (`QA-*`); never self-approved | [`agents/educational-qa/IDENTITY.md`](./agents/educational-qa/IDENTITY.md) |
| `agent-organic-reach-head` | CoS | Phase 1 / Active | Coordinates & reviews Stage 6 (Etsy SEO) + Stage 7 (AEO) before CoS & Gate 3 | [`agents/organic-reach-head/IDENTITY.md`](./agents/organic-reach-head/IDENTITY.md) |
| `agent-seo-marketplace` | Organic Reach Head | Phase 1 / Active (Etsy only) | Etsy keyword ledgers, Seller Audit PDFs, draft listings, mockup/video briefs | [`agents/seo-marketplace/IDENTITY.md`](./agents/seo-marketplace/IDENTITY.md) |
| `agent-aeo-brand-authority` | Organic Reach Head | Phase 1 / Active | AI answer-engine question maps, buyer FAQs, schema/JSON-LD specs, SoR Q&A | [`agents/aeo-brand-authority/IDENTITY.md`](./agents/aeo-brand-authority/IDENTITY.md) |
| `agent-faceless-marketing` | CoS | Phase 2 / Deferred | Pinterest, reels, email (inactive in Phase 1) | [`agents/faceless-marketing/IDENTITY.md`](./agents/faceless-marketing/IDENTITY.md) |

---

## 3. Unified Skill Map

### Antigravity Runtime Execution Skills
- **Router:** `phonics-orchestrator`
- **Market Research:** `etsy-market-research` (strictly read-only Etsy API v3)
- **Opportunity Analysis:** `etsy-phonics-product-profitability-analyzer`
- **Product Creation:** `phonics-planet-product-creator`
- **Mockups & Listing Video:** `phonics-planet-remotion`
- **Etsy Listing & Audit PDF:** `etsy-phonics-listing-optimizer`

### Repository Shared Governance Skills (`skills/shared/`)
- [`initiative-prioritization`](./skills/shared/initiative-prioritization/SKILL.md) — Weighted 35/30/20/15 ranking (unknown = 0)
- [`memory-retrieval`](./skills/shared/memory-retrieval/SKILL.md) / [`memory-handoff`](./skills/shared/memory-handoff/SKILL.md)
- [`evidence-validation`](./skills/shared/evidence-validation/SKILL.md) / [`knowledge-promotion`](./skills/shared/knowledge-promotion/SKILL.md)
- [`decision-proposal`](./skills/shared/decision-proposal/SKILL.md) / [`approval-verification`](./skills/shared/approval-verification/SKILL.md)
- [`deliverable-quality-assurance`](./skills/shared/deliverable-quality-assurance/SKILL.md) / [`task-delegation`](./skills/shared/task-delegation/SKILL.md)

---

## 4. Governance, Schemas & Pipeline
- **Pipeline:** [`workflows/end-to-end-product-pipeline.yaml`](./workflows/end-to-end-product-pipeline.yaml)
- **Authority & Cadence:** [`governance/approval-workflow.yaml`](./governance/approval-workflow.yaml) (Daily 2–3m, Midweek 10–15m, Weekly 20–30m, Monthly 30–60m)
- **Permissions:** [`governance/permission-contract.yaml`](./governance/permission-contract.yaml)
- **Guardrails:** [`governance/technical-guardrails.md`](./governance/technical-guardrails.md)
- **Schemas (Draft 2020-12):** [`schemas/`](./schemas/)
- **Validation:** `python3 scripts/validation/validate_repo.py` and `pytest -q`

---

## 5. Google Drive Memory Pointers (`Phonics Planet OS/`)
- `00 - Master Index and Context/` — Fetch **first** before significant tasks.
- `01 - Business Constitution/` — Read-only owner-approved rules (protected).
- `02 - Shared Business Knowledge/` — Validated `KB-*` records.
- `03 - Active Initiatives/` — Active `INIT-*` backlog.
- `05 - Decisions and Approvals/` — `DEC-*` and `APR-*` ledger.
- `07 - Agent Working Memory/` — Agent-specific scratchpads.
- `08 - Research and Evidence/` — Traceable `EVD-*`, `PER-*`, `PAIN-*` records.
- `09 - Business Deliverables/` — Staged drafts and `QA-*` reports.
- `99 - Archive/` — Read-only historical archive (protected).
