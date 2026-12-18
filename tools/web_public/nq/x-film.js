/* DASH v8 "OLYMPUS BEYOND" FILM lane (dash8-film 2026-12-03; v7 dash7-film): the NQ deck's first-visit opening + the station stingers.
 * The OPENING (<= 2.5 s), an OVERLAY over the real Command (which paints and loads underneath: no LCP hit):
 *   0.00-1.10  space: warp stars slow down; a night-side planet rises, its lights = NQ City; we dive at them (a gold sunrise on the limb)
 *   0.60-1.25  atmosphere entry: heat streaks, violet haze, clouds rushing past (it hides the cut)
 *   1.00-2.15  NQ City: the camera falls from straight above, tilts and turns; towers rise, windows light, light trails on the avenues,
 *              the gold core tower with its beacon in the middle
 *   1.72-2.40  the DAY $ decodes in over the core (block glyphs -> Command's own #nqfCmd .xc-big text, its age chip; "— —" + NO PC REPORT YET;
 *              DEMO labelled; never invented); a lens flare off the beacon
 *   2.02-2.50  a gold shockwave opens onto Command; 'nqx-film-end'; NQX.design.scan on Command's first panels
 * STINGERS: NQX.film.sting('sweep' | 'flare' | 'warp', { x, y, dir }) -> ms (0 = not played): 300-420 ms of light over the page on a station
 *   change (one reused 2D canvas, pointer-events none, its bitmap freed after); off with reduced motion / Low motion / during the opening.
 * Canvas 2D only: the deck's ONE WebGL context belongs to x-gl.js (never a second one here).
 * API  NQX.film = { play(opts) / boot(opts) -> true if it plays, sting(kind, o), skip(), state() }  opts: { force, day, lvl, age, demo, onDone(state) }
 *      boot() calls onDone exactly once: at the end, or at once (async) when it does not play.
 *      <script defer src="x-film.js?v=3" data-auto></script> = play() as soon as the script runs.
 * Plays only on the first visit of the New York day (localStorage 'nqx.film.day', try/catch) unless ?film=1 / opts.force; never with
 * ?film=0, prefers-reduced-motion, NQX.motion.low() (Low / battery saver / weak phone), Save-Data, or automation (navigator.webdriver)
 * unless ?film=1. Three quick taps (each within 450 ms of the last, all inside 1 s; one or two do nothing) / Esc / Enter / Space skip,
 * and nothing on screen says so (owner 2026-12-18: no "TAP TO SKIP"); a hidden tab, the deadline timer or any error ends it. Never throws.
 * Test hooks: window.__nqxFilm = { state, frames, ms, why, day, phase, stings }; ?filmat=<s> holds the clock at one moment. ES5 (Safari 16).
 */
