import { html, raw, type SafeHtml } from '../ui/html';
import type { OsState, ScreenId, UiState } from '../../types/domain';

export interface NavItem {
  id: ScreenId;
  label: string;
  icon: string;
  badge?: (data: OsState) => number;
}

export const NAV_ITEMS: readonly NavItem[] = [
  { id: 'command', label: 'Command Center', icon: 'layout-dashboard' },
  {
    id: 'decisions',
    label: 'Decisions',
    icon: 'shield-check',
    badge: (d) => d.decisions.filter((x) => x.status === 'Pending').length,
  },
  { id: 'catalog', label: 'Product Catalog', icon: 'package' },
  { id: 'pipeline', label: 'Product Pipeline & Studio', icon: 'kanban' },
  { id: 'workforce', label: 'Agent Workforce', icon: 'network' },
  { id: 'personas', label: 'Customer Personas', icon: 'users' },
  { id: 'storefront', label: 'Storefront & AEO', icon: 'store' },
  { id: 'financials', label: 'Financials & Budgets', icon: 'trending-up' },
  { id: 'memory', label: 'Memory & GitHub', icon: 'database' },
];

const LOGO_SVG = raw(
  `<svg class="w-8 h-8 shrink-0" viewBox="0 0 36 36" fill="none" aria-hidden="true">
    <circle cx="18" cy="18" r="9.5" fill="#D96B43"/>
    <ellipse cx="18" cy="18" rx="15.5" ry="5" transform="rotate(-22 18 18)" stroke="#1C2A24" stroke-width="2"/>
    <circle cx="29" cy="10" r="2.2" fill="#2E7D5B"/>
  </svg>`,
);

export function renderMobileTopBar(): SafeHtml {
  return html`
    <header class="lg:hidden flex items-center justify-between px-4 py-3 bg-surface border-b border-stone sticky top-0 z-30">
      <div class="flex items-center gap-2.5">
        ${LOGO_SVG}
        <div>
          <div class="font-editorial font-bold text-base leading-tight">Phonics Planet OS</div>
          <div class="text-[11px] text-ink-2">Agent Operating System</div>
        </div>
      </div>
      <button type="button" data-shell="open-drawer" class="p-2 rounded-lg border border-stone bg-paper" aria-label="Open Navigation">
        <i data-lucide="menu" class="w-5 h-5"></i>
      </button>
    </header>
  `;
}

export function renderSidebar(data: OsState, ui: UiState): SafeHtml {
  const capPct =
    data.ownerHoursCap > 0
      ? Math.min(100, Math.round((data.ownerHoursUsed / data.ownerHoursCap) * 100))
      : 0;

  return html`
    <div>
      <div class="px-5 py-5 border-b border-stone flex items-center justify-between">
        <div class="flex items-center gap-3">
          ${LOGO_SVG}
          <div>
            <div class="font-editorial font-bold text-[15px] leading-tight">Phonics Planet OS</div>
            <div class="text-[11px] text-ink-2">v2.0 • Phase 1 Lean Core</div>
          </div>
        </div>
        <button type="button" data-shell="close-drawer" class="lg:hidden p-1.5 rounded-lg hover:bg-subtle" aria-label="Close Navigation">
          <i data-lucide="x" class="w-4 h-4"></i>
        </button>
      </div>

      <nav class="p-3 space-y-1 text-sm" aria-label="Primary Navigation">
        ${NAV_ITEMS.map((item) => {
          const badge = item.badge ? item.badge(data) : 0;
          const active = ui.activeScreen === item.id ? 'active' : 'text-ink-muted';
          return html`
            <button type="button" data-nav="${item.id}" class="nav-btn ${active} w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-left">
              <span class="flex items-center gap-2.5">
                <i data-lucide="${item.icon}" class="w-4 h-4 shrink-0"></i>
                <span>${item.label}</span>
              </span>
              ${badge > 0 ? html`<span class="px-2 py-0.5 text-[11px] font-semibold rounded-full bg-terra text-white">${badge}</span>` : ''}
            </button>
          `;
        })}
      </nav>
    </div>

    <div class="p-4 border-t border-stone space-y-2.5 bg-cream">
      <div class="flex items-center justify-between text-xs">
        <span class="text-ink-2 font-medium">Owner Cap</span>
        <span class="font-semibold text-ink">${data.ownerHoursUsed.toFixed(1)} / ${data.ownerHoursCap} hrs</span>
      </div>
      <div class="w-full h-1.5 bg-stone-2 rounded-full overflow-hidden">
        <div class="h-full bg-terra rounded-full" style="width: ${capPct}%"></div>
      </div>
      <div class="flex items-center justify-between pt-1 gap-2">
        <div class="flex items-center gap-2 min-w-0">
          <div class="w-7 h-7 rounded-full bg-ink text-white text-xs font-semibold flex items-center justify-center shrink-0">OS</div>
          <div class="min-w-0">
            <div class="text-xs font-semibold leading-tight truncate">Owner</div>
            <div class="text-[11px] text-ink-2 truncate">HITL Active</div>
          </div>
        </div>
        <div class="flex items-center gap-1 shrink-0">
          <button type="button" data-shell="import-json" title="Import OS State JSON" aria-label="Import OS State JSON" class="p-1.5 rounded-lg border border-stone bg-surface hover:bg-subtle text-ink-2">
            <i data-lucide="upload" class="w-3.5 h-3.5"></i>
          </button>
          <button type="button" data-shell="export-json" title="Export OS State JSON" aria-label="Export OS State JSON" class="p-1.5 rounded-lg border border-stone bg-surface hover:bg-subtle text-ink-2">
            <i data-lucide="download" class="w-3.5 h-3.5"></i>
          </button>
        </div>
      </div>
    </div>
  `;
}

export function renderSyntheticBanner(data: OsState): SafeHtml {
  if (!data.meta.synthetic) return raw('');
  return html`
    <div class="mb-5 px-4 py-2.5 rounded-xl bg-amber-bg border border-amber-border text-amber-ink text-xs flex flex-wrap items-center justify-between gap-2">
      <span><b>SYNTHETIC DEMO DATA:</b> Placeholder metrics only — no real Etsy, Drive, or customer data is stored in GitHub.</span>
      <button type="button" data-shell="import-json" class="font-semibold underline hover:opacity-80 whitespace-nowrap">Import JSON from Drive →</button>
    </div>
  `;
}

export function openMobileDrawer(): void {
  document.getElementById('sidebar')?.classList.remove('-translate-x-full');
  document.getElementById('mobileOverlay')?.classList.remove('hidden');
}

export function closeMobileDrawer(): void {
  document.getElementById('sidebar')?.classList.add('-translate-x-full');
  document.getElementById('mobileOverlay')?.classList.add('hidden');
}
