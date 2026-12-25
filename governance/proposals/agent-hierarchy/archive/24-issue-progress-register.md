# 24 — Issue progress and evidence register (#40–#49)

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.3 |
| Revision date | 2026-12-25 |
| Status | Draft. Author's assessment, not independent QA |
| Sources | exact Git branch refs, commits, CI workflow runs, issues #40, #42, #45, #46 and #69, plus the #69 evidence comment; reconciled 2026-12-25 |
| Depends on | [delta register](./delta-register.md) |
| Unresolved | the owner decision register in [07](./07-owner-decisions-and-open-questions.md) |

Statuses: COMPLETED, PARTIALLY COMPLETED, NOT STARTED, BLOCKED, UNVERIFIED, OWNER DECISION REQUIRED. A closed issue, a document, a merge or a green CI run is not operational acceptance. All ten issues are open. None is COMPLETED. **No hierarchy implementation is present on the assessed working branch or baseline.**

## 1. Branches assessed

| Branch | Commit | State |
|---|---|---|
| `feat/cos-baseline` | `0bd0561a59e27a11f00c0d215df3539a2c4b9c2e` (`0bd0561`) | current default branch and baseline; Integrity Gates workflow succeeded. Does not contain the 11 working-branch-only fixes in section 4.1; seven of 20 mandatory rows are already on this baseline. |
| `claude/youthful-bohr-ewc15h` | `7b646d3262a13bd48e28d929d5e1990115936e15` (`7b646d3`) | verified Git ref at 2026-12-25 08:44 UTC; 39 commits ahead of baseline, 0 behind at that snapshot. Parent `4dc5422721468ee8a7bd3f9087ffd5f45048c4e0` (`4dc5422`) contains G-10 and DEP-13. `7b646d3` is a documentation/governance commit. Integrity Gates workflow succeeded on `7b646d3`. No PR; not merged. The register reconciliation is a subsequent documentation-only commit. |
| `claude/stoic-einstein-7lpakf` | `ec4247a` | merged into the branch above; nothing left to take |
| `claude/sys-69-read-limits` | `12c61d7` | merged into the branch above; nothing left to take |
| `claude/elegant-tesla-a0tgu9` | `d5a0e14` | first discovery documents; kept as history |
| `feat/int-01-integrations` | `c1ca1c4` | pull request #35, open, against the baseline |

## 2. Summary

| Issue | Subject | Status | Next action | By |
|---|---|---|---|---|
| #40 | programme | PARTIALLY COMPLETED | keep this register current | agent |
| #41 | hierarchy delta | PARTIALLY COMPLETED | human QA | reviewer |
| #42 | knowledge corpus | PARTIALLY COMPLETED | run the script that writes the K-F2 levels to Drive; then human QA | owner |
| #43 | runtime evidence | BLOCKED; runtime UNVERIFIED | provide a host before go-live | owner |
| #44 | decision pack | PARTIALLY COMPLETED | human QA of decision pack v1.10 and PRD v2.1.4 draft | reviewer |
| #45 | independent QA | BLOCKED, deferred by the owner | name two human reviewers (D22) | owner |
| #46 | approval | OWNER DECISION REQUIRED; unsigned | D1, then D2 | owner |
| #47 | implement hierarchy | NOT STARTED, gated | none until section 4 is met | owner, reviewer first |
| #48 | memory and context | NOT STARTED, gated | none until section 4 is met | owner, reviewer first |
| #49 | implementation QA | NOT STARTED, gated | none until #47 and #48 | reviewer |

### 2.1 Four different states

"Tested by the author" is not independent.

