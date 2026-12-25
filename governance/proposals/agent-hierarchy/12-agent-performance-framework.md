# 12 — Agent performance framework

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.7 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED |
| Sources | package `EVALUATION.md` files; `schemas/evidence.schema.json`, `schemas/observation.schema.json`; Etsy adapter on PR #35; KPI table in the earlier change specification ([08](./08-source-and-evidence-index.md)) |
| Depends on | [11](./11-workflow-operating-model.md) stage 11; [14](./14-cross-agent-knowledge-protocol.md) |
| Unresolved | none of its own. Q-19, Q-21 and Q-24 are settled for design text; the signature in D2 confirms them ([07](./07-owner-decisions-and-open-questions.md)) |

Index: [00](./00-master-index.md). No target, budget or sales figure is given here. They stay in Drive. No baseline has been measured.

## Part A — Performance Analyst operating model (AH-023, AH-025)

## 1. Data the analyst needs

**Fact.** No sales source exists in the repository. The adapter on PR #35 reads the shop, listings and inventory. It returns no visits, orders or revenue. Which fields the owner's Etsy account can export is **Unverified**.

So these are **human-supplied**: the owner exports, the Director tasks the analyst (**D3, not in force yet**; until then the CoS does), the analyst stores each export as an `EVD` (`shop_analytics`), and the CoS verifies it. The CoS cannot store it: code refuses that write (AH-055).

| Set | Supplied by | How often |
|---|---|---|
| Listing statistics | **owner, by hand** | monthly, and at each review date |
| Orders and fees, without buyer details | **owner, by hand** | monthly |
| Promotion and paid-spend log | **owner, by hand** | when it happens |
| Build hours | **owner, by hand** | per product |
| Change log: price, title, tags, images | CoS, in the launch `HOF`; owner for manual edits | when it happens |
| Public listing facts | analyst, read-only page | at each review |

Buyer names, addresses, emails and messages are removed before the file is stored.

## 2. Data dictionary

| Field | Meaning | Type | Required | Source |
|---|---|---|---|---|
| `period_start`, `period_end` | dates covered, shop time zone | date | yes | export |
| `exported_at` | when it was taken | date-time | yes | owner |
| `listing_id` | Etsy listing number | text | yes | export |
| `spec_ref` | matching `SPEC` | record ID | yes | launch `HOF` |
| `views` | listing views | whole number | if offered | export |
| `visits` | listing visits | whole number | yes | export |
| `favourites` | saves | whole number | no | export |
| `orders` | orders with this listing | whole number | yes | export |
| `units` | units sold | whole number | yes | export |
| `gross_revenue` | item price paid, tax excluded | money, currency | yes | export |
| `discounts` | shop-funded discounts | money | yes | export |
| `refunds` | returned money | money | yes | export |
| `fees` | listing, transaction, payment | money | yes | export |
| `ad_spend` | paid promotion | money | yes, zero only if confirmed | owner |
| `traffic_source` | search, direct, social, ads, other | category and count | if offered | export |
| `search_terms` | terms Etsy reports | text and count | if offered | export |
| `price_at_period` | price or prices in force | money | yes | change log |
| `reviews`, `rating` | count and mean in period | number | no | public page |
| `build_hours` | hours to build | number | yes, once | owner |

## 3. Checks before analysis

1. Dates complete, no overlap with the last export.
2. Each listing maps to one `SPEC`.
3. Orders are not more than visits. Units are not fewer than orders. If so, ask the owner.
4. Listing totals agree with the shop total, or the gap is stated.
5. One currency, or a dated rate.
6. The change log covers the period.
7. No buyer data.

A failed check goes back to the owner through the CoS. The analyst does not repair figures.

| Missing data | Treatment |
|---|---|
| Field not offered | "not available"; the metric is not computed |
| Field missing for a period | "unknown"; no carry-over, no average |
| Zero | written as zero only when the export shows zero |
| Whole export missing | review published as incomplete; next request date named |

## 4. Metrics

