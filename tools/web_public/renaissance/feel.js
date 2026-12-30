/* GETTING AROUND (t-feel, 2026-12-25): page to page like a native iPhone app, on every page that loads theme.js; no page needs an edit.
 *   push  a link goes one level deeper: the new page slides in from the right over the old one;
 *   pop   a back link, the back button: the page slides off to the right, the one below is where he left it;
 *   tab   the bottom bar: a very short fade, as the pages had.
 * The bottom bar holds still (view-transition-name rn-tabbar). Safari 18.2+ / Chrome 126+; elsewhere a normal page load, nothing to
 * wait for. Reduced motion: a short fade. A swipe from the screen edge: the phone draws its own slide, ours steps aside. A page that
 * opens on its film (forge.js, intro.js) is never slid in. A tap during the slide goes through to the new page.
 *   back  a back link whose page is the one he just came from goes back in history (its scroll place, filters and open card are
 *         still there) instead of loading it again on top; else it opens its page as before.
 *   place the scroll position is kept on Back and on the bottom bar's tabs (10 minutes), also when the page draws its cards late.
 *         A tap on the lit tab of the page he is on goes to its top (already at the top: loads it fresh, as before).
 * sessionStorage: 'oly.go' (how the next page is reached), 'oly.trail' (this tab's pages), 'oly.y' (scroll places). Storage blocked:
 * plain links. window.OlyTravel = { kind, trail } for tests: tests/test_feel.py. The slides themselves are in theme.js (in <head>, before the first paint). */
