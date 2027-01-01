/* A page that stood still gets its own quiet life (owner 2027-01-01: "Move every page"). This file only starts it, after the page has loaded, and not at all when he says "hold still".
 * What it is, the scenes and the rules: the top of alive-scenes.js. Who gets which: tools/alive_tag.py. */
(function () {
  'use strict';
  var W = window, D = document, me = D.currentScript, quiet = false;
  if (W.OlyAlive || !me) return;
  try { quiet = W.OlyMotion ? W.OlyMotion.still : localStorage.getItem('oly.motion') === 'still'; } catch (e) { /* private mode: it moves, as motion.js does */ }
  if (quiet) { W.OlyAlive = { mode: 'still', stop: function () {} }; D.documentElement.dataset.alive = 'still'; return; }
  function bring() {
    var s = D.createElement('script'); s.async = true; for (var k in me.dataset) s.dataset[k] = me.dataset[k];
    s.src = new URL('alive-scenes.js?v=1', me.src).href; D.head.appendChild(s);
  }
  function soon() { setTimeout(bring, 150); }
  if (D.readyState === 'complete') soon(); else addEventListener('load', soon);
})();
