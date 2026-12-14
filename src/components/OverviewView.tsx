import React from 'react';
import { ArrowRight } from 'lucide-react';
import {
  AGENT_LABELS,
  SCOPE_LABELS,
  formatShortDate,
  formatTimestamp,
  statusColorClass,
  type AgentId,
  type OverviewResponse,
  type TaskDisplayStatus,
} from '../types';

interface OverviewViewProps {
  overview: OverviewResponse;
  onOpenTasksFiltered: (filter: { status?: TaskDisplayStatus | 'active'; agent?: AgentId }) => void;
  onOpenApproval: (approvalId: string) => void;
  onOpenInitiative: (initiativeId: string) => void;
  onOpenAgentProfile: (agentId: AgentId) => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({
  overview,
  onOpenTasksFiltered,
  onOpenApproval,
  onOpenInitiative,
  onOpenAgentProfile,
}) => {
  const { indicators, owner_attention_required, current_priorities, agent_activity, recent_developments } = overview;

  const indicatorCards: Array<{
    label: string;
    value: number;
    tone: string;
    onClick: () => void;
  }> = [
    {
      label: 'Active tasks',
      value: indicators.active_tasks,
      tone: 'text-slate-900',
      onClick: () => onOpenTasksFiltered({ status: 'active' }),
    },
    {
      label: 'Awaiting CoS review',
      value: indicators.awaiting_cos_review,
      tone: indicators.awaiting_cos_review > 0 ? 'text-amber-700' : 'text-slate-900',
      onClick: () => onOpenTasksFiltered({ status: 'Awaiting CoS review' }),
    },
    {
      label: 'Awaiting owner approval',
      value: indicators.awaiting_owner_approval,
      tone: indicators.awaiting_owner_approval > 0 ? 'text-amber-700' : 'text-slate-900',
      onClick: () => onOpenTasksFiltered({ status: 'Awaiting owner approval' }),
    },
    {
      label: 'Blocked tasks',
      value: indicators.blocked_tasks,
      tone: indicators.blocked_tasks > 0 ? 'text-red-700' : 'text-slate-900',
      onClick: () => onOpenTasksFiltered({ status: 'Blocked' }),
    },
    {
      label: 'Completed this week',
      value: indicators.completed_this_week,
      tone: 'text-emerald-700',
      onClick: () => onOpenTasksFiltered({ status: 'Completed' }),
    },
  ];

  return (
    <div className="space-y-8">
      {/* Top-level clickable 5-indicator strip */}
      <section aria-label="Operational indicators">
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 bg-white border border-slate-200 rounded-lg divide-y sm:divide-y-0 sm:divide-x divide-slate-200">
          {indicatorCards.map((item) => (
            <button
              key={item.label}
              type="button"
              onClick={item.onClick}
              className="group text-left px-4 py-3.5 hover:bg-slate-50 transition-colors focus-visible:outline-2 focus-visible:outline-slate-900"
            >
              <div className="text-xs text-slate-500 flex items-center justify-between gap-2">
                <span className="truncate">{item.label}</span>
                <ArrowRight className="w-3.5 h-3.5 text-slate-300 group-hover:text-slate-600 transition-colors shrink-0" />
              </div>
              <div className={`mt-1.5 text-2xl font-semibold font-mono tabular-nums ${item.tone}`}>
                {item.value}
              </div>
            </button>
          ))}
        </div>
      </section>

      {/* Section A — Owner attention required (most prominent) */}
      <section aria-labelledby="section-owner-attention">
        <div className="flex items-baseline justify-between gap-4 mb-3">
          <div>
            <h2 id="section-owner-attention" className="text-base font-semibold text-slate-900">
              Owner attention required
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Level 3 decisions requiring explicit owner authorization. Routine agent activity is excluded.
            </p>
          </div>
          <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
            {owner_attention_required.length} pending
          </span>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
          {owner_attention_required.length === 0 ? (
            <div className="px-5 py-8 text-center">
              <p className="text-sm font-medium text-slate-900">No owner decisions pending</p>
              <p className="text-xs text-slate-500 mt-1">
                All Level 3 approvals have been resolved. Routine Level 1 and Level 2 work continues under Chief of Staff oversight.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-slate-200">
              {owner_attention_required.map((apr) => (
                <div
                  key={apr.id}
                  className="px-5 py-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4 hover:bg-slate-50/70 transition-colors"
                >
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-slate-500">
                      <span className="font-mono text-slate-700">{apr.id}</span>
                      <span aria-hidden="true">·</span>
                      <span>{SCOPE_LABELS[apr.scope]}</span>
                      <span aria-hidden="true">·</span>
                      <span>{AGENT_LABELS[apr.responsible_agent]}</span>
                      <span aria-hidden="true">·</span>
                      <span className={`font-medium capitalize ${statusColorClass(apr.priority)}`}>
                        {apr.priority} priority
                      </span>
                    </div>
                    <p className="text-sm font-medium text-slate-900 leading-snug">{apr.decision_required}</p>
                    <p className="text-xs text-slate-600 leading-relaxed">
                      <span className="font-medium text-slate-800">CoS recommendation:</span> {apr.cos_recommendation}
                    </p>
                  </div>

                  <div className="flex flex-wrap lg:flex-nowrap items-center gap-5 shrink-0 pt-1 lg:pt-0">
                    <div className="text-xs text-slate-500 space-y-0.5 lg:text-right">
                      <div className="font-medium text-slate-800">{apr.time_sensitivity}</div>
                      <div>Effort: {apr.estimated_owner_effort}</div>
                    </div>
                    <button
                      type="button"
                      onClick={() => onOpenApproval(apr.id)}
                      className="px-4 py-2 text-xs font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer"
                    >
                      Review
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Section B — Current priorities */}
      <section aria-labelledby="section-current-priorities">
        <div className="flex items-baseline justify-between gap-4 mb-3">
          <div>
            <h2 id="section-current-priorities" className="text-base font-semibold text-slate-900">
              Current priorities
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Top active business initiatives prioritized by the Chief of Staff.
            </p>
          </div>
          <span className="text-xs font-mono tabular-nums text-slate-500">Top {current_priorities.length}</span>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
          <table className="w-full text-left border-collapse min-w-[780px]">
            <thead>
              <tr className="border-b border-slate-200 text-xs font-medium text-slate-500 bg-slate-50/60">
                <th className="py-2.5 px-4">Initiative</th>
                <th className="py-2.5 px-4">Expected business outcome</th>
                <th className="py-2.5 px-4">Responsible</th>
                <th className="py-2.5 px-4">Current stage</th>
                <th className="py-2.5 px-4 text-right">Progress</th>
                <th className="py-2.5 px-4">Next action</th>
                <th className="py-2.5 px-4 text-right">Target date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 text-xs">
              {current_priorities.map((init) => (
                <tr
                  key={init.id}
                  onClick={() => onOpenInitiative(init.id)}
                  className="hover:bg-slate-50 transition-colors cursor-pointer"
                >
                  <td className="py-3 px-4 align-top">
                    <div className="font-mono text-[11px] text-slate-400">{init.id}</div>
                    <div className="font-medium text-slate-900 mt-0.5">{init.title}</div>
                  </td>
                  <td className="py-3 px-4 align-top text-slate-600 max-w-[260px]">
                    {init.expected_commercial_benefit}
                  </td>
                  <td className="py-3 px-4 align-top text-slate-700 whitespace-nowrap">
                    {AGENT_LABELS[init.assigned_agents[0] ?? init.coordinator]}
                  </td>
                  <td className="py-3 px-4 align-top whitespace-nowrap">
                    <span className={`font-medium ${statusColorClass(init.current_stage)}`}>
                      {init.current_stage}
                    </span>
                  </td>
                  <td className="py-3 px-4 align-top text-right font-mono tabular-nums text-slate-700 whitespace-nowrap">
                    {init.task_completed ?? 0}/{init.task_total ?? 0} tasks
                  </td>
                  <td className="py-3 px-4 align-top text-slate-600 max-w-[240px]">
                    {init.next_action}
                  </td>
                  <td className="py-3 px-4 align-top text-right font-mono tabular-nums text-slate-500 whitespace-nowrap">
                    {formatShortDate(init.expected_completion_date)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Section C — Agent activity & Section D — Recent developments */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        <section aria-labelledby="section-agent-activity" className="xl:col-span-7">
          <div className="mb-3">
            <h2 id="section-agent-activity" className="text-base font-semibold text-slate-900">
              Agent activity
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Click any agent row to inspect its filtered task queue.
            </p>
          </div>

          <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
            <table className="w-full text-left border-collapse min-w-[580px]">
              <thead>
                <tr className="border-b border-slate-200 text-xs font-medium text-slate-500 bg-slate-50/60">
                  <th className="py-2.5 px-4">Agent</th>
                  <th className="py-2.5 px-4">Current assignment</th>
                  <th className="py-2.5 px-3 text-right">Active</th>
                  <th className="py-2.5 px-3 text-right">Review</th>
                  <th className="py-2.5 px-3 text-right">Blocked</th>
                  <th className="py-2.5 px-4 text-right">Last activity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 text-xs">
                {agent_activity.map((row) => (
                  <tr
                    key={row.agent_id}
                    onClick={() =>
                      row.role_type === 'on_demand_skill'
                        ? onOpenAgentProfile(row.agent_id)
                        : onOpenTasksFiltered({ agent: row.agent_id })
                    }
                    className="hover:bg-slate-50 transition-colors cursor-pointer"
                  >
                    <td className="py-2.5 px-4 whitespace-nowrap">
                      <div className="font-medium text-slate-900">{row.name}</div>
                      {row.role_type === 'on_demand_skill' && (
                        <div className="text-[11px] text-slate-400">On-demand review function</div>
                      )}
                    </td>
                    <td className="py-2.5 px-4 text-slate-600 max-w-[230px] truncate" title={row.current_assignment}>
                      {row.current_assignment}
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono tabular-nums text-slate-700">
                      {row.active_count}
                    </td>
                    <td
                      className={`py-2.5 px-3 text-right font-mono tabular-nums ${
                        row.awaiting_review_count > 0 ? 'text-amber-700 font-medium' : 'text-slate-400'
                      }`}
                    >
                      {row.awaiting_review_count}
                    </td>
                    <td
                      className={`py-2.5 px-3 text-right font-mono tabular-nums ${
                        row.blocked_count > 0 ? 'text-red-700 font-medium' : 'text-slate-400'
                      }`}
                    >
                      {row.blocked_count}
                    </td>
                    <td className="py-2.5 px-4 text-right font-mono tabular-nums text-slate-500 whitespace-nowrap">
                      {formatTimestamp(row.last_activity_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* Section D — Recent developments */}
        <section aria-labelledby="section-recent-developments" className="xl:col-span-5">
          <div className="mb-3">
            <h2 id="section-recent-developments" className="text-base font-semibold text-slate-900">
              Recent developments
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Material business, deliverable, quality review, and approval updates.
            </p>
          </div>

          <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-200">
            {recent_developments.map((dev) => (
              <div key={dev.id} className="px-4 py-3 text-xs space-y-1">
                <div className="flex items-center justify-between gap-2 text-slate-500">
                  <span className="font-medium text-slate-700">
                    {AGENT_LABELS[dev.actor] ?? dev.actor}
                    <span className="font-normal text-slate-400"> · {dev.category.replace(/_/g, ' ')}</span>
                  </span>
                  <span className="font-mono tabular-nums text-[11px] text-slate-400 shrink-0">
                    {formatTimestamp(dev.timestamp)}
                  </span>
                </div>
                <p className="text-slate-700 leading-relaxed">{dev.summary}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
};
