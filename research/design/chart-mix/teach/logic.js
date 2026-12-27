/* The day teacher, part 1: the script of the film. No drawing, no page. window.TeachLogic / module.exports.
   TeachLogic.film(day, facts) -> { stops, lessons, quiz, scenes, len, rule, day }        day = FrontModel.Day, facts = facts.js
   film.at(s) -> { k, i, u, T }   what the film shows at film second s. T never passes what the words of that second say.

   THE WRITTEN RULE (the page shows it in plain words, .rule). The moments are picked after the close.
   Times normal = a candle's high minus low / the middle high minus low of the same clock time over the 60 sessions before.
     trade   every trade ATLAS's rules took
     news    the candle of a big report on the calendar, if it was at least 2 times normal
     plan    the refused ATLAS plan whose last candle moved the most points (price did turn, or ran through, and a rule said no)
     soak    the candle where one side did at least 5% more and price went at least 25 points the other way (largest contracts x points)
     break   the candle that closed past a known level nobody had traded past before; the one that moved the most points
     turn    the known level that price poked for the first time, closed back from and then left the furthest in half an hour (no close past it in that time)
     run     the longest climb or fall of the New York session
     night   the largest move inside two hours before New York opened, if it was larger than on a usual night
     size    free places up to seven: one-way candles from 8:30 AM on, at least 1.5 times normal and closed at least 60% of their size away from the open, largest
             times normal first, 25 minutes from any other moment
   Two rules on the same candle make one moment. Trade, news, plan, soak, break and turn stand at least 15 minutes apart and never overlap: the one higher on this list stays. */
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(require('../shared/model.js')); else root.TeachLogic = make(root.FrontModel); })(typeof self !== 'undefined' ? self : this, function (M) {
  'use strict';
  const N = 7, H = 3600, clamp = M.clamp, hm = M.hm, px = M.px, low = M.low;
  const n0 = (x) => Math.max(0, Math.ceil(Math.abs(x) - 0.5)).toLocaleString('en-US'), x1 = (x) => (Math.round(x * 10) / 10).toFixed(1), int = (x) => Math.round(x).toLocaleString('en-US');
  /** points as they are: 121, 161.75, 0.5 */
  const pt = (x) => Math.abs(x).toLocaleString('en-US', { maximumFractionDigits: 2 }), few = (x) => Math.abs(x) === .5 ? 'half a point' : `${pt(x)} ${Math.abs(x) === 1 ? 'point' : 'points'}`, an = (s) => /^(8|11)/.test(s) ? 'an' : 'a';
  const usd = (v) => (v < 0 ? '−$' : '+$') + n0(v), dol = (p) => { const v = Math.abs(p) * 2; return '$' + v.toLocaleString('en-US', { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 }); };
  const parts = (s) => { const m = Math.round(s / 60); return [Math.floor(m / 60), m % 60]; };
  const span = (s) => { const [h, r] = parts(s), a = h ? h + (h === 1 ? ' hour' : ' hours') : '', b = r ? r + (r === 1 ? ' minute' : ' minutes') : ''; return a && b ? a + ' and ' + b : a || b || '0 minutes'; };
  const spanS = (s) => { const [h, r] = parts(s); return h ? h + ' h' + (r ? ' ' + r + ' min' : '') : r + ' min'; };
  const list = (a) => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1], cap = (s) => s[0].toUpperCase() + s.slice(1);
  const W = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen'], num = (n) => W[n] || int(n), times = (n) => n === 1 ? 'once' : n === 2 ? 'twice' : num(n) + ' times';
  /** "Tuesday's high" is the high of New York hours (9:30 AM to 4 PM) only: say so */
  const ny = (s) => s.replace(/day's (high|low)\b/, "day's New York $1"), lvl = (l) => ny(low(l.name));

  /** the facts of one closed candle, from the page's own candles (shared/nq_bars.js: NQ's trades where they were recorded, else the micro) */
  function candle(D, F, i) {
    const b = D.bars[i], k = (b.t - D.t0) / 300, med = F.med[k], move = b.c - b.o, range = b.h - b.l, x = med ? range / med : null;
    return { i, t: b.t, end: b.t + 300, clock: hm(b.t), o: b.o, h: b.h, l: b.l, c: b.c, move, range, med, x, body: range ? Math.abs(move) / range : 0, up: move > 0 ? 1 : -1, rank: F.rank[k], flow: b.d == null || b.bad ? null : { b: b.b, s: b.s, d: b.d, v: b.v, pct: b.d / b.v }, micro: b.micro != null ? b.micro : b.v };
  }
  const levels = (D) => D.levels.flatMap((l) => [l, ...(l.also || [])]).filter((l) => l.side);
  /** levels this candle met: crossed = price was on the other side at the close before; broke = closed past it; first = nobody had traded past it since it was known */
  function met(D, L, i) {
    const b = D.bars[i], a = D.bars[i - 1]; if (!a) return []; const out = [];
    for (const l of L) { if (l.from > b.t) continue; const s = Math.sign(l.px - a.c) || (l.side === 'above' ? 1 : -1), past = s > 0 ? b.h > l.px : b.l < l.px; if (!past) continue; const own = (l.side === 'above') === (s > 0), was = D.bars.some((q, j) => j < i && q.t >= l.from && (l.side === 'above' ? q.h > l.px : q.l < l.px)); out.push({ l, s, own, broke: s > 0 ? b.c > l.px : b.c < l.px, first: own && !was, over: s > 0 ? b.h - l.px : l.px - b.l }); }
    const R = ['pw', 'pd', 'on', 'or', 'lo', 'as'], rk = (m) => R.indexOf(m.l.id.slice(0, 2)); return out.sort((x, y) => rk(x) - rk(y));
  }
  /** the largest rise (low, then a later high) or fall between two minutes, on one-minute prices. win = seconds at most between them */
  function longest(D, a, b, win) {
    const m = D.mins.filter((q) => q.t >= a && q.t < b); let best = null; const see = (p, q, up) => { const g = up ? q.h - p.l : p.h - q.l; if (!best || g > best.g) best = { g, up, a: [p.t, up ? p.l : p.h], b: [q.t, up ? q.h : q.l] }; };
    if (!win) { let lo = null, hi = null; for (const q of m) { if (lo) see(lo, q, 1); if (hi) see(hi, q, 0); if (!lo || q.l < lo.l) lo = q; if (!hi || q.h > hi.h) hi = q; } return best; }
    for (let i = 0; i < m.length; i++) for (let j = i + 1; j < m.length && m[j].t - m[i].t <= win; j++) { see(m[i], m[j], 1); see(m[i], m[j], 0); } return best;
  }
  /** the largest move against a run, inside it */
  function bounce(D, s) { const m = D.mins.filter((q) => q.t >= s.t0 && q.t <= s.t1); let e = null, best = null; for (const q of m) { if (e) { const g = s.up > 0 ? e.h - q.l : q.h - e.l; if (!best || g > best.g) best = { g, a: [e.t, s.up > 0 ? e.h : e.l], b: [q.t, s.up > 0 ? q.l : q.h] }; } if (!e || (s.up > 0 ? q.h > e.h : q.l < e.l)) e = q; } return best; }

  // ---------------------------------------------------------------- ATLAS in plain words, only from its own steps
  /** the stop where it stood at the end (the fill itself can be a tick worse) */
  const stopOf = (p) => p.moves && p.moves.length ? p.moves[p.moves.length - 1].px : p.stop0;
  const RULED = (p) => p.state === 'cancelled' && !/hours|side|trend/.test(p.code);                      // a rule said no, the clock did not simply run out
  /** the plan as it stood in the second before it ended: its trigger price */
  const before = (p, D) => { const q = D.P.day(D.day, p.tEnd - 1).find((z) => z.id === p.id); return q ? q.entry : null; };
  function whyNot(p, D, brief) {
    const L = p.side === 'long', hi = L ? 'low' : 'high', nm = ny(p.level), rk = (p.when.match(/risk (?:of )?\$([\d,]*\d)/) || [])[1], e = before(p, D), back = L ? 'above' : 'under';
    const T = { div: brief ? `Price closed back ${back} ${px(e)}, but the push had not faded.` : `At ${nm} price closed back ${back} ${px(e)}, but the push had not faded. This setup needs that.`, idm: `Price closed back ${back} ${nm}, but no smaller ${hi} was taken out first.`, body: `Price closed back ${back} ${nm}, but the candle was too weak.`,
      turn: `Price went through ${nm} and did not come back within 20 minutes.`, sweep: `Price turned at its 4-hour average, but no recent ${hi} was taken out first.`, wide: `Price turned back at ${nm}, but one contract would risk $${rk}. Its limit is $${D.P.doc.max_risk}.`, thin: 'Price turned back, but the stop would sit too close to price.', goal: `Price turned back, but the goal was too close for a risk of $${rk}.`,
      hours: `Its hours for this plan at ${nm} had ended.`, one: 'It had already taken one of these that day. One a day is its limit.', two: 'It already had its two trades of the day.', busy: 'It was already in a trade.', trend: 'The trend no longer pointed one way.', side: `Price moved to the other side of ${nm}.` };
    return T[p.code.slice(3)] || p.when.replace(/^No trade: /, '');
  }
  /** the same in a few words, for a list */
  const SHORT = { div: 'Push had not faded', idm: 'No smaller turn first', body: 'Candle too weak', turn: 'Price did not come back', sweep: 'No recent turn taken first', wide: 'Risk too large', thin: 'Stop too close', goal: 'Goal too close', hours: 'Its hours ended', one: 'One a day is its limit', two: 'Two trades were done', busy: 'Already in a trade', trend: 'Trend not one way', side: 'Price changed sides' };
  const REST = { state: 'off', lead: 'ATLAS was resting.', text: 'It only trades between 2 AM and noon.', plan: null };
  /** what ATLAS did, as known at T: a plan that ended in the last five minutes, else its nearest living plan, else why it had none */
  function atlasAt(D, T, last) {
    const all = D.plans(T), done = all.filter((p) => RULED(p) && p.end > T - 300 && p.end <= T + 1), depth = (p) => /turn$/.test(p.code) ? 1 : 2; done.sort((a, b) => depth(b) - depth(a) || (a.kind === 'sr' ? -1 : 1));
    if (done.length) return { state: 'no', lead: 'ATLAS said no.', text: whyNot(done[0], D, true), plan: done[0] };
    if (all.some((p) => p.state === 'on')) return { state: 'on', lead: 'ATLAS was in its trade.', text: 'It takes one trade at a time.', plan: null };
    const m = M.mod(T), alive = all.filter((p) => p.alive).sort((a, b) => Math.abs(a.px - last) - Math.abs(b.px - last)), a = alive.find((p) => p.code === 'deep' || /swept|touch/.test(p.code)) || alive[0];
    if (a) { const L = a.side === 'long', nm = ny(a.level), e = px(Math.round(a.px * 4) / 4), rk = (a.when.match(/risk \$([\d,]*\d)/) || [])[1], go = px(Math.round((a.kind === 'sr' ? a.px : a.entry) * 4) / 4);
      if (a.code === 'deep') return { state: 'wait', lead: 'ATLAS waited.', text: `It wanted a close back ${L ? 'above' : 'under'} ${go}, but $${rk} was at risk. Its limit is $${D.P.doc.max_risk}.`, plan: a, px: +go.replace(/,/g, '') };
      if (/swept|touch/.test(a.code)) return { state: 'wait', lead: 'ATLAS waited.', text: `It wanted a 5-minute close back ${L ? 'above' : 'under'} ${go}.`, plan: a, px: +go.replace(/,/g, '') };
      return { state: 'wait', lead: 'ATLAS waited.', text: `Its nearest plan needed ${a.kind === 'ema' ? `price back at its 4-hour average, ${e}` : `a ${L ? 'dip under' : 'poke above'} ${nm}, ${e}`}. Price was ${n0(a.px - last)} points away.`, plan: a }; }
    if (m >= 720 || m < 120) return REST;
    const ema = all.some((p) => p.kind === 'ema' && p.on != null); if (m >= 300 && m < 570) return { state: 'none', lead: 'ATLAS had no plan here.', text: ema ? 'Its one trade for these hours was already done.' : 'At this hour it needs a clear trend.', plan: null };
    return { state: 'none', lead: 'ATLAS had no plan here.', text: m < 180 ? 'No level it watches had been broken far enough.' : 'No level it watches was close enough.', plan: null };
  }
  /** what ATLAS did between two times, for a move that took hours. All of it known at the end of the move */
  function atlasIn(D, s) {
    const all = D.plans(s.T), no = all.filter((p) => RULED(p) && p.end > s.t0 && p.end <= s.T), won = all.filter((p) => p.on != null && p.on >= s.t0 && p.end && p.end <= s.T), word = s.up > 0 ? 'climb' : 'fall', rest = M.mod(s.T) > 720 ? ' From noon it rested.' : '';
    if (won.length) { const u = won.reduce((a, p) => a + p.usd, 0), L = won[0].dr > 0; return { state: 'in', lead: `ATLAS ${u > 0 ? 'made' : 'lost'} $${n0(u)} here.`, text: `It ${list([won.length > 1 ? 'traded ' + times(won.length) : (L ? 'bought ' : 'sold ') + 'once', no.length ? `said no ${times(no.length)}` : '', M.mod(s.T) > 720 ? 'rested from noon' : ''].filter(Boolean))}.`, plan: null, no, won }; }
    if (no.length) return { state: 'in', lead: `ATLAS said no ${times(no.length)}`, text: `inside this ${word}.${rest}`, plan: null, no, won };
    return null;
  }
  const SAID = { sweep: (p) => `no recent ${p.side === 'long' ? 'low' : 'high'} was taken out first`, div: () => 'the push had not faded', idm: (p) => `no smaller ${p.side === 'long' ? 'low' : 'high'} was taken out first`, body: () => 'the candle was too weak', turn: () => 'price did not come back in time', wide: () => 'the risk was too large' };
  /** a turn that took half an hour: every plan a rule refused on the way, counted by reason */
  function atlasTurn(D, s) {
    const no = D.plans(s.T).filter((p) => RULED(p) && p.end > s.t0 && p.end <= s.T); if (!no.length) return null; const by = new Map(); for (const p of no) { const k = p.code.slice(3), f = (SAID[k] || (() => 'a rule was missed'))(p); by.set(f, (by.get(f) || 0) + 1); }
    const g = [...by].sort((a, b) => b[1] - a[1]); return { state: 'in', lead: `ATLAS said no ${times(no.length)}.`, text: no.length === 1 ? cap(g[0][0]) + '.' : g.map(([f, n]) => `${cap(times(n))} ${f}.`).join(' '), plan: null, no, won: [] };
  }

  // ---------------------------------------------------------------- the moments
  function pick(D, F) {
    const n = D.bars.length, C = D.bars.map((_, i) => candle(D, F, i)), L = levels(D), E = D.plans(D.t1), out = [], at = (t) => C.findIndex((c) => c.t === Math.floor(t / 300) * 300), byMove = C.filter((c) => c.x && c.i > 0).sort((a, b) => Math.abs(b.move) - Math.abs(a.move));
    const long = (s) => s.k0 === 'run' || s.k0 === 'night', a0 = (s) => Math.min(s.key, s.t0), far = (s, gap) => out.every((o) => long(o) || long(s) ? true : Math.abs(o.key - s.key) >= gap && (s.T <= a0(o) - 300 || a0(s) >= o.T + 300 || (s.T <= a0(o) && !s.trade && !o.trade && s.k0 !== 'turn' && o.k0 !== 'turn')));
    const add = (s, gap) => { const same = s.c && out.find((o) => o.c && o.c.i === s.c.i); if (same) { same.kinds.push(s.k0); for (const k of ['plan', 'lev']) if (s[k] && !same[k]) same[k] = s[k]; return same; } if (gap && !far(s, gap)) return null; s.kinds = [s.k0]; out.push(s); return s; };
    const one = (k0, c, more) => ({ k0, c, key: c.t, t0: c.t, t1: c.end, T: c.end, p0: c.o, p1: c.c, ...more });
    for (const p of E.filter((q) => q.on != null)) { const day = (T) => D.P.day(D.day, T).find((z) => z.id === p.id), q = day(p.on + 1 + D.off), t0 = p.on, t1 = p.end || D.t1, moves = p.steps.filter((z) => z.code === 'be').map((z) => ({ t: z.t - D.off, px: day(z.t + 1).stop })); add({ k0: 'trade', trade: true, key: t0, t0, t1, T: t1, p0: q.entry, p1: p.x, plan: { ...p, stop0: q.stop, risk0: q.risk, win0: q.win, moves } }); }
    for (const e of D.news.filter((q) => q[2] === 'high')) { const c = C[at(e[0])]; if (c && c.x >= 2) add(one('news', c), 900); }
    const no = E.filter(RULED).map((p) => ({ p, c: C[at(p.end - 300)] })).filter((q) => q.c).sort((a, b) => Math.abs(b.c.move) - Math.abs(a.c.move) || (a.p.kind === 'sr' ? -1 : 1)); for (const q of no) if (add(one('plan', q.c, { plan: q.p }), 900)) break;
    const sk = C.filter((c) => soaked(c) && Math.abs(c.move) >= 25).sort((a, b) => Math.abs(b.flow.d * b.move) - Math.abs(a.flow.d * a.move)); for (const c of sk) if (add(one('soak', c), 900)) break;
    for (const c of byMove) { const m = met(D, L, c.i).filter((q) => q.broke); if (m.some((q) => q.first) && add(one('break', c, { lev: m }), 900)) break; }
    const turns = []; for (const c of C) for (const q of met(D, L, c.i)) if (q.first && !q.broke && c.i + 6 < n) { const s = q.s, nx = D.bars.slice(c.i + 1, c.i + 7); if (nx.some((b) => (b.c - q.l.px) * s > 0)) continue; const ms = D.mins.filter((m) => m.t >= c.t && m.t < c.end + 1800); let e = null, z = null; for (const m of ms) { const v = s > 0 ? m.h : m.l; if (m.t < c.end && (!e || (v - e[1]) * s > 0)) e = [m.t, v]; } for (const m of ms) if (m.t > e[0]) { const v = s > 0 ? m.l : m.h; if (!z || (z[1] - v) * s > 0) z = [m.t, v]; } turns.push({ c, q, e, z, g: Math.abs(z[1] - e[1]) }); }
    turns.sort((a, b) => b.g - a.g); for (const r of turns) if (add({ k0: 'turn', key: r.c.t, c: r.c, t0: r.e[0], t1: r.z[0], T: r.c.end + 1800, p0: r.e[1], p1: r.z[1], lev: [r.q] }, 900)) break;
    const wide = (k0, R, norm) => ({ k0, key: R.b[0], t0: R.a[0], t1: R.b[0], T: Math.floor(R.b[0] / 300) * 300 + 300, p0: R.a[1], p1: R.b[1], norm });
    add(wide('run', longest(D, D.open, D.open + 6.5 * H), F.run)); const Z = longest(D, D.t0, D.open, 2 * H - 60); if (Z.g > F.night) add(wide('night', Z, F.night));
    const big = C.filter((c) => c.x >= 1.5 && c.body >= .6 && c.t >= D.open - H && c.t < D.open + 6.5 * H).sort((a, b) => b.x - a.x); for (const c of big) { if (out.length >= N) break; add(one('size', c), 1500); }
    out.sort((a, b) => a.T - b.T || a.t0 - b.t0); return { out, C, E, L };
  }
  const soaked = (c) => c.flow && Math.abs(c.flow.pct) >= .05 && Math.sign(c.flow.d) === -c.up;
  /** big = the same words and the same count everywhere: a New York candle (9:30 AM to 3:25 PM) of at least 1.8 times normal that closed away from its open. went = on the same way half an hour later */
  function bigOnes(D, C) { return C.filter((c) => c.t >= D.open && c.t < D.open + 355 * 60 && c.x >= 1.8 && c.move && c.i + 6 < C.length).map((c) => ({ t: c.t, h: c.h, l: c.l, up: c.up, went: (D.bars[c.i + 6].c - c.c) * c.up > 0 })); }

  // ---------------------------------------------------------------- the words of one moment. One sentence, the numbers stand in the drawing
  function speak(D, F, s, Z) {
    const c = s.c, up = s.p1 > s.p0, mv = Math.abs(s.p1 - s.p0), dir = up ? 'up' : 'down', w = (u) => u ? 'rose' : 'fell', nw = c && D.news.filter((e) => e[0] >= c.t && e[0] < c.end);
    s.up = up ? 1 : -1; s.pts = mv; s.usd = mv * 2; s.sec = s.t1 - s.t0; s.clock = hm(s.trade || !c || s.k0 === 'turn' ? s.t0 : c.t); s.when = s.k0 === 'run' || s.k0 === 'night' ? `${hm(s.t0)} to ${hm(s.t1)}` : s.clock;
    s.own = c && s.k0 !== 'turn' ? c.range : s.norm ? mv : null; s.usual = c && s.k0 !== 'turn' ? c.med : s.norm || null; s.x = s.own && s.usual ? s.own / s.usual : null;
    const names = (s.lev || []).map((q) => q.l), nm = names[0] && lvl(names[0]), more = names.length - 1;
    if (s.trade) { const p = s.plan, L = p.dr > 0, win = p.usd > 0; s.usd = p.usd; s.name = `ATLAS ${L ? 'buys' : 'sells'} and ${win ? 'wins' : 'loses'}`; s.title = `${s.name} $${n0(p.usd)}`; s.say = win ? `Price reached the goal, ${px(p.x)}, by ${hm(p.end)}.` : `Price hit the stop, ${px(stopOf(p))}, at ${hm(p.end)}.`; s.span = (win ? 'within ' : '') + spanS(s.sec);
      s.atlas = { state: win ? 'won' : 'lost', lead: 'Why it traded.', plan: p, text: (p.kind === 'ema' ? `In a ${L ? 'rising' : 'falling'} market price came back to its average and turned.` : p.kind === 'macd' ? `Price dipped under ${ny(p.level)} with a weaker push, then turned up.` : `Price ${L ? 'dipped under' : 'poked above'} ${ny(p.level)} and closed back ${L ? 'above' : 'under'} it.`) + ` It ${L ? 'bought' : 'sold'} at ${px(p.entry)}.` };
      s.title0 = `ATLAS ${L ? 'buys' : 'sells'} at ${hm(p.on)}`; s.say0 = `ATLAS ${L ? 'buys' : 'sells'} at ${px(p.entry)} and risks $${p.risk0}.`; s.atlas0 = { ...s.atlas, state: 'on' }; return s; }
    if (s.k0 === 'run' || s.k0 === 'night') { s.side = s.k0 === 'night' || s.T - s.t0 < 4.2 * H; const r = s.x, night = s.k0 === 'night', word = up ? 'climb' : 'fall', early = night && M.mod(s.t0) >= 300 && M.mod(s.t0) < 570; s.name = night ? `The ${early ? 'early' : 'night'} ${word}` : `The long ${word}`; s.title = `${s.when}: ${low(s.name)}`.replace(': the ', ': the\u00a0');
      s.say = night ? `No two hours before New York opened moved price more.` : `New York's longest ${word} was ${r >= 2 ? 'far longer than' : r >= 1.15 ? 'longer than' : r > .85 ? 'about as long as' : 'shorter than'} on a usual day.`; s.span = spanS(s.sec); s.atlas = atlasIn(D, s) || atlasAt(D, s.T, D.at(s.T).last); return s; }
    if (s.k0 === 'turn') { const q = s.lev[0], hi = q.s > 0, T0 = s.t0 + 59, over = Math.abs(s.p0 - q.l.px); s.name = `${cap(nm)} turns price back`; s.title = `${s.clock}: ${nm} turns price`; s.say = `Price came back from ${nm} and ${w(up)} ${pt(mv)} points in ${span(s.sec)}.`; s.title0 = `${s.clock}: price meets ${nm}`; s.say0 = `Price pokes ${few(over)} ${hi ? 'above' : 'under'} ${nm}, ${px(q.l.px)}.`; s.atlas0 = atlasAt(D, T0, D.at(T0).last); s.span = spanS(s.sec); s.atlas = atlasTurn(D, s) || atlasAt(D, s.T, D.at(s.T).last); return s; }
    s.atlas = atlasAt(D, s.T, D.at(s.T).last); { const a = s.atlas, p = a.plan, own = a.state === 'no' && p && /div|wide/.test(p.code) ? before(p, D) : a.state === 'wait' ? a.px : null; s.line = own != null ? { px: own, name: "ATLAS's line" } : a.state === 'no' && p && p.kind !== 'ema' ? { px: p.px, name: ny(p.level) } : null; } s.title = `${s.clock}: ${dir} ${pt(mv)} points`; s.span = '5 minutes';
    const soak = soaked(c) && Math.abs(c.move) >= 12, big = 60 - c.rank;
    if (s.k0 === 'plan' && !names.length && !soak && c.x < 1.5) { const p = s.plan, q = met(D, Z.L, c.i).find((m) => m.l.px === p.px); s.small = true; s.name = 'ATLAS says no'; s.title = `${s.clock}: ATLAS says no`; s.say = q && !q.broke ? `Price ${q.s < 0 ? 'dipped' : 'poked'} ${few(q.over)} ${q.s < 0 ? 'under' : 'above'} ${ny(p.level)} and closed back ${q.s < 0 ? 'above' : 'under'} it.` : `Price ${w(up)} ${pt(mv)} points, right at ${ny(p.level)}.`; if (q) s.at = q; }
    else if (soak) { const by = c.flow.d > 0; s.soak = true; s.name = `${by ? 'Buyers' : 'Sellers'} are soaked up`; s.title = `${s.clock}: ${by ? 'buyers' : 'sellers'} are soaked up`; s.say = `${by ? 'Buyers bought' : 'Sellers sold'} ${n0(c.flow.d)} contracts more, and price still ${w(up)} ${pt(mv)} points.`; }
    else if (nw && nw.length) { const e = nw.slice().sort((a, b) => (a[2] === 'high' ? 0 : 1) - (b[2] === 'high' ? 0 : 1)), nice = (t) => /GDP/.test(t) ? 'growth (GDP)' : /PCE/.test(t) ? 'inflation (PCE)' : t, hi = e.filter((q) => q[2] === 'high').map((q) => nice(q[1])); s.news = hi.length ? hi : [e[0][1]]; s.name = `The ${hm(e[0][0], false)} news hits`; s.title = `${s.clock}: the news hits`; s.say = `${cap(list(s.news))} news came out, and price ${w(up)} at once.`; }
    else if (names.length) { s.name = `${up ? 'Above' : 'Under'} ${nm}`; s.say = `Price closed ${up ? 'above' : 'under'} ${nm}${more === 1 ? ' and ' + lvl(names[1]) : more ? ` and ${num(more)} more levels` : ', ' + px(names[0].px)}.`; }
    else { s.name = `${x1(c.x)} times normal`; s.say = big === 0 ? `It is the biggest ${s.clock} candle in 60 sessions.` : `${big > 10 ? '' : 'Only '}${big} of 60 sessions had ${an(s.clock)} ${s.clock} candle as big.`; }
    return s;
  }
  /** who pushed inside one candle: told where ATLAS was resting and has nothing to add */
  function pushed(c) { const f = c.flow; if (!f) return null; if (soaked(c)) return { state: 'push', lead: `Waiting ${f.d > 0 ? 'sellers' : 'buyers'} took it all.`, text: `${int(f.v)} contracts changed hands in these five minutes.`, plan: null }; return Math.abs(f.pct) < .01 ? { state: 'push', lead: 'Both sides were even.', text: `${int(f.b)} contracts were bought and ${int(f.s)} sold.`, plan: null } : { state: 'push', lead: `${f.d > 0 ? 'Buyers' : 'Sellers'} pushed harder.`, text: `They ${f.d > 0 ? 'bought' : 'sold'} ${n0(f.d)} contracts more, out of ${int(f.v)}.`, plan: null }; }

  // ---------------------------------------------------------------- what the day teaches: always three, each tied to a number of this day. Counts since 2022 are the large number
  function breaks30(D, L) { let n = 0, kept = 0; const at = []; for (const l of L) { const u = l.side === 'above' ? 1 : -1, i = D.bars.findIndex((b, j) => b.t >= l.from && (l.side === 'above' ? b.h > l.px : b.l < l.px) && ((j ? D.bars[j - 1].c : b.o) - l.px) * u <= 0); if (i < 0 || i + 6 >= D.bars.length || /^pw/.test(l.id)) continue; n++; const ok = (D.bars[i + 6].c - l.px) * (l.side === 'above' ? 1 : -1) > 0; if (ok) kept++; at.push({ px: l.px, name: ny(l.name), from: l.from, t: D.bars[i].t, up: l.side === 'above', ok }); } return { n, kept, at }; }
  /** how often price went against the clearly heavier side, on all recorded days */
  function rare(days) { let n = 0, k = 0; for (const D of days) for (const b of D.bars) { if (b.d == null || b.bad || !b.d || b.c === b.o || Math.abs(b.d) / b.v < .05) continue; n++; if (Math.sign(b.c - b.o) !== Math.sign(b.d)) k++; } return { n, k }; }
  function lessons(D, F, S, Z, X, day) {
    const out = [], hist = X.hist, T = S.filter((s) => s.trade), soak = S.find((s) => s.soak), run = S.find((s) => s.k0 === 'run'), per = (a, b) => Math.round(a / b * 100), hb = hist.breaks, hg = hist.big, big = bigOnes(D, Z.C), share = Math.abs(day.chg) / day.pts;
    // 1. about one candle, or where the day began
    if (soak) { const by = soak.c.flow.d > 0, r = X.rare; out.push({ k: 'soak', s: soak.i, num: (soak.up > 0 ? '+' : '−') + pt(soak.pts), unit: 'points', title: by ? 'Buying is not the same as rising' : 'Selling is not the same as falling', text: `${by ? 'Buyers bought' : 'Sellers sold'} ${n0(soak.c.flow.d)} contracts more. Price went against a clearly heavier side in only ${r.k} of ${r.n} recorded candles.` }); }
    else if (big.length >= 8) { const on = big.filter((q) => q.went).length; out.push({ k: 'size', num: `${per(hg.same, hg.n)} of 100`, unit: 'went on', marks: big, on, n: big.length, title: 'A big candle does not say what comes next', text: `That is the count half an hour after ${hg.n.toLocaleString('en-US')} big candles since 2022. On this day it was ${on} of ${big.length}.` }); }
    else { const hi = day.thi < D.open, t = hi ? day.thi : day.tlo; out.push({ k: 'night', num: `${per(hist.night.k, hist.night.n)} of 100`, unit: 'days', hi, t, title: 'The day starts the evening before', text: `Since 2022 that many had their high or low before New York opened. This day's ${hi ? 'high' : 'low'} came at ${hm(t)}.` }); }
    // 2. about the whole day
    const weak = Z.E.find((p) => p.code === 'no.body'), sr = T.find((s) => s.plan.kind === 'sr'), B = breaks30(D, Z.L);
    if (share < .15 && D.close) out.push({ k: 'far', num: pt(day.chg), unit: 'points', share, title: 'A wild day can end near its start', text: `Price covered ${pt(day.pts)} points and ended ${pt(day.chg)} ${day.chg > 0 ? 'above' : 'under'} ${D.close.name}'s close. Only ${per(hist.near.k[D.day], hist.near.n)} of 100 days since 2022 ended that near.` });
    else if (run.x >= 2) { const b = bounce(D, run); out.push({ k: 'bounce', s: run.i, b, num: `${pt(b.g)} points`, unit: run.up > 0 ? 'down on the way up' : 'up on the way down', title: `Even the longest ${run.up > 0 ? 'climb falls' : 'fall climbs'} on the way`, text: `Price ${run.up > 0 ? 'fell' : 'climbed'} that far inside the ${pt(run.pts)}-point ${run.up > 0 ? 'climb' : 'fall'}: ${per(b.g, run.pts)}% of it. On a usual day it is about a third.` }); }
    else if (weak && sr) { const c1 = Z.C.find((c) => c.end === weak.end), c2 = Z.C.find((c) => c.end === sr.plan.on || c.end === sr.plan.on - 1 || (sr.plan.on - c.end >= 0 && sr.plan.on - c.end < 300)); out.push({ k: 'same', s: sr.i, c1, c2, num: `${pt(c1.move)} against ${pt(c2.move)}`, unit: 'points', title: 'The same idea can be a no and a yes', text: `The ${c1.clock} candle came back ${pt(c1.move)} points: too weak. The ${c2.clock} candle came back ${pt(c2.move)}, and ATLAS bought.` }); }
    else out.push({ k: 'level', num: `${per(hb.kept, hb.n)} of 100`, unit: 'held', ...B, title: 'A broken level is a coin flip', text: `That is the count half an hour after ${hb.n.toLocaleString('en-US')} breaks since 2022. On this day it was ${B.kept} of ${B.n}.` });
    // 3. about ATLAS
    const seen = Z.E.length, sum = T.reduce((a, s) => a + s.plan.usd, 0), past = D.P.days.filter((d) => d < D.day), all = past.concat(D.day).map((d) => D.P.day(d)), plans = all.reduce((a, q) => a + q.length, 0), took = all.reduce((a, q) => a + q.filter((p) => p.tOn != null).length, 0), had = past.some((d) => D.P.day(d).every((p) => p.tOn == null));
    if (!T.length && had) out.push({ k: 'most', num: `${took} of ${plans}`, unit: 'plans became a trade', title: 'Most plans end without a trade', text: `On the ${num(all.length)} recorded days ATLAS took ${num(took)} trades from ${plans} plans. On this day it drew ${num(seen)} and took none.` });
    else if (!T.length) out.push({ k: 'none', num: `0 of ${seen}`, unit: 'plans', title: 'No trade is a decision too', text: `ATLAS drew ${num(seen)} plans and took none. Each one missed a rule or ran out of time.` });
    else if (T.length > 1) { const l = T.find((s) => s.plan.usd < 0), g = T.find((s) => s.plan.usd > 0); out.push({ k: 'pair', num: usd(sum), unit: 'for one micro', title: 'The stop sets the loss before the trade', text: l && g ? `ATLAS risked $${l.plan.risk0} and lost $${n0(l.plan.usd)}, not more. Its later win of $${n0(g.plan.usd)} left the day at ${usd(sum)}.` : `Its ${num(T.length)} trades left the day at ${usd(sum)}.` }); }
    else { const p = T[0].plan, o = D.P.doc.hist[p.kind]; out.push({ k: 'one', num: `${o.won} of ${o.n}`, unit: 'won', title: 'This setup wins rarely', text: `Since 2021 it ${Math.abs(o.avg) < .5 ? 'came out about even: a few big wins paid for many small losses' : (o.avg > 0 ? 'made' : 'lost') + ' about $' + n0(o.avg) + ' a trade'}. This ${p.usd > 0 ? 'win brought' : 'loss cost'} ${p.usd > 0 ? usd(p.usd) : '$' + n0(p.usd)}.` }); }
    out[2].plans = Z.E.map((p) => ({ t0: p.steps[0].t - D.off, t1: p.end || D.t1, px: p.on != null ? p.entry : p.px, on: p.on, usd: p.usd, x: p.x, level: ny(p.level), short: p.on != null ? `${p.usd > 0 ? 'Won' : 'Lost'} $${n0(p.usd)}` : SHORT[p.code.slice(3)] || 'Cancelled', why: p.on == null ? whyNot(p, D) : null })).sort((a, b) => (a.on != null ? a.on : a.t1) - (b.on != null ? b.on : b.t1)); return out;
  }
  function quiz(D, S, Z, X, day, L) {
    const hist = X.hist, T = S.filter((s) => s.trade), soak = S.find((s) => s.soak), per = (a, b) => Math.round(a / b * 100), q = [], hb = hist.breaks, hg = hist.big, sr = T.find((s) => s.plan.kind === 'sr'), has = (k) => L.some((l) => l.k === k);
    if (soak) { const r = soak.up > 0 ? 'Rose' : 'Fell', o = soak.up > 0 ? 'Fell' : 'Rose', by = soak.c.flow.d > 0; q.push({ s: soak.i, ask: `At ${soak.clock} ${by ? 'buyers bought' : 'sellers sold'} ${n0(soak.c.flow.d)} contracts more. What did price do?`, a: [`${o} ${pt(soak.pts)}`, 'Stood still', `${r} ${pt(soak.pts)}`], right: 2, why: `It ${r.toLowerCase()} ${pt(soak.pts)} points. Waiting ${by ? 'sellers' : 'buyers'} took all of it.` }); }
    else if (sr) q.push({ s: sr.i, ask: `Price dipped under ${ny(sr.plan.level)}. What did ATLAS wait for before it bought?`, a: ['A deeper dip', 'A close back above', 'The news'], right: 1, why: `It waited for a 5-minute close back above ${px(sr.plan.px)}, then bought at ${px(sr.plan.entry)}.` });
    else { const p = T[0].plan; q.push({ s: T[0].i, end: true, ask: `ATLAS ${p.dr > 0 ? 'bought' : 'sold'} at ${hm(p.on)} and risked $${p.risk0}. How did it end?`, a: [`−$${p.risk0}`, '$0', usd(p.usd)], right: 2, why: `Price ${p.usd > 0 ? `reached the goal, ${px(p.x)}` : `hit the stop, ${px(stopOf(p))}`}, ${p.usd > 0 ? 'by' : 'at'} ${hm(p.end)}.` }); }
    const md = T.find((s) => s.plan.kind === 'macd');
    if (md) { const o = D.P.doc.hist.macd; q.push({ ask: `The setup that lost has won ${o.won} of ${o.n} trades. Why does it still come out ahead?`, a: ['Its wins are bigger', 'It never loses', 'It trades more'], right: 0, dots: [per(o.won, o.n), 'trades of this setup won.'], why: `It made about $${n0(o.avg)} a trade after costs: a few big wins paid for many small losses.` }); }
    else if (has('size')) q.push({ ask: 'A candle is far bigger than normal. How often does price keep going that way?', a: ['9 in 10', '3 in 4', 'About half'], right: 2, dots: [per(hg.same, hg.n), 'went on the same way half an hour later.'], why: `Half an hour later it had gone on ${hg.same.toLocaleString('en-US')} of ${hg.n.toLocaleString('en-US')} times since 2022.` });
    else if (has('far')) { const r = (x) => Math.round(x / 50) * 50; q.push({ far: true, ask: `Price covered ${pt(day.pts)} points between low and high. How far from ${D.close.name}'s close did it end?`, a: [`${pt(day.chg)} points`, `${r(day.pts / 2).toLocaleString('en-US')} points`, `${r(day.pts * .85).toLocaleString('en-US')} points`], right: 0, why: `It ended ${pt(day.chg)} points ${day.chg > 0 ? 'above' : 'under'} it: ${per(Math.abs(day.chg), day.pts)}% of what it covered.` }); }
    else q.push({ ask: 'Price breaks a known level. How often is it still past it half an hour later?', a: ['9 in 10', 'About half', '3 in 4'], right: 1, dots: [per(hb.kept, hb.n), 'were still broken half an hour later.'], why: `${hb.kept.toLocaleString('en-US')} of ${hb.n.toLocaleString('en-US')} times since 2022: close to a coin flip.` });
    return q;
  }
  const RULE = ['They are picked after the close. "Normal" is the middle candle size of the same clock time over the 60 sessions before.', 'Every trade ATLAS took is a moment, and so is big news if its candle was at least 2 times normal.', 'Then the refused ATLAS plan with the biggest move, and the strongest first break of a known level.', 'Then the candle where one side was soaked up the most and the strongest turn at a level, if the day had one that overlaps no other moment.',
    "New York's longest climb or fall is always one. The biggest two hours before New York opened are one if they were bigger than usual.", 'Free places, up to seven, go to one-way candles after 8:30 AM: at least 1.5 times normal, the largest first, at least 25 minutes apart.'];

  // ---------------------------------------------------------------- the film: seconds of the film -> second of the day
  const ease = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); }, eo = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3), wc = (t) => t.replace(/<[^>]+>/g, '').split(/\s+/).filter(Boolean).length;
  /** how long a picture stands: as long as its words need at an easy reading pace */
  const need = (s) => 1.5 + (wc(s.title) + wc(s.say) + wc(s.atlas.lead + ' ' + s.atlas.text)) / 4.1;
  function script(D, S, L) {
    const sc = []; let at = 0; const add = (o) => { o.s0 = at; at += o.dur; o.s1 = at; sc.push(o); }; const first = S[0], start = Math.max(D.t0 + 300, first.t0 - 5400);
    add({ k: 'day', T0: D.t1, T1: D.t1, dur: 6, keep: 1 }); add({ k: 'back', T0: D.t1, T1: start, dur: 1.8, keep: 1 }); let T = start;
    S.forEach((s, i) => { const run = s.trade || s.k0 === 'turn', f = Math.max(s.t0, T), gap = Math.max(0, f - T), r = run ? 2.6 : 0; add({ k: 'go', i, T0: T, Tm: f, T1: run ? f : s.T, dur: s.k0 === 'run' ? 2.2 : clamp(1.5 + gap / 7200 * .5, 1.7, 2.8), keep: 1 }); add({ k: 'stop', i, T0: run ? f : s.T, T1: s.T, run: r, dur: Math.max(5.6, need(s) + r * .8) }); T = s.T; });
    add({ k: 'sheet', T0: T, T1: D.t1, dur: 2, keep: 1 }); L.forEach((l, j) => add({ k: 'lesson', j, T0: D.t1, T1: D.t1, dur: Math.max(6, 1.6 + (wc(l.title) + wc(l.num + ' ' + l.unit) + wc(l.text)) / 4.1) }));
    // 60 to 90 seconds: the ways between stay as they are, the standing pictures share the rest
    const len = at, fix = sc.reduce((a, x) => a + (x.keep ? x.dur : 0), 0), q = (clamp(len, 62, 90) - fix) / (len - fix); at = 0; for (const x of sc) { if (!x.keep) { x.dur *= q; if (x.run) x.run *= Math.min(1, q); } x.s0 = at; at += x.dur; x.s1 = at; }
    add({ k: 'quiz', T0: D.t1, T1: D.t1, dur: 0 }); return { sc, len: at };
  }
  function when(x, u) { const s = u * x.dur; if (x.k === 'back') return x.T0 + (x.T1 - x.T0) * ease(u); if (x.k === 'go') { const a = x.T1 > x.Tm ? .62 : 1; return u < a ? x.T0 + (x.Tm - x.T0) * ease(u / a) : x.Tm + (x.T1 - x.Tm) * eo((u - a) / (1 - a)); } if (x.k === 'stop' && x.run) return x.T0 + (x.T1 - x.T0) * ease(s / x.run); if (x.k === 'sheet') return x.T0 + (x.T1 - x.T0) * ease((u - .2) / .75); return x.T1; }

  /** others = all recorded days (for the counts that say so), at least this one */
  function film(D, FACTS, others) {
    const F = FACTS.days[D.day], Z = pick(D, F), S = Z.out, X = { hist: FACTS.hist, rare: rare(others || [D]) }; let rested = false;
    S.forEach((s, i) => { s.i = i; speak(D, F, s, Z); if (s.atlas.state === 'off') { if (rested && s.c) s.atlas = pushed(s.c) || s.atlas; rested = true; } });          // "resting" is said once a film, then the line tells who pushed
    const lo = D.mins.find((m) => m.l === D.lo), hi = D.mins.find((m) => m.h === D.hi), last = D.bars[D.bars.length - 1].c, chg = D.close ? last - D.close.px : null, T = S.filter((s) => s.trade), sum = T.reduce((a, s) => a + s.plan.usd, 0), cut = D.t1 < D.open + 6.5 * H, rose = lo.t < hi.t;
    const day = { lo: D.lo, hi: D.hi, tlo: lo.t, thi: hi.t, pts: D.hi - D.lo, last, chg, from: D.close && D.close.name, plans: Z.E.length, trades: T.length, usd: sum, cut };
    const L = lessons(D, F, S, Z, X, day), Q = quiz(D, S, Z, X, day, L), { sc, len } = script(D, S, L), name = M.date(D.day).slice(4);
    day.say = `Price ${rose ? 'climbed' : 'fell'} ${pt(day.pts)} points from its ${rose ? 'low to its high' : 'high to its low'}.`; day.title = `${name} in ${Math.round(len)} seconds`; day.text = `${cap(num(S.length))} moments, three lessons, two questions. ${cut ? `Recorded until ${hm(D.t1)}.` : 'All picked after the close.'}`;
    day.end = `${cut ? `At ${hm(D.t1)} price stood` : 'The day ended'} ${pt(chg)} points ${chg >= 0 ? 'above' : 'under'} ${D.close.name}'s close.`; day.atlas = T.length ? `ATLAS drew ${num(Z.E.length)} plans and took ${T.length === 1 ? 'one trade' : num(T.length) + ' trades'}: ${usd(sum)} for one micro.` : `ATLAS drew ${num(Z.E.length)} plans and took no trade.`;
    const o = { D, F, stops: S, lessons: L, quiz: Q, scenes: sc, len, rule: RULE, C: Z.C, day, rare: X.rare };
    o.at = (s) => { s = clamp(s, 0, len); let j = sc.length - 1; while (j > 0 && sc[j].s0 > s + 1e-9) j--; const x = sc[j], u = x.dur ? clamp((s - x.s0) / x.dur, 0, 1) : 1; return { j, x, k: x.k, i: x.i, u, s, T: when(x, u), in: s - x.s0 }; };
    o.sOf = (i) => sc.find((x) => x.k === 'stop' && x.i === i).s0; o.goOf = (i) => sc.find((x) => x.k === 'go' && x.i === i).s0;
    /** the film second whose market second is T (for the scrub bar) */
    o.find = (T) => { const A = sc.filter((x) => x.k === 'go' || x.k === 'stop' || x.k === 'sheet'); if (T <= A[0].T0) return A[0].s0; for (const x of A) if (T <= x.T1) { let a = 0, b = 1; for (let k = 0; k < 30; k++) { const m = (a + b) / 2; if (when(x, m) < T) a = m; else b = m; } return x.s0 + b * x.dur; } return A[A.length - 1].s1; };
    return o;
  }
  /** the camera of a moment: which times stand at the left and right edge of a plot W pixels wide. null = the whole day. The room on the right is for the drawing */
  function shot(s, D, W) {
    const big = W > 640; if (!s) { const q = D.t1 - D.t0; return [D.t0 - q * .012, D.t1 + q * (big ? .1 : .155)]; }
    if (s.span && s.a != null) return [s.a, s.b];                                                       // a lesson's own window
    if (s.k0 === 'run' && !s.side) { const d = s.T - s.t0, R = big ? 120 : 54, q = d * 1.1 * W / (W - R); return [s.t0 - d * .1, s.t0 - d * .1 + q]; }
    if (s.trade || s.side || s.k0 === 'turn') { const d = s.T - s.t0, left = Math.max(d * (big ? .5 : .34), (big ? 16 : s.trade && d > 1200 ? 6 : 8) * 300), R = big ? 300 : s.side ? 160 : 136, q = (d + left) * W / (W - R); return [s.t0 - left, s.t0 - left + q]; }
    const bar = big ? 38 : 20, w = W / bar * 300, a = s.t0 - w * (big ? .58 : .516); return [a, a + w];
  }
  return { film, shot, candle, met, levels, atlasAt, atlasIn, whyNot, breaks30, bigOnes, bounce, rare, longest, soaked, n0, pt, x1, usd, dol, span, spanS, ease, eo, ny, num, times, wc, N, RULE };
});
