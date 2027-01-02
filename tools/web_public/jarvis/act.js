// JARVIS ACT (owner 2026-12-25: "build the Jarvis to its full potential"): the pack that DOES things for him, on this phone only.
// One ES module, no DOM, runs in node. No network but the site's own published files (know_now). No new outside host.
//
//   import { createActPack } from './act.js';
//   const act = createActPack({ storage?, now?, get?, assistant?, mem?, planner?, quick?, env?, changed? });
//     get(path) -> Promise<json | null>   the site's files ('board/board.json' ...)      assistant / mem = the page's own instances: reload()ed
//     after a write (they keep a copy in memory and would write the old one back)        env: { copy(text), share(text), last }  (a tap's gesture)
//   await act.ask(text, env?) -> reply | null    HIS OWN WORDS, no key needed. Call it FIRST and for EVERY message: it is the only door for "yes",
//                                                and hearing the other questions is how a "yes" meant for something else is not taken as this one.
//   act.match(text) -> bool     act.pick(text) -> [tool names] (max 5)     act.defs     act.run(name, args, env) -> the pack contract
//   await act.confirm(token) / act.cancel()      the Yes / No buttons (a wrong or old token changes nothing)
//   act.pending -> { token, summary, steps } | null      act.due(now?) -> the reminders whose time came, repeating ones rolled on
//   reply: { text, say, intent: 'act_*', ok, from?, links?, visual?, private?, pending?, ask? (one short question), result, copy?, apps?, file? }
//     apps = [{ href: 'sms:' | 'mailto:', label }] opens HIS app with the draft in it; he presses send. file = a calendar file for a reminder.
//
// Hard lines: a write = the exact summary first, a token, and only his own "yes" (3 minutes). The model can ask for a change, never confirm one:
// there is no confirm tool on purpose. After a "yes" the stores are read back and the report is what is really there. Undo works for a day, item
// by item, and leaves alone anything he changed since.
// "Undo that" within 10 minutes of the change is one step (it is what he asked; "redo" puts it back); older, or asked by the model: a yes first.
// Timers and the stopwatch start at once (nothing he keeps changes; undo stops them). More: act-more.js (timers, lists, his money, habits), drafts.js.
// Nothing about orders, arming, sizing, the bots, payments, sending or posting.
//
// Stores (this phone): the Planner ('ren.planner.tasks', 'ren.planner.v2', only through renaissance/plancore.js), reminders (assistant.js
// 'jarvis.assistant.v1'; a repeating one carries `rep`), memory (memstore.js), Personal ('ren.personal.v1', plain only: with his passcode on,
// nothing is read or written), and 'jarvis.undo.secret.v1' (the undo list; the word "secret" keeps it out of every data export).
// Days and times are the phone's, as in the Planner; MFFU's and the news calendar's are New York's. Plain ES2020, no regex lookbehind.

import { etDay, dayName, needs, safe, askTodos, CLICK, botStart } from './now.js?v=13';
import { createMemStore, hasSecret, MEM_KEY } from './memstore.js';
import { tokens, fuzzyEq } from './router.js';
import { createDoors } from './act-doors.js';
import { createMore, readMore, durWords, readDur, MORE_VERB, TIMER_KEY, MONEY_KEY } from './act-more.js?v=2';
import { compose, tweak, kindOf } from './drafts.js?v=2';

export const PENDING_MS = 180000;
export const UNDO_MS = 864e5;
export const UNDO_KEY = 'jarvis.undo.secret.v1';
const ASST_KEY = 'jarvis.assistant.v1', PER_KEY = 'ren.personal.v1', PER_LOCK = 'ren.personal.lock', PER_HOME = 'ren.personal.home';
const SITE = (() => { try { return new URL('../', import.meta.url).href; } catch (_) { return '/'; } })();

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const obj = (x) => (isObj(x) ? x : {});
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const str = (x, n) => String(x == null ? '' : x).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/[’‘]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, ' ').trim().slice(0, n || 600);
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
const pad = (n) => String(n).padStart(2, '0');
const clone = (x) => JSON.parse(JSON.stringify(x));
const usd = (v) => '$' + (Math.round(v * 100) / 100).toLocaleString('en-US', { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 });
const andList = (l) => (l.length > 1 ? l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1] : l[0] || '');
let seq = 0;
const uid = (p, ms) => p + Math.floor(ms).toString(36) + (seq++).toString(36);

