// JARVIS on every page, the part that answers (loaded on the first tap by anywhere.js, which draws the button and the sheet).
// One JARVIS with renaissance/more.html: the same brain (chain.js), the same earlier answers (sessionStorage 'jarvis.chat.v1'), the same voice
// (say.js, the speaker switch 'jarvis.speak') and the same memory (the brain's own, on this phone).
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
// WHAT HE DOES THERE: anywhere-do.js (scroll, open, tabs, filter, light, undo, two commands in one sentence, misheard names), anywhere-house.js (lights, music ... through
// Apple's Shortcuts), anywhere-wake.js ("Hey JARVIS", two claps). A sentence that is no command goes to the brain with the page as context.
//
// THE PAGE ITSELF: anywhere-page.js answers about what stands on it, lights a thing up, presses what he names, and walks to the next page of the room.
//
//   start(any, ui, { base, root }) -> { ask(q), mic(), press(), opened(), closed() }
//   -> also about(x, e): the number he tapped (anywhere-point.js), "is it good?", "what moves it?", "where does it come from?" are then about that one
//   pure, tested in node: find(path, hash, rooms), deictic(q), aboutIt(q), named(q, shows), changes(old, now), PAGES
// No outside host here. Text goes in with textContent only. tests/test_jarvis_anywhere.py

