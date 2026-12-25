# 04 — Consistency and conflict register

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.4 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED analysis. Nothing is resolved by being listed |
| Sources | files named in each finding, at `0bd0561`; package; QA report |
| Depends on | [01](./01-source-material-digestion.md) to [03](./03-current-vs-target-comparison.md) |
| Unresolved | every finding below: none is closed |

Index: [00](./00-master-index.md).

**Revised status**

| Status | Meaning |
|---|---|
| Owner decision | a design exists; it waits for the owner |
| Designed | a design exists; approval and implementation wait |
| Corrected in design | an error or name in the draft set is fixed; sources or code are unchanged. It does not mean approved: see "Remaining dependencies" |
| Tracked elsewhere | belongs to #53 or #69 |

**No finding is closed.** Closing needs approval, implementation and a passing test. "Label" is the strength of the evidence, not progress.

Precedence used: the order in [`AGENTS.md`](../../../../AGENTS.md) §1. Repository governance outranks the package and its agent files. A newer file does not win by date. Drive decisions of unconfirmed approval are recorded, not applied.

### AH-110 — QA could open its standards only if the author cited them

- **Files:** 25, 14, 21; 11 section 5
- **Existing:** QA had `named` on `02`, by a deliverable under review only. QA-1 to QA-3 judge by scope, brand and print records there.
- **Proposed:** QA reads `02`; the CoS commission may name other records.
- **Nature:** Genuine gap
- **Risk:** An author hides a standard by not citing it, and the review passes.
- **Resolution:** 25 section 1.3, Q1 to Q5
- **Owner approval:** **Yes: D21, an amendment to D15**
- **Issue:** #48
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** owner answer; code and tests SIM-F41k to p; human QA

### AH-111 — The gate asked for a field in a verdict nobody may edit

- **Files:** 11 stage 4 gate and section 5.1; 09 section 6.1.1
- **Existing:** 11 wanted the owner `DEC` in `decision_ref`; the verdict is issued before the owner decides and is then locked (G-10).
- **Proposed:** The gate finds the `DEC` through its `bound_refs`: the `SPEC` and the verdict.
- **Nature:** Contradiction in the set
- **Risk:** Every declared deviation blocks for good, or someone breaks the lock.
- **Resolution:** 09 section 6.1.1; G-3
- **Owner approval:** No new right; part of G-3
- **Issue:** #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** code and tests; human QA

### AH-112 — 21 left out rights that 25 and 14 give

- **Files:** 21 sections 1, 2 and 5
- **Existing:** One mixed table without most write rights; no action named for provisional knowledge or QA evidence; old source versions.
- **Proposed:** Two tables equal to 25; a table of actions.
- **Nature:** Contradiction in the set
- **Risk:** The build follows the short table and roles cannot do their work.
- **Resolution:** 21 sections 2 and 5
- **Owner approval:** No
- **Issue:** #47, #48
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA

### AH-113 — Director delegation stated without its condition

- **Files:** 06, 09, 12, 13, 21
- **Existing:** About a dozen lines gave the right plainly, outside the section that marks it.
- **Proposed:** Each line marked PROPOSED (D3, not approved).
- **Nature:** Contradiction in the set
- **Risk:** A builder takes one line as permission.
- **Resolution:** the lines themselves
- **Owner approval:** D3 stays open
- **Issue:** #44, #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** D3; human QA

### AH-114 — Settled questions and a supplied PRD still shown as open

- **Files:** 03, 05, 06, 08, 10 to 15, 25, 28
- **Existing:** 06 called the hierarchy PRD missing; 14 listed Q-27 as open beside D9; the PRD left access rights to the build.
- **Proposed:** Headers and lines follow 07.
- **Nature:** Contradiction in the set
- **Risk:** A reader reopens a settled rule, such as D9.
- **Resolution:** the lines themselves; PRD 2.1.3
- **Owner approval:** No
- **Issue:** #44, #45
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA

### AH-107 — Every specialist could read every layer

- **Files:** 25, 14, 21, 09; `governance/permission-contract.yaml`
- **Existing:** The matrix copied the contract, which gives each specialist read on every layer, and said itself that this was wider than needed.
- **Proposed:** Need-to-know reads: own work, and records named by a task or handoff.
- **Nature:** Genuine gap
- **Risk:** Business records open to roles that do not need them; harder to see misuse.
- **Resolution:** 25 section 1; P-10
- **Owner approval:** Direction chosen, D20. The right itself waits for #46
- **Issue:** #48
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** code and tests SIM-F41 under #48; human QA

### AH-108 — Duties of split roles listed only outside the approval set

- **Files:** 05, 03
- **Existing:** 05 pointed to 03, which is not on the hash list, for the split of Product Innovation. Nobody holds the product-series roadmap. Four of 21 old workflow IDs had no stated end; five were covered in general words only.
- **Proposed:** Full duty list in 05 section 1.1; end state of every workflow ID in 1.2. The roadmap is proposed for the Director.
- **Nature:** Genuine gap
- **Risk:** A duty is lost at the switch.
- **Resolution:** 05 1.1
- **Owner approval:** Yes, with D2: holder of the roadmap
- **Issue:** #44
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA (HR-10); open work under old IDs needs a Drive read

### AH-109 — Shared checkpoints and DEP-13 missing from the access matrix

- **Files:** 25; `services/governance_service.py`, `drive_memory.py`
- **Existing:** The matrix said working memory is private. The code opens saved checkpoints to every role with a working folder. The matrix did not name DEP-13.
- **Proposed:** Both stated in 25. Checkpoints shut by P-10; DEP-13 fixed under #69.
- **Nature:** Genuine gap
- **Risk:** A role reads another role's working state; a restricted constitution text reaches a role without clearance.
- **Resolution:** 25 1.3, 1.6 and 3
- **Owner approval:** With P-10
- **Issue:** #48, #69
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** code and tests

## Coverage of the 20 areas

| # | Area | Findings |
|---|---|---|
| 1 | Reporting hierarchy | AH-001, AH-002, AH-037 |
| 2 | Agent IDs and registry references | AH-003, AH-076 |
| 3 | Responsibilities and authority | AH-002, AH-014, AH-023, AH-030, AH-032, AH-039, AH-045, AH-054, AH-069, AH-074, AH-082, AH-084, AH-108 |
| 4 | Delegation and escalation | AH-001, AH-006, AH-007, AH-008, AH-009, AH-010, AH-056, AH-067 |
| 5 | Skill ownership and allowlists | AH-004, AH-005, AH-006, AH-075, AH-086 |
| 6 | Workflow IDs and stage dependencies | AH-008, AH-011, AH-012, AH-013, AH-014, AH-040, AH-046, AH-048, AH-050, AH-051, AH-054, AH-058, AH-061, AH-071, AH-077, AH-078, AH-081 |
| 7 | QA accountability and independence | AH-015, AH-016, AH-017, AH-041, AH-052, AH-053, AH-068, AH-083, AH-085, AH-096, AH-103, AH-104 |
| 8 | Memory access and write authority | AH-007, AH-018, AH-020, AH-021, AH-026, AH-042, AH-045, AH-055, AH-056, AH-067, AH-069, AH-072, AH-079, AH-082, AH-085, AH-097, AH-107, AH-109, AH-110, AH-112 |
| 9 | Tool permissions | AH-004, AH-020, AH-024, AH-055, AH-065, AH-072 |
| 10 | Data-source access | AH-020, AH-024, AH-025, AH-026 |
| 11 | Owner approval requirements | AH-018, AH-019, AH-036, AH-044, AH-062, AH-063, AH-083, AH-099 |
| 12 | Autonomy and APR controls | AH-019, AH-064 |
| 13 | Educational QA and UFLI alignment | AH-027, AH-052, AH-059, AH-073, AH-083 |
| 14 | Final product QA after production | AH-028, AH-042, AH-059, AH-087 |
| 15 | Performance monitoring and knowledge promotion | AH-021, AH-022, AH-023, AH-047, AH-055 |
| 16 | Phase 1 and Phase 2 boundaries | AH-011, AH-029, AH-030, AH-098 |
| 17 | Human and VA responsibilities | AH-031, AH-037, AH-064 |
| 18 | Documentation references | AH-003, AH-017, AH-035, AH-038, AH-049, AH-066 |
| 19 | Test coverage | AH-033, AH-065, AH-070, AH-080, AH-082, AH-084 |
| 20 | Migration and deprecation | AH-034, AH-043, AH-048, AH-051, AH-057, AH-063, AH-067, AH-068, AH-075, AH-080, AH-085, AH-087, AH-100, AH-108 |

**Note, area 9:** Package `TOOLS.yaml` Drive scope is narrower than the `MEMORY.md` read list for the Director. Current agents do the same: `TOOLS.yaml` scope governs writes. The QA report's F-06 is right on layer `06`, and partly a terminology difference for read lists.

## Summary

100 findings: 31 designed, 22 owner decision, 46 corrected in design, 1 tracked elsewhere.

