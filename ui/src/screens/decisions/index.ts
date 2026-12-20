import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { EmptyState, FilterChips, KpiTile, Tabs } from '../../components/ui/primitives';
import type { OsState, UiState } from '../../types/domain';

function renderDecisionLog(data: OsState, ui: UiState): SafeHtml {
  const q = ui.decisionLogSearch.trim().toLowerCase();
  const rows = data.decisionLog.filter((d) => {
    const matchStatus = ui.decisionLogFilter === 'ALL' || d.status === ui.decisionLogFilter;
    const matchQ =
      !q ||
      d.title.toLowerCase().includes(q) ||
      d.id.toLowerCase().includes(q) ||
      d.gate.toLowerCase().includes(q) ||
      d.rationale.toLowerCase().includes(q);
    return matchStatus && matchQ;
  });

  const total = data.decisionLog.length;
  const approvedOrDeployed = data.decisionLog.filter(
    (d) => d.status === 'Approved' || d.status === 'Deployed',
  ).length;
  const pending = data.decisionLog.filter((d) => d.status === 'Pending').length;
  const deployed = data.decisionLog.filter((d) => d.status === 'Deployed').length;

  return html`
    <div class="space-y-6">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="text-xs text-ink-2">Drive Layer 05 • Executed &amp; Approved Decisions Audit Trail</div>
        <div class="flex items-center gap-2 shrink-0">
          <button type="button" data-action="export-decision-csv" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-outline">Export CSV</button>
          <button type="button" data-action="open-log-decision-modal" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-primary">+ Log Decision</button>
        </div>
      </div>

      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        ${KpiTile({ label: 'Total Logged Decisions', value: String(total) })}
        ${KpiTile({ label: 'Approved / Active', value: html`<span class="text-sage">${approvedOrDeployed}</span>` })}
        ${KpiTile({ label: 'Deployed & Measured', value: html`<span class="text-terra">${deployed}</span>` })}
        ${KpiTile({ label: 'Pending Owner Gate', value: html`<span class="text-amber-ink">${pending}</span>` })}
      </div>

      <div class="card p-5 space-y-4">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-3">
          ${FilterChips(['ALL', 'Deployed', 'Approved', 'Pending', 'Deferred', 'Rejected'], ui.decisionLogFilter, 'filter-dlog')}
          <input type="text" data-input="dlog-search" value="${ui.decisionLogSearch}" placeholder="Search ID, decision, gate, or rationale..." class="px-3 py-1.5 rounded-lg border border-stone text-xs w-full md:w-72 focus:outline-none focus:border-terra" />
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead>
              <tr class="border-b border-stone text-ink-2 text-[11px] uppercase tracking-wider">
                <th class="py-3 pr-3 whitespace-nowrap">ID &amp; Date</th>
                <th class="py-3 px-3">Decision &amp; Scope</th>
                <th class="py-3 px-3 whitespace-nowrap">Gate &amp; Owner</th>
                <th class="py-3 px-3 whitespace-nowrap">Status</th>
                <th class="py-3 px-3">Owner Rationale</th>
                <th class="py-3 px-3 whitespace-nowrap">Outcome / Lift</th>
                <th class="py-3 pl-3 text-right">Details</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-subtle">
              ${rows.length > 0
                ? rows.map(
                    (d) => html`
                      <tr class="hover:bg-cream align-top">
                        <td class="py-3.5 pr-3 whitespace-nowrap">
                          <div class="font-bold text-ink">${d.id}</div>
                          <div class="text-[11px] text-ink-2">${d.date}</div>
                        </td>
                        <td class="py-3.5 px-3 font-semibold text-ink min-w-[220px]">${d.title}</td>
                        <td class="py-3.5 px-3 whitespace-nowrap">
                          ${SmallPill(d.gate, 'terra')}
                          <div class="text-[11px] text-ink-2 mt-1">${d.owner}</div>
                        </td>
                        <td class="py-3.5 px-3 whitespace-nowrap">
                          <button type="button" data-action="cycle-dlog-status" data-id="${d.id}" title="Click to cycle status" class="cursor-pointer">${SmallPill(d.status)}</button>
                        </td>
                        <td class="py-3.5 px-3 text-ink-2 min-w-[220px] leading-relaxed">${d.rationale}</td>
                        <td class="py-3.5 px-3 font-semibold text-sage whitespace-nowrap">${d.outcome}</td>
                        <td class="py-3.5 pl-3 text-right whitespace-nowrap">
                          <button type="button" data-action="view-dlog" data-id="${d.id}" class="px-2.5 py-1 rounded-lg text-[11px] font-medium btn-outline">View</button>
                        </td>
                      </tr>
                    `,
                  )
                : html`<tr><td colspan="7" class="py-8 text-center text-ink-2">No matching decisions found.</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

export function renderDecisions(data: OsState, ui: UiState): SafeHtml {
  const gates = ['ALL', 'Publishing', 'Commercial', 'Tech', 'Risk'];
  const filtered =
    ui.decisionFilter === 'ALL'
      ? data.decisions
      : data.decisions.filter((d) => d.gate === ui.decisionFilter);
  const selected =
    data.decisions.find((d) => d.id === ui.selectedDecisionId) ?? filtered[0] ?? data.decisions[0];
  const pendingCount = data.decisions.filter((d) => d.status === 'Pending').length;

  return html`
    <div class="space-y-6">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <div class="text-xs text-ink-2">Governance • Level 3 HITL Gates &amp; Audit Trail</div>
          <h1 class="font-editorial text-2xl sm:text-3xl font-bold mt-0.5">Decisions</h1>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          ${Tabs(
            [
              { id: 'pending', label: `1. Pending Approvals (${pendingCount})` },
              { id: 'log', label: `2. Decision Log (${data.decisionLog.length})` },
            ],
            ui.decisionsSubTab,
            'set-dec-subtab',
            'dark',
          )}
          ${Pill('No Silence-as-Approval', 'terra')}
        </div>
      </div>

      ${ui.decisionsSubTab === 'log'
        ? renderDecisionLog(data, ui)
        : !selected
          ? EmptyState('No pending gates in this queue.')
          : html`
              <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
                <div class="lg:col-span-4 space-y-3">
                  ${FilterChips(gates, ui.decisionFilter, 'filter-decision', 'terra')}
                  <div class="space-y-2.5">
                    ${filtered.map(
                      (d) => html`
                        <button type="button" data-action="select-decision" data-id="${d.id}" class="w-full text-left p-4 rounded-xl border transition ${selected.id === d.id ? 'bg-surface border-terra ring-1 ring-terra' : 'bg-surface border-stone hover:bg-cream'}">
                          <div class="flex items-center justify-between gap-2 mb-1">
                            <span class="text-[11px] font-semibold text-ink-2">${d.id} • ${d.gate} Gate</span>
                            ${SmallPill(d.status === 'Pending' ? d.severity : d.status)}
                          </div>
                          <div class="font-semibold text-xs text-ink leading-snug">${d.title}</div>
                          <div class="text-[11px] text-ink-2 mt-1.5">Due ${d.dueDate} • ${d.workstream}</div>
                        </button>
                      `,
                    )}
                  </div>
                </div>

                <div class="lg:col-span-8 card p-6 flex flex-col justify-between gap-6">
                  <div>
                    <div class="flex flex-wrap items-start justify-between gap-3 pb-4 border-b border-stone">
                      <div>
                        <div class="flex flex-wrap items-center gap-2">
                          <span class="text-xs font-semibold text-terra-ink uppercase tracking-wide">${selected.id} • ${selected.gate} Gate</span>
                          ${selected.targetType && selected.targetId
                            ? html`
                                <button type="button" data-action="open-decision-target" data-id="${selected.targetType}|${selected.targetId}" class="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-terra-bg text-terra-ink border border-terra-border hover:opacity-90">
                                  Inspect ${selected.targetId} →
                                </button>
                              `
                            : ''}
                        </div>
                        <h2 class="font-editorial text-xl font-bold mt-1">${selected.title}</h2>
                      </div>
                      <div class="flex flex-wrap items-center gap-2">
                        <button type="button" data-action="toggle-decision-brief" class="px-2.5 py-1 rounded-lg text-[11px] font-semibold btn-outline">
                          ${ui.decisionFullBrief ? 'Fast Triage View (4 Boxes)' : 'Show Full 8-Box Brief'}
                        </button>
                        ${Pill(selected.status)}
                      </div>
                    </div>

                    <div class="mt-5 grid grid-cols-1 md:grid-cols-2 gap-3.5 text-xs">
                      <div class="p-3.5 rounded-xl bg-cream border border-stone-2">
                        <div class="font-bold text-ink mb-1">1. Decision Required</div>
                        <p class="text-ink-muted leading-relaxed">${selected.brief.decision}</p>
                      </div>
                      <div class="p-3.5 rounded-xl bg-cream border border-stone-2">
                        <div class="font-bold text-ink mb-1">2. Verified Evidence</div>
                        <p class="text-ink-muted leading-relaxed">${selected.brief.evidence}</p>
                      </div>
                      <div class="p-3.5 rounded-xl bg-cream border border-stone-2">
                        <div class="font-bold text-ink mb-1">3. Chief of Staff Recommendation</div>
                        <p class="text-ink-muted leading-relaxed">${selected.brief.recommendation}</p>
                      </div>
                      <div class="p-3.5 rounded-xl bg-cream border border-stone-2">
                        <div class="font-bold text-ink mb-1">4. Expected Benefit &amp; Cost</div>
                        <p class="text-sage font-semibold">${selected.brief.benefit}</p>
                        <p class="text-ink-2 mt-1">${selected.brief.costEffort}</p>
                      </div>
                      ${ui.decisionFullBrief
                        ? html`
                            <div class="p-3.5 rounded-xl bg-cream border border-stone-2">
                              <div class="font-bold text-ink mb-1">5. Alternatives Evaluated</div>
                              <p class="text-ink-muted leading-relaxed">${selected.brief.options}</p>
                            </div>
                            <div class="p-3.5 rounded-xl bg-cream border border-stone-2">
                              <div class="font-bold text-ink mb-1">6. Key Risks &amp; Guardrails</div>
                              <p class="text-ink-muted leading-relaxed">${selected.brief.risks}</p>
                            </div>
                            <div class="p-3.5 rounded-xl bg-cream border border-stone-2 md:col-span-2">
                              <div class="font-bold text-ink mb-1">7. Consequences of Delaying</div>
                              <p class="text-crimson-ink leading-relaxed">${selected.brief.delayCost}</p>
                            </div>
                          `
                        : ''}
                    </div>

                    <div class="mt-4 p-3.5 rounded-xl pill-green flex flex-wrap items-center gap-x-5 gap-y-2 text-xs font-medium">
                      ${selected.compliance.map((c) => html`<span>✓ ${c}</span>`)}
                    </div>
                  </div>

                  <div class="pt-4 border-t border-stone flex flex-wrap items-center justify-between gap-3">
                    <span class="text-[11px] text-ink-2">Shortcuts: <kbd class="px-1.5 py-0.5 rounded bg-cream border border-stone font-mono">A</kbd> Approve • <kbd class="px-1.5 py-0.5 rounded bg-cream border border-stone font-mono">R</kbd> Revise • <kbd class="px-1.5 py-0.5 rounded bg-cream border border-stone font-mono">D</kbd> Defer • <kbd class="px-1.5 py-0.5 rounded bg-cream border border-stone font-mono">J/K</kbd> Next/Prev</span>
                    <div class="flex flex-wrap gap-2">
                      <button type="button" data-action="decide-gate" data-id="${selected.id}" data-value="Rejected" class="px-3.5 py-2 rounded-lg text-xs font-medium btn-outline text-crimson-ink">Reject</button>
                      <button type="button" data-action="decide-gate" data-id="${selected.id}" data-value="Deferred" class="px-3.5 py-2 rounded-lg text-xs font-medium btn-outline">Defer</button>
                      <button type="button" data-action="decide-gate" data-id="${selected.id}" data-value="Revision Requested" class="px-3.5 py-2 rounded-lg text-xs font-medium btn-outline">Request Revision</button>
                      <button type="button" data-action="decide-gate" data-id="${selected.id}" data-value="Approved" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Approve &amp; Unlock</button>
                    </div>
                  </div>
                </div>
              </div>
            `}
    </div>
  `;
}
