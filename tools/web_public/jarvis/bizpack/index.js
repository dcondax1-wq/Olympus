// JARVIS AGENCY BRAIN (12-26): who to call and why, prices and quotes, objections, a practice call with a made-up shop owner, drafts to copy.
// The pack of docs/JARVIS_FULL.md: { id, defs, pick(text), run(name, args, env) } plus match(text) and ask(text) for a phone with no key.
//   const P = createBizPack({ getJSON?, storage?, now? })
//   P.match(text) -> intent | ''        await P.ask(text, { hold }) -> reply | null       P.holding -> a practice call is running: every message is his line
// Facts: jarvis/bizpack/calllist.json (public map data), agency/offers/offers.json, agency/portal/price.json, agency/callrules.json. No model, no key.
// PRIVATE: his practice, his marks and his own name are read and kept on this phone only (private: true, never to an AI). Nothing is ever called, sent or booked:
// a phone number is a button he taps, a draft is words he copies.
import { FILES, N, arr, obj, num, usd, usd2, str, plural, list, cap, reader, readLS, writeLS } from './core.js?v=1';
import { rank, brief, markOf, MARKS, CALLS, tradeIn, townIn, TRADES, source, kindWord, callTime, HANDOFF, handoff } from './leads.js?v=2';
import { book, itemsIn, quote, goal, priceWords, OBJECTIONS, objectionIn, answerTo, draft, draftKind, DRAFTS, me, leftWords } from './sell.js?v=1';
import { OWNERS, LEVELS, ownerIn, startCall, say, score, hangUp, grade, ENDS } from './owner.js?v=1';

export const LOG_KEY = 'jarvis.bizpack.v1', HOLD_MS = 10 * 60e3, SITE = (() => { try { return new URL('../../', import.meta.url).href; } catch (_) { return '/'; } })();
const ROOM = { href: SITE + 'jarvis/bizpack/room.html', label: 'Sales room' }, LEADS = { href: SITE + 'agency/leads/', label: 'All leads' }, OFFERS = { href: SITE + 'agency/offers/', label: 'Offers' };
const net = async (path) => { const c = typeof AbortController === 'function' ? new AbortController() : null, t = c ? setTimeout(() => c.abort(), 8000) : 0; try { const r = await fetch(SITE + path, { cache: 'no-cache', ...(c ? { signal: c.signal } : {}) }); return r.ok ? await r.json() : null; } catch (_) { return null; } finally { clearTimeout(t); } };

/* ------------------------------------------------------------------------------------------------ what he practiced (this phone) */
export function history(storage) { return arr(obj(readLS(storage, LOG_KEY)).calls).filter((x) => x && num(x.s) != null); }
export function keep(storage, c, s, now) {
  const calls = history(storage).concat({ t: now, o: c.owner.id, s: s.total, e: s.end, n: s.turns, p: Object.fromEntries(s.parts.filter((p) => p.got != null).map((p) => [p.id, Math.round(100 * p.got / p.max)])) }).slice(-60);
  writeLS(storage, LOG_KEY, { v: 1, calls }); return calls;
}
const PART = { opener: 'the opener', reason: 'why you called them', questions: 'questions', listening: 'listening', objections: 'pushback', honest: 'staying honest', close: 'the next step' };
/** how practice goes: { n, last, best, avg3, weak, next } */
export function progress(calls) {
  if (!calls.length) return { n: 0, next: 'ray' };
  const last3 = calls.slice(-3), sum = {}; last3.forEach((c) => Object.keys(obj(c.p)).forEach((k) => { (sum[k] = sum[k] || []).push(c.p[k]); }));
  const weak = Object.keys(sum).map((k) => [k, sum[k].reduce((a, b) => a + b, 0) / sum[k].length]).sort((a, b) => a[1] - b[1])[0], avg3 = Math.round(last3.reduce((a, c) => a + c.s, 0) / last3.length);
  const won = new Set(calls.filter((c) => c.s >= 70).map((c) => c.o)), next = OWNERS.filter((o) => o.level > 0).find((o) => !won.has(o.id)) || OWNERS[OWNERS.length - 1];
  return { n: calls.length, last: calls[calls.length - 1].s, best: Math.max(...calls.map((c) => c.s)), avg3, weak: weak && weak[1] < 80 ? weak[0] : '', weakName: weak && weak[1] < 80 ? PART[weak[0]] || weak[0] : '', next: next.id };
}

