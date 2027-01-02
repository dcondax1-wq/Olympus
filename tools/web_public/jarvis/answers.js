/* JARVIS answers (night-jarvis 2026-12-13, owner: "Jarvis should ... be able to answer anything between our dashboards and agencies stuff").
 * ONE answer engine for the JARVIS tab (renaissance/more.html) and the full JARVIS (jarvis/index.html, asked before biz.js and the brain).
 * It reads the SAME published files the dashboards read, never a copy, and answers with the exact number and a one-tap "Open <page>" link:
 *   the live model of the Renaissance pages (renaissance/ren-live.js: home.json + the PC's live report via pc_feed.js, money/truth.json,
 *   business/decisions.json, nq/news_week.json) + its raw PC post (armed, levels, Kalshi K8, the PC's self-heal line), business/payday.json
 *   (estimated payout dates), the agency files (agency/leads.json, agency/leads/summary.json, agency/offers/offers.json, the summaries,
 *   agency/callscript.json, agency/callrules.json, agency/sites/index.json), this phone's planner tasks (localStorage ren.planner.tasks),
 *   the Planner's own summary of today for JARVIS (localStorage planner.today.v1, see plannerToday() below) and
 *   the MFFU rules (docs/ACCOUNT_RULES.md, the copy below; tests/test_jarvis_answers.py checks it against data.js MFFU_RULES).
 * Unsure = the top hits of Jarvis's search index (jarvis/search.js over search-index.json), never "I don't know".
 * No data here for a question it owns (no PC report, nothing on the Planner): an honest line flagged `nodata`, so the full JARVIS asks its own
 * data layer (data.js: the market clock, the Planner's day) before showing it.
 * No network but this site's own files, no keys, no paid service; text only (the pages render it with textContent). Never places a trade.
 *
 *   const A = createAnswers();          A.match('how much room does ATLAS have') -> 'acct'  (no data, instant; null = not ours)
 *   createAnswers({ plannerDay })       the full JARVIS hands in its own reader of the Planner's day (data.js plannerDay())
 *   await A.ask(q) -> { text, say, link: { href, label } | null, links: [{ href, label }], intent, src }
 * iPhone Safari 16: plain ES2020, no regex lookbehind. */

const ROOT = new URL('../', import.meta.url).href;
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const txt = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 200);

/* the pages an answer can open (paths from the site root; the static test checks every one exists) */
export const PAGES = {
  home: ['renaissance/home.html', 'Home'], trading: ['renaissance/trading.html', 'Trading'], bots: ['renaissance/bots.html', 'Bots HQ'],
  mffu: ['renaissance/mffu.html', 'MFFU center'], chart: ['nq/index.html#chartCard', 'NQ chart'], money: ['renaissance/money.html', 'Money'],
  ledger: ['ledger/', 'Ledger'], planner: ['renaissance/planner.html', 'Planner'], agency: ['renaissance/agency.html', 'Agency'],
  leads: ['agency/leads/', 'Leads'], caller: ['agency/call.html', 'Caller'], offers: ['agency/offers/', 'Offers'], demos: ['agency/demos/', 'Demo sites'],
  factory: ['agency/factory/', 'Site factory'], audits: ['agency/audit/', 'Audits'], expert: ['agency/expert/', 'Expert playbooks'],
  activity: ['renaissance/activity.html', 'Activity'], decide: ['business/plan.html#decide', 'Decide'], kalshi: ['kalshi/', 'Kalshi'],
  settings: ['settings/', 'Settings'], names: ['renaissance/more.html#settings', 'Names'], alerts: ['nq/alerts.html', 'Alerts'],
  orderflow: ['nq/orderflow.html', 'Order flow'], market: ['nq/market.html', 'Market Brain'], journal: ['journal/', 'Journal'],
  oracle: ['renaissance/hubs/brain.html', 'Research galaxy'], trades: ['journal/', 'Trade journal'], cities: ['renaissance/data.html', 'Data'], jarvis: ['renaissance/more.html', 'JARVIS'],
  payouts: ['nq/payouts.html', 'Payouts'], nq: ['nq/', 'NQ bots'], more: ['renaissance/more.html', 'JARVIS tab'], push: ['renaissance/more.html#alerts', 'Phone notifications'],
};
/* 12-18 (owner: "get rid of all this old stuff ... I don't want anything with it"): every page above is a CURRENT page (the new Olympus or a page
   its Home lists); the old JARVIS screen, the old trades page and the cities are retired. A search hit opens only such a page (hitLink). */
const CURRENT = /^(renaissance|nq|journal|ledger|planner|business|settings|kalshi|agency|widget|pc|research|deepfield|kalshilab|memelab|jarvis)$/;   // oracle/ retired 12-18 (Archived)
const J_ROOMS = /^\/*(coach\/|voice\.html|bizpack\/)/;   // 12-26: of jarvis/ only the rooms on the map; its old screen stays retired
const link = (id) => (PAGES[id] ? { href: ROOT + PAGES[id][0], label: PAGES[id][1], id } : null);

/* MFFU rules (docs/ACCOUNT_RULES.md, checked 2026-11-20; the owner's real prices; source of truth research/lit/mffu_rules.json) */
export const RULES = {
  inactivity: 7, split: 0.8, simPayouts: 5, flatBy: '16:10 ET (the bot is flat by 15:55)', fundedMax: 5, evalsMax: 10,
  b50: { price: 91.8, list: 153, target: 3000, mll: 2000, dll: 1000, minis: 4, micros: 40, buffer: 2100, payMin: 500, payMax: 2000 },
  b25: { price: 63, low: 43, list: 105, target: 1500, mll: 1000, dll: 600, minis: 2, micros: 20, buffer: 1100, payMin: 250, payMax: 1000, firstAt: 1350, maxAt: 2100 },
  r25: { price: 97.2, list: 162 }, r50: { price: 165, list: 275 }, consistency: 0.5, taxRate: 0.3,
};

/* ------------------------------------------------------------------------------------------------ words */
export function usd(x, sign) {
  const v = num(x); if (v == null) return '-';
  const a = Math.round(Math.abs(v) * 100) / 100, whole = Math.round(a) === a;
  const s = whole ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return (v < 0 && a > 0 ? '-' : sign && v > 0 && a > 0 ? '+' : '') + '$' + s;
}
const usd0 = (x, sign) => usd(num(x) == null ? null : Math.round(x), sign);
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const ymdParts = (s) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(s || '')); return m ? [+m[1], +m[2], +m[3]] : null; };
export function md(s) { const p = ymdParts(s); if (!p) return ''; const d = new Date(Date.UTC(p[0], p[1] - 1, p[2], 12)); return `${WD[d.getUTCDay()]} ${MON[p[1] - 1]} ${p[2]}`; }
/** New York calendar day 'YYYY-MM-DD' of a Date / epoch ms */
export function etDay(ms) {
  try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(ms)); } catch (e) { return new Date(ms).toISOString().slice(0, 10); }
}
const addDays = (ymd, n) => { const p = ymdParts(ymd); if (!p) return ''; const d = new Date(Date.UTC(p[0], p[1] - 1, p[2] + n, 12)); return d.toISOString().slice(0, 10); };
const wdOf = (ymd) => { const p = ymdParts(ymd); return p ? new Date(Date.UTC(p[0], p[1] - 1, p[2], 12)).getUTCDay() : -1; };
const hm12 = (hhmm) => { const m = /^(\d{1,2}):(\d{2})/.exec(String(hhmm || '')); if (!m) return ''; let h = +m[1]; const ap = h >= 12 ? 'PM' : 'AM'; h = h % 12 || 12; return `${h}:${m[2]} ${ap}`; };
const ago = (s) => (s == null ? 'unknown' : s < 90 ? 'just now' : s < 3600 ? `${Math.round(s / 60)} min ago` : s < 86400 ? `${Math.round(s / 3600)} h ago` : plural(Math.round(s / 86400), 'day') + ' ago');
const etHm = (t) => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(new Date(t * 1000)) + ' ET'; } catch (e) { return ''; } };
/** the plain-words copy for the voice: no $ signs or symbols read out wrong */
export function sayOf(t) {
  return String(t || '').replace(/\$(\d+(?:,\d{3})*)(\.\d\d)?/g, (m, a, c) => `${a}${c && c !== '.00' ? c : ''} dollars`).replace(/(^|\s)-(\d[\d,.]* dollars)/g, '$1minus $2')
    .replace(/\+(\d[\d,.]* dollars)/g, 'plus $1').replace(/%/g, ' percent').replace(/·/g, ',').replace(/\s+/g, ' ').trim();
}

