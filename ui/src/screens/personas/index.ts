import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { EmptyState, FilterChips } from '../../components/ui/primitives';
import type { OsState, UiState } from '../../types/domain';

const LEARNER_STAGES = ['L01 Oral PA', 'L02 Letter-Sound', 'L03 Blending', 'L04 Short Vowels', 'L05 CVC'];

export function renderPersonas(data: OsState, ui: UiState): SafeHtml {
  const q = ui.personaSearch.trim().toLowerCase();
  const filtered = data.personas.filter((p) => {
    const matchPath = ui.personaPathFilter === 'ALL' || p.path === ui.personaPathFilter;
    const matchQ = !q || p.name.toLowerCase().includes(q) || p.id.toLowerCase().includes(q);
    return matchPath && matchQ;
  });
  const selected =
    data.personas.find((p) => p.id === ui.selectedPersonaId) ?? filtered[0] ?? data.personas[0];

  return html`
    <div class="space-y-6">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div class="text-xs text-ink-2">Customer Intelligence / Personas</div>
          <h1 class="font-editorial text-2xl sm:text-3xl font-bold mt-0.5">Customer Personas</h1>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          ${Pill(`${data.personas.reduce((s, p) => s + p.evidenceCount, 0)} Sample Evidence Records`, 'green')}
          <button type="button" data-action="open-log-evidence-modal" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-primary">+ Log Field Evidence</button>
        </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div class="lg:col-span-4 space-y-3">
          ${FilterChips(['ALL', 'Home (Path B)', 'Classroom (Path A)'], ui.personaPathFilter, 'filter-persona')}
          <input type="text" data-input="persona-search" value="${ui.personaSearch}" placeholder="Search personas (e.g. P01, parent, teacher)..." class="w-full px-3.5 py-2 rounded-xl border border-stone bg-surface text-xs focus:outline-none focus:border-terra" />
          <div class="space-y-2">
            ${filtered.map(
              (p) => html`
                <button type="button" data-action="select-persona" data-id="${p.id}" class="w-full text-left p-3.5 rounded-xl border transition ${selected?.id === p.id ? 'bg-surface border-terra ring-1 ring-terra' : 'bg-surface border-stone hover:bg-cream'}">
                  <div class="flex items-center justify-between gap-2">
                    <span class="font-semibold text-xs">${p.id} • ${p.name}</span>
                    ${SmallPill(p.badge, 'terra')}
                  </div>
                  <div class="text-[11px] text-ink-2 mt-1">${p.path} • ${p.evidenceCount} records</div>
                </button>
              `,
            )}
          </div>
        </div>

        <div class="lg:col-span-8 card p-6 space-y-5">
          ${!selected
            ? EmptyState('No personas match the current filter.')
            : html`
                <div>
                  <h2 class="font-editorial text-xl font-bold">${selected.id} — ${selected.name}</h2>
                  <div class="flex flex-wrap gap-2 mt-2">
                    ${Pill(selected.path, 'amber')}
                    ${Pill(`Pilot Stage: ${selected.stage}`, 'terra')}
                    ${Pill(`Verified (${selected.evidenceCount} records)`, 'green')}
                  </div>
                </div>

                <div class="p-3.5 rounded-xl bg-paper border border-stone">
                  <div class="text-[11px] font-semibold uppercase tracking-wider text-ink-2 mb-2">Learner Stage Map</div>
                  <div class="flex flex-wrap items-center gap-2">
                    ${LEARNER_STAGES.map((st, idx) => {
                      const isAct = st.startsWith(selected.stage.split(' ')[0] ?? selected.stage);
                      return html`
                        <span class="px-2.5 py-1 rounded-lg text-xs font-semibold ${isAct ? 'bg-terra text-white' : 'bg-surface border border-stone text-ink-2'}">${st}</span>
                        ${idx < LEARNER_STAGES.length - 1 ? html`<span class="text-ink-2">→</span>` : ''}
                      `;
                    })}
                  </div>
                </div>

                <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div class="p-4 rounded-xl border border-stone bg-cream">
                    <div class="font-bold text-ink mb-1.5">Trigger &amp; Adult Job</div>
                    <p class="text-ink font-medium mb-1.5">${selected.trigger}</p>
                    <p class="text-ink-2">${selected.adultJob}</p>
                  </div>
                  <div class="p-4 rounded-xl border border-stone bg-cream">
                    <div class="font-bold text-ink mb-1.5">Visible Success &amp; Switch Routes</div>
                    <p class="text-ink font-medium mb-1.5">${selected.success}</p>
                    <p class="text-ink-2">${selected.switchRoute}</p>
                  </div>
                  <div class="p-4 rounded-xl border border-stone bg-cream">
                    <div class="font-bold text-ink mb-2">Pain Points</div>
                    <div class="flex flex-wrap gap-1.5">
                      ${selected.pains.map((pn) => SmallPill(`${pn.code} ${pn.label}`))}
                    </div>
                  </div>
                  <div class="p-4 rounded-xl border border-stone bg-cream">
                    <div class="font-bold text-ink mb-2">Mapped Products</div>
                    <ul class="space-y-1.5 mb-3">
                      ${selected.skus.map(
                        (s) => html`<li class="px-2.5 py-1.5 rounded-lg bg-surface border border-stone font-medium">${s}</li>`,
                      )}
                    </ul>
                    <button type="button" data-action="goto-screen" data-value="listing" class="text-xs font-semibold text-terra hover:underline">Open in Listing Review →</button>
                  </div>
                </div>

                <div class="p-3 rounded-xl bg-paper border border-stone flex flex-wrap items-center justify-between gap-2 text-[11px]">
                  <span class="text-ink-2">Evidence ledger lives in Drive Layer 04 (synthetic entries shown here).</span>
                  ${SmallPill('No Fabricated Demand Guard Active', 'green')}
                </div>
              `}
        </div>
      </div>
    </div>
  `;
}