/* ------------------------------------------------------------------------------------------------ what he asked */
const NOTME = / (remind|planner|calendar|my (mom|dad|bank|doctor|dentist|list|tasks?)|the bank|add|move|cross|push|finish(ed)?|margin|atlas|zlarior|nq|kalshi|bots?|payouts?|mffu|call engine|roofer call) /;
const LEADY = / (leads?|prospects?|business(es)?|shops?|compan(y|ies)|clients?|owners?) /;
const ACT = [
  ['stop', / (stop|end|quit|exit|cancel) (the )?(practice|call|role ?play|training)? ?$| (hang up|score me|how did i do) /],
  ['practice', / (practice|practise|role ?play|rehearse|train me|mock)( \w+){0,5} (call|calling|pitch|sales|selling|cold call|cold calls|cold calling|owner|objections?) | (practice|role ?play|sales) (call|with) | (sales|cold) call (practice|training|trainer) | (be|play|act like|pretend) (a |an |the |to be |youre |to |you are )*(\w+ ){0,3}(owner|customer|roofer|plumber|dentist|barber|client) /],
  ['drill', / (drill|quiz|test) (me )?(on )?(the )?(objections?|pushback) | objections? (drill|quiz) /],
  ['progress', / how (are|is|did) my (practice|sales) (calls?|scores?|going) | how am i doing (on|with|in|at) (my |the )?(practice|sales|cold) calls? | (practice|sales) (scores?|progress) | am i (getting )?(better|good|ready) (at |to )(sell\w*|call\w*|pitch\w*|dial) /],
];
export function matchOf(q0, last) {
  const n = N(q0); if (n.trim().length < 3) return '';
  for (const [id, rx] of ACT) if (id !== 'stop' && rx.test(n)) return id;
  if (NOTME.test(n)) return '';
  if (/ (who|which|what) (\w+ ){0,3}(should|do|can|to|would|could|will) (i |we |you )?(\w+ )?(call|dial|phone|ring|pitch|contact|write|e ?mail|message|reach) | (call|calling|phone|prospect) list | who to (call|dial|pitch|contact) | (give|show|get|find|list) (me )?(the |my |a |some )?(best |top |hot |good |next |\d+ |three |five |ten |new )+(\w+ )?(leads?|prospects?|businesses|shops|companies) | next (lead|prospect|one to call|business) | (best|top) (lead|prospect)s? /.test(n)) return / (how many|text|hours?|what time|time of day) /.test(n) ? '' : 'who';
  if ((tradeIn(n) || townIn(n)) && / (to|should i|can i|do i) (call|pitch|dial) /.test(n) && !/ how (do|should|can) i (pitch|sell) /.test(n)) return 'who';
  if (last && / (why (them|him|her|that one|this one)|tell me (more )?about (them|him|her|the (first|second|third) one|number \d)|(the )?(first|second|third|fourth|fifth) (one|lead)|number (one|two|three|four|five|[1-5])|(the )?next one|call (them|him|her|that one)|more about (them|him|it)) /.test(n)) return 'one';
  if (/ (draft|write|make|give me|need|want|prepare) (me )?(a |an |the |my |some )?(\w+ ){0,3}(e-?mail|text|sms|message|voicemail|follow ?-?up|note|script) /.test(n) && !/ (saying|that says|tell(ing)? (him|her|them)) /.test(n) && (LEADY.test(n) || last || tradeIn(n) || / (cold|follow ?-?up|voicemail|review|referral|invoice|deposit) /.test(n))) return 'draft';
  if (/ (if|when|what if|what do i say|how do i (answer|handle)|they|he|she|someone|owner|objection) /.test(n) && / (say|says|said|tell|tells|told|ask|asks|answer|handle|objection|respond|reply) /.test(n) && objectionIn(n) && !/ (atlas|nq|market|claude|jarvis) /.test(n)) return 'objection';
  if (/ voice ?-?mail (script|message|words) | (script|words) for (a |the )?voice ?-?mail /.test(n)) return 'draft';
  if (/ (all|list|common|the|show me|what) (\w+ )?objections /.test(n)) return 'objections';
  if (/ (quote|estimate|total|add up|all together|altogether) /.test(n) && itemsIn(n).length || itemsIn(n).length > 1 && / (how much|price|cost|costs|charge|total) /.test(n)) return 'quote';
  if (/ (what (do|should|can) i (say|open with|start with)|how (do|should) i (open|start|begin)|opening line|first line|opener) /.test(n) && / (pick(s|ed)? up|answers?|cold call|sales call|the call|on a call|opener|opening line) /.test(n) && !objectionIn(n)) return 'opener';
  if (tradeIn(n) && / (how much|what) (\w+ ){0,5}(charge|cost|price|quote) | (how much|price) (\w+ ){0,3}(website|site) /.test(n) && / (website|site) /.test(n)) return 'quote';
  if (/ (discount|knock off|lower (the|my) price|come down) /.test(n) && LEADY.test(n + 'client ')) return 'discount';
  if (!/ (pay us|do we have|have we) /.test(n) && / (how many|what does it take|how do (i|we) get|road|path|get) (\w+ ){0,5}(clients?|sites?|sales) (\w+ ){0,8}(month|monthly|\$?\d{3,5}) | (\$?\d{3,5}|5k|10k|3k) (a|per) month (\w+ ){0,3}(with|from|selling|in|by) (\w+ ){0,3}(sites?|websites?|agency|clients?) /.test(n)) return 'goal';
  return '';
}
const NTH = [[/ (second|number two|number 2|the 2nd) /, 1], [/ (third|number three|number 3|the 3rd) /, 2], [/ (fourth|number four|number 4) /, 3], [/ (fifth|number five|number 5) /, 4], [/ (first|number one|number 1) /, 0]];

