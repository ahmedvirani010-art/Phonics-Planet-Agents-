---
name: decision-proposal
version: 1.0.0
scope: shared
allowed_agents: [agent-chief-of-staff, agent-customer-intelligence, agent-product-innovation, agent-seo-marketplace, agent-aeo-brand-authority, agent-faceless-marketing]
---
# Skill: Decision Proposal

## Purpose & Scope
Prepare standardized `DEC-*` and `CHG-*` proposals for Chief of Staff review or Owner Approval Queue (`05 - Decisions and Approvals/`).

## Inputs
- Decision required, evidence refs (`EVD-*`, `KB-*`), alternatives, cost/effort estimates, risks, and delay impact.

## Outputs
- Schema-valid `decision.schema.json` (`DEC-*`) or `change-proposal.schema.json` (`CHG-*`) packet.

## Methodology
1. Populate all 8 mandatory Owner Approval fields (decision, justification/evidence, alternatives, recommendation, benefit, cost/effort, risks, delay impact).
2. For protected memory (`01 - Business Constitution/`), stage a `CHG-*` diff in `11 - Staging and Review/`.
3. Tag `OWNER ACTION REQUIRED` when Level 3 approval is needed; never treat silence as approval.
