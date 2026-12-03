/* DASH v6 "Olympus Deck" frame (dash-frame 2026-12-03): nq/v5.html's sections, glass dock, transitions, deep links, lazy lane mounts
 * (window.NQX.<lane>.mount(el, ctx)), the verdict, the design kit / x-motion / x-gl hosting. Contract: docs/OLYMPUS_MAP.md "The NQ home frame".
 * ES5 (Safari 16), textContent only, sessionStorage 'nqf.tab'. */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.NQF) return;
  var me = d.currentScript;
  var base = (function () { try { return new w.URL('./', me && me.src ? me.src : w.location.href).href; } catch (e) { return ''; } })();
  var reduce = !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var demo = /[?&]demo=1\b/.test(w.location.search || '');
  var all = /[?&]tabs=all\b/.test(w.location.search || '');
  var nolanes = /[?&]lanes=0\b/.test(w.location.search || '');

  // id, dock label, long label, 24x24 stroke icon (design v6's NQX.design.icon(id) replaces it when the kit has one), in the dock
  var TABS = [
    ['command', 'Command', 'Command: the state of the money', 'M4 4h7v7H4zM13 4h7v4h-7zM13 10h7v10h-7zM4 13h7v7H4z', 1],
    ['trade', 'Trade', 'Trade: the open trade and the chart', 'M7 4v3M7 17v3M17 6v3M17 15v4M5 7h4v10H5zM15 9h4v6h-4z', 1],
    ['accounts', 'Accounts', 'Accounts: eval and payout progress', 'M3 7h18v12H3zM3 11h18M7 15h4M16 4H8', 1],
    ['worlds', 'Worlds', 'Worlds: the NQ landscape, live', 'M3 18l5-7 4 5 3-4 6 6zM16 7a2 2 0 1 0 0-.01', 1],
    ['brain', 'Brain', 'Brain: what the bots see and think', 'M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 3 3V4zM15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-3 3V4z', 1],
    ['core', 'Core', 'Core: the supercomputer and its simulations', 'M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 3v18M4 7.5l16 9M20 7.5l-16 9', 1],
    ['market', 'Market', 'Market: news, levels, countdowns', 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18', 1],
    ['ports', 'Ports', 'Data Ports: every feed and its age', 'M4 6h6v5H4zM14 13h6v5h-6zM7 11v4h7M17 13V9h-3M10 8.5h4', 1],
    ['journal', 'Journal', 'Journal: trades, story, replay', 'M6 3h11a2 2 0 0 1 2 2v16H8a2 2 0 0 1-2-2zM6 17a2 2 0 0 1 2-2h11M10 7h6M10 10h4', 1],
    ['perf', 'Perf', 'Performance: week, month, the numbers', 'M4 19h16M5 15l4-4 3 3 7-7M15 7h4v4', 1],
    ['system', 'System', 'System: PC and bot health', 'M3 5h18v11H3zM8 20h8M12 16v4M7 12l2-3 2 2 3-4 3 3', 1],
    ['more', 'More', 'Every NQ room and the classic views', 'M5 12h.01M12 12h.01M19 12h.01', 0]
  ];
  var IDS = TABS.map(function (t) { return t[0]; });
  var DOCK = TABS.filter(function (t) { return t[4]; });
  var ALIAS = { performance: 'perf', accts: 'accounts', news: 'market', pc: 'system', health: 'system', trades: 'journal', chart: 'trade', now: 'command', home: 'command', data: 'ports', dataports: 'ports', world: 'worlds', landscape: 'worlds', supercore: 'core', sim: 'core', sims: 'core' };
  var S = { tab: null, bar: null, seg: null, mounted: {}, loading: {}, opened: {}, verdict: null };

  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function svg(path) {
    var NS = 'http://www.w3.org/2000/svg', s = d.createElementNS(NS, 'svg'), p = d.createElementNS(NS, 'path');
    s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', path); s.appendChild(p); return s;
  }
  function panel(id) { return d.querySelector('[data-nqf-panel="' + id + '"]'); }
  function ss(v) { try { if (v === undefined) return w.sessionStorage.getItem('nqf.tab'); w.sessionStorage.setItem('nqf.tab', v); } catch (e) { /* private mode */ } return null; }
  function tick() { try { if (w.navigator.vibrate) w.navigator.vibrate(6); } catch (e) { /* no */ } }

  /** which tab a hash means: a tab name, an alias, or the id of an element inside a panel (null = not ours) */
  function tabOf(hash) {
    var h = String(hash || '').replace(/^#/, ''); if (!h) return null;
    try { h = decodeURIComponent(h); } catch (e) { /* as is */ }
    var k = h.toLowerCase();
    if (IDS.indexOf(k) >= 0) return { tab: k, target: null };
    if (ALIAS[k]) return { tab: ALIAS[k], target: null };
    if (!/^[A-Za-z][\w-]{0,80}$/.test(h)) return null;
    var t = d.getElementById(h); if (!t) return null;
    var mv = t.getAttribute('data-nqx-moved'), sl = mv && d.getElementById('nqx-' + mv); if (sl && !sl.hidden) t = sl;
    var p = t.closest ? t.closest('[data-nqf-panel]') : null;
    return p ? { tab: p.getAttribute('data-nqf-panel'), target: t } : { tab: null, target: t };
  }

  var MEMO = {};
  var ctx = {
    base: base, demo: demo, tab: null,
    feed: {
      early: w.NQ_EARLY || null,
      /** json(url): ONE read per file for the whole page (motion budget: trades.json was fetched 4 times): the page's early read, else one GET,
       *  the Promise kept 60 s and shared by every lane (lanes: use ctx.feed.json, never your own fetch) */
      json: function (u) {
        var url; try { url = new w.URL(u, base).href; } catch (e) { return Promise.resolve(null); }
        var m = MEMO[url], now = Date.now(); if (m && now - m.t < 60000) return m.p;
        var E = w.NQ_EARLY && w.NQ_EARLY.json, early = E && (E[u] || E['./' + u.replace(/^\.\//, '')]);
        var p = early && !m ? early : typeof fetch !== 'function' || url.indexOf(w.location.origin) !== 0 ? Promise.resolve(null)
          : fetch(url, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
        MEMO[url] = { t: now, p: p }; return p;
      },
      home: function () { return ctx.feed.json('../home.json'); },
      get pc() { return w.NQ_FEED || null; }
    }
  };

  var SHIM = {   // each lane's own ctx shape (DASH v5 lead 12-03), from the one page feed
    chart: function (c) { return { base: c.base, demo: c.demo }; },
    cockpit: function (c) { return { base: c.base, demo: c.demo }; },      // reads the chart post + 'nq-bars' itself
    accounts: function (c) { return { base: c.base, demo: c.demo, feed: { get lite() { var F = w.NQ_FEED; return F && F.latest ? F.latest() : undefined; } } }; },
    perf: function (c) { return { base: c.base, demo: c.demo, feed: {} }; },
    system: function (c) { var F = w.NQ_FEED; return { base: c.base, demo: c.demo, feed: F && F.cached ? F.cached() : null }; },
    market: function (c) { return c.feed.home().then(function (h) { return { base: c.base, demo: c.demo, feed: h ? { home: h } : {} }; }); },   // no lite: it fetches + polls the PC post itself (pc_feed.js)
    journal: function (c) { var F = w.NQ_FEED, l = F && F.cached ? F.cached() : null; return c.feed.json('../trading/trades.json').then(function (tj) { var f = {}; if (l) f.lite = l; if (tj) f.trades = tj; return { base: c.base, demo: c.demo, feed: l || tj ? f : null, recordHref: '#perf' }; }); }
  };
  function addCss(href, key) {
    if (!href || d.querySelector('link[data-nqx-css="' + key + '"]')) return;
    var l = d.createElement('link'); l.rel = 'stylesheet'; l.href = href; l.setAttribute('data-nqx-css', key); d.head.appendChild(l);
  }
  var jsP = {};
  function addJs(src, module) {
    if (jsP[src]) return jsP[src];
    jsP[src] = new Promise(function (res, rej) {
      var s = d.createElement('script'); s.src = src; if (module) s.type = 'module'; else s.async = true;
      s.onload = function () { res(); }; s.onerror = function () { rej(new Error('load ' + src)); };
      d.body.appendChild(s);
    });
    return jsP[src];
  }
  /** the lanes / kits on the site: #nqfMain data-have="design icons motion gl cockpit ..." (the landing lists what it ships): nothing else is
   * ever requested, so a lane not shipped yet costs no request and no console error; its slot shows a grey 'coming' card */
  function have(k) { var m = d.getElementById('nqfMain'), h = m && m.getAttribute('data-have'); return h == null ? true : (' ' + h + ' ').indexOf(' ' + k + ' ') >= 0; }
  function attr(n) { var m = d.getElementById('nqfMain'); return m ? m.getAttribute(n) : null; }
  var kitP = null;
  function kit() {   // design v6 (+ its icons), x-motion and x-gl: classic scripts, before any lane (gl before brain / ports / market mount)
    if (kitP) return kitP;
    var soft = function () { /* optional: the shell keeps its own look / motion / CSS depth */ }, ps = [];
    var icons = have('icons') && attr('data-icons-js') && !(w.NQX && w.NQX.icons) ? addJs(attr('data-icons-js'), false).then(paintIcons, soft) : Promise.resolve();
    ps.push(icons);
    if (have('design')) { addCss(attr('data-kit-css'), 'design'); if (attr('data-kit-js') && !(w.NQX && w.NQX.design)) ps.push(icons.then(function () { return addJs(attr('data-kit-js'), false); }).then(paintIcons, soft)); }   // icons before the design kit (design v6)
    // v8 budget (motion): x-motion + x-gl (heavy 3D) never on the first screen: after the load event + idle; a lane that mounts after that still waits for them
    var heavy = new Promise(function (res) {
      var go = function () { (w.requestIdleCallback || function (f) { setTimeout(f, 300); })(function () {
        var hs = [];
        if (have('motion')) { addCss(attr('data-motion-css'), 'motion'); if (attr('data-motion-js') && !(w.NQX && w.NQX.motion)) hs.push(addJs(attr('data-motion-js'), false).then(null, soft)); }
        if (have('gl')) { addCss(attr('data-gl-css'), 'gl'); if (attr('data-gl-js') && !(w.NQX && w.NQX.gl)) hs.push(addJs(attr('data-gl-js'), false).then(glFeed, soft)); }
        Promise.all(hs).then(function () { res(); }, function () { res(); });
      }, { timeout: 1500 }); };
      if (d.readyState === 'complete') go(); else w.addEventListener('load', go, { once: true });
    });
    var light = Promise.all(ps).then(function () {});
    kitP = d.readyState === 'complete' ? Promise.all([light, heavy]).then(function () {}) : light;   // before load: lanes on screen 1 (Updates) need only design + icons
    if (d.readyState !== 'complete') w.addEventListener('load', function () { kitP = Promise.all([light, heavy]).then(function () {}); }, { once: true });   // any lane asking after load waits for gl + motion again
    return kitP;
  }
  /** x-gl's ambient (it draws itself once loaded): the faint gold NQ ribbon from the REAL price only (a PC post under 20 min old) */
  function glFeed() {
    var G = w.NQX && w.NQX.gl, A = G && G.ambient, F = w.NQ_FEED; if (!A || typeof A.setPrice !== 'function') return;
    d.getElementById('nqfBg') && d.getElementById('nqfBg').classList.add('nqf-bg-gl');
    var feed = function (lite) { try { if (lite && isFinite(+lite.price) && isFinite(+lite.t) && Date.now() / 1000 - (+lite.t) < 1200) A.setPrice(+lite.price); } catch (e) { /* no ribbon */ } };
    try { if (F && F.cached) feed(F.cached()); if (F && F.on) F.on(feed); } catch (e) { /* no ribbon */ }
  }
  /** need(lane): the lane's files without mounting it (Command's tiles use Accounts' model, Brain's mini view, the Ports health) */
  function need(lane) {
    var slot = d.querySelector('[data-nqx="' + lane + '"]');
    return kit().then(function () {
      if (w.NQX && w.NQX[lane] && (w.NQX[lane].mount || w.NQX[lane].summary)) return w.NQX[lane];   // a helper (worlds-land) may own the name early: a lane counts once it has its API
      var src = slot && slot.getAttribute('data-src'); if (!src || !have(lane)) return null;
      addCss(slot.getAttribute('data-css'), lane);
      return addJs(src, slot.hasAttribute('data-module')).then(function () { return (w.NQX && w.NQX[lane]) || null; }, function () { return null; });
    });
  }
  function tabOfSlot(slot) { var p = slot.closest && slot.closest('[data-nqf-panel]'); return p ? p.getAttribute('data-nqf-panel') : null; }
  /** keep a mounted lane's reserve until it has grown into it (or 4 s): a lane that draws in steps never pulls the rows below it up and down (motion v7: System 0.07) */
  function hold(slot, ok) {
    var h = parseFloat(slot.style.minHeight) || 0; if (!ok || !h) { slot.style.minHeight = ''; return; }
    var t0 = Date.now(), iv = setInterval(function () {
      var inner = 0; for (var c = slot.firstElementChild; c; c = c.nextElementSibling) { var r = c.getBoundingClientRect(); inner = Math.max(inner, r.bottom - slot.getBoundingClientRect().top); }
      if (inner >= h - 8 || Date.now() - t0 > 4000) { clearInterval(iv); slot.style.minHeight = ''; }
    }, 200);
  }
  function done(slot, ok) {
    var lane = slot.getAttribute('data-nqx');
    slot.classList.remove('nqx-wait'); hold(slot, ok);
    if (!ok && slot.hasAttribute('data-quiet')) { slot.hidden = true; slot.textContent = ''; S.mounted[lane] = 1; return; }   // a quiet slot (Command's Updates) never shows a 'coming' card
    if (!ok) {
      slot.classList.add('nqx-coming'); slot.hidden = false; slot.textContent = ''; S.mounted[lane] = 1;   // a grey 'coming' card, never a stand-in number
      var cb = el('b', null, (slot.getAttribute('aria-label') || lane).split(':')[0] + ': coming'); slot.appendChild(cb);
      slot.appendChild(el('span', null, 'This part of the new dashboard is not on the site yet.'));
      String(slot.getAttribute('data-replaces') || '').split(/\s+/).forEach(function (id) {
        var o = id && d.getElementById(id), t = d.querySelector('template[data-nqf-home="' + id + '"]'); if (!o || !t) return;
        t.parentNode.replaceChild(o, t); o.removeAttribute('data-nqx-moved'); if (o.getAttribute('data-nqf-open')) { o.open = true; o.removeAttribute('data-nqf-open'); }
        try { w.dispatchEvent(new CustomEvent('nqx:restored', { detail: id })); } catch (e) { /* old */ }
        if (id === 'chartCard' && S.heldView && w.NQCHART && w.NQCHART.loadView) { S.heldView = false; w.NQCHART.S.viewLoad = false; w.NQCHART.loadView(); }
      });
      return;
    }
    slot.hidden = false; slot.setAttribute('data-nqx-on', '1');
    if (lane === 'journal' && !demo) addJs(base + 'x-frame-feeds.js?v=2', true).then(null, function () { /* the uploads stay */ });
    var more = panel('more'), anchor = d.getElementById('moreCard');
    String(slot.getAttribute('data-replaces') || '').split(/\s+/).forEach(function (id) {
      var o = id && d.getElementById(id); if (!o || !more || o.closest('[data-nqf-panel="more"]')) return;
      o.setAttribute('data-nqx-moved', lane); if (o.tagName === 'DETAILS') o.open = false;
      if (anchor && anchor.parentNode === more) more.insertBefore(o, anchor.nextSibling); else more.appendChild(o);
      anchor = o;
    });
  }
  // one lane mount per task, after a frame (motion v7: Trade's cockpit + chart mounted in one 149 ms timer task): a queue, never two in one task
  var MQ = [], mqOn = false;
  function mountNow(slot) { if (MQ.indexOf(slot) < 0) MQ.push(slot); if (!mqOn) { mqOn = true; pump(); } }
  function pump() {
    (w.requestAnimationFrame || setTimeout)(function () { setTimeout(function () {
      var sl = MQ.shift(); if (sl) mountOne(sl);
      if (MQ.length) pump(); else mqOn = false;
    }, 0); });
  }
  function mountOne(slot) {
    var lane = slot.getAttribute('data-nqx'), X = w.NQX && w.NQX[lane];
    if (slot.childElementCount && !slot.hasAttribute('data-nqx-on')) { done(slot, true); return; }
    if (!X || typeof X.mount !== 'function') { done(slot, false); if (w.console) console.warn('nqx: ' + lane + ' has no mount'); return; }
    var fail = function (e) { slot.textContent = ''; done(slot, false); if (w.console) console.warn('nqx: ' + lane + ' mount failed', e); };
    try {
      ctx.tab = tabOfSlot(slot);
      var c = SHIM[lane] ? SHIM[lane](ctx) : ctx;
      if (c && typeof c.then === 'function') c.then(function (x) { try { X.mount(slot, x); done(slot, true); } catch (e) { fail(e); } }, fail);
      else { X.mount(slot, c); done(slot, true); }
    } catch (e) { fail(e); }
  }
  function load(slot) {
    var lane = slot.getAttribute('data-nqx');
    if (S.loading[lane]) return; S.loading[lane] = 1;
    var pre = Promise.resolve();
    if (lane === 'system' && have('updates')) {   // system (v8): x-updates.js must be on the page before x-system.js, or System falls back to its old card
      var us = d.querySelector('[data-nqx="updates"][data-src]');
      if (us && !(w.NQX && w.NQX.updates)) { addCss(us.getAttribute('data-css'), 'updates'); pre = addJs(us.getAttribute('data-src'), us.hasAttribute('data-module')).then(null, function () { /* System's own fallback */ }); }
    }
    pre.then(kit).then(function () {
      if (have(lane)) addCss(slot.getAttribute('data-css'), lane);
      var src = slot.getAttribute('data-src');
      if ((w.NQX && w.NQX[lane] && typeof w.NQX[lane].mount === 'function') || !src) { mountNow(slot); return; }
      if (!have(lane)) { done(slot, false); return; }   // not shipped: 'coming', no request
      addJs(src, slot.hasAttribute('data-module')).then(function () { mountNow(slot); },   // mount after the frame (motion: x-brain onload 229 ms)
        function () { done(slot, false); if (w.console) console.warn('nqx: ' + lane + ' did not load'); });
    });
  }
  var io = w.IntersectionObserver ? new w.IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); var t = e.target; (w.requestAnimationFrame || setTimeout)(function () { setTimeout(function () { load(t); }, 0); }); } });   // the lane's mount runs after the frame (motion: no 250 ms task in the observer)
  }, { rootMargin: '1000px 0px' }) : null;
  function mountSlot(slot) {
    var lane = slot.getAttribute('data-nqx');
    if (!lane || S.mounted[lane] || nolanes) return;
    if (!slot.getAttribute('data-src') && !(w.NQX && w.NQX[lane] && w.NQX[lane].mount)) return;
    S.mounted[lane] = 1;
    slot.hidden = false; slot.classList.add('nqx-wait'); slot.style.minHeight = (+(wide() && slot.getAttribute('data-h-wide')) || +slot.getAttribute('data-h') || 240) + 'px';   // the lane's own skeleton height (CLS)
    if (io) io.observe(slot); else load(slot);
  }
  function wake3d(p) {   // the page's inert 3D loaders (type text/x-nqf-lazy) whose card is in this panel: now a real lazy3d tag (it waits until near)
    [].forEach.call(d.querySelectorAll('script[type="text/x-nqf-lazy"]'), function (x) {
      var t = d.querySelector(x.getAttribute('data-near') || '#none'); if (!t || !p.contains(t) || x.hasAttribute('data-woke')) return;
      var card = t.closest('[id]'), rep = card && d.querySelector('[data-nqx][data-src]:not([data-src=""])[data-replaces~="' + (t.closest('.ag-card') || card).id + '"]');
      if (rep && !p.matches('[data-nqf-panel="more"]') && rep.getAttribute('data-nqx-on') !== '0') return;   // a lane takes this card's place: it wakes in More
      x.setAttribute('data-woke', '1');
      var s = d.createElement('script'); s.src = x.getAttribute('data-load');
      ['data-src', 'data-near', 'data-skip', 'data-event', 'data-fail'].forEach(function (a) { if (x.hasAttribute(a)) s.setAttribute(a, x.getAttribute(a)); });
      d.body.appendChild(s);
    });
  }
  function clamp(p) {   // [data-nqf-clamp="px"]: a long card shows its first px with a "Show all" button (Ports was 3.4 phone screens)
    [].forEach.call(p.querySelectorAll('[data-nqf-clamp]'), function (c) {
      if (c.hasAttribute('data-nqf-cl')) return; c.setAttribute('data-nqf-cl', '1');
      var px = +c.getAttribute('data-nqf-clamp') || 640, btn = el('button', 'btn nqf-more', 'Show all'); btn.type = 'button'; btn.hidden = true;
      btn.setAttribute('aria-expanded', 'false'); c.parentNode.insertBefore(btn, c.nextSibling);
      function fit() { var long = c.scrollHeight > px + 160; if (!long && !c.classList.contains('nqf-open')) { c.classList.remove('nqf-clamped'); btn.hidden = true; return; }
        if (!c.classList.contains('nqf-open')) { c.classList.add('nqf-clamped'); c.style.maxHeight = px + 'px'; } btn.hidden = false; }
      btn.addEventListener('click', function () { var on = !c.classList.contains('nqf-open'); c.classList.toggle('nqf-open', on); c.classList.toggle('nqf-clamped', !on);
        c.style.maxHeight = on ? '' : px + 'px'; btn.textContent = on ? 'Show less' : 'Show all'; btn.setAttribute('aria-expanded', on ? 'true' : 'false');
        if (!on) scrollToY(c.getBoundingClientRect().top + w.scrollY - topH() - 8); });
      if (w.ResizeObserver) new w.ResizeObserver(fit).observe(c); fit(); setTimeout(fit, 1500);
    });
  }
  function mountPanel(id) {
    var p = panel(id); if (!p) return;
    S.opened[id] = 1;
    wake3d(p); clamp(p);
    [].forEach.call(p.querySelectorAll('[data-nqx]'), mountSlot);
  }
  function onReady(e) {   // 'nqx:ready' with detail 'lane' or {lane}, on window or document
    var x = e && e.detail, lane = x && typeof x === 'object' ? x.lane : x, slot = lane && /^[a-z]+$/.test(lane) && d.querySelector('[data-nqx="' + lane + '"]'); if (!slot) return;
    var t = tabOfSlot(slot);
    if (all || !t || S.opened[t]) { if (S.mounted[lane] && !slot.hasAttribute('data-nqx-on') && !S.loading[lane]) { S.loading[lane] = 1; mountNow(slot); } else mountSlot(slot); }
  }
  w.addEventListener('nqx:ready', onReady); d.addEventListener('nqx:ready', onReady);

  function topH() { var t = d.getElementById('nqfTop'); return t ? t.getBoundingClientRect().height : 0; }
  function wide() { return !!(w.matchMedia && w.matchMedia('(min-width: 1100px)').matches); }
  function scrollToY(y) { try { w.scrollTo({ top: Math.max(0, y), behavior: reduce ? 'auto' : 'smooth' }); } catch (e) { w.scrollTo(0, Math.max(0, y)); } }
  function paintBars() {
    [S.bar, S.seg].forEach(function (nav) {
      if (!nav) return;
      [].forEach.call(nav.querySelectorAll('[data-tab]'), function (a) {
        var on = a.getAttribute('data-tab') === S.tab;
        a.classList.toggle('is-on', on);
        a.setAttribute('aria-selected', on ? 'true' : 'false');
        a.tabIndex = on ? 0 : -1;
        if (on && nav === S.bar && S.ready) {   // the active item glides into view in the scrollable dock
          var r = a.getBoundingClientRect(), nr = nav.getBoundingClientRect();
          if (r.left < nr.left + 8 || r.right > nr.right - 8) try { nav.scrollBy({ left: r.left - nr.left - (nr.width - r.width) / 2, behavior: reduce ? 'auto' : 'smooth' }); } catch (e) { nav.scrollLeft += r.left - nr.left; }
        }
      });
      var glow = nav.querySelector('.nqf-glow'), cur = nav.querySelector('[data-tab].is-on');
      if (glow && cur) { glow.style.transform = 'translateX(' + cur.offsetLeft + 'px)'; glow.style.width = cur.offsetWidth + 'px'; glow.hidden = false; } else if (glow) glow.hidden = true;
    });
    d.documentElement.setAttribute('data-nqf-tab', S.tab || '');
  }
  /** show(tab, {target, scroll, focus}): one tab on, the rest hidden; target = an element to scroll to inside it */
  function show(id, o) {
    o = o || {};
    id = ALIAS[id] || id;
    if (IDS.indexOf(id) < 0) id = 'command';
    var changed = id !== S.tab, from = S.tab ? panel(S.tab) : null, dir = S.tab && IDS.indexOf(id) < IDS.indexOf(S.tab) ? -1 : 1;
    S.tab = id;
    if (!all) IDS.forEach(function (k) { var p = panel(k); if (!p) return; var on = k === id; if (p.hidden === on) p.hidden = !on; });
    if (changed || !S.stationed) station(id, dir);   // gl v7: the world flies to the section's station on EVERY switch, first paint and deep links too
    if (changed && S.ready && !reduce && !all) { warp(dir); transition(from, panel(id), dir); }
    if (id !== 'command' && S.ready) (w.requestAnimationFrame || setTimeout)(function () { setTimeout(later, 0); });   // the old cards' styles/scripts after the tap's frame (motion v7: onTap 133 ms)
    paintBars();
    ss(id);
    if (o.url !== false) { try { w.history.replaceState(w.history.state, '', '#' + (o.target && o.target.id ? o.target.id : id)); } catch (e) { /* file:// */ } }
    mountPanel(id);
    if (changed) {
      try { w.dispatchEvent(new CustomEvent('nqx:tab', { detail: { tab: id } })); } catch (e) { /* old */ }
      setTimeout(function () { try { w.dispatchEvent(new Event('resize')); } catch (e) { /* old */ } }, 60);   // after the tap's frame (motion: onTap 162 ms)
    }
    if (o.target) {
      var t = o.target;
      if (t.tagName === 'DETAILS') t.open = true;
      var dt = t.closest && t.closest('details'); if (dt) dt.open = true;
      (w.requestAnimationFrame || setTimeout)(function () { scrollToY(t.getBoundingClientRect().top + w.scrollY - topH() - (wide() ? 64 : 8)); });
      pin(id, t);
    } else if (o.scroll) {
      var p = panel(id); if (!p) return;
      var y = p.getBoundingClientRect().top + w.scrollY - topH() - (wide() ? 64 : 8);
      if (y < 48 && w.scrollY < 48) return;   // already at the top: no tiny scroll under the section's entrance (motion v7: Perf CLS 0.17 + 0.19)
      if (!wide() || w.scrollY > y) scrollToY(y);
    }
    if (o.focus) { var b = (S.bar && !wide() ? S.bar : S.seg); var a = b && b.querySelector('[data-tab="' + id + '"]'); if (a) try { a.focus({ preventScroll: true }); } catch (e) { a.focus(); } }
  }
  /** a section transition: x-motion's when it is there (NQX.motion.section(from, to, {dir})), else a 260 ms slide + fade (transform / opacity) */
  function station(id, dir) {
    var G = w.NQX && w.NQX.gl; if (!G || typeof G.station !== 'function') return;   // gl not in yet: 'nqx-gl-ready' below catches up
    S.stationed = id; try { G.station(id, { dir: dir || 1 }); } catch (e) { /* the world stays where it is */ }
  }
  /** v8: a 340 ms warp over the switch (light streaks from the centre, a chroma flash), in step with gl's camera flight; CSS only, off with reduced motion */
  var warpT = 0;
  function warp(dir) {
    if (reduce || (w.NQX && w.NQX.motion && w.NQX.motion.low && w.NQX.motion.low())) return;
    var F = w.NQX && w.NQX.film;   // film v8: its 2D sting (one reused canvas) when it is on the page; 0 = it decided not to play (low motion / the opening)
    if (F && typeof F.sting === 'function') { try { F.sting('warp', { dir: dir }); return; } catch (e) { /* ours below */ } }
    var r = d.documentElement; r.classList.remove('nqf-warp'); void r.offsetWidth; r.style.setProperty('--nq-wd', dir < 0 ? '-1' : '1'); r.classList.add('nqf-warp');
    clearTimeout(warpT); warpT = setTimeout(function () { r.classList.remove('nqf-warp'); }, 420);
  }
  w.addEventListener('nqx-gl-ready', function () { if (S.tab) station(S.tab, 1); });
  function transition(from, to, dir) {
    if (!to) return;
    var M = w.NQX && w.NQX.motion;
    if (M && typeof M.low === 'function' && M.low()) return;
    if (M && typeof M.section === 'function') { try { M.section(from, to, { dir: dir }); return; } catch (e) { /* ours below */ } }
    to.classList.remove('nqf-in-l', 'nqf-in-r'); void to.offsetWidth; to.classList.add(dir < 0 ? 'nqf-in-l' : 'nqf-in-r');
  }
  var pinT = 0;
  function pin(tab, t) {   // the cards above the target fill in late: keep it in place ~8 s, unless the owner moves
    clearInterval(pinT);
    var moved = false, mv = function () { moved = true; }, t0 = Date.now();
    ['touchstart', 'wheel', 'keydown', 'pointerdown'].forEach(function (k) { w.addEventListener(k, mv, { passive: true, once: true }); });
    pinT = setInterval(function () {
      if (moved || S.tab !== tab || Date.now() - t0 > 8000) { clearInterval(pinT); return; }
      if (Date.now() - t0 < 700) return;   // the smooth scroll first
      var dy = t.getBoundingClientRect().top - topH() - (wide() ? 64 : 8);
      if (Math.abs(dy) > 4) w.scrollTo(0, Math.max(0, w.scrollY + dy));
    }, 250);
  }
  function onTap(e) {
    var a = e.target.closest && e.target.closest('[data-tab]'); if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
    e.preventDefault(); tick();
    var id = a.getAttribute('data-tab');
    if (id === S.tab) { scrollToY(0); return; }
    // the tap's frame paints only the dock's new state; the section switch runs in the next task (lead/motion v7: onTap 142 ms)
    [].forEach.call(d.querySelectorAll('[data-tab]'), function (t) { t.classList.toggle('nqf-tapped', t.getAttribute('data-tab') === id); });
    (w.requestAnimationFrame || setTimeout)(function () { setTimeout(function () { [].forEach.call(d.querySelectorAll('.nqf-tapped'), function (t) { t.classList.remove('nqf-tapped'); }); show(id, { scroll: true }); }, 0); });
  }
  function onKey(e) {
    var a = e.target.closest && e.target.closest('[data-tab]'); if (!a) return;
    var K = DOCK.map(function (t) { return t[0]; }), i = K.indexOf(a.getAttribute('data-tab')), n = null;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') n = K[(i + 1) % K.length];
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') n = K[(i + K.length - 1) % K.length];
    else if (e.key === 'Home') n = K[0]; else if (e.key === 'End') n = K[K.length - 1];
    if (!n) return; e.preventDefault(); show(n, { focus: true });
  }
  function icon(T) { var I = w.NQX && w.NQX.icons, D = w.NQX && w.NQX.design, x = null; try { x = I && I.get ? I.get(T[0]) : D && D.icon ? D.icon(T[0]) : null; } catch (e) { x = null; } return x && x.nodeType === 1 ? x : svg(T[3]); }
  function paintIcons() {   // design v6's icon set, when the kit ships one, replaces the shell's own line icons
    [S.bar, S.seg].forEach(function (nav) { if (!nav) return; [].forEach.call(nav.querySelectorAll('[data-tab]'), function (a) {
      var T = TABS[IDS.indexOf(a.getAttribute('data-tab'))], old = a.querySelector('svg'); if (!T || !old) return;
      var n = icon(T); if (n !== old && n.tagName && n.tagName.toLowerCase() === 'svg') { n.setAttribute('aria-hidden', 'true'); a.replaceChild(n, old); }
    }); });
  }
  function buildTab(T, cls) {
    var a = el('a', cls); a.href = '#' + T[0]; a.setAttribute('data-tab', T[0]); a.setAttribute('role', 'tab');
    a.setAttribute('aria-controls', 'nqf-' + T[0]); a.setAttribute('aria-label', T[2]); a.title = T[2];
    a.appendChild(icon(T)); a.appendChild(el('span', null, T[1] === 'Perf' && cls.indexOf('nqf-sg') >= 0 ? 'Performance' : T[1] === 'Ports' && cls.indexOf('nqf-sg') >= 0 ? 'Data Ports' : T[1]));
    return a;
  }
  function buildBars() {
    var seg = d.getElementById('nqfSeg');
    if (seg && !seg.querySelector('[data-tab]')) { var g0 = el('i', 'nqf-glow'); g0.hidden = true; seg.appendChild(g0); DOCK.forEach(function (T) { seg.appendChild(buildTab(T, 'nqf-sg')); }); }
    S.seg = seg;
    var bar = el('nav', 'nqf-bar nqf-dock'); bar.setAttribute('role', 'tablist'); bar.setAttribute('aria-label', 'NQ dashboard sections'); bar.setAttribute('data-nq-nopull', '');
    var g = el('i', 'nqf-glow'); g.hidden = true; bar.appendChild(g);
    DOCK.forEach(function (T) { bar.appendChild(buildTab(T, 'nqf-dk')); });
    d.body.appendChild(bar); S.bar = bar;
    [bar, seg].forEach(function (n) {
      if (!n) return;
      n.addEventListener('click', onTap); n.addEventListener('keydown', onKey);
      n.addEventListener('pointerdown', function (e) { var t = e.target.closest && e.target.closest('[data-tab]'); if (t) t.classList.add('is-press'); });
      ['pointerup', 'pointercancel', 'pointerleave'].forEach(function (k) { n.addEventListener(k, function (e) { var t = e.target.closest && e.target.closest('[data-tab]'); if (t) t.classList.remove('is-press'); }); });
    });
    w.addEventListener('resize', function () { paintBars(); });
  }

  /** verdict(levels): the top bar's word from each account's level ('go' | 'wait' | 'halt'): GO when any account may trade */
  /** verdict(levels, done): GO only when an account may trade AND its bots still can today; every live bot done = grey DONE; nothing = grey NO DATA */
  function verdict(levels, done) {
    var n = levels.length, go = 0, wait = 0, halt = 0;
    levels.forEach(function (l) { if (l === 'go') go++; else if (l === 'halt') halt++; else if (l === 'wait') wait++; });
    if (!n) return { v: 'none', word: 'NO DATA', sub: '' };
    if (done) return { v: 'done', word: 'DONE', sub: 'for today' };
    if (go) return { v: 'go', word: 'GO', sub: go + ' of ' + n };
    if (wait) return { v: 'wait', word: 'WAIT', sub: halt ? halt + ' halted' : 'all ' + n };
    return { v: 'halt', word: 'HALT', sub: 'all ' + n };
  }
  /** doneToday(post, bot): the cockpit's rule (x-cockpit doneToday): the bot's glance stage / wait says "done for today", else the post's model_state
   * line "LIT: done for today (...)"; only when it is the same ET day as now and at most 6 h old */
  var etFmt = null;
  function etDay(t) { try { etFmt = etFmt || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }); return etFmt.format(new Date(t * 1000)); } catch (e) { return null; } }
  function doneToday(lite, bot) {
    var now = Date.now() / 1000, same = function (t) { return t != null && isFinite(t) && now - t <= 6 * 3600 && etDay(t) !== null && etDay(t) === etDay(now); };
    var g = lite && lite.pc && lite.pc.glance, gt = g ? +g.t : null, bots = (g && g.bots) || [];
    for (var i = 0; i < bots.length; i++) {
      var b = bots[i]; if (!b || String(b.id || '').toLowerCase() !== bot) continue;
      if (same(gt) && (/done for today/i.test(String(b.stage || '')) || /done for today/i.test(String(b.wait || '')))) return true;
    }
    var pt = lite ? +lite.t : null, ms = [lite && lite.model_state, lite && lite.pc && lite.pc.model_state], want = new RegExp('^\\s*' + bot + '\\s*:', 'i');
    for (var k = 0; k < ms.length; k++) {
      var lines = [].concat(ms[k] == null ? [] : ms[k]).map(function (x) { return String(x == null ? '' : x); }).join('\n').split('\n');
      for (var m = 0; m < lines.length; m++) if (want.test(lines[m]) && /done for today/i.test(lines[m]) && same(pt)) return true;
    }
    return false;
  }
  /** LIT's next entry window after a done day: the next weekday 02:00 ET (Sunday's reopen counts for Monday) */
  function nextEntry() {
    var wd = null; try { wd = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short' }).format(new Date()); } catch (e) { return '02:00 ET'; }
    var next = { Mon: 'Tue', Tue: 'Wed', Wed: 'Thu', Thu: 'Fri', Fri: 'Mon', Sat: 'Mon', Sun: 'Mon' }[wd] || '';
    return next + ' 02:00 ET';
  }
  function botOn(lite, bot) { var g = lite && lite.pc && lite.pc.glance, bots = (g && g.bots) || []; for (var i = 0; i < bots.length; i++) if (bots[i] && bots[i].id === bot) return bots[i].on !== false && !!bots[i].armed; return false; }
  function readGates() {
    var box = d.getElementById('gates'), b = d.getElementById('nqfVerdict'); if (!box || !b) return;
    var rows = box.querySelectorAll('.dk-gate');
    var lv = [].map.call(rows, function (r) { return /\bgo\b/.test(r.className) ? 'go' : /\bhalt\b/.test(r.className) ? 'halt' : 'wait'; });
    var F = w.NQ_FEED, lite = null; try { lite = F && F.cached ? F.cached() : null; } catch (e) { lite = null; }
    var age = lite && isFinite(+lite.t) ? Date.now() / 1000 - (+lite.t) : null, V;
    if (!demo && age === null) V = { v: 'none', word: 'NO DATA', sub: 'no PC report' };   // gate rows without a PC post are not a verdict
    else if (!demo && age > 20 * 60) V = { v: 'none', word: 'STALE', sub: 'PC ' + (age < 3600 ? Math.round(age / 60) + 'm' : age < 172800 ? Math.round(age / 3600) + 'h' : Math.round(age / 86400) + 'd') };
    else {
      var litDone = doneToday(lite, 'lit'), atlasOn = botOn(lite, 'atlas') && !doneToday(lite, 'atlas');
      V = verdict(lv, litDone);   // LIT done for today = grey DONE (QA 12-03: never a green GO after the day's trade)
      if (litDone) V.sub = atlasOn ? 'LIT · ATLAS on' : 'next ' + nextEntry();
    }
    S.verdict = V;
    b.setAttribute('data-v', V.v); b.querySelector(':scope > b').textContent = V.word; b.querySelector(':scope > small').textContent = V.sub;
    b.setAttribute('aria-label', 'Bots verdict: ' + V.word + (V.sub ? ', ' + V.sub : '') + (demo ? ' (example numbers)' : '') + '. Tap for each account');
    try { w.dispatchEvent(new CustomEvent('nqf:verdict', { detail: V })); } catch (e) { /* old */ }
  }
  function watchGates() {
    var box = d.getElementById('gates'); if (!box) return;
    readGates();
    if (w.MutationObserver) new MutationObserver(readGates).observe(box, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
    var F = w.NQ_FEED; if (F && F.on) try { F.on(function () { readGates(); }); } catch (e) { /* the gate rows still drive it */ }
    var b = d.getElementById('nqfVerdict');
    if (b) b.addEventListener('click', function () { tick(); show('trade', { target: d.getElementById('gateCard') }); });
  }

  /** the top bar's PC chip (critic round 2: 'PC 6m · 4'): the report's age + how many bots are armed (nqnav's own rule, BLITZ never counted);
   *  a tap opens nqnav's PC sheet (its pill stays hidden) */
  function pcChip() {
    var c = d.getElementById('nqfPc'); if (!c) return;
    var paint = function () {
      var F = w.NQ_FEED, lite = null; try { lite = F && F.cached ? F.cached() : null; } catch (e) { lite = null; }
      var N = w.NQNAV, t = lite && isFinite(+lite.t) ? +lite.t : null, age = t == null ? null : Math.max(0, Date.now() / 1000 - t);
      var arm = N && N.armedOf && lite ? N.armedOf(lite) : null;
      var txt = age == null ? '—' : (N && N.ago ? N.ago(age) : Math.round(age / 60) + 'm') + (arm ? ' · ' + arm.length : '');
      c.setAttribute('data-lv', age == null ? 'none' : age < 1200 ? 'ok' : age < 3600 ? 'warn' : 'bad');
      c.querySelector('small').textContent = txt;
      c.setAttribute('aria-label', age == null ? 'PC report: none yet. Tap for details' : 'PC report ' + txt.replace(' · ', ' ago, armed bots: ') + '. Tap for details');
    };
    paint(); setInterval(paint, 30000);
    var F = w.NQ_FEED; if (F && F.on) try { F.on(paint); } catch (e) { /* the timer paints */ }
    c.addEventListener('click', function () { tick(); var p = d.querySelector('[data-nq-pc-pill] .nqn-pill') || d.querySelector('.nqn-float'); if (p) p.click(); });
  }
  function seatAsk() {
    var tags = d.querySelector('#nqfTop > .tags'); if (!tags) return;
    function move() { var b = d.querySelector('body > .oly-ask-btn'); if (!b) return false; tags.insertBefore(b, tags.firstChild); b.classList.add('nqf-ask'); return true; }
    if (move() || !w.MutationObserver) return;
    var mo = new MutationObserver(function () { if (move()) mo.disconnect(); });
    mo.observe(d.body, { childList: true });
    setTimeout(function () { mo.disconnect(); }, 15000);
  }

  /** the old cards' styles + scripts (#nqfLater): after the load event + idle, or at once when a section other than Command opens */
  var laterDone = false;
  function later() {
    if (laterDone) return; laterDone = true;
    var t = d.getElementById('nqfLater'); if (!t || !t.content) return;
    [].forEach.call(t.content.childNodes, function (n) {
      if (n.nodeType !== 1) return;
      if (n.tagName === 'SCRIPT') { var s = d.createElement('script'); if (n.getAttribute('type') === 'module') s.type = 'module'; else s.async = false; s.src = n.getAttribute('src'); d.body.appendChild(s); }
      else d.head.appendChild(n.cloneNode(true));
    });
  }
  function ambient() {   // x-gl paints the page's ambient itself once loaded: load the kit (gl included) right after the first paint
    var go = function () { kit(); (w.requestIdleCallback || function (f) { setTimeout(f, 800); })(later, { timeout: 3000 }); };
    if (d.readyState === 'complete') setTimeout(go, 0); else w.addEventListener('load', go, { once: true });
  }
  function start() {
    var html = d.documentElement;
    if (all) html.classList.add('nqf-all');
    if (demo) html.classList.add('nqf-demo');
    buildBars();
    var first = tabOf(w.location.hash);
    var id = first && first.tab ? first.tab : (ss() && IDS.indexOf(ss()) >= 0 ? ss() : 'command');
    show(id, { url: !!(first && first.tab), target: first && first.tab ? first.target : null });
    if (all || id !== 'command') later();
    if (all) IDS.forEach(mountPanel);
    S.ready = true;
    w.addEventListener('hashchange', function () { var t = tabOf(w.location.hash); if (t && t.tab) show(t.tab, { target: t.target, scroll: !t.target }); });
    d.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a[href^="#"]'); if (!a || e.defaultPrevented || a.hasAttribute('data-tab')) return;
      var t = tabOf(a.getAttribute('href')); if (!t || !t.tab) return;
      e.preventDefault(); show(t.tab, { target: t.target, scroll: !t.target });
    });
    watchGates();
    seatAsk();
    pcChip();
    var NC = w.NQCHART, cc = d.getElementById('chartCard');   // the chart lane has the old card's place: the old view (lightweight-charts 61 KB gz + nqchart.js) never loads
    if (NC && NC.S && cc && cc.getAttribute('data-nqx-moved') && !NC.S.viewLoad) { NC.S.viewLoad = true; S.heldView = true; }
    ambient();
    html.classList.add('nqf-ready');
  }
  // ---------- v8: NQX.tilt, the ONE tilt + scroll parallax source for every lane (and the shared 3D world) ----------
  // get() -> {x, y, sy}: x/y in -1..1 (phone tilt, or the pointer on a desktop), sy = scroll in screens; on(fn) -> off(); live = tilt flowing.
  // CSS: --nq-tx / --nq-ty on <html> (written only when they change; scroll sy goes to on() subscribers, never the root). iPhone asks for motion only inside a tap (never a prompt out of the blue); a 'no' is kept.
  // Off (all 0) with reduced motion or NQX.motion.low(); paused while the tab is hidden. One rAF, only while something moves.
  (function () {
    var X = w.NQX = w.NQX || {}; if (X.tilt) return;
    var SY = w.scrollY || 0, VH = w.innerHeight || 1, lastX = '', lastY = '';
    var T = { x: 0, y: 0, sy: 0 }, goal = { x: 0, y: 0 }, subs = [], raf = 0, base = null, asked = false, root = d.documentElement;
    var off = function () { try { return reduce || !!(X.motion && X.motion.low && X.motion.low()); } catch (e) { return reduce; } };
    var clamp1 = function (v) { return v > 1 ? 1 : v < -1 ? -1 : v; };
    function frame() {
      raf = 0; if (d.hidden) return;
      var k = off() ? 1 : 0.12, still = true;
      if (off()) { goal.x = goal.y = 0; }
      ['x', 'y'].forEach(function (a) { var v = T[a] + (goal[a] - T[a]) * k; if (Math.abs(v - T[a]) > 0.0005) still = false; T[a] = Math.abs(v) < 0.0005 ? 0 : v; });
      var sy = SY / Math.max(1, VH); if (Math.abs(sy - T.sy) > 0.0005) { T.sy = sy; still = false; }   // cached in the events: no layout read inside the frame (motion v8)
      var sx = T.x.toFixed(3), sty = T.y.toFixed(3);   // the root vars only when their text changes (an inherited var on <html> restyles the whole page); scroll is for subscribers only
      if (sx !== lastX) { lastX = sx; root.style.setProperty('--nq-tx', sx); } if (sty !== lastY) { lastY = sty; root.style.setProperty('--nq-ty', sty); }
      for (var i = 0; i < subs.length; i++) { try { subs[i](T); } catch (e) { /* a lane's own */ } }
      if (!still) kick();
    }
    function kick() { if (!raf) raf = (w.requestAnimationFrame || setTimeout)(frame); }
    function orient(e) {
      if (e.gamma == null || e.beta == null) return; X.tilt.live = true;
      if (!base) base = { b: e.beta, g: e.gamma };
      base.b += (e.beta - base.b) * 0.01; base.g += (e.gamma - base.g) * 0.01;   // the resting pose drifts toward how the phone is held
      goal.x = clamp1((e.gamma - base.g) / 25); goal.y = clamp1((e.beta - base.b) / 25); kick();
    }
    var listening = false;
    function listen() { if (!listening) { listening = true; w.addEventListener('deviceorientation', orient, { passive: true }); } }
    /** enable(): call from a tap (iOS asks then); -> Promise('device' | 'pointer' | 'off'). gl's NQX.gl.tilt.enable() calls this. */
    function enable() {
      if (off()) return Promise.resolve('off');
      var fine = !!(w.matchMedia && w.matchMedia('(pointer: fine)').matches);
      if (DO && typeof DO.requestPermission === 'function') {
        asked = true;
        try { return DO.requestPermission().then(function (r) { if (r === 'granted') { listen(); return 'device'; } return fine ? 'pointer' : 'off'; }, function () { return fine ? 'pointer' : 'off'; }); } catch (e) { return Promise.resolve(fine ? 'pointer' : 'off'); }
      }
      if (DO) { listen(); return Promise.resolve('device'); }
      return Promise.resolve(fine ? 'pointer' : 'off');
    }
    var DO = w.DeviceOrientationEvent;
    if (DO && typeof DO.requestPermission === 'function') {   // iOS 13+: only from a user gesture, once
      w.addEventListener('pointerup', function ask() {
        if (asked || off()) return; asked = true; w.removeEventListener('pointerup', ask, true);
        try { var GT = X.gl && X.gl.tilt; if (GT && typeof GT.enable === 'function') GT.enable(); } catch (e) { /* gl's own */ }
        enable();
      }, true);
    } else if (DO) listen();
    w.addEventListener('pointerup', function glTilt() {   // gl v8: NQX.gl.tilt.enable() from the first tap on every phone (iOS asks above, inside the same tap)
      try { var GT = X.gl && X.gl.tilt; if (GT && typeof GT.enable === 'function' && !off()) { GT.enable(); w.removeEventListener('pointerup', glTilt, true); } } catch (e) { /* gl's own */ }
    }, true);
    if (w.matchMedia && w.matchMedia('(pointer: fine)').matches) w.addEventListener('pointermove', function (e) {
      if (X.tilt.live && e.pointerType !== 'mouse') return;
      goal.x = clamp1((e.clientX / Math.max(1, w.innerWidth)) * 2 - 1) * 0.6; goal.y = clamp1((e.clientY / Math.max(1, w.innerHeight)) * 2 - 1) * 0.6; kick();
    }, { passive: true });
    w.addEventListener('scroll', function () { SY = w.scrollY || 0; kick(); }, { passive: true });
    w.addEventListener('resize', function () { VH = w.innerHeight || 1; SY = w.scrollY || 0; }, { passive: true });
    d.addEventListener('visibilitychange', kick);
    X.tilt = { live: false, enable: enable, get: function () { return { x: T.x, y: T.y, sy: T.sy }; },
      on: function (fn) { subs.push(fn); kick(); return function () { var i = subs.indexOf(fn); if (i >= 0) subs.splice(i, 1); }; },
      get enabled() { return !off(); } };
    kick();
  })();
  ctx.tilt = w.NQX.tilt;   // every lane gets it in ctx too

  w.NQF = { TABS: TABS, DOCK: DOCK, tabOf: tabOf, verdict: verdict, show: show, current: function () { return S.tab; }, ctx: ctx, mount: mountSlot, need: need, SHIM: SHIM, verdictNow: function () { return S.verdict; }, doneToday: doneToday, have: have, addJs: addJs, base: base };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start); else start();
})();
