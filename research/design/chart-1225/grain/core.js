/* The grain, core: pure maths, no screen. Runs in the page and in node (test_exact.js).
   One ATOM = 1 or 2 recorded contracts, whichever keeps a session between 150,000 and 250,000 atoms. One SPECK = K atoms;
   the page always says how many contracts a speck is. Atoms are numbered with a running carry over the day, bought and
   sold apart, so specks per bar and side equal contracts / contracts-per-speck within one. */
(function (root) {
  'use strict';
  const TF = [5, 15, 60];
  const STEPS = [1, 2, 5, 10, 20, 50, 100, 200, 500];            // contracts per speck that may be shown
  const fract = x => x - Math.floor(x);
  /* specks among the first x atoms, when atom number i carries a speck if i % K == K >> 1 */
  const F = (x, K) => Math.floor((x + K - 1 - (K >> 1)) / K);
  const isRep = (g, K) => g % K === (K >> 1);

  /* price second by second inside a session: the 1-minute bars, bent to the 5-minute bar's own open / low / high / close.
     The order of high and low inside one minute is not recorded: down-then-up for a rising minute, up-then-down for a falling one. */
  function buildPath(day) {
    const t0 = day.bars[0].t, n = day.bars.length * 300, p = new Float32Array(n + 1), by = new Map(day.min.map(m => [m[0], m]));
    for (let b = 0; b < day.bars.length; b++) {
      const B = day.bars[b], pts = [[0, B.o]];
      for (let k = 0; k < 5; k++) {
        const m = by.get(B.t + k * 60); if (!m) continue;
        const [, o, h, l, c] = m, s = k * 60, cl = v => Math.min(B.h, Math.max(B.l, v));
        if (k) pts.push([s, cl(o)]);
        if (c >= o) pts.push([s + 18, cl(l)], [s + 42, cl(h)]); else pts.push([s + 18, cl(h)], [s + 42, cl(l)]);
        if (k < 4) pts.push([s + 59, cl(c)]);
      }
      // the bar's own extremes always print (the two recordings differ by a tick or two)
      let hi = 1, lo = 1; for (let i = 1; i < pts.length; i++) { if (pts[i][1] > pts[hi][1]) hi = i; if (pts[i][1] < pts[lo][1]) lo = i; }
      if (pts.length > 2) { if (B.h > B.o) pts[hi][1] = B.h; if (B.l < B.o) pts[lo][1] = B.l; } else pts.push([100, B.l], [200, B.h]);
      pts.push([299.5, B.c]);
      let i = 0;
      for (let s = 0; s < 300; s++) {
        while (i < pts.length - 2 && pts[i + 1][0] <= s) i++;
        const a = pts[i], z = pts[i + 1], f = Math.min(1, Math.max(0, (s - a[0]) / Math.max(1, z[0] - a[0])));
        p[b * 300 + s] = a[1] + (z[1] - a[1]) * f;
      }
    }
    p[n] = day.bars[day.bars.length - 1].c;
    return { t0, n, p, at(t) { const s = Math.max(0, Math.min(n, t - t0)), i = Math.floor(s); return i >= n ? p[n] : p[i] + (p[i + 1] - p[i]) * (s - i); } };
  }

  function buildDay(day) {
    const bars = day.bars, t0 = bars[0].t, path = buildPath(day), total = bars.reduce((s, b) => s + b.v, 0);
    const atom = total > 250000 ? 2 : 1;
    // 1. cells -> atoms, carry over the day per side
    const cum = [0, 0], cells = [];                                // cell: bar, row price, side, count
    const minV = new Map(day.min.map(m => [m[0], m[5]]));
    bars.forEach((B, b) => {
      for (const side of [0, 1]) for (const c of B.cells) {        // 0 sold, 1 bought
        const v = side ? c[1] : c[2]; if (!v) continue;
        const a = F(cum[side] + v, atom) - F(cum[side], atom); cum[side] += v;
        if (a) cells.push({ b, px: c[0], side, n: a, v });
      }
    });
    const N = cells.reduce((s, c) => s + c.n, 0);
    // 2. landing times: only inside minutes that traded at that price, never before the price got there
    const birth = new Float32Array(N), barOf = new Uint16Array(N), cellOf = new Uint32Array(N);
    const reach = bars.map((B, b) => {                             // per bar: running low / high by second
      const lo = new Float32Array(300), hi = new Float32Array(300); let L = 1e9, H = -1e9;
      for (let s = 0; s < 300; s++) { const v = path.p[b * 300 + s]; if (v < L) L = v; if (v > H) H = v; lo[s] = L; hi[s] = H; }
      return { lo, hi };
    });
    let i = 0;
    cells.forEach((c, ci) => {
      const R = reach[c.b], B = bars[c.b]; let ft = 0;
      while (ft < 298 && !(R.lo[ft] < c.px + day.bucket && R.hi[ft] >= c.px)) ft++;
      const w = [0, 0, 0, 0, 0], a = [0, 0, 0, 0, 0]; let sum = 0;
      for (let k = 0; k < 5; k++) {
        const s0 = Math.max(ft, k * 60), s1 = k * 60 + 60; if (s0 >= s1 - 1) continue;
        let hit = 0; for (let s = s0; s < s1; s += 2) { const p = path.p[c.b * 300 + s]; if (p >= c.px - 6 && p < c.px + day.bucket + 6) hit++; }
        w[k] = (hit + .15) * (minV.get(B.t + k * 60) || 1); a[k] = s0; sum += w[k];
      }
      if (!sum) { w[4] = sum = 1; a[4] = Math.min(ft, 298); }
      const ph = fract(ci * .618034); let k = 0, acc = 0;
      for (let j = 0; j < c.n; j++, i++) {
        const q = (j + .1 + .8 * ph) / c.n * sum;
        while (k < 4 && (acc + w[k] < q || !w[k])) { acc += w[k]; k++; }
        const e = k * 60 + 60; birth[i] = c.b * 300 + Math.min(299.4, a[k] + (e - a[k]) * Math.min(1, Math.max(0, (q - acc) / (w[k] || 1))));
        barOf[i] = c.b; cellOf[i] = ci;
      }
    });
    // 3. places: for 5m / 15m / 1h, the atom's number inside its bar and side (g) and where its price step starts (c)
    const u16 = new Uint16Array(N * 10), cellAll = [], bucketOf = bars.map(B => TF.map(m => Math.floor(B.t / (m * 60))));
    const start = new Uint32Array(bars.length + 1);
    for (let j = 0; j < N; j++) start[barOf[j] + 1] = j + 1;
    TF.forEach((m, k) => {
      const groups = new Map();                                    // bucket|side -> price -> list of cells in time order
      cells.forEach((c, ci) => {
        const id = bucketOf[c.b][k] * 2 + c.side; let g = groups.get(id); if (!g) groups.set(id, g = new Map());
        let l = g.get(c.px); if (!l) g.set(c.px, l = []); l.push(ci);
      });
      const cg = new Uint32Array(cells.length), cc = new Uint32Array(cells.length), cn = new Uint32Array(cells.length), mx = new Map();                                              // per bar: how many atoms in each price step and side
      for (const [id, g] of groups) {
        let x = 0;
        for (const px of [...g.keys()].sort((a, b) => a - b)) {
          const s = x; for (const ci of g.get(px)) { cg[ci] = x; cc[ci] = s; x += cells[ci].n; }
          for (const ci of g.get(px)) cn[ci] = x - s;
          const bk = id >> 1; if (!mx.has(bk)) mx.set(bk, []); mx.get(bk).push(x - s);
        }
      }
      cellAll.push(mx);
      let first = 0;
      for (let j = 0; j < N; j++) { if (j && cellOf[j] !== cellOf[j - 1]) first = j; const ci = cellOf[j]; u16[j * 10 + k * 3] = cg[ci] + j - first; u16[j * 10 + k * 3 + 1] = cc[ci]; u16[j * 10 + k * 3 + 2] = cn[ci]; }
    });
    const f32 = new Float32Array(N * 4), p0 = bars[0].o;
    for (let j = 0; j < N; j++) {
      const c = cells[cellOf[j]]; f32[j * 4] = c.px - p0; f32[j * 4 + 1] = c.b * 300; f32[j * 4 + 2] = birth[j];
      f32[j * 4 + 3] = (c.side ? 1 : -1) * (1 + .98 * fract(j * .7548776662));   // sign = side, rest = a steady per-atom number
    }
    return { day, N, atom, total, f32, u16, start, cellAll, path, t0, t1: t0 + bars.length * 300, p0, bars };
  }

  /* bars as they stand at time T, grouped to a timeframe */
  function barsAt(D, tf, T) {
    const out = [], w = tf * 60;
    for (let b = 0; b < D.bars.length; b++) {
      const B = D.bars[b]; if (B.t >= T) break;
      let o = B.o, h = B.h, l = B.l, c = B.c, live = false, f = 1, buy = 0, sell = 0;
      if (T < B.t + 300) {
        live = true; h = l = o; const s = Math.floor(T - B.t);
        for (let k = 0; k <= s; k++) { const p = D.path.p[b * 300 + k]; if (p > h) h = p; if (p < l) l = p; }
        const q = v => Math.round(v * 4) / 4; c = D.path.at(T); h = q(Math.max(h, c)); l = q(Math.min(l, c)); c = q(c); f = (T - B.t) / 300;
      }
      for (const x of B.cells) { buy += x[1]; sell += x[2]; }
      const k = Math.floor(B.t / w) * w; let G = out[out.length - 1];
      if (!G || G.t !== k) out.push(G = { t: k, o, h, l, c, buy: 0, sell: 0, live: false, parts: [] });
      G.h = Math.max(G.h, h); G.l = Math.min(G.l, l); G.c = c; G.live = live; G.parts.push(b);
      G.buy += live ? 0 : buy; G.sell += live ? 0 : sell; G.liveBar = live ? b : -1;
    }
    return out;
  }

  /* how to pack: the finest speck that still fits. H = px height of one price step, half = px free beside the spine,
     maxN = most atoms in one step and side in view, smin = smallest readable spacing in px */
  const FILL = .94, HEX = .866;
  const pitch = (H, m) => H * FILL / (m + .5);
  function width(H, m, K, maxN) { return Math.ceil(Math.ceil(maxN / K) / m) * pitch(H, m) * HEX; }
  function choosePack(H, half, maxN, atom, smin) {
    let last = null;
    for (const s of STEPS) {
      if (s % atom) continue; const K = s / atom, top = Math.max(1, Math.floor(H * FILL / smin - .5));
      last = { K, m: top };
      if (pitch(H, top) < smin * .8 && s < 500) continue;
      let best = 0; for (let m = top; m >= 1; m--) { if (width(H, m, K, maxN) <= half) best = m; else break; }
      if (best) return { K, m: best };
    }
    return last;
  }
  const fits = (P, H, half, maxN, smin) => width(H, P.m, P.K, maxN) <= half * 1.04 && pitch(H, P.m) >= smin * .78;

  /* where atom (g, c) sits inside its price step: the same sums as the shader. dx from the spine edge, dy from the step's centre */
  function slot(g, c, K, m, H) {
    const j = F(g, K) - F(c, K), col = Math.floor(j / m), r = j - col * m, p = pitch(H, m);
    const rr = (r % 2 ? -(r + 1) / 2 : r / 2) + (m % 2 ? 0 : .5);
    return { rep: isRep(g, K), j, dx: (col + .5) * p * HEX, dy: rr * p + (m === 1 ? 0 : col % 2 ? -p / 4 : p / 4), p };
  }

  /* a plan as it stands at time T. Waiting plans have no real entry yet: they use the usual stop from history, and say so */
  function mockAt(m, T, price, hist, off) {
    const dr = m.side === 'long' ? 1 : -1, W = hist.medStop, o = { m, dr, level: m.level };
    if (T < m.tOn0) return null;
    if (m.tOn && T >= m.tOn) {
      o.entry = m.entry; o.stop = m.stop; o.target = m.target; o.exact = true; o.ext = m.stop + dr * .25;
      o.state = T < m.tEnd + off ? 'on' : m.end; o.since = T - (m.tEnd + off); return o;
    }
    if (m.end === 'cancelled' && T >= m.tEnd) { o.state = 'cancelled'; o.since = T - m.tEnd; o.why = m.why; }
    else o.state = 'waiting';
    o.entry = m.level; o.stop = m.level - dr * W; o.target = m.level + dr * 2 * W; o.ext = o.stop + dr * 5;
    o.swept = !!m.tSwept && T >= m.tSwept && dr * (m.level - price.ext(m.tSwept, T, dr)) > 0;
    if (o.swept) { const x = price.ext(m.tSwept, T, dr); o.ext = x; const risk = Math.max(6, dr * (m.level - x) + .25); o.stop = m.level - dr * risk; o.target = m.level + dr * 2 * risk; if (o.state === 'waiting') o.state = 'close'; }
    o.near = Math.max(0, 1 - Math.abs(price.now - m.level) / 60);
    if (o.state === 'waiting' && o.near > .6) o.state = 'close';
    return o;
  }
  /* lowest (dr 1) or highest (dr -1) price from a to T */
  function extreme(D, a, T, dr) {
    let x = dr > 0 ? 1e9 : -1e9; const i0 = Math.max(0, Math.floor(a - D.t0)), i1 = Math.min(D.path.n, Math.floor(T - D.t0));
    for (let i = i0; i <= i1; i++) { const p = D.path.p[i]; if (dr > 0 ? p < x : p > x) x = p; }
    return x;
  }
  /* the second a price was first touched after a */
  function firstTouch(D, a, px, dr) { for (let i = Math.max(0, a - D.t0); i <= D.path.n; i++) if (dr * (D.path.p[i] - px) >= 0) return D.t0 + i; return null; }

  root.GRAIN = { TF, STEPS, FILL, HEX, F, isRep, buildDay, barsAt, choosePack, fits, width, pitch, slot, mockAt, extreme, firstTouch, fract };
  if (typeof module !== 'undefined') module.exports = root.GRAIN;
})(typeof window !== 'undefined' ? window : globalThis);