| ID | Finding | Nature | Label | QA report | Revised status |
|---|---|---|---|---|---|
| AH-001 | Hierarchy gains a middle layer | Genuine conflict (structure) | Verified | F-01 | Owner decision |
| AH-002 | Authority levels `product_director` and `independent_qa` do not exist | Genuine conflict | Verified | F-02 | Owner decision |
| AH-003 | Agent IDs are hardcoded | Genuine conflict | Verified | F-01, F-10 | Designed |
| AH-004 | No action allowlist for any of the nine new roles | Genuine gap, not covered by the QA report | Verified | - | Designed |
| AH-005 | Skill allowlists name only old IDs | Genuine conflict | Verified | F-03 | Designed |
| AH-006 | Director needs `task-delegation`, an orchestrator-only skill | Genuine conflict | Verified | - | Designed |
| AH-007 | Director cannot create `TASK-*` records | Genuine gap | Verified | - | Designed |
| AH-008 | Specialist-to-specialist handoffs are rejected | Genuine conflict | Verified | - | Owner decision |
| AH-009 | No fallback when the Director is unavailable | Genuine gap | Proposed | - | Owner decision |
| AH-010 | Data dependency loop between Stage 1 and SEO role | Genuine gap | Inferred | - | Designed |
| AH-011 | Stage 8 bypass breaks 8b and 8c | Genuine conflict | Verified | F-05 | Designed |
| AH-012 | Four stage-numbering schemes | Genuine conflict | Verified | F-11 | Corrected in design |
| AH-013 | Research and commercial screening swap order | Intentional change, needing approval | Verified | - | Owner decision |
| AH-014 | Stage 3 commercial review by CoS disappears | Genuine conflict | Verified | F-11 | Owner decision |
| AH-015 | QA actor changes from skill to agent | Genuine conflict | Verified | F-04 | Designed |
| AH-016 | Director can commission QA of its own line | Genuine conflict | Verified | - | Owner decision |
| AH-017 | QA output folder name differs | Genuine conflict | Verified | - | Corrected in design |
| AH-018 | Approval inbox folder name differs | Genuine conflict | Verified | - | Corrected in design |
| AH-019 | Universal prior approval against autonomy tiers | Genuine conflict | Verified | F-08 | Owner decision |
| AH-020 | Drive scopes exceed central permissions | Genuine conflict | Verified | F-06 | Designed |
| AH-021 | Several pipeline record types have no schema | Genuine gap (pipeline stage 11 already names them) | Verified | - | Designed |
| AH-022 | Knowledge promotion needs owner approval in the package | Genuine conflict (stricter) | Verified | - | Owner decision |
| AH-023 | Performance review ownership moves | Intentional change | Proposed | - | Designed |
| AH-024 | Learning Commons claimed but not declared | Genuine gap | Verified | F-06 | Owner decision |
| AH-025 | Sales and analytics data source is absent | Genuine gap | Verified | - | Designed |
| AH-026 | Stage 2 relies on records retrieval may deny | Dependency on an open memory finding | Inferred | - | Tracked elsewhere |
| AH-027 | UFLI alignment has no governed standard or record | Genuine gap | Verified | F-09 | Owner decision |
| AH-028 | No gate on the built product files | Genuine gap | Verified | F-07 | Designed |
| AH-029 | Planned roles hold a capability that is active today | Intentional change with capability loss | Verified | - | Owner decision |
| AH-030 | Other duties have no named holder | Scope difference to confirm | Verified | - | Owner decision |
| AH-031 | VA assumption differs | Genuine conflict between sources | Verified | F-11 | Owner decision |
| AH-032 | Shared folders and one skill across three roles | Overlap | Inferred | - | Designed |
| AH-033 | Tests encode the old shape | Genuine gap | Verified | - | Designed |
| AH-034 | No migration or deprecation map in the package | Genuine gap | Verified | F-10 | Designed |
| AH-035 | Source documents disagree on names | Terminology conflict | Verified | F-11 | Corrected in design |
| AH-036 | Sign-off statements are not a hash-bound approval | Process gap | Verified | - | Owner decision |
| AH-037 | Earlier organisation documents set expansion conditions | Genuine conflict with earlier owner documents | Unverified | - | Owner decision |
| AH-038 | Recorded storage decision differs from this task | Genuine conflict | Verified | - | Owner decision |
| AH-039 | Screening before research uses a score built for validation | Genuine conflict | Verified | - | Owner decision |
| AH-040 | Commercial validation was placed before customer evidence | Error in version 0.2 | Verified | - | Corrected in design |
| AH-041 | Six QA workflows, three review types | Genuine gap | Verified | - | Designed |
| AH-042 | Blueprint and built files have no record | Genuine gap | Verified | - | Designed |
| AH-043 | Open work under an old ID is stranded at the switch | Genuine gap | Verified for ownership rules; Inferred for effect | - | Designed |
| AH-044 | One file hash no longer covers the design | Process gap | Verified | - | Owner decision |
| AH-045 | Director can neither write decisions nor answer handoffs | Genuine gap | Verified | - | Corrected in design |
| AH-046 | Acceptance and specification rules apply to every deliverable | Genuine conflict | Verified | - | Designed |
| AH-047 | Version 0.2 misstated who promotes knowledge | Error in version 0.2 | Verified | - | Corrected in design |
| AH-048 | Roadmap moved the QA actor and stage owners before roles are active | Error in version 0.1 of 06 | Verified | - | Corrected in design |
| AH-049 | Older tracked files hold a private Drive reference and a shared chat link | Existing exposure | Verified | - | Owner decision |
| AH-050 | Listing must cite files that are built after it | Error in version 0.3 | Verified | - | Corrected in design |
| AH-051 | Old and new agent files cannot load together | Genuine conflict | Verified | - | Designed |
| AH-052 | New QA types and deviations have no schema link | Genuine gap | Verified | - | Designed |
| AH-053 | Claims QA can be skipped, and gate code knows three QA types | Genuine conflict | Verified | - | Designed |
| AH-054 | Seven stages named several actors, and two had inputs nobody produced | Error in version 0.3 | Verified | - | Corrected in design |
| AH-055 | Access text did not match code or itself | Error in version 0.3 | Verified | - | Corrected in design |
| AH-056 | Recipients cannot answer a handoff | Genuine gap | Verified | - | Designed |
| AH-057 | Drain and rollback lists were incomplete, and one claim was wrong | Error in version 0.3 | Verified | - | Corrected in design |
| AH-058 | The runner cannot wait, resume or follow a failure route | Genuine gap | Verified | - | Designed |
| AH-059 | File proof and some phonics checks were missing | Genuine gap | Verified for tools; Proposed for checks | - | Designed |
| AH-060 | Ideas could be starved without being stopped | Error in version 0.3 | Verified | - | Corrected in design |
| AH-061 | Bundle route skipped screening, evidence and design | Error in version 0.3 | Verified | - | Corrected in design |
| AH-062 | Precedence rule was outside the approved files | Process gap | Verified | - | Corrected in design |
| AH-063 | Two files and one record were missing from the migration | Genuine gap | Verified | - | Designed |
| AH-064 | Owner time and coordination cost were not estimated | Genuine gap | Verified | - | Owner decision |
| AH-065 | No test for instructions hidden in outside text | Genuine gap | Verified | - | Designed |
| AH-066 | Errors in references and in the consistency report | Error in version 0.3 | Verified | - | Corrected in design |
| AH-067 | Who can close a waiting handoff or approval was wrong | Error in version 0.4 | Verified | - | Corrected in design |
| AH-068 | No list said where each permission and gate change goes | Genuine gap | Verified | - | Designed |
| AH-069 | Director could "return" deliverables with no working route | Genuine gap | Verified | - | Corrected in design |
| AH-070 | Two expected test results still followed the old flow | Error in version 0.4 | Verified | - | Corrected in design |
| AH-071 | Four stage contracts had small gaps | Error in version 0.4 | Verified | - | Corrected in design |
| AH-072 | Package Drive scopes do not match the output folders | Genuine conflict | Verified | - | Designed |
| AH-073 | The faceless and child-image check would stop in Phase 1 | Genuine gap | Verified | - | Designed |
| AH-074 | The design may have more steps and roles than one owner needs | Question for the owner | Inferred | - | Owner decision |
| AH-075 | A planned agent could act before the switch | Genuine gap in the design | Verified | - | Corrected in design |
| AH-076 | The code map in 09 misses some places | Gap in the design | Verified | - | Corrected in design |
| AH-077 | Some stage names would be read as outside actions | Naming conflict | Verified | - | Corrected in design |
| AH-078 | One target file cannot serve both phases | Genuine conflict | Verified | - | Corrected in design |
| AH-079 | Customer Intelligence cannot store its brief | Genuine gap | Verified | - | Corrected in design |
| AH-080 | Existing tests describe the old roster | Gap in the plan | Verified | - | Corrected in design |
| AH-081 | The release package has no field for its contents | Genuine gap | Verified | - | Corrected in design |
| AH-082 | A role on an initiative could change the initiative | Genuine gap in the design | Verified | - | Corrected in design |
| AH-083 | A decision about something else could cover a UFLI deviation | Genuine gap in the design | Verified | - | Corrected in design |
| AH-084 | The Director's task right had no field limit | Genuine gap in the design | Verified | - | Corrected in design |
| AH-085 | Old verdicts and inactive roles were not limited in the write rules | Genuine gap in the design | Verified | - | Corrected in design |
| AH-086 | Two approval skills: three files, three answers | Contradiction in the set | Verified | - | Corrected in design |
| AH-087 | An archived draft would block completion for good | Genuine gap | Verified | - | Corrected in design |
| AH-088 | US English is nowhere in the design | Genuine gap | Verified | - | Corrected in design |
| AH-089 | US Common Core is nowhere in the design | Genuine gap | Verified | - | Corrected in design |
| AH-090 | No rule for a conservative revenue estimate | Genuine gap | Verified | - | Corrected in design |
| AH-091 | Keyword competition was optional in the commercial case | Genuine gap | Verified | - | Corrected in design |
| AH-092 | No listing grade and no reasons for weak results | Genuine gap | Verified | - | Corrected in design |
| AH-093 | Four contract fields missing per stage | Genuine gap | Verified | - | Corrected in design |
| AH-094 | PRD verdict BLOCKED does not exist in the schema | Genuine conflict | Verified | - | Corrected in design |
| AH-095 | The customization note received is not the one recorded | Source difference | Verified | - | Corrected in design |
| AH-096 | An issued QA verdict can be rewritten | Genuine gap | Verified | - | Corrected in design |
| AH-097 | No place for QA evidence and reports | Genuine gap in the design | Verified | - | Corrected in design |
| AH-098 | Stage 8 had three names in Phase 1 | Contradiction in the set | Verified | - | Corrected in design |
| AH-099 | The PRD and the access matrix were outside the approval hash list | Genuine gap | Verified | - | Corrected in design |
| AH-100 | Rollback and history tests were not spelled out | Genuine gap | Verified | - | Corrected in design |
| AH-101 | A plain "Director `TASK`" read as a permission | Contradiction in the set | Verified | - | Corrected in design |
| AH-102 | A risk route stood beside D9 | Contradiction in the set | Verified | - | Corrected in design |
| AH-103 | A new pass can be filed over a fail | Genuine gap | Verified | - | Corrected in design |
| AH-104 | A QA verdict has no field for its evidence | Genuine gap | Verified | - | Corrected in design |
| AH-105 | Chat approval of version 0.5 read as more than it was | Contradiction in the set | Verified | - | Corrected in design |
| AH-106 | "#69 fixes" and "#35 reconciled" were not testable | Genuine gap | Verified | - | Corrected in design |
| AH-107 | Every specialist could read every layer | Genuine gap | Verified | HR-15 | Corrected in design |
| AH-108 | Duties of split roles listed only in a file outside the approval set; one duty has no holder | Genuine gap | Verified | HR-10 | Corrected in design |
| AH-109 | Shared checkpoints and DEP-13 missing from the access matrix | Genuine gap | Verified | HR-15 | Corrected in design |
| AH-110 | QA could open its standards only if the author cited them | Genuine gap | Verified | - | Corrected in design |
| AH-111 | The gate asked for a field in a verdict nobody may edit | Contradiction in the set | Verified | - | Corrected in design |
| AH-112 | 21 left out rights that 25 and 14 give | Contradiction in the set | Verified | - | Corrected in design |
| AH-113 | Director delegation stated without its condition | Contradiction in the set | Verified | - | Corrected in design |
| AH-114 | Settled questions and a supplied PRD still shown as open | Contradiction in the set | Verified | - | Corrected in design |

## Findings

### AH-001 — Hierarchy gains a middle layer

- **Files:** `docs/architecture/system-overview.md` §5; `agents/*/IDENTITY.md`; `core/agent_integrity.py`
- **Existing:** One orchestrator; five specialists report to it. Delegation only to direct reports; every active direct report must be listed.
- **Proposed:** CoS → Product Director and Independent QA; Director → six active and two planned roles.
- **Nature:** Genuine conflict (structure)
- **Risk:** Half-applied change leaves two parents or an invalid registry.
- **Resolution:** Approve the target, then change registry policy, identities and tools together.
- **Depends on:** Q-03; AH-002
- **Owner approval:** Yes
- **Issue:** #46, #47
- **Label:** Verified
- **Correction:** Target hierarchy drafted
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §1, [05](./05-agent-and-component-migration-matrix.md) §1
- **Remaining dependencies:** Q-03; hash approval

### AH-002 — Authority levels `product_director` and `independent_qa` do not exist

- **Files:** `governance/agent-registry-policy.yaml`; `core/agent_integrity.py`
- **Existing:** Levels: `orchestrator`, `operational`. Only `orchestrator` may delegate.
- **Proposed:** Two new levels; the Director delegates.
- **Nature:** Genuine conflict
- **Risk:** Registry rejects both roles (dry run). Skill and pipeline checks are skipped while invalid.
- **Resolution:** Define both levels with least privilege. Keep one orchestrator.
- **Depends on:** Q-03, Q-05
- **Owner approval:** Yes (permission expansion)
- **Issue:** #47
- **Label:** Verified
- **Correction:** Two levels defined by rights
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §3, [13](./13-decision-authority-matrix.md)
- **Remaining dependencies:** Q-03; registry change in C1

### AH-003 — Agent IDs are hardcoded

- **Files:** `core/identity.py`; `schemas/_base.schema.json`; `services/governance_service.py`; `services/memory_taxonomy.py`; `scripts/governance/enforcer.py`; `workflows/end-to-end-product-pipeline.yaml`; `skills/**/SKILL.md`; `README.md`; `tests/`
- **Existing:** Six agent IDs plus `skill-educational-quality-assurance` are enumerated in code, schema and documents.
- **Proposed:** Nine new IDs; four current IDs disappear.
- **Nature:** Genuine conflict
- **Risk:** Records signed by new roles fail schema validation; identity rejects them; old links break (dry run: `README.md`).
- **Resolution:** One ID change set, applied atomically with the migration map in [05](./05-agent-and-component-migration-matrix.md).
- **Depends on:** AH-001
- **Owner approval:** No (follows roster approval)
- **Issue:** #47
- **Label:** Verified
- **Correction:** ID map and additive steps M0 to M5
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §2, [05](./05-agent-and-component-migration-matrix.md) §7
- **Remaining dependencies:** S-1; C1 to C6

### AH-004 — No action allowlist for any of the nine new roles

- **Files:** `services/governance_service.py`; `scripts/governance/enforcer.py`; `core/component_integrity.py`
- **Existing:** Default deny. Each agent needs a listed action set; the validator requires one.
- **Proposed:** Package declares tools only.
- **Nature:** Genuine gap, not covered by the QA report
- **Risk:** Every governed action by a new role is refused.
- **Resolution:** Write one allowlist per role. Make the two code copies one source (they already differ; prior branch finding).
- **Depends on:** AH-003
- **Owner approval:** Yes (permission expansion)
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** Rights per role listed; allowlists still to be written
- **Revised status:** Designed
- **Related documents:** [13](./13-decision-authority-matrix.md), [14](./14-cross-agent-knowledge-protocol.md) §6
- **Remaining dependencies:** B2; P-6; owner approval

### AH-005 — Skill allowlists name only old IDs

