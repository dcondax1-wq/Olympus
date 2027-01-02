/* JARVIS in the Claude app: the thread of a talk (2027-01-01). The last turns word for word, the older ones in short, nothing dropped.
 * A turn = { q, a, lane, t, open (may stand beside a web search), priv (mail, notes, calendar: this visit only, never stored) }.
 * Kept in his own corner of the page's database (data/users/<id>/_thread), so a talk goes on after the page was closed. Pure but for the `save` it is given. */
const arr = (x) => (Array.isArray(x) ? x : []), cut = (s, n) => { s = String(s == null ? '' : s).trim(); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };
import { alike } from './route.js';
export const KEEP = 14, ROOM = 30000, FRESH_H = 10, LAST = 20000;                                       // turns word for word; letters in all; hours until a new day is a new talk; letters of the newest answer ("make step 9 shorter" needs all of it)
export const since = (ms) => { const m = Math.round(ms / 60000); return m < 1 ? 'a moment ago' : m < 60 ? `${m} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`; };

export function createThread(o) {
  o = o || {}; const now = o.now || (() => Date.now()); let T = [], gist = { open: '', own: '' }, O = [], n = 0, before = '', busy = null, dirty = false, writing = null;
  const load = (d) => {
    if (!d || typeof d !== 'object') return; O = arr(d.opened).filter((x) => x && typeof x.s === 'string').slice(-40).concat(O).slice(-40); n = Math.max(n, +d.n || 0);
    const old = now() - (+d.t || 0) > FRESH_H * 3600e3, g = d.gist || {};
    if (T.length) return;                                                                 // he already talks: today's words win
    if (old) { before = cut(g.open || arr(d.turns).filter((x) => x && x.open).slice(-3).map((x) => x.q).join('; '), 500); return; }
    gist = { open: cut(g.open, 3000), own: cut(g.own, 3000) }; T = arr(d.turns).filter((x) => x && typeof x.q === 'string' && typeof x.a === 'string').slice(-KEEP);
  };
  const dump = () => ({ t: now(), n, gist, opened: O.slice(-40), turns: T.filter((x) => !x.priv).slice(-KEEP).map((x, i, L) => ({ q: cut(x.q, 2000), a: cut(x.a, i === L.length - 1 ? LAST : 4000), lane: x.lane, t: x.t, open: !!x.open, ...(x.thing ? { thing: x.thing } : {}), ...(x.kind ? { kind: x.kind } : {}), ...(x.title ? { title: x.title } : {}), ...(x.src && i > L.length - 4 ? { src: x.src } : {}) })) });
  /* one write at a time, the newest state last */
  function save() { if (!o.save) return; dirty = true; if (writing) return; writing = (async () => { while (dirty) { dirty = false; try { await o.save(dump()); } catch (e) { /* this visit only */ } } writing = null; })(); }
  const size = () => T.reduce((s, x) => s + x.q.length + x.a.length, 0);
  function add(x) { T.push({ t: now(), ...x }); n++; if (x.open && x.head) O.push({ s: x.head, open: 1 }); else if (x.head && !x.priv) O.push({ s: x.head }); while (O.length > 40) O.shift(); save(); }
  /** the oldest turns into a few lines; `short(text)` is the smallest model; if it fails nothing is lost, it is tried again after the next answer */
  async function squeeze(short) {
    if (busy || (T.length <= KEEP && size() < ROOM)) return busy; const k = Math.max(4, T.length - 8), old = T.slice(0, k).filter((x) => !x.priv); if (!old.length) { T = T.slice(k); return null; }
    busy = (async () => { try {
      for (const own of [false, true]) { const L = old.filter((x) => !x.open === own); if (!L.length) continue; const key = own ? 'own' : 'open', s = await short(`${gist[key] ? 'SO FAR: ' + gist[key] + '\n\n' : ''}${L.map((x) => `HIM: ${cut(x.q, 1200)}\nJARVIS: ${cut(x.a, 1800)}`).join('\n\n')}`); if (!s) return; gist[key] = cut(s, 3000); }
      T = T.slice(k); save();
    } catch (e) { /* next time */ } finally { busy = null; } })(); return busy;
  }
  return {
    load, add, squeeze, patch(key, x) { const t = T.find((y) => y.key === key); if (t) { Object.assign(t, x); save(); } return !!t; }, save, dump, all: () => T.slice(), get last() { return T[T.length - 1] || null; }, get size() { return T.length; }, get count() { return n; }, get before() { return before; },
    /** what one call may see: a call that can search the web gets only the open turns */
    turns(lane) { const L = lane === 'mail' ? T : lane === 'own' ? T.filter((x) => !x.priv) : T.filter((x) => x.open && !x.priv), out = []; let left = ROOM; for (const x of L.slice().reverse()) { const a = cut(x.a, out.length ? 4000 : LAST); left -= x.q.length + a.length; if (left < 0) break; out.unshift({ role: 'user', content: x.q }, { role: 'assistant', content: a }); } return out; },
    gist(lane) { return lane === 'own' || lane === 'mail' ? [gist.open, gist.own].filter(Boolean).join('\n') : gist.open; },
    opened(lane) { return O.filter((x) => x.open || lane === 'own' || lane === 'mail').map((x) => x.s); },
    same(q, lane) { for (const x of T.slice().reverse()) if (!x.priv && (x.open || lane === 'own') && alike(x.q, q) > 0.74) return { q: x.q, a: cut(x.a, 400), ago: since(now() - x.t) }; return null; },
    clear() { const g = T.filter((x) => x.open).slice(-3).map((x) => x.q).join('; '); before = cut(g, 300); T = []; gist = { open: '', own: '' }; save(); },
  };
}