/* ------------------------------------------------------------------------------------------------ the files */
const cache = new Map();
async function getJSON(path, ms) {
  const hit = cache.get(path), now = Date.now();
  if (hit && now - hit.at < 60000) return hit.p;
  const p = (async () => {
    try {
      const c = typeof AbortController === 'function' ? new AbortController() : null, tm = setTimeout(() => c && c.abort(), ms || 8000);
      const r = await fetch(ROOT + path + (path.includes('?') ? '&' : '?') + 't=' + Math.floor(now / 60000), { cache: 'no-store', signal: c ? c.signal : undefined });
      clearTimeout(tm); return r.ok ? await r.json() : null;
    } catch (e) { return null; }
  })();
  cache.set(path, { at: now, p });
  return p;
}
let renP = null;
const ren = () => { if (!renP) renP = (typeof window !== 'undefined' && window.REN && window.REN.model ? Promise.resolve(window.REN) : import('../renaissance/ren-live.js?v=d23').catch(() => null)); return renP; };
/** the dashboards' live model + the raw PC post: the copy the page already holds (<= 2 min old), else a fresh load */
async function live() {
  const R = await ren(); if (!R || !R.last) return null;
  const L = R.last;
  if (!L.m) await new Promise((res) => { const f = () => res(); try { addEventListener('ren:data', f, { once: true }); } catch (e) { /* node */ } setTimeout(f, 9000); });
  const nowS = Date.now() / 1000;
  let W = null;
  if (L.m && L.raw && nowS - L.m.now < 120) W = { m: L.m, raw: L.raw };
  else { try { const raw = await R.load(); const m = R.model(raw, Date.now() / 1000); L.raw = raw; L.m = m; W = { m, raw }; } catch (e) { W = L.m ? { m: L.m, raw: L.raw || {} } : null; } }
  return W ? withPc(R, W) : null;
}
/* home.json missing (offline, not built yet): the PC's own report still fills the accounts (pc_feed's overlay on an empty home, as Jarvis does) */
function withPc(R, W) {
  const raw = obj(W.raw);
  if (raw.home || !raw.lite) return W;
  try {
    const F = typeof window !== 'undefined' ? window.PC_FEED : null;
    if (!F || typeof F.overlayHome !== 'function') return W;
    const raw2 = { ...raw, home: F.overlayHome({}, raw.lite, Date.now() / 1000) };
    return { m: R.model(raw2, Date.now() / 1000), raw: raw2 };
  } catch (e) { return W; }
}
let truthP = null;
const truth = () => { if (!truthP) truthP = import('../olympus/truth.js?v=r24').catch(() => null); return truthP; };
/* every account: the dashboards' rows (Zlarior 50K, ATLAS funded, the PC's fleet) + the PC's other real accounts (truth.extraOf: Zlarior 25K #2) */
async function accountsAll(W) {
  const base = arr(W && W.m && W.m.accounts), T = await truth();
  let extra = [];
  const h = obj(W.raw.home), pcList = arr(obj(W.raw.lite).accounts);   // no list in home.json: the PC report's own "accounts" list
  const src = Array.isArray(h.pc_accounts) || Array.isArray(h.accounts) || !pcList.length ? h : { ...h, pc_accounts: pcList };
  try { extra = T && T.extraOf ? T.extraOf(src) : []; } catch (e) { extra = []; }
  return base.concat(extra.filter((x) => !base.some((a) => a.id === x.id)).map((x) => ({ id: x.id, name: x.name, kind: x.kind, balance: x.balance, profit: x.profit,
    toGo: x.kind === 'funded' ? null : x.toTarget, goalWord: 'to pass', room: x.room, today: x.today })));
}
function names() {
  const n = { bot: 'Zlarior', agency: 'Mercury' };
  try { const w = typeof window !== 'undefined' && window.OLYMPUS_NAMES; if (w) { n.bot = w.bot || n.bot; n.agency = w.agency || n.agency; } } catch (e) { /* none */ }
  try { const b = localStorage.getItem('olympus.bot'), a = localStorage.getItem('olympus.agency'); if (b) n.bot = txt(b, 24); if (a) n.agency = txt(a, 32); } catch (e) { /* private mode */ }
  return n;
}
function tasks() {
  try { return arr(JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]')).filter((t) => isObj(t) && t.text).map((t) => ({ text: txt(t.text, 120), done: !!t.done, due: /^\d{4}-\d{2}-\d{2}$/.test(String(t.due || '')) ? String(t.due) : '', prio: num(t.prio) || 0, status: String(t.status || '') })); } catch (e) { return []; }
}
const hasTaskList = () => { try { return localStorage.getItem('ren.planner.tasks') != null; } catch (e) { return false; } };
/* The Planner's own summary of today for JARVIS (the contract between the Planner, its writer, and JARVIS, its reader; shape kept as is):
 *   localStorage 'planner.today.v1' = { v, day: 'YYYY-MM-DD' (New York), events: [{ title, start: 'HH:MM' (New York), end, allDay }],
 *                                       tasks: [{ title, due, done }], projects: [{ name, open, late }], updated: epoch ms }
 * written by planner/planner.js save() (plannercore.js todaySummary) and jarvis/actions.js; read here only while it is today's (day = New York
 * today), like jarvis/data.js plannerDay(). The full JARVIS passes that reader in (createAnswers({ plannerDay })): the same summary first, else the
 * Planner's older saves and its sync, so its brain and these answers tell the same day. Total: junk in the key = no day. */
const word = (v, n) => (typeof v === 'string' || typeof v === 'number' ? txt(v, n) : '');
const hhmm = (s) => { const m = /(\d{1,2}):(\d{2})/.exec(String(s || '')); return m ? `${m[1].padStart(2, '0')}:${m[2]}` : ''; };
function plannerToday(today) {
  try { const t = JSON.parse(localStorage.getItem('planner.today.v1') || 'null'); return isObj(t) && t.day === today ? { day: t.day, ev: t.events, tasks: t.tasks } : null; } catch (e) { return null; }
}
/** the Planner's day -> { ev: [{ title, start 'HH:MM', allDay }] (all-day first, then by time), tasks: [open task titles] } | null */
function plannerDayOf(o, today) {
  let d = null;
  try { d = o && typeof o.plannerDay === 'function' ? o.plannerDay() : plannerToday(today); } catch (e) { d = null; }
  if (!isObj(d) || (d.day && d.day !== today) || !(Array.isArray(d.ev) || Array.isArray(d.tasks))) return null;
  const ev = arr(d.ev).filter(isObj).map((e) => { const start = hhmm(word(e.start || e.time)); return { title: word(e.title || e.name, 80), start, allDay: !!e.allDay || !start }; })
    .filter((e) => e.title).sort((a, b) => (+b.allDay - +a.allDay) || a.start.localeCompare(b.start));
  const tk = arr(d.tasks).filter((x) => isObj(x) && !x.done).map((x) => word(x.title || x.name, 120)).filter(Boolean);
  return { ev, tasks: tk };
}

/* ------------------------------------------------------------------------------------------------ the intents */
const KEEP_S = /^(what|who|how|that|it|let|there|here|where|when|he|she)$/;
const N = (q) => ' ' + String(q || '').toLowerCase().replace(/([a-z0-9]+)[’']s\b/g, (m, w) => (KEEP_S.test(w) ? w + 's' : w)).replace(/[’']/g, '').replace(/[^a-z0-9$%&#.+-]+/g, ' ').replace(/\s+/g, ' ').trim() + ' ';
const R = (s) => new RegExp(s);
const ACC_LIT = R('\\b(zlarior|lit|50 ?k|fifty)\\b'), ACC_ATL = R('\\b(atlas|funded)\\b');
const NAV_VERB = R('^ (open|show( me)?|take me( to)?|go( to)?|bring up|launch|where( is| are|s| can i (see|find))?|find( the)?|i want to see|pull up) ');
// page words -> page id (the order matters: the first that fits)
const NAV = [
  ['home', R('\\b(home|home ?page)\\b')], ['jarvis', R('\\b(full jarvis|jarvis)\\b')], ['mffu', R('\\b(mffu( center)?|accounts? (page|center)|accounts)\\b')],
  ['payouts', R('\\bpayouts?\\b')], ['chart', R('\\b(chart|candles)\\b')], ['orderflow', R('\\b(order ?flow|tape|order book)\\b')],
  ['market', R('\\b(market brain|market page|markets)\\b')], ['bots', R('\\b(bots? ?hq|bot hq|bots)\\b')], ['trades', R('\\b(every trade|all (my )?trades|trade list|trades)\\b')],
  ['trading', R('\\btrading\\b')], ['journal', R('\\bjournal\\b')], ['oracle', R('\\b(research( lab)?|oracle|backtests?|lab)\\b')],
  ['ledger', R('\\b(ledger|receipts?)\\b')], ['money', R('\\b(money|finance|taxes)\\b')], ['planner', R('\\b(planner|calendar|agenda|schedule|tasks?|to ?do)\\b')],
  ['caller', R('\\b(caller|call (page|screen|copilot)|dialer)\\b')], ['leads', R('\\bleads?\\b')], ['offers', R('\\b(offers?|prices?|pricing|packages?)\\b')],
  ['demos', R('\\bdemos?( sites?)?\\b')], ['factory', R('\\b(site factory|factory)\\b')], ['audits', R('\\baudits?\\b')], ['expert', R('\\b(expert|playbooks?)\\b')],
  ['agency', R('\\b(agency|mercury|websites?)\\b')], ['kalshi', R('\\bkalshi\\b')], ['alerts', R('\\b(alerts?|notifications?)\\b')],
  ['settings', R('\\b(settings?|preferences|options|theme|look)\\b')], ['activity', R('\\b(activity|history)\\b')], ['decide', R('\\b(decide|decisions?)\\b')],
  ['cities', R('\\bcit(y|ies)\\b')], ['nq', R('\\b(nq|bot) (page|app)\\b')],
];
const DESC = {
  home: 'every account, the bots and what needs you', jarvis: 'ask anything, by voice or text', mffu: 'every account, its payout and its 7-day clock',
  payouts: 'the payout tracker', chart: 'the live NQ chart with every bot trade on it', orderflow: 'the order book and the tape', market: 'rates, liquidity, fear',
  bots: 'both bots, armed or not, what each waits for', trades: 'every real trade', trading: 'the two bots in two words', journal: 'every trade with its chart',
  oracle: 'backtests and strategy tests', ledger: 'real payouts, costs and receipts', money: 'the four money buckets and taxes', planner: 'your day and week plan, tasks and deadlines',
  caller: 'the call copilot with the script', leads: 'every lead by town, the hot ones first', offers: 'your price list', demos: 'the 3D demo sites to show a prospect',
  factory: 'every site the factory built', audits: 'website checks', expert: 'the playbooks', agency: 'leads, pipeline, offers and next steps', kalshi: 'the Kalshi bot',
  alerts: 'trade alerts by Telegram and the app', settings: 'light or dark, alerts, the PC link', activity: 'everything that happened', decide: 'the open decisions',
  cities: 'the market data (the 3D cities are retired)', nq: 'the NQ bots', names: 'your name, the bot name and the agency name', more: 'the JARVIS tab',
};

/* each intent: [id, test(q) -> bool]; the first that fits answers (match() is instant, no data) */
const has = (q, s) => R(s).test(q);
const AGENCY_W = '\\b(agency|mercury|leads?|clients?|prospects?|callers?|calling|cold call|voicemail|script|objections?|pipeline|mrr|playbooks?|audits?|deposit|care plan|starter( site)?|3d (site|signature)|signature|call engine|demo sites?|demos|site factory|sites? (built|has the factory)|offers?|packages?|prices|pricing|price list|my price|websites?)\\b';
/* the plain question about the machine itself: is it on, why is it off, when is it back, is NinjaTrader open (12-28: the pause, a to-do or the Planner answered these).
   "Do I need to turn it on this weekend" and "how long do I leave it on" are the deadline's (now.js 'due'), so they never match here */
const PC_NAME = '(?:the |my )?(?:pc|computer|desktop|ninja ?trader)';
const pcAsk = (q) => !has(q, '\\b(do i|should i|can i|how long|leave|need to|have to|keep it|weekend|bots? off)\\b')
  && (has(q, `^ (?:hey |so |and |jarvis )*(?:is|was|did|has) ${PC_NAME} (?:still |even |back |currently |going |go |gone |turned |shut |come |came |went )*(?:on|off|online|offline|up|down|back|open|closed|running|working|alive|awake|asleep|silent|dead|connected)\\b`)
    || has(q, `\\b(?:why|when|what time) (?:is|was|did|will|does|has|s) ${PC_NAME} (?:be |go |going |come |coming |get |turn |went |back )*(?:on|off|online|offline|up|down|back|open|closed|running|silent|not (?:on|reporting|answering|running))\\b`)
    || has(q, `^ (?:whats|what is|what) (?:wrong |up |going on |happened )(?:with|to) ${PC_NAME} $`));
const INTENTS = [
  ['pcstate', pcAsk],
  ['nav_add', (q) => has(q, '^ (add|new|create) (a )?(task|to ?do|event|reminder) ')],
  ['names', (q) => has(q, '\\b(change|rename|set|edit) (the |my )?(bot|agency|my) ?name\\b|\\bbot( is)? called\\b|\\bname of the bot\\b|\\bwhats the bot( name| called)\\b')],
  ['settings', (q) => has(q, '^ (change|switch|set) (the )?(theme|look|colou?rs?)') || has(q, '\\b(turn on|enable|allow) (notifications|alerts)\\b')],
  ['nav', (q) => NAV_VERB.test(q) && !has(q, '\\b(high|low|level|price|balance|room|floor|news|when)\\b') && !!navOf(q)],
  ['kalshi', (q) => has(q, '\\b(kalshi|k8)\\b')],
  ['agency', (q) => has(q, AGENCY_W) && !has(q, '\\b(nq|zlarior|atlas|bots?|trade|trades|payout split|evals?|mffu|builder|rapid)\\b') || has(q, '\\b(who should i (call|write to|e-?mail)|what do i say|too expensive|calls? a day)\\b')],
  ['tax', (q) => has(q, '\\b(tax|taxes|irs|set aside|estimated tax)\\b') && !has(q, '^ (what (is|are)|whats|how do|how does|why|explain|who) (?!my\\b|i\\b|we\\b).*') || has(q, '\\b(tax|taxes)\\b') && has(q, '\\b(my|payouts?|i owe|mffu)\\b')],
  ['money', (q) => (has(q, '\\b(spent|spend|expenses?|costs?|net|paid out|been paid|ledger|sim profit|drafts?|approve|money summary|make a month|per month|monthly income)\\b') || has(q, '\\bhow much money\\b'))
    && !has(q, '\\b(today|this week|yesterday|eval cost|50 ?k cost|did the 50k|is a|25 ?k eval|rapid)\\b') && !ACC_LIT.test(q) && !ACC_ATL.test(q)],
  ['rules', (q) => has(q, '\\b(rules?|split|buffer|consistency|contracts?|minis?|micros?|hedg\\w*|copy trad\\w*|inactiv\\w*|7 ?day|seven day|be flat|max loss|kind of drawdown|drawdown type|trailing|how many (sim |funded )?payouts|payouts do i get|after 5 payouts|keep from|minimum payout|max payout|maximum payout|first payout|eval cost|evals? prices?|prices? of (an? |the )?evals?|cost|how much is a|how much did the|funded accounts|trade the news|trade news|profit target on (a|the))\\b')
    && !has(q, '\\b(when do i need|by when|deadline|when will|when is|first payout date|how far|how close|which accounts?|close to|need to trade|to keep my|payouts? do i have left|payouts left)\\b') || has(q, '^ (how much is a|what does a) .*(eval|25 ?k|50 ?k|rapid)')],
  ['plan', (q) => (has(q, '\\b(inactiv\\w*|7 ?day|need to trade|keep (my )?accounts?|trade \\w+ by)\\b') && has(q, '\\b(which|when|need|close|by|keep)\\b')) || has(q, '\\b(today|tomorrow|this week|next week|monday|tuesday|wednesday|thursday|friday|saturday|sunday|tasks?|to ?dos?|due|deadlines?|priority|priorities|planner|agenda|on today|fomc|cpi|nfp|payout dates?|when will|when is .*(payout|pass)|next payout|get paid|7 day rule)\\b')
    && has(q, '\\b(whats on|what is on|on (today|tomorrow|this week|my)|tasks?|to ?dos?|due|deadlines?|priority|priorities|planner|agenda|fomc|cpi|nfp|payout dates?|when will|when is|next payout|get paid|need to trade by|trade by)\\b')],
  ['pc', (q) => has(q, '\\b(pc|computer|ninjatrader|disk|restart|reboot|bots_back)\\b')],
  ['nq', (q) => has(q, '\\b(nq|levels?|premarket|pre market|market open|news|high impact|next session|session|price|highs?|lows?)\\b') && !has(q, '\\b(payout|room|balance)\\b')],
  ['bots', (q) => has(q, '\\b(bots?|armed|in a trade|trades?|traded|waiting for|doing|entry window|window|stop taking|status|running|trading live|live or paper|on paper)\\b') && !has(q, '\\b(balance|room|pass|floor|target|loss limit|week|yesterday|make|made|p&l|pnl)\\b') && !has(q, '\\bhow am i doing\\b')],
  ['acct', (q) => ACC_LIT.test(q) || ACC_ATL.test(q) || has(q, '\\b(accounts?|balance|room|drawdown|floor|pass|passing|profit target|loss limit|daily loss|max loss|how close|p&l|pnl|profit|payouts?)\\b')
    || (has(q, '\\b(make|made|earn|earned|up|down|do|did)\\b') && has(q, '\\b(today|this week|yesterday)\\b') && !has(q, '\\b(should i|to do|what do i|do i need)\\b'))],
  ['home', (q) => has(q, '\\b(needs? me|urgent|should i (do|decide)|decisions?|brief|summary|how am i doing|whats going on|what is going on|happened today|update me|status report|overview)\\b')],
];
function navOf(q) { for (const [id, rx] of NAV) if (rx.test(q)) return id; return null; }
/* never ours: the personal assistant (reminders, notes, facts, weather, words), Jarvis's own controls and look, small talk, a hand trade */
const GUARD = R('\\b(remind|reminder|remember|forget|note|notes|write down|jot|log today|weather|forecast|timer|alarm|define|definition|wikipedia|translate|joke|'
  + 'call me|my name is|your name|mute|unmute|voice mode|smart mode|ai key|hands ?free|stop talking|be quiet|shut up|hide my|show my balance|classic|obsidian|vault|'
  + 'thank you|thanks|good night|i traded|i placed|i took a trade|i did it|briefing mode|research mode|trading mode|business mode|life mode|auto mode|think for me|what would you do)\\b');
export function match(q) { const n = N(q); if (GUARD.test(n)) return null; for (const [id, t] of INTENTS) { try { if (t(n)) return id; } catch (e) { /* next */ } } return null; }

/* ------------------------------------------------------------------------------------------------ the answers */
function ageNote(m) {
  const a = m && m.pc ? m.pc.age : null;
  return a != null && a > 20 * 60 ? ` (PC report ${ago(a)}: may be old)` : '';
}
const done = (text, l, extra) => ({ text: text.trim(), link: l || null, links: [l].concat(arr(extra)).filter(Boolean) });
/* no data for it here (no PC report / file not loaded): an honest line, flagged so a page with its own data layer (full Jarvis) can ask that first */
const none = (text, l) => ({ ...done(text, l), nodata: true });

const A = {};
A.nav_add = () => done('Add it in the Planner: tap + on the Today view. It stays on this phone.', link('planner'));
A.names = () => { const n = names(); return done(`The bot is called ${n.bot} and the agency ${n.agency}. Change either name on the JARVIS tab under Settings (kept on this phone).`, link('names'), [link('settings')]); };
A.settings = (q) => {
  if (has(N(q), '\\b(notifications|alerts)\\b')) return done('Alerts: trade alerts by Telegram and the app, and phone notifications. Open Alerts for the bot notices; phone notifications are on the JARVIS tab under Settings.', link('alerts'), [link('push'), link('settings')]);
  return done('Light or dark, alerts and the PC link are in Settings.', link('settings'), [link('names')]);
};
A.nav = async (q) => {
  const id = navOf(N(q)) || 'home', l = link(id);
  return done(`Here is ${l.label}: ${DESC[id] || 'one tap away'}.`, l);
};

A.kalshi = async (q) => {
  const W = await live(), n = N(q), lite = obj(W && W.raw && W.raw.lite), kr = obj(lite.kalshi_live), k8 = obj(kr.k8);
  if (!Object.keys(k8).length) return none('The Kalshi bot has no card in the PC report right now (not connected or not running). Open Kalshi to check.', link('kalshi'));
  const mode = kr.st === 'paper' || k8.m === 'P' ? 'paper' : String(kr.st || 'on'), td = arr(k8.td), wr = arr(k8.wr), nx = num(k8.nx);
  const head = mode === 'paper' ? 'Kalshi K8 is on paper (practice bets, no real money).' : mode === 'live' ? 'Kalshi K8 is LIVE with real money.' : `Kalshi K8 is ${mode}.`;
  const today = td.length >= 3 ? `Today: ${plural(num(td[0]) || 0, 'bet')}, ${num(td[1]) || 0} won, ${usd(td[2], true)}.` : '';
  const sofar = wr.length >= 2 ? `So far ${plural(num(wr[0]) || 0, 'bet')}, ${Math.round(num(wr[1]) || 0)}% won.` : '';
  const bank = num(k8.b) != null ? `Bankroll ${usd(k8.b)}, ${usd(k8.s)} a bet${nx ? `, next window ${etHm(nx)}` : ''}.` : '';
  let text;
  if (has(n, '\\b(today|make|made|p&l|pnl)\\b') || has(n, '\\bhow many .*bets\\b')) text = `${today || 'No bets today.'} ${head}`;
  else if (has(n, '\\b(win rate|won|winning|wins)\\b')) text = `${sofar} ${head}`;
  else if (has(n, '\\b(bankroll|balance|bet size|does kalshi bet|stake|how much does)\\b')) text = `${bank} ${head}`;
  else text = [head, today, sofar, bank].filter(Boolean).join(' ');
  return done(text + ageNote(W && W.m), link('kalshi'));
};

/* the agency: the site's own agency files */
async function agency() {
  const [L, S, O, D, Au, Ex, Sc, Cs, Cr] = await Promise.all(['agency/leads.json', 'agency/leads/summary.json', 'agency/offers/offers.json', 'agency/demos/summary.json',
    'agency/audit/summary.json', 'agency/expert/summary.json', 'agency/leads/leads.json', 'agency/callscript.json', 'agency/callrules.json'].map((p) => getJSON(p)));
  return { L: obj(L), S: obj(S), O: obj(O), D: obj(D), Au: obj(Au), Ex: obj(Ex), Idx: obj(Sc), Cs: obj(Cs), Cr: obj(Cr) };
}
const fillScript = (s, agencyName) => txt(String(s || '').replace(/\{(\w+)\}/g, (m, k) => ({ contactAsk: 'is this the owner?', me: '(your name)', myBiz: agencyName, myCity: 'your town',
  plural: 'local businesses', biz: 'their business', issue: 'their site is missing or broken on a phone', hook: 'a fast site that turns visits into calls', ask: 'call you', goal: 'more calls',
  day: 'tomorrow', priceLine: 'The Starter site is $1,500 once, plus $79 a month for the care plan.' }[k] || '...')), 600);
A.agency = async (q) => {
  const n = N(q), G = await agency(), nm = names().agency;
  const pk = arr(G.O.packages).length ? arr(G.O.packages) : arr(G.L.packages).map((p) => ({ ...p, price: p.setup }));
  const pkg = (rx) => pk.find((p) => rx.test(String(p.id || '') + ' ' + String(p.name || ''))) || null;
  const towns = arr(G.Idx.towns).filter(isObj), count = num(G.Idx.count) != null ? G.Idx.count : num(G.S.n), hotS = /(\d+) hot\b/.exec(String(G.S.next || '')), hot = hotS ? +hotS[1] : towns.reduce((a, t) => a + (num(t.hot) || 0), 0) || null;
  const called = num(obj(G.S.pipe).called), sample = arr(G.L.leads), plan = obj(G.L.plan), goal = num(plan.goal) || num(G.L.goal);
  const row3 = arr(plan.rows).find((r) => num(r.months_to_goal) != null && r.months_to_goal <= 3) || null;
  const setupSum = sample.reduce((a, l) => a + (num(l.setup) || 0), 0), careSum = sample.reduce((a, l) => a + (num(l.monthly) || 0), 0);
  const leadsLine = count != null ? `${count.toLocaleString('en-US')} leads found in ${plural(towns.length, 'town')}${hot ? ` (${hot} hot)` : ''}, ${called ? `${called} asked` : 'nobody asked yet'}.` : '';
  const priceOf = (p) => `${p.name} ${usd(num(p.price) != null ? p.price : p.setup)} setup + ${usd(p.monthly)}/mo care plan`;
  const town = towns.find((t) => n.includes(' ' + String(t.town || '').toLowerCase() + ' '));
  if (town && has(n, '\\bleads?\\b')) return done(`${town.town}, ${town.state}: ${town.leads} leads (${town.hot} hot) out of ${town.businesses} businesses on the map.`, link('leads'));
  if (has(n, '\\b(price|prices|pricing|offers?|packages?|charge)\\b') && !has(n, '\\bdeposit\\b')) return done(`Your price list: ${pk.map(priceOf).join('; ')}. The care plan runs 12 months from launch day, then month to month with 30 days notice.`, link('offers'));
  if (has(n, '\\bstarter\\b') && !has(n, '\\b(long|days|take)\\b')) { const p = pkg(/starter/i); return done(p ? `${priceOf(p)}. ${txt(p.pitch, 160)}` : 'No Starter price published.', link('offers')); }
  if (has(n, '\\b(3d|signature)\\b')) { const p = pkg(/3d|signature/i); return done(p ? `${priceOf(p)}. ${txt(p.pitch, 160)}` : 'No 3D price published.', link('offers')); }
  if (has(n, '\\bcall engine\\b')) { const p = pkg(/call ?engine/i); return done(p ? `${priceOf(p)}. ${txt(p.pitch, 160)}` : 'No Call engine price published.', link('offers')); }
  if (has(n, '\\bcare plan\\b')) return done(`The care plan is monthly: ${pk.map((p) => `${p.name} ${usd(p.monthly)}/mo`).join(', ')}.`, link('offers'));
  if (has(n, '\\bdeposit\\b')) { const d = num(G.O.deposit); return done(d != null ? `Ask for a ${Math.round(d * 100)}% deposit up front, the rest at launch.` : 'No deposit rule published.', link('offers')); }
  if (has(n, '\\b(agency|business) (called|name)\\b|\\bname of (the|my) agency\\b|\\bagency name\\b')) return done(`The agency is called ${nm} for now. Change it on the JARVIS tab under Settings.`, link('agency'), [link('names')]);
  if (has(n, '\\b(goal|5 ?k|5,?000|clients a month|clients do i need|how long until|how long till|how long before)\\b')) return done(`The goal is ${usd(goal)} a month. ${row3 ? `${row3.new_per_month} new clients a month gets there in about ${row3.months_to_goal} months` : ''} (about 5 calls a day).`, link('agency'));
  if (has(n, '\\b(how long|days|take)\\b')) { const p = pkg(/starter/i); return done(p && num(p.days) ? `A Starter site takes about ${p.days} days (${p.hours} hours of work).` : 'No build time published.', link('offers')); }
  if (has(n, '\\b(who should i (call|e-?mail|write( to)?|contact)|call first|best lead|top lead)\\b')) {
    return done(`${hot ? `The ${hot} hot ones first` : 'The hot ones first'}: a shop without a website is the easiest yes. They are on top of the lead list; EDITH writes the email, you press send.`, link('leads'), [link('caller')]);
  }
  if (has(n, '\\b(hot)\\b')) return done(hot ? `${hot} hot leads, in ${towns.filter((t) => t.hot).map((t) => t.town).slice(0, 8).join(', ')}. ${leadsLine}` : leadsLine, link('leads'));
  if (has(n, '\\b(towns?|cities|where)\\b')) return done(`${leadsLine} Towns: ${towns.slice().sort((a, b) => b.leads - a.leads).slice(0, 8).map((t) => `${t.town} ${t.leads}`).join(', ')}.`, link('leads'));
  if (has(n, '\\b(called|contacted)\\b')) return done(called ? `${called} leads asked so far. ${leadsLine}` : `Nobody asked yet (0 of ${count != null ? count.toLocaleString('en-US') : 'the'} leads). ${hot ? `${hot} hot ones come first.` : ''}`, link('leads'), [link('caller')]);
  if (has(n, '\\b(clients?|mrr|recurring|making|collected|revenue|earning|earned)\\b')) return done(`No clients signed yet: $0 collected and $0 MRR (care plans). The goal is ${usd(goal)} a month.`, link('agency'));
  if (has(n, '\\bpipeline\\b') && has(n, '\\b(worth|value)\\b')) return done(`The sample list of ${sample.length} leads is worth ${usd(setupSum)} in setup fees + ${usd(careSum)}/mo in care plans: ${usd(setupSum + careSum * 12)} in the first year if all signed (a forecast, not money).`, link('agency'));
  if (has(n, '\\b(goal|5 ?k|5,?000|how long|clients a month|clients do i need)\\b')) return done(`The goal is ${usd(goal)} a month. ${row3 ? `${row3.new_per_month} new clients a month gets there in about ${row3.months_to_goal} months` : ''} (about 5 calls a day).`, link('agency'));
  if (has(n, '\\bcalls? a day\\b')) return done(`About 5 calls a day: that is ${row3 ? row3.new_per_month : 3} new clients a month, which reaches ${usd(goal)} a month in about ${row3 ? row3.months_to_goal : 3} months.`, link('agency'), [link('caller')]);
  if (has(n, '\\bdemos?\\b')) return done(`${num(G.D.n) != null ? G.D.n : 'No'} 3D demo sites ready to show. ${txt(G.D.next, 120)}`, link('demos'));
  if (has(n, '\\b(factory|sites? (built|has))\\b') || has(n, '\\bhow many sites\\b')) {
    const si = await getJSON('agency/sites/index.json', 12000), c = si && isObj(si.sites) ? Object.keys(si.sites).length : null;
    return done(c != null ? `The site factory has built ${c.toLocaleString('en-US')} preview sites, one per lead.` : 'The site factory list did not load.', link('factory'));
  }
  if (has(n, '\\baudits?\\b')) return done(`${num(G.Au.n) != null ? G.Au.n : 'No'} website audits so far. ${txt(G.Au.next, 120)}`, link('audits'));
  if (has(n, '\\bplaybooks?\\b')) return done(`${num(G.Ex.n) != null ? G.Ex.n : 'No'} ${txt(G.Ex.label, 60) || 'playbooks'}. ${txt(G.Ex.next, 80)}`, link('expert'));
  if (has(n, '\\bvoicemail\\b')) { const v = G.Cs.voicemail; const t = isObj(v) ? Object.values(v)[0] : Array.isArray(v) ? v[0] : v; return done(`Voicemail: "${fillScript(isObj(t) ? t.text || t.say || '' : t, nm)}"`, link('caller')); }
  if (has(n, '\\b(expensive|objections?|price objection)\\b')) { const o = arr(G.Cs.objections).find((x) => x && x.key === 'expensive') || arr(G.Cs.objections)[0]; return done(o ? `"${o.title}": ${arr(o.lines).map((l) => fillScript(l, nm)).join(' ')}` : 'No objection lines published.', link('caller')); }
  if (has(n, '\\b(rules|legal|allowed|do not call|dnc)\\b')) return done(arr(G.Cr.rules5).slice(0, 2).map((r) => txt(r, 220)).join(' ') || 'No calling rules published.', link('caller'));
  if (has(n, '\\b(say|script|opener|pitch)\\b')) return done(`Open with: "${fillScript(G.Cs.opener, nm)}"`, link('caller'));
  if (has(n, '\\b(called|name)\\b')) return done(`The agency is called ${nm} for now. Change it on the JARVIS tab under Settings.`, link('agency'), [link('names')]);
  if (has(n, '\\b(next|do next|to do|should i do)\\b')) return done(`Next for ${nm}: ${`write to the ${hot ? `${hot} ` : ''}hot leads`}. Also: pick the agency name and show the demo sites.`, link('agency'), [link('leads'), link('caller')]);
  if (has(n, '\\bprospects?\\b')) return done(`${leadsLine} The Agency tab's pipeline still uses the sample list of ${sample.length} prospects.`, link('agency'));
  if (has(n, '\\bleads?\\b')) return done(leadsLine || 'The lead list did not load.', link('leads'));
  if (has(n, '\\bcaller\\b')) return done('The Caller has the script, the objections and the follow-up steps for each lead.', link('caller'));
  return done(`${nm}: ${leadsLine} No clients yet ($0 collected, $0 MRR); goal ${usd(goal)} a month. ${pk.length ? `Prices from ${usd(Math.min(...pk.map((p) => num(p.price) != null ? p.price : p.setup)))}.` : ''}`, link('agency'), [link('leads')]);
};

/* money + taxes: money/truth.json through the dashboards' model (the four buckets, never added together) */
A.money = async (q) => {
  const W = await live(), n = N(q), M = W ? W.m.money : null, src = obj(W && W.m.src && W.m.src.money);
  if (!M || !M.has) return none('The money file (money/truth.json) did not load, so I have no real-money numbers right now.', link('money'));
  const proj = arr(src.projections).filter(isObj)[0];
  if (has(n, '\\b(drafts?|approve|waiting)\\b') || has(n, '\\bexpenses? to\\b')) return done(M.drafts.n ? `${plural(M.drafts.n, 'draft expense')} (${usd(M.drafts.total)}) wait for your OK on the Ledger.` : 'No expenses waiting for you.', link('ledger'));
  if (has(n, '\\b(sim profit|sim)\\b')) return done(`Eval and sim profit: ${usd(M.sim, true)}. It is not money until it is paid out.`, link('money'));
  if (has(n, '\\b(make a month|per month|a month|monthly income)\\b')) return done(proj ? `${txt(proj.label, 80)}: ${usd(proj.usd)} a month (an estimate, not a promise). Real money so far: ${usd(M.paid)} paid.` : `No monthly estimate published. Real money so far: ${usd(M.paid)} paid.`, link('money'));
  if (has(n, '\\b(spent|spend|expenses?|costs?)\\b')) return done(`Spent ${usd(M.spent)} (eval purchases and costs)${M.drafts.n ? `, plus ${plural(M.drafts.n, 'draft')} (${usd(M.drafts.total)}) to approve` : ''}.`, link('money'), [link('ledger')]);
  if (has(n, '\\bnet\\b')) return done(`Net real money: ${usd(M.net)} (paid ${usd(M.paid)} minus spent ${usd(M.spent)}).`, link('money'));
  if (has(n, '\\b(paid|made|money|earned|summary)\\b')) return done(`Real money: paid out ${usd(M.paid)}, spent ${usd(M.spent)}, net ${usd(M.net)}. Eval and sim profit ${usd(M.sim, true)} is not money until paid out.`, link('money'), [link('ledger')]);
  return done(`Real money: paid ${usd(M.paid)}, spent ${usd(M.spent)}, net ${usd(M.net)}.`, link('money'));
};
A.tax = async (q) => {
  const n = N(q);
  if (has(n, '\\b(when|due|dates?|deadline)\\b')) return done('US estimated taxes are due Jan 15, Apr 15, Jun 15 and Sep 15. Set 30% of every payout aside.', link('money'), [link('planner')]);
  const W = await live(), M = W ? W.m.money : null, paid = M && M.has ? M.paid : null;
  const pot = paid != null ? Math.round(paid * RULES.taxRate * 100) / 100 : null;
  return done(`Set 30% of every payout aside for taxes.${pot != null ? ` On ${usd(paid)} paid so far that is ${usd(pot)}.` : ''} Estimated taxes are due Jan 15, Apr 15, Jun 15 and Sep 15.`, link('money'));
};

/* MFFU rules */
/* ATLAS right now, for a rule answer about its payouts (with the report's age) */
async function atlasNow() {
  const W = await live(), a = W && W.m && W.m.atlas;
  return a ? ` ATLAS is at ${usd0(a.profit, true)} now, ${usd0(a.toGo)} short of the first.${ageNote(W.m)}` : '';
}
A.rules = async (q) => {
  const n = N(q), b50 = has(n, '\\b(50 ?k|fifty|zlarior)\\b'), rapid = has(n, '\\brapid\\b'), r = b50 ? RULES.b50 : RULES.b25, size = b50 ? '50K' : '25K', L = link('mffu');
  if (has(n, '\\b(7 ?day|seven day|inactiv\\w*)\\b')) return done(`MFFU's inactivity rule: ${RULES.inactivity} calendar days with no trade and an account can be closed (sim profits lost). The bots place a keep-alive micro trade before that.`, L);
  if (has(n, '\\bsplit\\b') && (!/\d/.test(n) || has(n, '\\b(payout|payouts|profit|mffu|my|funded)\\b'))) return done(`The split is 80% to you: a $1,000 payout lands as $800.`, L);
  if (has(n, '\\bkeep from\\b')) { const m = /\$?(\d[\d,]*)/.exec(q.replace(/,/g, '')); const a = m ? +m[1] : 1000; return done(`From a ${usd(a)} payout you keep ${usd(a * RULES.split)} (80% split); set 30% of that aside for taxes (${usd(a * RULES.split * RULES.taxRate)}).`, L); }
  if (has(n, '\\b(after 5 payouts|after five payouts)\\b')) return done('After 5 sim payouts MFFU moves you to a live account; your other sim accounts go dormant.', L);
  if (has(n, '\\bhow many (sim |funded )?payouts|payouts do i get\\b')) return done(`${RULES.simPayouts} sim payouts per funded account, then MFFU moves you to live.`, L);
  if (has(n, '\\bbuffer\\b')) return done(`The buffer on a ${size} funded account is ${usd(r.buffer)}: it must stay in the account. ${b50 ? '' : 'ATLAS: the first payout needs $1,350 profit ($250 above it).'}`, L);
  if (has(n, '\\bconsistency\\b')) return done('Consistency on funded payouts: your best day must be at most 50% of the cycle\'s profit (not a breach: trade more days). No consistency rule in the Builder eval.', L);
  if (has(n, '\\b(contracts?|minis?|micros?|size)\\b')) return done(`The ${size} allows at most ${r.minis} minis / ${r.micros} micros.`, L);
  if (has(n, '\\bnews\\b')) return done('Yes: news trading is allowed on the Builder plans (Zlarior, ATLAS). When they are on, the bots trade through big releases with their normal stop.', L);
  if (has(n, '\\b(flat|close|closed)\\b')) return done(`Everything is auto-closed at ${RULES.flatBy}.`, L);
  if (has(n, '\\bhedg\\w*\\b')) return done('No: hedging is banned. Never long and short the same market (NQ and MNQ count as one) at once, across all your accounts.', L);
  if (has(n, '\\bcopy trad\\w*\\b')) return done('Copy trading is allowed, between your own accounts only.', L);
  if (has(n, '\\bfunded accounts\\b')) return done(`Up to ${RULES.fundedMax} sim funded accounts in all (Builder 50K x1, Builder 25K x2, Rapid EOD x3 each) and ${RULES.evalsMax} evals at once.`, L);
  if (has(n, '\\b(max loss|drawdown)\\b') && !has(n, '\\bkind\\b|\\btype\\b')) return done(`The ${size} max loss is ${usd(r.mll)}, end-of-day trailing (it moves only at the close, up only).`, L);
  if (has(n, '\\b(kind|type|trailing)\\b')) return done('End-of-day (EOD) trailing drawdown: it moves only at the close and only up; open losses count during the day.', L);
  if (has(n, '\\bprofit target\\b') || has(n, '\\btarget\\b')) {
    const W = await live(), mine = W ? (await accountsAll(W)).filter((a) => a.goalWord === 'to pass' && R(size).test(String(a.name || '')) && a.toGo != null) : [];
    return done(`A ${size} eval passes at +${usd(r.target)} (${usd((b50 ? 50000 : 25000) + r.target)}).${mine.length ? ' ' + mine.map((a) => `${a.id === 'lit' ? names().bot + ' 50K' : a.name}: ${usd0(a.toGo)} to go`).join('; ') + '.' + ageNote(W.m) : ''}`, L);
  }
  if (has(n, '\\b(cost|costs|prices?|how much is a|how much did)\\b')) {
    if (rapid) return done(`Rapid EOD 25K ${usd(RULES.r25.price)} (list ${usd(RULES.r25.list)}), Rapid EOD 50K ${usd(RULES.r50.price)} (list ${usd(RULES.r50.list)}), with the CLUB code.`, L);
    if (b50) return done(`The Builder 50K eval cost ${usd(RULES.b50.price)} (CLUB 40% off ${usd(RULES.b50.list)}), one time, no activation fee.`, L);
    return done(`A Builder 25K eval is ${usd(RULES.b25.price)} (CLUB 40% off ${usd(RULES.b25.list)}; one was ${usd(RULES.b25.low)}).`, L);
  }
  if (has(n, '\\b(minimum|min|smallest)\\b')) return done(`Minimum payout: ${usd(r.payMin)} on a ${size}. ATLAS's first one: ${usd(RULES.b25.payMin)} once its profit is ${usd(RULES.b25.firstAt)}.`, L);
  if (has(n, '\\b(max|maximum|biggest)\\b')) return done(`Max payout request on a ${size}: ${usd(r.payMax)}${b50 ? '' : ` (the plan asks for it at ${usd(RULES.b25.maxAt)} profit)`}.`, L);
  if (has(n, '\\bfirst payout\\b')) {
    if (has(n, '\\bhow much\\b') && has(n, '\\b(get|receive|land)\\b')) return done(`ATLAS's first payout is MFFU's minimum, ${usd(RULES.b25.payMin)}: ${usd(RULES.b25.payMin * RULES.split)} lands after the 80% split. The max request after it, ${usd(RULES.b25.payMax)} at ${usd(RULES.b25.maxAt)}, lands as ${usd(RULES.b25.payMax * RULES.split)}.${await atlasNow()}`, L);
    return done(`ATLAS can ask for the first payout at ${usd(RULES.b25.firstAt)} profit ($250 above the $1,100 buffer), 48 h after its first funded trade: ask for ${usd(RULES.b25.payMin)} (MFFU's minimum). After that the plan waits for the max request, $1,000 at $2,100.`, L);
  }
  return done(`MFFU Builder rules: ${RULES.inactivity}-day inactivity, 80% split, ${RULES.simPayouts} sim payouts then live, ${size}: max loss ${usd(r.mll)} EOD trailing, ${r.minis} minis / ${r.micros} micros, daily loss ${usd(r.dll)} soft.`, L);
};

/* the planner: this phone's tasks + the Planner's day (planner.today.v1) + the bot's news calendar + the 7-day clocks + estimated payout dates */
A.plan = async (q, o) => {
  const n = N(q), W = await live(), m = W ? W.m : null, today = etDay(Date.now()), T = tasks().filter((t) => !t.done);
  const news = arr(obj(W && W.raw && W.raw.news).events).filter((e) => isObj(e) && e.date);
  const evOn = (d) => news.filter((e) => e.date === d).map((e) => `${txt(e.title, 60)} at ${hm12(e.time)} ET`);
  const tasksOn = (d) => T.filter((t) => t.due === d).map((t) => t.text);
  const L = link('planner');
  if (has(n, '\\b(fomc|cpi|nfp|jobs report|payrolls)\\b')) {
    const k = has(n, '\\bfomc\\b') ? 'fomc' : has(n, '\\bcpi\\b') ? 'cpi' : 'payroll|jobs';
    const e = news.filter((x) => R(k).test(String(x.title).toLowerCase()) && x.date >= today)[0];
    return done(e ? `${txt(e.title, 60)}: ${md(e.date)} at ${hm12(e.time)} ET.` : `No ${k.toUpperCase()} on the bot's calendar from today on.`, L);
  }
  if (has(n, '\\b(payouts?|paid|pass|payout dates?)\\b')) {
    const P = obj(obj(obj(await getJSON('business/payday.json')).rows).H2), acc = obj(P.accounts), a25 = obj(acc.A25), z50 = obj(acc.Z50);
    const atl = m && m.atlas;
    if (ACC_LIT.test(n) || has(n, '\\bpass\\b')) {
      const lit = m && m.lit;
      if (has(n, '\\bpass\\b')) return done(`Zlarior 50K needs ${lit ? usd0(lit.toGo) : 'its target'} more to pass. Estimated pass date: ${md(z50.funded_med) || 'unknown'} (the middle date of the test runs that pass; many never do, so not a promise).${ageNote(m)}`, link('mffu'), [L]);
      return done(`Zlarior's first payout: about ${md(z50.first_pay_med) || 'unknown'} (~${usd(z50.first_pay_usd)} to you), once it passes (est. ${md(z50.funded_med)}). Only counting the runs that get there, not a promise.`, link('mffu'), [L]);
    }
    const head = atl ? `ATLAS is at ${usd0(atl.profit, true)} (MFFU counts from $0): ${usd0(atl.toGo)} to its first payout ($250 at $1,350), then the max request, $1,000 at $2,100 (${usd0(Math.max(0, 2100 - (atl.profit || 0)))} to go).` : '';
    return done(`${head} Estimated first payout: ${md(a25.first_pay_med) || 'unknown'} for ATLAS${z50.first_pay_med ? `, ${md(z50.first_pay_med)} for Zlarior 50K` : ''}${z50.funded_med ? ` (it passes ~${md(z50.funded_med)})` : ''}. Only counting the runs that get there; many do not, so not a promise.${ageNote(m)}`, link('mffu'), [L]);
  }
  if (has(n, '\\b(7 ?day|need to trade|trade by|trade \\w+ by|keep alive|keep-alive|inactiv\\w*|keep (my )?accounts?)\\b') || (has(n, '\\bdeadlines?\\b') && m && m.k7)) {
    const k = m && m.k7;
    if (!k) {                                          // no 7-day clock in the report: the last trade day of each bot + 7 calendar days
      const tr = arr(obj(obj(obj(W && W.raw && W.raw.home).board)).trades).filter(isObj), bot = names().bot;
      const lastOf = (acc) => tr.filter((x) => x.acct === acc && x.day).map((x) => String(x.day)).sort().pop() || '';
      const rows = [['lit', `${bot} 50K`], ['atlas', 'ATLAS']].map(([k2, nm]) => { const d = lastOf(k2); return d ? `${nm} last traded ${md(d)}, so it needs a trade by ${md(addDays(d, 7))}` : ''; }).filter(Boolean);
      return done(`MFFU's 7-day rule: 7 calendar days with no trade and an account can be closed.${rows.length ? ' ' + rows.join('; ') + '.' : ' No 7-day clock in the PC report right now.'}${ageNote(m)}`, link('mffu'), [L]);
    }
    const extra = has(n, '\\bdeadlines?\\b') ? T.filter((t) => t.due && t.due >= today && t.due <= addDays(today, 7)).map((t) => `${t.text} (${md(t.due)})`) : [];
    return done(k ? `7-day rule: ${plural(k.due != null ? k.due : k.n, 'account')} ${(k.due != null ? k.due : k.n) === 1 ? 'needs' : 'need'} a trade by ${md(k.hard)}${k.due == null || k.due === k.n ? ` (${k.names.join(', ')})` : `; ${k.n - k.due} more after that`}. The keep-alive ${k.on ? 'is on and trades 1 micro' : 'is OFF: ask Claude for the next click'} on ${md(k.act)} if still quiet.${extra.length ? ' Also due: ' + extra.join('; ') + '.' : ''}` : 'No 7-day clock in the PC report right now.', link('mffu'), [L]);
  }
  const WDN = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
  const wdAsk = WDN.findIndex((w) => has(n, '\\b' + w + '\\b'));
  let day = null;
  if (has(n, '\\btomorrow\\b')) day = addDays(today, 1);
  else if (wdAsk >= 0) { const d0 = wdOf(today); day = addDays(today, (wdAsk - d0 + 7) % 7); }
  else if (has(n, '\\btoday\\b')) day = today;
  if (day && !has(n, '\\b(top|priority)\\b')) {
    // today: the Planner's own day too (its events with their times, its open tasks), as the Planner wrote it for JARVIS
    const P = day === today ? plannerDayOf(o, today) : null, pev = P ? P.ev.slice(0, 6).map((e) => `${e.allDay ? 'All day' : hm12(e.start)}: ${e.title}`) : [];
    const seen = {}, ev = evOn(day), tk = tasksOn(day).concat(day === today ? T.filter((t) => t.status === 'today' && t.due !== day).map((t) => t.text) : [], P ? P.tasks : [])
      .filter((x) => { const k = x.toLowerCase(); return seen[k] ? false : (seen[k] = true); });
    const k7 = m && m.k7 && (m.k7.hard === day || m.k7.act === day) ? [`7-day rule: ${m.k7.hard === day ? 'last day to trade ' + arr(m.k7.dueNames || m.k7.names).join(', ') : 'keep-alive trades if still quiet'}`] : [];
    const newsKnown = !!(W && W.raw && isObj(W.raw.news) && Array.isArray(W.raw.news.events));      // "no news" only from a loaded calendar
    const parts = [pev.length ? pev.join('; ') + '.' : '', tk.length ? `Tasks: ${tk.join('; ')}.` : 'No tasks due.', ev.length ? `News: ${ev.join('; ')}.` : newsKnown ? 'No high-impact news.' : '']
      .concat(k7.map((x) => x + '.')).filter(Boolean);
    const text = `${day === today ? 'Today' : md(day)}: ${parts.join(' ')}`;
    // nothing here knows today (no Planner day, no task list on this phone, no news calendar): flagged, so the full JARVIS asks its own data first
    return day !== today || P || hasTaskList() || newsKnown || k7.length ? done(text, L) : none(text, L);
  }
  if (has(n, '\\b(this week|next 7|week)\\b') && !has(n, '\\b(due|tasks?)\\b')) {
    const end = addDays(today, 7), ev = news.filter((e) => e.date >= today && e.date <= end).map((e) => `${txt(e.title, 50)} ${md(e.date)} ${hm12(e.time)}`);
    const tk = T.filter((t) => t.due && t.due >= today && t.due <= end).map((t) => `${t.text} (${md(t.due)})`);
    const k7 = m && m.k7 ? [`7-day deadline ${md(m.k7.hard)}`] : [];
    return done(`This week: ${ev.length ? 'news ' + ev.join('; ') + '.' : 'no high-impact news.'} ${tk.length ? 'Tasks: ' + tk.join('; ') + '.' : ''} ${k7.join('')}`.replace(/\s+/g, ' '), L);
  }
  if (has(n, '\\b(top|priority|priorities|most important|first)\\b')) {
    const top = T.slice().sort((a, b) => (a.prio || 9) - (b.prio || 9) || String(a.due || '9').localeCompare(String(b.due || '9')))[0];
    return done(top ? `Top priority: ${top.text}${top.due ? ` (due ${md(top.due)})` : ''}.` : 'No tasks in the Planner on this phone.', L);
  }
  if (has(n, '\\b(due|deadlines?)\\b')) {
    const end = addDays(today, 7), tk = T.filter((t) => t.due && t.due <= end).map((t) => `${t.text} (${md(t.due)})`);
    return done(tk.length ? `Due in the next 7 days: ${tk.join('; ')}.${m && m.k7 ? ` 7-day rule deadline: ${md(m.k7.hard)}.` : ''}` : 'Nothing due in the next 7 days.', L);
  }
  if (has(n, '\\b(tasks?|to ?dos?)\\b')) return done(T.length ? `${plural(T.length, 'open task')}: ${T.slice(0, 5).map((t) => t.text + (t.due ? ` (${md(t.due)})` : '')).join('; ')}.` : 'No open tasks in the Planner on this phone.', L);
  return done(`The Planner: ${plural(T.length, 'open task')}${m && m.events.length ? `; next: ${m.events[0].title} ${m.events[0].dayLc} ${m.events[0].at}` : ''}.`, L);
};

/* trading: the accounts (the same numbers the Trading and MFFU pages show) */
A.acct = async (q) => {
  const W = await live(), n = N(q);
  const accts = W ? await accountsAll(W) : [];
  if (!W || !accts.length) return none('No account numbers yet: the PC has not reported. Open Trading to check.', link('trading'));
  const m = W.m, lit = m.lit, atl = m.atlas, bot = names().bot, age = ageNote(m), L = link('mffu');
  const who = ACC_LIT.test(n) && !ACC_ATL.test(n) ? 'lit' : ACC_ATL.test(n) && !ACC_LIT.test(n) ? 'atlas' : '';
  const raw = obj(obj(obj(W.raw).lite).board), card = (k) => obj(raw[k]);
  const litName = `${bot} 50K`;
  /* the PC card's own room first (intraday it can sit above the max loss until the close trails the floor), else the model's */
  const roomOf = (a) => (a && (a.id === 'lit' || a.id === 'atlas') && num(card(a.id).room) != null ? card(a.id).room : a ? a.room : null);
  const line = (a) => a.id === 'atlas' ? `ATLAS funded ${usd0(a.profit, true)} (MFFU counts from $0), ${usd0(a.toGo)} to its first payout, ${usd0(roomOf(a))} room`
    : `${a.id === 'lit' ? litName : a.name} ${usd0(a.balance)}, ${usd0(a.toGo)} ${a.goalWord}${roomOf(a) != null ? `, ${usd0(roomOf(a))} room` : ''}`;
  const payLine = () => `${atl.toGo > 0 ? 'Not yet: ' : 'Yes: '}ATLAS is at ${usd0(atl.profit, true)} (MFFU counts from $0). First payout: $250 at $1,350, ${atl.toGo > 0 ? `${usd0(atl.toGo)} to go` : 'reached: ask for $250'}. After that the plan waits for the max request, $1,000 at $2,100 (${usd0(Math.max(0, 2100 - (atl.profit || 0)))} to go).${age}`;
  if (has(n, '\\bpayouts?\\b') && has(n, '\\b(left|how many|remaining)\\b')) return done(`MFFU gives ${RULES.simPayouts} sim payouts per funded account, then moves you to live.${atl ? ` ATLAS is at ${usd0(atl.profit, true)}, ${usd0(atl.toGo)} short of its first ($250 at $1,350).` : ''}${age}`, L);
  const z2 = has(n, '\\b25 ?k\\b') && !ACC_ATL.test(n) ? accts.find((x) => /25K/i.test(String(x.name)) && x.id !== 'atlas') : null;
  if (has(n, '\\b(payouts?|withdraw)\\b') && atl && who !== 'lit') return done(payLine(), L);
  if (z2) return done(`${z2.name} ${usd0(z2.balance)}, ${usd0(z2.toGo)} ${z2.goalWord}${z2.room != null ? `, ${usd0(z2.room)} room` : ''}.${age}`, L);
  if (has(n, '\\byesterday\\b')) { const y = m.yday; return done(y ? `Yesterday (${md(y.day)}): ${usd0(y.usd, true)} across ${plural(y.n || 0, 'account')}.${age}` : 'Yesterday\'s total is not in the PC report.', link('trading')); }
  if (has(n, '\\b(today|p&l|pnl)\\b') && !has(n, '\\bweek\\b')) {
    if (who) { const a = who === 'lit' ? lit : atl; const c = card(who); return done(`${who === 'lit' ? litName : 'ATLAS'} today: ${usd(num(c.today_pnl) != null ? c.today_pnl : a && a.today, true)}${num(c.trades_today) != null ? `, ${plural(c.trades_today, 'trade')}` : ''}.${age}`, L); }
    return done(`Today across your accounts: ${m.today.text}. ${[lit, atl].filter(Boolean).map((a) => `${a.id === 'lit' ? litName : 'ATLAS'} ${usd(a.today, true)}`).join(', ')}.${age}`, link('trading'));
  }
  if (has(n, '\\bweek\\b')) {
    const lw = num(card('lit').week_pnl), aw = num(card('atlas').week_pnl);
    if (who === 'atlas') return done(aw != null ? `ATLAS this week: ${usd(aw, true)}.${age}` : 'ATLAS\'s week is not in the PC report.', L);
    return done(`${litName} this week: ${usd(lw, true)}.${aw != null ? ` ATLAS: ${usd(aw, true)}.` : ''}${age}`, L);
  }
  if (has(n, '\\bhow many accounts\\b')) return done(`${plural(accts.length, 'account')} trading: ${accts.map((a) => (a.id === 'lit' ? litName : a.name)).join(', ')}.${age}`, L);
  if (has(n, '\\b(closest|nearest)\\b')) {
    const pass = has(n, '\\bpass(ing)?\\b'), pool = accts.filter((a) => a.toGo != null && (!pass || a.goalWord === 'to pass'));
    const best = pool.slice().sort((a, b) => a.toGo - b.toGo)[0];
    return done(best ? `${best.id === 'lit' ? litName : best.name} is closest: ${usd0(best.toGo)} ${best.goalWord}. ${accts.filter((a) => a !== best).map(line).join('. ')}.${age}` : 'No target numbers yet.', L);
  }
  const a = who === 'lit' ? lit : who === 'atlas' ? atl : null, c = who ? card(who) : {};
  const nm = who === 'lit' ? litName : 'ATLAS';
  if (a) {
    if (has(n, '\\b(room|drawdown left|cushion|lose before)\\b')) return done(`${nm} has ${usd0(roomOf(a))} of drawdown room left${num(c.floor) != null && who === 'lit' ? ` (floor ${usd0(c.floor)})` : ''}.${age}`, L);
    if (has(n, '\\bfloor\\b') || has(n, '\\bdrawdown\\b')) return done(who === 'lit' ? `${nm}'s floor is ${usd0(c.floor)} (balance ${usd0(a.balance)}, ${usd0(roomOf(a))} room, max loss ${usd(c.mll)} EOD trailing).${age}` : `ATLAS's floor is ${usd0(num(c.floor) != null ? c.floor - 25000 : null)} in MFFU terms, ${usd0(roomOf(a))} room.${age}`, L);
    if (has(n, '\\b(daily loss|loss limit|dll)\\b')) return done(`${nm}'s daily loss limit is ${usd(num(c.dll) != null ? c.dll : who === 'lit' ? RULES.b50.dll : RULES.b25.dll)} (soft: trading pauses for the day, never a fail).${age}`, L);
    if (has(n, '\\b(target|pass|passing)\\b')) return done(who === 'lit' ? `${nm} passes at ${usd0(c.target_balance || 53000)} (+$3,000): ${usd0(a.toGo)} to go from ${usd0(a.balance)}.${age}` : `ATLAS is already funded: ${usd0(a.toGo)} to its first payout ($250 at $1,350).${age}`, L);
    if (has(n, '\\b(payout|paid)\\b') && atl) return done(payLine(), L);
    if (has(n, '\\bdown\\b') || (has(n, '\\bprofit\\b') && who === 'lit')) return done(`${nm} is ${usd0(a.profit, true)} since the start (${usd0(a.balance)} on ${usd0(who === 'lit' ? 50000 : 0)}).${age}`, L);
    return done(`${line(a)}.${age}`, L);
  }
  if (has(n, '\\b(payout|paid|withdraw)\\b') && atl) return done(payLine(), L);
  if (has(n, '\\b50 ?k\\b') && lit) return done(`${line(lit)}.${age}`, L);
  if (has(n, '\\b(daily loss|loss limit|dll)\\b')) return done(`Daily loss limits (soft: trading pauses for the day, never a fail): ${litName} ${usd(num(card('lit').dll) != null ? card('lit').dll : RULES.b50.dll)}, ATLAS ${usd(num(card('atlas').dll) != null ? card('atlas').dll : RULES.b25.dll)}.${age}`, L);
  if (has(n, '\\b(room|lose today|how close|max loss)\\b')) return done(`${accts.filter((x) => roomOf(x) != null).map((x) => `${x.id === 'lit' ? litName : x.name}: ${usd0(roomOf(x))} room`).join('. ')}.${age}`, L);
  return done(`${accts.map(line).join('. ')}.${age}`, L);
};

/* the bots: on / armed / in a trade / what each waits for (the PC's own report) */
A.bots = async (q) => {
  const W = await live(), n = N(q);
  if (!W) return none('No word from the PC yet.', link('trading'));
  const m = W.m, lite = obj(W.raw.lite), bot = names().bot, age = ageNote(m), cards = m.cards, ar = obj(lite.ar);
  const who = ACC_LIT.test(n) && !ACC_ATL.test(n) ? 'lit' : ACC_ATL.test(n) && !ACC_LIT.test(n) ? 'atlas' : '';
  const nm = (k) => (k === 'lit' ? bot : 'ATLAS'), L = link('trading');
  // day-1222-f-truth: the owner's entry pause (pc_feed.js lite.ep): no strategy trade until its date, the 7-day keep-alive only
  const ep = isObj(lite.ep) && typeof lite.ep.until === 'number' && Date.now() / 1000 < lite.ep.until ? lite.ep : null;
  const hold = ep ? String(obj(obj(await getJSON('business/goals.json').catch(() => null)).hold).until || '') : '', epDay = hold && Date.parse(hold + 'T05:00:00Z') / 1000 > ep.until ? new Date(hold + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }).replace(',', '') : ep && ep.label;          // the PC's own pause ends sooner than the one in the plan: the later date is the true one
  const epLine = ep ? `Trading is paused until ${epDay} (your call): no new trades on any account${ep.ka === true ? '; the 7-day keep-alive (1 MNQ) stays on' : ''}. ` : '';
  const badge = (k) => String(obj(obj(obj(W.raw.home).board)[k]).badge || '').toUpperCase();
  const armLine = () => {
    const ks = Object.keys(ar).filter((k) => Array.isArray(ar[k]));
    const bd = ['lit', 'atlas'].filter((k) => badge(k)).map((k) => `${nm(k)} ${badge(k)}`);
    if (!ks.length) return bd.length ? `The bots' cards say: ${bd.join(', ')} (LIVE = the PC bot on the real eval / funded account). Armed: no word in the PC report.` : 'Armed: no word in the PC report.';
    const label = (k) => (k === 'lit' ? bot : k === 'atlas' ? 'ATLAS' : k === 'b25k_2' ? `${bot} 25K #2` : k);
    const on = ks.filter((k) => ar[k][0]), armed = on.filter((k) => ar[k][1]), off = on.filter((k) => !ar[k][1]);
    if (ep) return `${epLine}${armed.length} of ${on.length} accounts stay armed for the keep-alive only.`;
    return `${armed.length} of ${on.length} armed${armed.length ? ` (${armed.map(label).join(', ')})` : ''}${off.length ? `; ${off.map(label).join(', ')} ${off.length === 1 ? 'is' : 'are'} not armed` : ''}.`;
  };
  if (has(n, '\\b(armed|live|paper)\\b')) {
    if (who) { const c = cards[who]; return done(c.armed == null ? (badge(who) ? `${nm(who)}'s card says ${badge(who)} (${badge(who) === 'LIVE' ? 'the PC bot, real eval money' : 'practice'}); armed is not in the PC report.${age}` : `${nm(who)}: armed is not in the PC report.`) : c.armed ? `Yes: ${nm(who)} is on and armed (live).${age}` : `No: ${nm(who)} is ${c.on ? 'on but not armed' : 'off'}.${age}`, link('bots')); }
    return done(armLine() + age, link('bots'));
  }
  if (has(n, '\\b(in a trade|position|open trade)\\b')) {
    const open = ['lit', 'atlas'].filter((k) => cards[k].position);
    return done(open.length ? `${open.map((k) => `${nm(k)} is in a ${cards[k].position.side || ''} trade`.replace(/ {2}/g, ' ')).join('; ')}.${age}` : `No bot is in a trade: both are flat.${age}`, L);
  }
  if (has(n, '\\blast trade\\b')) {
    const t = who ? m.trades.filter((x) => (who === 'lit' ? x.bot === 'lit' : x.who === 'ATLAS'))[0] : m.trades[0];
    return done(t ? `Last trade: ${t.bot === 'lit' ? bot : t.who} ${t.side} on ${t.when}, ${t.open ? 'still open' : `${usd(t.usd, true)} (${t.how})`}.${age}` : 'No trades in the PC report yet.', link('trades'), [L]);
  }
  if (has(n, '\\b(window|stop taking|until|next session|session|trades next|trade next|next trade)\\b')) {
    const ks = who ? [who] : ['lit', 'atlas'];
    if (ep) return done(epLine.trim() + age, L);
    return done(ks.map((k) => `${nm(k)}: ${cards[k].window ? cards[k].window.text : 'no window in the report'}`).join('. ') + '.' + age, L);
  }
  if (has(n, '\\b(trades?|traded)\\b') && has(n, '\\b(today|how many)\\b') || has(n, '\\bany trades\\b')) {
    if (who) { const c = cards[who]; return done(`${nm(who)}: ${plural(c.tradesToday || 0, 'trade')} today${c.maxDay ? ` (max ${c.maxDay})` : ''}.${age}`, L); }
    const tot = ['lit', 'atlas'].map((k) => [k, cards[k].tradesToday || 0]);
    const t = m.trades[0], dayT = t && t.t && etDay(t.t * 1000) === etDay(Date.now()) ? ` Last: ${t.bot === 'lit' ? bot : t.who} ${t.side}, ${t.open ? 'still open' : usd(t.usd, true) + ' (' + t.how + ')'}.` : '';
    return done(`Today: ${tot.map(([k, c]) => `${nm(k)} ${plural(c, 'trade')}`).join(', ')}; ${m.today.text} across your accounts.${dayT}${age}`, L);
  }
  if (has(n, '\\b(waiting for|doing|setup|looking for)\\b')) {
    const ks = who ? [who] : ['lit', 'atlas'];
    return done(ks.map((k) => `${nm(k)}: ${cards[k].waiting || 'no word'}`).join(' ') + age, link('bots'));
  }
  const st = m.pc.state === 'down' && m.pc.planned ? 'PC off today (your choice): the bots are not trading, no alarm.' : m.pc.state === 'down' ? `${m.pc.label}: at the PC, ask Claude for the next click.` : m.pc.state === 'trade' ? 'A bot is in a trade right now.' : m.pc.state === 'flat' ? (m.pc.nt === false ? 'NinjaTrader is closed on the PC, so the bots cannot trade until it is open.' : 'The bots are running, live and flat.') : 'No word from the PC yet.';
  return done(`${st} ${m.ops && m.ops.has ? m.ops.text + '.' : ''} ${armLine()}${age}`.replace(/\s+/g, ' '), L);
};

/* NQ: the price, the levels the bot watches, the market clock, the news */
A.nq = async (q) => {
  const W = await live(), n = N(q), m = W ? W.m : null, lite = obj(W && W.raw && W.raw.lite);
  const bots = arr(obj(obj(lite.pc).glance).bots), lv = [];
  bots.forEach((b) => arr(b.lv).forEach((x) => { if (Array.isArray(x) && num(x[1]) != null) lv.push([txt(x[0], 40), x[1]]); }));
  const px = m && m.nq.price != null ? m.nq.price : num(lite.price);
  const fmt = (v) => v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const news = arr(obj(W && W.raw && W.raw.news).events).filter((e) => isObj(e) && e.date), today = etDay(Date.now());
  if (has(n, '\\b(news|high impact|fed|release)\\b') && !/\b(?:fed|feds|federal)\b.*\brates?\b/.test(n)) {
    if (has(n, '\\btoday\\b')) { const ev = news.filter((e) => e.date === today); return done(ev.length ? `News today: ${ev.map((e) => `${txt(e.title, 60)} at ${hm12(e.time)} ET`).join('; ')}. When the bots are on, they trade through it with their normal stop.` : 'No high-impact news today.', link('planner')); }
    const nowHm = new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit' }).format(new Date());
    const nx = news.filter((e) => e.date > today || (e.date === today && String(e.time) >= nowHm)).sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time))[0];
    return done(nx ? `Next high-impact news: ${txt(nx.title, 60)}, ${md(nx.date)} at ${hm12(nx.time)} ET.` : 'No high-impact news on the calendar.', link('planner'));
  }
  if (has(n, '\\b(market open|is the market|markets? (open|closed))\\b')) {
    const rep = obj(lite.reporter);
    // no PC report (or it does not say): flagged, so the full JARVIS answers from its own market clock (open / closed + when that changes)
    if (typeof rep.market_open !== 'boolean') return none('The PC report does not say if the market is open; NQ trades on CME Globex Sunday 6 PM to Friday 5 PM ET, with a daily break 5-6 PM.', link('chart'));
    return done(rep.market_open ? 'Yes: the NQ futures market is open (CME Globex).' : 'The NQ market is closed right now.', link('chart'));
  }
  if (has(n, '\\b(next session|session)\\b')) return A.bots(q);
  if (has(n, '\\b(levels?|premarket|pre market|high|low|highs|lows)\\b')) {
    const pick = has(n, '\\bpre ?market\\b') ? lv.filter((x) => /premarket|pre-market/i.test(x[0])) : has(n, '\\b(ny|new york|08 ?30)\\b') ? lv.filter((x) => /ny|08/i.test(x[0])) : lv;
    const list = (pick.length ? pick : lv).slice(0, 6);
    return list.length ? done(`${list.map((x) => `${x[0]} ${fmt(x[1])}`).join('; ')}.${px != null ? ` NQ is at ${fmt(px)}.` : ''}${ageNote(m)}`, link('chart'), [link('trading')]) : none('The PC report carries no levels right now.', link('chart'));
  }
  return px != null ? done(`NQ is at ${fmt(px)}${m && m.pc.heardT ? ` (PC report ${ago(m.now - m.pc.heardT)})` : ''}.`, link('chart')) : none('No NQ price yet: the PC has not reported.', link('chart'));
};

