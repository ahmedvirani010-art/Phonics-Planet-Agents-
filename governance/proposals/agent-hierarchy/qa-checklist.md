# Independent QA Checklist (#45)

**Owner:** business owner.

## Human review form

**State: BLOCKED. No human reviewer is named. Two are needed (D22): one for HR-01 to HR-20, one for HR-21 to HR-23.** No entry below may be filled in by an AI or by an author. The older entries further down are AI checks. **They do not count for #45.**

| Reviewer record | Entry |
|---|---|
| Name and role | |
| Statement: "I wrote none of the reviewed files" | |
| Commit reviewed | |
| Combined SHA-256 recomputed | |
| Date | |
| Overall verdict: PASS, CONDITIONAL PASS or FAIL | |

Each criterion gets PASS, FAIL or BLOCKED, and the evidence seen: file, line or record. One FAIL on authority, permissions, QA independence or release control means no overall PASS.

| ID | Criterion | Passes when | Look at | Result | Evidence, defect |
|---|---|---|---|---|---|
| HR-01 | Independence | the reviewer wrote none of the reviewed files and is a person, not an AI | statement by the reviewer | BLOCKED | |
| HR-02 | Hashes | every hash in 17 section 5 is recomputed and equal | 17 | BLOCKED | |
| HR-03 | Discovery | a sample of F1 to F21 and K-F1 to K-F3 is right against the source; none was dropped | delta register; DISC-02 | BLOCKED | |
| HR-04 | Package and QA report | F-01 to F-11 are each mapped and still true | 01, 04 | BLOCKED | |
| HR-05 | PRD | the 2.1 draft (2.1.4) changes only what its list says; it agrees with 09, 11, 13 and 25 | 27, 28 | BLOCKED | |
| HR-06 | Roles | nine active, two planned; no Transformation Agent; same in every file | 09 section 3, PRD 2 | BLOCKED | |
| HR-07 | Reporting | one line per role; no loop; QA reports to the Chief of Staff only | 09 section 1 | BLOCKED | |
| HR-08 | Director | D3 limits are the same everywhere; every mention says approved but not in force until the signed build is live | 09 section 4.1, 13, PRD 6 | BLOCKED | |
| HR-09 | RACI | one accountable role per row; none gives a planned role work | 13 section 4 | BLOCKED | |
| HR-10 | Migration map | every old ID has one end state; history stays readable | 05 sections 1 to 3 and 7.4 | BLOCKED | |
| HR-11 | Stages | one order and one set of labels; 8 inactive, 8b and 8c mandatory | 11 section 4 | BLOCKED | |
| HR-12 | File check | 5c inspects the exported files; a changed file loses its pass | 11 | BLOCKED | |
| HR-13 | QA rights | evidence, verdict and approval are apart; verdicts locked; QA writes only in its folder | 09 section 6.0, 25 section 2.1 | BLOCKED | |
| HR-14 | UFLI | every deviation field is there; no endorsement is implied | 09 section 6.1.1 | BLOCKED | |
| HR-15 | Access | each right is needed; nothing wider was given to get round K-F1 to K-F3 | 25, 14 section 6 | BLOCKED | |
| HR-16 | Owner decisions | reserved items stay with the owner; nothing unapproved is shown as approved | 07, 09 section 7 | BLOCKED | |
| HR-17 | Tests | every refusal has a test; untried ones say so | 23 section 4, 15 section 2, 26 | BLOCKED | |
| HR-18 | Rollback | the limit on real records is stated; the synthetic set is complete | 05 section 7.2, 15 section 3.1 | BLOCKED | |
| HR-19 | Limits | no claim about live behaviour or the full Drive without evidence | 26 section 4 | BLOCKED | |
| HR-20 | Scope | no repeat of #15 to #22, #25 to #32, #36 to #39; no hierarchy code on any branch | 24 | BLOCKED | |
| HR-21 | #69 controls | each mandatory row in 24 section 4.1 is on the baseline and its tests pass there; every skipped test has a written answer | 24 section 4.1 | BLOCKED | |
| HR-22 | Verdict lock | SIM-F39a to h give the required result | 23 section 4.2 | BLOCKED | |
| HR-23 | Pull request #35 | code, permission changes and limits read; accepted or rejected | 24 section 4.2 | BLOCKED | |

