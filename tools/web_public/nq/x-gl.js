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
  var C = { violet: '#9d59ee', violetDeep: '#3e255e', violetMid: '#4d2e76', gold: '#4baff1', mint: '#77db89', red: '#ff4d6a', white: '#f6f1ff', card: '#16131e', black: '#000000' };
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
      '.nqgl-canvas{position:fixed;left:0;top:0;z-index:-1;pointer-events:none}html:not(.nqgl-live) .nqgl-canvas:not(.nqgl-show){opacity:0}' +
      '.nqgl-cv{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;display:block}' +
      '.nqgl-hole{background-color:transparent!important;background-image:none!important;-webkit-backdrop-filter:none!important;backdrop-filter:none!important}';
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
      clip: el.closest ? el.closest('[data-nqgl-clip]') : null, cur: null,
      backdrop: opts.backdrop == null || opts.backdrop === false ? 0 : (opts.backdrop === true || opts.backdrop === 'opaque' ? 1 : Math.max(0, Math.min(1, +opts.backdrop || 0))),
      fx: opts.fx ? { bloom: opts.fx.bloom == null ? 0.9 : opts.fx.bloom, chroma: opts.fx.chroma || 0, grain: opts.fx.grain || 0, vignette: opts.fx.vignette || 0, threshold: opts.fx.threshold == null ? 0.5 : opts.fx.threshold, toneMap: opts.fx.toneMap !== false } : null, inst: null, scene: null, camera: null,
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
    if (S.q === 'off') step(function () { if (!v.dead && S.q === 'off') showPoster(v); });   // the lane's poster runs in its own idle task
    else { el.classList.add('nqgl-wait'); if (S.up) step(function () { if (!v.dead && !v.inst && !v.posterOn && S.up && S.q !== 'off') build(v); }); else if (!S.T) { if (bootIO) bootIO.observe(el); else boot(true); } }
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
      // our own budget (rIC fired by its timeout reports 0 ms left on a busy page): ~10 ms, up to 16 when the browser is idle
      var t0 = now(), cap = Math.max(10, Math.min(16, dl && dl.timeRemaining ? dl.timeRemaining() - 2 : 10)), left = function () { return now() - t0 < cap; };
      while (WQ.length) {
        var j = WQ[0];
        if (j.alive && !j.alive()) { WQ.shift(); continue; }
        if (!j.items) {   // the scene's renderables, one per distinct program (others share a program: their buffers upload at the first draw)
          var seen = {}; j.items = []; j.t0 = now();
          j.scene.traverse(function (o) {
            if (!isR(o)) return;
            var k = [].concat(o.material || []).map(function (m) {
              var f = m.fragmentShader || ''; return m.type + '|' + f.length + f.slice(-48) + '|' + !!m.map + '|' + !!m.vertexColors + '|' + (o.isInstancedMesh ? 'i' : '');
            }).join(',');
            if (!seen[k]) { seen[k] = 1; j.items.push(o); }
          });
        }
        // submit every object's compile first (they run in parallel where the driver can), then finish them in order;
        // at least one step per callback, so a busy page (rIC fired by its timeout with 0 ms left) still makes progress
        var did = 0; j.sub = j.sub || 0;
        while (j.sub < j.items.length && (did++ === 0 || left())) { var it = j.items[j.sub++]; if (warmOne(j, it) && j.sub - 1 === j.i) j.i++; }
        while (j.sub >= j.items.length && j.i < j.items.length && (did++ === 0 || left())) { if (warmOne(j, j.items[j.i])) j.i++; else break; }
        if (j.i < j.items.length && now() - j.t0 < 1200) break;   // a view never waits more than ~1.2 s: the rest compiles at its first draw
        WQ.shift(); j.items.forEach(function (o) { delete o.__w; delete o.__wt; }); try { j.done(); } catch (e) { warn('warm-up done failed', e); }
        if (!left()) break;
      }
      if (WQ.length) pump();
    };
    if (w.requestIdleCallback) w.requestIdleCallback(run, { timeout: 60 }); else setTimeout(run, 16);
  }
  function isR(x) { return x.isMesh || x.isPoints || x.isLine || x.isSprite; }
  /* show only o (and its ancestors) for one call; every visibility is put back exactly as it was (children of renderables too) */
  function alone(j, o, fn) {
    var saved = [];
    j.scene.traverse(function (x) { if (x !== o && isR(x) && x.visible) { saved.push([x, true]); x.visible = false; } });
    for (var p = o.parent; p; p = p.parent) if (!p.visible) { saved.push([p, false]); p.visible = true; }
    try { fn(); } finally { for (var i = saved.length - 1; i >= 0; i--) saved[i][0].visible = saved[i][1]; }
  }
  function progs(o) {   // the GL programs behind an object's materials (after compile)
    var out = []; [].concat(o.material || []).forEach(function (m) { var pr = S.R.properties.get(m).currentProgram; if (pr && pr.program) out.push(pr); }); return out;
  }
  /* warm-up of one object, in steps across idle slices: 0 textures + submit the shader compile (with KHR_parallel_shader_compile the
     driver compiles off the main thread), 1 wait until the driver says done, 2 one hidden 1x1 draw (link check + buffer upload) */
  function warmOne(j, o) {
    var R = S.R; if (!R) return true;
    if (!o.visible) return true;
    o.__w = o.__w || 0;
    try {
      if (o.__w === 0) {
        [].concat(o.material || []).forEach(function (m) {
          for (var k in m) { var x = m[k]; if (x && x.isTexture && x.image && R.initTexture) R.initTexture(x); }
          if (m.uniforms) for (var u in m.uniforms) { var y = m.uniforms[u] && m.uniforms[u].value; if (y && y.isTexture && y.image && R.initTexture) R.initTexture(y); }
        });
        alone(j, o, function () { R.compile(j.scene, j.cam); });
        o.__w = 1; o.__wt = now();
        return false;
      }
      if (o.__w === 1) {
        var ext = S.pcExt === undefined ? (S.pcExt = R.getContext().getExtension('KHR_parallel_shader_compile') || null) : S.pcExt, gl = R.getContext();
        var done = !ext || now() - o.__wt > 1500 || progs(o).every(function (pr) { return gl.getProgramParameter(pr.program, ext.COMPLETION_STATUS_KHR); });
        if (!done) return false;
        o.__w = 2;
      }
      if (!S.warmRT) S.warmRT = new S.T.WebGLRenderTarget(1, 1, { depthBuffer: true, stencilBuffer: false });
      var prev = R.getRenderTarget();
      alone(j, o, function () { try { R.setRenderTarget(S.warmRT); R.render(j.scene, j.cam); } finally { R.setRenderTarget(prev); } });
      progs(o).forEach(function (pr) { pr.getUniforms(); pr.getAttributes(); });
    } catch (e) { /* compiled at the first draw instead */ }
    delete o.__w; delete o.__wt;
    return true;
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
      var r = (v.frames || v.posterOn || v.dead || !v.vis || !v.w || !v.h || !v.compiled) ? null : v.el.getBoundingClientRect();   // the 4 s start after warm-up
      if (!r || r.bottom <= 0 || r.top >= (w.innerHeight || 0) || r.right <= 0 || r.left >= (w.innerWidth || 0)) { v.seen = 0; return; }   // really on screen only
      if (!v.seen) v.seen = t; else if (t - v.seen > 4000) { v.watch = true; showPoster(v); warn('a view has not drawn in 4 s: poster shown', v.el.id || v.el.className); }
    });
  }, 1000);
  /* direct mode needs the cards around the view to let the canvas through: opts.host, else the nearest painted ancestors (up to the card) */
  function hostsOf(v) {
    if (v.hosts) return v.hosts;
    var out = v.host ? [v.host] : [], e = v.el.parentElement, n = 0;
    if (v.host && !v.host.__nqglFill) { var hs = w.getComputedStyle(v.host), hc = hs.backgroundColor, hm = /rgba?\(([^)]+)\)/.exec(hc || ''); if (hm) { var hp = hm[1].split(','); var ha = hp.length > 3 ? +hp[3] : 1; if (ha > 0.05) v.host.__nqglFill = colorOf(hc, ha).concat([parseFloat(hs.borderTopLeftRadius) || 0]); } }
    while (e && e !== d.body && e !== d.documentElement && n++ < 14) {
      if (e === v.host) { e = e.parentElement; continue; }
      var cs = w.getComputedStyle(e), bgc = cs.backgroundColor, m = /rgba?\(([^)]+)\)/.exec(bgc || ''), a = 1;
      if (m) { var parts = m[1].split(','); a = parts.length > 3 ? +parts[3] : 1; } else a = 0;
      var painted = a > 0.05 || cs.backgroundImage !== 'none' || (cs.backdropFilter && cs.backdropFilter !== 'none') || (cs.webkitBackdropFilter && cs.webkitBackdropFilter !== 'none');
      if (painted) { out.push(e); if (!e.__nqglFill && a > 0.05) e.__nqglFill = colorOf(bgc, a).concat([parseFloat(cs.borderTopLeftRadius) || 0]); }
      // keep walking to the page: every painted layer above a direct view dims it (brain / market saw ~50%)
      e = e.parentElement;
    }
    v.hosts = out; return out;
  }
  function colorOf(css, a) { var m = /rgba?\(([^)]+)\)/.exec(css || ''), p = m ? m[1].split(',') : [0, 0, 0]; return [+p[0] / 255, +p[1] / 255, +p[2] / 255, Math.min(1, a)]; }
  function fail(v) { disposeView(v); showPoster(v); }
  function disposeView(v) {
    if (v.inst && v.inst.dispose) { try { v.inst.dispose(); } catch (e) { warn('view dispose failed', e); } }
    if (v.scene) disposeTree(v.scene);
    if (FX && v.__fx) FX.dispose(v);
    if (v.cv) { v.cv.width = v.cv.height = 0; if (v.cv.parentNode) v.cv.parentNode.removeChild(v.cv); }   // iOS frees canvas memory now, not at GC
    v.inst = v.scene = v.camera = v.cv = v.cx = null; v.ticks = [];
    if (v.cur) { v.el.classList.remove('nqgl-direct', 'nqgl-drawn'); (v.hosts || []).forEach(function (h) { h.classList.remove('nqgl-hole'); delete h.__nqglFill; }); v.cur = null; v.hosts = null; }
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
      if (A.scene) { A.tex.needsUpdate = true; A.drawn = false; }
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
    d.documentElement.classList.remove('nqgl-live'); showDirect(false, true);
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
    try {   // a software renderer (CI / no GPU) is known slow: no readback probe needed (it would be a long task itself)
      var g = S.R.getContext(), ri = g.getExtension('WEBGL_debug_renderer_info');
      var name = ri ? String(g.getParameter(ri.UNMASKED_RENDERER_WEBGL) || '') : '';
      if (/swiftshader|llvmpipe|software|softpipe/i.test(name)) { B.slow = true; B.probeMs = 'software'; return; }
    } catch (e) { /* probe below */ }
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
    setTier();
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
    var warming = WQ.length > 0 || S.views.some(function (x) { return x.compiled && x.vis && !x.frames && !x.posterOn; });
    // the world renders ON DEMAND: every frame in a flight; ~30 fps while something moves (input, tilt, particles, a price, a
    // lightning flash: A.activeUntil); a slow 8 fps drift otherwise (none on software GL); frozen after 20 s idle or while scrolling
    var active = tNow < (A.activeUntil || 0), every = active ? 32 : (B.probeMs === 'software' ? 1e9 : 125);
    var ambDue = amb && (!A.drawn || !!A.fly || (!scrolling && !idle && !warming && tNow - A.at >= every));   // the world holds still while a view warms up
    showDirect(directs.length > 0);
    if (!blits.length && !ambDue && !directs.length && !(amb && scrolling)) { S.last = S.lastRaf = 0; return; }   // nothing to draw: sleep until kick()
    if (!blits.length && !dNeed && !ambDue && !scrolling && S.last) { S.last = S.lastRaf = 0; return; }   // nothing moved
    var gap = S.last ? tNow - S.last : 1000;
    if (S.lastRaf && (blits.length || dNeed) && touched) probe(tNow - S.lastRaf);
    S.lastRaf = tNow;
    var fast = touched || (directs.length && scrolling) || !!A.fly;                        // untouched: animated views at ~30 fps (battery)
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
      if (ambDue) { A.tick(Math.min(0.1, (tNow - (A.at || tNow)) / 1000) || 0.016); A.at = tNow; A.drawn = !A.fly; setTier(); FX.run(A, A.scene, A.wcam, A.pw, A.ph, A.fxo.threshold, false, sunRays()); }
      R.setViewport(0, S.ch - S.H, S.W, S.H);
      FX.composite(A, worldFx(), false);                                         // the low-res world + bloom, upscaled behind the page
    } else if (directs.length) { R.setViewport(0, 0, S.cw, S.ch); R.clear(true, true, false); }
    if (directs.length) refill(directs);
    for (i = 0; i < directs.length; i++) {
      v = directs[i];
      if (!gate(v)) continue;
      try { if (drawDirect(v, dt, scrolling && tNow - S.touchAt > 300)) { if (v.frames === 1) firsts++; S.rendered.push(v.handle); } } catch (e) { warn('view crashed', e); fail(v); }
    }
    S.raf = w.requestAnimationFrame(frame);
  }
  /* direct views need the canvas visible even without the ambient: a class on the CANVAS (not <html>, whose flips restyle the
     whole page), written only on a real change, and off only after 600 ms without direct views (no flicker on a frame gap) */
  function showDirect(on, now2) {
    var t = now();
    if (on) S.showSeen = t;
    var want = on || (!now2 && t - (S.showSeen || 0) < 600);
    if (want === !!S.showOn || !S.canvas) return;
    S.showOn = want; S.canvas.classList.toggle('nqgl-show', want);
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
    if (v.fx) FX.run(v, v.scene, v.camera, pw, ph, v.fx.threshold);
    R.setViewport(0, 0, cw, ch);
    R.setScissor(0, 0, cw, ch);
    R.setScissorTest(true);
    R.clear(true, true, false);
    if (v.fx) FX.composite(v, v.fx, true); else R.render(v.scene, v.camera);
    var t0 = now();
    v.cx.clearRect(0, 0, pw, ph);
    if (v.backdrop) { v.cx.fillStyle = 'rgba(7,4,12,' + v.backdrop + ')'; v.cx.fillRect(0, 0, pw, ph); }   // the stage hides the world behind it
    v.cx.drawImage(S.canvas, 0, bufH - ph, pw, ph, 0, 0, pw, ph);
    if (!v.still) blitTime(now() - t0);
    v.frames++; v.dirty = false; if (v.frames === 1) drew(v);
  }
  /* direct: the view's image lives in its own target, rendered only when it changes (animated views every frame, still views on
     invalidate, nothing while the page scrolls); every canvas redraw just composites that image at the element's rectangle */
  var NOFX = { bloom: 0, chroma: 0, grain: 0, vignette: 0, toneMap: false };
  /* the cards made transparent for direct views get their own colour back, drawn over the world in their full rounded shape
     (outermost first, each once per frame): the page looks exactly like copy mode, no square behind the 3D */
  function refill(list) {
    var seen = [], R = S.R, cy = S.ch;
    list.forEach(function (v) { (v.hosts || []).forEach(function (h) { if (h.__nqglFill && seen.indexOf(h) < 0) seen.push(h); }); });
    seen.sort(function (a, b) { return a.contains(b) ? -1 : b.contains(a) ? 1 : 0; });
    seen.forEach(function (h) {
      var r = h.getBoundingClientRect(), f = h.__nqglFill;
      var x0 = Math.max(0, r.left), y0 = Math.max(0, r.top), x1 = Math.min(S.W, r.right), y1 = Math.min(S.H, r.bottom);
      if (x1 - x0 < 1 || y1 - y0 < 1) return;
      R.setViewport(r.left, cy - r.bottom, r.width, r.height); R.setScissor(x0, cy - y1, x1 - x0, y1 - y0); R.setScissorTest(true);
      FX.fill(f[0], f[1], f[2], f[3], r.width * S.dpr, r.height * S.dpr, f[4] * S.dpr);
    });
  }
  function drawDirect(v, dt, frozen) {
    var r = v.el.getBoundingClientRect(), x0 = Math.max(0, r.left), y0 = Math.max(0, r.top), x1 = Math.min(S.W, r.right), y1 = Math.min(S.H, r.bottom);
    if (v.clip) { var c = v.clip.getBoundingClientRect(); x0 = Math.max(x0, c.left); y0 = Math.max(y0, c.top); x1 = Math.min(x1, c.right); y1 = Math.min(y1, c.bottom); }
    if (x1 - x0 < 1 || y1 - y0 < 1) return false;
    var R = S.R, cy = S.ch, pw = Math.floor(v.w * S.dpr), ph = Math.floor(v.h * S.dpr);
    var fresh = !v.__fx || v.__fx.w !== pw || v.__fx.h !== ph || !v.sized || (!frozen && (!v.still || v.dirty || now() < v.until));
    if (fresh) {
      prep(v, dt, v.w, v.h);
      FX.run(v, v.scene, v.camera, pw, ph, v.fx ? v.fx.threshold : 1, !v.fx);
      v.frames++; v.dirty = false;
    }
    R.setViewport(r.left, cy - r.bottom, r.width, r.height);
    R.setScissor(x0, cy - y1, x1 - x0, y1 - y0);
    R.setScissorTest(true);
    if (v.backdrop) {   // the lane's stage hides the world behind it (opaque or dimmed), in the element's rounded shape
      if (v.rad == null) v.rad = parseFloat(w.getComputedStyle(v.el).borderTopLeftRadius) || 0;
      FX.fill(7 / 255, 4 / 255, 12 / 255, v.backdrop, r.width * S.dpr, r.height * S.dpr, v.rad * S.dpr);
    }
    FX.composite(v, v.fx || NOFX, true);
    if (fresh && v.frames === 1) drew(v);
    return fresh;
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
  w.addEventListener('scroll', function () { A.scroll = w.pageYOffset || 0; S.scrollAt = S.inputAt = now(); A.activeUntil = now() + 1200; kick(); }, { passive: true });
  ['pointerdown', 'touchstart', 'touchmove'].forEach(function (ev) { w.addEventListener(ev, function () { S.touchAt = now(); }, { passive: true, capture: true }); });
  ['pointerdown', 'pointermove', 'touchstart', 'keydown', 'wheel'].forEach(function (ev) {
    w.addEventListener(ev, function () { var idle = now() - S.inputAt > 20000; S.inputAt = now(); A.activeUntil = Math.max(A.activeUntil || 0, now() + 1500); if (idle || !S.raf) kick(); }, { passive: true, capture: true });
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

  /* ---------- v7: the WORLD (the page background) + post-FX ----------
     One real 3D scene behind the page: a nebula sky dome with god-rays, a horizon arc that is the session clock (RTH 9:30-16:00 ET),
     a dark landscape whose front ridge is the real NQ price path (ambient.setPrice / setPrices; no data = no ridge glow), dust, depth
     fog. Rendered into a low-res target (1 CSS px per pixel, 0.6 on low) at <= 30 fps, bloom + chromatic edge + grain + vignette,
     upscaled behind the page. Frozen while scrolling and after 20 s idle; a station flight renders every frame. No grid floor. */
  var A = { on: false, paused: false, ready: false, scene: null, wcam: null, prices: [], scroll: 0, scrollS: 0, t: 0, contents: [], pending: [],
    station: 'command', fly: null, defaults: true, dims: { command: 0, worlds: 0, more: 0.2 }, dim: null, clock: undefined, wx: { band: null, k: 0, flash: 0, next: 0 }, fxo: { bloom: 0.85, chroma: 0.0006, grain: 0.035, vignette: 0.55, threshold: 0.75, rays: 0.55 } };
  var STATIONS = {
    command: { pos: [0, 5, 15], look: [0, 3, -20] },   trade: { pos: [-9, 3.2, 8], look: [-7, 2.6, -18] },
    accounts: { pos: [13, 6, 12], look: [11, 3, -20] }, worlds: { pos: [0, 24, 22], look: [0, 0, -26] },
    brain: { pos: [-21, 7, 10], look: [-25, 4, -20] },  core: { pos: [25, 4.5, 7], look: [27, 4, -20] },
    market: { pos: [0, 10, 4], look: [0, 7, -40] },     ports: { pos: [-35, 5, 12], look: [-37, 2, -16] },
    journal: { pos: [37, 5, 12], look: [39, 2, -18] },  perf: { pos: [-47, 8, 14], look: [-47, 3, -20] },
    system: { pos: [49, 6, 14], look: [51, 2, -18] },   more: { pos: [0, 14, 30], look: [0, 4, -20] }
  };
  var TER = { cols: 168, rows: 56, width: 150, depth: 70, z0: -22, ridgeZ: -16, ridgeH: 7.5 };

  var ET = { fmt: null, at: 0, v: 0 };
  function etMinutes() {   // minutes since midnight in New York (session clock = real time); the formatter is made once, read <= 1/s
    var t = Date.now(); if (t - ET.at < 1000) return ET.v; ET.at = t;
    try {
      ET.fmt = ET.fmt || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' });
      var p = ET.fmt.formatToParts(new Date());
      var h = 0, m = 0; p.forEach(function (x) { if (x.type === 'hour') h = +x.value; if (x.type === 'minute') m = +x.value; });
      return (ET.v = h * 60 + m);
    } catch (e) { var dd = new Date(); return (ET.v = dd.getUTCHours() * 60 + dd.getUTCMinutes() - 300); }
  }
  function sessionProgress() {   // RTH 9:30-16:00 ET; worlds can hand the real clock (null = no session: halt / weekend -> no gold)
    if (A.clock !== undefined) return A.clock == null ? 0 : Math.max(0, Math.min(1, +A.clock || 0));
    var wd = new Date().getUTCDay(); if (wd === 0 || wd === 6) return 0;
    return Math.max(0, Math.min(1, (etMinutes() - 570) / 390));
  }

  function nebulaTex(T) {   // 128x128 tileable value-noise fbm, two fields (R, G), made once on the CPU (~5 ms)
    var N = 128, data = new Uint8Array(N * N * 4), o, x, y;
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
    var t = new T.DataTexture(data, N, N, T.RGBAFormat);
    t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = t.minFilter = T.LinearFilter; t.needsUpdate = true;
    return t;
  }

  /* post-FX: own lightweight passes on the shared renderer. fx.run(owner, scene, cam, pw, ph) renders into owner's targets and
     blurs the bright parts (3 levels); fx.composite(owner, opts, over) draws base + bloom (+ chroma, grain, vignette) into the
     current target/viewport (over = premultiplied 'over' blending for views, else opaque). */
  var FX = null;
  /* device tiers for the post-FX: high = 3 bloom levels + 32-tap light shafts + chroma + grain; mid (weak GPU / software) =
     2 levels + 16 taps, no chroma; low (quality low) = 1 level, no shafts. NQX.gl.tier names it. */
  var TIER = { name: 'high', levels: 3, rays: 32 };
  function setTier() {
    var t = S.q === 'low' ? 'low' : (B.slow ? 'mid' : 'high');
    TIER.name = t; TIER.levels = t === 'high' ? 3 : t === 'mid' ? 2 : 1; TIER.rays = t === 'high' ? 32 : t === 'mid' ? 16 : 0;
  }
  function makeFX(T, R) {
    var V = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
    var cam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new T.Mesh(new T.PlaneGeometry(2, 2)), qs = new T.Scene();
    quad.frustumCulled = false; qs.add(quad);
    function sm(u, f, blend) {
      return new T.ShaderMaterial({ uniforms: u, vertexShader: V, fragmentShader: f, depthTest: false, depthWrite: false, blending: blend || T.NoBlending });
    }
    var bright = sm({ uT: { value: null }, uThr: { value: 0.42 } },
      'uniform sampler2D uT; uniform float uThr; varying vec2 vUv; void main(){ vec4 c = texture2D(uT, vUv); float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c.rgb * smoothstep(uThr, uThr + 0.35, l), 1.0); }');
    var blur = sm({ uT: { value: null }, uD: { value: new T.Vector2() } },
      'uniform sampler2D uT; uniform vec2 uD; varying vec2 vUv; void main(){ vec3 c = texture2D(uT, vUv).rgb * 0.2270;' +
      ' c += texture2D(uT, vUv + uD * 1.3846).rgb * 0.3162; c += texture2D(uT, vUv - uD * 1.3846).rgb * 0.3162;' +
      ' c += texture2D(uT, vUv + uD * 3.2308).rgb * 0.0703; c += texture2D(uT, vUv - uD * 3.2308).rgb * 0.0703; gl_FragColor = vec4(c, 1.0); }');
    var shafts = sm({ uT: { value: null }, uL: { value: new T.Vector2(0.5, 0.5) }, uN: { value: 32 } },
      'uniform sampler2D uT; uniform vec2 uL; uniform float uN; varying vec2 vUv; void main(){ vec2 dt = (vUv - uL) * 0.9 / uN; vec2 uv = vUv; vec3 acc = vec3(0.0); float il = 1.0;' +
      ' for (int i = 0; i < 40; i++) { if (float(i) >= uN) break; uv -= dt; acc += texture2D(uT, uv).rgb * il; il *= 0.955; } gl_FragColor = vec4(acc / uN * 2.2, 1.0); }');
    var compF = [
      'uniform sampler2D uBase; uniform sampler2D uB1; uniform sampler2D uB2; uniform sampler2D uB3;',
      'uniform float uBloom; uniform float uChroma; uniform float uGrain; uniform float uVig; uniform float uTime; uniform vec2 uRes; uniform float uView; uniform float uTM; uniform float uExp;',
      'uniform vec3 uLW; uniform sampler2D uRays; uniform float uRayK; uniform float uTop; uniform float uTopH;',
      'varying vec2 vUv;',
      'float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }',
      'void main(){',
      '  vec2 d = vUv - 0.5; vec4 b = texture2D(uBase, vUv); vec3 c = b.rgb;',
      '  if (uChroma > 0.0) { c.r = texture2D(uBase, vUv + d * uChroma * 4.0).r; c.b = texture2D(uBase, vUv - d * uChroma * 4.0).b; }',
      '  vec3 bl = (texture2D(uB1, vUv).rgb * uLW.x + texture2D(uB2, vUv).rgb * uLW.y + texture2D(uB3, vUv).rgb * uLW.z) * uBloom;',
      '  bl += texture2D(uRays, vUv).rgb * uRayK * vec3(0.85, 0.7, 1.0);',   // light shafts, violet-gold
      '  c += bl;',
      '  c = uTM > 0.5 ? clamp((c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0) : clamp(c, 0.0, 1.0);',   // ACES-style tone map: light rolls off, never a white blob
      '  c += (hash(vUv * uRes + fract(uTime * 7.31) * 91.0) - 0.5) * uGrain;',
      '  c *= (1.0 - uVig * dot(d, d) * 1.7) * uExp;',
      '  c *= 1.0 - uTop * smoothstep(1.0 - uTopH, 1.0 - uTopH * 0.35, vUv.y);',   // data sections: the band behind section heads stays dark
      '  float a = uView > 0.5 ? clamp(max(b.a, max(bl.r, max(bl.g, bl.b))), 0.0, 1.0) : 1.0;',
      '  gl_FragColor = vec4(max(c, 0.0), a);',
      '}'].join('\n');
    var U = function () { return { uBase: { value: null }, uB1: { value: null }, uB2: { value: null }, uB3: { value: null }, uBloom: { value: 1 }, uChroma: { value: 0 },
      uGrain: { value: 0 }, uVig: { value: 0 }, uTime: { value: 0 }, uRes: { value: new T.Vector2(1, 1) }, uView: { value: 0 }, uTM: { value: 1 }, uExp: { value: 1 },
      uLW: { value: new T.Vector3(0.55, 0.8, 1.1) }, uRays: { value: null }, uRayK: { value: 0 }, uTop: { value: 0 }, uTopH: { value: 0.25 } }; };
    var compOpaque = sm(U(), compF), compOver = sm(U(), compF, T.CustomBlending);
    var fillM = sm({ uC: { value: new T.Color() }, uA: { value: 1 }, uS: { value: new T.Vector2(1, 1) }, uR: { value: 0 } },
      'uniform vec3 uC; uniform float uA; uniform vec2 uS; uniform float uR; varying vec2 vUv; void main(){ vec2 p = (vUv - 0.5) * uS; vec2 q = abs(p) - uS * 0.5 + uR; float dd = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - uR; float k = clamp(0.5 - dd, 0.0, 1.0); gl_FragColor = vec4(uC * uA * k, uA * k); }',
      T.CustomBlending);
    fillM.blendSrc = T.OneFactor; fillM.blendDst = T.OneMinusSrcAlphaFactor; fillM.transparent = true;   // premultiplied 'over', rounded corners
    compOver.blendSrc = T.OneFactor; compOver.blendDst = T.OneMinusSrcAlphaFactor; compOver.transparent = true;
    function rt(w, h, depth) { return new T.WebGLRenderTarget(Math.max(2, w), Math.max(2, h), { depthBuffer: !!depth, stencilBuffer: false }); }
    function pass(m, target) { quad.material = m; R.setRenderTarget(target); R.render(qs, cam); }
    function chain(o, pw, ph) {
      var c = o.__fx;
      if (c && c.w === pw && c.h === ph) return c;
      if (c) dispose(o);
      c = o.__fx = { w: pw, h: ph, base: rt(pw, ph, true), lv: [] };
      for (var i = 1; i <= 3; i++) { var lw = Math.max(2, pw >> i), lh = Math.max(2, ph >> i); c.lv.push({ a: rt(lw, lh), b: rt(lw, lh), w: lw, h: lh }); }
      return c;
    }
    function dispose(o) { var c = o.__fx; if (!c) return; c.base.dispose(); c.lv.forEach(function (l) { l.a.dispose(); l.b.dispose(); }); o.__fx = null; }
    return {
      run: function (o, scene, camera, pw, ph, thr, baseOnly, rays) {
        var c = chain(o, pw, ph), prevClear = R.getClearAlpha(), nl = TIER.levels;
        R.setRenderTarget(c.base); R.setClearColor(0x000000, 0); R.clear(true, true, false); R.render(scene, camera);
        if (baseOnly) { R.setRenderTarget(null); R.setClearColor(0x000000, prevClear); return; }
        bright.uniforms.uT.value = c.base.texture; bright.uniforms.uThr.value = thr == null ? 0.42 : thr; pass(bright, c.lv[0].a);
        for (var i = 0; i < nl; i++) {   // bloom levels by device tier (high 3, mid 2, low 1)
          var l = c.lv[i];
          if (i > 0) { blur.uniforms.uT.value = c.lv[i - 1].a.texture; blur.uniforms.uD.value.set(1 / c.lv[i - 1].w, 0); pass(blur, l.a); }
          blur.uniforms.uT.value = l.a.texture; blur.uniforms.uD.value.set(1 / l.w, 0); pass(blur, l.b);
          blur.uniforms.uT.value = l.b.texture; blur.uniforms.uD.value.set(0, 1 / l.h); pass(blur, l.a);
        }
        o.__lv = nl;
        // volumetric light shafts: the bright pass smeared toward the light's screen position (radial blur), quarter res
        o.__rays = 0;
        if (rays && TIER.rays > 0 && rays.on) {
          shafts.uniforms.uT.value = c.lv[0].a.texture; shafts.uniforms.uL.value.copy(rays.uv); shafts.uniforms.uN.value = TIER.rays;
          pass(shafts, c.lv[1].b); o.__rays = rays.k;
        }
        R.setRenderTarget(null); R.setClearColor(0x000000, prevClear);
      },
      composite: function (o, opt, over) {
        var c = o.__fx; if (!c) return;
        var m = over ? compOver : compOpaque, u = m.uniforms;
        u.uBase.value = c.base.texture; u.uB1.value = c.lv[0].a.texture; u.uB2.value = c.lv[1].a.texture; u.uB3.value = c.lv[2].a.texture;
        u.uBloom.value = opt.bloom == null ? 1 : opt.bloom; u.uChroma.value = opt.chroma || 0; u.uGrain.value = opt.grain || 0;
        u.uVig.value = opt.vignette || 0; u.uTime.value = now() / 1000; u.uRes.value.set(c.w, c.h); u.uView.value = over ? 1 : 0; u.uTM.value = opt.toneMap === false ? 0 : 1; u.uExp.value = opt.exposure == null ? 1 : opt.exposure;
        var nl = o.__lv || 3; u.uLW.value.set(nl >= 1 ? (nl === 1 ? 1.6 : 0.55) : 0, nl >= 2 ? (nl === 2 ? 1.4 : 0.8) : 0, nl >= 3 ? 1.1 : 0);
        u.uRays.value = c.lv[1].b.texture; u.uRayK.value = o.__rays || 0;
        u.uTop.value = opt.top || 0; u.uTopH.value = opt.topH || 0.25;
        quad.material = m; R.render(qs, cam);
      },
      /* fill the current viewport/scissor with a colour at alpha (normal blending): a direct view's card colour, under the 3D */
      fill: function (r, g, b, a, w2, h2, rad) { var u = fillM.uniforms; u.uC.value.setRGB(r, g, b); u.uA.value = a; u.uS.value.set(w2, h2); u.uR.value = rad || 0; quad.material = fillM; R.render(qs, cam); },
      dispose: dispose,
      warm: function () { var sc = new T.Scene(), q2 = quad.clone(); q2.material = compOpaque; sc.add(q2); var q3 = quad.clone(); q3.material = blur; sc.add(q3); var q4 = quad.clone(); q4.material = bright; sc.add(q4); var q5 = quad.clone(); q5.material = compOver; sc.add(q5); return sc; }
    };
  }

  function initAmbient(T) {
    ensureBg();
    FX = makeFX(T, S.R);
    var sc = A.scene = new T.Scene();
    A.wcam = new T.PerspectiveCamera(55, Math.max(1, S.W) / Math.max(1, S.H), 0.1, 240);
    A.cam = A.wcam;
    var st = STATIONS[A.station] || STATIONS.command;
    A.cur = { pos: new T.Vector3().fromArray(st.pos), look: new T.Vector3().fromArray(st.look), fov: 55 };
    A.tex = nebulaTex(T); A.tex.__nqglShared = true;
    A.fog = { color: new T.Color('#06030c'), density: 0.022 };
    // sky dome: nebula + stars + god-ray glow (a low sun of violet/gold light behind the ridge)
    A.sky = new T.Mesh(new T.SphereGeometry(150, 32, 16), new T.ShaderMaterial({
      side: T.BackSide, depthWrite: false, fog: false,
      uniforms: { uNeb: { value: A.tex }, uTime: { value: 0 }, uSun: { value: new T.Vector3(0.18, 0.02, -1).normalize() }, uStorm: { value: 0 }, uFlash: { value: 0 } },
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: [
        'uniform sampler2D uNeb; uniform float uTime; uniform vec3 uSun; uniform float uStorm; uniform float uFlash; varying vec3 vD;',
        'float hash(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }',
        'void main(){',
        '  vec3 d = normalize(vD); float y = d.y;',
        '  vec2 uv = vec2(atan(d.z, d.x) / 6.28318 * 3.0, y * 1.4);',
        '  float n1 = texture2D(uNeb, uv * 0.7 + vec2(uTime * 0.002, 0.0)).r, n2 = texture2D(uNeb, uv * 1.6 - vec2(uTime * 0.003, 0.0) + n1 * 0.3).g;',
        '  float neb = smoothstep(0.45, 1.0, n1 * 0.6 + n2 * 0.55) * smoothstep(-0.05, 0.25, y);',
        '  vec3 col = mix(vec3(0.05, 0.02, 0.10), vec3(0.008, 0.004, 0.02), smoothstep(0.0, 0.7, y));',
        '  col += vec3(0.62, 0.35, 0.93) * neb * 0.32 + vec3(0.30, 0.69, 0.95) * pow(neb, 4.0) * 0.12;',
        '  col += vec3(0.40, 0.18, 0.70) * exp(-abs(y) * 9.0) * 0.55;',                       // horizon band
        '  float s = max(dot(d, uSun), 0.0);',
        '  float rays = 0.6 + 0.4 * sin(atan(d.y - uSun.y, d.x - uSun.x) * 22.0 + uTime * 0.15);',
        '  col += vec3(0.35, 0.71, 0.95) * pow(s, 1400.0) * 0.6 + vec3(0.95, 0.65, 0.4) * pow(s, 120.0) * 0.14 + vec3(0.62, 0.35, 0.93) * pow(s, 14.0) * 0.16 * rays;',   // a low sun + faint god-rays
        '  vec3 g = floor(d * 220.0); float h = hash(g);',
        '  col += vec3(0.9, 0.85, 1.0) * step(0.9975, h) * (0.5 + 0.5 * sin(uTime * (1.0 + h * 3.0) + h * 50.0)) * smoothstep(0.0, 0.2, y) * 1.4;',
        '  float au = texture2D(uNeb, vec2(uv.x * 0.5 + uTime * 0.004, 0.3)).g;',   // aurora curtains: the sky is never a void
        '  col += mix(vec3(0.47, 0.86, 0.54), vec3(0.62, 0.35, 0.93), au) * smoothstep(0.12, 0.3, y) * smoothstep(0.75, 0.32, y) * pow(au, 3.0) * 0.35 * (1.0 - uStorm);',
        '  col *= mix(mix(1.0, 0.8, smoothstep(0.06, 0.3, y)), 1.0, pow(s, 1400.0));',   // the panel zone 20% darker, the sun core kept
        '  col *= 1.0 - uStorm * 0.45; col += vec3(0.75, 0.7, 1.0) * uFlash * 0.55 * smoothstep(-0.05, 0.4, y);',
        '  gl_FragColor = vec4(col, 1.0);',
        '}'].join('\n')
    }));
    A.sky.renderOrder = -10; A.sky.frustumCulled = false; sc.add(A.sky);
    // the horizon arc = the session clock (RTH 9:30-16:00 ET): gold up to now, violet after, a bright 'now' bead
    A.arc = new T.Mesh(new T.TorusGeometry(58, 0.14, 8, 220, Math.PI), new T.ShaderMaterial({
      transparent: true, depthWrite: false, blending: T.AdditiveBlending,
      uniforms: { uP: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform float uP; varying vec2 vUv; void main(){ float x = 1.0 - vUv.x; vec3 c = x < uP ? vec3(0.29, 0.69, 0.95) * 1.6 : vec3(0.45, 0.25, 0.75) * 0.45; float head = exp(-abs(x - uP) * 90.0); gl_FragColor = vec4(c + vec3(0.60, 0.84, 1.00) * head * 2.5, 1.0); }'
    }));
    A.arc.position.set(0, -6, -95); sc.add(A.arc);
    A.bead = H.glowSprite('gold', 2.6); A.bead.material.opacity = 0.75; sc.add(A.bead);
    // the landscape: decorative far ranges + the front ridge = the real price path (glow only with real data)
    A.hts = new Float32Array(TER.cols * TER.rows); A.glow = new Float32Array(TER.cols * TER.rows);
    A.terrain = H.terrain(A.hts, { cols: TER.cols, rows: TER.rows, width: TER.width, depth: TER.depth, height: 1, glow: A.glow,
      fogColor: A.fog.color, fogDensity: A.fog.density });
    A.terrain.position.set(0, -1.2, TER.z0); sc.add(A.terrain);
    buildHeights();
    // dust motes drifting in the light
    var n = S.q === 'low' ? 160 : 360, pos = new Float32Array(n * 3);
    for (var i = 0; i < n; i++) { pos[i * 3] = (Math.random() - 0.5) * 120; pos[i * 3 + 1] = Math.random() * 18; pos[i * 3 + 2] = -Math.random() * 60 + 15; }
    var dg = new T.BufferGeometry(); dg.setAttribute('position', new T.BufferAttribute(pos, 3));
    A.dust = new T.Points(dg, new T.PointsMaterial({ map: H.glowSprite('violet', 1).material.map, color: new T.Color(C.violet), size: 0.22, transparent: true,
      blending: T.AdditiveBlending, depthWrite: false, opacity: 0.55 }));
    A.dust.frustumCulled = false; sc.add(A.dust);
    var k = S.q === 'low' ? 0.6 : (B.slow ? 0.5 : 1);   // a weak GPU (slow copies) gets a half-res world
    A.pw = Math.max(4, Math.round(S.W * k)); A.ph = Math.max(4, Math.round(S.H * k));
    A.on = ambientWanted();
    var warm = FX.warm(); warm.add(A.sky.clone()); warm.add(A.arc.clone()); warm.add(A.terrain.clone()); warm.add(A.dust.clone());
    precompile(warm, A.wcam, function () {
      A.ready = true;
      if (A.pendingStation) { var ps = STATIONS[A.pendingStation]; if (ps) { A.cur.pos.fromArray(ps.pos); A.cur.look.fromArray(ps.look); } }
      A.pending.splice(0).forEach(function (f) { f(); });
      if (A.on && S.q !== 'off') d.documentElement.classList.add('nqgl-live');
      kick();
    });
  }
  function buildHeights() {   // rows run back (0) to front (rows-1); the ridge row sits near the front
    if (!A.hts) return;
    var cols = TER.cols, rows = TER.rows, p = A.prices, n = p.length, lo = Infinity, hi = -Infinity, i, r, c;
    for (i = 0; i < n; i++) { if (p[i] < lo) lo = p[i]; if (p[i] > hi) hi = p[i]; }
    var has = n >= 2, span = hi - lo || 1, rr = Math.round((TER.ridgeZ - (TER.z0 - TER.depth / 2)) / TER.depth * (rows - 1));
    for (c = 0; c < cols; c++) {
      var px = 0.35;
      if (has) { var f = c / (cols - 1) * (n - 1), a = Math.floor(f), b = Math.min(n - 1, a + 1); px = ((p[a] + (p[b] - p[a]) * (f - a)) - lo) / span; }
      for (r = 0; r < rows; r++) {
        var x = c / (cols - 1), z = r / (rows - 1), back = 1 - z;
        // far ranges (scenery): layered sines, taller toward the back, kept below the ridge line in front
        var far = (0.5 + 0.5 * Math.sin(x * 23.0 + 1.7) * Math.sin(x * 7.3 + z * 4.0)) * (0.35 + 0.65 * Math.pow(back, 1.4)) * 9.0 * back;
        far += (0.5 + 0.5 * Math.sin(x * 61.0 + z * 9.0)) * 1.2 * back;
        var dz = (r - rr) / 3.2, ridge = (has ? (1.2 + px * TER.ridgeH) : 2.2) * Math.exp(-dz * dz);
        var front = z > rr / (rows - 1) ? (0.5 + 0.5 * Math.sin(x * 31.0 + z * 13.0)) * 0.6 + (0.5 + 0.5 * Math.sin(x * 9.0 - z * 5.0)) * 0.9 : 0;
        var h = z > rr / (rows - 1) ? Math.max(front, ridge) : Math.max(far, ridge);   // rolling low ground in front: no void, no grid
        A.hts[r * cols + c] = h;
        A.glow[r * cols + c] = has ? Math.exp(-dz * dz * 9.0) : 0;
      }
    }
    if (A.terrain) A.terrain.setHeights(A.hts, A.glow);
    A.drawn = false;
  }

  A.tick = function (dt) {
    var T = S.T, k = S.q === 'low' ? 0.6 : (B.slow ? 0.5 : 1);
    A.t += dt;
    A.pw = Math.max(4, Math.round(S.W * k)); A.ph = Math.max(4, Math.round(S.H * k));
    A.scrollS += (A.scroll - A.scrollS) * Math.min(1, dt * 5);
    if (Math.abs(A.scroll - A.scrollS) > 0.5) A.drawn = false;
    A.sky.material.uniforms.uTime.value = A.t;
    var wx = A.wx, storm = wx.band === 'storm';
    A.terrain.material.uniforms.uFD.value = A.fog.density = 0.022 + wx.k * 0.03;
    A.sky.material.uniforms.uStorm.value = wx.k * (storm ? 1 : 0.4);
    if (storm && now() > wx.next) { wx.flash = 1; wx.next = now() + 3500 + Math.random() * 6000; A.activeUntil = now() + 400; }   // lightning: storm band only (real VIX)
    wx.flash = Math.max(0, wx.flash - dt * 6); A.sky.material.uniforms.uFlash.value = wx.flash;
    if (wx.flash > 0) A.drawn = false;
    var sp = sessionProgress(); A.arc.material.uniforms.uP.value = sp;
    var ang = Math.PI * (1 - sp); A.bead.position.set(A.arc.position.x + Math.cos(ang) * 58, A.arc.position.y + Math.sin(ang) * 58, A.arc.position.z + 0.5);
    var dp = A.dust.geometry.attributes.position.array;
    for (var i = 1; i < dp.length; i += 3) { dp[i] += dt * 0.25; if (dp[i] > 18) dp[i] = 0; }
    A.dust.geometry.attributes.position.needsUpdate = true;
    // camera: station pose (or a flight), slow drift, scroll parallax (descends as the page scrolls)
    var fov = 55, fl = A.fly;
    if (fl) {
      var e = Math.min(1, (now() - fl.t0) / fl.ms), q = e < 0.5 ? 4 * e * e * e : 1 - Math.pow(-2 * e + 2, 3) / 2;
      if (fl.curve) fl.curve.getPoint(q, A.cur.pos); else A.cur.pos.lerpVectors(fl.p0, fl.p1, q);
      A.cur.look.lerpVectors(fl.l0, fl.l1, q);
      var kick2 = Math.sin(Math.PI * e); fov += kick2 * 14; A.warp = kick2;
      if (e >= 1) { A.fly = null; A.warp = 0; A.activeUntil = now() + 800; var res = fl.done; if (res) res(A.station); }
    }
    var c = A.wcam, sy = A.scrollS / Math.max(1, S.H);
    tiltStep();
    c.position.set(A.cur.pos.x + Math.sin(A.t * 0.07) * 0.7 + TL.x * 1.6, A.cur.pos.y + Math.sin(A.t * 0.05) * 0.3 - Math.min(sy, 4) * 0.9 - TL.y * 0.8, A.cur.pos.z);
    c.lookAt(A.cur.look.x + TL.x * 0.6, A.cur.look.y - Math.min(sy, 4) * 0.6 - TL.y * 0.3, A.cur.look.z);
    if (c.fov !== fov || c.aspect !== S.W / S.H) { c.fov = fov; c.aspect = S.W / Math.max(1, S.H); c.updateProjectionMatrix(); }
    A.contents.forEach(function (x) { if (x.inst && x.inst.update) { try { x.inst.update(dt, A.t); } catch (err) { warn('world content crashed', err); x.inst = null; } } });
  };
  function sunRays() {   // where the sun sits on screen (0..1); shafts fade out as it leaves the view
    var T = S.T, c = A.wcam, d = A.sky.material.uniforms.uSun.value;
    var p = (A.__sp || (A.__sp = new T.Vector3())).copy(d).multiplyScalar(100).add(c.position).project(c);
    var on = p.z < 1 && Math.abs(p.x) < 1.6 && Math.abs(p.y) < 1.6;
    var k = on ? (1 - Math.min(1, Math.max(Math.abs(p.x), Math.abs(p.y)) / 1.6)) * (A.fxo.rays == null ? 0.55 : A.fxo.rays) : 0;
    return { on: on && k > 0.01, uv: (A.__suv || (A.__suv = new T.Vector2())).set(p.x * 0.5 + 0.5, p.y * 0.5 + 0.5), k: k * (1 - (A.dim || 0)) };
  }
  function worldFx() {
    var o = A.fxo, low = S.q === 'low';
    // data-heavy sections dim the world so panels and numbers read (critic: >= 4.5:1); Command / Worlds keep it full
    var target = A.dims.hasOwnProperty(A.station) ? A.dims[A.station] : 0.4;
    A.dim = (A.dim == null ? target : A.dim) + (target - A.dim) * 0.15;
    if (Math.abs(target - A.dim) > 0.005) A.drawn = false;
    return { bloom: o.bloom * (low ? 0.8 : 1), chroma: low ? 0 : o.chroma + (A.warp || 0) * 0.012, grain: low ? 0 : o.grain, vignette: o.vignette, exposure: 1 - A.dim,
      top: Math.min(0.85, A.dim * 1.6), topH: Math.min(0.5, 240 / Math.max(240, S.H)) };   // the top ~240 px (section heads) darker still
  }

  /* NQX.gl.station(name, {ms}): a 250-400 ms camera flight through the world (warp: FOV kick + chroma). Resolves with the name. */
  function station(name, o) {
    o = o || {};
    var st = STATIONS[name]; if (!st) return Promise.resolve(A.station);
    A.station = name;
    A.contents.forEach(function (x) { if (x.inst && x.inst.station) { try { x.inst.station(name); } catch (e) { /* lane */ } } });
    fire('nqx-gl-station', { name: name });
    if (!A.ready || !A.cur) { A.pendingStation = name; return Promise.resolve(name); }
    var ms = o.ms == null ? 340 : Math.max(0, Math.min(1200, o.ms));   // default: 340 ms + up to 280 ms for far stations (below)
    if (S.q === 'off' || (mqReduce && mqReduce.matches) || ms === 0) {
      A.cur.pos.fromArray(st.pos); A.cur.look.fromArray(st.look); A.drawn = false; kick(); return Promise.resolve(name);
    }
    return new Promise(function (res) {
      var T = S.T;
      var p0 = A.cur.pos.clone(), p1 = new T.Vector3().fromArray(st.pos), dist = p0.distanceTo(p1);
      // a spline that rises over the landscape between stations (higher for far jumps), not a straight line
      var mid = p0.clone().lerp(p1, 0.5); mid.y += 2 + dist * 0.16; mid.z += 2 + dist * 0.05;
      if (o.ms == null) ms = Math.round(340 + Math.min(280, dist * 5));
      A.fly = { t0: now(), ms: ms, p0: p0, l0: A.cur.look.clone(), p1: p1, l1: new T.Vector3().fromArray(st.look), done: res,
        curve: dist > 1 ? new T.CatmullRomCurve3([p0, mid, p1], false, 'centripetal') : null };
      A.drawn = false; kick();
    });
  }
  function addWorld(setup) {
    var x = { inst: null, group: null, dead: false };
    var go = function () {
      if (x.dead) return;
      var T = S.T; x.group = new T.Group(); A.scene.add(x.group);
      try {
        x.inst = setup({ scene: x.group, THREE: T, h: H, C: C, camera: A.wcam, station: A.station, prices: A.prices.slice(), quality: S.q,
          fog: A.fog, invalidate: function (ms) { A.drawn = false; if (ms) A.activeUntil = Math.max(A.activeUntil || 0, now() + ms); kick(); } }) || {};
      } catch (e) { warn('world content setup failed', e); }
      A.contents.push(x); A.drawn = false; kick();
    };
    if (A.ready) go(); else A.pending.push(go);
    return { remove: function () {
      x.dead = true; var i = A.contents.indexOf(x); if (i >= 0) A.contents.splice(i, 1);
      if (x.inst && x.inst.dispose) { try { x.inst.dispose(); } catch (e) { /* lane */ } }
      if (x.group) { A.scene.remove(x.group); disposeTree(x.group); }
      A.drawn = false; kick();
    } };
  }
  function pricesChanged() {
    buildHeights(); A.activeUntil = now() + 2000;
    var arr = A.prices.slice();
    A.contents.forEach(function (x) { if (x.inst && x.inst.prices) { try { x.inst.prices(arr); } catch (e) { /* lane */ } } });
    kick();
  }
  var ambient = {
    setPrice: function (px) { px = +px; if (!isFinite(px) || px <= 0) return; A.prices.push(px); if (A.prices.length > 400) A.prices.shift(); pricesChanged(); },
    setPrices: function (arr) { A.prices = (arr || []).map(Number).filter(function (x) { return isFinite(x) && x > 0; }).slice(-400); pricesChanged(); },
    clearPrice: function () { A.prices = []; pricesChanged(); },
    pause: function () { A.paused = true; },
    resume: function () { A.paused = false; kick(); },
    show: function (on) { A.on = !!on; d.documentElement.classList.toggle('nqgl-live', A.on && !!S.R && S.q !== 'off'); kick(); },
    get on() { return A.on && !A.paused && S.q !== 'off' && !!S.R; }
  };
  /* ---------- tilt parallax (NQX.gl.tilt): device tilt where allowed, else the pointer; off with reduced motion ----------
     iOS asks permission: call NQX.gl.tilt.enable() from a tap (frame does it on the first tap). Values -1..1 smooth; the world
     camera leans with them and html gets --nqgl-tx / --nqgl-ty for CSS parallax on panels. Event 'nqx-gl-tilt' on change. */
  var TL = { x: 0, y: 0, tx: 0, ty: 0, src: null, b0: null, g0: null, css: [9, 9] };
  function tiltOff() { return TL.disabled || (mqReduce && mqReduce.matches) || S.q === 'off'; }
  function onOrient(e) {
    if (e.beta == null || e.gamma == null || tiltOff()) return;
    if (TL.b0 == null) { TL.b0 = e.beta; TL.g0 = e.gamma; }
    TL.b0 += (e.beta - TL.b0) * 0.004; TL.g0 += (e.gamma - TL.g0) * 0.004;   // slow re-centre: the phone's resting angle is "level"
    TL.tx = Math.max(-1, Math.min(1, (e.gamma - TL.g0) / 22)); TL.ty = Math.max(-1, Math.min(1, (e.beta - TL.b0) / 22));
    TL.src = 'device'; S.inputAt = now(); A.activeUntil = now() + 1500; kick();
  }
  function onPointer(e) {
    if (TL.src === 'device' || tiltOff() || e.pointerType === 'touch') return;
    TL.tx = Math.max(-1, Math.min(1, (e.clientX / Math.max(1, w.innerWidth)) * 2 - 1)); TL.ty = Math.max(-1, Math.min(1, (e.clientY / Math.max(1, w.innerHeight)) * 2 - 1));
    TL.src = TL.src || 'pointer'; A.activeUntil = now() + 1500; kick();
  }
  var DOE = w.DeviceOrientationEvent;
  function frameTilt() { var t = w.NQX && w.NQX.tilt; return t && typeof t.get === 'function' ? t : null; }
  /* frame owns tilt on the deck (NQX.tilt: get() -> {x, y, sy}, on(fn) -> off, CSS --nq-tx/--nq-ty/--nq-sy): x-gl only
     consumes it. Its own pointer / deviceorientation listeners are added only on pages without NQX.tilt (e.g. lab-gl.html). */
  function tiltSource() {
    var ft = frameTilt();
    if (ft) {
      if (!TL.sub) {
        TL.src = 'frame';
        var pull = function (v) { v = v || ft.get() || {}; TL.tx = Math.max(-1, Math.min(1, +v.x || 0)); TL.ty = Math.max(-1, Math.min(1, +v.y || 0)); S.inputAt = now(); A.activeUntil = now() + 1500; kick(); };
        try { TL.sub = typeof ft.on === 'function' ? (ft.on(pull) || true) : true; } catch (e) { TL.sub = true; }
        pull();
      }
      return;
    }
    if (!TL.own) {
      TL.own = true;
      w.addEventListener('pointermove', onPointer, { passive: true });
      if (DOE && typeof DOE.requestPermission !== 'function') w.addEventListener('deviceorientation', onOrient, { passive: true });   // Android: no prompt
    }
  }
  function tiltStep() {
    tiltSource();
    var ft = TL.src === 'frame' ? frameTilt() : null;
    if (ft) { var fv = ft.get() || {}; TL.tx = Math.max(-1, Math.min(1, +fv.x || 0)); TL.ty = Math.max(-1, Math.min(1, +fv.y || 0)); }
    if (tiltOff()) { TL.tx = TL.ty = 0; }
    var ox = TL.x, oy = TL.y;
    var tn = now(), kk = 1 - Math.exp(-Math.min(0.25, (tn - (TL.at || tn)) / 1000) * 5); TL.at = tn;   // time-based easing (slow devices too)
    TL.x += (TL.tx - TL.x) * kk; TL.y += (TL.ty - TL.y) * kk;
    if (Math.abs(TL.tx - TL.x) + Math.abs(TL.ty - TL.y) > 0.01) A.activeUntil = Math.max(A.activeUntil || 0, tn + 100);
    if (Math.abs(TL.x - ox) + Math.abs(TL.y - oy) > 0.0015) {
      A.drawn = false;
      var cx = Math.round(TL.x * 1000) / 1000, cyy = Math.round(TL.y * 1000) / 1000;
      if (TL.src !== 'frame' && (cx !== TL.css[0] || cyy !== TL.css[1])) {   // frame writes --nq-tx/--nq-ty itself; ours only without it
        TL.css = [cx, cyy]; var st2 = d.documentElement.style; st2.setProperty('--nqgl-tx', String(cx)); st2.setProperty('--nqgl-ty', String(cyy));
        fire('nqx-gl-tilt', { x: cx, y: cyy, src: TL.src });
      }
    }
  }
  var tilt = {
    /* call from a user gesture (iOS permission prompt); resolves 'device' | 'pointer' | 'off' */
    enable: function () {
      if (tiltOff()) return Promise.resolve('off');
      var ft = frameTilt(); if (ft) return ft.enable ? Promise.resolve(ft.enable()).then(function () { return 'frame'; }) : Promise.resolve('frame');
      if (DOE && typeof DOE.requestPermission === 'function') {
        return DOE.requestPermission().then(function (r) {
          if (r === 'granted') { w.addEventListener('deviceorientation', onOrient, { passive: true }); return 'device'; }
          return 'pointer';
        }, function () { return 'pointer'; });
      }
      return Promise.resolve(DOE ? 'device' : 'pointer');
    },
    get x() { return TL.x; }, get y() { return TL.y; }, get source() { return TL.src; },
    get enabled() { return !tiltOff(); }, set enabled(on) { TL.disabled = !on; if (!on) { TL.tx = TL.ty = 0; } A.drawn = false; A.activeUntil = now() + 1500; kick(); },   // a user setting / tests
    set: function (x, y) { if (TL.src === 'frame') return; TL.tx = Math.max(-1, Math.min(1, +x || 0)); TL.ty = Math.max(-1, Math.min(1, +y || 0)); TL.src = TL.src || 'api'; S.inputAt = now(); A.activeUntil = now() + 1500; kick(); }   // tests / lanes
  };
  var world = {
    add: addWorld,
    station: function (n, o) { return station(n, o); },
    stations: function (map) { if (map) for (var k in map) if (map.hasOwnProperty(k)) STATIONS[k] = map[k]; return JSON.parse(JSON.stringify(STATIONS)); },
    defaults: function (on) { A.defaults = on !== false; if (A.terrain) A.terrain.visible = A.defaults; A.drawn = false; kick(); },
    fx: function (o) { if (o) for (var k in o) if (A.fxo.hasOwnProperty(k)) A.fxo[k] = +o[k]; A.drawn = false; kick(); return JSON.parse(JSON.stringify(A.fxo)); },
    /* weather from the real VIX band (market): {band: 'calm'|'normal'|'storm', intensity 0..1}; null clears */
    weather: function (o) { A.wx.band = o && o.band || null; A.wx.k = o ? Math.max(0, Math.min(1, +o.intensity || 0)) : 0; A.drawn = false; kick(); },
    /* the session clock 0..1 from the real feed (worlds); null = no session (halt / weekend); undefined = x-gl's own RTH clock */
    clock: function (v) { A.clock = v; A.drawn = false; kick(); },
    /* where the horizon sits on screen now (0 = top, 1 = bottom), for lanes that place things on it */
    horizonY: function () {
      if (!A.wcam || !S.T) return 0.45;
      var p = new S.T.Vector3(A.wcam.position.x, 0, A.wcam.position.z - 120).project(A.wcam);
      return Math.max(0, Math.min(1, 0.5 - p.y / 2));
    },
    /* the built-in ground height at world (x, z) (bilinear), so content can sit on the terrain; 0 outside it */
    height: function (x, z) {
      if (!A.hts) return 0;
      var fx = (x + TER.width / 2) / TER.width * (TER.cols - 1), fz = (z - (TER.z0 - TER.depth / 2)) / TER.depth * (TER.rows - 1);
      if (fx < 0 || fz < 0 || fx > TER.cols - 1 || fz > TER.rows - 1) return 0;
      var x0 = Math.floor(fx), z0 = Math.floor(fz), x1 = Math.min(TER.cols - 1, x0 + 1), z1 = Math.min(TER.rows - 1, z0 + 1), tx = fx - x0, tz = fz - z0, H2 = A.hts, C2 = TER.cols;
      var a = H2[z0 * C2 + x0] + (H2[z0 * C2 + x1] - H2[z0 * C2 + x0]) * tx, b = H2[z1 * C2 + x0] + (H2[z1 * C2 + x1] - H2[z1 * C2 + x0]) * tx;
      return a + (b - a) * tz + (A.terrain ? A.terrain.position.y : 0);
    },
    /* a particle emitter living in the world (money / orders / liquidity flows over the landscape); returns a handle at once,
       the emitter appears when the world is ready: {burst(n, o), set(o), remove()} */
    emitter: function (o) {
      var em = null, q = [], dead = false, opts = o;
      var hw = addWorld(function (c) { em = c.h.emitter(opts); c.scene.add(em); q.splice(0).forEach(function (f) { f(); });
        return { update: function () { if (em.rate > 0) A.activeUntil = Math.max(A.activeUntil || 0, now() + 200); } }; });   // a continuous flow keeps the world awake
      return {
        burst: function (n, ov) { if (dead) return 0; if (em) { var ms = em.burst(n, ov); A.drawn = false; A.activeUntil = Math.max(A.activeUntil || 0, now() + ms); kick(); return ms; } q.push(function () { em.burst(n, ov); }); return 0; },
        set: function (ov) { if (em) em.set(ov); else q.push(function () { em.set(ov); }); A.drawn = false; kick(); },
        remove: function () { dead = true; hw.remove(); }
      };
    },
    /* how much the world dims at a station (0 = full, 0.6 = dark); default 0.4 on every data section, 0 on command / worlds */
    dim: function (map) { if (map) for (var k in map) if (map.hasOwnProperty(k)) A.dims[k] = Math.max(0, Math.min(0.9, +map[k] || 0)); A.drawn = false; kick(); return JSON.parse(JSON.stringify(A.dims)); },
    get current() { return A.station; },
    get ready() { return A.ready; }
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
        fragmentShader: 'uniform vec3 uC; uniform float uR; uniform float uO; varying vec2 vUv; void main(){ if (vUv.x > uR) discard; float e = 1.0 - abs(vUv.y * 2.0 - 1.0); float a = pow(e, 1.6) + smoothstep(0.55, 1.0, e) * 0.8; float tip = smoothstep(uR, uR - 0.02, vUv.x) * 0.25 + 0.75; gl_FragColor = vec4(uC * (0.9 + e * 0.5) * tip, min(1.0, a * 1.25) * uO); }',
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
    /* ---------- v7 material library ---------- */
    var NOISE = [
      'float h3(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }',
      'float n3(vec3 x){ vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);',
      '  return mix(mix(mix(h3(i), h3(i + vec3(1.0, 0.0, 0.0)), f.x), mix(h3(i + vec3(0.0, 1.0, 0.0)), h3(i + vec3(0.00, 0.60, 1.00)), f.x), f.y),',
      '             mix(mix(h3(i + vec3(0.0, 0.0, 1.0)), h3(i + vec3(1.0, 0.0, 1.0)), f.x), mix(h3(i + vec3(0.0, 1.0, 1.0)), h3(i + vec3(1.0, 1.0, 1.0)), f.x), f.y), f.z); }',
      'float fbm3(vec3 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * n3(p); p *= 2.03; a *= 0.5; } return s; }'
    ].join('\n');
    var VN = 'varying vec3 vN; varying vec3 vV; varying vec3 vP; varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vP = position; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vec4 mv = viewMatrix * w; vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }';
    function clock(m) { return function () { m.uniforms.uTime.value = now() / 1000; }; }
    function tween(obj, key, ms) {   // smooth uniform changes: obj.uniforms[key] eases to its .target over ms
      var u = obj.uniforms[key];
      return function () { if (u.target == null) return; var v = u.value, t = u.target; if (v.isColor) v.lerp(t, 0.08); else u.value = v + (t - v) * 0.08; };
    }

    /* plasma: the reactor-core surface. plasma({color, color2, turbulence 0..1, speed, pulse 0..1}); m.set({...}) eases there */
    function plasma(o) {
      o = o || {};
      var m = new T.ShaderMaterial({
        uniforms: { uTime: { value: 0 }, uC1: { value: col(o.color || 'mint') }, uC2: { value: col(o.color2 || 'violetDeep') },
          uTurb: { value: o.turbulence == null ? 0.35 : o.turbulence }, uSpeed: { value: o.speed || 0.35 }, uPulse: { value: o.pulse || 0 } },
        vertexShader: VN,
        fragmentShader: ['uniform float uTime; uniform vec3 uC1; uniform vec3 uC2; uniform float uTurb; uniform float uSpeed; uniform float uPulse;',
          'varying vec3 vN; varying vec3 vV; varying vec3 vP;', NOISE,
          'void main(){',
          '  vec3 p = normalize(vP) * 1.8; float t = uTime * uSpeed;',
          '  float warp = fbm3(p * 2.2 - vec3(0.0, t * 0.8, t * 0.3));',
          '  float n = fbm3(p * 1.5 + vec3(t * 0.4, t, 0.0) + warp * (0.6 + uTurb * 2.4));',
          '  float veins = pow(1.0 - abs(n * 2.0 - 1.0), 7.0 - uTurb * 3.0);',
          '  float fr = pow(1.0 - max(dot(normalize(vN), normalize(vV)), 0.0), 2.2);',
          '  vec3 c = mix(uC2 * 0.35, uC1 * 0.85, smoothstep(0.35, 0.95, n)) * (0.2 + 0.55 * n);',
          '  c += mix(uC1, vec3(1.0), 0.12) * veins * (0.45 + 0.5 * uTurb) + uC1 * fr * 0.7;',
          '  c *= 1.0 + uPulse * 0.55 * (0.5 + 0.5 * sin(uTime * 5.5));',
          '  gl_FragColor = vec4(c, 1.0);',
          '}'].join('\n')
      });
      m.set = function (s) {
        if (s.color) m.uniforms.uC1.target = col(s.color);
        if (s.color2) m.uniforms.uC2.target = col(s.color2);
        if (s.turbulence != null) m.uniforms.uTurb.target = +s.turbulence;
        if (s.pulse != null) m.uniforms.uPulse.target = +s.pulse;
        if (s.speed != null) m.uniforms.uSpeed.target = +s.speed;
      };
      m.__tick = [clock(m), tween(m, 'uC1'), tween(m, 'uC2'), tween(m, 'uTurb'), tween(m, 'uPulse'), tween(m, 'uSpeed')];
      return m;
    }
    function ticking(mesh, m) { var f = m.__tick; mesh.onBeforeRender = function () { for (var i = 0; i < f.length; i++) f[i](); }; return mesh; }
    /* a ready reactor core: plasmaCore({radius, color, color2, turbulence, pulse}) -> Group (.set() as plasma, .material) */
    function plasmaCore(o) {
      o = o || {};
      var r = o.radius || 1, g = new T.Group(), m = plasma(o);
      var core = ticking(new T.Mesh(new T.IcosahedronGeometry(r, 5), m), m);
      var halo = new T.Mesh(new T.IcosahedronGeometry(r * 1.18, 3), glowMat(o.color || 'mint', { power: 3.2, intensity: 1.1, opacity: 0.35 }));
      var light = glowSprite(o.color || 'mint', r * 4.2); light.material.opacity = 0.35; light.renderOrder = -1;
      g.add(light, core, halo);
      g.material = m;
      g.set = function (s) { m.set(s); if (s.color) { halo.material.setColor(s.color); light.material.color = col(s.color); } };
      return g;
    }
    /* holo glass: holo({color, opacity, lines}) fresnel rim + iridescence + moving scan lines, additive */
    function holo(o) {
      o = o || {};
      var m = new T.ShaderMaterial({
        uniforms: { uTime: { value: 0 }, uC: { value: col(o.color || 'violet') }, uO: { value: o.opacity == null ? 1 : o.opacity }, uL: { value: o.lines || 18 } },
        vertexShader: VN,
        fragmentShader: ['uniform float uTime; uniform vec3 uC; uniform float uO; uniform float uL; varying vec3 vN; varying vec3 vV; varying vec3 vW;',
          'void main(){',
          '  float fr = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.0);',
          '  float scan = smoothstep(0.42, 0.5, fract(vW.y * uL - uTime * 0.6)) * 0.35 + smoothstep(0.97, 1.0, fract(vW.y * 0.35 - uTime * 0.25)) * 0.9;',
          '  vec3 iri = mix(uC, mix(vec3(0.47, 0.86, 0.54), vec3(0.29, 0.69, 0.95), fr), fr * 0.45);',
          '  gl_FragColor = vec4(iri * (0.22 + fr * 1.3 + scan * 0.35), (0.16 + fr * 0.7 + scan * 0.2) * uO);',
          '}'].join('\n'),
        transparent: true, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide
      });
      m.__tick = [clock(m)];
      return m;
    }
    function holoMesh(geo, o) { var m = holo(o); return ticking(new T.Mesh(geo, m), m); }
    /* fiber-optic cable with light pulses: f = fiber([[x,y,z],..], {radius, color, pulseColor, speed}); f.setPulses([0..1 offsets, <= 8]) */
    function fiber(points, o) {
      o = o || {};
      var P = points.map(function (p) { return p.isVector3 ? p : new T.Vector3(p[0], p[1], p[2] || 0); });
      var curve = new T.CatmullRomCurve3(P), geo = new T.TubeGeometry(curve, Math.max(24, P.length * 12), o.radius || 0.035, 6, false);
      var arr = [0, 0, 0, 0, 0, 0, 0, 0];
      var m = new T.ShaderMaterial({
        uniforms: { uTime: { value: 0 }, uC: { value: col(o.color || 'violetMid') }, uPC: { value: col(o.pulseColor || 'gold') }, uSp: { value: o.speed == null ? 0.25 : o.speed },
          uP: { value: arr }, uN: { value: 0 }, uLen: { value: curve.getLength() }, uTr: { value: o.trail == null ? 0.12 : o.trail }, uHd: { value: o.head || 0.3 } },
        vertexShader: VN,
        fragmentShader: ['uniform float uTime; uniform vec3 uC; uniform vec3 uPC; uniform float uSp; uniform float uP[8]; uniform float uN; uniform float uLen; uniform float uTr; uniform float uHd;',
          'varying vec2 vUv; varying vec3 vN; varying vec3 vV;',
          'void main(){',
          '  float fr = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 1.5);',
          '  vec3 c = uC * (0.16 + 0.42 * fr); float g = 0.0;',
          '  for (int i = 0; i < 8; i++) { if (float(i) >= uN) break; float p = fract(uP[i] + uTime * uSp); float dd = (vUv.x - p) * uLen; g += exp(-dd * dd * 1.8 / (uHd * uHd)) + exp(-max(-dd, 0.0) * 3.0) * step(dd, 0.0) * uTr; }',
          '  c += uPC * g * 1.3;',
          '  gl_FragColor = vec4(c, 1.0);',
          '}'].join('\n')
      });
      m.__tick = [clock(m)];
      var mesh = ticking(new T.Mesh(geo, m), m);
      mesh.setPulses = function (offs) { offs = (offs || []).slice(0, 8); for (var i = 0; i < 8; i++) arr[i] = +offs[i] || 0; m.uniforms.uN.value = offs.length; };
      mesh.setSpeed = function (s) { m.uniforms.uSp.value = +s || 0; };
      mesh.setTrail = function (t) { m.uniforms.uTr.value = Math.max(0, +t || 0); };
      mesh.setHead = function (wd) { m.uniforms.uHd.value = Math.max(0.01, +wd || 0.3); };   // bead width in world units
      mesh.setColor = function (c, pc) { if (c) m.uniforms.uC.value = col(c); if (pc) m.uniforms.uPC.value = col(pc); };
      mesh.curve = curve;
      mesh.setPulses(o.pulses || []);
      return mesh;
    }
    /* energy ring: energyRing({radius, tube, color, value 0..1, dashes, speed}) flowing light dashes on the filled part; .set(v) */
    function energyRing(o) {
      o = o || {};
      var m = new T.ShaderMaterial({
        uniforms: { uTime: { value: 0 }, uC: { value: col(o.color || 'gold') }, uV: { value: o.value == null ? 1 : o.value }, uD: { value: o.dashes || 36 }, uSp: { value: o.speed == null ? 0.6 : o.speed } },
        vertexShader: VN,
        fragmentShader: ['uniform float uTime; uniform vec3 uC; uniform float uV; uniform float uD; uniform float uSp; varying vec2 vUv;',
          'void main(){',
          '  float on = step(vUv.x, uV);',
          '  float dash = smoothstep(0.35, 0.5, fract(vUv.x * uD - uTime * uSp)) * smoothstep(0.95, 0.8, fract(vUv.x * uD - uTime * uSp));',
          '  float core = 1.0 - abs(vUv.y - 0.5) * 2.0;',
          '  vec3 c = uC * on * (0.75 + dash * 0.6) * (0.65 + core * 0.45) + uC * (1.0 - on) * 0.07;',
          '  gl_FragColor = vec4(c, on * 0.95 + 0.15);',
          '}'].join('\n'),
        transparent: true, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide
      });
      m.__tick = [clock(m), tween(m, 'uV')];
      var mesh = ticking(new T.Mesh(new T.TorusGeometry(o.radius || 1, o.tube || 0.045, 10, 200), m), m);
      mesh.rotation.z = Math.PI / 2; mesh.scale.x = -1;   // starts at 12 o'clock, runs clockwise
      mesh.set = function (v) { m.uniforms.uV.target = Math.max(0, Math.min(1, +v || 0)); return 900; };
      mesh.setColor = function (c) { m.uniforms.uC.value = col(c); };
      return mesh;
    }
    /* terrain: terrain(heights Float32Array rows*cols (row 0 = back), {cols, rows, width, depth, height, glow (per-vertex 0..1),
       color, lineColor, glowColor, fogColor, fogDensity}); t.setHeights(heights, glow). Glowing contour lines, a gold glow where
       glow = 1 (e.g. the real price ridge), slope shading, exp fog. No grid. */
    function terrain(hts, o) {
      o = o || {};
      var cols = o.cols, rows = o.rows, geo = new T.PlaneGeometry(o.width || 100, o.depth || 50, cols - 1, rows - 1);
      geo.rotateX(-Math.PI / 2);
      var gl = new Float32Array(cols * rows); geo.setAttribute('glow', new T.BufferAttribute(gl, 1));
      var m = new T.ShaderMaterial({
        extensions: { derivatives: true },
        uniforms: { uTime: { value: 0 }, uC: { value: col(o.color || '#0b0614') }, uL: { value: col(o.lineColor || 'violet') }, uG: { value: col(o.glowColor || 'gold') },
          uFog: { value: o.fogColor ? o.fogColor : col('#06030c') }, uFD: { value: o.fogDensity == null ? 0.022 : o.fogDensity }, uLines: { value: o.lines || 1.6 } },
        vertexShader: 'attribute float glow; varying float vG; varying vec3 vW; varying float vH; varying float vDist; void main(){ vG = glow; vH = position.y; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vec4 mv = viewMatrix * w; vDist = length(mv.xyz); gl_Position = projectionMatrix * mv; }',
        fragmentShader: ['uniform float uTime; uniform vec3 uC; uniform vec3 uL; uniform vec3 uG; uniform vec3 uFog; uniform float uFD; uniform float uLines;',
          'varying float vG; varying vec3 vW; varying float vH; varying float vDist;',
          'void main(){',
          '  vec3 n = normalize(cross(dFdx(vW), dFdy(vW)));',
          '  float lit = 0.35 + 0.65 * max(dot(n, normalize(vec3(0.15, 0.5, -1.0))), 0.0);',
          '  float k = vH * uLines; float w = fwidth(k); float line = 1.0 - min(abs(fract(k) - 0.5) / max(w, 1e-4) * 0.9, 1.0);',
          '  float rim = smoothstep(0.55, 0.95, 1.0 - abs(n.y));',
          '  line *= smoothstep(0.985, 0.9, abs(n.y));',   // contours only on slopes: flat ground never shows stripes
          '  vec3 c = uC * lit + uL * line * 0.14 * smoothstep(2.5, 5.5, vH) + uL * rim * 0.08;',   // contours on the mountains only
          '  float sweep = exp(-abs(fract(vW.x * 0.01 - uTime * 0.03) - 0.5) * 60.0);',
          '  vec3 rg = mix(uL, uG, smoothstep(0.55, 0.95, vG));',   // dim gold reads brown/olive: below its core the ridge light is violet
          '  c += rg * vG * (0.32 + 0.25 * sweep) + rg * vG * line * 0.25;',
          '  float cr = smoothstep(6.0, 9.5, vH) * lit; c += mix(uL * 0.5, uG, smoothstep(0.5, 0.9, cr)) * cr * 0.22 + uL * smoothstep(2.0, 0.0, vH) * 0.04;',   // crests: gold only where bright
          '  float f = 1.0 - exp(-pow(vDist * uFD, 1.6));',
          '  gl_FragColor = vec4(mix(c, uFog, clamp(f, 0.0, 1.0)), 1.0);',
          '}'].join('\n')
      });
      m.__tick = [clock(m)];
      var mesh = ticking(new T.Mesh(geo, m), m);
      mesh.setHeights = function (h, g) {
        var pa = geo.attributes.position, sc = o.height || 1;
        for (var i = 0; i < pa.count; i++) pa.setY(i, (h[i] || 0) * sc);
        pa.needsUpdate = true;
        if (g) { for (var j = 0; j < gl.length; j++) gl[j] = g[j] || 0; geo.attributes.glow.needsUpdate = true; }
        geo.computeBoundingSphere();
      };
      if (hts) mesh.setHeights(hts, o.glow);
      return mesh;
    }
    /* ---------- v8: GPU particles ----------
       em = h.emitter({max, preset: 'money'|'orders'|'liquidity', color, color2, size, life, speed, spread, dir, gravity, drag,
         shape: 'point'|'sphere'|'ring'|'line'|'box', at, radius, from, to, box, rate});
       em.burst(n, overrides) -> ms until the last one fades (c.invalidate(ms) in still views); em.rate = per second (continuous).
       Motion lives in the vertex shader (start pos + velocity + gravity, by age): the CPU writes only the newly emitted slots. */
    var PRESETS = {
      money: { color: 'gold', color2: '#c4e7ff', size: 0.13, life: 1.8, speed: 1.4, spread: 0.35, dir: [0, 1, 0], gravity: [0, -0.9, 0], drag: 0.4 },
      orders: { color: 'mint', color2: 'violet', size: 0.09, life: 1.1, speed: 3.2, spread: 0.08, dir: [1, 0, 0], gravity: [0, 0, 0], drag: 0.1 },
      liquidity: { color: 'violet', color2: 'mint', size: 0.18, life: 4.5, speed: 0.25, spread: 1, dir: [0, 1, 0], gravity: [0, 0.05, 0], drag: 0.6 }
    };
    function emitter(o) {
      o = o || {};
      var base = PRESETS[o.preset] || {}, cfg = {}, k;
      for (k in base) cfg[k] = base[k];
      for (k in o) cfg[k] = o[k];
      var N = Math.max(16, Math.min(20000, cfg.max || 1500));
      var P0 = new Float32Array(N * 3), V = new Float32Array(N * 3), TT = new Float32Array(N * 2), CC = new Float32Array(N * 3), SS = new Float32Array(N);
      for (var i = 0; i < N; i++) TT[i * 2] = -1e6;   // all dead
      var geo = new T.BufferGeometry();
      geo.setAttribute('position', new T.BufferAttribute(P0, 3));
      geo.setAttribute('aV', new T.BufferAttribute(V, 3));
      geo.setAttribute('aT', new T.BufferAttribute(TT, 2));
      geo.setAttribute('aC', new T.BufferAttribute(CC, 3));
      geo.setAttribute('aS', new T.BufferAttribute(SS, 1));
      ['position', 'aV', 'aT', 'aC', 'aS'].forEach(function (n) { geo.attributes[n].setUsage(T.DynamicDrawUsage); });
      var t0 = now() / 1000;
      var m = new T.ShaderMaterial({
        uniforms: { uTime: { value: 0 }, uG: { value: new T.Vector3().fromArray(cfg.gravity || [0, 0, 0]) }, uDrag: { value: cfg.drag || 0 },
          uSize: { value: cfg.size || 0.12 }, uScale: { value: 300 }, uMap: { value: glowTex() } },
        vertexShader: ['uniform float uTime; uniform vec3 uG; uniform float uDrag; uniform float uSize; uniform float uScale;',
          'attribute vec3 aV; attribute vec2 aT; attribute vec3 aC; attribute float aS; varying vec3 vC; varying float vA;',
          'void main(){',
          '  float age = uTime - aT.x; float k = age / aT.y;',
          '  if (age < 0.0 || k > 1.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; vA = 0.0; return; }',
          '  float s = uDrag > 0.0 ? (1.0 - exp(-uDrag * age)) / uDrag : age;',
          '  vec3 p = position + aV * s + 0.5 * uG * age * age;',
          '  vec4 mv = modelViewMatrix * vec4(p, 1.0);',
          '  vC = aC; vA = smoothstep(0.0, 0.08, k) * (1.0 - k);',
          '  gl_PointSize = uSize * aS * uScale / max(0.1, -mv.z);',
          '  gl_Position = projectionMatrix * mv;',
          '}'].join('\n'),
        fragmentShader: 'uniform sampler2D uMap; varying vec3 vC; varying float vA; void main(){ vec4 t = texture2D(uMap, gl_PointCoord); gl_FragColor = vec4(vC * t.rgb * vA * 1.4, t.a * vA); }',
        transparent: true, blending: T.AdditiveBlending, depthWrite: false
      });
      var pts = new T.Points(geo, m); pts.frustumCulled = false;
      var head = 0, lo = N, hi = -1, acc = 0, last = now(), c1 = col(cfg.color || 'gold'), c2 = col(cfg.color2 || cfg.color || 'gold');
      var dir = new T.Vector3(), tmp = new T.Vector3();
      function rnd() { return Math.random() * 2 - 1; }
      function place(out, c) {
        var sh = c.shape || 'point', at = c.at || [0, 0, 0], r = c.radius == null ? 0.5 : c.radius;
        if (sh === 'sphere') { do { out.set(rnd(), rnd(), rnd()); } while (out.lengthSq() > 1); out.multiplyScalar(r); }
        else if (sh === 'ring') { var a = Math.random() * Math.PI * 2; out.set(Math.cos(a) * r, Math.sin(a) * r, 0); }
        else if (sh === 'line') { var f = c.from || [-1, 0, 0], g = c.to || [1, 0, 0], q = Math.random(); out.set(f[0] + (g[0] - f[0]) * q, f[1] + (g[1] - f[1]) * q, (f[2] || 0) + ((g[2] || 0) - (f[2] || 0)) * q); return out; }
        else if (sh === 'box') { var bx = c.box || [1, 1, 1]; out.set(rnd() * bx[0] / 2, rnd() * bx[1] / 2, rnd() * bx[2] / 2); }
        else out.set(0, 0, 0);
        return out.set(out.x + at[0], out.y + at[1], out.z + (at[2] || 0));
      }
      function emitOne(c, tNow) {
        var i = head; head = (head + 1) % N; if (i < lo) lo = i; if (i > hi) hi = i;
        place(tmp, c); P0[i * 3] = tmp.x; P0[i * 3 + 1] = tmp.y; P0[i * 3 + 2] = tmp.z;
        var dd = c.dir || [0, 1, 0], spr = c.spread == null ? 0.3 : c.spread, sp = (c.speed == null ? 1 : c.speed) * (0.6 + Math.random() * 0.8);
        dir.set(dd[0] + rnd() * spr, dd[1] + rnd() * spr, (dd[2] || 0) + rnd() * spr).normalize().multiplyScalar(sp);
        V[i * 3] = dir.x; V[i * 3 + 1] = dir.y; V[i * 3 + 2] = dir.z;
        TT[i * 2] = tNow; TT[i * 2 + 1] = (c.life || 1.5) * (0.7 + Math.random() * 0.6);
        var mixk = Math.random() * Math.random(), cc = c.colorObj || c1;
        CC[i * 3] = cc.r + (c2.r - cc.r) * mixk; CC[i * 3 + 1] = cc.g + (c2.g - cc.g) * mixk; CC[i * 3 + 2] = cc.b + (c2.b - cc.b) * mixk;
        SS[i] = 0.6 + Math.random() * 0.8;
      }
      function flush() {
        if (hi < lo) return;
        ['position', 'aV', 'aT', 'aC', 'aS'].forEach(function (n) {
          var at2 = geo.attributes[n], sz = at2.itemSize;
          if (at2.addUpdateRange) { at2.clearUpdateRanges && at2.clearUpdateRanges(); at2.addUpdateRange(lo * sz, (hi - lo + 1) * sz); }
          at2.needsUpdate = true;
        });
        lo = N; hi = -1;
      }
      pts.burst = function (n, ov) {
        var c = cfg; if (ov) { c = {}; for (var a in cfg) c[a] = cfg[a]; for (var b in ov) c[b] = ov[b]; if (ov.color) c.colorObj = col(ov.color); }
        var tn = now() / 1000 - t0; n = Math.max(0, Math.min(N, n | 0));
        for (var j = 0; j < n; j++) emitOne(c, tn);
        flush(); return Math.round((c.life || 1.5) * 1300);
      };
      pts.rate = cfg.rate || 0;
      pts.set = function (ov) { for (var a in ov) cfg[a] = ov[a]; if (ov.color) c1 = col(ov.color); if (ov.color2) c2 = col(ov.color2); if (ov.gravity) m.uniforms.uG.value.fromArray(ov.gravity); if (ov.drag != null) m.uniforms.uDrag.value = ov.drag; if (ov.size != null) m.uniforms.uSize.value = ov.size; if (ov.rate != null) pts.rate = ov.rate; };
      pts.onBeforeRender = function (r2) {
        var tn = now(); m.uniforms.uTime.value = tn / 1000 - t0;
        var px = r2.getPixelRatio ? r2.getPixelRatio() : 1; m.uniforms.uScale.value = 560 * px;
        if (pts.rate > 0) {
          acc += Math.min(0.1, (tn - last) / 1000) * pts.rate;
          var n2 = Math.floor(acc); if (n2 > 0) { acc -= n2; var tt = tn / 1000 - t0; for (var j = 0; j < n2; j++) emitOne(cfg, tt); flush(); }
        }
        last = tn;
      };
      return pts;
    }
    return { glowMat: glowMat, glowSprite: glowSprite, textSprite: textSprite, ringGauge: ringGauge, burst: burst, ribbon: ribbon, color: col,
      emitter: emitter, presets: PRESETS,
      plasma: plasma, plasmaCore: plasmaCore, holo: holo, holoMesh: holoMesh, fiber: fiber, energyRing: energyRing, terrain: terrain, tick: ticking };
  }

  function warn(m, e) { if (w.console && console.warn) console.warn('nqgl: ' + m, e || ''); }

  var api = {
    ready: ready,
    view: view,
    ambient: ambient,
    world: world,
    tilt: tilt,
    get tier() { return TIER.name; },
    station: function (n, o) { return station(n, o); },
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
        rendering: S.rendered.map(function (h) { return h.el.id || h.el.className; }), dpr: S.dpr, ambient: ambient.on, tier: TIER.name, tilt: [Math.round(TL.x * 100) / 100, Math.round(TL.y * 100) / 100, TL.src], station: A.station, flying: !!A.fly, world: A.contents.length,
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
