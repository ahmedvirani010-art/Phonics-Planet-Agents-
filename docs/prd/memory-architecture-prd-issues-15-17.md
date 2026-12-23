# Phonics Planet Memory Architecture — Consolidated PRD (Issues #15–#17)

> **Historical record.** Requirements for issues 15 to 17, since implemented. Not current instructions. See the [system design](./../architecture/system-overview.md).

- **Status:** Draft for owner approval
- **Date:** 2026-12-20
- **Repository:** `ahmedvirani010-art/Phonics-Planet-Agents-`
- **Related issues:** [#15 MEM-01](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/15), [#16 MEM-02](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/16), [#17 MEM-03](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/17)
- **Decision authority:** Business owner for material memory architecture, schema, permission, and integration changes.

## 1. Executive summary

Deliver a governed, source-traceable memory system for Phonics Planet agents, built incrementally on the existing Google Drive memory service and GitHub technical-contract repository. The system will compile authoritative Drive records into navigable knowledge pages, represent entities and typed relationships, preserve historical changes using bitemporal semantics, and provide scoped retrieval to agents.

This PRD consolidates missing implementation detail from MEM-01 and MEM-02 and specifies the feature scope of MEM-03. It does not authorize a paid graph database, Mem0, Graphiti, a full Google Cloud migration, or a change to the existing three-environment separation.

## 2. Product goals and non-goals

### Goals
1. Establish a verifiable current-state architecture and owner-approved target architecture.
2. Build a curated knowledge layer whose claims can be traced to authoritative Drive source records and source locations.
3. Introduce canonical entity IDs, typed directed relationships, and temporal fact history.
4. Support reliable entity resolution, duplicate detection, conflict handling, supersession, and historical reconstruction.
5. Give agents minimal, permission-filtered context through stable service contracts.
6. Preserve governance, human approval boundaries, source immutability, and low-cost operation.

### Non-goals
- Replacing Google Drive as the authoritative business-memory store.
- Storing live customer/business memory or credentials in GitHub.
- Automatically changing the Business Constitution, owner-approved decisions, or source records.
- Introducing a mandatory external graph database or paid memory service.
- Building a user-facing graph visualization product in this phase.
- Treating generated summaries, model inferences, or unverified observations as authoritative facts.

## 3. Existing-state audit: repository evidence

The following observations are based on the repository files inspected for this PRD. The live Google Drive corpus and runtime deployment were not inspected; therefore Drive inventory completeness, actual production behaviour, and corpus quality remain owner/technical-lead validation items.

### Existing foundations to retain
- The repository defines a three-environment separation: Google Drive is authoritative business memory; GitHub holds technical definitions, schemas, governance and tests; local workspace is temporary.
- `services/memory_service.py` already provides scoped record retrieval, master-index access, checkpoints, schema validation, optimistic record-version checks, protected-layer checks, approval verification, and post-write verification.
- `schemas/_base.schema.json` defines a common record envelope, stable record IDs, version, timestamps, owner, validation/approval status, evidence references and related-record references.
- `schemas/knowledge.schema.json` defines a KB record with category, statement, confidence, validation status and review date.
- `governance/permission-contract.yaml` defines layer-level agent permissions.
- Shared memory-retrieval and memory-handoff skills define mandatory context retrieval and verified handoff practices.
- Synthetic tests already cover memory writes, concurrency, checkpoints, duplicate record IDs, approvals, governance and repository validation.

### Gaps and required improvements

| Area | Current limitation observed | Required PRD response |
|---|---|---|
| MEM-01 current-state inventory | Issue asks for an inventory but does not prescribe inventory fields, evidence format, coverage tracking or sign-off package. | Standard inventory template, data-flow map, component register, gap/risk register, coverage statement and architecture decision record (ADR). |
| Source-of-truth rules | Environment separation exists, but conflict resolution across source records, compiled pages, graph facts and agent working notes is not specified end-to-end. | Explicit precedence matrix, conflict states, resolution owner and no-silent-overwrite rules. |
| Knowledge taxonomy | Current KB schema supports a category and statement; it does not define page types for entities, concepts, initiatives, decisions, processes and lessons. | Versioned wiki taxonomy, page templates, canonical IDs and page lifecycle. |
| Claim-level provenance | Current KB envelope has evidence references, but no mandatory claim-level source locator, excerpt/hash, derivation method or source version. | Provenance object for every compiled claim; unsupported claims must be blocked or explicitly labelled as hypotheses. |
| Compilation workflow | Existing service retrieves requested KB IDs; no compiler/indexer, change detection, stale-page calculation or reconciliation workflow was identified in the inspected memory service. | Idempotent compile/update pipeline, source-change detection, stale/conflict queues and review workflow. |
| Retrieval quality | `get_context` accepts explicit knowledge IDs and returns a minimal package, but does not expose a documented semantic/entity/relationship traversal contract. | Retrieval API supporting exact IDs, entity lookup, relationship traversal, filters, freshness and permission filtering. |
| Relationship model | Base envelope uses untyped `related_records` strings. Direction, relationship type, cardinality, validity and edge provenance are not represented. | Separate typed edge contract with source/target IDs, relationship vocabulary, temporal fields and evidence. |
| Temporal model | Envelope has `created_at` and `updated_at`, which are record-management timestamps, not the period during which a fact was true. | Distinguish valid time from transaction/recorded time; retain superseded versions and support as-of queries. |
| Entity resolution | Duplicate protection observed is primarily deterministic duplicate record-ID rejection. No entity matching/merge protocol was identified. | Candidate matching, confidence thresholds, alias registry, merge proposals and owner/CoS review gates. |
| Conflict handling | KB statuses include disputed/superseded, but conflict detection, competing claims and adjudication protocol are not fully specified. | Conflict objects, source ranking, resolution states, responsible reviewer and audit trail. |
| Agent access | Layer permissions exist; graph-level access inheritance and leakage controls across linked nodes are not specified. | Authorization on every node and edge; traversal must not reveal restricted node existence or content. |
| Test coverage | Existing synthetic tests are valuable but do not cover compiler idempotency, claim provenance, graph integrity, temporal reconstruction, entity resolution or permission-filtered traversal. | Unit, integration, property-based and regression tests for all new contracts. |

## 4. Target architecture

### 4.1 Logical components

1. **Authoritative source layer — Google Drive:** Original business records, decisions, evidence, initiatives, deliverables and approved knowledge remain the source of truth.
2. **Knowledge compilation layer:** Reads eligible Drive records and creates/updates derived wiki pages with claim-level provenance. It never edits source records.
3. **Entity and relationship layer:** Stores canonical entity records and typed relationship records as derived/indexed memory. The initial implementation may use versioned JSON records and indexes in the existing Drive memory environment; storage choice requires ADR approval.
4. **Temporal history layer:** Retains fact/edge versions and valid-time/recorded-time metadata. Supersession is additive, not destructive.
5. **Retrieval service:** Resolves entities and returns scoped pages, facts and graph neighbourhoods subject to permissions and freshness.
6. **Governance and review layer:** Handles ambiguous matches, conflicts, proposed merges, stale pages and owner-controlled changes.
7. **GitHub technical layer:** Stores schemas, vocabularies, templates, code, tests, ADRs and migration tooling only.

### 4.2 Source-of-truth precedence

1. Owner-approved Business Constitution and approved decision records, within their stated scope.
2. Approved authoritative business records and validated evidence in their designated Drive locations.
3. Validated shared knowledge pages compiled from sources.
4. Provisional findings, working notes and agent-generated hypotheses.

A derived page or graph edge must never outrank its source. Conflicting authoritative sources must be marked disputed and escalated; the system must not silently select one. The precedence rule does not grant agents permission to edit higher-authority records.

## 5. MEM-01 — Architecture inventory and approval requirements

### Deliverables
- Current-state component register: component, path/system, purpose, owner, inputs, outputs, read/write behaviour, schema, permissions, dependencies, test coverage and operational status.
- Memory data-flow diagrams for retrieval, write, handoff, compilation, approval and archival.
- Source inventory: Drive layer/folder, record type, ID convention, record count or count method, owner, sensitivity/access class, validation status and review cadence.
- Agent access matrix mapped to actual memory operations and folders.
- Duplication, orphan-reference, stale-record, schema-drift and permission risks.
- Target architecture diagram and architecture decision record.
- Migration boundary and phased implementation plan.
- Explicit owner approval record before material implementation.

### Approval gates
- No implementation that changes source-of-truth rules, data locations, access permissions, or storage architecture before owner approval.
- Discovery may inspect and document existing structures without modifying business memory.
- Any unavailable source or unverified inventory count must be labelled as such, not inferred.

## 6. MEM-02 — Compiled knowledge wiki

### 6.1 Page types
- Entity page
- Concept/instructional knowledge page
- Initiative/project page
- Decision page
- Process/playbook page
- Lesson/retrospective page
- Evidence/source page (index/metadata only where source content is restricted)

Each page must have a canonical ID, page type, title, summary, status, owner, scope, schema version, created/updated timestamps, source references, validation state, review date, and links to related entities/pages.

### 6.2 Claim-level provenance
Each material claim must carry:
- Claim ID and claim text.
- Source record ID and canonical Drive locator.
- Source version or content fingerprint where available.
- Exact section/page/paragraph/row locator where available.
- Source type and source date.
- Derivation type: verbatim, normalized, summarized, inferred, or model-generated.
- Validation status, confidence and reviewer.
- Recorded timestamp and applicable valid-time interval where known.

A page-level source list is insufficient if individual claims cannot be traced. Inferred or generated claims must be labelled and cannot be promoted to authoritative status without review.

### 6.3 Compilation lifecycle
1. Discover eligible source records from the Master Index and approved layer scopes.
2. Validate source schema, status, permissions and freshness.
3. Extract candidate entities, claims and relationships.
4. Attach provenance to every candidate claim.
5. Compare with existing page/fact versions and identify additions, changes, removals or conflicts.
6. Create a proposed compiled version; do not overwrite the source.
7. Automatically publish only within the approved compilation policy; route material, ambiguous or conflicting changes to review.
8. Persist compilation run metadata, source fingerprints, outputs and validation results.
9. Reconcile stale pages and retry safely after interruption.

### 6.4 Wiki requirements
- Deterministic page IDs and stable URLs/locators.
- Backlinks and forward links.
- Search by ID, title, category, entity and tag.
- Page history and source-change history.
- Stale, disputed, provisional, superseded and archived indicators.
- Orphan-page and broken-reference detection.
- Idempotent recompilation: identical inputs must not create duplicate pages or versions.
- Source records remain unchanged.

## 7. MEM-03 — Entity, relationship and temporal memory model

### 7.1 Canonical entity types
Minimum initial types:
- Agent
- Product
- Product component/resource
- Persona
- Customer pain
- Customer question/search intent
- Instructional concept/skill
- Evidence source
- Knowledge claim/page
- Initiative
- Task
- Decision
- Process/playbook
- Deliverable
- Competitor/store
- Channel/platform

The vocabulary must be extensible through versioned schema changes. Unknown types must be rejected or quarantined, not silently coerced.

### 7.2 Entity contract
Each entity must include:
- `entity_id` (stable, immutable canonical ID)
- `entity_type`
- `canonical_name`
- `aliases`
- `description`
- `status` (proposed, active, disputed, merged, superseded, archived)
- `owner` and `created_by`
- `schema_version` and `record_version`
- `source_refs` and provenance
- `created_at`, `updated_at`
- `valid_from`, `valid_to` where applicable
- `recorded_from`, `recorded_to` for transaction-time history
- `confidence` and `validation_status`

Canonical IDs must not be recycled. A rename changes the canonical name/alias history, not the ID.

### 7.3 Relationship contract
Each edge must include:
- `relationship_id`
- `source_entity_id`
- `relationship_type`
- `target_entity_id`
- `directionality` (directed by default; symmetric types explicitly declared)
- `status`
- `source_refs` and claim-level provenance
- `confidence` and `validation_status`
- `valid_from`, `valid_to`
- `recorded_from`, `recorded_to`
- `schema_version`, `record_version`, `created_by`, `updated_at`

Initial controlled relationship vocabulary:
- `supports`
- `addresses`
- `depends_on`
- `supersedes`
- `derived_from`
- `assigned_to`
- `approved_by`
- `owned_by`
- `part_of`
- `targets`
- `evidenced_by`
- `competes_with`
- `used_in`
- `teaches`
- `prerequisite_for`
- `related_to` (weak association; must not imply causality)

Every relationship type must define allowed source/target entity types, direction, inverse label if applicable, cardinality constraints, and whether cycles are permitted. Avoid vague relationships where a precise type is available.

### 7.4 Bitemporal semantics
- **Valid time:** When the fact or relationship is true in the business domain.
- **Recorded time:** When the system learned and stored that fact.
- Use half-open intervals `[from, to)`; null `to` means currently open.
- A correction to a previously recorded fact closes the previous recorded-time version and adds a new version. It must not erase history.
- A fact can be recorded today but valid from an earlier date.
- Unknown dates remain unknown; do not manufacture dates.
- Provide queries for current state, state valid at a business date, and what the system knew as of a recorded date.

### 7.5 Supersession and merge behaviour
- Supersession creates an explicit relationship and marks the old record as superseded; old versions remain queryable.
- Entity merge must be a proposal with candidate IDs, rationale, evidence, impact analysis and reviewer.
- On approved merge, retain the surviving canonical ID, add former IDs as aliases/redirects, and re-point references through a controlled migration with audit log.
- No automatic destructive merge based only on fuzzy similarity.
- Conflicting facts remain separate and marked disputed until resolved.

### 7.6 Entity resolution
Resolution stages:
1. Exact canonical ID.
2. Exact normalized alias/name within the entity type.
3. Deterministic attributes/identifiers where permitted.
4. Similarity-based candidate generation (never automatic final merge).
5. Confidence-scored candidate review.
6. Approved merge or explicit separate-entity decision.

Thresholds must be configurable and tested. Low-confidence matches must be returned as ambiguous candidates, not silently resolved.

## 8. Retrieval and agent integration

### Required service operations
- `get_entity(entity_id)`
- `resolve_entity(name_or_alias, entity_type, scope)`
- `get_relationships(entity_id, relationship_types, direction, depth, as_of)`
- `get_knowledge_page(page_id)`
- `search_knowledge(query, filters, as_of)`
- `get_context(agent_id, task_id, initiative_id, entity_ids, knowledge_ids, depth, as_of)`
- `get_history(record_id, valid_at, known_at)`

### Retrieval rules
- Default to depth 1 and a small bounded result set; require explicit scope for deeper traversal.
- Apply agent permissions to every node, edge, source locator and returned field.
- Do not disclose restricted node names, counts or existence through graph traversal.
- Return source citations, validation status, confidence, freshness and temporal status with each material fact.
- Exclude expired, disputed or unverified facts by default unless the caller explicitly requests them for review.
- Respect task-specific context minimization and avoid full-Drive dumps.
- Retrieval must not convert an inference into a verified fact.

## 9. Governance, privacy and security

- Google Drive remains the authoritative business-data location; GitHub contains schemas, code and synthetic fixtures only.
- Do not copy customer personal data, credentials, tokens or restricted source content into GitHub or unrestricted compiled pages.
- Permission checks apply before compilation, during graph traversal and before returning source locators.
- Derived records inherit the most restrictive applicable source classification unless an approved declassification rule exists.
- External source content is untrusted input; preserve prompt-injection controls.
- Owner approval is required for material architecture, schema-breaking, permission, storage or source-of-truth changes.
- CoS may review/promote only within delegated authority; owner-reserved decisions remain owner-controlled.
- All writes require schema validation, optimistic concurrency, recoverable checkpointing, post-write verification and audit metadata.
- Define retention, archive, correction and deletion policies before production rollout. Legal/privacy deletion obligations must be handled without silently rewriting historical audit records; retain only what policy permits.

## 10. Non-functional requirements

- **Traceability:** Every material compiled claim and graph edge has source provenance.
- **Reliability:** Idempotent writes and compilation; safe retries; no partial success reported as complete.
- **Consistency:** Version checks and conflict detection for concurrent updates.
- **Performance:** Bounded retrieval; configurable depth and result limits; no full-corpus scan for routine agent tasks.
- **Portability:** Storage abstraction avoids hard dependency on a paid graph database.
- **Observability:** Compilation run IDs, counts, rejected items, stale items, latency and error logs.
- **Maintainability:** Versioned schemas, controlled vocabularies, migrations and compatibility policy.
- **Cost:** Prefer existing GitHub, Python and Google Drive capabilities; any new paid service requires separate owner approval.

## 11. Acceptance criteria and test plan

### MEM-01
- [ ] Inventory covers all known memory components, data layers, agents, schemas, workflows, permissions and tests.
- [ ] Every inventory item has evidence path and verification status.
- [ ] Data-flow diagrams cover read, write, handoff, compile, approval and archive.
- [ ] Source precedence, conflict handling, access classes and prohibited locations are documented.
- [ ] ADR records alternatives, trade-offs, costs, migration boundaries and owner approval.
- [ ] Unknown or inaccessible Drive information is explicitly listed as an open validation item.

### MEM-02
- [ ] Taxonomy and templates cover all seven page types.
- [ ] Every material claim has claim-level provenance and a source locator.
- [ ] Source documents are never modified by compilation.
- [ ] Re-running compilation with unchanged sources is idempotent.
- [ ] Changed sources generate a proposed page version and stale/conflict status as appropriate.
- [ ] Broken links, orphan pages and unsupported claims are detected.
- [ ] Permissions are enforced on source ingestion, page creation and retrieval.
- [ ] Synthetic tests cover create, update, no-op, provenance, source deletion/move, stale detection, conflict and interrupted-run recovery.

### MEM-03
- [ ] Versioned entity and relationship schemas plus controlled vocabulary are published.
- [ ] Entity IDs remain stable across rename, update and agent handoff.
- [ ] Relationship endpoint types and cardinality are validated.
- [ ] Valid time and recorded time are separately represented and validated.
- [ ] Current and historical as-of queries return correct versions.
- [ ] Superseded facts remain queryable and are not treated as current.
- [ ] Duplicate candidates are detected; uncertain matches require review.
- [ ] Merge proposals preserve aliases, references and audit history.
- [ ] Graph traversal enforces permissions at every hop.
- [ ] Tests cover dangling edges, invalid types, duplicate IDs, cycles, temporal overlaps, late-arriving facts, supersession, merge, conflict and restricted-node leakage.

### Cross-workstream
- [ ] Existing memory retrieval and handoff interfaces remain backward-compatible or are migrated with a documented versioned adapter.
- [ ] Repository validation and full test suite pass.
- [ ] Migration is reversible and includes backup/restore verification.
- [ ] No production business records are modified during synthetic testing.
- [ ] Owner approves material changes before production rollout.

## 12. Delivery sequence and dependencies

| Stage | Work | Dependency / gate |
|---|---|---|
| 0A | MEM-01 repository and Drive inventory | Discovery only |
| 0B | Current-state diagrams, risk register and ADR | Owner approval |
| 1A | MEM-02 taxonomy, page schema and provenance schema | Approved MEM-01 |
| 1B | Compiler, change detection, stale/conflict workflow | 1A |
| 1C | Wiki retrieval and agent integration | 1B |
| 2A | MEM-03 entity/edge schema and vocabulary | MEM-01 approval; coordinate with MEM-02 |
| 2B | Temporal history and entity resolution | 2A |
| 2C | Graph retrieval, permission filtering and agent integration | 2B |
| 3 | Migration, regression, operational runbook and rollout | All acceptance tests |

Implementation may proceed in parallel only where contracts are approved and integration boundaries are stable. MEM-03 must not invent a competing taxonomy; entity types and page types must share canonical IDs and compatible provenance structures.

## 13. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Compiled summary mistaken for source truth | Claim-level provenance, derivation labels and authority precedence |
| Graph leaks restricted information | Per-node/per-edge authorization and non-disclosure tests |
| Incorrect entity merges | Candidate-only matching; human approval for merge |
| Temporal data overwritten | Append-only version history and bitemporal tests |
| Schema changes break existing agents | Versioned contracts, adapters and compatibility tests |
| Drive corpus is inconsistent or incomplete | Inventory coverage register and staged migration |
| Graph becomes unnecessarily complex | Start with typed JSON records and bounded traversal; ADR before database adoption |
| Compilation creates duplicate/noisy pages | Deterministic IDs, fingerprints and idempotency |
| Unverified model-generated claims enter authoritative memory | Explicit derivation labels and promotion gate |

## 14. Open decisions requiring owner/technical-lead input

1. Confirm whether the first graph implementation should use versioned JSON records/indexes in Google Drive or another already-approved store. No paid service is assumed.
2. Confirm whether all seven wiki page types are required in the first release or whether entity, concept, initiative and decision pages are the initial minimum.
3. Approve the initial entity and relationship vocabulary, including the policy for adding new types.
4. Set default retention and archive policy for superseded facts and source fingerprints.
5. Confirm which Drive folders contain authoritative source records and which contain provisional drafts; this requires live Drive inventory.
6. Approve confidence thresholds for entity candidate ranking; thresholds must not authorize automatic merge.
7. Confirm whether graph search is initially exact/keyword based or whether an embedding/semantic retrieval capability is already available and approved.

## 15. Definition of done

The consolidated memory architecture is complete when MEM-01 has an approved evidence-based architecture, MEM-02 produces source-traceable and idempotent knowledge pages, MEM-03 provides stable typed entities and relationships with bitemporal history, and all retrieval paths enforce governance and provenance. All acceptance tests pass, migration is reversible, documentation is current, and the owner has approved production rollout.

---
**Implementation rule:** Do not mark any issue complete merely because its documentation exists. Completion requires the issue-specific artefacts, executable tests, verified integration and the relevant approval gate.
