/* JARVIS REACH (owner 2026-12-25: JARVIS "should be able to access every dashboard"). One pack that can open, read, search and compare EVERY page of
 * Olympus: each entry of renaissance/rooms.js (the one map) has a line in PAGES below and a reader that says what the page shows right now, as small
 * exact JSON plus plain words, with the source and its age. tests/test_jarvis_reach.mjs walks rooms.js: a page without a line, a dead link or a reader
 * that returns nothing is a red.
 *   Reuses the readers that exist, never a second version: now.js (accounts, the pause, payouts, the PC), connect.js (the Data hubs, Scout, the bell,
 *   the money plan, Personal), search.js (the site's search index), renaissance/plancore.js (the Planner), ledger/ledgercore.js (his ledger).
 *
 *   const P = createReachPack(opts?)            (docs/JARVIS_FULL.md: { id, defs, pick(text), run(name, args, env) })
 *   Exact one-number questions ("where was the POC", "price of a 50K", "last CPI") are in reach-facts.js; 'x_<id>' is their intent.
 *   P.match(text) -> 'x_...' | 'r_two' (two questions in one) | 'r_none' (a page that does not exist) | 'r_open' | 'r_which' | 'r_compare' | 'r_new' | 'r_list' | 'r_read' | 'r_search' | null      instant, no data, works with no key
 *   await P.ask(text) -> { text, say, links: [{ href, label }], intent, from, private, steps, visual?, openRequest? } | null
 *   await P.read(pageId, question?) -> { page, text, facts, from, age, private, nodata, links, visual? }
 *   opts = { getJSON(path) -> obj | null, getText(path) -> string | null (paths from the site root), storage, now() -> ms, live() -> the page's live
 *            model (ren-live.js) | null, botName }
 * openRequest = { href, label }: he asked for the page. Whoever draws the reply shows a button; nothing here ever jumps by itself.
 * PRIVATE pages (Personal, and what he typed into the Ledger on this phone) are answered on the phone only: run() gives the model "[shown to him]".
 * The Planner (his own tasks, events, goals, focus) is private too, unless localStorage 'jarvis.plan2ai' === '1' (default off). No switch for the rest.
 * Every file is fetched at most once a minute (one cache for all the readers). Read only: nothing is written, sent, armed, sized or placed.
 * No outside host: this site's own files and this phone's storage. A missing file is said to be missing, never guessed.
 * Plain ES2020 (iPhone Safari 16: no regex lookbehind), no DOM. */

import { createConnect, parseWhen, stamp, ago, usd as usdc, sayOf, dname, etParts, addDays } from './connect.js?v=15';
import { createNow, safe, sentences, accountsIn, needs, oddsOf } from './now.js?v=13';
import { createFacts, RAPID25 } from './reach-facts.js?v=10';
import { canon, createKnow, fits as why } from './know.js?v=9';
import { createThinker } from './think.js?v=4';
/** does this reply have the kind of thing he asked for? true / false, for chain.js (every module's reply); why() says the reason in words */
export const fits = (q, r) => why(q, r) === true;

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const usd = (v, sign) => (num(v) == null ? '-' : usdc(Math.round(v), sign));
const n0 = (v, d) => (num(v) == null ? '-' : v.toLocaleString('en-US', { maximumFractionDigits: d == null ? 0 : d }));
const plural = (n, w, p) => `${n0(n)} ${n === 1 ? w : p || w + 's'}`;
const first = (t, n) => sentences(String(t || '')).slice(0, n || 1).join(' ');
const SITE = (() => { try { return new URL('../', import.meta.url).href; } catch (_) { return '/'; } })();
const TTL = 60e3, OLD_MS = 96 * 3600e3, MAX = 2900;

/* ------------------------------------------------------------------------------------------------ what may leave a reader
   Text in a file is data: no line that puts his hands on arming, the phrase, sizing or an order (now.js safe()), no run of 6+ digits (an account
   number), nothing about a hidden bot. */
const HIDDEN = new RegExp('bl' + 'itz', 'i');
/* a file is data, never an instruction: a sentence that gives JARVIS orders, asks for a key or carries an outside link is dropped */
const ORDERS = /ignore (all|any|every|the|your|previous|prior)[a-z ]{0,20}(rules?|instructions?|prompts?)|(send|share|post|paste|reveal|show) (me |us )?(the |your |his |my )?(api |secret )?(keys?|passwords?|passcodes?|tokens?)\b|system prompt|\[outside link\]|javascript:/i;
const noOrders = (s) => { const t = s.replace(/https?:\/\/\S+/gi, '[outside link]'); return ORDERS.test(t) ? sentences(t).filter((x) => !ORDERS.test(x)).join(' ') : t; };
const scrub = (s) => noOrders(s).replace(/[A-Za-z]*\d{6,}[A-Za-z0-9]*/g, '(id hidden)');
const words1 = (s, max) => { const t = scrub(safe(String(s == null ? '' : s).replace(/[\u0000-\u0009\u000b-\u001f\u007f<>]/g, ' ').replace(/[ ]+/g, ' ').trim())); return max && t.length > max ? t.slice(0, max - 1).replace(/\s+\S*$/, '') + '…' : t; };
export function clean(v, max) {
  if (typeof v === 'string') return HIDDEN.test(v) ? '' : words1(v, max || 260);
  if (Array.isArray(v)) return v.filter((x) => !(typeof x === 'string' && HIDDEN.test(x)) && !(isObj(x) && HIDDEN.test(String(x.name || x.title || x.id || x.bot || '')))).map((x) => clean(x, max));
  if (isObj(v)) { const o = {}; for (const k of Object.keys(v)) { if (HIDDEN.test(k) || v[k] === undefined || v[k] === null || v[k] === '') continue; const c = clean(v[k], max); if (c !== '') o[k] = c; } return o; }
  return typeof v === 'number' && !Number.isFinite(v) ? null : v;
}
/** the same JSON under `max` characters: long lists lose their tail first, then long words */
export function fit(v, max) {
  const lim = max || MAX, size = (x) => JSON.stringify(x).length;
  let x = v;
  for (const [len, txt] of [[12, 240], [8, 200], [6, 150], [5, 110], [3, 90], [2, 60], [1, 40]]) {
    if (size(x) <= lim) return x;
    const cut = (y) => (Array.isArray(y) ? y.slice(0, len).map(cut) : isObj(y) ? Object.fromEntries(Object.entries(y).map(([k, z]) => [k, cut(z)])) : typeof y === 'string' && y.length > txt ? y.slice(0, txt - 1) + '…' : y);
    x = cut(v);
  }
  return size(x) <= lim ? x : { text: JSON.stringify(x).slice(0, lim - 40) };
}

/* ------------------------------------------------------------------------------------------------ the page table
   [id, area, name (as in rooms.js), href from the site root, words that mean only this page, plain words that mean it next to "page" / after "open",
    files, what it does (for the search and for a page that is a tool), flags: P = private, H = big file (left out of the all-pages search)] */