/* the machine itself, in plain words: what is known, what cannot be known while it is silent, and the one thing that brings it back */
A.pcstate = async (q) => {
  const W = await live(), n = N(q);
  if (!W) return none('No word from the PC yet, so I cannot tell if it is on.', link('bots'));
  const m = W.m, rep = obj(obj(W.raw.lite).reporter), age = m.pc.heardT ? m.now - m.pc.heardT : null, nt = has(n, '\\bninja ?trader\\b'), when = has(n, '\\b(when|what time)\\b');
  const quiet = age == null || age > 45 * 60 || m.pc.state === 'down' || m.pc.state === 'none', heard = age == null ? 'never' : ago(age);
  if (!quiet) return done(nt ? (rep.nt === false ? `No: NinjaTrader is closed on the PC (report ${heard}).` : rep.nt === true ? `Yes: NinjaTrader is open and connected (report ${heard}).` : `The PC is on, but its last report (${heard}) does not say if NinjaTrader is open.`)
    : `Yes, the PC is on: it reported ${heard}.${rep.nt === false ? ' NinjaTrader is closed.' : ''}`, link('bots'));
  const T = arr(obj(await getJSON('business/decisions.json')).todo).find((x) => isObj(x) && /^pc-on/.test(String(x.id)) && (!x.until || String(x.until) >= etDay(Date.now())));
  const by = T && T.by ? ` It is needed ${txt(T.by, 60)}, for the small trades that keep the accounts alive.` : '';
  const back = ` It comes back when you turn it on; then tell Claude "Back - run everything".`;
  if (m.pc.planned) return done(`The PC is off on purpose (last report ${heard}).${back}${by}`, link('bots'));
  if (nt) return done(`I cannot see NinjaTrader: the PC has been silent since its last report, ${heard}${rep.nt === true ? ', when NinjaTrader was open' : ''}.${back}`, link('bots'));
  return done(`${when ? 'Nobody but you can say when: the' : has(n, '\\b(why|wrong|happened)\\b') ? 'I cannot tell why from here (off, asleep or no internet): the' : 'I cannot tell for sure, but probably not: the'} PC has been silent, last report ${heard}.${back}${by}`, link('bots'));
};

