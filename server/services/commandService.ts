import { GovernanceEnforcer, GovernanceViolationError } from '../auth/governanceEnforcer.ts';
import { agentExecutionAdapter } from '../integrations/agentExecutionAdapter.ts';
import { driveAdapter } from '../integrations/googleDriveAdapter.ts';
import {
  mapDisplayToCanonicalTaskStatus,
  type AgentDirectoryProfile,
  type AgentId,
  type ApprovalRecord,
  type ApprovalScope,
  type AuthorityTier,
  type DeliverableArtifact,
  type InitiativeRecord,
  type InstructionPlanProposal,
  type PriorityLevel,
  type QualityReviewRecord,
  type SystemStatus,
  type TaskDisplayStatus,
  type TaskRecord,
} from '../types.ts';
import { schemaValidator } from '../validation/schemaValidator.ts';
import { isAiPlannerConfigured } from './instructionPlanner.ts';

export class CommandCentreService {
  public readonly enforcer = new GovernanceEnforcer();
  private readonly agentDirectory: AgentDirectoryProfile[];

  constructor() {
    this.agentDirectory = schemaValidator.loadAgentDirectory();
  }

  public getSystemStatus(): SystemStatus {
    const drive = driveAdapter.getSyncStatus();
    const exec = agentExecutionAdapter.getStatusSummary();
    return {
      mode: drive.mode,
      drive_sync_status: drive.sync_status,
      drive_connected: drive.connected,
      drive_message: drive.message,
      agent_execution_connected: exec.connected,
      agent_execution_message: exec.message,
      ai_planner_configured: isAiPlannerConfigured(),
      repo_validation_errors: schemaValidator.validateRepository(),
      schemas_loaded: schemaValidator.loadedSchemas,
      last_verified_at: drive.last_verified_at,
    };
  }

  public getOverview() {
    const snap = driveAdapter.getSnapshot();
    const tasks = snap.tasks;
    const activeTasks = tasks.filter((t) =>
      ['Assigned', 'In progress', 'Awaiting CoS review', 'Revision required', 'Awaiting owner approval', 'Approved'].includes(
        t.display_status
      )
    );
    const awaitingCosReview = tasks.filter((t) => t.display_status === 'Awaiting CoS review');
    const awaitingOwnerApproval = snap.approvals.filter((a) => a.owner_decision_state === 'pending');
    const blockedTasks = tasks.filter((t) => t.display_status === 'Blocked');
    const completedThisWeek = tasks.filter((t) => t.display_status === 'Completed');

    const topPriorities = [...snap.initiatives]
      .filter((i) => !['completed', 'cancelled', 'rejected'].includes(i.status))
      .sort((a, b) => b.priority_score - a.priority_score)
      .slice(0, 5)
      .map((init) => {
        const initTasks = tasks.filter((t) => t.initiative_id === init.id);
        const doneCount = initTasks.filter((t) => t.display_status === 'Completed').length;
        return {
          ...init,
          task_total: initTasks.length,
          task_completed: doneCount,
        };
      });

    const agentActivity = this.agentDirectory.map((agent) => {
      const agentTasks = tasks.filter((t) => t.assigned_to === agent.id);
      const currentTask =
        agentTasks.find((t) => ['In progress', 'Blocked', 'Revision required'].includes(t.display_status)) ??
        agentTasks.find((t) => ['Awaiting CoS review', 'Awaiting owner approval', 'Assigned'].includes(t.display_status));
      const qaTasks =
        agent.id === 'skill-educational-quality-assurance'
          ? snap.quality_reviews.filter((q) => q.status !== 'completed')
          : [];
      return {
        agent_id: agent.id,
        name: agent.name,
        role_type: agent.role_type,
        current_assignment:
          agent.id === 'agent-chief-of-staff'
            ? `Reviewing ${awaitingCosReview.length} submission(s) & coordinating ${topPriorities.length} priorities`
            : agent.id === 'skill-educational-quality-assurance'
              ? qaTasks.length > 0
                ? `Monitoring remediation on ${qaTasks[0].id}`
                : 'On-demand educational QA standby'
              : currentTask
                ? `${currentTask.id}: ${currentTask.title}`
                : 'No active assignment',
        active_count: agentTasks.filter((t) =>
          ['Assigned', 'In progress', 'Revision required', 'Approved'].includes(t.display_status)
        ).length,
        awaiting_review_count: agentTasks.filter((t) =>
          ['Awaiting CoS review', 'Awaiting owner approval'].includes(t.display_status)
        ).length,
        blocked_count: agentTasks.filter((t) => t.display_status === 'Blocked').length,
        last_activity_at: agent.recent_performance.last_activity_at,
        last_activity_summary: agent.recent_performance.last_activity_summary,
      };
    });

    return {
      indicators: {
        active_tasks: activeTasks.length,
        awaiting_cos_review: awaitingCosReview.length,
        awaiting_owner_approval: awaitingOwnerApproval.length,
        blocked_tasks: blockedTasks.length,
        completed_this_week: completedThisWeek.length,
      },
      owner_attention_required: awaitingOwnerApproval,
      current_priorities: topPriorities,
      agent_activity: agentActivity,
      recent_developments: snap.recent_developments.filter((d) => d.material).slice(0, 8),
    };
  }

  public getTasks() {
    const snap = driveAdapter.getSnapshot();
    const initMap = new Map(snap.initiatives.map((i) => [i.id, i.title]));
    const qaMap = new Map(snap.quality_reviews.map((q) => [q.id, q]));
    return snap.tasks.map((t) => ({
      ...t,
      initiative_title: initMap.get(t.initiative_id) ?? t.initiative_id,
      educational_qa: t.educational_qa_id ? qaMap.get(t.educational_qa_id) ?? null : null,
    }));
  }

