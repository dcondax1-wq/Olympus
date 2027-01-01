// KILLED THE INSTANT HE HEARS "NOTED" (MEMORY, 2027-01-01): a browser writes localStorage to the disk seconds later, so a phone that kills the page right after an answer lost the line (5 of 5 in a test).
//   kept(text, storage)  the same text, at once and safely, into this device's own IndexedDB ("olympus-memory", one record)      called by every save in memstore.js
//   settled()            resolves when the last one is on the disk (1.5 s at most): an answer that says "Noted" waits for it
//   ready                resolves when a line lost that way is back, at the start of a page
// The copy is never older than what he sees: a forgotten line is gone from it too, and when he clears this phone's data the copy is cleared at the next opening. Nothing leaves the device.
export const REV = 'jarvis.memory.rev', KEY = 'jarvis.memory.v1';
const LS = (() => { try { return typeof localStorage !== 'undefined' && typeof indexedDB !== 'undefined' ? localStorage : null; } catch (_) { return null; } })();
const rev = () => +(LS.getItem(REV) || 0) || 0;
let had = null; if (LS) try { had = LS.getItem(REV); if (had === null) LS.setItem(REV, '0'); } catch (_) { /* full, or closed by the browser */ }
let base = null; const db = () => base || (base = new Promise((ok, no) => { const q = indexedDB.open('olympus-memory', 1); q.onupgradeneeded = () => q.result.createObjectStore('k'); q.onsuccess = () => { q.result.onversionchange = () => { q.result.close(); base = null; }; ok(q.result); }; q.onerror = () => { base = null; no(q.error); }; }));
const act = async (mode, f) => { const d = await db(); return new Promise((ok, no) => { const t = d.transaction('k', mode, { durability: 'strict' }), q = f(t.objectStore('k')); t.oncomplete = () => ok(q && q.result); t.onerror = t.onabort = () => no(t.error); }); };
let last = Promise.resolve(), next = null;
export function kept(text, storage) {
  if (!LS || storage !== LS) return; const r = Math.max(Date.now(), rev() + 1); try { LS.setItem(REV, String(r)); } catch (_) { /* full: the text itself went in, the copy still gets it */ }
  const go = !next; next = { r, text }; if (go) last = last.then(() => ready).then(() => { const x = next; next = null; return act('readwrite', (s) => s.put(x, 'mem')); }).catch(() => { next = null; });
}
export const settled = () => Promise.race([last, new Promise((r) => setTimeout(r, 1500))]);
export const ready = !LS ? Promise.resolve(false) : Promise.race([(async () => {
  const c = await act('readonly', (s) => s.get('mem')); if (!c) return false; const t = LS.getItem(KEY);
  if (had === null || (t === null && c.r <= rev())) { await act('readwrite', (s) => s.delete('mem')); return false; }      // he cleared this phone's data: the copy goes too
  if (c.r <= rev()) return false; LS.setItem(KEY, c.text); LS.setItem(REV, String(c.r)); return true;
})().catch(() => false), new Promise((r) => setTimeout(r, 3000, false))]);
