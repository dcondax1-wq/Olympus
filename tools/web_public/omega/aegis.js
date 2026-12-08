// AEGIS, risk intelligence (Omega, helper VAULT round 2, 2026-12-08; directive §30). Read only: GET, no orders, nothing written.
//   I   right now     open positions (NinjaTrader's own rows), the loss buffer of every real account, today's realized $, daily limits left
//   II  each account  room to the max-loss floor (the PC's card; else an ESTIMATE from MFFU's trailing rule on the PC ledger's day closes),
//                     today, daily loss limit, trades today, the 7-day clock
//   III one NQ move   all bots trade NQ / MNQ ($2 a point a micro): open now (position x move), the last real size again (SCENARIO,
//                     capped by its stop) and the bot's published cap a trade (LIT: lit_extra.sizing room share inside the day limit;
//                     ATLAS: its sizing note "capped by the room and the $X daily loss"); not published -> said so, never guessed
//   IV  proof         real trades of 2+ accounts in the same minute and side
//   V   7-day clocks  the PC's k7 rows
// The unbought Rapid EOD 50K #3 (rapid3) and the hidden paper bot never appear (tradelib.hidden).
import { boot, getJSON, fmt, fresh, esc, tsec } from './kit.js';
import { etTime, evidence, waiting, onTap, cents, hud, pcPost, WAIT } from './vlib.js';
import { realTrades, accounts, together, num, cmeDay } from './tradelib.js';

const $ = (s) => document.querySelector(s);
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const usd = (v, signed) => (num(v) == null ? WAIT : fmt.usd(v, signed));
const loss = (v) => (num(v) == null ? WAIT : v === 0 ? '$0' : fmt.usd(-Math.abs(v)));
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
const POST_SLA = 20 * 60, NT_SLA = 15 * 60, OLD_S = 36 * 3600;   // NinjaTrader's rows ride the 15-min post

boot({ art: 'sq-terrain', nav: 'accounts', back: 'gateway.html', backLabel: 'More', motes: 'blue',
  glows: [[50, 14, 200, 'c'], [22, 46, 140, 'v', 2], [80, 44, 140, 'c', 3.5]] });

// the HUD label at the foot of the peak (Immersive only): the whole buffer or "waiting"
const HUD = hud({ w: 512, h: 512, spacer: $('.ag-band'), bottom: 372, labels: [{ x: 256, y: 318, html: '<span>All real accounts</span><b>…</b>', cls: 'ag-hudl' }] });

const S = { x: 50, A: [], list: [], home: null, brief: null, lite: null };

// ------------------------------------------------------------------ the bot's own cap a trade (published sizing rules only)
function capOf(a) {
  const H = S.home || {}, room = num(a.roomNow);
  if (room == null) return null;
  if (a.id === 'mffu50k_eval') {
    const z = isObj(H.lit_extra) && isObj(H.lit_extra.sizing) ? H.lit_extra.sizing : null, cardSes = isObj(S.lite) && isObj(S.lite.board) && isObj(S.lite.board.lit) ? num(S.lite.board.lit.session) : null;
    if (!z) return null;
    const until = num(z.two_week_until), mode = z.mode === 'two_week' && until != null && cardSes != null && cardSes > until ? z.after_mode : z.mode;
    const f = mode === 'two_week' && isObj(z.two_week) ? num(z.two_week.room_f) : mode === 'safe_eval' || mode === 'eval' ? num(z.safe_cap) : null;
    if (f == null) return null;
    const dll = num(a.dll), cap = Math.round(Math.min(f * room, dll != null ? dll : Infinity) * 100) / 100;
    return { usd: cap, why: `${Math.round(f * 100)}% of the room (${usd(room)})${dll != null ? ` inside the ${usd(dll)} daily loss` : ''}: LIT's ${mode === 'two_week' ? 'two-week' : mode} sizing (home.json lit_extra.sizing)` };
  }
  if (a.id === 'atlas') {
    const b = isObj(H.board) && isObj(H.board.atlas) && isObj(H.board.atlas.micros) ? String(H.board.atlas.micros.what || '') : '';
    const m = /capped by the room and the \$([\d,]+) daily loss/i.exec(b);
    if (!m) return null;
    const d = +m[1].replace(/,/g, '');
    return { usd: Math.min(room, d), why: `the room (${usd(room)}) and the ${usd(d)} daily loss: ATLAS's sizing note (home.json board.atlas.micros)` };
  }
  return null;
}
function ruleText(a) {
  const B = S.brief && Array.isArray(S.brief.bots) ? S.brief.bots : [];
  const r = B.find((b) => isObj(b) && (b.id === a.id || (Array.isArray(b.accounts) && b.accounts.some((x) => String(x).toLowerCase().startsWith(String(a.name).toLowerCase() + ' (')))));
  return r && r.size_rule ? String(r.size_rule) : '';
}

