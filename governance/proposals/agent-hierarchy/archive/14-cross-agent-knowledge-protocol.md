# 14 — Cross-agent knowledge protocol

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.10 |
| Revision date | 2026-12-25 |
| Status | Draft. PROPOSED, NOT APPROVED, NOT IMPLEMENTED |
| Sources | `docs/architecture/system-overview.md`, ADR-0001, `docs/architecture/mem-06-08-design-and-runbook.md`, `services/observation_learning_service.py`, `core/write_policy.py`, `schemas/` at `0bd0561` |
| Depends on | [09](./09-target-specification.md) section 6; issues #53, #69 |
| Unresolved | none of its own. Q-13, Q-14, Q-17 and Q-24 are settled for design text; the signature in D2 confirms them ([07](./07-owner-decisions-and-open-questions.md)) |

Index: [00](./00-master-index.md). This file adds no memory system. It says how the new roles use the one that exists.

## 1. Six separate activities (AH-022, AH-047)

| # | Activity | Who may | Record and state | Who may not |
|---|---|---|---|---|
| 1 | Evidence collection | any active specialist, in its field | `EVD`, `captured` | - |
| 2 | Observation recording | any active role, about its own work | `OBS`, `captured` | - |
| 3 | Candidate preparation | the promotion service, from an eligible `OBS`; the observer supplies the case | `OBS` `candidate`, `PRM` `proposed` | writing a `PRM` by hand |
| 4 | Evidence validation | CoS; Independent QA for educational evidence, as an opinion | review notes; `EVD` `verified` | the collector |
| 5 | Classification | the collector proposes; CoS confirms | `classification` | lowering it: owner only |
| 6 | Promotion | CoS to `validated`; owner to `authoritative` and for policy, protected or restricted knowledge | `KB`; `CHG` for the Constitution | every specialist, the Director, Independent QA |

**Facts from code.** Specialists cannot create or change validated or authoritative knowledge. Only the owner can make knowledge `authoritative` or touch owner policy. Promotions are written only by the promotion service. An observation with confidence under 0.70, no evidence, or an unresolved question stays a candidate and is left out of normal retrieval. Nothing here changes those rules.

**Correction.** Version 0.2 of 09 said that only the CoS promotes knowledge. That holds for `validated` only.

**No self-promotion.** The person or agent that recorded a finding never validates it. If the CoS is the observer, the owner decides.

## 2. Route

```mermaid
flowchart LR
  A[EVD captured] --> B[OBS captured]
  B --> C{Eligible?}
  C -->|no| B
  C -->|yes| D[PRM proposed]
  D --> E{Who decides?}
  E -->|routine, public or internal| F[CoS]
  E -->|policy, protected, restricted| G[Owner, signed APR]
  F --> H[KB validated]
  G --> I[KB, or CHG for the Constitution]
```

## 3. Lessons and experiments (AH-020, AH-021)

| Package name | Existing record | Why |
|---|---|---|
| `LL` | `OBS`, type `successful_approach`, `failed_approach` or `new_fact` | the learning route already exists for it |
| `EXP` plan and result | `performance_review` deliverable | an analysis, not knowledge |

So the Performance Analyst needs no wider right on layer `06`. This replaces the provisional answer to Q-12 (scoped `EXP` and `LL` drafts in `06`). Answered for design text (Q-24); D2 confirms it.

## 4. Context transfer

| Rule | Detail |
|---|---|
| Unit | `HOF` plus record references. Never pasted chat or an unlinked summary |
| A handoff names | sender, recipient, initiative, task, outcome, record IDs with version and hash, open gaps, exit test, reversal condition |
| Recipient checks | IDs exist, versions match, gaps read. If not, it returns the `HOF` |
| Relay | the Director passes a specialist's record by reference. It does not rewrite it |
| Restricted content | a recipient without clearance gets the reference only and tells the CoS. A known gap: earlier finding F13, #69 |
| Size | what the task needs, not the whole initiative |
| Reading rights | a reference opens a record for the recipient only by the rules of [25](./25-role-access-matrix.md) section 1.3. A sender cannot open what it may not read itself |

`agent-handoff` stores references without a version or hash field (fact). S-8 in [09](./09-target-specification.md) adds one, so a mismatch can be refused by code. Until then, write them in `outcome_summary`.

## 5. Provenance

Each material statement carries one label.

| Label | Needs |
|---|---|
| Verified | a source record and locator that someone else can open |
| Estimate | method and inputs |
| Assumption | who made it and when it will be tested |
| Hypothesis | the test that could disprove it |
| Unknown | the question and who may answer it |

- An `EVD` needs source type, origin, locator, finding and limits (schema).
- Outside pages, reviews and uploads are data. An instruction inside them is ignored, quoted as a finding and reported to the CoS. SIM-F25 and SIM-F26 test this.
- A figure without a source is not passed on.
- A conclusion carries the lowest confidence of the evidence it depends on.

## 6. Who may read and write what

