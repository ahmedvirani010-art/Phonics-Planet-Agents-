# Independent QA Checklist (#45)

**Owner:** business owner.

Reviewer must not have written the [delta register](./delta-register.md), [decision pack](./decision-pack.md)
or [specification](./target-hierarchy-spec.md). Check at commit `6f9246e`.

| ID | Check | Result | Note |
|---|---|---|---|
| Q01 | Reviewer is independent | PASS, limited | AI agent spawned by the author's session; wrote none of the three documents. See Independence limits. |
| Q02 | System design, MEM-01 and MEM plan are cited, not copied | FAIL | System design and MEM-01 are cited, not copied. The MEM-01-03 integration plan is cited nowhere (D-10). |
| Q03 | No duplicate of #15-#22, #25-#32 or #36-#39 | PASS | No duplicate scope found. See Duplicate scope and dependencies. |
| Q04 | Sample F3, F5, F6, F10 and F12 against source; rerun the trace | PASS | F3, F5, F6, F10, F12 confirmed against source and by probe; T1, T3-T5, T7-T9 and T10 rerun. Snippet defect: D-06. |
| Q05 | Product Director classification (proposal only) holds | PASS | No match outside this proposal on fetched remote branches; the one unfetched branch adds none. |
| Q06 | Drive counts reperformed for three layers | PASS | Counts match for layers 03, 05, 07, 09, plus layer 02 folders (15) and root files (12). Interpretation of layer 07 is wrong (D-01). |
| Q07 | Drive and runtime limits are stated; no completeness claim | PASS | Metadata-only and unverified-runtime limits are stated. Enforcement overstated in one scenario (D-03). |
| Q08 | No Transformation Agent in current or target model | PASS | Absent from agents/, policy, identity lists and the proposed tree; no code match on remote branches. |
| Q09 | Every open item has an owner, dependency and next action | FAIL | Several open items lack owner, dependency or next action (D-11). |
| Q10 | Verdict: PASS, CONDITIONAL PASS or FAIL | **FAIL** | One critical and four high defects open. #46 cannot be approved. |

## Defects and retests

