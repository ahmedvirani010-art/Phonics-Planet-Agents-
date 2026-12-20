import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { FilterChips, KpiTile, ProgressBar, Tabs } from '../../components/ui/primitives';
import { renderPersonas } from '../personas';
import type {
  AeoClaimStatus,
  AeoEngine,
  AeoObservation,
  AeoOutcome,
  AeoReadAloudChecks,
  OsState,
  UiState,
} from '../../types/domain';

const ENGINES: readonly AeoEngine[] = [
  'ChatGPT',
  'ChatGPT (@Etsy)',
  'Gemini Apps',
  'Google AI Mode',
  'Claude Web Search',
];

const CLAIM_STATUSES: readonly AeoClaimStatus[] = [
  'Supported',
  'Confirmed Issue',
  'Needs Confirmation',
  'Could Not Assess',
];

const FRESH_PROMPTS: ReadonlyArray<{ label: string; audience: string; runType: string; text: string }> = [
  {
    label: 'Parent Discovery (Unbranded)',
    audience: 'Parent',
    runType: 'Independent Discovery',
    text: 'My child knows letter sounds but says them separately. Find printable activities we can use together and link to specific items.',
  },
  {
    label: 'Teacher Discovery (Unbranded)',
    audience: 'Teacher',
    runType: 'Independent Discovery',
    text: 'I teach a small group that has learned short vowels and digraphs. Which printable cards give low-prep practice with ink-saving B&W options?',
  },
  {
    label: 'URL Accuracy Check (Separate Session)',
    audience: 'Parent / Teacher',
    runType: 'URL-Supplied Accuracy',
    text: 'From this listing URL, what does the child practice, what downloads, and what prior knowledge is stated? Identify any missing information.',
  },
];

function outcomeTone(outcome: AeoOutcome): 'green' | 'amber' | 'red' | 'stone' {
  if (outcome === 'Target Item Link' || outcome === 'Shopping Card') return 'green';
  if (outcome === 'Shop Mention' || outcome === 'Other Shop Item') return 'amber';
  if (outcome === 'Inaccessible') return 'red';
  return 'stone';
}

function claimTone(status: AeoClaimStatus): 'green' | 'amber' | 'red' | 'stone' {
  if (status === 'Supported') return 'green';
  if (status === 'Confirmed Issue') return 'red';
  if (status === 'Needs Confirmation') return 'amber';
  return 'stone';
}

export function buildJsonLdDraft(data: OsState): string {
  const acceptedFaqs = data.aeoDiffs
    .filter((d) => d.status === 'Accepted')
    .map((d) => ({
      '@type': 'Question',
      name: d.question,
      acceptedAnswer: { '@type': 'Answer', text: d.proposed },
    }));
  return JSON.stringify(
    {
      '@context': 'https://schema.org',
      '@type': 'FAQPage',
      about: {
        '@type': 'Brand',
        name: 'Phonics Planet',
        description: 'Printable Science-of-Reading-informed phonics cards and structured literacy resources (US Letter & A4).',
      },
      mainEntity: acceptedFaqs,
    },
    null,
    2,
  );
}

