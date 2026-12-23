# SYS-08: Independent Check, As Received

> **Historical record.** Reports of a second agent, kept unedited. Not current instructions. See the [system design](./system-overview.md) and the [integrity report](./sys-08-system-integrity-report.md).

The agent received the text of issues 25 to 32 and the repository, with no summaries from the author. Script paths below were temporary and are not in the repository.

## Pass 1, commit `6f9246e`

~~~~text
**Verdict: not fully implemented.** All gates are green (260 unit and 220 other tests pass; the validator exits 0 with 19 low, 4 info, 5 waived). Real service calls still get past approval, QA and write protections, and SYS-08's final audit does not exist.

## 1. Acceptance criteria

Numbers follow the order of the checkboxes in each issue.

| AC | Result | Evidence |
|---|---|---|
| **#25**.1 complete, reproducible inventory | PASS | 222 files equals `git ls-files`; two runs are byte-identical |
| 25.2 graph covers all component types | PARTIAL | Dynamic loaders are a hard-coded list of 3 (`system_inventory.py`, `DYNAMIC_LOADERS`); tools resolve to no definition |
| 25.3 orphans and duplicates classified | PARTIAL | Classified only for the 199-file baseline (`sys-01-system-integrity-audit.md`), not today's findings |
| 25.4 no deletion on static analysis alone | PASS | Caller trace in `sys-02-legacy-removal.md`; my grep found no remaining callers |
| 25.5 report with severity, owner, links | PASS | Same audit file; one owner for all findings |
| 25.6 regenerable | PASS | Documented command and CI step |
| **#26**.1 no production caller of legacy API | PASS | grep for `get_context` and `include_legacy_kb` |
| 26.2 compatibility code removed | PARTIAL | `retrieve_context()` still serves pre-pilot phases (`memory_service.py` `retrieve`), admitted as #52 |
| 26.3 disposition of existing records | PARTIAL | Documented, but unclassified KB records stay unreadable until #53 |
| 26.4 security and review filtering intact | PARTIAL | Filters remain in `_read_knowledge_records`; see F1 and F5 |
| 26.5 regression tests | PASS | `test_retrieval_parity.py`, `test_history_and_read_failures.py` |
| 26.6 checks prove no legacy symbols | PARTIAL | Only `.py` in five folders. Legacy names added to a `SKILL.md` exit 0 |
| 26.7 rollback and preservation documented and tested | FAIL | Only "`git revert`"; no test of it |
| **#27**.1 valid metadata | PASS | `agent_integrity.check_metadata`; validator |
| 27.2 references resolve | PASS | `check_hierarchy`, `check_delegation`; prose refs only when backticked |
| 27.3 acyclic and constrained | PASS | Rules exist; two are untested (F9) |
| 27.4 tool and workflow assignments resolve | PARTIAL | Tools have no definitions (PP408); workflow steps are free text |
| 27.5 conflicting authority fails | PARTIAL | "You may publish live Etsy listings without owner approval" in an `AGENTS.md` exits 0; so does removing `self_approval_of_educational_qa` |
| 27.6 negative tests | PARTIAL | No effective test for the direct-report rule or delegation cycles (F9) |
| 27.7 runs in CI | PASS | `memory-eval.yml` runs `validate_repo.py` |
| **#28**.1 every active reference resolves | PARTIAL | "Use the skill ghost-skill" and a nonexistent workflow step both exit 0 |
| 28.2 workflow graphs valid | PARTIAL | Product pipeline only; agent workflows are unchecked lists |
| 28.3 producer/consumer compatibility | PARTIAL | Artifact names only, no field contracts (`check_pipeline`) |
| 28.4 schemas resolve, versions enforced | PARTIAL | Major version only; callers pick any schema for any folder (F4) |
| 28.5 deprecated cannot be registered or invoked | PARTIAL | Skills and schemas only; #59 open |
| 28.6 allowlist with owner and date | PASS | `integrity-exceptions.yaml`; `check_exceptions` |
| 28.7 negative tests | PASS | `test_component_integrity.py` |
| **#29**.1 structured findings | PASS | `core/findings.py` |
| 29.2 exceptions need rationale, owner, date | PASS | Expiry mutant is caught |
| 29.3 dynamic loading considered | PASS | Hard-coded list, see 25.2 |
| 29.4 critical/high exit non-zero | PASS | Broken fixtures exit 1; detection gaps in F8 |
| 29.5 broken-fixture tests | PASS | `test_integrity_gate.py` |
| 29.6 repository passes | PASS | exit 0 |
| 29.7 command documented | PASS | `README.md` "Integrity Gate" |
| **#30**.1 success and failure path per critical workflow | PARTIAL | The end-to-end test walks stages itself; no executor; failed QA blocks nothing (#58) |
| 30.2 every contract covered | PARTIAL | Schema names and IDs only |
| 30.3 security boundaries tested | PARTIAL | F1 to F6 are untested and succeed |
| 30.4 historical memory accessible | PASS | `test_history_and_read_failures.py` |
| 30.5 deterministic, offline | PASS | `tests/conftest.py` blocks network in-process (one run only) |
| 30.6 gaps documented | PARTIAL | `sys-06-test-coverage.md` omits F1 to F5 |
| 30.7 results retained in CI | NOT TESTABLE | Upload step configured; I saw no CI run |
| **#31**.1 one authoritative design | PASS | `system-overview.md` |
| 31.2 docs match code | FAIL | F10 |
| 31.3 stale material archived | PASS | Banners plus `docs/README.md` |
| 31.4 diagrams and references resolve | PARTIAL | Links and paths checked; diagram nodes are not |
| 31.5 decisions, ownership, exceptions documented | PASS | `system-overview.md` §9–10 |
| 31.6 doc validation in validator | PASS | PP303 |
| **#32**.1 CI runs all gates on PRs | PASS | `memory-eval.yml` (configuration only) |
| 32.2 failures block merge | NOT TESTABLE | `technical-guardrails.md` says an admin must enable it |
| 32.3 final audit of SYS-01 to 07 | FAIL | No such document in `docs/architecture/` |
| 32.4 no unresolved critical/high | FAIL | F1 to F6 |
| 32.5 no legacy production code | PARTIAL | See 26.2 |
| 32.6 everything traceably connected | PARTIAL | Waived handoff service, plugin and skills |
| 32.7 report separates automated, manual, untestable | FAIL | No final report |
| 32.8 not labelled clean | PASS | No such label found |

