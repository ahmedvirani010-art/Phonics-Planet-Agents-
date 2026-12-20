# Layered Memory Service Contract (`v1.0.0`)

- **Issue:** `#18` (`MEM-04 — Implement layered memory service and storage adapters`)
- **Contract version:** `1.0.0`
- **Source of truth:** Google Drive (`Phonics Planet OS/`)
- **Technical contracts & schemas:** GitHub (`Phonics-Planet-Agents-`) — no live business data, customer data, or credentials.

## 1. Memory Tiers and Storage Adapters

| Tier (`MemoryTier`) | Adapter | Backing Store | Default Path / Prefix | Retention / Mutability |
|---|---|---|---|---|
| `session` | `InMemorySessionAdapter` | Ephemeral in-process dict | `session://<id>` | Ephemeral; optional `expires_at` enforcement; never written to Drive/GitHub |
| `working` | `DriveWorkingStateAdapter` | `DriveTransport` | `07 - Agent Working Memory/<Agent Folder>/` | Mutable with `record_version`, pre-update checkpoint, and post-write verification |
| `compiled` | `DriveCompiledKnowledgeAdapter` | `DriveTransport` | `02 - Shared Business Knowledge/Compiled/` and `02 - Shared Business Knowledge/Links/` | Derived pages & typed links; never mutates authoritative source layers |
| `authoritative` | `DriveAuthoritativeAdapter` | `MemoryService` over `DriveTransport` | Existing governed Drive layers (`02`, `03`, `05`, `08`, `09`, `11`) | Protected layers (`01 - Business Constitution`, `99 - Archive`) block direct writes |

## 2. Draft 2020-12 JSON Schemas

- `schemas/memory-provenance.schema.json` — reusable `provenance_entry` and `derivation_type` vocabulary.
- `schemas/memory-link.schema.json` — `LNK-XXXXXX` typed directed/symmetric links using the PRD §7.3 relationship vocabulary.
- `schemas/memory-session.schema.json` — `SES-*` ephemeral session context records.
- `schemas/memory-working-state.schema.json` — `WRK-XXXXXX` per-agent working state records.
- `schemas/memory-compiled-knowledge.schema.json` — `CKB-XXXXXX` compiled knowledge pages with mandatory claim-level provenance.

## 3. Service Operations (`LayeredMemoryService`)

Every operation accepts an `ExecutionContext` and returns a `MemoryResponse[T]` (`ok`, `operation`, `tier`, `contract_version`, `data`, `error`, `provenance`, `idempotent_replay`). Callers needing exception-raising ergonomics can call `.unwrap()`.

| Operation | Summary | Key Controls |
|---|---|---|
| `read(ctx, tier, record_id, ...)` | Read a single record by ID | `read_drive` auth; excludes `superseded`/`archived` unless `include_superseded=True` |
| `search(ctx, tier, query, ...)` | Bounded deterministic search | `read_drive` auth; filters by text/ID/status/tags/owner/fields; respects `limit` |
| `write(ctx, tier, schema_name, record, ...)` | Create a schema-valid record | Governance allowlist, schema validation, SHA-256 idempotency guard, post-write verify |
| `update(ctx, tier, schema_name, record_id, updated, ...)` | Version-checked update | Optimistic concurrency (`expected_version`), pre-update checkpoint, idempotency guard |
| `link(ctx, source_id, target_id, link_type, ...)` | Create a typed link (`LNK-*`) | Controlled vocabulary validation, provenance attached, idempotency key deduplication |
| `archive(ctx, tier, schema_name, record_id, ...)` | Non-destructive archive | Restricted to `archive_controlled` (`agent-chief-of-staff`) or owner `APR-*`; writes snapshot to `99 - Archive` for authoritative tier |
| `supersede(ctx, tier, schema_name, old_id, new_record, ...)` | Additive supersession | Creates new record, marks old record `superseded`, creates `supersedes` link |
| `get_provenance(ctx, record_id, ...)` | Retrieve provenance trace | Returns provenance entries, incoming/outgoing links, and secret-redacted access history |

## 4. Failure Contract (`MemoryErrorCode`)

- `validation_failed` — Draft 2020-12 schema failure with exact JSON `field_path` and remediation.
- `permission_denied` — default-deny allowlist, unknown agent, protected layer, or cross-agent working-memory violation.
- `not_found` — missing, expired, or excluded historical record.
- `duplicate_record` — creation attempt for an existing record ID without a matching idempotency key.
- `version_conflict` — stale `expected_version`.
- `idempotency_conflict` — same `idempotency_key` reused with a different SHA-256 payload fingerprint.
- `checkpoint_failed` / `write_verification_failed` / `storage_unavailable` — safe-abort errors marked `retryable=True`.

## 5. Idempotency & Secret-Redacted Provenance Logging

- **Idempotency index:** `IdempotencyStore` stores SHA-256 payload fingerprints under `07 - Agent Working Memory/Idempotency/` (or in-memory for `session`). Exact replay returns the cached `WriteResult` with `idempotent_replay=True` and creates no duplicate record.
- **Audit logging:** `MemoryAuditLogger` logs every allowed/denied access and write with `agent_id`, `execution_id`, `correlation_id`, `task_id`, `initiative_id`, `operation`, `tier`, `record_id`, `layer`, `error_code`, and `provenance_summary`. Raw payloads are never logged, and `core.logging.redact_secrets` scrubs known token patterns before storing or emitting events.

## 6. Backward Compatibility (`LegacyMemoryAdapter`)

Existing callers using `MemoryService` or `DriveMemoryClient` can adopt `LayeredMemoryService` via `LegacyMemoryAdapter(layered_service)` without changing method signatures or exception handling.
