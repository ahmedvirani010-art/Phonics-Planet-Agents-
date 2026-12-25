# Executive Command Centre — Minimal Operational Interface Contract

**Target consumer:** Google AI Studio Executive Command Centre application  
**Implementation:** [`ExecutiveCommandCentre`](../../integrations/command_centre/gateway.py)  
**Authorization & Persistence:** Delegates strictly to [`GovernanceEnforcer`](../../scripts/governance/enforcer.py) and [`DriveMemoryClient`](../../integrations/google_drive/drive_memory.py) against Google Drive (`Phonics Planet OS/`). No secondary database or duplicated workflow engine.

## Operations

| # | Operation | Method | Authorized Roles | Underlying Drive Layer / Record |
|---|---|---|---|---|
| 1 | List agents & assigned tasks | `list_agents_and_tasks(principal)` | `owner`, `agent-chief-of-staff`, specialists (read) | `03 - Active Initiatives/` (`TASK-*`) |
| 2 | Retrieve initiative status | `get_initiative_status(principal, initiative_id, folder)` | `owner`, `agent-chief-of-staff`, assigned specialists | `03 - Active Initiatives/` (`INIT-*`) |
| 3 | Submit owner instructions | `submit_owner_instruction(principal, ...)` | `owner` only | `03 - Active Initiatives/Owner Instructions/` (`INST-*`, `owner-instruction.schema.json`) |
| 4 | Create proposed assignments | `create_proposed_assignment(principal, task_record, folder)` | `owner`, `agent-chief-of-staff`, `agent-product-director` (own specialists only) | `03 - Active Initiatives/Task Queue/` (`TASK-*`, `task.schema.json`) |
| 5 | Delegate authorized tasks | `delegate_authorized_task(principal, task_id, assigned_to, expected_version)` | `owner`, `agent-chief-of-staff`, `agent-product-director` (own specialists only) | `03 - Active Initiatives/Task Queue/` (`TASK-*`) |
| 6 | Retrieve deliverables | `retrieve_deliverables(principal, initiative_id=None)` | `owner`, `agent-chief-of-staff`, specialists (read) | `09 - Business Deliverables/` (`DELIV-*` / `SPEC-*` / `LIST-*` / `AEO-*` / `MKT-*`) |
| 7 | Submit deliverables for review | `submit_deliverable_for_review(principal, folder, deliverable_id, expected_version)` | `owner`, `agent-chief-of-staff`, owning specialist | `09 - Business Deliverables/` (`status -> submitted_for_review`) |
| 8 | Accept deliverables | `accept_deliverable(principal, folder, deliverable_id, expected_version, review_notes)` | `owner`, `agent-chief-of-staff` | `09 - Business Deliverables/` (`status -> accepted`) |
| 9 | Request revisions | `request_deliverable_revision(principal, folder, deliverable_id, expected_version, review_notes)` | `owner`, `agent-chief-of-staff` | `09 - Business Deliverables/` (`status -> revision_requested`) |
| 10 | Reject deliverables | `reject_deliverable(principal, folder, deliverable_id, expected_version, review_notes)` | `owner`, `agent-chief-of-staff` | `09 - Business Deliverables/` (`status -> rejected`) |
| 11 | Commission independent QA | `commission_independent_qa(principal, task_id, initiative_id, target_path, review_type)` | `owner`, `agent-chief-of-staff` | `03 - Active Initiatives/Task Queue/` (`TASK-*` assigned to `agent-independent-qa`) |
| 12 | Submit owner approval requests | `submit_owner_approval_request(principal, approval_record)` | `owner`, `agent-chief-of-staff` (`status="pending"` only) | `05 - Decisions and Approvals/Owner Approval Queue/` (`APR-*`, `approval.schema.json`) |
| 13 | Record owner decisions | `prepare_owner_decision(principal, approval_id, decision, expected_version)` returns the record to sign; `record_owner_decision(..., decided_at, signature)` stores it. An approval without a valid owner signature is refused | `owner` only | `05 - Decisions and Approvals/Owner Approval Queue/` (`APR-*`) |
| 14 | Retrieve weekly executive briefings | `retrieve_weekly_executive_briefings(principal)` | `owner`, `agent-chief-of-staff`, specialists (read) | `09 - Business Deliverables/Executive Briefings/` (`BRIEF-*`, `weekly-briefing.schema.json`) |
| 15 | Retrieve verified memory sync status | `retrieve_memory_sync_status(principal)` | `owner`, `agent-chief-of-staff`, specialists (read) | `00 - Master Index and Context/` + `GovernanceEnforcer` audit health |

## Rules on tasks and acceptance

`WritePolicy` applies these to every client, not only to this interface.

| Action | Refused when |
|---|---|
| Create a task (4) | it has no `deliverable_type`, that type is outside the assignee's folders, or an open task has the same initiative, assignee and objective. The Chief of Staff assigns past the Product Director only with a `reason` in the task |
| Delegate a task (5) | a dependency is not `completed`, or the type does not fit the new assignee |
| Complete a task | the caller is not the Chief of Staff or owner, or the task names no saved work |
| Submit a deliverable (7) | `content` lacks a field that its type requires |
| Accept a deliverable (8) | it was not submitted for review, or a specification has not passed its three checks for that version |
| Start a `level_3` initiative | no live, signed owner approval names it |

Delegation changes the task's status. It does not start an agent.