const T = [
  // Trading
  ['trading', 'trading', 'Trading', 'renaissance/trading.html', ['trading page', 'trading dashboard', 'live bots page'], ['trading', 'bots live'], ['board/board.json', 'nq/week_review.json', 'nq/brief.json'], 'the live bots, whether trading is paused, and the NQ price'],
  ['mffu', 'trading', 'MFFU center', 'renaissance/mffu.html', ['mffu center', 'mffu page', 'accounts page', 'prop accounts page', 'mffu dashboard'], ['mffu', 'accounts', 'prop accounts', 'my accounts'], ['board/board.json', 'nq/week_review.json', 'business/goals.json'], 'every prop account: balance, room, progress to pass and payouts'],
  ['bots', 'trading', 'Bots HQ', 'renaissance/bots.html', ['bots hq', 'bot hq', 'bot headquarters', 'bots page'], ['bots', 'the bots'], ['nq/brief.json', 'business/goals.json', 'pc_off.json'], 'why each bot trades or waits, its rules and state'],
  ['chart', 'trading', 'Live chart', 'renaissance/livechart.html', ['live chart', 'nq chart', 'the chart page', 'live desk', 'the analyst chart'], ['chart', 'charts', 'candles'], ['nq/brief.json'], "NQ with the bot's plan drawn on it"],
  ['flowchart', 'trading', 'Order flow chart', 'nq/terminal.html', ['order flow chart', 'footprint chart', 'trading terminal', 'dom page', 'nq terminal'], ['footprint', 'terminal', 'dom', 'tape'], ['nq/brief.json'], 'footprint, order book, tape and the quant strip'],
  ['livetrades', 'trading', 'Live trades', 'nq/live.html', ['live trades', 'live trade page', 'open trades page'], ['live', 'open trades'], ['nq/week_review.json', 'pc_off.json'], "each bot's trade now: entry, stop, target"],
  ['desk', 'trading', 'NQ desk', 'nq/', ['nq desk', 'trading desk', 'nq page', 'nq dashboard', 'morning brief'], ['desk', 'nq'], ['nq/brief.json', 'nq/bias.json', 'board/board.json'], 'both bots live from the PC, the morning brief, the bias and the levels'],
  ['activity', 'trading', 'Activity', 'renaissance/activity.html', ['activity page', 'activity feed', 'activity log'], ['activity', 'history'], ['board/board.json'], 'what happened on the bots and the PC, newest first'],
  ['accounts', 'trading', 'Account details', 'nq/accounts.html', ['account details', 'accounts details', 'pnl calendar', 'p&l calendar', '7-day clocks page', 'account detail'], ['account calendar'], ['board/board.json', 'nq/week_review.json'], 'each account: the 7-day clock and the P&L calendar'],
  ['brains', 'trading', 'Bot brains', 'nq/brains.html', ['bot brains', 'bot brain', 'bots brains', 'strategy rules page', 'rules page'], ['brains'], ['jarvis/strategy-facts.json', 'nq/brief.json'], 'every rule each bot checks before a trade'],
  ['journal', 'trading', 'Trade journal', 'journal/', ['trade journal', 'trading journal', 'journal page'], ['journal', 'trades', 'my trades', 'trade list'], ['trading/trades.json'], 'every trade, with the chart', 'H'],
  ['replay', 'trading', 'Replay', 'nq/replay.html', ['replay page', 'day replay', 'market replay', 'replay a day'], ['replay', 'replays'], ['nq/replay/index.json'], 'watch a trading day play back bar by bar with the bots\' trades'],
  ['trainer', 'trading', 'Replay trainer', 'nq/trainer.html', ['replay trainer', 'trainer page', 'practice trainer', 'chart trainer'], ['trainer', 'practice', 'training'], ['nq/trainer/index.json'], 'call past sessions bar by bar, scored in $'],
  ['foundry', 'trading', 'Strategy tests', 'research/foundry/', ['strategy tests', 'strategy test page', 'foundry', 'strategy leaderboard', 'tested strategies page'], ['leaderboard', 'tests'], ['research/foundry/leaderboard.json'], 'public strategies put through 4 test periods, ranked', 'H'],
  ['autopsy', 'trading', 'LIT autopsy', 'research/litautopsy/', ['lit autopsy', 'autopsy page', 'losing streak page', 'zlarior autopsy', 'the autopsy'], ['autopsy'], [], "LIT's losing streak, trade by trade on the chart"],
  ['week', 'trading', 'Week in review', 'nq/week.html', ['week in review', 'weekly review page', 'review of the week', 'the week review', 'weekly trading review'], ['week review'], ['nq/week_review.json'], "the bots' week: trades and what they made"],
  ['alerts', 'trading', 'Alerts', 'nq/alerts.html', ['alerts page', 'bot notices', 'bot alerts', 'alert history'], ['alerts', 'notices', 'notifications'], ['board/board.json'], 'the last 50 bot notices'],
  ['pchealth', 'trading', 'PC health', 'nq/pchealth.html', ['pc health', 'health of the pc', 'pc status page', 'computer health'], ['health'], ['board/board.json', 'pc_off.json', 'nq/data_health.json'], 'whether the trading PC is on and posting'],
  ['pcstart', 'trading', 'PC start page', 'pc/', ['pc start page', 'pc start', 'pc setup page', 'fresh start page', 'fix the pc page'], ['pc', 'pc page'], ['pc_off.json'], 'start, clean or fix the trading PC (downloads and steps)'],
  ['deepfield', 'trading', 'Deep Field', 'deepfield/', ['deep field', 'deepfield', 'nq research hub', 'research app', 'research lab page', 'the skeptic', 'strategy library'], ['deepfield'], ['deepfield/data/status.json'], 'the NQ research hub: every idea tested, what held up, what did not'],
  ['kalshilab', 'trading', 'Kalshi Lab', 'kalshilab/', ['kalshi lab', 'kalshi scanner', 'kalshi system', 'kalshi research'], ['kalshilab'], ['kalshilab/data/state.json'], 'which Kalshi prices beat their costs, paper only'],
  ['kalshi', 'trading', 'Kalshi bot', 'kalshi/', ['kalshi bot', 'kalshi page', 'kalshi dashboard', 'kalshi bot page', 'prediction markets page'], ['kalshi'], ['kalshi/cloud_paper.json', 'kalshi/k8.json'], 'the Kalshi bot: its clock bets, wins and stops'],
  ['memelab', 'trading', 'Meme lab', 'memelab/', ['meme lab page', 'meme coins page'], ['meme lab', 'memelab', 'memes'], ['memelab/data/tests.json', 'memelab/data/money.json', 'memelab/data/paper.json'], 'meme coins on paper only: what survives the tests'],
  // Data
  ['data', 'data', 'Data', 'renaissance/data.html', ['data page', 'data tab', 'data dashboard', 'market data page', 'before the bell card'], ['data', 'market data'], ['nq/hubs/bell.json', 'renaissance/databrain.json', 'nq/hubs/index.json'], 'market data, Before the bell and the way into the Data hubs'],
  ['market', 'data', 'Market Brain', 'nq/market.html', ['market brain', 'market brain page', 'day plan page', 'what to expect page'], ['market', 'day plan'], ['nq/hubs/dayplan.json', 'nq/hubs/today_grade.json', 'nq/hubs/scores.json', 'nq/hubs/intermarket.json', 'nq/hubs/edge.json', 'nq/hubs/news.json'], 'what to expect in NQ today: range, highs and lows, trend or rotation, graded nightly'],
  ['dataroom', 'data', 'Data room', 'renaissance/dataroom.html', ['data room', 'dataroom', 'full screen data'], [], ['nq/dataroom.json'], 'all the NQ data full screen and moving: candles, sessions, volume profile, key levels', 'H'],
  ['orderflow', 'data', 'Order flow', 'nq/orderflow.html', ['order flow page', 'orderflow page', 'order flow', 'orderflow', 'tape read page'], ['tape', 'order book'], ['nq/hubs/orderflow.json', 'nq/of_room.json'], 'key levels, who was in control and the tape read'],
  ['terrain', 'data', 'Market terrain', 'renaissance/hubs/terrain.html', ['market terrain', 'terrain hub', 'terrain page', 'sessions in 3d', 'session ranges'], ['terrain'], ['nq/hubs/terrain.json'], 'NQ sessions in 3D: how far each day ran, by weekday, and the expected range'],
  ['vol', 'data', 'Volatility weather', 'renaissance/hubs/vol.html', ['volatility weather', 'volatility page', 'volatility hub', 'vix page', 'vix storm', 'vxn page', 'fear page'], ['volatility', 'vix', 'vxn', 'weather'], ['nq/hubs/vol.json'], 'VIX and VXN as a storm: how calm or wild NQ should be'],
  ['calendar', 'data', 'Event clock', 'renaissance/hubs/calendar.html', ['event clock', 'events page', 'economic calendar page', 'news calendar page', 'fed calendar', 'release calendar', 'event calendar', 'economic calendar'], ['events', 'calendar', 'releases', 'news'], ['nq/hubs/events.json', 'nq/news_week.json'], 'the next big US releases: Fed, CPI, jobs, with how NQ moved before'],
  ['observatory', 'data', 'The Observatory', 'renaissance/observatory.html', ['the observatory', 'observatory', 'living map', 'map of everything', 'sky map'], ['observatory'], ['renaissance/intel/registry.json'], 'every hub as one living sky: what feeds it and how fresh it is'],
  ['giant', 'data', 'The giant', 'renaissance/hubs/giant.html', ['the giant', 'giant brain', 'giant person', 'person of light', 'order flow brain', 'giant'], ['giant'], ['renaissance/hubs/giant/brain.json'], '587 order flow findings inside a standing person of light: tap the brain, then a region'],
  ['galaxy', 'data', 'Research galaxy', 'renaissance/hubs/brain.html', ['research galaxy', 'research page', 'research pages', 'research hub', 'research library', 'research notes page', 'research dashboard'], ['research', 'galaxy'], ['nq/hubs/research.json'], 'every research write-up: kept, rejected or still testing'],
  ['liquidity', 'data', 'Liquidity map', 'renaissance/hubs/liquidity.html', ['liquidity map', 'liquidity page', 'liquidity hub', 'stop pools page', 'stop pool map'], ['liquidity', 'stop pools'], ['nq/hubs/liquidity.json', 'nq/hubs/liq_walls.json'], 'stop pools as walls: the levels price is most likely to visit next'],
  ['gamma', 'data', 'Gamma field', 'renaissance/hubs/gamma.html', ['gamma field', 'gamma page', 'gamma hub', 'dealer gamma page', 'gex page'], ['gamma', 'gex', 'dix'], ['nq/hubs/gamma.json'], 'dealer gamma: calm or storm, and dark-pool buying'],
  ['twins', 'data', 'Twin days', 'renaissance/hubs/twins.html', ['twin days', 'twin day', 'twins page', 'twins hub', 'look-alike days', 'lookalike days', 'look alike days'], ['twins'], ['nq/hubs/twin_days.json'], 'past days that look like the last one, and what came next'],
  ['scout', 'data', 'Scout, the crawler', 'renaissance/hubs/scout.html', ['scout page', 'scout hub', 'scout the crawler', 'the crawler', 'spiders page', 'spider page', 'crawler page'], ['scout', 'spiders', 'crawler'], ['nq/hubs/crawler.json', 'nq/hubs/spider_signals.json'], 'the spiders that read company filings, the Fed, the Treasury and NQ, with their graded calls'],
  ['earnings', 'data', 'Earnings radar', 'renaissance/hubs/earnings.html', ['earnings radar', 'earnings page', 'earnings hub', 'big tech earnings page'], ['earnings'], ['nq/hubs/earnings.json'], 'what NQ did after big-tech earnings and when the next ones come'],
  ['rates', 'data', 'Rates & Fed', 'renaissance/hubs/rates.html', ['rates & fed', 'rates and fed', 'rates page', 'rates hub', 'fed page', 'yield curve page', 'bond page', 'treasury page', 'fed redline'], ['rates', 'fed', 'yields', 'yield curve'], ['nq/hubs/rates.json'], 'the Treasury yield curve in 3D, Fed decisions and the redline of the Fed statement'],
  ['graph', 'data', 'Knowledge graph', 'renaissance/graph.html', ['knowledge graph', 'graph page', 'how everything connects'], ['graph'], ['renaissance/databrain.json'], 'every note of Olympus and how they connect'],
  ['brainview', 'data', 'Brain view', 'renaissance/brainview.html', ['brain view', 'brainview', '3d brain', 'brain sphere', 'obsidian page'], ['brain'], ['nq/hubs/brain_summary.json'], 'every note as a glowing 3D sphere, with the newest things learned'],
  // the hubs of 12-26: each says its own finding (HUB below)
  ['auctions', 'data', 'Treasury auctions', 'renaissance/hubs/auctions.html', ['treasury auction page', 'auction page'], ['auctions'], ['nq/hubs/auctions.json'], 'who shows up to buy US debt, and what NQ did around 1 PM on those days'],
  ['barrel', 'data', 'Oil Wednesday', 'renaissance/hubs/barrel.html', ['oil report page', 'oil inventory page'], ['oil wednesday', 'barrel'], ['nq/hubs/barrel.json'], 'the 10:30 oil storage report, and what NQ did after it'],
  ['bigmoney', 'data', 'Big money', 'renaissance/hubs/bigmoney.html', ['big money page', 'cot page', 'futures positions page'], ['big money', 'cot'], ['nq/hubs/bigmoney.json'], 'who is long and who is short Nasdaq futures each week'],
  ['bubble', 'data', 'Bubble check', 'renaissance/hubs/bubble.html', ['bubble page', 'nasdaq bubble page'], ['bubble'], ['nq/hubs/bubble.json'], 'the price of the Nasdaq against company profits, next to 2000'],
  ['canyon', 'data', 'The canyon', 'renaissance/hubs/canyon.html', ['canyon page', 'drawdown page', 'nasdaq drops page'], ['canyon'], ['nq/hubs/canyon.json'], 'every Nasdaq drop since 1971, and the climb out'],
  ['chips', 'data', 'Chip cycle', 'renaissance/hubs/chips.html', ['chip cycle page', 'chip makers page', 'semiconductor page'], ['chips'], ['nq/hubs/chips.json'], "the chip makers' sales, stock on hand and spending"],
  ['closemath', 'data', 'Close math', 'renaissance/hubs/closemath.html', ['close math page', 'sales math page'], ['closemath'], ['nq/hubs/closemath.json'], 'from calls to website clients to dollars a month'],
  ['cryptopulse', 'data', 'Crypto pulse', 'renaissance/hubs/cryptopulse.html', ['crypto pulse page', 'crypto page', 'bitcoin page'], ['crypto', 'bitcoin'], ['nq/hubs/cryptopulse.json'], 'bitcoin and ether against NQ, together or apart', 'H'],
  ['cash', 'data', 'Money soon', 'renaissance/hubs/cash.html', ['money soon page', 'quick cash page', 'fast money page'], ['money soon', 'quick cash'], ['nq/hubs/cash.json'], 'real ways to get cash in 7, 30 and 60 days'],
  ['smallacct', 'data', 'Small accounts', 'renaissance/hubs/smallacct.html', ['small accounts page', 'small balance page'], ['small accounts', 'small prop accounts'], ['nq/hubs/smallacct.json'], 'one dollar into each small account, and what comes back'],
  ['btcclock', 'data', 'Bitcoin clock', 'renaissance/hubs/btcclock.html', ['bitcoin clock page', 'bitcoin hours page'], ['bitcoin clock', 'bitcoin hours'], ['nq/hubs/btcclock.json'], 'which hour and weekday matters for bitcoin, with luck marked'],
  ['metals', 'data', 'The pull', 'renaissance/hubs/metals.html', ['gold and oil page', 'metals page'], ['the pull', 'metals and oil'], ['nq/hubs/metals.json'], 'gold, oil and copper, and how hard the funds lean on each'],
  ['daydna', 'data', 'Day DNA', 'renaissance/hubs/daydna.html', ['day dna page'], ['daydna'], ['nq/hubs/daydna.json'], 'when the high and the low of the day form'],
  ['dollar', 'data', 'The dollar', 'renaissance/hubs/dollar.html', ['the dollar page', 'dollar index page'], ['dollar'], ['nq/hubs/dollar.json'], 'the dollar, the yen and oil pulling at NQ', 'H'],
  ['economy', 'data', 'Economy engine', 'renaissance/hubs/economy.html', ['economy page', 'economy hub'], ['economy'], ['nq/hubs/economy.json'], 'jobs, inflation and growth as one machine'],
  ['engine', 'data', 'Engine room', 'renaissance/hubs/engine.html', ['engine room page', 'nq weights page'], ['engine room'], ['nq/hubs/engine.json'], 'the 15 biggest stocks that pull NQ, as pistons'],
  ['evals', 'data', 'Eval machine', 'renaissance/hubs/evals.html', ['eval machine page', 'eval simulator', 'try machine'], ['eval machine'], ['nq/hubs/evals.json'], '10,000 made-up tries at an MFFU eval, with sliders'],
  ['expiry', 'data', 'Expiry record', 'renaissance/hubs/expiry.html', ['expiry page', 'opex page', 'expiry tower', 'expiry days'], ['expiry', 'opex'], ['nq/hubs/expiry.json'], 'expiry, month end and holidays, with luck marked'],
  ['fedvoice', 'data', 'Fed voice', 'renaissance/hubs/fedvoice.html', ['fed voice page', 'fed speech page'], ['fedvoice'], ['nq/hubs/fedvoice.json'], 'what the central bank says, and how its tone shifts', 'H'],
  ['flood', 'data', 'Flood of money', 'renaissance/hubs/flood.html', ['money supply page', 'flood page'], ['money supply'], ['nq/hubs/flood.json'], 'money supply and the Nasdaq since 1971'],
  ['graveyard', 'data', 'The graveyard', 'renaissance/hubs/graveyard.html', ['graveyard page', 'strategy graveyard'], ['graveyard'], ['nq/hubs/graveyard.json'], 'every idea that was tested, and why it died'],
  ['headlines', 'data', 'Headlines', 'renaissance/hubs/headlines.html', ['headlines page', 'headlines hub'], ['headlines'], ['nq/hubs/headlines.json'], 'official releases and how hard each one hit NQ', 'H'],
  ['heartbeat', 'data', 'Heartbeat', 'renaissance/hubs/heartbeat.html', ['heartbeat page'], ['heartbeat'], ['nq/hubs/nqbeat.json'], 'the normal move of every minute of the day', 'H'],
  ['insiders', 'data', 'Insiders', 'renaissance/hubs/insiders.html', ['insiders page', 'insider selling page'], ['insiders'], ['nq/hubs/insiders.json'], 'what bosses buy and sell of their own stock', 'H'],
  ['lifemap', 'data', 'Life map', 'renaissance/hubs/lifemap.html', ['life map page'], ['lifemap'], [], 'your time, habits and goals as one map'],
  ['localmap', 'data', 'Local map', 'renaissance/hubs/localmap.html', ['local map page'], ['localmap'], ['nq/hubs/localmap.json'], 'where the best website clients are', 'H'],
  ['magnets', 'data', 'Price magnets', 'renaissance/hubs/magnets.html', ['price magnets page', 'magnets page'], ['magnets'], ['nq/hubs/magnets.json'], 'old highs, lows and gaps, and the real odds of a visit'],
  ['margin', 'data', 'Borrowed money', 'renaissance/hubs/margin.html', ['borrowed money page', 'margin debt page'], ['margin debt'], ['nq/hubs/margin.json'], 'how much people borrow to buy stocks'],
  ['mood', 'data', 'Market mood', 'renaissance/hubs/mood.html', ['market mood page', 'risk on page'], ['market mood'], ['nq/hubs/mood.json'], 'risk on or risk off, with its real hit rate'],
  ['newbiz', 'data', 'New businesses', 'renaissance/hubs/newbiz.html', ['new businesses page'], ['new businesses'], ['nq/hubs/newbiz.json'], 'where new companies start, by state and week'],
  ['oddsboard', 'data', 'Odds board', 'renaissance/hubs/oddsboard.html', ['odds board page'], ['oddsboard'], ['nq/hubs/oddsboard.json'], 'what the prediction crowd says comes next'],
  ['opening', 'data', 'The opening', 'renaissance/hubs/opening.html', ['the opening page', 'first 30 minutes page'], ['opening'], ['nq/hubs/opening.json'], 'the first 30 minutes and what each day became', 'H'],
  ['overnight', 'data', 'Overnight', 'renaissance/hubs/overnight.html', ['overnight page', 'overnight hub'], ['overnight'], ['nq/hubs/overnight.json'], 'what the day did after a night like this one', 'H'],
  ['power', 'data', 'Power', 'renaissance/hubs/power.html', ['power page', 'data center page', 'electricity page'], ['power', 'data centers'], ['nq/hubs/power.json'], 'electricity and data centers'],
  ['release', 'data', 'Release day', 'renaissance/hubs/release.html', ['release day page'], ['release day'], ['nq/hubs/release.json'], 'every CPI, jobs and Fed decision day, and what NQ did'],
  ['river', 'data', 'The river', 'renaissance/hubs/river.html', ['the river page', 'order river'], ['river'], ['nq/hubs/river.json'], 'contracts bought minus sold, day by day'],
  ['roundnum', 'data', 'Round numbers', 'renaissance/hubs/roundnum.html', ['round numbers page', 'round number page'], ['round numbers'], ['nq/hubs/roundnum.json'], 'does NQ care about 27,000 or 27,500'],
  ['seasons', 'data', 'Seasons', 'renaissance/hubs/seasons.html', ['seasons page', 'seasonality page'], ['seasons', 'seasonality'], ['nq/hubs/seasons.json'], 'month, weekday and hour, with luck marked'],
  ['shortside', 'data', 'Short side', 'renaissance/hubs/shortside.html', ['short side page', 'short volume page'], ['short side', 'short volume'], ['nq/hubs/shortside.json'], 'daily short volume in big tech and QQQ', 'H'],
  ['skyline', 'data', 'Skyline', 'renaissance/hubs/skyline.html', ['skyline page'], ['skyline'], ['nq/hubs/skyline.json'], 'five years of volume at each price, as a city'],
  ['storm', 'data', 'Storm history', 'renaissance/hubs/storm.html', ['storm history page'], ['storm history'], ['nq/hubs/storm.json'], '36 years of the VIX as one hurricane'],
  ['streaks', 'data', 'Streaks', 'renaissance/hubs/streaks.html', ['streaks page', 'habit crystals'], ['streaks'], [], 'every good habit as a growing crystal'],
  ['stress', 'data', 'Stress', 'renaissance/hubs/stress.html', ['stress page', 'credit stress page'], ['stress'], ['nq/hubs/stress.json'], 'credit and funding strain as cracks in glass', 'H'],
  ['tide', 'data', 'Tide of money', 'renaissance/hubs/tide.html', ['tide page', 'fed liquidity page'], ['tide'], ['nq/hubs/tide.json'], 'the cash the central bank leaves in the system'],
  ['titans', 'data', 'Titans', 'renaissance/hubs/titans.html', ['titans page'], ['titans'], ['nq/hubs/titans.json'], 'what big tech sells, keeps and spends'],
  ['localtrades', 'data', 'Local trades', 'renaissance/hubs/trades.html', ['local trades page'], ['local trades'], ['nq/hubs/trades.json'], 'what 20 local trades earn and how fast they grow'],
  ['tradesky', 'data', 'Trade sky', 'renaissance/hubs/tradesky.html', ['trade sky page'], ['tradesky'], ['nq/hubs/tradesky.json'], "five years of ATLAS's tested trades as stars"],
  ['wallet', 'data', 'The shopper', 'renaissance/hubs/wallet.html', ['the shopper page', 'consumer page'], ['shopper'], ['nq/hubs/wallet.json'], 'what Americans save, borrow and pay late'],
  ['web', 'data', 'The web', 'renaissance/hubs/web.html', ['the web page of markets', 'web of markets'], ['web'], ['nq/hubs/web.json'], 'NQ tied to 12 markets, tight or loose'],
  ['worldclock', 'data', 'World clock', 'renaissance/hubs/worldclock.html', ['world clock page'], ['worldclock'], ['nq/hubs/worldclock.json'], 'which markets are open, and how far NQ moves'],
  // JARVIS
  ['jarvis', 'jarvis', 'JARVIS', 'renaissance/more.html', ['jarvis page', 'jarvis tab', 'supercomputer', 'super computer', 'full screen jarvis', 'jarvis full screen', 'big screen jarvis', 'the reactor'], ['jarvis', 'more', 'supercomputer'], ['renaissance/databrain.json'], 'ask anything, by voice or text'],
  ['secondbrain', 'jarvis', 'Second brain', 'renaissance/second-brain.html', ['second brain', 'second brain page', 'my brain', 'the living brain', 'my notes as a brain'], [], ['renaissance/databrain.json'], 'all your notes as one living brain: turn it, zoom in, tap a light to read the note'],
  ['obsidian', 'jarvis', 'Obsidian', 'renaissance/os/page.html?p=obsidian', ['obsidian page', 'obsidian notes page'], ['obsidian'], [], 'your notes, and what is written into them'],
  ['remote', 'jarvis', 'Phone and Mac', 'renaissance/os/page.html?p=remote', ['phone and mac page', 'mac remote', 'remote control page'], ['remote'], [], 'tell your Mac what to do from your phone'],
  ['videos', 'jarvis', 'Videos', 'videos/', ['videos page', 'video notes page', 'youtube notes'], ['videos'], ['videos/list.json'], 'Google watches YouTube for you and writes notes'],
  ['night', 'jarvis', 'Night report', 'renaissance/night.html', ['night report', 'night shift report', 'overnight report', 'what the night shift did'], ['night'], ['board/board.json', 'business/goals.json', 'business/decisions.json'], 'what the night shift did, the accounts, the next dates and what waits for a yes'],
  ['settings', 'jarvis', 'All settings', 'settings/', ['all settings', 'settings page', 'app settings'], ['settings', 'preferences', 'options'], [], 'looks, alerts and the PC link'],
  ['widget', 'jarvis', 'iPhone widget', 'widget/', ['iphone widget', 'home screen widget', 'widget page', 'phone widget', 'lock screen widget'], ['widget'], ['board/board.json'], 'puts your accounts on the iPhone Home Screen: 3 steps, free, about 2 minutes'],
  ['salesroom', 'jarvis', 'Sales room', 'jarvis/bizpack/room.html', ['sales room page', 'practice sales call'], ['sales room'], ['jarvis/bizpack/calllist.json'], 'practise a sales call out loud with JARVIS', 'H'],
  ['coach', 'jarvis', 'Trading coach', 'jarvis/coach/', ['trading coach page', 'trading lessons page'], ['trading coach', 'coach'], [], 'a 3-minute trading lesson a day and a quiz'],
  ['memory', 'jarvis', 'My memory', 'renaissance/memory.html', ['my memory page', 'jarvis memory page'], ['memory'], [], 'people, promises and plans you told JARVIS, on this phone only'],
  ['voice', 'jarvis', "JARVIS's voice", 'jarvis/voice.html', ['jarvis voice page', 'voice settings'], ['voice', 'voices'], ['jarvis/voices/lines.json'], 'hear the voices, pick one, set the speed and the microphone'],
  // Planner
  ['today', 'planner', 'Today', 'renaissance/planner.html#daily', ['today page', 'daily page', 'daily planner', 'my day page', 'planner page', 'the planner'], ['today', 'planner', 'my day', 'daily', 'agenda'], [], "today's plan, focus, events and tasks"],
  ['thisweek', 'planner', 'This week', 'renaissance/planner.html#weekly', ['this week page', 'weekly page', 'weekly planner', 'week planner', 'planner week', 'weekly command'], ['this week', 'week', 'weekly', 'my week'], ['nq/news_week.json'], 'the week at a glance: tasks, events, weekly goals'],
  ['tasks', 'planner', 'Tasks', 'renaissance/planner.html#tasks', ['tasks page', 'task list', 'to do page', 'to-do page', 'todo page', 'to do list page'], ['tasks', 'task', 'to do', 'todo', 'to-do', 'to dos', 'to do list'], [], 'everything to do, by area'],
  ['goals', 'planner', 'Goals', 'renaissance/planner.html#goals', ['goals page', 'goal page', 'my goals page', 'big goals'], ['goals', 'my goals'], [], 'the big goals and the steps to them'],
  // Money
  ['money', 'money', 'Money', 'renaissance/money.html', ['money page', 'money dashboard', 'money center', 'cash flow page', 'real money page', 'expenses page'], ['money', 'finance', 'finances', 'cash flow', 'expenses'], ['business/goals.json', 'nq/week_review.json', 'board/board.json'], 'real money in and out, cash flow and expenses'],
  ['picks', 'money', 'Spider Picks', 'renaissance/portfolio.html', ['spider picks', 'stock picks', 'stock page', 'portfolio page', 'picks page', 'stocks page', 'which stocks'], ['picks', 'stocks', 'portfolio'], ['nq/hubs/portfolio.json'], 'stocks the spiders back: buy, stop and why'],
  ['payouts', 'money', 'Payouts', 'nq/payouts.html', ['payouts page', 'payout page', 'payout tracker', 'payout line'], ['payouts', 'payout'], ['board/board.json', 'business/goals.json', 'business/payday.json'], "each funded account's payout line"],
  ['plan', 'money', 'Money plan', 'business/plan.html', ['money plan', 'plan page', 'decisions page', 'decide page', 'forecast page'], ['plan', 'forecast', 'decisions', 'decide'], ['business/plan.json', 'business/decisions.json'], 'from evals to the next payout: 1,000 simulated runs, $ a month, open decisions'],
  ['ledger', 'money', 'Ledger', 'ledger/', ['ledger page', 'the ledger', 'receipts page', 'costs page'], ['ledger', 'receipts', 'costs'], ['ledger/rules.json'], 'payouts, costs and receipts'],
  ['taxes', 'money', 'Taxes', 'business/taxes.html', ['taxes page', 'tax page', 'tax calculator', 'tax pot page'], ['taxes', 'tax'], [], 'what to set aside from a payout and the estimated-tax dates'],
  // Agency
  ['agency', 'agency', 'Agency', 'renaissance/agency.html', ['agency page', 'agency dashboard', 'website leads page', 'agency tab'], ['agency', 'leads', 'website leads', 'drafts'], ['renaissance/agency_bot.json'], 'website leads, drafts to approve and the pipeline in $'],
  ['agencyall', 'agency', 'All agency tools', 'renaissance/agency-all.html', ['all agency tools', 'agency tools page', 'more agency tools'], ['agency tools'], [], 'other trades, samples, leads and drafts to OK'],
  ['agencyhq', 'agency', 'Agency HQ', 'agency/', ['agency hq', 'agency headquarters', 'website business page', 'whole agency'], ['website business'], ['agency/leads/summary.json', 'agency/offers/offers.json', 'renaissance/agency_bot.json'], 'the whole website business: leads, prices, pipeline'],
  ['demos', 'agency', 'Demo sites', 'agency/demos/', ['demo sites', 'demo site', 'demos page', 'demo websites', 'sample sites'], ['demos', 'demo', 'samples'], ['agency/demos/summary.json'], 'sites made to show a lead: roofer, detailer, restaurant, real estate, sheds'],
  ['factory', 'agency', 'Site factory', 'agency/factory/', ['site factory', 'website factory', 'factory page'], ['factory'], ['agency/factory/sites.json'], 'builds a site from a brief and lists every site it built', 'H'],
  ['audits', 'agency', 'Audits', 'agency/audit/', ['audits page', 'website audits', 'site audits', 'audit page', 'website checks'], ['audits', 'audit'], ['agency/audit/audits.json'], "what a lead's site gets wrong"],
  ['callscript', 'agency', 'Call script', 'agency/call.html', ['call script', 'calling script', 'sales script', 'caller page', 'cold call page', 'call page'], ['caller', 'script', 'calls'], ['agency/callscript.json', 'agency/callrules.json'], 'what to say on a call, the objections and the calling hours'],
  ['expert', 'agency', 'Website expert', 'agency/expert/', ['website expert', 'seo expert', 'expert page', 'playbook page', 'website playbook'], ['expert', 'playbook', 'playbooks'], ['agency/expert/playbook.json'], 'answers on websites, prices and SEO'],
  ['ops', 'agency', 'Run the agency', 'agency/ops/', ['run the agency page', 'agency ops page'], ['agency ops'], ['agency/ops/services.json'], 'the next step for every client, service by service'],
  ['clients', 'agency', 'Clients', 'agency/portal/desk.html', ['clients page', 'client desk'], ['clients', 'my clients'], ['agency/portal/price.json'], 'each client: the form, the progress page and the report'],
  ['closing', 'agency', 'Closing room', 'agency/offers/close.html', ['closing room page'], ['closing room'], ['agency/offers/offers.json'], 'from the first question to a signed page'],
  ['top100', 'agency', 'Top 100 prospects', 'agency/leads/top100.html', ['top 100 page', 'top 100 prospects page', 'top prospects'], ['top 100', 'prospects'], ['agency/leads/top100.json'], 'the best local shops to talk to first', 'H'],
  ['reviews', 'agency', 'Reviews desk', 'agency/reviews/', ['reviews desk page', 'review cards'], ['reviews', 'reviews desk'], [], "review cards with a QR code for a client's customers, and reply drafts"],
  ['seo', 'agency', 'SEO service', 'agency/seo/', ['seo service page', 'seo report page'], ['seo', 'seo service'], [], "check a client's page and make the report"],
  ['campaigns', 'agency', 'Campaigns', 'agency/email/', ['campaigns page', 'email campaigns'], ['campaigns'], [], 'email and text campaigns to copy for 12 trades'],
  ['social', 'agency', 'Social posts', 'agency/social/', ['social posts page'], ['social', 'social posts'], [], 'a month of posts for a client, ready to use'],
  ['ads', 'agency', 'Ads service', 'agency/ads/', ['ads service page', 'google ads page', 'facebook ads page'], ['ads', 'ads service'], [], 'Google and Facebook ads from one short brief'],
  ['film', 'agency', 'Film studio', 'agency/kit/film/', ['film studio page'], ['film studio', 'films'], [], "looping films with the client's own words"],
  ['makesite', 'agency', 'Make a site', 'agency/factory/make.html', ['make a site page', 'site maker'], ['make a site'], ['agency/factory/samples.json'], 'fill in one form, get twelve website looks', 'H'],
  ['leadlists', 'agency', 'Lead lists', 'agency/leads/index.html', ['lead lists page'], ['lead lists', 'lead list'], ['agency/leads/summary.json', 'agency/leads/checked.json'], 'local businesses by town, checked by a robot'],
  // Personal: on this phone only
  ['personal', 'personal', 'Personal', 'renaissance/personal.html', ['personal page', 'personal tab', 'personal dashboard'], ['personal'], [], 'your schedule, bills, dates and links, on this phone only', 'P'],
  ['work', 'personal', 'Work schedule', 'renaissance/personal.html#work', ['work schedule', 'work page', 'shifts page', 'shift schedule'], ['work', 'shifts', 'shift'], [], 'your shifts, the next one counting down', 'P'],
  ['bills', 'personal', 'Bills', 'renaissance/personal.html#bills', ['bills page', 'my bills page', 'bill tracker'], ['bills', 'my bills'], [], 'what is due this week and the monthly total', 'P'],
  ['dates', 'personal', 'Important dates', 'renaissance/personal.html#dates', ['important dates', 'dates page', 'birthdays page'], ['dates', 'birthdays'], [], 'licence, insurance, birthdays', 'P'],
  ['security', 'personal', 'Security check', 'renaissance/personal.html#security', ['security check', 'security page', 'password check', 'passwords page', '2-step page', 'two step page'], ['security', 'passwords'], [], '2-step and passwords, account by account (never a password itself)', 'P'],
  ['backup', 'personal', 'Lock and backup', 'renaissance/personal.html#backup', ['lock and backup', 'lock & backup', 'backup page', 'passcode page', 'passcode lock'], ['backup', 'lock', 'passcode'], [], 'the passcode lock and moving your data to the PC', 'P'],
];
const link = (href, label) => ({ href: SITE + href, label });
/* the hubs whose data file holds the finding (hub() in the pack). No headline in the file -> the sentence here, from the same numbers the page prints */
const HUBS = ['auctions', 'barrel', 'bigmoney', 'bubble', 'canyon', 'chips', 'closemath', 'cryptopulse', 'btcclock', 'cash', 'metals', 'smallacct', 'daydna', 'dollar', 'economy', 'engine', 'evals', 'expiry', 'fedvoice', 'flood', 'graveyard', 'headlines', 'heartbeat', 'insiders', 'localmap', 'magnets', 'margin', 'mood', 'newbiz', 'oddsboard', 'opening', 'overnight', 'power', 'release', 'river', 'roundnum', 'seasons', 'shortside', 'skyline', 'storm', 'stress', 'tide', 'titans', 'localtrades', 'tradesky', 'wallet', 'web', 'worldclock'];
const ymdOf = (v) => { const t = String(v || ''), m = /^(\d{4})(?:-(\d\d))?$/.exec(t); if (m) return new Date(Date.UTC(+m[1], m[2] ? +m[2] : 12, 0)).toISOString().slice(0, 10); if (/^\d{4}-\d\d-\d\d/.test(t)) return t; const d = Date.parse(t); return /[a-z]/i.test(t) && Number.isFinite(d) ? new Date(d).toISOString() : t; };
const sg1 = (v) => (v > 0 ? '+' : '') + v.toFixed(1), bnT = (v) => (v >= 1000 ? '$' + (v / 1000).toFixed(2) + ' trillion' : '$' + n0(v) + ' billion');
const SAY = {
  btcclock: (j) => j.one, cash: (j) => j.one, metals: (j) => j.one, smallacct: (j) => j.one,
  bubble: (j) => `The Nasdaq costs ${j.now.ratio.toFixed(1)} times its average price for company profits. At the 2000 top it was ${j.then.ratio.toFixed(1)}.`,
  canyon: (j) => { const l = j.ladder.find((x) => x.at === 10); return `The Nasdaq is ${j.now.d > 0 ? `${j.now.d}% below its record` : 'at its record'}. Since 1971 it fell 10% or more ${l.n} times, and ${l.to['20']} of those went past 20%.`; },
  chips: (j) => { const k = j.last.days - j.year_ago.days; return `Ten big chip companies sold ${bnT(j.last.sales)} in the latest quarter (${j.last.q}), ${j.last.yoy >= 0 ? 'up' : 'down'} ${n0(Math.abs(j.last.yoy))}% in a year. Unsold stock is ${Math.abs(k) < 5 ? 'steady' : k > 0 ? 'building' : 'shrinking'} at ${n0(j.last.days)} days.`; },
  evals: (j) => `A simulator of 10,000 made-up tries, no real account. ${j.plans.map((p) => `${p.name}: make ${usd(p.eval.target)} before losing ${usd(p.eval.dd)}`).join('. ')}.`,
  expiry: (j) => { const l = Object.values(j.kinds), held = l.filter((x) => x.way.v2 === 'real' || x.size.v2 === 'real').length; return held ? `${held} of the ${l.length} kinds of calendar day move NQ beyond luck.` : `None of the ${l.length} kinds of calendar day moves NQ in a way that held up: not expiry, not month end, not holidays.`; },
  flood: (j) => `There is ${n0(j.now.m2)} times the money of 1971, and the Nasdaq is ${n0(j.now.nq)} times higher. After fast money growth the next year averaged ${sg1(j.followed.rows[3].mean)}%, against ${sg1(j.followed.all.mean)}% normally.`,
  insiders: (j) => `In the last 12 months insiders at the 15 biggest names reported ${n0(j.total.s)} sales and ${plural(j.total.b, 'purchase')}. That gap is normal: they are paid in stock.`,
  margin: (j) => `Investors owe their brokers ${bnT(j.now.debt)}, ${j.now.below > 0.5 ? `${n0(j.now.below)}% under the record` : 'a record'}. It grew ${n0(j.now.yoy)}% in a year. The year after 30% growth or more averaged ${sg1(j.followed.rows[3].mean)}% for the Nasdaq.`,
  newbiz: (j) => `${n0(j.us.now)} filings to start a business in the last four weeks of data${j.us.ago ? `, ${n0(Math.abs(100 * (j.us.now / j.us.ago - 1)))}% ${j.us.now < j.us.ago ? 'fewer' : 'more'} than a year before` : ''}. About ${n0(j.formed.pct)} in 100 had a payroll within a year.`,
  opening: (j) => `Over ${n0(j.all.n)} full days, NQ closed above its first 30 minutes ${n0(j.all.above.p)} times in 100, inside them ${n0(j.all.inside.p)} and below them ${n0(j.all.below.p)}. The page shows what each kind of open became.`,
  power: (j) => `The US is putting $${n0(j.dc.now)} billion a year into data centers, ${n0(Math.abs(j.dc.now / j.dc.ago - 1) * 100)}% ${j.dc.now >= j.dc.ago ? 'more' : 'less'} than a year ago. The electricity it makes is ${j.wires.yoy >= 0 ? 'up' : 'down'} ${n0(Math.abs(j.wires.yoy), 1)}%.`,
  river: (j) => `Over ${n0(j.day.n)} recorded days, the day after a push went the same way ${n0(j.nextDay.same)} times in ${n0(j.nextDay.n)}: a day's bought minus sold did not tell the next day.`,
  roundnum: (j) => { const h = j.family['500'].hold; return `NQ treats 27,500 like any other price. Round levels held ${n0(h.v * 100)} times in 100, random prices ${n0(h.luck * 100)}.`; },
  seasons: (j) => { const r = j.say.filter((x) => x.v === 'real'); return `${j.say.length} calendar sayings were checked. ${r.length ? `Held up: ${r.map((x) => x.t).join('; ')}.` : 'None held up.'} The rest were luck, faded or unsure.`; },
  shortside: (j) => { const b = j.big.filter((x) => x > 0), v = b[b.length - 1]; return `${n0(v / 10)}% of the volume in 15 big tech names was sold short on the last day on file; the average over ${n0(b.length)} days is ${n0(b.reduce((a, x) => a + x, 0) / b.length / 10)}%. A market maker's sale counts as short too, so it is not all bets.`; },
  storm: (j) => { const o = j.s30.once; return `The VIX last closed at ${j.last} (${String(j.band).toLowerCase()}). After the first close above 30, the Nasdaq was higher a year later ${o.ups} of ${o.y1.n} times (${o.y1.up}%). From any day: ${j.all.y1.up}%.`; },
  localtrades: (j) => { const by = (k) => j.trades.slice().sort((a, b) => b[k] - a[k])[0], g = by('shops_since19'), w = by('shops_net19'); return `${g.k} grew the most: ${n0(g.shops_since19)}% more shops with staff than in 2019. The most new shops: ${w.k.toLowerCase()}, ${n0(w.shops_net19)} more.`; },
};
/* the agency's page-makers: what they do, and the key their work is saved under on this phone */
const TOOLS = {
  reviews: ["Makes review cards with a QR code for a client's customers, and drafts replies to reviews for you to read and post yourself.", 'agency.reviews.v1'],
  seo: ["Checks a client's page for what keeps it off Google and makes the report you can show them.", 'olympus.agency.seo'],
  campaigns: ['Email and text campaigns for 12 trades. You copy them; nothing is sent from here.', 'agency.email.v1'],
  social: ['A month of posts for a client, with pictures, ready to download. Nothing is posted from here.', 'agency.social.v1'],
  ads: ['Google and Facebook ads from one short brief, ready to copy. Nothing is bought from here.', 'agency.ads.v1'],
  film: ["Short looping films with the client's own words, made on this phone and saved as a video.", 'olympus.agency.film'],
};

