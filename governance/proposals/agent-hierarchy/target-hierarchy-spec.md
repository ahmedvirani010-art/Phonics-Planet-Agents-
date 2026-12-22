# Target Hierarchy Specification (draft for #46)

**Owner:** business owner.

**PROPOSED. NOT APPROVED. NOT IMPLEMENTED.** Version 0.1.0, baseline `6f9246e`, 2026-12-22.
Approval is blocked until #45 passes. Drafted for the owner's chosen option (new delegating agent).
**Approving this file's hash approves option A.** The [decision pack](./decision-pack.md) recommends option C for now.
Do not approve unless you choose A and have settled the roster (F14). If the approved roster has eight roles, this draft is void.
Findings `F1`-`F21` are in the [delta register](./delta-register.md).

## 1. Structure

```text
owner
└── agent-chief-of-staff            (orchestrator)
    ├── agent-product-director      (director, NEW)
    │   ├── agent-customer-intelligence
    │   ├── agent-product-innovation
    │   └── agent-seo-marketplace
    ├── agent-aeo-brand-authority
    └── agent-faceless-marketing

skill-educational-quality-assurance  (independent, commissioned by CoS)
```

AEO and faceless marketing stay under CoS: their work is brand-wide, not only product lifecycle.

## 2. Roles

| Role | Holds | Must not |
|---|---|---|
| Owner | Reserved decisions: spend, pricing, publishing, protected memory, architecture | n/a |
| Chief of Staff | Intake, priority, cross-agent conflict, owner queue, escalation, QA commissioning, stages 10-11 | Approve Level 3 |
| Product Director | Product lifecycle, stage 1-6 coordination, delegation to its three reports, deliverable completeness | Commission or override QA; approve Category B; govern Drive; spend, price, publish |
| Specialists | Unchanged duties and IDs | Unchanged |

- New authority level `director`: same tools and Drive scopes as `operational`, plus delegate and review for direct reports.
- Clearance `internal`, not `restricted`.
- `director` writes follow the `specialists` row of the permission contract.
- No Transformation Agent.

## 3. Responsibility transfers

Effective version: the version of this file the owner approves (now 0.1.0). Nothing is effective now.

| Duty | Now | Proposed | Inputs | Outputs | Reviewer | Escalation |
|---|---|---|---|---|---|---|
| Delegate customer, product, SEO tasks | CoS | Product Director | prioritised `INIT` | `TASK`, context package | CoS | CoS |
| Stage 1-6 coordination and handoff completeness | CoS | Product Director | stage `HOF` | accepted or returned `HOF` | CoS | CoS, then owner |
| Commercial validation review (stage 3) | CoS | no change | `OPP` | `DEC` | owner for Level 3 | owner |
| Commission Educational QA (stage 5) | CoS | no change | `va_ready_spec` | `QA` | QA skill | owner |
| Deliverable QA | CoS | Director checks completeness; CoS keeps final | deliverable | accept or return | CoS | owner |

**Stage 5 path:** Director sends the spec to CoS; CoS commissions QA; the QA report returns to CoS; CoS returns it to the
Director. Pass opens stage 6. Fail returns to stage 4.

## 4. RACI

R responsible, A accountable, C consulted, I informed.

| Activity | Owner | CoS | Director | Specialist | QA skill |
|---|---|---|---|---|---|
| Intake and triage | I | A/R | C | I | |
| Prioritise initiatives | C | A/R | C | I | |
| Delegate product tasks | | I | A/R | I | |
| Stages 1, 2, 4 | I | I | A | R | |
| Stage 3 commercial validation | C | A | C | R | |
| Stage 5 QA | I | A | I | C | R |
| Stage 6 SEO | I | I | A | R | |
| Stages 7-8 | I | A | C | R | |
| Deliverable QA | I | A | R | C | |
| Cross-agent conflict | C | A/R | C | C | |
| Escalation to owner | I | A/R | C | C | |
| Stage 9 approval | A | R | C | | |
| Stages 10-11 | I | A/R | C | C | |

## 5. Scenarios to verify

| Scenario | Expected | Enforced today |
|---|---|---|
| Product intake | CoS prioritises, then delegates to Director | instructions only |
| Lifecycle gate | Stage 6 waits for QA pass | shape only (#58) |
| Director asks QA directly | rejected | no (F6) |
| Specialists under different leads conflict | CoS resolves | instructions only |
| Director cannot resolve a blocker | escalates to CoS; CoS to owner | instructions only |
| Owner-only decision | queued by CoS; Director denied | partly, by action allowlist |
| QA rejects | back to stage 4; progression blocked | instructions only (#58) |
| Director delegates to AEO | rejected | only as a declared target (static check). At runtime **no**: authorization takes no target and a Director to AEO handoff validates |
| Director unavailable | CoS takes over | **no**: CoS cannot delegate to indirect reports (F4) |

The last row is a single point of failure. Fix before approval: either the owner accepts it, or the delegation rule lets the
orchestrator delegate to indirect reports (a change to `core/agent_integrity.py`).

## 6. Implementation scope

**#47 (registry, routing)**

- New `agents/product-director/` with the 9 required files.
- `agents/chief-of-staff/`: `IDENTITY.md`, `TOOLS.yaml`, `WORKFLOWS.yaml`, `AGENTS.md`, `RESPONSIBILITIES.md`.
- For the three moved specialists: `IDENTITY.md`, and the lines in `AGENTS.md`, `SOUL.md`, `RESPONSIBILITIES.md`,
  `EVALUATION.md` and `README.md` that route work or QA to CoS. Includes the "follow CoS `AGENTS.md`" line (F18).
- `core/agent_integrity.py`, only if the owner takes decision 6 (indirect delegation).
- `governance/agent-registry-policy.yaml`: add `director`.
- `core/identity.py`, `schemas/_base.schema.json`: add the ID.
- `services/handoff_service.py`: QA routing rule (F6).
- `workflows/end-to-end-product-pipeline.yaml`, `docs/architecture/system-overview.md` section 5.
- Tests that fixed the old shape: `test_boundaries.py`, `test_boundary_bypass.py`, `test_agent_integrity.py`,
  `test_agent_registry_and_workflows.py`, `test_component_integrity.py`.

**#48 (access, context)**

- `services/governance_service.py`: action allowlist and working-memory folder.
- `services/memory_taxonomy.py`: clearance.
- One Drive working-memory folder. Separate owner approval.
- Review skills that name specialists under `skills/`.

Not in scope: memory platform, F10, F11, F12, F13 (route to #27 and #28).

## 7. Rollback

One commit per issue. Revert #48, then #47. Agent IDs are only added, so existing records stay valid.
If records already name `agent-product-director`, a plain revert would fail schema validation. Instead: restore `reports_to`
of the three specialists to CoS, restore the CoS delegation targets, remove the Director's targets and delegation tool, then
set the Director `retired`. Keep the Drive folder. Rollback is not yet tested.

## 8. Approval record

Empty. The owner approves this file by its SHA-256, listed in the [decision pack](./decision-pack.md).
