# ADR-0001: Incremental Derived Wiki & Bitemporal Graph Memory over Google Drive

- **Status:** Proposed — Pending Owner Approval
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

## Migration Boundaries & Rollback

- Existing `MemoryService` signatures remain backward-compatible.
- Live Drive records are **not** auto-migrated.
- Any derived wiki or graph folder can be rebuilt deterministically from authoritative source records or safely archived without affecting source layers.

## Approval Gate

Requires explicit Business Owner approval before writing derived wiki/graph records to live Google Drive.
