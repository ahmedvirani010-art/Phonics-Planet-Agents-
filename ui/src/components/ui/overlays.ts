import { escapeHtml, type SafeHtml } from './html';

let toastTimer: ReturnType<typeof setTimeout> | null = null;

export function showToast(message: string, tone: 'ok' | 'error' = 'ok'): void {
  const root = document.getElementById('toast-root');
  if (!root) return;
  const dotColor = tone === 'error' ? 'bg-crimson' : 'bg-sage-light';
  root.innerHTML = `
    <div role="status" aria-live="polite" class="fixed bottom-5 right-5 z-50 flex items-center gap-2.5 px-4 py-3 rounded-xl bg-ink text-white text-sm shadow-lg max-w-sm">
      <span class="w-2.5 h-2.5 rounded-full shrink-0 ${dotColor}"></span>
      <span>${escapeHtml(message)}</span>
    </div>
  `;
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    root.innerHTML = '';
  }, 3000);
}

export interface ModalOptions {
  title: string;
  body: SafeHtml;
  footer?: SafeHtml;
  onMount?: (container: HTMLElement) => void;
}

let activeEscHandler: ((e: KeyboardEvent) => void) | null = null;
let previousFocus: HTMLElement | null = null;

export function closeModal(): void {
  const root = document.getElementById('modal-root');
  if (root) root.innerHTML = '';
  if (activeEscHandler) {
    document.removeEventListener('keydown', activeEscHandler);
    activeEscHandler = null;
  }
  if (previousFocus && typeof previousFocus.focus === 'function') {
    previousFocus.focus();
    previousFocus = null;
  }
}

export function openModal(opts: ModalOptions): void {
  const root = document.getElementById('modal-root');
  if (!root) return;
  previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;

  const footerHtml = opts.footer
    ? opts.footer.value
    : '<button type="button" data-modal-close class="px-4 py-2 rounded-lg text-sm font-medium btn-primary">Done</button>';

  root.innerHTML = `
    <div id="modalBackdrop" class="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
      <div class="bg-surface border border-stone rounded-2xl max-w-2xl w-full max-h-[85vh] flex flex-col shadow-xl overflow-hidden">
        <div class="px-6 py-4 border-b border-stone flex items-center justify-between bg-paper">
          <h3 id="modalTitle" class="font-editorial text-lg font-bold text-ink">${escapeHtml(opts.title)}</h3>
          <button type="button" data-modal-close class="px-2 py-1 rounded-lg hover:bg-stone-2 text-ink-2 text-sm font-semibold" aria-label="Close Modal">✕</button>
        </div>
        <div id="modalBody" class="p-6 overflow-y-auto text-sm space-y-4">${opts.body.value}</div>
        <div id="modalFooter" class="px-6 py-3.5 border-t border-stone bg-paper flex justify-end gap-2">${footerHtml}</div>
      </div>
    </div>
  `;

  root.querySelectorAll('[data-modal-close]').forEach((el) => {
    el.addEventListener('click', closeModal);
  });
  const backdrop = document.getElementById('modalBackdrop');
  backdrop?.addEventListener('click', (e) => {
    if (e.target === backdrop) closeModal();
  });

  if (activeEscHandler) document.removeEventListener('keydown', activeEscHandler);
  activeEscHandler = (e: KeyboardEvent) => {
    if (e.key === 'Escape') closeModal();
  };
  document.addEventListener('keydown', activeEscHandler);

  if (opts.onMount) opts.onMount(root);

  const firstFocusable = root.querySelector<HTMLElement>(
    'input, select, textarea, button:not([data-modal-close])',
  );
  firstFocusable?.focus();
}

export function copyText(text: string): void {
  if (navigator.clipboard?.writeText) {
    navigator.clipboard
      .writeText(text)
      .then(() => showToast('Copied to clipboard'))
      .catch(() => fallbackCopy(text));
  } else {
    fallbackCopy(text);
  }
}

function fallbackCopy(text: string): void {
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.appendChild(ta);
  ta.select();
  try {
    document.execCommand('copy');
    showToast('Copied to clipboard');
  } catch {
    showToast('Could not copy to clipboard', 'error');
  }
  document.body.removeChild(ta);
}
