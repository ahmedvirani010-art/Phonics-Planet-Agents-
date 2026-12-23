# Phonics Planet OS: System Design

**This is the authoritative architecture description.** Other documents and their status are listed in [`docs/README.md`](../README.md).

## 1. Precedence

When two sources disagree, the higher one wins for its subject.

| Subject | Authority |
|---|---|
| Runtime behaviour and data shape | Code and [`schemas/`](../../schemas/) |
| Permissions and approval authority | [`governance/`](../../governance/) |
| Agent instructions | The order in [`AGENTS.md`](../../AGENTS.md) §1 |
| Architecture | This document, then [ADR-0001](./adr-0001-memory-architecture.md) |
| Operations | The [rollout and writer runbook](./mem-06-08-design-and-runbook.md) |

Historical documents never override any of these. A mismatch between this document and the code is a defect in this document.

## 2. Environments

| Environment | Holds |
|---|---|
| Google Drive (`Phonics Planet OS/`) | All business memory, in 13 layer folders: `00` to `11`, and `99 - Archive` |
| GitHub (this repository) | Definitions, skills, workflows, schemas, governance, Python services and synthetic tests. No business data or credentials |
| Local workspace | Temporary work only |

## 3. What runs

The repository is a library plus agent definitions. It has no server and no scheduler. The command-line entry points are the validator, the inventory and the evaluation scripts, and the Learning Commons bridge.

```mermaid
flowchart TB
  subgraph Definitions
    AG[agents/] --- SK[skills/] --- WF[workflows/] --- GV[governance/]
  end
  subgraph Core
    CO[registry, workflow engine, identity, config]
  end
  subgraph Services
    MS[MemoryService]
    CS[ConsistencyService]
    HR[HybridRetrievalService]
    KW[Wiki and graph]
    OL[Observation learning]
    RC[RolloutController]
    GS[GovernanceService]
  end
  TR[DriveTransport]
  DR[(Google Drive)]
  Definitions --> CO
  CO --> Services
  MS --> CS
  MS --> HR
  MS --> KW
  MS --> OL
  RC --> MS
  CS --> GS
  MS --> TR
  CS --> TR
  TR --> DR
```

## 4. Component map

### Core

| Module | Role |
|---|---|
| `core/agent_registry.py` | Loads agent definitions |
| `core/agent_integrity.py` | Agent rules from [`agent-registry-policy.yaml`](../../governance/agent-registry-policy.yaml) |
| `core/component_integrity.py` | Skill, pipeline-contract and exception checks |
| `core/doc_integrity.py` | Documentation checks |
| `core/code_integrity.py` | Secret, dependency, duplicate-ID, removed-name and test-reach checks |
| `core/findings.py` | Validator findings and rule table |
| `core/timeutil.py` | UTC timestamp format |
| `core/workflow_engine.py` | Loads and checks pipeline definitions. It does not execute them |
| `core/identity.py` | Signed actor identity |
| `core/execution_context.py` | Context passed between services |
| `core/config.py` | Settings from environment variables |
| `core/logging.py` | Structured logging with secret redaction |
| `core/exceptions.py` | Error types |

### Memory services

| Module | Role |
|---|---|
| `services/memory_service.py` | Entry point for reading and writing memory |
| `services/consistency_service.py` | Governed writes: lock, epoch, conflicts, compensation |
| `services/writer_lock.py` | Single-writer lease and fencing |
| `services/memory_authz.py` | Authorisation and classification clearance |
| `services/memory_audit.py` | Append-only audit events. In memory unless a Drive logger is passed in |
| `services/memory_taxonomy.py` | Vocabularies, classification and time rules |
| `services/memory_interfaces.py` | Service protocols |
| `services/memory_cache.py` | Permission-scoped cache |
| `services/memory_backup.py` | Snapshot and restore of derived records |
| `services/session_memory.py` | Session and working memory |
| `services/canonical_registry.py` | Canonical ID formats and references |
| `services/validation_service.py` | JSON Schema validation and lifecycle transitions |

### Knowledge, retrieval, learning, rollout

| Module | Role |
|---|---|
| `services/knowledge_wiki_service.py` | Compiled wiki with claim provenance |
| `services/graph_memory_service.py` | Entities, relationships and history |
| `services/retrieval_service.py` | Hybrid retrieval |
| `services/retrieval_filters.py` | Request, authority, metadata and time filters |
| `services/retrieval_semantic.py` | Local TF-IDF similarity |
| `services/retrieval_ranker.py` | Ranking and context budget |
| `services/retrieval_explainability.py` | Explanations that leak nothing restricted |
| `services/retrieval_evaluation.py` | Retrieval quality and latency measures |
| `services/memory_evaluation_suite.py` | Evaluation gates and baseline regression |
| `services/observation_learning_service.py` | Observations and governed promotion |
| `services/rollout_controller.py` | Rollout phases, reconciliation and rollback |

### Governance, integrations, scripts

| Module | Role |
|---|---|
| `services/governance_service.py` | Default-deny action allowlist, write folders from the [permission contract](../../governance/permission-contract.yaml), audit |
| `services/approval_service.py` | Approval record verification, including the owner signature |
| `services/write_guard.py` | Which records only their service may write, and what a record may claim |
| `services/content_safety.py` | Prompt-injection detection |
| `services/handoff_service.py` | Handoff validation. No runtime caller |
| `integrations/google_drive/drive_memory.py` | `DriveMemoryClient`: governed records, QA gates and the pipeline's storage |
| `integrations/command_centre/gateway.py` | `ExecutiveCommandCentre`: owner view and owner actions ([contract](../contracts/executive-command-centre-contract.md)) |
| `integrations/google_drive/transport.py` | In-memory, local-folder, read-only CLI and single-writer transports |
| `integrations/plugins/registry.py` | Plugin manifest loading. No runtime caller |
| `scripts/validation/validate_repo.py` | Integrity gate; fails on critical or high findings |
| `scripts/validation/system_inventory.py` | Inventory and reference graph |
| `scripts/evaluation/run_memory_eval.py` | Evaluation gate run by CI |
| `scripts/evaluation/sign_approval.py` | Owner signs an approval record |

