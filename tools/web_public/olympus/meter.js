/* OlyMeter: the on-screen phone meter (day-1215-meter, docs/OLYMPUS_PERF.md "Phone meter"). Real iPhone numbers, in plain words.
 *   <script src="../olympus/meter.js" async></script>   classic ES5, no deps, safe to load twice, never throws; costs nothing while off
 *   (two touch listeners; no loop, no timer, no DOM).
 * ON:  ?meter=1 (remembered: localStorage 'oly.meter' = '1', so it follows every tab); ?meter=0 turns it off.
 *      In the Home Screen app (no URL bar): hold TWO fingers still on the screen for 1.5 s (toggles; no iOS gesture uses a still
 *      two-finger hold and it never clicks a button), or More -> Settings -> Phone meter (any [data-oly-meter-toggle] button).
 * SHOWS (textContent twice a second): typical fps (median of the last 5 s), worst frame, share of frames over 50 ms, a label for a
 *      steady cap (~30 = Low Power Mode or Limit Frame Rate, ~60 = Safari's normal cap, ~120 = 120 Hz), OlyPerf tier + why, pixel ratio
 *      used vs the device's, GPU (WEBGL_debug_renderer_info of a live context, else one throwaway probe only when the page holds no
 *      other WebGL; never a 3rd context; cached in localStorage 'oly.meter.gpu'), iOS / Safari from the user agent, app or tab, screen,
 *      reduced motion. Copy = ONE line (page + every number) for the owner to paste to Claude. x = off.
 * API: OlyMeter.on() / off() / toggle() / open() / line() / read()   (tests) */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.OlyMeter) return;
  var KEY = 'oly.meter', GKEY = 'oly.meter.gpu', HOLD = 1500, SLOP = 12, WIN = 5000, LONG = 50;
  function ls(k, v) {
    try {
      var s = w.localStorage;
      if (v === undefined) return s.getItem(k);
      if (v === null) s.removeItem(k); else s.setItem(k, v);
    } catch (e) { /* private mode */ }
    return null;
  }
  function now() { return (w.performance && performance.now) ? performance.now() : Date.now(); }
  function mq(q) { try { return !!(w.matchMedia && w.matchMedia(q).matches); } catch (e) { return false; } }
  try { var q = /[?&]meter=([01])(?!\w)/.exec(w.location.search || ''); if (q) ls(KEY, q[1] === '1' ? '1' : null); } catch (e) { /* no location */ }

  var box = null, txt = null, btn = null, iv = 0, stopLoop = null, ts = [], lastT = 0, data = null;
  function frame(t) {
    if (lastT) { var dt = t - lastT; if (dt > 0 && dt < 1000) ts.push([t, dt]); }
    lastT = t;
    while (ts.length && t - ts[0][0] > WIN) ts.shift();
  }
  function loop() {
    var P = w.OlyPerf;
    if (P && P.raf) { stopLoop = P.raf(function (t) { frame(t); }, { always: true }); return; }
    var on = true, raf = w.requestAnimationFrame || function (f) { return setTimeout(function () { f(now()); }, 16); };
    (function g(t) { if (!on) return; if (t) frame(t); raf(g); })();
    stopLoop = function () { on = false; };
  }
  // frame numbers of the last 5 s: median interval, worst, share over 50 ms, and what a steady rate means on an iPhone
  function frames() {
    var n = ts.length, a = [], worst = 0, lg = 0;
    for (var i = 0; i < n; i++) { var x = ts[i][1]; a.push(x); if (x > worst) worst = x; if (x > LONG) lg++; }
    a.sort(function (x, y) { return x - y; });
    var med = n ? (n % 2 ? a[(n - 1) >> 1] : (a[n / 2 - 1] + a[n / 2]) / 2) : 0, sh = n ? lg / n : 0;
    return { n: n, median: med, fps: med ? Math.round(1000 / med) : 0, worst: Math.round(worst), long: sh, label: label(n, med, sh) };
  }
  function label(n, med, sh) {
    if (n < 20) return 'measuring...';
    if (sh < 0.05) {
      if (med >= 30 && med <= 37) return 'Low Power Mode or Limit Frame Rate is on';
      if (med >= 15.5 && med <= 18) return "Safari's normal 60 cap";
      if (med >= 7.5 && med <= 9) return '120 Hz on';
      if (med > 40) return 'slow: under 25 fps';
      return 'steady ' + Math.round(1000 / med) + ' fps';
    }
    return sh >= 0.15 ? 'janky: many frames over 50 ms' : 'some hitches';
  }
  function gpu() {
    var P = w.OlyPerf, g = '';
    try { g = (P && P.gpu && P.gpu()) || ''; } catch (e) { g = ''; }
    if (g) { ls(GKEY, g); return g; }
    g = ls(GKEY);
    if (g) return g;
    // one throwaway probe, only when it cannot be a 3rd live context: OlyPerf counts the page's contexts; without it, only a page with no canvas
    var room = P && P.glCount ? P.glCount() < 2 : !d.getElementsByTagName('canvas').length;
    if (!room) return 'n/a';
    try {
      var c = d.createElement('canvas'), x = c.getContext('webgl') || c.getContext('experimental-webgl');
      if (!x) return 'n/a';
      var e = x.getExtension('WEBGL_debug_renderer_info');
      g = e ? String(x.getParameter(e.UNMASKED_RENDERER_WEBGL) || '') : '';
      var lose = x.getExtension('WEBGL_lose_context'); if (lose) lose.loseContext();
    } catch (e2) { g = ''; }
    g = g || 'n/a';
    ls(GKEY, g);
    return g;
  }
  function sys() {
    var ua = (w.navigator && navigator.userAgent) || '', m, os = '', br = '';
    if ((m = /OS (\d+)[_.](\d+)(?:[_.](\d+))? like Mac/.exec(ua))) os = (/iPad/.test(ua) ? 'iPadOS ' : 'iOS ') + m[1] + '.' + m[2] + (m[3] ? '.' + m[3] : '');
    else if (/Android/.test(ua)) os = 'Android ' + ((/Android (\d+(?:\.\d+)?)/.exec(ua) || [])[1] || '');
    else if (/Mac OS X/.test(ua)) os = 'macOS';
    else if (/Windows/.test(ua)) os = 'Windows';
    else if (/Linux/.test(ua)) os = 'Linux';
    if ((m = /CriOS\/(\d+)/.exec(ua))) br = 'Chrome ' + m[1];
    else if ((m = /FxiOS\/(\d+)/.exec(ua) || /Firefox\/(\d+)/.exec(ua))) br = 'Firefox ' + m[1];
    else if ((m = /(?:Chrome|Chromium)\/(\d+)/.exec(ua))) br = 'Chrome ' + m[1];
    else if ((m = /Version\/(\d+(?:\.\d+)*)/.exec(ua))) br = 'Safari ' + m[1];
    else if (/AppleWebKit/.test(ua)) br = 'Safari (version hidden)';
    var app = false;
    try { app = navigator.standalone === true || mq('(display-mode: standalone)'); } catch (e) { app = false; }
    return { os: os || 'unknown OS', browser: br || 'unknown browser', app: app };
  }
  function pct(x) { return (Math.round(x * 1000) / 10) + '%'; }
  function read() {
    var P = w.OlyPerf, f = frames(), s = sys(), st = null;
    try { st = P && P.stats ? P.stats() : null; } catch (e) { st = null; }
    var dev = Math.round((+w.devicePixelRatio || 1) * 100) / 100, used = null;
    try { used = P && P.dpr ? P.dpr() : null; } catch (e2) { used = null; }
    var sc = w.screen || {};
    return {
      page: (w.location && location.pathname) || '', fps: f.fps, median: Math.round(f.median * 10) / 10, worst: f.worst, long: f.long, label: f.label, n: f.n,
      tier: P ? P.tier : '', why: P ? (P.why || '') : '', gov: st, dpr: used, dprDevice: dev, gpu: gpu(), os: s.os, browser: s.browser, app: s.app,
      screen: (sc.width || 0) + 'x' + (sc.height || 0), view: (w.innerWidth || 0) + 'x' + (w.innerHeight || 0), reduced: mq('(prefers-reduced-motion: reduce)')
    };
  }
  function tierText(r) { return r.tier ? r.tier + (r.why ? ' (' + r.why + ')' : '') : 'none on this page'; }
  function dprText(r) { return (r.dpr === null ? 'n/a' : r.dpr) + ' of ' + r.dprDevice; }
  // the one line the owner pastes to Claude
  function line(r) {
    r = r || read();
    return 'Olympus meter | page ' + r.page + ' | ' + r.fps + ' fps typical | worst ' + r.worst + ' ms | ' + pct(r.long) + ' over 50 ms | ' + r.label +
      ' | tier ' + tierText(r) + ' | pixel ratio ' + dprText(r) + ' | GPU ' + r.gpu + ' | ' + r.os + ' | ' + r.browser + (r.app ? ' | app' : ' | tab') +
      ' | screen ' + r.screen + ' view ' + r.view + ' | reduced motion ' + (r.reduced ? 'on' : 'off') + ' | ' + new Date().toISOString().slice(0, 16) + 'Z';
  }
  function paint() {
    if (!txt) return;
    data = read();
    var r = data;
    txt.textContent = (r.n < 20 ? 'measuring...' : r.fps + ' fps typical  ·  worst ' + r.worst + ' ms  ·  ' + pct(r.long) + ' over 50 ms') + '\n' +
      r.label + '\n' + 'tier ' + tierText(r) + '  ·  pixel ratio ' + dprText(r) + '\n' + 'GPU ' + r.gpu + '\n' +
      r.os + '  ·  ' + r.browser + '  ·  ' + (r.app ? 'app' : 'tab') + '\n' + 'screen ' + r.screen + '  ·  reduced motion ' + (r.reduced ? 'on' : 'off');
  }
  var CSS = '#olyMeter{position:fixed;z-index:2147483000;top:calc(env(safe-area-inset-top,0px) + 8px);right:8px;max-width:min(300px,calc(100vw - 16px));' +
    'box-sizing:border-box;padding:8px 10px;border-radius:12px;background:rgba(14,14,16,.9);color:#f3efe6;border:1px solid rgba(255,255,255,.14);' +
    'font:500 11px/1.45 -apple-system,BlinkMacSystemFont,"Inter",system-ui,sans-serif;font-variant-numeric:tabular-nums;box-shadow:0 6px 20px rgba(0,0,0,.35);' +
    '-webkit-user-select:none;user-select:none;pointer-events:auto;text-align:left}' +
    '#olyMeter .om-t{white-space:pre-line;margin:0 0 6px}#olyMeter .om-h{display:flex;align-items:center;gap:6px;margin:0 0 4px;font-weight:700;color:#d9b56c;letter-spacing:.02em}' +
    '#olyMeter .om-h span{flex:1}#olyMeter button{font:600 12px/1 -apple-system,system-ui,sans-serif;color:#f3efe6;background:rgba(255,255,255,.1);' +
    'border:1px solid rgba(255,255,255,.18);border-radius:8px;min-height:32px;min-width:44px;padding:0 10px;cursor:pointer;-webkit-tap-highlight-color:transparent}' +
    '#olyMeter .om-x{min-width:32px;padding:0}#olyMeter .om-b{display:flex;gap:6px}';
  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  function copy() {
    var s = line(data || read()), done = function (ok) { if (btn) { btn.textContent = ok ? 'Copied' : 'Copy failed'; setTimeout(function () { if (btn) btn.textContent = 'Copy'; }, 1500); } };
    w.__olyMeterLast = s;
    function fallback() {
      var ok = false;
      try {
        var t = el('textarea'); t.value = s; t.setAttribute('readonly', ''); t.style.cssText = 'position:fixed;top:0;left:0;opacity:0;font-size:16px';
        d.body.appendChild(t); t.focus(); t.select(); try { t.setSelectionRange(0, s.length); } catch (e) { /* old */ }
        ok = d.execCommand && d.execCommand('copy'); d.body.removeChild(t);
      } catch (e2) { ok = false; }
      done(!!ok);
    }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(s).then(function () { done(true); }, fallback); return; }
    } catch (e) { /* fall through */ }
    fallback();
  }
  function open() {
    if (box || !d.body) return;
    if (!d.getElementById('olyMeterCss')) { var st = el('style'); st.id = 'olyMeterCss'; st.textContent = CSS; (d.head || d.documentElement).appendChild(st); }
    box = el('div'); box.id = 'olyMeter'; box.setAttribute('role', 'status'); box.setAttribute('aria-label', 'Phone meter');
    var h = el('div', 'om-h'); h.appendChild(el('span', '', 'Phone meter'));
    var x = el('button', 'om-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close the phone meter');
    x.addEventListener('click', function (e) { e.stopPropagation(); off(); });
    h.appendChild(x);
    txt = el('div', 'om-t', 'measuring...');
    var b = el('div', 'om-b'); btn = el('button', 'om-c', 'Copy'); btn.type = 'button';
    btn.addEventListener('click', function (e) { e.stopPropagation(); copy(); });
    b.appendChild(btn);
    box.appendChild(h); box.appendChild(txt); box.appendChild(b);
    d.body.appendChild(box);
    ts = []; lastT = 0; loop();
    paint(); iv = setInterval(paint, 500);
  }
  function close() {
    if (iv) clearInterval(iv); iv = 0;
    if (stopLoop) { try { stopLoop(); } catch (e) { /* gone */ } } stopLoop = null;
    if (box && box.parentNode) box.parentNode.removeChild(box);
    box = txt = btn = null; ts = []; lastT = 0;
  }
  function state() {
    var on = ls(KEY) === '1', b = d.querySelectorAll ? d.querySelectorAll('[data-oly-meter-state]') : [];
    for (var i = 0; i < b.length; i++) b[i].textContent = on ? 'On' : 'Off';
    var t = d.querySelectorAll ? d.querySelectorAll('[data-oly-meter-toggle]') : [];
    for (var j = 0; j < t.length; j++) t[j].setAttribute('aria-pressed', on ? 'true' : 'false');
  }
  function on() { ls(KEY, '1'); open(); state(); }
  function off() { ls(KEY, null); close(); state(); }
  function toggle() { if (ls(KEY) === '1' || box) off(); else on(); }
  function sync() { if (ls(KEY) === '1') open(); else close(); state(); }

  // two fingers held still for 1.5 s anywhere = toggle (touch listeners are passive: scrolling and pinching are untouched)
  var hold = 0, start = null;
  function cancel() { if (hold) clearTimeout(hold); hold = 0; start = null; }
  function pts(e) { var t = e.touches, a = []; for (var i = 0; i < t.length; i++) a.push([t[i].clientX, t[i].clientY]); return a; }
  try {
    d.addEventListener('touchstart', function (e) {
      if (!e.touches || e.touches.length !== 2) { cancel(); return; }
      cancel(); start = pts(e);
      hold = setTimeout(function () { hold = 0; start = null; toggle(); try { if (navigator.vibrate) navigator.vibrate(15); } catch (x) { /* none */ } }, HOLD);
    }, { passive: true, capture: true });
    d.addEventListener('touchmove', function (e) {
      if (!hold || !start) return;
      var p = pts(e);
      if (p.length !== 2) { cancel(); return; }
      for (var i = 0; i < 2; i++) if (Math.abs(p[i][0] - start[i][0]) > SLOP || Math.abs(p[i][1] - start[i][1]) > SLOP) { cancel(); return; }
    }, { passive: true, capture: true });
    d.addEventListener('touchend', cancel, { passive: true, capture: true });
    d.addEventListener('touchcancel', cancel, { passive: true, capture: true });
    // a settings switch anywhere on the page: <button data-oly-meter-toggle> ... <span data-oly-meter-state></span></button>
    d.addEventListener('click', function (e) {
      var t = e.target && e.target.closest ? e.target.closest('[data-oly-meter-toggle]') : null;
      if (t) { e.preventDefault(); toggle(); }
    });
    w.addEventListener('storage', function (e) { if (!e || e.key === KEY || e.key === null) sync(); });
    d.addEventListener('visibilitychange', function () { lastT = 0; });
  } catch (e) { /* never break a page */ }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', sync); else sync();

  w.OlyMeter = { on: on, off: off, toggle: toggle, open: open, line: function () { return line(); }, read: read, isOn: function () { return !!box; } };
})();
