import React, { useMemo, useState } from 'react';
import {
  formatShortDate,
  formatTimestamp,
  statusColorClass,
  type AgentId,
  type AgentProfileView,
} from '../types';

interface AgentsViewProps {
  agents: AgentProfileView[];
  initialAgentId?: AgentId | null;
  onOpenAgentTasks: (agentId: AgentId) => void;
}

export const AgentsView: React.FC<AgentsViewProps> = ({
  agents,
  initialAgentId,
  onOpenAgentTasks,
}) => {
  const [selectedId, setSelectedId] = useState<AgentId>(initialAgentId ?? 'agent-chief-of-staff');

  React.useEffect(() => {
    if (initialAgentId) setSelectedId(initialAgentId);
  }, [initialAgentId]);

  const permanentAgents = useMemo(
    () => agents.filter((a) => a.role_type !== 'on_demand_skill'),
    [agents]
  );
  const onDemandFunctions = useMemo(
    () => agents.filter((a) => a.role_type === 'on_demand_skill'),
    [agents]
  );
  const selected = useMemo(
    () => agents.find((a) => a.id === selectedId) ?? agents[0] ?? null,
    [agents, selectedId]
  );

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      {/* Left directory column */}
      <div className="lg:col-span-4 space-y-5">
        <div>
          <h2 className="text-sm font-semibold text-slate-900 mb-2">Permanent organization</h2>
          <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-200 overflow-hidden">
            {permanentAgents.map((agent) => {
              const isSelected = selected?.id === agent.id;
              return (
                <button
                  key={agent.id}
                  type="button"
                  onClick={() => setSelectedId(agent.id)}
                  className={`w-full text-left px-4 py-3 transition-colors cursor-pointer ${
                    isSelected ? 'bg-slate-900 text-white' : 'hover:bg-slate-50 text-slate-900'
                  }`}
                >
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="text-xs font-semibold truncate">{agent.name}</span>
                    <span
                      className={`text-[11px] font-mono tabular-nums shrink-0 ${
                        isSelected ? 'text-slate-300' : 'text-slate-500'
                      }`}
                    >
                      {agent.current_assignments.length + agent.awaiting_review.length} active
                    </span>
                  </div>
                  <div
                    className={`text-[11px] mt-0.5 flex items-center gap-1.5 ${
                      isSelected ? 'text-slate-300' : 'text-slate-500'
                    }`}
                  >
                    <span className="capitalize">{agent.authority_level}</span>
                    <span aria-hidden="true">·</span>
                    <span>
                      {agent.blockers.length > 0
                        ? `${agent.blockers.length} blocked`
                        : `${agent.completed_assignments.length} completed`}
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        <div>
          <h2 className="text-sm font-semibold text-slate-900 mb-1">Independent on-demand review</h2>
          <p className="text-[11px] text-slate-500 mb-2">
            Commissioned on demand; not a permanent department and cannot be overridden by commercial urgency.
          </p>
          <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-200 overflow-hidden">
            {onDemandFunctions.map((fn) => {
              const isSelected = selected?.id === fn.id;
              return (
                <button
                  key={fn.id}
                  type="button"
                  onClick={() => setSelectedId(fn.id)}
                  className={`w-full text-left px-4 py-3 transition-colors cursor-pointer ${
                    isSelected ? 'bg-slate-900 text-white' : 'hover:bg-slate-50 text-slate-900'
                  }`}
                >
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="text-xs font-semibold">{fn.name}</span>
                    <span
                      className={`text-[11px] font-mono tabular-nums shrink-0 ${
                        isSelected ? 'text-slate-300' : 'text-slate-500'
                      }`}
                    >
                      {fn.qa_reviews.length} audits
                    </span>
                  </div>
                  <div className={`text-[11px] mt-0.5 ${isSelected ? 'text-slate-300' : 'text-slate-500'}`}>
                    Science of Reading & decodability gate
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Right compact profile detail */}
      {selected && (
        <div className="lg:col-span-8 bg-white border border-slate-200 rounded-lg divide-y divide-slate-200">
          <div className="px-6 py-5 flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-1 max-w-2xl">
              <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                <span className="font-mono text-slate-700">{selected.id}</span>
                <span aria-hidden="true">·</span>
                <span>Authority: {selected.authority_level}</span>
                <span aria-hidden="true">·</span>
                <span>Reports to: {selected.reports_to}</span>
              </div>
              <h3 className="text-lg font-semibold text-slate-900">{selected.name}</h3>
              {selected.mission && <p className="text-xs text-slate-600 leading-relaxed pt-0.5">{selected.mission}</p>}
            </div>

            {selected.role_type !== 'on_demand_skill' && (
              <button
                type="button"
                onClick={() => onOpenAgentTasks(selected.id)}
                className="px-3.5 py-1.5 text-xs font-medium text-slate-800 border border-slate-200 hover:bg-slate-50 rounded-md whitespace-nowrap shrink-0 cursor-pointer"
              >
                View all tasks
              </button>
            )}
          </div>

          {/* Governance & Google Drive Working Memory Reference */}
          <div className="px-6 py-4 grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs bg-slate-50/50">
            <div>
              <div className="text-slate-400">Working memory (Google Drive)</div>
              <div className="font-medium text-slate-900 mt-0.5">{selected.working_memory_ref.folder_label}</div>
              <div className="font-mono text-[11px] text-slate-500 mt-0.5">
                ID: {selected.working_memory_ref.drive_file_id}
              </div>
            </div>
            <div>
              <div className="text-slate-400">Recent performance (30d)</div>
              <div className="font-medium text-slate-900 mt-0.5 font-mono tabular-nums">
                {selected.recent_performance.completed_30d} completed · Rev rate {selected.recent_performance.revision_rate}
              </div>
              <div className="text-[11px] text-slate-500 mt-0.5">
                Last: {formatTimestamp(selected.recent_performance.last_activity_at)}
              </div>
            </div>
            <div>
              <div className="text-slate-400">Authority boundary</div>
              <div className="text-slate-700 mt-0.5">
                {selected.role_type === 'orchestrator'
                  ? 'Level 2 management authority; Level 3 reserved for owner.'
                  : selected.role_type === 'on_demand_skill'
                    ? 'Independent pass/fail QA gate; cannot be overridden.'
                    : 'Specialist scope only; cannot inherit CoS management authority.'}
              </div>
            </div>
          </div>

          {/* Responsibilities & Skills */}
          <div className="px-6 py-4 grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
            <div>
              <h4 className="font-semibold text-slate-900 mb-2">Role & responsibilities</h4>
              <ul className="space-y-1.5 text-slate-700 list-disc pl-4">
                {selected.responsibilities.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>
            <div className="space-y-4">
              <div>
                <h4 className="font-semibold text-slate-900 mb-1.5">Applicable skills</h4>
                <p className="text-slate-600 font-mono leading-relaxed">
                  {selected.applicable_skills.join(' · ')}
                </p>
              </div>
              <div>
                <h4 className="font-semibold text-slate-900 mb-1.5">Permitted actions (default-deny contract)</h4>
                <p className="text-slate-600 font-mono leading-relaxed">
                  {selected.allowed_actions.join(', ')}
                </p>
              </div>
            </div>
          </div>

          {/* Assignments or QA Audits */}
          {selected.role_type === 'on_demand_skill' ? (
            <div className="px-6 py-4 text-xs space-y-3">
              <h4 className="font-semibold text-slate-900">Educational QA audit log</h4>
              <div className="divide-y divide-slate-200 border border-slate-200 rounded-lg">
                {selected.qa_reviews.map((qa) => (
                  <div key={qa.id} className="p-3.5 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-slate-900">
                        <span className="font-mono text-slate-500 mr-2">{qa.id}</span>
                        {qa.title}
                      </span>
                      <span className={`font-semibold uppercase ${statusColorClass(qa.verdict)}`}>
                        {qa.verdict}
                      </span>
                    </div>
                    <p className="text-slate-600">{qa.findings.join(' ')}</p>
                    {qa.blocking_issues.length > 0 && (
                      <p className="text-red-700 font-medium">Blocking: {qa.blocking_issues.join(' · ')}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="px-6 py-4 space-y-5 text-xs">
              <TaskSectionList title="Current assignments" items={selected.current_assignments} emptyText="No active assignments." />
              <TaskSectionList title="Deliverables awaiting review" items={selected.awaiting_review} emptyText="None awaiting review." />
              <TaskSectionList title="Blockers" items={selected.blockers} emptyText="No blocked assignments." />
              <TaskSectionList title="Prioritized task queue" items={selected.prioritized_queue} emptyText="Queue empty." />
              <TaskSectionList title="Completed assignments" items={selected.completed_assignments} emptyText="No completed tasks recorded." />
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const TaskSectionList: React.FC<{
  title: string;
  items: AgentProfileView['current_assignments'];
  emptyText: string;
}> = ({ title, items, emptyText }) => (
  <div>
    <div className="flex items-center justify-between mb-1.5">
      <h4 className="font-semibold text-slate-900">{title}</h4>
      <span className="font-mono tabular-nums text-slate-400">{items.length}</span>
    </div>
    {items.length === 0 ? (
      <p className="text-slate-400">{emptyText}</p>
    ) : (
      <div className="divide-y divide-slate-200 border border-slate-200 rounded-md">
        {items.map((t) => (
          <div key={t.id} className="px-3.5 py-2.5 flex items-baseline justify-between gap-4">
            <div className="min-w-0">
              <span className="font-mono text-slate-400 mr-2">{t.id}</span>
              <span className="font-medium text-slate-900">{t.title}</span>
              <div className="text-slate-500 mt-0.5 truncate">{t.next_action}</div>
            </div>
            <div className="text-right shrink-0 space-y-0.5">
              <div className={`font-medium ${statusColorClass(t.display_status)}`}>{t.display_status}</div>
              <div className="font-mono text-[11px] text-slate-400">{formatShortDate(t.due_date)}</div>
            </div>
          </div>
        ))}
      </div>
    )}
  </div>
);
