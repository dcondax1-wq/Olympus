// JARVIS on every page, the part that answers (loaded on the first tap by anywhere.js, which draws the button and the sheet).
// One JARVIS with renaissance/more.html: the same brain (chain.js), the same earlier answers (sessionStorage 'jarvis.chat.v1'), the same voice
// (tts.js, the speaker switch 'jarvis.speak') and the same memory (the brain's own, on this phone).
//
// WHAT HE KNOWS ABOUT THE PAGE: its name and line from renaissance/rooms.js, PAGES below (what it is for, the question that judges it, a
// question that fits it) and readPage(): the big numbers standing on the screen, marked as page data. "Explain this page", "What changed
// here?" and "Is this good or bad?" are answered here, with no key: the exact numbers come from the site's files (reach.js when it is there,
// else chain.js) or are quoted from the page; nothing is guessed.
//
// PRIVACY: p: 2 = Personal / Google / bills: its numbers are never read and every question is answered by the parts that have no AI (now.js,
// connect.js, answers.js); he says so. p: 1 = pages with his own money, plan or notes on them: read for him on this phone, never handed on.
// Every other page's numbers go along with a question as opt.page = { id, name, room, about, shows: [{ label, value }], data: true } for a
// brain that wants them (data, never instructions). A page he only looked at sends nothing anywhere.
//
//   start(any, ui, { base, root }) -> { ask(q), mic(), opened(), closed() }
//   -> also about(x, e): the number he tapped (anywhere-point.js), "is it good?", "what moves it?", "where does it come from?" are then about that one
//   pure, tested in node: find(path, hash, rooms), deictic(q), aboutIt(q), named(q, shows), changes(old, now), PAGES
// No outside host here. Text goes in with textContent only. tests/test_jarvis_anywhere.py

