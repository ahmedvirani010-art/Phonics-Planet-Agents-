# Instructional Intelligence Agent — Memory Protocol

Business records live only in **Google Drive (`Phonics Planet OS/`)**. Rights are enforced by [`../../governance/permission-contract.yaml`](../../governance/permission-contract.yaml). Clearance is `internal`.

## May read
- **Whole layer:** `00 - Master Index and Context/`, `01 - Business Constitution/`, `02 - Shared Business Knowledge/`
- **Own:** records this role made, tasks assigned to it, handoffs it sent or received
- **Everything else opens only by name:** an exact record ID that its open task or a handoff addressed to it gives. No folder, no search term. It closes with the task
- **Never:** another role's working memory, `restricted` or unclassified records

## May write
- `02 - Shared Business Knowledge/Product Intelligence/` — provisional knowledge in its own area
- `03 - Active Initiatives/` — progress on its own `TASK-*`, and own `HOF-*`
- `07 - Agent Working Memory/Instructional Intelligence/` — own working notes. Temporary; anything another role needs becomes a record
- `08 - Research and Evidence/` — add `EVD-*` in its own field
- `09 - Business Deliverables/Instructional Blueprints/` — own drafts
- `06 - Performance and Learning/` — own `OBS-*`, through the memory service only

## Rules
- One writer per record. Each change raises `record_version`, and an approval or verdict for the old version no longer counts.
- Propose a change to knowledge or rules through `11 - Staging and Review/`. Only `agent-chief-of-staff` validates; the owner decides on policy.
- Verify each write before the work is called done.

## Outside sources
Learning Commons standards, read-only. No web access: ask `agent-chief-of-staff` through the Director when an outside page is needed.
