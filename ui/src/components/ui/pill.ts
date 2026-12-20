import { html, type SafeHtml } from './html';

export type PillTone = 'green' | 'amber' | 'red' | 'stone' | 'terra';

export function toneFor(value: string): PillTone {
  const v = value.toLowerCase();
  if (
    v.includes('green') ||
    v.includes('healthy') ||
    v.includes('verified') ||
    v.includes('approved') ||
    v.includes('complete') ||
    v.includes('pass') ||
    v.includes('fresh') ||
    v.includes('live') ||
    v.includes('deployed') ||
    v.includes('on track') ||
    v.includes('l1')
  ) {
    return 'green';
  }
  if (
    v.includes('red') ||
    v.includes('critical') ||
    v.includes('overdue') ||
    v.includes('rejected') ||
    v.includes('locked') ||
    v.includes('revision')
  ) {
    return 'red';
  }
  if (
    v.includes('amber') ||
    v.includes('stale') ||
    v.includes('warning') ||
    v.includes('needs') ||
    v.includes('high') ||
    v.includes('gap') ||
    v.includes('deferred') ||
    v.includes('pending') ||
    v.includes('l2')
  ) {
    return 'amber';
  }
  if (v.includes('active') || v.includes('added') || v.includes('p1') || v.includes('l3')) {
    return 'terra';
  }
  return 'stone';
}

export function pillClass(toneOrValue: string): string {
  const tone: PillTone =
    toneOrValue === 'green' ||
    toneOrValue === 'amber' ||
    toneOrValue === 'red' ||
    toneOrValue === 'stone' ||
    toneOrValue === 'terra'
      ? toneOrValue
      : toneFor(toneOrValue);
  return `pill-${tone}`;
}

export function Pill(label: string, tone?: PillTone, extraClass = ''): SafeHtml {
  const cls = pillClass(tone ?? label);
  return html`<span class="px-2.5 py-0.5 rounded-full text-[11px] font-semibold whitespace-nowrap ${cls} ${extraClass}">${label}</span>`;
}

export function SmallPill(label: string, tone?: PillTone, extraClass = ''): SafeHtml {
  const cls = pillClass(tone ?? label);
  return html`<span class="px-2 py-0.5 rounded-full text-[10px] font-semibold whitespace-nowrap ${cls} ${extraClass}">${label}</span>`;
}
