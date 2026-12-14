# Product Requirements Document: Simple UI & Agent Operations Centre

- **Product:** Phonics Planet Agent OS
- **Status:** Draft for owner review
- **Prepared:** 14 December 2026
- **Target audience:** Owner, Chief of Staff agent, specialist agents, and implementation team
- **Implementation rule:** Build in small phases. Test and approve each phase before starting the next.
- **Language rule:** All visible UI text and task instructions must use plain, short English that a 12-year-old can understand and follow.

## 1. Executive summary

Make the Phonics Planet Agent OS easier to use and easier to manage. The owner should be able to understand what is happening, what needs attention, who owns each task, and what the next action is without reading technical documents.

The app should have two connected work areas:

1. **Work Board:** A Kanban board for projects and tasks.
2. **Agents:** A simple operations page showing every agent, its role, assigned daily/weekly/monthly work, current tasks, next due date, results, and the saved prompt used to run each task.

The app must keep the current agent roles, approval limits, evidence rules, and Google Drive/GitHub separation. This is a UI and workflow improvement, not permission to change agent authority or business rules.

## 2. Current-state findings and discovery gate

The inspected repository contains agent definitions, responsibilities, workflows, schemas, governance rules, validation scripts, and tests. The repository tree inspected for this PRD does **not** contain an identifiable web frontend or UI application.

**Required first action:** Find and confirm the actual frontend repository or application workspace. Do not invent a frontend location, create a second UI, or begin UI code changes in this agent-definition repository until the owner confirms the correct target.

The current repository remains the source for agent roles, task contracts, workflows, and governance. Keep UI code in its proper application repository if it is separate.

## 3. Goals

- Make the main screen understandable at a glance.
- Reduce the number of clicks needed to find and update work.
- Show all work in one Kanban board with clear owners and next steps.
- Show what each agent is expected to do every day, week, and month.
- Store a tested, task-specific prompt for every repeatable agent task.
- Let the owner review outputs and approve restricted actions.
- Make overdue, blocked, failed, and owner-action tasks easy to spot.
- Keep the interface usable on a desktop and a smaller screen.
- Keep records traceable: task, agent, prompt version, run, output, reviewer, and approval.

## 4. Non-goals

- Do not redesign the agent architecture or add new agents as part of this project.
- Do not change the agents' approved responsibilities or permission levels.
- Do not connect paid services or add paid tools.
- Do not allow automatic Etsy edits, publishing, external posting, customer contact, purchases, or spend.
- Do not put business memory, customer research, credentials, or live shop data in this GitHub repository.
- Do not build charts or decorative dashboards that do not help the owner take action.
- Do not replace Google Drive as the approved business-memory source.

## 5. Users and main jobs

### Owner
- See what needs attention today.
- Assign or reassign a task.
- Review an agent's work and prompt.
- Approve or reject work that needs owner approval.
- See overdue work, blocked work, and recent results.

### Chief of Staff
- Receive and sort new work.
- Break work into clear tasks.
- Assign tasks to the right specialist.
- Check dependencies and due dates.
- Review specialist outputs and return weak work with clear feedback.
- Prepare a short owner review list.

### Specialist agents
- See only the work assigned to them and the context they are allowed to use.
- Run the approved prompt for the task.
- Save the result and evidence.
- Report progress, blockers, and handoff clearly.
- Never approve their own work where independent review is required.

## 6. Navigation and page structure

Use a small, stable left navigation on desktop and a simple menu on smaller screens:

1. **Home** — What needs attention now.
2. **Work Board** — All projects and tasks.
3. **Agents** — Agent roles, routines, assigned work, and results.
4. **Prompt Library** — Saved prompts and their versions.
5. **Reviews** — Work waiting for Chief of Staff or owner review.
6. **Settings** — Only owner-controlled settings and access.

Do not create extra menu items unless a real user task needs them. Use the same names everywhere.

## 7. Screen requirements

### 7.1 Home

Show only:
- Due today
- Overdue
- Waiting for review
- Blocked
- Waiting for owner
- Recently completed

Each item should show a short title, owner, due date, status, and one clear next action. Avoid large charts and repeated totals.

### 7.2 Work Board — Kanban

Use these columns, in this order:

