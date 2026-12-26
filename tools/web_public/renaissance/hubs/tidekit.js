/* Tide + Stress (wave 12-26, d-tide): the small pieces both pages share: a table, a line chart, a bar chart, signed numbers. */
const DOC = document, NS = ['http', '://www.w3.org/2000/svg'].join('');
export const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
export const sign = (v, d = 0, u = '') => { const a = Math.abs(v).toFixed(d); return (+a === 0 ? '' : v > 0 ? '+' : '−') + a + u; };
export const box = (id) => DOC.getElementById(id);
export function table(head, rows) {
  const t = el('table', 'dc-t'), h = el('tr'); head.forEach((x) => h.append(el('th', '', x))); t.append(h);
  for (const r of rows) {
    const tr = el('tr', r.hot ? 'is-hot' : '');
    r.c.forEach((x) => { const td = el('td'); if (Array.isArray(x)) { td.append(DOC.createTextNode(x[0])); if (x[1]) td.append(el('small', '', x[1])); if (x[2]) td.className = x[2]; } else td.textContent = x; tr.append(td); });
    t.append(tr);
  }
  return t;
}
function svg(w, h, label) {
  const s = DOC.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 ' + w + ' ' + h); s.setAttribute('class', 'td-c'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', label);
  const add = (t, a, x) => { const e = DOC.createElementNS(NS, t); for (const k in a) e.setAttribute(k, String(a[k])); if (x != null) e.textContent = x; s.append(e); return e; };
  return { s, add };
}
/** one line in its own panel: o = { v, cls, name, last, marks: [[index, word]], zero, band } */
export function line(into, o) {
  const W = 360, h = o.h || 116, T = 26, B = o.marks ? 24 : 8, R = 6, v = o.v, ok = v.filter((q) => q != null), n = v.length;
  let lo = Math.min(...ok), hi = Math.max(...ok); if (o.zero != null) { lo = Math.min(lo, o.zero); hi = Math.max(hi, o.zero); }
  const p = (hi - lo) * 0.06 || 1; lo -= p; hi += p;
  const x = (i) => i / (n - 1) * (W - R - 2) + 1, y = (q) => T + (hi - q) / (hi - lo) * (h - T - B), { s, add } = svg(W, h, o.label);
  if (o.zero != null) add('line', { class: 'z', x1: 0, x2: W, y1: y(o.zero), y2: y(o.zero) });
  for (const [i, w] of o.marks || []) { add('line', { class: 'ax', x1: x(i), x2: x(i), y1: T, y2: h - B }); add('text', { x: Math.max(16, x(i)), y: h - 6, 'text-anchor': i > n * 0.95 ? 'end' : 'middle' }, w); }
  let d = '', pen = false; v.forEach((q, i) => { if (q == null) { pen = false; return; } d += (pen ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(q).toFixed(1); pen = true; });
  add('path', { class: o.cls || 'a', d }); let k = n - 1; while (v[k] == null) k--; add('circle', { class: o.cls || 'a', cx: x(k), cy: y(v[k]), r: 3.5 });
  add('text', { x: 0, y: 14 }, o.name); add('text', { class: 'k', x: W, y: 14, 'text-anchor': 'end' }, o.last);
  into.append(s);
}
/** plain bars with their number on top: rows = [[word, value, text]] */
export function bars(into, rows, label) {
  const W = 360, h = 132, B = 24, T = 22, m = Math.max(...rows.map((r) => r[1])), bw = W / rows.length, { s, add } = svg(W, h, label);
  rows.forEach((r, i) => { const t = r[1] / m * (h - B - T), x = i * bw + 6; add('rect', { class: i === rows.length - 1 ? 'is-k' : '', x, width: bw - 12, y: h - B - t, height: t, rx: 3 }); add('text', { class: 'k', x: x + bw / 2 - 6, y: h - B - t - 7, 'text-anchor': 'middle' }, r[2]); add('text', { x: x + bw / 2 - 6, y: h - 6, 'text-anchor': 'middle' }, r[0]); });
  into.append(s);
}
/** where each new year starts in a list of days, as chart marks */
export const years = (d, every = 1) => { const o = []; d.forEach((x, i) => { if (i && x.slice(0, 4) !== d[i - 1].slice(0, 4) && +x.slice(0, 4) % every === 0) o.push([i, x.slice(0, 4)]); }); return o; };
/** Stress: the word beside a part, and how far its crack reaches (0 = whole, 1 = the edge of its glass). Both come from the same place in the part's own
 *  history (q = % of days that were calmer), so the picture can never disagree with the word: a chip while calm, modest while normal, at RING where
 *  strained begins (75%), and from there evenly with the reading v, from p75 to the worst week on file. */
export const RING = 0.4;
export const word = (q) => (q >= 75 ? 'strained' : q >= 40 ? 'normal' : 'calm');
export const crack = (q, v, p75, worst) => (q < 75 ? RING * (0.1 + 0.9 * Math.pow(q / 75, 1.7)) : RING + (1 - RING) * Math.max(0, Math.min(1, (v - p75) / (worst - p75))));