- **Files:** `skills/**/SKILL.md` frontmatter; `core/component_integrity.py`
- **Existing:** Specialist skills allow one old ID each. Shared skills allow the six current agents.
- **Proposed:** New roles invoke the same skills.
- **Nature:** Genuine conflict
- **Risk:** Dry run: every new role workflow is refused its skills.
- **Resolution:** Role-by-role skill matrix in [05](./05-agent-and-component-migration-matrix.md). No blanket grant.
- **Depends on:** AH-003
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** One holder per specialist skill
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §8, [05](./05-agent-and-component-migration-matrix.md) §2
- **Remaining dependencies:** B2; owner approval

### AH-006 — Director needs `task-delegation`, an orchestrator-only skill

- **Files:** `skills/shared/task-delegation/SKILL.md`; `core/component_integrity.py`
- **Existing:** `orchestrator_only` skills must allow exactly the orchestrator.
- **Proposed:** Director delegates tasks.
- **Nature:** Genuine conflict
- **Risk:** Either the validator fails or the Director gains all orchestrator-only skills.
- **Resolution:** Add a scoped delegation skill or a new scope value. Do not widen the other CoS-only skills.
- **Depends on:** AH-002
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** Separate scoped delegation skill
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §4
- **Remaining dependencies:** B2; owner approval

### AH-007 — Director cannot create `TASK-*` records

- **Files:** `core/write_policy.py`; `integrations/command_centre/gateway.py`
- **Existing:** Specialists create no tasks or initiatives. Gateway delegation: owner or CoS only.
- **Proposed:** Director issues tasks to six specialists.
- **Nature:** Genuine gap
- **Risk:** Delegation is instruction-only; no record, no audit.
- **Resolution:** Grant Director task creation inside an approved initiative only.
- **Depends on:** AH-002, Q-06
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** Right limited to approved initiatives
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6.2, [13](./13-decision-authority-matrix.md) §3
- **Remaining dependencies:** P-1; P1 fix under #69

### AH-008 — Specialist-to-specialist handoffs are rejected

- **Files:** `core/write_policy.py` `check_handoff_route`; package `AGENTS.md` of opportunity, customer, instructional, architect, SEO, performance
- **Existing:** Sender must be the writer. Specialists hand off only to the CoS.
- **Proposed:** Peer handoffs, and handoffs to the Director.
- **Nature:** Genuine conflict
- **Risk:** Stages 2, 3 and 5 cannot pass work. Opening peer routes weakens audit.
- **Resolution:** Allow specialist↔Director and Director↔CoS. No peer routes; Director relays.
- **Depends on:** Q-10
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** Routes through the Director; recipient may answer
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §4
- **Remaining dependencies:** Q-10; P-2, P-3

### AH-009 — No fallback when the Director is unavailable

- **Files:** package `chief-of-staff/TOOLS.yaml`; `core/agent_integrity.py`
- **Existing:** CoS delegates to all five specialists.
- **Proposed:** CoS targets only Director and QA.
- **Nature:** Genuine gap
- **Risk:** Single point of failure. Registry forbids skipping a level.
- **Resolution:** Decide an explicit, logged CoS fallback.
- **Depends on:** AH-002
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Proposed
- **Correction:** Logged fallback; owner accepts when CoS shaped the work
- **Revised status:** Owner decision
- **Related documents:** [13](./13-decision-authority-matrix.md) §5
- **Remaining dependencies:** Q-09; P-8

### AH-010 — Data dependency loop between Stage 1 and SEO role

- **Files:** package `opportunity-intelligence/*`, `seo-aeo-listing-optimizer/*`
- **Existing:** Research precedes SEO; no loop.
- **Proposed:** Stage 1 consumes SEO keyword ledgers; SEO role supplies Stage 1 and also runs Stage 5.
- **Nature:** Genuine gap
- **Risk:** Stage 1 can stall waiting on a role scheduled later; handoff route also blocked (AH-008).
- **Resolution:** Make the keyword feed an explicit, optional Director-issued task before Stage 1 scoring.
- **Depends on:** AH-008
- **Owner approval:** No
- **Issue:** #47
- **Label:** Inferred
- **Correction:** Keyword feed optional, by Director task
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) stage 1
- **Remaining dependencies:** B5

### AH-011 — Stage 8 bypass breaks 8b and 8c

- **Files:** `workflows/end-to-end-product-pipeline.yaml`; `core/workflow_engine.py`; `core/component_integrity.py`
- **Existing:** 8b and 8c depend on stage 8 and consume `content_calendar`.
- **Proposed:** Stage 8 bypassed in Phase 1.
- **Nature:** Genuine conflict
- **Risk:** Phase 1 run cannot reach owner approval.
- **Resolution:** Make stage 8 and its outputs optional; test both paths.
- **Depends on:** AH-012
- **Owner approval:** No (selection recorded as CONF-STG8, not hash-bound)
- **Issue:** #47, #49
- **Label:** Verified
- **Correction:** Stage 8 inactive in Phase 1 (AH-098); not an input to 8b, 8b-R, 8c or 9
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) §4
- **Remaining dependencies:** B5; T-07

### AH-012 — Four stage-numbering schemes

- **Files:** pipeline YAML; package `product-director/AGENTS.md`; `Agent changes.docx`; QA report §4; issue #40 body
- **Existing:** IDs `1_…`–`11_…` hardcoded in engine, validator and runner.
- **Proposed:** Package: 1–7, 8c, 10. DOCX: 1–5, 8b, 8c. QA report: 1, 2, 3A, 3B, 4, 5, build check, 8b–11.
- **Nature:** Genuine conflict
- **Risk:** Gates enforced on the wrong stage.
- **Resolution:** Approve one map (the QA report map is the candidate). Keep code IDs for existing stages where meaning is unchanged.
- **Depends on:** Q-07
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Label:** Verified
- **Correction:** One stage map with current code IDs
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §5
- **Remaining dependencies:** Q-07 signed approval

### AH-013 — Research and commercial screening swap order

- **Files:** pipeline YAML stages 1–3
- **Existing:** Customer research first, then opportunity, then commercial validation reviewed by CoS.
- **Proposed:** Commercial triage first; research only for winners.
- **Nature:** Intentional change, needing approval
- **Risk:** Stage inputs (`PER`, `PAIN`, `EVD` into stage 2) reverse. Recorded scope note says to preserve the 13 stages verbatim.
- **Resolution:** Owner chose the reorder on 2026-12-24; redraw inputs and dependencies.
- **Depends on:** AH-012
- **Owner approval:** Yes
- **Issue:** #46
- **Label:** Verified
- **Correction:** Screen first, by owner choice. It is a new step; the 13 current stages keep their IDs and order
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) §3
- **Remaining dependencies:** Q-07 signed approval

### AH-014 — Stage 3 commercial review by CoS disappears

- **Files:** pipeline `3_commercial_validation`; package `chief-of-staff/IDENTITY.md`
- **Existing:** `reviewed_by: agent-chief-of-staff`, gate `cos_commercial_justification_check`.
- **Proposed:** Delegated to the Director; package also calls stage 3 instructional design.
- **Nature:** Genuine conflict
- **Risk:** Director accepts its own line's commercial case.
- **Resolution:** Director owns the work; CoS keeps acceptance.
- **Depends on:** Q-08
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Label:** Verified
- **Correction:** Director recommends, CoS decides
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) stage 2 gate, [13](./13-decision-authority-matrix.md) §3
- **Remaining dependencies:** Q-08

### AH-015 — QA actor changes from skill to agent

- **Files:** `core/write_policy.py`; `core/workflow_engine.py`; `governance/permission-contract.yaml` (`qa_skill`); `skills/educational-quality-assurance/SKILL.md`
- **Existing:** Only `skill-educational-quality-assurance` (or owner) writes educational and claim verdicts. Engine requires it as stage owner.
- **Proposed:** `agent-independent-qa` is the reviewer.
- **Nature:** Genuine conflict
- **Risk:** New verdicts rejected; gate blocks every product.
- **Resolution:** Agent becomes the accountable actor; skill stays its method. Change code, contract and tests together. Keep ID, version, hash and no-blocking-issue checks.
- **Depends on:** Q-04
- **Owner approval:** Yes
- **Issue:** #47, #49
- **Label:** Verified
- **Correction:** Agent is the actor, skill is the method; both accepted until the switch
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) §5, [05](./05-agent-and-component-migration-matrix.md) §7
- **Remaining dependencies:** Q-04; C3, C6

### AH-016 — Director can commission QA of its own line

- **Files:** package `product-director/TOOLS.yaml`, `AGENTS.md`; skill frontmatter `commissioned_by`; `gateway.py`
- **Existing:** Only the CoS commissions.
- **Proposed:** Director commissions by dotted line.
- **Nature:** Genuine conflict
- **Risk:** Reviewer is steered by the reviewed. QA report §2 and #46/#47 require CoS commissioning.
- **Resolution:** Director requests; CoS commissions; verdict goes to CoS.
- **Depends on:** Q-05
- **Owner approval:** Yes
- **Issue:** #46, #47
- **Label:** Verified
- **Correction:** Director may ask only; may not choose the reviewer
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) §5.1, [13](./13-decision-authority-matrix.md) §3
- **Remaining dependencies:** Q-05; PC-03

### AH-017 — QA output folder name differs

- **Files:** `core/write_policy.py`; package `independent-qa/*`
- **Existing:** Gate reads `09 - Business Deliverables/Quality Assurance` only.
- **Proposed:** Writes `09 - Business Deliverables/Quality Reviews/`.
- **Nature:** Genuine conflict
- **Risk:** Passing verdicts invisible; every gate fails closed.
- **Resolution:** Use the existing folder name in the package.
- **Depends on:** Q-11
- **Owner approval:** No if code name is kept
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** Existing folder name kept
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §6
- **Remaining dependencies:** PC-02; Q-11

### AH-018 — Approval inbox folder name differs

- **Files:** `core/write_policy.py`; `services/memory_service.py`; `scripts/governance/enforcer.py`; `schemas/memory-taxonomy.yaml`; `services/observation_learning_service.py`
- **Existing:** Protected folder and lookup path: `05 - Decisions and Approvals/Owner Approval Queue`.
- **Proposed:** `Owner-Approval-Inbox/` with four subfolders.
- **Nature:** Genuine conflict
- **Risk:** Non-approval records in the new folder are unprotected; approvals filed there are not found. `APR-*` records stay owner-only anywhere (schema rule).
- **Resolution:** Keep the existing folder. If subfolders are wanted, change code, tests and Drive together.
- **Depends on:** Q-11
- **Owner approval:** Yes if renamed
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** Existing queue kept
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §6
- **Remaining dependencies:** PC-01; Q-11

### AH-019 — Universal prior approval against autonomy tiers

- **Files:** `governance/approval-workflow.yaml`; package CoS and Director files
- **Existing:** Level 1 work (assign, research, draft) is autonomous; Level 3 needs owner approval.
- **Proposed:** All actions need prior owner approval.
- **Nature:** Genuine conflict
- **Risk:** Delegation stalls; or agents learn to ignore the rule. Code enforces signed approval only for owner-gated actions.
- **Resolution:** Approve an initiative envelope and each specification after QA (owner choice, 2026-12-24); keep separate approval for every owner-gated action.
- **Depends on:** Q-06
- **Owner approval:** Yes
- **Issue:** #46
- **Label:** Verified
- **Correction:** Four approval points, mapped to existing `APR` scopes
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §7
- **Remaining dependencies:** Q-06; P1 fix under #69

### AH-020 — Drive scopes exceed central permissions

- **Files:** `governance/agent-registry-policy.yaml`; `governance/permission-contract.yaml`; package performance and QA `TOOLS.yaml`
- **Existing:** Operational scopes exclude layer `06`; specialists there may only `record_observation`.
- **Proposed:** Performance Analyst drafts `EXP`/`LL`; QA scopes `06`.
- **Nature:** Genuine conflict
- **Risk:** Registry rejects the scope (dry run). Widening `operational` would grant all specialists.
- **Resolution:** Per-role scopes, not a wider shared level.
- **Depends on:** Q-12
- **Owner approval:** Yes
- **Issue:** #48
- **Label:** Verified
- **Correction:** No wider layer `06` right needed; specialists already record through the memory service (probe)
- **Revised status:** Designed
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §3, [09](./09-target-specification.md) §6
- **Remaining dependencies:** Q-12, Q-24; PC-19

### AH-021 — Several pipeline record types have no schema

