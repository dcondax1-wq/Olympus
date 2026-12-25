// JARVIS's smart chain for the JARVIS tab (renaissance/more.html). Owner 2026-12-19: "I want jarvis back. Our smart jarvis we had. That's
// connected to everything on olympus, our bots, planner, data to the point it's a smart AI and can answer / assist with any fixes, or needs."
// The old JARVIS hub's order (jarvis/index.html think()), now on the current page:
//   0. now.js      (12-25) the questions he asks most, from the site's published files when the PC is off or quiet; safe() = no answer of ANY
//                  engine ever tells him to arm, type the live phrase, change sizing or place an order ("Ask Claude for the next click.")
//   1. answers.js  the dashboards' own answers: the exact number + an "Open <page>" link. r.nodata (no file here) lets 2 and 3 try first.
//   2. biz.js      the business answers from the real feeds: $ first, the source and its age.
//   3. brain.js    every feed through data.js getFacts() (the PC report, the Planner, Kalshi, the MFFU rules), the personal assistant
//                  (assistant.js: facts, reminders, to-dos), the tools (tools.js: weather, Wikipedia, units), and SMART MODE: the owner's
//                  OWN key (localStorage 'jarvis.smart', this phone only, sent only to that provider; Groq and Gemini are free).
//   unsure = the closest pages from the search index (answers.js).
// Read only: nothing here arms, sizes, places or cancels an order. A reply that wants an app (reply.open) gets an "Open <page>" link to the
// CURRENT page (answers.js PAGES), never a jump and never an old screen.
//   createJarvis(opts?) -> J            the page's one J is window.JARVIS_SMART; the 'jarvis:smart' event says it is there
//   J.ready -> Promise<J>               every module tried (each one optional: a missing one = the others answer)
//   J.ask(text, { voice }) -> Promise<{ text, say, links: [{ href, label }], intent, src, smart, smartError, control }>
//   J.briefing() -> Promise<reply>      J.suggestions() -> [string]      J.status() -> { brain, smart: { on, provider, model, hasKey, active } }
//   J.setSmart({ key, provider?, on? }) -> status   J.testKey({ key, provider? }) -> Promise<{ ok, provider, ms, error? }>   J.forgetKey()
//   opts.mods = { data, answers, biz, brain, assistant, tools }: modules handed in (node tests); a key set to null = that module is absent
// Plain ES2020 (Safari 15+), no lookbehind. tests/test_jarvis_chain.mjs runs it in node.

import { safe } from './now.js?v=1';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const str = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u0008\u000b-\u001f]/g, ' ').replace(/[ \t]+/g, ' ').trim().slice(0, n || 2000);
const within = (p, ms) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((ok) => setTimeout(() => ok(null), ms))]);

// the modules, at the same addresses as the old hub's (one copy of each in the phone's cache)
export const PATHS = { data: './data.js', answers: './answers.js?v=15', biz: './biz.js?v=b18', brain: './brain.js', assistant: './assistant.js', tools: './tools.js',
  plancore: '../renaissance/plancore.js', connect: './connect.js?v=7', fixit: './fixit.js?v=9', now: './now.js?v=1' };
const OK = {
  plancore: (m) => typeof m.todaySummary === 'function' && typeof m.normTasks === 'function',
  data: (m) => typeof m.getFacts === 'function' && typeof m.refresh === 'function',
  answers: (m) => typeof m.createAnswers === 'function',
  biz: (m) => typeof m.ask === 'function' && typeof m.match === 'function',
  brain: (m) => typeof m.createBrain === 'function',
  assistant: (m) => typeof m.createAssistant === 'function',
  tools: (m) => typeof m.createTools === 'function',
  connect: (m) => typeof m.createConnect === 'function',          // Phase 2: the new parts (hubs, spiders, bell, 7-day clocks, money plan, Personal, Google)
  now: (m) => typeof m.createNow === 'function' && typeof m.match === 'function',
  fixit: (m) => typeof m.createFixit === 'function',              // Phase 3: fix-it mode (the bot light's checks, the fix, a request to Claude)
};
// the new parts' answers that stay on this phone (Personal, Google): never sent to smart mode, never in the AI's facts
export const PRIVATE_C = /^c_(gcal|gmail|work|bills|dates|personal)$/;
const NAMES = Object.keys(PATHS);
// where a dashboards answer came from (12-25: every answer names its source on the card)
export const FROM = { acct: 'The PC report', bots: 'The PC report', pc: 'The PC report', home: 'The PC report', rules: 'MFFU rules on file', plan: 'Your Planner and the news calendar', nq: 'The news calendar and market hours',
  money: 'Money page', tax: 'Money rules on file', agency: 'Agency files', kalshi: 'The Kalshi card' };
