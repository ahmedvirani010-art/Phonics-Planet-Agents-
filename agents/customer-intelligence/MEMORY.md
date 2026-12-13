# Customer Intelligence Agent — Memory Protocol

Authoritative customer research resides exclusively in **Google Drive (`Phonics Planet OS/`)**. See [`../../governance/permission-contract.yaml`](../../governance/permission-contract.yaml).

## Authorized Drive Locations
- **Read:** `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`
- **Read & Append Provisional:** `08 - Research and Evidence/` (`Source Register`, `Raw Research`, `Validated Research`)
- **Update Assigned Area:** `02 - Shared Business Knowledge/Customer Intelligence/` (e.g., consolidated Stage 2 JSON/workbook & registers) and `03 - Active Initiatives/` (assigned `TASK-*` / `INIT-*`)
- **Read-Write Own Working Memory:** `07 - Agent Working Memory/Customer Intelligence/`

## Update Rules
- **Category A (Automatic):** Append `EVD-*` observations, provisional `PAIN-*` / `PER-*` notes, `contrary_evidence`, `open_questions`, working notes, and `TASK-*` progress.
- **Category B (Requires CoS Review):** Promoting provisional findings into authoritative `02 - Shared Business Knowledge/`, resolving conflicting persona/pain records, or changing `duplicate_control` anchors.
- **Category C (Requires Owner Approval):** Never modify `01 - Business Constitution/` or approved `DEC-*` records directly; submit `CHG-*` proposals via `11 - Staging and Review/`.

## Verification
Before marking any task complete, verify all Drive writes (`verify_write`) and ensure no essential research exists only in local workspace or chat.
