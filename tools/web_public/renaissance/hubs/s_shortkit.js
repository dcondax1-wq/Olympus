/* Short side + Insiders (wave 12-26, d-short): the words, rows and small charts both pages share. Data goes in as text, never as markup. */
const D = document;
/** true when this page's opening has played in this app open, or motion is reduced: show it finished */
export const rested = () => { try { return !!(window.OlyOnce && window.OlyOnce.instant) || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
export const $ = (id) => D.getElementById(id);
export const el = (tag, cls, text) => { const e = D.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
/** 20261224 or '2026-12-24' -> 'Thu Dec 24' (+ ' 2026') */
export function day(d, year) {
  const s = String(d).replace(/-/g, ''), y = +s.slice(0, 4), m = +s.slice(4, 6), n = +s.slice(6, 8);
  return WD[new Date(Date.UTC(y, m - 1, n)).getUTCDay()] + ' ' + MON[m - 1] + ' ' + n + (year ? ', ' + y : '');
}
export const mon = (m) => MON[+m.slice(5, 7) - 1] + ' ' + m.slice(0, 4);
export const list = (a) => (a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]);
/** when the file was made, in the reader's own clock */
export function made(iso) { const d = new Date(iso); return isNaN(d) ? '' : d.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }); }

const pc = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(1) + '%';
/** 'What NQ did next': rows = group, columns = days after. Every cell carries its count; the last row is the plain base rate. */
export function follow(box, f, names, spans) {
  if (!box) return; box.textContent = '';
  const have = spans.filter((n) => f && f.spans && f.spans[n] && f.spans[n].high && f.spans[n].low);
  if (!have.length) { box.append(el('p', 'sk-p', 'Not enough days yet to say anything.')); return; }
  const t = el('table', 'sk-t is-f'), h = el('tr'); h.append(el('th', '', 'NQ was higher after'));
  for (const n of have) h.append(el('th', '', n === 1 ? '1 day' : n + ' days'));
  t.append(h);
  for (const [k, label] of names) {
    const r = el('tr'); r.append(el('td', '', label));
    for (const n of have) { const c = f.spans[n][k], d = el('td', '', c.up + '%'); d.append(el('small', '', pc(c.avg)), el('small', '', 'of ' + c.n.toLocaleString('en-US'))); r.append(d); }
    t.append(r);
  }
  box.append(t);
}
/** the smallest luck number of the table: the share of 2,000 random shifts that looked at least as good */
export function luck(f) {
  let best = null;
  for (const n in (f && f.spans) || {}) for (const k of ['high', 'low']) { const c = f.spans[n][k]; if (c && c.luck != null && (!best || c.luck < best.p)) best = { p: c.luck, k, n: +n, c, all: f.spans[n].all }; }
  return best;
}
/** a long table shows its first rows; one button opens the rest */
export function shorten(t, n) {
  const rows = [...t.rows].slice(n + 1); if (rows.length < 2) return t;
  rows.forEach((r) => { r.hidden = true; }); const b = el('button', 'sk-more', 'Show all ' + (t.rows.length - 1)); b.type = 'button';
  b.addEventListener('click', () => { rows.forEach((r) => { r.hidden = false; }); b.remove(); }); const box = D.createDocumentFragment(); box.append(t, b); return box;
}
const NS = 'http://www.w3.org/2000/svg';
export const svg = (t, a) => { const e = D.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); return e; };
