# SYS-01: System Integrity Audit

> **Historical record.** Baseline taken before remediation. Not current instructions. See the [system design](./system-overview.md).

Issue: [#25](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/25). Baseline: `e4a31f6` plus the SYS-01 files. Owner of all findings: `ahmedvirani010-art`.

## Reproduce

```bash
python scripts/validation/system_inventory.py --out outputs/system-inventory
```

`inventory.json` lists every file. `graph.json` lists every edge with source line. `findings.json` lists the findings below.

## Summary

- Files: 199. Edges: 1918.
- Findings: 0 high, 17 medium, 21 low, 9 info.
- No unresolved internal import, link, agent, skill or schema reference was detected.
- No byte-identical files.
- Nothing was deleted or changed at runtime.

| Type | Files |
|---|---|
| agent | 30 |
| ci | 1 |
| config | 3 |
| doc | 14 |
| fixture | 4 |
| governance | 4 |
| module | 41 |
| plugin | 3 |
| prompt | 12 |
| schema | 27 |
| script | 6 |
| skill | 10 |
| test | 31 |
| tool | 6 |
| workflow | 7 |

| Lifecycle | Files |
|---|---|
| example | 1 |
| fixture | 4 |
| historical | 7 |
| migration | 1 |
| production | 155 |
| test | 31 |

| Edge kind | Edges |
|---|---|
| allows-agent | 36 |
| assigned_workflows | 15 |
| authorizes-tool | 28 |
| commissioned_by | 1 |
| coordinated_by | 1 |
| depends-on | 12 |
| dynamic-load | 81 |
| gate | 11 |
| has-stage | 11 |
| import | 369 |
| import-package | 293 |
| link | 103 |
| mention | 433 |
| orchestrates | 5 |
| orchestrator | 1 |
| outputs | 25 |
| owned_workflows | 5 |
| owner | 8 |
| path-literal | 37 |
| reports-to | 6 |
| reviewed_by | 1 |
| schema-dynamic | 6 |
| schema-literal | 317 |
| schema-ref | 71 |
| schema-validate | 37 |
| uses-skill | 5 |

## Dependency summary

Resolved, non-prose edges between top-level areas. Tests excluded.

```mermaid
flowchart LR
    core["core"] -->|54| agents["agents"]
    core["core"] -->|1| workflows["workflows"]
    integrations["integrations"] -->|4| dot_agents[".agents"]
    integrations["integrations"] -->|12| core["core"]
    integrations["integrations"] -->|5| services["services"]
    scripts["scripts"] -->|10| core["core"]
    scripts["scripts"] -->|1| integrations["integrations"]
    scripts["scripts"] -->|11| services["services"]
    scripts["scripts"] -->|1| workflows["workflows"]
    services["services"] -->|42| core["core"]
    services["services"] -->|1| governance["governance"]
    services["services"] -->|6| integrations["integrations"]
    services["services"] -->|55| schemas["schemas"]
    skills["skills"] -->|34| agents["agents"]
    workflows["workflows"] -->|10| agents["agents"]
    workflows["workflows"] -->|6| skills["skills"]
```

## Findings

### Medium (17)

| ID | Class | Subject | Evidence | Manual check | Issue |
|---|---|---|---|---|---|
| `SYS01-c5dfdfcc` | duplicate-code | function bodies | `core/execution_context.py:11`, `services/consistency_service.py:51`, `services/memory_audit.py:13`, `services/memory_evaluation_suite.py:28`, `services/observation_learning_service.py:66`, `services/rollout_controller.py:38` | Real. Same UTC formatting helper repeated. Consolidate. | [#29](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/29) |
| `SYS01-fd8984ee` | duplicate-code | function bodies | `core/identity.py:36`, `services/memory_taxonomy.py:69`, `services/writer_lock.py:47` | Real. Same UTC formatting helper repeated. Consolidate. | [#29](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/29) |
| `SYS01-59ddb4a1` | duplicate-code | function bodies | `integrations/google_drive/transport.py:48`, `integrations/google_drive/transport.py:790` | Real. Same property on two transport classes. | [#29](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/29) |
| `SYS01-55a93aa1` | orphan | `docs/architecture/mem-06-08-design-and-runbook.md` | `docs/architecture/mem-06-08-design-and-runbook.md` | Unlinked document. Keep; link from an index. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-a27faae9` | orphan | `docs/architecture/mem-schema-migration.md` | `docs/architecture/mem-schema-migration.md` | Unlinked document. Keep; link from an index. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-546e1999` | orphan | `docs/architecture/system-overview.md` | `docs/architecture/system-overview.md` | Unlinked document. Keep; link from an index. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-2107836e` | orphan | `docs/architecture/wiki-page-templates.md` | `docs/architecture/wiki-page-templates.md` | Unlinked document. Keep; link from an index. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-aec6c677` | orphan | `governance/change-control.md` | `governance/change-control.md` | Unlinked document. Keep; link from an index. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-d897d5a6` | orphan | `skills/shared/deliverable-quality-assurance/SKILL.md` | `skills/shared/deliverable-quality-assurance/SKILL.md` | Not named by any workflow or agent. A host may load it by description. Keep; wire or deprecate. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-2205ce85` | orphan | `skills/shared/initiative-prioritization/SKILL.md` | `skills/shared/initiative-prioritization/SKILL.md` | Not named by any workflow or agent. A host may load it by description. Keep; wire or deprecate. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-2d82f5c5` | orphan | `skills/shared/knowledge-promotion/SKILL.md` | `skills/shared/knowledge-promotion/SKILL.md` | Not named by any workflow or agent. A host may load it by description. Keep; wire or deprecate. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-77492d96` | orphan | `skills/shared/task-delegation/SKILL.md` | `skills/shared/task-delegation/SKILL.md` | Not named by any workflow or agent. A host may load it by description. Keep; wire or deprecate. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-e94e0ecc` | unreachable | `integrations/google_drive/drive_memory.py` | `integrations/google_drive/drive_memory.py` | Compatibility facade, used by tests only. Migrate tests before removal. | [#26](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/26) |
| `SYS01-36192744` | unreachable | `scripts/governance/enforcer.py` | `scripts/governance/enforcer.py` | Compatibility facade, used by tests only. Migrate tests before removal. | [#26](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/26) |
| `SYS01-1fb28ab7` | unreachable | `scripts/validation/schema_validator.py` | `scripts/validation/schema_validator.py` | Compatibility facade, used by tests only. Migrate tests before removal. | [#26](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/26) |
| `SYS01-e590b114` | unreachable | `services/handoff_service.py` | `services/handoff_service.py` | Real implementation with no runtime caller. Handoffs are not enforced by any entrypoint. Keep. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-fd8e43c0` | unreachable | `services/retrieval_evaluation.py` | `services/retrieval_evaluation.py` | Evaluation helper used by tests. Keep. | [#30](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/30) |

### Low (21)

| ID | Class | Subject | Evidence | Manual check | Issue |
|---|---|---|---|---|---|
| `SYS01-f9f143e1` | duplicate-prose | repeated line | `agents/aeo-brand-authority/MEMORY.md:14`, `agents/customer-intelligence/MEMORY.md:14`, `agents/faceless-marketing/MEMORY.md:14` | Intentional boilerplate. Drift risk across agents. | [#27](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/27) |
| `SYS01-e6a20dfe` | duplicate-prose | repeated line | `agents/aeo-brand-authority/MEMORY.md:6`, `agents/customer-intelligence/MEMORY.md:6`, `agents/faceless-marketing/MEMORY.md:6` | Intentional boilerplate. Drift risk across agents. | [#27](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/27) |
| `SYS01-e6a20dfe` | duplicate-prose | repeated line | `agents/product-innovation/MEMORY.md:6`, `agents/seo-marketplace/MEMORY.md:6` | Intentional boilerplate. Drift risk across agents. | [#27](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/27) |
| `SYS01-c34bd515` | duplicate-prose | repeated line | `agents/aeo-brand-authority/AGENTS.md:3`, `agents/customer-intelligence/AGENTS.md:3`, `agents/faceless-marketing/AGENTS.md:3`, `agents/product-innovation/AGENTS.md:3`, `agents/seo-marketplace/AGENTS.md:3` | Intentional boilerplate. Drift risk across agents. | [#27](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/27) |
| `SYS01-65ca7926` | orphan | `schemas/memory-update.schema.json` | `schemas/memory-update.schema.json` | Keep. Listed in the version registry. Confirm a runtime producer. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-27042800` | orphan | `schemas/quality-review.schema.json` | `schemas/quality-review.schema.json` | Keep. Listed in the version registry. Confirm a runtime producer. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-8b800d78` | orphan | `schemas/retrieval-benchmark.schema.json` | `schemas/retrieval-benchmark.schema.json` | Keep. Listed in the version registry. Confirm a runtime producer. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-90fcbf32` | orphan | `schemas/retrieval-profile.schema.json` | `schemas/retrieval-profile.schema.json` | Keep. Listed in the version registry. Confirm a runtime producer. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-4b2b1d79` | orphan | `schemas/retrieval-result.schema.json` | `schemas/retrieval-result.schema.json` | Keep. Listed in the version registry. Confirm a runtime producer. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-553f78c8` | unclear-ownership | `.agents/plugins/learning-commons/mcp_bridge.py` | `.agents/plugins/learning-commons/mcp_bridge.py` | Real. Declare an owner. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-12ac03ec` | unclear-ownership | `.agents/plugins/learning-commons/mcp_config.json` | `.agents/plugins/learning-commons/mcp_config.json` | Real. Declare an owner. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-158e04c6` | unclear-ownership | `.agents/plugins/learning-commons/plugin.json` | `.agents/plugins/learning-commons/plugin.json` | Real. Declare an owner. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-4fab30ed` | unclear-ownership | `governance/approval-workflow.yaml` | `governance/approval-workflow.yaml` | Real. Declare an owner. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-51ad9ae0` | unclear-ownership | `governance/change-control.md` | `governance/change-control.md` | Real. Declare an owner. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-11196dc3` | unclear-ownership | `governance/technical-guardrails.md` | `governance/technical-guardrails.md` | Real. Declare an owner. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-f13690f2` | undefined-tool | tool:etsy_read_only | `agents/customer-intelligence/TOOLS.yaml:27`, `agents/product-innovation/TOOLS.yaml:27`, `agents/seo-marketplace/TOOLS.yaml:27` | External capability name. No repo contract to validate against. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-8595a039` | undefined-tool | tool:github | `agents/chief-of-staff/TOOLS.yaml:18` | External capability name. No repo contract to validate against. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-84c7dbc6` | undefined-tool | tool:google_docs | `agents/aeo-brand-authority/TOOLS.yaml:17`, `agents/chief-of-staff/TOOLS.yaml:12`, `agents/customer-intelligence/TOOLS.yaml:20`, `agents/faceless-marketing/TOOLS.yaml:17`, `agents/product-innovation/TOOLS.yaml:20`, `agents/seo-marketplace/TOOLS.yaml:20` | External capability name. No repo contract to validate against. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-c1f6d7ad` | undefined-tool | tool:google_drive | `agents/aeo-brand-authority/TOOLS.yaml:5`, `agents/chief-of-staff/TOOLS.yaml:5`, `agents/customer-intelligence/TOOLS.yaml:5`, `agents/faceless-marketing/TOOLS.yaml:5`, `agents/product-innovation/TOOLS.yaml:5`, `agents/seo-marketplace/TOOLS.yaml:5` | External capability name. No repo contract to validate against. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-8c3cdbde` | undefined-tool | tool:google_sheets | `agents/aeo-brand-authority/TOOLS.yaml:19`, `agents/chief-of-staff/TOOLS.yaml:14`, `agents/customer-intelligence/TOOLS.yaml:16`, `agents/faceless-marketing/TOOLS.yaml:19`, `agents/product-innovation/TOOLS.yaml:16`, `agents/seo-marketplace/TOOLS.yaml:16` | External capability name. No repo contract to validate against. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-e2c37bfd` | undefined-tool | tool:web_research | `agents/aeo-brand-authority/TOOLS.yaml:23`, `agents/customer-intelligence/TOOLS.yaml:22`, `agents/faceless-marketing/TOOLS.yaml:23`, `agents/product-innovation/TOOLS.yaml:22`, `agents/seo-marketplace/TOOLS.yaml:22` | External capability name. No repo contract to validate against. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |

### Info (9)

| ID | Class | Subject | Evidence | Manual check | Issue |
|---|---|---|---|---|---|
| `SYS01-41d2af1b` | orphan | `docs/architecture/mem-01-03-integration-plan.md` | `docs/architecture/mem-01-03-integration-plan.md` | Historical record. Retain. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-86a5b725` | orphan | `docs/architecture/mem-04-05-completion-report.md` | `docs/architecture/mem-04-05-completion-report.md` | Historical record. Retain. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-81009e17` | orphan | `docs/architecture/mem-06-08-implementation-report.md` | `docs/architecture/mem-06-08-implementation-report.md` | Historical record. Retain. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-6a6d1282` | orphan | `docs/architecture/mem-06-08-remediation-audit.md` | `docs/architecture/mem-06-08-remediation-audit.md` | Historical record. Retain. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-4ba6d2ae` | orphan | `docs/prd/memory-architecture-prd-issues-15-17.md` | `docs/prd/memory-architecture-prd-issues-15-17.md` | Historical record. Retain. | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-b30b2f0c` | orphan | `schemas/decision.schema.json` | `schemas/decision.schema.json` | Keep. Listed in the version registry. Confirm a runtime producer. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-ddedea21` | orphan | `schemas/evidence.schema.json` | `schemas/evidence.schema.json` | Keep. Listed in the version registry. Confirm a runtime producer. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-01ebc290` | orphan | `schemas/initiative.schema.json` | `schemas/initiative.schema.json` | Keep. Listed in the version registry. Confirm a runtime producer. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-0c94b419` | orphan | `schemas/task.schema.json` | `schemas/task.schema.json` | Keep. Listed in the version registry. Confirm a runtime producer. | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |

## Manual observations

Not detected by the tool.

| ID | Severity | Observation | Evidence | Issue |
|---|---|---|---|---|
| `SYS01-M01` | medium | CI does not run on push to `main`. | `.github/workflows/memory-eval.yml` | [#32](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/32) |
| `SYS01-M02` | medium | Agent workflow IDs are declarations only. Nothing defines or executes them. | `agents/*/WORKFLOWS.yaml` | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-M03` | medium | Pipeline gate names are free text. The engine checks only the QA and owner-approval stages. | `core/workflow_engine.py` | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-M04` | low | `approval-workflow.yaml` is not read by any Python code. | `governance/approval-workflow.yaml` | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |
| `SYS01-M05` | low | No agent, skill or workflow names the Learning Commons plugin. | `.agents/plugins/learning-commons/` | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| `SYS01-M06` | low | README names a stale current branch. | `README.md` | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) |

All findings map to existing issues. No new issues are needed.

## Limits

- Static analysis only. Runtime context and tool use belong to [#43](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/43).
- Current checkout only. Other branches and Google Drive are not inspected ([#41](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/41)).
- Reflection and computed paths are not followed. Computed schema names appear as `dynamic:schema_name`.
- "Unreachable" means no script, CI, workflow or plugin file in this repository leads to it. External callers are invisible.
- Prose mentions count against orphan status, so orphans may be under-reported.
- Duplicate detection finds exact matches only.
- `schema-literal` edges are weak: a dictionary key such as `"provenance"` also matches. They never affect reachability or schema consumer checks.
