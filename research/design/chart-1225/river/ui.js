/* The river, the page: time, camera, plans on the water, words, fingers, the story. Drawing only: nothing here can place a trade. */
(function () {
  'use strict';
  var C = window.RiverCore, D = window.RIVER_DATA, PL = window.PLANNER.open(window.RIVER_PLANS, null), LASTDAY = Object.keys(D.sessions).sort().pop(), $ = function (i) { return document.getElementById(i); }, qs = new URLSearchParams(location.search);
  var RED = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = C.clamp, mix = C.mix, ss = C.ss;
  var FONT = '-apple-system,BlinkMacSystemFont,"SF Pro Text",Inter,"Segoe UI",Roboto,sans-serif';
  var gl, ov = $('ov'), x2 = ov.getContext('2d'), V = new C.View(), W = 0, H = 0, dpr = 1, q = 1;
  var A = { S: null, T: 0, T0: 0, T1: 0, tf: 5, playing: false, story: null, follow: true, mode: 'follow', can: 'auto', canK: 0, lean: 0, leanTo: 0, focus: null, hold: null, time: 0, waves: {}, dirty: true, vy: null, box: { a: 0 }, snap: true, frozen: false };
  var TOP = 78, BOT = 200, AX = 62;

  try { gl = new window.RiverGL($('gl')); } catch (e) { $('err').hidden = false; $('err').textContent = 'The river needs a newer browser (WebGL2).'; window.riverError = String(e); return; }
  $('gl').addEventListener('webglcontextlost', function (e) { e.preventDefault(); A.lost = true; });
  $('gl').addEventListener('webglcontextrestored', function () { gl = new window.RiverGL($('gl')); A.lost = false; A.dirty = true; });

  var WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], WL = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function dt(d) { return new Date(d + 'T12:00:00Z'); }
  Object.keys(D.sessions).sort().reverse().forEach(function (d) { var o = document.createElement('option'), x = dt(d); o.value = d; o.textContent = WD[x.getUTCDay()] + ' ' + x.getUTCDate(); $('day').appendChild(o); });

  function open(day) {
    var S = A.S = D.sessions[day]; A.day = day; $('day').value = day; A.T0 = S.mins[0][0] + 60; A.start = S.open + 240; A.mom = C.moments(S, PL); A.T1 = S.asOf; A.focus = null; A.waves = {}; A.box = { a: 0 };
    gl.t0 = S.bars[0].t; gl.p0 = Math.round(S.bars[0].o);
    A.vmax = {}; [5, 15, 60].forEach(function (tf) { var v = C.group(S.bars, tf).map(function (b) { return b.v; }).sort(function (a, b) { return a - b; }); A.vmax[tf] = v[Math.floor(v.length * 0.97)] || 1; });
    A.T = A.T1; A.snap = true; A.dirty = true;
  }

  /* ---- what is known at A.T */
  function know() {
    if (!A.dirty) return; A.dirty = false;
    var S = A.S, b5 = C.barsAt(S, A.T), G = C.group(b5, A.tf), tfs = A.tf * 60, n = G.length, L = G[n - 1]; A.b5 = b5; A.bars = G; A.last = L.c; A.tfs = tfs;
    var age = A.T - L.t, grow = ss(0, 0.3 * tfs, age); A.head = n > 1 ? mix(G[n - 2].t + tfs / 2, L.t + tfs / 2, grow) : L.t + tfs / 2; A.now = Math.min(A.T, L.t + tfs);
    gl.data(G, tfs, gl.t0, gl.p0, A.vmax[A.tf], ss(0, 0.35 * tfs, age));
    var lk = A.day + A.tf + '/' + n + (L.forming ? 'f' : 'c'); if (lk !== A.lk) { var closed = L.forming && n > 1 ? G.slice(0, -1) : G; gl.land(closed, tfs, gl.t0, gl.p0); A.lk = lk; }
    A.closed = A.T >= A.T1; A.next = A.closed && A.day === LASTDAY; A.plans = C.plansAt(S, A.T, b5, PL, A.next); A.levels = C.levelsAt(S, A.T);
    A.levels.forEach(function (l) { if (l.taken == null) delete A.waves[l.id]; else if (!(l.id in A.waves)) A.waves[l.id] = A.T - l.taken < 200 && !RED ? A.time : -99; });
    var f = A.focus && A.plans.filter(function (p) { return p.id === A.focus && C.show(p) > 0.02; })[0]; if (!f) A.focus = null; A.plan = f || C.pick(A.plans);
    hud();
  }

  function hud() {
    var x = dt(A.day), p = A.plan; $('last').textContent = C.f2(C.tick(A.last));
    var wd = WL[x.getUTCDay()], d = wd + ', ' + MO[x.getUTCMonth()] + ' ' + x.getUTCDate(); $('words').textContent = A.closed ? 'Closed. ' + wd + "'s session." : 'Replay, ' + C.hm(A.T) + ' ET';
    var pill, w, h; if (p) { w = C.words(p); pill = C.stateWord(p); h = C.histWords(p.hist); $('pill').dataset.s = pill === 'Skips' ? 'cancelled' : p.state; }
    else { var done = A.plans.filter(function (q) { return q.usd != null; }); w = ['ATLAS', A.closed ? 'The session is over. ' + (done.length ? 'Its mock-ups: ' + done.map(function (q) { return (q.usd >= 0 ? '+$' : '-$') + C.f0(Math.abs(q.usd)); }).join(', ') + ' for one micro.' : 'No level gave ATLAS a trade.') : 'No plan is open right now.']; pill = A.closed ? 'Calm' : 'No plan'; h = 'Hold the chart to read a bar.'; $('pill').dataset.s = 'none'; }
    set('pill', pill); set('ttl', w[0]); set('say', w[1]); set('hist', h);
    var f = clamp((A.T - A.T0) / (A.T1 - A.T0), 0, 1); if (document.activeElement !== $('scrub') || !A.drag) $('scrub').value = Math.round(f * 1000); $('scrub').style.setProperty('--p', (f * 100).toFixed(1) + '%'); $('scrub').setAttribute('aria-valuetext', C.hm(A.T) + ' ET');
  }
  function set(i, t) { var e = $(i); if (e.textContent !== t) e.textContent = t; }

  /* ---- camera */
  function plotW() { return W - AX; }
  function target() {
    var pw = plotW(), wide = A.mode === 'wide', o = {}, tfk = A.tf / 5, live = A.plan && (A.plan.ready || A.plan.near > 0.05) && C.alive(A.plan) || A.plan && (A.plan.state === 'won' || A.plan.state === 'lost');
    var nb = wide ? 0 : (W > 700 ? 62 : 25) * (tfk === 1 ? 1 : tfk === 3 ? 2.2 : 5);
    if (wide) { o.kx = pw * 0.95 / (A.T1 - A.S.open + 600); o.ax = pw * 0.97; if (A.next && A.plan) { o.kx *= 0.72; o.ax = pw * 0.69; } o.tRef = A.T1; }
    else { var room = live ? (W > 700 ? 0.68 : 0.60) : 0.90; o.kx = pw * (W > 700 ? 0.68 : 0.60) / (nb * 300); o.ax = pw * room; o.tRef = A.head; }
    var tl = o.tRef - o.ax / o.kx, lo = 1e9, hi = -1e9; A.bars.forEach(function (b) { if (b.t + A.tfs > tl) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); } });
    if ((!wide || A.next) && live) { var pp = A.plan, rg = Math.max(60, hi - lo), tg = pp.s > 0 ? Math.min(pp.target, hi + rg * 0.55) : Math.max(pp.target, lo - rg * 0.55); [pp.px].concat(pp.ready ? [pp.stop, tg] : []).forEach(function (z) { lo = Math.min(lo, z); hi = Math.max(hi, z); }); }   // a goal far away stays off the top, with an arrow
    var h = H - BOT - TOP, pad = 34; o.ky = (h - 2 * pad) / Math.max(30, hi - lo); o.mid = (hi + lo) / 2; o.yRef = TOP + h / 2; return o;
  }
  function camera(dts) {
    var o = target(), k = A.snap ? 1 : 1 - Math.exp(-dts * 3.2), kt = A.snap ? 1 : 1 - Math.exp(-dts * 7);
    if (A.follow) {
      var x0 = A.snap ? o.ax : V.ax + (o.tRef - V.tRef) * V.kx; V.tRef = o.tRef; V.ax = mix(x0, o.ax, kt * 0.6 + k * 0.4); V.kx = Math.exp(mix(Math.log(A.snap ? o.kx : V.kx), Math.log(o.kx), k));
      V.ky = Math.exp(mix(Math.log(A.snap ? o.ky : V.ky), Math.log(o.ky), k)); V.pRef = mix(A.snap ? o.mid : V.pRef, o.mid, k); V.yRef = o.yRef;
    } else if (A.autoY) { var tl = V.t(0), tr = V.t(plotW()), lo = 1e9, hi = -1e9; A.bars.forEach(function (b) { if (b.t + A.tfs > tl && b.t < tr) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); } }); if (hi > lo) { var h = H - BOT - TOP; V.ky = Math.exp(mix(Math.log(V.ky), Math.log((h - 80) / Math.max(20, hi - lo)), k)); V.pRef = mix(V.pRef, (hi + lo) / 2, k); V.yRef = TOP + h / 2; } }
    A.lean = A.snap ? A.leanTo : mix(A.lean, A.leanTo, 1 - Math.exp(-dts * 3)); if (Math.abs(A.lean - A.leanTo) < 0.002) A.lean = A.leanTo; V.lean = A.lean;
    var bw = V.kx * A.tfs, ck = A.can === 'on' ? 1 : A.can === 'off' ? 0 : ss(9, 12.5, bw); A.canK = A.snap ? ck : mix(A.canK, ck, 1 - Math.exp(-dts * 6)); A.snap = false;
  }

  /* ---- the futures */
  function curve(P, n) {                // smooth line through points [x, y, half width]
    var out = [], m = P.length - 1; for (var i = 0; i < m; i++) { var a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1], d = P[Math.min(m, i + 2)]; for (var j = i ? 1 : 0; j <= n; j++) { var t = j / n, h00 = 2 * t * t * t - 3 * t * t + 1, h10 = t * t * t - 2 * t * t + t, h01 = -2 * t * t * t + 3 * t * t, h11 = t * t * t - t * t, e = t * t * (3 - 2 * t);
      var mx1 = (c[0] - a[0]) * 0.5, mx2 = (d[0] - b[0]) * 0.5, s1 = i ? (c[1] - a[1]) * 0.35 : (c[1] - b[1]) * 0.5, s2 = i < m - 1 ? (d[1] - b[1]) * 0.35 : (c[1] - b[1]) * 0.6; if ((c[1] - b[1]) * (d[1] - c[1]) < 0) s2 = 0; if ((b[1] - a[1]) * (c[1] - b[1]) < 0) s1 = 0;
      out.push([h00 * b[0] + h10 * mx1 + h01 * c[0] + h11 * mx2, h00 * b[1] + h10 * s1 + h01 * c[1] + h11 * s2, mix(b[2], c[2], e)]); } } return out;
  }
  function futures() {
    var P = [], x0 = V.x(A.head + A.tfs * 0.45), y0 = V.y(A.last), xr = plotW() - 6, F = xr - x0, box = null; A.marks = [];
    if (F > 40) A.plans.forEach(function (p) {
      var sh = C.show(p), foc = p === A.plan; if (!C.alive(p) || sh <= 0) return;
      if (!foc && !(p.ready && p.near > 0.15 && V.y(p.px) > TOP && V.y(p.px) < H - BOT && Math.abs(V.y(p.px) - y0) < (H - BOT - TOP) * 0.45)) return;
      var od = C.odds(p.hist), U = W > 700 ? 46 : 36, wW = od == null ? 3 : U * od / 2 + 1, wL = od == null ? 3 : U * (1 - od) / 2 + 1, k = foc ? 0.42 + 0.58 * p.near : 0.12 + 0.22 * p.near, yL = V.y(p.px), yE = V.y(p.entry), yS = V.y(p.stop), yT = V.y(p.target), T = [x0, y0, 2.2], bW = od == null ? 0.5 : 0.35 + od, bL = od == null ? 0.5 : 0.35 + (1 - od);
      if (!p.ready) { P.push({ pts: curve([T, [x0 + F * 0.42, mix(y0, yL, 0.75), 1.6], [x0 + F * 0.8, yL, 1.2]], 14), k: 0.24, risk: 0 }); return; }
      if (p.state === 'on') {
        P.push({ pts: curve([T, [x0 + F * 0.45, mix(y0, yT, 0.5), wW], [xr, yT, wW]], 18), k: 1.05 * bW, risk: 0 });
        P.push({ pts: curve([T, [x0 + F * 0.32, mix(y0, yS, 0.55), wL * 0.8], [x0 + F * 0.7, yS, wL]], 16), k: 0.85 * bL, risk: 1 });
      } else {
        var xe = p.swept ? 0.24 : 0.42, tr = p.swept ? [T, [x0 + F * xe, yE, Math.max(wW, 3)]] : [T, [x0 + F * 0.15, yL, 2.4], [x0 + F * 0.26, mix(yL, yS, 0.72), 3], [x0 + F * xe, yE, Math.max(wW * 0.8, 3)]];
        if (!foc) { P.push({ pts: curve(tr, 14), k: k, risk: 0 }); return; }
        P.push({ pts: curve(tr.concat([[x0 + F * mix(xe, 1, 0.5), mix(yE, yT, 0.52), wW], [xr, yT, wW]]), 16), k: k * 1.25 * bW, risk: 0 });
        P.push({ pts: curve([[x0 + F * xe, yE, 2], [x0 + F * mix(xe, 1, 0.3), mix(yE, yS, 0.6), wL * 0.8], [x0 + F * mix(xe, 1, 0.72), yS, wL]], 16), k: k * bL, risk: 1 });
        if (od != null && foc) { A.marks.push(['won', x0 + F * mix(xe, 1, 0.5) - wW - 5, mix(yE, yT, 0.52), p.hist.won]); A.marks.push(['lost', x0 + F * mix(xe, 1, 0.3) + wL + 16, mix(yE, yS, 0.80), p.hist.n - p.hist.won]); }
        if (!p.swept) A.marks.push(['dip', x0 + F * 0.26, mix(yL, yS, 0.72)]);
      }
      if (foc) A.marks.push(['entry', p.state === 'on' ? V.x(p.tIn) : x0 + F * (p.swept ? 0.24 : 0.42), yE]);
    });
    var p = A.plan; if (p && p.ready && (C.alive(p) || p.tIn)) {
      var a = p.state === 'on' ? 1 : C.alive(p) ? 0.35 + 0.5 * p.near : C.show(p) * 0.9, from = p.tIn ? p.tIn : V.t(x0 + F * (p.swept ? 0.2 : 0.36)), best = 0;
      if (p.tIn != null) A.b5.forEach(function (b) { if (b.t + 300 > p.tIn && b.t < (p.tOut || 1e12)) best = Math.max(best, (p.s > 0 ? b.h - p.entry : p.entry - b.l) / Math.abs(p.target - p.entry)); });
      if (p.state === 'cancelled') a = 0; box = { entry: p.entry, stop: p.stop, target: p.target, a: a, from: from, to: V.t(plotW()), prog: p.state === 'won' ? 1.05 : p.state === 'lost' ? 0 : clamp(best, 0, 1) };
    }
    var B = A.box, kk = A.still ? 1 : 0.09; if (box) { if (B.id !== p.id) { A.box = B = box; B.id = p.id; box.a *= A.still ? 1 : 0.02; } else { ['entry', 'stop', 'target', 'prog'].forEach(function (z) { B[z] = mix(B[z], box[z], kk * 1.6 > 1 ? 1 : kk * 1.6); }); B.a = mix(B.a, box.a, kk); B.from = box.from; B.to = box.to; } } else { B.a = mix(B.a, 0, kk); if (B.a < 0.004) B.id = null; }
    A.paths = P; return P;
  }
  function shores() {
    var out = []; A.levels.forEach(function (l) {
      var on = A.plan && A.plan.px === l.px && C.show(A.plan) > 0.05 ? 1 : 0, w = A.waves[l.id], age = w == null ? null : A.stillWave != null && w > -50 ? A.stillWave : A.time - w; if (age != null && age > 2.6) age = null;
      var dir = l.taken != null ? takenDir(l) : A.last > l.px ? 1 : -1, near = 1 - ss(20, 220, Math.abs(A.last - l.px) * V.ky);
      out.push({ px: l.px, from: Math.max(l.from, V.t(-W)), to: l.taken != null ? Math.max(l.taken + A.tfs * 7, on ? A.now : 0) : V.t(plotW() + 14), taken: l.taken, dir: dir, wave: age, on: on, k: l.taken != null ? 0.55 : 0.55 + 0.35 * near + 0.3 * on });
    }); return out;
  }
  function takenDir(l) { for (var i = A.b5.length - 1; i > 0; i--) if (A.b5[i].t <= l.taken) return A.b5[i - 1].c > l.px ? 1 : -1; return 1; }

  /* ---- numbers over the water */
  function txt(t, x, y, col, size, wt, al, patch) {   // plain letters; `patch` = a soft dark cloud behind them, only where light runs under
    x2.font = (wt || 550) + ' ' + (size || 13) + 'px ' + FONT; x2.textAlign = al || 'left';
    if (patch) { var w = x2.measureText(t).width, l = al === 'right' ? x - w : al === 'center' ? x - w / 2 : x; x2.save(); x2.shadowColor = 'rgba(3,6,12,.95)'; x2.shadowBlur = 9 * dpr; x2.fillStyle = 'rgba(3,6,12,.62)'; x2.beginPath(); x2.roundRect(l - 5, y - 9, w + 10, 18, 8); x2.fill(); x2.restore(); }
    x2.fillStyle = col; x2.fillText(t, x, y);
  }
  /** does light run through this box? the river between two times, or a road */
  function busy(x, y, w, h) {
    h = h || 11; var i, n = 14, ta = A.bars[0].t, te = A.head + A.tfs * 0.5; if (V.lean > 0.02) return false;
    for (i = 0; i <= n; i++) { var t = V.t(x + w * i / n); if (t < ta || t > te) continue; var e = C.edge(A.bars, A.tfs, Math.min(t, A.head)); if (y + h > V.y(e.hi) - 3 && y - h < V.y(e.lo) + 3) return true; }
    return A.paths.some(function (p) { return p.pts.some(function (q) { return q[0] > x - 8 - q[2] && q[0] < x + w + 8 + q[2] && Math.abs(q[1] - y) < h + 2; }); });
  }
  function over() {
    var pw = plotW(), yb = H - BOT; x2.setTransform(dpr, 0, 0, dpr, 0, 0); x2.clearRect(0, 0, W, H); x2.textBaseline = 'middle';
    var occ = [], free = function (y, h) { return occ.every(function (o) { return Math.abs(o - y) >= (h || 18); }); }, tag = function (y, s, fg, bg, force) { if (y < TOP - 4 || y > yb + 4) return; if (!force && !free(y)) return; occ.push(y); x2.font = '650 13px ' + FONT; if (bg) { x2.fillStyle = bg; x2.beginPath(); x2.roundRect(pw + 3, y - 9.5, AX - 5, 19, 5); x2.fill(); x2.fillStyle = fg; x2.textAlign = 'right'; x2.fillText(s, W - 6, y + 0.5); } else txt(s, W - 6, y + 0.5, fg, 13, 550, 'right'); };
    var at = function (t, p) { return V.to(V.x(t), V.y(p)); }, py = function (p) { return V.to(pw, V.y(p))[1]; };
    // the last price, a thin line back to the water
    var yl = py(A.last); x2.strokeStyle = 'rgba(190,232,255,.30)'; x2.lineWidth = 1; x2.setLineDash([1, 4]); x2.beginPath(); var h0 = at(A.head + A.tfs * 0.5, A.last), h1 = V.to(pw, V.y(A.last)); x2.moveTo(h0[0], h0[1]); x2.lineTo(h1[0], h1[1]); x2.stroke(); x2.setLineDash([]);
    tag(yl, C.f0(A.last), '#04121c', '#c9f0ff', true);
    var p = A.plan, sh = p ? C.show(p) : 0, showP = p && p.ready && sh > 0.05 && p.state !== 'cancelled';
    if (showP && !A.hold) { x2.globalAlpha = Math.min(1, sh * 1.2) * (p.state === 'waiting' ? 0.75 : 1); tag(py(p.target), C.f0(p.target), '#bfeeff', 'rgba(20,74,104,.95)'); tag(py(p.stop), C.f0(p.stop), '#e3d6ff', 'rgba(66,36,124,.95)'); tag(py(p.entry), C.f0(p.entry), '#fff', 'rgba(70,86,112,.95)');
      var xr = pw - 8, G = [['Goal', p.target, '#c6f0ff', p.s > 0 ? -12 : 13], ['Stop', p.stop, '#d9c9ff', p.s > 0 ? 13 : -12]]; G.forEach(function (g) { var y = py(g[1]) + g[3]; var ups = g[0] === 'Goal' && (y <= TOP + 4 || y >= yb - 4); if (ups) y = y <= TOP + 4 ? TOP + 12 : yb - 12; if (y > TOP && y < yb) txt(g[0] + (ups ? ' ' + C.px(g[1]) : '') + (g[0] === 'Goal' ? '  +$' + C.f0(p.win) : '  -$' + C.f0(p.risk)) + (ups ? (g[1] > A.last ? ' \u2191' : ' \u2193') : ''), xr, y, g[2], 13, 650, 'right', true); }); x2.globalAlpha = 1; }
    // grid prices
    var st = C.niceStep(74 / V.ky), a = Math.ceil(V.p(yb) / st) * st; for (var v = a; v < V.p(TOP); v += st) { var y = py(v); x2.strokeStyle = 'rgba(150,190,235,.055)'; x2.lineWidth = 1; var g0 = V.to(0, V.y(v)), g1 = V.to(pw, V.y(v)); x2.beginPath(); x2.moveTo(g0[0], g0[1]); x2.lineTo(g1[0], g1[1]); x2.stroke(); if (y > TOP + 6 && y < yb - 6) tag(y, C.f0(v), '#a3b2c7'); }
    // hours
    var step = [300, 900, 1800, 3600, 7200, 14400].filter(function (s) { return s * V.kx > 66; })[0] || 14400, t0 = Math.ceil(V.t(0) / step) * step; for (var t = t0; V.x(t) < pw - 24; t += step) { if (V.x(t) < 26) continue; var fut = t > A.now; x2.globalAlpha = fut ? 0.6 : 1; txt(C.hm(t).replace(/ (A|P)M/, step >= 3600 ? ' $1M' : ''), V.to(V.x(t), yb)[0], yb + 13, '#a3b2c7', 13, 500, 'center'); x2.globalAlpha = 1; }
    // names of the shorelines, on the left, the watched one first
    var L = A.levels.filter(function (l) { return l.taken == null || A.plan && A.plan.px === l.px; }).sort(function (u, w) { var pu = p && p.px === u.px, pw_ = p && p.px === w.px; return pw_ - pu || Math.abs(u.px - A.last) - Math.abs(w.px - A.last); }), ly = []; A.hits = [];
    L.forEach(function (l) {
      var on = p && p.px === l.px, t = l.name + '  ' + C.px(l.px), y0 = V.to(12, V.y(l.px))[1]; x2.font = (on ? 650 : 550) + ' 13px ' + FONT; var w = x2.measureText(t).width, up = A.last > l.px ? 13 : -12;
      if (y0 < TOP - 8 || y0 > yb + 2) return; A.hits.push([y0, l.px]);
      var spots = [[12, up], [12, -up], [pw - w - 10, up], [pw - w - 10, -up]].concat(on ? [[12, up * 2.4], [12, up * 3.6], [pw - w - 10, up * 2.4]] : []), k = null;   // left edge first; never over the water or a road
      spots.some(function (z) { var y = y0 + z[1]; if (y < TOP + 2 || y > yb - 8 || busy(z[0], y, w) || ly.some(function (o) { return Math.abs(o[0] - y) < 18 && z[0] < o[1] + o[2] + 8 && o[1] < z[0] + w + 8; })) return false; k = [z[0], y]; return true; });
      if (!k && on) { var w2 = Math.max(x2.measureText(l.name).width, 60), hit = [[12, up * 1.75], [12, -up * 1.75], [12, up * 3], [pw - w2 - 10, up * 1.75], [12, -up * 3]].filter(function (z) { var y = y0 + z[1]; return y > TOP + 12 && y < yb - 18 && !busy(z[0], y, w2, 19); })[0];   // no room for one line: name over price
        if (hit) { txt(l.name, hit[0], y0 + hit[1] - 9, '#e6f7ff', 13, 650, 'left', true); txt(C.px(l.px), hit[0], y0 + hit[1] + 9, '#e6f7ff', 13, 650, 'left', true); ly.push([y0 + hit[1], hit[0], w2]); return; } }
      if (!k) { if (!on) return; k = [12, clamp(y0 + up, TOP + 10, yb - 10)]; } ly.push([k[1], k[0], w]); txt(t, k[0], k[1], on ? '#e6f7ff' : '#a9bdd6', 13, on ? 650 : 550, 'left', true);
    });
    // the entry mark
    if (showP) (A.marks || []).forEach(function (m) { if (m[0] === 'won' || m[0] === 'lost') { var w0 = V.to(m[1], m[2]); if (w0[1] < TOP + 8 || w0[1] > yb - 10 || ly.some(function (o) { return Math.abs(o[0] - w0[1]) < 17 && o[1] > pw / 2; })) return; if (m[0] === 'lost') w0[0] = Math.min(w0[0], pw - 66); txt(m[3] + ' ' + m[0], w0[0], w0[1], m[0] === 'won' ? '#bfeeff' : '#d9c9ff', 13, 600, m[0] === 'won' ? 'right' : 'left', true); return; } if (m[0] !== 'entry') return; var z = V.to(m[1], m[2]); x2.beginPath(); x2.arc(z[0], z[1], 4, 0, 7); x2.fillStyle = '#04060b'; x2.fill(); x2.lineWidth = 1.8; x2.strokeStyle = '#eafaff'; x2.stroke(); });
    // now: the one bright point where the river ends
    if (h0[0] < pw && h0[0] > 0 && h0[1] > TOP && h0[1] < yb) { var gr = x2.createRadialGradient(h0[0], h0[1], 0, h0[0], h0[1], 20); gr.addColorStop(0, 'rgba(214,244,255,.75)'); gr.addColorStop(0.25, 'rgba(120,212,255,.34)'); gr.addColorStop(1, 'rgba(90,190,255,0)'); x2.globalCompositeOperation = 'lighter'; x2.fillStyle = gr; x2.fillRect(h0[0] - 20, h0[1] - 20, 40, 40); x2.globalCompositeOperation = 'source-over'; x2.beginPath(); x2.arc(h0[0], h0[1], 3.4, 0, 7); x2.fillStyle = '#fff'; x2.fill(); }
    if (A.hold) reader(at, pw, yb); else $('read').hidden = true;
  }
  function reader(at, pw, yb) {
    var G = A.bars, i = clamp(Math.floor((V.t(V.from(A.hold[0], A.hold[1])[0]) - G[0].t) / A.tfs), 0, G.length - 1), b = G[i], x = V.x(b.t + A.tfs / 2), s = 0, u = 0; if (b.cells) b.cells.forEach(function (c) { u += c[1]; s += c[2]; });
    var a = V.to(x, TOP), z = V.to(x, yb), yy = clamp(A.hold[1], TOP, yb); x2.strokeStyle = 'rgba(214,240,255,.55)'; x2.lineWidth = 1; x2.beginPath(); x2.moveTo(a[0], a[1]); x2.lineTo(z[0], z[1]); x2.moveTo(0, yy); x2.lineTo(pw, yy); x2.stroke();
    var h = V.to(x, V.y(b.h)), l = V.to(x, V.y(b.l)); [h, l].forEach(function (k) { x2.beginPath(); x2.arc(k[0], k[1], 3, 0, 7); x2.fillStyle = '#fff'; x2.fill(); });
    x2.fillStyle = '#eaf6ff'; x2.beginPath(); x2.roundRect(pw + 3, yy - 9.5, AX - 5, 19, 5); x2.fill(); x2.font = '650 13px ' + FONT; x2.fillStyle = '#04121c'; x2.textAlign = 'right'; x2.fillText(C.f0(V.p(V.from(pw, yy)[1])), W - 6, yy + 0.5);
    var R = $('read'), rows = [['Open', C.f2(b.o)], ['High', C.f2(b.h)], ['Low', C.f2(b.l)], ['Close', C.f2(C.tick(b.c))], ['Bought', b.cells ? C.f0(u) : 'not recorded'], ['Sold', b.cells ? C.f0(s) : 'not recorded'], ['Volume', C.f0(b.v)]]; R.hidden = false; R.textContent = '';
    var w = document.createElement('div'); w.className = 'w'; w.textContent = C.hm(b.t) + ' to ' + C.hm(b.t + A.tfs) + ' ET' + (b.forming ? ' (forming)' : ''); R.appendChild(w); if (b.d == null) rows = rows.filter(function (q) { return q[1] !== 'not recorded'; }); rows.forEach(function (r) { var d = document.createElement('div'), s1 = document.createElement('span'); s1.textContent = r[0]; d.appendChild(s1); d.appendChild(document.createTextNode(r[1])); R.appendChild(d); }); if (b.d == null) { var nt = document.createElement('span'); nt.className = 'n'; nt.textContent = b.forming && A.b5.some(function (z) { return z.cells; }) ? 'Bought and sold arrive when the bar closes.' : 'Bought and sold were not recorded: the pale colour only shows up or down.'; R.appendChild(nt); } A.read = { i: i, b: b };
  }

  /* ---- time */
  function rate() {                     // market seconds a second: the day runs, and slows where something happens
    var r = 420; var near = function (a, e, slow, far) { var d = A.T < a ? a - A.T : A.T > e ? A.T - e : 0; r = Math.min(r, mix(slow, far, ss(0, 500, d))); }; A.mom.forEach(function (m) { if (m.tIn == null) return near(m.tSweep - 100, m.tEnd, 170, 420); near(m.tSweep - 200, Math.min(m.tEnd, m.tIn + 360), 75, 420); if (m.tEnd - m.tIn > 900) near(m.tEnd - 420, m.tEnd + 60, 90, 420); if (A.T > m.tIn && A.T < m.tEnd) r = Math.min(r, 420); }); return r;
  }
  function story(dts) {
    var s = A.story; if (!s) return; s.t += dts;
    if (s.k === 0) { A.mode = 'wide'; dip(s.t > 3.6); if (s.t > 4) { s.k = 1; s.t = 0; open(D.first); A.T = A.start; A.mode = 'follow'; A.playing = true; btn(); } }   // the last session, calm, then the day that plays
    else if (s.k === 1) { dip(false); var e = A.mom.reduce(function (m, q) { return q.tIn != null ? Math.max(m, q.tEnd) : m; }, 0); if (A.T >= (e ? e + 2700 : A.T1)) { s.k = 2; s.t = 0; } }
    else if (s.k === 2) { dip(true); if (s.t > 0.4) { open(CALM); A.playing = false; btn(); A.mode = 'wide'; A.story = null; dip(false); } }
  }
  var CALM = '2026-12-23'; function dip(on) { document.documentElement.classList.toggle('dip', !!on); }
  function step(dts) {
    A.time += dts; story(dts); if (A.playing) { A.T = Math.min(A.T1, A.T + rate() * dts * (A.speed || 1)); A.dirty = true; if (A.T >= A.T1) { A.playing = false; A.mode = 'wide'; btn(); } }
  }
  function btn() { $('play').dataset.on = A.playing ? 1 : 0; $('play').setAttribute('aria-label', A.playing ? 'Pause' : 'Play the day'); }

  function resize() {
    W = innerWidth; H = innerHeight; dpr = Math.min(2, devicePixelRatio || 1); ov.width = Math.round(W * dpr); ov.height = Math.round(H * dpr); V.W = W; V.H = H; var sa = $('top').getBoundingClientRect().top; TOP = W >= 900 ? 84 : sa + 66; BOT = $('foot').offsetHeight + 24; gl.size(W, H, dpr * q); A.snap = true; A.need = true;
  }
  function frame(dts) {
    if (A.lost) return; step(dts); know(); camera(dts); futures(); var B = A.box;
    gl.draw(V, { time: A.time, now: A.now, head: A.head, top: TOP, bottom: H - BOT, levels: shores(), plan: B.a > 0.003 ? B : null, paths: A.paths, candles: A.canK }); over();
  }
  var lastT = 0, slow = 0, fast = 0;
  function loop(ts) {
    requestAnimationFrame(loop); if (document.hidden || A.frozen) { lastT = 0; return; } var d = lastT ? (ts - lastT) / 1000 : 0.016; lastT = ts;
    if (RED && !A.need && !A.playing && !A.dirty) return; A.need = false;
    if (RED) A.snap = true; frame(Math.min(0.05, d)); if (!window.riverReady) window.riverReady = performance.now();
    if (d > 0.0215) slow++; else if (d < 0.0175) fast++; if (slow + fast > 90) { if (slow > 45 && q > 0.55) { q = Math.max(0.55, q - 0.15); gl.q = Math.max(0.6, q); gl.size(W, H, dpr * q); } slow = fast = 0; }
  }

  /* ---- fingers, mouse, keys */
  var pts = {}, g0 = null, holdT = 0, moved = false, tap = 0;
  function took() { dip(false); A.story = null; A.need = true; }
  function free() { if (A.follow) { A.follow = false; A.autoY = true; } A.need = true; }
  function zoom(f, x) { free(); var t = V.t(x), k = clamp(V.kx * f, plotW() / 90000, 60 / 300); V.tRef = t; V.ax = x; V.kx = k; bound(); }
  function bound() { var x = V.x(A.head), pw = plotW(); if (x < pw * 0.2) V.ax += pw * 0.2 - x; var xa = V.x(A.bars[0].t); if (xa > pw * 0.6) V.ax -= xa - pw * 0.6; }
  ov.addEventListener('pointerdown', function (e) { try { ov.setPointerCapture(e.pointerId); } catch (z) { /* a made-up pointer */ } pts[e.pointerId] = [e.clientX, e.clientY]; moved = false; took(); var k = Object.keys(pts); if (k.length === 2) { clearTimeout(holdT); A.hold = null; var a = pts[k[0]], b = pts[k[1]]; g0 = { d: Math.max(20, Math.hypot(a[0] - b[0], a[1] - b[1])), x: (a[0] + b[0]) / 2 }; moved = true; } else if (e.pointerType !== 'mouse') holdT = setTimeout(function () { A.hold = [e.clientX, e.clientY]; A.need = true; }, 280); });
  ov.addEventListener('pointermove', function (e) {
    var p = pts[e.pointerId]; if (!p) { if (e.pointerType === 'mouse') { A.hold = e.clientX < plotW() && e.clientY > TOP && e.clientY < H - BOT ? [e.clientX, e.clientY] : null; A.need = true; } return; }
    var dx = e.clientX - p[0], dy = e.clientY - p[1], k = Object.keys(pts);
    if (A.hold && e.pointerType !== 'mouse') { A.hold = [e.clientX, e.clientY]; A.need = true; return; }
    if (!moved && Math.hypot(dx, dy) < 7) return; if (!moved) { moved = true; clearTimeout(holdT); } A.hold = null; pts[e.pointerId] = [e.clientX, e.clientY];
    if (k.length === 2) { var a = pts[k[0]], b = pts[k[1]], d = Math.max(20, Math.hypot(a[0] - b[0], a[1] - b[1])), x = (a[0] + b[0]) / 2; zoom(d / g0.d, x); V.ax += x - g0.x; bound(); g0 = { d: d, x: x }; }
    else if (p[0] > plotW()) { free(); A.autoY = false; V.ky *= Math.exp(dy * 0.006); } else { free(); V.ax += dx; if (!A.autoY || Math.abs(dy) > 2.5 * Math.abs(dx) + 2) { A.autoY = false; V.yRef += dy; } bound(); }
  });
  function up(e) { if (!pts[e.pointerId]) return; delete pts[e.pointerId]; clearTimeout(holdT); var h = A.hold; if (e.pointerType !== 'mouse') A.hold = null; A.need = true; if (moved || (h && e.pointerType !== 'mouse') || e.type === 'pointercancel') return;
    var n = performance.now(); if (n - tap < 320) { tap = 0; fit(); return; } tap = n; var best = null, bd = 26; (A.hits || []).forEach(function (q) { var y = V.to(e.clientX, V.y(q[1]))[1], d = Math.min(Math.abs(y - e.clientY), Math.abs(q[0] - e.clientY)); if (d < bd) { bd = d; best = q[1]; } }); if (best != null) { var p = A.plans.filter(function (z) { return z.px === best && C.show(z) > 0.05; })[0]; if (p) { A.focus = p.id; A.dirty = true; } } }
  ov.addEventListener('pointerup', up); ov.addEventListener('pointercancel', up); ov.addEventListener('pointerleave', function () { if (!Object.keys(pts).length) { A.hold = null; A.need = true; } });
  ov.addEventListener('contextmenu', function (e) { e.preventDefault(); });
  ov.addEventListener('wheel', function (e) { e.preventDefault(); took(); if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) { free(); V.ax -= e.deltaX; bound(); } else zoom(Math.exp(-e.deltaY * 0.0016), e.clientX); }, { passive: false });
  ov.addEventListener('keydown', function (e) { var k = e.key; if (k === 'ArrowLeft' || k === 'ArrowRight') { free(); V.ax += k === 'ArrowLeft' ? 40 : -40; bound(); } else if (k === '+' || k === '=') zoom(1.2, plotW() / 2); else if (k === '-') zoom(1 / 1.2, plotW() / 2); else if (k === '0') fit(); else if (k === ' ') $('play').click(); else return; took(); e.preventDefault(); });
  function fit() { A.follow = true; A.focus = null; A.need = true; A.dirty = true; if (A.closed) A.mode = A.mode === 'wide' ? 'follow' : 'wide'; }
  $('fit').onclick = function () { took(); fit(); };
  $('play').onclick = function () { took(); if (A.playing) A.playing = false; else { if (A.T >= A.T1) { A.T = A.start; A.waves = {}; } A.mode = 'follow'; A.follow = true; A.playing = true; } A.dirty = true; btn(); };
  $('scrub').oninput = function () { took(); A.drag = true; A.playing = false; btn(); A.T = mix(A.T0, A.T1, this.value / 1000); A.mode = 'follow'; A.follow = true; A.dirty = true; }; $('scrub').onchange = function () { A.drag = false; };
  $('day').onchange = function () { took(); A.playing = false; btn(); open(this.value); A.mode = 'wide'; A.follow = true; A.need = true; };
  $('lean').onclick = function () { took(); A.leanTo = A.leanTo ? 0 : 1; this.setAttribute('aria-pressed', !!A.leanTo); };
  $('can').onclick = function () { took(); var on = A.canK < 0.5; A.can = on ? 'on' : 'off'; this.setAttribute('aria-pressed', on); };
  $('tf').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; took(); A.tf = +b.dataset.tf; [].forEach.call(this.children, function (c) { c.setAttribute('aria-pressed', c === b); }); A.follow = true; A.lk = null; A.dirty = true; A.need = true; };
  addEventListener('resize', resize); document.addEventListener('visibilitychange', function () { lastT = 0; });

  /* ---- states */
  function hero() { return A.mom.filter(function (m) { return m.tIn != null; })[0] || A.mom[0]; }
  var look = window.look = {
    app: A, view: V, core: C,
    set: function (s) {
      A.story = null; A.playing = false; btn(); A.follow = true; A.hold = null; A.focus = null; A.leanTo = 0; A.mode = 'follow'; A.stillWave = null; var day = s === 'lost' ? '2026-12-08' : D.first; if (qs.get('d') && D.sessions[qs.get('d')]) day = qs.get('d'); open(day); var m = hero();
      if (m) { if (s === 'plan') { for (var bk = 0; bk < 60; bk++) { A.T = (m.tSweep || m.tIn) - 20 - bk * 60; A.dirty = true; A.focus = m.id; know(); if (A.plan && A.plan.id === m.id && /wait|near/.test(A.plan.code || '') && !A.plans.some(function (p) { return p.through; })) break; } } else if (s === 'sweep') { A.T = m.tSweep + 75; A.stillWave = 0.8; } else if (s === 'on') A.T = m.tIn + 85; else if (s === 'won' || s === 'lost') A.T = m.tEnd + 200; }
      if (s === 'wide' || s === 'calm') { A.T = A.T1; A.mode = 'wide'; } if (s === 'calm') { open(CALM); A.mode = 'wide'; }
      if (s === 'lean') { A.leanTo = 1; A.T = m.tIn + 85; }
      A.box = { a: 0 }; A.dirty = true; A.snap = true; A.need = true; A.still = true; know(); return s;
    },
    probe: function () {                // read the drawn river and shorelines back off the canvas and compare with the numbers
      var out = { edges: [], levels: [] }, pw = plotW(); A.bars.forEach(function (b) { var x = V.x(b.t + A.tfs / 2); if (x < 4 || x > pw || b.t + A.tfs / 2 > A.head - 1) return; var col = gl.column(V, 'body', x), y = V.y(b.h), z = V.y(b.l); if (z - y < 4) return; var on = col.filter(function (c) { return c[1] > 0.2; }); if (!on.length) return; var hp = 0.5 / gl.d; out.edges.push({ what: C.hm(b.t) + ' high', err: on[0][0] - hp - y }, { what: C.hm(b.t) + ' low', err: on[on.length - 1][0] + hp - z }); });
      A.levels.forEach(function (l) { var y = V.y(l.px); if (y < TOP || y > H - BOT) return; var col = gl.column(V, 'level', pw * 0.6, l), top = col.filter(function (c) { return Math.abs(c[0] - y) < 12; }).sort(function (a, b) { return b[1] - a[1]; })[0]; out.levels.push({ name: l.name, err: top[0] - y }); }); return out;
    },
    seek: function (T) { A.T = T; A.dirty = true; A.need = true; }, frame: function (d) { frame(d); }, story: function () { open(CALM); A.still = false; A.mode = 'wide'; A.story = { k: 0, t: 0 }; }
  };
  resize(); var s = qs.get('s'); if (s) look.set(s); else if (RED) look.set('calm'); else look.story(); if (s) A.still = true; if (qs.get('t')) A.time = +qs.get('t'); else A.time = 11; know(); resize(); A.snap = true; frame(0.016); window.riverReady = performance.now(); requestAnimationFrame(loop);
})();
