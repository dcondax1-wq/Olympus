/* the small page parts Life map and Streaks share (wave 12-26, d-life): elements by text only, the store, the example switch, coming back to the page */
import * as L from './lifecore.js?v=1';
const Q = new URLSearchParams(location.search);
export const EX = Q.get('example') === '1';
export const LS = (() => { try { return window.localStorage; } catch (e) { return null; } })();
export const $ = (id) => document.getElementById(id);
/** h('button', { class, onclick, text }, ...children): text goes in as text, never as html */
export function h(t, a, ...kids) {
  const e = document.createElement(t);
  for (const k in a || {}) { const v = a[k]; if (v == null || v === false) continue; if (k === 'text') e.textContent = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'css') for (const p in v) e.style.setProperty(p, v[p]); else e.setAttribute(k, v === true ? '' : v); }
  e.append(...kids.filter((x) => x != null && x !== false)); return e;
}
export const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const short = (s, n) => { const a = [...String(s)]; return a.length > n ? a.slice(0, n - 1).join('').trimEnd() + '…' : String(s); };
const raw = () => ['ren.planner.tasks', 'ren.planner.v2', 'ren.money.v1'].map((k) => { try { return LS.getItem(k) || ''; } catch (e) { return ''; } }).join('\u0001');
let sig = raw(), day = L.C.dayOf(new Date());
export const data = () => (EX ? L.example(Date.now()) : L.read(LS));
/** this page wrote the store itself: not a change to come back to */
export const mine = () => { sig = raw(); };
/** another page changed something, or the day turned over: draw it new */
const fresh = () => { if (document.visibilityState === 'visible' && !EX && (raw() !== sig || L.C.dayOf(new Date()) !== day)) location.reload(); };
document.addEventListener('visibilitychange', fresh); addEventListener('storage', fresh); addEventListener('focus', fresh);
export const exampleOn = () => { const q = new URLSearchParams(location.search); q.set('example', '1'); location.search = q; };
export const exampleBar = () => h('p', { class: 'lf-ex' }, h('b', { text: 'An example, not yours. ' }), 'Nothing here is saved.');
export const mineLink = () => h('a', { class: 'lf-btn', href: location.pathname.split('/').pop(), text: 'Back to mine' });
export const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
/** the opening plays once per app open: true = show it finished */
export const seen = () => calm() || Q.get('still') === '1' || Q.has('poster') || !!(window.OlyOnce && window.OlyOnce.instant);
