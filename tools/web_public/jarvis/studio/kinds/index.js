// ALL KINDS that are not a website (PAPERS, 2027-01-02). STUDIO loads this file when gate() (gate.js, tiny) says a sentence may be for it.
//   KINDS = [kind, ...]      hear(text, { now }) -> { kind, spec } | null      kindOf(id)
// A kind: { id, label, hears(text, c) -> spec | null, plan(spec) -> { look, parts, extras, blanks: [{ id, label }] }, build(spec) -> { title, css, js, sections: [{ id, label, html }], full }, change(spec, text) -> spec | null, files(spec) -> [{ name, type, text }], brief,
//   enrich?(spec, { json, signal }) -> spec with real facts from open sources, or null (only online, never needed) }
//   spec.assumed = the one line he hears, spec.ask = { q, pick, picks }, spec.said after change() = what changed. js runs once after the sections stand. full: the page wants the whole screen (a game, a deck).
//   files with type image/svg+xml carry w and h: drawn on a canvas they make a PNG, they need no font
import { KINDS as PLAN } from './plan.js';
import { KINDS as LOGO } from './logo.js';
import { KINDS as GAMES } from './games.js';
import { KINDS as TRIP } from './trip.js';
import { KINDS as DECK } from './deck.js';
import { KINDS as MONEY } from './money.js';
import { KINDS as BODY } from './body.js';
import { KINDS as PRINT } from './print.js';
const SCRIPT = /<script>([\s\S]*?)<\/script>/g;
const told = (k, s) => { if (!s) return s; const a = k.ask ? k.ask(s) : null; s.assumed = k.say(s); if (a) s.ask = { ...a, pick: a.picks && a.picks[0] }; else delete s.ask; return s; };
const wrap = (k) => ({ ...k, hears: (t, c) => told(k, k.hears(t, c)),
  plan: (s) => { const p = k.plan(s); return { ...p, blanks: (p.blanks || []).map((b, i) => (typeof b === 'string' ? { id: 'b' + i, label: b } : b)) }; },
  build: (s) => { const b = k.build(s), js = []; return { title: s.title, css: b.css, full: !!(b.full || k.full), sections: b.sections.map((z) => { let h = z.html.replace(SCRIPT, (m, x) => { js.push(x); return ''; }); if (!/^\s*<section\b/.test(h)) h = `<section id="sec-${z.id}">${h}</section>`; return { id: z.id, label: z.label, html: h.replace(/^\s*<section\b/, `<section data-sec="${z.id}"`) }; }), js: js.join(';\n') }; },
  change: (s, t) => { const n = k.change(s, t); if (!n) return null; n.said = n.did; return told(k, n); } });
export const KINDS = [...PLAN, ...LOGO, ...GAMES, ...TRIP, ...DECK, ...MONEY, ...BODY, ...PRINT].map(wrap);
export const kindOf = (id) => KINDS.find((k) => k.id === id) || null;
export function hear(text, c = {}) { for (const kind of KINDS) { let spec = null; try { spec = kind.hears(text, c); } catch (e) { spec = null; } if (spec) return { kind, spec }; } return null; }