  public createTask(
    actor: AgentId,
    input: {
      title: string;
      objective: string;
      assigned_to: AgentId;
      expected_deliverable: string;
      acceptance_criteria: string[];
      initiative_id?: string;
      priority?: PriorityLevel;
      due_date?: string | null;
      dependencies?: string[];
      drive_records?: Array<{ file_id: string; label: string; layer: string }>;
      applicable_skills?: string[];
      estimated_effort?: string;
      approval_requirements?: string;
      operating_boundaries?: string[];
      requires_educational_qa?: boolean;
      review_authority?: AuthorityTier;
      assignment_state?: 'prepared_draft' | 'delegated';
    }
  ): TaskRecord {
    this.enforcer.authorize({ actor, action: 'create_task', resource: '03 - Active Initiatives' });
    if (input.assignment_state === 'delegated') {
      this.enforcer.authorize({ actor, action: 'delegate_task', resource: input.assigned_to });
    }
    driveAdapter.assertWritable();
    this.enforcer.inspectExternalText(`${input.title} ${input.objective}`, 'task_creation_input');

    const snap = driveAdapter.getSnapshot();
    const nextNum =
      snap.tasks.reduce((max, t) => Math.max(max, parseInt(t.id.replace('TASK-', ''), 10) || 0), 0) + 1;
    const id = `TASK-${String(nextNum).padStart(6, '0')}`;
    const now = new Date().toISOString();

    const initiativeId =
      input.initiative_id && snap.initiatives.some((i) => i.id === input.initiative_id)
        ? input.initiative_id
        : snap.initiatives[0]?.id ?? 'INIT-000001';

    const assignmentState = input.assignment_state ?? 'prepared_draft';
    const displayStatus: TaskDisplayStatus = assignmentState === 'delegated' ? 'Assigned' : 'Backlog';
    const execResult = agentExecutionAdapter.assignTask(id, input.assigned_to);

    const record: TaskRecord = {
      id,
      schema_version: '1.0.0',
      title: input.title.trim(),
      status: 'pending',
      created_at: now,
      updated_at: now,
      created_by: actor,
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: [initiativeId],
      evidence_refs: [],
      record_version: 1,
      initiative_id: initiativeId,
      assigned_to: input.assigned_to,
      objective: input.objective.trim(),
      deliverables: [input.expected_deliverable.trim()],
      acceptance_criteria: input.acceptance_criteria.map((c) => c.trim()).filter(Boolean),
      dependencies: (input.dependencies ?? []).filter((d) => /^TASK-[0-9]{6}$/.test(d)),
      display_status: displayStatus,
      review_status: 'not_submitted',
      review_authority: input.review_authority ?? 'level_2',
      priority: input.priority ?? 'medium',
      due_date: input.due_date ?? null,
      next_action:
        assignmentState === 'delegated'
          ? `Delegated to ${input.assigned_to} (manual runtime pickup)`
          : 'Prepared draft awaiting Chief of Staff delegation',
      expected_deliverable: input.expected_deliverable.trim(),
      applicable_skills: input.applicable_skills ?? ['memory-retrieval', 'memory-handoff'],
      estimated_effort: input.estimated_effort?.trim() || 'TBD',
      approval_requirements: input.approval_requirements?.trim() || 'Level 2 Chief of Staff review',
      operating_boundaries: input.operating_boundaries?.filter(Boolean) ?? ['Draft preparation only; no unapproved external action'],
      assignment_state: assignmentState,
      execution_status: execResult.status_label,
      drive_file_id: `drive-${id.toLowerCase()}`,
      drive_records: input.drive_records ?? [],
      requires_educational_qa: Boolean(input.requires_educational_qa),
      educational_qa_id: null,
      submitted_deliverables: [],
      review_history: [],
      activity_log: [
        {
          id: `ACT-${Date.now()}`,
          timestamp: now,
          actor,
          category: 'assignment',
          summary:
            assignmentState === 'delegated'
              ? `Created and delegated ${id} to ${input.assigned_to} (${execResult.status_label})`
              : `Prepared draft assignment ${id} for ${input.assigned_to}`,
          material: assignmentState === 'delegated',
          related_id: id,
        },
      ],
    };

    schemaValidator.validateRecord('task', record);
    snap.tasks.unshift(record);
    if (assignmentState === 'delegated') {
      snap.recent_developments.unshift({
        id: `DEV-${Date.now()}`,
        timestamp: now,
        actor,
        category: 'assignment',
        summary: `Delegated ${id} ("${record.title}") to ${record.assigned_to}.`,
        material: true,
        related_id: id,
      });
    }
    driveAdapter.verifyAndMarkSynced();
    return record;
  }

