// TOP 100 pages: loading + this phone's own notes (shared by top100.js and audit.js). Reads this site's files only; sends nothing.
import * as C from './top100core.js?v=1';
export const get = (k) => localStorage.getItem(k);
export function h(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
export const link = (cls, text, href, out) => { const a = h('a', cls, text); a.href = href; if (out) { a.target = '_blank'; a.rel = 'noopener noreferrer'; } return a; };
export async function json(url, ms = 8000) {
  const ac = new AbortController(), t = setTimeout(() => ac.abort(), ms);
  try { const r = await fetch(url, { cache: 'no-cache', signal: ac.signal }); return r.ok ? await r.json() : null; } catch (_) { return null; } finally { clearTimeout(t); }
}
export const obj = (k) => { try { const j = JSON.parse(get(k) || '{}'); return j && typeof j === 'object' ? j : {}; } catch (_) { return {}; } };
export const nowMs = () => { const q = /[?&]now=(\d{12,13})\b/.exec(location.search); return q ? +q[1] : Date.now(); };
export function notes() {
  let dnc; try { dnc = C.doNotContact(get); } catch (_) { dnc = { ids: new Set(), phones: new Set(), names: new Set(), n: 0, broken: ['storage'] }; }
  return { marks: obj(C.MARK_KEY), touches: (obj(C.TOUCH_KEY).touches) || {}, dnc };
}
export const ctxFor = (r, N, rules, contact) => ({ mark: N.marks[r.id], touches: N.touches[r.id], contact, dnc: N.dnc, rules, nowMs: nowMs() });
const towns = {};
const tel = (p) => { const d = String(p || '').replace(/\D/g, '').replace(/^1(?=\d{10}$)/, ''); return d.length === 10 ? `(${d.slice(0, 3)}) ${d.slice(3, 6)}-${d.slice(6)}` : String(p || ''); };
export async function contactOf(r) {                                    // phone / address / hours from the town list; the live site keeps those lists off, so there the call list gives the phone
  const f = C.townFile(r.town), mine = (j) => j && (j.leads || []).find((x) => x && x.id === r.id);
  if (!towns.none) { towns[f] = towns[f] || json('./' + f, 12000); const j = await towns[f], x = mine(j); if (x) return x; if (!j) towns.none = 1; }
  towns.calls = towns.calls || json('../portal/calllist.json', 15000); const c = await towns.calls, y = mine(c);
  return y ? { ...y, phone: tel(y.phone) } : c ? {} : null;
}
export function saveMark(id, stage, name) {
  const m = obj(C.MARK_KEY); if (stage) m[id] = { ...(m[id] || {}), s: stage, t: Date.now(), n: name }; else delete m[id];
  try { localStorage.setItem(C.MARK_KEY, JSON.stringify(m)); return true; } catch (_) { return false; }
}
export const money = (n) => '$' + Math.round(n).toLocaleString('en-US');
export const PTS = [['need', 'They need it', 45], ['worth', 'Trade, on our own scale', 30], ['reach', 'Easy to reach', 15], ['sure', 'Sure they are open', 10]];
export function pointsBar(r) {
  const d = h('div', 'pts'), i = h('i'); i.setAttribute('aria-hidden', 'true');
  PTS.forEach(([k], n) => { const s = h('span', 'c' + n); s.style.width = r.p[k] + '%'; i.appendChild(s); });
  d.append(i, h('span', '', `${r.score} of 100`)); return d;
}
export function offline() { return navigator.onLine === false ? 'You are offline, and this page was not saved on this phone yet. Open it once with a signal.' : ''; }