| Metric | Formula | Level | If the divisor is zero or unknown |
|---|---|---|---|
| Conversion | orders / visits | product, shop | not computed |
| Average order value | (gross revenue - discounts) / orders | shop | not computed |
| Net revenue | gross - discounts - refunds - fees | product, shop | unknown if any part is unknown |
| Contribution | net revenue - ad spend | product, shop | unknown |
| Contribution per build hour | contribution to date / build hours | product | not computed |
| Refund rate | refunded orders / orders | product, shop | not computed |
| Repeat buyers | only if Etsy shows a total | shop | not computed |
| Revenue concentration | top product share of net revenue | shop | not computed |
| Catalogue share selling | products with a sale / live products | shop | not computed |
| Forecast error | (actual - forecast) / forecast | product | not computed |
| Build-hour error | (actual - estimated) / estimated | product | not computed |

## 5. Windows and trends

Windows are assumptions, to be reviewed after the first product cycle.

| Window | Use |
|---|---|
| Days 1 to 7 | listing works, files download; no performance conclusion |
| Day 30 | first review |
| Day 90 | main review against the forecast |
| Day 365 | seasonal comparison |
| 30 days before and after a change | effect of one change; none if two changes overlap |

- Compare equal lengths and the same season. State holidays, sales events and stock of other products.
- Call something a trend only over three or more periods in one direction.
- Show counts beside every rate. Below about 100 visits or 10 orders, report counts only and say the sample is small. Both limits are assumptions.

## 6. Correlation and cause

| Claim | Allowed when |
|---|---|
| "X changed after Y" | dates show it |
| "X moved with Y" | several periods show it; other changes listed |
| "Y may have caused X" | written as a hypothesis with a test |
| "Y caused X" | a planned comparison isolated Y. Rare with one shop's data |

## 7. Reports, recommendations and feedback

| Report | When | To |
|---|---|---|
| Launch review | day 30, day 90 | Director, CoS |
| Monthly summary | after the monthly export | Director, CoS weekly review |
| Exception note | refund spike, broken file, policy notice | Director and CoS, same day it is seen |

A recommendation names the evidence, the expected effect as a range, cost, risk, the cheapest test, the decision owner and what would reverse it. The analyst changes nothing. A price, listing or spend change needs an owner `APR`.

| Finding | Goes to |
|---|---|
| Forecast or build-hour error | Opportunity Intelligence, through the Director |
| Search terms and conversion | SEO-AEO-Listing, through the Director |
| Learner or usability complaint | Customer and Instructional Intelligence, through the Director |
| Wrong content or broken file | CoS at once; Independent QA commissioned |
| Reusable lesson | `OBS`, then [14](./14-cross-agent-knowledge-protocol.md) section 1 |

### 7.1 Listing grade and likely reasons (AH-092)

Each review grades every listing that has enough data. The grade describes the listing, not the agent.

| Grade | Meaning |
|---|---|
| A | at or above forecast and shop median |
| B | within the forecast range |
| C | below the forecast range |
| D | well below, or no sale in the window |
| Not graded | under the sample limits of section 5, or a needed field is unknown |

The owner sets the limits between C and D after the first baseline. Until then the analyst states the figures used.

For every C or D, each possible reason is rated likely, possible, unlikely or unknown, with evidence:

| Possible reason | Evidence to look at | Next check, by |
|---|---|---|
| Product quality | refunds, complaints, reviews | Independent QA, commissioned by the CoS |
| Listing text | visits against orders; search terms | SEO-AEO-Listing |
| Mockup images | views against visits, if offered | SEO-AEO-Listing |
| Price | comparable listings on the review date | Opportunity Intelligence |
| Market or season | search trend, similar listings, shop total | Opportunity Intelligence |

A reason is a hypothesis under section 6. The review goes to the Director and the CoS together; the CoS decides whether to look further and delegates it.

An experiment (`EXP`) and a review share the `performance_review` record. A lesson (`LL`) is an `OBS`. Neither is knowledge until promoted.

## Part B — Agent measures

