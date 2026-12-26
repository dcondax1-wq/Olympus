/* Shared by the two cross-market hubs, cryptopulse and dollar (wave 12-26, lane d-crypto): small honest charts for the sheet. Text goes in as text. */
import { H } from './hubs.js?v=10';
import { STRIP_HUBS } from './strip.js?v=3';
const DOC = document, NS = ['http', '://www.w3.org/2000/svg'].join('');
export const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
export const svg = (t, a) => { const e = DOC.createElementNS(NS, t); for (const k in a) e.setAttribute(k, String(a[k])); return e; };
export const $ = (id) => DOC.getElementById(id);
export const pct = (x) => (x == null || !isFinite(x) ? '—' : Math.round(x * 100) + '%');
export const sg = (x, d = 1) => (x == null || !isFinite(x) ? '—' : (+Math.abs(x).toFixed(d) === 0 ? '' : x < 0 ? '−' : '+') + Math.abs(x).toFixed(d) + '%');           // x already in %
export const co = (x) => (x == null || !isFinite(x) ? '—' : (x < 0 ? '−' : '') + Math.abs(x).toFixed(2));
export const day = (s) => H.md(s) + ', ' + String(s).slice(0, 4);
/** the one sentence under the title follows the time slider */
export const say = (t) => { const e = DOC.querySelector('.hub-one'), n = e && e.lastChild; if (n && n.nodeType === 3 && n.data !== t) n.data = t; };
/** the hub's file, or a calm plain sentence when it cannot be read */
export async function file(json, id) { let d = null; try { d = await json('../../nq/hubs/' + id + '.json'); } catch (e) { /* no signal */ } if (!d || !d.days || d.days.length < 150) throw new Error('no signal, or the file is not here yet. The picture is a saved one.'); return d; }
export const reg = (id) => { if (!STRIP_HUBS[id]) STRIP_HUBS[id] = { files: ['nq/hubs/' + id + '.json'] }; };
export const yearOf = (s) => { const y = +s.slice(0, 4), a = Date.UTC(y, 0, 1); return y + (Date.UTC(y, +s.slice(5, 7) - 1, +s.slice(8, 10)) - a) / (Date.UTC(y + 1, 0, 1) - a); };
export const reducedMotion = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
/** the entrance plays once per app open; then the page opens finished */
export const firstOpen = (id) => { if (reducedMotion()) return false; try { return window.OlyOnce ? window.OlyOnce.first('hub:' + id) : true; } catch (e) { return false; } };
export function key(box, names) { const k = el('p', 'xk-key'); for (const [c, t] of names) { const s = el('span'); s.append(el('i', c), DOC.createTextNode(t)); k.append(s); } box.append(k); }
/** share bars with the plain base rate as a tick on the same track: rows [{ k, n, v, base, pm }] in 0..1 */
export function odds(box, rows, words) {
  if (!box) return; box.textContent = ''; key(box, words);
  for (const r of rows) {
    const d = el('div', 'xk-odd'), t = el('div', 'xk-track'), k = el('p', 'xk-k', r.k), v = el('p', 'xk-v', pct(r.v)); k.append(el('small', '', r.n));
    t.style.setProperty('--w', (100 * r.v).toFixed(1) + '%'); t.style.setProperty('--b', (100 * r.base).toFixed(1) + '%'); t.append(el('i'), el('u')); v.append(el('small', '', pct(r.base) + ' ' + (words[1][2] || 'usual')));
    t.setAttribute('role', 'img'); t.setAttribute('aria-label', r.k + ': ' + pct(r.v) + ', ' + words[1][1].toLowerCase() + ' ' + pct(r.base)); d.append(k, v, t); box.append(d);
  }
}
/** a row a year, a dot a line on one shared scale from -1 to 1 */
export function years(box, rows, series) {
  if (!box) return; box.textContent = ''; key(box, series.map((s) => [s.c, s.t]));
  const g = el('div', 'xk-years');
  const X = (v) => (50 + 50 * v).toFixed(1) + '%';
  for (const r of rows) { const l = el('div', 'xk-yr'); l.append(el('b', '', String(r.y))); const t = el('span', 'xk-axis'); series.forEach((s, i) => { const o = el('i', s.c); o.style.left = X(r.v[i]); t.append(o); }); l.append(t);
    l.setAttribute('role', 'img'); l.setAttribute('aria-label', r.y + ': ' + series.map((s, i) => s.t + ' ' + co(r.v[i])).join(', ')); g.append(l); }
  const ax = el('div', 'xk-ends'); ax.append(el('span', '', 'Opposite'), el('span', '', 'No link'), el('span', '', 'In step')); box.append(g, ax);
}
export function rows(box, list) { if (!box) return; box.textContent = ''; for (const [a, b, c] of list) { const li = el('div', 'xk-row'), t = el('p', '', a); if (c) t.append(el('small', '', c)); li.append(t, el('b', '', b)); box.append(li); } }
/** a source that is late by nature says so in the freshness place, calmly; past `max` days it is really old */
export function weekly(asof, why, max) {
  const c = DOC.querySelector('.hub-card'); if (!c || c.querySelector('.hub-fresh')) return; const age = (Date.now() - Date.parse(asof + 'T17:00:00Z')) / 864e5, old = age > max, b = el('div', 'hub-strip'), w = el('div', 'hub-strip-row'), f = el('span', 'hub-fresh is-' + (old ? 'stale' : 'closed'));
  f.append(el('i'), el('span', '', old ? 'Old data · to ' + day(asof) : why + ' · to ' + H.md(asof))); w.append(f); b.append(w); c.insertBefore(b, c.firstChild); DOC.body.classList.add('has-strip');
}
/** reduced motion hides the play button, so the hint does not name one */
if (reducedMotion()) { const h = DOC.getElementById('hubHint'); if (h) h.textContent = h.textContent.replace('play to go back', 'slide to go back'); }
