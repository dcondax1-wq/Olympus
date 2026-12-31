// ONE MEMORY (12-30): "Remember that ..." is kept by the engine (core/tools_memory.py), what he says in passing by memstore.js. This keeps both the same, so My memory shows
// everything he told, and a line he deletes in one place is gone in the other. Nothing leaves the phone: the engine is the one behind this page.
//   oneMemory({ mem, run, storage }) -> { changed, added, removed }       run = OS.run(tool, args)        Test: tests/test_n1230_thread.mjs
// 'jarvis.told' = { v: 1, ids: { engine id: phone id } }
const KEY = 'jarvis.told', MEM = 'jarvis.memory.v1'; let busy = null;
async function go({ mem, run, storage }) {
  const st = storage || localStorage, out = { changed: 0, added: 0, removed: 0 }, r = await run('told_list', {}); if (!r || !r.ok || !Array.isArray(r.lines)) return out;
  let ids = {}; try { const v = JSON.parse(st.getItem(KEY) || '{}'); if (v && v.ids && typeof v.ids === 'object' && !Array.isArray(v.ids)) ids = v.ids; } catch (_) { /* starts new */ }
  const had = st.getItem(MEM) !== null, now = new Set(r.lines.map((x) => x.id)), next = {};
  for (const x of r.lines) {
    if (typeof x.id !== 'string' || typeof x.text !== 'string') continue; const p = ids[x.id];
    if (p && mem.get(p)) { next[x.id] = p; continue; }
    if (p && had) { const y = await run('forget', { id: x.id }); if (y && y.ok) out.removed++; else next[x.id] = p; continue; }      // he deleted it on the page
    const y = mem.remember(x.text); if (y.ok) { next[x.id] = y.item.id; out.added++; }
  }
  // gone in the engine: "forget the ..." was said. An engine that suddenly knows nothing at all is a new one, not a wish
  if (now.size || Object.keys(ids).length < 3) for (const [c, p] of Object.entries(ids)) if (!now.has(c) && !Object.values(next).includes(p) && mem.get(p) && mem.forget(p).ok) out.removed++;
  try { st.setItem(KEY, JSON.stringify({ v: 1, ids: next })); } catch (_) { /* tried again next time */ } out.changed = out.added + out.removed; return out;
}
/** one at a time */
export function oneMemory(o) { busy = (busy || Promise.resolve()).catch(() => {}).then(() => go(o)); return busy; }
export default oneMemory;
