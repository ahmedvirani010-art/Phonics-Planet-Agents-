# 25 — Role access and context matrix

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.4 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED. For issue #48 |
| Sources | [09](./09-target-specification.md) sections 6 and 6.2; [14](./14-cross-agent-knowledge-protocol.md) section 6; [21](./21-phase-b-registry-and-permissions.md) section 5; [DISC-02](../../../docs/architecture/disc-02-knowledge-corpus-inventory.md); `governance/permission-contract.yaml` at `0bd0561` |
| Depends on | #46 approval; #69 findings K-F1 to K-F3 |
| Unresolved | Q-12, Q-14, Q-24 |

No new Drive inventory and no new memory service or schema. If this file differs from 09 or 14, they hold.

## 1. Layer rights

`r` read. `p` propose or append provisional. `w` write its own records. `-` none. `named` QA opens a record there only if a deliverable under review names its ID (D15). Planned roles (Development, Content Distribution) have **no access at all**.

Columns: CoS Chief of Staff, PD Director, OI Opportunity, CI Customer, II Instructional, PA Architect, SL SEO-AEO-Listing, AN Analyst, QA Independent QA.

| Layer | CoS | PD | OI | CI | II | PA | SL | AN | QA |
|---|---|---|---|---|---|---|---|---|---|
| `00` index | r w | r | r | r | r | r | r | r | r |
| `01` constitution | r p | r | r | r | r | r | r | r | r |
| `02` shared knowledge | r w | r | r p | r p | r p | r p | r p | r p | named |
| `03` initiatives | r w | r, `TASK`, `HOF` | r, own `TASK` progress, `HOF` | same | same | same | same | same | named |
| `04` episodic | r w | r | r p | r p | r p | r p | r p | r p | named |
| `05` decisions | r w (`DEC`, pending `APR`) | r | r p | r p | r p | r p | r p | r p | named |
| `06` performance | r w | r, own `OBS` | r, own `OBS` | same | same | same | same | same | named; own `OBS` |
| `07` working memory | r, checkpoints | own | own | own | own | own | own | own | own |
| `08` evidence | r, validate | r | r p | r p | r p | r p | r p | r p | r |
| `09` deliverables | r, `deliverable_qa` | release packages | own folder | own folder | own folder | own folder | own folders | own folder | r; own evidence, reports, verdicts in `Quality Assurance` only |
| `10` governance | r w | r | r | r | r | r | r | r | named |
| `11` staging | r, review | r p | r p | r p | r p | r p | r p | r p | named |
| `99` archive | archive | r | r | r | r | r | r | r | named |

The contract is wider than need in places: it gives every specialist read on every layer. The read limits that enforce it are on this branch, not on the baseline (K-F3).

## 2. Records, classification and context

Clearance is `internal` for every new role. `restricted` stays with the CoS and owner.

| Role | May create | Must be given (context) | Hands to | Provenance required |
|---|---|---|---|---|
| Director | `TASK` (**PROPOSED, D3**), `HOF`, release package | approved `INIT`, stage status, returned `HOF`s, verdicts | CoS; specialists | `bound_refs` on the package |
| Opportunity | `opportunity_assessment`, `EVD` | idea, catalogue, public comparables, owner-approved cost inputs | Director | `EVD` per known rating; unknown stays unknown |
| Customer | `customer_research`, `EVD` | screening advance, customer records | Director | source, origin, locator, limits; no customer identity |
| Instructional | `instructional_blueprint` | customer brief, commercial `DEC`, scope and sequence, reference edition, Learning Commons (Q-14) | Director | mapped pattern per item; reference cited, not copied |
| Architect | `SPEC`, `product_file_manifest` | locked blueprint version and hash, `DEC`, brand and print rules | Director | blueprint version; rights per asset |
| SEO-AEO-Listing | `LIST`, `AEO`, keyword `EVD` | `SPEC`, buyer language, QA-passed claims | Director | claim sources |
| Analyst | sales export `EVD`, `performance_review`, `OBS` | owner export, initiative objectives, launch facts | Director | export name, period, fields; CoS validates |
| Independent QA | `QA` verdicts; `EVD` for its evidence and reports. All in `09 - Business Deliverables/Quality Assurance`, nowhere else | exact target version and hash, inputs listed in 11 section 5, earlier verdicts on the same target | CoS (verdict record; no `HOF`) | record ID, version, hash |
| Development (planned) | nothing | nothing | - | - |
| Content Distribution (planned) | nothing | nothing | - | - |

### 2.1 What Independent QA may write

| Record | Right | Not allowed |
|---|---|---|
| Evidence and reports (`EVD`) | create; correct until a verdict cites them (P-9) | layer `08`; any other folder |
| Verdict (`QA`) | create once per review; locked when issued (G-10) | change, delete or replace an issued one |
| Deliverable, `TASK`, `DEC`, `APR`, `INIT`, `HOF`, `KB` | none | every write, approval included |

This is the smallest right that meets #48. No layer or folder is added; the owner chose the QA folder on 2026-12-25. **Not built.** Today the code lets QA write `QA` records only, and lets it rewrite an issued one (AH-096).

Each role writes only its own working memory. Anything another role needs becomes a record.

## 3. Open restrictions

| Finding | Effect on this matrix | Owner |
|---|---|---|
| K-F1 constitution layer empty | no operating rules to read in `01` | #69, business owner |
| K-F2 no business record classified | clearance cannot be relied on; some evidence cannot be cited | #69 (from #53) |
| K-F3 no per-folder read check at the baseline | fixed on this branch for direct reads, search and context packages | #69 |
| QA read scope | settled (D15) and built on this branch. Links in QA's own reports open nothing. A record opens only if its file name is its ID | #69 |

No role is given wider access to work around these.

## 4. Owner decisions

| ID | Question | Recommendation |
|---|---|---|
| Q-24 | Analyst: map `EXP` to a performance review and `LL` to an observation, or give layer `06` drafts (worksheet OD-03 B)? | map; no layer `06` right |
| Q-14 | Learning Commons read-only for Instructional and QA? | yes |

## 5. Tests

Allowed and denied cases are P-1 to P-9 and G-10 in [23](./23-phase-b-migration-and-tests.md) section 4. Read denial per folder has no test at the baseline; tests exist on this branch: see [26](./26-hierarchy-test-crosswalk.md).

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-25 | read limits; QA read scope |
| 0.3 | 2026-12-25 | QA column follows D15 |
| 0.4 | 2026-12-25 | QA evidence, reports and verdicts (2.1); Director right marked PROPOSED |
