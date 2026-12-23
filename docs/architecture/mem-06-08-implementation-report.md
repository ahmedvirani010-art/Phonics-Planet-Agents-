# MEM-06 to MEM-08 Consolidated Implementation & Verification Report

- **PR:** [#34](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/pull/34), `feat/mem-06-08-learning-eval-governance` into `feat/mem-04-05-remediation-hybrid-retrieval`. Open, not merged.
- **Depends on:** [PR #24](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/pull/24), also open.
- **Verified commit:** `6e9ff5e`. Commits after it change documents only.

## Status at a glance

| Question | Answer |
|---|---|
| Does the code pass its tests? | Yes: 305 tests on Ubuntu and Windows |
| Does the synthetic evaluation pass? | Yes: 22 of 22, on invented data |
| Has the owner reviewed the dataset? | **No.** `owner_reviewed` is `false` |
| Has the owner approved the pilot exit criteria? | **No approval is recorded** |
| Is it shown to be ready for production? | **No.** Nothing was run against live Google Drive |
| Issues #20, #21, #22 | Closed by hand on 2026-12-21, before the later fixes. No owner acceptance was recorded with the closure. They stay closed at the owner's instruction; section 6 lists what is still owed |

## 1. Existing Architecture Reuse

All three workstreams extend the existing shared services rather than introducing parallel stores, duplicate authz, or competing audit loggers:
- `MemoryService` & `HybridRetrievalService`
- `GraphMemoryService` & `KnowledgeWikiService`
- `MemoryAuthorizer`, `ActorAuthenticator`, `ApprovalService`, `GovernanceService`
- `DriveAuditLogger` / `AppendOnlyMemoryAuditLogger`
- `MemoryCache` & `services/memory_backup.py`
- Draft 2020-12 JSON Schemas & `ValidationService` (now **25 schemas**, registry `1.4.0`)

## 2. Workstream Summary

### Workstream A — MEM-06 (#20): Memory Learning Pipeline
- `schemas/observation.schema.json` (`1.1.0`, includes optional `proposed_memory_category`), `schemas/promotion-proposal.schema.json` (`1.0.0`).
- `services/observation_learning_service.py`:
  - Lifecycle: `captured -> candidate -> under_review (PRM-*) -> approved/rejected/deferred -> promoted`.
  - Prompt-injection screening (`inspect_external_content`), secret redaction (`redact_secrets`), dangling `evidence_refs` rejection, monotonic classification inheritance, idempotent replay by `(source_task_id, source_run_id, statement_fingerprint)`.
  - Duplicate detection & polarity/numeric contradiction detection with `CNF-*` recording and source-authority summary.
  - Open-conflict re-check at promotion time; Level 2 (CoS) vs. Level 3 (Owner hash-bound `APR-*` with replay ledger) gating; protected layers always stage `CHG-*` proposals instead of direct writes.
  - Default exclusion of non-authoritative observation/promotion states in `HybridRetrievalService`.

### Workstream B — MEM-07 (#21): Retrieval Evaluation & Regression Framework
- `tests/evaluation/datasets/memory_eval_v1.json`: **22 synthetic cases** covering exact ID lookup, keyword retrieval, semantic retrieval, relationship traversal, temporal/bitemporal (`policy-v1` vs `policy-v2`), supersession, conflict handling (exact IDs & pairs), restricted/non-disclosure, multi-agent retrieval, learning gate, and context-budget/abstention constraints.
- `services/memory_evaluation_suite.py`: composite `(case_id, role, as_of, valid_at)` key pairing, deterministic report hashing, hard release gates, baseline regression comparator, and Markdown report renderer.
- `scripts/evaluation/run_memory_eval.py`: CLI with `--failure-dir` fixture export and `--approved-change-ref` override documentation.
- `.github/workflows/memory-eval.yml`: CI gate running `ruff check .`, `validate_repo.py`, `pytest -q`, and `run_memory_eval.py`.

> [!NOTE]
> **Historical PR #24 Benchmark Evidence (Preserved, Not Treated as Independently Verified Baseline):**
> PR #24 reported on its 10-category starter benchmark: `P@5=0.7417`, `R@10=1.0`, `MRR=0.9`, `nDCG@10=0.9324`, `unauthorized=0`, `excluded_leak_count=0`, `provenance=1.0`, `conflict_acc=1.0`, `median=0.607ms`, `p95=2.383ms`, `budget_compliance=1.0`.

### Workstream C — MEM-08 (#22): Cross-Agent Consistency & Governance
- `services/canonical_registry.py`: shared canonical ID registry (`schemas/memory-taxonomy.yaml`), `ENT-*` merge redirects, supersession warnings, opaque `NOT_FOUND_OR_UNAUTHORIZED` non-disclosure.
- `services/consistency_service.py`: `CrossAgentConsistencyCoordinator` with `idempotency_key` replay protection, shared consistency epoch checks (`StaleContextError`), schema-valid conflict-routed `CHG-*` staging, synchronous `MemoryCache` invalidation, and extended audit events.
- `services/handoff_service.py`: canonical ID and superseded-instruction enforcement with non-silent audit fallback.
- `services/memory_audit.py`: backward-compatible `decision`, `reviewer_id`, `approval_id`, `source_provenance`, and `consistency_epoch` fields persisted by `DriveAuditLogger`.
- `services/memory_backup.py` & `services/rollout_controller.py`: non-destructive rollback preserving newer valid derived records by default (`skipped_newer_records`), `compute_authoritative_checksum()`, reconciliation scanner, and 5-stage rollout governance (`1. Synthetic testing -> 2. Read-only shadow evaluation -> 3. Owner-reviewed pilot -> 4. Controlled agent adoption -> 5. Production acceptance`).

## 3. Stale-writer fencing

**Finding.** Up to commit `e4a31f6` an expired writer could still change Google Drive after failover. The earlier claim that this was prevented held only for the test transports. The independent reviewer ran the first committed version of `test_writer_fencing.py` (`cde29f5`) against that commit: 37 of 42 tests failed. One missing import was stubbed, which by itself causes 2 of those failures.

| Scenario | Before | Now |
|---|---|---|
| Old token on another writer instance | Written | Refused |
| Old token, new writer has not written yet | Written | Refused |
| No token: the transport used whoever's lease was current | Written | Refused; only the caller's own lease counts |
| Old lease object | Refused | Refused |
| Delete with an old token | Deleted | Refused |
| Lease shorter than the `gdrive` call | Another writer could take over mid-upload | Lease covers the whole call |
| Failover inside `GovernedGDriveWriter`, between its check and its write | Written | Refused |
| `GDriveCliWriteExecutor` used on its own | Written | Refused |
| Writer process killed mid-upload | Lease reclaimed at once | Lease kept until the write window ends |
| Lease lost during an upload | Reported as success | Reported as an error; the upload itself cannot be recalled |

**Also corrected.** The earlier report said every durable write path took the lock. Wiki compile, merge proposals and merge application did not. On the production writer they either failed or used another writer's lease. They now take the lock. Audit events for denials, and checkpoints, failed on the production writer for the same reason and now work.

**Independent review**

A separate read-only reviewer, with no part in the implementation, attacked the fix three times.

- **First pass, on `39e0261`:** ordinary expiry and takeover held. It broke two edge cases (a reset token counter, and nested work after a lost lease), found one regression with locks that share one path or service, and found weaker spots and test gaps.
- **Second pass, on `18fba36`:** two processes with random pauses and kills made 964 writes, none by a writer without the lease and none out of order. It found that some of the first fixes were incomplete. The most serious: an audit event made a thread forget that its lease was lost, so a stale write could land. It also found damaged lock files reclaimed too early, audited reads competing with the writer, and several false statements in this report and the runbook.
- **Third pass, on `71abafd`:** another 832 writes, none by a writer without the lease and none out of order. Verdict: not clean. Calling `append_new` directly with an unusual path spelling could replace an audit event; a refused release by another thread hid a lost lease; a lock file with an unreadable expiry was reclaimed at once. It also found smaller faults in forked processes, lease IDs shared by two services, and the runbook's counter repair steps.
- **Now:** those findings are fixed in `6e9ff5e`, each with a test, or listed as limits below. **The reviewer has not checked `6e9ff5e`**; the agreed number of rechecks is used up.

### Limits that remain
1. **Drive cannot reject a stale upload.** One already sent cannot be recalled. The [runbook](./mem-06-08-design-and-runbook.md), section 4, lists the remaining cases: a suspended machine, an orphaned `gdrive` process, a late apply after a timeout, and clock differences.
2. **One host only.** `AtomicFileLeaseLock` does not cover two hosts. No shared lock service is configured or tested here.
3. **No transactions across files.** Records created by a failed operation are archived, not deleted, because the CLI writer cannot delete.
4. **Rollback after a lost lease is skipped** on the production writer, even if nobody took over. It is audited and needs a manual check.
5. **Some writes still take no lease, so the production writer refuses them:** persistent session memory, and `restore_snapshot` when called without a transaction. The rollout controller passes one.
6. **The production writer cannot delete.** The CLI transport has no delete, so delete fencing is shown only on a stand-in.
7. **A deleted counter file** restarts token numbering. The thread that held the old lease is still refused; a different thread reusing that number is not. A *damaged* counter blocks all writes until repaired.
8. **A leftover guard file** from another host blocks all writes until someone removes it. See the runbook.
9. **Trusted code can bypass the lock** by passing the writer's private token to the executor directly. Fencing protects against stale writers, not hostile code in the same process.
10. **A damaged lock file**, including one with an unreadable expiry, is taken over after 60 seconds. That outlasts an upload at the default timeout, not at a longer one.
11. **One transport per process.** Two objects sharing a lease can end each other's write window, and a lock service used through two client objects needs a shared `lock_key`.
12. **A long lock-file outage during a rollback** leaves that file as it was mid-change. It is audited, as an incomplete rollback, and needs a manual check.
13. **Direct graph and wiki writes ignore the transaction timeout.** They hold the lease throughout, but `transaction_timeout_seconds` stops only work run through the coordinator.
14. **Audited reads fail on a `role="reader"` transport** that is also the audit store, because a reader cannot save events. Give reader hosts the in-memory logger.
15. **A forked child that is handed its parent's lease or token can still write with it.** Do not pass them to child processes.
16. **An external lock's window can be short for a moment** if a heartbeat sent before the window opened arrives after it. It is corrected at once, unless the process dies in between.
17. **Lock service errors other than `OSError`** reach the caller unchanged. Nothing is written.
18. **The `gdrive` command was never run.** Tests use a stand-in for it.

## 4. Changed files in this remediation

| File | Change |
|---|---|
| `integrations/google_drive/transport.py` | Lease checks for write and delete, write window, bound executor, lease passed by the governed writer |
| `services/writer_lock.py` | Write window, no shortening on renewal, lease ownership tracking, wrapper for external locks, unreadable or damaged lock state no longer frees the lock early |
| `services/consistency_service.py` | Wraps an external lock; rollback retries once if Drive or the lock file is briefly unavailable |
| `services/knowledge_wiki_service.py`, `services/graph_memory_service.py` | Compile, publish and merge steps take the lock |
| `services/memory_audit.py` | Events are appended as new files without a lease |
| `tests/integration/test_writer_fencing.py` | New: 96 adversarial tests |
| `tests/unit/test_final_remediation.py` | One existing test edited: it called an unbound executor, which is now refused, so it binds one. Its assertions are unchanged |
| `docs/architecture/mem-06-08-*.md` | This report, the runbook, and a history note on the older audit |

No schema, dataset, baseline or CI file changed.

## 5. Test evidence

| Check | Result at `6e9ff5e` |
|---|---|
| `ruff check .` | Pass |
| `validate_repo.py` | Pass: 25 schemas, registry `1.4.0`, `approval` `1.4.0`, `evaluation-report` `1.1.0` |
| `pytest -q` | 305 passed (209 at `e4a31f6`) |
| `run_memory_eval.py` | 22 of 22, 8 of 8 gates, no regression, report hash `fc126cab977d8a91` |
| CI, Ubuntu and Windows | [Pass](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/actions/runs/51233301860) |
| Removing each new safeguard, 51 cases | A test fails each time. The cases are listed below. The script that does this is not in the repository |

**Safeguards removed one at a time:** `token-not-current`, `no-own-lease-match`, `borrow-lease`, `lease-check-and-window`, `token-lease-mismatch`, `high-water`, `no-window`, `no-close-write`, `no-close-delete`, `no-window-delete`, `delete-unfenced`, `no-send-mutex`, `oserror-raw`, `unbound-executor`, `timeout-unknown`, `governed-no-lease`, `governed-own-lock`, `renew-shortens`, `dead-pid-window`, `external-close`, `external-window-shortens`, `nested-hides-loss`, `nested-not-reused`, `unreadable-is-empty`, `damaged-counter`, `lock-key-path`, `coordinator-untracked`, `rollback-no-retry`, `audit-uses-lease`, `append-overwrites`, `append-any-path`, `close-oserror`, `governed-untracked`, `send-mutex-not-reentrant`, `forget-only-own-thread`, `late-heartbeat`, `refused-release-forgets`, `refused-window-stays`, `damaged-lock-early`, `bad-utf8-raises`, `fork-keeps-lease`, `fork-keeps-mutex`, `bad-expiry-is-expired`, `same-id-two-services`, `heartbeat-unavailable`, `lock-folder-raw`, `service-error-raw`, `wiki-unlocked`, `publish-unlocked`, `merge-unlocked`, `apply-unlocked`. One lease check is doubled on purpose, so `lease-check-and-window` removes both.

Earlier documents and the PR text quoted 149 and 182 tests, registry `1.3.0`, `approval` `1.3.0` and hash `0f5a151ce7ee09e7`. Those belong to older commits.

Evaluation metrics: `P@5=0.8402`, `R@10=1.0`, `MRR=1.0`, `nDCG@10=0.9964`. Latency is measured in memory and says nothing about live Drive.

## 6. Issue traceability

"Shown" means shown by code and synthetic tests. It is not acceptance.

### [#20](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/20) MEM-06: learning pipeline

| Criterion | State | Evidence |
|---|---|---|
| Observation schema and promotion workflow versioned | Shown | `observation` and `promotion-proposal` in `schema-versions.yaml`; `test_schema_registry.py` |
| Low-confidence or unsupported observations stay candidates | Shown | `test_low_confidence_and_unsupported_observations_stay_candidates` |
| Approval gates apply to material changes | Shown | `test_material_observation_requires_owner_hash_bound_approval_and_blocks_replay` |
| Duplicate and conflict checks before promotion | Shown | `test_duplicate_and_conflict_checks_run_before_promotion`, `test_conflict_is_rechecked_at_promotion` |
| Rejected, approved and deferred tested with provenance | Shown | `test_approved_rejected_and_deferred_lifecycle_preserves_provenance` |

### [#21](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/21) MEM-07: evaluation

| Criterion | State | Evidence |
|---|---|---|
| Dataset and scoring method documented | Shown | Runbook section 2, `memory_eval_v1.json` |
| Baseline and later results reproducible | Shown | `test_golden_dataset_valid_and_reproducible_zero_regression` |
| Attribution, temporal and permission tests pass | Shown, synthetic | Evaluation gates above |
| No unapproved regression | Shown | `test_temporal_first_id_regression_is_caught_by_baseline_comparator` |
| Report records result, evidence, limits and owners | Shown | This report |
| Scope: dataset is *owner-reviewed* | **Owed by the owner** | `owner_reviewed: false` |

### [#22](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/22) MEM-08: consistency and governance

| Criterion | State | Evidence |
|---|---|---|
| Consistency rules documented and enforced in shared interfaces | Shown, with the limits in section 3 | `test_writer_fencing.py`, `test_cross_agent_consistency.py` |
| Conflicting and unauthorized writes rejected or routed | Shown | `test_unauthorized_stale_and_conflicting_writes_blocked_and_audited` |
| Audit identifies actor, record, source, time, decision | Shown | `test_memory_services_work_through_the_production_transport` |
| Multi-agent tests show consistent retrieval | Shown, synthetic | `test_multi_agent_write_bumps_epoch_invalidates_cache_and_enforces_handoff_rules` |
| Rollback restores the prior path without data loss | Shown, synthetic | `test_rollout_gates_and_zero_data_loss_rollback` |
| Owner approves pilot exit criteria before production | **Owed by the owner** | No approval recorded. The code refuses `production` without it |

## 7. Owed before production
- **Owner:** review the dataset; approve the pilot exit criteria.
- **Whoever deploys it:** name the writer host, choose a lock service if there is more than one host, and run a shadow evaluation against live Drive.
- **Known gap on this branch:** rollout, promotion and merge approvals are plain records without an owner signature. Only baseline approvals are signed. The later branch `claude/sys-11-integrity-gaps` adds signatures for owner-only actions.
