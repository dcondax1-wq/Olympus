// 16 TRADING HEADQUARTERS: an executive page. Four kinds of result that are never added up, the five accounts, the live weeks, what is next.
import { hub, h, s, sect, nums, kind, source, link, usd, sg, tone, date, wday, stats, trades, within, liveTrades, accounts, offNote, sparkbars, chart, sc, probe, none, signals, LIVE } from './_trade.js?v=2';

const BOARD = 'board/board.json', GOALS = 'business/goals.json', ATLAS = 'business/atlas_only.json';
function track(a) {
  if (a.way == null) return h('div.acct', h('div.hd', h('b', a.name), h('span', 'No number yet')));
  const w = Math.max(0, Math.min(1, a.way)), z = Math.max(0, Math.min(1, (a.start - a.floor) / (a.goal - a.floor)));
  return h('div.acct', h('div.hd', h('b', a.name), h('span', { class: tone(a.pct) }, sg(a.pct, 1, '%'))),
    h('small', a.funded ? `Funded 25K. Profit ${usd(a.bal)}; MFFU shows the profit as the balance.` : `${a.plan.replace('MFFU ', '')} evaluation. Balance ${usd(a.bal)}.`),
    h('div.trk', { role: 'img', 'aria-label': `${Math.round(100 * w)} percent of the way from the loss limit to the ${a.funded ? 'first payout' : 'pass line'}` }, h('u', { style: `left:${100 * z}%` }), h('i', { style: `left:${100 * w}%` })),
    h('div.ends', h('span', `Loss limit ${usd(a.floor)}`, h('br'), `${usd(a.bal - a.floor)} of room`), h('span', { style: 'text-align:right' }, a.funded ? `First payout at ${usd(a.goal)}` : `Pass at ${usd(a.goal)}`, h('br'), `${usd(a.togo)} to go`)));
}
export default hub('trading-hq', {
  range: false, wide: true, files: [BOARD, GOALS, LIVE, '~trades', 'business/shadow.json', ATLAS, 'nq/hubs/events.json', 'nq/hubs/dayplan.json'], pfiles: [BOARD, GOALS],
  preview(d) {
    const A = accounts(d[BOARD]).filter((a) => a.way != null), u = d[GOALS]?.hold?.until; if (!A.length) return 'Waiting for the accounts.';
    return [sparkbars(A.map((a) => a.pct)), `${A.length} accounts, ${A.filter((a) => a.pct > 0).length} above their start.${u ? ` Trading off until ${date(u)}.` : ''}`];
  },
  view(el, d, ctx) {
    const A = accounts(d[BOARD]), W = d[LIVE], L = { rows: liveTrades(W) }, T = trades(d['~trades']), y26 = T.filter((t) => t.day >= '2026'), SW = d['business/shadow.json']?.strategies || [], P = d[ATLAS]?.rows, G = d[GOALS];
    const up = A.filter((a) => a.pct > 0).length, lv = L.rows, ls = lv.reduce((a, t) => a + t.usd, 0), won = lv.filter((t) => t.usd > 1).length, flat = lv.filter((t) => Math.abs(t.usd) <= 1).length;
    el.append(h('section', h('p.big', A.length ? `${A.length} accounts, all flat. ${up} stand above where they started.` : 'The accounts have not reported yet.'), h('div', { style: 'margin-top:20px' }, offNote(G))));
    const ev4 = A.filter((a) => !a.funded && a.bal != null), evB = ev4.reduce((v, a) => v + a.bal - a.start, 0), evL = lv.filter((t) => !/funded/.test(t.account)).reduce((v, t) => v + t.usd, 0);
    const st = (b) => stats(y26.filter((t) => t.bot === b).map((t) => t.r)), li = st('LIT'), at = st('ATLAS');
    el.append(sect('Four kinds of result, never added together', 'Money that happened, rules replayed on the past, a computer guessing the future, and ideas on trial are different things.', h('div.four',
      h('div', kind('live'), h('div', h('p.fig', { class: 'fig ' + tone(ls) }, usd(ls, 1)), h('p', `${lv.length} listed real trades since ${lv.length ? date(lv[lv.length - 1].day) : 'the record began'}: ${won} won, ${lv.length - won - flat} lost, ${flat} flat. They copy only ${signals(lv)} separate signals. The balances below are the truth: the ${ev4.length} evaluations are ${usd(evB, 1)} since their start, while this list alone says ${usd(evL, 1)} for them.`))),
      h('div', kind('tested'), h('div', h('p.fig', `${sg(li.avg, 2)}R and ${sg(at.avg, 2)}R`), h('p', `Average trade of LIT (${li.n}) and ATLAS (${at.n}) with the live rules on 2026 prices, to ${date(d['~trades']?.asof)}. 1R = what the trade risks.`))),
      h('div', kind('simulated'), h('div', h('p.fig', P ? `${Math.round(P.REF.pay_jan)} to ${Math.round(P.H1.pay_jan)} in 100` : 'n/a'), h('p', 'Chance of a payout in one January with ATLAS alone switched on (it is off): the worst and the best kind of market we know.'))),
      h('div', kind('paper'), h('div', h('p.fig', `${SW.length} ideas`), h('p', `Followed forward without money, plus the paper scalper. ${SW.filter((x) => x.n >= 20).length || 'None'} of them ${SW.filter((x) => x.n >= 20).length > 1 ? 'have' : 'has'} the 20 new trades a verdict needs.`))))));
    const wk = (x) => new Date(Date.parse(x) - (new Date(x).getUTCDay() + 6) % 7 * 864e5).toISOString().slice(0, 10), w = []; if (lv.length) for (let k = Date.parse(wk(lv[0].day)), i = 0; i < 8 && k >= Date.parse(wk(lv[lv.length - 1].day)); i++, k -= 6048e5) { const x = new Date(k).toISOString().slice(0, 10), q = lv.filter((t) => wk(t.day) === x); w.unshift({ d: x, n: q.length, usd: q.reduce((a, t) => a + t.usd, 0) }); }
    const c = chart(168, (Wd, H) => {
      const v = w.map((x) => x.usd), a = Math.min(0, ...v), b = Math.max(0, ...v), Y = sc(a, b, H - 44, 22), g = s('svg', { width: Wd, height: H, role: 'img', 'aria-label': 'Live result a week in dollars' }), bw = Wd / w.length;
      g.append(s('line', { x1: 0, x2: Wd, y1: Y(0), y2: Y(0), stroke: 'var(--t-3)' }));
      w.forEach((x, i) => { const y = v[i], cx = bw * (i + .5); g.append(s('rect', { x: cx - Math.min(20, bw * .36), width: Math.min(40, bw * .72), y: Math.min(Y(0), Y(y)), height: Math.max(2, Math.abs(Y(y) - Y(0))), rx: 3, fill: y >= 0 ? 'var(--t-up)' : 'var(--t-dn)' }), s('text', { class: 'l', x: cx, y: y >= 0 ? Y(y) - 7 : Y(y) + 16, 'text-anchor': 'middle' }, x.n ? usd(y, 1) : 'none'), (w.length < 6 || Wd > 600 || (w.length - 1 - i) % 2 === 0) && s('text', { x: cx, y: H - 4, 'text-anchor': 'middle' }, date(x.d))); });
      return g;
    });
    el.append(sect('The accounts', 'Each line runs from the loss limit on the left to the goal on the right. The thin mark is where the account started.', h('div.accts', { style: 'margin-top:14px' }, A.map(track)), source('live', 'board/board.json (the PC\u2019s own report)', A[0]?.src_t, 'The PC is off by choice, so these are the balances of its last report. A funded MFFU account starts at $0.')));
    if (w.length) el.append(sect('Live, week by week', `${w.reduce((a, x) => a + x.n, 0)} trades across every account, by the Monday of their week.`, c, source('live', 'trading/trades.json, live rows only', lv[0].day, 'Real MFFU fills of all five accounts at the prices the bot booked. The file also holds backtest and paper rows; they are left out. The account balance is the truth where the two differ.')));
    const ev = (d['nq/hubs/events.json']?.events || []).filter((e) => e.date >= new Date(Date.now() - 5 * 36e5).toISOString().slice(0, 10) && e.impact === 'high').slice(0, 4);
    el.append(h('div.cols', { style: 'margin-top:40px' },
      sect('Exposure right now', null, nums([['Open positions', 'None', 'in the PC\u2019s last report'], ['Money at risk', '0%', 'of every account'], ['Copies of one bet', `${A.filter((a) => !a.funded).length} evals`, 'take the same signals when on']]), link('renaissance/hub.html?id=risk', 'Open Risk')),
      sect('What is coming', null, ev.length ? h('div.rows', ev.map((e) => h('div.row', h('span', e.title), h('span.r', date(e.date)), h('small', `${wday(e.date).slice(0, 3)} ${e.time} ET`)))) : none('Nothing big on the list', 'The calendar file lists no big release ahead.'))));
  },
});
