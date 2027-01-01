/* TRADING'S HERO (h-trading 2026-12-25): the film's black glass field, still there after the film, with NQ's real newest session as its ridge of
 * light. The camera, the pins and the light in the gaps are the film's own (tools/films/intros/hs_trading.py renders them without a path);
 * the ridge is drawn here from the page's own bars (nqline.js barsOf), pin by pin, through the same camera.
 *   gridOf(bars)        -> 78 columns { i, a, b, z0, z1 } : the session laid over the film's 78 pins, highest price farthest up the field
 *   project([x, y, z])  -> [px, py] on a 402-wide phone (scaleOf() lays it where the film's last frame was)
 *   readOf(bars, i)     -> { px, at, day, pts } : what the finger is on: price, time, points from the session's first price
 *   drawHero(m, file, now), wireRidge() : the page. Drag along the ridge (or arrow keys): the big number becomes that minute. Text only.
 * From 700 px up (iPad, laptop, PC) there is no phone film to match: geoOf(w, h) gives a level camera over a field as wide as the hero, and the
 *   glass, the ridge and the light in the gaps are drawn for exactly that size (floor()), again after a resize. Look of the page: trading-wide.css.
 * Moves: the glass (a muted loop), the living light on top (trading-life.js: only light, never the line) and, while the market trades, the newest
 *   pin breathes. The ridge is uncovered once per app open. */
import { etParts } from './home8.js?v=9';
import { mount } from './trading-life.js?v=1';
import { barsOf, priceOf, wordsOf, marketOf, dayWord, clock } from './nqline.js?v=7';

const PHONE = { p: [9.6, 135, -112], r: [0.99614396, 0, 0.08773378], u: [-0.06815698, 0.62967167, 0.77386576], f: [-0.05524348, -0.77686137, 0.62724363], focal: 804.8539, cx: 201, cy: 347 };   // hs_trading.py prints these
const HALF = 0.468, GLASS = 0.66, RIDGE = 2.3;
let CAM = PHONE, IW = 402, IH = 620, COLS = 78, REACH = 25, WIDE = false;
/** the wide hero, in CSS px: pins of about w/150, the ridge from 36 px to 36 px before the edges, in the lower part of the picture */
export function geoOf(w, h) {
  const pin = Math.min(13, Math.max(6.6, w / 150)), focal = pin * 175.33, top = Math.max(292, h * 0.5), low = h - 88, tall = (low - top) / pin / 0.777;
  return { cam: { p: [0, 135, -112], r: [1, 0, 0], u: [0, 0.6296, 0.7769], f: [0, -0.7769, 0.6296], focal, cx: w / 2, cy: (top + low) / 2 }, w, h, cols: Math.floor((w - 84) / pin / 1.05), reach: Math.max(8, tall / 2) };
}
function shape() {      // true when the picture must be drawn again for another width
  const el = document.querySelector('.hs-hero'), w = el ? Math.round(el.clientWidth) : 0, h = el ? Math.round(el.clientHeight) : 0, wide = window.innerWidth >= 700 && w >= 600;
  if (wide ? WIDE && w === IW && h === IH : !WIDE) return false;
  if (wide) { const g = geoOf(w, h); CAM = g.cam; IW = w; IH = h; COLS = g.cols; REACH = g.reach; } else { CAM = PHONE; IW = 402; IH = 620; COLS = 78; REACH = 25; }
  WIDE = wide; return true;
}
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export function project(P) { const d = [P[0] - CAM.p[0], P[1] - CAM.p[1], P[2] - CAM.p[2]], z = dot(d, CAM.f); return [CAM.cx + dot(d, CAM.r) / z * CAM.focal, CAM.cy - dot(d, CAM.u) / z * CAM.focal]; }
/** a point of the picture -> where it lies on the glass (world x, z) */
function ground(px, py) { const a = (px - CAM.cx) / CAM.focal, b = (CAM.cy - py) / CAM.focal, d = [0, 1, 2].map((k) => CAM.f[k] + CAM.r[k] * a + CAM.u[k] * b), t = (GLASS - CAM.p[1]) / d[1]; return [CAM.p[0] + d[0] * t, CAM.p[2] + d[2] * t]; }
/** where the film's whole last frame (402 x 874) lies in a w x h box (cover); our picture is its rows 90 to 710 */
export function scaleOf(w, h) { const s = Math.max(w / IW, h / 874); return { s, ox: (w - IW * s) / 2, oy: 90 * s }; }

