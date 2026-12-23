# Technical & Operational Guardrails

Owner: owner

## 1. Git & Repository Guardrails
- `main` represents the approved, stable technical configuration. Never commit directly to `main`.
- Use isolated branches (`feat/*`, `fix/*`, `docs/*`, `refactor/*`, `test/*`, `chore/*`, and `claude/*` for agent sessions) and Conventional Commits.
- **No remote `git push`**, no force pushes, no PR merges, and no repo setting changes without explicit owner approval.
- Never commit business memory, customer data, raw research, or credentials/tokens.

### Merge rules
Branches that receive merges (`main` and the default branch) must:
- require the status check `integrity-gate`;
- require a pull request with one approving review;
- refuse force pushes and deletion.

Only a repository administrator can switch these on, in GitHub settings. This file does not enforce them.

## 2. Google Drive Guardrails
- Never permanently delete material Google Drive files without owner approval.
- Never modify sharing permissions, transfer ownership, or make business documents public.
- Never overwrite protected documents (`01 - Business Constitution/`, approved `DEC-*` records). Propose changes via `11 - Staging and Review/` (`CHG-*`).
- Never replace entire spreadsheets where record-level updates suffice.
- Never claim memory was updated without verifying the write succeeded.

## 3. Business & Commercial Guardrails
- **Zero unauthorized spend:** No paid tools, APIs, subscriptions, or ad spend without explicit owner approval.
- **Zero unauthorized external actions:** No live Etsy/TpT listing edits, no public Reddit/Quora/Pinterest/social posts, and no customer communications without explicit owner approval.
- **Evidence integrity:** Never fabricate demand, search volumes, competitor sales, AI citations, or testimonials.
- **Educational integrity:** Never waive Science of Reading (SoR) or phonics accuracy for commercial speed.
