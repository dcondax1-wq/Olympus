/* ATMOS 3D (fx10 lane 8). Auto-mounts on <body data-atmos>. One fixed canvas, ~2D-projected 3D particle field.
   Reads: window.NQ_DECK.hero.today (closed $) + event 'nq:deck'. Never invents numbers: no deck -> calm violet.
   API: window.ATMOS = { mood(name|null), pause() }. Off: prefers-reduced-motion, localStorage jfx/oly.fx = 'off' -> CSS-only gradient. */
(function () {
  'use strict';
  var d = document, W = window;
  if (W.ATMOS) return;
  function ls(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function reduced() { try { return W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } }
  function off() { return reduced() || ls('jfx') === 'off' || ls('oly.fx') === 'off'; }
  var cv, cx, w = 0, h = 0, dpr = 1, raf = 0, vis = true, run = false, cssOnly = false;
  var N = 260, P = [], forced = null, mood = 'calm', tint = [122, 125, 128], tgt = [122, 125, 128], pulse = 0;
  var scrollY = 0, dolly = 0, t0 = 0, ptr = { x: 0.5, y: 0.3 }, par = { x: 0, y: 0 };
  var MOODS = { calm: [122, 125, 128], win: [119, 219, 137], loss: [255, 82, 64] };

  function seed() {
    P = [];
    for (var i = 0; i < N; i++) P.push({ x: (Math.random() - 0.5) * 2.4, y: (Math.random() - 0.5) * 3.2, z: Math.random(), g: Math.random() < 0.22, s: 0.6 + Math.random() * 1.6, p: Math.random() * 6.28 });
  }
  function size() {
    var nd = PF ? PF.dpr() : Math.min(2, W.devicePixelRatio || 1);
    var nw = innerWidth, nh = innerHeight;
    if (nw === w && nh === h && nd === dpr) return;
    dpr = nd;
    w = nw; h = nh; cv.width = Math.round(w * dpr * 0.75); cv.height = Math.round(h * dpr * 0.75); // 0.75 render scale: cheap, it is soft anyway
  }
  function readMood() {
    var m = 'calm', D = W.NQ_DECK, t = D && D.hero ? D.hero.today : null;
    if (typeof t === 'number' && isFinite(t)) m = t > 0 ? 'win' : t < 0 ? 'loss' : 'calm';
    setMood(m);
  }
  function setMood(m) {
    if (forced) m = forced;
    if (m !== mood) { mood = m; if (m === 'win') pulse = 1; }
    tgt = MOODS[mood] || MOODS.calm;
    if (cv) cv.setAttribute('data-mood', mood);
  }
  // day-olyperf: on OlyPerf's ONE shared loop (olympus/perf.js) at 30 fps (soft ambient: the same look for half the work; lite: one still
  // frame with half the motes and a softer buffer); its own rAF without perf.js. Never a frame while hidden or off screen.
  var PF = W.OlyPerf, stopPF = null;
  function lite() { return !!(PF && PF.tier !== 'full'); }
  function frame(now) {
    if (PF) { if (!run || !vis || d.hidden) { stopPF = null; return false; } }
    else { raf = 0; if (!run || !vis || d.hidden) return; raf = requestAnimationFrame(frame); }
    draw(now);
  }
  function draw(now) {
    var t = (now - t0) / 1000;
    for (var k = 0; k < 3; k++) tint[k] += (tgt[k] - tint[k]) * 0.04;
    scrollY += ((W.pageYOffset || 0) - scrollY) * 0.1;
    dolly = scrollY / 900; // camera dolly: scrolling flies you forward through the field
    par.x += (ptr.x - 0.5 - par.x) * 0.05; par.y += (ptr.y - 0.5 - par.y) * 0.05;
    pulse *= 0.985;
    var wd = cv.width, ht = cv.height, s = Math.min(wd, ht * 0.9) * 0.9;
    cx.globalCompositeOperation = 'source-over';
    cx.clearRect(0, 0, wd, ht);
    // nebula: 3 soft drifting blobs (violet / gold / mood)
    var r = tint[0] | 0, g = tint[1] | 0, b = tint[2] | 0, al = 0.34 + pulse * 0.25;
    blob(wd * (0.25 + 0.1 * Math.sin(t * 0.13)), ht * (0.2 + 0.05 * Math.cos(t * 0.1)) - dolly * 20, wd * 0.8, r, g, b, al);
    blob(wd * (0.85 + 0.06 * Math.cos(t * 0.11)), ht * (0.7 + 0.06 * Math.sin(t * 0.09)), wd * 0.7, 241, 193, 75, mood === "loss" ? 0 : 0.12);
    if (mood === 'win') blob(wd * 0.5, ht * (0.05 + 0.02 * Math.sin(t * 0.6)), wd * 1.1, 119, 219, 137, 0.1 + pulse * 0.22); // aurora
    cx.globalCompositeOperation = 'lighter';
    for (var i = 0, nP = lite() ? P.length >> 1 : P.length; i < nP; i++) {
      var p = P[i], z = (p.z - dolly * 0.35 + 64) % 1, f = 1 / (0.12 + z * 1.1); // z 0 = near
      var sx = wd / 2 + (p.x + par.x * 0.5) * s * f * 0.35 + Math.sin(t * 0.2 + p.p) * 6;
      var sy = ht / 2 + (p.y + par.y * 0.5) * s * f * 0.35 + (mood === 'loss' ? -((t * 18 + p.p * 50) % 120) * (1 - z) : 0);
      if (sx < -20 || sx > wd + 20 || sy < -20 || sy > ht + 20) continue;
      var a = Math.min(1, (1 - z) * 1.4) * Math.min(1, z * 8) * 0.8, rad = p.s * f * 0.9 * dpr * 0.75;
      var c = p.g ? '241,193,75' : mood === 'loss' && (i & 3) === 0 ? '255,110,60' : r + ',' + g + ',' + b;
      cx.fillStyle = 'rgba(' + c + ',' + a.toFixed(3) + ')';
      cx.beginPath(); cx.arc(sx, sy, rad < 0.9 ? 0.9 : rad, 0, 6.283); cx.fill();
    }
  }
  function blob(x, y, rad, r, g, b, a) {
    var gr = cx.createRadialGradient(x, y, 0, x, y, rad);
    gr.addColorStop(0, 'rgba(' + r + ',' + g + ',' + b + ',' + a + ')'); gr.addColorStop(1, 'rgba(' + r + ',' + g + ',' + b + ',0)');
    cx.fillStyle = gr; cx.fillRect(x - rad, y - rad, rad * 2, rad * 2);
  }
  function go() {
    if (!run || !vis || d.hidden) return;
    if (PF && lite()) { draw(performance.now()); return; }          // lite / off: the field holds still (one frame); full: it drifts
    if (PF) { if (!stopPF) stopPF = PF.raf(frame, { fps: 30 }); return; }
    if (!raf) raf = requestAnimationFrame(frame);
  }
  function stop() { if (raf) cancelAnimationFrame(raf); raf = 0; if (stopPF) { stopPF(); stopPF = null; } }

  // light on glass cards: --lx/--ly (px inside the card), --la 0..1. rAF-batched, only cards near the pointer are written.
  var lit = [], lp = null, lraf = 0;
  function light(x, y) { lp = [x, y]; if (!lraf) lraf = requestAnimationFrame(applyLight); }
  function applyLight() {
    lraf = 0; if (!lp) return;
    lit = d.querySelectorAll('.glass-lit');
    for (var i = 0; i < lit.length; i++) {
      var e = lit[i], r = e.getBoundingClientRect();
      if (r.bottom < 0 || r.top > innerHeight) continue;
      var dx = lp[0] < r.left ? r.left - lp[0] : lp[0] > r.right ? lp[0] - r.right : 0, dy = lp[1] < r.top ? r.top - lp[1] : lp[1] > r.bottom ? lp[1] - r.bottom : 0;
      var dist = Math.sqrt(dx * dx + dy * dy), a = Math.max(0, 1 - dist / 220);
      e.style.setProperty('--lx', (lp[0] - r.left).toFixed(0) + 'px'); e.style.setProperty('--ly', (lp[1] - r.top).toFixed(0) + 'px'); e.style.setProperty('--la', a.toFixed(2));
    }
  }
  function ptrMove(ev) { var t = ev.touches ? ev.touches[0] : ev; if (!t) return; ptr.x = t.clientX / innerWidth; ptr.y = t.clientY / innerHeight; if (!off()) light(t.clientX, t.clientY); }
  function ptrEnd() { lp = null; d.querySelectorAll('.glass-lit').forEach(function (e) { e.style.setProperty('--la', '0'); }); }

  function mount() {
    if (!d.body || !d.body.hasAttribute('data-atmos') || cv) return;
    cv = d.createElement('canvas'); cv.className = 'atmos-cv'; cv.setAttribute('aria-hidden', 'true');
    d.body.insertBefore(cv, d.body.firstChild);
    try { cx = cv.getContext('2d', { alpha: true }); } catch (e) { cx = null; }
    readMood();
    if (off() || !cx) { cssOnly = true; cv.className += ' atmos-css'; } else {
      N = (navigator.hardwareConcurrency || 4) <= 4 ? 230 : 340;
      seed(); size(); t0 = performance.now(); run = true;
      addEventListener('resize', size, { passive: true });
      if ('IntersectionObserver' in W) new IntersectionObserver(function (en) { vis = en[0].isIntersecting; vis ? go() : stop(); }).observe(cv);
      d.addEventListener('visibilitychange', function () { d.hidden ? stop() : go(); });
      if (PF) PF.on(function () { stop(); size(); go(); });   // tier change: new frame cap, motes and buffer
      go();
    }
    addEventListener('pointermove', ptrMove, { passive: true });
    addEventListener('touchmove', ptrMove, { passive: true }); addEventListener('touchstart', ptrMove, { passive: true });
    addEventListener('touchend', ptrEnd, { passive: true }); addEventListener('pointerleave', ptrEnd);
    addEventListener('nq:deck', readMood);
  }
  W.ATMOS = { mood: function (m) { forced = m || null; setMood(m || 'calm'); if (!m) readMood(); }, pause: function () { run = false; stop(); }, css: function () { return cssOnly; } };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', mount); else mount();
})();
