// JARVIS's smart chain (tools/web_public/jarvis/chain.js, owner 2026-12-19 "I want jarvis back. Our smart jarvis we had"), in node with stub
// modules: the old hub's order (answers.js -> biz.js -> brain.js), "no data here" falls through, "pardon me" = the closest pages, an app the
// brain wants = an "Open <page>" link to the CURRENT page, every module optional, and the real modules load and answer.
//     node tests/test_jarvis_chain.mjs
import { wit } from '../tools/web_public/jarvis/wit/index.js?v=1'; const WITS = wit();
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const WEB = path.join(ROOT, 'tools', 'web_public');
const C = await import(pathToFileURL(path.join(WEB, 'jarvis', 'chain.js')).href);
const results = [];
const check = (name, ok, detail) => { results.push(!!ok); console.log((ok ? 'PASS ' : 'FAIL ') + name + (ok ? '' : '  -> ' + JSON.stringify(detail).slice(0, 600))); };

const PAGES = { trading: ['renaissance/trading.html', 'Trading'], planner: ['renaissance/planner.html', 'Planner'], payouts: ['nq/payouts.html', 'Payouts'],
  mffu: ['renaissance/mffu.html', 'MFFU center'], home: ['renaissance/home.html', 'Home'] };
const calls = [];
const stubData = { getFacts: () => ({ now: new Date() }), refresh: () => { calls.push('refresh'); return Promise.resolve({}); }, plannerDay: () => null,
  refreshLive: () => Promise.resolve(), refreshKalshi: () => Promise.resolve(), kalshiView: () => null };
const stubAnswers = {
  PAGES,
  createAnswers: () => ({
    match: (q) => (/accounts/.test(q) ? 'accounts' : /^open /.test(q) ? 'nav' : /calendar/.test(q) ? 'week' : null),
    ask: async (q) => {
      calls.push('answers:' + q);
      if (/accounts/.test(q)) return { text: 'Zlarior 50K $51,456.', links: [{ href: 'https://example.invalid/x', label: 'Elsewhere' }, { href: pathToFileURL(path.join(WEB, 'renaissance/mffu.html')).href, label: 'MFFU center' }], intent: 'accounts' };
      if (/^open /.test(q)) return { text: 'Here is Planner.', links: [{ href: pathToFileURL(path.join(WEB, 'renaissance/planner.html')).href, label: 'Planner' }], intent: 'nav' };
      if (/calendar/.test(q)) return { text: 'No calendar file here.', nodata: true, intent: 'week' };
      if (/vwap/.test(q)) return { text: 'Closest matches: VWAP filter test (research): rejected.', links: [], intent: 'search' };
      if (/blorp/.test(q)) return { text: 'I do not have that one yet.', links: [{ href: pathToFileURL(path.join(WEB, 'renaissance/home.html')).href, label: 'Home' }], intent: 'search' };
      return { text: 'Closest matches: Payouts.', links: [{ href: pathToFileURL(path.join(WEB, 'nq/payouts.html')).href, label: 'Payouts' }], intent: 'search' };
    },
    search: async (q) => (/blorp/.test(q) ? [] : [{ title: 'hit' }]),
  }),
};
const stubBiz = { match: (q) => (/payout/.test(q) ? 'payout' : null), ask: async (q) => { calls.push('biz:' + q); return { text: 'First payout in about 6 days.', speak: 'About six days.', intent: 'biz_payout' }; } };
let smartState = { on: false, provider: 'groq', model: 'm', hasKey: false, active: false };
const stubBrain = { createBrain: (deps) => ({
  deps,
  ask: async (q) => {
    calls.push('brain:' + q);
    if (/zenith/.test(q)) return { text: 'ATLAS is flat today.', speak: 'Flat.', open: 'zenith', intent: 'status' };
    if (/javascript/.test(q)) return { text: 'x', links: [{ href: 'javascript:alert(1)', label: 'bad' }], intent: 'status' };
    if (/mystery|calendar/.test(q)) return { text: 'Pardon me?', intent: 'fallback' };
    if (/vwap|blorp/.test(q)) return { text: 'Open chat needs the smart brain: tap the brain line at the top of JARVIS.', intent: 'assistant_offline' };
    if (/smart/.test(q)) return { text: 'A smart answer.', intent: 'smart', smart: true };
    if (/broken key/.test(q)) return { text: 'Local answer.\n(Smart mode is unavailable: Groq refused this key.)', intent: 'status', smartError: 'Groq refused this key' };
    return { text: 'The brain says hi.', intent: 'chat' };
  },
  briefing: async () => ({ text: 'Good evening. All five accounts are flat.', speak: 'All flat.', intent: 'briefing' }),
  suggestions: () => ['Is everything OK?', 'Open Zenith', 'Good morning', 'Brief me', 'How are the bots?'],
  get smart() { return smartState; },
  setSmart: (x) => { if (x.key) smartState = { ...smartState, hasKey: true, provider: /^AIza/.test(x.key) ? 'gemini' : 'groq' }; if (typeof x.on === 'boolean') smartState.on = x.on; smartState.active = smartState.on && smartState.hasKey; return smartState; },
  testKey: async (x) => (/bad/.test(x.key || '') ? { ok: false, provider: 'groq', error: 'Groq refused this key: copy it again' } : { ok: true, provider: 'groq', ms: 420 }),
  forgetKey: () => { smartState = { ...smartState, hasKey: false, on: false, active: false }; return smartState; },
}) };
const stubAssistant = { createAssistant: () => ({ handle: () => null }) };
const stubTools = { createTools: () => ({ run: () => null }) };
const mods = { data: stubData, answers: stubAnswers, biz: stubBiz, brain: stubBrain, assistant: stubAssistant, tools: stubTools, connect: null, fixit: null };