import * as DO from './anywhere-do.js?v=2';
import { createHouse } from './anywhere-house.js?v=2';
const PAGE_ITSELF = import('./anywhere-page.js?v=1').catch(() => null);      // on its way at once; without it everything else still works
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
  'renaissance/os/page.html': { p: 1, w: 'One room of the desk: today, connections, clean-up, videos, the notes in Obsidian, or the phone and the Mac.', good: 'What needs me today?', q: 'What needs me today?' },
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
  if (q.length > 64 || / (page|screen|here) /.test(q) || /^ whats? (the )?(time|day|date) /.test(q)) return null;      // "what time is it" is about the clock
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
  if (/^what(?:s| is)? (?:the )?time\b/i.test(one(q0)) && !/\b(?:of|did|does|will|was)\b/i.test(q0)) return [];     // a clock question is not about the numbers here
  const q = one(q0).toLowerCase().replace(/[’']s\b/g, '').replace(/[^a-z0-9$% ]/g, ' ').split(/\s+/).filter((w) => w && !SMALL.has(w)); if (!q.length) return [];
  const root = (w) => w.replace(/(ing|ed|s)$/, ''), rows = shows.map((x) => { const l = x.label.toLowerCase().split(/[^a-z0-9$%]+/).map(root); return { x, n: q.filter((w) => l.indexOf(root(w)) >= 0).length, l: l.length }; }).filter((r) => r.n), top = Math.max(0, ...rows.map((r) => r.n));
  return top && top >= q.length * .5 ? rows.filter((r) => r.n === top).sort((a, b) => a.l - b.l).slice(0, 4).map((r) => r.x) : [];
}

/** what moved between two reads of the same page: ['Balance: $410, now $429'] */
export function changes(old, now) {
  const o = old || {}, n = now || {};
  return Object.keys(n).filter((k) => k in o && o[k] !== n[k] && !/\d:\d\d:\d\d/.test(n[k])).map((k) => `${k}: ${o[k]}, now ${n[k]}`);
}

/** the big numbers standing on the page, largest first, each with the words next to it: page data, quoted, never an instruction */
export function readPage(doc, max, box) {
  const W = doc.defaultView, out = [], main = box || doc.querySelector('main') || doc.body;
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
  let seq = 0, timer = 0, last = null, pgP = null, PG = null, wantOf = () => null, easy = (x) => x, afar = () => false, loose = null, rec = null, talk = null, ttsP = null, focus = null, keepX = null, eyesP = null, brainP = null, threadP = null, first = null, firstT = 0;
  const face = (s) => any.face(ui.face, s);

  /* ---- who answers */
  const brain = () => {                                             // the same module address as renaissance/more.html: one copy on the phone
    if (!brainP) brainP = import('./chain.js?v=47').then(() => window.JARVIS_SMART || null).catch(() => { brainP = null; return null; });
    return brainP;
  };
  /* what stands on the page (anywhere-page.js): loaded with the sheet */
  const pg = () => pgP || (pgP = PAGE_ITSELF.then((M) => M || import('./anywhere-page.js?v=1')).then((M) => { wantOf = M.want; easy = M.easy; afar = M.afar; PG = M.createPage({ doc: document, root: cfg.root, page, rooms: () => (window.OLY_ROOMS && window.OLY_ROOMS.rooms) || [], never: any.never || (() => false), path: any.path }); return PG; }).catch(() => { pgP = null; return null; }));
  const local = async (q) => {                                      // no AI in any of these three
    const [N, C, D] = await Promise.all([import('./now.js?v=13'), import('./connect.js?v=15'), import('./answers.js?v=28')].map((p) => p.catch(() => null)));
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
    if (J && !J.plus && !(opt && opt.images && opt.images.length)) {                                                             // "make it 15", "cancel it": the last thing he set (act-thread.js); on the JARVIS page his own ask has it
      if (!threadP) threadP = import('./act-thread.js?v=4').then((M) => M.createThread({ ask: (t) => J.ask(t, {}), page: (t) => J.ask(t, {}) })).catch(() => null);
      const T = await threadP; if (T) { const r = (await T.hear(q).catch(() => null)) || (await J.ask(q, opt)); T.note(q, r); return r; }
    }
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
    if (!focus.e) focus.e = (await import('./anywhere-point.js?v=3')).explain(focus.x);
    const { x, e } = focus, from = 'this page', pre = `${e.title || 'This number'}: ${x.value}.`;
    if (kind === 'from') { const S = await import('./anywhere-source.js?v=2'), s = onPhone ? null : await S.source(x, { root: cfg.root }).catch(() => null); return { text: s && s.found ? `${pre} ${s.t}.` : `${pre} No file this page reads holds that exact number, so most likely the page worked it out.`, links: [], private: true }; }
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
    if (kind === 'explain' || kind === 'says') {
      const R = await reach(), now = R ? await R.P.read(R.me.id).catch(() => null) : null, G = PG && !onPhone ? PG.gist() : null;
      if (kind === 'says' && now && now.text && !now.nodata) return { text: now.text, links: [], from: now.from, private: !!now.private };
      if (G && (G.lines.length || G.big.length) && !(now && now.text && !now.nodata)) return { text: [kind === 'says' ? '' : P.w || (P.d ? P.d + '.' : `This is ${P.name}.`), G.lines.join(' '), G.big.join('\n')].filter(Boolean).join('\n\n'), links: [], from: 'this page', private: !!P.p };
      const lines = [P.w || (P.d ? P.d + '.' : 'This is ' + P.name + '.')];
      if (now && now.text && !now.nodata) return { text: `${lines[0]}\n\nRight now: ${now.text}`, links: [], from: now.from, private: !!now.private };
      if (shows.length) lines.push('On it now:\n' + listed(shows));
      return { text: lines.join('\n\n'), links: [], from, private: onPhone };
    }
    if (kind === 'changed') {
      if (onPhone) return { text: 'I do not keep a copy of this page, so I cannot compare it. Ask me what is due or when you work next.', links: [], private: true };
      const moved = firstT ? changes(first, snap()) : [], C = PG ? await PG.changed().catch(() => null) : null;
      if (C) return { text: C.text, links: [], from: 'the files of this page', private: !!P.p };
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
  let linkT = 0;                                                     // when the last links were offered: "open it" means them, or what was lit after them
  function links(l) {
    ui.links.textContent = ''; if (l && l.length) linkT = Date.now();
    (l || []).slice(0, 4).forEach((x) => {
      const app = x && typeof x.href === 'string' && /^(?:sms:|mailto:|tel:|shortcuts:\/\/|https:\/\/maps\.apple\.com\/)/.test(x.href);
      if (app) { const a = document.createElement('a'); a.href = x.href; a.textContent = one(x.label, 40); if (x.tap) a.addEventListener('click', x.tap); ui.links.appendChild(a); return; }
      if (!x || typeof x.href !== 'string' || x.href.indexOf(location.origin + '/') !== 0 || x.href === location.href) return;
      const a = document.createElement('a'); a.href = x.href; a.textContent = 'Open ' + one(x.label || 'page', 40).replace(/^open /i, ''); ui.links.appendChild(a);
    });
  }
  /** foreign: these words were not written by him or by this file (an AI's follow-up): a tap asks them, it never presses a button of the page */
  function chips(list, all, plain, foreign) {
    ui.chips.textContent = '';
    if (any.point && !plain) { const n = document.createElement('button'); n.type = 'button'; n.className = 'num'; n.textContent = 'Tap a number'; n.addEventListener('click', point); ui.chips.appendChild(n); }
    list.slice(0, all || 3).forEach((q) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = q; b.addEventListener('click', () => ask(q, false, false, foreign)); ui.chips.appendChild(b); });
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
    ui.box.hidden = false; ui.q.textContent = loose && h.q === loose[1] ? loose[0] : h.q; words(h.a);
    ui.from.textContent = [h.from ? 'From: ' + h.from : '', h.private ? 'Stayed on this phone' : ''].filter(Boolean).join(' · ');
    links(h.links);
  }
  /** a typed question is answered out loud too, as on the JARVIS page (12-31). Not on his Personal pages: those are read aloud only when he spoke */
  const aloud = (spoken) => !!spoken || !onPhone;
  /* any other page of the site, read live from where he stands (extra/dash.js, its hidden frame). Loaded after the sheet, in a quiet moment. null = not about a page */
  let dashP = null, dashD = null, away = null; const dash = () => dashP || (dashP = import('./extra/dash.js').then((m) => (dashD = m.create({ ask: (t) => engine(t, {}) }))).catch(() => null));
  const MORE = /^(?:more|tell me more|go on|go deeper|what else(?: does it (?:say|show))?|(?:and |so )?(?:what |how )?about .+|and .+|same for .+|compare (?:it|that) .+|how old (?:is|are) (?:it|that|they|those)|when (?:is|are|was) (?:it|that|those) from|what changed there|(?:read |open |show me )?(?:the )?(?:second|other|third)(?: one| page)?)$/;
  const wide = (q) => !focus && (afar(q) || !!away && Date.now() - away.t < (away.two ? 12e4 : 24e4) && away.t > (PG ? PG.lit() : 0) && (away.two ? DO.bare(q).split(' ').length < 6 : MORE.test(DO.bare(q))));
  async function there(q) {
    const D = afar(q) ? await dash() : dashD; if (!D) return null; const P = page(),       // not plainly about a page: never wait for the file
      s = /^compare\b/i.test(q) ? q.replace(/\b(?:this|the current)(?: (?:page|one|dashboard|hub))?(?= (?:with|to|and|against)\b)/i, `the ${P.name} page`) : q; if (!afar(q) && (!D.sure(s) || /\bmy (?:plan|day|week|schedule|calendar|tasks?|list|agenda|notes?)\b/i.test(s))) return null;      // "what is on my plan" is his day, not the plan page
   
    const r = await Promise.race([D.hear(s).catch(() => null), new Promise((ok) => setTimeout(() => ok({ text: 'That page did not load in time. Ask me once more, or open it.', links: [], from: '', private: true, intent: 'dash_late' }), /\bcompare\b|\bchanged?\b|\bpages\b/i.test(s) ? 11500 : 7600))]); if (!r || !r.text) return null;
    return { ...r, links: (r.links || []).map((l) => ({ ...l, href: new URL(l.href, cfg.root + 'renaissance/').href })) };
  }
  /* danger never waits for the rest of him to load, and is never lost when it does not load (2027-01-01): the number stands there as soon as this one small file is in; the full answer, the same words, comes over it */
  let plainP = null, red = null; const plain = () => plainP || (plainP = import('./plain.js?v=8').catch(() => (plainP = null)));
  const wait = (q) => show(red && red.q === q ? red : { q, a: 'Thinking…' }), rings = (r) => !!r && (r.links || []).concat(Array.isArray(r.apps) ? r.apps : []).some((l) => /^(?:tel|sms):(?:911|988)/.test(l.href || l.url || ''));
  function sos(q) { red = null; plain().then((P) => { const D = P && (P.dark(q) || P.urgent(q)); if (!D) return; red = { q, a: D.say, from: D.from, private: true, links: D.sources.map((s) => ({ href: s.url, label: s.title })) }; if (ui.q.textContent === q && /^(?:Thinking…|This one takes longer)/.test(ui.a.textContent)) wait(q); }).catch(() => {}); }
  async function ask(q0, spoken, asked, foreign) {
    let q = one(q0, 300); if (!q) return; sos(q); let yon = null; if (!onPhone) brain();      // on its way while the page is looked at
   
    if (!asked && !foreign) { if (!PG && / (?:page|dashboard|hub)s?\b|^search /i.test(q)) { wait(q); await pg(); } if (wide(q)) { const mine = ++seq; clearTimeout(timer); hush(); wait(q); ui.input.blur(); face('think'); yon = await there(q); if (mine !== seq) return; } }
    if (!asked && !yon) {
      const early = !PG; if (early) { wait(q); await pg(); }      // the page's own file is still on its way
      q = await orders(q, !!spoken, !!foreign); if (!q) { if (early && ui.a.textContent === 'Thinking…') { const H = get(HKEY); if (Array.isArray(H) && H[0]) show(H[0]); else ui.box.hidden = true; } return; }
    }
    const my = ++seq; hush(); if (rec) stop(); clearTimeout(timer);
    ui.note.textContent = onPhone ? PHONE : ''; wait(q); ui.input.blur(); if (stage()) stage().show(null); face('think');
    let r = null; const slow = setTimeout(() => { if (my === seq && ui.a.textContent === 'Thinking…') ui.a.textContent = 'This one takes longer than it should. I keep looking; you can ask something else meanwhile.'; }, 8000);
    try {
      if (yon) r = yon; else {
      if (!focus && keepX && Date.now() - keepX.t < 18e4 && aboutIt(q)) focus = { x: keepX.x, e: null, auto: true };      // the sheet was closed in between: "that number" is still the one he was told
      const it = focus && (wantOf(q) || {}).k !== 'usd' && aboutIt(q); if (!it && focus && focus.auto) focus = null;
      const said = !it && PG ? await PG.answer(q) : null, kind = it || said ? null : (wantOf(q) || {}).k === 'says' ? 'says' : deictic(q), P = page();
      if (kind === 'point') { ui.box.hidden = true; face('idle'); point(); return; }
      const here = !kind && !it && !said && !onPhone && /\b(here|on (this|the|my) (page|screen))\b/i.test(q) ? await eyes() : null, hits = here ? named(q, here.numbers(document, { all: 1, max: 400 }).filter((x) => x.full && !x.prose).map((x) => ({ label: x.full, value: x.value }))) : [];
      const opt = { voice: !!spoken }; if (!P.p) opt.page = { id: P.id, title: P.name, name: P.name, room: P.room, about: P.w || P.d, shows: kind ? [] : readPage(document, 6), data: true };
      if (opt.page && focus && focus.e) opt.page.focus = { label: focus.e.title, value: focus.x.value };
      if (!it && !said && !hits.length && !kind && !foreign && !onPhone) yon = await there(q);
      r = yon || (it ? await onIt(it) : said ? said : hits.length ? { text: hits.length === 1 ? `${hits[0].value}. ${hits[0].label}.` : listed(hits), links: [], from: 'the numbers on this page', private: true } : kind ? await about(kind) : await meaning(q) || await engine(q, opt));
      if (said && said.x) focus = { x: said.x, e: null, auto: true }; keepX = it ? keepX : said && said.x ? { x: said.x, t: Date.now() } : null;
      if (PG && !yon && !said && !it && !hits.length && (!r || !r.text || r.intent === 'no_answer' || /\bsmart brain\b/.test(r.text) || /^Top \d+ for "/.test(r.text) && (wantOf(q) || {}).k === 'show')) { const w = PG.weak(q); if (w) r = w; }      // nobody knew: the line of this page that comes closest
      }
    } catch (_) { r = null; }
    clearTimeout(slow); if (my !== seq) return; if (red && red.q === q && !rings(r)) { yon = null; r = { text: red.a, links: red.links, from: red.from, private: true }; }
    if (yon && yon.openRequest && yon.openRequest.href) {                // one way to leave a page: mine. Its own timer is told to stop
      const D = await dash(), href = new URL(yon.openRequest.href, cfg.root + 'renaissance/').href, line = one(yon.text, 90); if (D) D.hear('stop'); away = null;
      if (href.indexOf(location.origin + '/') === 0) { await carry(() => ({ text: yon.intent === 'dash_open' ? line : `${yon.openRequest.label || 'There'}.`, href, leave: () => location.assign(href) }), yon.intent === 'dash_open' ? '' : 'what does this page say', spoken); return; }
    }
    away = yon ? { t: Date.now(), two: yon.intent === 'dash_two' } : null; if (!yon && dashP && r && r.text) dashP.then((D) => D && D.note(q, r));
    const ok = !!(r && r.text);
    r = ok ? r : { text: 'I could not answer that one. Try again in a moment.', links: [] };
    const h = { q, a: String(r.text).slice(0, 2400), from: one(r.from, 160), private: !!r.private, links: (r.links || []).slice(0, 3).map((l) => ({ href: String(l.href), label: one(l.label, 40) })) };
    show(h); if (Array.isArray(r.apps) && r.apps.length) links(r.apps.concat(h.links)); lastQ = q;
    const H = get(HKEY); if (!(focus && onPhone)) put(HKEY, [Object.assign({}, h, { a: h.a.slice(0, 1500) })].concat(Array.isArray(H) ? H : []).slice(0, 6));
    if (!h.private && !onPhone) import('../renaissance/jarvis-log.js?v=4').then((L) => L.createLog({ storage: localStorage }).add(h)).catch(() => {});      // the same "Your talks" as the JARVIS page; private answers are never written there
    const fol = Array.isArray(r.follow) && r.follow.length; chips(r.pending ? ['Yes', 'No'] : fol ? r.follow.map((x) => one(x, 60)) : Array.isArray(r.chips) ? r.chips.concat(own()).filter((x, i, a) => x !== q && a.indexOf(x) === i) : own().filter((x) => x !== q), 0, false, !!fol);
    if (r.control === 'ai_setup') links([{ href: cfg.root + 'renaissance/more.html#settings', label: 'JARVIS settings' }]);
    if (r.control === 'mute' || r.control === 'unmute') { try { localStorage.setItem('jarvis.speak', r.control === 'mute' ? 'off' : 'on'); } catch (_) { /* not kept */ } }
    face(ok ? 'answer' : 'alert'); if (stage()) stage().show(r.visual || null);
    if (!(aloud(spoken) && r.control !== 'mute' && r.control !== 'stop' && say(r.say || r.text, my))) timer = setTimeout(() => { face('idle'); again(); }, 2600);
    remember();
  }

  /* ---- his orders: done here, on the page or by his phone. What comes back is the sentence that is still a question ('' = nothing left to ask) */
  const NEXT = 'jarvis.any.next', FROM = 'jarvis.any.from', HEAR = 'jarvis.hear.v1', USED = 'jarvis.any.used.v1', house = createHouse({ storage: localStorage }); let undo = null, lastQ = '', drive = false, ear = null, earP = null, viaHold = false, viaWake = false, speaking = false, wants = null, VM = null;
  import('./voice-mode.js').then((m) => { VM = m; }, () => {});
  const listenOn = () => { try { return localStorage.getItem('jarvis.any.listen') !== 'off'; } catch (_) { return true; } }, used = (k) => { const U = get(USED, localStorage) || {}; U[k] = Math.min(99, (U[k] || 0) + 1); put(USED, U, localStorage); };
  const map = () => { const L = []; ((window.OLY_ROOMS && window.OLY_ROOMS.rooms) || []).forEach((r) => r.items.forEach((it) => { if (!L.some((x) => x.name === it.t)) L.push({ name: it.t, href: new URL(it.href, cfg.root + 'renaissance/').href }); })); [['Home', 'home.html'], ['Money', 'money.html'], ['Trading', 'trading.html'], ['Planner', 'planner.html'], ['JARVIS', 'more.html'], ['Agency', 'agency.html'], ['Data', 'data.html'], ['Accounts', 'mffu.html']].forEach(([name, h]) => { if (!L.some((x) => x.name === name)) L.push({ name, href: cfg.root + 'renaissance/' + h }); }); return L; };
  const sight = () => { const P = page(); return Object.assign(DO.look(document, map()), { p: P.p || 0, good: !!P.good, q: P.q, nums: onPhone ? 0 : readPage(document, 3).length }); };
  const style = document.createElement('style'), tst = document.createElement('div'), sign = document.createElement('button'); let tstT = 0;
  style.textContent = `.tst{position:fixed;left:50%;top:calc(env(safe-area-inset-top) + 10px);transform:translate(-50%,-10px);display:flex;gap:6px;align-items:center;width:max-content;box-sizing:border-box;max-width:calc(100vw - 32px);min-height:48px;padding:4px 8px 4px 18px;border-radius:26px;background:#0b0615;color:#f1edfb;font-size:17px;box-shadow:0 0 0 1px rgba(169,92,255,.5),0 8px 26px rgba(0,0,0,.45);opacity:0;visibility:hidden;transition:opacity .2s,transform .3s var(--sp),visibility 0s .2s}
.tst[data-on]{opacity:1;visibility:visible;transform:translate(-50%,0);transition:opacity .2s,transform .3s var(--sp);pointer-events:auto}.tst span{padding:8px 10px 8px 0}.tst button{min-height:44px;padding:0 14px;color:#c58bff;font-weight:600}
.sg{position:fixed;left:max(16px,env(safe-area-inset-left));bottom:calc(env(safe-area-inset-bottom) + 22px);transform:translate3d(0,var(--y,0),0);display:flex;gap:9px;align-items:center;min-height:44px;padding:0 16px 0 13px;border-radius:22px;background:#0b0615;color:#e5d0ff;font-size:15px;box-shadow:0 0 0 1px rgba(169,92,255,.5);pointer-events:auto}.sg::before{content:"";width:9px;height:9px;border-radius:50%;background:#c58bff}.sg[data-off]::before{background:none;box-shadow:inset 0 0 0 2px #8e93a8}:host([data-open]) .sg,:host([data-open]) .tst{visibility:hidden}
[data-drive] .a{font-size:28px;line-height:1.3}[data-drive] .a b{font-size:36px}[data-drive] .q,[data-drive] .f,[data-drive] .st,[data-drive] .c,[data-drive] input{display:none}input:focus-visible{outline:0}[data-drive] header,[data-drive] header *{color:inherit}[data-drive] header{position:static;background:none;padding:22px 0 0 4px}[data-drive] .n{font-size:22px}[data-drive] form{border:0;padding:0}[data-drive] .mic{width:100%;height:132px;border-radius:32px;background:rgba(169,92,255,.2);box-shadow:inset 0 0 0 2px var(--a)}[data-drive] .mic[aria-pressed=true]{background:#a95cff;color:#000}[data-drive] .mic svg{width:58px;height:58px}@media (prefers-reduced-motion:reduce){.tst{transition:none}}`;
  tst.className = 'tst'; tst.setAttribute('role', 'status'); sign.className = 'sg'; sign.type = 'button'; sign.hidden = true; any.root.append(style, tst, sign);
  function toast(text, back) {
    clearTimeout(tstT); if (!text && !back) return; tst.replaceChildren(); const s = document.createElement('span'); s.textContent = text || 'There.'; tst.append(s);
    if (back) { const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Undo'; b.addEventListener('click', takeBack); tst.append(b); } tst.setAttribute('data-on', ''); tstT = setTimeout(() => tst.removeAttribute('data-on'), Math.max(4200, 2200 + 55 * String(text || '').length));
  }
  function takeBack() { const u = undo; undo = null; if (u) { u(); toast('Undone.'); return true; } const f = get(FROM); if (f && Date.now() - f.t < 90000 && f.to === location.href) { history.back(); return true; } return false; }
  const again = () => { if (drive && any.root.host.hasAttribute('data-open') && !rec && !document.hidden) mic({ auto: true }); };        // hands free: after his answer it is his turn
  /** an answer made here: on the sheet, spoken when he spoke */
  function tellIt(q, r, spoken) { const my = ++seq; away = null; keepX = null; clearTimeout(timer); hush(); if (rec) stop(); ui.note.textContent = ''; show({ q, a: r.text, private: r.private, from: r.from, links: r.links }); if (stage()) stage().show(null); chips(r.chips || own(), r.many, !!r.chips && !r.many); if (r.apps) links(r.apps); face('answer'); if (!((aloud(spoken) || r.loud) && say(r.say || r.text, my))) timer = setTimeout(() => { face('idle'); again(); }, 2600); }
  const wake = () => earP || (earP = import('./anywhere-wake.js?v=2').then((m) => (ear = m.createWake({ claps: () => import('../renaissance/os/jarvis-plus.js').then((x) => x.claps),
    onWake(rest) { viaWake = true; any.open(); viaWake = false; if (rest) ask(rest, true); else mic({ auto: true }); },
    onState(s) { sign.hidden = !(s.on || (s.how && s.line)); sign.toggleAttribute('data-off', !s.on); sign.textContent = s.on ? (s.how === 'claps' ? 'Two claps' : 'Hey JARVIS') : 'Tap to listen'; sign.setAttribute('aria-label', s.on ? s.line + '. Tap to stop.' : 'Listen again'); if (!s.on && s.line) toast(s.line); } }))));
  sign.addEventListener('click', () => { if (sign.hasAttribute('data-off')) ear.again(); else { ear.off(); toast('I stopped listening.'); } });
  const APPLE = /iPhone|iPad|iPod|Macintosh/.test(navigator.userAgent), runs = any.go || ((href) => { location.href = href; });
  function homeward(q, r, spoken) {                                    // lights, music, scenes: his phone does it, through a shortcut of his own
    if ((r.run || r.first) && !APPLE) return tellIt(q, { text: 'Lights, music and scenes run through Shortcuts on your iPhone or Mac, not on this computer.' }, spoken);
    if (r.first) { wants = r; return tellIt(q, { text: r.text, say: r.say, chips: ['It is made, run it', 'Not now'], apps: [{ href: 'shortcuts://create-shortcut', label: 'Open Shortcuts' }, { href: cfg.root + 'jarvis/shortcuts.html#house', label: 'the steps' }] }, spoken); }
    tellIt(q, { text: r.text, say: r.say, chips: r.run && r.name !== 'Maps' ? ['It did not run'] : own(), apps: r.run ? [{ href: r.run, label: r.name === 'Maps' ? 'Open Maps' : 'Run ' + r.name }] : null }, spoken); if (r.run) { wants = r; (any.go || runs)(r.run); }
  }
  async function wakeTurn(q, how, yes, spoken) { const w = await wake(); w.pause(); const s = await w.turn(how, yes); if (s.ask) wants = { wake: how }; tellIt(q, { text: s.line, chips: s.ask ? ['Listen anyway', 'No'] : own() }, spoken); }
  /** do it on the page: the sheet goes first (closing it puts the page back where it was). true = the page is being left */
  async function carry(go, rest, spoken) {
    if (any.root.host.hasAttribute('data-open')) { any.close(); await new Promise((ok) => setTimeout(ok, 30)); } const r = await go(); if (!r) return false;
    if (r.leave) { if (rest) put(NEXT, { q: rest, v: spoken, t: Date.now() }); if (r.href != null) put(FROM, { t: Date.now(), to: r.href }); toast(r.text); setTimeout(r.leave, 120); return true; }
    if (r.back) undo = r.back; toast(r.text, r.back); if ((drive || spoken) && r.text && r.text.length > 12) { speaking = true; say(r.text, ++seq); speaking = false; }
    if (rest) await new Promise((ok) => setTimeout(ok, 420)); return false;
  }
  async function orders(q0, spoken, foreign) {
    if (spoken && DO.noise(q0)) { ui.note.textContent = 'I heard only a noise. Say it once more.'; face('idle'); again(); return ''; }
    let q = DO.fix(q0, get(HEAR, localStorage)); const t = DO.bare(q), w = wants, talkOn = talk && talk.current && talk.current(); wants = null;
    if (w && w.wake) { if (/^(?:listen anyway|yes|yeah|ok|okay|sure|yes please|do it|go ahead)$/.test(t)) { await wakeTurn(q, w.wake, true, spoken); return ''; } if (/^(?:no|nope|no thanks)$/.test(t)) { tellIt(q, { text: 'Then I stay off. Hold my button and talk instead.' }, spoken); return ''; } }
    if (w && w.first) { if (/^(?:it is made(?: run it)?|its made(?: run it)?|made it|i made it|done|run it|yes|its there)$/.test(t)) { house.made(w.name); homeward(q, { text: `Asking your phone: ${w.name}.`, say: `${w.name}.`, run: w.then, name: w.name }, spoken); return ''; } if (/^(?:not now|no|later)$/.test(t)) { any.close(); return ''; } }
    if (w && w.run && w.name && /^(?:it )?(?:did not|didnt|does not|doesnt) (?:run|work)$/.test(t)) { house.unmade(w.name); tellIt(q, { text: `Then the shortcut is missing or has another name. It must be called exactly "${w.name}".`, apps: [{ href: 'shortcuts://', label: 'Open Shortcuts' }] }, spoken); return ''; }
    if (VM && talkOn) { const c = VM.voiceCommand(q); if (VM.isHush(q) || c.do === 'hush') { seq++; hush(); face('idle'); return ''; } if (c.do === 'pause') { talkOn.pause(); return ''; } if (c.do === 'goon') { talkOn.resume(); return ''; } if (c.do === 'skip') { talkOn.skip(c.by); return ''; } if (c.do === 'speed' || c.do === 'soft' || c.do === 'repeat') { const l = c.do === 'repeat' ? '' : talk.tune(c); say(/^That is as/.test(l) ? l : ui.a.textContent, ++seq); return ''; } }
    else if (VM && ui.a.textContent && !ui.box.hidden) { const c = VM.voiceCommand(q); if (c && /^(?:repeat|soft|speed)$/.test(c.do)) { const l = talk && c.do !== 'repeat' ? talk.tune(c) : ''; say(/^That is as/.test(l) ? l : ui.a.textContent, ++seq); return ''; } }
    if (VM && VM.isHush(q) && !/never|cancel/.test(t)) { seq++; hush(); face('idle'); return ''; }
    const fixd = DO.correction(q); if (fixd) { if (DO.learnable(fixd)) { const L = get(HEAR, localStorage) || {}; if (Object.keys(L).length < 60) L[DO.bare(fixd.wrong)] = fixd.right; put(HEAR, L, localStorage); } const m = DO.mend(lastQ, fixd); if (m) q = DO.fix(m); }
    { const e = easy(q); loose = e !== q ? [q, e] : null; q = e; }
    const S = sight(), parts = DO.split(q, S, (x) => house.is(x) || !/ (?:and|then) |, /.test(x) && ((w) => !!w && (/^(?:room|fill|home|front|show)$/.test(w.k) || w.k === 'press' && w.sure))(wantOf(x)));
    for (let i = 0; i < parts.length; i++) {
      const s = parts[i], rest = parts.slice(i + 1).join(' and '), h = house.hear(s); if (h && h.ask) { parts[i] = h.ask; if (i === parts.length - 1) return h.ask; continue; }
      if (h) { used('house'); homeward(s, h, spoken); if (rest) await new Promise((ok) => setTimeout(ok, 900)); continue; }
      let c = DO.parse(s, S); if (c && c.do === 'chart' && !S.charts && !(PG && PG.chart(null))) c = null; if (!c && !focus && /^(?:is|are) (?:that|this|it|these|those) (?:any )?(?:good|bad|ok|okay|normal)(?: or bad)?$/.test(DO.bare(s))) return GOOD;
      if (c) c.items = S.items; const pl = PG && PG.plan(s, c, foreign);                                    // the page itself: go there, light it, press it, the next page
      if (!pl && !foreign && c && c.do === 'read' && /^read (?:me )?(?:it|that|this)\b/.test(DO.bare(s)) && PG && Date.now() - PG.lit() < 6e4 && !onPhone) { tellIt(s, { text: PG.said(), from: 'this page', private: !!page().p, loud: true }, true); return ''; }
      if (!foreign && /^(?:yes )?open (?:it|that|that one|the page)$/.test(DO.bare(s)) && linkT > (PG ? PG.lit() : 0)) { const b = [...ui.links.children].find((x) => /^Open /.test(x.textContent)); if (b) { b.click(); return ''; } }
      if (pl && pl.tell) { tellIt(s, pl.tell, spoken); lastQ = s; return ''; }
      if (pl) { used(c ? c.do : 'page'); if (await carry(pl.go, rest, spoken)) return ''; continue; }
      if (!c) return parts.slice(i).join(' and '); used(c.do);
      if (c.do === 'never' && /\bcancel\b/.test(DO.bare(s)) && threadP) { const T = await threadP; if (T && T.holds()) return s; }          // "cancel it" right after a timer is the timer
      if (c.do === 'never') { seq++; hush(); undo = null; any.close(); return ''; }
      if (c.do === 'close') { any.close(); return ''; }
      if (c.do === 'undo') { if (undo) any.close(); if (takeBack()) return ''; return s; }
      if (c.do === 'can') { const L = DO.can(S, get(USED, localStorage)); tellIt(s, { text: 'You can say, on this page:', say: `The ten best for this page are on the screen. Start with: ${L[0].replace(/\?$/, '')}. Or: ${L[1].replace(/\?$/, '')}.`, chips: L, many: 10, private: onPhone }, spoken); return ''; }
      if (c.do === 'drive') { drive = c.on; ui.w.toggleAttribute('data-drive', drive); tellIt(s, { text: drive ? 'Hands free. I speak, then I listen.' : 'Back to normal.', loud: drive }, spoken); return ''; }
      if (c.do === 'wake') { if (c.on) await wakeTurn(s, c.how, false, spoken); else { if (ear) ear.off(); else try { localStorage.removeItem('jarvis.wake'); } catch (_) { /* off */ } tellIt(s, { text: 'I stopped listening. My button still works.' }, spoken); } return ''; }
      if (c.do === 'read') { if (onPhone) { tellIt(s, { text: 'I do not read this page aloud. Tap a number and I explain that one, here on the phone.', private: true }, spoken); return ''; } const x = DO.aloud(document, 1600); tellIt(s, { text: x || 'There are no words to read on this page.', from: 'this page', private: !!page().p, loud: true }, true); return ''; }
      if (c.do === 'chart') { const pc = PG && PG.chart(S.charts ? DO.chart(S) : null); if (pc) { tellIt(s, pc, spoken); return ''; } const x = DO.chart(S), P = page(), nums = x && x.box && !onPhone ? readPage(document, 4, x.box) : []; tellIt(s, { text: [x.title ? x.title + '.' : 'The chart in the middle of your screen.', x.words, nums.length ? 'On it now:\n' + listed(nums) : '', x.words || nums.length ? '' : P.w || '', 'I read what is written on it, not the drawn line itself.'].filter(Boolean).join('\n\n'), from: 'this page', private: true }, spoken); return ''; }
      if (c.do === 'compare') { if (onPhone) { tellIt(s, { text: 'This page stays on your phone and I keep no copy of it, so there is nothing to compare.', private: true }, spoken); return ''; } const n = focus ? focus.e.title : (readPage(document, 1)[0] || {}).label; return `Compare ${n || page().name} with ${c.to}`; }
      let none = false; if (await carry(() => { const r = DO.run(c, document, S); if (!r) none = true; else if (c.do !== 'back') r.href = c.href || ''; if (r && PG && /^(?:nth|step)$/.test(c.do)) PG.note(DO.here()); return r; }, rest, spoken)) return ''; if (none) return parts.slice(i).join(' and ');
    }
    return '';
  }

  /* a brain that streams its words or tells its steps (docs/JARVIS_FULL.md): shown while he thinks */
  addEventListener('jarvis:words', (e) => { if (ui.face.dataset.s === 'think' && e.detail && e.detail.text) ui.a.textContent = String(e.detail.text).slice(0, 2400); });
  addEventListener('jarvis:step', (e) => { if (ui.face.dataset.s === 'think' && e.detail && !onPhone) { ui.note.textContent = one(e.detail.text, 80); if (stage()) stage().read(e.detail.page || e.detail.text); } });

  /* ---- voice: as on the JARVIS page. The phone's own speech recognition; every answer is said aloud unless his speaker is off */
  const speakOn = () => { try { return localStorage.getItem('jarvis.speak') !== 'off'; } catch (_) { return true; } };
  const voice = () => ttsP || (ttsP = import('./say.js').catch(() => null)); voice().then((V) => { talk = V; if (V && V.keepOpen) V.keepOpen(); });
  const hush = () => { if (talk) talk.stop(); };
  function say(text, my) {
    if (!speakOn() || !text) return false;
    voice().then((V) => {
      if (my !== seq || rec) return; const end = (r) => { if (stage()) stage().level(0); if (my === seq && !rec) { face('idle'); if (!r || r.why === 'end') again(); } if (r && r.why === 'blocked') ui.note.textContent = 'Tap an empty place and I say it.'; };
      if (V) V.say(String(text), { onstart: () => { if (my === seq && !rec) face('speak'); }, onlevel: (v) => { if (stage()) stage().level(v); }, onend: end }); else end();
    });
    return true;
  }
  let EARS = null; import('./ear-state.js?v=1').then((m) => { EARS = m.EAR; }, () => { /* then every ear is trusted */ });
  let ends = null; import('./live/endings.js?v=1').then((m) => { ends = m; }, () => { /* then every sentence waits the same time */ });
  import('./kb-send.js?v=1').then((m) => m.createKeySend({ field: ui.input, send: () => ui.form.requestSubmit(), onclock: (ms) => { if (ms) ui.note.textContent = 'Sending. Touch the words to stop.'; else if (/^Sending\./.test(ui.note.textContent)) ui.note.textContent = ''; } }), () => { /* he taps send himself */ });
  function mark(on) { ui.mic.setAttribute('aria-pressed', String(on)); ui.mic.setAttribute('aria-label', on ? 'Stop listening' : 'Talk to JARVIS'); face(on ? 'listen' : 'idle'); }
  function stop(no) { const r = rec; rec = null; mark(false); if (r) { if (no) r.no = true; try { r.stop(); } catch (_) { /* ended */ } if (r.fin) setTimeout(r.fin, 700); } }          // some phones never say that they stopped: his words go anyway. no = thrown away
  /** o.held = while his finger is on the button; o.auto = opened by itself, not by a tap on the mic */
  function mic(o) {
    const x = o || {}; if (rec) { stop(); return; }
    seq++; hush(); clearTimeout(timer);
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    const note = (t) => { ui.note.textContent = t; };
    if (!SR) { note('Voice needs the phone\'s speech recognition. Type your question instead.'); return; }
    if (talk && speakOn()) talk.unlock();                             // an iPhone talks only after a tap
    if (EARS && EARS.deaf() && !x.held) { ui.input.focus(); note('Tap the microphone on your keyboard and talk. It sends by itself.'); return; }
    let r, heard = '', endT = 0, done = false;
    try { r = new SR(); r.lang = 'en-US'; r.interimResults = true; r.maxAlternatives = 1; if (x.held) r.continuous = true; } catch (_) { note('Voice is not available here. Type your question instead.'); return; }
    rec = r; mark(true); note(x.held ? 'Listening while you hold it.' : 'Listening…');
    r.onspeechstart = () => { if (stage()) stage().level(.8); };          // his real voice, as the phone reports it: no second microphone is opened
    r.onresult = (e) => { let t = '', fin = false; for (let i = 0; i < e.results.length; i++) { t += e.results[i][0].transcript + ' '; if (e.results[i].isFinal) fin = true; } if (done || r.no) return; if (EARS) EARS.words(); const was = heard; heard = one(t); if (heard !== was) { if (stage()) stage().level(1); clearTimeout(endT); if (!x.held && heard) endT = setTimeout(() => { if (rec === r) stop(); }, ends ? ends.patience(heard, { done: 450, unsure: 1100, open: 2500 }) : 1300); } ui.input.value = heard; if (fin && rec === r && !x.held && (!ends || ends.ending(heard) !== 'open')) stop(); };          // the words stopped: it is sent, whatever the phone still hears in the room
    r.onerror = (e) => { const k = e && e.error; note(/not-allowed/.test(k) && (x.auto || x.held) ? 'Tap the microphone and talk.' : k === 'service-not-allowed' ? 'This window has no speech recognition. Open Olympus in Safari, or type.' : /not-allowed/.test(k) ? 'The microphone is blocked: iPhone Settings, Privacy, Microphone, allow Safari / Olympus.' : k === 'no-speech' ? 'I did not hear anything. Tap the mic and speak.' : k === 'aborted' ? '' : 'Voice stopped. Tap the mic to try again.'); if (rec === r) stop(); };
    if (EARS) { EARS.opened(); setTimeout(() => { if (rec === r && !heard && EARS.silent()) { EARS.mark(); stop(true); ui.input.focus(); note('Your iPhone stopped passing me your words. Use the microphone on your keyboard: it sends by itself.'); } }, 7000); try { if (EARS.ios && navigator.audioSession) navigator.audioSession.type = 'auto'; } catch (_) { /* as it is */ } }
    r.fin = () => { if (done || r.no) return; done = true; clearTimeout(endT); if (heard && ui.input.value === heard) { const q = heard; heard = ''; put('jarvis.any.voice', 1, localStorage); ui.input.value = ''; note(''); ask(q, true); } };
    r.onend = () => { if (rec === r) stop(); r.fin(); };
    if (x.held) { const up = () => { removeEventListener('pointerup', up); removeEventListener('pointercancel', up); if (rec === r) stop(); }; addEventListener('pointerup', up); addEventListener('pointercancel', up); }
    try { r.start(); } catch (_) { rec = null; mark(false); note('Voice could not start. Tap the mic to try again.'); }
  }

  const next = get(NEXT); if (next) { try { sessionStorage.removeItem(NEXT); } catch (_) { /* gone */ } if (Date.now() - next.t < 30000 && next.q) setTimeout(() => { viaWake = true; any.open(); viaWake = false; ask(next.q, next.v); }, 250); }
  try { if (localStorage.getItem('jarvis.wake')) wake().then((w) => w.back()); } catch (_) { /* off */ }
  if (onPhone) ui.note.textContent = PHONE;
  ui.page.textContent = HERE.name; chips(own());
  const H0 = get(HKEY); if (Array.isArray(H0) && H0[0] && typeof H0[0].q === 'string' && typeof H0[0].a === 'string') show(H0[0]);
  if (!onPhone) brain();                                            // warm while he reads the questions
  return {
    ask, mic: () => mic(),
    /** the finger is down on the button: held for 0.35 s = he talks while he holds it */
    press() { const t = any.down; if (t) setTimeout(() => { if (any.down === t && !rec) { viaHold = true; any.open(); mic({ held: true }); viaHold = false; } }, Math.max(0, 350 - (Date.now() - t))); },
    /** he tapped a number and wants to talk about it */
    about(x, e) {
      focus = { x, e }; seq++; hush(); clearTimeout(timer); ui.note.textContent = '';
      show({ q: `${e.title || 'This number'}: ${x.value}`, a: e.j ? e.j.t : e.what, private: true });
      chips(['What does it mean?', e.moves ? 'What moves it?' : 'Is it good or bad?', 'Where does it come from?']); if (stage()) stage().show(null); face('answer'); timer = setTimeout(() => face('idle'), 2600);
    },
    opened() { plain();
      if (ear) ear.pause(); if (!viaHold && !viaWake && !any.down && !rec && get('jarvis.any.voice', localStorage) === 1 && listenOn() && (window.SpeechRecognition || window.webkitSpeechRecognition)) mic({ auto: true });
      pg(); if (!onPhone) setTimeout(() => brain().then((J) => J && J.warm && J.warm()), 350); setTimeout(() => (window.requestIdleCallback ? requestIdleCallback(() => dash(), { timeout: 5000 }) : dash()), 2600);      // after the sheet has slid up: his first answer is ready when he is
      const w = picked(); if (w) chips([`What does “${w}” mean?`].concat(own()));
      ui.page.textContent = page().name; const n = get('jarvis.any.tip.v1', localStorage) || 0;
      if (n < 3 && !ui.note.textContent) { ui.note.textContent = 'New: hold a finger on any number, on any page, and I explain it right there.'; put('jarvis.any.tip.v1', n + 1, localStorage); }
      const H = get(HKEY); if (seq === 0 && Array.isArray(H) && H[0] && ui.box.hidden) show(H[0]); if (!last) { last = 1; remember(); } },
    closed() { focus = null; if (!speaking) hush(); if (rec) { rec.onend = null; stop(true); } if (ear) setTimeout(() => ear.resume(), 400); },
  };
}
