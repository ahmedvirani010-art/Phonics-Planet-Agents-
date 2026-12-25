# 21 — Phase B: registry and permissions

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.9 |
| Revision date | 2026-12-25 |
| Status | Draft design. NOT APPROVED, NOT IMPLEMENTED |
| Sources | [09](./09-target-specification.md) and [14](./14-cross-agent-knowledge-protocol.md) version 1.4 and 0.9; [25](./25-role-access-matrix.md) version 0.6; repository code at `0bd0561`; scratch run in [23](./23-phase-b-migration-and-tests.md) |
| Depends on | [05](./05-agent-and-component-migration-matrix.md), [06](./06-integration-roadmap.md), [10](./10-package-corrections.md) |
| Unresolved | Q-30 |

Index: [00](./00-master-index.md). Covers tasks B1 to B4 of 06. Issues #47 and #48.

**Tried** means a throwaway copy of the repository was changed this way and tested. **Not tried** means design only. The copy is not stored.

## 1. Registry (B1)

**File:** `governance/agent-registry-policy.yaml`. Two levels are added beside `orchestrator` and `operational`. The names are those in 09.

| | `product_director` | `independent_qa` |
|---|---|---|
| Holder | `agent-product-director` | `agent-independent-qa` |
| May delegate | **D3, not in force yet**: to its own active reports | no |
| Drive scopes allowed (writing only, PC-23) | `03`, `07`, `09` | `07`, `09` |
| Tools | Drive; `subagent_orchestration` with `review_output`, and `delegate_task` **(D3, not in force yet)** | Drive; `learning_commons` with `read_standards` |
| Not allowed | web research, Etsy, layer writes on `02`, `05`, `08` | web research, Etsy, delegation, writes on `03` |
| Prohibitions, owner approvals | the same lists as `operational` | the same lists as `operational` |

`operational` also gains `learning_commons`. Only Instructional Intelligence declares it in its `TOOLS.yaml` (P-7). The new tool entry has one permission, `read_standards`, and one required restriction, `read_only_data_only`.

`core/agent_integrity.py` needs **no change** for the levels: it reads them from the policy. Its existing rules already give what the design asks for.

| Rule already in code | Effect on the design |
|---|---|
| exactly one orchestrator | the Director cannot be a second one |
| targets must be active direct reports | the Director cannot target QA or a planned role; the CoS cannot target the Director's reports |
| a delegating level must list every active report | targets and "Direct Reports" change in C6, not before |
| workflow IDs are unique, whatever the status | the eight new IDs in 05 section 7.4 |
| no reporting cycle | - |

**Targets.**

| State | CoS | Director |
|---|---|---|
| M2, M3 | today's five | none; it is `planned` |
| M4 | Director, Independent QA | six active specialists, within the limits of D3 |

**Fallback (P-8).** The CoS target list never names a specialist of the Director. If the Director is unavailable, the CoS writes a `TASK` to that specialist and states why in `reason` (S-7). The write is tried and allowed. No code refuses an empty `reason` yet: C3 adds that check for a CoS task whose assignee reports to the Director. **Not tried.**

## 2. Action lists (B2)

**Problem (fact).** The list of allowed actions exists twice, in `services/governance_service.py` and `scripts/governance/enforcer.py`. The two differ on purpose in some actions, such as `record_observation` and `save_checkpoint`. The working-memory folders also exist twice.

**Design (Q-32, accepted by the owner on 2026-12-24).** One table, read by both.

| New file | Content |
|---|---|
| `agent-actions.yaml` in `governance/` | one row per actor: actions common to both, actions of one service only, working-memory folder |
| `agent_actions.py` in `core/` | reads the table; returns the list for one service, **for active agents only** |

Both old tables become one-line calls. For today's actors the result is identical: compared entry by entry, nothing changed.

**Status rule (AH-075).** Neither copy looks at an agent's status today. If C2 only added rows, a planned role would have actions before the switch. So the loader leaves out every agent that is not `active`. Tried at M2, M4 and after rollback: planned, deprecated and retired agents are refused by the memory service, the enforcer and the pipeline.

The action table alone is not enough. `core/write_policy.py` must refuse an inactive actor too, as its first rule (AH-085). Tried.

**Actions per new role.** Everything not listed is refused.

| Action | Director | Opportunity | Instructional | Architect | SEO-AEO-Listing | Performance | QA |
|---|---|---|---|---|---|---|---|
| `read_drive`, within section 5 | yes | yes | yes | yes | yes | yes | yes |
| `write_own_working_memory`, `read_own_working_memory`, `save_checkpoint`, `load_checkpoint` | yes | yes | yes | yes | yes | yes | yes |
| `record_observation` | yes | yes | yes | yes | yes | yes | yes |
| `update_assigned_initiative` | yes | yes | yes | yes | yes | yes | no |
| `create_deliverable_draft` | yes | yes | yes | yes | yes | yes | no |
| `propose_diff` | yes | yes | yes | yes | yes | yes | no |
| `append_provisional_evidence` | no | yes | yes | yes | yes | yes | no |
| `read_only_web_research` | no | yes | yes | yes | yes | yes | no |
| `read_only_marketplace_research` | no | yes | no | yes | yes | no | no |
| `delegate_task` | **D3, not in force yet**: yes | no | no | no | no | no | no |
| `create_qa_report` | no | no | no | no | no | no | yes |