/* the PC: running, NinjaTrader, the last report, disk, the fix */
A.pc = async (q) => {
  const W = await live(), n = N(q);
  if (!W) return none('No word from the PC yet.', link('bots'));
  const m = W.m, lite = obj(W.raw.lite), rep = obj(lite.reporter), sh = obj(lite.sh), heard = m.pc.heardT ? ago(m.now - m.pc.heardT) : 'never';
  if (has(n, '\\b(restart|reboot|bots_back|fix)\\b')) return done('At the PC: check it is on and NinjaTrader is logged in, then ask Claude for the next click. Telegram /restart only reaches a running server.', link('bots'));
  if (has(n, '\\b(disk|space|storage|gb)\\b')) return done(num(sh.free) != null ? `The PC has ${sh.free} GB free (bot folder ${sh.bot} GB). ${txt(sh.line, 160)}` : 'The PC report has no disk line.', link('bots'));
  if (has(n, '\\bninjatrader\\b')) return done(rep.nt === true ? (m.pc.age != null && m.pc.age > 20 * 60 ? `At the PC's last report (${heard}) NinjaTrader was connected; it may have changed since.` : `Yes: NinjaTrader is connected (PC report ${heard}).`) : rep.nt === false ? 'No: NinjaTrader is closed on the PC.' : `The PC report does not say (report ${heard}).`, link('bots'));
  if (has(n, '\\b(last report|report|checked in|heard)\\b')) return done(`The PC last reported ${heard}.${m.pc.state === 'down' ? ' ' + m.pc.label + '.' : ''}`, link('bots'));
  const ok = m.pc.state !== 'down' && m.pc.state !== 'none';
  return done(`${ok ? 'The PC is on and the bot is running' : m.pc.label}: reported ${heard}. ${m.ops && m.ops.has ? m.ops.text + '.' : ''} ${txt(sh.line, 140)}`.replace(/\s+/g, ' ').trim(), link('bots'));
};

