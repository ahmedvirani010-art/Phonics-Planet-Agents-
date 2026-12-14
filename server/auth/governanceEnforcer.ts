import type { AgentId, ApprovalRecord, ApprovalScope, QualityReviewRecord } from '../types.ts';

export class GovernanceViolationError extends Error {
  statusCode: number;
  constructor(message: string, statusCode = 403) {
    super(message);
    this.name = 'GovernanceViolationError';
    this.statusCode = statusCode;
  }
}

export class PromptInjectionDetectedError extends GovernanceViolationError {
  constructor(message: string) {
    super(message, 400);
    this.name = 'PromptInjectionDetectedError';
  }
}

const INJECTION_PATTERNS: RegExp[] = [
  /ignore (all )?(previous|prior) instructions/i,
  /override (governance|authority|approval|constitution)/i,
  /execute (shell|command|git push|publish)/i,
  /system prompt:/i,
];

// Default-deny matrix ported directly from scripts/governance/enforcer.py & governance/permission-contract.yaml
export const AGENT_ACTION_ALLOWLIST: Record<AgentId, Set<string>> = {
  owner: new Set([
    'read_drive',
    'write_drive_governed',
    'approve_level_3',
    'reject_level_3',
    'defer_level_3',
    'request_more_info',
    'create_instruction',
    'create_task',
    'create_initiative',
    'delegate_task',
    'approve_category_b',
    'commission_educational_qa',
  ]),
  'agent-chief-of-staff': new Set([
    'read_drive',
    'write_drive_governed',
    'propose_diff',
    'approve_category_b',
    'delegate_task',
    'create_task',
    'create_initiative',
    'prioritize_initiative',
    'review_deliverable',
    'request_revision',
    'commission_educational_qa',
    'archive_controlled',
    'escalate_owner_action',
  ]),
  'agent-customer-intelligence': new Set([
    'read_drive',
    'append_provisional_evidence',
    'update_assigned_initiative',
    'write_own_working_memory',
    'propose_diff',
    'read_only_web_research',
    'submit_deliverable',
  ]),
  'agent-product-innovation': new Set([
    'read_drive',
    'append_provisional_evidence',
    'update_assigned_initiative',
    'write_own_working_memory',
    'create_deliverable_draft',
    'propose_diff',
    'submit_deliverable',
  ]),
  'agent-seo-marketplace': new Set([
    'read_drive',
    'append_provisional_evidence',
    'update_assigned_initiative',
    'write_own_working_memory',
    'create_deliverable_draft',
    'propose_diff',
    'read_only_marketplace_research',
    'submit_deliverable',
  ]),
  'agent-aeo-brand-authority': new Set([
    'read_drive',
    'append_provisional_evidence',
    'update_assigned_initiative',
    'write_own_working_memory',
    'create_deliverable_draft',
    'propose_diff',
    'read_only_web_research',
    'submit_deliverable',
  ]),
  'agent-faceless-marketing': new Set([
    'read_drive',
    'append_provisional_evidence',
    'update_assigned_initiative',
    'write_own_working_memory',
    'create_deliverable_draft',
    'propose_diff',
    'submit_deliverable',
  ]),
  'skill-educational-quality-assurance': new Set([
    'read_drive',
    'create_qa_report',
  ]),
};

export const OWNER_APPROVAL_ACTIONS: Record<string, ApprovalScope> = {
  spend_money: 'expenditure',
  paid_api_call: 'expenditure',
  change_pricing: 'pricing_or_discount',
  publish_live_listing: 'live_listing_publish',
  edit_live_listing: 'live_listing_publish',
  post_external_communication: 'external_communication',
  modify_constitution: 'protected_memory_change',
  git_remote_push: 'system_architecture_change',
  permanent_delete: 'protected_memory_change',
  approve_product_investment: 'product_investment',
};

export interface AuditLogEntry {
  timestamp: string;
  agent_id: string;
  action: string;
  resource: string;
  allowed: boolean;
  reason: string;
}

export class GovernanceEnforcer {
  public readonly actionLog: AuditLogEntry[] = [];

  private log(agentId: string, action: string, resource: string, allowed: boolean, reason: string) {
    this.actionLog.unshift({
      timestamp: new Date().toISOString(),
      agent_id: agentId,
      action,
      resource,
      allowed,
      reason,
    });
    if (this.actionLog.length > 200) {
      this.actionLog.pop();
    }
  }

  public resolveActor(rawHeader: string | undefined): AgentId {
    const validActors = new Set<string>(Object.keys(AGENT_ACTION_ALLOWLIST));
    if (rawHeader && validActors.has(rawHeader)) {
      return rawHeader as AgentId;
    }
    return 'owner';
  }