1. **Backlog** — Not started.
2. **Ready** — Clear and ready to begin.
3. **In Progress** — Someone is working on it.
4. **Review** — Work is ready to be checked.
5. **Owner Approval** — The owner must decide.
6. **Blocked** — Work cannot continue.
7. **Done** — Finished and checked.

Rules:
- Every task has one clear owner, one status, a short goal, a due date or an explicit no-date reason, and acceptance checks.
- Show the agent/person responsible on every card.
- Show priority only when it helps sort work.
- Show blockers and dependencies clearly.
- Moving a task to **Done** requires its acceptance checks and required review to pass.
- A task waiting for owner approval must not look completed.
- Allow filters for agent, project, status, due date, and priority.
- Allow search by task name or ID.
- Provide a simple list view as an accessible alternative to the board.
- Keep the task card short; show full details only when opened.
- Do not silently drop or duplicate a task when it is moved.

### 7.3 Task details

Every task must show:
- Task name and plain-English goal
- Why the task matters
- Assigned agent and reviewer
- Status, priority, due date, and schedule (if recurring)
- What must be ready before it starts
- Steps to complete it
- Expected files or results
- Acceptance checks written as a checklist
- Saved prompt name, version, and full prompt text
- Run history and links to outputs
- Evidence and source notes
- Review comments and decision
- Approval requirement and approval record
- Blocker and next action

The task must use the existing task status model where possible: pending, in_progress, quality_review, completed, blocked, owner_action_required, cancelled. Map these internal values to the simple UI labels above; do not lose the underlying status.

### 7.4 Agents tab

Show one simple card for each current agent:
- Chief of Staff
- Customer Intelligence
- Product Innovation
- SEO & Marketplace
- AEO & Brand Authority
- Faceless Marketing

Each agent card shows:
- What this agent does (one or two plain-English sentences)
- Current task count
- Next task due
- Last successful run
- Current status: Ready, Working, Needs Review, or Blocked

When an agent is opened, show four sections:

**Overview**
- Role, responsibilities, boundaries, and who reviews its work.

**Assigned Work**
- Current tasks assigned to this agent.
- Task status, due date, priority, and next action.
- Filters for daily, weekly, monthly, and one-time work.

**Routine Schedule**
- Daily, weekly, and monthly tasks.
- Next run date/time and last run date/time.
- Whether the task is active, paused, or needs attention.
- A clear way to open the task and its saved prompt.

**Results**
- Recent runs, output links, quality-review result, feedback, and handoffs.

Do not show a routine as completed just because it was scheduled. It is complete only after a run, saved output, and required checks are recorded.

### 7.5 Prompt Library

Every repeatable task must link to a saved prompt. Store:
- Prompt name and unique ID
- Agent and task type
- Prompt version
- Purpose and expected output
- Required inputs and source folders
- Full prompt text
- Output format
- Quality checklist
- Evidence and citation rules
- Safety, permission, and approval limits
- Last tested date and test result
- Change history

Prompt rules:
- Keep prompts separate from task records so one approved prompt can be reused.
- A task run must record the exact prompt version used.
- Editing a prompt creates a new version; do not silently change past runs.
- Use only the task-relevant business context. Do not ask agents to reload unrelated memory.
- Never tell an agent to invent missing facts, citations, metrics, or customer quotes.
- Include an explicit instruction to state when evidence is missing.
- Include a self-check and output checklist in every prompt.
- The Chief of Staff reviews specialist outputs; agents do not approve their own work.
- A prompt must not grant permissions that the agent does not already have.

### 7.6 Reviews

Show separate queues for:
- Chief of Staff review
- Independent educational quality review
- Owner approval

Each review item shows what is being reviewed, who prepared it, what checks were run, what is missing, and the decision needed. Provide **Approve**, **Send Back**, and **Reject** only where the user's role and the governance rules allow it. Record reviewer, date, decision, reason, and version.

## 8. Agent routine schedule — first proposed version

These are proposed recurring work definitions for the UI and task scheduler. They must be checked against the live Business Constitution, active initiatives, available data, and owner priorities before activation. A routine should create a task only when there is a useful action to perform. Do not create repetitive work just to fill a schedule.

