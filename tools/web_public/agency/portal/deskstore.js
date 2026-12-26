// ONE CLIENT LIST for the whole agency (fresh eyes, 12-26): the closing room, Agency HQ and "Run the agency" put clients on the client desk through here,
// so a client is typed once. The list is the desk's own (localStorage 'agency.clients.v1'). Nothing is sent. tests/test_w26_v-agency.mjs
import * as K from './clientcore.js?v=1';
import { slug, phoneDigits } from '../intake/intakecore.js?v=1';
export const KEY = 'agency.clients.v1';
export { K };
let B = null;
export async function book() { if (!B) { const r = await fetch(new URL('book.json', import.meta.url)); if (!r.ok) throw new Error('book'); B = await r.json(); } return B; }
/** the desk's list, every field checked. Throws when a saved list is there but cannot be read: it is never written over. */
export function read(raw = localStorage.getItem(KEY)) { if (!raw) return []; const o = JSON.parse(raw); return (o && Array.isArray(o.list) ? o.list : []).map(K.clean).filter(Boolean); }
export function write(list) { localStorage.setItem(KEY, JSON.stringify({ v: 1, t: Date.now(), list })); }
const low = (s) => String(s || '').trim().toLowerCase();
/** the same business: the same name, and nothing that says otherwise (another town, or another phone when no town is known) */
export function find(list, it) {
  return list.find((p) => { const a = p.intake; if (!!p.sample !== !!it.sample || slug(a.name) !== slug(it.name)) return false;
    if (a.town && it.town) return low(a.town) === low(it.town); const x = phoneDigits(a.phone), y = phoneDigits(it.phone); return !x || !y || x === y; });
}
const empty = (v) => v === undefined || v === null || v === '' || (Array.isArray(v) && !v.length);
/** two client files -> one: `first` wins, the other only fills what `first` leaves empty */
export function merge(first, other) { const o = { ...first }; for (const [k, v] of Object.entries(other)) if (empty(o[k]) && !empty(v)) o[k] = v; if (o.domain) delete o.needdomain; return o; }
/** a package or a way to pay, kept the same in the project and in its client file */
export function setPlan(p, pkg, pay) { p.pkg = pkg; p.pay = pkg === 'starter' && pay === 'no_upfront' ? 'no_upfront' : 'standard'; p.intake.package = pkg; if (p.pay === 'no_upfront') p.intake.pay = 'none'; else delete p.intake.pay; return p; }
/** Put a client on a list (pure). Already there: only empty details are filled, and the plan follows until the first payment is ticked. */
export function putIn(list, intake, B, day = K.today()) {
  const n = K.newProject(intake, B, day), old = find(list, n.intake);
  if (!old) { while (list.some((x) => x.id === n.id)) n.id += 'x'; list.push(n); return { p: n, isNew: true }; }
  const kept = { pkg: old.pkg, pay: old.pay }; old.intake = merge(old.intake, n.intake);
  if (old.done.deposit) setPlan(old, kept.pkg, kept.pay); else setPlan(old, n.pkg, n.pay);
  return { p: old, isNew: false };
}
export async function put(intake) { const b = await book(), list = read(), r = putIn(list, intake, b); write(list); return r; }
/** taking a yes back: the client leaves the desk only if nothing was done there yet */
export function untouched(p) { return Object.keys(p.done).every((k) => k === 'details') && !p.note && !p.msg && !p.links.draft && !p.links.site && !Object.keys(p.months).length; }
export function drop(id) { const list = read(), p = list.find((x) => x.id === id); if (!p) return true; if (!untouched(p)) return false; write(list.filter((x) => x !== p)); return true; }
