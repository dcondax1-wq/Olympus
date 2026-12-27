/* ONE TIME ONLY (owner 2026-12-22: "there shouldn't be the animations over and over after I go back and forth, one time only").
 * Every intro film, reel and entrance animation (cards rising, scan-in, numbers rolling up, a line drawing on) plays at most ONCE per
 * app open. Going back to a page (back button, swipe back, the iPhone's back/forward cache, the tab bar, a return from a hub) shows
 * it finished, at once. One classic script in <head>, before theme.js, NOT deferred (the decision is made before the first paint):
 *   <script src="once.js?v=3"></script>
 * window.OlyOnce
 *   first(name)   true the first time `name` is asked for in this app open (then remembered); false after. Storage blocked: true once
 *                 per page load (so a film still plays, and still only once on this page).
 *   seen(name)    true when `name` already happened in this app open (does not mark it).
 *   mark(name)    remember `name` as done.
 *   instant       true while this page shows its entrance finished (it was already seen in this app open, or it came back from the
 *                 back/forward cache). <html> then has the class oly-seen. hud.js reads it: scan-in, roll-up, draw-on end at once.
 *   finish()      ends every short entrance animation / transition on the page now (the endless ones keep going).
 *   reset()       a new app open (forge.js calls it when the app is really opened again): every film and entrance may play once more.
 * "App open" = this tab's sessionStorage (an app killed and opened again starts empty), plus forge.js's launch test (a start from the
 * Home Screen after 10+ min away, an old start page, etc.) which calls reset(). Keys: sessionStorage 'oly.once.<name>'; a page's own
 * entrance is 'page:<path>'. Inside a frame (intro films, the Data room under the Data intro) it decides nothing: instant stays false.
 * Never throws. Guard: tests/test_motion_once.py (Home -> page -> back -> page -> back: each intro and entrance exactly once). */
