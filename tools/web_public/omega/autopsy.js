// AUTOPSY, trade forensics (Omega, helper VAULT round 2, 2026-12-08; directive §28). Read only: GET, nothing written, no orders.
// Every finished REAL trade the site publishes (tradelib.realTrades: trading/trades.json src live + nq/week_review.json + the PC's post
// "at" / board.trades, one row per account per entry minute): bot, time, side, entry / exit, the $ result, stop / target, MFE / MAE and
// plan R:R where odeon/trades_lite.json has them, the week review's note. A loss is classed only where the data says so (the review's
// "the planned loss"); no file checks a loss against the rules, so every other loss reads "not classified". The record's own words
// (exit kind, "by hand") are shown as they are.
// Per bot: trades, win % (win = $ above 0), profit factor, net $, average win / loss $. Coverage: the listed trades against the PC
// ledger's profit since the start (evals), so a missing trade row is said, never hidden. Never: the unbought 50K #3, the hidden bot.
import { boot, getJSON, fresh, esc } from './kit.js';
import { etTime, evidence, waiting, onTap, cents, hud, pcPost, todayET, clean, WAIT } from './vlib.js';
import { realTrades, accounts, stats, num, dayDiff } from './tradelib.js';

const $ = (s) => document.querySelector(s);
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const BOTS = [['LIT', 'LIT', 'Zlarior accounts'], ['ATLAS', 'ATLAS', 'its funded 25K and the Rapid trade it named'], [null, 'Not named', 'the post names no bot (Rapid accounts run both)']];
const RES = [['all', 'All'], ['win', 'Wins'], ['loss', 'Losses'], ['planned', 'Planned loss'], ['flat', 'Flat'], ['hand', 'By hand']];
const S = { list: [], f: { bot: 'all', res: 'all' }, rules: null, A: [] };

boot({ art: 'sq-brain-dome', nav: 'trading', back: 'gateway.html', backLabel: 'More', motes: 'blue',
  glows: [[50, 20, 220, 'c'], [50, 44, 120, 'v', 2]] });
const HUD = hud({ w: 512, h: 512, spacer: $('.au-band'), bottom: 372, labels: [{ x: 256, y: 318, html: '<span>Real trades</span><b>…</b>', cls: 'au-hudl' }] });

const botKey = (x) => (x.bot === 'LIT' || x.bot === 'ATLAS' ? x.bot : null);
const pf = (s) => (s.pf != null ? s.pf.toFixed(2) : s.pfInf ? 'no losses' : '—');
const pct = (v) => (v == null ? '—' : Math.round(v) + '%');
const hm = (min) => (min == null ? '' : min < 60 ? `${Math.round(min)} min` : `${Math.floor(min / 60)} h ${Math.round(min % 60)} min`);
const px = (v) => (num(v) == null ? 'not in the post' : v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));

