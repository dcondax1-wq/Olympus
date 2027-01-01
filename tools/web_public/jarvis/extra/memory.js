// MEMORY: what he told, in any wording, found in any other (../knows.js). Rules: ./index.js      window.JKNOWS.first(text) = the same for the page, before its ear guesses
//   window.JABOUT.about(text) -> { mayGo, stays, block, after, offer }      the few lines that matter for this question, split by what an outside AI may read (../mem/about.js)
import { createKnows } from '../knows.js?v=2';
import { later } from '../later.js';
import { createCal } from '../mem/cal.js?v=1';
export function create({ OS, ask } = {}) {
  // a note, a task or a file in the engine names it: then the engine answers, and "you have not told me" would be wrong
  const elsewhere = async (q) => { try { const r = OS && OS.get ? await OS.get('find?q=' + encodeURIComponent(q)) : null; return !!(r && (r.items || []).length); } catch (_) { return true; } };
  const run = OS && OS.run ? (tool, args) => OS.run(tool, args) : null, K = createKnows({ run, ask, elsewhere });
  // "what is on my calendar today" is asked of his calendar, not of his tasks; the same sentence stays on the device when he has a key
  const cal = createCal({ run }), C = (f) => async (t, op) => (await cal.hear(t).catch(() => null)) || f(t, op), own = K.owns; K.first = C(K.first); K.hear = C(K.hear); K.owns = (t) => cal.has(t) || own(t);
  try { window.JKNOWS = K; window.JABOUT = K.about; } catch (_) { /* no page: a test */ }
  let hands = null; const give = () => hands || (hands = import('../mem/tools.js?v=1').then((m) => { m.memoryTools(K).forEach((x) => window.JHANDS.add({ ...x, team: 'memory' })); }).catch(() => { hands = null; }));          // what an AI may ask for
  const list = () => { try { return !!(window.JHANDS && window.JHANDS.add); } catch (_) { return false; } }; if (list()) { if (typeof document === 'undefined') give(); else later(give); }
  return { hear: (t, op) => K.hear(t, op), note: (t, r) => K.note(t, r), all: () => (list() ? give() : null) }; }
