/* THE DECK: the Olympus Home (renaissance/home.html; owner 2026-12-17 picked the "Deck" card stack in the "Neon purple" colorway).
 * Ported from the prototype research/design/1217/_src/d5.src.html, with LIVE data only:
 *   the live model from ren-live.js ('ren:data', window.REN.last.m: the PC report, accounts, ops, money file, decisions, the week),
 *   the agency bot's file (./agency_bot.json via agencybotcore.js, the same reader as the Agency tab) and the planner's tasks on this
 *   phone (localStorage 'ren.planner.tasks', the same rule as today.html). A part with no data says "waiting for data" or "-".
 * Home = the 5 cards stacked, each edge showing its live number. Tap = the card rises full screen; inside, swipe left / right flips (the
 * card follows the finger, the next card rises), the next card waits at the bottom (tap = flip, hold + slide up = the list of all cards),
 * the emblem = back to the deck. Alerts: a dot on the card's edge, banners first inside, and a line under the greeting.
 * SMART START opens the card for the hour (rules in the sheet): a bot / PC alert or an open trade -> Trading, a payout ready -> Money,
 * 2-5 AM (London) / 9:30 AM-4 PM (New York session) / 4-8 PM (the day's result) -> Trading, 5-9:30 AM, 8 PM-2 AM and weekends -> Planner
 * (New York time). On / off in the JARVIS card (localStorage 'ren.deck.smart'). Reduced motion: cards jump, what appears fades.
 * Every value from data goes through esc() before it reaches the page. window.DECK = { ready, state, go, home, pick } (tests). */
import * as AG from './agencybotcore.js?v=1';

const W = window, D = document;
const $ = (s, r) => (r || D).querySelector(s);
const $$ = (s, r) => Array.from((r || D).querySelectorAll(s));
const esc = (s) => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const I = (id, cls) => '<svg class="ico' + (cls ? ' ' + cls : '') + '" aria-hidden="true" focusable="false"><use href="#' + id + '"/></svg>';
const WAIT = 'waiting for data';
const SMART_KEY = 'ren.deck.smart';

/* $ with cents only when the amount has cents (ren-live's rule), a true minus sign; '-' when there is no number */
function usd(x, sign) {
  const v = num(x); if (v == null) return '-';
  const a = Math.round(Math.abs(v) * 100) / 100, whole = Math.round(a) === a;
  const s = whole ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return (v < 0 && a > 0 ? '\u2212' : sign && v > 0 && a > 0 ? '+' : '') + '$' + s;
}
const usd0 = (x, sign) => usd(num(x) == null ? null : Math.round(x), sign);
const tone = (v) => (num(v) == null ? '' : v > 0.5 ? 'pos' : v < -0.5 ? 'neg' : '');
const pct = (part, whole) => (num(part) == null || !num(whole) ? 0 : Math.max(0, Math.min(100, Math.round(part / whole * 100))));
const plural = (n, one, many) => n + ' ' + (n === 1 ? one : (many || one + 's'));
const bot = () => { try { return (W.OLYMPUS_NAMES && W.OLYMPUS_NAMES.bot) || 'Zlarior'; } catch (e) { return 'Zlarior'; } };
const acctName = (a) => (a.bot === 'lit' ? String(a.name || '').replace(/^Zlarior/, bot()) : String(a.name || ''));
function ago(s) {
  const v = num(s); if (v == null) return 'not heard yet';
  if (v < 90) return 'just now'; if (v < 3600) return Math.round(v / 60) + ' min ago';
  if (v < 86400) return Math.round(v / 3600) + ' h ago'; return Math.round(v / 86400) + ' d ago';
}
const REN = () => W.REN || {};
const priorities = () => { try { return M && REN().priorities ? REN().priorities(M) : []; } catch (e) { return []; } };

/* New York time now: hour, minute, weekday (0 = Sunday), a clock label and the date */
function etParts(d) {
  const p = {};
  try {
    new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: 'numeric', minute: '2-digit', hourCycle: 'h23' })
      .formatToParts(d).forEach((x) => { p[x.type] = x.value; });
    const label = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(d);
    const day = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(d);
    return { h: (+p.hour) % 24, m: +p.minute, dow: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), label, day };
  } catch (e) { return { h: d.getHours(), m: d.getMinutes(), dow: d.getDay(), label: '', day: '' }; }
}

/* the planner's one task list (the same rule as today.html / home2.js): open, not someday / waiting / inbox, due today or earlier, on Today */
function plannerTasks() {
  try {
    const t = JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), d = new Date();
    const day = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    if (!Array.isArray(t)) return [];
    return t.filter((x) => x && x.text && !x.done && x.status !== 'someday' && x.status !== 'waiting' && x.status !== 'inbox' && (x.due ? x.due <= day : x.status == null || x.status === 'today' || x.top === day))
      .map((x) => ({ text: String(x.text).slice(0, 160), time: String(x.time || '').slice(0, 8), late: !!x.due && x.due < day, prio: num(x.prio) || 4 }))
      .sort((a, b) => (b.late - a.late) || (a.prio - b.prio) || String(a.time || '99').localeCompare(String(b.time || '99')));
  } catch (e) { return []; }
}

/* ------------------------------------------------------------------ the five cards */
const IDS = ['trading', 'money', 'agency', 'planner', 'jarvis'], N = IDS.length;
const META = {
  trading: { name: 'Trading', long: 'Trading', icon: 'i-trading', href: 'trading.html' },
  money: { name: 'Money', long: 'Money', icon: 'i-money', href: 'money.html' },
  agency: { name: 'Agency', long: 'Agency', icon: 'i-agency', href: 'agency.html' },
  planner: { name: 'Planner', long: 'Planner', icon: 'i-planner', href: 'planner.html' },
  jarvis: { name: 'JARVIS', long: 'JARVIS and settings', icon: 'i-jarvis', href: '../jarvis/' },
};
let M = null, AGM = null, TASKS = plannerTasks();

/* what each card's edge shows */
function bandOf(id) {
  if (id === 'trading') {
    if (!M) return { sub: WAIT, n: '-', l: 'today' };
    const o = M.ops || {}, a = o.armed || {};
    let sub;
    if (M.pc.state === 'down') sub = M.pc.label;
    else {
      const arm = a.n == null ? 'armed: no word' : !a.of ? 'no account on' : a.n === a.of ? a.n + ' armed' : a.n + ' of ' + a.of + ' armed';
      const st = M.pc.state === 'trade' ? 'in a trade' : M.pc.state === 'flat' ? 'flat' : 'no PC report yet';
      sub = arm + ' \u00b7 ' + st;
    }
    return { sub, n: M.today && M.today.v != null ? usd0(M.today.v, true) : '-', l: 'today', tone: M.today ? M.today.tone : '' };
  }
  if (id === 'money') {
    const at = M && M.atlas;
    if (!at || at.toGo == null) return { sub: M ? 'ATLAS: no numbers in the PC report yet' : WAIT, n: '-', l: 'to go' };
    if (at.toGo <= 0) return { sub: 'ATLAS can ask for its first payout', n: 'Ready', l: 'payout', tone: 'pos' };
    return { sub: 'ATLAS first payout', n: usd0(at.toGo), l: 'to go' };
  }
  if (id === 'agency') {
    if (!AGM) return { sub: WAIT, n: '-', l: '' };
    if (!AGM.ok) return { sub: 'Pre-launch: the agency bot has no data yet', n: '-', l: '' };
    const c = AGM.money.clients;
    return { sub: c ? plural(c, 'client') + ' \u00b7 ' + usd0(AGM.money.mrr) + ' a month' : 'Pre-launch: no clients yet', n: String(AGM.pipeline.waiting), l: 'drafts to OK' };
  }
  if (id === 'planner') {
    const nx = M && M.events && M.events[0];
    const sub = !M ? WAIT : nx ? 'Next: ' + nx.title.replace(/\s*\(.*\)$/, '') + ' ' + nx.dayLc + (nx.at ? ' ' + nx.at : '') : 'Nothing in the next 7 days';
    if (!M) return { sub, n: '-', l: 'need you' };
    const n = priorities().length + TASKS.length;
    return { sub, n: String(n), l: n === 1 ? 'needs you' : 'need you', tone: n ? 'amber' : '' };
  }
  return { sub: 'Ask about trades or money', ask: true };
}
function bandLabel(id) { const b = bandOf(id); return META[id].long + ': ' + b.sub + (b.n ? '. ' + b.n + (b.l ? ' ' + b.l : '') : '') + '.'; }

