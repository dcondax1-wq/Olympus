/* DASH v6 gl lane (dash-gl 2026-12-03): ONE shared 3D engine for the NQ deck. One WebGL context for the whole page.
 *
 *   NQX.gl.ready            -> Promise<{quality, THREE}> (never rejects; quality 'off' = posters)
 *   var v = NQX.gl.view(el, setup, {poster, still})
 *       setup({scene, camera, THREE, el, quality, h, C, invalidate}) -> {update(dt, t), resize(w, h), dispose()}
 *       v.remove(); v.invalidate(ms); v.frames (renders so far)
 *   NQX.gl.ambient.setPrice(p) / setPrices([..]) / pause() / resume()   the page background (nebula + grid + gold ribbon)
 *   NQX.gl.h: glowMat, glowSprite, textSprite, ringGauge, burst, ribbon (after ready)
 *
 * How it draws: one fixed full-page canvas behind the content shows the ambient background. Each view renders into a corner
 * of that same canvas (scissor/viewport) and is copied the same frame into a small 2D canvas inside its element (drawImage),
 * so views sit in the DOM: exact scroll sync on iOS, under their labels, above their glass card. Views render only while on
 * screen (IntersectionObserver) and the tab is visible; one rAF loop; DPR <= 2.
 * Quality: high / low / off. off (prefers-reduced-motion, Save-Data, no WebGL, slow frames, ?gl=off) = each view's poster.
 * Colors: plain sRGB hex everywhere (color management off), so '#9d59ee' looks like '#9d59ee'.
 * ES5 (Safari 16) except one dynamic import() wrapped in new Function. textContent only. Three r160 from ../jarvis/. */
