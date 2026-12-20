import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { FilterChips, KpiTile, Tabs } from '../../components/ui/primitives';
import type { CatalogProduct, ListingDiff, OsState, UiState } from '../../types/domain';

const LISTING_TABS: readonly ListingDiff['tab'][] = [
  'Title',
  '13 Tags',
  'Description',
  'Gallery & Alt Text',
];

export function renderListingDiffPanel(data: OsState, ui: UiState): SafeHtml {
  const rows = data.listingDiffs.filter((r) => r.tab === ui.listingReviewTab);
  const earned = data.listingDiffs
    .filter((r) => r.status === 'Accepted')
    .reduce((s, r) => s + r.points, 0);
  const currentScore = Math.min(100, 76 + earned);
  const isDeep = ui.listingReviewMode === 'Deep Research';
  const acceptedCount = data.listingDiffs.filter((r) => r.status === 'Accepted').length;
  const totalCount = data.listingDiffs.length;

  const rationaleFor = (r: ListingDiff): string => {
    if (r.tab === 'Title') {
      return 'Etsy mobile search truncates titles near 40 characters; front-loading the core phonics keyword and format parity improves tap-through rate.';
    }
    if (r.tab === '13 Tags') {
      return 'Misspelled or low-intent tag slots waste indexing capacity. Replacing them with exact buyer queries captures higher-intent searches.';
    }
    if (r.tab === 'Description') {
      return 'Both human skimmers and AI answer engines (AEO) extract the opening 150 characters for age range, prerequisites, and included formats.';
    }
    return 'Descriptive alt text aligned to the 4:3 mobile crop supports accessibility, image search indexing, and clear product expectations.';
  };

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <h2 class="font-editorial text-lg font-bold">Granular Listing Diff &amp; 10-Slot Crop Editor</h2>
          <p class="text-xs text-ink-2">${isDeep
            ? 'Deep Research mode: showing search/AEO rationale, character-length checks, and slot-level audit notes.'
            : 'Quick Review mode: streamlined before/after diffs for fast Owner HITL approval.'}</p>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          ${Tabs(
            [
              { id: 'Quick Review', label: 'Quick Review' },
              { id: 'Deep Research', label: 'Deep Research' },
            ],
            ui.listingReviewMode,
            'set-review-mode',
            'dark',
          )}
          ${Pill(`Optimizer v4.0: ${currentScore}/100`, 'green')}
          <button type="button" data-action="preview-draft" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-outline">Preview Combined Draft</button>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div class="card p-4 space-y-1">
          <div class="flex justify-between items-center">
            <span class="font-bold">1. Fix Mobile Crop on Slot 1</span>
            ${SmallPill('High Impact', 'amber')}
          </div>
          <p class="text-ink-2">4:3 mobile search crop clips card headline on flagship listing.</p>
        </div>
        <div class="card p-4 space-y-1">
          <div class="flex justify-between items-center">
            <span class="font-bold">2. Replace Misspelled Tags</span>
            ${SmallPill('Critical', 'red')}
          </div>
          <p class="text-ink-2">Audit all 13 tags for typos, zero-search terms, and banned trademarks.</p>
        </div>
        <div class="card p-4 space-y-1">
          <div class="flex justify-between items-center">
            <span class="font-bold">3. Add Prerequisite Hook</span>
            ${SmallPill('AEO Verified', 'green')}
          </div>
          <p class="text-ink-2">State ages 4–6 &amp; single-letter-sound prerequisite in opening 150 chars.</p>
        </div>
      </div>

      ${isDeep
        ? html`
            <div class="card p-4 border-l-4 border-l-ink bg-cream grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
              <div>
                <div class="text-[10px] font-bold uppercase text-ink-2">Accepted Progress</div>
                <div class="font-bold text-ink mt-0.5">${acceptedCount} / ${totalCount} edits accepted (+${earned} pts)</div>
              </div>
              <div>
                <div class="text-[10px] font-bold uppercase text-ink-2">Active Tab Scope</div>
                <div class="font-bold text-ink mt-0.5">${ui.listingReviewTab} (${rows.length} diff${rows.length === 1 ? '' : 's'})</div>
              </div>
              <div>
                <div class="text-[10px] font-bold uppercase text-ink-2">Target Query Alignment</div>
                <div class="font-bold text-sage mt-0.5">Phonics / SoR / US Letter + A4</div>
              </div>
              <div>
                <div class="text-[10px] font-bold uppercase text-ink-2">Evidence Basis</div>
                <div class="font-bold text-amber-ink mt-0.5">Audit &amp; AEO Checklist (Synthetic)</div>
              </div>
            </div>
          `
        : ''}

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div class="xl:col-span-8 card p-5 space-y-4">
          <div class="flex flex-wrap gap-2 border-b border-stone pb-3">
            ${LISTING_TABS.map(
              (t) => html`
                <button type="button" data-action="set-listing-tab" data-value="${t}" class="px-3 py-1.5 rounded-lg text-xs font-semibold ${ui.listingReviewTab === t ? 'bg-terra-bg text-terra-ink' : 'text-ink-2 hover:bg-paper'}">${t}</button>
              `,
            )}
          </div>
          <div class="space-y-3">
            ${rows.map(
              (r) => html`
                <div class="p-4 rounded-xl border border-stone bg-cream space-y-2.5 text-xs">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <span class="font-bold">${r.field}</span>
                    <div class="flex gap-1.5">
                      ${SmallPill(`${r.badge} (+${r.points} pts)`)}
                      ${SmallPill(r.source, 'stone')}
                    </div>
                  </div>
                  <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                    <div class="p-3 rounded-lg bg-crimson-bg/50 border border-crimson-border text-crimson-ink">
                      <div class="text-[10px] font-semibold uppercase mb-1">− Original</div>
                      ${r.original}
                    </div>
                    <div class="p-3 rounded-lg bg-sage-bg/60 border border-sage-border text-ink">
                      <div class="text-[10px] font-semibold uppercase text-sage mb-1">+ Proposed</div>
                      ${r.proposed}
                    </div>
                  </div>
                  ${isDeep
                    ? html`
                        <div class="p-3 rounded-lg bg-surface border border-stone space-y-1.5 text-[11px]">
                          <div class="flex flex-wrap justify-between gap-2 text-ink-2">
                            <span><b class="text-ink">Evidence &amp; Rationale:</b> ${r.source} recommendation</span>
                            <span class="font-mono">Length: ${r.original.length} → ${r.proposed.length} chars • Impact: +${r.points} pts</span>
                          </div>
                          <p class="text-ink-2 leading-relaxed">${rationaleFor(r)}</p>
                        </div>
                      `
                    : ''}
                  <div class="flex items-center justify-between pt-1">
                    <span class="font-semibold ${r.status === 'Accepted' ? 'text-sage' : r.status === 'Rejected' ? 'text-crimson-ink' : 'text-ink-2'}">${r.status}</span>
                    <div class="flex gap-1.5">
                      <button type="button" data-action="ld-status" data-id="${r.id}" data-value="Accepted" class="px-3 py-1 rounded-lg font-medium btn-primary">Accept</button>
                      <button type="button" data-action="ld-status" data-id="${r.id}" data-value="Rejected" class="px-3 py-1 rounded-lg font-medium btn-outline">Reject</button>
                      <button type="button" data-action="copy-text" data-value="${r.proposed}" class="px-3 py-1 rounded-lg font-medium btn-outline">Copy</button>
                    </div>
                  </div>
                </div>
              `,
            )}
          </div>
        </div>

        <div class="xl:col-span-4 space-y-5">
          <div class="card p-5 space-y-3">
            <h3 class="font-editorial text-base font-bold">Gallery &amp; Mobile Crop Audit (10 Slots)</h3>
            <div class="grid grid-cols-5 gap-2 text-center text-[10px] font-semibold">
              <div class="p-2 rounded-lg pill-amber">Slot 1<br/>Crop!</div>
              <div class="p-2 rounded-lg pill-green">Slot 2<br/>OK</div>
              <div class="p-2 rounded-lg pill-green">Slot 3<br/>OK</div>
              <div class="p-2 rounded-lg pill-green">Slot 4<br/>OK</div>
              <div class="p-2 rounded-lg pill-green">Slot 5<br/>OK</div>
              <div class="p-2 rounded-lg pill-green">Slot 6<br/>OK</div>
              <div class="p-2 rounded-lg pill-green">Slot 7<br/>OK</div>
              <div class="p-2 rounded-lg pill-green">Slot 8<br/>OK</div>
              <div class="p-2 rounded-lg pill-terra">Slot 9<br/>Upsell</div>
              <div class="p-2 rounded-lg pill-stone">Slot 10<br/>Opt. / Shelved</div>
            </div>
            ${isDeep
              ? html`
                  <div class="pt-2 border-t border-stone space-y-1.5 text-[11px] text-ink-2">
                    <div><b class="text-amber-ink">Slot 1 (Crop!):</b> Keep headline inside 4:3 mobile safe zone.</div>
                    <div><b class="text-sage">Slots 2–8 (OK):</b> Interior spread, dot-and-arrow cue, US Letter/A4 parity.</div>
                    <div><b class="text-terra-ink">Slot 9 (Upsell):</b> Cross-sell unit bundle ladder.</div>
                    <div><b class="text-ink-2">Slot 10 (Opt. / Shelved):</b> Faceless video deferred — static 10-slot pack active.</div>
                  </div>
                `
              : ''}
          </div>

          <div class="card p-5 space-y-2.5 text-xs">
            <h3 class="font-editorial text-base font-bold">Compliance &amp; Evidence Gate</h3>
            <div class="text-sage space-y-1.5 font-medium">
              <div>✓ UFLI Non-Affiliation Disclaimer Embedded</div>
              <div>✓ Oct 22 Human-Authored Guide Verified</div>
              <div>✓ Transparent AI Disclosure Checked</div>
            </div>
            <div class="mt-3 p-3 rounded-xl pill-terra font-semibold text-center">
              Manual HITL Publish Only — No Auto-Push to Etsy
            </div>
          </div>
        </div>
      </div>
    </div>
  `;
}

function renderCatalogDetail(p: CatalogProduct, data: OsState, ui: UiState): SafeHtml {
  const baseOpv = p.views > 0 ? (p.orders / p.views) * 100 : 0;
  const postOpv = p.postViews > 0 ? (p.postOrders / p.postViews) * 100 : 0;
  const opvDelta = postOpv - baseOpv;
  const relLift = baseOpv > 0 ? (opvDelta / baseOpv) * 100 : 0;
  const postNetRev = p.postOrders * p.price * (1 - p.feeDrag / 100);
  const revDelta = postNetRev - p.netRev;
  const isDeployed = p.workflowStatus === 'Deployed';
  const isApproved = p.workflowStatus === 'Approved' || isDeployed;

  const verdict =
    opvDelta >= 0.5
      ? { label: 'Proven Lift — Scale & Promote', tone: 'green' as const }
      : opvDelta > -0.2
        ? { label: 'Flat Conversion — Iterate Hook', tone: 'amber' as const }
        : { label: 'Conversion Drop — Consider Rollback', tone: 'red' as const };

  return html`
    <div class="space-y-6">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <button type="button" data-action="back-catalog" class="text-xs font-semibold text-terra hover:underline mb-1">← Back to Product Catalog</button>
          <div class="flex flex-wrap items-center gap-2.5">
            <h1 class="font-editorial text-2xl font-bold">${p.title}</h1>
            ${Pill(`${p.id} • $${p.price.toFixed(2)}`, 'stone')}
            ${Pill(p.workflowStatus, isDeployed ? 'green' : isApproved ? 'terra' : 'amber')}
          </div>
          <p class="text-xs text-ink-2 mt-1">${p.format} • Baseline: <b>${baseOpv.toFixed(2)}% OPV</b> (${p.orders} orders / ${p.views} views) • Scope: <b>${p.changeType}</b></p>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          ${Tabs(
            [
              { id: 'triage', label: '1. Action Plan & Lift' },
              { id: 'diff', label: '2. Listing Diff & 10-Slot Crop' },
            ],
            ui.catalogDetailTab,
            'set-catalog-detail-tab',
            'dark',
          )}
          <button type="button" data-action="goto-screen" data-value="memory" class="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold pill-green hover:opacity-90">✓ Compliance Passed →</button>
        </div>
      </div>

      ${ui.catalogDetailTab === 'diff'
        ? renderListingDiffPanel(data, ui)
        : html`
            <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">
              <div class="card p-5 space-y-4">
                <div class="flex items-center justify-between">
                  <h2 class="font-editorial text-lg font-bold">1A. Visual &amp; Mockup Improvements</h2>
                  ${Pill('Visual Audit', 'terra')}
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  <div class="p-3.5 rounded-xl border border-crimson-border bg-crimson-bg/40 space-y-2">
                    <div class="text-[10px] font-bold uppercase text-crimson-ink">Current Thumbnail / Mockup</div>
                    <div class="h-24 rounded-lg bg-surface border border-dashed border-crimson-border flex flex-col items-center justify-center p-2 text-center">
                      <div class="text-[10px] font-bold text-crimson-ink line-through">Clipped 4:3 Mobile Edge</div>
                      <div class="text-[10px] text-ink-2 mt-1">No interior preview shown</div>
                    </div>
                    <p class="text-[11px] text-crimson-ink leading-relaxed">${p.visualBefore}</p>
                  </div>
                  <div class="p-3.5 rounded-xl border border-sage-border bg-sage-bg/50 space-y-2">
                    <div class="text-[10px] font-bold uppercase text-sage">Proposed Refactored Mockup</div>
                    <div class="h-24 rounded-lg bg-surface border border-sage/40 flex flex-col items-center justify-center p-2 text-center shadow-sm">
                      <span class="px-1.5 py-0.5 rounded text-[9px] font-bold bg-terra text-white">US LETTER + A4</span>
                      <div class="text-[11px] font-bold text-ink mt-1">${p.title.slice(0, 26)}</div>
                      <div class="text-[9px] text-sage font-semibold mt-0.5">✓ Real Interior Spread • Static 10-Slot</div>
                    </div>
                    <p class="text-[11px] text-ink leading-relaxed">${p.visualAfter}</p>
                  </div>
                </div>
                <div class="space-y-1.5 text-xs">
                  <div class="font-semibold text-ink-2">Visual Action Checklist</div>
                  ${p.visualChecklist.map(
                    (v) => html`<div class="p-2.5 rounded-lg bg-cream border border-stone flex items-start gap-2"><span class="text-terra font-bold">•</span><span>${v}</span></div>`,
                  )}
                </div>
              </div>

              <div class="card p-5 space-y-4">
                <div class="flex items-center justify-between">
                  <h2 class="font-editorial text-lg font-bold">1B. Text &amp; Listing Copy Improvements</h2>
                  ${Pill('SEO + AEO Copy', 'green')}
                </div>
                <div class="space-y-3 text-xs">
                  <div class="p-3.5 rounded-xl bg-crimson-bg/40 border border-crimson-border">
                    <div class="text-[10px] font-bold uppercase text-crimson-ink mb-1">− Current Listing Text</div>
                    <div class="text-crimson-ink font-medium">${p.textOriginal}</div>
                  </div>
                  <div class="p-3.5 rounded-xl bg-sage-bg/50 border border-sage-border">
                    <div class="flex items-center justify-between mb-1">
                      <span class="text-[10px] font-bold uppercase text-sage">+ Proposed Optimized Copy</span>
                      <button type="button" data-action="copy-text" data-value="${p.textProposed}" class="text-[10px] font-semibold text-sage hover:underline">Copy Text</button>
                    </div>
                    <div class="text-ink font-semibold">${p.textProposed}</div>
                  </div>
                </div>
                <div class="space-y-1.5 text-xs">
                  <div class="font-semibold text-ink-2">Copy &amp; Compliance Directives</div>
                  ${p.textNotes.map(
                    (n) => html`<div class="p-2.5 rounded-lg bg-cream border border-stone flex items-start gap-2"><span class="text-sage font-bold">✓</span><span>${n}</span></div>`,
                  )}
                </div>
              </div>
            </div>

            <div class="card p-5 space-y-4 border-t-4 border-t-terra">
              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <h2 class="font-editorial text-lg font-bold">2. Owner Approval &amp; Change Comments</h2>
                  <p class="text-xs text-ink-2">Review changes, add directives, approve, and mark as deployed after manual publishing.</p>
                </div>
                ${p.approvedAt ? html`<span class="text-xs text-sage font-semibold">Approved ${p.approvedAt}${p.deployedAt ? ` • Deployed ${p.deployedAt}` : ''}</span>` : ''}
              </div>
              <div class="space-y-2">
                <label for="ownerCommentBox" class="text-xs font-semibold text-ink">Owner Change Comments / Directives</label>
                <textarea id="ownerCommentBox" rows="3" placeholder="Add approval notes or revision instructions..." class="w-full p-3.5 rounded-xl border border-stone bg-cream text-xs focus:outline-none focus:border-terra">${p.ownerComments}</textarea>
              </div>
              <div class="flex flex-wrap items-center justify-between gap-3 pt-1">
                <div class="flex flex-wrap gap-2">
                  <button type="button" data-action="save-sku-comments" data-id="${p.id}" class="px-3.5 py-2 rounded-lg text-xs font-medium btn-outline">Save Comments</button>
                  <button type="button" data-action="revise-sku" data-id="${p.id}" class="px-3.5 py-2 rounded-lg text-xs font-medium btn-outline text-crimson-ink">Request Revision</button>
                  <button type="button" data-action="approve-sku" data-id="${p.id}" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">${isApproved ? '✓ Approved' : 'Approve Changes'}</button>
                </div>
                <button type="button" data-action="deploy-sku" data-id="${p.id}" ${!isApproved ? 'disabled' : ''} class="px-4 py-2 rounded-lg text-xs font-semibold transition ${isDeployed ? 'bg-sage text-white' : isApproved ? 'bg-ink text-white hover:bg-ink-hover' : 'bg-stone-2 text-ink-2 cursor-not-allowed'}">
                  ${isDeployed ? '✓ Deployed (Analyzing Lift)' : 'Mark as Deployed →'}
                </button>
              </div>
            </div>

            <div class="card p-5 space-y-4 ${isDeployed ? 'border-t-4 border-t-sage' : 'opacity-75'}">
              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <h2 class="font-editorial text-lg font-bold">3. Post-Deployment Conversion Analysis</h2>
                  <p class="text-xs text-ink-2">${isDeployed ? 'Compare baseline vs. post-change conversion performance.' : 'Approve and mark Deployed to unlock conversion lift analysis.'}</p>
                </div>
                ${isDeployed ? Pill(verdict.label, verdict.tone) : Pill('Locked Until Deployed', 'stone')}
              </div>

              ${isDeployed
                ? html`
                    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
                      <div class="lg:col-span-5 p-4 rounded-xl bg-paper border border-stone space-y-3 text-xs">
                        <div class="font-bold text-ink">Log Post-Change Metrics (30-Day Window)</div>
                        <div class="grid grid-cols-2 gap-3">
                          <div>
                            <label for="postViewsIn" class="block text-[11px] text-ink-2 mb-1">Post-Change Views</label>
                            <input id="postViewsIn" type="number" value="${p.postViews}" class="w-full px-3 py-2 rounded-lg border border-stone bg-surface font-semibold" />
                          </div>
                          <div>
                            <label for="postOrdersIn" class="block text-[11px] text-ink-2 mb-1">Post-Change Orders</label>
                            <input id="postOrdersIn" type="number" value="${p.postOrders}" class="w-full px-3 py-2 rounded-lg border border-stone bg-surface font-semibold" />
                          </div>
                        </div>
                        <button type="button" data-action="analyze-post-deploy" data-id="${p.id}" class="w-full py-2 rounded-lg text-xs font-semibold btn-primary">Recalculate Conversion Lift</button>
                      </div>
                      <div class="lg:col-span-7 space-y-3">
                        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                          <div class="p-3.5 rounded-xl border border-stone bg-cream">
                            <div class="text-[11px] text-ink-2">Before → After OPV %</div>
                            <div class="font-editorial text-xl font-bold mt-1">${baseOpv.toFixed(2)}% → <span class="${opvDelta >= 0 ? 'text-sage' : 'text-crimson-ink'}">${postOpv.toFixed(2)}%</span></div>
                            <div class="text-[11px] font-semibold mt-1 ${opvDelta >= 0 ? 'text-sage' : 'text-crimson-ink'}">${opvDelta >= 0 ? '+' : ''}${opvDelta.toFixed(2)} pts (${relLift >= 0 ? '+' : ''}${relLift.toFixed(0)}%)</div>
                          </div>
                          <div class="p-3.5 rounded-xl border border-stone bg-cream">
                            <div class="text-[11px] text-ink-2">Before → After Orders</div>
                            <div class="font-editorial text-xl font-bold mt-1">${p.orders} → ${p.postOrders}</div>
                            <div class="text-[11px] text-ink-2 mt-1">${p.views} → ${p.postViews} views</div>
                          </div>
                          <div class="p-3.5 rounded-xl border border-stone bg-cream">
                            <div class="text-[11px] text-ink-2">Monthly Net Lift</div>
                            <div class="font-editorial text-xl font-bold mt-1 ${revDelta >= 0 ? 'text-sage' : 'text-crimson-ink'}">${revDelta >= 0 ? '+' : ''}$${revDelta.toFixed(2)}</div>
                            <div class="text-[11px] text-ink-2 mt-1">After ${p.feeDrag}% fee drag</div>
                          </div>
                        </div>
                        <div class="flex flex-wrap items-center justify-between gap-2 p-3.5 rounded-xl bg-sage-bg/50 border border-sage-border text-xs">
                          <span class="font-medium text-ink">Close the loop: record this result in the Decision Log.</span>
                          <button type="button" data-action="promote-to-loop" data-id="${p.id}" class="px-3.5 py-1.5 rounded-lg font-semibold bg-sage text-white hover:bg-sage-hover whitespace-nowrap">Log Outcome to Decision Log →</button>
                        </div>
                      </div>
                    </div>
                  `
                : ''}
            </div>
          `}
    </div>
  `;
}

export function renderProductCatalog(data: OsState, ui: UiState): SafeHtml {
  if (ui.selectedCatalogSkuId) {
    const p = data.catalogProducts.find((x) => x.id === ui.selectedCatalogSkuId);
    if (p) return renderCatalogDetail(p, data, ui);
  }

  const rawItems =
    ui.catalogFilter === 'ALL'
      ? data.catalogProducts
      : data.catalogProducts.filter((p) => p.workflowStatus === ui.catalogFilter);

  const calcOpv = (p: CatalogProduct) => (p.views > 0 ? (p.orders / p.views) * 100 : 0);
  const calcNetLift = (p: CatalogProduct) =>
    p.workflowStatus === 'Deployed' && p.postLogged
      ? p.postOrders * p.price * (1 - p.feeDrag / 100) - p.netRev
      : -Infinity;

  const items = [...rawItems].sort((a, b) => {
    if (ui.catalogSort === 'views') return b.views - a.views;
    if (ui.catalogSort === 'opv') return calcOpv(a) - calcOpv(b);
    if (ui.catalogSort === 'netRev') return b.netRev - a.netRev;
    if (ui.catalogSort === 'netLift') return calcNetLift(b) - calcNetLift(a);
    // Default: Traffic Leaks (<2.0% OPV) sorted by highest views first
    const aLeak = calcOpv(a) < 2.0 ? 1 : 0;
    const bLeak = calcOpv(b) < 2.0 ? 1 : 0;
    if (aLeak !== bLeak) return bLeak - aLeak;
    return b.views - a.views;
  });

  const showFull = ui.catalogViewMode === 'full';
  const totalViews = data.catalogProducts.reduce((a, p) => a + p.views, 0);
  const totalOrders = data.catalogProducts.reduce((a, p) => a + p.orders, 0);
  const avgOpv = totalViews > 0 ? ((totalOrders / totalViews) * 100).toFixed(2) : '0.00';
  const deployedCount = data.catalogProducts.filter((p) => p.workflowStatus === 'Deployed').length;

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <div class="flex flex-wrap items-center gap-2">
            <h1 class="font-editorial text-2xl sm:text-3xl font-bold">Product Catalog &amp; Conversion Triage</h1>
            ${Pill(`${data.catalogProducts.length} Active SKUs`, 'terra')}
          </div>
          <p class="text-sm text-ink-2 mt-1">Inspect visual &amp; text fixes, add owner approval comments, mark deployed, and analyze conversion lift.</p>
        </div>
        ${FilterChips(['ALL', 'Pending Approval', 'Approved', 'Deployed'], ui.catalogFilter, 'filter-catalog')}
      </div>

      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        ${KpiTile({ label: 'Catalog Views (30d)', value: totalViews.toLocaleString() })}
        ${KpiTile({ label: 'Total Orders (30d)', value: String(totalOrders) })}
        ${KpiTile({ label: 'Blended OPV %', value: html`<span class="text-sage">${avgOpv}%</span>` })}
        ${KpiTile({ label: 'Deployed & Tracking', value: html`<span class="text-terra">${deployedCount} / ${data.catalogProducts.length}</span>` })}
      </div>

      <div class="card p-5 space-y-4">
        <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div class="flex flex-wrap items-center gap-2 text-xs">
            <span class="text-ink-2 font-semibold">Sort:</span>
            ${FilterChips(['leaks', 'views', 'opv', 'netRev', 'netLift'], ui.catalogSort, 'sort-catalog', 'terra')}
          </div>
          ${Tabs(
            [
              { id: 'baseline', label: 'Baseline Triage (8 cols)' },
              { id: 'full', label: 'Post-Deploy Lift (13 cols)' },
            ],
            ui.catalogViewMode,
            'set-catalog-view',
            'dark',
          )}
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead>
              <tr class="border-b border-stone text-ink-2 text-[10px] uppercase tracking-wider">
                <th class="py-3 pr-4 sticky left-0 bg-surface z-10 shadow-[1px_0_0_#E8E2D9]">Product Details</th>
                <th class="py-3 px-2.5 text-right whitespace-nowrap">Views</th>
                <th class="py-3 px-2.5 text-right whitespace-nowrap">Orders</th>
                <th class="py-3 px-2.5 text-right whitespace-nowrap">OPV %</th>
                <th class="py-3 px-2.5 text-right whitespace-nowrap">Net Rev</th>
                <th class="py-3 px-2.5 text-right whitespace-nowrap">Fee %</th>
                ${showFull
                  ? html`
                      <th class="py-3 px-2.5 text-right whitespace-nowrap">Post Views</th>
                      <th class="py-3 px-2.5 text-right whitespace-nowrap">Post Orders</th>
                      <th class="py-3 px-2.5 text-right whitespace-nowrap">Post OPV %</th>
                      <th class="py-3 px-2.5 text-right whitespace-nowrap">OPV Lift</th>
                      <th class="py-3 px-2.5 text-right whitespace-nowrap">Net Lift</th>
                    `
                  : ''}
                <th class="py-3 px-3">Suggested Action</th>
                <th class="py-3 pl-3 text-right whitespace-nowrap">Stage</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-subtle">
              ${items.map((p) => {
                const baseOpv = calcOpv(p);
                const postOpv = p.postViews > 0 ? (p.postOrders / p.postViews) * 100 : 0;
                const hasPost = p.workflowStatus === 'Deployed' && p.postLogged;
                const opvLift = postOpv - baseOpv;
                const postNetRev = p.postOrders * p.price * (1 - p.feeDrag / 100);
                const netLift = postNetRev - p.netRev;
                return html`
                  <tr class="hover:bg-cream align-top group">
                    <td class="py-4 pr-4 min-w-[220px] sticky left-0 bg-surface group-hover:bg-cream z-10 shadow-[1px_0_0_#E8E2D9]">
                      <div class="font-semibold text-sm text-ink">${p.title}</div>
                      <div class="text-[11px] text-ink-2 mt-0.5">${p.id} • ${p.format}</div>
                      <div class="mt-1.5 flex flex-wrap items-center gap-1.5">
                        ${SmallPill(`$${p.price.toFixed(2)}`, 'stone')}
                        ${SmallPill(p.tier, p.feeDrag > 25 ? 'red' : 'stone')}
                        ${baseOpv < 2.0 ? SmallPill('Leak', 'amber') : ''}
                      </div>
                    </td>
                    <td class="py-4 px-2.5 text-right font-medium text-ink whitespace-nowrap">${p.views.toLocaleString()}</td>
                    <td class="py-4 px-2.5 text-right font-medium text-ink whitespace-nowrap">${p.orders.toLocaleString()}</td>
                    <td class="py-4 px-2.5 text-right font-bold whitespace-nowrap ${baseOpv < 2 ? 'text-amber-ink' : 'text-sage'}">${baseOpv.toFixed(2)}%</td>
                    <td class="py-4 px-2.5 text-right font-semibold text-ink whitespace-nowrap">$${p.netRev.toFixed(2)}</td>
                    <td class="py-4 px-2.5 text-right whitespace-nowrap ${p.feeDrag > 25 ? 'text-crimson-ink font-semibold' : 'text-ink-2'}">${p.feeDrag.toFixed(1)}%</td>
                    ${showFull
                      ? html`
                          <td class="py-4 px-2.5 text-right whitespace-nowrap text-ink-2">${hasPost ? p.postViews.toLocaleString() : '—'}</td>
                          <td class="py-4 px-2.5 text-right whitespace-nowrap text-ink-2">${hasPost ? p.postOrders.toLocaleString() : '—'}</td>
                          <td class="py-4 px-2.5 text-right font-semibold whitespace-nowrap ${hasPost ? 'text-sage' : 'text-ink-2'}">${hasPost ? `${postOpv.toFixed(2)}%` : '—'}</td>
                          <td class="py-4 px-2.5 text-right font-semibold whitespace-nowrap ${hasPost ? (opvLift >= 0 ? 'text-sage' : 'text-crimson-ink') : 'text-ink-2'}">${hasPost ? `${opvLift >= 0 ? '+' : ''}${opvLift.toFixed(2)} pts` : '—'}</td>
                          <td class="py-4 px-2.5 text-right font-semibold whitespace-nowrap ${hasPost ? (netLift >= 0 ? 'text-sage' : 'text-crimson-ink') : 'text-ink-2'}">${hasPost ? `${netLift >= 0 ? '+' : ''}$${netLift.toFixed(2)}` : '—'}</td>
                        `
                      : ''}
                    <td class="py-4 px-3 min-w-[230px]">
                      <button type="button" data-action="open-sku" data-id="${p.id}" class="w-full text-left p-2.5 rounded-xl border border-stone bg-surface hover:border-terra transition">
                        <div class="flex items-center justify-between gap-2 mb-1">
                          ${SmallPill(p.changeType, 'terra')}
                          <span class="text-[11px] font-semibold text-terra">Inspect →</span>
                        </div>
                        <div class="font-medium text-xs text-ink leading-snug">${p.suggestedAction}</div>
                      </button>
                    </td>
                    <td class="py-4 pl-3 text-right whitespace-nowrap">
                      <button type="button" data-action="open-sku" data-id="${p.id}" class="cursor-pointer hover:opacity-85">${Pill(p.workflowStatus)}</button>
                    </td>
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
