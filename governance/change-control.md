# Technical Change Control Policy

Owner: owner

## 1. Change Classifications
| Category | Examples | Approving Authority |
| :--- | :--- | :--- |
| **Routine** | Documentation fixes, unit tests, non-functional formatting | Delegated (Technical Agent / CoS) |
| **Controlled** | Skill updates, helper scripts, workflow refinements, backward-compatible schema additions | Chief of Staff (`agent-chief-of-staff`) |
| **Material** | Agent authority changes, memory architecture changes, breaking schema changes, new integrations, security/permission changes | **Business Owner (`OWNER ACTION REQUIRED`)** |

> [!IMPORTANT]
> Regardless of internal classification, **all remote Git pushes, PR merges to `main`, default branch changes, branch protection changes, and visibility changes require explicit Owner approval**.

## 2. Material Change Proposal Requirements
Every material technical change must document:
1. Existing functionality & identified problem
2. Proposed improvement & affected files/agents
3. Expected business benefit & technical dependencies
4. Risks, limitations & validation results
5. Backward compatibility assessment & rollback procedure

## 3. Schema Versioning & Migration Rules
- All schemas follow Semantic Versioning (`MAJOR.MINOR.PATCH`).
- Breaking (`MAJOR`) schema changes require an impact assessment, migration plan, recoverable Drive backup, and Owner approval. Live Google Drive records are **never** auto-migrated merely because a schema version changed.