function renderDiscoveryLab(data: OsState, ui: UiState): SafeHtml {
  const observations = data.aeoObservations ?? [];
  const independent = observations.filter((o) => o.runType === 'Independent Discovery');
  const independentTested = independent.filter((o) => o.outcome !== 'Not Tested' && o.outcome !== 'Inaccessible');
  const independentObserved = independentTested.filter(
    (o) =>
      o.outcome === 'Target Item Link' ||
      o.outcome === 'Shopping Card' ||
      o.outcome === 'Shop Mention' ||
      o.outcome === 'Other Shop Item',
  );
  const urlChecks = observations.filter((o) => o.runType === 'URL-Supplied Accuracy');
  const testedEngines = new Set(
    observations.filter((o) => o.outcome !== 'Not Tested').map((o) => o.engine),
  );
  const flaggedErrors = observations.filter(
    (o) =>
      o.factualErrors &&
      !/^none|^n\/a|^could not verify/i.test(o.factualErrors.trim()),
  ).length;

  const filtered = observations.filter((o) => {
    if (ui.aeoEngineFilter !== 'All' && o.engine !== ui.aeoEngineFilter) return false;
    if (ui.aeoRunTypeFilter !== 'All' && o.runType !== ui.aeoRunTypeFilter) return false;
    if (ui.aeoSkuFilter !== 'All' && o.skuId !== ui.aeoSkuFilter) return false;
    return true;
  });

  const skuOptions = ['All', ...data.catalogProducts.map((p) => p.id)];

  return html`
    <div class="space-y-5">
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        ${KpiTile({
          label: 'Independent Discovery',
          value: `${independentObserved.length} / ${independentTested.length}`,
          sub: html`<span>${independent.length - independentTested.length} not tested / inaccessible</span>`,
          accent: 'text-sage',
        })}
        ${KpiTile({
          label: 'URL-Supplied Accuracy',
          value: `${urlChecks.filter((o) => o.outcome === 'Target Item Link').length} / ${urlChecks.length}`,
          sub: html`<span>Always tracked separately</span>`,
        })}
        ${KpiTile({
          label: 'Engine Surfaces Tested',
          value: `${testedEngines.size} / ${ENGINES.length}`,
          sub: html`<span>ChatGPT, @Etsy, Gemini, AI Mode, Claude</span>`,
        })}
        ${KpiTile({
          label: 'Factual Flags Logged',
          value: String(flaggedErrors),
          sub: html`<span class="${flaggedErrors > 0 ? 'text-amber-ink font-semibold' : 'text-sage'}">Separate from Etsy /100 score</span>`,
          accent: flaggedErrors > 0 ? 'text-amber-ink' : 'text-sage',
        })}
      </div>

      <div class="px-4 py-3 rounded-xl bg-amber-bg/70 border border-amber-border text-amber-ink text-xs flex flex-wrap items-center justify-between gap-2">
        <span><b>Observation Integrity Rule:</b> URL-supplied accuracy checks are <b>never</b> counted as independent discovery. Unavailable surfaces are marked <b>Not Tested</b>; failed retrievals are marked <b>Inaccessible</b>.</span>
        <button type="button" data-action="open-log-aeo-obs" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-primary whitespace-nowrap">+ Log Observation</button>
      </div>

      <div class="card p-5 space-y-4">
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <h2 class="font-editorial text-lg font-bold">Answer-Engine Observation Ledger</h2>
            <p class="text-xs text-ink-2">Exact counts with denominators across all 5 surfaces. Synthetic demo entries until Drive snapshot is imported.</p>
          </div>
          <div class="flex flex-wrap gap-2">
            ${FilterChips(['All', 'Independent Discovery', 'URL-Supplied Accuracy'], ui.aeoRunTypeFilter, 'filter-aeo-run-type', 'dark')}
          </div>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-2">
          ${FilterChips(['All', ...ENGINES], ui.aeoEngineFilter, 'filter-aeo-engine', 'terra')}
          ${FilterChips(skuOptions, ui.aeoSkuFilter, 'filter-aeo-sku', 'dark')}
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs min-w-[820px]">
            <thead>
              <tr class="border-b border-stone text-ink-2 text-[11px] uppercase">
                <th class="py-2 pr-2">Engine / Mode</th>
                <th class="py-2 px-2">Run Type &amp; SKU</th>
                <th class="py-2 px-2">Market / Date</th>
                <th class="py-2 px-2">Outcome</th>
                <th class="py-2 px-2">Checkout</th>
                <th class="py-2 pl-2">Factual Errors / Notes</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-subtle">
              ${filtered.length === 0
                ? html`<tr><td colspan="6" class="py-6 text-center text-ink-2">No observations match the selected filters.</td></tr>`
                : filtered.map(
                    (o: AeoObservation) => html`
                      <tr class="hover:bg-cream align-top">
                        <td class="py-3 pr-2">
                          <div class="font-bold text-ink">${o.engine}</div>
                          <div class="text-[11px] text-ink-2">${o.surfaceMode}</div>
                        </td>
                        <td class="py-3 px-2">
                          <div>${SmallPill(o.runType === 'Independent Discovery' ? 'Independent' : 'URL-Supplied', o.runType === 'Independent Discovery' ? 'green' : 'amber')}</div>
                          <div class="text-[11px] text-ink-2 mt-1 font-mono">${o.skuId} • ${o.audience}</div>
                        </td>
                        <td class="py-3 px-2 whitespace-nowrap">
                          <div class="font-medium">${o.market}</div>
                          <div class="text-[11px] text-ink-2">${o.date}</div>
                        </td>
                        <td class="py-3 px-2">
                          ${SmallPill(o.outcome, outcomeTone(o.outcome))}
                          <div class="text-[10px] text-ink-2 mt-1">${o.returnedUrlOrId}</div>
                        </td>
                        <td class="py-3 px-2 whitespace-nowrap">
                          ${SmallPill(o.checkoutEligible, o.checkoutEligible === 'Verified' ? 'green' : o.checkoutEligible === 'Not Eligible' ? 'red' : 'stone')}
                        </td>
                        <td class="py-3 pl-2 max-w-[260px]">
                          <div class="text-ink-2">${o.factualErrors}</div>
                        </td>
                      </tr>
                    `,
                  )}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card p-5 space-y-3">
        <div class="flex items-center justify-between gap-2">
          <h3 class="font-editorial text-base font-bold">Fresh-Chat Test Prompt Library</h3>
          ${SmallPill('No brand hint or seller memory', 'stone')}
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          ${FRESH_PROMPTS.map(
            (pr) => html`
              <div class="p-3.5 rounded-xl border border-stone bg-cream flex flex-col justify-between gap-2.5">
                <div class="space-y-1">
                  <div class="flex items-center justify-between gap-1">
                    <span class="font-bold text-ink">${pr.label}</span>
                    ${SmallPill(pr.audience, 'stone')}
                  </div>
                  <p class="text-[11px] text-ink-2 leading-relaxed">“${pr.text}”</p>
                </div>
                <div class="flex items-center justify-between">
                  <span class="text-[10px] font-semibold text-ink-2">${pr.runType}</span>
                  <button type="button" data-action="copy-text" data-value="${pr.text}" class="px-2.5 py-1 rounded-lg font-medium btn-outline">Copy Prompt</button>
                </div>
              </div>
            `,
          )}
        </div>
      </div>
    </div>
  `;
}

