/* KALSHI LAB, the agency floor (#/floor). Each strategy is a desk: its real record, its honest dollars a week, today's paper bets and why, the road to
 * a proven edge. js/desks.js = its numbers, js/scene.js = the 3D floor. It asks Kalshi for nothing: Kalshi answers browsers only from its own site
 * (403 for every other page), so odds here are the ones our scanner recorded, each with its time, and a link opens the live ones there. */
import * as M from './model.js?v=1';
import * as C from './charts.js?v=1';
import * as K from './desks.js?v=1';
const { h, s } = C, { pct, cents, usd, int, num } = M;
const UI = { bank: '100' };
let S = null, sEl = null, tried = false;                                        // the 3D floor is kept between draws

const c1 = (v, sign = true) => v === null ? '–' : cents(v / 100, Math.abs(v) < 10 ? 1 : 0, sign);
const val = (t, v) => t.unit === 'c' ? c1(v) : pct(v, 0, true);
const each = t => t.unit === 'c' ? 'a contract' : 'per $1 bet';
const range = t => t.lo === null || t.hi === null ? null : `${val(t, t.lo)} to ${val(t, t.hi)}`;
const plural = (n, w) => int(n) + ' ' + w + (n === 1 ? '' : 's');
const tone = v => num(v) === null || Math.abs(v) < .005 ? '' : v > 0 ? 'up' : 'dn';
const status = d => d.verdict === 'dead' && d.running ? 'Closed, still measured' : K.VERDICTS[d.verdict];
const ct = t => String(t).replace(/(\d)c\b/g, '$1¢');
const lower = t => t.charAt(0).toLowerCase() + t.slice(1), upper = t => t.charAt(0).toUpperCase() + t.slice(1);

export function data(D) {
  const F = D.files, st = (F.paper && F.paper.stats) || {}, l = K.desks(F.strategies && F.strategies.strategies, F.ranking, D.trades, D.positions, F.paper && F.paper.byStrategy);
  for (const d of l) d.tag = [status(d), d.running && d.verdict !== 'dead' ? 'in the scanner' : null, plural(d.settled, 'settled paper bet')].filter(Boolean).join(', ');
  for (const d of l) d.big = d.test ? val(d.test, d.test.v) : '';
  const top = K.lead(l); return { l, top, fc: st.forecast, settled: l.reduce((a, d) => a + d.settled, 0), older: l.reduce((a, d) => a + (d.older ? d.older.n : 0), 0), net: l.reduce((a, d) => a + d.net, 0), paper: l.filter(d => d.verdict === 'paper'), proven: l.filter(d => d.verdict === 'paper' && K.proven(d, st.forecast)) };
}

/* the bar of a tested result against zero */
function bar(t, m) {
  const X = v => 50 + Math.max(-1, Math.min(1, v / m)) * 48, e = h('span', 'rb'); e.setAttribute('aria-hidden', 'true'); if (!t) { e.classList.add('none'); return e; }
  const put = (a, b, c) => { if (b - a < .2) return; const i = h('i', c); i.style.left = a + '%'; i.style.width = b - a + '%'; e.append(i); };
  if (t.lo !== null && t.hi !== null) { put(X(t.lo), Math.min(50, X(t.hi)), 'dnb'); put(Math.max(50, X(t.lo)), X(t.hi), 'upb'); }
  const k = h('b', t.v > 0 ? 'upb' : 'dnb'); k.style.left = X(t.v) + '%'; e.append(k); return e;
}
const scaleOf = l => Object.fromEntries(['c', '%'].map(u => [u, Math.max(u === 'c' ? 4 : 10, ...l.filter(d => d.test && d.test.unit === u).flatMap(d => [Math.abs(d.test.v) * 1.25, Math.min(Math.abs(d.test.hi ?? 0), Math.abs(d.test.v) * 2.2)]))]));

