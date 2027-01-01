// Jarvis memory store (2026-11-10, JARVIS BRAIN): what the owner tells Jarvis to remember ("remember that I trade best before
// 10", "I prefer short answers"), kept on this phone only, searchable, exportable and importable. One ES module, no imports, no DOM.
//
//   import { createMemStore, MEM_KEY } from './memstore.js';
//   const mem = createMemStore({ storage?, now? });          now() -> ms (tests)
//   mem.remember(text, { kind? })  -> { ok, item, replaced? } | { ok: false, reason }     kind: 'fact' | 'pref' | 'note'
//   mem.search(query, n?)          -> [{ item, score }]     fuzzy: words, stems, small typos; best first
//   mem.list() / mem.get(id) / mem.count()
//   mem.forget(idOrQuery)          -> { ok, removed: [items] }
//   mem.clear()                    -> n removed
//   mem.exportJson()               -> string      the Settings-compatible file (below)
//   mem.importJson(text, { mode: 'merge' | 'replace' }) -> { ok, added, skipped, reason? }
//   mem.prefs()                    -> { name?, style? ... } the preferences, as key -> text (the nudges and the brain read them)
//
// Storage key (this phone only): `jarvis.memory.v1` = { v: 1, items: [{ id, t, u, kind, text, tags: [word] }] }. It starts with
// `jarvis.`, so Settings > Storage lists it under Jarvis and its Export / Import (settings/settingscore.js `olympus-data`) carries
// it with every other key; mem.exportJson() is the same envelope for this key alone ({ v: 1, kind: 'olympus-data', t, keys: {
// 'jarvis.memory.v1': '<the text above>' }, kept: [] }), so either file imports with either button. Passwords, API keys, tokens and
// card numbers are refused and never kept. iPhone Safari 16: plain ES2020.
//
// 12-26 (he remembers): an item may also carry   kind 'person' | 'decision' | 'promise'   who (a name)   dir ('in' = promised TO him)   due (YYYY-MM-DD)
// done (ms, a promise that was kept)   why (a decision's reason)   pin   prev: [{ t, text }] (what it said before, newest first, 5 at most).
//   12-30: via 'talk' (heard in passing) | 'yes' (he said yes to keeping it) | 'page', and said = his own sentence, so "how do you know that" has an answer
//   2027-01-01: hush = stays between us: no AI ever gets this line, whatever he opened (mem/about.js)
//   2027-01-01: on = the day it happened (YYYY-MM-DD), when that is not simply the day he told it
//   understand(text, now)           -> { kind, who?, dir?, due?, why? }   what one sentence of his is (used by remember, act.js, recall.js, the page)
//   mem.update(id, patch)           -> { ok, item, before }      mem.restore(items) -> n      mem.lastError = 'full' when the phone had no room
// Every read looks at the phone again (two pages, or act.js, may have written), a full phone is said, and nothing old is dropped in silence.

import { norm, tokens, fuzzyEq } from './router.js';
import { kept, settled, ready } from './memkeep.js?v=1';

