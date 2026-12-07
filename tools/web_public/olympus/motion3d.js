/* OLYMPUS MOTION3D shared kit (day-olyfx 2026-12-07; owner: "I want everything 3D, moving, charts, brains, cities ... it must not lag";
   "super computer" theme: Olympus as a Wall Street AI). Promoted from nq/motion3d.js (NQ Home keeps its own layer for the Today card,
   the price tag and #m3Tick; this kit skips what that layer already moved). One loader line per page, after the load event:
     <script>addEventListener('load',function(){setTimeout(function(){var s=document.createElement('script');s.src='../olympus/motion3d.js?v=1';
       s.setAttribute('data-page','live');document.body.appendChild(s)},300)})</script>
   It adds its own motion3d.css (same ?v=). No libraries, no CDN, no new data: it reads the page's own DOM and the PC post the page
   already keeps (NQ_FEED / its localStorage copy). Text is never changed: the rolling digits are a ::after layer (data-ox-show).
   Auto-enhance (class first, then common patterns already on the page, so few HTML edits are needed):
     m3-num / $ amounts / big numbers  count up in 3D (layered depth) the first time they are on screen, and roll again when they change
     m3-card / cards                   depth + a slow light sweep (the 10 first), a ripple on tap
     m3-bar / progress fills           grow in, shimmer, a glowing head
     m3-live / LIVE pills              a pulse ring
     m3-chart / chart canvas + svg     a 3D tilt frame that rises in on first view (flat while touched), a scan light, the svg line's
                                       last point glows
     [data-ox-tick]                    the terminal ticker: the PC's real events, the bots' thoughts, the last trades (never a hidden bot,
                                       never an account id); a shimmer skeleton while nothing is known yet
     [data-ox-brain]                   a neural net (canvas 2D, projected 3D, 90 nodes): a pulse runs along the edges for each new thought
     "Waiting for the PC" lines        a shimmer skeleton
     buttons / links / cards           a press scale on tap (Web Animations on the `scale` property: never fights the page's transform)
     ambient                           a few slow particles + (full tier) a faint violet / gold data rain behind the header
   Tiers (window.OlyPerf when present: tier full | lite | off, raf(fn) one shared loop, on(fn) tier changes; else reduced motion /
   localStorage oly.fx = off / html[data-oly-fx-ui=off] = off, Save-Data / 2G = lite): lite = no particles, no sweeps, numbers static;
   off = nothing moves. Every loop runs on ONE rAF, only while something on screen needs it, never while the page is hidden.
   window.OlyM3 is the API + test hook. */