  public updateTaskStatus(actor: AgentId, taskId: string, nextDisplayStatus: TaskDisplayStatus, note?: string): TaskRecord {
    this.enforcer.authorize({ actor, action: 'write_drive_governed', resource: taskId });
    driveAdapter.assertWritable();

    const snap = driveAdapter.getSnapshot();
    const idx = snap.tasks.findIndex((t) => t.id === taskId);
    if (idx === -1) throw new GovernanceViolationError(`Task ${taskId} not found`, 404);
    const current = snap.tasks[idx];

    // Operational Rule 16: Cannot mark Completed without deliverables, required QA pass, and non-pending approval
    if (nextDisplayStatus === 'Completed') {
      if (current.submitted_deliverables.length === 0) {
        throw new GovernanceViolationError(
          `Cannot mark ${taskId} Completed: no submitted deliverable is recorded yet. Completion requires verified deliverables.`,
          400
        );
      }
      const qaRecord = current.educational_qa_id
        ? snap.quality_reviews.find((q) => q.id === current.educational_qa_id) ?? null
        : null;
      this.enforcer.assertEducationalQaNotOverridden(actor, current.requires_educational_qa, qaRecord);
      if (current.approval_status === 'pending') {
        throw new GovernanceViolationError(
          `Cannot mark ${taskId} Completed while Level 3 owner approval is still pending.`,
          403
        );
      }
    }

    if (nextDisplayStatus === 'Approved' && actor !== 'owner') {
      throw new GovernanceViolationError(
        'Only the Business Owner may set a task to Approved via the Owner Approval Queue.',
        403
      );
    }

    const mapped = mapDisplayToCanonicalTaskStatus(nextDisplayStatus);
    const now = new Date().toISOString();
    driveAdapter.saveCheckpoint(current.id, current.record_version, current);

    const updated: TaskRecord = {
      ...current,
      status: mapped.status,
      display_status: nextDisplayStatus,
      review_status: mapped.review_status ?? current.review_status,
      approval_status: mapped.approval_status ?? current.approval_status,
      assignment_state: nextDisplayStatus === 'Assigned' ? 'delegated' : current.assignment_state,
      updated_at: now,
      record_version: current.record_version + 1,
      next_action: note?.trim() || `Status updated to ${nextDisplayStatus}`,
      activity_log: [
        ...current.activity_log,
        {
          id: `ACT-${Date.now()}`,
          timestamp: now,
          actor,
          category: nextDisplayStatus === 'Blocked' ? 'blocker' : 'status_change',
          summary: `Moved ${taskId} from ${current.display_status} to ${nextDisplayStatus}${note ? ` — ${note}` : ''}`,
          material: ['Completed', 'Blocked', 'Awaiting owner approval'].includes(nextDisplayStatus),
          related_id: taskId,
        },
      ],
    };

    schemaValidator.validateRecord('task', updated);
    snap.tasks[idx] = updated;
    if (['Completed', 'Blocked'].includes(nextDisplayStatus)) {
      snap.recent_developments.unshift({
        id: `DEV-${Date.now()}`,
        timestamp: now,
        actor,
        category: nextDisplayStatus === 'Blocked' ? 'blocker' : 'status_change',
        summary: `${taskId} ("${updated.title}") marked ${nextDisplayStatus}.`,
        material: true,
        related_id: taskId,
      });
    }
    driveAdapter.verifyAndMarkSynced();
    return updated;
  }

  public submitDeliverable(
    actor: AgentId,
    taskId: string,
    payload: {
      title: string;
      type: DeliverableArtifact['type'];
      summary: string;
      supporting_evidence: string[];
      limitations: string[];
      commercial_implications?: string;
      risks?: string[];
    }
  ): TaskRecord {
    driveAdapter.assertWritable();
    this.enforcer.inspectExternalText(`${payload.title} ${payload.summary}`, 'deliverable_submission');

    const snap = driveAdapter.getSnapshot();
    const idx = snap.tasks.findIndex((t) => t.id === taskId);
    if (idx === -1) throw new GovernanceViolationError(`Task ${taskId} not found`, 404);
    const current = snap.tasks[idx];
    const now = new Date().toISOString();
    const nextVersion =
      current.submitted_deliverables.reduce((max, d) => Math.max(max, d.version), 0) + 1;

    driveAdapter.saveCheckpoint(current.id, current.record_version, current);

    const artifact: DeliverableArtifact = {
      id: `DEL-${String(Date.now()).slice(-6)}`,
      title: payload.title.trim(),
      type: payload.type,
      version: nextVersion,
      submitted_by: current.assigned_to,
      submitted_at: now,
      drive_file_id: `drive-del-${taskId.toLowerCase()}-v${nextVersion}`,
      drive_layer: '09 - Business Deliverables',
      summary: payload.summary.trim(),
      supporting_evidence: payload.supporting_evidence.filter(Boolean),
      limitations: payload.limitations.filter(Boolean),
      commercial_implications: payload.commercial_implications?.trim(),
      risks: payload.risks?.filter(Boolean),
    };

    const updated: TaskRecord = {
      ...current,
      status: 'quality_review',
      display_status: 'Awaiting CoS review',
      review_status: 'awaiting_cos_review',
      updated_at: now,
      record_version: current.record_version + 1,
      next_action: `Chief of Staff review of ${artifact.title} (v${nextVersion})`,
      deliverables: Array.from(new Set([...current.deliverables, `${artifact.title} v${nextVersion}`])),
      submitted_deliverables: [...current.submitted_deliverables, artifact],
      drive_records: [
        ...current.drive_records,
        { file_id: artifact.drive_file_id, label: `${artifact.title} (v${nextVersion})`, layer: artifact.drive_layer },
      ],
      activity_log: [
        ...current.activity_log,
        {
          id: `ACT-${Date.now()}`,
          timestamp: now,
          actor,
          category: 'deliverable',
          summary: `Recorded deliverable "${artifact.title}" v${nextVersion} and routed to Chief of Staff review`,
          material: true,
          related_id: taskId,
        },
      ],
    };

    schemaValidator.validateRecord('task', updated);
    snap.tasks[idx] = updated;
    snap.recent_developments.unshift({
      id: `DEV-${Date.now()}`,
      timestamp: now,
      actor,
      category: 'deliverable',
      summary: `Deliverable "${artifact.title}" (v${nextVersion}) submitted for ${taskId} — awaiting Chief of Staff review.`,
      material: true,
      related_id: taskId,
    });
    driveAdapter.verifyAndMarkSynced();
    return updated;
  }

