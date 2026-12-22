/* HUD kit motion (day-hud-data 2026-12-16), pairs with hud.css. Classic script, no deps, no library, safe to load twice, never throws.
 * Load it before the page's own script:  <script src="hud.js?v=5" defer></script>  (after ../olympus/perf.js when the page has it).
 * window.HUD
 *   calm()                     still(), or this page was already seen in this app open (once.js): one-shots end at once.
 *   still()                    true under prefers-reduced-motion or OlyPerf tier 'off': every effect shows its final state, no loop.
 *   dpr()                      canvas pixel ratio: OlyPerf.dpr() when perf.js is there (2 full / 1.5 lite / 1 off), else min(dpr, 2).
 *   lite()                     OlyPerf says 'lite': draw fewer particles.
 *   loop(fn, {el, fps}) -> stop   an ENDLESS frame loop: on OlyPerf's one shared loop when present (sleeps hidden / el off screen),
 *                              else its own rAF that sleeps while the tab is hidden or el is off screen (IntersectionObserver). fn(t, dt).
 *                              Under an intro film (renaissance/intro.js puts oly-intro-on on <html>, 9 s at most) a loop draws its first
 *                              frame, then holds still until the film ends (nobody sees it; the film gets the phone's frames) (12-18).
 *   visible(el, cb) -> off     cb(true|false) when el enters / leaves the screen (OlyPerf.visible or an own IntersectionObserver).
 *   tween(ms, fn, done) -> stop   one-shot ease-out 0..1, fn(k); always ends on fn(1); still() or a hidden tab -> fn(1) at once.
 *   observe(root)              every .hud-scan inside root scans in once it is seen (adds .is-in); its [data-hud-roll] numbers roll up.
 *   roll(el)                   el's number rolls from 0 to its exact text in 700 ms, once (aria-busy on the live region meanwhile; −$ reads too).
 *   spark(canvas, values, o)   waveform sparkline (o.color, o.mirror = audio-wave bars, o.range = scale min..max for prices); draws on once, redraws on resize.
 *   wave(canvas, o) -> {stop}  the reference's particle ribbon (o.color, o.count); endless at 30 fps: budget it (a page runs at most 2 loops). */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.HUD) return;
  d.documentElement.classList.add('hud-js');
  var RM = w.matchMedia ? w.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  function PF() { return w.OlyPerf || null; }
  function still() { var p = PF(); return !!(RM.matches || (p && p.tier === 'off')); }
  // ONE TIME ONLY (owner 12-22): a page already seen in this app open (renaissance/once.js, OlyOnce.instant) shows every scan-in,
  // roll-up and draw-on finished at once; the endless loops keep going.
  function calm() { return still() || !!(w.OlyOnce && w.OlyOnce.instant); }
  function lite() { var p = PF(); return !!(p && p.tier === 'lite'); }
  function dpr() { var p = PF(); if (p && p.dpr) { try { return p.dpr(); } catch (e) { /* fall through */ } } return Math.min(w.devicePixelRatio || 1, 2); }
  var raf = (w.requestAnimationFrame || function (f) { return setTimeout(function () { f(performance.now()); }, 16); }).bind(w);
  var root = d.documentElement;
  function held() { return !!(root && root.classList && root.classList.contains('oly-intro-on')); }   // an intro film is over the page

  // ------------------------------------------------------------------ visibility (own observer when OlyPerf is not on the page)
  var seen = new WeakMap(), io = null, ioCbs = new Map();
  function visible(el, cb) {
    var p = PF();
    if (p && p.visible) return p.visible(el, function (v) { cb(!!v); });
    if (typeof w.IntersectionObserver !== 'function') { cb(true); return function () {}; }
    if (!io) {
      io = new w.IntersectionObserver(function (es) {
        for (var i = 0; i < es.length; i++) {
          var e = es[i], list = ioCbs.get(e.target) || [];
          seen.set(e.target, e.isIntersecting);
          for (var j = 0; j < list.length; j++) { try { list[j](e.isIntersecting); } catch (x) { /* keep going */ } }
        }
        kick();
      }, { rootMargin: '80px' });
    }
    var list = ioCbs.get(el);
    if (!list) { list = []; ioCbs.set(el, list); io.observe(el); }
    list.push(cb);
    return function () { var l = ioCbs.get(el) || [], k = l.indexOf(cb); if (k >= 0) l.splice(k, 1); };
  }

  // ------------------------------------------------------------------ endless loops (fallback: own rAF, asleep when hidden / off screen)
  var loops = [], running = false;
  function tick(t) {
    running = false;
    if (d.hidden) return;                                         // visibilitychange wakes it
    var any = false, list = loops.slice();
    for (var i = 0; i < list.length; i++) {
      var s = list[i];
      if (s.dead) continue;
      if (s.el && seen.get(s.el) !== true) { s.last = 0; continue; }
      if (s.drawn && held()) { s.last = 0; continue; }            // under an intro: still (its end wakes the loop, below)
      any = true;
      if (s.gap && s.last && t - s.last < s.gap - 2) continue;
      var dt = s.last ? t - s.last : 16.7; s.last = t; s.drawn = true;
      try { if (s.fn(t, dt) === false) s.stop(); } catch (e) { s.stop(); }
    }
    if (any) { running = true; raf(tick); }
  }
  function kick() { if (!running && !d.hidden && loops.length) { running = true; raf(tick); } }
  d.addEventListener('visibilitychange', kick);
  if (typeof w.MutationObserver === 'function' && root) {
    try { new w.MutationObserver(function () { if (!held()) kick(); }).observe(root, { attributes: true, attributeFilter: ['class'] }); } catch (e) { /* the next kick starts them */ }
  }
  function loop(fn, o) {
    o = o || {};
    var p = PF();
    if (p && p.raf) {
      var drawn = false;
      return p.raf(function (t, dt) { if (drawn && held()) return; drawn = true; return fn(t, dt); }, { el: o.el || null, fps: o.fps || 0 });
    }
    var s = { fn: fn, el: o.el || null, gap: o.fps ? 1000 / o.fps : 0, last: 0, dead: false };
    s.stop = function () { if (s.dead) return; s.dead = true; var i = loops.indexOf(s); if (i >= 0) loops.splice(i, 1); };
    if (s.el) visible(s.el, function () {});
    loops.push(s); kick();
    return s.stop;
  }

  // ------------------------------------------------------------------ one-shot tween (ease-out cubic)
  function tween(ms, fn, done) {
    var stopped = false, t0 = 0, safety = 0;
    function end() { if (stopped) return; stopped = true; clearTimeout(safety); try { fn(1); } catch (e) { /* final state */ } if (done) done(); }
    if (calm() || d.hidden) { end(); return function () {}; }
    safety = setTimeout(end, ms + 1500);                          // a tab hidden mid-way still ends on the final state
    function step(t) {
      if (stopped) return;
      if (!t0) t0 = t;
      var k = Math.min(1, (t - t0) / ms);
      if (k >= 1) { end(); return; }
      try { fn(1 - Math.pow(1 - k, 3)); } catch (e) { end(); return; }
      raf(step);
    }
    raf(step);
    return function () { stopped = true; clearTimeout(safety); };
  }

  // ------------------------------------------------------------------ numbers roll up
  var NUM = /^([^\d\-−]*)([\-−]?\$?)([\d,]+(?:\.\d+)?)(.*)$/;   // the sign may sit before the $ (−$1,094)
  function roll(el) {
    if (!el || el.__hudRolled) return;
    el.__hudRolled = 1;
    var txt = (el.textContent || '').trim(), m = NUM.exec(txt);
    if (!m || txt.length > 18 || calm()) return;
    var target = parseFloat(m[3].replace(/,/g, ''));
    if (!isFinite(target) || target === 0) return;
    var dec = (m[3].split('.')[1] || '').length, comma = m[3].indexOf(',') >= 0, live = el.closest ? el.closest('[aria-live]') : null;
    function f(v) { var s = v.toFixed(dec).split('.'); if (comma) s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, ','); return m[1] + m[2] + s.join('.') + m[4]; }
    if (live) live.setAttribute('aria-busy', 'true');
    tween(700, function (k) {
      if (el.__hudLast !== undefined && el.textContent !== el.__hudLast) return;     // the page changed it meanwhile: leave it
      el.textContent = k >= 1 ? txt : f(target * k); el.__hudLast = el.textContent;
    }, function () { if (live) live.removeAttribute('aria-busy'); });
  }

  // ------------------------------------------------------------------ scan-in reveal
  var rio = null;
  function reveal(el) {
    if (el.classList.contains('is-in')) return;
    el.classList.add('is-in');
    var r = el.querySelectorAll('[data-hud-roll]');
    for (var i = 0; i < r.length; i++) roll(r[i]);
  }
  function observe(root) {
    root = root || d;
    var els = Array.prototype.slice.call(root.querySelectorAll('.hud-scan'));
    if (root.classList && root.classList.contains('hud-scan')) els.push(root);
    if (calm() || typeof w.IntersectionObserver !== 'function') { els.forEach(function (el) { el.classList.add('is-in'); }); return; }
    if (!rio) rio = new w.IntersectionObserver(function (es) {
      for (var i = 0; i < es.length; i++) if (es[i].isIntersecting) { rio.unobserve(es[i].target); reveal(es[i].target); }
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0.01 });
    els.forEach(function (el) { if (!el.classList.contains('is-in')) rio.observe(el); });
  }

  // ------------------------------------------------------------------ canvas helpers
  function fit(cv) {
    var r = cv.getBoundingClientRect(), W = Math.max(1, Math.round(r.width)), H = Math.max(1, Math.round(r.height)), pr = dpr();
    var bw = Math.round(W * pr), bh = Math.round(H * pr);
    if (cv.width !== bw || cv.height !== bh) { cv.width = bw; cv.height = bh; }
    var g = cv.getContext('2d');
    if (g) g.setTransform(pr, 0, 0, pr, 0, 0);
    return { g: g, W: W, H: H };
  }
  function onResize(el, fn) {
    if (typeof w.ResizeObserver !== 'function') return;
    var t = 0, w0 = -1;
    new w.ResizeObserver(function (es) {
      var cw = Math.round(es[0].contentRect.width);
      if (cw === w0) return; w0 = cw;
      clearTimeout(t); t = setTimeout(fn, 120);
    }).observe(el);
  }

  // waveform sparkline: line (default) or mirrored audio-wave bars (o.mirror)
  function spark(cv, vals, o) {
    o = o || {};
    var color = o.color || '#ff2e7e', n = vals.length;
    if (!cv || n < 2) return;
    var lo = 0; if (o.range) { lo = Infinity; for (var h = 0; h < n; h++) if (vals[h] < lo) lo = vals[h]; }   // o.range: scale min..max (prices)
    if (lo) { vals = vals.map(function (v) { return v - lo; }); }
    var mx = 0; for (var i = 0; i < n; i++) if (vals[i] > mx) mx = vals[i];
    mx = mx || 1;
    function draw(k) {
      var f = fit(cv), g = f.g, W = f.W, H = f.H;
      if (!g) return;
      g.clearRect(0, 0, W, H);
      var upto = Math.max(1, Math.round((n - 1) * k)), mid = H / 2;
      g.fillStyle = 'rgba(255,255,255,.08)'; g.fillRect(0, o.mirror ? Math.round(mid) : H - 1, W, 1);
      if (o.mirror) {
        g.fillStyle = color;
        for (var j = 0; j <= upto; j++) {
          var x = Math.round(j / (n - 1) * (W - 1)), a = Math.max(0.5, (vals[j] / mx) * (H / 2 - 1));
          g.globalAlpha = 0.35 + 0.65 * (vals[j] / mx); g.fillRect(x, mid - a, 1, a * 2);
        }
        g.globalAlpha = 1;
      } else {
        g.beginPath();
        for (var q = 0; q <= upto; q++) { var px = q / (n - 1) * W, py = H - 2 - (vals[q] / mx) * (H - 4); if (q) g.lineTo(px, py); else g.moveTo(px, py); }
        g.lineJoin = 'round'; g.strokeStyle = color; g.globalAlpha = 0.25; g.lineWidth = 3; g.stroke(); g.globalAlpha = 1; g.lineWidth = 1; g.stroke();
      }
      if (k < 1) { var hx = upto / (n - 1) * W; g.fillStyle = '#fff'; g.fillRect(hx - 1, 0, 2, H); }   // the write head while it draws on
    }
    tween(o.ms || 900, draw);
    onResize(cv, function () { draw(1); });
  }

  // particle ribbon: rises from a bright tip low-left and fans out to the upper right (the reference's green wave)
  function wave(cv, o) {
    o = o || {};
    var color = o.color || '#3dff8f', N = o.count || (lite() ? 800 : 1600), S = 6;
    var P = new Float32Array(N * S), seed = 7;
    function rnd() { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }
    for (var i = 0; i < N; i++) {
      var b = i * S, v = rnd() * 2 - 1;
      P[b] = rnd();                                               // u: 0..1 along the ribbon
      P[b + 1] = v * Math.pow(Math.abs(v), 0.8);                  // v: across, denser near the middle
      P[b + 2] = 0.018 + rnd() * 0.03;                            // speed (ribbon lengths / s)
      P[b + 3] = rnd() * 6.283;                                   // phase
      P[b + 4] = rnd() < 0.16 ? 1 : 0;                            // white speck
      P[b + 5] = rnd() < 0.18 ? 2 : 1.3;                          // size
    }
    var f = fit(cv), T = 0, rgb = hex(color);
    function hex(c) { var m = /^#?([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(c) || [0, 'ff', 'ff', 'ff']; return [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)]; }
    function at(u, v, ph) {
      var W = f.W, H = f.H, rise = Math.pow(u, 2.1), cy = H * (0.86 - 0.74 * rise), spread = H * (0.01 + 0.34 * Math.pow(u, 1.4));
      return [W * (0.04 + 0.96 * u), cy + v * spread + Math.sin(T * 0.8 + ph + u * 5) * spread * 0.09];
    }
    function draw() {
      var g = f.g, W = f.W, H = f.H;
      if (!g) return;
      g.clearRect(0, 0, W, H);
      g.globalCompositeOperation = 'lighter';
      g.lineWidth = 1; g.strokeStyle = 'rgba(' + rgb.join(',') + ',.11)';     // a few hair strands through the fan
      g.lineCap = 'round';                                        // a soft glow down the spine
      for (var gl = 0; gl < 2; gl++) {
        g.lineWidth = gl ? 4 : 14; g.strokeStyle = 'rgba(' + rgb.join(',') + (gl ? ',.1)' : ',.05)'); g.beginPath();
        for (var c = 0; c <= 40; c++) { var sp = at(c / 40, 0, 0); if (c) g.lineTo(sp[0], sp[1]); else g.moveTo(sp[0], sp[1]); }
        g.stroke();
      }
      g.lineWidth = 1; g.strokeStyle = 'rgba(' + rgb.join(',') + ',.11)';
      for (var s = -9; s <= 9; s++) {
        g.beginPath();
        for (var k = 0; k <= 40; k++) { var p = at(k / 40, s / 9.5, s); if (k) g.lineTo(p[0], p[1]); else g.moveTo(p[0], p[1]); }
        g.stroke();
      }
      for (var pass = 0; pass < 3; pass++) {
        g.fillStyle = pass === 2 ? '#ffffff' : 'rgb(' + rgb.join(',') + ')';
        g.globalAlpha = pass === 0 ? 0.5 : pass === 1 ? 1 : 0.8;
        for (var i = 0; i < N; i++) {
          var b = i * S, u = P[b], v = P[b + 1], white = P[b + 4] === 1 || u < 0.06, edge = Math.abs(v) > 0.6;
          if ((pass === 2) !== white || (pass === 0) !== (edge && !white)) continue;
          var q = at(u, v, P[b + 3]), z = P[b + 5] * (u < 0.1 ? 1.5 : 1);
          if (q[0] < 0 || q[0] > W || q[1] < 0 || q[1] > H) continue;
          g.fillRect(q[0], q[1], z, z);
        }
      }
      g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
      var tip = at(0.004, 0, 0), gr = g.createRadialGradient(tip[0], tip[1], 0, tip[0], tip[1], 26);  // the bright tip
      gr.addColorStop(0, 'rgba(255,255,240,.9)'); gr.addColorStop(0.25, 'rgba(' + rgb.join(',') + ',.35)'); gr.addColorStop(1, 'rgba(' + rgb.join(',') + ',0)');   // fade in its own colour: a black stop leaves a grey ring on light panels
      g.fillStyle = gr; g.fillRect(tip[0] - 26, tip[1] - 26, 52, 52);
    }
    function step(t, dt) {
      dt = Math.min(dt || 16.7, 100) / 1000; T += dt;
      for (var i = 0; i < N; i++) { var b = i * S; P[b] += P[b + 2] * dt; if (P[b] > 1) P[b] -= 1; }
      draw();
    }
    draw();
    onResize(cv, function () { f = fit(cv); draw(); });
    var stop = still() ? function () {} : loop(step, { el: cv, fps: 30 });
    return { stop: stop, draw: draw };
  }

  w.HUD = { still: still, calm: calm, lite: lite, dpr: dpr, loop: loop, visible: visible, tween: tween, roll: roll, observe: observe, spark: spark, wave: wave, fit: fit };
})();
