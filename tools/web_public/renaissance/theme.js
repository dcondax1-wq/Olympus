/* LIGHT / DARK SWITCH (owner 2026-12-17). ONE choice for the whole app: localStorage 'ren.theme'; until he taps, the page's own default
 * (<html data-theme-default="light">, else dark). In <head>, NOT deferred, before the stylesheets: no flash. Sets data-theme + data-scheme +
 * color-scheme; a page that owns data-theme marks <html data-theme-own> and styles data-scheme. The 44 px button goes into
 * [data-theme-slot], else floats top right (--thm-ink / --thm-line / --thm-bg). Framed pages take ?theme= and show no button.
 * window.OlyTheme = {get, set, toggle}. Never throws; storage blocked: this page still switches. */
(function () {
  'use strict';
  var K = 'ren.theme', d = document.documentElement, W = window;
  var framed = false; try { framed = W.top !== W; } catch (e) { framed = true; }
  if (framed) document.documentElement.setAttribute('data-oc-framed', '');   // inside JARVIS / a hub: chrome.css leaves no room for a tab bar (chrome.js may not load there)
  function stored() { try { var v = W.localStorage.getItem(K); return v === 'light' || v === 'dark' ? v : null; } catch (e) { return null; } }
  function fromUrl() { var m = /[?&]theme=(light|dark)(&|$)/.exec(location.search); return m ? m[1] : null; }
  function dflt() { return d.getAttribute('data-theme-default') === 'light' ? 'light' : 'dark'; }
  var mem = null;   // the choice when storage is blocked
  function get() { return fromUrl() || stored() || mem || dflt(); }

  function paintMeta() {
    try {
      var m = document.querySelector('meta[name="theme-color"]'), b = document.body;
      if (!m || !b) return;
      var c = getComputedStyle(b).backgroundColor;
      if (!c || c === 'transparent' || /rgba\(.*,\s*0\)$/.test(c)) c = d.getAttribute('data-scheme') === 'light' ? '#FFFFFF' : '#000000';
      if (d.classList.contains('forge-on')) c = '#000000';   // the app-open film is black, so are the bars around it
      var x = /rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)/.exec(c);   // as #RRGGBB
      if (x) c = '#' + [x[1], x[2], x[3]].map(function (v) { return ('0' + (+v).toString(16)).slice(-2); }).join('').toUpperCase();
      m.setAttribute('content', c);
    } catch (e) { /* */ }
  }
  var still = 0;
  function apply(t) {
    if (d.getAttribute('data-scheme') !== t && document.body) {   // every colour in one frame
      d.classList.add('thm-now'); clearTimeout(still); still = setTimeout(function () { d.classList.remove('thm-now'); }, 90);
    }
    if (!d.hasAttribute('data-theme-own')) d.setAttribute('data-theme', t);   // JARVIS keeps its own data-theme
    d.setAttribute('data-scheme', t);
    d.style.colorScheme = t;
    if (document.body) { paintMeta(); setTimeout(paintMeta, 60); setTimeout(paintMeta, 480); }   // again after the page's colour transition
    var b = document.getElementById('thm-btn');
    if (b) label(b, t);
  }
  apply(get());

  function set(t) {
    if (t !== 'light' && t !== 'dark') return;
    mem = t;
    try { W.localStorage.setItem(K, t); } catch (e) { /* storage blocked: this page still switches */ }
    var reduce = false; try { reduce = W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
    if (!reduce && document.startViewTransition) {
      try { d.classList.add('thm-vt'); var vt = document.startViewTransition(function () { apply(t); });
        var off = function () { d.classList.remove('thm-vt'); }; vt.finished.then(off, off);
        if (vt.ready) vt.ready.catch(function () { /* skipped */ }); return; } catch (e) { d.classList.remove('thm-vt'); }
    }
    apply(t);
  }
  function toggle() { set(d.getAttribute('data-scheme') === 'light' ? 'dark' : 'light'); }
  W.OlyTheme = { get: function () { return d.getAttribute('data-scheme') || get(); }, set: set, toggle: toggle, paint: paintMeta };   /* paint: for forge.js */

  W.addEventListener('storage', function (e) { if (e.key === K) apply(get()); });
  W.addEventListener('pageshow', function () { apply(get()); });   // back/forward cache: catch up with a switch made elsewhere

  var SUN = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">'
    + '<circle cx="12" cy="12" r="4.2"/><path d="M12 2.8v2.1M12 19.1v2.1M2.8 12h2.1M19.1 12h2.1M5.5 5.5 7 7M17 17l1.5 1.5M5.5 18.5 7 17M17 7l1.5-1.5"/></svg>';
  var MOON = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    + '<path d="M19.6 14.6A8 8 0 0 1 9.4 4.4a8 8 0 1 0 10.2 10.2Z"/></svg>';
  function label(b, t) {
    var to = t === 'light' ? 'dark' : 'light';
    b.setAttribute('aria-label', 'Switch to ' + to + ' mode');
    b.setAttribute('title', 'Switch to ' + to + ' mode');
    b.setAttribute('data-to', to);
    b.innerHTML = t === 'light' ? MOON : SUN;
  }
  var CSS = '.thm-btn{-webkit-appearance:none;appearance:none;flex:0 0 auto;width:44px;height:44px;padding:0;margin:0;border:0;'
    + 'background:transparent;color:var(--thm-ink,currentColor);display:inline-flex;align-items:center;justify-content:center;'
    + 'border-radius:22px;cursor:pointer;-webkit-tap-highlight-color:transparent;position:relative;touch-action:manipulation}'
    + '.thm-btn::before{content:"";position:absolute;inset:4px;border-radius:50%;border:1px solid var(--thm-line,rgba(128,128,128,.45));'
    + 'background:var(--thm-bg,transparent);transition:transform .16s cubic-bezier(.2,.8,.2,1)}'
    + '.thm-btn svg{position:relative;display:block}'
    + '.thm-btn:active::before{transform:scale(.92)}'
    + '.thm-btn:focus-visible{outline:2px solid var(--thm-focus,currentColor);outline-offset:2px}'
    + '.thm-float{position:fixed;z-index:70;top:calc(env(safe-area-inset-top,0px) + 8px);right:max(8px,env(safe-area-inset-right,0px))}'
    + '.thm-slot{display:inline-flex;align-items:center}'
    + 'html.thm-vt::view-transition-old(root),html.thm-vt::view-transition-new(root){animation-duration:.22s;animation-timing-function:ease-out}'
    + '@media print{.thm-btn{display:none}}'
    /* Home Screen app, light: an ink strip under the white clock and battery; never over a black film (forge-on, oly-intro-on) */
    + '@media (display-mode:standalone){html[data-scheme="light"]:not(.forge-on):not(.oly-intro-on)::after{content:"";position:fixed;z-index:2147483000;top:0;left:0;right:0;'
    + 'height:env(safe-area-inset-top,0px);background:var(--thm-sb,#111114);pointer-events:none}}';

  function mount() {
    paintMeta();
    if (framed || document.getElementById('thm-btn') || d.hasAttribute('data-theme-nobutton')) return;
    var st = document.createElement('style'); st.id = 'thm-css'; st.textContent = CSS; document.head.appendChild(st);
    var b = document.createElement('button');
    b.type = 'button'; b.id = 'thm-btn'; b.className = 'thm-btn';
    label(b, d.getAttribute('data-scheme') || get());   // data-scheme: JARVIS keeps data-theme="agora"
    b.addEventListener('click', function (e) { e.preventDefault(); toggle(); });
    var slot = document.querySelector('[data-theme-slot]');
    if (slot) slot.appendChild(b); else { b.classList.add('thm-float'); document.body.appendChild(b); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
})();

/* GETTING AROUND (t-feel 12-25): only what must run before the first paint; the full note and the rest: feel.js. Test: test_feel. */
(function () {
  'use strict';
  var W = window, D = document, H = D.documentElement, L = location;
  if (W.OlyTravel) return;
  try { if (W.top !== W) return; } catch (e) { return; }
  function get(k) { try { return JSON.parse(W.sessionStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function norm(p) { return String(p || '').replace(/\/index\.html$/, '/'); }
  var HERE = norm(L.pathname), bot = navigator.webdriver === true;

  /* how this page was reached */
  var nt = ''; try { nt = (performance.getEntriesByType('navigation')[0] || {}).type || ''; } catch (e) { /* no timing API */ }
  function forward() {   // Safari 26+, Chrome
    try { var a = W.navigation && W.navigation.activation; return !!(a && a.navigationType === 'traverse' && a.from && a.entry && a.from.index < a.entry.index); } catch (e) { return false; }
  }
  function reached(traverse) {
    var g = get('oly.go'); try { W.sessionStorage.removeItem('oly.go'); } catch (e) { /* */ }
    var fresh = g && Date.now() - g.t < 9000;
    if (fresh && g.k === 'none') return 'none';
    if (traverse) return forward() ? 'push' : 'pop';
    return fresh && g.to === HERE ? g.k : nt === 'reload' ? 'none' : 'fade';
  }
  var api = W.OlyTravel = { kind: reached(nt === 'back_forward'), nt: nt, forward: forward, norm: norm, trail: function () { return null; } };

  /* ---- the slide */
  var EASE = 'cubic-bezier(.32,.72,0,1) ', A = ':root:active-view-transition-type(', O = ')::view-transition-old(root)', N = ')::view-transition-new(root)';
  var calm = false; try { calm = W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
  var css = '@view-transition{navigation:auto}'
    + 'html{-webkit-tap-highlight-color:transparent}'
    + 'html.thm-now,html.thm-now *,html.thm-now *::before,html.thm-now *::after{transition:none!important}'
    + '::view-transition{pointer-events:none}'
    + '::view-transition-group(rn-tabbar){animation-duration:0s;z-index:2}'
    + (/\/renaissance\/home\.html$/.test(L.pathname) ? '::view-transition-group(rn-tabbar){display:none}' : '')   // Home has no bar: the old one is gone at once, no grey smear
    // the big picture moves with its page: as a picture of its own it lay over the headline and the search bar until the slide ended
    + '.hs-hero>.hs-view{view-transition-name:none!important}'
    // a page shown as its negative (chrome.css): the held bar's picture is taken without that filter
    + ':root[data-oc]:not([data-oc-native]):is(:not([data-oc-base="light"])[data-scheme="light"],[data-oc-base="light"][data-scheme="dark"])::view-transition-new(rn-tabbar){filter:invert(1) hue-rotate(180deg)}';
  if (!calm) {
    var Z = 'both;mix-blend-mode:normal', P = A + 'oly-push', B = A + 'oly-pop', F = '{from{transform:translate3d(', G = '{to{transform:translate3d(', U = '-26%,0,0);opacity:.55}}';
    css += A + 'oly-push,oly-pop)::view-transition{background:#000}:root[data-scheme="light"]:active-view-transition-type(oly-push,oly-pop)::view-transition{background:#c9ccd3}'
      + P + O + '{animation:oly-uo .32s ' + EASE + Z + '}' + P + N + '{animation:oly-oi .32s ' + EASE + Z + '}'
      + B + O + '{animation:oly-oo .28s ' + EASE + Z + ';z-index:1}' + B + N + '{animation:oly-ui .28s ' + EASE + Z + '}'
      + '@keyframes oly-oi' + F + '100%,0,0)}}@keyframes oly-oo' + G + '100%,0,0)}}@keyframes oly-uo' + G + U + '@keyframes oly-ui' + F + U;
  }
  css += A + 'oly-fade' + O + ',' + A + 'oly-fade' + N + '{animation-duration:.14s;animation-timing-function:ease-out}';
  try { var st = D.createElement('style'); st.id = 'oly-travel'; st.textContent = css; (D.head || H).appendChild(st); } catch (e) { /* */ }

  var live = null, shown = false;
  /* A page not on the screen 4 s after its start (slow phone, slow line) is shown without the slide: the browser drops it, and its promise fails BEFORE pagereveal, which then comes without one. So it is
     taken here, as soon as this file runs. Exactly this one message is expected; any other failure still shows (tests/test_late_slide.cjs) */
  var slide = D.activeViewTransition;
  if (slide && slide.ready) slide.ready.catch(function (e) { if (!shown && !/Page already revealed/.test(e && e.message)) throw e; });
  W.addEventListener('pagereveal', function (e) {
    if (shown) api.kind = reached(true);   // the same page again: back from the back/forward cache
    shown = true;
    var v = e.viewTransition; if (!v) return;
    try {
      // once.js ends running entrances on a page seen before; the slide is none
      if (v.ready) v.ready.then(function () {
        D.getAnimations().forEach(function (a) { if (a.effect && /^::view-transition/.test(a.effect.pseudoElement || '')) a.finish = function () { /* */ }; });
      }, function () { /* skipped */ });
      if (v.finished) { live = v; var end = function () { live = null; }; v.finished.then(end, end); }
      if (api.kind === 'none' || H.classList.contains('forge-on') || H.classList.contains('oly-intro-on')) { v.skipTransition(); return; }
      if (v.types) { if (v.types.delete) v.types.delete('oly-warp'); v.types.add(calm || bot || (api.kind !== 'push' && api.kind !== 'pop') ? 'oly-fade' : 'oly-' + api.kind); }
    } catch (x) { /* a plain page load */ }
  });
  D.addEventListener('pointerdown', function () { if (live) { try { live.skipTransition(); } catch (e) { /* */ } } }, { passive: true, capture: true });

  /* names.js moves between pages itself and lets no later listener see the tap: ours is first */
  W.addEventListener('click', function (e) { if (api.tap) api.tap(e); }, true);

  /* the tool pages' frame (<html data-oc>) comes with the first paint; feel.js too on a way back */
  function load(f, wait) {
    try {
      var s = D.createElement('script'); s.src = new URL(f, base).href; s.async = true;
      if (wait && !D.body) s.setAttribute('blocking', 'render');
      (D.head || H).appendChild(s);
    } catch (e) { /* */ }
  }
  var base = (D.currentScript && D.currentScript.src) || L.href;
  if (H.hasAttribute('data-oc') && !D.body) load('chrome.js?v=39', true);
  load('feel.js?v=35', api.kind === 'pop' || api.kind === 'tab');
  /* JARVIS on every page (anywhere.js keeps the list without him), in an idle moment */
  function ask() { setTimeout(function () { (W.requestIdleCallback || setTimeout)(function () { load('../jarvis/anywhere.js?v=36'); }, { timeout: 3000 }); }, 700); }
  /* his work into his own Obsidian */
  if (!W.OLYMPUS_KEY && L.protocol !== 'file:') load('os/journal.js?v=4');
  if (D.readyState === 'complete') ask(); else W.addEventListener('load', ask);
})();
