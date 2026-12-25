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

The repository is a library plus agent definitions. It has no server and no scheduler. A host must call `WorkflowRunner` and `ExecutiveCommandCentre`; nothing here starts them. The command-line entry points are the validator, the inventory and the evaluation scripts, the Learning Commons bridge, the guided run and the two quality checks.

**Guided run.** [`guided_run.py`](../../scripts/workflow/guided_run.py) lets one session work through the pipeline role by role. Records stay in a folder outside the repository, and every save passes the same `WritePolicy`. It shows the next step, checks saved work, sends failed reviews back to their author stage, and ends at owner approval without publishing. [`guided_target.py`](../../scripts/workflow/guided_target.py) holds the steps of the eleven-role pipeline: the owner also signs the start of the work and the exact specification that passed QA. It works out its position from saved records, never from checkpoints. Between specification QA and the listing, it also asks for a check of the finished files. A listing, AEO or marketing record goes back to its author stage when its specification changes. Records that state different positions (go, change, stop) wait for an approved decision that states its own position and names the records it overrules. `report` builds progress from saved records.

**Separate QA reviewer.** [`independent-qa-reviewer`](../../.claude/agents/independent-qa-reviewer.md) is the only agent that Claude Code can start here. It can read files and nothing else. A QA pass in a guided run needs its review of the exact version, and a person must answer each S1 or S2 finding. It does not replace the teacher. Two limits: the main session starts it and saves its answer, so the code cannot prove the answer is unchanged, and it runs on the same kind of model as the author, so it can miss the same errors.

- [`check_decodable.py`](../../scripts/quality/check_decodable.py) sorts every word into regular, taught exception or untaught. It checks spelling, not sound.
- [`check_files.py`](../../scripts/quality/check_files.py) checks pages, paper size, fonts, text and hash of finished PDFs. It needs `pypdf`. It cannot judge pictures or layout.
- [`hash_files.py`](../../scripts/quality/hash_files.py) lists name, size, pages and SHA-256 of the finished files in one folder, for the file manifest.

**Limits.** These rules protect only work that goes through this code. They cannot stop a manual edit in Drive or Etsy, and `human_reviewer` is a name, not proof of identity.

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
    CS[CrossAgentConsistencyCoordinator]
    HR[HybridRetrievalService]
    KW[Wiki and graph]
    OL[Observation learning]
    RC[RolloutController]
    GS[GovernanceService]
  end
  subgraph Pipeline
    WR[WorkflowRunner]
    CC[ExecutiveCommandCentre]
    DC[DriveMemoryClient]
    GE[GovernanceEnforcer]
  end
  WP[WritePolicy]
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
  CO --> Pipeline
  WR --> DC
  CC --> DC
  DC --> GE
  DC --> WP
  MS --> WP
  DC --> TR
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
| `core/agent_actions.py` | What each actor may do, from [`agent-actions.yaml`](../../governance/agent-actions.yaml). Only `active` agents get their row; both Drive clients use it |
| `core/pipeline_profiles.py` | Stages, owners, gates and folders of each pipeline, and which one is active. `SWITCH_DATE` decides which verdicts of the earlier QA skill still count |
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
| `services/governance_service.py` | Default-deny actions from `core/agent_actions.py`, write folders from the [permission contract](../../governance/permission-contract.yaml), audit. Refuses owner-gated actions |
| `services/approval_service.py` | Approval record verification, including the owner signature |
| `core/write_policy.py` | The one set of write rules both Drive clients call: folders, record types, ownership, approved and validated claims, QA completion gate |
| `core/review_scope.py` | Records the QA skill may open because a deliverable under review names them. Links in QA's own reports do not count, and working memory never opens. Under the target hierarchy: need-to-know for every role below the Chief of Staff |
| `core/authority_integrity.py` | Checks that no contract, instruction or step grants authority the policy withholds |
| `core/canonical.py` | Drive path normalization and the content hash approvals and QA bind to |
| `services/content_safety.py` | Prompt-injection detection |
| `services/handoff_service.py` | Handoff validation. No runtime caller |
| `integrations/google_drive/drive_memory.py` | `DriveMemoryClient`: governed records, QA gates and the pipeline's storage |
| `integrations/command_centre/gateway.py` | `ExecutiveCommandCentre`: owner view and owner actions ([contract](../contracts/executive-command-centre-contract.md)) |
| `integrations/google_drive/transport.py` | In-memory, local-folder, read-only CLI and single-writer transports |
| `integrations/plugins/registry.py` | Plugin manifest loading. No runtime caller |
| `integrations/base.py` | Adapter, capability and result types |
| `integrations/registry.py` | `ToolRegistry`: authorisation, approvals and audit for external tools. No runtime caller |
| `integrations/audit.py` | Hash-chained integration audit store |
| `integrations/bootstrap.py` | Builds the registry and adapters |
| `integrations/etsy/adapter.py` | Etsy, read only |
| `integrations/playwright/adapter.py` | Allowlisted public web research |
| `integrations/canva/adapter.py` | Canva over MCP |
| `integrations/profittree/adapter.py` | ProfitTree over MCP |
| `scripts/governance/enforcer.py` | `GovernanceEnforcer`: signed sessions, owner approvals and the single-use execution ledger |
| `scripts/validation/schema_validator.py` | Schema and lifecycle validation used by `DriveMemoryClient` |
| `scripts/validation/validate_repo.py` | Integrity gate; fails on critical or high findings |
| `scripts/validation/system_inventory.py` | Inventory and reference graph |
| `scripts/evaluation/run_memory_eval.py` | Evaluation gate run by CI |
| `scripts/approval/owner-signing-page.html` | Offline page where the owner makes a key and signs an approval |

