import React, { useMemo, useState } from 'react';
import { Plus, X } from 'lucide-react';
import {
  AGENT_LABELS,
  formatAuthorityTier,
  formatShortDate,
  statusColorClass,
  type AgentId,
  type AuthorityTier,
  type InitiativeRecord,
} from '../types';

interface InitiativesViewProps {
  initiatives: InitiativeRecord[];
  initialSelectedId?: string | null;
  onCreateInitiative: (payload: Record<string, unknown>) => Promise<void>;
  onOpenTasksForInitiative: (initiativeId: string) => void;
  onOpenApproval: (approvalId: string) => void;
}

const SELECTABLE_AGENTS: AgentId[] = [
  'agent-customer-intelligence',
  'agent-product-innovation',
  'agent-seo-marketplace',
  'agent-aeo-brand-authority',
  'agent-faceless-marketing',
  'skill-educational-quality-assurance',
];

const STAGE_PRESETS: Record<string, string[]> = {
  full_product: ['Research', 'Validation', 'VA Specification', 'Independent QA', 'Owner Approval', 'Implementation'],
  listing_optimization: ['Listing Audit', 'Draft & Mockup Brief', 'CoS & QA Review', 'Owner Approval', 'Live Update'],
  organic_campaign: ['Campaign Plan & Scripts', 'CoS Review', 'Owner Publish Approval', 'Publishing'],
  research_only: ['Demand Research', 'Evidence Validation', 'Executive Decision'],
};

