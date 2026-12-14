# Executive Command Centre — Operational Interface Contract (Phase 1)

## 1. Architectural Constraints

- **Single Authorization & Memory Gateway:** All governed operations route exclusively through [`DriveMemoryClient`](../../integrations/google_drive/drive_memory.py) and [`GovernanceEnforcer`](../../scripts/governance/enforcer.py) via [`ExecutiveCommandCentreGateway`](../../integrations/executive_command_centre/gateway.py).
- **Zero Competing Database:** Google Drive (`Phonics Planet OS/`) remains the sole authoritative persistent store.
- **No Duplicated Business Logic:** The Google AI Studio application acts strictly as an executive UI and command surface over existing schemas, workflows, and approval gates.

## 2. Supported Operations (15/15)

| # | Operation | Method | Authorized Actors | Drive Layer / Target | Governance Rule |
|---|---|---|---|---|---|
| 1 | List agents & assigned tasks | `list_agents_and_tasks` | `owner`, `agent-chief-of-staff`, specialists (scoped) | `03 - Active Initiatives/` | Requires valid `ExecutionPrincipal` + `read_drive` |
| 2 | Retrieve initiative status | `get_initiative_status` | `owner`, `agent-chief-of-staff`, assigned specialists | `03 - Active Initiatives/` + `05 - Decisions and Approvals/` | Scoped via `DriveMemoryClient.get_context` |
| 3 | Submit owner instructions | `submit_owner_instruction` | `owner` only | `05 - Decisions and Approvals/Proposed Changes/` | Non-owner rejected by `GovernanceViolationError` |
| 4 | Create proposed assignments | `create_proposed_assignment` | `owner`, `agent-chief-of-staff`, specialists | `11 - Staging and Review/` | Schema-validated `change-proposal` |
| 5 | Delegate authorized tasks | `delegate_authorized_task` | `owner`, `agent-chief-of-staff` | `03 - Active Initiatives/` | Requires `delegate_task` allowlist permission |
| 6 | Retrieve deliverables | `list_deliverables` | `owner`, `agent-chief-of-staff`, specialists | `09 - Business Deliverables/` | Requires `read_drive` |
| 7 | Submit deliverables for review | `submit_deliverable_for_review` | Assigned author, `agent-chief-of-staff`, `owner` | `09 - Business Deliverables/` | Optimistic concurrency (`expected_version`) |
| 8 | Accept deliverables | `accept_deliverable` | `agent-chief-of-staff`, `owner` | `09 - Business Deliverables/Quality Assurance/` | Creates `deliverable_qa` `pass` record (separate from Educational QA) |
| 9 | Request revisions | `request_deliverable_revision` | `agent-chief-of-staff`, `owner` | `09 - Business Deliverables/Quality Assurance/` | Creates `deliverable_qa` `needs_revision` record |
| 10 | Reject deliverables | `reject_deliverable` | `agent-chief-of-staff`, `owner` | `09 - Business Deliverables/Quality Assurance/` | Creates `deliverable_qa` `fail` record |
| 11 | Commission independent QA | `commission_independent_qa` | `agent-chief-of-staff`, `owner` | `03 - Active Initiatives/` | Task `assigned_to` must be `skill-educational-quality-assurance` |
| 12 | Submit owner approval requests | `submit_owner_approval_request` | `agent-chief-of-staff`, `owner` | `05 - Decisions and Approvals/Owner Approval Queue/` | Enforces `status='pending'` for non-owners |
| 13 | Record owner decisions | `record_owner_decision` | `owner` only | `05 - Decisions and Approvals/Owner Approval Queue/` | Non-owner rejected; optimistic version check |
| 14 | Retrieve weekly executive briefings | `get_weekly_executive_briefings` | `owner`, `agent-chief-of-staff` | `04 - Episodic Memory/Weekly Summaries/` | Sorted newest-first |
| 15 | Retrieve verified memory sync status | `get_memory_sync_status` | `owner`, `agent-chief-of-staff` | `00 - Master Index and Context/` | Surfaces `audit_degraded` & failed audit count |