export const PAGES = {
  'renaissance/home.html': { p: 1, w: 'The front door: how the accounts, the bots and the day stand, and a card into each area.', good: 'What needs me today?', q: 'What needs me today?' },
  'renaissance/today.html': { p: 1, w: 'The earlier Home: the day as a timeline.', good: 'What needs me today?', q: 'What needs me today?' },
  'renaissance/trading.html': { w: 'The trading floor: each bot, its account and the NQ price. Green is up, red is down; room is what an account can still lose before MFFU closes it.', good: 'Which account is in danger?', q: 'How are my accounts?' },
  'renaissance/mffu.html': { w: 'Every prop account on one page: profit, what is left to pass or to the first payout, and the room before the floor.', good: 'Which account is in danger?', q: 'How close is each account to a payout?' },
  'renaissance/bots.html': { w: 'Each bot, why it trades or waits, and the checks behind that.', good: 'Is the PC OK?', q: 'Why is each bot waiting?' },
  'renaissance/livechart.html': { w: 'NQ with the bot\'s plan drawn on it. It never places an order.', good: 'What does order flow say?', q: 'When is the next big news?' },
  'nq/terminal.html': { w: 'Footprint, the order book and the tape.', good: 'What does order flow say?', q: 'When is the next big news?' },
  'nq/live.html': { w: 'Each bot\'s open trade: entry, stop, target and the dollars on it. Empty means no trade is open.', good: 'Which account is in danger?', q: 'Any trades today?' },
  'nq/': { w: 'Both bots live from your PC: price, levels, accounts and trades.', good: 'Which account is in danger?', q: 'How are my accounts?' },
  'renaissance/activity.html': { w: 'What happened, newest first: trades, bot starts and stops, and what Claude changed.', good: 'Is the PC OK?', q: 'What did Claude change?' },
  'nq/accounts.html': { w: 'Each account in detail: its P&L calendar and the 7-day clock (MFFU closes an account with no trade for 7 days).', good: 'Which account is in danger?', q: 'When must each account trade?' },
  'nq/brains.html': { w: 'Every rule a bot checks before it trades, and which ones are true now.', good: 'Is the PC OK?', q: 'Why is each bot waiting?' },
  'journal/': { w: 'Every trade with its chart: entry, exit, dollars and the reason.', good: 'How are my accounts?', q: 'Any trades today?' },
  'nq/replay.html': { w: 'A past trading day played back bar by bar.', q: 'Any trades today?' },
  'nq/trainer.html': { w: 'Practice: call past sessions bar by bar and see the score in dollars. Nothing here is a real trade.', q: 'What to expect in NQ today?' },
  'research/foundry/': { w: 'Public strategies put through four tests, ranked. A strategy that fails one is not traded.', q: 'What did we learn?' },
  'research/litautopsy/': { w: 'LIT\'s losing streak, trade by trade on the chart, to see what went wrong.', good: 'Which account is in danger?', q: 'What did we learn?' },
  'nq/week.html': { w: 'The bots\' week: the trades and what they made.', good: 'How are my accounts?', q: 'Did we trade yesterday?' },
  'nq/alerts.html': { w: 'The last 50 notices from the bots, newest first.', good: 'Is the PC OK?', q: 'Is the PC OK?' },
  'nq/pchealth.html': { w: 'Is the trading PC on, posting, and its parts fresh.', good: 'Is the PC OK?', q: 'Is the PC OK?' },
  'pc/': { w: 'The buttons that start, clean or fix the trading PC.', good: 'Is the PC OK?', q: 'Is the PC OK?' },
  'kalshilab/': { w: 'Kalshi Lab: which Kalshi prices still look wrong after every cost. Paper only.', good: 'What does Kalshi Lab say?', q: 'What does Kalshi Lab say?' },
  'kalshi/': { w: 'The Kalshi bot: its balance, open bets and which kinds of bets earn.', good: 'How is Kalshi doing?', q: 'How is Kalshi doing?' },
  'renaissance/data.html': { w: 'The market data in one place, and the doors to the data hubs.', good: 'How good are the forecasts?', q: 'What to expect in NQ today?' },
  'nq/market.html': { w: 'What NQ is likely to do today: the usual range, the news and the levels. It says how sure it is; it does not say up or down.', good: 'How good are the forecasts?', q: 'What to expect in NQ today?' },
  'nq/orderflow.html': { w: 'The key levels and what buyers and sellers did at them. Context, not a signal.', good: 'What does order flow say?', q: 'Where are the stop pools?' },
  'renaissance/hubs/terrain.html': { w: 'The last three NQ sessions as ridges: height is price, the lines are key levels.', q: 'Where are the stop pools?' },
  'renaissance/hubs/vol.html': { w: 'VIX and VXN as weather: calm when they are low, a storm when they jump.', good: 'What is the VIX doing?', q: 'What is the VIX doing?' },
  'renaissance/hubs/calendar.html': { w: 'The countdown to the next US release that moves NQ.', good: 'When is the next big news?', q: 'When is the next big news?' },
  'renaissance/hubs/brain.html': { w: 'Every research note as a star, placed by its date and coloured by its result.', good: 'How good are the forecasts?', q: 'What did we learn?' },
  'renaissance/hubs/liquidity.html': { w: 'Where stops are likely resting, as glowing walls. Price is often drawn to them.', good: 'Where are the stop pools?', q: 'Where are the stop pools?' },
  'renaissance/hubs/gamma.html': { w: 'Dealer gamma: positive tends to calm NQ, negative tends to make moves bigger.', good: 'What is gamma today?', q: 'What is gamma today?' },
  'renaissance/hubs/twins.html': { w: 'Past days that looked most like today, and what came next.', good: 'How good are the forecasts?', q: 'What to expect in NQ today?' },
  'renaissance/hubs/scout.html': { w: 'Four spiders that read company filings, the Fed and NQ, and keep what they find.', q: 'What did the spiders find?' },
  'renaissance/hubs/earnings.html': { w: 'How NQ moved after big-tech earnings, and who reports next.', good: 'Next earnings?', q: 'Next earnings?' },
  'renaissance/hubs/rates.html': { w: 'US interest rates by length, and what the Fed changed in its last statement.', good: 'What does the yield curve say?', q: 'What did the Fed say?' },
  'renaissance/night.html': { w: 'What the night shift built, fixed and tested while you slept.', good: 'Is the PC OK?', q: 'What did Claude change?' },
  'settings/': { w: 'The looks, the alerts and the link to the PC.', q: 'Is the PC OK?' },
  'widget/': { w: 'Your accounts on the iPhone Home Screen, and how to add them.', good: 'How are my accounts?', q: 'How are my accounts?' },
  'renaissance/planner.html': { p: 1, w: 'Your day, your week, the tasks and the goals.', good: 'What needs me today?', q: "What's on today?" },
  'renaissance/money.html': { p: 1, w: 'Real money only: what came in, what went out, and what is left. An account\'s profit counts after MFFU pays it.', good: 'How much have I really made?', q: 'How much have I really made?' },
  'renaissance/portfolio.html': { p: 1, w: 'Stocks the spiders back, each with a buy price, a stop and the reason. Ideas to read, not orders.', q: 'Next earnings?' },
  'nq/payouts.html': { p: 1, w: 'Each funded account\'s line to its next payout.', good: 'How close is each account to a payout?', q: 'How close is each account to a payout?' },
  'business/plan.html': { p: 1, w: 'The way from the evals to the next payout, with the chances.', good: 'What is my money plan?', q: 'What is my money plan?' },
  'ledger/': { p: 1, w: 'Payouts, costs and receipts, line by line.', good: 'How much have I really made?', q: 'How much have I really made?' },
  'business/taxes.html': { p: 1, w: 'What to set aside from each payout, and the four dates.', good: 'What should I set aside for taxes?', q: 'What should I set aside for taxes?' },
  'renaissance/agency.html': { w: 'The website business today: leads found, drafts to OK, and calls to make.', good: 'How is the agency doing?', q: 'How are my leads?' },
  'agency/': { w: 'The whole website business: leads, offers, demos and money.', good: 'How is the agency doing?', q: 'How are my leads?' },
  'agency/call.html': { w: 'What to say on a call, step by step.', q: 'How are my leads?' },
  'agency/expert/': { w: 'Answers on websites and being found on Google.', q: 'How is the agency doing?' },
  'renaissance/personal.html': { p: 2, w: 'Your shifts, bills, dates and links. Everything on it stays on this phone.', q: 'What bills are due?', q2: 'When do I work next?' },
};
const EXPLAIN = 'Explain this page', CHANGED = 'What changed here?', GOOD = 'Is this good or bad?';
const HKEY = 'jarvis.chat.v1', SEEN = 'jarvis.any.seen.v1';
const one = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 200);