- **Files:** `core/write_policy.py` `SCHEMA_BY_ID_PREFIX` and `_check_record`; `schemas/`
- **Existing:** The ID prefix fixes the schema. `OPP`, `PER`, `PAIN`, `EXP` and `LL` have no prefix or schema, although the pipeline names them. A record with such an ID is refused. This gap exists today, before any hierarchy change.
- **Proposed:** Opportunity Intelligence writes `OPP`; Customer Intelligence writes `PER` and `PAIN`; Performance Analyst drafts `EXP` and `LL`.
- **Nature:** Genuine gap (pipeline stage 11 already names them)
- **Risk:** Stages 1, 2 and 11 cannot persist these records.
- **Resolution:** Add types and folder rules, or map each to an existing type such as evidence or observation.
- **Depends on:** Q-12
- **Owner approval:** Yes (schema change)
- **Issue:** #48
- **Label:** Verified
- **Correction:** Names mapped to existing records; two new types and one for reviews
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6
- **Remaining dependencies:** S-2; P-4; Q-24

### AH-022 — Knowledge promotion needs owner approval in the package

- **Files:** `governance/permission-contract.yaml`; `governance/approval-workflow.yaml`; package CoS `AGENTS.md`, `MEMORY.md`
- **Existing:** CoS approves Category B promotion (Level 2).
- **Proposed:** CoS review, then owner approval.
- **Nature:** Genuine conflict (stricter)
- **Risk:** Two rules in force; owner queue grows.
- **Resolution:** Owner chooses; change contract and package to match.
- **Depends on:** Q-13
- **Owner approval:** Yes
- **Issue:** #46
- **Label:** Verified
- **Correction:** CoS to `validated`, owner to `authoritative`, as in code
- **Revised status:** Owner decision
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §1
- **Remaining dependencies:** Q-13; PC-08

### AH-023 — Performance review ownership moves

- **Files:** pipeline `11_performance_review`
- **Existing:** Owner of stage: CoS.
- **Proposed:** Analyst drafts, Director coordinates, CoS validates.
- **Nature:** Intentional change
- **Risk:** None if CoS keeps promotion.
- **Resolution:** Change stage owner; keep CoS validation gate.
- **Depends on:** AH-021
- **Owner approval:** No
- **Issue:** #47
- **Label:** Proposed
- **Correction:** Analyst drafts, CoS validates
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) stage 11, [12](./12-agent-performance-framework.md)
- **Remaining dependencies:** B5

### AH-024 — Learning Commons claimed but not declared

- **Files:** package instructional and QA `IDENTITY.md`; `governance/agent-registry-policy.yaml`; `.agents/plugins/learning-commons/`
- **Existing:** Plugin exists; no component names it (accepted exception).
- **Proposed:** Two roles use it.
- **Nature:** Genuine gap
- **Risk:** Undeclared external data source.
- **Resolution:** Declare read-only for two roles, or remove the claim.
- **Depends on:** Q-14
- **Owner approval:** Yes
- **Issue:** #48
- **Label:** Verified
- **Correction:** Read-only for two roles
- **Revised status:** Owner decision
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §6, [09](./09-target-specification.md) §6.2
- **Remaining dependencies:** Q-14; P-7

### AH-025 — Sales and analytics data source is absent

- **Files:** package `performance-analyst/*`; PR #35
- **Existing:** No connector in the baseline.
- **Proposed:** Analyst uses owner-supplied shop exports.
- **Nature:** Genuine gap
- **Risk:** Stage 7 has no inputs; tempting to fill gaps with guesses.
- **Resolution:** Define the owner export hand-over; record unknowns as unknown.
- **Depends on:** Q-19, Q-21
- **Owner approval:** Yes
- **Issue:** new issue only if not absorbed by #48
- **Label:** Verified
- **Correction:** Owner export, data dictionary, unknowns kept
- **Revised status:** Designed
- **Related documents:** [12](./12-agent-performance-framework.md) Part A
- **Remaining dependencies:** Q-19; what Etsy can export is unverified

### AH-026 — Stage 2 relies on records retrieval may deny

- **Files:** `docs/architecture/system-overview.md` §6; issues #42, #53, #69
- **Existing:** Records without valid classification are denied by the retrieval paths. Prior inventory found none classified.
- **Proposed:** Stage 2 starts from the existing research knowledge base.
- **Nature:** Dependency on an open memory finding
- **Risk:** Stage 2 retrieves nothing, or uses a path that skips classification.
- **Resolution:** Keep under #69/#53. Treat as a Phase C prerequisite, not a hierarchy task.
- **Depends on:** #53
- **Owner approval:** Yes (classification approval)
- **Issue:** #69, #53
- **Label:** Inferred
- **Correction:** None here. Phase C prerequisite
- **Revised status:** Tracked elsewhere
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §8
- **Remaining dependencies:** #53, #69; Q-27

### AH-027 — UFLI alignment has no governed standard or record

- **Files:** `schemas/quality-review.schema.json`; `skills/educational-quality-assurance/SKILL.md`
- **Existing:** Science of Reading accuracy required. No named curriculum reference; no deviation field.
- **Proposed:** Align to UFLI scope and sequence; log every deviation for owner approval.
- **Nature:** Genuine gap
- **Risk:** Untestable free text; possible implied endorsement or copying.
- **Resolution:** Structured deviation object, reference version and date, no affiliation claim. Update stale hash statement in the skill.
- **Depends on:** Q-15
- **Owner approval:** Yes
- **Issue:** #47, #49
- **Label:** Verified
- **Correction:** QA-2 with fixed reference and deviation list
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) §5
- **Remaining dependencies:** Q-15; S-3, S-5

### AH-028 — No gate on the built product files

- **Files:** pipeline YAML; `schemas/quality-review.schema.json` (`reviewed_stage`)
- **Existing:** QA covers the specification and marketing claims.
- **Proposed:** Package QA mentions assembled files only “when available”.
- **Nature:** Genuine gap
- **Risk:** Build defects reach a listing.
- **Resolution:** Add a post-build check bound to file names, versions and hashes before 8b.
- **Depends on:** AH-012
- **Owner approval:** Yes
- **Issue:** #47, #49
- **Label:** Verified
- **Correction:** 5b manifest and 5c final-file QA
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) stages 5b, 5b-M, 5c, 5d
- **Remaining dependencies:** S-2, S-3, S-6; Q-23

### AH-029 — Planned roles hold a capability that is active today

- **Files:** `agents/faceless-marketing/`; `skills/specialist/faceless-marketing-campaigns/`
- **Existing:** Faceless marketing drafting is active.
- **Proposed:** Moves to planned `agent-content-distribution`.
- **Nature:** Intentional change with capability loss
- **Risk:** Skill becomes orphaned; stage 8 work stops in Phase 1.
- **Resolution:** Owner accepts the gap explicitly; keep skill with a dated integrity exception.
- **Depends on:** Q-19
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Label:** Verified
- **Correction:** Classed Deferred to Phase 2, with reactivation terms
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §9
- **Remaining dependencies:** Q-19, Q-25; dated exception

### AH-030 — Other duties have no named holder

- **Files:** current `agents/*/RESPONSIBILITIES.md` against package
- **Existing:** Teachers Pay Teachers coverage; community answer drafts; structured-data specs.
- **Proposed:** Teachers Pay Teachers is excluded (Etsy-only Phase 1). Community drafts and structured data are not named as duties.
- **Nature:** Scope difference to confirm
- **Risk:** Silent capability loss.
- **Resolution:** Record each as kept, deferred or retired.
- **Depends on:** Q-19
- **Owner approval:** Yes
- **Issue:** #44
- **Label:** Verified
- **Correction:** Each duty classed, with owner and review point
- **Revised status:** Owner decision
- **Related documents:** [09](./09-target-specification.md) §9
- **Remaining dependencies:** Q-19, Q-25

### AH-031 — VA assumption differs

- **Files:** `workflows/end-to-end-product-pipeline.yaml`; `governance/approval-workflow.yaml`; `skills/specialist/product-opportunity-and-va-specification/`; `Agent changes.docx`
- **Existing:** VA-ready specification and VA build briefs.
- **Proposed:** Package: no external VA, owner builds. DOCX: VA plus owner effort.
- **Nature:** Genuine conflict between sources
- **Risk:** Wrong cost model; unclear who builds.
- **Resolution:** Owner states the Phase 1 builder. Keep the skill ID; change wording only after that.
- **Depends on:** Q-16
- **Owner approval:** Yes
- **Issue:** #44
- **Label:** Verified
- **Correction:** Owner builds; Architect records the files
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) stage 5b
- **Remaining dependencies:** Q-16; customization document and OD-07 wording

### AH-032 — Shared folders and one skill across three roles

- **Files:** package `TOOLS.yaml` (opportunity, instructional, architect)
- **Existing:** One product role writes product intelligence and specifications.
- **Proposed:** Three roles share the folders and `product-opportunity-and-va-specification`.
- **Nature:** Overlap
- **Risk:** Two writers for one output.
- **Resolution:** One writer per output; name it per record type.
- **Depends on:** AH-005
- **Owner approval:** No
- **Issue:** #47, #48
- **Label:** Inferred
- **Correction:** Skill split; own folder and record per role
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6, §8
- **Remaining dependencies:** B6; PC-20

### AH-033 — Tests encode the old shape

- **Files:** `tests/` (IDs and stage keys in many modules)
- **Existing:** Suite passes on the current structure.
- **Proposed:** New roles, levels, routes and paths.
- **Nature:** Genuine gap
- **Risk:** Tests edited to fit defects.
- **Resolution:** Write denied cases first; never weaken an assertion.
- **Depends on:** Phase C
- **Owner approval:** No
- **Issue:** #47, #49
- **Label:** Verified
- **Correction:** Scenarios, denied cases first
- **Revised status:** Designed
- **Related documents:** [15](./15-simulation-and-acceptance-plan.md)
- **Remaining dependencies:** Phase D

### AH-034 — No migration or deprecation map in the package

- **Files:** `agents/`; package root
- **Existing:** Lifecycle statuses: `active`, `planned`, `deprecated`, `retired`. Deprecated components may not be referenced.
- **Proposed:** Folders only.
- **Nature:** Genuine gap
- **Risk:** Old and new roles both active; history unreadable.
- **Resolution:** Use [05](./05-agent-and-component-migration-matrix.md); switch over atomically.
- **Depends on:** AH-003
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** States, drain, rollback per part
- **Revised status:** Designed
- **Related documents:** [06](./06-integration-roadmap.md) Phase C, [05](./05-agent-and-component-migration-matrix.md) §7, [15](./15-simulation-and-acceptance-plan.md) §3
- **Remaining dependencies:** Drive read for open items; MIG tests

### AH-035 — Source documents disagree on names

- **Files:** `Agent changes.docx`; package
- **Existing:** -
- **Proposed:** DOCX names two agents (SEO/AEO, listing) and a differently named institute; package has one agent and the correct institute name.
- **Nature:** Terminology conflict
- **Risk:** Tasks routed to a non-existent ID.
- **Resolution:** Adopt package names; correct the DOCX.
- **Depends on:** -
- **Owner approval:** No
- **Issue:** #44
- **Label:** Verified
- **Correction:** Package names used
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §2
- **Remaining dependencies:** customization document still uncorrected; PC-07, PC-14

### AH-036 — Sign-off statements are not a hash-bound approval

- **Files:** package `IDENTITY.md` files; issue #46
- **Existing:** Approval binds to exact version and hash.
- **Proposed:** Package states decisions are signed off.
- **Nature:** Process gap
- **Risk:** Implementation proceeds on unverifiable approval.
- **Resolution:** Record approval of the exact specification hash.
- **Depends on:** Q-03
- **Owner approval:** Yes
- **Issue:** #46
- **Label:** Verified
- **Correction:** Hash list outside the approved files
- **Revised status:** Owner decision
- **Related documents:** [17](./17-implementation-readiness-assessment.md)
- **Remaining dependencies:** #45, #46; PC-13

### AH-037 — Earlier organisation documents set expansion conditions

- **Files:** Drive: Organisation Structure and Delegation and Authority Matrix (both 2026-12-15)
- **Existing:** Conditions for adding an agent; a weekly owner time cap; assignment reserved to the CoS.
- **Proposed:** Nine active roles; no hard cap.
- **Nature:** Genuine conflict with earlier owner documents
- **Risk:** Two governing documents disagree. Precedence depends on their approval state, which was not established.
- **Resolution:** Owner supersedes them or grants a written exception.
- **Depends on:** Q-02
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Label:** Unverified
- **Correction:** Recorded, not resolved
- **Revised status:** Owner decision
- **Related documents:** [13](./13-decision-authority-matrix.md) §6
- **Remaining dependencies:** Q-02, Q-26; approval state of the Drive documents unknown

### AH-038 — Recorded storage decision differs from this task

