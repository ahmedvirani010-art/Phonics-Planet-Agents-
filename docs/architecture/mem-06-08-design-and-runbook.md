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
- **Approval signature:** every owner approval, baseline or not, needs an HMAC `signature` made with `PP_OWNER_APPROVAL_KEY` (32+ characters) via `python scripts/evaluation/sign_approval.py <approval.json>`. Verification fails closed without the key. Keep the key out of agent environments: anyone holding it can sign.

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
   - Alternative multi-host coordination requires supplying an external distributed lock service implementing the `WriterLockBackend` protocol (`acquire`, `renew`, `release`, `verify_ownership`, `current_lease`).
2. **Unavailable-Writer Behaviour (Fail-Closed):**
   - When `writer_available=False` (or the writer host/lock backend is unreachable), reads continue through `read_transport`, while **all mutations fail closed** with `DriveUnavailableError`. No agent may fall back to an uncoordinated direct Drive CLI write.
3. **Lease Renewal, Timeout & Fencing:**
   - Long-running transactions auto-renew leases via `ManagedLeaseSession` heartbeat (`auto_renew_lease=True`, interval `ttl / 3`).
   - Transactions exceeding `transaction_timeout_seconds` abort with `ConcurrencyConflictError` and roll back safely.
   - Immediately prior to persisting changes and advancing `Memory-Epoch.json`, the coordinator verifies live lease ownership (`verify_ownership()`) and enforces strictly monotonic high-water fencing tokens at the persistence boundary (`.locks/fencing-highwater.json` for `LocalDirectoryDriveTransport`, `_highwater_fencing_token` on `InMemoryTestDriveTransport` and `SingleWriterDriveTransport`).
   - If a stale writer attempts to commit or roll back after a newer writer has acquired a higher fencing token, the write/rollback is rejected and audited (`ROLLBACK_SKIPPED_STALE_FENCING_TOKEN`) without overwriting newer canonical data.
4. **Failover & Recovery Procedure:**
   - Confirm the previous writer process has stopped (or wait for its lease TTL to expire).
   - On the same host, `AtomicFileLeaseLock._control_mutex()` automatically reclaims guards owned by a dead PID under a serialized `.reclaim` mutex while **never** evicting a live delayed process by age alone.
   - Run `RolloutController.reconcile_memory_state()` to check for unclassified KB records, open conflicts, dangling edges, or invalid canonical references before reopening writes.
   - Verify the latest `Memory-Epoch.json` and `AUD-*` audit trail; promote a replacement writer host with a higher fencing token before flipping `writer_available=True`.