## 5. Agents

`agent-chief-of-staff` orchestrates. It owns intake, prioritisation, the decisions between stages, QA commissions, the master index and the owner approval queue. Two roles report to it. `agent-product-director` runs the product stages and assigns six specialists: opportunity, customer, instructional, product architect, listing, performance. `agent-independent-qa` reviews, and takes work only from the Chief of Staff. These are instructions to the agents, not services. No author approves its own work.

The stages are in [Phase 1](../../workflows/product-lifecycle-phase-1.yaml). `WorkflowRunner` runs them and stops at a missing, failed or stale QA record or approval. Gates marked `manual` there are checks an agent makes; code does not enforce them. [Phase 2](../../workflows/product-lifecycle-phase-2.yaml) adds marketing and is `planned`. The [earlier pipeline](../../workflows/end-to-end-product-pipeline.yaml) and four earlier agents are `deprecated`. The engine refuses to load either file.

**Going back.** Reverting the switch commit restores the earlier agents and pipeline. Records made since stay readable. The test suite rehearses this on a scratch copy, on made-up records only.

Agents, skills, schemas, workflows, tools and plugins carry a status. The validator and loaders refuse a reference to a deprecated one. The host loads plugins by itself, so also remove a deprecated plugin's folder. A `planned` agent takes no delegation, stage or handoff. Tools and their status are in the [registry policy](../../governance/agent-registry-policy.yaml).

## 6. Retrieval

`MemoryService.retrieve()` picks the path from the rollout state. The two paths return different response types.

```mermaid
flowchart LR
  A[retrieve] --> B{active_retrieval_mode}
  B -->|hybrid: pilot, production| H[retrieve_hybrid]
  B -->|otherwise, or no state| C[retrieve_context]
```

Phases: `legacy`, `shadow`, `pilot`, `production`, `rolled_back`. `retrieve_hybrid()` refuses to run outside `pilot` and `production`. `retrieve_context()` and `retrieve_hybrid()` deny records without a valid classification. The direct reads differ: `get_record()` denies knowledge records and treats protected folders as owner-only, while other records, `load_checkpoint()` and `get_master_index()` default to `internal`. A record read through `MemoryService` or `DriveMemoryClient` without a verified caller is denied, unless `MemoryService` was built with `strict_auth=False`. Both apply classification clearance. Both also keep working memory to its own agent, the Chief of Staff and the owner, and a checkpoint to the agent that saved it. Direct reads, search and context packages check every folder against the [permission contract](../../governance/permission-contract.yaml). Independent QA reads the index, the constitution, shared knowledge, research and deliverables. It opens any other record only if its commission or the work under review names it ([`review_scope.py`](../../core/review_scope.py)). `DriveMemoryClient` treats a record with no classification as readable.

The `from_switch` part of the permission contract is in force. It lets a role open its own records, and a record that somebody else names in its open task or handoff. It shuts shared checkpoints to all but the Chief of Staff and the agent that saved them.

## 7. Write path

`create_record()` and `update_record()` go through `CrossAgentConsistencyCoordinator`.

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

Two clients write records: `DriveMemoryClient` (pipeline, command centre) and `MemoryService` (knowledge, retrieval, learning). Both call [`write_policy.py`](../../core/write_policy.py) before each record write, as do observation promotion and conflict resolution. It decides:

