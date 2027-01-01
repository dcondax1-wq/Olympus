/* THE LIGHT ON THE DESK (owner 2027-01-01: "Nothing really moves unless I make it move ... have like moving parts", "Move every page").
   An own thin layer between the picture (#gl) and its words (#ink): light that runs over the lines the desk has drawn. NO PRICE EVER MOVES HERE: nothing is added, moved or hidden,
   a light only passes over what stands there. Where it runs: along the closes to the last price (a journey of 8 s, two lights half of it apart, so one is always under way), up and round the newest candle, over the dotted line to the
   scale, along the levels one after the other, a front of light through the grid at the back, fine dust, and the same journey small on the day's line at the bottom.
   How it stays glued: after every frame of the desk (DESK.plug) the desk's own line lists are read (view.life, the one hook in desk.js) and put through the desk's own camera sum.
   Between those frames the desk sleeps and only this layer's clock runs: some small strokes a frame, two ready-made gradients, no blur, no new objects.
   Nothing bright crosses a word: every label of the picture is cut out of this layer. Not even made when he wants it still (motion.js). */
(function () {
  'use strict';
  var W = window, D = document, V = W.DESK && W.DESK.view, K = V && V.life, gl0 = D.getElementById('gl'), ink = D.getElementById('ink'), line = D.getElementById('line');
  if (!K || !W.DESK.plug || !ink || (W.OlyMotion && W.OlyMotion.still) || /[#&]still/.test(location.hash) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  /* ---------------------------------------------------------------- the knobs */
  var LAP = 8, BEAT = LAP / 2, RUN = 4.7,          // seconds: one journey of a light; the second one starts half a journey later; how long each is on its way along the closes
    SWEEP = 9, CROSS = 5.6,                        // seconds: every so often one front of light passes through the grid from left to right, and how long it takes; then it rests
    FADE = 5,                                      // a tail is drawn for so many of its own time constants
    NEAR = .42,                                    // the breath beside a line goes along with this much of its tail and is gone at the end of it
    N = 23, CAP = 2600;                            // numbers of one piece of line, and how many pieces at most
  var LINE = 0, FLASH = 1, HOLLOW = 2, SHADE = 3;

  /* ---------------------------------------------------------------- the layer and its ready-made light */
  var cv = D.createElement('canvas'), x2 = cv.getContext('2d'); if (!x2) return;
  cv.id = 'life'; cv.setAttribute('aria-hidden', 'true'); cv.style.pointerEvents = 'none'; ink.parentNode.insertBefore(cv, ink);
  var glow = function (a, tau) { return .8 * Math.exp(-a / tau) + .2 * Math.exp(-a / (tau * 3.6)); }, tail = null, band = null, soft = null, dot = null, dotD = 0, COLD = '#cfe4f5', WARM = '#f2f8ff';
  /** one unit long: the tail of a light from its head (0) to where it has gone (1), and a soft front; stretched over a line by the transform, so nothing is made in a frame */
  function ready() {
    soft = D.createElement('canvas'); soft.width = 128; soft.height = 32; var sg = soft.getContext('2d'), a1 = sg.createLinearGradient(0, 0, 128, 0), a2 = sg.createLinearGradient(0, 0, 0, 32), m; for (m = 0; m <= 16; m++) { var v = m / 16; a1.addColorStop(v, 'rgba(206,230,252,' + (glow(v * NEAR * FADE, 1) * (1 - v) * (1 + v)).toFixed(4) + ')'); var y = (v - .5) * 2; a2.addColorStop(v, 'rgba(0,0,0,' + (m % 16 ? Math.exp(-y * y * 4.5) : 0).toFixed(4) + ')'); } sg.fillStyle = a1; sg.fillRect(0, 0, 128, 32); sg.globalCompositeOperation = 'destination-in'; sg.fillStyle = a2; sg.fillRect(0, 0, 128, 32);      // the breath beside a tail, with soft edges
    tail = x2.createLinearGradient(0, 0, 1, 0); for (var i = 0; i <= 24; i++) { var u = i / 24, k = glow(u * FADE, 1) * (1 - u * u * u); tail.addColorStop(u, 'rgba(' + Math.round(244 - 36 * u) + ',' + Math.round(250 - 18 * u) + ',255,' + k.toFixed(4) + ')'); }
    band = x2.createLinearGradient(-1, 0, 1, 0); for (i = -12; i <= 12; i++) { var g = Math.exp(-i * i / 144 * 5); band.addColorStop((i + 12) / 24, 'rgba(206,228,246,' + (i === -12 || i === 12 ? 0 : g).toFixed(4) + ')'); }
  }
  /** the head of a light: a hard bright point with a breath round it, drawn once */
  function heads(d) { if (dot && dotD === d) return; dotD = d; dot = D.createElement('canvas'); var r = Math.round(14 * d), g = dot.getContext('2d'), q; dot.width = dot.height = r * 2; q = g.createRadialGradient(r, r, 0, r, r, r); [[0, 255, 255, 1], [.075, 252, 255, 1], [.125, 236, 255, .62], [.2, 214, 250, .34], [.34, 196, 246, .17], [.55, 184, 242, .066], [.78, 176, 240, .018], [1, 170, 240, 0]].forEach(function (c) { q.addColorStop(c[0], 'rgba(' + c[1] + ',' + Math.round((c[1] + c[2]) / 2) + ',' + c[2] + ',' + c[3] + ')'); }); g.fillStyle = q; g.fillRect(0, 0, r * 2, r * 2); }

  /* ---------------------------------------------------------------- the lists of this frame */
  var A = new Float32Array(CAP * N), n = 0, GA = new Float32Array(200 * 5), gn = 0, DU = new Float32Array(160 * 4), dn = 0, cut = { far: 0, mid: 0, near: 0 }, star = { on: false, x: 0, y: 0 }, startAt = 0, way = 1, dim = 1, roomL = 0, roomR = 1, oy = 0;      // oy: how far down the page this layer starts, device px
  var hash = function (x) { var s = Math.sin(x * 12.9898 + 4.1) * 43758.5453; return s - Math.floor(s); };
  /** one piece of light: from a to b in device px; s0, s1 = its share of the way; every P seconds, from second t0 on, run = seconds for the whole way, tau = how long it glows after.
      o: ease, head (size of the bright point), on / per (the dots of the line under it), bump (a spark that only lives round this share of the way), sweep (its answer to the front), way (belongs to the journey), glow (how far its light reaches beside the line, px) */
  var NONE = {};
  function put(kind, x0, y0, x1, y1, s0, s1, w, gain, P, t0, run, tau, o) {
    if (n >= CAP) return; var i = n++ * N; o = o || NONE; A[i] = x0; A[i + 1] = y0 - oy; A[i + 2] = x1; A[i + 3] = y1 - oy; A[i + 4] = s0; A[i + 5] = s1; A[i + 6] = w; A[i + 7] = gain; A[i + 8] = P; A[i + 9] = t0; A[i + 10] = run; A[i + 11] = tau;
    A[i + 12] = o.ease || 0; A[i + 13] = o.head || 0; A[i + 14] = o.on || 0; A[i + 15] = o.per || 0; A[i + 16] = o.bump == null ? -1 : o.bump; A[i + 17] = o.sweep || 0; A[i + 18] = kind; A[i + 19] = o.way ? 1 : 0; A[i + 20] = S.wa; A[i + 21] = S.wb; A[i + 22] = o.glow || 0;
  }
  /* the desk's own sum (desk.js, CAM and LV): one line of its lists as it lies on the glass */
  var S = { ax: 0, ay: 0, bx: 0, by: 0, w: 1, on: 0, per: 0, ok: false, len: 0, wa: 0, wb: 0, wy: 0 }, EX = 0, EY = 0;
  function world(a, i, j, z, mode) { var C = K.cam; EX = C.x[1] + (a[i] - C.x[2]) * C.x[0] + a[i + 1]; var v = a[i + 2]; EY = mode === 0 ? C.y[1] - (v - C.y[2]) * C.y[0] : mode === 1 ? C.pane[1] + v : mode === 2 ? C.trk[0] - v * C.trk[1] : C.trk[2] - v * C.trk[3]; }
  function seg(L, k) {
    var C = K.cam, a = L.a, i = k * 22, f = a[i + 11], ma = f % 4, mb = Math.floor(f / 4) % 4, fl = Math.floor(f / 16), wide = Math.floor(fl / 2) % 2, free = Math.floor(fl / 4) % 2, z0 = a[i + 8], z1 = a[i + 9], w = a[i + 10], o, ax, ay, bx, by, q;
    S.ok = false; world(a, i, 0, z0, ma); ax = EX; ay = EY; world(a, i + 4, 0, z1, mb); bx = EX; by = EY; var vert = Math.abs(ax - bx) < .01, hori = Math.abs(ay + a[i + 3] - by - a[i + 7]) < .01, P = C.pane;
    if (!free) { if (vert) { if (ax < P[0] - .5 || ax > P[2] + .5) return S; } else if (hori) { if (Math.max(ax, bx) < P[0] || Math.min(ax, bx) > P[2]) return S; ax = Math.min(P[2], Math.max(P[0], ax)); bx = Math.min(P[2], Math.max(P[0], bx)); }
      if (ma === 0 && mb === 0 && (Math.max(ay, by) < P[1] || Math.min(ay, by) > P[3])) return S; if (ma === 0) ay = Math.min(P[3], Math.max(P[1], ay)); if (mb === 0) by = Math.min(P[3], Math.max(P[1], by)); }
    if (C.snap && vert && hori && z0 !== z1) return S;
    if (z0 > .5 && ma === 0) ay = K.nearY(ay); if (z1 > .5 && mb === 0) by = K.nearY(by); ay += a[i + 3]; by += a[i + 7]; var flat = Math.hypot(bx - ax, by - ay); S.wa = ax; S.wb = bx; S.wy = ay;      // where it stands before the camera looks at it
    o = K.proj(ax, ay, z0); S.ax = o[0]; S.ay = o[1]; q = o[2]; o = K.proj(bx, by, z1); S.bx = o[0]; S.by = o[1]; S.w = w;
    if (C.snap) { if (vert) { S.ax = S.bx = Math.floor(S.ax - w * .5 + .5) + w * .5; } else if (hori) { S.ay = S.by = Math.floor(S.ay - w * .5 + .5) + w * .5; } }
    else if (wide) { var hx = vert ? .5 * w : 0, hy = vert ? 0 : .5 * w, e; e = K.proj(ax + hx, ay + hy, z0); var ex = e[0], ey = e[1]; e = K.proj(ax - hx, ay - hy, z0); ex -= e[0]; ey -= e[1]; var dx = S.bx - S.ax, dy = S.by - S.ay, l = Math.hypot(dx, dy); S.w = l > .01 ? Math.max(.6, Math.abs(ex * dy - ey * dx) / l) : w * q; }
    S.len = Math.hypot(S.bx - S.ax, S.by - S.ay); S.on = a[i + 20]; S.per = a[i + 21]; if (!C.snap && S.per > 0) { q = S.len / Math.max(1, flat); S.on *= q; S.per *= q; } S.ok = true; return S;
  }
  var tmp = new Float32Array(22), one = { a: tmp };
  /** a line of our own in the desk's measures: it lies exactly where the desk draws a mark with the same numbers */
  function own(s0, o0, v0, p0, m0, z0, s1, o1, v1, p1, m1, z1, w, fl) { tmp[0] = s0; tmp[1] = o0; tmp[2] = v0; tmp[3] = p0; tmp[4] = s1; tmp[5] = o1; tmp[6] = v1; tmp[7] = p1; tmp[8] = z0; tmp[9] = z1; tmp[10] = w; tmp[11] = m0 + 4 * m1 + (fl || 0) * 16; tmp[20] = tmp[21] = 0; return seg(one, 0); }
  /** what stands in front of the far lines (the black behind the newest candle and behind its reading) stands in front of their light too */
  function black(L, to) { for (var i = 0; i < to; i++) { var o = i * 22, a = L.a; if (a[o + 12] === 0 && a[o + 13] === 0 && a[o + 14] === 0 && a[o + 15] > .5 && a[o + 10] > 4) { seg(L, i); if (S.ok) put(SHADE, S.ax, S.ay, S.bx, S.by, 0, 0, S.w, Math.min(1, a[o + 15]), 1, 0, 1, 1); } } }

  function build() {
    var d = V.dpr, C = K.cam, L = V.L, st = V.S, B = V.bars, N9 = V.n, a, i, j, o, s, x, y, h; n = gn = dn = 0; star.on = false; if (!L || !st || !N9) return;
    dim = K.stale ? .45 : 1; var t0 = V.D.t0, base = Math.round(V.D.lo / 100) * 100, slot = function (b) { return (b.t - t0) / 300 + .5; }, Yof = function (v) { return C.y[1] - (v - C.y[2]) * C.y[0]; }, hair = Math.max(1, Math.round(d / 2));      // base: as desk.js dayOf(), prices in the lists are counted from here
    var lastS = st.form ? Math.min(slot(B[N9 - 1]) + 1.6, slot(st.form)) : slot(B[N9 - 1]), last = st.last - base, yLast = K.proj(L.spine * d, Yof(last), 0)[1];

    /* -- far: the grid, the scale, the levels */
    for (i = 0; i < K.grid.n; i++) { a = K.grid.a; o = i * 22; seg(K.grid, i); if (!S.ok || S.len < 1) continue; var m = a[o + 11] % 4; h = hash((m === 0 ? a[o + 2] * .37 : a[o] * 7.3) + m * 31); var z9 = a[o + 8];
      if (S.len > 46 * d) { var flip = m === 1 && h > .5; put(LINE, flip ? S.bx : S.ax, flip ? S.by : S.ay, flip ? S.ax : S.bx, flip ? S.ay : S.by, 0, 1, 1, .8, 12 + 15 * h, 40 * h, S.len / d / (130 + 80 * h), .26, { head: .5, bump: .3 + .5 * hash(h * 91), sweep: m === 0 ? C.snap ? .5 : 0 : .34 });      // a spark now and then, each line in its own time
        if (m === 0 && !C.snap) for (var wa = S.wa, wb = S.wb, wy = S.wy, e0 = K.proj(wa, wy, z9), x8 = e0[0], y8 = e0[1], k9 = 1; k9 <= 8; k9++) { e0 = K.proj(wa + (wb - wa) * k9 / 8, wy, z9); S.wa = wa + (wb - wa) * (k9 - 1) / 8; S.wb = wa + (wb - wa) * k9 / 8; put(LINE, x8, y8, e0[0], e0[1], 0, 1, 1, 0, 9, 0, 1, 1, { sweep: .5 }); x8 = e0[0]; y8 = e0[1]; } }      // a line that runs away from him, in eight parts: so the front stands on every line at the same place of the room
      else if (m === 0) { var away = Math.abs(S.ay - yLast) / d; put(FLASH, S.ax, S.ay, S.bx, S.by, 0, 0, 1, 1 * Math.exp(-away / 150), BEAT, RUN + .8 + away / 190, 0, .7, { sweep: .6, way: 1 }); }                          // the scale answers when the light arrives, from the price outwards
      else put(FLASH, S.ax, S.ay, S.bx, S.by, 0, 0, 1, 0, 9, 0, 1, 1, { sweep: .7 }); }
    var LK = build.lk || (build.lk = []), L0 = build.l0 || (build.l0 = []), L1 = build.l1 || (build.l1 = []); LK.length = L0.length = L1.length = 0;      // every level: from where to where it is drawn (a line that is cut for its own name keeps one light)
    for (var go = 0; go < 2; go++) for (var r = 0; r < 2; r++) for (var R = r ? K.mine : K.day, i2 = 0; i2 < R.n; i2++) { a = R.a; o = i2 * 22; if (a[o + 11] % 16 !== 0 || a[o + 2] !== a[o + 6] || a[o + 12] > a[o + 14] + .01) continue; seg(R, i2); if (!S.ok || S.len < 6 * d) continue;      // flat lines only; the red of a stop stays red
      var who = LK.indexOf(a[o + 2] * 2 + r), xa = Math.max(-20, Math.min(S.ax, S.bx) / d), xb = Math.min(V.W + 20, Math.max(S.ax, S.bx) / d); if (!go) { if (who < 0) { LK.push(a[o + 2] * 2 + r); L0.push(xa); L1.push(xb); } else { L0[who] = Math.min(L0[who], xa); L1[who] = Math.max(L1[who], xb); } continue; }
      h = hash(a[o + 2] * .731); var long = Math.max(30, L1[who] - L0[who]), took = Math.max(1.5, long / (V.W < 700 ? 88 + 34 * h : 130 + 60 * h)); put(LINE, S.ax, S.ay, S.bx, S.by, (S.ax / d - L0[who]) / long, (S.bx / d - L0[who]) / long, 1, 1, took + .8 + 1.1 * h, 50 * h, took, .5, { head: .8, on: S.on, per: S.per, sweep: S.per ? 0 : .3, glow: S.per ? 0 : 4 }); }      // the next light starts soon after the last one has gone, every level in its own time
    for (i = 0; i < K.fan.n; i++) { seg(K.fan, i); if (!S.ok) continue; var from = K.proj(L.spine * d, C.y[1], 0)[0] / d, far = Math.max(60, L.read ? L.read.x - L.spine : 200); put(LINE, S.ax, S.ay, S.bx, S.by, (S.ax / d - from) / far * .8, (S.bx / d - from) / far * .8, 1, 1, BEAT, RUN + .25, 1.1, .6, { head: .8, way: 1, glow: 4 }); }
    black(K.mid, Math.min(1, K.mid.n)); cut.far = n;

    /* -- the closes: the one journey. Its way is measured in time and in points, so a fall takes the light longer than a pause, but it never stands. Above or under the pane the desk shows nothing, so neither does the light */
    var PX = build.px || (build.px = []), PY = build.py || (build.py = []), LN = build.ln || (build.ln = []), IX = build.ix || (build.ix = []), OK = build.ok || (build.ok = []); PX.length = PY.length = LN.length = IX.length = OK.length = 0; var top = C.pane[1], low = C.pane[3], b;
    for (i = Math.max(0, N9 - 420); i <= N9; i++) { if (i === N9 && !st.form) break; b = i < N9 ? B[i] : st.form; var sl = i < N9 ? slot(b) : lastS, c = (i < N9 ? i === N9 - 1 && !st.form ? st.last : b.c : st.last) - base; x = C.x[1] + (sl - C.x[2]) * C.x[0]; if (x > C.pane[2]) break; y = Yof(c); s = K.proj(x, y, 0); var inside = y >= top && y <= low;
      if (s[0] < -24 * d || !PX.length && !inside) { PX.length = PY.length = LN.length = IX.length = OK.length = 0; if (!inside) continue; } j = PX.length; PX.push(s[0]); PY.push(s[1]); IX.push(i); OK.push(inside); LN.push(j ? LN[j - 1] + (inside || OK[j - 1] ? Math.hypot(PX[j] - PX[j - 1], .45 * (PY[j] - PY[j - 1])) : .2 * d) : 0); }
    var cnt = PX.length, all = Math.max(1, LN[cnt - 1] || 1), G = K.size, bw = body(d, C, L), J = { ease: -.22, head: 1, way: 1, glow: 5 }, F = { ease: -.22, way: 1 }, FV = { ease: -.22, way: 1, sweep: .8 };      // no breath beside the candles themselves: a hollow one has to stay hollow
    for (j = 0; j < cnt; j++) { var g = LN[j] / all, rise = .4 + .6 * Math.min(1, g * 5);      // each candle lights up as the light goes through it, and lets it go again; its mark in the row on top with it
      i = IX[j]; if (i < N9 - (st.form ? 0 : 1)) { b = B[i]; var s2 = slot(b), up = b.c >= b.o; own(s2, 0, b.h - base + .125, 0, 0, 0, s2, 0, b.l - base - .125, 0, 0, 0, 1, 0); if (S.ok) put(FLASH, S.ax, S.ay, S.bx, S.by, g, g, 1, rise, BEAT, 0, RUN, .62, F);
        own(s2, 0, Math.max(b.o, b.c) + .125 - base, 0, 0, 0, s2, 0, Math.min(b.o, b.c) - .125 - base, 0, 0, 0, bw, 2); if (S.ok) put(bw > 2 && !up ? HOLLOW : FLASH, S.ax, S.ay, S.bx, S.by, g, g, S.w, rise, BEAT, 0, RUN, .62, F);
        if (G && G[i] && G[i].size) { own(s2, 0, 0, 0, 3, 0, s2, 0, G[i].size, 0, 3, 0, 1, 0); if (S.ok) put(FLASH, S.ax, S.ay, S.bx, S.by, g, g, 1, rise, BEAT, 0, RUN, .6, FV); } } }
    for (j = 1; j < cnt; j++) if (OK[j] && OK[j - 1]) put(LINE, PX[j - 1], PY[j - 1], PX[j], PY[j], LN[j - 1] / all, LN[j] / all, d < 1.5 ? 1.5 : 1.3 * hair, .5 + .5 * Math.min(1, LN[j] / all * 5), BEAT, 0, RUN, .46, J);
    if (cnt && OK[cnt - 1]) { star.on = true; star.x = PX[cnt - 1]; star.y = PY[cnt - 1] - oy; }

    /* -- the newest candle: up its wick, round its body, up again; the thread over and under it; the dotted line to the scale */
    a = K.mid.a; if (K.mid.n > 4) { var c9 = st.form || B[V.opened], s9 = st.form ? lastS : a[22], hi9 = c9.h - base, lo9 = c9.l - base, o1 = Math.max(c9.o, c9.c) + .125 - base, o2 = Math.min(c9.o, c9.c) - .125 - base, bR = st.form ? bw : bw > 2 && C.x[0] >= bw + 5 ? bw + 2 : bw, e9 = bR > 2 ? (bR - 1) / 2 : 0, tot = Math.max(1, hi9 - lo9), U = { head: 1, glow: 4 }, UB = { head: 1 };      // beside the body no breath: hollow stays hollow
     
      var lit = function (oo, va, vb, u9) { own(s9, oo, va, 0, 0, 0, s9, oo, vb, 0, 0, 0, 1, 4); if (S.ok) put(LINE, S.ax, S.ay, S.bx, S.by, (va - lo9) / tot, (vb - lo9) / tot, 1.3 * hair, 1, 3.7, 1.1, 2.4, .8, u9 || U); };
      lit(0, lo9, o2); if (e9) { lit(-e9, o2, o1, UB); lit(e9, o2, o1, UB); } else lit(0, o2, o1); lit(0, o1, hi9);
      for (i = 3; i <= 4; i++) { seg(K.mid, i); if (S.ok) put(LINE, i === 3 ? S.ax : S.bx, i === 3 ? S.ay : S.by, i === 3 ? S.bx : S.ax, i === 3 ? S.by : S.ay, 0, 1, 1, 1, i === 3 ? 4.3 : 5.1, i === 3 ? 3 : 1.5, S.len / d / 130, .5, { head: .9, glow: 4 }); }
      for (i = 5; i < K.mid.n; i++) { o = i * 22; if (a[o + 11] % 16 !== 0 || a[o + 2] !== a[o + 6] || !a[o + 20]) continue; seg(K.mid, i); if (S.ok && S.len > 12 * d) put(LINE, S.ax, S.ay, S.bx, S.by, 0, 1, 1.3 * hair, 1, BEAT, RUN, .9, .8, { head: .9, on: S.on, per: S.per, way: 1 }); } }
    black(K.near, K.near.n); cut.mid = n;

    /* -- near: the frame round the candle; on the wide desk the large candle beside it, its rungs and the two lines to its high and low */
    a = K.near.a; if (K.near.n >= 8 && a[8] === 1 && a[11] === 64) { for (i = 0; i < 4; i++) { var e = FRAME[i]; seg(K.near, e[0]); if (S.ok) put(LINE, e[1] ? S.bx : S.ax, e[1] ? S.by : S.ay, e[1] ? S.ax : S.bx, e[1] ? S.ay : S.by, e[2], e[3], 1.3 * hair, 1, 3.9, 3.4, 3.1, .85, { head: 1, glow: 4.5 }); }
      for (i = 8; i < 12 && !C.snap; i++) { seg(K.near, i); if (S.ok) put(LINE, S.bx, S.by, S.ax, S.ay, 0, 1, 1, .8, 3.9, i < 10 ? 4.35 : 3.1, .3, .7); } }
    if (L.read) { var right = function (q) { return q * d - C.x[1] + .5; }, same = function (p, q) { return Math.abs(p - q) < .06; }, xR = right(L.read.x), xm = right(L.read.x + 14), y0 = 1e9, y1 = -1e9, hw = 3.5 * d; for (i = 0; i < K.near.n; i++) { o = i * 22; if (same(a[o + 1], xm) && same(a[o + 5], xm) && a[o + 10] === 1) { y0 = Math.min(y0, a[o + 2]); y1 = Math.max(y1, a[o + 6]); } }
      if (y1 > y0) for (i = 0; i < K.near.n; i++) { o = i * 22; if (a[o + 11] !== 69) continue; var p0 = a[o + 1], p1 = a[o + 5], v0 = a[o + 2], v1 = a[o + 6], tall = y1 - y0;
        if (same(p0, p1) && (same(p0, xm) || same(Math.abs(p0 - xm), hw)) && a[o + 10] === 1) { seg(K.near, i); if (S.ok) put(LINE, S.bx, S.by, S.ax, S.ay, (y1 - v1) / tall, (y1 - v0) / tall, 1.3 * hair, 1, BEAT, RUN + 1.25 - BEAT, 2.1, .95, { head: 1, glow: 5 }); }
        else if (v0 === v1 && same(p0, xm - hw) && same(p1, xm + hw)) { seg(K.near, i); if (S.ok) put(FLASH, S.ax, S.ay, S.bx, S.by, (y1 - v0) / tall, (y1 - v0) / tall, 1, 1, BEAT, RUN + 1.25 - BEAT, 2.1, 1); }
        else if (v0 === v1 && same(p0, xR) && p1 - p0 > 60 * d) { seg(K.near, i); if (S.ok) put(LINE, S.ax, S.ay, S.bx, S.by, 0, 1, 1, 1, BEAT, RUN + 1.2, 1.5, .7, { head: .9, way: 1, glow: 4 }); }
        else if (same(p0, xR) && same(p1, xR)) { seg(K.near, i); if (S.ok && S.len > 20 * d) put(LINE, S.ax, S.ay, S.bx, S.by, 0, 1, 1, 1, 4.7, 2, S.len / d / 190, .6, { head: .9, glow: 4 }); } } }
    cut.near = n;

    /* -- the words' places: dark, with a soft edge. The words of the page stand outside this layer, only beside the chart of a phone held sideways they do not */
    for (i = 0; i < K.tags.length && gn < 180; i++) { s = K.tags[i]; dark(s[0], s[1], s[2], s[3], 3 * d); } if (L.kind === 'side') for (i = 0; L.hud && i < L.hud.length; i++) { s = L.hud[i]; dark(s[0] * d, s[1] * d, s[2] * d, s[3] * d, 5 * d); }

    /* -- the front of light passes through the room from where the glass begins (at the wall at the back) to just past the scale */
    roomR = C.pane[2] + 60 * d; var a9 = C.pane[2] - 6 * V.W * d, b9 = roomR; for (i = 0; i < 14; i++) { x = (a9 + b9) / 2; if (K.proj(x, (C.pane[1] + C.pane[3]) / 2, -1)[0] < 0) a9 = x; else b9 = x; } roomL = b9;

    /* -- dust: fixed places in the room behind and in front of the candles, so it turns with the picture */
    var many = L.read ? 110 : 64, left = L.read ? 620 : 300; for (i = 0; i < many; i++) { var z = -1 + 1.7 * hash(i + .5); s = K.proj((L.spine + 70 - (left + 70) * hash(i * 3.1)) * d, C.pane[1] + (C.pane[3] - C.pane[1]) * hash(i * 5.7 + 2), z); DU[dn * 4] = s[0]; DU[dn * 4 + 1] = s[1] - oy; DU[dn * 4 + 2] = (z + 1) / 1.7; DU[dn++ * 4 + 3] = i + 1; }
  }
  var FRAME = [[0, 1, 0, .34], [6, 0, .34, .5], [3, 0, .5, .84], [7, 1, .84, 1]];      // the four sides in the desk's list: which line, backwards or not, its share of the way round
  function dark(x0, y0, x1, y1, soft) { var i = gn++ * 5; GA[i] = x0 - 1; GA[i + 1] = y0 - oy - 1; GA[i + 2] = x1 - x0 + 2; GA[i + 3] = y1 - y0 + 2; GA[i + 4] = soft; }
  /** how wide a body is there (desk.js bodyPx) */
  function body(d, C, L) { var p = C.x[0], b = Math.round(Math.min(4 * d, Math.max(1, L.body * p / L.pitch))); b = Math.min(b, Math.max(1, Math.floor(p - Math.max(1, d > 1 ? 2 : 1)))); return b % 2 ? b : Math.max(1, b - 1); }

  /* ---------------------------------------------------------------- one frame of light */
  function strokes(from, to, T, front) {
    var g = x2, d = V.dpr, half = dot.width / 2, wide = .21 * (roomR - roomL); for (var k = from; k < to; k++) {
      var i = k * N, kind = A[i + 18], ax = A[i], ay = A[i + 1], bx = A[i + 2], by = A[i + 3], w = A[i + 6], sw = A[i + 17], lit = sw && front > -1e8 && Math.min(A[i + 20], A[i + 21]) < front + wide && Math.max(A[i + 20], A[i + 21]) > front - wide, q, lap, al;
      var gain = A[i + 7] * dim * (A[i + 19] ? way : 1), P = A[i + 8], tau = A[i + 11], run = A[i + 10], ease = A[i + 12], s0 = A[i + 4], s1 = A[i + 5], full = tau * FADE; if (kind !== SHADE) { var ta = run * (s0 * (1 - ease) + ease * s0 * s0), tb = s1 === s0 ? ta : run * (s1 * (1 - ease) + ease * s1 * s1), first = Math.min(ta, tb); lap = Math.max(ta, tb); q = (T - A[i + 9]) % P; if (q < 0) q += P; while (q <= first) q += P; if (!lit && (gain < .02 || q - lap >= full)) continue; }      // most lines are dark at any moment: nothing more is reckoned for them
      var ex = bx - ax, ey = by - ay, len = Math.sqrt(ex * ex + ey * ey); if (len < .01) continue; var ux = ex / len, uy = ey / len;
      if (kind === SHADE) { g.globalCompositeOperation = 'destination-out'; g.globalAlpha = A[i + 7]; g.setTransform(ux, uy, -uy, ux, ax, ay); g.fillStyle = '#000'; g.fillRect(-1, -w / 2, len + 2, w); g.globalCompositeOperation = 'source-over'; continue; }
      if (lit) {      // the front of light: where it stands on this line, in its own widths
        var c0 = (A[i + 20] - front) / wide, c1 = (A[i + 21] - front) / wide, dc = c1 - c0; g.globalAlpha = sw * dim; if (Math.abs(dc) < .04) { g.globalAlpha *= Math.exp(-c0 * c0 * 5); g.fillStyle = COLD; g.setTransform(ux, uy, -uy, ux, ax, ay); g.fillRect(0, -w / 2, len, w); } else { g.fillStyle = band; g.setTransform(ex / dc, ey / dc, -uy, ux, ax - ex * c0 / dc, ay - ey * c0 / dc); var lo = Math.max(-1, Math.min(c0, c1)), hi = Math.min(1, Math.max(c0, c1)); g.fillRect(lo, -w / 2, hi - lo, w); } }
      if (gain < .02) continue; var side = A[i + 22] * d;
      for (; q - lap < full; q += P) { var ga = q - ta, gb = q - tb, mn = Math.min(ga, gb), mx = Math.max(ga, gb);      // ga, gb: how long ago the light was at either end
        if (kind !== LINE) { al = gain * glow(ga, tau) * Math.min(1, ga / .05); if (al < .06) continue; g.globalAlpha = Math.min(1, al); g.fillStyle = ga < .5 ? WARM : COLD; g.setTransform(ux, uy, -uy, ux, ax, ay); if (kind === FLASH) g.fillRect(0, -w / 2, len, w); else { var t = Math.max(.75, w * .22); g.fillRect(0, -w / 2, len, t); g.fillRect(0, w / 2 - t, len, t); g.fillRect(0, -w / 2, 1, w); g.fillRect(len - 1, -w / 2, 1, w); } continue; }
        var dg = ga - gb, hx = ax + ex * ga / dg, hy = ay + ey * ga / dg, here = mn <= 0 && mx >= 0, sh = s0 + (s1 - s0) * ga / dg, bump = A[i + 16]; if (Math.abs(dg) < 1e-5) continue; if (bump >= 0) { var cc = (sh - bump) / .2; gain = A[i + 7] * dim * Math.exp(-cc * cc); if (gain < .02) continue; }
        var per = A[i + 15]; if (per > 0) {      // dots: the same dots as the line under it, each as bright as its moment
          var on = A[i + 14], e0 = Math.max(0, Math.min((ga - Math.max(0, mn)) / dg, (ga - Math.min(full, mx)) / dg)) * len, e1 = Math.min(1, Math.max((ga - Math.max(0, mn)) / dg, (ga - Math.min(full, mx)) / dg)) * len; g.fillStyle = WARM; g.setTransform(ux, uy, -uy, ux, ax, ay); for (var j = Math.floor(e0 / per); j * per < e1; j++) { var at = ga - dg * (j * per + on / 2) / len; if (at < 0 || at > full) continue; al = gain * glow(at, tau); if (al < .03) continue; g.globalAlpha = Math.min(1, al); g.fillRect(j * per, -w / 2, Math.min(on, len - j * per), w); } }
        else { g.globalAlpha = Math.min(1, gain); g.fillStyle = tail; var l0 = Math.max(0, mn / full), l1 = Math.min(1, mx / full); g.setTransform(-ex * full / dg, -ey * full / dg, -uy, ux, hx, hy); g.fillRect(l0, -w / 2, l1 - l0, w); l1 = Math.min(l1, NEAR); if (side && l1 - l0 > .004) { g.globalAlpha *= .3; g.drawImage(soft, l0 / NEAR * 128, 0, (l1 - l0) / NEAR * 128, 32, l0, -side, l1 - l0, 2 * side); } }      // its breath only where the tail is still bright: further back nobody sees it, and it costs
        var hd = A[i + 13]; if (hd && here) { g.globalAlpha = Math.min(1, gain * (hd >= 1 ? 1 : .95)); var hs = half * (.45 + .55 * hd); g.setTransform(1, 0, 0, 1, hx, hy); g.drawImage(dot, -hs, -hs, hs * 2, hs * 2); } } }
  }
  function render(now) {
    var T = (now - startAt) / 1000, d = V.dpr, g = x2, i; g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, cv.width, cv.height); if (!n) return; if (!tail) ready(); heads(d);
    g.fillStyle = COLD; for (i = 0; i < dn; i++) { var sd = DU[i * 4 + 3], z = DU[i * 4 + 2], h1 = hash(sd + .3), life = 7 + 8 * h1, c = T / life + hash(sd), k = Math.floor(c), u = c - k, al = Math.sin(Math.PI * u), sz = (.6 + .75 * z * hash(sd + .2)) * d; al *= al * (.2 + .58 * z * hash(sd + k)) * dim; if (al < .03) continue;      // a grain lives some seconds, drifts a few pixels and comes back somewhere else
      g.globalAlpha = al; g.fillRect(DU[i * 4] + ((hash(sd + k * 1.7) - .5) * 130 + (1.6 + 2.6 * h1) * (u - .5) * life * (.6 + z)) * d, DU[i * 4 + 1] + ((hash(sd + k * 2.9) - .5) * 130 - (1 + 2.2 * hash(sd + .9)) * (u - .5) * life * (.6 + z)) * d, sz, sz); }
    var f = (T + 9) % SWEEP, front = f < CROSS ? roomL + (-.12 + 1.24 * f / CROSS) * (roomR - roomL) : -1e9; strokes(0, cut.far, T, front); strokes(cut.far, cut.mid, T, front);
    if (star.on && way > .02) {      // the light has arrived: it stands at the last price and slowly lets go
      var s = (T - RUN) % BEAT; if (s < 0) s += BEAT; var lit = Math.exp(-s / 1.4) * (1 - Math.exp(-s / .1)), a = (.30 + .70 * lit) * way * dim, r = dot.width / 2 * (1 + .25 * lit), e = (7 + 22 * lit) * d; g.globalAlpha = a; g.setTransform(1, 0, 0, 1, star.x, star.y); g.drawImage(dot, -r, -r, r * 2, r * 2);
      g.fillStyle = band; g.globalAlpha = a * .8; g.setTransform(e, 0, 0, 1, star.x, star.y); g.fillRect(-1, -d / 4, 2, d / 2); g.globalAlpha = a * .5; g.setTransform(0, e * .55, 1, 0, star.x, star.y); g.fillRect(-1, -d / 4, 2, d / 2); }
    strokes(cut.mid, cut.near, T, -1e9);
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'destination-out'; g.fillStyle = '#000'; for (i = 0; i < gn; i++) { var o = i * 5, m = GA[o + 4]; g.globalAlpha = .38; g.fillRect(GA[o] - m, GA[o + 1] - m, GA[o + 2] + 2 * m, GA[o + 3] + 2 * m); g.fillRect(GA[o] - m * .55, GA[o + 1] - m * .55, GA[o + 2] + m * 1.1, GA[o + 3] + m * 1.1); g.globalAlpha = 1; g.fillRect(GA[o], GA[o + 1], GA[o + 2], GA[o + 3]); }
    g.globalCompositeOperation = 'source-over';
  }

  /* ---------------------------------------------------------------- the same journey, small, on the day's line. Its own canvas over #line lets every finger through */
  var mini = null, mx = null, cols = null, colN = 0, mKey = '', seen = [0, 0];
  function small() {
    if (!line || !V.S || !V.D) return; if (!mini) { mini = D.createElement('canvas'); mini.id = 'lineLife'; mini.setAttribute('aria-hidden', 'true'); mini.style.pointerEvents = 'none'; line.parentNode.insertBefore(mini, line.nextSibling); mx = mini.getContext('2d'); }
    var st = V.S, d = V.dpr, w = line.width, h = line.height, M = V.D.fairLine ? st.form ? st.closed.concat(st.form) : st.closed : st.minutes, key = w + ':' + h + ':' + V.id + ':' + M.length + ':' + Math.round(st.T / 20) + ':' + st.last; if (key === mKey) return; mKey = key;
    if (mini.width !== w || mini.height !== h) { mini.width = w; mini.height = h; } mini.style.left = line.style.left; mini.style.top = line.style.top; mini.style.width = line.style.width; mini.style.height = line.style.height;
    var t0 = V.D.t0, end = V.D.tEnd || V.D.t1, i8 = 8 * d, r = st.range, ya = 9 * d, yb = h - 15 * d, X = function (t) { return i8 + (t - t0) / (end - t0) * (w - 1 - 2 * i8); }, Y = function (p) { return Math.round(yb - (p - r.lo) / Math.max(1, r.hi - r.lo) * (yb - ya)); };   // the sum of desk.js dayLine()
    if (!cols || cols.length < w * 2) cols = new Float32Array(w * 2 + 4); cols.fill(-1); colN = 0; var px = 0, py = 0, set = function (x, a, b) { if (x < 0 || x >= w) return; if (cols[x * 2] < 0) { cols[x * 2] = a; cols[x * 2 + 1] = b; } else { cols[x * 2] = Math.min(cols[x * 2], a); cols[x * 2 + 1] = Math.max(cols[x * 2 + 1], b); } colN = Math.max(colN, x); };
    for (var i = 0; i < M.length; i++) { var m = M[i], q = Math.floor(X(V.D.fairLine ? Math.min(m.t + 300, st.T) : m.t + 30)), y = Y(m.c); if (V.D.fairLine) { if (i && m.t - M[i - 1].t <= 900) for (var x = px; x < q; x++) set(x, py, py + 1); var lo = Math.min(Y(m.h), py || y, y); set(q, lo, lo + Math.max(1, Math.max(Y(m.l), py || y, y) - lo)); } else { var pc = i ? M[i - 1].c : m.o; set(q, Y(Math.max(m.h, pc)), Y(Math.min(m.l, pc)) + 1); } px = q; py = y; }
  }
  function trace(T) {
    if (!mx || !colN) return; var d = V.dpr, a = 8 * d, back = 64 * d, l; for (l = 0; l < 2; l++) if (seen[l]) { mx.clearRect(seen[l] - back - 6, 0, back + 10, mini.height); seen[l] = 0; } if (way < .05) return; mx.fillStyle = WARM;
    for (l = 0; l < 2; l++) { var t = T % BEAT + l * BEAT, u = t / RUN, head = u < 1 ? a + (colN - a) * (u * 1.22 - u * u * .22) : colN, past = u < 1 ? 0 : t - RUN, k0 = way * dim * (past ? Math.exp(-past * 2.6) : 1); if (past > 1.6) continue;
      for (var x = Math.max(a, Math.ceil(head - back)) | 0; x <= head; x++) { var y = cols[x * 2]; if (y < 0) continue; var k = 1 - (head - x) / back; k = k * (.4 + .6 * k) * k0; if (k < .02) continue; mx.globalAlpha = k; mx.fillRect(x, y, 1, cols[x * 2 + 1] - y); }
      seen[l] = Math.ceil(head) + 2; }
  }

  /* ---------------------------------------------------------------- the clock. It stops in the background and under an opening film, and goes on from where it was */
  var drawn = 0, shown = 0, raf = 0, rest = 0, turn = 0, every = 1, cost = 0, asked = 0, post = W.MessageChannel ? new MessageChannel() : null; startAt = performance.now() - (LAP - .6) * 1000;                     // the first journey starts half a second after he opens the page
  function fit() {      // only as large as the chart itself: what is not there costs nothing
    var d = V.dpr, L = V.L, w = gl0.width, y0 = Math.max(0, Math.floor((L.free[1] - 8) * d)), h = Math.max(2, Math.min(gl0.height, Math.ceil((L.free[3] + 8) * d)) - y0); oy = y0; if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; tail = null; } cv.style.top = y0 / d + 'px'; cv.style.width = V.W + 'px'; cv.style.height = h / d + 'px';
  }
  function film() { return D.documentElement.classList.contains('oly-intro-on'); }
  function tend(now) { var dt = Math.min(.05, (now - shown) / 1000), want = V.flying ? 0 : 1; way += (want - way) * Math.min(1, dt * (want ? 2.2 : 12)); shown = now; }      // while the time flies under his finger the journey steps back; what lies on a line stays on it
  W.DESK.plug({ draw: function () { if (D.hidden) return; var now = performance.now(); fit(); build(); small(); tend(now); render(now); trace((now - startAt) / 1000); drawn = now; } });
  /* a slow computer gets every second or third picture: now and then a note is sent right after drawing, and what it waited is what the page paid for that picture */
  if (post) post.port1.onmessage = function () { cost += (performance.now() - asked - cost) * .25; asked = 0; every = cost > 11 ? 3 : cost > 4.5 ? 2 : cost < 3 ? 1 : every; };
  function loop() { raf = requestAnimationFrame(loop); var now = performance.now(); if (now - drawn < 24 || !V.L || film() || ++turn % every) return; tend(now); render(now); trace((now - startAt) / 1000); if (post && !asked && turn % (every * 10) === 0) { asked = performance.now(); post.port2.postMessage(0); } }
  function wake() { if (D.hidden) { cancelAnimationFrame(raf); raf = 0; rest = performance.now(); } else if (!raf) { if (rest) startAt += performance.now() - rest; rest = 0; raf = requestAnimationFrame(loop); } }
  D.addEventListener('visibilitychange', wake); wake();
  W.__life = { at: function (s) { startAt = performance.now() - s * 1000; }, get n() { return n; }, star: star, get every() { return every; }, get cost() { return cost; } };            // for the checks
})();
