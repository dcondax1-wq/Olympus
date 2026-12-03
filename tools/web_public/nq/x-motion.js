/* DASH v6 motion layer (dash-motion 2026-12-03): one timing + one switch for the whole NQ deck. window.NQX.motion:
 *   tick(el, from, to, o)   odometer tick: changed digits roll to the new value (~320 ms), ends as plain textContent = the exact new value
 *   tilt(el, o)             touch / gyro 3D tilt for a card (CSS perspective; --nqm-rx/--nqm-ry/--nqm-gx/--nqm-gy for design's glare); returns off()
 *   press(el)               press state (scale + rim) on pointer down; [data-press] anywhere gets it for free
 *   spring(o)               a damped spring (from, to, k, c, m, onUpdate, onDone); returns cancel()
 *   section(el, dir)        a section's entry (dir -1 / 0 / 1); frame calls it on a tab change
 *   mode() / set(m) / low() 'auto' | 'full' | 'low' (saved in localStorage 'nqx.motion'); low() = what lanes check before any loop
 *   toggle(el)              draws the Auto / Full / Low switch (System lane places it)
 *   gyro()                  asks iOS for motion access (call from a tap); later tilts use it
 * Low = the user chose Low, or Auto + (prefers-reduced-motion, Save-Data, <= 2 GB / <= 2 cores, battery saver hint). In low: no tilt, no
 * spring, tick jumps, html[data-motion=low] stops CSS motion and blur. window 'nqx:motion' {mode, low} on every change.
 * ES5 for Safari 16, textContent only, no timers left running, rAF only while something moves. */
