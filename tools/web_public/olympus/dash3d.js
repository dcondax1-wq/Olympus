/* OLYMPUS DASH 3D loader (tools/web_public/olympus/dash3d.js, night-dash3dB 2026-12-07; owner: "tons of stuff 3D, every dashboard, things spinning,
 * moving, all the effects"). A classic script, ~4 kB, the ONLY eager file: it never slows the first paint.
 *
 *   <link rel="stylesheet" href="../olympus/dash3d.css?v=d1">
 *   <div class="d3-host" data-dash3d="emblem" data-d3-app="settings" data-d3-json="jarvis.json"></div>
 *   <script src="../olympus/dash3d.js?v=d2" defer></script>
 *
 * Kinds (dash3d-scenes.js): city (Data City: every live feed a building, height = freshness), funnel (Websites: leads flowing through the
 * pipeline), ring (an arena's apps as a carousel / constellation; data-d3-arena = nq | data | ... | az), emblem (the shared header: the app's
 * emblem spinning in a particle field, its status card's kpis as satellites). Every number comes from the JSON the page already reads.
 *
 * The 2D picture (dash3d-flat.js, no three.js) when: the kit is on LITE / Off (OLYMPUS.fx() low / off, or localStorage 'jfx' when the page has no
 * kit), a weak phone (Save-Data, 2G/3G, <= 4 GB), no WebGL, or the scene stepped down to it after slow frames. Reduced motion = the 3D drawn once
 * and still (it redraws only on a tap). Always after window 'load' + an idle slice, and only when the host nears the screen.
 * ?d3=flat / ?d3=3d forces one (tests). window.OLY_DASH3D = { list(), mount(el), mode(el) } is the test hook.
 */
