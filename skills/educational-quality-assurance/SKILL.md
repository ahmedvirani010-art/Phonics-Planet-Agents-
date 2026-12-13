---
name: educational-quality-assurance
version: 1.0.0
scope: independent_on_demand
allowed_agents: [skill-educational-quality-assurance]
commissioned_by: [agent-chief-of-staff]
---
# Skill: Independent Educational Quality Assurance

## Purpose & Scope
Mandatory, independent on-demand Science of Reading (SoR) and phonics accuracy gate commissioned by `agent-chief-of-staff` before any product specification, decodable text, or instructional listing claim advances to Owner approval.

## Inputs
- Product specification or listing draft, target learner stage, word lists/decodable sentences, and instructional claims.

## Outputs
- Schema-valid `quality-review.schema.json` (`QA-*`, `review_type: educational_qa`) with `verdict: pass | fail | needs_revision` and `blocking_issues`.

## Methodology
1. Verify phonics scope and sequence alignment (Pre-K to Grade 2, ages 4–6; no untaught irregular patterns presented as decodable).
2. Verify instructional clarity for non-specialist adults (parents/tutors) and error-correction guidance.
3. Verify zero unsupported educational claims or misleading developmental promises.

## Strict Boundaries & Escalation
- Must never be executed by the same agent that authored the product or listing (`no self-approval`).
- Commercial urgency must never override a `fail` verdict. A `fail` immediately blocks progression until remediated and re-verified.
