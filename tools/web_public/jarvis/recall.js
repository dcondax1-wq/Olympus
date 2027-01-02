// JARVIS remembers (12-26): what he told JARVIS, asked back in his own words. People, promises, decisions, facts, "what did I say about X", the daily note.
// One ES module, no DOM, no network, no new storage of its own words: it reads what is already on this phone.
//   import { createRecall } from './recall.js?v=5';
//   const R = createRecall({ storage?, now?, save? });      save({ title, text }) -> Promise<{ ok, path, uri, error }>  (vault-link.js: the daily note into his Obsidian)
//   R.match(text) -> bool            is this one for the memory? Call it for EVERY message: another question lets a waiting "yes or no" go
//   await R.answer(text) -> { text, say, intent: 'm_*', private: true, from, links, pending? } | null        null = not here, the other parts answer
//   R.all() / R.find(q, n) / R.people() / R.person(name) / R.promises({ open, dir, who }) / R.decisions(q) / R.day(ymd) / R.note(ymd) -> text of the daily note
//   R.observe(text)            12-30: what he said in passing, kept without a word (learn.js); private things are only asked for when the whole message is about them
//   12-30: the day (notice-day.js: good morning, good night, tomorrow, the week, push, not now) answers through match/answer too, on a page (or globalThis.JARVIS_DAY, o.day)
//   R.dueLines(n) -> [{ text, due, late }]       promises for today or late (the briefings may read them aloud; on this phone only)
//   R.edit(key, patch) / R.drop(key) / R.back(copy)      the page (memory.html): one change, one delete, take it back
// Reads (this phone): memstore.js 'jarvis.memory.v1', the assistant's facts and notes 'jarvis.assistant.v1', the Planner's notes and finished tasks. Writes: memstore.js, and the
// assistant's own lists when he edits or deletes one of them on the page. PRIVATE: every reply says private: true; nothing here is ever handed to an AI, a log or a URL.
// A write says what it will keep and waits for his own "yes" (3 minutes); right after it, "undo" takes it back. Plain ES2020, no regex lookbehind.

import { createMemStore, MEM_KEY, understand, dayOf, dayPlus, okDay, dueIn, noDay, keywords, isName, hasSecret } from './memstore.js';
import { norm, tokens } from './router.js';
import { createDay } from './notice-day.js?v=4';
import * as LEARN from './learn.js?v=2'; const learn = LEARN.learn, keyOf = LEARN.keyOf, isTell = LEARN.isTell, askTail = LEARN.askTail || (() => null), homeOf = LEARN.homeOf, LEARN_WHY = LEARN.WHY || {};          // by name of the module: a saved old learn.js has no pieces and no WHY
import { createThread } from './thread-day.js?v=3';

const ASST = 'jarvis.assistant.v1', PLAN = 'ren.planner.v2', TASKS = 'ren.planner.tasks', WAIT = 180e3;
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), arr = (x) => (Array.isArray(x) ? x : []), str = (v, n) => String(v == null ? '' : v).slice(0, n || 400);
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], LONG = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
export const HIDE = /\bblitz\b/i;                                        // a paper test he does not want named
export const PAGE = 'renaissance/memory.html';
/** his words back to him: "I promised Dana" -> "you promised Dana" */
export function toYou(s) {
  return String(s || '').replace(/\bI am\b|\bI'm\b/gi, 'you are').replace(/\bI was\b/gi, 'you were').replace(/\bI've\b/gi, 'you have').replace(/\bI'd\b/gi, 'you would').replace(/\bI'll\b/gi, 'you will').replace(/\bI\b/g, 'you').replace(/(^|[\s(])i(?=[\s,.)]|$)/g, '$1you')
    .replace(/\bmyself\b/gi, 'yourself').replace(/\bmine\b/gi, 'yours').replace(/\bmy\b/gi, 'your').replace(/\bme\b/gi, 'you').replace(/^we\b/i, 'you').replace(/\bour\b/gi, 'your');
}
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s), dot = (s) => (/[.!?]$/.test(s) ? s : s + '.'), n1 = (n, w, p) => `${n} ${n === 1 ? w : p || w + 's'}`;
const and = (l) => (l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1]);