| Agent | Daily | Weekly | Monthly |
|---|---|---|---|
| Chief of Staff | Check new requests, urgent blockers, due-today tasks, and owner decisions. | Review priorities, overdue tasks, agent workload, handoffs, and the owner approval queue. | Review business goals, KPI trends, agent performance, recurring bottlenecks, and routine usefulness. |
| Customer Intelligence | Check assigned research tasks and capture only new, relevant evidence; do not repeat completed searches without a reason. | Review new customer language, pain-point evidence, contrary evidence, and research gaps for active initiatives. | Refresh the priority persona and pain-point evidence for active initiatives; flag stale or unsupported claims. |
| Product Innovation | Check assigned product work, missing inputs, and open specification blockers. | Review active product opportunities, product specs, pricing evidence, and handoffs waiting on QA or SEO. | Review the product pipeline, catalogue gaps, opportunity decisions, and VA-spec quality. |
| SEO & Marketplace | Check assigned listing audits and marketplace tasks; record relevant changes only when evidence is available. | Review priority listing performance and audit one or more owner-selected listings; prepare drafts, not live edits. | Review listing coverage, keyword evidence, conversion signals, and stale listing recommendations. |
| AEO & Brand Authority | Check assigned answer-engine research and content drafts; record only verifiable findings. | Review priority customer questions, FAQ coverage, citation-readiness evidence, and community/content drafts. | Review brand entity consistency, answer coverage, authority evidence, and research hypotheses needing validation. |
| Faceless Marketing | Check assigned content production tasks and upcoming approved deadlines. | Review the content calendar, prepare agreed scripts/pins/storyboards, and check asset compliance. | Review content output and available performance evidence; recommend what to continue, change, or stop. |

### Schedule controls
- Default timezone: use the owner's configured timezone; display it beside each schedule.
- Daily/weekly/monthly frequencies must be editable by the owner.
- Weekly tasks must have a selected weekday; monthly tasks must have a selected date or clear rule.
- Show the next due time and last run time.
- Support pause, resume, skip once, and run now, subject to permissions.
- If required data is unavailable, mark the task **Needs Input** or **Blocked** and explain why. Do not create fake findings.
- A missed run must be visible; do not silently backfill many runs.
- Avoid running the same task twice for the same period unless the owner asks for a rerun.
- A routine run creates a normal task/run record and follows the same review and approval rules as other work.

## 9. Prompt design standard

Every saved prompt must follow this structure:

1. **Role:** Which agent is doing the work?
2. **Goal:** What exact result is needed?
3. **Business context:** Which approved records and initiative are relevant?
4. **Inputs:** What files, data, dates, and sources are required?
5. **Steps:** What should the agent do, in order?
6. **Evidence rules:** What counts as verified evidence? How should assumptions be labelled?
7. **Boundaries:** What must the agent not do?
8. **Output format:** What files, tables, registers, or handoffs must be produced?
9. **Quality checks:** What must be checked before the work is submitted?
10. **Stop conditions:** When must the agent pause and ask for input or owner approval?

### 9.1 Saved prompt — Chief of Staff daily control

**Prompt ID:** PP-COS-DAILY-001  
**Agent:** Chief of Staff  
**Schedule:** Daily

> You are the Phonics Planet Chief of Staff. Review the approved Master Memory Index and only the records needed for today's work. Check new requests, tasks due today, overdue tasks, blockers, work waiting for review, and decisions waiting for the owner. Check that each task has one owner, a clear goal, a due date or reason for no date, and acceptance checks. Identify duplicate or low-value tasks. Do not repeat research without a clear reason. Prepare a short action list grouped into: Do Today, Waiting for Someone, Blocked, and Owner Decision Needed. For every item, show the task ID, owner, reason, and next action. Do not change protected records, approve owner-only decisions, spend money, publish content, or make live shop changes. If data is missing, say what is missing. Save the permitted handoff and verify the write before marking the task complete.

### 9.2 Saved prompt — Chief of Staff weekly review

**Prompt ID:** PP-COS-WEEKLY-001  
**Agent:** Chief of Staff  
**Schedule:** Weekly

> Review the past week's task activity and the active initiative list using approved business records. Check progress against the agreed goals, overdue work, blocked work, workload by agent, handoff quality, review failures, and owner decisions still waiting. Identify work that should be continued, changed, paused, or stopped. Do not treat activity as business impact. Separate verified results, estimates, assumptions, and open questions. Prepare a one-page weekly brief with: key progress, missed commitments, risks, decisions needed from the owner, next week's top priorities, and named task owners. Link each important claim to its evidence. Do not invent metrics or change business priorities without approval.

