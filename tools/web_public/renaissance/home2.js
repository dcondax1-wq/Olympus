/* Olympus Home (day-home8 2026-12-10: the owner's design "8 · Today's timeline", gray theme with a mountain; before: OBSIDIAN 2.0, PROJECT
 * ASCEND 2026-12-09). The first screen (banner, today's $, the ET day as a timeline, the accounts, Needs you) is home8.js; this file draws
 * the sections below it (money center, simulated profit, bot health, waiting on you, today, coming up, Mercury, recommendations, wins,
 * activity). Reads only: the live model from ren-live.js ('ren:data'), the activity feeds (actcore.js) and the owner's own entries
 * (fincore.js, this phone's localStorage). Writes text only. Nothing here is a made-up number: a part with no data says what is missing.
 * Simulated (MFFU sim / eval) $ are labeled and never counted as money. */
import * as F from './fincore.js?v=1';
import * as A from './actcore.js?v=5';
import { el, row, list, monthBars, legend, hbars, C } from './ob2ui.js?v=5';
import * as AG from './agencybotcore.js?v=1';
import * as TOP from './home8.js?v=9';
import { marketOf, SHUT, HALTS } from './nqline.js?v=5';   // the CME closed days + early closes, the same list Trading reads

C.out = '#8f97a3';   /* the gray look (owner 2026-12-10): business costs in cool gray beside the emerald money in (this page only) */
const $ = (id) => document.getElementById(id);
const E = F.load();
let M = null, SRC = null, ITEMS = [], AGM = null, WK = [];
const now = () => Date.now() / 1000;
/* '2026-12-28' -> 'Mon Dec 28' */
const dayW = (ymd) => { const d = new Date(ymd + 'T12:00:00Z'); return isFinite(d) ? d.toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }).replace(',', '') : String(ymd); };
const cut = (s, n) => { s = String(s || ''); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };
/* the planner's one task list (PROJECT MOMENTUM): today = open, not someday / waiting, due today or earlier, on Today, or the first planner's undated items */
const plannerTasks = () => {
  try {
    const t = JSON.parse(localStorage.getItem('ren.planner.tasks') || '[]'), d = new Date(), day = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    if (!Array.isArray(t)) return [];
    return t.filter((x) => x && x.text && !x.done && x.status !== 'someday' && x.status !== 'waiting' && x.status !== 'inbox' && (x.due ? x.due <= day : x.status == null || x.status === 'today' || x.top === day))
      .map((x) => ({ ...x, late: !!x.due && x.due < day })).sort((a, b) => (b.late - a.late) || ((a.prio || 4) - (b.prio || 4)) || String(a.time || '99').localeCompare(String(b.time || '99')));
  } catch (e) { return []; }
};
function money() {
  const T = M && M.src ? M.src.money : null, ov = F.overview(T, E, now()), R = ov.repo;
  const entBizIn = E.income.filter((i) => F.BIZ_SOURCES.includes(i.src)).reduce((a, i) => a + i.usd, 0);
  const paid = ov.paid, inv = ov.invested, net = (paid || 0) + entBizIn - inv.total;
  $('mPaid').textContent = R.has ? F.money(paid || 0) : F.money(null);
  $('mInv').textContent = R.has ? F.money(inv.total) : '—';
  $('mInvN').textContent = `${F.money(inv.fees || 0)} eval fees${inv.entered ? ` + ${F.money(inv.entered)} entered by you` : ''} · ${ov.recurring.biz ? `subscriptions ${F.money(ov.recurring.biz)}/mo` : 'no subscriptions entered'}`;
  const nb = $('mNet'); nb.textContent = '';
  if (R.has) { if (net < -0.5) nb.appendChild(el('i', 'mk neg')); nb.appendChild(document.createTextNode(F.money(net))); } else nb.textContent = '—';
  $('mNetN').textContent = entBizIn ? 'paid + entered revenue − costs' : 'paid − costs, so far';
  $('mOps').textContent = R.has ? F.money(inv.drafts || 0) : '—';
  $('mOpsN').textContent = inv.nDrafts ? `${inv.nDrafts} draft eval fee${inv.nDrafts === 1 ? '' : 's'}, not in any total until you confirm` : 'nothing waiting';
  $('mAsof').textContent = R.asof ? `money file of ${dayW(R.asof.slice(0, 10))}` : 'money file not loaded';
  /* the chart: real money in vs business costs, drafts hatched (never in a total) */
  const six = ov.months.slice(-6), yr = (ym) => ym.slice(0, 4);
  const rows = six.map((m) => ({ label: m.label, inn: m.allIn, out: m.bizCost, draft: m.draft,
    tip: [`${m.label} ${yr(m.ym)}${m.partial ? ' (so far)' : ''}`, `Money in: ${F.money(m.allIn)}`, `Business costs: ${F.money(m.bizCost)}`, ...(m.draft ? [`Waiting for your yes: ${F.money(m.draft)}`] : [])] }));
  monthBars($('mChart'), rows, { id: 'h', label: 'Last 6 months: real money in and business costs' });
  legend($('mLegend'), [['#4aa85f', 'Money in (real)'], [C.out, 'Business costs'], ['hatch', 'Waiting for your yes']]);
  const tb = $('mChartT'); tb.textContent = ''; const hr = el('tr'); ['Month', 'Money in', 'Business costs', 'Waiting'].forEach((h) => hr.appendChild(el('th', '', h))); tb.appendChild(hr);
  six.forEach((m) => { const r = el('tr'); [m.label, F.money(m.allIn), F.money(m.bizCost), F.money(m.draft)].forEach((v) => r.appendChild(el('td', '', v))); tb.appendChild(r); });
  const at = M && M.atlas; if (at && at.profit != null) { $('mAtlas').textContent = at.toGo > 0 ? `${F.money(Math.round(at.toGo))} to go` : 'ready to ask'; $('mAtlasBar').style.width = Math.max(0, Math.min(100, Math.round(at.profit / at.goal * 100))) + '%'; }
  else $('mAtlas').textContent = 'waiting for the PC';
  /* simulated: its own box */
  const S = R.sim;
  $('sTot').textContent = S && S.total != null ? F.money(S.total, true) : 'waiting for data';
  if (S) hbars($('sBars'), S.items.map((i) => ({ name: `${i.name}${i.stage === 'funded' ? ' (sim-funded, from $0)' : ' (eval)'}`, v: i.profit, text: F.money(Math.round(i.profit), true) })));
  if (S) [...$('sBars').children].forEach((r, k) => r.classList.toggle('loss', S.items[k] && S.items[k].profit < 0));   /* a loss never wears the profit colour */
  return { ov, paid, inv, entBizIn };
}

