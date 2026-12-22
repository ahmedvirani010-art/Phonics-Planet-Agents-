# Hierarchy Decision Pack (#44)

**Owner:** business owner.

**For the owner. Not independently reviewed. Nothing implemented.**
Evidence: [delta register](./delta-register.md). Draft: [target specification](./target-hierarchy-spec.md). QA input: [checklist](./qa-checklist.md).

## 1. Bottom line

- Product Director does not exist (F1).
- You chose a new delegating agent as target. The draft follows that.
- **The evidence does not yet support it.** No recurring bottleneck is shown (F8), and its main powers, stage gates, are not enforced (F7).
- Recommendation: approve nothing yet. Fix F12 and #58 first, or record an explicit exception.

## 2. Role disposition

| Function | Classification today | Proposed |
|---|---|---|
| Project Owner | owner role | unchanged |
| Chief of Staff | existing agent | unchanged root; loses product delegation |
| Product Director | not implemented | new agent (owner target) |
| Product lifecycle coordination | workflow duty of CoS | move to Director |
| Customer, product, SEO, AEO, marketing | existing agents | unchanged; no new specialists |
| Educational QA | existing skill | unchanged, independent |
| Transformation Agent | none | excluded |

## 3. Options

| | A. New Product Director | B. Expand product innovation | C. No change |
|---|---|---|---|
| Delegation levels | 3 | 2 | 2 |
| New identity, policy level | yes | no | no |
| Edit scope | about 29 files; stub broke 14 tests | few agent files, pipeline | none |
| Author reviews own lifecycle | no | yes: it writes specs (stages 2-4) and would coordinate them | no |
| Context and access | new scope, clearance, folder | wider handoff context | unchanged |
| Single point of failure | yes (F4) | no new one | no |
| Meets #40 boundary | yes | partly | no |

B is cheaper but weakens separation between author and coordinator. C fits the evidence today.

**Feasibility probe** (throwaway copy, stub agent): the validator rejects a naive second delegator. With a `director` level and
consistent documents it passes, even with the hardcoded identity lists missing. Tests then show 13 failures; 14 once the ID is added.

## 4. Duplicates, gaps, risks

| Item | Owning issue |
|---|---|
| F3, F4, F6 delegation and QA rules | #27 |
| F5, F10, F11 identity and folder references | #28 |
| F7 gates not enforced | #58 |
| F9 missing controls on `main` | #62 |
| F12, F13 handoff integrity | #27 (new; not yet filed) |
| Empty Constitution layer | MEM-01 `RSK-01` |
| Decision records in Drive not read | owner: confirm none already decides hierarchy |

## 5. Traceability

| Finding | Implementation issue |
|---|---|
| F1, F3, F4, F6 | #47 |
| F5 | #47, #48 |
| F10, F11 | #48 depends on the #28 fix |
| F12, F13, F7, F9 | prerequisite, outside #40 |
| F2, F8 | owner decision only |

## 6. Owner decisions

| # | Decision | Recommendation |
|---|---|---|
| 1 | Target option | C until bottleneck evidence exists; then A |
| 2 | If A: who reports to Director | customer intelligence, product innovation, SEO (narrows the earlier stage 1-8 idea to 1-6) |
| 3 | If A without F8 evidence | record a written exception |
| 4 | Order against #58 and #62 | settle #62, then #58, then #47 |
| 5 | Director unavailable (F4) | let the orchestrator delegate to indirect reports |
| 6 | #36-#39 have no evidence (F2) | accept the string search, or reopen #36 |

No-change decisions proposed: specialist IDs and duties, QA independence, owner-reserved powers.

## 7. Specification hash

SHA-256 of `target-hierarchy-spec.md`: `706cdcfa2808a9abc3bf111785d180428d4d7263d4180cfd79d84bccdff500ce`
