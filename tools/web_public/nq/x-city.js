/* NQ CITY loader (DASH v8, lane worlds). Classic script OR type=module: dynamic-imports x-city-m.js (it also loads the landscape
   module, x-worlds-landm.js, and the shared accounts reads of x-worlds-m.js). window.NQX.city.mount(el, ctx) works at once (a proxy
   that mounts when the module is in) -> { refresh(), model(), destroy() }; window.NQX.city.ready = the module's promise. */
(function () {
  'use strict';
  var NS = (window.NQX = window.NQX || {}), C = (NS.city = NS.city || {});
  if (C.ready) return;
  var me = document.currentScript && document.currentScript.src;
  if (!me) { var s = document.querySelector('script[src*="x-city.js"]'); me = s ? s.src : location.href; }
  C.ready = import(new URL('./x-city-m.js?v=17', me).href).catch(function (e) { try { console.warn('city: module did not load', e && e.message); } catch (_) {} return null; });
  C.mount = function (el, ctx) {
    var real = null, dead = false;
    C.ready.then(function (M) {
      if (dead || !el) return;
      if (M && M.mount) { real = M.mount(el, ctx); return; }
      el.textContent = ''; var p = document.createElement('p'); p.className = 'xc-empty'; p.textContent = '— NQ City could not load · retrying on the next visit'; el.appendChild(p);
    });
    return { refresh: function () { return real ? real.refresh() : null; }, model: function () { return real ? real.model() : null; }, destroy: function () { dead = true; if (real) real.destroy(); } };
  };
})();
