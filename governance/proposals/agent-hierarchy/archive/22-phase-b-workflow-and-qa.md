# 22 — Phase B: workflow and QA

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 1.0 |
| Revision date | 2026-12-25 |
| Status | Draft design. NOT APPROVED, NOT IMPLEMENTED |
| Sources | [09](./09-target-specification.md) and [11](./11-workflow-operating-model.md) version 0.7; repository code at `0bd0561`; scratch run in [23](./23-phase-b-migration-and-tests.md) |
| Depends on | [21](./21-phase-b-registry-and-permissions.md) |
| Unresolved | Q-15 (edition and date), Q-30 |

Index: [00](./00-master-index.md). Covers task B5 of 06. Issue #47. "Tried" has the meaning given in 21.

## 1. Two pipeline files

| File | Stages | Valid when |
|---|---|---|
| `product-lifecycle-phase-1.yaml` in `workflows/` | 25, without stage 8 | after C6 |
| `product-lifecycle-phase-2.yaml` in `workflows/` | 26, with stage 8 | after Content Distribution becomes active |
| `workflows/end-to-end-product-pipeline.yaml` | today's 13 | until C6; then `deprecated` |

**Why two (AH-078).** Code refuses a stage whose owner is not active, even an optional stage. One file with an optional stage 8 would therefore not load in Phase 1. Tried: Phase 1 is valid at M4; Phase 2 is refused at M4 and valid once the role is active.

## 2. Stage graph

The 13 current IDs are kept. "After" is the stage that must be complete first.

| Label in 11 | Stage ID | Owner | After | On failure |
|---|---|---|---|---|
| 1 | `0_commercial_screening` | `agent-opportunity-intelligence` | - | - |
| 1 gate | `0g_screening_decision` | `agent-product-director` | 1 | - |
| 1 stop | `0s_stop_confirmation` (optional) | `agent-chief-of-staff` | 1 gate | - |
| 2 | `1_customer_research` | `agent-customer-intelligence` | 1 gate | - |
| 2b | `2_opportunity_assessment` | `agent-opportunity-intelligence` | 2 | - |
| 2 gate | `3_commercial_validation` | `agent-chief-of-staff` | 2b | - |
| 3A | `3a_instructional_design` | `agent-instructional-intelligence` | 2 gate | - |
| 3B | `4_product_specification` | `agent-product-architect` | 3A | - |
| 4 | `5_independent_educational_qa` | `agent-independent-qa` | 3B | to 3B |
| 4 gate | `5g_build_decision` | `agent-chief-of-staff` | 4 | to 3B |
| 4 approval | `5h_owner_specification_approval` | `owner` | 4 gate | - |
| 5 | `6_seo_assessment` | `agent-seo-aeo-listing-optimizer` | 4 approval | - |
| 5, AEO part | `7_aeo_assessment` (optional) | `agent-seo-aeo-listing-optimizer` | 4 approval | - |
| 5b | `6b_product_build` | `owner` | 4 approval | - |
| 5b-M | `6c_file_manifest` | `agent-product-architect` | 5b | - |
| 5c | `6d_final_file_qa` | `agent-independent-qa` | 5b-M | to 5b |
| 5d | `6e_listing_finalisation` | `agent-seo-aeo-listing-optimizer` | 5, 5c; the AEO part if it ran | - |
| 8 | `8_marketing_preparation` (Phase 2 file only) | `agent-content-distribution` | 5d | - |
| 8b | `8b_gtm_educational_claim_qa` | `agent-independent-qa` | 5d, or 8 in Phase 2 | to the stage at fault |
| 8b-P | `8bp_package_assembly` | `agent-product-director` | 8b | - |
| 8b-R | `8br_package_acceptance_qa` | `agent-independent-qa` | 8b-P | to 8b-P |
| 8c | `8c_cos_deliverable_qa` | `agent-chief-of-staff` | 8b-R | to the author |
| 9 | `9_owner_approval` | `owner` | 4, 8b, 8c | - |
| 10 | `10_authorized_implementation` | `agent-chief-of-staff` | 9 | stop; owner action |
| 11 | `11_performance_review` | `agent-performance-analyst` | 10 | - |
| 11 gate | `11g_review_validation` | `agent-chief-of-staff` | 11 | - |

11 counts search and AEO as one stage; code keeps its two IDs. That is why 11 lists 25 stages including stage 8, while the Phase 1 file has 25 without it.

If QA finds a teaching error at stage 4, the return goes to 3B in code. The CoS then sends the blueprint part back to 3A by task, because code allows one route per stage.

A "-" in the last column means that code has no route. The return named in 11 then goes by task, for example 4 approval back to 4 gate, or 2 gate back to 2 or 2b.

**Stage names (AH-077).** Code treats a stage ID that contains words such as "release", "post", "upload" or "implementation" as an outside action, and requires owner approval before it. The names above avoid them for inside work.

## 3. Gates

A **runtime** gate is checked by code from stored records. A **manual** gate is judged by its owner.

