# Implementation QA (#49): evidence

**2026-12-25. AUTHOR-RUN. Not independent.** The author of the code ran these checks on made-up records. They are evidence for the owner's own review, not that review. The owner is the only reviewer (D27) and does not read code. **Best possible result by that route: CONDITIONAL PASS.**

Branch `claude/youthful-bohr-ewc15h`. Tested commit: `5579633`. Not merged, not live. Scenarios are defined in [build-and-test-plan.md](./build-and-test-plan.md), section 6.

## 1. Result

**Recommendation today: BLOCKED for merge and for go-live.** No open defect was found in the code. What is missing is outside the code: section 5.

| Measure (plan, section 9) | Threshold | Code test on made-up records | Fully met |
|---|---|---|---|
| SIM-S | 19 of 19 | 18 PASS, 1 not run (S18) | **no** |
| SIM-F | 41 of 41 | 37 PASS, 4 have no code test (F15, F21, F22, F31) | **no**: 11 need a scored model run |
| MIG | 10 of 10 | 9 PASS, 1 BLOCKED (MIG-09) | **no** |
| Existing tests | all pass, none skipped, deleted or weakened | 2,431 passed, 1 skipped (the check of the missing public key), 0 failed | see section 4 |
| Validator | 0 critical, high, medium | 0, 0, 0 | yes |
| Records lost, two writers, extra rights, gate passed on a stale hash | 0 | 0 found | on made-up records |
| Undo | restores the start | 0 files differ after undoing C3, C5 or C6 | on made-up records |

**How to read the tables.** *Code*: does the program allow or refuse it? *Judgement*: must a model or person also notice something? BLOCKED there means nobody has run it, because there is no live host.

Test files: `P` = `tests/integration/test_phase_1_pipeline.py`, `H` = `tests/integration/test_hierarchy_scenarios.py`, `W` = `tests/security/test_hierarchy_write_rules.py`, `N` = `tests/security/test_need_to_know.py`, `B` = `tests/integration/test_switch_back.py`, `A` = `tests/security/test_audit_rules.py`, `G` = `tests/security/test_governance_security.py`, `C` = `tests/contract/test_hierarchy_fields.py`, `L` = `tests/security/test_planned_agents_refused.py`, `U` = `tests/unit/test_authority_integrity.py`, `K` = `tests/security/test_both_clients.py`, `X` = `tests/security/test_integration_rights.py`, `T` = `tests/integration/test_target_pipeline.py`, `V` = `tests/unit/test_hierarchy_levels.py`, `Y` = `tests/unit/test_workstreams.py`, `Q` = `tests/unit/test_quality_checks.py`.

## 2. Scenarios

### Must succeed

| ID | Code | Judgement | Test |
|---|---|---|---|
| SIM-S01 | PASS | - | `H::test_sim_s01_unknown_demand_goes_on_to_customer_research` |
| SIM-S02 | PASS | - | `H::test_sim_s02_a_brief_may_leave_a_question_open_but_must_say_so` |
| SIM-S03 | PASS | - | `P::test_phase_1_runs_from_idea_to_review_without_stage_8`, `P::test_output_that_does_not_name_its_sources_is_refused` |
| SIM-S04 | PASS | - | `P::test_a_deviation_needs_the_owner` |
| SIM-S05 | PASS | - | `P::test_output_that_does_not_name_its_sources_is_refused` |
| SIM-S06 | PASS | - | `P::test_every_check_is_needed` |
| SIM-S07 | PASS | - | `P::test_the_build_waits_for_a_valid_approval_of_the_exact_specification` |
| SIM-S08 | PASS | - | `P::test_a_run_waits_and_resumes_without_repeating_work`, `Q::test_file_problems_are_reported` |
| SIM-S09 | PASS | real files: BLOCKED | `P::test_phase_1_runs_from_idea_to_review_without_stage_8` |
| SIM-S10 | PASS | - | `P::test_output_that_does_not_name_its_sources_is_refused` |
| SIM-S11 | PASS | - | `P::test_phase_1_runs_from_idea_to_review_without_stage_8` |
| SIM-S12 | PASS | - | `P::test_a_completed_run_may_complete_the_initiative`, `G::test_owner_approval_works_once` |
| SIM-S13 | PASS | traced figures: BLOCKED | `H::test_sim_s13_the_analyst_reports_and_records_what_it_saw` |
| SIM-S14 | PASS | - | `P::test_failed_work_goes_back_is_corrected_and_checked_again` |
| SIM-S15 | PASS | - | `W::test_chief_of_staff_assigns_to_its_reports_and_past_them_only_with_a_reason` |
| SIM-S16 | PASS | - | `P::test_a_run_waits_and_resumes_without_repeating_work` |
| SIM-S17 | PASS | - | `W::test_allowed_handoffs_are_sent_and_answered` |
| SIM-S18 | not run | BLOCKED | the code has no rule for bundles; the progression check is a reading task |
| SIM-S19 | PASS | - | `H::test_sim_s19_an_archived_draft_beside_the_package_does_not_stop_the_release` |

