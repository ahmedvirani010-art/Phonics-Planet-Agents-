import { html, type SafeHtml } from '../../components/ui/html';
import { SmallPill } from '../../components/ui/pill';
import type { OsState, UiState } from '../../types/domain';

const RUNTIME_FILES = [
  'IDENTITY.md',
  'SOUL.md',
  'AGENTS.md',
  'MEMORY.md',
  'TOOLS.yaml',
  'WORKFLOWS.yaml',
];

export function renderMemory(data: OsState, ui: UiState): SafeHtml {
  const q = ui.memorySearch.trim().toLowerCase();
  const layers = data.memoryLayers.filter(
    (l) => !q || l.name.toLowerCase().includes(q) || l.cat.toLowerCase().includes(q),
  );

  return html`
    <div class="space-y-6">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div class="text-xs text-ink-2">System Architecture / Authoritative Memory / Drive 00–99 &amp; GitHub</div>
          <h1 class="font-editorial text-2xl sm:text-3xl font-bold mt-0.5">Memory &amp; GitHub Sync</h1>
        </div>
        <div class="flex gap-2">
          <button type="button" data-action="freshness-audit" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-outline">Run Freshness Audit</button>
          <button type="button" data-action="sync-drive" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-primary">Sync Drive Index</button>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div class="card p-4 space-y-1.5">
          <div class="font-bold">Category A — Auto-Sync</div>
          ${SmallPill('WRITE ALLOWED (L1 AUTO)', 'green')}
          <p class="text-ink-2">Routine task progress, scratchpads &amp; raw agent logs.</p>
        </div>
        <div class="card p-4 space-y-1.5">
          <div class="font-bold">Category B — CoS-Promoted</div>
          ${SmallPill('REVIEW REQUIRED (L2 CoS)', 'amber')}
          <p class="text-ink-2">Validated insights promoted to shared business knowledge.</p>
        </div>
        <div class="card p-4 space-y-1.5">
          <div class="font-bold">Category C — Owner-Locked</div>
          ${SmallPill('OWNER LOCKED (L3 GATE)', 'red')}
          <p class="text-ink-2">Charter, strategy, delegation matrix &amp; governance policies.</p>
        </div>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div class="xl:col-span-7 card p-5 space-y-4">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <h2 class="font-editorial text-lg font-bold">Google Drive Authoritative Memory (00–99)</h2>
            <input type="text" data-input="memory-search" value="${ui.memorySearch}" placeholder="Filter 00–99 layers..." class="px-3 py-1.5 rounded-lg border border-stone text-xs w-full sm:w-52 focus:outline-none focus:border-terra" />
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-left text-xs">
              <thead>
                <tr class="border-b border-stone text-ink-2 text-[11px] uppercase">
                  <th class="py-2 pr-2">Layer</th>
                  <th class="py-2 px-2">Tier</th>
                  <th class="py-2 px-2">Scope</th>
                  <th class="py-2 px-2">Freshness</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-subtle">
                ${layers.map(
                  (l) => html`
                    <tr class="hover:bg-cream">
                      <td class="py-2.5 pr-2 font-semibold">${l.name}</td>
                      <td class="py-2.5 px-2">${SmallPill(l.cat, l.locked ? 'red' : l.cat === 'Cat A' ? 'green' : 'amber')}</td>
                      <td class="py-2.5 px-2 text-ink-2">${l.records}</td>
                      <td class="py-2.5 px-2">${SmallPill(l.freshness, l.stale ? 'amber' : 'stone')}</td>
                    </tr>
                  `,
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div class="xl:col-span-5 space-y-5">
          <div class="card p-5 space-y-3 text-xs">
            <div class="flex items-center justify-between">
              <h3 class="font-editorial text-base font-bold">GitHub Runtime</h3>
              ${SmallPill('Protected • L3', 'stone')}
            </div>
            <div class="font-mono text-[11px] text-ink-2">Phonics-Planet-Agents-</div>
            <div class="grid grid-cols-2 sm:grid-cols-3 gap-2">
              ${RUNTIME_FILES.map(
                (f) => html`
                  <div class="px-2.5 py-2 rounded-lg border border-stone bg-cream font-mono text-[11px] flex items-center justify-between">
                    <span class="truncate">${f}</span><span class="text-sage">✓</span>
                  </div>
                `,
              )}
            </div>
          </div>

          <div class="card p-5 space-y-3 text-xs">
            <div class="flex items-center justify-between">
              <h3 class="font-editorial text-base font-bold">Memory Integrity &amp; Guardrails</h3>
              ${SmallPill('AUTHORITATIVE', 'green')}
            </div>
            <div class="text-sage space-y-1.5 font-medium">
              <div>✓ Drive = Single Source of Truth • Zero silent overwrites on Category C</div>
              <div>✓ GitHub stores code/schemas/agents only — no business memory or secrets</div>
              <div>✓ Local workspace is temporary until synced and verified in Drive</div>
              <div>✓ Draft 2020-12 JSON Schema validation enforced on structured records</div>
              <div>✓ Educational integrity first: Science of Reading accuracy overrides commercial goals</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `;
}