// ------------------------------------------------------------------ render
function setHud(txt) { HUD.set(0, `<span>All real accounts</span><b>${esc(txt)}</b>`); }

function lvlOf(a) { const f = num(a.roomNow) != null && num(a.mll) ? a.roomNow / a.mll : null; return f == null ? '' : f >= 0.5 ? '' : f >= 0.25 ? 'warn' : 'bad'; }
function posText(a) { return !a.pos ? 'not reported' : a.pos.flat ? 'FLAT' : a.pos.side === 'MIX' ? 'LONG + SHORT' : `${a.pos.side} ${a.pos.qty}`; }

function renderNow() {
  const A = S.A, el = $('#now');
  if (!A.length) { waiting(el, S.lite ? 'the PC\'s report has no real account in it' : 'the PC\'s 15-minute report did not load'); $('#nowN').textContent = ''; setHud(WAIT); return; }
  const known = A.filter((a) => a.pos), open = known.filter((a) => !a.pos.flat), unk = A.length - known.length;
  const verdict = !known.length ? 'Positions not reported' : open.length ? `${plural(open.length, 'position')} open` : unk ? `${known.length} of ${A.length} flat` : `All ${A.length} accounts flat`;
  const rooms = A.filter((a) => num(a.roomNow) != null), est = rooms.filter((a) => a.est).length, buf = rooms.reduce((s, a) => s + a.roomNow, 0);
  const td = A.filter((a) => num(a.today) != null), today = td.reduce((s, a) => s + a.today, 0);
  const op = A.filter((a) => num(a.openUsd) != null), openSum = op.reduce((s, a) => s + a.openUsd, 0);
  const dl = A.filter((a) => num(a.dll) != null && num(a.dllUsed) != null), dlLeft = dl.reduce((s, a) => s + Math.max(0, a.dll - a.dllUsed), 0);
  $('#nowN').textContent = plural(A.length, 'real account');
  el.innerHTML = `<div class="ag-verdict ${open.length ? 'open' : 'flat'}"><b>${esc(verdict)}</b><small>${esc(open.length ? open.map((a) => `${a.name}: ${posText(a)}`).join(' · ') : 'NinjaTrader\'s own position per account')}</small></div>
    <div class="o-stats ag-stats">
      <div class="o-stat" data-k="buffer"><span>Loss buffer, all${est ? ' <i class="o-badge est">' + est + ' est.</i>' : ''}</span><b class="o-num">${rooms.length ? esc(usd(buf)) : WAIT}</b><i>${esc(`${rooms.length} of ${A.length} accounts`)}</i></div>
      <div class="o-stat" data-k="today"><span>Realized today</span><b class="o-num ${today > 0 ? 'up' : today < 0 ? 'down' : ''}">${td.length ? esc(usd(today, true)) : WAIT}</b><i>${esc(`${td.length} of ${A.length} reported`)}</i></div>
      <div class="o-stat" data-k="open"><span>Open trades</span><b class="o-num ${openSum < 0 ? 'down' : openSum > 0 ? 'up' : ''}">${op.length ? esc(usd(openSum, true)) : WAIT}</b><i>sim P&amp;L, not money</i></div>
      <div class="o-stat" data-k="dll"><span>Daily limits left</span><b class="o-num">${dl.length ? esc(usd(dlLeft)) : WAIT}</b><i>${esc(`${dl.length} of ${A.length} publish one`)}</i></div>
    </div>`;
  onTap(el, () => evidence('Right now', [
    ['Positions', A.map((a) => `${a.name}: ${posText(a)}`).join(' · ')],
    ['Loss buffer', rooms.map((a) => `${a.name} ${usd(a.roomNow)}${a.est ? ' (ESTIMATE)' : ''}`).join(' · ') || WAIT],
    ['Realized today', td.map((a) => `${a.name} ${usd(a.today, true)}`).join(' · ') || WAIT],
    ['Daily limits', dl.map((a) => `${a.name} ${usd(a.dllUsed)} of ${usd(a.dll)} used`).join(' · ') || WAIT],
    ['NinjaTrader rows', S.lite && isObj(S.lite.nt) && num(S.lite.nt.t) ? etTime(S.lite.nt.t) : WAIT],
    ['PC report', S.lite ? etTime(S.lite.t) : WAIT],
  ], 'The buffer adds each account\'s room to its own floor: what all of them could lose before each one fails. Open P&L is a simulation, not money.'));
  setHud(rooms.length ? `${open.length ? plural(open.length, 'open') : 'flat'} · ${usd(buf)} buffer${est ? ' (est.)' : ''}` : WAIT);
}

