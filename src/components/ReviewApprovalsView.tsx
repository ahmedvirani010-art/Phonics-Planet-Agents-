import React, { useState } from 'react';
import {
  AGENT_LABELS,
  SCOPE_LABELS,
  formatShortDate,
  formatTimestamp,
  statusColorClass,
  type AgentId,
  type ApprovalRecord,
  type ApprovalScope,
  type QualityReviewRecord,
  type TaskRecord,
} from '../types';

interface ReviewApprovalsViewProps {
  actor: AgentId;
  ownerApprovals: ApprovalRecord[];
  cosReviewQueue: TaskRecord[];
  qualityReviews: QualityReviewRecord[];
  initialTab?: 'owner' | 'cos';
  highlightedApprovalId?: string | null;
  onDecideApproval: (
    approvalId: string,
    payload: { decision: 'approve' | 'reject' | 'request_more_info' | 'defer'; comments?: string; conditions?: string[] }
  ) => Promise<void>;
  onReviewTask: (taskId: string, payload: Record<string, unknown>) => Promise<void>;
  onCommissionQa: (taskId: string) => Promise<void>;
  onRecordQaVerdict: (
    qaId: string,
    payload: { verdict: 'pass' | 'fail' | 'needs_revision'; findings: string[]; blocking_issues: string[] }
  ) => Promise<void>;
}

