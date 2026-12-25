# Controlled Business Pilot Plan — CVC Blending Transition Pack (Ages 4–6)

> Written for the earlier pipeline and agents, now deprecated. Kept as a record. A new pilot needs a new plan.

## 1. Pilot Objective & Guardrails

Execute one end-to-end business assignment across `agent-chief-of-staff`, all five specialist agents, and `skill-educational-quality-assurance` to validate operational coordination, Google Drive memory persistence, and Level 3 Owner Approval gating on a real Phonics Planet opportunity—with **zero live publishing, zero live listing edits, and zero paid spend**.

- **Initiative ID:** `INIT-000001` (allocated via `Central-ID-Register.json`)
- **Primary Anchor Dataset:** `PP-Consolidated-Stage2.json` (`KB-STAGE2-JSON`, `02 - Shared Business Knowledge/Customer Intelligence/`)
- **Workflow Spec:** [`workflows/end-to-end-product-pipeline.yaml`](../../workflows/end-to-end-product-pipeline.yaml)
- **Execution Harness:** [`scripts/workflow/runner.py`](../../scripts/workflow/runner.py)

---

## 2. Stage-by-Stage Execution & Deliverable Mapping

| Pipeline Stage | Responsible Agent / Skill | Inputs (Scoped Context) | Expected Deliverable (All 9 Pilot Outputs) | Verification & Gate |
| :--- | :--- | :--- | :--- | :--- |
| **Intake & Delegation** | `agent-chief-of-staff` | `Master-Memory-Index.json`, `Central-ID-Register.json` | `INIT-000001` + `TASK-000001..000007` | Schema + `DriveMemoryClient` write-verify |
| **Stage 1: Customer Research** | `agent-customer-intelligence` | `PP-Consolidated-Stage2.json` (`KB-STAGE2-JSON`) | **1. Evidence-backed customer pain assessment** (`EVD-*`, `HOF-000001`) | Content-hash dedup + source/limitation check |
| **Stage 2–3: Opportunity & Commercial Validation** | `agent-product-innovation` + `agent-chief-of-staff` | `HOF-000001`, `PAIN-*` | **2. Commercial product opportunity evaluation** (`OPP-000001`, `DEC-000001` proposal) | Conservative scoring + CoS justification check |
| **Stage 4: Product Specification** | `agent-product-innovation` | `OPP-000001`, `DEC-000001` | **3. VA-ready product specification** (`PROD-000001`, `HOF-000002`) | Spec completeness + SoR CVC scope check |
| **Stage 5: Independent Educational QA** | `skill-educational-quality-assurance` (commissioned by CoS) | `PROD-000001` (exact version & content hash) | **4. Independent Educational QA report** (`QA-000001`) | Mandatory `pass` verdict bound to `PROD-000001` version & hash |
| **Stage 6: Marketplace Listing & SEO** | `agent-seo-marketplace` | `PROD-000001`, `QA-000001` | **5. Marketplace listing recommendations** (draft listing, tags, audit, mockup brief, `HOF-000003`) | No live edits; declares any `introduced_educational_claims` |
| **Stage 7: AEO & Brand Authority** | `agent-aeo-brand-authority` | `PROD-000001`, `QA-000001` | **6. AEO and brand authority recommendations** (`AEO-000001`, `HOF-000004`) | No external publishing; declares any `introduced_educational_claims` |
| **Stage 8: Faceless Marketing Prep** | `agent-faceless-marketing` | `HOF-000003`, `HOF-000004` (conditional AEO handoff) | **7. Faceless marketing campaign draft** (`MKT-000001`, Pinterest/Reel scripts, `HOF-000005`) | Faceless only; zero child likeness; zero spend |
| **Stage 8b: GTM Educational Claim QA** | `skill-educational-quality-assurance` | SEO, AEO, Marketing deliverables | `QA-000002` (`review_type: gtm_claim_qa`) | Blocks Stage 9 if any unverified educational claim is introduced |
| **Stage 9: Executive Decision Packet** | `agent-chief-of-staff` | All upstream `HOF-*`, `QA-*`, `DEC-*` | **8. Consolidated executive decision packet** + pending `APR-000001` in `Owner Approval Queue` | Owner-only Level 3 gate (`draft_approval` / `production_investment_approval` / `publishing_approval` separated) |
| **Memory Persistence** | `DriveMemoryClient` (`GDriveCliTransport`) | Governed writes (when owner-authorized) | **9. Verified Google Drive memory updates** (`AUD-*`, `MEM-*`, updated `Central-ID-Register.json`) | Full SHA-256 content-hash verification & checkpointing |

---

## 3. Pilot Exit Criteria

1. All 9 deliverables produced and schema-validated with zero fabricated demand/volume metrics.
2. Both `QA-000001` (product spec) and `QA-000002` (GTM claims) record `verdict: pass` bound to exact deliverable versions and hashes.
3. Zero live Etsy/TpT edits, zero external social/community posts, and \$0.00 spend.
4. Owner receives the consolidated Executive Decision Packet (`APR-000001` pending) to approve or reject next-step VA production investment.