export const InitiativesView: React.FC<InitiativesViewProps> = ({
  initiatives,
  initialSelectedId,
  onCreateInitiative,
  onOpenTasksForInitiative,
  onOpenApproval,
}) => {
  const [selectedId, setSelectedId] = useState<string | null>(initialSelectedId ?? null);
  const [showCreateModal, setShowCreateModal] = useState(false);

  React.useEffect(() => {
    if (initialSelectedId) setSelectedId(initialSelectedId);
  }, [initialSelectedId]);

  const selected = useMemo(
    () => initiatives.find((i) => i.id === selectedId) ?? null,
    [initiatives, selectedId]
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Business initiatives</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Track multi-agent business outcomes from identification through validation, review, and approved implementation.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowCreateModal(true)}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer"
        >
          <Plus className="w-3.5 h-3.5" />
          New Initiative
        </button>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
        <table className="w-full text-left border-collapse min-w-[1060px]">
          <thead>
            <tr className="border-b border-slate-200 text-xs font-medium text-slate-500 bg-slate-50/60">
              <th className="py-2.5 px-3.5">ID</th>
              <th className="py-2.5 px-3.5">Initiative & objective</th>
              <th className="py-2.5 px-3.5">Expected commercial benefit</th>
              <th className="py-2.5 px-3 text-right">Score</th>
              <th className="py-2.5 px-3.5">Coordinator & agents</th>
              <th className="py-2.5 px-3.5">Current stage</th>
              <th className="py-2.5 px-3 text-right">Tasks</th>
              <th className="py-2.5 px-3.5">Dependencies</th>
              <th className="py-2.5 px-3.5">Next decision required</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 text-xs">
            {initiatives.map((init) => (
              <tr
                key={init.id}
                onClick={() => setSelectedId(init.id)}
                className={`hover:bg-slate-50 transition-colors cursor-pointer ${
                  selectedId === init.id ? 'bg-slate-50' : ''
                }`}
              >
                <td className="py-3 px-3.5 font-mono tabular-nums text-slate-500 whitespace-nowrap align-top">
                  {init.id}
                </td>
                <td className="py-3 px-3.5 align-top max-w-[260px]">
                  <div className="font-medium text-slate-900 leading-snug">{init.title}</div>
                  <div className="text-slate-500 mt-1 line-clamp-2">{init.business_objective}</div>
                </td>
                <td className="py-3 px-3.5 align-top text-slate-600 max-w-[210px]">
                  {init.expected_commercial_benefit}
                </td>
                <td className="py-3 px-3 align-top text-right font-mono tabular-nums font-medium text-slate-900">
                  {init.priority_score}
                </td>
                <td className="py-3 px-3.5 align-top max-w-[190px]">
                  <div className="text-slate-900 font-medium">{AGENT_LABELS[init.coordinator]}</div>
                  <div className="text-slate-500 mt-0.5">
                    {init.assigned_agents.map((a) => AGENT_LABELS[a]).join(', ')}
                  </div>
                </td>
                <td className="py-3 px-3.5 align-top whitespace-nowrap">
                  <div className={`font-medium ${statusColorClass(init.current_stage)}`}>{init.current_stage}</div>
                  <div className="text-[11px] text-slate-400 mt-0.5 font-mono">
                    Target {formatShortDate(init.expected_completion_date)}
                  </div>
                </td>
                <td className="py-3 px-3 align-top text-right font-mono tabular-nums text-slate-700 whitespace-nowrap">
                  {init.task_completed ?? 0}/{init.task_total ?? 0}
                </td>
                <td className="py-3 px-3.5 align-top font-mono text-slate-500 whitespace-nowrap">
                  {init.outstanding_dependencies && init.outstanding_dependencies.length > 0
                    ? init.outstanding_dependencies.join(', ')
                    : init.blockers.length > 0
                      ? <span className="font-sans text-red-700">QA blocker</span>
                      : 'None'}
                </td>
                <td className="py-3 px-3.5 align-top text-slate-600 max-w-[210px]">
                  {init.next_decision_required}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Initiative Detail Slide-Over */}
      {selected && (
        <div className="fixed inset-0 z-40 flex justify-end bg-slate-900/20" onClick={() => setSelectedId(null)}>
          <aside
            className="w-full max-w-2xl bg-white h-full border-l border-slate-200 flex flex-col shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="px-6 py-4 border-b border-slate-200 flex items-start justify-between gap-4">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                  <span className="font-mono text-slate-700">{selected.id}</span>
                  <span>·</span>
                  <span>Priority {selected.priority_score}</span>
                  <span>·</span>
                  <span>{formatAuthorityTier(selected.authority_tier)}</span>
                  <span>·</span>
                  <span className="font-mono">{selected.drive_file_id}</span>
                </div>
                <h3 className="text-base font-semibold text-slate-900 mt-1">{selected.title}</h3>
              </div>
              <button
                type="button"
                aria-label="Close initiative detail"
                onClick={() => setSelectedId(null)}
                className="p-1.5 text-slate-400 hover:text-slate-900 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto px-6 py-5 space-y-6 text-xs">
              {/* Simple visual progression tailored to this initiative */}
              <div>
                <h4 className="font-semibold text-slate-900 mb-2.5">Stage progression</h4>
                <div className="flex flex-wrap items-center gap-1.5">
                  {selected.stage_progression.map((st, idx) => (
                    <React.Fragment key={st.key}>
                      <div
                        className={`px-2.5 py-1.5 rounded border text-xs ${
                          st.status === 'completed'
                            ? 'bg-slate-50 border-slate-200 text-emerald-700 font-medium'
                            : st.status === 'current'
                              ? 'bg-slate-900 border-slate-900 text-white font-medium'
                              : st.status === 'blocked'
                                ? 'bg-red-50 border-red-200 text-red-700 font-medium'
                                : 'bg-white border-slate-200 text-slate-400'
                        }`}
                      >
                        {st.label}
                      </div>
                      {idx < selected.stage_progression.length - 1 && (
                        <span className="text-slate-300" aria-hidden="true">→</span>
                      )}
                    </React.Fragment>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pb-5 border-b border-slate-200">
                <div>
                  <div className="text-slate-400">Business objective</div>
                  <p className="text-slate-800 mt-1 leading-relaxed">{selected.business_objective}</p>
                </div>
                <div>
                  <div className="text-slate-400">Expected commercial benefit</div>
                  <p className="text-slate-800 mt-1 leading-relaxed">{selected.expected_commercial_benefit}</p>
                </div>
              </div>

              {selected.blockers.length > 0 && (
                <div className="border border-red-200 bg-red-50/60 rounded-lg p-3.5 text-red-800 space-y-1">
                  <div className="font-semibold">Active blockers</div>
                  {selected.blockers.map((b, i) => (
                    <p key={i}>• {b}</p>
                  ))}
                </div>
              )}

              {/* Associated tasks */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-semibold text-slate-900">
                    Associated tasks ({selected.tasks?.length ?? 0})
                  </h4>
                  <button
                    type="button"
                    onClick={() => onOpenTasksForInitiative(selected.id)}
                    className="text-slate-600 hover:text-slate-900 underline underline-offset-2 cursor-pointer"
                  >
                    Open in Tasks
                  </button>
                </div>
                <div className="divide-y divide-slate-200 border border-slate-200 rounded-lg">
                  {(selected.tasks ?? []).length === 0 ? (
                    <div className="p-4 text-slate-500">No tasks created for this initiative yet.</div>
                  ) : (
                    (selected.tasks ?? []).map((t) => (
                      <div key={t.id} className="p-3 flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="font-mono text-[11px] text-slate-400">
                            {t.id} · {AGENT_LABELS[t.assigned_to]}
                          </div>
                          <div className="font-medium text-slate-900 mt-0.5">{t.title}</div>
                        </div>
                        <span className={`font-medium whitespace-nowrap ${statusColorClass(t.display_status)}`}>
                          {t.display_status}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Deliverables */}
              <div>
                <h4 className="font-semibold text-slate-900 mb-2">
                  Deliverables ({selected.deliverables?.length ?? 0})
                </h4>
                {(selected.deliverables ?? []).length === 0 ? (
                  <p className="text-slate-500">No deliverables submitted yet.</p>
                ) : (
                  <div className="divide-y divide-slate-200 border border-slate-200 rounded-lg">
                    {(selected.deliverables ?? []).map((d) => (
                      <div key={d.id} className="p-3 space-y-1">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium text-slate-900">
                            {d.title} (v{d.version})
                          </span>
                          <span className="font-mono text-[11px] text-slate-400">{d.drive_file_id}</span>
                        </div>
                        <p className="text-slate-600">{d.summary}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Decisions / Approvals */}
              <div>
                <h4 className="font-semibold text-slate-900 mb-2">
                  Linked decisions & approvals ({selected.approvals?.length ?? 0})
                </h4>
                {(selected.approvals ?? []).length === 0 ? (
                  <p className="text-slate-500">No Level 3 approvals currently linked.</p>
                ) : (
                  <div className="divide-y divide-slate-200 border border-slate-200 rounded-lg">
                    {(selected.approvals ?? []).map((a) => (
                      <div key={a.id} className="p-3 flex items-center justify-between gap-3">
                        <div className="min-w-0">
                          <div className="font-mono text-[11px] text-slate-400">
                            {a.id} · {a.scope.replace(/_/g, ' ')}
                          </div>
                          <div className="font-medium text-slate-900 mt-0.5">{a.title}</div>
                        </div>
                        <button
                          type="button"
                          onClick={() => onOpenApproval(a.id)}
                          className="px-3 py-1 text-xs font-medium text-slate-800 border border-slate-200 hover:bg-slate-50 rounded cursor-pointer shrink-0"
                        >
                          {a.owner_decision_state === 'pending' ? 'Review' : a.owner_decision_state}
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Evidence references */}
              <div>
                <h4 className="font-semibold text-slate-900 mb-2">Evidence references</h4>
                {selected.evidence_summaries.length === 0 ? (
                  <p className="text-slate-500">No verified evidence records attached yet.</p>
                ) : (
                  <div className="divide-y divide-slate-200 border border-slate-200 rounded-lg">
                    {selected.evidence_summaries.map((ev) => (
                      <div key={ev.id} className="p-3 flex items-baseline justify-between gap-3">
                        <div>
                          <span className="font-mono text-slate-700 mr-2">{ev.id}</span>
                          <span className="text-slate-900 font-medium">{ev.title}</span>
                          <div className="text-slate-500 mt-0.5">{ev.source}</div>
                        </div>
                        <span className="text-emerald-700 capitalize shrink-0">{ev.validation_status}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </aside>
        </div>
      )}

      {/* Create Initiative Modal */}
      {showCreateModal && (
        <CreateInitiativeModal
          onClose={() => setShowCreateModal(false)}
          onSubmit={async (payload) => {
            await onCreateInitiative(payload);
            setShowCreateModal(false);
          }}
        />
      )}
    </div>
  );
};

const CreateInitiativeModal: React.FC<{
  onClose: () => void;
  onSubmit: (payload: Record<string, unknown>) => Promise<void>;
}> = ({ onClose, onSubmit }) => {
  const [title, setTitle] = useState('');
  const [objective, setObjective] = useState('');
  const [benefit, setBenefit] = useState('');
  const [priorityScore, setPriorityScore] = useState(78);
  const [authorityTier, setAuthorityTier] = useState<AuthorityTier>('level_2');
  const [preset, setPreset] = useState<string>('listing_optimization');
  const [selectedAgents, setSelectedAgents] = useState<AgentId[]>(['agent-seo-marketplace']);
  const [criteria, setCriteria] = useState('Deliver verified business outcome without violating operating guardrails');
  const [dueDate, setDueDate] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const toggleAgent = (id: AgentId) => {
    setSelectedAgents((prev) => (prev.includes(id) ? prev.filter((a) => a !== id) : [...prev, id]));
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/30 p-4" onClick={onClose}>
      <div
        className="w-full max-w-xl bg-white border border-slate-200 rounded-lg shadow-xl max-h-[90vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-900">Create Business Initiative</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Include only the relevant agents and workflow stages — initiatives do not require the full product pipeline.
            </p>
          </div>
          <button type="button" onClick={onClose} className="p-1 text-slate-400 hover:text-slate-900 cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>

        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (!title.trim() || !objective.trim() || selectedAgents.length === 0) return;
            setSubmitting(true);
            try {
              await onSubmit({
                title,
                business_objective: objective,
                expected_commercial_benefit: benefit,
                priority_score: priorityScore,
                authority_tier: authorityTier,
                assigned_agents: selectedAgents,
                acceptance_criteria: criteria.split('\n').map((s) => s.trim()).filter(Boolean),
                expected_completion_date: dueDate || null,
                stages: STAGE_PRESETS[preset],
              });
            } finally {
              setSubmitting(false);
            }
          }}
          className="p-5 overflow-y-auto space-y-3.5 text-xs"
        >
          <div>
            <label className="block font-medium text-slate-800 mb-1">Initiative name *</label>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Improve TpT Blending Strips Conversion Rate"
              className="w-full px-3 py-2 border border-slate-200 rounded-md focus:outline-none focus:border-slate-900"
            />
          </div>

          <div>
            <label className="block font-medium text-slate-800 mb-1">Business objective *</label>
            <textarea
              required
              rows={2}
              value={objective}
              onChange={(e) => setObjective(e.target.value)}
              className="w-full px-3 py-2 border border-slate-200 rounded-md focus:outline-none focus:border-slate-900"
            />
          </div>

          <div>
            <label className="block font-medium text-slate-800 mb-1">Expected commercial benefit</label>
            <input
              value={benefit}
              onChange={(e) => setBenefit(e.target.value)}
              placeholder="e.g. Increase monthly listing conversion from 2.2% to 3.1%"
              className="w-full px-3 py-2 border border-slate-200 rounded-md focus:outline-none focus:border-slate-900"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block font-medium text-slate-800 mb-1">Priority score (0–100)</label>
              <input
                type="number"
                min={0}
                max={100}
                value={priorityScore}
                onChange={(e) => setPriorityScore(Number(e.target.value))}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md font-mono"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-800 mb-1">Authority tier</label>
              <select
                value={authorityTier}
                onChange={(e) => setAuthorityTier(e.target.value as AuthorityTier)}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md bg-white"
              >
                <option value="level_2">Level 2 · CoS</option>
                <option value="level_3">Level 3 · Owner Gate</option>
                <option value="level_1">Level 1 · Autonomous</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-800 mb-1">Target date</label>
              <input
                type="date"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md"
              />
            </div>
          </div>

          <div>
            <label className="block font-medium text-slate-800 mb-1">Stage progression track</label>
            <select
              value={preset}
              onChange={(e) => setPreset(e.target.value)}
              className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md bg-white"
            >
              <option value="listing_optimization">Listing Optimization (Audit → Draft → Review → Approval → Live)</option>
              <option value="research_only">Customer / Market Investigation (Research → Validation → Decision)</option>
              <option value="organic_campaign">Organic Campaign (Plan → CoS Review → Publish Approval → Publish)</option>
              <option value="full_product">Full Product Launch (Research → Validation → Spec → QA → Approval → Launch)</option>
            </select>
          </div>

          <div>
            <label className="block font-medium text-slate-800 mb-1.5">Participating agents * (select only relevant)</label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
              {SELECTABLE_AGENTS.map((id) => (
                <label
                  key={id}
                  className="flex items-center gap-2 px-2.5 py-1.5 border border-slate-200 rounded cursor-pointer hover:bg-slate-50"
                >
                  <input
                    type="checkbox"
                    checked={selectedAgents.includes(id)}
                    onChange={() => toggleAgent(id)}
                  />
                  <span className="text-slate-800">{AGENT_LABELS[id]}</span>
                </label>
              ))}
            </div>
          </div>

          <div>
            <label className="block font-medium text-slate-800 mb-1">Acceptance criteria (one per line)</label>
            <textarea
              rows={2}
              value={criteria}
              onChange={(e) => setCriteria(e.target.value)}
              className="w-full px-3 py-2 border border-slate-200 rounded-md"
            />
          </div>

          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-3.5 py-1.5 font-medium text-slate-700 border border-slate-200 rounded-md hover:bg-slate-50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || selectedAgents.length === 0}
              className="px-4 py-1.5 font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md cursor-pointer"
            >
              {submitting ? 'Creating...' : 'Create Initiative'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
