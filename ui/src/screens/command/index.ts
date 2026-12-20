import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { EmptyState, FilterChips, KpiTile, ProgressBar, Tabs } from '../../components/ui/primitives';
import { renderFinancials } from '../financials';
import type { OsState, StrategyPillar, UiState } from '../../types/domain';

const TOUCHPOINT_NOTES: Record<UiState['touchpoint'], string> = {
  'Daily Digest': '2–3 min optional pulse: review urgent escalations; $0 unauthorized spend.',
  'Midweek Approval': '10–15 min focus: clear pending publishing, pricing, and technical gates.',
  'Weekly Review': '20–30 min executive review: check stale engines and Queue 1 WIP cap (2/2).',
  Monthly: '30–60 min strategic review: baseline revenue progress and capital cap.',
};

const TOUCHPOINTS: readonly UiState['touchpoint'][] = [
  'Daily Digest',
  'Midweek Approval',
  'Weekly Review',
  'Monthly',
];

const SCREEN_LABELS: Record<string, string> = {
  catalog: 'Product Catalog & Triage',
  pipeline: 'Product Pipeline & Studio',
  financials: 'Financials & Unit Economics',
  storefront: 'Storefront & AEO Studio',
  decisions: 'Decisions Room',
  workforce: 'Agent Workforce',
};

