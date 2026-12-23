# Memory Schema Versioning, Migration & Rollback Guide

- **Date:** 2026-12-20
- **Registry:** [`schemas/schema-versions.yaml`](../../schemas/schema-versions.yaml)
- **Contract test:** [`tests/contract/test_schema_registry.py`](../../tests/contract/test_schema_registry.py)

## 1. Schema Versions

Current versions are only in the [registry](../../schemas/schema-versions.yaml). The table records the v1.1.0 changes of 2026-12-20.

| Schema | Version | Compatibility | Key Changes |
|---|---|---|---|
| `approval` | `1.1.0` | Backward compatible | Added `entity_merge` / `wiki_publish` scopes, generalized `target_record_id` pattern, optional `target_payload_hash` and `binding_metadata` |
| `knowledge` | `1.1.0` | **Fail closed on missing classification** | Added optional `classification` field; runtime retrieval denies legacy `KB-*` records lacking a valid classification |
| `knowledge-page` | `1.1.0` | Backward compatible | Added optional `compile_fingerprint`, `source_locators`, `published_by`, `published_at` |
| `merge-proposal` | `1.1.0` | Backward compatible | Added `in_progress` status, optional `payload_hash`, `execution` metadata |

## 2. Legacy Compatibility & Migration Strategy

1. **No automatic live Drive migration.** Code integration into `feat/cos-baseline` performs zero writes to Google Drive.
2. **Legacy `KB-*` classification backfill (separate owner-approved task):**
   - Audit existing records in `02 - Shared Business Knowledge/`.
   - Assign an explicit `classification` (`public`, `internal`, `restricted`, or `owner_only`) approved by the owner.
   - Until classified, `MemoryService.retrieve_context()` and hybrid retrieval fail closed and omit the record.
3. **Initiative / task / episodic defaults:** `schemas/memory-taxonomy.yaml` defines `layer_default_classification: internal` for `initiative`, `task`, and `episodic` only. Knowledge, wiki, and graph layers intentionally have no default.
4. **Derived wiki & graph records:** Written only as versioned JSON under derived prefixes; authoritative source records are never mutated or deleted.

## 3. Rollback Procedure

Derived memory prefixes (`Compiled Wiki/`, `Compiled Wiki History/`, `Knowledge Graph/`, `Compilation Runs/`, `Wiki Proposals/`) can be snapshotted and rolled back using `services/memory_backup.py`:

- `snapshot_prefixes(transport, prefixes=...)` captures deep-copied JSON records strictly inside allowed derived prefixes.
- `restore_snapshot(transport, snapshot, prefixes=...)` deletes derived files created after the snapshot (when the transport supports `delete`) and restores prior records.
- Protected layers (`01 - Business Constitution/`, `99 - Archive/`) and non-derived paths are rejected with `PermissionDeniedError`.
