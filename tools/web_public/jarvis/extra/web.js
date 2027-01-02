// WEB: the world as a tool for every mind, and as window.JWEB (2027-01-01). The answers themselves are made in ./world.js (who may ask what) and ../web/ (where it is looked up).
//   await window.JWEB.ask('why do cats purr') -> { text, say, links, from, found? }      found: false = nothing certain; text is then an honest line
// He asks about the world in the usual way and ./world.js answers; this file only hands the same thing to an AI, the live voice and whoever comes last.
import * as WORLD from './world.js'; import { sage } from './sage.js'; import { earnsNow } from './words.js?v=2'; const shared = WORLD.shared || { world: null };
const smart = () => { try { return !!((window.JARVIS_SMART.status() || {}).smart || {}).active; } catch (e) { return false; } };
export function create() {
  const look = (q) => (shared.world ? shared.world.look(q) : Promise.resolve({ text: 'I cannot look that up yet.', say: 'I cannot look that up yet.', links: [], found: false }));
  if (typeof window !== 'undefined') {
    window.JWEB = { ask: async (q) => { const r = await look(q); if (r && r.found !== false) return r; let n = null; try { n = sage.near(q); } catch (e) { n = null; } return n || r; } };          // the last one asked: nothing certain out there, then what comes closest, said as that
    try { if (window.JHANDS) window.JHANDS.add({ name: 'look_up', does: 'Looks up a question about the world in open sources: people, places, science, history, health facts, films, books, music, sports results, news of the day, code help, economies, rockets, earthquakes. Gives the answer with its source and date. Nothing about the owner himself.', args: { query: 'the question about the world in plain words, nothing private in it' }, ask: 'never', reads: true, private: false, team: 'web', step: 'Looking it up', ms: 20000, run: async (a) => { const r = await look(String((a && a.query) || '')); return r.found === false ? { ok: false, ...r } : r; } }); } catch (e) { /* no list of hands on this page */ }
  }
  return { hear: async () => null, first: (t, op) => (!smart() && earnsNow(t) ? null : sage.hear(t, { ...(op || {}), smart: smart() })), note: (t, r) => sage.note(t, r) };          // ./sage.js: sums in words, A or B, advice, explained simpler, with no key and no network
}
