import React, { useCallback, useEffect, useState } from 'react';
import { Menu, Settings, X } from 'lucide-react';
import { api } from './api/client';
import { AgentsView } from './components/AgentsView';
import { InitiativesView } from './components/InitiativesView';
import { InstructionModal } from './components/InstructionModal';
import { OverviewView } from './components/OverviewView';
import { ReviewApprovalsView } from './components/ReviewApprovalsView';
import { SettingsModal } from './components/SettingsModal';
import { TasksView } from './components/TasksView';
import { WeeklyBriefingView } from './components/WeeklyBriefingView';
import {
  statusColorClass,
  type AgentId,
  type AgentProfileView,
  type ApprovalRecord,
  type CommandMode,
  type DeliverableArtifact,
  type InitiativeRecord,
  type InstructionPlanProposal,
  type NavSection,
  type OverviewResponse,
  type QualityReviewRecord,
  type SystemStatus,
  type TaskDisplayStatus,
  type TaskRecord,
  type WeeklyBriefing,
} from './types';

const NAV_ITEMS: Array<{ id: NavSection; label: string }> = [
  { id: 'overview', label: 'Overview' },
  { id: 'tasks', label: 'Tasks' },
  { id: 'initiatives', label: 'Initiatives' },
  { id: 'agents', label: 'Agents' },
  { id: 'reviews', label: 'Review & Approvals' },
  { id: 'briefing', label: 'Weekly Briefing' },
];

const SECTION_TITLES: Record<NavSection, string> = {
  overview: 'Overview',
  tasks: 'Tasks',
  initiatives: 'Initiatives',
  agents: 'Agents',
  reviews: 'Review & Approvals',
  briefing: 'Weekly Briefing',
};