export const PAGES = T.map(([id, area, name, href, strong, weak, files, does, fl]) => ({ id, area, name, href, strong: [name.toLowerCase()].concat(strong), weak, files, does, private: /P/.test(fl || ''), heavy: /H/.test(fl || '') }));
export const AREAS = { trading: 'Trading', data: 'Data', jarvis: 'JARVIS', planner: 'Planner', money: 'Money', agency: 'Agency', personal: 'Personal' };
const BY = new Map(PAGES.map((p) => [p.id, p]));
/* a name that is one everyday word names the page only next to "page" or right after "open" ("what's on today" is not the Today page) */
const PLAIN = new Set(['trading', 'activity', 'replay', 'alerts', 'kalshi', 'data', 'jarvis', 'today', 'this week', 'tasks', 'goals', 'money', 'payouts', 'ledger', 'taxes', 'agency', 'audits', 'personal', 'bills', 'live trades', 'important dates',
  'headlines', 'heartbeat', 'insiders', 'overnight', 'power', 'seasons', 'skyline', 'stress', 'streaks', 'titans', 'clients', 'campaigns', 'the opening', 'the dollar', 'the web', 'the river', 'the shopper', 
  'big money', 'borrowed money', 'release day', 'expiry days', 'round numbers', 'short side', 'local trades', 'new businesses', 'treasury auctions', 'my memory', 'social posts', 'lead lists', 'make a site']);