const SHOPS1 = /^(?:caples|coppermine|putman|ricketts|rockwell|chopsticks|lanzhou|antietam|beltway|keystone|mantes|lener|amigos|pyroofing|mrwcustomcarpentry)$/;      // one word is enough only for these: nobody he knows is called that
export function createBizPack(opts) {
  const o = obj(opts), storage = o.storage !== undefined ? o.storage : (typeof localStorage !== 'undefined' ? localStorage : null), clock = () => (typeof o.now === 'function' ? +o.now() : Date.now());
  const get = reader(typeof o.getJSON === 'function' ? o.getJSON : net);
  let last = null, live = null;                              // last = { list, i, at } the businesses he was just told; live = { c, at, mode } a practice call
  const fresh = () => (last && clock() - last.at < 10 * 60e3 ? last : null), holding = () => { if (live && clock() - live.at > HOLD_MS) live = null; return !!live; };
  if (typeof addEventListener === 'function') addEventListener('jarvis-practice-over', () => { live = null; });          // a new talk, or something else was asked: the customer is gone
  const theBook = async () => { const [a, b] = await Promise.all([get(FILES.offers), get(FILES.price)]); return book(a, b); };
  const R = (intent, text, more) => ({ intent: 'bz_' + intent, text, say: text, ...(more || {}) });
  const noBook = () => R('missing', 'I cannot read the price book right now, so I will not say a price.', { nodata: true, links: [OFFERS] });

  async function who(q, a) {
    const [f, rules, offers] = await Promise.all([get(FILES.calls), get(FILES.rules), get(FILES.offers)]); if (!f) return R('missing', 'I cannot read the call list right now. Check the signal and ask again.', { nodata: true, links: [LEADS] });
    const trade = (a && TRADES[a.trade] && a.trade) || tradeIn(q), town = (a && a.town) || townIn(q), now = clock(), r = rank(f, { trade, town, now, storage, rules }), top = r.list.slice(0, 5);
    if (!top.length) return R('who', `Nobody${trade ? ` in ${TRADES[trade].many}` : ''}${town ? ` in ${town}` : ''} is on the short list${r.hid.called ? ', and you already called some' : ''}. All the leads are on the Leads page.`, { links: [LEADS] });
    last = { list: r.list, i: 0, at: now }; const b = brief(top[0], offers, now), rest = top.slice(1, 3);
    const rings = /\b(call|dial|phone|ring|number)\b/.test(N(q)), way = rings ? 'Call' : 'Write to', then = rest.length ? `\nThen: ${list(rest.map((x) => `${x.name} (${x.kind.toLowerCase()}, ${x.town})`))}.` : '';          // he does not ring strangers: only his own word "call" gives him the phone version
    if (!rings && !r.list[0].talking) { const say = `Write to ${b.name} in ${b.town} first${trade || town ? '' : ', the hottest on your list'}: ${b.why[0].charAt(0).toLowerCase() + b.why[0].slice(1)}.`; return R('who', `${say} Offer the ${b.offer}${b.setup != null ? `, ${usd(b.setup)} + ${usd(b.monthly)} a month` : ''}. EDITH writes the email and you press send.${then}`, { say: `${say} EDITH writes the email and you press send.`, from: source(f), links: [LEADS], follow: ['Draft an email for them', 'Why them?', 'The next one'], private: Object.values(r.hid).some(Boolean), result: { first: b, then: top.slice(1).map((x) => ({ name: x.name, town: x.town, kind: x.kind, why: x.why[0] })), left: r.list.length, order_rule: f.rule } }); }
    const lead = r.list[0].talking ? `${way} ${b.name} in ${b.town} back first: you already talked.` : `Call ${b.name} in ${b.town} first${trade || town ? '' : ', the hottest on your list'}: ${b.why[0].charAt(0).toLowerCase() + b.why[0].slice(1)}.`;
    return R('who', `${lead} ${b.when} ${b.number}\nAsk: "${b.first}" Offer the ${b.offer}${b.setup != null ? `, ${usd(b.setup)} + ${usd(b.monthly)} a month` : ''}.${then}\n${b.check}`,
      { say: `${lead} ${b.when} Ask: ${b.first}`, from: source(f), links: [ROOM, LEADS], follow: ['Why them?', 'Draft a voicemail for them', 'Practice the call'], visual: { kind: 'steps', title: 'Call in this order', data: { items: top.map((x) => ({ t: `${x.name}, ${x.town}`, done: false })) }, from: source(f) }, steps: ['Read the call list', 'Left out who you called and who said stop', 'Checked the calling hours'], private: Object.values(r.hid).some(Boolean) || !!r.list[0].talking,
        result: { first: b, then: top.slice(1).map((x) => ({ name: x.name, town: x.town, kind: x.kind, why: x.why[0] })), left: r.list.length, order_rule: f.rule } });
  }
  async function one(q) {
    const l = fresh(); if (!l) return who(q); const n = N(q), nth = NTH.find(([rx]) => rx.test(n)); l.i = nth ? nth[1] : / next one /.test(n) ? l.i + 1 : l.i; l.at = clock();
    const x = l.list[l.i]; if (!x) return R('one', 'That was the last one on this list.', { links: [LEADS] });
    const f = await get(FILES.calls), b = brief(x, await get(FILES.offers), clock());
    return R('one', `${b.name}, ${b.kind.toLowerCase()} in ${b.town}: ${b.why.map((w, i) => (i ? w.charAt(0).toLowerCase() + w.slice(1) : w)).join('; ')}. ${b.when} ${b.number}\nShow them: ${b.show}.${b.proof ? `\nProof: ${b.proof}` : ''}\n${b.check}`, { say: `${b.name}, ${b.kind.toLowerCase()} in ${b.town}. ${b.why.slice(0, 2).join('. ')}. ${b.when}`, from: source(f), links: [ROOM, LEADS], follow: ['Draft an email for them', 'The next one', 'Practice the call'], result: b });
  }
  /** "tell me about Caples Car Care", "the number for ...", "call ...": one business of the call list by name. A first name alone is never matched: it may be a friend. */
  async function named(q) {
    const flat = (s) => str(s, 200).toLowerCase().replace(/&/g, ' and ').replace(/['’.]/g, '').replace(/[^a-z0-9]+/g, ' ').trim(), n = flat(q), asks = /^(?:(?:can|could|would) you |please )?(?:call|ring|phone|dial|who (?:is|are)|whos|tell me about|what about|info (?:on|about)|(?:whats|what is|give me|get me)(?: me)? (?:the )?(?:phone )?number (?:for|of|to)|how (?:do|should|can) i (?:pitch|sell(?: to)?|approach|open with|call)|what (?:do|should|can) i say to|why (?:call|should i call)|when (?:do|should|can) i call)\s+(?:the |my )?(.+)$/.exec(n);
    const w = (asks ? asks[1] : n).replace(/ (?:first|today|now|please|about (?:a |the )?(?:website|site))$/, ''), one1 = w.indexOf(' ') < 0; if (w.length < 5 || one1 && (!asks || !SHOPS1.test(w))) return null;
    const f = await get(FILES.calls); if (!f) return null; const hit = arr(f.leads).filter((L) => { const m = flat(L.name); return m === w || m.indexOf(w + ' ') === 0; }); if (hit.length !== 1) return null;
    const L = hit[0], r = rank(f, { now: clock(), storage, rules: await get(FILES.rules) }), i = r.list.findIndex((x) => x.id === L.id), mark = i < 0 ? markOf(L, readLS(storage, MARKS), readLS(storage, CALLS)) : '';
    if (i < 0) return R('one', mark === 'dnc' ? `${L.name} asked you not to call. Leave them out.` : `${L.name} in ${L.town}: you already marked them ${{ won: 'won', lost: 'not interested', called: 'called' }[mark] || 'done'}.`, { links: [LEADS], private: true });
    last = { list: r.list, i, at: clock() }; const b = brief(r.list[i], await get(FILES.offers), clock());
    return R('one', `${b.name}, ${b.kind.toLowerCase()} in ${b.town}.\n${b.number} ${b.when}\nWhy: ${b.why[0].charAt(0).toLowerCase() + b.why[0].slice(1)}. Ask: "${b.first}"\n${b.check}`, { from: source(f), links: [ROOM, LEADS], apps: b.tel ? [{ href: b.tel, label: `Call ${b.name}` }] : [], follow: ['Draft an email for them', 'Practice the call'], private: !!r.list[i].talking, result: b });
  }
  async function quoteOf(q, a) {
    const B = await theBook(); if (!B.ok) return noBook(); const said = a && arr(a.items).length ? arr(a.items).filter((i) => B.get(i)) : itemsIn(q), ids = said.length || a || !tradeIn(q) ? said : ['starter'], Q = quote(B, ids);
    if (!Q) return R('quote', `Tell me what goes in it: ${list(B.rows.map((x) => x.name.replace(/ \(.*/, '').toLowerCase()))}.`, { links: [OFFERS] });
    const f = Q.from ? 'from ' : '';
    return R('quote', `${cap(f)}${usd(Q.setup)} to build${Q.monthly ? ` + ${usd(Q.monthly)} a month` : ''}: ${list(Q.rows.map((x) => `${x.name.replace(/ \(.*/, '')} ${priceWords(x)}`))}.${Q.deposit != null ? `\n${usd2(Q.deposit)} deposit to start, ${usd2(Q.balance)} on launch day.` : ''} First year: ${f}${usd(Q.year)}.${Q.min ? `\nThe Call engine has a ${Q.min}-month minimum.` : ''}`,
      { from: `Your price book, ${B.as_of}`, links: [OFFERS], follow: ['What if they say it is too expensive?', 'Draft the "they said yes" email', 'How many clients for $5,000 a month?'], visual: Q.rows.length > 1 ? { kind: 'split', title: 'To build', unit: '$', data: { parts: Q.rows.map((x) => [x.name.replace(/ \(.*/, ''), x.price]) }, from: 'Your price book' } : undefined, result: { setup: Q.setup, monthly: Q.monthly, deposit: Q.deposit, first_year: Q.year, starts_from: Q.from } });
  }
  async function goalOf(q, a) {
    const B = await theBook(); if (!B.ok) return noBook(); const m = /(\d+(?:\.\d+)?) ?(k)? /.exec(N(q).replace(/\$/g, '').replace(/ (\d+)k /g, ' $1000 ')), t = num(a && a.monthly) || (m && +m[1] >= 500 && +m[1] <= 100000 ? +m[1] : 5000), g = goal(B, t); if (!g) return noBook();
    return R('goal', `${usd(t)} a month is ${plural(g.sites, 'new Starter site')} every month, or ${plural(g.keep, 'Call engine client')} who stay.${g.mix ? `\nEasier: ${plural(g.mix.engines, 'Call engine client')}${g.mix.sites ? ` + ${plural(g.mix.sites, 'new site')} a month` : ''} = ${usd(g.mix.total)}.` : ''}\nBefore costs and taxes. Monthly plans are what you do not have to sell again.`,
      { from: `Your price book, ${B.as_of}`, links: [OFFERS], follow: ['Who should I call?', 'Practice a sales call'], visual: { kind: 'bars', title: `Clients for ${usd(t)} a month`, data: { items: [['New sites, every month', g.sites], ['Call engine clients', g.keep], ['Care plans only', g.care]] }, from: 'Your price book' }, result: g });
  }
  async function objection(q, a) {
    const B = await theBook(), x = (a && OBJECTIONS.find((y) => y.key === a.key)) || objectionIn(q); if (!x) return R('objections', `Tell me what they said. I know ${OBJECTIONS.length}: ${list(OBJECTIONS.slice(0, 8).map((y) => y.name.toLowerCase()))} and more.`, { links: [ROOM] });
    const r = answerTo(x, B);
    return R('objection', `Say: "${r.say}${r.ask ? ` ${r.ask}` : ''}"\n${r.not}`, { say: `Say: ${r.say} ${r.ask}`, from: x.two.indexOf('{') >= 0 && B.ok ? `Your price book, ${B.as_of}` : 'The agency call script', links: [ROOM], follow: ['Drill me on objections', 'Practice a sales call'], result: r });
  }
  async function draftOf(q, a) {
    // he named a kind of shop or a town: the draft is for one of THOSE, never for whoever was asked about before
    const t = tradeIn(q), where = townIn(q), cur = fresh(), on = cur && cur.list[cur.i];
    if ((t || where) && !(a && a.business) && !(on && (!t || on.trade === t) && (!where || on.town === where))) { const f = await get(FILES.calls), r = f ? rank(f, { trade: t, town: where, now: clock(), storage, rules: await get(FILES.rules) }) : null; last = r && r.list.length ? { list: r.list, i: 0, at: clock() } : null; }
    const B = await theBook(), l = fresh(), kind = (a && DRAFTS[a.kind] && a.kind) || draftKind(q), x = l && l.list[l.i], T = x ? TRADES[x.trade] || {} : {};
    const d = draft(kind, x ? { name: x.name, town: x.town, site: x.site, many: T.many, show: T.win } : { ...(a && a.business ? { name: str(a.business, 60) } : {}) }, B, me(storage));
    const warn = kind === 'text' ? ' Only if they said yes to texts.' : kind === 'voicemail' ? ' Leave it live, in your own voice.' : '';
    return R('draft', `${d.name}${x ? ` for ${x.name}` : ''}:\n${d.subject ? `Subject: ${d.subject}\n` : ''}${d.text}\n\nNot sent. ${leftWords(d)}${warn}`, { say: `The draft is ready to copy. ${leftWords(d)}${warn}`, copy: (d.subject ? `Subject: ${d.subject}\n\n` : '') + d.text, private: true, links: x ? [LEADS] : [], follow: kind === 'first' ? ['Draft the follow-up', 'Draft a voicemail'] : ['Draft the last note'], result: { kind, subject: d.subject, fill_in: d.left, shown_to_him: true } });
  }
  function opener(q) {
    const l = fresh(), x = l && l.list[l.i], T = TRADES[tradeIn(q) || (x && x.trade)] || {}, m = me(storage), t = `Hi, this is ${m.name}, I build websites here in the area. It is a sales call, can I have 30 seconds?`;
    return R('opener', `Say: "${t}"\nThen why you called, then one question: "${T.ask || 'How do most new customers find you right now?'}"\nThen stop talking.`, { say: `Say who you are, that it is a sales call, and ask for 30 seconds. Then ask: ${T.ask || 'How do most new customers find you right now?'}`, from: 'The agency call script', private: true, copy: t, links: [{ href: SITE + 'agency/call.html', label: 'The full script' }, ROOM], follow: ['Practice a sales call', 'What if they say they are busy?'] });
  }
  async function discount() { const B = await theBook(); return R('discount', `Do not lower the price; change how they pay.${B.noUp ? ` Offer ${usd(B.noUp.monthly)} a month for ${B.noUp.months} months, nothing upfront.` : ''} Or take something out, so the price drops for a reason.`, { from: B.ok ? `Your price book, ${B.as_of}` : '', links: [OFFERS], follow: ['What if they say it is too expensive?'] }); }

  /* ---- the practice call, in the chat */
  const pickOwner = (q) => { const by = ownerIn(q); if (by) return by; const t = tradeIn(q); if (t) { const w = OWNERS.find((x) => x.trade === t && x.level > 0); if (w) return w; } const n = N(q); if (/ (hard|tough|angry|difficult|mean) /.test(n)) return OWNERS.find((x) => x.id === 'frank'); if (/ (easy|simple|first time|gentle) /.test(n)) return OWNERS[0]; const p = progress(history(storage)); return OWNERS.find((x) => x.id === p.next) || OWNERS[0]; };
  const roomFor = (w) => ({ href: `${ROOM.href}?who=${w.id}`, label: `Call ${w.name} out loud` });
  async function begin(q, hold) {
    const w = pickOwner(q), B = await theBook();
    if (!hold) return R('practice', `${w.name} is ready: ${w.shop}. ${w.mood}. A made-up person, a real test.`, { links: [roomFor(w)], openRequest: roomFor(w), private: true });
    live = { c: startCall(w.id, { book: B.ok ? B : null }), at: clock(), mode: 'call' };
    return R('practice', `Practice call: ${w.name}, ${w.shop}. ${w.mood}. A made-up person. Say "end call" for your score.\n\n${w.name}: "${w.hello}"`, { say: w.hello, links: [roomFor(w)], private: true, follow: [`Hi ${w.name}, this is...`] });
  }
  function closing(c) {
    const s = score(c); live = null; if (!s.parts.length) return R('score', 'No call yet, so no score. Say "practice a sales call" to try again.', { private: true });
    const p = progress(keep(storage, c, s, clock()));
    return R('score', `${s.total} of 100. ${s.word}. ${ENDS[s.end] || ''}.${s.fix ? `\nFix one thing, ${s.fix.name.toLowerCase()}: ${s.fix.note}\nSay: "${s.fix.better}"` : '\nNothing to fix. Try a harder one.'}`, { say: `${s.total} of 100. ${s.fix ? `Fix one thing. ${s.fix.note}` : 'Nothing to fix.'}`, private: true, links: [ROOM], follow: ['Practice again', 'How are my practice calls?'],
      visual: { kind: 'bars', title: 'Your call, in % of each part', unit: '%', data: { items: s.parts.filter((x) => x.got != null).map((x) => [x.name, Math.round(100 * x.got / x.max)]) }, from: 'A checklist, not a prediction', private: true }, result: { total: s.total, best: p.best } });
  }
  function turn(text) {
    const n = N(text), L = live; L.at = clock();
    if (L.mode === 'drill') {
      if (/ (stop|end|quit|enough|done) (\w+ )?$/.test(n) && n.trim().split(' ').length < 4 || L.i >= L.keys.length) { const g = L.got; live = null; return R('drill', g.length ? `${g.reduce((a, b) => a + b, 0)} of ${g.length * 10} on ${plural(g.length, 'objection')}.` : 'Stopped.', { private: true, links: [ROOM] }); }
      const x = OBJECTIONS.find((y) => y.key === L.keys[L.i]), g = grade(x.key, text, L.B), a = answerTo(x, L.B); L.got.push(g.got); L.i++; const nx = OBJECTIONS.find((y) => y.key === L.keys[L.i]), tot = L.got.reduce((p, c) => p + c, 0); if (!nx) live = null;
      return R('drill', `${g.got} of 10. ${g.why[0]}.${g.got < 8 ? `\nTry: "${a.say} ${a.ask}"` : ''}\n\n${nx ? `Next: "${nx.says}"` : `Done: ${tot} of ${L.got.length * 10}.`}`.replace(/\.\./g, '.'), { say: `${g.got} of 10. ${nx ? nx.says : `Done. ${tot} of ${L.got.length * 10}.`}`, private: true, links: [ROOM] });
    }
    if (ACT[0][1].test(n) && n.trim().split(' ').length < 6) { hangUp(L.c); return closing(L.c); }
    const r = say(L.c, text), w = L.c.owner;
    if (r.ended) { const e = closing(L.c); return { ...e, text: `${w.name}: "${r.text}"\n\n${e.text}`, say: `${r.text} ${e.say}` }; }
    return R('practice', `${w.name}: "${r.text}"${r.tip ? `\n\nCoach: ${r.tip}` : ''}`, { say: r.text, private: true });
  }
  async function drill(hold) {
    const B = await theBook(); if (!hold) return R('drill', 'The objection drill is in the Sales room: they push back, you answer, I score it.', { links: [{ href: ROOM.href + '?tab=drill', label: 'Objection drill' }], private: true });
    const d = Math.floor(clock() / 864e5), all = OBJECTIONS.map((x) => x.key), keys = Array.from({ length: 5 }, (_, i) => all[(d * 5 + i * 7) % all.length]); live = { mode: 'drill', keys: [...new Set(keys)], i: 0, got: [], B: B.ok ? B : null, at: clock() };
    return R('drill', `${live.keys.length} objections, one line each. Agree, answer, ask.\n\n"${OBJECTIONS.find((x) => x.key === live.keys[0]).says}"`, { say: OBJECTIONS.find((x) => x.key === live.keys[0]).says, private: true });
  }
  function prog() {
    const p = progress(history(storage)), w = OWNERS.find((x) => x.id === p.next); if (!p.n) return R('progress', 'No practice calls yet. Start with Ray, a friendly roofer.', { private: true, links: [roomFor(OWNERS[0])] });
    return R('progress', `${p.n === 1 ? `${p.last} of 100 on your first practice call.` : `${p.avg3} of 100 over your last ${Math.min(3, p.n)}, best ${p.best}.`}${p.weakName ? ` Work on ${p.weakName}.` : ''} Next: ${w.name}, ${LEVELS[w.level].toLowerCase()}.`, { private: true, links: [roomFor(w)], follow: ['Practice a sales call'] });
  }
  async function go(id, q, a, hold) {
    if (id === 'who') return who(q, a); if (id === 'one') return one(q); if (id === 'quote') return quoteOf(q, a); if (id === 'goal') return goalOf(q, a); if (id === 'objection' || id === 'objections') return objection(q, a);
    if (id === 'draft') return draftOf(q, a); if (id === 'opener') return opener(q); if (id === 'discount') return discount(); if (id === 'practice') return begin(q, hold); if (id === 'drill') return drill(hold); if (id === 'progress') return prog(); return null;
  }
  const S = (d) => ({ type: 'string', description: d }), P = (p) => ({ type: 'object', properties: p });
  return {
    id: 'biz',
    defs: [
      { name: 'biz_who_to_call', description: 'The best local businesses for him to call about a website, ranked, with the reason, the best hour, the first question and what to offer. He dials himself.', step: 'Read the call list', parameters: P({ trade: { type: 'string', enum: Object.keys(TRADES) }, town: S('a Maryland town') }) },
      { name: 'biz_quote', description: 'Exact price for one or more things he sells, with deposit and first year, from his price book.', step: 'Read the price book', parameters: P({ items: { type: 'array', items: { type: 'string', enum: ['starter', 'callengine', 'signature3d', 'textback', 'scan3d', 'gbp', 'beforeafter', 'areas', 'a11yfix', 'copy'] } } }) },
      { name: 'biz_goal', description: 'How many clients make a monthly dollar goal, from the price book.', step: 'Did the sums', parameters: P({ monthly: { type: 'number' } }) },
      { name: 'biz_objection', description: 'What to say when a shop owner pushes back on a sales call.', step: 'Read the call script', parameters: P({ said: S('what they said, in their words'), key: { type: 'string', enum: OBJECTIONS.map((x) => x.key) } }) },
      { name: 'biz_draft', description: 'Words for an email, text or voicemail to a prospect or client, shown to him to copy. Never sent.', step: 'Wrote a draft', private: true, parameters: P({ kind: { type: 'string', enum: Object.keys(DRAFTS) }, business: S('the business name, if known') }) },
    ],
    get holding() { return holding(); },
    named,
    get list() { return fresh(); },
    match(text) { return holding() ? 'turn' : matchOf(text, fresh()); },
    pick(text) { const id = matchOf(text, fresh()), m = { who: 'biz_who_to_call', one: 'biz_who_to_call', quote: 'biz_quote', discount: 'biz_objection', goal: 'biz_goal', objection: 'biz_objection', objections: 'biz_objection', draft: 'biz_draft' }, n = N(text); const out = m[id] ? [m[id]] : []; if (/ (agency|websites?|sales calls?|cold calls?|prospects?|leads?|sell sites) /.test(n)) ['biz_who_to_call', 'biz_quote', 'biz_objection', 'biz_goal'].forEach((x) => { if (out.indexOf(x) < 0) out.push(x); }); return out.slice(0, 4); },
    /** env.hold: this place can keep a practice call going in the chat (it asks the pack first, for every message) */
    async ask(text, env) { const hold = !!obj(env).hold; if (holding()) return turn(str(text, 900)); const id = matchOf(text, fresh()); return id ? go(id, text, null, hold) : null; },
    async run(name, args) {
      const a = obj(args), id = { biz_who_to_call: 'who', biz_quote: 'quote', biz_goal: 'goal', biz_objection: 'objection', biz_draft: 'draft' }[name]; if (!id) return { result: { error: 'no such tool' } };
      const r = await go(id, str(a.said || a.town || '', 300), a, false); return r.nodata ? { ...r, result: { found: false } } : r;
    },
    /** the call page opens with this business and its script (his tap) */
    hand(x) { try { storage.setItem(HANDOFF, handoff(x)); return `${SITE}agency/call.html?handoff=1&tab=script&lead=${encodeURIComponent(x.id)}`; } catch (_) { return ''; } },
    stop() { live = null; }, who: { rank: async (q) => { const [f, rules] = await Promise.all([get(FILES.calls), get(FILES.rules)]); return f ? { file: f, ...rank(f, { ...obj(q), now: clock(), storage, rules }) } : null; } }, book: theBook, brief: async (x) => brief(x, await get(FILES.offers), clock()), callTime, kindWord,
  };
}
export default createBizPack;
