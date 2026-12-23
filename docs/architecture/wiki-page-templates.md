# MEM-02 — Compiled Knowledge Wiki Page Templates

- **Schema:** [`schemas/knowledge-page.schema.json`](../../schemas/knowledge-page.schema.json)
- **Provenance:** [`schemas/provenance.schema.json`](../../schemas/provenance.schema.json)
- **Taxonomy:** [`schemas/memory-taxonomy.yaml`](../../schemas/memory-taxonomy.yaml)

Every compiled page shares the common envelope (`id`, `page_type`, `title`, `summary`, `status`, `owner`, `scope`, `schema_version`, `record_version`, `created_at`, `updated_at`, `classification`, `claims`, `source_fingerprints`, `forward_links`, `backlinks`, `entity_refs`, `next_review_date`).

## 1. Entity Page (`page_type: "entity"`, ID prefix `PAGE-ENT-*`)
- **Purpose:** Canonical summary of a tracked entity (`ENT-*`), its aliases, linked claims, and key relationships.
- **Required links:** `entity_refs` includes the canonical `ENT-*` ID.

## 2. Concept / Instructional Knowledge Page (`page_type: "concept"`, ID prefix `PAGE-CON-*`)
- **Purpose:** Science of Reading phonics concept, skill progression, prerequisites, and instructional guardrails.
- **Required claims:** Verbatim or normalized claims citing validated educational sources (`EVD-*`, `KB-*`, `QA-*`).

## 3. Initiative / Project Page (`page_type: "initiative"`, ID prefix `PAGE-INIT-*`)
- **Purpose:** Compiled status, acceptance criteria, key findings, and linked deliverables for an `INIT-*` initiative.
- **Required links:** `related_records` includes `INIT-*`.

## 4. Decision Page (`page_type: "decision"`, ID prefix `PAGE-DEC-*`)
- **Purpose:** Summary of an approved or proposed `DEC-*` decision, alternatives evaluated, approving authority, and supersession history.
- **Guardrail:** Inherits `restricted` or `owner_only` classification when sourced from protected decision records.

## 5. Process / Playbook Page (`page_type: "process"`, ID prefix `PAGE-PRC-*`)
- **Purpose:** Repeatable operational workflow, QA gate, or agent SOP compiled from approved playbooks.

## 6. Lesson / Retrospective Page (`page_type: "lesson"`, ID prefix `PAGE-LES-*`)
- **Purpose:** Validated retrospective learning, failure mode, or benchmark outcome from `06 - Performance and Learning`.

## 7. Evidence / Source Page (`page_type: "evidence_source"`, ID prefix `PAGE-SRC-*`)
- **Purpose:** Index and metadata summary of an authoritative or research source (`EVD-*`).
- **Guardrail:** Metadata-only when underlying source content is `restricted` or `owner_only`; external excerpts are treated strictly as untrusted data.
