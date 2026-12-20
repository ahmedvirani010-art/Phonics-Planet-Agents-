import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { KpiTile, ProgressBar, Tabs } from '../../components/ui/primitives';
import type { OsState, Sprint, UiState } from '../../types/domain';

export function computeSpendFreezeState(data: OsState): {
  status: 'CLEAR' | 'CAUTION' | 'FREEZE';
  tone: 'green' | 'amber' | 'red';
  reason: string;
  vaPct: number;
  ownerPct: number;
} {
  const vaPct = data.vaBudgetCap > 0 ? Math.round((data.vaSpendActual / data.vaBudgetCap) * 100) : 0;
  const ownerPct = data.ownerHoursCap > 0 ? Math.round((data.ownerHoursUsed / data.ownerHoursCap) * 100) : 0;
  const maxPct = Math.max(vaPct, ownerPct);
  if (vaPct >= 100) {
    return { status: 'FREEZE', tone: 'red', reason: `VA budget cap hit (${vaPct}%)`, vaPct, ownerPct };
  }
  if (ownerPct >= 100) {
    return { status: 'FREEZE', tone: 'red', reason: `Owner weekly cap hit (${ownerPct}%)`, vaPct, ownerPct };
  }
  if (maxPct >= 80) {
    const driver = vaPct >= ownerPct ? `VA budget at ${vaPct}%` : `Owner hours at ${ownerPct}%`;
    return { status: 'CAUTION', tone: 'amber', reason: driver, vaPct, ownerPct };
  }
  return { status: 'CLEAR', tone: 'green', reason: `VA ${vaPct}% • Owner ${ownerPct}%`, vaPct, ownerPct };
}

export function computeEtsyUnitFees(price: number, offsiteAdsPct: 0 | 12 | 15) {
  const listingFee = 0.2;
  const transactionFee = price * 0.065;
  const processingFee = price * 0.03 + 0.25;
  const offsiteFee = price * (offsiteAdsPct / 100);
  const totalFee = listingFee + transactionFee + processingFee + offsiteFee;
  const net = Math.max(0, price - totalFee);
  const marginPct = price > 0 ? (net / price) * 100 : 0;
  return { listingFee, transactionFee, processingFee, offsiteFee, totalFee, net, marginPct };
}

function sprintWeeklyLoad(sp: Sprint): number {
  const budget = sp.hoursBudget ?? (parseFloat(sp.hours) || 20);
  const days = Math.max(7, (sp.endDay ?? 20) - (sp.startDay ?? 1) + 1);
  return budget / (days / 7);
}