  public commissionEducationalQa(actor: AgentId, taskId: string): { task: TaskRecord; qa: QualityReviewRecord } {
    this.enforcer.authorize({ actor, action: 'commission_educational_qa', resource: taskId });
    driveAdapter.assertWritable();

    const snap = driveAdapter.getSnapshot();
    const idx = snap.tasks.findIndex((t) => t.id === taskId);
    if (idx === -1) throw new GovernanceViolationError(`Task ${taskId} not found`, 404);
    const current = snap.tasks[idx];
    const now = new Date().toISOString();

    const nextQaNum =
      snap.quality_reviews.reduce((max, q) => Math.max(max, parseInt(q.id.replace('QA-', ''), 10) || 0), 0) + 1;
    const qaId = `QA-${String(nextQaNum).padStart(6, '0')}`;

    const qaRecord: QualityReviewRecord = {
      id: qaId,
      schema_version: '1.0.0',
      title: `Independent Educational QA — ${current.title}`,
      status: 'in_review',
      created_at: now,
      updated_at: now,
      created_by: actor,
      owner: 'skill-educational-quality-assurance',
      approval_status: 'not_required',
      related_records: [taskId, current.initiative_id],
      evidence_refs: current.evidence_refs,
      record_version: 1,
      review_type: 'educational_qa',
      target_record_id: taskId,
      reviewer: 'skill-educational-quality-assurance',
      verdict: 'needs_revision',
      findings: ['Commissioned for independent Science of Reading, decodability, and phonics scope verification.'],
      blocking_issues: ['Awaiting independent educational QA verdict'],
      drive_file_id: `drive-${qaId.toLowerCase()}`,
    };

    schemaValidator.validateRecord('quality-review', qaRecord);
    const execResult = agentExecutionAdapter.commissionEducationalQA(taskId);

    driveAdapter.saveCheckpoint(current.id, current.record_version, current);
    const updatedTask: TaskRecord = {
      ...current,
      requires_educational_qa: true,
      educational_qa_id: qaId,
      review_status: 'awaiting_educational_qa',
      updated_at: now,
      record_version: current.record_version + 1,
      execution_status: execResult.status_label,
      next_action: `Awaiting Independent Educational QA (${qaId})`,
      related_records: Array.from(new Set([...current.related_records, qaId])),
      activity_log: [
        ...current.activity_log,
        {
          id: `ACT-${Date.now()}`,
          timestamp: now,
          actor,
          category: 'review',
          summary: `Commissioned Independent Educational QA (${qaId}) — ${execResult.status_label}`,
          material: true,
          related_id: qaId,
        },
      ],
    };

    schemaValidator.validateRecord('task', updatedTask);
    snap.quality_reviews.unshift(qaRecord);
    snap.tasks[idx] = updatedTask;
    driveAdapter.verifyAndMarkSynced();
    return { task: updatedTask, qa: qaRecord };
  }

  public recordEducationalQaVerdict(
    actor: AgentId,
    qaId: string,
    payload: { verdict: 'pass' | 'fail' | 'needs_revision'; findings: string[]; blocking_issues: string[] }
  ): QualityReviewRecord {
    // Chief of Staff cannot issue an independent educational QA verdict on behalf of Educational QA
    if (actor === 'agent-chief-of-staff') {
      throw new GovernanceViolationError(
        'Chief of Staff must not approve or issue verdicts on behalf of the independent Educational QA function.',
        403
      );
    }
    driveAdapter.assertWritable();

    const snap = driveAdapter.getSnapshot();
    const qaIdx = snap.quality_reviews.findIndex((q) => q.id === qaId);
    if (qaIdx === -1) throw new GovernanceViolationError(`QA record ${qaId} not found`, 404);
    const currentQa = snap.quality_reviews[qaIdx];
    const now = new Date().toISOString();

    const updatedQa: QualityReviewRecord = {
      ...currentQa,
      status: payload.verdict === 'pass' ? 'completed' : 'remediation_required',
      verdict: payload.verdict,
      findings: payload.findings.filter(Boolean),
      blocking_issues: payload.verdict === 'pass' ? [] : payload.blocking_issues.filter(Boolean),
      updated_at: now,
      record_version: currentQa.record_version + 1,
    };

    schemaValidator.validateRecord('quality-review', updatedQa);
    snap.quality_reviews[qaIdx] = updatedQa;

    const taskIdx = snap.tasks.findIndex((t) => t.id === currentQa.target_record_id);
    if (taskIdx !== -1) {
      const task = snap.tasks[taskIdx];
      driveAdapter.saveCheckpoint(task.id, task.record_version, task);
      const updatedTask: TaskRecord = {
        ...task,
        status: payload.verdict === 'pass' ? 'quality_review' : 'blocked',
        display_status: payload.verdict === 'pass' ? 'Awaiting CoS review' : 'Blocked',
        review_status: payload.verdict === 'pass' ? 'qa_passed' : 'qa_failed',
        updated_at: now,
        record_version: task.record_version + 1,
        next_action:
          payload.verdict === 'pass'
            ? `Educational QA (${qaId}) passed — ready for Chief of Staff review`
            : `Blocked by Educational QA (${qaId}) — remediation required`,
        review_history: [
          ...task.review_history,
          {
            id: `REV-${Date.now()}`,
            timestamp: now,
            reviewer: 'skill-educational-quality-assurance',
            action: payload.verdict === 'pass' ? 'qa_pass' : payload.verdict === 'fail' ? 'qa_fail' : 'qa_needs_revision',
            deliverable_version: task.submitted_deliverables.at(-1)?.version ?? 1,
            comments: payload.findings.join(' '),
            deficiencies: payload.blocking_issues,
          },
        ],
        activity_log: [
          ...task.activity_log,
          {
            id: `ACT-${Date.now()}`,
            timestamp: now,
            actor: 'skill-educational-quality-assurance',
            category: payload.verdict === 'pass' ? 'review' : 'blocker',
            summary: `Independent Educational QA (${qaId}) recorded verdict: ${payload.verdict.toUpperCase()}`,
            material: true,
            related_id: qaId,
          },
        ],
      };
      schemaValidator.validateRecord('task', updatedTask);
      snap.tasks[taskIdx] = updatedTask;
    }

    driveAdapter.verifyAndMarkSynced();
    return updatedQa;
  }