export function App() {
  const [section, setSection] = useState<NavSection>('overview');
  const [actor, setActor] = useState<AgentId>('owner');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [tasks, setTasks] = useState<TaskRecord[]>([]);
  const [initiatives, setInitiatives] = useState<InitiativeRecord[]>([]);
  const [agents, setAgents] = useState<AgentProfileView[]>([]);
  const [ownerApprovals, setOwnerApprovals] = useState<ApprovalRecord[]>([]);
  const [cosReviewQueue, setCosReviewQueue] = useState<TaskRecord[]>([]);
  const [qualityReviews, setQualityReviews] = useState<QualityReviewRecord[]>([]);
  const [briefing, setBriefing] = useState<WeeklyBriefing | null>(null);

  const [loading, setLoading] = useState(true);
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [bannerNotice, setBannerNotice] = useState<string | null>(null);

  // Cross-view contextual navigation state
  const [taskFilter, setTaskFilter] = useState<{ status?: TaskDisplayStatus | 'active'; agent?: AgentId } | undefined>();
  const [selectedInitiativeId, setSelectedInitiativeId] = useState<string | null>(null);
  const [selectedAgentId, setSelectedAgentId] = useState<AgentId | null>(null);
  const [highlightedApprovalId, setHighlightedApprovalId] = useState<string | null>(null);
  const [reviewInitialTab, setReviewInitialTab] = useState<'owner' | 'cos'>('owner');

  const [showInstructionModal, setShowInstructionModal] = useState(false);
  const [showSettingsModal, setShowSettingsModal] = useState(false);

  const refreshAll = useCallback(async () => {
    try {
      const sysStatus = await api.getStatus(actor);
      setStatus(sysStatus);

      const [ov, tk, ini, ag, rev, br] = await Promise.all([
        api.getOverview(actor),
        api.getTasks(actor),
        api.getInitiatives(actor),
        api.getAgents(actor),
        api.getReviews(actor),
        api.getBriefing(actor),
      ]);

      setOverview(ov);
      setTasks(tk.tasks);
      setInitiatives(ini.initiatives);
      setAgents(ag.agents);
      setOwnerApprovals(rev.owner_approvals);
      setCosReviewQueue(rev.cos_review_queue);
      setQualityReviews(rev.quality_reviews);
      setBriefing(br.briefing);
      setBannerError(null);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Unable to reach authoritative Drive data.');
    } finally {
      setLoading(false);
    }
  }, [actor]);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const notifySuccess = (msg: string) => {
    setBannerError(null);
    setBannerNotice(msg);
    window.setTimeout(() => {
      setBannerNotice((prev) => (prev === msg ? null : prev));
    }, 5000);
  };

  const withAction = async (fn: () => Promise<void>, successMessage: string) => {
    setBannerError(null);
    try {
      await fn();
      await refreshAll();
      notifySuccess(successMessage);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Operation could not be completed.');
    }
  };

  const pendingReviewBadgeCount =
    ownerApprovals.filter((a) => a.owner_decision_state === 'pending').length + cosReviewQueue.length;

  const navigate = (next: NavSection) => {
    setSection(next);
    setMobileMenuOpen(false);
  };

  return (
    <div className="min-h-screen flex bg-[#FAFAFA] text-[#0F172A]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col w-[236px] shrink-0 bg-white border-r border-slate-200 sticky top-0 h-screen">
        <div className="h-14 px-5 flex items-center border-b border-slate-200">
          <button
            type="button"
            onClick={() => navigate('overview')}
            className="text-sm font-bold tracking-tight text-slate-900 whitespace-nowrap shrink-0 cursor-pointer"
          >
            Phonics Planet
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-0.5" aria-label="Primary navigation">
          {NAV_ITEMS.map((item) => {
            const active = section === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => navigate(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 text-[13px] rounded-md transition-colors whitespace-nowrap cursor-pointer ${
                  active
                    ? 'bg-slate-100 text-slate-900 font-semibold'
                    : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900 font-medium'
                }`}
              >
                <span>{item.label}</span>
                {item.id === 'reviews' && pendingReviewBadgeCount > 0 && (
                  <span className="font-mono tabular-nums text-[11px] text-amber-700">
                    {pendingReviewBadgeCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Secondary settings & integration status footer */}
        <div className="px-3 py-3 border-t border-slate-200 space-y-2 text-xs">
          {status && (
            <button
              type="button"
              onClick={() => setShowSettingsModal(true)}
              className="w-full text-left px-3 py-2 rounded-md hover:bg-slate-50 transition-colors cursor-pointer space-y-0.5"
            >
              <div className="flex items-center justify-between text-[11px]">
                <span className="font-medium text-slate-700">
                  {status.mode === 'demonstration' ? 'Demo mode' : 'Production mode'}
                </span>
                <span className={`font-medium ${statusColorClass(status.drive_sync_status)}`}>
                  {status.drive_sync_status}
                </span>
              </div>
              <div className="text-[11px] text-slate-400 truncate">
                Drive mirror · Runtime disconnected
              </div>
            </button>
          )}
          <button
            type="button"
            onClick={() => setShowSettingsModal(true)}
            className="w-full flex items-center gap-2 px-3 py-1.5 text-slate-600 hover:text-slate-900 hover:bg-slate-50 rounded-md transition-colors cursor-pointer"
          >
            <Settings className="w-3.5 h-3.5" />
            <span>Settings</span>
          </button>
        </div>
      </aside>

      {/* Mobile Navigation Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex bg-slate-900/30" onClick={() => setMobileMenuOpen(false)}>
          <div className="w-64 bg-white h-full border-r border-slate-200 flex flex-col" onClick={(e) => e.stopPropagation()}>
            <div className="h-14 px-4 flex items-center justify-between border-b border-slate-200">
              <span className="text-sm font-bold text-slate-900">Phonics Planet</span>
              <button
                type="button"
                aria-label="Close navigation"
                onClick={() => setMobileMenuOpen(false)}
                className="p-1.5 text-slate-500 hover:text-slate-900"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <nav className="flex-1 p-3 space-y-1">
              {NAV_ITEMS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => navigate(item.id)}
                  className={`w-full flex items-center justify-between px-3 py-2.5 text-sm rounded-md ${
                    section === item.id ? 'bg-slate-100 text-slate-900 font-semibold' : 'text-slate-600'
                  }`}
                >
                  <span>{item.label}</span>
                  {item.id === 'reviews' && pendingReviewBadgeCount > 0 && (
                    <span className="font-mono text-xs text-amber-700">{pendingReviewBadgeCount}</span>
                  )}
                </button>
              ))}
            </nav>
            <div className="p-3 border-t border-slate-200">
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  setShowSettingsModal(true);
                }}
                className="w-full flex items-center gap-2 px-3 py-2 text-sm text-slate-600 hover:text-slate-900"
              >
                <Settings className="w-4 h-4" />
                <span>Settings & Integrations</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Clean single-row Top Bar */}
        <header className="h-14 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              aria-label="Open menu"
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-1.5 text-slate-600 hover:text-slate-900 rounded"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div className="flex items-center gap-2 text-xs sm:text-sm truncate">
              <span className="text-slate-400 hidden sm:inline">Executive Command Centre</span>
              <span className="text-slate-300 hidden sm:inline">/</span>
              <h1 className="font-semibold text-slate-900 truncate">{SECTION_TITLES[section]}</h1>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <select
              aria-label="Acting authority perspective"
              value={actor}
              onChange={(e) => setActor(e.target.value as AgentId)}
              className="text-xs px-2.5 py-1.5 bg-white border border-slate-200 rounded-md text-slate-700 focus:outline-none focus:border-slate-900"
            >
              <option value="owner">Acting as: Owner (L3)</option>
              <option value="agent-chief-of-staff">Acting as: Chief of Staff (L2)</option>
              <option value="agent-seo-marketplace">Acting as: Specialist (L1)</option>
            </select>

            <button
              type="button"
              onClick={() => setShowInstructionModal(true)}
              className="px-3.5 py-1.5 text-xs font-medium text-white bg-slate-900 hover:bg-slate-800 rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer"
            >
              New Instruction
            </button>
          </div>
        </header>

        {/* Subtle environment & sync clarity strip */}
        {status && (
          <div className="bg-slate-50 border-b border-slate-200 px-4 sm:px-6 py-1.5 flex flex-wrap items-center justify-between gap-x-4 gap-y-1 text-[11px] text-slate-600">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
              <span className="font-medium text-slate-800">
                {status.mode === 'demonstration'
                  ? 'Synthetic Demonstration Mode'
                  : 'Production Mode (Unconnected)'}
              </span>
              <span aria-hidden="true">·</span>
              <span>
                Google Drive:{' '}
                <strong className={statusColorClass(status.drive_sync_status)}>
                  {status.drive_sync_status}
                </strong>
              </span>
              <span aria-hidden="true">·</span>
              <span>
                Agent execution:{' '}
                <span className="text-slate-700">
                  {status.agent_execution_connected ? 'Connected' : 'Not connected (manual coordination)'}
                </span>
              </span>
            </div>
            <button
              type="button"
              onClick={() => setShowSettingsModal(true)}
              className="text-slate-500 hover:text-slate-900 underline underline-offset-2 whitespace-nowrap cursor-pointer"
            >
              Integration status
            </button>
          </div>
        )}

        {/* Inline feedback / error messages */}
        {bannerError && (
          <div className="mx-4 sm:mx-6 mt-4 px-4 py-2.5 bg-red-50 border border-red-200 rounded-md flex items-center justify-between gap-3 text-xs text-red-800">
            <span>{bannerError}</span>
            <button
              type="button"
              onClick={() => setBannerError(null)}
              className="text-red-700 hover:text-red-900 font-medium shrink-0 cursor-pointer"
            >
              Dismiss
            </button>
          </div>
        )}

        {bannerNotice && (
          <div className="mx-4 sm:mx-6 mt-4 px-4 py-2.5 bg-emerald-50 border border-emerald-200 rounded-md flex items-center justify-between gap-3 text-xs text-emerald-900">
            <span>{bannerNotice}</span>
            <button
              type="button"
              onClick={() => setBannerNotice(null)}
              className="text-emerald-800 hover:text-emerald-950 font-medium shrink-0 cursor-pointer"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Viewport Content */}
        <main className="flex-1 px-4 sm:px-6 py-6 max-w-[1440px] w-full mx-auto">
          {loading ? (
            <div className="space-y-4">
              <div className="h-20 bg-white border border-slate-200 rounded-lg animate-pulse" />
              <div className="h-48 bg-white border border-slate-200 rounded-lg animate-pulse" />
              <div className="h-64 bg-white border border-slate-200 rounded-lg animate-pulse" />
            </div>
          ) : (
            <>
              {section === 'overview' && overview && (
                <OverviewView
                  overview={overview}
                  onOpenTasksFiltered={(filter) => {
                    setTaskFilter(filter);
                    setSection('tasks');
                  }}
                  onOpenApproval={(approvalId) => {
                    setHighlightedApprovalId(approvalId);
                    setReviewInitialTab('owner');
                    setSection('reviews');
                  }}
                  onOpenInitiative={(initiativeId) => {
                    setSelectedInitiativeId(initiativeId);
                    setSection('initiatives');
                  }}
                  onOpenAgentProfile={(agentId) => {
                    setSelectedAgentId(agentId);
                    setSection('agents');
                  }}
                />
              )}

              {section === 'tasks' && (
                <TasksView
                  tasks={tasks}
                  initiatives={initiatives}
                  initialFilter={taskFilter}
                  onCreateTask={(payload) =>
                    withAction(
                      async () => {
                        await api.createTask(actor, payload);
                      },
                      'Task assignment verified and saved to Google Drive mirror.'
                    )
                  }
                  onUpdateStatus={(taskId, nextStatus, note) =>
                    withAction(
                      async () => {
                        await api.updateTaskStatus(actor, taskId, nextStatus, note);
                      },
                      `${taskId} status updated to ${nextStatus} and verified.`
                    )
                  }
                  onSubmitDeliverable={(taskId, payload: {
                    title: string;
                    type: DeliverableArtifact['type'];
                    summary: string;
                    supporting_evidence: string[];
                    limitations: string[];
                    commercial_implications?: string;
                  }) =>
                    withAction(
                      async () => {
                        await api.submitDeliverable(actor, taskId, payload);
                      },
                      `Deliverable recorded for ${taskId} and routed to Chief of Staff Review Queue.`
                    )
                  }
                  onCommissionQa={(taskId) =>
                    withAction(
                      async () => {
                        await api.commissionQa(actor, taskId);
                      },
                      `Independent Educational QA commissioned for ${taskId}.`
                    )
                  }
                  onOpenReviewQueue={() => {
                    setReviewInitialTab('cos');
                    setSection('reviews');
                  }}
                />
              )}

              {section === 'initiatives' && (
                <InitiativesView
                  initiatives={initiatives}
                  initialSelectedId={selectedInitiativeId}
                  onCreateInitiative={(payload) =>
                    withAction(
                      async () => {
                        await api.createInitiative(actor, payload);
                      },
                      'Initiative created and verified.'
                    )
                  }
                  onOpenTasksForInitiative={() => {
                    setTaskFilter(undefined);
                    setSection('tasks');
                  }}
                  onOpenApproval={(approvalId) => {
                    setHighlightedApprovalId(approvalId);
                    setReviewInitialTab('owner');
                    setSection('reviews');
                  }}
                />
              )}

              {section === 'agents' && (
                <AgentsView
                  agents={agents}
                  initialAgentId={selectedAgentId}
                  onOpenAgentTasks={(agentId) => {
                    setTaskFilter({ agent: agentId });
                    setSection('tasks');
                  }}
                />
              )}

              {section === 'reviews' && (
                <ReviewApprovalsView
                  actor={actor}
                  ownerApprovals={ownerApprovals}
                  cosReviewQueue={cosReviewQueue}
                  qualityReviews={qualityReviews}
                  initialTab={reviewInitialTab}
                  highlightedApprovalId={highlightedApprovalId}
                  onDecideApproval={(approvalId, payload) =>
                    withAction(
                      async () => {
                        await api.decideApproval(actor, approvalId, payload);
                      },
                      `Owner decision recorded for ${approvalId} and verified.`
                    )
                  }
                  onReviewTask={(taskId, payload) =>
                    withAction(
                      async () => {
                        await api.reviewTask(actor, taskId, payload);
                      },
                      `Chief of Staff review recorded for ${taskId}.`
                    )
                  }
                  onCommissionQa={(taskId) =>
                    withAction(
                      async () => {
                        await api.commissionQa(actor, taskId);
                      },
                      `Independent Educational QA commissioned for ${taskId}.`
                    )
                  }
                  onRecordQaVerdict={(qaId, payload) =>
                    withAction(
                      async () => {
                        await api.recordQaVerdict(actor, qaId, payload);
                      },
                      `Independent Educational QA verdict recorded for ${qaId}.`
                    )
                  }
                />
              )}

              {section === 'briefing' && briefing && (
                <WeeklyBriefingView
                  briefing={briefing}
                  onOpenApproval={(approvalId) => {
                    setHighlightedApprovalId(approvalId);
                    setReviewInitialTab('owner');
                    setSection('reviews');
                  }}
                />
              )}
            </>
          )}
        </main>
      </div>

      {/* Modals */}
      {showInstructionModal && (
        <InstructionModal
          aiConfigured={Boolean(status?.ai_planner_configured)}
          onClose={() => setShowInstructionModal(false)}
          onGeneratePlan={async (instruction, mode) => {
            const res = await api.planInstruction(actor, instruction, mode);
            return res.plan;
          }}
          onCommitPlan={async (plan: InstructionPlanProposal, delegateImmediately: boolean) => {
            await withAction(
              async () => {
                await api.commitInstructionPlan(actor, plan, delegateImmediately);
              },
              delegateImmediately
                ? 'Initiative and assignments created and queued for agents.'
                : 'Initiative and prepared draft assignments saved.'
            );
            setSection('tasks');
          }}
        />
      )}

      {showSettingsModal && status && (
        <SettingsModal
          actor={actor}
          status={status}
          onClose={() => setShowSettingsModal(false)}
          onChangeMode={(mode: CommandMode) =>
            withAction(
              async () => {
                await api.setMode(actor, mode);
              },
              `Switched operating mode to ${mode}.`
            )
          }
          onSimulateDrive={(state) =>
            withAction(
              async () => {
                await api.setDriveSimulation(actor, state);
              },
              `Drive safeguard state set to ${state.replace(/_/g, ' ')}.`
            )
          }
          onResetDemo={() =>
            withAction(
              async () => {
                await api.resetDemo(actor);
              },
              'Synthetic demonstration records reset to initial state.'
            )
          }
        />
      )}
    </div>
  );
}

export default App;
