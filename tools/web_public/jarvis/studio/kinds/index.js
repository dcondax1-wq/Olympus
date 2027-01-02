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
import { KINDS as COPY } from './copy.js';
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
/* other words for a change a kind already knows; tried only when his own words did nothing */
/* words about his own lists, tasks, calendar, people, music, trades: never a change to the page that is open */
const HIS = /^(?:remind|call(?! (?:it|this|that|them)\b)|text|email|message|schedule (?:a|an|my)|book|play|pause|skip (?:this|the) song|set (?:a|an|my) (?:timer|alarm|reminder)|wake me|navigate|what(?! if)|when|where|who|why|how|is|are|do|does|did|open my|show my|show me my|check my|read my|turn (?:on|off) the (?:light|tv|lamp)|buy|sell|close my|flatten|arm|log|pay|send|order|mute)\b|\b(?:to|on|onto|from|off|in) my (?:[\w-]+ ){0,2}(?:lists?|calendar|planner|schedule|agenda|reminders?|notes?|to-? ?dos?|tasks?|inbox|phone)\b|\b(?:add|create|make|delete|remove|finish|complete|move|cancel|new) (?:a |an |the |my )?(?:(?!column|slide|section)\w+ )?(?:task|reminder|event|meeting|appointment|note|alarm|timer|to-? ?do)s?\b|\bthe (?:grocery|shopping|to-? ?do) list\b|\b(?:is|as|are) done$|\bmy (?:stop|position|trades?|bot)\b/i;
const SAME = { budget: [[/^i (?:spend|pay)(?: about)? \$?(\d+)(?: dollars)?(?: a month)? (?:on|for) (?:my |the )?(.+)$/i, '$2 is $1'], [/^(?:put|set aside|move) \$?(\d+)(?: dollars)? (?:in|into|to|toward|towards|for) (?:my |the )?(.+)$/i, '$2 is $1']], game: [[/\b(?:more|extra|another) (?:lives|life|hearts|health)\b/i, 'easier'], [/\b(?:cooler|more action|crazier)\b/i, 'more enemies']], logo: [[/\b(?:all )?(?:caps|big letters|upper ?case)\b/i, 'CAPS']], plan: [[/^(?:make it )?(?:shorter|simpler|less text)$/i, 'SHORT'], [/^(?:make it )?(?:longer|more detail\w*)$/i, 'LONG']], workout: [[/\bno push ?ups\b/i, 'no push-ups'], [/\bno (pull|sit|chin) ?ups\b/i, 'no $1-ups']], trip: [[/\b(?:more (?:fun|cool stuff|to see))\b/i, 'more things']] };
const wrap = (k0) => { const k = { ...k0 }; return (k.w = { ...k0, word: k0.word || k0.label.toLowerCase(), follow: [], hears: (t0, c, t = spoken(t0)) => (/^\s*(?:make|turn|change) (?:it|this|that|them)\b|^(?:do|does|did|have|has|am) (?:i|we|you|he|she|they|it)\b/i.test(t) ? null : told(k, k.hears(t, c))),
  plan: (s) => { const p = k.plan(s); return { ...p, blanks: (p.blanks || []).map((b, i) => (typeof b === 'string' ? { id: 'b' + i, label: b } : b)) }; },
  build: (s) => { const b = k.build(s), js = []; return { title: s.title, css: b.css, full: !!(b.full || k.full), sections: b.sections.map((z) => { let h = z.html.replace(SCRIPT, (m, x) => { js.push(x); return ''; }); if (!/^\s*<section\b/.test(h)) h = `<section id="${h.includes(`id="${z.id}"`) ? 'sec-' : ''}${z.id}">${h}</section>`; return { id: z.id, label: z.label, html: h.replace(/^\s*<section\b/, `<section data-sec="${z.id}"`) }; }), js: js.join(';\n') }; },
  files: (s, kept) => { const F = k0.files ? k0.files(typed(s, kept, k0.merge)) : [], seed = kept ? `<script>window.SEED=${JSON.stringify(String(kept)).replace(/</g, '\\u003c')}</script>` : ''; return F.map(({ page, ...f }) => (page && seed ? { ...f, text: f.text.replace('<body>', () => `<body>${seed}`) } : f)); },
  change: (s, t) => { let n = null; const q = String(t || '').trim().slice(0, 600).replace(/^(?:To|For|With|In|On|At|My|The|It|It's|Use|Add|Make|Call|Write|Say|Start|No|Only|Price|Half)\b/, (x) => x.toLowerCase()); if (HIS.test(q) || k.id !== 'checklist' && k.id !== 'week' && /\b(?:to|on|onto|from|off|in) the (?:[\w-]+ )?(?:list|calendar|planner|agenda)\b/i.test(q)) return null; if (q) try { n = k.change(s, q); } catch (e) { n = null; } if (!n && SAME[k.id]) for (const [r, to] of SAME[k.id]) if (r.test(q)) { try { n = k.change(s, q.replace(r, to)); } catch (e) { n = null; } if (n) break; } if (!n) return null; n.did = n.said = String(n.did || 'Done').replace(/[.]?$/, '.'); return told(k, n); } }); };
/** "make it 400 and due Friday", "the price is 1500, 79 a month and half up front": on a paper with money every part of his sentence counts, none is dropped in silence */
const PAPER = /^(?:deal|invoice|prices|budget|save|debt|earn)$/, PART = /\d|\b(?:half|nothing|everything|up ?front|deposit|monthly|due|today|tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day|next week|end of the month|percent|tax)\b/i;
const each = (k) => { if (!PAPER.test(k.id)) return k; const one = k.change; k.change = (s, t) => { const P = String(t || '').split(/\s*(?:[,;]| and(?: then| also)?| then| plus)\s+/i).filter(Boolean); if (P.length > 1 && P.length < 6 && P.every((x) => PART.test(x))) { let n = s; const D = [], add = /^(?:please )?add\b/i.test(P[0]); for (const x of P) { const c = JSON.parse(JSON.stringify(n)), r = one(c, x) || (add && x !== P[0] ? one(JSON.parse(JSON.stringify(n)), `add ${x}`) : null); if (!r || !r.did) { n = null; break; } const d = String(r.did).replace(/[.\s]+$/, ''); D.push(D.length && /^[A-Z][a-z]/.test(d) && !/^(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day/.test(d) ? d[0].toLowerCase() + d.slice(1) : d); n = r; } const W = D.join(', ').split(', '); if (n) { const did = `${W.filter((x, i) => W.lastIndexOf(x) === i).join(', ')}.`; return { ...n, did, ...(n.said ? { said: did } : {}) }; } } return one(s, t); }; return k; };
export const KINDS = [...GOAL, ...COPY, ...POSTS, ...PLAN, ...LOGO, ...GAMES, ...TRIP, ...DECK, ...MONEY, ...BODY, ...PRINT, ...WORDS, ...LEARN, ...TABLE].map(wrap).map(each);
export const kindOf = (id) => KINDS.find((k) => k.id === id) || null;
/* the way it is really said -> the plain wish */
const SPOKEN = [
  [/\bhead[- ]to[- ]head (game)\b/i, 'two player $1'],
  [/^.*\b(?:want|going|trying|love) to go to (.{2,60}?),? (?:(?:so |and |can you |please )*(?:plan (?:it|that|this|the trip|everything)|make (?:me |us )?a plan))\b.*$/i, 'plan a trip to $1'],
  [/^.*\b(?:bored)\b.*\b(?:make|build|give)\b.*\b(?:fun|play|something)\b.*$/i, 'make me a game'],
  [/^(?:please |can you |i (?:need|want|have) to |help me )*invoice (?:my |a |the )?(client|customer|[A-Z][\w' ]{1,40}?) (?:for )?(\$?\d.*)$/i, 'make an invoice for $2 for $1'],
  [/^(.*\b(?:make|give|build|create|write|need|want)\b.*?)\b(?:push,? pull,?(?: and)? legs?|ppl)(?: split)?(?: (?:workout )?(?:plan|routine|program|workout))?\b/i, '$1 ppl workout plan '],
  [/^.*\bplan (?:my|our|the) (?:meals|dinners|food)\b(.*)$/i, 'make a meal plan$1'],
  [/^(make|create|design|print|draw|i need|i want) (?:me )?(?:a |an )?(?:we(?:'re| are) |now )hiring (?:sign|poster|flyer)(.*)$/i, '$1 a flyer for hiring$2'],
  [/^(?:make|create|design|write|draw) (?:me )?(?:a |an )?(birthday|thank you|get well|congratulations|christmas|valentine'?s?(?: day)?|anniversary) cards? (?:for|to) (?:my |our )?([\w' ]{2,24})$/i, (m, k, n) => `make a sign saying ${{ b: 'Happy birthday', t: 'Thank you', g: 'Get well soon', c: /^christ/i.test(k) ? 'Merry Christmas' : 'Well done', v: 'Be mine', a: 'Happy anniversary' }[k[0].toLowerCase()]}, ${n.replace(/\b[a-z]/, (x) => x.toUpperCase())}`],
  [/^((?:make|create|write|give|build|i need|i want)\b.*?)\b(morning|evening|night) routine\b.*$/i, '$1$2 checklist'],
  [/^tell (?:me |us |my \w+ )?a (scary|bed ?time|ghost) story\b(.*)$/i, 'write a $1 story$2'],
];
export const spoken = (text) => { const t = String(text || '').replace(/[\u2018\u2019]/g, "'").replace(/^(?:hey|yo|ok|okay|jarvis|please)[, ]+/i, '').replace(/[.! ]+$/, '').trim(); if (t.length < 300) for (const [r, to] of SPOKEN) if (r.test(t)) return t.replace(r, to); return text; };
export function hear(text0, c = {}) { if (/^(?:do|does|did|have|has|am) (?:i|we|you|he|she|they|it)\b/i.test(String(text0))) return null; const text = spoken(text0); for (const kind of KINDS) { let spec = null; try { spec = kind.hears(text, c); } catch (e) { spec = null; } if (spec) return { kind, spec }; } return null; }