| Stage | Runtime proof | Tried |
|---|---|---|
| 4 | a current pass for `educational_qa`, `curriculum_alignment_qa` and `specification_qa` on every `SPEC` | rule tried |
| 4 gate | the same, and, for each `ufli_deviations` entry, an owner-approved `DEC` that names this `SPEC`, version and hash, and covers the entry (G-3; 09 section 6.1.1) | binding tried; finding the `DEC` without `decision_ref` **not tried** |
| 4 approval | a signed `APR` for the enforcer action `commit_product_investment`, bound to the `SPEC` hash | action exists; stage not run |
| 5c | a current pass for `final_file_qa` on the manifest | rule tried |
| 8b | a current pass for `gtm_claim_qa` on every `LIST`, `AEO` and `MKT`, whatever its author declares (G-2) | rule tried |
| 8b-R | a current pass for `release_acceptance_qa` on the package | rule tried |
| 8c | a current `deliverable_qa` by the CoS on the package, and a complete contents list (G-4) | rule tried |
| 9, 10 | as today | unchanged code |

**Verdict lock (G-10).** A gate reads only issued verdicts. An issued one cannot be edited. If a later verdict covers the same unchanged target, it counts only when the CoS commissioned it and it names the earlier one. **Built under #69, not here.** On the branch, not on the baseline ([23](./23-phase-b-migration-and-tests.md) section 4.2).

"Current" means the verdict names the stored version and hash. A verdict of the old QA skill counts only for `educational_qa` and `gtm_claim_qa`, only if dated before the switch, and only if its hash still matches (G-8). The switch date is written into the profile file in C6. The old actor cannot write after the switch, so it cannot backdate a new verdict. Tried.

The other 16 stages of the Phase 1 file have manual gates.

**Gate rules by pipeline.** A small new file, `pipeline_profiles.py` in `core/`, holds the required gates, owners and order for the current and the target pipeline. The engine, the validator, the runner and the write policy read it. An unknown pipeline ID gets the strict target set. Sixteen damaged versions of the Phase 1 file were tried, among them each new gate removed, the Director as QA owner, and the build placed before specification approval. All were refused.

**Order matters:** the profile must be an ordered list. A first scratch version used an unordered set and gave a different error text from run to run.

**Completion (G-1).** After C6 an initiative can be completed only with a specification, a manifest, a listing and a release package, all with their QA. An initiative left open from the old pipeline needs the missing checks first. There is no exception.

**Release contents (AH-081, AH-087).** The package lists its records in `bound_refs`: ID, version, hash. 8c and completion check:

| Rule | Tried |
|---|---|
| exactly one current package per initiative | yes |
| every current specification, manifest, `LIST`, `AEO` and `MKT` of the initiative is listed | yes |
| every listed record exists, is not archived, and has the listed version and hash | yes |
| an archived record is left out, and needs no QA | yes |

A draft that nobody archived still blocks the release. That is wanted: someone must finish or archive it. Only the author or the CoS can archive a record, and a package without a listing, manifest or specification is refused, so archiving cannot remove a needed check.

## 4. Schemas

New fields are optional and new values are additions. All sample records of today still validate. Tried.

| Item | Schema file | Rule |
|---|---|---|
| S-1 | `schemas/_base.schema.json` | nine new IDs; old IDs stay |
| S-2 | `schemas/deliverable.schema.json` | three new types |
| S-3 | `schemas/quality-review.schema.json` | four new review types; version and hash required |
| S-4 | same | stages `final_files`, `release_package` |
| S-5 | same | `ufli_deviations`: every field of 09 section 6.1.1. Required, may be empty, for `curriculum_alignment_qa`. `defects`: `severity` (`S1` to `S4`, as in 11 section 5.2; the scratch copy used `critical` for the first), `summary`, `location` |
| S-6 | `schemas/deliverable.schema.json` | `files`: `name`, `version`, `sha256`, `page_count`, `computed_by`, `proof_ref`. Required for a manifest |
| S-7 | `schemas/task.schema.json` | `reviewer`, `input_refs`, `exclusions`, `due_date`, `reason` |
| S-8 | `schemas/agent-handoff.schema.json`, `schemas/deliverable.schema.json`, `schemas/decision.schema.json` | `bound_refs`: `record_id`, `version`, `content_hash`. Optional in the schemas; code demands it for the package and for a deviation decision |
| S-9 | `schemas/quality-review.schema.json`; gate code | verdict `blocked` with a reason; every gate treats any verdict but `pass` as closed |

`decision_ref` is optional in the schema, so QA can record a deviation before the owner decides. The 4 gate then stays closed until the `DEC` exists. The verdict is locked by then (G-10): the gate finds the `DEC` through its `bound_refs`, and nobody adds `decision_ref` later. A new `SPEC` version needs a new decision, because the old one names the old hash.

## 5. UFLI naming (Q-15)

