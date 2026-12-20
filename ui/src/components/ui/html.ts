/**
 * Safe HTML tagged template literal.
 * Every interpolated value is HTML-escaped unless explicitly wrapped with `raw()`.
 */
export interface SafeHtml {
  readonly __safe: true;
  readonly value: string;
}

const ESCAPE_MAP: Record<string, string> = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
};

export function escapeHtml(input: unknown): string {
  return String(input ?? '').replace(/[&<>"']/g, (ch) => ESCAPE_MAP[ch] ?? ch);
}

export function raw(trusted: string): SafeHtml {
  return { __safe: true, value: trusted };
}

function isSafeHtml(value: unknown): value is SafeHtml {
  return (
    typeof value === 'object' &&
    value !== null &&
    '__safe' in value &&
    (value as SafeHtml).__safe === true
  );
}

function stringifyPart(part: unknown): string {
  if (part === null || part === undefined || part === false) return '';
  if (Array.isArray(part)) return part.map(stringifyPart).join('');
  if (isSafeHtml(part)) return part.value;
  return escapeHtml(part);
}

export function html(strings: TemplateStringsArray, ...values: unknown[]): SafeHtml {
  let out = '';
  for (let i = 0; i < strings.length; i += 1) {
    out += strings[i];
    if (i < values.length) {
      out += stringifyPart(values[i]);
    }
  }
  return raw(out);
}
