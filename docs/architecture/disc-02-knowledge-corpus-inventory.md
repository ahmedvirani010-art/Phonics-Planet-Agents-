# DISC-02: live knowledge-corpus inventory (issue #42)

Read-only audit of the `Phonics Planet OS` Drive on 2026-12-22. It extends the [MEM-01 inventory](./mem-01-current-state-inventory.md). This page holds counts, record IDs and findings only. The file-level register stays outside GitHub.

## 1. Approval and method

- The owner approved a read-only recursive audit (metadata plus records) in the working session, 2026-12-22, and confirmed
  it on 2026-12-23. Evidence: section 9.
- Calls used: Drive search, file read and permission read. No write, move, rename, share or delete call.
- Listing: `ancestors` query from the root, every page followed. 285 rows, 8 repeated across page edges, 277 unique items. All folders without a listed child were re-queried and are empty.
- Records opened: 77 JSON records (35 business and index records, 42 audit logs).
- Not opened: customer-intelligence datasets (possible customer data), legacy and imported content, standalone HTML pages, PDFs, office documents, working-memory notes.
- Checks: `ValidationService.check_record`, plus a throwaway script for references, counters and hashes. No new validator or service.
- Code base: `0c3e14c` (PR #61 tip), which lacks 5 commits on `main` (#62).

## 2. Coverage

Root: 13 layer folders and 12 files. Total: 71 folders, 206 files.

| Layer | Folders (incl. itself) | Files | Empty folders | Files opened |
|---|---|---|---|---|
| 00 - Master Index and Context | 1 | 2 | 0 | 2 |
| 01 - Business Constitution | 1 | 0 | 1 | 0 |
| 02 - Shared Business Knowledge | 16 | 70 | 3 | 0 |
| 03 - Active Initiatives | 5 | 13 | 3 | 13 |
| 04 - Episodic Memory | 4 | 3 | 2 | 1 |
| 05 - Decisions and Approvals | 5 | 5 | 1 | 4 |
| 06 - Performance and Learning | 6 | 0 | 5 | 0 |
| 07 - Agent Working Memory | 10 | 3 | 7 | 2 |
| 08 - Research and Evidence | 4 | 3 | 2 | 3 |
| 09 - Business Deliverables | 11 | 43 | 0 | 9 |
| 10 - Governance | 2 | 42 | 0 | 42 |
| 11 - Staging and Review | 4 | 3 | 1 | 1 |
| 99 - Archive | 2 | 7 | 0 | 0 |

Direct child counts for root and all 13 layers match the MEM-01 snapshot. The only difference is depth: MEM-01 did not walk below the layers.

Limits: items trashed or not visible to the connected account are not listed. File content was not compared, because the listing gives no checksum.

## 3. Source-of-truth and domain register

Authority follows the `AGENTS.md` precedence list. No record or index entry carries a retention rule.

| Domain | Kind | Location | Steward | Classification | Version / freshness | Approval state |
|---|---|---|---|---|---|---|
| Constitution | Source | 01 | Owner | None | None | **Empty layer** |
| Index and ID register | Source (pointers) | 00 | Chief of Staff | None | Index 2026-12-20, register 2026-12-14 | Not stated |
| Customer intelligence | Source dataset, plus exports | 02 | Customer Intelligence | `access_classification` (non-taxonomy) | Review due 2027-01-13 | Provisional, not released |
| Legacy and imported | Imported source | 02, 09, 99 (105 files) | Named per index entry; none for 99 | Non-taxonomy or none | No version or review date | Captured only |
| Initiative, tasks, handoffs | Working records | 03 | Chief of Staff and specialists | None | v1, 2026-12-14 | Pending owner |
| Episodic | Working log | 04 | Chief of Staff | None | 2026-12-14 | Not required |
| Decisions, approvals | Approval records | 05 | Owner | None | v1 | `DEC-000002` approved; `DEC-000001`, `APR-000001` pending |
| Working memory, checkpoints | Derived or working | 07 | Per agent | None | Mixed | Not authoritative |
| Evidence | Source evidence | 08 | Customer Intelligence | None | v1, 2026-12-14 | Pending owner |
| Specs, listings, marketing, QA | Drafts and deliverables | 09 | Per specialist; QA skill | None | v1 | Drafts; QA pass |
| Audit log | Record of actions | 10 | Governance service | None | Ends 2026-12-14 | n/a |
| Performance and learning | Observations | 06 | Chief of Staff | None | Empty | None |
| Archive | Superseded records | 99 | Owner | None (see legacy) | Not opened | Captured only |
| Staging | Proposals and exploratory | 11 | Chief of Staff | None | 2026-12-14 or later | Proposed |

GitHub documents and schemas are technical definitions, not business sources. No compiled wiki or knowledge-graph folder exists in the listing, so there is no derived semantic memory on Drive.

## 4. Agent access and proven use

Three different things:

1. **Permitted** by `governance/permission-contract.yaml`.
2. **Tested** in this repository (30 security tests pass).
3. **Observed** in the 42 audit events (all dated 2026-12-14).

| Agent | Contract | Tool scope (`TOOLS.yaml`) | Observed writes by layer | Observed reads |
|---|---|---|---|---|
| Chief of Staff | All 13 layers | Whole Drive | 00, 03, 05, 07, 11 | 2 (00, 11) |
| Customer Intelligence | Specialist row | All paths exist | 03, 08 | None |
| Product Innovation | Specialist row | 1 path missing | 03, 09 | None |
| SEO and Marketplace | Specialist row | 2 paths missing | 03, 09 | None |
| AEO and Brand Authority | Specialist row | 3 paths missing | 03, 09 | None |
| Faceless Marketing | Specialist row | 2 paths missing | 03, 09 | None |
| Educational QA skill | No row | No file | 09 | None |
| Owner or `owner` identity | Full | n/a | 07, 11 | 1 (11) |

Tests cover: owner spoofing in retrieval (`test_caller_cannot_spoof_owner_via_request_agent_id`), protected-layer and working-memory write isolation (`test_security_3_unauthorized_drive_layer_and_working_memory_isolation`), unclassified legacy records (`test_unclassified_legacy_kb_record_fails_closed`). No test proves any agent retrieves any particular source.

**Retrieval by specialists is not demonstrated.** Runtime tracing belongs to #43.

Drive sharing: the root has one permission (owner), and no item below it is link, domain or public visible. Drive does not separate agents; only repository code does.

## 5. Findings

| ID | Severity | Finding | Route |
|---|---|---|---|
| F1 | High | Constitution layer is empty, though it ranks second in precedence | Owner |
| F2 | High | None of the 35 business records has `classification`. `get_record` treats unclassified records outside knowledge and protected layers as `internal`; retrieval has defaults only for initiative, task and episodic | #53, #54 |
| F3 | High | `GovernanceService.authorize` has no per-layer or per-folder read check. Contract read limits, including own-folder working memory, are not enforced there | #26 |
| F4 | High | 8 `TOOLS.yaml` scope paths do not exist on Drive (4 agents) | #26 |
| F5 | High | AEO working-memory path in policy uses `&`; the Drive folder uses `and`. A write to the real folder would be denied | #26 |
| F6 | Medium | 12 index entries use `access_classification` with non-taxonomy values and non-`KB-000000` IDs | #53 |
| F7 | Medium | `KB-STAGE2-CONSOLIDATED` is cited by 22 records and is not registered | #29 |
| F8 | Medium | `INIT-000002` is cited by 3 records and does not exist | #29 |
| F9 | Medium | 12 deliverable filenames cited by tasks and handoffs are not on Drive | #29 |
| F10 | Medium | ID register: next `CHG` is 1 although `CHG-000002` exists; no `AUD` or `LIST` sequence | #29 |
| F11 | Medium | Index folder tree omits 6 subfolders (layers 07, 10, 11, 99) | #29 |
| F12 | Medium | Index lists agent folders and roles that do not match the repository roster | #27 |
| F13 | Medium | 5 audit events from test runs are attributed to `owner`; their target `CHG-999999` and its checkpoint are gone | Owner |
| F14 | Low | `AUD-000001` is absent from the audit sequence | Owner |
| F15 | Low | Test record `CHG-999901` is gone; its audit events and checkpoint remain | Owner |
| F16 | Low | Index points to `CONTEXT_INDEX.md`, which is not in this repository | #29 |
| F17 | Low | `QA-000002` to `QA-000004` fail the schema on this code base and pass on `main` | #62 |
| F18 | Low | Checkpoint named 2026-12-20 carries `updated_at` 2026-12-14 | #29 |
| F19 | Low | Repeated filenames across legacy kits; content not compared | #29 |
| F20 | Time-bound | `APR-000001` is pending with a placeholder approver and expires 2026-12-28 | Owner |

Passed: 21 of 24 schema-checkable records validate on this code base (24 of 24 with `main` for the QA type). All 5 approval and QA content hashes match their targets (`canonical_content_hash` from `main`). The one denied audit event (`AUD-000031`) blocked a non-owner investment approval. No record is past a review date.

Capability gaps: no schema for opportunity, product, listing, AEO, marketing, executive packet, daily log, audit, index or register records. Orphan and supersession checks exist only for wiki and graph data, which Drive does not yet hold.

## 6. Acceptance criteria

| Criterion | Result |
|---|---|
| Top-level snapshot reused and differences explained | PASS |
| Every accessible nested folder accounted for or limitation recorded | PASS |
| Access distinguished from proven retrieval | PASS |
| Source distinguished from derived memory | PASS |
| No Drive write, migration, rename or deletion | PASS |
| No service, schema or validator rebuilt | PASS |
| Owner approval and read-only method evidenced | PASS (section 1) |
| Independent reviewer and signed QA report | **BLOCKED** (needs a person who did not write or commission this) |

## 7. Owner questions

1. Where is the Business Constitution? Should it be added to layer 01?
2. Approve or let lapse `APR-000001` before 2026-12-28?
3. Did you run the 02:09 UTC test actions logged as `owner`?
4. Which classification applies to customer datasets and legacy imports (#53)?
5. Should specialists be blocked from reading each other's working memory?
6. How long must audit logs, checkpoints and legacy imports be kept?
7. Who reviews this inventory independently?

## 8. Recheck, 2026-12-23

Code only, at `9b27883`. Drive was not audited again, so sections 2-5 are as of 2026-12-22.

| Finding | Status |
|---|---|
| F1 empty Constitution layer | not rechecked |
| F2 unclassified records | code still defaults unclassified non-knowledge, non-protected records to the layer default or `internal` |
| F5 AEO folder spelling | fixed in code |
| F3 no per-layer read check | still holds on reading `authorize` |
| F4, F17 | not retested |
| Section 4 QA skill "No row" | changed: the contract has `qa_skill` rows at `9b27883` |
| F20 `APR-000001` | still `pending` on Drive; expires 2026-12-28 |
| Others | not rechecked |

The "Route" column cites #26, #27 and #29. All three are closed; open items need new issues.
It also cites #53, #54 and #62. They were closed as duplicates on 2026-12-23 and #69 now tracks them.

## 9. Completeness review, 2026-12-23

Checked against Drive again, read only (search, metadata and revision calls). Code checked at `0bd0561`.

**Approval.** The 2026-12-22 session asked whether a recursive read-only audit was approved, and how deep. The owner chose
"Metadata + records" (16:11:38 UTC), then approved the plan (16:12:35 UTC). A denied first plan prompt came just before
(16:12:26 UTC). The owner confirmed the approval again on 2026-12-23 (10:24:57 UTC).

**Inventory.** A fresh listing returned 277 unique items: 71 folders and 206 files, with the same count in every layer and the
same empty folders. No item has an unlisted parent. No visible item was created or modified on or after 2026-12-22. A
deletion or move would not show in that test; the equal counts make one unlikely.

**Metadata inspection and content inspection are different.** Metadata covers 277 of 277 items. Content covers 77 of 206 files.

| Not opened | Files | Exclusion |
|---|---|---|
| Legacy and imported, layers 02, 09, 99 | 105 | disclosed |
| Customer-intelligence datasets (one more is counted as legacy) | 4 | disclosed |
| Competitor benchmarks, layer 02 | 2 | imported, per the index; not named in section 1 |
| Root HTML pages | 12 | disclosed. One was read on 2026-12-23 for #41 |
| PDF, office and working-memory notes, layers 04, 05, 07, 11 | 6 | disclosed |
| **Total** | **129** | |

**Steward, classification and retention.** Fields present in the 35 non-audit records:

| Field | Present | Missing |
|---|---|---|
| Named owner | 29 | 6 |
| Creator | 31 | 4 |
| Status | 30 | 5 |
| Record version | 32 | 3 |
| Updated date | 31 | 4 |
| Classification of the record itself | 0 | 35 |
| Review date of the record itself | 0 | 35 |
| Expiry date | 1 | 34 |
| Retention rule | 0 | 35 |

For the 129 unopened files the only steward evidence is the master index: 104 files fall under an index entry with a
responsible agent; 25 do not (12 root pages, 7 archive, 2 each in layers 04 and 11, 1 each in 05 and 07).
Only 4 of the 12 index entries have a review date.

[ADR-0001](./adr-0001-memory-architecture.md) sets a lifecycle per memory category, and leaves the clean-up policy to the
owner. It covers working memory, initiative state and long-term memory. It sets no period for audit logs, deliverables,
staging or legacy imports. No steward, classification or period was inferred here.

**Findings retested at `0bd0561`**

| Finding | Status |
|---|---|
| F1 | layer still empty. Governance documents exist elsewhere in Drive, outside this folder tree (#41 comment, question 5) |
| F2 | still 0 of 35 |
| F4 | **fixed in code**: every specialist scope path now exists on Drive |
| F5 | **fixed in code** |
| F7 | confirmed: 22 records |
| F8 | confirmed: 3 records, one of them an audit event |
| F17 | **fixed in code**: the schema now has the review type |

F1, F2 and F3 are high and open. Closing #42 needs them resolved or accepted in writing by the owner.