/* alert levels: the dot on the edge */
function dotLevel(id) {
  if (!M) return '';
  if (id === 'trading') return M.pc.state === 'down' || (M.ops && M.ops.level === 'bad') ? 'critical' : M.pc.state === 'trade' ? 'info' : M.ops && M.ops.level === 'warn' ? 'attention' : '';
  if (id === 'money') return M.atlas && M.atlas.toGo != null && M.atlas.toGo <= 0 ? 'good' : M.money && M.money.drafts && M.money.drafts.n ? 'attention' : '';
  if (id === 'planner') return priorities().length + TASKS.length > 0 ? 'attention' : '';
  return '';
}

/* ------------------------------------------------------------------ card insides (strings; every data value escaped) */
const sec = (title, inner, meta, cls) => '<section class="sec' + (cls ? ' ' + cls : '') + '"><div class="sec-h"><h3>' + title + '</h3>' +
  (meta ? '<span class="meta">' + meta + '</span>' : '') + '</div>' + inner + '</section>';
const primary = (href, label, icon) => '<a class="primary" href="' + href + '">' + I(icon) + '<span>' + label + '</span>' + I('i-chev-right', 'chev') + '</a>';
const rowLink = (href, t, ic, s, v) => '<li><a class="rowb" href="' + href + '"><span class="r-ic">' + I(ic) + '</span><span class="r-tx"><span class="r-t">' + t + '</span>' +
  (s ? '<span class="r-s">' + s + '</span>' : '') + '</span>' + (v ? '<span class="r-v">' + v + '</span>' : '') + I('i-chev-right', 'chev') + '</a></li>';
const links = (rows) => '<ul class="list">' + rows.map((r) => rowLink(r[0], r[1], r[2], r[3])).join('') + '</ul>';
const ban = (level, icon, title, body, href, action) => '<div class="ban ' + level + '" role="' + (level === 'critical' ? 'alert' : 'note') + '"><span class="ban-ic">' + I(icon) + '</span><div class="ban-tx"><p class="ban-t">' + title + '</p>' +
  '<p class="ban-s">' + body + '</p>' + (href ? '<a class="ban-a" href="' + href + '">' + action + '</a>' : '') + '</div></div>';
const waitBox = (t) => '<div class="box"><p class="muted">' + esc(t || 'Waiting for data. The numbers appear as soon as the PC report is in.') + '</p></div>';

/* the fix line ren-live writes for a down bot (the headline's first sentence, after "<label>: ") */
function fixLine() {
  const h = String((M && M.headline) || ''), first = h.split('. ')[0], pre = M.pc.label + ': ';
  if (!first.startsWith(pre)) return '';
  const s = first.slice(pre.length).replace(/\.$/, '');
  return s ? s.charAt(0).toUpperCase() + s.slice(1) + '.' : '';
}
function tradingBanners() {
  if (!M) return '';
  let t = '';
  const o = M.ops || {};
  if (M.pc.state === 'down') t += ban('critical', 'i-power', esc(M.pc.label), esc((fixLine() ? fixLine() + ' ' : '') + M.pc.sub + '.'), 'bots.html', 'Open Bots HQ');
  else if (o.level === 'bad') t += ban('critical', 'i-alert', esc((o.bars && o.bars.lvl === 'bad' ? o.bars.text : o.bot && o.bot.text) || 'The bot needs you'), esc(o.text) + '. The bot cannot trade until this is fixed.', 'bots.html', 'Open Bots HQ');
  if (M.pc.state === 'trade') t += ban('info', 'i-pulse', 'In a trade', 'Live on the PC. Trading shows the entry, the stop and the result.', 'trading.html', 'Open Trading');
  if (o.level === 'warn' && M.pc.state !== 'down') {
    const why = [];
    if (o.armed && o.armed.n != null && o.armed.n < o.armed.of) why.push('not every account is armed (' + o.armed.n + ' of ' + o.armed.of + ')');
    if (num(o.age) != null && o.age > 20 * 60) why.push('the last PC report is ' + ago(o.age));
    t += ban('attention', 'i-alert', 'Check the bot', esc(why.length ? why.join(', and ') : o.text) + '.', 'bots.html', 'Open Bots HQ');
  }
  return t;
}
function moneyBanners() {
  if (!M) return '';
  let t = '';
  if (M.atlas && M.atlas.toGo != null && M.atlas.toGo <= 0) t += ban('good', 'i-coins', 'Payout ready: ATLAS', 'MFFU lets ATLAS ask for its first payout ($250) now. It reaches your bank in a few days.', 'mffu.html', 'Open the MFFU center');
  const dr = M.money && M.money.drafts;
  if (dr && dr.n) t += ban('attention', 'i-receipt', esc(plural(dr.n, 'draft expense')) + (dr.n === 1 ? ' waits' : ' wait') + ' for your yes', esc(usd(dr.total)) + ' in drafts, not counted in any total until you confirm.', '../ledger/', 'Open the ledger');
  return t;
}

const BODY = {};
BODY.trading = function () {
  let h = primary('trading.html', 'Open Trading', 'i-trading') + '<div class="banners">' + tradingBanners() + '</div>';
  if (!M) return h + sec('Right now', waitBox(), '', 'first') + sec('Go deeper', tradeLinks());
  const o = M.ops || {}, a = o.armed || {};
  const tile = (ic, label, v, s, cls) => '<div class="tile"><p class="t-l">' + I(ic) + label + '</p><p class="t-v' + (cls ? ' ' + cls : '') + '">' + v + '</p><p class="t-s">' + s + '</p></div>';
  h += '<div class="sec first"><div class="tiles">' +
    tile('i-chart', 'Today', esc(M.today.v == null ? '-' : usd0(M.today.v, true)), M.nt ? 'NinjaTrader, all accounts' : 'all accounts', M.today.tone) +
    tile('i-shield', 'Armed', esc(a.n == null ? '-' : a.n + ' of ' + a.of), esc(o.bot ? o.bot.text : 'no word')) +
    tile('i-pc', 'PC heard', esc(M.pc.heardT ? ago(M.pc.age) : 'not yet'), esc(M.pc.label)) +
    tile('i-pulse', 'NQ', esc(M.nq && M.nq.price != null ? M.nq.price.toLocaleString('en-US', { maximumFractionDigits: 2 }) : '-'), M.nq && M.nq.live ? 'live bars from your PC' : 'from the PC report') +
    '</div></div>';
  const accts = (M.accounts || []).filter((x) => x && !/blitz/i.test(String(x.name) + ' ' + String(x.id)));
  const acctRow = (x) => {
    const funded = x.kind === 'funded', pc = pct(x.profit, x.goal);
    const pnl = x.profit == null ? '-' : funded ? usd0(x.profit) : usd0(x.profit, true);
    const goalLine = x.toGo == null ? 'Waiting for its numbers' : x.toGo <= 0 ? (funded ? 'Payout ready to ask' : 'Target reached') :
      '<b>' + esc(usd0(x.toGo)) + ' ' + esc(x.goalWord) + '</b> (' + (funded ? '$250 at ' : 'target ') + esc(usd0(x.goal)) + ')';
    const extra = [x.room != null ? esc(usd0(x.room)) + ' drawdown room' : '', x.today != null ? esc(usd0(x.today, true)) + ' today' : ''].filter(Boolean).join(' \u00b7 ');
    return '<li><a class="rowb acct" href="mffu.html"><span class="a-top"><span class="a-name">' + esc(acctName(x)) + '</span><span class="kind' + (funded ? ' funded' : '') + '">' +
      (funded ? 'Sim-funded' : 'Eval') + '</span><span class="a-pnl ' + tone(x.profit) + '">' + esc(pnl) + '</span></span>' +
      '<span class="bar" role="img" aria-label="' + pc + ' percent of the way"><i style="width:' + pc + '%"></i></span>' +
      '<span class="a-sub">' + goalLine + '</span>' + (extra ? '<span class="a-room">' + I('i-shield') + extra + '</span>' : '') + '</a></li>';
  };
  h += sec('Accounts', accts.length ? '<ul class="list">' + accts.map(acctRow).join('') + '</ul>' : waitBox('Accounts appear when the PC reports.'),
    esc(plural(accts.length, 'account')));
  h += '<p class="note">MFFU sim and eval accounts: profit here is not cash until a payout reaches your bank. A funded account counts from $0.</p>';
  const tr = (M.trades || []).slice(0, 5);
  h += sec('Newest trades', tr.length ? '<ul class="list">' + tr.map((t) => {
    const who = t.bot === 'lit' ? bot() : t.who;
    return '<li><a class="rowb" href="trading.html"><span class="r-tx"><span class="r-t">' + esc(who + ' \u00b7 ' + (t.side || 'trade') + (t.qty ? ' ' + t.qty : '')) + '</span><span class="r-s">' +
      esc((t.when ? t.when + ' \u00b7 ' : '') + t.how) + '</span></span><span class="tr-amt ' + (t.open ? '' : t.tone) + '">' + esc(t.open ? 'open' : usd(t.usd, true)) + '</span>' + I('i-chev-right', 'chev') + '</a></li>';
  }).join('') + '</ul>' : waitBox('No trades in the PC report yet.'));
  h += sec('Go deeper', tradeLinks());
  return h;
};
function tradeLinks() {
  return links([['bots.html', 'Bots HQ', 'i-pc', 'Every bot, armed or not'], ['mffu.html', 'MFFU center', 'i-shield', 'Rules, room and payouts per account'],
    ['../nq/', 'NQ chart', 'i-chart', 'Price and the bot\'s levels'], ['data.html', 'Data', 'i-layers', 'What the bots learn from'],
    ['brainview.html', 'Brain view', 'i-pulse', 'The bot\'s brain in 3D'], ['dataroom.html', 'Data room', 'i-book', 'The research films']]);
}