**Owner's answer, 2026-12-24:** a factual mention is allowed. Design: QA-5 checks four things on any record that names UFLI (09 section 7.1).

| Check | Fails if |
|---|---|
| Factual | the text suggests partnership, endorsement or official status |
| Note | the no-affiliation note is missing |
| Place | the name is in a listing title or tag. The customization document forbids it; the owner has not changed that |
| Approval | the owner has not approved this mention in this record version |

The approval can be the stage 9 `APR`, if the package lists the mention. **The edition and date are still missing.** 11 requires them before stage 3A starts and for QA-2. A verdict is `pass`, `fail` or `needs_revision`; there is no conditional pass in the schema. So the target pipeline cannot take its first product past the 2 gate until you supply them.

## 6. Pause, resume and rework (G-6)

**Fact.** The runner goes through all stages in one pass, saves checkpoints and never reads them. It names a failure route but does not follow it.

**Design. Not tried.**

| Step | Rule |
|---|---|
| Start | the runner reads the stored records of the initiative, not the checkpoint, to decide which stages are done |
| Done means | the outputs exist, and every runtime gate up to that stage passes again now |
| Checkpoint | shows where a run stopped; never proof |
| Waiting | a stage with an outside actor (build, approval, exports) returns "waiting" and ends the run cleanly |
| Failure | the run returns the stage named in `on_fail` and marks later outputs as not usable until their QA is renewed |
| Rounds | after two returns for the same defect, the CoS decides |

Until this is built, people start each stage by hand, as 11 section 1.1 says.

## 7. What stays manual in Phase 1

| Step | By |
|---|---|
| Screening decision and its reason | Director |
| Commercial judgement | CoS |
| Building files, hash list, page images, test print | owner |
| Etsy exports | owner |
| Stage 10 publishing in Etsy | owner, after the `APR` |
| Visual brief: no person on camera, no child image | Independent QA, by reading |

The file-hash script in 06 step C4 only lists name, size, page count and SHA-256 of local files. It reads nothing from Drive and writes one text file. **Not written.**

## 8. Code drift since this design

**Fact.** On 2026-12-25 the four code commits of `claude/stoic-einstein-7lpakf` (`ec4247a`) and the read limits of `claude/sys-69-read-limits` (`12c61d7`) were merged into this branch, `claude/youthful-bohr-ewc15h`, under #69. They are **not** on `feat/cos-baseline`. Phase C must be tried again on top of them.

| Behaviour in the code | Settled as | Left for Phase C |
|---|---|---|
| `opportunity_assessment` is stored under `Product Specifications` | the design keeps its own folder. Sharing it would let the Opportunity role write specifications, against P-4 | change one row of the folder table |
| Folder table has no row for `customer_research` or the three new types | correct today: research is saved as `EVD`, and no current role may write the type | add four rows with P-4 |
| Task field `deliverable_type` must fit the assignee; the assignee may not change its brief | compatible with P-1 and S-7 | the Director may set it at creation only (D3) |
| Severity `S1` to `S4` | the design now uses it (11 section 5.2) | `defects` uses the same values |
| Runner resumes from saved records; `required_records` per stage | G-6 is partly built | each new stage names its `required_records` |
| Only the CoS or owner completes a task; level 3 work needs a signed approval | compatible | retest |
| Owner approvals are checked with a public key | **every approval is refused until the key file is added** | owner adds the key before the baseline merge |
| Host reviewer file `.claude/agents/independent-qa-reviewer.md` | a helper. Not the registered Independent QA agent and not the #45 reviewer | keep it outside the registry |

**Verdict rewriting (AH-096).** Probe of 2026-12-25 on this branch at `bfcf597`: the QA actor changed its own issued `fail` to `pass` through the memory service, and so did the owner. The Chief of Staff was refused. Reported to #69; no code was changed. A second probe the same day, on `0bd0561` and `286d356`: both cases repeat on both, and QA could also file a new `pass` on the same unchanged target without naming the `fail` (AH-103).

**Pull request #35.** The only text conflict is one line in `schemas/schema-versions.yaml`. With that line settled, the trial copy passed the validator, lint and 1,321 tests (1 skipped; `test_integrity_gate.py` not run). Details: [24](./24-issue-progress-register.md) section 4.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-24 | first version |
| 0.2 | 2026-12-24 | matched to version 0.6; severity names corrected; title and tag rule |
| 0.3 | 2026-12-24 | deviation decision bound to the specification; old verdicts limited; package contents tried |
| 0.4 | 2026-12-24 | UFLI field list; code drift recorded |
| 0.5 | 2026-12-25 | S-9 |
| 0.6 | 2026-12-25 | section 8 settled after the code was merged into this branch |
| 0.7 | 2026-12-25 | verdict lock; #35 trial result |
| 0.8 | 2026-12-25 | G-10 owner; second verdict probe |
| 0.9 | 2026-12-25 | G-3 finds the decision by `bound_refs`; `decision_ref` never filled after issue |
| 1.0 | 2026-12-25 | G-10 state |
