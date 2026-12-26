// 19 TRADING BEHAVIOR: a quiet page about process. What was done by hand, what was missed and why, what comes after losses. Counts only: no mind reading.
import { hub, h, s, sect, nums, kind, source, link, usd, sg, tone, date, stats, trades, within, rangeNote, bars, liveTrades, seg, int, corr, sparkbars, none, fill, signals, LIVE } from './_trade.js?v=2';
const ML = 'nq/missed_ledger.json', WR = LIVE;
const mine = () => { try { return Object.values(JSON.parse(localStorage.getItem('journal.v1') || 'null')?.entries || {}); } catch { return []; } };
export default hub('trading-behavior', {
  files: [ML, WR, '~trades'], pfiles: [ML],
  preview(d) { const m = d[ML]; if (!m) return 'Waiting for the signal record.'; const w = Object.values(m.weeks); return [sparkbars(w.map((x) => x.signals), () => 'var(--t-acc)'), `${m.taken} of ${m.signals} signals were taken live. The rest have a reason.`]; },
  view(el, d, ctx) {
    const M = d[ML], g = M?.taken_gap || {}, hand = Object.entries(g).filter(([k]) => /hand/.test(k)).reduce((a, [, v]) => ({ n: a.n + v.n, usd: a.usd + v.usd }), { n: 0, usd: 0 });
    el.append(h('section', h('p.big', hand.n ? `Closing or moving a trade by hand cost ${usd(-hand.usd)} over ${hand.n} trades.` : 'What your hands and the bots did, counted.'), h('p.lead', hand.n ? `That is the live result against what the same trades made when left alone, since ${date(M.since)}. ${hand.n} trades is a small number: it says what happened, not what always happens.` : '')));
    if (M) {
      const c = Object.entries(M.by_cause).filter(([k]) => k !== 'taken').sort((a, b) => b[1].n - a[1].n), short = { pc_off: 'PC or bot was off', rule_block: 'Blocked by a rule, on purpose', not_live_yet: 'That lane was not switched on', unknown: 'No record either way', platform_bug: 'The platform refused the order', not_armed: 'Bot was not armed', data_gap: 'A hole in the price feed', late_hold: 'Seen too late, not chased', unseen: 'No live record yet' };
      el.append(sect('Signals that did not become trades', `The rules gave ${M.signals} signals since ${date(M.since)}. ${M.taken} were taken. What happened to the other ${M.signals - M.taken}:`, bars(c.map(([k, v]) => ({ k: short[k] || M.causes[k] || k, n: v.n, unit: v.n === 1 ? 'signal' : 'signals', v: v.usd })), (v) => usd(v, 1)),
        h('p.lead', { style: 'margin-top:12px' }, `Dollars = what those signals went on to make in the test. Below zero means missing them was luck. Leaving out what a rule or a switched-off lane blocked, the real misses ${M.real_miss_usd < 0 ? `saved ${usd(-M.real_miss_usd)}` : `cost ${usd(M.real_miss_usd)}`}; that was not a plan.`), source('recorded', 'nq/missed_ledger.json', M.made, M.what)));
    }
    const w = within(trades(d['~trades']), ctx.range, undefined, 60), slot = h('div'); let bot = 'LIT';
    const draw = () => {
      const T = w.rows.filter((t) => t.bot === bot), by = [[], [], [], []], day = new Map(); let run = 0; for (const t of T) { by[Math.min(3, run)].push(t.r); run = t.r < -.05 ? run + 1 : t.r > .05 ? 0 : run; day.set(t.day, (day.get(t.day) || []).concat(t.r)); }
      const S = by.map(stats), names = ['After a win or a start', 'After 1 loss in a row', 'After 2 in a row', 'After 3 or more'], first = [], second = []; for (const r of day.values()) { first.push(r[0]); if (r[1] != null) second.push(r[1]); }
      const f = stats(first), z = stats(second), sep = S[3].n > 19 && (S[3].lo > S[0].hi || S[3].hi < S[0].lo);
      fill(slot, bars(S.map((q, i) => ({ k: names[i], n: q.n, v: q.avg, lo: q.lo, hi: q.hi, few: q.n < 20 })).filter((x) => x.n), (v) => sg(v, 2, 'R')), h('p.lead', { style: 'margin-top:12px' }, sep ? 'The trade after a losing streak has differed from the rest by more than luck explains in this record.' : 'The likely ranges overlap: a losing streak says nothing reliable about the next trade. No reason to skip it, none to double it.'),
        second.length > 10 && h('div', { style: 'margin-top:28px' }, h('h3', 'First trade of the day against the second'), bars([{ k: 'First', n: f.n, v: f.avg, lo: f.lo, hi: f.hi }, { k: 'Second', n: z.n, v: z.avg, lo: z.lo, hi: z.hi, few: z.n < 20 }], (v) => sg(v, 2, 'R'))));
    }; draw();
    el.append(sect('Does a losing streak change the next trade?', null, rangeNote(w), seg('Which bot', [['LIT', 'LIT'], ['ATLAS', 'ATLAS']], bot, (v) => { bot = v; draw(); }), slot, source('tested', d['~trades']?.source, d['~trades']?.asof, 'Average result of the next trade, in R, with the range the true average likely sits in (95%).')));
    const L = liveTrades(d[WR]), P = (f) => { const x = L.filter(f), s = x.reduce((a, t) => a + t.usd, 0); return { n: x.length, s }; };
    if (L.length) { const slots = [['2 to 5 AM', (t) => t.mod < 300], ['5 to 9:30 AM', (t) => t.mod >= 300 && t.mod < 570], ['9:30 AM to noon', (t) => t.mod >= 570 && t.mod < 720], ['Afternoon', (t) => t.mod >= 720]].map(([k, f]) => ({ k, ...P(f) })).filter((x) => x.n);
      el.append(sect('Your live trades by the clock', `${L.length} trades since ${date(L[L.length - 1].day)}, but only ${signals(L)} separate signals: the same trade is copied to several accounts. Too few to judge an hour; shown so it can be watched as it grows.`, bars(slots.map((x) => ({ k: x.k, n: x.n, v: x.s, few: true })), (v) => usd(v, 1)), source('live', 'trading/trades.json, live rows only', L[0].day, 'Booked dollars of every listed live trade, by entry time in New York.'))); }
    const J = mine(), cnt = (k, v) => J.filter((e) => e[k] === v).length;
    el.append(sect('What you wrote down', null, J.length ? nums([['Trades rated', J.length, 'on this phone'], ['Followed the plan', cnt('rating', 'plan')], ['Hesitated', cnt('rating', 'hesitated')], ['Interfered', cnt('rating', 'interfered')]]) : none('No ratings on this phone yet', 'Rate a trade in the Journal (followed the plan, hesitated, interfered) and this part compares the three in dollars. It stays on your phone.'), link('journal/index.html', 'Rate trades in the Journal')));
    el.append(sect('Not measured yet', null, h('p.lead', 'Sleep, preparation and how busy the day was could matter. Nothing records them next to a trade, so nothing is claimed. They need one tap a day in the Planner.')));
  },
});