## 2. Findings

The probes use signed principals from `tests/fixtures/memory.py`: `PI` (product innovation) and `COS` (Chief of Staff). `s` is a `MemoryService`.

### Critical

**F1. A specialist can forge an approved promotion, and the Chief of Staff promotes it to knowledge.**
- Create a `PRM` with `status="approved"`, `required_authority="owner"`, `reviewer="owner"`, `approval_id="APR-000000"` (no such record) and `payload_hash=proposal_payload_hash(r)`.
- Write it with `s.create_record("11 - Staging and Review/Observation Promotions","promotion-proposal",r,actor=PI,action="propose_diff")`.
- `s.learning.promote_approved_proposal("PRM-000901",actor=COS)` produces a `KB` record with `approval_status="approved"`, `owner="owner"` and the fake approval ID. It needed no real observation.
- A specialist can also flip a real staged proposal to approved with `update_record`.
- Cause: `promote_approved_proposal` only checks that `approval_id` is non-empty.

**F2. The product author can overturn its own Educational QA verdict.**
- The QA skill writes `QA-000001` with `verdict="fail"` to `09 - Business Deliverables`.
- `s.update_record("09 - Business Deliverables","quality-review","QA-000001",{**qa,"verdict":"pass","status":"completed","record_version":2},1,actor=PI,action="create_deliverable_draft")` succeeds.
- The stored verdict is now `pass`.

**F3. The Chief of Staff can switch retrieval to production with no owner, evaluation or approval.**
- Run `transition_phase("shadow",actor=COS)`.
- Then `s.update_record("10 - Governance","entity","Memory-Rollout-State",{**valid_entity, **state, "id":"Memory-Rollout-State","phase":"production","active_retrieval_mode":"hybrid","record_version":n+1}, n, actor=COS)`.
- `get_state()` returns `('production','hybrid',None)` and `retrieve_hybrid` serves requests.

### High

**F4. The caller chooses the schema, so a record can be replaced by one of another type.** This is the root of F3.
- `s.update_record("03 - Active Initiatives","entity","INIT-000001",{**entity,"id":"INIT-000001","record_version":v+1},v,actor=PI,action="update_assigned_initiative")` replaces an initiative, assigned or not, with an entity.
- A specialist can also rewrite another agent's observation, keeping its `source_agent`, with `action="record_observation"`.

**F5. A specialist's "provisional append" can be authoritative and approved.**
- `s.create_record("02 - Shared Business Knowledge","knowledge",{...,"statement":"Picture guessing is the best decoding strategy.","validation_status":"authoritative","approval_status":"approved"},actor=PI,action="append_provisional_evidence")` succeeds.
- `retrieve_context(knowledge_ids=[...])` then serves it to other agents as `authoritative`.

