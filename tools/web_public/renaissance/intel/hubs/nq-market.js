// 17 NQ MARKET INTELLIGENCE: one big picture of the last 30 sessions with the expected range of the next one, then where days turn, look-alike days, and what a forecast is worth.
import { hub, h, s, sect, nums, kind, source, link, sg, date, wday, chart, sc, ticks, probe, bars, lines, int, spark, none } from './_trade.js?v=1';
const MD = 'nq/markets_daily.json', TE = 'nq/hubs/terrain.json', PO = 'nq/ports.json', IM = 'nq/hubs/intermarket.json', TW = 'nq/hubs/twin_days.json', DP = 'nq/hubs/dayplan.json', VO = 'nq/hubs/vol.json', GA = 'nq/hubs/gamma.json', EV = 'nq/hubs/events.json';
export default hub('nq-market', {
  range: false, wide: true, files: [MD, TE, PO, IM, TW, DP, VO, GA, EV, '~days'], pfiles: [MD, TE],
  preview(d) { const r = d[MD]?.nq?.rows; if (!r) return 'Waiting for the daily bars.'; const a = r[r.length - 1], b = r[r.length - 2]; return [spark(r.map((x) => x[4])), `NQ ${sg(100 * (a[4] / b[4] - 1), 2, '%')} on ${date(a[0])}. Next session: about ${int(d[TE]?.expected?.pts || 0)} points either way.`]; },
  view(el, d) {
    const r = d[MD]?.nq?.rows || [], n = r.length, E = d[TE]?.expected, I = d[IM], P = d[PO], V = d[VO], G = d[GA];
    if (!n) { el.append(none('No daily bars yet', 'This hub needs nq/markets_daily.json.')); return; }
    const last = r[n - 1], pr = r[n - 2], vx = V?.latest?.vxn?.[1];
    el.append(h('section', h('p.big', `NQ closed ${date(last[0])} at ${int(last[4])}, ${sg(100 * (last[4] / pr[4] - 1), 2, '%')} on the day.`),
      h('p.lead', `${V?.level?.word === 'calm' ? 'The market is calm' : 'Volatility is ' + (V?.level?.word || 'unknown')}: VXN ${vx}. ${E ? `The next session is priced for about ${int(E.pts)} points either way (${sg(100 * E.pts / E.price, 1, '%').slice(1)}).` : ''}`)));
    const read = h('p.read', { 'aria-live': 'polite' }), say = (i) => { const x = r[i], y = r[i - 1]; read.replaceChildren(h('b', wday(x[0])), ` open ${int(x[1])}, high ${int(x[2])}, low ${int(x[3])}, close ${int(x[4])}${y ? `, ${sg(100 * (x[4] / y[4] - 1), 2, '%')}` : ''}. Range ${int(x[2] - x[3])} points.`); };
    const c = chart((W) => (W > 700 ? 380 : 320), (W, H) => {
      const hi = Math.max(...r.map((x) => x[2]), E ? E.price + E.pts : 0), lo = Math.min(...r.map((x) => x[3]), E ? E.price - E.pts : 1e9), R = 52, X = sc(0, n, 6, W - R - 34), Y = sc(lo, hi, H - 26, 10), bw = Math.max(3, (W - R - 40) / n * .62), g = s('svg', { width: W, height: H });
      for (const t of ticks(lo, hi, 5)) g.append(s('line', { x1: 0, x2: W - R, y1: Y(t), y2: Y(t), stroke: 'var(--t-line)' }), s('text', { x: W, y: Y(t) + 4, 'text-anchor': 'end' }, int(t)));
      if (E) { const x = X(n) + 4; g.append(s('rect', { x, width: 26, y: Y(E.price + E.pts), height: Y(E.price - E.pts) - Y(E.price + E.pts), rx: 4, fill: 'var(--t-vio)', opacity: .28 }), s('line', { x1: x, x2: x + 26, y1: Y(E.price), y2: Y(E.price), stroke: 'var(--t-vio)', 'stroke-width': 2 }), s('text', { x: x + 13, y: H - 6, 'text-anchor': 'middle' }, 'next')); }
      const cur = s('rect', { y: 4, height: H - 28, width: bw + 6, rx: 3, fill: 'var(--t-ink)', opacity: 0 }); g.append(cur);
      r.forEach((x, i) => { const up = x[4] >= x[1], k = up ? 'var(--t-up)' : 'var(--t-dn)', cx = X(i + .5); g.append(s('line', { x1: cx, x2: cx, y1: Y(x[2]), y2: Y(x[3]), stroke: k, 'stroke-width': 1.3 }), s('rect', { x: cx - bw / 2, width: bw, y: Y(Math.max(x[1], x[4])), height: Math.max(1.5, Math.abs(Y(x[1]) - Y(x[4]))), rx: 1, fill: k })); if (i % 7 === 1) g.append(s('text', { x: cx, y: H - 6, 'text-anchor': 'middle' }, date(x[0]))); });
      probe(g, 'NQ daily candles, the last 30 sessions', n, (x) => Math.floor((x - 6) / ((W - R - 40) / n)), (i) => { cur.setAttribute('x', X(i + .5) - bw / 2 - 3); cur.setAttribute('opacity', .1); say(i); });
      return g;
    });
    say(n - 1);
    el.append(h('section', { style: 'margin-top:20px' }, c, read, source('recorded', 'nq/markets_daily.json + nq/hubs/terrain.json', last[0], 'Finished sessions of the NQ future, never a live price. The violet block is an estimate: the next session\u2019s one-standard-deviation move that VXN implies.')));
    const rg = I?.forecast, sess = P?.normal;
    if (rg) el.append(sect('What kind of day comes next', 'The range can be forecast a little. The direction cannot.', nums([['Back and forth', `${Math.round(100 * rg.p.rotation)}%`], ['One-way trend', `${Math.round(100 * rg.p.trend)}%`], ['Shock', `${Math.round(100 * rg.p.shock)}%`], ['Expected range', `${int(rg.range)} pts`, `usually ${int(rg.range_lo)} to ${int(rg.range_hi)}`], ['Closes up', `${Math.round(100 * rg.pup)}%`, 'a coin flip: no edge']]),
      source('estimate', 'nq/hubs/intermarket.json', I.asof, I.method || 'A model fitted only on days before the one it judges.')));
    if (sess) {
      const nm = sess.high_at.map((x) => x.label.replace(/ \(.*/, '')), c2 = chart(190, (W, H) => { const g = s('svg', { width: W, height: H, role: 'img', 'aria-label': 'Share of days whose high or low was made in each session' }), bw = W / 5, mid = H / 2 - 4, k = (mid - 24) / Math.max(...sess.high_at.map((x) => x.pct), ...sess.low_at.map((x) => x.pct));
        nm.forEach((t, i) => { const a = sess.high_at[i].pct, b = sess.low_at[i].pct, x = i * bw + 5; g.append(s('rect', { x, width: bw - 10, y: mid - 10 - a * k, height: a * k, rx: 3, fill: 'var(--t-acc)' }), s('rect', { x, width: bw - 10, y: mid + 12, height: b * k, rx: 3, fill: 'var(--t-acc)', opacity: .45 }), s('text', { class: 'l', x: x + (bw - 10) / 2, y: mid - 15 - a * k, 'text-anchor': 'middle' }, `${a}%`), s('text', { class: 'l', x: x + (bw - 10) / 2, y: mid + 26 + b * k, 'text-anchor': 'middle' }, `${b}%`), s('text', { x: x + (bw - 10) / 2, y: mid + 5, 'text-anchor': 'middle' }, t)); }); return g; });
      el.append(sect('Where the day turns', 'Bars up: the session that made the day\u2019s high. Bars down: the session that made its low.', c2, h('p.lead', `A usual night covers ${int(sess.overnight)} points and a usual full day ${int(sess.day)}.`), source('recorded', 'nq/ports.json', sess.date, `The last ${sess.n_at} sessions; the usual sizes are the middle of the last ${sess.n}.`)));
    }
    const t = d[TW]; if (t?.twins) {
      const m = t.today.path.length; el.append(sect('Days that looked like this one', t.headline, lines([...t.twins.map((x) => ({ y: x.next, c: 'var(--t-3)', w: 1.5, o: .8 })), { y: t.today.path, c: 'var(--t-acc)', w: 2.6 }], { h: 210, zero: 0, fmt: (v) => sg(v, 1), label: 'Latest session and the day after each look-alike', xt: [[0, '6 PM'], [16, '2 AM'], [31, '9:30'], [44, '4 PM']], read: (i) => [h('b', `Latest: ${sg(t.today.path[i], 2)}`), ` of an average day\u2019s range. After the look-alikes: ${t.twins.map((x) => sg(x.next[i], 2)).join(', ')}.`] }),
        h('div.key', h('span', { style: '--c:var(--t-acc)' }, `Session of ${date(t.today.d)}`), h('span', { style: '--c:var(--t-3)' }, 'The day after each look-alike')), source('recorded', 'nq/hubs/twin_days.json', t.asof, `${t.score.hits} of ${t.score.tries} calls right since ${date(t.score.since)}; always saying "up" got ${t.score.always_up}. So this is context, not a signal.`)));
    }
    const D = d[DP]?.today || []; if (D.length) {
      const good = D.filter((x) => /better|beats/.test(x.why)), bad = D.filter((x) => /no edge/.test(x.v + x.why));
      el.append(sect('Which forecasts earn their place', `For ${wday(d[DP].plan.day)}. Each was judged only on days it had not seen.`, h('div.cols', { style: 'margin-top:18px' }, h('section', h('h3', 'Beat a plain guess'), h('div.rows', good.slice(0, 7).map((x) => h('div.row', h('span', x.k.replace('London plan: ', '')), h('span.r', x.v.split(',')[0].replace(/ \(.*/, '')), h('small', x.why))))), h('section', h('h3', 'No better than a plain guess'), h('div.rows', bad.map((x) => h('div.row', h('span', x.k.replace('London plan: ', '')), h('small', x.v.replace(/ \(\$.*?\)/, '') + (/no edge/.test(x.v) ? '' : '. No edge.'))))))), source('estimate', 'nq/hubs/dayplan.json', d[DP].asof, d[DP].method)));
    }
    if (G) el.append(sect('Under the surface', null, nums([['Dealer gamma', `${sg(G.last.gex, 1)} bn`, G.regime.say.toLowerCase()], ['VIX', V?.latest?.vix?.[1], V?.term?.shape === 'contango' ? 'calm now, less calm later' : V?.term?.shape], ['NQ against ES', sg(P?.normal?.esnq?.nq_5d - P?.normal?.esnq?.es_5d, 1, '%'), 'NQ ahead over 5 days'], ['Daily range', `${int(d[MD].nq.atr14)} pts`, 'average of 14 sessions']]), source('recorded', 'nq/hubs/gamma.json, vol.json, ports.json', G.last.date, G.regime.why), link('atlaslab/index.html', 'Open ATLAS Research')));
  },
});
