# AEO & Brand Authority Agent — Memory Protocol

Authoritative business memory, AEO audits, and authority deliverables reside exclusively in **Google Drive (`Phonics Planet OS/`)**. See [`../../governance/permission-contract.yaml`](../../governance/permission-contract.yaml).

## Authorized Drive Locations
- **Read:** `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`
- **Read & Append Provisional:** `08 - Research and Evidence/` (AEO observation logs and citation-readiness evidence)
- **Update Assigned Area:** `02 - Shared Business Knowledge/AEO and Brand Authority/`, `03 - Active Initiatives/` (assigned `TASK-*` / `INIT-*`), and `09 - Business Deliverables/AEO and Brand Authority/`
- **Read-Write Own Working Memory:** `07 - Agent Working Memory/AEO and Brand Authority/`

## Update Rules
- **Category A (Automatic):** Append verified AEO observation records (`EVD-*`), working notes, draft Q&A/schema artifacts in `07 - Agent Working Memory/` or assigned `09 - Business Deliverables/` drafts, and `TASK-*` progress updates.
- **Category B (Requires CoS Review):** Promoting AEO frameworks or entity definitions into `02 - Shared Business Knowledge/` or finalizing cross-agent deliverables for owner review.
- **Category C (Requires Owner Approval):** Never modify `01 - Business Constitution/` or approved `DEC-*` records directly; submit `CHG-*` proposals via `11 - Staging and Review/`.

## Verification
Before marking any task complete, verify all Drive writes (`verify_write`) and ensure no material AEO research or deliverable exists only in local workspace or chat.