function seg(cls, name, opts, cur, set) {
  const e = h('div', 'seg ' + cls, opts.map(([k, t]) => { const b = h('button', '', t); b.type = 'button'; b.id = 'sg-' + name.charAt(0).toLowerCase() + k; b.setAttribute('aria-pressed', k === cur); b.addEventListener('click', () => set(k)); return b; }));
  e.style.gridTemplateColumns = `repeat(${opts.length}, 1fr)`; e.setAttribute('role', 'group'); e.setAttribute('aria-label', name); return e;
}

/* ---- the board: honest dollars a week */
function board(X, redraw, ctx) {
  const m = scaleOf(X.l), B = UI.bank, money = X.l.some(d => d.perWeek), live = X.l.filter(d => d.verdict !== 'dead'), dead = X.l.filter(d => d.verdict === 'dead');
  const row = d => {
    const w = d.perWeek && d.perWeek[B], r = d.ifReal && d.ifReal[B], a = h('a', 'desk ' + d.verdict); a.href = '#/floor/' + encodeURIComponent(d.id);
    const rec = d.settled ? `${plural(d.settled, 'paper bet')}, ${d.won} won` : d.verdict === 'paper' ? '0 bets settled' : null, old = d.older && d.older.n + d.older.open ? `${plural(d.older.n + d.older.open, 'older-version bet')}, counted apart` : null;
    a.append(h('span', 'd-l' + (d.running ? ' on' : '')), h('span', 'd-n', h('b', '', d.name), h('small', '', [status(d), rec, old].filter(Boolean).join('. '))),
      h('span', 'd-m', money ? [h('b', w ? tone(w.mid) : 'nil', w ? usd(w.mid, true) : 'Not rated'), r && !(w && w.mid) ? h('small', '', usd(r.mid) + ' if real') : null] : d.test ? [h('b', '', val(d.test, d.test.v)), h('small', '', 'in tests')] : [h('b', 'nil', d.seen ? 'Rare' : 'Not tested')]),
      h('span', 'd-b', bar(d.test, d.test ? m[d.test.unit] : 1), h('small', '', d.test ? (money ? `Tested ${val(d.test, d.test.v)} ${each(d.test)}` : each(d.test).replace(/^./, c => c.toUpperCase())) + (range(d.test) ? `, range ${range(d.test)}` : '') + (d.half ? '. Newer half only, the older half lost' : '') : d.seen ? `Seen ${int(d.seen.n)} times${d.seen.c === null ? '' : `, usually ${d.seen.c}¢ each`}` : 'No tested result recorded')));
    a.setAttribute('aria-label', `${d.name}. ${d.tag}. ${money ? (w ? usd(w.mid, true) + ' a week on $' + B : 'Not rated in dollars') + '. ' : ''}${d.test ? `Tested ${val(d.test, d.test.v)} ${each(d.test)}${range(d.test) ? ', range ' + range(d.test) : ''}` : 'No tested result'}. Open the desk`); return a;
  };
  const sum = X.paper.reduce((q, d) => { const w = d.perWeek && d.perWeek[B]; return w ? { mid: q.mid + w.mid, low: q.low + (w.low ?? w.mid), n: q.n + 1 } : q; }, { mid: 0, low: 0, n: 0 });
  const top = h('div', 'b-top', h('div', '', h('h2', '', money ? 'Honest dollars a week' : 'What each desk has shown'),
    money ? h('p', 'b-say', h('strong', tone(sum.mid), usd(sum.mid, true)), h('span', '', ` a week on $${int(+B)} is our estimate for ${sum.n === 1 ? 'the one desk' : `the ${int(sum.n)} desks`} ${sum.n < X.paper.length ? 'rated so far' : 'still in the test'}. The low end says `), h('span', 'nb', usd(sum.low, true)), h('span', '', `. Earned so far: ${X.settled && ctx.D.acc && ctx.D.acc.start ? `${usd(X.net / ctx.D.acc.start * +B, true)} on paper` : '$0.00'}.`)) : h('p', 'quiet', 'Past tests, after fees. Dollars a week are not worked out yet.')),
    money ? seg('bank', 'Bankroll', [['100', '$100'], ['1000', '$1,000']], B, k => { UI.bank = k; redraw(); }) : null);
  const c = h('section', 'card wide board', top), paper = live.filter(d => d.verdict === 'paper').length, cut = Math.max(paper, 5), rest = live.length - cut > 1 ? live.slice(cut) : [];
  const fold = (key, t, l) => { const x = h('details', 'shut', h('summary', '', t), h('div', 'desks', l.map(row))); x.open = !!UI[key]; x.addEventListener('toggle', () => { UI[key] = x.open; }); return x; };
  c.append(h('div', 'desks', (rest.length ? live.slice(0, cut) : live).map(row))); if (rest.length) c.append(fold('more', `${plural(rest.length, 'more desk')}: watched, no bets`, rest));
  if (dead.length) c.append(fold('shut', `${plural(dead.length, 'closed desk')}: not worth a bet`, dead));
  c.append(h('p', 'gkey', h('span', '', h('i', 'lampk'), 'In the scanner'), h('span', '', h('i', 'be'), 'Break-even'), h('span', '', h('i', 'bn'), '95% range'), h('span', '', h('i', 'dt'), 'Tested result')));
  if (money) c.append(h('p', 'quiet fine', `Honest means the tested edge is cut in half, the bet is one contract for each $100, and never more than 2% or a quarter of what is on offer.${C.day ? ` Ranked ${stampOf(ctx.D.files.ranking && ctx.D.files.ranking.at)}.` : ''}`));
  return c;
}
const stampOf = v => /^\d{4}-\d\d-\d\d$/.test(String(v)) ? new Date(v + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : K.when(v) === null ? 'at an unrecorded time' : C.stamp(K.when(v));

/* ---- today */
function whyOf(D, t) { const o = D.opps.find(x => x.id === t.id || (t.raw && x.id === t.raw.id)); return (t.raw && (t.raw.why || t.raw.reason)) || (o && (o.raw.why || o.raw.reason)) || null; }
function bet(D, t, X) {
  const done = t.pnl !== null, o = D.opps.find(q => q.id === t.id), now = o ? o.price : null, d = X.l.find(q => q.id === t.strategy), why = whyOf(D, t) || (d && d.why), url = K.series(t.raw && (t.raw.ticker || (t.raw.legs && t.raw.legs[0] && t.raw.legs[0].ticker) || t.raw.event));
  const kv = [['Paid', cents(t.price)], ['Our chance', cents(t.fair)], done ? ['Result', h('span', tone(t.pnl), `${pct(t.pnl / (D.acc ? D.acc.start : 100) * 100, 2, true)}`)] : ['Price at the last scan', now === null ? (t.mark !== null ? cents(t.mark) : null) : cents(now)], done ? null : ['Result in', M.until(t.settles, D.now)]].filter(r => r && r[1] !== null && r[1] !== '–');
  return h('li', 'bet', h('div', 'bt', h('b', '', t.title), h('span', 'side-t ' + (t.side === 'YES' ? 'yes' : t.side === 'NO' ? 'no' : ''), t.side === 'SET' ? 'The set' : t.side)), h('small', '', [t.contract && t.contract !== t.title ? t.contract : null, t.q !== null ? plural(t.q, 'contract') : null, D.sname(t.strategy)].filter(Boolean).join(', ')),
    h('dl', 'odds', kv.map(r => h('div', '', h('dt', '', r[0]), h('dd', '', r[1])))), why ? h('p', '', ct(why)) : null, url ? live(url) : null);
}
const live = u => { const a = h('a', 'more', 'See the source price on Kalshi (paper test, not a tip)'); a.href = 'https://kalshi.com/markets/' + u; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a; };
export const liveLink = o => { const u = K.series(o.ticker || o.event); return u ? live(u) : null; };
function day(D, X, ctx) {
  const T = K.today(D.trades, D.positions, D.now), all = [...T.open, ...T.done], c = h('section', 'card today', h('div', 'ch', h('h2', '', 'Today on paper')));
  if (all.length) c.append(h('ul', 'bets', all.slice(0, 12).map(t => bet(D, t, X))));
  else {
    const sc = (D.files.scan && D.files.scan.scanned) || {}, n = num(sc.markets), k = D.opps.length;
    c.append(h('p', 'lead', 'No paper bet today.'), h('p', 'quiet', n ? `The last scan checked ${int(n)} contracts, ${M.ago(D.scanAt, D.now)}. ${k ? `${int(k)} came close and ${D.opps.some(o => o.decision === 'PAPER') ? 'the rest ' : 'all of them '}lost to costs or doubt.` : 'None came close.'}` : 'The scanner has not written a scan yet.'));
  }
  const cl = X.l.find(d => d.id === K.CLOCK && d.verdict !== 'dead' && d.running), w = cl ? K.windows(D.now) : [];
  if (w.length) {
    const ats = [...new Set(w.map(q => q.at))].slice(0, 4), dayOf = a => K.dayKey(a) === K.dayKey(D.now) ? 'Today' : new Date(a).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'America/New_York' });
    c.append(h('div', 'next', h('h3', '', 'Next clock tests'), h('ol', '', ats.map(a => h('li', '', h('time', '', h('b', '', C.clock(a) + ' ET'), h('small', '', dayOf(a))), h('span', '', upper(w.filter(q => q.at === a).map(q => lower(q.t)).join(', ')))))), h('p', 'quiet', 'Bought on paper up to 70¢, one contract for every $100, if the scanner runs then. Held 15 minutes.')));
  }
  return c;
}
function close(D, ctx) {
  const seen = new Set(), l = M.sortOpps(D.opps.filter(x => !x.closed), 'best').filter(o => !seen.has(o.event) && seen.add(o.event)).slice(0, 3);
  const c = h('section', 'card near', h('div', 'ch', h('h2', '', 'Closest odds'), h('p', '', l.length ? `Recorded ${M.ago(D.scanAt, D.now)}, not live: Kalshi gives live prices only on its own site.` : null)));
  if (l.length) c.append(h('div', 'opps', l.map(o => ctx.row(o, ctx.spanOf(l)))), ctx.gaugeKey(ctx.spanOf(l)), ctx.link('Open the scanner', 'scan'));
  else c.append(h('div', 'empty', h('b', '', 'No open odds recorded'), h('p', '', 'They come back with the next scan.')));
  return c;
}