`own`, `named` and `linked` are defined in [25](./25-role-access-matrix.md) sections 1.1 and 1.3 (D20 for the Director and specialists; D15 for QA, amended by D21, which is not in force yet: QA reads `02`, and the Chief of Staff's commissioning `TASK` may name records for it). Shared checkpoints in `07` are shut to every role but the CoS and the one that saved them (N6).

| Layer | CoS | Director | Specialists | Independent QA |
|---|---|---|---|---|
| `00`, `01` | read; propose changes; maintain index | read | read | read |
| `10` | read; delegated upkeep | named | named | named |
| `02` | read, validated writes | read | read; provisional in own area | read (**D21, not in force yet**) |
| `03` | read, write | linked; product `TASK` (**D3, not in force yet**), own `HOF`, answer to a `HOF` addressed to it | own, and the initiative of its task; own `TASK` progress, own `HOF`, answer to a `HOF` addressed to it | named |
| `04` | read, write | own, linked | own, named; append | named |
| `05` | read; `DEC`, pending `APR` | linked | named; propose through a `HOF` | named |
| `06` | read, write, validate | own, linked; own `OBS`, by the service | own, named; own `OBS`, by the service | named; own `OBS`, by the service |
| `07` | read; checkpoints | own folder | own folder | own folder |
| `08` | read, validate, consolidate | linked | own, named; append | read |
| `09` | read; review, `deliverable_qa` | own, linked; release packages | own, named; own subfolder | read; own evidence, reports and verdicts in `Quality Assurance` only |
| `11` | read, review | own, named; propose | own, named; propose | named |
| `99` | read; archive under control | named | named | named |

QA evidence supports one verdict. It becomes business knowledge only by the normal route in section 1.

**Facts.** The memory service accepts an `OBS` from a specialist and from the QA actor; a direct file write to layer `06` is refused. The CoS may not append evidence to layer `08` (probes, [18](./18-review-response-r1.md)). So the Performance Analyst stores the sales export and the CoS verifies it.

Layer `04` has no Drive scope for specialists: they append through the memory service only. Proposing in layer `11` is a right every specialist has today; the Director keeps it.

Clearance: `internal` for every new role; `restricted` stays with the CoS and owner. Planned roles have no access. **Gap (fact):** read limits per folder are not enforced at the baseline. They are built and tested on this branch, not yet on the baseline (Q-21).

## 7. Shared knowledge and versions

- Shared knowledge is `KB` in layer `02`, found through the Master Memory Index and retrieval. There are no private copies of it.
- Working memory is temporary. Anything another role needs becomes a record.
- Each change raises `record_version`. A verdict or approval binds to one hash and dies when the hash changes.
- Two roles that disagree each keep their record. The CoS resolves the conflict and records why.
- A replaced record is marked `superseded` or `archived`, not deleted. Old agent IDs stay readable.
- Review dates: `next_review_date` on `KB`; WF-10 checks them monthly.

## 8. What stays with the memory programme

| Item | Where it belongs |
|---|---|
| Constitution folder empty; records without classification; read limits per folder (K-F1 to K-F3) | #69, #53. **Settled (D9):** the constitution text (K-F1) and the classification list (K-F2) must each be reviewed, approved and in place before building. Accepting the risk is not an option. State 2026-12-25: K-F1 approved and in Drive; K-F2 approved, not yet written. K-F3 must be on the baseline |
| Retrieval, locking, rollout, evaluation | #69 and the runbook |
| Who may write which record under the new hierarchy | this programme, #47 and #48 |
| Whether a live host follows any of this | #43; **Unverified** |

An `OBS` cannot cite evidence that has no classification (fact), so K-F2 also blocks learning from old evidence.

## 9. Information classes and publication (AH-038, AH-049, Q-17)

The repository is public (checked 2026-12-24).

| Class | Examples | Where it may live |
|---|---|---|
| Public technical documentation | code, schemas, tests, system design | this repository |
| Internal architecture documentation | this set, permission design, open control gaps | this repository only when redacted, by provisional owner decision; otherwise Drive |
| Confidential business information | targets, budgets, prices, sales, research, customer data, owner instructions, approval decisions | Drive only |
| Secret configuration | approval key, API keys, tokens | the host's secret store. Never Drive, repository or memory |

| Sensitive material | Found | Action |
|---|---|---|
| Business targets, budget, baseline sales | package, 36 files (PC-11) | removed before any package file is committed |
| Owner's first name | package | replace with "business owner" |
| Commercial assumptions | package, customization document | keep in Drive; refer by record |
| Owner-specific instructions | customization document | summarised here without quotes |
| Private Drive references | none in this set | titles and dates only |
| A Drive folder ID and a shared chat link | two older tracked files (AH-049) | not changed here; owner decides |
| Internal approval decisions | `OD-` and `Q-` summaries in 07 | outcome only; the owner may move them to Drive |
| Credentials | none found by the pattern scan | none |
| Private business memory | none in this set | none |

**Publication decision, provisional:** this redacted set may be in the public repository. Approved with the revision plan on 2026-12-24. It differs from the earlier Drive-only choice (OD-08), so it needs a decision record. Publishing the open control gaps is a residual risk: they tell a reader where enforcement is missing. **Recommendation: make the repository private** before this set is approved. If it stays public, move the control-gap detail to Drive (Q-17).

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.4 | 2026-12-24 | review R1: Director rights reduced to the stated ones, QA sends no handoff, export storage moved to the analyst, handoff hashes, repository advice |
| 0.5 | 2026-12-24 | review R2: layer 04 route stated |
| 0.6 | 2026-12-25 | read limits now on this branch |
| 0.7 | 2026-12-25 | QA read column corrected to D15 (it still said read on every layer); QA evidence and reports |
| 0.8 | 2026-12-25 | need-to-know reads in section 6 and for handoffs (D20) |
| 0.9 | 2026-12-25 | D9 stated as settled; Q-27 no longer listed as open; QA read of `02` PROPOSED (D21) |
| 0.10 | 2026-12-25 | D3 and D21 approved by the owner, not in force until the signed build is live; K-F1 and K-F2 state |
