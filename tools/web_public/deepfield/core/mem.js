// Deep Field: what this phone remembers. IndexedDB 'deepfield-research' (page and worker share it); a plain Map in node.
//   open() -> { all(store), get(store, key), put(store, row), del(store, key), clear(store), count(store) }
// Stores: exps (key hash) every test · queue (hash) tests waiting · asks (id) his questions with their answers · kv (k) counters ·
//         bars (date) session rows made from his own file · Nothing here ever leaves the phone.
const STORES = { exps: 'hash', queue: 'hash', asks: 'id', kv: 'k', bars: 'date' };
let P = null;
export function open() {
  if (P) return P;
  P = (typeof indexedDB === 'undefined' ? Promise.reject(new Error('no store')) : new Promise((ok, no) => {
    const r = indexedDB.open('deepfield-research', 1);
    r.onupgradeneeded = () => { for (const k in STORES) if (!r.result.objectStoreNames.contains(k)) r.result.createObjectStore(k, { keyPath: STORES[k] }); };
    r.onsuccess = () => { r.result.onversionchange = () => { r.result.close(); P = null; }; ok(r.result); }; r.onerror = () => no(r.error); r.onblocked = () => no(new Error('blocked'));
  })).then((db) => {
    const tx = (s, mode, f) => new Promise((ok, no) => { const t = db.transaction(s, mode), q = f(t.objectStore(s)); t.oncomplete = () => ok(q && q.result); t.onerror = t.onabort = () => no(t.error); });
    return { kept: true, all: (s) => tx(s, 'readonly', (o) => o.getAll()), get: (s, k) => tx(s, 'readonly', (o) => o.get(k)), count: (s) => tx(s, 'readonly', (o) => o.count()),
      put: (s, v) => tx(s, 'readwrite', (o) => { for (const x of Array.isArray(v) ? v : [v]) o.put(x); }), del: (s, k) => tx(s, 'readwrite', (o) => { o.delete(k); }), clear: (s) => tx(s, 'readwrite', (o) => { o.clear(); }) };
  }).catch(() => memory());
  return P;
}
/** private browsing or node: works, but is gone afterwards (kept: false, the page says so) */
export function memory() {
  const m = {}; for (const k in STORES) m[k] = new Map(); const c = (x) => (x === undefined ? undefined : JSON.parse(JSON.stringify(x)));
  return { kept: false, all: async (s) => [...m[s].values()].map(c), get: async (s, k) => c(m[s].get(k)), count: async (s) => m[s].size, put: async (s, v) => { for (const x of Array.isArray(v) ? v : [v]) m[s].set(x[STORES[s]], c(x)); }, del: async (s, k) => { m[s].delete(k); }, clear: async (s) => { m[s].clear(); } };
}
