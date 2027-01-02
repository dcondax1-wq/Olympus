// ALL KINDS that are not a website (PAPERS, 2027-01-02). STUDIO loads this file when gate() (gate.js, tiny) says a sentence may be for it.
//   KINDS = [kind, ...]      hear(text, { now }) -> { kind, spec } | null      kindOf(id)
// A kind: { id, label, hears(text, c) -> spec | null, plan(spec) -> { look, parts, extras, blanks }, build(spec) -> { css, sections: [{ id, label, html }], full? }, change(spec, text) -> spec (with .did = what changed, in plain words) | null, say(spec) -> one line for his ear,
//   ask(spec) -> { q, picks: [sentences he can tap] }, files(spec) -> [{ name, type, text }], brief, enrich?(spec, { json, signal }) -> spec with real facts from open sources (only when online) }
// full: true = the page wants the whole screen (a game, a deck). `spec` is JSON and small: keep the spec, draw again when needed.
import { KINDS as PLAN } from './plan.js';
import { KINDS as LOGO } from './logo.js';
import { KINDS as GAMES } from './games.js';
export const KINDS = [...PLAN, ...LOGO, ...GAMES];
export const kindOf = (id) => KINDS.find((k) => k.id === id) || null;
export function hear(text, c = {}) { for (const kind of KINDS) { let spec = null; try { spec = kind.hears(text, c); } catch (e) { spec = null; } if (spec) return { kind, spec }; } return null; }
