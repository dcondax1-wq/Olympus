/* OlyPerf: the one performance governor of the Olympus phone site (day-olyperf 2026-12-07). Load EARLY in <head>, before any effect:
 *   <script src="../olympus/perf.js?v=p3"></script>      classic, no deps, safe to load twice; never throws; pages work without it.
 * tier 'full'|'lite'|'off' (html + body class oly-full/oly-lite/oly-off, html[data-oly-tier]); why = the reason.
 *   off: prefers-reduced-motion, localStorage jfx=off or oly.fx=off, html[data-oly-fx-ui=off]. jfx=ultra: always full.
 *   lite: jfx=low; deviceMemory <= 4; cores <= 4 (not on Apple: iOS caps the count, an iPhone is judged by frames); the shared loop
 *         under 45 fps over 3 s of animation (frames up to 1 s apart count: a 3 fps page is slow, not paused; back to full after
 *         10 s at >= 57 fps; after 2 drops it stays lite). ?oly-tier=x forces.
 * on(fn, now) -> unsub      fn(tier, why) on a change (now: once at once too)
 * raf(fn, {el, fps, always}) -> stop   ONE shared rAF loop: fn(t, dt); return false to stop; el = skip while off screen; fps = cap;
 *                           sleeps while the tab is hidden and on 'off' unless always; a throwing fn is dropped (OLYMPUS.covered: check it in fn)
 * frame(fn, el) -> cancel   drop-in for requestAnimationFrame(fn) (one call; re-arm it) on the shared loop: waits while hidden / el off screen
 * visible(el, cb, margin) -> stop      cb(isVisible, entry), shared IntersectionObserver; isVisible(el)
 * dpr()  devicePixelRatio capped 2 full / 1.25 lite / 1 off      fps()  measured fps      stats()  for tests / the sweep
 * gl(canvas, attrs, kind)  getContext webgl2|webgl, or NULL when 2 WebGL contexts already live on the page (or jfx=off): fall back
 *                          to 2D / CSS. glCount() = live contexts (every getContext on the page is counted).
 * A 3.2 s frame probe runs 5 s after load (CSS-only lag counts too); while lite by frames it re-probes every 20 s.
 * lite / off: every backdrop-filter rule of the page's stylesheets gets an html.oly-<tier> twin set to none (the classic iPhone lag;
 *              scanned at the tier change, load, +3 s, +10 s); pages add .oly-lite rules for big filter blurs.
 *              p3: btn3d's idle coin spin (.b3d-spin, an SVG turned on Y: repainted every frame, ~300 ms/s of GPU on nq/live) rests. */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.OlyPerf) return;
  var root = d.documentElement;
  var MAX_GL = 2, LOW_FPS = 45, OK_FPS = 57, WIN = 3000, UP_WIN = 10000;
  function ls(k) { try { return w.localStorage.getItem(k); } catch (e) { return null; } }
  function mq(q) { try { return !!(w.matchMedia && w.matchMedia(q).matches); } catch (e) { return false; } }
  function now() { return (w.performance && performance.now) ? performance.now() : Date.now(); }
  var forced = (function () { try { var m = /[?&]oly-tier=(full|lite|off)\b/.exec(w.location.search || ''); return m ? m[1] : ''; } catch (e) { return ''; } })();
  var apple = (function () { var ua = (w.navigator && navigator.userAgent) || ''; return /iP(hone|ad|od)|Macintosh/.test(ua) && !/Chrome|CriOS|Android/.test(ua); })();
  function hw() {
    try {
      var n = w.navigator || {}, dm = +n.deviceMemory || 0, hc = +n.hardwareConcurrency || 0;
      if (dm && dm <= 4) return 'memory';
      if (!apple && hc && hc <= 4) return 'cores';
    } catch (e) {  }
    return '';
  }
  var hwWhy = hw(), fpsLow = false, drops = 0, lockedLite = false;
  function decide() {
    if (forced) return [forced, 'forced'];
    if (mq('(prefers-reduced-motion: reduce)')) return ['off', 'reduced-motion'];
    var j = ls('jfx');
    if (j === 'off') return ['off', 'jfx-off'];
    if (ls('oly.fx') === 'off') return ['off', 'fx-off'];
    if (root.getAttribute('data-oly-fx-ui') === 'off') return ['off', 'fx-ui-off'];
    if (j === 'ultra') return ['full', ''];
    if (j === 'low') return ['lite', 'jfx-low'];
    if (hwWhy) return ['lite', hwWhy];
    if (fpsLow || lockedLite) return ['lite', 'fps'];
    return ['full', ''];
  }
  var tier = 'full', why = '', subs = [];
  function paint() {
    var on = function (el) {
      if (!el || !el.classList) return;
      el.classList.toggle('oly-full', tier === 'full'); el.classList.toggle('oly-lite', tier === 'lite'); el.classList.toggle('oly-off', tier === 'off');
    };
    on(root); on(d.body);
    root.setAttribute('data-oly-tier', tier);
  }
  function update() {
    var r = decide();
    if (r[0] === tier && r[1] === why) return;
    var changed = r[0] !== tier;
    tier = r[0]; why = r[1];
    paint(); leanCss();
    if (changed) {
      for (var i = 0; i < subs.length; i++) { try { subs[i](tier, why); } catch (e) {  } }
      wake();
    }
  }
  // lite / off: the page's own backdrop-filter rules, found once in its stylesheets, each get an html.oly-<tier> twin that sets none
  // (a universal *, *::before rule would make every element compute pseudo styles on every recalc, even on full: no universal rule)
  var lean = null, leanKey = '';
  // idle decor that repaints every frame (not compositor-only) and holds still on lite / off: btn3d's coin (gate-nav icons, 8 s loop)
  var REST = ['.b3d-spin'];
  function split(sel) {
    var out = [], dep = 0, cur = '';
    for (var i = 0; i < sel.length; i++) {
      var c = sel.charAt(i);
      if (c === '(' || c === '[') dep++; else if (c === ')' || c === ']') dep--;
      if (c === ',' && !dep) { out.push(cur); cur = ''; } else cur += c;
    }
    out.push(cur); return out;
  }
  function twin(sel) {
    var pre = 'html.oly-' + tier;
    return split(sel).map(function (x) {
      x = x.trim();
      if (/^html(?![\w-])/i.test(x)) return pre + x.slice(4);
      if (/^:root(?![\w-])/.test(x)) return pre + x.slice(5);
      return pre + ' ' + x;
    }).join(',');
  }
  function blurRules() {
    var out = [], ss = d.styleSheets;
    function walk(rs) {
      for (var i = 0; i < rs.length; i++) {
        var r = rs[i], st = r.style;
        if (!r.selectorText && r.cssRules) { try { walk(r.cssRules); } catch (e) {  } continue; }
        if (!st || !r.selectorText) continue;
        var v = st.getPropertyValue('backdrop-filter') || st.getPropertyValue('-webkit-backdrop-filter');
        if (v && v !== 'none') out.push(r.selectorText);
      }
    }
    for (var i = 0; i < ss.length; i++) { if (ss[i].ownerNode === lean) continue; try { walk(ss[i].cssRules || []); } catch (e) {  } }
    return out;
  }
  function leanCss() {
    try {
      if (tier === 'full') { if (lean && lean.textContent) { lean.textContent = ''; leanKey = ''; } return; }
      var sels = blurRules(), key = tier + '|' + sels.join('|');
      if (key === leanKey) return; leanKey = key;
      if (!lean) { lean = d.createElement('style'); lean.id = 'olyPerfCss'; (d.head || root).appendChild(lean); }
      lean.textContent = sels.map(function (x) { return twin(x) + '{-webkit-backdrop-filter:none!important;backdrop-filter:none!important}'; })
        .concat(REST.map(function (x) { return twin(x) + '{animation:none!important}'; })).join('\n');
    } catch (e) {  }
  }
  var r0 = decide(); tier = r0[0]; why = r0[1]; paint(); leanCss();
  if (!d.body) d.addEventListener('DOMContentLoaded', function () { paint(); leanCss(); });
  w.addEventListener('load', function () { leanCss(); setTimeout(leanCss, 3000); setTimeout(leanCss, 10000); });
  try { w.addEventListener('storage', function (e) { if (!e || e.key === 'jfx' || e.key === 'oly.fx' || e.key === null) update(); }); } catch (e) {  }
  try { var m = w.matchMedia('(prefers-reduced-motion: reduce)'); if (m.addEventListener) m.addEventListener('change', update); else if (m.addListener) m.addListener(update); } catch (e) {  }
  try { new MutationObserver(update).observe(root, { attributes: true, attributeFilter: ['data-fx', 'data-oly-fx-ui'] }); } catch (e) {  }
  var ios = {}, seen = (typeof WeakMap === 'function') ? new WeakMap() : null;
  function isVisible(el) { if (!el || !seen) return true; var v = seen.get(el); return v === undefined ? true : v; }
  function visible(el, cb, margin) {
    if (!el) return function () {};
    margin = margin || '120px';
    if (typeof w.IntersectionObserver !== 'function') { try { cb(true, null); } catch (e) {  } return function () {}; }
    var o = ios[margin];
    if (!o) {
      o = ios[margin] = { cbs: [], io: new w.IntersectionObserver(function (es) {
        for (var i = 0; i < es.length; i++) {
          var e = es[i], v = e.isIntersecting || e.intersectionRatio > 0;
          if (seen) seen.set(e.target, v);
          for (var j = 0; j < o.cbs.length; j++) if (o.cbs[j][0] === e.target) { try { o.cbs[j][1](v, e); } catch (x) {  } }
        }
        wake();
      }, { rootMargin: margin }) };
    }
    var rec = [el, cb];
    o.cbs.push(rec); o.io.observe(el);
    return function () {
      var i = o.cbs.indexOf(rec); if (i >= 0) o.cbs.splice(i, 1);
      for (var k = 0; k < o.cbs.length; k++) if (o.cbs[k][0] === el) return;
      try { o.io.unobserve(el); } catch (e) {  }
    };
  }
  var watched = (typeof WeakSet === 'function') ? new WeakSet() : null;
  function watch(el) {
    if (!watched || watched.has(el) || typeof w.IntersectionObserver !== 'function') return;
    watched.add(el);
    var off = visible(el, function (v, e) { if (e && !el.isConnected) { off(); watched.delete(el); if (seen) seen.delete(el); } });
  }
  var raf0 = (w.requestAnimationFrame || function (f) { return setTimeout(function () { f(now()); }, 16); }).bind(w);
  var loop = [], running = false, inTick = false, again = false, frames = 0, last = 0, gaps = [], gapSum = 0, upSince = 0;
  function hidden() { return d.hidden === true || d.visibilityState === 'hidden'; }
  function measure(t) {
    var dt = last ? t - last : 0; last = t;
    if (!dt || dt > 1000) { gaps = []; gapSum = 0; return; }
    gaps.push(dt); gapSum += dt;
    while (gaps.length > 1 && gapSum - gaps[0] >= WIN) gapSum -= gaps.shift();     // keep >= 3 s in the window (slow frames too)
    if (gapSum < WIN * 0.95 || forced) return;
    var f = 1000 * gaps.length / gapSum;
    if (!fpsLow && !lockedLite && f < LOW_FPS) {
      fpsLow = true; drops++; if (drops >= 2) lockedLite = true; upSince = 0; gaps = []; gapSum = 0; update();
    } else if (fpsLow && !lockedLite) {
      if (f >= OK_FPS) { if (!upSince) upSince = t; else if (t - upSince >= UP_WIN) { fpsLow = false; upSince = 0; update(); } } else upSince = 0;
    }
  }
  function tick(t) {
    running = false;
    if (hidden()) { last = 0; return; }
    inTick = true; again = false;
    try { measure(t); } catch (e) {  }
    frames++;
    var list = loop.slice(), any = false;
    for (var i = 0; i < list.length; i++) {
      var s = list[i];
      if (s.dead) continue;
      if (tier === 'off' && !s.always) continue;
      if (s.el && !isVisible(s.el)) { s.last = 0; continue; }
      if (s.gap && s.last && t - s.last < s.gap - 2) { any = true; continue; }
      any = true;
      var dt = s.last ? t - s.last : 16.7; s.last = t;
      try { if (s.fn(t, dt) === false) s.stop(); } catch (e) {
        s.stop(); try { console.warn('OlyPerf.raf: a frame fn threw and was stopped', e); } catch (x) {  }
      }
    }
    inTick = false;
    if (any || again) { running = true; raf0(tick); } else { last = 0; }
  }
  function wake() {
    if (inTick) { again = true; return; }
    if (running || !loop.length) return;
    if (hidden()) return;
    var go = false;
    for (var i = 0; i < loop.length; i++) { var s = loop[i]; if ((tier !== 'off' || s.always) && (!s.el || isVisible(s.el))) { go = true; break; } }
    if (go) { running = true; raf0(tick); }
  }
  d.addEventListener('visibilitychange', function () { last = 0; wake(); });
  function probe() {
    if (forced || tier === 'off' || hidden()) return;
    var stop = raf(function () {  });
    setTimeout(stop, 3200);
  }
  function probes() { setTimeout(probe, 5000); setInterval(function () { if (fpsLow && !lockedLite && !hidden()) probe(); }, 20000); }
  if (d.readyState === 'complete') probes(); else w.addEventListener('load', probes);
  function raf(fn, o) {
    if (typeof fn !== 'function') return function () {};
    o = o || {};
    var s = { fn: fn, el: o.el || null, gap: o.fps ? 1000 / o.fps : 0, always: !!o.always, last: 0, dead: false };
    s.stop = function () { if (s.dead) return; s.dead = true; var i = loop.indexOf(s); if (i >= 0) loop.splice(i, 1); };
    if (s.el) watch(s.el);
    loop.push(s);
    wake();
    return s.stop;
  }
  function frame(fn, el) { return raf(function (t) { fn(t); return false; }, { el: el || null, always: true }); }
  var cvs = [];
  function alive() {
    var n = 0;
    for (var i = cvs.length - 1; i >= 0; i--) {
      var c = cvs[i].deref ? cvs[i].deref() : cvs[i];
      var ctx = c && c.__olyPerfCtx;
      if (!c || !ctx || (ctx.isContextLost && ctx.isContextLost())) { cvs.splice(i, 1); continue; }
      if (c.isConnected !== false) n++;
    }
    return n;
  }
  function note(c, ctx) {
    if (!c || !ctx || c.__olyPerfCtx) return;
    try { c.__olyPerfCtx = ctx; cvs.push(typeof w.WeakRef === 'function' ? new w.WeakRef(c) : c); } catch (e) {  }
  }
  try {
    var P = w.HTMLCanvasElement && HTMLCanvasElement.prototype, g0 = P && P.getContext;
    if (g0 && !g0.__olyPerf) {
      var g1 = function (kind) {
        var ctx = g0.apply(this, arguments);
        try { if (ctx && /^(webgl2?|experimental-webgl)$/.test(String(kind))) note(this, ctx); } catch (e) {  }
        return ctx;
      };
      g1.__olyPerf = true;
      P.getContext = g1;
    }
  } catch (e) {  }
  function gl(canvas, attrs, kind) {
    if (!canvas || !canvas.getContext) return null;
    if (canvas.__olyPerfCtx) return canvas.__olyPerfCtx;
    if (ls('jfx') === 'off' || alive() >= MAX_GL) return null;
    var ctx = null, kinds = kind ? [kind] : ['webgl2', 'webgl'];
    for (var i = 0; i < kinds.length && !ctx; i++) { try { ctx = canvas.getContext(kinds[i], attrs || undefined); } catch (e) { ctx = null; } }
    if (ctx) note(canvas, ctx);
    return ctx;
  }
  function fps() { return gapSum > 500 ? Math.round(1000 * gaps.length / gapSum) : 0; }
  function dpr() { var r = +w.devicePixelRatio || 1; return Math.min(r, tier === 'full' ? 2 : tier === 'lite' ? 1.25 : 1); }
  var api = {
    on: function (fn, now_) {
      if (typeof fn !== 'function') return function () {};
      subs.push(fn);
      if (now_) { try { fn(tier, why); } catch (e) {  } }
      return function () { var i = subs.indexOf(fn); if (i >= 0) subs.splice(i, 1); };
    },
    raf: raf, frame: frame, visible: visible, isVisible: isVisible, dpr: dpr, gl: gl, fps: fps,
    glCount: alive, hidden: hidden, refresh: update,
    stats: function () { return { tier: tier, why: why, subs: loop.length, frames: frames, fps: fps(), gl: alive(), hidden: hidden(), running: running, drops: drops }; },
    version: 'p3'
  };
  try {
    Object.defineProperty(api, 'tier', { get: function () { return tier; }, enumerable: true });
    Object.defineProperty(api, 'why', { get: function () { return why; }, enumerable: true });
  } catch (e) { api.tier = tier; api.why = why; }
  w.OlyPerf = api;
})();