function renderAccounts() {
  const el = $('#accts');
  if (!S.A.length) { waiting(el, S.lite ? 'no real account in the PC\'s report' : 'the PC\'s 15-minute report did not load'); return; }
  el.innerHTML = S.A.map((a, i) => {
    const frac = num(a.roomNow) != null && num(a.mll) ? Math.max(0, Math.min(1, a.roomNow / a.mll)) : null;
    const c = a.clock, cl = c && num(c.left) != null ? (c.left < 0 ? `${-c.left} d past` : c.left === 0 ? 'last day today' : `${plural(c.left, 'day')} left`) : '—';
    return `<article class="ag-acct o-glass" data-i="${i}" data-id="${esc(a.id)}">
      <div class="ag-top"><b class="ag-nm">${esc(a.name)}</b>${a.stage ? `<span class="o-badge ${a.stage === 'funded' ? 'mint' : 'gold'}">${esc(a.stage)}</span>` : ''}<span class="ag-pos ${a.pos ? (a.pos.flat ? 'flat' : 'open') : 'unk'}">${esc(posText(a))}</span></div>
      <div class="ag-room"><span>Room</span><b class="o-num">${esc(usd(a.roomNow))}</b><small>${a.mll != null ? 'of ' + esc(usd(a.mll)) + ' max loss' : ''}</small>${a.est ? '<span class="o-badge est">estimate</span>' : ''}</div>
      <div class="v-meter ${lvlOf(a)}${a.est ? ' est' : ''}" role="img" aria-label="${frac == null ? 'room unknown' : Math.round(frac * 100) + '% of the max loss left'}"><i style="width:${frac == null ? 0 : (frac * 100).toFixed(1)}%"></i></div>
      <div class="ag-kv">
        <span>Today<b class="o-num ${num(a.today) > 0 ? 'up' : num(a.today) < 0 ? 'down' : ''}">${num(a.today) == null ? '—' : esc(usd(a.today, true))}</b></span>
        <span>Day limit<b class="o-num">${a.dll == null ? '—' : esc(`${usd(a.dllUsed || 0)} / ${usd(a.dll)}`)}</b></span>
        <span>Trades today<b class="o-num">${a.trades == null ? '—' : esc(`${a.trades}${a.maxDay != null ? ' / ' + a.maxDay : ''}`)}</b></span>
        <span>7-day<b class="${c && c.left <= 1 ? 'down' : c && c.left <= 3 ? 'gold' : ''}">${esc(cl)}</b></span>
      </div>
      ${a.roomNow !== a.room && num(a.room) != null ? `<small class="v-src">open loss counted: ${esc(usd(a.room))} when flat</small>` : ''}
    </article>`;
  }).join('');
  el.querySelectorAll('.ag-acct').forEach((n) => onTap(n, () => acctSheet(S.A[+n.dataset.i])));
}

