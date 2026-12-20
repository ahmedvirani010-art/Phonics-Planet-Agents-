import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { EmptyState, FilterChips, KpiTile, ProgressBar } from '../../components/ui/primitives';
import type { OsState, UiState } from '../../types/domain';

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

export function renderCommandCenter(data: OsState, ui: UiState): SafeHtml {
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
  const flagship = data.catalogProducts[0];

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

      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        ${KpiTile({
          label: 'Monthly Net Revenue',
          badge: html`<span class="text-[10px] font-semibold text-terra">Budgets →</span>`,
          value: html`$${data.monthlyRevenue} <span class="text-xs font-sans font-normal text-ink-2">/ $${data.monthlyRevenueTarget} target</span>`,
          progress: revPct,
          progressColor: 'bg-terra',
          sub: `${revPct}% of Phase 1 baseline`,
          actionAttr: 'goto-screen',
          actionValue: 'financials',
        })}
        ${KpiTile({
          label: flagship ? `Flagship Audit (${flagship.id})` : 'Flagship Audit',
          badge: Pill('Target 90+', 'green'),
          value: html`${data.flagshipAuditScore} <span class="text-base text-sage">→ 92</span>`,
          progress: data.flagshipAuditScore,
          progressColor: 'bg-sage',
          sub: flagship?.title ?? 'No flagship SKU',
          actionAttr: 'open-flagship',
          actionValue: flagship?.id ?? '',
        })}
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

      <div class="card p-5 space-y-4 border-t-4 border-t-sage">
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <h2 class="font-editorial text-lg font-bold">Overall Conversion Performance (30-Day Catalog)</h2>
              ${SmallPill(`${blendedOpv.toFixed(2)}% Blended OPV`, blendedOpv >= 2.5 ? 'green' : 'amber')}
              ${leakCount > 0 ? SmallPill(`${leakCount} Traffic Leak${leakCount === 1 ? '' : 's'} (<2% OPV)`, 'amber') : SmallPill('0 Traffic Leaks', 'green')}
            </div>
            <p class="text-xs text-ink-2 mt-0.5">Aggregated across ${data.catalogProducts.length} active SKUs. Click any SKU to inspect CRO actions and post-deploy lift.</p>
          </div>
          <button type="button" data-action="goto-screen" data-value="catalog" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-outline whitespace-nowrap self-start lg:self-auto">Open Catalog Triage →</button>
        </div>

        <div class="grid grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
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
            <div class="text-[11px] text-ink-2">Catalog Net Revenue</div>
            <div class="font-editorial text-xl font-bold mt-1 text-sage">$${totalNetRev.toFixed(2)}</div>
            <div class="text-[10px] text-ink-2 mt-0.5">Net after marketplace fees</div>
          </div>
          <div class="p-3.5 rounded-xl border border-stone bg-cream col-span-2 lg:col-span-1">
            <div class="text-[11px] text-ink-2">Deployed Lift Tracking</div>
            <div class="font-editorial text-xl font-bold mt-1 text-terra">${postOpv !== null ? `${postOpv.toFixed(2)}%` : `${deployedSkus.length} / ${data.catalogProducts.length}`}</div>
            <div class="text-[10px] text-ink-2 mt-0.5">${postOpv !== null ? `${deployedSkus.length} deployed SKU(s) OPV` : 'Deploy changes to track lift'}</div>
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
              <div class="p-3.5 rounded-xl border border-stone bg-cream space-y-2">
                <div class="flex items-start justify-between gap-2">
                  <div>
                    <div class="font-semibold text-ink">${sp.name}</div>
                    <div class="text-[11px] text-ink-2 mt-0.5">${sp.target}</div>
                  </div>
                  ${SmallPill(`${sp.phase} • ${sp.pct}%`)}
                </div>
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
                ${filteredEngines.map(
                  (e) => html`
                    <tr class="hover:bg-cream">
                      <td class="py-3 pr-3 font-medium text-ink">${e.name}</td>
                      <td class="py-3 px-2 text-ink-2">${e.owner}</td>
                      <td class="py-3 px-2 ${e.slip > 0 ? 'text-crimson-ink font-semibold' : 'text-ink-2'}">${e.slip > 0 ? `+${e.slip}d` : '0d'}</td>
                      <td class="py-3 px-2">${e.open}</td>
                      <td class="py-3 px-2">${Pill(e.health)}</td>
                    </tr>
                  `,
                )}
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
