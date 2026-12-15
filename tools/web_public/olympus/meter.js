/* OlyMeter: the on-screen phone meter (day-1215-meter, docs/OLYMPUS_PERF.md "Phone meter"). Real iPhone numbers, in plain words.
 *   <script src="../olympus/meter.js" async></script>   classic ES5, no deps, safe twice, never throws. This file is only the switch
 *   (~3 kB: two passive touch listeners, no loop, no timer, no DOM); the box (olympus/meter-ui.js) loads only once the meter is on.
 * ON:  ?meter=1 (remembered: localStorage 'oly.meter' = '1', so it follows every tab); ?meter=0 turns it off.
 *      In the Home Screen app (no URL bar): hold TWO fingers still on the screen for 1.5 s (toggles; no iOS gesture uses a still
 *      two-finger hold and it never clicks a button), or More -> Settings -> Phone meter (any [data-oly-meter-toggle] button).
 * SHOWS (meter-ui.js, textContent twice a second): typical fps (median of the last 5 s), worst frame, share of frames over 50 ms, a label for
 *      a steady cap (~30 = Low Power Mode or Limit Frame Rate, ~60 = Safari's normal cap, ~120 = 120 Hz), OlyPerf tier + why, pixel ratio
 *      used vs the device's, GPU (WEBGL_debug_renderer_info of a live context, else one throwaway probe only when the page holds no other
 *      WebGL; never a 3rd context), iOS / Safari, app or tab, screen, reduced motion. Copy = ONE line to paste to Claude. x = off.
 * API: OlyMeter.on() / off() / toggle() / isOn(); line() / read() once the UI is loaded (OlyMeterUI). */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.OlyMeter) return;
  var KEY = 'oly.meter', HOLD = 1500, SLOP = 12, want = false, loading = false;
  function ls(k, v) {
    try { var s = w.localStorage; if (v === undefined) return s.getItem(k); if (v === null) s.removeItem(k); else s.setItem(k, v); } catch (e) { /* private mode */ }
    return null;
  }
  try { var q = /[?&]meter=([01])(?!\w)/.exec(w.location.search || ''); if (q) ls(KEY, q[1] === '1' ? '1' : null); } catch (e) { /* no location */ }
  var src = (function () { try { var c = d.currentScript; if (c && c.src) return c.src.replace(/meter\.js(\?[^#]*)?$/, 'meter-ui.js$1'); } catch (e) { /* old */ } return ''; })();
  function ui() { return w.OlyMeterUI || null; }
  function show() {
    want = true;
    if (ui()) { ui().open(); return; }
    if (loading || !src) return;
    loading = true;
    var s = d.createElement('script'); s.src = src; s.async = true;
    s.onerror = function () { loading = false; };
    (d.head || d.documentElement).appendChild(s);
  }
  function hide() { want = false; if (ui()) ui().close(); }
  function state() {
    var on = ls(KEY) === '1', b = d.querySelectorAll('[data-oly-meter-state]'), t = d.querySelectorAll('[data-oly-meter-toggle]'), i;
    for (i = 0; i < b.length; i++) b[i].textContent = on ? 'On' : 'Off';
    for (i = 0; i < t.length; i++) t[i].setAttribute('aria-pressed', on ? 'true' : 'false');
  }
  function on() { ls(KEY, '1'); show(); state(); }
  function off() { ls(KEY, null); hide(); state(); }
  function isOn() { return !!(ui() && ui().isOpen()); }
  function toggle() { if (ls(KEY) === '1' || isOn()) off(); else on(); }
  function sync() { if (ls(KEY) === '1') show(); else hide(); state(); }
  // two fingers held still for 1.5 s anywhere = toggle (passive listeners: scrolling and pinching are untouched)
  var hold = 0, start = null;
  function cancel() { if (hold) clearTimeout(hold); hold = 0; start = null; }
  function pts(e) { var t = e.touches, a = []; for (var i = 0; i < t.length; i++) a.push([t[i].clientX, t[i].clientY]); return a; }
  try {
    var o = { passive: true, capture: true };
    d.addEventListener('touchstart', function (e) {
      cancel();
      if (!e.touches || e.touches.length !== 2) return;
      start = pts(e);
      hold = setTimeout(function () { hold = 0; start = null; toggle(); }, HOLD);
    }, o);
    d.addEventListener('touchmove', function (e) {
      if (!hold || !start) return;
      var p = pts(e);
      if (p.length !== 2) { cancel(); return; }
      for (var i = 0; i < 2; i++) if (Math.abs(p[i][0] - start[i][0]) > SLOP || Math.abs(p[i][1] - start[i][1]) > SLOP) { cancel(); return; }
    }, o);
    d.addEventListener('touchend', cancel, o);
    d.addEventListener('touchcancel', cancel, o);
    // a settings switch anywhere on the page: <button data-oly-meter-toggle> ... <span data-oly-meter-state></span></button>
    d.addEventListener('click', function (e) {
      var t = e.target && e.target.closest ? e.target.closest('[data-oly-meter-toggle]') : null;
      if (t) { e.preventDefault(); toggle(); }
    });
    w.addEventListener('storage', function (e) { if (!e || e.key === KEY || e.key === null) sync(); });
  } catch (e) { /* never break a page */ }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', sync); else sync();
  w.OlyMeter = {
    on: on, off: off, toggle: toggle, isOn: isOn,
    ready: function () { loading = false; if (want) ui().open(); },
    line: function () { return ui() ? ui().line() : ''; }, read: function () { return ui() ? ui().read() : null; }
  };
})();
