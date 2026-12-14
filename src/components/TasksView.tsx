import React, { useMemo, useState } from 'react';
import { Plus, Search, X } from 'lucide-react';
import {
  AGENT_LABELS,
  ALL_TASK_DISPLAY_STATUSES,
  formatAuthorityTier,
  formatReviewStatus,
  formatShortDate,
  formatTimestamp,
  statusColorClass,
  type AgentId,
  type AuthorityTier,
  type DeliverableArtifact,
  type InitiativeRecord,
  type PriorityLevel,
  type TaskDisplayStatus,
  type TaskRecord,
} from '../types';

interface TasksViewProps {
  tasks: TaskRecord[];
  initiatives: InitiativeRecord[];
  initialFilter?: { status?: TaskDisplayStatus | 'active'; agent?: AgentId };
  onCreateTask: (payload: Record<string, unknown>) => Promise<void>;
  onUpdateStatus: (taskId: string, nextStatus: TaskDisplayStatus, note?: string) => Promise<void>;
  onSubmitDeliverable: (
    taskId: string,
    payload: {
      title: string;
      type: DeliverableArtifact['type'];
      summary: string;
      supporting_evidence: string[];
      limitations: string[];
      commercial_implications?: string;
    }
  ) => Promise<void>;
  onCommissionQa: (taskId: string) => Promise<void>;
  onOpenReviewQueue: () => void;
}

const SPECIALIST_AGENTS: AgentId[] = [
  'agent-customer-intelligence',
  'agent-product-innovation',
  'agent-seo-marketplace',
  'agent-aeo-brand-authority',
  'agent-faceless-marketing',
  'agent-chief-of-staff',
];

const KANBAN_COLUMNS: Array<{ key: string; label: string; statuses: TaskDisplayStatus[] }> = [
  { key: 'queued', label: 'Backlog & Assigned', statuses: ['Backlog', 'Assigned', 'Deferred'] },
  { key: 'active', label: 'In Progress & Revision', statuses: ['In progress', 'Revision required'] },
  { key: 'review', label: 'Review & Approval', statuses: ['Awaiting CoS review', 'Awaiting owner approval', 'Approved'] },
  { key: 'blocked', label: 'Blocked', statuses: ['Blocked'] },
  { key: 'done', label: 'Completed & Closed', statuses: ['Completed', 'Cancelled'] },
];

