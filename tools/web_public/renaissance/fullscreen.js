/* FULL SCREEN (day-w1211-dash-entry 2026-12-11, owner: "get that full screen mode in, I see the dcondax github one, I don't want to see that").
   iPhone Safari only goes full screen from a Home Screen icon (manifest.webmanifest + apple-mobile-web-app-capable on every page).
   1) marks Home as opened this launch (sessionStorage 'olympus.home.v1'), so ../jarvis/ never bounces back to Home;
   2) on an iPhone/iPad in Safari's browser (not standalone): one small dismissable hint, "Full screen: tap Share, then Add to Home Screen".
      Dismissed = localStorage 'olympus.a2hs.off2' (try/catch: private mode just shows it again next time). The key moved from 'olympus.a2hs.off'
      on 12-13 so the hint shows once more to a phone still opening the site in Safari (owner: "no safari search thing or GitHub").
   3) ALWAYS OPENS ON HOME (day-w1213-entry 2026-12-13, owner: "Make sure I open on the main page and not the wrong one when the app opens"):
      in the installed app only (standalone; never in a frame, never with ?stay=1): a fresh launch on any page but Home goes to Home
      ('olympus.home.v1' not set yet = iOS started the app on an old page), and so does coming back after 10+ minutes away
      (sessionStorage 'olympus.away.at', set when the app goes to the background). ../olympus/a11y.js does the same on every other page. */
(function () {
  var fresh = false, sa = false;
  try { fresh = !sessionStorage.getItem('olympus.home.v1'); sessionStorage.setItem('olympus.home.v1', '1'); } catch (e) { /* private mode */ }
  try {
    sa = navigator.standalone === true || !!(window.matchMedia && matchMedia('(display-mode: standalone)').matches);
    if (sa && window.top === window && !/[?&]stay=1/.test(location.search)) {
      var home = function () { if (!/\/home\.html$/.test(location.pathname)) { try { sessionStorage.setItem('ren.launch', '1'); } catch (e) {} location.replace('home.html'); } };   /* ren.launch: Home plays the intro (forge.js) */
      if (fresh) home();
      document.addEventListener('visibilitychange', function () {
        try {
          if (document.visibilityState === 'hidden') { sessionStorage.setItem('olympus.away.at', String(Date.now())); return; }
          var t = +sessionStorage.getItem('olympus.away.at') || 0;
          sessionStorage.removeItem('olympus.away.at');
          if (t && Date.now() - t >= 10 * 60 * 1000) home();
        } catch (e) { /* no storage */ }
      });
    }
  } catch (e) { /* never break a page */ }
  try {
    var n = navigator, ua = n.userAgent || '';
    var ios = /iPhone|iPod|iPad/.test(ua) || (n.platform === 'MacIntel' && n.maxTouchPoints > 1);
    if (!ios || sa || window.top !== window || /[?&]stay=1/.test(location.search)) return;
    try { if (localStorage.getItem('olympus.a2hs.off2')) return; } catch (e) { /* no storage: show it */ }
    var show = function () {
      if (document.getElementById('a2hs')) return;
      var st = document.createElement('style');
      st.textContent = '#a2hs{position:fixed;left:12px;right:12px;bottom:calc(env(safe-area-inset-bottom,0px) + 84px);z-index:70;max-width:460px;margin:0 auto;'
        + 'display:flex;align-items:center;gap:10px;padding:10px 10px 10px 14px;border-radius:16px;background:#121518;color:#eceff2;'
        + 'border:1px solid #3b3e41;box-shadow:0 0 18px rgba(122,125,128,.35),0 10px 30px rgba(0,0,0,.5);font:500 13px/1.35 Inter,-apple-system,system-ui,sans-serif}'
        + '#a2hs b{color:#4baff1;font-weight:600}#a2hs svg{flex:none;color:#4baff1}#a2hs span{flex:1}'
        + '#a2hs button{flex:none;width:32px;height:32px;border:0;border-radius:10px;background:rgba(122,125,128,.18);color:#eceff2;font:600 16px/1 system-ui;cursor:pointer}';
      if (document.documentElement.getAttribute('data-hs') === 'jarvis') st.textContent += '#a2hs{position:relative;left:0;right:0;bottom:0;z-index:1;margin:0 16px;pointer-events:auto;background:#08050F;border:0;border-radius:0;box-shadow:inset 0 0 0 1px rgba(168,85,247,.6);font:500 15px/1.2 Rajdhani,Inter,system-ui,sans-serif;padding:0 0 0 12px;gap:8px}#a2hs b{display:none}#a2hs svg{color:#C084FC}#a2hs button{width:44px;height:44px;background:none}html:not([data-jm=home]) #a2hs{display:none}';   /* on the JARVIS page it stands in the dock, over the line he types into, and covers nothing */
      document.head.appendChild(st);
      var d = document.createElement('div');
      d.id = 'a2hs'; d.setAttribute('role', 'note');
      d.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
        + '<path d="M12 3v12M8 7l4-4 4 4"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/></svg>'
        + '<span><b>Full screen:</b> tap Share, then Add to Home Screen, and open Olympus from that icon (delete any old one)</span><button type="button" aria-label="Hide this hint">×</button>';
      if (document.documentElement.getAttribute('data-hs') === 'jarvis') d.querySelector('span').textContent = 'Full screen: Share, then Add to Home Screen';
      d.querySelector('button').addEventListener('click', function () {
        try { localStorage.setItem('olympus.a2hs.off2', '1'); } catch (e) { /* private mode */ }
        if (d.parentNode) d.parentNode.removeChild(d);
      });
      var ask = document.documentElement.getAttribute('data-hs') === 'jarvis' && document.getElementById('ask');
      if (ask) ask.parentNode.insertBefore(d, ask); else document.body.appendChild(d);
    };
    if (document.body) show(); else document.addEventListener('DOMContentLoaded', show);
  } catch (e) { /* never break a page */ }
})();