function acctSheet(a) {
  const c = a.clock, L = a.last;
  evidence(a.name, [
    ['Stage', a.stage || WAIT],
    ['Balance', a.balance == null ? WAIT : `${cents(a.balance)} · ${a.balSrc}${a.balT ? ', ' + etTime(a.balT) : ''}`],
    ['Max loss', a.mll == null ? WAIT : `${usd(a.mll)} · ${a.mllSrc}`],
    ['Floor', a.floor == null ? WAIT : `${cents(a.floor)}${a.est ? ' (ESTIMATE)' : ''}`],
    ['Room', a.room == null ? WAIT : `${cents(a.room)} · ${a.roomWhy}`],
    ['Room now', a.roomNow !== a.room && a.roomNow != null ? `${cents(a.roomNow)} (the open loss counted)` : ''],
    ['Position', `${posText(a)}${a.ntT ? ' · NinjaTrader, ' + etTime(a.ntT) : ''}`],
    ['Open trade', num(a.openUsd) != null && a.pos && !a.pos.flat ? `${usd(a.openUsd, true)} (sim P&L, not money)` : ''],
    ['Today', num(a.today) == null ? WAIT : `${usd(a.today, true)} · ${a.todaySrc}`],
    ['Daily loss limit', a.dll == null ? 'not published for this plan' : `${usd(a.dllUsed || 0)} used of ${usd(a.dll)} · ${a.dllSrc}`],
    ['Trades today', a.trades == null ? 'not in the PC\'s report' : `${a.trades}${a.maxDay != null ? ' of ' + a.maxDay + ' a day' : ''}`],
    ['Max size', a.maxMicros != null ? `${a.maxMicros} micros (ledger/rules.json)` : ''],
    ['Sizing rule', ruleText(a)],
    ['7-day clock', c ? `${num(c.left)} day(s) left · MFFU's last day ${etTime(c.hard)} · last fill ${c.lf ? etTime(c.lf) : 'none yet'} · keep-alive ${c.on === true ? 'ON' : c.on === false ? 'OFF' : 'not reported'}${c.act ? ' (acts ' + etTime(c.act) + ')' : ''}` : WAIT],
    ['Last real trade', L ? `${etTime(L.t)} · ${L.side} ${L.qty} · stop ${L.stopPts} pts · ${cents(L.usd, true)}` : 'none with a size and a stop'],
  ], a.est ? 'ESTIMATE: the PC\'s report leaves this account\'s floor out, so the room is worked out from MFFU\'s trailing rule on the PC ledger\'s day closes. The PC\'s own number wins when it sends one.' : 'Numbers from the PC\'s report and the published files above; nothing is filled in.');
}

