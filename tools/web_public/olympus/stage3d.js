/* OLYMPUS STAGE 3D (night-dash3dA 2026-12-07, owner: "tons of stuff 3D, every dashboard, things spinning, moving, all the effects").
 * The one small engine room behind the dashboard scenes (gate/temple3d.js, business/vault3d.js, kalshi/k8orb3d.js, nq/deck3d.js), so each
 * scene is only its own geometry. A classic script; a page adds it after its load event (never on the first paint):
 *   OLY_STAGE3D.mount(box, { name, canvas?, near?, build(T, k) -> scene, fallback(why) })  -> handle { state(), kick(), data(d) }
 *     build   called once three r160 (../jarvis/three.module.min.js) is in, with k = { T, renderer, canvas, box, still, dpr(), W, H, tilt {x, y},
 *             kick(), tap(fn(x, y, e)) }; returns { frame(t, dt) -> keepGoing, resize(W, H), data(d)?, busy()? }
 *     fallback(why)  the 2D picture (why: 'flat' = LITE / 3D Off / ?3d=off, 'nowebgl', 'import', 'build', 'lost'); the page's own HTML stays right
 * Rules (the same for every scene, so the tests check them once):
 *   - lazy: three is imported only when the box is within 200 px of the screen (IntersectionObserver), then on idle;
 *   - flat: OLYMPUS.fx() 'off' or OLYMPUS.lite() (LITE, the auto-LITE too), localStorage jfx = 'off' (3D Off) / 'low' (LITE), ?3d=off, no WebGL -> fallback;
 *   - still: prefers-reduced-motion = the final pose drawn once (scenes read k.still), no loop;
 *   - runs only while on screen and the tab is visible; pixel ratio <= 2 (1.5 on a phone wider than 3x);
 *   - auto step-down on low FPS: under 40 fps -> pixel ratio 1; still under 24 at 1 -> 30 fps cap; under 15 -> one still frame ('still:fps');
 *   - tilt: the phone's tilt when the browser already sends it (no permission prompt), else the finger / pointer over the box;
 *   - a lost WebGL context -> fallback('lost'). Never throws into the page. window.OLY_STAGE3D.list() = every handle's state (tests). */
