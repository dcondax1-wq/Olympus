/* DASH v5 frame (dash-frame 2026-12-03): the NQ home's shell. index.html holds the markup (top bar #nqfTop, screen 1 #nqfNow, the tab panels
 * [data-nqf-panel], the lane slots [data-nqx]); this file makes it work:
 *  - 7 tabs: Trade / Accounts / Performance / Market / System / Journal / More. Phones: a bottom bar (nqnav's dock look, thumb reach);
 *    1100 px+: a segmented bar on top of the right column (CSS shows one or the other; both are built from TABS, one state).
 *  - Deep links: #trade #accounts #perf #market #system #journal #more; an old card link (#gateCard, #pastCard, ...) opens the tab that holds
 *    the card and scrolls to it. The tab sits in the URL through replaceState (no history spam); the last tab is kept for the visit only.
 *  - Lazy mounting: a lane slot mounts on its tab's first open: window.NQX.<lane>.mount(el, ctx). A slot with data-src / data-css loads the
 *    lane's files then; a lane that loads later says window.dispatchEvent(new CustomEvent('nqx:ready', { detail: '<lane>' })).
 *    ctx = { feed, base, demo, tab }: feed.json(url) = the page's early read (window.NQ_EARLY) or one GET; feed.home() = ../home.json;
 *    feed.pc = window.NQ_FEED (nqfeed.js: latest(), cached(), on(fn)); base = this folder's URL; demo = ?demo=1.
 *    A slot stays hidden until its lane mounts (never an empty box); a lane that throws stays hidden (console.warn) and the page goes on.
 *  - The top bar's verdict: GO / WAIT / HALT read from the page's own gate card (#gates, drawn by nq.js from the PC's numbers); tap = the gates.
 *  - Every tab switch fires 'nqx:tab' (detail.tab) and a window resize (charts in a panel that was hidden measure again).
 * ES5 for Safari 16, text only through textContent, no storage but sessionStorage 'nqf.tab'. window.NQF for lanes and tests. */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.NQF) return;
  var me = d.currentScript;
  var base = (function () { try { return new w.URL('./', me && me.src ? me.src : w.location.href).href; } catch (e) { return ''; } })();
  var reduce = !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var demo = /[?&]demo=1\b/.test(w.location.search || '');
  var all = /[?&]tabs=all\b/.test(w.location.search || '');

  // id, label (bar), long label, 24x24 stroke icon
  var TABS = [
    ['trade', 'Trade', 'Trade: the open trade and the chart', 'M7 4v3M7 17v3M17 6v3M17 15v4M5 7h4v10H5zM15 9h4v6h-4z'],
    ['accounts', 'Accounts', 'Accounts: eval and payout progress', 'M3 7h18v12H3zM3 11h18M7 15h4M16 4H8'],
    ['perf', 'Perf', 'Performance: week, month, the numbers', 'M4 19h16M5 15l4-4 3 3 7-7M15 7h4v4'],
    ['market', 'Market', 'Market: news, levels, the Brain', 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18'],
    ['system', 'System', 'System: PC and bot health', 'M3 5h18v11H3zM8 20h8M12 16v4M7 12l2-3 2 2 3-4 3 3'],
    ['journal', 'Journal', 'Journal: trades, story, replay', 'M6 3h11a2 2 0 0 1 2 2v16H8a2 2 0 0 1-2-2zM6 17a2 2 0 0 1 2-2h11M10 7h6M10 10h4'],
    ['more', 'More', 'More: every NQ room and link', 'M5 12h.01M12 12h.01M19 12h.01M5 12m-1.6 0a1.6 1.6 0 1 0 3.2 0a1.6 1.6 0 1 0-3.2 0M12 12m-1.6 0a1.6 1.6 0 1 0 3.2 0a1.6 1.6 0 1 0-3.2 0M19 12m-1.6 0a1.6 1.6 0 1 0 3.2 0a1.6 1.6 0 1 0-3.2 0']
  ];
  var IDS = TABS.map(function (t) { return t[0]; });
  var ALIAS = { performance: 'perf', accts: 'accounts', news: 'market', pc: 'system', health: 'system', trades: 'journal', chart: 'trade', now: 'trade' };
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
    var p = t.closest ? t.closest('[data-nqf-panel]') : null;
    return p ? { tab: p.getAttribute('data-nqf-panel'), target: t } : { tab: null, target: t };
  }

  // ---------- the feed context the lanes get ----------
  var ctx = {
    base: base, demo: demo, tab: null,
    feed: {
      early: w.NQ_EARLY || null,
      json: function (u) {
        var E = w.NQ_EARLY && w.NQ_EARLY.json;
        if (E && E[u]) return E[u];
        if (typeof fetch !== 'function') return Promise.resolve(null);
        var url; try { url = new w.URL(u, base).href; } catch (e) { return Promise.resolve(null); }
        if (url.indexOf(w.location.origin) !== 0) return Promise.resolve(null);   // same origin only
        return fetch(url, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
      },
      home: function () { return ctx.feed.json('../home.json'); },
      get pc() { return w.NQ_FEED || null; }
    }
  };

  // ---------- lane slots ----------
  function loadFiles(slot, then) {
    var lane = slot.getAttribute('data-nqx'), src = slot.getAttribute('data-src'), css = slot.getAttribute('data-css');
    if (S.loading[lane]) return; S.loading[lane] = 1;
    if (css && !d.querySelector('link[data-nqx-css="' + lane + '"]')) {
      var l = d.createElement('link'); l.rel = 'stylesheet'; l.href = css; l.setAttribute('data-nqx-css', lane); d.head.appendChild(l);
    }
    if (!src) return;
    var s = d.createElement('script'); s.src = src; s.setAttribute('data-nqx-src', lane);
    if (/\.mjs\b|[?&]module\b/.test(src) || slot.hasAttribute('data-module')) s.type = 'module';
    s.onload = then; s.onerror = function () { if (w.console) console.warn('nqx: ' + lane + ' did not load'); };
    d.body.appendChild(s);
  }
  function mountSlot(slot) {
    var lane = slot.getAttribute('data-nqx');
    if (!lane || S.mounted[lane]) return;
    var X = w.NQX && w.NQX[lane];
    if (!X || typeof X.mount !== 'function') { loadFiles(slot, function () { mountSlot(slot); }); return; }
    S.mounted[lane] = 1;
    try {
      ctx.tab = slot.closest ? (slot.closest('[data-nqf-panel]') || {}).getAttribute && slot.closest('[data-nqf-panel]').getAttribute('data-nqf-panel') : null;
      X.mount(slot, ctx);
      slot.hidden = false; slot.setAttribute('data-nqx-on', '1');
    } catch (e) { slot.hidden = true; if (w.console) console.warn('nqx: ' + lane + ' mount failed', e); }
  }
  function mountPanel(id) {
    var p = panel(id); if (!p) return;
    S.opened[id] = 1;
    [].forEach.call(p.querySelectorAll('[data-nqx]'), mountSlot);
  }
  w.addEventListener('nqx:ready', function (e) {
    var lane = e && e.detail, slot = lane && d.querySelector('[data-nqx="' + lane + '"]'); if (!slot) return;
    var p = slot.closest && slot.closest('[data-nqf-panel]');
    if (all || !p || S.opened[p.getAttribute('data-nqf-panel')]) mountSlot(slot);
  });

  // ---------- switching ----------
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
        var ink = a.querySelector('.nqn-ink');
        if (on && !ink && nav === S.bar) a.insertBefore(el('i', 'nqn-ink'), a.firstChild); else if (!on && ink) ink.remove();
      });
    });
    d.documentElement.setAttribute('data-nqf-tab', S.tab || '');
  }
  /** show(tab, {target, scroll, focus}): one tab on, the rest hidden; target = an element to scroll to inside it */
  function show(id, o) {
    o = o || {};
    id = ALIAS[id] || id;
    if (IDS.indexOf(id) < 0) id = 'trade';
    var changed = id !== S.tab;
    S.tab = id;
    if (!all) IDS.forEach(function (k) { var p = panel(k); if (!p) return; var on = k === id; if (p.hidden === on) p.hidden = !on; if (on && changed && !reduce && S.ready) { p.classList.remove('nqf-in'); void p.offsetWidth; p.classList.add('nqf-in'); } });
    paintBars();
    ss(id);
    if (o.url !== false) { try { w.history.replaceState(w.history.state, '', '#' + (o.target && o.target.id ? o.target.id : id)); } catch (e) { /* file:// */ } }
    mountPanel(id);
    if (changed) {
      try { w.dispatchEvent(new CustomEvent('nqx:tab', { detail: { tab: id } })); } catch (e) { /* old */ }
      try { w.dispatchEvent(new Event('resize')); } catch (e) { /* old */ }
    }
    if (o.target) {
      var t = o.target;
      if (t.tagName === 'DETAILS') t.open = true;
      var dt = t.closest && t.closest('details'); if (dt) dt.open = true;
      (w.requestAnimationFrame || setTimeout)(function () { scrollToY(t.getBoundingClientRect().top + w.scrollY - topH() - (wide() ? 64 : 8)); });
    } else if (o.scroll) {
      var p = panel(id); if (!p) return;
      var y = p.getBoundingClientRect().top + w.scrollY - topH() - (wide() ? 64 : 8);
      if (!wide() || w.scrollY > y) scrollToY(y);
    }
    if (o.focus) { var b = (S.bar && !wide() ? S.bar : S.seg); var a = b && b.querySelector('[data-tab="' + id + '"]'); if (a) try { a.focus({ preventScroll: true }); } catch (e) { a.focus(); } }
  }
  function onTap(e) {
    var a = e.target.closest && e.target.closest('[data-tab]'); if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
    e.preventDefault(); tick();
    var id = a.getAttribute('data-tab');
    if (id === S.tab) { scrollToY(0); return; }   // the tab you are on: back to the top (screen 1)
    show(id, { scroll: true });
  }
  function onKey(e) {
    var a = e.target.closest && e.target.closest('[data-tab]'); if (!a) return;
    var i = IDS.indexOf(a.getAttribute('data-tab')), n = null;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') n = IDS[(i + 1) % IDS.length];
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') n = IDS[(i + IDS.length - 1) % IDS.length];
    else if (e.key === 'Home') n = IDS[0]; else if (e.key === 'End') n = IDS[IDS.length - 1];
    if (!n) return; e.preventDefault(); show(n, { focus: true });
  }
  function buildTab(T, cls) {
    var a = el('a', cls); a.href = '#' + T[0]; a.setAttribute('data-tab', T[0]); a.setAttribute('role', 'tab');
    a.setAttribute('aria-controls', 'nqf-' + T[0]); a.setAttribute('aria-label', T[2]); a.title = T[2];
    a.appendChild(svg(T[3])); a.appendChild(el('span', null, T[1] === 'Perf' && cls.indexOf('nqf-sg') >= 0 ? 'Performance' : T[1]));
    return a;
  }
  function buildBars() {
    var seg = d.getElementById('nqfSeg');
    if (seg && !seg.firstChild) TABS.forEach(function (T) { seg.appendChild(buildTab(T, 'nqf-sg')); });
    S.seg = seg;
    var bar = el('nav', 'nqn-dock nqf-bar'); bar.setAttribute('role', 'tablist'); bar.setAttribute('aria-label', 'NQ dashboard sections');
    TABS.forEach(function (T) { bar.appendChild(buildTab(T, 'nqn-tab')); });
    d.body.appendChild(bar); S.bar = bar;
    [bar, seg].forEach(function (n) {
      if (!n) return;
      n.addEventListener('click', onTap); n.addEventListener('keydown', onKey);
      n.addEventListener('pointerdown', function (e) { var t = e.target.closest && e.target.closest('.nqn-tab'); if (t) t.classList.add('is-press'); });
      ['pointerup', 'pointercancel', 'pointerleave'].forEach(function (k) { n.addEventListener(k, function (e) { var t = e.target.closest && e.target.closest('.nqn-tab'); if (t) t.classList.remove('is-press'); }); });
    });
  }

  // ---------- the verdict (GO / WAIT / HALT from the page's own gate card) ----------
  /** verdict(levels): the top bar's word from each account's level ('go' | 'wait' | 'halt'): GO when any account may trade */
  function verdict(levels) {
    var n = levels.length, go = 0, wait = 0, halt = 0;
    levels.forEach(function (l) { if (l === 'go') go++; else if (l === 'halt') halt++; else if (l === 'wait') wait++; });
    if (!n) return { v: 'none', word: '-', sub: 'no accounts yet' };
    if (go) return { v: 'go', word: 'GO', sub: go + ' of ' + n };
    if (wait) return { v: 'wait', word: 'WAIT', sub: halt ? halt + ' halted' : 'all ' + n };
    return { v: 'halt', word: 'HALT', sub: 'all ' + n };
  }
  function readGates() {
    var box = d.getElementById('gates'), b = d.getElementById('nqfVerdict'); if (!box || !b) return;
    var rows = box.querySelectorAll('.dk-gate'); if (!rows.length && !box.querySelector('.dk-none')) return;
    var lv = [].map.call(rows, function (r) { return /\bgo\b/.test(r.className) ? 'go' : /\bhalt\b/.test(r.className) ? 'halt' : 'wait'; });
    var V = verdict(lv); S.verdict = V;
    b.setAttribute('data-v', V.v); b.querySelector('b').textContent = V.word; b.querySelector('small').textContent = V.sub;
    b.setAttribute('aria-label', 'Bots verdict: ' + V.word + ', ' + V.sub + (demo ? ' (example numbers)' : '') + '. Tap for each account');
  }
  function watchGates() {
    var box = d.getElementById('gates'); if (!box) return;
    readGates();
    if (w.MutationObserver) new MutationObserver(readGates).observe(box, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
    var b = d.getElementById('nqfVerdict');
    if (b) b.addEventListener('click', function () { tick(); show('trade', { target: d.getElementById('gateCard') }); });
  }

  // ---------- start ----------
  function start() {
    var html = d.documentElement;
    if (all) html.classList.add('nqf-all');
    buildBars();
    var first = tabOf(w.location.hash);
    var id = first && first.tab ? first.tab : (ss() && IDS.indexOf(ss()) >= 0 ? ss() : 'trade');
    show(id, { url: !!(first && first.tab), target: first && first.tab ? first.target : null });
    if (first && first.tab && first.target) {   // the cards above fill in after the first paint: settle on the card again, unless the owner moved
      var moved = false, mv = function () { moved = true; };
      ['touchstart', 'wheel', 'keydown', 'pointerdown'].forEach(function (k) { w.addEventListener(k, mv, { passive: true, once: true }); });
      var t0 = Date.now(), pin = setInterval(function () {   // ~5 s at most, 4 times a second, only when the card drifted
        if (moved || S.tab !== first.tab || Date.now() - t0 > 5000) { clearInterval(pin); return; }
        var dy = first.target.getBoundingClientRect().top - topH() - (wide() ? 64 : 8);
        if (Math.abs(dy) > 4) w.scrollTo(0, Math.max(0, w.scrollY + dy));
      }, 250);
    }
    if (all) IDS.forEach(mountPanel);
    S.ready = true;
    w.addEventListener('hashchange', function () { var t = tabOf(w.location.hash); if (t && t.tab) show(t.tab, { target: t.target, scroll: !t.target }); });
    // an in-page link to a card in another tab (the old "jump" links, the hero's chips): open its tab first
    d.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a[href^="#"]'); if (!a || e.defaultPrevented || a.hasAttribute('data-tab')) return;
      var t = tabOf(a.getAttribute('href')); if (!t || !t.tab) return;
      e.preventDefault(); show(t.tab, { target: t.target, scroll: !t.target });
    });
    watchGates();
    html.classList.add('nqf-ready');
  }
  w.NQF = { TABS: TABS, tabOf: tabOf, verdict: verdict, show: show, current: function () { return S.tab; }, ctx: ctx, mount: mountSlot };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start); else start();
})();
