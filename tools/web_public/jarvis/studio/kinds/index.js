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
import { KINDS as WORDS } from './words.js';
import { KINDS as LEARN } from './learn.js';
import { KINDS as GOAL } from './goal.js';
import { KINDS as POSTS } from './posts.js';
import { KINDS as TABLE } from './table.js';
const SCRIPT = /<script>([\s\S]*?)<\/script>/g;
/* ask.picks = sentences that work as buttons (kind.follow carries the same for the stage); ask.pick = the line said after the question */
const told = (k, s) => { if (!s) return s; const a = k.ask ? k.ask(s) : null; s.assumed = k.say(s); k.w.follow = (a && a.picks) || []; if (a) s.ask = { ...a, pick: a.picks && a.picks[0] ? `Say "${a.picks[0]}", for example.` : '' }; else delete s.ask; return s; };
/* what he typed into the page itself (the frame keeps it as text) goes into the file too */
const typed = (s, kept, merge) => { let M = null; try { M = JSON.parse(kept || ''); } catch (e) { M = null; } if (!M || typeof M !== 'object') return s; const n = JSON.parse(JSON.stringify(s)); if (merge) return merge(n, M); const str = (x) => String(x == null ? '' : x).slice(0, 200); for (const [k, v] of Object.entries(M.b || {})) if (typeof v === 'string') n.fill = { ...n.fill, [k]: str(v) }; for (const [k, v] of Object.entries(M.pv === s.v && M.w || {})) { const i = /^l(\d)$/.exec(k); if (i && n.lines) n.lines[+i[1]] = str(v); else if (k === 'from') n.where = str(v); else if (/^(?:when|where|call|who)$/.test(k)) n[k] = str(v); else n.fill = { ...n.fill, [k]: str(v) }; } return n; };
const wrap = (k0) => { const k = { ...k0 }; return (k.w = { ...k0, word: k0.word || k0.label.toLowerCase(), follow: [], hears: (t, c) => (/^\s*(?:make|turn|change) (?:it|this|that|them)\b/i.test(t) ? null : told(k, k.hears(t, c))),
  plan: (s) => { const p = k.plan(s); return { ...p, blanks: (p.blanks || []).map((b, i) => (typeof b === 'string' ? { id: 'b' + i, label: b } : b)) }; },
  build: (s) => { const b = k.build(s), js = []; return { title: s.title, css: b.css, full: !!(b.full || k.full), sections: b.sections.map((z) => { let h = z.html.replace(SCRIPT, (m, x) => { js.push(x); return ''; }); if (!/^\s*<section\b/.test(h)) h = `<section id="${h.includes(`id="${z.id}"`) ? 'sec-' : ''}${z.id}">${h}</section>`; return { id: z.id, label: z.label, html: h.replace(/^\s*<section\b/, `<section data-sec="${z.id}"`) }; }), js: js.join(';\n') }; },
  files: (s, kept) => { const F = k0.files ? k0.files(typed(s, kept, k0.merge)) : [], seed = kept ? `<script>window.SEED=${JSON.stringify(String(kept)).replace(/</g, '\\u003c')}</script>` : ''; return F.map(({ page, ...f }) => (page && seed ? { ...f, text: f.text.replace('<body>', () => `<body>${seed}`) } : f)); },
  change: (s, t) => { let n = null; const q = String(t || '').trim().slice(0, 600).replace(/^(?:To|For|With|In|On|At|My|The|It|It's|Use|Add|Make|Call|Write|Say|Start|No|Only|Price|Half)\b/, (x) => x.toLowerCase()); if (q) try { n = k.change(s, q); } catch (e) { n = null; } if (!n) return null; n.did = n.said = String(n.did || 'Done').replace(/[.]?$/, '.'); return told(k, n); } }); };
export const KINDS = [...GOAL, ...POSTS, ...PLAN, ...LOGO, ...GAMES, ...TRIP, ...DECK, ...MONEY, ...BODY, ...PRINT, ...WORDS, ...LEARN, ...TABLE].map(wrap);
export const kindOf = (id) => KINDS.find((k) => k.id === id) || null;
export function hear(text, c = {}) { for (const kind of KINDS) { let spec = null; try { spec = kind.hears(text, c); } catch (e) { spec = null; } if (spec) return { kind, spec }; } return null; }