  public reviewTaskAsChiefOfStaff(
    actor: AgentId,
    taskId: string,
    payload: {
      action: 'accept' | 'request_revision' | 'reject' | 'escalate_to_owner';
      comments: string;
      deficiencies?: string[];
      corrective_actions?: string[];
      escalation?: {
        scope: ApprovalScope;
        decision_required: string;
        why_it_matters: string;
        cos_recommendation: string;
        expected_commercial_benefit: string;
        estimated_cost: string;
        estimated_owner_effort: string;
        risks_and_delay_consequences: string;
        time_sensitivity: string;
        available_alternatives?: string[];
      };
    }
  ): { task: TaskRecord; approval?: ApprovalRecord } {
    this.enforcer.authorize({
      actor,
      action: actor === 'owner' ? 'approve_category_b' : 'review_deliverable',
      resource: taskId,
    });
    driveAdapter.assertWritable();

    const snap = driveAdapter.getSnapshot();
    const idx = snap.tasks.findIndex((t) => t.id === taskId);
    if (idx === -1) throw new GovernanceViolationError(`Task ${taskId} not found`, 404);
    const current = snap.tasks[idx];
    const now = new Date().toISOString();
    const latestDeliverable = current.submitted_deliverables.at(-1);
    const latestVersion = latestDeliverable?.version ?? 1;

    // Enforce Independent Educational QA gate on Accept or Escalate
    if (payload.action === 'accept') {
      const qaRecord = current.educational_qa_id
        ? snap.quality_reviews.find((q) => q.id === current.educational_qa_id) ?? null
        : null;
      this.enforcer.assertEducationalQaNotOverridden(actor, current.requires_educational_qa, qaRecord);
    }

    driveAdapter.saveCheckpoint(current.id, current.record_version, current);

    let createdApproval: ApprovalRecord | undefined;
    let nextStatus = current.status;
    let nextDisplay = current.display_status;
    let nextReviewStatus = current.review_status;
    let nextApprovalStatus = current.approval_status;
    let nextAction = current.next_action;
    let executionStatus = current.execution_status;

    if (payload.action === 'accept') {
      nextStatus = 'completed';
      nextDisplay = 'Completed';
      nextReviewStatus = 'cos_accepted';
      nextAction = 'Accepted by Chief of Staff — completed';
    } else if (payload.action === 'request_revision') {
      nextStatus = 'in_progress';
      nextDisplay = 'Revision required';
      nextReviewStatus = 'revision_required';
      const revExec = agentExecutionAdapter.requestRevision(taskId, current.assigned_to);
      executionStatus = revExec.status_label;
      nextAction = `Revision required by ${current.assigned_to}`;
    } else if (payload.action === 'reject') {
      nextStatus = 'cancelled';
      nextDisplay = 'Cancelled';
      nextReviewStatus = 'rejected';
      nextAction = 'Deliverable rejected by Chief of Staff';
    } else if (payload.action === 'escalate_to_owner') {
      nextStatus = 'owner_action_required';
      nextDisplay = 'Awaiting owner approval';
      nextReviewStatus = 'escalated_to_owner';
      nextApprovalStatus = 'pending';

      const nextAprNum =
        snap.approvals.reduce((max, a) => Math.max(max, parseInt(a.id.replace('APR-', ''), 10) || 0), 0) + 1;
      const aprId = `APR-${String(nextAprNum).padStart(6, '0')}`;
      const expires = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString();
      const esc = payload.escalation;

      createdApproval = {
        id: aprId,
        schema_version: '1.0.0',
        title: esc?.decision_required?.slice(0, 120) || `Owner Decision: ${current.title}`,
        status: 'pending',
        created_at: now,
        updated_at: now,
        created_by: actor,
        owner: 'owner',
        approval_status: 'pending',
        related_records: [current.id, current.initiative_id],
        evidence_refs: current.evidence_refs,
        record_version: 1,
        scope: esc?.scope ?? 'live_listing_publish',
        authority_tier: 'level_3',
        target_record_id: current.id,
        target_record_version: current.record_version + 1,
        approved_by: 'owner',
        expires_at: expires,
        conditions: [],
        decision_required: esc?.decision_required || `Approve next-stage action for ${current.title}`,
        why_it_matters: esc?.why_it_matters || current.objective,
        responsible_agent: current.assigned_to,
        cos_recommendation: esc?.cos_recommendation || payload.comments || 'Approve as drafted.',
        supporting_evidence: latestDeliverable?.supporting_evidence ?? ['See attached task deliverable'],
        available_alternatives: esc?.available_alternatives?.filter(Boolean) ?? [
          'Approve recommended action.',
          'Request additional evidence before authorizing.',
          'Defer until next weekly review.',
        ],
        expected_commercial_benefit:
          esc?.expected_commercial_benefit || latestDeliverable?.commercial_implications || 'Supports initiative commercial objective.',
        estimated_cost: esc?.estimated_cost || '$0 direct spend',
        estimated_owner_effort: esc?.estimated_owner_effort || '10 minutes review',
        risks_and_delay_consequences:
          esc?.risks_and_delay_consequences || latestDeliverable?.risks?.join('; ') || 'Delay postpones initiative launch.',
        priority: current.priority,
        time_sensitivity: esc?.time_sensitivity || 'This week',
        deliverable_links: latestDeliverable
          ? [
              {
                title: latestDeliverable.title,
                drive_file_id: latestDeliverable.drive_file_id,
                layer: latestDeliverable.drive_layer,
                version: latestDeliverable.version,
              },
            ]
          : [],
        owner_decision_state: 'pending',
        drive_file_id: `drive-${aprId.toLowerCase()}`,
      };

      schemaValidator.validateRecord('approval', createdApproval);
      snap.approvals.unshift(createdApproval);
      nextAction = `Escalated to Owner Approval Queue (${aprId})`;
    }

    const reviewActionMap = {
      accept: 'accepted',
      request_revision: 'revision_requested',
      reject: 'rejected',
      escalate_to_owner: 'escalated_to_owner',
    } as const;

    const updated: TaskRecord = {
      ...current,
      status: nextStatus,
      display_status: nextDisplay,
      review_status: nextReviewStatus,
      approval_status: nextApprovalStatus,
      next_action: nextAction,
      execution_status: executionStatus,
      updated_at: now,
      record_version: current.record_version + 1,
      related_records: createdApproval
        ? Array.from(new Set([...current.related_records, createdApproval.id]))
        : current.related_records,
      review_history: [
        ...current.review_history,
        {
          id: `REV-${Date.now()}`,
          timestamp: now,
          reviewer: actor,
          action: reviewActionMap[payload.action],
          deliverable_version: latestVersion,
          comments: payload.comments.trim() || `Action: ${payload.action}`,
          deficiencies: payload.deficiencies?.filter(Boolean),
          corrective_actions: payload.corrective_actions?.filter(Boolean),
        },
      ],
      activity_log: [
        ...current.activity_log,
        {
          id: `ACT-${Date.now()}`,
          timestamp: now,
          actor,
          category: 'review',
          summary: `Chief of Staff review decision: ${payload.action.replace(/_/g, ' ')}${payload.comments ? ` — ${payload.comments}` : ''}`,
          material: true,
          related_id: createdApproval?.id ?? taskId,
        },
      ],
    };

    schemaValidator.validateRecord('task', updated);
    snap.tasks[idx] = updated;
    snap.recent_developments.unshift({
      id: `DEV-${Date.now()}`,
      timestamp: now,
      actor,
      category: createdApproval ? 'approval' : 'review',
      summary: `${taskId} ("${updated.title}") — Chief of Staff ${payload.action.replace(/_/g, ' ')}.${createdApproval ? ` Created ${createdApproval.id}.` : ''}`,
      material: true,
      related_id: createdApproval?.id ?? taskId,
    });
    driveAdapter.verifyAndMarkSynced();
    return { task: updated, approval: createdApproval };
  }

