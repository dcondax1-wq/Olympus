/* HIS WORD ABOUT MOTION, not the computer's (owner 2027-01-01: "Nothing really moves unless I make it move", "the Jarvis that I pull up isn't the same level of effects").
 * His PC has the system setting "reduce motion" on; his JARVIS of October ignored it (rm.js, docs/JARVIS_OLD_LOOK.md), the pages since then obeyed it and stood still. So on the pages
 * that load this file (JARVIS, the second brain) everything moves, unless he says otherwise: localStorage 'oly.motion' = 'still' (the switch in their settings), or ?motion=still for one visit.
 * Loaded first, before any style and any other script: matchMedia('(prefers-reduced-motion ...)') answers with HIS choice, and style rules made for the system setting follow it too.
 * window.OlyMotion = { still, set(still) }        html[data-motion="full" | "still"]        Tests open pages through tests/_still.cjs: reducedMotion: 'reduce' there = his "still". */
(function () {
  var W = window, D = document, R = D.documentElement, still = false;
  try { still = (new URL(location.href).searchParams.get('motion') || localStorage.getItem('oly.motion')) === 'still'; } catch (e) { /* private mode: it moves */ }
  R.dataset.motion = still ? 'still' : 'full';
  var real = W.matchMedia && W.matchMedia.bind(W), RE = /prefers-reduced-motion/i;
  if (real) W.matchMedia = function (q) {
    if (!RE.test(q)) return real(q);
    var none = function () {}, yes = /no-preference/i.test(q) ? !still : still;
    return { matches: yes, media: String(q), onchange: null, addListener: none, removeListener: none, addEventListener: none, removeEventListener: none, dispatchEvent: function () { return false; } };
  };
  /** the style sheets: a rule for "reduce" counts only when he wants it still, one for "no-preference" only when it may move */
  var done = typeof WeakSet === 'function' ? new WeakSet() : null;
  function walk(list) {
    for (var i = 0; i < list.length; i++) { var r = list[i]; if (r.media && RE.test(r.media.mediaText) && !/and|,/i.test(r.media.mediaText)) { try { r.media.mediaText = (/no-preference/i.test(r.media.mediaText) ? !still : still) ? 'all' : 'not all'; } catch (e) { /* as the system says */ } } else if (r.cssRules && r.cssRules.length && !r.selectorText) walk(r.cssRules); }
  }
  function sheets() { for (var i = 0; i < D.styleSheets.length; i++) { var s = D.styleSheets[i]; if (done && done.has(s)) continue; try { if (s.cssRules) { walk(s.cssRules); if (done) done.add(s); } } catch (e) { if (done) done.add(s); /* another site's sheet */ } } }
  D.addEventListener('DOMContentLoaded', sheets); W.addEventListener('load', function () { sheets(); setTimeout(sheets, 1500); });
  W.OlyMotion = { get still() { return still; }, set: function (v) { try { if (v) localStorage.setItem('oly.motion', 'still'); else localStorage.removeItem('oly.motion'); } catch (e) { /* this visit only */ } var u = new URL(location.href); u.searchParams.delete('motion'); u.searchParams.delete('ask'); location.replace(u); } };
})();