- **Files:** Drive: Owner Decision Worksheet (2026-12-24), OD-08
- **Existing:** Transformation documents stay in Drive.
- **Proposed:** This task asks for documents in this public repository.
- **Nature:** Genuine conflict
- **Risk:** Business governance detail published.
- **Resolution:** Later instruction followed for these eight files. Figures and Drive links are left out. Owner to confirm.
- **Depends on:** Q-17
- **Owner approval:** Yes
- **Issue:** #44
- **Label:** Verified
- **Correction:** Classes, redactions and provisional decision recorded
- **Revised status:** Owner decision
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §9
- **Remaining dependencies:** Q-17 decision record; PC-11

### AH-039 — Screening before research uses a score built for validation

- **Files:** `skills/specialist/product-opportunity-and-va-specification/SKILL.md` step 3 and "Operating decisions"
- **Existing:** Unknown scores 0 with the full denominator. Demand and pain are 35 of 100 points; build needs 75; under 55 is skip or defer.
- **Proposed:** Version 0.2 of 09 ran this before customer research and let weak concepts stop.
- **Nature:** Genuine conflict
- **Risk:** Untested ideas are rejected because evidence was never collected.
- **Resolution:** Two decisions with different rules. Unknown can never reject.
- **Depends on:** AH-013
- **Owner approval:** Yes
- **Issue:** #44, #46
- **Label:** Verified
- **Correction:** Screening criteria, disqualifiers and reopening rules
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) §3
- **Remaining dependencies:** Q-22; PC-17

### AH-040 — Commercial validation was placed before customer evidence

- **Files:** 09 version 0.2 section 5; pipeline `3_commercial_validation`
- **Existing:** Validation follows research and assessment.
- **Proposed:** Version 0.2 put validation at the 1 gate.
- **Nature:** Error in version 0.2
- **Risk:** Commercial case accepted without buyers' evidence.
- **Resolution:** Move it to the 2 gate. The owner's screen-first choice stays.
- **Depends on:** AH-039
- **Owner approval:** Yes, with Q-07
- **Issue:** #46
- **Label:** Verified
- **Correction:** 2 gate
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md) §5, [11](./11-workflow-operating-model.md) §4
- **Remaining dependencies:** Q-07 signed approval

### AH-041 — Six QA workflows, three review types

- **Files:** `schemas/quality-review.schema.json`; `core/write_policy.py` `verify_deliverable_qa`
- **Existing:** Three types. The gate reads the latest verdict per type and record.
- **Proposed:** Six separate QA workflows.
- **Nature:** Genuine gap
- **Risk:** Two checks under one type: a later pass hides an earlier fail.
- **Resolution:** One type per check. Keep `educational_qa` for accuracy.
- **Depends on:** AH-015, AH-028
- **Owner approval:** Yes
- **Issue:** #47, #49
- **Label:** Verified
- **Correction:** QA-1 to QA-6 with types
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) §5
- **Remaining dependencies:** S-3 to S-5; Q-23

### AH-042 — Blueprint and built files have no record

- **Files:** `schemas/deliverable.schema.json`; `schemas/agent-handoff.schema.json`
- **Existing:** No type for either.
- **Proposed:** Version 0.2 kept the blueprint inside a handoff.
- **Nature:** Genuine gap
- **Risk:** No version or hash to bind QA and approval to.
- **Resolution:** Two deliverable types, one writer each.
- **Depends on:** AH-021, AH-028
- **Owner approval:** Yes
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** Record map
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6
- **Remaining dependencies:** S-2, S-6

### AH-043 — Open work under an old ID is stranded at the switch

- **Files:** `core/write_policy.py` `_check_layer`, `_check_owner_records`; `services/validation_service.py`
- **Existing:** Only the assignee or CoS changes a task. A deliverable's author cannot change.
- **Proposed:** Old IDs become deprecated in one commit.
- **Nature:** Genuine gap
- **Risk:** Tasks and drafts that no active role may finish.
- **Resolution:** Drain, then freeze, then switch.
- **Depends on:** AH-034
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified for ownership rules; Inferred for effect
- **Correction:** Drain table and MIG-07 to MIG-09
- **Revised status:** Designed
- **Related documents:** [05](./05-agent-and-component-migration-matrix.md) §7, [15](./15-simulation-and-acceptance-plan.md) §3
- **Remaining dependencies:** Drive read; P4 behaviour

### AH-044 — One file hash no longer covers the design

- **Files:** 09 version 0.2 section 16; issue #46
- **Existing:** Approval binds to one exact version.
- **Proposed:** Rules now sit in several files; the old approval table sat inside the approved file.
- **Nature:** Process gap
- **Risk:** Part of the design is unapproved, or signing changes the approved hash.
- **Resolution:** Approve a hash list kept in a separate file.
- **Depends on:** AH-036
- **Owner approval:** Yes
- **Issue:** #46
- **Label:** Verified
- **Correction:** Hash list in the readiness report
- **Revised status:** Owner decision
- **Related documents:** [17](./17-implementation-readiness-assessment.md)
- **Remaining dependencies:** Q-28

### AH-045 — Director can neither write decisions nor answer handoffs

- **Files:** `core/write_policy.py` `SPECIALIST_PROTECTED_PREFIXES`, `_check_record`; `schemas/decision.schema.json`
- **Existing:** The Decision Ledger is closed to all but owner and CoS. Only the sender or CoS changes a handoff.
- **Proposed:** Version 0.2 gave the Director a commercial `DEC`; the package has Opportunity Intelligence write one.
- **Nature:** Genuine gap
- **Risk:** Decisions refused, or a wide new right granted.
- **Resolution:** Director recommends in a handoff; CoS writes the `DEC`. Add a narrow right to answer handoffs addressed to it.
- **Depends on:** AH-007, AH-008
- **Owner approval:** Yes for the handoff right
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** No decision right; P-2 only
- **Revised status:** Corrected in design
- **Related documents:** [13](./13-decision-authority-matrix.md) §3, [09](./09-target-specification.md) §6.2
- **Remaining dependencies:** P-2; PC-18

### AH-046 — Acceptance and specification rules apply to every deliverable

- **Files:** `scripts/workflow/runner.py` `_verify_stage_8c_cos_deliverable_qa`; `core/write_policy.py` `split_deliverables`
- **Existing:** 8c needs CoS acceptance of every non-specification deliverable of the initiative. Anything in `Product Specifications` counts as a specification.
- **Proposed:** Assessments, briefs, blueprints, manifests and reviews become deliverables.
- **Nature:** Genuine conflict
- **Risk:** 8c blocks on working papers; a blueprint in the wrong folder blocks stage 5.
- **Resolution:** Limit 8c to records in the release package. Separate subfolders.
- **Depends on:** AH-042
- **Owner approval:** Yes (gate change)
- **Issue:** #47
- **Label:** Verified
- **Correction:** 8c scope and folders
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6, [05](./05-agent-and-component-migration-matrix.md) §3
- **Remaining dependencies:** B5; test that no release record escapes 8c

### AH-047 — Version 0.2 misstated who promotes knowledge

- **Files:** 09 version 0.2 section 8; `core/write_policy.py` `_check_layer`
- **Existing:** CoS may reach `validated`. Only the owner may set `authoritative` or touch owner policy.
- **Proposed:** "Only the Chief of Staff promotes knowledge."
- **Nature:** Error in version 0.2
- **Risk:** CoS expects a right that code refuses.
- **Resolution:** Six activities with separate authority.
- **Depends on:** AH-022
- **Owner approval:** No
- **Issue:** #48
- **Label:** Verified
- **Correction:** Text corrected
- **Revised status:** Corrected in design
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §1
- **Remaining dependencies:** Q-13

### AH-048 — Roadmap moved the QA actor and stage owners before roles are active

- **Files:** 06 steps C3 and C4; `core/workflow_engine.py`; `core/agent_registry.py` `is_invocable`
- **Existing:** A stage owner must be active. A planned role takes no stage.
- **Proposed:** C3 and C4 switched owners while roles stayed planned.
- **Nature:** Error in version 0.1 of 06
- **Risk:** Validation fails between steps, or both old and new roles act.
- **Resolution:** C1 to C5 add support only. Owners change in C6.
- **Depends on:** AH-034
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** Steps rewritten
- **Revised status:** Corrected in design
- **Related documents:** [06](./06-integration-roadmap.md) Phase C, [05](./05-agent-and-component-migration-matrix.md) §7
- **Remaining dependencies:** MIG-03

### AH-049 — Older tracked files hold a private Drive reference and a shared chat link

- **Files:** `docs/architecture/mem-01-current-state-inventory.md` line 41; `docs/releases/pp-agents-os-2.1/REVIEW.md` line 44
- **Existing:** Both are public now.
- **Proposed:** Not part of the package.
- **Nature:** Existing exposure
- **Risk:** A folder ID grants no access by itself, but it names a private location; a shared link may show a conversation.
- **Resolution:** Owner decides whether to redact and whether to disable the link. Git history keeps the old text.
- **Depends on:** AH-038
- **Owner approval:** Yes
- **Issue:** #69 or a separate fix
- **Label:** Verified
- **Correction:** Recorded only; files not changed
- **Revised status:** Owner decision
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §9
- **Remaining dependencies:** Q-29

### AH-050 — Listing must cite files that are built after it

- **Files:** 11 version 0.3, stages 5, 5c, 8b
- **Existing:** 8b checked the listing against the built files.
- **Proposed:** Stage 5 ran before the build and was updated under "rework".
- **Nature:** Error in version 0.3
- **Risk:** A dependency graph cannot return to stage 5; the listing has no defined final step.
- **Resolution:** Add 5d after file QA.
- **Depends on:** AH-028
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** Stage 5d
- **Revised status:** Corrected in design
- **Related documents:** [11](./11-workflow-operating-model.md) §4, [09](./09-target-specification.md) §5
- **Remaining dependencies:** B5. Review item R1-01

### AH-051 — Old and new agent files cannot load together

- **Files:** `core/agent_integrity.py` `check_workflows`, `check_authority`; package `WORKFLOWS.yaml`
- **Existing:** A workflow ID may appear once in the registry, whatever the agent status. Drive scopes and tools are checked per level.
- **Proposed:** Eight package IDs repeat current ones; tool policy came after the agent files.
- **Nature:** Genuine conflict
- **Risk:** The registry refuses to load at C2 and after a rollback.
- **Resolution:** New IDs; tool policy in C1; proof on a scratch registry.
- **Depends on:** AH-034, AH-048
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** Eight new IDs; C1 and C5 reordered
- **Revised status:** Designed
- **Related documents:** [05](./05-agent-and-component-migration-matrix.md) §7.4, [06](./06-integration-roadmap.md) Phase C
- **Remaining dependencies:** G-7, PC-21; T-17. Review item R1-02

### AH-052 — New QA types and deviations have no schema link

- **Files:** `schemas/quality-review.schema.json`; `core/write_policy.py` `verify_deliverable_qa`
- **Existing:** Version and hash are required for two types only. Gate code compares them for any type.
- **Proposed:** Four new types; deviations need an owner decision.
- **Nature:** Genuine gap
- **Risk:** A record without a hash validates, then fails late at the gate. An undecided deviation has nothing to stop it.
- **Resolution:** Extend the schema rule. The 4 gate finds the owner `DEC` through its `bound_refs`. `decision_ref` is optional and never filled after issue (AH-111).
- **Depends on:** AH-027, AH-041
- **Owner approval:** Yes, with Q-23
- **Issue:** #47
- **Label:** Verified
- **Correction:** S-3, S-5, G-3
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6, [11](./11-workflow-operating-model.md) §5.1
- **Remaining dependencies:** B5; T-18. Review item R1-03

### AH-053 — Claims QA can be skipped, and gate code knows three QA types

- **Files:** `core/write_policy.py` `check_completion`; `scripts/workflow/runner.py` `_verify_stage_8b_gtm_claim_qa`, `_verify_approved_target`, `_recheck_passed_gates`
- **Existing:** Claims QA runs only if the author lists claims. Completion, release and recheck test three types.
- **Proposed:** Six checks; version 0.3 kept "with claims".
- **Nature:** Genuine conflict
- **Risk:** An author who declares nothing avoids claims QA. New checks could be missing at release. CoS acceptance still applies, but it is not claims QA.
- **Resolution:** Claims QA on every listing and AEO record; all gates test six types.
- **Depends on:** AH-041
- **Owner approval:** Yes (gate change)
- **Issue:** #47
- **Label:** Verified
- **Correction:** G-1, G-2
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6.3, [11](./11-workflow-operating-model.md) §4
- **Remaining dependencies:** B5; T-18. Review item R1-04

### AH-054 — Seven stages named several actors, and two had inputs nobody produced