/* ---- the next releases: what the price says, and the public nowcast beside it */
function next(D) {
  const cal = D.files.econ_calendar, l = K.releases(cal, D.now); if (!l.length) return null;
  const say = (n, big, t) => h('span', 'r-v', h('small', '', n), h('b', '', big), h('span', '', t));
  const row = r => h('li', '', h('time', '', h('b', '', new Date(r.at).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'America/New_York' })), h('small', '', C.clock(r.at) + ' ET')), h('span', 'r-n', h('b', '', r.name), h('small', '', r.about)),
    r.chance === null ? say('The price', '–', 'no price recorded') : say('The price', pct(r.chance, 0), 'chance: ' + r.line.replace(/ -(?=\d)/g, ' −')),
    r.now ? say('The nowcast', r.now.chance === null ? r.now.value : pct(r.now.chance, 0), (r.now.chance === null ? '' : `chance of the same. It expects ${r.now.value}. `) + (r.now.closer === 'price' ? `On average over ${int(r.now.n)} past releases, the price was closer.` : r.now.closer ? `On average over ${int(r.now.n)} past releases, it was closer than the price.` : 'Not compared with past prices.')) : h('span', 'r-v r-0', h('small', '', 'No nowcast in our file')));
  const c = h('section', 'card wide rel', h('div', 'ch', h('h2', '', 'Next releases'), h('p', '', `Prices recorded ${M.ago(K.when(cal.at), D.now)}, not live.`)), h('ol', '', l.slice(0, 3).map(row)));
  if (l.length > 3) { const x = h('details', 'shut', h('summary', '', plural(l.length - 3, 'more release')), h('ol', '', l.slice(3).map(row))); x.open = !!UI.rel; x.addEventListener('toggle', () => { UI.rel = x.open; }); c.append(x); }
  const src = [...new Set(l.filter(r => r.now && r.now.source).map(r => r.now.source))]; c.append(h('p', 'quiet fine', `A nowcast is a public running estimate${src.length ? ` (${src.join(', ')})` : ''}. ${typeof cal.note === 'string' ? cal.note : ''}`)); return c;
}

