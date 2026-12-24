# Hierarchy Decision Pack (#44)

**Owner:** business owner.

**For the owner. Nothing implemented.** Revised 2026-12-23.
Evidence: [delta register](./delta-register.md). Draft: [target specification](./target-hierarchy-spec.md). QA: [checklist](./qa-checklist.md).
Reused: [system design](../../../docs/architecture/system-overview.md),
[MEM-01 to 03 plan](../../../docs/architecture/mem-01-03-integration-plan.md), #15-#22.
Code baseline: `feat/cos-baseline` @ `0bd0561`, confirmed by the owner on 2026-12-23. References to `9b27883` below still hold: it is
contained in `0bd0561` and the six files changed since do not affect them.

## 1. Bottom line

- The owner sent a target hierarchy on 2026-12-23: Owner, Chief of Staff, Product Director, ten specialist functions.
- It replaces the earlier six, eight and redesign rosters as the draft target. It is not yet a Decision Ledger record.
- Draft mapping: one new agent (Product Director), five existing specialists, two new skills, one human VA role.
- Two gaps: product production (function 05) and review of produced files (function 06).
- No recurring bottleneck is shown (F8). Approving the hierarchy is a written exception to that rule.

## 2. Current to target

| Function | At `9b27883` | Proposed | Ref |
|---|---|---|---|
| Project Owner | owner | unchanged | F1 |
| Chief of Staff | agent, delegates to five | delegates to Director; keeps QA, queue, stages 10-11 | F4, #47 |
| Product Director | not implemented | new agent | F1, F8, #47 |
| Five specialists | report to CoS | report to Director | F4, F18, #47 |
| Product file QA | none | stage 5c after VA production | F7, #69 (from #58), #47 |
| Independent QA | skill, stages 5 and 8b | same skill and independence; adds produced-file review at stage 5c | F7, #69 (from #58), #47 |
| Instructional Intelligence, Performance Analyst | duties without skills | new skills | #47 |
| Development | human VA, no stage | VA stage | #47 |

Full mapping and RACI: [specification](./target-hierarchy-spec.md).

## 3. Options

| | A. Draft mapping (recommended) | B. Ten new specialist agents | C. No change |
|---|---|---|---|
| New agents | 1 | several (8 functions have no one-to-one agent) | 0 |
| Matches the owner's hierarchy | yes | yes | no |
| Cost | one level, two skills | large | none |
| Risk | Director is a single point of failure unless CoS can bypass | unproven roles, more handoffs | target not met |

## 4. Changes #47 must make that the old draft missed

| Item | Why |
|---|---|
| Handoff routing | specialists may hand only to CoS today |
| Delegation rule | orchestrator may delegate only to direct reports (F4) |
| Hardcoded IDs | five places, including `scripts/governance/enforcer.py` (F5) |
| Post-production QA | no review of produced files exists |

## 5. Knowledge and runtime delta (#42, #43)

Corpus: [DISC-02 inventory](../../../docs/architecture/disc-02-knowledge-corpus-inventory.md), as of 2026-12-22. Its findings are written `K-F1` to `K-F20`.

| Area | Finding | Effect on the Director | Ref |
|---|---|---|---|
| Constitution | layer empty | no authoritative operating rules to bind it | K-F1 |
| Classification | 35 business records unclassified | clearance `internal` cannot be relied on | K-F2, #69 (from #53) |
| Read limits | no per-folder read check | a new role adds one more broad reader | K-F3 |
| Scopes | `TOOLS.yaml` names folders Drive lacks | define Director scopes against real folders | K-F4, F11, F20 |
| Retrieval | no specialist retrieval observed live | Director context is unproven | register section 3 |
| Runtime | not observed | handoff behaviour known from code only | #43 |

Existing tests to reuse for #49: `test_cross_agent_consistency.py` (#22), `test_hybrid_retrieval.py` and
`test_retrieval_parity.py` (#19, #26), `test_retrieval_authorization.py` (#19), `test_boundary_bypass.py` and
`test_pipeline_end_to_end.py` (#30). None covers a Director chain.

Blobs at `9b27883`: `system-overview.md` `af17bb82c9ded415dd65673c0491aca66db520e6`;
`mem-01-current-state-inventory.md` `643197412ce9aa6745e8431a9d557cd01fef5051`.

## 6. Risks and open items

| Item | Owner |
|---|---|
| Which code line is authoritative: decided 2026-12-23, `feat/cos-baseline` @ `0bd0561` | closed |
| Runtime stage gates (#69, from #58) | business owner |
| Constitution layer empty at 2026-12-22 | business owner |
| `APR-000001` pending, expires 2026-12-28 | business owner |
| #36-#39 closed without evidence (F2) | business owner |

## 7. Traceability

| Finding | Where handled |
|---|---|
| F1, F3, F4 | #47 |
| F5 | #47, #48 |
| F6, F10, F12, F18, F19, F21 | fixed at `9b27883`, see register |
| F7 | #69 (from #58) |
| F9 | #69 (from #62) |
| F11, F13, F20 | open, outside #47 |
| F2, F8, F14-F17 | owner decision |

## 8. Owner decisions

| # | Decision | Recommendation |
|---|---|---|
| 1 | Record the hierarchy as a `DEC` | yes |
| 2 | Function mapping (option) | A |
| 3 | Approve the specification hash (#46) | after QA passes |
| 4 | Written exception for F8 | yes, if 1 is yes |
| 5 | CoS may delegate past the Director | yes |
| 6 | Specialists may hand off to the Director | yes |
| 7 | Code line for #47 (#69, from #62) | **decided 2026-12-23:** `feat/cos-baseline` @ `0bd0561` |
| 8 | Keep DISC-02 record IDs and approval states in GitHub, or move them to Drive | move to Drive if `AGENTS.md` section 2 is read strictly; the pushed copy stays in git history |
| 9 | How sales and conversion data reaches the Director (N1). The specification does not say | you export it, CoS passes it on in a `HOF` |

## 9. Acceptance status (#44)

| Criterion | Status |
|---|---|
| Existing documentation cited, not copied | PASS |
| Every delta traces to #41-#43 evidence or an issue | PASS |
| No unsupported completeness claim | PASS |
| Current and target kept separate; Transformation Agent excluded | PASS |
| Owner decisions separated; no implementation | PASS |
| Ready for #46 | see [QA checklist](./qa-checklist.md) |

## 10. Specification hash

SHA-256 of `target-hierarchy-spec.md`: `c453b80c0a5ac3467ccabbca8a35a5a88befdc1b8882fda7886867be6ec58889`