/* 4) FAST TABS (12-13 night, owner: "a lot of lag when I switch screens"): once the page is up and idle,
   a) register the site's worker (../sw.js, scope = the whole site) when none controls this page, exactly as every kit app does
      (olympus/olympus.js afterLoad): a Home Screen app keeps its own storage, so an icon added fresh never had it, and every tab
      fetched every file again over the network; https only (never in tests on http://127.0.0.1);
   b) warm the likeliest next tabs once per launch (12-15: 3 tabs, idle-time only, each file once, never on saveData/2g/3g):
      fetch their pages and the scripts/styles they name, so the first tap is served from cache. */
(function () {
  try {
    if (window.top !== window) return;
    var idle = window.requestIdleCallback || function (f) { return setTimeout(f, 1200); };
    var go = function () {
      try {
        var sw = navigator.serviceWorker;
        if (sw && location.protocol === 'https:' && !sw.controller) {
          var base = new URL('../', location.href).href;
          sw.getRegistration(base).then(function (r) { return r || sw.register(base + 'sw.js'); }).catch(function () { return null; });
        }
      } catch (e) { /* no worker on this browser */ }
      try {
        // never on a slow or data-saving connection (12-15 jvclean): warming is a bonus, not worth the owner's data or bandwidth
        var c = navigator.connection || {};
        if (c.saveData || /(^|-)2g$|^3g$/.test(c.effectiveType || '')) return;
      } catch (e) { /* no Network Information API (iPhone Safari): go on */ }
      try {
        if (sessionStorage.getItem('olympus.warm.v1')) return;
        sessionStorage.setItem('olympus.warm.v1', '1');
      } catch (e) { return; }
      var here = location.pathname.split('/').pop() || 'home.html';
      // 12-15 jvclean (docs/perf/VISUAL_QUALITY_GAP.md fix 3): warm only the 3 likeliest next tabs (was all 5 = 49 fetches, 918 KB),
      // one per idle slot, and fetch each file once per launch: skip what this page already loaded and what an earlier tab named
      // (base.css was fetched 5 times, fullscreen.js 5, botlight.js 4, names.js 4).
      var seen = {};
      try { (performance.getEntriesByType('resource') || []).forEach(function (e) { seen[e.name] = 1; }); } catch (e) { /* no timing API */ }
      seen[location.href.replace(/#.*$/, '')] = 1;
      var queue = ['home.html', 'trading.html', 'planner.html', 'more.html'].filter(function (pg) { return pg !== here; }).slice(0, 3);
      var next = function () {
        var pg = queue.shift();
        if (!pg) return;
        fetch(pg, { credentials: 'same-origin' }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (html) {
          var re = /(?:src|href)="([^"#]+\.(?:js|css)(?:\?[^"]*)?)"/g, m;
          while ((m = re.exec(html))) {
            var u = new URL(m[1], location.href);
            if (u.origin === location.origin && !seen[u.href]) { seen[u.href] = 1; fetch(u.href, { credentials: 'same-origin' }).catch(function () { return null; }); }
          }
        }).catch(function () { return null; }).then(function () { idle(next); });
      };
      next();
    };
    var idle0 = idle; idle = function (f) { return window.requestIdleCallback ? idle0(f, { timeout: 5000 }) : idle0(f); };          // a page that never rests (JARVIS's core) still gets it
    var start = function () { idle(go); };
    // 2027-01-01: on JARVIS's page the next tabs (28 files) wait until JARVIS himself is up, at most 30 s: they took the line while his engine was loading
    if (/\/more\.html$/.test(location.pathname)) { var n = 0, wait = function () { var J = window.JARVIS_SMART; if (++n < 30 && !(J && J.plus)) setTimeout(wait, 1000); else setTimeout(function () { idle(go); }, 4000); }; start = wait; }
    if (document.readyState === 'complete') start(); else addEventListener('load', function () { start(); });
  } catch (e) { /* never break a page */ }
})();
