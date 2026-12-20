import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { FilterChips, ProgressBar } from '../../components/ui/primitives';
import type { OsState, UiState } from '../../types/domain';

export function renderStorefrontAeo(data: OsState, ui: UiState): SafeHtml {
  const diffs =
    ui.aeoAudienceFilter === 'All'
      ? data.aeoDiffs
      : data.aeoDiffs.filter(
          (d) => d.audience === ui.aeoAudienceFilter || d.channel === ui.aeoAudienceFilter,
        );

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <div class="text-xs text-ink-2">Storefront &amp; Marketing Hub / Educational QA</div>
          <h1 class="font-editorial text-2xl sm:text-3xl font-bold mt-0.5">Storefront, AEO &amp; Product QA Studio</h1>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <span class="px-3 py-1.5 rounded-xl bg-surface border border-stone text-xs font-semibold text-ink-2">Shop-Wide Templates &amp; Channel QA</span>
          <button type="button" data-action="goto-screen" data-value="catalog" class="px-3 py-1.5 rounded-xl text-xs font-semibold btn-outline">Edit Per-SKU Listings in Catalog →</button>
        </div>
      </div>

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
        <div class="xl:col-span-7 card p-5 space-y-4">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h2 class="font-editorial text-lg font-bold">AEO Buyer-Question Copy Diff Editor</h2>
            ${FilterChips(['All', 'Parent', 'Teacher', 'Etsy', 'AI Search'], ui.aeoAudienceFilter, 'filter-aeo', 'terra')}
          </div>
          <div class="space-y-3.5">
            ${diffs.map(
              (d) => html`
                <div class="p-4 rounded-xl border border-stone bg-cream space-y-2.5 text-xs">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <span class="font-bold text-ink">Q: "${d.question}"</span>
                    <div class="flex gap-1.5">
                      ${SmallPill(d.tag)}
                      ${SmallPill(d.source, 'stone')}
                    </div>
                  </div>
                  <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                    <div class="p-3 rounded-lg bg-surface border border-stone text-ink-2">
                      <div class="text-[10px] font-semibold uppercase mb-1">Original</div>
                      ${d.original}
                    </div>
                    <div class="p-3 rounded-lg bg-sage-bg/50 border border-sage-border text-ink">
                      <div class="text-[10px] font-semibold uppercase text-sage mb-1">Proposed AEO Copy</div>
                      ${d.proposed}
                    </div>
                  </div>
                  <div class="flex items-center justify-between pt-1">
                    <span class="text-[11px] font-semibold ${d.status === 'Accepted' ? 'text-sage' : d.status === 'Rejected' ? 'text-crimson-ink' : 'text-ink-2'}">Status: ${d.status}</span>
                    <div class="flex gap-1.5">
                      <button type="button" data-action="aeo-status" data-id="${d.id}" data-value="Accepted" class="px-2.5 py-1 rounded-lg font-medium btn-primary">Accept</button>
                      <button type="button" data-action="aeo-status" data-id="${d.id}" data-value="Rejected" class="px-2.5 py-1 rounded-lg font-medium btn-outline">Reject</button>
                      <button type="button" data-action="copy-text" data-value="${d.proposed}" class="px-2.5 py-1 rounded-lg font-medium btn-outline">Copy</button>
                    </div>
                  </div>
                </div>
              `,
            )}
          </div>
        </div>

        <div class="xl:col-span-5 card p-5 space-y-4">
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
          <div class="p-3.5 rounded-xl border border-stone bg-cream text-xs flex items-center justify-between">
            <span class="font-semibold text-sage">✓ Compliance &amp; IP Guardrails</span>
            <button type="button" data-action="goto-screen" data-value="memory" class="text-[11px] font-semibold text-terra hover:underline">Policy →</button>
          </div>
          <div class="p-4 rounded-xl border border-stone bg-cream text-xs flex items-center justify-between">
            <div>
              <div class="font-semibold">15s Faceless Remotion Video</div>
              <div class="text-ink-2">Silent blending demo • Ready</div>
            </div>
            ${Pill('Rendered', 'green')}
          </div>
          <button type="button" data-action="export-publish-pack" class="w-full py-2.5 rounded-xl text-xs font-semibold bg-ink text-white hover:bg-ink-hover">Export Manual Etsy Publish Pack (Demo)</button>
        </div>
      </div>
    </div>
  `;
}