// ------------------------------------------------------------------ by bot
function renderBots() {
  const el = $('#bots'), L = S.list;
  if (!L.length) { waiting(el, 'no finished real trade in trading/trades.json or the PC\'s report'); HUD.set(0, `<span>Real trades</span><b>${WAIT}</b>`); return; }
  const groups = BOTS.map(([k, label, what]) => ({ k, label, what, rows: L.filter((x) => botKey(x) === k) })).filter((g) => g.rows.length);
  groups.push({ k: 'all', label: 'All real', what: 'every account', rows: L });
  el.innerHTML = groups.map((g, i) => {
    const s = stats(g.rows);
    return `<article class="au-bot o-glass${g.k === 'all' ? ' all' : ''}" data-i="${i}">
      <div class="au-bk"><b>${esc(g.label)}</b><small>${esc(s.n)} trade${s.n === 1 ? '' : 's'}</small></div>
      <b class="au-net o-num ${s.net > 0 ? 'up' : s.net < 0 ? 'down' : ''}">${esc(cents(s.net, true))}</b>
      <div class="au-bs"><span>Win<b class="o-num">${esc(pct(s.winPct))}</b></span><span>PF<b class="o-num">${esc(pf(s))}</b></span></div>
      <div class="au-bs"><span>Avg win<b class="o-num up">${s.avgWin == null ? '—' : esc(cents(s.avgWin, true))}</b></span><span>Avg loss<b class="o-num down">${s.avgLoss == null ? '—' : esc(cents(s.avgLoss))}</b></span></div>
    </article>`;
  }).join('');
  el.querySelectorAll('.au-bot').forEach((n) => onTap(n, () => {
    const g = groups[+n.dataset.i], s = stats(g.rows);
    evidence(`${g.label} · real trades`, [['Trades', String(s.n)], ['Wins / losses', `${s.wins} / ${s.losses}`], ['Win %', pct(s.winPct)], ['Profit factor', pf(s)],
      ['Net', cents(s.net, true)], ['Average win', s.avgWin == null ? '—' : cents(s.avgWin, true)], ['Average loss', s.avgLoss == null ? '—' : cents(s.avgLoss)],
      ['Which trades', g.what], ['Accounts', [...new Set(g.rows.map((x) => x.name))].join(' · ')]],
    'One signal on several accounts counts once per account: each account\'s trade is its own real money. Only the trades the site publishes are in here (see "Not in the lists").');
  }));
  const all = stats(L);
  HUD.set(0, `<span>Real trades</span><b>${esc(`${all.n} · ${cents(all.net, true)}`)}</b>`);
}

// ------------------------------------------------------------------ filters + list
function chips(el, items, cur, on) {
  el.innerHTML = items.map(([k, label, n]) => `<button type="button" class="v-chip" data-k="${esc(k)}" aria-pressed="${k === cur}">${esc(label)}<small>${esc(n)}</small></button>`).join('');
  el.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => on(b.dataset.k)));
}
const passBot = (x, f) => f === 'all' || (f === 'none' ? botKey(x) === null : botKey(x) === f);
const passRes = (x, f) => f === 'all' || (f === 'hand' ? x.hand : f === 'planned' ? x.planned : x.res === f);

function renderFilters() {
  const L = S.list;
  const bots = [['all', 'All', L.length]].concat(BOTS.map(([k, label]) => [k || 'none', label, L.filter((x) => botKey(x) === k).length]).filter((b) => b[2] > 0));
  chips($('#fBot'), bots, S.f.bot, (k) => { S.f.bot = k; renderFilters(); renderList(); });
  const inBot = L.filter((x) => passBot(x, S.f.bot));
  const res = RES.map(([k, label]) => [k, label, inBot.filter((x) => passRes(x, k)).length]).filter((r) => r[0] === 'all' || r[2] > 0);
  if (!res.some((r) => r[0] === S.f.res)) S.f.res = 'all';
  chips($('#fRes'), res, S.f.res, (k) => { S.f.res = k; renderFilters(); renderList(); });
}

function renderList() {
  const el = $('#list');
  if (!S.list.length) { waiting(el, 'no finished real trade in trading/trades.json or the PC\'s report'); $('#trN').textContent = ''; return; }
  const rows = S.list.filter((x) => passBot(x, S.f.bot) && passRes(x, S.f.res));
  $('#trN').textContent = `${rows.length} of ${S.list.length} · newest first`;
  if (!rows.length) { el.innerHTML = '<div class="o-empty">No trade matches these filters.</div>'; return; }
  el.innerHTML = rows.map((x) => `<div class="o-row au-tr" data-id="${esc(x.id)}">
      <div class="t"><div>${esc(etTime(x.t))}<span class="au-side ${x.side === 'SHORT' ? 's' : 'l'}">${esc(x.side)}${x.qty != null ? ' ' + esc(x.qty) : ''}</span></div>
      <small>${esc(x.name)}${x.bot ? ' · ' + esc(x.bot) + (x.member ? ' ' + esc(x.member) : '') : ''} · ${x.hand ? `<i class="au-hand">${esc(x.kind)}</i>` : esc(x.kind || 'exit not in the post')}</small></div>
      <b class="o-num ${x.res === 'win' ? 'up' : x.res === 'loss' ? 'down' : ''}">${esc(num(x.usd) == null ? WAIT : cents(x.usd, true))}</b></div>`).join('');
  el.querySelectorAll('.au-tr').forEach((n) => onTap(n, () => dossier(S.list.find((x) => x.id === n.dataset.id))));
}

