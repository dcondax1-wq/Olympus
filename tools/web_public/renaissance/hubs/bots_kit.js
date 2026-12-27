/* Shared by the two hubs of the rules' own history, tradesky and graveyard (wave 12-26, lane d-bots): small honest charts for the sheet. Text goes in as text. */
import { H, THREE } from './hubs.js?v=10';
import { STRIP_HUBS } from './strip.js?v=3';
const DOC = document;
export const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
export const $ = (id) => DOC.getElementById(id);
export const reg = (id) => { if (!STRIP_HUBS[id]) STRIP_HUBS[id] = { files: ['nq/hubs/' + id + '.json'] }; };      // the freshness line and 'what it means'
export const day = (s) => H.md(s) + ', ' + String(s).slice(0, 4);
export const R = (x, d = 0) => (x == null || !isFinite(x) ? '—' : (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }) + ' R');
export const reduced = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
/** the entrance plays once per app open; then the page opens finished */
export const firstOpen = (id) => { if (reduced()) return false; try { return window.OlyOnce ? window.OlyOnce.first('hub:' + id) : true; } catch (e) { return false; } };
/** bars around a zero line. rows: [{ k, n, v, s }] v = the number, s = its text; [mark] = a second quieter bar { v, s } */
export function zero(box, rows, o = {}) {
  if (!box) return; box.textContent = '';
  const all = rows.flatMap((r) => [r.v, r.w == null ? 0 : r.w]), hi = Math.max(0, ...all), lo = Math.min(0, ...all), sp = hi - lo || 1, z = 100 * -lo / sp;
  if (o.names) { const k = el('p', 'bk-key'); o.names.forEach((n, i) => k.append(el('i', i ? 'b' : 'a'), DOC.createTextNode(n))); box.append(k); }
  const ol = el('ul', 'bk-rows'); box.append(ol);
  for (const r of rows) {
    const li = el('li'), t = el('div', 'bk-track'); t.style.setProperty('--z', z.toFixed(1) + '%');
    const bar = (v, c) => { const b = el('i', c + (v < 0 ? ' neg' : '')); b.style.left = (v < 0 ? z + 100 * v / sp : z).toFixed(1) + '%'; b.style.width = Math.max(0.6, 100 * Math.abs(v) / sp).toFixed(1) + '%'; t.append(b); };
    bar(r.v, 'a'); if (r.w != null) { bar(r.w, 'b'); t.classList.add('two'); }
    const k = el('span', 'bk-k', r.k); if (r.n) k.append(el('small', '', r.n));
    li.append(k, t, el('b', '', r.s)); ol.append(li);
  }
}
/** one row of choices, one pressed */
export function seg(box, names, on, first = 0) {
  if (!box) return () => {}; box.textContent = '';
  const B = names.map((n, i) => { const b = el('button', '', n); b.type = 'button'; b.addEventListener('click', () => pick(i)); box.append(b); return b; });
  const pick = (i, quiet) => { B.forEach((b, j) => b.setAttribute('aria-pressed', String(i === j))); if (!quiet) on(i); };
  pick(first, true); return pick;
}
/** lines with their own birthday: per piece two ends, a colour, [day, along0, along1, tag] and a width. U is shared, mir = the copy in the water */
export function trails(A, B, C, D, S, U, mir) {
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  const add = (n, a, k) => g.setAttribute(n, new THREE.InstancedBufferAttribute(a, k)); add('iA', A, 3); add('iB', B, 3); add('iC', C, 3); add('iD', D, 4); add('iS', S, 1); g.instanceCount = S.length;
  return { g, U: { ...U, uMir: { value: mir ? 1 : 0 } } };
}
export { H, THREE, DOC };
