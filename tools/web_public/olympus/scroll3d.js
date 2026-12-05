/* SCROLL3D (fx10 lane 2). Auto-attaches to [data-s3d] [data-s3d-zoom] [data-s3d-hero] [data-s3d-depth]; builds #s3d-bar. No data of its own.
   Where CSS scroll-driven animations exist (animation-timeline: view()) the browser scrubs fly-in / zoom / hero / bar (class s3d-css);
   parallax depth always uses JS. Otherwise one rAF loop, only while scrolling, only touching elements near the screen (IntersectionObserver).
   Off: reduced motion, html[data-oly-fx-ui=off], localStorage oly.fx = 'off'. API: window.Scroll3D.refresh() after adding elements. */
(function () {
  'use strict';
  if (window.Scroll3D) return;
  var d = document, root = d.documentElement, sel = '[data-s3d],[data-s3d-zoom],[data-s3d-hero],[data-s3d-depth]';
  function off() {
    try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return true; } catch (e) {}
    try { if (localStorage.getItem('oly.fx') === 'off' || localStorage.getItem('jfx') === 'off') return true; } catch (e) {}
    return root.getAttribute('data-oly-fx-ui') === 'off';
  }
  if (off()) { root.classList.add('s3d-off'); window.Scroll3D = { off: true, refresh: function () {} }; return; }
  var css = false;
  try { css = !!(window.CSS && CSS.supports && CSS.supports('animation-timeline: view()')); } catch (e) {}
  root.classList.add('s3d-on'); if (css) root.classList.add('s3d-css');
  var items = [], live = new Set(), io = null, ticking = false, bar = null, H = innerHeight || 800, lastY = -1;
  function clamp(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
  function ease(t) { return t * t * (3 - 2 * t); }
  function mk() {
    if (!bar && d.body) { bar = d.createElement('div'); bar.id = 's3d-bar'; bar.setAttribute('aria-hidden', 'true'); d.body.appendChild(bar); }
  }
  function scan() {
    mk();
    var list = d.querySelectorAll(sel), known = new Set(items.map(function (i) { return i.el; }));
    for (var i = 0; i < list.length; i++) {
      var el = list[i]; if (known.has(el)) continue;
      var z = parseFloat(el.getAttribute('data-s3d-zoom')); if (z > 0 && z < 20) el.style.setProperty('--s3d-zoom', String(z));
      var dp = parseFloat(el.getAttribute('data-s3d-depth'));
      items.push({ el: el, hero: el.hasAttribute('data-s3d-hero'), depth: dp > 0 ? Math.min(dp, 1) : 0, fly: el.hasAttribute('data-s3d') || el.hasAttribute('data-s3d-zoom') });
      if (io) io.observe(el);
    }
  }
  function frame() {
    ticking = false;
    var y = window.pageYOffset || 0; lastY = y; H = innerHeight || H;
    var max = Math.max(1, root.scrollHeight - H);
    if (bar && !css) bar.style.setProperty('--s3d-prog', clamp(y / max).toFixed(4));
    for (var i = 0; i < items.length; i++) {
      var it = items[i]; if (!live.has(it.el)) continue;
      var r = it.el.getBoundingClientRect(), st = it.el.style;
      if (!css) {
        if (it.fly) st.setProperty('--s3d-p', ease(clamp((H - r.top) / (H * .55))).toFixed(3));
        if (it.hero) st.setProperty('--s3d-o', ease(clamp(-r.top / Math.max(1, r.height * .9))).toFixed(3));
      }
      if (it.depth) st.setProperty('--s3d-y', (((r.top + r.height / 2) - H / 2) * (1 - it.depth) * .35).toFixed(1) + 'px');
    }
  }
  function ask() { if (!ticking) { ticking = true; requestAnimationFrame(frame); } }
  function start() {
    scan();
    if ('IntersectionObserver' in window) {
      io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) live.add(e.target); else live.delete(e.target); });
        ask();
      }, { rootMargin: '25% 0px 25% 0px' });
      items.forEach(function (i) { io.observe(i.el); });
    } else items.forEach(function (i) { live.add(i.el); });
    addEventListener('scroll', ask, { passive: true });
    addEventListener('resize', ask, { passive: true });
    d.addEventListener('visibilitychange', ask);
    ask();
  }
  window.Scroll3D = { off: false, css: css, refresh: function () { scan(); ask(); } };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start); else start();
})();