export const ReviewApprovalsView: React.FC<ReviewApprovalsViewProps> = ({
  actor,
  ownerApprovals,
  cosReviewQueue,
  initialTab = 'owner',
  highlightedApprovalId,
  onDecideApproval,
  onReviewTask,
  onCommissionQa,
  onRecordQaVerdict,
}) => {
  const [activeTab, setActiveTab] = useState<'owner' | 'cos'>(initialTab);
  const [showResolved, setShowResolved] = useState(false);

  React.useEffect(() => {
    if (highlightedApprovalId) {
      setActiveTab('owner');
    }
  }, [highlightedApprovalId]);

  const pendingApprovals = ownerApprovals.filter((a) => a.owner_decision_state === 'pending');
  const resolvedApprovals = ownerApprovals.filter((a) => a.owner_decision_state !== 'pending');
  const displayedApprovals = showResolved ? ownerApprovals : pendingApprovals;

  return (
    <div className="space-y-5">
      {/* Segmented header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center bg-slate-100 p-0.5 rounded-lg">
          <button
            type="button"
            onClick={() => setActiveTab('owner')}
            className={`px-4 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap cursor-pointer ${
              activeTab === 'owner' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Owner Approval Queue ({pendingApprovals.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('cos')}
            className={`px-4 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap cursor-pointer ${
              activeTab === 'cos' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Chief of Staff Review Queue ({cosReviewQueue.length})
          </button>
        </div>

        {activeTab === 'owner' && resolvedApprovals.length > 0 && (
          <label className="flex items-center gap-2 text-xs text-slate-600 cursor-pointer">
            <input
              type="checkbox"
              checked={showResolved}
              onChange={(e) => setShowResolved(e.target.checked)}
            />
            <span>Show resolved decisions ({resolvedApprovals.length})</span>
          </label>
        )}
      </div>

      {activeTab === 'owner' ? (
        <div className="space-y-4">
          {actor !== 'owner' && (
            <div className="bg-amber-50 border border-amber-200 rounded-lg px-4 py-2.5 text-xs text-amber-900">
              You are currently viewing as <strong>{AGENT_LABELS[actor]}</strong>. Level 3 approval decisions are enforced server-side for the Business Owner only. Switch the perspective control in the top bar to Owner to approve or reject.
            </div>
          )}

          {displayedApprovals.length === 0 ? (
            <div className="bg-white border border-slate-200 rounded-lg px-6 py-12 text-center">
              <p className="text-sm font-medium text-slate-900">Owner Approval Queue is clear</p>
              <p className="text-xs text-slate-500 mt-1">
                No Level 3 decisions require your attention. Silence or inactivity is never treated as approval.
              </p>
            </div>
          ) : (
            displayedApprovals.map((apr) => (
              <OwnerApprovalCard
                key={apr.id}
                approval={apr}
                highlighted={apr.id === highlightedApprovalId}
                onDecide={(payload) => onDecideApproval(apr.id, payload)}
              />
            ))
          )}
        </div>
      ) : (
        <div className="space-y-4">
          {cosReviewQueue.length === 0 ? (
            <div className="bg-white border border-slate-200 rounded-lg px-6 py-12 text-center">
              <p className="text-sm font-medium text-slate-900">No deliverables awaiting Chief of Staff review</p>
              <p className="text-xs text-slate-500 mt-1">
                Submitted specialist deliverables and QA-gated items appear here for review and revision routing.
              </p>
            </div>
          ) : (
            cosReviewQueue.map((task) => (
              <CosReviewCard
                key={task.id}
                task={task}
                actor={actor}
                onReview={(payload) => onReviewTask(task.id, payload)}
                onCommissionQa={() => onCommissionQa(task.id)}
                onRecordQaVerdict={onRecordQaVerdict}
              />
            ))
          )}
        </div>
      )}
    </div>
  );
};

const OwnerApprovalCard: React.FC<{
  approval: ApprovalRecord;
  highlighted: boolean;
  onDecide: (payload: {
    decision: 'approve' | 'reject' | 'request_more_info' | 'defer';
    comments?: string;
    conditions?: string[];
  }) => Promise<void>;
}> = ({ approval, highlighted, onDecide }) => {
  const [comments, setComments] = useState(approval.owner_comments ?? '');
  const [conditionsText, setConditionsText] = useState(approval.conditions.join('\n'));
  const [busy, setBusy] = useState(false);

  const isPending = approval.owner_decision_state === 'pending';

  const trigger = async (decision: 'approve' | 'reject' | 'request_more_info' | 'defer') => {
    setBusy(true);
    try {
      await onDecide({
        decision,
        comments,
        conditions: conditionsText
          .split('\n')
          .map((s) => s.trim())
          .filter(Boolean),
      });
    } finally {
      setBusy(false);
    }
  };

  return (
    <article
      className={`bg-white border rounded-lg overflow-hidden ${
        highlighted ? 'border-slate-900 ring-1 ring-slate-900/10' : 'border-slate-200'
      }`}
    >
      {/* Header */}
      <div className="px-6 py-4 border-b border-slate-200 flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
            <span className="font-mono text-slate-700">{approval.id}</span>
            <span>·</span>
            <span className="font-medium text-slate-800">{SCOPE_LABELS[approval.scope]}</span>
            <span>·</span>
            <span>{AGENT_LABELS[approval.responsible_agent]}</span>
            <span>·</span>
            <span className={`font-medium capitalize ${statusColorClass(approval.priority)}`}>
              {approval.priority} priority
            </span>
            <span>·</span>
            <span>
              Bound to <span className="font-mono">{approval.target_record_id} v{approval.target_record_version}</span>
            </span>
          </div>
          <h3 className="text-base font-semibold text-slate-900">{approval.decision_required}</h3>
        </div>
        <div className="text-right text-xs shrink-0 space-y-0.5">
          <div className={`font-semibold capitalize ${statusColorClass(approval.owner_decision_state)}`}>
            {approval.owner_decision_state.replace(/_/g, ' ')}
          </div>
          <div className="text-slate-500">
            {approval.time_sensitivity} · Expires {formatShortDate(approval.expires_at)}
          </div>
        </div>
      </div>

      {/* 8-point executive decision brief */}
      <div className="px-6 py-5 grid grid-cols-1 lg:grid-cols-2 gap-x-8 gap-y-4 text-xs">
        <div>
          <h4 className="font-semibold text-slate-900 mb-1">Why it matters</h4>
          <p className="text-slate-700 leading-relaxed">{approval.why_it_matters}</p>
        </div>

        <div>
          <h4 className="font-semibold text-slate-900 mb-1">Chief of Staff recommendation</h4>
          <p className="text-slate-800 leading-relaxed">{approval.cos_recommendation}</p>
        </div>

        <div>
          <h4 className="font-semibold text-slate-900 mb-1">Supporting evidence</h4>
          <ul className="list-disc pl-4 space-y-1 text-slate-700">
            {approval.supporting_evidence.map((ev, i) => (
              <li key={i}>{ev}</li>
            ))}
          </ul>
        </div>

        <div>
          <h4 className="font-semibold text-slate-900 mb-1">Available alternatives</h4>
          <ul className="list-disc pl-4 space-y-1 text-slate-700">
            {approval.available_alternatives.map((alt, i) => (
              <li key={i}>{alt}</li>
            ))}
          </ul>
        </div>

        <div>
          <h4 className="font-semibold text-slate-900 mb-1">Expected commercial benefit</h4>
          <p className="text-slate-700">{approval.expected_commercial_benefit}</p>
        </div>

        <div>
          <h4 className="font-semibold text-slate-900 mb-1">Estimated cost & owner effort</h4>
          <p className="text-slate-700">
            <span className="font-medium text-slate-900">{approval.estimated_cost}</span> · {approval.estimated_owner_effort}
          </p>
        </div>

        <div className="lg:col-span-2">
          <h4 className="font-semibold text-slate-900 mb-1">Risks & consequences of delay</h4>
          <p className="text-slate-700 leading-relaxed">{approval.risks_and_delay_consequences}</p>
        </div>

        {/* Supporting deliverables links */}
        {approval.deliverable_links.length > 0 && (
          <div className="lg:col-span-2 pt-2 border-t border-slate-100">
            <h4 className="font-semibold text-slate-900 mb-1.5">Linked supporting deliverables (Google Drive)</h4>
            <div className="flex flex-wrap gap-x-6 gap-y-1 text-slate-600">
              {approval.deliverable_links.map((d) => (
                <span key={d.drive_file_id}>
                  <span className="font-medium text-slate-800">{d.title}</span> (v{d.version}) ·{' '}
                  <span className="font-mono text-[11px] text-slate-500">{d.drive_file_id}</span>
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Action footer */}
      <div className="px-6 py-4 bg-slate-50 border-t border-slate-200 space-y-3 text-xs">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div>
            <label className="block text-slate-600 font-medium mb-1">Owner comments (optional)</label>
            <input
              disabled={!isPending || busy}
              value={comments}
              onChange={(e) => setComments(e.target.value)}
              placeholder="Add rationale or guidance for the Chief of Staff..."
              className="w-full px-3 py-1.5 bg-white border border-slate-200 rounded-md disabled:bg-slate-100"
            />
          </div>
          <div>
            <label className="block text-slate-600 font-medium mb-1">Approval conditions (optional, one per line)</label>
            <input
              disabled={!isPending || busy}
              value={conditionsText}
              onChange={(e) => setConditionsText(e.target.value)}
              placeholder="e.g. Confirm QA pass prior to VA payment"
              className="w-full px-3 py-1.5 bg-white border border-slate-200 rounded-md disabled:bg-slate-100"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <span className="text-[11px] text-slate-500">
            Approval applies strictly to <span className="font-mono">{approval.scope}</span> on{' '}
            <span className="font-mono">{approval.target_record_id} v{approval.target_record_version}</span>. Draft approval never authorizes live publishing.
          </span>

          {isPending ? (
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => trigger('approve')}
                className="px-4 py-1.5 font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md cursor-pointer"
              >
                Approve
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => trigger('request_more_info')}
                className="px-3.5 py-1.5 font-medium text-slate-800 bg-white border border-slate-300 hover:bg-slate-50 rounded-md cursor-pointer"
              >
                Request more info
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => trigger('defer')}
                className="px-3.5 py-1.5 font-medium text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 rounded-md cursor-pointer"
              >
                Defer
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => trigger('reject')}
                className="px-3.5 py-1.5 font-medium text-red-700 bg-white border border-red-200 hover:bg-red-50 rounded-md cursor-pointer"
              >
                Reject
              </button>
            </div>
          ) : (
            <span className="font-mono text-[11px] text-slate-500">
              Decision recorded {formatTimestamp(approval.updated_at)}
            </span>
          )}
        </div>
      </div>
    </article>
  );
};

