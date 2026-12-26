/* NQ nav (night-nq-nav 2026-11-27; day-1218-oldlook 2026-12-18): ONE line makes any NQ page part of the app.
 *     <script src="nqnav.js?v=7e6" defer></script>          (pages in tools/web_public/nq/; it loads nqnav.css itself)
 * - THE NEW CHROME (owner 2026-12-18: "getting rid of all this old stuff there's still ways to get to it and I don't want anything with
 *   it"): it loads ../renaissance/chrome.js, the Renaissance pages' own frame (the "‹ Trading" top row with the light / dark button, the
 *   NQ pages' small row: Bots live, Live, Chart, Accounts, Order flow, Brains, PC health, and the Home / Trading / Planner / Agency /
 *   JARVIS / Data tab bar). The old NQ dock (Home / Live / Chart / Accounts / Flow / Brain / PC) and the floating "PC ..." pill with its
 *   sheet are gone: the PC's state lives on Home and Trading (the bot light). Guard: tests/test_no_old_nav.py.
 * - Pull down at the top = refresh: the page gets a cancelable 'nq:refresh' event (detail.done(): call it when your data is back);
 *   nobody claims it = the page reloads.
 * - Offline: a chip "Offline: the numbers are from your last visit" until the network is back (then a refresh).
 * - Haptics: navigator.vibrate where there is one, the iOS 18 switch tick elsewhere.
 * - No service worker here (the lead wires NQ precache in ../sw.js: one cache on the origin).
 * Classic script, no markup from data (textContent), same-origin + the public status feed only, no keys, no ids. window.NQNAV for pages/tests
 * (the pure helpers ago / armedOf / state stay for the pages and tests that read them). */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.NQNAV) return;
  var me = d.currentScript;
  var base = (function () { try { return new w.URL('./', me && me.src ? me.src : w.location.href).href; } catch (e) { return ''; } })();
  var framed = (function () { try { return w.top !== w; } catch (e) { return true; } })();
  var S = { chipOff: null, hap: null, ptr: null };

  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

  // ---------- age + armed (pure; pages and tests call these) ----------
  function ago(s) {
    if (s == null || !isFinite(s)) return '?';
    s = Math.max(0, Math.round(s));
    if (s < 60) return 'just now';
    if (s < 3600) return Math.round(s / 60) + 'm';
    if (s < 48 * 3600) return Math.round(s / 3600) + 'h';
    return Math.round(s / 86400) + 'd';
  }
  var NAMES = { lit: 'Zlarior 50K', atlas: 'ATLAS 25K', rapid: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2', rapid3: 'Rapid EOD 25K #3', b25k_2: 'Zlarior 25K #2', of: 'POSEIDON · order flow' };   // engine/brain_glance ids
  // ONE armed rule for every screen (olyfx 2026-12-07): the PC post's "ar" block (tools/pc_report.armed_core: per account id [on, armed] from
  // engine/brain_glance's live-gate rule). Armed = on AND armed AND the PC bot is not stopped (pc.running false). The hidden paper bot never
  // counts. nq/acctcore.js botsOf and gate/gate.js summarize read the same.
  function armedOf(lite) {
    var ar = lite && lite.ar, out = [];
    if (!ar || typeof ar !== 'object') return null;
    var stopped = !!(lite.pc && lite.pc.running === false);
    for (var k in ar) {
      if (!Object.prototype.hasOwnProperty.call(ar, k) || /blitz/i.test(k)) continue;   // the hidden paper bot never counts
      var v = ar[k]; if (v && v[0] && v[1] && !stopped) out.push(NAMES[k] || String(k).replace(/_/g, ' ').toUpperCase().slice(0, 14));
    }
    return out;
  }
  function state(lite, nowS) {
    var now = nowS || Date.now() / 1000;
    if (!lite || !isFinite(+lite.t)) return { lv: 'idle', age: null, armed: null };
    var age = now - (+lite.t), arm = armedOf(lite);
    return { lv: age < 20 * 60 ? 'ok' : age < 60 * 60 ? 'warn' : 'bad', age: age, armed: arm };
  }

  // ---------- haptics ----------
  function tick() {
    try { if (w.navigator.vibrate) { w.navigator.vibrate(8); return; } } catch (e) { /* no */ }
    try { if (!S.hap) { var l = el('label', 'nqn-hap'), c = el('input'); c.type = 'checkbox'; c.setAttribute('switch', ''); c.tabIndex = -1; l.setAttribute('aria-hidden', 'true'); l.appendChild(c); d.body.appendChild(l); S.hap = l; } S.hap.click(); } catch (e) { /* no */ }
  }

  // ---------- pull to refresh ----------
  function doRefresh() {
    var ptr = S.ptr, finished = false;
    function done() { if (finished) return; finished = true; if (ptr) { ptr.classList.remove('is-spin'); ptr.style.transform = 'translateY(-70px)'; ptr.style.opacity = '0'; } }
    var ev; try { ev = new CustomEvent('nq:refresh', { cancelable: true, detail: { done: done } }); } catch (e) { ev = null; }
    if (w.NQ_FEED && w.NQ_FEED.refresh) { try { w.NQ_FEED.refresh(true); } catch (e) { /* the page's own read */ } }
    if (ev && !w.dispatchEvent(ev)) { setTimeout(done, 6000); return; }   // the page took it
    setTimeout(function () { w.location.reload(); }, 220);
  }
  function setupPTR() {
    var ptr = el('div', 'nqn-ptr'); ptr.setAttribute('aria-hidden', 'true');
    var NS = 'http://www.w3.org/2000/svg', s = d.createElementNS(NS, 'svg'), c = d.createElementNS(NS, 'circle');
    s.setAttribute('viewBox', '0 0 24 24'); c.setAttribute('cx', '12'); c.setAttribute('cy', '12'); c.setAttribute('r', '9'); c.setAttribute('pathLength', '100'); c.style.strokeDasharray = '0 100';
    s.appendChild(c); ptr.appendChild(s); d.body.appendChild(ptr); S.ptr = ptr;
    var y0 = null, x0 = 0, pull = 0, armed = false, TH = 72;
    function skip(t) { return !t || !t.closest || t.closest('canvas, input, textarea, select, [data-nq-nopull], .oc-tabbar, .oc-sub, [contenteditable]'); }
    d.addEventListener('touchstart', function (e) {
      if (e.touches.length !== 1 || (w.scrollY || d.documentElement.scrollTop) > 0 || skip(e.target)) { y0 = null; return; }
      y0 = e.touches[0].clientY; x0 = e.touches[0].clientX; pull = 0; armed = false;
    }, { passive: true });
    d.addEventListener('touchmove', function (e) {
      if (y0 == null) return;
      var dy = e.touches[0].clientY - y0, dx = Math.abs(e.touches[0].clientX - x0);
      if (dy <= 0 || dx > dy) { if (pull) reset(); y0 = dy < -4 || dx > 12 ? null : y0; return; }
      pull = Math.min(130, dy * 0.55);
      var k = Math.min(1, pull / TH);
      ptr.style.opacity = String(Math.min(1, k * 1.4)); ptr.style.transform = 'translateY(' + (pull - 56) + 'px) rotate(' + (k * 270) + 'deg)';
      c.style.strokeDasharray = Math.round(k * 92) + ' 100';
      if (k >= 1 && !armed) { armed = true; ptr.classList.add('is-go'); tick(); } else if (k < 1 && armed) { armed = false; ptr.classList.remove('is-go'); }
    }, { passive: true });
    function reset() { pull = 0; armed = false; ptr.classList.remove('is-go'); ptr.style.opacity = '0'; ptr.style.transform = 'translateY(-70px)'; }
    d.addEventListener('touchend', function () {
      if (y0 == null) return; y0 = null;
      if (armed) { ptr.classList.remove('is-go'); ptr.classList.add('is-spin'); ptr.style.transform = 'translateY(14px)'; c.style.strokeDasharray = '70 100'; doRefresh(); }
      else reset();
    }, { passive: true });
  }

  // ---------- the offline chip ----------
  function offlineChip(off) {
    if (off && !S.chipOff) {
      var c = el('div', 'nqn-chip top off'), p = el('p'), x = el('button', null, '✕');
      c.setAttribute('role', 'alert');
      p.appendChild(el('b', null, 'Offline')); p.appendChild(d.createTextNode(': the numbers are from your last visit. They refresh when the network is back.'));
      x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.addEventListener('click', function () { tick(); c.remove(); });
      c.appendChild(p); c.appendChild(x); d.body.appendChild(c); S.chipOff = c;
    } else if (!off && S.chipOff) { S.chipOff.remove(); S.chipOff = null; }
  }

  // ---------- start ----------
  function css() {
    if (d.querySelector('link[data-nqnav]')) return;
    var l = d.createElement('link'); l.rel = 'stylesheet'; l.href = base + 'nqnav.css?v=8'; l.setAttribute('data-nqnav', ''); d.head.appendChild(l);
  }
  function chrome() {   // the new chrome (../renaissance/chrome.js): the top row, the NQ pages' row, the tab bar
    if (w.OlyChrome || d.querySelector('script[src*="renaissance/chrome.js"]')) return;
    var s = d.createElement('script'); s.src = base + '../renaissance/chrome.js?v=10'; s.async = true; (d.head || d.documentElement).appendChild(s);
  }
  function start() {
    css();
    if (d.documentElement.classList.contains('framed')) framed = true;
    if (!framed) {
      d.documentElement.classList.add('nqnav-ptr');
      chrome();
      setupPTR();
    }
    w.addEventListener('offline', function () { offlineChip(true); });
    w.addEventListener('online', function () { offlineChip(false); });
    if (w.navigator.onLine === false) offlineChip(true);
  }

  w.NQNAV = { v: 2, ago: ago, armedOf: armedOf, state: state, refresh: doRefresh };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start); else start();
})();
