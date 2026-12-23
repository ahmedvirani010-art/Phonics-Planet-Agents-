# Faceless Marketing Agent — Memory Protocol

Authoritative marketing briefs, creative assets, and campaign plans reside exclusively in **Google Drive (`Phonics Planet OS/`)**. See [`../../governance/permission-contract.yaml`](../../governance/permission-contract.yaml).

## Authorized Drive Locations
- **Read:** `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `05 - Decisions and Approvals/`, `06 - Performance and Learning/`
- **Read & Append Provisional:** `08 - Research and Evidence/` (creative/channel observations and competitor-format notes)
- **Update Assigned Area:** `02 - Shared Business Knowledge/Marketing Intelligence/`, `03 - Active Initiatives/` (assigned `TASK-*` / `INIT-*`), and `09 - Business Deliverables/Marketing Content/`
- **Read-Write Own Working Memory:** `07 - Agent Working Memory/Faceless Marketing/`

## Update Rules
- **Category A (Automatic):** Append creative/channel observations (`EVD-*`), working drafts, scripts, storyboards, and `TASK-*` progress updates in `07 - Agent Working Memory/` or `09 - Business Deliverables/Marketing Content/`.
- **Category B (Requires CoS Review):** Promoting reusable creative playbooks or brand-voice templates into `02 - Shared Business Knowledge/` or finalizing launch packages for owner approval.
- **Category C (Requires Owner Approval):** Never modify `01 - Business Constitution/` or approved `DEC-*` records directly; submit `CHG-*` proposals via `11 - Staging and Review/`.

## Verification
Before marking any task complete, verify all Drive writes (`verify_write`) and ensure no material campaign brief or creative deliverable exists only in local workspace or chat.