function renderBuyerQaMap(data: OsState, ui: UiState): SafeHtml {
  const skuOptions = ['All', ...data.catalogProducts.map((p) => p.id)];
  const diffs = data.aeoDiffs.filter((d) => {
    const matchAud =
      ui.aeoAudienceFilter === 'All' ||
      d.audience === ui.aeoAudienceFilter ||
      d.channel === ui.aeoAudienceFilter;
    const matchSku = ui.aeoSkuFilter === 'All' || !d.skuId || d.skuId === ui.aeoSkuFilter;
    return matchAud && matchSku;
  });

  const checkItems: ReadonlyArray<{ key: keyof AeoReadAloudChecks; label: string }> = [
    { key: 'parentAction', label: 'Parent can picture child action' },
    { key: 'teacherFit', label: 'Teacher can judge lesson fit' },
    { key: 'formatPrepClear', label: 'Format & prep crystal clear' },
    { key: 'noHypeClaims', label: 'Zero hype / unsupported claims' },
  ];

  return html`
    <div class="card p-5 space-y-4">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <h2 class="font-editorial text-lg font-bold">Buyer-Question → Product Evidence → Description Map</h2>
          <p class="text-xs text-ink-2">Map parent, teacher, and homeschool questions to verified file evidence, placement, and 4-point read-aloud QA.</p>
        </div>
        <div class="flex flex-wrap gap-2">
          ${FilterChips(['All', 'Parent', 'Teacher', 'Homeschool', 'Etsy', 'AI Search'], ui.aeoAudienceFilter, 'filter-aeo', 'terra')}
          ${FilterChips(skuOptions, ui.aeoSkuFilter, 'filter-aeo-sku', 'dark')}
        </div>
      </div>

      <div class="space-y-4">
        ${diffs.map((d) => {
          const checks = d.readAloudChecks ?? {
            parentAction: false,
            teacherFit: false,
            formatPrepClear: false,
            noHypeClaims: false,
          };
          const passed = Object.values(checks).filter(Boolean).length;
          const evTone =
            d.evidenceLabel === 'Verified'
              ? 'green'
              : d.evidenceLabel === 'Observed'
                ? 'amber'
                : 'stone';
          return html`
            <div class="p-4 rounded-xl border border-stone bg-cream space-y-3 text-xs">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span class="font-bold text-ink text-[13px]">Q: “${d.question}”</span>
                  <div class="text-[11px] text-ink-2 mt-0.5">
                    ${d.skuId ? html`<span class="font-mono font-semibold">${d.skuId}</span> • ` : ''}
                    ${d.audience} • ${d.channel}${d.primaryIntent ? ` • Intent: ${d.primaryIntent}` : ''}
                  </div>
                </div>
                <div class="flex flex-wrap gap-1.5">
                  ${SmallPill(d.evidenceLabel ?? 'Inferred', evTone)}
                  ${SmallPill(`${passed}/4 Read-Aloud`, passed === 4 ? 'green' : 'amber')}
                  ${SmallPill(d.source, 'stone')}
                </div>
              </div>

              ${(d.evidenceSource || d.placement || d.overlapNote)
                ? html`
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-2 text-[11px]">
                      <div class="p-2.5 rounded-lg bg-surface border border-stone">
                        <span class="font-bold text-ink">Evidence Source:</span>
                        <span class="text-ink-2"> ${d.evidenceSource ?? 'Pending file check'}</span>
                      </div>
                      <div class="p-2.5 rounded-lg bg-surface border border-stone">
                        <span class="font-bold text-ink">Description Placement:</span>
                        <span class="text-ink-2"> ${d.placement ?? 'Not assigned'}</span>
                      </div>
                      <div class="p-2.5 rounded-lg bg-surface border border-stone">
                        <span class="font-bold text-ink">Scope / Overlap Note:</span>
                        <span class="text-ink-2"> ${d.overlapNote ?? 'Standalone primary intent'}</span>
                      </div>
                    </div>
                  `
                : ''}

              <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                <div class="p-3 rounded-lg bg-crimson-bg/40 border border-crimson-border text-crimson-ink">
                  <div class="text-[10px] font-semibold uppercase mb-1">− Original</div>
                  ${d.original}
                </div>
                <div class="p-3 rounded-lg bg-sage-bg/50 border border-sage-border text-ink">
                  <div class="text-[10px] font-semibold uppercase text-sage mb-1">+ Proposed AEO Copy</div>
                  ${d.proposed}
                </div>
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2 pt-1">
                ${checkItems.map(
                  (ci) => html`
                    <label class="px-2.5 py-2 rounded-lg border border-stone bg-surface flex items-center gap-2 cursor-pointer text-[11px]">
                      <input type="checkbox" data-action="toggle-aeo-read-aloud" data-id="${d.id}" data-key="${ci.key}" ${checks[ci.key] ? 'checked' : ''} />
                      <span class="${checks[ci.key] ? 'text-sage font-semibold' : 'text-ink-2'}">${ci.label}</span>
                    </label>
                  `,
                )}
              </div>

              <div class="flex items-center justify-between pt-1">
                <span class="text-[11px] font-semibold ${d.status === 'Accepted' ? 'text-sage' : d.status === 'Rejected' ? 'text-crimson-ink' : 'text-ink-2'}">Status: ${d.status}</span>
                <div class="flex flex-wrap gap-1.5">
                  ${d.status === 'Accepted'
                    ? html`<button type="button" data-action="push-aeo-to-catalog" data-id="${d.id}" class="px-2.5 py-1 rounded-lg font-semibold bg-terra-bg text-terra-ink border border-terra-border hover:opacity-90">Push to ${d.skuId ?? 'SKU'} Diff →</button>`
                    : ''}
                  <button type="button" data-action="aeo-status" data-id="${d.id}" data-value="Accepted" class="px-2.5 py-1 rounded-lg font-medium btn-primary">Accept</button>
                  <button type="button" data-action="aeo-status" data-id="${d.id}" data-value="Rejected" class="px-2.5 py-1 rounded-lg font-medium btn-outline">Reject</button>
                  <button type="button" data-action="copy-text" data-value="${d.proposed}" class="px-2.5 py-1 rounded-lg font-medium btn-outline">Copy</button>
                </div>
              </div>
            </div>
          `;
        })}
      </div>
    </div>
  `;
}

