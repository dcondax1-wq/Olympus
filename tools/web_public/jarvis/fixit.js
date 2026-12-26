/* JARVIS FIX-IT MODE (Phase 3, 2026-12-20; owner: "why aren't the Rapids trading?"). JARVIS runs the SAME checks as the bot light
 * (renaissance/botlight.js model() + accounts(), reused here, never copied), adds the PC report's 7-day clocks and the room to each floor,
 * and says the cause and the fix in plain words, with the $ at stake. One tap can send the request to Claude: a free ntfy inbox topic
 * (jarvis/fixit_feed.json, public: Claude treats every request as unverified); Claude's next check round (about every 3 hours) reads it with
 * tools/jarvis_inbox.py from `python tools/board.py read`.
 *   createFixit(opts?) -> F
 *   F.match(q) -> boolean            troubleshooting questions only (instant, no data); plain status / number questions stay with answers.js
 *   F.diagnose(q) -> Promise<reply>  { text, say, links: [{ href, label }], intent: 'fixit', from, findings: [{ code, level, who, text, fix }],
 *                                      request: { text, codes } | null }   level = 'bad' | 'warn' | 'info' | 'ok' (CODES below)
 *   F.send(text, codes) -> Promise<{ ok, error?, dup? }>   POST to the inbox topic; at most 5 a day on this phone ('jarvis.req.log'), the
 *                                      same text again within 1 hour = { ok: true, dup: true } and nothing posted
 *   F.sentToday() -> { n, left, max, last }   (last = epoch ms of the newest send, or null)
 *   opts (browser defaults; node tests hand them in): feed() -> the PC's newest lite post (PC_FEED.fetchLatest), model() -> { m, raw } (the
 *   ren-live model, read the way jarvis/answers.js reads it), botlight (window.BOTLIGHT; loaded once when the page has none), now() -> epoch
 *   s | ms | Date, storage (localStorage), fetch, inbox ({ ntfy, topic } or a function giving it; default ./fixit_feed.json)
 * Read only: nothing here arms, sizes, places or cancels an order; its one POST goes to the inbox topic. JARVIS never tells the owner to arm
 * an account or change sizing (those stay his). Text only (the page renders it with textContent). Plain ES2020 (Safari 15+), no lookbehind.
 * Tests: node tests/test_jarvis_fixit.mjs (python -X utf8 -m tests.test_jarvis_inbox runs it too). */

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const clean = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 400);
/* a promise or null after ms (its timer cleared, so node exits at once) */
const within = (p, ms) => new Promise((ok) => {
  const tm = setTimeout(() => ok(null), ms);
  Promise.resolve(p).then((v) => { clearTimeout(tm); ok(v); }, () => { clearTimeout(tm); ok(null); });
});
const SITE = (() => { try { return new URL('../', import.meta.url).href; } catch (_) { return '/'; } })();
const PAGE = { bots: ['renaissance/bots.html', 'Bots HQ'], mffu: ['renaissance/mffu.html', 'MFFU center'], trading: ['renaissance/trading.html', 'Trading'] };
const link = (id) => ({ href: SITE + PAGE[id][0], label: PAGE[id][1] });

/* what each finding code means (the reply's findings[].code) */
export const CODES = {
  no_checks: 'the bot light file did not load: no checks ran', no_report: 'no PC report on this phone yet',
  planned_off: 'a planned PC-off day (pc_off.json): no trades, no alarm', pc_silent: 'the PC has not reported for 40+ min',
  pc_late: 'the PC check-in is overdue (under 40 min)', bot_stopped: 'the bot is stopped', bot_down: 'the bot server is not answering',
  nt_closed: 'NinjaTrader is closed', nt_disconnected: 'NinjaTrader is open but not connected', none_on: 'every account is switched off',
  none_armed: 'no account is armed', bars_stale: 'the price bars are stale in the session', market_closed: 'the market is closed (normal)',
  nt_missing: 'an armed account NinjaTrader does not list', not_armed: 'an account on but not armed', acct_off: 'an account switched off',
  acct_not_reported: 'an account named in the question is not in the PC report', k7_unreachable: '7-day deadline near and the keep-alive cannot reach it',
  k7_last_day: "today is MFFU's last day for a trade", k7_soon: '7-day deadline within 3 days', k7_passed: "MFFU's 7-day last day has passed",
  room_stuck: 'under $100 of room above the floor', room_low: 'a quarter of the max loss or less left above the floor',
  pc_ok: 'PC heard on time', bot_ok: 'bot and bot server running', nt_ok: 'NinjaTrader open, connected, lists every armed account',
  armed_ok: 'every account that is on is armed', bars_ok: 'price bars fresh', k7_ok: '7-day clocks fine', room_ok: 'room fine', acct_ok: 'the account is fine',
  all_ok: 'everything checked is fine', emergency: 'a stuck trade, the PC off with a trade open, or "emergency": the steps, no checks',
};

/* ------------------------------------------------------------------------------------------------ words */
const N = (q) => ' ' + String(q || '').toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9#]+/g, ' ').replace(/\s+/g, ' ').trim() + ' ';
const join = (xs, and) => { const a = xs.filter(Boolean); return a.length < 2 ? (a[0] || '') : a.slice(0, -1).join(', ') + (and || ' and ') + a[a.length - 1]; };
export function usd(x) {
  const v = num(x); if (v == null) return '';
  const a = Math.round(Math.abs(v) * 100) / 100, whole = Math.round(a) === a;
  return (v < 0 ? '-' : '') + '$' + (whole ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
}
const span = (s) => (s < 90 ? '1 min' : s < 3600 ? `${Math.round(s / 60)} min` : s < 172800 ? `${Math.round(s / 360) / 10} h` : `${Math.round(s / 86400)} days`);
const ago = (s) => (num(s) == null ? 'unknown' : s < 90 ? 'just now' : `${span(s)} ago`);
function etParts(t) {
  try {
    const p = {};
    new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', hourCycle: 'h23' })
      .formatToParts(new Date(t * 1000)).forEach((x) => { p[x.type] = x.value; });
    const h = +p.hour % 24, mi = +p.minute;
    return { wd: p.weekday, md: `${p.month} ${p.day}`, min: h * 60 + mi, hm: `${h % 12 || 12}:${String(mi).padStart(2, '0')} ${h >= 12 ? 'PM' : 'AM'}` };
  } catch (_) { return { wd: '', md: '', min: 0, hm: '' }; }
}
export function etDay(t) { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(t * 1000)); } catch (_) { return new Date(t * 1000 - 5 * 3600e3).toISOString().slice(0, 10); } }
const clock = (t) => { const e = etParts(t); return e.wd ? `${e.wd} ${e.hm} ET` : ''; };
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const utc = (ymd) => { const p = String(ymd).split('-').map(Number); return Date.UTC(p[0], p[1] - 1, p[2], 12); };
const md = (ymd) => { if (!DAY.test(String(ymd))) return ''; const d = new Date(utc(ymd)); return `${WD[d.getUTCDay()]} ${MON[d.getUTCMonth()]} ${d.getUTCDate()}`; };
const dayDiff = (a, b) => Math.round((utc(b) - utc(a)) / 86400000);
const dayWord = (ymd, today) => (ymd === today ? 'today' : dayDiff(today, ymd) === 1 ? `tomorrow (${md(ymd)})` : md(ymd));
/** when NQ reopens (CME Globex: Sun 6 PM to Fri 5 PM ET, a 5-6 PM break each weekday); '' when unsure (a holiday) */
function reopen(t) {
  const e = etParts(t), d = WD.indexOf(e.wd);
  if (d === 6 || (d === 0 && e.min < 18 * 60) || (d === 5 && e.min >= 17 * 60)) return 'Sun 6 PM ET';
  if (d >= 1 && d <= 4 && e.min >= 17 * 60 && e.min < 18 * 60) return '6 PM ET today';
  return '';
}
/* the PC's own free text (its stop reason, what a bot waits for) may carry an account number: never shown or sent */
const scrub = (s, n) => clean(s, n || 200).replace(/\b[A-Z]{4,}[A-Z0-9]*\s*(…|\.\.\.)?\s*\d{3,}\b/g, '[account]').replace(/…\s*\d{3,}\b/g, '[account]')
  .replace(/\b\d{6,}\b/g, '[number]').replace(/[\w.+-]+@[\w-]+(\.[\w-]+)+/g, '[email]');
