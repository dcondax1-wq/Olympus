/* Dresses the set: turns a session at second T into rectangles (stage.js) and words (canvas 2D). No clock, no fingers.
   build(o) -> o = { S stage, g 2D context, M session, V view {w0,w1,p0,p1,yaw,pitch,roll,s}, T, lay, plan, pick, ink } */
(function (root) {
  'use strict';
  const F = root.FilmModel, { clock, fp, fp2, fn } = F;
  const ICE = [0.50, 0.82, 1.0], VIO = [0.63, 0.42, 1.0], WHITE = [0.94, 0.97, 1.0], STEEL = [0.26, 0.38, 0.56], cI = '#a5dcff', cV = '#c3a9ff', cW = '#f1f6fc', cS = '#a9b6c8', cD = '#8391a6';
  const FONT = '-apple-system,"SF Pro Text",Inter,"Segoe UI",sans-serif';
  const STEPS = [0.5, 1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000], TIMES = [300, 600, 900, 1800, 3600, 7200, 10800, 14400, 21600];
  const mem = { vmax: 0, dmax: 0, pmax: 0, key: '' };
  const lod = (pps) => { const w = pps * 300; return { w, tf: w >= 2.6 ? 300 : w * 3 >= 2.4 ? 900 : 3600 }; };
  function eye(lay, V, T, M) {                                    // everything that turns market numbers into places
    const [L, top, R, bot] = lay.box, pps = (R - L) / (V.w1 - V.w0), pad = (V.p1 - V.p0) * 0.07 + 1, lo = V.p0 - pad, hi = V.p1 + pad, k = (bot - top) / (hi - lo);
    const cam = FilmStage.camera({ s: V.s, yaw: V.yaw, pitch: V.pitch, roll: V.roll, D: lay.D, box: lay.box, inset: lay.inset * Math.max(0, Math.min(1, V.yaw / 22)), W: lay.W, H: lay.H });
    return { X: (t) => L + (t - V.w0) * pps, Y: (p) => bot - (p - lo) * k, t: (x) => V.w0 + (x - L) / pps, p: (y) => lo + (bot - y) / k, pps, k, lo, hi, cam };
  }
  function build(o) {
    const { S, g, M, V, T, lay } = o, E = eye(lay, V, T, M), { X, Y, cam } = E, [L, top, R, bot] = lay.box, s = V.s, FH = lay.floor, vb = FH * 0.60, dz = FH * 0.83, dh = FH * 0.15;
    const px = M.px(T), nx = Math.min(R - 2, X(Math.min(T, M.end))), ny = Y(px), lt = o.lamp == null ? T : Math.min(o.lamp, T), lx = o.lamp == null ? nx : Math.max(L, X(lt)), ly = o.lamp == null ? ny : Y(M.vw && M.px(lt)), { tf, w: w5 } = lod(E.pps), bw = E.pps * tf, all = M.bars(tf), key = M.day + tf;
    const i0 = Math.max(0, Math.floor((V.w0 - M.t0) / tf) - 1), i1 = Math.min(all.length, Math.ceil((Math.min(V.w1, T) - M.t0) / tf) + 1), dim = 1 - s;   // dim = how flat (exact) it is
    S.clear();
    // the room: each session has its own air, the present is the lamp
    const air = [[0.05, 0.09, 0.22], [0.10, 0.07, 0.24], [0.06, 0.13, 0.22]];
    M.sessions.forEach((q, k) => { const a = Math.max(L - 4, X(q[1])), b = Math.min(R, X(q[2])); if (b > a) { S.rect((a + b) / 2, (top + bot) / 2, (b - a) / 2, (bot - top) / 2, air[k], 0.30, { lit: 0.7 }); S.rect((a + b) / 2, FH / 2, (b - a) / 2, FH / 2, air[k], 0.22, { pl: 1, lit: 0.7 }); if (a > L) S.rect(a, (top + bot) / 2, 0.5, (bot - top) / 2, STEEL, 0.5, { lit: 0.3 }); } });
    S.rect(lx, ly, 250, 230, [0.10, 0.19, 0.34], 0.42 + 0.2 * s, { st: 3, lit: 0, add: 1 }); S.rect(lx, 10, 230, 120, [0.10, 0.19, 0.34], 0.5, { pl: 1, st: 3, lit: 0, add: 1 });
    // measures
    const step = STEPS.find((q) => q * E.k >= 34) || 1000, tick = TIMES.find((q) => q * E.pps >= (lay.W >= 900 ? 104 : 66)) || 21600, P0 = Math.ceil(E.lo / step) * step;
    for (let p = P0; p < E.hi; p += step) S.rect((L + R) / 2, Y(p), (R - L) / 2, 0.5, STEEL, 0.26, { lit: 0.5 });
    for (let t = Math.ceil(V.w0 / tick) * tick; t < V.w1; t += tick) { S.rect(X(t), (top + bot) / 2, 0.5, (bot - top) / 2, STEEL, 0.17, { lit: 0.5 }); S.rect(X(t), FH / 2, 0.5, FH / 2, STEEL, 0.3, { pl: 1, lit: 0.5 }); }
    S.rect((L + R) / 2, bot - 0.5, (R - L) / 2, 0.5, STEEL, 0.6, { lit: 0.6 }); S.rect((L + R) / 2, vb, (R - L) / 2, 0.5, STEEL, 0.5, { pl: 1, lit: 0.6 }); S.rect((L + R) / 2, dz, (R - L) / 2, 0.5, STEEL, 0.45, { pl: 1, lit: 0.6 });
    // the side wall: volume by price
    const pr = M.profile(T), q = Math.max(1, Math.ceil(2.2 / (E.k * 2))), pw = lay.prof * (0.72 + 0.6 * s); let mx = 0; const rows = [];
    for (let j = Math.max(0, Math.floor((E.lo - pr.base) / 2)); j < pr.v.length && pr.base + j * 2 < E.hi; j += q) { const j0 = Math.floor(j / q) * q; let v = 0; for (let z = 0; z < q; z++) v += pr.v[j0 + z] || 0; rows.push([pr.base + j0 * 2, v]); if (v > mx) mx = v; }
    const vh = Math.max(0.5, q * 2 * E.k / 2 - 0.45); for (const r of rows) if (r[1]) { const y = Y(r[0] + q), l = r[1] / mx * pw, inn = r[0] + q >= pr.va[0] && r[0] + q <= pr.va[1]; S.rect(l / 2, y, l / 2, vh, inn ? [0.34, 0.60, 0.92] : [0.24, 0.32, 0.50], (inn ? 0.30 : 0.2) + 0.5 * s, { pl: 2, lit: 0.2, st: 5, v: 0.86 }); }
    const live = T > M.t0 + 1800; if (live) for (const p of pr.va) S.rect(pw / 2, Y(p), pw / 2, 0.5, ICE, 0.55, { pl: 2, lit: 0 });
    // levels: light until price has gone through, a trace after
    const lv = M.levels(T).filter((l) => l.px > E.lo && l.px < E.hi);
    for (const l of lv) { const a = Math.max(L, X(l.from)), b = Math.min(R, l.taken ? X(l.taken) : R), y = Y(l.px), hot = o.level === l.id ? 1 : 0; if (b > a) S.rect((a + b) / 2, y, (b - a) / 2, hot ? 0.9 : 0.6, l.line ? [0.55, 0.62, 0.74] : WHITE, (l.line ? 0.36 : 0.62) + hot * 0.38, { lit: 0.35 });
      if (l.taken) { const c = Math.max(L, X(l.taken)); if (R > c) S.rect((c + R) / 2, y, (R - c) / 2, 0.5, WHITE, 0.34, { st: 4, v: 7, lit: 0 }); const e = Math.exp(-(T - l.taken) / Math.min(700, (V.w1 - V.w0) * 0.07)); if (X(l.taken) > L) { S.rect(X(l.taken), y, 3, 3, WHITE, 0.8, { ang: Math.PI / 4, lit: 0 }); if (e > 0.02 && s > 0) { S.rect(X(l.taken), y, 90, 34, l.up ? ICE : VIO, 0.75 * e, { st: 3, lit: 0, add: 1 }); S.rect(X(l.taken), y, 150 * (1 - e) + 12, 0.8, WHITE, e, { lit: 0, add: 1 }); } } } }
    // the day's fair price
    { const d = Math.max(60, Math.ceil(3 / E.pps / 60) * 60); let a = null; for (let t = Math.max(M.t0, Math.floor(V.w0 / d) * d); t <= Math.min(T, V.w1); t += d) { const v = M.vw[M.idx(t)], b = [X(t), Y(v)]; if (a && b[1] > top - 40 && b[1] < bot + 40) S.line(a[0], a[1], b[0], b[1], 1.3, [0.80, 0.86, 0.96], 0.62, { lit: 0.5, z: 0.5 }); a = b; } }
    // candles, floor
    const vis = []; for (let i = i0; i < i1; i++) { const b = all[i]; if (b.t + tf <= T || T >= M.end) vis.push(b); } const fb = M.forming(tf, T); if (fb) vis.push(fb);
    let vm = 1, dm = 1, cm = 1; for (let i = i0; i < Math.min(all.length, Math.ceil((V.w1 - M.t0) / tf)); i++) { const b = all[i]; if (b.v > vm) vm = b.v; if (b.d != null && Math.abs(b.d) > dm) dm = Math.abs(b.d); }
    const ease = o.snap || mem.key !== key ? 1 : 0.16; mem.key = key; mem.vmax += (vm - mem.vmax) * ease; mem.dmax += (dm - mem.dmax) * ease;
    const foot = w5 >= 74, inner = w5 >= 44, cells = [], half = Math.max(0.55, bw * (bw > 12 ? 0.33 : 0.36));
    for (const b of vis) if (b.cells) for (const c of b.cells) if (c[1] + c[2] > cm) cm = c[1] + c[2];
    let rs = 2; while (rs * E.k < 15.5) rs *= 2;                    // footprint rows stay tall enough to read
    for (const b of vis) {
      const x = X(b.t) + bw / 2, up = b.c >= b.o, C = up ? ICE : VIO, yh = Y(b.h), yl = Y(b.l), yo = Y(b.o), yc = Y(b.c), hh = Math.max(0.6, Math.abs(yo - yc) / 2), rec = b.cells;
      if (foot && rec) { const agg = {}; let m = 1; for (const c of b.cells) { const z = Math.floor(c[0] / rs) * rs, a = agg[z] || (agg[z] = [z, 0, 0]); a[1] += c[1]; a[2] += c[2]; } for (const z in agg) m = Math.max(m, agg[z][1], agg[z][2]);
        const cw = Math.min(66, bw * 0.43), rh = Math.max(1, rs * E.k / 2 - 0.8), best = Object.keys(agg).reduce((a, z) => (!a || agg[z][1] + agg[z][2] > a[1] + a[2] ? agg[z] : a), null);
        for (const z in agg) { const a = agg[z], y = Y(a[0] + rs / 2); S.rect(x - cw / 2 - 0.6, y, cw / 2, rh, [0.36, 0.20, 0.72], 0.10 + 0.42 * a[2] / m, { lit: 0.35 }); S.rect(x + cw / 2 + 0.6, y, cw / 2, rh, [0.10, 0.40, 0.66], 0.10 + 0.42 * a[1] / m, { lit: 0.35 });
          if (a[2] >= a[1] * 1.6 && a[2] > m * 0.3) S.rect(x - cw - 0.6, y, 1.3, rh, VIO, 1, { lit: 0 }); if (a[1] >= a[2] * 1.6 && a[1] > m * 0.3) S.rect(x + cw + 0.6, y, 1.3, rh, ICE, 1, { lit: 0 }); if (a === best) { S.rect(x, y, cw + 1, rh + 0.6, WHITE, 0.85, { st: 1, lit: 0 }); }
          cells.push([x, y, a[2], a[1], cw]); }
        S.rect(x, (yh + yl) / 2, 0.8, (yl - yh) / 2, C, 0.9, { lit: 0.3 }); S.rect(x, (yo + yc) / 2, 2.2, hh, C, 1, { lit: 0.2, st: up ? 0 : 1 }); }
      else if (inner && !rec) { S.rect(x, (yo + yc) / 2, half * 1.12, hh, C, 0.16, { lit: 0.4 }); S.rect(x - half * 1.12, (yo + yc) / 2, 0.6, hh, C, 0.7, { lit: 0.4 }); S.rect(x + half * 1.12, (yo + yc) / 2, 0.6, hh, C, 0.7, { lit: 0.4 });
        const w1 = half * 2.24 / 5; for (let i = b.i0 == null ? (b.t - M.t0) / 60 : b.i0, j = 0; j < 5; j++) { const t = M.t0 + (i + j) * 60; if (t >= T || i + j >= M.n) break; const m = t + 60 <= T ? { o: M.O[i + j], h: M.H[i + j], l: M.L[i + j], c: M.C[i + j] } : M.forming(60, T); if (!m) break; const u = m.c >= m.o, D = u ? ICE : VIO, xx = x - half * 1.12 + w1 * (j + 0.5); S.rect(xx, (Y(m.h) + Y(m.l)) / 2, 0.6, (Y(m.l) - Y(m.h)) / 2, D, 0.95, { lit: 0.75 }); S.rect(xx, (Y(m.o) + Y(m.c)) / 2, w1 * 0.34, Math.max(0.6, Math.abs(Y(m.o) - Y(m.c)) / 2), D, 1, { lit: 0.75, st: u ? 0 : 1 }); } }
      else {
        if (rec && bw >= 8) { const n = Math.max(1, Math.ceil(1.8 / (E.k * 2))), h = Math.max(0.45, n * E.k - 0.35); for (let j = 0; j < rec.length; j += n) { let B = 0, Z = 0; for (let z = 0; z < n && rec[j + z]; z++) { B += rec[j + z][1]; Z += rec[j + z][2]; } const y = Y(rec[j][0] + n), f = bw * 0.49 / (cm * n); S.rect(x - Z * f / 2, y, Z * f / 2, h, VIO, 0.30, { lit: 0.8 }); S.rect(x + B * f / 2, y, B * f / 2, h, ICE, 0.30, { lit: 0.8 }); } }
        const hw = rec && bw >= 8 ? half * 0.62 : half;
        S.rect(x, (yh + yl) / 2, Math.min(0.7, bw * 0.2), (yl - yh) / 2, C, 0.95, { lit: 0.85 - 0.25 * dim }); S.rect(x, (yo + yc) / 2, hw, hh, C, 1, { lit: 0.85 - 0.25 * dim, st: up || hw < 1.6 ? 0 : 1 }); }
      const vh2 = b.v / mem.vmax * (vb - 4) / 2; S.rect(x, vb - vh2, half, vh2, up ? [0.30, 0.52, 0.78] : [0.40, 0.31, 0.74], 0.92, { pl: 1, lit: 0.8 - 0.3 * dim }); if (vh2 > 1) S.rect(x, vb - vh2 * 2 + 0.6, half, 0.6, WHITE, 0.55, { pl: 1, lit: 0.9 });
      if (b.d != null) { const h = b.d / mem.dmax * dh / 2; S.rect(x, dz - h, half, Math.max(0.5, Math.abs(h)), b.d >= 0 ? ICE : VIO, 1, { pl: 1, lit: 0.5, st: b.d >= 0 || half < 1.6 ? 0 : 1 }); }
    }
    // the plan: one entry, two endings
    const plan = o.plan, tags = [];
    if (plan) { const on = plan.tOn != null, live2 = plan.odds && plan.odds.ok !== false && plan.entry != null && plan.target != null, long = plan.side === 'long', at = on ? Math.max(L, X(plan.tOn)) : nx, ye = Y(plan.entry), xr = plan.tEnd && plan.tEnd <= T && on ? Math.min(R, X(plan.tEnd)) : R, over = plan.state === 'won' ? 1 : plan.state === 'lost' ? -1 : 0;
      if (plan.px > E.lo && plan.px < E.hi) S.rect((Math.max(L, X(plan.t0)) + nx) / 2, Y(plan.px), Math.max(1, (nx - Math.max(L, X(plan.t0))) / 2), 1, WHITE, 0.95, { lit: 0 });
      if (live2) { const w = plan.odds.won / plan.odds.n, a = o.open == null ? 1 : o.open, st = plan.state === 'waiting' ? 0.4 : plan.state === 'close' ? 0.75 : 1, beam = (p, C, share, won) => { const y1 = ye + (Y(p) - ye) * a, hy = Math.abs(y1 - ye) / 2, up = y1 < ye, x1 = over ? xr : at + (R - at) * a, dimmed = over && !won ? 0.25 : st; if (hy < 1 || x1 - at < 4) return;
          S.rect((at + x1) / 2, (ye + y1) / 2, (x1 - at) / 2, hy, C, (0.16 + 0.42 * share) * dimmed, { st: 2, v: up ? 1 : -1, lit: 0, add: 0.6 }); const n = 13; for (let i = 0; i < n; i++) { const u = i / n, v = (i + 0.62) / n; S.line(at + (x1 - at) * u, ye + (y1 - ye) * u, at + (x1 - at) * v, ye + (y1 - ye) * v, 1 + 2.2 * share, C, (0.45 + 0.55 * share) * dimmed, { lit: 0 }); }
          S.rect((at + x1) / 2 + (x1 - at) * 0.2, y1, (x1 - at) * 0.3, 0.8, C, dimmed, { lit: 0 }); S.rect(x1 - 3, y1, 3.4, 3.4, C, dimmed, { ang: Math.PI / 4, lit: 0, st: won ? 0 : 1 }); if (over && won) S.rect(x1, y1, 70, 40, C, 0.5 * Math.exp(-(T - plan.tEnd) / 240), { st: 3, lit: 0, add: 1 }); };
        beam(plan.target, ICE, w, over >= 0); beam(plan.stop, VIO, 1 - w, over <= 0); S.rect((at + xr) / 2, ye, (xr - at) / 2, 0.8, WHITE, 1, { lit: 0 }); S.rect(at, ye, 4, 4, WHITE, 1, { ang: Math.PI / 4, lit: 0 });
        const rd = (p) => (plan.about ? Math.round(p) : p); tags.push({ p: rd(plan.target), t: `+$${fn(plan.win)} goal`, c: cI, r: 1 }, { p: rd(plan.stop), t: `-$${fn(plan.risk)} exit`, c: cV, r: 1 }, { p: rd(plan.entry), t: long ? (on ? 'bought' : 'would buy') : on ? 'sold' : 'would sell', c: cW, r: 2 }); }
      else tags.push({ p: plan.px, t: 'watching', c: cW, r: 1 }); }
    // now
    if (T > V.w0 && T < V.w1 + 1) { S.rect(nx, (top + bot) / 2, 0.5, (bot - top) / 2, WHITE, 0.20, { lit: 0 }); S.rect(nx, vb / 2 + 14, 0.5, FH / 2 - 4, WHITE, 0.2, { pl: 1, lit: 0 }); S.rect((nx + R) / 2, ny, (R - nx) / 2, 0.5, WHITE, 0.6, { st: 4, v: 4, lit: 0 }); S.rect(lx, ly, 18, 18, WHITE, 0.32, { st: 3, lit: 0, add: 1 }); if (lx < nx - 1) S.rect(lx, ly, 1.8, 1.8, WHITE, 1, { lit: 0, ang: Math.PI / 4 }); S.rect(nx, ny, 2.1, 2.1, WHITE, 1, { lit: 0, ang: Math.PI / 4 }); }
    if (g) ink(o, E, { tick, step, cells, foot, tags, lv, pr, live, px, vis, vb, dz, rs });
    return Object.assign(E, { nx: lx, ny: ly, nowAt: cam.wall(lx, ly), tf });
  }
  function ink(o, E, d) {
    const { g, M, V, T, lay } = o, { cam, X, Y } = E, [L, top, R, bot] = lay.box, GX = R + 9, A = o.ink == null ? 1 : o.ink; if (A <= 0) return; g.globalAlpha = A; g.textBaseline = 'middle';
    const put = (x, y, plane, fn2) => { const f = cam[plane], a = f(x, y), b = f(x + 1, y), c = f(x, y + 1); g.save(); g.transform(b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1], a[0], a[1]); fn2(a); g.restore(); };
    // hours on the seam between wall and floor, sessions along the top of the wall
    g.font = `400 13px ${FONT}`; g.textAlign = 'center'; g.fillStyle = cS;
    let lastX = -99; for (let t = Math.ceil(V.w0 / d.tick) * d.tick; t < V.w1; t += d.tick) { const x = X(t), a = cam.wall(x, bot + 12); if (a[0] < L + 24 || a[0] > R - 22 || a[0] - lastX < 60) continue; lastX = a[0]; put(x, bot + 12, 'wall', () => { g.fillText(clock(t, d.tick >= 3600), 0, 0); }); }
    g.textAlign = 'left'; let sx = -99; for (const q of M.sessions) { const x0 = Math.max(L + 3, X(q[1])), x1 = Math.min(R, X(q[2])); if (q[1] > T || x1 - x0 < g.measureText(q[0]).width + 8 || x0 < sx) continue; put(x0 + 4, top - 11, 'wall', () => { g.fillStyle = T < q[2] ? cW : cD; g.fillText(q[0], 0, 0); }); sx = x0 + g.measureText(q[0]).width + 12; }
    for (const e of M.news) if (e.t > V.w0 && e.t < V.w1 && X(e.t) < R - 4) { const a = cam.wall(X(e.t), bot + 1); g.fillStyle = e.high ? cW : cS; g.beginPath(); g.moveTo(a[0], a[1] - 6); g.lineTo(a[0] + 5, a[1]); g.lineTo(a[0], a[1] + 6); g.lineTo(a[0] - 5, a[1]); g.fill(); }
    // bought and sold at each price
    if (d.foot && d.cells.length) { g.font = `500 13px ${FONT}`; put(R - 8, top - 11, 'wall', () => { g.textAlign = 'right'; g.fillStyle = cI; g.fillText('bought', 0, 0); g.fillStyle = cV; g.fillText('sold', -g.measureText('bought').width - 9, 0); }); for (const c of d.cells) { if (c[1] < top + 6 || c[1] > bot - 5 || c[0] - c[4] < L - 2 || c[0] + c[4] > R + 1) continue; put(c[0], c[1], 'wall', () => { g.fillStyle = '#e3d8ff'; g.textAlign = 'right'; g.fillText(c[2], -5, 0.5); g.fillStyle = '#dff3ff'; g.textAlign = 'left'; g.fillText(c[3], 5, 0.5); }); } }
    // the right edge: what each height means
    g.textAlign = 'left'; const used = [], yOf = (p) => cam.wall(R, Y(p))[1], y0 = cam.wall(R, top)[1] - 4, y1 = cam.wall(R, bot)[1] + 6;
    const free = (y, h) => used.every((u) => y + h / 2 <= u[0] || y - h / 2 >= u[1]) && y - h / 2 > y0 - 12 && y + h / 2 < y1 + 8, take = (y, h) => used.push([y - h / 2, y + h / 2]);
    const place = (p, h, shift) => { const y = yOf(p); if (y < y0 || y > y1) return null; for (let k = 0; k <= shift; k += 2) for (const q of [y - k, y + k]) if (free(q, h)) { take(q, h); return q; } return null; };
    const ly = Math.max(y0 + 8, Math.min(y1 - 8, yOf(d.px))); take(ly, 27); if (o.hair) take(o.hair.y, 24);
    g.fillStyle = '#e8f5ff'; g.beginPath(); g.moveTo(R + 1, ly); g.lineTo(R + 7, ly - 13); g.lineTo(lay.gx, ly - 13); g.lineTo(lay.gx, ly + 13); g.lineTo(R + 7, ly + 13); g.fill(); g.fillStyle = '#04070d'; g.font = `600 15px ${FONT}`; g.fillText(fp2(d.px), GX + 2, ly + 0.5);
    const label = (y, p, name, c1, c2) => { g.font = `500 13px ${FONT}`; g.fillStyle = c1; g.fillText(fp(p), GX, y - 7.5); g.font = `400 13px ${FONT}`; g.fillStyle = c2; g.fillText(name, GX, y + 7.5); const yy = yOf(p); g.strokeStyle = c1; g.globalAlpha = A * 0.7; g.lineWidth = 1; g.beginPath(); g.moveTo(R + 1, yy); g.lineTo(R + 6, y); g.stroke(); g.globalAlpha = A; };
    for (const t of d.tags.slice().sort((a, b) => a.r - b.r)) { const y = place(t.p, 31, 32); if (y != null) label(y, t.p, t.t, t.c, t.c); }
    const seen = d.tags.map((t) => t.p), lv = d.lv.filter((l) => !seen.includes(l.px)).map((l) => ({ p: l.px, n: l.short, c: l.taken ? cD : cW, w: (o.level === l.id ? -1e6 : 0) + Math.abs(l.px - d.px) + (l.line ? 40 : 0) })); if (d.live) lv.push({ p: M.vw[M.idx(T - 1)], n: 'Fair price', c: cS, w: 25, r: 1 }, { p: d.pr.top, n: 'Most traded', c: cS, w: 45, r: 2 });
    lv.sort((a, b) => a.w - b.w); let n = 0; const done = []; for (const l of lv) { if (n >= (d.tags.length ? lay.names - 2 : lay.names)) break; if (done.some((q) => Math.abs(q - l.p) < 0.26)) continue; if (l.p < E.lo || l.p > E.hi) continue; const p = l.r === 1 ? Math.round(l.p * 4) / 4 : l.r === 2 ? Math.floor(l.p / 2) * 2 : l.p, y = place(p, 31, 10); if (y != null) { label(y, p, l.n, l.c, cS); n++; done.push(l.p); } }
    g.font = `400 13px ${FONT}`; g.fillStyle = cD; for (let p = Math.ceil(E.lo / d.step) * d.step; p < E.hi; p += d.step) { const y = place(p, 19, 0); if (y != null) g.fillText(fp(p), GX, y); }
    // the floor's own words: the newest bar
    const nv = d.vis.length, b = nv > 1 && d.vis[nv - 1].form && d.vis[nv - 1].v < 1 ? d.vis[nv - 2] : d.vis[nv - 1], rb = b && b.d == null && d.vis.length > 1 && b.form ? d.vis[d.vis.length - 2] : b; if (b) { const a = cam.floor(R, d.vb * 0.55), c = cam.floor(R, d.dz), fy = Math.max(a[1], y1 + 22), gy = Math.max(c[1], fy + 30); g.fillStyle = cS; if (gy < lay.cap - 4) { g.fillText('Contracts', GX, fy - 8); g.fillStyle = cW; g.fillText(fn(b.v), GX, fy + 8);
      if (rb.d != null) { g.fillStyle = rb.d >= 0 ? cI : cV; g.fillText(`${rb.d >= 0 ? 'Buyers' : 'Sellers'} +${fn(rb.d)}`, GX, gy); } else { g.fillStyle = cD; g.fillText('No buyer data', GX, gy); } } }
    if (o.hair) { const h = o.hair; g.strokeStyle = '#f1f6fc'; g.globalAlpha = A * 0.8; g.lineWidth = 1; g.beginPath(); g.moveTo(h.x, cam.wall(h.wx, top)[1]); g.lineTo(h.x, lay.box[3] + 24 + lay.floor); g.moveTo(L, h.y); g.lineTo(R, h.y); g.stroke(); g.globalAlpha = A; g.fillStyle = '#04070d'; g.fillRect(R + 3, h.y - 11, lay.W, 22); g.strokeStyle = '#a5dcff'; g.strokeRect(R + 4.5, h.y - 10.5, lay.gx - R - 5, 21); g.fillStyle = cI; g.font = `600 14px ${FONT}`; g.fillText(fp2(h.p), GX + 1, h.y + 0.5); }
    g.globalAlpha = 1;
  }
  root.FilmSet = { build, eye, lod };
})(window);