(function () {
  'use strict';
  if (window.OlyM3) return;
  var d = document, R = d.documentElement, W = window, me = d.currentScript;
  var SRC = me && me.src ? me.src : '';
  var BASE = SRC ? SRC.replace(/[^\/]*$/, '') : '../olympus/';
  var VQ = (/[?&]v=([\w.-]+)/.exec(SRC) || [])[1] || '1';
  var PAGE = (me && me.getAttribute('data-page')) || (location.pathname.replace(/index\.html$/, '').split('/').filter(Boolean).slice(-2).join('/') || 'home');
  var CFG = (me && me.getAttribute('data-ox')) || '';   // e.g. "noamb" (no ambient), "nonum"
  function has(x) { return (' ' + CFG + ' ').indexOf(' ' + x + ' ') >= 0; }
  function el(tag, cls, txt) { var e = d.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function isObj(v) { return v != null && typeof v === 'object' && !Array.isArray(v); }
  function arr(v) { return Array.isArray(v) ? v : []; }
  function now() { return (W.performance && performance.now) ? performance.now() : Date.now(); }

  // ------------------------------------------------------------------ css (same ?v= as this script)
  if (!d.querySelector('link[data-oly-m3]')) {
    var lk = d.createElement('link'); lk.rel = 'stylesheet'; lk.href = BASE + 'motion3d.css?v=' + VQ; lk.setAttribute('data-oly-m3', ''); d.head.appendChild(lk);
  }

  // ------------------------------------------------------------------ tier
  function rm() { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } }
  function userOff() { try { if (localStorage.getItem('oly.fx') === 'off' || localStorage.getItem('jfx') === 'off') return true; } catch (e) { /* private mode */ } return R.getAttribute('data-oly-fx-ui') === 'off'; }
  function perfTier() { var P = W.OlyPerf; if (!P) return null; try { var t = typeof P.tier === 'function' ? P.tier() : P.tier; return t === 'full' || t === 'lite' || t === 'off' ? t : null; } catch (e) { return null; } }
  function tier() {
    if (rm() || userOff()) return 'off';
    var t = perfTier(); if (t) return t;
    var b = d.body; if (b && b.classList.contains('oly-off')) return 'off'; if (b && b.classList.contains('oly-lite')) return 'lite';
    try { var c = navigator.connection; if (c && (c.saveData || /(^|-)2g$/.test(c.effectiveType || ''))) return 'lite'; } catch (e) { /* none */ }
    return 'full';
  }
  var T = 'full', perfHooked = false;
  function setTier() {
    var was = T; T = tier();
    R.classList.toggle('ox-full', T === 'full'); R.classList.toggle('ox-lite', T === 'lite'); R.classList.toggle('ox-off', T === 'off');
    R.setAttribute('data-ox-tier', T);
    if (!perfHooked && W.OlyPerf && typeof W.OlyPerf.on === 'function') { perfHooked = true; try { W.OlyPerf.on(function () { setTier(); }); } catch (e) { /* none */ } }
    if (was !== T) { if (T !== 'full') stopAmbient(); else ambient(); if (T === 'off') JOBS.length = 0; else startLoop(); }
  }
  function moving() { return T !== 'off'; }

  // ------------------------------------------------------------------ ONE loop (OlyPerf.raf when the page has it)
  var JOBS = [], loopStop = null, rafCount = 0;
  function tick() {
    rafCount++;
    if (d.visibilityState === 'hidden') { stopLoop(); return; }
    var t = now();
    for (var i = JOBS.length - 1; i >= 0; i--) { var keep; try { keep = JOBS[i](t); } catch (e) { keep = false; } if (keep === false) JOBS.splice(i, 1); }
    if (!JOBS.length) stopLoop();
  }
  function startLoop() {
    if (loopStop || !JOBS.length || d.visibilityState === 'hidden') return;
    var P = W.OlyPerf;
    if (P && typeof P.raf === 'function') { try { var s = P.raf(tick); loopStop = typeof s === 'function' ? s : function () {}; return; } catch (e) { loopStop = null; } }
    var id = 0, on = true;
    function f() { if (!on) return; id = requestAnimationFrame(f); tick(); }
    id = requestAnimationFrame(f);
    loopStop = function () { on = false; cancelAnimationFrame(id); };
  }
  function stopLoop() { if (loopStop) { var s = loopStop; loopStop = null; try { s(); } catch (e) { /* none */ } } }
  function job(fn) { JOBS.push(fn); startLoop(); return function () { var i = JOBS.indexOf(fn); if (i >= 0) JOBS.splice(i, 1); if (!JOBS.length) stopLoop(); }; }
  function vis() { var h = d.visibilityState === 'hidden'; R.classList.toggle('ox-hidden', h); if (h) stopLoop(); else startLoop(); }
  d.addEventListener('visibilitychange', vis);

  // ------------------------------------------------------------------ on screen (loops + first-view effects only while visible)
  var io = typeof IntersectionObserver === 'function' ? new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      var x = e.target; x.classList.toggle('ox-in', e.isIntersecting);
      if (e.isIntersecting && x.__oxFirst) { var f = x.__oxFirst; x.__oxFirst = null; try { f(x); } catch (er) { /* none */ } }
      if (x.__oxVis) { try { x.__oxVis(e.isIntersecting); } catch (er) { /* none */ } }
    });
  }, { rootMargin: '40px 0px' }) : null;
  function watch(x, first) { if (!x) return; if (first) x.__oxFirst = first; if (x.__oxw) return; x.__oxw = 1; if (io) io.observe(x); else { x.classList.add('ox-in'); if (x.__oxFirst) { var f = x.__oxFirst; x.__oxFirst = null; f(x); } } }

  // ------------------------------------------------------------------ count-up 3D numbers
  var LAST = {}, NUM = /([+\-\u2212]?\$?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?/, MONEY = /([+\-\u2212]?\$)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?/;
  function fmtLike(v, dec, comma) { var s = Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }); return comma ? s : s.replace(/,/g, ''); }
  function keyOf(e) {
    var a = e.parentElement ? e.parentElement.closest('[id]') : null, cls = typeof e.className === 'string' ? e.className.replace(/\b(?:ox|m3)-\S+/g, '').trim() : '';
    var sel = e.tagName.toLowerCase() + (cls ? '.' + cls.split(/\s+/).join('.') : ''), i = 0;
    try { i = Array.prototype.indexOf.call((a || d.body).querySelectorAll(sel), e); } catch (er) { i = 0; }
    return PAGE + '|' + (a ? a.id : '') + '|' + sel + '|' + i;
  }
  function done(e, txt) { e.classList.remove('ox-run'); e.setAttribute('data-ox-show', txt); e.setAttribute('data-ox-done', '1'); }
  function count(e, o) {
    if (!e) return;
    o = o || {};
    var txt = e.textContent || '', m = MONEY.exec(txt) || NUM.exec(txt);
    if (!m) return;
    var dec = m[3] ? m[3].length - 1 : 0, comma = m[2].indexOf(',') >= 0;
    var to = +(m[2].replace(/,/g, '') + (m[3] || ''));
    if (!isFinite(to)) return;
    var key = e.__oxKey || (e.__oxKey = keyOf(e)), from = LAST[key] != null ? LAST[key] : (o.from != null ? o.from : 0);
    LAST[key] = to; e.__oxTxt = txt;
    e.classList.add('ox-cnt'); e.setAttribute('data-ox-to', String(to));
    if (e.__oxStop) { e.__oxStop(); e.__oxStop = null; }
    if (T !== 'full' || from === to) { done(e, txt); return; }
    var pre = txt.slice(0, m.index), post = txt.slice(m.index + m[0].length), t0 = 0, dur = o.ms || Math.min(1400, 600 + String(Math.round(to)).length * 90);
    e.removeAttribute('data-ox-done'); e.classList.add('ox-run');
    e.setAttribute('data-ox-show', pre + m[1] + fmtLike(from, dec, comma) + post);
    e.__oxStop = job(function (t) {
      if (!e.isConnected) return false;
      if (!t0) t0 = t;
      var k = Math.min(1, (t - t0) / dur), ease = 1 - Math.pow(1 - k, 3), v = from + (to - from) * ease;
      e.setAttribute('data-ox-show', pre + m[1] + fmtLike(v, dec, comma) + post);
      if (k < 1) return true;
      e.__oxStop = null; done(e, txt); return false;
    });
  }
  var SKIP = '[data-dfx],[data-num3d],[data-odo],[data-m3-skip],[data-ox-skip],.m3-cnt,.m3-tick,.ox-tick,.nqn-dock,nav,select,option,button,[contenteditable],[aria-hidden="true"],.odo,.roll,[data-roll],[data-pfx-roll],script,style,textarea,svg';
  var PFX = '.ag-hero-num,.big,.tile > b,.stat b,.ag-stat-value';   // panelfx.js rolls these itself (html.pfx)
  var TIMEISH = /\d:\d\d|\d{4}-\d\d|\d\/\d|\b(?:am|pm|ET|UTC|ago|min|sec|days?|hrs?|h|m|s)\b|#\d|\bv\d/i;
  var BIGPLAIN = /^[+\-\u2212]?\d[\d,]*(?:\.\d+)?\s?(?:%|R|x|k|K|M)?$/;
  function numOk(e, txt) {
    if (!txt || txt.length > 30 || !NUM.test(txt) || TIMEISH.test(txt)) return false;
    if (e.closest(SKIP) || (R.classList.contains('pfx') && e.closest(PFX))) return false;
    if (e.__oxN > 4) return false;                 // a clock-like value that keeps changing: left alone
    var cs = getComputedStyle(e), fs = parseFloat(cs.fontSize) || 0;
    if (cs.visibility === 'hidden' || cs.display === 'none') return false;
    if (/\$\s?\d/.test(txt)) return fs >= 12;
    return BIGPLAIN.test(txt) && fs >= 20;
  }
  function nums(scope, budget) {
    var n = 0;
    (scope || d).querySelectorAll('.m3-num').forEach(function (e) { if (!e.closest('.m3-cnt')) n += one(e, true); });
    if (has('nonum')) return;
    var tw = d.createTreeWalker(scope || d.body, NodeFilter.SHOW_TEXT, null), t, max = budget || 80;
    while ((t = tw.nextNode()) && n < max) {
      var s = t.nodeValue; if (!s || s.length > 40 || !/\d/.test(s)) continue;
      var e = t.parentElement; if (!e || e.childElementCount || e.__oxNo === s) continue;
      n += one(e, false);
    }
  }
  function one(e, forced) {
    var txt = (e.textContent || '').trim();
    if (e.__oxDone && e.__oxTxt === (e.textContent || '')) return 0;
    if (e.__oxDone) e.__oxN = (e.__oxN || 0) + 1;
    if (!forced && !numOk(e, txt)) { if (!e.__oxDone) e.__oxNo = e.textContent; return 0; }
    var first = !e.__oxDone; e.__oxDone = 1;
    if (forced) e.classList.add('m3-3d');
    e.classList.add('ox-3d');
    if (first) watch(e, function (x) { count(x); });
    else if (e.classList.contains('ox-in')) count(e); else e.__oxFirst = function (x) { count(x); };
    return 1;
  }

  // ------------------------------------------------------------------ cards: depth + sweep + ripple
  var CARD = '.m3-card,.card,.ag-card,.panel,.tile,.kpi,[class*="card"],[class*="panel"],[class*="tile"],section,article';
  var nCards = 0, nSweep = 0;
  function cardOk(c) {
    if (c.__oxC || c === d.body || c.closest('.ox-card') || c.closest('nav,.nqn-dock,[data-ox-skip],.m3-glass,#todayCard,.m3-frame,.m3-tick')) return false;
    if (c.classList.contains('m3-card')) return true;
    var r = c.getBoundingClientRect(); if (r.width < 150 || r.height < 56 || r.width > innerWidth * 0.99 && r.height > innerHeight * 0.9) return false;
    var cs = getComputedStyle(c), rad = parseFloat(cs.borderTopLeftRadius) || 0;
    if (cs.position === 'fixed' || cs.display === 'inline' || cs.display === 'none') return false;
    var bg = cs.backgroundColor, painted = (bg && bg !== 'transparent' && !/rgba\([^)]*,\s*0\)$/.test(bg)) || cs.backgroundImage !== 'none' || (parseFloat(cs.borderTopWidth) || 0) > 0;
    return rad >= 6 && painted;
  }
  function card(c) {
    if (!c || c.__oxC) return; c.__oxC = 1; nCards++;
    c.classList.add('ox-card');
    if (getComputedStyle(c).position === 'static') c.classList.add('ox-rel');
    var s = el('span', 'ox-sheen'); s.setAttribute('aria-hidden', 'true');
    if (nSweep < 10) { s.appendChild(el('i')); nSweep++; }
    c.appendChild(s); watch(c);
  }
  function cards() { var n = 0; d.querySelectorAll(CARD).forEach(function (c) { if (n < 40 && nCards < 40 && cardOk(c)) { card(c); n++; } }); }

  // ------------------------------------------------------------------ progress bars
  var BAR = '.m3-bar,[role="progressbar"],[class*="fill"],[class*="bar"] > [style*="width"],[class*="prog"] > [style*="width"],[class*="meter"] > [style*="width"]';
  function bars() {
    d.querySelectorAll(BAR).forEach(function (b) {
      var f = b.classList.contains('m3-bar') && b.firstElementChild ? b.firstElementChild : b;
      if (f.__oxB || f.closest('[data-ox-skip],.tdc-bar,nav')) return;
      var r = f.getBoundingClientRect(); if (!b.classList.contains('m3-bar') && (r.height < 3 || r.height > 22 || r.width < 2 || f.childElementCount > 1)) return;
      f.__oxB = 1; f.classList.add('ox-fill');
      var cs = getComputedStyle(f); if (cs.position === 'static') f.classList.add('ox-rel'); if (cs.transform === 'none') f.classList.add('ox-orig');
      var s = el('span', 'ox-shim'); s.setAttribute('aria-hidden', 'true'); f.appendChild(s);
      watch(f, function (x) { if (T !== 'full' || !x.animate) return; try { x.animate([{ scale: '0 1' }, { scale: '1 1' }], { duration: 1100, easing: 'cubic-bezier(.2,.8,.2,1)' }); } catch (e) { /* old Safari */ } });
    });
  }

  // ------------------------------------------------------------------ live pills
  var nLive = 0;
  function lives() {
    d.querySelectorAll('.m3-live,.live,.is-live,[data-live],.pill,.badge,.chip,b,span,em,small').forEach(function (p) {
      if (p.__oxL || p.childElementCount > 1 || nLive >= 10) return;
      var t = (p.textContent || '').trim();
      var isLive = p.classList.contains('m3-live') || (/^(?:●\s*)?LIVE\b/i.test(t) && t.length <= 14 && (p.classList.contains('live') || /^LIVE/.test(t) || p.classList.contains('is-live') || p.hasAttribute('data-live')));
      if (!isLive || p.closest('[data-ox-skip],#todayCard,nav')) return;
      var r = p.getBoundingClientRect(); if (r.height > 44 || r.width > 200 || !r.width) return;
      p.__oxL = 1; nLive++; p.classList.add('ox-live'); if (getComputedStyle(p).position === 'static') p.classList.add('ox-rel');
      var ring = el('span', 'ox-ring'); ring.setAttribute('aria-hidden', 'true'); p.appendChild(ring); watch(p);
    });
  }

  // ------------------------------------------------------------------ skeleton shimmer for the "waiting" lines
  var WAIT = /^(?:waiting for (?:the )?pc|loading|reading the pc|fetching|connecting)/i;
  function skels() {
    d.querySelectorAll('p,div,span,small,em,li,td').forEach(function (p) {
      if (p.__oxS || p.childElementCount) return;
      var t = (p.textContent || '').trim(); if (t.length > 70 || !WAIT.test(t) || p.closest('[data-ox-skip],nav')) return;
      p.__oxS = 1; p.classList.add('ox-skel'); if (getComputedStyle(p).position === 'static') p.classList.add('ox-rel');
      var s = el('span', 'ox-sk'); s.setAttribute('aria-hidden', 'true'); p.appendChild(s); watch(p);
    });
  }

  // ------------------------------------------------------------------ charts: 3D frame, rise-in, scan light, glowing last point
  function chartOk(c) {
    if (c.__oxG || c.closest('[data-ox-skip],.ox-amb,.ox-brain,.d3-host,[data-dash3d],nav,#hero,.hx,header,.m3-frame,.mv3d,.bgfx')) return false;
    if (c.classList.contains('m3-chart') || (c.parentElement && c.parentElement.classList.contains('m3-chart'))) return true;
    var nm = function (x) { return x ? (x.id || '') + ' ' + (x.className && x.className.baseVal != null ? x.className.baseVal : x.className || '') : ''; };
    if (/(^|\s)ox-|scene|hero|bg|gl\b|three|world|globe|orb|stage|city|fx|atmos|particle|brain|star|sky|vault|emblem|court|aurora|m3-frame/i.test(nm(c) + ' ' + nm(c.parentElement))) return false;
    var r = c.getBoundingClientRect(); if (r.width < 200 || r.height < 80 || r.height > 560) return false;
    var cs = getComputedStyle(c); if (cs.position === 'fixed' || cs.position === 'absolute' && r.width >= innerWidth * 0.98) return false;
    if (c.tagName.toLowerCase() === 'svg') return c.querySelectorAll('path,polyline,rect,line').length >= 3;
    return true;
  }
  function lastPoint(svg) {
    var best = null, bl = 0;
    svg.querySelectorAll('polyline,path').forEach(function (p) {
      var cs = getComputedStyle(p); if (cs.stroke === 'none' || cs.fill !== 'none' && cs.fill !== 'transparent' && cs.fill !== 'rgba(0, 0, 0, 0)') return;
      var L = 0; try { L = p.getTotalLength(); } catch (e) { L = 0; } if (L > bl) { bl = L; best = p; }
    });
    if (!best || bl < 40) return;
    var pt; try { pt = best.getPointAtLength(bl); } catch (e) { return; }
    var NS = 'http://www.w3.org/2000/svg', g = d.createElementNS(NS, 'g'); g.setAttribute('class', 'ox-dot'); g.setAttribute('aria-hidden', 'true');
    var col = getComputedStyle(best).stroke || '#f1c14b';
    [[9, 0.18], [5, 0.35], [2.6, 1]].forEach(function (a, i) {
      var c = d.createElementNS(NS, 'circle'); c.setAttribute('cx', pt.x); c.setAttribute('cy', pt.y); c.setAttribute('r', a[0]);
      c.setAttribute('fill', i === 2 ? '#fff' : col); c.setAttribute('opacity', a[1]); if (i === 0) c.setAttribute('class', 'ox-dotp'); g.appendChild(c);
    });
    best.parentNode.appendChild(g);
  }
  function chart(c) {
    if (c.__oxG) return; c.__oxG = 1;
    var host = c.parentElement; if (!host) return;
    c.classList.add('ox-tiltc'); host.classList.add('ox-chart');
    if (getComputedStyle(host).position === 'static') host.classList.add('ox-rel');
    if (!host.querySelector(':scope > .ox-scan')) { var s = el('span', 'ox-scan'); s.setAttribute('aria-hidden', 'true'); host.appendChild(s); }
    if (c.tagName.toLowerCase() === 'svg') { try { lastPoint(c); } catch (e) { /* odd path */ } }
    function flat() { c.classList.add('ox-flat'); }
    function back() { c.classList.remove('ox-flat'); }
    c.addEventListener('pointerdown', flat, { passive: true }); c.addEventListener('pointerenter', flat, { passive: true });
    c.addEventListener('pointerleave', back, { passive: true }); c.addEventListener('pointercancel', back, { passive: true });
    watch(host); watch(c, function (x) { if (T !== 'full' || !x.animate) return; try { x.animate([{ transform: 'perspective(1000px) rotateX(22deg) translateY(14px)', opacity: 0.25 }, { transform: 'perspective(1000px) rotateX(3deg)', opacity: 1 }], { duration: 900, easing: 'cubic-bezier(.2,.8,.2,1)' }); } catch (e) { /* none */ } });
  }
  function charts() { var n = 0; d.querySelectorAll('.m3-chart canvas,.m3-chart svg,canvas.m3-chart,svg.m3-chart,canvas,svg').forEach(function (c) { if (n < 8 && chartOk(c)) { chart(c); n++; } }); }

  // ------------------------------------------------------------------ tap: press scale (+ a ripple on cards)
  var canScale = (function () { try { return 'scale' in d.documentElement.style; } catch (e) { return false; } })();
  d.addEventListener('pointerdown', function (ev) {
    if (T === 'off' || !canScale) return;
    var t = ev.target && ev.target.closest ? ev.target.closest('button,a,[role="button"],summary,.ox-card,.m3-card') : null;
    if (!t || !t.animate || t.closest('[data-ox-skip]')) return;
    var big = t.classList.contains('ox-card');
    try { t.animate([{ scale: '1' }, { scale: big ? '0.985' : '0.95' }, { scale: '1' }], { duration: big ? 360 : 260, easing: 'cubic-bezier(.3,.7,.3,1)' }); } catch (e) { /* none */ }
    if (big && T === 'full') {
      var sh = t.querySelector(':scope > .ox-sheen'); if (!sh) return;
      var r = t.getBoundingClientRect(), rp = el('b', 'ox-rip');
      rp.style.left = (ev.clientX - r.left - 60) + 'px'; rp.style.top = (ev.clientY - r.top - 60) + 'px'; sh.appendChild(rp);
      try { rp.animate([{ transform: 'scale(.1)', opacity: 0.55 }, { transform: 'scale(2.6)', opacity: 0 }], { duration: 650, easing: 'ease-out' }).onfinish = function () { rp.remove(); }; } catch (e) { rp.remove(); }
    }
  }, { passive: true, capture: true });

  // ------------------------------------------------------------------ the terminal ticker (real events only)
  function post() {
    try { if (W.NQ_FEED && W.NQ_FEED.cached) { var c = W.NQ_FEED.cached(); if (c) return c; } } catch (e) { /* none */ }
    try { var F = W.TODAY_CARD_FIXTURE; if (F && F.lite) return F.lite; } catch (e) { /* none */ }
    try { var s = JSON.parse(localStorage.getItem('olympus.nqfeed.v1') || 'null'); if (s && isObj(s.lite)) return s.lite; } catch (e) { /* none */ }
    return null;
  }
  function hiddenRe(L) {
    var n = [];
    try { if (W.OLY_HIDDEN && W.OLY_HIDDEN.forEach) W.OLY_HIDDEN.forEach(function (k) { n.push(String(k)); }); } catch (e) { /* none */ }
    arr(isObj(L.ck) ? L.ck.pl : null).forEach(function (r) { if (Array.isArray(r) && /hidden/i.test(String(r[2] || '')) && r[0]) n.push(String(r[0])); });
    n = n.map(function (x) { return x.replace(/[^\w]/g, ''); }).filter(function (x) { return x.length >= 3; });
    return new RegExp('\\bpaper\\b|blitz|acct_c' + (n.length ? '|' + n.join('|') : ''), 'i');
  }
  var BOT = { lit: 'Zlarior', atlas: 'ATLAS', rapid: 'Rapid EOD', rapid2: 'Rapid EOD #2', rapid3: 'Rapid EOD #3', b25k_2: 'Zlarior 25K #2' };
  function clean(s, n) {
    s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
    s = s.replace(/\b(?:MFFU|APEX|TPT|TOPSTEP|LUCID|Sim)[\w.\-…]*/gi, '').replace(/[^\s()]*…\d+[^\s()]*/g, '').replace(/\b\d{5,}\b/g, '')
      .replace(/\(\s*\)/g, '').replace(/\s{2,}/g, ' ').replace(/[:\s]+$/, '').trim();
    return s.length > (n || 110) ? s.slice(0, (n || 110) - 1) + '…' : s;
  }
  function usd(v) { var a = Math.round(Math.abs(v)); return (v < 0 ? '-$' : '+$') + a.toLocaleString('en-US'); }
  function hmOf(t) { try { return new Date(t * 1000).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }); } catch (e) { return ''; } }
  /** pure: the ticker's lines from a status post, newest first: [{t, k: ev|bot|trade|pc, tone, text}] */
  function activity(L, n) {
    L = isObj(L) ? L : {}; var out = [], seen = {}, HIDE = hiddenRe(L);
    function add(t, k, text, tone) { text = clean(text); if (!text || HIDE.test(text) || seen[text]) return; seen[text] = 1; out.push({ t: t || 0, k: k, text: text, tone: tone || '' }); }
    var brd = isObj(L.brd) ? L.brd : {};
    arr(brd.ev).forEach(function (e) { if (Array.isArray(e) && typeof e[0] === 'number' && !HIDE.test(String(e[1] || ''))) add(e[0], 'ev', e[3] || e[1], /could not|fail|error|down|lost/i.test(String(e[3])) ? 'dn' : ''); });
    var glog = isObj(L.glog) ? L.glog : {}, base = typeof L.t === 'number' ? L.t : 0;
    Object.keys(glog).forEach(function (id) {
      if (HIDE.test(id) || !BOT[id]) return;
      arr(glog[id]).slice(0, 4).forEach(function (r, i) { if (Array.isArray(r)) add(base - (i + 1), 'bot', BOT[id] + ' ' + (r[0] || '') + ': ' + String(r[1] || '').replace(/^Now:\s*/, ''), /✓|deep enough/.test(String(r[1])) ? 'up' : ''); });
    });
    var tr = isObj(L.board) ? arr(L.board.trades) : [];
    tr.slice(0, 4).forEach(function (x) {
      if (!isObj(x) || HIDE.test(String(x.acct)) || !BOT[x.acct] || typeof x.usd !== 'number') return;
      add(+x.exit_t || +x.entry_t || 0, 'trade', BOT[x.acct] + (x.member ? ' ' + x.member : '') + ' ' + String(x.side || '').toLowerCase() + ' ' + (x.open ? 'open' : (String(x.exit || 'closed').toLowerCase() + ' ' + usd(x.usd))) + (x.day ? ' · ' + String(x.day).slice(5) : ''), x.usd > 0 ? 'up' : x.usd < 0 ? 'dn' : '');
    });
    if (typeof L.t === 'number' && L.t > 0) add(L.t, 'pc', 'PC post' + (typeof L.price === 'number' ? ' · NQ ' + L.price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : ''), '');
    out.sort(function (a, b) { return b.t - a.t; });
    return out.slice(0, n || 10);
  }
  var TK = {};
  function ticker(box) {
    if (!box) return;
    var items = activity(post(), 10), sig = items.map(function (x) { return x.text; }).join('|') || '-';
    if (box.__oxSig === sig && box.__oxT === T) return; box.__oxSig = sig; box.__oxT = T;
    box.classList.add('ox-tick'); box.setAttribute('role', 'region'); if (!box.getAttribute('aria-label')) box.setAttribute('aria-label', 'System log');
    box.textContent = '';
    box.appendChild(el('b', 'ox-tl', 'SYS'));
    if (!items.length) { var w = el('span', 'ox-ti none ox-skel ox-rel', 'waiting for the PC\'s next events'); w.appendChild(el('span', 'ox-sk')); box.appendChild(w); watch(box); return; }
    var vp = el('div', 'ox-tv'), track = el('div', 'ox-tt');
    function fill(dup) {
      items.forEach(function (x) {
        var s = el('span', 'ox-ti ' + x.k + (x.tone ? ' ' + x.tone : ''));
        if (x.t && x.k !== 'bot') s.appendChild(el('time', null, hmOf(x.t)));
        s.appendChild(d.createTextNode(x.text)); if (dup) s.setAttribute('aria-hidden', 'true'); track.appendChild(s);
      });
    }
    fill(false); if (T !== 'off') fill(true);
    track.style.setProperty('--ox-dur', Math.max(28, Math.min(120, sig.length / 9)).toFixed(0) + 's');
    vp.appendChild(track); box.appendChild(vp); watch(box);
  }
  function tickers() { d.querySelectorAll('[data-ox-tick]').forEach(ticker); }

  // ------------------------------------------------------------------ the neural net (brain pages)
  var BR = [];
  function brain(host) {
    if (!host || host.__oxBr) return; host.__oxBr = 1;
    host.classList.add('ox-brain');
    var cv = el('canvas', 'ox-brcv'); cv.setAttribute('aria-hidden', 'true'); host.appendChild(cv);
    var cap = el('div', 'ox-brcap'); host.appendChild(cap);
    var N = 90, nodes = [], edges = [], pulses = [], rot = 0, i, j, B = { host: host, cv: cv, cap: cap, sig: '' };
    var seed = 7; function rnd() { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }
    for (i = 0; i < N; i++) {   // three lobes on a sphere-ish cloud
      var u = rnd() * 2 - 1, th = rnd() * Math.PI * 2, rr = 0.55 + rnd() * 0.45, s = Math.sqrt(1 - u * u);
      nodes.push({ x: s * Math.cos(th) * rr * 1.25, y: u * rr * 0.75, z: s * Math.sin(th) * rr, g: i % 3 });
    }
    for (i = 0; i < N; i++) {
      var near = [];
      for (j = 0; j < N; j++) if (j !== i) { var dx = nodes[i].x - nodes[j].x, dy = nodes[i].y - nodes[j].y, dz = nodes[i].z - nodes[j].z; near.push([dx * dx + dy * dy + dz * dz, j]); }
      near.sort(function (a, b) { return a[0] - b[0]; });
      for (j = 0; j < 3; j++) if (near[j][1] > i) edges.push([i, near[j][1]]);
    }
    var ctx = cv.getContext('2d'), Wd = 0, Ht = 0, dpr = 1;
    function size() {
      var r = host.getBoundingClientRect(); var P = W.OlyPerf; var cap2 = 2; try { if (P && P.dpr) cap2 = +P.dpr() || 2; } catch (e) { /* none */ }
      dpr = Math.min(cap2, W.devicePixelRatio || 1, T === 'full' ? 2 : 1); Wd = Math.max(1, r.width); Ht = Math.max(1, r.height);
      cv.width = Math.round(Wd * dpr); cv.height = Math.round(Ht * dpr);
    }
    function fire(n) { for (var k = 0; k < (n || 6); k++) pulses.push({ e: edges[Math.floor(Math.random() * edges.length)], k: 0, sp: 0.012 + Math.random() * 0.02, dir: Math.random() < 0.5 }); }
    function draw() {
      if (!ctx) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, Wd, Ht);
      var cx = Wd / 2, cy = Ht / 2, sc = Math.min(Wd * 0.38, Ht * 0.62), ca = Math.cos(rot), sa = Math.sin(rot), P2 = [];
      for (var a = 0; a < N; a++) { var n = nodes[a], x = n.x * ca - n.z * sa, z = n.x * sa + n.z * ca, f = 2.6 / (2.6 + z); P2.push([cx + x * sc * f, cy + n.y * sc * f, f, z]); }
      ctx.lineWidth = 0.7;
      for (var b = 0; b < edges.length; b++) {
        var p = P2[edges[b][0]], q = P2[edges[b][1]], al = 0.08 + 0.16 * (2 - p[3] - q[3]) / 4;
        ctx.strokeStyle = 'rgba(157,89,238,' + al.toFixed(3) + ')'; ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); ctx.stroke();
      }
      for (var c = 0; c < N; c++) {
        var o = P2[c], g = nodes[c].g, rr2 = 1.1 + o[2] * 1.4;
        ctx.fillStyle = g === 0 ? 'rgba(241,193,75,' + (0.35 + o[2] * 0.4).toFixed(2) + ')' : g === 1 ? 'rgba(157,89,238,' + (0.45 + o[2] * 0.4).toFixed(2) + ')' : 'rgba(218,203,240,' + (0.3 + o[2] * 0.35).toFixed(2) + ')';
        ctx.beginPath(); ctx.arc(o[0], o[1], rr2, 0, 6.283); ctx.fill();
      }
      for (var e = pulses.length - 1; e >= 0; e--) {
        var pl = pulses[e], A = P2[pl.e[pl.dir ? 0 : 1]], Bq = P2[pl.e[pl.dir ? 1 : 0]], k = pl.k, px = A[0] + (Bq[0] - A[0]) * k, py = A[1] + (Bq[1] - A[1]) * k;
        var gr = ctx.createRadialGradient(px, py, 0, px, py, 7); gr.addColorStop(0, 'rgba(119,219,137,.95)'); gr.addColorStop(1, 'rgba(119,219,137,0)');
        ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(px, py, 7, 0, 6.283); ctx.fill();
        pl.k += pl.sp; if (pl.k >= 1) { pulses.splice(e, 1); if (Math.random() < 0.55 && pulses.length < 40) { var nx = edges.filter(function (ed) { return ed[0] === (pl.dir ? pl.e[1] : pl.e[0]) || ed[1] === (pl.dir ? pl.e[1] : pl.e[0]); }); if (nx.length) pulses.push({ e: nx[Math.floor(Math.random() * nx.length)], k: 0, sp: pl.sp, dir: Math.random() < 0.5 }); } }
      }
    }
    var stop = null, last = 0;
    function run(onScreen) {
      if (stop) { stop(); stop = null; }
      if (!onScreen || T === 'off') { draw(); return; }
      if (T === 'lite') { draw(); return; }
      stop = job(function (t) { if (t - last < 30) return true; last = t; rot += 0.0035; if (Math.random() < 0.02 && pulses.length < 6) fire(1); draw(); return true; });
    }
    B.fire = fire; B.draw = draw; B.size = size; B.run = run;
    size(); fire(4); draw();
    host.__oxVis = function (v) { B.on = v; run(v); };
    watch(host);
    addEventListener('resize', function () { size(); draw(); }, { passive: true });
    BR.push(B); brainCap(B);
    return B;
  }
  function brainCap(B) {
    var items = activity(post(), 3).filter(function (x) { return x.k === 'bot' || x.k === 'ev' || x.k === 'trade'; });
    var sig = items.map(function (x) { return x.text; }).join('|');
    if (sig && sig !== B.sig) { if (B.sig) B.fire(14); B.sig = sig; }
    B.cap.textContent = '';
    B.cap.appendChild(el('b', null, 'THINKING'));
    B.cap.appendChild(el('span', null, items.length ? items[0].text : 'listening for the next thought'));
  }

  // ------------------------------------------------------------------ ambient: particles + (full) data rain behind the header
  var AMB = null;
  function stopAmbient() { if (AMB) { if (AMB.stop) AMB.stop(); AMB.cv.remove(); AMB = null; } }
  function ambient() {
    if (AMB || T !== 'full' || has('noamb') || !d.body || R.classList.contains('pfx') || d.querySelector('.pfx-aurora,.bgfx,#stars')) return;
    var cv = el('canvas', 'ox-amb'); cv.setAttribute('aria-hidden', 'true'); d.body.insertBefore(cv, d.body.firstChild);
    var ctx = cv.getContext('2d'); if (!ctx) { cv.remove(); return; }
    var Wd = 0, Ht = 0, P = [], RAIN = [], last = 0, i;
    function size() { Wd = innerWidth; Ht = innerHeight; cv.width = Wd; cv.height = Ht; }
    size(); addEventListener('resize', size, { passive: true });
    for (i = 0; i < 26; i++) P.push({ x: Math.random(), y: Math.random(), r: 0.6 + Math.random() * 1.4, v: 0.00012 + Math.random() * 0.00025, g: Math.random() < 0.35 });
    var cols = Math.min(22, Math.floor(innerWidth / 18));
    for (i = 0; i < cols; i++) RAIN.push({ x: (i + 0.5) / cols, y: Math.random() * 150, v: 0.25 + Math.random() * 0.5, c: Math.random() < 0.3 });
    ctx.font = '11px ui-monospace, Menlo, monospace';
    AMB = { cv: cv, stop: null };
    function draw() {
      ctx.clearRect(0, 0, Wd, Ht);
      var top = Math.max(0, 150 - scrollY);
      for (var a = 0; a < P.length; a++) {
        var p = P[a]; p.y -= p.v * 16; if (p.y < -0.02) { p.y = 1.02; p.x = Math.random(); }
        ctx.fillStyle = p.g ? 'rgba(241,193,75,.28)' : 'rgba(157,89,238,.34)'; ctx.beginPath(); ctx.arc(p.x * Wd, p.y * Ht, p.r, 0, 6.283); ctx.fill();
      }
      if (top > 8) {
        ctx.font = '11px ui-monospace, Menlo, monospace';
        for (var b = 0; b < RAIN.length; b++) {
          var r = RAIN[b]; r.y += r.v; if (r.y > 150) r.y = -10;
          if (r.y > top) continue;
          var al = 0.16 * (1 - r.y / 150);
          ctx.fillStyle = r.c ? 'rgba(241,193,75,' + al.toFixed(3) + ')' : 'rgba(157,89,238,' + (al * 1.3).toFixed(3) + ')';
          ctx.fillText(String((Math.random() * 10) | 0), r.x * Wd, r.y);
          ctx.fillText(String((Math.random() * 10) | 0), r.x * Wd, r.y - 13);
        }
      }
    }
    draw();
    AMB.stop = job(function (t) { if (!AMB) return false; if (t - last < 66) return true; last = t; draw(); return true; });   // ~15 fps: it is decor
  }

  // ------------------------------------------------------------------ wire up
  var scans = 0;
  function all() {
    scans++;
    setTier();
    try { cards(); } catch (e) { /* none */ }
    try { bars(); } catch (e) { /* none */ }
    try { lives(); } catch (e) { /* none */ }
    try { skels(); } catch (e) { /* none */ }
    try { charts(); } catch (e) { /* none */ }
    try { nums(d.body, 80); } catch (e) { /* none */ }
    try { tickers(); } catch (e) { /* none */ }
    try { d.querySelectorAll('[data-ox-brain]').forEach(brain); BR.forEach(brainCap); } catch (e) { /* none */ }
  }
  var sched = 0, lastRun = 0;
  function soon() {
    if (sched) return;
    var wait = Math.max(250, 1200 - (Date.now() - lastRun));
    sched = setTimeout(function () { sched = 0; lastRun = Date.now(); if (d.visibilityState !== 'hidden') all(); }, wait);
  }
  function ours(n) { return n && n.nodeType === 1 && /(^|\s)ox-/.test(typeof n.className === 'string' ? n.className : (n.className && n.className.baseVal) || ''); }
  if (typeof MutationObserver === 'function' && d.body) {
    new MutationObserver(function (recs) {
      for (var i = 0; i < recs.length; i++) {
        var r = recs[i], t = r.target;
        if (ours(t) || (t.parentElement && ours(t.parentElement) && !t.classList.contains('ox-cnt'))) continue;
        var mine = true; for (var j = 0; j < r.addedNodes.length; j++) if (!ours(r.addedNodes[j])) { mine = false; break; }
        if (!mine || !r.addedNodes.length) { soon(); return; }
      }
    }).observe(d.body, { childList: true, subtree: true });
  }
  addEventListener('nq-feed', soon);
  try { if (W.NQ_FEED && W.NQ_FEED.on) W.NQ_FEED.on(soon); } catch (e) { /* no feed */ }
  try { matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', setTier); } catch (e) { /* old Safari */ }
  setInterval(function () { if (d.visibilityState !== 'hidden') { setTier(); tickers(); BR.forEach(brainCap); } }, 30000);
  setTier(); vis(); all(); ambient();
  setTimeout(function () { setTier(); }, 2500);   // OlyPerf may arrive after this kit

  window.OlyM3 = { count: count, card: card, chart: chart, ticker: ticker, brain: brain, activity: activity, clean: clean, scan: all, job: job,
    tier: function () { return T; }, page: PAGE, stats: function () { return { jobs: JOBS.length, loop: !!loopStop, rafs: rafCount, cards: nCards, scans: scans, brains: BR.length, amb: !!AMB }; } };
})();