BODY.money = function () {
  let h = primary('money.html', 'Open Money', 'i-money') + '<div class="banners">' + moneyBanners() + '</div>';
  const at = M && M.atlas;
  if (at && at.profit != null) {
    const pc = pct(at.profit, at.goal);
    h += '<div class="sec first"><div class="pay"><p class="p-l">Next payout: ATLAS (MFFU sim-funded)</p><p class="p-v">$250 at ' + esc(usd0(at.goal)) + '</p>' +
      '<div class="bar" role="img" aria-label="' + pc + ' percent of the way to the first payout"><i style="width:' + pc + '%"></i></div>' +
      '<p class="p-row"><span>' + esc(usd0(at.profit)) + ' of ' + esc(usd0(at.goal)) + ' (' + pc + '%)</span><b>' + esc(at.toGo > 0 ? usd0(at.toGo) + ' to go' : 'Ready to ask') + '</b></p>' +
      '<p class="p-next">MFFU shows profit as the balance: it counts from $0. MFFU sim, not cash until a payout reaches your bank.</p></div></div>';
  } else h += sec('Next payout: ATLAS', waitBox(M ? 'ATLAS has no numbers in the PC report yet.' : ''), '', 'first');
  const mo = M && M.money;
  if (!M) h += sec('Real money', waitBox());
  else if (!mo || !mo.has) h += sec('Real money', waitBox('The money file (money/truth.json) did not load yet.'));
  else {
    const kv = (k, s, v, cls) => '<li class="kv"><span class="k">' + k + '<span>' + s + '</span></span><span class="v' + (cls ? ' ' + cls : '') + '">' + esc(v == null ? WAIT : usd(v)) + '</span></li>';
    h += sec('Real money', '<ul class="list">' + kv('Paid to you', 'payouts that reached your bank', mo.paid) + kv('Costs', 'eval fees and costs, confirmed', mo.spent) +
      kv('Net cash', 'paid \u2212 costs', mo.net, tone(mo.net)) +
      (mo.drafts && mo.drafts.n ? rowLink('../ledger/', esc(plural(mo.drafts.n, 'draft expense')) + (mo.drafts.n === 1 ? ' waits' : ' wait') + ' for your yes', 'i-receipt', esc(usd(mo.drafts.total)) + ', not counted yet') : '') + '</ul>' +
      '<p class="note">From your money file' + (mo.old ? ' (older than a day and a half)' : '') + '. Your own entries (job, bills, savings) are entered by you on the Money page and stay on this phone.</p>',
    'From your money file');
  }
  h += sec('Sections', '<div class="grid2">' + [['#overview', 'Cash flow', 'i-chart'], ['#income', 'Income', 'i-arrow-up-right'], ['#spending', 'Spending', 'i-receipt'], ['#bills', 'Bills', 'i-list'],
    ['#tax', 'Tax', 'i-book'], ['#goals', 'Goals', 'i-target'], ['#freedom', 'Freedom', 'i-flag'], ['#backup', 'Your entries', 'i-shield']]
    .map((r) => '<a class="gbtn" href="money.html' + r[0] + '">' + I(r[2]) + '<span>' + r[1] + '</span></a>').join('') + '</div>');
  return h;
};

BODY.agency = function () {
  let h = primary('agency.html', 'Open Agency', 'i-agency');
  if (!AGM) return h + sec('The agency bot', waitBox(), '', 'first');
  if (!AGM.ok) return h + sec('The agency bot', waitBox(AGM.why + ' Until it runs there is nothing to show: nothing here is made up.'), '', 'first');
  const A = AGM;
  const sent = (A.stages.find((x) => x.id === 'sent') || {}).n || 0;
  h += '<div class="sec first"><div class="box"><p class="small">' + esc((A.status === 'stale' ? 'Last run ' : 'Updated ') + A.madeText + ' (' + A.ageText + ')') + '</p><p class="small muted">' +
    esc(A.area.label + '. ' + (A.money.clients ? plural(A.money.clients, 'client') + '.' : 'Pre-launch: no clients yet.') + ' Real local businesses the agency bot found; ' +
    (sent ? plural(sent, 'message') + ' sent.' : 'nothing sent yet.')) + '</p></div></div>';
  const goal = A.goal, col = A.money.collected;
  h += sec('Goal', '<div class="box"><p class="g-v">' + esc(usd0(col == null ? 0 : col)) + ' <span>of ' + esc(goal == null ? '-' : usd0(goal)) + ' a month</span></p>' +
    '<div class="bar" role="img" aria-label="' + pct(col || 0, goal) + ' percent of the goal"><i style="width:' + pct(col || 0, goal) + '%"></i></div>' +
    '<div class="stats3"><div class="st"><b>' + esc(usd0(col == null ? 0 : col)) + '</b><span>Collected</span></div><div class="st"><b>' + esc(usd0(A.money.mrr == null ? 0 : A.money.mrr)) +
    '</b><span>Care plans a month</span></div><div class="st"><b>' + esc(A.money.clients) + '</b><span>Clients</span></div></div></div>', esc(A.money.source));
  const P = A.pipeline;
  h += sec('Pipeline', '<div class="box"><p class="g-v">' + esc(P.open) + ' <span>open</span></p><p class="small muted">' + esc(plural(P.waiting, 'draft') + ' wait for your OK') + '</p>' +
    (P.setup != null ? '<p class="small">If all sign: <b>' + esc(usd0(P.setup)) + ' + ' + esc(usd0(P.monthly)) + ' a month</b></p>' : '') + '</div>');
  const top = A.top.slice(0, 4);
  if (top.length) h += sec('Best leads to call', '<ul class="list">' + top.map((l) => '<li><a class="rowb" href="agency.html"><span class="score" aria-label="Score ' + esc(l.score) + '">' + esc(l.score) + '</span>' +
    '<span class="r-tx"><span class="r-t">' + esc(l.name) + '</span><span class="r-s">' + esc([l.trade, l.town, l.siteWord].filter(Boolean).join(' \u00b7 ')) + '</span></span>' + I('i-chev-right', 'chev') + '</a></li>').join('') + '</ul>', 'from the agency bot');
  if (A.offers.length) h += sec('Offers', '<ul class="list">' + A.offers.slice(0, 3).map((o) => '<li class="offer"><div class="r-tx"><p class="r-t">' + esc(o.name) + '</p><p class="r-s">' + esc(o.pitch) + '</p></div>' +
    '<p class="o-p"><b>' + esc(usd0(o.setup)) + '</b><span>+ ' + esc(usd0(o.monthly)) + ' a month</span></p></li>').join('') + '</ul>');
  if (A.steps.length) h += sec('Next steps to the first $', '<ol class="list">' + A.steps.slice(0, 6).map((s, i) => '<li class="step' + (s.done ? ' done' : '') + '"><span class="sn">' + (i + 1) + '</span><span class="r-tx"><span class="r-t">' +
    esc(s.text) + '</span></span><span class="who">' + esc(s.who) + '</span></li>').join('') + '</ol>', esc(A.stepsDone + ' of ' + A.steps.length + ' done'));
  return h;
};