// a. the order
const J = C.createJarvis({ mods });
await J.ready;
check('a. every module handed in: the brain is up', J.status().brain === 'brain', J.status());
let r = await J.ask('how are my accounts');
check("a. the dashboards' own answer first (answers.js), with only this site's links", r.src === 'answers' && /51,456/.test(r.text) && r.links.length === 1 && /mffu\.html$/.test(r.links[0].href) && !calls.some((c) => c.startsWith('brain:')), r);
calls.length = 0;
r = await J.ask('when is my first payout');
check('a. a business question: biz.js answers ($ first), with the page the number comes from', r.src === 'biz' && /6 days/.test(r.text) && r.say === 'About six days.' && r.links.length === 1 && /payouts\.html$/.test(r.links[0].href) && calls.includes('refresh'), { r, calls });
calls.length = 0;
r = await J.ask('is atlas ok on zenith');
check('a. the brain: an app it wants becomes an "Open Trading" link (the current page, never the old Zenith root)', r.src === 'brain' && r.links.length === 1 && /renaissance\/trading\.html$/.test(r.links[0].href) && r.links[0].label === 'Trading', r);
r = await J.ask('open the planner');
check('a. "open X": the link to the current page (answers.js nav), no jump', r.src === 'answers' && r.intent === 'nav' && /planner\.html$/.test(r.links[0].href), r);
calls.length = 0;
r = await J.ask('my calendar this week');
check('a. "no data here" (answers.js nodata) lets the brain try; the brain\'s "pardon me" then keeps the dashboards\' line', r.src === 'search' || (r.src === 'answers' && /No calendar/.test(r.text)), { r, calls });
WITS.note('my calendar this week', { ...r });          // the page tells the wit what somebody else answered (renaissance/os/jarvis-plus.js), so nothing is open any more
r = await J.ask('a mystery question');
// 2027-01-01: the one fixed "not in your files" became many honest lines (wit/, today's brief), so what counts is that he says no, names no figure and gives the page
check('a. the brain\'s "pardon me" = an honest no and the closest page as a link, never a dump of hits (12-25)', r.src === 'search' && r.text.length > 40 && !/\d/.test(r.text) && /The closest page is below\.$/.test(r.text) && !/Closest matches/.test(r.text) && r.links.length === 1, r);
check('a. a question nobody can answer never gets "Good answer" (01-01)', !/^Good answer|I will remember it/.test(r.text), r);
r = await J.ask('what did we test about vwap');
check('a. no key: a research question gets the research hits (even with no page link), not the "connect the AI" line', r.src === 'search' && /VWAP/.test(r.text), r);
r = await J.ask('blorp zzz qqq');
check('a. no key and nothing found: the brain\'s own honest no, no figure, and the web as the way on (until 12-31: "that takes the smart brain", taken away on purpose)', r.src === 'brain' && r.intent === 'no_answer' && r.text.length > 20 && !/\d/.test(r.text) && (r.sources || []).some((s) => /^https:\/\/www\.google\.com\/search\?q=/.test(s.url)), r);
r = await J.ask('javascript link please');
check('a. a link that is not this site (javascript:, another host) is never shown', r.links.length === 0, r);
r = await J.ask('');
check('a. an empty question: a short how-to, no module asked', /Ask me anything/.test(r.text), r);

