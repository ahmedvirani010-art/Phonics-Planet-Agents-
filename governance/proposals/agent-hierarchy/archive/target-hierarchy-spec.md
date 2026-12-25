# Target Hierarchy Specification (draft for #46)

> **SUPERSEDED 2026-12-24. History only.** It proposed one new agent. The current draft is [09](./09-target-specification.md); see the [decision pack](./decision-pack.md). Do not approve this file.

**Owner:** business owner.

**PROPOSED. NOT APPROVED. NOT IMPLEMENTED.** Version 0.2.1, 2026-12-23. Code baseline: `claude/sys-11-integrity-gaps` @ `9b27883` (unmerged).
Source: the owner's "Target Organisation" sent on 2026-12-23. That source calls itself a proposed structure, not the deployed registry.
The mapping of its functions to agents and skills (section 2) is this draft's recommendation, not the owner's statement.
**Approving this file's hash approves the structure, the mapping and the scope below.** See the [decision pack](./decision-pack.md).
Findings `F1`-`F21` are in the [delta register](./delta-register.md).

## 1. Structure

```text
owner                                   Project Owner: direction, final approvals, priorities
└── agent-chief-of-staff                coordination, delegation, oversight, accountability
    └── agent-product-director          NEW: lifecycle, execution, stage gates, specialist coordination
        ├── agent-customer-intelligence
        ├── agent-product-innovation
        ├── agent-seo-marketplace
        ├── agent-aeo-brand-authority
        └── agent-faceless-marketing

skill-educational-quality-assurance     independent; commissioned by CoS, outside the Director's line
```

No Transformation Agent.

## 2. The ten functions

| # | Function | Held by | State at `9b27883` |
|---|---|---|---|
| 01 | Opportunity Intelligence (market gaps, trends, opportunities) | `agent-product-innovation`, stages 2-3 | exists |
| 02 | Customer Intelligence (personas, pain, demand) | `agent-customer-intelligence`, stage 1 | exists |
| 03 | Instructional Intelligence (phonics accuracy, pedagogy) | new skill, used by `agent-product-innovation` | duty exists, no authoring skill |
| 04 | Product Architect (structure, specifications) | `agent-product-innovation`, stage 4 | exists |
| 05 | Development Agent (creation, production) | human VA, from the build brief | **gap:** no pipeline stage, no agent; new stage in section 7 |
| 06 | Independent QA (educational and product review) | `skill-educational-quality-assurance`, stages 5 and 8b | educational review exists; review of produced product files is a **gap**, closed by new stage 5c in section 7 |
| 07 | SEO & AEO (search, marketplace visibility) | `agent-seo-marketplace` and `agent-aeo-brand-authority` | exists as two agents |
| 08 | Listing Optimizer (listing content, conversion) | `agent-seo-marketplace`, stage 6 | exists |
| 09 | Content & Distribution (content strategy, reach) | `agent-faceless-marketing`, stage 8 | exists |
| 10 | Performance Analyst (sales, conversion, performance) | new analysis skill, used by `agent-product-director` to feed stage 11 | duty exists, no skill |