export const MEM_KEY = 'jarvis.memory.v1';
export const MAX_ITEMS = 1500;
export const KINDS = ['fact', 'pref', 'note', 'person', 'decision', 'promise'];
export const MAX_TEXT = 400;
const SECRET_RX = /\b(password|passcode|pass code|pin code|pin is|api key|secret key|private key|seed phrase|recovery phrase|ssn|social security)\b|\b(gsk_|sk-|sk_live|AIza|AQ\.|github_pat_|ghp_|xox[bp]-)[A-Za-z0-9_-]{6,}|\b(?:\d[ -]?){13,19}\b/i;
export const hasSecret = (s) => SECRET_RX.test(String(s || ''));
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const STOP = new Set(['that', 'this', 'with', 'about', 'what', 'when', 'have', 'from', 'your', 'they', 'them', 'then', 'than', 'there', 'would', 'could', 'should', 'into', 'just', 'like', 'also', 'were', 'been', 'being', 'will', 'does', 'said', 'told', 'say', 'the', 'and', 'for', 'you', 'are', 'was', 'any', 'did', 'has', 'had', 'his', 'her', 'she', 'him', 'our', 'its', 'can', 'not', 'but', 'ever', 'anything', 'something', 'everything']);
const stem = (t) => { let x = t.replace(/([^aeiou])ies$/, '$1y'); if (x.length > 4) x = x.replace(/(ing|ed|es|s)$/, ''); return x.length > 3 ? x.replace(/e$/, '') : x; };
const SHORT = new Set('ai pc tv la dc uk eu id hr pr vr dj ps'.split(' '));
export const keywords = (s) => tokens(s).filter((t) => (t.length >= 3 || SHORT.has(t) || /\d/.test(t)) && !STOP.has(t));
// one thing, several words for it
const SAME = [['cost', 'price', 'pay', 'paid', 'charge', 'fee', 'dollar'], ['car', 'van', 'truck', 'vehicle'], ['mom', 'mother', 'mum'], ['dad', 'father'], ['phone', 'cell', 'mobile'], ['doctor', 'dentist', 'appointment'], ['job', 'work', 'shift'], ['client', 'customer'], ['website', 'site', 'webpage'],
  ['picture', 'photo', 'image'], ['meeting', 'meet', 'met'], ['buy', 'bought', 'purchase'], ['shop', 'store'], ['gym', 'workout', 'training', 'exercise'], ['food', 'eat', 'meal', 'dinner', 'lunch'], ['trip', 'travel', 'vacation', 'flight'], ['email', 'mail'], ['call', 'phone', 'ring'], ['home', 'house', 'apartment']];