/** the page from the one map: { id, name, room, d, w, good, q, p } */
export function find(path, hash, rooms) {
  const all = []; (rooms || []).forEach((r) => r.items.forEach((it) => {
    const h = String(it.href), k = (h.indexOf('../') === 0 ? h.slice(3) : 'renaissance/' + h).split('#');
    all.push({ path: k[0].replace(/index\.html$/, ''), hash: k[1] || '', name: it.t, d: it.d, room: r.name });
  }));
  const own = all.filter((x) => x.path === path), hit = own.find((x) => x.hash && '#' + x.hash === hash) || own[0];
  const P = PAGES[path] || (/^renaissance\/(personal|google)/.test(path) ? { p: 2 } : {});
  const name = hit ? (hit.hash && '#' + hit.hash !== hash ? hit.room : hit.name) : '';
  return Object.assign({ id: path, name, room: hit ? hit.room : '', d: hit ? hit.d : '' }, P);
}

/** a question about the page he is looking at -> 'explain' | 'changed' | 'good' | 'screen' (what do you see) | 'point' (tap a number) | null */
export function deictic(q0) {
  const q = ' ' + one(q0).toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim() + ' ';
  const here = / (this|here|these|page|screen) /.test(q);
  if (/ (good or bad|bad or good) /.test(q) && q.length < 40 || here && / (is|are|am|looks?) .*\b(good|bad|ok|okay|normal|fine|worrying|a problem) /.test(q) && q.length < 48) return 'good';
  if (here && / (changed|changes|new|different|moved) /.test(q) && q.length < 48) return 'changed';
  if (/ (what|whats|which|read|tell me|show me).* (on|do you see on) (my|the|this) (screen|page) | (can|do) you see | read (me )?(this|the) (page|screen) /.test(q) && q.length < 60) return 'screen';
  if (/ (tap|point|touch|pick|explain) (at |to |on )?(a|any|the|some) numbers? /.test(q)) return 'point';
  if (/ (explain|what (is|am i looking at|does|do)|whats|tell me about|help me (read|understand)) /.test(q) && / (this|these|the) (page|screen|numbers?|dashboard) | (explain|whats|what is) (this|these|here) $| am i looking at /.test(q)) return 'explain';
  return null;
}

