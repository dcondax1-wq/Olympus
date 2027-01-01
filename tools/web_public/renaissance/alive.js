/* A PAGE THAT STOOD STILL GETS ITS OWN QUIET LIFE (owner 2027-01-01: "Nothing really moves unless I make it move ... have like moving parts", "I love your current layout", "Move every page").
 * One canvas BEHIND the content, no layout change, no text moved, no number touched. This file only starts it: the scenes (alive-scenes.js) come in after the page has loaded, and not at all when he says
 * "hold still" (OlyMotion.still). tools/alive_tag.py says which page gets which scene and writes the line:
 *   <script src="../renaissance/alive.js?v=1" data-scene="price" data-tone="ice" defer></script>
 * scene (what flows behind):  price  threads of price that drift by, a light runs along each        runway  a floor of light lines towards the horizon, lights come slowly nearer
 *                             silk   a ribbon of fine threads that turns over itself                sky     stars that wheel round a pole over a dawn line
 *                             routes the lines of a page being drawn, a light follows each          surface a slow swell of fine points
 *                             arcs   fine rings with ticks, each turning its own way                motes   dust in light, near soft and far sharp
 *                             lattice a net of points turning in space, lights along its threads   air     only fine points of light that sink through a picture
 * tone: ice (trading), neon (home, money), dawn (planner), coral (agency), cyan (JARVIS and settings), page (the page's own --hub-acc), or data-acc="#rrggbb".
 * data-over="#id": where the page shows a dark picture of its own on top (Home's mountain), the scene runs in front of that one element, never over its words. data-mode="edges": only edges.
 * inside (what is there already): a light travels along the edge of the cards, along progress bars and drawn chart lines; one slow sheen on the card with the main number.
 * Where a page fills the window with a colour of its own, the canvas goes right above that colour, below everything else; where no background shows at all it only runs along the panel edges.
 * 30 pictures a second, sharp up to 2x; sleeps in a hidden tab; draws less by itself on a slow machine (slower()).
 * Whatever goes wrong here ends this file, never the page. window.OlyAlive = { scene, mode, cards, ms, stop() } for the test (tests/test_p0101_move_b.cjs). */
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
