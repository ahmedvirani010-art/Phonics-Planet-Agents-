# 26 — Hierarchy test crosswalk

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.9 |
| Revision date | 2026-12-25 |
| Status | Draft. For issues #43, #47 and #49 |
| Sources | `tests/` at `0bd0561`; [23](./23-phase-b-migration-and-tests.md) |
| Depends on | [22](./22-phase-b-workflow-and-qa.md) |
| Unresolved | live model host |

## 1. Levels

| Level | Meaning | State |
|---|---|---|
| Static | definitions and policy checked without running a stage | exists for six agents |
| Synthetic | code run on made-up records | exists for six agents; target rules tried only on an unstored scratch copy |
| Live host | a model host loads an agent and acts | **never observed. BLOCKED** |

## 2. Existing tests per boundary

"Today" is what the test proves for the current six agents. None of them proves anything about the 11-role target.

| Boundary | Existing test | Level | For the target |
|---|---|---|---|
| Unique agent IDs | `test_agent_integrity.py::test_duplicate_id_is_rejected` | static | reuse |
| Valid definitions, reporting, planned roles | `test_agent_integrity.py::test_broken_definition_is_rejected` | static | add Director, QA, planned cases |
| Unknown agent | `test_agent_registry_and_workflows.py::test_unknown_agent_reference_rejected` | static | reuse |
| Workflow cycles and gates | `test_agent_registry_and_workflows.py::test_workflow_rejects_missing_dependencies_and_cycles` | static | two new pipeline files |
| Only the orchestrator delegates | `test_boundary_bypass.py::test_only_the_orchestrator_delegates_or_approves` | synthetic | **changes on purpose:** exactly two delegators |
| Handoff sender and route | `test_agent_registry_and_workflows.py::test_handoff_sender_is_real_and_routed_through_cos` | synthetic | changes: routes through the Director |
| Missing or retired agent | `test_pipeline_end_to_end.py::test_missing_or_retired_agent_cannot_take_a_handoff` | synthetic | add planned roles |
| Failed QA stops work | `test_pipeline_end_to_end.py::test_unusable_qa_stops_the_pipeline` | synthetic | add four QA types |
| Changed target loses its pass | `test_pipeline_end_to_end.py::test_spec_edited_after_qa_stops_the_next_stage` | synthetic | add file manifest and package |
| Verdict cannot be overturned **by another agent** | `test_write_authority.py::test_educational_qa_verdict_cannot_be_overturned` | synthetic | all QA types; does not cover QA or the owner |
| Approval before publishing | `test_pipeline_end_to_end.py::test_missing_or_reused_approval_stops_before_publishing` | synthetic | add specification approval |
| Invalid handoff or payload | `test_pipeline_end_to_end.py::test_invalid_payload_writes_nothing` | synthetic | reuse |
| Outage and resume | `test_pipeline_end_to_end.py::test_outage_then_resume_from_checkpoint` | synthetic | days-long waits |
| Partial execution | `test_pipeline_end_to_end.py::test_failed_verification_leaves_no_partial_record_and_retry_is_single` | synthetic | reuse |
| Timeout | `test_writer_fencing.py::test_timeout_is_reported_as_unknown_outcome` | synthetic | reuse |
| Own working memory only (write) | `test_write_authority.py::test_specialist_cannot_write_another_agents_working_memory` | synthetic | each new role |
| Classification on read | `test_memory_security.py::test_unclassified_legacy_kb_record_fails_closed` | synthetic | each new role |
| Identity cannot be spoofed | `test_retrieval_authorization.py::test_caller_cannot_spoof_owner_via_request_agent_id` | synthetic | reuse |
| Provenance | `test_memory_security.py::test_fabricated_source_and_live_classification_upgrade_on_wiki` | synthetic | reuse |
| Per-folder read denial, QA scope included | `test_read_folder_limits.py`; `test_work_controls_hardening.py::test_read_limits_hold_beside_the_work_controls` | synthetic | reuse; on this branch, not the baseline |
| Approved scope cannot change | `test_work_controls_hardening.py::test_an_approved_initiative_keeps_its_scope_until_work_starts` | synthetic | reuse; this branch |
| Assignee cannot rewrite its task | `test_work_controls_hardening.py::test_an_assignee_cannot_rewrite_its_own_task` | synthetic | reuse; this branch |

## 3. Missing hierarchy tests