### 9.3 Saved prompt — Chief of Staff monthly review

**Prompt ID:** PP-COS-MONTHLY-001  
**Agent:** Chief of Staff  
**Schedule:** Monthly

> Review the month's approved initiatives, decisions, task results, available business KPIs, agent workload, and quality-review outcomes. Compare results with the goals and the previous month where reliable data exists. Find repeated blockers, duplicated work, weak handoffs, stale routines, and tasks that do not create useful results. Recommend a short list of changes with evidence, impact, effort, owner, and risks. Do not claim that an action caused a sales or performance change unless the evidence supports that conclusion. Prepare a monthly management brief and a proposed next-month plan. Leave owner-reserved decisions for the owner.

### 9.4 Saved prompt — Customer Intelligence weekly evidence scan

**Prompt ID:** PP-CI-WEEKLY-001  
**Agent:** Customer Intelligence  
**Schedule:** Weekly

> You are the Phonics Planet Customer Intelligence agent. Review the active initiative and its relevant persona, pain-point, customer-language, and research records. Look for new, relevant customer evidence from approved sources. Prioritise evidence that changes a decision; do not collect more examples just to make a report longer. Record the source, date, exact wording where permitted, context, and what it supports. Separate direct evidence from your interpretation. Add contrary evidence and unanswered questions. Do not invent quotes, search volumes, customer behaviour, or demand. Do not post, message customers, or publish anything. Deliver an updated evidence register and a short handoff to the Chief of Staff. If no meaningful new evidence is found, say so clearly.

### 9.5 Saved prompt — Customer Intelligence monthly persona review

**Prompt ID:** PP-CI-MONTHLY-001  
**Agent:** Customer Intelligence  
**Schedule:** Monthly

> Review the approved personas and pain points for active Phonics Planet initiatives. Check whether each important statement is still supported by recent, relevant evidence. Review customer language, purchase motives, objections, free alternatives, community signals, and contrary evidence. Keep the approved persona limit and required fields. Do not create a new persona unless the evidence shows a meaningfully different customer group. Mark stale, weak, or missing evidence. Recommend what to keep, update, merge, or investigate next. Do not make product or pricing decisions. Deliver a change log and handoff to the Chief of Staff.

### 9.6 Saved prompt — Product Innovation weekly pipeline review

**Prompt ID:** PP-PI-WEEKLY-001  
**Agent:** Product Innovation  
**Schedule:** Weekly

> You are the Phonics Planet Product Innovation agent. Review active product opportunities and specifications assigned to you. Check evidence quality, customer problem fit, educational scope, product differentiation, production effort, free substitutes, pricing evidence, and dependencies. Use only approved business records and current evidence. Keep build, pilot, reposition, and skip decisions separate and explain the reason for each recommendation. Check whether every VA brief is clear enough for a person with no phonics background to follow. Do not self-approve educational content, change prices, spend money, or publish. List missing inputs and the next action. Send the result to the Chief of Staff for review.

### 9.7 Saved prompt — Product Innovation monthly catalogue review

**Prompt ID:** PP-PI-MONTHLY-001  
**Agent:** Product Innovation  
**Schedule:** Monthly

> Review the approved Phonics Planet product catalogue and active product pipeline. Find gaps, overlapping products, weak differentiation, unclear product promises, production risks, and opportunities to build a connected product series. Check that recommendations fit the approved customer personas and phonics scope and sequence. Use evidence for demand and pricing; label estimates and assumptions. Do not claim sales or competitor results that are not verified. Do not approve spending, price changes, or product launches. Deliver a ranked opportunity list, product changes to consider, and clear VA-ready next steps for Chief of Staff review.

### 9.8 Saved prompt — SEO & Marketplace weekly listing review

**Prompt ID:** PP-SEO-WEEKLY-001  
**Agent:** SEO & Marketplace  
**Schedule:** Weekly