const LEAD = /^(?:(?:so|and|ok|okay|hey|please|jarvis|well|now|quick|can you|could you|will you|tell me|do you know|remind me|i (?:have|need|want) to tell you(?: that)?)[, ]+)+/i;
const plain = (t) => str(t, 600).replace(/[\u2019\u2018]/g, "'").trim(), end = (s) => str(s, 160).replace(/[?!.\s]+$/, '').replace(/^["']|["']$/g, '').replace(/\s+(?:please|again|before|to you|so far|yet)$/i, '').replace(/^(?:the|my|our|a|an) (?=\w)/i, '').trim();
const YES = /^\W*(?:yes|yep|yeah|yup|sure|ok|okay|do it|go ahead|keep it|save it|correct|right|yes please|please do)\W*$/i, NO = /^\W*(?:no|nope|nah|cancel|never ?mind|don'?t|forget it|no thanks|leave it)\W*$/i;
const WHEN = '(today|yesterday|this week|last week|this month|lately|recently|(?:on |last )?(?:sun|mon|tues|wednes|thurs|fri|satur)day)';
const RX = [
  ['move', /^(?:move|push|change|reschedule|set|make) (?:my |the |that )?promise(?: (?:to|with|for|about) (.+?))? (?:to|for|due|until) ((?:by |on |next |the )?[\w ]{3,20})$/i],
  ['drop', /^(?:forget|delete|erase|remove) (?:everything|all|all of it|anything)(?: (?:you|i) (?:know|have|said|told you))? about (.+)$/i],
  ['about', /^(?:do you (?:remember|recall))(?: what i (?:said|told you))?(?: about)? (?!me\b|to\b|when\b|how\b|where\b)(.+)$/i],
  ['about', /^(?:everything|anything|what|all) (?:do )?(?:i|you|we) know about (?!me\b|us\b)(.+)$/i],
  ['who', /^(?:me )?about (.+)$/i],
  ['who', /^what(?:'s|s| is) (?:the deal|the story|up|new|going on) with (.+)$/i],
  ['promises', /^(?:am i|are we) (?:late|behind) (?:on|with) (?:any |a |my )?promises?$|^(?:any|which|what) promises? (?:i|we|are|is|did i) ?(?:forgot|forgotten|forget|late|open|due|missed|miss|have|left)?$|^do i owe (?:anyone|anybody|someone|people)(?: anything| something)?$|^what did i forget(?: to do for (?:people|anyone))?$/i],
  ['owedme', /^(?:does|did) (?:anyone|anybody|someone) (?:owe|promise) me(?: (?:anything|something|money))?$/i],
  ['paid', /^(?:did|has) (.+?) (?:pay|paid|send|sent|give|given|bring|brought|keep|kept)(?: (?:me|his|her|their))?(?: (?:back|promise|word|yet))*$/i],
  ['promwho', /^who did (?:i|we) promise(?: the| a| my)? (.+?)(?: to)?$/i],
  ['decided', /^did (?:i|we) (?:ever )?decide(?: anything| something)?(?: (?:about|on|to|for) )(.+)$/i],
  ['decided', /^(?:what|which) decisions? (?:did|have) (?:i|we) (?:make|made|take|taken)(?: (?:about|on|for) (.+)| (?:this|last) (?:week|month)| today| lately| recently)?$/i],
  ['whyso', /^why (?:are|did|do|am|is|were) (?:we|i) (?!paused\b)(.+)$/i],
  ['about', /^(?:what|everything|anything|all)(?: things| stuff)?(?: did| have| that)? i(?: have| ever)? (?:say|said|tell you|told you|mention|mentioned|talk|talked|note|noted) (?:to you )?(?:about|on(?! (?:mon|tues|wednes|thurs|fri|satur|sun)day)|regarding) (.+)$/i],
  ['about', /^(?:did|have) i (?:ever |already )?(?:say|said|tell you|told you|mention|mentioned|talk|talked)(?: to you)?(?: anything| something)?(?: about)? (.+)$/i],
  ['about', /^(?:what do you|do you) (?:know|remember|have)(?: anything| something)?(?: about| on) (?!me\b|us\b)(.+)$/i],
  ['about', /^(?:what i (?:said|told you) about|what was it i said about|search your memory for|recall) (.+)$/i],
  ['when', /^when did i (?:say|tell you|mention|decide|promise|talk about)(?: about| on| to)? (.+)$/i],
  ['told', new RegExp(`^(?:what|everything)(?: did| have)? i (?:say|said|tell you|told you|mention|mentioned) (?:to you )?${WHEN}$`, 'i')],
  ['kept', /^(?:i |we )(?:just |already |finally |have |'ve )*(?:kept|did|finished|fulfilled|delivered on) (?:my|our|the|that) promise(?: (?:to|about|for|with) (.+))?$/i],
  ['kept', /^(?:mark |check off )?(?:my |the |that )?promise (?:to |about |for )?(.*?) ?(?:is |as )?(?:done|kept|finished)$/i],
  ['owedme', /^(?:who (?:promised|owes) me(?: (?:something|anything|what|money))?|what (?:did|has) (?:people|everyone|anyone) promised? me|what am i (?:waiting for|owed)|what do (?:people|others) owe me)$/i],
  ['whoprom', /^what (?:did|does|has) (.+?) (?:promised?|owes?) me$/i],
  ['promises', /^(?:what|which)(?: things)?(?: did| have|'ve)? (?:i|we) promised?$|^what do (?:i|we) owe (?:people|everyone|anyone|others)$|^(?:what are |what's |show(?: me)? |list |any |read(?: me)? )?(?:all )?(?:my|our|the)? ?(?:open |due |late |unkept )?promises?(?: (?:are |is )?(?:open|due|late|left))?(?: (?:do|did) i (?:have|make))?$|^did i (?:break|forget|miss) (?:a|any) promises?$|^who did i promise(?: something| anything)?$/i],
  ['promto', /^(?:what|which)(?: things)?(?: did| have|'ve| do)? (?:i|we) (?:promised?|owe)(?: to)? (.+)$|^did i promise (?:anything |something )?(?:to )?(.+?)(?: anything| something)?$|^what do i still owe (.+)$/i],
  ['why', /^why did (?:i|we) (?:decide|choose|pick|go with|agree)(?: to| on| that| about| against)? (.+)$/i],
  ['decided', /^(?:what|which)(?: things)?(?: did| have|'ve)? (?:i|we) (?:decided?|agreed?(?: on| to)?|chosen?|settled? on)(?: (?:about|on|for|with|regarding) (.+))?$/i],
  ['decided', /^(?:what are |what were |show(?: me)? |list |read(?: me)? )?(?:all )?(?:my|our) (?:past |old |last |recent )?decisions?(?: (?:about|on|for) (.+))?$/i],
  ['people', /^(?:who do (?:i|you) know|who(?:'s| is)? in (?:my|your) (?:memory|people|contacts)|(?:show(?: me)? |list )?(?:my people|the people i know|people i know|everyone i know)|who have i told you about)$/i],
  ['who', /^(?:who(?:'s| is| was)|tell me about|what about) (.+)$/i],
  ['whodoes', /^who (?:owns?|runs?|works?|lives?|has|likes?|manages?|sells?|drives?|plays?|said|told me|wants?|needs?|promised|owes|charges?) .+$/i],
  ['save', /^(?:save|write|keep|send|put|make|create) (?:(?:my|the|a|today'?s) )?(daily note|day note|note of the day)(?: for)?(?: today| yesterday)?(?: (?:to|in|into) (?:my )?(?:obsidian|vault|notes))?$/i],
  ['daily', /^(?:(?:show|read|open|give|pull up)(?: me)? |what(?:'s| is) (?:in )?)?(?:(?:my|the) )?(?:(today|yesterday)(?:'s)? )?(?:daily note|note of the day)(?: (?:for|from|of) )?(today|yesterday)?$/i],
  ['all', /^(?:what do you (?:remember|know)(?: about me)?|what(?:'s| is) in your memory|(?:show(?: me)?|open|list) (?:your|my|jarvis'?s?) memor(?:y|ies)|everything you (?:remember|know)(?: about me)?|what have i told you|how much do you remember|memory)$/i],
];
// a plain question one of his own lines may answer; never one about the accounts, the market, the agency or his bills: those have their own files
const ASK = /^(?:where|when|what|who|which|how (?:much|many|old|long|big|tall|far)|whose|whats|wheres|whens)\b/i;
const DASH = /\b(?:accounts?|atlas|zlarior|lit|rapids?|\d+k|evals?|balance|room|drawdown|pay ?outs?|trad(?:e|es|ing|er)|bots?|nq|es|mnq|markets?|kalshi|odds|mffu|levels?|news|cpi|fomc|fed|rates?|weather|taxe?s?|bills?|rent|shifts?|leads?|agency|clients?|revenue|income|profit|pnl|goals?|tasks?|plan|planner|calendar|schedule|score|pc|page|price of (?:gold|oil|bitcoin)|jarvis|olympus|you|your)\b/i;
const FILL = new Set('how much many where when what who which whose old long big tall far is are the does cost costs owner like likes'.split(' '));
/** what a message is for the memory -> { k, q? } | null (his words only, nothing read) */
export function recallMatch(t0) {
  const raw = plain(t0).replace(/[?!.\s]+$/, ''), t = raw.replace(LEAD, ''); if (!t || t.length > 400 || HIDE.test(t)) return null;
  if (/\b(?:my |the )?(?:obsidian|vault)\b/i.test(t) && !/daily note/i.test(t)) return null;
  for (const [k, rx] of RX) for (const x of [t, raw]) { const m = rx.exec(x); if (!m) continue; const q = end(m[1] || m[2] || m[3] || ''); if (/^(?:about|when|who|promto|why)$/.test(k) && !q) continue; return { k, q, ...(k === 'move' ? { to: end(m[2]), q: end(m[1] || '') } : {}) }; }
  const g = /^(?:i|we) (?:just |already |finally )?(?:sent|gave|called|paid|brought|delivered|finished|fixed|made|told|showed|texted|emailed) (.+)$/i.exec(t); if (g) return { k: 'didit', q: end(g[1]) };
  const g2 = /^(.+?) (?:just |already |finally )?(?:paid me|sent me|gave me|brought me|called me|kept (?:his|her|their) (?:promise|word))\b(.*)$/i.exec(t); if (g2) return { k: 'theydid', q: end(g2[1]), rest: end(g2[2] || '') };
  if (ASK.test(t) && !DASH.test(t) && !/\b(?:big|smart) money\b/i.test(t) && !/\bshould\b|^(?:what|when|where|who|how much|how many) (?:do|can|could|would|will|am) (?:i|we)\b/i.test(t)) return { k: 'fact', q: t };
  if (/^(?:my )?[\w' -]{2,30}$/i.test(t) && t.split(' ').length < 4) return { k: 'name', q: end(t) };
  if (/\?\s*$/.test(plain(t0)) || /^(?:what|when|where|who|why|how|is|are|do|does|did|can|could|should|would|will)\b/i.test(t)) return null;
  if (/^(?:remember|don'?t forget|keep in mind|note|journal|remind|add|draft|text|email|write|forget)\b/i.test(t)) return null;               // act.js keeps those, with its own yes
  if (askTail(t)) return null;          // "I owe him $50 how do I tell him": he asks
  const u = understand(t, 0); if (u.kind === 'promise' || u.kind === 'decision') return { k: 'tell', u: u.kind, text: cap(t) };
  if (u.kind === 'person' && /^(?:new )?(?:contact|person|client)\s*[:,-]|^i (?:just )?met\b|^met\b/i.test(t)) return { k: 'tell', u: 'person', text: cap(t.replace(/^(?:new )?(?:contact|person|client)\s*[:,-]\s*/i, '')) };
  return null;
}

export function createRecall(o0) {
  const o = isObj(o0) ? o0 : {}, nowMs = () => { const t = typeof o.now === 'function' ? +o.now() : Date.now(); return Number.isFinite(t) ? t : Date.now(); };
  const store = () => { if (o.storage) return o.storage; try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } };
  const mem = createMemStore({ storage: o.storage, now: nowMs }), rd = (k) => { try { return JSON.parse(store().getItem(k) || 'null'); } catch (_) { return null; } }, wr = (k, v) => { try { store().setItem(k, JSON.stringify(v)); return true; } catch (_) { return false; } };
  const today = () => dayOf(nowMs()), dw = (day) => { const T = today(), [y, m, d] = day.split('-').map(Number), x = new Date(y, m - 1, d, 12); return day === T ? 'today' : day === dayPlus(T, 1) ? 'tomorrow' : day === dayPlus(T, -1) ? 'yesterday' : `${WD[x.getDay()]} ${MO[m - 1]} ${d}${y !== +T.slice(0, 4) && Math.abs(x - nowMs()) > 200 * 864e5 ? ` ${y}` : ''}`; };
  const on = (ms) => dw(dayOf(ms));
  let wait = null, did = null, noday = null, lastItem = null;
  const on2 = o.day !== false && (!!o.day || typeof window !== 'undefined' || globalThis.JARVIS_DAY === true), DAY = on2 ? (isObj(o.day) ? o.day : createDay({ storage: o.storage, now: nowMs, get: o.get, world: o.world, prefs: () => mem.prefs() })) : null;

  const TH = DAY ? createThread({ storage: o.storage, now: nowMs, data: () => DAY.data(), town: () => homeOf(mem.list()) }) : null;

  /* ---------------------------------------------------------------------------------------------- everything he told, one list, newest first */
  function all() {
    const out = mem.list().map((x) => ({ key: 'mem:' + x.id, src: 'memory', ...x })), have = new Set(out.map((x) => norm(x.text))), A = rd(ASST);
    const take = (key, src, kind, text, t, who) => { const s = str(text, 600).trim(); if (!s || hasSecret(s) || have.has(norm(s))) return; have.add(norm(s)); const u = understand(s, t || 0); out.push({ key, src, id: key, kind: kind === 'fact' ? u.kind : kind, text: s, t: +t || 0, u: +t || 0, ...(u.who || who ? { who: u.who || who } : {}), ...(kind === 'fact' && u.dir ? { dir: u.dir } : {}), ...(kind === 'fact' && u.due && t ? { due: u.due } : {}), ...(kind === 'fact' && u.why ? { why: u.why } : {}) }); };
    if (isObj(A)) { for (const f of arr(A.facts)) if (isObj(f)) take('fact:' + f.id, 'assistant', 'fact', str(f.text).replace(/^(?:remember|note to self)(?: that)?[:, ]+/i, ''), f.t); for (const n of arr(A.notes)) if (isObj(n)) take('anote:' + n.id, 'assistant', 'note', n.text, n.t); }
    const P = rd(PLAN); if (isObj(P)) for (const n of arr(P.notes)) if (isObj(n)) str(n.text, 6000).split('\n').forEach((l, i) => { const s = l.replace(/^\d{1,2}:\d\d(?: ?[AP]M)?: /i, '').trim(); if (s.length > 3) take(`pnote:${n.id}:${i}`, 'planner', 'note', s, okDay(n.day) ? new Date(n.day + 'T12:00:00').getTime() : n.at); });
    return out.filter((x) => !HIDE.test(x.text)).sort((a, b) => (b.u || b.t) - (a.u || a.t));
  }
  // the same scoring as the store, over the whole list
  function find(q, n) {
    const l = all(); if (!l.length) return []; const S = createMemStore({ storage: { getItem: () => JSON.stringify({ v: 1, items: l.slice(0, 1500).map((x, i) => ({ id: 'x' + i, t: x.t, u: x.u, kind: x.kind, text: x.text, who: x.who, why: x.why })) }), setItem() {} }, now: nowMs });
    return S.search(q, n || 5).map((h) => ({ score: h.score, item: l[+h.item.id.slice(1)] })).filter((h) => h.item);
  }
  function people() {
    const M = new Map(), l = all(); for (const x of l) if (x.who) { const k = x.who.toLowerCase(), first = k.split(' ')[0], y = M.get(k) || [...M.values()].find((p) => p.first === first && (p.name.toLowerCase() === first || k === first)); if (y) { if (x.who.length > y.name.length) y.name = x.who; y.items.push(x); y.last = Math.max(y.last, x.u || x.t); M.set(k, y); } else M.set(k, { name: x.who, first, items: [x], last: x.u || x.t }); }
    const out = [...new Set(M.values())]; for (const p of out) { const rx = new RegExp(`\\b${p.first.replace(/[^\w\u00c0-\u024f'-]/g, '')}\\b`, 'i'); for (const x of l) if (!p.items.includes(x) && rx.test(x.text)) p.items.push(x); p.open = p.items.filter((x) => x.kind === 'promise' && !x.done).length; p.items.sort((a, b) => (b.u || b.t) - (a.u || a.t)); }
    return out.sort((a, b) => b.open - a.open || b.last - a.last);
  }
  const person = (name) => { const k = norm(name).replace(/^my /, ''), f = k.split(' ')[0]; if (!k) return null; const l = people(); return l.find((p) => p.name.toLowerCase() === k) || l.find((p) => p.first === f && (k === f || p.name.toLowerCase() === f)) || null; };
  const byDue = (a, b) => (a.due || '9999').localeCompare(b.due || '9999') || b.t - a.t;
  const promises = (x) => { const f = isObj(x) ? x : {}; return all().filter((p) => p.kind === 'promise' && (f.open === false || !p.done) && (!f.dir || (f.dir === 'in') === (p.dir === 'in'))).filter((p) => { if (!f.who) return true; const w = person(f.who); return w ? w.items.includes(p) || w.items.some((y) => y.key === p.key) : false; }).sort(byDue); };
  const decisions = (q) => (q ? find(q, 12).map((h) => h.item) : all()).filter((x) => x.kind === 'decision');
  const day = (d) => all().filter((x) => dayOf(x.t) === d || dayOf(x.u) === d);
  const dueLines = (n) => { const T = today(); return promises({ dir: 'out' }).filter((p) => p.due && p.due <= T).slice(0, n || 3).map((p) => ({ text: p.text, due: p.due, late: p.due < T, who: p.who || '' })); };
  const when = (p) => (p.done ? `kept ${on(p.done)}` : p.due ? (p.due < today() ? `late, it was for ${dw(p.due)}` : `due ${dw(p.due)}`) : '');

  /* ---------------------------------------------------------------------------------------------- the daily note: the day in his own words, plain Markdown */
  function note(d0) {
    const d = okDay(d0) ? d0 : today(), l = day(d), T = arr(rd(TASKS)).filter((x) => isObj(x) && x.done && x.doneAt && dayOf(+x.doneAt) === d).map((x) => str(x.text, 200)), out = [];
    const put = (h, rows) => { if (rows.length) out.push(`${h}\n${rows.map((r) => '- ' + r).join('\n')}`); };
    const keep = all().filter((p) => p.kind === 'promise' && p.done && dayOf(p.done) === d), open = d === today() ? promises({ dir: 'out' }).filter((p) => p.due && p.due <= dayPlus(d, 1)) : [];
    put('Decided', l.filter((x) => x.kind === 'decision').map((x) => x.text)); put('Promised', l.filter((x) => x.kind === 'promise' && !x.done).map((x) => noDay(x) + (x.due ? ` (due ${dw(x.due)})` : ''))); put('Kept', keep.map((x) => x.text)); put('Done', T.slice(0, 20));
    put('People', l.filter((x) => x.kind === 'person').map((x) => x.text)); put('Said', l.filter((x) => /^(?:fact|pref|note)$/.test(x.kind)).map((x) => x.text).slice(0, 20)); put('Still open', open.filter((p) => !l.includes(p) && !l.some((x) => x.key === p.key)).map((x) => `${noDay(x)} (${when(x)})`));
    return out.join('\n\n');
  }

  /* ---------------------------------------------------------------------------------------------- what he hears */
  const reply = (intent, text, x) => ({ intent, text, private: true, from: 'What you told me, on this phone', links: [{ href: LINK(), label: 'My memory' }], ...(x || {}) });
  const LINK = () => { try { return new URL('../renaissance/memory.html', import.meta.url).href; } catch (_) { return PAGE; } };
  const line = (x) => { if (x.src === 'memory' && x.id) lastItem = { at: nowMs(), id: x.id }; const w = x.kind === 'promise' ? when(x) : x.t ? `${/\bdue\b|\bon (?:the|mon|tue|wed|thu|fri|sat|sun)/i.test(x.text) ? 'you told me ' : ''}${on(x.t)}` : ''; return `${cap(toYou(noDay(x))).replace(/[.]$/, '')}${w ? ` (${w})` : ''}`; };
  const list = (l, n) => l.slice(0, n || 5).map((x) => '• ' + line(x)).join('\n') + (l.length > (n || 5) ? `\nand ${l.length - (n || 5)} more on the page.` : '');
  const told = (l, head, n) => (l.length === 1 ? reply('m_said', dot(line(l[0]))) : reply('m_said', `${head}\n${list(l, n)}`, { say: `${head} ${l.slice(0, 3).map((x) => dot(cap(toYou(x.text)))).join(' ')}` }));
  function about(q, soft) {
    const p = person(q); if (p) return who(p); const h = find(q, 12); if (!h.length) return soft ? null : reply('m_none', `You have not told me anything about ${q} yet. Say "remember that" and I keep it.`, { miss: true });
    const top = h[0].score, l = h.filter((x) => x.score >= top * 0.75).map((x) => x.item), old = l.length === 1 && l[0].prev && l[0].prev[0]; const r = told(l, `${n1(l.length, 'thing')} about ${q}:`);
    if (old) r.text += `\nBefore that: ${cap(toYou(old.text)).replace(/[.]$/, '')} (${on(old.t)}).`; return r;
  }
  function who(p) {
    const l = p.items, open = l.filter((x) => x.kind === 'promise' && !x.done).sort(byDue), rest = l.filter((x) => !open.includes(x)), head = cap(p.name);
    const a = rest.slice(0, 4).map((x) => '• ' + line(x)), b = open.slice(0, 4).map((x) => '• ' + line(x)); if (rest.length > 4) a.push(`and ${rest.length - 4} more on the page.`);
    if (l.length === 1) return reply('m_who', dot(line(l[0])), { who: p.name });
    return reply('m_who', [`${head}, ${n1(l.length, 'thing')} I know:`, ...a, ...(b.length ? ['Still open:', ...b] : [])].join('\n'), { who: p.name, say: `${rest.slice(0, 2).map((x) => dot(cap(toYou(x.text)))).join(' ')}${open.length ? ` ${n1(open.length, 'promise')} still open: ${dot(toYou(open[0].text))}` : ''}`.trim() });
  }
  function range(w) {
    const T = today(), x = String(w).toLowerCase(), wd = LONG.findIndex((d) => x.includes(d)); if (x === 'today') return [T, T, 'today']; if (x === 'yesterday') return [dayPlus(T, -1), dayPlus(T, -1), 'yesterday'];
    const [y, m, d] = T.split('-').map(Number), now = new Date(y, m - 1, d, 12).getDay(), mon = dayPlus(T, -((now + 6) % 7)); if (wd >= 0) { const k = dayPlus(T, -(((now - wd + 7) % 7) || 7)); return [k, k, `on ${dw(k)}`]; }
    if (x === 'this week') return [mon, T, x]; if (x === 'last week') return [dayPlus(mon, -7), dayPlus(mon, -1), x]; if (x === 'this month') return [T.slice(0, 8) + '01', T, x]; return [dayPlus(T, -7), T, 'in the last 7 days'];
  }
  function offer(kind, say, go, x) { wait = { at: nowMs(), go, kind }; did = null; return reply('m_confirm', `${say}\nYes or no?`, { pending: true, links: [], say: `${say} Yes or no?`, ...(x || {}) }); }
  function tell(m) {
    const text = m.text.replace(/^(?:promise|decision)\s*[:,-]\s*/i, (s) => (/^p/i.test(s) ? 'I promised ' : '')).trim(), u0 = understand(text, nowMs()), u = u0.kind === m.u || m.u !== 'promise' ? u0 : understand('I promised ' + text, nowMs()); u.kind = m.u;
    if (hasSecret(text)) return reply('m_secret', 'I will not keep passwords, keys or card numbers. Nothing saved.', { links: [] }); if (text.length < 6) return null;
    const what = u.kind === 'promise' ? (u.dir === 'in' ? 'Promised to you' : 'Your promise') : u.kind === 'decision' ? 'Your decision' : 'About ' + (u.who || 'someone');
    return offer('keep', `Keep this? ${what}: "${cap(text)}"${u.due ? `, due ${dw(u.due)}` : ''}.`, () => {
      const before = mem.list(), r = mem.remember(cap(text), u); if (!r.ok) return reply('m_none', r.reason === 'full' ? 'This phone has no room left, so it was not saved.' : 'That was not saved.', { links: [] });
      const was = before.find((x) => x.id === r.item.id); did = { at: nowMs(), back: () => (was ? mem.restore([was]) : mem.forget(r.item.id)), say: `Taken back: "${r.item.text}".` };
      if (u.kind === 'promise' && !u.due) noday = { at: nowMs(), id: r.item.id };
      return reply('m_kept', `Kept.${u.kind === 'promise' && u.dir !== 'in' ? (u.due ? ` It shows in your promises, due ${dw(u.due)}.` : ' By when? Say a day, or leave it open.') : ''}\nSay "undo" now to take it back.`, { say: noday ? 'Kept. By when?' : 'Kept.' });
    });
  }
  const aboutAll = (q) => { const p = person(q), l = p ? p.items : find(q, 40).filter((h) => h.score >= 0.9).map((h) => h.item); return l.filter((x) => x.src !== 'planner'); };
  function dropAll(q) {
    const l = aboutAll(q); return offer('drop', `Forget ${l.length === 1 ? 'this' : `these ${l.length}`} about ${q}?\n${list(l, 5)}`, () => { const b = l.map((x) => drop(x.key)).filter((r) => r.ok).map((r) => r.before); if (!b.length) return reply('m_none', 'That could not be deleted.', { links: [] }); did = { at: nowMs(), back: () => b.forEach((x) => back(x)), say: `Back again: ${n1(b.length, 'thing')} about ${q}.` }; return reply('m_kept', `Forgotten: ${n1(b.length, 'thing')} about ${q}. Anything in your Obsidian or Planner stays there.\nSay "undo" now to take it back.`, { say: 'Forgotten.' }); }, { say: `Forget ${n1(l.length, 'thing')} about ${q}? Yes or no?` });
  }
  function move(m) {
    const d = dueIn(' by ' + m.to.replace(/^(?:by|on) /i, ''), nowMs()), hit = m.q ? find(m.q, 12).map((h) => h.item.key) : [], p = m.q ? person(m.q) : null, l = promises({ dir: 'out' }).filter((x) => !m.q || hit.includes(x.key) || (p && p.items.some((y) => y.key === x.key)));
    if (l.length !== 1) return l.length ? reply('m_which', `Which promise?\n${list(l, 5)}\nSay "move my promise about" and a word from it.`) : reply('m_none', `I have no open promise about ${m.q}.`);
    const x = l[0]; return offer('move', `Move "${noDay(x)}" to ${dw(d.day)}?`, () => { const r = edit(x.key, { due: d.day, text: noDay(x) }); if (!r.ok) return reply('m_none', 'That could not be saved.', { links: [] }); did = { at: nowMs(), back: () => back(r.before), say: 'Back on its old day.' }; return reply('m_kept', `Moved. Due ${dw(d.day)}.`); });
  }
  const markKept = (x) => offer('done', `Mark it kept: "${x.text}"?`, () => { const r = edit(x.key, { done: nowMs() }); if (!r.ok) return reply('m_none', 'That could not be saved.', { links: [] }); did = { at: nowMs(), back: () => back(r.before), say: `Open again: "${x.text}".` }; const n = promises({ dir: 'out' }).length; return reply('m_kept', `Kept. ${n ? `${n1(n, 'promise')} of yours still open.` : 'Nothing of yours is open.'}`); });
  function kept(q) {
    const open = promises({ dir: 'out' }); if (!open.length) return q ? null : reply('m_none', 'You have no open promises.'); let l = open;
    if (q) { const p = person(q), h = find(q, 12).map((x) => x.item.key); l = open.filter((x) => (p && p.items.some((y) => y.key === x.key)) || h.includes(x.key)); if (!l.length) return reply('m_none', `I have no open promise about ${q}.`); }
    if (l.length > 1) return reply('m_which', `Which one did you keep?\n${list(l, 5)}\nSay "I kept my promise about" and a word from it, or tick it on the page.`);
    return markKept(l[0]);
  }
  async function daily(d, saveIt) {
    const text = note(d), w = d === today() ? 'today' : dw(d); if (!text) return reply('m_none', `Nothing for ${w} yet. Tell me what you decided, promised or got done, and it writes itself.`);
    if (!saveIt) return reply('m_daily', `Your daily note, ${w}:\n${text}`, { copy: `# ${d}\n\n${text}`, say: `${cap(w)}: ${text.split('\n').filter((x) => /^- /.test(x)).slice(0, 4).map((x) => dot(x.slice(2))).join(' ')}` });
    return offer('daily', `Save the daily note of ${w} (${n1((text.match(/^- /gm) || []).length, 'line')}) ${typeof o.save === 'function' ? 'to your Obsidian' : 'as a copy'}?`, async () => {
      const md = text.replace(/^(?!- )(\S.*)$/gm, '### $1'), r = typeof o.save === 'function' ? await Promise.resolve(o.save({ title: 'Daily note', text: md })).catch(() => null) : null;
      if (r && r.ok) return reply('m_saved', `Saved in your Obsidian: ${r.path}`, { say: 'Saved in your Obsidian.' });
      return reply('m_daily', `Not in Obsidian yet: ${str((r && r.error) || 'it is not connected here', 160).replace(/[.]?$/, '.')}${r && r.uri ? '\nTap Save in Obsidian and your app adds it.' : ''}`, { copy: `# ${d}\n\n${md}`, ...(r && r.uri ? { apps: [{ href: r.uri, label: 'Save in Obsidian' }] } : {}) });
    });
  }
  function overview() {
    const l = all(); if (!l.length) return reply('m_all', 'Nothing yet. Say "I promised Dana the menu by Friday", "we decided to raise the price" or "remember that ...", and I keep it on this phone.');
    const P = people(), pr = promises({ dir: 'out' }), late = pr.filter((p) => p.due && p.due < today()).length, bits = [P.length ? n1(P.length, 'person', 'people') : '', pr.length ? `${n1(pr.length, 'open promise')}${late ? ` (${late} late)` : ''}` : '', decisions().length ? n1(decisions().length, 'decision') : ''].filter(Boolean);
    return reply('m_all', `I remember ${n1(l.length, 'thing')}${bits.length ? `: ${and(bits)}` : ''}.\nThe newest:\n${list(l, 4).replace(/\nand \d+ more on the page\.$/, '')}`, { say: `I remember ${n1(l.length, 'thing')}${bits.length ? `: ${and(bits)}` : ''}.` });
  }

  const waiting = () => !!wait && nowMs() - wait.at < WAIT;
  /* ---------------------------------------------------------------------------------------------- 12-30: heard in passing, and what he says about the last thing said */
  const offerDay = (say, go, x) => { const r = offer('day', say, async () => { const y = await go(); if (y && y.back) { did = { at: nowMs(), back: y.back, say: y.backSay || 'Taken back.' }; delete y.back; delete y.backSay; } return y; }, x); wait.no = 'Fine, they stay where they are. Good night.'; return r; };
  /** one learned line into the memory -> { item, old?, known? } | null */
  function put(x, said, via) {
    const l = mem.list(), same = l.find((y) => norm(y.text) === norm(x.text)), old = same || l.find((y) => (y.kind === x.kind || y.via) && keyOf(y.text) === x.key), extra = { via, said: said.slice(0, 200), ...(x.who ? { who: x.who } : {}), ...(x.due ? { due: x.due } : {}) };
    if (same) { const just = nowMs() - (+same.u || +same.t || 0) < 9e4, was = just && Array.isArray(same.prev) && same.prev[0]; return { item: same, known: !just, ...(was && was.text ? { old: was.text, oldT: was.t, before: { ...same, text: was.text, prev: same.prev.slice(1) } } : {}) }; } /* kept in passing a moment ago, by another ear: for him it is still the first time */ if (old) { const r = mem.update(old.id, { text: x.text, ...extra, due: x.due || null }); return r.ok ? { item: r.item, old: old.text, oldT: old.u || old.t, before: old } : null; }
    const r = mem.remember(x.text, { kind: x.kind, ...extra }); return r.ok ? { item: r.item, ...(r.replaced ? { old: r.previous } : {}) } : null;
  }
  // the whole message only tells something worth keeping: he gets one short word back. A promise or a decision keeps its own yes (tell)
  const told2 = (t) => { if (!isTell(t)) return null; const m = recallMatch(t); if (m && /^(?:tell|move|drop|kept|save|didit|theydid)$/.test(m.k)) return null; const l = learn(t, nowMs()); return l.length ? l : null; };
  function heard(t) {
    const l = told2(t); if (still() && !l.every((x) => /^(?:style|name)$/.test(x.key))) return reply('m_off', 'Heard, and not kept: you asked me to stop remembering.\nSay "start remembering" when you want me to keep things again.', { say: 'Heard, and not kept.', links: [] }); const hush = l.find((x) => x.ask); if (hush) { const r = offer('keep', `That is about ${LEARN_WHY[hush.ask] || 'something private'}. Shall I keep it, on this phone only? "${hush.text}"`, () => { const p = put(hush, t, 'yes'); if (!p) return reply('m_none', 'That was not saved.', { links: [] }); did = { at: nowMs(), back: () => (p.before ? mem.restore([p.before]) : mem.forget(p.item.id)), say: 'Forgotten again.' }; return reply('m_kept', 'Kept, on this phone only.\nSay "undo" now to take it back.', { say: 'Kept, on this phone only.' }); }, { say: `That is private. Shall I keep it, on this phone only? Yes or no?` }); wait.no = 'Good. It is not kept anywhere.'; return r; }
    const done = l.map((x) => ({ x, p: put(x, t, 'talk') })).filter((y) => y.p); if (!done.length) return reply('m_none', 'This phone has no room left, so it was not saved.', { links: [] }); const news = done.filter((y) => !y.p.known); lastItem = { at: nowMs(), id: done[0].p.item.id };
    if (!news.length) return reply('m_learned', 'I know. You told me before.', { links: [] });
    did = { at: nowMs(), back: () => news.forEach((y) => (y.p.before ? mem.restore([y.p.before]) : mem.forget(y.p.item.id))), say: 'Taken back.' }; const c = news.find((y) => y.p.old), f = news[0].x, one = c ? `Noted: ${dot(toYou(c.x.text))} ${cap(on(c.p.oldT || 0))} you told me "${c.p.old}". The new one counts now.` : f.key === 'style' ? (/short/.test(f.text) ? 'Short from now on.' : 'More detail from now on.') : f.key === 'name' ? `${dot(cap(f.text.replace(/^Call me /, '')))} Noted.` : `Noted: ${and(news.map((y) => toYou(y.x.text).replace(/[.]$/, '')))}.${USE[f.key.split(':')[0]] || USE[f.key] ? ' ' + (USE[f.key] || USE[f.key.split(':')[0]]) : ''}`;
    return reply('m_learned', one, { say: one.replace(/"/g, '') });
  }
  const USE = { payday: 'I hold your bills against it from now on.', date: 'I tell you a few days before.', 'work.hours': 'I keep your day clear of it.', goal: 'I will hold you to it, one small step at a time.' };
  /** something he said on the way to something else: kept when it is plain, never when it is private */
  /** "stop remembering" and "off the record" (knows.js writes the mark) hold for this ear too */
  const still = () => { try { const v = store().getItem('jarvis.learn.off'); return v === '1' || +v > nowMs(); } catch (_) { return false; } };
  function observe(t0) { if (!DAY || still()) return []; const t = plain(t0); if (!t || HIDE.test(t) || dayFor(t) || mem.list().some((x) => x.said && norm(x.said) === norm(t0) && nowMs() - x.u < 300e3) || (waiting() && (YES.test(t) || NO.test(t)))) return []; return learn(t, nowMs()).filter((x) => !x.ask).map((x) => put(x, t, 'talk')).filter((p) => p && !p.known).map((p) => p.item); }
  // "how do you know that", "that's wrong, it is Marko", "forget that": about the one line he was just told
  const HOWKNOW = /^(?:how (?:do|did|would) you know(?: (?:that|this|it))?|where (?:did|do) you (?:get|have|know) (?:that|this|it)(?: from)?|who told you(?: that| this)?|when did i (?:say|tell you) (?:that|this))$/i, WRONG = /^(?:no,? |nope,? |wrong,? )?(?:that'?s|that is|it'?s|this is)? ?(?:wrong|not right|not true|incorrect|old|outdated)?[,.;: ]*(?:it'?s|it is|it should be|make it|change it to|the right (?:one|name|answer) is) (?!not\b|fine|ok|good|wrong|true|right\b)(.{2,80})$/i, FORGET = /^(?:please )?(?:forget|delete|erase|drop) (?:that|this|it)(?: again)?$/i;
  function aboutLast(t0) {
    const t = plain(t0).replace(/[?!.\s]+$/, ''), L = lastItem && nowMs() - lastItem.at < 5 * 60e3 ? mem.get(lastItem.id) : null; if (!L) return null;
    if (HOWKNOW.test(t)) return () => reply('m_how', `You told me ${on(L.t)}${L.via === 'talk' ? ', in passing' : ''}${L.said && norm(L.said) !== norm(L.text) ? `: "${L.said}"` : `: "${L.text}"`}.${L.prev && L.prev[0] ? ` Before that it was "${L.prev[0].text}".` : ''}`);
    if (FORGET.test(t)) return () => { const r = mem.forget(L.id); lastItem = null; if (!r.ok) return reply('m_none', 'That could not be deleted.', { links: [] }); did = { at: nowMs(), back: () => mem.restore(r.removed), say: `Back again: "${L.text}".` }; return reply('m_kept', `Forgotten: "${L.text}".\nSay "undo" now to take it back.`, { say: 'Forgotten.' }); };
    const m = WRONG.exec(t); if (!m || !/\b(?:wrong|not right|not true|incorrect|old|outdated|should be|change it|make it|right (?:one|name|answer))\b|^no\b|^nope\b/i.test(t)) return null; const v = end(m[1]), text = L.who && L.text.includes(L.who) && v.split(' ').length <= 3 ? L.text.split(L.who).join(cap(v)) : L.text.replace(/^(.*?\b(?:is|are|was|costs?|lives? in|works? (?:at|for)|paid(?: on| every)?|on|at)\b) (?!.*\b(?:is|are|was|costs?)\b).+$/i, `$1 ${v}`);
    if (norm(text) === norm(L.text)) return null; return () => { const r = mem.update(L.id, { text, ...(L.who && L.text.includes(L.who) && v.split(' ').length <= 3 ? { who: cap(v) } : {}), said: plain(t0).slice(0, 200) }); if (!r.ok) return reply('m_none', 'That could not be saved.', { links: [] }); did = { at: nowMs(), back: () => mem.restore([r.before]), say: 'Back to how it was.' }; return reply('m_kept', `Corrected: ${dot(cap(toYou(text)))}\nSay "undo" now to take it back.`, { say: `Corrected. ${dot(cap(toYou(text)))}` }); };
  }
  // right after "Kept. By when?": "Friday", "by the 5th", "tomorrow"
  const dayFor = (t) => { if (!noday || nowMs() - noday.at > WAIT) return null; const s = t.replace(/[?!.,]+$/, '').replace(/^(?:by|on|maybe|say|um|make it|let'?s say|before) /i, ''), d = dueIn(/^the \d/.test(s) ? 'by ' + s : s, nowMs()); return d && s.replace(/^the /, '').length <= d.words.replace(/^by the /, '').length + 1 ? d : null; };
  function match(t0) {
    const t = plain(t0); if (TH) TH.hear(t); if (waiting() && (YES.test(t) || NO.test(t))) return true;
    if (did && nowMs() - did.at < WAIT && /^\W*(?:undo|undo that|take (?:it|that) back)\W*$/i.test(t)) return true; if (dayFor(t)) return true; wait = null; did = null; noday = null; if (DAY && (aboutLast(t) || TH.match(t) || DAY.match(t) || told2(t))) return true; const m = recallMatch(t);
    if (!m) return false; if (m.k === 'who') return !other(m.q) && (!!person(m.q) || /^who\b/i.test(t.replace(LEAD, '')) && !DASH.test(m.q) && !!(factOf(t) || {}).who); if (m.k === 'about' && DASH.test(m.q) && !/\bi (?:ever )?(?:said|say|told|tell|mention)/i.test(t)) return find(m.q, 1).length > 0; if (m.k === 'whodoes') return !!whoDoes(t); if (m.k === 'promto') return !!person(m.q) || /^did i promise/i.test(t.replace(LEAD, ''));
    if (m.k === 'decided' || m.k === 'why') return decisions(m.q).length > 0; if (m.k === 'move') return !!dueIn(' by ' + m.to.replace(/^(?:by|on) /i, ''), nowMs()) && promises({ dir: 'out' }).length > 0; if (m.k === 'drop') return aboutAll(m.q).length > 0; if (/^(?:whoprom|name)$/.test(m.k)) return !!person(m.q); if (m.k === 'fact') return !!factOf(t); if (m.k === 'paid') return owed(m.q).length > 0; if (m.k === 'promwho') return find(m.q, 8).some((h) => h.item.kind === 'promise'); if (m.k === 'whyso') return whySo(m.q).length > 0; if (m.k === 'didit' || m.k === 'theydid') return doneBy(m).length > 0; if (m.k === 'when') return find(m.q, 1).length > 0; return true;
  }
  // one line that holds every word of the question, and the kind of answer it asks for (a number, a day, a place)
  /** "marco polo" while he only knows a Marco: somebody else */
  const other = (q) => { const w = norm(q).split(' '); return w.length === 2 && w[1].length > 2 && !!person(w[0]) && !all().some((x) => { const s = norm(`${x.text} ${x.who || ''}`).split(' '); return s.includes(w[0]) && s.includes(w[1]); }); };
  function factOf(t) {
    const w = plain(t).replace(LEAD, '').toLowerCase(), ks = keywords(w.replace(/^(where|when|what|who|how|that)'?s\b/, '$1')).filter((k) => !FILL.has(k)); if (!ks.length) return null;
    const own = (x) => { const ws = tokens(x.text + ' ' + (x.who || '')), eq = (a, b) => a === b || a + 's' === b || a === b + 's' || a.replace(/(?:ing|ed|es|s|ic)$/, '') === b.replace(/(?:ing|ed|es|s|ic|y)$/, ''); return ks.every((k) => ws.some((y) => eq(k, y))); };
    const l = all().filter((x) => own(x) && (!/^how (?:much|many|old|tall|big|far|long)\b/.test(w) || /\d/.test(x.text)) && (!/^where/.test(w) || /\b(?:in|at|on|under|with|behind|near|by|inside|upstairs|next to|lives?|works?)\b/i.test(x.text)) && (!/^when/.test(w) || x.due || /\d|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|mon|tue|wed|thu|fri|sat|sun|morning|night|noon)/i.test(x.text))); return l.length && l.length <= 6 ? l[0] : null;
  }
  const owed = (q) => (person(q) ? promises({ dir: 'in', who: q, open: false }) : []), whySo = (q) => { const n = keywords(q).length; return n ? find(q, 5).filter((h) => h.item.kind === 'decision' && h.score >= (n > 1 ? 0.6 : 0.9)).map((h) => h.item) : []; };
  // "I sent Dana the menu", "Leo paid me back": only with an open promise that names that person, and something else of it when there is more than one
  function doneBy(m) {
    const p = m.k === 'theydid' ? person(m.q) : people().find((y) => new RegExp(`\\b${y.first.replace(/[^\w\u00c0-\u024f'-]/g, '')}\\b`, 'i').test(m.q)); if (!p) return []; const l = p.items.filter((x) => x.kind === 'promise' && !x.done && (x.dir === 'in') === (m.k === 'theydid')); const ks = keywords(m.k === 'theydid' ? m.rest || '' : m.q).filter((k) => k !== 'back' && !p.name.toLowerCase().split(' ').includes(k)), hit = l.filter((x) => { const ws = tokens(x.text); return ks.some((k) => ws.some((y) => y.replace(/s$/, '') === k.replace(/s$/, ''))); });
    return hit.length ? hit.slice(0, 1) : m.k === 'theydid' && l.length === 1 && !ks.length ? l : [];
  }
  const whoDoes = (t) => { const q = plain(t).replace(LEAD, '').replace(/^who /i, ''), n = keywords(q).length, h = find(q, 3).filter((x) => x.item.who && x.score >= (n > 1 ? 0.85 : 0.95) && n > 0); return h[0] || null; };
  async function answer(t0) {
    const t = plain(t0);
    if (waiting() && NO.test(t)) { const w = wait; wait = null; return reply('m_no', w.no || 'Okay, not kept. Nothing changed.', { links: [] }); }
    if (waiting() && YES.test(t)) { const w = wait; wait = null; return w.go(); }
    if (did && nowMs() - did.at < WAIT && /^\W*(?:undo|undo that|take (?:it|that) back)\W*$/i.test(t)) { const x = did; did = null; x.back(); return reply('m_undo', x.say); }
    { const d = dayFor(t); if (d) { const id = noday.id, r = mem.update(id, { due: d.day }); noday = null; if (!r.ok) return reply('m_none', 'That could not be saved.', { links: [] }); did = { at: nowMs(), back: () => mem.restore([r.before]), say: 'The day is off again.' }; return reply('m_kept', `Due ${dw(d.day)}. It shows in your promises.`); } }
    if (!match(t)) return null; if (DAY) { const a = aboutLast(t); if (a) return a(); if (TH.match(t)) { const r = await TH.answer(t, { offer: (s, go, x) => { const y = offerDay(s, go, x); wait.no = 'Okay, not added.'; return y; } }); if (r) return r; } if (DAY.match(t)) { const wait0 = TH.open(); const r = await DAY.answer(t, { offer: offerDay }); if (r && r.intent === 'day_tomorrow') TH.planned(dayPlus(today(), 1)); if (r && r.intent === 'day_tomorrow' && TH.open(dayPlus(today(), 1))) return { ...r, text: `${r.text}\n${wait0}`, say: `${r.say} ${wait0}` }; if (r) return r; } if (told2(t)) return heard(t); }
    const m = recallMatch(t), T = today(); let l; if (!m) return null;
    switch (m.k) {
      case 'tell': return tell(m); case 'move': return move(m); case 'drop': return dropAll(m.q); case 'kept': return kept(m.q);
      case 'about': return about(m.q); case 'who': case 'name': { const p = person(m.q); return p ? who(p) : reply('m_who', dot(line(factOf(t)))); }
      case 'fact': { const x = factOf(t); return reply('m_fact', dot(line(x))); }
      case 'paid': l = owed(m.q); return reply('m_promises', l.length === 1 ? (l[0].done ? `Yes. ${dot(line(l[0]))}` : `Not that you told me. ${dot(line(l[0]))}`) : list(l, 6));
      case 'promwho': l = find(m.q, 8).map((h) => h.item).filter((x) => x.kind === 'promise'); return reply('m_promises', l.length === 1 ? dot(line(l[0])) : list(l, 5));
      case 'whyso': { const x = whySo(m.q)[0]; return reply('m_why', x.why ? `${cap(toYou(x.why)).replace(/[.]$/, '')}. You decided it ${on(x.t)}: "${x.text}".` : `You decided it ${on(x.t)}: "${x.text}". You did not tell me why.`); }
      case 'didit': case 'theydid': return markKept(doneBy(m)[0]);
      case 'whodoes': { const h = whoDoes(t); return reply('m_who', dot(line(h.item)), { who: h.item.who }); }
      case 'when': { const x = find(m.q, 1)[0].item; return reply('m_when', `${cap(on(x.t))}: ${dot(cap(toYou(x.text)))}`); }
      case 'told': { const [a, b, w] = range(m.q); l = all().filter((x) => { const d = dayOf(x.t); return d >= a && d <= b; }); return l.length ? told(l, `${n1(l.length, 'thing')} you told me ${w}:`, 6) : reply('m_none', `You told me nothing to keep ${w}.`); }
      case 'promises': l = promises({ dir: 'out' }); return l.length ? reply('m_promises', `${n1(l.length, 'open promise')}:\n${list(l, 6)}`, { say: `${n1(l.length, 'open promise')}. ${l.slice(0, 2).map((x) => dot(line(x).replace(/[()]/g, ''))).join(' ')}` }) : reply('m_none', 'No open promises. Say "I promised Dana the menu by Friday" and I watch it for you.');
      case 'owedme': l = promises({ dir: 'in' }); return l.length ? reply('m_promises', `${n1(l.length, 'thing')} promised to you:\n${list(l, 6)}`) : reply('m_none', 'Nobody owes you anything that you told me about.');
      case 'whoprom': l = promises({ dir: 'in', who: m.q }); return l.length ? reply('m_promises', l.length === 1 ? dot(line(l[0])) : list(l, 6)) : reply('m_none', `You have not told me of a promise from ${m.q}.`);
      case 'promto': l = promises({ dir: 'out', who: m.q, open: false }); return l.length ? reply('m_promises', l.length === 1 ? dot(line(l[0])) : `${n1(l.length, 'promise')}:\n${list(l, 6)}`) : reply('m_none', `You have not told me of a promise to ${m.q}.`);
      case 'why': { const x = decisions(m.q)[0]; return reply('m_why', x.why ? `${cap(toYou(x.why)).replace(/[.]$/, '')}. You decided it ${on(x.t)}: "${x.text}".` : `You did not tell me why. You decided it ${on(x.t)}: "${x.text}".`); }
      case 'decided': l = decisions(m.q); return l.length === 1 ? reply('m_decisions', dot(line(l[0]))) : reply('m_decisions', `${n1(l.length, 'decision')}, newest first:\n${list(l, 5)}`);
      case 'people': l = people(); return l.length ? reply('m_people', `${n1(l.length, 'person', 'people')}: ${l.slice(0, 12).map((p) => cap(p.name)).join(', ')}.${l.some((p) => p.open) ? `\nSomething open with ${and(l.filter((p) => p.open).slice(0, 4).map((p) => cap(p.name)))}.` : ''}`) : reply('m_none', 'Nobody yet. Say "I met Dana, she runs the bakery" and I keep her.');
      case 'save': return daily(/yesterday/i.test(t) ? dayPlus(T, -1) : T, true); case 'daily': return daily(/yesterday/i.test(t) ? dayPlus(T, -1) : T, false);
      case 'all': return overview(); default: return null;
    }
  }

  /* ---------------------------------------------------------------------------------------------- the page: change, delete, take back. The Planner's notes are only shown (they are edited there) */
  function edit(key, patch) {
    const [k, id] = String(key).split(':'); if (k === 'mem') { const r = mem.update(id, patch); return r.ok ? { ok: true, item: { key, ...r.item }, before: { key, item: r.before } } : r; } if (k === 'pnote') return { ok: false, reason: 'planner' };
    const A = rd(ASST), f = k === 'fact' ? 'facts' : 'notes', x = isObj(A) && arr(A[f]).find((y) => isObj(y) && y.id === id); if (!x) return { ok: false, reason: 'gone' };
    // it moves into the memory, where a date, a person and "kept" have a place
    const text = str('text' in patch ? patch.text : x.text).trim(); if (!text) return { ok: false, reason: 'empty' }; if (hasSecret(text)) return { ok: false, reason: 'secret' }; const u = understand(text, +x.t || nowMs()), r = mem.remember(text, { ...u, ...patch, kind: patch.kind || (k === 'anote' ? 'note' : u.kind) }); if (!r.ok) return r;
    const y = mem.update(r.item.id, { ...patch, text }); A[f] = A[f].filter((z) => z !== x); if (!wr(ASST, A)) { mem.forget(r.item.id); return { ok: false, reason: 'full' }; } return { ok: true, item: { key: 'mem:' + r.item.id, ...(y.item || r.item) }, before: { key, item: x, made: r.item.id } };
  }
  function drop(key) { const [k, id] = String(key).split(':'); if (k === 'mem') { const r = mem.forget(id); return r.ok ? { ok: true, before: { key, item: r.removed[0] } } : { ok: false, reason: r.reason || 'gone' }; } if (k === 'pnote') return { ok: false, reason: 'planner' }; const A = rd(ASST), f = k === 'fact' ? 'facts' : 'notes', x = isObj(A) && arr(A[f]).find((y) => isObj(y) && y.id === id); if (!x) return { ok: false, reason: 'gone' }; A[f] = A[f].filter((y) => y !== x); return wr(ASST, A) ? { ok: true, before: { key, item: x } } : { ok: false, reason: 'full' }; }
  function back(b) { if (!isObj(b) || !b.item) return false; const [k] = String(b.key).split(':'); if (k === 'mem') return mem.restore([b.item]) > 0; if (b.made) mem.forget(b.made); const A = rd(ASST) || { v: 1 }, f = k === 'fact' ? 'facts' : 'notes'; A[f] = arr(A[f]).concat(b.item); return wr(ASST, A); }
  return { match, answer, observe, get theDay() { return DAY; }, all, find, people, person, promises, decisions, day, note, dueLines, edit, drop, back, mem, dw, get pending() { return waiting() ? { kind: wait.kind } : null; } };
}
export { MEM_KEY, toYou as mirror, tokens, isName };
export default createRecall;