const CosReviewCard: React.FC<{
  task: TaskRecord;
  actor: AgentId;
  onReview: (payload: Record<string, unknown>) => Promise<void>;
  onCommissionQa: () => Promise<void>;
  onRecordQaVerdict: (
    qaId: string,
    payload: { verdict: 'pass' | 'fail' | 'needs_revision'; findings: string[]; blocking_issues: string[] }
  ) => Promise<void>;
}> = ({ task, actor, onReview, onCommissionQa, onRecordQaVerdict }) => {
  const [comments, setComments] = useState('');
  const [mode, setMode] = useState<'none' | 'revision' | 'escalate'>('none');
  const [deficiencies, setDeficiencies] = useState('');
  const [correctiveActions, setCorrectiveActions] = useState('');
  const [escScope, setEscScope] = useState<ApprovalScope>('live_listing_publish');
  const [escDecision, setEscDecision] = useState(`Approve next stage for ${task.title}`);
  const [escCost, setEscCost] = useState('$0 direct spend');
  const [escEffort, setEscEffort] = useState('10 minutes review');
  const [busy, setBusy] = useState(false);

  const latest = task.submitted_deliverables.at(-1);

  const runAction = async (action: 'accept' | 'request_revision' | 'reject' | 'escalate_to_owner') => {
    setBusy(true);
    try {
      await onReview({
        action,
        comments,
        deficiencies: deficiencies.split('\n').map((s) => s.trim()).filter(Boolean),
        corrective_actions: correctiveActions.split('\n').map((s) => s.trim()).filter(Boolean),
        escalation:
          action === 'escalate_to_owner'
            ? {
                scope: escScope,
                decision_required: escDecision,
                why_it_matters: task.objective,
                cos_recommendation: comments || 'Approve based on validated deliverable.',
                expected_commercial_benefit: latest?.commercial_implications || 'Supports initiative commercial target.',
                estimated_cost: escCost,
                estimated_owner_effort: escEffort,
                risks_and_delay_consequences: latest?.risks?.join('; ') || 'Delay postpones launch timeline.',
                time_sensitivity: 'This week',
              }
            : undefined,
      });
      setMode('none');
      setComments('');
    } finally {
      setBusy(false);
    }
  };

  return (
    <article className="bg-white border border-slate-200 rounded-lg overflow-hidden text-xs">
      <div className="px-6 py-4 border-b border-slate-200 flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2 text-slate-500">
            <span className="font-mono text-slate-700">{task.id}</span>
            <span>·</span>
            <span>{AGENT_LABELS[task.assigned_to]}</span>
            <span>·</span>
            <span>{task.initiative_title}</span>
            {latest && (
              <>
                <span>·</span>
                <span className="font-mono">Submission v{latest.version}</span>
              </>
            )}
          </div>
          <h3 className="text-base font-semibold text-slate-900">{task.title}</h3>
        </div>
        <div className="text-right space-y-0.5">
          <div className={`font-semibold ${statusColorClass(task.display_status)}`}>{task.display_status}</div>
          <div className="text-slate-500">
            Educational QA:{' '}
            <span
              className={`font-medium ${
                task.educational_qa ? statusColorClass(task.educational_qa.verdict) : 'text-slate-600'
              }`}
            >
              {task.educational_qa
                ? `${task.educational_qa.id} (${task.educational_qa.verdict})`
                : task.requires_educational_qa
                  ? 'Required (not yet completed)'
                  : 'Not required'}
            </span>
          </div>
        </div>
      </div>

      {/* Assignment vs Submission comparison */}
      <div className="px-6 py-5 grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="space-y-3">
          <div>
            <h4 className="font-semibold text-slate-900 mb-1">Task objective</h4>
            <p className="text-slate-700 leading-relaxed">{task.objective}</p>
          </div>
          <div>
            <h4 className="font-semibold text-slate-900 mb-1">Expected deliverable</h4>
            <p className="text-slate-700">{task.expected_deliverable}</p>
          </div>
          <div>
            <h4 className="font-semibold text-slate-900 mb-1">Original acceptance criteria</h4>
            <ul className="list-disc pl-4 space-y-1 text-slate-700">
              {task.acceptance_criteria.map((c, i) => (
                <li key={i}>{c}</li>
              ))}
            </ul>
          </div>
        </div>

        <div className="space-y-3">
          <div>
            <h4 className="font-semibold text-slate-900 mb-1">Agent submission</h4>
            {latest ? (
              <div className="space-y-1.5 text-slate-700">
                <div className="font-medium text-slate-900">
                  {latest.title} <span className="font-mono text-slate-500">(v{latest.version} · {latest.drive_file_id})</span>
                </div>
                <p className="leading-relaxed">{latest.summary}</p>
              </div>
            ) : (
              <p className="text-slate-400">No deliverable artifact submitted yet.</p>
            )}
          </div>

          {latest && latest.supporting_evidence.length > 0 && (
            <div>
              <h4 className="font-semibold text-slate-900 mb-1">Supporting evidence</h4>
              <p className="text-slate-700">{latest.supporting_evidence.join(' · ')}</p>
            </div>
          )}

          {latest && latest.limitations.length > 0 && (
            <div>
              <h4 className="font-semibold text-slate-900 mb-1">Agent-identified limitations</h4>
              <p className="text-slate-700">{latest.limitations.join(' · ')}</p>
            </div>
          )}

          {(latest?.commercial_implications || (latest?.risks && latest.risks.length > 0)) && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
              {latest.commercial_implications && (
                <div>
                  <h4 className="font-semibold text-slate-900 mb-1">Commercial implications</h4>
                  <p className="text-slate-700">{latest.commercial_implications}</p>
                </div>
              )}
              {latest.risks && latest.risks.length > 0 && (
                <div>
                  <h4 className="font-semibold text-slate-900 mb-1">Relevant risks</h4>
                  <p className="text-slate-700">{latest.risks.join('; ')}</p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Educational QA status bar */}
      {task.requires_educational_qa && (
        <div className="px-6 py-3 bg-slate-50/70 border-t border-slate-200 flex flex-wrap items-center justify-between gap-3">
          <div className="text-slate-700">
            <span className="font-semibold text-slate-900">Independent Educational QA gate:</span>{' '}
            {task.educational_qa
              ? `${task.educational_qa.id} verdict is ${task.educational_qa.verdict.toUpperCase()} — ${task.educational_qa.findings[0] ?? ''}`
              : 'Must pass independent Educational QA before Chief of Staff can accept this deliverable.'}
          </div>
          <div className="flex items-center gap-2">
            {!task.educational_qa ? (
              <button
                type="button"
                disabled={busy}
                onClick={async () => {
                  setBusy(true);
                  try {
                    await onCommissionQa();
                  } finally {
                    setBusy(false);
                  }
                }}
                className="px-3 py-1 font-medium text-slate-800 bg-white border border-slate-300 hover:bg-slate-50 rounded cursor-pointer"
              >
                Commission Independent QA
              </button>
            ) : task.educational_qa.verdict !== 'pass' && actor === 'owner' ? (
              <button
                type="button"
                disabled={busy}
                onClick={async () => {
                  setBusy(true);
                  try {
                    await onRecordQaVerdict(task.educational_qa!.id, {
                      verdict: 'pass',
                      findings: ['Re-audited after Book 3 CVC remediation: 100% decodable against Stage 1 scope.'],
                      blocking_issues: [],
                    });
                  } finally {
                    setBusy(false);
                  }
                }}
                className="px-3 py-1 font-medium text-emerald-800 bg-white border border-emerald-300 hover:bg-emerald-50 rounded cursor-pointer"
              >
                Record Independent QA Pass (Re-audit)
              </button>
            ) : null}
          </div>
        </div>
      )}

      {/* Previous review history */}
      {task.review_history.length > 0 && (
        <div className="px-6 py-3 border-t border-slate-200 space-y-1.5">
          <div className="font-semibold text-slate-900">Previous review comments</div>
          {task.review_history.map((rev) => (
            <div key={rev.id} className="text-slate-600">
              <span className="font-medium text-slate-800">{AGENT_LABELS[rev.reviewer]}</span> ({rev.action}, v{rev.deliverable_version}):{' '}
              {rev.comments}
            </div>
          ))}
        </div>
      )}

      {/* CoS Actions */}
      <div className="px-6 py-4 bg-slate-50 border-t border-slate-200 space-y-3">
        <div>
          <label className="block text-slate-600 font-medium mb-1">Chief of Staff review comments</label>
          <input
            value={comments}
            onChange={(e) => setComments(e.target.value)}
            placeholder="Summarize review rationale, gaps, or recommendation for escalation..."
            className="w-full px-3 py-1.5 bg-white border border-slate-200 rounded-md"
          />
        </div>

        {mode === 'revision' && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 p-3 bg-white border border-slate-200 rounded-md">
            <div>
              <label className="block font-medium text-slate-800 mb-1">Identified deficiencies (one per line)</label>
              <textarea
                rows={2}
                value={deficiencies}
                onChange={(e) => setDeficiencies(e.target.value)}
                placeholder="e.g. Missing conservative downside sensitivity"
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-800 mb-1">Corrective actions required (one per line)</label>
              <textarea
                rows={2}
                value={correctiveActions}
                onChange={(e) => setCorrectiveActions(e.target.value)}
                placeholder="e.g. Add 1.8% conversion downside column before resubmitting"
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded"
              />
            </div>
            <div className="sm:col-span-2 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setMode('none')}
                className="px-3 py-1 text-slate-600 hover:text-slate-900 cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => runAction('request_revision')}
                className="px-3.5 py-1.5 font-medium text-white bg-amber-700 hover:bg-amber-800 rounded cursor-pointer"
              >
                Return for Revision
              </button>
            </div>
          </div>
        )}

        {mode === 'escalate' && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 p-3 bg-white border border-slate-200 rounded-md">
            <div>
              <label className="block font-medium text-slate-800 mb-1">Level 3 Approval Scope</label>
              <select
                value={escScope}
                onChange={(e) => setEscScope(e.target.value as ApprovalScope)}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded bg-white"
              >
                <option value="live_listing_publish">Live listing change</option>
                <option value="product_investment">Product development investment</option>
                <option value="pricing_or_discount">Pricing or discount change</option>
                <option value="expenditure">Financial expenditure</option>
                <option value="external_communication">External communication / marketing</option>
                <option value="protected_memory_change">Protected memory change</option>
                <option value="system_architecture_change">Material technical change</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-800 mb-1">Estimated cost & owner effort</label>
              <div className="grid grid-cols-2 gap-2">
                <input
                  value={escCost}
                  onChange={(e) => setEscCost(e.target.value)}
                  className="px-2 py-1.5 border border-slate-200 rounded"
                />
                <input
                  value={escEffort}
                  onChange={(e) => setEscEffort(e.target.value)}
                  className="px-2 py-1.5 border border-slate-200 rounded"
                />
              </div>
            </div>
            <div className="sm:col-span-2">
              <label className="block font-medium text-slate-800 mb-1">Decision required from owner</label>
              <input
                value={escDecision}
                onChange={(e) => setEscDecision(e.target.value)}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded"
              />
            </div>
            <div className="sm:col-span-2 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setMode('none')}
                className="px-3 py-1 text-slate-600 hover:text-slate-900 cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => runAction('escalate_to_owner')}
                className="px-3.5 py-1.5 font-medium text-white bg-slate-900 hover:bg-slate-800 rounded cursor-pointer"
              >
                Create Owner Approval Packet
              </button>
            </div>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-end gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => runAction('accept')}
            className="px-4 py-1.5 font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md cursor-pointer"
          >
            Accept
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => setMode(mode === 'revision' ? 'none' : 'revision')}
            className="px-3.5 py-1.5 font-medium text-slate-800 bg-white border border-slate-300 hover:bg-slate-50 rounded-md cursor-pointer"
          >
            Request revision
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => setMode(mode === 'escalate' ? 'none' : 'escalate')}
            className="px-3.5 py-1.5 font-medium text-slate-800 bg-white border border-slate-300 hover:bg-slate-50 rounded-md cursor-pointer"
          >
            Escalate to owner
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => runAction('reject')}
            className="px-3.5 py-1.5 font-medium text-red-700 bg-white border border-red-200 hover:bg-red-50 rounded-md cursor-pointer"
          >
            Reject
          </button>
        </div>
      </div>
    </article>
  );
};
