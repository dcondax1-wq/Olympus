/* THE OLYMPUS EMBLEM (owner 12-16, from intro 3): fills every <span class="oe" data-emblem> with its 4 layers (emblem.css says how they
   move). The entrance plays once per session and waits for the opening film (html.forge-on) to finish; after that the emblem only
   turns its orbits a while (.oe-idle). Never inside a frame or under automation (still, final look). .oe-still = never moves (the tab
   pages' small header mark: pages opened many times a day stay calm). */
(function () {
  var d = document, H = d.documentElement, S = null, V = 'e1';
  try { S = window.sessionStorage; } catch (e) {}
  function fill(el) {
    if (el.getAttribute('data-oe-done')) return;
    el.setAttribute('data-oe-done', '1');
    ['base', 'core', 'r0', 'r1'].forEach(function (k) {
      var i = d.createElement('img');
      i.className = 'oe-' + k; i.alt = ''; i.decoding = 'async'; i.setAttribute('aria-hidden', 'true');
      i.src = (el.getAttribute('data-emblem') || 'assets/') + 'emblem-' + k + '.webp?v=' + V;
      el.appendChild(i);
    });
  }
  function start() {
    var els = d.querySelectorAll('.oe[data-emblem]');
    if (!els.length) return;
    for (var j = 0; j < els.length; j++) fill(els[j]);
    var still = false, seen = false;
    try { still = window.top !== window || navigator.webdriver; seen = !!(S && S.getItem('ren.oe')); } catch (e) { still = true; }
    if (still) return;
    function go() {
      try { if (S) S.setItem('ren.oe', '1'); } catch (e) {}
      for (var k = 0; k < els.length; k++) if (!els[k].classList.contains('oe-still')) els[k].classList.add(seen ? 'oe-idle' : 'oe-in');
    }
    if (!H.classList.contains('forge-on')) return go();
    var mo = new MutationObserver(function () { if (!H.classList.contains('forge-on')) { mo.disconnect(); go(); } });
    mo.observe(H, { attributes: true, attributeFilter: ['class'] });
    setTimeout(function () { mo.disconnect(); go(); }, 9500);   // the film's own hard stop is 9 s
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start); else start();
})();
