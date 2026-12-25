/* DASHBOARD INTROS (owner 2026-12-17: "I also want an intro specific to each dashboard ... we need a really well made one for planner,
 * Jarvis, and trading"). One classic script at the TOP of <body> (not deferred, so the cover is up before the page's first paint):
 *   <script src="intro.js?v=6" data-intro="intros/trading-b.html" data-intro-id="trading"></script>
 * It plays that intro full screen in a frame over the page the first time the tab opens after the app is launched (sessionStorage;
 * data-intro-every = every open, like the Data room). The intro is one of renaissance/intros/*.html: it posts {dr:'intro-start'} on its
 * first drawn frame and {dr:'intro-done', id} when it ends (the end, three quick taps, Esc, Reduce Motion, no WebGL), both to location.origin.
 * Owner 2026-12-18: nothing on screen says skip (no button, no hint, not even the frame's title); three quick taps skip silently.
 * Until intro-start the cover is the page's own background colour (so the page never flashes first); then it turns transparent, because
 * every intro draws its own background and dissolves itself into the page underneath at the end. On intro-done the frame fades (0.35 s)
 * and is removed. A frame that never starts gives the page back after 3.5 s; nothing holds the page past 9 s.
 * Off: ?intro=0, Reduce Motion, the still perf tier (OlyPerf), offline, framed pages, test browsers (unless ?intro=1). Lead 12-18: NOT
 * the Settings switches (Intros off / battery saver 'oly.intro', 3D Off 'jfx') - the owner asked for these films on every dashboard on
 * 12-17 and a switch set long ago must not silently hide them (to honour them later: add ls('oly.intro') === 'off' to the off test).
 * The intro gets the page's theme (theme.js data-scheme: ?theme=light|dark), so a light page gets the light ending.
 * A film (owner 12-25: intros/film.html?f=<tab>, five videos) is black from its first to its last picture, so its cover is black from the
 * tap on, past the screen's edges, and stays black until the fade (no light bar at the top or bottom, as on Home and the Data tab).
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
  var still = !!(W.OlyPerf && W.OlyPerf.tier === 'off');
  if (q !== '1' && (framed || rm || still || navigator.webdriver || navigator.onLine === false)) return;
  var KEY = 'oly.intro.' + id;
  /* ONE TIME ONLY (owner 12-22): once per app open through renaissance/once.js (OlyOnce, loaded in <head>), never again on a Back,
     a swipe back, the tab bar or a return from a hub; the old 'oly.intro.<id>' key is still read so a film seen before this update
     does not play twice. A page back from the phone's back/forward cache never runs this script again. */
  if (q !== '1' && !every) {
    var O = W.OlyOnce, was = false;
    try { was = !!W.sessionStorage.getItem(KEY); W.sessionStorage.setItem(KEY, '1'); } catch (e) { /* storage blocked */ }
    if (O) { if (!O.first('intro:' + id) || was) return; }
    else if (was) return;
  }

  var theme = d.getAttribute('data-scheme') === 'light' ? 'light' : 'dark';
  var css = document.createElement('style');
  css.textContent = '.oly-intro{position:fixed;inset:0;z-index:2147483000;background:var(--oly-intro-bg);transition:opacity .35s cubic-bezier(.215,.61,.355,1);touch-action:manipulation}'
    + '.oly-intro.is-on{background:transparent}.oly-intro.is-out{opacity:0;pointer-events:none}'
    + '.oly-intro iframe{position:absolute;inset:0;width:100%;height:100%;border:0;display:block;background:transparent;color-scheme:normal}'
    + '@media (prefers-reduced-motion:reduce){.oly-intro{transition:none}}';
  var film = /(?:^|\/)film\.html/.test(src);
  if (film) css.textContent += '.oly-intro.is-film,.oly-intro.is-film.is-on,.oly-intro.is-film iframe{background:#000}'
    + '.oly-intro.is-film::before{content:"";position:absolute;left:0;right:0;top:-160px;bottom:-160px;background:#000}'
    + '.oly-intro.is-film{transition-duration:.5s}html.oly-intro-on.oly-film-on,html.oly-intro-on.oly-film-on body{background:#000 !important}';
  (document.head || d).appendChild(css);

  var box = document.createElement('div'), fr = document.createElement('iframe'), done = false, began = false;
  box.className = film ? 'oly-intro is-film' : 'oly-intro';
  var bg = theme === 'light' ? '#FFFFFF' : '#000000';
  try {   // the page's own background (its stylesheets are in by now), so the cover is the page's colour to the shade
    var c = getComputedStyle(document.body || d).backgroundColor, m = /rgba?\((\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,\s/]+([\d.]+))?\)/.exec(c || '');
    if (m && (m[4] === undefined || +m[4] >= 0.99)) bg = c;
  } catch (e) { /* */ }
  box.style.setProperty('--oly-intro-bg', bg);
  fr.title = 'Intro';
  fr.setAttribute('allowtransparency', 'true');
  fr.src = src + (src.indexOf('?') < 0 ? '?' : '&') + 'theme=' + theme;
  box.appendChild(fr);
  (document.body || d).appendChild(box);
  d.classList.add('oly-intro-on'); if (film) d.classList.add('oly-film-on');
  function end() {
    if (done) return; done = true;
    W.removeEventListener('message', on);
    d.classList.remove('oly-intro-on'); d.classList.remove('oly-film-on');
    box.classList.add('is-out');
    setTimeout(function () { try { box.remove(); } catch (e) { /* */ } }, film ? 600 : 450);
  }
  function on(e) {
    if (e.source !== fr.contentWindow || e.origin !== location.origin || !e.data || typeof e.data !== 'object') return;
    if (e.data.dr === 'intro-start') { began = true; box.classList.add('is-on'); }
    else if (e.data.dr === 'intro-done') end();
  }
  W.addEventListener('message', on);
  W.addEventListener('pageshow', function (e) { if (e.persisted) end(); });   // left mid-film, then Back: the phone's cache would play the rest over the page
  setTimeout(function () { if (!began) end(); }, 3500);
  setTimeout(end, 9000);
  W.OlyIntro = { skip: end };
})();