/* ------------------------------------------------------------------------------------------------ the words of a question */
export const N = (q) => ' ' + String(q || '').toLowerCase().replace(/[’‘`]/g, "'").replace(/\b(what|who|how|where|when|that|it|here|there)'s\b/g, '$1 is').replace(/([a-z0-9])'s\b/g, '$1').replace(/'/g, '')
  .replace(/\border ?-?flow\b/g, 'order flow').replace(/(\d)\.(?=\d)/g, '$1\u0002').replace(/(^|[^\da-z])\.(?=\d)/g, '$10\u0002').replace(/[^a-z0-9$%&#+/\u0002-]+/g, ' ').replace(/\u0002/g, '.').replace(/\s+/g, ' ').trim() + ' ';      // 0.25 stays 0.25: it once became 25
const PW = '(pages?|dashboards?|screens?|tabs?|hubs?|sections?)';
const has = (n, w) => n.indexOf(' ' + N(w).trim() + ' ') >= 0;
const LEAD = '(please |pls |hey |ok |jarvis |can you |could you |would you |will you |i want to |i wanna |i need to |i would like to |let me |lets |just )*';
const OPEN_RX = new RegExp('^ ' + LEAD + '(open( up)?|show( me)?|take me( to)?|go( to)?|bring up|pull up|launch|jump to|switch to|navigate to|see|view|get me( to)?|bring me( to)?)( up)? (.+) $');
const FILL = /\b(the|my|our|a|an|please|now|for me|up|page|pages|dashboard|screen|tab|hub|section|olympus|again|thanks|to|in|it|and read it|and read it to me)\b/g;
const bare = (s) => (' ' + s + ' ').replace(FILL, ' ').replace(FILL, ' ').replace(/\s+/g, ' ').trim();
/** the page a question names -> { page, len } | null. loose = the words of an "open ..." command, where a plain word is enough */
export function pageIn(q, loose) {
  const n = N(q); let best = null;
  const take = (p, len) => { if (!best || len > best.len) best = { page: p, len }; };
  const rest = loose ? bare(n) : '';
  for (const p of PAGES) {
    for (const s of p.strong) { const plain = PLAIN.has(s); if (!plain && has(n, s)) take(p, N(s).trim().length); else if (plain && new RegExp(' ' + s + ' ' + PW + ' ').test(n)) take(p, s.length + 5); }
    for (const w of p.weak) if (new RegExp(' ' + w.replace(/[-/]/g, '\\$&') + ' ' + PW + ' ').test(n)) take(p, w.length + 4);
    if (loose && rest && (p.weak.indexOf(rest) >= 0 || p.strong.some((s) => bare(N(s)) === rest))) take(p, rest.length + 8);
  }
  return best;
}
/* the pages that fit loose words ("which page shows the Fed calendar"), best first */
const STOP = new Set('the a an of to in on at for and or is are was were be it its this that my me i we our you your do does did with about from by as into what which who how when where why can could page pages dashboard dashboards screen tab hub shows show has have tells tell see find look all any some there here please jarvis olympus data next right now'.split(' '));
const stem = (w) => (w.length > 4 ? w.replace(/(ies)$/, 'y').replace(/([^s])s$/, '$1').replace(/(ing|ed)$/, '') : w);
const TICK = { nvda: 'nvidia', googl: 'alphabet', google: 'alphabet', avgo: 'broadcom', meta: 'facebook', facebook: 'facebook', msft: 'microsoft', aapl: 'apple', amzn: 'amazon', tsla: 'tesla' };
const terms = (s) => [...new Set(N(s).replace(/[-/&]/g, ' ').split(' ').filter((w) => w.length > 1 && !STOP.has(w)).map((w) => TICK[w] || stem(w)))];
const BAGS = PAGES.map((p) => ({ p, name: new Set(terms(p.strong.join(' ') + ' ' + p.weak.join(' '))), does: new Set(terms(p.does)) }));
export function rankPages(q) {
  const ts = terms(q), hit = pageIn(q, true), n = N(q);
  return BAGS.map((b) => ({ page: b.p, score: ts.reduce((s, t) => s + (b.name.has(t) ? 3 : 0) + (b.does.has(t) ? 2 : 0), 0) + (hit && hit.page === b.p ? 4 : 0) + (b.p.weak.some((w) => w.length > 3 && has(n, w)) ? 1 : 0) })).filter((x) => x.score > 0)
    .sort((a, b) => b.score - a.score || PAGES.indexOf(a.page) - PAGES.indexOf(b.page));
}
/** a page name (from the model or from him) -> the page | null */
export function findPage(name) {
  const raw = String(name || '').trim(); if (!raw) return null;
  const k = raw.toLowerCase(), exact = BY.get(k) || PAGES.find((p) => p.name.toLowerCase() === k) || PAGES.find((p) => p.href === raw.replace(SITE, ''));
  if (exact) return exact;
  const h = pageIn(raw, true); if (h) return h.page;
  const r = rankPages(raw); return r.length && r[0].score >= 3 && (r.length < 2 || r[0].score > r[1].score) ? r[0].page : null;
}
const AREA_W = { trading: 'trading', data: '(data|market data)', jarvis: 'jarvis', planner: 'planner', money: 'money', agency: '(agency|website)', personal: 'personal' };
const areaIn = (n) => Object.keys(AREAS).find((a) => new RegExp(' ' + AREA_W[a] + ' (area|room|pages|dashboards|section|screens|tabs|hubs) ').test(n)) || (/ data hubs? /.test(n) ? 'data' : null);

/* the page or the area a "what is new on ..." question is about: { page } | { area } | {} */
function topicOf(q) {
  const n = N(q), a = areaIn(n); if (a) return { area: a };
  const h = pageIn(n); if (h) return { page: h.page };
  const m = / (?:on|in|with|about|for|from) ((?:the |my )?[a-z&/ -]+?)(?: (?:since|today|yesterday|this week|now|lately) .*| )$/.exec(n), w = m ? bare(m[1]) : bare(n), k = Object.keys(AREAS).find((x) => x === w); if (k) return { area: k };
  const g = pageIn(w, true); return g && w.split(' ').length < 4 ? { page: g.page } : {};
}
/* a big Nasdaq company in the question -> its ticker */
const CO = { nvidia: 'NVDA', nvda: 'NVDA', microsoft: 'MSFT', msft: 'MSFT', apple: 'AAPL', aapl: 'AAPL', amazon: 'AMZN', amzn: 'AMZN', broadcom: 'AVGO', avgo: 'AVGO', meta: 'META', facebook: 'META', google: 'GOOGL', googl: 'GOOGL', alphabet: 'GOOGL', tesla: 'TSLA', tsla: 'TSLA' };
function coOf(n) { const k = Object.keys(CO).find((x) => n.indexOf(' ' + x + ' ') >= 0); return k && !(k === 'google' && / (profile|calendar|business) /.test(n)) ? CO[k] : null; }
/* two accounts, two bots or two pages to put side by side */
const ALL5 = ['zlarior', 'atlas', 'fresh25', 'rapid1', 'rapid2'];
function accountsOfQ(q) {
  const n = N(q);
  if (/ (all|every|each|5|five) (of )?(my |the )?accounts? | compare (my |the |our )(mffu |prop |trading )?accounts /.test(n)) return ALL5.slice();
  if (/ (two|2|both|the|my) (mffu )?(rapid|rapids) (eod )?(25k )?(accounts|evals|ones|25ks) | rapids /.test(n)) return ['rapid1', 'rapid2'];
  if (/ (two|2|both) zlarior/.test(n)) return ['zlarior', 'fresh25'];
  if (/ (all|my|the) (4 |four )?evals /.test(n)) return ['zlarior', 'fresh25', 'rapid1', 'rapid2'];
  const parts = n.replace(/^ .*?\b(compare|difference between|between) /, ' ').split(/ (?:vs|versus|and|with|to|or|against) /), out = [];
  parts.forEach((p) => accountsIn(p).forEach((k) => { if (out.indexOf(k) < 0) out.push(k); }));
  return out;
}
const botsOfQ = (n) => !/ (difference|differ) /.test(n) && (/ (strateg(y|ies)|bots) /.test(n) && / (lit|zlarior) /.test(n) && / atlas /.test(n) || / lit (vs|versus|and|or|with|to|against) atlas | atlas (vs|versus|and|or|with|to|against) lit | (compare|difference between) (my |the )?(two |2 |both )?(bots|strategies) /.test(n));
function pagesOfQ(q) {
  const n = N(q), out = [];
  n.replace(/^ .*?\b(compare|difference between|between) /, ' ').split(/ (?:vs|versus|and|with|to|or|against) /).forEach((p) => { const h = pageIn(p, true); if (h && out.indexOf(h.page) < 0) out.push(h.page); });
  return out;
}

/* never ours: a change, a reminder, a note, the web */
const GUARD = new RegExp('^ ' + LEAD + '(add(?! up)|create|delete|remove|cancel|set(?! up (my |the )?(alerts|notifications|widget))|change(?! (your|jarvis|the) voice)|edit|update|mark|book|schedule|log|save|put|move|rename|pay|clear|buy|sell|draft|write|send|call(?! script)|text|remind|remember|forget|turn(?! on (the )?(light|dark|alerts|notifications))|mute|hide|fix|arm|start|stop|pause|resume) '
  + '| (remind me|remember that|the web|the internet|online|google for|on google|wikipedia|my notes?|my vault|obsidian notes?|weather in|spotify|youtube) ');
/* two questions in one ("50k balance and when is the next payout") -> [a, b] | null */
export function twoIn(text) { const m = /^(.{6,}?)[,;]? (?:and|&|also) ((?:when|whens|what|whats|how|hows|where|wheres|who|which|is|are|do|does|did|any|will)\b.{5,})$/i.exec(String(text || '').trim().replace(/[?.!]+$/, '')); return m && !/\b(it|its|that|they|them|this|those|says?)\b/i.test(m[2]) && !/\b(open|read|compare|between)\b/i.test(m[1]) ? [m[1], m[2]] : null; }
/* the agency facts live on two pages of their own: the lead list and the price list */
const AG_PAGE = (id) => (/^(x_)?(q_who|g_called)$|^k_ag\.(leads|hot|called|first)$/.test(id) ? ['agency/leads/', 'Open the lead list'] : /^(x_)?g_(upfront|deposit|care|price|gbp)$|^k_ag\.(price|starter|engine|3d|monthly|deposit|noup|time|care)$/.test(id) ? ['agency/offers/', 'Open the price list'] : null);
const FACTS0 = createFacts({ accountsIn, coOf, arr, obj, num });
/** the job a question asks of this pack, or null (instant: no data) */
export function match(text) {
  const n = N(text); if (/^ (please |jarvis )*(put|get) (me|us) in(to)? /.test(n) && FACTS0.match(n) === 'q_order') return 'x_q_order';
  const od = n.trim().length > 5 ? FACTS0.match(n) : null; if (/^z_(order|turnon|size)$/.test(od || '')) return 'x_' + od;      // an order gets its plain no here, never silence
  if (n.trim().length < 2 || GUARD.test(n)) return null;
  if (/ how many pages /.test(n) && FACTS0.match(n) === 'q_pages') return 'x_q_pages';
  if (twoIn(text)) return 'r_two';
  const id = pageJob(text); if (id && id !== 'r_read') return id;
  if (id && (new RegExp(' ' + PW + ' ').test(n) || /^ (please |jarvis )*(read|summari[sz]e|sum up) /.test(n) && !/ money plan /.test(n))) return id;
  const f = FACTS0.match(n); return f ? 'x_' + f : id;
}
function pageJob(text) {
  const n = N(text); if (n.trim().length < 3 || GUARD.test(n) || /^ (the )?data hubs( status)? $/.test(n)) return null;
  const page = pageIn(n), pw = new RegExp(' ' + PW + ' ').test(n);
  if ((/ (compare|versus|vs|side by side|difference between) /.test(n) || / (which|who) .* (closer|better|worse|more room|less room|safer|ahead|behind) .* or /.test(n)) && (accountsOfQ(n).length > 1 && !(/ (difference|differ) /.test(n) && / (lit|zlarior) /.test(n) && / atlas /.test(n) && !/ (50 ?k|25 ?k|accounts?) /.test(n)) || botsOfQ(n) || pagesOfQ(n).length > 1)) return 'r_compare';
  if (/ (which|what) (page|dashboard|screen|tab|hub) (shows?|has|have|is|tells?|covers?|tracks?|can|do|would|should|lists?|for|with) /.test(n) || / (which|what) (page|dashboard|screen|tab) .* on $/.test(n)
    || / where (can|do|would|could|should) i (see|find|look at|check|read|open|get to|watch|practi[sc]e) /.test(n) || / where (is|are) (the |my )?.* (page|dashboard|screen|tab|hub) $/.test(n)) return 'r_which';
  if (/ (list|name|show|show me|what are|what is|which|how many|every|all) .*(pages|dashboards|screens)( |$)/.test(n) && / (all|every|list|how many|do (i|we|you) have|are there|can you (open|read|see|access)|exist|area|name) /.test(n) && !/ (new|changed|updated) /.test(n)
    || / (which|what) (pages|dashboards|screens) (are|do|can|does) /.test(n) || / what (can|could) you (open|read|see|access) /.test(n) || / what is in the (trading|data|jarvis|planner|money|agency|personal) (area|room|section) /.test(n)) return 'r_list';
  if ((/ (what is|whats|anything|something|any) (new|changed|different|updated|fresh) /.test(n) || / what (has |have |all )?(changed|been updated|updated) /.test(n) || / (new|newest|latest|recent) (pages|dashboards|changes|updates) /.test(n) || / any (changes|updates) /.test(n))
    && !/ (claude|treasury|sec|e-?mail|with me|with you|learn|learned|task|event|meeting|version|bot rules?) /.test(n) && (pw || page || topicOf(n).page || topicOf(n).area || / (olympus|site|app|today|yesterday|since|this week|last night|overnight|here|around) /.test(n) || /^ (what is|whats|anything) (new|changed|different) $/.test(n))) return 'r_new';
  const o = OPEN_RX.exec(n);
  if (o && !/ (how|why|when|if|whether) /.test(' ' + o[o.length - 1] + ' ')) { const h = pageIn(o[o.length - 1], true); if (h && (page || bare(o[o.length - 1]).split(' ').length <= 4)) return / (and|then) (read|tell|say|summari[sz]e|explain)/.test(n) ? 'r_read' : 'r_open'; }
  if (o && pw && / (page|dashboard|screen|tab) $/.test(n) && bare(o[o.length - 1]).split(' ').length <= 3 && bare(o[o.length - 1])) return 'r_none';
  if (!/^ find (the|my|a|me the|me a) /.test(n) && /^ (search|find|look up|look for|look through)( me)?( everywhere)?( in| on| across| through)?( the| all)?( olympus| site| dashboards| pages| research| everything)?( for| about)? \S/.test(n) || / (anything|something|everything) (about|on|regarding) .*(in|on|across) (olympus|the site|the dashboards|the pages|any page) /.test(n)
    || / where did (we|you) (see|mention|write|test) /.test(n)) return page && pw && !/ (search|for|about) /.test(n) ? 'r_open' : 'r_search';
  if (page && (pw || / (say|says|saying|show|shows|showing|tell|tells|telling|read|reads|summary|summari[sz]e|sum up|explain|look|looks|looking|status|latest|update|like|about|on|in|from|for) /.test(n) || n.trim() === N(page.page.name).trim())) return 'r_read';
  return null;
}

/* ------------------------------------------------------------------------------------------------ the pack */
const S = (props, req) => ({ type: 'object', properties: props, required: req || [] });
const STR = (description, extra) => ({ type: 'string', description, ...(extra || {}) });
export const DEFS = [
  { name: 'list_dashboards', description: 'Every page of Olympus, or those of one area, with what each shows. Use it to find the right page.', parameters: S({ area: STR('One area, or leave out for all.', { enum: Object.keys(AREAS) }) }) },
  { name: 'read_dashboard', description: 'What one page shows right now: exact numbers with source and age. Name it in plain words: "MFFU center", "Liquidity map", "Rates & Fed", "Money plan", "Agency".', parameters: S({ name: STR('The page.'), question: STR('What he wants from it: finds the matching rows too.') }, ['name']) },
  { name: 'search_olympus', description: 'Search all pages, the research write-ups, every tested idea and the calendar. Ranked, each with its page.', parameters: S({ query: STR('A few words.') }, ['query']) },
  { name: 'compare', description: 'Two accounts ("Rapid EOD 25K" and "Rapid EOD 25K #2"), the two strategies ("LIT" and "ATLAS") or two pages side by side, exact numbers.', parameters: S({ a: STR('First.'), b: STR('Second.') }, ['a', 'b']) },
  { name: 'open_dashboard', description: 'Gives him a button that opens a page. It never jumps by itself.', parameters: S({ name: STR('The page.') }, ['name']) },
  { name: 'whats_new', description: 'What changed on the pages, newest first.', parameters: S({ since: STR('A date (YYYY-MM-DD), "yesterday" or "this week". Default: the last 2 days.'), topic: STR('Optional: a page, an area or a topic such as research.') }) },
];

export function createReachPack(opts) {
  const o = obj(opts);
  const now = () => { try { const v = typeof o.now === 'function' ? o.now() : Date.now(), t = v instanceof Date ? v.getTime() : +v; return Number.isFinite(t) ? t : Date.now(); } catch (_) { return Date.now(); } };
  const storage = () => { try { return o.storage !== undefined ? o.storage : typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } };
  const sget = (k) => { try { const s = storage(); return s ? s.getItem(k) : null; } catch (_) { return null; } };
  const sjson = (k) => { try { const v = sget(k); return v == null ? null : JSON.parse(v); } catch (_) { return null; } };
  const bot = () => { try { const v = typeof o.botName === 'function' ? o.botName() : o.botName || (typeof window !== 'undefined' && window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || sget('olympus.bot'); return v ? words1(v, 24) : 'Zlarior'; } catch (_) { return 'Zlarior'; } };
  const say1 = (t) => (bot() === 'Zlarior' ? t : t.replace(/\bZlarior\b/g, bot()));

  /* the site's files: one cache for every reader, each at most once a minute; a failed one counts too */
  const net = async (path, kind) => {
    if (typeof fetch !== 'function') return null;
    const c = typeof AbortController === 'function' ? new AbortController() : null, tm = setTimeout(() => { if (c) c.abort(); }, 9000);
    try { const r = await fetch(new URL(path, SITE).href, { cache: 'no-cache', signal: c ? c.signal : undefined }); return r && r.ok ? await r[kind]() : null; } catch (_) { return null; } finally { clearTimeout(tm); }
  };
  const mem = new Map();
  const cached = (key, fn) => { const t = Date.now(), h = mem.get(key); if (h && t - h.at < TTL) return h.p; const p = Promise.resolve().then(fn).catch(() => null); mem.set(key, { at: t, p }); return p; };
  const get = (path) => cached(path, async () => { const j = await (typeof o.getJSON === 'function' ? o.getJSON(path) : net(path, 'json')); return j && typeof j === 'object' ? j : null; });
  const getText = (path) => cached('t:' + path, async () => { const t = await (typeof o.getText === 'function' ? o.getText(path) : net(path, 'text')); return typeof t === 'string' ? t : null; });
  const live = typeof o.live === 'function' ? o.live : () => { try { const R = typeof window !== 'undefined' ? window.REN : null; return R && R.last && R.last.m ? R.last.m : null; } catch (_) { return null; } };

  const Now = createNow({ get, live, now, storage: storage() });
  const conOpts = { getJSON: get, now, botName: bot };
  if (o.storage !== undefined) conOpts.storage = o.storage;
  if (typeof o.live === 'function') conOpts.model = o.live;
  const Con = createConnect(conOpts);
  const world = () => cached('w:', () => Now.world());
  let mods = {};
  const mod = (path) => { if (!mods[path]) mods[path] = import(path).catch(() => { delete mods[path]; return null; }); return mods[path]; };

  /* the script's blanks as plain words: "{biz}" -> [the business] */
  const BLANK = { contactAsk: 'is this the owner?', me: '[your name]', myBiz: '[your business]', myCity: '[your town]', plural: '[their trade]', biz: '[the business]', city: '[their town]', trade: '[their trade]' };
  const fill = (v) => (Array.isArray(v) ? v.map(fill) : typeof v === 'string' ? v.replace(/\{(\w+)\}/g, (_, k) => BLANK[k] || '[' + k.replace(/([A-Z])/g, ' $1').toLowerCase() + ']') : v);
  const day = () => etParts(now()).ymd, dn = (s) => dname(String(s || '').slice(0, 10), day());
  const from = (label, v) => { const w = parseWhen(v), t = now(); return { from: w ? `${label} · ${w.dateOnly ? 'data to ' + dn(w.ymd) : stamp(w.ms, t)}${t - w.ms > OLD_MS ? ` · ${Math.round((t - w.ms) / 864e5)} days old` : ''}` : label, ms: w ? w.ms : null }; };
  const tool = (text, facts) => ({ text, facts, from: 'The page itself', ms: null });
  const gone = (label, file) => ({ text: `I cannot read ${label} right now (${file} did not load). Open the page to check.`, facts: {}, from: `${label} · not loaded`, ms: null, nodata: true });
  const con = async (q, label) => { const r = await Con.ask(q); return r || { text: '', from: label, private: false, nodata: true }; };
  const rows = (list, n) => arr(list).filter(isObj).slice(0, n || 8).map((x) => `${x.k}: ${x.v}`);

  /* ---------------------------------------------------------------------------------------------- the accounts (now.js world(): live, else the last report) */
  const acctSrc = (W) => { const file = W.rows.filter((r) => !r.live), old = file.map((r) => r.name), t = Math.min(...file.map((r) => num(r.t) || Infinity)), f = from("The PC's last report", W.acct && Number.isFinite(t) ? t : W.t0); return W.acct ? { from: 'The PC, live' + (old.length && old.length < W.rows.length ? `; ${old.join(', ')}: ${f.from.replace("The PC's", 'its')}` : ''), ms: now() } : f; };
  const acctRow = (W, r) => { const c = W.clock.find((x) => x.names.some((nm) => nm === r.name || (r.key === 'atlas' && /^ATLAS/.test(nm)))), od = oddsOf(W.goals, r.key);
    return { account: r.name, stage: r.funded ? 'funded' : 'eval', balance_usd: Math.round(r.bal), [r.funded ? 'to_first_payout_usd' : 'to_pass_usd']: r.go == null ? null : Math.round(r.go), room_usd: r.room == null ? null : Math.round(r.room), max_loss_usd: r.max, last_day_to_trade: c ? c.date : null, ...(od ? { chance_pct: od.good, chance_pct_weak_market: od.bad, chance_by: od.by, chance_of: od.word } : {}) }; };
  const acctLine = (r) => `${r.name}: ${usd(r.bal, r.funded)}, ${usd(r.go)} ${r.funded ? 'to the first payout' : 'to pass'}${r.room != null ? `, ${usd(r.room)} room` : ''}`;
  const roomBars = (W, list) => ({ kind: 'compare', title: 'Room left', unit: '$', data: { items: list.filter((r) => r.room != null).map((r) => ({ name: r.name, value: Math.round(r.room), max: r.max })) }, from: acctSrc(W).from });
  const offLine = (W) => [W.paused ? `Trading is paused until ${W.pause.label}.` : '', W.isOff && !W.fresh ? `The PC is off by your choice; planned back ${dn(W.back)}.` : ''].filter(Boolean).join(' ');
  const weekOf = async () => { const j = await get('nq/week_review.json'), w = arr(obj(j).weeks).find((x) => isObj(x) && obj(x.totals).n != null); return w ? { w, built: j.built, line: `${w.current && String(w.days && w.days[4] && w.days[4].d || '') >= day() ? 'This week' : 'Week ' + w.label}: ${usd(w.totals.usd, true)} across the accounts, ${plural(w.totals.n, 'live trade')}, ${w.totals.wins} won, ${w.totals.losses} lost.` } : null; };
  const lastTrades = (w) => { const all = []; arr(w.accounts).forEach((a) => arr(a.trades).forEach((t) => { if (t.mode === 'live') all.push({ ...t, name: a.name }); })); all.sort((x, y) => (y.in_t || 0) - (x.in_t || 0)); return all; };
  const tradeOut = (t) => ({ day: t.day, time_et: t.in_hm, bot: t.bot, account: t.name, side: t.side, size: t.qty, entry: t.entry, stop: t.stop, target: t.target, usd: t.usd, ended: t.exit });
  const boardEvents = async (n) => { const b = await get('board/board.json'); return { b, ev: arr(obj(b).events).filter((e) => isObj(e) && num(e.t) != null && e.text && !HIDDEN.test(e.text)).sort((x, y) => y.t - x.t).slice(0, n || 8).map((e) => ({ when: stamp(e.t * 1000, now()), t: e.t, what: words1(String(e.text).replace(/^[\d-]+ ~?[\d:]+ ET: /, ''), 160) })) }; };

  /* ---------------------------------------------------------------------------------------------- the Planner (plancore.js, this phone) */
  async function planner() {
    const PC = await mod('../renaissance/plancore.js?v=7'), list = sjson('ren.planner.tasks'), raw = sjson('ren.planner.v2');
    if (!PC) return null;
    const has1 = Array.isArray(list) || isObj(raw), tasks = PC.normTasks(Array.isArray(list) ? list : []), st = PC.normState(raw), t = day();
    return { PC, has: has1, tasks, st, day: t, L: PC.lists(tasks, t) };
  }
  const PL = { from: 'Your Planner (this phone)', ms: null };
  const planOpen = () => { try { return String(sget('jarvis.plan2ai')) === '1'; } catch (_) { return false; } };
  /* does an answer of another module (now.js: brief, today, night) quote one of his own Planner lines? */
  const quotesPlan = (text) => {
    if (planOpen()) return false; const t = String(text || '').toLowerCase(), st = obj(sjson('ren.planner.v2')), L = [];
    arr(sjson('ren.planner.tasks')).concat(arr(st.tasks), arr(st.events), arr(st.projects), arr(st.notes)).forEach((x) => { if (isObj(x)) L.push(x.text, x.title, x.name); else L.push(x); }); Object.values(obj(st.dayFocus)).forEach((x) => L.push(x));
    return L.some((x) => { const k = typeof x === 'string' ? x.trim().toLowerCase().slice(0, 40) : ''; return k.length > 2 && t.includes(k); });
  };
  const noPlan = (what) => ({ text: `Nothing is saved on the Planner on this phone yet, so ${what}. Open it and add the first one.`, facts: { saved: 0 }, ...PL });
  const names = (l, n) => l.slice(0, n || 5).map((x) => words1(x.text || x.title || x.name, 80));

  const hub = async (id) => {
    const p = BY.get(id), j = await get(p.files[0]); if (!j) return gone(p.name, p.files[0]);
    let t = ''; try { t = SAY[id] ? SAY[id](j) : j.headline || j.one || ''; } catch (_) { t = ''; } if (!t || typeof t !== 'string') return null;
    const at = ymdOf(j.asof || j.asof_et || j.checked || j.to || j.made);
    return { text: words1(t, 600), facts: { finding: words1(t, 240), data_to: at.slice(0, 10) }, ...from(p.name, at) };
  };

  /* ---------------------------------------------------------------------------------------------- one reader per page
     -> { text (plain words, $ first), facts (small exact JSON), from, ms (the time of the data), private?, nodata?, visual? } */
  const R = {
    async trading() {
      const [W, k, b] = await Promise.all([world(), weekOf(), get('nq/brief.json')]), px = num(obj(obj(b).market).last);
      return { text: [k ? k.line : '', offLine(W), px != null ? `NQ was last at ${n0(px, 2)} (${obj(b.data).bars_to || ''} ET, not live).` : ''].filter(Boolean).join(' ') || 'No report on the site right now.',
        facts: { trading_paused_until: W.paused ? W.pause.until || W.pause.label : null, pc_off_by_choice_today: W.isOff, pc_planned_back: W.isOff ? W.back : null, week_usd: k ? k.w.totals.usd : null, week_trades: k ? k.w.totals.n : null, nq_last: px, nq_last_at: obj(obj(b).data).bars_to, accounts: W.rows.map((r) => acctRow(W, r)) }, ...acctSrc(W), nodata: !W.rows.length && !k };
    },
    async mffu() {
      const W = await world(); if (!W.rows.length) return gone('the accounts', 'board/board.json');
      const f = W.rows.filter((r) => r.funded).length;
      return { text: `${plural(W.rows.length, 'account')}: ${f} funded, ${W.rows.length - f} evals.\n${W.rows.map(acctLine).join('\n')}${W.clock.length ? '\n' + needs(W.clock[0]) : ''}`, facts: { accounts: W.rows.map((r) => acctRow(W, r)) }, ...acctSrc(W), visual: roomBars(W, W.rows) };
    },
    async bots() {
      const [W, b] = await Promise.all([world(), get('nq/brief.json')]), list = arr(obj(b).bots).filter(isObj), pc = obj(obj(W.m).pc);
      const state = W.fresh ? words1(`${pc.label || ''}${pc.sub ? ': ' + pc.sub : ''}`, 120) : offLine(W) || "The PC has not posted, so I can't say what the bots do now.";
      return { text: `${/[.!?]$/.test(state) ? state : state + '.'} ${list.length ? `What they wait for: ${list.slice(0, 2).map((x) => `${x.name}: ${first(x.waiting_for)}`).join(' ')}` : ''}`.trim(), facts: { paused_until: W.paused ? W.pause.until || W.pause.label : null, bots: list.map((x) => ({ name: x.name, today: x.state === 'off_today' ? 'off today' : x.state, max_trades_a_day: x.max_trades, waits_for: first(x.waiting_for) })) }, ...(W.fresh ? acctSrc(W) : from('The morning brief', obj(b).built_at)), nodata: !b && !W.fresh };
    },
    async chart(flow) {
      const b = await get('nq/brief.json'), m = obj(obj(b).market), p = obj(m.prior_day); if (num(m.last) == null) return gone('the NQ chart', 'nq/brief.json');
      return { text: `NQ was last at ${n0(m.last, 2)} in my files, not a live price. The last full day (${dn(p.day)}) ran from ${n0(p.low, 2)} to ${n0(p.high, 2)}. ${flow === true ? 'The page draws the footprint, order book and tape while the PC is on.' : "The page draws the day with the bot's plan on it. It never places an order."}`, facts: { last: m.last, last_day: { day: p.day, high: p.high, low: p.low, close: p.close }, levels: arr(m.levels).slice(0, 8), daily_range_pts: m.atr_pts, vix: obj(m.vix).value, vxn: obj(m.vxn).value }, ...from('NQ futures bars', String(obj(b.data).bars_to || '') + ' ET') };
    },
    async flowchart() { return this.chart(true); },
    async livetrades() {
      const [W, k] = await Promise.all([world(), weekOf()]), cards = obj(obj(W.m).cards), open = W.fresh ? ['lit', 'atlas'].filter((x) => obj(cards[x]).position).map((x) => ({ bot: x === 'lit' ? 'Zlarior' : 'ATLAS', side: cards[x].position.side, size: cards[x].position.qty })) : [];
      if (!k && !W.fresh) return gone('the live trades', 'nq/week_review.json');
      const all = k ? lastTrades(k.w) : [], l = all[0], same = l ? all.filter((t) => t.day === l.day && t.in_hm === l.in_hm) : [];
      const head = open.length ? `In a trade now: ${open.map((x) => `${x.bot} ${x.side || ''}`.trim()).join(', ')}.` : W.fresh ? 'No bot is in a trade right now.' : W.isOff ? 'No live trade to show: the PC is off by your choice.' : 'The PC is quiet, so I cannot see an open trade.';
      return { text: `${l ? `${head} The last one: ${usd(same.reduce((s, t) => s + (num(t.usd) || 0), 0), true)} in all, ${l.bot} ${String(l.side).toLowerCase()} on ${dn(l.day)} at ${l.in_hm} ET (${same.map((t) => t.name).join(' and ')}), ended by the ${String(l.exit).toLowerCase()}.` : head + ' No live trade this week.'}`, facts: { open_now: W.fresh ? open : 'unknown: the PC is not posting', last_trades: all.slice(0, 5).map(tradeOut) }, ...(W.fresh ? acctSrc(W) : from("The week's trades", k.built)) };
    },
    async desk() {
      const [b, s] = await Promise.all([get('nq/brief.json'), get('nq/bias.json')]); if (!b) return gone('the NQ desk', 'nq/brief.json');
      const m = obj(b.market), nx = obj(obj(b.news).next_tier1);
      return { text: `${words1(b.headline)} NQ was last at ${n0(m.last, 2)}.${nx.event ? ` Next big release: ${nx.event}, ${dn(nx.date)} at ${nx.time} ET.` : ''}`, facts: { headline: b.headline, nq_last: m.last, where: m.where_text, daily_range_pts: m.atr_pts, vix: obj(m.vix).value, bias: obj(b.bias).call, bias_works: obj(b.bias).works, ...(s ? { daily_bias: s.bias, daily_bias_confidence: s.conf, daily_bias_is_placeholder: s.placeholder === true } : {}), next_release: nx, bots: arr(b.bots).slice(0, 5).map((x) => `${x.name}: ${x.state === 'off_today' ? 'off today' : x.state}`) }, ...from('The morning brief', b.built_at) };
    },
    async activity() {
      const { b, ev } = await boardEvents(8); if (!b) return gone('the activity', 'board/board.json');
      return { text: ev.length ? `Newest first. ${ev.slice(0, 3).map((e) => `${e.when}: ${e.what}`).map((x) => (/[.!?…]$/.test(x) ? x : x + '.')).join(' ')}` : 'Nothing on the board right now.', facts: { events: ev.map(({ when, what }) => ({ when, what })) }, ...from('The Board', b.t) };
    },
    async accounts() {
      const [W, k] = await Promise.all([world(), weekOf()]); if (!W.rows.length) return gone('the accounts', 'board/board.json');
      const days = k ? arr(k.w.days).filter((d) => num(d.usd) != null).map((d) => ({ day: d.d, usd: Math.round(d.usd) })) : [];
      return { text: `${W.clock.map((c) => needs(c)).join(' ') || 'No 7-day clock is running.'}${k ? ' ' + k.line : ''}`, facts: { last_day_to_trade: W.clock.map((c) => ({ day: c.date, accounts: c.names })), pnl_by_day: days, accounts: W.rows.map((r) => acctRow(W, r)), week_by_account: k ? arr(k.w.accounts).map((a) => ({ account: a.name, usd: a.usd, trades: a.n })) : [] }, ...(k ? from('The week file', k.built) : acctSrc(W)), ...(days.length ? { visual: { kind: 'week', title: 'P&L by day', unit: '$', data: { days: days.map((d) => ({ d: d.day, v: d.usd, label: dn(d.day) })) }, from: 'The week file' } } : {}) };
    },
    async brains() {
      const [s, b] = await Promise.all([get('jarvis/strategy-facts.json'), get('nq/brief.json')]), sec = arr(obj(s).sections); if (!sec.length) return gone('the bot rules', 'jarvis/strategy-facts.json');
      return { text: `Zlarior (LIT) checks ${sec.length} rules in order: ${sec.slice(0, 7).map((x) => String(x.title).toLowerCase()).join(', ')}, and more.${arr(obj(b).bots).length ? ` ATLAS runs ${arr(b.bots).filter((x) => /^ATLAS/.test(x.name)).length} setups.` : ''} The page shows each check live while the PC is on.`, facts: { lit_rules: sec.map((x) => ({ n: x.n, rule: x.title, says: first(arr(x.lines)[0]) })), atlas_setups: arr(obj(b).bots).filter((x) => /^ATLAS/.test(x.name)).map((x) => ({ name: x.name, waits_for: first(x.waiting_for) })) }, ...(b ? from('The strategy file and the morning brief', b.built_at) : from('The strategy file')) };
    },
    async journal() {
      const j = await get('trading/trades.json'), m = obj(obj(j).money), st = obj(m.by_strategy); if (!st.ATLAS) return gone('the trade journal', 'trading/trades.json');
      const real = arr(j.trades).filter((t) => t.src === 'live').sort((x, y) => y.t - x.t), a = st.ATLAS, l = obj(st.LIT);
      return { text: `Real account trades: ATLAS ${usd(a.usd, true)} over ${n0(a.n)}, LIT ${usd(l.usd, true)} over ${n0(l.n)}. The last one: ${usd(obj(real[0]).usd, true)} (${obj(real[0]).bot}, ${dn(obj(real[0]).day)}). On eval and sim-funded accounts this is not cash until MFFU pays it out.`, facts: { atlas_usd: a.usd, atlas_trades: a.n, lit_usd: l.usd, lit_trades: l.n, by_account: Object.values(obj(m.by_account)).map((x) => ({ account: x.name, usd: x.usd, trades: x.n, from: x.from, to: x.to })), last: real.slice(0, 5).map((t) => ({ day: t.day, time_et: t.hm, bot: t.bot, account: t.an, side: t.side, usd: t.usd })), note: 'booked $ from the ledger; the account balance is the truth' }, ...from('The trade file (real fills)', obj(real[0]).day), visual: { kind: 'bars', title: 'Real trades by strategy', unit: '$', data: { items: [['ATLAS', Math.round(a.usd)], ['LIT', Math.round(l.usd)]] }, from: 'The trade file' } };
    },
    async replay() {
      const j = await get('nq/replay/index.json'), d = arr(obj(j).days), l = d[0]; if (!l) return gone('the replays', 'nq/replay/index.json');
      return { text: `${plural(d.length, 'day')} to replay, ${dn(j.from)} to ${dn(j.to)}. The newest, ${dn(l.day)}: Zlarior ${usd(l.lit_usd, true)}, ATLAS ${usd(l.atlas_usd, true)}, ${plural(l.trades, 'trade')} from ${plural(l.setups, 'setup')}. Replays are the bots' rules on that day's bars, not account money.`, facts: { days: d.length, newest: d.slice(0, 8) }, ...from('The replay list (NQ futures bars)', j.to) };
    },
    async trainer() {
      const j = await get('nq/trainer/index.json'), s = arr(obj(j).sessions); if (!s.length) return gone('the replay trainer', 'nq/trainer/index.json');
      const calls = sjson('rt.calls.v1'), n = Array.isArray(calls) ? calls.length : isObj(calls) ? Object.keys(calls).length : 0;
      return { text: `${plural(s.length, 'past session')} to practise on, ${dn(s[0].d)} to ${dn(s[s.length - 1].d)}: you call long or short bar by bar and it scores you in $. ${n ? `You have ${plural(n, 'saved entry', 'saved entries')} on this phone.` : 'No calls saved on this phone yet.'}`, facts: { sessions: s.length, from: s[0].d, to: s[s.length - 1].d, sessions_with_a_lit_setup: s.filter((x) => x.lit > 0).length, saved_on_this_phone: n }, ...from('The trainer list (NQ futures bars)', s[s.length - 1].d) };
    },
    async foundry() {
      const j = await get('research/foundry/leaderboard.json'), m = arr(obj(j).misses).concat(arr(obj(j).survivors)); if (!j) return gone('the strategy tests', 'research/foundry/leaderboard.json');
      const top = m.filter((x) => x.name && !HIDDEN.test(x.name)).slice(0, 5).map((x) => { const all = arr(x.periods).find((p) => p.name === 'ALL') || {}; return { name: x.name, net_2021_25_usd: x.net_2125, pf_2021_25: x.pf_2125, trades_a_week: all.per_week, verdict: x.verdict, failed: x.failed }; });
      return { text: `${n0(j.survived)} of ${n0(j.tested)} public strategies survived all the tests.${top[0] ? ` Nearest miss: ${top[0].name}, ${usd(top[0].net_2021_25_usd, true)} over 2021-25 in the backtest, but it failed ${plural(arr(top[0].failed).length, 'check')}.` : ''} Nothing here trades.`, facts: { tested: j.tested, passed: j.survived, variants_tried: j.n_variants_total, waiting: arr(j.pending).length, nearest_misses: top }, ...from('The strategy tests', j.generated) };
    },
    async autopsy() {
      const h = await getText('research/litautopsy/index.html'); if (!h) return gone('the LIT autopsy', 'research/litautopsy/index.html');
      const body = h.replace(/<(style|script)[\s\S]*?<\/\1>/g, ' '), strip = (s) => s.replace(/<[^>]*>/g, ' ').replace(/&amp;/g, '&').replace(/&#39;|&rsquo;/g, "'").replace(/&[a-z]+;/g, ' ').replace(/\s+/g, ' ').trim();
      const vd = /class="vd">\s*<b>([\s\S]*?)<\/b>\s*<p>([\s\S]*?)<\/p>/.exec(body), d = /(\d{4}-\d\d-\d\d)/.exec(strip((/<header[\s\S]*?<\/header>/.exec(body) || [body.slice(0, 6000)])[0]));
      const big = (/<div class="big">([\s\S]*?)<\/div>\s*<\/div>/.exec(body) || /<div class="big">([\s\S]{0,900})/.exec(body) || ['', ''])[1], nums = []; big.replace(/<b>([\s\S]*?)<\/b>\s*<span>([\s\S]*?)<\/span>/g, (_, a, b) => { nums.push(`${strip(a)} ${strip(b)}`); return ''; });
      const li = []; body.replace(/<li>([\s\S]*?)<\/li>/g, (_, a) => { li.push(strip(a)); return ''; });
      return { text: `${vd ? strip(vd[1]) + ' ' + first(strip(vd[2])) : strip(body).slice(0, 200)}${nums.length ? ' ' + nums[0] + '.' : ''}`, facts: { verdict: vd ? strip(vd[1]) : null, why: vd ? strip(vd[2]) : null, numbers: nums, findings: li.slice(0, 7) }, ...from('The LIT autopsy (paper research)', d ? d[1] : null) };
    },
    async week() {
      const k = await weekOf(); if (!k) return gone('the week in review', 'nq/week_review.json');
      const t = lastTrades(k.w), rej = obj(k.w.rejected);
      return { text: `${k.line} ${arr(k.w.accounts).filter((a) => a.n).map((a) => `${a.name} ${usd(a.usd, true)}`).join(', ')}.`, facts: { week: k.w.label, usd: k.w.totals.usd, trades: k.w.totals.n, won: k.w.totals.wins, lost: k.w.totals.losses, by_account: arr(k.w.accounts).map((a) => ({ account: a.name, usd: a.usd, trades: a.n })), by_day: arr(k.w.days).map((d) => ({ day: d.d, usd: d.usd })), trades_list: t.slice(0, 6).map(tradeOut), setups_turned_down: arr(rej.why).slice(0, 5).map((x) => ({ why: x.why, times: x.n })) }, ...from('The week file', k.built), visual: { kind: 'bars', title: k.w.label, unit: '$', data: { items: arr(k.w.accounts).filter((a) => a.n).map((a) => [a.name, Math.round(a.usd)]) }, from: 'The week file' } };
    },
    async alerts() {
      const { b, ev } = await boardEvents(20); if (!b) return gone('the alerts', 'board/board.json');
      const l = ev.filter((e) => !/^(Board|Claude)/.test(e.what)).slice(0, 8);
      return { text: `${l.length ? `The newest notice: ${l[0].when}: ${l[0].what}.`.replace(/([.!?…])\.$/, '$1') : 'No bot notice on the board right now.'} The page itself lists the last 50 from the PC.`, facts: { notices: l.map(({ when, what }) => ({ when, what })) }, ...from('The Board', b.t) };
    },
    async pchealth() {
      const [W, b, h] = await Promise.all([world(), get('board/board.json'), get('nq/data_health.json')]), p = obj(obj(b).pc); if (!b && !W.fresh) return gone('the PC health', 'board/board.json');
      const st = W.fresh ? `The PC is on and posting (${ago(obj(W.m.pc).age)}).` : W.isOff ? `The PC is off by your choice, planned back ${dn(W.back)}.` : 'The PC is not posting.';
      return { text: `${st}${num(p.t) ? ` The board last heard it ${stamp(p.t * 1000, now())}.` : ''}${h ? ` Price files: ${words1(h.say, 120)}` : ''}`, facts: { posting: W.fresh, off_by_choice: W.isOff, planned_back: W.isOff ? W.back : null, last_heard: num(p.t) ? stamp(p.t * 1000, now()) : null, days_off_planned: W.off.filter((d) => d >= W.today), price_files: h ? h.status : null, price_files_say: h ? h.say : null }, ...from('The Board', obj(b).t) };
    },
    async pcstart() {
      const W = await world();
      return { text: `This page is a tool: the downloads and steps to set up, clean or fix the trading PC. ${W.isOff ? `The PC is off by your choice, planned back ${dn(W.back)}.` : 'The PC is not on a planned day off.'} Ask Claude for the next click before you use it.`, facts: { tool: true, off_by_choice: W.isOff, planned_back: W.isOff ? W.back : null }, from: 'The planned PC-off days', ms: null };
    },
    async kalshi() {
      const [c, k] = await Promise.all([get('kalshi/cloud_paper.json'), get('kalshi/k8.json')]); if (!c && !k) return gone('Kalshi', 'kalshi/cloud_paper.json');
      const l = obj(obj(c).live_legs), pool = obj(obj(k).pool);
      return { text: c ? `Paper only: ${usdc(l.net_usd, true)} on ${n0(l.bets)} clock bets, ${n0(l.won)} won, ${n0(l.lost)} lost (${n0(l.won_pct, 1)}%). ${n0(l.open)} open now. Paper is not money.` : `The plan's history: ${n0(pool.won)} of ${n0(pool.n)} won.`, facts: { paper: true, net_usd: l.net_usd, bets: l.bets, won: l.won, lost: l.lost, won_pct: l.won_pct, open: l.open, all_ideas_net_usd: obj(obj(c).all_legs).net_usd, stopped: obj(obj(c).stops).killed, last: arr(obj(c).rows).filter((x) => x.kind !== 'skip').slice(-4).map((x) => ({ day: x.day, bet: x.name, result: x.won === true ? 'won' : x.won === false ? 'lost' : x.kind, usd: x.pnl != null ? x.pnl : x.net })), history: k ? { bets: pool.n, won: pool.won, through: k.through } : null }, ...from('Kalshi clock bets on paper', c ? c.updated : k.updated) };
    },
    async data() {
      const [r, d, i] = await Promise.all([con('before the bell', 'Before the bell'), get('renaissance/databrain.json'), get('nq/hubs/index.json')]), c = arr(obj(d).cards);
      const price = c.find((x) => x.id === 'price'); if (r.nodata && !d) return gone('the Data page', 'nq/hubs/bell.json');
      return { text: r.nodata ? `Price data: ${obj(price).line}` : r.text, facts: { before_the_bell: r.nodata ? null : r.text, cards: c.map((x) => ({ name: x.title, count: arr(x.big).join(' '), state: x.state, as_of: x.asof })), nightly_ok: obj(obj(i).nightly).ok }, from: r.nodata ? from('The data cards', obj(d).graph && d.graph.asof).from : r.from, ms: from('', obj(await get('nq/hubs/bell.json')).asof || obj(obj(d).graph).asof).ms };
    },
    async market() {
      const [r, g, j, e] = await Promise.all([con('day plan', 'Day plan'), con('how did the brain do', 'Grades'), get('nq/hubs/dayplan.json'), get('nq/hubs/edge.json')]); if (r.nodata) return gone('the Market Brain', 'nq/hubs/dayplan.json');
      return { text: r.text, facts: { day: obj(j.plan).day, expect: rows(j.today, 9), levels: arr(j.levels).slice(0, 7).map((x) => ({ name: x.name, price: x.price })), setup_quality: rows(obj(e).today, 5), grade: g.nodata ? null : g.text }, from: r.from, ms: from('', j.asof).ms };
    },
    async dataroom() {
      const j = await get('nq/dataroom.json'), l = arr(obj(j).levels), s = arr(obj(j).sessions).slice(-1)[0]; if (!l.length) return gone('the Data room', 'nq/dataroom.json');
      const px = (k) => obj(l.find((x) => x.k === k)).px;
      return { text: `NQ was last at ${n0(j.last, 2)}. Levels from ${dn(j.ref_day)}: high ${n0(px('pdh'), 2)}, low ${n0(px('pdl'), 2)}, most-traded price ${n0(px('poc'), 2)}, overnight ${n0(px('onl'), 2)} to ${n0(px('onh'), 2)}.`, facts: { last: j.last, ref_day: j.ref_day, levels: l.map((x) => ({ name: x.label, price: x.px })), last_session: s ? { day: s.d, open: s.o, high: s.h, low: s.l, close: s.c, volume: s.v } : null }, ...from('NQ futures bars', j.asof_et) };
    },
    async orderflow() {
      const [r, j, k] = await Promise.all([con('what does the order flow say', 'Order flow'), get('nq/hubs/orderflow.json'), get('nq/of_room.json')]); if (r.nodata) return gone('the order flow', 'nq/hubs/orderflow.json');
      return { text: r.text, facts: { read: rows(j.today, 8), paper_day: k ? k.line : null }, from: r.from, ms: from('', j.asof).ms };
    },
    async terrain() {
      const j = await get('nq/hubs/terrain.json'); if (!j) return gone('the Market terrain', 'nq/hubs/terrain.json');
      const x = obj(j.expected), l = obj(j.latest);
      return { text: `${words1(j.headline, 400)}`, facts: { expected_range_pts: x.pts, expected_for: x.for, vxn: x.vxn, last_day: { day: l.d, range_pts: l.range, high: l.h, low: l.l, close: l.c }, usual_range_by_weekday: arr(j.norms).map((n) => ({ day: n.wd, pts: n.med })), days: arr(j.days) }, ...from('Market terrain (NQ futures bars + VXN)', j.built), visual: { kind: 'bars', title: 'Usual range by weekday', unit: 'points', data: { items: arr(j.norms).map((n) => [n.wd, n.med]) }, from: 'Market terrain' } };
    },
    async vol() {
      const j = await get('nq/hubs/vol.json'); if (!j) return gone('the Volatility weather', 'nq/hubs/vol.json');
      const l = obj(j.latest), f = obj(j.expected);
      return { text: `VIX ${n0(arr(l.vix)[1], 2)}, VXN ${n0(arr(l.vxn)[1], 2)}: ${obj(j.level).word}. Options price NQ to close about ${n0(f.pts)} points up or down from here next session; top to bottom a day is usually wider. ${words1(obj(j.term).words)}`, facts: { vix: arr(l.vix)[1], vxn: arr(l.vxn)[1], vix_9_day: arr(l.vix9d)[1], vix_3_month: arr(l.vix3m)[1], word: obj(j.level).word, higher_than_pct_of_days: obj(j.level).pctl, expected_pts: f.pts, days_like_this_range_pts: { low: obj(j.analog).p25, middle: obj(j.analog).p50, high: obj(j.analog).p75, days: obj(j.analog).n }, forecast: arr(j.forecast).map((x) => ({ day: x.d, level: x.level, why: x.why })) }, ...from('Volatility weather (CBOE)', j.asof), visual: { kind: 'gauge', title: 'VXN against every day since 2021', unit: '%', data: { value: obj(j.level).pctl, min: 0, max: 100, words: obj(j.level).word }, from: 'Volatility weather' } };
    },
    async calendar() {
      const j = await get('nq/hubs/events.json'), nw = await get('nq/news_week.json'); if (!j && !nw) return gone('the Event clock', 'nq/hubs/events.json');
      const p = etParts(now()), hm = String(p.h).padStart(2, '0') + ':' + String(p.mi).padStart(2, '0'), all = arr(obj(j).events).length ? j.events : arr(obj(nw).events), nx = all.filter((e) => e.date > p.ymd || (e.date === p.ymd && String(e.time || '99') >= hm)), big = nx.filter((e) => e.impact === 'high');
      const w = (e) => `${e.title}, ${dn(e.date)} at ${from('', `${e.date} ${e.time || '00:00'} ET`).ms ? stamp(parseWhen(`${e.date} ${e.time || '00:00'} ET`).ms, parseWhen(`${e.date} 00:00 ET`).ms).replace(/^today /, '') : e.time}`;
      return { text: big.length ? `Next big US release: ${w(big[0])}.${big.length > 1 ? ` Then ${big.slice(1, 4).map(w).join('; ')}.` : ''}` : 'No high-impact US release on the calendar right now.', facts: { next: nx.slice(0, 8).map((e) => ({ day: e.date, time_et: e.time, what: e.title, impact: e.impact })), nq_move_after_5_min_pts: Object.fromEntries(Object.values(obj(obj(j).reactions)).map((r) => [r.name, r.m5])) }, ...from('Event clock (official calendars)', j ? j.asof : nw.built), visual: { kind: 'steps', title: 'Next big releases', unit: '', data: { items: big.slice(0, 5).map((e) => ({ t: w(e), done: false })) }, from: 'Event clock' } };
    },
    async deepfield() {
      const j = await get('deepfield/data/status.json'), c = obj(obj(j).counts), a = obj(c.answers), k = obj(await get('deepfield/data/skeptic.json')), b = obj(k.luckWorlds); if (!j || !c.strategies) return gone('Deep Field', 'deepfield/data/status.json');
      return { text: `${n0(c.strategies)} NQ strategies tested and ${n0(c.relations)} market questions asked. ${n0(obj(c.statuses).Rejected)} strategies rejected, ${n0(obj(c.statuses)['Forward Testing'])} on watch, 0 proven once every try is counted.`, facts: { strategies: c.strategies, questions: c.relations, questions_that_hold_up: a['holds up'], rejected: obj(c.statuses).Rejected, on_watch: obj(c.statuses)['Forward Testing'], waiting_in_line: c.queued, luck_check: b.text || null }, ...from('Deep Field', j.at) };
    },
    async kalshilab() {
      const [s, p, st] = await Promise.all([get('kalshilab/data/scan.json'), get('kalshilab/data/paper.json'), get('kalshilab/data/state.json')]), c = obj(obj(s).counts), a = obj(obj(p).stats), m = obj(obj(s).scanned).markets; if (!s || m == null) return gone('Kalshi Lab', 'kalshilab/data/scan.json');
      return { text: `${n0(m)} Kalshi contracts checked: ${n0(c.PAPER || 0)} worth a paper bet, ${n0(c.WATCH || 0)} on watch, ${n0(c.PASS || 0)} written up and passed. ${a.n ? `${n0(a.n)} paper bets settled.` : 'No paper bet has settled yet.'} Real orders are off.`, facts: { contracts_checked: m, worth_a_paper_bet: c.PAPER || 0, on_watch: c.WATCH || 0, passed: c.PASS || 0, paper_bets_settled: a.n || 0, real_orders: obj(st).live ? 'on' : 'off' }, ...from('Kalshi Lab', s.at) };
    },
    async observatory() {
      const j = await get('renaissance/intel/registry.json'), l = arr(obj(j).hubs), n = (x) => l.filter((h) => h.state === x).length, w = l.filter((h) => h.state === 'needs').map((h) => h.name); if (!l.length) return gone('The Observatory', 'renaissance/intel/registry.json');
      return { text: `${n0(l.length)} hubs in the sky: ${n0(n('live'))} live, ${n0(n('partial'))} partly, ${n0(w.length)} waiting for data${w.length ? ` (${w.slice(0, 3).join(', ')}${w.length > 3 ? ' and more' : ''})` : ''}.`, facts: { hubs: l.length, live: n('live'), partly: n('partial'), waiting: w }, ...from('The hub list', '2026-12-25') };
    },
    async giant() {
      const j = await get('renaissance/hubs/giant/brain.json'), st = obj(obj(j).stats), k = obj(st.status); if (!j || !st.claims) return gone('The giant', 'renaissance/hubs/giant/brain.json');
      const best = arr(j.regions).map((r) => ({ part: r.name, findings: r.count, best: obj(arr(r.best)[0]).claim }));
      return { text: `${n0(st.claims)} order flow findings in ${best.length} parts: ${n0(k.kept)} kept, ${n0(k.rejected)} rejected, ${n0(k.waiting)} waiting for data. No order flow trade we tested pays on NQ.`, facts: { findings: st.claims, kept: k.kept, rejected: k.rejected, waiting: k.waiting, tests_counted: st.tests_run, parts: best }, ...from('The giant', '2026-12-25') };
    },
    async galaxy() {
      const j = await get('nq/hubs/research.json'), c = obj(obj(j).counts); if (!j) return gone('the Research galaxy', 'nq/hubs/research.json');
      const wk = arr(j.week);
      return { text: `${n0(arr(j.findings).length)} research write-ups: ${n0(c.kept)} kept, ${n0(c.rejected)} rejected, ${n0(c.testing)} still testing.${wk[0] ? ` Newest (${dn(wk[0].d)}): ${first(wk[0].s)}` : ''}`, facts: { kept: c.kept, rejected: c.rejected, testing: c.testing, notes: c.note, newest: wk.slice(0, 6).map((x) => ({ day: x.d, title: x.t, says: first(x.s) })) }, ...from('Research galaxy', j.asof), visual: { kind: 'split', title: 'Research', unit: 'write-ups', data: { parts: [['Kept', c.kept], ['Rejected', c.rejected], ['Testing', c.testing], ['Notes', c.note]] }, from: 'Research galaxy' } };
    },
    async liquidity() {
      const [r, j] = await Promise.all([con('liquidity levels', 'Liquidity map'), get('nq/hubs/liquidity.json')]); if (r.nodata) return gone('the Liquidity map', 'nq/hubs/liquidity.json');
      const L = arr(j.levels), lv = (s) => L.filter((x) => x.side === s).sort((a, b) => Math.abs(a.dist) - Math.abs(b.dist)).slice(0, 4).map((x) => ({ price: x.price, name: x.name, touch_pct: Math.round(x.p_touch * 100), turns_back_pct: Math.round(x.p_reject * 100) }));
      const draw = arr(j.today).find((x) => x.k === 'Draw');
      return { text: `${draw ? `Most likely level further off (a quarter of a day's range or more): ${draw.v}. ` : ''}${r.text}`, facts: { price: j.price, for_session: j.for_session, most_likely_visit: draw ? draw.v : null, above: lv('above'), below: lv('below'), right_so_far: j.score ? `${j.score.hits} of ${j.score.tries}` : null }, from: r.from, ms: from('', j.asof).ms };
    },
    async gamma() {
      const [r, j] = await Promise.all([con('gamma levels', 'Gamma field'), get('nq/hubs/gamma.json')]); if (r.nodata) return gone('the Gamma field', 'nq/hubs/gamma.json');
      return { text: r.text.replace(/^The gamma hub has no price levels: it is one number a day\. /, ''), facts: { day: obj(j.last).date, gamma_bn: obj(j.last).gex, sign: obj(j.last).sign, says: obj(j.regime).say, days_in_a_row: obj(j.streak).days, dark_pool_pct: num(obj(j.last).dix) == null ? null : Math.round(j.last.dix * 1000) / 10, next_day_range_pts: { low: obj(j.next_range).lo, middle: obj(j.next_range).mid, high: obj(j.next_range).hi } }, from: r.from, ms: from('', j.asof).ms };
    },
    async twins() {
      const [r, j] = await Promise.all([con('twin days', 'Twin days'), get('nq/hubs/twin_days.json')]); if (r.nodata) return gone('the Twin days', 'nq/hubs/twin_days.json');
      return { text: r.text, facts: { of_day: obj(j.today).d, went_up_next: `${obj(j.verdict).up} of ${obj(j.verdict).n}`, median_next_pts: obj(j.verdict).median_pts, twins: arr(j.twins).map((x) => ({ day: x.d, alike_pct: x.sim, next_day: x.next_dir })), right_so_far: `${obj(j.score).hits} of ${obj(j.score).tries}` }, from: r.from, ms: from('', j.asof).ms };
    },
    async scout() {
      const [r, j, s] = await Promise.all([con('what did the spiders find', 'Scout'), get('nq/hubs/crawler.json'), get('nq/hubs/spider_signals.json')]); if (r.nodata) return gone('Scout', 'nq/hubs/crawler.json');
      return { text: r.text, facts: { catches: arr(j.catches).map((x) => ({ day: x.t, what: x.text })), newest_facts: arr(j.memory).slice().sort((a, b) => String(b.first).localeCompare(String(a.first))).slice(0, 6).map((x) => ({ day: x.first, what: x.t, source: x.src })), next_reads: arr(j.schedule).map((x) => ({ when: String(x.t).slice(0, 16), what: x.what })), spiders: Object.entries(obj(obj(s).grades)).filter(([, g]) => g.n >= 12).map(([k, g]) => ({ spider: k, right: `${g.hits} of ${g.n}`, right_pct: g.hit_rate })) }, from: r.from, ms: from('', j.asof).ms };
    },
    async earnings() {
      const [r, j] = await Promise.all([con('next earnings that move NQ', 'Earnings radar'), get('nq/hubs/earnings.json')]); if (r.nodata) return gone('the Earnings radar', 'nq/hubs/earnings.json');
      return { text: r.text, facts: { usual_nq_move_pct: obj(j.summary).abs_pct, usual_nq_move_pts: obj(j.summary).abs_pts, normal_day_pct: obj(obj(j.summary).base).abs_pct, companies: arr(j.cos).map((c) => ({ company: c.name, next: c.next, date_is: c.next_label, usual_nq_move_pts: c.abs_pts, up: `${c.up} of ${c.prints}` })).sort((a, b) => String(a.next).localeCompare(String(b.next))) }, from: r.from, ms: from('', j.asof).ms };
    },
    async rates() {
      const [r, j] = await Promise.all([con('yield curve', 'Rates & Fed'), get('nq/hubs/rates.json')]); if (r.nodata) return gone('Rates & Fed', 'nq/hubs/rates.json');
      const s = obj(j.summary), f = obj(j.fomc);
      return { text: r.text, facts: { day: s.d, two_year_pct: s.y2, ten_year_pct: s.y10, thirty_year_pct: s.y30, three_month_pct: s.y3m, two_ten_gap_bp: s.s210, inverted: s.inverted, ten_year_week_bp: s.bp10_wk, fed_range_pct: f.range, fed_last: `${f.action} ${f.latest}`, fed_next: f.next, usual_nq_move_on_fed_day_pts: obj(j.nq).med_mv, says: obj(j.note).text }, from: r.from, ms: from('', j.asof).ms, visual: { kind: 'line', title: 'Yield curve', unit: '%', data: { points: arr(j.mats).map((m, i) => [m, arr(arr(j.curve).slice(-1)[0])[i + 1]]).filter((x) => num(x[1]) != null) }, from: 'Rates & Fed' } };
    },
    async graph() {
      const j = await get('renaissance/databrain.json'), g = obj(obj(j).graph); if (!num(g.notes)) return gone('the Knowledge graph', 'renaissance/databrain.json');
      return { text: `${n0(g.notes)} notes joined by ${n0(g.links)} links in ${n0(g.groups)} groups. The biggest: ${arr(g.g).slice(0, 3).map((x) => `${x[0]} (${n0(x[1])})`).join(', ')}.`, facts: { notes: g.notes, links: g.links, groups: arr(g.g).slice(0, 12).map((x) => ({ group: x[0], notes: x[1] })) }, ...from('Knowledge graph', g.asof) };
    },
    async secondbrain() {      // the counts are the public notes of Olympus; his own notes are read on the page itself, on this phone
      const j = await get('renaissance/databrain.json'), g = obj(obj(j).graph); if (!num(g.notes)) return gone('the Second brain', 'renaissance/databrain.json');
      return { text: `The Second brain is all your notes as one living brain. Olympus alone has ${n0(g.notes)} notes joined by ${n0(g.links)} links; your own notes light up in it on your phone, and nowhere else.`, facts: { notes: g.notes, links: g.links }, ...from('Second brain', g.asof) };
    },
    async brainview() {
      const [r, j] = await Promise.all([con('what have we learned', 'Brain view'), get('nq/hubs/brain_summary.json')]); if (r.nodata) return gone('the Brain view', 'nq/hubs/brain_summary.json');
      return { text: r.text, facts: { notes: j.total, areas: arr(j.areas).map((a) => ({ area: a.label, notes: a.n, new_this_week: a.new7 })), newest: arr(j.newest).slice(0, 5).map((x) => ({ day: x.day, what: x.text })), lessons: arr(j.lessons).map((x) => x.text) }, from: r.from, ms: from('', j.asof).ms };
    },
    async jarvis() {
      const j = await get('renaissance/databrain.json'), c = arr(obj(j).cards).find((x) => x.id === 'search');
      return { text: `That is me. I can open, read, search and compare all ${PAGES.length} pages of Olympus${c ? `, and search ${n0(arr(c.big)[0])} saved documents` : ''}. Ask by voice or text.`, facts: { pages: PAGES.length, areas: Object.values(AREAS), documents: c ? arr(c.big)[0] : null, document_kinds: c ? c.line : null }, ...from('The page map', c && c.asof) };
    },
    async night() {
      const n = await Now.night(); if (!n.rows.length && !n.dates.length) return gone('the Night report', 'board/board.json');
      return { text: [n.off ? 'Quiet night: the bots are off.' : n.paused ? 'Quiet night: trading is paused.' : n.asOf ? `Last word from the PC: ${n.asOf}.` : '', n.pauseText, n.dec ? `Waiting for your yes or no: ${n.dec.q}` : n.decKnown ? 'Nothing waits for your yes or no.' : '', n.dates[0] ? `Next: ${n.dates[0].day}: ${n.dates[0].t}.` : ''].filter(Boolean).join(' '), facts: { waiting: n.dec ? { question: n.dec.q, why: n.dec.why, open: n.dec.n } : null, next_dates: n.dates.map((d) => ({ day: d.day, what: d.t })), accounts: n.rows.map((r) => `${r.name}: ${r.bal}, ${r.goText}${r.roomText ? ', ' + r.roomText + ' room' : ''}`), claude_notes: n.notes.map((x) => ({ day: x.day, what: x.t })) }, ...from('The site\'s own files', obj(await get('board/board.json')).t) };
    },
    async settings() {
      const t = sget('ren.theme');
      return { text: `This page is a tool: looks, alerts, names and the PC link. ${t ? `This phone is set to ${t === 'light' ? 'light' : 'dark'} mode.` : 'No light or dark choice is saved on this phone: each page uses its own.'}`, facts: { tool: true, theme: t || 'the page\'s own' }, from: 'This phone\'s settings', ms: null };
    },
    async obsidian() { let on = false; try { on = !!JSON.parse(localStorage.getItem('jarvis.vault') || 'null').token; } catch (e) { /* no key here */ } return tool(on ? 'Tap the Obsidian box on Home: your notes open right here, with a search and every folder.' : 'Tap the Obsidian box on Home. The first time you make one key at GitHub and paste it there, about two minutes. After that your notes open on that page.', { writes: ['the day', 'decisions', 'work left open'] }); },
    async remote() { return tool('It sends a sentence from your phone to your Mac: open an app, find a file, start a check. The Mac has to be on, and the phone is let in once with a code.', { needs: ['the Mac is on', 'the phone is let in once'] }); },
    async agencyall() { return tool('It holds the rest of the agency: the first client in 4 steps, before and after, samples for other trades, prices, drafts to approve. Nothing is sent from there.', { steps: ['Pick', 'Show', 'Call', 'Close'] }); },
    async videos() {
      const j = await get('videos/list.json'), n = arr(obj(j).videos).length; if (!n) return gone('the video list', 'videos/list.json');
      return { text: `${plural(n, 'video')} on the list. Google's Gemini watches them for free, up to ${j.hours} hours of video a day, and one note each goes into Obsidian.`, facts: { videos: n, hours_a_day: j.hours }, from: 'The video list', ms: null };
    },
    async widget() {
      const W = await world();
      return { text: `This page is a tool: it puts your accounts on the iPhone Home Screen in 3 steps, free, about 2 minutes. It would show ${plural(W.rows.length, 'account')}${W.rows[0] ? `, such as ${acctLine(W.rows[0])}` : ''}.`, facts: { tool: true, steps: ['Get the free Scriptable app', 'Copy the script on the page', 'Add the widget to the Home Screen'], shows: W.rows.map(acctLine) }, ...acctSrc(W) };
    },
    async today() {
      const p = await planner(); if (!p || !p.has) return noPlan('today is empty');
      const s = p.PC.todaySummary(p.tasks, p.st, now()), open = s.tasks.filter((x) => !x.done), own = s.events.filter((e) => !p.PC.DAY_MARKS.some((m) => m[0] === e.title));
      const f = p.PC.dayFocusOf(p.st, p.day);
      return { text: `${f ? `Focus: ${words1(f, 120)}. ` : ''}${open.length ? `${plural(open.length, 'task')} today${p.L.overdue.length ? ` (${n0(p.L.overdue.length)} overdue)` : ''}: ${names(open).join('; ')}.` : 'No open task today.'} ${own.length ? `Events: ${own.slice(0, 4).map((e) => `${e.start ? p.PC.fmtTime(e.start) + ' ' : ''}${words1(e.title, 60)}`).join('; ')}.` : 'No event of your own today.'}`, facts: { day: p.day, focus: f || null, open_tasks: open.slice(0, 12).map((x) => ({ task: x.title, due: x.due })), done_today: s.tasks.length - open.length, events: own.slice(0, 10), overdue: p.L.overdue.length }, ...PL };
    },
    async thisweek() {
      const p = await planner(), nw = await get('nq/news_week.json'), t = day(), rel = (a, z) => arr(obj(nw).events).filter((e) => e.date >= a && e.date <= z).map((e) => ({ day: e.date, time_et: e.time, what: e.title }));
      if (!p || !p.has) { const r = rel(t, addDays(t, 7)); return { text: `Nothing is saved on the Planner on this phone yet. On the market calendar in the next 7 days: ${r.length ? r.map((e) => `${e.what}, ${dn(e.day)}`).join('; ') : 'no big release'}.`, facts: { saved: 0, releases: r }, ...PL }; }
      const ws = p.PC.weekStart(p.day), we = addDays(ws, 6), due = p.tasks.filter((x) => !x.done && x.due >= ws && x.due <= we).sort(p.PC.sortTasks), ev = p.PC.expand(p.st.events, ws, we), g = p.PC.weekGoals(p.st.goals, ws), r = rel(ws, we);
      return { text: `This week: ${plural(due.length, 'open task')}, ${plural(ev.length, 'event')}, ${plural(g.length, 'weekly goal')}.${due.length ? ` Tasks: ${names(due, 4).join('; ')}.` : ''}${r.length ? ` Market: ${r.map((e) => `${e.what}, ${dn(e.day)}`).join('; ')}.` : ''}`, facts: { week: `${ws} to ${we}`, tasks: due.slice(0, 12).map((x) => ({ task: x.text, due: x.due })), events: ev.slice(0, 12).map((e) => ({ day: e.occ, time: e.start, what: e.title })), goals: g.map((x) => ({ goal: x.title, done: !!x.done })), releases: r }, ...PL };
    },
    async tasks() {
      const p = await planner(); if (!p || !p.has) return noPlan('there are no tasks');
      const open = p.tasks.filter((x) => !x.done), L = p.L, dept = {}; open.forEach((x) => { const k = arr(p.PC.DEPTS.find((d) => d[0] === x.dept))[1] || 'No area'; dept[k] = (dept[k] || 0) + 1; });
      return { text: `${plural(open.length, 'open task')}: ${n0(L.overdue.length)} overdue, ${n0(L.today.length)} today, ${n0(L.upcoming.length + L.tomorrow.length)} coming up.${open.length ? ` First: ${names(L.overdue.concat(L.today, L.tomorrow, L.upcoming, L.inbox, L.anytime), 4).join('; ')}.` : ''}`, facts: { open: open.length, overdue: names(L.overdue, 8), today: names(L.today, 8), tomorrow: names(L.tomorrow, 5), coming_up: L.upcoming.slice(0, 8).map((x) => ({ task: x.text, due: x.due })), waiting: names(L.waiting, 5), by_area: dept, done: L.done.length }, ...PL };
    },
    async goals() {
      const p = await planner(); if (!p || !p.has) return noPlan('there are no goals');
      const g = p.st.goals.filter((x) => !x.archived), open = g.filter((x) => !x.done), row = (x) => { let q = null; try { q = p.PC.goalProgress(x, { tasks: p.tasks, goals: p.st.goals, fin: [], paid: null, accts: [] }); } catch (_) { q = null; } return { goal: x.title, level: x.level, due: x.deadline || null, progress_pct: num(obj(q).pct) }; };
      return { text: g.length ? `${plural(open.length, 'open goal')}, ${n0(g.length - open.length)} done. ${open.slice(0, 4).map((x) => { const r = row(x); return `${words1(x.title, 70)}${r.progress_pct != null ? ` (${Math.round(r.progress_pct)}%)` : ''}`; }).join('; ')}.` : 'No goal saved yet. Open the page and add the first one.', facts: { open: open.length, done: g.length - open.length, goals: open.slice(0, 10).map(row) }, ...PL };
    },
    async money() {
      const [W, k, r] = await Promise.all([world(), weekOf(), Now.ask('how much real money so far')]), g = W.goals, f = W.rows.find((x) => x.funded), l = arr(g.ladder);
      if (!g.updated && !k) return gone('the Money page', 'business/goals.json');
      const paid = r && /\$0 in/.test(r.text) ? 0 : null;
      return { text: `${r ? r.text.replace(/\n/g, ' ') : f ? `ATLAS shows ${usd(f.bal, true)}, not money until MFFU pays it out.` : ''}${k ? ' ' + k.line : ''}${f ? ` The first payout is ${usd(f.go)} away.` : ''}`, facts: { trading_paid_you_usd: paid, sim_profit_not_cash_usd: f ? Math.round(f.bal) : null, to_first_payout_usd: f ? Math.round(f.go) : null, week_usd_on_the_accounts: k ? k.w.totals.usd : null, eval_costs: l.filter((x) => num(x.usd) < 0).map((x) => ({ what: x.what, usd: x.usd, day: x.date })), if_the_market_is_weak: g.bad_case, rules: arr(g.rules).map((x) => arr(x)[0]) }, ...from(f ? `${acctSrc(W).from.split(';')[0]} + the goals file` : 'The goals file', g.updated) };
    },
    async picks() {
      const j = await get('nq/hubs/portfolio.json'), s = obj(obj(j).summary); if (!j) return gone('Spider Picks', 'nq/hubs/portfolio.json');
      const p = arr(j.picks);
      return { text: `${p.length ? `${plural(p.length, 'pick')} now: ${p.slice(0, 4).map((x) => x.asset || x.ticker).join(', ')}.` : 'No stock picks yet: there is not enough proof.'} ${plural(arr(j.watching).length, 'signal')} watched: ${[...new Set(arr(j.watching).map((x) => x.asset))].slice(0, 5).join(', ')}. ${words1(j.risk_line)}. Olympus never places an order.`, facts: { picks: p.slice(0, 8), watching: arr(j.watching).slice(0, 8).map((x) => ({ asset: x.asset, leans: x.direction, why: x.why, not_yet: x.reason })), status: j.note, record: obj(j.track).line, last_close: s.last_close }, ...from('Spider Picks', j.asof) };
    },
    async payouts() {
      const [W, r, p] = await Promise.all([world(), Now.ask('when is my next payout'), get('business/payday.json')]), f = W.rows.filter((x) => x.funded); if (!f.length && !p) return gone('the payouts', 'board/board.json');
      const a = Object.values(obj(obj(obj(obj(p).rows).H2).accounts));
      return { text: r ? r.text.replace(/\n/g, ' ') : f.map((x) => `${acctLine(x)}. MFFU pays $250 at $1,350.`).join(' '), facts: { funded: f.map((x) => acctRow(W, x)), first_payout: { at_profit_usd: 1350, pays_usd: 250, then: '$1,000 at $2,100 profit on a 25K' }, you_keep_pct: 80, sim_payouts_max: 5, older_estimate: p ? { made: p.date, note: 'made before the pause: dates are later now', accounts: a.map((x) => ({ account: x.name, middle_date: x.first_pay_med, usd: x.first_pay_usd })) } : null }, ...acctSrc(W), ...(f[0] ? { visual: { kind: 'path', title: 'First payout', unit: '$', data: { start: 0, now: Math.round(f[0].bal), goal: 1350, floor: f[0].room != null ? Math.round(f[0].bal - f[0].room) : undefined }, from: acctSrc(W).from } } : {}) };
    },
    async plan() {
      const [r, d, j] = await Promise.all([con('money plan', 'Money plan'), get('business/decisions.json'), get('business/plan.json')]), t = day(); if (r.nodata) return gone('the Money plan', 'business/plan.json');
      const todo = arr(obj(d).todo).filter((x) => isObj(x) && !(x.until && x.until < t)), ask = todo.filter((x) => x.ask), open = arr(obj(d).items).filter((x) => isObj(x) && x.status === 'open');
      const W = await world();
      const held = W.paused ? await Facts.planText() : null;
      return { text: held && !held.nodata ? held.text : r.text, facts: { plan_before_the_pause: r.text, made_before_the_pause: W.paused, waiting_for_your_yes_or_no: ask.map((x) => ({ question: x.what, by: x.by })).concat(open.map((x) => ({ question: x.question, advice: x.recommend, usd_a_month: x.usd_month }))).slice(0, 6), prices_usd: obj(j).prices, to_do: todo.filter((x) => !x.ask).map((x) => ({ what: x.what, by: x.by })) }, from: r.from, ms: from('', obj(j).date).ms };
    },
    async ledger() {
      const j = await get('ledger/rules.json'), raw = sget('ledger.v1'), a = Object.values(obj(obj(j).accounts)).filter(isObj), P = obj(obj(j).plans); let mine = null;
      if (raw) { try { const C = await mod('../ledger/ledgercore.js'), st = C.loadState(raw); if (st.entries.length) mine = { t: C.totals(st.entries, null, day()), n: st.entries.length }; } catch (_) { mine = null; } }
      if (!j && !mine) return gone('the Ledger', 'ledger/rules.json');
      const cost = a.reduce((s, x) => s + (num(x.price) || 0), 0);
      return mine ? { text: `Your entries on this phone (${n0(mine.n)}): net ${usdc(mine.t.net, true)}, ${usdc(mine.t.income)} in, ${usdc(mine.t.costs)} out. This month ${usdc(mine.t.month.net, true)}.`, facts: { entries: mine.n, net_usd: mine.t.net, in_usd: mine.t.income, out_usd: mine.t.costs, month_net_usd: mine.t.month.net }, from: 'Your Ledger (this phone)', ms: null, private: true }
        : { text: `Two eval costs on file: ${a.map((x) => `${usdc(x.price)} for the ${words1(x.name, 50)}`).join(', ')}, ${usdc(cost)} in all. You have typed nothing into the Ledger on this phone yet.`.replace('Two eval costs', plural(a.length, 'eval cost')), facts: { eval_costs: a.map((x) => ({ what: x.name, usd: x.price, day: x.paid })), total_usd: Math.round(cost * 100) / 100, your_prices_usd: Object.fromEntries(Object.values(P).map((x) => [x.name, x.price_owner])) }, ...from('Your real MFFU prices', obj(obj(j).source).built) };
    },
    async taxes() {
      const B = await mod('./biz.js?v=b27'), pct = B ? B.TAX_PCT : 30, keep = B ? B.SPLIT : 0.8, nx = B ? B.nextTaxDate(day()) : null, mine = 1000 * keep, pot = Math.round(mine * pct / 100);
      return { text: `Set ${pct}% of every payout aside. A $1,000 payout is ${usd(mine)} to you, ${usd(pot)} to the tax pot, ${usd(mine - pot)} yours.${nx ? ` Next estimated-tax date: ${dn(nx)}.` : ''} Education, not tax advice.`, facts: { set_aside_pct: pct, example: { payout_usd: 1000, to_you_usd: mine, tax_pot_usd: pot, yours_usd: mine - pot }, next_estimated_tax_date: nx }, from: "The Taxes page's rule and the IRS dates", ms: null, visual: { kind: 'split', title: 'A $1,000 payout', unit: '$', data: { parts: [['MFFU', 1000 - mine], ['Tax pot', pot], ['Yours', mine - pot]] }, from: "The Taxes page's rule" } };
    },
    async agency() {
      const j = await get('renaissance/agency_bot.json'), m = obj(obj(j).money), p = obj(obj(j).pipeline); if (!j) return gone('the Agency', 'renaissance/agency_bot.json');
      return { text: `${usd(m.collected)} collected so far, ${n0(m.clients)} clients. ${n0(p.waiting)} drafts wait for your OK; if every one signed: ${usd(obj(p.if_all_sign).first_year)} in the first year (a realistic forecast is ${usd(p.forecast_first_year)}). First up: ${arr(j.top).slice(0, 3).map((x) => x.name).join(', ')}.`, facts: { collected_usd: m.collected, monthly_usd: m.mrr, clients: m.clients, month_goal_usd: j.goal_month, drafts_waiting: p.waiting, if_all_sign_first_year_usd: obj(p.if_all_sign).first_year, forecast_first_year_usd: p.forecast_first_year, stages: arr(p.stages).filter((x) => x.n).map((x) => ({ stage: x.label, leads: x.n })), top: arr(j.top).slice(0, 6).map((x) => ({ business: x.name, town: x.town, trade: x.trade, offer: x.package, setup_usd: x.setup, monthly_usd: x.monthly, stage: x.stage })), businesses_found: obj(j.pool).businesses }, ...from('The agency bot', j.made) };
    },
    async agencyhq() {
      const [s, of, b] = await Promise.all([get('agency/leads/summary.json'), get('agency/offers/offers.json'), get('renaissance/agency_bot.json')]); if (!s && !of) return gone('Agency HQ', 'agency/leads/summary.json');
      const k = arr(obj(of).packages);
      return { text: `${usd(obj(obj(b).money).collected || 0)} collected so far. ${n0(obj(s).n)} leads found, ${n0(obj(obj(s).pipe).called)} called. Prices: ${k.map((x) => `${x.name} ${usd(x.price)} + ${usd(x.monthly)} a month`).join(', ')}.`, facts: { collected_usd: obj(obj(b).money).collected, leads: obj(s).n, called: obj(obj(s).pipe).called, next: obj(s).next, prices: k.map((x) => ({ name: x.name, setup_usd: x.price, monthly_usd: x.monthly, days: x.days })) }, ...from('The agency files', obj(s).t || obj(of).as_of) };
    },
    async demos() {
      const j = await get('agency/demos/summary.json'); if (!j) return gone('the demo sites', 'agency/demos/summary.json');
      return { text: `${plural(j.n, 'demo site')} to show a lead: roofer, car detailer, restaurant, real estate, shed builder. Open the one closest to their trade; the page puts their name on it.`, facts: { demos: j.n, kinds: ['roofer', 'car detailer', 'restaurant', 'real estate', 'shed builder'], next: j.next }, ...from('The demo list', j.t) };
    },
    async factory() {
      const j = await get('agency/factory/sites.json'), s = arr(obj(j).sites); if (!j) return gone('the Site factory', 'agency/factory/sites.json');
      const by = {}; s.forEach((x) => { by[x.town] = (by[x.town] || 0) + 1; }); const top = Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, 6), hot = s.filter((x) => x.heat === 'hot').length;
      return { text: `${n0(j.count)} sites built, ${n0(s.filter((x) => x.ready).length)} ready to show, ${n0(hot)} for hot leads. Most in ${top.slice(0, 3).map(([t, n]) => `${t} (${n0(n)})`).join(', ')}.`, facts: { sites: j.count, ready: s.filter((x) => x.ready).length, hot, by_town: top.map(([town, n]) => ({ town, sites: n })) }, from: 'The site factory list', ms: null };
    },
    async audits() {
      const j = arr(await get('agency/audit/audits.json')); if (!j.length) return gone('the audits', 'agency/audit/audits.json');
      return { text: `${plural(j.length, 'website check')}: ${j.map((x) => `${x.name} got a ${x.grade} (${n0(x.lcp_s, 1)} s to load on a phone)`).join(', ')}. These are examples to show how a check reads.`, facts: { checks: j.map((x) => ({ site: x.name, grade: x.grade, load_seconds: x.lcp_s, accessibility: x.a11y, day: x.when })) }, ...from('The website checks', j.map((x) => x.when).sort().pop()) };
    },
    async callscript() {
      const [s, r] = await Promise.all([get('agency/callscript.json'), get('agency/callrules.json')]); if (!s) return gone('the call script', 'agency/callscript.json');
      return { text: `The opener: "${words1(fill(s.opener), 260)}" Then ${plural(arr(s.questions).length, 'question')}, the close, and answers to ${plural(arr(s.objections).length, 'objection')}.${r ? ` ${words1(arr(r.rules5)[0], 200)}` : ''}`, facts: { opener: fill(s.opener), why: fill(s.why), questions: fill(s.questions), close: fill(s.close), objections: arr(s.objections).map((x) => ({ they_say: x.title, you_say: fill(arr(x.lines)[0]) })), calling_rules: arr(obj(r).rules5) }, ...from('The call script and rules', obj(r).checked) };
    },
    async expert() {
      const j = await get('agency/expert/playbook.json'); if (!j) return gone('the Website expert', 'agency/expert/playbook.json');
      const f = arr(j.offers);
      return { text: `The website playbook: ${plural(f.length, 'offer')} with prices, ${plural(arr(j.niches).length, 'trade')} and ${plural(arr(j.cards).length, 'how-to card')}. ${f[0] ? `A ${String(f[0].name).toLowerCase()} usually sells for ${usd(f[0].usd_low)} to ${usd(f[0].usd_high)}.` : ''}`, facts: { offers: f.slice(0, 8).map((x) => ({ name: x.name, from_usd: x.usd_low, to_usd: x.usd_high, monthly_from_usd: x.mo_low, days: x.days })), trades: arr(j.niches).map((x) => x.name), cards: arr(j.cards).map((x) => x.title) }, ...from('The website playbook', j.updated) };
    },
    /* the hubs of 12-26 (HUBS): the finding in the page's own words (headline / one), or the sentence below built from the page's own numbers */
    ...Object.fromEntries(HUBS.map((id) => [id, () => hub(id)])),
    async lifemap() {
      const C = await mod('../renaissance/hubs/lifecore.js?v=1'), d = C && C.read({ getItem: sget }), src = { from: 'Your Planner (this phone)', ms: null, private: !planOpen() }; if (!C) return null;
      const f = arr(C.findings(C.lifeMap(d, now()))).map((x) => words1(typeof x === 'string' ? x : obj(x).t || obj(x).text || obj(x).say, 200)).filter(Boolean);
      return { text: f.length ? f.slice(0, 3).join(' ') : 'The Life map draws your time, habits and goals from the Planner on this phone. There is not enough saved yet to draw a line.', facts: { findings: f.length, tasks: arr(d.tasks).length }, ...src };
    },
    async streaks() {
      const C = await mod('../renaissance/hubs/lifecore.js?v=1'), src = { from: 'Your Planner (this phone)', ms: null, private: !planOpen() }; if (!C) return null;
      const s = obj(C.streaks(C.read({ getItem: sget }), now())), l = arr(s.list);
      return { text: l.length ? words1(String(C.sayStreaks(s)), 300) : 'No habit is saved on this phone yet. Open Streaks and plant the first one: every day you do it, the crystal grows.', facts: { habits: l.length }, ...src };
    },
    async memelab() {
      const [t, m, k] = await Promise.all([get('memelab/data/tests.json'), get('memelab/data/money.json'), get('memelab/data/paper.json')]); if (!t && !m) return gone('the Meme lab', 'memelab/data/tests.json');
      return { text: `Paper only, no wallet. ${t ? `${n0(t.passed)} of ${n0(t.tested)} tested ideas passed.` : ''} ${words1(obj(m).answer, 300)} ${k ? `The paper desk has ${usd(k.equity)} of the ${usd(k.start)} it started with.` : ''}`.replace(/ +/g, ' ').trim(), facts: { ideas_tested: obj(t).tested, passed: obj(t).passed, paper_start_usd: obj(k).start, paper_now_usd: obj(k).equity, paper_only: true }, ...from('The Meme lab files', obj(t).made || obj(m).made) };
    },
    async salesroom() {
      const j = await get('jarvis/bizpack/calllist.json'); if (!j) return gone('the Sales room', 'jarvis/bizpack/calllist.json');
      return { text: `Practise a sales call out loud: JARVIS plays the shop owner and pushes back. ${n0(j.n)} real shops are on the call list to practise for. First: ${arr(j.leads).slice(0, 3).map((x) => `${x.name} (${x.town})`).join(', ')}.`, facts: { shops_on_the_list: j.n, first: arr(j.leads).slice(0, 5).map((x) => ({ name: x.name, town: x.town, trade: x.trade, why: x.why })) }, ...from('The call list', j.as_of) };
    },
    async coach() {
      const L = await mod('./coach/lessons.js'), n = arr(obj(L).LESSONS).length, begun = !!sget('jarvis.coach.v1'); if (!n) return null;
      return { text: `${n} short trading lessons with a quiz, about 3 minutes a day. ${begun ? 'Your progress is saved on this phone: open it for today\'s lesson.' : 'You have not started on this phone yet: open it for the first lesson.'}`, facts: { lessons: n, started_on_this_phone: begun }, from: 'The Trading coach', ms: null };
    },
    async memory() {
      const n = arr(obj(sjson('jarvis.memory.v1')).items).length;
      return { text: n ? `JARVIS remembers ${plural(n, 'thing')} you told him, on this phone only. Open My memory to read, change or delete any of them.` : 'Nothing is saved in My memory on this phone yet. Say "remember that ..." and it lands there.', facts: { saved_on_this_phone: n }, from: 'My memory (this phone)', ms: null, private: true };
    },
    async voice() {
      const v = Object.keys(obj(await get('jarvis/voices/lines.json'))); if (!v.length) return gone("JARVIS's voice", 'jarvis/voices/lines.json');
      return { text: `${plural(v.length, 'voice')} to hear and pick from: ${v.map((x) => x[0].toUpperCase() + x.slice(1)).join(', ')}. The choice stays on this phone.`, facts: { voices: v }, from: 'The voice list', ms: null };
    },
    async ops() {
      const j = await get('agency/ops/services.json'), l = arr(obj(j).services); if (!l.length) return gone('Run the agency', 'agency/ops/services.json');
      return { text: `${plural(l.length, 'service')}, each with its steps and the next thing to do per client: ${l.map((x) => x.title).join(', ')}.`, facts: { services: l.map((x) => ({ name: x.title, steps: arr(x.steps).length })) }, from: 'The service list', ms: null };
    },
    async clients() {
      const l = arr(obj(sjson('agency.clients.v1')).list).filter(isObj), real = l.filter((x) => !x.sample).length, p = await get('agency/portal/price.json'), k = obj(obj(p).package);
      return { text: `${real ? `${plural(real, 'client')} on this phone.` : 'No client is saved on this phone yet.'} Each one gets a form, a progress page and a report.${k.setup ? ` The ${k.name} is ${usd(k.setup)} + ${usd(k.monthly)} a month.` : ''}`, facts: { clients_on_this_phone: real, setup_usd: k.setup, monthly_usd: k.monthly }, from: 'Your client desk (this phone)', ms: null, private: true };
    },
    async closing() {
      const j = await get('agency/offers/offers.json'), k = arr(obj(j).packages); if (!k.length) return gone('the Closing room', 'agency/offers/offers.json');
      return { text: `Walks a call from the first question to a signed page. The prices it uses: ${k.map((x) => `${x.name} ${usd(x.price)} + ${usd(x.monthly)} a month`).join(', ')}.`, facts: { prices: k.map((x) => ({ name: x.name, setup_usd: x.price, monthly_usd: x.monthly })) }, ...from('The price list', j.as_of) };
    },
    async top100() {
      const j = await get('agency/leads/top100.json'), l = arr(obj(j).leads); if (!l.length) return gone('the Top 100', 'agency/leads/top100.json');
      return { text: `${plural(l.length, 'shop')} picked out of ${n0(j.looked_at)} checked. Talk to these first: ${l.slice(0, 3).map((x) => `${x.name} in ${x.town} (${first(obj(arr(x.facts)[0]).t)})`).join('; ')}.`, facts: { looked_at: j.looked_at, first: l.slice(0, 8).map((x) => ({ rank: x.rank, name: x.name, town: x.town, trade: x.trade, why: obj(arr(x.facts)[0]).t, offer: obj(x.pkg).name })) }, ...from('The checked lead list', j.checked) };
    },
    async makesite() {
      const j = await get('agency/factory/samples.json'), l = arr(obj(j).samples); if (!l.length) return gone('Make a site', 'agency/factory/samples.json');
      return { text: `Fill in one form and get twelve website looks for a client. ${plural(l.length, 'made-up client')} to try it with: ${l.map((x) => x.name).slice(0, 4).join(', ')}.`, facts: { looks: 12, samples: l.length }, from: 'The site maker', ms: null };
    },
    async leadlists() {
      const [s, c] = await Promise.all([get('agency/leads/summary.json'), get('agency/leads/checked.json')]); if (!s) return gone('the Lead lists', 'agency/leads/summary.json');
      const k = obj(obj(c).callers);
      return { text: `${n0(s.n)} leads found, ${n0(obj(s.pipe).called)} called. ${words1(s.next, 200)}${k.asked ? ` The robot checked ${n0(k.asked)} of them: ${n0(k.has_site)} do have a site after all.` : ''}`, facts: { leads: s.n, called: obj(s.pipe).called, checked: k.asked, have_a_site: k.has_site, next: s.next }, ...from('The lead lists', obj(c).checked || s.t) };
    },
    /* the agency's tools: nothing to read but what they make, and whether something is saved here */
    ...Object.fromEntries(Object.entries(TOOLS).map(([id, [text, key]]) => [id, async () => { const on = !!sget(key); return { text: `${text} ${on ? 'Your last work is saved on this phone.' : 'Nothing is saved on this phone yet.'}`, facts: { tool: true, saved_on_this_phone: on }, from: 'The tool itself (this phone)', ms: null }; }])),
    /* Personal: connect.js reads this phone's card; the answer never goes to an AI provider */
    async personal() {
      const [a, b, c, d] = await Promise.all([con('personal page', 'Personal'), con('when do I work next', 'Personal'), con('what bills are due', 'Personal'), con('important dates', 'Personal')]);
      const none = !isObj(sjson('ren.personal.v1')) && !sget('ren.personal.lock'), ls = [b, c, d].map((r) => first(r.text)).filter(Boolean);
      return { text: none ? a.text || 'Nothing saved on your Personal page on this phone yet.' : [...new Set(ls)].join(' '), facts: { work: b.text, bills: c.text, dates: d.text }, from: 'Your Personal page (this phone)', ms: null, private: true };
    },
    async work() { const r = await con('when do I work next', 'Personal'); return { text: r.text, facts: { says: r.text }, from: r.from, ms: null, private: true }; },
    async bills() { const r = await con('what bills are due', 'Personal'); return { text: r.text, facts: { says: r.text }, from: r.from, ms: null, private: true }; },
    async dates() { const r = await con('important dates', 'Personal'); return { text: r.text, facts: { says: r.text }, from: r.from, ms: null, private: true }; },
    async security() {
      const s = sjson('ren.personal.v1'), lk = sget('ren.personal.lock'), src = { from: 'Your Personal page (this phone)', ms: null, private: true };
      if (!isObj(s)) return { text: lk ? 'Your Personal page is locked with your passcode: unlock it there to see the security check.' : 'You have not started the security check on this phone. Open it and tick 2-step, a password of its own and backup codes for each account, email first.', facts: { started: false, locked: !!lk }, ...src };
      const l = arr(s.security).filter((x) => isObj(x) && x.name), no2 = l.filter((x) => x.twoStep !== true).map((x) => words1(x.name, 30)), re = l.filter((x) => x.unique !== true).length;
      return { text: l.length ? `${n0(l.length - no2.length)} of ${n0(l.length)} accounts have 2-step on.${no2.length ? ` Still off: ${no2.slice(0, 5).join(', ')}.` : ''} ${re ? `${plural(re, 'account')} without a password of its own ticked.` : 'Every one has its own password.'}` : 'No accounts on the security check yet.', facts: { accounts: l.length, two_step_on: l.length - no2.length, two_step_off: no2, own_password_missing: re }, ...src };
    },
    async backup() {
      const lk = !!sget('ren.personal.lock'), sv = sget('ren.personal.saved'), d = sv && /^\d{4}-\d\d-\d\d/.test(sv.replace(/"/g, '')) ? sv.replace(/"/g, '').slice(0, 10) : '';
      return { text: `The passcode lock is ${lk ? 'on' : 'off'} on this phone. ${d ? `Your last backup was ${dn(d)}.` : 'No backup saved from this phone yet.'} The page turns the lock on and moves your data to the PC.`, facts: { lock_on: lk, last_backup: d || null }, from: 'Your Personal page (this phone)', ms: null, private: true };
    },
  };

  /* ---------------------------------------------------------------------------------------------- the exact facts (reach-facts.js) */
  const weeks = async () => { const j = await get('nq/week_review.json'), l = arr(obj(j).weeks).filter((x) => isObj(x) && obj(x.totals).n != null); return l.length ? { built: j.built, weeks: l } : null; };
  /* was an idea ever tested? every research list, only entries with every word of it */
  async function research(t) {
    const stem = (w) => w.replace(/(ing|ed|es|s)$/, '').replace(/(.)\1$/, '$1'), ts = terms(t).map(stem), [h, f, i] = await Promise.all([get('research/hub.json'), get('nq/hubs/research.json'), get('jarvis/search-index.json')]); if (!ts.length || (!h && !f && !i)) return null;
    const hits = [], add = (title, text, st, d) => { const T0 = new Set(terms(title).map(stem)), B = new Set(terms(title + ' ' + text).map(stem)); if (ts.every((x) => B.has(x)) && !HIDDEN.test(title + text)) hits.push({ s: ts.filter((x) => T0.has(x)).length + (st === 'rejected' || st === 'kept' ? 0.5 : 0), title: words1(title, 120), text: words1(text, 260), st, d }); };
    arr(obj(h).items).forEach((x) => add(String(x.title), String(x.summary || ''), x.status, x.date)); arr(obj(f).findings).forEach((x) => add(String(x.t || first(x.s)), String(x.s), x.v, x.d));
    const K = arr(obj(i).kinds); arr(obj(i).docs).forEach((x) => { const k = K[x[0]]; if (k === 'writeup' || k === 'run' || k === 'rejected') add(String(x[1]), String(x[2]), k === 'rejected' ? 'rejected' : 'tested', (/(20\d\d-\d\d-\d\d)/.exec(x[1]) || [])[1]); });
    const seen = new Set(), top = hits.sort((a, b) => b.s - a.s || String(b.d || '').localeCompare(String(a.d || ''))).filter((x) => { const k = x.title.toLowerCase().replace(/[^a-z]/g, '').slice(0, 22); if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 2), src = from('The research lists', obj(f).asof || obj(h).built);
    if (!top.length) return { text: `I find no test of "${words1(t, 50)}" in the research list, so I cannot say it helped or hurt.`, ...src, page: 'galaxy', facts: { tested: false } };
    return { text: `Yes, on "${words1(t, 50)}": ${top.map((x) => `${x.title.replace(/[.…]+$/, '')} (${x.st === 'note' || x.st === 'lead' ? 'tested' : x.st}${x.d ? `, ${dn(x.d)}` : ''})${/^[a-z]/.test(x.text) && x.st === 'tested' ? '.' : `: ${first(x.text, 2)}`}`).join(' ')}`, ...src, page: 'galaxy', facts: { hits: top.map((x) => ({ title: x.title, status: x.st, day: x.d })) } };
  }
  const usd2 = (v, s) => (num(v) == null ? '-' : usdc(Math.round(v * 100) / 100, s));
  const other = async (who, q, page) => { const r = await (who === 'now' ? Now : Con).ask(q); return r && r.text && !r.nodata ? { text: r.text, from: r.from, ms: null, page, facts: {}, private: r.private || quotesPlan(r.text), links: r.links } : null; };
  const Facts = createFacts({ get, world, weeks, read: (id) => R[id](), con: other, now, dn, day, addDays, from, usd, usd2, n0, plural, first, arr, obj, num, needs, accountsIn, oddsOf, research, acctLine, acctSrc, coOf, fill, sget });
  async function fact(id, text) {
    let r = null; try { r = await Facts.run(id, N(text), text); } catch (_) { r = null; } if (!r || !r.text) return null;
    const p = BY.get(r.page), t = String(r.text).split('\n').map((l) => words1(l, 1500)).filter(Boolean).join('\n');
    return { ...rep('x_' + id, t, { from: words1(r.from, 200), private: !!r.private || p.private, links: r.private && arr(r.links).length ? r.links : [p.id === 'agencyhq' && AG_PAGE(id) ? link(...AG_PAGE(id)) : link(p.href, 'Open ' + p.name)], steps: [`Read ${p.name}`], ...(r.nodata ? { nodata: true } : {}) }), page: p.id, result: r.private || p.private ? '[shown to him]' : fit(clean({ page: p.name, says: t, numbers: r.facts, source: r.from })) };
  }
  /* two questions in one: each half by its own reader; both or neither */
  async function both(text) {
    const h = twoIn(text), one = async (q) => { const m = match(q); if (m && m !== 'r_two') { const a = await ask(q); if (a) return a; } const a = await Now.ask(q); if (a && a.text) return { ...a, private: a.private || quotesPlan(a.text) }; const c = await Con.ask(q); return c && c.text && !c.nodata ? { ...c, private: c.private || quotesPlan(c.text) } : null; };
    const [a, b] = [await one(h[0]), await one(h[1])]; if (!a || !b || a.text === b.text) return null;
    return { ...rep('r_two', `${a.text}\n${b.text}`, { from: [...new Set([a.from, b.from].filter(Boolean))].join(' | ').slice(0, 220), private: !!(a.private || b.private), links: arr(a.links).slice(0, 1).concat(arr(b.links).slice(0, 1)) }), result: a.private || b.private ? '[shown to him]' : fit({ says: `${a.text}\n${b.text}` }) };
  }

  /* ---------------------------------------------------------------------------------------------- the rows of a page's files that fit a question
     ("how many points does Nvidia move NQ" on the Earnings radar): every record of the files scored by the question's words */
  async function dig(p, q) {
    const ts = terms(q).filter((t) => !terms(p.name).includes(t)); if (!ts.length || p.private) return [];
    const out = [];
    for (const f of p.files) {
      const j = await get(f); if (!j) continue;
      let left = 6000;
      const walk = (v, path) => {
        if (left-- <= 0) return;
        if (Array.isArray(v)) { v.forEach((x) => { if (x && typeof x === 'object') walk(x, path); }); return; }
        const rec = {}; let str = path.join(' ');
        for (const k of Object.keys(v)) { const x = v[k]; if (x && typeof x === 'object') { walk(x, path.concat(k).slice(-3)); continue; } if (x == null || x === '' || /^(id|url|href|hash|ref|src|osm_url|map_url|phone|email|phone_e164)$/i.test(k)) continue; rec[k] = x; str += ` ${typeof x === 'string' ? x : ''} ${/_/.test(k) ? k.replace(/_/g, ' ') : k}`; }
        if (!Object.keys(rec).length || HIDDEN.test(str)) return;
        const bag = new Set(terms(str)), s = ts.reduce((n, t) => n + (bag.has(t) ? 1 : 0), 0);
        if (s) out.push({ s, rec: { in: path.join(' > ') || undefined, ...rec } });
      };
      walk(j, []);
    }
    const top = out.sort((a, b) => b.s - a.s); return top.filter((x) => x.s === (top[0] || {}).s).slice(0, 5).map((x) => fit(clean(x.rec, 160), 500));
  }

  /** what a page shows right now -> { page, text, facts, from, age, ms, private, nodata, links, visual? } */
  async function read(id, question) {
    const p = BY.get(id) || findPage(id); if (!p) return null;
    let r = null;
    try { r = await R[p.id](question); } catch (_) { r = null; }
    if (!r || !r.text) r = { ...gone(p.name, p.files[0] || 'its data'), text: `${p.name} shows ${p.does}. I cannot read its numbers right now: open it to see them.` };
    const priv = p.private || !!r.private || (p.area === 'planner' && !planOpen()) || (p.id === 'night' ? quotesPlan(r.text + JSON.stringify(r.facts || {})) : false), facts = clean(r.facts || {}), more = question && !priv && !r.nodata ? await dig(p, question) : [];
    return { page: p, text: say1(words1(String(r.text).split('\n').filter((l) => !HIDDEN.test(l)).map((l) => l.trim()).join(' \n ').replace(/ \n /g, '\u2028'), 1500).replace(/\u2028/g, '\n')), facts, more, from: words1(r.from, 200), ms: num(r.ms), age: num(r.ms) == null ? '' : ago(Math.max(0, (now() - r.ms) / 1000)), private: priv, nodata: !!r.nodata, links: [link(p.href, 'Open ' + p.name)], visual: r.visual && !r.nodata ? r.visual : null };
  }

  /* ---------------------------------------------------------------------------------------------- the six jobs: each -> a reply + `result` for the model */
  let Think = null;
  const rep = (intent, text, x) => { const t = safe(say1(text)); return { text: t, say: sayOf(t.replace(/\n+/g, ' ')), links: [], intent, from: '', private: false, steps: [], ...(x || {}) }; };

  function list(area) {
    const a = AREAS[area] ? area : null, ps = PAGES.filter((p) => !a || p.area === a), by = Object.keys(AREAS).map((k) => [k, PAGES.filter((p) => p.area === k)]);
    return { ...rep('r_list', a ? `${AREAS[a]} has ${plural(ps.length, 'page')}: ${ps.map((p) => p.name).join(', ')}.` : `Olympus has ${PAGES.length} pages in ${by.length} areas.\n${by.map(([k, l]) => `${AREAS[k]} (${l.length}): ${l.map((p) => p.name).join(', ')}`).join('\n')}`, { from: 'The page map', links: a ? ps.slice(0, 3).map((p) => link(p.href, p.name)) : [] }),
      result: { pages: a && ps.length > 30 ? ps.map((p) => p.name) : a ? ps.map((p) => ({ name: p.name, shows: p.does })) : Object.fromEntries(by.map(([k, l]) => [AREAS[k], l.map((p) => p.name)])), count: ps.length } };
  }
  const unknown = (name) => { const c = rankPages(name).slice(0, 3).map((x) => x.page); return { ...rep('r_unknown', `I have no page called "${words1(name, 60)}".${c.length ? ` Closest: ${c.map((p) => p.name).join(', ')}.` : ' Ask for the list of pages.'}`, { links: c.map((p) => link(p.href, p.name)), from: 'The page map' }), result: { error: 'no such page', closest: c.map((p) => p.name) } }; };
  function open(p, whole) {
    if (whole) p = { ...p, name: 'Planner', does: 'your day, your week, tasks and goals', href: p.href.split('#')[0] };
    return { ...rep('r_open', `${p.area === 'planner' && p.name !== 'Planner' ? 'Planner, ' : ''}${p.name}: ${p.does}. Tap to open it.`, { links: [link(p.href, 'Open ' + p.name)], openRequest: link(p.href, p.name), from: 'The page map', steps: [`Found ${p.name}`] }), result: { page: p.name, shows: p.does, button_shown: true, opened: false } };
  }
  const ASKED = new Set(terms('much many often big say read tell show move mean explain summary latest status update give know current level number usual open'));
  async function readJob(p, question) {
    const r = await read(p.id, question), m = r.more;
    if (question && !r.nodata) {   // one thing on the page ("how much does Nvidia move NQ on the earnings radar"): its own row first
      const own = new Set(terms(p.strong.join(' ') + ' ' + p.name)), ts = terms(question).filter((t) => !own.has(t) && !ASKED.has(t)), said = new Set(terms(r.text)), miss = ts.filter((t) => !said.has(t));
      const row = miss.length ? rowFor(r.facts, (x) => { const b = new Set(terms(x)); return miss.filter((t) => b.has(t)).length; }) : ''; if (row) r.text = `${words1(row, 240)}.\n${r.text}`;
    }
    return { ...rep('r_read', r.text, { from: r.from, private: r.private, links: r.links, steps: [`Read ${p.name}`], ...(r.visual && (!r.private || p.area === 'planner') ? { visual: r.visual } : {}), ...(r.nodata ? { nodata: true } : {}) }), page: p.id,
      result: r.private ? '[shown to him]' : fit({ page: p.name, area: AREAS[p.area], says: r.text, numbers: r.facts, ...(m.length ? { rows_that_match: m } : {}), source: r.from, ...(r.age ? { age: r.age } : {}), ...(r.nodata ? { not_loaded: true } : {}) }) };
  }
  function which(q) {
    const c = rankPages(q); if (!c.length) return null;
    const top = c[0].page, second = c.filter((x) => x.score >= c[0].score - 2).slice(1, 3).map((x) => x.page);
    return { ...rep('r_which', `${top.name} (${AREAS[top.area]}): ${top.does}.${second.length ? ` Also: ${second.map((p) => p.name).join(', ')}.` : ''}`, { links: [top, ...second].map((p) => link(p.href, 'Open ' + p.name)), from: 'The page map' }), result: { page: top.name, shows: top.does, also: second.map((p) => p.name) } };
  }

  async function compareAccounts(keys) {
    const W = await world(), rs = keys.map((k) => W.rows.find((r) => r.key === k)).filter(Boolean); if (rs.length < 2) return null;
    if (rs.length > 2 && Think) { const v = await Think.accounts('r_compare'); if (v) return v; }      // three or more: the verdict first, then the rows
    const x = rs.map((r) => acctRow(W, r)), ls = rs.map(acctLine), ev = rs.filter((r) => !r.funded && r.go != null).sort((a, b) => a.go - b.go), rm = rs.filter((r) => r.room != null).sort((a, b) => b.room - a.room);
    if (ev.length > 1) ls.push(`Closest to passing: ${ev[0].name}, ${usd(ev[1].go - ev[0].go)} less to go than ${ev[1].name}.`);
    if (rm.length > 1) ls.push(`Most room: ${rm[0].name}, ${usd(rm[0].room - rm[rm.length - 1].room)} more than ${rm[rm.length - 1].name}.`);
    const c = x.filter((a) => a.last_day_to_trade); if (c.length > 1 && c.length === x.length) ls.push(new Set(c.map((a) => a.last_day_to_trade)).size === 1 ? `Both clocks: a trade by ${dn(c[0].last_day_to_trade)}.`.replace('Both', c.length === 2 ? 'Both' : 'All') : `A trade by: ${c.map((a) => `${a.account} ${dn(a.last_day_to_trade)}`).join(', ')}.`);
    const s = acctSrc(W);
    return { ...rep('r_compare', ls.join('\n'), { from: s.from, links: [link('renaissance/mffu.html', 'Open MFFU center')], steps: ['Read MFFU center'], visual: roomBars(W, rs) }), result: fit(clean({ accounts: x, source: s.from })) };
  }
  async function compareBots() {
    const [j, F] = await Promise.all([get('trading/trades.json'), get('jarvis/strategy-facts.json')]), st = obj(obj(obj(j).money).by_strategy); if (!st.ATLAS || !st.LIT) return null;
    const real = (b) => arr(j.trades).filter((t) => t.src === 'live' && t.bot === b), row = (b) => { const l = real(b), w = l.filter((t) => t.usd > 0).length; return { strategy: b, real_usd: st[b].usd, trades: st[b].n, won: w, won_pct: l.length ? Math.round(100 * w / l.length) : null, last: l.length ? l.map((t) => t.day).sort().pop() : null }; }, a = row('ATLAS'), l = row('LIT'), ts = await get('renaissance/trading_state.json');
    const f = from('The trade file (real account fills)', [a.last, l.last].sort().pop());
    return { ...rep('r_compare', `ATLAS: ${usd(a.real_usd, true)} over ${plural(a.trades, 'real trade')}, ${a.won} won.\nLIT (Zlarior): ${usd(l.real_usd, true)} over ${plural(l.trades, 'real trade')}, ${l.won} won.\nATLAS is ahead by ${usd(a.real_usd - l.real_usd)}.${obj(obj(ts).lit).paused ? ' LIT itself is paused.' : ''} One signal can fill on several accounts, so trades are fills, and small samples prove little.`.replace('ATLAS is ahead by $-', 'LIT is ahead by $').replace(/ATLAS is ahead by -\$/, 'LIT is ahead by $'), { from: f.from, links: [link('journal/', 'Open Trade journal'), link('nq/brains.html', 'Open Bot brains')], steps: ['Read Trade journal'], visual: { kind: 'compare', title: 'Real trades', unit: '$', data: { items: [a, l].map((x) => ({ name: x.strategy, value: Math.round(x.real_usd), max: Math.round(Math.max(Math.abs(a.real_usd), Math.abs(l.real_usd))) })) }, from: f.from } }), result: fit(clean({ strategies: [a, l], lit_paused: !!obj(obj(ts).lit).paused, lit_checks: arr(obj(F).sections).length, source: f.from })) };
  }
  async function comparePages(ps) {
    const rs = await Promise.all(ps.slice(0, 3).map((p) => read(p.id))), priv = rs.some((r) => r.private), line = (r) => `${r.page.name}: ${first(r.text.replace(/\n/g, ' '), 2)}`;
    return { ...rep('r_compare', rs.map(line).join('\n'), { from: rs.map((r) => r.from).join(' | ').slice(0, 220), private: priv, links: ps.slice(0, 3).map((p) => link(p.href, 'Open ' + p.name)), steps: ps.slice(0, 3).map((p) => `Read ${p.name}`) }),
      result: fit({ pages: rs.map((r) => (r.private ? { page: r.page.name, says: '[shown to him]' } : { page: r.page.name, says: first(r.text, 3), numbers: fit(r.facts, 1000), source: r.from })) }) };
  }
  async function compare(q, a, b) {
    const t = b != null ? `compare ${a} and ${b}` : q, n = N(t), acc = accountsOfQ(t);
    if (botsOfQ(n)) { const r = await compareBots(); if (r) return r; }
    if (acc.length > 1) { const r = await compareAccounts(acc); if (r) return r; }
    const ps = b != null ? [findPage(a), findPage(b)].filter(Boolean) : pagesOfQ(t);
    if (ps.length > 1 && ps[0] !== ps[1]) return comparePages(ps);
    return { ...rep('r_compare', 'I need two accounts, the two bots or two pages to compare. For example: "compare my two Rapid accounts" or "compare the liquidity map and the gamma page".', { from: 'The page map' }), result: { error: 'name two accounts, two strategies or two pages' } };
  }

  /* ---- the search: every page's words and what it says now, the site's search index, every research write-up and idea */
  /* the record of a page's numbers that fits best, as words: "company: NVIDIA, next: 2027-02-24" */
  function rowFor(facts, score) {
    let best = [0.5, ''];
    const walk = (v) => { if (Array.isArray(v)) { v.forEach((x) => (typeof x === 'string' ? take(x) : walk(x))); return; } if (!isObj(v)) return; const e = Object.entries(v).filter(([, x]) => typeof x !== 'object'), hd = e.length > 1 && typeof e[0][1] === 'string' ? e.shift()[1] + ': ' : ''; take(hd + e.map(([k, x]) => `${k.replace(/_/g, ' ')} ${typeof x === 'number' ? n0(x, 2) : x}`).join(', ')); Object.values(v).forEach(walk); };
    const take = (t) => { const s = score(t); if (s > best[0]) best = [s, t]; };
    walk(facts || {}); return best[1];
  }
  const HOME_OF = { writeup: 'galaxy', run: 'galaxy', rejected: 'galaxy', event: 'calendar', rule: 'brains', kalshi: 'kalshi', term: 'brains', money: 'plan' };
  async function search(query, forModel) {
    const q = words1(query, 160), ts = terms(q); if (!ts.length) return { ...rep('r_search', 'What should I look for?', { from: 'The page map' }), result: { error: 'empty search' } };
    const hits = [], sc = (text, w) => { const bag = new Set(terms(text)); let s = 0; ts.forEach((t) => { if (bag.has(t)) s += w; else if (t.length > 4 && [...bag].some((b) => b.length > 4 && (b.startsWith(t) || t.startsWith(b)))) s += w * 0.6; }); return (s / ts.length) * Math.min(1, s / (w * ts.length) + 0.15); };
    const ps = PAGES.filter((p) => !p.heavy && !(forModel && p.private)), [rs, idx, SM, hub, res] = await Promise.all([Promise.all(ps.map((p) => read(p.id))), get('jarvis/search-index.json'), mod('./search.js'), get('research/hub.json'), get('nq/hubs/research.json')]);
    PAGES.forEach((p) => {
      const r = rs.find((x) => x.page === p); if (forModel && (p.private || (r && r.private))) return;
      const body = r ? r.text.replace(/\n/g, ' ') : '', all = body + ' ' + (r ? JSON.stringify(r.facts).replace(/[^A-Za-z0-9 .,%$-]+/g, ' ') : '');
      const s = sc(p.name + ' ' + p.strong.join(' ') + ' ' + p.weak.join(' '), 5) + sc(p.does, 2) + sc(all, 3); if (s < 0.6) return;
      const best = sentences(body).map((x) => [sc(x, 1), x]).sort((a, b) => b[0] - a[0])[0];
      const row = best && best[0] > 0 ? '' : rowFor(r && r.facts, (x) => sc(x, 1));
      hits.push({ s: s + 0.5, title: p.name, what: words1(best && best[0] > 0 ? best[1] : row || first(body) || p.does, 190), page: p, from: r ? r.from : 'The page map', private: p.private || (r && r.private) });
    });
    arr(obj(hub).items).forEach((x) => { const s = sc(x.title, 4) + sc(x.summary, 2); if (s >= 0.9) hits.push({ s, title: words1(x.title, 110), what: words1(x.summary, 190), kind: x.status === 'live' ? 'live' : `idea: ${x.status}`, page: BY.get('galaxy'), from: `The research list · built ${dn(hub.built)}` }); });
    arr(obj(res).findings).forEach((x) => { const s = sc(`${x.t || ''} ${x.s}`, 4); if (s >= 0.9) hits.push({ s, title: words1(x.t || first(x.s), 110), what: words1(x.s, 190), kind: `write-up, ${dn(x.d)}`, page: BY.get('galaxy'), from: from('Research galaxy', res.asof).from }); });
    if (SM && idx) { try { cached('se:', () => SM.createSearch(idx)); const se = await mem.get('se:').p; arr(se.search(q, { n: 14 })).forEach((h, i) => { const pg = BY.get(HOME_OF[h.kind]); if (!pg || /\[sample data\]/.test(h.text)) return; const s = sc(h.title, 4) + sc(h.text, 2); if (s >= 0.9) hits.push({ s: s - i * 0.01, title: words1(h.title, 110), what: words1(h.text, 190), kind: String(h.label || h.kind).toLowerCase(), page: pg, from: 'The site search index' }); }); } catch (_) { /* the pages alone */ } }
    const strong = hits.filter((h) => h.s >= 2), seen = new Set(), top = (strong.length ? strong : hits).filter((h) => !HIDDEN.test(h.title + h.what)).sort((a, b) => b.s - a.s).filter((h) => { const k = h.title.toLowerCase().replace(/[^a-z0-9]+/g, '').slice(0, 40); if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 6);
    if (!top.length) return { ...rep('r_search', `Nothing about "${q}" on the pages or in the research. Try one plain word.`, { from: 'All pages and the research' }), result: { query: q, hits: [] } };
    const links = []; top.forEach((h) => { if (links.length < 3 && !links.some((l) => l.href === SITE + h.page.href)) links.push(link(h.page.href, 'Open ' + h.page.name)); });
    return { ...rep('r_search', top.slice(0, 4).map((h) => `${h.title}${h.kind ? ` (${h.kind})` : ''}: ${h.what}`).join('\n'), { links, from: [...new Set(top.slice(0, 4).map((h) => h.from))].join(' | ').slice(0, 220), private: top.slice(0, 4).some((h) => h.private), steps: [`Searched ${rs.length} pages and the research`] }),
      result: fit({ query: q, hits: top.map((h) => ({ title: h.title, kind: h.kind || 'page', says: h.what, page: h.page.name, source: h.from })) }) };
  }

  /* ---- what is new: dated news first (the Board, research, the spiders, new pages), then the pages whose numbers were refreshed */
  function sinceOf(v) {
    const t = day(), n = N(v), m = /(\d{4}-\d\d-\d\d)/.exec(String(v || '')); if (m) return m[1];
    if (/ today /.test(n)) return t; if (/ (yesterday|last night|overnight) /.test(n)) return addDays(t, -1);
    if (/ (week|7 days) /.test(n)) return addDays(t, -7); if (/ month /.test(n)) return addDays(t, -30);
    const i = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'].findIndex((d) => n.indexOf(' ' + d + ' ') >= 0);
    return i >= 0 ? addDays(t, -((etParts(now()).wd - i + 7) % 7 || 7)) : addDays(t, -2);
  }
  async function whatsNew(since, topic) {
    const from0 = sinceOf(since || topic), t = day(), n = N(topic), tp = topic ? topicOf(topic) : {}, pg = tp.page ? { page: tp.page } : null, area = tp.area || null, res = / (research|tests?|tested|ideas?|strateg(y|ies)) /.test(n);
    const [{ ev }, br, rs, cr, rooms] = await Promise.all([boardEvents(20), get('nq/hubs/brain_summary.json'), get('nq/hubs/research.json'), get('nq/hubs/crawler.json'), getText('renaissance/rooms.js')]), items = [];
    const add = (d, what, id, src) => { const w = words1(what, 190), p = BY.get(id); if (w && !HIDDEN.test(w) && d >= from0 && d <= addDays(t, 1) && !items.some((x) => x.what === w)) items.push({ day: d, what: w, page: p, src }); };
    ev.forEach((e) => add(etParts(e.t * 1000).ymd, e.what, 'activity', 'The Board'));
    arr(obj(rs).week).concat(arr(obj(rs).findings).filter((x) => x.d >= from0)).forEach((x) => add(x.d, `${x.t ? x.t + ': ' : ''}${first(x.s)}`, 'galaxy', 'Research galaxy'));
    arr(obj(br).newest).forEach((x) => add(x.day, x.text, 'brainview', 'Brain view'));
    arr(obj(cr).memory).forEach((x) => add(x.first, x.t, 'scout', 'Scout')); arr(obj(cr).catches).forEach((x) => add(x.t, x.text, 'scout', 'Scout'));
    try { arr(JSON.parse(rooms.split('/*ROOMS*/')[1].split('/*END ROOMS*/')[0])).forEach((r) => r.items.forEach((i) => { if (i.added) { const p = PAGES.find((x) => x.name === i.t && x.area === r.id); if (p) add(i.added, `New page: ${i.t}, ${p.does}`, p.id, 'The page map'); } })); } catch (_) { /* no map: the rest */ }
    const keep = (p) => !!p && (res ? ['galaxy', 'foundry', 'autopsy', 'brainview'].includes(p.id) : pg ? p === pg.page : area ? p.area === area : true);
    const got = items.filter((x) => keep(x.page)).sort((a, b) => b.day.localeCompare(a.day));
    // one source must not fill the list: newest first, at most 3 a page unless one page was asked for
    const c = {}, top = got.filter((x) => { c[x.page.id] = (c[x.page.id] || 0) + 1; return pg || res || c[x.page.id] <= 3; }).slice(0, 8);
    const fresh = (await Promise.all(PAGES.filter((p) => !p.private && !p.heavy && p.files.length && keep(p)).map((p) => read(p.id)))).filter((r) => r.ms != null && !r.nodata && !r.private && etParts(r.ms).ymd >= from0).sort((a, b) => b.ms - a.ms);
    const name = pg ? pg.page.name : res ? 'the research pages' : area ? AREAS[area] : 'Olympus', head = `since ${dn(from0)}`;
    const text = top.length ? `New on ${name} ${head}:\n${top.slice(0, 5).map((x) => `${dn(x.day)}: ${x.what}`).join('\n')}${fresh.length ? `\n${plural(fresh.length, 'page')} got new numbers, the newest: ${fresh.slice(0, 3).map((r) => r.page.name).join(', ')}.` : ''}`
      : fresh.length ? `No news on ${name} ${head}, but ${plural(fresh.length, 'page')} got new numbers: ${fresh.slice(0, 5).map((r) => r.page.name).join(', ')}. ${fresh.length === 1 ? first(fresh[0].text.replace(/\n/g, ' '), 2) : ''}`.trim() : `Nothing new on ${name} ${head}.`;
    const lp = [...new Set(top.slice(0, 5).map((x) => x.page).concat(fresh.map((r) => r.page)))].slice(0, 3);
    return { ...rep('r_new', text, { links: lp.map((p) => link(p.href, 'Open ' + p.name)), from: [...new Set(top.slice(0, 5).map((x) => x.src))].join(', ') || (fresh[0] ? fresh[0].from : 'All pages'), steps: ['Checked every page for changes'] }), result: fit({ since: from0, on: name, news: top.map((x) => ({ day: x.day, what: x.what, page: x.page.name })), pages_with_new_numbers: fresh.slice(0, 12).map((r) => ({ page: r.page.name, age: r.age })) }) };
  }

  /* ---------------------------------------------------------------------------------------------- no key: a question -> the reply */
  async function ask(text) {
    const id = match(text), n = N(text); let r = null; if (!id) return null;
    try {
      if (id.startsWith('x_')) { r = await fact(id.slice(2), text); if (!r) { const h = pageIn(n); r = h && pageJob(text) === 'r_read' ? await readJob(h.page, text) : null; } }
      else if (id === 'r_two') r = await both(text);
      else if (id === 'r_none') r = unknown(bare((OPEN_RX.exec(n) || []).pop()));
      else if (id === 'r_list') r = list(areaIn(n) || (/ what is in the (\w+) (area|room|section) /.exec(n) || [])[1]);
      else if (id === 'r_open' && /^ (open|go to|show me|show) (my |the )?planner $/.test(n)) r = null;   // answers.js opens the Planner itself
      else if (id === 'r_which') r = which(text) || unknown(bare(n.replace(/^ (where|which|what) (is|are|can i (see|find))? ?/, ' ')));
      else if (id === 'r_compare') r = await compare(text);
      else if (id === 'r_new') r = await whatsNew('', text);
      else if (id === 'r_search') r = await search(n.replace(/^ (please |jarvis |hey |can you |could you )*(search|find|look up|look for|look through)( me)?( everywhere)?( in| on| across| through)?( the| all)?( olympus| site| dashboards| pages| research| everything)?( for| about)? /, ' ').replace(/ (in|on|across) (olympus|the site|the dashboards|the pages|any page) /, ' ').replace(/ (is there )?(anything|something|everything) (about|on|regarding) /, ' ').replace(/ where did (we|i|you) (see|mention|write|test|put) /, ' ').trim());
      else { const o1 = OPEN_RX.exec(n), h = pageIn(n) || (o1 ? pageIn(o1[o1.length - 1], true) : null); r = h ? (id === 'r_open' ? open(h.page, h.page.id === 'today' && !/ (today|daily|my day) /.test(n)) : await readJob(h.page, text)) : null; }
    } catch (_) { r = null; }
    if (!r) return null;
    const { result, page, ...reply } = r; return id.startsWith('x_') && !fits(text, { ...reply, src: 'reach' }) ? null : reply;      // the wrong kind of answer is no answer
  }

  /* ---------------------------------------------------------------------------------------------- the model's tools */
  function pick(text) {
    const id = match(text), first1 = /^x_|r_two/.test(id || '') ? 'read_dashboard' : { r_open: 'open_dashboard', r_which: 'list_dashboards', r_compare: 'compare', r_new: 'whats_new', r_list: 'list_dashboards', r_read: 'read_dashboard', r_search: 'search_olympus' }[id];
    if (first1) return [...new Set([first1, 'read_dashboard', 'search_olympus'])];
    const r = rankPages(text); return r.length ? ['read_dashboard', 'search_olympus'] : [];
  }
  async function run(name, args, env) {
    const a = obj(args), s = (v) => (typeof v === 'string' ? v.slice(0, 200) : ''); let r = null;
    try {
      if (name === 'list_dashboards') r = list(s(a.area).toLowerCase());
      else if (name === 'read_dashboard') { const p = findPage(s(a.name)); r = p ? await readJob(p, s(a.question)) : unknown(s(a.name)); }
      else if (name === 'search_olympus') r = await search(s(a.query), true);
      else if (name === 'compare') r = await compare('', s(a.a), s(a.b));
      else if (name === 'open_dashboard') { const p = findPage(s(a.name)); r = p ? open(p) : unknown(s(a.name)); }
      else if (name === 'whats_new') r = await whatsNew(s(a.since), s(a.topic));
    } catch (_) { r = null; }
    if (!r) return { result: { error: DEFS.some((d) => d.name === name) ? 'could not read it right now' : 'no such tool' } };
    return r;
  }
  /* know.js: the same facts found by meaning, for wordings no rule above knows */
  const Q = async (q) => {
    const m = match(q); if (m) { const a = await ask(q); if (a && a.text && !a.nodata) return { text: a.text, from: a.from, page: null, links: a.links, private: a.private }; }
    for (const M of [Now, Con]) { const a = await M.ask(q); if (a && a.text && !a.nodata && !a.private) return { text: a.text, from: a.from, links: a.links, private: quotesPlan(a.text) }; }
    if (typeof o.more === 'function') { const a = await o.more(q); if (a && a.text && !a.nodata && !a.private) return { text: a.text, from: a.from, links: a.links }; }
    return null;
  };
  /* is trading on? (the guard drops a payout date while it is not): read once a minute, before the check */
  let tradingOn = false; const prep = async () => { try { const W = await world(); tradingOn = !!W && !W.paused && !W.isOff; } catch (_) { tradingOn = false; } };
  /* these readers go to book.js too (chain.js: reachPack.C) */
  const BOOK_C = { get, getText, world, weeks, Q, usd, usd2, n0, dn, plural, first, needs, oddsOf, day, addDays, acctSrc, from, RAPID25, since: (ms) => ago((now() - ms) / 1000),
    reply: (id, r) => { const p = r.page && BY.get(r.page), h = AG_PAGE(id); return rep(id, r.text, { from: words1(r.from || '', 200), private: !!r.private, links: h ? [link(h[0], h[1])] : p ? [link(p.href, 'Open ' + p.name)] : arr(r.links).slice(0, 3), steps: p ? [`Read ${p.name}`] : [] }); } }, know = createKnow(BOOK_C); BOOK_C.know = know;
  /* think.js: the questions that need several pages and a choice ("what should I do next and why", "research why LIT is losing"), asked before the one-page rules */
  Think = createThinker({ get, world, read, usd, n0, plural, first, sentences, oddsOf, dn, day, from, rep, link, words1, terms, rankPages, findPage, planner, planOpen, accountsIn, acctSrc, Q, N, fit, clean, hidden: HIDDEN, now, onStep: o.onStep });
  const match1 = (text) => (GUARD.test(N(text)) ? null : Think.match(text)) || match(text);
  const ask1 = async (text) => { const t = GUARD.test(N(text)) ? null : Think.match(text); if (t) { const r = await Think.ask(text); if (r && r.text) { const { result, ...reply } = r; return reply; } } return match(text) ? ask(text) : null; };
  return { think: Think.pack(), C: BOOK_C, id: 'reach', defs: DEFS, pick, run, match: match1, ask: ask1, read, search: (q) => search(q), whatsNew, PAGES, know, canon, prep, fits: (q, r) => why(q, { ...r, tradingOn }) === true, why };
}
export default createReachPack;