**Which action opens which write.**

| Write | Action | State |
|---|---|---|
| specialist: provisional `KB` in its own area of `02` | `append_provisional_evidence` | today's contract verb `append_provisional` already maps to it (`CONTRACT_WRITE_VERBS` in `services/governance_service.py`). Validated and authoritative records stay shut |
| specialist: append in `04`; `EVD` in `08` | `append_provisional_evidence` | as today |
| `TASK` progress and own `HOF` in `03` | `update_assigned_initiative` | as today |
| proposal about a decision (`05`) | none of its own: it travels in a `HOF` | - |
| own `OBS` in `06` | `record_observation` | as today, through the memory service |
| output in `09` | `create_deliverable_draft` | own subfolder (P-4) |
| proposal in `11` | `propose_diff` | as today |
| QA: `QA` verdict in `09/Quality Assurance` | `create_qa_report` | as today |
| QA: its own `EVD` in `09/Quality Assurance` | `create_qa_report`, the same action | **not possible yet.** The write policy accepts no evidence record in layer `09` until P-9 is built |

An action is not enough: the write policy then limits folder, record, field and author. `update_assigned_initiative` is the existing name of the action that covers `TASK` updates. It gives **no** right to edit an `INIT` after the switch (G-9).

Customer Intelligence keeps its row and gains `create_deliverable_draft`, because it now stores its own `customer_research` (AH-079). Development and Content Distribution get a row, but the loader ignores it while they are `planned`.

**Old QA actor.** `skill-educational-quality-assurance` is not an agent, so it has no status file. Its row gets `status: retired` in C6. The skill itself stays active, as the method of Independent QA.

## 3. Skills (B2)

| Skill | Change | May use it after C6 |
|---|---|---|
| `memory-retrieval`, `evidence-validation` | add the new IDs | all |
| `memory-handoff` | add the new IDs, without QA | all but QA, which sends no `HOF` |
| `decision-proposal`, `approval-verification` | none (AH-086, PC-24) | CoS, Customer Intelligence, as today |
| `task-delegation` and the other CoS-only skills | none | CoS |
| **`product-task-coordination`** | new; the name is proposed here. Its assigning part is **D3, not in force yet** | Director |
| `opportunity-screening-and-commercial-model` | new | Opportunity Intelligence |
| `instructional-blueprint` | new | Instructional Intelligence |
| `product-specification` | new | Product Architect |
| `performance-review-method` | new | Performance Analyst |
| `marketplace-listing-optimization`, `aeo-community-authority` | add one ID | SEO-AEO-Listing |
| `faceless-marketing-campaigns` | add one ID | Content Distribution, once active |
| `educational-quality-assurance` | add `agent-independent-qa`; commissioned by the CoS only | Independent QA |
| `product-opportunity-and-va-specification` | `deprecated` in C6 | none |

`product-task-coordination` covers: assign and order (**D3, not in force yet**), return by handoff, assemble the release package. It must state what it does not cover: commissioning QA, writing a `DEC`, accepting a deliverable, changing scope. Old IDs stay in `allowed_agents` until C6, then go.

Each new skill needs a link from an agent file. Without one, the validator reports an unused skill. The reverse also holds: a skill that an agent file names but may not use stops the validator. Both tried.

## 4. Records and routes (B3)

**File:** `core/write_policy.py`. All tried unless marked.

| Item | Rule |
|---|---|
| **P-1** task (D3, not in force yet) | The Director may create or reassign a `TASK` if: the assignee is an active direct report; the initiative exists and is approved or running; and, for an existing task, it was already held by a report and stays in the same initiative. **Fields:** a new task is `pending`; on an existing one only the assignee, order, due date, reason, input references and related records may change, and the status only to `pending`, `in_progress` or `blocked`. A completed or cancelled task is closed to the Director |
| **P-2** answer | The `to_agent` of a `submitted` `HOF` may set `accepted`, `rejected` or `needs_revision`. Only `status`, `updated_at` and `record_version` may change |
| **P-3** route | A sender may address the CoS, its own manager, or its own active reports. Independent QA sends none |
| **G-5** | Only the CoS or owner writes `deliverable_qa` |
| **G-9** initiative | Only the CoS or owner changes an `INIT`. In force from C6. Today an assigned specialist may edit one, and existing tests expect it, so C3 to C5 leave that as it is |
| **P-9** QA evidence | Independent QA creates `EVD` in `Quality Assurance` only. **Not tried** |
| **P-10** task inputs | The assignee cannot change the input references of its task. **Not tried** |
| **G-10** verdict lock | An issued `QA`, and the `EVD` it cites, cannot be changed by anyone. **Built under #69**; C3 only repeats its tests for the new QA identity. Built and tried on the branch for the roles of today, not on the baseline |
| **P-6** status | An actor that is not `active`, or not known, writes nothing |
| Who reports to whom | read from the agent files, not written into code |