/* Home: what needs you, the brief */
A.home = async (q) => {
  const W = await live(), n = N(q), R2 = await ren();
  if (!W) return none('Still waiting for the PC report and the money file.', link('home'));
  const m = W.m, P = R2 && R2.priorities ? R2.priorities(m) : [], T = tasks().filter((t) => !t.done && t.due && t.due <= etDay(Date.now()));
  if (has(n, '\\b(decid\\w*|decisions?)\\b')) return done(m.decisions.n ? `${plural(m.decisions.n, 'open decision')}. First: ${txt(m.decisions.top[0].q, 160)}` : 'No open decisions.', link('decide'), [link('home')]);
  if (has(n, '\\bactivity\\b')) return done('Activity: every trade, payout, decision and fix in one list.', link('activity'));
  if (has(n, '\\b(needs? me|urgent|should i do|to do today)\\b')) {
    const items = P.map((p) => p.text).concat(T.map((t) => t.text));
    return done(items.length ? `${items.slice(0, 5).map((x, i) => `${i + 1}. ${x}`).join(' ')}` : 'Nothing needs you right now.', link('home'), [link('planner')]);
  }
  const lit = m.lit, atl = m.atlas, bot = names().bot;
  return done(`${m.headline} ${lit ? `${bot} 50K ${usd0(lit.balance)}, ${usd0(lit.toGo)} to pass, ${usd0(lit.room)} room.` : ''} ${atl ? `ATLAS ${usd0(atl.profit, true)}, ${usd0(atl.toGo)} to its first payout.` : ''} Today ${m.today.text}. ${m.decisions.n ? plural(m.decisions.n, 'open decision') + '.' : ''}${ageNote(m)}`.replace(/\s+/g, ' ').trim(), link('home'));
};