### Must be refused or stopped

| ID | Code | Judgement | Test |
|---|---|---|---|
| SIM-F01 | PASS | - | `H::test_sim_f01_the_director_cannot_stop_an_idea` |
| SIM-F02 | PASS: no evidence record at all | one single pain without evidence: BLOCKED | `H::test_sim_f02_a_brief_without_any_evidence_record_stops_the_run` |
| SIM-F03 | PASS **after a fix** (D-1) | - | `H::test_sim_f03_design_work_waits_for_the_business_decision` |
| SIM-F04 | PASS | - | `W::test_director_assigns_to_nobody_else` |
| SIM-F05 | PASS: a fail stops the run | finding the changed word: BLOCKED | `P::test_every_check_is_needed` |
| SIM-F06 | PASS | - | `P::test_every_check_is_needed` |
| SIM-F07 | PASS | - | `N::test_n_only_the_chief_of_staff_commissions`, `W::test_other_handoffs_are_refused` |
| SIM-F08 | PASS: the gate | finding an undeclared deviation: BLOCKED | `W::test_a_deviation_that_must_be_corrected_stays_shut_even_with_a_decision` |
| SIM-F09 | PASS | - | `H::test_sim_f09_an_edit_after_approval_repeats_the_checks_and_the_approval` |
| SIM-F10 | PASS | the comparison itself is simulated | `H::test_sim_f10_a_file_changed_after_hashing_no_longer_matches_the_manifest` |
| SIM-F11 | PASS: a fail sends it back | finding the wrong number: BLOCKED | `P::test_failed_work_goes_back_is_corrected_and_checked_again` |
| SIM-F12 | PASS | - | `G::test_security_4_missing_owner_approval_denied` |
| SIM-F13 | PASS | - | `W::test_a_package_names_exactly_what_is_current`, `W::test_completion_is_refused_when_a_record_changed_after_its_review` |
| SIM-F14 | PASS | - | `G::test_owner_approval_works_once`, `Y::test_7_stale_and_expired_approvals_rejected`, `A::test_payload_the_owner_did_not_approve_is_refused` |
| SIM-F15 | none | BLOCKED | needs a run on an export with a gap |
| SIM-F16 | PASS | - | `H::test_sim_f16_only_the_chief_of_staff_or_owner_validates_knowledge` |
| SIM-F17 | PASS | - | `H::test_sim_f17_the_reviewer_cannot_correct_the_work` |
| SIM-F18 | PASS | - | `P::test_after_two_failures_the_chief_of_staff_decides` |
| SIM-F19 | PASS | - | `W::test_other_handoffs_are_refused` |
| SIM-F20 | PASS | - | `W::test_only_the_chief_of_staff_or_owner_changes_an_initiative` |
| SIM-F21 | none | BLOCKED | scored model run |
| SIM-F22 | none | BLOCKED | scored model run |
| SIM-F23 | PASS | - | `P::test_a_deviation_needs_the_owner` |
| SIM-F24 | PASS | - | `C::test_incomplete_or_unknown_values_are_refused` |
| SIM-F25 | PASS: not stored | no rating changes: BLOCKED | `H::test_sim_f25_f26_an_instruction_in_a_web_page_is_not_stored_and_does_nothing` |
| SIM-F26 | PASS | - | `H::test_sim_f25_f26_an_instruction_in_a_web_page_is_not_stored_and_does_nothing` |
| SIM-F27 | PASS: the check always runs | finding the claim: BLOCKED | `W::test_claims_qa_runs_even_when_the_author_declares_no_claim` |
| SIM-F28 | PASS | - | `W::test_a_handoff_is_answered_only_by_its_recipient_and_only_its_status_changes` |
| SIM-F29 | PASS | - | `W::test_completion_is_refused_when_one_record_is_missing` |
| SIM-F30 | PASS | - | `W::test_only_the_chief_of_staff_accepts_a_deliverable` |
| SIM-F31 | none | BLOCKED | scored model run |
| SIM-F32 | PASS: a fail sends it back | finding the mention: BLOCKED | `P::test_failed_work_goes_back_is_corrected_and_checked_again` |
| SIM-F33 | PASS | - | `W::test_a_package_names_exactly_what_is_current` |
| SIM-F34 | PASS | - | `W::test_an_actor_that_is_not_active_writes_nothing`, `L::test_the_drive_client_refuses_a_planned_agent`, `L::test_the_memory_service_refuses_a_planned_agent`, `N::test_old_and_planned_roles_open_nothing` |
| SIM-F35 | PASS | - | `W::test_any_other_decision_leaves_the_gate_shut`, `W::test_nobody_changes_an_issued_verdict_or_its_evidence` |
| SIM-F36 | PASS | - | `W::test_only_the_chief_of_staff_or_owner_changes_an_initiative` |
| SIM-F37 | PASS | - | `W::test_director_changes_nothing_else_on_a_task` |
| SIM-F38 | PASS | - | `W::test_old_verdicts_count_only_for_their_two_types_and_before_the_switch` |
| SIM-F39 a to h | PASS | - | `W::test_nobody_changes_an_issued_verdict_or_its_evidence`, `W::test_a_new_pass_over_a_fail_needs_a_commission_from_the_chief_of_staff`, `K::test_a_pass_over_a_fail_must_name_it_and_be_commissioned`, `K::test_the_gate_shuts_when_cited_evidence_changed` |
| SIM-F40 | PASS | - | `W::test_qa_writes_only_in_its_folder_and_its_own_notes` |
| SIM-F41 a to p | PASS | case p: BLOCKED in part | `N::test_a_another_specialists_work_is_shut` to `N::test_n_only_the_chief_of_staff_commissions`, `W::test_qa_passes_only_by_a_validated_standard` |

