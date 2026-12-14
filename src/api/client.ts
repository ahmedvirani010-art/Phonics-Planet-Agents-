import type {
  AgentId,
  AgentProfileView,
  ApprovalRecord,
  CommandMode,
  DeliverableArtifact,
  InitiativeRecord,
  InstructionPlanProposal,
  OverviewResponse,
  QualityReviewRecord,
  SystemStatus,
  TaskDisplayStatus,
  TaskRecord,
  WeeklyBriefing,
} from '../types';

export class ApiError extends Error {
  status: number;
  code?: string;
  constructor(message: string, status: number, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(
  path: string,
  actor: AgentId,
  options?: { method?: string; body?: unknown }
): Promise<T> {
  const res = await fetch(path, {
    method: options?.method ?? 'GET',
    headers: {
      'Content-Type': 'application/json',
      'x-pp-actor': actor,
    },
    body: options?.body !== undefined ? JSON.stringify(options.body) : undefined,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ApiError(data.error || `Request failed (${res.status})`, res.status, data.code);
  }
  return data as T;
}

export const api = {
  getStatus: (actor: AgentId) => request<SystemStatus>('/api/status', actor),
  getOverview: (actor: AgentId) => request<OverviewResponse>('/api/overview', actor),
  getTasks: (actor: AgentId) => request<{ tasks: TaskRecord[] }>('/api/tasks', actor),
  getInitiatives: (actor: AgentId) => request<{ initiatives: InitiativeRecord[] }>('/api/initiatives', actor),
  getAgents: (actor: AgentId) => request<{ agents: AgentProfileView[] }>('/api/agents', actor),
  getReviews: (actor: AgentId) =>
    request<{
      owner_approvals: ApprovalRecord[];
      cos_review_queue: TaskRecord[];
      quality_reviews: QualityReviewRecord[];
    }>('/api/reviews', actor),
  getBriefing: (actor: AgentId) => request<{ briefing: WeeklyBriefing }>('/api/briefing', actor),
  getAuditLog: (actor: AgentId) =>
    request<{
      entries: Array<{
        timestamp: string;
        agent_id: string;
        action: string;
        resource: string;
        allowed: boolean;
        reason: string;
      }>;
    }>('/api/audit-log', actor),

  createTask: (actor: AgentId, body: Record<string, unknown>) =>
    request<{ task: TaskRecord }>('/api/tasks', actor, { method: 'POST', body }),

  updateTaskStatus: (actor: AgentId, taskId: string, display_status: TaskDisplayStatus, note?: string) =>
    request<{ task: TaskRecord }>(`/api/tasks/${taskId}/status`, actor, {
      method: 'PATCH',
      body: { display_status, note },
    }),

  submitDeliverable: (
    actor: AgentId,
    taskId: string,
    body: {
      title: string;
      type: DeliverableArtifact['type'];
      summary: string;
      supporting_evidence: string[];
      limitations: string[];
      commercial_implications?: string;
      risks?: string[];
    }
  ) => request<{ task: TaskRecord }>(`/api/tasks/${taskId}/deliverables`, actor, { method: 'POST', body }),

  commissionQa: (actor: AgentId, taskId: string) =>
    request<{ task: TaskRecord; qa: QualityReviewRecord }>(`/api/tasks/${taskId}/commission-qa`, actor, {
      method: 'POST',
    }),

  reviewTask: (actor: AgentId, taskId: string, body: Record<string, unknown>) =>
    request<{ task: TaskRecord; approval?: ApprovalRecord }>(`/api/tasks/${taskId}/review`, actor, {
      method: 'POST',
      body,
    }),

  recordQaVerdict: (
    actor: AgentId,
    qaId: string,
    body: { verdict: 'pass' | 'fail' | 'needs_revision'; findings: string[]; blocking_issues: string[] }
  ) => request<{ qa: QualityReviewRecord }>(`/api/qa/${qaId}/verdict`, actor, { method: 'POST', body }),

  decideApproval: (
    actor: AgentId,
    approvalId: string,
    body: { decision: 'approve' | 'reject' | 'request_more_info' | 'defer'; comments?: string; conditions?: string[] }
  ) => request<{ approval: ApprovalRecord }>(`/api/approvals/${approvalId}/decide`, actor, { method: 'POST', body }),

  createInitiative: (actor: AgentId, body: Record<string, unknown>) =>
    request<{ initiative: InitiativeRecord }>('/api/initiatives', actor, { method: 'POST', body }),

  planInstruction: (actor: AgentId, instruction: string, mode: 'gemini_ai' | 'manual_template') =>
    request<{ plan: InstructionPlanProposal }>('/api/instructions/plan', actor, {
      method: 'POST',
      body: { instruction, mode },
    }),

  commitInstructionPlan: (actor: AgentId, plan: InstructionPlanProposal, delegate_immediately: boolean) =>
    request<{ initiative: InitiativeRecord; tasks: TaskRecord[]; approvals: ApprovalRecord[] }>(
      '/api/instructions/commit',
      actor,
      { method: 'POST', body: { plan, delegate_immediately } }
    ),

  setMode: (actor: AgentId, mode: CommandMode) =>
    request<SystemStatus>('/api/settings/mode', actor, { method: 'POST', body: { mode } }),

  setDriveSimulation: (actor: AgentId, state: 'none' | 'read_only' | 'unavailable' | 'conflict') =>
    request<SystemStatus>('/api/settings/drive-simulation', actor, { method: 'POST', body: { state } }),

  resetDemo: (actor: AgentId) => request<SystemStatus>('/api/settings/reset-demo', actor, { method: 'POST' }),
};
