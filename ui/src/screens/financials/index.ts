import { html, type SafeHtml } from '../../components/ui/html';
import { Pill } from '../../components/ui/pill';
import { KpiTile, ProgressBar } from '../../components/ui/primitives';
import type { OsState } from '../../types/domain';

export function renderFinancials(data: OsState): SafeHtml {
  const revPct =
    data.monthlyRevenueTarget > 0
      ? ((data.monthlyRevenue / data.monthlyRevenueTarget) * 100).toFixed(1)
      : '0.0';

  return html`
    <div class="space-y-6">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div class="text-xs text-ink-2">Finance &amp; Capital Discipline / USD ($) Budget &amp; Sprint ROI</div>
          <h1 class="font-editorial text-2xl sm:text-3xl font-bold mt-0.5">Financials &amp; Unit Economics</h1>
        </div>
        <div class="flex flex-wrap gap-2">
          ${Pill('Zero Unauthorized Spend • USD', 'green')}
          ${Pill('Free-Tier MCPs ($0/mo)', 'amber')}
        </div>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        ${KpiTile({
          label: 'Phase 1 VA & Tooling Cap',
          value: `$${data.vaSpendActual} / $${data.vaBudgetCap}`,
          sub: 'Tracked against owner-approved spend cap',
        })}
        ${KpiTile({
          label: 'Phase 1 Revenue Baseline',
          value: `$${data.monthlyRevenue} / $${data.monthlyRevenueTarget} mo`,
          sub: html`<span class="text-sage font-semibold">${revPct}% of baseline target</span>`,
        })}
        ${KpiTile({
          label: 'Target AOV Ladder',
          value: '$6 → $19',
          sub: html`<span class="text-terra-ink font-semibold">Tier 1 → Tier 2 Toolkit focus</span>`,
        })}
        ${KpiTile({
          label: 'Active Sprint Tracks',
          value: String(data.sprints.length),
          sub: html`<span class="text-sage font-semibold">Click any sprint bar to update progress</span>`,
        })}
      </div>

      <div class="p-3.5 rounded-xl bg-surface border border-stone flex flex-wrap items-center justify-between gap-2 text-xs">
        <span class="text-ink-2">Strategic pillars are managed in <b>CEO Command Center</b>; this view tracks capital caps, unit margins, and sprint progress.</span>
        <button type="button" data-action="goto-screen" data-value="command" class="font-semibold text-terra hover:underline whitespace-nowrap">Open Business Strategy →</button>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div class="xl:col-span-7 card p-5 space-y-3">
          <h2 class="font-editorial text-lg font-bold">90-Day Sprint ROI &amp; Hours Tracker</h2>
          <div class="space-y-2.5 text-xs">
            ${data.sprints.map(
              (sp) => html`
                <div class="p-3.5 rounded-xl border border-stone bg-cream flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <div class="font-semibold">${sp.name}</div>
                    <div class="text-[11px] text-ink-2">${sp.window} • ${sp.hours} • Est. Lift: <span class="text-sage font-semibold">${sp.lift}</span></div>
                  </div>
                  <div class="flex items-center gap-3">
                    <div class="w-24">${ProgressBar(sp.pct, 'bg-sage', 'h-2')}</div>
                    <button type="button" data-action="advance-sprint" data-id="${sp.id}" class="px-2.5 py-1 rounded-lg font-medium btn-outline">${sp.pct}% +</button>
                  </div>
                </div>
              `,
            )}
          </div>
        </div>

        <div class="xl:col-span-5 card p-5 flex flex-col justify-between gap-4 text-xs">
          <div class="space-y-2.5">
            <h2 class="font-editorial text-lg font-bold">Pricing Tier Ladder &amp; Unit Economics</h2>
            <div class="p-3 rounded-xl bg-cream border border-stone flex justify-between"><span><b>Tier 1</b> Entry Packs</span><span class="font-semibold">$4.99–$6.99 • Floor</span></div>
            <div class="p-3 rounded-xl bg-surface border border-terra flex justify-between"><span><b>Tier 2</b> Skill-Unit Toolkits</span><span class="font-semibold text-terra-ink">$14.99–$19.99 • Core Margin</span></div>
            <div class="p-3 rounded-xl bg-cream border border-stone flex justify-between"><span><b>Tier 3</b> Mega-Bundles</span><span class="font-semibold">$29–$49+ • High AOV</span></div>
            <div class="p-3 rounded-xl bg-cream border border-stone flex justify-between"><span><b>Tier 4</b> B2B Site Licenses</span><span class="font-semibold">Custom Licensing</span></div>
          </div>
          <div class="p-3 rounded-xl pill-green font-semibold text-center">Spend Freeze Trigger: CLEAR</div>
        </div>
      </div>
    </div>
  `;
}