// ------------------------------------------------------------------ the dossier of one trade
function dossier(x) {
  if (!x) return;
  const lim = isObj(S.rules) && isObj(S.rules.limits) ? S.rules.limits : {}, comm = num((lim.builder_25k || {}).comm_rt_micro) ?? num((lim.builder_50k || {}).comm_rt_micro);
  const tgtPts = num(x.entry) != null && num(x.target) != null ? Math.abs(x.target - x.entry) : null;
  const rr = tgtPts != null && x.stopPts ? tgtPts / x.stopPts : x.planRR;
  const rSign = num(x.r) != null && num(x.usd) != null && x.usd !== 0 && Math.sign(x.r) !== Math.sign(x.usd);
  const cls = x.planned ? 'planned loss: the stop did its job (the week review says so)' : x.res === 'loss' ? 'not classified (no published file checks it against the rules)' : x.res === 'win' ? 'a win' : x.res === 'flat' ? 'flat' : WAIT;
  evidence(`${x.name} · ${etTime(x.t)}`, [
    ['Bot', x.bot ? x.bot + (x.member ? ' · ' + x.member : '') : 'not named in the post'],
    ['Side', `${x.side}${x.qty != null ? ` · ${x.qty} micro${x.qty === 1 ? '' : 's'} (MNQ)` : ''}`],
    ['Entry', `${px(x.entry)} · ${etTime(x.t)}`],
    ['Exit', `${px(x.exit)}${x.xt ? ' · ' + etTime(x.xt) : ''}`],
    ['Held', x.xt ? hm((x.xt - x.t) / 60) : ''],
    ['Stop', num(x.stop) == null ? 'not in the post' : `${px(x.stop)} (${x.stopPts} pts)`],
    ['Target', num(x.target) == null ? 'not in the post' : `${px(x.target)}${tgtPts != null ? ` (${Math.round(tgtPts * 100) / 100} pts)` : ''}${x.targetWhy ? ' · ' + x.targetWhy : ''}`],
    ['Plan R:R', rr != null ? `1 : ${rr.toFixed(1)}${tgtPts != null && x.stopPts ? ' (from the prices)' : ' (odeon)'}` : ''],
    ['Risk at entry', num(x.risk) != null ? `${cents(x.risk)} (the record)` : num(x.riskCalc) != null ? `${cents(x.riskCalc)} (stop pts × micros × $2)` : 'not in the post'],
    ['Result', num(x.usd) == null ? WAIT : cents(x.usd, true)],
    ['R', num(x.r) == null ? '' : `${x.r > 0 ? '+' : ''}${x.r}R as the bot logged it${rSign ? ' · its sign disagrees with the $: the $ is the money' : ''}`],
    ['Exit kind', x.kind || 'not in the post'],
    ['Review note', x.why ? `“${clean(x.why)}”${x.whyTwin ? ' (the review built this card from the twin: no fill row)' : ''} · nq/week_review.json` : 'not published for this trade'],
    ['How it closed', x.hand ? 'by hand (the record says so)' : x.kind ? 'by the bot\'s own exit' : WAIT],
    ['Loss type', cls],
    ['Costs', comm != null && x.qty != null ? `not published apart · ESTIMATE commission ${cents(Math.round(x.qty * comm * 100) / 100)} (${x.qty} × ${cents(comm)} a micro round trip, ledger/rules.json)` : 'not published apart'],
    ['MFE / MAE', num(x.mfe) != null ? `+${cents(x.mfe)} (${x.mfePts} pts) / −${cents(x.mae)} (${x.maePts} pts) · odeon` : 'not published for this trade'],
    ['Paper twin', x.twin ? `${x.twin.side || ''} ${x.twin.q || ''} micros · ${x.twin.k || ''} · ${cents(num(x.twin.usd), true)} (paper, not money)` : ''],
    ['Same minute', x.together > 1 ? `${x.together} real accounts entered this ${x.side} in the same minute` : 'this account alone'],
    ['Sources', (x.srcs || []).join(' + ')],
    ['Sources differ', x.differs || ''],
  ], 'Every field is from the published files; "not in the post" means the source left it out. Nothing is filled in or classified by guess.');
}