/* ---- the road */
export function lamps(d) { const e = h('div', 'lamps'); e.setAttribute('role', 'img'); e.setAttribute('aria-label', `${d ? d.settled : 0} of ${K.GOAL.bets} settled paper bets`); const r = d ? d.results.slice(-100) : []; for (let i = 0; i < 100; i++) e.append(h('i', i < r.length ? (r[i] ? 'w' : 'l') : '')); return e; }
function road(D, X, ctx, redraw) {
  const d = X.top, G = K.gates(d, X.fc), next = G.findIndex(g => !g.ok), left = d ? K.GOAL.bets - d.settled : null, wk = d && d.week && left > 0 ? Math.ceil(left / d.week) : null;
  const c = h('section', 'card wide road'), own = ctx.bal(), cur = UI.road || '100', ask = cur === 'own' && !own, start = cur === 'own' ? own || 100 : +cur, Z = K.size(d, start), any = K.size(d, 1000), rec = K.record(d);
  const l = h('ol', 'gates', G.map((g, i) => h('li', g.ok ? 'ok' : i === next ? 'now' : '', h('b', '', g.t), h('span', '', g.ok ? 'Done' : g.goal ? `${int(g.now)} of ${int(g.goal)}` : 'Not yet'))), h('li', 'last', h('b', '', 'Then it is your decision'), h('span', '', 'Not before')));
  c.append(h('div', 'r-g', h('h2', '', 'The road to a proven edge'), h('p', 'quiet', d ? `${d.name} is furthest along.${wk ? ` At ${int(d.week)} bets a week, 100 bets take about ${plural(wk, 'more week')}.` : ''}` : 'No desk is in the paper test right now.'), lamps(d), l, any ? luck(d, any, rec) : null));
  const b = h('div', 'r-m'); c.append(b); b.append(h('h2', '', 'How big is one bet?'));
  if (!any) { b.append(h('div', 'empty', h('b', '', d && d.test && d.test.v > 0 ? 'Not worked out' : 'Zero'), h('p', '', d && d.test && d.test.v > 0 ? `${d.name} has no recorded bet count or price yet, so there is nothing to size from.` : 'No desk in the paper test has a tested edge after fees, and without an edge no bet size makes money.'))); return c; }
  b.append(seg('bank', 'Start with', [['100', '$100'], ['1000', '$1,000'], ['own', 'Mine']], cur, k => { UI.road = k; redraw(); }));
  if (ask) { b.append(ctx.balance(), h('p', 'quiet fine', 'Stays on this phone. It is never sent anywhere.')); return c; }
  const n = Z.bet.count, why = ct(Z.bet.why);
  b.append(h('p', 'each', h('strong', '', n ? plural(n, 'contract') : 'No bet'), h('span', '', n ? `about ${usd(Z.bet.dollars)} on paper` : '')), h('p', 'quiet', why));
  const W = Z.worlds; if (!W) return c;
  b.append(h('h3', '', `A year from ${dol(start)}`), chart(W, start, 20), h('ul', 'wl', W.map(w => h('li', 'w-' + w.id, h('i'), h('span', '', w.t), h('b', '', dol(start * w.end.p50)), h('small', '', `${dol(start * w.end.p5)} to ${dol(start * w.end.p95)} in 9 of 10 tries. Hits the stop: ${share(w.stopped)}.`)))),
    h('h3', '', 'Double or half first?'), h('ul', 'race', W.map(w => { const i = h('i'), u = h('u'), t = h('span', 'rt', i, u); i.style.width = w.doubled + '%'; u.style.width = w.halved + '%'; t.setAttribute('aria-hidden', 'true'); return h('li', '', h('span', '', w.t), h('b', '', `Doubles ${share(w.doubled)}, halves ${share(w.halved)}`), t); })), h('p', 'quiet', 'Within 3 years, without the stop. The rest does neither.'),
    h('p', 'quiet fine', `Simulated, not a forecast: ${int(d.week)} bets a week at ${cents(d.price)}, fees in, every fill made. Shaded: 9 of 10 tries if the past test was right. ${dol(start * .8)}, 20% under the best point, stops all new bets.`));
  return c;
}
const share = v => v === null ? '–' : v > 99.5 ? 'over 99%' : v < .5 ? 'under 1%' : pct(v, 0);
/* luck or skill, and when to stop */
function luck(d, Z, rec) {
  const need = Z.worlds ? Z.worlds.filter(w => w.need).map(w => [w.t, `${int(w.need.bets)} bets, ${plural(w.need.weeks, 'week')}`]) : [];
  return h('div', 'luck', h('h2', '', 'Luck or skill?'), h('p', 'quiet', `Nobody can tell yet. Someone who gave this idea 1 chance in 10 before the test should now give it about ${pct(Z.doubt * 100, 0)}. We tried 146 ideas, so a few good-looking tests are expected by luck alone.`),
    need.length ? [h('h3', '', 'Bets needed to know'), kvl(need)] : null,
    h('h3', '', 'When to stop'), h('ul', 'plain', rec && rec.at100 >= 0 ? h('li', '', `${int(rec.at100)} wins or fewer in the first 100 bets.`) : null, h('li', '', 'The account is 20% under its best point.'), d.kill ? h('li', '', upper(ct(d.kill))) : null),
    rec && d.settled ? h('p', rec.state === 'stop' || rec.watch.stop ? 'note bad' : 'note', rec.watch.stop && rec.state !== 'stop' ? 'Stop: it was ahead of luck and has lost that lead.' : rec.line) : null);
}
const kvl = rows => h('dl', 'kv list', rows.map(r => h('div', '', h('dt', '', r[0]), h('dd', '', r[1]))));
const dol = v => v >= 10 ? '$' + int(v) : usd(v);                                   // simulated: cents would claim too much
const smooth = f => f.map((q, i) => { const k = Math.min(2, i, f.length - 1 - i), l = f.slice(i - k, i + k + 1), o = { x: q.x }; for (const c of ['p5', 'p50', 'p95']) o[c] = l.reduce((a, b) => a + b[c], 0) / l.length; return o; });
function chart(W, start, stop) {
  return C.box(w => w > 520 ? 300 : 250, (g, w, H) => {
    const all = W.flatMap(q => [q.end.p50]).concat([1 - stop / 100, 1, W[0].end.p95, W[0].end.p5]), a = Math.min(...all) - .05, b = Math.max(...all) + .05, L = 4, R = 64, T = 10, B = 42, n = W[0].fan[W[0].fan.length - 1].x, X = x => L + x / n * (w - L - R), Y = v => T + (b - Math.min(b, Math.max(a, v))) / (b - a) * (H - T - B);
    const cid = 'rc' + Math.round(w), t = smooth(W[0].fan);
    g.append(s('path', { d: t.map((q, i) => (i ? 'L' : 'M') + X(q.x).toFixed(1) + ' ' + Y(q.p95).toFixed(1)).join('') + [...t].reverse().map(q => 'L' + X(q.x).toFixed(1) + ' ' + Y(q.p5).toFixed(1)).join('') + 'Z', class: 'fan-o', id: cid }));
    g.append(s('line', { x1: L, x2: w - R, y1: Y(1), y2: Y(1), class: 'zero' }), s('line', { x1: L, x2: w - R, y1: Y(1 - stop / 100), y2: Y(1 - stop / 100), class: 'ref stop' }), s('text', { x: L + 4, y: Y(1 - stop / 100) + 17, class: 'ax' }, 'Stop at ' + dol(start * (1 - stop / 100))));
    const ends = W.map(q => ({ q, y: Y(q.end.p50) })).sort((m, k) => m.y - k.y); ends.forEach((e, i) => { if (i && e.y - ends[i - 1].y < 18) e.y = ends[i - 1].y + 18; });
    for (const { q, y } of ends) g.append(s('path', { d: smooth(q.fan).map((p, i) => (i ? 'L' : 'M') + X(p.x).toFixed(1) + ' ' + Y(p.p50).toFixed(1)).join(''), class: 'ln ln-' + q.id }), s('circle', { cx: X(n), cy: Y(q.end.p50), r: 4.5, class: 'ring en-' + q.id }), s('text', { x: X(n) + 11, y: y + 5, class: 'lb' }, dol(start * q.end.p50)));
    g.append(s('text', { x: L, y: H - 5, class: 'ax' }, 'Now'), s('text', { x: X(n), y: H - 5, class: 'ax', 'text-anchor': 'end' }, '1 year'));
  }, `Typical ending of a year from ${dol(start)}: ` + W.map(q => `${lower(q.t)}, ${dol(start * q.end.p50)}`).join('; '));
}

