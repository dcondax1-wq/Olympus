/* OlyMeter UI (day-1215-meter): the phone meter box, loaded by olympus/meter.js ONLY when the meter is turned on (it holds no budget while off).
 * Docs: olympus/meter.js and docs/OLYMPUS_PERF.md "Phone meter". ES5, never throws. window.OlyMeterUI = { open, close, line, read, isOpen }. */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.OlyMeterUI) return;
  var GKEY = 'oly.meter.gpu', WIN = 5000, LONG = 50;
  function ls(k, v) {
    try { var s = w.localStorage; if (v === undefined) return s.getItem(k); s.setItem(k, v); } catch (e) { /* private mode */ }
    return null;
  }
  function now() { return (w.performance && performance.now) ? performance.now() : Date.now(); }
  function mq(q) { try { return !!(w.matchMedia && w.matchMedia(q).matches); } catch (e) { return false; } }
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
    'box-sizing:border-box;padding:8px 10px;border-radius:12px;background:rgba(14,14,16,.9);color:#e6eef3;border:1px solid rgba(255,255,255,.14);' +
    'font:500 11px/1.45 -apple-system,BlinkMacSystemFont,"Inter",system-ui,sans-serif;font-variant-numeric:tabular-nums;box-shadow:0 6px 20px rgba(0,0,0,.35);' +
    '-webkit-user-select:none;user-select:none;pointer-events:auto;text-align:left}' +
    '#olyMeter .om-t{white-space:pre-line;margin:0 0 6px}#olyMeter .om-h{display:flex;align-items:center;gap:6px;margin:0 0 4px;font-weight:700;color:#6cadd9;letter-spacing:.02em}' +
    '#olyMeter .om-h span{flex:1}#olyMeter button{font:600 12px/1 -apple-system,system-ui,sans-serif;color:#e6eef3;background:rgba(255,255,255,.1);' +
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
    x.addEventListener('click', function (e) { e.stopPropagation(); if (w.OlyMeter) w.OlyMeter.off(); else close(); });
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
  d.addEventListener('visibilitychange', function () { lastT = 0; });
  w.OlyMeterUI = { open: open, close: close, line: function () { return line(); }, read: read, isOpen: function () { return !!box; } };
  if (w.OlyMeter && w.OlyMeter.ready) w.OlyMeter.ready();
})();