function weekStrip() {
  const now = Date.now(), has = new Set(((M && M.events) || []).map((e) => e.date)), days = [];
  for (let k = 0; k < 7; k++) {
    const d = new Date(now + k * 86400000), p = etParts(d);
    days.push({ day: p.day, wd: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][p.dow] || '', n: Number(String(p.day).slice(8, 10)) || '' });
  }
  const marked = days.filter((d) => has.has(d.day)).map((d) => d.wd);
  return '<div class="week" role="img" aria-label="' + esc('This week, ' + days[0].wd + ' ' + days[0].n + ' to ' + days[6].wd + ' ' + days[6].n + '. ' +
    (M ? (marked.length ? 'Something planned on ' + marked.join(', ') + '.' : 'Nothing planned in the next 7 days.') : 'Waiting for data.')) + '">' +
    days.map((d, i) => '<div class="day' + (i === 0 ? ' today' : '') + (has.has(d.day) ? ' has' : '') + '"><span class="dw">' + esc(d.wd) + '</span><span class="dn">' + esc(d.n) + '</span><i class="dd"></i></div>').join('') + '</div>';
}
BODY.planner = function () {
  let h = primary('planner.html', 'Open Planner', 'i-planner') +
    '<a class="second" href="today.html">' + I('i-home') + '<span>Today view: the classic Home</span>' + I('i-chev-right', 'chev') + '</a>';
  h += '<div class="sec tight">' + weekStrip() + '</div>';
  const P = priorities(), rows = [];
  for (const p of P) rows.push(rowLink(esc(p.href), esc(p.text), p.hot ? 'i-alert' : 'i-list', esc(p.due)));
  for (const t of TASKS.slice(0, 6)) rows.push(rowLink('planner.html#today', esc(t.text), 'i-check-circle', esc((t.late ? 'Overdue \u00b7 ' : '') + (t.time ? t.time + ' \u00b7 ' : '') + 'your task (Planner)')));
  const n = P.length + TASKS.length;
  h += sec('Needs you', rows.length ? '<ul class="list">' + rows.join('') + '</ul>' + (M ? '' : '<p class="note">Waiting for data for the rest.</p>') :
    M ? '<div class="box"><p class="muted">Nothing needs you right now.</p></div>' : waitBox(), M ? '<span class="' + (n ? 'amber' : '') + '">' + (n ? n + ' to do' : 'All clear') + '</span>' : '');
  const ev = (M && M.events) || [];
  h += sec('Coming up', !M ? waitBox() : ev.length ? '<ul class="list">' + ev.map((e) => '<li class="ev"><div class="ev-when"><b>' + esc(e.at || 'All day') + '</b><span>' + esc(e.dayWord) + '</span></div>' +
    '<div class="r-tx"><p class="r-t">' + esc(e.title) + '</p>' + (e.kind === 'own' ? '<span class="tag">Yours</span>' : '<span class="tag hot">High impact</span>') + '</div></li>').join('') + '</ul>' :
    '<div class="box"><p class="muted">No high-impact news and no deadlines in the next 7 days.</p></div>', 'next 7 days');
  h += sec('Plan', links([['planner.html', 'Planner', 'i-planner', 'Week, day, tasks and goals'], ['today.html', 'Today view', 'i-home', 'The classic Home: today, money, activity'],
    ['../business/plan.html#decide', 'Decide', 'i-check-circle', 'Open questions for you'], ['activity.html', 'Activity', 'i-pulse', 'Everything that happened'], ['night.html', 'Night report', 'i-moon', 'What ran overnight']]));
  return h;
};

const ASKS = ['Any trades today?', 'How close is ATLAS to payout?', 'What\'s on this week?'];
BODY.jarvis = function () {
  const sw = '<button class="sw" type="button" role="switch" aria-checked="' + S.smart + '" aria-label="Smart start" data-switch="smart"><span class="sw-t"><span class="sw-k"></span></span></button>';
  return primary('../jarvis/', 'Open JARVIS', 'i-jarvis') +
    '<form class="ask" action="../jarvis/" method="get"><input type="text" name="ask" placeholder="Ask JARVIS" aria-label="Ask JARVIS" autocomplete="off" enterkeyhint="send" maxlength="200">' +
    '<button class="send" type="submit" aria-label="Ask JARVIS">' + I('i-send') + '</button></form>' +
    '<div class="chips">' + ASKS.map((q) => '<a class="chip" href="../jarvis/?ask=' + encodeURIComponent(q) + '">' + esc(q) + '</a>').join('') + '</div>' +
    sec('Tools', links([['more.html', 'JARVIS tab', 'i-jarvis', 'Settings, tools and the rest'], ['night.html', 'Night report', 'i-moon'], ['activity.html', 'Activity', 'i-pulse'],
      ['data.html', 'Data', 'i-layers'], ['brainview.html', 'Brain view', 'i-chart'], ['dataroom.html', 'Data room', 'i-book']])) +
    sec('Settings', '<ul class="list">' +
      '<li class="set"><span class="r-ic">' + I('i-bolt') + '</span><span class="r-tx"><span class="r-t">Smart start</span><span class="r-s">Open on the card for the hour</span></span>' + sw + '</li>' +
      '<li class="set"><span class="r-ic">' + I('i-sun') + '</span><span class="r-tx"><span class="r-t">Look</span></span><span class="seg" role="group" aria-label="Look">' +
      '<button type="button" data-theme-set="light" aria-pressed="false">Light</button><button type="button" data-theme-set="dark" aria-pressed="true">Dark</button></span></li>' +
      '<li class="set"><span class="r-ic">' + I('i-trading') + '</span><span class="r-tx"><span class="r-t">NQ bot name</span></span><span class="r-v" data-bot-name>' + esc(bot()) + '</span></li></ul>');
};

/* ------------------------------------------------------------------ build */
const device = $('#device'), scroller = $('#deckscroll'), stack = $('#stack'), hhead = $('#hhead'), topbar = $('#topbar');
const deckhit = $('#deckhit'), fan = $('#fan'), sheet = $('#sheet'), sheetBack = $('#sheetBack'), chip = $('#sschip');
const S = { mode: 'home', cur: 0, busy: false, sheet: false, lockTop: 0, scene: null, from: null, chipOn: false, smart: true, touched: false, dealt: false, justDragged: false, swallow: false };
try { S.smart = localStorage.getItem(SMART_KEY) !== '0'; } catch (e) { /* private mode: on */ }