function renderCor() {
  const el = $('#corT');
  if (!S.A.length) { waiting(el, S.lite ? 'no real account in the PC\'s report' : 'the PC\'s 15-minute report did not load'); return; }
  const X = S.x, rows = S.A.map((a) => {
    const now = !a.pos ? null : a.pos.flat ? 0 : num(a.pos.qty) != null ? X * a.pos.qty * 2 : null;
    const L = a.last, rep = L ? Math.min(X, L.stopPts) * L.qty * 2 : null, cap = capOf(a);
    return { a, now, rep, cap, L };
  });
  const sum = (k) => rows.filter((r) => num(k(r)) != null).reduce((s, r) => s + k(r), 0), cnt = (k) => rows.filter((r) => num(k(r)) != null).length;
  const nowN = cnt((r) => r.now), repN = cnt((r) => r.rep), capN = cnt((r) => (r.cap ? r.cap.usd : null));
  el.innerHTML = rows.map((r, i) => `<div class="ag-crow" data-i="${i}">
      <div class="ag-cn"><b>${esc(r.a.name)}</b><small>${esc(posText(r.a))}</small></div>
      <div class="ag-c3">
        <div><span>Open now</span><b class="o-num ${r.now ? 'down' : ''}">${r.now == null ? '—' : esc(loss(r.now))}</b></div>
        <div><span>Last real size</span><b class="o-num ${r.rep ? 'down' : ''}">${r.rep == null ? '—' : esc(loss(r.rep))}</b><small>${r.L ? esc(`${r.L.qty} micro${r.L.qty === 1 ? '' : 's'} · ${Math.round(r.L.stopPts)}-pt stop${X >= r.L.stopPts ? ' · stopped' : ''}`) : 'no sized trade'}</small></div>
        <div><span>Cap a trade</span><b class="o-num">${r.cap ? esc(usd(r.cap.usd)) : '<em class="dim">not published</em>'}</b></div>
      </div>
    </div>`).join('') + `<div class="ag-crow ag-tot">
      <div class="ag-cn"><b>All at once</b><small>NQ ${X} pts against every bot</small></div>
      <div class="ag-c3">
        <div><span>Open now</span><b class="o-num ${sum((r) => r.now) ? 'down' : ''}">${nowN ? esc(loss(sum((r) => r.now))) : WAIT}</b><small>${esc(`${nowN} of ${rows.length}`)}</small></div>
        <div><span>Last real size</span><b class="o-num down">${repN ? esc(loss(sum((r) => r.rep))) : WAIT}</b><small>${esc(`${repN} of ${rows.length}`)}</small></div>
        <div><span>Caps</span><b class="o-num">${capN ? esc(usd(sum((r) => (r.cap ? r.cap.usd : null)))) : WAIT}</b><small>${esc(`${capN} of ${rows.length} publish one`)}</small></div>
      </div>
    </div>`;
  el.querySelectorAll('.ag-crow[data-i]').forEach((n) => onTap(n, () => {
    const r = rows[+n.dataset.i];
    evidence(`${r.a.name} · NQ ${X} pts against`, [
      ['Open now', r.now == null ? 'position not reported' : r.a.pos.flat ? '$0 (flat)' : `${loss(r.now)} = ${X} pts × ${r.a.pos.qty} micros × $2`],
      ['Last real size (scenario)', r.L ? `${loss(r.rep)} = ${Math.min(X, r.L.stopPts)} pts × ${r.L.qty} micros × $2 (the ${etTime(r.L.t)} trade: ${r.L.side}, stop ${r.L.stopPts} pts)` : 'no finished real trade with a size and a stop'],
      ['Cap a trade', r.cap ? `${usd(r.cap.usd)} · ${r.cap.why}` : 'not published: the site has no $ cap a trade for this account'],
      ['Sizing rule (text)', ruleText(r.a)],
    ], 'MNQ pays $2 a point a micro. Costs and slippage come on top; a fast market can fill past a stop.');
  }));
}

function renderTogether() {
  const el = $('#tog'), G = together(S.list).slice(0, 4);
  if (!S.list.length) { waiting(el, 'no real trade in trading/trades.json or the PC\'s report'); return; }
  if (!G.length) { el.innerHTML = '<div class="o-empty">No two accounts entered in the same minute in the published trades.</div>'; return; }
  el.innerHTML = G.map((g, i) => {
    const net = g.rows.reduce((s, x) => s + (num(x.usd) || 0), 0);
    return `<div class="o-row ag-tog" data-i="${i}"><div class="t"><div>${esc(etTime(g.t))} · ${esc(g.side)} · ${esc(plural(new Set(g.rows.map((r) => r.acct)).size, 'account'))}</div>
      <small>${esc(g.rows.map((r) => `${r.name} ${cents(r.usd, true)}`).join(' · '))}</small></div><b class="o-num ${net > 0 ? 'up' : net < 0 ? 'down' : ''}">${esc(cents(Math.round(net * 100) / 100, true))}</b></div>`;
  }).join('');
  el.querySelectorAll('.ag-tog').forEach((n) => onTap(n, () => {
    const g = G[+n.dataset.i];
    evidence(`${etTime(g.t)} · ${g.side}`, g.rows.map((r) => [r.name, `${r.qty == null ? '?' : r.qty} micro(s) · ${r.kind || 'exit not in the post'} · ${cents(r.usd, true)}`]),
      'The same entry minute and side on several real accounts: one market move moved them all. Each account\'s result is its own.');
  }));
}