/** the spoken copy: no symbols read out wrong */
export function sayOf(t) {
  return String(t || '').replace(/\n\d+\. /g, ' ').replace(/\$(\d+(?:,\d{3})*)\.(\d\d)\b/g, (m, a, c) => `${a} dollars${c === '00' ? '' : ` ${+c} cents`}`)
    .replace(/\$(\d+(?:,\d{3})*)/g, '$1 dollars').replace(/BOTS_BACK\.bat/g, 'BOTS BACK').replace(/ > /g, ', then ').replace(/(\d+)\/(\d+) armed/g, '$1 of $2 armed')
    .replace(/#(\d)/g, 'number $1').replace(/·/g, ',').replace(/\s+/g, ' ').trim();
}

/* ------------------------------------------------------------------------------------------------ which questions are ours */
const SUBJ = '(bots?|zlarior|lit|atlas|rapids?|accounts?|evals?|50 ?k|25 ?k|pc|computer|ninjatrader|nt8?|keep ?alive|keepalive|server|feed|bars?|light|we|it|they|anything|nothing|everything|trades?)';
const MACH = '(bots?|bot server|server|pc|computer|ninjatrader|nt8?|feed|bars?|light|keep ?alive|keepalive)';
const R = (s) => new RegExp(s);
const POS = [
  R('\\b(diagnos\\w*|troubleshoot\\w*|debug\\w*)\\b'),
  R('\\b(whats|what is|anything|something|is anything|is something|everything|what went|went)\\b.*\\b(wrong|broken)\\b'),
  R('\\bwhats? (the )?(problem|issue|matter)\\b|\\bwhat is (the )?(problem|issue|matter)\\b|\\b(any|some|a) (problems?|issues?|trouble|errors?)\\b'),
  R('^ ((please|can you|could you|jarvis|help me|go|now) )*fix( it| this| that| everything| things)?( please)? $'),
  R('\\bfix\\b.*\\b(bots?|pc|computer|ninjatrader|rapids?|atlas|zlarior|accounts?|connections?|keep ?alive|light|problem|issue|everything|things)\\b'),
  R('\\b(light|pill|status|dot)\\b.*\\b(amber|red|grey|gray|orange|yellow|not green)\\b|\\bwhy (is|are) (it|everything|the bots?|my bots?) (amber|red|grey|gray|orange|yellow)\\b'),
  R(`\\b${SUBJ}( is| are)? (not|isnt|arent|wont|doesnt|dont|stopped|never) (working|work|running|trading|trade|connecting|connected|reporting|responding|taking trades|placing trades|entering)\\b`),
  R('\\b(nothing|no bot|no account|none of (them|the bots|my accounts))( is| are)? (trading|working)\\b'),
  R(`\\b${MACH}( is| are| looks| seems)? (broken|stuck|down|offline|dead|frozen|stale|acting up|messed up)\\b|\\b(everything|it)( is| looks| seems)? (broken|stuck|frozen|acting up|messed up)\\b`),
  R('\\b(rapids?|atlas|zlarior|accounts?)( is| are)? (broken|stuck|missing|not listed|not in ninjatrader)\\b'),
  R('^ (is|are|was|were) (the |my |our )?(everything|anything|bots?|bot server|pc|computer|ninjatrader|nt8?|rapids?|atlas|zlarior|accounts?|system|keep ?alive|keepalive|connections?|feed|bars|light) (ok|okay|alright|all right|fine|working|good|healthy|broken|connected|up|stuck)\\b'),
  R('^ (everything|all|things) (ok|okay|good|fine|alright|working)\\b'),
  R('\\b(check|scan|test) (on )?(the |my |all |all the )?(bots?|pc|computer|ninjatrader|nt8?|system|everything|connections?|rapids?|keep ?alive|keepalive|bot light|light|feed)\\b'),
  R('\\b(run|do) (a |the )?(check|checks|health check|diagnostic\\w*|system check)\\b|\\bhealth check\\b'),
  R('\\bninjatrader\\b.*\\b(ok|okay|working|problem|issue|broken|wrong|not|isnt|down|closed|disconnected|missing|connected|listed|accounts? tab)\\b'),
];
/* a why-question about trading that is not happening ("why aren't the Rapids trading", "why no trades today", "why is the bot off") */
const WHY = R('(^| )why ');
const WHY_NEG = R('\\b(no|not|arent|isnt|didnt|havent|hasnt|wont|cant|doesnt|dont|never|nothing)( \\w+){0,3} (trades?|trading|traded|armed|listed|connected|working|running|reporting|taking|entering|placing|filled|fills?)\\b|\\bno trades?\\b|\\b(not|isnt|arent) (armed|listed|on)\\b');
const WHY_BAD = R(`\\b${MACH} (is |are |was |went |looks )?(off|down|stopped|silent|quiet|offline|closed|stale|late|stuck|broken|disconnected|missing|red|amber|grey|gray|orange|yellow)\\b`);
const WHY_SUBJ = R(`\\b${SUBJ}\\b`);
const WHY_STRAT = R('\\b(more|less|fewer|so few|so little|often|usually|strateg\\w*|backtest\\w*|research)\\b');
/* never ours: the personal assistant, settings, page design, money numbers (answers.js and the brain own those) */
const GUARD = R('\\b(remind|reminder|remember|note|notes|weather|forecast|timer|alarm|define|translate|joke|my name|bot name|agency name|rename|theme|layout|design|colou?rs?|font|page|screen|button|typo|spelling|how much|balance|payouts?|profit|price(?! bars?\\b)|levels?|tax|taxes|planner|calendar|kalshi|agency|leads?|website)\\b');

/* an emergency (12-26): a trade that hangs, the PC / the internet / NinjaTrader gone with a trade open, "emergency", "flatten everything". The steps are
   the owner manual's (renaissance/mffu.html #emergency), at once: no feed, no checks. Status questions ("is a trade open") stay with answers.js. */
const SOS = [
  R('\\bemergency\\b'),
  R('\\b(trade|position) (is |looks |seems |got |just )?(stuck|frozen|froze|hanging|hung|wont close|cant close|not closing)\\b|\\b(stuck|frozen|froze|hung|crashed|died) (in|with|during) (a|the|my|this|an open) (open )?(trade|position)\\b'),
  R('(?=.*\\b(pc|computer|laptop|bot|internet|wifi|power|ninjatrader|nt8?)( \\w+)? (off|dead|down|died|out|silent|gone|crashed|froze|frozen)\\b)(?=.*\\b((trade|position)( is| still| is still)? open|open (trade|position)|in a trade)\\b)'),
  R('^ ((please|jarvis|how do i|how can i|can i|i need to|i want to) )*(flatten|get (me )?out of (a|the|my|this) (trade|position))\\b'),
];
const SOS_NOT = R('\\b(fund|funds|savings?|remind|contacts?|kalshi|agency|leads?|websites?|any|how (much|many)|yesterday|last (week|month))\\b');
export function emergency(q) { const n = N(q); return n.length < 300 && !SOS_NOT.test(n) && SOS.some((rx) => rx.test(n)); }
function sosReply() {
  const fix = 'Want out now, PC on: your PC link, the safety page, FLATTEN (tap twice). PC off, or that page does not open: Tradovate / MFFU app on the phone > the account > Flatten.';
  return {
    text: ["An open trade's stop and target sit at the broker. They still work if the PC, NinjaTrader or the internet dies.", 'Do nothing first: the stop and target close the trade even if the bot is frozen.',
      '1. Want out now, PC on: your PC link, the safety page, FLATTEN (tap twice). The bot keeps running, no new entry today.',
      '2. PC off, or that page does not open: Tradovate / MFFU app on the phone > the account > Flatten.',
      '3. Never add a stop yourself. Tell Claude what you saw.',
      '4. PC off or silent: at the PC, double-click tools/bat/PC_DOCTOR.bat. It only looks. Read MOST LIKELY CAUSE and run the line under NEXT STEP.',
      'Every step is on the MFFU center page, under Emergency.'].join('\n'),
    say: "Do nothing first: an open trade's stop and target sit at the broker and still work if the PC dies. To get out now: with the PC on, the safety page, then flatten. With the PC off, the Tradovate or MFFU app on your phone, the account, then flatten.",
    links: [{ href: link('mffu').href + '#emergency', label: 'Emergency steps' }], intent: 'fixit', from: "your owner manual's Emergency card · no live check",
    findings: [{ code: 'emergency', level: 'info', who: 'Open trade', text: "The steps for a stuck trade or a dead PC. This is not a live check.", fix }], request: null,
  };
}

export function match(q) {
  if (emergency(q)) return true;
  const n = N(q);
  if (n.length < 4 || n.length > 300 || GUARD.test(n)) return false;
  if (POS.some((rx) => rx.test(n))) return true;
  return WHY.test(n) && WHY_SUBJ.test(n) && (WHY_NEG.test(n) || WHY_BAD.test(n)) && !WHY_STRAT.test(n);
}

/** the accounts a question names, as the bot light's ids (its "ar" keys), or null = every account */
export function whoOf(q, botName) {
  const n = N(q), ids = [];
  if (/\brapid( eod)?( 25 ?k)? ?(#|no |number )?(2|two)\b|\bsecond rapid\b/.test(n)) ids.push('rapid2');
  else if (/\brapid( eod)?( 25 ?k)? ?(#|no |number )?(3|three)\b|\bthird rapid\b/.test(n)) ids.push('rapid3');
  else if (/\brapid( eod)?( 25 ?k)? ?(#|no |number )?(1|one)\b|\bfirst rapid\b/.test(n)) ids.push('rapid');
  else if (/\brapids?\b/.test(n)) ids.push('rapid', 'rapid2', 'rapid3');
  if (/\batlas\b/.test(n)) ids.push('atlas');
  const b = String(botName || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const zl = /\b(zlarior|lit)\b/.test(n) || (b && b !== 'zlarior' && n.indexOf(' ' + b + ' ') >= 0);
  if (/\b(50 ?k|fifty)\b/.test(n)) ids.push('lit');
  if (/\b25 ?k ?(#|no |number )?(2|two)\b|\bsecond 25 ?k\b/.test(n)) ids.push('b25k_2');
  else if (/\b25 ?k\b/.test(n) && !/\brapid/.test(n) && !ids.includes('atlas')) ids.push('b25k_2');
  if (zl && !ids.includes('lit') && !ids.includes('b25k_2')) ids.push('lit', 'b25k_2');
  return ids.length ? ids.filter((x, i) => ids.indexOf(x) === i) : null;
}

/* ------------------------------------------------------------------------------------------------ the checks (pure) */
const K7AR = { mffu50k_eval: 'lit' };                                       // the 7-day row's PC account id -> the bot light's key
const FEE = { lit: 91.8, b25k_2: 63, rapid: 97.2, rapid2: 97.2, rapid3: 97.2 };          // the owner's real prices: Builder 50K, Builder 25K, Rapid EOD 25K
const RANK = { bad: 0, warn: 1, info: 2, ok: 3 };
const HAND_BY = 16 * 60 + 5;                                                // engine/keepalive HAND_BY: "place 1 MNQ by hand before 16:05 ET"
const KA_WIN = '3:33-3:48 PM ET';                                           // engine/keepalive FULL_WINDOW (a full CME day)
// BOTS_BACK.bat never arms a real account: after his own Stop the bot looks back while it takes no trade, not even the 7-day keep-alive
const UNARMED = ' A bot you stopped yourself comes back unarmed and takes no trade, not even the 7-day keep-alive: ask Claude for the next click.';
const STEP = {
  restart: 'At the PC, double-click BOTS_BACK.bat (Telegram /restart cannot reach a stopped server). The bot light should turn green within 15 minutes.'
    + UNARMED,
  pcOn: 'At the PC: make sure it is on, awake, online and signed in to Windows (the reports need a signed-in user), then double-click BOTS_BACK.bat.'
    + UNARMED,
  ntOpen: 'At the PC: open NinjaTrader and log in, then check its Accounts tab lists every account (BOTS_BACK.bat also opens it and waits for the price bars).',
  ntConnect: 'In NinjaTrader: Control Center > Connections, connect your account logins, then check the Accounts tab lists every account.',
  bars: 'At the PC, in NinjaTrader: re-add LE_BarFeed on the MNQ 5-minute chart (BOTS_BACK.bat also checks the bars and waits for them).',
  green: 'The bot light should then turn green within 15 minutes (no "not in NinjaTrader"); if it does not, double-click BOTS_BACK.bat.' + UNARMED,
  yours: 'If that is on purpose, nothing to do. Arming and switching accounts stay yours at the PC: JARVIS never arms an account.',
  claude: 'Not on purpose? Send this to Claude: it checks the PC report and tells you why (Claude never arms an account either).',
  wait: 'Usually just a slow post. If it is still late in 15 minutes, check the PC is on and online.',
  mffu: "Check the account in MFFU's dashboard, then send this to Claude.",
};
const they = (n, one, many) => (n > 1 ? many : one);

/** the reply from what was gathered: I = { BL, lite, core, heardT, off: [days], m, now (s), q, botName }. Never throws on odd data. */
export function analyze(I) {
  const BL = I.BL, now = I.now, q = String(I.q || ''), L = obj(I.lite), m = isObj(I.m) ? I.m : null;
  const light = BL.model(I.core, I.heardT, now, arr(I.off));
  const core = obj(I.core), rp = obj(core.reporter), today = etDay(now), tmin = etParts(now).min;
  const acc = arr(light.acc), lost = new Set(arr(light.lost)), off = arr(light.off).map(String);
  const on = acc.filter((a) => a.on), armed = on.filter((a) => a.armed), nti = Array.isArray(core.nti) && core.nti.length;
  const has = !!light.has, planned = !!light.planned, silent = has && !!light.silent && !planned, late = has && !!light.late && !silent && !planned;
  const halted = off.includes('stopped') || off.includes('bot stopped') || off.includes('bot server down');
  const ntClosed = off.includes('NinjaTrader closed'), ntDisc = off.includes('NinjaTrader disconnected');
  const mkt = typeof rp.market_open === 'boolean' ? rp.market_open : null, re = reopen(now);
  const age = has ? Math.max(0, now - I.heardT) : null;
  const F = [];
  let uid = 0;
  /* one finding. r(names, same) gives the sentence for one or several accounts (same = the sentence before named the same accounts:
     say "they"), its fix steps and a short line for the request; findings with the same group key g are said once, together */
  const add = (code, level, who, id, r, g, extra) => {
    const one = r([who], false);
    F.push(Object.assign({ code, level, who, text: one.text, fix: (one.fixes || []).join(' '), _id: id || '', _g: g || `${code}#${uid++}`, _r: r, _act: !!(one.fixes && one.fixes.length) }, extra || {}));
  };
  const G = (text, fixes, short) => () => ({ text, fixes: fixes || [], short: short || '' });
  const nameOf = (id, alt) => { const a = acc.find((x) => x.id === id); return a ? a.name : clean(alt || id, 40); };
  const bad = () => F.some((f) => f.level === 'bad' || f.level === 'warn');

  /* 1. the PC report and the bot (the bot light's own words) */
  if (!has) {
    if (planned) add('planned_off', 'info', 'PC', '', G('Today is one of your planned PC-off days (your choice): no trades today, and no alarm.'));
    else add('no_report', 'warn', 'PC', '', G('No PC report has reached this phone yet, so I cannot see the bots.',
      ['Check the phone has signal and ask again in a minute. If it stays empty, the PC is probably off: switch it on and sign in to Windows.'], 'no PC report on the phone'));
  } else if (planned) {
    add('planned_off', 'info', 'PC', '', G(light.pcOn ? `Today is one of your planned days off (your choice): the PC is on (${join(off)}) and the market is closed, so no trades today and no alarm.`
      : `Today is one of your planned PC-off days (your choice): no trades today and no alarm (PC last heard ${ago(age)}).`));
  } else if (silent) {
    add('pc_silent', 'bad', 'PC', '', G(`The PC has not reported for ${span(age)} (last heard ${clock(I.heardT)}): it is probably off, asleep, restarting or offline, so the bots cannot trade.${off.length ? ` Its last report said: ${join(off)}.` : ''}`,
      [STEP.pcOn], `PC silent for ${span(age)} (last heard ${clock(I.heardT)})`));
  } else {
    if (late) add('pc_late', 'warn', 'PC', '', G(`The PC's check-in is late: last heard ${ago(age)}, its next post was due ${span(Math.max(60, num(light.over) || 0))} ago.`, [], `PC check-in late (heard ${ago(age)})`), '', { fix: STEP.wait });
    if (off.includes('stopped')) {
      const why = Array.isArray(core.stop) ? scrub(core.stop[1], 80) : '';
      add('bot_stopped', 'bad', 'Bot', '', G(`The bot is stopped on the PC${why ? ` (${why})` : ''}, so no account can trade.`, ['If you stopped it on purpose, nothing to do. To bring it back: ' + STEP.restart.charAt(0).toLowerCase() + STEP.restart.slice(1)], 'bot stopped on the PC'));
    } else if (off.includes('bot stopped')) add('bot_stopped', 'bad', 'Bot', '', G('The bot server runs, but the bot is stopped, so no account can trade.', [STEP.restart], 'bot stopped (server running)'));
    if (off.includes('bot server down')) add('bot_down', 'bad', 'Bot', '', G('The bot server on the PC is not answering, so no account can trade.', [STEP.restart], 'bot server not answering'));
    if (ntClosed) add('nt_closed', mkt === false ? 'warn' : 'bad', 'NinjaTrader', '', G(mkt === false ? `NinjaTrader is closed on the PC. The market is closed too${re ? ` (NQ reopens ${re})` : ''}, so nothing is missed yet.` : 'NinjaTrader is closed on the PC, so no order can go out.',
      [STEP.ntOpen], mkt === false ? 'NinjaTrader closed (market closed)' : 'NinjaTrader closed in the session'));
    if (ntDisc) add('nt_disconnected', 'bad', 'NinjaTrader', '', G('NinjaTrader is open but not connected, so no order can go out.', [STEP.ntConnect], 'NinjaTrader open but not connected'));
    if (off.includes('no account on')) add('none_on', 'bad', 'Accounts', '', G('Every account is switched off on the PC, so nothing can trade.', [STEP.yours, STEP.claude], 'every account switched off'));
    else if (off.some((x) => /^\d+\/\d+ armed$/.test(x))) add('none_armed', 'bad', 'Accounts', '', G(`No account is armed (${light.arm}), so the bot will not trade.`, [STEP.yours, STEP.claude], `no account armed (${light.arm})`));
    if (light.stale) add('bars_stale', 'bad', 'NinjaTrader', '', G("NinjaTrader's price bars are stale, so the bot takes no new entries.", [STEP.bars], 'price bars stale in the session'));
  }
  if (has && planned && light.pcOn && ntClosed) add('nt_closed', 'info', 'NinjaTrader', '', G('NinjaTrader is closed (normal on your day off).'), '', { fix: 'Before your next trading day, open NinjaTrader and log in.' });
  if (has && mkt === false) add('market_closed', 'info', 'Market', '', G(`The market is closed right now${re ? ` (NQ reopens ${re})` : ''}: no trades until it opens. That is normal.`));

  /* 2. each account: NinjaTrader's own list, armed, switched off (only while the bot runs and the PC is heard) */
  const live = has && !planned && !silent && !halted;
  /* why the keep-alive cannot place its 1-micro trade: 'lost' / 'off' last until the owner acts; the others can pass by themselves */
  const reachWhy = (id) => {
    const a = acc.find((x) => x.id === id);
    if (!has || silent || (planned && !light.pcOn)) return 'pc';
    if (halted) return 'halted';
    if (ntClosed) return 'ntClosed';
    if (ntDisc) return 'ntDisc';
    if (lost.has(id)) return 'lost';
    if (a && !a.on) return 'off';
    return '';
  };
  const whyTxt = (w, n) => ({ pc: 'while the PC is off or silent', halted: 'while the bot is not running', ntClosed: 'while NinjaTrader is closed', ntDisc: 'while NinjaTrader is not connected',
    lost: `while NinjaTrader does not list ${they(n, 'it', 'them')}`, off: `while ${they(n, 'it is', 'they are')} switched off on the PC` }[w] || '');
  const ifNot = (w, n) => ({ lost: `If ${they(n, 'it', 'they')} cannot be connected in time`, off: `If ${they(n, 'it stays', 'they stay')} switched off`, pc: 'If the PC cannot be back in time',
    halted: 'If the bot cannot be back in time', ntClosed: 'If NinjaTrader cannot be back in time', ntDisc: 'If NinjaTrader cannot be back in time' }[w] || 'If that cannot be fixed in time');
  /* the 7-day rows (the PC's k7 block, engine/clock7): only accounts the bot light knows (a hidden or never-bought slot has none) */
  const rows = arr(obj(L.k7).a).filter((r) => isObj(r) && r.id && DAY.test(String(r.hard || '').slice(0, 10)))
    .map((r) => ({ id: K7AR[r.id] || String(r.id), nm: r.nm, hard: String(r.hard).slice(0, 10), act: DAY.test(String(r.act || '')) ? String(r.act) : '',
      lf: r.base === 'fill' && DAY.test(String(r.lf || '')) ? String(r.lf) : '', on: r.on === true ? true : r.on === false ? false : null }))
    .filter((r) => (acc.length ? acc.some((a) => a.id === r.id) : !(typeof BL.hidden === 'function' && BL.hidden(r.id))));
  const k7Near = (id) => rows.some((r) => r.id === id && dayDiff(today, r.hard) <= 3);
  if (live) {
    for (const a of acc) {
      if (!a.on) add('acct_off', 'info', a.name, a.id, (ns) => ({ text: `${join(ns)} ${they(ns.length, 'is', 'are')} switched off on the PC: no trades there.`, fixes: [] }), 'acct_off');
      else if (a.armed && lost.has(a.id)) {
        add('nt_missing', mkt !== false || k7Near(a.id) ? 'bad' : 'warn', a.name, a.id, (ns) => ({
          text: `${join(ns)} cannot trade: ${they(ns.length, 'it is', 'they are')} armed, but NinjaTrader does not list ${they(ns.length, 'it', 'them')}, so no order can reach ${they(ns.length, 'it', 'them')}.`,
          fixes: [`At the PC, in NinjaTrader: Control Center > Connections, connect the ${they(ns.length, 'login', 'logins')} of ${join(ns)}, then check ${they(ns.length, 'it shows', 'they show')} in the Accounts tab.`, STEP.green],
          short: `${join(ns, ' + ')}: armed but not in NinjaTrader's account list` }), 'nt_missing');
      } else if (!a.armed && armed.length) {
        add('not_armed', 'warn', a.name, a.id, (ns) => ({ text: `${join(ns)} ${they(ns.length, 'is', 'are')} on but not armed, so the bot will not trade ${they(ns.length, 'it', 'them')}.`,
          fixes: [STEP.yours, STEP.claude], short: `${join(ns, ' + ')}: on but not armed` }), 'not_armed');
      } else if (a.armed) add('acct_ok', 'ok', a.name, a.id, G(`${a.name}: on, armed${nti ? ', listed in NinjaTrader' : ''}.`));
    }
  }
  /* 3. MFFU's 7-day clocks: the keep-alive's day, MFFU's last day, the hand trade's cut-off */
  let k7Next = '';
  for (const r of rows) {
    const left = dayDiff(today, r.hard), name = nameOf(r.id, r.nm), why = reachWhy(r.id);
    const hand = [r.act, r.hard].filter((d) => d && (d > today || (d === today && tmin < HAND_BY))).sort()[0] || '';
    const handTxt = hand ? `before 4:05 PM ET ${hand === today ? 'today' : dayDiff(today, hand) === 1 ? `tomorrow, ${md(hand)}` : md(hand)}${hand !== r.hard ? ` (MFFU's last day is ${md(r.hard)})` : ''}` : '';
    const dw = left === 0 ? 'today' : left === 1 ? `tomorrow, ${md(r.hard)}` : `${md(r.hard)} (${left} days left)`;
    const subj = (ns, same) => (same ? they(ns.length, 'it', 'they') : join(ns));
    const since = (ns, same) => `${subj(ns, same)} ${they(ns.length, 'has', 'have')} had ${r.lf ? `no trade since ${md(r.lf)}` : 'no trade yet'}`;
    const each = (ns) => (ns.length > 1 ? 'each' : 'it');
    const g = (code) => [code, r.lf, r.hard, r.on, why, hand].join('|');
    const st = { id: r.id, name };
    // a lasting blocker (not in NinjaTrader's list, switched off) near the deadline, or any blocker on the keep-alive's own day or the last 2 days
    const stuck = why && left <= 3 && (why === 'lost' || why === 'off' || left <= 1 || (r.act && r.act <= today));
    if (left < 0) {
      add('k7_passed', 'bad', name, r.id, (ns, same) => ({ text: `7-day rule: MFFU's last day for ${subj(ns, same)} was ${md(r.hard)}, and the PC report shows ${r.lf ? `no trade since ${md(r.lf)}` : 'no trade yet'}.`,
        fixes: [STEP.mffu], short: `${join(ns, ' + ')}: 7-day last day ${md(r.hard)} passed` }), g('k7_passed'), { _st: st });
    } else if (stuck) {
      add('k7_unreachable', 'bad', name, r.id, (ns, same) => ({
        text: `7-day rule: ${since(ns, same)}; MFFU's last day is ${dw}, and the keep-alive cannot reach ${they(ns.length, 'it', 'them')} ${whyTxt(why, ns.length)}.`,
        fixes: [hand ? `${ifNot(why, ns.length)}: ask Claude for the next click: ${they(ns.length, 'it needs', 'they need')} the keep-alive trade ${handTxt}.` : STEP.mffu],
        short: `7-day last day ${md(r.hard)}, keep-alive cannot reach ${they(ns.length, 'it', 'them')}` }), g('k7_unreachable'), { _st: st });
    } else if (left === 0) {
      add('k7_last_day', r.on === true ? 'warn' : 'bad', name, r.id, (ns, same) => ({
        text: `7-day rule: today is MFFU's last day for a trade on ${subj(ns, same)} (${r.lf ? `no trade since ${md(r.lf)}` : 'no trade yet'}).${r.on === true ? ` The keep-alive should trade 1 micro by itself between ${KA_WIN}.` : r.on === false ? ` The keep-alive is off for ${they(ns.length, 'it', 'them')}.` : ''}`,
        fixes: [!hand ? STEP.mffu : r.on === true ? `If there is no keep-alive fill by 3:50 PM ET, ask Claude for the next click at once: ${they(ns.length, 'it needs', 'they need')} the keep-alive trade before 4:05 PM ET today.` : `Ask Claude for the next click: ${they(ns.length, 'it needs', 'they need')} the keep-alive trade before 4:05 PM ET today.`],
        short: `7-day last day TODAY for ${join(ns, ' + ')}${r.on === false ? ' (keep-alive off)' : ''}` }), g('k7_last_day'), { _st: st });
    } else if (left <= 3) {
      const ka = r.on === true, missed = ka && r.act === today && tmin >= 15 * 60 + 55;     // its window was today and no fill shows yet
      const calm = ka && !why && !missed;                                                  // the keep-alive is on, nothing in its way: nothing to do
      const need = why ? ` The keep-alive needs the PC on, the bot running and NinjaTrader open${r.act && r.act >= today ? ` ${dayWord(r.act, today)}` : ''} to do it.` : '';
      const kaTxt = (n) => (missed ? ` The keep-alive was due today ${KA_WIN}, but the PC report shows no fill yet.` : ka ? (r.act && r.act >= today ? ` The keep-alive trades 1 micro by itself ${dayWord(r.act, today)} ${KA_WIN} if ${they(n, 'it is', 'they are')} still quiet.` : ' The keep-alive is on.') + need
        : r.on === false ? ` The keep-alive is off for ${they(n, 'it', 'them')}.` : '');
      add('k7_soon', calm ? 'info' : left <= 1 ? 'bad' : 'warn', name, r.id, (ns, same) => ({
        text: `7-day rule: ${since(ns, same)}; MFFU's last day is ${dw}.${kaTxt(ns.length)}`,
        fixes: calm || !hand ? [] : [ka && !missed ? `If ${they(ns.length, 'it is', 'they are')} still quiet then, ask Claude for the next click: ${they(ns.length, 'it needs', 'they need')} the keep-alive trade ${handTxt}.` : `Ask Claude for the next click: ${they(ns.length, 'it needs', 'they need')} the keep-alive trade ${handTxt}.`],
        short: `7-day last day ${md(r.hard)}${r.on === false ? ' (keep-alive off)' : missed ? ' (keep-alive fill not seen)' : why ? ' (keep-alive blocked now)' : ''}` }), g('k7_soon'), calm ? {} : { _st: st });
    } else if (!k7Next || r.hard < k7Next) k7Next = r.hard;
  }
  if (rows.length && !F.some((f) => /^k7_/.test(f.code))) add('k7_ok', 'ok', '7-day clocks', '', G(`7-day clocks fine${k7Next ? ` (next MFFU deadline ${md(k7Next)})` : ''}.`));
  /* 4. the room above each floor (the PC's own numbers: its board card, its glance row, else the page's model) */
  const glance = arr(obj(obj(L.pc).glance).bots).filter(isObj), card = obj(L.board);
  const roomOf = (id) => {
    const c = id === 'lit' || id === 'atlas' ? obj(card[id]) : {}, g = glance.find((x) => x.id === id) || {}, ma = m ? arr(m.accounts).find((x) => isObj(x) && x.id === id) : null;
    const room = num(c.room) != null ? c.room : num(g.room) != null ? g.room : ma && num(ma.room) != null ? ma.room : null;
    return { room, mll: num(c.mll) || num(g.mll) || (/50K/i.test(nameOf(id)) ? 2000 : 1000) };
  };
  let roomSeen = 0;
  if (live) {
    for (const a of on) {
      const { room, mll } = roomOf(a.id);
      if (room == null) continue;
      roomSeen++;
      if (room < 100) add('room_stuck', 'warn', a.name, a.id, G(`${a.name} has only ${usd(room)} of room left above its floor: that close to the floor the bot trades it at the smallest size or not at all (a safety stop), so expect few or no trades there.`, [], `${a.name}: room ${usd(room)}`), '', { fix: 'Nothing to fix at the PC: that is the safety stop protecting the account.' });
      else if (room <= mll * 0.25) add('room_low', 'warn', a.name, a.id, G(`${a.name} has ${usd(room)} of room left above its floor (max loss ${usd(mll)}): its trades are sized down.`, [], `${a.name}: room ${usd(room)}`), '', { fix: 'Nothing to fix: the sizing protects the account.' });
    }
    if (roomSeen && !F.some((f) => /^room_/.test(f.code))) add('room_ok', 'ok', 'Room', '', G('Room above every floor fine.'));
  }
  /* 5. what is fine (the checked list) */
  if (has && !planned && !silent) {
    if (!late) add('pc_ok', 'ok', 'PC', '', G(`PC heard ${ago(age)}.`));
    if (!halted) add('bot_ok', 'ok', 'Bot', '', G('Bot running, bot server answering.'));
    if (!ntClosed && !ntDisc && rp.nt === true) add('nt_ok', 'ok', 'NinjaTrader', '', G(`NinjaTrader open${rp.nc === 1 ? ' and connected' : ''}${nti && !lost.size ? ', listing every armed account' : ''}.`));
    if (on.length && armed.length === on.length) add('armed_ok', 'ok', 'Accounts', '', G(`Every account that is on is armed (${light.arm}).`));
    if (mkt === true && !light.stale) add('bars_ok', 'ok', 'NinjaTrader', '', G('Price bars fresh.'));
  }

  /* the question's accounts: theirs + everything global; another account's problem becomes one "Also:" line */
  let focus = whoOf(q, I.botName);
  if (focus && has && acc.length) {
    const known = focus.filter((id) => acc.some((a) => a.id === id));
    if (!known.length) {
      const asked = focus.map((id) => ({ rapid: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2', rapid3: 'Rapid EOD 25K #3', atlas: 'ATLAS', lit: 'Zlarior 50K', b25k_2: 'Zlarior 25K #2' }[id] || id));
      add('acct_not_reported', 'info', join(asked), '', G(`${join(asked)}: not in the PC's report, so I have no checks for ${they(asked.length, 'it', 'them')}.`));
      focus = null;
    } else focus = known;
  }
  if (!bad()) add('all_ok', 'ok', 'All', '', G('Everything checked is fine.'));
  F.sort((a, b) => RANK[a.level] - RANK[b.level]);
  const mine = (f) => !f._id || !focus || focus.includes(f._id);
  const groups = (list) => {
    const out = [], by = new Map();
    for (const f of list) {
      const g = by.get(f._g);
      if (g) { g.items.push(f); continue; }
      const n = { items: [f], level: f.level, code: f.code }; by.set(f._g, n); out.push(n);
    }
    let prev = '';
    return out.map((g) => {
      const ns = g.items.map((x) => x.who), key = g.items[0]._id ? ns.join('|') : '';
      Object.assign(g, g.items[0]._r(ns, !!key && key === prev), { act: g.items.some((x) => x._act) });
      prev = key;
      return g;
    });
  };
  const probs = groups(F.filter((f) => mine(f) && (f.level === 'bad' || f.level === 'warn')));
  const infos = groups(F.filter((f) => mine(f) && f.level === 'info'));
  const others = groups(F.filter((f) => !mine(f) && (f.level === 'bad' || f.level === 'warn')));

  /* the words */
  const heard = has ? `PC heard ${ago(age)}` : '';
  const ntWord = (list) => (!has || silent || planned ? '' : ntClosed ? 'NinjaTrader closed' : ntDisc ? 'NinjaTrader not connected'
    : rp.nt === true ? `NinjaTrader open${rp.nc === 1 ? ' and connected' : ''}${list && nti && !lost.size ? ', listing every armed account' : ''}` : '');
  const mktWord = mkt === true ? (light.stale ? 'price bars stale' : 'market open, price bars fresh') : mkt === false ? 'market closed' : '';
  const summary = (list) => join([light.word === 'Bot ON' || light.word === 'Bot OFF' ? light.word : '', light.arm, ntWord(list), mktWord, heard], ', ');
  const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : '');
  const asksTrade = /\btrad(e|es|ed|ing)\b|\bfills?\b/.test(N(q));
  /* "why no trade" when nothing is wrong: what each bot waits for (the PC's glance row of that account, its board card, else LIT's state) */
  const wait = () => {
    if (mkt === false) return `No trade because the market is closed${re ? ` (NQ reopens ${re})` : ''}.`;
    const parts = [];
    for (const id of focus || ['lit']) {
      const g = glance.find((x) => x.id === id) || null, c = obj(card[id]);
      const w = scrub((g && (g.wait || g.stage)) || c.waiting || (id === 'lit' || id === 'b25k_2' ? core.model_state || obj(core.pc).model_state : '') || '', 140);
      if (w && parts.indexOf(w) < 0) parts.push(w);
    }
    const win = clean(obj(obj(card.lit).window).text, 60), tail = win && (!focus || focus.some((id) => id === 'lit' || id === 'b25k_2')) && !parts.some((p) => /until|window/i.test(p)) ? ` (${win})` : '';
    return `No trade yet just means no setup yet${parts.length ? ': ' + parts.slice(0, 2).join(' / ') : ''}${tail}`.replace(/[.\s]*$/, '.');
  };
  const lines = [], stake = [];
  let say = '';
  if (probs.length) {
    lines.push(probs.map((g) => g.text).join(' '));
    const global = probs.some((g) => !g.items[0]._id);
    if (!global && has && !silent && light.word === 'Bot ON') lines.push(`The bot itself is fine (${summary(false)}).`);
    const steps = [];
    probs.forEach((g) => g.fixes.forEach((s) => { if (s && steps.indexOf(s) < 0) steps.push(s); }));
    if (steps.length) { lines.push('Fix:'); steps.slice(0, 4).forEach((s, i) => lines.push(`${i + 1}. ${s}`)); }
    const st = F.filter((f) => f._st && mine(f) && (f.level === 'bad' || f.level === 'warn')).map((f) => f._st).filter((s, i, a) => a.findIndex((x) => x.id === s.id) === i);
    const fees = st.filter((s) => FEE[s.id] && !funded(L, s.id)), fund = st.filter((s) => funded(L, s.id));
    if (fees.length) stake.push(`${fees.length} eval${fees.length > 1 ? 's' : ''}, ${usd(Math.round(fees.reduce((x, s) => x + FEE[s.id], 0) * 100) / 100)} of fees`);
    fund.forEach((s) => { const p = profitOf(L, m, s.id); stake.push(`${s.name} (sim funded${p != null && p > 0 ? `: its ${usd(p)} sim profit` : ''})`); });
    if (stake.length) lines.push(`At stake: ${join(stake)} (MFFU closes an account with no trade in 7 days).`);
    const calm = infos.filter((g) => !(planned && g.code === 'nt_closed')).slice(0, 2);
    if (calm.length) lines.push(calm.map((g) => g.text).join(' '));
    if (others.length) lines.push('Also: ' + others.map((g) => g.text).join(' '));
    say = sayOf([probs[0].text, steps[0] || '', stake.length ? `At stake: ${join(stake)}.` : ''].join(' ')).slice(0, 600);
  } else if (!has) {
    lines.push(infos.length ? infos.map((g) => g.text).join(' ') : 'I cannot see the PC right now.');
    say = sayOf(lines[0]);
  } else if (planned) {
    const p = infos.find((g) => g.code === 'planned_off');
    lines.push(`${p ? p.text : 'Today is one of your planned days off.'}${mkt === false && re ? ` NQ reopens ${re}.` : ''} Nothing to fix.`);
    const soon = infos.filter((g) => /^k7_/.test(g.code));
    if (soon.length) lines.push(soon.map((g) => g.text).join(' '));
    if (others.length) lines.push('Also: ' + others.map((g) => g.text).join(' ') + ' Ask "what\'s wrong?" for the fix.');
    say = sayOf(lines[0]);
  } else {
    const fine = focus ? `${join(focus.map((id) => nameOf(id)))} ${they(focus.length, 'looks', 'look')} fine: on, armed${nti ? ' and listed in NinjaTrader' : ''}.` : '';
    lines.push(`${others.length ? '' : 'Nothing is wrong: everything I can check is fine. '}${fine} ${cap(summary(!others.length))}.`.replace(/\s+/g, ' ').trim());
    if (asksTrade || mkt === false) lines.push(wait());
    const k = F.find((f) => f.code === 'k7_ok'), soon = infos.filter((g) => g.code === 'k7_soon');
    if (soon.length) lines.push(soon.map((g) => g.text).join(' '));
    else if (k) lines.push(k.text);
    if (others.length) lines.push('Also: ' + others.map((g) => g.text).join(' ') + ' Ask "what\'s wrong?" for the fix.');
    else lines.push('Checked: the PC report, the bot and its server, NinjaTrader and its account list, armed accounts, the price bars, the 7-day clocks and the room to each floor (the same checks as the bot light).');
    say = sayOf(`${others.length ? fine : 'Nothing is wrong.'} ${cap(summary(!others.length))}.${asksTrade && mkt !== false ? ' No trade yet just means no setup yet.' : ''}`);
  }

  /* a NinjaTrader question ("is NinjaTrader connected?") always gets NinjaTrader's own state first, even when the cause is elsewhere */
  if (/ (ninjatrader|nt8?) /.test(N(q)) && lines.join(' ').indexOf('NinjaTrader') < 0) {
    const nt = !has ? 'unknown until the PC reports' : silent ? `unknown while the PC is silent (its last report said ${rp.nt === true ? 'open' : rp.nt === false ? 'closed' : 'nothing about it'})`
      : planned && !light.pcOn ? 'off with the PC (your planned day off)' : ntClosed ? 'closed' : ntDisc ? 'open but not connected'
      : rp.nt === true ? `open${rp.nc === 1 ? ' and connected' : ''}${nti ? (lost.size ? `, but its account list is missing ${join([...lost].map((id) => nameOf(id)))}` : ', listing every armed account') : ''}`
      : 'not in the PC report';
    lines.unshift(`NinjaTrader: ${nt}.`);
    say = sayOf(`NinjaTrader: ${nt}. ${say}`).slice(0, 600);
  }
  /* the request for Claude: only when a fix needs Claude or the owner; plain names, no account numbers, <= 400 characters */
  let request = null;
  const actionable = probs.filter((g) => g.act).concat(others.filter((g) => g.act && g.level === 'bad'));
  if (actionable.length) {
    const codes = actionable.map((g) => g.code).filter((c, i, a) => a.indexOf(c) === i);
    const head = `JARVIS fix request (${md(today)} ${etParts(now).hm} ET): `;
    const tail = `. Light: ${clean(light.text, 90)}${mkt === true ? ', market open' : mkt === false ? ', market closed' : ''}. Please check the PC report and send me the fix steps.`;
    let body = actionable.map((g) => g.short || g.text).join('; ');
    if ((head + body + tail).length > 400) body = body.slice(0, Math.max(40, 400 - head.length - tail.length - 1)).replace(/\s+\S*$/, '') + '…';
    request = { text: clean(scrub(head + body + tail, 400), 400), codes };
  }
  const links = [link('bots')];
  if (F.some((f) => /^k7_(unreachable|last_day|passed|soon)$/.test(f.code))) links.push(link('mffu'));
  else if (!probs.length) links.push(link('trading'));
  /* the findings, worst first: the same problem on several accounts is ONE finding naming them all (a full sentence + its fix) */
  const fg = [], fm = new Map();
  for (const f of F) { const g = fm.get(f._g); if (g) g.push(f); else { const n = [f]; fm.set(f._g, n); fg.push(n); } }
  const findings = fg.map((g) => {
    const f = g[0];
    if (g.length === 1) return { code: f.code, level: f.level, who: f.who, text: f.text, fix: f.fix };
    const ns = g.map((x) => x.who), r = f._r(ns, false);
    return { code: f.code, level: f.level, who: join(ns), text: r.text, fix: r.fixes && r.fixes.length ? r.fixes.join(' ') : f.fix };
  });
  return {
    text: lines.filter(Boolean).join('\n').slice(0, 2400), say: say || sayOf(lines[0] || ''), links, intent: 'fixit',
    from: `${has ? `PC report ${ago(age)}` : 'No PC report yet'} · same checks as the bot light`, findings, request,
  };
}
/* sim funded (MFFU counts a funded account from $0; its profit is lost with it): ATLAS, or a card / 7-day row that says funded */
function funded(L, id) {
  const row = arr(obj(L.mf).a).find((r) => isObj(r) && (K7AR[r.id] || r.id) === id);
  return id === 'atlas' || /funded/i.test(String(obj(obj(L.board)[id]).status || '')) || !!(row && isObj(row.f));
}
function profitOf(L, m, id) {
  const c = obj(obj(L.board)[id]), ma = m ? arr(m.accounts).find((x) => isObj(x) && x.id === id) : null;
  if (ma && num(ma.profit) != null) return ma.profit;
  if (num(c.profit) != null) return c.profit;
  const row = arr(obj(L.mf).a).find((r) => isObj(r) && (K7AR[r.id] || r.id) === id), eq = row ? arr(row.eq) : [];
  return eq.length && num(eq[eq.length - 1]) != null ? eq[eq.length - 1] : null;
}

/* ------------------------------------------------------------------------------------------------ the browser's sources */
let renP = null;
const ren = () => { if (!renP) renP = (typeof window !== 'undefined' && window.REN && window.REN.model ? Promise.resolve(window.REN) : import('../renaissance/ren-live.js?v=d18').catch(() => null)); return renP; };
/** the dashboards' live model + its raw sources (home, the PC's lite post, pc_off.json): the page's copy (<= 2 min old), else a fresh load */
async function defModel() {
  const R = await ren(); if (!R || !R.last) return null;
  const L = R.last;
  if (!L.m) await new Promise((res) => { const f = () => res(); try { addEventListener('ren:data', f, { once: true }); } catch (_) { /* node */ } setTimeout(f, 8000); });
  if (L.m && L.raw && Date.now() / 1000 - L.m.now < 120) return { m: L.m, raw: L.raw };
  try { const raw = await R.load(); const m = R.model(raw, Date.now() / 1000); L.raw = raw; L.m = m; return { m, raw }; } catch (_) { return L.m ? { m: L.m, raw: L.raw || {} } : null; }
}
/** the PC's newest lite post (pc_feed.js: ntfy, signature-checked when status_feed.json pins a key) */
async function defFeed() {
  const F = typeof globalThis !== 'undefined' ? globalThis.PC_FEED : null;
  if (!F || typeof F.fetchLatest !== 'function') return null;
  try { return await F.fetchLatest({ feedUrl: SITE + 'status_feed.json' }); } catch (_) { return null; }
}
let blP = null;
/** the bot light's functions: the page's own (window.BOTLIGHT), else its file loaded once (it then also keeps the light live on this page) */
function defBotlight() {
  if (typeof window === 'undefined' || typeof document === 'undefined') return Promise.resolve(null);
  if (window.BOTLIGHT && typeof window.BOTLIGHT.model === 'function') return Promise.resolve(window.BOTLIGHT);
  if (!blP) {
    blP = new Promise((ok) => {
      try {
        const s = document.createElement('script');
        s.src = SITE + 'renaissance/botlight.js?v=12'; s.defer = true;
        s.onload = () => ok(window.BOTLIGHT || null); s.onerror = () => ok(null);
        document.head.appendChild(s);
      } catch (_) { ok(null); }
    }).then((b) => { if (!b) blP = null; return b; });
  }
  return blP;
}
const rtOf = (j) => num(+obj(obj(j).reporter).t) || num(+obj(j).rt) || num(+obj(j).t) || 0;

/* ------------------------------------------------------------------------------------------------ the inbox (send) */
const LOG_KEY = 'jarvis.req.log', MAX_DAY = 5, DUP_MS = 3600e3, TOPIC_RX = /^[A-Za-z0-9_-]{1,64}$/;
const hash = (s) => { let h = 0x811c9dc5; const t = N(s); for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h.toString(16); };
/* nothing private leaves the phone: an account number, an email, a key-like token or a long number is cut out of the text */
const privacy = (s) => scrub(s, 600).replace(/\b(sk|gsk|pk|rk|xai|key)[-_][A-Za-z0-9_-]{8,}/gi, '[key]').replace(/\bAIza[0-9A-Za-z_-]{20,}/g, '[key]')
  .replace(/\b[A-Za-z0-9_-]{32,}\b/g, '[key]');

export function createFixit(opts) {
  const o = isObj(opts) ? opts : {};
  const nowS = () => { let v; try { v = typeof o.now === 'function' ? o.now() : Date.now(); } catch (_) { v = Date.now(); } if (v instanceof Date) v = v.getTime(); v = num(+v); return v == null ? Date.now() / 1000 : v > 1e11 ? v / 1000 : v; };
  const storage = 'storage' in o ? o.storage : (() => { try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } })();
  const fetchFn = typeof o.fetch === 'function' ? o.fetch : typeof fetch === 'function' ? (...a) => fetch(...a) : null;
  const feed = typeof o.feed === 'function' ? o.feed : defFeed;
  const model = typeof o.model === 'function' ? o.model : defModel;
  const getBL = () => (o.botlight !== undefined ? o.botlight : defBotlight());
  const botName = () => { try { return (typeof window !== 'undefined' && window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || ''; } catch (_) { return ''; } };
  let mem = [];                                       // the send log when this phone keeps no storage (private mode)

  async function offDays(raw) {
    if (isObj(raw.off)) return arr(raw.off.days).map(String).filter((d) => DAY.test(d));
    if (!fetchFn) return [];
    try {
      const r = await within(fetchFn(SITE + 'pc_off.json?t=' + Math.floor(Date.now() / 60000), { cache: 'no-store' }), 4000);
      const j = r && r.ok ? await within(r.json(), 3000) : null;
      return isObj(j) ? arr(j.days).map(String).filter((d) => DAY.test(d)) : [];
    } catch (_) { return []; }
  }
  async function gather(now) {
    const [lite0, W0, BL] = await Promise.all([within(Promise.resolve().then(feed), 7000), within(Promise.resolve().then(model), 9000), within(Promise.resolve().then(getBL), 5000)]);
    const W = isObj(W0) && (isObj(W0.m) || isObj(W0.raw)) ? W0 : null, raw = obj(W && W.raw), m = W && isObj(W.m) ? W.m : null;
    const lite = [lite0, raw.lite].filter((x) => isObj(x) && (x.kind == null || x.kind === 'le-live') && rtOf(x) > 0 && rtOf(x) <= now + 600).sort((a, b) => rtOf(b) - rtOf(a))[0] || null;
    const ok = isObj(BL) && typeof BL.model === 'function' && typeof BL.slim === 'function';
    let core = lite && ok ? BL.slim(lite) : null, heardT = lite ? rtOf(lite) : null;
    try {                                             // the page's live light (ntfy's stream) when it heard a newer post
      const st = ok && typeof BL.state === 'function' ? BL.state() : null;
      if (st && isObj(st.core) && num(st.heardT) && st.heardT > (heardT || 0) && st.heardT <= now + 600) { core = st.core; heardT = st.heardT; }
    } catch (_) { /* the post's own */ }
    return { BL: ok ? BL : null, lite, core, heardT, m, off: await offDays(raw) };
  }
  async function diagnose(q) {
    if (emergency(q)) return sosReply();
    const now = nowS();
    try {
      const g = await gather(now);
      if (!g.BL) {
        return { text: 'I cannot run the bot checks right now: the bot light did not load on this page. Open Bots HQ: its light shows the same checks.', say: 'I cannot run the bot checks right now. Open Bots HQ to see the light.',
          links: [link('bots')], intent: 'fixit', from: 'no checks ran', findings: [{ code: 'no_checks', level: 'warn', who: 'JARVIS', text: 'The bot light did not load on this page, so no check could run.', fix: 'Check the signal and ask again, or open Bots HQ.' }], request: null };
      }
      return analyze({ BL: g.BL, lite: g.lite, core: g.core, heardT: g.heardT, off: g.off, m: g.m, now, q, botName: botName() });
    } catch (e) {
      return { text: 'The checks did not finish. Ask again in a moment, or open Bots HQ: its light shows the same checks.', say: 'The checks did not finish. Ask again in a moment.',
        links: [link('bots')], intent: 'fixit', from: 'checks failed', findings: [{ code: 'no_checks', level: 'warn', who: 'JARVIS', text: 'The checks did not finish, so I have no answer yet.', fix: 'Ask again in a moment, or open Bots HQ.' }], request: null };
    }
  }

  const readLog = () => {
    let l = mem;
    try { if (storage) { const j = JSON.parse(storage.getItem(LOG_KEY) || '[]'); l = Array.isArray(j) ? j : []; } } catch (_) { l = mem; }
    const cut = nowS() * 1000 - 2 * 86400e3;
    return l.filter((e) => isObj(e) && num(e.t) != null && e.t > cut && typeof e.h === 'string').slice(-20);
  };
  const writeLog = (l) => { mem = l; try { if (storage) storage.setItem(LOG_KEY, JSON.stringify(l)); } catch (_) { /* full or private: kept for this visit */ } };
  function sentToday() {
    const l = readLog(), day = etDay(nowS()), n = l.filter((e) => etDay(e.t / 1000) === day).length;
    return { n, left: Math.max(0, MAX_DAY - n), max: MAX_DAY, last: l.length ? Math.max(...l.map((e) => e.t)) : null };
  }
  async function inboxCfg() {
    let ib = o.inbox;
    try {
      if (typeof ib === 'function') ib = await within(Promise.resolve().then(ib), 5000);
      else if (!isObj(ib) && fetchFn) { const r = await within(fetchFn(new URL('./fixit_feed.json', import.meta.url).href, { cache: 'no-cache' }), 6000); ib = r && r.ok ? await within(r.json(), 3000) : null; }
    } catch (_) { ib = null; }
    if (!isObj(ib) || !TOPIC_RX.test(String(ib.topic || ''))) return null;
    const base = String(ib.ntfy || 'https://ntfy.sh').replace(/\/+$/, '');
    return base === 'https://ntfy.sh' ? { base, topic: String(ib.topic) } : null;      // the free public ntfy only, never another host
  }
  async function send(text, codes) {
    const t = clean(privacy(text), 400);
    if (!t) return { ok: false, error: 'Nothing to send.' };
    const cs = arr(codes).map((c) => String(c)).filter((c, i, a) => /^[a-z0-9_]{1,32}$/.test(c) && a.indexOf(c) === i).slice(0, 12);
    const nowMs = nowS() * 1000, l = readLog(), h = hash(t);
    if (l.some((e) => e.h === h && nowMs - e.t < DUP_MS && nowMs >= e.t)) return { ok: true, dup: true };
    if (sentToday().left <= 0) return { ok: false, error: `Already ${MAX_DAY} requests today, the most one day takes. Claude still reads the ones sent; ask again tomorrow.` };
    if (!fetchFn) return { ok: false, error: 'This browser cannot send. Tell Claude in chat instead.' };
    const ib = await inboxCfg();
    if (!ib) return { ok: false, error: 'The inbox address did not load. Check the signal and try again.' };
    const body = JSON.stringify({ kind: 'jarvis-req', v: 1, t: Math.floor(nowMs / 1000), text: t, codes: cs, page: 'jarvis' });
    let failed = false;
    const r = await within(Promise.resolve().then(() => fetchFn(`${ib.base}/${encodeURIComponent(ib.topic)}`, { method: 'POST', body, cache: 'no-store' }))
      .catch(() => { failed = true; return null; }), 12000);
    if (failed) return { ok: false, error: 'Could not reach the inbox. Check the signal and try again.' };
    if (!r) return { ok: false, error: 'No answer from the inbox in time. Check the signal and try again.' };
    if (!r.ok) return { ok: false, error: r.status === 429 ? 'The free inbox is busy (too many posts). Try again in a few minutes.' : `The inbox refused it (${r.status || 'no answer'}). Try again later.` };
    writeLog(l.concat([{ t: nowMs, h }]));
    return { ok: true };
  }
  return { match, emergency, diagnose, send, sentToday, CODES };
}
export default createFixit;