/* ------------------------------------------------------------------------------------------------ words he uses for a day and a time */
const NUMW = { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, twenty: 20, thirty: 30, forty: 40, fifty: 50, 'forty five': 45, 'a couple of': 2, 'a few': 3 };
const HOURW = 'one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve';
const WDX = '(sun(?:day)?|mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|thu(?:r(?:s(?:day)?)?)?|fri(?:day)?|sat(?:urday)?)';
const MOX = '(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\.?';
const E = '(?=[\\s,.;!?]|$)', AP = '(am|pm)?';
const wdOf = (s) => ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'].indexOf(s.slice(0, 3).toLowerCase());
const moOf = (s) => ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'].indexOf(s.slice(0, 3).toLowerCase()) + 1;
const RX = (s) => new RegExp(s, 'i');
function fixWords(s) {
  return s.replace(/\b([ap])\.\s?m\b\.?/gi, '$1m').replace(/\s*o'?clock\b/gi, '')
    .replace(RX(`\\bhalf past (${HOURW}|\\d{1,2})\\b`), (_, h) => `at ${NUMW[h.toLowerCase()] || h}:30`)
    .replace(RX(`\\b(?:a )?quarter (past|after|to|of|before) (${HOURW}|\\d{1,2})\\b`), (_, k, h) => { const n = NUMW[h.toLowerCase()] || +h; return /past|after/i.test(k) ? `at ${n}:15` : `at ${n === 1 ? 12 : n - 1}:45`; })
    .replace(/\bat at\b/gi, 'at').replace(/\b(to|by|until|till) at (?=\d)/gi, '$1 ')
    .replace(RX(`\\b(at|by|to|until|till|around) (${HOURW})(?: (fifteen|thirty|forty five))?\\b(?! (?:minutes?|hours?|days?|weeks?|people|guys|of|more|things?))`), (_, p, h, m) => `${p} ${NUMW[h.toLowerCase()]}${m ? ':' + NUMW[m.toLowerCase()] : ''}`)
    .replace(/\b(at|to|by|around) (\d{1,2}) ([0-5]\d)(?=\s|$|[,.;ap])/gi, '$1 $2:$3').replace(/\b(\d{1,2})\.([0-5]\d)(?= ?(?:am|pm))/gi, '$1:$2');
}
/** his words -> { rest (what is left: the title), day, rel, t: {h, m, ap}, t2, part, rec, dur, bad } ; nothing is decided here */
export function readWhen(src, P, today) {
  const w = { rest: '', day: '', rel: 0, t: null, t2: null, part: '', rec: null, dur: 0, bad: '', vague: false, mid: false };
  let s = ' ' + fixWords(str(src, 600)) + ' ';
  const take = (rx, f) => { const m = (typeof rx === 'string' ? RX(rx) : rx).exec(s); if (!m || f(m) === false) return false; s = s.slice(0, m.index) + ' \u0001 ' + s.slice(m.index + m[0].length); return true; };
  const setDay = (d) => { if (P.validDay(d)) w.day = d; else w.bad = 'date'; };
  const md = (mo, d, y) => { const y0 = +today.slice(0, 4), mk = (yy) => `${yy}-${pad(mo)}-${pad(d)}`; if (y) return setDay(mk(y < 100 ? 2000 + y : y)); const a = mk(y0); if (P.validDay(a) && a >= today) return setDay(a); const b = mk(y0 + 1); setDay(P.validDay(b) || !P.validDay(a) ? b : ''); };
  /* repeats */
  take(`\\s(?:on )?every (other )?${WDX}s?((?:\\s*(?:,|and|&)\\s*(?:and )?${WDX}s?)*)${E}`, (m) => { const l = [m[2], ...[...String(m[3] || '').matchAll(new RegExp(WDX, 'gi'))].map((x) => x[0])]; w.rec = { f: 'week', n: m[1] ? 2 : 1, wd: [...new Set(l.map(wdOf))].sort() }; })
    || take(`\\son (sundays|mondays|tuesdays|wednesdays|thursdays|fridays|saturdays)${E}`, (m) => { w.rec = { f: 'week', n: 1, wd: [wdOf(m[1])] }; })
    || take(`\\s(?:every ?day|each day|daily|every (?:single )?(morning|afternoon|evening|night))${E}`, (m) => { w.rec = { f: 'day', n: 1 }; w.part = (m[1] || '').toLowerCase(); })
    || take(`\\s(?:every weekday|on weekdays|weekdays|every workday)${E}`, () => { w.rec = { f: 'week', n: 1, wd: [1, 2, 3, 4, 5] }; })
    || take(`\\s(?:every (other )?(day|week|month|year)|every (\\d{1,2}) (day|week|month)s|(weekly|monthly|yearly))${E}`, (m) => { const u = (m[2] || m[4] || m[5]).toLowerCase(); w.rec = { f: /^d/.test(u) ? 'day' : /^w/.test(u) ? 'week' : /^m/.test(u) ? 'month' : 'year', n: m[3] ? +m[3] : m[1] ? 2 : 1 }; });
  if (!w.rec && take(`\\s(?:on )?${WDX}s? (?:and|&) ${WDX}s?${E}`, () => {})) w.bad = 'days';
  if (!w.rec && take(`\\severy (\\d{1,3} )?(minutes?|hours?|half hour)${E}`, () => {})) w.bad = 'often';
  /* from now */
  const N = '(\\d+(?:\\.\\d+)?|an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty five|forty|fifty|a couple of|a few)';
  const val = (x) => (/^\d/.test(x) ? +x : NUMW[x.toLowerCase()] || 1);
  take(`\\s(?:in|after) (?:an hour and a half|1 and a half hours)${E}`, () => { w.rel = 90 * 60e3; }) || take(`\\s(?:in|after) half an? hour${E}`, () => { w.rel = 30 * 60e3; })
    || take(`\\s(?:in |after )${N}\\s?(minutes?|mins?|m|hours?|hrs?|h)(?: (?:and )?(\\d{1,2}|thirty|fifteen) ?(?:minutes?|mins?|m))?(?: from now)?${E}`, (m) => { w.rel = val(m[1]) * (/^h/i.test(m[2]) ? 3600e3 : 60e3) + (m[3] ? val(m[3]) * 60e3 : 0); })
    || take(`\\s${N}\\s?(minutes?|mins?|hours?|hrs?) from now${E}`, (m) => { w.rel = val(m[1]) * (/^h/i.test(m[2]) ? 3600e3 : 60e3); })
    || take(`\\s(?:in )?${N} (days?|weeks?|months?)(?: from (?:now|today))${E}|\\sin ${N} (days?|weeks?|months?)${E}`, (m) => { const n = val(m[1] || m[3]), u = m[2] || m[4]; if (n % 1) return false; setDay(/^m/i.test(u) ? P.addMonths(today, n) : P.addDays(today, n * (/^w/i.test(u) ? 7 : 1))); });
  /* a day */
  const PART = '(?: (morning|afternoon|evening|night))?';
  const day = [
    [`\\s(?:the )?day after tomorrow${PART}${E}`, (m) => { setDay(P.addDays(today, 2)); w.part = m[1] || ''; }],
    [`\\s(?:tomorrow|tmrw|tmr|tommorow|tomorow)${PART}${E}`, (m) => { setDay(P.addDays(today, 1)); w.part = m[1] || ''; }],
    [`\\s(?:tonight|later tonight)${E}`, () => { setDay(today); w.part = 'night'; }],
    [`\\sthis (morning|afternoon|evening)${E}`, (m) => { setDay(today); w.part = m[1]; }],
    [`\\s(?:later today|sometime today)${E}`, () => { setDay(today); w.vague = true; }],
    [`\\s(?:today|eod)${E}`, () => { setDay(today); }],
    [`\\s(yesterday|last ${WDX})${E}`, () => { w.bad = 'past'; }],
    [`\\s(?:on )?(20\\d\\d)-(\\d{1,2})-(\\d{1,2})${E}`, (m) => md(+m[2], +m[3], +m[1])],
    [`\\s(?:on |by )?(\\d{1,2})\\/(\\d{1,2})(?:\\/(\\d{4}|\\d{2}))?${E}`, (m) => md(+m[1], +m[2], m[3] ? +m[3] : 0)],
    [`\\s(?:on |by )?(?:${WDX},? )?${MOX} (\\d{1,2})(?:st|nd|rd|th)?(?:,? (20\\d\\d))?(?! ?(?:am|pm)|:)${E}`, (m) => md(moOf(m[2]), +m[3], m[4] ? +m[4] : 0)],
    [`\\s(?:on |by )?(?:the )?(\\d{1,2})(?:st|nd|rd|th)? (?:of )?${MOX}(?:,? (20\\d\\d))?${E}`, (m) => md(moOf(m[2]), +m[1], m[3] ? +m[3] : 0)],
    [`\\s(?:on |by )?the (\\d{1,2})(?:st|nd|rd|th)${E}`, (m) => { const d = +m[1]; if (d < 1 || d > 31) { w.bad = 'date'; return; } let k = `${today.slice(0, 8)}${pad(d)}`; for (let i = 1; i < 13 && !(P.validDay(k) && k >= today); i++) k = P.addMonths(today.slice(0, 8) + '01', i).slice(0, 8) + pad(d); setDay(k); }],
    [`\\snext week${E}`, () => { setDay(P.addDays(P.weekStart(today), 7)); }],
    [`\\s(?:this |the )?weekend${E}`, () => { const d = P.dow(today); setDay(d === 6 || d === 0 ? today : P.addDays(today, 6 - d)); }],
    [`\\s(on |next |this |by |for )?${WDX}(?:'s)?${PART}(?= (?:\\d|at|from|\\u0001)|\\s*[,.;!?]?\\s*$|[\\s,.;!?])`, (m) => {
      const full = m[2].length > 4, pre = (m[1] || '').trim().toLowerCase(), end = /^\s*(?:\d|at\b|from\b|[,.;!?]?\s*$)/.test(s.slice(m.index + m[0].length));
      if (!pre && !full && !end) return false;                    // "sat down", "sun cream" are words
      const k = (wdOf(m[2]) - P.dow(today) + 7) % 7;
      setDay(pre === 'next' ? P.addDays(P.addDays(P.weekStart(today), 7), (wdOf(m[2]) + 6) % 7) : P.addDays(today, k || (pre === 'this' ? 0 : 7))); w.part = m[3] || w.part;
    }],
  ];
  if (!w.rel && !w.day && !w.bad) for (const [rx, f] of day) if (take(rx, f)) break;
  if (!w.part) take(`\\s(?:in the (morning|afternoon|evening)|at (night))${E}`, (m) => { w.part = m[1] || m[2]; });
  w.part = w.part.toLowerCase();
  /* a time, or from one to another */
  const T = `(\\d{1,2})(?::(\\d{2}))? ?${AP}`, mk = (h, m, a) => ({ h: +h, m: +(m || 0), ap: (a || '').toLowerCase() });
  const okT = (t) => t.m < 60 && (t.ap ? t.h >= 1 && t.h <= 12 : t.h < 24);
  take(`\\s(from |between )?${T}\\s?(?:-|–|to|till|until|and)\\s?${T}${E}`, (m) => {
    if (!m[1] && !m[3] && !m[4] && !m[6] && !m[7]) return false; if (/\band\b/.test(m[0]) && !/between/i.test(m[1] || '')) return false;
    w.t = mk(m[2], m[3], m[4]); w.t2 = mk(m[5], m[6], m[7]); if (!w.t.ap && w.t2.ap) w.t.ap = w.t.h % 12 <= w.t2.h % 12 || w.t2.ap === 'am' ? w.t2.ap : 'am';
    if (!okT(w.t) || !okT(w.t2)) w.bad = 'time';
  });
  if (!w.t && !w.rel) take(`\\s(?:at |by |around |until |till )?(noon|midday|midnight)${E}`, (m) => { if (/midnight/i.test(m[1])) w.mid = true; else w.t = mk(12, 0, 'pm'); })
    || take(`\\s(?:at |@ ?|by |around |about |for )?(\\d{1,2})(?::(\\d{2}))? ?(am|pm)${E}`, (m) => { w.t = mk(m[1], m[2], m[3]); })
    || take(`\\s(?:at |@ ?|by |around |for |until |till )?(\\d{1,2}):(\\d{2})${E}`, (m) => { w.t = mk(m[1], m[2]); })
    || take(`\\s(?:at|@|by|around) ?(\\d{1,2})(?!,\\d| (?:guys|people|of|percent|dollars|bucks|minutes?|mins?|hours?|days?)\\b)${E}`, (m) => { w.t = mk(m[1]); })
    || take(/\u0001\s*(\d{1,2})(?=\s*(?:\u0001|$|[,.;]|to\s))/, (m) => { w.t = mk(m[1]); })
    || take(/^\s*(?:to )?(\d{1,2})\s*$/, (m) => { w.t = mk(m[1]); });
  if (w.t && !okT(w.t)) w.bad = 'time';
  if (!w.t2) take(`\\sfor ${N}(?: and a (half))? ?(minutes?|mins?|hours?|hrs?|h)${E}`, (m) => { w.dur = Math.round((val(m[1]) + (m[2] ? 0.5 : 0)) * (/^h/i.test(m[3]) ? 60 : 1)); }) || take(`\\sfor half an hour${E}`, () => { w.dur = 30; });
  take(`\\s(?:later|soon|sometime|some time|at some point)${E}`, () => { w.vague = true; });
  let r = s.replace(/\u0001/g, ' ').replace(/\s+/g, ' ').replace(/\s+([,.;!?])/g, '$1').trim();
  for (let i = 0; i < 3; i++) r = r.replace(/^[\s,.;:!?-]+|[\s,.;:-]+$/g, '').replace(/\s+(?:at|on|by|from|for|in|starting|and|to)$/i, (x, k, all) => (/^\s+(?:on|in)$/i.test(x) && /\b(?:turn|switch|leave|sign|log|clock|check|plug|hand)\b(?:\s+\S+){0,3}$/i.test(all.slice(0, k)) ? x : '')).replace(/\s+due$/i, (x, k, all) => (/\b(?:is|are)$|'s$/i.test(all.slice(0, k)) ? x : '')).replace(/^(?:at|on|by|due)\s+/i, '');
  w.rest = r;
  w.any = !!(w.day || w.rel || w.t || w.mid || w.rec || w.part || w.vague || w.bad);
  return w;
}
const EVE = /\b(dinner|supper|party|movies?|drinks|date night|bed|sleep|bar|club|concert|evening|night)\b/i, MORN = /\b(breakfast|wake|sunrise|school|morning)\b/i;

/* ------------------------------------------------------------------------------------------------ what he may never ask of this pack */
const WHO = '(?:bots?|atlas|zlarior|lit|rapids?|strateg(?:y|ies)|accounts?|evals?)';
const dot = (t) => (/[.?!]$/.test(t) ? t : t + '.');
const TRADE = new RegExp(`\\b(?:dis|re-?)?arm(?:ing|ed)? (?:it|the|my|both|all|every|${WHO})\\b|\\b(?:go live|live phrase|start_bot|go_live|bots_back)|\\b(?:start|stop|restart|pause|resume|turn on|turn off|kill|launch|unpause)\\b.{0,20}\\b${WHO}\\b|\\b(?:buy|sell|short|long|place|enter|exit|flatten|close)\\b.{0,25}\\b(?:m?nq|contracts?|micros?|minis?|orders?|positions?|trades?)\\b|\\b(?:stop|stop loss|target|limit|entry|entries) (?:at|to) \\$?\\d{2},?\\d{3}\\b|\\b(?:size (?:it )?up|(?:raise|change|increase|lower|cut|double|halve|set) .{0,14}\\b(?:size|sizing|risk|contracts?|micros?))\\b`, 'i');
const YES = /^(?:yes|yep|yeah|yup|ya|y|sure|ok|okay|do it|go ahead|confirm(?:ed)?|save(?: it)?|correct|sounds good|looks good|perfect|yes do it|yes please|yes save it|yeah do it|ok do it|please do|that's right|yes to all|do all of it)(?: please| jarvis)?$/;
const NO = /^(?:no|nope|nah|cancel|cancel (?:it|that)|never ?mind|forget it|don't|stop|no thanks|no don't|leave it|scrap (?:it|that))(?: thanks| jarvis)?$/;
/** "take me to the planner" opens a page, it moves nothing; "move everything / my tasks (from today) to tomorrow" is every open task of today */
const GOTO = /^\W*(?:please )?(?:take|bring|get) me (?:back )?to\b/i;
const saidAs = (t) => t.replace(/^(\W*(?:please |can you |could you )?(?:move|push|shift) )(?:everything|all of it|all|it all|(?:all )?(?:of )?(?:my |the )?(?:tasks|stuff|things|to-?dos))(?: from today| for today| today)? to /i, '$1all my tasks to ');
const plain = (t) => str(t, 600).toLowerCase().replace(/[.!?]+$/, '').replace(/,/g, '').replace(/\s+/g, ' ').trim();

/* ------------------------------------------------------------------------------------------------ one ask -> its steps */
const LEAD = /^(?:(?:hey|ok|okay|yo),? )?(?:jarvis[,:]? )?(?:(?:please|pls|can you|could you|would you|will you|i need you to|i want you to|i'd like you to|go ahead and|just|then|also|and|now)[, ]+)*/i;
/** a question is never a change: null unless he asks about his own list, day or week (readStep's own read-outs) */
const QWORD = /^(?:did|does|do|is|are|am|was|were|has|have|had|how|what|when|why|who|whose|where|which|should|would|could|can|will|any)(?:'?(?:s|re|d|ll))?\b/i;
const isQuestion = (text) => { const x = str(text, 900).replace(LEAD, ''); if (/^did my .{2,40} habit[.!]?$/i.test(x)) return false; return QWORD.test(x) || (/\?\s*$/.test(x) && !new RegExp('^' + VERB + '\\b', 'i').test(x)); };
const READV = new Set(['know', 'plan', 'list', 'week', 'undo', 'redo', 'share']), READS = { has: (v, d) => READV.has(v) || !!(d && d.read) };
/** his own private words (notes, bills, shifts, dates, codes, numbers, addresses, mail): such a message stays on the phone, whoever answers it */
const PRIV = [
  /* his own money: "log $40 on gas", "I spent $30 at Walmart", "I got paid $500 from work", "what did I spend on food" (the agency's prices, evals and accounts are not) */
  /^(?=.*(?:\$ ?\d|\d+ ?(?:dollars|bucks)\b))(?!.*\b(?:evals?|accounts?|mffu|atlas|zlarior|lit|nq|mnq|es|bot|resets?|payouts?|trad(?:e|es|ing)|points?|risk)\b)(?:(?:i|we) (?:just )?(?:spent|paid|bought|got paid|made|earned)|log|record|track|spent|paid|bought|got paid|add|put|saved?)\b/i,
  /^(?!.*\b(?:evals?|accounts?|mffu|atlas|zlarior|agency|fees|resets?|business)\b)(?:how much (?:did|have) i (?:spend|spent|saved?)|what (?:did|have) i (?:spend|spent)|what(?:'?s| is) my (?:spending|biggest expense|income)|how(?:'?s| is) my .{2,30} fund)\b/i,
  /\bnotes? to (?:self|myself)\b|\b(?:my|personal|private) (?:\w+ )?(?:notes?|journal|diary)\b|^\W*(?:note|journal|remember|remind me|don'?t forget|jot|write down|make a note|take a note|add a note)\b/i,
  /\bmy (?:\w+ ){0,2}(?:bills?|rent|mortgage|subscriptions?|insurance|loan|debt|salary|wage|paycheck)\b|\b(?:bills? (?:is|are|due|for|of|from)|(?:add|new|paid|pay|a|the|phone|electric(?:ity)?|water|gas|internet|credit card) (?:\w+ )?bills?|rent (?:is|of|was)|i owe|do i owe)\b/i,
  /\b(?:my|a|an|add|next|work|night|day|morning|evening) (?:\w+ )?shifts?\b|\bi(?:'m| am)? (?:work|working) (?:at|on|from|for|until|till|mon|tue|wed|thu|fri|sat|sun|tomorrow|today|tonight|\d)|\b(?:do|when do|where do) i work\b|\bmy (?:work )?schedule\b/i,
  /\b(?:birthdays?|bday|anniversary|appointments?|dentist|doctor'?s?|therapist|passport|licen[cs]e|social security|ssn)\b/i,
  /\b(?:gate|door|locker|lock|alarm|safe|garage|entry|access|pin|zip|pass|security|wi-?fi|building|unit) ?(?:code|number|combo|combination|password)\b|\bcode (?:is|:|for)\b|\bpass(?:word|code|phrase)s?\b|\bpin (?:is|:|number)/i,
  /(?:\+?\d{1,2}[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]?\d{4}\b|\+\d[\d .-]{8,}\d|\b\d{10}\b|\b(?:my|his|her|their|\w+'s) (?:phone|cell|number|address|e-?mail)\b/i,
  /[^\s@<>]+@[^\s@<>]+\.\w{2,}/, /\b\d{1,5} (?:[NSEW]\.? )?(?:[A-Za-z]+ ){1,3}(?:st|street|ave|avenue|rd|road|blvd|boulevard|ln|lane|dr|drive|ct|court|way|place|pl|apt)\b/i,
  /\b(?:draft|write|send|compose)\b.*\b(?:text|e-?mail|message|letter|reply|note) (?:to|for|saying)\b|^\W*(?:please )?(?:text|e-?mail|message|tell) (?!me\b|us\b)(?:my |the )?[a-z]+\b/i,
];
const NOTPRIV = /\b(?:t-?bills?|treasury (?:bills?|notes?)|(?:10|2|5|30)[- ]year notes?|tax bill|senate bill)\b/ig;
export function looksPrivate(text) { const t = str(text, 900), x = t.replace(LEAD, '').replace(NOTPRIV, ' '); return !!t && (hasSecret(t) || PRIV.some((rx) => rx.test(x))); }
const VERB = "(?:(?:text|email) (?:the |my )?\\w+ (?:to|that|saying|about)|move|reschedule|push|bump|postpone|delay|add|put|schedule|remind me|set (?:a|an|my|today's)|delete|remove|cancel|finish|complete|mark|check off|cross off|note|journal|log|write|remember|forget|draft|text|email|plan my|block (?:off|out)|" + MORE_VERB + ')';
const FREE = /^(?:note|journal|log|remember|draft|write|text|email|message|tell|jot|make a note|take a note|add a note|add (?:a line )?to my)\b/i;
/** one verb for several: "log $40 gas, $12 lunch and $8 parking", "timers for 5, 10 and 15 minutes", "a timer for 5 minutes and another for 10" */
function many(t) {
  let m; t = t.replace(/^(?:rem+b?e?r|rember|remeber|remmember|remid|remind) me\b/i, 'remind me').replace(/\b(?:tomorow|tommorow|tommorrow|tomorro|tmrw|tmr|2moro)\b/ig, 'tomorrow').replace(/\bwe(?:n|dn|nd)e?sday\b/ig, 'wednesday').replace(/\btu?e?sday\b/ig, 'tuesday').replace(/\bth(?:rus|ur|urs)day\b/ig, 'thursday').replace(/\bsat[ue]rday\b/ig, 'saturday');
  if ((m = /^(?:scratch|scrap|ditch|nix|lose|drop) (?:the |that )(.{2,50}?) (?:one|thing|task|event)$/i.exec(t))) t = 'delete ' + m[1];
  if (/^(?:gimme|gimmie) /i.test(t)) t = t.replace(/^\S+ /, 'give me ');
  t = t.replace(/\$? ?(\d+(?:\.\d+)?) (?:plus|and|with) (?:an? )?(\d{1,2})(?:%| percent) tip\b/i, (_, a, p) => ` $${(Math.round(a * (100 + +p)) / 100).toFixed(2).replace(/\.00$/, '')}`);
  /* the Planner repeats one weekday at a time: two weekdays are two events, one yes */
  if ((m = /^(?:(?:add|schedule|put) )?(?:a |an |my )?(.{2,40}?) every ((?:(?:mon|tues|wednes|thurs|fri|satur|sun)days?(?:\s*,\s*(?:and )?|\s+and\s+))+(?:mon|tues|wednes|thurs|fri|satur|sun)days?)( (?:at|from) .+)?$/i.exec(t)) && !/^remind\b/i.test(t)) t = m[2].match(/\w+days?/gi).map((d) => `add ${m[1]} every ${d.replace(/s$/i, '')}${m[3] || ''}`).join(', ');
  if ((m = /^(?:i'?m |i am |i )?work(?:ing)? ((?:next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|today|tomorrow) (?:from )?(\d{1,2}(?::\d\d)?(?: ?[ap]m)?) ?(?:to|-|until) ?(\d{1,2}(?::\d\d)?(?: ?[ap]m)?)$/i.exec(t))) t = `add shift ${m[1]} ${m[2]} to ${m[3]}`;
  if ((m = /^(?:one more|another|new|also a) task ?[:,-]\s*(.+)$/i.exec(t))) t = 'add task ' + m[1];
  if ((m = /^(?:my |the )?(.{2,30}?) bill is (\$? ?\d[\d.,]*) (?:and (?:it'?s )?)?(?:due )?((?:on|every) .+)$/i.exec(t))) t = `add bill ${m[1]} ${m[2]} ${m[3]}`;
  if (/^(?:(?:i|we) )?(?:just )?(?:log|record|track|spent|paid|bought)\b/i.test(t) && /\$? ?\d.*(?:,|\band\b)\s*(?:and )?(?:\$ ?\d|\d[\d.]* (?:on|for|dollars|bucks)\b)/i.test(t)) return t.replace(/(?:\s*,\s*(?:and\s+)?|\s+and\s+)(?=\$ ?\d|\d[\d.]* (?:on|for|dollars|bucks)\b)/ig, ', log ');
  if ((m = /^(?:set |start |make |i need )?(?:\w+ )?timers (?:for|of|at) ((?:\d+(?:\s*,\s*(?:and )?|\s+and\s+))+\d+) ?(seconds?|secs?|minutes?|mins?|hours?|hrs?)$/i.exec(t))) return m[1].match(/\d+/g).map((n) => `set a timer for ${n} ${m[2]}`).join(', ');
  return /\btimer\b/i.test(t) ? t.replace(/(?:\s*,\s*|\s+)(?:and |then |and then )?(?:another|one more|a second)(?: one| timer)?(?: for)? (?=\d|a\b|an\b|half\b|ten\b|five\b|twenty\b|thirty\b)/ig, ', set a timer for ') : t;
}
export function splitSteps(text) {
  let t = many(str(text, 900).replace(LEAD, '')); const out = [];
  const sep = new RegExp(`(?:\\s*[,;.]\\s*(?:and then |and also |and |then |also )?|\\s+(?:and then|and also|and|then|also)\\s+)(?=${VERB}\\b)|\\s*;\\s*`, 'i');
  for (let g = 0; g < 12; g++) {
    const free = FREE.test(t) && !/^log (?:an? |my )?(?:\$? ?\d|win\b|expense|.{2,30} habit\b)/i.test(t), m = (free ? /(?:\s*[,;.]\s*|\s+)(?:and |then |and then )(?=remind me\b|add\b.{2,60}\bat \d|move\b|(?:set|start) (?:a|an)\b.{0,24}\btimer\b|log \$?\d)/i : sep).exec(t);
    if (!m) break; out.push(t.slice(0, m.index)); t = t.slice(m.index + m[0].length).replace(LEAD, '');
  }
  out.push(t); return out.map((x) => x.replace(LEAD, '').trim()).filter(Boolean).slice(0, 10);
}
/** light synonyms, for finding a thing he already has: "my workout" = "Gym", "food shop" = "Groceries" */
const SAME = [[/\b(?:work ?outs?|working out|exercis(?:e|ing)|lifting|training session)\b/gi, 'gym'], [/\b(?:(?:food|grocery) (?:shop(?:ping)?|run|store)|grocery|supermarket)\b/gi, 'groceries'], [/\b(?:barber|hair ?cut)\b/gi, 'haircut'], [/\b(?:mum|mother)\b/gi, 'mom'], [/\bfather\b/gi, 'dad'], [/\bsupper\b/gi, 'dinner'], [/\b(?:physician|gp)\b/gi, 'doctor'], [/\bbday\b/gi, 'birthday']];
const synon = (t) => SAME.reduce((x, [rx, to]) => x.replace(rx, to), String(t || ''));
const LISTX = /\s+(?:to|on|in|onto|into|from|off|off of) (?:my |the )?(?:planner|calendar|schedule|day|to-?do(?: list)?|to do(?: list)?|task list|tasks?|list|agenda)$/i;
const unq = (s) => str(s, 400).replace(/^["']+|["']+$/g, '').replace(/[.!]+$/, '').trim();

/** "asking if he wants to come" -> "Do you want to come?" ; "asking him to call me" -> "Could you call me?" */
function askForm(t, how) {
  let x = t.replace(/\b(?:his|her|their)\b/gi, 'your'), m; if (/^to$/i.test(how)) return `Could you ${x}?`;
  if ((m = /^(?:he|she|they|it) (can|could|will|would|is|are|was|has|have) (.+)$/i.exec(x))) return `${cap({ is: 'are', was: 'were', has: 'have' }[m[1].toLowerCase()] || m[1].toLowerCase())} you ${m[2]}?`;
  if ((m = /^(?:he|she|they) ((?:still |ever |really )?)(\w+?)(s?) (.+)$/i.exec(x))) return `${/ed$/.test(m[2]) || /^(?:got|went|saw|had|sent)$/.test(m[2]) ? 'Did' : 'Do'} you ${m[1]}${{ got: 'get', went: 'go', saw: 'see', had: 'have', sent: 'send' }[m[2]] || m[2]} ${m[4]}?`;
  if ((m = /^(?:i|we) (can|could|should|may) (.+)$/i.exec(x))) return `${cap(m[1])} I ${m[2]}?`; if ((m = /^(.+?) (is|are|was|were|can|will|works) (.+)$/i.exec(x))) return /works/i.test(m[2]) ? `Does ${m[1]} work ${m[3]}?` : `${cap(m[2])} ${m[1]} ${m[3]}?`; if ((m = /^(.+?) works$/i.exec(x))) return `Does ${m[1]} work for you?`;
  return `${cap(x)}?`;
}
/** what is never a plan of his: markets, news, the bots */
const NOTPLAN = /\b(?:nq|mnq|es|cpi|ppi|nfp|fomc|fed|pce|gdp|jobs|news|market|session|open|close|closes|opens|opening|gap|sweep|high|low|price|vix|gamma|atlas|zlarior|lit|eval|bots?|trad\w+|pm|am|stop|target|entry|long|short|week|month|year|earnings|report|chart)\b/i;
const ASKY = /^(?:what|when|where|who|why|how|is|are|was|were|am|do|does|did|can|could|should|would|will|has|have|had|if|it|its|it's|that|this|there|he|she|they|we|you|the|no|yes|not|never|and|or|but|because|maybe|show|tell|open|go|see|check|read|play|find|look|explain|compare|give|make|let|i|i'm|im|my|at|on|in)\b/i;
export function readStep(seg0, P, today) {
  const seg = str(seg0, 600).trim(), d = readStep1(seg, P, today); let m;
  /* "don't forget the dentist monday at 2": with a time it is a reminder, not a fact */
  if ((!d || d.v === 'remember') && (m = /^(?:don'?t|do not) (?:let me )?forget (?:to |about |the )?(.+)$/i.exec(seg))) { const w = readWhen(m[1], P, today); if (w.t && w.rest) return readStep1('remind me to ' + m[1], P, today) || d; }
  if (d) return d;
  if ((m = /^put (?:my |the |a |an )?(.{2,50}?) on ((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{1,2}(?:st|nd|rd|th)?|(?:next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|tomorrow)$/i.exec(seg))) return NOTPLAN.test(m[1]) ? null : readStep1(`add event ${m[1]} ${m[2]}`, P, today);
  /* "block off 2 hours sunday for the gym": the day and the length are known, the start is asked */
  if ((m = /^block (?:off |out )?((?:an?|one|two|three|four|five|\d{1,2}(?:\.5)?)(?: and a half)? hours?|half an hour|\d{1,3} min(?:ute)?s?) (?:on )?(.*?\S) ?(?:for|to) (?:the |my )?(.{2,60})$/i.exec(seg))) { const x = readStep1(`add event ${m[3]} ${m[2]}`, P, today), D = readDur(m[1]); if (x && x.v === 'add' && D) return { ...x, sched: true, block: true, w: { ...x.w, dur: Math.round(D.ms / 60e3) } }; }
  /* no verb at all: "dentist monday at 2", "gym every tuesday at 6pm", "work friday 9 to 5" (a day and a time, a few words, nothing about markets) */
  if (seg.split(' ').length > 12 || ASKY.test(seg) || /\?/.test(seg0)) return null;
  const w = readWhen(seg, P, today); if (!w.t || !(w.day || w.rec) || !w.rest || w.rest.split(' ').length > 5 || NOTPLAN.test(w.rest) || /\d/.test(w.rest) || new RegExp(`^${VERB}`, 'i').test(seg)) return null;
  const x = readStep1('add ' + seg, P, today); return x && x.v === 'add' ? { ...x, soft: true } : null;
}
/** one step's words -> a draft { v, ... } | null. P + today: only to read the day words */
function readStep1(seg0, P, today) {
  const seg = str(seg0, 600).replace(LEAD, '').replace(/[?]+$/, '').trim()      // "throw laundry on tomorrow's list" = add it, for that day
    .replace(/^(?:throw|toss|stick|slap|chuck|drop|pop|jot) (.{2,80}?) (?:on|in|onto|into|to) (?:my |the )?(today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)(?:'?s)? (?:to-?do )?(?:list|planner)$/i, 'add $1 to my list for $2')
    .replace(/^(?:throw|toss|stick|slap|chuck|drop|pop) (.{2,80}?) (?:on|in|onto|into|to) (?:my |the )?((?:to-?do )?list|planner)$/i, 'add $1 to my $2'), W = (x) => readWhen(x, P, today); let m;
  const is = (rx) => (m = rx.exec(seg));
  if (is(/^(?:undo|undo (?:it|that|this|the last (?:one|change|thing)|my last change|what you (?:just )?did)|take (?:that|it) back|revert(?: (?:that|it))?|put (?:it|that) back)$/i)) return { v: 'undo' };
  if (is(/^redo(?: (?:it|that))?$/i)) return { v: 'redo' };
  if (is(/^(copy|share)(?: (?:that|this|it|(?:the |your |my )?(?:last )?(?:answer|draft|text|message|reply)))?$/i)) return { v: 'share', how: m[1].toLowerCase() };
  if (is(/^send (?:it|that|this|the (?:text|message|email|draft|mail))\b/i)) return { v: 'no', why: 'send' };
  if (is(/^(?:pay|transfer|wire|zelle|venmo|cash ?app)\b|^send (?:\$|\d+ (?:dollars|bucks))|^send \w+ \$/i)) return { v: 'no', why: 'pay' };
  if (is(/^(?:post|tweet|publish)\b/i)) return { v: 'no', why: 'post' };
  { const more = readMore(seg, W, P, today); if (more) return more; }                       // timers, lists, money, habits, the finer Planner words (act-more.js)
  if (is(/^(?:what (?:should|do) i (?:need to )?know(?: about)?(?: right now| now| today)?|what needs (?:me|my attention|doing)(?: right now| today| now| most)?|what(?:'s| is) (?:urgent|due|important|the most important thing)(?: right now| today| now)?|(?:is there )?anything (?:urgent|i should know|i need to (?:do|know)|need(?:s|ing) me|due)(?: right now| today| now)?|do i need to do anything(?: right now| today| now)?|what do i need to do (?:right )?now|know now)$/i)) return { v: 'know' };
  if (is(/^(?:plan|organi[sz]e|map out|lay out|sort out|schedule|build|make|time ?block)(?: out)?(?: me)?(?: a plan for| (?:the )?rest of)?(?: (?:my|the))? ?(?:day|today|tomorrow|rest of (?:my|the) day|day plan)(?: (?:for|today|tomorrow|out|please|for me|for (?:today|tomorrow)|plan))*$/i)) return { v: 'plan', day: /tomorrow/i.test(seg) ? P.addDays(today, 1) : today };
  if (is(/^(?:how many (?:things?|tasks?|to-?dos?|items?) (?:are |do i have |have i got )?(?:open |left )?(?:on|in) (?:my|the) (?:to-?do )?(?:list|planner)|how many (?:open )?(?:tasks?|to-?dos?) (?:do i have|are (?:open|left))(?: open| left)?|(?:what(?:'?s| is)|show(?: me)?|read(?: me)?|list) (?:(?:all|on) )?(?:my (?:open )?(?:tasks|to-?dos?|(?:to-?do |task )?list)))$/i)) return { v: 'list' };
  if (is(/^(?:what(?:'?s| is| does) (?:my |the |this |the rest of (?:my |the |this ))?(next )?week (?:look(?:s|ing)?(?: like)?|like)|how(?:'?s| is| does) (?:my |the |this )?(next )?week (?:look(?:s|ing)?(?: like)?|shaping up)|(?:what(?:'?s| is)|what do i have|what have i got|anything) (?:on |happening |coming up |planned )?(?:for )?(?:this |my )?(next )?week|show(?: me)? my (next )?week)$/i)) return { v: 'week', next: !!(m[1] || m[2] || m[3] || m[4]) };
  if (is(/^(?:plan|fit|slot)(?: in)? (?:all )?my (?:open )?tasks(?: in(?:to)?)?(?: my day| today| tomorrow)?$/i)) return { v: 'plan', day: /tomorrow/i.test(seg) ? P.addDays(today, 1) : today };

  /* drafts: his Messages / Mail, never sent from here */
  if (is(/^(?:draft|write|compose|type|send|make)(?: me| up)*(?: (?:a|an|the))?(?: (?:quick|short|nice|polite))? (text|text message|message|sms|imessage|dm|reply|email|e-mail|mail)\b(?! (?:button|form|field|box|list|address|page|template)\b)\s*(.*)$/i)) {
    const kind = /mail/i.test(m[1]) ? 'email' : 'text', sent = /^send/i.test(seg); let r = m[2], x;
    x = /^(?:to|for) ((?:a|an|the|my) [\w -]{2,30}?) (?:who|that) (?:says?|said|thinks?|wants?|asks?|asked|hasn'?t|didn'?t|won'?t|never|is|was) (.+)$/i.exec(r); if (x && kindOf(x[2])) return { v: 'draft', kind, to: unq(x[1]), about: true, text: unq(x[2]), sent };
    x = /^(?:(?:to|for) (.+?) )?asking(?: (?:him|her|them|if|for))?(?=\s)\s*(.+)$/i.exec(r);
    if (x) { const w = /asking(?: (?:him|her|them))? (if|whether|for|to)\b/i.exec(r), tx = unq(x[2].replace(/^(?:if|whether|for|to) /i, '')); if (w && /^(?:if|whether|to)$/i.test(w[1]) && !['site', 'review', 'cover'].includes(kindOf(tx))) return { v: 'draft', kind, to: unq(x[1] || ''), about: false, text: askForm(tx, w[1]), sent }; return { v: 'draft', kind, to: unq(x[1] || ''), about: true, text: tx, sent }; }
    x = /^(?:to|for) (.+?)(?:\s*[:,]\s*|\s+)(?:(?:saying|that says|to say|telling (?:him|her|them)|asking (?:him|her|them)|and (?:say|tell (?:him|her|them)))(?: that)?|that|(about|on))\s+(.+)$/i.exec(r) || /^(?:to|for) (.+?)\s*:()\s*(.+)$/i.exec(r);
    if (x) return { v: 'draft', kind, to: unq(x[1]), about: !!x[2], text: unq(x[3]), sent };
    x = /^(?:(?:saying|that says|to say)(?: that)?|(about)|[:,])\s*(.+)$/i.exec(r); if (x) return { v: 'draft', kind, to: '', about: !!x[1], text: unq(x[2]), sent };
    x = /^(?:to|for) (.+)$/i.exec(r); return { v: 'draft', kind, to: x ? unq(x[1]) : '', text: '', sent };
  }
  /* "write a thank you text to Sam for the ride", "draft a follow up email to a client", "write an invoice reminder" */
  if (is(/^(?:draft|write|compose|make|do)(?: me| up)*(?: (?:a|an|the))? (?:(?:quick|short|nice|polite|friendly) )?((?:thank(?:s| ?-?you)|follow[- ]?up|check[- ]?in|apology|sorry|birthday|(?:late |past due )?(?:invoice|payment)(?: reminder)?|(?:google )?review(?: request)?|price|pricing|quote|cancel(?:lation)?|reschedul\w+|running late|shift (?:cover|swap)|sick|day off|website|sales|pitch|cold)\b)(?: (text|message|email|e-mail|note|letter|reply))?(?: (?:to|for) (?!the\b|our\b)(.+?))?(?: (for|about|saying|on) (.+))?$/i) && (m[2] || m[3])) {
    const more1 = m[5] ? ' ' + m[4] + ' ' + unq(m[5]) : '', w = m[1].toLowerCase(); return { v: 'draft', kind: /mail|letter/i.test(m[2] || '') ? 'email' : 'text', to: unq(m[3] || ''), about: true, text: (/^(?:sales|pitch|cold)$/.test(w) ? 'a website' : /apology/.test(w) ? 'sorry' : w) + more1 };
  }
  if (is(/^(text|email|message) (?!me\b|us\b)((?:my |the )?[a-z][\w'.-]*(?: [A-Z][\w'-]*)?) to (confirm|ask|say|check)\b ?(.*)$/i)) {
    const kind = /email/i.test(m[1]) ? 'email' : 'text', vb = m[3].toLowerCase(), rest = unq(m[4]); return { v: 'draft', kind, to: unq(m[2]), about: false, text: vb === 'say' ? rest : vb === 'ask' && rest ? askForm(rest.replace(/^(?:if|whether|for) /i, ''), 'if') : vb === 'check' ? `Checking in${rest ? ' ' + rest : ''}. How does it look?` : `I would like to confirm ${rest || 'our time'}. Does it still work for you?` };
  }
  if (is(/^(text|email|message) (?!me\b|us\b)((?:my |the )?[a-z][\w'.-]*(?: [A-Z][\w'-]*)?) (asking .+|about .+)$/i)) { const r = readStep(`write ${/email/i.test(m[1]) ? 'an email' : 'a text'} to ${m[2]} ${m[3]}`, P, today); if (r && r.v === 'draft') return r; }
  if (is(/^(text|email|message|tell) (?!me\b|us\b|you\b|about\b|messages?\b)([^\s@<>]+@[^\s@<>]+\.\w{2,}|(?:my |the )?[a-z][\w'.-]*(?: [A-Z][\w'-]*)?|\+?[\d() -]{7,})(?:,? (?:that|saying|to say|and (?:say|tell (?:him|her|them)))|\s*[:,]| (about)|(?= (?:i|i'm|i'll|i've|i'd|we|we're|can|could|are|happy|see|let's|on|good|thanks|sorry|yes|no)\b))\s+(.+)$/i)) {
    let to = unq(m[2]), tx = unq(m[4]); const w = /^(.+?) (that|i'?m|i|we|he|she|it|can|could|are|is|happy|see|let'?s|on|good|thanks|sorry|yes|no|hey|hi|what|when|where|how|do|don'?t|please|if|you|the|my|to)$/i.exec(to); if (w && !/^(?:my|the)$/i.test(w[1])) { to = w[1]; tx = (/^that$/i.test(w[2]) ? '' : w[2] + ' ') + tx; }
    return { v: 'draft', kind: /email/i.test(m[1]) ? 'email' : 'text', to, about: !!m[3], text: tx };
  }

  /* reminders */
  if (is(/^(?:cancel|delete|remove|clear|stop|turn off|drop) (?:(all|every)(?: of)? )?(?:my |the )?(?:(.+?) )?(?:reminders?|alarms?)(?: (?:to|about|for|that|at) (.+))?$/i) && !/^(?:a|an)$/i.test(m[2] || '')) return { v: 'remdel', all: !!m[1] && !m[2] && !m[3], q: unq(m[3] || m[2] || '') };
  if (is(/^(?:remind me|set (?:a |an |me a )?(?:(?:daily|weekly|monthly) )?(?:reminder|alarm)(?: for me)?|(?:add |new )?(?:a )?reminder|ping me|nudge me|alert me|don'?t let me forget)\b[:,]?\s*(.*)$/i)) {
    const bf = /^(.*?)\b(half an|an?|\d{1,3}|five|ten|fifteen|twenty|thirty|forty five|one|two|three) ?(minutes?|mins?|hours?|hrs?|days?) (?:before|ahead of|early|earlier|beforehand)\b\s*(.*)$/i.exec(m[1]);
    if (bf) { const n = /^half/i.test(bf[2]) ? 0.5 : NUMW[bf[2].toLowerCase()] || +bf[2]; return { v: 'remind', title: unq(bf[1].replace(/^(?:to|about)\s+/i, '')), before: n * (/^d/i.test(bf[3]) ? 1440 : /^h/i.test(bf[3]) ? 60 : 1), src: W(bf[4]), w: W('') }; }
    const rep = /^set (?:a |an |me a )?(daily|weekly|monthly) /i.exec(seg), w = W((rep ? rep[1] + ' ' : '') + m[1]);
    if (!w.rest && /\balarm\b/i.test(seg.slice(0, 24))) w.rest = 'Alarm';
    return { v: 'remind', title: unq(w.rest.replace(/^(?:(?:to|that|about|of|for)\s+)+/i, '').replace(/^i (?:need|have|should|want)(?: to)? /i, '')), w };
  }
  if (is(/^wake me(?: up)?\b\s*(.*)$/i)) return { v: 'remind', title: 'Wake up', w: W(m[1]) };
  if (is(/^(?:remember|don'?t forget) to (.+)$/i)) { const w = W(m[1]); return w.t || w.rel || w.mid ? { v: 'remind', title: unq(w.rest), w } : { v: 'add', kind: 'task', title: unq(w.rest), w }; }

  /* journal, notes, goal, memory */
  if (is(/^(?:add|put|write)(?: (?:a )?(?:line|this|an entry))? (?:to|in|into) (?:my |the )?(?:journal|diary)\b\s*[:,-]?\s*(?:that )?(.+)$/i) || is(/^(?:(?:add|write|new) (?:a |an )?)?(?:journal|diary)(?: (?:line|entry|today|this|that))?\s*[:,-]?\s+(.+)$/i) || is(/^(?:log|journal)(?: (?:today|that|this))?\s*[:,-]?\s+(.+)$/i) || is(/^(?:add|put|write) (.+) (?:to|in|into) (?:my |the )?(?:journal|diary)$/i)) return { v: 'note', title: 'Journal', text: unq(m[1]), stamp: true };
  if (is(/^(?:add|append|put|write) (?:to|in|into) (?:my |the )?([\w' &-]{2,40}?) notes?\s*[:,-]\s*(.+)$/i)) return { v: 'note', title: cap(m[1]), text: unq(m[2]) };
  if (is(/^(?:make|create|start|add)(?: me)? (?:a )?(?:new )?note (?:called|named|titled) ([\w' &-]{2,40}?)\s*(?:[:,-]|saying|that says)\s*(.+)$/i)) return { v: 'note', title: cap(m[1]), text: unq(m[2]) };
  if (is(/^(?:(?:add|make|take|save|write)(?: me)? (?:a )?(?:quick )?note(?: to self)?|note to self|note(?: down)?|write (?:this )?down|jot (?:this )?down|jot)(?: that)?\s*[:,-]?\s+(.+)$/i)) return { v: 'note', title: '', text: unq(m[1]) };
  if (is(/^(?:add|append|put) (.+) (?:to|in|into) (?:my |the )?(?:([\w'&-]{2,30}) )?notes?$/i)) return { v: 'note', title: m[2] && !/^(?:day|today'?s?|planner)$/i.test(m[2]) ? cap(m[2]) : '', text: unq(m[1]) };
  if (is(/^(?:set|make|change) (?:my |the |today'?s |tomorrow'?s )?(?:main )?(?:goal|focus)(?: for)?(?: (today|tomorrow|the day))?(?: (?:to be|to|as|is|:)| ?:)? (.+)$/i) || is(/^(?:my |today'?s |tomorrow'?s )(?:main )?(?:goal|focus)(?: for)?(?: (today|tomorrow|the day))?(?: is(?: to)?| ?:) (.+)$/i)) return { v: 'goal', day: /tomorrow/i.test(seg.slice(0, 40)) ? P.addDays(today, 1) : today, text: unq(m[2]) };
  if (is(/^(?:remember|keep in mind|don'?t forget)(?: that)?[:,]? (.+)$/i)) return { v: 'remember', text: unq(m[1]) };
  if (is(/^forget (?:about |that |what i (?:said|told you) about )?(.+)$/i)) return /^(?:it|that|this|everything|all)\b/i.test(m[1]) ? null : { v: 'forget', q: unq(m[1]) };

  /* Personal: bills, shifts, dates (this phone only) */
  if (is(/^(?:mark )(?:my |the )?(.+?)(?: bill)? (?:as )?paid$/i) || is(/^(?:i(?:'ve| have)?(?: just| already)? )?paid (?:my |the |for )?(.+?)(?: bill)?(?: today| already)?$/i)) return { v: 'paid', q: unq(m[1]) };
  if (is(/^(?:delete|remove|drop|cancel) (?:my |the )?(.+?) bill$/i)) return { v: 'billdel', q: unq(m[1]) };
  if (is(/^(?:add|put|new|track|save)\b(?: (?:a|an|my|the|new))*\s+(.+)$/i)) {
    const r = m[1].replace(LISTX, '').replace(/\s+(?:to|on|in) (?:my |the )?(?:personal(?: page)?|bills?(?: list)?)$/i, (x) => (/bill/i.test(x) ? ' bill' : ''));
    if (/^(?:bill|shift|work shift)s?$/i.test(r)) return { v: 'personal', want: /bill/i.test(r) ? 'bill' : 'shift', text: '' };
    if (/^(?:task|to-?do|event|reminder|note)\b/i.test(r)) { /* the Planner's, below */ }
    else if (/\bbills?\b/i.test(r) && /\d/.test(r) || /\b(?:rent|subscription|insurance|phone plan)\b.*\$ ?\d/i.test(r)) return { v: 'personal', want: 'bill', text: r.replace(/\b(?:a )?(?:new )?bill\b(?: (?:for|of))?\s*:?/i, ' ') };
    else if (/\bshifts?\b/i.test(r) && /\d/.test(r)) return { v: 'personal', want: 'shift', text: r };
    else if (/\b(?:birthday|bday|anniversary|passport|licen[cs]e|registration|lease)\b/i.test(r)) { const w = W(r); if (w.day && !w.t && !w.rel) return { v: 'personal', want: 'date', text: r.replace(/\bbirthday (?:for|of)\b/i, 'birthday') }; }
  }
  if (is(/^i(?:'m| am)? work(?:ing)? (.*\d.*)$/i) && W(m[1]).t2 || is(/^i work (.*\d ?(?:-|to) ?\d.*)$/i)) return { v: 'personal', want: 'shift', text: 'work ' + m[1] };

  /* the Planner */
  if (is(/^(?:move|push|bump) (?:all(?: of)?|every(?:thing|one)?)(?: on)? (?:my |the )?(?:open )?(?:tasks?|to-?dos?|list) (?:to|till|until) (.+)$/i)) { const w = W(m[1]); if (w.day && !w.rest) return { v: 'bulk', w }; }
  if (is(/^(?:move|push|reschedule|bump|roll)(?: over)? (?:all |everything |all of )?(?:my |the )?(?:(overdue|late|unfinished|open|remaining|leftover)(?: tasks?| ones?| stuff| things)?|everything(?: else)?)\s*(?:to|till|until|for|into)?\s+(.+)$/i)) { const w = W(m[2]); if (w.day && !w.rest) return { v: 'bulk', late: /overdue|late/i.test(m[1] || ''), w }; }
  if (/^(?:move|push|bring|shift|change) (?:on|along|ahead|over|out|it on|forward)$/i.test(seg) || /^did\b/i.test(seg)) return null;
  if (is(/^(?:move|reschedule|push|bump|shift|change|postpone|delay|bring)\s+(?:back |forward |up )?(.+)$/i)) {
    let b = m[1]; const back = /^(?:bring|move)\b.*\b(?:up|forward|earlier)\b/i.test(seg) || /\bearlier\b/i.test(seg);
    const dl = /^(.+?)\s+(?:back |up |forward |out )?(?:by )?(\d+|an?|half an|one|two|three|thirty|fifteen|forty five) ?(minutes?|mins?|hours?|hrs?|days?|weeks?)(?: (?:later|earlier|back|forward|up))?$/i.exec(b);
    if (dl && !/\b(?:in|to|for)$/i.test(dl[1])) { const n = /^half/i.test(dl[2]) ? 0.5 : NUMW[dl[2].toLowerCase()] || +dl[2], u = dl[3].toLowerCase(), sg = back ? -1 : 1; return { v: 'move', src: W(dl[1].replace(/\s+(?:back|up|forward|out)$/i, '')), by: /^[dw]/.test(u) ? { d: sg * n * (/^w/.test(u) ? 7 : 1) } : { m: sg * n * (/^h/.test(u) ? 60 : 1) } }; }
    b = b.replace(/\s+(?:back|up|forward|over)(?=\s+(?:to|till|until)\b)/i, '');
    const rx = /\s+(?:to|till|until|for|on|at)\s+/gi; let x;
    while ((x = rx.exec(b))) { const word = x[0].trim().toLowerCase(), w = W((word === 'to' || word === 'till' || word === 'until' || word === 'for' ? '' : word + ' ') + b.slice(x.index + x[0].length)); if (w.any && !w.rest) return { v: 'move', src: W(b.slice(0, x.index)), w }; rx.lastIndex = x.index + 1; }
    const w = W(b); if (/^(?:change|bring|shift)\b/i.test(seg) && !w.any) return null;
    return { v: 'move', src: { rest: w.rest }, w };
  }
  if (is(/^mark everything (?:as )?(?:done|finished)$/i) || is(/^(?:mark|check(?: off)?|finish|complete) (?:all(?: of)?|every(?:thing)?(?: on)?) ?(?:my |the )?(?:open )?(?:tasks?|to-?dos?|list)(?: (?:for )?today)?(?: (?:as )?(?:done|finished|complete|off))?$/i)) return { v: 'finall' };
  if (is(/^(?:mark|check) (?:off )?(.+?) (?:as )?(?:done|finished|completed?|off)$/i) || is(/^(?:finish|complete|check off|tick off|cross off|cross out)(?: off)? (.+)$/i)) return { v: 'finish', q: unq(m[1].replace(LISTX, '')), src: W(unq(m[1].replace(LISTX, ''))) };
  if (is(/^(?:i(?:'ve| have|'m| am)? (?:just |already )?(?:finished|completed|did|done with|got done with)|(?:just |already )?(?:finished|completed|done with|got done with)) (.+)$/i)) return { v: 'finish', q: unq(m[1].replace(LISTX, '')), src: W(unq(m[1].replace(LISTX, ''))), soft: true };
  if (seg.split(' ').length <= 9 && is(/^(?!is\b|are\b|what|when|how|why|who|did\b|do\b)(.+?)(?: is| are|'s)? (?:done|finished|completed)(?: now)?$/i)) return { v: 'finish', q: unq(m[1]), src: W(unq(m[1])), soft: true };
  if (is(/^(?:delete|remove|cancel|drop|scrap|get rid of|take)\s+(?:off )?(all (?:of )?|every )?(.+)$/i)) { if (/\b(?:memor(?:y|ies)|about me|you know|facts?|history|keys?|apps?|chat|data|everything)\b/i.test(m[2])) return null; const q = m[2].replace(LISTX, '').replace(/^(?:my |the )?(?:task|event|to-?do|appointment)s? (?:to |called |named )?/i, ''); if (/^take\b/i.test(seg) && q === m[2]) return null; return { v: 'del', all: !!m[1], src: W(q) }; }
  if (is(/^(add|put|schedule|create|new|book|set up|block(?: off| out)?|pencil in|i have|i've got|i got|got)\b\s*(.+)$/i) || is(/^(task|to-?do|event)\s*[:,-]?\s+(.+)$/i)) {
    const vb = m[1].toLowerCase(), listed = /\b(?:planner|calendar|schedule|list|agenda)\b/i.test(m[2]), wk = /\b(event|appointment|meeting)\b/i.test(m[2]);
    let b = m[2].replace(LISTX, '').replace(/\s+(?:to|on|in) (?:my |the )(?:planner|calendar|schedule|to-?do(?: list)?|task list|list|agenda)(?=\s+(?:for|on|at|by|today|tomorrow|next|this)\b)/i, '').replace(/^(?:in|on|to) (?:my |the )?(?:planner|calendar|list|to-?do list)\s*[:,]?\s*/i, '');
    const k = /^(?:(?:a|an|the|another|new) )*(task|to-?do|event|appointment|calendar event)\b(?: (?:to|for|called|named|that says))?\s*[:,-]?\s*(.*)$/i.exec(b);
    const kind = /^task|^to/.test(vb) || (k && /task|do/i.test(k[1])) ? 'task' : k || vb === 'event' ? 'event' : '';
    if (k) b = k[2];
    const w = W(b); let title = unq(w.rest).replace(/^(?:for )?(?:(?:a|an) )?(?=\w)/i, '').replace(LISTX, '');
    if (/^(?:put|create|new|book|set up|i have|i've got|i got|got|pencil in|block)/.test(vb) && !kind && !listed && !(w.t || w.rel || w.mid) && !(wk && w.day)) return null;
    if (/^(?:i have|i've got|i got|got)/.test(vb) && !w.t) return null;
    if (!kind && !w.any && /\b(?:accounts?|evals?|bots?|keys?|api|voice|widget|page|website|app)\b/i.test(title)) return null;
    let prio = 0; title = title.replace(/\s*(?:\bp([123])\b|\b(?:high|top) priority\b|!{2,})/i, (_, p) => { prio = p ? +p : 1; return ''; }).trim();
    return { v: 'add', kind: kind || (w.t || w.rel || w.mid || wk && w.day || /^(?:schedule|book|block|pencil)/.test(vb) ? 'event' : 'task'), named: !!kind, title, w, prio, sched: /^(?:schedule|book|pencil)/.test(vb) };
  }
  return null;
}

/* ------------------------------------------------------------------------------------------------ the tools the model may ask for */
const S1 = (d) => ({ type: 'string', description: d }), P1 = (props, req) => ({ type: 'object', properties: props, required: req || [], additionalProperties: false });
export const DEFS = [
  { name: 'know_now', description: 'What needs him right now, ranked (deadlines that cost money first), with the reason, the deadline and the source. At most 5; empty when nothing is due.', parameters: P1({}) },
  { name: 'plan_day', description: 'Fit his open Planner tasks around his events and fixed times. Shows the plan; saves only after he says yes.', parameters: P1({ day: S1('"today" or "tomorrow"') }), write: true },
  { name: 'act_add', description: 'Add a task or an event to his Planner. Waits for his yes.', parameters: P1({ kind: { type: 'string', enum: ['task', 'event'] }, title: S1('what'), when: S1('his own words for the day and time, e.g. "tomorrow at 3pm", "Fri 2pm to 4pm"') }, ['kind', 'title']), write: true },
  { name: 'act_move', description: 'Move a task or an event to another day or time. Waits for his yes.', parameters: P1({ what: S1('words of its title'), to: S1('the new day / time in his words') }, ['what', 'to']), write: true },
  { name: 'act_finish', description: 'Mark a Planner task done. Waits for his yes.', parameters: P1({ what: S1('words of its title') }, ['what']), write: true },
  { name: 'act_delete', description: 'Delete a Planner task or event. Waits for his yes.', parameters: P1({ what: S1('words of its title') }, ['what']), write: true },
  { name: 'act_remind', description: 'Set a reminder ("in 20 minutes", "every Monday 9"). Waits for his yes.', parameters: P1({ text: S1('what to remind him of'), when: S1('when, in his words') }, ['text', 'when']), write: true },
  { name: 'act_note', description: 'Add a note, or a journal line, to his Planner. Waits for his yes.', parameters: P1({ text: S1('the note'), title: S1('the note it belongs to (optional)'), journal: { type: 'boolean' } }, ['text']), write: true },
  { name: 'act_goal', description: "Set today's goal in his Planner. Waits for his yes.", parameters: P1({ text: S1('the goal') }, ['text']), write: true },
  { name: 'act_personal', description: 'Add a bill, a work shift or a date to his private Personal page, or mark a bill paid on that list (never pays). Waits for his yes.', parameters: P1({ kind: { type: 'string', enum: ['bill', 'shift', 'date', 'paid'] }, text: S1('e.g. "Rent 1450 the 1st", "Fri 9-5"') }, ['kind', 'text']), write: true, private: true },
  { name: 'act_draft', description: 'Write a text or an email for him to copy or open in his own Messages / Mail app. Never sent.', parameters: P1({ kind: { type: 'string', enum: ['text', 'email'] }, to: S1('who'), subject: S1('email subject'), text: S1('the full message, ready to send, in his voice') }, ['kind', 'text']) },
  { name: 'act_share', description: 'Copy or share the last answer.', parameters: P1({ how: { type: 'string', enum: ['copy', 'share'] } }) },
  { name: 'act_remember', description: 'Remember, or forget, a fact he told JARVIS. Waits for his yes.', parameters: P1({ text: S1('the fact'), forget: { type: 'boolean' } }, ['text']), write: true },
  { name: 'act_undo', description: 'Undo the last change JARVIS made (within a day). Waits for his yes.', parameters: P1({}), write: true },
  { name: 'act_steps', description: 'Several changes in one ask: one summary, one yes. Each step in plain words, e.g. ["move the call to 3pm", "add gym at 6pm", "remind me at 5:30pm to pack"].', parameters: P1({ steps: { type: 'array', items: { type: 'string' }, maxItems: 10 } }, ['steps']), write: true },
];

export function createActPack(opts) {
  const o = obj(opts), env0 = obj(o.env);
  const nowMs = () => { const n = typeof o.now === 'function' ? o.now() : Date.now(); return n instanceof Date ? n.getTime() : Number(n) || Date.now(); };
  const store = () => { if (o.storage) return o.storage; try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } };
  const rd = (k) => { try { const s = store(); return s ? s.getItem(k) : null; } catch (_) { return null; } };
  const wr = (k, v) => { try { const s = store(); if (!s) return false; if (v == null) s.removeItem(k); else s.setItem(k, v); return true; } catch (_) { return false; } };
  const cache = {};
  const get = typeof o.get === 'function' ? o.get : async (path) => {
    const c = cache[path]; if (c && Date.now() - c.at < 60e3) return c.p;
    const p = (async () => { try { const a = new AbortController(), tm = setTimeout(() => a.abort(), 6000), r = await fetch(SITE + path + '?t=' + Math.floor(Date.now() / 60e3), { cache: 'no-store', signal: a.signal }); clearTimeout(tm); return r.ok ? await r.json() : null; } catch (_) { return null; } })();
    cache[path] = { at: Date.now(), p }; p.then((v) => { if (!v) delete cache[path]; }); return p;
  };
  let PM = o.planner || null, QM = o.quick || null;
  const planner = async () => PM || (PM = await import('../renaissance/plancore.js?v=7'));
  const quick = async () => QM || (QM = await import('../renaissance/personal_quick.js?v=3'));
  let pending = null, question = null, lapsed = null, last = null, lastText = '', gate = null;          // gate: which.js, may this sentence of his change that entry?
  const LINK = { planner: { href: SITE + 'renaissance/planner.html', label: 'Planner' }, personal: { href: SITE + 'renaissance/personal.html', label: 'Personal' } };
  const reply = (intent, text, x) => { const e = obj(x), t = str1(text); return { ok: true, text: t, say: e.say || t.replace(/\n+/g, ' '), intent: 'act_' + intent, ...e, result: e.result || (e.private ? { shown: '[shown to him]' } : { text: t.slice(0, 1500) }) }; };
  const str1 = (t) => String(t).replace(/[ \t]+/g, ' ').trim();
  const err = (intent, text, x) => reply(intent, text, { ...obj(x), ok: false });

  /* ---------------------------------------------------------------------------------------------- the stores: read, compare, write, read back */
  let memo = { key: null };
  class Stop extends Error { constructor(text, x) { super(text); this.x = x; } }
  async function load() {
    const P = await planner(), S = { P, bad: {}, locked: false }, json = (k) => { const v = rd(k); if (!v) return null; try { return JSON.parse(v); } catch (_) { return undefined; } };
    const T = json(P.TASKS_KEY), R = json(P.KEY);
    if (T === undefined || R === undefined || (T && !Array.isArray(T)) || (R && !isObj(R))) S.bad.planner = true;
    S.today = P.dayOf(new Date(nowMs())); S.min = P.nowOf(new Date(nowMs())).min;
    /* an old entry without an id gets a new one on every read: the same saved text gives the same ids here, so a "yes" finds what he was asked about */
    const old = rd(P.OLD_KEY), key = [rd(P.TASKS_KEY), rd(P.KEY), old].join('\u0001'); if (memo.key === key) { S.tasks = JSON.parse(memo.tasks); S.st = JSON.parse(memo.st); return loadRest(S, json); }
    S.tasks = P.normTasks(S.bad.planner ? [] : T || []); S.st = P.normState(S.bad.planner ? null : R);
    if (old && !S.bad.planner && !S.st.migrated.agora) { try { P.migrateAgora(JSON.parse(old), S.tasks, S.st, nowMs(), S.today); } catch (_) { /* unreadable: left alone */ } }
    memo = { key, tasks: JSON.stringify(S.tasks), st: JSON.stringify(S.st) };
    return loadRest(S, json);
  }
  function loadRest(S, json) {
    const A = json(ASST_KEY); if (A === undefined || (A && !isObj(A))) S.bad.asst = true;
    S.asst = { v: 1, ...obj(A) }; for (const k of ['facts', 'todos', 'notes', 'reminders']) S.asst[k] = arr(S.asst[k]).filter((x) => isObj(x) && x.text);
    const M = json(MEM_KEY); if (M === undefined) S.bad.mem = true; S.mem = { v: 1, items: arr(obj(M).items).filter(isObj) };
    const N = json(MONEY_KEY); if (N === undefined || (N && !isObj(N))) S.bad.money = true; S.mon = { kind: 'olympus-money-entries', v: 1, ...obj(N) }; for (const k of ['income', 'spend', 'recur', 'goals']) S.mon[k] = arr(S.mon[k]);
    const Z = obj(json(TIMER_KEY)); S.tm = { v: 1, timers: arr(Z.timers).filter((x) => isObj(x) && x.id && num(x.end) && num(x.dur)), watch: arr(Z.watch).filter((x) => isObj(x) && x.id).slice(0, 1) };
    S.locked = !!rd(PER_LOCK);
    const Q = S.locked ? null : json(PER_KEY); if (Q === undefined || (Q && !isObj(Q))) S.bad.per = true;
    S.per = S.locked ? null : (isObj(Q) && Q) || { kind: 'olympus-personal', v: 1 }; if (S.per) for (const k of ['shifts', 'bills', 'dates', 'notes', 'spots']) S.per[k] = arr(S.per[k]);
    return S;
  }
  const LISTS = [['task', (S) => S.tasks, 'planner'], ['event', (S) => S.st.events, 'planner'], ['pnote', (S) => S.st.notes, 'planner'], ['rem', (S) => S.asst.reminders, 'asst'], ['todo', (S) => S.asst.todos, 'asst'], ['fact', (S) => S.asst.facts, 'asst'],
    ['mem', (S) => S.mem.items, 'mem'], ['bill', (S) => (S.per ? S.per.bills : []), 'per'], ['shift', (S) => (S.per ? S.per.shifts : []), 'per'], ['pdate', (S) => (S.per ? S.per.dates : []), 'per'],
    ['spend', (S) => S.mon.spend, 'money'], ['income', (S) => S.mon.income, 'money'], ['sgoal', (S) => S.mon.goals, 'money'], ['habit', (S) => S.st.habits, 'planner'], ['waiting', (S) => S.st.waiting, 'planner'], ['win', (S) => S.st.wins, 'planner'], ['sess', (S) => S.st.focus, 'planner'],
    ['timer', (S) => S.tm.timers, 'timers'], ['watch', (S) => S.tm.watch, 'timers']];
  const PRIV = { bill: 1, shift: 1, pdate: 1 };
  function flat(S) {
    const F = new Map();
    for (const [k, f] of LISTS) for (const x of f(S)) if (x && x.id) F.set(k + ':' + x.id, JSON.stringify(x));
    for (const d of Object.keys(S.st.days)) { const n = S.P.normDayPlan(S.st.days[d]); if (n) F.set('day:' + d, JSON.stringify(n)); }
    for (const d of Object.keys(S.st.habitLog)) if (Object.keys(S.st.habitLog[d]).length) F.set('hlog:' + d, JSON.stringify(S.st.habitLog[d]));
    return F;
  }
  function setPath(S, path, json) {
    const i = path.indexOf(':'), k = path.slice(0, i), id = path.slice(i + 1), v = json == null ? null : JSON.parse(json);
    if (k === 'day') { if (v) S.st.days[id] = v; else delete S.st.days[id]; if (v && v.focus) S.st.dayFocus[id] = v.focus; else delete S.st.dayFocus[id]; return; }
    if (k === 'hlog') { if (v) S.st.habitLog[id] = v; else delete S.st.habitLog[id]; return; }
    const L = LISTS.find((x) => x[0] === k)[1](S), at = L.findIndex((x) => x.id === id);
    if (v) { if (at >= 0) L[at] = v; else L.push(v); } else if (at >= 0) L.splice(at, 1);
  }
  const diff = (a, b) => { const out = []; for (const p of new Set([...a.keys(), ...b.keys()])) if (a.get(p) !== b.get(p)) out.push({ p, a: a.get(p) || null, b: b.get(p) || null }); return out; };
  const groupOf = (p) => { const k = p.slice(0, p.indexOf(':')); return k === 'day' || k === 'hlog' ? 'planner' : LISTS.find((x) => x[0] === k)[2]; };
  function write(S, groups) {
    const P = S.P, t = nowMs(), put = [];
    if (groups.has('planner')) { S.st.updated = t; put.push([P.TASKS_KEY, JSON.stringify(S.tasks)], [P.KEY, JSON.stringify(S.st)]); try { put.push([P.TODAY_KEY, JSON.stringify(P.todaySummary(S.tasks, S.st, t))]); } catch (_) { /* the summary is optional */ } }
    if (groups.has('asst')) put.push([ASST_KEY, JSON.stringify(S.asst)]);
    if (groups.has('mem')) put.push([MEM_KEY, JSON.stringify(S.mem)]);
    if (groups.has('per')) { S.per.updated = t; put.push([PER_KEY, JSON.stringify(S.per)], [PER_HOME, JSON.stringify(homeSummary(S))]); }
    if (groups.has('money')) put.push([MONEY_KEY, JSON.stringify(S.mon)]);
    if (groups.has('timers')) put.push([TIMER_KEY, S.tm.timers.length || S.tm.watch.length ? JSON.stringify(S.tm) : null]);
    const was = put.map(([k]) => [k, rd(k)]);
    if (put.every(([k, v]) => wr(k, v))) return () => { for (const [k, v] of was) wr(k, v); };
    for (const [k, v] of was) wr(k, v); return null;
  }
  /** ops on a fresh copy -> saved, read back, checked. { S (read back), changes } or throws Stop (nothing changed) */
  /* before something that exists is moved, changed or taken away: did he mean this one? (which.js; the Yes button and a page without it never ask) */
  const thing = (S, k, x) => { const o1 = obj(x), e = k === 'event' ? S.P.expand([x], S.today, S.P.addDays(S.today, 366))[0] : null; return { id: o1.id, kind: k, every: k === 'event' && !!o1.repeat && o1.repeat !== 'none', title: str(o1.title || o1.text || o1.name || '', 120), due: k === 'event' ? `${(e && e.occ) || o1.day}T${o1.start}` : o1.due ? `${o1.due}T${o1.time || ''}` : '' }; };
  const titles = (S) => S.st.events.map((x) => x.title).concat(S.tasks.filter((x) => !x.done).map((x) => x.text));
  async function meant(ops) { if (!gate) return true; const S = await load(), b = flat(S); let H = []; try { for (const op of ops) apply(S, op); H = diff(b, flat(S)).filter((x) => x.a); } catch (_) { return true; } const S1 = await load(); return !H.length || gate(H.map((x) => thing(S1, x.p.split(':')[0], JSON.parse(x.a))).filter((x) => x.title), titles(S1)); }
  async function commit(ops) {
    const S = await load(), before = flat(S);
    for (const op of ops) apply(S, op);
    const want = diff(before, flat(S)), groups = new Set(want.map((x) => groupOf(x.p)));
    if (!want.length) throw new Stop('It is already like that. Nothing was changed.');
    for (const g of groups) if (S.bad[g]) throw new Stop(`Your saved ${g === 'planner' ? 'Planner' : g === 'per' ? 'Personal page' : g === 'money' ? 'Money page' : 'JARVIS list'} could not be read, so I will not write over it. Nothing was changed.`);
    const back = write(S, groups);
    if (!back) throw new Stop('I could not save that on this phone (storage is full or blocked). Nothing was changed.');
    const S2 = await load(), after = flat(S2), miss = want.filter((x) => { const got = after.get(x.p) || null; return got !== x.b; });
    if (miss.length) { back(); throw new Stop('I read it back and it was not all there, so I put everything back as it was. Nothing was changed.'); }
    for (const x of [o.assistant, o.mem]) try { if (x && typeof x.reload === 'function') x.reload(); } catch (_) { /* its own copy */ }
    try { if (typeof o.changed === 'function') o.changed([...groups]); } catch (_) { /* a listener */ }
    return { S: S2, changes: diff(before, after).filter((x) => want.some((y) => y.p === x.p)) };
  }

  /* ---------------------------------------------------------------------------------------------- undo (a day, item by item) */
  function undoList() {
    let l = []; try { l = arr(JSON.parse(rd(UNDO_KEY) || '[]')); } catch (_) { l = []; }
    const locked = !!rd(PER_LOCK), keep = l.filter((x) => isObj(x) && nowMs() - x.t < UNDO_MS && x.t <= nowMs() + 60e3 && arr(x.c).length && !(locked && x.c.some((y) => PRIV[y.p.split(':')[0]])));
    if (keep.length !== l.length) wr(UNDO_KEY, keep.length ? JSON.stringify(keep) : null);
    return keep;
  }
  const saveUndo = (l) => wr(UNDO_KEY, JSON.stringify(l.slice(-25)));

  /* ---------------------------------------------------------------------------------------------- Personal's own rules (renaissance/personal.js) */
  const monthsBetween = (a, b) => (+b.slice(0, 4) - +a.slice(0, 4)) * 12 + (+b.slice(5, 7) - +a.slice(5, 7));
  function nextBill(P, b, t) { let d = b.due, n = 0; if (b.every === 'once') return d; while (d < t && n++ < 600) d = b.every === 'week' ? P.addDays(d, 7) : P.addMonths(b.due, monthsBetween(b.due, d) + (b.every === 'year' ? 12 : 1), b.dom || +b.due.slice(8)); return d; }
  const okBill = (P, b) => isObj(b) && b.name && P.validDay(b.due);
  const wall = (day, hm) => { const [y, m, d] = day.split('-').map(Number); return new Date(y, m - 1, d, +hm.slice(0, 2), +hm.slice(3)).getTime(); };
  function shiftsFrom(S, from, days) {
    const P = S.P, out = [], d0 = P.addDays(P.dayOf(new Date(from)), -1);
    for (let i = 0; i <= days + 1; i++) { const day = P.addDays(d0, i); for (const s of S.per ? S.per.shifts : []) { if (!P.hmOk(s.start) || !P.hmOk(s.end) || !(s.kind === 'once' ? s.date === day : arr(s.days).includes(P.dow(day)))) continue; const a = wall(day, s.start), e = wall(s.end > s.start ? day : P.addDays(day, 1), s.end); if (e > from) out.push({ s: a, e, shift: s, day }); } }
    return out.sort((x, y) => x.s - y.s);
  }
  function homeSummary(S) {
    const P = S.P, n = nowMs(), rows = S.per.bills.filter((b) => okBill(P, b)).map((b) => ({ b, k: P.daysBetween(S.today, nextBill(P, b, S.today)) })), wk = rows.filter((r) => r.k >= 0 && r.k < 7);
    return { v: 1, updated: n, locked: false, shifts: shiftsFrom(S, n, 14).slice(0, 20).map((x) => ({ s: x.s, e: x.e })), bills7: wk.length, sum7: Math.round(wk.reduce((a, r) => a + (+r.b.amount || 0), 0) * 100) / 100, late: rows.filter((r) => r.k < 0).length, any: S.per.shifts.length + S.per.bills.length + S.per.dates.length > 0 };
  }
  function shiftEvents(P, sh) {                                   // personal.js plannerEvents(): the same ids ('pws...'), so its own sync finds them equal
    const base = { title: 'Work' + (sh.place ? ' · ' + sh.place : ''), cal: 'work', start: sh.start, end: sh.end > sh.start ? sh.end : '', loc: sh.place, note: 'From Personal (your work schedule): edit or remove it there.' + (sh.end > sh.start ? '' : ` Ends ${P.fmtTime(sh.end)} the next day.`) };
    if (sh.kind === 'once') return [{ id: `pws${sh.id}d`, day: sh.date, repeat: 'none', ...base }];
    return sh.days.map((w) => { let d = sh.from; while (P.dow(d) !== w) d = P.addDays(d, 1); return { id: `pws${sh.id}d${w}`, day: d, repeat: 'weekly', ...base }; });
  }

  /* ---------------------------------------------------------------------------------------------- words for what is stored */
  const at = (S, day, hm) => `${S.P.dayWordLc(day, S.today)}${hm ? ' at ' + S.P.fmtTime(hm) : ''}`;
  const evWhen = (S, e, day) => `${S.P.dayWordLc(day || e.day, S.today)}${e.start ? ' at ' + S.P.fmtTime(e.start) + (e.end ? ' to ' + S.P.fmtTime(e.end) : '') : ', all day'}`;
  const tkWhen = (S, t) => (t.due ? at(S, t.due, t.time) : t.status === 'today' ? 'today' : 'no date');
  const msWhen = (S, ms) => { const d = new Date(ms); return at(S, S.P.dayOf(d), `${pad(d.getHours())}:${pad(d.getMinutes())}`); };
  const recWords = (S, r) => (r ? S.P.recurWords(r).replace(/^E/, 'e') : '');
  const REPEAT = { daily: 'every day', weekdays: 'every weekday', weekly: 'every week', biweekly: 'every 2 weeks', monthly: 'every month', yearly: 'every year' };
  const repeatOf = (r, day, P) => (!r ? 'none' : r.f === 'day' && r.n === 1 ? 'daily' : r.f === 'week' && r.n === 1 && arr(r.wd).join() === '1,2,3,4,5' ? 'weekdays' : r.f === 'week' && r.n <= 2 && arr(r.wd).length <= 1 && (!arr(r.wd).length || P.dow(day) === r.wd[0]) ? (r.n === 1 ? 'weekly' : 'biweekly') : r.n === 1 && r.f === 'month' ? 'monthly' : r.n === 1 && r.f === 'year' ? 'yearly' : '');

  /* ---------------------------------------------------------------------------------------------- when, exactly (or one short question) */
  class Ask extends Error { constructor(q, field, options) { super(q); this.field = field; this.options = options || []; } }
  const exists = (day, hm) => { const d = new Date(wall(day, hm)); return d.getHours() === +hm.slice(0, 2) && d.getMinutes() === +hm.slice(3); };
  function when(S, w, x) {
    const P = S.P, e = obj(x), today = S.today, now = nowMs(), title = e.title || '', fmt = P.fmtTime;
    if (w.bad === 'date') throw new Ask('That day does not exist. Which day?', 'when');
    if (w.bad === 'time') throw new Ask('That time does not exist. What time?', 'when');
    if (w.bad === 'past') throw new Ask('That day has passed. Which day?', 'when');
    if (w.bad === 'days') throw new Ask('That names two days. Say "every Monday and Wednesday", or one day at a time. Which?', 'when');
    if (w.bad === 'often') throw new Ask('I can repeat by the day, week or month, not by the hour. Which days, and what time?', 'when');
    if (w.rel) { const d = new Date(now + w.rel); return { at: d.getTime(), day: P.dayOf(d), hm: `${pad(d.getHours())}:${pad(d.getMinutes())}`, end: '' }; }
    if (w.day && w.day < today) throw new Ask(`${P.dayShort(w.day)} has passed. Which day?`, 'when');
    let day = w.day, t = w.t, hm = '', rec = w.rec ? P.normRecur({ ...w.rec, dom: w.rec.f === 'month' || w.rec.f === 'year' ? +(w.day || today).slice(8) : undefined }) : null;
    if (rec && rec.f === 'week' && !rec.wd.length) rec.wd = [P.dow(day || today)];
    const dflt = { morning: '09:00', afternoon: '15:00', evening: '18:00', night: '20:00' }[w.part] || '';
    if (w.mid) {
      if (w.day && w.day !== today && !w.part) throw new Ask(`Midnight at the start or the end of ${P.dayShort(w.day)}?`, 'when', [{ label: `Start (12:00 AM ${P.dayShort(w.day)})`, words: ['start', 'beginning'], w: { mid: false, t: { h: 12, m: 0, ap: 'am' } } }, { label: `End (12:00 AM ${P.dayShort(P.addDays(w.day, 1))})`, words: ['end'], w: { mid: false, day: P.addDays(w.day, 1), t: { h: 12, m: 0, ap: 'am' } } }]);
      hm = '00:00'; day = P.addDays(w.day || today, 1);
    } else if (t) {
      const am = `${pad(t.h % 12)}:${pad(t.m)}`, pm = `${pad(t.h % 12 + 12)}:${pad(t.m)}`, two = !t.ap && t.h >= 1 && t.h <= 12;
      if (t.h === 12 && !t.ap && w.part === 'night') { hm = '00:00'; day = P.addDays(day || today, 1); }
      else if (!two) hm = t.ap ? (t.ap === 'pm' ? pm : am) : `${pad(t.h)}:${pad(t.m)}`;
      else {
        const hint = w.part ? (w.part === 'morning' ? 'am' : 'pm') : e.near ? (Math.abs(P.toMin(am) - P.toMin(e.near)) < Math.abs(P.toMin(pm) - P.toMin(e.near)) ? 'am' : 'pm') : EVE.test(title) ? 'pm' : MORN.test(title) ? 'am' : '';
        const band = t.h === 12 || t.h <= 4 ? 'pm' : t.h >= 9 ? 'am' : '', live = (k) => rec || (day || today) !== today || P.toMin(k) > S.min;
        const choose = (d) => { const tag = P.dayWordLc(d, today), late = S.min >= 1200 && d !== today && !w.day && !w.part && (t.h === 12 || t.h <= 4), b = late ? '' : hint || band; if (b) return b === 'am' ? am : pm;
          throw new Ask(`${title ? `"${cap(title).slice(0, 60)}": ` : ''}${fmt(am)} or ${fmt(pm)}${rec ? '' : ' ' + tag}?`, 'when', [{ label: fmt(am), words: ['am', 'morning'], w: { day: rec ? w.day : d, t: { h: t.h, m: t.m, ap: 'am' } } }, { label: fmt(pm), words: ['pm', 'afternoon', 'evening', 'night'], w: { day: rec ? w.day : d, t: { h: t.h, m: t.m, ap: 'pm' } } }]); };
        const A = live(am), B = live(pm);
        if (A && B) hm = choose(day || today);
        else if ((A || B) && !(hint && !w.day && live(hint === 'am' ? am : pm) === false)) hm = A ? am : pm;
        else if (!w.day) { day = P.addDays(today, 1); hm = choose(day); }
        else hm = hint === 'am' ? am : pm;
      }
    } else if (dflt && !e.allDay) hm = dflt;
    if (rec) {
      if (!hm && e.needTime) throw new Ask(`What time ${recWords(S, rec)}?`, 'when');
      day = P.firstDue(rec, w.day || today); if (hm && wall(day, hm) <= now) day = P.nextDue(rec, day);
    }
    if (!hm) {
      if (w.vague && (e.needTime || !w.day)) throw new Ask(w.day ? 'What time today?' : e.whenQ || 'When?', 'when');
      if (e.needTime) throw new Ask(day ? `${title ? `"${cap(title).slice(0, 60)}": ` : ""}What time ${P.dayWordLc(day, today)}?` : e.whenQ || 'When?', 'when');
      return { day: day || e.day || '', hm: '', end: '', rec };
    }
    if (!day) { day = e.day || today; if (!e.day && P.toMin(hm) <= S.min) day = P.addDays(today, 1); }
    if (day < today || wall(day, hm) <= now) throw new Ask(`${fmt(hm)} ${P.dayWordLc(day, today)} has already passed. Tomorrow at ${fmt(hm)}?`, 'when', [{ label: `Tomorrow at ${fmt(hm)}`, words: ['tomorrow'], yes: true, w: { rec: w.rec, day: P.addDays(today, 1), part: '', mid: false, t: { h: (P.toMin(hm) / 60 | 0) % 12 || 12, m: P.toMin(hm) % 60, ap: hm < '12' ? 'am' : 'pm' } } }]);
    if (!exists(day, hm)) throw new Ask(`The clocks jump forward that night, so ${fmt(hm)} does not exist on ${P.dayShort(day)}. What time?`, 'when');
    let end = '';
    if (w.t2) { const a2 = P.toMin(`${pad(w.t2.h % 12)}:${pad(w.t2.m)}`), c = w.t2.ap ? [a2 + (w.t2.ap === 'pm' ? 720 : 0)] : w.t2.h > 12 ? [w.t2.h * 60 + w.t2.m] : [a2, a2 + 720], z = c.find((v) => v > P.toMin(hm)); if (z == null) throw new Ask('It ends before it starts. From when to when?', 'when'); end = P.toHm(z); }
    else if (w.dur && P.toMin(hm) + w.dur < 1440) end = P.toHm(P.toMin(hm) + w.dur);
    return { at: wall(day, hm), day, hm, end, rec };
  }

  /* ---------------------------------------------------------------------------------------------- the thing he means */
  function find(S, src, kinds, verb, least) {
    let q = String(src.rest || '').replace(/^(?:(?:my|the|that|this|a|an) )+/i, '').replace(/(\S) (?:one|thing)$/i, '$1').trim(); const P = S.P, out = [];
    if (/^(?:it|that|this|that one|one)?$/i.test(q) && !src.day && !src.t && last) { const L = LISTS.find((x) => x[0] === last.k), x = L && kinds.includes(last.k) && L[1](S).find((y) => y.id === last.id); if (x && gate && !gate([thing(S, last.k, x)], titles(S))) throw new Stop('', { soft: true }); if (x) return { k: last.k, x, occ: last.k === 'event' ? last.occ || x.day : '' }; }
    if (kinds.includes('rem') && /\b(?:reminder|alarm)\b/i.test(q)) { kinds = ['rem']; q = q.replace(/\b(?:the |my )?(?:reminder|alarm)(?: (?:to|for|about))?\b/ig, ' ').trim(); }
    const qt = tokens(synon(q)).filter((t) => !['task', 'event', 'the', 'my'].includes(t));
    const qt0 = tokens(q).filter((t) => !['task', 'event', 'the', 'my'].includes(t));
    if (!qt.length && !src.t && !src.day) throw new Ask(`Which one should I ${verb}?`, 'src');
    const fits = (day, hm) => (!src.day || day === src.day) && (!src.t || (!!hm && P.toMin(hm) % 720 === (src.t.h % 12) * 60 + src.t.m && (!src.t.ap || (P.toMin(hm) >= 720) === (src.t.ap === 'pm'))));
    const score = (title) => { const s0 = scoreOf(title, qt0, (x) => x); return s0 >= 1 || !qt.length ? s0 : Math.max(s0, 0.95 * scoreOf(title, qt, synon)); };
    const scoreOf = (title, qt, as) => { const tt = tokens(as(title)); if (!qt.length) return 1; const hit = qt.filter((a) => tt.some((b) => a === b || fuzzyEq(a, b) || (a.length > 3 && fuzzyEq(b, a)))).length; return hit / qt.length + (hit === tt.length && hit === qt.length ? 0.5 : 0); };
    const add = (k, x, title, occ, day, hm) => { const s = score(title); if (s >= (least || 0.6) && fits(day, hm)) out.push({ k, x, title, occ, day: day || '9999', hm, s }); };
    if (kinds.includes('task')) for (const t of S.tasks) if (!t.done) add('task', t, t.text, '', t.due || (t.status === 'today' ? S.today : ''), t.time);
    if (kinds.includes('event')) { const seen = new Set(); for (const e of P.expand(S.st.events, src.day && src.day < S.today ? src.day : S.today, P.addDays(S.today, 90))) { if (seen.has(e.id) || (src.day && e.occ !== src.day)) continue; seen.add(e.id); add('event', S.st.events.find((y) => y.id === e.id), e.title, e.occ, e.occ, e.start); } }
    if (kinds.includes('todo')) for (const t of S.asst.todos) if (!t.done) add('todo', t, t.text, '', '', '');
    if (kinds.includes('rem')) for (const r of S.asst.reminders) if (!r.fired && r.at) { const d = new Date(r.at); add('rem', r, r.text, '', P.dayOf(d), `${pad(d.getHours())}:${pad(d.getMinutes())}`); }
    if (kinds.includes('bill') && S.per) for (const b of S.per.bills) if (okBill(P, b)) add('bill', b, b.name, '', nextBill(P, b, S.today), '');
    if (!out.length) return null;
    const top = Math.max(...out.map((x) => x.s)), best = out.filter((x) => x.s >= top - 0.01).sort((a, b) => (a.day + (a.hm || '')).localeCompare(b.day + (b.hm || '')));
    if (best.length > 1) { const lab = (x) => `${x.title} (${x.k === 'event' ? evWhen(S, x.x, x.occ) : x.k === 'task' ? 'task, ' + tkWhen(S, x.x) : x.k === 'rem' ? 'reminder, ' + msWhen(S, x.x.at) : 'list'})`; throw new Ask(`Which one?\n${best.slice(0, 4).map((x, i) => `${i + 1}. ${lab(x)}`).join('\n')}`, 'pick', best.slice(0, 4).map((x) => ({ label: lab(x), pick: { k: x.k, id: x.x.id, occ: x.occ } }))); }
    return { k: best[0].k, x: best[0].x, occ: best[0].occ };
  }
  const picked = (S, d, kinds, verb) => { if (d.pick) { const L = LISTS.find((x) => x[0] === d.pick.k), x = L[1](S).find((y) => y.id === d.pick.id); if (x) return { k: d.pick.k, x, occ: d.pick.occ }; } return find(S, obj(d.src), kinds, verb, d.soft ? 0.75 : 0.6); };
  const missing = (what, where) => new Stop(`I cannot find "${what || 'that'}" ${where || 'in your Planner'}. Nothing was changed.`, { missing: true });
  /** what is already at that time: his timed events, timed tasks and fixed commitments (no end: an hour is taken as busy, as the Planner does; the new one 15 min) */
  function clash(S, day, hm, end, skip) {
    const P = S.P, a = P.toMin(hm), b = end ? P.toMin(end) : a + 15, hits = [];
    const see = (title, s, e, open) => { if (s < b && a < e) hits.push(`${title} (${P.fmtTime(P.toHm(s))}${open ? '' : ' to ' + P.fmtTime(P.toHm(e))})`); };
    for (const e of P.expand(S.st.events, day, day)) if (e.start && e.id !== skip) see(e.title, P.toMin(e.start), e.end ? P.toMin(e.end) : P.toMin(e.start) + 60, !e.end);
    for (const t of S.tasks) if (!t.done && t.id !== skip && t.due === day && t.time) see(t.text, P.toMin(t.time), P.toMin(t.time) + (t.est || 30), !t.est);
    for (const f of P.fixedOn(S.st.prefs.fixed, day)) see(f.label, f.s, f.e);
    if (S.per) for (const x of shiftsFrom(S, wall(day, '00:00'), 1)) if (x.day === day && !S.st.events.some((e) => e.id.startsWith('pws' + x.shift.id + 'd'))) see('Work', P.toMin(x.shift.start), x.shift.end > x.shift.start ? P.toMin(x.shift.end) : 1440);
    return hits;
  }
  const noClash = (S, d, day, hm, end, skip) => { if (d.force || !hm) return; const h = clash(S, day, hm, end, skip); if (h.length) throw new Ask(`That is at the same time as ${andList(h.slice(0, 2))}. Keep both, or another time?`, 'clash', [{ label: 'Keep both', words: ['both', 'anyway', 'keep', 'fine', 'still'], yes: true, set: { force: true } }]); };
  const guard = (text) => { if (hasSecret(text)) throw new Stop("I do not keep passwords, keys or card numbers. Your phone's Passwords app is the place for those. Nothing was changed."); if (TRADE.test(text) || safe(text) !== text) throw new Stop(`I never put orders, arming, sizing or bot switches on your list. ${CLICK} Nothing was changed.`); return text; };

  /* ---------------------------------------------------------------------------------------------- a draft -> an exact change (op) */
  async function build(S, d, prev) {
    const P = S.P, T = nowMs();
    switch (d.v) {
      case 'add': {
        if (!d.title) throw new Ask(`What should the ${d.kind} be called?`, 'title');
        const title = guard(cap(d.title)).slice(0, 200);
        if (d.kind === 'task') {
          const r = when(S, d.w, { title, allDay: true }); if (r.hm) noClash(S, d, r.day, r.hm, r.end);
          const t = P.makeTask({ text: title, due: r.day || '', time: r.hm, recur: r.rec || null, est: d.w.dur || null, prio: d.prio || 0, status: r.day ? '' : 'today' }, T);
          return { k: 'put', path: 'task:' + t.id, item: t, ref: { k: 'task', id: t.id }, say: `Add the task "${title}", ${tkWhen(S, t)}${r.rec ? ', ' + recWords(S, r.rec) : ''}`, title: title + (r.hm ? ` (${P.fmtTime(r.hm)})` : '') };
        }
        if (d.sched && d.w.day && !d.w.t && !d.w.part && !d.allDay) throw new Ask(d.block ? `"${title}", ${durWords(d.w.dur * 60e3)}: what time ${P.dayWordLc(d.w.day, S.today)}?` : `What time ${P.dayWordLc(d.w.day, S.today)}?`, 'when', [{ label: 'All day', words: ['all day', 'whole day', 'no time'], set: { allDay: true } }]);
        const r = when(S, d.w, { title, whenQ: `When is "${title}"?`, needTime: !d.w.day && !d.w.rec });
        const rep = repeatOf(r.rec, r.day, P);
        if (!rep) throw new Stop('The Planner repeats an event every day, weekday, week, 2 weeks, month or year. Say one weekday at a time. Nothing was changed.');
        noClash(S, d, r.day, r.hm, r.end);
        const e = P.normEvent({ id: P.newId('e'), title, cal: /\b(?:gym|workout|run|lift)\b/i.test(title) ? 'fitness' : 'personal', day: r.day, start: r.hm, end: r.end, repeat: rep });
        return { k: 'put', path: 'event:' + e.id, item: e, ref: { k: 'event', id: e.id, occ: e.day }, say: `Add "${title}", ${evWhen(S, e)}${rep !== 'none' ? ', ' + REPEAT[rep] : ''}`, title: title + (e.start ? ` (${P.fmtTime(e.start)})` : '') };
      }
      case 'move': {
        const hit = picked(S, d, ['event', 'task', 'rem'], 'move'); if (!hit) throw missing(d.src.rest);
        const x = hit.x;
        if (hit.k === 'event' && x.id.startsWith('pws')) throw new Stop('That is a work shift. Change it on your Personal page and the Planner follows. Nothing was changed.', { links: [LINK.personal] });
        const name = x.title || x.text, cur = hit.k === 'event' ? { day: hit.occ, hm: x.start } : hit.k === 'task' ? { day: x.due || S.today, hm: x.time } : (() => { const q = new Date(x.at); return { day: P.dayOf(q), hm: `${pad(q.getHours())}:${pad(q.getMinutes())}` }; })();
        let day, hm;
        if (d.w) { if (!d.w.any) throw new Ask(`Move "${name}" to when?`, 'when'); const w1 = !d.w.day && !d.w.rel && !d.w.rec && cur.day >= S.today ? { ...d.w, day: cur.day } : d.w, r = when(S, w1, { title: name, near: cur.hm && d.w.t && !d.w.t.ap ? cur.hm : '', day: cur.day >= S.today ? cur.day : '', allDay: !cur.hm && !d.w.t }); day = r.day || cur.day; hm = r.hm || cur.hm; if (r.end) d.newEnd = r.end; }
        else if (d.by.d) { day = P.addDays(cur.day, d.by.d); hm = cur.hm; }
        else { if (!cur.hm) throw new Ask(`"${name}" has no time yet. Move it to when?`, 'when'); const q = new Date(wall(cur.day, cur.hm)); q.setMinutes(q.getMinutes() + d.by.m); day = P.dayOf(q); hm = `${pad(q.getHours())}:${pad(q.getMinutes())}`; }
        if (day < S.today || (hm && wall(day, hm) <= T)) throw new Ask(`${hm ? P.fmtTime(hm) + ' ' : ''}${P.dayWordLc(day, S.today)} has already passed. Move "${name}" to when?`, 'when');
        if (day === cur.day && (hm || '') === (cur.hm || '') && !d.newEnd && (hit.k !== 'task' || x.due)) throw new Stop(`"${name}" is already there, ${P.dayWordLc(day, S.today)}${hm ? ' at ' + P.fmtTime(hm) : ''}. Nothing was changed.`);
        const nx = clone(x), was = hit.k === 'event' ? evWhen(S, x, hit.occ) : hit.k === 'task' ? tkWhen(S, x) : msWhen(S, x.at);
        if (hit.k === 'rem') { nx.at = wall(day, hm); nx.fired = 0; return { k: 'swap', path: 'rem:' + x.id, was: x, item: nx, ref: { k: 'rem', id: x.id }, say: `Move the reminder "${name}" from ${was} to ${msWhen(S, nx.at)}`, title: name }; }
        if (hit.k === 'task') { noClash(S, d, day, hm, '', x.id); P.moveTasks([nx], [nx.id], day, T); nx.time = hm; return { k: 'swap', path: 'task:' + x.id, was: x, item: nx, ref: { k: 'task', id: x.id }, say: `Move the task "${name}" from ${was} to ${tkWhen(S, nx)}`, title: name + (hm ? ` (${P.fmtTime(hm)})` : '') }; }
        const len = x.start && x.end ? P.toMin(x.end) - P.toMin(x.start) : 0, end = d.newEnd || (len && hm && P.toMin(hm) + len < 1440 ? P.toHm(P.toMin(hm) + len) : '');
        if (x.repeat !== 'none') {                              // a repeating event: this one time only
          const one = P.normEvent({ ...x, id: P.newId('e'), day, start: hm, end, repeat: 'none', until: '', ex: [] }); nx.ex = [...x.ex, hit.occ].sort(); noClash(S, d, day, hm, end, x.id);
          return { k: 'swap', path: 'event:' + x.id, was: x, item: nx, more: { path: 'event:' + one.id, item: one }, ref: { k: 'event', id: one.id, occ: day }, say: `Move "${name}" from ${was} to ${evWhen(S, one)} (this one time; the repeat stays)`, title: name + (hm ? ` (${P.fmtTime(hm)})` : '') };
        }
        Object.assign(nx, { day, start: hm, end }); noClash(S, d, day, hm, end, x.id);
        return { k: 'swap', path: 'event:' + x.id, was: x, item: nx, ref: { k: 'event', id: x.id, occ: day }, say: `Move "${name}" from ${was} to ${evWhen(S, nx)}`, title: name + (hm ? ` (${P.fmtTime(hm)})` : '') };
      }
      case 'bulk': {
        const day = d.w.day, L = S.tasks.filter((t) => !t.done && (d.late ? P.isOverdue(t, S.today) : (P.isOverdue(t, S.today) || P.isToday(t, S.today)) && t.due !== day)); if (!L.length) throw new Stop(d.late ? 'Nothing is overdue. Nothing was changed.' : 'No open tasks to move. Nothing was changed.');
        return { k: 'many', items: L.map((t) => { const n = clone(t); P.moveTasks([n], [n.id], day, T); return { path: 'task:' + t.id, was: t, item: n }; }), say: `Move ${L.length} ${L.length === 1 ? 'task' : 'tasks'} to ${P.dayWordLc(day, S.today)}: ${L.slice(0, 6).map((t) => t.text).join('; ')}${L.length > 6 ? ` and ${L.length - 6} more` : ''}` };
      }
      case 'finall': {
        const L = S.tasks.filter((t) => !t.done && (P.isOverdue(t, S.today) || P.isToday(t, S.today)) && t.status !== 'someday'); if (!L.length) throw new Stop('No open tasks for today. Nothing was changed.');
        const items = []; for (const x of L) { const list = S.tasks.map(clone), { task, next } = P.complete(list, x.id, T, S.today); items.push({ path: 'task:' + x.id, was: x, item: task }); if (next) items.push({ path: 'task:' + next.id, item: next }); }
        return { k: 'puts', items, say: `Mark ${L.length === 1 ? 'your 1 open task' : `all ${L.length} open tasks`} for today done: ${L.slice(0, 6).map((t) => t.text).join('; ')}${L.length > 6 ? ` and ${L.length - 6} more` : ''}`, title: '', rep: () => `${L.length} ${L.length === 1 ? 'task' : 'tasks'} done` };
      }
      case 'finish': {
        const hit = picked(S, d, ['task', 'todo'], 'finish');
        if (!hit && !d.pick) {                                     // a thing on a named list ("check off milk"), or a habit ("did my reading")
          const R = more.tick(S, d.q); if (R.hits.length && !R.no.length) return more.tickOp(S, { v: 'ltick', name: '', items: R.hits.map((x) => x.c.text) });
          const tp = more.topDone(S, d.q); if (tp) return tp; const hb = more.habitHit(S, d.q, true); if (hb) return more.habitDone(S, hb);
        }
        if (!hit) { if (d.soft) throw new Stop('', { soft: true }); throw missing(d.q, 'in your open tasks'); }
        if (hit.k === 'todo') return { k: 'swap', path: 'todo:' + hit.x.id, was: hit.x, item: { ...hit.x, done: T }, say: `Mark "${hit.x.text}" done`, title: hit.x.text };
        const list = S.tasks.map(clone), { task, next } = P.complete(list, hit.x.id, T, S.today);
        return { k: 'swap', path: 'task:' + hit.x.id, was: hit.x, item: task, more: next ? { path: 'task:' + next.id, item: next } : null, ref: { k: 'task', id: hit.x.id }, say: `Mark "${hit.x.text}" done${next ? ` (it repeats: next one ${P.dayWordLc(next.due, S.today)})` : ''}`, title: hit.x.text };
      }
      case 'del': {
        const hit = picked(S, d, ['event', 'task', 'todo', 'rem'], 'delete'); if (!hit) throw missing(d.src.rest); const x = hit.x, name = x.title || x.text;
        if (hit.k === 'event' && x.id.startsWith('pws')) throw new Stop('That is a work shift. Remove it on your Personal page and the Planner follows. Nothing was changed.', { links: [LINK.personal] });
        if (hit.k === 'event' && x.repeat !== 'none' && !d.all) { const nx = clone(x); nx.ex = [...x.ex, hit.occ].sort(); return { k: 'swap', path: 'event:' + x.id, was: x, item: nx, say: `Delete "${name}", ${evWhen(S, x, hit.occ)} only (it repeats ${REPEAT[x.repeat]}; say "delete all ${name}" for every one)`, title: name }; }
        return { k: 'cut', path: hit.k + ':' + x.id, was: x, say: `Delete ${hit.k === 'task' ? 'the task ' : hit.k === 'rem' ? 'the reminder ' : ''}"${name}", ${hit.k === 'event' ? evWhen(S, x, hit.occ) + (x.repeat !== 'none' ? ' and every repeat' : '') : hit.k === 'task' ? tkWhen(S, x) : hit.k === 'rem' ? msWhen(S, x.at) : 'from your list'}`, title: name };
      }
      case 'remind': {
        if (d.before && !d.w.any) {
          let on = prev && prev.day && !d.src.rest ? { day: prev.day, hm: prev.hm, name: prev.title } : null;
          if (!on) { const h = picked(S, d, ['event', 'task'], 'remind you about'); if (!h) throw missing(d.src.rest); on = h.k === 'event' ? { day: h.occ, hm: h.x.start, name: h.x.title } : { day: h.x.due, hm: h.x.time, name: h.x.text }; if (on.hm) on.name += ` (${P.fmtTime(on.hm)})`; }
          if (!on.day || !on.hm) throw new Ask(`"${on.name}" has no time, so I cannot count back from it. When should I remind you?`, 'when');
          const q = new Date(wall(on.day, on.hm)); if (d.before % 1440) q.setTime(q.getTime() - d.before * 60e3); else q.setDate(q.getDate() - d.before / 1440);
          if (q.getTime() <= T) throw new Ask(`That is ${msWhen(S, q.getTime())}, which has already passed. When should I remind you?`, 'when');
          d = { ...d, title: d.title || on.name, at: q.getTime() };
        }
        const beside = prev && prev.day && !d.w.day && !d.w.rel && !d.w.rec && !d.w.mid;
        const title = guard(d.title ? cap(d.title) : prev && prev.title ? prev.title : ''); if (!title) throw new Ask('Remind you about what?', 'title');
        const r = d.at ? { at: d.at } : when(S, beside && prev.day !== S.today ? { ...d.w, day: prev.day } : d.w, { title: d.title, near: beside ? prev.hm : '', needTime: true, whenQ: 'When should I remind you?' });
        const rem = { id: uid('r', T), t: T, at: r.at, text: title.slice(0, 200), fired: 0 }; if (r.rec) rem.rep = { ...r.rec, hm: r.hm };
        return { k: 'put', path: 'rem:' + rem.id, item: rem, ref: { k: 'rem', id: rem.id }, soon: true, say: `Remind you ${msWhen(S, r.at)}${r.rec ? `, then ${recWords(S, r.rec)}` : ''}: "${rem.text}"`, title: rem.text };
      }
      case 'remdel': {
        const up = S.asst.reminders.filter((r) => !r.fired); if (!up.length) throw new Stop('You have no reminders set. Nothing was changed.');
        if (d.all || (!d.q && !d.pick && up.length === 1)) return { k: 'many', items: up.map((r) => ({ path: 'rem:' + r.id, was: r, item: null })), say: `Delete ${up.length === 1 ? `the reminder "${up[0].text}"` : `all ${up.length} reminders`}` };
        const w = readWhen(d.q, P, S.today), hit = picked(S, { pick: d.pick, src: w }, ['rem'], 'delete'); if (!hit) throw missing(d.q, 'in your reminders');
        return { k: 'cut', path: 'rem:' + hit.x.id, was: hit.x, say: `Delete the reminder "${hit.x.text}", ${msWhen(S, hit.x.at)}`, title: hit.x.text };
      }
      case 'note': {
        if (!d.text) throw new Ask(d.stamp ? 'What should the journal line say?' : 'What should the note say?', 'text');
        const dt = new Date(T), line = guard(cap(d.text)).slice(0, 2000), title = d.title || 'Day note', body = d.stamp ? `${P.fmtTime(`${pad(dt.getHours())}:${pad(dt.getMinutes())}`)}: ${line}` : line;
        const own = d.stamp || !d.title, n = S.st.notes.find((x) => x.title.toLowerCase() === title.toLowerCase() && (!own || x.day === S.today) && x.text.length + body.length < 3900);
        const where = d.stamp ? "today's journal" : d.title ? `your "${title}" note` : "today's note";
        if (n) return { k: 'swap', path: 'pnote:' + n.id, was: n, item: { ...n, text: (n.text.trim() ? n.text.trimEnd() + '\n' : '') + body, at: T }, say: `Add to ${where}: "${line}"`, title: line.slice(0, 60) };
        const id = P.newId('n'); return { k: 'put', path: 'pnote:' + id, item: { id, title, text: body, tags: [], day: own ? S.today : '', at: T }, say: `${own ? 'Add to' : 'Start'} ${where}: "${line}"`, title: line.slice(0, 60) };
      }
      case 'goal': { if (!d.text) throw new Ask('What is the goal?', 'text'); const text = guard(cap(d.text)).slice(0, 140), was = P.dayFocusOf(S.st, d.day), wd = P.dayWordLc(d.day, S.today); return { k: 'goal', day: d.day, text, was, say: `Set the goal for ${wd} to "${text}"${was && was !== text ? ` (now: "${was}")` : ''}`, title: text }; }
      case 'remember': { if (!d.text) throw new Ask('Remember what?', 'text'); return { k: 'mem', text: guard(cap(d.text)).slice(0, 400), say: `Remember: "${cap(d.text).slice(0, 400)}"` }; }
      case 'forget': {
        const m = createMemStore({ storage: { getItem: () => JSON.stringify(S.mem), setItem() {} }, now: nowMs }).search(d.q, 1)[0], qt = tokens(d.q);
        if (m && m.score >= 0.6) { const x = S.mem.items.find((y) => y.id === m.item.id); if (x) return { k: 'cut', path: 'mem:' + x.id, was: x, say: `Forget: "${x.text}"` }; }
        const f = S.asst.facts.map((x) => ({ x, s: qt.filter((a) => tokens(x.text).some((b) => fuzzyEq(a, b))).length / Math.max(1, qt.length) })).sort((a, b) => b.s - a.s)[0];
        if (f && f.s >= 0.6 && f.x.id) return { k: 'cut', path: 'fact:' + f.x.id, was: f.x, say: `Forget: "${f.x.text}"` };
        throw missing(d.q, 'in what you told me');
      }
      case 'personal': case 'paid': case 'billdel': {
        if (S.locked) throw new Stop('Your Personal page has a passcode, so I cannot open it from here. Open it, type your passcode, and add it there. Nothing was changed.', { links: [LINK.personal], private: true });
        if (d.v !== 'personal') {
          const hit = picked(S, { pick: d.pick, src: { rest: d.q } }, ['bill'], d.v === 'paid' ? 'mark paid' : 'delete'); if (!hit) throw Object.assign(missing(d.q, 'in your bills'), { x: { missing: true, private: true } });
          const b = hit.x, due = nextBill(P, b, S.today), nm = `${b.name} (${usd(+b.amount || 0)}, due ${P.dayWordLc(due, S.today)})`;
          if (d.v === 'billdel') return { k: 'cut', path: 'bill:' + b.id, was: b, priv: true, say: `Delete the bill ${nm} from your list. This cancels nothing with the company` };
          if (b.every === 'once') return { k: 'cut', path: 'bill:' + b.id, was: b, priv: true, say: `Mark ${nm} paid on your list and take it off. I do not pay anything` };
          const nx = { ...b, due: nextBill(P, b, P.addDays(due, 1)) }; return { k: 'swap', path: 'bill:' + b.id, was: b, item: nx, priv: true, say: `Mark ${nm} paid on your list; the next one is ${P.dayWordLc(nx.due, S.today)}. I do not pay anything` };
        }
        let q = null; try { q = (await quick()).parseQuick(d.text, S.today, d.want, P.toHm(S.min)); } catch (_) { throw new Stop('I could not open the Personal reader here. Add it on the page itself. Nothing was changed.', { links: [LINK.personal], private: true }); }
        if (!q || !q.rec) { const e = new Ask(`${q && q.need ? q.need : 'Say it with the day and the numbers'}. What is it?`, 'more'); e.priv = true; throw e; }
        const rec = q.rec; guard([rec.name, rec.place].filter(Boolean).join(' '));
        if (q.kind === 'bill') { const id = uid('b', T); return { k: 'put', path: 'bill:' + id, priv: true, item: { id, name: rec.name, amount: rec.amount, due: rec.due, every: rec.every, cat: rec.cat, autopay: rec.autopay, dom: +rec.due.slice(8) }, say: `Add the bill ${rec.name}, ${usd(rec.amount)}, ${rec.every === 'once' ? 'once' : 'every ' + rec.every}, next ${P.dayWordLc(rec.due, S.today)}` }; }
        if (q.kind === 'date') { const id = uid('d', T); return { k: 'put', path: 'pdate:' + id, priv: true, item: { id, name: rec.name, date: rec.date, kind: rec.kind, yearly: rec.yearly }, say: `Add the date ${rec.name}, ${P.dayShort(rec.date)}${rec.yearly ? ', every year' : ' ' + rec.date.slice(0, 4)}` }; }
        const id = uid('k', T), sh = { id, kind: rec.kind, days: rec.days, date: rec.date, from: S.today, start: rec.start, end: rec.end, place: rec.place || '', planner: true };
        return { k: 'shift', path: 'shift:' + id, item: sh, priv: true, say: `Add ${sh.kind === 'once' ? `a work shift ${P.dayWordLc(sh.date, S.today)}` : `your work shifts every ${andList(sh.days.map((i) => P.WD[i]))}`}, ${P.fmtTime(sh.start)} to ${P.fmtTime(sh.end)}${sh.end <= sh.start ? ' the next day' : ''}${sh.place ? ', ' + sh.place : ''} (Personal and the Planner)` };
      }
      default: { const op = await more.build(S, d); if (op) return op; throw new Stop('I cannot do that one.'); }
    }
  }
  const more = createMore({ Stop, Ask, picked, find, missing, guard, when, at, evWhen, tkWhen, msWhen, shiftsFrom, wall, nowMs, usd, uid, LINK, tokens, fuzzyEq, clone, rand: o.rand, billsNext: (S) => arr(S.per && S.per.bills).filter((b) => okBill(S.P, b)).map((b) => ({ b, day: nextBill(S.P, b, S.today) })).filter((x) => x.day >= S.today).sort((a, b) => a.day.localeCompare(b.day)) });
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const STALE = () => new Stop('That changed since I asked, so I left it alone. Nothing was changed. Say it again and I will use what is there now.');
  /* the change itself, on a copy; a target that moved or vanished between the question and the "yes" stops everything */
  function apply(S, op) {
    const cur = (path) => { const i = path.indexOf(':'); return LISTS.find((x) => x[0] === path.slice(0, i))[1](S).find((x) => x.id === path.slice(i + 1)) || null; }, put = (path, item) => setPath(S, path, item ? JSON.stringify(item) : null);
    const swap = (x) => { const c = cur(x.path); if (!c || !same(c, x.was)) throw STALE(); put(x.path, x.item || null); };
    if (op.path && op.path.startsWith('rem:') && op.soon && op.item.at <= nowMs()) throw new Stop(`That time (${msWhen(S, op.item.at)}) has passed while I waited. Nothing was changed. Give me a new time.`);
    if (S.locked && op.priv) throw new Stop('Your Personal page has a passcode now, so I left it alone. Nothing was changed.');
    if (op.path && op.path.startsWith('task:') && op.k === 'put' && S.tasks.filter((x) => !x.done).length >= S.P.MAX.tasks) throw new Stop('The task list is full. Nothing was changed.');
    if (op.k === 'put') put(op.path, op.item); else if (op.k === 'swap' || op.k === 'cut') { swap(op); if (op.more) put(op.more.path, op.more.item); }
    else if (op.k === 'many') op.items.forEach(swap); else if (op.k === 'puts') op.items.forEach((x) => put(x.path, x.item));
    else if (op.k === 'set') { const i = op.path.indexOf(':'), id = op.path.slice(i + 1), now = op.path.startsWith('day:') ? (S.st.days[id] ? S.P.normDayPlan(S.st.days[id]) : null) : S.st.habitLog[id] || null; if (!same(now, op.was)) throw STALE(); setPath(S, op.path, JSON.stringify(op.item)); }
    else if (op.k === 'goal') { if (S.P.dayFocusOf(S.st, op.day) !== op.was) throw STALE(); S.P.setDayFocus(S.st, op.day, op.text); }
    else if (op.k === 'shift') { put(op.path, op.item); for (const e of shiftEvents(S.P, op.item)) { const n = S.P.normEvent(e); S.st.events.push(n); } }
    else if (op.k === 'mem') { let raw = JSON.stringify(S.mem); createMemStore({ storage: { getItem: () => raw, setItem: (k, v) => { raw = v; } }, now: nowMs }).remember(op.text); S.mem = JSON.parse(raw); }
    else if (op.k === 'undo') { for (const x of op.c) setPath(S, x.p, x.a); }
  }
  /* what is really there now, in words */
  function report(S, op) {
    const g = (path) => { const i = path.indexOf(':'); return LISTS.find((x) => x[0] === path.slice(0, i))[1](S).find((x) => x.id === path.slice(i + 1)); };
    if (typeof op.rep === 'function') { const t = op.rep(S); if (t) return t; }
    if (op.k === 'goal') return `Goal for ${S.P.dayWordLc(op.day, S.today)}: ${S.P.dayFocusOf(S.st, op.day)}`;
    if (op.k === 'mem') { const x = S.mem.items.slice().reverse().find((y) => y.text.toLowerCase() === op.text.toLowerCase()); return x ? `Remembered: ${x.text}` : 'Not remembered'; }
    if (op.k === 'cut') return op.say.replace(/^Delete /, 'Deleted ').replace(/^Forget/, 'Forgotten').replace(/^Mark (.+?) paid on your list.*$/, 'Marked paid: $1');
    if (op.k === 'many') { const n = op.items.filter((x) => (x.item ? g(x.path) : !g(x.path))).length; return op.blocks ? `${n} ${n === 1 ? 'task' : 'tasks'} planned for ${S.P.dayWordLc(op.day, S.today)}` : `${n} of ${op.items.length} ${op.items[0].item ? 'moved to ' + S.P.dayWordLc(op.items[0].item.due, S.today) : 'reminders deleted'}`; }
    const path = op.more && /this one time/.test(op.say) ? op.more.path : op.path, k = path.split(':')[0], x = g(path); if (!x) return `Not there: ${op.title || ''}`;
    if (k === 'event') return op.item.ex && op.was && op.item.ex.length > op.was.ex.length && path === op.path ? op.say.replace(/^Delete /, 'Deleted ').replace(/ only \(.*$/, ' only') : `${x.title}: ${evWhen(S, x)}${x.repeat !== 'none' ? ', ' + REPEAT[x.repeat] : ''}`;
    if (k === 'task') return x.done ? `"${x.text}" is done${op.more ? ` (next one ${S.P.dayWordLc(op.more.item.due, S.today)})` : ''}` : `Task "${x.text}": ${tkWhen(S, x)}${x.recur ? ', ' + recWords(S, x.recur) : ''}`;
    if (k === 'todo') return `"${x.text}" is done`;
    if (k === 'rem') return `Reminder ${msWhen(S, x.at)}${x.rep ? `, then ${recWords(S, x.rep)}` : ''}: ${x.text}`;
    if (k === 'pnote') return `In the note "${x.title}": ${x.text.split('\n').pop()}`;
    if (k === 'bill') return `Bill ${x.name}: ${usd(x.amount)}, next ${S.P.dayWordLc(nextBill(S.P, x, S.today), S.today)}`;
    if (k === 'pdate') return `Date ${x.name}: ${S.P.dayShort(x.date)}`;
    return op.say.replace(/^Add /, 'Added ');
  }

  /* ---------------------------------------------------------------------------------------------- several drafts -> one summary -> one yes */
  const lead = (l, i) => (l.length > 1 ? `Step ${i + 1}: ` : '');
  async function propose(drafts, raw) {
    const S = await load(), ops = []; let i = 0;
    try {
      for (; i < drafts.length; i++) {
        const op = await build(S, drafts[i], ops[ops.length - 1]); apply(S, op); ops.push(op);
        const it = op.more && op.ref && op.more.path.endsWith(op.ref.id) ? op.more.item : op.item; if (it && op.ref && op.ref.k !== 'rem') { op.day = it.day || it.due || ''; op.hm = it.start || it.time || ''; }
        if (op.ref) { op.lastWas = last; last = op.ref; }
      }
    } catch (e) {
      const back = ops.find((x) => 'lastWas' in x); if (back) last = back.lastWas;
      if (e instanceof Ask) {
        question = { at: nowMs(), drafts, i, field: e.field, options: e.options, raw, text: lead(drafts, i) + e.message }; pending = null;
        const priv = !!e.priv || drafts.some((d) => /^(?:personal|paid|billdel)$/.test(d.v)); question.priv = priv;
        return reply('ask', question.text, { ask: { field: e.field, options: e.options.map((x) => x.label) }, private: priv, result: { asked_him: priv ? '[a question about his private page]' : e.message } });
      }
      if (e instanceof Stop) { if (e.x && e.x.soft) return null; return err('stop', lead(drafts, i) + e.message, { links: obj(e.x).links || [], private: !!obj(e.x).private || drafts.some((d) => /^(?:personal|paid|billdel)$/.test(d.v)), missing: !!obj(e.x).missing, step: i }); }
      throw e;
    }
    if (ops.length && ops[0]) { const f = ops.find((x) => 'lastWas' in x); if (f) last = f.lastWas; }
    return park(ops);
  }
  function park(ops, head, extra) {
    const old = live(), steps = ops.map((x) => x.say), priv = ops.some((x) => x.priv), one = steps.length === 1;
    pending = { token: uid('a', nowMs()), at: nowMs(), ops, steps, priv, cut: false, head: head || '' }; question = null; lapsed = null;
    const body = head ? head : one ? `${steps[0]}.` : `${steps.length} changes:\n${steps.map((s, i) => `${i + 1}. ${s}`).join('\n')}`;
    const text = `${body}\n${one || head ? 'Yes or no?' : `Save ${steps.length === 2 ? 'both' : 'all ' + steps.length}? Yes or no.`}${old ? `\n(Not saved, because you did not say yes: ${old.steps.join('; ')}.)` : ''}`;
    pending.summary = body;
    return reply('confirm', text, { say: `${one ? steps[0] + '.' : head ? head.split('\n')[0] : `${steps.length} changes. ` + steps.join('. ') + '.'} Yes or no?`, pending: { token: pending.token, id: pending.token, summary: body, steps }, private: priv, ...obj(extra), result: priv ? { waiting_for_his_yes: '[private, shown to him]' } : { waiting_for_his_yes: steps, saved: false } });
  }
  const live = () => { if (pending && nowMs() - pending.at > PENDING_MS) { lapsed = pending; pending = null; } if (question && nowMs() - question.at > PENDING_MS) question = null; return pending; };
  async function confirm(token) {
    const p = live();
    if (!p) return lapsed && (!token || token === lapsed.token) ? late() : token ? err('gone', 'That one is no longer waiting, so nothing was changed.') : null;
    if (token && token !== p.token) return err('gone', 'That one is no longer waiting, so nothing was changed.');
    pending = null; if (!await meant(p.ops)) return err('stop', 'Which one do you mean, sir? Say its name.');
    try {
      const { S, changes } = await commit(p.ops), u = p.ops[0].k === 'undo' ? p.ops[0] : null, lines = u ? [u.done] : p.ops.map((x) => report(S, x));
      let undoOk = true, l = undoList();
      if (u) l = l.map((x) => (x.id === u.uid ? { ...x, undone: !u.redo, ut: nowMs(), c: x.c.map((y) => (u.c.some((z) => z.p === y.p) ? y : null)).filter(Boolean) } : x)); else l = l.filter((x) => !x.undone).concat({ id: uid('u', nowMs()), t: nowMs(), say: p.steps, c: changes });
      undoOk = saveUndo(l);
      const ref = p.ops.slice().reverse().find((x) => x.ref); if (ref) last = ref.ref; lapsed = null;
      const text = `${lines.length === 1 ? (u ? lines[0] : `Done. ${cap(lines[0])}.`) : `Done, ${lines.length} changes saved:\n${lines.map((x, i) => `${i + 1}. ${cap(x)}`).join('\n')}`}${u ? (p.quick && !u.redo ? '\nSay "redo" to put it back.' : '') : undoOk ? '\nSay "undo" within a day to take it back.' : '\nThis one cannot be undone: there was no room to keep the old copy.'}`;
      const rem = p.ops.filter((x) => x.path && x.path.startsWith('rem:') && x.item);
      const out = reply('done', rem.length ? text.replace(/\nSay "undo"/, '\nI show it when JARVIS is open; for a ring with the phone locked, add it to your calendar too.\nSay "undo"') : text, { say: lines.length === 1 ? (u ? lines[0] : `Done. ${lines[0]}.`) : `Done. ${lines.length} changes saved.`, links: [p.priv ? LINK.personal : p.ops.every((x) => x.money || (u && x.c.every((y) => /^(?:spend|income|sgoal):/.test(y.p)))) ? { href: SITE + 'renaissance/money.html', label: 'Money' } : LINK.planner], private: p.priv, saved: true, result: p.priv ? { saved: '[private, shown to him]' } : { saved: lines } });
      if (rem.length) out.file = ics(rem.map((x) => x.item));
      return out;
    } catch (e) { if (e instanceof Stop) return err('stop', e.message, { private: p.priv }); throw e; }
  }
  const late = () => { const p = lapsed; lapsed = null; return err('late', `That waited more than 3 minutes, so I let it go and nothing was changed:\n${p.steps.join('\n')}\nSay it again if you still want it.`, { private: p.priv }); };
  function cancel() { const p = live(), q = question; pending = null; question = null; lapsed = null; return p || q ? reply('cancel', 'Okay, nothing was changed.') : null; }
  function ics(rems) {
    const z = (ms) => new Date(ms).toISOString().replace(/[-:]|\.\d{3}/g, ''), esc = (s) => s.replace(/[\\;,]/g, (c) => '\\' + c), loc = (ms) => { const d = new Date(ms); return `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}T${pad(d.getHours())}${pad(d.getMinutes())}00`; };
    const rule = (r) => (r ? [`RRULE:FREQ=${{ day: 'DAILY', week: 'WEEKLY', month: 'MONTHLY', year: 'YEARLY' }[r.f]};INTERVAL=${r.n || 1}${r.f === 'week' && arr(r.wd).length ? ';BYDAY=' + r.wd.map((i) => ['SU', 'MO', 'TU', 'WE', 'TH', 'FR', 'SA'][i]).join() : ''}`] : []);
    return { name: 'reminder.ics', mime: 'text/calendar', text: ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//JARVIS//EN', ...rems.flatMap((r) => ['BEGIN:VEVENT', 'UID:' + r.id, 'DTSTAMP:' + z(r.t), r.rep ? 'DTSTART:' + loc(r.at) : 'DTSTART:' + z(r.at), 'DURATION:PT5M', ...rule(r.rep), 'SUMMARY:' + esc(r.text), 'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + esc(r.text), 'TRIGGER:PT0M', 'END:VALARM', 'END:VEVENT']), 'END:VCALENDAR', ''].join('\r\n') };
  }

  /* ---------------------------------------------------------------------------------------------- undo / redo: a change like any other */
  /* His own "undo that" within 10 minutes of the change, with nothing changed since: done at once, because taking it back IS what he asked, he read that
     change when he said yes to it, and "redo" puts it back. Older, or partly changed since, or asked by the model: the summary and a "yes", as ever. */
  const UNDO_QUICK = 600e3;
  async function undo(redo, careful, only) {
    const S = await load(), F = flat(S); let l = undoList(), e = null; const stale = (x) => (redo ? [] : x.c).length && x.c.every((y) => /^(?:timer|watch):/.test(y.p) && (F.get(y.p) || null) !== y.b);
    for (;;) { e = l.slice().reverse().find((x) => !!x.undone === !!redo && (!only || x.c.some((y) => y.p === only))); if (e && stale(e)) { l = l.filter((x) => x !== e); saveUndo(l); } else break; }          // a timer that already rang is not a change to take back
    if (!e) return err('undo', redo ? 'Nothing to redo.' : 'Nothing to undo: I made no change in the last day.');
    const c = e.c.map((x) => (redo ? { p: x.p, a: x.b, b: x.a } : x)), ok = c.filter((x) => (F.get(x.p) || null) === x.b), off = c.length - ok.length;
    if (!ok.length) { saveUndo(l.filter((x) => x !== e)); return err('undo', `You changed that yourself since then, so I left it alone:\n${e.say.join('\n')}`); }
    const priv = ok.some((x) => PRIV[x.p.split(':')[0]]), what = e.say.map((s) => `"${s.replace(/"/g, "'")}"`).join(', ');
    const r = park([{ k: 'undo', c: ok, uid: e.id, redo: !!redo, priv, say: `${redo ? 'Do again' : 'Undo'} ${what}`, done: `${redo ? 'Done again' : 'Undone'}: ${e.say.join('; ')}.${off ? ` ${off} ${off === 1 ? 'part was' : 'parts were'} changed since, so I left ${off === 1 ? 'it' : 'them'} alone.` : ''}` }],
      off ? `${redo ? 'Do again' : 'Undo'} ${what}. ${off} ${off === 1 ? 'part has' : 'parts have'} changed since and will stay.` : '');
    if (careful || off || nowMs() - (redo ? e.ut || 0 : e.t) > UNDO_QUICK) return r;
    pending.quick = true; return confirm(pending.token);
  }

  /* ---------------------------------------------------------------------------------------------- the day plan */
  async function planDay(day) {
    const S = await load(), P = S.P, today = S.today; if (S.bad.planner) return err('plan', 'Your saved Planner could not be read. Open the Planner to look at it. Nothing was changed.');
    const [news, goals] = await Promise.all([get('nq/news_week.json'), get('business/goals.json')]).catch(() => [null, null]), wd = P.dayWordLc(day, today), marks = [];
    for (const e of arr(obj(news).events)) if (isObj(e) && P.validDay(e.date) && P.hmOk(e.time)) { const l = P.etToLocal(e.date, e.time); if (l.day === day) marks.push({ hm: l.time, title: `${str(e.title, 80)} (news)` }); }
    const cl = moneyDay(goals, day); if (cl) marks.push({ hm: cl.hm ? P.etToLocal(day, cl.hm).time : '', title: cl.what });
    const st2 = clone(S.st); marks.forEach((m, i) => { if (m.hm && /\(news\)$/.test(m.title)) st2.events.push(P.normEvent({ id: 'zz' + i, title: m.title, day, start: m.hm, end: P.toHm(Math.min(1439, P.toMin(m.hm) + 15)) })); });
    const shifts = shiftsFrom(S, wall(day, '00:00'), 1).filter((x) => x.day === day && !S.st.events.some((e) => e.id.startsWith('pws' + x.shift.id + 'd'))); shifts.forEach((x, i) => st2.events.push(P.normEvent({ id: 'zs' + i, title: 'Work', day, start: x.shift.start, end: x.shift.end > x.shift.start ? x.shift.end : '23:59' })));
    const plan = P.planDay(day, st2, S.tasks, today, S.min, {}), by = P.byIdMap(S.tasks), evs = P.expand(S.st.events, day, day);
    const rows = evs.map((e) => ({ hm: e.start, end: e.end, t: e.title, p: e.id.startsWith('pws') })).concat(shifts.map((x) => ({ hm: x.shift.start, end: x.shift.end, t: 'Work', p: true })), P.fixedOn(S.st.prefs.fixed, day).filter((f) => f.kind !== 'sleep').map((f) => ({ hm: P.toHm(f.s), end: f.e < 1440 ? P.toHm(f.e) : '', t: f.label })), marks.map((m) => ({ hm: m.hm, t: m.title })),
      S.tasks.filter((t) => !t.done && ((t.due === day && t.time) || (t.block && t.block.day === day && !plan.blocks.some((b) => b.id === t.id) && !P.missedBlocks([t], today, S.min).length))).map((t) => ({ hm: t.due === day && t.time ? t.time : t.block.start, end: t.due === day && t.time ? '' : t.block.end, t: t.text })), plan.blocks.map((b) => ({ hm: b.start, end: b.end, t: by.get(b.id).text, n: true, why: b.assumed ? '30 min assumed' : '' })))
      .sort((a, b) => (a.hm || '').localeCompare(b.hm || ''));
    const priv = rows.some((r) => r.p), line = (r) => `${r.hm ? P.fmtTime(r.hm) + (r.end ? ' to ' + P.fmtTime(r.end) : '') : 'All day'}: ${r.t}${r.n ? ' *' : ''}`, no = plan.unplaced.map((u) => `${by.get(u.id).text} (${u.why})`);
    const visual = { kind: 'day', title: `Plan for ${wd}`, data: { now: day === today ? P.toHm(S.min) : '', marks: rows.filter((r) => r.hm).map((r) => ({ t: r.hm, label: r.t })) }, from: 'The Planner on this phone' };
    const body = `${P.dayLong(day)}:${rows.length ? '\n' + rows.map(line).join('\n') : ' nothing on it.'}${no.length ? `\nDid not fit: ${no.slice(0, 5).join('; ')}.` : ''}`;
    const mask = { plan: rows.filter((r) => !r.p).map(line), private_items: rows.filter((r) => r.p).length };
    if (!plan.blocks.length) { const over = day === today && S.min >= P.dayWindow(S.st.prefs).sleep; return reply('plan', `${body}\n${over ? 'Your day is over by your own bedtime. Say "plan tomorrow".' : no.length ? 'Nothing else fits.' : 'No open task to place.'}`, { visual, from: visual.from, links: [LINK.planner], private: priv, result: mask }); }
    const items = plan.blocks.map((b) => { const t = by.get(b.id), n = clone(t); P.applyBlocks([n], [{ id: n.id, day, start: b.start, end: b.end }], nowMs()); return { path: 'task:' + t.id, was: t, item: n }; });
    const out = park([{ k: 'many', items, blocks: true, day, say: `Plan ${items.length} ${items.length === 1 ? 'task' : 'tasks'} for ${wd}` }], `${body}\n* = new. ${plan.blocks.some((b) => b.assumed) ? '30 minutes each when you gave no length. ' : ''}Save this plan?`, { visual, from: visual.from, private: priv });
    out.say = `${items.length} ${items.length === 1 ? 'task fits' : 'tasks fit'} ${wd}. First: ${by.get(plan.blocks[0].id).text} at ${P.fmtTime(plan.blocks[0].start)}. Save this plan, yes or no?`; out.result = { ...mask, waiting_for_his_yes: true, saved: false }; return out;
  }
  const HM12 = (s) => { const m = /(\d{1,2}):(\d\d) ([AP])M/.exec(s || ''); return m ? `${pad(+m[1] % 12 + (m[3] === 'P' ? 12 : 0))}:${m[2]}` : ''; };
  /** a date in the published plan that is about MFFU's 7 days: the deadline in words, never the click */
  function moneyDay(goals, day) { const w = arr(obj(goals).week).find((x) => isObj(x) && x.date === day && /7 days without a trade|keep-alive/i.test(`${x.what} ${x.why}`)); if (!w) return null; const c = /before (\d{1,2}:\d\d [AP]M) ET/.exec(w.what || ''); return { what: `MFFU 7-day deadline${c ? ` (${c[1]} ET)` : ''}`, hm: c ? HM12(c[1]) : '', cut: c ? c[1] : '' }; }

  /** his open tasks, counted and read out (nothing is changed) */
  /* the things he was just shown: "move the first one to monday"; "what's due tomorrow" with one thing there, then "push it to monday" */
  let seen = null; const NTH = { first: 0, '1st': 0, top: 0, second: 1, '2nd': 1, third: 2, '3rd': 2, fourth: 3, '4th': 3, fifth: 4, '5th': 4 };
  const ACTS = '(?:move|push|bump|reschedule|delay|postpone|finish|complete|delete|remove|cancel|mark|check off|cross off|scratch|rename|do)';
  function pointed(text) {
    if (!seen || nowMs() - seen.at > 600e3) return text; let m; const put1 = (i, name) => (name ? text.slice(0, i[0]) + name + text.slice(i[1]) : text);
    if ((m = new RegExp(`^(${ACTS} )(?:off )?(the (first|1st|top|second|2nd|third|3rd|fourth|4th|fifth|5th|last|\\d)(?: (?:one|thing|task|item))?|(?:number|#) ?(\\d))(?= |$)`, 'i').exec(text))) { const k = (m[3] || m[4]).toLowerCase(), n = k === 'last' ? seen.l.length - 1 : k in NTH ? NTH[k] : +k - 1; return put1([m[0].length - m[2].length, m[0].length], seen.l[n]); }
    if (seen.l.length === 1 && (m = new RegExp(`^(${ACTS} )(it|that|that one|this one)(?= |$)`, 'i').exec(text))) return put1([m[0].length - m[2].length, m[0].length], seen.l[0]); return text;
  }
  async function look(text) {                                        // he asked about one day: with exactly one thing there, "it" is that thing
    const m = /\b(tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b/i.exec(text); if (!m || !/^(?:what|anything|do i|is there|show)/i.test(text)) return;
    const S = await load(), P = S.P, day = readWhen(m[1], P, S.today).day; if (!day) return; const l = S.tasks.filter((x) => !x.done && x.due === day).map((x) => x.text).concat(P.expand(S.st.events, day, day).filter((e) => !e.id.startsWith('pws')).map((e) => e.title)); seen = l.length === 1 ? { at: nowMs(), l } : null;
  }
  async function openList() {
    const S = await load(), P = S.P; if (S.bad.planner) return err('list', 'Your saved Planner could not be read. Open the Planner to look at it.');
    const t = S.tasks.filter((x) => !x.done).sort(P.sortTasks), td = S.asst.todos.filter((x) => !x.done), n = t.length + td.length, from = 'The Planner on this phone';
    /* what is coming: his events and reminders of the next 7 days (an appointment is not a task, but it is on his mind when he asks) */
    const soon = P.expand(S.st.events, S.today, P.addDays(S.today, 7)).filter((e) => !e.id.startsWith('pws') && !(e.occ === S.today && e.start && wall(S.today, e.end || e.start) <= nowMs())).map((e) => ({ k: e.occ + (e.start || ''), id: e.id, t: `${e.title}, ${evWhen(S, e, e.occ)}` }))
      .concat(S.asst.reminders.filter((r) => !r.fired && r.at > nowMs() && r.at < nowMs() + 7 * 864e5).map((r) => { const q = new Date(r.at); return { k: `${P.dayOf(q)}${pad(q.getHours())}:${pad(q.getMinutes())}`, id: r.id, t: `reminder, ${r.text}, ${msWhen(S, r.at)}` }; })).sort((a, b) => a.k.localeCompare(b.k)).filter((x, i, l) => l.findIndex((y) => y.id === x.id) === i);
    const next = soon.length ? `Coming up: ${soon.slice(0, 3).map((x) => x.t).join('; ')}${soon.length > 3 ? `; and ${soon.length - 3} more this week` : ''}.` : '';
    if (!n) return reply('list', next ? `No open tasks. ${next}` : 'Your list is empty.', { from, links: [LINK.planner] });
    seen = { at: nowMs(), l: t.map((x) => x.text).concat(td.map((x) => x.text)) };
    const rows = t.map((x) => `${x.text}${more.openItems(x).length ? `: ${more.openItems(x).slice(0, 6).map((c) => c.text).join(', ')}${more.openItems(x).length > 6 ? '…' : ''}` : ''}${P.isOverdue(x, S.today) ? ` (overdue, ${P.dayWordLc(x.due, S.today)})` : P.isToday(x, S.today) ? ' (today)' : x.due ? ` (${P.dayWordLc(x.due, S.today)})` : ''}`).concat(td.map((x) => x.text));
    return reply('list', `${n} ${n === 1 ? 'thing' : 'things'} on your list:\n${rows.slice(0, 8).map((x, i) => `${i + 1}. ${x}`).join('\n')}${n > 8 ? `\nand ${n - 8} more.` : ''}${next ? '\n' + next : ''}`, { say: `${n} ${n === 1 ? 'thing' : 'things'} on your list. First: ${dot(rows[0])}`, from, links: [LINK.planner] });
  }
  /** the next 7 days (or next Monday to Sunday), day by day: events, tasks due, shifts, bills, big news, MFFU's 7-day dates */
  async function week(next) {
    const S = await load(), P = S.P, today = S.today; if (S.bad.planner) return err('week', 'Your saved Planner could not be read. Open the Planner to look at it.');
    const [news, goals] = await Promise.all(['nq/news_week.json', 'business/goals.json'].map((p) => Promise.resolve().then(() => get(p)).catch(() => null)));
    const d0 = next ? P.addDays(P.weekStart(today), 7) : today, days = Array.from({ length: 7 }, (_, i) => P.addDays(d0, i)), L = {}; let priv = false;
    const add = (day, hm, t, p) => { if (days.includes(day)) { (L[day] = L[day] || []).push({ hm: hm || '', t, p: !!p }); if (p) priv = true; } };
    for (const e of P.expand(S.st.events, d0, days[6])) if (!(e.occ === today && e.start && wall(today, e.end || e.start) <= nowMs())) add(e.occ, e.start, e.title, e.id.startsWith('pws'));
    for (const t of S.tasks) if (!t.done && t.due) add(!next && t.due < today ? today : t.due, t.time, t.text + (t.due < today ? ' (overdue)' : ''));
    for (const x of shiftsFrom(S, Math.max(wall(d0, '00:00'), next ? 0 : nowMs()), 8)) if (!S.st.events.some((e) => e.id.startsWith('pws' + x.shift.id + 'd'))) add(x.day, x.shift.start, `Work to ${P.fmtTime(x.shift.end)}`, true);
    if (S.per) for (const b of S.per.bills) if (okBill(P, b)) add(nextBill(P, b, d0), '', `${b.name}, ${usd(+b.amount || 0)}, due`, true);
    for (const e of arr(obj(news).events)) if (isObj(e) && P.validDay(e.date) && P.hmOk(e.time)) { const l = P.etToLocal(e.date, e.time); if (wall(l.day, l.time) > nowMs()) add(l.day, l.time, `${str(e.title, 80)} (news)`); }
    for (const d of days) { const m = moneyDay(goals, d); if (m && P.etEpoch(d, m.hm || '16:00') > nowMs()) add(d, '', m.what); }
    const from = 'The Planner on this phone, the news calendar', name = next ? 'Next week' : 'The next 7 days', used = days.filter((d) => L[d]);
    if (!used.length) return reply('week', `${name}: nothing planned.`, { from, links: [LINK.planner] });
    const one = (x) => (x.hm ? P.fmtTime(x.hm) + ' ' : '') + x.t, row = (d, keep) => { const a = L[d].filter(keep).sort((x, y) => x.hm.localeCompare(y.hm)); return a.length ? `${dayName(d)}: ${a.slice(0, 5).map(one).join('; ')}${a.length > 5 ? `; and ${a.length - 5} more` : ''}` : ''; };
    return reply('week', `${name}:\n${used.map((d) => row(d, () => true)).join('\n')}`, { from, links: [LINK.planner], private: priv, result: { week: used.map((d) => row(d, (x) => !x.p)).filter(Boolean), private_items: days.reduce((n, d) => n + (L[d] || []).filter((x) => x.p).length, 0) } });
  }

  /* ---------------------------------------------------------------------------------------------- what needs him right now */
  const CLK = { rapid2: 'Rapid EOD 25K #2' };
  async function knowNow() {
    const S = await load(), P = S.P, now = nowMs(), today = etDay(now), items = [];
    const [wr, goals, board, news, dec] = await Promise.all(['nq/week_review.json', 'business/goals.json', 'board/board.json', 'nq/news_week.json', 'business/decisions.json'].map((p) => Promise.resolve().then(() => get(p)).catch(() => null)));
    const add = (tier, sort, x) => items.push({ tier, sort, ...x });
    /* 1. MFFU's 7-day clocks */
    const wk = arr(obj(wr).weeks).find((x) => isObj(x) && arr(x.clock).length), days = {};
    for (const c of wk ? wk.clock : []) if (isObj(c) && P.validDay(c.hard) && c.hard >= today && P.daysBetween(today, c.hard) <= 5 && !(String(c.last_fill || '') > today) && !/blitz/i.test(c.name)) (days[c.hard] = days[c.hard] || []).push(CLK[String(c.name).toLowerCase()] || str(c.name, 40));
    for (const d of Object.keys(days)) { const m = moneyDay(goals, d), cut = m && m.hm ? m.hm : '16:00', end = P.etEpoch(d, cut); if (end <= now) continue;
      add(0, end, { id: 'clock', what: needs({ names: days[d], day: dayName(d) }).replace(/\.$/, '') + `: ${andList(days[d])}`, why: `MFFU can close an account after 7 days without a trade. ${CLICK}`, by: `${dayName(d)}${m && m.cut ? `, ${botStart(m.cut, d, now).full}` : ''}`, from: `Week review, ${str(obj(wr).built, 40) || 'no date on it'}` }); }
    /* 2. payout steps: only when the balance is really there */
    const at0 = arr(obj(board).accounts).find((a) => isObj(a) && a.key === 'atlas' && a.stage === 'funded' && num(a.balance) != null);
    if (at0) { const bal = at0.balance > 20000 ? at0.balance - 25000 : at0.balance, had = arr(obj(board).events).some((e) => /\bpayout\b.*\b(?:paid|received|approved)\b/i.test(String(obj(e).text))), need = had ? 2100 : 1350;
      if (bal >= need) add(0, now, { id: 'payout', what: `ATLAS funded is at ${usd(Math.round(bal))}: ${had ? 'the next payout ($1,000) can be asked for' : 'the first payout ($250) can be asked for'}`, why: `MFFU's line is ${usd(need)}. You ask for it yourself on MFFU's site.`, by: 'Open now', from: `The PC's report, ${num(at0.src_t) ? dayName(etDay(at0.src_t * 1000)) : 'no date'}` }); }
    /* 3. bills (this phone only) */
    if (S.per) for (const b of S.per.bills) if (okBill(P, b)) { const due = nextBill(P, b, S.today), k = P.daysBetween(S.today, due); if (k > 3) continue; add(0, wall(due, '23:59'), { id: 'bill', private: true, what: `${b.name}, ${usd(+b.amount || 0)}, ${k < 0 ? `was due ${P.dayWordLc(due, S.today)}` : `is due ${P.dayWordLc(due, S.today)}`}`, why: b.autopay ? 'It pays itself: have the money there.' : 'It is on your bills list.', by: P.dayShort(due), from: 'Personal, on this phone' }); }
    /* 4. today: his events, his reminders, the news */
    const day = P.expand(S.st.events, S.today, S.today).filter((e) => e.start && wall(S.today, e.end || e.start) > now);
    for (const e of day.slice(0, 3)) { const on = wall(S.today, e.start) <= now; add(1, wall(S.today, e.start), { id: 'event', private: e.id.startsWith('pws'), what: e.title, why: on ? 'It is on now.' : 'It is on your Planner today.', by: `${P.fmtTime(e.start)}${e.end ? ' to ' + P.fmtTime(e.end) : ''} today`, from: 'The Planner on this phone' }); }
    for (const r of S.asst.reminders) if (!r.fired && r.at > now && P.dayOf(new Date(r.at)) === S.today && !day.some((e) => r.text.toLowerCase().startsWith(e.title.toLowerCase()))) add(1, r.at, { id: 'reminder', what: r.text, why: 'You asked me to remind you.', by: `${P.fmtTime(P.toHm(P.nowOf(new Date(r.at)).min))} today`, from: 'Your reminders on this phone' });
    for (const e of arr(obj(news).events)) if (isObj(e) && e.date === today && P.hmOk(e.time) && P.etEpoch(e.date, e.time) > now) add(1, P.etEpoch(e.date, e.time), { id: 'news', what: str(e.title, 80), why: 'High-impact US news: the market can jump.', by: `${P.fmtTime(e.time)} ET today`, from: 'The news calendar' });
    /* 5. tasks due, then the yes / no questions waiting */
    const due = S.tasks.filter((t) => P.isOverdue(t, S.today) || (P.isToday(t, S.today) && t.due === S.today)).sort(P.sortTasks);
    if (due.length) { const lateN = due.filter((t) => P.isOverdue(t, S.today)).length; add(2, now, { id: 'tasks', what: `${due.length} ${due.length === 1 ? 'task' : 'tasks'} due: ${due.slice(0, 3).map((t) => t.text).join('; ')}${due.length > 3 ? '…' : ''}`, why: lateN ? `${lateN} ${lateN === 1 ? 'is' : 'are'} overdue.` : 'Due today.', by: 'Today', from: 'The Planner on this phone' }); }
    const qs = askTodos(dec, today).concat(arr(obj(dec).items).filter((x) => isObj(x) && x.status === 'open' && x.question));
    qs.forEach((q, i) => { const t = str(q.question, 240); if (!t || safe(t) !== t || /blitz/i.test(t)) return; add(3, i, { id: 'question', what: t, why: str(safe(q.why), 200) || 'It waits for your yes or no.', by: str(q.by, 60) || 'No deadline', from: `Decisions list, ${dayName(str(obj(dec).updated, 10)) || 'no date'}` }); });
    items.sort((a, b) => a.tier - b.tier || a.sort - b.sort);
    const top = items.slice(0, 5).map(({ tier, sort, ...x }) => x), priv = top.some((x) => x.private);
    const read = [wr, goals, board, dec].some(Boolean), blind = read ? '' : ' I could not read the account files just now, so I only checked this phone.';
    const result = { items: top.map((x) => (x.private ? { what: '[private, shown to him]' } : { what: x.what, why: x.why, by: x.by, from: x.from })), more: Math.max(0, items.length - 5) };
    if (!top.length) return reply('know', `Nothing needs you right now.${blind}`, { quiet: read, items: [], result: { ...result, note: read ? 'nothing is due' : 'account files not reachable' }, from: read ? 'The account files, the Planner and Personal' : 'This phone only' });
    return reply('know', top.map((x, i) => `${i + 1}. ${dot(x.what)}\n${x.by}. ${x.why}`).join('\n') + (blind ? '\n' + blind.trim() : ''), { say: `${top.length === 1 ? 'One thing' : `${top.length} things`}. First: ${dot(top[0].what)} ${top[0].by}.`, items: top, quiet: false, private: priv, result, from: [...new Set(top.map((x) => x.from))].join(' · ') });
  }

  /* ---------------------------------------------------------------------------------------------- drafts, copy, share: no write, never sent */
  let lastDraft = null;
  async function draft(d) {
    const kind = d.kind === 'email' ? 'email' : 'text', num1 = (/\+?\d[\d() -]{6,}\d/.exec(d.to || '') || [''])[0].replace(/[^\d+]/g, ''), mail = (/[^\s@<>]+@[^\s@<>]+\.\w{2,}/.exec(d.to || '') || [''])[0], hi = /^(?:my|the|an?) /i.test(d.to || '') && !/^(?:my|the) (?:mom|dad|mother|father)/i.test(d.to), who = ((n) => (/^an? /i.test(n) ? n : cap(n)))(String(d.to || '').replace(/^(?:my|the) /i, '').replace(mail || '\u0002', '').replace(num1 ? /\+?\d[\d() -]{6,}\d/ : /\u0002/, '').trim());
    if (!d.text) { question = { at: nowMs(), drafts: [{ ...d, v: 'draft' }], i: 0, field: 'text', options: [], raw: '', text: `What should the ${kind}${who ? ' to ' + who : ''} say?` }; pending = null; return reply('ask', question.text, { ask: { field: 'text', options: [] } }); }
    if (hasSecret(d.text)) return err('stop', 'I do not put passwords, keys or card numbers in a message.');
    let body = String(d.text).replace(/[\u0000-\u0009\u000b-\u001f]/g, ' ').trim().slice(0, 3000); const subject = str(d.subject, 120) || (kind === 'email' ? cap(str(body, 60).replace(/[.!?].*$/, '')) : '');
    let C = null, subj = subject; if (d.ready) subj = d.subject || subject; else if (d.about) { C = compose({ kind, to: hi && !/^(?:my|the) /i.test(d.to) ? d.to : String(d.to || '').replace(/^(?:my|the) /i, (x) => (/^(?:boss|manager|landlord|teacher|coach|client|customer|barber|dentist)/i.test(d.to.slice(x.length)) ? x : '')), topic: body, me: str(rd('olympus.me'), 40) }); body = C.body; subj = str(d.subject, 120) || C.subject; }
    if (!C && !d.ready) { body = cap(body.replace(/\bi'?m\b/gi, "I'm").replace(/\bi\b/g, 'I')); if (!/[.!?)]$/.test(body)) body += '.'; if (kind === 'email' && !/^(?:hi|hey|hello|dear)\b/i.test(body)) body = `Hi${who && !hi ? ' ' + who : ''},\n\n${body}\n\nThanks`; }
    let to1 = num1; if (!to1 && who && kind === 'text' && !/^an? /i.test(who)) { const S = await load(); to1 = more.numberOf(S, who); }
    const enc = encodeURIComponent, href = kind === 'email' ? `mailto:${enc(mail).replace(/%40/g, '@')}?subject=${enc(subj)}&body=${enc(body)}` : `sms:${to1}?&body=${enc(body)}`;
    lastText = body; lastDraft = { at: nowMs(), kind, to: d.to || '', topic: C ? C.topic : d.ready ? d.topic : 'own', about: C ? C.about : d.ready ? d.aboutText : '', me: C ? C.me : '', subject: subj, body };
    return reply('draft', `Draft ${kind}${who ? ' to ' + who : ''}${kind === 'email' ? `\nSubject: ${subj}` : ''}\n\n${body}\n\n${d.said ? d.said + ' ' : ''}Not sent. Copy it, or open it in ${kind === 'email' ? 'Mail' : 'Messages'} and press send yourself.`, { say: `Here is the draft${who ? ' to ' + who : ''}. It is not sent.`, copy: body, apps: [{ href, label: kind === 'email' ? 'Open in Mail' : 'Open in Messages' }], draft: { kind, to: who, subject: subj, body }, follow: ['make it shorter', C && C.topic === 'site' ? 'add the price' : 'make it friendlier', kind === 'email' ? 'turn it into a text' : 'turn it into an email'] });
  }
  async function share(how, env) {
    const e = { ...env0, ...obj(env) }, text = str1(typeof e.last === 'function' ? e.last() || lastText : e.last || lastText).slice(0, 6000); if (!text) return err('share', 'There is no answer to copy yet.');
    const f = how === 'share' ? e.share : e.copy; let ok = false; try { ok = typeof f === 'function' ? (await f(text)) !== false : false; } catch (_) { ok = false; }
    return ok ? reply('share', how === 'share' ? 'The share sheet is open. You choose where it goes.' : 'Copied. Paste it anywhere.', { copy: text, copied: how !== 'share', result: { done: how } }) : err('share', `This phone did not let me ${how} it by itself. Tap Copy under this answer.`, { copy: text, copied: false, result: { done: false } });
  }

  /* ---------------------------------------------------------------------------------------------- his words */
  const NOPE = { send: 'I never send anything. Open the draft in Messages or Mail and press send yourself.', pay: 'I never move money. I can remind you to pay it, or mark it paid on your list after you did.', post: 'I never post anything. I can write it for you to copy.' };
  async function drafts(text) {
    const P = await planner(), today = P.dayOf(new Date(nowMs())), segs = splitSteps(text), out = [];
    /* "remind me to pay rent and cancel netflix at 5": one reminder, its time is at the end */
    for (let i = 0; i < segs.length - 1; i++) { const a = readStep(segs[i], P, today); if (a && a.v === 'remind' && a.title && !a.w.any && !a.before && !/^(?:add|schedule|remind|note|journal|plan|set)\b/i.test(segs[i + 1])) { const g = readStep(segs[i] + ' and ' + segs[i + 1], P, today); if (g && g.w && g.w.any) segs.splice(i, 2, segs[i] + ' and ' + segs[i + 1]); } }
    for (const s of segs) {
      /* "add gym at 6 and dinner at 8": the verb carries over when both halves have their own time */
      const m = /^((?:add|schedule|put) )(.+)$/i.exec(s), parts = m ? m[2].split(/\s*,\s*(?:and\s+)?|\s+and\s+/i) : [];
      const split = parts.length > 1 && !/^(?:a )?note|journal|bill|shift/i.test(m[2]) && parts.every((x) => { const w = readWhen(x, P, today); return (w.t || w.rel) && w.rest; }) ;
      const ds = split ? parts.map((x) => readStep(m[1] + x, P, today)) : [readStep(s, P, today)];
      if (split && ds.every((d) => d && d.v === 'add')) { const own = ds.filter((d) => d.w.day); if (own.length === 1 && (own[0] === ds[0] || own[0] === ds[ds.length - 1])) for (const d of ds) if (!d.w.rel) d.w.day = own[0].w.day; }
      for (const d of ds) if (d) { d.raw = s; out.push(d); } else if (out.length && segs.length > 1) { const p = out.pop(), glued = readStep(p.raw + ' and ' + s, P, today); if (!glued) return { fail: s }; glued.raw = p.raw + ' and ' + s; out.push(glued); } else return segs.length > 1 ? { fail: s } : null;
    }
    return out.length ? { list: out } : null;
  }
  const ALONE = new Set(['undo', 'redo', 'know', 'plan', 'list', 'week', 'share', 'draft', 'no']);
  const alone1 = (d) => ALONE.has(d.v) || !!d.now || !!d.read;
  /* these answer or start at once, next to a change that waits for its "yes" */
  const atOnce = (d) => !!d.now || !!d.read || d.v === 'list' || d.v === 'week' || d.v === 'know' || (d.v === 'draft' && !!d.text);
  /** a timer or the stopwatch: nothing he keeps, so it starts at once, is read back like any save, and "undo" stops it again */
  let batch = 0;                                                     // two timers in one sentence are one thing to undo
  async function instantly(d) {
    const S = await load();
    try { const x = more.instant(S, d); await commit(x.ops); const L0 = undoList().filter((y) => !y.undone), z = L0[L0.length - 1], same = batch && z && z.id === batch; const add = { say: x.ops.map((y) => y.say), c: x.ops.map((y) => ({ p: y.path, a: y.was ? JSON.stringify(y.was) : null, b: y.item ? JSON.stringify(y.item) : null })) }, id = same ? z.id : uid('u', nowMs());
      saveUndo(same ? L0.slice(0, -1).concat({ ...z, say: z.say.concat(add.say), c: z.c.concat(add.c) }) : L0.concat({ id, t: nowMs(), ...add })); if (batch === 1 || batch) batch = id; ring(); return reply('timer', x.text, { say: x.say || x.text.split('\n')[0], visual: x.visual, from: 'This phone', saved: true, timer: x.timer }); }
    catch (e) { if (e instanceof Ask) { question = { at: nowMs(), drafts: [d], i: 0, field: e.field, options: [], raw: '', text: e.message }; return reply('ask', e.message, { ask: { field: e.field, options: [] } }); } if (e instanceof Stop) return err('stop', e.message, { links: [] }); throw e; }
  }
  async function single(d, env) {
    switch (d.v) {
      case 'undo': if (question && !live()) return cancel(); if (live()) { const p = pending; cancel(); return reply('cancel', `That was not saved yet, so I dropped it: ${p.steps.join('; ')}. Nothing was changed.`, { private: p.priv }); } return undo(false);
      case 'redo': return undo(true); case 'know': return knowNow(); case 'plan': return planDay(d.day); case 'list': return openList(); case 'week': return week(d.next); case 'share': return share(d.how, env); case 'draft': return draft(d);
      default: if (d.now) return instantly(d);
        try { const x = await more.read(await load(), d); return x ? reply('read_' + d.v, x.text, { ...x, from: x.from }) : null; } catch (e) { if (e instanceof Ask || e instanceof Stop) return err('stop', e.message); throw e; }
    }
  }
  const SAYS = { draft: 'the message', plan: 'the day plan', know: 'what needs you', list: 'your list', week: 'your week', undo: 'the undo', redo: 'the redo', share: 'the copy' };
  async function doDrafts(list, raw, env) {
    if (list.some((d) => d.v === 'no')) return err('never', NOPE[list.find((d) => d.v === 'no').why] + (list.length > 1 ? ' Nothing was changed.' : ''));
    if (list.length === 1 && alone1(list[0])) return single(list[0], env);
    if (list.every(alone1) && !atOnce(list[0])) {                    // "plan my day, set a timer and read my list": the first answers, what can run at once runs too, the rest is named
      const r = await single(list[0], env), more1 = list.slice(1), left = more1.filter((d) => !atOnce(d)); if (!r) return r;
      for (const d of more1.filter(atOnce)) { const x = await single(d, env); if (x) { r.text += '\n\n' + x.text; for (const k of ['apps', 'copy', 'draft', 'timer']) if (x[k] && !r[k]) r[k] = x[k]; r.private = true; } }
      if (left.length) r.text += `\nAsk me for ${andList(left.map((d) => SAYS[d.v] || 'the rest'))} on its own after this.`; return r;
    }
    const quick1 = []; batch = 1; try { for (const d of list.filter(atOnce)) { const x = await single(d, env); if (x) quick1.push(x); } } finally { batch = 0; }
    const front = quick1.length ? { text: quick1.map((x) => x.text).join('\n\n'), say: quick1.map((x) => x.say).join(' '), ...Object.assign({}, ...quick1.map((x) => { const y = {}; for (const k of ['apps', 'copy', 'draft', 'visual', 'timer']) if (x[k]) y[k] = x[k]; return y; })) } : null;
    list = list.filter((d) => !atOnce(d)); const work0 = list.filter((d) => !alone1(d));
    if (front && !work0.length) { const l2 = list.map((d) => d.v); return { ...quick1[0], ...front, private: true, text: front.text + (l2.length ? '\nAsk me for the rest on its own.' : '') }; }
    if (front) { const w = await doDrafts(list, raw, env); return w ? { ...w, ...front, text: `${front.text}\n\n${w.text}`, say: `${front.say} ${w.say}` } : { ...quick1[0], ...front }; }
    const alone = list.filter(alone1), work = work0;
    const r = await propose(work, raw);
    /* "delete X and Y" read as two steps, but the second is not a thing of its own: it was part of the first one's words */
    if (r && r.missing && r.step > 0 && work[r.step].raw && work[r.step - 1].raw && /^(?:remind|add|remember|note)$/.test(work[r.step - 1].v)) { const P = await planner(), g = readStep(work[r.step - 1].raw + ' and ' + work[r.step].raw, P, P.dayOf(new Date(nowMs()))); if (g) { g.raw = work[r.step - 1].raw + ' and ' + work[r.step].raw; return doDrafts([...work.slice(0, r.step - 1), g, ...work.slice(r.step + 1), ...alone], raw, env); } }
    if (r && alone.length) { const n = alone.map((d) => SAYS[d.v]); r.text += `\nAsk me for ${andList(n)} on its own after this.`; }
    return r;
  }
  /** an answer to the one open question -> the drafts with the hole filled, or null (it was something else) */
  async function answer(text) {
    const q = question, t = plain(text), P = await planner(), S = await load(), d = q.drafts[q.i]; let opt = null;
    if (q.options.length) {
      const n = /^(?:the )?(?:(first|1|one|1st)|(second|2|two|2nd)|(third|3|three|3rd)|(fourth|4|four|4th)|(last))(?: one)?$/.exec(t);
      if (n && q.field === 'pick') opt = q.options[n[5] ? q.options.length - 1 : [1, 2, 3, 4].findIndex((i) => n[i])]; else if (n && n[1] && q.options.length && /first/.test(t)) opt = q.options[0]; else if (n && n[2] && /second/.test(t)) opt = q.options[1];
      if (!opt && YES.test(t)) opt = q.options.find((x) => x.yes) || null;
      if (!opt) opt = q.options.find((x) => arr(x.words).some((w) => (' ' + t + ' ').includes(' ' + w + ' ')) && t.split(' ').length <= 6 && !/\d/.test(t)) || q.options.find((x) => t === plain(x.label)) || null;
      if (!opt && q.field === 'pick') { const w = readWhen(text, P, S.today), h = tokens(w.rest || t), sc = q.options.map((x) => ({ x, s: h.filter((a) => tokens(x.label).includes(a)).length + (w.t && x.label.includes(`${w.t.h % 12 || 12}:${pad(w.t.m)}`) ? 2 : 0) + (w.day && x.label.toLowerCase().includes(P.dayWordLc(w.day, S.today).toLowerCase()) ? 2 : 0) })).sort((a, b) => b.s - a.s); if (sc[0].s && (!sc[1] || sc[0].s > sc[1].s) && t.split(' ').length <= 6) opt = sc[0].x; }
    }
    const upd = (x) => { const l = q.drafts.slice(); l[q.i] = { ...d, ...x }; return l; };
    if (opt) return upd(opt.pick ? { pick: opt.pick } : opt.w ? { w: { ...obj(d.w), rel: 0, bad: '', vague: false, ...opt.w, any: true } } : opt.set || {});
    if (YES.test(t)) return null;
    if (['when', 'clash'].includes(q.field)) {
      const w = readWhen(text.replace(/^(?:make it|let'?s (?:do|say)|how about|say|maybe|no,?|then|at)\s+(?=\S)/i, (x) => (/at\s+$/i.test(x) ? 'at ' : '')), P, S.today); if (!w.any || w.rest.split(' ').filter((x) => !/^(?:it|please|is|good|then|instead|works|the|let's|do|say)$/i.test(x) && x).length) return null;
      const o1 = obj(d.w), m = { ...o1, bad: '', vague: false, ...(w.rel ? { rel: w.rel, t: null, day: '' } : {}), ...(w.day ? { day: w.day } : {}), ...(w.t ? { t: w.t, t2: w.t2, mid: false, rel: 0 } : {}), ...(w.mid ? { mid: true, t: null } : {}), ...(w.part ? { part: w.part } : {}), ...(w.rec ? { rec: w.rec } : {}), any: true };
      return upd({ w: m, by: null });
    }
    if (d.v === 'draft' && q.field === 'text' && /^(?:(?:hey|hi|hello)\b.{8,}|(?:can|could|should|are) we\b.+)/i.test(t)) return upd({ text: str(text, 2000) });      // a question for the person he writes to
    if (await drafts(text).then((x) => x && x.list && x.list[0].v !== 'finish')) return null;                                  // a new ask, not an answer
    if (/\?$/.test(text.trim()) || /^(?:plan|show|open|give|play|read|check|what|when|how|why|who|where|is|are|do|does|did|can|should)\b/i.test(t)) return null;
    if (q.field === 'dur') { const x = readMore('set a timer for ' + text.replace(/^(?:for|make it|like|about) /i, ''), (y) => readWhen(y, P, S.today), P, S.today); return x && x.v === 'timer' && x.ms ? upd({ ms: x.ms, label: d.label || x.label }) : null; }
    if (q.field === 'things') { const x = readMore(`add ${text} to my ${d.name} list`, (y) => readWhen(y, P, S.today), P, S.today); return upd({ items: x && x.items ? x.items : [cap(str(text, 120))], asked: true }); }
    if (q.field === 'usd') { const n = Number((/\d[\d,]*(?:\.\d+)?/.exec(text) || [''])[0].replace(/,/g, '')) * (/\dk\b/i.test(text) ? 1000 : 1); return n > 0 ? upd({ usd: n }) : null; }
    if (q.field === 'more') return upd({ text: `${d.text} ${text}` });
    if (q.field === 'src') return upd({ src: readWhen(text, P, S.today), q: str(text, 80) });
    return upd({ [q.field]: str(text, q.field === 'text' ? 2000 : 200) });
  }
  /** his own words are in it: it stays on the phone, and the model only learns that he saw it. Only a what's-due list of public items is not private. */
  const hush = (r) => { if (!r || (r.intent === 'act_know' && !arr(r.items).some((x) => x.private || OWN.has(x.id)))) return r; return { ...r, private: true, result: { shown: '[shown to him]' } }; };
  /** what stands in his calendar from today on, for "cancel that" (which.js) */
  const entries = async () => { const S = await load(); return S.P.expand(S.st.events, S.today, S.P.addDays(S.today, 366)).filter((e, i, l) => l.findIndex((y) => y.id === e.id) === i).map((e) => thing(S, 'event', S.st.events.find((y) => y.id === e.id))).filter((x) => x.id && x.title); };
  /** he said which one: that entry by its id, done at once. text: "delete it", "move it to friday", or "undo" = the last change of it */
  async function onIt(id, text) {
    if (text === 'redo') return hush(await undo(true)); const S = await load(); if (!S.st.events.some((e) => e.id === id)) return hush(err('stop', 'That one is no longer in your Planner. Nothing was changed.')); cancel(); seen = null; last = { k: 'event', id };
    let r = text === 'undo' ? await undo(false, false, `event:${id}`) : await ask1(text); if (r && r.pending && pending) r = await confirm(pending.token); return hush(r);
  }
  const OWN = new Set(['bill', 'event', 'reminder', 'tasks']);
  const door = createDoors();                                         // "open YouTube and search lofi" before the engine is awake (act-doors.js)
  const ask = async (text, env) => (await door(text)) || hush(await ask1(text, env));
  const asks0 = (x) => isQuestion(x);
  async function ask1(text0, env) {
    let text = saidAs(str(text0, 900)); const t = plain(text); if (!text || (GOTO.test(text) && !question)) return null; live();
    if (YES.test(t) && !(question && question.options.some((x) => x.yes))) {
      if (pending && pending.cut) { pending.cut = false; pending.at = nowMs(); return reply('confirm', `You asked me something else in between, so to be sure:\n${pending.summary}\nYes or no?`, { pending: { token: pending.token, id: pending.token, summary: pending.summary, steps: pending.steps }, private: pending.priv }); }
      seen = null; if (pending) return confirm(); if (lapsed) return late(); if (!question) return null;
      return reply('ask', `I still need this first: ${question.text}`, { private: !!question.priv, ask: { field: question.field, options: question.options.map((x) => x.label) } });
    }
    if (NO.test(t)) { const c = cancel(); return c; }
    /* right after a draft: "make it shorter", "add the price", "add that I'm free Tuesday", "turn it into an email" */
    const L = lastDraft; lastDraft = null; if (L && nowMs() - L.at < 600e3 && !question) { const n = tweak(L, text); if (n) return draft({ v: 'draft', ready: true, kind: n.kind, to: L.to, text: n.body, subject: n.subject, topic: L.topic, aboutText: L.about, said: n.note || '' }); }
    if (question && question.drafts[question.i].v === 'draft' && TRADE.test(text) && !/^(?:say|tell)\b/i.test(text)) { question = null; return null; }   // an order in place of the message: never written down, the hard lines answer
    if (question && question.drafts[question.i].v === 'draft' && question.field === 'text' && ELSE.test(plain(text))) { question = null; return null; }      // a new question of his is not the words of the message
    if (question) { const l = await answer(text); if (l) { const raw = question.raw; question = null; return alone1(l[0]) && l[0].v !== 'draft' ? doDrafts(l, raw, env) : l[0].v === 'draft' ? draft({ ...l[0], text: l[0].text.replace(/^(?:(?:to )?say|saying|that says|tell (?:him|her|them))(?: that)? /i, '') }) : propose(l, raw); } }
    if (pending && /^(?:yes|yeah|yep|ok|okay|sure)\b.{0,3}\b(?:and|but|also|to|for|plus|except)\b/i.test(text)) return reply('confirm', `Just "yes" saves this, "no" drops it:\n${pending.summary}\nThe rest you can say after.`, { pending: { token: pending.token, id: pending.token, summary: pending.summary, steps: pending.steps }, private: pending.priv });
    const am = pending && pending.ops.length === 1 && pending.src && /^(?:no,? |actually,? |wait,? )*(?:make it|change it to|do|at|instead at)\s+(.+?)(?: instead)?$/i.exec(text);
    if (am) { const P = await planner(), w = readWhen(am[1], P, P.dayOf(new Date(nowMs()))), d = pending.src; if (w.any && !w.rest && d.w) { pending = null; const r = await propose([{ ...d, w: { ...d.w, ...(w.t ? { t: w.t, t2: w.t2, rel: 0, mid: false } : {}), ...(w.day ? { day: w.day } : {}), ...(w.rel ? { rel: w.rel } : {}), any: true } }], text); if (pending) pending.src = d; return r; } }
    { const x = /^(pause|resume|stop|cancel|restart) (?:the )?(.{2,30})$/i.exec(text); if (x && readTimers().l.some((y) => y.label && plain(y.label) === plain(x[2]))) text += ' timer'; }   // "pause pizza"
    if (/^how long has it been$|^(?:how long|what) (?:is|does) it (?:at|say)(?: now)?$/i.test(t) && arr(readTimers().z.watch).length) text = 'how long on the stopwatch';
    if (asks0(text)) await look(text); else text = pointed(more.onIt(text));                                          // "add Dune to it", "take Dune off": the list he just used
    const D = await drafts(text), asks = isQuestion(text);
    if (asks && !(D && !D.fail && D.list.every((d) => READS.has(d.v, d)))) { if (pending) pending.cut = true; return null; }
    if (!D || D.fail) { if (D && D.fail && VERBED.test(D.fail)) return err('stop', `I did not understand this part: "${D.fail}". Nothing was changed. Say it one step at a time.`); if (pending) pending.cut = true; return null; }
    if (D.list.length === 1 && D.list[0].soft && pending) pending.cut = true;
    const r = await doDrafts(D.list, text, env); if (!r && pending) pending.cut = true;
    if (r && r.pending && pending && D.list.length === 1) pending.src = D.list[0];
    return r;
  }
  const VERBED = new RegExp('^' + VERB + '\\b', 'i');

  /* ---------------------------------------------------------------------------------------------- the pack contract (the model's door) */
  async function run(name, args, env) {
    const a = obj(args), P = await planner(), today = P.dayOf(new Date(nowMs())), W = (x) => readWhen(x, P, today), one = async (d) => { const r = await doDrafts([d], '', env); if (r && r.pending && pending) pending.src = d; return r || err('stop', 'I could not find that.'); };
    const need = (w) => { if (w.rest) w.bad = w.bad || 'time'; return w; };
    switch (name) {
      case 'know_now': return knowNow();
      case 'plan_day': return planDay(/tomorrow/i.test(a.day || '') ? P.addDays(today, 1) : today);
      case 'act_add': return one({ v: 'add', kind: a.kind === 'event' ? 'event' : 'task', title: unq(a.title), w: need(W(a.when || '')) });
      case 'act_move': { const w = need(W(a.to || '')); return one({ v: 'move', src: W(a.what || ''), w }); }
      case 'act_finish': return one({ v: 'finish', q: unq(a.what), src: W(a.what || '') });
      case 'act_delete': return one({ v: 'del', src: W(a.what || '') });
      case 'act_remind': return one({ v: 'remind', title: unq(String(a.text || '').replace(/^to /i, '')), w: need(W(a.when || '')) });
      case 'act_note': return one({ v: 'note', title: a.journal ? 'Journal' : cap(str(a.title, 60)), stamp: !!a.journal, text: str(a.text, 2000) });
      case 'act_goal': return one({ v: 'goal', day: today, text: str(a.text, 140) });
      case 'act_personal': return one(a.kind === 'paid' ? { v: 'paid', q: unq(a.text) } : { v: 'personal', want: ['bill', 'shift', 'date'].includes(a.kind) ? a.kind : 'bill', text: str(a.text, 200) });
      case 'act_draft': return draft({ kind: a.kind, to: str(a.to, 80), subject: a.subject, text: a.text });
      case 'act_share': return share(a.how === 'share' ? 'share' : 'copy', env);
      case 'act_remember': return one(a.forget ? { v: 'forget', q: unq(a.text) } : { v: 'remember', text: unq(a.text) });
      case 'act_undo': return undo(false, true);
      case 'act_steps': { const list = []; for (const s of arr(a.steps).slice(0, 10)) { const D = await drafts(str(s, 300)); if (!D || D.fail) return err('stop', `I did not understand this step: "${str(s, 120)}". Nothing was changed.`); list.push(...D.list); } return list.length ? doDrafts(list, '', env) : err('stop', 'No steps to do.'); }
      default: return err('unknown', 'I do not have that tool.');
    }
  }
  const PICK = [['know_now', /\b(?:know|needs? me|urgent|attention|due|deadline|right now)\b/], ['plan_day', /\bplan\b.*\b(?:day|today|tomorrow)\b|\borgani[sz]e\b/], ['act_steps', /\b(?:and|then|,)\s+(?:move|add|remind|delete|finish|cancel)\b/], ['act_remind', /\bremind|\balarm\b|\breminder/], ['act_move', /\b(?:move|reschedule|push|postpone|delay)\b/], ['act_finish', /\b(?:done|finish(?:ed)?|complete[d]?|check off)\b/], ['act_delete', /\b(?:delete|remove|cancel)\b/],
    ['act_personal', /\b(?:bills?|rent|shifts?|paid|birthday|subscription)\b/], ['act_draft', /\b(?:draft|write|text|email|message|reply)\b/], ['act_note', /\b(?:notes?|journal|jot|write down)\b/], ['act_goal', /\b(?:goal|focus)\b/], ['act_remember', /\b(?:remember|forget)\b/], ['act_undo', /\b(?:undo|revert|take (?:it|that) back)\b/], ['act_share', /\b(?:copy|share)\b/], ['act_add', /\b(?:add|schedule|put|book|task|event|appointment|calendar)\b/]];
  const pick = (text) => { const t = String(text || '').toLowerCase(); return PICK.filter(([, rx]) => rx.test(t)).map((x) => x[0]).slice(0, 5); };
  const ELSE = /^(?:any (?:big )?news|what(?:'?s| is| are| moved| happened)? (?!time\b).*\b(?:my|nq|market|news|accounts?|atlas|zlarior|bots?|trading)\b|how (?:are|is|much|many|do|did|close|far)\b.*\b(?:my|nq|atlas|zlarior|accounts?|bots?|trading|payout)\b|(?:show|open|brief) (?:me|my)\b|is the (?:market|bot)\b|good (?:night|morning)$)/i;
  function match(text1) { try { const text = saidAs(str(text1, 900)), t = plain(text); if (GOTO.test(text) && !question) return false; if ((pending || question || lapsed) && (YES.test(t) || NO.test(t))) return true; if (question) return true; if (!PM) return !isQuestion(text) && pick(text).length > 0; const asks = isQuestion(text), today = PM.dayOf(new Date(nowMs())); return splitSteps(text).some((s) => { const d = readStep(s, PM, today); return !!d && !d.soft && (!asks || READS.has(d.v, d)); }); } catch (_) { return false; } }

  /** the timers that ran out, each once: { id, text, at, late, timer: true } */
  const readTimers = () => { try { const z = obj(JSON.parse(rd(TIMER_KEY) || 'null')); return { z, l: arr(z.timers).filter((x) => isObj(x) && num(x.end)) }; } catch (_) { return { z: {}, l: [] }; } };
  function timersDue(now) {
    const { z, l } = readTimers(), up = l.filter((x) => x.left == null && x.end <= now); if (!up.length) return [];
    const keep = l.filter((x) => !up.includes(x)); if (!wr(TIMER_KEY, keep.length || arr(z.watch).length ? JSON.stringify({ ...z, timers: keep }) : null)) return [];
    ring(); return up.map((x) => ({ id: x.id, text: x.label ? `${x.label}: time is up${/^Focus\b/.test(x.label) && x.dur >= 60e3 ? `. Say "log ${durWords(x.dur)} of focus${x.label.length > 6 ? ' on ' + x.label.slice(7) : ''}"` : ''}` : `Time is up: ${durWords(x.dur)}`, at: x.end, late: now - x.end > 60e3, timer: true }));
  }
  /** the page may show and ring the timers (jarvis/timer-ring.js): told on every change, in a browser only */
  let bell = null; const seeRing = () => { if (bell || typeof window === 'undefined' || !readTimers().l.length) return; bell = import('./timer-ring.js?v=2').then((m) => m.mountRing({ timers: () => readTimers().l, timersUp: () => timersDue(nowMs()) })).catch(() => { bell = null; }); };
  function ring() { seeRing(); try { if (typeof dispatchEvent === 'function' && typeof CustomEvent === 'function') dispatchEvent(new CustomEvent('jarvis:timers')); } catch (_) { /* no window */ } }
  /** the reminders whose time came, each once; a repeating one gets its next time (same clock time across the clock change) */
  function due(at1) {
    const now = at1 == null ? nowMs() : +at1; let A; const rung = timersDue(now); try { A = JSON.parse(rd(ASST_KEY) || 'null'); } catch (_) { return rung; } if (!isObj(A) || !PM) return rung;
    const out = []; let ch = false;
    for (const r of arr(A.reminders)) {
      if (!isObj(r) || !r.at) continue;
      if (!r.fired && r.at <= now) { out.push({ id: r.id, text: r.text, at: r.at, late: now - r.at > 5 * 60e3 }); r.fired = now; ch = true; }
      if (r.fired && isObj(r.rep) && PM.hmOk(r.rep.hm)) { let d = PM.dayOf(new Date(r.at)), n = 0; do d = PM.nextDue(r.rep, d); while (d && wall(d, r.rep.hm) <= now && n++ < 4000); if (d) { r.at = wall(d, r.rep.hm); r.fired = 0; ch = true; } }
    }
    if (ch) { if (!wr(ASST_KEY, JSON.stringify(A))) return rung; try { if (o.assistant && o.assistant.reload) o.assistant.reload(); } catch (_) { /* its copy */ } }
    return out.concat(rung).sort((a, b) => a.at - b.at);
  }
  const ready = planner().then(() => true, () => false);
  try { undoList(); } catch (_) { /* pruned next time */ }
  seeRing();                                                         // a timer still running from before the page was closed
  return { id: 'act', defs: DEFS.map((d) => ({ ...d })), ready, pick, match, looksPrivate, run, ask, onIt, entries, hook: (f) => { gate = f; }, confirm: async (t) => hush(await confirm(t)), cancel: () => hush(cancel()), due, knowNow, planDay: (d) => run('plan_day', { day: d }), get pending() { const p = live(); return p ? { token: p.token, id: p.token, summary: p.summary, steps: p.steps.slice() } : null; }, timers: () => readTimers().l.map((x) => ({ ...x })), undoable: () => undoList().filter((x) => !x.undone).map((x) => ({ t: x.t, say: x.say })) };
}
export default createActPack;