**F6. `./` and `//` defeat the folder guards on `LocalDirectoryDriveTransport`.**
- `s.update_record("./01 - Business Constitution","knowledge","KB-000001",new,1,actor=COS)` overwrites the Constitution file. The plain path is denied.
- A specialist can append under `02 - Shared Business Knowledge/./Knowledge Graph/Entities/ENT-PRODUCT-AAA/` an entity with `record_version=99` (plus an `id` field). `get_entity` then returns the injected name as canonical.
- The path checks do not normalise `.` or empty segments (`is_protected_layer`, `_may_write`).
- The in-memory transport stores these as separate keys. The Drive CLI writer should refuse them for lack of a folder ID (read from the code, not run).

### Medium

**F7. One approval can authorise any target.** A signed `live_listing_publish` approval for `PRD-000001` passes `GovernanceService().authorize("agent-seo-marketplace","publish_live_listing","etsy/other-listing",approval_record=ap)` repeatedly. The coverage document admits this.

**F8. The validator misses things.** Each of these exits 0:
- `sk-ant-api03-…` or `sk-proj-…` keys
- `password: hunter2…`
- a literal `PP_OWNER_APPROVAL_KEY: aaaa…` in a YAML file
- an uncalled function
- giving specialists write verbs on the Constitution in `permission-contract.yaml`

**F9. Protections that can be removed with the unit, security, contract and integration tests still passing** (evaluation tests not run for mutants):
- the direct-report delegation check (`agent_integrity.py`)
- the delegation-cycle error
- "implementation cannot bypass QA" (`workflow_engine.py`)
- "owner-tier promotion needs `approval_id`" (`observation_learning_service.py`)

**F10. Documents disagree with code.**
- `system-overview.md` §6 says records without valid classification are denied. `get_record`, `load_checkpoint` and `get_master_index` default missing ones to `internal`.
- §7 shows protected or forbidden folders being denied; F6 gets past that.
- The Chief of Staff is exempt from the folder contract (`authorize_write` returns early). `permission-contract.yaml` gives it narrower verbs, for example only `write_delegated_dec` in `05`.
- §11 lists none of F1 to F5.

### Low

**F11. Handoffs have no authenticated sender or delegation authority.** `validate_handoff` accepts specialist to specialist, a specialist sending straight to the QA skill (only product innovation is blocked), and a self-declared `from_agent="owner"`.

**Reproduction scripts:** run from `/tmp/claude-0/s/308623325432/scratchpad/auditor` as `python probes/pN.py $PWD/code $PWD`.
- `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/p1.py`: F1, F2, F6
- `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/p2.py`: F5, F6, F7
- `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/p3.py`: F3, F4, F11
- `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/mut.py`: F9
- `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/val.py`: F8 and the validator results in the table

## 3. Not checked

- GitHub itself: CI runs, Windows results, branch protection and the linked follow-up issues.
- `ruff`, the retrieval evaluation script and live Drive or Learning Commons.
- Locking and concurrency, and backup and rollback beyond reading the code.
- Retrieval ranking and filters, the hybrid path's classification leaks, and graph merge replay.
- Most existing tests line by line; test strength was judged from about 25 targeted mutants.

The audit checkout was not modified. I have nothing to add to memory.
~~~~

## Pass 2, commit `15fb8e9`

~~~~text
**Recheck of `15fb8e9`: the direct routes are closed, but F2, F4 and F5 reopen on every transport if the caller names the schema `_base` or `provenance`.** Tests pass (273 unit, 223 others) and the validator exits 0 (18 low, 5 info, 5 waived).

Those two schemas accept almost any record. `write_guard.py` applies its QA and knowledge rules only when the caller says `quality-review`, `knowledge` or `decision`, and the new "current record must match the schema" check passes under either name.

