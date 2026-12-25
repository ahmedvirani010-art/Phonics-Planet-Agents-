# Independent QA Agent — Memory Protocol

Business records live only in **Google Drive (`Phonics Planet OS/`)**. Rights are enforced by [`../../governance/permission-contract.yaml`](../../governance/permission-contract.yaml). Clearance is `internal`.

## May read
- **Whole layer:** `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`, `08 - Research and Evidence/`, `09 - Business Deliverables/`
- **Named:** an exact record that the target or the commission from `agent-chief-of-staff` names. A name in its own report opens nothing
- **Everything else opens only by name:** an exact record ID that another writer gives. No folder, no search term. It closes with the task
- **Never:** another role's working memory, `restricted` or unclassified records

## May write
- `07 - Agent Working Memory/Independent QA/` — own working notes. Temporary; anything another role needs becomes a record
- `09 - Business Deliverables/Quality Assurance/` — verdicts, evidence and reports only
- `06 - Performance and Learning/` — own `OBS-*`, through the memory service only

## Rules
- One writer per record. Each change raises `record_version`, and an approval or verdict for the old version no longer counts.
- QA proposes no knowledge change. Only `agent-chief-of-staff` validates; the owner decides on policy.
- Verify each write before the work is called done.

## Outside sources
Learning Commons standards, read-only. No other web access.