(function () {
  'use strict';
  var W = window, D = document, H = D.documentElement, L = location, api = W.OlyTravel;
  if (!api || W.OlyFeel) return;
  var KEEP = 10 * 60 * 1000, nt = api.nt, forward = api.forward, norm = api.norm, HERE = norm(L.pathname);
  var calm = false; try { calm = W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
  function get(k) { try { return JSON.parse(W.sessionStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function put(k, v) { try { W.sessionStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }

  /* this tab's trail: [path, history.length when it opened] */
  var T = get('oly.trail') || { i: -1, l: [] }, len0 = history.length;
  if (!T.l) T = { i: -1, l: [] };
  function step(traverse) {
    var l = T.l, i = T.i;
    if (traverse) { T.i = l[i - 1] && l[i - 1][0] === HERE && !forward() ? i - 1 : l[i + 1] && l[i + 1][0] === HERE ? i + 1 : -1; if (T.i < 0) { T = { i: 0, l: [[HERE, -9]] }; } }
    else if (nt === 'reload' && l[i] && l[i][0] === HERE) { /* same step */ }
    else { l = l.slice(0, i + 1); l.push([HERE, len0]); if (l.length > 40) l.shift(); T = { i: l.length - 1, l: l }; }
    put('oly.trail', T);
  }
  step(nt === 'back_forward');
  function cameFrom(path) {   // is `path` exactly one step back in this tab's history?
    try {
      var n = W.navigation;
      if (n && n.entries && n.currentEntry) { var e = n.entries()[n.currentEntry.index - 1]; return !!(e && e.url && norm(new URL(e.url).pathname) === path); }
    } catch (x) { /* fall through */ }
    var a = T.l[T.i - 1], b = T.l[T.i];   // no list (older Safari): one step only when the history grew by exactly one page and nothing since
    return !!(a && b && a[0] === path && b[1] === a[1] + 1 && history.length === len0);
  }

  /* a swipe from the screen edge = the phone's own back slide: no second one */
  var edge = 0;
  D.addEventListener('touchstart', function (e) { var t = e.touches && e.touches[0]; edge = t && (t.clientX < 28 || t.clientX > W.innerWidth - 28) ? Date.now() : 0; }, { passive: true, capture: true });
  function swiped() { return edge && Date.now() - edge < 2500; }
  W.addEventListener('pageswap', function (e) {
    var v = e.viewTransition; if (!v) return;
    if (v.ready) v.ready.catch(function () { /* */ });
    if (swiped() && e.activation && e.activation.navigationType === 'traverse') { try { v.skipTransition(); } catch (x) { /* */ } }
  });

  /* ---- taps on links */
  var BACK = '.oc-back,[class~="back"],[class$="-back"],[class*="-back "],[aria-label^="Back to"]';
  api.tap = function (e) {   // called by theme.js, first in line
    if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a || (a.target && a.target !== '_self') || a.hasAttribute('download')) return;
    var u; try { u = new URL(a.href, L.href); } catch (x) { return; }
    if (u.origin !== L.origin || !/^https?:$/.test(u.protocol)) return;
    edge = 0;
    var to = norm(u.pathname), tab = !!a.closest('.tabbar'), back = !tab && a.matches(BACK);
    if (to === HERE) {
      if (tab && !u.hash && !L.hash && W.scrollY > 40) { mine(e); W.scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' }); }
      return;
    }
    put('oly.go', { k: tab ? 'tab' : back ? 'pop' : 'push', to: to, t: Date.now() });
    if (back && u.search === '' && cameFrom(to)) {
      mine(e);
      var gone = false; W.addEventListener('pagehide', function () { gone = true; }, { once: true });
      history.back();
      setTimeout(function () { if (!gone && norm(L.pathname) === HERE) L.href = a.href; }, 900);
    }
  };
  function mine(e) { e.preventDefault(); e.stopImmediatePropagation(); }

  /* ---- the scroll place */
  var KEY = HERE + L.search;
  function save() {
    var m = get('oly.y') || {}, ks = Object.keys(m);
    if (ks.length > 40) { ks.sort(function (p, q) { return m[p][1] - m[q][1]; }); delete m[ks[0]]; }
    m[KEY] = [Math.round(W.scrollY), Date.now()]; put('oly.y', m);
  }
  function restore() {
    if (nt === 'reload' || (L.hash && nt !== 'back_forward')) return;
    if (nt !== 'back_forward' && api.kind !== 'pop' && api.kind !== 'tab') return;
    var r = (get('oly.y') || {})[KEY], end = Date.now() + 2000, stop = false, t = 0;
    if (!r || r[0] < 8 || Date.now() - r[1] > KEEP) return;
    // cards that arrive late above his place must not push it down (Money, Agency: 300 to 375 px too low): no scroll anchoring while the page settles
    var still = function () { H.style.removeProperty('overflow-anchor'); };
    H.style.setProperty('overflow-anchor', 'none'); setTimeout(still, 2000);
    ['touchstart', 'wheel', 'keydown', 'pointerdown'].forEach(function (n) { W.addEventListener(n, still, { passive: true, capture: true, once: true }); });
    var quit = function () { stop = true; clearTimeout(t); ['touchstart', 'wheel', 'keydown', 'pointerdown'].forEach(function (n) { W.removeEventListener(n, quit, true); }); };
    ['touchstart', 'wheel', 'keydown', 'pointerdown'].forEach(function (n) { W.addEventListener(n, quit, { passive: true, capture: true }); });
    var go = function () {   // again while the page still grows (cards drawn from data), until he touches it
      if (stop) return;
      var max = H.scrollHeight - W.innerHeight, y = Math.min(r[0], max);
      if (y > 0 && Math.abs(W.scrollY - y) > 2) W.scrollTo({ top: y, behavior: 'instant' });
      if (Date.now() < end && max < r[0]) t = setTimeout(go, 50); else quit();
    };
    go();
  }
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', restore); else restore();
  W.addEventListener('pagehide', function () { save(); if (swiped()) put('oly.go', { k: 'none', t: Date.now() }); });
  W.addEventListener('pageshow', function (e) { if (e.persisted) { var t = get('oly.trail'); if (t && t.l) T = t; len0 = history.length; edge = 0; step(true); } });
  api.trail = function () { return T; };
})();

/* UNDER THE THUMB (t-feel, 2026-12-25): press states and sheets that follow the finger, on every page. Loaded by theme.js, no page edits.
 *   press  anything he can tap answers in the next frames (30 ms): it sinks a little (big cards less), and comes back when the finger lifts or the
 *          finger starts to scroll. A fast tap still shows it. Uses the `scale` property, so a page's own transform is never touched. A card
 *          that depth.js tips (data-press) keeps that one. The empty touchstart listener is what makes iPhone Safari run the pages' own
 *          :active styles at all.
 *   sheet  a bottom sheet comes up from the edge, follows the finger down and closes on a flick or past a third of its height, else
 *          springs back. It closes through the page's OWN close button (or Escape), so the page's state is always right. Knows: .sheet,
 *          dialog.sheet, .cr-sheet (not the Scout's stone sheet, which has its own pull). A scrolled sheet scrolls first.
 * Reduced motion: the press is a short dim, sheets open and close at once (the pull still works). Test browsers: no motion.
 * window.OlyFeel = { press, sheets } counters for tests/test_feel.py. */
(function () {
  'use strict';
  var W = window, D = document, H = D.documentElement;
  if (W.OlyFeel) return;
  var F = W.OlyFeel = { press: 0, sheets: 0 };
  D.addEventListener('touchstart', function () { /* turns :active on in iPhone Safari */ }, { passive: true });
  if (typeof Element === 'undefined' || !Element.prototype.animate || !Element.prototype.closest) return;
  var bot = navigator.webdriver === true, EASE = 'cubic-bezier(.32,.72,0,1)', BACK = 'cubic-bezier(.2,.8,.2,1)';
  function calm() { try { return W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } }

  /* the bottom bar on the Renaissance pages drawn without one (chrome.js, its BARE list) */
  if (/\/renaissance\/(personal|portfolio|night)\.html$/.test(W.location.pathname) && !W.OlyChrome) {
    var self = D.querySelector('script[src*="feel.js"]'), cs = D.createElement('script');
    cs.src = new URL('./', self ? self.src : W.location.href).href + 'chrome.js?v=24'; (D.head || H).appendChild(cs);
  }

  /* ---------------------------------------------------------------- press */
  var TAP = 'a[href],button,summary,[role="button"],[role="tab"],[role="switch"],[role="menuitem"],[role="option"],[role="link"],label.btn,[data-tap]';
  var NOT = '[data-nopress],[disabled],[aria-disabled="true"],canvas,input,select,textarea,.w-face,.w-tuck';   /* Home's card stack moves by itself */
  var SCALE = W.CSS && CSS.supports && CSS.supports('scale', '.97'), P = null, tilt = '';
  try { var ds = D.querySelector('script[data-press]'); tilt = ds && W.OlyDepth && W.OlyDepth.on ? ds.getAttribute('data-press') : ''; } catch (e) { /* */ }
  function look(el) {
    var r = el.getBoundingClientRect(), c = W.getComputedStyle(el), flat = calm() || !SCALE || c.display === 'inline';
    if (!r.width || !r.height) return null;
    var big = Math.max(r.width, r.height * 1.6), s = big > 300 ? .982 : big > 140 ? .97 : .94;
    return flat ? [{ opacity: c.opacity }, { opacity: String(+c.opacity * .62) }] : [{ scale: '1', opacity: c.opacity }, { scale: String(s), opacity: String(+c.opacity * .86) }];
  }
  function sink(p) {
    if (p.a || !p.el.isConnected) return;
    var k = look(p.el); if (!k) return;
    try { p.k = k; p.at = Date.now(); p.a = p.el.animate(k, { duration: 80, easing: 'ease-out', fill: 'forwards' }); p.a.currentTime = 16; F.press++; } catch (e) { p.a = null; }
  }
  function rise(p) {
    if (!p.a) return;
    try { var a = p.a; p.a = null; a.cancel(); p.el.animate([p.k[1], p.k[0]], { duration: 220, easing: BACK }); } catch (e) { /* */ }
  }
  function off(tap) {
    var p = P; P = null; if (!p) return;
    cancelAnimationFrame(p.t);
    if (tap && !p.a) sink(p);                                            /* a tap faster than those two frames */
    if (p.a) setTimeout(function () { rise(p); }, tap ? Math.max(0, 90 - (Date.now() - p.at)) : 0);
  }
  function down(e) {
    if (bot || e.isPrimary === false || (e.pointerType === 'mouse' && e.button !== 0)) return;
    var el = e.target && e.target.closest ? e.target.closest(TAP) : null;
    if (!el || el.closest(NOT) || (tilt && el.matches(tilt))) return;
    off(false);
    var p = P = { el: el, x: e.clientX, y: e.clientY, a: null, t: 0, at: 0, k: null };
    if (el.closest('.tabbar,.oc-top,dialog')) sink(p);                     /* nothing scrolls there: at once */
    else p.t = requestAnimationFrame(function () { p.t = requestAnimationFrame(function () { if (P === p) sink(p); }); });
    /* two frames, so a scroll that starts on it moves first. Frames, not a timer: Chrome holds timers back 100 ms after a touch */
  }
  var opt = { passive: true, capture: true };
  D.addEventListener('pointerdown', down, opt);
  D.addEventListener('pointermove', function (e) { if (P && (Math.abs(e.clientX - P.x) > 10 || Math.abs(e.clientY - P.y) > 10)) off(false); }, opt);
  D.addEventListener('pointerup', function () { off(true); }, opt);
  D.addEventListener('pointercancel', function () { off(false); }, opt);
  W.addEventListener('pagehide', function () { off(false); });
  W.addEventListener('blur', function () { off(false); });

  /* ---------------------------------------------------------------- sheets */
  var SHEET = '.sheet,.cr-sheet:not(.cr-ob)', INNER = '.sheet-in,.sheet-box,.panel,.cr-in,[role="dialog"]';
  function panelOf(s) { return s.matches('dialog') ? s : s.querySelector(INNER) || s; }
  function veilOf(s, p) { return p !== s ? s.querySelector('.scrim') : D.getElementById('veil'); }
  function docked(p) { var r = p.getBoundingClientRect(); return r.height > 0 && r.bottom > W.innerHeight - 40 && r.width > 200; }
  function closeIt(s) {
    var b = s.querySelector('[data-close],#sheetClose,#shClose,#cClose,.oly-close,.cr-x,button[aria-label^="Close"],[data-oly-cue="close"]');
    if (!b) { var all = s.querySelectorAll('button'); for (var i = 0; i < all.length && !b; i++) if (/^\s*(Close|Cancel|Done|×)\s*$/.test(all[i].textContent)) b = all[i]; }
    if (b && !b.disabled) b.click();
    if (isOpen(s)) (D.activeElement || D.body).dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }));
  }
  function isOpen(s) { return s.matches('dialog') ? s.open : !s.hidden; }

  var st = D.createElement('style');
  st.textContent = '.feel-out[hidden]{display:var(--feel-d,block)!important;pointer-events:none!important}'
    + ':is(.sheet,.cr-sheet) :is(.sheet-in,.sheet-box,.panel,.cr-in),.sheet{overscroll-behavior:contain}';
  (D.head || H).appendChild(st);

  function enter(s) {
    var p = panelOf(s);
    s.classList.remove('feel-out');
    p.getAnimations().forEach(function (a) { if (a.id === 'feel') a.cancel(); });
    if (bot || calm()) return;
    if (!docked(p)) return;
    p.getAnimations().forEach(function (a) { if (a.animationName) a.cancel(); });      /* one entrance, not the page's small rise plus this */
    p.animate([{ translate: '0 100%' }, { translate: '0 0' }], { duration: 320, easing: EASE, id: 'feel' });
    var v = veilOf(s, p); if (v) v.animate([{ opacity: 0 }, { opacity: getComputedStyle(v).opacity }], { duration: 240, easing: 'ease-out' });
    F.sheets++;
  }
  var pulled = null;                                                     /* the sheet a finger just threw down: it is already away */
  function leave(s) {
    if (bot || calm() || pulled === s) return;
    var d = s.getAttribute('data-feel-d'), p = panelOf(s); if (!d) return;
    s.style.setProperty('--feel-d', d); s.classList.add('feel-out');
    if (!docked(p)) { s.classList.remove('feel-out'); return; }
    var a = p.animate([{ translate: '0 0' }, { translate: '0 100%' }], { duration: 230, easing: EASE, fill: 'forwards', id: 'feel' });
    if (p !== s) s.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 230, easing: 'ease-out' });
    a.onfinish = function () { s.classList.remove('feel-out'); a.cancel(); };
  }
  if (typeof MutationObserver === 'function') {
    new MutationObserver(function (ms) {
      for (var i = 0; i < ms.length; i++) {
        var s = ms[i].target; if (!s.matches || !s.matches(SHEET) || s.matches('dialog')) continue;
        if ((ms[i].oldValue !== null) === s.hidden) continue;             /* set to what it already was */
        if (s.hidden) leave(s); else { s.setAttribute('data-feel-d', getComputedStyle(s).display); enter(s); }
      }
    }).observe(H, { subtree: true, attributes: true, attributeFilter: ['hidden'], attributeOldValue: true });
  }

  /* the pull */
  var G = null;
  function scrolled(t, p) { for (var n = t; n && n.nodeType === 1; n = n.parentElement) { if (n.scrollTop > 0) return true; if (n === p) break; } return false; }
  D.addEventListener('touchstart', function (e) {
    G = null;
    if (e.touches.length !== 1 || !e.target.closest) return;
    var s = e.target.closest(SHEET); if (!s || !isOpen(s)) return;
    var p = panelOf(s);
    if (!p.contains(e.target) || !docked(p) || e.target.closest('input[type="range"],select,textarea,canvas,[data-nodrag]')) return;
    var t = e.touches[0];
    G = { s: s, p: p, v: veilOf(s, p), t: e.target, x: t.clientX, y: t.clientY, on: false, dy: 0, h: p.getBoundingClientRect().height, pts: [], raf: 0 };
    D.addEventListener('touchmove', pull, { passive: false });
  }, { passive: true });
  function pull(e) {
    var g = G; if (!g) return;
    var t = e.touches[0], dx = t.clientX - g.x, dy = t.clientY - g.y;
    if (!g.on) {
      if (Math.abs(dx) < 6 && Math.abs(dy) < 6) return;
      if (dy <= 0 || Math.abs(dx) > dy || scrolled(g.t, g.p) || !e.cancelable) { drop(); return; }   /* a scroll or a sideways swipe: leave it alone */
      g.on = true; g.y = t.clientY; dy = 0; off(false);
      g.p.getAnimations().forEach(function (a) { a.cancel(); });
      g.p.style.willChange = 'translate';
    }
    e.preventDefault();
    g.dy = dy > 0 ? dy : dy / 8; g.pts.push([e.timeStamp, t.clientY]); if (g.pts.length > 6) g.pts.shift();
    if (!g.raf) g.raf = requestAnimationFrame(function () { g.raf = 0; if (!g.on) return; g.p.style.translate = '0 ' + g.dy.toFixed(1) + 'px'; if (g.v) g.v.style.opacity = String(Math.max(0, 1 - Math.max(0, g.dy) / g.h)); });
  }
  function drop() { D.removeEventListener('touchmove', pull); G = null; }
  function let_go(e) {
    var g = G; if (!g) return; drop();
    if (!g.on) return;
    g.on = false; cancelAnimationFrame(g.raf);
    var a = g.pts[0], b = g.pts[g.pts.length - 1], v = a && b && b[0] > a[0] && e.timeStamp - b[0] < 80 ? (b[1] - a[1]) / (b[0] - a[0]) : 0;   /* px per ms */
    var go = e.type === 'touchend' && g.dy > 12 && (v > .55 || (g.dy > Math.max(90, g.h * .33) && v > -.2));
    var p = g.p, from = '0 ' + g.dy.toFixed(1) + 'px', ms = calm() || bot ? 1 : go ? Math.max(120, Math.min(260, (g.h - g.dy) / Math.max(v, 1.4))) : 300;
    var an = p.animate([{ translate: from }, { translate: go ? '0 ' + Math.ceil(g.h + 20) + 'px' : '0 0' }], { duration: ms, easing: go ? 'cubic-bezier(.25,.6,.4,1)' : EASE, fill: 'forwards', id: 'pull' });
    if (g.v) g.v.animate([{ opacity: g.v.style.opacity || 1 }, { opacity: go ? 0 : 1 }], { duration: ms, easing: 'ease-out' });
    an.onfinish = function () {
      if (go) { pulled = g.s; closeIt(g.s); }
      setTimeout(function () { an.cancel(); p.style.translate = p.style.willChange = ''; if (g.v) g.v.style.opacity = ''; pulled = null; }, 0);
    };
  }
  D.addEventListener('touchend', let_go, { passive: true });
  D.addEventListener('touchcancel', let_go, { passive: true });
})();
