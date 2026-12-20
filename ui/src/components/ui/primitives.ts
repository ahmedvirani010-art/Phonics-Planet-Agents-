import { html, type SafeHtml } from './html';

export function Card(content: SafeHtml, extraClass = ''): SafeHtml {
  return html`<div class="card ${extraClass}">${content}</div>`;
}

export function ProgressBar(pct: number, colorClass = 'bg-sage', heightClass = 'h-1.5'): SafeHtml {
  const clamped = Math.max(0, Math.min(100, Math.round(pct)));
  return html`
    <div class="w-full ${heightClass} bg-stone-2 rounded-full overflow-hidden">
      <div class="h-full ${colorClass} rounded-full transition-all" style="width:${clamped}%"></div>
    </div>
  `;
}

export interface KpiTileOptions {
  label: string;
  value: string | SafeHtml;
  sub?: string | SafeHtml;
  badge?: SafeHtml;
  progress?: number;
  progressColor?: string;
  actionAttr?: string;
  actionValue?: string;
}

export function KpiTile(opts: KpiTileOptions): SafeHtml {
  const interactive = opts.actionAttr
    ? html` data-action="${opts.actionAttr}" data-value="${opts.actionValue ?? ''}" role="button" tabindex="0"`
    : '';
  const hoverCls = opts.actionAttr ? ' cursor-pointer hover:border-terra transition' : '';
  return html`
    <div class="card p-4 sm:p-5${hoverCls}"${interactive}>
      <div class="flex items-center justify-between gap-2">
        <span class="text-xs font-medium text-ink-2">${opts.label}</span>
        ${opts.badge ?? ''}
      </div>
      <div class="mt-2 font-editorial text-2xl font-bold text-ink">${opts.value}</div>
      ${opts.progress !== undefined ? html`<div class="mt-3">${ProgressBar(opts.progress, opts.progressColor ?? 'bg-terra')}</div>` : ''}
      ${opts.sub ? html`<div class="mt-2 text-[11px] text-ink-2">${opts.sub}</div>` : ''}
    </div>
  `;
}

export interface TabOption {
  id: string;
  label: string;
}

export function Tabs(
  tabs: readonly TabOption[],
  activeId: string,
  actionName: string,
  variant: 'dark' | 'terra' | 'soft' = 'dark',
): SafeHtml {
  return html`
    <div class="inline-flex flex-wrap gap-1 bg-surface p-1 rounded-xl border border-stone">
      ${tabs.map((t) => {
        const active = t.id === activeId;
        const cls = active
          ? variant === 'terra'
            ? 'bg-terra text-white'
            : variant === 'soft'
              ? 'bg-terra-bg text-terra-ink'
              : 'bg-ink text-white'
          : 'text-ink-2 hover:bg-paper';
        return html`<button type="button" data-action="${actionName}" data-value="${t.id}" class="px-3 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap transition ${cls}">${t.label}</button>`;
      })}
    </div>
  `;
}

export function FilterChips(
  options: readonly string[],
  active: string,
  actionName: string,
  activeVariant: 'dark' | 'terra' = 'dark',
): SafeHtml {
  return html`
    <div class="flex flex-wrap gap-1.5">
      ${options.map((opt) => {
        const isActive = opt === active;
        const cls = isActive
          ? activeVariant === 'terra'
            ? 'bg-terra text-white border-terra'
            : 'bg-ink text-white border-ink'
          : 'bg-surface text-ink-2 border-stone hover:bg-paper';
        return html`<button type="button" data-action="${actionName}" data-value="${opt}" class="px-2.5 py-1 rounded-lg text-xs font-medium border whitespace-nowrap transition ${cls}">${opt}</button>`;
      })}
    </div>
  `;
}

export function EmptyState(message: string): SafeHtml {
  return html`<div class="p-6 text-center text-xs text-ink-2 border border-dashed border-stone rounded-xl">${message}</div>`;
}
