/* Storm + Bubble (wave 12-26, d-fear): the two small things both pages draw behind More, a table and a line. Every value goes in as text. */
const NS = 'http://www.w3.org/2000/svg';
export const box = (id) => { const b = document.getElementById(id); b.textContent = ''; return b; };
export const pct = (v) => (v == null ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) + '%');
export const long = (d) => ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][+d.slice(5, 7) - 1] + ' ' + d.slice(0, 4);
/** table(['', 'A'], [{ c: ['row', '1', ['+2%', 'small print']], hot }]) */
export function table(head, rows) {
  const t = document.createElement('table'); t.className = 'dc-t';
  const row = (cells, el, hot) => { const r = document.createElement('tr'); if (hot) r.className = 'is-hot';
    cells.forEach((c) => { const d = document.createElement(el), [a, b] = Array.isArray(c) ? c : [c]; d.textContent = a; if (el === 'th') d.scope = 'col'; if (b) { const s = document.createElement('small'); s.textContent = b; d.append(s); } r.append(d); }); return r; };
  const h = document.createElement('thead'), b = document.createElement('tbody'); h.append(row(head, 'th')); rows.forEach((r) => b.append(row(r.c, 'td', r.hot))); t.append(h, b); return t;
}
/** one line with a dashed level and a few named points: line({ v, level, levelK, marks: [{ i, k }], x: [{ i, k }], label }) */
export function line({ v, level, levelK, marks = [], x = [], label }) {
  const w = 480, h = 190, top = 30, bot = 26, hi = Math.max(...v) * 1.04, X = (i) => i / (v.length - 1) * (w - 12) + 6, Y = (z) => top + (1 - z / hi) * (h - top - bot);
  const s = document.createElementNS(NS, 'svg'), el = (n, a, txt) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (txt) e.textContent = txt; s.append(e); return e; };
  s.setAttribute('viewBox', `0 0 ${w} ${h}`); s.setAttribute('class', 'fr-c'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', label);
  el('line', { x1: 0, x2: w, y1: Y(0), y2: Y(0), class: 'ax' });
  if (level != null) { el('line', { x1: 0, x2: w, y1: Y(level), y2: Y(level), class: 'z' }); el('text', { x: 6, y: Y(level) - 7 }, levelK); }
  el('path', { d: v.map((z, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(z).toFixed(1)).join('') });
  marks.forEach((m) => { el('circle', { cx: X(m.i), cy: Y(v[m.i]), r: 4.5 }); const end = X(m.i) > w - 90; el('text', { x: end ? w : X(m.i), y: (end ? Y(Math.max(...v.slice(-24))) : Y(v[m.i])) - 11, class: 'k', 'text-anchor': end ? 'end' : 'middle' }, m.k); });
  x.forEach((m) => el('text', { x: X(m.i), y: h - 6, 'text-anchor': m.i < 8 ? 'start' : 'middle' }, m.k));
  return s;
}
