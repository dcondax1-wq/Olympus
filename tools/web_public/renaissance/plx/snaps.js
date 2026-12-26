/* A copy of the planner each day, kept on this phone (wave 12-26, p-host): the first time it is opened that day, the last 14 days stay.
 * IndexedDB, so the copies take no room from the planner's own storage. Nothing is sent anywhere. Every call is safe: no database = no copies. */
const NAME = window.PLX_DEV ? 'olympus-planner-days-dev' : 'olympus-planner-days', KEEP = 14;
let dbp = null;
const db = () => (dbp = dbp || new Promise((ok, no) => { const r = indexedDB.open(NAME, 1); r.onupgradeneeded = () => r.result.createObjectStore('days', { keyPath: 'day' }); r.onsuccess = () => { r.result.onversionchange = () => r.result.close(); ok(r.result); }; r.onerror = () => no(r.error); r.onblocked = () => no(new Error('blocked')); }));
const tx = async (mode, fn) => { const d = await db(); return new Promise((ok, no) => { const t = d.transaction('days', mode), r = fn(t.objectStore('days')); t.oncomplete = () => ok(r && r.result); t.onerror = () => no(t.error); t.onabort = () => no(t.error); }); };
/** newest first: [{ day, at, tasks, data }] */
export async function list() { try { return ((await tx('readonly', (s) => s.getAll())) || []).sort((a, b) => b.day.localeCompare(a.day)); } catch (e) { return []; } }
/** keep today's copy once; true when it was written now */
export async function keep(day, make) {
  try {
    if (await tx('readonly', (s) => s.getKey(day))) return false;
    const data = make(); if (!Object.keys(data.keys).length) return false;
    let tasks = 0; try { tasks = JSON.parse(data.keys['ren.planner.tasks']).length; } catch (e) { /* no list yet */ }
    await tx('readwrite', (s) => s.put({ day, at: Date.now(), tasks, data }));
    const days = ((await tx('readonly', (s) => s.getAllKeys())) || []).sort(); if (days.length > KEEP) await tx('readwrite', (s) => { days.slice(0, days.length - KEEP).forEach((d) => s.delete(d)); });
    return true;
  } catch (e) { return false; }
}