const kin = (a, b) => SAME.some((g) => g.includes(a) && g.includes(b));
const clean = (s) => String(s == null ? '' : s).replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, MAX_TEXT);
const PREF_RX = /\b(i prefer|i like|i love|i hate|i don't like|i do not like|i always|i never|call me|my name is|from now on|please always|please never|i want (?:you )?to|keep (?:it|answers) |short answers|long answers|no emojis)\b/i;

/* ------------------------------------------------------------------------------------------------ what one sentence is */
const pad = (n) => String(n).padStart(2, '0');
export const dayOf = (ms) => { const d = new Date(ms); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };
export const dayPlus = (day, n) => { const [y, m, d] = day.split('-').map(Number); return dayOf(new Date(y, m - 1, d + n, 12).getTime()); };
export const okDay = (s) => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(String(s || '')); return !!m && dayOf(new Date(+m[1], m[2] - 1, +m[3], 12).getTime()) === s; };
const WD = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'], MO = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
const NUMW = { a: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, ten: 10 };
/** the day named in a sentence, on this phone's calendar -> { day, words } | null */
export function dueIn(text, now) {
  const t = String(text || ''), today = dayOf(now), wd = new Date(now).getDay(); let m;
  if ((m = /\b(?:(?:by|on|before|until) )?(?:the )?(?:end of )?(today|tonight|tomorrow)(?: (?:morning|afternoon|evening|night))?\b/i.exec(t))) return { day: /tomorrow/i.test(m[1]) ? dayPlus(today, 1) : today, words: m[0] };
  if ((m = /\b(?:(?:by|on|before|until|this) )?(?:this )?(next )?(sunday|monday|tuesday|wednesday|thursday|friday|saturday)\b/i.exec(t))) { let n = (WD.indexOf(m[2].toLowerCase()) - wd + 7) % 7 || 7; if (m[1] && n < 7 && WD.indexOf(m[2].toLowerCase()) > wd && wd !== 0) n += 7; return { day: dayPlus(today, n), words: m[0] }; }
  if ((m = /\b(?:with)?in (a|one|two|three|four|five|six|seven|ten|\d{1,3}) (day|week|month)s?\b/i.exec(t))) { const n = NUMW[m[1].toLowerCase()] || +m[1]; return { day: dayPlus(today, n * (/day/i.test(m[2]) ? 1 : /week/i.test(m[2]) ? 7 : 30)), words: m[0] }; }
  if ((m = /\b(?:by |before )?(?:the )?end of (?:the |this )?week\b/i.exec(t))) return { day: dayPlus(today, (5 - wd + 7) % 7), words: m[0] };
  if ((m = /\b(?:by |before |sometime )?next week\b/i.exec(t))) return { day: dayPlus(today, ((5 - wd + 7) % 7) + (wd === 6 ? 0 : 7)), words: m[0] };
  if ((m = /\b(?:(?:by|on|before|until) )?(?:the )?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?\b/i.exec(t))) { const mo = MO.indexOf(m[1].toLowerCase()), y = +today.slice(0, 4), f = (k) => `${k}-${pad(mo + 1)}-${pad(m[2])}`; let d = f(y); if (okDay(d) && d < today) d = f(y + 1); return okDay(d) ? { day: d, words: m[0] } : null; }
  if ((m = /\b(?:by|on|before|until) the (\d{1,2})(?:st|nd|rd|th)\b/i.exec(t))) { let [y, mo] = today.split('-').map(Number); for (let i = 0; i < 3; i++) { const d = `${y}-${pad(mo)}-${pad(m[1])}`; if (okDay(d) && d >= today) return { day: d, words: m[0] }; mo++; if (mo > 12) { mo = 1; y++; } } }
  return null;
}
// a capital letter that is not a person: his own systems, days, months, places of the app, the first word of a sentence
/** a promise's words without its day ("call mom tomorrow" is wrong the day after; the day itself is kept in `due`) */
export function noDay(x) { if (!x || !x.due || !x.t) return x ? x.text : ''; const d = dueIn(x.text, x.t); if (!d || d.day !== x.due) return x.text; const s = x.text.replace(d.words, ' ').replace(/\s+/g, ' ').replace(/\s+([,.!])/g, '$1').trim(); return s.split(' ').length > 2 ? s : x.text; }
const NOT_WHO = /^(?:i|we|you|it|he|she|they|the|a|an|my|our|your|his|her|this|that|these|those|there|to|and|but|if|when|what|who|why|how|is|no|not|never|always|yes|ok|okay|remember|today|tomorrow|tonight|yesterday|sunday|monday|tuesday|wednesday|thursday|friday|saturday|january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec|atlas|zlarior|lit|rapid|olympus|jarvis|claude|kalshi|nq|es|mnq|mffu|obsidian|planner|google|apple|iphone|instagram|tiktok|facebook|youtube|amazon|agency|christmas|easter|trading|everyone|everybody|someone|somebody|nobody|people|myself|life|money|god|bitcoin|gmail|website|ads?|usd|eod|fomc|cpi|nfp|pc|ai|english|spanish|new|new york)$/i;
const NAME = "([A-Z][\\w'\u00c0-\u024f-]{1,20}(?: (?!I\\b)[A-Z][\\w'\u00c0-\u024f-]{1,20}){0,2})";
export const isName = (s) => { const w = String(s || '').trim(); return !!w && !NOT_WHO.test(w) && !NOT_WHO.test(w.split(' ')[0]) && new RegExp('^' + NAME + '$').test(w); };
const REL = '(?:mom|mother|dad|father|sister|brother|wife|husband|girlfriend|boyfriend|partner|son|daughter|boss|manager|friend|roommate|landlord|lawyer|accountant|dentist|doctor|barber|client|coach|neighbor|cousin|uncle|aunt|grandma|grandpa|teacher)';
const OWES = "(?:owns?|runs?|manages?|works?|lives?|likes?|loves?|hates?|prefers?|wants?|needs?|drives?|speaks?|has|is|was|said|says|told|asked|called|moved|knows?|charges?|pays?|paid|offered|agreed|sells?|plays?|studies|married|started|quit|can|can't|won't|doesn't)";
const cut = (s) => String(s || '').replace(/^that (?=(?:i|we|my|[A-Z]))/i, '').replace(/^(?:and|so|ok|okay|well|jarvis|hey|note|fyi|remember|don'?t forget|keep in mind)(?: that)?[:, ]+/i, '').trim();
const nameIn = (s0) => { const s = String(s0 || '').replace(/\b(?:Mr|Mrs|Ms|Dr|Prof)\.? (?=[A-Z])/g, ''); const rx = new RegExp("(?:^|[\\s(\"])" + NAME, 'g'); let m; while ((m = rx.exec(s))) { if (isName(m[1])) return m[1].replace(/'s$/, ''); const w = m[1].split(' ').slice(1).join(' '); if (w && isName(w)) return w.replace(/'s$/, ''); } const r = new RegExp(`\\bmy (${REL})\\b`, 'i').exec(s); return r ? r[1].toLowerCase() : ''; };
/** what he told: a promise, a decision, a person, a preference, or a plain fact */
export function understand(text, now) {
  const t = cut(text), at = Number(now) || Date.now(); let m; const due = () => { const d = dueIn(t, at); return d ? { due: d.day } : {}; }, whoOf = (s) => { const w = nameIn(s); return w ? { who: w } : {}; };
  if ((m = new RegExp(`^(?:${NAME}|([Mm]y ${REL})|he|she|they) (?:has |have |just )?(?:promised|swore|owes?|said (?:he|she|they)(?:'ll| will| would| is going to| are going to)|told me (?:he|she|they)(?:'ll| will| would)|will (?:send|bring|pay|call|give|get back to))(?: |$)`).exec(cap1(t))) && !/^(?:it|that|this|the) /i.test(t) && (!m[1] || isName(m[1]))) return { kind: 'promise', dir: 'in', ...(m[1] ? { who: m[1] } : m[2] ? { who: m[2].slice(3).toLowerCase() } : {}), ...due() };
  const low = /^(?:i|we)(?:'ve| have)?(?: just| also| already)? (?:promised|owe|told) ([a-z][a-z'-]{2,20})\b/i.exec(t), who1 = low && !/^(?:to|that|the|my|our|his|her|him|them|you|it|a|an|this|these|those|some|about|for|money|everyone|everybody|someone|people|myself|and|all|two|three)$/i.test(low[1]) && !NOT_WHO.test(low[1]) && !new RegExp(`^${REL}$`, 'i').test(low[1]) ? low[1][0].toUpperCase() + low[1].slice(1) : '';      // typed without capitals
  const toWho = () => { const w = whoOf(t.replace(/^(?:i|we|promise)\b\W*/i, '')); return w.who ? w : who1 ? { who: who1 } : {}; };
  if (/^(?:i|we)(?:'ve| have)?(?: just| also| already)? (?:promised|gave (?:my|our) word|swore|committed to|owe)\b|^(?:i|we)(?: just| also)? told .{2,40}?\b(?:i'd|i'll|i would|i will|we'd|we'll|we would|we will)\b|^promise\s*[:,-]/i.test(t)) return { kind: 'promise', ...toWho(), ...due() };
  if (/^(?:i|we)(?:'ve| have)?(?: just| finally| also| already)? (?:decided|agreed (?:to|on)|chose|settled on|made (?:up my mind|a decision))\b|^(?:my |our |the |new )?decision(?: is| was)?\s*[:,-]?\s/i.test(t)) { const y = /\b(?:because|since|as|so that)\b\s+(.{4,200})$/i.exec(t); return { kind: 'decision', ...(y ? { why: y[1].trim() } : {}), ...whoOf(t.replace(/^(?:i|we|decision)\b\W*/i, '')) }; }
  if (PREF_RX.test(t)) return { kind: 'pref' };
  if ((m = /^(?:new )?(?:contact|person|client)\s*[:,-]\s*(.+)$/i.exec(t))) { const w = nameIn(m[1]); return w ? { kind: 'person', who: w } : { kind: 'fact' }; }
  if ((m = new RegExp(`^(?:[Ii] (?:just )?(?:met|know|talked to|spoke (?:to|with)|had a call with)|[Tt]alked to|[Mm]et(?: with)?) ${NAME}`).exec(t)) && isName(m[1])) return { kind: 'person', who: m[1] };
  if ((m = new RegExp(`^${NAME}(?:'s)? (?:[a-z]+ )?${OWES}\\b`).exec(t)) && isName(m[1].replace(/'s$/, ''))) return { kind: 'person', who: m[1].replace(/'s$/, '') };
  if ((m = new RegExp(`^${NAME}'s (?:birthday|number|email|phone|address|wife|husband|son|daughter|shop|store|business|website|name)\\b`).exec(t)) && isName(m[1])) return { kind: 'person', who: m[1] };
  if ((m = new RegExp(`^my (${REL})\\b`, 'i').exec(t))) return { kind: 'person', who: m[1].toLowerCase() };
  return { kind: 'fact' };
}
function cap1(s) { return s ? s[0].toUpperCase() + s.slice(1) : s; }
// "The van costs $14,300" and then "The van costs $15,000": one thing with one value, so the new line takes the old one's place (the old one stays under it)
const ONE = /\b(?:name|birthday|address|number|phone|email|price|cost|rent|salary|budget|goal|target|favou?rite|size|weight|height|deadline|bedtime|plan|password hint|wifi|gate|locker|age)\b/i;
function sameThing(a, b) {
  const f = (s) => /^((?:the |my |our |his |her )?[\w' &-]{2,40}?) (is|are|was|costs?|charges|weighs|pays) (.+)$/i.exec(s), x = f(a), y = f(b); if (!x || !y) return false;
  if (norm(x[1]) !== norm(y[1]) || x[2].toLowerCase().replace(/s$/, '') !== y[2].toLowerCase().replace(/s$/, '')) return false;
  return /cost|charge|weigh|pay/i.test(x[2]) || ONE.test(x[1]) || (/^\$?\d/.test(x[3]) && /^\$?\d/.test(y[3]));
}

export function createMemStore(opts) {
  const o = isObj(opts) ? opts : {};
  const nowMs = () => { const n = typeof o.now === 'function' ? o.now() : Date.now(); return n instanceof Date ? n.getTime() : Number(n) || Date.now(); };
  const store = () => { if (o.storage) return o.storage; try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } };
  let D = null, seen0 = null, lastError = '';
  const uid = () => 'm' + nowMs().toString(36) + Math.random().toString(36).slice(2, 6);
  function cleanItem(x) {
    if (!isObj(x)) return null;
    const text = clean(x.text);
    if (!text || hasSecret(text)) return null;
    const kind = KINDS.includes(x.kind) ? x.kind : 'fact';
    const t = Number.isFinite(x.t) ? x.t : nowMs();
    return { id: clean(x.id).slice(0, 24).replace(/[^\w-]/g, '') || uid(), t, u: Number.isFinite(x.u) ? x.u : t, kind, text, tags: keywords(text).slice(0, 8), ...more(x) };
  }
  // the extra fields, only when they are there (an old item stays byte for byte what it was)
  function more(x) {
    const m = {}, who = clean(x.who).slice(0, 60); if (who) m.who = who; if (x.dir === 'in') m.dir = 'in'; if (okDay(x.due)) m.due = x.due; if (okDay(x.on)) m.on = x.on; if (Number.isFinite(x.done) && x.done > 0) m.done = x.done; if (x.pin === true) m.pin = true; if (x.hush === true) m.hush = true;
    if (/^(?:talk|page|note|yes)$/.test(x.via)) m.via = x.via; const said = clean(x.said).slice(0, 200); if (said && !hasSecret(said)) m.said = said;      // 12-30: how it got here, and his own sentence
    const why = clean(x.why).slice(0, 200); if (why && !hasSecret(why)) m.why = why;
    const prev = (Array.isArray(x.prev) ? x.prev : []).filter((p) => isObj(p) && clean(p.text) && !hasSecret(p.text)).slice(0, 5).map((p) => ({ t: Number.isFinite(p.t) ? p.t : 0, text: clean(p.text) })); if (prev.length) m.prev = prev;
    return m;
  }
  // over the limit: kept promises first, then the oldest plain lines; pinned lines, people and open promises last
  const worth = (x) => (x.pin ? 9e15 : x.kind === 'promise' && x.done ? 0 : x.kind === 'person' || x.kind === 'decision' || x.kind === 'promise' ? 5e15 : 1e15) + (x.u || 0);
  const fit = (l) => { if (l.length <= MAX_ITEMS) return l; const out = new Set(l.slice().sort((a, b) => worth(a) - worth(b)).slice(0, l.length - MAX_ITEMS)); return l.filter((x) => !out.has(x)); };
  function normalise(raw) {
    const items = [], seen = new Set();
    for (const x of Array.isArray(raw && raw.items) ? raw.items : []) { const it = cleanItem(x); if (it && !seen.has(it.id)) { seen.add(it.id); items.push(it); } }
    return { v: 1, items: fit(items) };
  }
  function load() {
    let txt = null, raw = null;
    try { const st = store(); if (!st && D) return D; txt = st ? st.getItem(MEM_KEY) : null; } catch (_) { if (D) return D; }
    if (D && txt === seen0) return D;             // the same text as the last read or write; another page's write is taken in
    try { raw = JSON.parse(txt || 'null'); } catch (_) { raw = null; try { store().setItem('jarvis.memory.damaged', txt); } catch (_) { /* no room for it */ } }      // a text that cannot be read is put aside, never written over
    D = normalise(raw); seen0 = txt;
    return D;
  }
  function save() {
    lastError = ''; try { const st = store(), x = JSON.stringify(D); if (st) { try { st.setItem(MEM_KEY, x); } catch (e) { if (!room(st)) throw e; st.setItem(MEM_KEY, x); } seen0 = st.getItem(MEM_KEY); kept(x, st); } return true; } catch (_) { lastError = 'full'; D = null; return false; }
  }
  /** the phone is full: what he told goes before old talks, so the older half of those makes room. Nothing else is touched */
  function room(st) { try { const L = JSON.parse(st.getItem('jarvis.log.v1') || '[]'); if (!Array.isArray(L) || L.length < 4) return false; st.setItem('jarvis.log.v1', JSON.stringify(L.slice(0, Math.floor(L.length / 2)))); return true; } catch (_) { return false; } }
  const FULL = () => ({ ok: false, reason: 'full' });

  function score(it, qk, qtoks) {
    if (!qk.length) return 0;
    let s = 0;
    const words = tokens(it.text + (it.who ? ' ' + it.who : '') + (it.why ? ' ' + it.why : '')).map((x) => x.replace(/'s$/, ''));
    for (const w0 of qk) { const w = w0.replace(/'s$/, ''); if (words.some((x) => x === w)) s += 1; else if (words.some((x) => stem(x) === stem(w))) s += 0.9; else if (words.some((x) => fuzzyEq(w, x) || fuzzyEq(x, w))) s += 0.7; else if (words.some((x) => kin(stem(x), stem(w)) || kin(x, w))) s += 0.6; }
    const joined = norm(it.text);
    if (qtoks.length > 1 && joined.indexOf(qtoks.join(' ')) >= 0) s += 1;
    return s / qk.length;
  }
  function search(query, n) {
    const d = load(), qk = keywords(query), qt = tokens(query);
    return d.items.map((item) => ({ item, score: score(item, qk, qt) })).filter((r) => r.score >= 0.5).sort((a, b) => (b.score - a.score) || (b.item.u - a.item.u)).slice(0, n || 5);
  }
  function remember(text, opt) {
    const t = clean(text).replace(/^(that|to)\s+/i, '');
    if (!t) return { ok: false, reason: 'empty' };
    if (hasSecret(t)) return { ok: false, reason: 'secret' };
    const d = load(), u = understand(t, nowMs()), given = opt && KINDS.includes(opt.kind) ? opt.kind : '', kind = given || u.kind, extra = { ...(!given || given === u.kind ? u : {}), ...(isObj(opt) ? opt : {}), kind };
    const dup = d.items.find((x) => norm(x.text) === norm(t));
    if (dup) { dup.u = nowMs(); if (dup.kind === 'promise' && dup.done) delete dup.done; if (extra.due && okDay(extra.due)) dup.due = extra.due; return save() ? { ok: true, item: dup, replaced: true } : FULL(); }
    // the same subject said again replaces the older line ("I prefer short answers" then "I prefer long answers")
    const subj = /^(i prefer|call me|my name is)\b/i.exec(t);
    let old = null;
    if (subj) old = d.items.find((x) => x.kind === kind && norm(x.text).startsWith(norm(subj[1])) && norm(x.text) !== norm(t));
    if (!old && kind !== 'promise' && kind !== 'decision') old = d.items.find((x) => sameThing(x.text, t)) || null;
    const it = cleanItem({ ...(old || {}), ...extra, id: old ? old.id : uid(), t: old ? old.t : nowMs(), u: nowMs(), kind, text: t, prev: old ? [{ t: old.u, text: old.text }, ...(old.prev || [])] : [] });
    if (!it) return { ok: false, reason: 'secret' };
    if (old) d.items[d.items.indexOf(old)] = it; else { d.items.push(it); if (d.items.length > MAX_ITEMS) d.items = fit(d.items); }
    if (!save()) return FULL();
    return { ok: true, item: it, replaced: !!old, previous: old ? old.text : undefined };
  }
  /** a change by hand (the page, "I kept it"): text, kind, who, due, done, why, pin; null takes a field away. The old words stay in prev */
  function update(id, patch) {
    const d = load(), i = d.items.findIndex((x) => x.id === id), p = isObj(patch) ? patch : {}; if (i < 0) return { ok: false, reason: 'gone' };
    const was = d.items[i], text = 'text' in p ? clean(p.text) : was.text; if (!text) return { ok: false, reason: 'empty' }; if (hasSecret(text) || hasSecret(p.why)) return { ok: false, reason: 'secret' };
    const x = { ...was, ...p, id, t: was.t, u: nowMs(), text }; if (text !== was.text) x.prev = [{ t: was.u, text: was.text }, ...(was.prev || [])];
    const it = cleanItem(x); if (!it) return { ok: false, reason: 'secret' }; d.items[i] = it; return save() ? { ok: true, item: it, before: was } : FULL();
  }
  /** takes items back exactly as they were (undo) */
  function restore(items) { const d = load(); let n = 0; for (const x of Array.isArray(items) ? items : [items]) { const it = cleanItem(x); if (!it) continue; const i = d.items.findIndex((y) => y.id === it.id); if (i >= 0) d.items[i] = it; else d.items.push(it); n++; } d.items.sort((a, b) => a.t - b.t); return save() ? n : 0; }
  function forget(q) {
    const d = load();
    const byId = d.items.find((x) => x.id === q);
    let hit = byId ? [byId] : [];
    if (!hit.length) { const r = search(q, 3); hit = r.length && r[0].score >= 0.75 ? r.filter((x) => x.score >= r[0].score - 0.01).map((x) => x.item) : []; }
    if (!hit.length) return { ok: false, removed: [] };
    d.items = d.items.filter((x) => !hit.includes(x));
    if (!save()) return { ok: false, reason: 'full', removed: [] };
    return { ok: true, removed: hit };
  }
  function exportJson() {
    const d = load();
    const inner = JSON.stringify({ v: 1, items: d.items });
    return JSON.stringify({ v: 1, kind: 'olympus-data', t: Math.round(nowMs() / 1000), keys: { [MEM_KEY]: inner }, kept: [] }, null, 1);
  }
  function importJson(text, opt) {
    let j;
    try { j = JSON.parse(String(text || '')); } catch (_) { return { ok: false, added: 0, skipped: 0, reason: 'That is not a JSON file.' }; }
    let inner = null;
    if (isObj(j) && j.kind === 'olympus-data' && isObj(j.keys) && typeof j.keys[MEM_KEY] === 'string') { try { inner = JSON.parse(j.keys[MEM_KEY]); } catch (_) { inner = null; } }
    else if (isObj(j) && Array.isArray(j.items)) inner = j;
    else if (Array.isArray(j)) inner = { items: j.map((x) => (typeof x === 'string' ? { text: x } : x)) };
    if (!inner) return { ok: false, added: 0, skipped: 0, reason: 'No Jarvis memory in this file.' };
    const incoming = Array.isArray(inner.items) ? inner.items.slice(0, MAX_ITEMS * 2) : [];
    const d = load();
    let added = 0, skipped = 0;
    if (opt && opt.mode === 'replace') d.items = [];
    for (const x of incoming) {
      const it = cleanItem(isObj(x) ? { ...x, id: '' } : { text: x });
      if (!it) { skipped++; continue; }
      if (d.items.some((y) => norm(y.text) === norm(it.text))) { skipped++; continue; }
      d.items.push(it); added++;
    }
    d.items = fit(d.items);
    if (!save()) return { ok: false, added: 0, skipped: 0, reason: 'This phone has no room left. Nothing was added.' };
    return { ok: true, added, skipped };
  }
  function prefs() {
    const out = {};
    for (const it of load().items) if (it.kind === 'pref') {
      const m = /^(?:call me|my name is)\s+(.{1,30})$/i.exec(it.text); if (m) out.name = m[1];
      if (/\b(short|brief|quick) answers?\b|\bkeep (?:it|answers) short\b/i.test(it.text)) out.style = 'short';
      if (/\b(long|detailed|chatty) answers?\b/i.test(it.text)) out.style = 'chatty';
    }
    return out;
  }
  return {
    settled, ready, remember, search, forget, update, restore, get lastError() { return lastError; }, exportJson, importJson, prefs,
    list: () => load().items.slice().reverse(), get: (id) => load().items.find((x) => x.id === id) || null, count: () => load().items.length,
    clear: () => { const n = load().items.length; D = { v: 1, items: [] }; save(); return n; }, reload: () => { D = null; seen0 = null; return load().items.length; },
  };
}
export default createMemStore;
