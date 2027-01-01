/* HIS WORD ABOUT MOTION, not the computer's (owner 2027-01-01: "Nothing really moves unless I make it move", then "Move every page").
 * His PC has the system setting "reduce motion" on, so every page that obeyed it stood still there. The pages that load this file move, unless he says otherwise:
 * localStorage 'oly.motion' = 'still' (Settings, "Everything moves"), or ?motion=still / ?motion=full for one visit.
 * The FIRST script of every page of his (tools/motion_tag.py puts it there, tests/test_motion_everywhere.py guards it), before any style and any other script:
 * matchMedia('(prefers-reduced-motion ...)') answers with HIS choice, and the style rules made for the system setting follow it too.
 * The customers' sample sites (agency/f, demos, launch) do not load it: there every visitor's own setting counts.
 * window.OlyMotion = { still, set(still) }        html[data-motion="full" | "still"] (older pages write their own word there afterwards)
 * Tests: a browser opened with reduced motion also says "still" for him (tests/_still.cjs, tests/net_stub.py), so a suite gets the standing picture it was written for. */
(function () {
  var W = window, D = document, R = D.documentElement, KEY = 'oly.motion', still = false, once = '';
  if (W.OlyMotion) return;
  function kept() { try { return localStorage.getItem(KEY) === 'still'; } catch (e) { return false; /* private mode: it moves */ } }
  try { once = new URL(location.href).searchParams.get('motion') || ''; } catch (e) { /* an odd address */ }
  still = once === 'still' || (once !== 'full' && kept());
  R.dataset.motion = still ? 'still' : 'full';
  var real = W.matchMedia && W.matchMedia.bind(W), ONE = /\(\s*prefers-reduced-motion\s*(?::\s*(reduce|no-preference)\s*)?\)/gi, HAS = /prefers-reduced-motion/i;
  /** the same question with his answer in it: the other halves ("min-width: 700px and ...") still count */
  function his(q) { return String(q).replace(ONE, function (all, word) { return (/no-preference/i.test(word || '') ? !still : still) ? '(min-width: 0px)' : '(max-width: 0px)'; }); }
  if (real) W.matchMedia = function (q) { return HAS.test(q) ? real(his(q)) : real(q); };
  /** the style sheets: a rule for "reduce" counts only when he wants it still, one for "no-preference" only when it may move */
  var done = typeof WeakMap === 'function' ? new WeakMap() : null;
  function walk(list) {
    for (var i = 0; i < list.length; i++) {
      var r = list[i];
      if (r.media && HAS.test(r.media.mediaText)) { try { r.media.mediaText = his(r.media.mediaText); } catch (e) { /* as the system says */ } }
      if (r.styleSheet) sheet(r.styleSheet); else if (r.cssRules && r.cssRules.length) walk(r.cssRules);
    }
  }
  function sheet(s) {
    try { var L = s.cssRules; if (!L || (done && done.get(s) === L.length)) return; if (s.media && HAS.test(s.media.mediaText)) s.media.mediaText = his(s.media.mediaText); walk(L); if (done) done.set(s, L.length); } catch (e) { /* another site's sheet, or one still on its way */ }
  }
  var roots = [D];
  function sheets() { for (var k = 0; k < roots.length; k++) for (var i = 0, L = roots[k].styleSheets || []; i < L.length; i++) sheet(L[i]); }
  // a sheet counts from the moment it is there, so the first picture already moves; later ones (a part that loads its own style) the same
  function seen(list) { for (var i = 0; i < list.length; i++) for (var k = 0, A = list[i].addedNodes; k < A.length; k++) if (A[k].tagName === 'LINK') A[k].addEventListener('load', sheets); sheets(); }
  function watch(root) { if (W.MutationObserver && root) new MutationObserver(seen).observe(root, { childList: true, subtree: true }); }
  if (D.head) watch(D.head); else D.addEventListener('DOMContentLoaded', function () { watch(D.head); });
  var shadow = W.Element && Element.prototype.attachShadow;          // a part with its own closed-off styles (the JARVIS button on every page)
  if (shadow) Element.prototype.attachShadow = function (o) { var r = shadow.call(this, o); try { roots.push(r); watch(r); } catch (e) { /* as the system says */ } return r; };
  D.addEventListener('DOMContentLoaded', sheets); W.addEventListener('load', function () { sheets(); setTimeout(sheets, 1500); });
  // he changed his mind on another page: this one follows, also when "Back" brings it out of the browser's memory
  function follow() { if (!once && kept() !== still) location.reload(); }
  W.addEventListener('storage', function (e) { if (e.key === KEY) follow(); }); W.addEventListener('pageshow', function (e) { if (e.persisted) follow(); });
  W.OlyMotion = {
    get still() { return still; },
    css: sheets,
    set: function (v) {
      try { if (v) localStorage.setItem(KEY, 'still'); else localStorage.removeItem(KEY); } catch (e) { /* this visit only */ }
      var u = new URL(location.href); u.searchParams.delete('motion'); u.searchParams.delete('ask'); if (u.href === location.href) location.reload(); else location.replace(u);
    },
  };
})();
