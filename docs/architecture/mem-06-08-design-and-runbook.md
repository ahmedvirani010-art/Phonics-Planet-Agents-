# MEM-06, MEM-07 & MEM-08 — Design & Operational Runbook

- **Issues:** [#20 MEM-06](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/20), [#21 MEM-07](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/21), [#22 MEM-08](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/22)
- **Prerequisite:** PR #23 (MEM-01–03) and PR #24 (MEM-04–05)
- **Schemas:** 25 Draft 2020-12 schemas registered in [`schemas/schema-versions.yaml`](../../schemas/schema-versions.yaml) (registry `1.3.0`).

## 1. MEM-06 — Learning & Observation Capture Pipeline
- **Service:** [`services/observation_learning_service.py`](../../services/observation_learning_service.py) (`ObservationLearningService`)
- **Schemas:** `observation.schema.json` (`OBS-*`), `promotion-proposal.schema.json` (`PRM-*`)
- **Flow:**
  1. `capture_observation()` stores transient, non-authoritative `OBS-*` records under `06 - Performance and Learning/Observations/` after prompt-injection screening, secret redaction, and monotonic classification inheritance.
  2. `evaluate_candidate()` runs duplicate detection and polarity/numeric contradiction checks against durable memory (`CNF-*` emitted on conflict). Low-confidence (`< 0.70`), unsupported (no `evidence_refs`), or `unresolved_question` items remain `candidate` and are excluded from ordinary retrieval.
  3. Eligible observations are staged as hash-bound `PRM-*` proposals in `11 - Staging and Review/Observation Promotions/`.
  4. `review_promotion()` enforces Level 2 (`agent-chief-of-staff`) for routine `public`/`internal` updates and Level 3 (`owner` + single-use hash-bound `APR-*`, scope `observation_promotion`) for material business rules, strategy/governance, protected layers, or `restricted`/`owner_only` records. Rejected and deferred records retain full provenance.
  5. `promote_approved_proposal()` writes `KB-*` (or `CHG-*` for protected layers — never mutating `01 - Business Constitution/` directly) with complete claim-level provenance.

## 2. MEM-07 — Retrieval Evaluation & Regression Suite
- **Engine:** [`services/memory_evaluation_suite.py`](../../services/memory_evaluation_suite.py)
- **CLI:** [`scripts/evaluation/run_memory_eval.py`](../../scripts/evaluation/run_memory_eval.py)
- **Dataset:** [`tests/evaluation/datasets/memory_eval_v1.json`](../../tests/evaluation/datasets/memory_eval_v1.json) (100% synthetic, composite keys `(case_id, role, as_of, valid_at)`)
- **Baseline:** [`tests/evaluation/baselines/memory_eval_baseline_v1.json`](../../tests/evaluation/baselines/memory_eval_baseline_v1.json)
- **Hard Release Gates:** zero unauthorized retrieval, zero excluded leaks, 100% temporal accuracy, 100% provenance completeness, 100% conflict detection accuracy, 100% context budget compliance, 100% abstention accuracy, and zero unapproved regressions against baseline.
- **Baseline Update Policy:** Only run `--update-baseline` when an intentional change is reviewed and documented.

## 3. MEM-08 — Cross-Agent Consistency, Audit & Controlled Rollout
- **Services:** `services/canonical_registry.py`, `services/consistency_service.py`, `services/rollout_controller.py`, extended `services/handoff_service.py`, `services/memory_audit.py`, and `services/memory_backup.py`.
- **Canonical IDs:** Defined centrally in [`schemas/memory-taxonomy.yaml`](../../schemas/memory-taxonomy.yaml) under `canonical_id_prefixes`. `ENT-*` merges redirect transparently; unauthorized records return opaque `NOT_FOUND_OR_UNAUTHORIZED`.
- **Consistency Epoch:** Shared `10 - Governance/Memory-Epoch.json` incremented on governed writes; stale-epoch writes raise `StaleContextError` and invalidate `MemoryCache`.
- **Rollout Phases:** `legacy -> shadow -> pilot -> production` (and `<any> -> rolled_back`).
- **Pilot Exit Criteria (Owner Approval Required for `pilot -> production`):**
  - Clean `reconcile_memory_state()` (0 unclassified KB records, 0 dangling edges, 0 open conflicts)
  - Passing MEM-07 evaluation report (`all_gates_passed == True`)
  - Owner `APR-*` record (`scope="memory_rollout"`, `approved_by="owner"`) bound to `evaluation_report_hash`
- **Rollback Procedure:** `RolloutController.rollback()` restores derived prefixes from snapshot, switches `active_retrieval_mode` back to `legacy`, verifies `compute_authoritative_checksum()` is unchanged (zero authoritative data loss), preserves all `AUD-*` records, and logs a `rolled_back` audit event.