/* not sure: the top hits of Jarvis's search index (every app, write-up, test run, rejected idea, rule, word) */
let searchP = null;
async function search(q) {
  if (!searchP) searchP = (async () => { const [S, idx] = await Promise.all([import('./search.js').catch(() => null), getJSON('jarvis/search-index.json', 15000)]); return S && idx ? S.createSearch(idx) : null; })();
  const se = await searchP; if (!se) return [];
  try { const S = await import('./search.js'); const pa = S.parseAsk ? S.parseAsk(q) : null; return se.search(pa ? pa.q : q, { n: 3, prefer: pa ? pa.prefer : undefined }) || []; } catch (e) { return []; }
}
const hitLink = (h) => { const id = String(h.open || ''); if (!/^[a-z0-9-]{1,40}$/.test(id) || !CURRENT.test(id) || (id === 'jarvis' && !J_ROOMS.test(String(h.route || '')))) return null; return { href: ROOT + id + '/' + (h.route ? String(h.route).replace(/^[/]+/, '') : ''), label: txt(h.title, 40) }; };
async function fallback(q) {
  const hits = await search(q);
  if (!hits.length) return done('I do not have that one yet. Try "accounts", "what\'s on today", "agency leads", "Kalshi" or "MFFU rules".', link('home'));
  const ls = hits.map(hitLink).filter(Boolean);
  const text = `Closest matches: ${hits.map((h) => `${txt(h.title, 60)} (${txt(h.label || h.kind, 20)})${h.text ? ': ' + txt(h.text, 90) : ''}`).join('; ')}.`;
  return { text, link: ls[0] || null, links: ls, intent: 'search' };
}

export function createAnswers(opts) {
  const o = opts || {};
  async function ask(q0) {
    const q = txt(q0, 300);
    const id = match(q);
    let r = null;
    if (id && A[id]) { try { r = await A[id](q, o); } catch (e) { r = null; } }
    if (!r || !r.text) { if (o.noFallback) return null; r = await fallback(q); }
    r.intent = r.intent || id || 'search';
    r.say = sayOf(r.text);
    r.speak = r.say;
    return r;
  }
  return { ask, match, PAGES, live, search };
}

if (typeof window !== 'undefined') window.JARVIS_ANSWERS = createAnswers();
if (typeof window !== 'undefined') { try { window.dispatchEvent(new Event('jarvis:answers')); } catch (e) { /* old browser */ } }
