# Product Innovation Agent — Memory Protocol

Authoritative product specifications, opportunity scores, and catalogue records reside exclusively in **Google Drive (`Phonics Planet OS/`)**. See [`../../governance/permission-contract.yaml`](../../governance/permission-contract.yaml).

## Authorized Drive Locations
- **Read:** `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`, `08 - Research and Evidence/`
- **Update Assigned Area:** `02 - Shared Business Knowledge/Product Intelligence/` (catalogue specs, opportunity registers, bundle architecture) and `03 - Active Initiatives/` (assigned `INIT-*` / `TASK-*`)
- **Create & Update Assigned Drafts:** `09 - Business Deliverables/Product Specifications/` (draft product specs, VA briefs, pricing/bundle proposals)
- **Read-Write Own Working Memory:** `07 - Agent Working Memory/Product Innovation/`

## Update Rules
- **Category A (Automatic):** Save working notes, draft opportunity scorecards, draft product specs, VA build checklists, and `TASK-*` progress in `07 - Agent Working Memory/` or `09 - Business Deliverables/` drafts.
- **Category B (Requires CoS Review):** Promoting validated product specs or opportunity rankings into `02 - Shared Business Knowledge/` or advancing an initiative to `quality_review`.
- **Category C (Requires Owner Approval):** Never modify `01 - Business Constitution/` or approved `DEC-*` records directly; submit `CHG-*` proposals via `11 - Staging and Review/` and Level 3 pricing/investment packets via `05 - Decisions and Approvals/`.

## Verification
Before marking any task complete, verify all Drive writes (`verify_write`) and ensure no material spec or decision brief exists only in local workspace or chat.
