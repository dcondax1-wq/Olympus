/* The candle reader (chart wave 1226): what one closed 5-minute candle did, in plain words, from only what was known when it closed.
   It explains, it never predicts. No DOM, no fetch. In a page: <script src="../shared/history.js"> then <script src="../shared/reader.js"> -> window.CandleReader (loads itself).
   In node: const CR = require('./reader.js'); CR.load(require('./history.json')).
   Times are New York wall time written as unix seconds (the same t as FrontModel). Real unix time = t + 18000 on these days. README.md has the list. */
(function (root, make) { const m = make(); if (typeof module === 'object' && module.exports) module.exports = m; else { root.CandleReader = m; if (root.CHART_HISTORY) m.load(root.CHART_HISTORY); } })(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const RULE = { soakPct: 0.05, soakPts: 12, near: 0.1, back: 3, away: 0.5, pokeBack: 0.25, big: 1.5, bigBody: 0.6, tugBody: 0.2, tugSize: 0.8, quiet: 0.6, worn: 3, wornBack: 12 };
  const RANK = { pwh: 6, pwl: 6, pdh: 5, pdl: 5, onh: 4, onl: 4, orh: 3, orl: 3, loh: 2, lol: 2, ash: 1, asl: 1 };
  const KINDS = ['Breakout', 'Fake-out', 'Bounce', 'Big push', 'Soaked up', 'Tug of war', 'Quiet', 'Steady'];
  const n0 = (x) => Math.max(0, Math.ceil(Math.abs(x) - 0.5)).toLocaleString('en-US'), sg = Math.sign, times = (x) => (Math.round(x * 10) / 10).toFixed(1);
  const clock = (t) => { const m = Math.floor(t / 60) % 1440, h = Math.floor(m / 60); return (h % 12 || 12) + ':' + String(m % 60).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); };
  const pts = (x) => n0(x) + (n0(x) === '1' ? ' point' : ' points');
  let H = null, T = null; const cache = {};

  /** the levels one candle met. ev: broke (closed past it) | back (closed back past it within 3 candles of a break) | poke (traded past, closed back) | near (came close, did not trade past) */
  function events(bars, i, levels, med) {
    const b = bars[i], out = []; if (!i) return out;
    const span = med || b.h - b.l, near = Math.max(0.25, RULE.near * span);
    for (const L of levels) {
      if (L.from > b.t) continue;                                             // a level counts from the first candle that opens after it is known
      const p = L.px; let s = 0; for (let j = i - 1; j >= 0 && j >= i - 4 && !s; j--) s = sg(p - bars[j].c);   // +1 = the level was above price
      if (!s) continue;
      const over = s * ((s > 0 ? b.h : b.l) - p), end = s * (b.c - p); if (over < -near) continue;
      let ev = over > 0 ? 'poke' : 'near', age = null;
      if (end > 0) { ev = 'broke'; for (let j = i - 2; j >= 0 && j >= i - 1 - RULE.back; j--) if (s * (bars[j].c - p) > 0) { ev = 'back'; age = i - 1 - j; break; } }
      let cross = 0; for (let j = i - 1; j > 0 && j >= i - RULE.wornBack && bars[j - 1].t >= L.from; j--) if ((bars[j].c - p) * (bars[j - 1].c - p) < 0) cross++;
      const own = L.side || (/h$/.test(L.id) ? 1 : -1);                        // a high is broken upward, a low downward
      out.push({ id: L.id, name: L.name, px: p, ev, dir: s, own: s === own, over, end, age, worn: cross >= RULE.worn, rank: RANK[L.id] || 0 });
    }
    return out.sort((x, y) => y.rank - x.rank);
  }
  /** kind and direction of one candle. x: {move, range, size, med, flow: {d, pct} | null} */
  function classify(x, ev) {
    const span = x.med || x.range, dir = sg(x.move);
    if (x.flow && Math.abs(x.flow.pct) >= RULE.soakPct && sg(x.flow.d) === -dir && Math.abs(x.move) >= RULE.soakPts) return { kind: 'Soaked up', dir, at: null };
    for (const e of ev) {
      if (e.worn) continue;                                                   // closed across it 3 times in the last hour: price is chopping around it, it says nothing now
      if (e.ev === 'broke') return { kind: 'Breakout', dir: e.dir, at: e };
      if (e.ev === 'back') return { kind: e.own ? 'Breakout' : 'Fake-out', dir: e.dir, at: e };
      if (e.ev === 'poke' && -e.end >= RULE.pokeBack * span) return { kind: e.own ? 'Fake-out' : 'Bounce', dir: -e.dir, at: e };
      if (e.ev === 'near' && -e.end >= RULE.away * span && dir === -e.dir) return { kind: 'Bounce', dir: -e.dir, at: e };
    }
    const body = x.range ? Math.abs(x.move) / x.range : 0;
    if (x.size != null && x.size >= RULE.big && body >= RULE.bigBody) return { kind: 'Big push', dir, at: null };
    if (body <= RULE.tugBody && (x.size == null || x.size >= RULE.tugSize)) return { kind: 'Tug of war', dir, at: null };
    if (x.size != null && x.size <= RULE.quiet) return { kind: 'Quiet', dir, at: null };
    return { kind: 'Steady', dir, at: null };
  }
  const nm = (e) => /'s /.test(e.name) || /^the /.test(e.name) ? e.name : 'the ' + e.name;
  function sentence(r) {
    const up = r.move > 0, went = n0(r.move) === '0' ? 'ended where it began' : `${up ? 'up' : 'down'} ${pts(r.move)}`, size = r.size == null ? '' : r.size > 0.85 && r.size < 1.15 ? ', a usual size' : `, ${times(r.size)} times the usual size`;
    const e = r.at, same = e ? r.levels.filter((q) => q.ev === e.ev && q.dir === e.dir && !q.worn).length - 1 : 0, more = same > 0 ? ` and ${same} more level${same > 1 ? 's' : ''}` : '';
    switch (r.kind) {
      case 'Soaked up': return `${r.flow.d > 0 ? 'Buyers bought' : 'Sellers sold'} ${n0(r.flow.d)} more, yet price ${up ? 'rose' : 'fell'} ${pts(r.move)}. The push was soaked up.`;
      case 'Breakout': return e.ev === 'back' ? `Back ${e.dir > 0 ? 'above' : 'under'} ${nm(e)} after ${e.age * 5} minutes on the other side: ${went}.` : `Closed ${e.dir > 0 ? 'above' : 'under'} ${nm(e)}${more}: ${went}${size}.`;
      case 'Fake-out': return e.ev === 'back' ? `Back ${e.dir > 0 ? 'above' : 'under'} ${nm(e)}, ${e.age * 5} minutes after breaking it. The break did not hold.`
        : `Poked ${e.dir > 0 ? 'above' : 'under'} ${nm(e)} by ${pts(Math.max(1, e.over))} and closed back.`;
      case 'Bounce': return e.ev === 'poke' ? `Dipped back ${e.dir > 0 ? 'above' : 'under'} ${nm(e)} by ${pts(Math.max(1, e.over))} and closed ${e.dir > 0 ? 'under' : 'above'} it again.` : `${-e.over < 0.5 ? 'Touched' : `Came within ${pts(Math.max(1, -e.over))} of`} ${nm(e)} and turned ${r.dir > 0 ? 'up' : 'down'} ${pts(r.move)}.`;
      case 'Big push': return `Big push ${up ? 'up' : 'down'}: ${pts(r.move)}${size}.`;
      case 'Tug of war': return `Tug of war: moved over ${pts(r.range)}, ended ${n0(r.move) === '0' ? 'where it began' : `${pts(r.move)} from where it began`}.`;
      case 'Quiet': return `Quiet: only ${pts(r.range)} from top to bottom${size}.`;
      default: return `Steady: ${went}${size}.`;
    }
  }
  /** the same in at most 44 letters, for a tight spot on a phone */
  function short(r) {
    const e = r.at, m = n0(r.move) === '0' ? 'flat' : (r.move > 0 ? 'up ' : 'down ') + n0(r.move), N = e && nm(e).replace(/^the /, '').replace("first half hour's", 'first 30 min'), side = e && (e.dir > 0 ? 'over' : 'under');
    switch (r.kind) {
      case 'Soaked up': return `${r.flow.d > 0 ? 'Buyers' : 'Sellers'} soaked up, ${m}`;
      case 'Breakout': return `${e.ev === 'back' ? 'Back' : 'Broke'} ${side} ${N}, ${m}`;
      case 'Fake-out': return e.ev === 'back' ? `Back ${side} ${N}, ${m}` : `Fake poke ${side} ${N}`;
      case 'Bounce': return `Bounced off ${N}, ${m}`;
      default: return `${r.kind}, ${m}`;
    }
  }
  /** one closed candle. ctx {day, t0 (18:00 wall), bars [{t,o,h,l,c, b?, s?, nq? [o,h,l,c], m1?}], levels [{id,name,px,from}], med [per 5-minute slot since 18:00]} . Reads bars 0..i only. */
  function read(ctx, i) {
    const B = ctx.bars, b = B[i], q = b.nq || [b.o, b.h, b.l, b.c], med = (ctx.med && ctx.med[Math.round((b.t - ctx.t0) / 300)]) || null;
    const range = q[1] - q[2], move = q[3] - q[0], size = med ? range / med : null, tot = b.b != null && b.s != null ? b.b + b.s : 0, flow = tot ? { b: b.b, s: b.s, d: b.b - b.s, pct: (b.b - b.s) / tot } : null;
    const ev = events(B, i, ctx.levels, med), k = classify({ move, range, size, med, flow }, ev);
    const ago = (n) => { const p = B[i - n]; return p && p.t === b.t - n * 300 ? sg(b.c - p.c) : null; }, f = { h1: ago(12), m15: ago(3), m5: sg(move), m1: b.m1 == null ? null : b.m1 };
    const v = [f.h1, f.m15, f.m5, f.m1], up = v.filter((x) => x > 0).length, dn = v.filter((x) => x < 0).length, known = v.filter((x) => x != null).length;
    const r = { i, day: ctx.day, t: b.t, end: b.t + 300, clock: clock(b.t), o: q[0], h: q[1], l: q[2], c: q[3], move, range, med, size, flow, soaked: k.kind === 'Soaked up', levels: ev, kind: k.kind, dir: k.dir, at: k.at,
      agree: { ...f, up, dn, known, all: known === 4 && (up === 4 || dn === 4), text: known < 2 ? 'Too early to compare.' : up === known ? `All ${known} time frames point up.` : dn === known ? `All ${known} time frames point down.` : `${up} of ${known} time frames point up, ${dn} down.` } };
    r.text = sentence(r); r.short = short(r); return r;
  }
  function load(h) { H = h; for (const k in cache) delete cache[k]; T = null; return api; }
  /** the packed day of history.json -> ctx */
  function ctxOf(day) {
    if (cache[day]) return cache[day]; const D = H && H.days[day]; if (!D) return null; const p = (v) => D.base + v / 4;
    return (cache[day] = { day, t0: D.t0, levels: D.levels, med: D.med, reads: null, bars: D.bars.map((x) => ({ t: D.t0 + x[0] * 300, o: p(x[1]), h: p(x[2]), l: p(x[3]), c: p(x[4]), m1: x[5], ...(x.length > 6 ? { b: x[6], s: x[7], nq: [p(x[8]), p(x[9]), p(x[10]), p(x[11])] } : {}) })) });
  }
  const day = (d) => { const c = ctxOf(d); return c ? c.reads || (c.reads = c.bars.map((_, i) => read(c, i))) : []; };
  /** the newest candle that had closed at wall second T (never the forming one) */
  const at = (d, T) => { const R = day(d); let r = null; for (const x of R) { if (x.end > T) break; r = x; } return r; };
  const near = (d, t) => day(d).find((x) => t >= x.t && t < x.end) || null;

  // ---------------------------------------------------------------- what happened before (history since 2021)
  const pct = (a, n) => (n ? Math.round(a / n * 100) : null);
  /** how often a candle of this kind went on its way for 30 minutes. {n, on, pct, lo, hi (95% range), base (every candle, same hours), basePct, luck, text}. part 'day' (9:30 to 4) or 'night' */
  function kindOdds(kind, part) {
    const G = H.kinds[part === 'night' ? 'night' : 'day'], k = G[kind]; if (!k) return null; const b = kind === 'Soaked up' ? G._flow : G._all;
    const luck = b.pct >= k.lo && b.pct <= k.hi, o = { kind, n: k.n, on: k.on, pct: k.pct, lo: k.lo, hi: k.hi, base: { n: b.n, on: b.on }, basePct: b.pct, luck, since: kind === 'Soaked up' ? H.flowSince : H.since };
    o.text = k.n < 30 ? `Only ${k.n} like it: too few to say.` : `${o.kind}: went on for 30 minutes ${Math.round(k.pct)}% of ${k.n.toLocaleString('en-US')} times. Any candle: ${Math.round(b.pct)}%.${luck ? ' No real difference.' : ''}`; return o;
  }
  /** how far NQ moved in the next 30 minutes, top to bottom, against the usual for that clock time (1 = usual). size = the candle's own size. Direction is not in it */
  function reachOdds(size, part) {
    const G = H.reach[part === 'night' ? 'night' : 'day'], g = G.find((x) => size >= x.from && (x.to == null || size < x.to)); if (!g) return null;
    return { ...g, text: `After a candle ${g.to == null ? `${g.from} times the usual size or more` : g.from ? `${g.from} to ${g.to} times the usual size` : `under ${g.to} times the usual size`}, the next 30 minutes covered ${times(g.mid)} times the usual ground (${g.n.toLocaleString('en-US')} times). It says how far, not which way.` };
  }
  /** the short list of clues behind a reading: [{k, text, for: 1 up, -1 down, 0 neither}] */
  function clues(r) {
    const o = [], up = r.move > 0 ? 1 : r.move < 0 ? -1 : 0;
    if (r.size != null) o.push({ k: 'size', for: 0, text: `Range ${pts(r.range)}. Usual at ${r.clock}: ${n0(r.med)}. That is ${times(r.size)} times.` });
    o.push({ k: 'body', for: up, text: r.range ? `Closed ${pts(r.move)} ${up >= 0 ? 'up' : 'down'}, ${Math.round((r.c - r.l) / r.range * 100)}% of the way from its low to its high.` : 'Did not move.' });
    o.push(r.flow ? { k: 'flow', for: sg(r.flow.d), text: r.flow.d ? `${r.flow.d > 0 ? 'Buyers bought' : 'Sellers sold'} ${n0(r.flow.d)} more: ${(Math.abs(r.flow.pct) * 100).toFixed(1)}% of ${n0(r.flow.b + r.flow.s)} contracts.` : 'Bought and sold were even.' } : { k: 'flow', for: 0, text: 'Bought and sold were not recorded here.' });
    if (r.soaked) o.push({ k: 'soaked', for: up, text: `The other side took it all: price went ${up > 0 ? 'up' : 'down'} against the push.` });
    for (const e of r.levels.filter((x) => !x.worn).slice(0, 3)) o.push({ k: 'level', for: e.ev === 'broke' || e.ev === 'back' ? e.dir : -e.dir, id: e.id, text: e.ev === 'broke' || e.ev === 'back' ? `Closed ${e.dir > 0 ? 'above' : 'under'} ${nm(e)} (${P2(e.px)}).` : e.ev === 'poke' ? `Traded ${pts(Math.max(1, e.over))} ${e.dir > 0 ? 'above' : 'under'} ${nm(e)} (${P2(e.px)}), closed back.` : `Came close to ${nm(e)} (${P2(e.px)}), did not trade past.` });
    o.push({ k: 'agree', for: r.agree.all ? (r.agree.up ? 1 : -1) : 0, text: r.agree.text }); return o;
  }
  function touches() {
    if (T) return T; const P = H.touch, raw = typeof atob === 'function' ? Uint8Array.from(atob(P.paths), (z) => z.charCodeAt(0)) : Uint8Array.from(Buffer.from(P.paths, 'base64')), a = new Int8Array(raw.buffer, raw.byteOffset, raw.length), W = P.width;
    T = P.rows.map((r, k) => ({ k, date: P.dates[r[0]], id: P.ids[r[1]], side: /h$/.test(P.ids[r[1]]) ? 1 : -1, slot: r[2], hour: Math.floor(((r[2] * 5) / 60 + 18) % 24), speed: r[3] / 10, fast: r[3] / 10 >= P.fast, past: !!r[4], u: r[5] / 100, path: () => { const o = new Array(W); for (let j = 0; j < W; j++) o[j] = a[k * W + j] * r[5] / 100; return o; } }));
    return T;
  }
  const pick = (f) => touches().filter((x) => (!f.id || x.id === f.id) && (f.side == null || x.side === f.side) && (f.hour == null || x.hour === f.hour) && (f.fast == null || x.fast === f.fast));
  /** first touches since 2021. f {id, side (1 a high, -1 a low), hour (0..23 New York), fast}. One hour later: past it or back, with the same count for random prices */
  function touchOdds(f) {
    f = f || {}; const X = pick(f), n = X.length, past = X.filter((x) => x.past).length, Rn = H.touch.random; let bn = 0, bp = 0;
    for (const c of Rn) { if ((f.id && H.touch.ids[c[0]] !== f.id) || (f.side != null && (/h$/.test(H.touch.ids[c[0]]) ? 1 : -1) !== f.side) || (f.hour != null && c[1] !== f.hour) || (f.fast != null && !!c[2] !== f.fast)) continue; bn += c[3]; bp += c[4]; }
    const p = n ? past / n : 0, days = new Set(X.map((x) => x.date)).size, z = 1.96, m = days || 1, mid = (p + z * z / 2 / m) / (1 + z * z / m), h = z / (1 + z * z / m) * Math.sqrt(p * (1 - p) / m + z * z / 4 / m / m);   // the days are the independent tries, not the touches
    const o = { n, past, back: n - past, pct: pct(past, n), lo: Math.round((mid - h) * 100), hi: Math.round((mid + h) * 100), days, base: { n: bn, past: bp }, basePct: pct(bp, bn), since: H.since };
    o.enough = n >= 30; o.luck = !o.enough || (o.basePct >= o.lo && o.basePct <= o.hi);
    o.text = !o.enough ? `Only ${n} like it: too few to say.` : `One hour after the first touch: ${past.toLocaleString('en-US')} of ${n.toLocaleString('en-US')} were past it (${o.pct}%). Random prices: ${o.basePct}%.${o.luck ? ' No real difference.' : ''}`; return o;
  }
  const paths = (f) => pick(f || {});

  // ---------------------------------------------------------------- ATLAS's next step (from the shared planner's plans; a drawing, never an order)
  const STEPS = { sr: ['Get there', 'Poke through', 'Close back', 'Trade'], macd: ['Get there', 'Poke through', 'Close back', 'Trade'], ema: ['Get there', 'Touch it', 'Turn back', 'Trade'] };
  const far = (g) => (g < 1 ? 'less than a point away' : pts(g) + ' away'), P2 = (x) => x.toLocaleString('en-US', { minimumFractionDigits: x % 1 ? 2 : 0, maximumFractionDigits: 2 });
  /** plans = planner.day(day, realT) (or FrontModel's day.plans(T)); px = the last price. The living plan that is furthest along; one the rules refuse as it stands comes last.
      {plan, lit (0..4 steps done), steps, next, to (price of the next step), gap (points to it, or null), refused, text} or null */
  function atlas(plans, px) {
    let best = null; const better = (a, b) => a.refused !== b.refused ? b.refused : a.lit !== b.lit ? a.lit > b.lit : (a.gap || 0) < (b.gap || 0);
    for (const m of plans || []) {
      if (!['waiting', 'close', 'on'].includes(m.state)) continue; const c = m.code || '', L = m.side === 'long', on = m.state === 'on', ema = m.kind === 'ema', refused = !on && (c === 'deep' || c === 'nogoal');
      const beyond = L ? px < m.px : px > m.px, trail = (m.steps || []).map((z) => z.code), done = ema ? trail.includes('ema.touch') && m.state === 'close' : /swept|deep/.test(c) || (c === 'nogoal' && m.state === 'close') || (m.kind === 'macd' && m.state === 'close');
      const lit = on ? 4 : c === 'signal' ? 3 : done ? 2 : m.state === 'close' ? 1 : 0, back = ema || m.kind === 'macd' ? (m.entry != null ? m.entry : m.px) : m.px, to = lit >= 3 ? null : lit === 2 ? back : m.px;
      const gap = to == null ? null : Math.max(0, lit === 2 ? (L ? to - px : px - to) : ema ? (L ? px - to : to - px) : beyond ? 0 : Math.abs(px - to)), where = to == null ? '' : lit === 2 && to !== m.px ? P2(Math.round(to * 4) / 4) : m.level;
      const text = on ? `ATLAS's plan is running: ${L ? 'bought' : 'sold'} at ${P2(m.entry)}.` : refused ? m.when : lit === 3 ? 'All its checks are done. The next candle would open the trade.'
        : lit === 2 ? `Next: a 5-minute close back ${L ? 'above' : 'under'} ${where}, ${far(gap)}.` : ema ? `Next: price ${L ? 'eases back' : 'bounces back'} to ${where}, ${far(gap)}.` : `Next: a ${L ? 'dip under' : 'poke above'} ${where}, ${far(gap)}.`;
      const names = STEPS[m.kind] || STEPS.sr, o = { plan: m, lit, steps: names.map((s, i) => ({ name: s, lit: i < lit })), next: names[lit] || null, to, gap, refused, text }; if (!best || better(o, best)) best = o;
    }
    return best;
  }
  const api = { load, day, at, near, read, events, classify, sentence, ctx: ctxOf, kindOdds, reachOdds, clues, touchOdds, paths, atlas, KINDS, RULE, clock, get history() { return H; } };
  return api;
});
