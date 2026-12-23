# SYS-02: Legacy Retrieval Removal

> **Historical record.** Change record for SYS-02. Not current instructions. See the [system design](./system-overview.md). `enforcer.py`, `schema_validator.py` and `drive_memory.py` were restored on 2026-12-23, when `main` became the base ([ADR-0001](./adr-0001-memory-architecture.md)).

Issue: [#26](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/26). Change class: **Material** (memory architecture). Owner approved the plan.

## 1. Problem

Retrieval carried an older API, an unused flag, three facade modules that only tests imported, and one exception re-export.

### Caller trace

| Item | Callers found | Result |
|---|---|---|
| `MemoryService.get_context()` | 3 tests. No production caller. | Removed |
| `RetrievalRequest.include_legacy_kb` | None set it. | Removed |
| `_read_legacy_kb()` | `retrieve_context()`, `get_context()`, hybrid retrieval | Renamed `_read_knowledge_records()`. It is the reader of authoritative `KB-*` records, not legacy logic. |
| `enforcer.py` (governance script) | Tests only | Removed. Audit logging moved to `GovernanceService.inspect_external_research()`. |
| `schema_validator.py` (validation script) | Tests only | Removed |
| `drive_memory.py` (Drive integration) | Tests only | Removed |
| Drive `exceptions.py` re-export | Drive transport and one test | Removed. Both import `core.exceptions`. |
| `validate_repo.extract_frontmatter()` | None | Removed |

## 2. Change and affected files

Canonical entry points: `MemoryService.retrieve()`, `retrieve_context()`, `retrieve_hybrid()`, `GovernanceService`, `ValidationService`.

Affected: `services/memory_service.py`, `services/retrieval_service.py`, `services/governance_service.py`, `services/observation_learning_service.py`, `services/consistency_service.py` (comment), `integrations/google_drive/transport.py`, the CI push trigger, `scripts/validation/validate_repo.py`, the four removed modules, and tests.

## 3. Benefit and dependencies

One fewer retrieval API to secure and test. Depends on the SYS-01 inventory.

## 4. Risks and validation

- An external caller of a removed name would fail. None exists in this repository. Callers outside it cannot be detected.
- `retrieve_context()` is not a drop-in replacement: it caps results at `limit` (default 50), can add episodic items, returns a `RetrievalResponse`, and omits the master index version (use `get_master_index()`).
- Record parity with `get_context()` was checked before removal (owner and specialist callers, with and without review items).
- `tests/integration/test_retrieval_parity.py` covers the returned records and that retrieval leaves `KB-*` records unchanged.
- `tests/unit/test_sys02_legacy_removal.py` fails if a removed name returns.

## 5. Compatibility and rollback

Code only. No schema change. No Drive writes. Roll back with `git revert`.

### Behaviour added

Observation capture and promotion now screen text through `GovernanceService.inspect_external_research()`. Each check is recorded in the governance audit log, which is in memory unless an audit sink is configured. Blocks are also written to the memory audit log.

### Existing knowledge records

No migration. Records stay in `02 - Shared Business Knowledge/` and are read by the canonical reader. Unclassified records stay denied. Classification backfill is a separate owner-approved task, tracked in [#53](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/53).

## Not removed

- `retrieve_context()`: default and rollback path until the rollout reaches `pilot`. Removing it needs a rollout redesign. #26 is therefore not fully complete. Tracked in [#52](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/52).
- Rollout phase name `legacy`: stored in state records and the schema enum.
- Direct reads with `caller=None`: an authorization default, not a retrieval path. Tracked in [#54](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/54).
