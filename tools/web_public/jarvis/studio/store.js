// What is kept of every made thing, on this device only: the record (spec), never a page with pictures in it. Small things in localStorage 'jarvis.studio'; big ones (what the AI wrote, his own photos) in the database 'jarvis-studio'.
//   ENTRY { id, kind, title, at, v, pos, hist: [{ spec, said, at, big? }] }          hist[pos] is what stands; undo and redo only move pos. 30 things, 24 steps each: the oldest goes first
const KEY = 'jarvis.studio', MANY = 30, STEPS = 24;
export function createStore(o = {}) {
  const LS = o.storage || (typeof localStorage !== 'undefined' ? localStorage : null), now = o.now || Date.now, mem = new Map(); let S = null, full = false;
  const load = () => { if (S) return S; try { S = JSON.parse(LS.getItem(KEY)); } catch (e) { S = null; } if (!S || !Array.isArray(S.list)) S = { cur: '', n: 0, list: [] }; return S; };
  const save = () => { const s = load(); for (let cut = 0; cut < 6; cut++) { try { LS.setItem(KEY, JSON.stringify(s)); full = false; return true; } catch (e) { const L = s.list.slice().sort((a, b) => a.at - b.at).find((x) => x.id !== s.cur && x.hist.length > 1); if (L) { L.hist = [L.hist[L.pos]]; L.pos = 0; } else if (s.list.length > 3) s.list = s.list.filter((x) => x.id === s.cur || x !== s.list[s.list.length - 1]); else break; } } full = true; return false; };
  /* the big part: a tiny key-value store; without it (private window) this page still has it until it closes */
  let db = null; const idb = () => db || (db = new Promise((ok) => { try { const r = indexedDB.open('jarvis-studio', 1); r.onupgradeneeded = () => r.result.createObjectStore('big'); r.onsuccess = () => ok(r.result); r.onerror = r.onblocked = () => ok(null); } catch (e) { ok(null); } }));
  const run = async (mode, f) => { const d = await idb(); if (!d) return null; return new Promise((ok) => { try { const r = f(d.transaction('big', mode).objectStore('big')); r.onsuccess = () => ok(r.result === undefined ? null : r.result); r.onerror = () => ok(null); } catch (e) { ok(null); } }); };
  const big = { get: async (k) => mem.get(k) || run('readonly', (s) => s.get(k)), set: async (k, v) => { mem.set(k, v); await run('readwrite', (s) => s.put(v, k)); }, del: async (k) => { mem.delete(k); await run('readwrite', (s) => s.delete(k)); } };
  const id = () => `m${now().toString(36)}${Math.floor(Math.random() * 1296).toString(36).padStart(2, '0')}`, get = (x) => load().list.find((e) => e.id === x) || null;
  return {
    big, get, full: () => full, list: () => load().list.slice().sort((a, b) => b.at - a.at), cur: () => get(load().cur), count: () => { const s = load(); s.n = (s.n || 0) + 1; save(); return s.n - 1; }, pick: (x) => { const s = load(); s.cur = x || ''; const e = get(x); if (e) e.at = now(); save(); return e; },
    add(kind, title, spec, said = '') { const s = load(), e = { id: id(), kind, title, at: now(), v: 1, pos: 0, hist: [{ spec, said, at: now() }] }; s.list = [e, ...s.list.sort((a, b) => b.at - a.at)].slice(0, MANY); s.cur = e.id; save(); return e; },
    step(e, spec, said, title, more) { e.hist = [...e.hist.slice(0, e.pos + 1), { spec, said, at: now(), ...(more || {}) }]; if (e.hist.length > STEPS) e.hist = [e.hist[0], ...e.hist.slice(e.hist.length - STEPS + 1)]; e.pos = e.hist.length - 1; e.v = (e.v || 1) + 1; e.at = now(); if (title) e.title = title; load().cur = e.id; save(); return e; },
    move(e, to) { if (to < 0 || to >= e.hist.length) return null; e.pos = to; e.at = now(); e.v = (e.v || 1) + 1; const t = e.hist[to].spec && (e.hist[to].spec.name || e.hist[to].spec.title); if (t) e.title = t; save(); return e.hist[to]; },
    drop(x) { const s = load(), e = get(x); s.list = s.list.filter((y) => y.id !== x); if (s.cur === x) s.cur = ''; save(); if (e) for (const h of e.hist) if (h.big) big.del(h.big); return e; }, back(e) { const s = load(); if (!get(e.id)) { s.list.unshift(e); save(); } return e; }, save,
  };
}