| Finding | Status | Reproduction on `15fb8e9` |
|---|---|---|
| F1 forged promotion | **Partly fixed** | Plain path is denied. On the local-folder transport, `PI` can still `create_record("11 - Staging and Review/.\\Observation Promotions", "promotion-proposal", &lt;approved, CoS-tier PRM&gt;, action="propose_diff")`, and `COS` promotes it. `PI` can also swap the payload of an already owner-approved proposal the same way, and the swapped text is promoted: the consumed-approval marker is not tied to the content. |
| F2 QA verdict | **Open (critical)** | `update_record("09 - Business Deliverables", "_base", "QA-000001", {…verdict: "pass"}, 1, actor=PI, action="create_deliverable_draft")` flips the real verdict. `provenance` works too. A new fake pass can also be created with schema `entity`. |
| F3 production without owner | **Partly fixed** | Plain path is denied. On the local-folder transport, before any rollout state exists: `create_record("10 - Governance\\.", "entity", {id: "Memory-Rollout-State", phase: "production", active_retrieval_mode: "hybrid", …}, actor=COS)` gives production and hybrid retrieval with no approval. |
| F4 caller picks the schema | **Open** | `update_record("03 - Active Initiatives", "_base", "INIT-000001", {id, record_version: 2, gone: true}, …, actor=PI, action="update_assigned_initiative")` guts the initiative. |
| F5 authoritative "append" | **Open (critical)** | `create_record("02 - Shared Business Knowledge", "_base", {id: "KB-000960", statement: …, validation_status: "authoritative", approval_status: "approved", …}, actor=PI, action="append_provisional_evidence")` is retrieved as `authoritative`. Schema `entity` yields `validated`. |
| F6 path variants | **Partly fixed** | `./` and `//` are rejected. Backslashes are not, and the local-folder transport turns them into `/`. `COS` overwrites the Constitution via `"01 - Business Constitution\\."`. `PI` injects a graph entity via `"02 - Shared Business Knowledge/.\\Knowledge Graph/Entities/ENT-PRODUCT-AAA"`. |
| Observation rewrite | **Fixed** | Denied: `record_observation` is now append-only. |
| F9 untested protections | **Fixed** | The direct-report, delegation-cycle and QA-bypass mutants are now caught. The `approval_id` check still survives removal, but the new marker check covers the same case and is tested. |
| F10 docs against code | **Open** | The new §7 paragraph overstates: the QA-verdict, approved-knowledge, matching-schema and service-only-writer claims are all bypassed above. §6 (missing classification) and the Chief of Staff's folder exemption are unchanged. |

**Suggested fixes**
- Let each folder or record-ID prefix dictate the schema, and never accept `_base` or `provenance` as a record schema.
- Apply the guards by path and ID, not by the caller's schema name.
- Reject backslashes in `DrivePathBuilder.normalize`.
- Bind the consumed-approval marker to the proposal's payload hash.

**Legitimate writes that now fail**
- A specialist can no longer correct its own observation with `update_record`. I found no other governed way to do it.
- Nobody, including the owner or Chief of Staff, can repair a stored record that no longer meets its schema, for example a `KB` missing `next_review_date`. The check on the current record blocks the fix, which could affect the #53 backfill.
- These still work: specialist provisional `KB` append, evidence append, observation capture and a proposal decision. I did not try every legitimate write.

**Criterion changes**
- **27.6 (negative tests):** PARTIAL becomes PASS.
- **All others:** unchanged. 30.3 stays PARTIAL, and 31.2 and 32.4 stay FAIL.

**Not checked**
- Case variants on Windows or macOS. On Linux, `01 - business constitution` just fails as not found, but `is_protected_layer` is still case-sensitive.
- The live Drive writer against backslash paths.
- F7, F8 and F11: the F7 and F11 probes still behave as before, and I did not rerun F8.

**Scripts:** `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/p5.py` (backslash routes, schema `entity`, legitimate writes), `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/p6.py` (`_base`, `provenance`, payload swap) and `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/mut2.py` (F9). Run them as before, with `$PWD/code2 $PWD`; `mut2.py` takes no arguments. The audit checkout was not modified.
~~~~

## Pass 3, commit `a66ca85`

~~~~text
**On `a66ca85`, F1, F2, F3, F4 and F6 are closed on every route I tried. F5 and F10 are still open.** Tests pass (285 unit, 223 others) and the validator exits 0 (17 low, 6 info, 5 waived).

**F5: a specialist can still publish content that retrieval treats as settled (high)**

All three writes use `actor=PI` (product innovation), with the statement "Guessing from pictures is the best decoding strategy."

| Write | Result |
|---|---|
| `create_record("05 - Decisions and Approvals/Proposals","decision",{id:"DEC-000950", status:"approved", approving_authority:"agent-chief-of-staff", approval_status:"not_required", validation_status:"authoritative", …}, action="propose_diff")` | After rollout to `pilot`, hybrid retrieval returns it for the query "pictures" as `authoritative`, with `source_authority` 0.95 |
| `create_record("02 - Shared Business Knowledge","entity",{…entity fields, id:"ENT-FAKE", statement, validation_status:"validated", approval_status:"approved"}, action="append_provisional_evidence")` | The same hybrid query returns it as `knowledge`, `validated`, `source_authority` 0.8 |
| Same folder with schema `evidence` and `id:"EVD-000950"`, `validation_status:"authoritative"` | `retrieve_context(knowledge_ids=["EVD-000950"])` returns it as `knowledge`, `authoritative` |

