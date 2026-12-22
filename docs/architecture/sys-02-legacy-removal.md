# SYS-02: Legacy Retrieval Removal

Issue: [#26](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/26). Change class: **Material** (memory architecture). Owner approved the plan.

## 1. Problem

Retrieval carried an older API, an unused flag, and three facade modules that only tests imported.

### Caller trace

| Item | Callers found | Result |
|---|---|---|
| `MemoryService.get_context()` | 3 tests. No production caller. | Removed |
| `RetrievalRequest.include_legacy_kb` | None set it. | Removed |
| `_read_legacy_kb()` | `retrieve_context()`, `get_context()`, hybrid retrieval | Renamed `_read_knowledge_records()`. It is the reader of authoritative `KB-*` records, not legacy logic. |
| `scripts/governance/enforcer.py` | Tests only | Removed. Audit logging moved to `GovernanceService.inspect_external_research()`. |
| `scripts/validation/schema_validator.py` | Tests only | Removed |
| `integrations/google_drive/drive_memory.py` | Tests only | Removed |
| `validate_repo.extract_frontmatter()` | None | Removed |

## 2. Change and affected files

Canonical entry points: `MemoryService.retrieve()`, `retrieve_context()`, `retrieve_hybrid()`, `GovernanceService`, `ValidationService`.

Affected: `services/memory_service.py`, `services/retrieval_service.py`, `services/governance_service.py`, `services/consistency_service.py` (comment), `scripts/validation/validate_repo.py`, the three removed modules, and tests.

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

### Existing knowledge records

No migration. Records stay in `02 - Shared Business Knowledge/` and are read by the canonical reader. Unclassified records stay denied. Classification backfill is a separate owner-approved task.

## Not removed

- `retrieve_context()`: default and rollback path until the rollout reaches `pilot`. Removing it needs a rollout redesign. #26 is therefore not fully complete.
- Rollout phase name `legacy`: stored in state records and the schema enum.
- `integrations/google_drive/exceptions.py`: a re-export still imported by the transport.
- Direct reads with `caller=None`: an authorization default, not a retrieval path.