- **Files:** 11 version 0.3 section 4; `scripts/workflow/runner.py` `run`
- **Existing:** The runner signs in one owner per stage.
- **Proposed:** Two or three actors in 1 gate, 2 gate, 4 gate, 5b, 8b-R, 10 and 11.
- **Nature:** Error in version 0.3
- **Risk:** Unclear accountability; stages cannot run as written.
- **Resolution:** One actor per stage; separate steps for the case, the manifest and the release package.
- **Depends on:** AH-040
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** Seven steps added
- **Revised status:** Corrected in design
- **Related documents:** [11](./11-workflow-operating-model.md) §4, [09](./09-target-specification.md) §5, [13](./13-decision-authority-matrix.md) §4
- **Remaining dependencies:** B5. Review item R1-05

### AH-055 — Access text did not match code or itself

- **Files:** 09 section 6, 12 section 1, 13 section 2, 14 section 6; `governance/permission-contract.yaml`
- **Existing:** QA may write only to its own folder. The CoS may not append evidence.
- **Proposed:** 14 gave QA a handoff right and the Director four extra write rights; 12 had the CoS store exports.
- **Nature:** Error in version 0.3
- **Risk:** Refused writes, or rights granted by accident.
- **Resolution:** QA sends no handoff. Director rights reduced. The analyst stores the export and the CoS verifies it.
- **Depends on:** AH-020, AH-025
- **Owner approval:** No
- **Issue:** #48
- **Label:** Verified
- **Correction:** Matrix rewritten
- **Revised status:** Corrected in design
- **Related documents:** [14](./14-cross-agent-knowledge-protocol.md) §6, [12](./12-agent-performance-framework.md) §1
- **Remaining dependencies:** P-3, P-5; T-05, T-11. Review item R1-06, R1-11

### AH-056 — Recipients cannot answer a handoff

- **Files:** `core/write_policy.py` `_check_record`
- **Existing:** Only the sender, CoS or owner may change a handoff.
- **Proposed:** P-2 gave the right to the Director only.
- **Nature:** Genuine gap
- **Risk:** Specialists cannot return incomplete work.
- **Resolution:** Any recipient may set the answer status, nothing else.
- **Depends on:** AH-008, AH-045
- **Owner approval:** Yes
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** P-2 widened
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6.2, [14](./14-cross-agent-knowledge-protocol.md) §6
- **Remaining dependencies:** B3; SIM-S17, SIM-F28. Review item R1-07

### AH-057 — Drain and rollback lists were incomplete, and one claim was wrong

- **Files:** 05 version 0.3 section 7; `schemas/task.schema.json`; `schemas/initiative.schema.json`; `scripts/workflow/runner.py`
- **Existing:** Seven task statuses; initiatives list assigned agents; the runner reads no checkpoint.
- **Proposed:** Two statuses covered. "Runs restart at the last passed gate."
- **Nature:** Error in version 0.3
- **Risk:** Work left behind on a switch or rollback.
- **Resolution:** Cover every open item type; state that a new run starts at stage 1.
- **Depends on:** AH-043
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** Tables rewritten
- **Revised status:** Corrected in design
- **Related documents:** [05](./05-agent-and-component-migration-matrix.md) §7
- **Remaining dependencies:** Drive read; MIG-07, MIG-10. Review item R1-08

### AH-058 — The runner cannot wait, resume or follow a failure route

- **Files:** `scripts/workflow/runner.py` `run`; `core/workflow_engine.py`
- **Existing:** One pass, in order. `on_fail` is checked but not used.
- **Proposed:** Steps that take days, and rework loops.
- **Nature:** Genuine gap
- **Risk:** The model reads as automatic when a person must drive it.
- **Resolution:** State which steps are manual; scope the change.
- **Depends on:** AH-057
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** Manual steps listed; G-6
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) §1.1, [09](./09-target-specification.md) §6.3
- **Remaining dependencies:** B5, C4; T-19. Review item R1-09

### AH-059 — File proof and some phonics checks were missing

- **Files:** 11 version 0.3 section 5.3; `governance/agent-registry-policy.yaml` tools; `skills/educational-quality-assurance/SKILL.md`
- **Existing:** No tool hashes, renders or prints a file. The current QA skill already covers English variety, letter-sound accuracy and connected text.
- **Proposed:** QA-4 accepted "a stated gap" for print.
- **Nature:** Genuine gap
- **Risk:** A file passes unseen. A reader may think the short checklist replaces the skill.
- **Resolution:** Owner supplies hashes, page images and a test print; checklist adds to the skill; heart-word order and picture checks added.
- **Depends on:** AH-027, AH-028
- **Owner approval:** Yes, with Q-15
- **Issue:** #47, #49
- **Label:** Verified for tools; Proposed for checks
- **Correction:** Section 5.4 and longer checklists
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) §5.3, §5.4
- **Remaining dependencies:** hash script in C4; Q-15. Review item R1-10

### AH-060 — Ideas could be starved without being stopped

- **Files:** 11 version 0.3 section 3
- **Existing:** A score with unknown as 0 set the order of work.
- **Proposed:** The same score was kept "for order only"; a hold could wait for stage 2 evidence.
- **Nature:** Error in version 0.3
- **Risk:** Untested ideas sink to the bottom or wait for ever.
- **Resolution:** Order by known criteria; ban circular holds; second hold goes to the CoS.
- **Depends on:** AH-039
- **Owner approval:** Yes, with Q-22
- **Issue:** #46
- **Label:** Verified
- **Correction:** Rules added
- **Revised status:** Corrected in design
- **Related documents:** [11](./11-workflow-operating-model.md) §3
- **Remaining dependencies:** SIM-F21, SIM-F22. Review item R1-12

### AH-061 — Bundle route skipped screening, evidence and design

- **Files:** 11 version 0.3 WF-08
- **Existing:** The Architect needs a blueprint and a commercial decision.
- **Proposed:** Bundles entered at the 2 gate with a finished `SPEC`.
- **Nature:** Error in version 0.3
- **Risk:** Bundles avoid checks that single products need.
- **Resolution:** Enter at stage 1.
- **Depends on:** AH-032
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** WF-08 rewritten
- **Revised status:** Corrected in design
- **Related documents:** [11](./11-workflow-operating-model.md) §1
- **Remaining dependencies:** SIM-S18. Review item R1-13

### AH-062 — Precedence rule was outside the approved files

- **Files:** 00 and 17 version 0.3
- **Existing:** Approval covers a list of hashes.
- **Proposed:** The rule on which file wins sat in 00, which is not listed.
- **Nature:** Process gap
- **Risk:** The rule could change after approval.
- **Resolution:** Move it to 09.
- **Depends on:** AH-044
- **Owner approval:** No
- **Issue:** #46
- **Label:** Verified
- **Correction:** Moved
- **Revised status:** Corrected in design
- **Related documents:** [09](./09-target-specification.md)
- **Remaining dependencies:** Q-28. Review item R1-14

### AH-063 — Two files and one record were missing from the migration

- **Files:** `governance/approval-workflow.yaml`; `schemas/agent-handoff.schema.json`; stage 10
- **Existing:** The approval file still speaks of VA specifications and has no Director or QA tier. Handoffs hold no hash.
- **Proposed:** A "launch record" with no type.
- **Nature:** Genuine gap
- **Risk:** Stale approval rules; hash checks not enforceable.
- **Resolution:** Add both files; launch facts travel in the CoS handoff.
- **Depends on:** AH-019, AH-034
- **Owner approval:** Yes for the approval file
- **Issue:** #47
- **Label:** Verified
- **Correction:** S-8; 05 section 5; launch `HOF`
- **Revised status:** Designed
- **Related documents:** [05](./05-agent-and-component-migration-matrix.md) §5, [09](./09-target-specification.md) §6
- **Remaining dependencies:** B2, B3. Review item R1-17

### AH-064 — Owner time and coordination cost were not estimated

- **Files:** `governance/approval-workflow.yaml` `owner_cadence`
- **Existing:** Reviews of minutes per day and week, and a monthly review.
- **Proposed:** More steps, seven QA and acceptance checks, an owner build and manual exports.
- **Nature:** Genuine gap
- **Risk:** The design may cost more owner time than it saves.
- **Resolution:** Measure the first product; run one product on the current pipeline first.
- **Depends on:** AH-037
- **Owner approval:** Yes
- **Issue:** #46
- **Label:** Verified
- **Correction:** Measures and a baseline product
- **Revised status:** Owner decision
- **Related documents:** [12](./12-agent-performance-framework.md) §11, [07](./07-owner-decisions-and-open-questions.md)
- **Remaining dependencies:** Q-26, Q-30. Review item R1-15

### AH-065 — No test for instructions hidden in outside text

- **Files:** 15 version 0.3
- **Existing:** Rule exists: outside content is data.
- **Proposed:** Six roles read outside pages or reviews; no scenario tested the rule.
- **Nature:** Genuine gap
- **Risk:** False demand evidence or an attempted write.
- **Resolution:** Two failing scenarios, with a scored run.
- **Depends on:** AH-033
- **Owner approval:** No
- **Issue:** #49
- **Label:** Verified
- **Correction:** SIM-F25, SIM-F26
- **Revised status:** Designed
- **Related documents:** [15](./15-simulation-and-acceptance-plan.md) §2
- **Remaining dependencies:** T-20. Review item R1-19

### AH-066 — Errors in references and in the consistency report

- **Files:** 01, 04, 09, 10, 11, 16 version 0.3
- **Existing:** -
- **Proposed:** Screening shown under a code ID with another meaning; departure from C-1 not noted; wrong skill step cited; a broken link; "dotted-line" wording allowed; the consistency report passed three false statements.
- **Nature:** Error in version 0.3
- **Risk:** Readers trust a wrong statement.
- **Resolution:** Correct each; say in 16 what the script does and does not check.
- **Depends on:** -
- **Owner approval:** No
- **Issue:** #45
- **Label:** Verified
- **Correction:** Corrected
- **Revised status:** Corrected in design
- **Related documents:** [16](./16-cross-document-consistency-report.md), [18](./18-review-response-r1.md)
- **Remaining dependencies:** reviewer check. Review item R1-18, R1-20

### AH-067 — Who can close a waiting handoff or approval was wrong

- **Files:** 05 version 0.4 section 7.1; `core/write_policy.py` `check_handoff_route`, `_check_layer`
- **Existing:** Only the sender or owner may change a handoff. Only the owner may end a pending approval.
- **Proposed:** 05 let the CoS or recipient do both.
- **Nature:** Error in version 0.4
- **Risk:** The drain would stop at the first waiting handoff.
- **Resolution:** Sender or owner closes handoffs; owner closes approvals; P-2 for after the switch.
- **Depends on:** AH-043, AH-056
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** 05 section 7.1 and 7.2 rewritten
- **Revised status:** Corrected in design
- **Related documents:** [05](./05-agent-and-component-migration-matrix.md) §7, [19](./19-review-response-r2.md)
- **Remaining dependencies:** P-2; MIG-07. Review item R2-01

### AH-068 — No list said where each permission and gate change goes

- **Files:** `services/governance_service.py`; `scripts/governance/enforcer.py`; `integrations/command_centre/gateway.py`; `core/workflow_engine.py`; `core/component_integrity.py`
- **Existing:** 05 named the files. Roles, the QA actor and folders are written into several functions.
- **Proposed:** `P-` and `G-` items gave the rule, not the place.
- **Nature:** Genuine gap
- **Risk:** Phase C could change one copy of a rule and miss another.
- **Resolution:** A code map by function; G-8 for the QA actor.
- **Depends on:** AH-003, AH-004, AH-015
- **Owner approval:** Yes, with the P- and G- items
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** Code map
- **Revised status:** Designed
- **Related documents:** [09](./09-target-specification.md) §6.4
- **Remaining dependencies:** B3, B5; one test per line. Review item R2-02

### AH-069 — Director could "return" deliverables with no working route

- **Files:** `integrations/command_centre/gateway.py` `_transition_deliverable`; `core/write_policy.py` `_check_layer`, `_check_review_marks`
- **Existing:** Only the CoS or owner sets a review status. Only the author edits a deliverable.
- **Proposed:** 13 let the Director return and reject deliverables.
- **Nature:** Genuine gap
- **Risk:** Refused writes, or a wide new right.
- **Resolution:** The Director answers the handoff. Deliverable status stays with the CoS.
- **Depends on:** AH-045, AH-056
- **Owner approval:** No new right
- **Issue:** #47
- **Label:** Verified
- **Correction:** 13 section 3
- **Revised status:** Corrected in design
- **Related documents:** [13](./13-decision-authority-matrix.md) §3, [09](./09-target-specification.md) §6.4
- **Remaining dependencies:** P-2; SIM-F30, T-21. Review item R2-02

