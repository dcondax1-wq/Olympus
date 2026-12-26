/* OLYMPUS MOTION3D shared kit (day-olyfx 2026-12-07; owner: "I want everything 3D, moving, charts, brains, cities ... it must not lag";
   "super computer" theme: Olympus as a Wall Street AI). Promoted from nq/motion3d.js (NQ Home keeps its own layer for the Today card,
   the price tag and #m3Tick; this kit skips what that layer already moved). One loader line per page, after the load event:
     <script>addEventListener('load',function(){setTimeout(function(){var s=document.createElement('script');s.src='../olympus/motion3d.js?v=6';
       s.dataset.page='nq-live';document.body.appendChild(s)},400)})</script>
   It adds its own motion3d.css (same ?v=). No libraries, no CDN, no new data: it reads the page's own DOM and the PC post the page
   already keeps (NQ_FEED / its localStorage copy). Text is never changed: the rolling digits are a ::after layer (data-ox-show).
   PROJECT ASCENSION rule: nothing moves on a timer to look busy. What moves is real: a number that changed, a new PC event / bot thought,
   the PC's heartbeat, the clock. With no data a widget sits calm and dim.
   Auto-enhance (class first, then common patterns already on the page, so few HTML edits are needed):
     m3-num / $ amounts / big numbers  count up in 3D (layered depth) the first time they are on screen, and roll again when they change
     m3-card / cards                   depth; ONE light pass on first view and when its own number changes; a ripple on tap; account cards
                                       are holographic (scanlines, lean toward the finger)
     m3-bar / progress fills           grow in + one shimmer pass on first view, a glowing head
     m3-live / LIVE pills              a pulse ring
     m3-chart / chart canvas + svg     a 3D tilt frame that rises in on first view (flat while touched), one scan pass; svg lines get a 3D
                                       ribbon, a glowing last point and a touch crosshair (when they had none)
     [data-ox-tick]                    the system log: the PC's real events, the bots' thoughts, the last trades, one line at a time like a
                                       terminal (never a hidden bot, never an account id); calm "waiting" text when nothing is known
     [data-ox-brain]                   a neural net (canvas 2D, projected 3D, 90 nodes): pulses run only for real new thoughts; calm when none
     [data-ox-ekg]                     the PC heartbeat as an EKG (pre-drawn trace scrolled by transform), flat red when the PC is silent
     [data-ox-clock]                   the session ring (ET): Asia / London / New York, the bots' watch window, a "now" hand (15 s redraw)
     [data-ox-globe]                   Market Brain globe: bonds / dollar / oil / gold / Russell / Dow / VIX / ES orbit NQ, coloured only from
                                       a market's own move in the page's words (grey = no read; never a ratio or a comparison)
     [data-ox-vault]                   payout / pass vault dials from the page's own goal bars
     milestones                        a gold burst once per real event (an eval passed, a payout reached), remembered per phone
     "Waiting for the PC" lines        a short shimmer skeleton (10 s, then still; gone when the text changes)
     buttons / links / cards           a press scale on tap (Web Animations on the `scale` property: never fights the page's transform)
     data-ox="stream"                  opt-in only: a faint header stream of the PC post's own digits (speed = the last hour's activity)
   Tiers (window.OlyPerf when present: tier full | lite | off, raf(fn) one shared loop, on(fn) tier changes, dpr(); else reduced motion /
   localStorage oly.fx or jfx = off / html[data-oly-fx-ui=off] = off, Save-Data / 2G = lite): lite = no sweeps / scans / rolling, numbers
   static; off = nothing moves. Every loop runs on ONE rAF, only while something on screen needs it, never while the page is hidden.
   data-ox="noamb nonum ..." on the loader (or window.OX_OFF / localStorage ox.off) switches parts off; data-ox-skip opts an element out.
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
  var DBG = ''; try { DBG = String(W.OX_OFF || localStorage.getItem('ox.off') || ''); } catch (e) { /* none */ }   // tests / perf: switch parts off
  function has(x) { return (' ' + CFG + ' ' + DBG + ' ').replace(/,/g, ' ').indexOf(' ' + x + ' ') >= 0; }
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
    if (was !== T) { if (T !== 'full') stopAmbient(); else ambient(); if (T === 'off') JOBS.length = 0; else startLoop(); RUNS.forEach(function (x) { try { x.run(x.host.classList.contains('ox-in')); } catch (e) { /* none */ } }); }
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
  /** a widget's own frames (globe, neural net, header stream): OlyPerf.raf(fn, {el: host, fps}) when the page has it (no frame while the
      host is off screen or the tab is hidden, none on tier off); else timer-paced rAF that only asks for a frame while host is on screen
      (this kit's IntersectionObserver: .ox-in) and the tab is visible. lite: at most 30 fps. fn(t) returns false to stop. -> stop() */
  var HL = 0, HF = 0;
  function hostLoop(host, fn, fps) {
    var cap = Math.min(fps || 60, T === 'full' ? 60 : 30), P = W.OlyPerf;
    HL++;
    if (P && typeof P.raf === 'function') {
      try { var s = P.raf(function (t) { HF++; return fn(typeof t === 'number' ? t : now()); }, { el: host, fps: cap }); if (typeof s === 'function') return s; } catch (e) { /* the fallback */ }
    }
    var on = true, id = 0, tm = 0, gap = 1000 / cap;
    function go() {
      tm = 0; if (!on) return;
      if (d.visibilityState === 'hidden' || !host.isConnected || (io && !host.classList.contains('ox-in'))) { tm = setTimeout(go, 600); return; }   // asleep: no frame asked for
      id = requestAnimationFrame(f);
    }
    function f(t) { id = 0; if (!on) return; HF++; var k; try { k = fn(t); } catch (e) { k = false; } if (k === false) { on = false; return; } tm = setTimeout(go, Math.max(0, gap - 8)); }
    go();
    return function () { on = false; if (id) cancelAnimationFrame(id); if (tm) clearTimeout(tm); id = tm = 0; };
  }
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
  var NRUN = 0, LASTSEEN = {}, LAST = {}, NUM = /([+\-\u2212]?\$?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?/, MONEY = /([+\-\u2212]?\$)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?/;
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
    if (T !== 'full' || from === to || NRUN >= 6) { done(e, txt); return; }
    var pre = txt.slice(0, m.index), post = txt.slice(m.index + m[0].length), t0 = 0, dur = o.ms || Math.min(1400, 600 + String(Math.round(to)).length * 90);
    e.removeAttribute('data-ox-done'); e.classList.add('ox-run'); NRUN++;
    var lastT = 0, fin = false; function end() { if (!fin) { fin = true; NRUN--; } }
    if (LASTSEEN[key]) sweep(e.closest('.ox-card')); LASTSEEN[key] = 1;
    e.setAttribute('data-ox-show', pre + m[1] + fmtLike(from, dec, comma) + post);
    var stopJ = job(function (t) {
      if (!e.isConnected) { end(); return false; }
      if (!t0) t0 = t;
      var k = Math.min(1, (t - t0) / dur);
      if (k < 1 && t - lastT < 30) return true; lastT = t;                 // the text at 30 fps: each change is a style + layout pass
      var ease = 1 - Math.pow(1 - k, 3), v = from + (to - from) * ease;
      e.setAttribute('data-ox-show', pre + m[1] + fmtLike(v, dec, comma) + post);
      if (k < 1) return true;
      e.__oxStop = null; end(); done(e, txt); return false;
    });
    e.__oxStop = function () { end(); stopJ(); };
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
    for (var p = c.parentElement, n = 0; p && p !== d.body && n < 6; p = p.parentElement, n++) {   // a card inside a 3D carousel / moving stage: left alone
      var ps = getComputedStyle(p); if (ps.transformStyle === 'preserve-3d' || (ps.transform !== 'none' && ps.perspective !== 'none') || /a3-|carousel|deck3d|stage/i.test(typeof p.className === 'string' ? p.className : '')) return false;
    }
    var r = c.getBoundingClientRect(); if (r.width < 150 || r.height < 56 || r.width > innerWidth * 0.99 && r.height > innerHeight * 0.9) return false;
    var cs = getComputedStyle(c), rad = parseFloat(cs.borderTopLeftRadius) || 0;
    if (cs.position === 'fixed' || cs.display === 'inline' || cs.display === 'none') return false;
    var bg = cs.backgroundColor, painted = (bg && bg !== 'transparent' && !/rgba\([^)]*,\s*0\)$/.test(bg)) || cs.backgroundImage !== 'none' || (parseFloat(cs.borderTopWidth) || 0) > 0;
    return rad >= 6 && painted;
  }
  function card(c) {
    if (!c || c.__oxC) return; c.__oxC = 1; nCards++;
    c.classList.add('ox-card');
    // a link tile (<a>): its children are its label parts (pages and tests read them): the class only (the press scale), never a node inside it
    if (c.tagName === 'A') return;
    if ((c.__oxPos || getComputedStyle(c).position) === 'static') c.classList.add('ox-rel');
    var s = el('span', 'ox-sheen'); s.setAttribute('aria-hidden', 'true');
    if (nSweep < 10) { s.appendChild(el('i')); nSweep++; }
    c.appendChild(s);
    var k = nCards; watch(c, function (x) { setTimeout(function () { sweep(x); }, 300 + (k % 6) * 260); });
    if (c.classList.contains('m3-card') || HOLO.test((c.id || '') + ' ' + (typeof c.className === 'string' ? c.className : '') + ' ' + (c.getAttribute('aria-label') || ''))) HQ.push(c);
  }
  /** a card taller than 0.6 x the screen (a map island, a big section) gets no hologram / lean / press: moving a 1000 px layer repaints the page */
  function tall(c, h) { return (h != null ? h : c.getBoundingClientRect().height) > (innerHeight || 700) * 0.6; }
  var HQ = [];
  function holos() { if (!HQ.length) return; var q = HQ, hs = q.map(function (c) { return c.offsetHeight; }); HQ = []; q.forEach(function (c, i) { if (!tall(c, hs[i])) holo(c); }); }
  /** one light pass over a card (WAAPI, transform / opacity): on its first view and when its own number changes; never on a timer */
  function sweep(c) {
    if (!c || T !== 'full') return;
    var i = c.querySelector(':scope > .ox-sheen > i'); if (!i || !i.animate) return;
    var t = Date.now(); if (c.__oxSw && t - c.__oxSw < 8000) return; c.__oxSw = t;
    try { i.animate([{ transform: 'translate3d(-120%,0,0) skewX(-14deg)', opacity: 0 }, { opacity: 1, offset: 0.2 }, { opacity: 1, offset: 0.8 }, { transform: 'translate3d(330%,0,0) skewX(-14deg)', opacity: 0 }], { duration: 1600, easing: 'cubic-bezier(.45,.05,.35,1)' }); } catch (e) { /* none */ }
  }
  function cards() {   // all the layout reads first, then the writes (no read-after-write per card)
    var ok = [], n = 0; d.querySelectorAll(CARD).forEach(function (c) { if (n < 40 && nCards + n < 40 && !c.__oxC && !(c.__oxCr > 1) && !c.closest('.ox-card')) { if (cardOk(c)) { ok.push(c); n++; } else c.__oxCr = (c.__oxCr || 0) + 1; } });
    ok.forEach(function (c) { c.__oxPos = getComputedStyle(c).position; });   // read for all of them first: reading after each write styled the page again per card
    ok.forEach(function (c) { if (!c.closest('.ox-card')) card(c); }); holos();
  }

  // ------------------------------------------------------------------ progress bars
  var BAR = '.m3-bar,[role="progressbar"],[class*="fill"],[class*="bar"] > [style*="width"],[class*="prog"] > [style*="width"],[class*="meter"] > [style*="width"]';
  function bars() {
    d.querySelectorAll(BAR).forEach(function (b) {
      var f = b.classList.contains('m3-bar') && b.firstElementChild ? b.firstElementChild : b;
      if (f.__oxB || f.closest('[data-ox-skip],.tdc-bar,nav')) return;
      var r = f.getBoundingClientRect(); if (!b.classList.contains('m3-bar') && (r.height < 3 || r.height > 22 || r.width < 2 || f.childElementCount > 1)) return;
      f.__oxB = 1; f.classList.add('ox-fill');
      var cs = getComputedStyle(f); if (cs.position === 'static') f.classList.add('ox-rel'); if (cs.transform === 'none') f.classList.add('ox-orig');
      var s = el('span', 'ox-shim'), gl = el('i'); s.setAttribute('aria-hidden', 'true'); s.appendChild(gl); f.appendChild(s);
      watch(f, function (x) {
        if (T !== 'full' || !x.animate) return;
        try { x.animate([{ scale: '0 1' }, { scale: '1 1' }], { duration: 1100, easing: 'cubic-bezier(.2,.8,.2,1)' }); } catch (e) { /* old Safari */ }
        try { gl.animate([{ transform: 'translate3d(-110%,0,0)', opacity: 0 }, { opacity: 1, offset: 0.2 }, { transform: 'translate3d(260%,0,0)', opacity: 0 }], { duration: 1400, delay: 900, easing: 'ease-in-out' }); } catch (e) { /* none */ }
      });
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
    d.querySelectorAll('.ox-skel').forEach(function (p) {   // the wait is over: the shimmer goes
      if (p.closest('.ox-tick')) return;
      if (!WAIT.test((p.textContent || '').trim())) { p.classList.remove('ox-skel'); var k = p.querySelector(':scope > .ox-sk'); if (k) k.remove(); p.__oxS = 0; }
    });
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
    var ribs = [];   // the 3D ribbon: two copies of the line, stepped down and fainter (depth); they follow the line when the page redraws it
    if (!best.getAttribute('transform')) [[4, 0.3], [8, 0.12]].forEach(function (a) {
      var c2 = best.cloneNode(false); c2.removeAttribute('id'); c2.setAttribute('class', 'ox-rib'); c2.setAttribute('aria-hidden', 'true');
      c2.setAttribute('transform', 'translate(0 ' + a[0] + ')'); c2.style.opacity = a[1]; best.parentNode.insertBefore(c2, best); ribs.push(c2);
    });
    var NS = 'http://www.w3.org/2000/svg', g = d.createElementNS(NS, 'g'); g.setAttribute('class', 'ox-dot'); g.setAttribute('aria-hidden', 'true');
    var col = getComputedStyle(best).stroke || '#4baff1';
    [[9, 0.18], [5, 0.35], [2.6, 1]].forEach(function (a, i) {
      var c = d.createElementNS(NS, 'circle'); c.setAttribute('cx', pt.x); c.setAttribute('cy', pt.y); c.setAttribute('r', a[0]);
      c.setAttribute('fill', i === 2 ? '#fff' : col); c.setAttribute('opacity', a[1]); if (i === 0) c.setAttribute('class', 'ox-dotp'); g.appendChild(c);
    });
    best.parentNode.appendChild(g);
    crosshair(svg, best);
    if (typeof MutationObserver === 'function') new MutationObserver(function () {
      ribs.forEach(function (r) { ['d', 'points'].forEach(function (k) { var v = best.getAttribute(k); if (v != null) r.setAttribute(k, v); }); });
      var L2 = 0; try { L2 = best.getTotalLength(); var q = best.getPointAtLength(L2); g.querySelectorAll('circle').forEach(function (c) { c.setAttribute('cx', q.x); c.setAttribute('cy', q.y); }); } catch (e) { /* none */ }
    }).observe(best, { attributes: true, attributeFilter: ['d', 'points'] });
  }
  /** touch / hover crosshair on an svg line chart that has none: a guide line + a dot ON the drawn line (no value is invented) */
  function crosshair(svg, path) {
    if (svg.__oxX || svg.querySelector('.ox-xh,[class*="cross"],[class*="guide"],[class*="hover"]')) return; svg.__oxX = 1;
    var NS = 'http://www.w3.org/2000/svg', g = d.createElementNS(NS, 'g'), vl = d.createElementNS(NS, 'line'), dot = d.createElementNS(NS, 'circle'), pts = null;
    g.setAttribute('class', 'ox-xh'); g.setAttribute('aria-hidden', 'true'); g.style.opacity = '0';
    dot.setAttribute('r', 3.2); g.appendChild(vl); g.appendChild(dot); path.parentNode.appendChild(g);
    function sample() { pts = []; var L = 0; try { L = path.getTotalLength(); } catch (e) { return; } for (var i = 0; i <= 96; i++) { try { var p = path.getPointAtLength(L * i / 96); pts.push([p.x, p.y]); } catch (e) { /* none */ } } }
    function move(ev) {
      var m = path.getScreenCTM && path.getScreenCTM(); if (!m) return; if (!pts) sample(); if (!pts || !pts.length) return;
      var x = (ev.clientX - m.e) / m.a, best = pts[0];
      for (var i = 1; i < pts.length; i++) if (Math.abs(pts[i][0] - x) < Math.abs(best[0] - x)) best = pts[i];
      var bb; try { bb = path.getBBox(); } catch (e) { return; }
      vl.setAttribute('x1', best[0]); vl.setAttribute('x2', best[0]); vl.setAttribute('y1', bb.y - 4); vl.setAttribute('y2', bb.y + bb.height + 4);
      dot.setAttribute('cx', best[0]); dot.setAttribute('cy', best[1]); g.style.opacity = '1';
    }
    function hide() { g.style.opacity = '0'; }
    svg.addEventListener('pointermove', move, { passive: true }); svg.addEventListener('pointerdown', move, { passive: true });
    svg.addEventListener('pointerleave', hide, { passive: true }); svg.addEventListener('pointercancel', hide, { passive: true });
    if (typeof MutationObserver === 'function') new MutationObserver(function () { pts = null; }).observe(path, { attributes: true, attributeFilter: ['d', 'points'] });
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
    watch(host); watch(c, function (x) { var sc = host.querySelector(':scope > .ox-scan'); if (sc && sc.animate && T === 'full') { try { sc.animate([{ transform: 'translate3d(0,-100%,0)', opacity: 0 }, { opacity: 1, offset: 0.15 }, { opacity: 1, offset: 0.8 }, { transform: 'translate3d(0,290%,0)', opacity: 0 }], { duration: 2200, delay: 500, easing: 'linear' }); } catch (e) { /* none */ } } if (T !== 'full' || !x.animate) return; try { x.animate([{ transform: 'perspective(1000px) rotateX(22deg) translateY(14px)', opacity: 0.25 }, { transform: 'perspective(1000px) rotateX(3deg)', opacity: 1 }], { duration: 900, easing: 'cubic-bezier(.2,.8,.2,1)' }); } catch (e) { /* none */ } });
  }
  function charts() { var n = 0; d.querySelectorAll('.m3-chart canvas,.m3-chart svg,canvas.m3-chart,svg.m3-chart,canvas,svg').forEach(function (c) { if (n < 8 && chartOk(c)) { chart(c); n++; } }); }

  // ------------------------------------------------------------------ tap: press scale (+ a ripple on cards)
  var canScale = (function () { try { return 'scale' in d.documentElement.style; } catch (e) { return false; } })();
  function press(ev, touchUp) {
    if (T === 'off' || !canScale) return;
    var t = ev.target && ev.target.closest ? ev.target.closest('button,a,[role="button"],summary,.ox-card,.m3-card') : null;
    if (!t || !t.animate || t.closest('[data-ox-skip]')) return;
    var big = t.classList.contains('ox-card');
    if (touchUp && !big) return;
    if (big && ev.pointerType === 'touch' && !touchUp) return;          // a finger on a card may be a scroll: wait for the tap's pointerup
    if (big && tall(t)) return;
    try { t.animate([{ scale: '1' }, { scale: big ? '0.985' : '0.95' }, { scale: '1' }], { duration: big ? 360 : 260, easing: 'cubic-bezier(.3,.7,.3,1)' }); } catch (e) { /* none */ }
    if (big && T === 'full') {
      var sh = t.querySelector(':scope > .ox-sheen'); if (!sh) return;
      var r = t.getBoundingClientRect(), rp = el('b', 'ox-rip');
      rp.style.left = (ev.clientX - r.left - 60) + 'px'; rp.style.top = (ev.clientY - r.top - 60) + 'px'; sh.appendChild(rp);
      try { rp.animate([{ transform: 'scale(.1)', opacity: 0.55 }, { transform: 'scale(2.6)', opacity: 0 }], { duration: 650, easing: 'ease-out' }).onfinish = function () { rp.remove(); }; } catch (e) { rp.remove(); }
    }
  }
  d.addEventListener('pointerdown', function (ev) { press(ev, false); }, { passive: true, capture: true });
  d.addEventListener('pointerup', function (ev) { if (ev.pointerType === 'touch') press(ev, true); }, { passive: true, capture: true });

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
    fill(false);
    vp.appendChild(track); box.appendChild(vp);
    if (box.__oxStep) { clearInterval(box.__oxStep); box.__oxStep = 0; }
    if (T === 'full' && items.length > 1) {
      track.classList.add('ox-step');
      var lines = track.children, cur = 0; lines[0].classList.add('on');
      box.__oxStep = setInterval(function () {
        if (d.visibilityState === 'hidden' || !box.classList.contains('ox-in') || T !== 'full' || !lines[cur]) return;
        var old = lines[cur]; cur = (cur + 1) % lines.length;
        old.classList.remove('on'); old.classList.add('out'); setTimeout(function () { old.classList.remove('out'); }, 500);
        lines[cur].classList.add('on');
      }, 3600);
    }
    watch(box);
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
    function fire(n) { for (var k = 0; k < (n || 6); k++) pulses.push({ e: edges[Math.floor(Math.random() * edges.length)], k: 0, sp: 0.012 + Math.random() * 0.02, dir: Math.random() < 0.5 }); if (B.on && !stop && T === 'full') run(true); }
    function draw() {
      if (!ctx) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, Wd, Ht);
      var cx = Wd / 2, cy = Ht / 2, sc = Math.min(Wd * 0.38, Ht * 0.62), ca = Math.cos(rot), sa = Math.sin(rot), P2 = [];
      for (var a = 0; a < N; a++) { var n = nodes[a], x = n.x * ca - n.z * sa, z = n.x * sa + n.z * ca, f = 2.6 / (2.6 + z); P2.push([cx + x * sc * f, cy + n.y * sc * f, f, z]); }
      ctx.lineWidth = 0.7;
      for (var b = 0; b < edges.length; b++) {
        var p = P2[edges[b][0]], q = P2[edges[b][1]], al = 0.08 + 0.16 * (2 - p[3] - q[3]) / 4;
        ctx.strokeStyle = 'rgba(122,125,128,' + al.toFixed(3) + ')'; ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); ctx.stroke();
      }
      for (var c = 0; c < N; c++) {
        var o = P2[c], g = nodes[c].g, rr2 = 1.1 + o[2] * 1.4;
        ctx.fillStyle = g === 0 ? 'rgba(75,175,241,' + (0.35 + o[2] * 0.4).toFixed(2) + ')' : g === 1 ? 'rgba(122,125,128,' + (0.45 + o[2] * 0.4).toFixed(2) + ')' : 'rgba(206,209,212,' + (0.3 + o[2] * 0.35).toFixed(2) + ')';
        ctx.beginPath(); ctx.arc(o[0], o[1], rr2, 0, 6.283); ctx.fill();
      }
      for (var e = pulses.length - 1; e >= 0; e--) {
        var pl = pulses[e], A = P2[pl.e[pl.dir ? 0 : 1]], Bq = P2[pl.e[pl.dir ? 1 : 0]], k = pl.k, px = A[0] + (Bq[0] - A[0]) * k, py = A[1] + (Bq[1] - A[1]) * k;
        ctx.drawImage(glow('119,219,137'), px - 8, py - 8, 16, 16);
        pl.k += pl.sp; if (pl.k >= 1) { pulses.splice(e, 1); if (Math.random() < 0.55 && pulses.length < 40) { var nx = edges.filter(function (ed) { return ed[0] === (pl.dir ? pl.e[1] : pl.e[0]) || ed[1] === (pl.dir ? pl.e[1] : pl.e[0]); }); if (nx.length) pulses.push({ e: nx[Math.floor(Math.random() * nx.length)], k: 0, sp: pl.sp, dir: Math.random() < 0.5 }); } }
      }
    }
    var stop = null;
    function run(onScreen) {   // ASCENSION rule: nothing moves on its own; it turns only while the PC is fresh, pulses only for real thoughts
      if (stop) { stop(); stop = null; }
      if (!onScreen || T !== 'full') { draw(); return; }
      if (!B.live && !pulses.length) { draw(); return; }   // calm: no loop at all
      stop = hostLoop(host, function () { if (B.live) rot += 0.0025; draw(); if (!B.live && !pulses.length) { stop = null; return false; } return true; }, 25);
    }
    B.fire = fire; B.draw = draw; B.size = size; B.run = run; B.pulses = pulses;
    size(); draw();
    host.__oxVis = function (v) { B.on = v; run(v); };
    watch(host); RUNS.push({ host: host, run: run });
    addEventListener('resize', function () { size(); draw(); }, { passive: true });
    BR.push(B); brainCap(B);
    return B;
  }
  function brainCap(B) {
    var L = post(), items = activity(L, 6).filter(function (x) { return x.k === 'bot' || x.k === 'ev' || x.k === 'trade'; });
    var sig = items.map(function (x) { return x.text; }).join('|'), fresh = ageS() < 1500;
    if (sig && sig !== B.sig) {
      var nowS = Date.now() / 1000, recent = items.filter(function (x) { return x.t && nowS - x.t < 1800; }).length;
      if (B.sig) B.fire(14); else if (recent) B.fire(Math.min(8, recent * 2));   // first look: one burst per real event of the last 30 min
      B.sig = sig;
    }
    B.live = fresh && !!items.length;
    B.host.setAttribute('data-state', B.live ? 'live' : 'calm');
    B.cap.textContent = '';
    B.cap.appendChild(el('b', null, B.live ? 'THINKING' : 'CALM'));
    B.cap.appendChild(el('span', null, items.length ? items[0].text : 'no thought from the PC yet: the net is still until one arrives'));
    if (B.on) B.run(true); else B.draw();
  }

  // ------------------------------------------------------------------ the header data stream (full tier only; ASCENSION: real data or nothing)
  // the digits are the PC post's own numbers (NQ price, trade $, room / to-pass $); the speed follows the real activity of the last hour;
  // no post = no stream. Only behind the header (the top 150 px), only while that is on screen.
  var AMB = null;
  function stopAmbient() { if (AMB) { if (AMB.stop) AMB.stop(); AMB.cv.remove(); AMB = null; } }
  function streamDigits(L) {
    var out = [];
    if (typeof L.price === 'number') out.push(L.price.toFixed(2));
    (isObj(L.board) ? arr(L.board.trades) : []).slice(0, 6).forEach(function (x) { if (isObj(x) && typeof x.usd === 'number' && BOT[x.acct]) out.push(Math.abs(x.usd).toFixed(0)); });
    (isObj(L.pr) ? arr(L.pr.a) : []).forEach(function (r) { if (isObj(r)) ['rm', 'ps', 'nx'].forEach(function (k) { if (typeof r[k] === 'number') out.push(String(Math.round(Math.abs(r[k])))); }); });
    return out.join(' ').replace(/[^\d. ]/g, '');
  }
  function ambient() {
    if (AMB || T !== 'full' || !has('stream') || has('noamb') || !d.body || R.classList.contains('pfx') || d.querySelector('.pfx-aurora,.bgfx,#stars')) return;
    var L = post(); if (!L) return;
    var digits = streamDigits(L); if (digits.replace(/\D/g, '').length < 4) return;
    var nowS = Date.now() / 1000, act = activity(L, 20).filter(function (x) { return x.t && nowS - x.t < 3600; }).length, speed = Math.max(0.25, Math.min(1.4, act / 4));
    var cv = el('canvas', 'ox-amb'); cv.setAttribute('aria-hidden', 'true'); d.body.insertBefore(cv, d.body.firstChild);
    var ctx = cv.getContext('2d'); if (!ctx) { cv.remove(); return; }
    var Wd = 0, Ht = 150, RAIN = [], i, ds = digits.replace(/ /g, '');
    function size() { Wd = d.documentElement.clientWidth || innerWidth; cv.width = Wd; cv.height = Ht; }
    size(); addEventListener('resize', size, { passive: true });
    var cols = Math.min(18, Math.floor(Wd / 22));
    for (i = 0; i < cols; i++) RAIN.push({ x: (i + 0.5) / cols, y: (i * 37) % 150, v: (0.35 + ((i * 7) % 5) * 0.12) * speed, c: i % 4 === 0, o: (i * 5) % ds.length });
    AMB = { cv: cv, stop: null, speed: speed };
    var G = '0123456789.', atlas = d.createElement('canvas'), ax = atlas.getContext('2d');   // the glyphs drawn once: a blit per digit, no text layout per frame
    atlas.width = G.length * 9; atlas.height = 28; ax.font = '11px ui-monospace, Menlo, monospace'; ax.textBaseline = 'top';
    for (var gi = 0; gi < G.length; gi++) { ax.fillStyle = '#7a7d80'; ax.fillText(G[gi], gi * 9 + 1, 1); ax.fillStyle = '#4baff1'; ax.fillText(G[gi], gi * 9 + 1, 15); }
    function draw() {
      ctx.clearRect(0, 0, Wd, Ht);
      for (var b = 0; b < RAIN.length; b++) {
        var r = RAIN[b]; r.y += r.v * 1.6; if (r.y > 160) { r.y = -12; r.o = (r.o + 3) % ds.length; }
        for (var k = 0; k < 3; k++) {
          var yy = r.y - k * 13, al = (r.c ? 0.13 : 0.17) * (1 - Math.max(0, yy) / 150) * (1 - k * 0.3); if (yy < -12 || al <= 0.005) continue;
          var gi2 = G.indexOf(ds.charAt((r.o + k) % ds.length)); if (gi2 < 0) continue;
          ctx.globalAlpha = al; ctx.drawImage(atlas, gi2 * 9, r.c ? 14 : 0, 9, 14, Math.round(r.x * Wd), Math.round(yy), 9, 14);
        }
      }
      ctx.globalAlpha = 1;
    }
    draw();
    var on = false;
    cv.__oxVis = function (v) { on = v; if (AMB.stop) { AMB.stop(); AMB.stop = null; } if (on && T === 'full') AMB.stop = hostLoop(cv, function () { if (!AMB) return false; draw(); return true; }, 8); };
    watch(cv);
  }

  // ------------------------------------------------------------------ canvas helper (one per widget, DPR from OlyPerf)
  function canvasIn(host, cls) {
    var cv = el('canvas', cls); cv.setAttribute('aria-hidden', 'true'); host.appendChild(cv);
    var C = { cv: cv, ctx: cv.getContext('2d'), w: 1, h: 1, dpr: 1 };
    C.size = function () {
      var r = host.getBoundingClientRect(), cap = 2; try { if (W.OlyPerf && W.OlyPerf.dpr) cap = +W.OlyPerf.dpr() || 2; } catch (e) { /* none */ }
      C.dpr = Math.min(cap, W.devicePixelRatio || 1, T === 'full' ? 2 : 1.25); C.w = Math.max(1, r.width); C.h = Math.max(1, r.height);
      cv.width = Math.round(C.w * C.dpr); cv.height = Math.round(C.h * C.dpr);
      if (C.ctx) C.ctx.setTransform(C.dpr, 0, 0, C.dpr, 0, 0);
    };
    C.size();
    return C;
  }
  /** run fn on its own host loop at ~fps while host is on screen, the tier is full and want() (something real to move); else draw once */
  var RUNS = [];
  function animate(host, fn, fps, want) {
    var stop = null;
    function run(on) {
      if (stop) { stop(); stop = null; }
      fn(now(), true);
      if (!on || T !== 'full' || (want && !want())) return;
      stop = hostLoop(host, function (t) { if (want && !want()) { stop = null; return false; } fn(t, false); return true; }, fps || 30);
    }
    host.__oxVis = run; watch(host); RUNS.push({ host: host, run: run });
    return run;
  }
  function ageS() { var L = post(), t = L && +L.t; return t ? Math.max(0, Date.now() / 1000 - t) : Infinity; }
  function agoTxt(s) { return !isFinite(s) ? 'no report yet' : s < 90 ? 'just now' : s < 3600 ? Math.round(s / 60) + ' min ago' : s < 86400 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' d ago'; }

  // ------------------------------------------------------------------ PC vitals: the heartbeat as an EKG (flat red when silent)
  function ekg(host) {   // the trace is drawn ONCE (two identical periods); the monitor scroll is a CSS transform (compositor only)
    if (!host || host.__oxE) return; host.__oxE = 1; host.classList.add('ox-ekg');
    var strip = el('div', 'ox-ekstrip'), cv = el('canvas', 'ox-ekcv'), lab = el('div', 'ox-eklab'), head = el('i', 'ox-ekhead');
    cv.setAttribute('aria-hidden', 'true'); head.setAttribute('aria-hidden', 'true'); strip.appendChild(cv); host.appendChild(strip); host.appendChild(head); host.appendChild(lab);
    var st = '';
    function g(k, m, sd) { return Math.exp(-((k - m) * (k - m)) / (2 * sd * sd)); }
    function wave(k) { return 0.12 * g(k, 0.18, 0.03) - 0.16 * g(k, 0.36, 0.012) + 1 * g(k, 0.4, 0.011) - 0.32 * g(k, 0.44, 0.012) + 0.24 * g(k, 0.64, 0.05); }
    function paint() {
      var r = host.getBoundingClientRect(), w = Math.max(60, Math.round(r.width)), h = Math.max(20, Math.round(r.height)), dpr = Math.min(2, W.devicePixelRatio || 1);
      var beats = Math.max(2, Math.round(w / 130)), per = w / beats;          // a whole number of beats per screen width: the loop is seamless
      cv.width = Math.round(w * 2 * dpr); cv.height = Math.round(h * dpr); cv.style.width = (w * 2) + 'px'; cv.style.height = h + 'px';
      var x = cv.getContext('2d'); if (!x) return; x.setTransform(dpr, 0, 0, dpr, 0, 0); x.clearRect(0, 0, w * 2, h);
      var col = st === 'ok' ? '#77db89' : st === 'slow' ? '#4baff1' : '#ff5d73', mid = h * 0.62, amp = h * 0.42;
      x.beginPath();
      for (var px = 0; px <= w * 2; px += 1) { var y = st === 'dead' ? 0 : wave((px % per) / per); if (px) x.lineTo(px, mid - y * amp); else x.moveTo(px, mid - y * amp); }
      x.strokeStyle = col; x.globalAlpha = 0.22; x.lineWidth = 5; x.stroke(); x.globalAlpha = 1; x.lineWidth = 1.7; x.stroke();
      host.style.setProperty('--ox-ekw', w + 'px'); host.style.setProperty('--ox-ekt', (st === 'slow' ? 2.4 : 1.2) * beats + 's');
      head.style.top = (mid - 3) + 'px';
    }
    function state() {
      var a = ageS(), was = st; st = a < 1500 ? 'ok' : a < 4000 ? 'slow' : 'dead';
      host.setAttribute('data-state', st);
      if (was !== st) paint();
      lab.textContent = '';
      lab.appendChild(el('b', null, st === 'ok' ? 'PC ALIVE' : st === 'slow' ? 'PC LATE' : 'PC SILENT'));
      lab.appendChild(el('span', null, 'last heartbeat ' + agoTxt(a)));
      host.setAttribute('aria-label', 'PC heartbeat: ' + (st === 'dead' ? 'silent' : st === 'slow' ? 'late' : 'alive') + ', last report ' + agoTxt(a));
    }
    state(); host.__oxState = state; watch(host);
    addEventListener('resize', function () { paint(); }, { passive: true });
  }

  // ------------------------------------------------------------------ session clock ring (ET): Asia / London / New York + the bots' watch, a "now" hand
  function clock(host) {
    if (!host || host.__oxK) return; host.__oxK = 1; host.classList.add('ox-clock');
    var C = canvasIn(host, 'ox-ckcv'), lab = el('div', 'ox-cklab'); host.appendChild(lab);
    var S = [['Asia', 18, 27, 'rgba(122,125,128,'], ['London', 3, 11.5, 'rgba(75,175,241,'], ['New York', 9.5, 16, 'rgba(119,219,137,']];
    function etNow() { try { var p = new Date().toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' }).split(':'); return (+p[0] % 24) + (+p[1]) / 60 + (+p[2]) / 3600; } catch (e) { return 12; } }
    function ang(h) { return (h / 24) * Math.PI * 2 - Math.PI / 2; }
    function inS(h, a, b) { return b > 24 ? (h >= a || h < b - 24) : (h >= a && h < b); }
    function draw(t) {
      var x = C.ctx; if (!x) return; x.clearRect(0, 0, C.w, C.h);
      var MD = window.MarketDay, mk = MD && MD.now ? MD.now(Date.now() / 1000) : null, shut = !!mk && !mk.open;   // holidays, weekends, the 5-6 PM break (nq/marketday.js, when the page loads it)
      var h = etNow(), r = Math.min(C.h / 2 - 8, 66), cx = r + 12, cy = C.h / 2, pulse = 1;
      x.lineCap = 'round';
      x.strokeStyle = 'rgba(47,50,53,.8)'; x.lineWidth = 9; x.beginPath(); x.arc(cx, cy, r, 0, 6.283); x.stroke();
      S.forEach(function (s, i) {
        var on = !shut && inS(h, s[1], s[2]); x.strokeStyle = s[3] + (on ? (0.7 + 0.3 * pulse).toFixed(2) : '0.95') + ')'; x.lineWidth = on ? 9 : 3;
        x.beginPath(); x.arc(cx, cy, r - (i === 2 ? 0 : 0), ang(s[1]) + 0.03, ang(s[2]) - 0.03); x.stroke();
      });
      x.strokeStyle = 'rgba(206,209,212,.55)'; x.lineWidth = 3; x.beginPath(); x.arc(cx, cy, r - 13, ang(2), ang(15 + 55 / 60)); x.stroke();
      for (var k = 0; k < 24; k += 3) { var a = ang(k); x.fillStyle = 'rgba(146,149,152,.8)'; x.beginPath(); x.arc(cx + Math.cos(a) * (r + 8), cy + Math.sin(a) * (r + 8), 1.2, 0, 6.283); x.fill(); }
      var na = ang(h); x.strokeStyle = 'rgba(75,175,241,.25)'; x.lineWidth = 6; x.beginPath(); x.moveTo(cx, cy); x.lineTo(cx + Math.cos(na) * (r + 2), cy + Math.sin(na) * (r + 2)); x.stroke();
      x.strokeStyle = '#4baff1'; x.lineWidth = 2; x.stroke();
      x.fillStyle = '#4baff1'; x.beginPath(); x.arc(cx, cy, 3, 0, 6.283); x.fill();
      var live = shut ? [] : S.filter(function (s) { return inS(h, s[1], s[2]); }).map(function (s) { return s[0]; });
      var hh = Math.floor(h), mm = Math.floor((h - hh) * 60), txt = (hh % 12 || 12) + ':' + (mm < 10 ? '0' : '') + mm + (hh < 12 ? ' am' : ' pm') + ' ET';
      if (lab.__t !== txt + shut + live.join()) {
        lab.__t = txt + shut + live.join(); lab.textContent = '';
        lab.appendChild(el('b', null, txt)); lab.appendChild(el('span', shut ? null : 'on', shut ? 'NQ closed' + (mk.opens ? ', opens ' + mk.opens : '') : live.length ? live.join(' + ') + ' open' : 'between sessions'));
        lab.appendChild(el('span', null, 'Asia 6p-3a · London 3a-11:30a · New York 9:30a-4p'));
        lab.appendChild(el('span', 'bw', 'inner arc: the bots watch 2:00a-3:55p'));
        host.setAttribute('aria-label', 'Session clock: ' + txt + ', ' + (shut ? 'NQ closed' : live.length ? live.join(' and ') + ' open' : 'between sessions'));
      }
    }
    draw(now()); setInterval(function () { if (d.visibilityState !== 'hidden' && host.classList.contains('ox-in')) draw(now()); }, 15000); watch(host);   // the hand moves with the real clock: a redraw every 15 s, no loop
    addEventListener('resize', function () { C.size(); draw(now()); }, { passive: true });
  }

  // ------------------------------------------------------------------ Market Brain globe: the other markets orbit NQ, up / down from the page's own words
  var MK = [['Bonds', /\b(?:bonds?|treasur\w*|10[- ]?y\w*|yields?)\b/i, true], ['Dollar', /\b(?:dollar|DXY|USD)\b/i, true], ['Oil', /\b(?:oil|crude|WTI)\b/i, false],
    ['Gold', /\bgold\b/i, false], ['Russell', /\b(?:russell|RTY|small caps?)\b/i, false], ['Dow', /\b(?:dow|YM)\b/i, false], ['VIX', /\bVIX\b/i, true], ['ES', /\b(?:ES|S&P)\b/, false]];
  var UPW = /\b(?:up|higher|rises?|rising|rallies|rally|firm\w*|gains?|bid|strong\w*)\b|(?:^|[\s(,])\+\d+(?:\.\d+)?%/i, DNW = /\b(?:down|lower|falls?|falling|drops?|slides?|sell-?off|weak\w*|offered)\b|(?:^|[\s(,])[-−]\d+(?:\.\d+)?%/i;
  function marketDirs(text) {
    var out = {};
    MK.forEach(function (m) {
      var re = new RegExp(m[1].source + '(?:[^.;|]|\\.\\d){0,30}', 'gi'), mm, dir = null;
      while ((mm = re.exec(text))) {   // strict: the move must be the market's own (never a ratio, a spread, a comparison or a sweep note)
        var seg = mm[0]; if (/ratio|\bvs\b|lag|beat|\/|spread|ahead|behind|SMT|sweep|\bonly\b|than/i.test(seg)) continue;
        if (/[+\-\u2212]0\.0+%|unchanged|\bflat\b/i.test(seg)) { dir = 'flat'; break; }
        var u = UPW.exec(seg.slice(2)), w = DNW.exec(seg.slice(2));
        if (u && (!w || u.index < w.index)) { dir = 'up'; break; } if (w) { dir = 'dn'; break; }
      }
      out[m[0]] = dir;
    });
    return out;
  }
  function globe(host) {
    if (!host || host.__oxG2) return; host.__oxG2 = 1; host.classList.add('ox-globe');
    var C = canvasIn(host, 'ox-glcv'), lab = el('div', 'ox-gllab'); host.appendChild(lab);
    C.dpr = 1; C.cv.width = Math.round(C.w); C.cv.height = Math.round(C.h); C.ctx.setTransform(1, 0, 0, 1, 0, 0);
    var SPH = null, LBL = {};
    var dirs = {}, rot = 0, i, dots = [], nRead = 0, kick = null, lastSig = '', spinTo = 0, born = Date.now();
    for (i = 0; i < 120; i++) { var u = Math.random() * 2 - 1, th = Math.random() * 6.283, s = Math.sqrt(1 - u * u); dots.push([s * Math.cos(th), u, s * Math.sin(th)]); }
    function read() {
      var txt = '';
      ['wsBrief', 'hero', 'brainNow', 'hubs', 'cards'].forEach(function (id) { var b = d.getElementById(id); if (b) txt += ' ' + (b.textContent || ''); });
      d.querySelectorAll('main .card').forEach(function (b) { if (txt.length < 20000) txt += ' ' + (b.textContent || ''); });
      if (GL.im) txt += ' ' + GL.im;
      dirs = marketDirs(txt);
      var n = MK.filter(function (m) { return dirs[m[0]]; }).length, sig = MK.map(function (m) { return dirs[m[0]] || '-'; }).join(); nRead = n; host.setAttribute('data-state', n ? 'live' : 'calm');
      if (n && sig !== lastSig) {   // the first read (the page's words + intermarket.json, the first 5 s): one 3 s turn; a market that changes later: 8 s; then still
        var nw = Date.now(); spinTo = Math.max(spinTo, nw - born < 5000 ? born + 3000 : nw + 8000); if (kick) kick(host.classList.contains('ox-in'));
      }
      lastSig = sig;
      lab.textContent = '';
      lab.appendChild(el('b', null, 'MARKET GLOBE'));
      lab.appendChild(el('span', null, n ? n + ' of ' + MK.length + ' markets moved, in this page\'s own words · mint up, red down, grey no read' : 'no market moves on this page yet · grey = no read'));
      host.setAttribute('aria-label', 'Market globe: ' + MK.map(function (m) { return m[0] + ' ' + (dirs[m[0]] === 'up' ? 'up' : dirs[m[0]] === 'dn' ? 'down' : dirs[m[0]] === 'flat' ? 'flat' : 'no read'); }).join(', '));
    }
    function sphere(R0) {   // the globe itself: drawn once (gradient, dots, wireframe), then blitted
      var c = d.createElement('canvas'), z = Math.ceil(R0 * 2 + 4); c.width = c.height = z; var x = c.getContext('2d'), cx = z / 2, cy = z / 2;
      var gr = x.createRadialGradient(cx - R0 * 0.3, cy - R0 * 0.3, R0 * 0.1, cx, cy, R0 * 1.1); gr.addColorStop(0, 'rgba(122,125,128,.55)'); gr.addColorStop(1, 'rgba(21,24,27,.2)');
      x.fillStyle = gr; x.beginPath(); x.arc(cx, cy, R0, 0, 6.283); x.fill();
      for (var a = 0; a < dots.length; a++) { var p = dots[a]; if (p[2] < -0.1) continue; x.fillStyle = 'rgba(206,209,212,' + (0.15 + p[2] * 0.45).toFixed(2) + ')'; x.fillRect(cx + p[0] * R0, cy + p[1] * R0, 1.3, 1.3); }
      if (x.ellipse) {
        x.lineWidth = 0.8;
        [-0.55, 0, 0.55].forEach(function (lt) { var k = Math.sqrt(1 - lt * lt); x.strokeStyle = 'rgba(206,209,212,.13)'; x.beginPath(); x.ellipse(cx, cy + lt * R0, R0 * k, R0 * 0.2 * k, 0, 0, 6.283); x.stroke(); });
        for (var mr = 0; mr < 6; mr++) { var cw = Math.abs(Math.cos(0.3 + mr * Math.PI / 6)) * R0; x.strokeStyle = 'rgba(122,125,128,.22)'; x.beginPath(); x.ellipse(cx, cy, Math.max(0.5, cw), R0, 0, 0, 6.283); x.stroke(); }
      }
      x.fillStyle = '#4baff1'; x.font = '800 12px ui-monospace, Menlo, monospace'; x.textAlign = 'center'; x.fillText('NQ', cx, cy + 4);
      return c;
    }
    function label(txt, a) {   // a market's name, drawn once per text
      var k = txt + a; if (LBL[k]) return LBL[k];
      var c = d.createElement('canvas'), x = c.getContext('2d'); x.font = '700 11px system-ui, sans-serif'; var w = Math.ceil(x.measureText(txt).width) + 4;
      c.width = w; c.height = 15; x.font = '700 11px system-ui, sans-serif'; x.fillStyle = 'rgba(231,234,237,' + a + ')'; x.textBaseline = 'middle'; x.fillText(txt, 2, 8); LBL[k] = c; return c;
    }
    function draw(t) {
      var x = C.ctx; if (!x) return; x.clearRect(0, 0, C.w, C.h);
      var cx = C.w / 2, cy = C.h / 2 - 8, R0 = Math.min(C.w, C.h) * 0.2;
      if (!SPH || SPH.R0 !== R0) { SPH = { R0: R0, c: sphere(R0) }; }
      x.drawImage(SPH.c, cx - SPH.c.width / 2, cy - SPH.c.height / 2);
      if (x.ellipse) { var orx = Math.min(C.w * 0.42, R0 * 2.4); x.strokeStyle = 'rgba(75,175,241,.16)'; x.lineWidth = 0.8; x.setLineDash([3, 5]); x.beginPath(); x.ellipse(cx, cy, orx, R0 * 0.95 * 0.55 + 6, 0, 0, 6.283); x.stroke(); x.setLineDash([]); }
      var items = MK.map(function (m, k) { var A = rot * 0.6 + k * (6.283 / MK.length), rx = Math.min(C.w * 0.42, R0 * 2.4), ry = R0 * 0.95; return { m: m, x: cx + Math.cos(A) * rx, y: cy + Math.sin(A) * ry * 0.55 + Math.sin(A) * 6, z: Math.sin(A) }; });
      items.sort(function (p, q) { return p.z - q.z; });
      items.forEach(function (it) {
        var dr = dirs[it.m[0]], col = dr === 'up' ? '119,219,137' : dr === 'dn' ? '255,93,115' : dr === 'flat' ? '241,193,75' : '141,138,154', sc = 0.75 + (it.z + 1) * 0.2;
        x.strokeStyle = 'rgba(122,125,128,' + (0.1 + (it.z + 1) * 0.08).toFixed(2) + ')'; x.lineWidth = 1; x.beginPath(); x.moveTo(cx, cy); x.lineTo(it.x, it.y); x.stroke();
        if (dr && T === 'full') { var spr = glow(col); x.drawImage(spr, it.x - 13 * sc, it.y - 13 * sc, 26 * sc, 26 * sc); }
        x.fillStyle = 'rgba(' + col + ',' + (dr ? 1 : 0.6) + ')'; x.beginPath(); x.arc(it.x, it.y, 4.5 * sc, 0, 6.283); x.fill();
        var lb = label(it.m[0] + (dr === 'up' ? ' \u25B2' : dr === 'dn' ? ' \u25BC' : ''), it.z > 0 ? 1 : 0.6); x.drawImage(lb, it.x - lb.width * sc / 2, it.y - 8 * sc - 11 * sc, lb.width * sc, lb.height * sc);
      });
    }
    read(); draw(now());
    kick = animate(host, function (t, first) { if (!first) rot += 0.008; draw(t); }, 15, function () { return nRead > 0 && Date.now() < spinTo; });   // turns only right after a real read (3 s) or a change (8 s), else still: no loop
    GL.list.push({ read: read, draw: function () { draw(now()); } });
    if (!GL.asked) { GL.asked = 1; try { fetch(BASE + '../nq/hubs/intermarket.json', { cache: 'force-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (!j) return; GL.im = JSON.stringify(j.today || '') + ' ' + String(j.headline || ''); GL.list.forEach(function (g) { g.read(); g.draw(); }); }, function () {}); } catch (e) { /* none */ } }
    addEventListener('resize', function () { C.size(); C.dpr = 1; C.cv.width = Math.round(C.w); C.cv.height = Math.round(C.h); C.ctx.setTransform(1, 0, 0, 1, 0, 0); draw(now()); }, { passive: true });
  }
  var GL = { list: [], im: '', asked: 0 }, SPR = {};
  /** a soft glow dot drawn once per colour (drawImage per frame instead of a gradient per frame) */
  function glow(rgb) {
    if (SPR[rgb]) return SPR[rgb];
    var c = d.createElement('canvas'); c.width = c.height = 32; var x = c.getContext('2d');
    var g = x.createRadialGradient(16, 16, 0, 16, 16, 16); g.addColorStop(0, 'rgba(' + rgb + ',.6)'); g.addColorStop(1, 'rgba(' + rgb + ',0)');
    x.fillStyle = g; x.fillRect(0, 0, 32, 32); SPR[rgb] = c; return c;
  }

  // ------------------------------------------------------------------ holographic account cards: lean toward the finger on touch
  function holo(c) {
    if (c.__oxH) return; c.__oxH = 1; c.classList.add('ox-holo');
    if (getComputedStyle(c).transform !== 'none') return;     // someone else moves it: no lean
    var hold = 0;
    function lean(ev) {
      if (T === 'off') return;
      var r = c.getBoundingClientRect(); if (!r.width || tall(c, r.height)) return;
      var ry = ((ev.clientX - r.left) / r.width - 0.5) * 7, rx = -((ev.clientY - r.top) / r.height - 0.5) * 6;
      c.style.transition = 'transform .12s ease-out'; c.style.transform = 'perspective(800px) rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg)';
    }
    function back() { if (!c.style.transform) return; c.style.transition = 'transform .5s cubic-bezier(.2,.8,.2,1)'; c.style.transform = ''; }
    function up() { if (hold) { clearTimeout(hold); hold = 0; } back(); }
    // a touch that starts a scroll is not a lean: a finger leans the card only when held still 0.22 s (a scroll cancels it first)
    c.addEventListener('pointerdown', function (ev) { if (ev.pointerType !== 'touch') { lean(ev); return; } if (hold) clearTimeout(hold); var e2 = { clientX: ev.clientX, clientY: ev.clientY }; hold = setTimeout(function () { hold = 0; lean(e2); }, 220); }, { passive: true });
    c.addEventListener('pointermove', function (ev) { if (ev.pointerType !== 'touch' && (ev.pointerType === 'mouse' || ev.buttons)) lean(ev); }, { passive: true });
    c.addEventListener('pointerup', up, { passive: true }); c.addEventListener('pointercancel', function () { if (hold) { clearTimeout(hold); hold = 0; } if (c.style.transform) { c.style.transition = 'none'; c.style.transform = ''; } }, { passive: true }); c.addEventListener('pointerleave', up, { passive: true });
  }
  var HOLO = /acct|account|mffu|payout|eval|funded|vault/i;

  // ------------------------------------------------------------------ milestone bursts: gold particles once per real event (an eval passed, a payout reached)
  function milestones() {
    var L = post(); if (!L || T !== 'full') return;
    var rows = isObj(L.pr) ? arr(L.pr.a) : [], HIDE = hiddenRe(L), seen = {};
    try { seen = JSON.parse(localStorage.getItem('ox.burst') || '{}') || {}; } catch (e) { seen = {}; }
    var hit = null;
    rows.forEach(function (r) {
      if (!isObj(r) || HIDE.test(String(r.nm || ''))) return;
      var k = null;
      if (r.s === 'eval' && typeof r.ps === 'number' && r.ps <= 0) k = 'pass:' + r.nm;
      if (r.s === 'funded' && typeof r.nx === 'number' && r.nx <= 0) k = 'payout:' + r.nm;
      if (k && !seen[k]) { seen[k] = Math.round(Date.now() / 1000); hit = hit || k; }
    });
    if (!hit) return;
    try { localStorage.setItem('ox.burst', JSON.stringify(seen)); } catch (e) { /* private mode */ }
    burst(hit.indexOf('pass:') === 0 ? 'Eval passed: ' + hit.slice(5) : 'Payout reached: ' + hit.slice(7));
  }
  function burst(text) {
    if (T !== 'full' || !d.body) return;
    var cv = el('canvas', 'ox-burst'); cv.setAttribute('aria-hidden', 'true'); d.body.appendChild(cv);
    var x = cv.getContext('2d'); if (!x) { cv.remove(); return; }
    var Wd = innerWidth, Ht = innerHeight; cv.width = Wd; cv.height = Ht;
    if (text) { var tag = el('div', 'ox-btag', text); tag.setAttribute('role', 'status'); d.body.appendChild(tag); setTimeout(function () { tag.remove(); }, 3200); }
    var P = [], t0 = 0;
    for (var i = 0; i < 90; i++) { var a = Math.random() * 6.283, v = 2 + Math.random() * 6; P.push({ x: Wd / 2, y: Ht * 0.38, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 3, r: 1 + Math.random() * 2.4, g: Math.random() < 0.8 }); }
    job(function (t) {
      if (!t0) t0 = t; var k = (t - t0) / 1700; if (k >= 1 || !cv.isConnected) { cv.remove(); return false; }
      x.clearRect(0, 0, Wd, Ht);
      P.forEach(function (p) { p.x += p.vx; p.y += p.vy; p.vy += 0.16; p.vx *= 0.985; x.fillStyle = (p.g ? 'rgba(75,175,241,' : 'rgba(122,125,128,') + (1 - k).toFixed(2) + ')'; x.beginPath(); x.arc(p.x, p.y, p.r, 0, 6.283); x.fill(); });
      return true;
    });
  }

  // ------------------------------------------------------------------ payout / pass vault dials: one ring per goal bar the page already drew
  // (the fill's own width = the progress; the name = its card's heading; nothing invented). A ring fills once on first view; 100% glows gold.
  function goals() {
    var out = [], seen = {}, no = {};
    // nq/accounts' goal bars carry their fill as the --w custom property (.ac-bar .fl), not a width
    d.querySelectorAll('.ox-fill,.m3-bar > :first-child,[class*="bar"] > i[style*="width"],[class*="bar"] > span[style*="width"],[class*="bar"] > [style*="--w"],[class*="bar"] > * > [style*="--w"]').forEach(function (f) {
      if (out.length >= 4 || f.closest('[data-ox-vault],.ox-tick,nav')) return;
      var w = /([\d.]+)%/.exec(f.style.width || f.style.getPropertyValue('--w') || ''); if (!w) return;
      var box = f.parentElement, near = '';
      for (var p = f.parentElement, k = 0; p && k < 3 && near.length < 4; p = p.parentElement, k++) { var pv = p.previousElementSibling; if (pv) near = (pv.textContent || '') + ' ' + near; near += ' ' + (p.getAttribute('aria-label') || ''); }
      if (/[-\u2013\u2014]$/.test(near.trim())) return;   // the bar's value reads '-' (no number yet): no dial, never a made-up 0%
      var lab = /payout/i.test(near) ? 'to payout' : /\bpass\b/i.test(near) ? 'to pass' : null; if (!lab) return;
      var hd = null;   // its account: the last heading before the bar in the nearest box that has one
      for (var q = f.parentElement, j = 0; q && q !== d.body && j < 7 && !hd; q = q.parentElement, j++) {
        q.querySelectorAll('h2,h3,h4,.mf-name,.ac-name,[class*="-name"]').forEach(function (h) { if (h.compareDocumentPosition(f) & 4) hd = h; });
      }
      var name = clean(hd ? hd.textContent : '', 22) || 'Account';
      if (hiddenRe(post() || {}).test(name)) return;   // the hidden bot: no dial
      var key = name + lab;
      // the page itself says it has no number yet ("To payoutNeeds the PC's balance", glued): no dial for that account + goal at all,
      // not even from another bar of the same card (never a made-up 0%)
      if (/needs?\b|waiting|no data|not yet/i.test(near)) { no[key] = 1; return; }
      if (seen[key]) return; seen[key] = 1;
      out.push({ name: name, lab: lab, frac: Math.max(0, Math.min(1, +w[1] / 100)) });
    });
    return out.filter(function (g) { return !no[g.name + g.lab]; });
  }
  function vault(host) {
    if (!host) return;
    var G = goals(), sig = G.map(function (g) { return g.name + g.lab + g.frac.toFixed(3); }).join('|') || '-';
    if (host.__oxSig === sig) return; host.__oxSig = sig;
    host.classList.add('ox-vault'); host.textContent = '';
    // no goal bar on the page = no box at all (never an empty card with a 'fills once...' line); motion3d.css keeps [data-ox-vault] hidden until .ox-von
    if (!G.length) { host.classList.remove('ox-von'); host.setAttribute('data-state', 'none'); return; }
    host.classList.add('ox-von'); host.setAttribute('data-state', 'live');
    var NS = 'http://www.w3.org/2000/svg', R = 24, L = 2 * Math.PI * R;
    G.forEach(function (g) {
      var it = el('div', 'ox-vd' + (g.frac >= 1 ? ' full' : '')), sv = d.createElementNS(NS, 'svg');
      sv.setAttribute('viewBox', '0 0 64 64'); sv.setAttribute('width', '64'); sv.setAttribute('height', '64'); sv.setAttribute('aria-hidden', 'true');
      for (var t = 0; t < 24; t++) { var a = t / 24 * 6.283, ln = d.createElementNS(NS, 'line'); ln.setAttribute('x1', 32 + Math.cos(a) * 29); ln.setAttribute('y1', 32 + Math.sin(a) * 29); ln.setAttribute('x2', 32 + Math.cos(a) * (t % 6 ? 30.5 : 31.5)); ln.setAttribute('y2', 32 + Math.sin(a) * (t % 6 ? 30.5 : 31.5)); ln.setAttribute('class', 'ox-vt'); sv.appendChild(ln); }
      var tr = d.createElementNS(NS, 'circle'); tr.setAttribute('cx', 32); tr.setAttribute('cy', 32); tr.setAttribute('r', R); tr.setAttribute('class', 'ox-vtr'); sv.appendChild(tr);
      var arc = d.createElementNS(NS, 'circle'); arc.setAttribute('cx', 32); arc.setAttribute('cy', 32); arc.setAttribute('r', R); arc.setAttribute('class', 'ox-varc');
      arc.setAttribute('stroke-dasharray', L.toFixed(1)); arc.setAttribute('stroke-dashoffset', (L * (1 - g.frac)).toFixed(1)); arc.setAttribute('transform', 'rotate(-90 32 32)'); sv.appendChild(arc);
      var hub = d.createElementNS(NS, 'g'); hub.setAttribute('class', 'ox-vhub');
      var c2 = d.createElementNS(NS, 'circle'); c2.setAttribute('cx', 32); c2.setAttribute('cy', 32); c2.setAttribute('r', 15); hub.appendChild(c2);
      for (var s = 0; s < 4; s++) { var sp = d.createElementNS(NS, 'line'), aa = s * Math.PI / 2; sp.setAttribute('x1', 32 + Math.cos(aa) * 9); sp.setAttribute('y1', 32 + Math.sin(aa) * 9); sp.setAttribute('x2', 32 + Math.cos(aa) * 14); sp.setAttribute('y2', 32 + Math.sin(aa) * 14); hub.appendChild(sp); }
      sv.appendChild(hub);
      var pc = el('b', 'ox-vp', Math.round(g.frac * 100) + '%');
      var wrap = el('div', 'ox-vring'); wrap.appendChild(sv); wrap.appendChild(pc);
      it.appendChild(wrap); it.appendChild(el('span', 'ox-vn', g.name)); it.appendChild(el('small', null, g.lab));
      it.setAttribute('role', 'img'); it.setAttribute('aria-label', g.name + ': ' + Math.round(g.frac * 100) + '% ' + g.lab);
      host.appendChild(it);
      watch(it, function () {   // first view: the dial turns to its value (a transform), the arc fills once
        if (T !== 'full' || !hub.animate) return;
        try { hub.animate([{ transform: 'rotate(0deg)' }, { transform: 'rotate(' + Math.round(g.frac * 360) + 'deg)' }], { duration: 1300, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'forwards' }); } catch (e) { /* none */ }
        try { arc.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 1100, easing: 'ease-out' }); } catch (e) { /* none */ }
      });
    });
  }

  // ------------------------------------------------------------------ wire up
  var scans = 0;
  function all() {
    scans++;
    setTier();
    try { if (!has('nocard')) cards(); } catch (e) { /* none */ }
    try { if (!has('nobar')) bars(); } catch (e) { /* none */ }
    try { lives(); } catch (e) { /* none */ }
    try { skels(); } catch (e) { /* none */ }
    try { if (!has('nochart')) charts(); } catch (e) { /* none */ }
    try { nums(d.body, 80); } catch (e) { /* none */ }
    try { if (!has('notick')) tickers(); } catch (e) { /* none */ }
    try { d.querySelectorAll('[data-ox-brain]').forEach(brain); BR.forEach(brainCap); } catch (e) { /* none */ }
    try { if (!has('noekg')) d.querySelectorAll('[data-ox-ekg]').forEach(function (h) { if (h.__oxState) h.__oxState(); else ekg(h); }); } catch (e) { /* none */ }
    try { if (!has('noclock')) d.querySelectorAll('[data-ox-clock]').forEach(clock); } catch (e) { /* none */ }
    try { if (!has('noglobe')) d.querySelectorAll('[data-ox-globe]').forEach(globe); GL.list.forEach(function (g) { g.read(); g.draw(); }); } catch (e) { /* none */ }
    try { milestones(); } catch (e) { /* none */ }
    try { d.querySelectorAll('[data-ox-vault]').forEach(vault); } catch (e) { /* none */ }
    try { ambient(); } catch (e) { /* none */ }
  }
  var sched = 0, lastRun = 0;
  function soon() {
    if (sched) return;
    var wait = Math.max(300, 2500 - (Date.now() - lastRun));   // a full look at most every 2.5 s, whatever the page does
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

  window.OlyM3 = { vault: vault, goals: goals, ekg: ekg, clock: clock, globe: globe, burst: burst, marketDirs: marketDirs, count: count, card: card, chart: chart, ticker: ticker, brain: brain, activity: activity, clean: clean, scan: all, job: job,
    tier: function () { return T; }, page: PAGE, stats: function () { return { jobs: JOBS.length, loop: !!loopStop, rafs: rafCount, cards: nCards, scans: scans, brains: BR.length, amb: !!AMB, hostLoops: HL, hostFrames: HF, counting: NRUN }; } };
})();