HR-21 to HR-23 cover code and have their own reviewer (D22). They do not hold up the design verdict in #45. They hold up the start of building.

If a listed file changes after the review, its hash changes and the review of it no longer counts.

# Older AI entries (history, not independent)

## Entry of 2026-12-23, review of #40 to #42 at `0bd0561`

**Verdict: CONDITIONAL PASS. Not a PASS for #46.** Details: [consolidated report](./issues-40-42-consolidated-report.md).

Checked by the AI agent that made these edits, in the thread that wrote the documents. A self-check, not independent assurance.

| ID | Result |
|---|---|
| N-07, N-08 | closed, rechecked |
| G2 | fixed: this branch now contains `0bd0561`, and `docs/README.md` lists DISC-02 |
| F15, F16 | verified at source |
| F17 | was wrong, corrected: eight engines, not a third roster |
| DISC-02 approval | evidenced, and confirmed by the owner |
| N1 | open, for the owner |
| DISC-02 F1, F2, F3 | high, open, for the owner |
| Independent review | BLOCKED: no reviewer named |

File hashes: spec (0.2.1, unchanged) `c453b80c0a5ac3467ccabbca8a35a5a88befdc1b8882fda7886867be6ec58889`,
pack `9425e4bb49ff9785f957e5e4bf00949e4298cbdfa516f93a42b035c84b488077`,
register `5efc36a8ed060cc9ed7ccb1f8394e6f677779ce40cf8e518d789cfa8399a4ca8`,
DISC-02 `ddac5d1ac01f9b3d33ee8735f0b3fc201bae39cc1987603f2a52dfe144865b78`.

## Entry of 2026-12-23, check of the edits made after `a0f62c0`

**Verdict: CONDITIONAL PASS. Not a PASS for #46.**

Checked by the AI agent that made these edits, so this is a self-check, not an independent review. #45 needs a reviewer who
did not write the edits. The entry below reviewed the files before the edits.

| ID | Result |
|---|---|
| G1 | fixed: current references name #69; the register says how to read the older ones |
| G2 | open: add the DISC-02 line to `docs/README.md` when these documents join the `9b27883` line. The file is not on this branch |
| N1 | open, for the owner: pack section 8, decision 9. The specification still does not say |
| N2 | fixed: specification section 7 names `enforcer.py` and `core/identity.py` for the VA |
| N3 | fixed: pack section 2 shows the produced-file review |

No code changed, so the test results below still apply. With these files on `9b27883` the validator reports only G2.
With the DISC-02 line added it passes, and so do the 7 tests that failed.

File hashes: spec (0.2.1) `c453b80c0a5ac3467ccabbca8a35a5a88befdc1b8882fda7886867be6ec58889`,
pack `537bc4884c29b560130fdb17ae4624eea98ec32331e435f2f8062035b77e2716`,
register `5e2793aa5c004235fe1c043c278dedb22ab6772f043462a1566c25fe916f0898`,
DISC-02 `9ed522a86c7237d2389a246bc7d0c3793c32631ecb74ec1f5f2fae7f989ff201`.

## Entry of 2026-12-23, retest of `a0f62c0`

**Verdict: CONDITIONAL PASS. Not a PASS for #46.**

Reviewer: an AI agent in a separate session. It wrote none of the documents. Not a human or organisational reviewer.
The four reviewed files were not edited; their hashes match pass 3 below. Drive was not queried.

| ID | Severity | Result |
|---|---|---|
| N-07 | low | closed: register section 3 now names the no-state, `shadow` and `pilot` phases, which is what H1 runs |
| N-08 | low | closed: F21 is in pack section 7; all of F1-F21 are there |
| N1, N2, N3 | low | open, confirmed |
| G1 | medium | new, open: the register says #52-#54, #58, #59 and #62-#68 are open. They were closed as duplicates of #69 on 2026-12-23. The documents still route findings to #58, #59, #62 and #53 and never cite #69 |
| G2 | medium | new, open: placed on `9b27883`, the documents fail the validator (PP303) and 7 unit tests, because `docs/README.md` there does not list the DISC-02 inventory. Listing it as `current` clears the validator |

