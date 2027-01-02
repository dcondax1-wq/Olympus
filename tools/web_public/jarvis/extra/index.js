// WHAT THE TEAMS ADD (2027-01-01). Every team has one file in this folder; he asks them in this order before his usual way. A team never edits this file or another team's.
//   <team>.js:  export function create({ OS, ask }) { return { hear: async (text, op) => reply | null, note(text, reply) {} } }
//     OS     the engine: get, say, run, phone          ask(text)  the usual way, for a piece of a bigger job (never with the same sentence)
//     reply  { text, say, links, visual, intent, from, private }     private: true = made of his own things: never to an AI, never to a cloud voice
//     null   = not mine. Be strict: a sentence that is only close to yours is not yours.
// A fault or a slow team never stops him: after LATE ms the next one is asked.
import '../hands.js';          // window.JHANDS: the one list of tools, there before any team's create()
import * as talk from './talk.js'; import * as paper from './paper.js'; import * as memory from './memory.js'; import * as phone from './phone.js';
import { later, everyday } from '../later.js'; import { aside, hisDay } from './words.js?v=2';
// The others come with the first sentence that is not plainly everyday (../later.js), or when the page is quiet. `mine` = this device holds something of that team (a panel he made, a job that runs): then every sentence waits for it.
const kept = (k, x) => () => { try { return x.test(localStorage.getItem(k) || ''); } catch (e) { return false; } }, soon = (load, mine, out) => ({ load, mine, out });          // out = about the world outside: an everyday sentence never goes there, also when it is here
const calls = soon(() => import('./calls.js'), kept('jarvis.calls', /"wait":\{/)), eyes = soon(() => import('./eyes.js')), make = soon(() => import('./make.js'), kept('olympus.made', /./)), leads = soon(() => import('./leads.js'), kept('jarvis.leads', /./));
const second = soon(() => import('./secondbrain.js')), jobs = soon(() => import('./jobs.js'), () => kept('olympus.jobs', /"state"/)() || kept('olympus.jobs.said', /"uid"/)()), mac = soon(() => import('./mac.js')), pc = soon(() => import('./pc.js')), dash = soon(() => import('./dash.js')), world = soon(() => import('./world.js'), null, true), web = soon(() => import('./web.js'), () => true), local = soon(() => import('./local.js'));
const LATE = 20000, TEAMS = { second, calls, talk, memory, eyes, make, phone, paper, leads, jobs, mac, pc, dash, world, web, local };
export function createExtra(o = {}) {
  const late = o.late || LATE, told = [];          // told: the last answers, for a team that comes after them
  const T = Object.entries(o.teams || TEAMS).map(([name, x]) => {
    const e = { name, m: null, mine: x.mine, out: x.out }; let p = null; const up = (m) => { try { e.m = m.create(o) || null; } catch (_) { e.m = null; } if (e.m && e.m.note) for (const [t, r] of told) try { e.m.note(t, { ...r }); } catch (_) { /* its own fault */ } return e.m; };
    if (!x.load) return up(x) && e; e.load = () => p || (p = x.load().then(up, () => { p = null; return null; })); return e;          // no signal: asked again with the next sentence
  }).filter(Boolean), off = () => T.filter((e) => e.load && !e.m);
  let plain = null;          // his own sentence was everyday (wake): then the plainer words the page makes of it on the way fetch nobody either
  const usual = (text) => (plain === null ? everyday(text) : plain), here = (e, text) => (e.out && usual(text) ? null : e.m || (e.load && ((e.mine && e.mine()) || !usual(text)) ? e.load() : null));
  /** before a sentence is read: the teams that could know it are here, so sure() and the list of tools are as on a page that was open for long. all = an AI answers: it needs everybody's tools */
  async function wake(text, all) { plain = everyday(text); if (!plain) for (const { m } of T) if (m && m.all) await m.all(); const L = off(); if (L.length) await Promise.all(L.map((e) => (all && !plain ? e.load() : here(e, text)))); }
  for (const e of off()) { if (e.mine && e.mine()) e.load(); later(e.load); } if (typeof addEventListener === 'function' && typeof document !== 'undefined') addEventListener('jarvis:talk', () => wake('', true), { once: true });          // the live voice gets the whole list of tools
  /** the workshop's writer is at work (front.js says so): it takes one line after the other, and a timer does not stand in that row */
  const inRow = (e, m, text) => { try { return e.name === 'make' && (hisDay(text) || aside(text, { passed: !!globalThis.JSTUDIO && globalThis.JSTUDIO.passed === true }) || !!(globalThis.JSTUDIO && globalThis.JSTUDIO.atWork) && !(m.sure && m.sure(text))); } catch (_) { return false; } };
  async function hear(text, op) {
    for (const e of T) { const name = e.name, m = await here(e, text); if (!m || inRow(e, m, text)) continue; let t; const r = await Promise.race([Promise.resolve().then(() => m.hear(text, m.late ? { ...(op || {}), late: m.late - 1500 } : op || {})).catch(() => null), new Promise((ok) => { t = setTimeout(ok, o.late || m.late || late, null); })]); clearTimeout(t); if (r && r.text) return { ...r, team: name }; }
    return null;
  }
  /** the picture he shows, before anybody reads the sentence */
  async function first(text, op) { for (const e of T) { const name = e.name, m = await (op && op.images && op.images.length && e.load ? e.load() : here(e, text)); if (m && m.first && !inRow(e, m, text)) { const r = await Promise.resolve().then(() => m.first(text, op || {})).catch(() => null); if (r && r.text) return { ...r, team: name }; } } return null; }
  const sure = (t) => T.some(({ m }) => { try { return !!(m && m.sure && m.sure(t)); } catch (e) { return false; } });
  return { hear, first, sure, wake, note(text, reply) { if (off().length && reply) { told.push([text, reply]); if (told.length > 3) told.shift(); } for (const { m } of T) try { if (m && m.note) m.note(text, reply); } catch (e) { /* one team's fault is its own */ } } };
}