## 5. Agents

`agent-chief-of-staff` orchestrates. It owns intake, prioritisation, delegation, deliverable QA, the master index and the owner approval queue. These are instructions to the agent, not services. Five specialists: customer intelligence, product innovation, SEO marketplace, AEO brand authority, faceless marketing. Educational quality review is a separate on-demand skill; authoring agents do not approve their own work.

The stages are in [`end-to-end-product-pipeline.yaml`](../../workflows/end-to-end-product-pipeline.yaml).

## 6. Retrieval

`MemoryService.retrieve()` picks the path from the rollout state. The two paths return different response types.

```mermaid
flowchart LR
  A[retrieve] --> B{active_retrieval_mode}
  B -->|hybrid: pilot, production| H[retrieve_hybrid]
  B -->|otherwise, or no state| C[retrieve_context]
```

Phases: `legacy`, `shadow`, `pilot`, `production`, `rolled_back`. `retrieve_hybrid()` refuses to run outside `pilot` and `production`. `retrieve_context()` and `retrieve_hybrid()` deny records without a valid classification. The direct reads differ: `get_record()` denies knowledge records and treats protected folders as owner-only, while other records, `load_checkpoint()` and `get_master_index()` default to `internal`.

## 7. Write path

`create_record()` and `update_record()` go through `ConsistencyService`.

```mermaid
flowchart TB
  A[Caller] --> B{Protected layer or forbidden folder?}
  B -->|yes| X[Deny]
  B -->|no| C[Verify identity, governance and clearance]
  C --> D[Take writer lock]
  D --> E[Idempotency, epoch and conflict checks]
  E --> F[Validate schema, write, verify]
  F --> G[Advance epoch and audit]
  F -->|failure| R[Compensate]
```

Specialists and the QA skill write only where the permission contract allows, and an append never changes an existing record. The Chief of Staff is not held to the contract's folder verbs.

[`write_guard.py`](../../services/write_guard.py) applies to every `MemoryService` write. Only their own service writes promotion proposals, consumed approvals and rollout state. Only the QA skill or owner writes an educational QA verdict. Specialists cannot create or change a record marked approved or validated, whatever its type. On initiatives and tasks they can edit assigned work but not the approval fields, and cannot move an initiative into an approved status. In the decisions folder they write only decisions, approvals and change proposals. The record ID prefix fixes the schema, not the folder. Outside the decisions folder, a specialist can put an unsettled record of another type in any folder they may write ([#68](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/68)). They cannot correct their own observation with `update_record()`.

`GDriveCliTransport` is read-only. Production writes need `SingleWriterDriveTransport` with a designated writer; see the runbook.

## 8. External dependencies

| Dependency | Use |
|---|---|
| `gdrive` CLI with its own OAuth | Production reads and writes |
| `PP_*` variables, see [`.env.example`](../../.env.example) | Configuration |
| `PP_OWNER_APPROVAL_KEY` | Signs and checks every owner approval. Without it they are all refused. Keep it out of agent environments |
| Learning Commons MCP ([plugin](../../.agents/plugins/learning-commons/plugin.json)), `LCOMMON_API_KEY` | Academic standards lookup |
| `jsonschema`, `PyYAML` | Runtime Python packages |

## 9. Owner-only steps

- Approve material changes ([change control](../../governance/change-control.md)).
- Sign each owner approval with `scripts/evaluation/sign_approval.py`. The same key checks the signature, so an owner-gated action must run where agents cannot read the key.
- Approve live Drive writes, migration or backfill.
- Move rollout to `production`, with a passing report on an owner-reviewed dataset.
- Merge pull requests.

## 10. Ownership and exceptions

The owner holds material decisions. Change classes and approvers are in [change control](../../governance/change-control.md). Validator exceptions live in [`integrity-exceptions.yaml`](../../governance/integrity-exceptions.yaml), each with an owner, a reason and a review date. CI fails after that date. Only medium and low findings can be waived. Rule IDs are in [`findings.py`](../../core/findings.py).

## 11. Not enforced or not finished

| Gap | Issue |
|---|---|
| No code reads a QA verdict or owner approval at a pipeline gate | [#58](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/58) |
| No lifecycle for workflows, tools or plugins | [#59](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/59) |
| `retrieve_context()` still serves pre-pilot phases | [#52](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/52) |
| Existing knowledge records need classification | [#53](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/53) |
| Anonymous reads are not denied by default | [#54](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/54) |
| Controls on `main` are not in this line | [#62](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/62) |
| Whoever holds the approval key can sign approvals | [#63](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/63) |
| One approval can be used for any target | [#64](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/64) |
| Handoffs are not authenticated | [#65](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/65) |
| The validator misses some secrets and permission changes | [#66](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/66) |
| Chief of Staff is exempt from folder verbs | [#67](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/67) |
| Record types are not limited per folder | [#68](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/68) |
| Some behaviour is not tested; see [test coverage](./sys-06-test-coverage.md) | [#30](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/30) |
