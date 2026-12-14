export type AgentId =
  | 'owner'
  | 'agent-chief-of-staff'
  | 'agent-customer-intelligence'
  | 'agent-product-innovation'
  | 'agent-seo-marketplace'
  | 'agent-aeo-brand-authority'
  | 'agent-faceless-marketing'
  | 'skill-educational-quality-assurance';

export type TaskDisplayStatus =
  | 'Backlog'
  | 'Assigned'
  | 'In progress'
  | 'Awaiting CoS review'
  | 'Revision required'
  | 'Awaiting owner approval'
  | 'Approved'
  | 'Completed'
  | 'Blocked'
  | 'Deferred'
  | 'Cancelled';

export type PriorityLevel = 'critical' | 'high' | 'medium' | 'low';
export type AuthorityTier = 'level_1' | 'level_2' | 'level_3';
export type ApprovalScope =
  | 'draft_preparation'
  | 'product_investment'
  | 'pricing_or_discount'
  | 'live_listing_publish'
  | 'external_communication'
  | 'expenditure'
  | 'protected_memory_change'
  | 'system_architecture_change';

export type DriveSyncStatus = 'Synced' | 'Pending' | 'Failed' | 'Conflict detected' | 'Read-only';
export type CommandMode = 'demonstration' | 'production';
export type NavSection = 'overview' | 'tasks' | 'initiatives' | 'agents' | 'reviews' | 'briefing';

export interface DeliverableArtifact {
  id: string;
  title: string;
  type: 'report' | 'specification' | 'spreadsheet' | 'listing_draft' | 'campaign_brief' | 'qa_report' | 'recommendation';
  version: number;
  submitted_by: AgentId;
  submitted_at: string;
  drive_file_id: string;
  drive_layer: string;
  summary: string;
  supporting_evidence: string[];
  limitations: string[];
  commercial_implications?: string;
  risks?: string[];
  task_id?: string;
}

export interface ReviewCommentEntry {
  id: string;
  timestamp: string;
  reviewer: AgentId;
  action: string;
  deliverable_version: number;
  comments: string;
  deficiencies?: string[];
  corrective_actions?: string[];
}

export interface ActivityEntry {
  id: string;
  timestamp: string;
  actor: AgentId;
  category: string;
  summary: string;
  material: boolean;
  related_id?: string;
}

export interface QualityReviewRecord {
  id: string;
  title: string;
  status: 'in_review' | 'completed' | 'remediation_required';
  review_type: 'educational_qa' | 'deliverable_qa';
  target_record_id: string;
  reviewer: AgentId;
  verdict: 'pass' | 'fail' | 'needs_revision';
  findings: string[];
  blocking_issues: string[];
  updated_at: string;
  drive_file_id: string;
  phonics_scope_checked?: string;
}

export interface TaskRecord {
  id: string;
  title: string;
  status: string;
  approval_status: string;
  record_version: number;
  initiative_id: string;
  initiative_title?: string;
  assigned_to: AgentId;
  owner: AgentId;
  created_by: AgentId;
  created_at: string;
  updated_at: string;
  objective: string;
  deliverables: string[];
  acceptance_criteria: string[];
  dependencies: string[];
  related_records: string[];
  evidence_refs: string[];
  display_status: TaskDisplayStatus;
  review_status: string;
  review_authority: AuthorityTier;
  priority: PriorityLevel;
  due_date: string | null;
  next_action: string;
  expected_deliverable: string;
  applicable_skills: string[];
  estimated_effort: string;
  approval_requirements: string;
  operating_boundaries: string[];
  assignment_state: 'prepared_draft' | 'delegated';
  execution_status: string;
  drive_file_id: string;
  drive_records: Array<{ file_id: string; label: string; layer: string }>;
  requires_educational_qa: boolean;
  educational_qa_id?: string | null;
  educational_qa?: QualityReviewRecord | null;
  submitted_deliverables: DeliverableArtifact[];
  review_history: ReviewCommentEntry[];
  activity_log: ActivityEntry[];
}

export interface InitiativeStageItem {
  key: string;
  label: string;
  status: 'completed' | 'current' | 'upcoming' | 'blocked';
}

