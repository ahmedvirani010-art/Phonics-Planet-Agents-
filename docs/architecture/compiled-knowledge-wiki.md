# Compiled Knowledge Wiki — Architecture & Taxonomy (`MEM-02`)

| Field | Value |
| :--- | :--- |
| **Issue** | [#16 — MEM-02 — Build compiled knowledge wiki from authoritative Drive memory](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/16) |
| **Workstream** | Knowledge compilation (Phase 1 — Knowledge layer) |
| **Base Knowledge Schema** | [`schemas/knowledge.schema.json`](../../schemas/knowledge.schema.json) (`Draft 2020-12`, shared `$defs`) |
| **Compiled Page Schema** | [`schemas/wiki-page.schema.json`](../../schemas/wiki-page.schema.json) (composes `knowledge.schema.json` `$defs`) |
| **Services** | [`services/wiki_service.py`](../../services/wiki_service.py), [`services/memory_service.py`](../../services/memory_service.py) |
| **Authoritative Storage (Business Data)** | Google Drive: `Phonics Planet OS/02 - Shared Business Knowledge/Compiled Wiki/` |
| **Repository Scope** | Technical schemas, templates, compilation service, and synthetic tests **only** |

## 1. Unified Knowledge Layer (No Competing System)

Rather than creating a parallel knowledge base alongside `KB-*` records, `MEM-02` **extends** [`schemas/knowledge.schema.json`](../../schemas/knowledge.schema.json) backward-compatibly with shared Draft 2020-12 `$defs` (`knowledge_category`, `confidence_level`, `assertion_type`, `source_provenance`, `relationship_edge`, `temporal_controls`) and enforces the existing [`knowledge-promotion`](../../skills/shared/knowledge-promotion/SKILL.md) governance model:

- **Authorized publication only:** Only `agent-chief-of-staff` and `owner` may publish, update, revalidate, or supersede active compiled wiki pages. Specialist agents attempting direct publication receive `PermissionDeniedError` and must stage proposals via `WikiService.propose_wiki_update()` into `11 - Staging and Review/` (`CHG-*`).
- **Read-only source access:** Compilation, revalidation, staleness flagging, and conflict escalation **never** mutate authoritative source documents.
- **Source always wins:** Authoritative Drive records always outrank compiled wiki summaries.
- **No circular authority:** A wiki page **cannot** cite another file under `02 - Shared Business Knowledge/Compiled Wiki/` as an authoritative source.

## 2. Five-Stage Compilation Pipeline

```mermaid
flowchart LR
  S1["1. Extract (read-only Drive source snapshot + hash + extraction_date)"] --> S2["2. Classify (source_fact, derived_conclusion, hypothesis, recommendation)"]
  S2 --> S3["3. Synthesize (derived_summary + relationships + backlinks + temporal)"]
  S3 --> S4["4. Validate (knowledge/wiki schema + provenance + no circular refs)"]
  S4 --> S5["5. Publish (CoS/owner auth + checkpoint + verify_write) OR Stage CHG-*"]
```

## 3. Naming, ID & Storage Conventions

| Convention | Pattern / Rule | Example |
| :--- | :--- | :--- |
| **Page ID** | `^WIKI-[0-9]{6}$` (registered in `Central-ID-Register.json`) | `WIKI-000001` |
| **Slug** | Lowercase kebab-case (`^[a-z0-9]+(?:-[a-z0-9]+)*$`) | `concept-cvc-successive-blending` |
| **Topic Key** | `<page_type>:<canonical-subject>` for duplicate/conflict detection | `concept:cvc-successive-blending` |
| **Drive JSON Path** | `02 - Shared Business Knowledge/Compiled Wiki/<WIKI-ID>.json` | `02 - Shared Business Knowledge/Compiled Wiki/WIKI-000001.json` |
| **Rendered View** | Deterministic Markdown via `WikiService.render_markdown(page)` | Optional Drive sidecar `<WIKI-ID>.md` |

## 4. Page Taxonomy (7 Types) & 4-Way Assertion Classification

All 7 page types share the unified `knowledge.schema.json` category enum and optionally validate structured `page_details` per type via Draft 2020-12 `if/then` rules:

| Page Type (`page_type`) | Required `page_details` (when supplied) | Example |
| :--- | :--- | :--- |
| `entity` | `entity_kind` | Customer persona |
| `concept` | `grade_band` | Systematic phonics instruction |
| `initiative` | `initiative_id`, `stage` | UFLI-aligned product development |
| `decision` | `decision_id`, `reversal_condition` | Approved pricing strategy |
| `process` | `entry_criteria`, `exit_test` | Product QA workflow |
| `evidence` | `origin`, `evidence_status` | Competitor research finding |
| `lesson` | `replicated`, `outcome` | Failed product experiment |

Every assertion is classified explicitly:

| Assertion Type (`kind`) | Meaning | `derivation_methodology` Required? |
| :--- | :--- | :--- |
| `source_fact` | Direct factual claim traced to cited authoritative source record(s) | Optional |
| `derived_conclusion` | Synthesis derived across one or more cited source facts | **Required** |
| `hypothesis` | Unverified testable proposition awaiting replication/evidence | **Required** |
| `recommendation` | Actionable proposal grounded in cited facts/evidence | **Required** |

## 5. Structured Provenance, Bidirectional Relationships & Temporal Controls

- **Structured provenance (`sources[]`):** Every entry records `source_id`, `source_type`, `source_layer`, `drive_path`, `source_record_version`, `source_updated_at`, `extraction_date`, `content_sha256`, plus optional `source_section` and `drive_file_id`. Assertions may include `original_statement` to preserve verbatim source text separately from derived interpretation.
- **Bidirectional relationships & backlinks (`MEM-02B`):** `relationships[]` stores typed edges (`related_concept`, `related_product`, `related_initiative`, `supports`, `addresses`, `depends_on`, `supersedes`, `derived_from`, `contradicts`) targeting node types including `persona`, `search_intent`, and `customer_pain`. `WikiService.link_pages()` writes the outbound edge and mirrors the inbound `backlinks[]` entry on linked `WIKI-*` pages.
- **Temporal validity (`temporal`):** Tracks `valid_from`, `valid_until`, `reviewed_at`, and `superseded_by`. `WikiService.supersede_page()` retires the prior page non-destructively while preserving full history.

## 6. Revalidation, Conflict Resolution & Hybrid Retrieval (`MEM-02C`)

- **Staleness & Revalidation:** `check_staleness()` / `flag_if_stale()` detects `source_missing`, `source_version_drift`, `source_hash_drift`, `source_inactive`, and `review_overdue`. `revalidate_page()` refreshes `reviewed_at`, `last_verified_at`, and `next_review_date` only when sources remain unchanged and conflict-free.
- **Conflict Resolution Workflow:**
  1. `detect_conflicts()` / `flag_conflicts()` marks `status = "conflicted"` and merges structured `review_flags`.
  2. `compare_conflicting_evidence(wiki_id)` produces a structured comparison across conflicting sources and divergent pages sharing the same `topic_key`.
  3. `escalate_conflict(wiki_id, ...)` auto-flags conflicts and stages a `CHG-*` proposal in `11 - Staging and Review/` for Chief of Staff or Owner resolution without overwriting source records.
- **Unified Agent Retrieval:**
  - `MemoryService.get_context()` supports `WIKI-*` IDs in `knowledge_ids` and `include_compiled_wiki=True`.
  - `WikiService.query_knowledge()` supports exact ID, `topic_key`/`entity_id`, graph traversal (`related_to` + `max_hops`), `keyword`, optional pluggable `semantic_scorer` (zero paid deps), `as_of_date` temporal filtering, and source-authority/stale/conflict filters.