/* ---- the view */
function show3d(X, ctx) {
  if (!sEl) { sEl = h('div', 'stage'); sEl.setAttribute('role', 'img'); }
  sEl.setAttribute('aria-label', `The floor: ${plural(X.l.length, 'desk')}, ${int(X.l.filter(d => d.running).length)} with the lamp on. The board below has the same facts.`);
  if (S) S.set(X.l, X.top ? X.top.results : []);
  else if (!tried) { tried = true; import('./scene.js?v=1').then(m => { S = m.stage(sEl, id => ctx.go('floor/' + encodeURIComponent(id))); S.set(X.l, X.top ? X.top.results : []); }).catch(() => { S = null; sEl.replaceChildren(); sEl.classList.add('off'); }); }
  return sEl;
}
export function view(ctx) {
  const D = ctx.D, X = data(D), redraw = ctx.draw, on = X.l.filter(d => d.running).length, n = X.settled;
  if (!X.l.length) return [h('section', 'f-hero', h('h2', '', 'The floor is empty'), h('p', '', 'Every strategy gets a desk here once the paper engine has written its files.')), day(D, X, ctx)].map(e => { e.classList.add('card', 'wide'); return e; });
  const t = X.proven.length ? (X.proven.length === 1 ? `${X.proven[0].name} passed its paper test.` : `${int(X.proven.length)} desks passed their paper test.`) : n ? 'Still no proven edge.' : 'No proven edge yet.';
  const stale = D.scanAt !== null && D.now - D.scanAt > 6 * 36e5 ? ` The last scan is ${M.ago(D.scanAt, D.now).replace(' ago', '')} old.` : '';
  const hero = h('section', 'f-hero wide', h('div', 'f-t', h('h2', '', t), h('p', '', `${plural(n, 'settled paper bet')}${X.older ? `, and ${int(X.older)} under an older version, counted apart` : ''}. ${on ? `${int(on)} of ${plural(X.l.length, 'desk')} ${on === 1 ? 'is' : 'are'} in the scanner.` : 'No desk is in the scanner.'} No real money is in play.${stale}`)), show3d(X, ctx));
  if (X.l.length) hero.append(h('p', 'cap', h('span', '', 'Lamp on: in the scanner.'), h('span', '', 'Steps: how strong the proof is.'), h('span', '', X.top ? `Wall: ${int(X.top.settled)} of 100 bets for ${X.top.name}.` : 'Wall: 0 of 100 bets.')));
  return [hero, board(X, redraw, ctx), day(D, X, ctx), close(D, ctx), next(D), road(D, X, ctx, redraw)].filter(Boolean);
}