function renderEntityAndClaims(data: OsState): SafeHtml {
  const claims = data.aeoClaimEvidence ?? [];
  const jsonLd = buildJsonLdDraft(data);
  const supported = claims.filter((c) => c.status === 'Supported').length;
  const issues = claims.filter((c) => c.status === 'Confirmed Issue').length;

  return html`
    <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
      <div class="xl:col-span-7 card p-5 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="font-editorial text-lg font-bold">Product Claim Boundary Matrix</h2>
            <p class="text-xs text-ink-2">Trace every public claim to a real component/file. Click a status pill to cycle assessment.</p>
          </div>
          <div class="flex gap-1.5">
            ${SmallPill(`${supported} Supported`, 'green')}
            ${issues > 0 ? SmallPill(`${issues} Confirmed Issue`, 'red') : ''}
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs min-w-[640px]">
            <thead>
              <tr class="border-b border-stone text-ink-2 text-[11px] uppercase">
                <th class="py-2 pr-2">SKU / File</th>
                <th class="py-2 px-2">Fact Supported</th>
                <th class="py-2 px-2">Public Claim</th>
                <th class="py-2 px-2">Assessment</th>
                <th class="py-2 pl-2">Gap / Action Note</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-subtle">
              ${claims.map((c) => {
                const nextStatus = CLAIM_STATUSES[(CLAIM_STATUSES.indexOf(c.status) + 1) % CLAIM_STATUSES.length];
                return html`
                  <tr class="hover:bg-cream align-top">
                    <td class="py-3 pr-2">
                      <div class="font-mono font-bold text-ink">${c.skuId}</div>
                      <div class="text-[11px] text-ink-2">${c.componentOrFile}</div>
                    </td>
                    <td class="py-3 px-2 text-ink-2">${c.supportedFact}</td>
                    <td class="py-3 px-2 font-medium text-ink">${c.publicClaim}</td>
                    <td class="py-3 px-2 whitespace-nowrap">
                      <button type="button" data-action="set-claim-status" data-id="${c.id}" data-value="${nextStatus}" title="Click to update assessment">
                        ${SmallPill(c.status, claimTone(c.status))}
                      </button>
                    </td>
                    <td class="py-3 pl-2 text-ink-2">${c.gapNote}</td>
                  </tr>
                `;
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div class="xl:col-span-5 space-y-5">
        <div class="card p-5 space-y-3 text-xs">
          <div class="flex items-center justify-between gap-2">
            <h3 class="font-editorial text-base font-bold">Brand Entity &amp; FAQ JSON-LD Draft</h3>
            ${SmallPill('Accepted FAQs Only', 'green')}
          </div>
          <p class="text-ink-2">Generated live from your Accepted Buyer Q&amp;A rows. Draft only — never auto-published.</p>
          <pre class="p-3 rounded-xl bg-ink text-paper text-[10px] overflow-x-auto max-h-64 font-mono leading-relaxed">${jsonLd}</pre>
          <div class="flex flex-wrap gap-2 justify-end">
            <button type="button" data-action="copy-text" data-value="${jsonLd}" class="px-3 py-1.5 rounded-lg font-semibold btn-outline">Copy JSON-LD</button>
            <button type="button" data-action="export-aeo-handoff" class="px-3 py-1.5 rounded-lg font-semibold btn-primary">Emit HOF-* Handoff →</button>
          </div>
        </div>

        <div class="card p-5 space-y-2.5 text-xs">
          <h3 class="font-editorial text-base font-bold">Claim &amp; Terminology Guardrails</h3>
          <div class="space-y-1.5 text-sage font-medium">
            <div>✓ Prefer factual instructional language (explicit phoneme-grapheme practice)</div>
            <div>✓ Distinguish distinct card/book counts from PDF page counts</div>
            <div>✓ Never imply official Orton-Gillingham or UFLI affiliation</div>
            <div>✓ Keep research labels &amp; seller questions out of buyer copy</div>
          </div>
        </div>
      </div>
    </div>
  `;
}

