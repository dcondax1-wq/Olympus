/* THE SMALL REACTOR of the JARVIS button and of the sheet: his violet core, canvas 2D, nothing runs at rest (12-30: it wears the page's own look). The notes: docs/JARVIS_ANYWHERE.md. Test: tests/test_jarvis_anywhere.py */
(function () {
  'use strict';
  var W = window, D = document, TAU = Math.PI * 2;
  if (W.JARVIS_MINI) return;
  var VIO = '169,92,255', LIL = '217,179,255', DEEP = '92,38,190', PINK = '255,120,255';
  var FACE = (function () {                                         // the ball's corners: an icosahedron, its edges are the facets of light
    var f = (1 + Math.sqrt(5)) / 2, n = Math.sqrt(1 + f * f), p = [], e = [], i, j, k;
    for (i = -1; i < 2; i += 2) for (j = -1; j < 2; j += 2) p.push([0, i / n, j * f / n], [i / n, j * f / n, 0], [j * f / n, 0, i / n]);
    for (i = 0; i < 12; i++) for (j = i + 1; j < 12; j++) { k = Math.hypot(p[i][0] - p[j][0], p[i][1] - p[j][1], p[i][2] - p[j][2]); if (k < 1.1) e.push([i, j]); }
    return { p: p, e: e };
  })();
  function mul(a, b) { var o = [], c, r; for (c = 0; c < 3; c++) for (r = 0; r < 3; r++) o.push(a[r] * b[c * 3] + a[3 + r] * b[c * 3 + 1] + a[6 + r] * b[c * 3 + 2]); return o; }
  function rx(a) { var c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, c, s, 0, -s, c]; }
  function ry(a) { var c = Math.cos(a), s = Math.sin(a); return [c, 0, -s, 0, 1, 0, s, 0, c]; }
  function hash(n) { var x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); }
  function ss(a, b, x) { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  /* where each state wants it: turn, tilt, open, speed, thinking, voice, light, a thin ring, red (he listens) */
  var TO = {
    idle: [-.2, .1, 0, 1, 0, 0, .8, 0, 0], listen: [-.1, .06, 1, 1.6, 0, 1, 1, 0, 1], think: [-.24, .14, .12, 5, 1, 0, .95, 0, 0],
    answer: [-.16, .08, .3, 1.4, 0, 0, 1.2, 0, 0], speak: [-.14, .08, .45, 1.6, 0, 1, 1.1, 0, 0], alert: [-.2, .1, .3, 1.2, 0, 0, 1, 1, 1], hard: [-.22, .12, .5, 3.4, .8, 0, 1.2, .5, 0]
  };

  function mount(el, o) {
    o = o || {};
    var cv = D.createElement('canvas'), g = cv.getContext('2d'), size = o.size || el.clientWidth || 56, dpr = Math.min(W.devicePixelRatio || 1, 3), small = size < 90;
    var calm = o.calm || W.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var s = 'idle', v = TO.idle.slice(), t = 40, sp = 0, lv = 0, lvTo = 0, raf = 0, last = 0, until = 0, seen = true, S = 1, C = 0;
    cv.setAttribute('aria-hidden', 'true'); cv.style.cssText = 'display:block;width:' + size + 'px;height:' + size + 'px';
    cv.width = cv.height = Math.round(size * dpr); el.appendChild(cv);
    S = size * dpr / 2 / (small ? 1.3 : 1.48); C = size * dpr / 2;

    function plane(m, k) { k = (k || 1) * S; g.setTransform(m[0] * k, -m[1] * k, m[3] * k, -m[4] * k, C, C); }      // draw on the plane of a ring: a circle there is a circle here
    function arc(r, a, b, w, col, k) { if (k < .01) return; g.beginPath(); g.arc(0, 0, r, a, b); g.lineWidth = w; g.strokeStyle = 'rgba(' + col + ',' + Math.min(1, k) + ')'; g.stroke(); }
    var px = 1;   // one CSS pixel, in ring units
    /* a chrome ring in pieces: its far half goes behind the ball, its near half in front; run = the light that travels round while he thinks */
    function ring(m, r, w, pale, front, th, k) {
      var a = Math.atan2(m[5], m[2]) + (front ? -Math.PI / 2 : Math.PI / 2), n = small ? 10 : 26, i, x, run, f = front ? 1 : .5;
      g.globalCompositeOperation = 'source-over'; plane(m);
      arc(r, a, a + Math.PI, w, pale ? '96,78,150' : '34,18,74', 1);
      arc(r, a, a + Math.PI, w * .74, pale ? '205,186,242' : '74,48,140', f);
      if (pale) arc(r + w * .12, a + .5, a + 1.5, w * .3, '255,250,255', .85 * f);
      g.globalCompositeOperation = 'lighter';
      for (i = 0; i <= n; i++) { x = a + i / n * Math.PI; g.beginPath(); g.moveTo(Math.cos(x) * (r - w / 2), Math.sin(x) * (r - w / 2)); g.lineTo(Math.cos(x) * (r + w / 2), Math.sin(x) * (r + w / 2)); g.globalCompositeOperation = 'source-over'; g.lineWidth = px * (small ? .5 : .8); g.strokeStyle = 'rgba(20,8,48,' + .7 * f + ')'; g.stroke(); }
      g.globalCompositeOperation = 'lighter';
      for (i = 0; i < 3; i++) { x = i * TAU / 3 + sp * (pale ? .22 : -.3); arc(r, x, x + (small ? .5 : .26), w * .7, pale ? '255,235,255' : VIO, (((x - a) % TAU) + TAU) % TAU < Math.PI ? (pale ? .55 : .8) * f * k : 0); }
      if (th > .02) { run = (t * 1.5 * (pale ? 1 : -1)) % TAU; for (i = 0; i < 6; i++) { x = run - i * .16; if (((((x - a) % TAU) + TAU) % TAU) < Math.PI) arc(r, x, x + .17, w * .8, '255,225,255', th * (1 - i / 6) * f); } }
    }
    function paint() {
      var open = v[2], th = v[4], vo = v[5] * lv, gl = v[6], al = v[7], i, a, k, n, r, q, M0, A, B, hot = v[8];
      px = dpr / S; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.globalCompositeOperation = 'lighter'; g.lineCap = 'butt';
      M0 = mul(ry(v[0] + Math.sin(t * .17) * .07), rx(v[1] + Math.sin(t * .13 + 2) * .04));
      A = mul(M0, mul(rx(1.22 - .34 * open), ry(.34 + .05 * Math.sin(t * .4)))); B = mul(M0, mul(ry(-1.0 + .5 * open), rx(.5 + .06 * Math.sin(t * .31 + 1))));
      /* the light around it */
      q = g.createRadialGradient(C, C, 0, C, C, S * 1.3); q.addColorStop(0, 'rgba(' + (hot > .5 ? '255,70,110' : '124,58,237') + ',' + .5 * gl + ')'); q.addColorStop(.6, 'rgba(109,40,217,' + .2 * gl + ')'); q.addColorStop(1, 'rgba(59,20,130,0)'); g.fillStyle = q; g.fillRect(0, 0, cv.width, cv.height);
      /* the globe's scale: it opens while he listens, and carries the voice */
      n = small ? 36 : 120; g.setTransform(S, 0, 0, S, C, C);
      for (i = 0; i < n; i++) { a = i / n * TAU + sp * .02; k = vo * (.5 + .5 * Math.sin(i * 1.7 + t * 3.1) * Math.sin(i * .37 - t * 2.3)); r = 1.2 + .05 * open; if (small && v[5] < .02) break;
        g.beginPath(); g.moveTo(Math.cos(a) * r, Math.sin(a) * r); g.lineTo(Math.cos(a) * (r + .04 + .22 * k), Math.sin(a) * (r + .04 + .22 * k)); g.lineWidth = small ? .05 : .014; g.strokeStyle = 'rgba(' + LIL + ',' + (.22 + .7 * k) + ')'; g.stroke(); }
      ring(B, .86, small ? .1 : .075, false, false, th, gl); ring(A, 1.04, small ? .17 : .13, true, false, th, gl);
      ball(gl, vo, th, hot);
      ring(B, .86, small ? .1 : .075, false, true, th, gl); ring(A, 1.04, small ? .17 : .13, true, true, th, gl);
      if (al > .02) { g.setTransform(S, 0, 0, S, C, C); arc(1.27, 0, TAU, px * 1.6, PINK, al * .8); }
    }
    function ball(gl, vo, th, hot) {
      var R = .62 * (1 + .05 * vo), q, i, m, k = Math.min(1.3, gl + .3 * vo), P, a, b, z;
      g.setTransform(S, 0, 0, S, C, C); g.globalCompositeOperation = 'source-over';
      q = g.createRadialGradient(0, 0, 0, 0, 0, R); q.addColorStop(0, '#FFF6FF'); q.addColorStop(.3, hot > .5 ? '#FFB3C2' : '#FFD2FF'); q.addColorStop(.46, hot > .5 ? '#FF5C7A' : '#F06BFF'); q.addColorStop(.72, hot > .5 ? '#B01E4E' : '#8B35F2'); q.addColorStop(.93, hot > .5 ? '#5A1038' : '#3E1499'); q.addColorStop(1, hot > .5 ? '#FF9FB2' : '#B07CFF');
      g.fillStyle = q; g.beginPath(); g.arc(0, 0, R, 0, TAU); g.fill(); g.globalCompositeOperation = 'lighter';
      for (i = 0; i < (small ? 1 : 2); i++) {                      // the facets, turning
        m = mul(rx(.4 + i * .7), ry(t * (i ? -.2 : .26) * (1 + 2.2 * th))); P = FACE.p.map(function (p) { return [m[0] * p[0] + m[3] * p[1] + m[6] * p[2], m[1] * p[0] + m[4] * p[1] + m[7] * p[2], m[2] * p[0] + m[5] * p[1] + m[8] * p[2]]; }); z = R * (i ? .62 : .98);
        FACE.e.forEach(function (e) { a = P[e[0]]; b = P[e[1]]; var f = (a[2] + b[2]) / 2; g.beginPath(); g.moveTo(a[0] * z, -a[1] * z); g.lineTo(b[0] * z, -b[1] * z); g.lineWidth = small ? .034 : .012; g.strokeStyle = 'rgba(255,214,255,' + (f > 0 ? .5 + .35 * f : .13) * k + ')'; g.stroke(); });
      }
      if (th > .05 && !small) for (i = 0; i < 3; i++) { a = hash(Math.floor(t * 9) + i * 7) * TAU; g.beginPath(); g.moveTo(0, 0); for (b = 1; b < 6; b++) { z = a + (hash(b + i * 11 + Math.floor(t * 14)) - .5) * .7; g.lineTo(Math.cos(z) * R * b / 5, Math.sin(z) * R * b / 5); } g.lineWidth = .014; g.strokeStyle = 'rgba(255,240,255,' + .8 * th + ')'; g.stroke(); }
      z = .3 * (.85 + .25 * k + .3 * vo); q = g.createRadialGradient(0, 0, 0, 0, 0, z); q.addColorStop(0, 'rgba(255,255,255,1)'); q.addColorStop(.5, 'rgba(255,220,255,' + Math.min(1, .7 * k) + ')'); q.addColorStop(1, 'rgba(240,107,255,0)'); g.fillStyle = q; g.fillRect(-z, -z, z * 2, z * 2);
    }

    /* ---- time: runs only while something moves */
    function settled() { var to = TO[s], i; for (i = 0; i < 9; i++) if (Math.abs(v[i] - to[i]) > .004) return false; return lv < .01; }
    function frame(n) {
      raf = 0; if (!seen || D.hidden) return;
      if (small && n - last < 30) { raf = W.requestAnimationFrame(frame); return; }
      var dt = Math.min(.05, last ? (n - last) / 1000 : .016), to = TO[s], i, busy = s !== 'idle', left = (until - n) / 1000; last = n;
      for (i = 0; i < 9; i++) v[i] += (to[i] - v[i]) * (1 - Math.exp(-dt * (i === 3 ? 2 : 5)));
      lv += (lvTo - lv) * (1 - Math.exp(-dt * (lvTo > lv ? 16 : 6))); lvTo *= Math.exp(-dt * 2.6);
      var slow = busy ? 1 : ss(0, 1.6, left);                  // the turn runs out like a wheel, it never stops dead
      t += dt * slow; sp += dt * v[3] * slow * (small && !busy ? 2.2 : 1);
      paint();
      if (busy || left > 0 || !settled()) raf = W.requestAnimationFrame(frame); else last = 0;
    }
    function run() { if (!raf && !calm && seen && !D.hidden) { last = 0; raf = W.requestAnimationFrame(frame); } }
    function still() { v = TO[s].slice(); lv = v[5] ? .55 : 0; paint(); }
    var io = W.IntersectionObserver ? new IntersectionObserver(function (e) { seen = e[e.length - 1].isIntersecting; if (seen && s !== 'idle') run(); }) : null;
    if (io) io.observe(cv);
    function vis() { if (!D.hidden && s !== 'idle') run(); }
    D.addEventListener('visibilitychange', vis);
    paint();
    return {
      canvas: cv, get state() { return s; }, get running() { return !!raf; },
      set: function (n) { if (!TO[n]) return; if (s !== n && n === 'idle') until = W.performance.now() + 2600; s = n; if (calm) still(); else run(); },
      level: function (x) { lvTo = Math.max(0, Math.min(1, +x || 0)); if (!calm && s !== 'idle') run(); },
      wake: function (ms) { if (calm) return; until = W.performance.now() + (ms || 3000); run(); },
      at: function (n, sec) { s = n; v = TO[n].slice(); lv = v[5] ? .7 : 0; t = sec; sp = sec * v[3]; paint(); },   // one exact picture (tests, posters)
      free: function () { W.cancelAnimationFrame(raf); raf = 0; seen = false; if (io) io.disconnect(); D.removeEventListener('visibilitychange', vis); cv.remove(); }
    };
  }
  W.JARVIS_MINI = { mount: mount };
})();