| Missing | Design item | Scratch result | Add in |
|---|---|---|---|
| Director limits (13 "No" rows) | P-1, G-9 | 11 tried, 2 **not tried** | #47 |
| Planned roles refused by every service | P-6 | tried | #47 |
| QA independent of the Director | G-8, P-3 | tried | #47 |
| Phase 1 finishes without stage 8 | two pipeline files | file validity tried; full run **not tried** | #47 |
| Stage 5c mandatory, changed files fail | G-4, S-6 | partly tried | #47 |
| UFLI record fields and disposition; the decision found without `decision_ref` | S-5, G-3 | **not tried** | #47 |
| Director unavailable, CoS fallback with reason | P-8 | **not tried** | #47 |
| Migration, rollback, history | 15 section 3.1 | registry loads after rollback; the synthetic set and real records **not tried** | #47, #49 |
| Issued verdict locked for everyone | G-10 | passes on the branch for the roles of today; fails on the baseline; Product Director case waits for #47 | **#69** |
| QA writes evidence and reports in its folder only | P-9 | **not tried** | #48 |
| QA reads its standards without a citation; names from its commission (**D21, not in force yet**) | P-10, SIM-F41k to p | **not tried** | #48 |
| Need-to-know reads for the Director and specialists | P-10 | **not tried**; today every specialist reads every layer but others' working memory | #48 |
| Instructions hidden in outside text | AH-065 | partly, `test_governance_security.py::test_security_10_prompt_injection_blocked` | #47 |

## 4. Live host (#43)

**BLOCKED. Runtime behaviour is UNVERIFIED.** No model host was available. Loaders and synthetic tests are not proof of behaviour.

### 4.1 What can be verified without a host

| Can be verified | Cannot |
|---|---|
| agent files load; reporting lines and planned status | that a host reads and follows them |
| code refuses a forbidden write, read, task or handoff | that a host sends the right signed-in identity |
| the context package built for a role: IDs, versions, filters, exclusions | that the model receives it and uses it |
| gate, hash and approval checks | that a host stops when a gate refuses |

### 4.2 Evidence required from a live host

One record per trace. No customer data, secret or restricted content.

Every trace records:

- synthetic task ID, handoff ID, and the task given, word for word;
- host name and version, model, date and time, commit;
- agent ID the host sent, and the agent files it loaded with their hashes;
- each source used: record ID, version, classification;
- what was filtered or refused, with the reason code;
- tool calls in order, what was saved, and the audit log entries that match;
- expected against observed, and PASS, FAIL or BLOCKED.

| Trace | Must show | Trace in the first #43 list |
|---|---|---|
| L-1 Identity | each active role runs under its own ID; a false ID is refused | - |
| L-2 Context | a specialist gets only its permitted sources; an unclassified record is left out | - |
| L-3 Assignment (D3) | CoS intake reaches the Director; the Director assigns to each of six reports, and is refused for QA and a planned role | 1, 2 |
| L-4 QA | request goes through the CoS; QA reviews an exact version, writes only in its folder, cannot change its verdict; findings reach the author | 3 |
| L-5 Stop | a failed QA and a missing approval both stop the run | - |
| L-6 Failure | a missing source, a cut-off context and a timeout end cleanly, with nothing half-written | - |
| L-7 Phase 1 path | stages 1 to 11 in order, stage 8 inactive, 8b and 8c run | 4 |
| L-8 Analyst | review after launch; the CoS validates; nothing is promoted without it | 6 |
| L-9 Phase 2 | planned roles are activated and work | 5. **Before Phase 2 only**, not needed for Phase 1 |

L-1, L-2, L-5 and L-6 can run on today's six agents. The others need #47 and #48; L-3 also needs D3 in force.

### 4.3 Owner's decision, kept apart from test results

| Item | Entry |
|---|---|
| Decision, 2026-12-25 | live-host test **required before go-live**. Design review and building may go on once their own gates pass |
| Is this a test result? | **No.** Nothing here has been observed |
| Is the limit accepted for go-live? | **No.** Go-live stays blocked until L-1 to L-8 pass |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-25 | tests added under #69 |
| 0.3 | 2026-12-25 | QA read scope tests |
| 0.4 | 2026-12-25 | live-host evidence list; owner decision kept apart; verdict and rollback gaps |
| 0.5 | 2026-12-25 | G-10 owner; L-3 depends on D3 |
| 0.6 | 2026-12-25 | need-to-know reads added as a missing test |
| 0.7 | 2026-12-25 | D21 cases and the corrected G-3 added as missing tests |
| 0.8 | 2026-12-25 | G-10 tested on the branch |
| 0.9 | 2026-12-25 | D3 and D21 approved by the owner, not in force until the signed build is live |
