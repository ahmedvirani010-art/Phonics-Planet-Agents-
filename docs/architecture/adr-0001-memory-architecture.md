# ADR-0001: Incremental Derived Wiki & Bitemporal Graph Memory over Google Drive

- **Status:** Accepted by the business owner on 2026-12-22. Recorded after the code merged in PR 23; the approval did not precede the merge
- **Date:** 2026-12-20
- **Related issues:** [#15 MEM-01](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/15), [#16 MEM-02](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/16), [#17 MEM-03](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/17)

## Context

Phonics Planet currently maintains authoritative business memory in Google Drive (`Phonics Planet OS/`) and technical contracts in GitHub (`Phonics-Planet-Agents-`). While `services/memory_service.py` enforces schema validation, optimistic locking, checkpoints, and write verification, it lacks:
1. A curated, provenance-tracked knowledge wiki compiled idempotently from authoritative sources (MEM-02).
2. Canonical entity IDs, typed directed relationships, entity resolution, and bitemporal fact history (MEM-03).
3. Permission-filtered graph traversal without leaking restricted nodes.

## Decision

Implement both the **compiled knowledge wiki (MEM-02)** and **entity/relationship/temporal graph (MEM-03)** as **versioned JSON records and indexes stored within the existing Google Drive memory environment**, accessed through the existing `DriveTransport` abstraction:

- Authoritative source records remain unchanged in their original Drive layers.
- Derived wiki pages (`PAGE-*`) live under `02 - Shared Business Knowledge/Compiled Wiki/` (with proposals staged in `11 - Staging and Review/Wiki Proposals/`).
- Derived entities (`ENT-*`), typed relationships (`REL-*`), merge proposals (`MRG-*`), and conflicts live under `02 - Shared Business Knowledge/Knowledge Graph/`.
- Shared taxonomy and controlled vocabularies live in GitHub (`schemas/memory-taxonomy.yaml`).
- Schemas follow Draft 2020-12 JSON Schema (`schemas/provenance.schema.json`, `schemas/knowledge-page.schema.json`, `schemas/entity.schema.json`, `schemas/relationship.schema.json`, `schemas/merge-proposal.schema.json`).
- Search initially uses exact/keyword/alias/filter matching plus `difflib.SequenceMatcher` candidate ranking (no external paid embeddings or graph database required).

## Alternatives Considered

| Option | Pros | Cons | Decision |
|---|---|---|---|
| **A. Versioned JSON in Drive over `DriveTransport`** | Zero new cost, keeps single source of truth, portable, reuses existing governance/checkpointing | Slower at very large scale (>100k edges); bounded traversal required | **Recommended** |
| **B. External Graph DB (e.g., Neo4j, Graphiti)** | Rich query language, fast multi-hop traversal | Added cost, operational burden, second source of truth, violates low-cost guardrail | Rejected for Phase 1 |
| **C. Hosted AI Memory Service (e.g., Mem0)** | Managed semantic recall | Vendor lock-in, opaque provenance, data residency/privacy risk, paid API | Rejected for Phase 1 |
| **D. Full Google Cloud migration** | Scalable storage/indexing | Disproportionate cost and complexity before corpus validation | Rejected for Phase 1 |

## Consequences

- **Positive:** Fully reversible, auditable, low cost, enforces three-environment separation, zero vendor lock-in.
- **Negative / Trade-offs:** Retrieval must stay strictly bounded (`depth=1` default, explicit limits) and future scale may justify a pluggable read-index adapter behind `DriveTransport` via a subsequent ADR.

## ADK-Inspired Memory Separation

Issue #15 requires an explicit separation between session memory, task/initiative state, and long-term memory so transient working context never silently contaminates authoritative knowledge:

| Memory Category | Intended Role | Authoritative Drive Location | Lifecycle & Retention | Promotion Rule | Retrieval Boundary |
|---|---|---|---|---|---|
| **Session memory** | Current interaction, scratchpads, checkpoints, lease locks, merge execution logs, compilation run reports | `07 - Agent Working Memory/` | Short-lived; checkpoints/locks expire or release after execution; cleanup policy subject to owner confirmation | Never auto-promoted; material findings must be emitted as `EVD-*` or `HOF-*` records | Scoped to owning agent (`write_own_working_memory`) or service runtime |
| **Task / initiative state** | Active execution, task progress, acceptance criteria, and inter-agent handoffs | `03 - Active Initiatives/` (+ handoff history in `04 - Episodic Memory/`) | Retained for initiative duration; archived to `99 - Archive/` on closure | Completed learnings promoted to `KB-*` or staged wiki proposals (`11 - Staging and Review/`) | Retrieved by `initiative_id` / `task_id` via `MemoryService.retrieve_context` |
| **Long-term memory** | Validated business knowledge, decisions, approvals, canonical entities, typed relationships, and compiled wiki pages | `02 - Shared Business Knowledge/` (`KB-*`, `Compiled Wiki/`, `Knowledge Graph/`), `05 - Decisions and Approvals/` | Append-only versioned JSON; bitemporal history retained; review cadence per `next_review_date` | Compiled wiki staged by default (`proposed`); publication and graph merges require authorized approval | Classification-filtered (`public` / `internal` / `restricted` / `owner_only`); missing/invalid classification fails closed |

## Migration Boundaries & Rollback

- Existing `MemoryService` signatures remain backward-compatible.
- Legacy `KB-*` records lacking a valid `classification` field fail closed until owner-approved backfill classifies them.
- Live Drive records are **not** auto-migrated.
- Any derived wiki or graph folder can be rebuilt deterministically from authoritative source records or restored via `services/memory_backup.py` (`snapshot_prefixes` / `restore_snapshot`) without affecting source or protected layers.

## Amendment: SYS-02 (Issue #26)

Supersedes "Existing `MemoryService` signatures remain backward-compatible" for two items only: `MemoryService.get_context()` and `RetrievalRequest.include_legacy_kb` are removed. Owner approved the removal plan. Details: [`sys-02-legacy-removal.md`](./sys-02-legacy-removal.md).

## Amendment: `main` is the base (2026-12-23)

The memory work and `main` had grown apart ([#62](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/62)). The owner chose `main` as authoritative. Its `DriveMemoryClient`, `GovernanceEnforcer` and `WorkflowRunner` run the pipeline. `MemoryService` keeps knowledge, retrieval and learning. Both write through one policy, [`core/write_policy.py`](../../core/write_policy.py).

This restores three modules that SYS-02 had removed: `enforcer.py`, `schema_validator.py` and `drive_memory.py`.

## Approval Gate

The architecture decision is accepted (see Status). Writing derived wiki or graph records to live Google Drive still requires separate, explicit Business Owner approval. Operational acceptance is also separate. Issue #15 asked for approval before implementation; that sequencing was not met.
