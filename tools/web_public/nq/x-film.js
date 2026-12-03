/* DASH v7 "OLYMPUS 3000" FILM lane (dash7-film 2026-12-03): the 2-second first-visit BOOT of the NQ deck (nq/v5.html), ported from the
 * Home's supercomputer opening (olympus/supercore.js, day-supercore). An OVERLAY over the real Command (which renders underneath):
 *   0.00-0.35  black; the core powers up (one violet pixel -> a gold-hearted plasma core)
 *   0.15-1.30  the world assembles: the camera pulls back down a hall of server racks; racks wake row by row, light rails race, data flows in
 *   1.00-1.60  the core flares; the DAY $ decodes in (scramble -> the value) above it, with its age: read from Command itself (#nqfCmd .xc-big,
 *              x-frame-cmd's Accounts model) or handed in by frame (play({ day, lvl, age })). No number yet = "—". Demo = DEMO. Never invented.
 *   1.45-2.00  a gold shockwave opens onto Command (the film masked away inside the ring), then 'nqx-film-end'
 * Canvas 2D only: the deck's ONE WebGL context belongs to x-gl.js (never a second one here).
 * API  NQX.film = { play(opts) / boot(opts) -> true if it plays, skip(), state() }  opts: { force, day, lvl ('ok'|'bad'|''), age, demo, onDone(state) }
 *      boot() calls onDone exactly once: at the end, or at once (async) when it does not play. The end runs NQX.design.scan on Command's first panels.
 *      <script defer src="x-film.js?v=1" data-auto></script> = play() as soon as the script runs (frame's one wiring line).
 * Plays only on the first visit of the New York day (localStorage 'nqx.film.day', try/catch) unless ?film=1 / opts.force; never with
 * ?film=0, prefers-reduced-motion, NQX.motion.low() (Low / battery saver / weak phone), Save-Data, or automation (navigator.webdriver)
 * unless ?film=1. A tap anywhere / Esc / Enter / Space skips; a hidden tab, the deadline timer or any error ends it. Never throws.
 * Test hooks: window.__nqxFilm = { state, frames, ms, why, day, phase }; ?filmat=<s> holds the clock at one moment. ES5 (Safari 16).
 */