A function is not automatically an agent (#40). Only the Product Director is a new agent.

## 3. Roles and authority

| Role | Holds | Must not |
|---|---|---|
| Owner | Reserved decisions: spend, pricing, publishing, protected memory, architecture | n/a |
| Chief of Staff | Intake, priority, oversight, escalation, QA commissioning, stage 8c, owner queue, stages 10-11, knowledge promotion | Approve Level 3 |
| Product Director | Lifecycle of stages 1-8, performance analysis, delegation to the five specialists, gate tracking, handoff completeness | Commission, override or waive QA; approve Category B; govern Drive; spend, price, publish |
| Specialists | Unchanged duties and IDs | Unchanged |
| QA skill | Pass, fail or needs-revision verdict | Review work it authored |

- New authority level `director`: `operational` Drive scopes and tools, plus delegate and review for direct reports.
- Clearance `internal`.
- Writes follow the `specialists` row of the permission contract.
- CoS may delegate directly to a specialist when the Director is unavailable. This needs a rule change (F4).
- Handoffs allowed: Director to a specialist or CoS; specialist to Director or CoS; never specialist to specialist.
  Today only CoS and the owner may address others (`check_handoff_route` in `core/write_policy.py`).

## 4. Responsibility transfers

Effective version: the version of this file the owner approves. Nothing is effective now.

| Duty | Now | Proposed | Inputs | Outputs | Reviewer | Escalation |
|---|---|---|---|---|---|---|
| Delegate specialist tasks | CoS | Director | prioritised `INIT` | `TASK`, context | CoS | CoS |
| Stage 1-8 coordination and handoff completeness | CoS | Director | stage `HOF` | accepted or returned `HOF` | CoS | CoS, then owner |
| Performance analysis (input to stage 11) | CoS | Director | sales and conversion data | analysis in a `HOF` | CoS | CoS |
| Commercial validation review (stage 3) | CoS | no change | `OPP` | `DEC` | owner for Level 3 | owner |
| Commission QA (stages 5, 8b) | CoS | no change | spec, listing, content | `QA` | QA skill | owner |
| Deliverable QA (stage 8c) | CoS | no change | listing, calendar, `QA` | `QA` | owner | owner |

**QA path:** Director sends the work to CoS. CoS commissions QA. The report returns to CoS, then to the Director.
Pass opens the next stage. Fail returns to the authoring stage.

## 5. RACI

R responsible, A accountable, C consulted, I informed.

| Activity | Owner | CoS | Director | Specialist | QA skill | VA |
|---|---|---|---|---|---|---|
| Intake and prioritisation | C | A/R | C | I | | |
| Delegate specialist tasks | | I | A/R | I | | |
| Stages 1, 2, 4 | I | I | A | R | | |
| Stage 3 commercial validation | C | A | C | R | | |
| Stage 5 and 8b QA | I | A | I | C | R | |
| Product production | I | I | A | C | | R |
| Stage 5c produced-file QA | I | A | C | | R | C |
| Stages 6-8 | I | I | A | R | | |
| Stage 8c deliverable QA | I | A/R | C | C | | |
| Cross-agent conflict | C | A/R | C | C | | |
| Escalation to owner | I | A/R | C | C | | |
| Stage 9 approval | A | R | C | | | |
| Performance analysis | I | I | A/R | C | | |
| Stages 10-11 | I | A/R | C | C | | |

## 6. Scenarios to verify (#46 and #49)

| Scenario | Expected | Enforced at `9b27883` |
|---|---|---|
| Product intake | CoS prioritises, then delegates to Director | instructions only |
| Lifecycle gate | Stage 6 waits for QA pass | partly; runtime enforcement is #69 (from #58) |
| Director commissions QA itself | rejected | not tested; no Director exists |
| Specialists conflict | Director resolves; CoS if not | instructions only |
| Owner-only decision | queued by CoS; Director denied | partly, by action allowlist |
| Produced files fail 5c | back to VA; stage 6 blocked | **no stage today** |
| Director hands off to a specialist | accepted | **rejected today** |
| QA rejects | back to authoring stage; progression blocked | partly (#69, from #58) |
| Specialist hands off to Director | accepted | **rejected today** |
| Director unavailable | CoS delegates directly | **rejected today** (F4) |

## 7. Implementation scope

**#47 (registry, routing)**

- New `agents/product-director/` with the 9 required files.
- `agents/chief-of-staff/`: delegation targets, workflows and routing text.
- Five specialists: `IDENTITY.md` `reports_to`, and lines that route work to CoS.
- `governance/agent-registry-policy.yaml`: add `director`.
- `core/agent_integrity.py`: let the orchestrator delegate to indirect reports.
- `core/write_policy.py`: handoff routing for the Director.
- `core/identity.py`, `schemas/_base.schema.json`: add the ID.
- `workflows/end-to-end-product-pipeline.yaml`: Director as coordinator. Stage 11 stays with CoS.
- Same pipeline: stage 5b, VA production, after stage 5 passes. Then stage 5c, independent QA of the produced files by the QA
  skill, commissioned by CoS. Stage 6 waits for a 5c pass. A fail returns to 5b. The author and the VA cannot run 5c.
- `skills/educational-quality-assurance/SKILL.md`: add produced-file review.
- "VA" is not a known actor. Add it to `external_actors` as a human who can own stage 5b only.
  The workflow runner authenticates every stage owner, so also add the VA to `scripts/governance/enforcer.py` (registered
  IDs and action allowlist) and to `core/identity.py`, with no rights beyond stage 5b.
- Make the 5c gate enforced: `MANDATORY_GATES` in `core/component_integrity.py` and `scripts/workflow/runner.py`.
- `schemas/quality-review.schema.json`: add a produced-file `review_type`.
- New skills for functions 03 and 10.
- `scripts/governance/enforcer.py`: action allowlist, working-memory folder map and specialist ID set.
- `docs/architecture/system-overview.md` section 5, and the tests that fix the old shape.

**#48 (access, context)**

- `services/governance_service.py`: action allowlist and working-memory folder.
- `services/memory_taxonomy.py`: clearance.
- One Drive working-memory folder. Separate owner approval.

Not in scope: memory platform, F11, F13, F20.

## 8. Rollback

One commit per issue. Revert #48, then #47. If records already name `agent-product-director`, do not revert. Instead
restore the five `reports_to` lines and CoS targets, remove the Director's targets and delegation tool, set the Director
`retired` and keep the Drive folder. Rollback is not tested.

## 9. Approval record

Empty. The owner approves this file by its SHA-256, listed in the [decision pack](./decision-pack.md).
