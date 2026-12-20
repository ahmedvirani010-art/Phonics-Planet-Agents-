# Compiled Knowledge Wiki — Architecture & Taxonomy (`MEM-02`)

| Field | Value |
| :--- | :--- |
| **Issue** | [#16 — MEM-02 — Build compiled knowledge wiki from authoritative Drive memory](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/16) |
| **Workstream** | Knowledge compilation (Phase 1 — Knowledge layer) |
| **Schema** | [`schemas/wiki-page.schema.json`](../../schemas/wiki-page.schema.json) (`Draft 2020-12`) |
| **Service** | [`services/wiki_service.py`](../../services/wiki_service.py) |
| **Authoritative Storage (Business Data)** | Google Drive: `Phonics Planet OS/02 - Shared Business Knowledge/Compiled Wiki/` |
| **Repository Scope** | Technical schemas, templates, compilation service, and synthetic tests **only** |

## 1. Purpose & Non-Destructive Principle

The Compiled Knowledge Wiki provides concise, navigable, reusable knowledge pages compiled from authoritative Google Drive records (`01`, `02`, `03`, `05`, `08`, `09`) without replacing or silently modifying source records.

- **Read-only source access:** Compilation reads source records only. Wiki creation, incremental updates, staleness flagging, and conflict flagging **never** mutate authoritative source documents.
- **Source always wins:** When a wiki page conflicts with an authoritative source record, the authoritative source wins and the wiki page is flagged `stale` or `conflicted` for review.
- **No circular authority:** A wiki page **cannot** cite another file under `02 - Shared Business Knowledge/Compiled Wiki/` as an authoritative source.

## 2. Naming, ID & Storage Conventions

| Convention | Pattern / Rule | Example |
| :--- | :--- | :--- |
| **Page ID** | `^WIKI-[0-9]{6}$` (6-digit zero-padded, registered in `Central-ID-Register.json`) | `WIKI-000001` |
| **Slug** | Lowercase kebab-case (`^[a-z0-9]+(?:-[a-z0-9]+)*$`) | `concept-cvc-successive-blending` |
| **Topic Key** | `<page_type>:<canonical-subject>` used for duplicate and conflict detection | `concept:cvc-successive-blending` |
| **Drive JSON Path** | `02 - Shared Business Knowledge/Compiled Wiki/<WIKI-ID>.json` | `02 - Shared Business Knowledge/Compiled Wiki/WIKI-000001.json` |
| **Rendered View** | Deterministic Markdown via `WikiService.render_markdown(page)` | Optional Drive sidecar `<WIKI-ID>.md` |

## 3. Page Taxonomy & Templates

All six page types share the required [`wiki-page.schema.json`](../../schemas/wiki-page.schema.json) contract and separate **Source Facts** (`kind: "source_fact"`) from **Derived Summaries** (`kind: "derived_summary"`, `is_derived: true`).

| Page Type (`page_type`) | Purpose | Typical Authoritative Sources | Required Content Focus |
| :--- | :--- | :--- | :--- |
| `entity` | Canonical profile of a product, persona, channel, competitor, or agent | `PROD-*`, `OPP-*`, `KB-*`, `EVD-*` | Identity, scope, active constraints, linked records |
| `concept` | Phonics / Science of Reading principle, instructional pattern, or domain rule | `KB-*`, `QA-*`, `EVD-*` | Verified definition, scope/grade band, limitations |
| `initiative` | Concise current-state brief of an active or historical `INIT-*` | `INIT-*`, `TASK-*`, `HOF-*`, `DEC-*` | Objective, status, dependencies, open gaps |
| `decision` | Compiled view of an owner-approved or delegated `DEC-*` and its rationale | `DEC-*`, `APR-*`, `EVD-*` | Decision statement, alternatives, reversal condition |
| `process` | Reusable operational SOP, QA gate, or workflow summary | `KB-*`, `QA-*`, `DEC-*` | Entry criteria, steps, guardrails, exit test |
| `lesson` | Validated learning from experiments, reviews, or post-mortems | `EVD-*`, `QA-*`, `KB-*` | Observation, replication status, confidence, caveats |

### Standard Page Template (Rendered Markdown)

```markdown
# <Title> (`WIKI-NNNNNN`)

- **Type:** `<page_type>` | **Slug:** `<slug>` | **Topic Key:** `<topic_key>`
- **Status:** `<status>` | **Version:** `v<record_version>`
- **Last Verified:** `<last_verified_at>` | **Next Review:** `<next_review_date>`
- **Scope:** domains=`[...]`, agents=`[...]`

## Review Flags
<!-- Shown when stale or conflicted -->

## Source Facts (Authoritative — Cited)
- `[FACT-001]` (<confidence_level>) <statement> — **Sources:** `KB-000001`, `EVD-000002`

## Derived Summary (Non-Authoritative)
> **Notice:** Derived summary compiled from cited source facts. Always verify against authoritative Drive sources before acting.

<summary>

*Derived from:* `FACT-001`
*Limitations:* <limitations>

## Authoritative Source Provenance
| Source ID | Layer | Drive Path | Version | Updated At | SHA-256 (prefix) |
| :--- | :--- | :--- | :--- | :--- | :--- |
```

## 4. Provenance & Fact-vs-Summary Rules

1. **Every compiled fact must be traced:** Each entry in `facts[]` requires `kind: "source_fact"` and a non-empty `source_refs[]` array whose IDs exist in `sources[]`.
2. **Source snapshot integrity:** Each entry in `sources[]` records `source_id`, `source_layer`, `drive_path`, `source_record_version`, `source_updated_at`, and `content_sha256`.
3. **Explicitly marked derived summaries:** `derived_summary` requires `kind: "derived_summary"`, `is_derived: true`, and `derived_from_fact_ids[]` pointing strictly to declared `facts[].fact_id` entries.

## 5. Lifecycle, Staleness & Conflict Detection

| Status | Trigger | Required Action |
| :--- | :--- | :--- |
| `active` | All cited sources match version/hash and are current | Normal retrieval allowed |
| `stale` | Cited source is missing, version bumped, content hash changed, source status is `superseded`/`archived`/`expired`/`rejected`, or `next_review_date` has passed | Re-compile from authoritative sources (`WikiService.update_page`) |
| `conflicted` | A cited source is `disputed`, or multiple active wiki pages share the same `topic_key` with divergent facts/sources | Flag for `agent-chief-of-staff` review before relying on page |
| `review_due` | Scheduled review requested without source drift | Verify and bump `last_verified_at` / `next_review_date` |
| `superseded` / `archived` | Replaced by a newer page or retired | Retain for provenance; exclude from default current retrieval |

Incremental updates are **idempotent**: if source snapshots, facts, and derived summary are unchanged, `WikiService.update_page()` returns `changed=False` without incrementing `record_version`.