- **Folder.** Specialists write inside their `TOOLS.yaml` scope. The Chief of Staff writes where the [permission contract](../../governance/permission-contract.yaml) lets it: not the constitution, and in working memory only checkpoints.
- **Record type.** The ID prefix fixes the schema, the file is named after the ID, a record never replaces one with another ID, and each folder accepts listed types only.
- **Assignment.** Specialists change only their own tasks, initiatives and deliverables. They create no tasks or initiatives, and cannot change another agent's handoff or evidence.
- **Claims.** A file only takes the record its name says. Only the owner writes or changes owner instructions, approved approvals, owner-reserved decisions and change proposals, and authoritative knowledge. The Chief of Staff may only triage an instruction, and apply an owner-approved proposal. Specialists sign evidence, handoffs and knowledge as themselves and change no one else's. Changed content loses its acceptance, and only the owner moves a deliverable off an initiative. Specialists cannot mark anything approved, validated, accepted or QA-passed, or approve an initiative. Only the owner lowers a classification.
- **QA.** Only the QA skill or owner writes an educational or claim QA verdict, and only under its own name. An initiative is completed, or created as completed, only with passing QA on the current content of every product specification that carries its ID.
- **Handoffs.** The sender must be the writer. Specialists hand off only to the Chief of Staff.

An append never changes an existing record, so a specialist corrects an observation by adding a new one. Services that own a record type (graph, wiki, promotions, rollout) write it themselves under their own checks.

**Owner-gated actions** run only through `GovernanceEnforcer.reserve_execution`. It reads the approval from Drive and checks the owner signature, action, stage, scope, target ID, version and content. Each single-use approval works once, and an action payload needs its own hash in the approval. Approval conditions are confirmed by the calling code, not proven. The [workflow runner](../../scripts/workflow/runner.py) uses it at stage 10, checks that the approved target is one of this initiative's QA-checked deliverables, and rechecks passed QA before every later stage. It publishes nothing for an initiative that is missing, blocked, waiting on the owner, completed or stopped.

Two classes are named `GDriveCliTransport`. The one in `transport.py` is read-only; `MemoryService` writes to production through `SingleWriterDriveTransport` with a designated writer (see the runbook). The one in `drive_memory.py`, used by `DriveMemoryClient`, writes only when built with `allow_writes=True`, and does not use that writer lease.

## 8. External dependencies

| Dependency | Use |
|---|---|
| `gdrive` CLI with its own OAuth | Production reads and writes |
| `PP_*` variables, see [`.env.example`](../../.env.example) | Configuration |
| `owner-approval-key.json` in `governance/` | Owner's public key. Checks every owner approval. Missing or damaged, they are all refused |
| Learning Commons MCP ([plugin](../../.agents/plugins/learning-commons/plugin.json)), `LCOMMON_API_KEY` | Academic standards lookup |
| `cryptography`, `jsonschema`, `PyYAML` | Runtime Python packages |

## 9. Owner-only steps

- Approve material changes ([change control](../../governance/change-control.md)).
- Sign each owner approval with the [offline signing page](../../scripts/approval/owner-signing-page.html). Steps are in the [runbook](./mem-06-08-design-and-runbook.md#5-owner-approval-key). The signing key never leaves the owner's device.
- Approve live Drive writes, migration or backfill.
- Move rollout to `production`, with a passing report on an owner-reviewed dataset.
- Merge pull requests.

## 10. Ownership and exceptions

The owner holds material decisions. Change classes and approvers are in [change control](../../governance/change-control.md). Validator exceptions live in [`integrity-exceptions.yaml`](../../governance/integrity-exceptions.yaml), each with an owner, a reason and a review date. CI fails after that date. Only medium and low findings can be waived. Rule IDs are in [`findings.py`](../../core/findings.py).

## 11. Not enforced or not finished

| Gap | Issue |
|---|---|
| `retrieve_context()` still serves pre-pilot phases | [#52](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/52) |
| The QA skill opens a named record only when the file name is the record ID. Research files kept under another name stay closed to it | [#69](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/69) |
| Existing knowledge records need classification | [#53](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/53) |
| Only the owner's private key can sign approvals, but a session that can edit the repository could replace the public key in its own copy | [#63](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/63) |
| The rules bind agents that call this code, not code running in the same process. That code can reach `transport` directly, issue any principal, pass its own `now`, or call methods that take no verified caller: the lease methods, `execute_mutation`, `bump_epoch`, `verify_approval`, `verify_write`, `verify_deliverable_qa`, rollout snapshot and reconciliation, wiki and merge-log reads, and `cleanup_expired`. The repository has no process boundary, so these rules bind an agent only if its host gives it a narrow interface and issues its identity | none |
| Gates bind only what goes through this code. An agent with its own Drive or Etsy connector is outside it | none |
| Checks of written instructions match known phrasings, so unusual wording can pass | [#66](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/66) |
| Some behaviour is not tested; see [test coverage](./sys-06-test-coverage.md) | [#30](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/30) |
