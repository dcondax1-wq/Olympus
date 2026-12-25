/* The bot's mock-ups on the chart: ATLAS's own rules in plain JS, so the drawing follows live prices on the phone (chart wave 2026-12-25).
   A drawing, never an order: nothing here places, arms or sizes anything. No DOM, no fetch: works in a page (window.PLANNER) and in node.
   Data: nq/mockups.json (tools/mockups_build.py). The rules are the engine's (tools/second_sr.py, second_md.py, second_ema.py with
   second_model.json's settings); tests/test_mockups.py replays every recorded session through both and wants the same steps to the cent.

     const P = PLANNER.open(mockupsJson, tradingStateJson)
     P.day('2026-12-22', T)      the brief's mock[] as known at unix second T (the past only); .levels('2026-12-22', T) the same for levels
     P.next(now)                 the next session's 2-3 scenarios
     P.live(bars, {now, ones})   the mock[] for the running session from live 5-minute bars [t,o,h,l,c] since 18:00 ET (t unix seconds);
                                 the last bar may still be forming (now < t + 300). ones = 1-minute bars, optional
     P.badge(now)                "Mock-up. Trading is off." while the published pause is on
   Each mock: {id, bot, kind, side, state, level, px, when (the sentence), entry, stop, target, r, risk, win, usd, hist, about, tOn, tEnd, steps} */
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(); else root.PLANNER = make(); })(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const TICK = 0.25, PV = 2, COMM = 1.9, MAXR = 80, POOL_MAX = 2, NEAR = 1, FAR = 1.5, SHOW = 3, W_SR = 4, W_MD = 24, KINDS = ['ema', 'macd', 'sr'];
  const SR_WIN = [570, 720], EMA_WIN = [180, 570], MD_WIN = [[120, 300], [570, 660]];
  const r2 = (x) => Math.floor(x * 100 + 0.5 + 1e-6) / 100, usd0 = (x) => Math.floor(x + 0.5);
  const riskUsd = (p) => usd0((p + TICK) * PV + COMM), winUsd = (p) => usd0(p * PV - COMM);
  const off = {};                                                       // New York's offset per UTC day-hour (Intl is slow)
  function nyOff(t) {
    const k = Math.floor(t / 3600);
    if (off[k] === undefined) {
      const p = {};
      new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric' }).formatToParts(new Date(k * 3600e3)).forEach((x) => { p[x.type] = +x.value; });
      off[k] = Date.UTC(p.year, p.month - 1, p.day, p.hour) / 1000 - k * 3600;
    }
    return off[k];
  }
  const local = (t) => t + nyOff(t), modOf = (t) => Math.floor(local(t) / 60) % 1440;
  const clock = (t) => { const m = modOf(t), h = Math.floor(m / 60); return `${h % 12 || 12}:${String(m % 60).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`; };
  const px2 = (v) => v.toLocaleString('en-US', { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 });
  const money = (v) => Math.abs(v).toLocaleString('en-US', { maximumFractionDigits: 0 });
  const dowOf = (day) => new Date(day + 'T12:00:00Z').getUTCDay();

  const NAMES = { pdh: "{prev}'s high", pdl: "{prev}'s low", onh: 'the overnight high', onl: 'the overnight low', ash: 'the Asia high', asl: 'the Asia low', loh: 'the London high', lol: 'the London low',
    orh: "the first half hour's high", orl: "the first half hour's low", pwh: "last week's high", pwl: "last week's low", pmh: "last month's high", pml: "last month's low", asia_h: 'the evening high',
    asia_l: 'the evening low', lon_h: 'the London high', lon_l: 'the London low', ny_h: 'the morning high', ny_l: 'the morning low', pre_h: 'the pre-market high', pre_l: 'the pre-market low',
    bu_h: 'two equal highs', bu_l: 'two equal lows', nwog: 'the weekend gap', ndog: 'the overnight gap', e50: 'its 4-hour average' };
  function nameOf(code, prev) {
    for (const a of ['asia', 'lon', 'ny']) if (code.startsWith(a) && /_[hl]$/.test(code)) code = a + code.slice(-2);
    return (NAMES[code] || 'a level').replace('{prev}', prev);
  }

  // ------------------------------------------------------------------------------------------------ a step -> the brief's shape + words
  function say(tpl, m, z, risk, win, max) {
    const L = m.side === 'long', v = z.e != null ? z.e : null, tk = (x) => Math.round(x / TICK) * TICK;   // an average is said at a price NQ can trade
    const W = { dips: L ? 'dips under' : 'pokes above', dipped: L ? 'dipped under' : 'poked above', dip: L ? 'dip' : 'poke', over: L ? 'above' : 'below', eases: L ? 'eases back' : 'bounces back',
      up: L ? 'up' : 'down', low: L ? 'low' : 'high', buy: L ? 'buy' : 'sell', bought: L ? 'bought' : 'sold', name: m.name, px: px2(tk(z.px != null ? z.px : m.px)), e: v === null ? '' : px2(tk(v)),
      st: z.st != null ? px2(z.st) : '', tg: z.tg != null ? px2(z.tg) : '', x: z.x != null ? px2(z.x) : '', risk: money(risk), win: win == null ? '' : money(win), usd: z.usd != null ? money(z.usd) : '',
      by: z.by ? clock(z.by) : '', pts: z.pts != null ? px2(z.pts) : '', max: money(max) };
    return tpl.replace(/\{(\w+)\}/g, (_, k) => (W[k] !== undefined ? W[k] : ''));
  }
  /** one stored mock as known at T (null = nothing known yet). Later steps are left out, also from .steps. */
  function at(m, T, doc, hist) {
    const S = m.steps.filter((z) => z.t <= T);
    if (!S.length) return null;
    const z = S[S.length - 1], plan = [...S].reverse().find((q) => q.e != null) || {}, dr = m.side === 'long' ? 1 : -1;
    const risk = z.risk != null ? z.risk : plan.e != null && (plan.e - plan.st) * dr > 0 ? riskUsd((plan.e - plan.st) * dr) : 0;
    const win = plan.tg != null ? winUsd((plan.tg - plan.e) * dr) : null, on = S.find((q) => q.s === 'on'), end = ['won', 'lost', 'cancelled'].includes(z.s);
    const r0 = on || plan, refused = z.s === 'cancelled' || z.c === 'deep' || z.c === 'nogoal', rk = r0.e != null ? riskUsd((r0.e - r0.st) * dr) : 0;
    return { id: m.id, bot: 'ATLAS', kind: m.kind, side: m.side, state: z.s, code: z.c, level: m.name, px: z.px != null ? z.px : m.px, when: say(doc.say[z.c] || '', m, z, risk, win, doc.max_risk),
      entry: plan.e != null ? plan.e : null, stop: plan.st != null ? plan.st : null, target: plan.tg != null ? plan.tg : null, r: win != null && rk > 0 ? Math.round(win / rk * 10) / 10 : null, risk, win,
      usd: z.usd != null ? z.usd : null, x: z.x != null ? z.x : null, hist: histOf(hist, m.kind), odds: refused ? null : oddsOf(hist, m.kind), size: refused ? null : sizeOf(doc.size, r0, dr), about: !!m.about || z.s === 'waiting' || /\.(near|touch|swept)$/.test(z.c), t0: S[0].t, since: z.t,
      tOn: on ? on.t : null, tEnd: end ? z.t : null, steps: S.map((q) => ({ t: q.t, state: q.s, code: q.c })) };
  }
  /** both roads: how often this setup won in our own record (costs in), and what $1 risked made on average. Under 30 past cases: no odds. */
  function oddsOf(H, k) {
    const h = H && H[k], n = h ? h.n : 0;
    return n < 30 ? { ok: false, won: null, n, per1: null, text: 'Too few to say.' }
      : { ok: true, won: h.won, n, per1: h.avgR, text: `Won ${h.won} of ${n}. ${Math.abs(h.avgR) < 0.005 ? 'Each $1 risked made about $0' : `Each $1 risked ${h.avgR > 0 ? 'made' : 'lost'} ${Math.round(Math.abs(h.avgR) * 100)} cents`} on average, after costs.` };
  }
  /** $ at the bot's own size on the file's named example account (never a real one). null = the size rule would skip it */
  function sizeOf(S, p, dr) {
    if (!S || p.e == null || p.tg == null) return null;
    const pts = (p.e - p.st) * dr, goal = (p.tg - p.e) * dr, row = pts > 0 && S.q.find((x) => pts <= x[0]);
    if (!row) return null;
    const q = Math.min(row[1], Math.floor(S.max_win / (goal * PV - COMM)));
    return q < 1 ? null : { q, label: S.label, risk: usd0(q * ((pts + TICK) * PV + COMM)), win: usd0(q * (goal * PV - COMM)) };
  }
  const histOf = (H, k) => { const h = H && H[k]; return h && h.n ? { n: h.n, won: h.won, avgR: h.avgR, avg: h.avg, since: h.since, h1: h.h1, h2: h.h2, old: h.old, note: h.note } : null; };

  // ------------------------------------------------------------------------------------------------ the rules on bars
  function band(dr, e, stop, vix) {
    const risk = (e - stop) * dr;
    if (!vix || risk <= 0) return null;
    const dist = (vix[0] + dr * vix[1] - e) * dr;
    return dist < 1.5 * risk ? null : e + dr * Math.min(dist, 8 * risk);
  }
  const plan = (dr, e, st, tg) => ({ e: r2(e), st: r2(st), ...(tg == null ? {} : { tg: r2(tg) }) });
  /** a plan the rules would refuse as it stands says so: too deep (over 80 points) or the goal too close */
  const codeOf = (code, dr, p) => (riskUsd((p.e - p.st) * dr) > riskUsd(MAXR) ? 'deep' : p.tg == null ? 'nogoal' : code);
  class Mock {
    constructor(kind, dr, name, px) { Object.assign(this, { kind, dr, name, px, steps: [], done: false, held: false }); }
    get last() { return this.steps[this.steps.length - 1]; }
    step(t, s, c, kw) {
      const x = { t, s, c, ...kw };
      if (this.last && this.last.t === t) this.steps[this.steps.length - 1] = x; else this.steps.push(x);
      if (s === 'won' || s === 'lost' || s === 'cancelled') this.done = true;
    }
    no(t, why, kw) { if (!this.done) this.step(t, 'cancelled', 'no.' + why, kw); }
    trade(T, e, stop, tg, be, out) {
      const p = plan(this.dr, e, stop, tg); this.held = true;            // in a trade: only its own exit ends it
      this.step(T + 1, 'on', 'on', p);
      if (be) this.step(be[0], 'on', 'be', { ...p, st: r2(be[1]) });
      if (out) { const x = r2(out.x), usd = r2((x - r2(e)) * this.dr * PV - COMM), s = usd > 0 ? 'won' : 'lost'; this.step(out.t, s, `${s}.${out.how}`, { x, usd }); }
    }
  }
  const refuse = (m, T, risk) => m.no(T + 1, risk > MAXR ? 'wide' : 'thin', { risk: riskUsd(risk), pts: r2(risk) });

  function openTail(q) {
    if (Array.isArray(q[0])) return q;
    const out = []; let t = q[0] - 300, c = q[1];
    for (let i = 2; i < q.length; i += 5) { t += q[i] * 300; const b = [t, c + q[i + 1] * TICK, c + q[i + 2] * TICK, c + q[i + 3] * TICK, c + q[i + 4] * TICK]; out.push(b); c = b[4]; }
    return out;
  }
  /** arrays over tail + session; n = closed bars, N = with the forming one; a = the session's first bar */
  function frame(ctx, bars, now) {
    const T = openTail(ctx.tail), B = T.concat(bars), a = T.length, N = B.length, n = N && now != null && now < B[N - 1][0] + 300 ? N - 1 : N;
    const col = (k) => B.map((b) => +b[k]), t = col(0), o = col(1), h = col(2), l = col(3), c = col(4), mod = t.map(modOf), rel = mod.map((m) => (m - 1080 + 1440) % 1440), s = ctx.seed;
    const em = (p, x, k) => p + 2 / (k + 1) * (x - p), atr = [], e50 = [], line = [], e12 = [], e26 = [], sg = [], t15 = [], t60 = [];
    let A = s.atr, E = s.e50, P = s.e12, Q = s.e26, G = s.sg, pc = s.c;
    const H = { 15: [...s.h15, 0], 60: [...s.h60, 0] };
    Object.values(H).forEach((v) => { v[2] = Math.sign(v[0] - v[1]); });
    const add = (v, x) => { v[0] = em(v[0], x, 21); v[1] = em(v[1], x, 50); v[2] = Math.sign(v[0] - v[1]); };
    for (let i = 0; i < n; i++) {
      A += (Math.max(h[i] - l[i], Math.abs(h[i] - pc), Math.abs(l[i] - pc)) - A) / 14; pc = c[i];
      E = em(E, c[i], 50); P = em(P, c[i], 12); Q = em(Q, c[i], 26); G = em(G, P - Q, 9);
      atr.push(A); e50.push(E); e12.push(P); e26.push(Q); line.push(P - Q); sg.push(G);
      for (const tf of [15, 60]) {                                      // a higher bar counts once its clock period ended, or once the next bar is outside it
        const w = tf * 60, b = Math.floor(t[i] / w), ends = (t[i] + 300) % w === 0, same = i > 0 && Math.floor(t[i - 1] / w) === b;
        if (i > 0 && !same && (t[i - 1] + 300) % w !== 0) add(H[tf], c[i - 1]);
        if (ends) add(H[tf], c[i]);
      }
      t15.push(H[15][2]); t60.push(H[60][2]);
    }
    const day = (i) => (i < a ? -1 : 1);
    return { t, o, h, l, c, mod, rel, atr, e50, line, a, n, N, t15, t60, day, vix: bars.length ? [o[a], ctx.vix * o[a]] : null };
  }
  /** swing marks at i, once i + 2 is closed. loose = ties allowed both sides (the S/R and MACD members), else the first of equals (EMA, build-ups) */
  function swing(F, i, low, loose) {
    if (i < 2 || i + 2 >= F.n) return false;
    const v = low ? F.l : F.h, s = low ? 1 : -1, x = v[i] * s;
    for (let k = 1; k <= 2; k++) { const p = v[i - k] * s, q = v[i + k] * s; if (loose ? x > p : x >= p) return false; if (x > q) return false; }
    return true;
  }
  /** the bars of a trade from bar k0 on (5m, or 1m inside a 5m bar when all five are there): [t, o, h, l, c, end, mod, forming, first of its 5m bar] */
  function path(F, k0, ones, one1) {
    const out = [];
    for (let i = k0; i < F.N; i++) {
      const u = one1 && one1.get(F.t[i]);
      if (u && u.length === 5) u.forEach((b, q) => out.push([b[0], b[1], b[2], b[3], b[4], b[0] + 60, F.mod[i] + q, i >= F.n, i]));
      else out.push([F.t[i], F.o[i], F.h[i], F.l[i], F.c[i], F.t[i] + 300, F.mod[i], i >= F.n, i]);
    }
    return out;
  }
  /** one trade walked forward. how5 = the 5-minute members' flat rule (the close of the 15:50 bar), else the first bar at 15:55 ends it one bar earlier */
  function walk(P, dr, e, stop, tg, o) {
    const risk = (e - stop) * dr, S = dr;
    let cur = stop, moved = null, mfe = 0, cut = false, checked = false;
    for (let k = 0; k < P.length; k++) {
      const [t, O, H, L, C, end, mod, forming] = P[k], hi = S > 0 ? H : -L, lo = S > 0 ? L : -H, op = O * S;
      if (!o.five && mod >= 955 && mod < 1080) return { moved, out: k ? { x: P[k - 1][4] - S * TICK, t: P[k - 1][5], how: 'flat' } : null };
      if (cut) return { moved, out: { x: O - S * TICK, t: t + 1, how: 'time' } };
      const when = forming ? t + 1 : end;
      if (lo <= cur * S) return { moved, out: { x: (k ? Math.min(op, cur * S) : cur * S) * S - S * TICK, t: when, how: moved ? 'be' : 'stop' } };
      if (hi >= tg * S) return { moved, out: { x: (k ? Math.max(op, tg * S) : tg * S) * S, t: when, how: 'target' } };
      if (forming) break;
      mfe = Math.max(mfe, (hi - e * S) / risk);
      if (o.five && mod + 5 >= 955 && mod < 1080) return { moved, out: { x: C - S * TICK, t: end, how: 'flat' } };
      if (o.check && !checked && end >= P[0][0] + 900) { checked = true; if (mfe < 0.5 && (C - e) * S < -0.3 * risk) cut = true; }
      if (o.be != null && !moved && hi >= e * S + o.be * risk) { cur = e + S * o.beo; moved = [end, cur]; }
    }
    return { moved, out: null };
  }

  function srLevels(F, ctx) {
    const L = ctx.sr.map(([p, nm]) => ({ p, nm, fr: 0 })), box = {};
    const add = (nm, lo, hi) => {
      let H = -Infinity, Lo = Infinity, k = 0;
      for (let i = F.a; i < F.n; i++) if (F.rel[i] >= lo && F.rel[i] < hi) { H = Math.max(H, F.h[i]); Lo = Math.min(Lo, F.l[i]); k++; }
      if (k >= 2) L.push({ p: H, nm: nm + 'h', fr: hi }, { p: Lo, nm: nm + 'l', fr: hi });
    };
    const pd = L.filter((x) => x.nm.startsWith('pd')), pw = L.filter((x) => x.nm.startsWith('pw')); L.length = 0; L.push(...pd);
    add('on', 0, 930); add('as', 120, 360); add('lo', 480, 660); add('or', 930, 960); L.push(...pw);
    return L;
  }
  function srDay(F, ctx, typ) {
    const M = [], L = srLevels(F, ctx), { a, n, c, h, l, o, atr, rel, mod, t } = F, live = new Map();
    let took = false;
    for (const x of L) {                                                // the member's own scan (tools/second_sr.gen_reclaim)
      x.known = n > a && rel[n - 1] >= x.fr;
      if (!x.known) continue;
      let k = a; while (k < n && rel[k] < x.fr) k++;
      x.k = t[k];
      let j = a + 1; while (j < n && x.fr > 0 && rel[j] < x.fr + 5) j++;
      for (; j < n && rel[j] < 1315; j++) {
        if (c[j - 1] > x.p && l[j] < x.p) { x.j = j; x.dr = 1; break; }
        if (c[j - 1] < x.p && h[j] > x.p) { x.j = j; x.dr = -1; break; }
      }
      if (x.j === undefined) continue;
      const A = atr[x.j - 1], s = x.dr;
      for (let q = x.j; q < Math.min(x.j + W_SR, n) && rel[q] < 1315; q++) if (c[q] * s > x.p * s) { x.sig = q; break; }
      if (x.sig === undefined) continue;
      x.body = !((c[x.sig] - o[x.sig]) * s < 0.3 * A);
      x.idm = false;
      for (let f = Math.max(a, x.j - 36); f < x.j - 2 && !x.idm; f++) if (swing(F, f, s > 0, true)) { const fp = (s > 0 ? l[f] : h[f]) * s; x.idm = x.p * s < fp && fp <= x.p * s + A; }
    }
    const taken = (p, dr) => M.some((x) => x.px === r2(p) && x.dr === dr);
    for (let i = a; i < n; i++) {
      const T = t[i] + 300, nm = mod[i] + 5;
      if (nm >= 1080 || nm < SR_WIN[0] - 30) continue;
      const hours = nm >= SR_WIN[0] && nm < SR_WIN[1];
      let now = null;
      for (const x of L) {
        let m = live.get(x);
        if ((m && (m.done || m.held)) || !x.known || rel[i] < x.fr) continue;
        const p = x.p;
        if (nm >= SR_WIN[1] || took) { if (m) m.no(T, took ? 'one' : 'hours'); continue; }
        if (x.j === undefined || x.j > i) {
          const dr = Math.sign(c[i] - p);
          if (m && dr !== m.dr) { m.no(T, 'side'); continue; }
          const far = atr[i] > 0 ? Math.abs(c[i] - p) / atr[i] : 99;
          if (!dr || (!m && far > SHOW)) continue;
          if (!m) { if (taken(p, dr)) continue; m = new Mock('sr', dr, nameOf(x.nm, ctx.prev), r2(p)); live.set(x, m); M.push(m); }
          const was = m.last ? m.last.c : null, cl = far <= NEAR || (was === 'sr.near' && far <= FAR), code = cl ? 'sr.near' : 'sr.wait';
          if (was !== code) m.step(T, cl ? 'close' : 'waiting', code, plan(dr, p, p - dr * typ, p + dr * 2 * typ));
          continue;
        }
        const dr = x.dr;
        if (x.sig !== undefined ? x.sig < i : i >= x.j + W_SR) continue;
        if (!m) {
          if ((!hours && x.sig === i) || taken(p, dr)) continue;
          m = new Mock('sr', dr, nameOf(x.nm, ctx.prev), r2(p)); live.set(x, m); M.push(m);
        }
        if (m.dr !== dr) { m.no(T, 'side'); continue; }
        let ext = dr > 0 ? Infinity : -Infinity;
        for (let q = x.j; q <= i; q++) ext = dr > 0 ? Math.min(ext, l[q]) : Math.max(ext, h[q]);
        const stop = ext - dr * TICK;
        if (x.sig === i) {
          if (!x.body) { m.no(T, 'body'); continue; }
          if (!x.idm) { m.no(T, 'idm'); continue; }
          if (!hours) { m.no(T, 'hours'); continue; }
          const p0 = plan(dr, c[i], stop, c[i] + dr * 2 * (c[i] - stop) * dr);
          m.step(T, 'close', codeOf('signal', dr, p0), p0);
          if (i + 1 >= F.N) continue;
          const e = o[i + 1] + dr * TICK, risk = (e - stop) * dr;
          if (risk > MAXR || risk < 6) { refuse(m, T, risk); continue; }
          if (now) { m.no(T + 1, 'one'); continue; }
          const tg = e + dr * 2 * risk, w = walk(path(F, i + 1), dr, e, stop, tg, { five: true, check: true });
          m.trade(T, e, stop, tg, null, w.out); now = m;
          continue;
        }
        if (i === x.j + W_SR - 1 || rel[i] >= 1315) { m.no(T, 'turn'); continue; }
        if (m.last && (m.last.c === 'sr.swept' || m.last.c === 'deep') && m.last.st === r2(stop)) continue;
        const e = p + dr * TICK;
        const p0 = plan(dr, e, stop, e + dr * 2 * (e - stop) * dr);
        m.step(T, 'close', codeOf('sr.swept', dr, p0), { by: t[i] + 300 * (x.j + W_SR - i), ...p0 });
      }
      if (now) { took = true; M.forEach((m) => { if (!m.done && !m.steps.some((z) => z.s === 'on')) m.no(T + 1, 'one'); }); }
    }
    const levels = L.filter((x) => x.known).map((x) => ({ id: x.nm, name: nameOf(x.nm, ctx.prev), px: r2(x.p), k: x.k, ...(x.j !== undefined ? { tk: t[x.j] + 300 } : {}) }));
    return [M, levels];
  }

  const BOX = [['asia20', 1200, 1440], ['asia18', 1080, 1440], ['asia19', 1140, 1440], ['lon25', 120, 300], ['lon34', 180, 240], ['lon23', 120, 180], ['ny89', 480, 540], ['ny830', 510, 570], ['ny930', 570, 600],
    ['ny9301030', 570, 630], ['pre', 240, 570]];
  /** engine/lit.Market.levels for the running session: [side (1 = a low), price, known at bar, name] */
  function litLevels(F, ctx) {
    const L = [], { a, n, mod, h, l, atr } = F, D = [], BU = [];
    for (const [nm, x, y] of BOX) {
      let H = -Infinity, Lo = Infinity, k = 0, z = 0;
      for (let i = a; i < n; i++) if (mod[i] >= x && mod[i] < y) { H = Math.max(H, h[i]); Lo = Math.min(Lo, l[i]); k++; z = i; }
      if (k >= 2) L.push([-1, H, z, nm + '_h'], [1, Lo, z, nm + '_l']);
    }
    for (const [side, p, nm, cls] of ctx.lit) (cls === 'buildup' ? BU : D).push([side === 'low' ? 1 : -1, p, a - 1, nm]);
    L.push(...D);
    const gap = (g, nm) => { if (g[0] !== g[1] && Math.abs(g[1] - g[0]) >= TICK) g.sort((x, y) => x - y).forEach((p) => L.push([p > F.o[a] ? -1 : 1, p, a - 1, nm])); };
    if (n > a) {
      if (ctx.gap.week) gap([ctx.gap.week[0], ctx.gap.week[1] == null ? F.o[a] : ctx.gap.week[1]], 'nwog');
      gap([ctx.gap.day, F.o[a]], 'ndog');
    }
    const add = [];
    for (const s of [1, -1]) {                                         // build-ups confirmed inside the session (engine/lit.buildups)
      const v = s > 0 ? l : h, idx = [];
      for (let j = 2; j + 2 < n; j++) if (swing(F, j, s > 0, false)) idx.push(j);
      for (let q = 0; q < idx.length; q++) {
        const j = idx[q], tol = Math.max(1.5, 0.15 * atr[j]);
        if (j + 2 < a) continue;
        for (let r = q - 1; r >= 0 && j - idx[r] <= 288; r--) {
          const k = idx[r];
          if (j - k < 3 || Math.abs(v[j] - v[k]) > tol) continue;
          const lev = s > 0 ? Math.min(v[j], v[k]) : Math.max(v[j], v[k]);
          let ok = true;
          for (let i = k + 1; i < j && ok; i++) if (s > 0 ? v[i] <= lev : v[i] >= lev) ok = false;
          if (ok) { add.push([s, lev, j + 2, s > 0 ? 'bu_l' : 'bu_h']); break; }
        }
      }
    }
    add.sort((x, y) => x[2] - y[2]);
    return L.concat(BU, add);
  }
  const inMd = (m) => MD_WIN.some(([x, y]) => m >= x && m < y);
  function mdDay(F, ctx, one1) {
    const M = [], { a, n, t, o, h, l, c, mod, atr, line, vix } = F, L = litLevels(F, ctx), ev = {}, names = new Map();
    for (const [s, p, ki, nm] of L) {
      if (!names.has(s + '|' + p)) names.set(s + '|' + p, nm);
      for (let i = Math.max(ki + 1, a); i < n; i++) if (s > 0 ? l[i] < p : h[i] > p) {
        const q = (ev[i] = ev[i] || {});
        if (q[s] === undefined || (p - q[s]) * -s > 0) q[s] = p;
        break;
      }
    }
    const order = (q) => [-1, 1].filter((s) => q && q[s] !== undefined).map((s) => [s, q[s]]);
    const cisd = (x, dr) => {
      const ag = (q) => (c[q] - o[q]) * dr < 0; let j = x;
      while (j > x - 3 && !ag(j)) j--;
      if (!ag(j)) return null;
      while (j - 1 >= 0 && ag(j - 1) && j > x - 30) j--;
      return o[j];
    };
    const fades = (g, j, dr) => {                                      // MACD weaker at the new extreme than at the last 48 bars' swing
      const x = g.x, v = dr > 0 ? l : h; let P = -1;
      for (let q = Math.max(0, x - 48); q <= x - 3; q++) if (q + 2 <= j && swing(F, q, dr > 0, true) && (P < 0 || (v[P] - v[q]) * dr > 0)) P = q;
      return P >= 0 && (g.ext - v[P]) * dr <= 0 && (line[x] - line[P]) * dr > 0;
    };
    const act = { 1: [], '-1': [] }, shown = { 1: null, '-1': null }; let took = false;
    for (let j = a; j < n; j++) {
      const T = t[j] + 300, nm = mod[j] + 5;
      if (mod[j] >= 930 && mod[j] < 1080) break;
      const hours = inMd(nm % 1440), E = order(ev[j]);
      for (const dr of [1, -1]) {
        for (const [s, p] of E) if (s === dr) act[dr].push({ i: j, px: p, ext: dr > 0 ? l[j] : h[j], x: j });
        let turned = false, z = null; const stay = [];
        for (const g of act[dr]) {
          const v = dr > 0 ? l[j] : h[j];
          if ((v - g.ext) * dr < 0) { g.ext = v; g.x = j; }
          const lev = j !== g.x ? cisd(g.x, dr) : null;
          if (lev !== null && (c[j] - lev) * dr > 0) { turned = true; if (!z && fades(g, j, dr)) z = g; } else if (j < g.i + W_MD - 1) stay.push(g);
        }
        act[dr] = stay;
        let m = shown[dr];
        if (took || !hours) { if (m) { m.no(T, took ? 'one' : 'hours'); shown[dr] = null; } continue; }
        const deep = (g) => (atr[g.i] > 0 ? (g.px - g.ext) * dr / atr[g.i] : 0) >= 0.5;
        if (z && deep(z)) {
          if (!m) { m = new Mock('macd', dr, nameOf(names.get(dr + '|' + z.px) || '', ctx.prev), z.px); M.push(m); }
          shown[dr] = null;
          const stop = z.ext - dr * TICK, p0 = plan(dr, c[j], stop, band(dr, c[j], stop, vix));
          m.step(T, 'close', codeOf('signal', dr, p0), p0);
          if (j + 1 >= F.N) continue;
          const P = path(F, j + 1, null, one1), e = P[0][1] + dr * TICK, risk = (e - stop) * dr;
          if (risk > MAXR || risk < 6) { refuse(m, T, risk); continue; }
          const tp = band(dr, e, stop, vix);
          if (tp == null) { m.no(T + 1, 'goal', { risk: riskUsd(risk) }); continue; }
          m.trade(T, e, stop, tp, null, walk(P, dr, e, stop, tp, { check: true }).out);
          took = true;
          if (shown[-dr]) { shown[-dr].no(T + 1, 'one'); shown[-dr] = null; }
          continue;
        }
        if (m && !stay.length) { m.no(T, turned ? 'div' : 'turn'); shown[dr] = null; continue; }
        if (!stay.length) continue;
        const g = stay[0];
        if ((g.px - g.ext) * dr < 0.5 * atr[g.i]) continue;
        if (!m) { m = shown[dr] = new Mock('macd', dr, nameOf(names.get(dr + '|' + g.px) || '', ctx.prev), g.px); M.push(m); }
        const stop = g.ext - dr * TICK, lev = cisd(g.x, dr); let e = lev !== null ? lev : c[j];
        if ((e - stop) * dr < 6) e = stop + dr * 6;
        const p0 = plan(dr, e, stop, band(dr, e, stop, vix)), code = codeOf('macd.swept', dr, p0);
        if (m.last && m.last.c === code && (code === 'nogoal' || (m.last.st === p0.st && m.last.e === p0.e))) continue;
        m.step(T, 'close', code, { by: t[g.i] + 300 * W_MD, ...p0 });
      }
    }
    return M;
  }

  function emaTrack(F, dr) {
    const { a, n } = F, L = dr > 0 ? F.l : F.h, out = {}; let act = null, pb = -9;
    for (let i = a; i < n; i++) {
      const C = F.c[i] * dr, O = F.o[i] * dr, lo = L[i] * dr;
      if (C < O) {
        if (!act) act = [i, O, lo]; else if (i !== pb + 1 && lo < act[2]) act[1] = O;
        pb = i; act[2] = Math.min(act[2], lo); out[i] = ['run', ...act]; continue;
      }
      if (!act) continue;
      act[2] = Math.min(act[2], lo);
      if (i - act[0] > 24) { act = null; continue; }
      out[i] = [C > act[1] ? 'turn' : 'run', ...act];
      if (C > act[1]) act = null;
    }
    return out;
  }
  function emaFacts(F, i, dr, run) {
    const L = dr > 0 ? F.l : F.h, start = run[1], low = run[3], A = F.atr[i]; let sw = false, seen = 0, lb = start;
    for (let q = i - 2; q > i - 49 && q >= 0; q--) if (swing(F, q, dr > 0, false)) {
      if (++seen > 20) break;
      const p = L[q] * dr; if (q + 2 < start && p > low && p - low < 1.5 * A) sw = true;
    }
    for (let q = start; q <= i; q++) if (L[q] * dr < L[lb] * dr) lb = q;
    return [low <= F.e50[lb] * dr + 0.1 * A, sw];
  }
  function emaDay(F, ctx, typ) {
    const M = [], { a, n, t, mod, c, o, atr, vix } = F, tr = { 1: emaTrack(F, 1), '-1': emaTrack(F, -1) }; let m = null;
    for (let i = a; i < n; i++) {
      const T = t[i] + 300, nm = mod[i] + 5;
      if (nm >= 1080 || !(nm >= EMA_WIN[0] && nm < EMA_WIN[1]) || dowOf(ctx.day) === 1) { if (m && !m.done) m.no(T, 'hours'); m = null; continue; }
      const dr = F.t15[i] === F.t60[i] ? F.t15[i] : 0;
      if (m && dr !== m.dr) { m.no(T, 'trend'); m = null; }
      if (!dr) continue;
      const e50 = F.e50[i], run = tr[dr][i], [touch, sw] = run ? emaFacts(F, i, dr, run) : [false, false];
      if (!m) { m = new Mock('ema', dr, NAMES.e50, r2(e50)); M.push(m); }
      if (run && run[0] === 'turn' && touch) {
        if (!sw) { m.no(T, 'sweep'); m = null; continue; }
        const stop = run[3] * dr - dr * TICK, p0 = plan(dr, c[i], stop, band(dr, c[i], stop, vix));
        m.step(T, 'close', codeOf('signal', dr, p0), { px: r2(e50), ...p0 });
        if (i + 1 >= F.N) { m = null; continue; }
        const e = o[i + 1] + dr * TICK, risk = (e - stop) * dr, tg = band(dr, e, stop, vix);
        if (risk > MAXR || risk < 6) { refuse(m, T, risk); m = null; continue; }
        if (tg == null) { m.no(T + 1, 'goal', { risk: riskUsd(risk) }); m = null; continue; }
        const w = walk(path(F, i + 1), dr, e, stop, tg, { five: true, be: 1, beo: 1.25 });
        m.trade(T, e, stop, tg, w.moved, w.out);
        return M;
      }
      const near = run && run[0] === 'run' && touch, last = m.last, st = near ? 'close' : 'waiting'; let e = e50, stop = e50 - dr * typ;
      if (near) { stop = run[3] * dr - dr * TICK; e = dr * Math.max(dr * stop + 6, run[2]); }
      const p0 = plan(dr, e, stop, band(dr, e, stop, vix)), code = codeOf(near ? 'ema.touch' : 'ema.wait', dr, p0);
      if (last && last.s === st && last.c === code && (code === 'nogoal' || (near ? last.st === p0.st && last.e === p0.e : Math.abs(last.px - e50) < atr[i]))) continue;
      m.step(T, st, code, { px: r2(e50), ...p0 });
    }
    return M;
  }

  /** the account: one position at a time, two trades a day; on one bar EMA, then MACD, then S/R */
  function pool(M) {
    const O = (m) => KINDS.indexOf(m.kind), on = (m) => m.steps.find((z) => z.s === 'on').t; let busy = 0, k = 0;
    M.filter((m) => m.steps.some((z) => z.s === 'on')).sort((x, y) => on(x) - on(y) || O(x) - O(y)).forEach((m) => {
      const t = on(m), why = t - 1 < busy ? 'busy' : k >= POOL_MAX ? 'two' : null;
      if (why) { m.steps = m.steps.filter((z) => z.t < t); m.done = false; m.no(t, why); return; }
      k++; busy = m.done ? m.last.t : Infinity;
    });
    return M.filter((m) => m.steps.length).sort((x, y) => x.steps[0].t - y.steps[0].t || O(x) - O(y) || y.dr - x.dr || x.px - y.px || (x.name < y.name ? -1 : x.name > y.name ? 1 : 0));
  }
  /** the running session from bars since 18:00 ET: {mock, levels} in the file's own shape */
  function session(ctx, bars, typ, opt) {
    const F = frame(ctx, bars, opt && opt.now), one1 = new Map();
    if (opt && opt.ones) for (const b of opt.ones) { const k = Math.floor(b[0] / 300) * 300; if (!one1.has(k)) one1.set(k, []); one1.get(k).push(b); }
    const [sm, levels] = srDay(F, ctx, typ.sr), M = pool(emaDay(F, ctx, typ.ema).concat(mdDay(F, ctx, one1), sm));
    return { mock: M.map((m, i) => ({ id: m.kind + (i + 1), kind: m.kind, side: m.dr > 0 ? 'long' : 'short', name: m.name, px: r2(m.px),
      steps: m.steps.map((z) => { const q = { ...z }; delete q.k; if (q.px === r2(m.px)) delete q.px; return q; }) })), levels };
  }

  // ------------------------------------------------------------------------------------------------ the page's side
  /** the published pause (renaissance/trading_state.json) at `now`: {on, until} */
  function pause(state, now) {
    const p = (state && state.pause) || {}, day = new Date(local(now) * 1000).toISOString().slice(0, 10), ymd = /^\d{4}-\d\d-\d\d$/;
    const on = ymd.test(p.until || '') && day < p.until && !(p.from && day < p.from);
    return { on, until: on ? p.until : null };
  }
  function open(doc, state) {
    const days = doc.days || {}, nx = doc.next || null, get = (list, T, H) => list.map((m) => at(m, T, doc, H)).filter(Boolean);
    return {
      doc, days: Object.keys(days).sort(),
      day: (d, T) => (days[d] ? get(days[d].mock, T == null ? Infinity : T, doc.hist0) : []),
      levels: (d, T) => (days[d] ? days[d].levels : []).filter((x) => T == null || x.k <= T).map((x) => ({ ...x, taken: x.tk != null && (T == null || x.tk <= T) ? x.tk : null, tk: undefined })),
      next: () => (nx ? { day: nx.day, opens: nx.opens, asof: nx.asof, src: nx.src, missing: nx.missing, notes: nx.notes, mock: get(nx.mock, Infinity, doc.hist) } : null),
      /** the live plans; before a rule has drawn anything the next session's scenarios stay up until their level is reached */
      live: (bars, opt) => {
        opt = opt || {};
        const mine = nx ? bars.filter((b) => b[0] >= nx.ctx.t0 && b[0] < nx.ctx.t0 + 86400 - 3600) : [];
        const late = nx && opt.now != null && opt.now >= nx.ctx.t0 + 82800;
        if (late) return { ok: false, late: true, mock: [], levels: [], src: nx.src };   // last night's file is a session old: nothing to draw until the new one
        if (!mine.length) return { ok: false, mock: nx ? get(nx.mock, Infinity, doc.hist) : [], levels: [], src: nx ? nx.src : null };
        const S = session(nx.ctx, mine, nx.typ, opt), mock = get(S.mock, Infinity, doc.hist), hit = (m) => mine.some((b) => (m.side === 'long' ? b[3] < m.px : b[2] > m.px));
        const wait = get(nx.mock, Infinity, doc.hist).filter((m) => m.kind !== 'ema' && !hit(m) && !mock.some((q) => q.kind === m.kind && q.px === m.px));
        return { ok: true, mock: mock.concat(wait), levels: S.levels.map((x) => ({ ...x, taken: x.tk || null, tk: undefined })), src: nx.src };
      },
      pause: (now) => pause(state, now), badge: (now) => (pause(state, now).on ? 'Mock-up. Trading is off.' : 'Mock-up. Not an order.'),
    };
  }
  /** Zlarior stays paused: a page may draw its recorded setups only under this label, and off until he turns it on */
  const LIT = { label: 'Zlarior (paused)', on: false };
  return { open, session, at, pause, openTail, LIT, NAMES };
});