(function () {
  'use strict';
  var W = window, d = document, H = d.documentElement;
  if (W.OlyOnce) return;
  var P = 'oly.once.', mem = {}, ss = null;
  try { ss = W.sessionStorage; ss.setItem(P + '_t', '1'); ss.removeItem(P + '_t'); } catch (e) { ss = null; }
  function seen(n) { if (mem[n]) return true; try { return !!(ss && ss.getItem(P + n)); } catch (e) { return false; } }
  function mark(n) { mem[n] = 1; try { if (ss) ss.setItem(P + n, '1'); } catch (e) { /* remembered for this page only */ } }
  function first(n) { if (seen(n)) return false; mark(n); return true; }
  function reset() {
    mem = {};
    try { if (ss) for (var i = ss.length - 1; i >= 0; i--) { var k = ss.key(i); if (k && k.indexOf(P) === 0) ss.removeItem(k); } } catch (e) { /* */ }
    try { if (ss) for (var j = ss.length - 1; j >= 0; j--) { var k2 = ss.key(j); if (k2 && k2.indexOf('oly.intro.') === 0) ss.removeItem(k2); } } catch (e) { /* */ }
    if (!framed) mark(PAGE);         // this page is open now: its own entrance already ran (or is running)
    api.instant = false; H.classList.remove('oly-seen');   // a fresh open: this page's film and entrance play as on a first visit
  }
  var framed = false; try { framed = W.top !== W; } catch (e) { framed = true; }
  var PAGE = 'page:' + location.pathname.replace(/\/index\.html$/, '/');
  var api = { first: first, seen: seen, mark: mark, reset: reset, instant: false, finish: finish };
  W.OlyOnce = api;
  if (framed) return;

  /* finish(): every finite animation / transition that would end within 4 s jumps to its end; endless loops (live dots, breathing
     glows, canvases) are left alone. Done for 1.5 s of frames after the page shows, and again for 10 s whenever the page adds
     elements or classes (cards drawn when the data arrives rise in late). */
  function short(a) {
    try {
      var t = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming() : null;
      if (!t || !isFinite(t.endTime)) return false;
      return t.endTime <= 4000 || (typeof t.activeDuration === 'number' && t.activeDuration <= 4000 && (t.delay || 0) <= 2500);
    } catch (e) { return false; }
  }
  function finish() {
    if (typeof d.getAnimations !== 'function') return;
    var list; try { list = d.getAnimations(); } catch (e) { return; }
    for (var i = 0; i < list.length; i++) {
      var a = list[i];
      try { if (a.playState !== 'finished' && short(a)) a.finish(); } catch (e) { /* one that cannot finish keeps playing */ }
    }
  }
  var until = 0, spin = false, mo = null;
  function frames(ms) {
    until = Math.max(until, Date.now() + ms);
    if (spin) return; spin = true;
    (function step() { finish(); if (Date.now() < until && api.instant) requestAnimationFrame(step); else spin = false; })();
  }
  function watch() {
    if (mo || typeof W.MutationObserver !== 'function') return;
    var stopAt = Date.now() + 10000;
    try {
      mo = new W.MutationObserver(function () { if (!api.instant || Date.now() > stopAt) { mo.disconnect(); mo = null; return; } frames(300); });
      mo.observe(H, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
    } catch (e) { mo = null; }
  }
  var css = null;
  function go() {
    api.instant = true; H.classList.add('oly-seen');
    if (!css) {      // the first frame already finished (before JS can call finish()): the shared reveal kit
      css = d.createElement('style');
      css.textContent = 'html.oly-seen .hud-scan,html.oly-seen .hud-scan::after,html.oly-seen .rise,html.oly-seen .view.enter>*'
        + '{animation-duration:0s!important;animation-delay:0s!important;transition-duration:0s!important;transition-delay:0s!important}'
        + 'html.oly-seen.hud-js .hud-scan:not(.is-in){opacity:1}';
      (d.head || H).appendChild(css);
    }
    frames(1500); watch();
  }

  /* the decision, before the first paint: a page already seen in this app open shows finished; ?motion=1 plays it anyway */
  var force = /[?&]motion=1(&|$)/.test(location.search);
  if (!force && seen(PAGE)) go();
  mark(PAGE);
  if (api.instant) {
    if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { frames(1500); });
    W.addEventListener('load', function () { frames(1500); });
  }
  /* he moves inside the app: the page he leaves notes the moment ('oly.move'), so Home knows it was not just opened (forge.js). An app put
     away or closed is hidden first, so it leaves no note. */
  W.addEventListener('pagehide', function () { try { if (d.visibilityState !== 'hidden' && ss) ss.setItem('oly.move', String(Date.now())); } catch (e) { /* */ } });
  /* back from the phone's back/forward cache: the page is as he left it; anything the page restarts now ends at once */
  W.addEventListener('pageshow', function (e) {
    if (e.persisted) { mark(PAGE); go(); try { W.dispatchEvent(new Event('oly:return')); } catch (x) { /* */ } }
  });
})();
/* a page with its own Back (Bots HQ, MFFU center, the data hubs) opened from a tile on a home screen: Back goes to that screen, and says so.
   nq/ and the other rooms get the same from chrome.js. */
(function () {
  var NAMES = { home: 'Home', trading: 'Trading', data: 'Data', more: 'JARVIS', planner: 'Planner', money: 'Money', agency: 'Agency', personal: 'Personal' }, m = null;
  try { var u = new URL(document.referrer); m = u.origin === location.origin && /\/renaissance\/(home|trading|data|more|planner|money|agency|personal)\.html$/.exec(u.pathname); } catch (e) { return; }
  if (!m) return;
  function fix() {
    var a = document.querySelector('a.back[href$="trading.html"], a.hub-back[href$="data.html"]');
    if (!a || a.getAttribute('href').split('/').pop() === m[1] + '.html') return;
    a.href = a.getAttribute('href').replace(/[a-z]+\.html$/, m[1] + '.html');
    if (a.getAttribute('aria-label')) a.setAttribute('aria-label', 'Back to ' + NAMES[m[1]]);
    var t = a.lastChild; if (t && t.nodeType === 3 && t.data.trim()) t.data = NAMES[m[1]];
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fix); else fix();
})();
