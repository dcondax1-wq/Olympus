/* Shared by the two price hubs, skyline and magnets (wave 12-26, lane d-profile): the small honest charts in the sheet. Text goes in as text. */
import { H } from './hubs.js?v=12';
import { STRIP_HUBS } from './strip.js?v=4';
const DOC = document, NS = ['http', '://www.w3.org/2000/svg'].join('');
export const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
export const svg = (t, a) => { const e = DOC.createElementNS(NS, t); for (const k in a) e.setAttribute(k, String(a[k])); return e; };
export const pct = (x) => (x == null || !isFinite(x) ? '—' : x > 0 && x < 0.005 ? 'under 1%' : Math.round(x * 100) + '%');
export const reg = (id) => { if (!STRIP_HUBS[id]) STRIP_HUBS[id] = { files: ['nq/hubs/' + id + '.json'] }; };      // the freshness line and 'what it means'
export const day = (s) => H.md(s) + ', ' + String(s).slice(0, 4);
/** two bars a row: the thing tested and its plain comparison. rows: [{ k, a, b, n }] in 0..1 */
export function pairs(box, rows, names) {
  if (!box) return; box.textContent = '';
  const key = el('p', 'pk-key'); key.append(el('i', 'a'), DOC.createTextNode(names[0]), el('i', 'b'), DOC.createTextNode(names[1])); box.append(key);
  const top = Math.max(0.01, ...rows.map((r) => Math.max(r.a, r.b)), names[2] || 0);
  for (const r of rows) {
    const d = el('div', 'pk-pair'), t = el('div', 'pk-bars');
    for (const [v, c] of [[r.a, 'a'], [r.b, 'b']]) { const w = el('span', 'pk-bar ' + c); w.style.setProperty('--w', (100 * v / top).toFixed(1) + '%'); w.append(el('i'), el('b', '', r.fmt ? r.fmt(v) : pct(v))); t.append(w); }
    const k = el('p', 'pk-k', r.k); if (r.n) k.append(el('small', '', r.n)); d.append(k, t); box.append(d);
  }
}
/** type a price, get a plain answer: say(value) -> [big, line]. The number stays on the page: nothing is stored or sent */
export function ask(box, start, step, say) {
  if (!box) return; const id = box.id + 'In', lab = el('label', 'pk-lab', 'Any NQ price'), row = el('div', 'pk-ask'), inp = el('input'), out = el('div', 'pk-out'), a = el('b'), b = el('p'); lab.htmlFor = id;
  Object.assign(inp, { id, type: 'text', inputMode: 'decimal', autocomplete: 'off', value: H.int(start) }); out.setAttribute('aria-live', 'polite');
  const val = () => parseFloat(inp.value.replace(/[^0-9.]/g, '')), run = () => { const v = val(), ok = v >= 1000 && v < 100000, r = ok ? say(v) : ['Type a price', 'For example ' + H.int(start) + '.']; a.textContent = r[0]; b.textContent = r[1]; };
  const btn = (s, w) => { const e = el('button', '', s < 0 ? '−' : '+'); e.type = 'button'; e.setAttribute('aria-label', w + ' ' + step + ' points'); e.addEventListener('click', () => { inp.value = H.int((isFinite(val()) ? val() : start) + s * step); run(); }); return e; };
  inp.addEventListener('input', run); inp.addEventListener('focus', () => inp.select()); row.append(btn(-1, 'Lower by'), inp, btn(1, 'Higher by')); out.append(a, b); box.append(lab, row, out); run();
}
export const reducedMotion = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
/** reduced motion: there is no play button, so the hint does not name one */
if (reducedMotion()) { const h = DOC.getElementById('hubHint'); if (h) h.textContent = h.textContent.replace(' · play to fly', ' · slide to fly'); }
/** the entrance plays once per app open; then the page opens finished */
export const firstOpen = (id) => { if (reducedMotion()) return false; try { return window.OlyOnce ? window.OlyOnce.first('hub:' + id) : true; } catch (e) { return false; } };