/** the age note or the source line at the end of a text belongs in the card's source line -> [text, from] */
export function splitSource(text, from) {
  let t = String(text || ''), f = String(from || '');
  t = t.replace(/\s*\(PC report ([^():]+)(?:: may be old)?\)/g, (_, a) => { f = `The PC's last report, ${a.trim()}`; return ''; });
  const m = /\n\s*(?:Source: |From )([^\n]+?)\.?\s*$/.exec(t);
  if (m && t.slice(0, m.index).trim()) { if (!f) f = m[1]; t = t.slice(0, m.index); }
  return [t.trim(), f.trim()];
}
// a module whose download failed is tried once more after a moment, under a new address (a browser keeps a failed import for the old one)
function load(name) {
  const path = PATHS[name], ok = OK[name];
  const take = (m) => { if (!m || !ok(m)) throw new Error(name); return m; };
  return import(path).then(take)
    .catch(() => new Promise((r) => setTimeout(r, 700)).then(() => import(path + (path.indexOf('?') >= 0 ? '&' : '?') + 'retry=1')).then(take))
    .catch(() => null);
}

// the brain's app ids (apps.js) -> the current page (answers.js PAGES ids); anything else = no link
export const OPEN = {
  home: 'home', zenith: 'trading', trading: 'trading', nq: 'trading', atlas: 'trading', board: 'bots', planner: 'planner', kalshi: 'kalshi',
  kalshicity: 'kalshi', ledger: 'ledger', journal: 'journal', agency: 'agency', mercury: 'agency', business: 'money', mint: 'money', plutus: 'money',
  settings: 'settings', datacity: 'cities', cities: 'cities', oracle: 'oracle',
};
// biz.js answers (reply.intent 'biz_<id>') -> the page the number comes from
export const BIZ = {
  accounts: 'mffu', intrade: 'trading', room: 'mffu', payout: 'payouts', payoutnow: 'payouts', bots: 'trading', news: 'market', steps: 'planner',
  kalshi: 'kalshi', pc: 'bots', decide: 'decide', taxes: 'ledger', review: 'journal', month: 'money', pass: 'mffu', edge: 'trading', window: 'trading',
};
const FALLBACK_INTENTS = ['fallback', 'assistant_offline'];
// an open question (advice, a plan, a why, a fix): with the AI brain on, the brain hears it FIRST (its own rules still answer what they own;
// the model gets every feed's facts). A plain number question ("how are my accounts", "ATLAS payout") keeps the dashboards' exact answer.
export const OPEN_RX = /^(what do you think|what would you|what should (i|we)|should (i|we)|how (can|could|do|should|would) (i|we)|help me|can you help|give me (some |a )?(ideas?|advice|tips|plan|rundown)|explain|why\b|write\b|draft\b|brainstorm|teach me|tell me (about|how|why)|compare|summari[sz]e|any (ideas|advice|tips)|is it (worth|smart|a good idea)|what if\b|walk me through)/;
export const ADVICE_RX = /\b(advice|recommend|suggest|ideas?|strateg(y|ies)|improve|grow|focus on|priorit(y|ies|ize|ise)|fix|debug|troubleshoot|best way|opinion|plan for)\b/;
export function wantsBrain(q) {
  const x = String(q || '').toLowerCase().replace(/[’']/g, "'").trim();
  return OPEN_RX.test(x) || (x.split(/\s+/).length >= 7 && ADVICE_RX.test(x));
}
const SITE = (() => { try { return new URL('../', import.meta.url).href; } catch (_) { return '/'; } })();
// a link the page may show: this site only (the page's origin; in node tests, the site folder), never javascript: or another site
const okLink = (u) => {
  try {
    const x = new URL(u, SITE);
    return typeof location === 'undefined' ? x.href.indexOf(SITE) === 0 : /^https?:$/.test(x.protocol) && x.origin === location.origin;
  } catch (_) { return false; }
};
// what is saved on this phone, read without the brain (the status line before the brain loaded)
const SMART_KEY = 'jarvis.smart';
function savedSmart(storage) {
  try {
    const st = storage || (typeof localStorage !== 'undefined' ? localStorage : null), v = st ? JSON.parse(st.getItem(SMART_KEY) || 'null') : null;
    if (!isObj(v)) return { on: false, provider: 'groq', hasKey: false, active: false };
    const p = typeof v.provider === 'string' ? v.provider : 'groq', keys = isObj(v.keys) ? v.keys : {}, has = typeof keys[p] === 'string' && !!keys[p].trim();
    return { on: v.on === true, provider: p, hasKey: has, active: v.on === true && has };
  } catch (_) { return { on: false, provider: 'groq', hasKey: false, active: false }; }
}
// THE PLANNER TAB's day for the brain (12-19): data.js reads the Planner's summary of today ('planner.today.v1', written when the Planner tab
// opens) else the OLD planner's keys. When that summary is missing or not today's, today is computed here the Planner tab's own way
// (renaissance/plancore.js todaySummary over 'ren.planner.tasks' + 'ren.planner.v2', read only), in data.js's shape, so "Brief me" and
// "what's on today" name his real tasks and events instead of "I cannot see your Planner".
export function plannerFromTab(PC, storage, nowMs) {
  try {
    if (!PC || typeof PC.todaySummary !== 'function' || typeof PC.normTasks !== 'function' || typeof PC.normState !== 'function') return null;
    const st = storage || (typeof localStorage !== 'undefined' ? localStorage : null);
    if (!st) return null;
    const read = (k) => { try { const v = st.getItem(k); return v ? JSON.parse(v) : null; } catch (_) { return null; } };
    const list = read(PC.TASKS_KEY || 'ren.planner.tasks'), raw = read(PC.KEY || 'ren.planner.v2');
    if (!Array.isArray(list) && !isObj(raw)) return null;                 // the Planner tab was never used on this phone
    const t = PC.todaySummary(PC.normTasks(Array.isArray(list) ? list : []), PC.normState(raw), Number.isFinite(nowMs) ? nowMs : Date.now());
    if (!isObj(t) || typeof t.day !== 'string') return null;
    const ev = (Array.isArray(t.events) ? t.events : []).filter((e) => isObj(e) && e.title).map((e) => ({ title: str(e.title, 120), start: str(e.start, 5), end: str(e.end, 5), allDay: !!e.allDay || !e.start }));
    const tasks = (Array.isArray(t.tasks) ? t.tasks : []).filter((x) => isObj(x) && x.title && !x.done).map((x) => ({ title: str(x.title, 200), due: str(x.due, 10), done: false }));
    const projects = (Array.isArray(t.projects) ? t.projects : []).filter((p) => isObj(p) && p.name);
    return { day: t.day, ev, tasks, projects, source: 'planner-tab' };
  } catch (_) { return null; }
}
// the free key pages (the "connect the brain" card links them)
export const KEY_PAGES = {
  groq: { name: 'Groq', url: 'https://console.groq.com/keys', hint: 'gsk_…', free: true },
  gemini: { name: 'Gemini', url: 'https://aistudio.google.com/apikey', hint: 'AIza…', free: true },
  openrouter: { name: 'OpenRouter', url: 'https://openrouter.ai/keys', hint: 'sk-or-…', free: true },
};

export function createJarvis(opts) {
  const o = isObj(opts) ? opts : {};
  const given = isObj(o.mods) ? o.mods : null;
  const get = (name) => (given && name in given ? Promise.resolve(given[name] && OK[name](given[name]) ? given[name] : null) : load(name));
  let D = null, A = null, AM = null, Biz = null, brain = null, bizDeps = null, state = 'loading', lastSmartError = '';
  let Now = null, Con = null, Fix = null, more = '', moreT = 0;               // connect.js, fixit.js; more = connect's facts block for the smart brain (no Personal)
  const pageLink = (id) => { const P = AM && isObj(AM.PAGES) ? AM.PAGES : null, p = P && Array.isArray(P[id]) ? P[id] : null; return p ? { href: SITE + p[0], label: str(p[1], 40) } : null; };
  // the PC's own feed (../pc_feed.js, loaded by the page's ren-live.js) before the first read, so data.js asks it first (2.5 s at most)
  const feedWait = (ms) => new Promise((ok) => {
    if (typeof document === 'undefined' || typeof globalThis === 'undefined' || globalThis.PC_FEED) { ok(); return; }
    const t0 = Date.now(), tick = () => { if (globalThis.PC_FEED || Date.now() - t0 > ms) ok(); else setTimeout(tick, 120); };
    tick();
  });
  let fresh = null;
  const refresh = (maxAge) => {
    if (!D) return Promise.resolve(null);
    if (!fresh) fresh = feedWait(2500).then(() => D.refresh({ maxAge })).catch(() => null).then((x) => { fresh = null; return x; });
    return fresh;
  };
  const geo = () => new Promise((ok, no) => {
    if (typeof navigator === 'undefined' || !navigator.geolocation) { no(new Error('no geolocation')); return; }
    navigator.geolocation.getCurrentPosition((p) => ok({ lat: p.coords.latitude, lon: p.coords.longitude }), no, { timeout: 8000, maximumAge: 30 * 60e3 });
  });
  const ready = Promise.all(NAMES.map(get)).then((ms) => {
    const m = {}; NAMES.forEach((n, i) => { m[n] = ms[i]; });
    D = m.data; AM = m.answers; Biz = m.biz;
    // the page's own answers engine as it was (its default Planner reader: the Planner tab's summary + its task list)
    try { A = AM ? AM.createAnswers() : null; } catch (_) { A = null; }
    // every feed (data.js), with the Planner TAB's day when data.js has no summary of today (plannerFromTab above)
    const facts = () => {
      const f = D.getFacts();
      try {
        if (isObj(f) && m.plancore && !(isObj(f.planner) && f.planner.source === 'planner.today.v1')) {
          const t = plannerFromTab(m.plancore, o.storage);
          if (t) f.planner = t;
        }
      } catch (_) { /* data.js's own day */ }
      if (isObj(f) && more) f.olympus_more = more;                // the new parts (sources + ages) for smart mode; Personal + Google never
      return f;
    };
    J.facts = D ? facts : null;
    if (D) bizDeps = { facts, refreshLive: D.refreshLive, refreshKalshi: D.refreshKalshi, kalshiView: D.kalshiView };
    try { Con = m.connect ? m.connect.createConnect(isObj(o.connectOpts) ? o.connectOpts : {}) : null; } catch (_) { Con = null; }
    try { Fix = m.fixit ? m.fixit.createFixit(isObj(o.fixitOpts) ? o.fixitOpts : {}) : null; } catch (_) { Fix = null; }
    try { Now = m.now ? m.now.createNow(isObj(o.nowOpts) ? o.nowOpts : {}) : null; } catch (_) { Now = null; }
    J.connect = Con; J.fixit = Fix; J.now = Now;
    if (Now && typeof document !== 'undefined') Promise.resolve(Now.chips()).then((c) => { calm = Array.isArray(c) ? c : []; if (calm.length) window.dispatchEvent(new Event('jarvis:chips')); }).catch(() => {});
    let assistant = null, tools = null;
    try { assistant = m.assistant ? m.assistant.createAssistant() : null; } catch (_) { assistant = null; }
    try { tools = m.tools ? m.tools.createTools({ geo }) : null; } catch (_) { tools = null; }
    if (m.brain && D) {
      const deps = { getFacts: facts, open: () => {}, now: () => new Date(), autoOpen: false };
      if (assistant) deps.assistant = assistant;
      if (tools) deps.tools = tools;
      if (isObj(o.brainOpts)) Object.assign(deps, o.brainOpts);
      try { const b = m.brain.createBrain(deps); if (b && typeof b.ask === 'function') brain = b; } catch (_) { brain = null; }
    }
    state = brain ? 'brain' : A || Biz ? 'answers' : 'offline';
    if (D && typeof document !== 'undefined') refresh(0);           // the page: today's numbers now (node tests: only when asked)
    if (typeof document !== 'undefined') warmMore();
    return J;
  });

  let calm = [];                                                  // now.js chips while the PC is off / trading is paused
  function norm(r, src) {
    let [text, from] = splitSource(str(safe(r && r.text), 2400), r && r.from);
    if (!from && src === 'answers') from = FROM[r && r.intentId] || '';
    if (!from && r && r.smart) from = 'The AI brain, not your files';
    else if (!from && src === 'brain' && r && r.intent === 'market') from = 'CME market hours and holidays';
    let links = [];
    const raw = r && Array.isArray(r.links) ? r.links : r && isObj(r.link) ? [r.link] : [];
    raw.forEach((l) => { if (isObj(l) && typeof l.href === 'string' && l.href) links.push({ href: l.href, label: str(l.label || 'page', 40) }); });
    if (!links.length && r && typeof r.open === 'string' && OPEN[r.open]) { const l = pageLink(OPEN[r.open]); if (l) links.push(l); }
    if (!links.length && src === 'biz' && r && typeof r.intent === 'string') { const k = r.intent.replace(/^biz_/, ''); const l = BIZ[k] ? pageLink(BIZ[k]) : null; if (l) links.push(l); }
    links = links.filter((l) => okLink(l.href)).slice(0, 3);
    if (r && r.smartError) lastSmartError = str(r.smartError, 160); else if (r && r.smart) lastSmartError = '';
    const findings = r && Array.isArray(r.findings) ? r.findings.filter(isObj).slice(0, 12)
      .map((x) => ({ code: str(x.code, 40), level: str(x.level, 8), who: str(x.who, 60), text: str(x.text, 400), fix: str(x.fix, 500) })) : [];
    const request = r && isObj(r.request) && typeof r.request.text === 'string' && r.request.text
      ? { text: str(r.request.text, 1500), codes: Array.isArray(r.request.codes) ? r.request.codes.map((c) => str(c, 40)).filter(Boolean).slice(0, 12) : [] } : null;
    return { text, say: str(safe((r && (r.say || r.speak)) || text), 900), links, intent: str(r && r.intent, 40) || src, src,
      smart: !!(r && r.smart), smartError: r && r.smartError ? str(r.smartError, 160) : '', control: r && typeof r.control === 'string' ? r.control : '',
      from: str(from, 160), private: !!(r && r.private), findings, request };
  }
  // connect's facts block (every new part, sources + ages, no Personal / Google) for smart mode: kept for 2 min, read again in the background
  function warmMore() {
    if (!Con || typeof Con.facts !== 'function' || Date.now() - moreT < 120e3) return Promise.resolve(more);
    moreT = Date.now();
    return within(Promise.resolve().then(() => Con.facts()), 8000).then((x) => { if (typeof x === 'string' && x) more = str(x, 5000); return more; });
  }
  const offline = () => norm({ text: 'I cannot reach my answers right now. Check the signal and ask again in a moment.', intent: 'offline' }, 'offline');
  const smartActive = () => { try { const s = brain && brain.smart; return !!(s && s.active); } catch (_) { return false; } };

  async function ask(text0, opt) {
    const text = str(text0, 600), voice = !!(isObj(opt) && opt.voice);
    if (!text) return norm({ text: 'Ask me anything: your accounts, the bots, payouts, the planner, the market or the agency.', intent: 'empty' }, 'empty');
    await within(ready, 6000);
    let noData = null, navA = null, fixLast = null;
    // 0. where he stands (now.js): his own numbers and dates, before anything that would guess; null = the order below
    try { if (Now && Now.match(text)) { const r = await within(Now.ask(text), 9000); if (r && r.text) return norm(r, 'now'); } } catch (_) { /* the order below answers */ }
    // 0a. fix-it mode (Phase 3): "why aren't the Rapids trading?" runs the bot light's own checks: the cause, the fix, the $ at stake, a request
    //     Claude can pick up. When no check could run (the bot light did not load) the order below answers and this is the last line.
    try {
      if (Fix && Fix.match(text)) {
        const r = await within(Fix.diagnose(text), 15e3);
        if (r && typeof r.text === 'string' && r.text) {
          const none = !Array.isArray(r.findings) || !r.findings.length || r.findings.every((x) => isObj(x) && x.code === 'no_checks');
          if (!none) return norm(r, 'fixit');
          fixLast = r;
        }
      }
    } catch (_) { /* the order below answers */ }
    // 0b. the new parts (Phase 2: hubs, spiders, bell, 7-day clocks, money plan, Personal, Google), each with where its numbers came from.
    //     Personal + Google stay on this phone: answered here, never smart mode.
    let cid = null;
    try { cid = Con ? Con.match(text) : null; } catch (_) { cid = null; }
    const conAsk = async () => {
      try {
        const r = await within(Con.ask(text), 12e3);
        if (r && typeof r.text === 'string' && r.text) { if (!r.nodata) return norm(Object.assign({}, r, { private: !!r.private || PRIVATE_C.test(cid) }), 'connect'); if (!noData) noData = r; }
      } catch (_) { /* the order below answers */ }
      return null;
    };
    if (cid && PRIVATE_C.test(cid)) { const r = await conAsk(); if (r) return r; }
    // 0. smart mode on + an open question (advice, a plan, a fix): the brain first; its "pardon me" falls through to the order below
    if (brain && smartActive() && wantsBrain(text) && !(cid && PRIVATE_C.test(cid))) {
      try {
        await within(Promise.all([refresh(50e3), warmMore()]), 4000);
        const r = await within(Promise.resolve().then(() => brain.ask(text, { voice })), 25e3);
        if (r && typeof r.text === 'string' && r.text && FALLBACK_INTENTS.indexOf(r.intent) < 0) return norm(r, 'brain');
      } catch (_) { /* the order below answers */ }
    }
    // 1a. the new parts' answer (not private: asked above), when the question is about one of them
    if (cid && !PRIVATE_C.test(cid)) { const r = await conAsk(); if (r) return r; }
    // 1. the dashboards' own answers (answers.js) for what they own; "no data here" lets biz.js and the brain try first
    try {
      const id = A ? A.match(text) : null;
      if (id) {
        const r = await within(A.ask(text), 15e3);
        if (r && typeof r.text === 'string' && r.text) { if (id === 'nav') navA = r; else if (!r.nodata) return norm(Object.assign({ intentId: id }, r), 'answers'); else noData = r; }
      }
    } catch (_) { /* biz.js and the brain answer */ }
    if (navA) return norm(navA, 'answers');            // "open X": the link to the current page (never a jump)
    await within(refresh(50e3), 4000);                   // the numbers the next two read: at most 50 s old (4 s at most)
    // 2. the business questions (biz.js): the real feeds, $ first, source + age
    try {
      if (Biz && bizDeps && Biz.match(text)) { const r = await within(Biz.ask(text, bizDeps), 15e3); if (r && typeof r.text === 'string' && r.text) return norm(r, 'biz'); }
    } catch (_) { /* the brain answers */ }
    // 3. the brain (its rules over every feed, the assistant, the tools, smart mode with the owner's key)
    try {
      if (brain) {
        const r = await within(Promise.resolve().then(() => brain.ask(text, { voice })), 25e3);
        if (r && FALLBACK_INTENTS.indexOf(r.intent) >= 0 && A) {       // "pardon me": the closest pages instead
          const hits = typeof A.search === 'function' ? await within(A.search(text), 9000) : null;
          const found = Array.isArray(hits) ? hits.length > 0 : null;        // null = this answers.js cannot say
          if (found !== false) {                                              // research hits count even without a page link (VWAP tests)
            const s = await within(A.ask(text), 9000);
            if (s && s.text && (found || (Array.isArray(s.links) && s.links.length))) return norm(s, 'search');
          }
        }
        if (r && typeof r.text === 'string' && r.text && !(noData && FALLBACK_INTENTS.indexOf(r.intent) >= 0)) return norm(r, 'brain');
      } else if (A && !noData) {
        const s = await within(A.ask(text), 9000);
        if (s && s.text) return norm(s, 'search');
      }
    } catch (_) { /* the last line */ }
    return noData ? norm(noData, noData.intent && /^c_/.test(noData.intent) ? 'connect' : 'answers') : fixLast ? norm(fixLast, 'fixit') : offline();
  }
  async function briefing() {
    await within(ready, 6000);
    try { if (Now) { const r = await within(Now.brief(), 9000); if (r && r.text) return norm(r, 'now'); } } catch (_) { /* the brain briefs */ }
    await within(refresh(50e3), 4000);
    try { if (brain) { const r = await within(brain.briefing(), 15e3); if (r && r.text) return norm(r, 'brain'); } } catch (_) { /* the dashboards' answer */ }
    return ask("What's on today?");
  }
  function suggestions() {
    if (calm.length) return ['Brief me'].concat(calm).slice(0, 6);
    let s = [];
    try { s = brain && typeof brain.suggestions === 'function' ? brain.suggestions() : []; } catch (_) { s = []; }
    const out = ['Brief me'];
    (Array.isArray(s) ? s : []).forEach((x) => { const t = str(x, 48); if (t && !/^(open|good morning|brief me)\b/i.test(t) && out.indexOf(t) < 0) out.push(t); });
    ['How are my accounts?', 'Any trades today?', 'How close is ATLAS to payout?', "What's on today?", 'Is the PC OK?'].forEach((t) => { if (out.length < 6 && out.indexOf(t) < 0) out.push(t); });
    return out.slice(0, 6);
  }
  function status() {
    let sm = null;
    try { sm = brain ? brain.smart : null; } catch (_) { sm = null; }
    const v = isObj(sm) ? { on: !!sm.on, provider: str(sm.provider, 20), model: str(sm.model, 80), hasKey: !!sm.hasKey, active: !!sm.active } : savedSmart(o.storage);
    return { brain: state, smart: v, error: lastSmartError };
  }
  function setSmart(x) { if (!brain || typeof brain.setSmart !== 'function') return status(); try { brain.setSmart(x); lastSmartError = ''; } catch (_) { /* unchanged */ } return status(); }
  async function testKey(x) {
    await within(ready, 6000);
    if (!brain || typeof brain.testKey !== 'function') return { ok: false, error: 'The brain is still loading. Try again in a moment.' };
    try { const r = await within(brain.testKey(x), 20e3); return isObj(r) ? r : { ok: false, error: 'No answer in time. Check the signal and try again.' }; } catch (_) { return { ok: false, error: 'The test could not run.' }; }
  }
  function forgetKey(p) { try { if (brain && typeof brain.forgetKey === 'function') brain.forgetKey(p); } catch (_) { /* nothing kept */ } lastSmartError = ''; return status(); }

  const J = { ready, ask, briefing, suggestions, status, setSmart, testKey, forgetKey, KEY_PAGES };
  return J;
}

// the page's one JARVIS (a browser only): window.JARVIS_SMART + the 'jarvis:smart' event once every module was tried
if (typeof window !== 'undefined' && !window.JARVIS_SMART) {
  const J = createJarvis();
  window.JARVIS_SMART = J;
  J.ready.then(() => { try { window.dispatchEvent(new Event('jarvis:smart')); } catch (_) { /* an old browser */ } });
}
export default createJarvis;