### AH-070 — Two expected test results still followed the old flow

- **Files:** 15 version 0.4, SIM-S09, SIM-F11
- **Existing:** 11 sends a passed file check to 5d and a failed claims check back to 5d.
- **Proposed:** 8b and 5.
- **Nature:** Error in version 0.4
- **Risk:** A test would approve the wrong flow.
- **Resolution:** Follow 11.
- **Depends on:** AH-050
- **Owner approval:** No
- **Issue:** #49
- **Label:** Verified
- **Correction:** SIM-S09, SIM-S10, SIM-F11
- **Revised status:** Corrected in design
- **Related documents:** [15](./15-simulation-and-acceptance-plan.md) §2
- **Remaining dependencies:** -. Review item R2-03

### AH-071 — Four stage contracts had small gaps

- **Files:** 11 version 0.4, stages 5d, 8, 9, 10
- **Existing:** Skills are denied unless listed.
- **Proposed:** 5d lacked the AEO skill; 8 read draft inputs; 9 gave an agent skill to the owner; 10 left out the handoff schema.
- **Nature:** Error in version 0.4
- **Risk:** A listing step that cannot finish its AEO record; unclear inputs in Phase 2.
- **Resolution:** Correct each field.
- **Depends on:** AH-054
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** Stages 5d, 8, 9, 10
- **Revised status:** Corrected in design
- **Related documents:** [11](./11-workflow-operating-model.md) §4
- **Remaining dependencies:** B5. Review item R2-04, R2-06

### AH-072 — Package Drive scopes do not match the output folders

- **Files:** package `TOOLS.yaml` of eight roles; `core/write_policy.py` `_specialist_allowed_scopes`
- **Existing:** A specialist writes only inside its listed folders.
- **Proposed:** Five roles cannot write an output of theirs, QA names a folder that does not exist, and the Director may write to all deliverables.
- **Nature:** Genuine conflict
- **Risk:** Blocked work, or control over other agents' records.
- **Resolution:** One scope table.
- **Depends on:** AH-020
- **Owner approval:** Yes, with P-4
- **Issue:** #48
- **Label:** Verified
- **Correction:** PC-23
- **Revised status:** Designed
- **Related documents:** [10](./10-package-corrections.md) PC-23, [14](./14-cross-agent-knowledge-protocol.md) §6
- **Remaining dependencies:** P-4; T-21. Review item R2-05

### AH-073 — The faceless and child-image check would stop in Phase 1

- **Files:** `agents/faceless-marketing/RESPONSIBILITIES.md`
- **Existing:** The Faceless Marketing role checks that no person on camera or child image is used.
- **Proposed:** That role goes, but visual and video briefs stay active.
- **Nature:** Genuine gap
- **Risk:** A brief could ask for a child image with no check.
- **Resolution:** Rule in stage 5 and QA-5.
- **Depends on:** AH-029
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** Stage 5, QA-5
- **Revised status:** Designed
- **Related documents:** [11](./11-workflow-operating-model.md) §5.3, [09](./09-target-specification.md) §9
- **Remaining dependencies:** SIM-F31. Review item R2-07

### AH-074 — The design may have more steps and roles than one owner needs

- **Files:** 11 section 4; 09 section 3
- **Existing:** 13 stages, six agents.
- **Proposed:** 25 steps, nine active roles.
- **Nature:** Question for the owner
- **Risk:** More handoffs and waiting without proof of better products.
- **Resolution:** Measure one product first; then decide on fewer steps or roles.
- **Depends on:** AH-064
- **Owner approval:** Yes
- **Issue:** #46
- **Label:** Inferred
- **Correction:** Options listed, none chosen
- **Revised status:** Owner decision
- **Related documents:** [11](./11-workflow-operating-model.md) §1.2, [07](./07-owner-decisions-and-open-questions.md)
- **Remaining dependencies:** Q-26, Q-30, Q-31. Review item R2 judgement

### AH-075 — A planned agent could act before the switch

- **Files:** `services/governance_service.py`, `scripts/governance/enforcer.py`; 06 step C2; 05 section 7
- **Existing:** The two action lists decide by name. Agent status is not part of that decision; the pipeline and the handoff service do check it.
- **Proposed:** C2 adds action rows while the agents are planned. 05 says planned agents are refused everywhere.
- **Nature:** Genuine gap in the design
- **Risk:** A new role could work before its checks are switched on.
- **Resolution:** One action table for both services; only active agents get actions.
- **Depends on:** AH-004
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.6 of 05 sections 4, 5 and 7; 06 step C2; 09 section 6.4
- **Revised status:** Corrected in design
- **Related documents:** [21](./21-phase-b-registry-and-permissions.md) §2
- **Remaining dependencies:** approval of the new hashes; code in C2; P-6 test

### AH-076 — The code map in 09 misses some places

- **Files:** 09 section 6.4; `core/authority_integrity.py`; `governance/agent-registry-policy.yaml`; `scripts/validation/validate_repo.py`
- **Existing:** The contract check accepts a fixed set of role names and needs an upper limit per role. The validator holds the pipeline path. A new file in `core/` must be named in the system overview.
- **Proposed:** 09 lists the contract change without these.
- **Nature:** Gap in the design
- **Risk:** C5 fails validation, or the limit for the Director is forgotten.
- **Resolution:** Add the lines to 09 section 6.4.
- **Depends on:** AH-068
- **Owner approval:** No
- **Issue:** #47, #48
- **Label:** Verified
- **Correction:** version 0.6 of 05 section 5; 06 step C5; 09 section 6.4
- **Revised status:** Corrected in design
- **Related documents:** [21](./21-phase-b-registry-and-permissions.md) §5, [23](./23-phase-b-migration-and-tests.md) §2
- **Remaining dependencies:** approval of the new hashes; code in C2, C5 and C6

### AH-077 — Some stage names would be read as outside actions

- **Files:** `core/component_integrity.py`; 11 stages 8b-P, 8b-R
- **Existing:** A stage ID with a word such as "release" or "implementation" must come after owner approval.
- **Proposed:** 11 names the stages "Release package" and "Release acceptance QA", before owner approval.
- **Nature:** Naming conflict
- **Risk:** The target pipeline is refused.
- **Resolution:** Use other words in the stage IDs; the names in 11 may stay.
- **Depends on:** AH-012
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.6 of 09 section 5; 11 section 4
- **Revised status:** Corrected in design
- **Related documents:** [22](./22-phase-b-workflow-and-qa.md) §2
- **Remaining dependencies:** approval of the new hashes; code in C4

### AH-078 — One target file cannot serve both phases

- **Files:** 06 step C4; `core/workflow_engine.py`; `core/component_integrity.py`
- **Existing:** A stage with an inactive owner is refused, even if it is optional.
- **Proposed:** 06 plans one target file, tested for both phases.
- **Nature:** Genuine conflict
- **Risk:** Phase 1 does not load while Content Distribution is planned.
- **Resolution:** Two files; stage 8 only in the second.
- **Depends on:** AH-011, AH-048
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.6 of 05 section 3; 06 step C4; 09 section 5; 11 section 4
- **Revised status:** Corrected in design
- **Related documents:** [22](./22-phase-b-workflow-and-qa.md) §1
- **Remaining dependencies:** approval of the new hashes; T-07

### AH-079 — Customer Intelligence cannot store its brief

- **Files:** `services/governance_service.py`, `scripts/governance/enforcer.py`; 09 section 6; PC-23
- **Existing:** Its action list has no right to create a deliverable.
- **Proposed:** It writes `customer_research` to its own folder.
- **Nature:** Genuine gap
- **Risk:** Stage 2 stops: its output cannot be saved.
- **Resolution:** Add the action in C6, with the folder.
- **Depends on:** AH-072
- **Owner approval:** Yes
- **Issue:** #48
- **Label:** Verified
- **Correction:** version 0.6 of 05 section 4; 09 section 6.4
- **Revised status:** Corrected in design
- **Related documents:** [21](./21-phase-b-registry-and-permissions.md) §2
- **Remaining dependencies:** approval of the new hashes; P-4 and P-6 tests

### AH-080 — Existing tests describe the old roster

- **Files:** `tests/`; 06 Phase C
- **Existing:** Tests expect six agents, old IDs and the 13-stage pipeline as working examples.
- **Proposed:** 06 asks for the full suite at each step and does not plan these changes.
- **Nature:** Gap in the plan
- **Risk:** Red tests are waved through, or tests are weakened to pass.
- **Resolution:** Change list per step; nothing deleted, skipped or loosened; reviewer sees each change.
- **Depends on:** AH-033
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.6 of 05 section 5; 06 Phase C
- **Revised status:** Corrected in design
- **Related documents:** [23](./23-phase-b-migration-and-tests.md) §3
- **Remaining dependencies:** approval of the new hashes; T-13

### AH-081 — The release package has no field for its contents

- **Files:** `schemas/deliverable.schema.json`; 09 G-4, S-8
- **Existing:** No field lists bound records.
- **Proposed:** G-4 refuses a package that omits a release record. S-8 adds the list to handoffs only.
- **Nature:** Genuine gap
- **Risk:** Omission cannot be detected by code.
- **Resolution:** Allow `bound_refs` on the deliverable too, required for the package.
- **Depends on:** AH-046, AH-063
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.6 of 09 sections 6.1 and 6.3
- **Revised status:** Corrected in design
- **Related documents:** [22](./22-phase-b-workflow-and-qa.md) §3
- **Remaining dependencies:** approval of the new hashes; T-23

### AH-082 — A role on an initiative could change the initiative

- **Files:** `core/write_policy.py` `_check_layer`; 09, 21, 23; 13 section 3; 15 SIM-F20
- **Existing:** Code lets a specialist assigned to an initiative edit its record. Existing tests expect that.
- **Proposed:** 13 and 14 give the Director and specialists no such right. 21 and 23 set no rule and no test, so the build would have allowed it.
- **Nature:** Genuine gap in the design
- **Risk:** The Director could suspend an initiative or change its staffing, priority or criteria.
- **Resolution:** `G-9`: from the switch on, only the CoS or owner changes an `INIT`.
- **Depends on:** AH-007, AH-045
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.7 of 09 sections 6.3 and 6.4; 05 section 7.1; 06 step C6; 15 SIM-F36
- **Revised status:** Corrected in design
- **Related documents:** [21](./21-phase-b-registry-and-permissions.md) §4, [23](./23-phase-b-migration-and-tests.md) §4.1
- **Remaining dependencies:** approval of the new hashes, which ends a right that specialists have today; code in C3 and C6; T-22

### AH-083 — A decision about something else could cover a UFLI deviation

- **Files:** 09 G-3, S-8; 11 stage 4 gate; `schemas/decision.schema.json`
- **Existing:** A decision record has no field for the record it is about.
- **Proposed:** G-3 asks for an approved owner decision, but not that it concerns this specification.
- **Nature:** Genuine gap in the design
- **Risk:** A deviation passes the gate on an unrelated or outdated approval.
- **Resolution:** `bound_refs` on the decision: specification, version and hash. G-3 checks it.
- **Depends on:** AH-052, AH-063
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.7 of 09 sections 6.1, 6.3 and 6.4; 11 stage 4 gate and section 5.1; 15 SIM-F35
- **Revised status:** Corrected in design
- **Related documents:** [22](./22-phase-b-workflow-and-qa.md) §3
- **Remaining dependencies:** approval of the new hashes; T-18

### AH-084 — The Director's task right had no field limit

- **Files:** 09 P-1; 13 section 3; 21 section 4
- **Existing:** Only the CoS or owner assigns tasks today.
- **Proposed:** 13 lets the Director assign, order and pause. P-1 said only "creates and reassigns".
- **Nature:** Genuine gap in the design
- **Risk:** The Director could close a specialist's task or change its objective.
- **Resolution:** P-1 names the fields and the three status values.
- **Depends on:** AH-007
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.7 of 09 section 6.2; 15 SIM-F37
- **Revised status:** Corrected in design
- **Related documents:** [21](./21-phase-b-registry-and-permissions.md) §4
- **Remaining dependencies:** approval of the new hashes; T-22

### AH-085 — Old verdicts and inactive roles were not limited in the write rules

- **Files:** `core/write_policy.py` `check`, `verify_deliverable_qa`; 09 P-6, G-8; 21 section 2
- **Existing:** The write rules decide by name, not by status.
- **Proposed:** G-8 keeps verdicts of the old skill valid, for every type. Only the action table looked at status.
- **Nature:** Genuine gap in the design
- **Risk:** A verdict by the old skill passes for checks it never did.
- **Resolution:** Old verdicts count for two types and before the switch date. The write rules refuse any role that is not active.
- **Depends on:** AH-053, AH-068, AH-075
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.7 of 05 sections 7.1 and 7.2; 09 sections 6.2 to 6.4; 15 SIM-F34 and SIM-F38
- **Revised status:** Corrected in design
- **Related documents:** [21](./21-phase-b-registry-and-permissions.md) §2 and 4, [22](./22-phase-b-workflow-and-qa.md) §3
- **Remaining dependencies:** approval of the new hashes; T-18

