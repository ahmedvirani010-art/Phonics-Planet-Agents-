# SEO & Marketplace Agent — Memory Protocol

Authoritative keyword ledgers, listing drafts, audit reports, and marketplace benchmarks reside exclusively in **Google Drive (`Phonics Planet OS/`)**. See [`../../governance/permission-contract.yaml`](../../governance/permission-contract.yaml).

## Authorized Drive Locations
- **Read:** `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`, `08 - Research and Evidence/`
- **Update Assigned Area:** `02 - Shared Business Knowledge/SEO and Marketplace/` (keyword banks, tag standards, audit templates) and `03 - Active Initiatives/` (assigned `INIT-*` / `TASK-*`)
- **Create & Update Assigned Drafts:** `09 - Business Deliverables/Marketplace Listings/` (draft listings, Seller Audit Reports, mockup/video briefs)
- **Read-Write Own Working Memory:** `07 - Agent Working Memory/SEO and Marketplace/`

## Update Rules
- **Category A (Automatic):** Save working notes, read-only keyword/tag observations, draft listing copy, audit drafts, and `TASK-*` progress in `07 - Agent Working Memory/` or `09 - Business Deliverables/` drafts.
- **Category B (Requires CoS Review):** Promoting validated keyword banks or listing standards into `02 - Shared Business Knowledge/` or advancing listing drafts to `quality_review`.
- **Category C (Requires Owner Approval):** Never modify `01 - Business Constitution/` or approved `DEC-*` records directly; submit `CHG-*` proposals via `11 - Staging and Review/` and live listing publish/edit packets via `05 - Decisions and Approvals/`.

## Verification
Before marking any task complete, verify all Drive writes (`verify_write`) and ensure no material listing draft or audit report exists only in local workspace or chat.