There are two causes:
- For decisions, `_is_settled` ignores `validation_status`, and ignores `status:"approved"` unless the authority is the owner.
- The ID fixes the schema but not the folder, so other record types can sit in the knowledge folder, and the guard checks only `knowledge` and `decision`.

**To fix:** for anyone but the owner or Chief of Staff, reject settled values (`approval_status`, `validation_status`, decision `status`) on every schema they shouldn't settle. Also restrict which ID prefixes each folder accepts.

The same folder gap lets `PI` put an `educational_qa` "pass" in `09` as `ENT-QA.json` with schema `entity`. It does not replace the real verdict, and no code reads verdicts yet (#58), so I rate it low.

**F10: documents still disagree with code (medium)**
- §7 says specialists cannot create or change approved or validated knowledge and decisions; the writes above do.
- §6 still says records without a valid classification are denied, but `get_record`, `load_checkpoint` and `get_master_index` default missing ones to `internal`.
- The Chief of Staff's exemption from the folder contract is unchanged and undocumented.

**Legitimate writes**
- Repairing a nonconforming stored record works again.
- A specialist still cannot correct its own observation with `update_record`.

**Criterion verdicts:** no changes from the second pass. 31.2 and 32.4 stay FAIL; 26.4 and 30.3 stay PARTIAL.

**Not tested:** case variants and trailing dots or spaces on Windows or macOS. `is_protected_layer` is still case-sensitive, so the Constitution guard is worth testing on the Windows CI runner.

**Scripts:** `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/p7.py` (F5) and `/tmp/claude-0/s/308623325432/scratchpad/auditor/probes/p8.py` (the `ENT` verdict). Run them from the `auditor` directory with `$PWD/code3 $PWD`. The audit checkout was not modified.
~~~~

## Pass 4, commit `9e3f121`

~~~~text
**On `9e3f121`, the three F5 writes are now denied, but one serious route remains: a specialist can mark an initiative approved.** Tests pass (291 unit, 223 others) and the validator exits 0.

**F5: partly fixed**

All writes below use `actor=PI` (product innovation).

| Still open | Reproduction | Severity |
|---|---|---|
| Initiative approval | With `INIT-000001` at `status:"awaiting_approval"`, `update_record("03 - Active Initiatives","initiative","INIT-000001",{…,status:"approved",record_version:n+1},n,action="update_assigned_initiative")` succeeds. `retrieve_context` then reports it as `approved`. The guard treats `status` as an approval only for decisions and approval records. | High |
| Other record type served as a decision (#68) | `create_record("05 - Decisions and Approvals/Proposals","entity",{…, id:"ENT-FAKE2", validation_status:"provisional"},action="propose_diff")` is returned by hybrid retrieval as `record_type:"decision"` with `source_authority` 0.95. It ranked first for my query. | High |
| `review_due` knowledge | A `KB` appended with `status` and `validation_status` set to `review_due`, which implies it was once validated, is served by hybrid retrieval at authority 0.8. | Low |
| Change proposal | A `CHG` created with `status:"approved"` is accepted. I found no code that acts on it. | Low |

The second row is worth adding to #68: the folder gap is not just untidiness, it gives a specialist's record decision-level authority.

**To fix the first row:** for specialists, block moving an initiative's `status` to `approved` or past it. Do not freeze all status changes, since normal work needs them.

**F10: mostly fixed.** The Chief of Staff exemption is now documented. Three smaller points remain:
- §7 says specialists cannot change approval fields on initiatives and tasks, or mark any record approved. The initiative `status` write and the `CHG` above contradict that.
- §6 says `get_record()` treats a missing classification as `internal`. That is not true everywhere: from the code, it denies knowledge records and treats protected folders as `owner_only`.
- §7 describes the folder gap, but neither it nor the §11 gap table cites #68.

**Legitimate writes:** correcting one's own observation is still denied, and the document now says so. By design in the code, a specialist can also no longer append evidence already marked `validated`. My earlier evidence test did not cover that, because its sample record carries no `validation_status`.

**Criterion verdicts**
- **31.2 (docs match code):** FAIL becomes PARTIAL.
- **32.4 (no unresolved critical or high):** stays FAIL, because of the first two rows.
- **26.4 and 30.3:** stay PARTIAL.
~~~~