> You are the Phonics Planet SEO & Marketplace agent. Review only the listing or listings assigned by the Chief of Staff. Compare the live listing with the verified product files and approved customer intent. Check the title, all available tags, description, images, alt text, FAQs, product promise, digital delivery details, and marketplace rules. Identify where the listing is unclear, unsupported, or different from the actual product. Use current evidence and cite sources. Do not invent search volume, ranking, competitor sales, or conversion rates. Prepare improved copy and image instructions as drafts. Do not edit, renew, delete, price, or publish a live listing. Submit the audit, draft, evidence, and checklist for review.

### 9.9 Saved prompt — SEO & Marketplace monthly performance review

**Prompt ID:** PP-SEO-MONTHLY-001  
**Agent:** SEO & Marketplace  
**Schedule:** Monthly

> Review the available approved Etsy and other marketplace performance data for the selected period. Check impressions, clicks, visits, orders, conversion rate, revenue, and other available measures. Compare like-for-like periods and show the date range and data source. Identify changes, but do not claim a cause without evidence. Check whether listing edits, seasonality, product changes, or traffic mix could explain the pattern; label these as hypotheses unless verified. Recommend which listings need an audit and what evidence is missing. Do not change live listings, prices, ads, or discounts. Deliver a concise performance report and ranked audit queue.

### 9.10 Saved prompt — AEO weekly question and answer review

**Prompt ID:** PP-AEO-WEEKLY-001  
**Agent:** AEO & Brand Authority  
**Schedule:** Weekly

> You are the Phonics Planet AEO & Brand Authority agent. Review the approved customer personas, pain points, customer questions, product specifications, and current AEO work for active initiatives. Find important question gaps and check whether existing answers are accurate, useful, easy to understand, and supported by reliable sources. Separate observed answer-engine results from assumptions about how an engine works. Do not invent AI citations, search results, endorsements, or educational claims. Do not publish pages or community posts. Prepare question-to-answer drafts, source notes, missing evidence, and a handoff to the Chief of Staff.

### 9.11 Saved prompt — AEO monthly brand and citation review

**Prompt ID:** PP-AEO-MONTHLY-001  
**Agent:** AEO & Brand Authority  
**Schedule:** Monthly

> Review the approved Phonics Planet brand facts, product facts, website/entity information where available, educational Q&A, and citation-readiness work. Check for conflicting names, descriptions, product claims, missing source links, outdated answers, and questions that lack useful answers. Recommend clear corrections and structured-data drafts only where the facts are verified. Keep hypotheses separate from tested results. Do not claim that a change will improve AI visibility. Do not publish or change live pages. Deliver a fact-check register, priority fixes, and owner/Chief of Staff decisions needed.

### 9.12 Saved prompt — Faceless Marketing weekly content preparation

**Prompt ID:** PP-FM-WEEKLY-001  
**Agent:** Faceless Marketing  
**Schedule:** Weekly

> You are the Phonics Planet Faceless Marketing agent. Review the approved content calendar, customer pain points, product specifications, keyword hooks, and AEO answers for the assigned initiative. Prepare only the agreed content items. For each item, state the target customer, purpose, platform, format, hook, main message, call to action, and required assets. Keep all concepts faceless: do not use real or synthetic people or children, faces, or child likenesses. Check all product and reading claims against approved facts. Do not publish, schedule, email customers, or spend money. Save drafts and a simple asset checklist for review.

### 9.13 Saved prompt — Faceless Marketing monthly results review

**Prompt ID:** PP-FM-MONTHLY-001  
**Agent:** Faceless Marketing  
**Schedule:** Monthly

> Review the approved content calendar and available performance results for the selected month. Compare planned work with content actually prepared and approved. Where metrics exist, show the source, date range, and metric definition. Identify formats and messages worth testing next, but do not treat likes or views as sales. Check content quality, brand fit, faceless compliance, and whether each item supports a clear customer need. Recommend what to continue, change, or stop. Do not publish or spend money. Submit a short report and next-month draft calendar for review.

### 9.14 Prompt — Specialist task execution template

**Prompt ID:** PP-SHARED-TASK-001  
**Agent:** Any specialist; fill in the agent and task fields before use.