| Item | On the branch | On the baseline | Independently tested | Works in real use |
|---|---|---|---|---|
| Design documents, PRD v2.1.4 draft | yes | no | **no** | n/a |
| K-F3 per-folder read limits, QA limits included | yes; author tests pass | **no** | **no** | **UNVERIFIED** |
| Approval, task and stale-work checks (#69) | yes; author tests pass | **no** | **no** | **UNVERIFIED** |
| Owner's public key | no | no | - | - |
| K-F1 constitution, K-F2 classification | in Drive, not on GitHub. K-F1: version 2 approved and saved 2026-12-25. K-F2: list and write approved; **not written yet** | n/a | no | K-F1 read back equal; use by an agent **UNVERIFIED** |
| Eleven-role hierarchy | **no code** | no | no | no |
| Lock on issued QA verdicts (`G-10`), clearance check on constitution documents (DEP-13), both under #69 | yes, `4dc5422`; author tests pass | **no** | **no** | **UNVERIFIED** |
| Memory and integrity work of #15–#22 and #25–#32 | yes | yes | see those issues | **UNVERIFIED** |

## 3. Per issue

| Issue | Done, with evidence | Outstanding acceptance | Reuse | Blocker |
|---|---|---|---|---|
| #40 | scope, this register, [00](./00-master-index.md) | every gate from #45 on | #15–#22, #25–#32, #36–#39 | #45 |
| #41 | F1 to F21 in the [delta register](./delta-register.md); [report](./issues-40-42-consolidated-report.md) section 1. Six criteria pass on an AI check only | human verification | [02](./02-existing-system-inventory.md), [03](./03-current-vs-target-comparison.md) | no reviewer |
| #42 | [DISC-02](../../../../docs/architecture/disc-02-knowledge-corpus-inventory.md), 277 items; [25](./25-role-access-matrix.md). Not to be repeated | K-F2 written to Drive; K-F3 on the baseline; human QA | DISC-02 | owner; #69 |
| #43 | tests mapped; evidence list for a live host: [26](./26-hierarchy-test-crosswalk.md) sections 2 to 4 | traces L-1 to L-8 observed | MEM and SYS tests | no host |
| #44 | [decision pack](./decision-pack.md) 1.12; [PRD 2.1.4 draft](./28-agent-hierarchy-prd-v2.1-draft.md); 09 to 15, 21 to 23 | human QA | - | #45 |
| #45 | form with 23 criteria in the [QA checklist](./qa-checklist.md), all BLOCKED. Two AI reviews ([18](./18-review-response-r1.md), [19](./19-review-response-r2.md)) do not count | the whole review | the form | no reviewer |
| #46 | empty form in the pack; hash list in [17](./17-implementation-readiness-assessment.md) | Level 2: signature on the exact hash; D1, D2. D3 and D21 approved 2026-12-25, in force only with the build. The version 0.5 approval was Level 1 only (D17) | the form | #45 |
| #47 | design and a scratch trial only: [21](./21-phase-b-registry-and-permissions.md) to [23](./23-phase-b-migration-and-tests.md) | all code and tests | SYS validators and tests | section 4 |
| #48 | access matrix only: [25](./25-role-access-matrix.md) | all code and tests | MEM services | section 4 |
| #49 | nothing | all | SYS and MEM results | #47, #48 |

The "outside review is done" note of 2026-12-24 was replaced by the owner on 2026-12-25: human QA is pending.

## 4. Dependency register: what blocks implementation

#47 and #48 start only when 1 to 7 are all met. One list, also in [06](./06-integration-roadmap.md) Phase C.

| # | Dependency | State | Who | Tracked in |
|---|---|---|---|---|
| 1 | Level 2: #45 human PASS, D3 answered, #46 signature on the exact hash | D3 answered; the rest not done | owner, reviewer | #45, #46 |
| 2 | every mandatory row of section 4.1 on the baseline, tested there, checked by the reviewer | part done; see 4.1 | agent builds, reviewer checks, owner allows the merge | #69 |
| 3 | owner's public key on the baseline. Without it every approval is refused | missing; owner: later | owner | #69 |
| 4 | constitution (K-F1) and classification (K-F2) reviewed, approved and in place. **D9: no risk acceptance instead** | K-F1 approved and in place 2026-12-25. K-F2 approved, not yet written | owner | #69, #42 |
| 5 | pull request #35 accepted and merged after row 2 (D8, D18) | **BLOCKED**; see 4.2 | reviewer, then owner | #35 |
| 6 | baseline re-verified after 2, 3 and 5 | cannot start | agent, then reviewer | #69 |
| 7 | Level 3: the owner's separate yes | not given | owner | #46 |
| 8 | synthetic migration, rollback and history tests | written, not run. Blocks release | agent | #47, #49 |
| 9 | live-host test | no host. Blocks **go-live**, not building | owner | #43 |
| 10 | UFLI edition and date | missing; the owner has no copy and plans a website connector. Blocks curriculum QA of a product | owner | #46 |

### 4.1 #69, finding by finding

**Classes.** 1 mandatory before the hierarchy build. 2 required, but another programme's work; does not hold up the build. 3 not relevant to the hierarchy. 4 owner decision. 5 unverified.

**Evidence.** B is baseline `0bd0561a59e27a11f00c0d215df3539a2c4b9c2e`. H was verified at `7b646d3262a13bd48e28d929d5e1990115936e15`; its code parent is `4dc5422721468ee8a7bd3f9087ffd5f45048c4e0`. The #69 owner/author update reports 1,364 passed and 1 skipped on the code at `4dc5422` (the skipped test requires the owner's public key). These are synthetic-record, author-run tests, not independent QA or live Drive/runtime evidence. The Integrity Gates workflow succeeded on `7b646d3`; that is CI evidence for that commit, not independent human review. Earlier targeted baseline/branch counts are historical and are not a fresh full-suite comparison. **No human has checked any mandatory row.** "Fixed on H" means code is present and author tests pass; it does not mean baseline acceptance.

| Finding | Control | #47? | #48? | Code today | On the baseline | Evidence | Class and disposition |
|---|---|---|---|---|---|---|---|
| DEP-01, #63 | owner approvals checked with a public key | yes | yes | fixed on H | **no**; B uses one shared secret | `test_owner_signing_page.py`, `test_write_authority.py` (signature tests). **1 skipped:** `test_committed_key_is_usable_when_present` | **1 and 4.** Owner adds the key. The skipped test must then run and pass |
| DEP-02, #58 | owner-level work needs a signed approval | yes | yes | fixed on H | **no** | `test_owner_level_work_cannot_start_without_a_signed_approval`, `test_an_unusable_approval_does_not_start_work` | **1** |
| DEP-03 | stale work is refused | yes | no | fixed on H | part: edited specifications stop a stage on B | `test_qa_stays_valid_after_acceptance_but_not_after_an_edit`, `test_spec_edited_after_qa_stops_the_next_stage` | **1** |
| DEP-04 | approved initiative keeps its scope | yes | no | fixed on H | **no** | `test_an_approved_initiative_keeps_its_scope_until_work_starts`, `test_an_approval_requested_for_an_older_version_cannot_be_signed` | **1** |
| DEP-05 | nobody rewrites their own task brief | yes | no | fixed on H | **no** | `test_an_assignee_cannot_rewrite_its_own_task` | **1** |
| DEP-06 | a finished task names work from its own initiative | yes | no | fixed on H | **no** | `test_a_task_names_work_from_its_own_initiative` | **1** |
| DEP-07, K-F3 | folder limits on direct memory reads | no | yes | fixed on H | **no** | `test_read_folder_limits.py` | **1** |
| DEP-08, K-F3 | folder limits on search and context packages | no | yes | fixed on H | **no** | same file: `test_ranked_search_gives_qa_no_more_than_a_direct_read`, `test_the_context_package_for_qa_holds_only_readable_records` | **1** |
| DEP-09, D15 | QA reads only what the owner chose | yes | yes | fixed on H | **no** | same file: `test_qa_opens_only_the_layers_the_owner_chose` | **1.** #47 moves the right to the new QA identity |
| DEP-10, K-F1 | constitution text exists | yes | yes | version 2 approved and saved in Drive 2026-12-25 (`KB-000001`) | n/a; in Drive | [DISC-02](../../../../docs/architecture/disc-02-knowledge-corpus-inventory.md) | **1 and 4** (D9) |
| DEP-11, K-F2, #53 | business records have a classification | yes | yes | list approved by the owner 2026-12-25: 32 internal, 3 restricted; write approved, the owner runs it | **no**; not written | DISC-02 | **1 and 4** (D9). Write the levels **before** DEP-12 goes live: it locks seven of these records |
| DEP-12, `G-10` | issued QA verdict locked | yes | yes | fixed at `4dc5422` | **no** | SIM-F39 a to c and e to h in `test_both_clients.py`; the earlier probes are now refused | **1.** Owner approved 2026-12-25. Built here in #69 only: [23](./23-phase-b-migration-and-tests.md) section 4.2 |
| DEP-13 | constitution documents checked against clearance in a context package | no | yes | fixed at `4dc5422` | **no** | `test_the_context_package_withholds_an_uncleared_constitution_document` | **1** |
| DEP-14, #64 | approval names its target and works once | yes | no | fixed | yes | `test_owner_approval_is_not_checked_without_a_target`, `test_owner_approval_works_once` | **1.** Reviewer check only |
| DEP-15, #65 | handoff has a real sender and a legal route | yes | no | fixed | yes | `test_handoff_sender_is_real_and_routed_through_cos` | **1.** Reviewer check only |
| DEP-16, #67 | Chief of Staff keeps to its folders | yes | yes | fixed | yes | `test_no_action_name_opens_a_forbidden_folder` | **1.** Reviewer check only |
| DEP-17, #68 | each folder takes only its record types | yes | yes | fixed | yes | `test_folder_refuses_record_types_that_do_not_belong` | **1.** Reviewer check only. How a specialist corrects its own observation: class 3 |
| DEP-18, #58 | pipeline gates read real QA and approvals | yes | no | fixed in the runner | yes | `test_pipeline_end_to_end.py` | **1.** Reviewer check only |
| DEP-19, #59 | planned agents take no work | yes | yes | fixed in the registry | yes | `non_delegable_statuses` in the registry policy; `test_missing_or_retired_agent_cannot_take_a_handoff` | **1.** Refusing their writes is `P-6` in #47. Status for workflows, tools and plugins: class 3 |
| DEP-20, #54 | a read without a caller is refused | no | yes | fixed | yes | `test_strict_auth_rejects_omitted_caller_even_for_internal_records` | **1.** Reviewer check only |
| DEP-21 | no write without its lock token | no | no | fixed | yes | `test_no_unfenced_retry.py` | **2** |
| DEP-22, #66 | validator finds secrets and wider rights | no | no | fixed for the reported cases | yes | `test_authority_integrity.py` | **2.** Does not find contradictions in prose |
| DEP-23, #62 | controls once only on `main` | - | - | `main` (`2554b4d`) is fully contained in the baseline's history | - | git history; each control was **not** compared one by one | **5.** Settle it in the re-verification, row 6 above |
| DEP-24, #52 | old retrieval path | no | no | still there | - | `retrieve_context` in `memory_service.py` | **3** |
| DEP-25, #70 review, medium 3 | one Drive client does not refresh the other's cache | no | no | open, by reading | - | no such call in `drive_memory.py` | **2.** Before live Drive writes |
| DEP-26, #70 review, medium 4 | two Drive clients call the tool differently | no | no | open, by reading | - | `drive_memory.py`, `transport.py` | **2 and 5.** Never tried live |
| DEP-27, #70 review, medium 6 | single use of an approval across machines | no | no | local lock only | - | review text; not probed | **2 and 5.** Before live use on more than one machine |
| DEP-28, #70 review, low 8 | approval conditions are taken on the caller's word | no | no | open, by reading | - | `enforcer.py`, `satisfied_conditions` | **2.** Owner approvals only; not changed by the hierarchy |
| DEP-29 | failed checks stop a merge | no | no | baseline branch is **not** protected | - | GitHub, 2026-12-25 | **4.** Recommended before the first merge |

**A class 1 row closes when** the control is on the baseline, its tests pass there, the human reviewer has checked it, and any skipped or missing test has a written answer.

**Count, code at `7b646d3`, owner texts as of version 1.1:** 20 mandatory rows. 7 are on baseline; 11 are fixed on H only (DEP-03 is partly on baseline); 2 remain open: K-F1 is approved and in Drive since, waiting only for the reviewer's check; K-F2's list and write are approved (32 internal, 3 restricted), not yet written. The owner's public key is still absent. None of the 20 has an independent human check.

### 4.2 Pull request #35, reconciliation register

Read in full on 2026-12-25: `c1ca1c4`, 5 commits, 40 files, base `feat/cos-baseline`. **No review, review comment or discussion exists on GitHub.** Nothing was merged.

| Field | Content |
|---|---|
| PR scope | one governed tool layer for Etsy (read only), browser research, Canva and ProfitTree: registry, adapters, audit file, two schemas, settings, `TOOLS.yaml` for all six agents, permission contract and registry policy |
| Dependency | the baseline `0bd0561`, which it contains. By order (D8): after the mandatory #69 rows. No other open pull request |
| Conflict | against the baseline: none. Against this branch: one line, `registry_version` in `schemas/schema-versions.yaml`. **Not resolved.** It was settled in a throwaway copy only. Whoever merges second picks the next version. The shared permission files merge without a text conflict; their **meaning has not been reviewed** |
| Unit tests | GitHub CI green at `c1ca1c4`, Linux and Windows, 2026-12-23. The description still says 139 tests; that count is from before the last commit |
| Integration tests | repository level only: its three test files, 27 passed, rerun at `c1ca1c4` on 2026-12-25. With this branch: 1,321 passed, 1 skipped, at `bfcf597`, throwaway copy; `test_integrity_gate.py` not run. **All against stand-ins** |
| Security review | self-reported only, six findings: 1 to 3 pass on stand-ins; 4 and 5 partial; 6 pass locally, partial against a full rewrite of the file. No independent review |
| Permission changes | five specialists gain outside-service rights; two may ask for Canva designs with owner approval. Its last commit says this needs owner approval. **None on record** |
| Live credentials | unavailable |
| Runtime integration | **BLOCKED**: nothing in the repository starts `bootstrap_integrations`; only tests call it |
| Audit storage | local file: tested. Durable and tamper-proof storage: **BLOCKED**, none chosen |
| Outstanding work | human review; owner yes on permissions; version line; a full rerun after the #69 merge; then, separately, the live items below. Its setup guide calls the Etsy shared secret optional, while its report says a missing one is refused: to be settled in the review |
| Acceptance owner | the code reviewer (D22), not named. Then the owner allows the merge |
| Final disposition | **BLOCKED** |

| Service | Repository tests | Real connection |
|---|---|---|
| Etsy | pass, stand-in | BLOCKED: no account keys; no safe store for renewed tokens |
| Browser | pass, stand-in | BLOCKED: no browser attached; the address guard is not wired to a real one |
| Canva | pass, stand-in | BLOCKED: no connector |
| ProfitTree | pass, stand-in | BLOCKED: no connector |
| Audit storage | pass, local file | BLOCKED: no outside store |

**Effect on #47 and #48 (D18).** They need the code and permission changes accepted and merged. They do **not** need live services, which stay off. The rights name today's agents, so C2 must map each to a new role ([23](./23-phase-b-migration-and-tests.md) section 7). Canva design rights go to no new role until the owner decides.

## 5. Change register

### 5.000000 Agent cards in the pack, 2026-12-25

| File | Version | Why |
|---|---|---|
| Decision pack | 1.11, 1.12 | 1.11 held three wrong statements, withdrawn in 1.12: [16](./16-cross-document-consistency-report.md) section 7.8. 1.12 has one plain line per agent |
| 07 | 1.10, 1.11 | D23: added wrongly as a change, then corrected |
| 00, 16, this file | 1.10, 1.9, 1.3 | index, report |
| The eleven files under review, code, issues, Drive | nothing | review package 4 stays valid |

### 5.00000 Review package 4, 2026-12-25

With the owner's yes, the files under review now carry the owner's decisions. Results: [16](./16-cross-document-consistency-report.md) section 7.7. No right, limit or gate changed. **Package 3 (`6ba06f04...`) is void. #45 stays BLOCKED.**

| File | Version | Why |
|---|---|---|
| 05, 06, 09, 11, 12, 13, 14, 15, 25, 28 | 1.3, 0.12, 1.5, 1.4, 0.7, 0.9, 0.10, 0.12, 0.7, 2.1.4 | D3 and D21: approved, not in force yet; state of K-F1, K-F2, `G-10`, DEP-13; D22 |
| 10 | 0.9 | unchanged |
| 21, 23, 26, QA checklist | 0.9, 1.2, 0.9, - | same marks; HR-05, HR-08 |
| 00, 07, 16, 17, this file, decision pack | 1.9, 1.9, 1.8, 1.7, 1.2, 1.10 | new hashes, index, report |
| #44 to #48 | body; one comment on #45 and #46 | same |

### 5.0000 Owner decisions, after the snapshot below, 2026-12-25

| Item | What | Why |
|---|---|---|
| 07, decision pack, this file, 00, 16, 23 | 1.8, 1.9, 1.1, 1.8, 1.7, 1.1 | D3, D21, K-F1 approved; D22; D6, D7 |
| Drive, layer `01` | two new files: the constitution record and a readable copy | separate owner approval; no existing file changed |
| The eleven files under review, all code | nothing | review package version 3 stays valid |
| #42, #45, #46, #69 | one comment each | same |

### 5.000 Reconciliation to verified branch snapshot `7b646d3`, 2026-12-25

The branch ref was read directly. At the source snapshot, `claude/youthful-bohr-ewc15h` pointed to `7b646d3262a13bd48e28d929d5e1990115936e15`; parent `4dc5422` contains the latest code fixes. `feat/cos-baseline` pointed to `0bd0561a59e27a11f00c0d215df3539a2c4b9c2e`. Compare: 39 ahead, 0 behind. `7b646d3` changed governance documents only; it did not merge the code fixes into baseline. Integrity Gates succeeded on `7b646d3` and `0bd0561`.

**This was the position before the owner's decisions in 5.0000. Those replace the K-F1, K-F2, D3 and D21 rows.**

| Reconciled item | Position at `7b646d3` |
|---|---|
| G-10 / DEP-12 | built on H at `4dc5422`; owner approved the rule on 2026-12-25, including loss of the owner's ability to edit an issued verdict; not on B; author tests only; no human check |
| DEP-13 | built on H at `4dc5422`; not on B; author tests only; no human check |
| K-F2 | owner-approved list: 32 internal, 3 restricted; not written to Drive |
| K-F1 | version 2 draft; six conflicts settled; final owner approval and Drive write remain outstanding |
| D3 / D21 | D3 remains proposed/unapproved; D21 remains proposed/unapproved; D15 remains in force |
| #45 / #46 | human QA blocked; Level 2 signature absent; Level 3 implementation authorisation absent |
| #35 | open; human review and owner permission approval outstanding; no merge |

At that snapshot the eleven-file approval package hash in #45/#46 was `6ba06f0483632f297a7d1b31eb08d0d661a94d8c94783ce5514592b083470de3`. `24-issue-progress-register.md` is not one of the eleven hash-listed files; this register reconciliation does not change that approval hash. The register update itself is a subsequent documentation-only commit and does not change the reviewed design package. This is not approval or implementation.

### 5.001 The last two code fixes and the owner's answers, 2026-12-25

| Item | What | Why |
|---|---|---|
| Code, `4dc5422` | write policy, Drive client, `quality-review` schema 1.3.0, QA skill text, tests | DEP-12 (`G-10`), DEP-13. Today's system, under #69. Not hierarchy code |
| 07 | 1.7 | answers on the constitution, the record list and `G-10` |
| 00, 16, 17, 21, 22, 23, 26, decision pack, this file | 1.7, 1.6, 1.6, 0.8, 1.0, 1.0, 0.8, 1.8, 0.9 | state of `G-10` and DEP-13 |
| The eleven files under review | nothing | review package version 3 stays valid |
| #40, #42, #45, #46, #69 | status reconciled to the exact branch refs and register v1.0 | same |

#35 changes `registry_version` in the same schema list, now 1.9.0 here. Whoever merges second picks the next number.

### 5.00 Five defects from the pre-review of `f8334c1`, 2026-12-25

Details and results: [16](./16-cross-document-consistency-report.md) section 7.5. It is not a human review. **#45 stays BLOCKED.** The review packages for hashes `182463ef...` and `5f78f665...` are void.

| File | Version | Why |
|---|---|---|
| [25](./25-role-access-matrix.md), [14](./14-cross-agent-knowledge-protocol.md), [21](./21-phase-b-registry-and-permissions.md) | 0.6, 0.9, 0.7 | QA standards (D21, PROPOSED); the three access tables made equal; D9 |
| [09](./09-target-specification.md), [11](./11-workflow-operating-model.md), [22](./22-phase-b-workflow-and-qa.md) | 1.4, 1.3, 0.9 | deviation decision and the verdict lock; D3 marks |
| [06](./06-integration-roadmap.md), [12](./12-agent-performance-framework.md), [13](./13-decision-authority-matrix.md) | 0.11, 0.6, 0.8 | D3 marks; PRD state |
| [15](./15-simulation-and-acceptance-plan.md), [23](./23-phase-b-migration-and-tests.md), [26](./26-hierarchy-test-crosswalk.md) | 0.11, 0.9, 0.7 | SIM-F35 corrected; SIM-F41k to p. Not run |
| [28](./28-agent-hierarchy-prd-v2.1-draft.md) | 2.1.3 | who sets access rights, on its change list |
| [05](./05-agent-and-component-migration-matrix.md), [10](./10-package-corrections.md) | 1.2, 0.9 | header only |
| [03](./03-current-vs-target-comparison.md), [04](./04-consistency-and-conflict-register.md), [07](./07-owner-decisions-and-open-questions.md), [08](./08-source-and-evidence-index.md), [decision pack](./decision-pack.md) | 0.6, 1.4, 1.6, 1.1, 1.7 | PRD state; AH-110 to AH-114; D21 |
| [QA checklist](./qa-checklist.md), [16](./16-cross-document-consistency-report.md), [17](./17-implementation-readiness-assessment.md), [00](./00-master-index.md), this file | -, 1.5, 1.5, 1.6, 0.8 | PRD version; report; new hashes; index |

Issues #40, #42, #45, #46 and #69: current-status comments reconciled to the verified branch snapshot and register v1.0. No issue closed.

### 5.0 Check of the human review register, 2026-12-25

The owner supplied an AI-assisted register for HR-01 to HR-20 and asked for a check. It is not a human review. **#45 stays BLOCKED.** The review package for hash `182463ef...` is void.

| File | Version | Why |
|---|---|---|
| [25](./25-role-access-matrix.md), [14](./14-cross-agent-knowledge-protocol.md), [21](./21-phase-b-registry-and-permissions.md) | 0.5, 0.8, 0.6 | HR-15 was right: reading was too wide. Need-to-know (D20) |
| [09](./09-target-specification.md), [10](./10-package-corrections.md) | 1.3, 0.8 | P-10; read lists in the package (PC-25) |
| [05](./05-agent-and-component-migration-matrix.md), [03](./03-current-vs-target-comparison.md) | 1.1, 0.5 | HR-10: full duty split and the end of every old workflow ID, inside the approval set |
| [15](./15-simulation-and-acceptance-plan.md), [23](./23-phase-b-migration-and-tests.md), [26](./26-hierarchy-test-crosswalk.md), [06](./06-integration-roadmap.md) | 0.10, 0.8, 0.6, 0.10 | SIM-F41a to j, not run |
| [28](./28-agent-hierarchy-prd-v2.1-draft.md) | 2.1.2 | one line on reading rights, on its change list |
| [04](./04-consistency-and-conflict-register.md), [07](./07-owner-decisions-and-open-questions.md), [decision pack](./decision-pack.md) | 1.3, 1.5, 1.6 | AH-107 to AH-109; D20 |
| [QA checklist](./qa-checklist.md) | - | HR-05 names the right PRD version; two "look at" entries. No pass condition loosened |
| [16](./16-cross-document-consistency-report.md), [17](./17-implementation-readiness-assessment.md), [00](./00-master-index.md), this file | 1.4, 1.4, 1.5, 0.7 | report, new hashes, index |

Issues #45, #46 and #48: body and one comment each. No issue closed.

### 5.1 Six-finding remediation, 2026-12-25

| File | Version | Why |
|---|---|---|
| [09](./09-target-specification.md), [11](./11-workflow-operating-model.md) | 1.2 | D3 gives no permission yet; `G-10` built under #69 |
| [05](./05-agent-and-component-migration-matrix.md), [13](./13-decision-authority-matrix.md) | 0.9, 0.7 | D3 condition |
| [28](./28-agent-hierarchy-prd-v2.1-draft.md) | 2.1.1 | D3 condition; no risk route round D9; exact prerequisites; three levels |
| [06](./06-integration-roadmap.md) | 0.9 | levels; exact #69 rows; #35 bar |
| [15](./15-simulation-and-acceptance-plan.md), [23](./23-phase-b-migration-and-tests.md) | 0.9, 0.7 | verdict-lock rules and tests |
| [21](./21-phase-b-registry-and-permissions.md), [22](./22-phase-b-workflow-and-qa.md), [26](./26-hierarchy-test-crosswalk.md) | 0.5, 0.8, 0.5 | same points |
| [17](./17-implementation-readiness-assessment.md) | 1.3 | three approval levels; new hashes |
| [07](./07-owner-decisions-and-open-questions.md), [decision pack](./decision-pack.md) | 1.4, 1.5 | D17 to D19; version 0.5 at Level 1 |
| [04](./04-consistency-and-conflict-register.md) | 1.2 | AH-101 to AH-106 |
| [16](./16-cross-document-consistency-report.md) | 1.3 | six-finding, consistency and QA reports |
| [QA checklist](./qa-checklist.md) | - | HR-21 to HR-23 |
| [00](./00-master-index.md), this file | 1.4, 0.6 | index; #69 matrix; #35 register |

| Issue | Changed | Why |
|---|---|---|
| #40, #42, #44 to #49 | body and one comment | the six findings |
| #69 | one pointer line in the body, one comment | finding table; it owns `G-10` |
| #41, #43, #35 | nothing | no mismatch found |

New issues: none. Closed issues: none.

### 5.2 Earlier remediation, 2026-12-25

All in commit `286d356`: PRD 2.1 draft, one stage 8 wording, QA rights, eleven-file hash list, issue bodies #40 to #49. Details are in the version history of each file.

**No hierarchy implementation was done.** No agent, registry, permission, workflow, schema, memory service or Drive record was changed in this work. No branch or pull request was merged.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-25 | source files compared; human QA deferred |
| 0.3 | 2026-12-25 | #69 fixes on this branch; D11 to D14 settled |
| 0.4 | 2026-12-25 | D4, D5, D8, D9, D15 settled; QA read limits built |
| 0.5 | 2026-12-25 | four evidence states, dependency and change registers; per-issue tables merged into one |
| 0.6 | 2026-12-25 | #69 finding by finding; #35 register; D17 to D19; one prerequisite list |
| 0.7 | 2026-12-25 | need-to-know reads; the first review package is void |
| 0.8 | 2026-12-25 | five defects of the pre-review; second review package void |
| 0.9 | 2026-12-25 | DEP-12 and DEP-13 fixed on the branch; K-F2 list approved |
| 1.0 | 2026-12-25 | reconciled to the exact branch refs at `7b646d3` |
| 1.1 | 2026-12-25 | merged with 1.0; D3, D21, K-F1 approved; K-F1 in Drive; two reviewers (D22) |
| 1.2 | 2026-12-25 | review package 4; package 3 void |
| 1.3 | 2026-12-25 | agent cards in the pack; pack 1.11 corrected |