stack.innerHTML = IDS.map((id) => '<article class="card" id="c-' + id + '" data-id="' + id + '" aria-labelledby="cn-' + id + '">' +
  '<div class="band"><span class="b-ic">' + I(META[id].icon) + '<i class="dot" hidden></i></span>' +
  '<div class="b-tx"><h2 class="b-name" id="cn-' + id + '" tabindex="-1">' + META[id].name + '</h2><span class="b-sub"></span></div>' +
  (id === 'jarvis' ? '<span class="b-ask">' + I('i-mic') + 'Ask</span>' : '<span class="b-num"><span class="b-n"></span><span class="b-l"></span></span>') +
  '</div><button class="band-hit" type="button"></button><div class="cbody" id="cb-' + id + '"></div></article>').join('');
const cards = {}; IDS.forEach((id) => { cards[id] = $('#c-' + id); });

function drawBands() {
  IDS.forEach((id) => {
    const c = cards[id], b = bandOf(id);
    c.querySelector('.b-sub').textContent = b.sub;
    const n = c.querySelector('.b-n');
    if (n) { n.textContent = b.n; n.className = 'b-n' + (b.tone ? ' ' + b.tone : ''); c.querySelector('.b-l').textContent = b.l || ''; }
    const d = c.querySelector('.band .dot'), l = dotLevel(id);
    d.className = 'dot' + (l ? ' ' + l : ''); d.hidden = !l;
    c.querySelector('.band-hit').setAttribute('aria-label', 'Open ' + bandLabel(id) + (l === 'critical' ? ' Needs you now.' : ''));
  });
}
function drawBody(id) {
  const body = $('#cb-' + id); if (!body) return;
  const st = body.scrollTop, a = D.activeElement, keep = a && body.contains(a) ? { href: a.getAttribute('href'), text: a.textContent } : null;
  body.innerHTML = BODY[id]();
  body.scrollTop = st;
  if (keep) { const back = $$('a[href], button', body).find((e) => e.getAttribute('href') === keep.href && e.textContent === keep.text); if (back) back.focus({ preventScroll: true }); }
}
function drawHome() {
  const P = priorities(), n = P.length + TASKS.length, need = $('#hneed');
  need.classList.toggle('wait', !M); need.classList.toggle('clear', !!M && n === 0);
  const items = P.map((p) => p.text).concat(TASKS.map((t) => t.text));
  need.querySelector('b').textContent = !M ? 'Needs you' : n === 0 ? 'Nothing waits on you' : n === 1 ? '1 thing waits on you' : n + ' things wait on you';
  need.querySelector('.n-s').textContent = !M ? WAIT : n ? items.slice(0, 2).join(' \u00b7 ') : 'All done for now';
  need.setAttribute('aria-label', (!M ? 'Needs you: waiting for data' : need.querySelector('b').textContent) + '. Open the Planner card.');
  const al = [];
  if (M) {
    const o = M.ops || {};
    if (M.pc.state === 'down') al.push(['critical', 'i-power', M.pc.label, M.pc.sub, 'trading']);
    else if (o.level === 'bad') al.push(['critical', 'i-alert', (o.bars && o.bars.lvl === 'bad' ? o.bars.text : 'The bot needs you'), o.text, 'trading']);
    if (M.pc.state === 'trade') al.push(['good', 'i-pulse', 'A bot is in a trade', 'Live on the PC', 'trading']);
    if (M.atlas && M.atlas.toGo != null && M.atlas.toGo <= 0) al.push(['good', 'i-coins', 'Payout ready: ATLAS', 'Ask MFFU for the first $250', 'money']);
  }
  const box = $('#halerts'), html = al.map((a) => '<button class="al ' + a[0] + '" type="button" data-open="' + a[4] + '"><span class="al-ic">' + I(a[1]) + '</span><span class="al-tx"><span class="al-t">' +
    esc(a[2]) + '</span><span class="al-s">' + esc(a[3]) + '</span></span>' + I('i-chev-right', 'chev') + '</button>').join('');
  if (box.innerHTML !== html) box.innerHTML = html;
}
function hdr() {
  const d = new Date(), h = d.getHours();
  $('#hgreet').textContent = h < 5 ? 'Good evening' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
  try { $('#hdate').textContent = new Intl.DateTimeFormat('en-US', { weekday: 'long', month: 'long', day: 'numeric' }).format(d); } catch (e) { /* no date line */ }
}
function render(only) {
  hdr(); drawBands(); drawHome();
  (only || IDS.filter((id) => id !== 'jarvis')).forEach(drawBody);
  if (S.mode === 'open') chrome();
  if (fan.classList.contains('show')) buildFan();
  if (S.sheet) fillSheet();
  setInert();
}