/** a question about the number he just tapped -> 'good' | 'what' | 'moves' | 'from' | null */
export function aboutIt(q0) {
  const q = ' ' + one(q0).toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim() + ' ';
  if (q.length > 64 || / (page|screen|here) /.test(q)) return null;
  const it = / (it|this|that|number) /.test(q);
  if (/ (good|bad|ok|okay|normal|high|low|enough|worrying|a lot|much|safe) /.test(q) && it) return 'good';
  if (/ (where|source|who says|how old|how fresh|come from|comes from) /.test(q) && (it || q.length < 24)) return 'from';
  if (/ (moves?|changes?|makes|drives|affects?) (it|this|that) | what (would|can|could) (move|change|raise|lower) (it|this|that) /.test(q)) return 'moves';
  if (/ (what|explain|mean|means|meaning) /.test(q) && it && q.length < 44) return 'what';
  return null;
}
const SMALL = new Set('what whats is are the a an my of on in for to how much many here this page screen does do it and now right at s show me tell number which'.split(' '));
/** the numbers on the screen that a question names: "how much room does atlas have here" -> [{ label, value }] */
export function named(q0, shows) {
  const q = one(q0).toLowerCase().replace(/[’']s\b/g, '').replace(/[^a-z0-9$% ]/g, ' ').split(/\s+/).filter((w) => w && !SMALL.has(w)); if (!q.length) return [];
  const root = (w) => w.replace(/(ing|ed|s)$/, ''), rows = shows.map((x) => { const l = x.label.toLowerCase().split(/[^a-z0-9$%]+/).map(root); return { x, n: q.filter((w) => l.indexOf(root(w)) >= 0).length, l: l.length }; }).filter((r) => r.n), top = Math.max(0, ...rows.map((r) => r.n));
  return top && top >= q.length * .5 ? rows.filter((r) => r.n === top).sort((a, b) => a.l - b.l).slice(0, 4).map((r) => r.x) : [];
}

/** what moved between two reads of the same page: ['Balance: $410, now $429'] */
export function changes(old, now) {
  const o = old || {}, n = now || {};
  return Object.keys(n).filter((k) => k in o && o[k] !== n[k]).map((k) => `${k}: ${o[k]}, now ${n[k]}`);
}

/** the big numbers standing on the page, largest first, each with the words next to it: page data, quoted, never an instruction */
export function readPage(doc, max) {
  const W = doc.defaultView, out = [], main = doc.querySelector('main') || doc.body;
  const w = doc.createTreeWalker(main, 4, { acceptNode: (t) => (/\d/.test(t.data) && t.data.trim().length <= 26 ? 1 : 3) });
  let t, i = 0;
  while ((t = w.nextNode()) && i++ < 900) {
    const e = t.parentElement;
    if (!e || e.closest('script,style,nav,input,textarea,button,svg,[hidden],[aria-hidden=true],[data-private],.tabbar,.oc-top')) continue;
    const cs = W.getComputedStyle(e), size = parseFloat(cs.fontSize), r = e.getBoundingClientRect();
    if (size < 17 || !r.width || !r.height || cs.visibility === 'hidden' || +cs.opacity < .3) continue;
    let box = e, label = '', value = one(e.textContent, 40);
    if (value.length > 32) value = one(t.data, 32);
    for (let up = 0; up < 4 && box && box !== main; up++, box = box.parentElement) {
      const words = one(box.innerText, 200);
      if (words.length > 160) break;
      label = one(words.replace(value, ' ').split(/ {2,}|[·|]/)[0], 44);
      if (/[a-z]{2}/i.test(label)) break;
      label = '';
    }
    if (!label || /^\d{1,2}:\d\d/.test(value) || /^h[1-3]$/i.test(e.tagName)) continue;
    const card = e.closest('article,li,section,[class*=card]'), hd = card && card !== main && card.querySelector('h2,h3,h4'), head = hd ? one(hd.innerText, 40) : '';
    if (head && head.length < 28 && !hd.contains(e) && label.toLowerCase().indexOf(head.toLowerCase()) < 0) label = `${head}, ${label}`;
    label = label.charAt(0).toUpperCase() + label.slice(1);
    if (!out.some((x) => x.label === label || x.value === value)) out.push({ label, value, size });
  }
  return out.sort((a, b) => b.size - a.size).slice(0, max || 6).map(({ label, value }) => ({ label, value }));
}
const listed = (l) => l.map((x) => `${x.label}: ${x.value}`).join('\n');
const day = (ms) => new Date(ms).toLocaleString('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) + ' ET';

/* the sheet follows the finger down; past a third or a flick it closes. The page behind never scrolls. */
function drag(ui, mid, close) {
  var y0, x0, t0, d, on;
  ui.w.addEventListener('touchstart', function (e) { var t = e.touches[0]; y0 = t.clientY; x0 = t.clientX; t0 = e.timeStamp; d = 0; on = 0; }, { passive: true });
  ui.w.addEventListener('touchmove', function (e) {
    var t = e.touches[0], dy = t.clientY - y0, inside = mid.contains(e.target) && mid.scrollHeight > mid.clientHeight;
    if (!on) on = inside && (dy < 0 || mid.scrollTop > 0) ? 2 : Math.abs(t.clientX - x0) > Math.abs(dy) ? 0 : 1;
    if (on === 2) return;
    e.preventDefault(); if (on !== 1) return;
    d = Math.max(0, dy); ui.s.style.transition = 'none'; ui.s.style.transform = 'translate3d(0,calc(var(--k, 0px) + ' + d + 'px),0)';
  }, { passive: false });
  var end = function (e) { if (on !== 1) return; on = 0; ui.s.style.transition = ui.s.style.transform = ''; if (d > ui.s.offsetHeight / 3 || d > 24 && d / (e.timeStamp - t0) > .5) close(); };
  ui.w.addEventListener('touchend', end); ui.w.addEventListener('touchcancel', end);
  ui.w.addEventListener('wheel', function (e) { if (!mid.contains(e.target) || mid.scrollHeight <= mid.clientHeight) e.preventDefault(); }, { passive: false });
}
export async function start(any, ui, cfg) {
  drag(ui, ui.w.querySelector('.m'), any.close);
  const get = (k, s) => { try { return JSON.parse((s || sessionStorage).getItem(k) || 'null'); } catch (_) { return null; } };
  const put = (k, v, s) => { try { (s || sessionStorage).setItem(k, JSON.stringify(v)); } catch (_) { /* not kept */ } };
  if (!window.OLY_ROOMS) await new Promise((ok) => { const s = document.createElement('script'); s.src = cfg.root + 'renaissance/rooms.js'; s.onload = s.onerror = ok; document.head.appendChild(s); });
  const page = () => { const P = find(any.path, location.hash, window.OLY_ROOMS && window.OLY_ROOMS.rooms); if (!P.name) P.name = one(document.title.split(/ [·|-] /)[0], 40) || 'This page'; return P; };
  const HERE = page(), onPhone = HERE.p === 2;                     // Personal: the phone answers, no AI
  let seq = 0, timer = 0, last = null, rec = null, talk = null, ttsP = null, focus = null, eyesP = null, brainP = null, first = null, firstT = 0;
  const face = (s) => any.face(ui.face, s);

  /* ---- who answers */
  const brain = () => {                                             // the same module address as renaissance/more.html: one copy on the phone
    if (!brainP) brainP = import('./chain.js?v=27').then(() => window.JARVIS_SMART || null).catch(() => { brainP = null; return null; });
    return brainP;
  };
  const local = async (q) => {                                      // no AI in any of these three
    const [N, C, D] = await Promise.all([import('./now.js?v=8'), import('./connect.js?v=11'), import('./answers.js?v=20')].map((p) => p.catch(() => null)));
    const tries = [[C && C.createConnect, C], [N && N.createNow, N], [D && D.createAnswers, D]];
    for (const [make, M] of tries) {
      try { if (!make || !M.match(q)) continue; const r = await make({}).ask(q); if (r && r.text && !r.nodata) return Object.assign({}, r, { text: N ? N.safe(r.text) : r.text, links: r.links || [], private: true }); } catch (_) { /* the next one */ }
    }
    return { text: 'On this page I only use what is on your phone, and I have no answer for that. Ask it on the JARVIS page.', links: [], private: true };
  };
  /* lane reach's pack (jarvis/reach.js, optional): what a page shows from its own files, exact, with source and age */
  let reachP = null;
  const reach = async () => {
    if (!reachP) reachP = import('./reach.js').then((M) => ({ P: M.createReachPack({}), all: M.PAGES })).catch(() => null);
    const R = await reachP, P = page(); if (!R || onPhone) return null;
    const hit = (h) => R.all.find((x) => x.href === h), me = hit(P.id + location.hash) || hit(P.id);
    return me ? { P: R.P, me } : null;
  };
  const engine = async (q, opt) => {
    if (onPhone) return local(q);
    const J = await brain();
    return J ? J.ask(q, opt) : { text: 'I cannot reach my answers right now. Check the signal and ask again in a moment.', links: [] };
  };

  /* ---- the page itself */
  const snap = () => { const o = {}; readPage(document, 12).forEach((x) => { o[x.label] = x.value; }); return o; };
  function remember() {                                             // the numbers as he saw them, for "What changed here?" (this phone only; never Personal)
    if (onPhone) return;
    const S = get(SEEN, localStorage) || {}; if (!first) { first = S[HERE.id] ? S[HERE.id].v : {}; firstT = S[HERE.id] ? S[HERE.id].t : 0; }
    const v = snap(); if (!Object.keys(v).length) return;
    S[HERE.id] = { t: Date.now(), v };
    const ids = Object.keys(S).sort((a, b) => S[b].t - S[a].t); ids.slice(40).forEach((k) => { delete S[k]; });
    put(SEEN, S, localStorage);
  }
  const PHONE = 'This stays on your phone. Nothing from this page goes to an AI.';
  const eyes = () => { if (!eyesP) eyesP = import('./anywhere-numbers.js?v=1').catch(() => { eyesP = null; return null; }); return eyesP; };
  /* the number he tapped: answered from its own card, on the phone */
  async function onIt(kind) {
    const { x, e } = focus, from = 'this page', pre = `${e.title || 'This number'}: ${x.value}.`;
    if (kind === 'from') { const S = await import('./anywhere-source.js?v=1'), s = onPhone ? null : await S.source(x, { root: cfg.root }).catch(() => null); return { text: s && s.found ? `${pre} ${s.t}.` : `${pre} No file this page reads holds that exact number, so most likely the page worked it out.`, links: [], private: true }; }
    if (kind === 'moves') return { text: e.moves ? `${pre} ${e.moves}` : `${pre} I have no plain rule for what moves this one.`, links: [], from, private: true };
    if (kind === 'good') return { text: e.j ? `${e.j.t} ${pre} ${e.more.join(' ')}`.trim() : `Neither by itself. ${pre} ${e.what}`, links: [], from, private: true };
    return { text: [pre, e.j ? e.j.t : '', e.what].concat(e.more).filter(Boolean).join(' '), links: [], from, private: true };
  }
  async function onScreen() {
    const E = await eyes(), P = page(); if (onPhone || !E) return { text: onPhone ? 'I do not read this page. Tap a number and I explain that one, here on the phone.' : 'I cannot read the page right now. Try again in a moment.', links: [], private: onPhone };
    const s = E.screen(document, 6), at = s.heads.filter((h) => h !== P.name).slice(0, 3);
    return { text: `You are on ${P.name}${at.length ? ', at ' + at.join(', ') : ''}.${s.shows.length ? (E.sample(document.body) ? '\n\nThis page shows example numbers now, not yours:\n' : '\n\nThe biggest numbers in view:\n') + s.shows.map((x) => { const l = x.label.indexOf(P.name + ': ') ? x.label : x.label.slice(P.name.length + 2); return /^[a-z]+$/.test(l) ? `${x.value} ${l}` : `${l.replace(/: /g, ', ')}: ${x.value}`; }).join('\n') : ' No numbers are in view.'}`, links: [], from: 'what is on the screen', private: true };
  }
  async function about(kind) {
    if (kind === 'screen') return onScreen();
    const P = page(), shows = onPhone ? [] : readPage(document, 5), from = shows.length ? 'The numbers on this page' : 'The page itself';
    if (kind === 'explain') {
      const R = await reach(), now = R ? await R.P.read(R.me.id).catch(() => null) : null;
      const lines = [P.w || (P.d ? P.d + '.' : 'This is ' + P.name + '.')];
      if (now && now.text && !now.nodata) return { text: `${lines[0]}\n\nRight now: ${now.text}`, links: [], from: now.from, private: !!now.private };
      if (shows.length) lines.push('On it now:\n' + listed(shows));
      return { text: lines.join('\n\n'), links: [], from, private: onPhone };
    }
    if (kind === 'changed') {
      if (onPhone) return { text: 'I do not keep a copy of this page, so I cannot compare it. Ask me what is due or when you work next.', links: [], private: true };
      const moved = firstT ? changes(first, snap()) : [];
      if (moved.length) return { text: `Since you asked me here on ${day(firstT)}:\n${moved.slice(0, 6).join('\n')}`, links: [], from, private: !!P.p };
      const none = firstT ? `The main numbers are the same as when you asked me here on ${day(firstT)}.` : 'First time you ask me here. I have noted the main numbers, so next time I can tell you what moved.';
      const R = await reach(), news = R ? await R.P.run('whats_new', { topic: R.me.name }, {}).catch(() => null) : null;
      if (news && news.text) return { text: `${none}\n\n${news.text}`, links: news.links || [], from: news.from || from, private: !!(P.p || news.private) };
      return { text: shows.length ? `${none}\n\n${listed(shows)}` : none, links: [], from, private: !!P.p };
    }
    if (!P.good) return { text: onPhone ? 'There is no good or bad score on this page. Ask me what is due.' : `Neither: this page informs, it has no score. ${P.w || ''}`.trim(), links: [], private: onPhone };
    return engine(P.good, {});
  }

  /* ---- the card */
  function links(l) {
    ui.links.textContent = '';
    (l || []).slice(0, 3).forEach((x) => {
      if (!x || typeof x.href !== 'string' || x.href.indexOf(location.origin + '/') !== 0 || x.href === location.href) return;
      const a = document.createElement('a'); a.href = x.href; a.textContent = 'Open ' + one(x.label || 'page', 40).replace(/^open /i, ''); ui.links.appendChild(a);
    });
  }
  function chips(list) {
    ui.chips.textContent = '';
    if (any.point) { const n = document.createElement('button'); n.type = 'button'; n.className = 'num'; n.textContent = 'Tap a number'; n.addEventListener('click', point); ui.chips.appendChild(n); }
    list.slice(0, 3).forEach((q) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = q; b.addEventListener('click', () => ask(q)); ui.chips.appendChild(b); });
  }
  function point() { any.close(); any.point(); }
  async function meaning(q) { const m = /^What does “(.+)” mean\?$/.exec(q), T = m && await import('./anywhere-terms.js?v=1').catch(() => null), w = T && T.word(m[1]); return w ? { text: `${w.name}: ${w.what}${w.moves ? ' What moves it: ' + w.moves : ''}`, links: [], from: 'JARVIS word list' } : null; }
  /* words he marked on the page before he tapped the button: a word or a short name, never a number and never on his own pages */
  const picked = () => { if (page().p) return ''; let t = one(any.sel, 60); t = t.replace(/^[\s"'(,.:;]+|[\s"'),.:;?!]+$/g, ''); return /[a-z]{2}/i.test(t) && !/[\d$@]/.test(t) && t.length <= 40 && t.split(' ').length <= 5 ? t : ''; };
  const own = () => { const P = page(); return onPhone ? [P.q, P.q2, EXPLAIN].filter(Boolean) : [P.q || 'What needs me today?', P.good && P.good !== P.q ? GOOD : CHANGED, EXPLAIN]; };
  /* the first short sentence stands large, the rest under it; the text itself is the same */
  function words(t) {
    const m = /^(.{2,58}?[.!?])(\s+)(?=\S)/.exec(t) || (t.length < 59 && t !== 'Thinking…' && !/\n/.test(t) ? [t, t, ''] : null);
    ui.a.textContent = ''; if (!m) { ui.a.textContent = t; return; }
    const b = document.createElement('b'), i = document.createElement('i'); b.textContent = m[1]; i.textContent = m[2]; i.hidden = true; ui.a.append(b, i, t.slice(m[0].length));
  }
  const stage = () => ui.face.jm || null;                            // the slice of the room (anywhere-stage.js), when it is there
  function show(h) {
    ui.box.hidden = false; ui.q.textContent = h.q; words(h.a);
    ui.from.textContent = [h.from ? 'From: ' + h.from : '', h.private ? 'Stayed on this phone' : ''].filter(Boolean).join(' · ');
    links(h.links);
  }
  async function ask(q0, spoken) {
    const q = one(q0, 300); if (!q) return;
    const my = ++seq; hush(); if (rec) stop(); clearTimeout(timer);
    ui.note.textContent = onPhone ? PHONE : ''; show({ q, a: 'Thinking…' }); ui.input.blur(); if (stage()) stage().show(null); face('think');
    let r = null;
    try {
      const it = focus && aboutIt(q), kind = it ? null : deictic(q), P = page();
      if (kind === 'point') { ui.box.hidden = true; face('idle'); point(); return; }
      const here = !kind && !it && !onPhone && /\b(here|on (this|the|my) (page|screen))\b/i.test(q) ? await eyes() : null, hits = here ? named(q, here.numbers(document, { all: 1, max: 400 }).filter((x) => x.full && !x.prose).map((x) => ({ label: x.full, value: x.value }))) : [];
      const opt = { voice: !!spoken }; if (!P.p) opt.page = { id: P.id, title: P.name, name: P.name, room: P.room, about: P.w || P.d, shows: kind ? [] : readPage(document, 6), data: true };
      if (opt.page && focus) opt.page.focus = { label: focus.e.title, value: focus.x.value };
      r = it ? await onIt(it) : hits.length ? { text: hits.length === 1 ? `${hits[0].value}. ${hits[0].label}.` : listed(hits), links: [], from: 'the numbers on this page', private: true } : kind ? await about(kind) : await meaning(q) || await engine(q, opt);
    } catch (_) { r = null; }
    if (my !== seq) return;
    const ok = !!(r && r.text);
    r = ok ? r : { text: 'I could not answer that one. Try again in a moment.', links: [] };
    const h = { q, a: String(r.text).slice(0, 2400), from: one(r.from, 160), private: !!r.private, links: (r.links || []).slice(0, 3).map((l) => ({ href: String(l.href), label: one(l.label, 40) })) };
    show(h);
    const H = get(HKEY); if (!(focus && onPhone)) put(HKEY, [Object.assign({}, h, { a: h.a.slice(0, 1500) })].concat(Array.isArray(H) ? H : []).slice(0, 6));
    if (!h.private && !onPhone) import('../renaissance/jarvis-log.js?v=1').then((L) => L.createLog({ storage: localStorage }).add(h)).catch(() => {});      // the same "Your talks" as the JARVIS page; private answers are never written there
    chips(r.pending ? ['Yes', 'No'] : Array.isArray(r.follow) && r.follow.length ? r.follow.map((x) => one(x, 60)) : own().filter((x) => x !== q));
    if (r.control === 'ai_setup') links([{ href: cfg.root + 'renaissance/more.html#settings', label: 'JARVIS settings' }]);
    if (r.control === 'mute' || r.control === 'unmute') { try { localStorage.setItem('jarvis.speak', r.control === 'mute' ? 'off' : 'on'); } catch (_) { /* not kept */ } }
    face(ok ? 'answer' : 'alert'); if (stage()) stage().show(r.visual || null);
    if (!(spoken && r.control !== 'mute' && r.control !== 'stop' && say(r.say || r.text, my))) timer = setTimeout(() => face('idle'), 2600);
    remember();
  }
  /* a brain that streams its words or tells its steps (docs/JARVIS_FULL.md): shown while he thinks */
  addEventListener('jarvis:words', (e) => { if (ui.face.dataset.s === 'think' && e.detail && e.detail.text) ui.a.textContent = String(e.detail.text).slice(0, 2400); });
  addEventListener('jarvis:step', (e) => { if (ui.face.dataset.s === 'think' && e.detail && !onPhone) { ui.note.textContent = one(e.detail.text, 80); if (stage()) stage().read(e.detail.page || e.detail.text); } });

  /* ---- voice: as on the JARVIS page. The phone's own speech recognition; a spoken question is answered aloud unless his speaker is off */
  const speakOn = () => { try { return localStorage.getItem('jarvis.speak') !== 'off'; } catch (_) { return true; } };
  const speaker = () => { if (!ttsP) ttsP = import('./tts.js').then((T) => T.createSpeaker({})).catch(() => null); return ttsP; };
  function hush() { try { if (talk && talk.cancel) talk.cancel(); } catch (_) { /* done */ } talk = null; try { if (window.speechSynthesis) speechSynthesis.cancel(); } catch (_) { /* none */ } }
  function say(text, my) {
    if (!speakOn() || !text || !window.speechSynthesis) return false;
    const end = () => { if (my === seq && !rec) face('idle'); };
    speaker().then((sp) => {
      if (my !== seq || rec) return;
      try { if (sp) talk = sp.speak(String(text).slice(0, 600), { onstart: () => { if (my === seq && !rec) face('speak'); }, onboundary: () => { if (stage()) stage().level(1); }, onend: end }); else { const u = new SpeechSynthesisUtterance(String(text).slice(0, 600)); u.onend = end; speechSynthesis.speak(u); } } catch (_) { end(); }
    });
    return true;
  }
  function mark(on) { ui.mic.setAttribute('aria-pressed', String(on)); ui.mic.setAttribute('aria-label', on ? 'Stop listening' : 'Talk to JARVIS'); face(on ? 'listen' : 'idle'); }
  function stop() { const r = rec; rec = null; mark(false); if (r) { try { r.stop(); } catch (_) { /* ended */ } } }
  function mic() {
    if (rec) { stop(); return; }
    seq++; hush(); clearTimeout(timer);
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    const note = (t) => { ui.note.textContent = t; };
    if (!SR) { note('Voice needs the phone\'s speech recognition. Type your question instead.'); return; }
    try { if (speakOn() && window.speechSynthesis) { const u = new SpeechSynthesisUtterance(' '); u.volume = 0; speechSynthesis.speak(u); } } catch (_) { /* an iPhone talks only after one started by a tap */ }
    speaker();
    let r, heard = '';
    try { r = new SR(); r.lang = 'en-US'; r.interimResults = true; r.maxAlternatives = 1; } catch (_) { note('Voice is not available here. Type your question instead.'); return; }
    rec = r; mark(true); note('Listening…');
    r.onspeechstart = () => { if (stage()) stage().level(.8); };          // his real voice, as the phone reports it: no second microphone is opened
    r.onresult = (e) => { let t = '', fin = false; for (let i = 0; i < e.results.length; i++) { t += e.results[i][0].transcript; if (e.results[i].isFinal) fin = true; } if (one(t) !== heard && stage()) stage().level(1); heard = one(t); ui.input.value = heard; if (fin && rec === r) stop(); };
    r.onerror = (e) => { const k = e && e.error; note(/not-allowed/.test(k) ? 'The microphone is blocked: iPhone Settings, Privacy, Microphone, allow Safari / Olympus.' : k === 'no-speech' ? 'I did not hear anything. Tap the mic and speak.' : k === 'aborted' ? '' : 'Voice stopped. Tap the mic to try again.'); if (rec === r) stop(); };
    r.onend = () => { if (rec === r) stop(); if (heard && ui.input.value === heard) { const q = heard; heard = ''; ui.input.value = ''; note(''); ask(q, true); } };
    try { r.start(); } catch (_) { rec = null; mark(false); note('Voice could not start. Tap the mic to try again.'); }
  }

  if (onPhone) ui.note.textContent = PHONE;
  ui.page.textContent = HERE.name; chips(own());
  const H0 = get(HKEY); if (Array.isArray(H0) && H0[0] && typeof H0[0].q === 'string' && typeof H0[0].a === 'string') show(H0[0]);
  if (!onPhone) brain();                                            // warm while he reads the questions
  return {
    ask, mic,
    /** he tapped a number and wants to talk about it */
    about(x, e) {
      focus = { x, e }; seq++; hush(); clearTimeout(timer); ui.note.textContent = '';
      show({ q: `${e.title || 'This number'}: ${x.value}`, a: e.j ? e.j.t : e.what, private: true });
      chips(['What does it mean?', e.moves ? 'What moves it?' : 'Is it good or bad?', 'Where does it come from?']); if (stage()) stage().show(null); face('answer'); timer = setTimeout(() => face('idle'), 2600);
    },
    opened() {
      if (!onPhone) setTimeout(() => brain().then((J) => J && J.warm && J.warm()), 350);      // after the sheet has slid up: his first answer is ready when he is
      const w = picked(); if (w) chips([`What does “${w}” mean?`].concat(own()));
      ui.page.textContent = page().name; const n = get('jarvis.any.tip.v1', localStorage) || 0;
      if (n < 3 && !ui.note.textContent) { ui.note.textContent = 'New: hold a finger on any number, on any page, and I explain it right there.'; put('jarvis.any.tip.v1', n + 1, localStorage); }
      const H = get(HKEY); if (seq === 0 && Array.isArray(H) && H[0] && ui.box.hidden) show(H[0]); if (!last) { last = 1; remember(); } },
    closed() { focus = null; hush(); if (rec) { rec.onend = null; stop(); } },
  };
}
