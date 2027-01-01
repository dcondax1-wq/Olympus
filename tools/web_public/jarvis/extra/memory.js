// MEMORY: what he told, in any wording, found in any other (../knows.js). Rules: ./index.js      window.JKNOWS.first(text) = the same for the page, before its ear guesses
import { createKnows } from '../knows.js?v=1';
export function create({ OS, ask } = {}) {
  // a note, a task or a file in the engine names it: then the engine answers, and "you have not told me" would be wrong
  const elsewhere = async (q) => { try { const r = OS && OS.get ? await OS.get('find?q=' + encodeURIComponent(q)) : null; return !!(r && (r.items || []).length); } catch (_) { return true; } };
  const K = createKnows({ run: OS && OS.run ? (tool, args) => OS.run(tool, args) : null, ask, elsewhere }); try { window.JKNOWS = K; } catch (_) { /* no page: a test */ } return { hear: (t, op) => K.hear(t, op), note: (t, r) => K.note(t, r) }; }