(function () {
  'use strict';
  var W = window, D = document, me = D.currentScript;
  if (W.OLY_DASH3D) return;
  var BASE = (function () { try { return new URL('../', me && me.src ? me.src : D.baseURI).href; } catch (e) { return '../'; } })();
  var hosts = [];
  function ls(k) { try { return W.localStorage.getItem(k); } catch (e) { return null; } }
  function mq(q) { try { return W.matchMedia(q).matches; } catch (e) { return false; } }
  function force() { var m = /[?&]d3=(flat|3d)\b/.exec(W.location.search || ''); return m ? m[1] : ''; }
  function level() {
    var O = W.OLYMPUS;
    try { if (O && O.fx) return O.fx(); } catch (e) { /* the kit is optional */ }
    var v = ls('jfx'); if (v === 'ultra' || v === 'high' || v === 'low' || v === 'off') return v;
    return mq('(prefers-reduced-motion: reduce)') ? 'low' : 'high';
  }
  function weak() {
    try { var c = navigator.connection || {}, m = navigator.deviceMemory;
      return !!c.saveData || /(^|-)(2g|3g)$/.test(String(c.effectiveType || '')) || (typeof m === 'number' && m <= 4); } catch (e) { return false; }
  }
  function gl() { return !!(W.WebGLRenderingContext || W.WebGL2RenderingContext); }
  /** why this host draws flat ('' = it may draw 3D) */
  function flatWhy() {
    var f = force(); if (f === 'flat') return 'forced'; if (f === '3d') return gl() ? '' : 'no WebGL';
    var lv = level(); if (lv === 'off') return '3D Off'; if (lv === 'low') return 'LITE';
    if (weak()) return 'saving data'; if (!gl()) return 'no WebGL'; return '';
  }
  function still() { return mq('(prefers-reduced-motion: reduce)'); }
  function ctx(h) {
    return { base: BASE, kind: h.kind, still: still(), keep3d: force() === '3d', ultra: level() === 'ultra', O: W.OLYMPUS || null,
      fallback: function (why) { flat(h, why); } };
  }
  function prep(el) {
    if (!el.querySelector('.d3-stage')) { var s = D.createElement('div'); s.className = 'd3-stage'; el.insertBefore(s, el.firstChild); }
    if (!el.querySelector('.d3-cap')) { var c = D.createElement('div'); c.className = 'd3-cap'; c.setAttribute('aria-live', 'polite'); el.appendChild(c); }
  }
  function flat(h, why) {
    if (h.api && h.api.dispose) { try { h.api.dispose(); } catch (e) { /* gone */ } }
    h.api = null; h.mode = 'flat'; h.why = why || h.why || '';
    h.el.setAttribute('data-d3-mode', 'flat'); if (h.why) h.el.setAttribute('data-d3-why', h.why);
    var st = h.el.querySelector('.d3-stage'); if (st) st.textContent = '';
    return import(BASE + 'olympus/dash3d-flat.js?v=d1').then(function (m) { return m.mount(h.el, ctx(h)); })
      .then(function (api) { h.api = api; h.ok = true; }, function (e) { h.ok = false; h.err = String(e && e.message || e); });
  }
  function three(h) {
    h.mode = '3d'; h.el.setAttribute('data-d3-mode', still() ? 'still' : '3d');
    return import(BASE + 'olympus/dash3d-scenes.js?v=d1p').then(function (m) { return m.mount(h.el, ctx(h)); }).then(function (api) {
      if (!api) return flat(h, 'no WebGL');
      if (h.mode !== '3d') { try { api.dispose(); } catch (e) { /* stepped down meanwhile */ } return; }
      h.api = api; h.ok = true;
    }, function (e) { h.err = String(e && e.message || e); return flat(h, 'did not load'); });
  }
  function near(el, go) {
    if (!W.IntersectionObserver || !el.getClientRects().length) return go();
    var io = new IntersectionObserver(function (es) {
      for (var i = 0; i < es.length; i++) if (es[i].isIntersecting) { io.disconnect(); go(); return; }
    }, { rootMargin: '100% 0px 100% 0px' });
    io.observe(el);
  }
  function start(h) {
    var why = flatWhy();
    if (why) return flat(h, why);
    near(h.el, function () {
      var go = function () { if (!D.hidden) return three(h); var v = function () { if (!D.hidden) { D.removeEventListener('visibilitychange', v); three(h); } }; D.addEventListener('visibilitychange', v); };
      go();
    });
  }
  function mount(el) {
    if (!el || el.__d3) return null;
    hosts = hosts.filter(function (x) {            // a page redrew its panel: the old host's renderer goes (one GL context each)
      if (x.el.isConnected) return true;
      if (x.api && x.api.dispose) { try { x.api.dispose(); } catch (e) { /* gone */ } }
      x.mode = 'gone'; return false;
    });
    var h = { el: el, kind: el.getAttribute('data-dash3d') || 'emblem', mode: 'wait', ok: null, api: null };
    el.__d3 = h; hosts.push(h); el.classList.add('d3-host', 'd3-' + h.kind); prep(el);
    start(h);
    return h;
  }
  function scan() { var l = D.querySelectorAll('[data-dash3d]'); for (var i = 0; i < l.length; i++) mount(l[i]); }
  // the owner flips HD / LITE / Off: every host follows (3D <-> flat), nothing is stored here
  function relook() {
    hosts.forEach(function (h) {
      var why = flatWhy();
      if (why && h.mode === '3d') flat(h, why);
      else if (!why && h.mode === 'flat' && h.why !== 'slow') { if (h.api && h.api.dispose) { try { h.api.dispose(); } catch (e) { /* gone */ } } h.api = null; h.el.removeAttribute('data-d3-why'); three(h); }
    });
  }
  W.OLY_DASH3D = { base: BASE, mount: mount, scan: scan,
    list: function () { return hosts.map(function (h) { return { kind: h.kind, mode: h.mode, ok: h.ok, why: h.why || '', err: h.err || '', info: h.api && h.api.info ? h.api.info() : null }; }); },
    mode: function (el) { return el && el.__d3 ? el.__d3.mode : ''; },
    where: function (k, i) { var h = hosts[k]; return h && h.api && h.api.where ? h.api.where(i) : null; } };
  var after = function () {
    var idle = W.requestIdleCallback ? function (f) { W.requestIdleCallback(f, { timeout: 1500 }); } : function (f) { setTimeout(f, 200); };
    idle(function () { (W.requestAnimationFrame || setTimeout)(scan); });
  };
  if (D.readyState === 'complete') after(); else W.addEventListener('load', after, { once: true });
  try { if (W.OLYMPUS && W.OLYMPUS.onFx) W.OLYMPUS.onFx(relook); } catch (e) { /* no kit */ }
  W.addEventListener('storage', function (e) { if (e.key === 'jfx') relook(); });
}());
