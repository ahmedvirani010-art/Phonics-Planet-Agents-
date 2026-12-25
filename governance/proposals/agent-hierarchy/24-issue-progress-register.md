# 24 — Issue progress and evidence register (#40–#49)

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.5 |
| Revision date | 2026-12-25 |
| Status | Draft. Author's assessment, not independent QA |
| Sources | issues #40–#49 and #69; the branches in section 1, read on 2026-12-25 |
| Depends on | [delta register](./delta-register.md) |
| Unresolved | the owner decision register in [07](./07-owner-decisions-and-open-questions.md) |

Statuses: COMPLETED, PARTIALLY COMPLETED, NOT STARTED, BLOCKED, UNVERIFIED, OWNER DECISION REQUIRED. A closed issue, a document, a merge or a green CI run is not operational acceptance. All ten issues are open. None is COMPLETED. **No hierarchy code exists on any branch.**

## 1. Branches assessed

| Branch | Commit | State |
|---|---|---|
| `feat/cos-baseline` | `0bd0561` | code baseline; unchanged; CI passed |
| `claude/youthful-bohr-ewc15h` | assessed at `bfcf597` | baseline, design documents and #69 fixes. Not merged, no pull request. CI passed on Linux and Windows at `bfcf597`. At `5d62535` Windows failed on one test with too short a time limit; only the test was changed |
| `claude/stoic-einstein-7lpakf` | `ec4247a` | merged into the branch above; nothing left to take |
| `claude/sys-69-read-limits` | `12c61d7` | merged into the branch above; nothing left to take |
| `claude/elegant-tesla-a0tgu9` | `d5a0e14` | first discovery documents; kept as history |
| `feat/int-01-integrations` | `c1ca1c4` | pull request #35, open, against the baseline |

## 2. Summary

| Issue | Subject | Status | Next action | By |
|---|---|---|---|---|
| #40 | programme | PARTIALLY COMPLETED | keep this register current | agent |
| #41 | hierarchy delta | PARTIALLY COMPLETED | human QA | reviewer |
| #42 | knowledge corpus | PARTIALLY COMPLETED | approve or change the K-F1 and K-F2 drafts | owner |
| #43 | runtime evidence | BLOCKED; runtime UNVERIFIED | provide a host before go-live | owner |
| #44 | decision pack | PARTIALLY COMPLETED | human QA | reviewer |
| #45 | independent QA | BLOCKED, deferred by the owner | name a human reviewer | owner |
| #46 | approval | OWNER DECISION REQUIRED; unsigned | D1, then D2 and D3 | owner |
| #47 | implement hierarchy | NOT STARTED, gated | none until section 4 is met | - |
| #48 | memory and context | NOT STARTED, gated | none until section 4 is met | - |
| #49 | implementation QA | NOT STARTED, gated | none until #47 and #48 | reviewer |

### 2.1 Four different states

"Tested by the author" is not independent.

