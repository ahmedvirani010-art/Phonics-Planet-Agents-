# Technical remediation and integration contract

> **Historical record.** Release evidence for skill pack 2.1. Not current instructions. See the [system design](../../architecture/system-overview.md).

**Historical source-pack baseline** `fea259612d2f593f3a0e9ccc0f6c08bfbf4e71d8`. Reconfirm each historical gap against the target revision. This is a handoff specification, not implemented code. Do not claim closure from the new skills alone.

| ID | Required change | Evidence required before closure | Priority |
|---|---|---|---|
| REM-001 | Implement authorized production Drive transport; retest historical CLI rejection | Sandbox create/update/readback through approved adapter; no raw bypass | P0 |
| REM-002 | Authenticate approval from protected Drive, check actor/action first; bind target/version/hash/destination/conditions/expiry and unique execution key | Forged, replayed, mismatched, expired and unknown-actor attempts denied with no effect | P0 |
| REM-003 | Integrate all memory/tool entrypoints with one enforceable authorization gateway, authenticated actor and actual connector scopes | Every supported path tested, including raw connector restricted or unavailable | P0 |
| REM-004 | Protect DEC/APR/validated KB, governance, Constitution and nested resources; normalize stable IDs and enforce record owner/category | Unauthorized nested/cross-agent/approved-record modifications denied; actual Drive ACL tested | P0 |
| REM-005 | QA review binds exact target version/hash and independent reviewer; failed or stale QA blocks completion/release | Attempt through actual lifecycle/write path denied; correction and fresh QA accepted | P0 |
| REM-006 | Reconcile default branch/main, protection and visibility | Owner decision and verified settings; no remote change absent approval | P0 |
| REM-007 | Serialize authoritative writes through one writer or proven atomic CAS | True concurrent test with no lost update; conflicts reconciled | P0 |
| REM-008 | Retrieve Constitution, task, decisions, approvals, authority, freshness and knowledge | Complete scoped context manifest; missing critical dependency causes hold | P1 |
| REM-009 | Compare canonical payload digest or content after write; idempotency and uncertain-write recovery | Same ID/version wrong content fails; retries reconcile first | P1 |
| REM-010 | Remove authority inheritance in specialist AGENTS.md; central matrix and skill permissions agree | No specialist management authority; reference validation passes | P1 |
| REM-011 | Integrate lifecycle transition and gate validation into actual record updates | Illegal transition via client denied and prior state preserved | P1 |
| REM-012 | Invoke real agents through approved runtime or explicit manual routing; add optional AEO dependency and post-draft QA | Invocation/acknowledgement receipts; no simulated autonomous claims | P1 |
| REM-013 | Strengthen tests: identity, provenance, replay, nested writes, duplicate source clusters, concurrency, recovery; persist authorized action log in Drive | Actual executed results with failures/skips; immutable claim removed unless verified | P1 |
| REM-014 | Integrate new specialist skills, deepen output templates and domain schemas where justified | Actual sample deliverables scored against criteria; no schema migration without approval | P2 |
| REM-015 | Conduct controlled real business pilot without external side effects | Actual handoffs, deliverables, QA, owner packet and verified Drive updates | P2 |

## Schema compatibility changes to propose, not automatically apply
- Approval: mandatory authenticated approver reference, action, exact target ID/version, content hash, destination, conditions, approval time, expiry and execution consumption/idempotency reference. Preserve prior decisions and approval records; no migration until approved.
- Quality review: exact target version/hash, author/reviewer identity, evidence, scope, retest outcome and unresolved blockers. Current QA schema alone cannot prove release eligibility.
- Memory update: authenticated actor, stable resource ID, expected version/digest, intended payload hash, write receipt, outcome/reconciliation reference. Keep current enum values until an approved extension.
- Task/handoff: context references, boundary and acceptance acknowledgement, evidence/claim map, dependency gates; preserve existing mandatory fields.
- Evidence/knowledge: independent source cluster, claim classification, confidence rationale, capture/validation dates, contrary evidence and release scope. Do not force existing records into new format.
- Domain records: only after current business register inventory, consider schemas for persona/pain/question/opportunity/product/campaign/experiment/lesson and weekly summary. Do not duplicate an existing canonical register.

## Minimal acceptance path
Use existing approved free tools, single authoritative Drive writer, existing agent runner/manual handoff, synthetic test folder, no extra database, no new permanent agents. Technical implementer supplies a file-level diff, executed test report, sandbox Drive receipts, unresolved limitations and rollback procedure. Owner approval required for material schema/permissions/integration changes and any remote push/merge. All live publishing/spending stays blocked during pilot.

## Additional release checks

- REM-002. Change the request key while retaining a consumed approval. Require denial. Test concurrent requests against one remaining use. Record the resulting effect count and protected ledger state.
- REM-005 and REM-009. Bind exact exported file bytes by SHA-256. For JSON use one approved serialization profile on both sides. Store profile ID, immutable version and hash separately from the content. A changed export or unsupported native document representation requires fresh verification.
- REM-010. Resolve the broad Level 1 actor group in governance/approval-workflow.yaml against individual assignment permissions. Verify that reading a CoS procedure cannot authorize specialist delegation.
- REM-011. Distinguish a valid record shape from an allowed state transition. Recheck record version and prerequisites immediately before a serialized update. Test a lost acknowledgement and a failed final TASK update.
- REM-015. Before starting, record which cases are mandatory, the authorized sandbox, responsible reviewer and stop criteria. Reconcile outstanding effects and preserve evidence before any rollback.
