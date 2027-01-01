// WHAT THE TEAMS ADD (2027-01-01). Every team has one file in this folder; he asks them in this order before his usual way. A team never edits this file or another team's.
//   <team>.js:  export function create({ OS, ask }) { return { hear: async (text, op) => reply | null, note(text, reply) {} } }
//     OS     the engine: get, say, run, phone          ask(text)  the usual way, for a piece of a bigger job (never with the same sentence)
//     reply  { text, say, links, visual, intent, from, private }     private: true = made of his own things: never to an AI, never to a cloud voice
//     null   = not mine. Be strict: a sentence that is only close to yours is not yours.
// A fault or a slow team never stops him: after LATE ms the next one is asked.
import '../hands.js';          // window.JHANDS: the one list of tools, there before any team's create()
import * as talk from './talk.js';
import * as memory from './memory.js'; import * as eyes from './eyes.js'; import * as paper from './paper.js'; import * as leads from './leads.js'; import * as jobs from './jobs.js'; import * as mac from './mac.js'; import * as pc from './pc.js'; import * as world from './world.js';
import * as calls from './calls.js'; import * as phone from './phone.js'; import * as make from './make.js'; import * as dash from './dash.js'; import * as local from './local.js'; import * as web from './web.js';
const LATE = 20000, TEAMS = { calls, talk, memory, eyes, make, phone, paper, leads, jobs, mac, pc, dash, world, web, local };
export function createExtra(o = {}) {
  const T = Object.entries(o.teams || TEAMS).map(([name, m]) => { try { return { name, m: m.create(o) }; } catch (e) { return null; } }).filter((x) => x && x.m), late = o.late || LATE;
  async function hear(text, op) {
    for (const { name, m } of T) { let t; const r = await Promise.race([Promise.resolve().then(() => m.hear(text, m.late ? { ...(op || {}), late: m.late - 1500 } : op || {})).catch(() => null), new Promise((ok) => { t = setTimeout(ok, o.late || m.late || late, null); })]); clearTimeout(t); if (r && r.text) return { ...r, team: name }; }
    return null;
  }
  /** the picture he shows, before anybody reads the sentence */
  async function first(text, op) { for (const { name, m } of T) if (m.first) { const r = await Promise.resolve().then(() => m.first(text, op || {})).catch(() => null); if (r && r.text) return { ...r, team: name }; } return null; }
  const sure = (t) => T.some(({ m }) => { try { return !!(m.sure && m.sure(t)); } catch (e) { return false; } });
  return { hear, first, sure, note(text, reply) { for (const { m } of T) try { if (m.note) m.note(text, reply); } catch (e) { /* one team's fault is its own */ } } };
}