`integrations/command_centre/gateway.py` must apply the same P-1 test in `create_proposed_assignment` and `delegate_authorized_task`, by calling the policy, not by copying it. **Not tried.**

`services/handoff_service.py` already refuses an inactive sender or recipient and uses the same route check. No change expected.

## 5. Access (B4)

**File:** `governance/permission-contract.yaml`. A `product_director` entry per layer, and layer `07` for `qa_skill`. The role name `qa_skill` stays, so old rows keep working; Independent QA is mapped to it.

**Read.** Cell for cell as 25 section 1.1.

| Layer | `product_director` | `specialists` | `qa_skill` |
|---|---|---|---|
| `00` | read | read | read |
| `01` | read | read | read |
| `02` | read | read | read (**D21, not in force yet**) |
| `03` | linked | own, and the initiative of its open task | named |
| `04` | own, linked | own, named | named |
| `05` | linked | named | named |
| `06` | own, linked | own, named | named |
| `07` | own folder | own folder | own folder |
| `08` | linked | own, named | read |
| `09` | own, linked; verdicts included | own, named | read |
| `10` | named | named | named |
| `11` | own, named | own, named | named |
| `99` | named | named | named |

Shared checkpoints in `07` are shut to all three (N6). "Named", "linked" and "own" are defined in 25. For QA a name comes from a deliverable under review (D15), or from the Chief of Staff's commissioning `TASK` (**D21, not in force yet**).

**Write.** Cell for cell as 25 section 1.2. `p` is propose or append provisional; `-` is none.

| Layer | `product_director` | `specialists` | `qa_skill` |
|---|---|---|---|
| `00` | - | - | - |
| `01` | - | - | - |
| `02` | - | p, own area | - |
| `03` | `TASK` (**D3, not in force yet**), own `HOF` | own `TASK` progress, own `HOF` | - |
| `04` | - | p | - |
| `05` | - | p, through a `HOF` | - |
| `06` | own `OBS` | own `OBS` | own `OBS` |
| `07` | own folder | own folder | own folder |
| `08` | - | p | - |
| `09` | release packages | own output folders | own evidence, reports and verdicts in `Quality Assurance` only |
| `10` | - | - | - |
| `11` | p | p | - |
| `99` | - | - | - |

QA's own folder in `07` is new. Its `EVD` in `Quality Assurance` waits for P-9. The contract verb `update_assigned_initiative` covers `TASK` and `HOF` in `03`, not `INIT`.

The words are those of [25](./25-role-access-matrix.md) section 1. Read rights for the Director and the specialists are item **P-10** (D20). Today's contract gives specialists read on every layer. P-10 goes in with C5 and comes into force with C6, so today's six agents keep their rights until the switch. D21 needs a read entry for `qa_skill` on `02`, and `core/review_scope.py` must read the commissioning `TASK`. The owner approved it on 2026-12-25; it is built with P-10. **Not tried.**

The contract check in `core/authority_integrity.py` knows a fixed set of role names and needs `product_director` too. The policy file also needs an upper limit for the new role under `contract_limits`. Both are in 09 section 6.4 since version 0.6 (AH-076).

`services/governance_service.py` `_may_write` picks the contract role from the agent's authority level. Release packages map to one new contract verb and one folder.

**Folders.** The scope table in PC-23 of 10 is applied as written. Tried: each of the seven writers can write its own output folder and is refused in the six others.

**New Drive folders.** `Release Packages`, `Opportunity Assessments`, `Customer Research`, `Instructional Blueprints`, `File Manifests` and `Performance Reviews` under `09`, and one working-memory folder per new role under `07`. Which already exist in Drive is **Unverified**. Creating any of them needs its own owner approval.

**IDs.** `core/identity.py`, `schemas/_base.schema.json` and `services/memory_taxonomy.py` list the nine new IDs beside the old ones. Clearance is `internal` for all nine.

**Publishing requests.** `OWNER_APPROVAL_ACTIONS` drops the old SEO, AEO and marketing agents in C6 and gains nobody. Only the CoS or owner can then request a publishing action.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-24 | matched to version 0.6 of the design |
| 0.3 | 2026-12-24 | initiative edits, task fields, inactive roles and two skills made explicit |
| 0.4 | 2026-12-25 | P-9, G-10; QA access follows D15; P-1 marked PROPOSED |
| 0.5 | 2026-12-25 | D3 condition on targets; G-10 owner |
| 0.6 | 2026-12-25 | need-to-know reads, P-10; specialist column added |
| 0.7 | 2026-12-25 | section 5 split into read and write tables, equal to 25; actions mapped to writes; D3 marked at every delegation line; sources renewed; D21 |
| 0.8 | 2026-12-25 | G-10 state |
| 0.9 | 2026-12-25 | D3 and D21 approved by the owner, not in force until the signed build is live |
