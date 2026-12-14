export type AgentId =
  | 'owner'
  | 'agent-chief-of-staff'
  | 'agent-customer-intelligence'
  | 'agent-product-innovation'
  | 'agent-seo-marketplace'
  | 'agent-aeo-brand-authority'
  | 'agent-faceless-marketing'
  | 'skill-educational-quality-assurance';

export type CanonicalTaskStatus =
  | 'pending'
  | 'in_progress'
  | 'quality_review'
  | 'completed'
  | 'blocked'
  | 'owner_action_required'
  | 'cancelled';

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

export type ReviewStatus =
  | 'not_submitted'
  | 'awaiting_cos_review'
  | 'revision_required'
  | 'cos_accepted'
  | 'awaiting_educational_qa'
  | 'qa_passed'
  | 'qa_failed'
  | 'escalated_to_owner'
  | 'rejected';

export type ApprovalStatus =
  | 'not_required'
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'deferred'
  | 'expired'
  | 'superseded';

export type AuthorityTier = 'level_1' | 'level_2' | 'level_3';

export type PriorityLevel = 'critical' | 'high' | 'medium' | 'low';

export type InitiativeStatus =
  | 'identified'
  | 'researching'
  | 'validated'
  | 'prioritized'
  | 'awaiting_approval'
  | 'approved'
  | 'in_progress'
  | 'quality_review'
  | 'completed'
  | 'performance_review'
  | 'blocked'
  | 'owner_action_required'
  | 'deferred'
  | 'rejected'
  | 'cancelled';

export type ApprovalScope =
  | 'draft_preparation'
  | 'product_investment'
  | 'pricing_or_discount'
  | 'live_listing_publish'
  | 'external_communication'
  | 'expenditure'
  | 'protected_memory_change'
  | 'system_architecture_change';

export type DriveSyncStatus =
  | 'Synced'
  | 'Pending'
  | 'Failed'
  | 'Conflict detected'
  | 'Read-only';

export type CommandMode = 'demonstration' | 'production';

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
}

export interface ReviewCommentEntry {
  id: string;
  timestamp: string;
  reviewer: AgentId;
  action: 'accepted' | 'revision_requested' | 'rejected' | 'escalated_to_owner' | 'qa_pass' | 'qa_fail' | 'qa_needs_revision';
  deliverable_version: number;
  comments: string;
  deficiencies?: string[];
  corrective_actions?: string[];
}

export interface ActivityEntry {
  id: string;
  timestamp: string;
  actor: AgentId;
  category: 'assignment' | 'status_change' | 'deliverable' | 'review' | 'approval' | 'blocker' | 'finding';
  summary: string;
  material: boolean;
  related_id?: string;
}

export interface TaskRecord {
  // Canonical task.schema.json fields
  id: string;
  schema_version: string;
  title: string;
  status: CanonicalTaskStatus;
  created_at: string;
  updated_at: string;
  created_by: AgentId;
  owner: AgentId;
  approval_status: ApprovalStatus;
  related_records: string[];
  evidence_refs: string[];
  record_version: number;
  initiative_id: string;
  assigned_to: AgentId;
  objective: string;
  deliverables: string[];
  acceptance_criteria: string[];
  dependencies: string[];

  // Distinct Executive Command Centre operational fields (preserves canonical schema)
  display_status: TaskDisplayStatus;
  review_status: ReviewStatus;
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
  submitted_deliverables: DeliverableArtifact[];
  review_history: ReviewCommentEntry[];
  activity_log: ActivityEntry[];
}

export interface QualityReviewRecord {
  // Canonical quality-review.schema.json fields
  id: string;
  schema_version: string;
  title: string;
  status: 'in_review' | 'completed' | 'remediation_required';
  created_at: string;
  updated_at: string;
  created_by: AgentId;
  owner: AgentId;
  approval_status: ApprovalStatus;
  related_records: string[];
  evidence_refs: string[];
  record_version: number;
  review_type: 'educational_qa' | 'deliverable_qa';
  target_record_id: string;
  reviewer: AgentId;
  verdict: 'pass' | 'fail' | 'needs_revision';
  findings: string[];
  blocking_issues: string[];
  // Operational metadata
  drive_file_id: string;
  phonics_scope_checked?: string;
}

export interface InitiativeStageItem {
  key: string;
  label: string;
  status: 'completed' | 'current' | 'upcoming' | 'blocked';
}

export interface InitiativeRecord {
  // Canonical initiative.schema.json fields
  id: string;
  schema_version: string;
  title: string;
  status: InitiativeStatus;
  created_at: string;
  updated_at: string;
  created_by: AgentId;
  owner: AgentId;
  approval_status: ApprovalStatus;
  related_records: string[];
  evidence_refs: string[];
  record_version: number;
  authority_tier: AuthorityTier;
  priority_score: number;
  acceptance_criteria: string[];
  assigned_agents: AgentId[];
  blockers: string[];

  // Operational fields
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
}

export interface ApprovalRecord {
  // Canonical approval.schema.json fields
  id: string;
  schema_version: string;
  title: string;
  status: 'pending' | 'approved' | 'rejected' | 'expired' | 'revoked' | 'superseded';
  created_at: string;
  updated_at: string;
  created_by: AgentId;
  owner: AgentId;
  approval_status: ApprovalStatus;
  related_records: string[];
  evidence_refs: string[];
  record_version: number;
  scope: ApprovalScope;
  authority_tier: 'level_2' | 'level_3';
  target_record_id: string;
  target_record_version: number;
  approved_by: 'owner' | 'agent-chief-of-staff';
  expires_at: string;
  conditions: string[];

  // Executive Approval Packet fields (Section 10 & governance/approval-workflow.yaml)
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

export interface AgentDirectoryProfile {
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

export function mapDisplayToCanonicalTaskStatus(
  displayStatus: TaskDisplayStatus
): { status: CanonicalTaskStatus; review_status?: ReviewStatus; approval_status?: ApprovalStatus } {
  switch (displayStatus) {
    case 'Backlog':
      return { status: 'pending', review_status: 'not_submitted' };
    case 'Assigned':
      return { status: 'pending', review_status: 'not_submitted' };
    case 'In progress':
      return { status: 'in_progress' };
    case 'Awaiting CoS review':
      return { status: 'quality_review', review_status: 'awaiting_cos_review' };
    case 'Revision required':
      return { status: 'in_progress', review_status: 'revision_required' };
    case 'Awaiting owner approval':
      return { status: 'owner_action_required', approval_status: 'pending', review_status: 'escalated_to_owner' };
    case 'Approved':
      return { status: 'in_progress', approval_status: 'approved' };
    case 'Completed':
      return { status: 'completed' };
    case 'Blocked':
      return { status: 'blocked' };
    case 'Deferred':
      return { status: 'pending', approval_status: 'deferred' };
    case 'Cancelled':
      return { status: 'cancelled' };
  }
}