function draw() {
  const t = now(); money();
  ITEMS = SRC || M ? A.build(SRC || {}, M || {}, t) : [];
  try { TOP.draw(M, ITEMS); } catch (e) { /* the first screen keeps what it shows */ }
  if (!M) return;
  const R = window.REN || {}, P = R.priorities ? R.priorities(M) : [];
  const hl = $('hHead'); if (hl) hl.hidden = M.pc.state !== 'down' || M.pc.planned;   /* the one-line fix, only when the bot is down (night-d-intro) */
  const paused = String((M.ops && M.ops.armed && M.ops.armed.paused) || '').replace(',', '');   /* the owner's pause: nothing 'trades through' the news then */
  /* briefing */
  list($('hBrief'), (R.brief ? R.brief(M) : []).slice(0, 3), (b) => row({ dept: b.tone === 'warn' ? 'home' : b.tone === 'good' ? 'planner' : 'nq', title: b.t.replace(/\bFOMC\b/g, 'Fed'), sub: (paused || M.pc.planned || M.pc.state === 'down') && /trade through/.test(b.s) ? 'Big news · prices can jump' : b.s }), 'Waiting for the PC report.');
  /* bot health */
  const bots = [{ dept: 'nq', status: M.pc.state === 'down' && !M.pc.planned ? 'problem' : '', title: M.pc.label, sub: M.pc.sub + (M.pc.heardT ? ` at ${R.et ? R.et(M.pc.heardT).hm : ''} ET` : ''), href: 'trading.html' }];
  M.accounts.slice(0, 3).forEach((a) => bots.push({ dept: 'nq', title: a.bot === 'lit' ? a.name.replace(/^Zlarior/, (window.OLYMPUS_NAMES || {}).bot || 'Zlarior') : a.name,
    sub: `${a.toGo != null ? F.money(Math.round(a.toGo)) + ' ' + a.goalWord : ''}${a.room != null ? ` · ${F.money(Math.round(a.room))} drawdown room` : ''}`, right: a.today != null ? `${F.money(a.today, true)} today` : '', href: 'mffu.html' }));
  if (M.accounts.length > 3) bots.push({ dept: 'nq', title: `+ ${M.accounts.length - 3} more accounts`, sub: 'All in the MFFU center', href: 'mffu.html' });
  for (const u of ((SRC && SRC.updates && SRC.updates.items) || []).filter((x) => x && x.lvl === 'warn' && !/^(watch|feed:)/.test(String(x.k)))) bots.push({ dept: 'nq', status: 'problem', title: cut(u.txt, 90), sub: "Claude's watch", href: '../nq/pchealth.html' });
  list($('hBots'), bots.slice(0, 6), row, 'No PC report yet.');
  /* waiting on you */
  list($('hDecide'), P, (p) => row({ dept: p.hot ? 'home' : 'jarvis', status: p.hot ? 'problem' : '', title: p.text, right: p.due, href: p.href }), 'Nothing is waiting on you.');
  /* today: planner tasks + today's events + bills due today (entered by you) */
  const tasks = plannerTasks(), todayEv = M.events.filter((e) => e.dayWord === 'Today'), bills = F.upcoming(E, t, 0);
  const today = [...todayEv.map((e) => ({ dept: 'planner', title: e.title, sub: `${e.at} ET${e.kind === 'own' ? '' : ' · high-impact news'}`, href: 'planner.html' })),
    ...bills.map((b) => ({ dept: 'home', title: `${b.label} due`, sub: `${F.money(b.usd)} · ${b.kind} · entered by you`, href: 'money.html#bills' })),
    ...tasks.slice(0, 4).map((x) => ({ dept: 'planner', status: x.late ? 'problem' : '', title: x.text, sub: `${x.late ? 'Overdue · ' : ''}${x.time ? x.time + ' · ' : ''}Your task (Planner)`, href: 'planner.html#today' }))];
  list($('hToday'), today, row, 'Nothing scheduled today. Add tasks in the Planner.');
  /* coming up: the bot's calendar + bills you entered, next 7 days */
  const own = new Set(M.events.filter((e) => e.kind === 'own').map((e) => e.date)), t0 = F.etDay(t), last7 = {};   /* the later 7-day clocks (nq/week_review.json): the PC post only carries the first one */
  WK.forEach((c) => { if (c.hard > t0 && !own.has(c.hard)) last7[c.hard] = (last7[c.hard] || 0) + 1; });
  const up = [...M.events.filter((e) => e.dayWord !== 'Today').map((e) => ({ k: e.date + e.time, dept: e.kind === 'own' ? 'nq' : 'planner', title: e.title.replace(/\bFOMC\b/g, 'Fed'), sub: `${e.date ? dayW(e.date) : e.dayWord} · ${e.at}`, href: e.kind === 'own' ? 'mffu.html' : 'hubs/calendar.html' })),
    ...Object.keys(last7).filter((d) => (Date.parse(d) - Date.parse(t0)) / 864e5 <= 7).map((d) => ({ k: d + '16:00', dept: 'nq', title: `7-day rule deadline (${last7[d]} account${last7[d] === 1 ? '' : 's'})`, sub: `${dayW(d)} · by close`, href: 'mffu.html' })),
    ...F.upcoming(E, t, 7).filter((b) => b.inDays > 0).map((b) => ({ k: b.due + '09:00', dept: 'home', title: `${b.label} (${F.money(b.usd)})`, sub: `${b.kind} due ${b.due.slice(5)} · entered by you`, href: 'money.html#bills' }))]
    .sort((a, b) => a.k.localeCompare(b.k)).slice(0, 5);
  list($('hNext'), up, row, 'Nothing high-impact in the next 7 days.');
  /* JARVIS recommends: only the research's own recommendations on open decisions */
  const D = (M.src && M.src.dec && M.src.dec.items) || [];
  const rec = D.filter((d) => d && String(d.status || 'open') === 'open' && d.recommend).sort((a, b) => (b.usd_month || 0) - (a.usd_month || 0)).slice(0, 2);
  list($('hRec'), rec, (d) => row({ dept: 'jarvis', title: `${String(d.recommend).toUpperCase()}: ${cut(d.question, 90)}`, sub: `${d.usd_month ? `~${F.money(d.usd_month)} a month (estimate) · ` : ''}${cut(d.recommend_why, 110)}`, href: '../business/plan.html#decide' }), 'No open recommendations right now.');
  /* recent wins: payouts (real, emerald), winning live trades (sim, silver), strategies gone live */
  const W = A.wins(ITEMS, t, 30).filter((x) => x.kind !== 'trade' || x.usd >= 1).sort((a, b) => (b.kind === 'payout') - (a.kind === 'payout') || (b.usd || 0) - (a.usd || 0)).slice(0, 3);   /* a break-even trade ($0.10) is not a win; biggest first */
  list($('hWins'), W, (x) => row({ dept: x.dept, title: x.title, sub: x.kind === 'trade' ? `${A.when(x.t, t)} · ${(/ on the (.+?) MFFU /.exec(x.sub) || [])[1] || 'MFFU sim / eval account'}, not cash` : `${A.when(x.t, t)} · ${x.sub}`, right: x.usd != null ? F.money(Math.round(x.usd), true) : '', rightUp: true, mark: x.kind === 'payout' ? 'pos' : '', href: x.href }), 'No wins in the last 30 days.');
  /* Mercury: only what is recorded */
  const cur = F.ymOf(F.etDay(t)), mRev = E.income.filter((i) => i.src === 'mercury' && F.ymOf(i.date) === cur).reduce((a, i) => a + i.usd, 0);
  const mAll = E.income.filter((i) => i.src === 'mercury').reduce((a, i) => a + i.usd, 0);
const g = AGM && AGM.ok ? AGM : null, cl = g ? g.money.clients : 0, dr = g ? g.pipeline.waiting : 0;   /* the agency bot's own counts (agency_bot.json), never a typed-in line */
  list($('hMerc'), [
    { dept: 'mercury', title: mRev ? `${F.money(mRev)} revenue this month` : 'No revenue recorded this month', sub: mAll ? `${F.money(mAll)} in all · entered by you` : 'Add agency income in the Money center when it comes', href: 'money.html#income' },
    ...(g ? [{ dept: 'mercury', title: cl ? `${cl} client${cl === 1 ? '' : 's'}` : 'No clients yet', sub: `${g.pipeline.open} leads in the pipeline · counted ${g.madeText}`, href: 'agency.html' },
      { dept: 'mercury', title: dr ? `${dr} draft${dr === 1 ? '' : 's'} wait for your OK` : 'No draft waits for your OK', sub: 'Nothing is sent before you say yes', href: 'agency.html' }]
      : [{ dept: 'mercury', title: AGM ? 'The agency bot has no data yet' : 'Reading the agency bot', sub: 'Leads and drafts show here', href: 'agency.html' }]),
  ], row, '');
  /* activity: newest 5 that happened */
  list($('hAct'), ITEMS.filter((x) => x.status !== 'upcoming').slice(0, 5), (x) => row({ dept: x.dept, status: x.status, title: x.title, sub: `${A.when(x.t, t)} · ${A.DEPTS[x.dept]}${x.sim ? ' · sim' : ''}`, right: x.usd != null && x.kind === 'trade' ? F.money(Math.round(x.usd), true) : '', href: x.href }), 'No activity in the feeds yet.');
}

