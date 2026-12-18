/* OLYMPUS SUPERCORE (day-supercore 2026-12-03): the Home's opening film. Opening the app wakes a giant AI supercomputer.
 * OLYMPUS OS BOOT (day-olyorg 2026-12-07, owner: "super computer ... more intro screens"): the same film, ~2.6 s now (SPEED: the film's own
 *   clock runs 2.4x), the boot log says OLYMPUS OS, the CORES spin up and EACH BOT comes online with its real state from the numbers Home already
 *   loaded (gate.js: LIT / ATLAS in a trade, scanning, idle or silent; no $, no ids); window.OlyPerf 'off' plays nothing, 'lite' stays 2D.
 * Loaded by ONE line in gate/index.html (it decides cheaply, paints a black cover from the first frame, then loads this file).
 *   film   ~6.3 s, skippable at any moment:
 *          1 black, one violet core pixel ignites (a low hum: OLYMPUS_SFX 'pad', only when the Sound switch is ON)
 *          2 the camera pulls back through a hall of server racks: light rails race along the floor, the racks wake row by row,
 *            data streams flow up into the OLYMPUS CORE (a violet / gold lattice sphere)
 *          3 a boot log types in the corner: build, apps online (gate-catalog.js), data age (home.json via hub-status.js), New York time,
 *            market open / closed; served by the PC (/site/): accounts armed N/N, feed fresh, verdict code (never ids, names or $)
 *          4 the core flares, OLYMPUS forms from particles, a shockwave opens onto the Home and the 6 doors arrive (supercore.css)
 *   2D     the whole film draws on ONE canvas 2D (the beautiful fallback); the 3D hall (supercore3d.js, three.js, instanced) is
 *          imported after the first frame and cross-fades in under it when ready by 1.6 s; its WebGL context is released at the end
 *   once   once per New York day (the Gate's 'oly.homefx.day' key: the loader plays only when the page got html.hfx-intro) and ?intro=1
 *   never  reduced motion, LITE (jfx low), 3D Off (jfx off), ?intro=0, 'oly.intro' = 'off', 'oly.homefx' = 'off', the warp's own arrival,
 *          automation (navigator.webdriver) unless ?intro=1
 *   skip   three quick taps (each within 450 ms of the last, all inside 1 s; one or two do nothing), Esc, Enter or Space; nothing on screen
 *          says so (owner 2026-12-18: no "TAP TO SKIP"); a hidden tab, the deadline timer or any error ends it. Never blocks Home, never throws.
 *   state  window.__olySupercore = { state, frames, ms, why, gl, phase, lines, fps }.  ES5 (Safari 16).
 */
