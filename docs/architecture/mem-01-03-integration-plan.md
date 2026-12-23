# MEM-01–MEM-03 Final Integration Plan (Issues #15, #16, #17)

> **Historical record.** The plan was carried out and merged in PR 23. Not current instructions. See the [system design](./system-overview.md).

- **Status:** Implemented on `feat/memory-architecture-mem-01-03` — Pending Owner Review & Merge Approval (Code Integration Only; Operational Acceptance Separate)
- **Date:** 2026-12-20
- **Repository:** `ahmedvirani010-art/Phonics-Planet-Agents-`
- **Target PR:** `feat/memory-architecture-mem-01-03` → `feat/cos-baseline` (single PR; merge strategy: **Create a merge commit**)
- **Issue Linking:** `Refs #15, #16, #17` (do **not** use `Closes`; issues close individually only when operational acceptance is met)
- **Related Issues:** [#15 MEM-01](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/15), [#16 MEM-02](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/16), [#17 MEM-03](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/17)

> [!IMPORTANT]
> **Code Integration vs. Operational Acceptance:** Merging this PR integrates the architecture documentation, service contracts, schemas, hardened services, and automated verification suite into `feat/cos-baseline`. It does **not** perform live Google Drive migrations, modify `01 - Business Constitution`, populate production Drive memory, or automatically close Issues `#15`, `#16`, or `#17`.

---

## 1. Revised Integration Plan

### 1.1 Verified Repository Baseline (Evidence-Backed)

Branch `feat/memory-architecture-mem-01-03` (commit `2f18337`) is 1 commit ahead and 0 commits behind `feat/cos-baseline` (`4c37b6a`), touching 21 files. No open PRs exist.

| Capability Area | Currently Implemented in Repo (Evidence) | Missing / Deficient (Confirmed Gaps) | Proposed Change in This Plan |
|---|---|---|---|
| **MEM-01 Inventory & ADR** | `docs/architecture/mem-01-current-state-inventory.md`, `docs/architecture/adr-0001-memory-architecture.md`, `docs/architecture/system-overview.md` | ADR-0001 lacks mandatory ADK-inspired session/task-state/long-term separation; `01 - Business Constitution` has 0 direct items in Drive | Add ADK separation & lifecycle/promotion boundaries to ADR-0001 before any code edits; keep live Drive gaps explicitly flagged |
| **Actor Identity & Auth** | `core/execution_context.py` (`ExecutionContext`), `services/governance_service.py` (default-deny allowlist) | `ExecutionContext` is caller-constructible with no authentication proof; callers can self-assert `agent_id="owner"` or privileged roles; `GraphMemoryService` write methods do not enforce `GovernanceService` | Introduce trusted `AuthenticatedActor` / runtime-minted signed/verified `ActorPrincipal` separated from `GovernanceService` authorization; forbid raw string self-assertion on privileged paths |
| **Approval Integrity** | `services/approval_service.py` (schema, `approved_by`, `scope`, `target_record_id`, `target_record_version`, `expires_at`), `schemas/approval.schema.json` | No canonical payload hash binding, no merge `surviving_entity_id`/`candidate_entity_ids` binding, no single-use replay protection, no automatic invalidation on material proposal edits; `apply_approved_merge()` trusts a raw `reviewer` string | Extend `approval.schema.json` + `ApprovalService` with canonical SHA-256 proposal digest, merge target binding, consumed-approval replay ledger, and material-change invalidation |
| **Merge Integrity & Locking** | `GraphMemoryService.propose_merge()` & `apply_approved_merge()` (`services/graph_memory_service.py`) | No exclusive lock, no concurrency guard, no `execution_id`, no append-only execution log, no checkpoint/resume protocol, no post-merge integrity verifier | Add lock lease per merge target set, `execution_id`, append-only merge execution log, `approved -> in_progress -> applied` checkpointed resumable state machine, and post-merge graph invariant checks |
| **Classification Governance** | `MemoryTaxonomy.most_restrictive()` & `can_agent_read()` (`services/memory_taxonomy.py`), classification on `PAGE-*`, `ENT-*`, `REL-*` | `MemoryService.get_context()` skips classification check when `classification` is absent (fail-open); no explicit inheritance rule across multi-source summaries, historical versions, or caches | Fail closed on missing/invalid classification everywhere; enforce monotonic `max(classification)` inheritance across multi-source pages, edges, summaries, historical versions, and cache entries |
| **Wiki Source Authenticity & Publication** | `KnowledgeWikiService.compile_sources()` (`services/knowledge_wiki_service.py`) | Accepts caller-supplied `source_payload`, `source_version`, and `classification`; defaults to `auto_publish=True` | Verify source existence, ID, version, and persisted classification via `DriveTransport`; fail closed on mismatch/missing; default `auto_publish=False` (staging-first) with governed `publish_proposed_page()` |
| **Unified Retrieval Contract** | `MemoryService.get_context()` (`services/memory_service.py`), `KnowledgeWikiService.search_knowledge()`, `GraphMemoryService.get_relationships()` | No common retrieval orchestration contract covering `04 - Episodic Memory`, `TASK-*` records, compiled wiki, knowledge graph, and relationships under one permission/provenance envelope | Define `RetrievalRequest` / `RetrievalResponse` orchestration contract on `MemoryService` (preserving backward-compatible `get_context()` signature) spanning wiki, graph, relationships, episodic memory, and task/initiative state |
| **Shared Provenance Model** | `schemas/provenance.schema.json` (`claim_provenance`, `source_locator`, `derivation_type`) | Used by `knowledge-page` and optionally by `entity`/`relationship`, but not uniformly required/normalized across all derived memory artifacts & retrieval responses | Standardize a shared provenance envelope (`source_record_id`, `drive_locator`, `source_version`, `content_fingerprint`, `derivation_type`, `validation_status`, `confidence`, `recorded_at`, `valid_from`/`valid_to`) across wiki, graph, and retrieval outputs |
| **Bitemporal Integrity** | `GraphMemoryService._select_bitemporal_version()`, `intervals_overlap()`, `get_history()` | Needs formal specification and tests for backdated corrections, late-arriving evidence vs. existing validity intervals, multi-version supersession chains, and historical classification preservation | Specify exact bitemporal semantics for late-arriving facts, backdated corrections, overlapping vs. adjacent `[from, to)` spans, supersession chains, and historical point-in-time reconstruction |
| **Cache Governance** | `services/validation_service.py` caches schemas (`lru_cache`); no data/retrieval cache exists yet | No cache contract exists for retrieval/compiled lookups; future caching risks cross-agent classification leaks and stale reads after merges or source updates | Define classification-aware & principal-scoped cache key contract (`(principal_clearance, agent_id, query_hash, as_of, taxonomy_version)`), no-cache policy for `owner_only` unless explicitly scoped, and mandatory invalidation hooks on source updates, classification upgrades, and merges |
| **Schema Versioning & Migration** | `schemas/*.schema.json` (16 schemas, semver `1.0.0`), `governance/change-control.md` | No explicit migration/compatibility adapter or backup/restore verification script/contract for legacy `KB-*` records lacking `classification` | Define additive `1.x` minor-version compatibility rules, explicit legacy quarantine/default-deny policy, reversible backup/restore snapshot verification, and zero auto-migration of live Drive records |

---

### 1.2 Detailed Technical Specifications for the 10 Architecture Requirements

#### 1. Trusted Actor Identity (Authentication vs. Authorization)
- **Separation of concerns:**
  - **Authentication** establishes *who* the caller is via a runtime-issued `ActorPrincipal` (minted by a trusted `ActorAuthenticator` bound to an HMAC/token or runtime session registry — never accepted as a raw `agent_id: str` or `reviewer: str` for privileged operations).
  - **Authorization** checks *what* the authenticated `ActorPrincipal` may do via `GovernanceService.authorize(principal, action, resource=...)`.
- **Anti-spoofing invariant:** Direct construction of privileged principals (`owner`, `agent-chief-of-staff`) from untrusted caller strings is rejected. `ExecutionContext` carries the verified `ActorPrincipal` (or an opaque verified token); `GovernanceService` rejects unauthenticated or tampered principals with `GovernanceViolationError`.
- **Backward compatibility:** Read-only legacy callers passing `agent_id: str` can be routed through an explicit adapter in test/development mode that never elevates privilege above `internal` read-only unless backed by an authenticated principal.

#### 2. Approval Integrity & Replay Protection
- **Extended `approval.schema.json` (additive minor version `1.1.0`):**
  - `target_payload_hash`: canonical SHA-256 hex digest of the exact target proposal payload (e.g., `MRG-*` surviving ID, sorted `candidate_entity_ids`, `rationale`, `impact_analysis`, `record_version`).
  - `binding_metadata`: optional structured binding object (`surviving_entity_id`, `candidate_entity_ids` for `entity_merge`; `page_id`, `source_fingerprints` for `wiki_publish`).
  - `consumed_at` / `consumed_by_execution_id`: populated atomically upon single-use execution (or tracked in an append-only `05 - Decisions and Approvals/Consumed Approvals/` ledger).
- **Verification invariants in `ApprovalService.verify_approval()`:**
  1. Valid schema, `status == "approved"`, non-expired (`now < expires_at`), authorized `approved_by`.
  2. Exact match on `target_record_id`, `target_record_version`, `target_payload_hash`, and `binding_metadata`.
  3. **Replay protection:** Reject any `APR-*` ID already recorded in the consumed-approval ledger (unless resuming the exact same `execution_id` of an interrupted `in_progress` merge).
  4. **Material-change invalidation:** Any mutation to a `MRG-*` proposal increments `record_version` and changes `target_payload_hash`, automatically invalidating prior approvals.

#### 3. Merge Integrity, Exclusive Locking & Recovery
- **Exclusive locking:** Before transitioning a merge proposal from `approved` → `in_progress`, acquire a lease lock file under `07 - Agent Working Memory/Locks/merge-<sorted-entity-ids-hash>.lock.json` containing `execution_id`, `acquired_by`, `acquired_at`, and `expires_at`. Reject concurrent overlapping merges with `ConcurrencyConflictError`.
- **Execution ID & append-only log:** Every merge attempt mints a unique `execution_id` (`MEXEC-<uuid>`) and appends immutable step events (`lock_acquired`, `approval_verified`, `candidate_merged`, `surviving_updated`, `edge_repointed`, `integrity_verified`, `completed` / `failed`) to `07 - Agent Working Memory/Merge Logs/<proposal_id>/<execution_id>.json`.
- **Checkpoint & idempotent resume:**
  - Persist pre-merge snapshots of surviving entity, all candidates, and all affected relationships before the first mutation.
  - Each step is idempotent: resuming an `in_progress` merge with the same `execution_id` skips already-merged candidates and already-repointed edges.
- **Post-merge integrity verification:** Before marking `status = "applied"` and releasing the lock, verify:
  - Every candidate has `status == "merged"` and `merged_into == surviving_entity_id`.
  - Surviving entity contains all candidate names/aliases, `redirect_from` IDs, and `most_restrictive` classification.
  - Zero active relationships still point to any merged candidate ID.
  - Lock is released only after verification passes (or on explicit rollback).

#### 4. Classification Governance
- **Closed-world classification set:** `public < internal < restricted < owner_only` (defined in `schemas/memory-taxonomy.yaml`). Missing, `None`, or unknown classifications **fail closed** (denied on read, rejected on write/compile).
- **Consistent inheritance rules:**
  - **Multi-source compiled wiki pages:** `classification = most_restrictive(all persisted source classifications + prior page classification)`.
  - **Graph relationships:** `classification = most_restrictive(source_entity.classification, target_entity.classification, edge.classification)`.
  - **Summaries & derived claims:** Inherit the most restrictive classification of all contributing sources; never downgraded without an owner-approved declassification record.
  - **Historical versions:** Each historical version retains at least its recorded classification, and if a source or entity is **upgraded** to a higher classification (e.g., `internal` → `restricted`), retrieval applies `max(version.classification, current_record.classification)` so historical queries cannot leak newly restricted facts.
  - **Cached results:** Cache entries store their effective classification and are never served to a principal with lower clearance.

#### 5. Unified Retrieval Orchestration Contract
Define a single typed retrieval contract on `MemoryService` (`retrieve_context(request: RetrievalRequest, principal: ActorPrincipal) -> RetrievalResponse`) while keeping `get_context(...)` as a backward-compatible wrapper:
- **Covered memory layers:**
  1. **Compiled Wiki (`02 - Shared Business Knowledge/Compiled Wiki/`)** — `PAGE-*` search & direct lookup.
  2. **Knowledge Graph (`02 - Shared Business Knowledge/Knowledge Graph/`)** — `ENT-*` entities & `REL-*` bounded traversal (`depth` default `1`, max `3`).
  3. **Episodic Memory (`04 - Episodic Memory/`)** — recent scoped `HOF-*` handoffs and session summaries filtered by `initiative_id` / `task_id` and classification.
  4. **Task & Initiative State (`03 - Active Initiatives/`)** — `INIT-*` and `TASK-*` records.
  5. **Legacy Shared Knowledge (`02 - Shared Business Knowledge/`)** — classified `KB-*` records (fail-closed if unclassified).
- **Uniform response guarantees:** Every returned item carries `record_id`, `layer`, `classification`, `validation_status`, `temporal_status`, and `provenance` citations; restricted items are omitted with zero existence/count leakage; excluded by default if `disputed`, `expired`, `superseded`, `unverified`, or `proposed`/`unapproved`.

#### 6. Shared Provenance & Derivation Model
- Consolidate all derived artifacts (wiki claims, graph entities, graph edges, episodic summaries) onto `schemas/provenance.schema.json` (`$defs/claim_provenance` and `$defs/source_locator`).
- **Mandatory fields on every derived claim/edge:** `source_record_id`, `drive_locator`, `source_version`, `content_fingerprint`, `derivation_type` (`verbatim | normalized | summarized | inferred | model_generated`), `validation_status`, `confidence`, `recorded_at`, and optional `valid_from`/`valid_to`.
- **Non-promotion invariant:** `inferred` and `model_generated` derivations can never carry `validated` or `authoritative` status without a verified `reviewer` and governance promotion gate.

#### 7. Bitemporal Integrity Semantics
- **Intervals:** Strictly half-open `[from, to)` in UTC ISO-8601; `to = None` means currently open; `to <= from` is rejected with `TemporalValidationError`.
- **Late-arriving evidence:** Permitted (`valid_from < recorded_from`). `known_at` before `recorded_from` must **not** return the late-arriving fact; `known_at >= recorded_from` with `valid_at >= valid_from` returns it.
- **Backdated corrections:** Closing a previously recorded version sets `recorded_to = correction_time` and appends version `N+1` with `recorded_from = correction_time` and corrected `valid_from`/`valid_to`. Historical `known_at` queries before `correction_time` reconstruct the pre-correction belief; current queries reflect the correction.
- **Overlapping validity periods:** For `many_to_one`, `one_to_many`, and `one_to_one` relationships, overlapping `[valid_from, valid_to)` spans are rejected (`GraphIntegrityError`), while adjacent half-open spans `[t0, t1)` and `[t1, t2)` are valid.
- **Supersession chains:** `A <- supersedes - B <- supersedes - C` preserves all versions in `get_history()`; default current retrieval excludes superseded records while `include_review_items=True` or historical `valid_at`/`known_at` queries can inspect them.

#### 8. Cache Governance
- **Interface:** Introduce an optional, classification-aware `MemoryCache` abstraction (in-memory bounded LRU for runtime/testing; disabled or strict-TTL in production).
- **Permission-aware cache keys:** Every cache key MUST include `(principal.agent_id, principal.max_classification, operation, canonical_query_hash, as_of, valid_at, epoch_token)`. Two principals with different clearances or identities never share a cache slot.
- **Restricted/owner_only policy:** `owner_only` records are **never** cached across requests.
- **Mandatory invalidation:** Bump `epoch_token` / purge affected keys synchronously on:
  - Any source record write or wiki compilation run.
  - Any classification change (upgrade or approved declassification).
  - Any entity update, relationship mutation, supersession, or merge execution.

#### 9. Schema Versioning, Legacy Compatibility, Migration & Rollback
- **Versioning policy:** Semantic versioning (`MAJOR.MINOR.PATCH`). All additions in this PR (`approval.schema.json` `1.1.0`, `knowledge.schema.json` optional `classification`, new MEM-02/03 `1.0.0` schemas) are **backward-compatible minor/additive changes** to schema validation.
- **Legacy `KB-*` compatibility:** Existing `KB-*` records without `classification` still validate against `knowledge.schema.json` (no sudden schema breakage), **but fail closed during retrieval** until classified via a governed, owner-approved classification backfill.
- **Reversible migration & rollback:**
  - Derived folders (`Compiled Wiki/`, `Knowledge Graph/`) are strictly additive and never overwrite authoritative source layers.
  - Provide a deterministic snapshot backup/restore utility (`backup_derived_memory` / `restore_derived_memory`) verified in integration tests.
  - Live Google Drive records are **never** auto-migrated on code deploy; migration requires a separate owner-approved runbook execution.

#### 10. Expanded Testing Strategy
Covered in full in **Section 4 (Expanded Verification Matrix)** below.

---

## 2. Updated Implementation Sequence (Contract-First)

Execution is strictly ordered so architecture and service contracts are frozen and agreed **before** application code changes begin:

| Phase | Gate / Deliverable | Dependencies | Code Modified? |
|---|---|---|---|
| **Phase A — Contract & Architecture Freeze** | 1. Owner approves this integration plan & Owner Decisions (Section 3.1).<br>2. Update `docs/architecture/adr-0001-memory-architecture.md` (mandatory ADK separation) and `docs/architecture/mem-01-current-state-inventory.md` (verified vs. pending Drive status).<br>3. Freeze schemas (`approval.schema.json` `1.1.0`, `knowledge.schema.json`, `merge-proposal.schema.json`, `provenance.schema.json`) and Python service interfaces (`ActorPrincipal`, `RetrievalRequest`/`RetrievalResponse`, `MemoryCache`). | None | Docs & schema contracts only |
| **Phase B — P0 Security Foundation** | 1. Implement `ActorPrincipal` & `ActorAuthenticator` (`core/execution_context.py` + `services/governance_service.py`).<br>2. Harden `ApprovalService` with canonical payload hash, merge target binding, replay ledger, and invalidation.<br>3. Enforce fail-closed classification in `MemoryService.get_context()` and historical classification monotonicity.<br>4. Enforce Drive-verified source authenticity in `KnowledgeWikiService.compile_sources()`.<br>5. Enforce authenticated `GovernanceService` + classification checks on all `GraphMemoryService` mutations. | Phase A approved | Yes |
| **Phase C — P1 Reliability, Retrieval & Cache** | 1. Switch `KnowledgeWikiService` to staging-by-default (`auto_publish=False`) + governed `publish_proposed_page()`.<br>2. Implement exclusive merge locks, `execution_id`, append-only merge logs, checkpointed resume, and post-merge integrity verifier.<br>3. Implement unified `retrieve_context()` covering wiki, graph, relationships, episodic memory, and task/initiative state.<br>4. Implement classification-aware `MemoryCache` with mandatory invalidation hooks and backup/restore verification helpers. | Phase B complete | Yes |
| **Phase D — Full Verification & Evidence** | 1. Implement all tests in Section 4 (security, adversarial, concurrency, fault-injection, bitemporal, cache, regression).<br>2. Run `validate_repo.py`, `ruff check .`, and `pytest -v`; archive reproducible test log. | Phase C complete | Tests only |
| **Phase E — Single PR Integration** | 1. Push final commits to `origin/feat/memory-architecture-mem-01-03`.<br>2. Open **one PR** targeting `feat/cos-baseline` with `Refs #15, #16, #17`, scope boundaries, traceability matrix, and attached test log.<br>3. Owner reviews ADR-0001, security controls, and test evidence; merges via **Create a merge commit**. | Phase D green | No |
| **Phase F — Operational Acceptance (Post-PR)** | 1. Owner confirms `01 - Business Constitution` canonical Drive location and root HTML cleanup.<br>2. Run approved read-only live Drive corpus audit.<br>3. Close `#15`, `#16`, `#17` individually once each issue's operational acceptance criteria are satisfied. | Phase E merged | Separate owner-approved work |

---

## 3. Architecture and Security Decision Register

### 3.1 Owner Decisions (Require Explicit Business Owner Sign-Off)

| ID | Decision | Proposed Default | Impact if Changed |
|---|---|---|---|
| **OWN-01** | Approve ADR-0001 storage choice: versioned JSON + typed indexes in Google Drive (no paid graph DB, Mem0, Graphiti, or GCP migration) | Approve Drive JSON + `DriveTransport` | Requires new ADR & cost approval |
| **OWN-02** | Confirm canonical Drive location of `01 - Business Constitution` (0 direct items currently observed) and disposition of 12 root `phonics_planet_os*.html` files | Owner to confirm before live compilation | Blocks live MEM-01 sign-off & live Drive rollout |
| **OWN-03** | Approve staging-by-default wiki publication policy (`auto_publish=False`) and confirm which roles (`owner`, `agent-chief-of-staff`) may promote `proposed` → `active` | `owner` for `restricted`/`owner_only`; CoS for `public`/`internal` | Changes `publish_proposed_page()` authority matrix |
| **OWN-04** | Approve entity merge approval authority: Level 2 (`agent-chief-of-staff`) for `public`/`internal` entities vs. Level 3 (`owner` only) for `restricted`/`owner_only` entities | Tiered by max classification | If `owner`-only for all merges, tighten `ApprovalService` check |
| **OWN-05** | Approve retention & archive policy for superseded fact versions, merge execution logs, and consumed approval records | Append-only retention; CoS controlled archive to `99 - Archive`; permanent delete owner-only | Changes archive/cleanup runbook |
| **OWN-06** | Confirm legacy unclassified `KB-*` handling: fail closed on retrieval until classified via governed backfill | Fail closed (deny unclassified reads) | Any fail-open fallback weakens security posture |

### 3.2 Engineering Decisions (Technical Lead / Implementation Authority)

| ID | Decision | Rationale |
|---|---|---|
| **ENG-01** | Runtime-minted `ActorPrincipal` verified by HMAC/session token (separate from `GovernanceService` authorization) | Eliminates caller self-assertion of `owner` or privileged agent IDs without external IAM infrastructure |
| **ENG-02** | Canonical SHA-256 `target_payload_hash` + `binding_metadata` + consumed-approval ledger in `ApprovalService` | Prevents approval replay, parameter tampering, and stale-version reuse |
| **ENG-03** | Lease-based lock files + `execution_id` + append-only execution log + `in_progress` checkpoint resume for merges | Guarantees mutual exclusion and crash-safe recovery over Drive JSON transport without requiring a RDBMS |
| **ENG-04** | Monotonic historical classification enforcement (`max(version.classification, current.classification)`) | Prevents historical `known_at`/`valid_at` queries from leaking newly restricted facts |
| **ENG-05** | `RetrievalRequest`/`RetrievalResponse` on `MemoryService` with backward-compatible `get_context()` wrapper | Unifies wiki, graph, episodic memory, and task state without breaking existing callers |
| **ENG-06** | Principal-and-clearance-scoped cache keys with epoch invalidation and no cross-request caching of `owner_only` records | Prevents cross-agent cache poisoning and stale reads after source/classification/merge updates |
| **ENG-07** | Single PR (`feat/memory-architecture-mem-01-03` → `feat/cos-baseline`) merged via merge commit with `Refs #15, #16, #17` | Preserves atomic review of shared schemas/services and keeps issue closure tied to operational acceptance |

---

## 4. Expanded Verification Matrix

Every row below is a **required automated test** before PR creation; full output must be attached to the PR.

| Category | Test Case | Expected Behavior | Target Test File |
|---|---|---|---|
| **Security — Identity** | Self-asserted `agent_id="owner"` without verified `ActorPrincipal` | Rejected with `GovernanceViolationError` | `tests/security/test_memory_security.py` |
| **Security — Identity** | Tampered/expired `ActorPrincipal` token on graph write or wiki publish | Rejected with `GovernanceViolationError` | `tests/security/test_memory_security.py` |
| **Security — Classification** | Legacy `KB-*` without `classification` or with invalid classification in `get_context()` | Fails closed (excluded from results) | `tests/integration/test_memory_architecture_integration.py` |
| **Security — Classification** | Source classification upgraded (`internal` → `restricted`) in Drive | Derived wiki page & historical reads inherit `restricted`; specialist denied | `tests/unit/test_knowledge_wiki_service.py` |
| **Security — Graph Auth** | Unauthorized specialist attempts `create_entity` / `update_entity` | Denied by `GovernanceService` | `tests/unit/test_graph_memory_service.py` |
| **Security — Graph Auth** | Agent attempts `create_relationship` referencing a `restricted`/`owner_only` entity | Denied; no edge created, no existence leaked | `tests/unit/test_graph_memory_service.py` |
| **Security — Approvals** | Forged `reviewer="owner"` or missing/expired/wrong-scope `APR-*` on merge | Rejected by `ApprovalService` | `tests/security/test_memory_security.py` |
| **Security — Approvals** | Replaying an already-consumed `APR-*` on a second merge | Rejected by replay protection | `tests/security/test_memory_security.py` |
| **Security — Approvals** | Modifying `MRG-*` candidate list or rationale after approval | `target_payload_hash` mismatch invalidates approval | `tests/security/test_memory_security.py` |
| **Adversarial — Wiki** | Fabricated source (missing in Drive) or stale `source_version` passed to `compile_sources()` | Rejected; no page created or published | `tests/unit/test_knowledge_wiki_service.py` |
| **Adversarial — Wiki** | Caller passes downgraded `classification="public"` for a `restricted` Drive source | Persisted `restricted` classification enforced; unauthorized compiler rejected | `tests/unit/test_knowledge_wiki_service.py` |
| **Adversarial — Wiki** | Unapproved/staged `PAGE-*` queried via `search_knowledge()`, `get_knowledge_page()`, or `get_context()` | Never returned in ordinary retrieval | `tests/unit/test_knowledge_wiki_service.py` |
| **Adversarial — Graph** | Multi-hop traversal (`depth=2..3`) across public → restricted → public bridge | Restricted node & incident edges omitted; zero count/name leakage | `tests/unit/test_graph_memory_service.py` |
| **Concurrency** | Two concurrent merges touching overlapping entities | Second merge fails fast with `ConcurrencyConflictError` (lock held) | `tests/unit/test_graph_memory_service.py` |
| **Fault Injection** | Transport failure mid-merge (after 1st candidate merged, before edge repointing) | Proposal remains `in_progress` with execution log; resume with same `execution_id` completes cleanly with zero duplicates or dangling edges | `tests/unit/test_graph_memory_service.py` |
| **Fault Injection** | Transport failure mid-wiki-compilation | Retry skips unchanged pages and compiles remaining pages idempotently | `tests/unit/test_knowledge_wiki_service.py` |
| **Bitemporal** | Late-arriving fact (`valid_from < recorded_from`) queried at `known_at < recorded_from` vs. `known_at >= recorded_from` | Absent before `recorded_from`; present after `recorded_from` | `tests/unit/test_graph_memory_service.py` |
| **Bitemporal** | Backdated correction & multi-step supersession chain (`A <- B <- C`) | `known_at` reconstructs pre-correction state; `valid_at` returns correct interval; superseded excluded by default | `tests/unit/test_graph_memory_service.py` |
| **Bitemporal** | Adjacent `[t0, t1)` + `[t1, t2)` vs. overlapping `[t0, t2)` + `[t1, t3)` on `many_to_one` edge | Adjacent allowed; overlapping rejected | `tests/unit/test_graph_memory_service.py` |
| **Cache Governance** | CoS caches `restricted` query; specialist executes identical query | Cache miss / separate key; specialist never receives CoS cached payload | `tests/security/test_memory_security.py` |
| **Cache Governance** | Source update, classification upgrade, or merge completes | Affected cache entries immediately invalidated; subsequent read reflects updated state | `tests/integration/test_memory_architecture_integration.py` |
| **Unified Retrieval & Regression** | `retrieve_context()` across wiki + graph + episodic (`04`) + tasks (`03`) + legacy `KB-*` | Returns bounded, provenance-cited, permission-filtered package; legacy `get_context()` callers remain backward-compatible for classified records | `tests/integration/test_memory_architecture_integration.py` |
| **Migration & Rollback** | Backup derived wiki/graph prefixes, mutate/corrupt derived state, restore snapshot | Exact state restored; authoritative source layers untouched throughout | `tests/integration/test_memory_architecture_integration.py` |
| **Repository & Lint** | `python3 scripts/validation/validate_repo.py` & `ruff check .` | 0 validation errors, 0 lint errors, 0 secrets | CI / local command |

---

## 5. Risk, Dependency, and Breaking-Change Register

| ID | Type | Description | Severity | Mitigation |
|---|---|---|---|---|
| **DEP-01** | Dependency | Existing `tests/integration/test_memory_service.py` and `tests/fixtures/records.py` use legacy `KB-000001` without `classification` | Medium | Add `"classification": "internal"` to synthetic `KB-000001` fixture; add separate explicit test proving unclassified `KB-*` fails closed |
| **DEP-02** | Dependency | Existing unit tests call `GraphMemoryService` writes without an `ActorPrincipal` and `apply_approved_merge()` with `reviewer="owner"` | High | Update test harnesses in Phase D to mint authenticated principals via `ActorAuthenticator` and persist real `APR-*` records |
| **BRK-01** | Breaking Change (Internal API) | `KnowledgeWikiService.compile_sources()` defaults to `auto_publish=False` and requires source records to exist in `DriveTransport` | High | Document clearly in PR description; update synthetic tests to seed source records in `InMemoryTestDriveTransport` and either publish via `publish_proposed_page()` or pass explicit authorized policy |
| **BRK-02** | Breaking Change (Internal API) | `GraphMemoryService` write methods require an authenticated `ActorPrincipal` and `apply_approved_merge()` requires a persisted `approval_id` | High | Necessary to eliminate P0 self-assertion & forged-approval vulnerabilities; no external production callers exist yet |
| **RSK-01** | Migration Risk | Live Google Drive `KB-*` records may lack `classification`, causing fail-closed denials once connected to live Drive | High | Keep live Drive rollout out of this PR; run an owner-approved read-only audit + classification backfill before enabling live retrieval |
| **RSK-02** | Operational Risk | `01 - Business Constitution` currently shows 0 direct items in live Drive | High | Flagged as open owner gate (`OWN-02`); blocks closing Issue `#15` and blocks live compilation |
| **RSK-03** | Concurrency Risk | Drive CLI transport does not provide native atomic compare-and-swap locks | Medium | Lease lock files + optimistic `record_version` checks + idempotent checkpointed resume; single-writer serialization documented for Phase 1 |
| **RSK-04** | Scope Creep Risk | Pull in MEM-04 (`#18`)–MEM-08 (`#22`) storage/embedding/learning work prematurely | Low | Strictly limit this PR to MEM-01–MEM-03 contracts, security/reliability fixes, and Drive JSON transport |

---

## 6. Acceptance-Criteria Traceability Matrix & Final PR Checklist

### 6.1 Acceptance-Criteria Traceability Matrix (Issues #15, #16, #17)

| Issue | Acceptance Criterion | Implementation Target | Verification Test | Status After This PR |
|---|---|---|---|---|
| **#15** | Current-state data-flow & component inventory with repo/file references | `docs/architecture/mem-01-current-state-inventory.md` | Manual review + `validate_repo.py` | Code-ready; recursive Drive counts pending owner audit |
| **#15** | Target architecture, ADR (incl. ADK separation, no paid Mem0/Graphiti/GCP), migration boundaries | `docs/architecture/adr-0001-memory-architecture.md` | Manual review | Pending **OWN-01** sign-off |
| **#15** | Source-of-truth, conflict-resolution, access boundaries & prohibited locations documented | `mem-01-current-state-inventory.md`, `memory-taxonomy.yaml` | `validate_repo.py` + security tests | Code-ready; `01 - Business Constitution` pending **OWN-02** |
| **#15** | Owner approves architecture before production rollout | PR review + decision record | Owner approval | Pending Owner action |
| **#16** | Wiki taxonomy, 7 page templates, schema, naming/ID conventions | `memory-taxonomy.yaml`, `knowledge-page.schema.json`, `wiki-page-templates.md` | `test_schemas.py`, `test_knowledge_wiki_service.py` | Complete in PR |
| **#16** | Every compiled claim traced to verified Drive source; derived vs. source distinguished | `provenance.schema.json`, `knowledge_wiki_service.py` | `test_knowledge_wiki_service.py` (authenticity + provenance) | Complete in PR |
| **#16** | Updates never overwrite sources; stale/conflicting pages staged & flagged | `knowledge_wiki_service.py` (staging-by-default) | `test_knowledge_wiki_service.py` (update, conflict, missing source, recovery) | Complete in PR |
| **#17** | Versioned entity/relationship schemas & controlled vocabulary | `entity.schema.json`, `relationship.schema.json`, `merge-proposal.schema.json`, `memory-taxonomy.yaml` | `test_schemas.py` | Complete in PR |
| **#17** | Stable canonical entity IDs across rename, update, handoff & governed merge | `graph_memory_service.py`, `approval_service.py` | `test_graph_memory_service.py`, `test_memory_security.py` | Complete in PR |
| **#17** | Separate valid-time & recorded-time; superseded queryable & excluded from current | `graph_memory_service.py`, `memory_taxonomy.py` | `test_graph_memory_service.py` (bitemporal + overlap + supersession) | Complete in PR |
| **#17** | Permission-filtered traversal, locks, resume recovery & cache governance | `graph_memory_service.py`, `memory_service.py` | `test_memory_security.py`, `test_memory_architecture_integration.py` | Complete in PR |

### 6.2 Final PR Acceptance Checklist

- [ ] **Phase A complete:** Owner approves this plan (`OWN-01`–`OWN-06` decisions recorded); ADR-0001 includes mandatory ADK session/task-state/long-term separation.
- [ ] **P0 security blockers resolved:** Authenticated `ActorPrincipal`, fail-closed classification, Drive-verified wiki source authenticity, `GovernanceService`-enforced graph writes, and hash/target/replay-bound `ApprovalService` merge verification.
- [ ] **P1 reliability blockers resolved:** Staging-by-default wiki publication (`auto_publish=False`), exclusive merge locks, `execution_id`, append-only merge logs, checkpointed resume, post-merge integrity verification, unified retrieval contract, and classification-aware cache governance.
- [ ] **Full verification green:** `validate_repo.py`, `ruff check .`, and full `pytest -v` (including all 24 verification matrix cases) pass on the final pushed commit, with reproducible output attached to the PR.
- [ ] **Single PR opened cleanly:** `feat/memory-architecture-mem-01-03` → `feat/cos-baseline`, using `Refs #15, #16, #17`, with explicit Included vs. Not Included scope boundaries and traceability table.
- [ ] **No unauthorized side effects:** Zero live Google Drive modifications, zero secrets/PII in GitHub, no automatic merge, and no automatic issue closure.