// b. smart mode through the chain
r = await J.ask('give me a smart answer');
check('b. a smart answer is marked smart', r.smart === true && r.smartError === '', r);
r = await J.ask('broken key test');
check('b. a refused key: the local answer + the reason, and the status line carries it', r.smartError === 'Groq refused this key' && J.status().error === 'Groq refused this key', { r, st: J.status() });
let t = await J.testKey({ key: 'gsk_bad' });
check('b. testKey passes the brain\'s verdict through (a refused key says so)', t.ok === false && /refused/.test(t.error), t);
t = await J.testKey({ key: 'gsk_good' });
check('b. testKey ok', t.ok === true && t.provider === 'groq', t);
let s = J.setSmart({ key: 'gsk_good', on: true });
check('b. setSmart: the key kept (by the brain), smart mode on, the old error cleared', s.smart.active === true && s.smart.provider === 'groq' && s.error === '', s);
const W = (q) => C.wantsBrain(q);
const openQs = ['what do you think I should focus on this week', 'Why no trade?', 'What should I do now?', 'how can I make more money with the agency',
  'help me fix the PC', 'should I take the ATLAS payout now', 'give me some ideas for the agency', 'what is the best way to grow the business this month'];
const numQs = ['how are my accounts', 'How close is ATLAS to payout?', 'any trades today', "what's on this week", 'room left on zlarior', 'open the planner', 'payout'];
check('b. an open question (advice, a why, a fix) is told apart from a number question', openQs.every(W) && !numQs.some(W),
  { open: openQs.filter((q) => !W(q)), num: numQs.filter(W) });
calls.length = 0;
r = await J.ask('what do you think about my accounts');
check('b. smart mode on + an open question: the brain hears it first (not the dashboards\' accounts line)', r.src === 'brain' && calls.filter((c) => c !== 'refresh')[0] === 'brain:what do you think about my accounts', { r, calls });
calls.length = 0;
r = await J.ask('how are my accounts');
check('b. smart mode on + a number question: still the dashboards\' exact answer', r.src === 'answers' && /51,456/.test(r.text) && !calls.some((c) => c.startsWith('brain:')), { r, calls });
r = await J.ask('why is this a mystery');
check('b. smart first, but the brain\'s "pardon me" falls through to the dashboards\' search', r.src === 'search', r);
s = J.forgetKey();
check('b. forgetKey: no key, smart mode off', s.smart.hasKey === false && s.smart.active === false, s);

// c. briefing + suggestions
r = await J.briefing();
check('c. "Brief me" = the brain\'s briefing', r.src === 'brain' && /five accounts/.test(r.text), r);
const sg = J.suggestions();
check('c. the chips: "Brief me" first, no "Open <old app>" chip, no duplicate, at most 6', sg[0] === 'Brief me' && !sg.some((x) => /^open\b/i.test(x)) && new Set(sg).size === sg.length && sg.length <= 6 && sg.includes('Is everything OK?'), sg);