export function gridOf(bars) {
  const n = bars.length; if (n < 2) return [];
  const c = bars.map((b) => b[1]), lo = Math.min(...c), hi = Math.max(...c), z = (v) => ((v - lo) / (hi - lo || 1) * 2 - 1) * REACH, out = [];
  let prev = z(c[0]);
  for (let i = 0; i < COLS; i += 1) {
    const a = Math.min(n - 1, Math.floor(i * n / COLS)), b = Math.max(a, Math.min(n - 1, Math.floor((i + 1) * n / COLS) - 1));
    const v = c.slice(a, b + 1).map(z), end = v[v.length - 1];
    out.push({ i, a, b, x: i + 0.5 - COLS / 2, z: end, z0: Math.min(prev, ...v), z1: Math.max(prev, ...v) }); prev = end;
  }
  return out;
}
export function readOf(bars, i) {
  const b = bars[i], e = etParts(b[0]), base = num(bars[0][4]) ?? bars[0][1];
  return { px: b[1], at: clock(e.min), day: dayWord(e.ymd), pts: b[1] - base };
}
export const points = (v) => `${v < 0 ? '−' : '+'}${Math.abs(v).toLocaleString('en-US', { maximumFractionDigits: 0 })} points`;

/* ------------------------------------------------------------------ the light */
const ICE = [74, 168, 246], HOT = [226, 244, 255];
const mix = (k) => ICE.map((v, j) => Math.round(v + (HOT[j] - v) * k));
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
const quad = (c, P) => { c.beginPath(); P.forEach((p, i) => { const q = project(p); if (i) c.lineTo(q[0], q[1]); else c.moveTo(q[0], q[1]); }); c.closePath(); };
/** the lit pins, back to front: the front face glows from its top edge, the top holds the light, its cut edge is brightest */
function* ridge(grid, k) {
  const cv = canvas(IW * k, IH * k), c = cv.getContext('2d'); c.scale(k, k);
  const pins = [];
  for (const g of grid) for (let z = Math.floor(g.z0) + 0.5; z <= Math.floor(g.z1) + 0.51; z += 1) pins.push([g.x, z, g.i]);
  pins.sort((a, b) => b[1] - a[1]);
  let n = 0;
  for (const [x, z, i] of pins) {
    if ((n += 1) % 12 === 0) yield;
    const fresh = Math.max(0, (i - (COLS - 15)) / 14), col = mix(0.12 + 0.88 * fresh * fresh), h = HALF, y = RIDGE;
    const t = project([x, y, z - h]), b = project([x, GLASS, z - h]), f = c.createLinearGradient(0, t[1], 0, b[1]);
    f.addColorStop(0, rgba(col, 0.78)); f.addColorStop(1, rgba(col, 0.16));
    quad(c, [[x - h, y, z - h], [x + h, y, z - h], [x + h, GLASS, z - h], [x - h, GLASS, z - h]]); c.fillStyle = '#020610'; c.fill(); c.fillStyle = f; c.fill();
    quad(c, [[x - h, y, z - h], [x + h, y, z - h], [x + h, y, z + h], [x - h, y, z + h]]); { const m = project([x, y, z]), l = c.createRadialGradient(m[0], m[1], 0, m[0], m[1], 2.4); l.addColorStop(0, rgba(mix(0.62 + 0.38 * fresh), 1)); l.addColorStop(1, rgba(col, 1)); c.fillStyle = l; } c.fill();
    c.strokeStyle = 'rgba(6,26,58,.55)'; c.lineWidth = 0.22; c.stroke();
  }
  return cv;
}
/** a soft copy (bloom) without ctx.filter, which older iPhones do not have: down in halves, then up */
function soft(src, step) { let a = src; for (let i = 0; i < step; i += 1) { const b = canvas(a.width / 2, a.height / 2), c = b.getContext('2d'); c.imageSmoothingQuality = 'high'; c.drawImage(a, 0, 0, b.width, b.height); a = b; } return a; }
/** light in the gaps of the glass round the ridge and under it (the film's own falloff), cut out of the all-lit picture */
function* gaps(grid, img, k) {
  const L = 4, mw = Math.ceil(IW / L), mh = Math.ceil(IH / L), m = canvas(mw, mh), mc = m.getContext('2d'), d = mc.createImageData(mw, mh);
  for (let y = 0; y < mh; y += 1) { yield; for (let x = 0; x < mw; x += 1) {
    const [gx, gz] = ground((x + 0.5) * L, (y + 0.5) * L); let best = 1e9, line = null;
    for (const g of grid) { const dz = gz < g.z0 ? g.z0 - gz : gz > g.z1 ? gz - g.z1 : 0, q = (gx - g.x) ** 2 + dz * dz; if (q < best) best = q; if (Math.abs(gx - g.x) <= 0.5) line = g; }
    const r = Math.sqrt(best), e = Math.min(1, Math.max(0, (COLS / 2 + 1 - Math.abs(gx)) / 6)), under = line && gz < line.z0 ? Math.exp(-r / 34) * 0.46 * e : 0;
    d.data[(y * mw + x) * 4 + 3] = Math.round(255 * Math.min(1, 0.72 * Math.exp(-((r / 3.4) ** 2)) + 0.20 * Math.exp(-r / 9) + under));
  } }
  mc.putImageData(d, 0, 0); yield;
  const cv = canvas(IW * k, IH * k), c = cv.getContext('2d'); c.imageSmoothingQuality = 'high'; c.drawImage(m, 0, 0, mw * L * k, mh * L * k);
  yield; if (img) { c.globalCompositeOperation = 'source-in'; c.drawImage(img, 0, 0, cv.width, cv.height); }
  return cv;
}