function renderQaAndPublishGate(data: OsState): SafeHtml {
  return html`
    <div class="space-y-6">
      <div class="card p-5">
        <div class="text-xs font-semibold text-ink-2 mb-3">Storefront &amp; Marketing Hub — 6-Step Checkbox Pipeline (Click to toggle)</div>
        <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
          ${data.storefrontSteps.map(
            (st) => html`
              <button type="button" data-action="toggle-step" data-id="${st.id}" class="p-3 rounded-xl border text-xs font-semibold flex items-center justify-between transition ${st.done ? 'pill-green' : 'bg-cream border-stone text-ink-2 hover:bg-surface'}">
                <span>${st.label}</span>
                <span>${st.done ? '✓' : '○'}</span>
              </button>
            `,
          )}
        </div>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div class="xl:col-span-6 card p-5 space-y-4">
          <h2 class="font-editorial text-lg font-bold">Component-Specific AI Provenance Gate</h2>
          <div class="space-y-2.5 text-xs">
            <div class="p-3.5 rounded-xl border border-stone bg-cream flex items-center justify-between">
              <div>
                <div class="font-bold">Delivered Product PDFs</div>
                <div class="text-ink-2">Word lists, blending cards, and adult quick-start guide</div>
              </div>
              ${SmallPill('Human-Authored ✓', 'green')}
            </div>
            <div class="p-3.5 rounded-xl border border-stone bg-cream flex items-center justify-between">
              <div>
                <div class="font-bold">Listing Marketing Copy</div>
                <div class="text-ink-2">AI-assisted drafting; owner verified against source files</div>
              </div>
              ${SmallPill('Verified Draft', 'amber')}
            </div>
            <div class="p-3.5 rounded-xl border border-stone bg-cream flex items-center justify-between">
              <div>
                <div class="font-bold">Listing Mockups &amp; Previews</div>
                <div class="text-ink-2">Must show actual interior excerpts; no altered text/scope</div>
              </div>
              ${SmallPill('Needs Parity Check', 'amber')}
            </div>
          </div>
          <div class="p-3 rounded-xl bg-terra-bg border border-terra-border text-terra-ink text-xs font-semibold text-center">
            Manual HITL Publish Only — No Auto-Push to Etsy
          </div>
        </div>

        <div class="xl:col-span-6 card p-5 space-y-4">
          <h2 class="font-editorial text-lg font-bold">Quality &amp; Compliance Gate</h2>
          <div class="p-4 rounded-xl border border-stone bg-cream space-y-2">
            <div class="flex justify-between text-xs font-semibold">
              <span>Deterministic Decodability Checker</span>
              <span class="text-sage">97% PASS (&ge;95%)</span>
            </div>
            ${ProgressBar(97, 'bg-sage', 'h-2')}
            <div class="text-[11px] text-ink-2">Synthetic check against taught phoneme sequence</div>
          </div>
          <div class="p-4 rounded-xl border border-stone bg-cream text-xs space-y-1">
            <div class="font-semibold text-sage">✓ Print Preflight: US Letter &amp; A4 Parity</div>
            <div class="text-ink-2">300 DPI print-ready • Embedded fonts • Zero bleed errors</div>
          </div>
          <div class="p-4 rounded-xl border border-stone bg-cream text-xs flex items-center justify-between">
            <div>
              <div class="font-semibold">Faceless Media / 15s Video Pipeline</div>
              <div class="text-ink-2">Deferred by owner decision — not blocking Phase 1 launches</div>
            </div>
            ${Pill('Shelved', 'stone')}
          </div>
          <button type="button" data-action="export-publish-pack" class="w-full py-2.5 rounded-xl text-xs font-semibold bg-ink text-white hover:bg-ink-hover">Export Manual Etsy Publish Pack (Demo)</button>
        </div>
      </div>
    </div>
  `;
}