(function () {
  'use strict';
  var W = window, d = document, R = d.documentElement;
  W.NQX = W.NQX || {};
  if (W.NQX.film) return;
  var st = W.__nqxFilm = { state: 'idle', frames: 0, ms: 0, why: '', day: '', phase: '', err: '' };
  var me = d.currentScript;

  /* ------------------------------------------------------------------ helpers */
  var LEN = 2.5;
  var q = function () { return W.location.search || ''; };
  var now = function () { return W.performance && performance.now ? performance.now() : Date.now(); };
  var cl = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var ramp = function (t, a, b) { return cl((t - a) / (b - a)); };
  var ease = function (x) { x = cl(x); return 1 - Math.pow(1 - x, 3); };
  var inout = function (x) { x = cl(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  var sm = function (x) { x = cl(x); return x * x * (3 - 2 * x); };
  var seed = 7;
  var rnd = function () { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
  var VIOLET = [157, 89, 238], GOLD = [241, 193, 75], MINT = [119, 219, 137], RED = [255, 77, 106], WHITE = [246, 241, 255], LILAC = [201, 167, 255];
  var rgba = function (c, a) { return 'rgba(' + (c[0] | 0) + ',' + (c[1] | 0) + ',' + (c[2] | 0) + ',' + (a < 0 ? 0 : a > 1 ? 1 : a).toFixed(3) + ')'; };
  var MONO = '"JetBrains Mono", "Space Mono", ui-monospace, "SF Mono", Menlo, monospace', TITLE = '"Space Grotesk", -apple-system, system-ui, sans-serif';
  function ls(k, v) { try { if (v === undefined) return W.localStorage.getItem(k); W.localStorage.setItem(k, v); } catch (e) { /* private mode */ } return null; }
  function nyDay() { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date()); } catch (e) { return new Date().toDateString(); } }

  function whyNot(o) {
    var s = q(), forced = !!(o && o.force) || /[?&]film=1(&|$)/.test(s);
    if (/[?&]film=0(&|$)/.test(s) || ls('nqx.film') === 'off') return 'switched off';
    try { if (W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches) return 'reduced motion'; } catch (e) { /* */ }
    try { var M = W.NQX.motion; if ((M && typeof M.low === 'function' && M.low()) || ls('nqx.motion') === 'low') return 'low power'; } catch (e) { /* */ }
    try { if (navigator.connection && navigator.connection.saveData) return 'save data'; } catch (e) { /* */ }
    if (navigator.webdriver && !forced) return 'automation';
    if (!forced && ls('nqx.film.day') === nyDay()) return 'seen today';
    return '';
  }

  /* ------------------------------------------------------------------ the day $ (Command's own number; never invented) */
  var DAY = { text: null, lvl: '', age: '' }, given = null;
  function readDay() {
    if (given && given.day != null) { DAY.text = String(given.day); DAY.lvl = given.lvl || ''; DAY.age = given.demo ? 'DEMO' : String(given.age || ''); return; }
    try {
      var b = d.querySelector('#nqfCmd .xc-big') || d.querySelector('.nqf-day b');
      if (!b) return;
      var tx = (b.textContent || '').trim();
      if (!tx || tx === '-' || tx === '—' || !/\d/.test(tx)) { DAY.text = '—'; DAY.lvl = ''; return; }
      DAY.text = tx; DAY.lvl = /\bok\b/.test(b.className) ? 'ok' : /\bbad\b/.test(b.className) ? 'bad' : '';
      var a = d.querySelector('#nqfCmd .xc-age') || d.querySelector('.nqf-day small');
      DAY.age = a ? (a.textContent || '').trim() : '';
    } catch (e) { /* the film shows "—" */ }
  }
  var GLYPHS = '\u2588\u2593\u2592\u2591\u259a\u259e';   // block glyphs only: no frame ever shows a believable wrong $ (design / qa rule)
  function decode(text, k, t) {   // scramble -> the value, left to right
    var out = '', n = text.length, i, fixed = Math.floor(k * (n + 2));
    for (i = 0; i < n; i++) {
      var ch = text.charAt(i);
      if (i < fixed || ch === ' ') out += ch;
      else out += GLYPHS.charAt(Math.floor((Math.sin((i + 1) * 12.9898 + Math.floor(t * 30) * 78.233) * 43758.5453 % 1 + 1) % 1 * GLYPHS.length));
    }
    return out;
  }

  /* ------------------------------------------------------------------ the stage */
  var el = null, cv = null, c = null, raf = 0, killT = 0, t0 = 0, done = false, skipping = false, holdUp = false, HOLD = -1;
  var VW = 1, VH = 1, DPR = 1, F = 1, CX = 0, CY = 0, SPR = {}, stars = [], lights = [], city = [], cars = [], clouds = [], slowN = 0, lastT = 0, quality = 1;
  function sprite(col, inner) {
    var n = 64, s = d.createElement('canvas'); s.width = s.height = n;
    var x = s.getContext('2d'), g = x.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
    g.addColorStop(0, rgba(inner || WHITE, 1)); g.addColorStop(0.18, rgba(col, 0.85)); g.addColorStop(0.5, rgba(col, 0.22)); g.addColorStop(1, rgba(col, 0));
    x.fillStyle = g; x.fillRect(0, 0, n, n); return s;
  }
  function build() {
    SPR.v = sprite(VIOLET, LILAC); SPR.g = sprite(GOLD, [255, 244, 214]); SPR.m = sprite(MINT, [225, 255, 232]); SPR.w = sprite([255, 236, 190]);
    seed = 7; stars = []; lights = []; city = []; cars = []; clouds = [];
    var i, N = Math.round(170 * quality);
    for (i = 0; i < N; i++) stars.push({ x: (rnd() - 0.5) * 2, y: (rnd() - 0.5) * 2, z: 0.15 + rnd() * 1.6, b: 0.4 + rnd() * 0.6 });
    for (i = 0; i < Math.round(260 * quality); i++) {   // the night side's lights: NQ City's grid seen from orbit (a dense core, avenues, outskirts)
      var r = Math.pow(rnd(), 1.8) * 1.0, a = rnd() * 6.2832, av = rnd() < 0.4;
      lights.push({ u: av ? (rnd() - 0.5) * 1.6 : Math.cos(a) * r, v: av ? Math.round((rnd() - 0.5) * 6) / 6 * 0.7 : Math.sin(a) * r, c: rnd() < 0.18 ? 'v' : rnd() < 0.3 ? 'm' : 'g', s: 0.6 + rnd() });
    }
    var G = quality < 1 ? 4 : 6, x, z;   // the city: a (2G+1)^2 grid of blocks, a plaza ring, the gold core tower in the middle
    for (x = -G; x <= G; x++) for (z = -G; z <= G; z++) {
      var dd = Math.sqrt(x * x + z * z); if (dd > G + 0.6) continue;
      if (x === 0 && z === 0) { city.push({ x0: -0.7, x1: 0.7, z0: -0.7, z1: 0.7, h: 9, core: 1 }); continue; }
      if (dd < 1.5) continue;   // the plaza around the core
      var hb = (1.2 + rnd() * 2.6) * (1.6 - dd / (G + 1)) + (rnd() < 0.08 ? 3 : 0), w = 0.55 + rnd() * 0.25;
      city.push({ x0: x * 2 - w, x1: x * 2 + w, z0: z * 2 - w, z1: z * 2 + w, h: Math.max(0.5, hb), hue: rnd(), win: rnd() });
    }
    for (i = 0; i < Math.round(34 * quality); i++) cars.push({ lane: Math.round((rnd() - 0.5) * 2 * G) * 2 + 1, ax: rnd() < 0.5, sp: (rnd() < 0.5 ? -1 : 1) * (6 + rnd() * 8), ph: rnd() * 30, c: rnd() < 0.5 ? GOLD : MINT });
    for (i = 0; i < 9; i++) clouds.push({ x: (rnd() - 0.5) * 1.6, y: (rnd() - 0.5) * 1.2, s: 0.5 + rnd() * 0.8, ph: rnd() });
  }
  function fit() {
    VW = Math.max(1, W.innerWidth); VH = Math.max(1, W.innerHeight);
    DPR = Math.min(W.devicePixelRatio || 1, quality < 1 ? 1 : 1.5);
    cv.width = Math.round(VW * DPR); cv.height = Math.round(VH * DPR);
    F = Math.min(VW, VH * 0.62) * 1.05; CX = VW / 2; CY = VH * 0.46;
  }

  /* 1. space: warp stars, a night-side planet whose lights are NQ City, the dive (0 - 1.15 s) */
  function drawSpace(t, A) {
    var warp = 1 - ease(ramp(t, 0.0, 0.9)), i, s, k;
    c.globalCompositeOperation = 'lighter'; c.lineCap = 'round';
    for (i = 0; i < stars.length; i++) {
      s = stars[i];
      var z = s.z - (t * (0.9 + 2.2 * warp)) % 1.8; if (z < 0.08) z += 1.8;
      var z2 = z + 0.03 + 0.25 * warp, px = CX + s.x / z * VW * 0.35, py = CY + s.y / z * VW * 0.35, qx = CX + s.x / z2 * VW * 0.35, qy = CY + s.y / z2 * VW * 0.35;
      if (px < -20 || px > VW + 20 || py < -20 || py > VH + 20) continue;
      c.strokeStyle = rgba(s.b > 0.85 ? GOLD : WHITE, s.b * A * Math.min(1, 1.6 - z)); c.lineWidth = Math.max(0.6, 1.8 / z * 0.5);
      c.beginPath(); c.moveTo(qx, qy); c.lineTo(px, py); c.stroke();
    }
    c.globalCompositeOperation = 'source-over';
    // the planet: we dive at the point under the screen centre; it grows until it fills the view
    var g = ramp(t, 0.12, 1.1), R0 = VW * (0.62 + 10 * g * g * g), py0 = CY + R0 * 0.8;   // we dive at (CX, CY), just under the limb
    var at = c.createRadialGradient(CX, py0, R0 * 0.96, CX, py0, R0 * 1.14);   // the atmosphere: a thick violet rim
    at.addColorStop(0, rgba(VIOLET, 0.0)); at.addColorStop(0.18, rgba([180, 120, 255], 0.85 * A)); at.addColorStop(0.45, rgba(VIOLET, 0.35 * A)); at.addColorStop(1, rgba(VIOLET, 0));
    c.fillStyle = at; c.beginPath(); c.arc(CX, py0, R0 * 1.14, 0, 6.2832); c.fill();
    var body = c.createRadialGradient(CX, py0 - R0, 0, CX, py0 - R0 * 0.4, R0 * 1.3);   // the night side: lit a little from the limb
    body.addColorStop(0, 'rgba(48,30,84,' + A.toFixed(3) + ')'); body.addColorStop(0.35, 'rgba(18,12,32,' + A.toFixed(3) + ')'); body.addColorStop(1, 'rgba(4,3,8,' + A.toFixed(3) + ')');
    c.fillStyle = body; c.beginPath(); c.arc(CX, py0, R0, 0, 6.2832); c.fill();
    c.strokeStyle = rgba([215, 190, 255], 0.9 * A); c.lineWidth = 1.6; c.beginPath(); c.arc(CX, py0, R0, Math.PI * 1.08, Math.PI * 1.92); c.stroke();   // the lit limb
    // the sun rising over the limb: a gold flare that makes the planet read as a planet
    k = A * (1 - ramp(t, 0.5, 0.9));
    if (k > 0.01) { c.globalCompositeOperation = 'lighter'; var fx = CX + R0 * 0.42, fy = py0 - Math.sqrt(Math.max(0, R0 * R0 - (R0 * 0.42) * (R0 * 0.42))); c.globalAlpha = k; c.drawImage(SPR.w, fx - 70, fy - 70, 140, 140); c.drawImage(SPR.g, fx - 260, fy - 14, 520, 28); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }
    // NQ City's lights at the dive point, growing with the planet
    var sc = R0 * 0.16;
    c.globalCompositeOperation = 'lighter';
    for (i = 0; i < lights.length; i++) {
      var L = lights[i], lx = CX + L.u * sc, ly = CY + L.v * sc * 0.55; if (lx < -10 || lx > VW + 10 || ly < -10 || ly > VH + 10) continue;
      var ls2 = Math.max(1, L.s * (1 + sc * 0.004)); c.globalAlpha = A * (0.55 + 0.45 * Math.sin(t * 7 + i)); c.drawImage(SPR[L.c], lx - ls2 * 2, ly - ls2 * 2, ls2 * 4, ls2 * 4);
    }
    c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
  }
  /* 2. atmosphere entry: heat streaks, a violet haze and clouds rushing past (0.6 - 1.25 s): it hides the cut to the city */
  function drawEntry(t) {
    var e = sm(ramp(t, 0.6, 0.95)) * (1 - sm(ramp(t, 1.05, 1.3))), i;
    if (e <= 0.005) return;
    c.globalCompositeOperation = 'lighter';
    for (i = 0; i < 26; i++) {   // heat streaks flying outwards
      var a = i * 2.4 + 0.3, u = ((t * 2.4 + i * 0.137) % 1), r0 = 40 + u * Math.hypot(VW, VH) * 0.7, r1 = r0 + 60 + u * 160;
      c.strokeStyle = rgba(i % 3 ? GOLD : VIOLET, 0.5 * e * (1 - u)); c.lineWidth = 1 + u * 3;
      c.beginPath(); c.moveTo(CX + Math.cos(a) * r0, CY + Math.sin(a) * r0); c.lineTo(CX + Math.cos(a) * r1, CY + Math.sin(a) * r1); c.stroke();
    }
    c.globalCompositeOperation = 'source-over';
    var hz = c.createRadialGradient(CX, CY, 0, CX, CY, Math.hypot(VW, VH) * 0.6);   // the haze: violet glass, brightest at the centre
    hz.addColorStop(0, rgba([90, 50, 150], 0.75 * e)); hz.addColorStop(0.6, rgba([40, 20, 75], 0.85 * e)); hz.addColorStop(1, rgba([10, 5, 20], 0.9 * e));
    c.fillStyle = hz; c.fillRect(0, 0, VW, VH);
    for (i = 0; i < clouds.length; i++) {   // clouds rushing past the camera
      var cl2 = clouds[i], z = 1 - ((t - 0.6) * 1.6 + cl2.ph) % 1; if (z <= 0.05) continue;
      var x = CX + cl2.x / z * VW * 0.35, y = CY + cl2.y / z * VW * 0.35, s = cl2.s / z * 120;
      c.globalAlpha = e * 0.5 * Math.min(1, (1 - z) * 3); c.drawImage(SPR.v, x - s, y - s * 0.6, s * 2, s * 1.2);
    }
    c.globalAlpha = 1;
  }
  /* 3. NQ City: the camera falls from straight above, tilts and turns, and settles over the core tower (1.0 - 2.5 s) */
  function camAt(t) {
    var k = inout(ramp(t, 1.0, 2.15));
    var dist = 50 - 31 * k, pitch = (88 - 60 * k) * Math.PI / 180, yaw = (0.9 - 0.9 * k) + t * 0.04;
    return { d: dist, p: pitch, y: yaw, T: [0, 3, 0], sp: Math.sin(pitch), cp: Math.cos(pitch), sy: Math.sin(yaw), cy: Math.cos(yaw) };
  }
  function proj(x, y, z, K) {   // world -> screen (yaw about the core, then the orbit camera)
    var rx = x * K.cy - z * K.sy, rz = x * K.sy + z * K.cy, ry = y - K.T[1];
    var ex = rx, ey = ry - K.d * K.sp, ez = rz + K.d * K.cp;   // relative to the camera
    var yc = ey * K.cp + ez * K.sp, zc = -ey * K.sp + ez * K.cp;
    if (zc < 0.3) return null;
    return [CX + ex / zc * F, CY - yc / zc * F, zc];
  }
  function camWorld(K) {   // the camera in the yawed frame (for face culling)
    return [0, K.T[1] + K.d * K.sp, -K.d * K.cp];
  }
  function quad(a, b, e, f) { c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.lineTo(e[0], e[1]); c.lineTo(f[0], f[1]); c.closePath(); }
  function drawCity(t, A) {
    var K = camAt(t), CW = camWorld(K), i, j;
    // the sky and the horizon: a violet glow at the real horizon line, the ground fog under it, a far skyline (no empty void)
    var hy = CY - F * Math.tan(K.p);
    if (hy > -120) {
      var hz = c.createLinearGradient(0, hy - 160, 0, hy + 40); hz.addColorStop(0, rgba(VIOLET, 0)); hz.addColorStop(0.75, rgba([130, 70, 220], 0.38 * A)); hz.addColorStop(1, rgba([255, 214, 140], 0.25 * A));
      c.fillStyle = hz; c.fillRect(0, hy - 160, VW, 200);
      c.fillStyle = 'rgba(12,9,22,' + A.toFixed(3) + ')'; c.fillRect(0, hy, VW, VH - hy);
      for (i = 0; i < 46; i++) {   // the far skyline: low silhouettes with violet tops, gold windows here and there
        var sx = ((i * 0.6180339 + 0.13) % 1) * VW * 1.3 - VW * 0.15 + Math.sin(K.y) * 60, sw = 8 + (i * 37 % 23), sh = 10 + (i * 53 % 47) * (0.6 + 0.4 * Math.abs(Math.sin(i))) ;
        c.fillStyle = 'rgba(18,14,30,' + (0.95 * A).toFixed(3) + ')'; c.fillRect(sx, hy - sh, sw, sh);
        c.fillStyle = rgba(i % 5 ? VIOLET : GOLD, 0.6 * A); c.fillRect(sx, hy - sh, sw, 1);
      }
      for (i = 0; i < 40; i++) { var stx = ((i * 0.7548776) % 1) * VW, sty = ((i * 0.5698403) % 1) * (hy - 170); if (sty > 0) { c.fillStyle = rgba(WHITE, 0.35 * A * (0.5 + 0.5 * Math.sin(t * 3 + i))); c.fillRect(stx, sty, 1.3, 1.3); } }
    }
    // the ground: dark glass, a street grid in violet, light trails on the avenues
    var G = quality < 1 ? 4 : 6, ext = G * 2 + 2;
    c.lineWidth = 1;
    for (i = -G - 1; i <= G; i++) {
      var s = i * 2 + 1, a = proj(s, 0, -ext, K), b = proj(s, 0, ext, K), e = proj(-ext, 0, s, K), f = proj(ext, 0, s, K);
      c.strokeStyle = rgba(VIOLET, 0.22 * A);
      if (a && b) { c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke(); }
      if (e && f) { c.beginPath(); c.moveTo(e[0], e[1]); c.lineTo(f[0], f[1]); c.stroke(); }
    }
    c.globalCompositeOperation = 'lighter'; c.lineCap = 'round';
    for (i = 0; i < cars.length; i++) {
      var cr = cars[i], u = ((t * cr.sp + cr.ph) % (ext * 2) + ext * 2) % (ext * 2) - ext, u2 = u - cr.sp * 0.06;
      var p1 = cr.ax ? proj(u, 0.05, cr.lane, K) : proj(cr.lane, 0.05, u, K), p2 = cr.ax ? proj(u2, 0.05, cr.lane, K) : proj(cr.lane, 0.05, u2, K);
      if (!p1 || !p2) continue;
      c.strokeStyle = rgba(cr.c, 0.85 * A); c.lineWidth = Math.max(1, Math.min(4, F / p1[2] * 0.08)); c.beginPath(); c.moveTo(p2[0], p2[1]); c.lineTo(p1[0], p1[1]); c.stroke();
    }
    c.globalCompositeOperation = 'source-over';
    // the towers, far to near; each draws the faces that look at the camera, then its roof
    var list = [];
    for (i = 0; i < city.length; i++) {
      var B = city[i], mx = (B.x0 + B.x1) / 2, mz = (B.z0 + B.z1) / 2, rx = mx * K.cy - mz * K.sy, rz = mx * K.sy + mz * K.cy;
      B.dd = (rx - CW[0]) * (rx - CW[0]) + (rz - CW[2]) * (rz - CW[2]); list.push(B);
    }
    list.sort(function (p, o) { return o.dd - p.dd; });
    var core = null;
    for (i = 0; i < list.length; i++) {
      B = list[i];
      var rise = B.core ? 1 : ease(ramp(t, 1.05 + B.hue * 0.35, 1.45 + B.hue * 0.35)), h = B.h * rise;
      var P = [[B.x0, 0, B.z0], [B.x1, 0, B.z0], [B.x1, 0, B.z1], [B.x0, 0, B.z1], [B.x0, h, B.z0], [B.x1, h, B.z0], [B.x1, h, B.z1], [B.x0, h, B.z1]], Q = [], ok = true;
      for (j = 0; j < 8; j++) { Q.push(proj(P[j][0], P[j][1], P[j][2], K)); if (!Q[j]) ok = false; }
      if (!ok) continue;
      // the faces that look at the camera (by their winding on screen), then the roof
      var faces = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]];
      for (j = 0; j < 4; j++) {
        var f4 = faces[j], A0 = Q[f4[0]], A1 = Q[f4[1]], A2 = Q[f4[2]];
        var cross = (A1[0] - A0[0]) * (A2[1] - A0[1]) - (A1[1] - A0[1]) * (A2[0] - A0[0]);
        if (cross >= 0) continue;   // back face
        quad(Q[f4[0]], Q[f4[1]], Q[f4[2]], Q[f4[3]]);
        c.fillStyle = B.core ? 'rgba(40,28,10,' + (0.96 * A).toFixed(3) + ')' : (j % 2 ? 'rgba(16,13,24,' : 'rgba(22,19,30,') + (0.97 * A).toFixed(3) + ')'; c.fill();
        c.strokeStyle = rgba(B.core ? GOLD : [77, 46, 118], (B.core ? 0.9 : 0.75) * A); c.lineWidth = 1; c.stroke();
        if (!B.core && h > 0.8) {   // window bands
          var nb = Math.min(5, Math.floor(h / 0.7));
          for (var w2 = 1; w2 <= nb; w2++) {
            var fr = w2 / (nb + 1), l0 = [Q[f4[0]][0] + (Q[f4[3]][0] - Q[f4[0]][0]) * fr, Q[f4[0]][1] + (Q[f4[3]][1] - Q[f4[0]][1]) * fr], l1 = [Q[f4[1]][0] + (Q[f4[2]][0] - Q[f4[1]][0]) * fr, Q[f4[1]][1] + (Q[f4[2]][1] - Q[f4[1]][1]) * fr];
            var lit = Math.sin(w2 * 3.1 + B.win * 20 + j) > -0.2;
            if (!lit) continue;
            c.strokeStyle = rgba((w2 + j + (B.win * 4 | 0)) % 4 === 0 ? GOLD : (w2 % 3 === 1 ? MINT : VIOLET), 0.55 * A * ramp(t, 1.2 + B.hue * 0.3, 1.5 + B.hue * 0.3));
            c.lineWidth = Math.max(0.6, Math.min(2.2, F / Q[f4[0]][2] * 0.05)); c.beginPath(); c.moveTo(l0[0], l0[1]); c.lineTo(l1[0], l1[1]); c.stroke();
          }
        }
      }
      quad(Q[4], Q[5], Q[6], Q[7]);
      c.fillStyle = B.core ? 'rgba(90,62,16,' + A.toFixed(3) + ')' : 'rgba(29,24,48,' + A.toFixed(3) + ')'; c.fill();
      c.strokeStyle = rgba(B.core ? GOLD : VIOLET, (B.core ? 1 : 0.85) * A); c.lineWidth = B.core ? 1.8 : 1.2; c.stroke();
      if (B.core) { var top = proj(0, h + 0.6, 0, K); core = top; }
    }
    // the core tower's beacon: a gold light straight up into the sky
    if (core) {
      c.globalCompositeOperation = 'lighter';
      var sky = proj(0, 60, 0, K);
      if (sky) { var bg = c.createLinearGradient(core[0], core[1], sky[0], sky[1]); bg.addColorStop(0, rgba(GOLD, 0.55 * A)); bg.addColorStop(1, rgba(GOLD, 0)); c.strokeStyle = bg; c.lineWidth = Math.max(2, F / core[2] * 0.5); c.beginPath(); c.moveTo(core[0], core[1]); c.lineTo(sky[0], sky[1]); c.stroke(); }
      var gs = Math.max(18, F / core[2] * 3.2) * (0.85 + 0.15 * Math.sin(t * 9)); c.globalAlpha = A; c.drawImage(SPR.g, core[0] - gs, core[1] - gs, gs * 2, gs * 2); c.globalAlpha = 1;
      c.globalCompositeOperation = 'source-over';
    }
    return core;
  }
  function drawFlare(x, y, k, A) {   // a lens flare: a hot core, an anamorphic streak, ghosts along the axis through the centre
    if (k <= 0.005) return;
    c.save(); c.globalCompositeOperation = 'lighter'; c.globalAlpha = k * A;
    var s = 60 + 140 * k; c.drawImage(SPR.w, x - s, y - s, s * 2, s * 2);
    c.drawImage(SPR.v, x - VW * 0.9, y - 9, VW * 1.8, 18); c.drawImage(SPR.g, x - VW * 0.6, y - 3, VW * 1.2, 6);
    var dx = CX - x, dy = CY - y, gh = [[0.6, 26, 'v'], [1.25, 14, 'g'], [1.7, 40, 'm'], [2.1, 18, 'v']];
    for (var i = 0; i < gh.length; i++) { var gx = x + dx * gh[i][0], gy = y + dy * gh[i][0], r = gh[i][1]; c.globalAlpha = k * A * 0.45; c.drawImage(SPR[gh[i][2]], gx - r, gy - r, r * 2, r * 2); }
    c.restore();
  }
  function chipAt(text, y, col) {   // the age chip: a small pill, a dot, mono caps (the deck's xc-age look)
    c.font = '600 10px ' + MONO; var w = c.measureText(text).width + 26, h = 20, x = CX - w / 2;
    c.fillStyle = 'rgba(22,19,30,0.92)'; c.strokeStyle = rgba(col, 0.55); c.lineWidth = 1;
    c.beginPath(); if (c.roundRect) c.roundRect(x, y - h / 2, w, h, h / 2); else c.rect(x, y - h / 2, w, h); c.fill(); c.stroke();
    c.fillStyle = rgba(col, 0.9); c.beginPath(); c.arc(x + 10, y, 2.5, 0, 6.2832); c.fill();
    c.fillText(text, CX + 6, y + 0.5);
  }
  function drawDay(t, core) {   // the day $ decodes in above the core, with its age (or DEMO), under a HUD label
    var a = sm(ramp(t, 1.72, 1.88)) * (1 - sm(ramp(t, 2.25, 2.42)));
    if (a <= 0.005) return;
    if (t < 1.95 || DAY.text == null || DAY.text === '—') readDay();
    var txt = DAY.text == null ? '—' : DAY.text, k = ramp(t, 1.78, 2.1);
    var shown = txt === '—' ? txt : decode(txt, k, t), col = txt === '—' ? LILAC : DAY.lvl === 'ok' ? MINT : DAY.lvl === 'bad' ? RED : GOLD;
    var fs = Math.round(Math.min(VW * 0.16, 64)), y = Math.min(core[1] - fs * 0.9, VH * 0.36);
    st.day = txt;
    c.save(); c.textAlign = 'center'; c.textBaseline = 'middle'; c.globalAlpha = a;
    // a dark radial scrim behind the text block: it reads over the city and the beacon
    c.save(); c.translate(CX, y + fs * 0.1); c.scale(1, 0.55);
    var sr = Math.min(VW * 0.62, 260), sg = c.createRadialGradient(0, 0, 0, 0, 0, sr);
    sg.addColorStop(0, 'rgba(0,0,0,0.86)'); sg.addColorStop(0.6, 'rgba(0,0,0,0.62)'); sg.addColorStop(1, 'rgba(0,0,0,0)');
    c.fillStyle = sg; c.fillRect(-sr, -sr, sr * 2, sr * 2); c.restore();
    c.font = '600 10px ' + MONO; c.fillStyle = rgba(LILAC, 0.85); c.fillText('T O D A Y   ·   A L L   A C C O U N T S', CX, y - fs * 0.85);
    if (txt === '—') {   // no number: a dim mono "— —" (not a loading bar) and the age chip saying why
      c.font = '500 ' + Math.round(fs * 0.62) + 'px ' + MONO; c.fillStyle = rgba(LILAC, 0.55); c.fillText('\u2014 \u2014', CX, y);
      chipAt('NO PC REPORT YET', y + fs * 0.625 + 16, LILAC);
    } else {
      c.font = '700 ' + fs + 'px ' + MONO; c.shadowColor = rgba(col, 0.9); c.shadowBlur = 22; c.fillStyle = rgba(col, 1); c.fillText(shown, CX, y);
      c.shadowBlur = 0;
    }
    if (txt !== '—' && DAY.age && k >= 1) chipAt(DAY.age.toUpperCase(), y + fs * 0.625 + 16, DAY.age === 'DEMO' ? GOLD : LILAC);
    // HUD brackets around the number
    var bw = Math.min(VW - 40, fs * Math.max(4, txt.length) * 0.66), bh = fs * 1.25, L = 12;
    c.strokeStyle = rgba(VIOLET, 0.9); c.lineWidth = 1.5; c.beginPath();
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (s) { var x0 = CX + s[0] * bw / 2, y0 = y + s[1] * bh / 2; c.moveTo(x0, y0 - s[1] * L); c.lineTo(x0, y0); c.lineTo(x0 - s[0] * L, y0); });
    c.stroke(); c.restore();
  }

  /* ------------------------------------------------------------------ the frame */
  function frame() {
    raf = 0;
    if (done || skipping || !c) return;
    try {
      var tn = now(), t = HOLD >= 0 ? HOLD : (tn - t0) / 1000, dt = lastT ? tn - lastT : 16; lastT = tn;
      st.frames++; st.ms = Math.round(tn - t0);
      if (dt > 28 && t > 0.3 && HOLD < 0) { if (++slowN > 10 && quality === 1) { quality = 0.6; fit(); build(); } } else if (slowN > 0) slowN--;
      st.phase = t < 0.6 ? 'space' : t < 1.1 ? 'entry' : t < 1.75 ? 'city' : t < 2.0 ? 'day' : 'handoff';
      c.setTransform(DPR, 0, 0, DPR, 0, 0); c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1;
      c.fillStyle = '#000'; c.fillRect(0, 0, VW, VH);
      var spaceA = 1 - sm(ramp(t, 0.95, 1.12)), cityA = sm(ramp(t, 0.98, 1.2)), core = null;
      if (cityA > 0.005) {
        var sky = c.createLinearGradient(0, 0, 0, VH); sky.addColorStop(0, rgba([20, 10, 36], cityA)); sky.addColorStop(1, rgba([6, 3, 12], cityA));
        c.fillStyle = sky; c.fillRect(0, 0, VW, VH);
        core = drawCity(t, cityA);
      }
      if (spaceA > 0.005) drawSpace(t, spaceA);
      drawEntry(t);
      var vg = c.createRadialGradient(CX, CY, Math.min(VW, VH) * 0.3, CX, CY, Math.max(VW, VH) * 0.75);
      vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,0.7)'); c.fillStyle = vg; c.fillRect(0, 0, VW, VH);
      var at = core || [CX, CY];
      drawFlare(at[0], at[1], sm(ramp(t, 1.95, 2.08)) * (1 - sm(ramp(t, 2.12, 2.45))), 1);
      drawDay(t, at);
      var hk = sm(ramp(t, 0.25, 0.45)) * (1 - sm(ramp(t, 1.9, 2.1)));
      if (hk > 0.01) {
        c.save(); c.font = '600 10px ' + MONO; c.fillStyle = rgba(LILAC, 0.65 * hk);
        c.textAlign = 'left'; c.fillText(t < 1.0 ? 'OLYMPUS · APPROACH' : 'NQ CITY · DESCENT', 14, 30); c.restore();
      }
      var hs = ramp(t, 2.02, 2.5);
      if (hs > 0) {   // the shockwave opens onto Command
        var ox = at[0], oy = at[1], rr = inout(hs) * Math.hypot(VW, VH) * 1.05;
        c.save(); c.globalCompositeOperation = 'lighter'; c.strokeStyle = rgba(GOLD, 0.9 * (1 - hs)); c.lineWidth = 3 + 10 * (1 - hs);
        c.shadowColor = rgba(VIOLET, 1); c.shadowBlur = 24; c.beginPath(); c.arc(ox, oy, rr, 0, 6.2832); c.stroke(); c.restore();
        var m = 'radial-gradient(circle at ' + ox.toFixed(0) + 'px ' + oy.toFixed(0) + 'px, transparent ' + Math.max(0, rr - 50).toFixed(0) + 'px, #000 ' + (rr + 30).toFixed(0) + 'px)';
        el.style.webkitMaskImage = m; el.style.maskImage = m; el.style.opacity = String(1 - sm(ramp(t, 2.3, 2.5)));
      }
      if (HOLD >= 0) st.hold = (st.hold || 0) + 1;
      if (t < LEN) raf = W.requestAnimationFrame(frame); else finish('done');
    } catch (err) { fail(err); }
  }

  /* ------------------------------------------------------------------ the end */
  function finish(how) {
    if (done) return;
    done = true; st.state = how || 'done'; st.ms = Math.round(now() - t0);
    try { W.cancelAnimationFrame(raf); } catch (e) { /* */ }
    clearTimeout(killT);
    try { if (el && el.parentNode) el.parentNode.removeChild(el); } catch (e) { /* */ }
    try {
      R.classList.remove('nqx-film-on');
      d.removeEventListener('keydown', onKey, true); d.removeEventListener('visibilitychange', onVis);
      W.removeEventListener('pointerup', up, true); W.removeEventListener('pointercancel', up, true); W.removeEventListener('resize', onSize);
    } catch (e) { /* */ }
    c = null; cv = null; el = null; stars = []; lights = []; city = []; cars = []; clouds = [];
    if (st.state === 'done' || st.state === 'skipped') arrive();
    try { W.dispatchEvent(new CustomEvent('nqx-film-end', { detail: { how: st.state } })); } catch (e) { /* old browser */ }
    done1();
  }
  function arrive() {   // the hand-off looks continuous: Command's first holo panels get design's edge sweep + scan line (NQX.design.scan)
    try {
      var D = W.NQX.design; if (!D || typeof D.scan !== 'function') return;
      var list = d.querySelectorAll('#nqfCmd .x-holo, #nqfCmd .xc-hero, #nqfCmd .xc-grid > *'), n = 0;
      for (var i = 0; i < list.length && n < 4; i++) { if (list[i].getClientRects().length) { D.scan(list[i]); n++; } }
      st.scanned = n;
    } catch (e) { /* the panels are simply there */ }
  }
  var onDone = null;
  function done1() { var f = onDone; onDone = null; if (typeof f === 'function') { try { f(st.state); } catch (e) { /* the host's own problem */ } } }
  function fail(e) { st.err = String((e && e.message) || e || 'error'); finish('failed'); }
  function skip(e) {
    if (done || skipping || !el) return;
    skipping = true; st.phase = 'skip';
    if (e && e.type === 'pointerdown') holdUp = true;
    try { W.cancelAnimationFrame(raf); } catch (x) { /* */ }
    try { el.style.transition = 'opacity 160ms ease-out'; el.style.opacity = '0'; } catch (x) { /* */ }
    setTimeout(function () { var n = 0, tick = function () { if (!holdUp || (n += 50) > 700) finish('skipped'); else setTimeout(tick, 50); }; tick(); }, 160);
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
  function onKey(e) { if (e.key === 'Escape' || e.key === 'Enter' || e.key === ' ' || e.key === 'Spacebar') { e.preventDefault(); e.stopPropagation(); skip(e); } }
  function onVis() { if (d.visibilityState && d.visibilityState !== 'visible') finish('hidden'); }
  function up() { if (holdUp) setTimeout(function () { holdUp = false; }, 60); }
  function onSize() { try { fit(); } catch (e) { fail(e); } }

  /* ------------------------------------------------------------------ play */
  function play(o) {
    try {
      if (st.state !== 'idle') return st.state === 'playing';
      var why = whyNot(o);
      if (why) { st.state = 'off'; st.why = why; return false; }
      given = o || null;
      var m = /[?&]filmat=(\d+(\.\d+)?)(&|$)/.exec(q()); HOLD = m ? Math.min(2.45, parseFloat(m[1])) : -1;
      if (!d.body) { d.addEventListener('DOMContentLoaded', function () { st.state = 'idle'; play(o); }); st.state = 'waiting'; return true; }
      t0 = now(); st.state = 'playing'; st.phase = 'space';
      ls('nqx.film.day', nyDay());   // counted when it starts: a reload in the middle never plays it twice
      el = d.createElement('div'); el.className = 'nqx-film'; el.setAttribute('aria-hidden', 'true');
      el.style.cssText = 'position:fixed;left:0;top:0;right:0;bottom:0;z-index:2147483002;background:#000;overflow:hidden;touch-action:none;-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent;contain:strict';
      cv = d.createElement('canvas'); cv.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;display:block'; el.appendChild(cv);
      c = cv.getContext('2d');
      if (!c) { el = null; finish('failed'); return false; }
      build(); fit();
      c.setTransform(DPR, 0, 0, DPR, 0, 0); c.fillStyle = '#000'; c.fillRect(0, 0, VW, VH);
      R.appendChild(el); R.classList.add('nqx-film-on');
      if (HOLD < 0) killT = setTimeout(function () { finish('deadline'); }, Math.round(LEN * 1000 + 1500));
      el.addEventListener('pointerdown', tap);   // a tap's click lands on the film itself, never on Command
      W.addEventListener('pointerup', up, true); W.addEventListener('pointercancel', up, true); W.addEventListener('resize', onSize);
      d.addEventListener('keydown', onKey, true); d.addEventListener('visibilitychange', onVis);
      if (d.visibilityState && d.visibilityState !== 'visible') { finish('hidden'); return false; }
      raf = W.requestAnimationFrame(frame);
      return true;
    } catch (e) { fail(e); return false; }
  }
  function boot(o) {   // frame's call: play if it should, and onDone(state) exactly once either way (at once, async, when it does not play)
    o = o || {};
    if (typeof o.onDone === 'function') onDone = o.onDone;
    var p = play(o);
    if (!p && onDone) setTimeout(done1, 0);
    return p;
  }
  /* ------------------------------------------------------------------ station stingers (frame calls them on a tab change)
   * Cheap by design (motion round 2: a first step cost 373 ms at 4x CPU when the canvas was re-allocated per stinger): the canvas, its
   * context and the light sprites are made ONCE in idle time after load, at 1 CSS px per pixel (soft light needs no more), and kept
   * (~1.3 MB on a 390 px phone); a step only clears and draws a few shapes. A step over 50 ms ends that stinger and turns them off for the
   * visit (st.stingSlow); html.x-lowpower / Low motion / reduced motion = none. */
  var SG = { el: null, c: null, raf: 0, n: 0, w: 0, h: 0, slow: 0 };
  function stingOff() {
    try { if (W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches) return true; } catch (e) { /* */ }
    try { var M = W.NQX.motion; if ((M && typeof M.low === 'function' && M.low()) || ls('nqx.motion') === 'low') return true; } catch (e) { /* */ }
    if (R.classList.contains('x-lowpower') || SG.slow >= 2) return true;
    return st.state === 'playing';
  }
  function stingPrep() {   // the one-time build (idle time): canvas + context + sprites + a first clear (allocates the bitmap off the tab change)
    try {
      if (!SPR.w) { SPR.v = sprite(VIOLET, LILAC); SPR.g = sprite(GOLD, [255, 244, 214]); SPR.m = sprite(MINT, [225, 255, 232]); SPR.w = sprite([255, 236, 190]); }
      if (!SG.el) {
        SG.el = d.createElement('canvas'); SG.el.className = 'nqx-sting'; SG.el.setAttribute('aria-hidden', 'true');
        SG.el.style.cssText = 'position:fixed;left:0;top:0;width:100%;height:100%;z-index:2147483001;pointer-events:none;display:block;visibility:hidden;contain:strict';
        R.appendChild(SG.el);
      }
      var vw = Math.max(1, W.innerWidth), vh = Math.max(1, W.innerHeight);
      if (vw !== SG.w || vh !== SG.h) { SG.el.width = SG.w = vw; SG.el.height = SG.h = vh; SG.c = null; }
      if (!SG.c) { SG.c = SG.el.getContext('2d'); if (SG.c) SG.c.clearRect(0, 0, vw, vh); }
      st.stingReady = !!SG.c;
      return !!SG.c;
    } catch (e) { return false; }
  }
  (function () {   // prepare after load, when the phone is idle (never during the opening's first frames)
    var idle = W.requestIdleCallback ? function (f) { W.requestIdleCallback(f, { timeout: 3000 }); } : function (f) { setTimeout(f, 600); };
    var go = function () { idle(function () { if (!stingOff() || st.state === 'playing') stingPrep(); }); };
    try { if (d.readyState === 'complete') go(); else W.addEventListener('load', go, { once: true }); } catch (e) { /* prepared on first use */ }
  }());
  function sting(kind, o) {   // -> its length in ms (0 = it does not play). kind: 'sweep' (default) | 'flare' | 'warp'; o: { x, y, dir: 1|-1, hold (tests) }
    try {
      if (stingOff()) return 0;
      o = o || {}; kind = kind === 'flare' || kind === 'warp' ? kind : 'sweep';
      var ms = kind === 'flare' ? 420 : kind === 'warp' ? 300 : 360;
      if (!stingPrep()) return 0;   // already made in idle time: this is only a size check
      var g = SG.c, vw = SG.w, vh = SG.h, s0 = now(), dir = o.dir === -1 ? -1 : 1, fx = o.x != null ? o.x : vw * 0.5, fy = o.y != null ? o.y : vh * 0.18, id = ++SG.n;
      W.cancelAnimationFrame(SG.raf);
      SG.el.style.visibility = 'visible';
      var end = function () { g.clearRect(0, 0, vw, vh); SG.el.style.visibility = 'hidden'; SG.raf = 0; };
      var step = function () {
        if (id !== SG.n) return;
        var a0 = now(), k = o.hold != null ? (a0 - s0 < 4000 ? +o.hold : 1) : (a0 - s0) / ms;   // o.hold: a capture holds one moment (<= 4 s)
        g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, vw, vh);
        if (k >= 1) { end(); return; }
        g.globalCompositeOperation = 'lighter';
        if (kind === 'sweep') {   // a diagonal band of light crosses the screen (the station's glass catching the light), a thin scan line after it
          var x = (dir > 0 ? -0.35 + 1.7 * ease(k) : 1.35 - 1.7 * ease(k)) * vw, a = Math.sin(k * Math.PI);
          var gr = g.createLinearGradient(x - 120, 0, x + 120, 0);
          gr.addColorStop(0, 'rgba(157,89,238,0)'); gr.addColorStop(0.4, rgba(VIOLET, 0.35 * a)); gr.addColorStop(0.5, rgba([255, 236, 190], 0.62 * a)); gr.addColorStop(0.6, rgba(GOLD, 0.32 * a)); gr.addColorStop(1, 'rgba(241,193,75,0)');
          g.save(); g.translate(x, vh / 2); g.transform(1, 0, -0.35, 1, 0, 0); g.translate(-x, -vh / 2); g.fillStyle = gr; g.fillRect(x - 120, -40, 240, vh + 80); g.restore();
          g.fillStyle = rgba(LILAC, 0.35 * a); g.fillRect(0, ease(k) * vh, vw, 1.5);
        } else if (kind === 'flare') {   // a lens flare from a light above the station: hot core, anamorphic streak, ghosts
          var b = Math.min(1, 1.3 * Math.sin(Math.min(1, k * 1.4) * Math.PI) * (1 - k * 0.3)), sz = 70 + 150 * b, dx = vw / 2 - fx, dy = vh / 2 - fy;
          g.globalAlpha = b; g.drawImage(SPR.w, fx - sz, fy - sz, sz * 2, sz * 2); g.drawImage(SPR.v, fx - vw, fy - 8, vw * 2, 16); g.drawImage(SPR.g, fx - vw * 0.7, fy - 2.5, vw * 1.4, 5);
          [[0.7, 22, 'v'], [1.3, 12, 'g'], [1.8, 34, 'm'], [2.2, 16, 'v']].forEach(function (h) { g.globalAlpha = b * 0.45; g.drawImage(SPR[h[2]], fx + dx * h[0] - h[1], fy + dy * h[0] - h[1], h[1] * 2, h[1] * 2); });
          g.globalAlpha = 1;
        } else {   // warp: speed lines rush out from the centre for a moment
          var cx = vw / 2, cy = vh / 2, ww = Math.sin(k * Math.PI);
          g.lineCap = 'round';
          for (var i = 0; i < 40; i++) {
            var an = i * 2.399, u = (k * 1.6 + (i * 0.618) % 1) % 1, r0 = 30 + u * Math.hypot(vw, vh) * 0.6;
            g.strokeStyle = rgba(i % 4 ? [190, 140, 255] : GOLD, 0.85 * ww * (1 - u * 0.6)); g.lineWidth = 1.2 + u * 3;
            g.beginPath(); g.moveTo(cx + Math.cos(an) * r0, cy + Math.sin(an) * r0); g.lineTo(cx + Math.cos(an) * (r0 + 40 + u * 120), cy + Math.sin(an) * (r0 + 40 + u * 120)); g.stroke();
          }
        }
        g.globalCompositeOperation = 'source-over';
        var cost = now() - a0; st.stingMax = Math.max(st.stingMax || 0, Math.round(cost));
        if (cost > 50) { SG.slow++; st.stingSlow = SG.slow; end(); return; }   // never a long frame: this one ends, two such = none this visit
        SG.raf = W.requestAnimationFrame(step);
      };
      SG.raf = W.requestAnimationFrame(step);
      st.stings = (st.stings || 0) + 1;
      return ms;
    } catch (e) { return 0; }
  }
  W.NQX.film = { play: play, boot: boot, sting: sting, skip: function () { skip(null); }, state: function () { return st.state; } };
  try { if (me && me.hasAttribute('data-auto')) play(); } catch (e) { /* never throws */ }
}());