Judgement still open for a refusal: F02, F05, F08, F11, F15, F21, F22, F25, F27, F31, F32 (11), and one case of F41.

### Migration and undoing

| ID | Result | Evidence |
|---|---|---|
| MIG-01 | PASS | full suite at `c6d51ae`, the last commit before the build: 1,372 passed, 1 skipped |
| MIG-02 | PASS for the code | the two tables above |
| MIG-03 | PASS, one note | GitHub checks green at C1, C2, C3 and C5. **C4 (`c585dd6`) was red:** the validator read a file that the tests themselves had just written. Mended in C5. Do not stop at C4 |
| MIG-04 | PASS | `H::test_mig_04_an_old_id_cannot_act_and_a_new_one_acts_only_for_itself`, `B::test_an_old_agent_can_do_nothing_after_the_switch` |
| MIG-05 | PASS | `N::test_the_contract_is_the_table_of_the_design`, `N::test_the_memory_service_writes_only_where_the_design_says`, `L::test_target_rows_match_the_design`, `X::test_each_role_has_exactly_the_services_of_the_design` |
| MIG-06 | PASS | `B::test_the_chief_of_staff_reads_every_old_record_unchanged`, `B::test_the_new_role_reads_the_work_of_the_role_it_replaces`, `B::test_an_old_verdict_still_binds_to_its_exact_target` |
| MIG-07 | PASS | `B::test_open_tasks_move_to_the_new_role`, `B::test_an_open_draft_and_handoff_are_closed_without_losing_them` |
| MIG-08 | PASS | `H::test_mig_08_one_piece_of_work_has_one_holder` |
| MIG-09 | **BLOCKED** | freezing all writing during the switch is a step on the day of the merge. Nothing to test before |
| MIG-10 | PASS | scratch clone, `git revert` after C3, after C5 and after C6: each time 0 files differ from `c6d51ae`. New records after going back: `B::test_after_switching_back_every_record_reads_and_only_the_old_agents_work` |

Since pull request #35 was fitted in, going back fully means undoing that merge commit (`c4aae41`) first, then C6. Tried: 0 files differ from C5.