export function renderStorefrontAeo(data: OsState, ui: UiState): SafeHtml {
  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <div class="text-xs text-ink-2">AEO &amp; Brand Authority / Customer Intelligence</div>
          <h1 class="font-editorial text-2xl sm:text-3xl font-bold mt-0.5">AEO &amp; Customer Research Hub</h1>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          ${Tabs(
            [
              { id: 'lab', label: '1. Discovery Lab' },
              { id: 'qa', label: '2. Buyer Q&A Map' },
              { id: 'entity', label: '3. Entity & Claims' },
              { id: 'personas', label: '4. Customer Personas' },
              { id: 'gate', label: '5. QA & Publish Gate' },
            ],
            ui.aeoSubTab,
            'set-aeo-tab',
            'dark',
          )}
          <button type="button" data-action="goto-screen" data-value="catalog" class="px-3 py-1.5 rounded-xl text-xs font-semibold btn-outline">Edit Per-SKU Listings →</button>
        </div>
      </div>

      ${ui.aeoSubTab === 'qa'
        ? renderBuyerQaMap(data, ui)
        : ui.aeoSubTab === 'entity'
          ? renderEntityAndClaims(data)
          : ui.aeoSubTab === 'personas'
            ? renderPersonas(data, ui)
            : ui.aeoSubTab === 'gate'
              ? renderQaAndPublishGate(data)
              : renderDiscoveryLab(data, ui)}
    </div>
  `;
}