  public decideOwnerApproval(
    actor: AgentId,
    approvalId: string,
    payload: {
      decision: 'approve' | 'reject' | 'request_more_info' | 'defer';
      comments?: string;
      conditions?: string[];
    }
  ): ApprovalRecord {
    const actionMap = {
      approve: 'approve_level_3',
      reject: 'reject_level_3',
      request_more_info: 'request_more_info',
      defer: 'defer_level_3',
    } as const;

    this.enforcer.authorize({ actor, action: actionMap[payload.decision], resource: approvalId });
    driveAdapter.assertWritable();

    const snap = driveAdapter.getSnapshot();
    const idx = snap.approvals.findIndex((a) => a.id === approvalId);
    if (idx === -1) throw new GovernanceViolationError(`Approval ${approvalId} not found`, 404);
    const current = snap.approvals[idx];
    const now = new Date().toISOString();

    if (new Date() >= new Date(current.expires_at)) {
      throw new GovernanceViolationError(`Approval ${approvalId} has expired and cannot be approved without renewal.`, 400);
    }

    driveAdapter.saveCheckpoint(current.id, current.record_version, current);

    const statusMapping: Record<
      typeof payload.decision,
      { status: ApprovalRecord['status']; approval_status: ApprovalRecord['approval_status']; owner_state: ApprovalRecord['owner_decision_state'] }
    > = {
      approve: { status: 'approved', approval_status: 'approved', owner_state: 'approved' },
      reject: { status: 'rejected', approval_status: 'rejected', owner_state: 'rejected' },
      request_more_info: { status: 'pending', approval_status: 'pending', owner_state: 'more_info_requested' },
      defer: { status: 'pending', approval_status: 'deferred', owner_state: 'deferred' },
    };

    const next = statusMapping[payload.decision];
    const updated: ApprovalRecord = {
      ...current,
      status: next.status,
      approval_status: next.approval_status,
      owner_decision_state: next.owner_state,
      owner_comments: payload.comments?.trim() || current.owner_comments,
      conditions: payload.conditions?.filter(Boolean).length ? payload.conditions.filter(Boolean) : current.conditions,
      updated_at: now,
      record_version: current.record_version + 1,
    };

    schemaValidator.validateRecord('approval', updated);
    snap.approvals[idx] = updated;

    // Propagate verified owner decision to linked Task (maintaining draft vs publish scope separation)
    const linkedTaskIdx = snap.tasks.findIndex((t) => t.id === current.target_record_id);
    if (linkedTaskIdx !== -1) {
      const task = snap.tasks[linkedTaskIdx];
      driveAdapter.saveCheckpoint(task.id, task.record_version, task);
      const nextTask: TaskRecord = {
        ...task,
        approval_status: next.approval_status,
        status:
          payload.decision === 'approve'
            ? 'in_progress'
            : payload.decision === 'reject'
              ? 'cancelled'
              : payload.decision === 'request_more_info'
                ? 'in_progress'
                : 'pending',
        display_status:
          payload.decision === 'approve'
            ? 'Approved'
            : payload.decision === 'reject'
              ? 'Cancelled'
              : payload.decision === 'request_more_info'
                ? 'Revision required'
                : 'Deferred',
        next_action:
          payload.decision === 'approve'
            ? `Owner approved (${approvalId}, scope: ${current.scope}) — ready for authorized implementation`
            : payload.decision === 'request_more_info'
              ? `Owner requested more information (${approvalId})`
              : payload.decision === 'defer'
                ? `Owner deferred decision (${approvalId})`
                : `Owner rejected (${approvalId})`,
        updated_at: now,
        record_version: task.record_version + 1,
        activity_log: [
          ...task.activity_log,
          {
            id: `ACT-${Date.now()}`,
            timestamp: now,
            actor: 'owner',
            category: 'approval',
            summary: `Owner ${payload.decision.replace(/_/g, ' ')} ${approvalId} (scope: ${current.scope}, bound to v${current.target_record_version})${payload.comments ? ` — ${payload.comments}` : ''}`,
            material: true,
            related_id: approvalId,
          },
        ],
      };
      schemaValidator.validateRecord('task', nextTask);
      snap.tasks[linkedTaskIdx] = nextTask;
    }

    snap.recent_developments.unshift({
      id: `DEV-${Date.now()}`,
      timestamp: now,
      actor: 'owner',
      category: 'approval',
      summary: `Owner ${payload.decision.replace(/_/g, ' ')} ${approvalId}: "${current.title}"${payload.comments ? ` (${payload.comments})` : ''}.`,
      material: true,
      related_id: approvalId,
    });
    driveAdapter.verifyAndMarkSynced();
    return updated;
  }

