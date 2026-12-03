/* The NQ landscape loader (DASH v7, lane worlds). Classic script OR type=module: dynamic-imports x-worlds-landm.js, which starts itself
   (ridges = the last-session NQ bars; no live bars -> the last futures session on file). window.NQX.worlds.landReady = its promise. */
(function () {
  'use strict';
  var NS = (window.NQX = window.NQX || {}), W = (NS.worlds = NS.worlds || {});
  if (W.landReady) return;
  var me = document.currentScript && document.currentScript.src;
  if (!me) { var s = document.querySelector('script[src*="x-worlds-land.js"]'); me = s ? s.src : location.href; }
  W.landReady = import(new URL('./x-worlds-landm.js?v=4', me).href).catch(function () { return null; });
})();
