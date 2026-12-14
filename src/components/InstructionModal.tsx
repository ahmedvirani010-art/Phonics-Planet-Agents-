import React, { useState } from 'react';
import { X } from 'lucide-react';
import {
  AGENT_LABELS,
  SCOPE_LABELS,
  formatAuthorityTier,
  type InstructionPlanProposal,
} from '../types';

interface InstructionModalProps {
  aiConfigured: boolean;
  onClose: () => void;
  onGeneratePlan: (instruction: string, mode: 'gemini_ai' | 'manual_template') => Promise<InstructionPlanProposal>;
  onCommitPlan: (plan: InstructionPlanProposal, delegateImmediately: boolean) => Promise<void>;
}

const EXAMPLE_INSTRUCTIONS = [
  'Investigate why sales are declining.',
  'Identify our next profitable phonics product.',
  'Review the conversion potential of our existing listings.',
  'Develop a two-week Pinterest marketing campaign.',
];

export const InstructionModal: React.FC<InstructionModalProps> = ({
  aiConfigured,
  onClose,
  onGeneratePlan,
  onCommitPlan,
}) => {
  const [instruction, setInstruction] = useState('');
  const [plan, setPlan] = useState<InstructionPlanProposal | null>(null);
  const [loading, setLoading] = useState(false);
  const [committing, setCommitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handlePlan = async (mode: 'gemini_ai' | 'manual_template') => {
    if (instruction.trim().length < 5) {
      setError('Enter a concise business objective (at least 5 characters).');
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const proposal = await onGeneratePlan(instruction.trim(), mode);
      setPlan(proposal);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to prepare instruction plan.');
    } finally {
      setLoading(false);
    }
  };

  const handleCommit = async (delegateImmediately: boolean) => {
    if (!plan) return;
    setCommitting(true);
    setError(null);
    try {
      await onCommitPlan(plan, delegateImmediately);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save proposed plan.');
    } finally {
      setCommitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/30 p-4" onClick={onClose}>
      <div
        className="w-full max-w-2xl bg-white border border-slate-200 rounded-lg shadow-xl max-h-[90vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-6 py-4 border-b border-slate-200 flex items-start justify-between gap-4">
          <div>
            <h3 className="text-base font-semibold text-slate-900">New Owner Instruction</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Routed to the Chief of Staff to prepare a proposed initiative, assignments, acceptance criteria, and approval boundaries.
            </p>
          </div>
          <button
            type="button"
            aria-label="Close instruction dialog"
            onClick={onClose}
            className="p-1 text-slate-400 hover:text-slate-900 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-6 overflow-y-auto space-y-5 text-xs">
          {/* Instruction input */}
          <div className="space-y-2.5">
            <label htmlFor="owner-instruction-input" className="block font-medium text-slate-800">
              Business instruction
            </label>
            <textarea
              id="owner-instruction-input"
              rows={3}
              value={instruction}
              onChange={(e) => setInstruction(e.target.value)}
              placeholder="Describe the business outcome or question you want the Chief of Staff to coordinate..."
              className="w-full px-3.5 py-2.5 text-sm border border-slate-200 rounded-md focus:outline-none focus:border-slate-900"
            />

            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-500">
              <span>Examples:</span>
              {EXAMPLE_INSTRUCTIONS.map((ex) => (
                <button
                  key={ex}
                  type="button"
                  onClick={() => setInstruction(ex)}
                  className="text-slate-600 hover:text-slate-900 underline underline-offset-2 cursor-pointer"
                >
                  {ex}
                </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
              <span className="text-[11px] text-slate-500">
                {aiConfigured
                  ? 'Authorized Gemini AI integration connected for Chief of Staff planning.'
                  : 'Gemini AI integration not configured in environment — manual structured template available.'}
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => handlePlan('manual_template')}
                  className="px-3.5 py-1.5 font-medium text-slate-800 bg-white border border-slate-300 hover:bg-slate-50 rounded-md whitespace-nowrap cursor-pointer"
                >
                  Prepare Manual Draft Plan
                </button>
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => handlePlan('gemini_ai')}
                  className="px-4 py-1.5 font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md whitespace-nowrap cursor-pointer"
                >
                  {loading ? 'Preparing plan...' : 'Draft with Chief of Staff AI'}
                </button>
              </div>
            </div>
          </div>

          {error && (
            <div className="border border-red-200 bg-red-50 rounded-md px-4 py-3 text-red-800">
              {error}
            </div>
          )}

          {/* Proposed Plan Inspection */}
          {plan && (
            <div className="border border-slate-200 rounded-lg divide-y divide-slate-200">
              <div className="px-4 py-3 bg-slate-50 flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-slate-900">
                  Proposed Chief of Staff Plan ({plan.source === 'gemini_ai' ? `AI · ${plan.model}` : 'Manual structured template'})
                </span>
                <span className="font-mono text-[11px] text-slate-500">
                  {formatAuthorityTier(plan.proposed_initiative.authority_tier)} · Priority {plan.proposed_initiative.priority_score}
                </span>
              </div>

              <div className="p-4 space-y-4">
                <div>
                  <div className="font-semibold text-slate-900">Objective interpretation</div>
                  <p className="text-slate-700 mt-1 leading-relaxed">{plan.objective_interpretation}</p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <div className="font-semibold text-slate-900">Proposed initiative</div>
                    <p className="text-slate-900 font-medium mt-0.5">{plan.proposed_initiative.title}</p>
                    <p className="text-slate-600 mt-0.5">{plan.proposed_initiative.expected_commercial_benefit}</p>
                  </div>
                  <div>
                    <div className="font-semibold text-slate-900">Relevant agents</div>
                    <p className="text-slate-700 mt-0.5">
                      {plan.relevant_agents.map((a) => AGENT_LABELS[a]).join(', ')}
                    </p>
                  </div>
                </div>

                <div>
                  <div className="font-semibold text-slate-900 mb-2">
                    Proposed assignments ({plan.proposed_assignments.length})
                  </div>
                  <div className="divide-y divide-slate-200 border border-slate-200 rounded-md">
                    {plan.proposed_assignments.map((item, idx) => (
                      <div key={idx} className="p-3 space-y-1">
                        <div className="flex flex-wrap items-baseline justify-between gap-2">
                          <span className="font-medium text-slate-900">{item.title}</span>
                          <span className="text-slate-500">
                            {AGENT_LABELS[item.assigned_to]} · {item.priority}
                          </span>
                        </div>
                        <p className="text-slate-600">{item.objective}</p>
                        <p className="text-slate-500">
                          <span className="font-medium text-slate-700">Deliverable:</span> {item.expected_deliverable}
                          {item.requires_educational_qa ? ' · Independent Educational QA required' : ''}
                        </p>
                        {item.acceptance_criteria.length > 0 && (
                          <p className="text-slate-500">
                            <span className="font-medium text-slate-700">Criteria:</span>{' '}
                            {item.acceptance_criteria.join('; ')}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

                {plan.approval_requirements.length > 0 && (
                  <div>
                    <div className="font-semibold text-slate-900 mb-1.5">Applicable approval requirements</div>
                    <div className="space-y-1">
                      {plan.approval_requirements.map((req, idx) => (
                        <div key={idx} className="text-slate-700">
                          <span className="font-medium text-slate-900">{SCOPE_LABELS[req.scope]}:</span> {req.reason}{' '}
                          <span className={req.requires_owner_approval ? 'text-amber-700 font-medium' : 'text-slate-500'}>
                            ({req.requires_owner_approval ? 'Enters Owner Approval Queue' : 'Level 2 CoS'})
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <p className="text-[11px] text-slate-500 pt-1">{plan.execution_notice}</p>
              </div>
            </div>
          )}
        </div>

        {plan && (
          <div className="px-6 py-3.5 border-t border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-3">
            <span className="text-[11px] text-slate-500">
              Distinguish draft preparation from delegation — no automated external execution is triggered.
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={committing}
                onClick={() => handleCommit(false)}
                className="px-3.5 py-1.5 text-xs font-medium text-slate-800 bg-white border border-slate-300 hover:bg-slate-50 rounded-md cursor-pointer"
              >
                Save as Prepared Drafts
              </button>
              <button
                type="button"
                disabled={committing}
                onClick={() => handleCommit(true)}
                className="px-4 py-1.5 text-xs font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md cursor-pointer"
              >
                {committing ? 'Saving...' : 'Create & Delegate to Queues'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