  public getInitiatives() {
    const snap = driveAdapter.getSnapshot();
    return snap.initiatives.map((init) => {
      const tasks = snap.tasks.filter((t) => t.initiative_id === init.id);
      const approvals = snap.approvals.filter((a) => a.related_records.includes(init.id) || a.target_record_id === init.id);
      const deliverables = tasks.flatMap((t) =>
        t.submitted_deliverables.map((d) => ({ ...d, task_id: t.id }))
      );
      const completedTasks = tasks.filter((t) => t.display_status === 'Completed').length;
      const outstandingDependencies = tasks.flatMap((t) =>
        t.dependencies.filter((depId) => {
          const dep = snap.tasks.find((dt) => dt.id === depId);
          return dep && dep.display_status !== 'Completed';
        })
      );
      return {
        ...init,
        task_total: tasks.length,
        task_completed: completedTasks,
        outstanding_dependencies: Array.from(new Set(outstandingDependencies)),
        tasks,
        approvals,
        deliverables,
      };
    });
  }

  public createInitiative(
    actor: AgentId,
    input: {
      title: string;
      business_objective: string;
      expected_commercial_benefit: string;
      priority_score: number;
      authority_tier: AuthorityTier;
      assigned_agents: AgentId[];
      acceptance_criteria: string[];
      expected_completion_date?: string | null;
      stages?: string[];
    }
  ): InitiativeRecord {
    this.enforcer.authorize({ actor, action: 'create_initiative', resource: '03 - Active Initiatives' });
    driveAdapter.assertWritable();
    this.enforcer.inspectExternalText(`${input.title} ${input.business_objective}`, 'initiative_creation_input');

    const snap = driveAdapter.getSnapshot();
    const nextNum =
      snap.initiatives.reduce((max, i) => Math.max(max, parseInt(i.id.replace('INIT-', ''), 10) || 0), 0) + 1;
    const id = `INIT-${String(nextNum).padStart(6, '0')}`;
    const now = new Date().toISOString();

    const customStages = (input.stages && input.stages.length > 0
      ? input.stages
      : ['Research', 'Validation', 'Preparation', 'Review', 'Approved Implementation']
    ).map((label, idx) => ({
      key: label.toLowerCase().replace(/[^a-z0-9]+/g, '_'),
      label,
      status: (idx === 0 ? 'current' : 'upcoming') as 'current' | 'upcoming',
    }));

    const record: InitiativeRecord = {
      id,
      schema_version: '1.0.0',
      title: input.title.trim(),
      status: 'researching',
      created_at: now,
      updated_at: now,
      created_by: actor,
      owner: 'agent-chief-of-staff',
      approval_status: input.authority_tier === 'level_3' ? 'pending' : 'not_required',
      related_records: [],
      evidence_refs: [],
      record_version: 1,
      authority_tier: input.authority_tier,
      priority_score: Math.min(100, Math.max(0, Number(input.priority_score) || 70)),
      acceptance_criteria: input.acceptance_criteria.map((c) => c.trim()).filter(Boolean),
      assigned_agents: input.assigned_agents,
      blockers: [],
      business_objective: input.business_objective.trim(),
      expected_commercial_benefit: input.expected_commercial_benefit.trim(),
      coordinator: 'agent-chief-of-staff',
      current_stage: customStages[0].label,
      stage_progression: customStages,
      next_action: 'Assign initial specialist tasks',
      next_decision_required:
        input.authority_tier === 'level_3' ? 'Owner approval prior to external action or spend' : 'CoS scope review',
      expected_completion_date: input.expected_completion_date ?? null,
      drive_file_id: `drive-${id.toLowerCase()}`,
      evidence_summaries: [],
    };

    schemaValidator.validateRecord('initiative', record);
    snap.initiatives.unshift(record);
    snap.recent_developments.unshift({
      id: `DEV-${Date.now()}`,
      timestamp: now,
      actor,
      category: 'assignment',
      summary: `Created initiative ${id}: "${record.title}" involving ${record.assigned_agents.length} agent(s).`,
      material: true,
      related_id: id,
    });
    driveAdapter.verifyAndMarkSynced();
    return record;
  }

