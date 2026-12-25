# MEM-06, MEM-07 & MEM-08 — Design & Operational Runbook

- **Issues:** [#20 MEM-06](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/20), [#21 MEM-07](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/21), [#22 MEM-08](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/22)
- **Prerequisite:** PR #23 (MEM-01–03) and PR #24 (MEM-04–05)
- **Schemas:** 25 Draft 2020-12 schemas registered in [`schemas/schema-versions.yaml`](../../schemas/schema-versions.yaml) (registry `1.4.0`, `approval` `1.4.0`).

## 1. MEM-06 — Learning & Observation Capture Pipeline
- **Service:** [`services/observation_learning_service.py`](../../services/observation_learning_service.py) (`ObservationLearningService`)
- **Schemas:** `observation.schema.json` (`OBS-*`), `promotion-proposal.schema.json` (`PRM-*`)
- **Flow:**
  1. `capture_observation()` stores transient, non-authoritative `OBS-*` records under `06 - Performance and Learning/Observations/` after prompt-injection screening, secret redaction, and monotonic classification inheritance.
  2. `evaluate_candidate()` runs duplicate detection and polarity/numeric contradiction checks against durable memory (`CNF-*` emitted on conflict). Low-confidence (`< 0.70`), unsupported (no `evidence_refs`), or `unresolved_question` items remain `candidate` and are excluded from ordinary retrieval.
  3. Eligible observations are staged as hash-bound `PRM-*` proposals in `11 - Staging and Review/Observation Promotions/`.
  4. Duplicate, conflict, injection and secret checks cover the persisted payload statement as well as the observation summary. Conflicts are re-checked at promotion. Only `proposed` or `deferred` proposals can be reviewed.
  5. `review_promotion()` enforces Level 2 (`agent-chief-of-staff`) for routine `public`/`internal` updates and Level 3 (`owner` + single-use hash-bound `APR-*`, scope `observation_promotion`) for material business rules, strategy/governance, protected layers, or `restricted`/`owner_only` records. Rejected and deferred records retain full provenance.
  6. `promote_approved_proposal()` writes `KB-*` (or `CHG-*` for protected layers — never mutating `01 - Business Constitution/` directly) with complete claim-level provenance.

## 2. MEM-07 — Retrieval Evaluation & Regression Suite
- **Engine:** [`services/memory_evaluation_suite.py`](../../services/memory_evaluation_suite.py)
- **CLI:** [`scripts/evaluation/run_memory_eval.py`](../../scripts/evaluation/run_memory_eval.py)
- **Dataset:** [`tests/evaluation/datasets/memory_eval_v1.json`](../../tests/evaluation/datasets/memory_eval_v1.json) (100% synthetic, composite keys `(case_id, role, as_of, valid_at)`)
- **Baseline:** [`tests/evaluation/baselines/memory_eval_baseline_v1.json`](../../tests/evaluation/baselines/memory_eval_baseline_v1.json)
- **Hard Release Gates:** zero unauthorized retrieval, zero excluded leaks, 100% temporal accuracy, 100% provenance completeness, 100% conflict detection accuracy, 100% context budget compliance, 100% abstention accuracy, and zero unapproved regressions against baseline.
- **Baseline Update Policy:** Only run `--update-baseline` when an intentional change is reviewed and documented.
- **Approval signature:** every owner approval, baseline or not, needs an Ed25519 `signature` made by the owner. See [section 5](#5-owner-approval-key).

## 3. MEM-08 — Cross-Agent Consistency, Audit & Controlled Rollout
- **Services:** `services/canonical_registry.py`, `services/consistency_service.py`, `services/rollout_controller.py`, extended `services/handoff_service.py`, `services/memory_audit.py`, and `services/memory_backup.py`.
- **Canonical IDs:** Defined centrally in [`schemas/memory-taxonomy.yaml`](../../schemas/memory-taxonomy.yaml) under `canonical_id_prefixes`. `ENT-*` merges redirect transparently; unauthorized records return opaque `NOT_FOUND_OR_UNAUTHORIZED`.
- **Consistency Epoch:** Shared `10 - Governance/Memory-Epoch.json` incremented on governed writes; stale-epoch writes raise `StaleContextError` and invalidate `MemoryCache`.
- **Rollout Phases:** `legacy -> shadow -> pilot -> production` (and `<any> -> rolled_back`).
- **Phase routing:** `MemoryService.retrieve()` serves hybrid retrieval in `pilot` and `production`, legacy otherwise. `retrieve_hybrid()` raises `RolloutGateError` outside those phases. `shadow` therefore serves the pre-pilot path. Constructing `HybridRetrievalService` directly is not gated (used for evaluation).
- **Pilot Exit Criteria (Owner Approval Required for `pilot -> production`):**
  - Clean `reconcile_memory_state()` (0 unclassified KB records, 0 dangling edges, 0 open conflicts)
  - Passing MEM-07 evaluation report (`all_gates_passed == True`)
  - Dataset marked `owner_reviewed: true`, and the transition made by the `owner` principal
  - Owner `APR-*` record (`scope="memory_rollout"`, `approved_by="owner"`) bound to `evaluation_report_hash`
- **Rollback Procedure:** `RolloutController.rollback()` restores derived prefixes from snapshot under the writer lock and compensates if any step fails. It keeps the current state of conflict records and promotion proposals, and records newer than the snapshot (except `proposed` compiled wiki pages), verifies the authoritative checksum is unchanged by the restore, reports drift since the snapshot, sets `active_retrieval_mode` to `legacy`, and logs a `rolled_back` audit event.
- **Drive CLI delete limitation:** the CLI writer cannot delete. Failed operations audit `ROLLBACK_INCOMPLETE_ORPHANED_RECORD`; rollback reports `restore_stats.undeleted`. A new record that cannot be deleted is rewritten with `status: archived` and `rolled_back_orphan: true`, and retrieval skips it; `ROLLBACK_INCOMPLETE_UNMARKED_ORPHAN` means that rewrite failed too. Direct `get_record()` by ID still returns it. Graph and wiki writes are not covered: they are not compensated at all. Remove leftover files by hand.

## 4. Production Single-Writer Topology, Failover & Recovery

Because Google Drive via `gdrive` CLI does **not** provide native multi-host atomic compare-and-swap (CAS), multi-host deployments MUST enforce a designated single-writer topology (no multi-host atomicity is claimed over raw Drive CLI).

```mermaid
flowchart LR
  A1[Independent Agent A] -->|role=reader| RD[GDriveCliTransport read-only]
  A2[Independent Agent B] -->|role=reader| RD
  A1 -->|mutation request| W[Designated Writer Host]
  A2 -->|mutation request| W
  W -->|SingleWriterDriveTransport role=writer| L[WriterLockBackend + Fencing]
  L -->|capability-bound token| E[GDriveCliWriteExecutor]
  E -->|governed update/upload| GD[(Google Drive OS)]
```

1. **Writer / Reader Separation:**
   - Independent agents run with `SingleWriterDriveTransport(role="reader")`: reads succeed, and any direct `write_json` or `delete` fails closed with `PermissionDeniedError`.
   - The designated writer host runs with `SingleWriterDriveTransport(role="writer", write_executor=..., writer_lock=...)`, which binds a private random capability token to `GDriveCliWriteExecutor` (`bind_writer_token()`) so bypassing the writer by calling the executor directly fails closed with `PermissionDeniedError`.
   - Alternative multi-host coordination requires supplying an external distributed lock service implementing the `WriterLockBackend` protocol (`acquire`, `renew`, `release`, `verify_ownership`, `current_lease`). If a process creates more than one client object for the same service, give each the same `lock_key` attribute, or nested work under one of them is refused.
2. **Unavailable-Writer Behaviour (Fail-Closed):**
   - When `writer_available=False` (or the writer host/lock backend is unreachable), reads continue through `read_transport`, while **all mutations fail closed** with `DriveUnavailableError`. No agent may fall back to an uncoordinated direct Drive CLI write. A lock that another writer holds is a `ConcurrencyConflictError` instead. A lock service client that raises errors other than `OSError` passes them through unchanged; nothing is written.
3. **Lease Renewal, Timeout & Fencing:**
   - Long-running transactions auto-renew leases via `ManagedLeaseSession` heartbeat (`auto_renew_lease=True`, interval `ttl / 3`). Renewing never shortens a lease.
   - Transactions exceeding `transaction_timeout_seconds` abort with `ConcurrencyConflictError` and are rolled back. This covers record writes, promotion and rollout changes run through `CrossAgentConsistencyCoordinator.execute_mutation`. Direct graph and wiki writes only hold the lease: the timeout does not stop them, and files already written stay.
   - **Production writer (`SingleWriterDriveTransport`).** Every write and delete must hold the lease that is current in the lock backend at that moment. An old token is refused even if the new writer has not written yet. A call without a token may use only the calling thread's own lease, never another writer's. The thread that took the lease is matched by lease ID, so a reset counter that issues the same token twice does not revive an old writer.
   - **Lost lease.** Nested work under a lost lease fails instead of taking a new one. Audit events need no lease: `append_new` accepts only new `AUD-*` files in the audit log folder, so an event replaces nothing, waits for no writer and blocks none. A `role="reader"` transport cannot save them: give a reader host the in-memory logger, or its audited reads fail.
   - **Damaged lock state.** If the lock file or the counter file (`.fence`) cannot be read, no lease is granted. A lock file with damaged content, including an unreadable expiry, is taken over once it is 60 seconds old, which outlasts an upload at the default 30 second timeout; if you raise the CLI timeout above 55 seconds, raise `DAMAGED_LOCK_WAIT_SECONDS` too. A damaged or empty counter file blocks every lease until someone repairs it: stop all writers, then write a number at least as high as `fencing_token` in `Memory-Epoch.json` and in the lock file, if there is one. If the counter file was *deleted*, numbering restarts at 1 and governed writes are refused until it passes the token in `Memory-Epoch.json`. Repair it the same way, then restart the writer.
   - **Write window.** After the upload file is prepared and just before `gdrive` starts, the lease is extended to the CLI timeout plus 5 seconds. A heartbeat does not shorten it (for an external lock, one already on its way may do so for a moment before it is corrected), and one transport sends one change at a time. While the lock state is intact, nobody can take over during that time. Two transport objects that share one lease can end each other's window; use one per process. If the writer process dies, its lease is kept until the window ends, because its `gdrive` child may still be running.
   - **After the call** ownership is checked again. If the lease was lost, the caller gets `ConcurrencyConflictError` telling it to read back. It is never reported as a success.
   - A `gdrive` timeout is reported as *outcome unknown*: Drive may still apply the upload.
   - `GDriveCliWriteExecutor` refuses to run without the private token of the `SingleWriterDriveTransport` it is bound to. Code that already holds that token can still call it directly. `GovernedGDriveWriter` uses that transport's lock and passes it the lease it verified.
   - Test transports keep a high-water token (`.locks/fencing-highwater.json`, `_highwater_fencing_token`). They refuse a token older than the newest one *used*, not the newest one *issued*; the coordinator's ownership check covers the gap.
   - If a stale writer attempts to roll back, the rollback is skipped and audited (`ROLLBACK_SKIPPED_STALE_FENCING_TOKEN`). On the production transport this also applies when the lease expired and nobody took over, so check the touched records by hand.
4. **What fencing cannot prevent.** The `gdrive` CLI path has no conditional write: Drive accepts whatever arrives. An upload that has already been sent cannot be recalled. A stale write can still land if:
   - the writer machine is suspended after the last check and before the upload leaves it;
   - the writer process is killed and its `gdrive` child keeps running past the write window;
   - Drive applies an upload after the client timed out;
   - the clocks of two hosts differ by more than the 5 second margin;
   - the lock file is damaged and an upload outlasts the 60 second wait;
   - the counter file is deleted and a thread that did not take the old lease reuses its token number;
   - two hosts use separate `AtomicFileLeaseLock` files. That lock covers **one host**. Failover to another host needs a shared lock service implementing `WriterLockBackend`.
5. **Failover & Recovery Procedure:**
   1. Set `writer_available=False` on the old writer and stop its process.
   2. On the old host, confirm no `gdrive` process is still running. If the host cannot be reached, treat its last write as unknown.
   3. Wait until the lease has expired. On one host the lock does this by itself, including the write window.
   4. Read back the records written most recently, the latest `Memory-Epoch.json` and the `AUD-*` trail. Look for a version that went backwards.
   5. Run `RolloutController.reconcile_memory_state()` for unclassified KB records, open conflicts, dangling edges and invalid references.
   6. Start the new writer against the **same** lock backend, so its fencing token is higher, then set `writer_available=True`.
   - `AtomicFileLeaseLock._control_mutex()` reclaims guards owned by a dead PID and never evicts a live delayed process by age alone. A guard left by another host, or an empty one, is never reclaimed: every acquire then fails after 5 seconds. Confirm no writer is running, then delete the `.guard` file by hand.

## 5. Owner approval key

The owner signs with a private key that stays on the owner's device. The repository holds only the public key, in `owner-approval-key.json` in `governance/`. It can check a signature but cannot make one.

**Set up once (owner)**
1. Open `scripts/approval/owner-signing-page.html` in a current browser. It works offline.
2. Make the key with a passphrase of 12 characters or more.
3. Save the locked key file and a backup. Keep both out of this repository, Drive and every agent session.
4. Send only the public key file. It is committed as `owner-approval-key.json` in `governance/`.
5. Compare the fingerprint in the committed file with the one the page showed.

**Sign**
1. Load the approval file. Read every line shown.
2. Load the locked key file, enter the passphrase and sign.
3. Return the saved `APR-*-signed.json` file. Any later change to it breaks the signature.

**Lost key, lost passphrase or a key someone else may have seen**
1. Make a new key and replace the public key file.
2. Sign unfinished approvals again. The old signatures stop working at once.

**Limit:** a session that can edit the repository could replace the public key or the checking code in its own copy. It still cannot sign with the owner's real key. Before publishing, compare the fingerprint with the owner's, or check the approval in a clean copy of the repository.
