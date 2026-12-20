import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { EmptyState, FilterChips, KpiTile, ProgressBar, Tabs } from '../../components/ui/primitives';
import type { OsState, UiState } from '../../types/domain';

const STAGES = [
  { num: 1, name: '1. Opportunity & Triage', sub: 'Rubric >=80 • 0 Overlap', accent: 'border-t-4 border-t-stone-thumb' },
  { num: 2, name: '2. Spec & VA Brief', sub: 'Standards Crosswalk', accent: 'border-t-4 border-t-amber' },
  { num: 3, name: '3. Asset & Human Guide', sub: 'US Letter + A4', accent: 'border-t-4 border-t-amber' },
  { num: 4, name: '4. Educational QA', sub: '>=95% Decodable + Preflight', accent: 'border-t-4 border-t-terra' },
  { num: 5, name: '5. Listing & Mockups', sub: 'AEO Copy + 15s Video', accent: 'border-t-4 border-t-terra' },
  { num: 6, name: '6. Live -> Catalog Loop', sub: 'Manual Publish Only', accent: 'border-t-4 border-t-sage' },
];

export function renderCurriculumStudio(data: OsState, ui: UiState): SafeHtml {
  const totalRubric = data.rubric.reduce((s, r) => s + r.score, 0);
  const selectedUnit =
    data.curriculumUnits.find((u) => u.id === ui.selectedUnitId) ?? data.curriculumUnits[0];

  return html`
    <div class="space-y-6">
      <div class="card p-5">
        <div class="text-xs font-semibold uppercase tracking-wider text-ink-2 mb-3">Scope &amp; Sequence Coverage Map</div>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          ${data.curriculumUnits.map(
            (u) => html`
              <button type="button" data-action="select-unit" data-id="${u.id}" class="text-left p-3.5 rounded-xl border transition ${selectedUnit?.id === u.id ? 'bg-surface border-terra ring-1 ring-terra' : 'bg-cream border-stone hover:bg-surface'}">
                <div class="font-semibold text-xs">${u.title}</div>
                <div class="text-[11px] text-ink-2 mt-0.5">${u.lessons} • ${u.ccss}</div>
                <div class="mt-2 flex items-center justify-between">
                  ${SmallPill(u.status)}
                  <span class="text-[11px] font-semibold text-ink">${u.price}</span>
                </div>
              </button>
            `,
          )}
        </div>
      </div>

      ${selectedUnit
        ? html`
            <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
              <div class="xl:col-span-7 space-y-5">
                <div class="card p-5 space-y-4">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h2 class="font-editorial text-lg font-bold">Blueprint: ${selectedUnit.title} (${selectedUnit.lessons})</h2>
                      <p class="text-xs text-ink-2">US Letter + A4 • Color + Ink-Saving B&amp;W • Modeled Lift: ${selectedUnit.lift}</p>
                    </div>
                    ${Pill(selectedUnit.price, 'terra')}
                  </div>
                  <div class="space-y-2">
                    <div class="text-xs font-semibold text-ink-2">Micro-Skill Checklist (Click to toggle)</div>
                    ${data.microSkills.map(
                      (ms) => html`
                        <label class="flex items-center gap-3 p-3 rounded-xl border border-stone bg-cream cursor-pointer hover:bg-surface text-xs">
                          <input type="checkbox" data-change="toggle-ms" data-id="${ms.id}" ${ms.done ? 'checked' : ''} class="accent-sage w-4 h-4 rounded" />
                          <span class="${ms.done ? 'text-ink font-medium' : 'text-amber-ink font-medium'}">${ms.label}</span>
                        </label>
                      `,
                    )}
                  </div>
                </div>

                <div class="card p-5 space-y-2.5 text-xs">
                  <h3 class="font-editorial text-base font-bold">Format &amp; Packaging Spec</h3>
                  <div class="flex items-center justify-between p-3 rounded-xl border border-stone bg-cream">
                    <span>Dual-Format Parity: US Letter (8.5×11") + A4 required</span>
                    ${SmallPill('MANDATORY', 'green')}
                  </div>
                  <div class="flex items-center justify-between p-3 rounded-xl border border-stone bg-cream">
                    <span>SKU-level Keep / Retire triage tracked in Product Catalog</span>
                    <button type="button" data-action="goto-screen" data-value="catalog" class="text-[11px] font-semibold text-terra hover:underline">Open Catalog →</button>
                  </div>
                </div>
              </div>

              <div class="xl:col-span-5 space-y-5">
                <div class="card p-5 space-y-4">
                  <div class="flex items-baseline justify-between">
                    <h2 class="font-editorial text-lg font-bold">100-Point Opportunity Rubric</h2>
                    <span class="font-editorial text-2xl font-bold text-ink">${totalRubric}<span class="text-sm font-sans text-ink-2">/100</span></span>
                  </div>
                  <div class="space-y-3">
                    ${data.rubric.map(
                      (r) => html`
                        <div class="space-y-1">
                          <div class="flex justify-between text-xs">
                            <span class="font-medium">${r.label}</span>
                            <span class="font-semibold">${r.score} / ${r.max}</span>
                          </div>
                          <input type="range" min="0" max="${r.max}" value="${r.score}" data-input="rubric-score" data-id="${r.key}" class="w-full accent-terra cursor-pointer" />
                        </div>
                      `,
                    )}
                  </div>
                </div>

                <div class="card p-4 flex items-center justify-between gap-2 text-xs">
                  <div>
                    <div class="font-semibold text-ink">IP &amp; Clean-Room Guard</div>
                    <div class="text-[11px] text-ink-2">Specs verified against repository guardrails.</div>
                  </div>
                  <div class="flex items-center gap-2 shrink-0">
                    ${SmallPill('PASSED', 'green')}
                    <button type="button" data-action="goto-screen" data-value="memory" class="text-[11px] font-semibold text-terra hover:underline">Policy →</button>
                  </div>
                </div>
              </div>
            </div>
          `
        : EmptyState('No curriculum units configured.')}
    </div>
  `;
}

export function renderProductPipeline(data: OsState, ui: UiState): SafeHtml {
  const isStudio = ui.pipelineSubTab === 'studio';
  const items =
    ui.pipelineTierFilter === 'ALL'
      ? data.pipelineItems
      : data.pipelineItems.filter((i) => i.tier === ui.pipelineTierFilter);

  const readyCount = data.pipelineItems.filter((i) => i.stage === 5).length;
  const liveCount = data.pipelineItems.filter((i) => i.stage === 6).length;
  const totalVa = data.pipelineItems.reduce((a, i) => a + i.vaCost, 0);

  const discRows = data.discoveryCandidates.filter((c) => {
    if (ui.discoveryFilter === 'Score >=90') return c.score >= 90;
    if (ui.discoveryFilter === 'Zero Overlap') return c.zeroOverlap;
    if (ui.discoveryFilter === 'High Search') return c.searches >= 500;
    return true;
  });

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <div class="flex flex-wrap items-center gap-2">
            <h1 class="font-editorial text-2xl sm:text-3xl font-bold">Product Pipeline &amp; Curriculum Studio</h1>
            ${Pill(`${data.pipelineItems.length} In Flight`, 'terra')}
          </div>
          <p class="text-sm text-ink-2 mt-1">Unified product engine: 4-signal discovery, 6-stage launch pipeline, curriculum blueprints, and rubric scoring.</p>
        </div>
        <div class="flex flex-wrap items-center gap-2 shrink-0">
          ${Tabs(
            [
              { id: 'board', label: '1. Discovery & Pipeline' },
              { id: 'studio', label: '2. Curriculum Studio' },
            ],
            ui.pipelineSubTab,
            'set-pip-subtab',
            'terra',
          )}
          ${!isStudio
            ? html`<button type="button" data-action="open-add-pipeline-modal" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-primary">+ New Product Idea</button>`
            : html`<button type="button" data-action="open-va-brief-modal" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-primary">Generate VA Brief</button>`}
        </div>
      </div>

      ${isStudio
        ? renderCurriculumStudio(data, ui)
        : html`
            ${FilterChips(['ALL', 'Tier 1 Entry', 'Tier 2 Toolkit', 'Tier 3 Bundle'], ui.pipelineTierFilter, 'filter-pipeline')}

            <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
              ${KpiTile({ label: 'Active Pipeline SKUs', value: String(data.pipelineItems.length) })}
              ${KpiTile({ label: 'Ready for Manual Publish', value: html`<span class="text-terra">${readyCount}</span>` })}
              ${KpiTile({ label: 'Launched to Catalog Loop', value: html`<span class="text-sage">${liveCount}</span>` })}
              ${KpiTile({ label: 'Est. Pipeline VA Spend', value: html`$${totalVa} <span class="text-xs font-sans font-normal text-ink-2">/ $${data.vaBudgetCap} cap</span>` })}
            </div>

            <div class="card p-5 space-y-4 border-t-4 border-t-terra">
              <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
                <div>
                  <div class="flex flex-wrap items-center gap-2">
                    <h2 class="font-editorial text-lg font-bold">Product Discovery Engine (4-Signal Validation)</h2>
                    ${SmallPill('Filter: Comp <= 12,000 • Searches >= 40', 'green')}
                  </div>
                  <p class="text-xs text-ink-2 mt-0.5">Triangulates Customer Pain, Past Fit, Competitor Gaps, and Search Data before entering Stage 1.</p>
                </div>
                <div class="flex flex-wrap items-center gap-2 shrink-0">
                  ${FilterChips(['ALL', 'Score >=90', 'Zero Overlap', 'High Search'], ui.discoveryFilter, 'filter-discovery')}
                  <button type="button" data-action="open-add-discovery-modal" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-outline">+ Score New Opportunity</button>
                </div>
              </div>

              <div class="overflow-x-auto">
                <table class="w-full text-left text-xs">
                  <thead>
                    <tr class="border-b border-stone text-ink-2 text-[10px] uppercase tracking-wider">
                      <th class="py-2.5 pr-3">Opportunity &amp; Rubric</th>
                      <th class="py-2.5 px-2.5">1. Customer Pain</th>
                      <th class="py-2.5 px-2.5">2. Past Success Proof</th>
                      <th class="py-2.5 px-2.5">3. Competitor Intel</th>
                      <th class="py-2.5 px-2.5">4. Keyword &amp; Search</th>
                      <th class="py-2.5 pl-2.5 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-subtle">
                    ${discRows.map((c) => {
                      const passFilter = c.competition <= 12000 && (c.searches >= 40 || c.clicks >= 35);
                      return html`
                        <tr class="hover:bg-cream align-top">
                          <td class="py-3 pr-2 w-[20%]">
                            <div class="font-semibold text-ink leading-snug">${c.title}</div>
                            <div class="mt-1.5 flex flex-wrap gap-1">
                              ${SmallPill(`${c.score}/100`, passFilter ? 'green' : 'red')}
                              ${SmallPill(`$${c.price.toFixed(2)} • ${c.lift}`, 'stone')}
                              ${c.zeroOverlap ? SmallPill('0 Overlap', 'terra') : ''}
                            </div>
                          </td>
                          <td class="py-3 px-2 text-[11px] text-ink-muted w-[18%] leading-snug">${c.customerPain}</td>
                          <td class="py-3 px-2 text-[11px] text-ink-muted w-[18%] leading-snug">${c.pastSuccess}</td>
                          <td class="py-3 px-2 text-[11px] text-ink-muted w-[18%] leading-snug">${c.competitorIntel}</td>
                          <td class="py-3 px-2 w-[16%]">
                            <div class="font-mono text-[11px] font-semibold text-ink">"${c.keyword}"</div>
                            <div class="text-[11px] text-ink-2 mt-1"><b>${c.searches}</b> searches • <b>${c.clicks}</b> clicks</div>
                            <div class="text-[11px] mt-0.5 font-semibold ${c.competition <= 12000 ? 'text-sage' : 'text-crimson-ink'}">${c.competition.toLocaleString()} comp ${c.competition <= 12000 ? '✓' : '✗ (>12k)'}</div>
                          </td>
                          <td class="py-3 pl-2 text-right whitespace-nowrap w-[10%]">
                            ${c.promoted
                              ? SmallPill('In Stage 1 ✓', 'green')
                              : passFilter
                                ? html`<button type="button" data-action="promote-discovery" data-id="${c.id}" class="px-3 py-1.5 rounded-lg text-[11px] font-semibold btn-primary">+ Stage 1 →</button>`
                                : SmallPill('Excluded', 'red')}
                          </td>
                        </tr>
                      `;
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              ${STAGES.map((st) => {
                const colItems = items.filter((i) => i.stage === st.num);
                return html`
                  <div class="card ${st.accent} p-4 flex flex-col gap-3">
                    <div class="flex items-start justify-between gap-2">
                      <div>
                        <h2 class="font-semibold text-xs text-ink">${st.name}</h2>
                        <div class="text-[11px] text-ink-2">${st.sub}</div>
                      </div>
                      ${SmallPill(String(colItems.length), 'stone')}
                    </div>

                    <div class="space-y-3 flex-1">
                      ${colItems.length > 0
                        ? colItems.map((item) => {
                            const doneChecks = Object.values(item.checks).filter(Boolean).length;
                            return html`
                              <div class="p-3.5 rounded-xl border border-stone bg-cream space-y-2.5 text-xs">
                                <div class="flex items-center justify-between gap-1.5">
                                  ${SmallPill(`${item.tier} • $${item.price.toFixed(2)}`, 'stone')}
                                  ${SmallPill(`${item.rubricScore}/100`, 'green')}
                                </div>
                                <div class="font-semibold text-ink leading-snug">${item.title}</div>
                                <div class="flex items-center justify-between text-[11px] text-ink-2">
                                  <span>${item.owner}</span>
                                  <span class="font-semibold text-sage">${item.lift}</span>
                                </div>
                                <div class="space-y-1">
                                  <div class="flex justify-between text-[10px] text-ink-2">
                                    <span>Launch Gate Checklist</span>
                                    <span class="font-semibold">${doneChecks}/6 passed</span>
                                  </div>
                                  ${ProgressBar((doneChecks / 6) * 100, 'bg-sage')}
                                </div>
                                <div class="flex flex-wrap items-center justify-between gap-1.5 pt-1">
                                  <button type="button" data-action="inspect-pipeline" data-id="${item.id}" class="text-[11px] font-semibold text-terra hover:underline">Checklist</button>
                                  <div class="flex gap-1">
                                    ${item.stage > 1 ? html`<button type="button" data-action="move-pipeline" data-id="${item.id}" data-value="-1" class="px-2 py-1 rounded-md text-[10px] font-medium btn-outline">←</button>` : ''}
                                    ${item.stage < 6
                                      ? html`<button type="button" data-action="move-pipeline" data-id="${item.id}" data-value="1" class="px-2.5 py-1 rounded-md text-[10px] font-semibold btn-primary">Advance →</button>`
                                      : html`<button type="button" data-action="send-catalog" data-id="${item.id}" class="px-2.5 py-1 rounded-md text-[10px] font-semibold bg-sage text-white hover:bg-sage-hover">Track in Catalog →</button>`}
                                  </div>
                                </div>
                              </div>
                            `;
                          })
                        : EmptyState('No products in this stage')}
                    </div>
                  </div>
                `;
              })}
            </div>
          `}
    </div>
  `;
}
