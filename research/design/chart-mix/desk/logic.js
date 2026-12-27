/* The live desk, part 1: words and numbers. No drawing, no page. Everything is computed from what had happened at second T.
   Candle facts: the candle reader (shared/brain), measured on the drawn candle. Plans: ATLAS's own planner. Records: desk/data.js (each trade counts from the moment it was over). */
(function (root, make) { const m = make(root); if (typeof module === 'object' && module.exports) module.exports = m; else root.DeskLogic = m; })(typeof window !== 'undefined' ? window : globalThis, function (root) {
  'use strict';
  const MNQ = 2, COST = 1.9, TICK = .25, NEAR = 25, DEEP = 80;             // $ a point and $ costs per trade for one micro (the planner's own); "close" = 25 points or less, always; ATLAS never risks more than 80 points
  const M = () => root.FrontModel, X = () => root.DESK_DATA, clamp = (x, a, b) => x < a ? a : x > b ? b : x;
  const n0 = (x) => Math.max(0, Math.ceil(Math.abs(x) - 0.5)).toLocaleString('en-US'), pts = (x) => n0(x) + (n0(x) === '1' ? ' point' : ' points'), by = (x) => n0(x) === '0' ? 'less than a point' : pts(x);
  const money = (x) => (x < 0 ? '−$' : '+$') + n0(x), usd = (x) => '$' + n0(x), riskUsd = (p) => Math.floor((p + TICK) * MNQ + COST + .5), winUsd = (p) => Math.floor(p * MNQ - COST + .5);
  const px = (p) => { p = Math.round(p * 4) / 4; return p.toLocaleString('en-US', { minimumFractionDigits: p % 1 ? 2 : 0, maximumFractionDigits: 2 }); };
  const hm = (t) => M().hm(t, false), hmA = (t) => M().hm(t), cap = (x) => x[0].toUpperCase() + x.slice(1);
  /** "Tuesday's high" is the high of New York hours (9:30 AM to 4 PM) only: say so */
  const ny = (s) => s.replace(/day's (high|low)\b/, "day's New York $1");
  const nm = (s) => { s = ny(s); return /'s /.test(s) && !/^the /i.test(s) && !/^First|^Overnight/.test(s) ? s : /^(the|its|two|a) /i.test(s) ? s.replace(/^The /, 'the ') : 'the ' + s.replace(/^(Overnight|First|Evening|Morning)/, (y) => y.toLowerCase()); };
  const times = (x) => (Math.round(x * 10) / 10).toFixed(1), sizeOf = (r) => r.size == null ? '' : r.size > .85 && r.size < 1.15 ? ', a usual size' : `, ${times(r.size)} times the usual size`;

  // ------------------------------------------------------------------ one candle in words
  /** full sentences for one finished candle, long to short. r = the reader's reading with move, range, size and over measured on the drawn candle. wide = the chart is not on 5 minutes, so name the five minutes */
  function words(r, wide) {
    const up = r.move > 0, way = up ? 'up' : 'down', e = r.at, a = hm(r.t), z = hm(r.t + 300), who = wide ? `From ${a} to ${z} price` : `The ${a} candle`, when = wide ? `from ${a} to ${z}` : `at ${a}`, flat = n0(r.move) === '0', name = e && nm(e.name), over = e && r.over, side = e && (e.dir > 0 ? 'above' : 'under'), back = e && (e.dir > 0 ? 'under' : 'above'), broke = e && (e.dir > 0 ? / low$/ : / high$/).test(name) ? 'came back' : 'broke';   // above a low or under a high is a way back, not a break
    switch (r.kind) {
      case 'Soaked up': { const w = r.flow.d > 0 ? 'Buyers bought' : 'Sellers sold', v = `yet price ${up ? 'rose' : 'fell'} ${pts(r.move)}.`; return [`${w} ${n0(r.flow.d)} more contracts ${when}, ${v} The push was soaked up.`, `${w} ${n0(r.flow.d)} more contracts ${when}, ${v}`, `${w} ${n0(r.flow.d)} more, ${v}`]; }
      case 'Breakout': return e.ev === 'back' ? [`${who} came back ${side} ${name} after ${e.age * 5} minutes, ${way} ${pts(r.move)}.`, `${who} came back ${side} ${name}, ${way} ${pts(r.move)}.`, `${who} came back ${side} ${name}.`] : [`${who} ${broke} ${side} ${name}: ${way} ${pts(r.move)}${sizeOf(r)}.`, `${who} ${broke} ${side} ${name}, ${way} ${pts(r.move)}.`, ...(broke === 'broke' ? [`${who} broke ${name}, ${way} ${pts(r.move)}.`] : []), `${who} ${broke} ${side} ${name}.`];
      case 'Fake-out': return e.ev === 'back' ? [`${who} closed back ${side} ${name}. The break lasted ${e.age * 5} minutes.`, `${who} closed back ${side} ${name}, ${way} ${pts(r.move)}.`, `${who} closed back ${side} ${name}.`] : over <= 0 ? [`${who} touched ${name} and closed back.`] : [`${who} poked ${side} ${name} by ${by(over)} and closed back.`, `${who} poked ${side} ${name} and closed back.`];
      case 'Bounce': return e.ev === 'poke' && over > 0 ? [`${who} ${e.dir > 0 ? 'rose back above' : 'dipped back under'} ${name} by ${by(over)} and closed ${back} it again.`, `${who} ${e.dir > 0 ? 'rose above' : 'dipped under'} ${name} and closed back.`] : [`${who} ${-over < .5 ? 'touched' : `came within ${pts(over)} of`} ${name} and turned away.`, `${who} turned away from ${name}.`];
      case 'Big push': return [`${who} pushed ${way} ${pts(r.move)}${r.size == null ? '' : `, ${times(r.size)} times the usual size`}.`];
      case 'Tug of war': return [`${who} swung ${pts(r.range)} and ended ${flat ? 'where it began' : `only ${pts(r.move)} from where it began`}.`, `${who} swung ${pts(r.range)} and ended near its start.`];
      case 'Quiet': return [`${who} was quiet: ${flat ? 'it ended where it began' : `${way} ${pts(r.move)}`}${sizeOf(r)}.`, `${who} was quiet.`];
      default: return flat ? [`${who} ended where it began.`] : [`${who} moved ${way} ${pts(r.move)}${sizeOf(r)}.`, `${who} moved ${way} ${pts(r.move)}.`];
    }
  }
  const sentence = (r, wide) => words(r, wide)[0];
  /** the same sentence for a list that already shows the time */
  const brief = (s) => s.replace(/^The \d+:\d\d candle /, 'It ').replace(/ more contracts at \d+:\d\d,/, ' more contracts,');
  /** who pushed in that candle, or that nobody recorded it */
  const flowLine = (b) => b.d == null ? 'Who bought and who sold was not recorded.' : b.d === 0 ? 'Bought and sold were even.' : `${b.d > 0 ? 'Buyers bought' : 'Sellers sold'} ${n0(b.d)} more of ${n0(b.v)} contracts.`;

  /** the finished candle that holds second t, ready to say. null while it is still forming at T */
  function line(day, t, T, CR, wide) {
    const b = day.bars[day.slot[Math.floor((t - day.t0) / 300)]]; if (!b || b.t + 300 > T) return null; const mv = b.c - b.o; let r = CR && !b.bad ? CR.near(day.day, b.t + 1) : null; const good = r && Math.abs(r.move - mv) <= 4 && (Math.sign(r.move) === Math.sign(mv) || Math.abs(mv) < 1);
    const size = r && r.med ? (b.h - b.l) / r.med : null;                  // one source: the candle that is drawn
    r = Object.assign({}, r, { t: b.t, move: mv, range: b.h - b.l, size, kind: good ? r.kind : 'Steady', at: good ? r.at : null, over: good && r.at ? (r.at.dir > 0 ? b.h - r.at.px : r.at.px - b.l) : 0 });
    const w = words(r, wide), hot = /Soaked|Breakout|Fake/.test(r.kind) || size >= 1.8;
    return { t: b.t, bar: b, move: mv, kind: r.kind, dir: mv >= 0 ? 1 : -1, size, hot, text: w[0], all: w, tight: (wide ? words(r) : w).map(brief), short: brief(wide ? words(r)[0] : w[0]), flow: flowLine(b), flow2: r.kind === 'Soaked up' ? `${n0(b.v)} contracts changed hands.` : flowLine(b), r: good ? r : null };
  }
  const last = (day, T, CR, wide) => { const n = day.at(T).n; return n ? line(day, day.bars[n - 1].t, T, CR, wide) : null; };
  /** newest first, with what ATLAS did at that candle */
  function tape(day, T, CR, k) { const n = day.at(T).n, out = [], E = news(day, T); for (let i = n - 1; i >= 0 && out.length < k; i--) { const l = line(day, day.bars[i].t, T, CR); l.atlas = E.filter((e) => e.k === l.t).map((e) => e.text); out.push(l); } return out; }

  /** levels known at T, nearest first: gap in points, broken or not */
  function levels(day, T) { const p = day.at(T).last; return day.walls(T).map((w) => ({ id: w.id, name: ny(w.name), px: w.px, from: w.from, side: w.side, taken: w.taken, gap: w.px - p, dist: Math.abs(w.px - p) })).sort((a, b) => a.dist - b.dist); }
  /** where most contracts changed hands so far. exact = NQ's own trades from the first candle on; else an estimate from the micro's one-minute bars */
  function most(day, T, light) { const n = day.at(T).n; if (!n) return null; if (light.full) { const p = day.profile(T).poc; return p == null ? null : { p: p + 1, exact: true }; } const N = light.N, o = Math.round((day.bars[n - 1].t - day.t0) / 300) * N * 4 + 2; let b = 0; for (let r = 0; r < N; r++) if (light.cum[o + r * 4] > light.cum[o + b * 4]) b = r; return { p: day.k0 + b * 2 + 1, exact: false }; }

  // ------------------------------------------------------------------ ATLAS
  const STEPS = { sr: ['Get there', 'Poke through', 'Close back', 'Check, trade'], macd: ['Get there', 'Poke through', 'Close back', 'Check, trade'], ema: ['Get there', 'Touch it', 'Turn back', 'Check, trade'] };
  const KIND = { sr: 'the turn back at a New York level', macd: 'the fading push', ema: 'the pullback in a trend' };
  const each = (v) => Math.abs(v) < .5 ? 'about $0' : `about ${money(v)}`, plain = (v) => Math.abs(v) < .5 ? '$0' : money(v);
  /** the record of a setup as it stood at T, one micro, at ATLAS's real fills: a trade of that day counts once it is over */
  function record(kind, day, T) {
    const D = X().record[kind][day.day]; if (!D) return null; let r = D; if (D.with) { const p = done(day, T).find((q) => q.kind === kind); if (p && T >= p.end) r = D.with; }
    const o = { n: r.n, won: r.won, lost: r.n - r.won, avg: r.avg, goal: r.goal, exit: r.exit, rest: r.n - r.goal - r.exit, even: r.even, usual: D.usual, old: r.old, now: r.new };
    o.line = `Since 2021 it won ${r.won} of ${r.n}, ${each(r.avg)} a trade.`; o.brief = `Since 2021 it won ${r.won} of ${r.n}.`; o.split = `That is ${plain(r.old[1])} each through 2025 and ${plain(r.new[1])} each in 2026.`; o.text = `Since 2021 it won ${r.won} of ${r.n} trades, ${each(r.avg)} each at real fills: ${plain(r.old[1])} through 2025 and ${plain(r.new[1])} in 2026.`;
    o.ends = `The goal was reached ${r.goal} times and the exit was hit ${r.exit} times. ${r.even ? `${r.even} came out about even.` : `${o.rest} ended in between.`}`; return o;
  }

  /** one real trade of the day: its first exit, its goal, and the second the goal was touched (the record books it when that 5-minute candle ends) */
  function trade(day, p) {
    const C = day._desk || (day._desk = {}); if (C[p.uid]) return C[p.uid]; const S = day.P.doc.days[day.day].mock.find((m) => m.id === p.id).steps, on = S.find((z) => z.c === 'on'), be = S.find((z) => z.c === 'be'), z = S[S.length - 1], dr = p.dr, off = day.off;
    const t = { uid: p.uid, kind: p.kind, dr, level: p.level, on: on.t - 1 - off, entry: on.e, stop0: on.st, goal: on.tg, risk: riskUsd((on.e - on.st) * dr), win: winUsd((on.tg - on.e) * dr), be: be ? { t: be.t - off, px: be.st } : null, end: z.t - off, usd: z.usd, x: z.x, won: z.usd > 0, touch: null, out: z.t - off };
    if (/target/.test(z.c)) for (let i = Math.max(0, day.minAt(t.on + 1)); i < day.mins.length && day.mins[i].t < t.end; i++) { const m = day.mins[i]; if (m.t < t.on || (dr > 0 ? m.h < t.goal : m.l > t.goal)) continue; t.touch = m.t; t.out = m.t + 60; for (let q = 1; q < 60; q++) { const f = day.at(m.t + q).form; if (f && (dr > 0 ? f.h >= t.goal : f.l <= t.goal)) { t.out = m.t + q; break; } } break; }
    return (C[p.uid] = t);
  }
  const stopAt = (t, T) => t.be && T >= t.be.t ? t.be.px : t.stop0;
  /** the trades of the day that had begun at T */
  const trades = (day, T) => day.plans(T).filter((p) => p.on != null && p.on <= T).map((p) => trade(day, p));
  /** ... and those that were over at T */
  const done = (day, T) => trades(day, T).filter((t) => t.out <= T);

  /** every open plan against the price of this very second. hit = the level was reached and price traded past it (the running candle counts) */
  function see(day, T) {
    const s = day.at(T), p0 = s.last, f = s.form, out = [], c0 = Math.floor(T / 300) * 300;
    for (const p of day.plans(T)) {
      if (!p.alive || p.state === 'on') continue; const c = p.code, dr = p.dr, refused = c === 'deep' || c === 'nogoal', swept = /swept$|touch$/.test(c) || c === 'signal' || (refused && p.state === 'close'), edge = f ? (dr > 0 ? f.l : f.h) : p0;
      const q = { p, uid: p.uid, kind: p.kind, dr, lvl: p.px, name: nm(p.level), refused, ready: c === 'signal', swept, hit: swept || (p.px - edge) * dr > 0 || (p.px - p0) * dr > 0, dist: Math.abs(p0 - p.px), up: p.px > p0 };
      if (q.hit) {
        let ext = swept && p.stop != null ? p.stop + dr * TICK : edge; ext = dr > 0 ? Math.min(ext, edge) : Math.max(ext, edge); q.ext = ext; q.to = p.kind === 'sr' ? p.px : swept ? p.entry : null; q.back = q.to != null && (p0 - q.to) * dr > 0; q.gap = q.to == null ? null : Math.abs(p0 - q.to);
        const z = p.steps.find((w) => /swept$|touch$|^deep$/.test(w.code) || (w.code === 'nogoal' && w.state === 'close')); q.first = swept && z ? z.t - day.off : c0; const m = /by (\d+:\d\d [AP]M)/.exec(p.when || ''); q.by = p.kind !== 'sr' ? null : m && c === 'sr.swept' ? m[1] : hmA(c0 + 1200); Object.assign(q, deal(day, q, p0));
      } out.push(q);
    }
    return out;
  }
  /** what one micro would risk and could make if ATLAS's candle ended now: the exit sits one tick past the furthest price, so it grows while price runs on */
  function deal(day, q, p0) {
    const { p, dr } = q, stop = q.ext - dr * TICK, e = q.back ? p0 + dr * TICK : (q.to == null ? p.px : q.to) + (p.kind === 'sr' || q.to == null ? dr * TICK : 0), r = Math.max(6, (e - stop) * dr); let g = 2 * r;
    if (p.kind !== 'sr') { const [o, v] = X().line[day.day], d = (o + dr * v - e) * dr; g = d < 1.5 * r ? null : Math.min(d, 8 * r); }
    return { e, stop: e - dr * r, goal: g == null ? null : e + dr * g, risk: riskUsd(r), win: g == null ? null : winUsd(g), deep: r > DEEP };
  }
  /** the plan ATLAS is on: the one whose level was reached first, until it trades or is dropped */
  const focus = (Q) => Q.filter((q) => q.hit && !q.refused).sort((a, b) => a.first - b.first || (a.gap || 0) - (b.gap || 0))[0] || null;

  /** why a plan ended, in one sentence. brief = without its name */
  function why(day, p, code) {
    const L = p.dr > 0, back = L ? 'above' : 'under', hi = L ? 'low' : 'high', name = nm(p.level), rk = (/risk (?:of )?\$([\d,]*\d)/.exec(p.when) || [])[1];
    switch (code.replace(/^no\./, '')) {
      case 'turn': return `Price went ${L ? 'under' : 'above'} ${name} and did not come back in time.`;
      case 'body': return `Price closed back ${back} ${name}, but the candle was too weak.`;
      case 'idm': return `Price closed back ${back} ${name}, but no smaller ${hi} was taken out first.`;
      case 'div': return `Price turned back at ${name}, but the push was not fading.`;
      case 'sweep': return `Price turned back at its 4-hour average, but no recent ${hi} was taken out first.`;
      case 'wide': return `Price closed back ${back} ${name}, but one micro would risk $${rk}. The limit is $162.`;
      case 'deep': return `Price ran too far past ${name}: one micro would risk $${rk}. The limit is $162.`;
      case 'thin': return `Price turned back at ${name}, but the exit would be too close.`;
      case 'goal': case 'nogoal': { const [o, v] = X().line[day.day], G = o + p.dr * v; return p.entry != null && (G - p.entry) * p.dr <= 0 ? `Price is already past the goal line of the day, ${px(G)}.` : `The goal is too close for the risk at ${name}.`; }
      case 'hours': return `ATLAS's hours for ${name} ended.`;
      case 'one': return `ATLAS already took this kind of trade today, so it let ${name} go.`;
      case 'busy': return `ATLAS was already in a trade when ${name} came.`;
      case 'two': return `ATLAS already had its two trades of the day at ${name}.`;
      case 'trend': return 'The 15-minute and the 1-hour chart stopped pointing the same way.';
      case 'side': return `Price moved to the other side of ${name}.`;
      default: return `ATLAS let ${name} go.`;
    }
  }
  /** when ATLAS gave a plan up: it was cancelled, or price ran so far that one micro would risk more than its limit */
  function gave(day, p) { if (p.state === 'cancelled') return p.end; let i = p.steps.length - 1; if (!p.alive || p.state === 'on' || !/^(deep|nogoal)$/.test(p.code)) return null; while (i > 0 && /^(deep|nogoal)$/.test(p.steps[i - 1].code)) i--; return i > 0 ? p.steps[i].t - day.off : null; }
  /** the plan that ended at t, if it was the one on screen: which step failed and why. As it was known at t */
  function gone(day, uid, t) {
    const C = day._desk || (day._desk = {}), k = 'drop' + uid + t; if (C[k] !== undefined) return C[k]; const p = day.plans(t + 1).find((q) => q.uid === uid), f = p && focus(see(day, t - 2)); if (!f || f.uid !== uid || p.code === 'no.one' || p.code === 'no.two') return (C[k] = null);
    return (C[k] = { uid, t, kind: p.kind, dr: p.dr, px: p.px, code: p.code, lit: /turn|deep|hours|trend|side/.test(p.code) ? 2 : 3, text: why(day, p, p.code) });
  }
  /** the plan that was on screen and ended less than 10 minutes ago */
  function dropped(day, T) { let best = null; for (const p of day.plans(T)) { const t = gave(day, p); if (t == null || t > T || T - t >= 600 || (best && best.t >= t)) continue; const g = gone(day, p.uid, t); if (g) best = g; } return best; }
  /** what ATLAS did, candle by candle: every plan that ended with its reason, every trade */
  function news(day, T) {
    const at = (t) => Math.floor((t - 2) / 300) * 300, out = [], late = {}, put = (t, text) => { const k = at(t); if (!out.some((e) => e.k === k && e.text === text)) out.push({ k, t, text }); };
    for (const p of day.plans(T)) {
      const far = p.steps.find((z, i) => z.code === 'deep' && i > 0 && !/deep|nogoal/.test(p.steps[i - 1].code)), tf = far && far.t - day.off, g = far && tf <= T && !(p.end <= tf) ? gone(day, p.uid, tf) : null; if (g) put(tf, 'No trade. ' + g.text);
      if (p.state !== 'cancelled') continue; if (p.code === 'no.hours' && !p.steps.some((z) => /swept$|touch$|deep$/.test(z.code))) { (late[at(p.end)] = late[at(p.end)] || []).push(nm(p.level)); continue; } put(p.end, 'No trade. ' + why(day, p, p.code));
    }
    for (const k in late) { const N = [...new Set(late[k])]; out.push({ k: +k, t: +k + 300, text: `ATLAS's hours ended. Price never got to ${N.length > 1 ? N.slice(0, -1).join(', ') + ' or ' + N[N.length - 1] : N[0]}.` }); }
    for (const t of trades(day, T)) { put(t.on, `By its rules ATLAS ${t.dr > 0 ? 'bought' : 'sold'} at ${px(t.entry)}.`); if (t.be && t.be.t <= T) put(t.be.t, `ATLAS moved its exit to ${px(t.be.px)}, about even.`); if (t.out <= T) put(t.out, `ATLAS ${t.won ? 'won' : 'lost'} ${usd(t.usd)}.`); }
    return out.sort((a, b) => a.t - b.t);
  }
  /** the day so far in one glance */
  function today(day, T) {
    const D = done(day, T), sum = D.reduce((a, t) => a + t.usd, 0), H = (T - day.d0) / 3600, list = D.map((t) => `${t.won ? 'won' : 'lost'} ${usd(t.usd)}`).join(', then '), cut = day.plans(T).filter((p) => p.state === 'cancelled');
    return { n: D.length, sum, big: D.length ? money(sum) : H < 12 ? 'No trade yet' : 'No trade', small: D.length ? `${D.length === 1 ? 'One trade' : D.length + ' trades'} today: ${list}.` : cut.length ? `${cut.length} plan${cut.length > 1 ? 's' : ''} ended without a trade.` : 'No plan so far today.', cut, H };
  }

  /** where ATLAS stands at T. answer = the one line on top; need = what it waits for; deal = the dollars; lit = steps done (0..4), cross = the step that failed */
  function atlas(day, T) {
    const s = day.at(T), p0 = s.last, TR = trades(day, T), on = TR.find((t) => T < t.out), fin = TR.filter((t) => t.out <= T).sort((a, b) => b.out - a.out)[0], c0 = Math.floor(T / 300) * 300;
    if (on) { const st = stopAt(on, T), even = st !== on.stop0, now = clamp((p0 - on.entry) * on.dr * MNQ - COST, (st - on.entry) * on.dr * MNQ - COST - TICK * MNQ, on.win), u = Math.round(now);
      return { state: 'on', uid: on.uid, kind: on.kind, dr: on.dr, lit: 4, steps: STEPS[on.kind], part: 1, trade: on, usd: u, even, e: on.entry, stop: st, goal: on.goal, risk: even ? 0 : on.risk, win: on.win, answer: 'ATLAS is in a trade:', tail: 'right now', need: `By its rules it ${on.dr > 0 ? 'bought' : 'sold'} at ${px(on.entry)}. The goal is ${px(on.goal)}, the exit ${px(st)}.`, deal: even ? `The exit moved at ${hmA(on.be.t)}. A turn back would end about even, the goal pays ${usd(on.win)}.` : `It went in at ${hmA(on.on)}. The exit has not moved since.`, rec: record(on.kind, day, T) }; }
    const Q = see(day, T), f = focus(Q), d = dropped(day, T);
    if (fin && T - fin.out < 2400 && !(f && T - fin.out > 300)) return { state: fin.won ? 'won' : 'lost', uid: fin.uid, kind: fin.kind, dr: fin.dr, lit: 4, steps: STEPS[fin.kind], part: 1, trade: fin, usd: Math.round(fin.usd), e: fin.entry, stop: fin.stop0, goal: fin.goal, risk: fin.risk, win: fin.win, answer: `ATLAS ${fin.won ? 'won' : 'lost'} ${usd(fin.usd)}.`,
      need: fin.touch ? `NQ reached the goal, ${px(fin.goal)}, at ${hmA(fin.touch)}. The record books it at ${hmA(fin.end)}.` : `NQ hit the exit at ${px(fin.stop0)}. ATLAS was out at ${hmA(fin.end)}.`, deal: fin.be && T >= fin.be.t ? `It risked ${usd(fin.risk)} at first. From ${hmA(fin.be.t)} on the worst case was about even.` : fin.won ? `It risked ${usd(fin.risk)} to win ${usd(fin.usd)}.` : `ATLAS had planned to risk ${usd(fin.risk)} to make ${usd(fin.win)}.`, more: 'The record charges $6 to $10 more per trade, because real fills are worse than the plan.', rec: record(fin.kind, day, T) };
    if (f && f.ready) return { state: 'ready', uid: f.uid, kind: f.kind, dr: f.dr, lit: 3, steps: STEPS[f.kind], part: 1, q: f, e: f.p.entry, stop: f.p.stop, goal: f.p.target, risk: f.p.risk, win: f.p.win, answer: 'Every check is done.', need: 'By its rules ATLAS opens the trade with the next candle.', deal: `One micro would risk ${usd(f.p.risk)} to make ${usd(f.p.win)}.`, rec: record(f.kind, day, T) };
    const drop = (x) => ({ state: 'dropped', uid: x.uid, kind: x.kind, dr: x.dr, lit: x.lit, cross: x.lit, steps: STEPS[x.kind], part: 0, answer: 'No trade this time.', need: x.text, deal: T - x.t < 300 && f ? 'ATLAS already looks at the next level.' : 'ATLAS drops this plan and goes on looking.', drop: x });
    if (d && T - d.t < 300) return drop(d);
    if (f) {
      const L = f.dr > 0, back = L ? 'above' : 'under', past = L ? 'under' : 'above', hi = L ? 'low' : 'high', o = { state: 'touched', uid: f.uid, kind: f.kind, dr: f.dr, lit: 2, steps: STEPS[f.kind], part: f.back ? .9 : clamp(1 - (f.gap || 60) / 80, 0, .8), q: f, e: f.e, stop: f.stop, goal: f.goal, risk: f.risk, win: f.win, answer: 'ATLAS waits: 2 of 4 steps to a trade.', rec: record(f.kind, day, T) }, ce = hmA(c0 + 300);
      const spot = f.kind === 'sr' ? f.name : f.to == null ? '' : px(f.to);
      if (f.to == null) o.need = `Price has reached its 4-hour average. ATLAS waits for a candle that turns back ${L ? 'up' : 'down'}.`;
      else if (f.back) o.need = `Price is back ${back} ${spot}. ATLAS waits for the candle to end there at ${ce}.`;
      else o.need = f.kind === 'ema' ? `Price is back at its 4-hour average. ATLAS waits for a candle to end ${back} ${spot}, ${by(f.gap)} ${L ? 'up' : 'down'}.` : `Price is ${by(f.gap)} ${past} ${spot}. ATLAS waits for a candle to end ${back} it${f.by ? ` by ${f.by.slice(0, -3)}` : ''}.`;
      o.more = f.kind === 'sr' ? `Then two last checks: a strong candle, and a smaller ${hi} taken out first.` : f.kind === 'macd' ? 'Then one last check: the push has to be fading.' : `Then one last check: a recent ${hi} has to be taken out first.`;
      if (f.deep) { o.state = 'far'; o.deal = `One micro would risk ${usd(f.risk)}. ATLAS stops at $162.`; } else if (f.win == null) { o.state = 'far'; o.deal = 'The goal is too close, so ATLAS would pass.'; }
      else o.deal = f.back ? `Right now one micro would risk ${usd(f.risk)} to make ${usd(f.win)}.` : `One micro risks at least ${usd(f.risk)} to make ${f.kind === 'sr' ? `${usd(f.win)} or more` : `about ${usd(f.win)}`}.`;
      o.grow = f.back ? '' : 'The risk grows while price runs on, because the exit sits just past the furthest price.';
      return o;
    }
    if (d) return drop(d);
    const W = Q.filter((q) => !q.hit && !q.refused).sort((a, b) => a.dist - b.dist), up = W.find((q) => q.up), dn = W.find((q) => !q.up);
    if (W.length) { const a = W[0], b = a === up ? dn : up, g = (q) => `${q.name} is ${by(q.dist)} ${q.up ? 'up' : 'down'}`, lit = a.dist <= NEAR ? 1 : 0, r = record(a.kind, day, T);
      return { state: 'wait', uid: a.uid, kind: a.kind, dr: a.dr, lit, steps: STEPS[a.kind], part: lit ? clamp(1 - a.dist / NEAR, 0, .9) : clamp(1 - a.dist / 200, 0, .9), up, dn, near: a, answer: `ATLAS waits at ${b ? 'two levels' : 'one level'}.`, need: b ? `${cap(g(a))}, and ${g(b)}.` : lit ? `Price is close to ${a.name}, only ${by(a.dist)} away.` : `${cap(g(a))}.`, more: a.kind === 'ema' ? `There price has to touch the average and turn back ${a.dr > 0 ? 'up' : 'down'}.` : 'There price has to poke through and close back.', deal: `One micro usually risks about ${usd(r.usual)}${a.kind === 'sr' ? ' for twice that' : ' there'}.`, rec: r }; }
    const D = today(day, T), R = Q.filter((q) => q.refused).sort((a, b) => a.dist - b.dist)[0], o = { state: 'none', uid: 'none', lit: 0, steps: STEPS.sr, part: 0, rec: null, day: D }, H = D.H, full = TR.length >= 2, ema = trades(day, T).some((t) => t.kind === 'ema'), cuts = D.cut.length, L = D.cut.filter((p) => !/hours|side|one|two/.test(p.code)).sort((a, b) => b.end - a.end)[0];
    o.deal = L && H < 16.1 ? `ATLAS said no at ${hmA(L.end)}. ${why(day, L, L.code)}` : D.small;
    if (H < 2) { o.answer = 'ATLAS starts looking at 2 AM.'; o.need = 'Its setups only count from 2 AM to noon, New York time.'; o.deal = 'Until then the desk reads every candle for you.'; }
    else if (full) { o.answer = 'ATLAS is done for today.'; o.need = 'It made two trades. That is its limit for one day.'; }
    else if (H >= 12) { o.answer = 'ATLAS is done for today.'; o.need = 'Its hours ended at noon.'; }
    else if (R) { o.state = 'pass'; o.answer = 'ATLAS stays out for now.'; o.need = why(day, R.p, R.p.code); if (/^Price ran too far/.test(o.need) && o.deal.includes(o.need)) o.deal = D.small; }
    else { o.answer = 'ATLAS has no plan right now.'; o.need = H < 3 ? 'No high or low was broken far enough yet.' : H < 9 ? (ema ? 'Its next hours start at 9:30 AM.' : 'The 15-minute and the 1-hour chart do not point the same way.') : 'No level is close enough right now.'; }
    return o;
  }
  /** the day so far: low, high, and where price stands between them (0 = at the low, 1 = at the high) */
  function range(day, T) { const s = day.at(T); let lo = s.last, hi = s.last; for (let i = 0; i < s.n; i++) { const b = day.bars[i]; if (b.l < lo) lo = b.l; if (b.h > hi) hi = b.h; } if (s.form) { lo = Math.min(lo, s.form.l); hi = Math.max(hi, s.form.h); } return { lo, hi, at: hi > lo ? (s.last - lo) / (hi - lo) : .5 }; }
  /** bought and sold of the last candle, the hour and the day so far (NQ contracts) */
  const tug = (day, T) => day.tug(T);
  return { sentence, words, brief, range, times, flowLine, line, last, tape, levels, most, atlas, see, focus, record, trades, trade, done, today, news, why, tug, KIND, STEPS, n0, pts, by, money, usd, px, nm, ny, hmA, MNQ, COST, NEAR };
});