export interface InitiativeRecord {
  id: string;
  title: string;
  status: string;
  approval_status: string;
  authority_tier: AuthorityTier;
  priority_score: number;
  acceptance_criteria: string[];
  assigned_agents: AgentId[];
  blockers: string[];
  evidence_refs: string[];
  record_version: number;
  business_objective: string;
  expected_commercial_benefit: string;
  coordinator: AgentId;
  current_stage: string;
  stage_progression: InitiativeStageItem[];
  next_action: string;
  next_decision_required: string;
  expected_completion_date: string | null;
  drive_file_id: string;
  evidence_summaries: Array<{ id: string; title: string; source: string; validation_status: string }>;
  task_total?: number;
  task_completed?: number;
  outstanding_dependencies?: string[];
  tasks?: TaskRecord[];
  approvals?: ApprovalRecord[];
  deliverables?: DeliverableArtifact[];
}

export interface ApprovalRecord {
  id: string;
  title: string;
  status: string;
  approval_status: string;
  scope: ApprovalScope;
  authority_tier: 'level_2' | 'level_3';
  target_record_id: string;
  target_record_version: number;
  approved_by: string;
  expires_at: string;
  conditions: string[];
  record_version: number;
  created_at: string;
  updated_at: string;
  decision_required: string;
  why_it_matters: string;
  responsible_agent: AgentId;
  cos_recommendation: string;
  supporting_evidence: string[];
  available_alternatives: string[];
  expected_commercial_benefit: string;
  estimated_cost: string;
  estimated_owner_effort: string;
  risks_and_delay_consequences: string;
  priority: PriorityLevel;
  time_sensitivity: string;
  deliverable_links: Array<{ title: string; drive_file_id: string; layer: string; version: number }>;
  owner_decision_state: 'pending' | 'approved' | 'rejected' | 'more_info_requested' | 'deferred';
  owner_comments?: string;
  drive_file_id: string;
}

export interface AgentProfileView {
  id: AgentId;
  name: string;
  department: string;
  role_type: 'orchestrator' | 'specialist' | 'on_demand_skill';
  authority_level: string;
  reports_to: string;
  version: string;
  status: string;
  mission: string;
  responsibilities: string[];
  applicable_skills: string[];
  allowed_actions: string[];
  working_memory_ref: {
    folder_label: string;
    drive_file_id: string;
  };
  recent_performance: {
    completed_30d: number;
    revision_rate: string;
    last_activity_at: string;
    last_activity_summary: string;
  };
  current_assignments: TaskRecord[];
  prioritized_queue: TaskRecord[];
  completed_assignments: TaskRecord[];
  awaiting_review: TaskRecord[];
  blockers: TaskRecord[];
  qa_reviews: QualityReviewRecord[];
}

export interface OverviewResponse {
  indicators: {
    active_tasks: number;
    awaiting_cos_review: number;
    awaiting_owner_approval: number;
    blocked_tasks: number;
    completed_this_week: number;
  };
  owner_attention_required: ApprovalRecord[];
  current_priorities: InitiativeRecord[];
  agent_activity: Array<{
    agent_id: AgentId;
    name: string;
    role_type: 'orchestrator' | 'specialist' | 'on_demand_skill';
    current_assignment: string;
    active_count: number;
    awaiting_review_count: number;
    blocked_count: number;
    last_activity_at: string;
    last_activity_summary: string;
  }>;
  recent_developments: ActivityEntry[];
}

export interface WeeklyBriefing {
  id: string;
  week_label: string;
  prepared_by: AgentId;
  prepared_at: string;
  drive_file_id: string;
  executive_summary: string;
  business_achievements: string[];
  research_findings: Array<{ title: string; finding: string; evidence_ref: string }>;
  commercial_opportunities: Array<{ title: string; impact: string; stage: string }>;
  tasks_completed: Array<{ task_id: string; title: string; agent: AgentId; outcome: string }>;
  initiatives_progressing: Array<{ initiative_id: string; title: string; stage: string; progress: string }>;
  outstanding_blockers: Array<{ record_id: string; summary: string; owner_needed: boolean }>;
  owner_decisions_required: Array<{ approval_id: string; decision: string; time_sensitivity: string; effort: string }>;
  next_week_priorities: string[];
  lessons_learned: string[];
}

