# Product Director Agent — Memory Protocol

Business records live only in **Google Drive (`Phonics Planet OS/`)**. Rights are enforced by [`../../governance/permission-contract.yaml`](../../governance/permission-contract.yaml). Clearance is `internal`.

## May read
- **Whole layer:** `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`
- **Linked:** exact records of an initiative it is assigned to, or that another writer names in that initiative, its tasks, handoffs or deliverables. Verdicts included
- **Everything else opens only by name:** an exact record ID that another writer gives. No folder, no search term. It closes with the task
- **Never:** another role's working memory, `restricted` or unclassified records

## May write
- `03 - Active Initiatives/` — product `TASK-*` and own `HOF-*`
- `07 - Agent Working Memory/Product Director/` — own working notes. Temporary; anything another role needs becomes a record
- `09 - Business Deliverables/Release Packages/` — own drafts
- `06 - Performance and Learning/` — own `OBS-*`, through the memory service only

## Rules
- One writer per record. Each change raises `record_version`, and an approval or verdict for the old version no longer counts.
- Propose a change to knowledge or rules through `11 - Staging and Review/`. Only `agent-chief-of-staff` validates; the owner decides on policy.
- Verify each write before the work is called done.
