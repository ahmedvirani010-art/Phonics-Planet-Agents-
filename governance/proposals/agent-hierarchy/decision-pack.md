# Hierarchy Decision Pack (#44)

**Owner:** business owner.

**For the owner. Not independently reviewed. Nothing implemented.**
Evidence: [delta register](./delta-register.md). Draft: [target specification](./target-hierarchy-spec.md). QA input: [checklist](./qa-checklist.md).

Baselines: `6f9246e` (discovery) and `4d144ad` (`feat/cos-baseline`, not in `main`). Blobs at `6f9246e`: `system-overview.md`
`529c8f2b8508d5adbde8859b84c6829a5f7ed718`, `mem-01-current-state-inventory.md` `643197412ce9aa6745e8431a9d557cd01fef5051`.
Reused: [system design](../../../docs/architecture/system-overview.md),
[MEM-01 to 03 plan](../../../docs/architecture/mem-01-03-integration-plan.md), #15-#22.

## 1. Bottom line

- **First decide the roster.** The repo line has six agents; another branch and, reportedly, the Drive index have eight (F14).
- Product Director does not exist on any roster (F1).
- Option A (new delegating agent) was chosen as the draft target in a planning-session answer on 2026-12-22. That is not a
  Decision Ledger record.
- **The evidence does not yet support A.** No recurring bottleneck is shown (F8), and stage gates are not enforced (F7).
- Recommendation: approve nothing yet. Settle F14 and #62, then fix F12 and #58, or record an explicit exception.

## 2. Current to target

| Function | At `6f9246e` | Proposed (A) |
|---|---|---|
| Project Owner | owner role | unchanged |
| Chief of Staff | existing agent | unchanged root; loses product delegation |
| Product Director | not implemented | proposed agent |
| Product lifecycle coordination | workflow duty of CoS | move to Director |
| Customer, product, SEO, AEO, marketing | existing agents | unchanged duties; no new specialists |
| Educational QA | existing skill (agent at `b0d1fae`) | unchanged pending F14 |
| Organic Reach Head | not at baseline (agent at `b0d1fae`) | unresolved, F14 |
| Transformation Agent | none | excluded |

## 3. Responsibility and authority changes (A)

| Duty or authority | Current holder | Proposed holder | Conflict or gap |
|---|---|---|---|
| Delegate customer, product, SEO work | CoS | Director | CoS loses direct route (F4) |
| Stage 1-6 coordination | CoS | Director | gates unenforced (F7) |
| Stage 3 review, QA commissioning, final deliverable QA | CoS | CoS | Director must route QA through CoS (F6) |
| Instructions binding specialists | CoS `AGENTS.md` | Director plus CoS | today's "at all times" line conflicts (F18) |
| Owner-reserved decisions | Owner | Owner | none |

Detail and RACI: [specification](./target-hierarchy-spec.md).

## 4. Knowledge and runtime delta

| Area | Today | Under A | Evidence |
|---|---|---|---|
| Clearance | specialists `internal`, CoS `restricted` | Director `internal` | `services/memory_taxonomy.py:22` |
| Drive scope | per `TOOLS.yaml`; contract wider (F20) | Director as `operational`; contract gives specialist writes | register section 2 |
| Working memory | five specialist folders | one more (owner approval) | F10, F11 |
| Handoff context | CoS to specialist; readable by any specialist | two hops; sender not verified | T4, T8; R4, P1 |
| Retrieval tests | none for AEO, faceless marketing | none for Director | register section 3 |
| Runtime | unverified | unverified | #43 blocked part |

## 5. Options

| | A. New Product Director | B. Expand product innovation | C. No change |
|---|---|---|---|
| Delegation levels | 3 | 2 | 2 |
| New identity, policy level | yes | no | no |
| Edit scope | about 45 files (estimate) | product innovation and CoS instruction files, pipeline (estimate, not probed) | none |
| Author reviews own lifecycle | no | yes: it writes specs (stages 2-4) and would coordinate them | no |
| Context and access | new scope, clearance, folder | product innovation would need stage 1 and 6 context (estimate) | unchanged |
| Single point of failure | yes (F4) | no new one | no |
| Meets #40 boundary | yes | partly | no |

B is cheaper but weakens separation between author and coordinator. C fits the evidence today.

**Feasibility probe** (throwaway copy of `6f9246e`): a stub copied from `product-innovation`, given delegation targets, with the
three specialists' `reports_to` moved. The validator rejects it. After adding a `director` level with `may_delegate`, swapping
CoS targets and fixing `Reports To` and `Direct Reports` lines, it passes, even without the hardcoded ID lists. Tests: 13
failures. Adding the ID and an allowlist entry containing `delegate_task` gave 14 (the extra one asserts only CoS delegates).

## 6. Duplicates, gaps, risks

| Item | Owning issue |
|---|---|
| F3, F4, F6, F12, F13, F20 delegation, QA, handoff, scope rules | [#27](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/27) |
| F5, F10, F11 identity and folder references | [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) |
| F21 planned agents | [#59](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/59) |
| F7 gates not enforced | [#58](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/58) |
| F9 missing controls on `main` | [#62](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/62) |
| F14-F19 roster and references | [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) and owner |
| Empty Constitution layer | MEM-01 `RSK-01` |

SYS-01 ([#25](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/25)) owns inventory; nothing here rescans it.
Open items with owner and next action: [register section 4](./delta-register.md#4-open-items).

## 7. Traceability

| Finding | Implementation issue |
|---|---|
| F1, F3, F4, F6, F18 | #47 |
| F5 | #47, #48 |
| F10, F11, F20 | #48 depends on the #27 and #28 fixes |
| F7, F9, F12, F13, F19 | prerequisite, outside #40 |
| F2, F8, F14-F17 | owner decision only |

## 8. Owner decisions

| # | Decision | Recommendation |
|---|---|---|
| 1 | Approved roster: six, eight, or the redesign page | decide first; record a `DEC` |
| 2 | Authoritative code line (#62) | settle before #46 |
| 3 | Target option | C until bottleneck evidence exists; then A |
| 4 | If A: who reports to Director | customer intelligence, product innovation, SEO |
| 5 | If A without F8 evidence | record a written exception |
| 6 | Director unavailable (F4) | let the orchestrator delegate to indirect reports |
| 7 | #36-#39 have no evidence (F2) | accept the string search, or reopen #36 |

No-change decisions proposed: specialist IDs and duties, QA independence, owner-reserved powers.

## 9. Acceptance status (#44)

| Criterion | Status |
|---|---|
| Existing documentation cited, not copied | PASS |
| Every delta traces to #41-#43 evidence or a SYS/MEM issue | PASS |
| No unsupported completeness claim | PASS |
| Current and target kept separate; Transformation Agent excluded | PASS |
| Owner decisions separated; no implementation | PASS |
| Ready for #46 | BLOCKED: roster (F14), #45 |

## 10. Specification hash

SHA-256 of `target-hierarchy-spec.md`: `79315f13a7cea29dc40378c9204f287d5f0d89c46a20a44f6ec19494911e990c`