// ------------------------------------------------------------------ coverage: the listed trades against the PC ledger
function renderCov() {
  const el = $('#cov');
  const ev = S.A.filter((a) => a.stage === 'eval' && a.ledger && a.ledger.eqLast != null && a.ledger.sd);
  if (!ev.length) { waiting(el, 'the PC\'s report (its ledger) did not load'); return; }
  el.innerHTML = ev.map((a) => {
    const mine = S.list.filter((x) => x.acct === a.id && x.day >= a.ledger.sd && num(x.usd) != null), sum = Math.round(mine.reduce((s, x) => s + x.usd, 0) * 100) / 100;
    const gap = Math.round((a.ledger.eqLast - sum) * 100) / 100, ok = Math.abs(gap) <= 5;   // the ledger keeps whole dollars
    return `<div class="o-row au-cov"><div class="t"><div>${esc(a.name)}</div><small>${esc(`PC ledger ${cents(a.ledger.eqLast, true)} since ${etTime(a.ledger.sd)} · ${mine.length} listed trade${mine.length === 1 ? '' : 's'} add to ${cents(sum, true)}`)}</small></div>
      <b class="o-num ${ok ? 'up' : 'gold'}">${esc(ok ? 'complete' : gap > 0 ? '≈ ' + cents(Math.round(gap), true) + ' unlisted' : 'lists ≈ ' + cents(Math.round(-gap)) + ' more')}</b></div>`;
  }).join('') + '<p class="o-note au-covn">Funded accounts are left out here: their ledger restarts at funding. A gap means some real trades have no row in the published lists yet, not that money is missing.</p>';
}

// ------------------------------------------------------------------ load
async function load() {
  const [trades, odeon, rules, wr] = await Promise.all([getJSON('trading/trades.json'), getJSON('odeon/trades_lite.json'), getJSON('ledger/rules.json'), getJSON('nq/week_review.json')]);
  S.rules = rules;
  const lite = await pcPost(6000);
  const R = realTrades(trades, lite, odeon, wr);
  S.list = R.list;
  S.A = accounts(lite, null, rules, S.list, Date.now() / 1000);
  const ff = $('#fileFresh'), up = R.src.file.upto;
  if (trades && up) {
    const age = dayDiff(todayET(), up);
    ff.className = 'o-fresh ' + (age <= 2 ? 'ok' : age <= 6 ? 'aging' : 'stale');
    ff.textContent = `trade file to ${etTime(up)}${age > 6 ? ' · old' : ''}`;
  } else { ff.className = 'o-fresh stale'; ff.textContent = 'trade file · ' + WAIT; }
  if (lite) { const p = $('#postFresh'); p.hidden = false; fresh(p, lite.ext_t || lite.t, 20 * 60, 'PC report'); }
  if (wr && num(wr.built_t)) { const v = $('#revFresh'); v.hidden = false; fresh(v, wr.built_t, 24 * 3600, 'Week review'); }
  const losses = S.list.filter((x) => x.res === 'loss'), pl = losses.filter((x) => x.planned).length;
  $('#ruleN').textContent = losses.length ? `${losses.length} losses: ${pl} planned (the week review's words), ${losses.length - pl} not classified.` : '';
  renderBots(); renderFilters(); renderList(); renderCov();
}
load();
