/* FX10 (night-fx10, owner 2026-12-05: "more 3D like effects, zoom in and out"): the one small loader + glue for the fx10 modules.
 *   <script defer src="../olympus/fx10.js?v=1" data-fx="atmos scroll3d zoomnav num3d hero3d chartzoom" data-page="nq"></script>
 * Nothing here holds the first paint: every module (its css first, then its script) is added after the page's load event, on idle;
 * the ones with a mount (hero3d, chartzoom, acct3d) only when the mount is within one screen. LITE / save-data skips the heavy
 * decor (atmos, hero3d). Each module keeps its own 3D Off / reduced motion rules. Glue per page (data-page):
 *   nq       the Today deck's panels zoom open (zoomnav, the panel + its full account card), the sections fly in (scroll3d),
 *            the deck tips away as it leaves, the big $ rolls (num3d, in todaydeck.js), atmos behind everything
 *   accounts the 3D account carousel (acct3d) built from NQ_ACCOUNTS' own model; the front card zooms into the full card
 *   gate     the 6 tiles become floating islands (homeworld)
 * window.OLYMPUS_FX10 = { loaded(), load(name) } is the test hook. Reads only the page's own models; invents nothing. */
(function () {
  'use strict';
  var me = document.currentScript, D = document, W = window;
  if (!me || W.OLYMPUS_FX10) return;
  var site = new URL('../', me.src).href, V = me.getAttribute('data-v') || '1', page = me.getAttribute('data-page') || '';
  var want = (me.getAttribute('data-fx') || '').split(/\s+/).filter(Boolean), got = {};
  var FILES = { zoomnav: 'olympus/zoomnav', scroll3d: 'olympus/scroll3d', acct3d: 'olympus/acct3d', num3d: 'olympus/num3d',
    homeworld: 'olympus/homeworld', atmos: 'olympus/atmos3d', hero3d: 'nq/hero3d', chartzoom: 'nq/chartzoom' };
  var NEAR = { hero3d: '[data-hero3d]', chartzoom: '[data-chartzoom]', acct3d: '[data-acct3d]' }, HEAVY = { atmos: 1, hero3d: 1 };
  function lite() {
    try { var O = W.OLYMPUS; if (O && O.lite && O.lite()) return true; } catch (e) { /* kit missing */ }
    try { var c = navigator.connection || {}; return !!c.saveData || /(^|-)(2g|3g)$/.test(String(c.effectiveType || '')); } catch (e) { return false; }
  }
  function load(name) {
    if (got[name] || !FILES[name]) return got[name] && got[name].p;
    var rec = got[name] = { at: Math.round(performance.now()), ok: null };
    rec.p = new Promise(function (res) {
      var l = D.createElement('link'), done = false;
      l.rel = 'stylesheet'; l.href = site + FILES[name] + '.css?v=' + V;
      var js = function () {
        if (done) return; done = true;
        var s = D.createElement('script'); s.src = site + FILES[name] + '.js?v=' + V;
        s.onload = function () { rec.ok = true; res(true); glue(name); };
        s.onerror = function () { rec.ok = false; res(false); };
        D.body.appendChild(s);
      };
      l.onload = js; l.onerror = js; setTimeout(js, 3000);
      D.head.appendChild(l);
    });
    return rec.p;
  }
  function near(sel, fn) {
    var el = D.querySelector(sel);
    if (!el) return;
    if (!('IntersectionObserver' in W)) { fn(); return; }
    var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); fn(); } }, { rootMargin: '100% 0px' });
    io.observe(el);
  }

  // ------------------------------------------------------------------ glue that runs once a module is in
  function glue(name) {
    if (name === 'num3d' && page === 'nq' && W.NQ_DECK) { try { W.dispatchEvent(new Event('nq:deck')); } catch (e) { /* old browser */ } }   // the deck redraws its big $ as a rolling counter
    if (name === 'zoomnav' && W.OlyZoom) W.OlyZoom.onOpen = detail;
  }
  // what a zoomed card shows: the deck panel / carousel card on top, the page's own full account card under it (cloned, ids dropped)
  function bare(n) {
    var k = n.cloneNode(true);
    [k].concat([].slice.call(k.querySelectorAll('[id],[data-zoom],[data-dfx],[data-acct3d]'))).forEach(function (x) {
      x.removeAttribute('id'); x.removeAttribute('data-zoom'); x.removeAttribute('data-dfx'); x.removeAttribute('data-acct3d');
    });
    k.removeAttribute('style'); k.removeAttribute('tabindex'); k.removeAttribute('role');   // the live tilt / carousel position stay behind; inner bars keep their --v
    [].forEach.call(k.querySelectorAll('.a3-dim,.a3-rim,.dfx-sheen,canvas'), function (x) { x.remove(); });
    return k;
  }
  function detail(card) {
    var key = card.getAttribute('data-key');
    if (!key || !card.matches('.tdk-card,.a3-card')) return null;
    var box = D.createElement('div'); box.className = 'fx10-zd';
    var q = '[data-key="' + key.replace(/["\\]/g, '') + '"]', more = [];
    var acc = D.getElementById('acct-' + key);                            // nq/accounts.html: the full account card
    if (acc) more.push(acc);
    else [].forEach.call(D.querySelectorAll('#hero .hx-acc' + q + ', #goalCard .gl-tile' + q + ', .dk-acct' + q), function (n) { if (more.length < 3) more.push(n); });   // nq/index.html: the same account's hero row, goal ring, desk row
    if (card.matches('.tdk-card') || !more.length) box.appendChild(bare(card));
    more.forEach(function (n) { box.appendChild(bare(n)); });
    return box;
  }

  // ------------------------------------------------------------------ page markers (set before the modules load: they scan on arrival)
  function marks() {
    if (page === 'nq') {
      var app = D.getElementById('app');
      if (app) { app.setAttribute('data-zoom-root', ''); }
      if (want.indexOf('atmos') >= 0 && !lite()) D.body.setAttribute('data-atmos', '');
      var deck = D.getElementById('tdeck'); if (deck) deck.setAttribute('data-s3d-hero', '');
      // the cards below the first screen fly in from depth (never the deck, the chart's own box, or a fixed sheet)
      [].forEach.call(D.querySelectorAll('#app > section.ag-card, #app > section.tdc, #app > section.bn, #app > .nq-fold'), function (s) { s.setAttribute('data-s3d', ''); });
    }
    if (page === 'accounts') { var ap = D.getElementById('app'); if (ap) ap.setAttribute('data-zoom-nofab', ''); }   // the carousel is the zoom here; no overview button over the cards
    if (page === 'gate') {
      var g = D.querySelector('.g-agrid'); if (g) g.setAttribute('data-homeworld', '');
    }
  }

  // ------------------------------------------------------------------ accounts: the 3D carousel from the page's own model
  function el(t, c, x) { var e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
  function carousel() {
    var host = D.getElementById('a3Host'), tries = 0;
    if (!host) return;
    function fill(art, c) {
      art.querySelector('.a3-bal').textContent = c.balance || '-';
      var d = art.querySelector('.a3-day'); d.textContent = 'Today ' + (c.today || '-'); d.className = 'a3-day' + (c.todayLvl === 'ok' ? ' up' : c.todayLvl === 'bad' ? ' down' : '');
      art.querySelector('.a3-goal').textContent = c.goal ? (c.goal.label ? c.goal.label + ': ' : '') + c.goal.text : '';
      art.querySelector('.a3-more').textContent = 'Room left ' + (c.room || '-');
    }
    function cards() { var A = W.NQ_ACCOUNTS, M = A && A.S && A.S.model; return M && Array.isArray(M.cards) ? M.cards : null; }
    function build() {
      var cs = cards();
      if (!cs || !cs.length) { if (++tries < 40) setTimeout(build, 750); return; }
      cs.forEach(function (c) {
        var a = el('article'); a.setAttribute('data-key', c.key || ''); a.setAttribute('data-name', c.name || 'Account');
        var f = c.goal && typeof c.goal.frac === 'number' && isFinite(c.goal.frac) ? Math.max(0, Math.min(1, c.goal.frac)) : null;
        if (f !== null) { a.setAttribute('data-frac', f.toFixed(3)); a.setAttribute('data-ring-label', c.stage === 'Funded' ? 'to payout' : 'to pass'); }
        a.appendChild(el('h3', null, c.name || 'Account'));
        a.appendChild(el('div', 'a3-sub', [c.stage === 'Funded' ? 'FUNDED' : 'EVAL', c.plan].filter(Boolean).join(' · ')));
        a.appendChild(el('div', 'a3-bal')); a.appendChild(el('div', 'a3-day')); a.appendChild(el('div', 'a3-goal')); a.appendChild(el('div', 'a3-more'));
        fill(a, c); host.appendChild(a);
      });
      host.hidden = false; host.setAttribute('data-acct3d', '');
      load('zoomnav'); load('acct3d').then(function () { if (W.ACCT3D) W.ACCT3D.init(host); });
      setInterval(function () {                                   // the numbers follow the page's own re-renders (same accounts: text only)
        var now = cards(); if (!now) return;
        now.forEach(function (c) { var a = host.querySelector('[data-key="' + String(c.key).replace(/"/g, '') + '"]'); if (a) fill(a, c); });
      }, 20000);
    }
    build();
  }

  function start() {
    marks();
    var heavy = lite();
    want.forEach(function (n) {
      if (heavy && HEAVY[n]) return;
      if (page === 'accounts' && n === 'acct3d') return;          // built by carousel() once the cards exist
      if (NEAR[n]) near(NEAR[n], function () { load(n); }); else load(n);
    });
    if (page === 'accounts') carousel();
  }
  function soon() { setTimeout(function () { if (W.requestIdleCallback) requestIdleCallback(start, { timeout: 2000 }); else start(); }, 600); }
  if (D.readyState === 'complete') soon(); else addEventListener('load', soon, { once: true });
  W.OLYMPUS_FX10 = { loaded: function () { var o = {}; Object.keys(got).forEach(function (k) { o[k] = got[k].ok; }); return o; }, load: load };
})();
