import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { EmptyState, FilterChips, KpiTile, ProgressBar, Tabs } from '../../components/ui/primitives';
import type {
  DiscoveryCandidate,
  OsState,
  PipelineChecks,
  PipelineItem,
  UiState,
} from '../../types/domain';

interface StageSpec {
  num: number;
  name: string;
  sub: string;
  accent: string;
  ownerRole: string;
  objective: string;
  exitGate: string;
  deliverables: string[];
}

export const PIPELINE_STAGES: readonly StageSpec[] = [
  {
    num: 1,
    name: '1. Opportunity & Triage',
    sub: 'Rubric >=80 • 0 Overlap',
    accent: 'border-t-4 border-t-stone-thumb',
    ownerRole: 'Customer Intelligence',
    objective: 'Validate buyer pain, catalog fit, competitor gap, and keyword efficiency before committing design hours.',
    exitGate: '4-signal rubric >= 80/100 and zero SKU cannibalization confirmed.',
    deliverables: ['4-Signal Discovery Score', 'Target Persona & Pain Mapping', 'Zero-Overlap Catalog Check'],
  },
  {
    num: 2,
    name: '2. Spec & VA Brief',
    sub: 'Standards Crosswalk',
    accent: 'border-t-4 border-t-amber',
    ownerRole: 'Product Innovation',
    objective: 'Author clean-room word lists, decodable sentences, and a U.S. standards-aligned layout brief.',
    exitGate: 'Curriculum blueprint signed off with 100% original sentences and dual-format specs.',
    deliverables: ['Standards-Mapped Blueprint', 'Clean-Room Word & Sentence List', 'US Letter + A4 Layout Brief'],
  },
  {
    num: 3,
    name: '3. Asset & Human Guide',
    sub: 'US Letter + A4',
    accent: 'border-t-4 border-t-amber',
    ownerRole: 'Product Innovation',
    objective: 'Produce print-ready US Letter and A4 PDFs (color + ink-saving B&W) with a human-authored adult quick-start guide.',
    exitGate: 'All PDF variants exported and 5-minute adult coaching script attached.',
    deliverables: ['US Letter (8.5×11") Color & B&W PDFs', 'A4 (210×297mm) Color & B&W PDFs', 'Human-Authored Adult Guide'],
  },
  {
    num: 4,
    name: '4. Educational QA',
    sub: '>=95% Decodable + Preflight',
    accent: 'border-t-4 border-t-terra',
    ownerRole: 'Educational Quality Assurance',
    objective: 'Run independent Science of Reading verification, deterministic decodability (>=95%), and 300 DPI print preflight.',
    exitGate: 'Independent QA gate passed with zero print/bleed errors and >=95% decodability.',
    deliverables: ['Decodability Verification (>=95%)', 'Print Preflight Pass Certificate', 'Non-Affiliation Disclaimer Check'],
  },
  {
    num: 5,
    name: '5. Listing & Mockups',
    sub: 'AEO Copy + Static 10-Slot',
    accent: 'border-t-4 border-t-terra',
    ownerRole: 'SEO & Marketplace (Video Shelved)',
    objective: 'Stage static 10-slot gallery mockups (4:3 mobile safe zone + real interior spreads) and AEO/SEO listing copy. 15s video is optional/shelved.',
    exitGate: 'Manual Publish Pack assembled and Level 3 Owner Approval granted.',
    deliverables: ['Title, 13 Tags & AEO Description Draft', 'Static 10-Slot Gallery Mockups (4:3 Verified)', '15s Video (Optional / Shelved)'],
  },
  {
    num: 6,
    name: '6. Live -> Catalog Loop',
    sub: 'Manual Publish Only',
    accent: 'border-t-4 border-t-sage',
    ownerRole: 'Owner + SEO & Marketplace',
    objective: 'Owner publishes manually from the staged pack, then tracks 14/30-day views, orders, and OPV% in Product Catalog.',
    exitGate: 'Tracked in Product Catalog with post-deployment conversion baseline logged.',
    deliverables: ['Manual Publish Confirmation', 'Catalog Telemetry Entry', '14/30-Day OPV Lift Review'],
  },
];