| Check | `6f9246e` | `9b27883` |
|---|---|---|
| Validator, code only | pass | pass (7 tests that run it pass) |
| Validator, with these documents | not run | **fail** (G2) |
| Ruff | clean | clean |
| Files of the cited tests R1-R5, H1, M1, S1, S2, P1 | 79 passed | 112 passed |
| E1 | 22/22, not owner-reviewed | 22/22, not owner-reviewed |
| All tests, with these documents | not run | 1017 passed, 7 failed (G2); the 7 pass without the documents |

The register section 3 snippet gives T1-T10 as tabled at `6f9246e`. A `planned` agent is rejected at `9b27883` (F21).

A PASS still needs: G1, G2 and N1-N3 closed; the owner's confirmation of the DISC-02 audit approval; F15-F17 verified or
accepted; the pack section 8 decisions recorded; then a retest.

## Entry of 2026-12-23: revised documents

Reviewer: an AI subagent of the author's session. It wrote none of the documents. Not a human or organisational
reviewer. Drive was not queried again.

| Pass | Verdict | Defects |
|---|---|---|
| 1 | FAIL | D1-D16 (4 high) |
| 2 | FAIL | D17 (high: stage 11 moved without its skills or scopes), D18, D19; D7, D8 open |
| 3 | CONDITIONAL PASS | No critical or high open; three low (N1-N3, below); D9 with owner. Not a PASS for #46 |

D9 stays open as owner decision 8.

Open low defects: N1 the spec does not say how performance data reaches the Director; N2 running stage 5b also needs the
VA in `enforcer.py` and `core/identity.py`; N3 pack section 2 says Independent QA is unchanged, but it gains produced-file
review. A PASS needs the DISC-02 audit approval confirmed by the owner, F15-F17 verified or accepted, and the pack section 8
decisions recorded.

Pass 3 file hashes (any edit needs a retest): spec `bbe21b03184e37f7c41a0d88c218a98b264474b7521df3f226cf5f2f841d15c6`,
pack `6e31a18112352c04ad6091b3032f2a0fe26b2c768b725e03a5c181918d115d55`,
register `0daa93a391430a0fde311f47f382128d84285cfac2973e5621af198032151ea5`,
DISC-02 `2d7baa0dba401a72307b07518fc448dc53df67be216b893cff815f9793cab050`.

> Everything below is **superseded**: it reviewed earlier files at `6f9246e`.

Reviewer must not have written the [delta register](./delta-register.md), [decision pack](./decision-pack.md)
or [specification](./target-hierarchy-spec.md). Check at commit `6f9246e`.

| ID | Check | Result | Note |
|---|---|---|---|
| Q01 | Reviewer is independent | PASS, limited | Same AI reviewer as the first pass; wrote none of the three documents under review. |
| Q02 | System design, MEM-01 and MEM plan are cited, not copied | PASS | System design, MEM-01 and the MEM-01-03 plan are cited, not copied. |
| Q03 | No duplicate of #15-#22, #25-#32 or #36-#39 | PASS | No duplicate scope found in the revised documents. |
| Q04 | Sample F3, F5, F6, F10 and F12 against source; rerun the trace | PASS | Snippet rerun gives T1-T10 as tabled. F3-F6 sources unchanged since the first pass. |
| Q05 | Product Director classification (proposal only) holds | PASS | First-pass result carried; branch search not rerun. |
| Q06 | Drive counts reperformed for three layers | PASS | First-pass counts carried; the register count table is unchanged. Drive not queried again. |
| Q07 | Drive and runtime limits are stated; no completeness claim | PASS | Limits stated; test-evidence errors (N-01) corrected. |
| Q08 | No Transformation Agent in current or target model | PASS | No Transformation Agent in the current or proposed model. |
| Q09 | Every open item has an owner, dependency and next action | PASS | Register §4 and the owning issues cover the open items. |
| Q10 | Verdict: PASS, CONDITIONAL PASS or FAIL | **CONDITIONAL PASS** | Third pass, working tree on `8b3ed44`: no critical or high defect open; two low open (N-07, N-08). Not a PASS for #46. |

