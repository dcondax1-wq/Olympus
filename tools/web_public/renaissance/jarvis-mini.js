/* THE SMALL MACHINE (owner 2026-12-25, the command room): the same light rings around the same glass core as renaissance/jarvis-room.js, drawn
 * with canvas 2D so it can stand on every page. No WebGL, no network, no numbers. Used by jarvis/anywhere.js (the 56 px button, and the picture
 * in the sheet until the room is there or when there is no WebGL) and by tools/jarvis_deep/.
 *   JARVIS_MINI.mount(el, { size, calm }) -> m      a canvas inside el; size in CSS px (default: el's own width)
 *   m.set('idle'|'listen'|'think'|'answer'|'speak'|'alert')     eased, any order, any time
 *   m.level(0..1)   his voice or JARVIS's       m.wake()   one slow turn, then still       m.free()
 * BATTERY: at rest nothing runs at all (no frame loop, no CSS animation). A turn lasts about 3 s and ends by itself; it never runs while hidden
 * or off the screen; 30 frames a second when small. Reduce Motion (or calm): one still picture per state.
 * The geometry (radii, tilt, gimbals) is the room's own, so the two look like one thing. Test: tests/test_jarvis_anywhere.py */
(function () {
  'use strict';
  var W = window, D = document, TAU = Math.PI * 2;
  if (W.JARVIS_MINI) return;
  var ICE = '86,178,255', PALE = '196,234,255', VIO = '122,92,255';
  function mul(a, b) { var o = [], c, r; for (c = 0; c < 3; c++) for (r = 0; r < 3; r++) o.push(a[r] * b[c * 3] + a[3 + r] * b[c * 3 + 1] + a[6 + r] * b[c * 3 + 2]); return o; }
  function rx(a) { var c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, c, s, 0, -s, c]; }
  function ry(a) { var c = Math.cos(a), s = Math.sin(a); return [c, 0, -s, 0, 1, 0, s, 0, c]; }
  function hash(n) { var x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); }
  function ss(a, b, x) { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
  /* where each state wants the machine: turn, tilt, open, speed, thinking, voice, glow, violet */
  var TO = {
    idle: [-.5, .22, 0, 1, 0, 0, .8, 0], listen: [-.24, .1, 1, 1.6, 0, 1, 1, 0], think: [-.52, .26, .12, 5, 1, 0, .95, 0],
    answer: [-.34, .14, .3, 1.4, 0, 0, 1.25, 0], speak: [-.3, .13, .45, 1.6, 0, 1, 1.1, 0], alert: [-.4, .18, .3, 1.2, 0, 0, 1, 1]
  };

  function mount(el, o) {
    o = o || {};
    var cv = D.createElement('canvas'), g = cv.getContext('2d'), size = o.size || el.clientWidth || 56, dpr = Math.min(W.devicePixelRatio || 1, 3), small = size < 90;
    var calm = o.calm || W.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var s = 'idle', v = TO.idle.slice(), t = 40, sp = 0, lv = 0, lvTo = 0, raf = 0, last = 0, until = 0, seen = true, M0 = null, S = 1, C = 0;
    cv.setAttribute('aria-hidden', 'true'); cv.style.cssText = 'display:block;width:' + size + 'px;height:' + size + 'px';
    cv.width = cv.height = Math.round(size * dpr); el.appendChild(cv);
    S = size * dpr / 2 / (small ? 1.36 : 1.58); C = size * dpr / 2;

    /* draw on the plane of a ring: a circle there is a circle here */
    function plane(m, z, k) { k = (k || 1) * S; g.setTransform(m[0] * k, -m[1] * k, m[3] * k, -m[4] * k, C + m[6] * z * S, C - m[7] * z * S); }
    function arc(r, a, b, w, col, k) { if (k < .01) return; g.beginPath(); g.arc(0, 0, r, a, b); g.lineWidth = w; g.strokeStyle = 'rgba(' + col + ',' + Math.min(1, k) + ')'; g.stroke(); }
    var px = 1;   // one CSS pixel, in ring units
    /* a gimbal: its far half goes behind the core, its near half in front */
    function gimbal(m, r, w, k, front) {
      var a = Math.atan2(m[5], m[2]);
      plane(m, 0); a += front ? -Math.PI / 2 : Math.PI / 2;
      arc(r, a, a + Math.PI, w, front ? PALE : ICE, front ? k : k * .42);
      if (!small) arc(r + w, a, a + Math.PI, px * .8, PALE, front ? k * .8 : k * .25);
    }
    function paint() {
      var open = v[2], th = v[4], vo = v[5] * lv, gl = v[6], al = v[7], i, a, k, n, r, q;
      px = dpr / S;
      g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.globalCompositeOperation = 'lighter'; g.lineCap = 'butt';
      M0 = mul(ry(v[0] + Math.sin(t * .17) * .1), rx(v[1] + Math.sin(t * .13 + 2) * .05));
      var ease = 1 - open * .7, G1 = mul(M0, mul(rx((.95 + .4 * Math.sin(sp * .23)) * ease), ry(.25 * Math.sin(sp * .11)))), G2 = mul(M0, mul(ry((-1.05 + .42 * Math.sin(sp * .19 + 1)) * ease), rx(.3 * Math.sin(sp * .13))));
      /* the air around it */
      q = g.createRadialGradient(C, C, 0, C, C, S * 1.3); q.addColorStop(0, 'rgba(' + VIO + ',' + .3 * gl + ')'); q.addColorStop(.45, 'rgba(70,90,255,' + .1 * gl + ')'); q.addColorStop(1, 'rgba(40,60,255,0)');
      g.fillStyle = q; g.fillRect(0, 0, cv.width, cv.height);
      /* the far rim of the barrel, and the voice ring */
      plane(M0, -.16 - .1 * open); arc(1.06, 0, TAU, small ? px * .8 : .03, ICE, .3);
      if (!small) for (i = 0; i < 36; i++) arc(1.0, i / 36 * TAU, (i + .35) / 36 * TAU, .05, VIO, .3);
      n = small ? 30 : 100; plane(M0, .03 + .2 * open);
      for (i = 0; i < n; i++) {
        a = i / n * TAU; k = vo * (.5 + .5 * Math.sin(i * 1.7 + t * 3.1) * Math.sin(i * .37 - t * 2.3)); r = .95 - (small ? .03 : .02) - .3 * k;
        if (v[5] > .02 || !small) { g.beginPath(); g.moveTo(Math.cos(a) * .95, Math.sin(a) * .95); g.lineTo(Math.cos(a) * r, Math.sin(a) * r); g.lineWidth = small ? .055 : .022; g.strokeStyle = 'rgba(' + PALE + ',' + (small ? v[5] * (.35 + .6 * k) : .3 + .7 * k) + ')'; g.stroke(); }
      }
      gimbal(G1, .8, small ? .075 : .05, .8, false); gimbal(G2, .64, small ? .07 : .045, .7, false);
      core(gl, vo, th);
      gimbal(G2, .64, small ? .07 : .045, .7, true); gimbal(G1, .8, small ? .075 : .05, .85, true);
      /* the front face of the barrel: lit cells. Thinking: the light runs around it */
      n = small ? 26 : 84; plane(M0, .13 + .36 * open, 1 + .04 * vo);
      arc(1.0, 0, TAU, px * .8, ICE, .55); arc(1.13, 0, TAU, px * (small ? .9 : 1.1), PALE, small ? .6 : .75);
      for (i = 0; i < n; i++) {
        var h = hash(i), on = ss(.5, .9, h * .62 + .4 * (.5 + .5 * Math.sin(t * (.35 + .5 * h) + h * 40))), run = Math.pow(1 - (((i / n - t * .42) % 1) + 1) % 1, 5);
        k = .13 + .8 * on * (1 - .6 * th) + th * run * 1.1 + .3 * open * vo + (gl - .8) * .5;
        a = (i + sp * .06) / n * TAU; arc(1.065, a, a + TAU / n * .72, .085, al > .5 && on > .4 ? VIO : on > .5 || th * run > .3 ? PALE : ICE, k);
      }
      /* the scale and the long violet arc, the parts that open toward him */
      n = small ? 40 : 180; plane(M0, .2 + .6 * open, 1 + .05 * open);
      if (!small) arc(1.215, 0, TAU, px * .7, ICE, .35);
      for (i = 0; i < n; i++) { var mj = i % (small ? 5 : 15) === 0; if (small && !mj && i % 2) continue; a = i / n * TAU + sp * .03; arc(1.25, a, a + (small ? .035 : mj ? .012 : .007), mj ? .09 : .05, PALE, mj ? .85 : .4); }
      plane(M0, -.3); a = -sp * .05 + .4; arc(small ? 1.33 : 1.42, a, a + 1.25, small ? px * 1.2 : .02, VIO, .75 + .25 * al); arc(small ? 1.33 : 1.42, a + 3, a + 3.8, small ? px * 1.2 : .02, VIO, .5 + .5 * al);
      if (al > .02) arc(small ? 1.33 : 1.42, 0, TAU, px * 1.4, VIO, al * .8);
    }
    function core(gl, vo, th) {
      var R = .46, q, i, j, m, k = Math.min(1.3, gl + .3 * vo), z = 1 + .05 * vo;
      g.setTransform(S * z, 0, 0, S * z, C, C); g.globalCompositeOperation = 'source-over';
      q = g.createRadialGradient(0, 0, 0, 0, 0, R); q.addColorStop(0, 'rgba(60,70,190,.95)'); q.addColorStop(.55, 'rgba(26,24,96,.94)'); q.addColorStop(.86, 'rgba(14,18,64,.94)'); q.addColorStop(1, 'rgba(70,130,235,.9)');
      g.fillStyle = q; g.beginPath(); g.arc(0, 0, R, 0, TAU); g.fill(); g.globalCompositeOperation = 'lighter';
      /* the etched shells inside */
      for (i = 0; i < (small ? 2 : 3); i++) {
        m = mul(i === 1 ? rx(.75) : rx(i ? -.6 : .42), ry(t * (i === 1 ? -.23 : .16 + i * .18) * (1 + 2 * th)));
        for (j = small ? 0 : -2; j <= (small ? 0 : 2); j++) {
          var ra = [.4, .31, .2][i], la = j * .42, rr = ra * Math.cos(la), y = ra * Math.sin(la);
          g.setTransform(m[0] * S, -m[1] * S, m[6] * S, -m[7] * S, C + m[3] * y * S, C - m[4] * y * S);
          g.setLineDash(small ? [.5, .16] : [.09 + .2 * hash(i * 7 + j), .05 + .09 * hash(i + j * 3)]); arc(rr, 0, TAU, small ? .035 : .011, i === 1 ? PALE : i ? ICE : VIO, (small ? .55 : .8) * k);
          if (!small) { g.setTransform(m[0] * S, -m[1] * S, m[3] * S, -m[4] * S, C, C); g.rotate(j * .6); }
        }
        if (!small) for (j = 0; j < 4; j++) { var mm = mul(m, ry(j * .785)); g.setTransform(mm[0] * S, -mm[1] * S, mm[3] * S, -mm[4] * S, C, C); g.setLineDash([.13, .1 + .1 * hash(j + i)]); arc([.4, .31, .2][i], 0, TAU, .009, j % 2 ? ICE : VIO, .6 * k); }
      }
      g.setLineDash([]); g.setTransform(S * z, 0, 0, S * z, C, C);
      arc(R, 0, TAU, small ? px * 1.1 : .012, PALE, .8);
      q = g.createRadialGradient(-.19, -.21, 0, -.19, -.21, .24); q.addColorStop(0, 'rgba(200,225,255,.42)'); q.addColorStop(1, 'rgba(200,225,255,0)'); g.fillStyle = q; g.beginPath(); g.arc(0, 0, R, 0, TAU); g.fill();
      j = (small ? .34 : .3) * (.85 + .25 * k + .25 * vo); q = g.createRadialGradient(0, 0, 0, 0, 0, j); q.addColorStop(0, 'rgba(255,255,255,1)'); q.addColorStop(.16, 'rgba(232,246,255,' + Math.min(1, .95 * k) + ')'); q.addColorStop(.4, 'rgba(150,200,255,' + .38 * k + ')'); q.addColorStop(1, 'rgba(120,120,255,0)');
      g.fillStyle = q; g.fillRect(-j, -j, j * 2, j * 2);
    }

    /* ---- time: runs only while something moves */
    function settled() { var to = TO[s], i; for (i = 0; i < 8; i++) if (Math.abs(v[i] - to[i]) > .004) return false; return lv < .01; }
    function frame(n) {
      raf = 0; if (!seen || D.hidden) return;
      if (small && n - last < 30) { raf = W.requestAnimationFrame(frame); return; }
      var dt = Math.min(.05, last ? (n - last) / 1000 : .016), to = TO[s], i, busy = s !== 'idle', left = (until - n) / 1000; last = n;
      for (i = 0; i < 8; i++) v[i] += (to[i] - v[i]) * (1 - Math.exp(-dt * (i === 3 ? 2 : 5)));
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