const CHECK_LABELS: ReadonlyArray<[keyof PipelineChecks, string]> = [
  ['spec', 'Standards-Aligned Curriculum Spec + 0 Overlap'],
  ['pdfs', 'US Letter (8.5×11") + A4 Dual Print PDFs'],
  ['guide', 'Human-Authored Adult Quick-Start Guide'],
  ['qa', 'Educational QA (>=95% Decodability + Preflight)'],
  ['media', '10 Static Gallery Slots + Real Previews (Video Opt. / Shelved)'],
  ['legal', 'Non-Affiliation Disclaimer Embedded'],
];

function renderStageDetail(data: OsState, ui: UiState, stageNum: number): SafeHtml {
  const stage = PIPELINE_STAGES.find((s) => s.num === stageNum) ?? PIPELINE_STAGES[0];
  const stageItems = data.pipelineItems.filter((i) => i.stage === stage.num);
  const selectedItem: PipelineItem | undefined =
    stageItems.find((i) => i.id === ui.selectedPipelineItemId) ?? stageItems[0];

  const matchingAgent = selectedItem
    ? data.agents.find(
        (a) =>
          a.name.toLowerCase().includes(selectedItem.owner.toLowerCase()) ||
          selectedItem.owner.toLowerCase().includes(a.name.toLowerCase()),
      )
    : undefined;

  const relatedQueues = selectedItem
    ? data.queues.filter(
        (q) =>
          q.agent.toLowerCase().includes(selectedItem.owner.toLowerCase()) ||
          selectedItem.owner.toLowerCase().includes(q.agent.toLowerCase()),
      )
    : [];

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <button type="button" data-action="back-pipeline" class="text-xs font-semibold text-terra hover:underline mb-1">← Back to Product Pipeline</button>
          <div class="flex flex-wrap items-center gap-2.5">
            <h1 class="font-editorial text-2xl sm:text-3xl font-bold">${stage.name}</h1>
            ${Pill(`${stageItems.length} Task${stageItems.length === 1 ? '' : 's'}`, 'terra')}
            ${Pill(stage.ownerRole, 'stone')}
          </div>
          <p class="text-xs text-ink-2 mt-1">${stage.objective}</p>
        </div>
        <div class="flex flex-wrap items-center gap-1 bg-surface p-1 rounded-xl border border-stone shrink-0">
          ${PIPELINE_STAGES.map(
            (s) => html`
              <button type="button" data-action="open-stage" data-id="${s.num}" class="px-2.5 py-1.5 rounded-lg text-xs font-semibold transition ${s.num === stage.num ? 'bg-ink text-white' : 'text-ink-2 hover:bg-paper'}">S${s.num}</button>
            `,
          )}
        </div>
      </div>

      <div class="card ${stage.accent} p-5 grid grid-cols-1 lg:grid-cols-12 gap-4 text-xs">
        <div class="lg:col-span-5 space-y-1.5">
          <div class="text-[10px] font-bold uppercase tracking-wider text-ink-2">Stage Exit Gate</div>
          <div class="font-semibold text-ink leading-relaxed">${stage.exitGate}</div>
        </div>
        <div class="lg:col-span-7 space-y-1.5">
          <div class="text-[10px] font-bold uppercase tracking-wider text-ink-2">Required Stage Deliverables</div>
          <div class="flex flex-wrap gap-1.5">
            ${stage.deliverables.map((d) => SmallPill(d, 'stone'))}
          </div>
        </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div class="lg:col-span-4 space-y-3">
          <div class="flex items-center justify-between">
            <h2 class="font-editorial text-base font-bold">Tasks in Stage ${stage.num}</h2>
            ${stage.num === 1
              ? html`<button type="button" data-action="open-add-pipeline-modal" class="px-2.5 py-1 rounded-lg text-[11px] font-semibold btn-primary">+ New Task</button>`
              : ''}
          </div>
          ${stageItems.length > 0
            ? html`
                <div class="space-y-2.5">
                  ${stageItems.map((item) => {
                    const doneChecks = Object.values(item.checks).filter(Boolean).length;
                    const active = selectedItem?.id === item.id;
                    return html`
                      <button type="button" data-action="open-stage-task" data-id="${stage.num}|${item.id}" class="w-full text-left p-4 rounded-xl border transition space-y-2 ${active ? 'bg-surface border-terra ring-1 ring-terra' : 'bg-surface border-stone hover:bg-cream'}">
                        <div class="flex items-center justify-between gap-2">
                          <span class="font-mono text-[11px] text-ink-2">${item.id}</span>
                          ${SmallPill(`${item.rubricScore}/100`, 'green')}
                        </div>
                        <div class="font-semibold text-xs text-ink leading-snug">${item.title}</div>
                        <div class="flex items-center justify-between text-[11px] text-ink-2">
                          <span>${item.tier} • $${item.price.toFixed(2)}</span>
                          <span class="font-semibold text-sage">${doneChecks}/6 gates</span>
                        </div>
                        ${ProgressBar((doneChecks / 6) * 100, 'bg-sage')}
                      </button>
                    `;
                  })}
                </div>
              `
            : EmptyState(`No tasks currently in Stage ${stage.num}.`)}
        </div>

        <div class="lg:col-span-8 space-y-5">
          ${selectedItem
            ? html`
                <div class="card p-6 space-y-5">
                  <div class="flex flex-wrap items-start justify-between gap-3 pb-4 border-b border-stone">
                    <div>
                      <div class="text-xs font-semibold text-terra-ink uppercase tracking-wide">${selectedItem.id} • Stage ${selectedItem.stage} of 6</div>
                      <h2 class="font-editorial text-xl font-bold mt-1">${selectedItem.title}</h2>
                      <p class="text-xs text-ink-2 mt-1">Owner: <b>${selectedItem.owner}</b> • Tier: <b>${selectedItem.tier}</b> • Target Price: <b>$${selectedItem.price.toFixed(2)}</b></p>
                    </div>
                    <div class="flex flex-wrap gap-1.5">
                      ${Pill(`Rubric ${selectedItem.rubricScore}/100`, 'green')}
                      ${Pill(selectedItem.lift, 'terra')}
                    </div>
                  </div>

                  <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                    <div class="p-3 rounded-xl bg-cream border border-stone">
                      <div class="text-[10px] uppercase text-ink-2 font-semibold">Target Price</div>
                      <div class="font-editorial text-lg font-bold mt-0.5">$${selectedItem.price.toFixed(2)}</div>
                    </div>
                    <div class="p-3 rounded-xl bg-cream border border-stone">
                      <div class="text-[10px] uppercase text-ink-2 font-semibold">Rubric Score</div>
                      <div class="font-editorial text-lg font-bold mt-0.5 text-sage">${selectedItem.rubricScore}/100</div>
                    </div>
                    <div class="p-3 rounded-xl bg-cream border border-stone">
                      <div class="text-[10px] uppercase text-ink-2 font-semibold">VA Cost</div>
                      <div class="font-editorial text-lg font-bold mt-0.5">$${selectedItem.vaCost}</div>
                    </div>
                    <div class="p-3 rounded-xl bg-cream border border-stone">
                      <div class="text-[10px] uppercase text-ink-2 font-semibold">Checklist</div>
                      <div class="font-editorial text-lg font-bold mt-0.5">${Object.values(selectedItem.checks).filter(Boolean).length} / 6</div>
                    </div>
                  </div>

                  <div class="space-y-2.5">
                    <div class="flex items-center justify-between">
                      <h3 class="font-editorial text-base font-bold">Launch Readiness Gate Checklist</h3>
                      <span class="text-[11px] text-ink-2">Toggle deliverables as verified</span>
                    </div>
                    <div class="space-y-2 text-xs">
                      ${CHECK_LABELS.map(
                        ([key, label]) => html`
                          <label class="flex items-center gap-3 p-3 rounded-xl border border-stone bg-cream cursor-pointer hover:bg-surface">
                            <input type="checkbox" data-change="toggle-pip-check" data-id="${selectedItem.id}|${key}" ${selectedItem.checks[key] ? 'checked' : ''} class="accent-sage w-4 h-4 rounded" />
                            <span class="font-medium ${selectedItem.checks[key] ? 'text-ink' : 'text-ink-2'}">${label}</span>
                          </label>
                        `,
                      )}
                    </div>
                  </div>

                  <div class="pt-4 border-t border-stone flex flex-wrap items-center justify-between gap-3">
                    <div class="flex flex-wrap gap-2">
                      ${matchingAgent
                        ? html`<button type="button" data-action="open-agent-link" data-id="${matchingAgent.id}" class="px-3 py-2 rounded-lg text-xs font-semibold btn-outline">Open ${matchingAgent.name} Playbook →</button>`
                        : ''}
                      <button type="button" data-action="set-pip-subtab" data-value="studio" class="px-3 py-2 rounded-lg text-xs font-semibold btn-outline">Open Curriculum Studio</button>
                    </div>
                    <div class="flex flex-wrap gap-2">
                      ${selectedItem.stage > 1
                        ? html`<button type="button" data-action="move-pipeline" data-id="${selectedItem.id}" data-value="-1" class="px-3.5 py-2 rounded-lg text-xs font-medium btn-outline">← Move to Stage ${selectedItem.stage - 1}</button>`
                        : ''}
                      ${selectedItem.stage < 6
                        ? html`<button type="button" data-action="move-pipeline" data-id="${selectedItem.id}" data-value="1" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Advance to Stage ${selectedItem.stage + 1} →</button>`
                        : html`<button type="button" data-action="send-catalog" data-id="${selectedItem.id}" class="px-4 py-2 rounded-lg text-xs font-semibold bg-sage text-white hover:bg-sage-hover">Track in Product Catalog →</button>`}
                    </div>
                  </div>
                </div>

                ${relatedQueues.length > 0
                  ? html`
                      <div class="card p-5 space-y-3 text-xs">
                        <div class="flex items-center justify-between">
                          <h3 class="font-editorial text-base font-bold">Related Workforce Queue Items (${selectedItem.owner})</h3>
                          <button type="button" data-action="goto-screen" data-value="workforce" class="text-[11px] font-semibold text-terra hover:underline">Open Workforce →</button>
                        </div>
                        <div class="space-y-2">
                          ${relatedQueues.map(
                            (q) => html`
                              <div class="p-3 rounded-xl border border-stone bg-cream flex items-center justify-between gap-3">
                                <div>
                                  <div class="font-semibold text-ink">${q.title}</div>
                                  <div class="text-[11px] text-ink-2">${q.id} • Queue ${q.queue} • ${q.stage}</div>
                                </div>
                                ${SmallPill(`${q.progress}%`, 'green')}
                              </div>
                            `,
                          )}
                        </div>
                      </div>
                    `
                  : ''}
              `
            : EmptyState('Select a task on the left or switch stages above to inspect task details.')}
        </div>
      </div>
    </div>
  `;
}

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

function renderDiscoveryDetail(data: OsState, c: DiscoveryCandidate): SafeHtml {
  const passComp = c.competition <= 12000;
  const passVol = c.searches >= 40 || c.clicks >= 35;
  const passFilter = passComp && passVol;
  const ctr = c.searches > 0 ? ((c.clicks / c.searches) * 100).toFixed(1) : '0.0';
  const linkedPipelineItem = data.pipelineItems.find((p) => p.title === c.title);

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <button type="button" data-action="back-pipeline" class="text-xs font-semibold text-terra hover:underline mb-1">← Back to Product Pipeline</button>
          <div class="flex flex-wrap items-center gap-2.5">
            <h1 class="font-editorial text-2xl sm:text-3xl font-bold">${c.title}</h1>
            ${Pill(`${c.score}/100 Rubric`, passFilter ? 'green' : 'red')}
            ${Pill(passFilter ? 'Passed Hard Filters' : 'Excluded by Filter', passFilter ? 'green' : 'red')}
            ${c.zeroOverlap ? Pill('0 Catalog Overlap', 'terra') : Pill('Overlap Check Needed', 'amber')}
          </div>
          <p class="text-xs text-ink-2 mt-1">Prospective Product (${c.id}) • ${c.tier} • Target Price: <b>$${c.price.toFixed(2)}</b> • Modeled Lift: <b>${c.lift}</b></p>
        </div>
        <div class="flex flex-wrap items-center gap-1 bg-surface p-1 rounded-xl border border-stone shrink-0">
          ${data.discoveryCandidates.map(
            (d) => html`
              <button type="button" data-action="open-discovery" data-id="${d.id}" class="px-2.5 py-1.5 rounded-lg text-xs font-semibold transition ${d.id === c.id ? 'bg-ink text-white' : 'text-ink-2 hover:bg-paper'}">${d.id}</button>
            `,
          )}
        </div>
      </div>

      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        ${KpiTile({
          label: 'Target Price & Tier',
          value: `$${c.price.toFixed(2)}`,
          sub: c.tier,
        })}
        ${KpiTile({
          label: '4-Signal Score',
          value: html`<span class="${passFilter ? 'text-sage' : 'text-crimson-ink'}">${c.score} / 100</span>`,
          progress: c.score,
          progressColor: passFilter ? 'bg-sage' : 'bg-crimson',
          sub: c.lift,
        })}
        ${KpiTile({
          label: 'Monthly Searches / Clicks',
          value: `${c.searches.toLocaleString()} / ${c.clicks.toLocaleString()}`,
          sub: `Click-to-search ratio: ${ctr}%`,
        })}
        ${KpiTile({
          label: 'Marketplace Competition',
          value: html`<span class="${passComp ? 'text-sage' : 'text-crimson-ink'}">${c.competition.toLocaleString()}</span>`,
          sub: passComp ? 'Passes <= 12,000 hard limit ✓' : 'Exceeds 12,000 hard limit ✗',
        })}
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-5 text-xs">
        <div class="card p-5 space-y-2 border-t-4 border-t-terra">
          <div class="flex items-center justify-between">
            <h2 class="font-editorial text-base font-bold">1. Verified Customer Pain</h2>
            ${SmallPill('Signal 1', 'terra')}
          </div>
          <p class="text-ink-muted leading-relaxed">${c.customerPain}</p>
          <button type="button" data-action="goto-screen" data-value="personas" class="text-[11px] font-semibold text-terra hover:underline">Inspect Customer Personas →</button>
        </div>

        <div class="card p-5 space-y-2 border-t-4 border-t-sage">
          <div class="flex items-center justify-between">
            <h2 class="font-editorial text-base font-bold">2. Past Success Proof</h2>
            ${SmallPill('Signal 2', 'green')}
          </div>
          <p class="text-ink-muted leading-relaxed">${c.pastSuccess}</p>
          <button type="button" data-action="goto-screen" data-value="catalog" class="text-[11px] font-semibold text-terra hover:underline">Compare Against Live Catalog →</button>
        </div>

        <div class="card p-5 space-y-2 border-t-4 border-t-amber">
          <div class="flex items-center justify-between">
            <h2 class="font-editorial text-base font-bold">3. Competitor Gap Intel</h2>
            ${SmallPill('Signal 3', 'amber')}
          </div>
          <p class="text-ink-muted leading-relaxed">${c.competitorIntel}</p>
        </div>

        <div class="card p-5 space-y-3 border-t-4 border-t-ink">
          <div class="flex items-center justify-between">
            <h2 class="font-editorial text-base font-bold">4. Keyword &amp; Hard-Filter Check</h2>
            ${SmallPill(passFilter ? 'PASS' : 'EXCLUDED', passFilter ? 'green' : 'red')}
          </div>
          <div class="p-3 rounded-xl bg-cream border border-stone font-mono text-xs font-semibold text-ink">"${c.keyword}"</div>
          <div class="space-y-1.5">
            <div class="flex justify-between">
              <span class="text-ink-2">Competition &le; 12,000</span>
              <span class="font-semibold ${passComp ? 'text-sage' : 'text-crimson-ink'}">${c.competition.toLocaleString()} ${passComp ? '✓' : '✗'}</span>
            </div>
            <div class="flex justify-between">
              <span class="text-ink-2">Searches &ge; 40 or Clicks &ge; 35</span>
              <span class="font-semibold ${passVol ? 'text-sage' : 'text-crimson-ink'}">${c.searches} / ${c.clicks} ${passVol ? '✓' : '✗'}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="card p-5 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap gap-2">
          <button type="button" data-action="set-pip-subtab" data-value="studio" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-outline">Open Curriculum Studio</button>
          <button type="button" data-action="goto-screen" data-value="personas" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-outline">Open Personas</button>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          ${c.promoted
            ? linkedPipelineItem
              ? html`<button type="button" data-action="open-stage-task" data-id="${linkedPipelineItem.stage}|${linkedPipelineItem.id}" class="px-4 py-2 rounded-lg text-xs font-semibold bg-sage text-white hover:bg-sage-hover">Open in Stage ${linkedPipelineItem.stage} →</button>`
              : Pill('In Stage 1 Pipeline ✓', 'green')
            : passFilter
              ? html`<button type="button" data-action="promote-discovery" data-id="${c.id}" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Promote to Stage 1 Pipeline →</button>`
              : Pill('Auto-Excluded by Filter', 'red')}
        </div>
      </div>
    </div>
  `;
}