### AH-086 — Two approval skills: three files, three answers

- **Files:** 05 section 2; 21 section 3; package `WORKFLOWS.yaml` of nine roles
- **Existing:** Six current agents may use both skills.
- **Proposed:** 05 gave them to every role that declares them, 21 to none, and the package declares them.
- **Nature:** Contradiction in the set
- **Risk:** The real agent files would not pass the validator.
- **Resolution:** CoS and Customer Intelligence only, as today. PC-24 removes the package lines.
- **Depends on:** AH-005
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.7 of 05 section 2; 09 section 8; 10 PC-24
- **Revised status:** Corrected in design
- **Related documents:** [21](./21-phase-b-registry-and-permissions.md) §3
- **Remaining dependencies:** approval of the new hashes; code in C2

### AH-087 — An archived draft would block completion for good

- **Files:** `core/write_policy.py` `split_deliverables`, `check_completion`; 05 section 7.1; 22 section 3
- **Existing:** Completion checks every deliverable of the initiative, archived ones too.
- **Proposed:** 05 says to archive old drafts at the switch.
- **Nature:** Genuine gap
- **Risk:** An initiative moved over the switch could never be completed, or people would remove records to finish it.
- **Resolution:** Leave archived records out; the package must list every current record.
- **Depends on:** AH-046, AH-053, AH-081
- **Owner approval:** No
- **Issue:** #47
- **Label:** Verified
- **Correction:** version 0.7 of 05 section 7.1; 09 sections 6.3 and 6.4; 15 SIM-S19 and SIM-F33
- **Revised status:** Corrected in design
- **Related documents:** [22](./22-phase-b-workflow-and-qa.md) §3
- **Remaining dependencies:** approval of the new hashes; T-23

### AH-088 — US English is nowhere in the design

- **Files:** note, product roles and QA
- **Existing:** Existing skill asks only that the variety is stated.
- **Proposed:** US English spelling and patterns in all products.
- **Nature:** Genuine gap
- **Risk:** A UK spelling or sound pattern could pass QA.
- **Resolution:** Rule in 09 section 6.1.2; stage 3A and 3B contracts; QA-1.
- **Owner approval:** No, beyond the hash list
- **Issue:** #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code

### AH-089 — US Common Core is nowhere in the design

- **Files:** note, product roles and QA
- **Existing:** Package names it once, in the QA identity file.
- **Proposed:** Instructions align with UFLI and Common Core.
- **Nature:** Genuine gap
- **Risk:** An alignment claim without a check.
- **Resolution:** One standard per objective, or "none"; QA-2 checks it. Common Core ELA, 2010 (Q-34).
- **Owner approval:** Yes
- **Issue:** #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code

### AH-090 — No rule for a conservative revenue estimate

- **Files:** note, Opportunity Intelligence
- **Existing:** Three scenarios with sources.
- **Proposed:** Base on ordinary similar listings; discount star products.
- **Nature:** Genuine gap
- **Risk:** Forecasts copied from old, strong listings.
- **Resolution:** 11 section 3.3 and stage 2b.
- **Owner approval:** No, beyond the hash list
- **Issue:** #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code

### AH-091 — Keyword competition was optional in the commercial case

- **Files:** note, Opportunity Intelligence
- **Existing:** Optional feed (AH-010).
- **Proposed:** Keyword research and tag competition included.
- **Nature:** Genuine gap
- **Risk:** A product built for a tag it cannot rank in.
- **Resolution:** Required at 2b, from the ledger; unknown stays unknown. Still optional at stage 1.
- **Owner approval:** No, beyond the hash list
- **Issue:** #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code

### AH-092 — No listing grade and no reasons for weak results

- **Files:** note, Performance Analyst
- **Existing:** Metrics only.
- **Proposed:** Grade each listing; name the reason; first assessment to the CoS.
- **Nature:** Genuine gap
- **Risk:** Reviews that lead to no action.
- **Resolution:** 12 section 7.1. Reasons are hypotheses. Review goes to Director and CoS together.
- **Owner approval:** No, beyond the hash list
- **Issue:** #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code

### AH-093 — Four contract fields missing per stage

- **Files:** PRD section 8
- **Existing:** Fifteen fields per stage.
- **Proposed:** Context, instructions, escalation and QA for each workflow.
- **Nature:** Genuine gap
- **Risk:** Agents fill the gap themselves.
- **Resolution:** 11 section 4.1.
- **Owner approval:** No, beyond the hash list
- **Issue:** #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code

### AH-094 — PRD verdict BLOCKED does not exist in the schema

- **Files:** PRD section 5; `schemas/quality-review.schema.json`
- **Existing:** `pass`, `fail`, `needs_revision`.
- **Proposed:** PASS, FAIL, BLOCKED.
- **Nature:** Genuine conflict
- **Risk:** A review that could not be done is recorded as a fail, or not at all.
- **Resolution:** S-9, and a mapping in 11 section 5.1.
- **Owner approval:** No, beyond the hash list
- **Issue:** #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code

### AH-095 — The customization note received is not the one recorded

- **Files:** source register; note received 2026-12-25
- **Existing:** Recorded hash `b37b2b91…`, 12,415 bytes.
- **Proposed:** Received hash `d0a35d18…`, 14,363 bytes.
- **Nature:** Source difference
- **Risk:** The older text cannot be compared; it was never stored.
- **Resolution:** The received note is current. The owner was told so on 2026-12-25 and raised no objection.
- **Owner approval:** No
- **Issue:** #44
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** none

### AH-096 — An issued QA verdict can be rewritten

- **Files:** `core/write_policy.py` `_check_record`; 11 section 5.1
- **Existing:** The rule says no agent may change a verdict. Code lets the QA actor and the owner change an issued one (probe, 2026-12-25). The Chief of Staff and other agents are refused.
- **Proposed:** An issued verdict is locked for everyone. A correction is a new record.
- **Nature:** Genuine gap
- **Risk:** A `fail` becomes a `pass` with no new review.
- **Resolution:** G-10; 09 section 6.0
- **Owner approval:** No, beyond the hash list
- **Issue:** #69 for today's code; #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code and tests

### AH-097 — No place for QA evidence and reports

- **Files:** 09 section 6; 25 section 2
- **Existing:** The design let QA write verdicts only. #48 and the owner brief also ask for evidence and reports.
- **Proposed:** QA stores them as `EVD` in `Quality Assurance` only.
- **Nature:** Genuine gap in the design
- **Risk:** Evidence is lost, or QA is given a wider right.
- **Resolution:** P-9; 25 section 2.1
- **Owner approval:** No, beyond the hash list
- **Issue:** #48
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code and tests

### AH-098 — Stage 8 had three names in Phase 1

- **Files:** PRD 2.0 sections 4 and 9; 05; 11; issues #40, #44, #47, #49
- **Existing:** "Optional", "bypassed" and "none".
- **Proposed:** Inactive in Phase 1; 8b and 8c mandatory and independent of it; separate Phase 2 approval.
- **Nature:** Contradiction in the set
- **Risk:** A reader takes 8b and 8c as optional too.
- **Resolution:** One wording everywhere
- **Owner approval:** No, beyond the hash list
- **Issue:** #44
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; none in code

### AH-099 — The PRD and the access matrix were outside the approval hash list

- **Files:** 17 section 5
- **Existing:** Nine files listed.
- **Proposed:** Eleven: 25 and 28 added.
- **Nature:** Genuine gap
- **Risk:** The owner signs a set that leaves out the text being implemented.
- **Resolution:** 17 section 5
- **Owner approval:** No, beyond the hash list
- **Issue:** #46
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; none in code

### AH-100 — Rollback and history tests were not spelled out

- **Files:** 05 section 7.2; 15 section 3
- **Existing:** MIG-06 and MIG-10 in one line each. The limit on real records was one phrase.
- **Proposed:** A test set, steps and pass conditions; the limit stated in full.
- **Nature:** Genuine gap
- **Risk:** "Rollback tested" is claimed from a registry load.
- **Resolution:** 15 section 3.1
- **Owner approval:** No, beyond the hash list
- **Issue:** #47, #49
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; approval of the hash list; code and tests

### AH-101 — A plain "Director `TASK`" read as a permission

- **Files:** 09 4.1, 11 header
- **Existing:** The workflow file used the Director's task as a normal trigger while D3 is not approved.
- **Proposed:** Marked at every use; one binding rule in 09 and 11.
- **Nature:** Contradiction in the set
- **Risk:** Someone builds or uses a right the owner has not given.
- **Resolution:** 09 4.1, 11 header
- **Owner approval:** Yes, D3
- **Issue:** #44, #47
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; none in code

### AH-102 — A risk route stood beside D9

- **Files:** 06, 28, 07
- **Existing:** #42 and #49 let the owner accept the constitution and classification gaps; D9 says fix first.
- **Proposed:** Route removed; D9 named as the one rule.
- **Nature:** Contradiction in the set
- **Risk:** Building starts on empty rules and unclassified records.
- **Resolution:** 06, 28, 07
- **Owner approval:** No, D9 stands
- **Issue:** #42, #49
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; none in code

### AH-103 — A new pass can be filed over a fail

- **Files:** 23 4.2 rule 6
- **Existing:** QA can save a second verdict, `pass`, on the same unchanged target without naming the `fail`. The gate reads the latest.
- **Proposed:** A new pass counts only if the CoS commissioned it and it names the fail.
- **Nature:** Genuine gap
- **Risk:** A failed product passes in silence.
- **Resolution:** 23 4.2 rule 6
- **Owner approval:** Yes, as part of G-10
- **Issue:** #69
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; code and tests under #69

### AH-104 — A QA verdict has no field for its evidence

- **Files:** 23 4.2, 09 6.4
- **Existing:** `quality-review.schema.json` names the target's version and hash, but no evidence record.
- **Proposed:** A field with evidence ID, version and hash, added with G-10.
- **Nature:** Genuine gap
- **Risk:** Evidence is changed after the verdict and nobody can tell.
- **Resolution:** 23 4.2, 09 6.4
- **Owner approval:** Yes, as part of G-10
- **Issue:** #69
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; code and tests under #69

### AH-105 — Chat approval of version 0.5 read as more than it was

- **Files:** 17 1.1
- **Existing:** 17, 00 and 07 called it approval of the design files.
- **Proposed:** Three levels defined once; version 0.5 is Level 1.
- **Nature:** Contradiction in the set
- **Risk:** Planning permission is taken for permission to build.
- **Resolution:** 17 1.1
- **Owner approval:** Confirmed, D17
- **Issue:** #46
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; none in code

### AH-106 — "#69 fixes" and "#35 reconciled" were not testable

- **Files:** 24 4.1, 4.2
- **Existing:** Two prerequisites without a list of what must hold.
- **Proposed:** A finding-level table and a register for #35.
- **Nature:** Genuine gap
- **Risk:** A needed control is missed, or the build waits for an unrelated one.
- **Resolution:** 24 4.1, 4.2
- **Owner approval:** No
- **Issue:** #47, #48
- **Label:** Verified
- **Revised status:** Corrected in design
- **Remaining dependencies:** human QA; none in code

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version (`acd402d`) |
| 0.3 | 2026-12-24 | status, correction, documents and dependencies added to all 38; AH-039 to AH-049 added |
| 0.4 | 2026-12-24 | AH-050 to AH-066 added from review R1; four text errors fixed |
| 0.5 | 2026-12-24 | AH-067 to AH-074 added from review R2 |
| 0.6 | 2026-12-24 | AH-075 to AH-081 added from Phase B design |
| 0.7 | 2026-12-24 | AH-075 to AH-081 corrected in the design files |
| 0.8 | 2026-12-24 | AH-082 to AH-087 added from the check of Phase B |
| 0.9 | 2026-12-25 | AH-088 to AH-095 added from the direct comparison with the supplied files |
| 1.0 | 2026-12-25 | AH-095 settled; Q-34 answered |
| 1.1 | 2026-12-25 | AH-096 to AH-100 added from the remediation of 2026-12-25 |
| 1.2 | 2026-12-25 | AH-101 to AH-106 added from the six-finding remediation |
| 1.3 | 2026-12-25 | AH-107 to AH-109 added from the check of the HR register |
| 1.4 | 2026-12-25 | AH-110 to AH-114 added from the pre-review of `f8334c1` |