/** the wide field itself: every pin of black glass, its seams lit by the ridge near it and, softer, under it */
function* floor(grid, k) {
  const cv = canvas(IW * k, IH * k), c = cv.getContext('2d'); c.scale(k, k); c.fillStyle = '#000'; c.fillRect(0, 0, IW, IH);
  const zt = Math.ceil(ground(IW / 2, 0)[1]), zb = Math.floor(ground(IW / 2, IH)[1]) - 1, half = Math.ceil(ground(0, 0)[0] * -1) + 1, N = grid.length;
  for (let z = zt; z >= zb; z -= 1) {
    yield;
    for (let x = -half + (COLS % 2 ? 0 : 0.5); x <= half; x += 1) {
      const m = project([x, GLASS, z]); if (m[0] < -20 || m[0] > IW + 20) continue;
      const at0 = Math.round(x + COLS / 2 - 0.5); let best = 1e9;
      for (let i = Math.max(0, Math.min(N - 1, at0 - 14)); i <= Math.min(N - 1, Math.max(0, at0 + 14)); i += 1) { const g = grid[i], dz = z < g.z0 ? g.z0 - z : z > g.z1 ? z - g.z1 : 0, q = (x - g.x) ** 2 + dz * dz; if (q < best) best = q; }
      const r = Math.sqrt(best), g = grid[at0], under = g && z < g.z0 ? Math.exp(-r / 16) * 0.3 : 0, noise = Math.abs(Math.sin(x * 12.9898 + z * 78.233) * 43758.5453) % 1;
      const a = Math.min(1, 0.045 + 0.7 * Math.exp(-((r / 3.2) ** 2)) + 0.2 * Math.exp(-r / 8) + under), hf = 0.47;
      quad(c, [[x - hf, GLASS, z - hf], [x + hf, GLASS, z - hf], [x + hf, GLASS, z + hf], [x - hf, GLASS, z + hf]]);
      c.fillStyle = `rgba(${Math.round(4 + 10 * a)},${Math.round(8 + 26 * a)},${Math.round(16 + 58 * a)},${(0.55 + 0.4 * noise).toFixed(2)})`; c.fill();
      c.strokeStyle = rgba(ICE, (a * (0.75 + 0.25 * noise)).toFixed(3)); c.lineWidth = 0.7; c.stroke();
    }
  }
  return cv;
}