> You are **[AGENT NAME]**, responsible for **[TASK AREA]**. Complete this task: **[TASK GOAL]**. The active initiative is **[INITIATIVE ID AND NAME]**. Use only these approved inputs: **[INPUT LINKS / RECORDS]**. First check that the inputs are current and complete. If something important is missing, stop and report what is needed. Follow these steps: **[ORDERED STEPS]**. For every important claim, show its source. Mark facts, estimates, assumptions, and hypotheses clearly. Never invent data, quotes, citations, or results. Follow your agent responsibilities and all permission limits. Do not spend money, publish, contact customers, or change live shop data. Create these outputs: **[OUTPUTS]**. Check them against: **[ACCEPTANCE CHECKLIST]**. State what you completed, what you could not complete, open risks, and the next action. Send the result to **[REVIEWER]**. Do not mark the task complete until the required review and handoff are recorded.

## 10. Visual and writing rules

- Use plain English and short labels.
- Prefer familiar words: "Work" instead of "Initiatives" in the main navigation; "Due date" instead of "Target completion timestamp"; "Needs your approval" instead of "Owner action required".
- Keep internal IDs visible but secondary.
- Use consistent status names, dates, buttons, and spacing.
- Use colour only as a helper; never rely on colour alone to explain a status.
- Use clear icons with text labels.
- Show one main action on each screen.
- Use helpful empty states, for example: "No tasks are due today."
- Confirm important actions and explain errors in plain language.
- Do not use unexplained technical terms in the UI.

## 11. Permissions and audit trail

- Follow the existing governance and permission contracts.
- Owner-only actions stay owner-only.
- Agents may draft and prepare; they may not publish, spend, edit live listings, contact customers, or approve owner-reserved decisions.
- Independent educational QA remains separate from the authoring agent.
- Every run records agent, task, prompt version, start/end time, status, inputs, output links, evidence, reviewer, and approval.
- Record changes to task owner, due date, status, prompt version, and schedule.
- Use safe retries and prevent duplicate runs for the same schedule period.
- Never expose secrets or credentials in task details, prompts, logs, or error messages.

## 12. Data model requirements

Reuse the existing task schema and status values where practical. Add or extend schemas only after checking backward compatibility.

Required concepts:
- Task
- Agent
- Routine schedule
- Prompt and prompt version
- Task run
- Deliverable
- Review
- Approval
- Dependency
- Audit event

A routine schedule should include: schedule ID, agent ID, task template ID, frequency, timezone, weekday/month rule, next run, last run, active/paused state, and duplicate-run key.

A prompt version should include: prompt ID, version, agent ID, task type, full prompt, required inputs, output contract, quality checks, boundaries, test status, and created date.

## 13. Phased delivery plan and Kanban backlog

Do not start a later phase until the current phase passes its tests and the owner or delegated reviewer accepts the result.

### Phase 0 — Find the correct app and agree the baseline
- Confirm the frontend repository or app workspace.
- Capture screenshots of every current page.
- List current navigation, key actions, data sources, roles, and permissions.
- Map current UI actions to the existing task, approval, and governance contracts.
- Record current test coverage and known problems.
- **Exit check:** Owner confirms the correct app and baseline map.

### Phase 1 — Design the simple UI
- Create low-fidelity layouts for Home, Work Board, Task Details, Agents, Prompt Library, and Reviews.
- Test navigation and common tasks with realistic sample data.
- Check desktop and mobile layouts.
- Use plain English labels and accessible controls.
- **Exit check:** Owner approves the screen designs before implementation.

### Phase 2 — Build the Work Board
- Build Kanban columns, cards, filters, search, and list view.
- Connect tasks to the existing task data contract.
- Add task details, acceptance checks, dependencies, and status mapping.
- Add audit events for task changes.
- **Exit check:** Create, assign, move, block, review, and complete sample tasks; verify no task is lost or duplicated.

### Phase 3 — Build the Agents tab and recurring routines
- Add the six current agent cards and their approved roles.
- Add daily, weekly, and monthly routine definitions.
- Add schedule controls and run history.
- Create task records from due routines without duplicate runs.
- **Exit check:** Test every frequency, timezone, pause, resume, skip, run-now, missed-run, and unavailable-input case using synthetic data.

### Phase 4 — Build the Prompt Library
- Store prompt text and versions.
- Link prompts to agent tasks and routines.
- Show the exact prompt version used in each run.
- Add prompt testing and approval status.
- **Exit check:** Change a prompt and prove old runs still show the original version; test every initial prompt with synthetic inputs.