function renderSprintsTab(data: OsState): SafeHtml {
  const activeSprints = data.sprints.filter((s) => s.status === 'Active');
  const activeWeeklyHrs = activeSprints.reduce((sum, s) => sum + sprintWeeklyLoad(s), 0);
  const overOwnerCap = activeWeeklyHrs > data.ownerHoursCap;
  const totalEstLift = data.sprints.reduce((sum, s) => sum + (s.estimatedLift ?? 0), 0);
  const totalActualLift = data.sprints.reduce((sum, s) => sum + (s.actualLift ?? 0), 0);

  return html`
    <div class="space-y-5">
      <div class="card p-5 space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 class="font-editorial text-lg font-bold">90-Day Sprint Timeline &amp; Owner Capacity</h2>
            <p class="text-xs text-ink-2">Days 1–90 execution roadmap. Faceless Marketing remains shelved (0 hrs allocated in Phase 1).</p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            ${SmallPill(
              `Active Load: ${activeWeeklyHrs.toFixed(1)} / ${data.ownerHoursCap} hrs/wk`,
              overOwnerCap ? 'red' : 'green',
            )}
            <button type="button" data-action="open-add-sprint" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-primary">+ Add Sprint</button>
          </div>
        </div>

        <div class="relative pt-4 pb-2">
          <div class="flex justify-between text-[10px] font-semibold text-ink-2 mb-1">
            <span>Day 1</span><span>Day 30</span><span>Day 60</span><span>Day 90</span>
          </div>
          <div class="space-y-2">
            ${data.sprints.map((sp) => {
              const start = Math.max(1, sp.startDay ?? 1);
              const end = Math.min(90, sp.endDay ?? Math.min(90, start + 19));
              const leftPct = ((start - 1) / 90) * 100;
              const widthPct = Math.max(8, ((end - start + 1) / 90) * 100);
              const barCls = sp.pct >= 100 ? 'bg-sage' : sp.status === 'Active' ? 'bg-terra' : 'bg-stone-2';
              return html`
                <div class="h-7 rounded-lg bg-cream border border-stone relative overflow-hidden">
                  <div class="h-full ${barCls} rounded-md flex items-center px-2 text-[10px] font-bold ${sp.status === 'Queued' && sp.pct < 100 ? 'text-ink' : 'text-white'} truncate" style="margin-left:${leftPct}%;width:${widthPct}%">
                    ${sp.name.split(':')[0]} • ${sp.pct}%
                  </div>
                </div>
              `;
            })}
          </div>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-2 text-xs pt-2 border-t border-stone">
          <span class="text-ink-2">Total Roadmap Lift (Est.): <b class="text-ink">$${totalEstLift.toLocaleString()}</b> • Realized So Far: <b class="text-sage">$${totalActualLift.toLocaleString()}</b></span>
          ${overOwnerCap
            ? html`<span class="text-crimson-ink font-semibold">⚠ Active sprints exceed ${data.ownerHoursCap} hrs/wk owner cap — stagger start dates.</span>`
            : html`<span class="text-sage font-semibold">✓ Fits within ${data.ownerHoursCap} hrs/wk owner cap</span>`}
        </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        ${data.sprints.map((sp) => {
          const budget = sp.hoursBudget ?? (parseFloat(sp.hours) || 20);
          const logged = sp.hoursLogged ?? 0;
          const hrsPct = budget > 0 ? Math.min(100, Math.round((logged / budget) * 100)) : 0;
          const weekly = sprintWeeklyLoad(sp);
          const estLift = sp.estimatedLift ?? 0;
          const roiPerHr = budget > 0 && estLift > 0 ? Math.round(estLift / budget) : 0;
          const tone = sp.pct >= 100 ? 'green' : sp.status === 'Active' ? 'terra' : 'stone';
          return html`
            <div class="card p-5 space-y-3 text-xs">
              <div class="flex items-start justify-between gap-2">
                <div>
                  <div class="flex flex-wrap items-center gap-1.5">
                    <h3 class="font-editorial text-base font-bold">${sp.name}</h3>
                    ${SmallPill(sp.pct >= 100 ? 'Complete' : sp.status, tone)}
                  </div>
                  <div class="text-[11px] text-ink-2 mt-0.5">${sp.window} • Owner: <b>${sp.owner ?? 'Chief of Staff'}</b> • ~${weekly.toFixed(1)} hrs/wk</div>
                </div>
                <button type="button" data-action="advance-sprint" data-id="${sp.id}" class="px-2.5 py-1 rounded-lg font-semibold btn-outline whitespace-nowrap">${sp.pct}% +</button>
              </div>

              <div class="grid grid-cols-3 gap-2">
                <div class="p-2.5 rounded-lg bg-cream border border-stone">
                  <div class="text-[10px] text-ink-2 uppercase font-bold">Hours Burn</div>
                  <div class="font-bold text-ink mt-0.5">${logged} / ${budget}h</div>
                </div>
                <div class="p-2.5 rounded-lg bg-cream border border-stone">
                  <div class="text-[10px] text-ink-2 uppercase font-bold">Est. / Actual Lift</div>
                  <div class="font-bold text-sage mt-0.5">$${estLift.toLocaleString()} / $${(sp.actualLift ?? 0).toLocaleString()}</div>
                </div>
                <div class="p-2.5 rounded-lg bg-cream border border-stone">
                  <div class="text-[10px] text-ink-2 uppercase font-bold">Est. ROI / Hr</div>
                  <div class="font-bold text-ink mt-0.5">${roiPerHr > 0 ? `$${roiPerHr}/hr` : '—'}</div>
                </div>
              </div>

              <div class="space-y-1">
                <div class="flex justify-between text-[11px] text-ink-2">
                  <span>Completion Progress</span>
                  <span class="font-semibold text-ink">${sp.pct}%</span>
                </div>
                ${ProgressBar(sp.pct, sp.pct >= 100 ? 'bg-sage' : 'bg-terra', 'h-2')}
              </div>

              <div class="space-y-1">
                <div class="flex justify-between text-[11px] text-ink-2">
                  <span>Hours Logged</span>
                  <div class="flex items-center gap-1.5">
                    <button type="button" data-action="adj-sprint-hrs" data-id="${sp.id}" data-value="-1" class="px-1.5 py-0.5 rounded border border-stone bg-surface hover:bg-subtle font-semibold">−1h</button>
                    <button type="button" data-action="adj-sprint-hrs" data-id="${sp.id}" data-value="1" class="px-1.5 py-0.5 rounded border border-stone bg-surface hover:bg-subtle font-semibold">+1h</button>
                  </div>
                </div>
                ${ProgressBar(hrsPct, hrsPct >= 100 ? 'bg-amber-ink' : 'bg-sage', 'h-1.5')}
              </div>

              ${(sp.deliverables ?? []).length > 0
                ? html`
                    <div class="pt-2 border-t border-stone space-y-1">
                      <div class="text-[10px] font-bold uppercase text-ink-2">Key Deliverables</div>
                      <ul class="list-disc list-inside text-[11px] text-ink-2 space-y-0.5">
                        ${(sp.deliverables ?? []).map((del) => html`<li>${del}</li>`)}
                      </ul>
                    </div>
                  `
                : ''}

              ${(sp.linkedSkuIds ?? []).length > 0
                ? html`
                    <div class="flex flex-wrap items-center gap-1.5 pt-1">
                      <span class="text-[10px] font-bold uppercase text-ink-2">Linked SKUs:</span>
                      ${(sp.linkedSkuIds ?? []).map(
                        (skuId) => html`
                          <button type="button" data-action="open-catalog-sku" data-id="${skuId}" class="px-2 py-0.5 rounded-full bg-surface border border-stone hover:border-terra text-[10px] font-mono font-semibold text-terra-ink">
                            ${skuId} →
                          </button>
                        `,
                      )}
                    </div>
                  `
                : ''}
            </div>
          `;
        })}
      </div>
    </div>
  `;
}

