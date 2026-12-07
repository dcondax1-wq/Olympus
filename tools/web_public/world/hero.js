/* OlyWorld.hero (day-olyworld 2026-12-07): the embed API for an arena page's header. A classic script, no deps, safe to load twice:
 *   <script src="../world/hero.js?v=1" defer></script>      (after ../olympus/perf.js, which every Olympus page loads first)
 *   OlyWorld.hero(el, 'prometheus' | 'reactor' | 'aegis' | 'gateway' | 'titan' | 'athena', opts) -> Promise of a handle
 *     el     the header box (give it a height, e.g. 200px; the canvas fills it, a caption sits bottom-left)
 *     opts   { caption: false, fps: 30, model: <a world model>, demo: true (the SAMPLE numbers), lazy: true (default: wait until el is on screen) }
 *     handle { kind, still, why, set(model), stop(), stats() }    stop() frees its WebGL context (call it when the header goes away)
 * The scene module (world/heroes.js + three) loads only on the first call, and with lazy only once el comes near the screen.
 * A hero is the page's ONLY live 3D: tier lite / off, no WebGL, or another live WebGL context already on the page (dash3d, a second
 * hero) = a 2D still (no context). A context that appears later makes a running hero give its own back (it keeps its last frame).
 * The caption sits on its own dark backing (bottom ~40%), and the 3D is framed above it. */
(function () {
  'use strict';
  var w = window, OW = w.OlyWorld = w.OlyWorld || {};
  if (OW.hero) return;
  var me = document.currentScript && document.currentScript.src ? document.currentScript.src : '';
  var modUrl = (function () { try { return new URL('heroes.js?v=1', me || w.location.href).href; } catch (e) { return 'heroes.js?v=1'; } })();
  var modP = null;
  function mod() { if (!modP) modP = import(modUrl); return modP; }
  function near(el) {
    return new Promise(function (ok) {
      if (typeof w.IntersectionObserver !== 'function') { ok(); return; }
      var io = new w.IntersectionObserver(function (es) { for (var i = 0; i < es.length; i++) if (es[i].isIntersecting) { io.disconnect(); ok(); return; } }, { rootMargin: '200px' });
      io.observe(el);
    });
  }
  OW.hero = function (el, kind, opts) {
    var o = opts || {};
    if (!el) return Promise.reject(new Error('OlyWorld.hero: no element'));
    return (o.lazy === false ? Promise.resolve() : near(el)).then(mod).then(function (m) { return m.mount(el, kind, o); });
  };
  OW.heroKinds = ['prometheus', 'reactor', 'aegis', 'gateway', 'titan', 'athena'];
})();
