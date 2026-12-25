/* The director: turns any session into scenes, by rule. No screen. scenes(M) -> [{key, title, say: [[from T, words]], T0, T1, at, dur, a, b, plan}]
   a / b = the camera at the start and the end of the shot: w0, w1 (time at the left and right edge), yaw, pitch, roll (degrees), p (price span, worked out from the bars).
   Rules (all from the data):
     day     the whole session                      night   its lowest and highest price between 6 PM and 9:30 AM
     news    a high-impact release on the calendar   open    the first ten minutes of New York
     plan / result   every trade ATLAS's rules took  no      no trade that day: the plan that came nearest (a level swept, then refused)
     sweep   the level taken after 9:30 with the largest move in the next hour      turn    the New York price with the largest move into it and out of it
     fight   the busiest five minutes of New York that no other scene shows         end     where the recording stops
   Two scenes about the same ten minutes: the one higher on the list of importance stays. 40 to 60 seconds in all. */
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(require('./model.js')); else root.FilmDirector = make(root.FilmModel); })(typeof self !== 'undefined' ? self : this, function (F) {
  'use strict';
  const { clock, fp, fn, pts } = F, cap = (s) => s[0].toUpperCase() + s.slice(1), MIN = 60;
  function scenes(M) {
    const { t0, end, ny, H, L, C, O } = M, I = (t) => Math.max(0, Math.min(M.n, Math.round((t - t0) / 60))), five = M.bars(300), out = [];
    const ext = (a, b) => { let h = I(a), l = h; for (let i = h; i < I(b); i++) { if (H[i] > H[h]) h = i; if (L[i] < L[l]) l = i; } return { h, l, hi: H[h], lo: L[l], th: t0 + h * 60, tl: t0 + l * 60 }; };
    const nyIn = end > ny, all = ext(t0, end), last = C[M.n - 1], chg = last - M.prevClose;
    const add = (s) => { s.T1 = Math.min(s.T1, end); s.T0 = Math.max(t0, s.T0); s.at = s.at == null ? s.T1 : s.at; out.push(s); };
    // the whole day
    const span = end - t0;
    add({ key: 'day', rank: 99, title: M.title, say: [[0, `${pts(all.hi - all.lo)[0].toUpperCase() + pts(all.hi - all.lo).slice(1)} from low to high. It ended at ${fp(last)}, ${pts(chg)} ${chg >= 0 ? 'above' : 'under'} ${M.prevName}'s close.`]], T0: end, T1: end, at: end, dur: 5.5,
      a: { w0: t0, w1: end + span * 0.12, yaw: 30, pitch: 24, roll: -1.5 }, b: { w0: t0, w1: end + span * 0.05, yaw: 17, pitch: 15, roll: 0 } });
    // the night: its two extremes, in the order they came
    const ne = Math.min(ny, end), N = ext(t0, ne), night = [['low', N.tl, N.lo], ['high', N.th, N.hi]].sort((x, y) => x[1] - y[1]);
    night.forEach((x, k) => { const T0 = k ? Math.max(night[0][1] + 30 * MIN, x[1] - 150 * MIN) : t0 + Math.max(0, x[1] - t0 - 240 * MIN), T1 = Math.min(ne, x[1] + 40 * MIN);
      const move = k ? x[2] - night[0][2] : 0; if (T1 - T0 < 20 * MIN) return;
      add({ key: 'night' + x[0], rank: 6, title: x[0] === 'low' ? 'The low of the night' : 'The high of the night',
        say: [[0, k ? `${clock(T0)}: ${fp(M.px(T0))}, and the night is not done.` : T0 === t0 ? `The session opens at ${fp(O[0])} on ${M.prevName === 'Friday' ? 'Sunday' : M.prevName} evening.` : `${clock(T0)}: price sits at ${fp(M.px(T0))}.`], [x[1], `${clock(x[1])}: ${fp(x[2])}, the ${x[0] === 'low' ? 'lowest' : 'highest'} price before New York opens` + (k ? `, ${pts(move)} from the other end.` : '.')]],
        T0, T1, at: x[1], focus: x[2], dur: k ? 4.8 : 5.2, a: { w0: T0 - 60 * MIN, w1: T0 + 150 * MIN, yaw: 26, pitch: 12, roll: 1 }, b: { w0: T1 - 170 * MIN, w1: T1 + 45 * MIN, yaw: 14, pitch: 16, roll: 0 } }); });
    // news
    M.news.filter((e) => e.high && e.t < end - 600).slice(0, 2).forEach((e) => { const b = five[(e.t - t0) / 300]; if (!b) return;
      add({ key: 'news', rank: 8, title: e.title.replace(/\s*\(.*\)/, '').replace('Non-Farm Payrolls', 'The jobs report'), say: [[0, `${clock(e.t)} is on the calendar as a big one. Before it: ${fp(M.px(e.t))}.`], [e.t + 300, `The first five minutes ran ${pts(b.h - b.l)} and traded ${fn(b.v)} contracts.`]],
        T0: e.t - 6 * MIN, T1: e.t + 12 * MIN, at: e.t + 300, dur: 5.5, a: { w0: e.t - 60 * MIN, w1: e.t + 25 * MIN, yaw: 22, pitch: 12, roll: 0 }, b: { w0: e.t - 32 * MIN, w1: e.t + 24 * MIN, yaw: 10, pitch: 18, roll: 0 } }); });
    if (nyIn) {
      const o = five[(ny - t0) / 300];
      add({ key: 'open', rank: 9.5, title: 'New York opens', say: [[0, `9:30 AM at ${fp(o.o)}.`], [ny + 300, o.d == null ? `${fn(o.v)} contracts in five minutes, over ${pts(o.h - o.l)}.` : `${fn(o.v)} contracts in five minutes. The recorder split ${fn(o.buy + o.sell)} of them: ${fn(o.buy)} bought, ${fn(o.sell)} sold.`]],
        T0: ny - 4 * MIN, T1: Math.min(end, ny + 10 * MIN), at: ny + 300, dur: 6, a: { w0: ny - 50 * MIN, w1: ny + 22 * MIN, yaw: 24, pitch: 10, roll: -1 }, b: { w0: ny - 11 * MIN, w1: ny + 13 * MIN, yaw: 7, pitch: 9, roll: 0 } });
      // the trades ATLAS's rules took, or the nearest refusal
      const list = M.plans(end), took = list.filter((m) => m.tOn != null);
      const when = (id, T) => { const m = M.plans(T).find((x) => x.id === id); return m ? m.when : ''; };
      took.forEach((m) => { const tl = m.tOn, T0 = Math.max(m.t0, tl - 12 * MIN), run = Math.max(10 * MIN, (m.tEnd || end) - tl), sig = m.steps.filter((s) => s.t < tl).map((s) => s.t);
        const say = [[0, when(m.id, T0 + 1)]]; if (sig.length && sig[sig.length - 1] > T0) say.push([sig[sig.length - 1], when(m.id, sig[sig.length - 1] + 0.5)]); say.push([tl, when(m.id, tl + 1)]);
        add({ key: 'plan', rank: 10, plan: m.id, title: 'ATLAS has a plan', say, T0, T1: tl + 30, at: tl, dur: 7.5, a: { w0: tl - 70 * MIN, w1: tl + 25 * MIN, yaw: 20, pitch: 12, roll: 0 }, b: { w0: tl - 34 * MIN, w1: tl + 32 * MIN, yaw: 8, pitch: 8, roll: 0 } });
        if (m.tEnd && m.tEnd <= end) add({ key: 'result', rank: 10, plan: m.id, title: m.state === 'won' ? 'It reaches the goal' : 'It hits the exit', say: [[0, when(m.id, tl + 1)], [m.tEnd, when(m.id, m.tEnd + 1)]], T0: tl + 30, T1: m.tEnd + Math.max(60, run * 0.08), at: m.tEnd, dur: 5.5,
          a: { w0: tl - 34 * MIN, w1: tl + 32 * MIN, yaw: 8, pitch: 8, roll: 0 }, b: { w0: tl - 25 * MIN - run * 0.2, w1: m.tEnd + 14 * MIN + run * 0.35, yaw: -10, pitch: 14, roll: 0 } }); });
      if (!took.length) { const q = list.filter((m) => m.kind !== 'ema' && m.steps.some((s) => /swept/.test(s.code)) && m.tEnd > ny), m = q[q.length - 1];
        if (m) { const s = m.steps.find((x) => /swept/.test(x.code)).t; add({ key: 'no', rank: 9, plan: m.id, title: 'ATLAS says no', say: [[0, when(m.id, m.t0 + 1)], [s, when(m.id, s + 1)], [m.tEnd, when(m.id, m.tEnd + 1)]], T0: Math.max(m.t0, s - 12 * MIN), T1: m.tEnd + 2 * MIN, at: m.tEnd, dur: 7.5,
          a: { w0: s - 60 * MIN, w1: s + 28 * MIN, yaw: 20, pitch: 13, roll: 0 }, b: { w0: m.tEnd - 32 * MIN, w1: m.tEnd + 18 * MIN, yaw: 8, pitch: 8, roll: 0 } }); } }
      // the level that mattered most after the open
      let best = null; const used = out.filter((x) => x.plan).map((x) => list.find((m) => m.id === x.plan).px); M.levels(end).filter((l) => l.taken && !used.includes(l.px) && l.taken >= ny + 15 * MIN && l.taken < Math.min(end, M.midnight + 57600) - 30 * MIN).forEach((l) => { const e = ext(l.taken, Math.min(end, l.taken + 3600)), s = Math.max(e.hi - l.px, l.px - e.lo); if (!best || s > best.s) best = { l, s }; });
      if (best) { const { l } = best, tk = l.taken, k = Math.floor((tk - t0) / 300); let back = null; for (let j = k; j < k + 6 && j < five.length; j++) if (l.up ? five[j].c < l.px : five[j].c > l.px) { back = five[j].t + 300; break; }
        const T1 = tk + 32 * MIN, g = M.px(tk + 30 * MIN) - l.px, beyond = l.up ? g > 0 : g < 0;
        add({ key: 'sweep', rank: 8.5, level: l.id, title: `${cap(l.name)} ${back && !beyond ? 'is swept' : 'breaks'}`, say: [[0, `${fp(l.px)} is the line to watch.`], [tk, `${clock(tk)}: price trades through ${fp(l.px)}.`], [tk + 30 * MIN, `Thirty minutes later it is ${pts(g)} ${g >= 0 ? 'above' : 'under'} it` + (back && !beyond ? '. The break did not hold.' : '.')]], T0: tk - 14 * MIN, T1, at: tk, focus: l.px, dur: 6,
          a: { w0: tk - 80 * MIN, w1: tk + 20 * MIN, yaw: 24, pitch: 8, roll: 1 }, b: { w0: tk - 36 * MIN, w1: tk + 50 * MIN, yaw: 9, pitch: 14, roll: 0 } }); }
      // the turn
      let tb = null; for (let i = I(ny + 900); i < M.n - 45; i++) for (const up of [0, 1]) { const p = up ? H[i] : L[i], t = t0 + i * 60, a = ext(Math.max(ny, t - 5400), t + 60), z = ext(t, Math.min(end, t + 5400)); if (up ? a.hi > p || z.hi > p : a.lo < p || z.lo < p) continue; const s = Math.min(up ? p - a.lo : a.hi - p, up ? p - z.lo : z.hi - p); if (!tb || s > tb.s) tb = { s, t, p, up, z: up ? z.tl : z.th, zp: up ? z.lo : z.hi }; }
      if (tb) add({ key: 'turn', rank: 7, title: 'The turn', say: [[0, `Price has been ${tb.up ? 'rising' : 'falling'} into ${clock(tb.t, 1)}.`], [tb.t, `${clock(tb.t)}: ${fp(tb.p)}. It turns here.`], [tb.z, `By ${clock(tb.z)} it has moved ${pts(tb.zp - tb.p)} the other way.`]], T0: tb.t - 40 * MIN, T1: Math.max(tb.z + 4 * MIN, tb.t + 20 * MIN), at: tb.t, focus: tb.p, dur: 5.6,
        a: { w0: tb.t - 110 * MIN, w1: tb.t + 20 * MIN, yaw: 24, pitch: 18, roll: 0 }, b: { w0: tb.t - 70 * MIN, w1: tb.z + 40 * MIN, yaw: -12, pitch: 12, roll: 0 } });
      // the heaviest five minutes after the open
      let f = null; const busy = out.filter((x) => x.rank < 98); for (let j = (ny - t0) / 300 + 2; j < five.length; j++) if (five[j].v && (!f || five[j].v > f.v) && !busy.some((x) => Math.abs(x.at - five[j].t - 300) < 10 * MIN)) f = five[j];
      if (f) { let m = null; if (f.cells) for (const c of f.cells) if (!m || c[1] + c[2] > m[1] + m[2]) m = c;
        add({ key: 'fight', rank: 6.5, title: 'A hard fight', say: [[0, `${clock(f.t)}. The next five minutes are among the busiest of the day.`], [f.t + 300, `${fn(f.v)} contracts` + (m ? `. At the busiest price, ${fp(m[0])}, the recorder saw ${fn(m[1])} bought and ${fn(m[2])} sold.` : ` over ${pts(f.h - f.l)}.`)]], T0: f.t - 60, T1: f.t + 6.5 * MIN, at: f.t + 300, dur: 6,
          a: { w0: f.t - 26 * MIN, w1: f.t + 14 * MIN, yaw: 16, pitch: 10, roll: 0 }, b: { w0: f.t - 7 * MIN, w1: f.t + 9 * MIN, yaw: 5, pitch: 5, roll: 0 } }); }
    }
    const P = M.profile(end), top = P.top;
    add({ key: 'end', rank: 98, title: nyIn && end - M.midnight < 57600 ? `The recording stops at ${clock(end)}` : 'The close', say: [[0, `The last stretch, from ${fp(M.px(Math.max(ny, end - 150 * MIN)))}.`], [end, `It ends at ${fp(last)}. Most contracts traded near ${fp(Math.floor(top / 2) * 2)}. Now it is yours: drag, pinch, hold.`]], T0: Math.max(ny, end - 150 * MIN), T1: end, at: end, dur: 6,
      a: { w0: end - 200 * MIN, w1: end + 20 * MIN, yaw: -16, pitch: 12, roll: 0 }, b: { w0: t0, w1: end + span * 0.05, yaw: 0, pitch: 0, roll: 0, flat: true } });
    // cut the film: in time order, one scene per moment, 40 to 60 seconds
    let s = out.filter((x) => x.rank >= 98), rest = out.filter((x) => x.rank < 98).sort((a, b) => b.rank - a.rank || a.at - b.at);
    for (const x of rest) { if (s.length >= 11) break; const clash = s.some((y) => y.rank < 98 && !(x.key === 'plan' && y.key === 'result' && x.plan === y.plan || x.key === 'result' && y.key === 'plan' && x.plan === y.plan) && Math.abs(y.at - x.at) < 10 * MIN); if (!clash) s.push(x); }
    s.sort((a, b) => (a.key === 'day' ? -1 : b.key === 'day' ? 1 : a.key === 'end' ? 1 : b.key === 'end' ? -1 : a.at - b.at));
    // time runs on from scene to scene where it can; no shot looks at the empty hours before the session
    s.forEach((x, i) => { const y = s[i - 1]; if (y && i > 1 && x.T0 < y.T1 && x.at - 4 * MIN > y.T0) x.T0 = Math.min(y.T1, x.at - 4 * MIN); for (const c of [x.a, x.b]) { const w = c.w1 - c.w0, lo = t0 - w * 0.04; if (c.w0 < lo && x.key !== 'day') { c.w0 = lo; c.w1 = Math.max(c.w1, lo + w * 0.8); } } });
    const sum = s.reduce((a, x) => a + x.dur, 0), q = sum > 60 ? 60 / sum : sum < 40 ? 40 / sum : 1; let at = 0;
    for (const x of s) { x.dur *= q; x.start = at; at += x.dur; for (const k of ['a', 'b']) { const c = x[k], e = ext(Math.max(t0, c.w0), Math.min(end, Math.max(c.w0 + 60, Math.min(c.w1, Math.max(x.T1, x.T0 + 60))))); let lo = e.lo, hi = e.hi;
      if (x.plan) { const m = M.plans(x.T1).find((y) => y.id === x.plan), use = m && m.tOn != null ? [m.stop, m.target] : m ? [m.px] : []; for (const p of use) if (p != null && Math.abs(p - M.px(x.at)) < 260) { lo = Math.min(lo, p); hi = Math.max(hi, p); } }
      c.p0 = lo; c.p1 = hi; } }
    return s;
  }
  /** market time at second s of a scene: runs to the moment, slows down there, then holds */
  function timeAt(x, s) {
    const u = Math.max(0, Math.min(1, s / x.dur)); if (x.T1 === x.T0) return x.T1;
    const k = 0.5, e = (v) => v * v * (3 - 2 * v); if (x.at <= x.T0 || x.at >= x.T1) return x.T0 + (x.T1 - x.T0) * e(Math.min(1, u / 0.8));
    return u < k ? x.T0 + (x.at - x.T0) * Math.sin(u / k * Math.PI / 2) : x.at + (x.T1 - x.at) * e(Math.min(1, (u - k) / 0.36));
  }
  const words = (x, T) => { let w = x.say[0][1]; for (const s of x.say) if (T >= s[0]) w = s[1]; return w; };
  return { scenes, timeAt, words, length: (s) => (s.length ? s[s.length - 1].start + s[s.length - 1].dur : 0) };
});
