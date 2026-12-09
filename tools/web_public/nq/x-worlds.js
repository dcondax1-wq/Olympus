/* WORLDS loader (DASH v7, lane worlds). Loads as a classic script OR as type=module: it dynamic-imports the ES module x-worlds-m.js.
   window.NQX.worlds.mount(el, ctx) works at once (a proxy that mounts when the module is in) -> { refresh(), model(), destroy() };
   window.NQX.worlds.ready = the module's promise. No import / export here on purpose. */
(function () {
  'use strict';
  var NS = (window.NQX = window.NQX || {}), W = (NS.worlds = NS.worlds || {});
  if (W.ready) return;
  var me = document.currentScript && document.currentScript.src;
  if (!me) { var s = document.querySelector('script[src*="x-worlds.js"]'); me = s ? s.src : location.href; }
  W.ready = import(new URL('./x-worlds-m.js?v=15', me).href).catch(function (e) { try { console.warn('worlds: module did not load', e && e.message); } catch (_) {} return null; });
  W.mount = function (el, ctx) {
    var real = null, dead = false;
    W.ready.then(function (M) {
      if (dead || !el) return;
      if (M && M.mount) { real = M.mount(el, ctx); return; }
      el.textContent = '';
      var p = document.createElement('p'); p.className = 'xw-empty'; p.textContent = '— Worlds could not load · retrying on the next visit'; el.appendChild(p);
    });
    return {
      refresh: function () { return real ? real.refresh() : null; },
      model: function () { return real ? real.model() : null; },
      destroy: function () { dead = true; if (real) real.destroy(); }
    };
  };
})();