| Item | On the branch | On the baseline | Independently tested | Works in real use |
|---|---|---|---|---|
| Design documents, PRD 2.1 draft | yes | no | **no** | n/a |
| K-F3 per-folder read limits, QA limits included | yes; author tests pass | **no** | **no** | **UNVERIFIED** |
| Approval, task and stale-work checks (#69) | yes; author tests pass | **no** | **no** | **UNVERIFIED** |
| Owner's public key | no | no | - | - |
| K-F1 constitution, K-F2 classification | private drafts only | no | no | no; Drive unchanged |
| Eleven-role hierarchy | **no code** | no | no | no |
| Lock on issued QA verdicts (`G-10`) | design only; the code allows a rewrite | no | no | no |
| Memory and integrity work of #15–#22 and #25–#32 | yes | yes | see those issues | **UNVERIFIED** |

## 3. Per issue

| Issue | Done, with evidence | Outstanding acceptance | Reuse | Blocker |
|---|---|---|---|---|
| #40 | scope, this register, [00](./00-master-index.md) | every gate from #45 on | #15–#22, #25–#32, #36–#39 | #45 |
| #41 | F1 to F21 in the [delta register](./delta-register.md); [report](./issues-40-42-consolidated-report.md) section 1. Six criteria pass on an AI check only | human verification | [02](./02-existing-system-inventory.md), [03](./03-current-vs-target-comparison.md) | no reviewer |
| #42 | [DISC-02](../../../docs/architecture/disc-02-knowledge-corpus-inventory.md), 277 items; [25](./25-role-access-matrix.md). Not to be repeated | K-F1, K-F2 owner approval; K-F3 on the baseline; human QA | DISC-02 | owner; #69 |
| #43 | tests mapped; evidence list for a live host: [26](./26-hierarchy-test-crosswalk.md) sections 2 to 4 | traces L-1 to L-8 observed | MEM and SYS tests | no host |
| #44 | [decision pack](./decision-pack.md) 1.4; [PRD 2.1 draft](./28-agent-hierarchy-prd-v2.1-draft.md); 09 to 15, 21 to 23 | human QA | - | #45 |
| #45 | form with 20 criteria in the [QA checklist](./qa-checklist.md), all BLOCKED. Two AI reviews ([18](./18-review-response-r1.md), [19](./19-review-response-r2.md)) do not count | the whole review | the form | no reviewer |
| #46 | empty form in the pack; hash list in [17](./17-implementation-readiness-assessment.md) | signature on the exact hash; D1, D2, D3 | the form | #45 |
| #47 | design and a scratch trial only: [21](./21-phase-b-registry-and-permissions.md) to [23](./23-phase-b-migration-and-tests.md) | all code and tests | SYS validators and tests | section 4 |
| #48 | access matrix only: [25](./25-role-access-matrix.md) | all code and tests | MEM services | section 4 |
| #49 | nothing | all | SYS and MEM results | #47, #48 |

The "outside review is done" note of 2026-12-24 was replaced by the owner on 2026-12-25: human QA is pending.

## 4. Dependency register: what blocks implementation

#47 and #48 start only when 1 to 6 are all met.

| # | Dependency | State | Who | Tracked in |
|---|---|---|---|---|
| 1 | #45 human PASS, then #46 signature on the exact hash | not done | owner, reviewer | #45, #46 |
| 2 | #69 control fixes on the baseline | on this branch only | owner allows the merge | #69 |
| 3 | owner's public key on the baseline | missing. Without it every approval is refused | owner | #69 |
| 4 | constitution (K-F1) and classification (K-F2) approved and in place | drafts with the owner; Drive unchanged | owner | #69 |
| 5 | pull request #35 reconciled | open | owner decides the merge; order settled (D8) | #35 |
| 6 | baseline re-verified after 2, 3 and 5 | cannot start | agent, then reviewer | #69 |
| 7 | synthetic migration, rollback and history tests | written, not run | agent | #47, #49 |
| 8 | live-host test | no host. Blocks **go-live**, not building | owner | #43 |
| 9 | UFLI edition and date | missing. Blocks curriculum QA of a product | owner | #46 |

### 4.1 #69

| Item | Effect here |
|---|---|
| K-F1, K-F2, K-F3 | rows 2 and 4 |
| Approval, task and stale-work controls | row 2 |
| **New, 2026-12-25:** an issued QA verdict can be rewritten by QA and by the owner | reported there. Fix there or as `G-10` in #47, not both |

### 4.2 Pull request #35

Trial merge into a throwaway copy of this branch at `bfcf597`. Nothing was merged or pushed.

| Check | Result |
|---|---|
| Against the baseline | merges cleanly |
| Against this branch | one conflict: the version line in `schemas/schema-versions.yaml` |
| With that line settled | validator 0 critical, high or medium; lint clean; 1,321 passed, 1 skipped. `test_integrity_gate.py` not run |
| Files both change | `governance/agent-registry-policy.yaml`, `governance/permission-contract.yaml`, `docs/README.md`, `docs/architecture/system-overview.md`, `tests/fixtures/records.py`: combined without conflict; meaning not reviewed |
| Later work for the hierarchy | it lists outside services for **today's** agents in six `TOOLS.yaml` files. Each new role needs its own entry in C2 ([23](./23-phase-b-migration-and-tests.md) section 7) |

## 5. Change register, remediation of 2026-12-25

| File | Changed | Why |
|---|---|---|
| [28](./28-agent-hierarchy-prd-v2.1-draft.md) (new) | PRD 2.1 draft | stage 8 wording, D3 limits, QA rights, rollback limit, prerequisites, approval set |
| [27](./27-agent-hierarchy-prd-v2.md) | a pointer above the text; the owner's text is untouched | 2.1 is the working draft |
| [decision pack](./decision-pack.md) | 1.4 | same points; combined hash |
| [04](./04-consistency-and-conflict-register.md) | 1.1 | AH-096 to AH-100 |
| [05](./05-agent-and-component-migration-matrix.md), [15](./15-simulation-and-acceptance-plan.md) | 0.8 | rollback limit; release test set |
| [06](./06-integration-roadmap.md) | 0.8 | full prerequisites; live host before go-live |
| [07](./07-owner-decisions-and-open-questions.md) | 1.3 | one register of open decisions; stale marks fixed |
| [09](./09-target-specification.md), [11](./11-workflow-operating-model.md) | 1.1 | D3 limits; evidence, verdict and approval; `P-9`, `G-10` |
| [13](./13-decision-authority-matrix.md), [14](./14-cross-agent-knowledge-protocol.md) | 0.6, 0.7 | D3 marked PROPOSED; QA read column corrected to D15 |
| [16](./16-cross-document-consistency-report.md) | 1.2 | QA report of this work |
| [17](./17-implementation-readiness-assessment.md) | 1.2 | eleven files; new hashes; void-on-change rule |
| [21](./21-phase-b-registry-and-permissions.md), [22](./22-phase-b-workflow-and-qa.md), [23](./23-phase-b-migration-and-tests.md) | 0.4, 0.7, 0.6 | follow 09; refusal tests; #35 result |
| [25](./25-role-access-matrix.md), [26](./26-hierarchy-test-crosswalk.md) | 0.4 | QA write rights; live-host evidence list |
| [QA checklist](./qa-checklist.md) | human form on top | #45 needs results per criterion |
| [00](./00-master-index.md), [delta register](./delta-register.md), this file | index, addendum, 0.5 | kept current |

| Issue | Changed | Why |
|---|---|---|
| #40 to #49 | body rewritten; old text kept in a closed section; one comment each | each held an old scope and a later update that disagreed |
| #69 | one comment | new gap AH-096 |

New issues: none. Closed issues: none. Tasks merged: the same reuse, evidence and QA text in all ten issues is now one short rule in #40; repeated #69 findings are links.

**No hierarchy implementation was done.** No agent, registry, permission, workflow, schema, memory service or Drive record was changed in this work. No branch or pull request was merged.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-25 | source files compared; human QA deferred |
| 0.3 | 2026-12-25 | #69 fixes on this branch; D11 to D14 settled |
| 0.4 | 2026-12-25 | D4, D5, D8, D9, D15 settled; QA read limits built |
| 0.5 | 2026-12-25 | four evidence states, dependency and change registers; per-issue tables merged into one |
