---
name: approval-verification
version: 1.0.0
scope: shared
allowed_agents: [agent-chief-of-staff, agent-customer-intelligence, agent-product-innovation, agent-seo-marketplace, agent-aeo-brand-authority, agent-faceless-marketing]
---
# Skill: Approval Verification

## Purpose & Scope
Verify that an `APR-*` record exists, is `approved` by the required authority (`owner` for Level 3), matches the exact action scope, matches `target_record_version`, and has not expired.

## Inputs
- `approval_id` (`APR-*`), `target_record_id`, `target_version`, `required_scope`

## Outputs
- Verified `approval.schema.json` record or `GovernanceViolationError` (`OWNER ACTION REQUIRED`).

## Strict Boundaries
- An owner approval without a valid owner signature is no approval. Never create, edit or sign one; ask the owner.
- Draft approval (`draft_preparation`) never authorizes `live_listing_publish`, `external_communication`, or `expenditure`.
- Stale approvals (`target_record_version` mismatch) must be rejected and re-requested.
