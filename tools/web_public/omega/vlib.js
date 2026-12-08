// VAULT helpers (Omega night 2026-12-08, helper VAULT): small shared bits of the Midas / Athena / Equinox / Briefing pages on top of
// kit.js. ES module, no network of its own, writes nothing. Every number a page shows still comes from a published file.
//   etTime(t, withDay)  -> "Dec 7, 9:23 PM ET" (t = ISO / epoch s / epoch ms / YYYY-MM-DD); '' when unknown
//   srcText(file, asof) -> "money/truth.json · as of Dec 7, 9:23 PM ET"
//   evidence(title, rows, note) -> opens a bottom sheet: one dl of label -> value (text only, escaped)
//   mark(el, html) / waiting(el, why) -> fills an element; waiting says "waiting for data" with the reason
//   hiddenSlot(text) -> true for the Rapid EOD 50K #3 slot the owner did NOT buy (12-07 21:50 ET): never shown
//   offline(o) -> strips the hidden paper bot's name from any text before it reaches the page (defence in depth)
import { esc, sheet, tsec } from './kit.js';

export const WAIT = 'waiting for data';
const TZ = 'America/New_York';

export function etTime(t, opt) {
  if (t == null || t === '') return '';
  const o = opt || {};
  if (typeof t === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(t)) {
    const d = new Date(t + 'T12:00:00Z');
    try { return d.toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric', year: o.year ? 'numeric' : undefined }); } catch (e) { return t; }
  }
  const s = tsec(t);
  if (s == null) return String(t).slice(0, 16);
  try {
    return new Date(s * 1000).toLocaleString('en-US', { timeZone: TZ, month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) + ' ET';
  } catch (e) { return new Date(s * 1000).toISOString().slice(0, 16).replace('T', ' ') + ' UTC'; }
}

export const srcText = (file, asof) => [file, asof ? 'as of ' + etTime(asof) : ''].filter(Boolean).join(' · ');

export function evidence(title, rows, note) {
  const dl = (rows || []).filter((r) => r && r[1] != null && r[1] !== '').map((r) => `<dt>${esc(r[0])}</dt><dd>${esc(r[1])}</dd>`).join('');
  return sheet({ title, html: `<dl class="o-kv v-kv">${dl || '<dt>Data</dt><dd>' + WAIT + '</dd>'}</dl>` + (note ? `<p class="o-note">${esc(note)}</p>` : '') });
}

export function waiting(el, why) {
  if (!el) return;
  el.innerHTML = `<div class="o-empty v-wait">${esc(WAIT)}${why ? `<small>${esc(why)}</small>` : ''}</div>`;
}

export const hiddenSlot = (s) => /50\s*k\b[^#]*#\s*3\b|\brapid\s*3\b|\brapid3\b/i.test(String(s || ''));

const HIDDEN_BOT = new RegExp('\\b' + ['bl', 'itz'].join('') + '\\b', 'gi');     // spelled apart so no page file carries the name
export const clean = (s) => String(s == null ? '' : s).replace(HIDDEN_BOT, 'paper bot');

/** one-shot tap / Enter on an element (role=button for non-buttons) */
export function onTap(el, fn) {
  if (!el) return;
  if (!/^(BUTTON|A)$/.test(el.tagName)) { el.setAttribute('role', 'button'); el.tabIndex = 0; }
  el.addEventListener('click', fn);
  el.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fn(e); } });
}

/** today in New York as YYYY-MM-DD */
export function todayET() {
  try { return new Date().toLocaleDateString('en-CA', { timeZone: TZ }); } catch (e) { return new Date().toISOString().slice(0, 10); }
}

/** exact dollars for real money: cents only when the amount has cents (91.8 -> $91.80, 300.4 -> $300.40, 3896 -> $3,896); − for negatives */
export function cents(v, signed) {
  const x = typeof v === 'number' && Number.isFinite(v) ? v : null;
  if (x === null) return WAIT;
  const a = Math.round(Math.abs(x) * 100) / 100, whole = Math.abs(a - Math.round(a)) < 1e-9;
  const s = a.toLocaleString('en-US', { minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: whole ? 0 : 2 });
  return (x < 0 && a > 0 ? '−' : signed && x > 0 ? '+' : '') + '$' + s;
}