export interface InstructionPlanProposal {
  source: 'gemini_ai' | 'manual_template';
  model?: string;
  instruction: string;
  objective_interpretation: string;
  proposed_initiative: {
    title: string;
    business_objective: string;
    expected_commercial_benefit: string;
    priority_score: number;
    authority_tier: AuthorityTier;
  };
  relevant_agents: AgentId[];
  proposed_assignments: Array<{
    title: string;
    assigned_to: AgentId;
    objective: string;
    expected_deliverable: string;
    acceptance_criteria: string[];
    dependencies: string[];
    priority: PriorityLevel;
    requires_educational_qa: boolean;
    review_authority: AuthorityTier;
  }>;
  approval_requirements: Array<{
    scope: ApprovalScope;
    reason: string;
    requires_owner_approval: boolean;
  }>;
  execution_notice: string;
}

export interface SystemStatus {
  mode: CommandMode;
  drive_sync_status: DriveSyncStatus;
  drive_connected: boolean;
  drive_message: string;
  agent_execution_connected: boolean;
  agent_execution_message: string;
  ai_planner_configured: boolean;
  repo_validation_errors: string[];
  schemas_loaded: string[];
  last_verified_at: string;
}

export const AGENT_LABELS: Record<AgentId, string> = {
  owner: 'Business Owner',
  'agent-chief-of-staff': 'Chief of Staff',
  'agent-customer-intelligence': 'Customer Intelligence',
  'agent-product-innovation': 'Product Innovation',
  'agent-seo-marketplace': 'SEO & Marketplace',
  'agent-aeo-brand-authority': 'AEO & Brand Authority',
  'agent-faceless-marketing': 'Faceless Marketing',
  'skill-educational-quality-assurance': 'Educational QA (Independent)',
};

export const SCOPE_LABELS: Record<ApprovalScope, string> = {
  draft_preparation: 'Draft preparation',
  product_investment: 'Product development investment',
  pricing_or_discount: 'Pricing or discount change',
  live_listing_publish: 'Live listing change',
  external_communication: 'External marketing / communication',
  expenditure: 'Financial expenditure',
  protected_memory_change: 'Protected memory change',
  system_architecture_change: 'Material technical change',
};

export const ALL_TASK_DISPLAY_STATUSES: TaskDisplayStatus[] = [
  'Backlog',
  'Assigned',
  'In progress',
  'Awaiting CoS review',
  'Revision required',
  'Awaiting owner approval',
  'Approved',
  'Completed',
  'Blocked',
  'Deferred',
  'Cancelled',
];

export function statusColorClass(status: string): string {
  const s = status.toLowerCase();
  if (s.includes('completed') || s.includes('approved') || s === 'pass' || s === 'synced' || s === 'cos_accepted' || s === 'qa_passed') {
    return 'text-emerald-700';
  }
  if (s.includes('blocked') || s.includes('fail') || s.includes('rejected') || s === 'critical' || s.includes('conflict')) {
    return 'text-red-700';
  }
  if (s.includes('awaiting') || s.includes('revision') || s.includes('pending') || s.includes('read-only') || s === 'high' || s === 'needs_revision') {
    return 'text-amber-700';
  }
  if (s.includes('progress') || s.includes('assigned') || s.includes('researching')) {
    return 'text-blue-700';
  }
  return 'text-slate-500';
}

export function formatShortDate(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

export function formatTimestamp(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
}

export function formatReviewStatus(rs: string): string {
  const map: Record<string, string> = {
    not_submitted: 'Not submitted',
    awaiting_cos_review: 'Awaiting CoS review',
    revision_required: 'Revision required',
    cos_accepted: 'CoS accepted',
    awaiting_educational_qa: 'Awaiting Educational QA',
    qa_passed: 'Educational QA passed',
    qa_failed: 'Educational QA failed',
    escalated_to_owner: 'Escalated to owner',
    rejected: 'Rejected',
  };
  return map[rs] ?? rs.replace(/_/g, ' ');
}

export function formatAuthorityTier(tier: AuthorityTier): string {
  if (tier === 'level_1') return 'Level 1 · Autonomous';
  if (tier === 'level_2') return 'Level 2 · CoS';
  return 'Level 3 · Owner';
}