/* ------------------------------------------------------------------ geometry: where each card sits at Home and when one is open */
const STEP = 80, BAND = 76, BAR = 52, PILLROW = 48, DUR = 340;
const RM = () => { try { return W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const later = (fn, ms) => setTimeout(fn, ms);
const flush = (el) => void el.offsetWidth;
const lerp = (a, b, p) => a + (b - a) * p;
let G = null;
function geo() {
  const H = device.clientHeight, Wd = device.clientWidth;
  const sT = $('#probeTop').offsetHeight, hG = $('#probeGap').offsetHeight;
  const top = sT + BAR + PILLROW + 6;                // under the top bar and the bot light
  const y2 = H - Math.max(hG, 14) - BAND - 10;       // the next card waits here, its edge in full
  const y3 = H - 12;                                 // the card after it shows only its rim
  const hc = Math.max(300, y2 - 10 - top);
  return { H, W: Wd, top, y2, y3, hc };
}
function setGeo() { G = geo(); device.style.setProperty('--hc', G.hc + 'px'); device.style.setProperty('--deckh', (G.H - G.y2) + 'px'); }
const stackTop = () => stack.getBoundingClientRect().top - device.getBoundingClientRect().top;
function target(mode, cur) {
  const L = {};
  if (mode === 'home') { IDS.forEach((id, i) => { L[id] = { x: 0, y: i * STEP, r: 0, s: 1, z: i + 1, body: i === N - 1 }; }); return L; }
  const st = stackTop();
  for (let k = 0; k < N; k++) {
    const id = IDS[(cur + k) % N];
    if (k === 0) L[id] = { x: 0, y: G.top - st, r: 0, s: 1, z: 10, body: true };
    else if (k === 1) L[id] = { x: 0, y: G.y2 - st, r: 0, s: 1, z: 8, body: false };
    else if (k === 2) L[id] = { x: 0, y: G.y3 - st, r: 0, s: 1, z: 9, body: false };
    else L[id] = { x: 0, y: G.H + 40 - st, r: 0, s: 1, z: k === 3 ? 3 : 2, body: false };
  }
  return L;
}
const pos = {};
function put(id, p, ms, ease) {
  const c = cards[id];
  c.style.transition = ms && !RM() ? 'transform ' + ms + 'ms ' + (ease || 'var(--ease)') : 'none';
  c.style.zIndex = p.z;
  c.style.transform = 'translate3d(' + p.x.toFixed(2) + 'px,' + p.y.toFixed(2) + 'px,0) rotate(' + (p.r || 0).toFixed(3) + 'deg) scale(' + (p.s || 1) + ')';
  c.classList.toggle('show-body', !!p.body);
  pos[id] = p;
}
const putAll = (L, ms) => IDS.forEach((id) => put(id, L[id], ms));
let Dg = null;
function relayout() { if (!S.busy && !Dg) putAll(target(S.mode, S.cur), 0); }

/* who can be reached right now */
function setInert() {
  IDS.forEach((id, i) => {
    const c = cards[id], body = c.querySelector('.cbody'), isCur = S.mode === 'open' && i === S.cur;
    body.inert = !isCur;
    if (isCur) body.removeAttribute('aria-hidden'); else body.setAttribute('aria-hidden', 'true');
    c.inert = S.mode === 'open' && !isCur;
    if (isCur) c.setAttribute('aria-current', 'true'); else c.removeAttribute('aria-current');
  });
  hhead.inert = S.mode === 'open';
}
function chrome() {
  $$('#dots i').forEach((d, i) => d.classList.toggle('on', S.mode === 'open' && i === S.cur));
  const nx = IDS[(S.cur + 1) % N];
  deckhit.setAttribute('aria-label', 'Next card: ' + bandLabel(nx) + ' Hold and slide up to pick any card.');
  $('#homebtn').setAttribute('aria-label', S.mode === 'open' ? 'Home: all cards' : 'Olympus: back to the top of the deck');
  sync();
}
function say(t) { const l = $('#live'); l.textContent = ''; later(() => { l.textContent = t; }, 30); }
let queued = null;
function settle() { S.busy = false; if (queued) { const q = queued; queued = null; q(); } }

/* ------------------------------------------------------------------ the moves */
function open(i, how, cb) {
  if (i < 0) return;
  if (S.mode === 'open') { flip(i, null, false, cb); return; }
  if (S.busy) { queued = () => open(i, how, cb); return; }
  const id = IDS[i];
  S.mode = 'open'; S.cur = i; S.lockTop = scroller.scrollTop;
  device.classList.add('is-open');
  const L = target('open', i);
  const fin = () => { setInert(); chrome(); say(META[id].long + ', card ' + (i + 1) + ' of ' + N + '.'); cards[id].querySelector('.b-name').focus({ preventScroll: true }); if (cb) cb(); };
  if (how === 'instant' || RM()) { putAll(L, 0); fin(); return; }
  S.busy = true;
  const ms = how === 'deal' ? 480 : DUR;
  putAll(Object.assign({}, L, { [id]: Object.assign({}, L[id], { z: 20 }) }), ms);
  later(() => { put(id, L[id], 0); fin(); settle(); }, ms + 20);
}
function toHome(how) {
  if (S.mode === 'home') return;
  if (S.busy) { queued = () => toHome(how); return; }
  const from = IDS[S.cur];
  S.mode = 'home';
  hideChip();
  device.classList.remove('is-open');
  const fin = () => { setInert(); chrome(); cards[from].querySelector('.band-hit').focus({ preventScroll: true }); say('Home: all five cards.'); };
  if (how === 'instant' || RM()) { putAll(target('home'), 0); fin(); return; }
  S.busy = true;
  putAll(target('home'), DUR);
  later(() => { fin(); settle(); }, DUR + 20);
}
/* open to open: next (the waiting card rises), prev (the card before slides back in from the left) or a jump */
function flip(j, kind, dragged, cb) {
  if (j === S.cur) { if (cb) cb(); return; }
  if (S.busy) { queued = () => flip(j, kind, dragged, cb); return; }
  const old = S.cur, oldId = IDS[old], newId = IDS[j], k = (j - old + N) % N;
  kind = kind || (k === 1 ? 'next' : k === N - 1 ? 'prev' : 'jump');
  const L = target('open', j), F = target('open', j);
  S.cur = j;
  if (!cb) hideChip();
  const fin = () => { setInert(); chrome(); say(META[newId].long + ', card ' + (j + 1) + ' of ' + N + '.'); cards[newId].querySelector('.b-name').focus({ preventScroll: true }); if (cb) cb(); };
  if (RM()) { putAll(F, 0); fin(); return; }
  S.busy = true;
  if (kind === 'prev') {
    if (!dragged) { put(newId, { x: -(G.W + 30), y: F[newId].y, r: 0, s: 1, z: 20, body: true }, 0); flush(cards[newId]); }
    L[newId] = Object.assign({}, F[newId], { z: 20 });
  } else {
    const oldK = (old - j + N) % N;
    if (oldK >= 3) L[oldId] = { x: -(G.W + 60), y: G.top - stackTop(), r: -5, s: 1, z: 15, body: true, park: true };
    L[newId] = Object.assign({}, F[newId], { z: 12 });
  }
  putAll(L, DUR);
  later(() => { IDS.forEach((id) => { if (pos[id].park || pos[id].z !== F[id].z) put(id, F[id], 0); }); fin(); settle(); }, DUR + 30);
}
const nextCard = () => flip((S.cur + 1) % N, 'next');
const prevCard = () => flip((S.cur + N - 1) % N, 'prev');
function go(v) {
  if (v === 'home') { toHome(); return; }
  const i = IDS.indexOf(v); if (i < 0) return;
  if (S.mode === 'home') open(i, 'tap'); else flip(i);
}

/* ------------------------------------------------------------------ swipe: the card follows the finger */
device.addEventListener('pointerdown', (e) => {
  if (S.mode !== 'open' || S.busy || S.sheet) return;
  const c = cards[IDS[S.cur]];
  if (!c.contains(e.target) || e.target.closest('input,textarea,select')) return;
  if (e.pointerType === 'mouse' && e.button !== 0) return;
  const t = performance.now();
  Dg = { id: e.pointerId, x0: e.clientX, y0: e.clientY, dx: 0, on: false, dir: 0, lx: e.clientX, lt: t, v: 0 };
});
device.addEventListener('pointermove', (e) => {
  if (!Dg || e.pointerId !== Dg.id) return;
  const dx = e.clientX - Dg.x0, dy = e.clientY - Dg.y0;
  if (!Dg.on) {
    if (Math.abs(dy) > 10 && Math.abs(dy) > Math.abs(dx)) { Dg = null; return; }
    if (Math.abs(dx) < 10) return;
    Dg.on = true; Dg.dir = dx < 0 ? -1 : 1;
    try { device.setPointerCapture(e.pointerId); } catch (err) { /* older browsers */ }
    device.classList.add('dragging');
    if (Dg.dir > 0) put(IDS[(S.cur + N - 1) % N], { x: -(G.W + 30), y: G.top - stackTop(), r: 0, s: 1, z: 20, body: true }, 0);
  }
  const now = performance.now();
  Dg.v = (e.clientX - Dg.lx) / Math.max(1, now - Dg.lt); Dg.lx = e.clientX; Dg.lt = now; Dg.dx = dx;
  drag(dx);
  e.preventDefault();
}, { passive: false });
function drag(dx) {
  const st = stackTop(), Wd = G.W, c = S.cur;
  const cur = IDS[c], nx = IDS[(c + 1) % N], th = IDS[(c + 2) % N], fo = IDS[(c + 3) % N], pv = IDS[(c + N - 1) % N];
  if (Dg.dir < 0) {
    const d = Math.min(0, dx), p = Math.min(1, -d / (Wd * 0.8));
    put(cur, { x: d, y: G.top - st, r: d / Wd * 5, s: 1, z: 15, body: true }, 0);
    put(nx, { x: 0, y: lerp(G.y2, G.top, p) - st, r: 0, s: 1, z: 12, body: p > 0.2 }, 0);
    put(th, { x: 0, y: lerp(G.y3, G.y2, p) - st, r: 0, s: 1, z: 8, body: false }, 0);
    put(fo, { x: 0, y: lerp(G.H + 40, G.y3, p) - st, r: 0, s: 1, z: 9, body: false }, 0);
  } else {
    const d = Math.max(0, dx), p = Math.min(1, d / (Wd * 0.8));
    put(pv, { x: -(Wd + 30) + d * 1.1, y: G.top - st, r: 0, s: 1, z: 20, body: true }, 0);
    put(cur, { x: 0, y: G.top - st + 24 * p, r: 0, s: 1 - 0.03 * p, z: 10, body: true }, 0);
  }
}
function release(e, cancel) {
  if (!Dg || (e && e.pointerId !== Dg.id)) return;
  const was = Dg; Dg = null;
  device.classList.remove('dragging');
  if (!was.on) return;
  S.justDragged = true; later(() => { S.justDragged = false; }, 60);
  const d = was.dir < 0 ? Math.min(0, was.dx) : Math.max(0, was.dx);
  const fast = Math.abs(was.v) > 0.45 && Math.sign(was.v) === was.dir;
  if (!cancel && (Math.abs(d) > G.W * 0.28 || fast)) { flip((S.cur + (was.dir < 0 ? 1 : N - 1)) % N, was.dir < 0 ? 'next' : 'prev', true); return; }
  S.busy = true;
  const L = target('open', S.cur), pv = IDS[(S.cur + N - 1) % N];
  if (was.dir > 0) L[pv] = { x: -(G.W + 30), y: G.top - stackTop(), r: 0, s: 1, z: 20, body: true, park: true };
  putAll(L, 260);
  later(() => { const F = target('open', S.cur); IDS.forEach((id) => { if (pos[id].park) put(id, F[id], 0); }); settle(); }, 290);
}
device.addEventListener('pointerup', (e) => release(e, false));
device.addEventListener('pointercancel', (e) => release(e, true));
device.addEventListener('click', (e) => { if (S.justDragged) { e.preventDefault(); e.stopPropagation(); } }, true);

/* ------------------------------------------------------------------ the deck at the bottom: tap = next card, hold or slide up = any card */
let H2 = null, hot = -1;
function buildFan() {
  $('#fanList').innerHTML = '<p class="fan-h">Slide to a card and let go</p>' + IDS.map((id, i) => {
    const b = bandOf(id), d = dotLevel(id);
    return '<div class="fan-row" data-i="' + i + '"><span class="b-ic">' + I(META[id].icon) + (d ? '<i class="dot ' + d + '"></i>' : '') + '</span>' +
      '<span class="f-n">' + META[id].name + '</span>' + (S.mode === 'open' && i === S.cur ? '<span class="here">Open now</span>' : '') +
      '<span class="f-s">' + esc(b.n && b.n !== '-' ? b.n + (b.l ? ' ' + b.l : '') : '') + '</span></div>';
  }).join('');
}
function openFan() { if (!H2 || H2.fan) return; H2.fan = true; buildFan(); fan.hidden = false; flush(fan); fan.classList.add('show'); hot = -1; }
function closeFan() { fan.classList.remove('show'); later(() => { if (!fan.classList.contains('show')) fan.hidden = true; }, 240); }
function hotAt(y) {
  hot = -1;
  $$('.fan-row', fan).forEach((r) => { const b = r.getBoundingClientRect(), on = y >= b.top - 4 && y <= b.bottom + 4; r.classList.toggle('hot', on); if (on) hot = +r.dataset.i; });
}
deckhit.addEventListener('pointerdown', (e) => {
  if (S.mode !== 'open' || S.busy) return;
  H2 = { id: e.pointerId, x0: e.clientX, y0: e.clientY, fan: false };
  try { deckhit.setPointerCapture(e.pointerId); } catch (err) { /* */ }
  H2.timer = later(openFan, 320);
});
deckhit.addEventListener('pointermove', (e) => {
  if (!H2 || e.pointerId !== H2.id) return;
  if (!H2.fan && e.clientY - H2.y0 < -14) openFan();
  if (H2.fan) hotAt(e.clientY);
});
function deckUp(e, cancel) {
  if (!H2 || e.pointerId !== H2.id) return;
  clearTimeout(H2.timer);
  const h = H2; H2 = null;
  if (!h.fan) return;
  S.swallow = true; later(() => { S.swallow = false; }, 80);
  const pick = cancel ? -1 : hot;
  closeFan();
  if (pick >= 0 && pick !== S.cur) flip(pick, 'jump');
}
deckhit.addEventListener('pointerup', (e) => deckUp(e, false));
deckhit.addEventListener('pointercancel', (e) => deckUp(e, true));
deckhit.addEventListener('contextmenu', (e) => e.preventDefault());

/* ------------------------------------------------------------------ smart start: deal the right card */
const SCENES = {
  botdown: { card: 'trading', chip: 'Bot needs you', why: 'the bot or its PC needs you' },
  trade: { card: 'trading', chip: 'Trade open', why: 'a bot is in a trade' },
  payout: { card: 'money', chip: 'Payout ready', why: 'the ATLAS payout is ready to ask for' },
  london: { card: 'trading', chip: 'London window', why: 'the London window is open (2 to 5 AM)' },
  morning: { card: 'planner', chip: 'Morning plan', why: 'it is morning: today\'s plan and news come first' },
  session: { card: 'trading', chip: 'NY session open', why: 'the New York session is open (9:30 AM to 4 PM)' },
  close: { card: 'trading', chip: 'Today\'s result', why: 'the session is over: today\'s result comes first' },
  evening: { card: 'planner', chip: 'Plan for tomorrow', why: 'it is evening: tomorrow\'s plan comes first' },
  weekend: { card: 'planner', chip: 'Market closed', why: 'it is the weekend: the week\'s plan comes first' },
};
const RULES = [
  ['botdown', 'The bot or its PC needs you', 'Bot down, PC silent, NinjaTrader closed or bars stale'],
  ['trade', 'A trade is open', 'Opens on Trading'],
  ['payout', 'A payout is ready', 'Until you ask for it'],
  ['weekend', 'Friday 5 PM to Sunday 8 PM', 'Market closed: plan the week'],
  ['london', '2 to 5 AM', 'London window'],
  ['morning', '5 to 9:30 AM', 'Before New York opens'],
  ['session', '9:30 AM to 4 PM', 'New York session'],
  ['close', '4 to 8 PM', 'After the close: today\'s result'],
  ['evening', '8 PM to 2 AM', 'Plan for tomorrow'],
];
function alertScene(m) {
  if (!m) return null;
  if (m.pc.state === 'down' || (m.ops && m.ops.level === 'bad')) return 'botdown';
  if (m.pc.state === 'trade') return 'trade';
  if (m.atlas && m.atlas.toGo != null && m.atlas.toGo <= 0) return 'payout';
  return null;
}
function clockScene(t) {
  const mm = t.h * 60 + t.m;
  if ((t.dow === 5 && mm >= 1020) || t.dow === 6 || (t.dow === 0 && mm < 1200)) return 'weekend';
  if (mm >= 120 && mm < 300) return 'london';
  if (mm >= 300 && mm < 570) return 'morning';
  if (mm >= 570 && mm < 960) return 'session';
  if (mm >= 960 && mm < 1200) return 'close';
  return 'evening';
}
const pickScene = (m, t) => alertScene(m) || clockScene(t || etParts(new Date()));
function showChip() {
  if (!S.scene) return;
  chip.querySelector('span').textContent = SCENES[S.scene].chip;
  chip.setAttribute('aria-label', 'Smart start opened ' + META[SCENES[S.scene].card].long + ' because ' + SCENES[S.scene].why + '. Show the rules.');
  chip.classList.add('on'); flush(chip); chip.classList.add('show'); S.chipOn = true;
}
function hideChip() { if (!S.chipOn) return; S.chipOn = false; chip.classList.remove('show'); later(() => { if (!S.chipOn) chip.classList.remove('on'); }, 260); }
function deal(sc, from) {
  if (!SCENES[sc]) return;
  S.scene = sc; S.from = from; S.dealt = true;
  const i = IDS.indexOf(SCENES[sc].card);
  if (S.mode === 'open') { if (i === S.cur) showChip(); else flip(i, null, false, showChip); }
  else open(i, 'deal', showChip);
}
function fillSheet() {
  const sc = S.scene || pickScene(M), def = SCENES[sc], t = etParts(new Date()), card = '<b>' + META[def.card].name + '</b>';
  const lead = S.scene ? 'It opened ' + card + ' because ' + esc(def.why) + '.' : (S.smart ? 'Right now (' + esc(t.label) + ' New York time) it would open ' + card + ' because ' + esc(def.why) + '.' : 'Smart start is off: Home opens on the whole deck. Right now it would pick ' + card + '.');
  $('#sheetLead').innerHTML = 'Home opens on the card that matters right now. ' + lead + ' Swipe or hold the deck to go anywhere else.';
  $('#rules').innerHTML = RULES.map((r) => '<li' + (r[0] === sc ? ' class="now"' : '') + '><span class="ru-w">' + esc(r[1]) + '<span>' + esc(r[2]) + '</span></span>' +
    (r[0] === sc ? '<span class="now-tag">Picked</span>' : '') + '<span class="ru-c">' + META[SCENES[r[0]].card].name + '</span></li>').join('');
  sync();
}
let back = null;
function openSheet() {
  if (S.sheet) return;
  fillSheet(); back = D.activeElement; S.sheet = true;
  sheet.hidden = false; sheetBack.hidden = false; flush(sheet);
  sheet.classList.add('show'); sheetBack.classList.add('show');
  scroller.inert = true; topbar.inert = true; deckhit.inert = true;
  const bl = $('[data-botlight]'); if (bl) bl.inert = true;
  later(() => $('#sheetX').focus({ preventScroll: true }), 80);
}
function closeSheet(keepFocus) {
  if (!S.sheet) return;
  S.sheet = false;
  sheet.classList.remove('show'); sheetBack.classList.remove('show');
  later(() => { if (!S.sheet) { sheet.hidden = true; sheetBack.hidden = true; } }, 340);
  scroller.inert = false; topbar.inert = false; deckhit.inert = false;
  const bl = $('[data-botlight]'); if (bl) bl.inert = false;
  setInert();
  if (!keepFocus && back && back.focus) back.focus({ preventScroll: true });
}
function setSmart(on) {
  S.smart = !!on;
  try { localStorage.setItem(SMART_KEY, on ? '1' : '0'); } catch (e) { /* private mode: this visit only */ }
  sync(); say(on ? 'Smart start on: Home opens on the card for the hour.' : 'Smart start off: Home opens on the whole deck.');
}
function sync() {
  const dark = D.documentElement.getAttribute('data-scheme') !== 'light';
  $$('[data-theme-set]').forEach((b) => b.setAttribute('aria-pressed', String((b.dataset.themeSet === 'dark') === dark)));
  $$('[data-switch="smart"]').forEach((b) => b.setAttribute('aria-checked', String(S.smart)));
}

/* ------------------------------------------------------------------ taps and keys */
device.addEventListener('click', (e) => {
  const t = e.target;
  if (t.closest('#deckhit')) { if (!S.swallow && S.mode === 'open') nextCard(); return; }
  const hit = t.closest('.band-hit'); if (hit) { open(IDS.indexOf(hit.closest('.card').dataset.id), 'tap'); return; }
  if (t.closest('#homebtn')) { if (S.mode === 'open') toHome(); else scroller.scrollTo({ top: 0, behavior: RM() ? 'auto' : 'smooth' }); return; }
  if (t.closest('#sschip') || t.closest('#hss')) { openSheet(); return; }
  if (t.closest('#sheetX') || t === sheetBack) { closeSheet(); return; }
  const op = t.closest('[data-open]'); if (op) { go(op.dataset.open); return; }
  const th = t.closest('[data-theme-set]'); if (th) { if (W.OlyTheme) W.OlyTheme.set(th.dataset.themeSet); sync(); return; }
  const sw = t.closest('[data-switch="smart"]'); if (sw) { setSmart(!S.smart); }
});
D.addEventListener('keydown', (e) => {
  if (S.sheet) { if (e.key === 'Escape') { e.preventDefault(); closeSheet(); } return; }
  if (D.querySelector('.bl-veil:not([hidden])')) return;          // the bot light's own sheet is open
  if (e.target.closest && e.target.closest('input,textarea,select')) return;
  if (S.mode !== 'open') return;
  if (e.key === 'ArrowRight') { e.preventDefault(); nextCard(); }
  else if (e.key === 'ArrowLeft') { e.preventDefault(); prevCard(); }
  else if (e.key === 'Escape') { e.preventDefault(); toHome(); }
});
scroller.addEventListener('scroll', () => { if (S.mode === 'open' && scroller.scrollTop !== S.lockTop) scroller.scrollTop = S.lockTop; });
['pointerdown', 'keydown', 'wheel', 'touchstart'].forEach((ev) => W.addEventListener(ev, (e) => { if (e.isTrusted) S.touched = true; }, { capture: true, passive: true }));
new MutationObserver(sync).observe(D.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });

/* ------------------------------------------------------------------ data */
function onData(m) {
  if (!m || typeof m !== 'object' || !m.pc) return;
  M = m; TASKS = plannerTasks();
  render();
  if (S.smart && S.dealt && !S.touched && !S.sheet && S.from !== 'link') {   // a bot alert that arrives after the deal still wins, until you touch the screen
    const sc = alertScene(M);
    if (sc && sc !== S.scene) deal(sc, 'data');
  }
}
W.addEventListener('ren:data', (e) => onData(e.detail));
W.addEventListener('storage', (e) => { if (e.key === 'ren.planner.tasks') { TASKS = plannerTasks(); render(['planner']); } });
let agT = 0;
async function loadAgency() {
  agT = Date.now();
  let doc = null, failed = false;
  try {
    const c = typeof AbortController === 'function' ? new AbortController() : null, tm = c ? setTimeout(() => c.abort(), 12000) : 0;
    const r = await fetch('agency_bot.json?t=' + Math.floor(Date.now() / 600000), { cache: 'no-cache', ...(c ? { signal: c.signal } : {}) });
    clearTimeout(tm);
    doc = r.ok ? await r.json() : null;
  } catch (e) { failed = true; }
  try { AGM = failed ? { ok: false, why: 'The agency bot\'s file did not load (no connection?).' } : AG.buildModel(doc); } catch (e) { AGM = { ok: false, why: 'The agency bot\'s file could not be read.' }; }
  drawBands(); drawBody('agency'); setInert();
}
D.addEventListener('visibilitychange', () => {
  if (D.hidden) return;
  TASKS = plannerTasks(); render();
  if (Date.now() - agT > 10 * 60 * 1000) loadAgency();
});

/* ------------------------------------------------------------------ start */
hdr(); setGeo();
render(); drawBody('jarvis');
putAll(target('home'), 0); setInert(); chrome();
W.addEventListener('resize', () => { setGeo(); relayout(); });
if (W.ResizeObserver) new ResizeObserver(() => { if (S.mode === 'open') relayout(); }).observe(hhead);
if (D.fonts && D.fonts.ready) D.fonts.ready.then(() => relayout());
try { const m0 = REN().last && REN().last.m; if (m0) onData(m0); } catch (e) { /* the first 'ren:data' draws it */ }
loadAgency();

function launch() {
  const want = new URLSearchParams(location.search).get('card');
  if (want && IDS.includes(want)) { S.dealt = true; S.from = 'link'; open(IDS.indexOf(want), 'instant'); return; }
  if (!S.smart) return;
  let fired = false, ran = false;
  const run = () => { if (ran) return; ran = true; if (S.touched || S.mode !== 'home') { S.dealt = true; return; } deal(pickScene(M), M ? 'clock' : 'clock-nodata'); };
  const afterFilm = () => {                         // the opening film plays over Home first; the deal comes after it
    const H = D.documentElement;
    if (!H.classList.contains('forge-on')) { later(run, 250); return; }
    const mo = new MutationObserver(() => { if (!H.classList.contains('forge-on')) { mo.disconnect(); later(run, 250); } });
    mo.observe(H, { attributes: true, attributeFilter: ['class'] });
    later(() => { mo.disconnect(); run(); }, 9500);
  };
  const fire = () => { if (fired) return; fired = true; afterFilm(); };
  if (M) fire(); else { W.addEventListener('ren:data', fire, { once: true }); later(fire, 1200); }   // up to 1.2 s for the data, so an alert can win
}
launch();

W.DECK = {
  ready: () => !!M,
  state: () => ({ mode: S.mode, cur: IDS[S.cur], scene: S.scene, from: S.from, smart: S.smart, busy: S.busy, chip: S.chipOn ? chip.textContent.trim() : '' }),
  go: (v) => { closeSheet(true); go(v); },
  home: () => { closeSheet(true); toHome(); },
  pick: (t) => pickScene(M, t),
  agency: () => AGM,
};
