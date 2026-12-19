/* LIGHT / DARK SWITCH (owner 2026-12-17: "top corner we have a button to change to light / dark mode on each page").
 * ONE choice for the whole app: localStorage 'ren.theme' = 'light' | 'dark'. Until the owner taps, each page keeps its own
 * default: <html data-theme-default="light"> (planner, agency), else dark. Loaded in <head> WITHOUT defer, before the
 * stylesheets, so the first paint is already right (no flash). Sets <html data-theme> + data-scheme + color-scheme; the theme
 * files style :root[data-theme="light"] / :root[data-theme="dark"]. A page that owns data-theme for something else (JARVIS:
 * "agora") marks <html data-theme-own> and styles :root[data-scheme="light"] instead.
 * The button: 44 x 44, sun in dark mode (tap = light), moon in light mode (tap = dark), aria-label says what a tap does.
 * It goes into the page's [data-theme-slot] (its header, top right) or, with no slot, floats top right under the safe area.
 * Pages can colour it with --thm-ink / --thm-line / --thm-bg. Other open pages follow at once (storage event); framed
 * pages (intros, the data room) get ?theme= from their parent instead and show no button. window.OlyTheme = {get, set,
 * toggle}. Never throws: with storage blocked the switch still works for the page you are on. */
(function () {
  'use strict';
  var K = 'ren.theme', d = document.documentElement, W = window;
  var framed = false; try { framed = W.top !== W; } catch (e) { framed = true; }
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
      if (d.classList.contains('forge-on')) c = '#000000';   // the app-open film (forge.js) is black: so are the phone's bars around it (owner 12-18 PM: no white bars)
      var x = /rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)/.exec(c);   // as #RRGGBB, the way the pages write it (#FAFAFA, #000000)
      if (x) c = '#' + [x[1], x[2], x[3]].map(function (v) { return ('0' + (+v).toString(16)).slice(-2); }).join('').toUpperCase();
      m.setAttribute('content', c);
    } catch (e) { /* */ }
  }
  function apply(t) {
    if (!d.hasAttribute('data-theme-own')) d.setAttribute('data-theme', t);   // JARVIS keeps its own data-theme ("agora"): it reads data-scheme
    d.setAttribute('data-scheme', t);
    d.style.colorScheme = t;
    if (document.body) { paintMeta(); setTimeout(paintMeta, 60); setTimeout(paintMeta, 480); }   // again once the page's colour transition (even the 1 ms reduced-motion one) is over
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
        if (vt.ready) vt.ready.catch(function () { /* skipped: a newer animation took over, the switch itself still happened */ }); return; } catch (e) { d.classList.remove('thm-vt'); }
    }
    apply(t);
  }
  function toggle() { set(d.getAttribute('data-scheme') === 'light' ? 'dark' : 'light'); }
  W.OlyTheme = { get: function () { return d.getAttribute('data-scheme') || get(); }, set: set, toggle: toggle, paint: paintMeta };   /* paint: the bar colour again (forge.js, after its film) */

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
    /* Home Screen app: the status bar is "black-translucent" (white clock and battery over the page). On a light page they would vanish,
       so a strip in the page's ink sits under them (only in the installed app, only in light mode). Never over a full-screen intro (Home's
       film html.forge-on, a dashboard's html.oly-intro-on): it was the white bar across the top of the black film (owner 12-18 PM) */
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