(function () {
  'use strict';
  var W = window, d = document, R = d.documentElement;
  if (W.__olySupercore) return;
  var st = W.__olySupercore = { state: 'idle', frames: 0, ms: 0, why: '', gl: 'none', phase: '', lines: [], fps: 0, err: '' };
  function uncover() { try { R.classList.remove('sc-on'); } catch (e) { /* */ } }
  try {
    var q = W.location.search || '', forced = /[?&]intro=1(&|$)/.test(q);
    var ls = function (k) { try { return W.localStorage.getItem(k); } catch (e) { return null; } };
    var jfx = String(ls('jfx') || '').replace(/"/g, '');
    var rm = !!(W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches);
    var why = '';
    if (/[?&]intro=0(&|$)/.test(q) || ls('oly.intro') === 'off' || ls('oly.homefx') === 'off') why = 'switched off';
    else if (rm) why = 'reduced motion';
    else if (W.OlyPerf && W.OlyPerf.tier === 'off') why = 'perf off';   // day-olyorg: the PERF tier (olympus/perf.js)
    else if (jfx === 'low') why = 'LITE';
    else if (jfx === 'off') why = '3D off';
    else if (W.navigator && W.navigator.webdriver && !forced) why = 'automation';
    else if (!forced && !R.classList.contains('hfx-intro')) why = 'seen today';
    else if (R.hasAttribute('data-oly-warp')) why = 'warp';
    if (why) { st.state = 'off'; st.why = why; uncover(); return; }
  } catch (e0) { st.state = 'off'; st.why = 'error'; uncover(); return; }

  /* ------------------------------------------------------------------ small helpers */
  var LEN = 6.3, T3D_WAIT = 0.7, SPEED = 2.4;   // day-olyorg: the 6.3 s film plays in ~2.6 s (the owner: a ~2.5 s boot)
  var AT = /[?&]scat=(\d+(\.\d+)?)(&|$)/.exec(W.location.search || ''), HOLD = AT ? Math.min(6.1, parseFloat(AT[1])) : -1;   // tests / captures: hold the film's clock at one moment
  var now = function () { return W.performance && performance.now ? performance.now() : Date.now(); };
  var cl = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var ramp = function (t, a, b) { return cl((t - a) / (b - a)); };
  var ease = function (x) { x = cl(x); return 1 - Math.pow(1 - x, 3); };
  var inout = function (x) { x = cl(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  var sm = function (x) { x = cl(x); return x * x * (3 - 2 * x); };
  var seed = 7;
  var rnd = function () { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
  var VIOLET = [122, 125, 128], GOLD = [241, 193, 75], MINT = [119, 219, 137], WHITE = [255, 255, 255], LILAC = [201, 167, 255];
  var rgba = function (c, a) { return 'rgba(' + (c[0] | 0) + ',' + (c[1] | 0) + ',' + (c[2] | 0) + ',' + (a < 0 ? 0 : a > 1 ? 1 : a).toFixed(3) + ')'; };
  var MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace', DISPLAY = '-apple-system, "SF Pro Display", system-ui, "Segoe UI", sans-serif';
  var BASE = W.GATE_BASE || '';
  var ON_PC = /^\/site\//.test(W.location.pathname || '');
  function nowMs() { var m = /[?&]now=([^&]+)/.exec(W.location.search || ''), t = m ? Date.parse(decodeURIComponent(m[1])) : NaN; return isFinite(t) ? t : Date.now(); }

  /* ------------------------------------------------------------------ the boot log (true, public-safe lines) */
  var DATA = { home: undefined, live: ON_PC ? undefined : null };
  function scriptV(name) { var s = d.querySelector('script[src*="' + name + '"]'), m = s && /[?&]v=([\w.-]+)/.exec(s.getAttribute('src') || ''); return m ? m[1] : ''; }
  function etParts(ms) {
    try {
      var p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', weekday: 'short', hour: '2-digit', minute: '2-digit', month: 'short', day: 'numeric' })
        .formatToParts(new Date(ms)).forEach(function (x) { p[x.type] = x.value; });
      return { wd: p.weekday, h: parseInt(p.hour, 10) % 24, m: parseInt(p.minute, 10), mon: p.month, day: p.day };
    } catch (e) { return null; }
  }
  function marketOpen(e) {   // CME Globex equity index futures (NQ): Sun 18:00 ET to Fri 17:00 ET, a daily pause 17:00-18:00 ET (holidays not known here)
    if (!e) return null;
    var m = e.h * 60 + e.m, wd = e.wd;
    if (wd === 'Sat') return false;
    if (wd === 'Sun') return m >= 18 * 60;
    if (wd === 'Fri') return m < 17 * 60;
    return !(m >= 17 * 60 && m < 18 * 60);
  }
  function hhmm(e) { var h = e.h % 12 || 12; return h + ':' + (e.m < 10 ? '0' : '') + e.m + (e.h < 12 ? ' AM' : ' PM'); }
  function num(v) { var x = typeof v === 'string' ? parseFloat(v) : v; return typeof x === 'number' && isFinite(x) ? x : null; }
  function obj(x) { return x && typeof x === 'object' && !(x instanceof Array) ? x : {}; }
  function ageShort(s) { var HS = W.OLYMPUS_HUB_STATUS; if (HS && HS.shortAge) return HS.shortAge(s); s = Math.max(0, s | 0); return s < 90 ? 'just now' : s < 3600 ? Math.round(s / 60) + ' min ago' : Math.round(s / 3600) + ' h ago'; }
  // each line: [label, value() -> [text, colour] | null while it waits, the time it starts typing]
  /* day-olyorg: a bot's real state from the numbers Home already loaded (gate.js window.GATE.state.N); null = still loading ('…') */
  function botLine(key) {
    var G = W.GATE, N = G && G.state && G.state.N;
    if (!N || !N.has) return null;
    var age = num(N.pcAge), silent = N.running === false || age == null || age > 6 * 3600, cards = N.cards || [], open = N.open || [], card = null, i;
    for (i = 0; i < cards.length; i++) if (cards[i] && cards[i].key === key) card = cards[i];
    if (!card) return ['not set up', LILAC];
    if (silent) return [N.running === false ? 'OFF' : 'SILENT', GOLD];
    for (i = 0; i < open.length; i++) if (open[i] && open[i].key === key) return ['ONLINE · IN A TRADE', GOLD];
    return card.armed === true ? ['ONLINE · scanning', MINT] : ['ONLINE · idle', LILAC];
  }
  var LINES = [
    ['OLYMPUS OS', function () { var v = scriptV('gate/gate.js'), b = obj(DATA.home).built, dt = b ? new Date(b) : null, ok = dt && isFinite(dt.getTime());
      if (DATA.home === undefined && !v) return null;
      return [(v ? 'build ' + v : 'build') + (ok ? ' · ' + dt.toISOString().slice(0, 10) : ''), LILAC]; }],
    ['CORES', function () { var n = Math.max(2, Math.min(64, (W.navigator && W.navigator.hardwareConcurrency) || 8)); return [n + '/' + n + ' spun up', MINT]; }],
    ['BOT 1', function () { return botLine('lit'); }],
    ['BOT 2', function () { return botLine('atlas'); }],
    ['APPS ONLINE', function () { var G = W.OLYMPUS_GATE; if (!G || !G.apps) return null; var n = 0; for (var i = 0; i < G.apps.length; i++) if (!G.hidden || !G.hidden(G.apps[i].id)) n++; return [String(n), GOLD]; }],
    ['DATA AGE', function () {
      if (DATA.home === undefined) return null;
      var h = obj(DATA.home), t = num(obj(obj(h.live).pc).t); if (t == null) t = num(obj(h.board).data_t);
      if (t == null) return ['no report', GOLD];
      if (t > 1e12) t /= 1000;
      var age = nowMs() / 1000 - t; return [ageShort(age), age < 20 * 60 ? MINT : GOLD]; }],
    ['NEW YORK', function () { var e = etParts(nowMs()); return e ? [e.wd + ' ' + e.mon + ' ' + e.day + ' · ' + hhmm(e), GOLD] : ['—', GOLD]; }],
    ['MARKET', function () { var o = marketOpen(etParts(nowMs())); return o == null ? ['—', GOLD] : o ? ['OPEN · NQ futures', MINT] : ['CLOSED', GOLD]; }]
  ];
  if (ON_PC) LINES.push(
    ['ACCOUNTS ARMED', function () {
      if (DATA.live === undefined) return null; var b = obj(obj(DATA.live).board), n = 0, of = 0;
      ['lit', 'atlas'].forEach(function (k) { var c = obj(b[k]); if (!c.badge && !c.name && !c.id) return; of++; if (String(c.badge || '').toUpperCase() === 'LIVE') n++; });
      return of ? [n + '/' + of, n === of ? MINT : GOLD] : ['—', GOLD]; }],
    ['FEED', function () {
      if (DATA.live === undefined) return null; var t = num(obj(DATA.live).t); if (t == null) return ['no answer', GOLD];
      if (t > 1e12) t /= 1000; var age = nowMs() / 1000 - t; return age < 20 * 60 ? ['FRESH', MINT] : ['OLD · ' + ageShort(age), GOLD]; }],
    ['VERDICT', function () {
      if (DATA.live === undefined) return null; var v = obj(obj(DATA.live).pc_verdict), c = String(v.code || v.level || '').toUpperCase();
      return /^[A-Z_ ]{1,16}$/.test(c) ? [c.replace(/_/g, ' '), /^(OK|GO|LIVE|ALL ?GOOD|ON)$/.test(c) ? MINT : GOLD] : ['—', GOLD]; }]);
  LINES.push(['STATUS', function () { return ['ALL SYSTEMS ONLINE', MINT]; }]);
  var LOG_T0 = 0.45, LOG_GAP = Math.min(0.36, 3.1 / LINES.length), CPS = 120;
  function loadData() {
    var get = function (url, cb) {
      if (!W.fetch) { cb(null); return; }
      W.fetch(url, { cache: 'no-store', credentials: 'same-origin' }).then(function (r) { return r && r.ok ? r.json() : null; })
        .then(function (j) { cb(j); }, function () { cb(null); });
    };
    get(BASE + 'home.json', function (j) { DATA.home = j || null; });
    if (ON_PC) get('/api/site/live.json', function (j) { DATA.live = j && j.kind === 'le-live' ? j : null; });
  }

  /* ------------------------------------------------------------------ the stage */
  var el = null, cv = null, c = null, gl = null, raf = 0, killT = 0, t0 = 0, done = false, skipping = false, holdUp = false, arrived = false;
  var SAFE_T = 0, SAFE_B = 0, VW = 1, VH = 1, DPR = 1, F = 1, HY = 0, CX = 0, slowN = 0, lastT = 0, quality = 1;
  var SPR = {}, racks = [], towers = [], streams = [], parts = [], word = null, sounds = {};
  function sprite(col, inner) {   // a soft round glow, pre-rendered once (drawImage is far cheaper than a gradient per frame)
    var n = 64, s = d.createElement('canvas'); s.width = s.height = n;
    var x = s.getContext('2d'), g = x.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
    g.addColorStop(0, rgba(inner || WHITE, 1)); g.addColorStop(0.18, rgba(col, 0.85)); g.addColorStop(0.5, rgba(col, 0.22)); g.addColorStop(1, rgba(col, 0));
    x.fillStyle = g; x.fillRect(0, 0, n, n); return s;
  }
  function build() {
    SPR.v = sprite(VIOLET, LILAC); SPR.g = sprite(GOLD, [255, 244, 214]); SPR.m = sprite(MINT, [225, 255, 232]); SPR.w = sprite([255, 236, 190]);
    racks = []; towers = []; streams = []; seed = 7;
    var z, s;
    for (s = -1; s <= 1; s += 2) {
      for (z = -14; z <= 8; z += 1.15) {
        racks.push({ s: s, x: s * 1.15, z0: z, z1: z + 0.95, h: 2.05 + rnd() * 0.35, wake: 0.95 + Math.abs(z) * 0.075 + rnd() * 0.08, led: rnd() * 6.28, hue: rnd() });
        towers.push({ s: s, x: s * 2.9, z0: z - 0.3, z1: z + 0.75, h: 3.2 + rnd() * 1.6, wake: 1.2 + Math.abs(z) * 0.08 });
      }
    }
    var ns = Math.round(64 * quality);
    for (var i = 0; i < ns; i++) { var r = racks[(rnd() * racks.length) | 0]; streams.push({ r: r, ph: rnd(), sp: 0.45 + rnd() * 0.5, y: 0.4 + rnd() * 1.4, col: i % 5 === 0 ? 'g' : i % 3 === 0 ? 'm' : 'v' }); }
  }
  function safe() {   // the notch and the home bar, measured once (env() is CSS only)
    try {
      var p = d.createElement('div'); p.style.cssText = 'position:fixed;left:0;top:0;visibility:hidden;pointer-events:none;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)';
      R.appendChild(p); var cs = W.getComputedStyle(p); SAFE_T = parseFloat(cs.paddingTop) || 0; SAFE_B = parseFloat(cs.paddingBottom) || 0; R.removeChild(p);
    } catch (e) { SAFE_T = SAFE_B = 0; }
  }
  function fit() {
    VW = Math.max(1, W.innerWidth); VH = Math.max(1, W.innerHeight);
    DPR = Math.min(W.devicePixelRatio || 1, quality < 1 ? 1 : 1.5);
    cv.width = Math.round(VW * DPR); cv.height = Math.round(VH * DPR);
    F = Math.min(VW, VH * 0.62) * 0.95; HY = VH * 0.5; CX = VW / 2;
    word = makeWord();
    if (gl && gl.size) try { gl.size(VW, VH, F); } catch (e) { glFail(e); }
  }
  /* the camera: it pulls back from the core down the hall, rising a little */
  function cam(t) { var k = inout(ramp(t, 0.35, 3.6)); return { z: -2.6 - k * 10.4, y: 1.15 + k * 0.55, x: Math.sin(t * 0.7) * 0.06 * k }; }
  function P(x, y, z, C) { var dz = z - C.z; if (dz < 0.22) return null; var k = F / dz; return [CX + (x - C.x) * k, HY - (y - C.y) * k, k]; }
  var CORE = [0, 1.45, 0];

  /* ------------------------------------------------------------------ the hall (2D) */
  function drawHall(t, C, A) {
    var i, r, a, b, e, f, g, k, wk, n;
    // the floor: a faint violet sheen to the vanishing point + the light rails racing toward the core
    var fp = P(0, 0, 9, C);
    if (fp) {
      var gr = c.createLinearGradient(0, fp[1], 0, VH); gr.addColorStop(0, rgba(VIOLET, 0.0)); gr.addColorStop(0.25, rgba(VIOLET, 0.10 * A)); gr.addColorStop(1, rgba([40, 16, 70], 0.5 * A));
      c.fillStyle = gr; c.fillRect(0, fp[1], VW, VH - fp[1]);
    }
    var rails = [-0.92, -0.42, 0.42, 0.92], zn = C.z + 0.3;
    c.lineCap = 'round';
    for (i = 0; i < rails.length; i++) {
      a = P(rails[i], 0, zn, C); b = P(rails[i], 0, 9, C); if (!a || !b) continue;
      c.strokeStyle = rgba(VIOLET, 0.32 * A); c.lineWidth = 1; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke();
      for (n = 0; n < 4; n++) {   // the pulses: gold on the inner rails, mint on the outer
        var zp = zn + ((t * 8.5 + n * 5.3 + i * 1.7) % 22), zq = zp + 1.6;
        if (zp > 9) continue;
        e = P(rails[i], 0, zp, C); f = P(rails[i], 0, Math.min(zq, 9), C); if (!e || !f) continue;
        k = A * ramp(t, 0.5 + i * 0.08, 1.0 + i * 0.08);
        c.strokeStyle = rgba(Math.abs(rails[i]) < 0.5 ? GOLD : MINT, 0.85 * k); c.lineWidth = Math.max(1, Math.min(4, e[2] * 0.03));
        c.beginPath(); c.moveTo(e[0], e[1]); c.lineTo(f[0], f[1]); c.stroke();
      }
    }
    // the far towers, then the racks, far to near
    var all = towers.concat(racks), list = [];
    for (i = 0; i < all.length; i++) if (all[i].z1 - C.z > 0.25) list.push(all[i]);
    list.sort(function (p, q) { return q.z0 - p.z0; });
    for (i = 0; i < list.length; i++) {
      r = list[i]; wk = ramp(t, r.wake, r.wake + 0.3); var tower = !!(r.h > 3);
      var za = Math.max(r.z0, C.z + 0.25), p1 = P(r.x, 0, za, C), p2 = P(r.x, 0, r.z1, C), p3 = P(r.x, r.h, r.z1, C), p4 = P(r.x, r.h, za, C);
      if (!p1 || !p2 || !p3 || !p4) continue;
      if (Math.max(p1[0], p2[0]) < -40 || Math.min(p1[0], p2[0]) > VW + 40) continue;
      c.beginPath(); c.moveTo(p1[0], p1[1]); c.lineTo(p2[0], p2[1]); c.lineTo(p3[0], p3[1]); c.lineTo(p4[0], p4[1]); c.closePath();
      c.fillStyle = tower ? 'rgba(6,9,12,' + (0.92 * A).toFixed(3) + ')' : 'rgba(18,21,24,' + (0.96 * A).toFixed(3) + ')'; c.fill();
      c.strokeStyle = rgba(tower ? [47, 50, 53] : [59, 62, 65], (0.35 + 0.65 * wk) * A); c.lineWidth = tower ? 0.8 : 1; c.stroke();
      if (wk > 0 && !tower) {   // the top edge glows as it wakes
        c.strokeStyle = rgba(VIOLET, 0.9 * wk * A); c.lineWidth = Math.max(1, Math.min(2.5, p3[2] * 0.012)); c.beginPath(); c.moveTo(p3[0], p3[1]); c.lineTo(p4[0], p4[1]); c.stroke();
      }
      if (wk <= 0) continue;
      // LEDs: a grid on the face, lit in a stagger, blinking like a machine thinking
      var rows = tower ? 7 : 6, cols = tower ? 1 : 2, sz = Math.max(1, Math.min(4, p2[2] * (tower ? 0.018 : 0.03)));
      for (var yy = 0; yy < rows; yy++) for (var xx = 0; xx < cols; xx++) {
        var on = Math.sin(t * (3 + ((yy * 7 + xx * 3) % 5)) + r.z0 * 2 + yy) > -0.35, lit = wk * ramp(t, r.wake + 0.05 * yy, r.wake + 0.05 * yy + 0.1);
        if (!on || lit <= 0) continue;
        var u = (xx + 0.5) / cols * 0.8 + 0.1, v = (yy + 0.6) / (rows + 0.4);
        var zz = r.z0 + (r.z1 - r.z0) * u, q = P(r.x, r.h * (1 - v), zz, C); if (!q) continue;
        var col = tower ? VIOLET : (yy + xx + (r.hue * 3 | 0)) % 4 === 0 ? GOLD : (yy % 3 === 1 ? MINT : VIOLET);
        c.fillStyle = rgba(col, (tower ? 0.55 : 0.95) * lit * A); c.fillRect(q[0] - sz / 2, q[1] - sz / 2, sz * (tower ? 1 : 1.8), sz);
      }
    }
  }
  function bez(a, b, e, u) { var v = 1 - u; return v * v * a + 2 * v * u * b + u * u * e; }
  function drawStreams(t, C, A) {   // data flowing up out of the racks into the core
    c.globalCompositeOperation = 'lighter';
    for (var i = 0; i < streams.length; i++) {
      var s = streams[i], r = s.r, on = ramp(t, r.wake + 0.2, r.wake + 0.6); if (on <= 0) continue;
      for (var j = 0; j < 3; j++) {
        var u = (t * s.sp * 0.55 + s.ph + j * 0.045) % 1;
        var x = bez(r.x, r.x * 0.35, CORE[0], u), y = bez(r.h, r.h + 1.6 + s.y, CORE[1], u), z = bez((r.z0 + r.z1) / 2, (r.z0 + r.z1) / 4, CORE[2], u);
        var p = P(x, y, z, C); if (!p) continue;
        var sz = Math.max(1.5, Math.min(14, p[2] * 0.05)) * (1 - j * 0.28), al = on * A * (0.9 - j * 0.3) * Math.sin(u * 3.1416);
        if (al <= 0.02) continue;
        c.globalAlpha = al; c.drawImage(SPR[s.col], p[0] - sz, p[1] - sz, sz * 2, sz * 2);
      }
    }
    c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
  }
  function drawCore(t, C, A, ign, flare) {
    var p = P(CORE[0], CORE[1], CORE[2], C); if (!p) return null;
    var gone = sm(ramp(t, 4.15, 4.6)); A *= 1 - gone;   // the core gives way to the word (its subtitle stays readable)
    if (A <= 0.003) return [p[0], p[1], 0];
    var R0 = 0.42 * p[2] * (0.04 + 0.96 * ease(ign)) * (1 - 0.6 * gone), x = p[0], y = p[1], i, k;
    c.globalCompositeOperation = 'lighter';
    var halo = R0 * (4.2 + 10 * flare);
    c.globalAlpha = Math.min(1, (0.75 + 0.25 * Math.sin(t * 5)) * A); c.drawImage(SPR.v, x - halo, y - halo, halo * 2, halo * 2);
    c.globalAlpha = Math.min(1, (0.55 * ign + 0.9 * flare) * A); c.drawImage(SPR.g, x - R0 * 1.8, y - R0 * 1.8, R0 * 3.6, R0 * 3.6);
    if (flare > 0) { var fw = R0 * (2 + 26 * flare); c.globalAlpha = Math.min(1, flare * A); c.drawImage(SPR.w, x - fw, y - fw, fw * 2, fw * 2); }
    c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
    // the lattice: three tilted rings and two latitudes, turning
    if (R0 > 3) {
      var lat = ramp(t, 0.6, 1.4) * A;
      c.lineWidth = Math.max(0.8, Math.min(2, R0 * 0.03));
      for (i = 0; i < 3; i++) {
        var ang = t * (0.8 + i * 0.35) + i * 1.05, rx = R0 * Math.abs(Math.cos(ang)) + R0 * 0.06;
        c.strokeStyle = rgba(i === 1 ? GOLD : LILAC, 0.75 * lat); c.beginPath(); c.ellipse(x, y, rx, R0, i * 1.047, 0, 6.2832); c.stroke();
      }
      for (k = -1; k <= 1; k += 2) { c.strokeStyle = rgba(GOLD, 0.5 * lat); c.beginPath(); c.ellipse(x, y + k * R0 * 0.5, R0 * 0.866, R0 * 0.14, 0, 0, 6.2832); c.stroke(); }
      c.strokeStyle = rgba(GOLD, 0.9 * lat); c.beginPath(); c.arc(x, y, R0, 0, 6.2832); c.stroke();
      // the label under the core
      var la = sm(ramp(t, 1.4, 2.0)) * (1 - sm(ramp(t, 3.3, 3.7)));
      if (la > 0.01) { c.save(); c.textAlign = 'center'; c.font = '600 10px ' + MONO; c.fillStyle = rgba(GOLD, 0.85 * la); c.fillText('O L Y M P U S   C O R E', x, y + R0 + 22); c.restore(); }
    }
    return [x, y, R0];
  }

  /* ------------------------------------------------------------------ OLYMPUS from particles */
  function makeWord() {
    var fs = Math.round(Math.min(VW * 0.155, 72)), track = fs * 0.12, txt = 'OLYMPUS', g = d.createElement('canvas'), x = g.getContext('2d');
    if (!x) return null;
    x.font = '800 ' + fs + 'px ' + DISPLAY;
    var w = 0, ws = [], i; for (i = 0; i < txt.length; i++) { ws.push(x.measureText(txt[i]).width); w += ws[i] + (i < txt.length - 1 ? track : 0); }
    g.width = Math.ceil(w + 8); g.height = Math.ceil(fs * 1.3);
    x = g.getContext('2d'); x.font = '800 ' + fs + 'px ' + DISPLAY; x.textBaseline = 'middle'; x.fillStyle = '#fff';
    var xx = 4; for (i = 0; i < txt.length; i++) { x.fillText(txt[i], xx, g.height / 2); xx += ws[i] + track; }
    var data = x.getImageData(0, 0, g.width, g.height).data, pts = [], step = Math.max(2, Math.round(fs / 26));
    for (var yy = 0; yy < g.height; yy += step) for (var x2 = 0; x2 < g.width; x2 += step) if (data[(yy * g.width + x2) * 4 + 3] > 140) pts.push([x2 - g.width / 2, yy - g.height / 2]);
    var max = Math.round((VW < 500 ? 620 : 900) * quality); parts = [];
    for (i = 0; i < Math.min(max, pts.length * 3); i++) {
      var p = pts[(rnd() * pts.length) | 0], a = rnd() * 6.2832, sp = 0.35 + rnd() * 0.9;
      parts.push({ tx: p[0] + (rnd() - 0.5) * step * 0.6, ty: p[1] + (rnd() - 0.5) * step * 0.6, a: a, sp: sp, dl: rnd() * 0.35, sz: 1 + rnd() * 1.6, c: rnd() < 0.22 ? 'v' : 'g' });
    }
    var gc = d.createElement('canvas'); gc.width = g.width; gc.height = g.height;   // the gold word, made once
    var gx2 = gc.getContext('2d'); gx2.drawImage(g, 0, 0); gx2.globalCompositeOperation = 'source-in';
    var gr = gx2.createLinearGradient(0, 0, 0, g.height); gr.addColorStop(0.2, '#ffe39a'); gr.addColorStop(0.55, '#f1c14b'); gr.addColorStop(0.9, '#c8902c');
    gx2.fillStyle = gr; gx2.fillRect(0, 0, g.width, g.height);
    return { img: g, gold: gc, w: g.width, h: g.height, fs: fs };
  }
  function logTop() { return VH - 34 - LINES.length * (VW < 360 ? 9.5 : 10.5) * 1.55 - SAFE_B; }
  function wordY() { return word ? Math.min(VH * 0.46, logTop() - word.h / 2 - 52) : VH * 0.46; }   // 52 = the subtitle + a gap above the log
  function drawWord(t, from) {
    if (!word) return;
    var wx = CX, wy = wordY(); st.layout = { wordTop: Math.round(wy - word.h / 2), subBottom: Math.round(wy + word.h / 2 + 26), logTop: Math.round(logTop() - 10), vh: VH };
    var i, p, k, x, y, burst = Math.max(VW, VH) * 0.45;
    var fx = from ? from[0] : CX, fy = from ? from[1] : HY;
    var on = ramp(t, 3.55, 3.7), fade = 1 - sm(ramp(t, 4.55, 4.95));
    if (on > 0 && fade > 0) {
      c.globalCompositeOperation = 'lighter';
      for (i = 0; i < parts.length; i++) {
        p = parts[i]; k = ramp(t, 3.6 + p.dl * 0.6, 4.55 + p.dl * 0.3);
        var out = ease(ramp(t, 3.55, 3.95)) * (1 - inout(k));   // first a burst out of the core, then each grain finds its letter
        var bx = fx + Math.cos(p.a) * burst * p.sp * out, by = fy + Math.sin(p.a) * burst * p.sp * out * 0.7;
        var ik = inout(k); x = bx + (wx + p.tx - bx) * ik; y = by + (wy + p.ty - by) * ik;
        var s = p.sz * (1.6 - 0.6 * ik) * 2.2;
        c.globalAlpha = on * fade * (0.55 + 0.45 * ik); c.drawImage(SPR[p.c], x - s, y - s, s * 2, s * 2);
      }
      c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
    }
    // the crisp word takes over, gold, a violet glow, and a light sweep
    var a = sm(ramp(t, 4.35, 4.75));
    if (a > 0) {
      c.save(); c.globalAlpha = a;
      c.shadowColor = rgba(VIOLET, 0.95); c.shadowBlur = 26;
      var gx = wx - word.w / 2, gy = wy - word.h / 2;
      c.drawImage(word.gold, gx, gy); c.shadowBlur = 0;
      var sw = ramp(t, 4.55, 5.45), sx = gx - 60 + sw * (word.w + 120);
      if (sw > 0 && sw < 1) {   // the light sweep: thin slices of the white word, brightest in the middle
        for (var sl = -3; sl <= 3; sl++) {
          var x0 = sx + sl * 14 - gx, x1 = Math.max(0, x0), wd = Math.min(word.w, x0 + 14) - x1;
          if (wd <= 0) continue;
          c.globalAlpha = a * (1 - Math.abs(sl) / 3.5) * 0.9; c.drawImage(word.img, x1, 0, wd, word.h, gx + x1, gy, wd, word.h);
        }
      }
      c.restore();
      var sub = sm(ramp(t, 4.6, 5.0));
      if (sub > 0) { c.save(); c.textAlign = 'center'; c.font = '600 11px ' + MONO; c.fillStyle = rgba(MINT, 0.9 * sub); c.fillText('S U P E R C O M P U T E R   O N L I N E', CX, wy + word.h * 0.5 + 22); c.restore(); }
    }
  }

  /* ------------------------------------------------------------------ the boot log */
  function drawLog(t, A) {
    var fs = VW < 360 ? 9.5 : 10.5, lh = fs * 1.55, x = 16, n = LINES.length, y0 = logTop();
    c.save(); c.font = '500 ' + fs + 'px ' + MONO; c.textBaseline = 'middle';
    var pad = 11, cw = c.measureText('M').width, out = [];
    for (var i = 0; i < n; i++) {
      var ts = LOG_T0 + i * LOG_GAP; if (t < ts) break;
      var L = LINES[i], lab = L[0], val = null;
      try { val = L[1](); } catch (e) { val = ['—', GOLD]; }
      if (!val && t > LOG_T0 + n * LOG_GAP + 0.8) val = ['n/a', GOLD];
      var head = lab + ' ', dots = ''; while ((head + dots).length < 15) dots += '.';
      var full = head + dots + ' ', shown = Math.floor((t - ts) * CPS), y = y0 + i * lh;
      c.fillStyle = rgba(LILAC, 0.75 * A); c.fillText(full.slice(0, shown), x, y);
      var vx = x + full.length * cw, vs = shown - full.length;
      if (vs > 0) {
        if (val) { c.fillStyle = rgba(val[1], 0.95 * A); c.fillText(String(val[0]).slice(0, vs), vx, y); out.push(lab + ' ' + val[0]); }
        else { c.fillStyle = rgba(LILAC, (0.35 + 0.35 * Math.sin(t * 12)) * A); c.fillText('…', vx, y); }
      }
      if (shown < full.length + (val ? String(val[0]).length : 1) || i === n - 1) {   // the cursor
        var cx2 = x + Math.min(shown, full.length + (val ? String(val[0]).length : 1)) * cw;
        if (Math.sin(t * 18) > -0.2) { c.fillStyle = rgba(GOLD, 0.9 * A); c.fillRect(cx2 + 1, y - fs * 0.5, cw * 0.6, fs); }
      }
    }
    st.lines = out;
    // a thin violet frame on the left, like a terminal gutter
    c.fillStyle = rgba(VIOLET, 0.5 * A * ramp(t, LOG_T0 - 0.2, LOG_T0)); c.fillRect(x - pad + 4, y0 - lh * 0.6, 1.5, Math.max(0, Math.min(n, (t - LOG_T0) / LOG_GAP + 1)) * lh);
    c.restore();
  }

  /* ------------------------------------------------------------------ sound (only when the Sound switch allows it) */
  function soundOn() { try { var o = JSON.parse(W.localStorage.getItem('olympus.sfx') || 'null'); return !!(o && o.s === true && o.m !== true); } catch (e) { return false; } }
  function sfx(name) { try { var S = W.OLYMPUS_SFX; if (!S || !S.play || (S.sound && !S.sound()) || (W.OLYMPUS_QUIET && W.OLYMPUS_QUIET())) return; S.play(name); } catch (e) { /* never needed */ } }
  function cue(k, name) { if (!sounds[k]) { sounds[k] = 1; sfx(name); } }
  function loadSfx() {
    if (!soundOn() || W.OLYMPUS_SFX || d.querySelector('script[src*="olympus/sfx.js"]')) return;
    var s = d.createElement('script'); s.src = BASE + 'olympus/sfx.js?v=hfx1'; s.async = true; (d.head || R).appendChild(s);
  }

  /* ------------------------------------------------------------------ the 3D hall (lazy, after the first frame) */
  var glCv = null, glOn = 0, glAt = 0;
  function weak() { try { var cn = navigator.connection || {}, m = navigator.deviceMemory; return !!cn.saveData || /(^|-)(2g|3g)$/.test(String(cn.effectiveType || '')) || (typeof m === 'number' && m <= 2); } catch (e) { return false; } }
  function load3d() {
    if (done || !(W.WebGLRenderingContext || W.WebGL2RenderingContext) || weak() || /[?&]sc3d=0(&|$)/.test(W.location.search || '')) { st.gl = 'skipped'; return; }
    if (W.OlyPerf && W.OlyPerf.tier && W.OlyPerf.tier !== 'full') { st.gl = 'skipped'; return; }   // day-olyorg: 'lite' phones keep the 2D film
    st.gl = 'loading';
    var url; try { url = new URL(BASE + 'olympus/supercore3d.js?v=2', W.location.href).href; } catch (e) { st.gl = 'failed'; return; }
    var imp; try { imp = (new Function('u', 'return import(u)'))(url); } catch (e) { st.gl = 'failed'; return; }   // ES5 parse safe
    imp.then(function (m) {
      if (done || !el) return;
      if ((now() - t0) / 1000 > T3D_WAIT && HOLD < 0) { st.gl = 'late'; return; }
      glCv = d.createElement('canvas'); glCv.className = 'sc-gl'; el.insertBefore(glCv, cv);
      gl = m.create(glCv, { racks: racks, towers: towers, streams: streams, core: CORE, w: VW, h: VH, f: F, dpr: DPR });
      if (!gl) { st.gl = 'failed'; release3d(); return; }
      st.gl = 'on'; glAt = HOLD >= 0 ? -1 : (now() - t0) / 1000;
    }, function (e) { st.gl = 'failed'; st.err = String((e && e.message) || e); });
  }
  function glFail(e) { st.gl = 'failed'; st.err = String((e && e.message) || e); release3d(); }
  function release3d() {
    var g = gl; gl = null; glOn = 0;
    try { if (g && g.dispose) g.dispose(); } catch (e) { /* */ }
    try { if (glCv && glCv.parentNode) glCv.parentNode.removeChild(glCv); } catch (e) { /* */ }
    glCv = null;
    if (st.gl === 'on') st.gl = 'released';
  }

  /* ------------------------------------------------------------------ the frame */
  function frame() {
    raf = 0;
    if (done || skipping || !c) return;
    try {
      var tn = now(), t = HOLD >= 0 ? HOLD : (tn - t0) / 1000 * SPEED, C = cam(t), dt = lastT ? tn - lastT : 16; lastT = tn;
      st.frames++; st.ms = Math.round(tn - t0);
      st.fps = Math.round(st.frames / Math.max(0.001, (tn - t0) / 1000));
      // the guard: a slow phone drops to 1x pixels and fewer grains (once), never stutters on
      if (dt > 28 && t > 0.6) { slowN++; if (slowN > 18 && quality === 1) { quality = 0.6; fit(); build(); if (gl && gl.size) gl.size(VW, VH, F); } } else if (slowN > 0) slowN--;
      st.phase = t < 0.6 ? 'ignite' : t < 3.5 ? 'hall' : t < 4.6 ? 'word' : t < 5.3 ? 'hold' : 'handoff';
      if (t < 1.2 && W.OLYMPUS_SFX) cue('hum', 'pad');
      if (t > 3.5) cue('flare', 'portal');
      var ign = ramp(t, 0.12, 1.1), flare = sm(ramp(t, 3.35, 3.6)) * (1 - sm(ramp(t, 3.7, 4.5))), hallA = sm(ramp(t, 0.5, 1.2)) * (1 - 0.7 * sm(ramp(t, 3.6, 4.4)));
      // the 3D cross-fades in under the 2D layer once it has drawn (no black frame: the 2D hall stays until it is in)
      if (gl) {
        try { gl.render(t, C, hallA, ign, flare, 1 - sm(ramp(t, 4.15, 4.6))); } catch (e) { glFail(e); }
        if (gl) { glOn = sm(ramp(t, glAt + 0.05, glAt + 0.45)); glCv.style.opacity = String(glOn); }
      }
      c.setTransform(DPR, 0, 0, DPR, 0, 0);
      c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1;
      if (glOn >= 1) c.clearRect(0, 0, VW, VH);
      else { c.fillStyle = 'rgba(0,0,0,' + (1 - glOn).toFixed(3) + ')'; c.clearRect(0, 0, VW, VH); c.fillRect(0, 0, VW, VH); }
      var core = null;
      if (glOn < 1) {
        var A2 = 1 - glOn;
        if (hallA > 0.01) { drawHall(t, C, hallA * A2); drawStreams(t, C, hallA * A2); }
        core = drawCore(t, C, A2, ign, flare);
      }
      if (!core) { var pc = P(CORE[0], CORE[1], CORE[2], C); core = pc ? [pc[0], pc[1], 0] : null; }
      if (glOn > 0 && flare > 0) { c.globalCompositeOperation = 'lighter'; var fw = 40 + 600 * flare; c.globalAlpha = flare * glOn; c.drawImage(SPR.w, core[0] - fw, core[1] - fw, fw * 2, fw * 2); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }
      // the vignette
      var vg = c.createRadialGradient(CX, HY, Math.min(VW, VH) * 0.3, CX, HY, Math.max(VW, VH) * 0.75);
      vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,0.75)'); c.fillStyle = vg; c.fillRect(0, 0, VW, VH);
      drawWord(t, core);
      drawLog(t, 1 - sm(ramp(t, 4.9, 5.4)));
      // 4. the shockwave opens onto the Home: a gold ring, and the film masked away inside it
      var hs = ramp(t, 5.25, 6.2);
      if (hs > 0) {
        var ox = CX, oy = wordY(), rr = ease(hs) * Math.hypot(VW, VH) * 1.05;
        c.save(); c.globalCompositeOperation = 'lighter'; c.strokeStyle = rgba(GOLD, 0.9 * (1 - hs)); c.lineWidth = 3 + 10 * (1 - hs);
        c.shadowColor = rgba(VIOLET, 1); c.shadowBlur = 24; c.beginPath(); c.arc(ox, oy, rr, 0, 6.2832); c.stroke(); c.restore();
        var m = 'radial-gradient(circle at ' + ox.toFixed(0) + 'px ' + oy.toFixed(0) + 'px, transparent ' + Math.max(0, rr - 50).toFixed(0) + 'px, #000 ' + (rr + 30).toFixed(0) + 'px)';
        el.style.webkitMaskImage = m; el.style.maskImage = m;
        el.style.opacity = String(1 - sm(ramp(t, 5.8, 6.25)));
        if (!arrived && t > 5.3) arrive();
      }
      if (HOLD >= 0) st.hold = (st.hold || 0) + 1;
      if (t < LEN) raf = W.requestAnimationFrame(frame); else finish('done');
    } catch (err) { fail(err); }
  }
  function arrive() {   // the 6 doors arrive (supercore.css; transform + opacity only)
    if (arrived) return; arrived = true;
    try { R.classList.add('sc-arrive'); setTimeout(function () { R.classList.remove('sc-arrive'); }, 1600); } catch (e) { /* */ }
  }

  /* ------------------------------------------------------------------ the end, whatever ends it */
  function finish(how) {
    if (done) return;
    done = true; st.state = how || 'done'; st.ms = Math.round(now() - t0);
    try { W.cancelAnimationFrame(raf); } catch (e) { /* */ }
    clearTimeout(killT);
    if (how !== 'done' && how !== 'skipped') arrived = true;   // a hidden tab or an error: the Home is simply there
    else arrive();
    release3d();
    try { var S = W.OLYMPUS_SFX; if (S && S.stop) S.stop('pad'); } catch (e) { /* */ }
    try { if (el && el.parentNode) el.parentNode.removeChild(el); } catch (e) { /* */ }
    uncover();
    try {
      R.removeAttribute('data-oly-supercore');
      d.removeEventListener('keydown', onKey, true); d.removeEventListener('visibilitychange', onVis);
      W.removeEventListener('pointerup', up, true); W.removeEventListener('pointercancel', up, true); W.removeEventListener('resize', onSize);
    } catch (e) { /* */ }
    c = null; cv = null; el = null; parts = []; racks = []; towers = []; streams = []; word = null;
    try { W.dispatchEvent(new Event('oly:supercore-end')); } catch (e) { /* old browser */ }
  }
  function fail(e) { st.err = String((e && e.message) || e || 'error'); finish('failed'); }
  function skip(e) {
    if (done || skipping) return;
    skipping = true; st.phase = 'skip';
    if (e && e.type === 'pointerdown') holdUp = true;
    try { W.cancelAnimationFrame(raf); } catch (x) { /* */ }
    arrive();
    try { el.style.transition = 'opacity 180ms ease-out'; el.style.opacity = '0'; } catch (x) { /* */ }
    setTimeout(function () {   // the finger is still down: its click must not land on a door
      var n = 0, tick = function () { if (!holdUp || (n += 50) > 700) finish('skipped'); else setTimeout(tick, 50); };
      tick();
    }, 180);
  }
  var taps = [];
  function tap(e) {   // three quick taps skip (owner 2026-12-18: no skip text on screen; one or two taps do nothing): each within 450 ms of the last, all inside 1 s
    if (done || skipping || (e && e.isPrimary === false)) return;
    var n = (e && e.timeStamp) || now();
    if (taps.length && n - taps[taps.length - 1] > 450) taps = [];
    taps.push(n);
    while (n - taps[0] > 1000) taps.shift();
    if (taps.length >= 3) { taps = []; skip(e); }
  }
  function onKey(e) {
    if (e.key !== 'Escape' && e.key !== 'Enter' && e.key !== ' ' && e.key !== 'Spacebar') return;
    e.preventDefault(); e.stopPropagation(); skip(e);
  }
  function onVis() { if (d.visibilityState && d.visibilityState !== 'visible') finish('hidden'); }
  function up() { if (holdUp) setTimeout(function () { holdUp = false; }, 60); }
  function onSize() { try { fit(); } catch (e) { fail(e); } }

  /* ------------------------------------------------------------------ start */
  function addCss() {
    if (d.querySelector('link[href*="olympus/supercore.css"]')) return;
    var l = d.createElement('link'); l.rel = 'stylesheet'; l.href = BASE + 'olympus/supercore.css?v=2'; (d.head || R).appendChild(l);
  }
  function start() {
    t0 = now(); st.state = 'playing'; st.phase = 'ignite';
    addCss();
    el = d.createElement('div'); el.className = 'sc-film'; el.setAttribute('aria-hidden', 'true');
    // inline essentials: the film covers the screen from its first frame even before supercore.css arrives
    el.style.cssText = 'position:fixed;left:0;top:0;right:0;bottom:0;z-index:2147483001;background:#000;overflow:hidden;touch-action:none;-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent';
    cv = d.createElement('canvas'); cv.className = 'sc-2d'; cv.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;display:block';
    el.appendChild(cv);
    c = cv.getContext('2d');
    if (!c) { finish('failed'); return; }
    safe(); build(); fit();
    c.setTransform(DPR, 0, 0, DPR, 0, 0); c.fillStyle = '#000'; c.fillRect(0, 0, VW, VH);   // the first frame is black, not empty
    R.appendChild(el);   // on <html>, like the app intros: always the full screen
    R.setAttribute('data-oly-supercore', 'playing');
    uncover();           // the loader's black cover hands over to the film in the same frame (no flash of the Home)
    if (HOLD < 0) killT = setTimeout(function () { finish('deadline'); }, Math.round(LEN * 1000 / SPEED + 1800));
    el.addEventListener('pointerdown', tap);   // a tap's click lands on the film itself, never on a door
    W.addEventListener('pointerup', up, true); W.addEventListener('pointercancel', up, true); W.addEventListener('resize', onSize);
    d.addEventListener('keydown', onKey, true); d.addEventListener('visibilitychange', onVis);
    if (d.visibilityState && d.visibilityState !== 'visible') { finish('hidden'); return; }
    loadData(); loadSfx();
    raf = W.requestAnimationFrame(function (ts) { frame(ts); W.setTimeout(function () { try { load3d(); } catch (e) { st.gl = 'failed'; } }, 0); });
  }
  try {
    if (d.body) start(); else d.addEventListener('DOMContentLoaded', function () { try { start(); } catch (e) { fail(e); } });
  } catch (e) { fail(e); }
}());
