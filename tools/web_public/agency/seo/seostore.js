/* Where the SEO service keeps things: ONLY on this device. Facts, ticks and numbers in localStorage 'olympus.agency.seo'; the saved web pages (big) in IndexedDB. */
import * as C from './seocore.js?v=1';
const K = 'olympus.agency.seo';
export const SAMPLE = { sample: true, name: 'Sample Creek Plumbing', trade: 'plumber', phone: '(301) 555-0142', email: 'office@example.com', address: '100 Sample Creek Road', town: 'Frederick', state: 'MD', zip: '21701', domain: 'samplecreek.example.com', hours: 'Mo-Fr 07:00-17:00; Sa 08:00-12:00',
  tagline: 'Plumbing repairs with the price agreed first', about: 'We fix leaks, drains and water heaters in and around Frederick. You get a written price before any work starts.', services: [['Leak repair', 'Find it, fix it, dry it out'], ['Drain cleaning', 'Kitchen, bath and main lines'], ['Water heaters', 'Repair and replacement']], areas: ['Walkersville', 'Middletown'] };
export const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); };
let mem = null;
export function load() {
  if (mem) return mem; let s = null; try { s = JSON.parse(localStorage.getItem(K) || 'null'); } catch (e) { /* unreadable: start fresh in memory */ }
  mem = s && typeof s === 'object' && s.clients && typeof s.clients === 'object' ? s : { v: 1, cur: 'sample', agency: '', clients: {} };
  if (!mem.clients.sample) mem.clients.sample = { biz: SAMPLE }; mem.clients.sample.biz = SAMPLE;
  if (!mem.clients[mem.cur]) mem.cur = 'sample'; return mem;
}
export function save() { try { localStorage.setItem(K, JSON.stringify(mem)); return true; } catch (e) { return false; } }
export const cur = () => load().clients[load().cur];
/* saved pages */
const box = new Map(); let dbp;
function db() { return dbp || (dbp = new Promise((ok) => { try { const r = indexedDB.open('olympus-agency-seo', 1); r.onupgradeneeded = () => r.result.createObjectStore('pages'); r.onsuccess = () => ok(r.result); r.onerror = r.onblocked = () => ok(null); } catch (e) { ok(null); } })); }
const run = (mode, f) => db().then((d) => (d ? new Promise((ok) => { try { const t = d.transaction('pages', mode), r = f(t.objectStore('pages')); t.oncomplete = () => ok(r.result); t.onerror = t.onabort = () => ok(undefined); } catch (e) { ok(undefined); } }) : undefined));
export async function putPage(id, which, html) { const k = id + ':' + which; if (html == null) box.delete(k); else box.set(k, html); await run('readwrite', (s) => (html == null ? s.delete(k) : s.put(html, k))); }
export async function getPage(id, which) {
  const k = id + ':' + which; if (box.has(k)) return box.get(k);
  let h = await run('readonly', (s) => s.get(k));
  if (h == null && id === 'sample' && which === 'before') { try { const r = await fetch('sample.html'); if (r.ok) h = await r.text(); } catch (e) { /* no signal */ } }
  if (h != null) box.set(k, h); return h ?? null;
}
/* everything one client's screens need, always measured again from the saved page */
export async function look(id) {
  const c = load().clients[id], before = await getPage(id, 'before'), later = await getPage(id, 'after'), more = await getPage(id, 'more'); if (!before) return { c, before: null };
  const A = C.audit(before, c.biz), fx = C.fixPage(before, c.biz), copy = C.audit(fx.html, c.biz), Z = later ? C.audit(later, c.biz) : null; let all = null; try { all = more ? C.siteCheck([{ name: 'Home', html: before }, ...JSON.parse(more)]) : null; } catch (e) { /* unreadable: the home page still counts */ }
  return { c, before, A, fx, copy, Z, all, end: Z || copy, kind: Z ? 'live' : 'copy' };
}
