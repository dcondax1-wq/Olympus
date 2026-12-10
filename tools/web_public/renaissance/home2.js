/* OBSIDIAN 2.0 Home (PROJECT ASCEND 2026-12-09). Reads only: the live model from ren-live.js ('ren:data'), the activity feeds (actcore.js)
 * and the owner's own entries (fincore.js, this phone's localStorage). Writes text only. Nothing here is a made-up number: a part with no
 * data says what is missing. Simulated (MFFU sim / eval) $ are labeled and never counted as money. */
import * as F from './fincore.js?v=1';
import * as A from './actcore.js?v=1';
import { el, row, list, monthBars, legend, hbars } from './ob2ui.js?v=1';

const $ = (id) => document.getElementById(id);
const E = F.load();
let M = null, SRC = null, ITEMS = [];
const now = () => Date.now() / 1000;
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
function tile(id, a, s, dot) { const t = $(id); if (!t) return; t.querySelector('.a').textContent = a; t.querySelector('.s').textContent = s; t.querySelector('.q i').className = dot || ''; }

try { $('today').textContent = new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' }); } catch (e) { /* no Intl */ }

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
  $('mAsof').textContent = R.asof ? `money file ${R.asof.slice(0, 10)}` : 'money file not loaded';
  /* the chart: real money in vs business costs, drafts hatched (never in a total) */
  const six = ov.months.slice(-6), yr = (ym) => ym.slice(0, 4);
  const rows = six.map((m) => ({ label: m.label, inn: m.allIn, out: m.bizCost, draft: m.draft,
    tip: [`${m.label} ${yr(m.ym)}${m.partial ? ' (so far)' : ''}`, `Money in: ${F.money(m.allIn)}`, `Business costs: ${F.money(m.bizCost)}`, ...(m.draft ? [`Waiting for your yes: ${F.money(m.draft)}`] : [])] }));
  monthBars($('mChart'), rows, { id: 'h', label: 'Last 6 months: real money in and business costs' });
  legend($('mLegend'), [['#4aa85f', 'Money in (real)'], ['#9d59ee', 'Business costs'], ['hatch', 'Waiting for your yes']]);
  const tb = $('mChartT'); tb.textContent = ''; const hr = el('tr'); ['Month', 'Money in', 'Business costs', 'Waiting'].forEach((h) => hr.appendChild(el('th', '', h))); tb.appendChild(hr);
  six.forEach((m) => { const r = el('tr'); [m.label, F.money(m.allIn), F.money(m.bizCost), F.money(m.draft)].forEach((v) => r.appendChild(el('td', '', v))); tb.appendChild(r); });
  const at = M && M.atlas; if (at && at.profit != null) { $('mAtlas').textContent = at.toGo > 0 ? `${F.money(Math.round(at.toGo))} to go` : 'ready to ask'; $('mAtlasBar').style.width = Math.max(0, Math.min(100, Math.round(at.profit / at.goal * 100))) + '%'; }
  else $('mAtlas').textContent = 'waiting for the PC';
  /* simulated: its own box */
  const S = R.sim;
  $('sTot').textContent = S && S.total != null ? F.money(S.total, true) : 'waiting for data';
  if (S) hbars($('sBars'), S.items.map((i) => ({ name: `${i.name}${i.stage === 'funded' ? ' (sim-funded, from $0)' : ' (eval)'}`, v: i.profit, text: F.money(Math.round(i.profit), true) })));
  return { ov, paid, inv, entBizIn };
}