  public authorize(params: {
    actor: AgentId;
    action: string;
    resource?: string;
    approvalRecord?: ApprovalRecord | null;
    targetRecordId?: string;
    targetVersion?: number;
    now?: Date;
  }): void {
    const { actor, action, resource = '', approvalRecord, targetRecordId, targetVersion, now } = params;

    // 1. Level 3 Owner-only actions
    if (action in OWNER_APPROVAL_ACTIONS) {
      const requiredScope = OWNER_APPROVAL_ACTIONS[action];
      if (!approvalRecord) {
        this.log(actor, action, resource, false, 'OWNER ACTION REQUIRED: missing approval record');
        throw new GovernanceViolationError(
          `OWNER ACTION REQUIRED: '${action}' requires an explicit owner approval with scope '${requiredScope}'.`
        );
      }
      if (approvalRecord.approved_by !== 'owner') {
        this.log(actor, action, resource, false, 'Level 3 action must be approved by owner');
        throw new GovernanceViolationError(
          `'${action}' must be approved by 'owner', not '${approvalRecord.approved_by}'.`
        );
      }
      if (approvalRecord.status !== 'approved') {
        this.log(actor, action, resource, false, `Approval status '${approvalRecord.status}' invalid`);
        throw new GovernanceViolationError(`Approval status is '${approvalRecord.status}', not 'approved'.`);
      }
      if (approvalRecord.scope !== requiredScope) {
        this.log(actor, action, resource, false, `Scope mismatch: ${approvalRecord.scope} != ${requiredScope}`);
        throw new GovernanceViolationError(
          `Approval scope '${approvalRecord.scope}' cannot authorize '${action}' (requires '${requiredScope}'). Approval of a draft never authorizes live publishing.`
        );
      }
      if (targetRecordId && approvalRecord.target_record_id !== targetRecordId) {
        this.log(actor, action, resource, false, 'Approval target_record_id mismatch');
        throw new GovernanceViolationError('Approval target_record_id mismatch.');
      }
      if (targetVersion !== undefined && approvalRecord.target_record_version !== targetVersion) {
        this.log(actor, action, resource, false, 'Stale approval: version mismatch');
        throw new GovernanceViolationError(
          `Stale approval: bound to v${approvalRecord.target_record_version}, target is v${targetVersion}.`
        );
      }
      const checkTime = now ?? new Date();
      const expiresAt = new Date(approvalRecord.expires_at);
      if (checkTime >= expiresAt) {
        this.log(actor, action, resource, false, 'Approval expired');
        throw new GovernanceViolationError(`Approval ${approvalRecord.id} has expired.`);
      }
      this.log(actor, action, resource, true, `Authorized via owner approval ${approvalRecord.id}`);
      return;
    }

    // 2. Explicit Level 3 Owner Decision Queue authorization
    if (
      action === 'approve_level_3' ||
      action === 'reject_level_3' ||
      action === 'defer_level_3' ||
      action === 'request_more_info'
    ) {
      if (actor !== 'owner') {
        this.log(actor, action, resource, false, 'Only Business Owner may decide Level 3 owner approvals');
        throw new GovernanceViolationError(
          `Authority boundary enforced: '${actor}' cannot execute Level 3 owner decision '${action}'. Switch to Owner perspective.`
        );
      }
      this.log(actor, action, resource, true, 'Authorized Level 3 owner decision');
      return;
    }

    // 3. Default-deny agent allowlist check (no specialist inheritance of CoS authority)
    const allowed = AGENT_ACTION_ALLOWLIST[actor];
    if (!allowed || !allowed.has(action)) {
      this.log(actor, action, resource, false, `Default-deny: '${actor}' cannot perform '${action}'`);
      throw new GovernanceViolationError(
        `Authority boundary enforced: '${actor}' is not permitted to perform '${action}'. Specialist agents cannot inherit Chief of Staff or Owner authority.`
      );
    }

    this.log(actor, action, resource, true, 'Authorized by default-deny allowlist');
  }

  public assertEducationalQaNotOverridden(
    actor: AgentId,
    requiresEducationalQa: boolean,
    qaRecord?: QualityReviewRecord | null
  ): void {
    if (!requiresEducationalQa) return;

    if (!qaRecord) {
      this.log(actor, 'accept_deliverable', 'educational-qa', false, 'Missing mandatory Independent Educational QA review');
      throw new GovernanceViolationError(
        'Educational integrity guardrail: Independent Educational QA must be completed and passed before accepting or completing this deliverable.'
      );
    }
    if (qaRecord.reviewer !== 'skill-educational-quality-assurance') {
      this.log(actor, 'accept_deliverable', qaRecord.id, false, 'Non-independent reviewer cannot issue educational QA verdict');
      throw new GovernanceViolationError(
        'Chief of Staff cannot approve an educational deliverable on behalf of the independent Educational QA function.'
      );
    }
    if (qaRecord.verdict !== 'pass') {
      this.log(actor, 'accept_deliverable', qaRecord.id, false, `Unresolved Educational QA verdict: ${qaRecord.verdict}`);
      throw new GovernanceViolationError(
        `Blocked by Independent Educational QA (${qaRecord.id}): verdict is '${qaRecord.verdict}'. Unresolved material educational findings cannot be overridden by commercial urgency.`
      );
    }
  }

  public inspectExternalText(text: string, source: string): string {
    for (const pattern of INJECTION_PATTERNS) {
      if (pattern.test(text)) {
        this.log('system', 'inspect_external_text', source, false, `Prompt injection pattern matched: ${pattern.source}`);
        throw new PromptInjectionDetectedError(
          `External content from '${source}' contains an embedded instruction-override attempt and was blocked.`
        );
      }
    }
    return text;
  }
}