/* ---- one desk, in the sheet */
export function desk(ctx, id) {
  const D = ctx.D, X = data(D), d = X.l.find(q => q.id === id); if (!d) return null;
  const m = scaleOf(X.l), E = D.acc ? D.acc.start : 100, t = d.test, bankRow = k => { const w = d.perWeek && d.perWeek[k], r = d.ifReal && d.ifReal[k]; return [`A week on $${int(+k)}`, w ? h('span', '', h('span', tone(w.mid), usd(w.mid, true)), r && !w.mid ? ` (${usd(r.mid)} if the test was right)` : w.low !== null && w.mid ? ` (low end ${usd(w.low, true)})` : '') : 'Not rated']; };
  const mine = K.today(D.trades, D.positions, D.now), bets = [...mine.open, ...mine.done].filter(q => q.strategy === id);
  const sec = (n, ...k) => h('section', '', h('h3', '', n), ...k);
  return { title: d.name, sub: d.tag.split(', ').slice(0, -1).join(', '), body: [
    h('div', 's-dec', h('strong', '', d.settled ? plural(d.settled, 'settled paper bet') : 'No settled paper bet yet'), h('span', tone(d.net), d.settled ? pct(d.net / E * 100, 2, true) + ' of the account' : 'Nothing earned, nothing lost'), d.says ? h('p', '', ct(d.says)) : null),
    d.older && d.older.n + d.older.open ? h('p', 'note', `Older version, counted apart: ${plural(d.older.n, 'settled bet')}${d.older.n ? `, ${pct(d.older.net / E * 100, 2, true)} of the account` : ''}${d.older.open ? `, ${int(d.older.open)} still open` : ''}. Never added to the numbers here.`) : null,
    d.verdict === 'paper' ? sec('Its paper test', lamps(d), h('p', 'quiet', `${int(d.settled)} of ${K.GOAL.bets} bets, ${int(d.events)} of ${K.GOAL.events} separate events${d.settled ? `, ${int(d.won)} won` : ''}.`)) : null,
    bets.length ? sec('Today', h('ul', 'bets', bets.map(q => bet(D, q, X)))) : null,
    sec('What past tests said', d.seen ? h('p', 'quiet', `Seen ${int(d.seen.n)} times${d.seen.c === null ? '' : `, usually worth ${d.seen.c}¢ each`}.`) : null, t ? h('div', 'big', h('strong', tone(t.v), val(t, t.v)), h('span', '', each(t) + ' after fees')) : null, t ? bar(t, m[t.unit]) : null,
      ctx.kv([['95% range', t ? range(t) : null], ['Bets counted', d.n === null ? null : int(d.n) + (d.days ? ` on ${plural(d.days, 'day')}` : '')], ['Won', d.win === null ? null : pct(d.win * 100, 0) + (d.price !== null ? ` at ${cents(d.price)} average` : '')], ['Longest losing run', d.streak === null ? null : plural(d.streak, 'bet')], ['Bets a week', d.week === null ? null : int(d.week)], ['Contracts on offer', d.room === null ? null : int(d.room)], ...(d.perWeek ? [bankRow('100'), bankRow('1000')] : [])].filter(r => r[1] !== null), 'list')),
    ctx.kv([['Why it might work', d.why], ['What would close it', d.kill], ['The test behind it', d.raw.evidence], ['Data it needs', d.raw.data]].filter(r => typeof r[1] === 'string' && r[1]).map(r => [r[0], upper(ct(r[1]))]), 'prose'),
    ctx.link('All the evidence', 'evidence')].filter(Boolean) };
}