(function () {
  'use strict';
  var W = window, d = document, R = d.documentElement;
  W.NQX = W.NQX || {};
  if (W.NQX.film) return;
  var st = W.__nqxFilm = { state: 'idle', frames: 0, ms: 0, why: '', day: '', phase: '', err: '' };
  var me = d.currentScript;

  /* ------------------------------------------------------------------ helpers */
  var LEN = 2.0;
  var q = function () { return W.location.search || ''; };
  var now = function () { return W.performance && performance.now ? performance.now() : Date.now(); };
  var cl = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var ramp = function (t, a, b) { return cl((t - a) / (b - a)); };
  var ease = function (x) { x = cl(x); return 1 - Math.pow(1 - x, 3); };
  var inout = function (x) { x = cl(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  var sm = function (x) { x = cl(x); return x * x * (3 - 2 * x); };
  var seed = 7;
  var rnd = function () { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
  var VIOLET = [157, 89, 238], GOLD = [241, 193, 75], MINT = [119, 219, 137], RED = [255, 77, 106], WHITE = [246, 241, 255], LILAC = [201, 167, 255];
  var rgba = function (c, a) { return 'rgba(' + (c[0] | 0) + ',' + (c[1] | 0) + ',' + (c[2] | 0) + ',' + (a < 0 ? 0 : a > 1 ? 1 : a).toFixed(3) + ')'; };
  var MONO = '"JetBrains Mono", "Space Mono", ui-monospace, "SF Mono", Menlo, monospace', TITLE = '"Space Grotesk", -apple-system, system-ui, sans-serif';
  function ls(k, v) { try { if (v === undefined) return W.localStorage.getItem(k); W.localStorage.setItem(k, v); } catch (e) { /* private mode */ } return null; }
  function nyDay() { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date()); } catch (e) { return new Date().toDateString(); } }

  function whyNot(o) {
    var s = q(), forced = !!(o && o.force) || /[?&]film=1(&|$)/.test(s);
    if (/[?&]film=0(&|$)/.test(s) || ls('nqx.film') === 'off') return 'switched off';
    try { if (W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches) return 'reduced motion'; } catch (e) { /* */ }
    try { var M = W.NQX.motion; if ((M && typeof M.low === 'function' && M.low()) || ls('nqx.motion') === 'low') return 'low power'; } catch (e) { /* */ }
    try { if (navigator.connection && navigator.connection.saveData) return 'save data'; } catch (e) { /* */ }
    if (navigator.webdriver && !forced) return 'automation';
    if (!forced && ls('nqx.film.day') === nyDay()) return 'seen today';
    return '';
  }

  /* ------------------------------------------------------------------ the day $ (Command's own number; never invented) */
  var DAY = { text: null, lvl: '', age: '' }, given = null;
  function readDay() {
    if (given && given.day != null) { DAY.text = String(given.day); DAY.lvl = given.lvl || ''; DAY.age = given.demo ? 'DEMO' : String(given.age || ''); return; }
    try {
      var b = d.querySelector('#nqfCmd .xc-big') || d.querySelector('.nqf-day b');
      if (!b) return;
      var tx = (b.textContent || '').trim();
      if (!tx || tx === '-' || tx === '—' || !/\d/.test(tx)) { DAY.text = '—'; DAY.lvl = ''; return; }
      DAY.text = tx; DAY.lvl = /\bok\b/.test(b.className) ? 'ok' : /\bbad\b/.test(b.className) ? 'bad' : '';
      var a = d.querySelector('#nqfCmd .xc-age') || d.querySelector('.nqf-day small');
      DAY.age = a ? (a.textContent || '').trim() : '';
    } catch (e) { /* the film shows "—" */ }
  }
  var GLYPHS = '\u2588\u2593\u2592\u2591\u259a\u259e';   // block glyphs only: no frame ever shows a believable wrong $ (design / qa rule)
  function decode(text, k, t) {   // scramble -> the value, left to right
    var out = '', n = text.length, i, fixed = Math.floor(k * (n + 2));
    for (i = 0; i < n; i++) {
      var ch = text.charAt(i);
      if (i < fixed || ch === ' ') out += ch;
      else out += GLYPHS.charAt(Math.floor((Math.sin((i + 1) * 12.9898 + Math.floor(t * 30) * 78.233) * 43758.5453 % 1 + 1) % 1 * GLYPHS.length));
    }
    return out;
  }

  /* ------------------------------------------------------------------ the stage */
  var el = null, cv = null, c = null, raf = 0, killT = 0, t0 = 0, done = false, skipping = false, holdUp = false, HOLD = -1;
  var VW = 1, VH = 1, DPR = 1, F = 1, HY = 0, CX = 0, SPR = {}, racks = [], streams = [], slowN = 0, lastT = 0, quality = 1;
  function sprite(col, inner) {
    var n = 64, s = d.createElement('canvas'); s.width = s.height = n;
    var x = s.getContext('2d'), g = x.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
    g.addColorStop(0, rgba(inner || WHITE, 1)); g.addColorStop(0.18, rgba(col, 0.85)); g.addColorStop(0.5, rgba(col, 0.22)); g.addColorStop(1, rgba(col, 0));
    x.fillStyle = g; x.fillRect(0, 0, n, n); return s;
  }
  function build() {
    SPR.v = sprite(VIOLET, LILAC); SPR.g = sprite(GOLD, [255, 244, 214]); SPR.m = sprite(MINT, [225, 255, 232]); SPR.w = sprite([255, 236, 190]);
    racks = []; streams = []; seed = 7;
    for (var s = -1; s <= 1; s += 2) for (var z = -12; z <= 8; z += 1.15) {
      racks.push({ x: s * 1.15, z0: z, z1: z + 0.95, h: 2.05 + rnd() * 0.35, wake: 0.25 + Math.abs(z) * 0.035 + rnd() * 0.04, hue: rnd(), t: 0 });
      racks.push({ x: s * 2.9, z0: z - 0.3, z1: z + 0.75, h: 3.3 + rnd() * 1.5, wake: 0.35 + Math.abs(z) * 0.04, t: 1 });
    }
    for (var i = 0; i < Math.round(48 * quality); i++) { var r = racks[((rnd() * racks.length) | 0) & ~1]; streams.push({ r: r, ph: rnd(), sp: 0.9 + rnd() * 0.8, y: 0.4 + rnd() * 1.4, col: i % 5 === 0 ? 'g' : i % 3 === 0 ? 'm' : 'v' }); }
  }
  function fit() {
    VW = Math.max(1, W.innerWidth); VH = Math.max(1, W.innerHeight);
    DPR = Math.min(W.devicePixelRatio || 1, quality < 1 ? 1 : 1.5);
    cv.width = Math.round(VW * DPR); cv.height = Math.round(VH * DPR);
    F = Math.min(VW, VH * 0.62) * 0.95; HY = VH * 0.46; CX = VW / 2;
  }
  function cam(t) { var k = inout(ramp(t, 0.1, 1.35)); return { z: -2.4 - k * 10, y: 1.15 + k * 0.5 }; }
  function P(x, y, z, C) { var dz = z - C.z; if (dz < 0.22) return null; var k = F / dz; return [CX + x * k, HY - (y - C.y) * k, k]; }
  var CORE = [0, 1.45, 0];

  function drawHall(t, C, A) {
    var i, r, a, b, e, f, k, wk, n;
    var fp = P(0, 0, 9, C);
    if (fp) { var gr = c.createLinearGradient(0, fp[1], 0, VH); gr.addColorStop(0, rgba(VIOLET, 0)); gr.addColorStop(0.3, rgba(VIOLET, 0.1 * A)); gr.addColorStop(1, rgba([40, 16, 70], 0.5 * A)); c.fillStyle = gr; c.fillRect(0, fp[1], VW, VH - fp[1]); }
    var rails = [-0.92, -0.42, 0.42, 0.92], zn = C.z + 0.3;
    c.lineCap = 'round';
    for (i = 0; i < rails.length; i++) {
      a = P(rails[i], 0, zn, C); b = P(rails[i], 0, 9, C); if (!a || !b) continue;
      c.strokeStyle = rgba(VIOLET, 0.32 * A); c.lineWidth = 1; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke();
      for (n = 0; n < 4; n++) {
        var zp = zn + ((t * 17 + n * 5.3 + i * 1.7) % 22); if (zp > 9) continue;
        e = P(rails[i], 0, zp, C); f = P(rails[i], 0, Math.min(zp + 1.8, 9), C); if (!e || !f) continue;
        k = A * ramp(t, 0.15 + i * 0.04, 0.4 + i * 0.04);
        c.strokeStyle = rgba(Math.abs(rails[i]) < 0.5 ? GOLD : MINT, 0.85 * k); c.lineWidth = Math.max(1, Math.min(4, e[2] * 0.03));
        c.beginPath(); c.moveTo(e[0], e[1]); c.lineTo(f[0], f[1]); c.stroke();
      }
    }
    var list = [];
    for (i = 0; i < racks.length; i++) if (racks[i].z1 - C.z > 0.25) list.push(racks[i]);
    list.sort(function (p, o) { return o.z0 - p.z0; });
    for (i = 0; i < list.length; i++) {
      r = list[i]; wk = ramp(t, r.wake, r.wake + 0.15);
      var za = Math.max(r.z0, C.z + 0.25), p1 = P(r.x, 0, za, C), p2 = P(r.x, 0, r.z1, C), p3 = P(r.x, r.h, r.z1, C), p4 = P(r.x, r.h, za, C);
      if (!p1 || !p2 || !p3 || !p4 || Math.max(p1[0], p2[0]) < -40 || Math.min(p1[0], p2[0]) > VW + 40) continue;
      c.beginPath(); c.moveTo(p1[0], p1[1]); c.lineTo(p2[0], p2[1]); c.lineTo(p3[0], p3[1]); c.lineTo(p4[0], p4[1]); c.closePath();
      c.fillStyle = r.t ? 'rgba(10,7,18,' + (0.92 * A).toFixed(3) + ')' : 'rgba(22,19,30,' + (0.96 * A).toFixed(3) + ')'; c.fill();
      c.strokeStyle = rgba(r.t ? [62, 37, 94] : [77, 46, 118], (0.35 + 0.65 * wk) * A); c.lineWidth = r.t ? 0.8 : 1; c.stroke();
      if (wk > 0 && !r.t) { c.strokeStyle = rgba(VIOLET, 0.9 * wk * A); c.lineWidth = Math.max(1, Math.min(2.5, p3[2] * 0.012)); c.beginPath(); c.moveTo(p3[0], p3[1]); c.lineTo(p4[0], p4[1]); c.stroke(); }
      if (wk <= 0) continue;
      var rows = r.t ? 7 : 6, cols = r.t ? 1 : 2, sz = Math.max(1, Math.min(4, p2[2] * (r.t ? 0.018 : 0.03)));
      for (var yy = 0; yy < rows; yy++) for (var xx = 0; xx < cols; xx++) {
        var lit = wk * ramp(t, r.wake + 0.02 * yy, r.wake + 0.02 * yy + 0.06);
        if (lit <= 0 || Math.sin(t * (6 + ((yy * 7 + xx * 3) % 5) * 2) + r.z0 * 2 + yy) < -0.35) continue;
        var u = (xx + 0.5) / cols * 0.8 + 0.1, v = (yy + 0.6) / (rows + 0.4), o = P(r.x, r.h * (1 - v), r.z0 + (r.z1 - r.z0) * u, C); if (!o) continue;
        var col = r.t ? VIOLET : (yy + xx + (r.hue * 3 | 0)) % 4 === 0 ? GOLD : yy % 3 === 1 ? MINT : VIOLET;
        c.fillStyle = rgba(col, (r.t ? 0.55 : 0.95) * lit * A); c.fillRect(o[0] - sz / 2, o[1] - sz / 2, sz * (r.t ? 1 : 1.8), sz);
      }
    }
  }
  function bez(a, b, e, u) { var v = 1 - u; return v * v * a + 2 * v * u * b + u * u * e; }
  function drawStreams(t, C, A) {
    c.globalCompositeOperation = 'lighter';
    for (var i = 0; i < streams.length; i++) {
      var s = streams[i], r = s.r, on = ramp(t, r.wake + 0.1, r.wake + 0.3); if (on <= 0) continue;
      for (var j = 0; j < 3; j++) {
        var u = (t * s.sp * 0.8 + s.ph + j * 0.045) % 1;
        var p = P(bez(r.x, r.x * 0.35, 0, u), bez(r.h, r.h + 1.6 + s.y, CORE[1], u), bez((r.z0 + r.z1) / 2, (r.z0 + r.z1) / 4, 0, u), C); if (!p) continue;
        var sz = Math.max(1.5, Math.min(14, p[2] * 0.05)) * (1 - j * 0.28), al = on * A * (0.9 - j * 0.3) * Math.sin(u * 3.1416);
        if (al <= 0.02) continue;
        c.globalAlpha = al; c.drawImage(SPR[s.col], p[0] - sz, p[1] - sz, sz * 2, sz * 2);
      }
    }
    c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
  }
  function drawCore(t, C, ign, flare) {
    var p = P(CORE[0], CORE[1], CORE[2], C); if (!p) return [CX, HY];
    var R0 = 0.42 * p[2] * (0.04 + 0.96 * ease(ign)), x = p[0], y = p[1], i;
    c.globalCompositeOperation = 'lighter';
    var halo = R0 * (4.2 + 10 * flare);
    c.globalAlpha = 0.8 + 0.2 * Math.sin(t * 9); c.drawImage(SPR.v, x - halo, y - halo, halo * 2, halo * 2);
    c.globalAlpha = Math.min(1, 0.55 * ign + 0.9 * flare); c.drawImage(SPR.g, x - R0 * 1.8, y - R0 * 1.8, R0 * 3.6, R0 * 3.6);
    if (flare > 0) { var fw = R0 * (2 + 22 * flare); c.globalAlpha = Math.min(1, flare); c.drawImage(SPR.w, x - fw, y - fw, fw * 2, fw * 2); }
    c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
    if (R0 > 3) {
      var lat = ramp(t, 0.2, 0.6);
      c.lineWidth = Math.max(0.8, Math.min(2, R0 * 0.03));
      for (i = 0; i < 3; i++) { var ang = t * (1.6 + i * 0.7) + i * 1.05; c.strokeStyle = rgba(i === 1 ? GOLD : LILAC, 0.75 * lat); c.beginPath(); c.ellipse(x, y, R0 * Math.abs(Math.cos(ang)) + R0 * 0.06, R0, i * 1.047, 0, 6.2832); c.stroke(); }
      c.strokeStyle = rgba(GOLD, 0.9 * lat); c.beginPath(); c.arc(x, y, R0, 0, 6.2832); c.stroke();
    }
    return [x, y];
  }
  function chipAt(text, y, col) {   // the age chip: a small pill, a dot, mono caps (the deck's xc-age look)
    c.font = '600 10px ' + MONO; var w = c.measureText(text).width + 26, h = 20, x = CX - w / 2;
    c.fillStyle = 'rgba(22,19,30,0.92)'; c.strokeStyle = rgba(col, 0.55); c.lineWidth = 1;
    c.beginPath(); if (c.roundRect) c.roundRect(x, y - h / 2, w, h, h / 2); else c.rect(x, y - h / 2, w, h); c.fill(); c.stroke();
    c.fillStyle = rgba(col, 0.9); c.beginPath(); c.arc(x + 10, y, 2.5, 0, 6.2832); c.fill();
    c.fillText(text, CX + 6, y + 0.5);
  }
  function drawDay(t, core) {   // the day $ decodes in above the core, with its age (or DEMO), under a HUD label
    var a = sm(ramp(t, 1.0, 1.2)) * (1 - sm(ramp(t, 1.75, 1.95)));
    if (a <= 0.005) return;
    if (t < 1.15 || DAY.text == null || DAY.text === '—') readDay();
    var txt = DAY.text == null ? '—' : DAY.text, k = ramp(t, 1.05, 1.4);
    var shown = txt === '—' ? txt : decode(txt, k, t), col = txt === '—' ? LILAC : DAY.lvl === 'ok' ? MINT : DAY.lvl === 'bad' ? RED : GOLD;
    var fs = Math.round(Math.min(VW * 0.16, 64)), y = Math.min(core[1] - fs * 0.9, VH * 0.36);
    st.day = txt;
    c.save(); c.textAlign = 'center'; c.textBaseline = 'middle'; c.globalAlpha = a;
    // a dark radial scrim behind the text block: it reads over the racks and the bright core
    c.save(); c.translate(CX, y + fs * 0.1); c.scale(1, 0.55);
    var sr = Math.min(VW * 0.62, 260), sg = c.createRadialGradient(0, 0, 0, 0, 0, sr);
    sg.addColorStop(0, 'rgba(0,0,0,0.86)'); sg.addColorStop(0.6, 'rgba(0,0,0,0.62)'); sg.addColorStop(1, 'rgba(0,0,0,0)');
    c.fillStyle = sg; c.fillRect(-sr, -sr, sr * 2, sr * 2); c.restore();
    c.font = '600 10px ' + MONO; c.fillStyle = rgba(LILAC, 0.85); c.fillText('T O D A Y   ·   A L L   A C C O U N T S', CX, y - fs * 0.85);
    if (txt === '—') {   // no number: a dim mono "— —" (not a loading bar) and the age chip saying why
      c.font = '500 ' + Math.round(fs * 0.62) + 'px ' + MONO; c.fillStyle = rgba(LILAC, 0.55); c.fillText('\u2014 \u2014', CX, y);
      chipAt('NO PC REPORT YET', y + fs * 0.625 + 16, LILAC);
    } else {
      c.font = '700 ' + fs + 'px ' + MONO; c.shadowColor = rgba(col, 0.9); c.shadowBlur = 22; c.fillStyle = rgba(col, 1); c.fillText(shown, CX, y);
      c.shadowBlur = 0;
    }
    if (txt !== '—' && DAY.age && k >= 1) chipAt(DAY.age.toUpperCase(), y + fs * 0.625 + 16, DAY.age === 'DEMO' ? GOLD : LILAC);
    // HUD brackets around the number
    var bw = Math.min(VW - 40, fs * Math.max(4, txt.length) * 0.66), bh = fs * 1.25, L = 12;
    c.strokeStyle = rgba(VIOLET, 0.9); c.lineWidth = 1.5; c.beginPath();
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (s) { var x0 = CX + s[0] * bw / 2, y0 = y + s[1] * bh / 2; c.moveTo(x0, y0 - s[1] * L); c.lineTo(x0, y0); c.lineTo(x0 - s[0] * L, y0); });
    c.stroke(); c.restore();
  }

  /* ------------------------------------------------------------------ the frame */
  function frame() {
    raf = 0;
    if (done || skipping || !c) return;
    try {
      var tn = now(), t = HOLD >= 0 ? HOLD : (tn - t0) / 1000, C = cam(t), dt = lastT ? tn - lastT : 16; lastT = tn;
      st.frames++; st.ms = Math.round(tn - t0);
      if (dt > 28 && t > 0.3 && HOLD < 0) { if (++slowN > 10 && quality === 1) { quality = 0.6; fit(); build(); } } else if (slowN > 0) slowN--;
      st.phase = t < 0.35 ? 'power' : t < 1.0 ? 'assemble' : t < 1.45 ? 'day' : 'handoff';
      var ign = ramp(t, 0.02, 0.4), flare = sm(ramp(t, 0.95, 1.08)) * (1 - sm(ramp(t, 1.12, 1.5))), hallA = sm(ramp(t, 0.12, 0.4)) * (1 - 0.6 * sm(ramp(t, 1.0, 1.4)));
      c.setTransform(DPR, 0, 0, DPR, 0, 0); c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1;
      c.fillStyle = '#000'; c.fillRect(0, 0, VW, VH);
      if (hallA > 0.01) { drawHall(t, C, hallA); drawStreams(t, C, hallA); }
      var core = drawCore(t, C, ign, flare);
      var vg = c.createRadialGradient(CX, HY, Math.min(VW, VH) * 0.3, CX, HY, Math.max(VW, VH) * 0.75);
      vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,0.75)'); c.fillStyle = vg; c.fillRect(0, 0, VW, VH);
      drawDay(t, core);
      var hk = sm(ramp(t, 0.3, 0.5)) * (1 - sm(ramp(t, 1.5, 1.7)));
      if (hk > 0.01) { c.save(); c.textAlign = 'right'; c.font = '600 10px ' + MONO; c.fillStyle = rgba(LILAC, 0.6 * hk); c.fillText('OLYMPUS 3000 · BOOT · TAP TO SKIP', VW - 14, 30); c.restore(); }
      var hs = ramp(t, 1.45, 2.0);
      if (hs > 0) {   // the shockwave opens onto Command
        var ox = core[0], oy = core[1], rr = inout(hs) * Math.hypot(VW, VH) * 1.05;
        c.save(); c.globalCompositeOperation = 'lighter'; c.strokeStyle = rgba(GOLD, 0.9 * (1 - hs)); c.lineWidth = 3 + 10 * (1 - hs);
        c.shadowColor = rgba(VIOLET, 1); c.shadowBlur = 24; c.beginPath(); c.arc(ox, oy, rr, 0, 6.2832); c.stroke(); c.restore();
        var m = 'radial-gradient(circle at ' + ox.toFixed(0) + 'px ' + oy.toFixed(0) + 'px, transparent ' + Math.max(0, rr - 50).toFixed(0) + 'px, #000 ' + (rr + 30).toFixed(0) + 'px)';
        el.style.webkitMaskImage = m; el.style.maskImage = m; el.style.opacity = String(1 - sm(ramp(t, 1.75, 2.0)));
      }
      if (HOLD >= 0) st.hold = (st.hold || 0) + 1;
      if (t < LEN) raf = W.requestAnimationFrame(frame); else finish('done');
    } catch (err) { fail(err); }
  }

  /* ------------------------------------------------------------------ the end */
  function finish(how) {
    if (done) return;
    done = true; st.state = how || 'done'; st.ms = Math.round(now() - t0);
    try { W.cancelAnimationFrame(raf); } catch (e) { /* */ }
    clearTimeout(killT);
    try { if (el && el.parentNode) el.parentNode.removeChild(el); } catch (e) { /* */ }
    try {
      R.classList.remove('nqx-film-on');
      d.removeEventListener('keydown', onKey, true); d.removeEventListener('visibilitychange', onVis);
      W.removeEventListener('pointerup', up, true); W.removeEventListener('pointercancel', up, true); W.removeEventListener('resize', onSize);
    } catch (e) { /* */ }
    c = null; cv = null; el = null; racks = []; streams = [];
    if (st.state === 'done' || st.state === 'skipped') arrive();
    try { W.dispatchEvent(new CustomEvent('nqx-film-end', { detail: { how: st.state } })); } catch (e) { /* old browser */ }
    done1();
  }
  function arrive() {   // the hand-off looks continuous: Command's first holo panels get design's edge sweep + scan line (NQX.design.scan)
    try {
      var D = W.NQX.design; if (!D || typeof D.scan !== 'function') return;
      var list = d.querySelectorAll('#nqfCmd .x-holo, #nqfCmd .xc-hero, #nqfCmd .xc-grid > *'), n = 0;
      for (var i = 0; i < list.length && n < 4; i++) { if (list[i].getClientRects().length) { D.scan(list[i]); n++; } }
      st.scanned = n;
    } catch (e) { /* the panels are simply there */ }
  }
  var onDone = null;
  function done1() { var f = onDone; onDone = null; if (typeof f === 'function') { try { f(st.state); } catch (e) { /* the host's own problem */ } } }
  function fail(e) { st.err = String((e && e.message) || e || 'error'); finish('failed'); }
  function skip(e) {
    if (done || skipping || !el) return;
    skipping = true; st.phase = 'skip';
    if (e && e.type === 'pointerdown') holdUp = true;
    try { W.cancelAnimationFrame(raf); } catch (x) { /* */ }
    try { el.style.transition = 'opacity 160ms ease-out'; el.style.opacity = '0'; } catch (x) { /* */ }
    setTimeout(function () { var n = 0, tick = function () { if (!holdUp || (n += 50) > 700) finish('skipped'); else setTimeout(tick, 50); }; tick(); }, 160);
  }
  function onKey(e) { if (e.key === 'Escape' || e.key === 'Enter' || e.key === ' ' || e.key === 'Spacebar') { e.preventDefault(); e.stopPropagation(); skip(e); } }
  function onVis() { if (d.visibilityState && d.visibilityState !== 'visible') finish('hidden'); }
  function up() { if (holdUp) setTimeout(function () { holdUp = false; }, 60); }
  function onSize() { try { fit(); } catch (e) { fail(e); } }

  /* ------------------------------------------------------------------ play */
  function play(o) {
    try {
      if (st.state !== 'idle') return st.state === 'playing';
      var why = whyNot(o);
      if (why) { st.state = 'off'; st.why = why; return false; }
      given = o || null;
      var m = /[?&]filmat=(\d+(\.\d+)?)(&|$)/.exec(q()); HOLD = m ? Math.min(1.95, parseFloat(m[1])) : -1;
      if (!d.body) { d.addEventListener('DOMContentLoaded', function () { st.state = 'idle'; play(o); }); st.state = 'waiting'; return true; }
      t0 = now(); st.state = 'playing'; st.phase = 'power';
      ls('nqx.film.day', nyDay());   // counted when it starts: a reload in the middle never plays it twice
      el = d.createElement('div'); el.className = 'nqx-film'; el.setAttribute('aria-hidden', 'true');
      el.style.cssText = 'position:fixed;left:0;top:0;right:0;bottom:0;z-index:2147483002;background:#000;overflow:hidden;touch-action:none;-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent;contain:strict';
      cv = d.createElement('canvas'); cv.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;display:block'; el.appendChild(cv);
      c = cv.getContext('2d');
      if (!c) { el = null; finish('failed'); return false; }
      build(); fit();
      c.setTransform(DPR, 0, 0, DPR, 0, 0); c.fillStyle = '#000'; c.fillRect(0, 0, VW, VH);
      R.appendChild(el); R.classList.add('nqx-film-on');
      if (HOLD < 0) killT = setTimeout(function () { finish('deadline'); }, Math.round(LEN * 1000 + 1500));
      el.addEventListener('pointerdown', skip); el.addEventListener('click', skip);
      W.addEventListener('pointerup', up, true); W.addEventListener('pointercancel', up, true); W.addEventListener('resize', onSize);
      d.addEventListener('keydown', onKey, true); d.addEventListener('visibilitychange', onVis);
      if (d.visibilityState && d.visibilityState !== 'visible') { finish('hidden'); return false; }
      raf = W.requestAnimationFrame(frame);
      return true;
    } catch (e) { fail(e); return false; }
  }
  function boot(o) {   // frame's call: play if it should, and onDone(state) exactly once either way (at once, async, when it does not play)
    o = o || {};
    if (typeof o.onDone === 'function') onDone = o.onDone;
    var p = play(o);
    if (!p && onDone) setTimeout(done1, 0);
    return p;
  }
  W.NQX.film = { play: play, boot: boot, skip: function () { skip(null); }, state: function () { return st.state; } };
  try { if (me && me.hasAttribute('data-auto')) play(); } catch (e) { /* never throws */ }
}());