### Phase 5 — Build Reviews and owner controls
- Add Chief of Staff, educational QA, and owner review queues.
- Enforce role-based actions and approval gates.
- Record decisions and reasons.
- **Exit check:** Test allowed and denied actions, including attempts by an agent to approve its own work or publish externally.

### Phase 6 — Full testing, usability review, and release
- Run unit, integration, permission, and end-to-end tests.
- Test keyboard use, screen sizes, empty states, errors, and slow responses.
- Run task scenarios with a user unfamiliar with the system.
- Fix critical issues before release.
- **Exit check:** All critical tests pass, no open critical/high-risk defects remain, and owner approves release.

## 14. Kanban task cards

Create the following GitHub issues or application tasks. Keep each card in the stated initial column and move it only when its entry/exit checks are met.

| ID | Task | Owner | Phase | Initial column |
|---|---|---|---|---|
| UI-01 | Find the correct frontend app and map the current screens | Chief of Staff + developer | 0 | Ready |
| UI-02 | Design simple navigation and Home screen | UI developer | 1 | Backlog |
| UI-03 | Design Work Board and Task Details | UI developer | 1 | Backlog |
| UI-04 | Design Agents tab and routine schedule view | UI developer | 1 | Backlog |
| UI-05 | Build Kanban board and task details | UI developer | 2 | Backlog |
| UI-06 | Build Agents tab and recurring task scheduler | UI developer | 3 | Backlog |
| UI-07 | Build Prompt Library and prompt version history | UI developer | 4 | Backlog |
| UI-08 | Build Reviews and owner approval controls | UI developer | 5 | Backlog |
| UI-09 | Run full tests and owner acceptance review | QA + Chief of Staff | 6 | Backlog |

### Prompt for UI-01 — Frontend discovery

> Inspect the connected GitHub repositories and the available application workspace. Find the actual Phonics Planet Agent OS frontend. Do not assume the current agent-definition repository contains the UI. Report the exact repository, branch, framework, entry points, page routes, data sources, authentication/roles, test commands, and deployment path, with file links as evidence. Map each existing screen and its main actions. Identify which current backend contracts and governance checks the UI must use. Do not edit files, create a new app, or change repository settings. If the frontend cannot be found, report the exact searches made and ask the owner to identify it. Output a concise discovery report and proposed implementation boundary.

### Prompt for UI-02 — Simple navigation and Home

> Using the owner-approved UI design and the confirmed frontend repository, simplify the navigation and Home screen. Use only these main sections: Home, Work Board, Agents, Prompt Library, Reviews, and Settings. Home must show due today, overdue, waiting for review, blocked, waiting for owner, and recently completed. Use short, plain-English labels. Do not add decorative charts or duplicate totals. Reuse existing components and data contracts where possible. Before coding, show the proposed screen and list files to change. Implement only this task. Run relevant tests, check desktop and mobile layouts, and provide screenshots plus a test report. Do not begin another phase if a test fails.

### Prompt for UI-03 — Work Board and Task Details design

> Design the Work Board and Task Details screen using the approved task schema and status model. Show Backlog, Ready, In Progress, Review, Owner Approval, Blocked, and Done. Each card must show title, owner, due date, and next action. Task details must show goal, steps, inputs, dependencies, acceptance checks, prompt version, outputs, evidence, reviewer, and approval status. Keep cards short and put detail in the task view. Provide desktop and mobile layouts, empty states, and a list-view alternative. Do not change task permissions or status meanings. Submit the design and interaction notes for approval before coding.

### Prompt for UI-04 — Agents tab design

> Design the Agents tab for the current six agents only. Show each agent's role, current task count, next due task, last run, and status. Inside an agent, provide Overview, Assigned Work, Routine Schedule, and Results. Make daily, weekly, monthly, and one-time tasks easy to filter. Show schedule timezone, next run, last run, active/paused state, and saved prompt link. Use simple English. Do not add new agents or invent new responsibilities. Submit desktop and mobile designs and a click-through task flow for review.

### Prompt for UI-05 — Build Kanban board