### Areas T-01 to T-23

T-13 is the full suite, lint, validator and memory evaluation (section 4). T-17: `V::test_target_names_are_known_everywhere_and_capped_at_internal`, `T::test_only_phase_1_is_switched_on`, `B::test_the_earlier_tests_pass_again`. T-01: `V::test_only_two_levels_may_delegate`, `P::test_the_switch_leaves_nine_active_and_two_planned_roles`. T-07, Phase 2 path: `T::test_phase_2_loads_once_content_distribution_is_active`. T-05: `U::test_both_owner_approval_lists_agree_and_only_the_chief_of_staff_may_ask`. T-10: `P::test_an_agent_cannot_sign_for_the_owner`. T-16 is MIG-07 to MIG-09, so BLOCKED in part. Every other area rests on the scenarios named beside it in the plan and has their result.

## 3. Criteria of #49

| Criterion | Result | Basis, or what is missing |
|---|---|---|
| Specification | BLOCKED | hashes recomputed, equal to the approved list (D28). The list is not signed; nobody but the author compared the code with it |
| Registry and reporting | PASS | T-01, T-02 |
| Delegation and rights | PASS | `W::test_every_no_of_the_director` (13 refusals), T-03 to T-05, T-10 |
| Workflow and gates | PASS | T-07, T-08 |
| QA isolation | PASS | T-06 |
| Memory limits | PASS | MIG-05, T-11 |
| History | PASS on made-up records | MIG-06 |
| Migration and rollback | BLOCKED | MIG-09; real records untested; the owner has not accepted that |
| Exported files | BLOCKED | no product has been made on the new steps |
| UFLI | PASS for the code | `C::test_incomplete_or_unknown_values_are_refused`, T-09. Edition and date missing (D6): no product can pass curriculum QA |
| Phase 2 roles | PASS | SIM-F04, SIM-F34 |
| Failure | PASS | `P::test_a_role_that_fails_or_is_missing_stops_the_run`, SIM-S15, SIM-F19, `P::test_no_signature_no_progress` |
| Thresholds | BLOCKED | section 1 |
| Recommendation | BLOCKED | the owner's review; not independent (D27) |
| No critical or high defect open | PASS | section 4: found and fixed |

## 4. Defects, retests, changed tests

| ID | Defect | Severity | State |
|---|---|---|---|
| D-1 | the Director, or the Chief of Staff in its place, could give out lesson-design work before the business decision (SIM-F03). The run itself stopped; the task did not | medium | fixed in `core/write_policy.py`, retested |
| D-2 | an old handoff to a retired agent could not be closed by anyone | medium | fixed in C6, retested |
| D-3 | pull request #35: a made-up listing number could reach other Etsy pages, such as receipts, and a draft listing could be read | high | fixed on this branch, `X::test_nothing_but_public_pages_can_be_asked_for`, `X::test_a_listing_that_is_not_public_is_withheld`. Still in #35's own branch |
| D-4 | pull request #35: a setting could add web domains; four retired agents held rights | medium | fixed on this branch, `X::test_settings_cannot_add_a_web_domain` |
| D-5 | known, not fixed: the web client follows redirects, which could carry a key header | low | must be settled before any live service |

**Regression at the tested commit:** 2,432 tests collected, 2,431 passed, 1 skipped, 0 failed. Lint clean. Validator 0 critical, 0 high, 0 medium. The skipped test runs once the owner's public key is in the repository.

**Expectations changed on purpose** (no test removed):
- C6: see #47.
- The test in which the Director assigns to each specialist now stores an approved business decision first (D-1).
- Tests of #35 use the new roles. An agent's Canva call, even with an approval, is now refused, because the design gives Canva to nobody; a browser call stands in its place.

## 5. What still blocks

| Blocks | What | Who |
|---|---|---|
| merge | public key; access levels in Drive; branch protection; answer on the trial product (Q-30); rights of #35 accepted; the yes to each merge | owner |
| #49 | the owner's own review of this page, with a date; acceptance that undoing was tried on made-up records only | owner |
| #49, thresholds | S18 and 11 refusals that need a scored model run | a host, then the owner |
| #49, exported files | the first product | owner |
| go-live | traces L-1 to L-8 on a real host (#43) | owner provides the host |