// d. every module optional
const J2 = C.createJarvis({ mods: { data: null, answers: stubAnswers, biz: null, brain: null, assistant: null, tools: null, connect: null, fixit: null } });
await J2.ready;
r = await J2.ask('a mystery question');
check('d. no brain (it did not load): the dashboards\' search still answers, the status says so', J2.status().brain === 'answers' && r.src === 'search', { r, st: J2.status() });
const J3 = C.createJarvis({ mods: { data: null, answers: null, biz: null, brain: null, assistant: null, tools: null, connect: null, fixit: null }, storage: { getItem: () => JSON.stringify({ on: true, provider: 'gemini', keys: { gemini: 'AIza-x' } }) } });
await J3.ready;
r = await J3.ask('anything');
check('d. nothing loaded: an honest offline line, never a crash; the saved key is still read for the status line', J3.status().brain === 'offline' && r.src === 'offline' && /cannot reach/.test(r.text) && J3.status().smart.active === true && J3.status().smart.provider === 'gemini', { r, st: J3.status() });
const slow = { ...stubBrain, createBrain: () => ({ ...stubBrain.createBrain(), ask: () => { throw new Error('boom'); } }) };
const J4 = C.createJarvis({ mods: { ...mods, brain: slow } });
await J4.ready;
r = await J4.ask('a brain question');
check('d. a brain that throws: the chain still answers (never a crash)', typeof r.text === 'string' && r.text.length > 0, r);