function renderEconomicsTab(data: OsState, ui: UiState): SafeHtml {
  const sim = ui.aovSim ?? { targetAov: 16.99, ordersPerMonth: 25, offsiteAdsPct: 0 as const };
  const fees = computeEtsyUnitFees(sim.targetAov, sim.offsiteAdsPct);
  const simGross = sim.targetAov * sim.ordersPerMonth;
  const simFees = fees.totalFee * sim.ordersPerMonth;
  const simNet = fees.net * sim.ordersPerMonth;
  const pctOfTarget = data.monthlyRevenueTarget > 0 ? Math.round((simNet / data.monthlyRevenueTarget) * 100) : 0;
  const ordersNeeded = fees.net > 0 ? Math.ceil(data.monthlyRevenueTarget / fees.net) : 0;
  const tier1Orders = Math.ceil(data.monthlyRevenueTarget / computeEtsyUnitFees(4.99, sim.offsiteAdsPct).net);
  const tier2Orders = Math.ceil(data.monthlyRevenueTarget / computeEtsyUnitFees(16.99, sim.offsiteAdsPct).net);

  const tierCounts = {
    t1: data.catalogProducts.filter((p) => p.price < 10).length,
    t2: data.catalogProducts.filter((p) => p.price >= 10 && p.price < 25).length,
    t3: data.catalogProducts.filter((p) => p.price >= 25).length,
  };

  return html`
    <div class="space-y-6">
      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div class="xl:col-span-7 card p-5 space-y-4">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 class="font-editorial text-lg font-bold">Interactive AOV &amp; Etsy Fee Waterfall</h2>
              <p class="text-xs text-ink-2">Scenario estimate showing why fixed fees ($0.20 + $0.25) hit low-priced Tier 1 packs harder.</p>
            </div>
            ${SmallPill('Scenario Estimate', 'amber')}
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <label class="p-3 rounded-xl bg-cream border border-stone space-y-1.5">
              <div class="flex justify-between font-semibold"><span>Target AOV (USD)</span><span class="font-mono">$${sim.targetAov.toFixed(2)}</span></div>
              <input type="range" min="4" max="49" step="0.5" value="${sim.targetAov}" data-input="aov-sim-price" class="w-full accent-terra" />
            </label>
            <label class="p-3 rounded-xl bg-cream border border-stone space-y-1.5">
              <div class="flex justify-between font-semibold"><span>Orders / Month</span><span class="font-mono">${sim.ordersPerMonth}</span></div>
              <input type="range" min="5" max="150" step="1" value="${sim.ordersPerMonth}" data-input="aov-sim-orders" class="w-full accent-terra" />
            </label>
            <div class="p-3 rounded-xl bg-cream border border-stone space-y-1.5">
              <div class="font-semibold">Offsite Ads Fee</div>
              <div class="flex gap-1">
                ${([0, 12, 15] as const).map(
                  (pct) => html`
                    <button type="button" data-action="set-offsite-ads" data-value="${pct}" class="flex-1 py-1 rounded-md text-[11px] font-semibold border ${sim.offsiteAdsPct === pct ? 'bg-ink text-white border-ink' : 'bg-surface border-stone text-ink-2'}">${pct}%</button>
                  `,
                )}
              </div>
            </div>
          </div>

          <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs">
            <div class="p-3 rounded-xl bg-cream border border-stone">
              <div class="text-[10px] text-ink-2 uppercase font-bold">Listing + Txn</div>
              <div class="font-bold mt-0.5">$${(fees.listingFee + fees.transactionFee).toFixed(2)}</div>
              <div class="text-[10px] text-ink-2">$0.20 + 6.5%</div>
            </div>
            <div class="p-3 rounded-xl bg-cream border border-stone">
              <div class="text-[10px] text-ink-2 uppercase font-bold">Processing + Ads</div>
              <div class="font-bold mt-0.5">$${(fees.processingFee + fees.offsiteFee).toFixed(2)}</div>
              <div class="text-[10px] text-ink-2">3%+$0.25 • ${sim.offsiteAdsPct}% ads</div>
            </div>
            <div class="p-3 rounded-xl bg-sage-bg/60 border border-sage-border">
              <div class="text-[10px] text-sage uppercase font-bold">Net / Order</div>
              <div class="font-bold text-sage mt-0.5">$${fees.net.toFixed(2)} (${fees.marginPct.toFixed(1)}%)</div>
              <div class="text-[10px] text-ink-2">After $${fees.totalFee.toFixed(2)} fee</div>
            </div>
            <div class="p-3 rounded-xl bg-terra-bg border border-terra-border">
              <div class="text-[10px] text-terra-ink uppercase font-bold">Orders to Target</div>
              <div class="font-bold text-terra-ink mt-0.5">${ordersNeeded} orders</div>
              <div class="text-[10px] text-ink-2">for $${data.monthlyRevenueTarget}/mo net</div>
            </div>
          </div>

          <div class="p-3.5 rounded-xl bg-surface border border-stone flex flex-wrap items-center justify-between gap-2 text-xs">
            <span>Simulated Monthly Net: <b class="text-sage text-sm">$${simNet.toFixed(2)}</b> <span class="text-ink-2">(Gross $${simGross.toFixed(0)} − Fees $${simFees.toFixed(0)})</span></span>
            ${SmallPill(`${pctOfTarget}% of $${data.monthlyRevenueTarget} Target`, pctOfTarget >= 100 ? 'green' : 'amber')}
          </div>

          <div class="text-[11px] text-ink-2 bg-cream p-3 rounded-lg border border-stone">
            <b>Tier Comparison:</b> Hitting <b>$${data.monthlyRevenueTarget}/mo net</b> requires <b>${tier1Orders} orders</b> at $4.99 (Tier 1) vs. only <b>${tier2Orders} orders</b> at $16.99 (Tier 2 Toolkit) — a <b>${Math.max(1, tier1Orders / Math.max(1, tier2Orders)).toFixed(1)}×</b> efficiency gain.
          </div>
        </div>

        <div class="xl:col-span-5 card p-5 space-y-3 text-xs">
          <h2 class="font-editorial text-lg font-bold">Pricing Tier Ladder &amp; SKU Mix</h2>
          <div class="p-3.5 rounded-xl bg-cream border border-stone flex justify-between items-center">
            <div><div class="font-bold">Tier 1 — Entry Packs</div><div class="text-[11px] text-ink-2">$4.99–$6.99 • Traffic Floor</div></div>
            ${SmallPill(`${tierCounts.t1} SKUs`, 'stone')}
          </div>
          <div class="p-3.5 rounded-xl bg-terra-bg/60 border border-terra flex justify-between items-center">
            <div><div class="font-bold text-terra-ink">Tier 2 — Skill-Unit Toolkits</div><div class="text-[11px] text-ink-2">$14.99–$19.99 • Core Margin</div></div>
            ${SmallPill(`${tierCounts.t2} SKUs`, 'terra')}
          </div>
          <div class="p-3.5 rounded-xl bg-cream border border-stone flex justify-between items-center">
            <div><div class="font-bold">Tier 3 — Mega-Bundles</div><div class="text-[11px] text-ink-2">$29–$49+ • High AOV</div></div>
            ${SmallPill(`${tierCounts.t3} SKUs`, 'stone')}
          </div>
          <div class="p-3.5 rounded-xl bg-cream border border-stone flex justify-between items-center">
            <div><div class="font-bold">Tier 4 — B2B Site Licenses</div><div class="text-[11px] text-ink-2">Custom School Licensing</div></div>
            ${SmallPill('Phase 3', 'stone')}
          </div>
        </div>
      </div>

      <div class="card p-5 space-y-3">
        <div class="flex items-center justify-between">
          <h2 class="font-editorial text-lg font-bold">Live Per-SKU Net Margin Breakdown</h2>
          ${SmallPill(`${data.catalogProducts.length} Catalog SKUs`, 'stone')}
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs min-w-[720px]">
            <thead>
              <tr class="border-b border-stone text-ink-2 text-[11px] uppercase">
                <th class="py-2 pr-2">SKU / Product</th>
                <th class="py-2 px-2 text-right">Price</th>
                <th class="py-2 px-2 text-right">Fee %</th>
                <th class="py-2 px-2 text-right">Fee $</th>
                <th class="py-2 px-2 text-right">Net / Order</th>
                <th class="py-2 px-2 text-right">Orders</th>
                <th class="py-2 px-2 text-right">Net Rev</th>
                <th class="py-2 pl-2 text-right">Action</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-subtle">
              ${data.catalogProducts.map((p) => {
                const feeDollar = p.price * (p.feeDrag / 100);
                const netOrder = p.price - feeDollar;
                return html`
                  <tr class="hover:bg-cream">
                    <td class="py-2.5 pr-2"><b>${p.title}</b><div class="text-[10px] font-mono text-ink-2">${p.id} • ${p.tier}</div></td>
                    <td class="py-2.5 px-2 text-right font-mono">$${p.price.toFixed(2)}</td>
                    <td class="py-2.5 px-2 text-right text-ink-2">${p.feeDrag.toFixed(1)}%</td>
                    <td class="py-2.5 px-2 text-right text-crimson-ink font-mono">−$${feeDollar.toFixed(2)}</td>
                    <td class="py-2.5 px-2 text-right text-sage font-bold font-mono">$${netOrder.toFixed(2)}</td>
                    <td class="py-2.5 px-2 text-right">${p.orders}</td>
                    <td class="py-2.5 px-2 text-right font-bold">$${p.netRev.toFixed(2)}</td>
                    <td class="py-2.5 pl-2 text-right"><button type="button" data-action="open-catalog-sku" data-id="${p.id}" class="text-terra font-semibold hover:underline">Inspect →</button></td>
                  </tr>
                `;
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

function renderBudgetTab(data: OsState): SafeHtml {
  const freeze = computeSpendFreezeState(data);
  const pipelineCommitted = data.pipelineItems.reduce((s, i) => s + (i.vaCost || 0), 0);
  const remaining = Math.max(0, data.vaBudgetCap - data.vaSpendActual - pipelineCommitted);
  const spentPct = data.vaBudgetCap > 0 ? Math.min(100, (data.vaSpendActual / data.vaBudgetCap) * 100) : 0;
  const commPct = data.vaBudgetCap > 0 ? Math.min(100 - spentPct, (pipelineCommitted / data.vaBudgetCap) * 100) : 0;

  return html`
    <div class="space-y-6">
      <div class="card p-5 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="font-editorial text-lg font-bold">Capital Allocation &amp; Spend Guardrails (USD)</h2>
            <p class="text-xs text-ink-2">Spent vs. committed pipeline VA costs vs. remaining unallocated headroom.</p>
          </div>
          <div class="flex gap-2">
            <button type="button" data-action="open-edit-caps" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-outline">Edit Caps</button>
            <button type="button" data-action="open-log-spend" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-primary">+ Log Spend</button>
          </div>
        </div>

        <div class="h-4 rounded-full bg-stone-2 overflow-hidden flex">
          <div class="bg-terra h-full" style="width:${spentPct}%" title="Spent: $${data.vaSpendActual}"></div>
          <div class="bg-amber-ink h-full opacity-70" style="width:${commPct}%" title="Pipeline Committed: $${pipelineCommitted}"></div>
        </div>
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div class="p-3 rounded-xl bg-cream border border-stone"><span class="text-terra font-bold">● Spent:</span> <b>$${data.vaSpendActual}</b> (${spentPct.toFixed(0)}%)</div>
          <div class="p-3 rounded-xl bg-cream border border-stone"><span class="text-amber-ink font-bold">● Pipeline Committed:</span> <b>$${pipelineCommitted}</b></div>
          <div class="p-3 rounded-xl bg-sage-bg/50 border border-sage-border"><span class="text-sage font-bold">● Remaining Cap:</span> <b>$${remaining}</b> of $${data.vaBudgetCap}</div>
        </div>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div class="xl:col-span-8 card p-5 space-y-3">
          <h3 class="font-editorial text-base font-bold">Spend &amp; Tooling Ledger</h3>
          <div class="overflow-x-auto">
            <table class="w-full text-left text-xs min-w-[560px]">
              <thead>
                <tr class="border-b border-stone text-ink-2 text-[11px] uppercase">
                  <th class="py-2 pr-2">Date</th>
                  <th class="py-2 px-2">Category</th>
                  <th class="py-2 px-2">Description</th>
                  <th class="py-2 px-2 text-right">Amount</th>
                  <th class="py-2 px-2">Status</th>
                  <th class="py-2 pl-2">Approved By</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-subtle">
                ${(data.spendEntries ?? []).map(
                  (e) => html`
                    <tr class="hover:bg-cream">
                      <td class="py-2.5 pr-2 font-mono text-ink-2 whitespace-nowrap">${e.date}</td>
                      <td class="py-2.5 px-2">${SmallPill(e.category, 'stone')}</td>
                      <td class="py-2.5 px-2 font-medium">${e.description}</td>
                      <td class="py-2.5 px-2 text-right font-mono font-bold">$${e.amount.toFixed(2)}</td>
                      <td class="py-2.5 px-2">${SmallPill(e.status, e.status === 'Approved' ? 'green' : e.status === 'Pending' ? 'amber' : 'stone')}</td>
                      <td class="py-2.5 pl-2 text-ink-2">${e.approvedBy}</td>
                    </tr>
                  `,
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div class="xl:col-span-4 card p-5 space-y-3 text-xs">
          <div class="flex items-center justify-between">
            <h3 class="font-editorial text-base font-bold">Spend Freeze Rules</h3>
            ${Pill(`Spend Freeze: ${freeze.status}`, freeze.tone)}
          </div>
          <div class="space-y-1.5 text-sage font-medium">
            <div>✓ Free-Tier MCPs only ($0/mo recurring)</div>
            <div>✓ Paid Ads locked at $0 in Phase 1</div>
            <div>✓ Zero unauthorized spend without Owner L3 Gate</div>
            <div>✓ Owner Cap &lt;= ${data.ownerHoursCap} hrs/wk</div>
            <div>✓ Manual HITL Publish Only</div>
          </div>
          <button type="button" data-action="goto-screen" data-value="decisions" class="w-full py-2 rounded-lg font-semibold btn-outline mt-2">Open Pending Spend Gates →</button>
        </div>
      </div>
    </div>
  `;
}

export function renderFinancials(data: OsState, ui?: UiState): SafeHtml {
  const safeUi = ui ?? ({ financialsSubTab: 'sprints', aovSim: { targetAov: 16.99, ordersPerMonth: 25, offsiteAdsPct: 0 } } as UiState);
  const revPct =
    data.monthlyRevenueTarget > 0
      ? ((data.monthlyRevenue / data.monthlyRevenueTarget) * 100).toFixed(1)
      : '0.0';
  const totalOrders = data.catalogProducts.reduce((s, p) => s + p.orders, 0);
  const totalNetRev = data.catalogProducts.reduce((s, p) => s + p.netRev, 0);
  const blendedAov = totalOrders > 0 ? totalNetRev / totalOrders : 0;
  const avgFee =
    data.catalogProducts.length > 0
      ? data.catalogProducts.reduce((s, p) => s + p.feeDrag, 0) / data.catalogProducts.length
      : 0;
  const pipelineCommitted = data.pipelineItems.reduce((s, i) => s + (i.vaCost || 0), 0);
  const remainingCap = Math.max(0, data.vaBudgetCap - data.vaSpendActual - pipelineCommitted);
  const freeze = computeSpendFreezeState(data);

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-3">
        <div>
          <div class="text-xs text-ink-2">Finance &amp; Capital Discipline / USD ($) Budget &amp; Sprint ROI</div>
          <h2 class="font-editorial text-2xl font-bold mt-0.5">Financials &amp; Unit Economics</h2>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          ${Tabs(
            [
              { id: 'sprints', label: '1. 90-Day Sprints' },
              { id: 'economics', label: '2. Unit Economics & AOV' },
              { id: 'budget', label: '3. Budget & Spend Log' },
            ],
            safeUi.financialsSubTab,
            'set-fin-tab',
            'dark',
          )}
          ${Pill(`Spend Freeze: ${freeze.status}`, freeze.tone)}
        </div>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        ${KpiTile({
          label: 'Phase 1 Revenue Pace',
          value: `$${data.monthlyRevenue} / $${data.monthlyRevenueTarget} mo`,
          sub: html`<span class="text-sage font-semibold">${revPct}% • $${Math.max(0, data.monthlyRevenueTarget - data.monthlyRevenue)} to target</span>`,
        })}
        ${KpiTile({
          label: 'VA Cap Headroom',
          value: `$${remainingCap} left`,
          sub: `Spent $${data.vaSpendActual} • Committed $${pipelineCommitted} / $${data.vaBudgetCap}`,
        })}
        ${KpiTile({
          label: 'Blended Net AOV',
          value: `$${blendedAov.toFixed(2)}`,
          sub: `Avg Fee Drag: ${avgFee.toFixed(1)}% (${totalOrders} orders)`,
        })}
        ${KpiTile({
          label: 'Spend Freeze Trigger',
          value: freeze.status,
          sub: freeze.reason,
          accent: freeze.tone === 'red' ? 'text-crimson-ink' : freeze.tone === 'amber' ? 'text-amber-ink' : 'text-sage',
        })}
      </div>

      ${safeUi.financialsSubTab === 'economics'
        ? renderEconomicsTab(data, safeUi)
        : safeUi.financialsSubTab === 'budget'
          ? renderBudgetTab(data)
          : renderSprintsTab(data)}
    </div>
  `;
}
