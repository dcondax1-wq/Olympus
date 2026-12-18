/* DEPTH (owner 2026-12-18: "Tweak each dashboard as well with 3D, quality effects ... Think millionaire" and "I don't want every
 * look"): one small shared module that adds depth and NO colour, so every page keeps its own look. Two touches, transform only
 * (plus a short fade where the page has no scan-in of its own):
 *   1. settle: the page's panels (data-depth = a CSS selector) come in with a short 3D settle, tipped back 7 degrees and 14 px low,
 *      to flat in 560 ms, the first time each one is seen (the first screen on load, the rest as they scroll in, 45 ms apart).
 *      Never under a dashboard film (the film is the entrance: intro.js html.oly-intro-on, Home's html.forge-on), never twice, never
 *      a panel the page draws again later (only what is there on load and 1.2 s after).
 *   2. press: a tappable card (data-press = a CSS selector) tips toward the finger while it is held (up to 4 degrees, scale .985)
 *      and settles flat on release, no bounce. A scroll that starts on a card never tips it.
 * Off: Reduce Motion, the still tier (OlyPerf html[data-oly-tier="off"]), no Web Animations, test browsers unless ?depth=1, ?depth=0.
 * Web Animations only, nothing written to the page: when a settle ends the page's own styles are back, untouched.
 *   <script src="depth.js?v=1" data-depth=".hud-panel" data-press="a.hud-panel" defer></script>
 * window.OlyDepth = { on, settled } for the tests. */
(function () {
  'use strict';
  var W = window, D = document, H = D.documentElement, S = D.currentScript;
  var SEL = (S && S.getAttribute('data-depth')) || '', PRESS = (S && S.getAttribute('data-press')) || '';
  var Q = W.location.search || '', EASE = 'cubic-bezier(.2,.8,.2,1)', settled = 0;

  function off() {
    try {
      if (/[?&]depth=0(&|$)/.test(Q)) return true;
      if (navigator.webdriver && !/[?&]depth=1(&|$)/.test(Q)) return true;
      if (W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches) return true;
      if (H.getAttribute('data-oly-tier') === 'off') return true;
      return typeof Element === 'undefined' || typeof Element.prototype.animate !== 'function';
    } catch (e) { return true; }
  }
  var dead = (!SEL && !PRESS) || off();
  W.OlyDepth = { on: !dead, settled: function () { return settled; } };
  if (dead) return;
  function film() { return H.classList.contains('oly-intro-on') || H.classList.contains('forge-on'); }

  /* ---------------------------------------------------------------- 1. settle */
  var seen = typeof W.WeakSet === 'function' ? new W.WeakSet() : null, io = null, queue = [], raf = 0;
  function settle(el, i) {
    if (off() || !el.isConnected) return;
    var own = el.classList.contains('hud-scan');            /* the HUD's own scan-in keeps the opacity: transform only there */
    var a = { transform: 'perspective(900px) translate3d(0, 14px, 0) rotateX(7deg) scale(.985)', transformOrigin: '50% 0%' };
    var b = { transform: 'perspective(900px) translate3d(0, 0, 0) rotateX(0deg) scale(1)', transformOrigin: '50% 0%' };
    if (!own) { a.opacity = 0.35; b.opacity = 1; }
    try { el.animate([a, b], { duration: 560, delay: Math.min(i, 6) * 45, easing: EASE, fill: 'backwards' }); settled++; } catch (e) { }
  }
  function flush() { raf = 0; var list = queue; queue = []; for (var i = 0; i < list.length; i++) settle(list[i], i); }
  function take() {
    if (!io) return;
    var els; try { els = D.querySelectorAll(SEL); } catch (e) { return; }
    for (var i = 0; i < els.length; i++) { if (!seen.has(els[i])) { seen.add(els[i]); io.observe(els[i]); } }
  }
  if (SEL && seen && typeof W.IntersectionObserver === 'function') {
    io = new W.IntersectionObserver(function (es) {
      for (var i = 0; i < es.length; i++) {
        var e = es[i];
        if (!e.isIntersecting) continue;
        io.unobserve(e.target);
        if (!film()) queue.push(e.target);                  /* under a film the film is its entrance */
      }
      if (queue.length && !raf) raf = W.requestAnimationFrame(flush);
    }, { threshold: 0.06, rootMargin: '0px 0px -4% 0px' });
    take();
    setTimeout(take, 1200);                                 /* the panels a page draws from its data on load */
  }

  /* ---------------------------------------------------------------- 2. press */
  var P = null;
  function release() {
    if (!P) return;
    var p = P; P = null; clearTimeout(p.t);
    if (!p.a) return;
    try {
      var now = W.getComputedStyle(p.el).transform;
      p.a.cancel();
      if (now && now !== 'none') p.el.animate([{ transform: now }, { transform: 'none' }], { duration: 300, easing: EASE });
    } catch (e) { }
  }
  function down(e) {
    if (e.isPrimary === false || (e.pointerType === 'mouse' && e.button !== 0)) return;
    var el = e.target && e.target.closest ? e.target.closest(PRESS) : null;
    if (!el || off()) return;
    release();
    var r = el.getBoundingClientRect();
    if (!r.width || !r.height) return;
    var px = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width) * 2 - 1));
    var py = Math.max(-1, Math.min(1, ((e.clientY - r.top) / r.height) * 2 - 1));
    var k = Math.max(r.width, r.height) > 300 ? 0.6 : 1;   /* wide panels tip less */
    var p = P = { el: el, x: e.clientX, y: e.clientY, a: null, t: 0 };
    p.t = setTimeout(function () {                          /* a held finger, not the start of a scroll */
      if (P !== p) return;
      try {
        p.a = el.animate([{ transform: 'none' }, { transform: 'perspective(800px) rotateX(' + (-py * 3 * k).toFixed(2) + 'deg) rotateY(' + (px * 4 * k).toFixed(2) + 'deg) scale(.985)' }],
          { duration: 140, easing: 'ease-out', fill: 'forwards' });
      } catch (err) { }
    }, 60);
  }
  function move(e) { if (P && (Math.abs(e.clientX - P.x) > 8 || Math.abs(e.clientY - P.y) > 8)) release(); }
  if (PRESS) {
    D.addEventListener('pointerdown', down, { passive: true });
    D.addEventListener('pointermove', move, { passive: true });
    D.addEventListener('pointerup', release, { passive: true });
    D.addEventListener('pointercancel', release, { passive: true });
    W.addEventListener('scroll', release, { passive: true, capture: true });
    W.addEventListener('blur', release);
    D.addEventListener('visibilitychange', release);
  }
})();