addEventListener('ren:data', (e) => { M = e.detail; draw(); });
if (window.REN && window.REN.last && window.REN.last.m) M = window.REN.last.m;
try {
  TOP.setCal({ closed: (d) => (SHUT.includes(d) ? marketOf(Date.parse(d + 'T17:00:00Z') / 1000).words : ''), halt: (d) => HALTS[d] ?? null });
  TOP.start();
  fetch('../pc_off.json').then((r) => (r.ok ? r.json() : null)).then((o) => { if (o && Array.isArray(o.days)) TOP.setCal({ off: o.days }); }).catch(() => { /* the plan stays without the PC-off days */ });
} catch (e) { /* the first screen keeps its loading text */ }
A.load().then((s) => { SRC = s; draw(); });
fetch('agency_bot.json?t=' + Math.floor(Date.now() / 600000)).then((r) => (r.ok ? r.json() : null)).then((d) => { AGM = AG.buildModel(d); draw(); }).catch(() => { AGM = { ok: false }; draw(); });
fetch('../nq/week_review.json?t=' + Math.floor(Date.now() / 600000)).then((r) => (r.ok ? r.json() : null)).then((d) => { const w = ((d && d.weeks) || []).find((x) => x && Array.isArray(x.clock) && x.clock.length); WK = w ? w.clock.filter((c) => c && /^\d{4}-\d{2}-\d{2}$/.test(String(c.hard))) : []; draw(); }).catch(() => { /* the PC post's own deadline only */ });
try { money(); } catch (e) { /* the page keeps its loading text */ }
if (M) draw();
