/* The front line, part 3: the ink. Everything exact is drawn here on a plain 2D canvas: candles, walls, the push of every bar, volume, the plan, the ropes.
   s = one picture's state (made by app.js). Nothing here knows about touch or time. */
(function (root) {
  'use strict';
  const M = root.FrontModel, { clamp, mix, f0, px, hm } = M;
  const ICE = '#9fdcff', VIO = '#b79bff', WHITE = '#f4f8ff', SOFT = '#a9b6cc', DIM = '#8391aa';
  const FONT = '-apple-system, "SF Pro Text", "Inter", system-ui, sans-serif', font = (w, z) => `${w} ${z}px ${FONT}`;
  const rgba = (c, a) => { const n = parseInt(c.slice(1), 16); return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${a})`; };
  const nice = (r) => { const p = Math.pow(10, Math.floor(Math.log10(r))), m = r / p; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p; };
  const rr = (g, x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };

  function ink(g, s) {
    const { L, day, T, tf, G, V } = s, X = V.x, Y = V.y, bw = tf * 60 * V.kx, xNow = X(s.st.lastT), inPlot = (y) => y > L.top + 4 && y < L.bot - 4;
    g.clearRect(0, 0, L.W, L.H); g.lineJoin = 'round'; g.textBaseline = 'middle'; g.lineCap = 'butt';
    const vis = G.filter((b) => X(b.t) > -bw && X(b.t) < L.xR), used = [], close = bw >= 76;
    s.used = used; s.hits = [];
    // where candles stand, so that no word ever covers one
    const hitBar = (x, y, w, h) => vis.some((b) => { const a = X(b.t); return a + bw > x && a < x + w && Y(b.h) - 9 < y + h && Y(b.l) + 9 > y; }), hitBox = (x, y, w, h) => used.some((u) => u[0] < x + w && u[0] + u[2] > x && u[1] < y + h && u[1] + u[3] > y);
    const wallY = s.walls.map((q) => [Y(q.px), X(q.from)]), hitLine = (x, y, w, h) => wallY.some((q) => q[0] > y + 1 && q[0] < y + h - 1 && q[1] < x + w) || [0, .5, 1].some((f) => { const i = day_i(s, V.t(x + w * f)); if (i < 0) return false; const q = Y(day.fair[i]); return q > y - 1 && q < y + h + 1; });
    const free = (x, y, w, h) => x >= 6 && x + w <= L.xR - 4 && y >= L.top + 2 && y + h <= L.bot - 2 && !hitBar(x, y, w, h) && !hitBox(x, y, w, h) && !hitLine(x, y, w, h);

    g.save(); g.beginPath(); g.rect(0, L.top, L.xR, L.bot - L.top); g.clip();
    // hours: hairlines; sessions: a slightly stronger one
    const stepT = [900, 1800, 3600, 7200, 14400].find((q) => q * V.kx >= 62) || 14400; s.stepT = stepT;
    for (let t = Math.ceil(V.t0 / stepT) * stepT; X(t) < xNow; t += stepT) { g.fillStyle = 'rgba(190,215,255,.055)'; g.fillRect(Math.round(X(t)), L.top, 1, L.bot - L.top); }
    for (const [, h] of M.SESSIONS.slice(1)) { const x = X(day.d0 + h * 3600); if (x > 0 && x < xNow) { g.fillStyle = 'rgba(200,222,255,.16)'; for (let y = L.top; y < L.bot; y += 7) g.fillRect(Math.round(x), y, 1, 3); } }
    zones(g, s, xNow);
    walls(g, s, xNow, vis, bw);
    // the day's fair price
    g.beginPath(); let pen = false, fy = null; const i0 = Math.max(0, day.minAt(V.t0)), i1 = day.minAt(T), hop = Math.max(1, Math.floor(1.5 / (60 * V.kx)));
    for (let i = i0; i <= i1; i += hop) { const x = X(day.mins[i].t + 60), y = fy = Y(day.fair[i]); pen ? g.lineTo(x, y) : g.moveTo(x, y); pen = true; }
    g.strokeStyle = 'rgba(244,248,255,.62)'; g.lineWidth = 1.2; g.setLineDash([1.5, 3.5]); g.lineCap = 'round'; g.stroke(); g.setLineDash([]); g.lineCap = 'butt'; s.fairY = fy;
    // the push: triangles under a bar the buyers won, half rounds over a bar the sellers won. Height = how many more contracts
    const big = Math.max(...vis.map((b) => Math.abs(b.d || 0)), 1);
    if (bw >= 4.5) for (const b of vis) { if (b.d == null || !b.d) continue; const k = s.grow(b), a = Math.sqrt(Math.abs(b.d) / big) * k, w = Math.min(bw * .46, 11), h = (3 + 11 * a), c = X(b.t) + bw / 2; g.globalAlpha = .5 + .5 * a;
      if (b.d > 0) { const y = Y(b.l) + 3; g.fillStyle = ICE; g.beginPath(); g.moveTo(c, y); g.lineTo(c + w, y + h); g.lineTo(c - w, y + h); g.fill(); }
      else { const y = Y(b.h) - 3; g.fillStyle = VIO; g.beginPath(); g.ellipse(c, y - h, w, h, 0, 0, Math.PI); g.fill(); } } g.globalAlpha = 1;
    // candles: buyers' bars solid, sellers' bars hollow
    const w = close ? 7 : clamp(Math.round(bw * .56), 1, 15), wick = bw > 9 ? 1.4 : 1;
    for (const b of vis) { const c = Math.round((X(b.t) + bw / 2) * 2) / 2, up = b.c >= b.o, y1 = Y(Math.max(b.o, b.c)), y2 = Math.max(y1 + 1, Y(Math.min(b.o, b.c))), col = up ? '#c4ebff' : '#b493ff';
      g.fillStyle = col; g.fillRect(c - wick / 2, Y(b.h), wick, y1 - Y(b.h)); g.fillRect(c - wick / 2, y2, wick, Y(b.l) - y2);
      if (up || w < 4) g.fillRect(c - w / 2, y1, w, y2 - y1); else { g.fillStyle = '#0b0716'; g.fillRect(c - w / 2, y1, w, y2 - y1); g.strokeStyle = col; g.lineWidth = 1.3; g.strokeRect(c - w / 2 + .65, y1 + .65, w - 1.3, Math.max(.1, y2 - y1 - 1.3)); } }
    if (close) cells(g, s, vis, bw, X, Y);
    // the front: the price now
    const yN = Y(s.st.last); if (xNow < L.xR) { g.strokeStyle = 'rgba(244,248,255,.75)'; g.lineWidth = 1; g.setLineDash([2, 4]); g.beginPath(); g.moveTo(xNow + 5, yN); g.lineTo(L.xR, yN); g.stroke(); g.setLineDash([]);
      const q = g.createRadialGradient(xNow, yN, 0, xNow, yN, 15); q.addColorStop(0, 'rgba(255,255,255,.75)'); q.addColorStop(.25, 'rgba(210,235,255,.28)'); q.addColorStop(1, 'rgba(210,235,255,0)'); g.fillStyle = q; g.fillRect(xNow - 15, yN - 15, 30, 30); g.fillStyle = '#fff'; g.beginPath(); g.arc(xNow, yN, 2.8, 0, 7); g.fill(); }
    shelf(g, s, xNow);
    const zq = span(s, xNow); if (zq && zq.p.ready && zq.p.alive) used.push([zq.x0 - 2, Math.min(Y(zq.p.stop), Y(zq.p.target)), L.xR - zq.x0, Math.abs(Y(zq.p.stop) - Y(zq.p.target))]); const tags = roads(g, s, xNow, free);
    labels(g, s, vis, bw, xNow, free);
    if (!close) summits(g, s, xNow, free);
    if (s.read) reader(g, s, bw);
    g.restore();
    axis(g, s, tags); strip(g, s, vis, bw, xNow, big); clock(g, s, xNow);
  }

  // ---- levels are walls: two courses of brick; where price broke through, a gap, and only rubble after it
  function walls(g, s, xNow, vis, bw) {
    const { L, V, T } = s, X = V.x, Y = V.y, open = s.walls.filter((w) => w.taken == null && w.side), f = s.focus;
    const up = open.filter((w) => w.px >= s.st.last).slice(-1)[0], dn = open.filter((w) => w.px < s.st.last)[0];
    for (const w of s.walls) { const y = Math.round(Y(w.px)); if (y < L.top - 8 || y > L.bot + 8) continue;
      const main = w === up || w === dn || (f && Math.abs(f.px - w.px) < .01 && f.alive), x0 = Math.max(-4, X(w.from)), xb = w.taken != null ? X(w.taken) : L.xR, a = (w.taken != null ? .5 : main ? .95 : .55), dir = w.side === 'above' ? -1 : 1;
      if (!w.side) { g.strokeStyle = `rgba(169,182,204,.5)`; g.lineWidth = 1; g.setLineDash([7, 5]); g.beginPath(); g.moveTo(x0, y + .5); g.lineTo(L.xR, y + .5); g.stroke(); g.setLineDash([]); continue; }
      const xe = Math.min(xb - (w.taken != null ? 5 : 0), L.xR), H = main ? 5 : 3.5;
      if (xe > 0) { g.fillStyle = `rgba(228,240,255,${a})`; g.fillRect(x0, y, xe - x0, main ? 1.5 : 1); g.fillStyle = `rgba(228,240,255,${a * .5})`; g.fillRect(x0, y + dir * H, xe - x0, 1);
        if (H * dir < 0) { g.fillStyle = `rgba(228,240,255,${a * .5})`; } const st = 13, o = ((x0 % st) + st) % st; for (let k = 0, x = x0 - o + (V.brick % st); x < xe; x += st, k++) if (x > x0) g.fillRect(x, dir < 0 ? y - H : y, 1, H); }
      if (w.taken != null) { // rubble
        let x = xb + 5, k = 0; g.fillStyle = 'rgba(190,206,232,.42)'; while (x < L.xR) { const len = Math.max(1.5, 7 - k * .35), j = Math.sin(w.px + k * 5.1); g.fillRect(x, y + (k < 9 ? j * (3.4 - k * .36) : 0), len, 1); x += len + 4 + Math.min(k, 8) * .5; k++; }
        if (xb > 0 && xb < L.xR) { g.strokeStyle = 'rgba(255,255,255,.95)'; g.lineWidth = 1.4; const q = dir * 5; g.beginPath(); g.moveTo(xb - 4, y - q * .9); g.lineTo(xb, y + q * -0.0 + (dir < 0 ? -6 : 6) * 1); g.lineTo(xb + 4, y - q * .9); g.stroke(); } }
      for (const t of w.held) { const x = X(t); if (x < 0 || x > L.xR) continue; g.strokeStyle = 'rgba(255,255,255,.85)'; g.lineWidth = 1.3; g.beginPath(); g.arc(x, y - dir * -1 * 0 + (dir < 0 ? 4 : -4), 4.5, dir < 0 ? Math.PI * 1.15 : Math.PI * .15, dir < 0 ? Math.PI * 1.85 : Math.PI * .85); g.stroke(); }
      w.main = main; }
  }

  // ---- words on the map: only where nothing else stands
  function put(g, s, free, txt, x, y, o = {}) { g.font = font(o.w || 500, o.z || 13); const w = g.measureText(txt).width; if (!o.force && !free(x - 3, y - 8, w + 6, 16)) return null; s.used.push([x - 3, y - 8, w + 6, 16]);
    g.save(); g.shadowColor = '#03060c'; g.shadowBlur = 5; g.fillStyle = o.c || SOFT; g.textAlign = 'left'; g.fillText(txt, x, y); g.fillText(txt, x, y); g.restore(); return w; }
  function tryPut(g, s, free, txt, xs, ys, o) { for (const y of ys) for (const x of xs) { const w = put(g, s, free, txt, x, y, o); if (w) return [x, y, w]; } return null; }
  function labels(g, s, vis, bw, xNow, free) {
    const { L, V } = s, Y = V.y, f = s.focus, W = s.walls.filter((w) => Y(w.px) > L.top && Y(w.px) < L.bot).sort((a, b) => (b.main ? 1 : 0) - (a.main ? 1 : 0) || (a.taken ? 1 : 0) - (b.taken ? 1 : 0) || Math.abs(a.px - s.st.last) - Math.abs(b.px - s.st.last));
    const xe = Math.min(xNow, L.xR);
    for (const w of W) { const y = Y(w.px), txt = `${w.name}  ${px(w.px)}`; g.font = font(w.main ? 600 : 500, 13); const tw = g.measureText(txt).width, mid = [10, xe * .3, xe * .5, xe - tw - 12, L.xR - tw - 8].filter((x, i, a) => a.indexOf(x) === i);
      const at = tryPut(g, s, free, txt, mid, w.side === 'above' ? [y - 15, y + 13] : [y + 15, y - 13], { w: w.main ? 600 : 500, c: w.main ? WHITE : w.taken ? '#9aa8bf' : SOFT }); if (at) s.hits.push({ x: at[0] - 6, y: at[1] - 22, w: at[2] + 12, h: 44, wall: w });
      if (at && w.taken && L.W > 700) put(g, s, free, `broke ${hm(w.taken)}`, at[0] + at[2] + 10, at[1], { c: DIM }); }
    if (s.fairY != null) { const t = 'Fair price ' + f0(s.fair); g.font = font(500, 13); const tw = g.measureText(t).width, ax = [xe - tw - 8, xe * .55, xe * .3, 10]; for (const x of ax) { const i = day_i(s, V.t(x + tw / 2)), y = i < 0 ? s.fairY : Y(s.day.fair[i]); if (put(g, s, free, t, x, y - 13) || put(g, s, free, t, x, y + 13)) break; } }
    // whose ground this is
    const xf = s.day.flow0 == null ? 1e9 : X0(s, s.day.flow0); if (xf > 150) { const t = 'Night: who bought is not recorded', u = 'Who bought is not recorded'; const xm = Math.min(xf, xe); for (const z of [t, u]) { g.font = font(500, 13); const tw = g.measureText(z).width; if (tw + 16 < xm && tryPut(g, s, free, z, [xm / 2 - tw / 2, 10], [L.bot - 14, L.top + 14, L.bot - 40, L.top + 40], { c: DIM })) break; } }
    if (s.flow && !s.read && xe - xf > 90) { g.font = font(600, 13); try { g.letterSpacing = '3px'; } catch (e) { } const A = 'SELLERS', B = 'BUYERS'; let done = 0;
      for (const [t, c, ys] of [[A, '#c8b4ff', [.05, .12, .2, .3]], [B, '#a9ddff', [.95, .88, .8, .7]]]) { const tw = g.measureText(t).width; out: for (const q of ys) for (const x of [.5, .95, .25, .04].map((q) => mix(xf, xe - tw, q))) { const y = mix(L.top + 12, L.bot - 12, q), p = V.p(y), v = vis.find((b) => V.x(b.t) + bw > x + tw / 2); if (v && (t === A ? p < v.h : p > v.l)) continue; g.letterSpacing = '3px'; if (free(x - 6, y - 10, tw + 12, 20)) { s.used.push([x, y - 9, tw, 18]); s.hits.push({ x: x - 8, y: y - 22, w: tw + 16, h: 44, how: true }); g.fillStyle = c; g.globalAlpha = .8; g.fillText(t, x, y); g.globalAlpha = 1; break out; } } }
      try { g.letterSpacing = '0px'; } catch (e) { } }
  }
  const X0 = (s, t) => Math.max(0, s.V.x(t));
  const day_i = (s, t) => t > s.T ? s.day.minAt(s.T) : s.day.minAt(t);

  // ---- summits: the prices that hold the most contracts, with the exact number in a row of 8 points
  function summits(g, s, xNow, free) {
    const own = (x, r) => { const t = s.V.t(x), b = s.G.find((q) => t >= q.t && t < q.t + s.tf * 60); return !b || (r.up ? r.p > b.h : r.p < b.l); };
    if (!s.flow) return; const xf = Math.max(0, s.V.x(s.day.flow0)); const { V, L, prof, day } = s, n = 4, R = []; for (let i = 0; i + n <= day.rows; i += n) { const p = day.k0 + i * 2, up = p > s.st.last; let v = 0; for (let j = 0; j < n; j++) v += up ? prof.S[i + j] : prof.B[i + j]; R.push({ p: p + n, v, up, i }); }
    const top = R.filter((r, i) => r.v > 0 && r.v >= (R[i - 1] || { v: 0 }).v && r.v > (R[i + 1] || { v: 0 }).v && V.y(r.p) > L.top + 12 && V.y(r.p) < L.bot - 12).sort((a, b) => b.v - a.v).slice(0, L.W > 700 ? 8 : 4), xe = Math.min(xNow, L.xR);
    for (const r of top) { const y = V.y(r.p), t = f0(r.v); g.font = font(600, 13); const tw = g.measureText(t).width; for (const x of [.86, .7, .5, .3, .1].map((q) => mix(xf + 14, xe - tw - 8, q))) if (x - 14 > xf && own(x - 12, r) && own(x + tw, r) && free(x - 15, y - 8, tw + 20, 16)) { g.fillStyle = r.up ? '#cdbbff' : '#b9e5ff'; g.beginPath(); if (r.up) g.arc(x - 8, y - 2, 3.6, 0, Math.PI); else { g.moveTo(x - 8, y - 4); g.lineTo(x - 4, y + 3); g.lineTo(x - 12, y + 3); } g.fill(); put(g, s, free, t, x, y, { w: 600, c: r.up ? '#cdbbff' : '#b9e5ff', force: true }); break; } }
  }

  // ---- the shelf at the right edge: everything traded at each price today, bought part solid, sold part outlined
  function shelf(g, s, xNow) {
    const { L, V, prof, day } = s; if (!prof.tot) return; const w = L.shelf, per = Math.max(1, Math.ceil(3.2 / (2 * V.ky))), R = L.xR, hh = per * 2 * V.ky, a = xNow > R ? .32 : s.focus && s.focus.alive ? .5 : .9; let max = 1; const rows = [];
    for (let i = 0; i < day.rows; i += per) { let b = 0, q = 0; for (let j = i; j < Math.min(day.rows, i + per); j++) { b += prof.B[j]; q += prof.S[j]; } max = Math.max(max, b + q); rows.push([day.k0 + i * 2, b, q]); }
    g.globalAlpha = a; for (const [p, b, q] of rows) { const y = V.y(p) - hh; if (y > L.bot || y < L.top - hh || !(b + q)) continue; const W = (b + q) / max * w, wb = W * b / (b + q), va = p >= prof.va[0] && p < prof.va[1], h = Math.max(1, hh - (hh > 3 ? 1 : .6)); g.fillStyle = va ? 'rgba(134,205,245,.62)' : 'rgba(134,205,245,.28)'; g.fillRect(R - wb, y, wb, h); g.fillStyle = va ? 'rgba(160,128,250,.55)' : 'rgba(160,128,250,.25)'; g.fillRect(R - W, y, W - wb, h); }
    const y = V.y(prof.poc + 1); g.fillStyle = '#fff'; g.fillRect(R - w - 5, y - .75, w + 5, 1.5); g.beginPath(); g.moveTo(R - w - 5, y); g.lineTo(R - w - 11, y - 4); g.lineTo(R - w - 11, y + 4); g.fill(); s.pocY = y;
    for (const p of prof.va) { const q = V.y(p); g.fillStyle = 'rgba(230,240,255,.65)'; g.fillRect(R - w * .55, q, w * .55, 1); g.fillRect(R - w * .55, p === prof.va[0] ? q - 5 : q, 1, 5); } g.globalAlpha = 1;
  }

  // ---- the plan. Risk and goal as two grounds, then BOTH roads, as wide as this setup's own record
  const span = (s, xNow) => { const p = s.focus, { L } = s; if (!p || s.tf * 60 * s.V.kx >= 76 || p.entry == null || p.stop == null || p.target == null) return null; const done = !p.alive, x0 = p.on != null ? s.V.x(p.on) : xNow + 8, x1 = done ? Math.max(x0 + 26, s.V.x(p.end)) : L.xR - L.shelf - 10; return x1 - x0 < 12 ? null : { p, x0, x1, done }; };
  function zones(g, s, xNow) {
    const q = span(s, xNow); if (!q || (!q.p.ready && q.p.alive) || (q.done && q.p.on == null)) return; const { p, x0, x1, done } = q, Y = s.V.y, a = (done ? .7 : 1) * s.planIn, ye = Y(p.entry), yt = Y(p.target), ys = Y(p.stop), k = done ? 1 : s.planIn;
    const box = (y0, y1, c, up) => { const t = Math.min(y0, y1), h = Math.abs(y1 - y0) * k, yy = y1 < y0 ? y0 - h : y0; const gr = g.createLinearGradient(0, y0, 0, y1); gr.addColorStop(0, rgba(c, .10 * a)); gr.addColorStop(1, rgba(c, .30 * a)); g.fillStyle = gr; g.fillRect(x0, yy, x1 - x0, h);
      g.save(); g.beginPath(); g.rect(x0, yy, x1 - x0, h); g.clip(); g.strokeStyle = rgba(c, .2 * a); g.lineWidth = 1; g.beginPath(); if (up) for (let x = x0 + 5; x < x1; x += 9) { g.moveTo(x, yy); g.lineTo(x, yy + h); } else for (let x = x0 - h; x < x1; x += 8) { g.moveTo(x, yy + h); g.lineTo(x + h, yy); } g.stroke(); g.restore();
      g.fillStyle = rgba(c, .95 * a); g.fillRect(x0, y1 - .75, x1 - x0, 1.5); };
    box(ye, yt, ICE, true); box(ye, ys, VIO, false); g.fillStyle = `rgba(255,255,255,${a})`; g.fillRect(x0, ye - .75, x1 - x0, 1.5);
  }
  function ribbon(g, P, w0, w1, col, a, k) { // a map arrow: tapered body along a curve, then a head
    const N = 26, B = (t) => { const u = 1 - t; return [u * u * u * P[0] + 3 * u * u * t * P[2] + 3 * u * t * t * P[4] + t * t * t * P[6], u * u * u * P[1] + 3 * u * u * t * P[3] + 3 * u * t * t * P[5] + t * t * t * P[7]]; }, L = [], R = [], end = .86 * k; let last;
    for (let i = 0; i <= N; i++) { const t = i / N * end, [x, y] = B(t), [x2, y2] = B(t + .01), d = Math.hypot(x2 - x, y2 - y) || 1, nx = -(y2 - y) / d, ny = (x2 - x) / d, w = mix(w0, w1, i / N) / 2; L.push([x + nx * w, y + ny * w]); R.push([x - nx * w, y - ny * w]); last = [x, y, nx, ny]; }
    const [tx, ty] = B(k), hw = w1 / 2 + 4.5; g.beginPath(); L.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.lineTo(last[0] + last[2] * hw, last[1] + last[3] * hw); g.lineTo(tx, ty); g.lineTo(last[0] - last[2] * hw, last[1] - last[3] * hw); R.reverse().forEach((q) => g.lineTo(...q)); g.closePath();
    const gr = g.createLinearGradient(P[0], P[1], tx, ty); gr.addColorStop(0, rgba(col, .12 * a)); gr.addColorStop(1, rgba(col, .85 * a)); g.fillStyle = gr; g.fill(); g.strokeStyle = rgba(col, .95 * a); g.lineWidth = 1; g.stroke(); }
  function roads(g, s, xNow, free) {
    const tags = [], q = span(s, xNow), { L, V } = s, Y = V.y; if (!q) return tags; const { p, x0, x1, done } = q, ye = Y(p.entry), yt = Y(p.target), ys = Y(p.stop), k = s.planIn;
    const say = (t, y, c, x, up) => { g.font = font(600, 13); const w = g.measureText(t).width, X1 = clamp(x == null ? Math.max(xNow + 7, x1 - w) : x, 8, L.xR - w - 4), yp = Y(s.st.last); let yy = up ? y - 11 : y + 12; if (done && Math.abs(yy - yp) < 11) yy = yp + (up ? -14 : 14); s.used.push([X1 - 3, yy - 8, w + 6, 16]); g.save(); g.shadowColor = '#02040a'; g.shadowBlur = 6; g.fillStyle = c; g.globalAlpha = k; g.fillText(t, X1, yy); g.fillText(t, X1, yy); g.restore(); };
    if (done) { if (p.on == null) return tags; const won = p.usd > 0, y = p.x != null ? Y(p.x) : won ? yt : ys; g.fillStyle = won ? '#dff3ff' : '#cbb8ff'; g.beginPath(); g.arc(V.x(p.end), y, 4.5, 0, 7); won ? g.fill() : (g.strokeStyle = '#cbb8ff', g.lineWidth = 2, g.stroke()); say((won ? 'Won +$' : 'Lost −$') + f0(Math.abs(p.usd)), won ? yt : ys, won ? '#dff3ff' : '#d6c7ff', Math.max(V.x(p.end), xNow) + 9, (won ? 1 : -1) * p.dr > 0); return tags; }
    if (!p.ready) return tags; const o = p.odds, ex = p.on != null ? xNow + 4 : x0 + 8, ey = p.on != null ? Y(s.st.last) : ye, tx = x1 - 12;
    if (o && o.ok) { const f = o.won / o.n, m = (ex + tx) / 2; ribbon(g, [ex, ey, m, ey, tx - 4, mix(ey, ys, .3), tx, ys], 3, 3 + 17 * (1 - f), VIO, .85, k); ribbon(g, [ex, ey, m, ey, tx - 4, mix(ey, yt, .3), tx, yt], 3, 3 + 17 * f, ICE, .95, k); }
    g.fillStyle = '#04070d'; g.strokeStyle = '#fff'; g.lineWidth = 1.8; g.beginPath(); g.arc(p.on != null ? Math.max(4, x0) : ex, ye, 4.6, 0, 7); g.fill(); g.stroke();
    say(`+$${f0(p.win)}${o && o.ok ? `, ${o.won} won` : ''}`, yt, '#d3efff', null, p.dr > 0); say(`${Math.round(p.risk) ? '−' : ''}$${f0(p.risk)}${o && o.ok ? `, ${o.n - o.won} lost` : ''}`, ys, '#d6c7ff', null, p.dr < 0);
    tags.push([p.target, ICE, '#04121d'], [p.stop, VIO, '#0d0620'], [p.entry, null, WHITE]); return tags;
  }

  // ---- close up: every price row with sold on the left, bought on the right
  function cells(g, s, vis, bw, X, Y) {
    const { V, L } = s, row = [2, 4, 8, 16, 32, 64].find((r) => r * V.ky >= 15) || 64, h = row * V.ky; s.row = row; g.font = font(500, 13);
    for (const b of vis) { const c = X(b.t) + bw / 2, m = {}; let top = 0; for (const p of b.part) if (p.f) for (let i = 0; i < p.f.length; i += 2) { const k = Math.floor((p.k0 + i) / row) * row, e = m[k] || (m[k] = [0, 0]); e[0] += p.f[i]; e[1] += p.f[i + 1]; }
      for (const k in m) top = Math.max(top, m[k][0] + m[k][1]); if (!top) continue;
      for (const k in m) { const [B, S] = m[k], y = Y(+k + row / 2); if (y < L.top + 8 || y > L.bot - 8) continue; const f = (B + S) / top, half = bw / 2 - 10, x3 = B >= 3 * S && B >= 30 ? 1 : S >= 3 * B && S >= 30 ? -1 : 0;
        g.fillStyle = `rgba(150,215,255,${.06 + .2 * B / top})`; g.fillRect(c + 6, y - h / 2 + .5, half * Math.min(1, B / top * 1.6), h - 1); g.fillStyle = `rgba(170,135,255,${.07 + .24 * S / top})`; const ws = half * Math.min(1, S / top * 1.6); g.fillRect(c - 6 - ws, y - h / 2 + .5, ws, h - 1);
        if (f === 1) { g.strokeStyle = 'rgba(255,255,255,.8)'; g.lineWidth = 1; g.strokeRect(c - bw / 2 + 3.5, y - h / 2 + .5, bw - 7, h - 1); }
        g.textAlign = 'left'; g.font = font(x3 > 0 ? 700 : 500, 13); g.fillStyle = x3 > 0 ? '#fff' : B > S ? '#c9ebff' : '#93b4cb'; g.fillText(f0(B), c + 9, y); g.textAlign = 'right'; g.font = font(x3 < 0 ? 700 : 500, 13); g.fillStyle = x3 < 0 ? '#fff' : S > B ? '#d9cbff' : '#a69acb'; g.fillText(f0(S), c - 9, y); g.textAlign = 'left'; } }
  }

  function axis(g, s, tags) {
    const { L, V } = s, Y = V.y, x = L.xR + 7, step = nice(58 / V.ky), taken = []; g.textAlign = 'left'; g.font = font(500, 13);
    const tag = (p, bg, fg, strong) => { let y = Y(p); if (y < L.top - 2 || y > L.bot + 2) return; const y0 = y, hit = (q) => taken.some((t) => Math.abs(t - q) < 19); for (let d = 1; hit(y) && d < 60; d++) y = !hit(y0 + d) ? y0 + d : !hit(y0 - d) ? y0 - d : y; if (hit(y) || (!bg && Math.abs(y - y0) > 24)) return; taken.push(y); const w = L.W - L.xR - 2; if (bg) { g.fillStyle = bg; rr(g, L.xR + 1, y - 9.5, w, 19, 5); g.fill(); } else { g.fillStyle = '#0a1019'; rr(g, L.xR + 1.5, y - 9, w - 1, 18, 5); g.fill(); g.strokeStyle = 'rgba(244,248,255,.7)'; g.lineWidth = 1; g.stroke(); } g.fillStyle = fg; g.font = font(600, 13); g.fillText(f0(p), x, y + .5); };
    tag(s.st.last, WHITE, '#050912'); for (const t of tags) tag(...t); g.font = font(500, 13);
    for (let p = Math.ceil(V.p(L.bot - 8) / step) * step; Y(p) > L.top + 8; p += step) { const y = Y(p); g.fillStyle = 'rgba(190,215,255,.3)'; g.fillRect(L.xR, Math.round(y), 4, 1); if (taken.some((t) => Math.abs(t - y) < 18)) continue; g.fillStyle = DIM; g.fillText(f0(p), x, y); }
    if (s.pocY && s.prof.poc && s.pocY > L.top && s.pocY < L.bot) s.hits.push({ x: L.xR - L.shelf - 14, y: s.pocY - 22, w: 44, h: 44, poc: true });
  }

  // ---- strength: bought up, sold down, for every bar; the white mark is what is left when one is taken from the other
  function strip(g, s, vis, bw, xNow) {
    const { L, V } = s, X = V.x, m = (L.s0 + L.s1) / 2, H = (L.s1 - L.s0) / 2 - 3; let mb = 1, mv = 1; for (const b of vis) { if (b.b != null) mb = Math.max(mb, b.b, b.s); else mv = Math.max(mv, b.v); } s.mb = s.mb2 = mb;
    g.save(); g.beginPath(); g.rect(0, L.s0 - 2, L.xR, L.s1 - L.s0 + 4); g.clip(); const w = clamp(bw * .62, 1, 22);
    for (const b of vis) { const x = X(b.t) + (bw - w) / 2; if (b.b == null) { const h = b.v / mv * H * .8; g.fillStyle = b.forming ? 'rgba(220,235,255,.35)' : 'rgba(150,166,192,.4)'; g.fillRect(x, m - h / 2, w, h); continue; } const k = s.grow(b), hb = b.b / mb * H * k, hs = b.s / mb * H * k; g.fillStyle = b.d > 0 ? 'rgba(150,217,255,.95)' : 'rgba(120,180,220,.45)'; g.fillRect(x, m - .5 - hb, w, hb);
      if (w > 4) { g.fillStyle = b.d < 0 ? 'rgba(150,115,240,.5)' : 'rgba(120,95,190,.22)'; g.fillRect(x, m + .5, w, hs); g.strokeStyle = b.d < 0 ? 'rgba(196,173,255,1)' : 'rgba(160,135,225,.55)'; g.lineWidth = 1; g.strokeRect(x + .5, m + 1, w - 1, Math.max(.5, hs - .5)); } else { g.fillStyle = b.d < 0 ? 'rgba(183,155,255,.95)' : 'rgba(140,115,205,.5)'; g.fillRect(x, m + .5, w, hs); }
      const y = m - b.d / mb * H * 2.2 * k; g.fillStyle = '#fff'; if (w > 2.5) g.fillRect(x - 1, clamp(y, L.s0, L.s1) - 1, w + 2, 2); }
    g.fillStyle = 'rgba(200,220,255,.28)'; g.fillRect(0, m - .5, Math.min(xNow, L.xR), 1); g.restore();
    g.font = font(500, 13); g.textAlign = 'left'; g.fillStyle = '#b4e2ff'; g.fillText('Bought', L.xR + 5, m - H * .52); g.fillStyle = '#c9b6ff'; g.fillText('Sold', L.xR + 5, m + H * .55);
  }

  // ---- the clock: hours, the three sessions, the news of that day
  function clock(g, s, xNow) {
    const { L, V, day } = s, X = V.x, y = L.c0; g.font = font(500, 13); g.textAlign = 'center'; const far = s.stepT >= 3600;
    for (let t = Math.ceil(V.t0 / s.stepT) * s.stepT; X(t) < L.xR - 6; t += s.stepT) { const x = X(t); if (x < 24) continue; g.fillStyle = t > s.T ? '#7685a0' : SOFT; g.fillText(far ? hm(t).replace(':00', '') : hm(t, false), x, y + 9); }
    M.SESSIONS.forEach(([n, a, b], i) => { let x0 = Math.max(0, X(day.d0 + a * 3600) + 2), x1 = Math.min(L.xR, X(day.d0 + b * 3600) - 2); if (x1 - x0 < 3) return; const now = s.T > day.d0 + a * 3600 && s.T <= day.d0 + b * 3600; g.fillStyle = now ? 'rgba(200,228,255,.75)' : 'rgba(150,170,200,.35)'; g.fillRect(x0, y + 22, x1 - x0, now ? 2 : 1);
      g.font = font(500, 13); const w = g.measureText(n).width; if (x1 - x0 > w + 8) { g.textAlign = 'left'; g.fillStyle = now ? '#dcebff' : DIM; g.fillText(n, Math.max(8, x0), y + 34); } });
    const N = {}; day.news.forEach(([t, n, i]) => (N[t] = N[t] || []).push([n, i])); for (const t in N) { const x = X(+t); if (x < 6 || x > L.xR - 6) continue; g.fillStyle = '#fff'; g.save(); g.translate(x, y + 22.5); g.rotate(Math.PI / 4); g.fillRect(-4, -4, 8, 8); g.restore(); s.hits.push({ x: x - 22, y: y, w: 44, h: 44, news: [+t, N[t]] }); if (X(+t) > 0) { g.fillStyle = 'rgba(255,255,255,.22)'; for (let q = L.top; q < L.s1; q += 6) g.fillRect(Math.round(x), q, 1, 2); } }
  }

  function reader(g, s, bw) { const { L, V, read } = s, b = read.info.b, x = b ? V.x(b.t) + bw / 2 : read.x; if (b) { g.fillStyle = 'rgba(220,236,255,.09)'; g.fillRect(V.x(b.t), L.top, bw, L.bot - L.top); } g.fillStyle = 'rgba(255,255,255,.75)'; g.fillRect(Math.round(x), L.top, 1, L.bot - L.top); g.fillRect(0, Math.round(read.y), L.xR, 1); }

  // ---- tug of war: two braided ropes and a knot. The knot sits where the balance is; the edge = 1 in 5 more on one side
  function rope(g, W, H, rows, wob) {
    g.clearRect(0, 0, W, H); g.textBaseline = 'middle'; const h = H / rows.length, lx = 0, a = Math.min(84, W * .23), n = 58, x0 = a + n, x1 = W - n - 6, c = (x0 + x1) / 2, half = (x1 - x0) / 2 - 8;
    rows.forEach((r, i) => { const y = h * (i + .5), q = r.v, t = (i + 1) * .85 + 2.2; g.font = font(500, 13); g.textAlign = 'left'; g.fillStyle = SOFT; g.fillText(r.name, lx, y);
      if (!q) { if (i === 1 || rows[1].v) { g.fillStyle = DIM; g.textAlign = 'center'; g.fillText('bought and sold not recorded', c, y); } return; }
      const f = clamp((q.b - q.s) / (q.b + q.s) / .2, -1, 1), k = c + f * half * r.k; g.font = font(600, 13); g.textAlign = 'right'; g.fillStyle = q.d < 0 ? '#e2d8ff' : '#a99cd0'; g.fillText(f0(q.s), x0 - 8, y); g.textAlign = 'left'; g.fillStyle = q.d > 0 ? '#dff3ff' : '#96b4c9'; g.fillText(f0(q.b), x1 + 8, y);
      const braid = (a, b, col, on) => { for (let p = 0; p < 2; p++) { g.beginPath(); for (let x = a; x <= b; x += 1.5) { const yy = y + Math.sin(x * .55 + p * Math.PI) * t * .62; x === a ? g.moveTo(x, yy) : g.lineTo(x, yy); } g.strokeStyle = rgba(col, on ? (p ? .55 : 1) : (p ? .28 : .5)); g.lineWidth = t * .52; g.stroke(); } };
      braid(x0, k - 5, '#a585ff', q.d < 0); braid(k + 5, x1, '#8fd6ff', q.d > 0); g.fillStyle = 'rgba(255,255,255,.4)'; g.fillRect(c - .5, y - h * .42, 1, h * .84);
      g.fillStyle = '#fff'; g.beginPath(); g.moveTo(k, y - 6.5); g.lineTo(k + 5, y); g.lineTo(k, y + 6.5); g.lineTo(k - 5, y); g.fill(); });
  }
  root.FrontInk = { ink, rope, nice, font };
})(window);