(function () {
  'use strict';
  var w = window, d = document, html = d.documentElement;
  w.NQX = w.NQX || {};
  if (w.NQX.motion) return;

  var KEY = 'nqx.motion', MODES = ['auto', 'full', 'low'];
  var DUR = { fast: 200, base: 280, slow: 350, tick: 320 };
  var mq = w.matchMedia ? w.matchMedia('(prefers-reduced-motion: reduce)') : null;

  function load() { try { var v = w.localStorage.getItem(KEY); return MODES.indexOf(v) >= 0 ? v : 'auto'; } catch (e) { return 'auto'; } }
  function save(v) { try { w.localStorage.setItem(KEY, v); } catch (e) { /* private mode: this visit only */ } }
  var setting = load();

  function weak() {
    var n = w.navigator || {};
    try { if (n.connection && n.connection.saveData) return true; } catch (e) { /* no */ }
    if (typeof n.deviceMemory === 'number' && n.deviceMemory <= 2) return true;
    if (typeof n.hardwareConcurrency === 'number' && n.hardwareConcurrency > 0 && n.hardwareConcurrency <= 2) return true;
    return false;
  }
  function reduced() { return !!(mq && mq.matches); }
  function low() { return setting === 'low' || (setting === 'auto' && (reduced() || weak())); }

  function apply() {
    var l = low();
    html.setAttribute('data-motion', l ? 'low' : 'full');
    // design's own switches (x-design v6): x-calm stops every loop, x-lowpower drops the glass blur
    if (html.classList) { html.classList.toggle('x-calm', l); html.classList.toggle('x-lowpower', l); }
    try { w.dispatchEvent(new CustomEvent('nqx:motion', { detail: { mode: setting, low: l } })); } catch (e) { /* old */ }
    if (l) killTilts();
  }
  function set(m) {
    if (MODES.indexOf(m) < 0) return setting;
    setting = m; save(m); apply(); syncToggles(); return setting;
  }
  if (mq) { var ch = function () { if (setting === 'auto') apply(); }; if (mq.addEventListener) mq.addEventListener('change', ch); else if (mq.addListener) mq.addListener(ch); }

  /* ---------- easing + one rAF loop for everything that moves ---------- */
  function easeOut(t) { return 1 - Math.pow(1 - t, 3); }
  var jobs = [], raf = 0;
  function now() { return (w.performance && w.performance.now) ? w.performance.now() : Date.now(); }
  function loop() {
    raf = 0; var t = now(), keep = [];
    for (var i = 0; i < jobs.length; i++) { var j = jobs[i]; if (j.dead) continue; var more = false; try { more = j.step(t); } catch (e) { more = false; } if (more) keep.push(j); else j.dead = true; }
    jobs = keep; if (jobs.length) raf = w.requestAnimationFrame(loop);
  }
  function run(step) { var j = { step: step, dead: false }; jobs.push(j); if (!raf) raf = w.requestAnimationFrame(loop); return function () { j.dead = true; }; }

  /* ---------- odometer tick ---------- */
  function decimals(x) { var s = String(x), i = s.indexOf('.'); return i < 0 ? 0 : Math.min(4, s.length - i - 1); }
  function fmtOf(to, o) {
    if (o && typeof o.format === 'function') return o.format;
    var dp = decimals(to);
    return function (v) { return Number(v).toFixed(dp); };
  }
  var DIG = /[0-9]/;
  function tick(el, from, to, o) {
    if (!el) return;
    o = o || {};
    var f = fmtOf(to, o);
    var a = typeof from === 'string' ? from : (from == null || isNaN(from) ? '' : f(from));
    var b = typeof to === 'string' ? to : (to == null || isNaN(to) ? '—' : f(to));
    if (el.__nqmT) { el.__nqmT(); el.__nqmT = null; }
    var dir = 0;
    if (typeof from === 'number' && typeof to === 'number') dir = to > from ? 1 : to < from ? -1 : 0;
    if (low() || !a || a === b || !w.requestAnimationFrame) { el.textContent = b; return; }
    // right-align the two strings, roll only the digit columns that changed
    var n = Math.max(a.length, b.length), A = pad(a, n), B = pad(b, n);
    el.textContent = '';
    var sr = d.createElement('span'); sr.className = 'nqm-sr'; sr.textContent = b; el.appendChild(sr);
    var vis = d.createElement('span'); vis.className = 'nqm-odo'; vis.setAttribute('aria-hidden', 'true'); el.appendChild(vis);
    var strips = [];
    for (var i = 0; i < n; i++) {
      var ca = A.charAt(i), cb = B.charAt(i);
      if (cb === ' ') continue;
      if (ca !== cb && DIG.test(cb)) {
        var col = d.createElement('span'); col.className = 'nqm-col';
        var st = d.createElement('span'); st.className = 'nqm-strip';
        var seq = digits(DIG.test(ca) ? +ca : (dir < 0 ? 9 : 0), +cb, dir);
        for (var k = 0; k < seq.length; k++) { var g = d.createElement('span'); g.textContent = String(seq[k]); st.appendChild(g); }
        col.appendChild(st); vis.appendChild(col); strips.push({ st: st, steps: seq.length - 1 });
      } else { var c = d.createElement('span'); c.textContent = cb; vis.appendChild(c); }
    }
    if (dir) el.setAttribute('data-nqm-dir', dir > 0 ? 'up' : 'down');
    var t0 = now(), dur = o.duration || DUR.tick;
    var stop = run(function (t) {
      var p = Math.min(1, (t - t0) / dur), e = easeOut(p);
      for (var s = 0; s < strips.length; s++) strips[s].st.style.transform = 'translateY(' + (-e * strips[s].steps) + 'em)';
      if (p >= 1) { done(); return false; }
      return true;
    });
    function done() { el.__nqmT = null; el.textContent = b; setTimeout(function () { el.removeAttribute('data-nqm-dir'); }, 400); }
    el.__nqmT = function () { stop(); done(); };
  }
  function pad(s, n) { while (s.length < n) s = ' ' + s; return s; }
  function digits(a, b, dir) {   // the digits a column passes through: up rolls forward, down rolls back, never more than 10
    var out = [a], x = a, guard = 0;
    if (a === b) return [a, b];
    while (x !== b && guard++ < 10) { x = dir < 0 ? (x + 9) % 10 : (x + 1) % 10; out.push(x); }
    return out;
  }

  /* ---------- spring ---------- */
  function spring(a, b) {   // spring({from, to, onUpdate}) or spring(el, {from, to, prop: 'x' | 'scrollLeft'})
    var o = a || {};
    if (a && a.nodeType === 1) {
      var el = a, prop = (b && b.prop) || 'x'; o = {}; for (var k in (b || {})) o[k] = b[k];
      var user = o.onUpdate;
      o.onUpdate = function (x) { if (prop === 'scrollLeft') el.scrollLeft = x; else el.style.transform = 'translateX(' + x.toFixed(2) + 'px)'; if (user) user(x); };
    }
    var x = +o.from || 0, to = +o.to || 0, v = +o.velocity || 0, k = o.stiffness || 260, c = o.damping || 22, m = o.mass || 1;
    var up = o.onUpdate || function () {}, fin = o.onDone || function () {};
    if (low() || !w.requestAnimationFrame) { up(to); fin(to); return function () {}; }
    var last = now();
    return run(function (t) {
      var dt = Math.min(0.064, (t - last) / 1000); last = t;
      var steps = 4, h = dt / steps;
      for (var i = 0; i < steps; i++) { var a = (-k * (x - to) - c * v) / m; v += a * h; x += v * h; }
      if (Math.abs(v) < 0.01 && Math.abs(x - to) < 0.001) { up(to); fin(to); return false; }
      up(x); return true;
    });
  }

  /* ---------- tilt (touch / mouse / gyro) ---------- */
  var tilts = [], gyroOn = false, gyroAsked = false, gx = 0, gy = 0, io = null;
  function seen(el) { return el.__nqmVis !== false; }
  function tilt(el, o) {
    if (!el || el.__nqmTilt) return function () {};
    o = o || {};
    var max = o.max || 6, T = { el: el, rx: 0, ry: 0, trx: 0, try_: 0, touching: false, stop: null };
    el.classList.add('nqm-tilt');
    function aim(rx, ry) {
      T.trx = rx; T.try_ = ry;
      if (T.stop) return;
      T.stop = run(function () {
        T.rx += (T.trx - T.rx) * 0.18; T.ry += (T.try_ - T.ry) * 0.18;
        var s = el.style; s.setProperty('--nqm-rx', T.rx.toFixed(2) + 'deg'); s.setProperty('--nqm-ry', T.ry.toFixed(2) + 'deg');
        s.setProperty('--nqm-gx', (50 + T.ry * 6).toFixed(1) + '%'); s.setProperty('--nqm-gy', (50 - T.rx * 6).toFixed(1) + '%');
        if (Math.abs(T.trx - T.rx) < 0.02 && Math.abs(T.try_ - T.ry) < 0.02) { T.stop = null; return false; }
        return true;
      });
    }
    T.aim = aim;
    var R = null;   // the card's flat rect while the pointer is on it: a turned card's corner must not slip out from under the finger
    function inside(e) { return R && e.clientX >= R.left && e.clientX <= R.right && e.clientY >= R.top && e.clientY <= R.bottom; }
    function mv(e) {
      if (low()) return;
      if (!R) { var t = el.style.transform; el.style.transform = 'none'; R = el.getBoundingClientRect(); el.style.transform = t; }
      if (!R.width || !R.height) return;
      var px = Math.max(-0.5, Math.min(0.5, (e.clientX - R.left) / R.width - 0.5)), py = Math.max(-0.5, Math.min(0.5, (e.clientY - R.top) / R.height - 0.5));
      T.touching = true; aim(-py * 2 * max, px * 2 * max);
    }
    function docMv(e) { if (inside(e)) mv(e); else out(); }
    function out() { R = null; T.touching = false; d.removeEventListener('pointermove', docMv, true); aim(0, 0); }
    function leave(e) { if (e.pointerType === 'mouse' && inside(e)) { d.addEventListener('pointermove', docMv, { passive: true, capture: true }); return; } out(); }
    el.addEventListener('pointermove', mv, { passive: true });
    el.addEventListener('pointerdown', mv, { passive: true });
    el.addEventListener('pointerleave', leave, { passive: true });
    el.addEventListener('pointercancel', out, { passive: true });
    el.addEventListener('pointerup', out, { passive: true });
    d.addEventListener('scroll', function () { if (T.touching) out(); }, { passive: true });
    T.off = function () {
      out(); el.removeEventListener('pointermove', mv); el.removeEventListener('pointerdown', mv); el.removeEventListener('pointerleave', leave);
      el.removeEventListener('pointercancel', out); el.removeEventListener('pointerup', out);
      if (T.stop) T.stop(); el.classList.remove('nqm-tilt'); ['--nqm-rx', '--nqm-ry', '--nqm-gx', '--nqm-gy'].forEach(function (p) { el.style.removeProperty(p); });
      el.__nqmTilt = null; tilts = tilts.filter(function (x) { return x !== T; }); if (io) io.unobserve(el);
    };
    T.max = max; el.__nqmTilt = T; tilts.push(T);
    if (!io && w.IntersectionObserver) io = new w.IntersectionObserver(function (es) { es.forEach(function (e) { e.target.__nqmVis = e.isIntersecting; }); });
    if (io) io.observe(el);
    if (gyroOn) listenGyro();
    return T.off;
  }
  function killTilts() { tilts.forEach(function (T) { if (T.stop) { T.stop(); T.stop = null; } T.rx = T.ry = 0; T.el.style.setProperty('--nqm-rx', '0deg'); T.el.style.setProperty('--nqm-ry', '0deg'); }); }
  var gyroBound = false, gyroPending = false;
  function onOrient(e) {
    if (low() || e.beta == null) return;
    gx = Math.max(-1, Math.min(1, (e.gamma || 0) / 30)); gy = Math.max(-1, Math.min(1, ((e.beta || 0) - 45) / 30));
    if (gyroPending) return; gyroPending = true;
    w.requestAnimationFrame(function () {
      gyroPending = false;
      for (var i = 0; i < tilts.length; i++) { var T = tilts[i]; if (!T.touching && seen(T.el)) T.aim(-gy * T.max * 0.6, gx * T.max * 0.6); }
    });
  }
  function listenGyro() { if (gyroBound || !('DeviceOrientationEvent' in w)) return; gyroBound = true; w.addEventListener('deviceorientation', onOrient, { passive: true }); }
  function gyro() {   // iOS asks once, from a tap; elsewhere the events just come
    var DOE = w.DeviceOrientationEvent;
    if (!DOE) return Promise.resolve(false);
    if (typeof DOE.requestPermission === 'function') {
      if (gyroAsked) return Promise.resolve(gyroOn); gyroAsked = true;
      return DOE.requestPermission().then(function (r) { gyroOn = r === 'granted'; if (gyroOn) listenGyro(); return gyroOn; }, function () { return false; });
    }
    gyroOn = true; listenGyro(); return Promise.resolve(true);
  }
  // non-iOS phones send orientation without asking: tilt follows the phone as soon as a card asks for tilt
  if (w.DeviceOrientationEvent && typeof w.DeviceOrientationEvent.requestPermission !== 'function' && /Mobi|Android/i.test((w.navigator || {}).userAgent || '')) gyroOn = true;
  // a hidden tab gets no rAF, so nothing runs while hidden; a tick finishes on its first frame back

  /* ---------- press ---------- */
  function pressOn(e) {
    var t = e.target && e.target.closest ? e.target.closest('[data-press], .nqm-press') : null;
    if (!t || t.disabled) return;
    t.classList.add('nqm-down');
    var up = function () { t.classList.remove('nqm-down'); d.removeEventListener('pointerup', up, true); d.removeEventListener('pointercancel', up, true); };
    d.addEventListener('pointerup', up, true); d.addEventListener('pointercancel', up, true);
  }
  d.addEventListener('pointerdown', pressOn, { passive: true, capture: true });
  function press(el) { if (el) el.classList.add('nqm-press'); return el; }

  /* ---------- section entry ---------- */
  function section(el, dir, o3) {   // section(el, dir) or section(fromEl, toEl, {dir}); returns a Promise that ends with the entry
    if (el && dir && dir.nodeType === 1) { el = dir; dir = (o3 && o3.dir) || 0; }
    if (typeof Promise !== 'function') { enter(el, dir); return undefined; }
    return new Promise(function (res) { enter(el, dir, res); });
  }
  function enter(el, dir, res) {
    res = res || function () {};
    if (!el || low()) { res(); return; }
    var c = dir > 0 ? 'nqm-in-r' : dir < 0 ? 'nqm-in-l' : 'nqm-in';
    el.classList.remove('nqm-in', 'nqm-in-l', 'nqm-in-r'); void el.offsetWidth; el.classList.add(c);
    var t = setTimeout(clean, DUR.slow + 80);
    function clean() { clearTimeout(t); el.classList.remove(c); el.removeEventListener('animationend', clean); res(); }
    el.addEventListener('animationend', clean);
  }

  /* ---------- the switch ---------- */
  var toggles = [];
  function syncToggles() {
    toggles = toggles.filter(function (g) { return g.isConnected !== false; });
    toggles.forEach(function (g) { [].forEach.call(g.querySelectorAll('button'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-m') === setting ? 'true' : 'false'); }); var n = g.querySelector('.nqm-why'); if (n) n.textContent = why(); });
  }
  function why() {
    if (setting === 'low') return 'Low: still screens, longest battery';
    if (setting === 'full') return 'Full: 3D, tilt and motion';
    return low() ? 'Auto: this phone asks for less motion' : 'Auto: full motion here';
  }
  function toggle(el) {
    if (!el) return null;
    var g = d.createElement('div'); g.className = 'nqm-switch'; g.setAttribute('role', 'group'); g.setAttribute('aria-label', 'Motion');
    var row = d.createElement('div'); row.className = 'nqm-seg';
    [['auto', 'Auto'], ['full', 'Full'], ['low', 'Low']].forEach(function (p) {
      var b = d.createElement('button'); b.type = 'button'; b.setAttribute('data-m', p[0]); b.setAttribute('data-press', ''); b.textContent = p[1];
      b.addEventListener('click', function () { set(p[0]); }); row.appendChild(b);
    });
    var n = d.createElement('div'); n.className = 'nqm-why';
    g.appendChild(row); g.appendChild(n); el.appendChild(g); toggles.push(g); syncToggles(); return g;
  }

  w.NQX.motion = {
    DUR: DUR, tick: tick, tilt: tilt, press: press, spring: spring, section: section, gyro: gyro, toggle: toggle,
    mode: function () { return setting; }, set: set, low: low, reduced: reduced, run: run
  };
  apply();
})();