## Defects and retests

| ID | Severity | Description | Retest |
|---|---|---|---|
| D-01 | critical | Register and pack omit #41 comment finding D2, which it marked "blocks the decision": the Drive index is reported to list 8 roles, and branch `refactor/phase1-context-structure` @ `b0d1fae` implements `agents/organic-reach-head` and `agents/educational-qa`. Register §2 says one working-memory folder matches no registered agent; metadata shows folders for both of those roles with none registered, plus the F10 name mismatch. §1 calls the CoS + 5 design authoritative without disclosing the conflict, and the pack asks no roster question. Reviewer confirmed the branch, the folders and the index modification time (2026-12-20), not the index content. | closed: register F14, pack §2 and §8 and the spec header now disclose the conflict and put the roster to the owner; branch facts rechecked. The roster decision stays with the owner; Drive index content remains unread and is labelled reported. Rendering: N-02. |
| D-02 | high | #41 marked PASS but other comment deltas are dropped: D4/D5 (other Drive role models), D6 (`agents/*/AGENTS.md:3` makes all five specialists follow CoS instructions "at all times", which a Director layer changes), D10. No list of stale or contradictory references with owning issue. The comment names `feat/cos-baseline` @ `4d144ad` canonical and `6f9246e` provisional; register and spec use `6f9246e` without reconciling this. | closed: F15-F19, stale-reference table and both baselines added; reported rows labelled. One sub-point of the comment is still absent (N-05). |
| D-03 | high | Spec §5 says "Director delegates to AEO" is rejected and enforced "yes, once registered". Only the static registry check covers declared targets. `GovernanceService.authorize` takes no delegation target, and in the probe `HandoffService.validate_handoff` accepted a Director to AEO handoff. | closed: probe confirms a declared AEO target is rejected statically and the handoff validates at runtime, as now stated. |
| D-04 | high | #44 incomplete and has no acceptance-status rows: no agent-to-knowledge/runtime delta summary, no #43 findings or MEM/SYS test cross-reference, no responsibility/authority matrix in the pack, no baseline commit/blob SHAs in the pack, no owning-issue links. | closed: runtime delta, responsibility matrix, SHAs, issue links and acceptance status present. |
| D-05 | high | #43 marked PASS without support: matrix has no context-source column; no split into always-loaded, conditional, retrieved, tool-accessible, referenced and unavailable; no source IDs, versions, filters or provenance; crosswalk names files, not test IDs or MEM/SYS issues (partly admitted as PARTIAL). | closed: mapping corrected and verified (see N-01); live IDs and provenance stay unobserved and are disclosed as BLOCKED, which only a runtime host can change. |
| D-06 | medium | Register §3: the snippet reproduces only T4 and T8, not T1-T3, T5-T7, T9, T10. "AEO, faceless marketing: none specific" is wrong: `tests/integration/test_pipeline_end_to_end.py:70-77` writes handoffs as both. | closed: snippet run from the repository root reproduces T1-T10; AEO and faceless rows corrected. |
| D-07 | medium | #42 matrix omits the Educational QA skill and contract-granted specialist access to layers 01, 04, 05, 06, 10, 11. It does not report that `TOOLS.yaml` scopes and the contract disagree (T4 reads layer 04). The source-of-truth/domain register with steward, classification and retention is absent and not listed as a missing deliverable. | closed: QA skill row, contract grants and F20 added; matches contract and `TOOLS.yaml`. Per-record register needs content access and is disclosed as not delivered. |
| D-08 | medium | Spec §3-§5: CoS is only "I" for stages 1-4 although it reviews stage 3; no RACI rows for intake, delegation, escalation, conflict or deliverable QA; no escalation scenario (required by #46); transfers lack inputs/outputs and effective version; no defined path from Director to CoS for stage 5 commissioning and QA return. | closed: RACI rows, stage 3 and escalation rows, inputs/outputs, version and stage 5 path added. See N-04. |
| D-09 | medium | Spec §6 lists only `IDENTITY.md` for moved specialists, but their `AGENTS.md`, `SOUL.md`, `RESPONSIBILITIES.md` or `EVALUATION.md` route work or QA to CoS. Pack decision 5 recommends indirect delegation, yet `core/agent_integrity.py` is not in scope. | closed: specialist files and `core/agent_integrity.py` are in scope. |
| D-10 | medium | No document cites `docs/architecture/mem-01-03-integration-plan.md` or the #15-#22 work as reused (required by #45). | closed: plan and #15-#22 cited in register and pack. |
| D-11 | medium | No owner plus next action for: F2, F8, empty Constitution layer, blocked #42 items, unverified #43 runtime, unread Drive decision records; F12/F13 are not filed. | closed: register §4 added; content and runtime items need access or owner approval and say so. |
| D-12 | medium | Pack §1 states the owner chose a new delegating agent; no decision record is cited. The spec drafts option A while the pack recommends C, so approving the listed hash would approve A against the recommendation. | closed as disclosed: planning-session source and the hash effect stated. The reviewer cannot verify that answer; the owner must confirm. |
| D-13 | low | Pack §3: "14 once the ID is added" not reproduced (13 failures with the ID in neither, one or both of `core/identity.py` and the base schema). The stub is not recorded, so the probe cannot be repeated exactly. Option B edit scope and context impact have no evidence. | closed: recipe rerun gives exactly 13, then 14 failures; option B figures are labelled estimates. |
| D-14 | low | Spec §7: "set the agent `retired` instead" does not say what happens to the reporting lines and delegation targets of the three moved specialists. | closed: steps stated; a probe of them passes the validator. Tests after rollback not run; spec says untested. |
| N-01 | high | Register §3 test evidence is wrong. R1, R2 and R4 are cited for Chief of Staff retrieval, but their retrieval callers are owner or customer intelligence (CoS only writes). M1 is cited for product innovation, but `test_direct_read_methods_enforce_classification_and_log_audit` uses owner and customer intelligence only. "148 tests in the files run below passed" does not match: the eight files listed hold 56 (56 passed). CoS retrieval is tested elsewhere (for example `test_coordinator_concurrency.py`, `test_history_and_read_failures.py`), so cite those. | closed: R5 and H1 retrieve as CoS; R1, R2, M1 moved to customer intelligence; product innovation reads in cited tests are denials of session memory only; 79 tests rerun and passed; E1 22/22 with `owner_reviewed=False`. |
| N-02 | medium | Register §1: a blank line between F9 and F14 ends the table, so F14-F19, including the decision-blocking F14, render as raw text. | closed: F14-F21 are inside the table; all tables in the three documents and this file parse. |
| N-03 | low | Register §1: the pipeline stage-owner sentence lost its opening and now starts "(`workflows/...`)". | closed: sentence restored. |
| N-04 | low | Spec §3 gives effective version 0.2.0, but the file is 0.1.0 and approval is bound to its hash; recording the new version would change the approved file. | closed: effective version is the approved file version. |
| N-05 | low | The #41 comment point that `planned` agents can be delegated to and own stages (#59) is not carried into the register or spec. | closed: F21 added; probe confirms a `planned` agent stays invocable and delegable and the validator passes. See N-08. |
| N-06 | low | Pack header calls `4d144ad` the "merged line"; it is not an ancestor of `origin/main`. The #41 comment calls it canonical. | closed: label now states the branch and that it is not in `main`. |
| N-07 | low | Register §3 describes H1 as covering "each rollout phase"; it covers no-state, `shadow` and `pilot`, not `production` or `rolled_back`. | open |
| N-08 | low | Pack §7 traceability table omits F21 (it appears only in §6). | open |

## #45 acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| All critical hierarchy claims evidenced | PASS | D-01 and D-03 closed |
| Existing work reused; overlap assigned to the right issue | PASS | D-10 closed |
| No material unverified claim presented as fact | PASS | N-01 closed; reported and unobserved items are labelled |
| Critical/high defects block approval unless resolved or accepted | PASS | None open |
| PASS required before #46 approval | BLOCKED | Verdict is CONDITIONAL PASS |
| Conditional pass lists restrictions and decisions | PASS | Readiness conclusion |

## Evidence and reperformance log

### First pass: `e6ead92` against `6f9246e`

- Baseline tree: validator 0 critical/high/medium; ruff clean; 480 tests passed. Both architecture blob SHAs match.
- F1-F13 checked against source, branches and probes; F9 against the title of #62 only.
- Drive (metadata only, content snippets excluded, nothing opened or written): layer 03 4 folders/13 files,
  05 4/5, 07 9/3, 09 10/43, layer 02 15 folders, 12 root files.

### Retest: `8b3ed44`, 2026-12-22

- Spec SHA-256 matches the decision pack: `0c6f66fb...52f381`.
- Register snippet: T1-T4, T6-T8 allowed; T5 `PermissionDeniedError`; T9 `SchemaValidationError`; T10 `GovernanceViolationError`.
- Cited tests R1-R4, M1, S1, S2, P1 exist; their eight files: 56 passed. Callers read in source. E1 not run.
- Probe: stub rejected before the `director` level; passes after; 13 failures, then 14 with ID and allowlist entry.
  A declared AEO target is rejected. Rollback steps pass the validator.
- Branch facts: `agents/` identical at `4d144ad` and `6f9246e`; `workflows/` differs by additions only; roster,
  reporting lines and statuses at `b0d1fae` match F14.

### Third pass: uncommitted working tree on `8b3ed44`, 2026-12-22

- Spec SHA-256 recomputed and matches the decision pack. Files reviewed:
  - `delta-register.md` `272ea081f3e04192ad3eb1d2891013e95d626b9a4fb0c3f8ef5238a903fbd9f7`
  - `decision-pack.md` `b838b7124eb9218eb7570ffe981daf6cd3bea51f7acba2e6103ad96242d3e612`
  - `target-hierarchy-spec.md` `79315f13a7cea29dc40378c9204f287d5f0d89c46a20a44f6ec19494911e990c`
- Table structure parsed in all four files.
- Files of R1-R5, H1, M1, S1, S2, P1: 79 passed. `run_memory_eval.py`: PASS 22/22, dataset not owner-reviewed.
- F21 probe on a throwaway copy of `6f9246e`.

## Duplicate scope and dependencies

- No new diagram of the current state, inventory, memory service, validator or test suite was created.
- F7 links to #58, F9 to #62, F21 to #59. F3, F4, F6, F12, F13, F20 route to #27; F5, F10, F11 to #28. No conflicting
  owner found.
- #25-#32 are open. Their work is unmerged, so inputs from them are provisional.
- Dependencies for #46: the owner decisions below, then a `PASS` retest.

## Readiness conclusion

**CONDITIONAL PASS.** The decision pack is ready for the owner to take the open decisions. It is not ready for approval of
a target hierarchy.

Restrictions:

- Do not approve the specification hash, and do not start #47 or #48. #45 requires PASS before #46 can be approved.
- The verdict applies to the file hashes listed in the third pass. Any change to those files needs a retest.
- F15-F17, the Drive part of F14 and the `main` part of F18 are reported from the #41 comment, not verified.
- Runtime behaviour and Drive content remain unverified.

Unresolved owner decisions: approved role roster (F14); authoritative code line (#62); confirm the option A choice (D-12);
Director unavailability (F4); exception for missing bottleneck evidence (F8); accept or reopen #36; approval for Drive
content reads.

Before a PASS: record those decisions, revise the specification to match, close N-07 and N-08, and retest.

## Limits of independence and coverage

- The reviewer is an AI agent spawned by the author's session, likely the same model family. It can share the author's
  blind spots and is not a human or organisationally independent reviewer.
- Not checked: any Drive file content (including the index roster and decision records); the no-duplicate-paths claim;
  a comparison of controls with `main`; any agent host runtime; tests after rollback.
- The second and third passes did not query Drive or repeat the branch search.