// e. the real modules (the same files the page loads) load in node and answer a local question
const J5 = C.createJarvis();
await J5.ready;
check('e. the real modules all load (data, answers, biz, brain, assistant, tools)', J5.status().brain === 'brain', J5.status());
r = await J5.ask('what is 12 times 7');
check('e. the real brain answers a local question (the assistant\'s maths: no key, no network)', /84/.test(r.text) && r.src === 'brain', r);
r = await J5.ask('open the planner');
check('e. the real answers.js: "open the planner" -> the current Planner page', /renaissance\/planner\.html(#\w+)?$/.test((r.links[0] || {}).href || ''), r);
check('e. the real connect.js (Phase 2) and fixit.js (Phase 3) load too', !!J5.connect && typeof J5.connect.ask === 'function' && !!J5.fixit && typeof J5.fixit.diagnose === 'function', { c: !!J5.connect, f: !!J5.fixit });

// i. Phase 2 + 3 (owner 12-20 "Start phase 2 finish Jarvis"): fix-it mode first, then the new parts (each with where its numbers came from);
//    Personal + Google answers stay on this phone (never the AI); smart mode's facts carry the new parts (never Personal)
const stubConnect = { match: () => null, createConnect: () => ({
  match: (q) => (/gamma/.test(q) ? 'c_gamma' : /shift/.test(q) ? 'c_work' : /bell card/.test(q) ? 'c_bell' : null),
  ask: async (q) => {
    calls.push('connect:' + q);
    if (/gamma/.test(q)) return { text: 'Gamma flip at 21,400.', say: 'Gamma flips at twenty-one four hundred.', intent: 'c_gamma', from: 'Gamma field · 2 h ago', private: false, links: [] };
    if (/shift/.test(q)) return { text: 'Your next shift is Mon 9 AM.', intent: 'c_work', from: 'Personal · this phone', private: true };
    return { text: 'No bell card yet.', intent: 'c_bell', nodata: true, from: 'Before the bell · missing' };
  },
  facts: async (o) => 'Gamma field (2 h ago): flip 21,400.' + (o && o.personal ? ' Personal: shift Mon 9 AM.' : ''),
}) };
const stubFixit = { createFixit: () => ({
  match: (q) => /^why .*(trading|trade)/.test(q),
  diagnose: async (q) => (/nochecks/.test(q)
    ? { text: 'I cannot run the bot checks right now.', intent: 'fixit', from: 'no checks ran', findings: [{ code: 'no_checks', level: 'warn', who: 'JARVIS', text: 'The bot light did not load.', fix: '' }], request: null }
    : { text: 'The Rapids are armed but NinjaTrader does not list them.', intent: 'fixit', from: 'PC report 3 min ago · same checks as the bot light',
      findings: [{ code: 'nt_missing', level: 'bad', who: 'Rapid EOD 25K', text: 'Not in NinjaTrader.', fix: 'In NinjaTrader: connect the Rapid login.' }, { code: 'pc_ok', level: 'ok', who: 'PC', text: 'Heard on time.', fix: '' }],
      request: { text: 'JARVIS fix request: Rapid EOD 25K not in NinjaTrader.', codes: ['nt_missing', 'bad code!'] } }),
  send: async () => ({ ok: true }), sentToday: () => ({ n: 0, left: 5, max: 5, last: null }),
}) };
const J7 = C.createJarvis({ mods: { ...mods, connect: stubConnect, fixit: stubFixit } });
await J7.ready;
r = await J7.ask("why aren't the rapids trading");
check('i. fix-it first: the findings, the request Claude gets, where it came from', r.src === 'fixit' && r.findings.length === 2 && r.findings[0].code === 'nt_missing' && r.request && r.request.codes[0] === 'nt_missing' && /bot light/.test(r.from) && J7.fixit && typeof J7.fixit.send === 'function', r);
calls.length = 0;
r = await J7.ask('why not trading nochecks');
check('i. no check could run (the bot light did not load): the order below answers, never a dead end', r.src === 'brain' && calls.includes('brain:why not trading nochecks'), { r, calls });
r = await J7.ask('what is the gamma flip');
check('i. a new part (a data hub): connect answers, with where its numbers came from', r.src === 'connect' && /21,400/.test(r.text) && r.from === 'Gamma field · 2 h ago' && r.private === false && /twenty-one/.test(r.say), r);
r = await J7.ask('when is my next shift');
check('i. Personal: answered on this phone and marked private (no "Think deeper", never the AI)', r.src === 'connect' && r.private === true && /Mon 9 AM/.test(r.text), r);
calls.length = 0;
r = await J7.ask('bell card today');
check('i. a new part with no file yet: "no data" lets the others answer (the brain here)', r.src === 'brain' && calls.includes('connect:bell card today'), { r, calls });
smartState = { ...smartState, on: true, hasKey: true, active: true };
calls.length = 0;
r = await J7.ask('should i swap my next shift');
check('i. smart mode on + a Personal open question: answered here, the AI never hears it', r.src === 'connect' && r.private === true && !calls.some((c) => c.startsWith('brain:')), { r, calls });
calls.length = 0;
r = await J7.ask('what do you think about the gamma flip');
const f7 = J7.facts();
check("i. smart mode on + an open question on a new part: the AI first, the new parts in its facts (never Personal)", r.src === 'brain' && calls[calls.length - 1] === 'brain:what do you think about the gamma flip'
  && f7 && /21,400/.test(f7.olympus_more || '') && !/Personal/.test(f7.olympus_more || ''), { r, calls, more: f7 && f7.olympus_more });
smartState = { ...smartState, on: false, active: false };
check('i. the chain never sends a private answer to the AI: PRIVATE_C names Personal + Google', ['c_gcal', 'c_gmail', 'c_work', 'c_bills', 'c_dates', 'c_personal'].every((x) => C.PRIVATE_C.test(x)) && !C.PRIVATE_C.test('c_gamma') && !C.PRIVATE_C.test('c_clock'));

// g. the Planner TAB's day for the brain (renaissance/plancore.js todaySummary): his real tasks and events, not "I cannot see your Planner"
const PC = await import(pathToFileURL(path.join(WEB, 'renaissance', 'plancore.js')).href);
const nyToday = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
const store = (o) => ({ getItem: (k) => (k in o ? o[k] : null) });
const tabStore = store({ 'ren.planner.tasks': JSON.stringify([{ text: 'Call the MFFU desk about the Rapids', due: nyToday, status: 'today' }, { text: 'Old done task', done: true, due: nyToday }]),
  'ren.planner.v2': JSON.stringify({ events: [{ title: 'Dentist', day: nyToday, start: '', end: '' }] }) });
const day = C.plannerFromTab(PC, tabStore);
check('g. the Planner tab\'s day: today\'s open task and his all-day event, the done one left out', day && day.day === nyToday && day.source === 'planner-tab'
  && day.tasks.map((t) => t.title).join('|') === 'Call the MFFU desk about the Rapids' && day.ev.some((e) => e.title === 'Dentist' && e.allDay), day);
check('g. never used on this phone (no keys) = no day (the brain says so), junk = no day, never a throw',
  C.plannerFromTab(PC, store({})) === null && C.plannerFromTab(PC, store({ 'ren.planner.tasks': '{bad json' })) === null && C.plannerFromTab(null, tabStore) === null);
const J6 = C.createJarvis({ storage: tabStore });
await J6.ready;
const f6 = J6.facts();
check('g. the brain\'s facts carry the Planner tab\'s day when the Planner wrote no summary of today', f6 && f6.planner && f6.planner.source === 'planner-tab' && f6.planner.tasks.length === 1, f6 && f6.planner);
r = await J6.ask("what's on today");
check("g. \"what's on today\" through the chain names the tab's task (no 'cannot see your Planner')", !/cannot see your Planner/i.test(r.text), r);

// f. static: the page's answers.js tag = the chain's (one copy of the module on the page), no outside host but the free key pages
const src = fs.readFileSync(path.join(WEB, 'jarvis', 'chain.js'), 'utf8');
const more = fs.readFileSync(path.join(WEB, 'renaissance', 'more.html'), 'utf8');
const tagPage = (more.match(/\.\.\/jarvis\/answers\.js\?v=([\w.-]+)/) || [])[1], tagChain = (C.PATHS.answers.match(/\?v=([\w.-]+)/) || [])[1];
check('f. the page and the chain load the same answers.js (one window.JARVIS_ANSWERS)', tagPage && tagPage === tagChain, { tagPage, tagChain });
const hosts = [...new Set((src.match(/https:\/\/[a-z0-9.-]+/g) || []))].sort();
check('f. the chain names no outside host but the free key pages (Groq, Gemini, OpenRouter)', hosts.join(' ') === 'https://aistudio.google.com https://console.groq.com https://openrouter.ai', hosts);
check('f. read only: no order / arm / innerHTML words in the chain', !/innerHTML|placeOrder|\barm\(|\/api\/(arm|order)/.test(src));
check('f. the page loads the chain and its key field is a password field with nothing in it', /import\("\.\.\/jarvis\/chain\.js\?v=\d+"\)/.test(more) && /<input id="bkey" type="password"[^>]*>/.test(more) && !/<input id="bkey"[^>]*value=/.test(more));

// h. 12-19: the bot server up with NinjaTrader closed is never 'LIVE' (the HUD tile, the greeting, the headline Brief me reads)
const RL = await import(pathToFileURL(path.join(WEB, 'renaissance', 'ren-live.js')).href);
const HUD = await import(pathToFileURL(path.join(WEB, 'jarvis', 'hud.js')).href);
const NOW = 1798000000;
const world = (rep) => RL.model({ home: {}, lite: { t: NOW - 60, pc: { running: true }, reporter: { t: NOW - 60, server: true, ...rep }, ar: { lit: [1, 1], atlas: [1, 1] } }, money: null, dec: null, news: null, off: { days: [] }, board: null, bars: [], feedOk: true }, NOW);
const shut = world({ nt: false, market_open: false, problems: ['nt_down'] }), hs = HUD.dataOf(shut), bs = hs.arcs.find((a) => a.k === 'b');
check('h. NinjaTrader closed, market shut: HUD "NT CLOSED" in grey, greeting and headline say no trades, never "live"', bs.big === 'NT CLOSED' && bs.tone === 'off' && /NinjaTrader is closed/.test(hs.boot) && /NinjaTrader is closed/.test(shut.headline) && !/live/i.test(shut.headline + hs.boot) && shut.pc.label === 'NinjaTrader closed', { bs, boot: hs.boot, head: shut.headline });
const open = world({ nt: false, market_open: true, problems: ['nt_down'] }), bo = HUD.dataOf(open).arcs.find((a) => a.k === 'b');
check('h. NinjaTrader closed, market open: the tile is red and the headline says the bots cannot trade', bo.big === 'NT CLOSED' && bo.tone === 'bad' && /cannot trade/.test(open.headline), { bo, head: open.headline });
const fine = world({ nt: true, market_open: true, problems: [] }), hf = HUD.dataOf(fine), bf = hf.arcs.find((a) => a.k === 'b');
check('h. NinjaTrader open: unchanged ("LIVE", "Bots are live and flat.", "All systems online.")', bf.big === 'LIVE' && bf.tone === 'ok' && fine.headline.startsWith('Bots are live and flat.') && /All systems online\.$/.test(hf.boot), { bf, head: fine.headline, boot: hf.boot });

// i. 12-24: with the PC silent, its last 'entry window open until ...' is old news: the HUD never says WINDOW OPEN from it
const lit = { waiting: 'x', window: { open: true, text: 'entry window open until 13:00 ET' } };
const wide = (age) => RL.model({ home: {}, lite: { t: NOW - age, pc: { running: true }, board: { lit }, reporter: { t: NOW - age, server: true, nt: true, market_open: true, problems: [] }, ar: { lit: [1, 1], atlas: [1, 1] } }, money: null, dec: null, news: null, off: { days: [] }, board: null, bars: [], feedOk: true }, NOW);
const near = HUD.dataOf(wide(60)).arcs.find((a) => a.k === 'n'), far = HUD.dataOf(wide(13 * 3600)).arcs.find((a) => a.k === 'n');
check('i. a fresh report shows its open window; a 13 h old one never does', near.label === 'WINDOW OPEN' && far.label === 'NEXT' && !/open until/.test(far.sub), { near, far });

// j. 12-26: "when do i have to start the bot" was answered "Off, by your choice": the keep-alive deadline, in his words, and nothing else
const NW = await import(pathToFileURL(path.join(WEB, 'jarvis', 'now.js')).href);
const kinds = { 'when do i have to start the bot': 'when', 'when does the bot need to be on monday': 'when', 'when should i start the bot': 'when', 'what happens if i miss monday': 'miss', 'what if i forget to start the bot': 'miss',
  'which accounts are at risk monday': 'risk', 'do i need to turn the pc on this weekend': 'before', 'how long do i leave the pc on': 'stay', 'when can i turn the pc off': 'stay',
  'when did the bot start': '', 'how do i start the bot': '', 'start the bot': '', 'when does trading come back': '', 'is the bot on': '', 'what happens if i miss a stop': '', 'when does the bot stop trading': '', 'do i have work monday': '', 'which account is closest to blowing up': '', 'what happens if i miss a payment': '' };
const off = Object.keys(kinds).filter((q) => NW.dueKind(q) !== kinds[q]).map((q) => [q, NW.dueKind(q)]);
check('j. the keep-alive deadline is found in every wording and takes no other question', !off.length, off);
const FILES = { 'business/goals.json': { updated: '2026-12-26', week: [{ date: '2026-12-28', what: 'Monday, by 2:45 PM ET (before 3:15 PM ET is the last moment that can still work): double-click START_BOT.bat on the PC and follow its window', why: 'MFFU can close an account after 7 days without a trade.' },
    { date: '2026-12-31', what: 'Leave the PC and bot on until Thursday 4 PM ET', why: "Monday's trades start a new 7 days." }], hold: { until: '2027-01-05' } }, 'pc_off.json': { days: ['2026-12-26', '2026-12-27'] },
  'nq/week_review.json': { weeks: [{ clock: [{ name: 'ATLAS 25K', last_fill: '2026-12-21', hard: '2026-12-28' }, { name: 'Rapid EOD 25K', last_fill: '2026-12-21', hard: '2026-12-28' }, { name: 'rapid2', last_fill: '2026-12-22', hard: '2026-12-29' }] }] } };
const N1 = (day, files) => NW.createNow({ get: async (p) => (files || FILES)[p] || null, live: async () => null, now: () => Date.parse(day + 'T17:00:00Z'), storage: { getItem: () => null } });
const say = async (q, day, files) => ((await N1(day || '2026-12-26', files).ask(q)) || {}).text || '';
const w1 = await say('when do i have to start the bot'), w2 = await say('do i need to turn the pc on this weekend'), w3 = await say('what happens if i miss monday'), w4 = await say('how long do i leave the pc on');
check('j. it names the day, the hour, only the accounts due that day, and no click of his', /^Mon Dec 28, by 2:45 PM ET; 3:15 PM ET is the last moment that can still work\.\n2 accounts need a trade by Mon Dec 28: ATLAS 25K and Rapid EOD 25K\. Last day Tue Dec 29: Rapid EOD 25K #2\./.test(w1) && /^No, not before Mon Dec 28\./.test(w2) && /^MFFU can close ATLAS 25K and Rapid EOD 25K\./.test(w3) && /^Leave the PC and bot on until Thursday 4 PM ET\./.test(w4)
  && ![w1, w2, w3, w4].some((t) => /START_BOT|phrase|double-click|rapid2|\barm\b/i.test(t)), [w1, w2, w3, w4]);
check('j. after the deadlines, or with no clock on file, it says nothing (the order below answers)', !(await say('when do i have to start the bot', '2027-01-02')) && !(await say('when do i have to start the bot', '2026-12-26', {})));
const k7 = RL.model({ home: {}, lite: null, money: null, dec: null, news: null, off: { days: [] }, board: null, bars: [], feedOk: true, review: FILES['nq/week_review.json'], now: Date.parse('2026-12-26T17:00:00Z') }).k7;
check('j. the live model names who is due first, in words', !k7 || (k7.dueNames.join() === 'ATLAS 25K,Rapid EOD 25K' && k7.names.includes('Rapid EOD 25K #2')), k7);

// k. 12-26: "what do i owe in taxes" read his private bills out; it is the tax rule's question
const CN = await import(pathToFileURL(path.join(WEB, 'jarvis', 'connect.js')).href);
if (typeof CN.match === 'function') check('k. owing taxes is not the bills; owing is', CN.match('what do i owe in taxes') !== 'c_bills' && CN.match('what do i owe') === 'c_bills', [CN.match('what do i owe in taxes'), CN.match('what do i owe')]);

// l. 12-28: "is the pc on / when is it back / is NinjaTrader open" belong to the machine itself, not to the pause, a to-do or the Planner; the deadline keeps its own questions
const AN = await import(pathToFileURL(path.join(WEB, 'jarvis', 'answers.js')).href);
const mine = ['is the pc on', 'is my computer on', 'when is the pc back', 'when will the pc be back on', 'why is the pc off', 'is ninjatrader open', 'is ninjatrader running', 'whats wrong with the pc'],
  not = ['do i need to turn the pc on this weekend', 'how long do i leave the pc on', 'when can i turn the pc off', 'when does trading come back', 'is the bot on', 'why are the bots off', 'how much disk is left on the pc', 'when did the pc last report'];
const wrongPc = mine.filter((q) => AN.match(q) !== 'pcstate').concat(not.filter((q) => AN.match(q) === 'pcstate'));
check('l. the PC questions go to the PC answer, the deadline and pause questions do not', !wrongPc.length, wrongPc);

const ok = results.filter(Boolean).length;
console.log(`\n${ok}/${results.length} passed`);
process.exit(ok === results.length ? 0 : 1);