(function () {
  'use strict';
  var w = window, d = document;
  w.NQX = w.NQX || {};
  if (w.NQX.gl && w.NQX.gl.view) return;
  var me = d.currentScript;
  var base = (function () { try { return new w.URL('./', me && me.src ? me.src : w.location.href).href; } catch (e) { return ''; } })();
  var THREE_URL = (me && me.getAttribute('data-three')) || base + '../jarvis/three.module.min.js';
  var C = { violet: '#9d59ee', violetDeep: '#3e255e', violetMid: '#4d2e76', gold: '#f1c14b', mint: '#77db89', red: '#ff4d6a', white: '#f6f1ff', card: '#16131e', black: '#000000' };
  var RANK = { off: 0, low: 1, high: 2 };

  function lsGet(k) { try { return w.localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { if (v == null) w.localStorage.removeItem(k); else w.localStorage.setItem(k, v); } catch (e) { /* private mode */ } }
  var mqReduce = w.matchMedia ? w.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var forced = (/[?&]gl=(high|low|off)\b/.exec(w.location.search || '') || [])[1] || lsGet('nqgl.q') || null;
  if (forced && !RANK.hasOwnProperty(forced)) forced = null;
  function firstQuality() {
    if (forced) return forced;
    if (mqReduce && mqReduce.matches) return 'off';
    try { if (w.NQX && w.NQX.motion && w.NQX.motion.low && w.NQX.motion.low()) return 'off'; } catch (e) { /* not there */ }
    var c = w.navigator.connection; if (c && c.saveData) return 'off';
    if (!w.WebGLRenderingContext) return 'off';
    return (w.navigator.hardwareConcurrency || 4) <= 2 ? 'low' : 'high';
  }

  var S = {
    q: firstQuality(), T: null, R: null, canvas: null, views: [], raf: 0, last: 0, t: 0, lost: false, lostTimer: 0,
    hidden: !!d.hidden, scrollAt: -1e9, inputAt: 0, touchAt: -1e9, iv: [], frames: 0, rendered: [], dpr: 1, W: 0, H: 0, cw: 0, ch: 0, booted: false, loadStarted: false
  };
  var readyRes; var ready = new Promise(function (r) { readyRes = r; });

  /* ---------- DOM: the background layers ---------- */
  var bg = null;
  function ensureBg() {
    if (bg || !d.body || !ambientWanted()) return;
    critCss();
    bg = d.createElement('div'); bg.className = 'nqgl-bg'; bg.setAttribute('aria-hidden', 'true');
    bg.style.cssText = 'position:fixed;left:0;top:0;width:100vw;height:100vh;z-index:-2;pointer-events:none;overflow:hidden';
    d.body.insertBefore(bg, d.body.firstChild);
    d.documentElement.classList.add('nqgl-amb');
  }
  /* the layout-critical rules ship inside x-gl.js too: a page that forgets x-gl.css can never be shoved or hidden by the engine */
  function critCss() {
    if (d.getElementById('nqglCrit')) return;
    var st = d.createElement('style'); st.id = 'nqglCrit';
    st.textContent = 'html.nqgl-amb{background:#000}html.nqgl-amb body,html.nqgl-amb[data-theme] body,html.nqgl-amb[data-oly-scheme] body{background:transparent!important}' +
      '.nqgl-canvas{position:fixed;left:0;top:0;z-index:-1;pointer-events:none}html:not(.nqgl-live):not(.nqgl-show) .nqgl-canvas{opacity:0}' +
      '.nqgl-cv{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;display:block}';
    (d.head || d.documentElement).insertBefore(st, (d.head || d.documentElement).firstChild);   // first: x-gl.css (later) wins on looks
  }
  function ambientWanted() { return d.documentElement.getAttribute('data-nqgl-ambient') !== '0'; }

  /* ---------- views ---------- */
  var io = w.IntersectionObserver ? new w.IntersectionObserver(function (es) {
    es.forEach(function (e) { var v = e.target.__nqgl; if (v) { v.vis = e.isIntersecting; if (v.vis) v.dirty = true; } });
    kick();
  }, { rootMargin: '80px 0px' }) : null;
  var ro = w.ResizeObserver ? new w.ResizeObserver(function (es) {
    es.forEach(function (e) { var v = e.target.__nqgl; if (v) measure(v); });
    kick();
  }) : null;
  function measure(v) {
    var cw = v.el.clientWidth, ch = v.el.clientHeight;
    if (cw !== v.w || ch !== v.h) { v.w = cw; v.h = ch; v.sized = false; v.dirty = true; }
  }

  function view(el, setup, opts) {
    opts = opts || {};
    if (!el || typeof setup !== 'function') throw new Error('NQX.gl.view(el, setup)');
    if (el.__nqgl) el.__nqgl.handle.remove();
    var v = {
      el: el, setup: setup, poster: opts.poster || setup.poster || null, still: !!opts.still, mode: opts.mode || 'auto', host: opts.host || null,
      clip: el.closest ? el.closest('[data-nqgl-clip]') : null, cur: null, inst: null, scene: null, camera: null,
      cv: null, cx: null, vis: !io, w: 0, h: 0, sized: false, dirty: true, until: 0, ticks: [], frames: 0, dead: false, posterOn: false, posterUndo: null
    };
    el.__nqgl = v;
    el.classList.add('nqgl-view');
    if (w.getComputedStyle(el).position === 'static') el.style.position = 'relative';
    v.handle = {
      el: el,
      remove: function () { removeView(v); },
      invalidate: function (ms) { invalidate(v, ms); },
      get frames() { return v.frames; },
      get quality() { return S.q; },
      get mode() { return v.posterOn ? 'poster' : (v.inst ? '3d' : 'wait'); },   // frozen: '3d' | 'poster' | 'wait'
      get draw() { return v.cur || null; }                                          // 'blit' | 'direct' (how the 3D reaches the screen)
    };
    S.views.push(v);
    measure(v);
    if (io) io.observe(el);
    if (ro) ro.observe(el);
    if (S.q === 'off') showPoster(v);
    else { el.classList.add('nqgl-wait'); if (S.up) build(v); else if (!S.T) { if (bootIO) bootIO.observe(el); else boot(true); } }
    return v.handle;
  }
  function invalidate(v, ms) { v.dirty = true; if (ms) v.until = Math.max(v.until, now() + ms); kick(); }
  function now() { return w.performance && w.performance.now ? w.performance.now() : Date.now(); }

  function build(v) {
    var T = S.T;
    v.el.classList.remove('nqgl-wait');
    v.scene = new T.Scene();
    v.camera = new T.PerspectiveCamera(35, Math.max(1, v.w) / Math.max(1, v.h), 0.1, 100);
    v.camera.position.set(0, 0, 6);
    v.cv = d.createElement('canvas'); v.cv.className = 'nqgl-cv'; v.cv.setAttribute('aria-hidden', 'true');
    v.cv.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;display:block';
    v.el.insertBefore(v.cv, v.el.firstChild);
    v.cx = v.cv.getContext('2d');
    var ctx = {
      scene: v.scene, camera: v.camera, THREE: T, el: v.el, quality: S.q, h: H, C: C,
      invalidate: function (ms) { invalidate(v, ms); },
      tick: function (fn) { v.ticks.push(fn); }
    };
    try { v.inst = v.setup(ctx) || {}; } catch (e) { warn('view setup failed', e); fail(v); return; }
    if (v.inst.still) v.still = true;
    v.sized = false; v.dirty = true;
    precompile(v.scene, v.camera, function () {
      var pw = Math.floor(v.w * S.dpr), ph = Math.floor(v.h * S.dpr);       // the 2D copy canvas, allocated now too
      if (v.cv && pw && ph) { v.cv.width = pw; v.cv.height = ph; }
      v.compiled = true; v.dirty = true; kick();
    }, function () { return !v.dead && !!v.scene; });
  }
  /* Warm-up queue (motion): a view's shaders + textures are prepared in small slices, one job at a time, each slice in its own
     idle callback and stopped when < 4 ms of idle time is left; the view's first draw then happens in a later rAF, one new view per frame. */
  var WQ = [], wBusy = false;
  function precompile(scene, cam, done, alive) { WQ.push({ scene: scene, cam: cam, done: done, alive: alive, items: null, i: 0 }); pump(); }
  function pump() {
    if (wBusy || !WQ.length) return;
    wBusy = true;
    var run = function (dl) {
      wBusy = false;
      var t0 = now(), left = function () { return dl && dl.timeRemaining ? dl.timeRemaining() > 4 : now() - t0 < 8; };
      while (WQ.length) {
        var j = WQ[0];
        if (j.alive && !j.alive()) { WQ.shift(); continue; }
        if (!j.items) {   // the scene's renderables, one slice each (same-program ones are nearly free after the first)
          j.items = []; j.scene.traverse(function (o) { if (o.isMesh || o.isPoints || o.isLine || o.isSprite) j.items.push(o); });
        }
        var did = 0;   // at least one object per callback: a busy page (rIC fired by its timeout, 0 ms left) must still make progress
        while (j.i < j.items.length && (did++ === 0 || left())) warmOne(j, j.items[j.i++]);
        if (j.i < j.items.length) break;
        WQ.shift(); try { j.done(); } catch (e) { warn('warm-up done failed', e); }
        if (!left()) break;
      }
      if (WQ.length) pump();
    };
    if (w.requestIdleCallback) w.requestIdleCallback(run, { timeout: 250 }); else setTimeout(run, 16);
  }
  function warmOne(j, o) {
    var R = S.R; if (!R) return;
    try {
      [].concat(o.material || []).forEach(function (m) {
        for (var k in m) { var x = m[k]; if (x && x.isTexture && x.image && R.initTexture) R.initTexture(x); }
        if (m.uniforms) for (var u in m.uniforms) { var y = m.uniforms[u] && m.uniforms[u].value; if (y && y.isTexture && y.image && R.initTexture) R.initTexture(y); }
      });
      // compile just this object: everything else in its scene hidden for the call (programs are cached by three)
      var hid = [];
      j.scene.traverse(function (x) { if (x !== o && (x.isMesh || x.isPoints || x.isLine || x.isSprite) && x.visible) { x.visible = false; hid.push(x); } });
      var p = o.parent, pv = []; while (p) { if (!p.visible) { p.visible = true; pv.push(p); } p = p.parent; }
      // one hidden draw into a 1x1 target: compiles + links the program AND uploads the buffers, so the real first frame is cheap
      if (!S.warmRT) S.warmRT = new S.T.WebGLRenderTarget(1, 1, { depthBuffer: true, stencilBuffer: false });
      var prev = R.getRenderTarget();
      try { R.setRenderTarget(S.warmRT); R.render(j.scene, j.cam); }
      finally { R.setRenderTarget(prev); hid.forEach(function (x) { x.visible = true; }); pv.forEach(function (x) { x.visible = false; }); }
      // three links lazily: the wait for the driver (and the uniform lookup) lands on the first draw unless asked for here
      [].concat(o.material || []).forEach(function (m) { var pr = R.properties.get(m).currentProgram; if (pr) { pr.getUniforms(); pr.getAttributes(); } });
    } catch (e) { /* compiled at the first draw instead */ }
  }
  /* the first real frame: el gets .nqgl-drawn + a bubbling 'nqx-gl-drawn' event; a poster shown meanwhile (watchdog) goes away */
  function drew(v) {
    v.el.classList.add('nqgl-drawn');
    if (v.posterOn && v.watch) { v.watch = false; hidePoster(v); }
    try { v.el.dispatchEvent(new CustomEvent('nqx-gl-drawn', { bubbles: true })); } catch (e) { /* old */ }
  }
  /* watchdog: a view on screen that has not drawn 4 s after the 3D is up shows its poster (never an empty box); it keeps trying */
  setInterval(function () {
    if (!S.R || S.q === 'off' || S.hidden) return;
    var t = now();
    S.views.forEach(function (v) {
      if (v.frames || v.posterOn || v.dead || !v.vis || !v.w || !v.h) { v.seen = 0; return; }
      if (!v.seen) v.seen = t; else if (t - v.seen > 4000) { v.watch = true; showPoster(v); warn('a view has not drawn in 4 s: poster shown', v.el.id || v.el.className); }
    });
  }, 1000);
  /* direct mode needs the cards around the view to let the canvas through: opts.host, else the nearest painted ancestors (up to the card) */
  function hostsOf(v) {
    if (v.hosts) return v.hosts;
    var out = v.host ? [v.host] : [], e = v.el.parentElement, n = 0;
    while (!v.host && e && e !== d.body && n++ < 8) {
      var cs = w.getComputedStyle(e), bgc = cs.backgroundColor, m = /rgba?\(([^)]+)\)/.exec(bgc || ''), a = 1;
      if (m) { var parts = m[1].split(','); a = parts.length > 3 ? +parts[3] : 1; } else a = 0;
      var painted = a > 0.05 || cs.backgroundImage !== 'none' || (cs.backdropFilter && cs.backdropFilter !== 'none') || (cs.webkitBackdropFilter && cs.webkitBackdropFilter !== 'none');
      if (painted) out.push(e);
      if (painted && parseFloat(cs.borderTopLeftRadius) > 0) break;            // the card: stop there
      e = e.parentElement;
    }
    v.hosts = out; return out;
  }
  function fail(v) { disposeView(v); showPoster(v); }
  function disposeView(v) {
    if (v.inst && v.inst.dispose) { try { v.inst.dispose(); } catch (e) { warn('view dispose failed', e); } }
    if (v.scene) disposeTree(v.scene);
    if (v.cv) { v.cv.width = v.cv.height = 0; if (v.cv.parentNode) v.cv.parentNode.removeChild(v.cv); }   // iOS frees canvas memory now, not at GC
    v.inst = v.scene = v.camera = v.cv = v.cx = null; v.ticks = [];
    if (v.cur) { v.el.classList.remove('nqgl-direct', 'nqgl-drawn'); (v.hosts || []).forEach(function (h) { h.classList.remove('nqgl-hole'); }); v.cur = null; v.hosts = null; }
  }
  function disposeTree(root) {
    root.traverse(function (o) {
      if (o.geometry) o.geometry.dispose();
      if (o.material) [].concat(o.material).forEach(function (m) {
        for (var k in m) { var x = m[k]; if (x && x.isTexture && !x.__nqglShared) x.dispose(); }
        if (m.uniforms) for (var u in m.uniforms) { var y = m.uniforms[u] && m.uniforms[u].value; if (y && y.isTexture && !y.__nqglShared) y.dispose(); }
        m.dispose();
      });
    });
  }
  function showPoster(v) {
    if (v.posterOn || v.dead) return;
    v.posterOn = true;
    v.el.classList.remove('nqgl-wait'); v.el.classList.add('nqgl-poster');
    if (v.poster) { try { v.posterUndo = v.poster(v.el, C) || null; } catch (e) { warn('poster failed', e); } }
  }
  function hidePoster(v) {
    if (!v.posterOn) return;
    v.posterOn = false; v.el.classList.remove('nqgl-poster');
    if (typeof v.posterUndo === 'function') { try { v.posterUndo(); } catch (e) { /* lane's own */ } }
    v.posterUndo = null;
  }
  function removeView(v) {
    if (v.dead) return;
    disposeView(v); hidePoster(v); v.dead = true;
    v.el.classList.remove('nqgl-view', 'nqgl-wait');
    if (io) io.unobserve(v.el);
    if (ro) ro.unobserve(v.el);
    delete v.el.__nqgl;
    S.views.splice(S.views.indexOf(v), 1);
  }

  /* ---------- boot: three.js after first paint ---------- */
  /* three.js (163 KB gz) is never on the first screen: the page alone -> load + 3 s + idle (<= 3 s more), CSS poster until then;
     a view within one screen of the viewport -> load + idle (<= 600 ms). */
  var bootIO = w.IntersectionObserver ? new w.IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { bootIO.disconnect(); boot(true); } });
  }, { rootMargin: '100% 0px' }) : null;
  function boot(soon) {
    if (S.q === 'off' || S.T || S.importing) return;
    if (soon && S.bootSoon) return;
    if (!soon && S.bootTimer) return;
    if (soon) S.bootSoon = true;
    var go = function () {
      if (S.importing || S.T || S.q === 'off') return;
      S.importing = true; S.loadStarted = true;
      clearTimeout(S.bootTimer);
      var imp; try { imp = new Function('u', 'return import(u)'); } catch (e) { imp = null; }   // eslint-disable-line no-new-func
      if (!imp) { toOff('no dynamic import'); return; }
      imp(THREE_URL).then(function (T) { startLater(T); }, function (e) { warn('three.js did not load', e); toOff('three.js did not load'); });
    };
    var idle = function (ms) { if (w.requestIdleCallback) w.requestIdleCallback(go, { timeout: ms }); else setTimeout(go, 120); };
    var later = function () { if (soon) idle(600); else S.bootTimer = setTimeout(function () { idle(3000); }, 3000); };
    if (d.readyState === 'complete') later(); else w.addEventListener('load', later);
    if (!soon) S.bootTimer = S.bootTimer || 1;
  }
  /* boot steps, each in its own idle task (QA: no task > 120 ms): import -> context -> helpers + ambient -> one view per task */
  function step(fn) { if (w.requestIdleCallback) w.requestIdleCallback(fn, { timeout: 200 }); else setTimeout(fn, 16); }
  function startLater(T) { step(function () { start(T); }); }
  function start(T) {
    if (S.q === 'off') { finishReady(); return; }
    S.T = T;
    try { if (T.ColorManagement) T.ColorManagement.enabled = false; } catch (e) { /* frozen in some builds */ }
    ensureBg();
    critCss();
    var cv = d.createElement('canvas'); cv.className = 'nqgl-canvas'; cv.setAttribute('aria-hidden', 'true');
    cv.style.cssText = 'position:fixed;left:0;top:0;z-index:-1;pointer-events:none';
    d.body.insertBefore(cv, bg ? bg.nextSibling : d.body.firstChild);
    var R;
    try {
      R = new T.WebGLRenderer({ canvas: cv, alpha: true, antialias: false, premultipliedAlpha: true, preserveDrawingBuffer: false,
        powerPreference: 'default', failIfMajorPerformanceCaveat: !forced, stencil: false });
    } catch (e) { warn('no WebGL', e); cv.parentNode.removeChild(cv); toOff('no WebGL'); return; }
    S.R = R; S.canvas = cv;
    R.outputColorSpace = T.LinearSRGBColorSpace || 'srgb-linear';
    R.autoClear = false;
    R.setClearColor(0x000000, 0);
    cv.addEventListener('webglcontextlost', function (e) {
      e.preventDefault(); S.lost = true; stop();
      d.documentElement.classList.remove('nqgl-live');
      clearTimeout(S.lostTimer);
      S.lostTimer = setTimeout(function () { if (S.lost) toOff('context lost'); }, 4000);
    }, false);
    cv.addEventListener('webglcontextrestored', function () {
      S.lost = false; clearTimeout(S.lostTimer);
      if (S.q === 'off') return;
      S.cw = S.ch = 0;                                   // resize again; three re-uploads geometry/textures itself
      if (A.mesh) { A.tex.needsUpdate = A.rib.needsUpdate = true; A.drawn = false; }
      S.views.forEach(function (v) { v.dirty = true; v.sized = false; if (v.inst && v.inst.restore) try { v.inst.restore(); } catch (e) { /* lane */ } });
      if (A.on) d.documentElement.classList.add('nqgl-live');
      kick();
    }, false);
    applyDpr();
    sizeCanvas([]);                                     // allocate the drawing buffer now, not inside the first frame
    copyProbe();
    step(function () {
      if (!S.R || S.q === 'off') return;
      H = makeHelpers(T);
      api.THREE = T; api.h = H;
      initAmbient(T);
      S.up = true;
      finishReady();
      kick();
      var q = S.views.slice(), next = function () {   // views waiting since before the 3D was up: one setup per task
        var v; while ((v = q.shift()) && (v.inst || v.posterOn || v.dead)) { /* skip */ }
        if (!v) return;
        if (S.up && S.q !== 'off') build(v);
        if (q.length) step(next);
      };
      step(next);
    });
  }
  function finishReady() { if (readyRes) { readyRes({ quality: S.q, THREE: S.T }); readyRes = null; } }
  function applyDpr() {
    var dp = w.devicePixelRatio || 1; S.dprSeen = Math.min(dp, 2);
    S.dpr = S.q === 'low' ? Math.min(dp, 1.25) : Math.min(dp, 2);
    if (S.R) { S.R.setPixelRatio(S.dpr); S.cw = S.ch = 0; }
  }
  function toOff(why) {
    if (why) warn('3D off: ' + why);
    S.q = 'off'; stop();
    d.documentElement.classList.remove('nqgl-live', 'nqgl-show');
    d.documentElement.classList.add('nqgl-off');
    S.views.forEach(function (v) { disposeView(v); showPoster(v); });
    finishReady();
  }
  function setQuality(q, persist) {
    if (!RANK.hasOwnProperty(q)) return;
    if (persist) { lsSet('nqgl.q', q); forced = q; }
    if (q === S.q) return;
    if (q === 'off') { toOff(); return; }
    var was = S.q; S.q = q;
    d.documentElement.classList.remove('nqgl-off');
    if (was === 'off') {
      S.views.forEach(function (v) { hidePoster(v); v.el.classList.add('nqgl-wait'); });
      if (S.up) { applyDpr(); S.views.forEach(function (v) { if (!v.inst) build(v); }); if (A.on) d.documentElement.classList.add('nqgl-live'); kick(); }
      else boot(true);
    } else { applyDpr(); S.views.forEach(function (v) { v.dirty = true; v.sized = false; }); kick(); }
  }

  /* ---------- the loop ---------- */
  function kick() { if (!S.raf && S.R && !S.hidden && !S.lost && S.q !== 'off') S.raf = w.requestAnimationFrame(frame); }
  function stop() { if (S.raf) w.cancelAnimationFrame(S.raf); S.raf = 0; }
  function needs(v, tNow) { return v.inst && v.compiled && v.vis && v.w > 0 && v.h > 0 && (!v.still || v.dirty || tNow < v.until); }
  function shown(v) { return v.inst && v.compiled && v.vis && v.w > 0 && v.h > 0; }

  /* Two ways a view reaches the screen:
     blit   (default): rendered in a corner of the shared canvas, copied the same frame into the view's own 2D canvas (in the DOM:
            exact scroll, above its card's background, under its labels). Still views always blit (a copy only when they change).
     direct: drawn straight into the shared background canvas at the element's on-screen rectangle (scissor), behind the page.
            Used for animated views when copies are slow on this device (measured: median copy > 2.5 ms), or opts.mode 'direct',
            or ?glmode=direct. The view's host card (opts.host) gets .nqgl-hole so its background does not hide the 3D. */
  var MODE = (/[?&]glmode=(blit|direct)\b/.exec(w.location.search || '') || [])[1] || null;
  var B = { times: [], slow: false };
  function modeOf(v) {
    if (v.mode === 'blit' || v.mode === 'direct') return v.mode;
    if (MODE) return MODE;
    return B.slow ? 'direct' : 'blit';   // slow copies (readback): every view draws direct, so no copy ever lands in a frame
  }
  function setMode(v, m) {
    if (v.cur === m) return;
    v.cur = m; v.sized = false; v.dirty = true;
    v.el.classList.toggle('nqgl-direct', m === 'direct');
    hostsOf(v).forEach(function (h) { h.classList.toggle('nqgl-hole', m === 'direct'); });
    if (v.cv) v.cv.style.display = m === 'direct' ? 'none' : '';
    if (m === 'blit' && v.cx && v.cv.width) v.cx.clearRect(0, 0, v.cv.width, v.cv.height);
  }
  /* before any view draws: two test copies (64x64) from the shared canvas in idle time. The first pays the one-off pipeline flush
     off-frame; the second times a copy. Slow (> 2.5 ms) -> animated views start in direct mode: no slow copies ever reach a frame. */
  function copyProbe() {
    if (MODE || B.probed) return; B.probed = true;
    var go = function () {
      if (!S.R || S.lost) return;
      try {
        var c = d.createElement('canvas'); c.width = c.height = 64; var x = c.getContext('2d');
        S.R.setScissorTest(false); S.R.setViewport(0, 0, 32, 32); S.R.clear(true, true, false);
        x.drawImage(S.canvas, 0, 0, 64, 64, 0, 0, 64, 64);
        S.R.clear(true, true, false);
        var t0 = now(); x.drawImage(S.canvas, 0, 0, 64, 64, 0, 0, 64, 64); var ms = now() - t0;
        c.width = c.height = 0;
        B.probeMs = Math.round(ms * 10) / 10;
        if (ms > 2.5) { B.slow = true; warn('copies are slow here (' + B.probeMs + ' ms probe): animated views draw direct'); }
      } catch (e) { /* the live probe (blitTime) still decides */ }
    };
    if (w.requestIdleCallback) w.requestIdleCallback(go, { timeout: 200 }); else setTimeout(go, 0);
  }
  function blitTime(ms) {
    if (B.slow || MODE) return;
    B.times.push(ms); if (B.times.length < 3) return;
    var t = B.times.slice().sort(function (a, b) { return a - b; }), med = t[t.length >> 1];
    B.times.length = 0;
    if (med > 2.5) { B.slow = true; warn('copies are slow here (' + med.toFixed(1) + ' ms): animated views draw direct'); }
  }

  function frame(tNow) {
    S.raf = 0;
    if (S.hidden || S.lost || !S.R || S.q === 'off') return;
    var R = S.R, T = S.T, i, v, blits = [], directs = [], dNeed = false;
    for (i = 0; i < S.views.length; i++) {
      v = S.views[i]; if (!shown(v)) continue;
      setMode(v, modeOf(v));
      if (v.cur === 'direct') { directs.push(v); if (needs(v, tNow)) dNeed = true; }
      else if (needs(v, tNow)) blits.push(v);
    }
    // at most one view draws its FIRST frame per rAF (geometry uploads), so several views mounting together never stack into one task
    // (the slot is spent only by a view that really draws: one clipped off screen must not starve the others)
    var firsts = 0, gate = function (x) { return x.frames > 0 || firsts === 0; };
    blits = blits.filter(function (x) { if (!gate(x)) return false; if (!x.frames) firsts++; return true; });
    var amb = A.on && A.ready && !A.paused;
    var scrolling = tNow - S.scrollAt < 160, idle = tNow - S.inputAt > 20000, touched = tNow - S.touchAt < 2500;
    // while the page scrolls, blit views need no redraw (their 2D copies scroll with the page): skip them unless a finger is on one
    if (scrolling && tNow - S.touchAt > 300) blits = blits.filter(function (x) { return !x.sized; });
    // the ambient re-renders (into its low-res target) at <= 30 fps, not while scrolling, and freezes after 20 s without input
    var ambDue = amb && (!A.drawn || (!scrolling && !idle && tNow - A.at >= 32));
    d.documentElement.classList.toggle('nqgl-show', directs.length > 0);
    if (!blits.length && !ambDue && !directs.length && !(amb && scrolling)) { S.last = S.lastRaf = 0; return; }   // nothing to draw: sleep until kick()
    if (!blits.length && !dNeed && !ambDue && !scrolling && S.last) { S.last = S.lastRaf = 0; return; }   // nothing moved
    var gap = S.last ? tNow - S.last : 1000;
    if (S.lastRaf && (blits.length || dNeed) && touched) probe(tNow - S.lastRaf);
    S.lastRaf = tNow;
    var fast = touched || (directs.length && scrolling);                        // untouched: animated views at ~30 fps (battery)
    if (!ambDue && !(directs.length && scrolling) && !(blits.length || dNeed)) { S.raf = w.requestAnimationFrame(frame); return; }
    if (!fast && gap < 30) { S.raf = w.requestAnimationFrame(frame); return; }
    var dt = S.last ? Math.min(0.1, gap / 1000) : 0.016; S.last = tNow; S.t += dt; S.frames++;
    sizeCanvas(blits);
    var bufH = R.getDrawingBufferSize(S.iv.v2 || (S.iv.v2 = new T.Vector2())).y;
    S.rendered = [];
    for (i = 0; i < blits.length; i++) {
      v = blits[i];
      try { drawBlit(v, dt, bufH); S.rendered.push(v.handle); } catch (e) { warn('view crashed', e); fail(v); }
    }
    R.setScissorTest(false);
    if (amb) {
      if (ambDue) { A.tick(Math.min(0.1, (tNow - (A.at || tNow)) / 1000) || 0.016); A.at = tNow; A.drawn = true; R.setRenderTarget(A.rt); R.render(A.scene, A.cam);   /* the target keeps its own viewport (setViewport would scale it by the DPR) */ R.setRenderTarget(null); }
      R.setViewport(0, S.ch - S.H, S.W, S.H);
      R.render(A.cscene, A.cam);                                                 // the low-res ambient, upscaled (it is a glow)
    } else if (directs.length) { R.setViewport(0, 0, S.cw, S.ch); R.clear(true, true, false); }
    for (i = 0; i < directs.length; i++) {
      v = directs[i];
      if (!gate(v)) continue;
      try { if (drawDirect(v, dt, scrolling && tNow - S.touchAt > 300)) { if (v.frames === 1) firsts++; S.rendered.push(v.handle); } } catch (e) { warn('view crashed', e); fail(v); }
    }
    S.raf = w.requestAnimationFrame(frame);
  }
  function sizeCanvas(list) {
    var W = d.documentElement.clientWidth || w.innerWidth, Hh = w.innerHeight;
    S.W = W; S.H = Hh;
    var cw = W, ch = Hh, i;
    for (i = 0; i < list.length; i++) { cw = Math.max(cw, list[i].w); ch = Math.max(ch, list[i].h); }
    ch = Math.max(ch, S.ch && cw === S.cw ? S.ch : 0);                          // iOS toolbar: never shrink the height (no realloc while scrolling)
    if (cw !== S.cw || ch !== S.ch) { S.cw = cw; S.ch = ch; S.R.setSize(cw, ch, true); }
  }
  function prep(v, dt, cw, ch) {
    if (!v.sized) {
      v.sized = true;
      v.camera.aspect = cw / ch; v.camera.updateProjectionMatrix();
      if (v.inst.resize) v.inst.resize(cw, ch);
    }
    if (v.dirty || !v.still || now() < v.until) {
      for (var k = v.ticks.length - 1; k >= 0; k--) if (v.ticks[k](dt, S.t) === false) v.ticks.splice(k, 1);
      if (v.inst.update) v.inst.update(dt, S.t);
    }
  }
  function drawBlit(v, dt, bufH) {
    var R = S.R, cw = v.w, ch = v.h;
    var pw = Math.floor(cw * S.dpr), ph = Math.floor(ch * S.dpr);
    if (!v.sized) { if (v.cv.width !== pw) v.cv.width = pw; if (v.cv.height !== ph) v.cv.height = ph; }
    prep(v, dt, cw, ch);
    R.setViewport(0, 0, cw, ch);
    R.setScissor(0, 0, cw, ch);
    R.setScissorTest(true);
    R.clear(true, true, false);
    R.render(v.scene, v.camera);
    var t0 = now();
    v.cx.clearRect(0, 0, pw, ph);
    v.cx.drawImage(S.canvas, 0, bufH - ph, pw, ph, 0, 0, pw, ph);
    if (!v.still) blitTime(now() - t0);
    v.frames++; v.dirty = false; if (v.frames === 1) drew(v);
  }
  function drawDirect(v, dt, frozen) {   // frozen (page scrolling): re-placed only, no update(): the scene holds still
    var r = v.el.getBoundingClientRect(), x0 = Math.max(0, r.left), y0 = Math.max(0, r.top), x1 = Math.min(S.W, r.right), y1 = Math.min(S.H, r.bottom);
    if (v.clip) { var c = v.clip.getBoundingClientRect(); x0 = Math.max(x0, c.left); y0 = Math.max(y0, c.top); x1 = Math.min(x1, c.right); y1 = Math.min(y1, c.bottom); }
    if (x1 - x0 < 1 || y1 - y0 < 1) return false;
    if (frozen && v.sized) { /* keep the last pose */ } else prep(v, dt, v.w, v.h);
    var R = S.R, cy = S.ch;                                                    // GL y grows up from the canvas bottom
    R.setViewport(r.left, cy - r.bottom, r.width, r.height);
    R.setScissor(x0, cy - y1, x1 - x0, y1 - y0);
    R.setScissorTest(true);
    R.clearDepth();
    R.render(v.scene, v.camera);
    v.frames++; v.dirty = false; if (v.frames === 1) drew(v);
    return true;
  }

  /* quality probe: rolling median of frame gaps while drawing; forced quality (?gl= / setQuality) never moves */
  var P = { gaps: [], slow: 0, verySlow: 0, from: 0 };
  function probe(gap) {
    if (forced || gap > 250) return;
    var t = now(); if (!P.from) P.from = t + 2500; if (t < P.from) return;   // skip the busy first seconds after load
    P.gaps.push(gap); if (P.gaps.length < 45) return;
    var s = P.gaps.slice().sort(function (a, b) { return a - b; }), med = s[s.length >> 1];
    P.gaps.length = 0;
    P.verySlow = med > 27 ? P.verySlow + 1 : 0;                              // ~30 fps or worse (iOS Low Power Mode caps at 30)
    P.slow = med > 19 ? P.slow + 1 : 0;
    if (P.verySlow >= 2) { P.verySlow = P.slow = 0; d.documentElement.classList.add('x-lowpower'); setQuality('off'); }   // two windows in a row (~3 s): posters, save the battery
    else if (P.slow >= 2 && S.q === 'high') { P.slow = 0; d.documentElement.classList.add('x-lowpower'); setQuality('low'); }
  }

  d.addEventListener('visibilitychange', function () { S.hidden = !!d.hidden; if (S.hidden) stop(); else { S.last = S.lastRaf = 0; kick(); } });
  w.addEventListener('pagehide', function () { S.hidden = true; stop(); });
  w.addEventListener('pageshow', function () { S.hidden = !!d.hidden; S.last = S.lastRaf = 0; kick(); });
  w.addEventListener('scroll', function () { A.scroll = w.pageYOffset || 0; S.scrollAt = S.inputAt = now(); kick(); }, { passive: true });
  ['pointerdown', 'touchstart', 'touchmove'].forEach(function (ev) { w.addEventListener(ev, function () { S.touchAt = now(); }, { passive: true, capture: true }); });
  ['pointerdown', 'pointermove', 'touchstart', 'keydown', 'wheel'].forEach(function (ev) {
    w.addEventListener(ev, function () { var idle = now() - S.inputAt > 20000; S.inputAt = now(); if (idle || !S.raf) kick(); }, { passive: true, capture: true });
  });
  w.addEventListener('resize', function () {
    if (S.R && Math.min(w.devicePixelRatio || 1, 2) !== S.dprSeen) { S.dprSeen = Math.min(w.devicePixelRatio || 1, 2); applyDpr(); }
    S.views.forEach(function (v) { v.dirty = true; v.sized = false; }); A.drawn = false; kick();
  });
  if (mqReduce && mqReduce.addEventListener) mqReduce.addEventListener('change', function () { if (mqReduce.matches && !forced) toOff(); });
  /* the page's one motion switch (motion lane): NQX.motion.low() -> 3D off (posters); 'nqx:motion' {detail: {low}} flips it live */
  function motionLow() { try { return !!(w.NQX.motion && w.NQX.motion.low && w.NQX.motion.low()); } catch (e) { return false; } }
  w.addEventListener('nqx:motion', function (e) {
    var low = e && e.detail && typeof e.detail.low === 'boolean' ? e.detail.low : motionLow();
    if (low) { if (S.q !== 'off') { S.motionOff = true; toOff('motion switch'); } }
    else if (S.motionOff && !(mqReduce && mqReduce.matches)) { S.motionOff = false; setQuality(forced && forced !== 'off' ? forced : 'high'); }
  });

  /* ---------- the ambient background ---------- */
  var A = { on: false, paused: false, mesh: null, scene: null, cam: null, tex: null, rib: null, prices: [], scroll: 0, ribOn: 0, ribTarget: 0 };
  var AMB_V = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
  var AMB_F = [
    'precision highp float;',
    'uniform float uTime; uniform vec2 uRes; uniform float uDpr; uniform float uScroll; uniform sampler2D uNeb; uniform sampler2D uRib; uniform float uRibOn; uniform float uLow;',
    'uniform sampler2D uLand; uniform float uLandOn; uniform float uClock;',   // worlds: the NQ landscape (setLand)
    'varying vec2 vUv;',
    'float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }',
    'void main(){',
    '  vec2 uv = vUv; float asp = uRes.x / uRes.y;',
    '  vec2 p = vec2((uv.x - 0.5) * asp, uv.y - 0.5);',
    '  vec3 vio = vec3(0.616, 0.349, 0.933); vec3 gold = vec3(0.945, 0.757, 0.294);',
    '  vec2 q = p * 0.8 + vec2(uTime * 0.004, uScroll * 0.18);',
    '  float n1 = texture2D(uNeb, q * 0.6).r;',
    '  float n2 = texture2D(uNeb, q * 1.25 + vec2(-uTime * 0.007, uTime * 0.003) + n1 * 0.3).g;',
    '  float neb = smoothstep(0.42, 0.98, n1 * 0.62 + n2 * 0.5);',
    '  vec3 col = vec3(0.045, 0.02, 0.085) * (0.6 + 0.6 * n1) * (1.15 - uv.y * 0.5);',
    '  col += vio * neb * 0.2 + gold * pow(neb, 4.0) * 0.06;',
    '  vec2 sp = (p + vec2(0.0, uScroll * 0.35)) * 70.0; vec2 cell = floor(sp); float h = hash(cell);',
    '  vec2 f = fract(sp) - 0.5 - (vec2(hash(cell + 7.1), hash(cell + 3.7)) - 0.5) * 0.6;',
    '  float st = step(0.982, h) * smoothstep(0.09, 0.0, length(f)) * (0.55 + 0.45 * sin(uTime * (0.8 + h * 2.0) + h * 40.0));',
    '  col += mix(vec3(0.85, 0.8, 1.0), gold, step(0.996, h)) * st * 0.7;',
    '  float hz = 0.34;',
    '  if (uv.y < hz) {',
    '    float dd = hz - uv.y; float z = 0.32 / dd;',
    '    vec2 gp = vec2((uv.x - 0.5) * asp * z * 2.2, z * 1.3 + uTime * 0.12);',
    '    vec2 gw = fwidth(gp); vec2 gl = abs(fract(gp - 0.5) - 0.5) / max(gw, 1e-4);',
    '    float line = max((1.0 - min(gl.y, 1.0)), (1.0 - min(gl.x, 1.0)) * 0.45);',   // the receding (diagonal) lines fainter than the horizontals
    '    float fade = clamp(1.0 - z / 9.0, 0.0, 1.0) * smoothstep(0.0, 0.05, dd);',
    '    float dock = smoothstep(0.0, 140.0 * uDpr / uRes.y, uv.y);',   // fades out over the bottom 140 px (the dock)
    '    col += vio * line * fade * dock * (0.17 - uLow * 0.05) * (1.0 - uLandOn);',
    '    col += vec3(0.05, 0.02, 0.09) * smoothstep(0.0, 0.34, dd);',
    '  }',
    // worlds (dash7): the NQ landscape. 14 ridge rows, near to far; row 0 = the real last-session price path (uLand.r), the rows behind
    // are its echoes fading into fog. uLand.g = activity (bar volume, else range) = the glow along each ridge; uLand.b = 1 where a bar exists.
    '  if (uLandOn > 0.001 && uv.y < hz + 0.2) {',
    '    vec3 fogc = vec3(0.11, 0.05, 0.19); vec3 mint = vec3(0.467, 0.859, 0.537); float px = uRes.y / uDpr;',
    '    vec3 lc = col * mix(1.0, 0.35, step(uv.y, hz)); float hit = step(uv.y, hz);',
    '    for (int k = 0; k < 14; k++) {',
    '      float fk = float(k), zk = 1.45 + fk * 0.6, base = hz - 0.32 / zk;',
    '      float u = (uv.x - 0.5) * (1.0 + fk * 0.09) + 0.5 + fk * 0.021 + sin(uTime * 0.05 + fk) * 0.004 * fk;',
    '      float um = 1.0 - abs(1.0 - mod(u, 2.0));',            // mirrored beyond the ends (the echoes), the front row is exact
    '      vec4 L = texture2D(uLand, vec2(clamp(um, 0.0, 1.0), 0.5));',
    '      float nz = (texture2D(uNeb, vec2(u * 0.9, fk * 0.137)).r - 0.5) * (0.18 + fk * 0.03);',
    '      float hh = k == 0 ? L.r * L.b : (L.a * 0.85 + nz);',
    '      float top = base + (0.008 + max(hh, 0.0) * 0.13) / zk;',
    '      if (uv.y <= top) {',
    '        float fogk = clamp(fk / 13.0, 0.0, 1.0); float dpx = (top - uv.y) * px;',
    '        vec3 fill = mix(vec3(0.012, 0.004, 0.03), fogc * 0.55, fogk * 0.8);',
    '        fill += vio * 0.07 * exp(-dpx / (26.0 / zk + 4.0)) * (1.0 - fogk * 0.5);',
    '        vec3 edge = mix(mix(vio, vec3(0.8, 0.7, 1.0), 0.25), gold, smoothstep(0.3, 0.9, hh));',
    '        float lw = k == 0 ? 1.3 : 0.9;',
    '        fill += edge * (smoothstep(lw, 0.0, dpx) * (k == 0 ? 0.8 : 0.5) + exp(-dpx / (k == 0 ? 7.0 : 5.0)) * (k == 0 ? 0.22 : 0.14)) * (1.0 - fogk * 0.7) * (k == 0 ? L.b : 1.0);',
    '        float riv = L.g * L.b * (1.0 - fogk * 0.6);',            // the activity rivers: mint light running down from the ridge line
    '        fill += mix(mint, gold, L.g * L.g) * riv * (0.5 * exp(-dpx / (8.0 / zk + 2.0)) + 0.045 * exp(-dpx / 50.0)) * (0.8 + 0.2 * sin(uTime * 1.3 - u * 40.0));',
    '        if (k == 0) { float now = exp(-length(vec2((uv.x - (0.06 + 0.88)) * uRes.x, (uv.y - top) * uRes.y)) / (5.0 * uDpr));',   // the last bar = a gold point
    '          fill += gold * now * (0.8 + 0.2 * sin(uTime * 3.0)) * step(0.5, texture2D(uLand, vec2(0.938, 0.5)).b); }',
    '        fill = mix(fill, fogc, fogk * fogk * 0.55);',
    '        fill *= smoothstep(0.0, 110.0 * uDpr / uRes.y, uv.y) * 0.75 + 0.25;',   // softer over the dock
    '        lc = fill; hit = 1.0; break;',
    '      }',
    '    }',
    '    col = mix(col, lc, hit * uLandOn);',
    '  }',
    '  if (uClock >= 0.0) {',                                     // the session clock: a gold arc on the horizon, lit up to now
    '    vec2 cp = vec2((uv.x - 0.5) * asp, uv.y - hz + 0.62); float r = length(cp), ang = atan(cp.x, cp.y);',
    '    float a0 = -0.62, a1 = 0.62, fa = clamp((ang - a0) / (a1 - a0), 0.0, 1.0);',
    '    float dr = abs(r - 0.66) * uRes.y / uDpr, on = step(a0, ang) * step(ang, a1) * step(hz - 0.002, uv.y);',
    '    float lit = step(fa, uClock);',
    '    col += mix(vio * 0.35, gold, lit) * on * (smoothstep(1.3, 0.0, dr) * (0.35 + 0.55 * lit) + exp(-dr / 6.0) * 0.12 * (0.4 + lit));',
    '    float tip = exp(-length(vec2((fa - uClock) * (a1 - a0) * 0.66 * uRes.y / uDpr, dr)) / 3.5) * on;',
    '    col += gold * tip * (0.9 + 0.1 * sin(uTime * 2.0));',
    '  }',
    '  col += vio * 0.22 * exp(-abs(uv.y - hz) * uRes.y / (14.0 * uDpr));',
    '  if (uRibOn > 0.001) {',
    '    float v = texture2D(uRib, vec2(uv.x, 0.5)).r;',
    '    float yr = hz + 0.035 + v * 0.13;',
    '    float dp = abs(uv.y - yr) * uRes.y;',
    '    float ex = smoothstep(0.0, 0.12, uv.x) * smoothstep(1.0, 0.88, uv.x) * uRibOn * (1.0 - uLandOn);',
    '    col += gold * (smoothstep(1.6 * uDpr, 0.2 * uDpr, dp) * 0.55 + exp(-dp / (7.0 * uDpr)) * 0.22) * ex;',
    '    if (uv.y < yr && uv.y > hz) col += gold * 0.045 * ex * smoothstep(hz, yr, uv.y);',
    '  }',
    '  col *= 1.0 - 0.55 * dot(p * vec2(0.7, 0.9), p * vec2(0.7, 0.9));',
    '  col += (hash(gl_FragCoord.xy + uTime) - 0.5) / 255.0;',
    '  gl_FragColor = vec4(max(col, 0.0), 1.0);',
    '}'
  ].join('\n');

  function nebulaTex(T) {   // 128x128 tileable value-noise fbm, two fields (R, G), made once on the CPU (~5 ms)
    var N = 128, data = new Uint8Array(N * N * 4), ch, o, x, y;
    function lattice(n, seed) { var a = new Float32Array(n * n), s = seed; for (var i = 0; i < a.length; i++) { s = (s * 16807) % 2147483647; a[i] = s / 2147483647; } return a; }
    function fbm(seed) {
      var out = new Float32Array(N * N), amp = 0.55, tot = 0;
      for (o = 0; o < 4; o++) {
        var n = 4 << o, L = lattice(n, seed + o * 101), sc = n / N;
        for (y = 0; y < N; y++) for (x = 0; x < N; x++) {
          var fx = x * sc, fy = y * sc, x0 = Math.floor(fx), y0 = Math.floor(fy), tx = fx - x0, ty = fy - y0;
          tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty);
          var x1 = (x0 + 1) % n, y1 = (y0 + 1) % n;
          var a = L[y0 * n + x0], b = L[y0 * n + x1], c = L[y1 * n + x0], e = L[y1 * n + x1];
          out[y * N + x] += amp * ((a + (b - a) * tx) + ((c + (e - c) * tx) - (a + (b - a) * tx)) * ty);
        }
        tot += amp; amp *= 0.5;
      }
      for (var i = 0; i < out.length; i++) out[i] /= tot;
      return out;
    }
    var f1 = fbm(7), f2 = fbm(1999);
    for (var i = 0; i < N * N; i++) { data[i * 4] = f1[i] * 255; data[i * 4 + 1] = f2[i] * 255; data[i * 4 + 2] = 0; data[i * 4 + 3] = 255; }
    ch = new T.DataTexture(data, N, N, T.RGBAFormat);
    ch.wrapS = ch.wrapT = T.RepeatWrapping; ch.magFilter = ch.minFilter = T.LinearFilter; ch.needsUpdate = true;
    return ch;
  }
  function initAmbient(T) {
    ensureBg();
    A.scene = new T.Scene(); A.cam = new T.Camera();
    A.tex = nebulaTex(T);
    A.ribData = new Uint8Array(64 * 4);
    A.rib = new T.DataTexture(A.ribData, 64, 1, T.RGBAFormat);
    A.rib.magFilter = A.rib.minFilter = T.LinearFilter; A.rib.wrapS = A.rib.wrapT = T.ClampToEdgeWrapping; A.rib.needsUpdate = true;
    A.landData = new Uint8Array(256 * 4);   // worlds: the landscape (r = price path, g = activity, b = a bar exists)
    A.land = new T.DataTexture(A.landData, 256, 1, T.RGBAFormat);
    A.land.magFilter = A.land.minFilter = T.LinearFilter; A.land.wrapS = A.land.wrapT = T.ClampToEdgeWrapping; A.land.needsUpdate = true;
    A.mat = new T.ShaderMaterial({
      vertexShader: AMB_V, fragmentShader: AMB_F, depthTest: false, depthWrite: false,
      extensions: { derivatives: true },
      uniforms: { uTime: { value: 0 }, uRes: { value: new T.Vector2(1, 1) }, uDpr: { value: 1 }, uScroll: { value: 0 },
        uNeb: { value: A.tex }, uRib: { value: A.rib }, uRibOn: { value: 0 }, uLow: { value: 0 },
        uLand: { value: A.land }, uLandOn: { value: 0 }, uClock: { value: -1 } }
    });
    A.mesh = new T.Mesh(new T.PlaneGeometry(2, 2), A.mat); A.mesh.frustumCulled = false;
    A.scene.add(A.mesh);
    A.rt = new T.WebGLRenderTarget(Math.max(4, Math.round(S.W * (S.q === 'low' ? 0.6 : 1))), Math.max(4, Math.round(S.H * (S.q === 'low' ? 0.6 : 1))), { depthBuffer: false, stencilBuffer: false });
    A.cscene = new T.Scene();
    var cm = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ uniforms: { uT: { value: A.rt.texture } }, vertexShader: AMB_V,
      fragmentShader: 'uniform sampler2D uT; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(uT, vUv).rgb, 1.0); }', depthTest: false, depthWrite: false }));
    cm.frustumCulled = false; A.cscene.add(cm);
    A.on = ambientWanted();
    if (A.prices.length) writeRibbon();
    if (A.landIn) writeLand();
    var sc = new T.Scene(); sc.add(A.mesh.clone()); sc.add(cm.clone());
    precompile(sc, A.cam, function () { A.ready = true; if (A.on && S.q !== 'off') d.documentElement.classList.add('nqgl-live'); kick(); });
  }
  A.tick = function (dt) {
    var u = A.mat.uniforms;
    u.uTime.value += dt;
    var k = S.q === 'low' ? 0.6 : 1, rw = Math.max(4, Math.round(S.W * k)), rh = Math.max(4, Math.round(S.H * k));   // ambient at 1 CSS px per pixel (0.6 low)
    if (A.rt.width !== rw || A.rt.height !== rh) A.rt.setSize(rw, rh);
    u.uRes.value.set(rw, rh); u.uDpr.value = k;
    A.scrollS = (A.scrollS || 0) + ((A.scroll || 0) - (A.scrollS || 0)) * Math.min(1, dt * 5);   // parallax glides after a scroll
    u.uScroll.value = A.scrollS / Math.max(1, S.H);
    if (Math.abs((A.scroll || 0) - A.scrollS) > 0.5) A.drawn = false;
    u.uLow.value = S.q === 'low' ? 1 : 0;
    A.ribOn += (A.ribTarget - A.ribOn) * Math.min(1, dt * 1.5);
    if (Math.abs(A.ribTarget - A.ribOn) > 0.01) A.drawn = false;                // keep drawing until the ribbon has faded in
    u.uRibOn.value = A.ribOn;
    A.landOn = A.landOn || 0; A.landOn += ((A.landIn ? 1 : 0) - A.landOn) * Math.min(1, dt * 1.2);
    if (Math.abs((A.landIn ? 1 : 0) - A.landOn) > 0.01) A.drawn = false;
    u.uLandOn.value = A.landOn; u.uClock.value = A.clock == null ? -1 : A.clock;
  };
  function writeRibbon() {
    var p = A.prices, n = p.length; if (!A.rib || n < 2) return;
    var lo = Infinity, hi = -Infinity, i;
    for (i = 0; i < n; i++) { if (p[i] < lo) lo = p[i]; if (p[i] > hi) hi = p[i]; }
    var span = hi - lo || 1;
    for (i = 0; i < 64; i++) {
      var f = i / 63 * (n - 1), a = Math.floor(f), b = Math.min(n - 1, a + 1), x = p[a] + (p[b] - p[a]) * (f - a);
      A.ribData[i * 4] = Math.round((x - lo) / span * 255); A.ribData[i * 4 + 3] = 255;
    }
    A.rib.needsUpdate = true; A.ribTarget = 1; A.drawn = false; kick();
  }
  function writeLand() {   // worlds: {path, vol, clock} -> the 256-texel strip (the path fills 6%..94% of the width, its last bar at 94%)
    var L = A.landIn; if (!A.land || !L) return;
    var p = L.path, v = L.vol, n = p.length, lo = Infinity, hi = -Infinity, vm = 0, i;
    for (i = 0; i < n; i++) { if (p[i] == null) continue; if (p[i] < lo) lo = p[i]; if (p[i] > hi) hi = p[i]; if (v && v[i] > vm) vm = v[i]; }
    var span = hi - lo || 1;
    for (i = 0; i < 256; i++) {
      var u = (i / 255 - 0.06) / 0.88, f = Math.max(0, Math.min(1, u)) * (n - 1), a = Math.floor(f), b = Math.min(n - 1, a + 1), t = f - a;
      var pa = p[a], pb = p[b] == null ? pa : p[b], x = pa == null ? null : pa + (pb - pa) * t;
      var va = v && vm ? ((v[a] || 0) + ((v[b] || 0) - (v[a] || 0)) * t) / vm : 0;
      var inside = u >= 0 && u <= 1 && x != null;
      A.landData[i * 4] = inside ? Math.round((x - lo) / span * 255) : 0;
      A.landData[i * 4 + 1] = inside ? Math.round(Math.sqrt(Math.max(0, va)) * 255) : 0;
      A.landData[i * 4 + 2] = inside ? 255 : 0;
    }
    A.landA = 256; A.landB = -1; for (i = 0; i < 256; i++) if (A.landData[i * 4 + 2]) { if (i < A.landA) A.landA = i; A.landB = i; }
    var sm = new Float32Array(256), K = 7;   // a = the path smoothed (the echo rows behind the real front ridge)
    for (i = 0; i < 256; i++) { var s0 = 0, c0 = 0; for (var j = -K; j <= K; j++) { var q = Math.max(A.landA, Math.min(A.landB, i + j)); if (A.landB < 0) continue; s0 += A.landData[q * 4]; c0++; } sm[i] = c0 ? s0 / c0 : 0; }
    for (i = 0; i < 256; i++) A.landData[i * 4 + 3] = Math.round(sm[i]);
    A.land.needsUpdate = true; A.drawn = false; kick();
  }
  var ambient = {
    /* worlds: the NQ landscape. setLand({ path: [prices, null = no bar], vol: [n] | null, clock: 0..1 | null }); clock alone: setClock(f) */
    setLand: function (o) {
      var p = o && Array.isArray(o.path) ? o.path.map(function (x) { x = +x; return isFinite(x) && x > 0 ? x : null; }) : [];
      if (p.filter(function (x) { return x != null; }).length < 2) { A.landIn = null; A.drawn = false; kick(); return; }
      var v = o.vol && o.vol.length === p.length ? o.vol.map(function (x) { x = +x; return isFinite(x) && x > 0 ? x : 0; }) : null;
      A.landIn = { path: p, vol: v }; if (o.clock !== undefined) ambient.setClock(o.clock); writeLand();
    },
    setClock: function (f) { f = f == null ? null : +f; A.clock = f == null || !isFinite(f) ? null : Math.max(0, Math.min(1, f)); A.drawn = false; kick(); },
    clearLand: function () { A.landIn = null; A.clock = null; A.drawn = false; kick(); },
    get land() { return !!A.landIn; },
    setPrice: function (px) { px = +px; if (!isFinite(px) || px <= 0) return; A.prices.push(px); if (A.prices.length > 120) A.prices.shift(); writeRibbon(); },
    setPrices: function (arr) { A.prices = (arr || []).map(Number).filter(function (x) { return isFinite(x) && x > 0; }).slice(-120); if (A.prices.length < 2) { A.ribTarget = 0; kick(); } else writeRibbon(); },
    clearPrice: function () { A.prices = []; A.ribTarget = 0; kick(); },
    pause: function () { A.paused = true; },
    resume: function () { A.paused = false; kick(); },
    show: function (on) { A.on = !!on; d.documentElement.classList.toggle('nqgl-live', A.on && !!S.R && S.q !== 'off'); kick(); },
    get on() { return A.on && !A.paused && S.q !== 'off' && !!S.R; }
  };

  /* ---------- helpers for lanes (need THREE) ---------- */
  var H = null;
  function makeHelpers(T) {
    var col = function (c) { return new T.Color(C[c] || c || C.violet); };
    var glowTexCache = null;
    function glowTex() {
      if (glowTexCache) return glowTexCache;
      var c = d.createElement('canvas'); c.width = c.height = 64; var x = c.getContext('2d');
      var g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
      g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.18, 'rgba(255,255,255,.75)'); g.addColorStop(0.45, 'rgba(255,255,255,.18)'); g.addColorStop(1, 'rgba(255,255,255,0)');
      x.fillStyle = g; x.fillRect(0, 0, 64, 64);
      glowTexCache = new T.CanvasTexture(c); glowTexCache.__nqglShared = true;
      return glowTexCache;
    }
    function ease(t) { t = Math.max(0, Math.min(1, t)); return 1 - Math.pow(1 - t, 3); }

    /* fresnel rim glow, additive: glowMat('violet' | '#hex', {power, intensity, opacity}) */
    function glowMat(c, o) {
      o = o || {};
      var m = new T.ShaderMaterial({
        uniforms: { uC: { value: col(c) }, uP: { value: o.power || 2.2 }, uI: { value: o.intensity == null ? 1.4 : o.intensity }, uO: { value: o.opacity == null ? 1 : o.opacity } },
        vertexShader: 'varying vec3 vN; varying vec3 vV; void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
        fragmentShader: 'uniform vec3 uC; uniform float uP; uniform float uI; uniform float uO; varying vec3 vN; varying vec3 vV; void main(){ float f = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), uP); gl_FragColor = vec4(uC * (0.16 + f * uI), (0.2 + f) * uO); }',
        transparent: true, blending: T.AdditiveBlending, depthWrite: false
      });
      m.setColor = function (c2) { m.uniforms.uC.value = col(c2); };
      return m;
    }
    /* soft additive light blob: glowSprite('gold', 0.8) */
    function glowSprite(c, size) {
      var s = new T.Sprite(new T.SpriteMaterial({ map: glowTex(), color: col(c), blending: T.AdditiveBlending, transparent: true, depthWrite: false }));
      s.scale.set(size || 1, size || 1, 1);
      return s;
    }
    /* crisp label: textSprite('$412', {height: .4, color: 'white', weight: 700, font: 'Inter'}); s.setText('$420') */
    function textSprite(text, o) {
      o = o || {};
      var hgt = o.height || 0.4, px = 96, fam = o.font || 'Inter, -apple-system, system-ui, sans-serif', wt = o.weight || 700;
      var mat = new T.SpriteMaterial({ transparent: true, depthWrite: false, depthTest: o.depthTest !== false });
      var s = new T.Sprite(mat);
      s.setText = function (t) {
        t = String(t == null ? '' : t);
        if (t === s.text) return; s.text = t;
        var c = d.createElement('canvas'), x = c.getContext('2d'), font = wt + ' ' + px + 'px ' + fam;
        x.font = font; var tw = Math.ceil(x.measureText(t).width) + 24;
        c.width = Math.max(8, tw); c.height = Math.round(px * 1.3);
        x.font = font; x.textBaseline = 'middle'; x.textAlign = 'center';
        if (o.glow !== false) { x.shadowColor = o.glowColor || 'rgba(157,89,238,.85)'; x.shadowBlur = 18; }
        x.fillStyle = C[o.color] || o.color || C.white; x.fillText(t, c.width / 2, c.height / 2 + 2);
        if (mat.map) mat.map.dispose();
        mat.map = new T.CanvasTexture(c); mat.map.minFilter = T.LinearFilter; mat.map.generateMipmaps = false; mat.needsUpdate = true;
        s.scale.set(hgt * c.width / c.height, hgt, 1);
      };
      s.setText(text);
      return s;
    }
    /* torus ring gauge: g = ringGauge({radius, tube, value, color, track, ticks: [0.5]}); g.set(0.42) tweens (600 ms; call ctx.invalidate(700) in still views) */
    function ringGauge(o) {
      o = o || {};
      var r = o.radius || 1, tb = o.tube || 0.06, g = new T.Group(), seg = o.segments || 160;
      var track = new T.Mesh(new T.TorusGeometry(r, tb * 0.55, 8, seg), new T.MeshBasicMaterial({ color: col(o.track || 'violetMid'), transparent: true, opacity: 0.55, depthWrite: false }));
      var mat = new T.ShaderMaterial({
        uniforms: { uV: { value: 0 }, uC: { value: col(o.color || 'gold') } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: 'uniform float uV; uniform vec3 uC; varying vec2 vUv; void main(){ if (vUv.x > uV) discard; float head = smoothstep(uV - 0.12, uV, vUv.x); float rim = 1.0 - abs(vUv.y - 0.5) * 1.2; gl_FragColor = vec4(min(uC * (0.9 + 0.25 * head) * (0.88 + 0.2 * rim) + vec3(0.12) * head * rim, vec3(1.0)), 1.0); }',
        side: T.DoubleSide
      });
      var arc = new T.Mesh(new T.TorusGeometry(r, tb, 12, seg), mat);
      var holder = new T.Group(); holder.rotation.z = -Math.PI / 2; holder.scale.x = -1;   // 12 o'clock, clockwise
      holder.add(track); holder.add(arc);
      var head = glowSprite(o.color || 'gold', tb * 9); g.add(holder); g.add(head);
      // fixed rule marks: ticks: [0.5] (or [{at: 0.3, color: 'red'}]) = a short bar across the ring at that fraction
      (o.ticks || []).forEach(function (tk) {
        var at = typeof tk === 'number' ? tk : +tk.at, a = Math.PI / 2 - at * Math.PI * 2;
        var bar = new T.Mesh(new T.PlaneGeometry(tb * 4.2, tb * 0.55), new T.MeshBasicMaterial({ color: col((tk && tk.color) || o.tickColor || 'white'), transparent: true, opacity: 0.9, depthWrite: false }));
        bar.position.set(Math.cos(a) * r, Math.sin(a) * r, 0.02); bar.rotation.z = a; g.add(bar);
      });
      var cur = 0, from = 0, to = 0, t0 = 0, dur = 600;
      function place(v) {
        mat.uniforms.uV.value = v; var a = Math.PI / 2 - v * Math.PI * 2;
        head.position.set(Math.cos(a) * r, Math.sin(a) * r, 0.01); head.visible = v > 0.002;
      }
      arc.onBeforeRender = function () {
        if (cur === to) return;
        var k = ease((now() - t0) / dur); cur = k >= 1 ? to : from + (to - from) * k; place(cur);
      };
      g.set = function (v, instant) { v = Math.max(0, Math.min(1, +v || 0)); from = cur; to = v; t0 = now(); if (instant) { cur = to; place(cur); } return dur; };
      g.setColor = function (c2) { mat.uniforms.uC.value = col(c2); head.material.color = col(c2); };
      g.set(o.value || 0, true);
      return g;
    }
    /* particle burst that cleans itself up: burst(scene, {at: [x,y,z], color, count, speed, life, size}) */
    function burst(parent, o) {
      o = o || {};
      var n = o.count || 60, life = o.life || 0.9, sp = o.speed || 1.6, at = o.at || [0, 0, 0];
      var pos = new Float32Array(n * 3), vel = new Float32Array(n * 3), i;
      for (i = 0; i < n; i++) {
        var u = Math.random() * 2 - 1, th = Math.random() * Math.PI * 2, s = Math.sqrt(1 - u * u), k = sp * (0.35 + Math.random() * 0.65);
        vel[i * 3] = s * Math.cos(th) * k; vel[i * 3 + 1] = s * Math.sin(th) * k; vel[i * 3 + 2] = u * k * 0.5;
        pos[i * 3] = at[0]; pos[i * 3 + 1] = at[1]; pos[i * 3 + 2] = at[2];
      }
      var geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(pos, 3));
      var mat = new T.PointsMaterial({ map: glowTex(), color: col(o.color || 'gold'), size: o.size || 0.14, transparent: true, blending: T.AdditiveBlending, depthWrite: false });
      var pts = new T.Points(geo, mat); pts.frustumCulled = false;
      var t0 = now(), tl = t0;
      pts.onBeforeRender = function () {
        var tn = now(), e = (tn - t0) / 1000, dt = Math.min(0.05, (tn - tl) / 1000); tl = tn;
        if (e >= life) { if (pts.parent) pts.parent.remove(pts); geo.dispose(); mat.dispose(); return; }
        for (var j = 0; j < n * 3; j++) { pos[j] += vel[j] * dt; vel[j] *= 0.96; }
        geo.attributes.position.needsUpdate = true; mat.opacity = 1 - e / life;
      };
      parent.add(pts);
      return Math.round(life * 1000);
    }
    /* glowing ribbon line (a mesh strip; WebGL lines are 1 px): r = ribbon([[x,y,z],..], {width, color}); r.setPoints(pts); r.reveal(900) */
    function ribbon(points, o) {
      o = o || {};
      var wdt = o.width || 0.06, geo = new T.BufferGeometry();
      var mat = new T.ShaderMaterial({
        uniforms: { uC: { value: col(o.color || 'gold') }, uR: { value: 1 }, uO: { value: o.opacity == null ? 1 : o.opacity } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: 'uniform vec3 uC; uniform float uR; uniform float uO; varying vec2 vUv; void main(){ if (vUv.x > uR) discard; float e = 1.0 - abs(vUv.y * 2.0 - 1.0); float a = pow(e, 1.6) + smoothstep(0.55, 1.0, e) * 0.8; float tip = smoothstep(uR, uR - 0.02, vUv.x) * 0.6 + 0.4; gl_FragColor = vec4(uC * (0.6 + e * 0.8) * tip, a * uO); }',
        transparent: true, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide
      });
      var m = new T.Mesh(geo, mat); m.frustumCulled = false;
      m.setPoints = function (pts) {
        var n = pts.length; if (n < 2) { m.visible = false; return; } m.visible = true;
        var P = pts.map(function (p) { return p.isVector3 ? [p.x, p.y, p.z] : [p[0], p[1], p[2] || 0]; });
        var pos = new Float32Array(n * 6), uv = new Float32Array(n * 4), idx = [], i, len = [0], L;
        for (i = 1; i < n; i++) len[i] = len[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]);
        L = len[n - 1] || 1;
        for (i = 0; i < n; i++) {
          var a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)], tx = b[0] - a[0], ty = b[1] - a[1], tl = Math.hypot(tx, ty) || 1;
          var nx = -ty / tl * wdt / 2, ny = tx / tl * wdt / 2;
          pos.set([P[i][0] + nx, P[i][1] + ny, P[i][2], P[i][0] - nx, P[i][1] - ny, P[i][2]], i * 6);
          uv.set([len[i] / L, 1, len[i] / L, 0], i * 4);
          if (i < n - 1) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
        }
        geo.setAttribute('position', new T.BufferAttribute(pos, 3));
        geo.setAttribute('uv', new T.BufferAttribute(uv, 2));
        geo.setIndex(idx);
      };
      var r0 = 1, r1 = 1, t0 = 0, dur = 0;
      m.onBeforeRender = function () { if (!dur) return; var k = ease((now() - t0) / dur); mat.uniforms.uR.value = r0 + (r1 - r0) * k; if (k >= 1) dur = 0; };
      m.reveal = function (ms) { r0 = 0; r1 = 1.001; t0 = now(); dur = ms || 900; mat.uniforms.uR.value = 0; return dur; };
      m.setColor = function (c2) { mat.uniforms.uC.value = col(c2); };
      m.setPoints(points || []);
      return m;
    }
    return { glowMat: glowMat, glowSprite: glowSprite, textSprite: textSprite, ringGauge: ringGauge, burst: burst, ribbon: ribbon, color: col };
  }

  function warn(m, e) { if (w.console && console.warn) console.warn('nqgl: ' + m, e || ''); }

  var api = {
    ready: ready,
    view: view,
    ambient: ambient,
    C: C,
    h: null,
    THREE: null,
    get quality() { return S.q; },
    get choice() { return lsGet('nqgl.q') || 'auto'; },   // the saved user choice ('auto' = none); ?gl= in the URL is stats().forced
    setQuality: function (q) { setQuality(q, true); },
    clearQuality: function () { lsSet('nqgl.q', null); forced = null; },
    boot: boot,
    stats: function () {
      return { quality: S.q, live: !!S.R && !S.lost && S.q !== 'off', lost: S.lost, frames: S.frames, views: S.views.length,
        visible: S.views.filter(function (v) { return v.vis; }).length,
        rendering: S.rendered.map(function (h) { return h.el.id || h.el.className; }), dpr: S.dpr, ambient: ambient.on,
        copySlow: B.slow, copyProbeMs: B.probeMs == null ? null : B.probeMs, modeForced: MODE, direct: S.views.filter(function (v) { return v.cur === 'direct'; }).map(function (v) { return v.el.id || v.el.className; }),
        canvas: S.canvas ? [S.canvas.width, S.canvas.height] : null,
        forced: forced || null, choice: lsGet('nqgl.q') || 'auto', motionOff: !!S.motionOff,
        mem: S.R ? { geometries: S.R.info.memory.geometries, textures: S.R.info.memory.textures, programs: (S.R.info.programs || []).length } : null };
    }
  };
  w.NQX.gl = api;
  function fire(n, det) { try { w.dispatchEvent(new CustomEvent(n, { detail: det })); } catch (e) { /* old */ } }
  fire('nqx-gl-ready', { quality: S.q });   // NQX.gl exists now (for lane modules that loaded first); NQX.gl.ready = the 3D itself
  ready.then(function (r) { fire('nqx-gl-live', r); });
  if (S.q === 'off') {
    var off = function () { d.documentElement.classList.add('nqgl-off'); ensureBg(); finishReady(); };
    if (d.body) off(); else d.addEventListener('DOMContentLoaded', off);
  } else {
    if (d.body) ensureBg(); else d.addEventListener('DOMContentLoaded', ensureBg);
    if (ambientWanted()) boot();
  }
})();