function renderPillarDetail(data: OsState, pillar: StrategyPillar): SafeHtml {
  const priority = pillar.priority ?? (pillar.phase === 'Phase 1' ? 'P1 — High' : pillar.phase === 'Phase 2' ? 'P2 — Growth' : 'P3 — Horizon');
  const owner = pillar.owner ?? 'Chief of Staff';
  const rationale =
    pillar.rationale ??
    `Advances ${pillar.name} in ${pillar.phase} to reach the target: ${pillar.target}.`;
  const exitGate = pillar.exitGate ?? pillar.target;
  const milestones = pillar.milestones ?? [
    `Align active initiatives with: ${pillar.target}`,
    'Verify progress against owner-approved exit gate',
    'Log measured outcome in Decision Log',
  ];
  const linkedScreen = pillar.linkedScreen ?? 'pipeline';

  const matchingAgent = data.agents.find(
    (a) =>
      a.name.toLowerCase().includes(owner.toLowerCase()) ||
      owner.toLowerCase().includes(a.name.toLowerCase()),
  );
  const relatedQueues = data.queues.filter(
    (q) =>
      q.agent.toLowerCase().includes(owner.toLowerCase()) ||
      owner.toLowerCase().includes(q.agent.toLowerCase()),
  );
  const relatedGates = data.decisions.filter(
    (d) =>
      d.status === 'Pending' &&
      (d.workstream.toLowerCase().includes(owner.toLowerCase()) ||
        owner.toLowerCase().includes(d.workstream.toLowerCase())),
  );

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <button type="button" data-action="back-command" class="text-xs font-semibold text-terra hover:underline mb-1">← Back to CEO Command Center</button>
          <div class="flex flex-wrap items-center gap-2.5">
            <h1 class="font-editorial text-2xl sm:text-3xl font-bold">${pillar.name}</h1>
            ${Pill(priority, priority.startsWith('P1') ? 'red' : priority.startsWith('P2') ? 'amber' : 'stone')}
            ${Pill(pillar.phase, 'terra')}
            ${Pill(pillar.status)}
          </div>
          <p class="text-xs text-ink-2 mt-1">Owner: <b>${owner}</b> • Target: <b>${pillar.target}</b></p>
        </div>
        <div class="flex flex-wrap items-center gap-1 bg-surface p-1 rounded-xl border border-stone shrink-0">
          ${data.strategyPillars.map(
            (sp) => html`
              <button type="button" data-action="open-pillar" data-id="${sp.id}" class="px-2.5 py-1.5 rounded-lg text-xs font-semibold transition ${sp.id === pillar.id ? 'bg-ink text-white' : 'text-ink-2 hover:bg-paper'}">${sp.id}</button>
            `,
          )}
        </div>
      </div>

      <div class="card p-5 space-y-3 border-t-4 border-t-terra">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div class="text-[10px] font-bold uppercase tracking-wider text-ink-2">Priority Progress</div>
            <div class="font-editorial text-2xl font-bold text-ink mt-0.5">${pillar.pct}% <span class="text-xs font-sans font-normal text-ink-2">complete • ${pillar.status}</span></div>
          </div>
          <div class="flex items-center gap-2">
            <button type="button" data-action="adjust-pillar" data-id="${pillar.id}" data-value="-10" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-outline">−10%</button>
            <button type="button" data-action="adjust-pillar" data-id="${pillar.id}" data-value="10" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-primary">+10%</button>
          </div>
        </div>
        ${ProgressBar(pillar.pct, 'bg-sage', 'h-2.5')}
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div class="xl:col-span-7 space-y-5">
          <div class="card p-5 space-y-3">
            <h2 class="font-editorial text-lg font-bold">Why This Priority Matters</h2>
            <p class="text-xs text-ink-muted leading-relaxed">${rationale}</p>
            <div class="p-3.5 rounded-xl bg-sage-bg/50 border border-sage-border text-xs">
              <div class="text-[10px] font-bold uppercase tracking-wider text-sage mb-1">Phase Exit Gate</div>
              <div class="font-semibold text-ink">${exitGate}</div>
            </div>
          </div>

          <div class="card p-5 space-y-3">
            <div class="flex items-center justify-between">
              <h2 class="font-editorial text-lg font-bold">Key Milestones</h2>
              ${SmallPill(`${milestones.length} Steps`, 'stone')}
            </div>
            <div class="space-y-2 text-xs">
              ${milestones.map(
                (m, idx) => html`
                  <div class="p-3 rounded-xl border border-stone bg-cream flex items-start gap-2.5">
                    <span class="px-1.5 py-0.5 rounded bg-ink text-white font-mono text-[10px] shrink-0">${idx + 1}</span>
                    <span class="font-medium text-ink">${m}</span>
                  </div>
                `,
              )}
            </div>
          </div>
        </div>

        <div class="xl:col-span-5 space-y-5">
          <div class="card p-5 space-y-3 text-xs">
            <h2 class="font-editorial text-lg font-bold">Related Work &amp; Controls</h2>
            <div class="flex flex-col gap-2">
              <button type="button" data-action="goto-screen" data-value="${linkedScreen}" class="w-full py-2.5 rounded-lg font-semibold btn-primary">Open ${SCREEN_LABELS[linkedScreen] ?? linkedScreen} →</button>
              ${matchingAgent
                ? html`<button type="button" data-action="open-agent-link" data-id="${matchingAgent.id}" class="w-full py-2 rounded-lg font-semibold btn-outline">Open ${matchingAgent.name} Playbook →</button>`
                : ''}
            </div>
          </div>

          <div class="card p-5 space-y-3 text-xs">
            <div class="flex items-center justify-between">
              <h3 class="font-editorial text-base font-bold">Related Queue Items</h3>
              ${SmallPill(String(relatedQueues.length), 'stone')}
            </div>
            ${relatedQueues.length > 0
              ? html`<div class="space-y-2">
                  ${relatedQueues.map(
                    (q) => html`
                      <div class="p-3 rounded-xl border border-stone bg-cream flex items-center justify-between gap-2">
                        <div>
                          <div class="font-semibold text-ink">${q.title}</div>
                          <div class="text-[11px] text-ink-2">${q.id} • Queue ${q.queue} • ${q.stage}</div>
                        </div>
                        ${SmallPill(`${q.progress}%`, 'green')}
                      </div>
                    `,
                  )}
                </div>`
              : EmptyState('No active queue items linked to this owner.')}
          </div>

          <div class="card p-5 space-y-3 text-xs">
            <div class="flex items-center justify-between">
              <h3 class="font-editorial text-base font-bold">Pending HITL Gates</h3>
              ${SmallPill(String(relatedGates.length), relatedGates.length > 0 ? 'red' : 'green')}
            </div>
            ${relatedGates.length > 0
              ? html`<div class="space-y-2">
                  ${relatedGates.map(
                    (g) => html`
                      <button type="button" data-action="jump-decision" data-id="${g.id}" class="w-full text-left p-3 rounded-xl border border-stone bg-cream hover:border-terra transition flex items-center justify-between gap-2">
                        <span class="font-semibold text-ink truncate">${g.id} • ${g.title}</span>
                        ${SmallPill(g.severity)}
                      </button>
                    `,
                  )}
                </div>`
              : EmptyState('No pending owner gates blocking this priority.')}
          </div>
        </div>
      </div>
    </div>
  `;
}

export function renderCommandCenter(data: OsState, ui: UiState): SafeHtml {
  if (ui.selectedPillarId) {
    const pillar = data.strategyPillars.find((sp) => sp.id === ui.selectedPillarId);
    if (pillar) return renderPillarDetail(data, pillar);
  }

  if (ui.commandSubTab === 'financials') {
    return html`
      <div class="space-y-6">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div class="flex flex-wrap items-center gap-2.5">
            <h1 class="font-editorial text-2xl sm:text-3xl font-bold">CEO Command Center</h1>
            ${Pill('Phase 1: Lean Core', 'green')}
          </div>
          ${Tabs(
            [
              { id: 'overview', label: 'Executive Overview' },
              { id: 'financials', label: 'Financials & Sprints' },
            ],
            ui.commandSubTab,
            'set-command-tab',
            'dark',
          )}
        </div>
        ${renderFinancials(data, ui)}
      </div>
    `;
  }

  const pending = data.decisions.filter((d) => d.status === 'Pending');
  const criticalCount = pending.filter((d) => d.severity === 'Critical').length;
  const activeProjects = data.queues.filter((q) => q.queue === 1).length;
  const filteredEngines =
    ui.engineFilter === 'ALL'
      ? data.engines
      : data.engines.filter((e) => e.health.toUpperCase() === ui.engineFilter);
  const revPct =
    data.monthlyRevenueTarget > 0
      ? Math.round((data.monthlyRevenue / data.monthlyRevenueTarget) * 100)
      : 0;
  const totalViews = data.catalogProducts.reduce((s, p) => s + p.views, 0);
  const totalOrders = data.catalogProducts.reduce((s, p) => s + p.orders, 0);
  const blendedOpv = totalViews > 0 ? (totalOrders / totalViews) * 100 : 0;
  const totalNetRev = data.catalogProducts.reduce((s, p) => s + p.netRev, 0);
  const avgFeeDrag =
    data.catalogProducts.length > 0
      ? data.catalogProducts.reduce((s, p) => s + p.feeDrag, 0) / data.catalogProducts.length
      : 0;
  const leakCount = data.catalogProducts.filter(
    (p) => p.views > 0 && (p.orders / p.views) * 100 < 2.0,
  ).length;
  const deployedSkus = data.catalogProducts.filter((p) => p.workflowStatus === 'Deployed');
  const postViewsSum = deployedSkus.reduce((s, p) => s + p.postViews, 0);
  const postOrdersSum = deployedSkus.reduce((s, p) => s + p.postOrders, 0);
  const postOpv = postViewsSum > 0 ? (postOrdersSum / postViewsSum) * 100 : null;

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <div class="flex flex-wrap items-center gap-2.5">
            <h1 class="font-editorial text-2xl sm:text-3xl font-bold">CEO Command Center</h1>
            ${Pill('Phase 1: Lean Core', 'green')}
            ${Tabs(
              [
                { id: 'overview', label: 'Executive Overview' },
                { id: 'financials', label: 'Financials & Sprints' },
              ],
              ui.commandSubTab,
              'set-command-tab',
              'dark',
            )}
          </div>
          <p class="text-sm text-ink-2 mt-1">${TOUCHPOINT_NOTES[ui.touchpoint]}</p>
        </div>
        <div class="flex flex-wrap xl:flex-nowrap items-center gap-1 bg-surface p-1 rounded-xl border border-stone shrink-0">
          ${TOUCHPOINTS.map(
            (tp) => html`
              <button type="button" data-action="set-touchpoint" data-value="${tp}" class="px-2.5 py-1.5 rounded-lg text-xs whitespace-nowrap transition ${ui.touchpoint === tp ? 'bg-terra-bg text-terra-ink font-semibold' : 'text-ink-2 font-medium hover:bg-paper'}">${tp}</button>
            `,
          )}
        </div>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        ${KpiTile({
          label: 'Pending HITL Gates',
          badge: Pill(`${criticalCount} Critical`, criticalCount > 0 ? 'red' : 'green'),
          value: html`${pending.length} <span class="text-xs font-sans font-normal text-ink-2">active in queue</span>`,
          sub: 'No Silence-as-Approval enforced',
          actionAttr: 'goto-screen',
          actionValue: 'decisions',
        })}
        ${KpiTile({
          label: 'Active Work Queue',
          badge: Pill(activeProjects >= 2 ? 'At Capacity' : 'Open Slot', activeProjects >= 2 ? 'amber' : 'green'),
          value: html`${activeProjects} / 2 <span class="text-xs font-sans font-normal text-ink-2">Max WIP Cap</span>`,
          sub: `VA Budget: $${data.vaSpendActual} / $${data.vaBudgetCap} spent`,
          actionAttr: 'goto-screen',
          actionValue: 'workforce',
        })}
      </div>

      ${(() => {
        const leakSkus = data.catalogProducts.filter((p) => p.views > 0 && (p.orders / p.views) * 100 < 2.0);
        const pendingSkus = data.catalogProducts.filter((p) => p.workflowStatus === 'Pending Approval');
        const staleEngines = data.engines.filter((e) => e.health === 'RED' || e.health === 'STALE' || e.health === 'AMBER');
        const activeSprints = data.sprints.filter((s) => s.status === 'Active');
        const vaPct = data.vaBudgetCap > 0 ? Math.round((data.vaSpendActual / data.vaBudgetCap) * 100) : 0;

        if (ui.touchpoint === 'Daily Digest') {
          return html`
            <div class="card p-5 space-y-4 border-l-4 border-l-terra">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 class="font-editorial text-lg font-bold">Daily Digest — 2–3 Min Exception Queue</h2>
                  <p class="text-xs text-ink-2">Only urgent blockers, spend triggers, and traffic leaks requiring your attention today.</p>
                </div>
                ${Pill(`${pending.filter((d) => d.severity === 'Critical').length + leakSkus.length} Action Item(s)`, criticalCount > 0 || leakSkus.length > 0 ? 'amber' : 'green')}
              </div>
              <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                <div class="p-3.5 rounded-xl bg-cream border border-stone space-y-2">
                  <div class="font-bold text-ink">Urgent HITL Gates</div>
                  ${pending.filter((d) => d.severity === 'Critical').length > 0
                    ? pending.filter((d) => d.severity === 'Critical').map((d) => html`
                        <div class="flex items-center justify-between gap-2">
                          <span class="truncate">${d.id} • ${d.title}</span>
                          <button type="button" data-action="decide-gate" data-id="${d.id}" data-value="Approved" class="px-2 py-1 rounded-md text-[10px] font-semibold btn-primary shrink-0">Approve</button>
                        </div>
                      `)
                    : html`<div class="text-sage font-medium">✓ Zero critical gates blocking today</div>`}
                </div>
                <div class="p-3.5 rounded-xl bg-cream border border-stone space-y-2">
                  <div class="font-bold text-ink">Spend &amp; Cap Health</div>
                  <div class="font-semibold ${vaPct >= 100 ? 'text-crimson-ink' : vaPct >= 80 ? 'text-amber-ink' : 'text-sage'}">
                    VA Budget: $${data.vaSpendActual} / $${data.vaBudgetCap} (${vaPct}%)
                  </div>
                  <button type="button" data-action="set-command-tab" data-value="financials" class="text-[11px] font-semibold text-terra hover:underline">Open Financials &amp; Sprints →</button>
                </div>
                <div class="p-3.5 rounded-xl bg-cream border border-stone space-y-2">
                  <div class="font-bold text-ink">Traffic Leaks (&lt;2.0% OPV)</div>
                  ${leakSkus.length > 0
                    ? leakSkus.map((p) => html`
                        <div class="flex items-center justify-between gap-2">
                          <span class="truncate">${p.id} • ${((p.orders / p.views) * 100).toFixed(2)}%</span>
                          <button type="button" data-action="open-sku" data-id="${p.id}" class="text-[10px] font-semibold text-terra hover:underline shrink-0">Fix →</button>
                        </div>
                      `)
                    : html`<div class="text-sage font-medium">✓ Zero catalog traffic leaks</div>`}
                </div>
              </div>
            </div>
          `;
        }
        if (ui.touchpoint === 'Midweek Approval') {
          return html`
            <div class="card p-5 space-y-4 border-l-4 border-l-sage">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 class="font-editorial text-lg font-bold">Midweek Approval — Inline Batch Triage (10–15 Min)</h2>
                  <p class="text-xs text-ink-2">Approve or open pending gates and SKU updates right here without bouncing across screens.</p>
                </div>
                ${Pill(`${pending.length} Gates • ${pendingSkus.length} SKUs`, 'terra')}
              </div>
              <div class="grid grid-cols-1 lg:grid-cols-2 gap-4 text-xs">
                <div class="space-y-2">
                  <div class="font-bold text-ink-2 uppercase text-[10px]">Pending Decision Gates</div>
                  ${pending.length > 0
                    ? pending.map((d) => html`
                        <div class="p-3 rounded-xl bg-cream border border-stone flex items-center justify-between gap-2">
                          <div class="min-w-0">
                            <div class="font-semibold text-ink truncate">${d.id} • ${d.title}</div>
                            <div class="text-[11px] text-ink-2">${d.gate} • Due ${d.dueDate}</div>
                          </div>
                          <div class="flex gap-1.5 shrink-0">
                            <button type="button" data-action="jump-decision" data-id="${d.id}" class="px-2 py-1 rounded-md text-[10px] font-medium btn-outline">Brief</button>
                            <button type="button" data-action="decide-gate" data-id="${d.id}" data-value="Approved" class="px-2 py-1 rounded-md text-[10px] font-semibold btn-primary">Approve</button>
                          </div>
                        </div>
                      `)
                    : html`<div class="p-3 rounded-xl bg-sage-bg/50 border border-sage-border text-sage font-medium">✓ All pending gates cleared</div>`}
                </div>
                <div class="space-y-2">
                  <div class="font-bold text-ink-2 uppercase text-[10px]">Pending SKU Optimizations</div>
                  ${pendingSkus.length > 0
                    ? pendingSkus.map((p) => html`
                        <div class="p-3 rounded-xl bg-cream border border-stone flex items-center justify-between gap-2">
                          <div class="min-w-0">
                            <div class="font-semibold text-ink truncate">${p.title}</div>
                            <div class="text-[11px] text-ink-2">${p.id} • ${p.views > 0 ? ((p.orders / p.views) * 100).toFixed(2) : '0.00'}% OPV</div>
                          </div>
                          <div class="flex gap-1.5 shrink-0">
                            <button type="button" data-action="open-sku" data-id="${p.id}" class="px-2 py-1 rounded-md text-[10px] font-medium btn-outline">Inspect</button>
                            <button type="button" data-action="approve-sku" data-id="${p.id}" class="px-2 py-1 rounded-md text-[10px] font-semibold btn-primary">Approve</button>
                          </div>
                        </div>
                      `)
                    : html`<div class="p-3 rounded-xl bg-sage-bg/50 border border-sage-border text-sage font-medium">✓ All SKU updates approved</div>`}
                </div>
              </div>
            </div>
          `;
        }
        if (ui.touchpoint === 'Weekly Review') {
          return html`
            <div class="card p-5 space-y-4 border-l-4 border-l-ink">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 class="font-editorial text-lg font-bold">Weekly Review — Stale Engines, WIP &amp; Sprint Pace (20–30 Min)</h2>
                  <p class="text-xs text-ink-2">Focus on slipping engines (&gt;7d stale), Queue 1 WIP cap, and active sprint hours burn.</p>
                </div>
                ${SmallPill(`${staleEngines.length} Attention Engine(s)`, staleEngines.length > 0 ? 'amber' : 'green')}
              </div>
              <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div class="space-y-2">
                  <div class="font-bold text-ink-2 uppercase text-[10px]">Engines Needing Follow-Up</div>
                  ${staleEngines.length > 0
                    ? staleEngines.map((e) => html`
                        <div class="p-3 rounded-xl bg-cream border border-stone flex items-center justify-between gap-2">
                          <div><b>${e.name}</b><div class="text-[11px] text-ink-2">Slip: +${e.slip}d • Open: ${e.open}</div></div>
                          ${SmallPill(e.health)}
                        </div>
                      `)
                    : html`<div class="p-3 rounded-xl bg-cream border border-stone text-sage font-medium">✓ All engines green</div>`}
                </div>
                <div class="space-y-2">
                  <div class="font-bold text-ink-2 uppercase text-[10px]">Active 90-Day Sprints</div>
                  ${activeSprints.map((sp) => html`
                    <div class="p-3 rounded-xl bg-cream border border-stone space-y-1.5">
                      <div class="flex justify-between font-semibold"><span>${sp.name}</span><span>${sp.pct}%</span></div>
                      ${ProgressBar(sp.pct, 'bg-terra', 'h-1.5')}
                      <div class="flex justify-between text-[10px] text-ink-2"><span>${sp.hoursLogged ?? 0} / ${sp.hoursBudget ?? 20}h logged</span><button type="button" data-action="set-command-tab" data-value="financials" class="text-terra font-semibold hover:underline">Manage →</button></div>
                    </div>
                  `)}
                </div>
              </div>
            </div>
          `;
        }
        return html`
          <div class="card p-4 bg-sage-bg/50 border border-sage-border flex flex-wrap items-center justify-between gap-2 text-xs">
            <span><b>Monthly Strategic Review Mode:</b> Reviewing 30-day revenue pace (<b>$${data.monthlyRevenue} / $${data.monthlyRevenueTarget}</b>), unit economics, and 18-month horizon exit gates below.</span>
            <button type="button" data-action="set-command-tab" data-value="financials" class="px-3 py-1.5 rounded-lg font-semibold btn-primary">Open Unit Economics →</button>
          </div>
        `;
      })()}

      <div class="card p-5 space-y-4 border-t-4 border-t-sage">
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <h2 class="font-editorial text-lg font-bold">Overall Conversion Performance (30-Day Catalog)</h2>
              ${SmallPill(`${blendedOpv.toFixed(2)}% Blended OPV`, blendedOpv >= 2.5 ? 'green' : 'amber')}
              ${leakCount > 0 ? SmallPill(`${leakCount} Traffic Leak${leakCount === 1 ? '' : 's'} (<2% OPV)`, 'amber') : SmallPill('0 Traffic Leaks', 'green')}
            </div>
            <p class="text-xs text-ink-2 mt-0.5">Monthly revenue and conversion metrics aggregated across ${data.catalogProducts.length} active SKUs. Click any SKU to inspect CRO actions.</p>
          </div>
          <button type="button" data-action="goto-screen" data-value="catalog" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-outline whitespace-nowrap self-start lg:self-auto">Open Catalog Triage →</button>
        </div>

        <div class="grid grid-cols-2 lg:grid-cols-6 gap-3 text-xs">
          <button type="button" data-action="goto-screen" data-value="financials" class="text-left p-3.5 rounded-xl border border-stone bg-cream hover:border-terra transition col-span-2 lg:col-span-2 space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] text-ink-2">Monthly Net Revenue</span>
              <span class="text-[10px] font-semibold text-terra">Budgets →</span>
            </div>
            <div class="font-editorial text-xl font-bold text-ink">$${data.monthlyRevenue} <span class="text-xs font-sans font-normal text-ink-2">/ $${data.monthlyRevenueTarget} target</span></div>
            ${ProgressBar(revPct, 'bg-terra')}
            <div class="text-[10px] text-ink-2">${revPct}% of Phase 1 baseline</div>
          </button>
          <div class="p-3.5 rounded-xl border border-stone bg-cream">
            <div class="text-[11px] text-ink-2">Blended OPV %</div>
            <div class="font-editorial text-xl font-bold mt-1 ${blendedOpv >= 2.5 ? 'text-sage' : 'text-amber-ink'}">${blendedOpv.toFixed(2)}%</div>
            <div class="text-[10px] text-ink-2 mt-0.5">Target &ge; 3.00%</div>
          </div>
          <div class="p-3.5 rounded-xl border border-stone bg-cream">
            <div class="text-[11px] text-ink-2">Total Views (30d)</div>
            <div class="font-editorial text-xl font-bold mt-1 text-ink">${totalViews.toLocaleString()}</div>
            <div class="text-[10px] text-ink-2 mt-0.5">${data.catalogProducts.length} tracked listings</div>
          </div>
          <div class="p-3.5 rounded-xl border border-stone bg-cream">
            <div class="text-[11px] text-ink-2">Total Orders (30d)</div>
            <div class="font-editorial text-xl font-bold mt-1 text-ink">${totalOrders.toLocaleString()}</div>
            <div class="text-[10px] text-ink-2 mt-0.5">Avg fee drag ${avgFeeDrag.toFixed(1)}%</div>
          </div>
          <div class="p-3.5 rounded-xl border border-stone bg-cream">
            <div class="text-[11px] text-ink-2">Deployed Lift Tracking</div>
            <div class="font-editorial text-xl font-bold mt-1 text-terra">${postOpv !== null ? `${postOpv.toFixed(2)}%` : `${deployedSkus.length} / ${data.catalogProducts.length}`}</div>
            <div class="text-[10px] text-ink-2 mt-0.5">${postOpv !== null ? `${deployedSkus.length} deployed SKU(s) OPV` : `Catalog Net: $${totalNetRev.toFixed(2)}`}</div>
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          ${data.catalogProducts.slice(0, 3).map((p) => {
            const opv = p.views > 0 ? (p.orders / p.views) * 100 : 0;
            const barPct = Math.min(100, Math.round((opv / 6) * 100));
            return html`
              <button type="button" data-action="open-sku" data-id="${p.id}" class="text-left p-3.5 rounded-xl border border-stone bg-cream hover:border-terra transition space-y-2">
                <div class="flex items-center justify-between gap-2">
                  <span class="font-semibold text-ink truncate">${p.title}</span>
                  ${SmallPill(`${opv.toFixed(2)}%`, opv >= 2.5 ? 'green' : 'amber')}
                </div>
                ${ProgressBar(barPct, opv >= 2.5 ? 'bg-sage' : 'bg-amber')}
                <div class="flex items-center justify-between text-[11px] text-ink-2">
                  <span>${p.orders} orders / ${p.views.toLocaleString()} views</span>
                  <span class="font-semibold text-ink">$${p.netRev.toFixed(2)}</span>
                </div>
              </button>
            `;
          })}
        </div>
      </div>

      <div class="card p-5 space-y-4 border-t-4 border-t-ink">
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <h2 class="font-editorial text-lg font-bold">Business Strategy &amp; 18-Month Horizon Tracking</h2>
              ${SmallPill('Jan 2027 – Jun 2028', 'green')}
            </div>
            <p class="text-xs text-ink-2 mt-0.5">Dual-horizon mandate: optimize lean core (&le;${data.ownerHoursCap} hrs/wk) → scale toolkits → expand multi-channel.</p>
          </div>
          <button type="button" data-action="goto-screen" data-value="financials" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-outline whitespace-nowrap self-start lg:self-auto">View Budgets &amp; Sprint ROI →</button>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <div class="p-3.5 rounded-xl border-2 border-terra bg-surface">
            <div class="flex justify-between items-center mb-1">
              <span class="font-bold text-ink">Phase 1: Lean Core &amp; Live Data</span>
              <span class="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-terra text-white">ACTIVE</span>
            </div>
            <div class="text-[11px] text-ink-2">Exit Gate: API Connected, Flagship 90+, 60d Baseline</div>
          </div>
          <div class="p-3.5 rounded-xl border border-stone bg-cream">
            <div class="font-bold text-ink mb-1">Phase 2: Ecosystem Bundles &amp; Audience</div>
            <div class="text-[11px] text-ink-2">Exit Gate: Seasonal Bundles, Email + Pinterest templates</div>
          </div>
          <div class="p-3.5 rounded-xl border border-stone bg-cream">
            <div class="font-bold text-ink mb-1">Phase 3: Multi-Channel EdTech Brand</div>
            <div class="text-[11px] text-ink-2">Exit Gate: TpT Storefront + Owned Site</div>
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          ${data.strategyPillars.map(
            (sp) => html`
              <div class="p-3.5 rounded-xl border border-stone bg-cream hover:border-terra transition space-y-2">
                <button type="button" data-action="open-pillar" data-id="${sp.id}" class="w-full text-left flex items-start justify-between gap-2 group">
                  <div>
                    <div class="font-semibold text-ink group-hover:text-terra transition">${sp.name}</div>
                    <div class="text-[11px] text-ink-2 mt-0.5">${sp.target}</div>
                  </div>
                  <div class="flex items-center gap-1.5 shrink-0">
                    ${SmallPill(`${sp.phase} • ${sp.pct}%`)}
                    <span class="text-[11px] font-semibold text-terra">Open →</span>
                  </div>
                </button>
                <div class="flex items-center gap-3">
                  <div class="flex-1">${ProgressBar(sp.pct, 'bg-sage')}</div>
                  <button type="button" data-action="advance-pillar" data-id="${sp.id}" class="px-2 py-0.5 rounded-md text-[10px] font-semibold btn-outline">+10%</button>
                </div>
              </div>
            `,
          )}
        </div>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div class="xl:col-span-2 card p-5">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
            <div>
              <h2 class="font-editorial text-lg font-bold">Portfolio &amp; Engine Health Matrix</h2>
              <p class="text-xs text-ink-2">${data.engines.length} specialist engines • Stale limit &gt;7 days</p>
            </div>
            ${FilterChips(['ALL', 'RED', 'STALE', 'AMBER', 'GREEN'], ui.engineFilter, 'filter-engine')}
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-left text-xs">
              <thead>
                <tr class="border-b border-stone text-ink-2 uppercase tracking-wider text-[11px]">
                  <th class="py-2.5 pr-3">Engine</th>
                  <th class="py-2.5 px-2">Owner</th>
                  <th class="py-2.5 px-2">Slip</th>
                  <th class="py-2.5 px-2">Open</th>
                  <th class="py-2.5 px-2">Health</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-subtle">
                ${filteredEngines.map((e) => {
                  const agent =
                    data.agents.find(
                      (a) =>
                        a.name.toLowerCase() === e.owner.toLowerCase() ||
                        a.name.toLowerCase().includes(e.owner.toLowerCase()) ||
                        e.owner.toLowerCase().includes(a.name.toLowerCase()),
                    ) ?? data.agents.find((a) => a.role === 'Orchestrator');
                  return html`
                    <tr class="hover:bg-cream transition ${agent ? 'cursor-pointer group' : ''}"${agent ? html` data-action="open-agent-link" data-id="${agent.id}" role="button" tabindex="0"` : ''}>
                      <td class="py-3 pr-3 font-medium text-ink ${agent ? 'group-hover:text-terra transition' : ''}">${e.name}</td>
                      <td class="py-3 px-2 text-ink-2">${e.owner}</td>
                      <td class="py-3 px-2 ${e.slip > 0 ? 'text-crimson-ink font-semibold' : 'text-ink-2'}">${e.slip > 0 ? `+${e.slip}d` : '0d'}</td>
                      <td class="py-3 px-2">${e.open}</td>
                      <td class="py-3 px-2">
                        <div class="flex items-center justify-between gap-2">
                          ${Pill(e.health)}
                          ${agent ? html`<span class="text-[11px] font-semibold text-terra opacity-80 group-hover:opacity-100">→</span>` : ''}
                        </div>
                      </td>
                    </tr>
                  `;
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div class="card p-5 flex flex-col justify-between gap-4">
          <div>
            <div class="flex items-center justify-between mb-4">
              <div>
                <h2 class="font-editorial text-lg font-bold">Chief of Staff Escalations</h2>
                <p class="text-xs text-ink-2">Requires owner sign-off to unlock</p>
              </div>
              ${Pill(`${pending.length} Open`, pending.length > 0 ? 'red' : 'green')}
            </div>
            <div class="space-y-3">
              ${pending.length > 0
                ? pending.slice(0, 4).map(
                    (d) => html`
                      <button type="button" data-action="jump-decision" data-id="${d.id}" class="w-full text-left p-3 rounded-xl border border-stone bg-cream hover:border-terra transition flex items-center justify-between gap-2">
                        <div class="min-w-0">
                          <div class="font-semibold text-xs text-ink truncate">${d.id} • ${d.title}</div>
                          <div class="text-[11px] text-ink-2 mt-0.5">${d.gate} Gate • Due ${d.dueDate}</div>
                        </div>
                        ${SmallPill(d.severity)}
                      </button>
                    `,
                  )
                : EmptyState('All urgent HITL escalations cleared!')}
              <button type="button" data-action="goto-screen" data-value="decisions" class="w-full py-2 rounded-lg text-xs font-semibold btn-primary">Open Decisions Room →</button>
            </div>
          </div>
          <button type="button" data-action="reset-demo" class="w-full py-2 rounded-lg text-xs font-medium btn-outline text-ink-2">Reset Demo State</button>
        </div>
      </div>
    </div>
  `;
}
