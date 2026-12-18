/* DASHBOARD INTROS (owner 2026-12-17: "I also want an intro specific to each dashboard ... we need a really well made one for planner,
 * Jarvis, and trading"). One classic script at the TOP of <body> (not deferred, so the cover is up before the page's first paint):
 *   <script src="intro.js?v=1" data-intro="intros/trading-b.html" data-intro-id="trading"></script>
 * It plays that intro full screen in a frame over the page the first time the tab opens after the app is launched (sessionStorage;
 * data-intro-every = every open, like the Data room). The intro is one of renaissance/intros/*.html: it posts {dr:'intro-start'} on its
 * first drawn frame and {dr:'intro-done', id} when it ends (the end, a tap, Skip, Reduce Motion, no WebGL), both to location.origin.
 * Until intro-start the cover is the page's own background colour (so the page never flashes first); then it turns transparent, because
 * every intro draws its own background and dissolves itself into the page underneath at the end. On intro-done the frame fades (0.35 s)
 * and is removed. A frame that never starts gives the page back after 3.5 s; nothing holds the page past 9 s.
 * Off: ?intro=0, Reduce Motion, the still perf tier (OlyPerf, or its own switches when the page has no OlyPerf: 3D Off / effects off),
 * the Settings switch "Intros" off (localStorage 'oly.intro' = 'off', as the app intros), offline, framed pages, test browsers (unless
 * ?intro=1). The intro gets the page's theme (theme.js data-scheme: ?theme=light|dark), so a light page gets the light ending.
 * While it plays, <html> has the class oly-intro-on (a page may hold back work nobody sees under it). Never throws. */
(function () {
  'use strict';
  var me = document.currentScript, W = window, d = document.documentElement;
  if (!me) return;
  var src = me.getAttribute('data-intro'), id = me.getAttribute('data-intro-id') || src, every = me.hasAttribute('data-intro-every');
  if (!src) return;
  var q = (location.search.match(/[?&]intro=([01])(?:&|$)/) || [])[1];
  if (q === '0') return;
  var framed = false; try { framed = W.top !== W; } catch (e) { framed = true; }
  var rm = false; try { rm = W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
  var ls = function (k) { try { return String(W.localStorage.getItem(k) || '').replace(/"/g, ''); } catch (e) { return ''; } };
  /* the still tier: OlyPerf's own verdict, or (the tab pages load no OlyPerf) the same switches it reads: 3D Off, effects off */
  var still = !!(W.OlyPerf && W.OlyPerf.tier === 'off') || ls('jfx') === 'off' || ls('oly.fx') === 'off';
  var switchedOff = ls('oly.intro') === 'off';          // Settings: Intros off (and the battery saver), as the app intros
  if (q !== '1' && (framed || rm || still || switchedOff || navigator.webdriver || navigator.onLine === false)) return;
  var KEY = 'oly.intro.' + id;
  if (q !== '1' && !every) { try { if (W.sessionStorage.getItem(KEY)) return; W.sessionStorage.setItem(KEY, '1'); } catch (e) { /* storage blocked: play */ } }

  var theme = d.getAttribute('data-scheme') === 'light' ? 'light' : 'dark';
  var css = document.createElement('style');
  css.textContent = '.oly-intro{position:fixed;inset:0;z-index:2147483000;background:var(--oly-intro-bg);transition:opacity .35s cubic-bezier(.215,.61,.355,1)}'
    + '.oly-intro.is-on{background:transparent}.oly-intro.is-out{opacity:0;pointer-events:none}'
    + '.oly-intro iframe{position:absolute;inset:0;width:100%;height:100%;border:0;display:block;background:transparent;color-scheme:normal}'
    + '@media (prefers-reduced-motion:reduce){.oly-intro{transition:none}}';
  (document.head || d).appendChild(css);

  var box = document.createElement('div'), fr = document.createElement('iframe'), done = false, began = false;
  box.className = 'oly-intro';
  var bg = theme === 'light' ? '#FFFFFF' : '#000000';
  try {   // the page's own background (its stylesheets are in by now), so the cover is the page's colour to the shade
    var c = getComputedStyle(document.body || d).backgroundColor, m = /rgba?\((\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,\s/]+([\d.]+))?\)/.exec(c || '');
    if (m && (m[4] === undefined || +m[4] >= 0.99)) bg = c;
  } catch (e) { /* */ }
  box.style.setProperty('--oly-intro-bg', bg);
  fr.title = 'Intro: tap to skip';
  fr.setAttribute('allowtransparency', 'true');
  fr.src = src + (src.indexOf('?') < 0 ? '?' : '&') + 'theme=' + theme;
  box.appendChild(fr);
  (document.body || d).appendChild(box);
  d.classList.add('oly-intro-on');
  function end() {
    if (done) return; done = true;
    W.removeEventListener('message', on);
    d.classList.remove('oly-intro-on');
    box.classList.add('is-out');
    setTimeout(function () { try { box.remove(); } catch (e) { /* */ } }, 450);
  }
  function on(e) {
    if (e.source !== fr.contentWindow || e.origin !== location.origin || !e.data || typeof e.data !== 'object') return;
    if (e.data.dr === 'intro-start') { began = true; box.classList.add('is-on'); }
    else if (e.data.dr === 'intro-done') end();
  }
  W.addEventListener('message', on);
  setTimeout(function () { if (!began) end(); }, 3500);
  setTimeout(end, 9000);
  W.OlyIntro = { skip: end };
})();
