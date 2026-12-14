import React, { useState } from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';
import { AGENT_LABELS, formatTimestamp, type WeeklyBriefing } from '../types';

interface WeeklyBriefingViewProps {
  briefing: WeeklyBriefing;
  onOpenApproval: (approvalId: string) => void;
}

export const WeeklyBriefingView: React.FC<WeeklyBriefingViewProps> = ({
  briefing,
  onOpenApproval,
}) => {
  const [expanded, setExpanded] = useState<Record<string, boolean>>({
    achievements: true,
    decisions: true,
    blockers: true,
    findings: false,
    opportunities: false,
    completed: false,
    initiatives: false,
    priorities: true,
    lessons: false,
  });

  const toggle = (key: string) => setExpanded((prev) => ({ ...prev, [key]: !prev[key] }));

  const expandAll = (open: boolean) => {
    setExpanded({
      achievements: open,
      decisions: open,
      blockers: open,
      findings: open,
      opportunities: open,
      completed: open,
      initiatives: open,
      priorities: open,
      lessons: open,
    });
  };

  return (
    <div className="max-w-4xl space-y-5">
      {/* Header */}
      <div className="bg-white border border-slate-200 rounded-lg px-6 py-5 space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <div>
            <div className="text-xs text-slate-500 flex flex-wrap items-center gap-2">
              <span className="font-mono text-slate-700">{briefing.id}</span>
              <span aria-hidden="true">·</span>
              <span>Prepared by {AGENT_LABELS[briefing.prepared_by]}</span>
              <span aria-hidden="true">·</span>
              <span className="font-mono">{formatTimestamp(briefing.prepared_at)}</span>
              <span aria-hidden="true">·</span>
              <span className="font-mono text-slate-400">{briefing.drive_file_id}</span>
            </div>
            <h2 className="text-lg font-semibold text-slate-900 mt-1">
              Weekly Executive Briefing — {briefing.week_label}
            </h2>
          </div>

          <div className="flex items-center gap-3 text-xs">
            <button
              type="button"
              onClick={() => expandAll(true)}
              className="text-slate-600 hover:text-slate-900 underline underline-offset-2 cursor-pointer"
            >
              Expand all
            </button>
            <button
              type="button"
              onClick={() => expandAll(false)}
              className="text-slate-600 hover:text-slate-900 underline underline-offset-2 cursor-pointer"
            >
              Collapse details
            </button>
          </div>
        </div>

        <div className="pt-2 border-t border-slate-100">
          <div className="text-xs font-semibold text-slate-900 mb-1">Executive summary</div>
          <p className="text-sm text-slate-700 leading-relaxed">{briefing.executive_summary}</p>
        </div>
      </div>

      {/* Collapsible sections */}
      <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-200">
        <BriefingSection
          title="Owner decisions required"
          count={briefing.owner_decisions_required.length}
          isOpen={expanded.decisions}
          onToggle={() => toggle('decisions')}
        >
          {briefing.owner_decisions_required.length === 0 ? (
            <p className="text-xs text-slate-500">No outstanding owner decisions.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {briefing.owner_decisions_required.map((d) => (
                <div key={d.approval_id} className="py-2.5 flex flex-wrap items-center justify-between gap-3 text-xs">
                  <div>
                    <span className="font-mono text-slate-500 mr-2">{d.approval_id}</span>
                    <span className="font-medium text-slate-900">{d.decision}</span>
                    <span className="text-slate-500"> · {d.time_sensitivity} · Effort: {d.effort}</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => onOpenApproval(d.approval_id)}
                    className="px-3 py-1 font-medium text-white bg-slate-900 hover:bg-slate-800 rounded cursor-pointer"
                  >
                    Review
                  </button>
                </div>
              ))}
            </div>
          )}
        </BriefingSection>

        <BriefingSection
          title="Business achievements"
          count={briefing.business_achievements.length}
          isOpen={expanded.achievements}
          onToggle={() => toggle('achievements')}
        >
          <ul className="list-disc pl-4 space-y-1.5 text-xs text-slate-700 leading-relaxed">
            {briefing.business_achievements.map((item, i) => (
              <li key={i}>{item}</li>
            ))}
          </ul>
        </BriefingSection>

        <BriefingSection
          title="Outstanding blockers"
          count={briefing.outstanding_blockers.length}
          isOpen={expanded.blockers}
          onToggle={() => toggle('blockers')}
        >
          <div className="space-y-2 text-xs">
            {briefing.outstanding_blockers.map((b) => (
              <div key={b.record_id} className="flex items-baseline gap-2">
                <span className="font-mono text-red-700 shrink-0">{b.record_id}</span>
                <span className="text-slate-700">{b.summary}</span>
              </div>
            ))}
          </div>
        </BriefingSection>

        <BriefingSection
          title="Recommended priorities for next week"
          count={briefing.next_week_priorities.length}
          isOpen={expanded.priorities}
          onToggle={() => toggle('priorities')}
        >
          <ol className="list-decimal pl-4 space-y-1.5 text-xs text-slate-700 leading-relaxed">
            {briefing.next_week_priorities.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ol>
        </BriefingSection>

        <BriefingSection
          title="Important research findings"
          count={briefing.research_findings.length}
          isOpen={expanded.findings}
          onToggle={() => toggle('findings')}
        >
          <div className="space-y-3 text-xs">
            {briefing.research_findings.map((f, i) => (
              <div key={i}>
                <div className="font-medium text-slate-900">
                  {f.title} <span className="font-mono text-slate-400 font-normal ml-1">{f.evidence_ref}</span>
                </div>
                <p className="text-slate-600 mt-0.5 leading-relaxed">{f.finding}</p>
              </div>
            ))}
          </div>
        </BriefingSection>

        <BriefingSection
          title="Commercial opportunities identified"
          count={briefing.commercial_opportunities.length}
          isOpen={expanded.opportunities}
          onToggle={() => toggle('opportunities')}
        >
          <div className="space-y-2.5 text-xs">
            {briefing.commercial_opportunities.map((o, i) => (
              <div key={i} className="flex flex-wrap items-baseline justify-between gap-2">
                <div>
                  <span className="font-medium text-slate-900">{o.title}</span> —{' '}
                  <span className="text-slate-600">{o.impact}</span>
                </div>
                <span className="text-slate-500">{o.stage}</span>
              </div>
            ))}
          </div>
        </BriefingSection>

        <BriefingSection
          title="Tasks completed"
          count={briefing.tasks_completed.length}
          isOpen={expanded.completed}
          onToggle={() => toggle('completed')}
        >
          <div className="space-y-2 text-xs">
            {briefing.tasks_completed.map((t) => (
              <div key={t.task_id}>
                <span className="font-mono text-slate-500 mr-1.5">{t.task_id}</span>
                <span className="font-medium text-slate-900">{t.title}</span>
                <span className="text-slate-500"> ({AGENT_LABELS[t.agent]})</span> —{' '}
                <span className="text-slate-700">{t.outcome}</span>
              </div>
            ))}
          </div>
        </BriefingSection>

        <BriefingSection
          title="Initiatives progressing"
          count={briefing.initiatives_progressing.length}
          isOpen={expanded.initiatives}
          onToggle={() => toggle('initiatives')}
        >
          <div className="space-y-2 text-xs">
            {briefing.initiatives_progressing.map((init) => (
              <div key={init.initiative_id} className="flex flex-wrap items-baseline justify-between gap-2">
                <div>
                  <span className="font-mono text-slate-500 mr-1.5">{init.initiative_id}</span>
                  <span className="font-medium text-slate-900">{init.title}</span>
                </div>
                <span className="text-slate-600">
                  {init.stage} · {init.progress}
                </span>
              </div>
            ))}
          </div>
        </BriefingSection>

        <BriefingSection
          title="Lessons learned"
          count={briefing.lessons_learned.length}
          isOpen={expanded.lessons}
          onToggle={() => toggle('lessons')}
        >
          <ul className="list-disc pl-4 space-y-1.5 text-xs text-slate-700 leading-relaxed">
            {briefing.lessons_learned.map((l, i) => (
              <li key={i}>{l}</li>
            ))}
          </ul>
        </BriefingSection>
      </div>
    </div>
  );
};

const BriefingSection: React.FC<{
  title: string;
  count: number;
  isOpen: boolean;
  onToggle: () => void;
  children: React.ReactNode;
}> = ({ title, count, isOpen, onToggle, children }) => (
  <div>
    <button
      type="button"
      onClick={onToggle}
      className="w-full px-6 py-3.5 flex items-center justify-between text-left hover:bg-slate-50 transition-colors cursor-pointer"
    >
      <span className="flex items-center gap-2 text-sm font-semibold text-slate-900">
        {isOpen ? (
          <ChevronDown className="w-4 h-4 text-slate-400" />
        ) : (
          <ChevronRight className="w-4 h-4 text-slate-400" />
        )}
        {title}
      </span>
      <span className="text-xs font-mono tabular-nums text-slate-400">{count}</span>
    </button>
    {isOpen && <div className="px-6 pb-4 pt-1">{children}</div>}
  </div>
);