| ID | Severity | Description | Retest |
|---|---|---|---|
| D-01 | critical | Register and pack omit #41 comment finding D2, which it marked "blocks the decision": the Drive index is reported to list 8 roles, and branch `refactor/phase1-context-structure` @ `b0d1fae` implements `agents/organic-reach-head` and `agents/educational-qa`. Register §2 says one working-memory folder matches no registered agent; metadata shows folders for both of those roles with none registered, plus the F10 name mismatch. §1 calls the CoS + 5 design authoritative without disclosing the conflict, and the pack asks no roster question. Reviewer confirmed the branch, the folders and the index modification time (2026-12-20), not the index content. | open |
| D-02 | high | #41 marked PASS but other comment deltas are dropped: D4/D5 (other Drive role models), D6 (`agents/*/AGENTS.md:3` makes all five specialists follow CoS instructions "at all times", which a Director layer changes), D10. No list of stale or contradictory references with owning issue. The comment names `feat/cos-baseline` @ `4d144ad` canonical and `6f9246e` provisional; register and spec use `6f9246e` without reconciling this. | open |
| D-03 | high | Spec §5 says "Director delegates to AEO" is rejected and enforced "yes, once registered". Only the static registry check covers declared targets. `GovernanceService.authorize` takes no delegation target, and in the probe `HandoffService.validate_handoff` accepted a Director to AEO handoff. | open |
| D-04 | high | #44 incomplete and has no acceptance-status rows: no agent-to-knowledge/runtime delta summary, no #43 findings or MEM/SYS test cross-reference, no responsibility/authority matrix in the pack, no baseline commit/blob SHAs in the pack, no owning-issue links. | open |
| D-05 | high | #43 marked PASS without support: matrix has no context-source column; no split into always-loaded, conditional, retrieved, tool-accessible, referenced and unavailable; no source IDs, versions, filters or provenance; crosswalk names files, not test IDs or MEM/SYS issues (partly admitted as PARTIAL). | open |
| D-06 | medium | Register §3: the snippet reproduces only T4 and T8, not T1-T3, T5-T7, T9, T10. "AEO, faceless marketing: none specific" is wrong: `tests/integration/test_pipeline_end_to_end.py:70-77` writes handoffs as both. | open |
| D-07 | medium | #42 matrix omits the Educational QA skill and contract-granted specialist access to layers 01, 04, 05, 06, 10, 11. It does not report that `TOOLS.yaml` scopes and the contract disagree (T4 reads layer 04). The source-of-truth/domain register with steward, classification and retention is absent and not listed as a missing deliverable. | open |
| D-08 | medium | Spec §3-§5: CoS is only "I" for stages 1-4 although it reviews stage 3; no RACI rows for intake, delegation, escalation, conflict or deliverable QA; no escalation scenario (required by #46); transfers lack inputs/outputs and effective version; no defined path from Director to CoS for stage 5 commissioning and QA return. | open |
| D-09 | medium | Spec §6 lists only `IDENTITY.md` for moved specialists, but their `AGENTS.md`, `SOUL.md`, `RESPONSIBILITIES.md` or `EVALUATION.md` route work or QA to CoS. Pack decision 5 recommends indirect delegation, yet `core/agent_integrity.py` is not in scope. | open |
| D-10 | medium | No document cites `docs/architecture/mem-01-03-integration-plan.md` or the #15-#22 work as reused (required by #45). | open |
| D-11 | medium | No owner plus next action for: F2, F8, empty Constitution layer, blocked #42 items, unverified #43 runtime, unread Drive decision records; F12/F13 are not filed. | open |
| D-12 | medium | Pack §1 states the owner chose a new delegating agent; no decision record is cited. The spec drafts option A while the pack recommends C, so approving the listed hash would approve A against the recommendation. | open |
| D-13 | low | Pack §3: "14 once the ID is added" not reproduced (13 failures with the ID in neither, one or both of `core/identity.py` and the base schema). The stub is not recorded, so the probe cannot be repeated exactly. Option B edit scope and context impact have no evidence. | open |
| D-14 | low | Spec §7: "set the agent `retired` instead" does not say what happens to the reporting lines and delegation targets of the three moved specialists. | open |

## #45 acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| All critical hierarchy claims evidenced | FAIL | D-01, D-03 |
| Existing work reused; overlap assigned to the right issue | FAIL | D-10; overlap assignment itself holds |
| No material unverified claim presented as fact | FAIL | D-03, D-12 |
| Critical/high defects block approval unless resolved or accepted | PASS | Applied: approval blocked, no owner acceptance recorded |
| PASS required before #46 approval | BLOCKED | Verdict is FAIL |
| Conditional pass lists restrictions and decisions | N/A | Restrictions listed below |

## Evidence and reperformance log

Reviewed 2026-12-22 at `e6ead92` (documents) against `6f9246e` (baseline).

- Spec SHA-256 matches the decision pack: `706cdcfa...ff500ce`. Both architecture blob SHAs match.
- Baseline tree: validator 0 critical/high/medium; ruff clean; 480 tests passed.
- F1, F2: confirmed. F2: #36-#39 are closed `not_planned` with no comments.
- F3, F4: `core/agent_integrity.py:103-157`. A `director` level passed the validator without checker changes.
- F5: four locations confirmed; the stub passed the validator without the ID in them.
- F6: `services/handoff_service.py:50-57`; SEO to QA skill is accepted.
- F7: `docs/architecture/system-overview.md:76`, `:196`. F8: `agents/chief-of-staff/RESPONSIBILITIES.md:26`; one initiative record.
- F9: matches the title of #62 only; `main` was not compared.
- F10: write to the "and" spelling of the folder is denied, the "&" spelling allowed.
- F11: 8 of 22 specialist scopes confirmed against folder metadata.
- F12, F13: reproduced (T8 allowed; T5 stored, then denied to its recipient).
- Stage owners match the pipeline YAML. Probe: naive second orchestrator rejected; consistent `director` stub passed
  the validator; 13 test failures (throwaway copy).
- Drive (metadata only, content snippets excluded, nothing opened or written): layer 03 4 folders/13 files,
  05 4/5, 07 9/3, 09 10/43, with matching file types for 05, 07, 09.

## Duplicate scope and dependencies

- No new diagram of the current state, inventory, memory service, validator or test suite was created.
- F7 links to #58 and F9 to #62. F3, F4, F6, F12, F13 route to #27; F5, F10, F11 to #28. No conflicting owner found.
- #25-#32 are open. Their work is unmerged, so inputs from them are provisional.
- Dependencies for #46: fix or accept D-01 to D-05; settle #62 and the approved role roster first.

## Readiness conclusion

**FAIL.** The decision pack is not ready for the owner to approve a target hierarchy.

- Restrictions: do not approve the specification hash; do not start #47 or #48.
- Unresolved owner decisions: which role roster is approved (D-01); which code line is authoritative (#62); confirm the
  option A choice (D-12); Director unavailability (F4); exception for missing bottleneck evidence (F8); accept or reopen #36.

## Limits of independence and coverage

- The reviewer is an AI agent spawned by the author's session, likely the same model family. It can share the author's
  blind spots and is not a human or organisationally independent reviewer.
- Not checked: any Drive file content (including the index roster and decision records); layer counts other than those
  above; the no-duplicate-paths claim; a comparison with `main`; any agent host runtime; T2 and T6 separately.