  public commitInstructionPlan(
    actor: AgentId,
    plan: InstructionPlanProposal,
    delegateImmediately: boolean
  ): { initiative: InitiativeRecord; tasks: TaskRecord[]; approvals: ApprovalRecord[] } {
    this.enforcer.authorize({ actor, action: 'create_initiative', resource: '03 - Active Initiatives' });
    driveAdapter.assertWritable();

    const initiative = this.createInitiative(actor, {
      title: plan.proposed_initiative.title,
      business_objective: plan.proposed_initiative.business_objective,
      expected_commercial_benefit: plan.proposed_initiative.expected_commercial_benefit,
      priority_score: plan.proposed_initiative.priority_score,
      authority_tier: plan.proposed_initiative.authority_tier,
      assigned_agents: plan.relevant_agents,
      acceptance_criteria: [
        plan.objective_interpretation,
        ...plan.proposed_assignments.slice(0, 2).map((a) => a.expected_deliverable),
      ],
    });

    const createdTasks: TaskRecord[] = [];
    for (const item of plan.proposed_assignments) {
      const task = this.createTask(actor, {
        title: item.title,
        objective: item.objective,
        assigned_to: item.assigned_to,
        expected_deliverable: item.expected_deliverable,
        acceptance_criteria: item.acceptance_criteria.length > 0 ? item.acceptance_criteria : ['Meets business objective'],
        initiative_id: initiative.id,
        priority: item.priority,
        requires_educational_qa: item.requires_educational_qa,
        review_authority: item.review_authority,
        assignment_state: delegateImmediately ? 'delegated' : 'prepared_draft',
      });
      createdTasks.push(task);
    }

    const snap = driveAdapter.getSnapshot();
    const createdApprovals: ApprovalRecord[] = [];
    const now = new Date().toISOString();
    const expires = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString();

    for (const req of plan.approval_requirements.filter((r) => r.requires_owner_approval)) {
      const nextAprNum =
        snap.approvals.reduce((max, a) => Math.max(max, parseInt(a.id.replace('APR-', ''), 10) || 0), 0) + 1;
      const aprId = `APR-${String(nextAprNum).padStart(6, '0')}`;
      const apr: ApprovalRecord = {
        id: aprId,
        schema_version: '1.0.0',
        title: `${req.scope.replace(/_/g, ' ')} — ${initiative.title}`.slice(0, 120),
        status: 'pending',
        created_at: now,
        updated_at: now,
        created_by: 'agent-chief-of-staff',
        owner: 'owner',
        approval_status: 'pending',
        related_records: [initiative.id, ...createdTasks.map((t) => t.id)],
        evidence_refs: [],
        record_version: 1,
        scope: req.scope,
        authority_tier: 'level_3',
        target_record_id: initiative.id,
        target_record_version: initiative.record_version,
        approved_by: 'owner',
        expires_at: expires,
        conditions: [],
        decision_required: `Authorize ${req.scope.replace(/_/g, ' ')} gate for "${initiative.title}"`,
        why_it_matters: req.reason,
        responsible_agent: plan.relevant_agents[0] ?? 'agent-chief-of-staff',
        cos_recommendation: 'Review scope boundary; routine research drafts can proceed while Level 3 gate awaits authorization.',
        supporting_evidence: [`Derived from owner instruction: "${plan.instruction}"`],
        available_alternatives: ['Approve scope boundary now.', 'Defer until research drafts are submitted.'],
        expected_commercial_benefit: initiative.expected_commercial_benefit,
        estimated_cost: 'TBD during validation',
        estimated_owner_effort: '5–10 minutes',
        risks_and_delay_consequences: 'No external action or spend will occur until explicit authorization is recorded.',
        priority: 'high',
        time_sensitivity: 'Prior to execution gate',
        deliverable_links: [],
        owner_decision_state: 'pending',
        drive_file_id: `drive-${aprId.toLowerCase()}`,
      };
      schemaValidator.validateRecord('approval', apr);
      snap.approvals.unshift(apr);
      createdApprovals.push(apr);
    }

    driveAdapter.verifyAndMarkSynced();
    return { initiative, tasks: createdTasks, approvals: createdApprovals };
  }

  public getAgents() {
    const snap = driveAdapter.getSnapshot();
    const qaReviews = snap.quality_reviews;
    return this.agentDirectory.map((agent) => {
      const assigned = snap.tasks.filter((t) => t.assigned_to === agent.id);
      return {
        ...agent,
        current_assignments: assigned.filter((t) =>
          ['In progress', 'Revision required', 'Approved'].includes(t.display_status)
        ),
        prioritized_queue: assigned.filter((t) => ['Assigned', 'Backlog'].includes(t.display_status)),
        completed_assignments: assigned.filter((t) => t.display_status === 'Completed'),
        awaiting_review: assigned.filter((t) =>
          ['Awaiting CoS review', 'Awaiting owner approval'].includes(t.display_status)
        ),
        blockers: assigned.filter((t) => t.display_status === 'Blocked'),
        qa_reviews: agent.id === 'skill-educational-quality-assurance' ? qaReviews : [],
      };
    });
  }

  public getReviewCenter() {
    const snap = driveAdapter.getSnapshot();
    const initMap = new Map(snap.initiatives.map((i) => [i.id, i.title]));
    const qaMap = new Map(snap.quality_reviews.map((q) => [q.id, q]));

    const cosReviewQueue = snap.tasks
      .filter(
        (t) =>
          t.display_status === 'Awaiting CoS review' ||
          t.review_status === 'awaiting_cos_review' ||
          t.review_status === 'qa_failed' ||
          t.review_status === 'awaiting_educational_qa'
      )
      .map((t) => ({
        ...t,
        initiative_title: initMap.get(t.initiative_id) ?? t.initiative_id,
        educational_qa: t.educational_qa_id ? qaMap.get(t.educational_qa_id) ?? null : null,
      }));

    return {
      owner_approvals: snap.approvals,
      cos_review_queue: cosReviewQueue,
      quality_reviews: snap.quality_reviews,
    };
  }

  public getWeeklyBriefing() {
    const snap = driveAdapter.getSnapshot();
    const pendingApprovals = snap.approvals.filter((a) => a.owner_decision_state === 'pending');
    return {
      ...snap.weekly_briefing,
      owner_decisions_required: pendingApprovals.map((a) => ({
        approval_id: a.id,
        decision: a.decision_required,
        time_sensitivity: a.time_sensitivity,
        effort: a.estimated_owner_effort,
      })),
    };
  }
}

export const commandService = new CommandCentreService();