function draw() {
  const t = now(), mo = money();
  ITEMS = SRC || M ? A.build(SRC || {}, M || {}, t) : [];
  if (!M) return;
  const R = window.REN || {}, P = R.priorities ? R.priorities(M) : [];
  const hl = $('hHead'); if (hl) hl.hidden = M.pc.state !== 'down';   /* the one-line fix, only when the bot is down (night-d-intro) */
  /* briefing */
  list($('hBrief'), (R.brief ? R.brief(M) : []).slice(0, 3), (b) => row({ dept: b.tone === 'warn' ? 'home' : b.tone === 'good' ? 'planner' : 'nq', title: b.t, sub: b.s }), 'Waiting for the PC report.');
  /* bot health */
  const bots = [{ dept: 'nq', status: M.pc.state === 'down' ? 'problem' : '', title: M.pc.label, sub: M.pc.sub + (M.pc.heardT ? ` · heard ${R.et ? R.et(M.pc.heardT).hm : ''} ET` : ''), href: 'trading.html' }];
  M.accounts.slice(0, 3).forEach((a) => bots.push({ dept: 'nq', title: a.bot === 'lit' ? a.name.replace(/^Zlarior/, (window.OLYMPUS_NAMES || {}).bot || 'Zlarior') : a.name,
    sub: `${a.toGo != null ? F.money(Math.round(a.toGo)) + ' ' + a.goalWord : ''}${a.room != null ? ` · ${F.money(Math.round(a.room))} drawdown room` : ''}`, right: a.today != null ? `${F.money(a.today, true)} today` : '', href: '../business/mffu.html' }));
  if (M.accounts.length > 3) bots.push({ dept: 'nq', title: `+ ${M.accounts.length - 3} more accounts`, sub: 'All on My MFFU Accounts', href: '../business/mffu.html' });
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
  const up = [...M.events.filter((e) => e.dayWord !== 'Today').map((e) => ({ k: e.date + e.time, dept: e.kind === 'own' ? 'nq' : 'planner', title: e.title, sub: `${e.dayWord} · ${e.at}`, href: 'planner.html' })),
    ...F.upcoming(E, t, 7).filter((b) => b.inDays > 0).map((b) => ({ k: b.due + '09:00', dept: 'home', title: `${b.label} (${F.money(b.usd)})`, sub: `${b.kind} due ${b.due.slice(5)} · entered by you`, href: 'money.html#bills' }))]
    .sort((a, b) => a.k.localeCompare(b.k)).slice(0, 5);
  list($('hNext'), up, row, 'Nothing high-impact in the next 7 days.');
  /* JARVIS recommends: only the research's own recommendations on open decisions */
  const D = (M.src && M.src.dec && M.src.dec.items) || [];
  const rec = D.filter((d) => d && String(d.status || 'open') === 'open' && d.recommend).sort((a, b) => (b.usd_month || 0) - (a.usd_month || 0)).slice(0, 2);
  list($('hRec'), rec, (d) => row({ dept: 'jarvis', title: `${String(d.recommend).toUpperCase()}: ${cut(d.question, 90)}`, sub: `${d.usd_month ? `~${F.money(d.usd_month)} a month (estimate) · ` : ''}${cut(d.recommend_why, 110)}`, href: '../business/plan.html#decide' }), 'No open recommendations right now.');
  /* recent wins: payouts (real, emerald), winning live trades (sim, silver), strategies gone live */
  const W = A.wins(ITEMS, t, 30).slice(0, 3);
  list($('hWins'), W, (x) => row({ dept: x.dept, title: x.title, sub: x.kind === 'trade' ? `${A.when(x.t, t)} · MFFU sim / eval account, not cash` : `${A.when(x.t, t)} · ${x.sub}`, right: x.usd != null ? F.money(Math.round(x.usd), true) : '', rightUp: true, mark: x.kind === 'payout' ? 'pos' : '', href: x.href }), 'No wins in the last 30 days.');
  /* Mercury: only what is recorded */
  const cur = F.ymOf(F.etDay(t)), mRev = E.income.filter((i) => i.src === 'mercury' && F.ymOf(i.date) === cur).reduce((a, i) => a + i.usd, 0);
  const mAll = E.income.filter((i) => i.src === 'mercury').reduce((a, i) => a + i.usd, 0);
  list($('hMerc'), [
    { dept: 'mercury', title: mRev ? `${F.money(mRev)} revenue this month` : 'No revenue recorded this month', sub: mAll ? `${F.money(mAll)} in all · entered by you` : 'Pre-launch · add agency income on the money center when it comes', href: 'money.html#income' },
    { dept: 'mercury', title: 'No real leads or clients in Olympus yet', sub: 'The agency page uses a 20-business sample list (not contacted)', href: 'agency.html' },
    { dept: 'mercury', title: 'Next: replace the sample list with real local leads', sub: 'From the agency plan', href: 'agency.html' },
  ], row, '');
  /* activity: newest 5 that happened */
  list($('hAct'), ITEMS.filter((x) => x.status !== 'upcoming').slice(0, 5), (x) => row({ dept: x.dept, status: x.status, title: x.title, sub: `${A.when(x.t, t)} · ${A.DEPTS[x.dept]}${x.sim ? ' · sim' : ''}`, right: x.usd != null && x.kind === 'trade' ? F.money(Math.round(x.usd), true) : '', href: x.href }), 'No activity in the feeds yet.');
  /* the 6 questions */
  const paidTxt = mo.paid ? `${F.money(mo.paid)} paid out` : '$0 paid out yet';
  tile('gMoney', paidTxt, `${F.money(mo.inv.total)} invested${mo.inv.nDrafts ? ` · ${F.money(mo.inv.drafts)} waiting for your yes` : ''}`, mo.inv.nDrafts ? 'warn' : 'ok');
  const td = M.nt && M.nt.today != null ? M.nt.today + (M.nt.open || 0) : M.today.v;   /* the same today's $ as the money line (NinjaTrader's own when reported) */
  tile('gBots', M.pc.label, `${M.accounts.length} account${M.accounts.length === 1 ? '' : 's'} · today ${td == null ? '-' : F.money(Math.round(td), true)} (sim)`, M.pc.state === 'down' ? 'bad' : M.pc.state === 'trade' ? 'warn' : M.pc.state === 'flat' ? 'ok' : '');
  tile('gToday', `${tasks.length} task${tasks.length === 1 ? '' : 's'} · ${todayEv.length} event${todayEv.length === 1 ? '' : 's'}`, todayEv[0] ? `${todayEv[0].at} ${cut(todayEv[0].title, 40)}` : tasks[0] ? cut(tasks[0].text, 50) : 'Nothing scheduled today', todayEv.length ? 'warn' : 'ok');
  tile('gDecide', P.length ? `${P.length} waiting` : 'Nothing', P[0] ? cut(P[0].text, 60) : 'Nothing needs you right now', P.some((p) => p.hot) ? 'bad' : P.length ? 'warn' : 'ok');
  tile('gMerc', mRev ? `${F.money(mRev)} this month` : 'Pre-launch', mRev ? 'entered by you' : '$0 revenue recorded · no real leads yet', '');
  const nx = M.events.find((e) => e.dayWord !== 'Today') || M.events[0];
  tile('gNext', nx ? cut(nx.title.replace(/\s*\(.*\)$/, '').replace(/ \+ projections/, ''), 34) : 'Quiet week', nx ? `${nx.dayWord} · ${nx.at}` : 'No high-impact events ahead', nx && nx.kind === 'own' ? 'warn' : '');
}

addEventListener('ren:data', (e) => { M = e.detail; draw(); });
if (window.REN && window.REN.last && window.REN.last.m) M = window.REN.last.m;
A.load().then((s) => { SRC = s; draw(); });
try { money(); } catch (e) { /* the page keeps its loading text */ }
