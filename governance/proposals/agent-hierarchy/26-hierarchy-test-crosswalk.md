# 26 — Hierarchy test crosswalk

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.3 |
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
| Verdict cannot be overturned | `test_write_authority.py::test_educational_qa_verdict_cannot_be_overturned` | synthetic | all QA types |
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
| Director limits (13 "No" rows) | P-1, G-9 | tried | #47 |
| Planned roles refused by every service | P-6 | tried | #47 |
| QA independent of the Director | G-8, P-3 | tried | #47 |
| Phase 1 finishes without stage 8 | two pipeline files | file validity tried; full run **not tried** | #47 |
| Stage 5c mandatory, changed files fail | G-4, S-6 | partly tried | #47 |
| UFLI record fields and disposition | S-5, G-3 | **not tried** | #47 |
| Director unavailable, CoS fallback with reason | P-8 | **not tried** | #47 |
| Hierarchy rollback | 05 section 7 | registry loads; with real records **not tried** | #47, #49 |
| Instructions hidden in outside text | AH-065 | partly, `test_governance_security.py::test_security_10_prompt_injection_blocked` | #47 |

## 4. Live host (#43)

**BLOCKED.** No model host was available. Repository loaders and synthetic tests are not proof of behaviour.

| Release effect | Detail |
|---|---|
| May the design be approved? | yes; approval does not claim behaviour |
| May code merge? | yes, with repository evidence, marked "not observed live" |
| May the hierarchy be called operational? | **no** |
| To lift | provide a host and run the six traces in #43, or accept the limit in writing with a review date |

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-25 | tests added under #69 |
| 0.3 | 2026-12-25 | QA read scope tests |