export const TasksView: React.FC<TasksViewProps> = ({
  tasks,
  initiatives,
  initialFilter,
  onCreateTask,
  onUpdateStatus,
  onSubmitDeliverable,
  onCommissionQa,
  onOpenReviewQueue,
}) => {
  const [viewMode, setViewMode] = useState<'list' | 'kanban'>('list');
  const [search, setSearch] = useState('');
  const [agentFilter, setAgentFilter] = useState<string>(initialFilter?.agent ?? 'all');
  const [initiativeFilter, setInitiativeFilter] = useState<string>('all');
  const [priorityFilter, setPriorityFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>(initialFilter?.status ?? 'all');
  const [authorityFilter, setAuthorityFilter] = useState<string>('all');
  const [dueFilter, setDueFilter] = useState<string>('all');

  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [detailTab, setDetailTab] = useState<'overview' | 'deliverables' | 'review' | 'activity'>('overview');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showSubmitDeliverable, setShowSubmitDeliverable] = useState(false);
  const [busy, setBusy] = useState(false);

  // Sync external filter jumps (e.g. clicking an indicator on Overview)
  React.useEffect(() => {
    if (initialFilter?.status) setStatusFilter(initialFilter.status);
    else if (initialFilter && !initialFilter.status) setStatusFilter('all');
    if (initialFilter?.agent) setAgentFilter(initialFilter.agent);
    else if (initialFilter && !initialFilter.agent) setAgentFilter('all');
  }, [initialFilter]);

  const selectedTask = useMemo(
    () => tasks.find((t) => t.id === selectedTaskId) ?? null,
    [tasks, selectedTaskId]
  );

  const filteredTasks = useMemo(() => {
    const q = search.trim().toLowerCase();
    return tasks.filter((t) => {
      if (q) {
        const haystack = `${t.id} ${t.title} ${t.objective} ${t.initiative_title ?? ''} ${AGENT_LABELS[t.assigned_to]}`.toLowerCase();
        if (!haystack.includes(q)) return false;
      }
      if (agentFilter !== 'all' && t.assigned_to !== agentFilter) return false;
      if (initiativeFilter !== 'all' && t.initiative_id !== initiativeFilter) return false;
      if (priorityFilter !== 'all' && t.priority !== priorityFilter) return false;
      if (authorityFilter !== 'all' && t.review_authority !== authorityFilter) return false;
      if (statusFilter === 'active') {
        if (!['Assigned', 'In progress', 'Awaiting CoS review', 'Revision required', 'Awaiting owner approval', 'Approved'].includes(t.display_status)) {
          return false;
        }
      } else if (statusFilter !== 'all' && t.display_status !== statusFilter) {
        return false;
      }
      if (dueFilter === 'has_due' && !t.due_date) return false;
      if (dueFilter === 'due_soon') {
        if (!t.due_date) return false;
        const diff = new Date(t.due_date).getTime() - new Date('2026-12-13').getTime();
        if (diff > 5 * 86400000) return false;
      }
      return true;
    });
  }, [tasks, search, agentFilter, initiativeFilter, priorityFilter, authorityFilter, statusFilter, dueFilter]);

  const hasFilters =
    search !== '' ||
    agentFilter !== 'all' ||
    initiativeFilter !== 'all' ||
    priorityFilter !== 'all' ||
    statusFilter !== 'all' ||
    authorityFilter !== 'all' ||
    dueFilter !== 'all';

  const clearFilters = () => {
    setSearch('');
    setAgentFilter('all');
    setInitiativeFilter('all');
    setPriorityFilter('all');
    setStatusFilter('all');
    setAuthorityFilter('all');
    setDueFilter('all');
  };

  return (
    <div className="space-y-4">
      {/* Toolbar */}
      <div className="bg-white border border-slate-200 rounded-lg p-3.5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 flex-1 min-w-[220px] max-w-md relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 pointer-events-none" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search task ID, title, objective, or agent..."
              className="w-full pl-8 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-md focus:bg-white focus:outline-none focus:border-slate-900"
            />
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <div className="flex items-center bg-slate-100 p-0.5 rounded-md">
              <button
                type="button"
                onClick={() => setViewMode('list')}
                className={`px-3 py-1 text-xs font-medium rounded transition-colors whitespace-nowrap cursor-pointer ${
                  viewMode === 'list' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                List
              </button>
              <button
                type="button"
                onClick={() => setViewMode('kanban')}
                className={`px-3 py-1 text-xs font-medium rounded transition-colors whitespace-nowrap cursor-pointer ${
                  viewMode === 'kanban' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Board
              </button>
            </div>

            <button
              type="button"
              onClick={() => setShowCreateModal(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              Create Task
            </button>
          </div>
        </div>

        {/* Filter row */}
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select
            aria-label="Filter by agent"
            value={agentFilter}
            onChange={(e) => setAgentFilter(e.target.value)}
            className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-md text-slate-700 focus:outline-none focus:border-slate-900"
          >
            <option value="all">All agents</option>
            {SPECIALIST_AGENTS.map((id) => (
              <option key={id} value={id}>
                {AGENT_LABELS[id]}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by initiative"
            value={initiativeFilter}
            onChange={(e) => setInitiativeFilter(e.target.value)}
            className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-md text-slate-700 max-w-[200px] focus:outline-none focus:border-slate-900"
          >
            <option value="all">All initiatives</option>
            {initiatives.map((init) => (
              <option key={init.id} value={init.id}>
                {init.id} · {init.title}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-md text-slate-700 focus:outline-none focus:border-slate-900"
          >
            <option value="all">All statuses</option>
            <option value="active">All active tasks</option>
            {ALL_TASK_DISPLAY_STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by priority"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-md text-slate-700 focus:outline-none focus:border-slate-900"
          >
            <option value="all">All priorities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>

          <select
            aria-label="Filter by review authority"
            value={authorityFilter}
            onChange={(e) => setAuthorityFilter(e.target.value)}
            className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-md text-slate-700 focus:outline-none focus:border-slate-900"
          >
            <option value="all">All authority tiers</option>
            <option value="level_1">Level 1 · Autonomous</option>
            <option value="level_2">Level 2 · Chief of Staff</option>
            <option value="level_3">Level 3 · Owner</option>
          </select>

          <select
            aria-label="Filter by due date"
            value={dueFilter}
            onChange={(e) => setDueFilter(e.target.value)}
            className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-md text-slate-700 focus:outline-none focus:border-slate-900"
          >
            <option value="all">Any due date</option>
            <option value="due_soon">Due within 5 days</option>
            <option value="has_due">Has due date</option>
          </select>

          {hasFilters && (
            <button
              type="button"
              onClick={clearFilters}
              className="px-2 py-1 text-slate-500 hover:text-slate-900 underline underline-offset-2 cursor-pointer"
            >
              Reset filters
            </button>
          )}

          <span className="ml-auto font-mono tabular-nums text-slate-500">
            {filteredTasks.length} of {tasks.length} tasks
          </span>
        </div>
      </div>

      {/* Main list or Kanban board */}
      {filteredTasks.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-lg px-6 py-12 text-center">
          <p className="text-sm font-medium text-slate-900">No tasks match the current filters</p>
          <p className="text-xs text-slate-500 mt-1">Adjust your filter criteria or prepare a new assignment.</p>
          <div className="mt-4 flex justify-center gap-3">
            {hasFilters && (
              <button
                type="button"
                onClick={clearFilters}
                className="px-3.5 py-1.5 text-xs font-medium text-slate-700 border border-slate-200 rounded-md hover:bg-slate-50 cursor-pointer"
              >
                Clear filters
              </button>
            )}
            <button
              type="button"
              onClick={() => setShowCreateModal(true)}
              className="px-3.5 py-1.5 text-xs font-medium text-white bg-slate-900 rounded-md hover:bg-slate-800 cursor-pointer"
            >
              Create Task
            </button>
          </div>
        </div>
      ) : viewMode === 'list' ? (
        <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
          <table className="w-full text-left border-collapse min-w-[1040px]">
            <thead>
              <tr className="border-b border-slate-200 text-xs font-medium text-slate-500 bg-slate-50/60">
                <th className="py-2.5 px-3.5">Task ID</th>
                <th className="py-2.5 px-3.5">Task title</th>
                <th className="py-2.5 px-3.5">Assigned agent</th>
                <th className="py-2.5 px-3.5">Initiative</th>
                <th className="py-2.5 px-3">Priority</th>
                <th className="py-2.5 px-3.5">Status</th>
                <th className="py-2.5 px-3.5">Next action</th>
                <th className="py-2.5 px-3 text-right">Due</th>
                <th className="py-2.5 px-3.5">Review status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 text-xs">
              {filteredTasks.map((task) => (
                <tr
                  key={task.id}
                  onClick={() => {
                    setSelectedTaskId(task.id);
                    setDetailTab('overview');
                  }}
                  className={`hover:bg-slate-50 transition-colors cursor-pointer ${
                    selectedTaskId === task.id ? 'bg-slate-50' : ''
                  }`}
                >
                  <td className="py-2.5 px-3.5 font-mono tabular-nums text-slate-500 whitespace-nowrap align-top">
                    {task.id}
                  </td>
                  <td className="py-2.5 px-3.5 align-top max-w-[260px]">
                    <div className="font-medium text-slate-900 leading-snug">{task.title}</div>
                    {task.assignment_state === 'prepared_draft' && (
                      <div className="text-[11px] text-slate-400 mt-0.5">Prepared draft (not yet delegated)</div>
                    )}
                  </td>
                  <td className="py-2.5 px-3.5 text-slate-700 whitespace-nowrap align-top">
                    {AGENT_LABELS[task.assigned_to]}
                  </td>
                  <td className="py-2.5 px-3.5 text-slate-600 align-top max-w-[180px] truncate" title={task.initiative_title}>
                    <span className="font-mono text-[11px] text-slate-400 mr-1">{task.initiative_id}</span>
                    {task.initiative_title}
                  </td>
                  <td className={`py-2.5 px-3 capitalize font-medium whitespace-nowrap align-top ${statusColorClass(task.priority)}`}>
                    {task.priority}
                  </td>
                  <td className={`py-2.5 px-3.5 font-medium whitespace-nowrap align-top ${statusColorClass(task.display_status)}`}>
                    {task.display_status}
                  </td>
                  <td className="py-2.5 px-3.5 text-slate-600 align-top max-w-[220px] truncate" title={task.next_action}>
                    {task.next_action}
                  </td>
                  <td className="py-2.5 px-3 text-right font-mono tabular-nums text-slate-500 whitespace-nowrap align-top">
                    {formatShortDate(task.due_date)}
                  </td>
                  <td className={`py-2.5 px-3.5 whitespace-nowrap align-top ${statusColorClass(task.review_status)}`}>
                    {formatReviewStatus(task.review_status)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4 items-start">
          {KANBAN_COLUMNS.map((col) => {
            const colTasks = filteredTasks.filter((t) => col.statuses.includes(t.display_status));
            return (
              <div key={col.key} className="bg-white border border-slate-200 rounded-lg overflow-hidden">
                <div className="px-3.5 py-2.5 border-b border-slate-200 bg-slate-50/70 flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-800">{col.label}</span>
                  <span className="text-xs font-mono tabular-nums text-slate-500">{colTasks.length}</span>
                </div>
                <div className="divide-y divide-slate-200">
                  {colTasks.length === 0 ? (
                    <div className="px-3.5 py-6 text-xs text-slate-400 text-center">Empty</div>
                  ) : (
                    colTasks.map((task) => (
                      <button
                        key={task.id}
                        type="button"
                        onClick={() => {
                          setSelectedTaskId(task.id);
                          setDetailTab('overview');
                        }}
                        className="w-full text-left px-3.5 py-3 hover:bg-slate-50 transition-colors space-y-1.5 cursor-pointer"
                      >
                        <div className="flex items-center justify-between gap-2 text-[11px]">
                          <span className="font-mono text-slate-400">{task.id}</span>
                          <span className={`font-medium capitalize ${statusColorClass(task.priority)}`}>
                            {task.priority}
                          </span>
                        </div>
                        <div className="text-xs font-medium text-slate-900 leading-snug">{task.title}</div>
                        <div className="text-[11px] text-slate-500">
                          {AGENT_LABELS[task.assigned_to]} ·{' '}
                          <span className={statusColorClass(task.display_status)}>{task.display_status}</span>
                        </div>
                      </button>
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Task Detail Slide-Over Panel (4 Tabs) */}
      {selectedTask && (
        <div className="fixed inset-0 z-40 flex justify-end bg-slate-900/20" onClick={() => setSelectedTaskId(null)}>
          <aside
            className="w-full max-w-2xl bg-white h-full border-l border-slate-200 flex flex-col shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="px-6 py-4 border-b border-slate-200 flex items-start justify-between gap-4">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                  <span className="font-mono text-slate-700">{selectedTask.id}</span>
                  <span>·</span>
                  <span className="font-mono">v{selectedTask.record_version}</span>
                  <span>·</span>
                  <span>Canonical: {selectedTask.status}</span>
                  <span>·</span>
                  <span className={`font-medium ${statusColorClass(selectedTask.display_status)}`}>
                    {selectedTask.display_status}
                  </span>
                </div>
                <h3 className="text-base font-semibold text-slate-900 mt-1 leading-snug">
                  {selectedTask.title}
                </h3>
              </div>
              <button
                type="button"
                aria-label="Close task detail"
                onClick={() => setSelectedTaskId(null)}
                className="p-1.5 text-slate-400 hover:text-slate-900 rounded cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* 4 tabs */}
            <div className="px-6 border-b border-slate-200 flex items-center gap-6 text-xs font-medium">
              {(['overview', 'deliverables', 'review', 'activity'] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setDetailTab(tab)}
                  className={`py-2.5 border-b-2 capitalize transition-colors cursor-pointer ${
                    detailTab === tab
                      ? 'border-slate-900 text-slate-900'
                      : 'border-transparent text-slate-500 hover:text-slate-900'
                  }`}
                >
                  {tab}
                  {tab === 'deliverables' ? ` (${selectedTask.submitted_deliverables.length})` : ''}
                </button>
              ))}
            </div>

            <div className="flex-1 overflow-y-auto px-6 py-5 space-y-6 text-xs">
              {detailTab === 'overview' && (
                <>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 pb-5 border-b border-slate-200">
                    <div>
                      <div className="text-slate-400">Assigned agent</div>
                      <div className="font-medium text-slate-900 mt-0.5">{AGENT_LABELS[selectedTask.assigned_to]}</div>
                    </div>
                    <div>
                      <div className="text-slate-400">Coordinator / Owner</div>
                      <div className="font-medium text-slate-900 mt-0.5">{AGENT_LABELS[selectedTask.owner]}</div>
                    </div>
                    <div>
                      <div className="text-slate-400">Initiative</div>
                      <div className="font-medium text-slate-900 mt-0.5 font-mono">{selectedTask.initiative_id}</div>
                    </div>
                    <div>
                      <div className="text-slate-400">Priority & Authority</div>
                      <div className="font-medium text-slate-900 mt-0.5 capitalize">
                        {selectedTask.priority} · {formatAuthorityTier(selectedTask.review_authority)}
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-400">Due date</div>
                      <div className="font-medium font-mono text-slate-900 mt-0.5">
                        {formatShortDate(selectedTask.due_date)}
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-400">Assignment state</div>
                      <div className="font-medium text-slate-900 mt-0.5">
                        {selectedTask.assignment_state === 'delegated' ? 'Delegated' : 'Prepared draft'}
                      </div>
                    </div>
                  </div>

                  {/* Status & Operational actions */}
                  <div className="space-y-2 pb-5 border-b border-slate-200">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <label htmlFor="task-status-select" className="font-medium text-slate-800">
                        Update status (backend validated)
                      </label>
                      <span className="text-slate-500">Execution: {selectedTask.execution_status}</span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <select
                        id="task-status-select"
                        disabled={busy}
                        value={selectedTask.display_status}
                        onChange={async (e) => {
                          setBusy(true);
                          try {
                            await onUpdateStatus(selectedTask.id, e.target.value as TaskDisplayStatus);
                          } finally {
                            setBusy(false);
                          }
                        }}
                        className="px-2.5 py-1.5 bg-white border border-slate-200 rounded-md text-slate-900 focus:outline-none focus:border-slate-900"
                      >
                        {ALL_TASK_DISPLAY_STATUSES.map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>

                      {!selectedTask.educational_qa_id && (
                        <button
                          type="button"
                          disabled={busy}
                          onClick={async () => {
                            setBusy(true);
                            try {
                              await onCommissionQa(selectedTask.id);
                            } finally {
                              setBusy(false);
                            }
                          }}
                          className="px-3 py-1.5 text-xs font-medium text-slate-800 border border-slate-200 hover:bg-slate-50 rounded-md transition-colors cursor-pointer"
                        >
                          Commission Educational QA
                        </button>
                      )}

                      {selectedTask.display_status === 'Awaiting CoS review' && (
                        <button
                          type="button"
                          onClick={onOpenReviewQueue}
                          className="px-3 py-1.5 text-xs font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md transition-colors cursor-pointer"
                        >
                          Open in CoS Review Queue
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="space-y-4">
                    <div>
                      <h4 className="font-semibold text-slate-900 mb-1">Business objective</h4>
                      <p className="text-slate-700 leading-relaxed">{selectedTask.objective}</p>
                    </div>
                    <div>
                      <h4 className="font-semibold text-slate-900 mb-1">Expected deliverable</h4>
                      <p className="text-slate-700">{selectedTask.expected_deliverable}</p>
                    </div>
                    <div>
                      <h4 className="font-semibold text-slate-900 mb-1">Acceptance criteria</h4>
                      <ul className="list-disc pl-4 space-y-1 text-slate-700">
                        {selectedTask.acceptance_criteria.map((c, idx) => (
                          <li key={idx}>{c}</li>
                        ))}
                      </ul>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div>
                        <h4 className="font-semibold text-slate-900 mb-1">Dependencies</h4>
                        <p className="text-slate-600 font-mono">
                          {selectedTask.dependencies.length > 0 ? selectedTask.dependencies.join(', ') : 'None'}
                        </p>
                      </div>
                      <div>
                        <h4 className="font-semibold text-slate-900 mb-1">Approval requirements</h4>
                        <p className="text-slate-600">{selectedTask.approval_requirements}</p>
                      </div>
                    </div>
                    <div>
                      <h4 className="font-semibold text-slate-900 mb-1">Operating boundaries & skills</h4>
                      <p className="text-slate-600">
                        Boundaries: {selectedTask.operating_boundaries.join(' · ') || 'Standard governance'}
                      </p>
                      <p className="text-slate-500 mt-1">
                        Skills: {selectedTask.applicable_skills.join(', ') || '—'} · Drive ID:{' '}
                        <span className="font-mono">{selectedTask.drive_file_id}</span>
                      </p>
                    </div>
                  </div>
                </>
              )}

              {detailTab === 'deliverables' && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <p className="text-slate-500">
                      Authoritative deliverables stored in Google Drive (`09 - Business Deliverables` / `08 - Research and Evidence`).
                    </p>
                    <button
                      type="button"
                      onClick={() => setShowSubmitDeliverable((v) => !v)}
                      className="px-3 py-1.5 font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md whitespace-nowrap cursor-pointer"
                    >
                      {showSubmitDeliverable ? 'Cancel' : 'Record submission'}
                    </button>
                  </div>

                  {showSubmitDeliverable && (
                    <DeliverableSubmissionForm
                      onSubmit={async (payload) => {
                        await onSubmitDeliverable(selectedTask.id, payload);
                        setShowSubmitDeliverable(false);
                      }}
                    />
                  )}

                  {selectedTask.submitted_deliverables.length === 0 ? (
                    <div className="border border-slate-200 rounded-lg p-6 text-center text-slate-500">
                      No deliverables submitted yet for {selectedTask.id}.
                    </div>
                  ) : (
                    <div className="divide-y divide-slate-200 border border-slate-200 rounded-lg">
                      {selectedTask.submitted_deliverables.map((del) => (
                        <div key={del.id} className="p-4 space-y-2">
                          <div className="flex items-baseline justify-between gap-2">
                            <div className="font-semibold text-slate-900">
                              {del.title}{' '}
                              <span className="font-mono font-normal text-slate-500">v{del.version}</span>
                            </div>
                            <span className="font-mono text-[11px] text-slate-400">
                              {formatTimestamp(del.submitted_at)}
                            </span>
                          </div>
                          <div className="text-slate-500">
                            {del.type.replace(/_/g, ' ')} · {del.drive_layer} · Drive File ID:{' '}
                            <span className="font-mono text-slate-700">{del.drive_file_id}</span>
                          </div>
                          <p className="text-slate-700 leading-relaxed">{del.summary}</p>
                          {del.supporting_evidence.length > 0 && (
                            <div className="text-slate-600">
                              <span className="font-medium text-slate-800">Evidence:</span>{' '}
                              {del.supporting_evidence.join('; ')}
                            </div>
                          )}
                          {del.limitations.length > 0 && (
                            <div className="text-slate-600">
                              <span className="font-medium text-slate-800">Limitations:</span>{' '}
                              {del.limitations.join('; ')}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {detailTab === 'review' && (
                <div className="space-y-5">
                  <div className="border border-slate-200 rounded-lg p-4 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900">Independent Educational QA Status</span>
                      <span
                        className={`font-medium ${
                          selectedTask.educational_qa
                            ? statusColorClass(selectedTask.educational_qa.verdict)
                            : 'text-slate-500'
                        }`}
                      >
                        {selectedTask.educational_qa
                          ? `${selectedTask.educational_qa.id} · ${selectedTask.educational_qa.verdict.toUpperCase()}`
                          : selectedTask.requires_educational_qa
                            ? 'Required — not yet commissioned'
                            : 'Not required for this task'}
                      </span>
                    </div>
                    {selectedTask.educational_qa && (
                      <div className="space-y-1.5 text-slate-700 pt-1">
                        {selectedTask.educational_qa.findings.map((f, i) => (
                          <p key={i}>• {f}</p>
                        ))}
                        {selectedTask.educational_qa.blocking_issues.length > 0 && (
                          <div className="pt-1 text-red-700 font-medium">
                            Blocking issues: {selectedTask.educational_qa.blocking_issues.join(' · ')}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  <div>
                    <h4 className="font-semibold text-slate-900 mb-2">Versioned review history</h4>
                    {selectedTask.review_history.length === 0 ? (
                      <p className="text-slate-500">No review decisions recorded yet.</p>
                    ) : (
                      <div className="divide-y divide-slate-200 border border-slate-200 rounded-lg">
                        {selectedTask.review_history.map((rev) => (
                          <div key={rev.id} className="p-3.5 space-y-1">
                            <div className="flex items-center justify-between text-slate-500">
                              <span className="font-medium text-slate-900">
                                {AGENT_LABELS[rev.reviewer]} · {rev.action.replace(/_/g, ' ')} (v{rev.deliverable_version})
                              </span>
                              <span className="font-mono text-[11px]">{formatTimestamp(rev.timestamp)}</span>
                            </div>
                            <p className="text-slate-700">{rev.comments}</p>
                            {rev.corrective_actions && rev.corrective_actions.length > 0 && (
                              <p className="text-amber-800">
                                Corrective actions: {rev.corrective_actions.join('; ')}
                              </p>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {detailTab === 'activity' && (
                <div className="divide-y divide-slate-200 border border-slate-200 rounded-lg">
                  {selectedTask.activity_log.map((act) => (
                    <div key={act.id} className="p-3.5 space-y-1">
                      <div className="flex items-center justify-between text-slate-500">
                        <span className="font-medium text-slate-800">{AGENT_LABELS[act.actor]}</span>
                        <span className="font-mono text-[11px]">{formatTimestamp(act.timestamp)}</span>
                      </div>
                      <p className="text-slate-700">{act.summary}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </aside>
        </div>
      )}

      {/* Create Task Modal */}
      {showCreateModal && (
        <CreateTaskModal
          initiatives={initiatives}
          existingTasks={tasks}
          onClose={() => setShowCreateModal(false)}
          onSubmit={async (payload) => {
            await onCreateTask(payload);
            setShowCreateModal(false);
          }}
        />
      )}
    </div>
  );
};

const DeliverableSubmissionForm: React.FC<{
  onSubmit: (payload: {
    title: string;
    type: DeliverableArtifact['type'];
    summary: string;
    supporting_evidence: string[];
    limitations: string[];
    commercial_implications?: string;
  }) => Promise<void>;
}> = ({ onSubmit }) => {
  const [title, setTitle] = useState('');
  const [type, setType] = useState<DeliverableArtifact['type']>('report');
  const [summary, setSummary] = useState('');
  const [evidence, setEvidence] = useState('');
  const [limitations, setLimitations] = useState('');
  const [commercial, setCommercial] = useState('');
  const [submitting, setSubmitting] = useState(false);

  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        if (!title.trim() || !summary.trim()) return;
        setSubmitting(true);
        try {
          await onSubmit({
            title,
            type,
            summary,
            supporting_evidence: evidence.split('\n').map((s) => s.trim()).filter(Boolean),
            limitations: limitations.split('\n').map((s) => s.trim()).filter(Boolean),
            commercial_implications: commercial,
          });
        } finally {
          setSubmitting(false);
        }
      }}
      className="border border-slate-200 rounded-lg p-4 bg-slate-50 space-y-3"
    >
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="sm:col-span-2">
          <label className="block text-slate-700 font-medium mb-1">Deliverable title</label>
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. CVC Mini-Books VA Specification v2"
            className="w-full px-2.5 py-1.5 bg-white border border-slate-200 rounded-md"
          />
        </div>
        <div>
          <label className="block text-slate-700 font-medium mb-1">Type</label>
          <select
            value={type}
            onChange={(e) => setType(e.target.value as DeliverableArtifact['type'])}
            className="w-full px-2.5 py-1.5 bg-white border border-slate-200 rounded-md"
          >
            <option value="report">Report</option>
            <option value="specification">Specification</option>
            <option value="spreadsheet">Spreadsheet</option>
            <option value="listing_draft">Listing draft</option>
            <option value="campaign_brief">Campaign brief</option>
            <option value="recommendation">Recommendation</option>
          </select>
        </div>
      </div>
      <div>
        <label className="block text-slate-700 font-medium mb-1">Summary</label>
        <textarea
          required
          rows={2}
          value={summary}
          onChange={(e) => setSummary(e.target.value)}
          placeholder="Concise summary of findings or specification changes..."
          className="w-full px-2.5 py-1.5 bg-white border border-slate-200 rounded-md"
        />
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div>
          <label className="block text-slate-700 font-medium mb-1">Supporting evidence (one per line)</label>
          <textarea
            rows={2}
            value={evidence}
            onChange={(e) => setEvidence(e.target.value)}
            className="w-full px-2.5 py-1.5 bg-white border border-slate-200 rounded-md"
          />
        </div>
        <div>
          <label className="block text-slate-700 font-medium mb-1">Known limitations (one per line)</label>
          <textarea
            rows={2}
            value={limitations}
            onChange={(e) => setLimitations(e.target.value)}
            className="w-full px-2.5 py-1.5 bg-white border border-slate-200 rounded-md"
          />
        </div>
      </div>
      <div>
        <label className="block text-slate-700 font-medium mb-1">Commercial implications (optional)</label>
        <input
          value={commercial}
          onChange={(e) => setCommercial(e.target.value)}
          className="w-full px-2.5 py-1.5 bg-white border border-slate-200 rounded-md"
        />
      </div>
      <div className="flex justify-end">
        <button
          type="submit"
          disabled={submitting}
          className="px-3.5 py-1.5 font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md cursor-pointer"
        >
          {submitting ? 'Saving...' : 'Submit for CoS Review'}
        </button>
      </div>
    </form>
  );
};

const CreateTaskModal: React.FC<{
  initiatives: InitiativeRecord[];
  existingTasks: TaskRecord[];
  onClose: () => void;
  onSubmit: (payload: Record<string, unknown>) => Promise<void>;
}> = ({ initiatives, existingTasks, onClose, onSubmit }) => {
  const [title, setTitle] = useState('');
  const [objective, setObjective] = useState('');
  const [assignedTo, setAssignedTo] = useState<AgentId>('agent-customer-intelligence');
  const [expectedDeliverable, setExpectedDeliverable] = useState('');
  const [criteriaText, setCriteriaText] = useState('');
  const [showOptional, setShowOptional] = useState(false);

  const [initiativeId, setInitiativeId] = useState(initiatives[0]?.id ?? '');
  const [priority, setPriority] = useState<PriorityLevel>('medium');
  const [dueDate, setDueDate] = useState('');
  const [dependencies, setDependencies] = useState('');
  const [estimatedEffort, setEstimatedEffort] = useState('');
  const [approvalRequirements, setApprovalRequirements] = useState('Level 2 Chief of Staff review');
  const [boundariesText, setBoundariesText] = useState('Draft preparation only; no external publishing without Level 3 approval');
  const [requiresQa, setRequiresQa] = useState(false);
  const [reviewAuthority, setReviewAuthority] = useState<AuthorityTier>('level_2');
  const [submitting, setSubmitting] = useState(false);

  const handleCreate = async (assignmentState: 'prepared_draft' | 'delegated') => {
    const criteria = criteriaText
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean);
    if (!title.trim() || !objective.trim() || !expectedDeliverable.trim() || criteria.length === 0) return;
    setSubmitting(true);
    try {
      await onSubmit({
        title,
        objective,
        assigned_to: assignedTo,
        expected_deliverable: expectedDeliverable,
        acceptance_criteria: criteria,
        initiative_id: initiativeId || undefined,
        priority,
        due_date: dueDate || null,
        dependencies: dependencies
          .split(',')
          .map((d) => d.trim())
          .filter(Boolean),
        estimated_effort: estimatedEffort,
        approval_requirements: approvalRequirements,
        operating_boundaries: boundariesText
          .split('\n')
          .map((b) => b.trim())
          .filter(Boolean),
        requires_educational_qa: requiresQa,
        review_authority: reviewAuthority,
        assignment_state: assignmentState,
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/30 p-4" onClick={onClose}>
      <div
        className="w-full max-w-xl bg-white border border-slate-200 rounded-lg shadow-xl max-h-[90vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-900">Create Task Assignment</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Prepare a structured draft assignment or delegate directly to an agent queue.
            </p>
          </div>
          <button type="button" onClick={onClose} className="p-1 text-slate-400 hover:text-slate-900 cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-3.5 text-xs">
          <div>
            <label className="block font-medium text-slate-800 mb-1">Task title *</label>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Audit TpT decodable reader keywords for Grade 1"
              className="w-full px-3 py-2 border border-slate-200 rounded-md focus:outline-none focus:border-slate-900"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block font-medium text-slate-800 mb-1">Assigned agent *</label>
              <select
                value={assignedTo}
                onChange={(e) => setAssignedTo(e.target.value as AgentId)}
                className="w-full px-3 py-2 border border-slate-200 rounded-md bg-white focus:outline-none focus:border-slate-900"
              >
                {SPECIALIST_AGENTS.map((id) => (
                  <option key={id} value={id}>
                    {AGENT_LABELS[id]}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-800 mb-1">Related initiative</label>
              <select
                value={initiativeId}
                onChange={(e) => setInitiativeId(e.target.value)}
                className="w-full px-3 py-2 border border-slate-200 rounded-md bg-white focus:outline-none focus:border-slate-900"
              >
                {initiatives.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.id} · {i.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block font-medium text-slate-800 mb-1">Business objective *</label>
            <textarea
              required
              rows={2}
              value={objective}
              onChange={(e) => setObjective(e.target.value)}
              placeholder="What decision or commercial outcome does this assignment support?"
              className="w-full px-3 py-2 border border-slate-200 rounded-md focus:outline-none focus:border-slate-900"
            />
          </div>

          <div>
            <label className="block font-medium text-slate-800 mb-1">Expected deliverable *</label>
            <input
              required
              value={expectedDeliverable}
              onChange={(e) => setExpectedDeliverable(e.target.value)}
              placeholder="e.g. Keyword opportunity table & draft listing copy"
              className="w-full px-3 py-2 border border-slate-200 rounded-md focus:outline-none focus:border-slate-900"
            />
          </div>

          <div>
            <label className="block font-medium text-slate-800 mb-1">Acceptance criteria * (one per line)</label>
            <textarea
              required
              rows={2}
              value={criteriaText}
              onChange={(e) => setCriteriaText(e.target.value)}
              placeholder="Separate verified evidence from estimates&#10;Zero live marketplace edits before Level 3 approval"
              className="w-full px-3 py-2 border border-slate-200 rounded-md focus:outline-none focus:border-slate-900"
            />
          </div>

          <div className="pt-1">
            <button
              type="button"
              onClick={() => setShowOptional((v) => !v)}
              className="text-slate-600 hover:text-slate-900 font-medium underline underline-offset-2 cursor-pointer"
            >
              {showOptional ? 'Hide optional governance & scheduling fields' : 'Show optional fields (priority, due date, dependencies, QA)'}
            </button>
          </div>

          {showOptional && (
            <div className="space-y-3 pt-2 border-t border-slate-200">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block font-medium text-slate-800 mb-1">Priority</label>
                  <select
                    value={priority}
                    onChange={(e) => setPriority(e.target.value as PriorityLevel)}
                    className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md bg-white"
                  >
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium text-slate-800 mb-1">Review authority</label>
                  <select
                    value={reviewAuthority}
                    onChange={(e) => setReviewAuthority(e.target.value as AuthorityTier)}
                    className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md bg-white"
                  >
                    <option value="level_1">Level 1 · Autonomous</option>
                    <option value="level_2">Level 2 · CoS</option>
                    <option value="level_3">Level 3 · Owner</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium text-slate-800 mb-1">Due date</label>
                  <input
                    type="date"
                    value={dueDate}
                    onChange={(e) => setDueDate(e.target.value)}
                    className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md bg-white"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-medium text-slate-800 mb-1">Dependencies (Task IDs)</label>
                  <input
                    value={dependencies}
                    onChange={(e) => setDependencies(e.target.value)}
                    placeholder={existingTasks.slice(0, 2).map((t) => t.id).join(', ')}
                    className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md"
                  />
                </div>
                <div>
                  <label className="block font-medium text-slate-800 mb-1">Estimated effort</label>
                  <input
                    value={estimatedEffort}
                    onChange={(e) => setEstimatedEffort(e.target.value)}
                    placeholder="e.g. 2 hrs research"
                    className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md"
                  />
                </div>
              </div>

              <div>
                <label className="block font-medium text-slate-800 mb-1">Approval requirements</label>
                <input
                  value={approvalRequirements}
                  onChange={(e) => setApprovalRequirements(e.target.value)}
                  className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md"
                />
              </div>

              <div>
                <label className="block font-medium text-slate-800 mb-1">Operating boundaries</label>
                <textarea
                  rows={2}
                  value={boundariesText}
                  onChange={(e) => setBoundariesText(e.target.value)}
                  className="w-full px-2.5 py-1.5 border border-slate-200 rounded-md"
                />
              </div>

              <label className="flex items-center gap-2 text-slate-800 cursor-pointer">
                <input
                  type="checkbox"
                  checked={requiresQa}
                  onChange={(e) => setRequiresQa(e.target.checked)}
                />
                <span>Requires Independent Educational QA pass before completion</span>
              </label>
            </div>
          )}
        </div>

        <div className="px-5 py-3.5 border-t border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-2">
          <span className="text-[11px] text-slate-500">
            Agent execution runtime not connected — assignments are queued for review/pickup.
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={submitting}
              onClick={() => handleCreate('prepared_draft')}
              className="px-3.5 py-1.5 text-xs font-medium text-slate-800 bg-white border border-slate-300 hover:bg-slate-50 rounded-md cursor-pointer"
            >
              Save Prepared Draft
            </button>
            <button
              type="button"
              disabled={submitting}
              onClick={() => handleCreate('delegated')}
              className="px-3.5 py-1.5 text-xs font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md cursor-pointer"
            >
              Delegate Assignment
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