> Build the approved Work Board in the confirmed frontend repository. First inspect the task schema, current APIs, and existing UI components. Reuse the existing task status values and map them to the approved simple labels. Implement board and list views, filters, search, task details, acceptance checks, dependencies, and clear blocked/owner-approval states. Add safe loading, error, empty, and retry states. Record task changes in the approved audit trail. Do not create duplicate tasks or silently lose updates. Run unit and integration tests, then execute create/assign/move/block/review/complete scenarios with synthetic data. Stop and report if a required backend capability is missing; do not bypass governance.

### Prompt for UI-06 — Build Agents tab and scheduler

> Build the Agents tab for the six approved agents and connect it to the approved responsibility records. Add daily, weekly, and monthly routine templates based on the PRD. A due routine must create one task/run record for its schedule period. Use the configured owner timezone. Add next run, last run, pause, resume, skip once, and run now controls where permitted. Prevent duplicate runs and show missed runs. If required data is missing, mark the task blocked or needs input; do not create fake output. Test daily, weekly, monthly, timezone, paused, missed, retry, duplicate, and permission cases with synthetic data. Do not change agent permissions or publish anything.

### Prompt for UI-07 — Build Prompt Library

> Build the Prompt Library with prompt search, agent/task filters, full prompt view, version history, test status, and links to tasks and runs. Store prompts separately from tasks. Every run must save the exact prompt version used. A prompt edit must create a new version and must not change past runs. Add a prompt quality checklist for role, goal, context, inputs, steps, evidence, boundaries, output, quality checks, and stop conditions. Test version history and task-to-prompt links. Do not give prompts new permissions or remove approval gates.

### Prompt for UI-08 — Build Reviews and owner controls

> Build separate review queues for Chief of Staff review, independent educational QA, and owner approval. Show the output, source evidence, prompt version, acceptance checks, author, and decision needed. Enforce the existing permission contract on the server side, not only by hiding buttons. Record reviewer, date, decision, reason, and version. Test allowed and denied actions, including self-approval, owner-only decisions, live listing changes, external publishing, customer contact, and spending. An unauthorized action must be rejected and logged. Do not weaken governance to make the UI easier.

### Prompt for UI-09 — Full testing and release review

> Test the complete approved UI using synthetic data. Run unit, integration, end-to-end, permission, accessibility, and responsive-layout checks. Test the main user journeys: find today's work, create and assign a task, move it through review, open an agent routine, run a saved prompt, inspect its result, return weak work, and complete an owner approval. Test errors, empty data, missing inputs, duplicate runs, slow responses, and denied actions. Report each test as Pass, Fail, or Not Run with evidence. Fix critical defects and retest. Do not release or merge until the owner approves the final report.

## 15. Acceptance criteria for the full project

The project is ready for owner acceptance only when all are true:

- A new user can find today's work without help.
- A task can be created, assigned, moved, reviewed, blocked, and completed without losing its history.
- Every task clearly shows who owns the next action.
- The Agents tab shows all six current agents and their daily, weekly, and monthly routines.
- A routine creates no more than one run for the same schedule period.
- Every repeatable task links to a saved prompt.
- Every run records the exact prompt version used.
- Prompt changes do not rewrite old run history.
- Reviews and owner approvals follow the current permission rules.
- Agents cannot approve their own work where independent review is required.
- No unapproved external action can be completed through the UI or its backend.
- The interface uses simple English, works on desktop and mobile, and supports keyboard navigation.
- All critical tests pass and the owner accepts the final evidence pack.

## 16. Delivery and change-control rules

- Work on a feature branch; do not commit directly to main.
- Do not push, merge, deploy, or change repository settings without owner approval.
- Make one small change at a time.
- Before each phase, list the files and data contracts that will change.
- After each change, run the relevant tests and show the results.
- If a test fails, stop, fix the cause, and rerun the test before continuing.
- Keep code changes separate from agent business-memory records.
- Use synthetic test data; do not put live customer or shop data in GitHub.
- Update documentation and schemas only when needed and keep them backward compatible.
- The Chief of Staff tracks the Kanban board and sends the owner a short phase-exit report.

## 17. Open owner decisions

1. Confirm the frontend repository or application workspace.
2. Confirm the owner's timezone setting for scheduled routines.
3. Confirm whether the first release should include all six agents or launch with the Chief of Staff and two priority specialists, then expand.
4. Confirm the visual design before Phase 2 implementation.