function renderClocks() {
  const el = $('#k7'), A = S.A.filter((a) => a.clock && num(a.clock.left) != null).sort((x, y) => x.clock.left - y.clock.left);
  if (!A.length) { waiting(el, S.lite ? 'the PC\'s report has no 7-day clock rows' : 'the PC\'s 15-minute report did not load'); return; }
  el.innerHTML = A.map((a, i) => {
    const c = a.clock, lv = c.left <= 1 ? 'down' : c.left <= 3 ? 'gold' : 'up';
    return `<div class="o-row ag-k7" data-i="${i}"><div class="t"><div>${esc(a.name)}</div><small>${esc(`MFFU's last day ${etTime(c.hard)} · keep-alive ${c.on === true ? 'ON' : c.on === false ? 'OFF' : 'not reported'}${c.act && c.on ? ', acts ' + etTime(c.act) : ''}`)}</small></div>
      <b class="o-num ${lv}">${esc(c.left < 0 ? `${-c.left} d past` : c.left === 0 ? 'today' : plural(c.left, 'day'))}</b></div>`;
  }).join('');
  el.querySelectorAll('.ag-k7').forEach((n) => onTap(n, () => {
    const a = A[+n.dataset.i], c = a.clock;
    evidence(`${a.name} · 7-day clock`, [['Days left', String(c.left)], ['PC said', c.pcLeft == null ? '' : `${c.pcLeft} when it posted`], ['MFFU\'s last day', etTime(c.hard)],
      ['Last fill', c.lf ? etTime(c.lf) : 'none yet'], ['Keep-alive', c.on === true ? 'ON' : c.on === false ? 'OFF' : 'not reported'], ['Acts', c.act ? etTime(c.act) : '']],
    'MFFU closes an account after 7 calendar days with no executed trade. The keep-alive trades 1 micro when a clock gets short.');
  }));
}

function render() { renderNow(); renderAccounts(); renderCor(); renderTogether(); renderClocks(); }

document.querySelectorAll('#seg button').forEach((b) => b.addEventListener('click', () => {
  S.x = +b.dataset.x;
  document.querySelectorAll('#seg button').forEach((o) => o.setAttribute('aria-pressed', String(o === b)));
  renderCor();
}));

// ------------------------------------------------------------------ load: the files first (fast), then the PC's post
async function load() {
  const [home, trades, money, rules, brief, odeon, wr] = await Promise.all([getJSON('home.json'), getJSON('trading/trades.json'), getJSON('money/truth.json'),
    getJSON('ledger/rules.json'), getJSON('nq/brief.json'), getJSON('odeon/trades_lite.json'), getJSON('nq/week_review.json')]);
  S.home = home; S.brief = brief;
  const lite = await pcPost(6000);
  S.lite = lite;
  const now = Date.now() / 1000;
  S.list = realTrades(trades, lite, odeon, wr).list;
  S.A = accounts(lite, money, rules, S.list, now);
  const fr = $('#fresh');
  fresh(fr, lite ? lite.t : null, POST_SLA, 'PC report');
  const nt = lite && isObj(lite.nt) ? num(lite.nt.t) : null;
  if (nt) { const n = $('#ntFresh'); n.hidden = false; fresh(n, nt, NT_SLA, 'NinjaTrader'); }
  if (lite && tsec(lite.t) && now - tsec(lite.t) > OLD_S) $('#app').setAttribute('data-stale', '1');
  if (lite && cmeDay(now) !== cmeDay(lite.t)) $('#nowN').dataset.old = '1';
  render();
}
load();