/* ------------------------------------------------------------------ the page */
const $ = (id) => document.getElementById(id);
const say = (e, s) => { if (e && e.textContent !== s) e.textContent = s; };
const fmt = (v, d) => v.toLocaleString('en-US', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
const S = { bars: [], grid: [], sig: '', pick: null, open: false, img: null, view: null, lit: null, dim: null, dot: null, X: [], enter: false, ready: false, busy: false, words: null, life: null };
const HSK = () => window.HS || {};

/* The picture is drawn ONCE per set of bars, on two canvases laid on the film's field (speed, 12-25: every layer every frame was 6 fps on a slow phone):
 *   .tr-lit  the finished ridge, bloom and lit gaps, with the light at its end;   .tr-dim  the same stepped back, shown past the finger.
 * After that nothing is drawn: the finger slides two windows and one small light (.tr-dot), the end's pulse is that light's opacity. */
const K = () => (WIDE ? Math.max(1, Math.min(2, window.devicePixelRatio || 1, Math.sqrt(6e6 / (IW * IH)))) : Math.min(3, window.devicePixelRatio || 1));
const at = (g, z) => project([g.x, RIDGE, z]);
const glow = (c, q, r, stops) => { const g = c.createRadialGradient(q[0], q[1], 0, q[0], q[1], r); stops.forEach(([p, col, a]) => g.addColorStop(p, rgba(col, a))); c.globalCompositeOperation = 'lighter'; c.fillStyle = g; c.fillRect(q[0] - r, q[1] - r, 2 * r, 2 * r); c.globalCompositeOperation = 'source-over'; };
const END = 0.5;      // the light at the ridge's end when the market is shut; open, .tr-dot breathes over it
function* mixed(cv, L, a, end) {
  const c = cv.getContext('2d'); c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, cv.width, cv.height); c.globalAlpha = a; c.globalCompositeOperation = 'lighter';
  c.drawImage(L.G, 0, 0, cv.width, cv.height); yield; c.globalAlpha = 0.85 * a; c.drawImage(L.b2, 0, 0, cv.width, cv.height); c.globalAlpha = 0.55 * a; c.drawImage(L.b1, 0, 0, cv.width, cv.height); yield;
  c.globalCompositeOperation = 'source-over'; c.globalAlpha = a; c.drawImage(L.R, 0, 0, cv.width, cv.height); c.globalAlpha = 1;
  if (end) { const k = cv.width / IW; c.setTransform(k, 0, 0, k, 0, 0); glow(c, end, 26, [[0, HOT, 0.9 * END], [0.22, ICE, 0.42 * END], [1, ICE, 0]]); c.setTransform(1, 0, 0, 1, 0, 0); }
}
/** runs a generator in slices of about 5 ms, one per frame, so a tap never waits for the picture; a newer run stops an older one */
let run = 0;
function sliced(gen, done) {
  const me = (run += 1), step = () => { if (me !== run) return; const t0 = performance.now(); let r; do { r = gen.next(); } while (!r.done && performance.now() - t0 < 5); if (r.done) done(r.value); else later(step); };
  later(step);
}
const later = (f) => { if (document.hidden) setTimeout(f, 60); else requestAnimationFrame(() => setTimeout(f, 0)); };
function build() {
  if (S.grid.length < 2 || !(S.img || WIDE) || !S.lit) return;
  const k = K(), grid = S.grid, img = S.img && S.img.width ? S.img : null, end = at(grid[COLS - 1], grid[COLS - 1].z);
  sliced((function* () {
    const R = yield* ridge(grid, k); yield; const b1 = soft(R, 3); yield; const b2 = soft(b1, 2); yield;
    const L = { G: WIDE ? yield* floor(grid, k) : yield* gaps(grid, img, k), R, b1, b2 }; yield;
    if (S.enter) cut(S.lit, 0); fit(S.lit, k); yield; yield* mixed(S.lit, L, 1, end); yield;
    fit(S.dim, k); yield* mixed(S.dim, L, 0.32, null);      // past the finger: the same picture, stepped back
  })(), () => { S.ready = true; S.X = grid.map((g) => at(g, g.z)); ends(); if (S.enter) { S.enter = false; free(uncover); } else { rest(); alive(); } });
}
/** the picture stands: the light on it starts to live */
function alive() { if (S.life) S.life.field({ at: project, ground, grid: S.grid, cols: COLS, w: IW, h: IH, glass: GLASS, top: RIDGE, half: HALF, k: K(), wide: WIDE, img: !WIDE && S.img && S.img.width ? S.img : null }); }
/** wide: the time labels stand under the ridge's own two ends */
function ends() { const a = document.querySelector('.tr-ax'); if (!a) return; a.style.left = WIDE ? `${Math.round(S.X[0][0] - 8)}px` : ''; a.style.right = WIDE ? `${Math.round(IW - S.X[COLS - 1][0] - 8)}px` : ''; }
function fit(cv, k) { const w = Math.round(IW * k), h = Math.round(IH * k); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } }
/** once no intro film covers the page */
function free(fn) {
  const held = () => document.hidden || (HSK().held && HSK().held()); if (!held()) { fn(); return; }
  const go = () => { if (held()) return; mo.disconnect(); document.removeEventListener('visibilitychange', go); fn(); }, mo = new MutationObserver(go);
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] }); document.addEventListener('visibilitychange', go);
}
/** the entrance, 1.3 s: the light runs along the ridge. The finished picture is uncovered by its window; only the soft edge, a narrow strip, is drawn */
function uncover() {
  const SOFT = WIDE ? Math.round(IW * 0.16) : 90, W = S.lit.width, H = S.lit.height, k = W / IW, sw = Math.round(SOFT * k), e = canvas(sw, H), c = e.getContext('2d'), me = run, t0 = performance.now(), fade = c.createLinearGradient(0, 0, sw, 0);
  fade.addColorStop(0, '#000'); fade.addColorStop(1, 'rgba(0,0,0,0)'); e.className = 'tr-edge'; if (WIDE) e.style.width = `${SOFT / IW * 100}%`; e.setAttribute('aria-hidden', 'true'); S.lit.parentNode.after(e); S.busy = true;
  const end = () => { e.remove(); S.busy = false; rest(); if (me === run) alive(); };
  const step = (now) => {
    if (me !== run) { end(); return; }
    let p = Math.min(1, Math.max(0, (now - t0) / 1300)); p = p * p * (3 - 2 * p); if (p >= 1) { end(); return; }
    const a = Math.round((p * (IW + SOFT) - SOFT) * k), x = p * (IW + SOFT);      // a: the strip's left edge, in the picture's own dots
    c.globalCompositeOperation = 'copy'; c.drawImage(S.lit, -a, 0); c.globalCompositeOperation = 'destination-in'; c.fillStyle = fade; c.fillRect(0, 0, sw, H);
    cut(S.lit, Math.max(0, a) / W * 100); e.style.transform = `translateX(${(a / sw * 100).toFixed(3)}%)`;
    light(S.X.filter((v) => v[0] < x - 34).pop(), 'head'); requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
/** the one small light: 'head' of the entrance, 'read' under the finger, 'live' breathing at the end while the market is open */
function light(q, mode) { const d = S.dot; if (!d) return; d.dataset.mode = q ? mode : ''; if (q) d.style.transform = `translate(${(q[0] / IW * 100).toFixed(3)}%, ${(q[1] / IH * 100).toFixed(3)}%)`; }
function rest() {
  if (!S.ready || S.busy) return;
  if (S.life) S.life.quiet(S.pick != null);
  const P = S.pick == null ? null : S.grid.findIndex((g) => S.pick <= g.b), i = P == null ? COLS - 1 : P < 0 ? COLS - 1 : P, q = S.X[i];
  if (P == null) { cut(S.lit, 100); cut(S.dim, 100); light(S.open ? q : null, 'live'); return; }
  const x = Math.min(100, Math.max(0, (q[0] + 2) / IW * 100)); cut(S.lit, x); cut(S.dim, x); light(q, 'read');
}
/** shows .tr-lit left of x % and .tr-dim right of it: the window slides one way, its picture the other. Only movement, so no phone redraws a pixel */
function cut(cv, x) { const d = cv === S.lit ? x - 100 : x; cv.parentNode.style.transform = `translateX(${d.toFixed(4)}%)`; cv.style.transform = `translateX(${(-d).toFixed(4)}%)`; cv.parentNode.style.visibility = Math.abs(d) >= 100 ? 'hidden' : ''; }
function words() {
  const W = S.words; if (!W) return;
  const px = $('twPx'), k = $('twLast'), m = $('twMkt'), pts = $('twPts'); if (!px) return;
  if (S.pick != null && S.bars[S.pick]) { const r = readOf(S.bars, S.pick); say(k, `NQ, ${r.day.replace(',', '')}, ${r.at} ET`); say(px, fmt(r.px, 2)); say(pts, points(r.pts)); pts.dataset.dir = r.pts < 0 ? 'dn' : 'up'; say(m, `from ${readOf(S.bars, 0).at}`); return; }
  say(k, W.stamp ? `NQ, ${W.stamp.replace(/^(\w{3}),/, '$1')} ET` : 'NQ'); say(px, W.px != null ? fmt(W.px) : W.wait ? '\u2014' : 'No price yet'); px.classList.toggle('is-none', W.px == null && !W.wait); say(pts, W.mv ? `${W.mv} that session.` : ''); pts.dataset.dir = W.dir || ''; say(m, S.bars.length > 1 ? W.main : W.main.replace(/\.?$/, '. No bars to draw yet.'));
}
export function drawHero(m, file, nowS) {
  const box = $('nqLine'); if (!box) return;
  const B = barsOf(m, file, nowS), w = wordsOf(m, file, nowS); S.words = { ...w, px: priceOf(m, file, nowS).px, wait: !m && !file }; S.open = marketOf(nowS).open && B.live;
  const sig = [B.t, B.bars.length, B.last].join();
  if (B.bars.length > 1 && sig !== S.sig) {
    S.sig = sig; S.bars = B.bars; S.grid = gridOf(B.bars); if (S.pick != null) S.pick = Math.min(S.pick, B.bars.length - 1); if (HSK().once) HSK().once('ridge', () => { S.enter = true; }); build();
    const hi = Math.max(...B.bars.map((b) => num(b[2]) ?? b[1])), lo = Math.min(...B.bars.map((b) => num(b[3]) ?? b[1])), n = B.bars.length - 1;
    say($('nlHi'), `High ${fmt(hi)}`); say($('nlLo'), `Low ${fmt(lo)}`);
    box.setAttribute('aria-valuemax', String(n)); aria(n); box.classList.remove('is-empty');
  }
  if (B.bars.length > 1) { const d = (i) => (w.mv ? '' : readOf(B.bars, i).day.slice(0, 3) + ' '), z = B.bars.length - 1; say($('nlA'), d(0) + readOf(B.bars, 0).at); say($('nlB'), d(z) + clock(etParts(B.t).min)); }   // an older night names its day
  words(); rest();
}
function aria(i) { const b = $('nqLine'), r = readOf(S.bars, i); b.setAttribute('aria-valuenow', String(i)); b.setAttribute('aria-valuetext', `${fmt(r.px, 2)}, ${r.day} ${r.at}, ${points(r.pts)}`); }
export function wireRidge() {
  const box = $('nqLine'), el = document.querySelector('.hs-view'); if (!box || !el || !HSK().view) return;
  shape();
  const film = () => { if (S.view || WIDE) return; S.view = HSK().view(el, { still: 'assets/hs-trading-base.webp', loop: 'assets/hs-trading-loop.mp4' }); if (S.dot) el.append(S.dim.parentNode, S.lit.parentNode, S.dot); };      // the film's glass: the phone's alone
  film(); const cal = document.querySelector('.tr-calfold'); if (cal && WIDE) cal.open = true;
  S.dim = canvas(1, 1); S.lit = canvas(1, 1); S.dot = document.createElement('i'); S.dim.className = 'tr-dim'; S.lit.className = 'tr-lit'; S.dot.className = 'tr-dot'; S.dot.appendChild(document.createElement('i'));
  for (const e of [S.dim, S.lit, S.dot]) { let o = e; if (e !== S.dot) { o = document.createElement('div'); o.className = 'tr-win'; o.appendChild(e); cut(e, 100); } o.setAttribute('aria-hidden', 'true'); el.appendChild(o); }
  S.life = mount(el);
  const src = 'assets/hs-trading-gaps.webp', ok = (b) => { S.img = b; build(); }, plain = () => { const im = new Image(); im.decoding = 'async'; im.onload = im.onerror = () => ok(im); im.src = src; };
  const load = () => { if (S.img || WIDE) return; if (window.createImageBitmap) fetch(src).then((r) => (r.ok ? r.blob() : Promise.reject(r.status))).then((b) => createImageBitmap(b)).then(ok).catch(plain); else plain(); };      // decoded off the main thread
  load(); let again = 0;
  window.addEventListener('resize', () => { clearTimeout(again); again = setTimeout(() => { if (!shape()) return; film(); load(); if (S.bars.length > 1) { S.grid = gridOf(S.bars); S.ready = false; build(); } }, 160); }, { passive: true });
  const pick = (i) => { if (i === S.pick) return; S.pick = i; words(); box.classList.toggle('is-read', i != null); if (i != null) aria(i); rest(); };
  const find = (ev) => {
    if (S.grid.length < 2) return; const r = box.getBoundingClientRect(), { s, ox } = WIDE ? { s: r.width / IW, ox: 0 } : scaleOf(r.width, el.clientHeight), x = (ev.clientX - r.left - ox) / s;
    const X = S.grid.map((g) => project([g.x, RIDGE, g.z])[0]), n = COLS - 1; let i = 0; while (i < n - 1 && X[i + 1] < x) i += 1;
    const f = Math.min(1, Math.max(0, (x - X[i]) / (X[i + 1] - X[i] || 1))); pick(Math.min(S.bars.length - 1, Math.max(0, Math.round(S.grid[i].b + f * (S.grid[i + 1].b - S.grid[i].b)))));
  };
  const end = () => pick(null);
  box.addEventListener('pointerdown', find); box.addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse' || ev.buttons || ev.pressure) find(ev); });
  for (const n of ['pointerup', 'pointercancel', 'pointerleave', 'blur']) box.addEventListener(n, end);
  box.addEventListener('keydown', (ev) => { const n = S.bars.length - 1, d = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -12, PageUp: 12 }[ev.key];
    if (n < 1 || (!d && !/^(Home|End|Escape)$/.test(ev.key))) return; ev.preventDefault(); pick(ev.key === 'Escape' ? null : ev.key === 'Home' ? 0 : ev.key === 'End' ? n : Math.max(0, Math.min(n, (S.pick ?? n) + d))); });
}