## 8. Principles

- Measure outcomes and defects, not the number of tasks, ideas, words or listings. Volume is reported for context and never scored.
- Quality comes first: a role with an open blocking defect has no "good" result for the period, whatever its speed.
- A slow but correct review is not a failure. Independent QA has no pass-rate target, because one would invite easy passes.
- "Hold", "unknown" and "do not build" are good results when the evidence supports them.
- Small counts are shown as counts, not percentages.
- Baselines come first: two product cycles, then the owner sets targets.

## 9. Measures by role

| Role | Quality | Flow | Warning sign |
|---|---|---|---|
| Chief of Staff | decisions with evidence and reversal condition; gates bypassed (must be zero) | days a gate waits; owner packets returned as incomplete | owner has to repeat a decision |
| Product Director | handoffs accepted first time; tasks outside an approved initiative (must be zero) | days per stage; blocked tasks with no owner | specialist work bypassing the Director |
| Opportunity Intelligence | forecast and build-hour error; stops later reversed | days per screening | no holds at all, or no advances at all |
| Customer Intelligence | cited claims that hold on spot check; contrary evidence present | days per brief | pains with one source |
| Instructional Intelligence | QA-1 and QA-2 defects by severity; undeclared deviations (must be zero) | rework rounds | same defect type twice |
| Product Architect | QA-3 and QA-4 defects; `SPEC` changes after approval | rework rounds; build questions from the owner | file list mismatch |
| SEO-AEO-Listing | QA-5 defects; unsupported claims (must be zero) | days per draft | keywords with no ledger entry |
| Performance Analyst | figures traced to an export; causal claims without a test (must be zero) | days from export to review | unknown shown as zero |
| Independent QA | defects found later that it should have caught; verdicts with full evidence; disputes upheld | days per verdict, for planning only | long run of passes with no listed defect: the CoS orders a second sample review |
| Planned roles | none | none | any activity at all |

## 10. Shared measures

| Measure | Formula | Source | Can it be computed now? |
|---|---|---|---|
| First-pass QA | targets passing at first verdict / targets reviewed | `QA` | yes for existing types |
| Rework rounds | versions after the first submission | record versions | yes |
| Turnaround | acceptance time - task start | `TASK`, `HOF` | partly; acknowledgement is weak (Q-20) |
| Escalations | count by cause and whether it was justified | `HOF`, `TASK` | partly |
| Stale-approval stops | gate stops for hash or expiry | audit events | only if events are stored |
| Owner time | hours logged by the owner | **owner, by hand** | no |

## 11. Owner time (AH-064)

**Facts.** `governance/approval-workflow.yaml` sets a weekly review of 20 to 30 minutes, a midweek review of 10 to 15, a daily digest of 2 to 3 and a monthly review of 30 to 60. The target design asks for more than reviews.

| Owner step per product | Measured time |
|---|---|
| Initiative approval | not measured |
| UFLI deviation decisions, if any | not measured |
| Specification approval | not measured |
| Build | not measured |
| Hashes, page images, test print | not measured |
| Release approval and live action | not measured |
| Monthly export, all products | not measured |

- Log these on the first product. Log elapsed days per stage as well.
- Set a limit before the second product. If owner time without the build exceeds the review cadence for a month, the CoS proposes fewer steps or roles.
- Agent count is not a benefit in itself. The comparison is a product made on today's six-agent pipeline (Q-30).

## 12. Reporting and use

The CoS adds these to the weekly briefing, with monthly detail. Each item shows source, count and "unknown" where data is absent. Results lead to a fix in instructions, skills or data. They never lead to an automatic change of an agent's rights: that is an owner decision.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.4 | 2026-12-24 | review R1: analyst stores the export; owner-time measures |
| 0.5 | 2026-12-25 | listing grade and likely reasons (7.1), from the customization note |
| 0.6 | 2026-12-25 | D3 marked; header: settled questions no longer listed as open |
| 0.7 | 2026-12-25 | D3 approved, not in force yet |
