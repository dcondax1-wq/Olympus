// MEMORY: what he told, in any wording, found in any other (../knows.js). Rules: ./index.js      window.JKNOWS.first(text) = the same for the page, before its ear guesses
import { createKnows } from '../knows.js?v=1';
export function create({ OS, ask } = {}) { const K = createKnows({ run: OS && OS.run ? (tool, args) => OS.run(tool, args) : null, ask }); try { window.JKNOWS = K; } catch (_) { /* no page: a test */ } return { hear: (t, op) => K.hear(t, op), note: (t, r) => K.note(t, r) }; }