(function () {
  'use strict';
  if (window.OLY_STAGE3D) return;
  var D = document, W = window, me = D.currentScript;
  var THREE_URL = new URL('../jarvis/three.module.min.js', (me && me.src) || location.href).href;
  var handles = [], threeP = null;

  function q(name) { try { return new URLSearchParams(location.search).get(name); } catch (e) { return null; } }
  function flatWhy() {
    var O = W.OLYMPUS, rmAuto = false;
    try { rmAuto = reduced() && !!O && !!O.chosen && !O.chosen() && !D.documentElement.getAttribute('data-oly-auto'); } catch (e) { rmAuto = false; }
    try {
      if (O && O.fx && O.fx() === 'off') return 'flat';
      // LITE = flat, except the kit's own automatic 'low' for reduced motion (nothing chosen): that phone gets the still 3D frame instead
      if (O && O.lite && O.lite() && !rmAuto) return 'flat';
    } catch (e) { /* kit missing */ }
    try { var j = String(W.localStorage.getItem('jfx') || '').replace(/"/g, ''); if (j === 'off' || (j === 'low' && !rmAuto && !reduced())) return 'flat'; } catch (e) { /* private mode */ }   // 3D Off, or LITE picked in Jarvis
    if (D.documentElement.getAttribute('data-oly-lite') === '1' && !rmAuto) return 'flat';
    if (q('3d') === 'off') return 'flat';
    return '';
  }
  function reduced() { try { return W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } }
  var glOk = null;
  function webgl() {
    if (glOk !== null) return glOk;
    if (!(W.WebGLRenderingContext || W.WebGL2RenderingContext)) return (glOk = false);
    try { var c = D.createElement('canvas'), g = c.getContext('webgl2') || c.getContext('webgl'); glOk = !!g; var lx = g && g.getExtension('WEBGL_lose_context'); if (lx) lx.loseContext(); } catch (e) { glOk = false; }
    return glOk;
  }
  function three() { if (!threeP) threeP = import(THREE_URL); return threeP; }
  function idle(fn) { if (W.requestIdleCallback) W.requestIdleCallback(fn, { timeout: 1200 }); else setTimeout(fn, 120); }

  function mount(box, o) {
    if (!box || box.__stage3d) return box && box.__stage3d;
    o = o || {};
    var S = { name: o.name || box.id || 'scene', mode: 'wait', frames: 0, fps: 0, dpr: 0, cap: 0, err: null, onScreen: false, started: false };
    var still = reduced(), sc = null, R = null, cv = null, raf = 0, t0 = 0, last = 0, fpsN = 0, fpsT = 0, slow = 0, lastDraw = 0, pending = null;
    var tilt = { x: 0, y: 0, tx: 0, ty: 0 }, taps = [];
    var H = { state: function () { return { name: S.name, mode: S.mode, frames: S.frames, fps: S.fps, dpr: S.dpr, cap: S.cap, still: still, err: S.err }; },
      kick: kick, data: function (d) { pending = d; if (sc && sc.data) { try { sc.data(d); } catch (e) { S.err = String(e && e.message); } kick(); } } };
    box.__stage3d = H; handles.push(H);

    function fallback(why) {
      S.mode = '2d:' + why; box.setAttribute('data-s3d', '2d');
      if (cv) cv.hidden = true;
      try { if (o.fallback) o.fallback(why); } catch (e) { S.err = String(e && e.message); }
    }
    function start() {
      if (S.started) return; S.started = true;
      var why = flatWhy();
      if (why) { fallback(why); return; }
      if (!webgl()) { fallback('nowebgl'); return; }
      S.mode = 'loading';
      idle(function () {
        three().then(function (T) { try { build(T); } catch (e) { S.err = String(e && e.message); fallback('build'); } }, function () { fallback('import'); });
      });
    }
    // day-olyperf: OlyPerf (olympus/perf.js): the loop rides the ONE shared loop (never while hidden / off screen), DPR capped by tier
    var PF = W.OlyPerf, NEXT = PF && PF.frame ? function (f) { return PF.frame(f, o.sizeEl || box); } : function (f) { return requestAnimationFrame(f); };
    function build(T) {
      try { T.ColorManagement.enabled = false; } catch (e) { /* older three */ }
      cv = o.canvas || D.createElement('canvas');
      if (!cv.parentNode) { cv.className = 's3d-cv'; cv.setAttribute('aria-hidden', 'true'); box.appendChild(cv); }
      R = new T.WebGLRenderer({ canvas: cv, antialias: !PF || PF.tier === 'full', alpha: true, powerPreference: 'high-performance' });
      try { R.outputColorSpace = T.LinearSRGBColorSpace; } catch (e) { /* older three */ }
      R.setClearColor(0x000000, 0);
      S.dpr = Math.min(W.devicePixelRatio || 1, (W.innerWidth || 390) <= 500 && (W.devicePixelRatio || 1) > 2.5 ? 1.5 : 2)
      if (PF) { S.dpr = Math.min(S.dpr, PF.dpr()); PF.on(function () { var nd = Math.min(S.dpr, PF.dpr()); if (nd !== S.dpr) { S.dpr = nd; size(); } }); }
      cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); stop(); fallback('lost'); });
      var k = { T: T, renderer: R, canvas: cv, box: box, still: still, tilt: tilt, W: 1, H: 1, kick: kick,
        dpr: function () { return S.dpr; }, tap: function (fn) { taps.push(fn); } };
      H.k = k;
      sc = o.build(T, k);
      if (pending !== null && sc.data) sc.data(pending);
      size(); S.mode = still ? 'still' : '3d'; box.setAttribute('data-s3d', '3d');
      if (W.ResizeObserver) new ResizeObserver(size).observe(o.sizeEl || box); else W.addEventListener('resize', size);
      wire(k);
      t0 = last = fpsT = performance.now();
      kick();
    }
    function size() {
      if (!R) return;
      var el = o.sizeEl || cv, w = Math.max(1, Math.round(el.clientWidth)), h = Math.max(1, Math.round(el.clientHeight));
      R.setPixelRatio(S.dpr); R.setSize(w, h, false);
      H.k.W = w; H.k.H = h;
      try { if (sc.resize) sc.resize(w, h); } catch (e) { S.err = String(e && e.message); }
      kick();
    }
    function wire(k) {
      var dn = null;
      function rel(e) { var r = box.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top, w: r.width || 1, h: r.height || 1 }; }
      box.addEventListener('pointermove', function (e) {
        var p = rel(e); if (e.pointerType === 'mouse' || dn) { tilt.tx = Math.max(-1, Math.min(1, p.x / p.w * 2 - 1)); tilt.ty = Math.max(-1, Math.min(1, p.y / p.h * 2 - 1)); kick(); }
        if (dn && (Math.abs(e.clientX - dn.x) > 8 || Math.abs(e.clientY - dn.y) > 8)) dn.moved = true;
      }, { passive: true });
      box.addEventListener('pointerdown', function (e) { dn = { x: e.clientX, y: e.clientY, moved: false }; }, { passive: true });
      box.addEventListener('pointerup', function (e) {
        var d = dn; dn = null; if (!d || d.moved) return;
        var p = rel(e); taps.forEach(function (fn) { try { fn(p.x, p.y, e); } catch (x) { S.err = String(x && x.message); } }); kick();
      });
      box.addEventListener('pointerleave', function () { dn = null; tilt.tx = 0; tilt.ty = 0; kick(); }, { passive: true });
      // the phone's tilt: only when the browser already sends it (Android; iOS once motion access was given elsewhere): never a prompt
      W.addEventListener('deviceorientation', function (e) {
        if (e.gamma == null || e.beta == null || still) return;
        tilt.tx = Math.max(-1, Math.min(1, e.gamma / 30)); tilt.ty = Math.max(-1, Math.min(1, (e.beta - 45) / 35)); if (S.onScreen) kick();
      }, { passive: true });
    }
    function kick() { if (sc && R && !raf && S.onScreen && !D.hidden) raf = NEXT(frame); }
    function stop() { if (raf) { if (typeof raf === 'function') raf(); else cancelAnimationFrame(raf); } raf = 0; }
    function frame(now) {
      raf = 0;
      if (S.cap && now - lastDraw < 1000 / S.cap - 2) { raf = NEXT(frame); return; }
      lastDraw = now;
      var dt = Math.min(0.05, (now - last) / 1000), t = (now - t0) / 1000; last = now;
      tilt.x += (tilt.tx - tilt.x) * (still ? 1 : 0.06); tilt.y += (tilt.ty - tilt.y) * (still ? 1 : 0.06);
      var more = false;
      try { more = sc.frame(still ? 30 : t, still ? 0 : dt) !== false; R.render(sc.scene, sc.camera); } catch (e) { S.err = String(e && e.message); stop(); fallback('build'); return; }
      S.frames++;
      // the step-down (never during the first 2 s: the import and the first upload are slow on every phone)
      fpsN++;
      if (now - fpsT > 1000) {
        S.fps = Math.round(fpsN * 1000 / (now - fpsT)); fpsN = 0; fpsT = now;
        if (t > 2 && !still) {
          if (S.fps < 40 && S.dpr > 1) { S.dpr = 1; size(); }
          else if (S.fps < 24 && !S.cap) S.cap = 30;
          else if (S.fps < 15 && S.cap) { slow++; if (slow > 1) { still = true; S.mode = 'still:fps'; } }
        }
      }
      var moving = Math.abs(tilt.tx - tilt.x) > 0.002 || Math.abs(tilt.ty - tilt.y) > 0.002 || (sc.busy && sc.busy());
      if (S.onScreen && !D.hidden && (still ? (moving || S.frames < 3) : (more || moving))) raf = NEXT(frame);
    }

    if (W.IntersectionObserver) {
      new IntersectionObserver(function (es) { S.onScreen = es[es.length - 1].isIntersecting; if (S.onScreen) { start(); kick(); } else stop(); }, { rootMargin: o.near || '200px' }).observe(o.sizeEl || box);
    } else { S.onScreen = true; start(); }
    D.addEventListener('visibilitychange', function () { if (D.hidden) stop(); else kick(); });
    return H;
  }

  /* small shared pieces the scenes use (no three needed) */
  function glowSprite(T) {
    var c = D.createElement('canvas'); c.width = c.height = 64; var x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.5)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new T.CanvasTexture(c);
  }
  function usd(v, sign) {
    if (typeof v !== 'number' || !isFinite(v)) return '-';
    var a = Math.round(Math.abs(v)).toLocaleString('en-US');
    return (v < -0.5 ? '-$' : sign && v > 0.5 ? '+$' : '$') + a;
  }
  /* an HTML label that follows a 3D point (textContent only) */
  function labels(T, host) {
    var v = new T.Vector3(), list = [];
    return {
      add: function (cls) { var e = D.createElement('div'); e.className = 's3d-lb ' + (cls || ''); e.setAttribute('aria-hidden', 'true'); host.appendChild(e); list.push(e); return e; },
      clear: function () { list.forEach(function (e) { if (e.parentNode) e.parentNode.removeChild(e); }); list = []; },
      place: function (e, p, cam, Wd, Ht, ox, oy) {
        v.copy(p).project(cam);
        if (v.z > 1 || v.x < -1.2 || v.x > 1.2) { e.style.transform = 'translate(-9999px,0)'; return; }
        var x = (v.x * 0.5 + 0.5) * Wd + (ox || 0), y = (-v.y * 0.5 + 0.5) * Ht + (oy || 0), w = e.offsetWidth || 60;
        e.style.transform = 'translate(' + Math.max(4, Math.min(Wd - 4 - w, x - w / 2)).toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
      }
    };
  }

  W.OLY_STAGE3D = { mount: mount, flatWhy: flatWhy, reduced: reduced, glowSprite: glowSprite, usd: usd, labels: labels,
    list: function () { return handles.map(function (h) { return h.state(); }); } };
})();