export function renderProductPipeline(data: OsState, ui: UiState): SafeHtml {
  if (ui.pipelineSubTab !== 'studio' && ui.selectedDiscoveryId) {
    const candidate = data.discoveryCandidates.find((c) => c.id === ui.selectedDiscoveryId);
    if (candidate) return renderDiscoveryDetail(data, candidate);
  }
  if (ui.pipelineSubTab !== 'studio' && ui.selectedPipelineStage !== null) {
    return renderStageDetail(data, ui, ui.selectedPipelineStage);
  }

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
          <p class="text-sm text-ink-2 mt-1">Click any prospective product, stage, or task card to open its full details, rubric evidence, and gate checklist.</p>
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
                            <button type="button" data-action="open-discovery" data-id="${c.id}" class="text-left group">
                              <div class="font-semibold text-ink group-hover:text-terra transition leading-snug">${c.title}</div>
                              <div class="text-[10px] font-semibold text-terra mt-0.5 group-hover:underline">View Product Details →</div>
                            </button>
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
              ${PIPELINE_STAGES.map((st) => {
                const colItems = items.filter((i) => i.stage === st.num);
                return html`
                  <div class="card ${st.accent} p-4 flex flex-col gap-3 hover:border-terra transition">
                    <button type="button" data-action="open-stage" data-id="${st.num}" class="w-full text-left flex items-start justify-between gap-2 group">
                      <div>
                        <h2 class="font-semibold text-xs text-ink group-hover:text-terra transition">${st.name}</h2>
                        <div class="text-[11px] text-ink-2">${st.sub}</div>
                      </div>
                      <div class="flex items-center gap-1.5 shrink-0">
                        ${SmallPill(String(colItems.length), 'stone')}
                        <span class="text-[11px] font-semibold text-terra">Open →</span>
                      </div>
                    </button>

                    <div class="space-y-3 flex-1">
                      ${colItems.length > 0
                        ? colItems.map((item) => {
                            const doneChecks = Object.values(item.checks).filter(Boolean).length;
                            return html`
                              <div class="p-3.5 rounded-xl border border-stone bg-cream space-y-2.5 text-xs hover:border-terra transition">
                                <button type="button" data-action="open-stage-task" data-id="${st.num}|${item.id}" class="w-full text-left space-y-2 group">
                                  <div class="flex items-center justify-between gap-1.5">
                                    ${SmallPill(`${item.tier} • $${item.price.toFixed(2)}`, 'stone')}
                                    ${SmallPill(`${item.rubricScore}/100`, 'green')}
                                  </div>
                                  <div class="font-semibold text-ink group-hover:text-terra transition leading-snug">${item.title}</div>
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
                                </button>
                                <div class="flex flex-wrap items-center justify-between gap-1.5 pt-1">
                                  <button type="button" data-action="open-stage-task" data-id="${st.num}|${item.id}" class="text-[11px] font-semibold text-terra hover:underline">Task Details →</button>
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
