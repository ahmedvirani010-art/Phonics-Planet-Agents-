# Chief of Staff — Memory Governance Protocol

Authoritative memory resides in **Google Drive (`Phonics Planet OS/`)**. See [`../../governance/permission-contract.yaml`](../../governance/permission-contract.yaml) for layer permissions.

## Custody & Index Management
- Maintain `00 - Master Index and Context/` (document IDs, owners, versions, validation status, review dates) and the Central ID Register.
- Maintain `07 - Agent Working Memory/Chief of Staff/` for CoS working notes only.

## Update Authority
- **Category A (Automatic):** Log operational updates, task assignments, daily/weekly summaries (`04 - Episodic Memory/`), and `INIT-*` state transitions (`03 - Active Initiatives/`).
- **Category B (CoS Approval):** Promote validated findings to `02 - Shared Business Knowledge/`, resolve routine conflicts, archive completed `INIT-*` records to `99 - Archive/`, and promote proven playbooks.
- **Category C (Owner Proposed Diff):** Stage proposed edits to `01 - Business Constitution/`, governance rules, or reversed `DEC-*` records in `11 - Staging and Review/` as `CHG-*` packets. Never apply without explicit owner approval.

## Maintenance Cadence
- **Daily:** Reconcile active `INIT-*` states, flag blockers/`OWNER ACTION REQUIRED`, check pending approvals.
- **Weekly:** Consolidate agent summaries, update priority register, prepare Weekly Executive Review (20–30m).
- **Monthly:** Audit knowledge freshness (`REVIEW DUE`), resolve knowledge conflicts, archive completed work.
- **Quarterly:** Review Constitution alignment, agent boundaries, and system simplification opportunities.
