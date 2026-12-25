# Agent Hierarchy Project — Source Material Register

**Review date:** 2026-12-24  
**Purpose:** Preserve the exact source inputs used to revise issues #40–#49. These are design/review inputs, not executable repository configuration and not owner approval of a hash-bound target specification.

## Source inputs received and inspected

| Input | Size | SHA-256 | Use |
|---|---:|---|---|
| `Phonics_Planet_11_Agents_Final.zip` | 95,193 bytes | `214259453de9e54eb8510cd42ab549af2b3d7ecaebf39e0b2350a545c4d8f2f5` | Proposed agent files; 11 role folders, 99 text files, 22 YAML files |
| `Agent changes.docx` | 12,415 bytes | `b37b2b91282bf626124277146945373110cd4d82bad80d15585743850dbfc963` | Owner customization note: five-stage flow and UFLI/deviation direction |
| `Phonics_Planet_Agent_Structure_Final_QA_Report.docx` | 56,026 bytes | `0a32acb465b2c516f22d84362ec7e323ab15ebd1ba4e252dc03d6a672e5eb162` | Static architecture and integration QA findings F-01 to F-11, canonical stage map, control design and acceptance tests |

## Package inventory

The ZIP contains these 11 role folders:

1. `chief-of-staff`
2. `product-director`
3. `opportunity-intelligence`
4. `customer-intelligence`
5. `instructional-intelligence`
6. `product-architect`
7. `independent-qa`
8. `seo-aeo-listing-optimizer`
9. `performance-analyst`
10. `development` — planned / Phase 2
11. `content-distribution` — planned / Phase 2

The static intake review found 9 roles marked active and 2 marked planned; 99 text files and 22 YAML files were present. Package-local YAML parsing, unique workflow IDs and internal reporting references passed the static checks described in the QA report. This does not mean the roles pass the repository registry, permission, workflow or runtime checks.

## Owner customization captured

- Stage 1 commercial and build-time triage by Opportunity Intelligence.
- Stage 2 targeted customer pain and competitor-review gap brief only for Stage 1 winners.
- Stage 3A instructional design, including UFLI sequence mapping, followed by Stage 3B Product Architect.
- Stage 4 independent QA before CoS implementation decision and Owner Approval Inbox.
- Stage 5 SEO/AEO/listing drafting using the Stage 2 pain language.
- UFLI deviations must be made explicit in QA evidence and routed for owner decision where required.

The source note says “University of Florida Learning Institute”; use the approved canonical UFLI institution name in the target specification and QA evidence. Do not imply endorsement, certification or affiliation.

## Repository baseline and programme status

- Canonical implementation baseline: `feat/cos-baseline` @ `0bd0561a59e27a11f00c0d215df3539a2c4b9c2e`.
- Discovery documentation branch: `claude/elegant-tesla-a0tgu9` @ `b50a83febd65af385fc345437b38d18ce3218b32` at the time of this register.
- The discovery branch is not the implementation baseline and its material is not merged by this register.
- Issues #40–#49 remain open. This register does not approve the target hierarchy, authorize a migration, or authorize code, permission or Drive changes.
- #41 evidence and #42 live-corpus work are reused; their independent review and residual high findings remain open.
- #43 live model-host behaviour remains unverified because no host execution evidence was available.
- #69 remains the owner of residual System Integrity findings; hierarchy work must link to it rather than recreate that remediation.

## Important file-handling status

The three original binary files were received and inspected as attachments in the working session. This register records their hashes and contents but **does not itself store the ZIP/DOCX binaries in GitHub**. Before a future implementation agent relies on repository-local source files, upload the originals to:

`governance/proposals/agent-hierarchy/source-materials/`

Then verify the uploaded SHA-256 values against this register. Do not copy the ZIP directly over `agents/`; use it as a target input only after #46 has approved the exact role specification and migration map.

## Addendum, 2026-12-25: files received again

| Input | Size | SHA-256 | Against the table above |
|---|---:|---|---|
| Package ZIP | 95,193 bytes | `214259453de9e54eb8510cd42ab549af2b3d7ecaebf39e0b2350a545c4d8f2f5` | same |
| Final QA Report | 56,026 bytes | `0a32acb465b2c516f22d84362ec7e323ab15ebd1ba4e252dc03d6a672e5eb162` | same |
| `Agent changes.docx` | 14,363 bytes | `d0a35d186a4453487f596e44e5540dbfe1712468915018311a4b18969d99cb00` | **different** (AH-095) |
| `Revised PRD.docx` | 58,628 bytes | `fcc634391dbec2dc7f158a03ab015c48cb81f8c568f6df7f8246c1f43d9d4ad3` | new; text in [27](../27-agent-hierarchy-prd-v2.md) |

The upload instruction above is withdrawn: this repository is public and the package and note hold business figures. The originals stay with the owner.
