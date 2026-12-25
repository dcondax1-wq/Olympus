/* TRADING'S HERO (h-trading 2026-12-25): the film's black glass field, still there after the film, with NQ's real newest session as its ridge of
 * light. The camera, the pins and the light in the gaps are the film's own (tools/films/intros/hs_trading.py renders them without a path);
 * the ridge is drawn here from the page's own bars (nqline.js barsOf), pin by pin, through the same camera.
 *   gridOf(bars)        -> 78 columns { i, a, b, z0, z1 } : the session laid over the film's 78 pins, highest price farthest up the field
 *   project([x, y, z])  -> [px, py] on a 402-wide phone (scaleOf() lays it where the film's last frame was)
 *   readOf(bars, i)     -> { px, at, day, pts } : what the finger is on: price, time, points from the session's first price
 *   drawHero(m, file, now), wireRidge() : the page. Drag along the ridge (or arrow keys): the big number becomes that minute. Text only.
 * Moves: the glass (a muted loop) and, while the market trades, the newest pin breathes. The ridge is uncovered once per app open. */
import { etParts } from './home8.js?v=7';
import { barsOf, priceOf, wordsOf, marketOf, dayWord, clock } from './nqline.js?v=2';

const CAM = { p: [9.6, 135, -112], r: [0.99614396, 0, 0.08773378], u: [-0.06815698, 0.62967167, 0.77386576], f: [-0.05524348, -0.77686137, 0.62724363], focal: 804.8539, cx: 201, cy: 347 };   // hs_trading.py prints these
const IW = 402, IH = 620, COLS = 78, HALF = 0.468, GLASS = 0.66, RIDGE = 2.3, REACH = 25;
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
function ridge(grid, k) {
  const cv = canvas(IW * k, IH * k), c = cv.getContext('2d'); c.scale(k, k);
  const pins = [];
  for (const g of grid) for (let z = Math.floor(g.z0) + 0.5; z <= Math.floor(g.z1) + 0.51; z += 1) pins.push([g.x, z, g.i]);
  pins.sort((a, b) => b[1] - a[1]);
  for (const [x, z, i] of pins) {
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
function gaps(grid, img, k) {
  const L = 4, mw = Math.ceil(IW / L), mh = Math.ceil(IH / L), m = canvas(mw, mh), mc = m.getContext('2d'), d = mc.createImageData(mw, mh);
  for (let y = 0; y < mh; y += 1) for (let x = 0; x < mw; x += 1) {
    const [gx, gz] = ground((x + 0.5) * L, (y + 0.5) * L); let best = 1e9, line = null;
    for (const g of grid) { const dz = gz < g.z0 ? g.z0 - gz : gz > g.z1 ? gz - g.z1 : 0, q = (gx - g.x) ** 2 + dz * dz; if (q < best) best = q; if (Math.abs(gx - g.x) <= 0.5) line = g; }
    const r = Math.sqrt(best), e = Math.min(1, Math.max(0, (COLS / 2 + 1 - Math.abs(gx)) / 6)), under = line && gz < line.z0 ? Math.exp(-r / 34) * 0.46 * e : 0;
    d.data[(y * mw + x) * 4 + 3] = Math.round(255 * Math.min(1, 0.72 * Math.exp(-((r / 3.4) ** 2)) + 0.20 * Math.exp(-r / 9) + under));
  }
  mc.putImageData(d, 0, 0);
  const cv = canvas(IW * k, IH * k), c = cv.getContext('2d'); c.imageSmoothingQuality = 'high'; c.drawImage(m, 0, 0, mw * L * k, mh * L * k);
  if (img) { c.globalCompositeOperation = 'source-in'; c.drawImage(img, 0, 0, cv.width, cv.height); }
  return cv;
}

/* ------------------------------------------------------------------ the page */
const $ = (id) => document.getElementById(id);
const say = (e, s) => { if (e && e.textContent !== s) e.textContent = s; };
const fmt = (v, d) => v.toLocaleString('en-US', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
const S = { bars: [], grid: [], sig: '', lay: null, pick: null, open: false, img: null, view: null, born: null, words: null };
const HSK = () => window.HS || {};

function build() {
  if (S.grid.length < 2 || !S.img) return;
  const k = Math.min(3, window.devicePixelRatio || 1), R = ridge(S.grid, k);
  S.lay = { G: gaps(S.grid, S.img.naturalWidth ? S.img : null, k), R, b1: soft(R, 3), b2: soft(R, 5) };
}
/* one frame, in the box's own px: the lit gaps, the bloom, the ridge; past the finger the ridge steps back */
function draw(c, w, h, t) {
  const L = S.lay; if (!L) return;
  const { s, ox, oy } = scaleOf(w, h), W = IW * s, H = IH * s, now = performance.now();
  let k = 1; if (S.born != null) { if (HSK().held && HSK().held()) S.born = 0; else if (!S.born) S.born = now; k = Math.min(1, Math.max(0, (now - (S.born || now)) / 1300)); k = k * k * (3 - 2 * k); if (k >= 1) S.born = null; }
  const put = (im, a) => { c.globalAlpha = a; c.drawImage(im, ox, oy, W, H); };
  const pass = (x0, x1, a) => { if (x1 <= x0) return; c.save(); c.beginPath(); c.rect(x0, 0, x1 - x0, h); c.clip(); c.globalCompositeOperation = 'lighter'; put(L.G, a); put(L.b2, 0.85 * a); put(L.b1, 0.55 * a); c.globalCompositeOperation = 'source-over'; put(L.R, a); c.restore(); };
  const at = (g, z) => { const q = project([g.x, RIDGE, z]); return [ox + q[0] * s, oy + q[1] * s]; };
  const P = S.pick == null ? null : S.grid.find((g) => S.pick <= g.b) || S.grid[COLS - 1], cut = P ? at(P, P.z)[0] + 2 : w;
  pass(0, cut, 1); if (P) pass(cut, w, 0.32);
  const last = S.grid[COLS - 1], e = P || last, q = at(e, e.z);
  if (k < 1) {      // the uncovering: a soft edge with the film's light at its head
    const x = w * k, m = c.createLinearGradient(x - 90, 0, x, 0); m.addColorStop(0, '#000'); m.addColorStop(1, 'rgba(0,0,0,0)'); c.globalCompositeOperation = 'destination-in'; c.fillStyle = m; c.fillRect(0, 0, w, h);
    const p = S.grid.map((g) => at(g, g.z)).filter((v) => v[0] < x - 34).pop(); c.globalCompositeOperation = 'lighter';
    if (p) { const o = c.createRadialGradient(p[0], p[1], 0, p[0], p[1], 46); o.addColorStop(0, rgba(HOT, 0.95)); o.addColorStop(0.14, rgba(ICE, 0.42)); o.addColorStop(0.45, rgba(ICE, 0.09)); o.addColorStop(1, rgba(ICE, 0)); c.fillStyle = o; c.fillRect(p[0] - 46, p[1] - 46, 92, 92); }
    c.globalCompositeOperation = 'source-over'; return;
  }
  const beat = P ? 1 : S.open ? 0.72 + 0.28 * Math.sin(t * 2.1) : 0.5, r = P ? 34 : 26, g = c.createRadialGradient(q[0], q[1], 0, q[0], q[1], r);
  g.addColorStop(0, rgba(HOT, 0.9 * beat)); g.addColorStop(0.22, rgba(ICE, 0.42 * beat)); g.addColorStop(1, rgba(ICE, 0));
  c.save(); c.globalCompositeOperation = 'lighter'; c.fillStyle = g; c.fillRect(q[0] - r, q[1] - r, 2 * r, 2 * r); c.restore();
  if (P) { const l = c.createLinearGradient(0, q[1], 0, Math.min(h, q[1] + 150)); l.addColorStop(0, rgba(HOT, 0.8)); l.addColorStop(1, rgba(ICE, 0)); c.fillStyle = l; c.fillRect(q[0] - 0.75, q[1] + 6, 1.5, 144); }
}
function words() {
  const W = S.words; if (!W) return;
  const px = $('twPx'), k = $('twLast'), m = $('twMkt'), pts = $('twPts'); if (!px) return;
  if (S.pick != null && S.bars[S.pick]) { const r = readOf(S.bars, S.pick); say(k, `NQ, ${r.day.replace(',', '')}, ${r.at} ET`); say(px, fmt(r.px, 2)); say(pts, points(r.pts)); pts.dataset.dir = r.pts < 0 ? 'dn' : 'up'; say(m, `from ${readOf(S.bars, 0).at}`); return; }
  say(k, W.stamp ? `NQ, ${W.stamp.replace(/^(\w{3}),/, '$1')} ET` : 'NQ'); say(px, W.px == null ? 'No price yet' : fmt(W.px)); px.classList.toggle('is-none', W.px == null); say(pts, W.mv ? `${W.mv} that session.` : ''); pts.dataset.dir = W.dir || ''; say(m, S.bars.length > 1 ? W.main : W.main.replace(/\.?$/, '. No bars to draw yet.'));
}
export function drawHero(m, file, nowS) {
  const box = $('nqLine'); if (!box) return;
  const B = barsOf(m, file, nowS), w = wordsOf(m, file, nowS); S.words = { ...w, px: priceOf(m, file, nowS).px }; S.open = marketOf(nowS).open && B.live;
  const sig = [B.t, B.bars.length, B.last].join();
  if (B.bars.length > 1 && sig !== S.sig) {
    S.sig = sig; S.bars = B.bars; S.grid = gridOf(B.bars); if (S.pick != null) S.pick = Math.min(S.pick, B.bars.length - 1); build();
    const hi = Math.max(...B.bars.map((b) => num(b[2]) ?? b[1])), lo = Math.min(...B.bars.map((b) => num(b[3]) ?? b[1])), n = B.bars.length - 1;
    say($('nlA'), `${readOf(B.bars, 0).at}`); say($('nlHi'), `High ${fmt(hi)}`); say($('nlLo'), `Low ${fmt(lo)}`); say($('nlB'), clock(etParts(B.t).min));
    box.setAttribute('aria-valuemax', String(n)); aria(n); box.classList.remove('is-empty');
    if (HSK().once) HSK().once('ridge', () => { S.born = 0; });
    if (S.view) S.view.redraw();
  }
  words();
}
function aria(i) { const b = $('nqLine'), r = readOf(S.bars, i); b.setAttribute('aria-valuenow', String(i)); b.setAttribute('aria-valuetext', `${fmt(r.px, 2)}, ${r.day} ${r.at}, ${points(r.pts)}`); }
export function wireRidge() {
  const box = $('nqLine'), el = document.querySelector('.hs-view'); if (!box || !el || !HSK().view) return;
  S.view = HSK().view(el, { still: 'assets/hs-trading-base.webp', loop: 'assets/hs-trading-loop.mp4', draw });
  S.img = new Image(); S.img.decoding = 'async'; S.img.onload = S.img.onerror = () => { build(); S.view.redraw(); }; S.img.src = 'assets/hs-trading-gaps.webp';
  const pick = (i) => { if (i === S.pick) return; S.pick = i; words(); box.classList.toggle('is-read', i != null); if (i != null) aria(i); if (HSK().calm) S.view.redraw(); };
  const at = (ev) => {
    if (S.grid.length < 2) return; const r = box.getBoundingClientRect(), { s, ox } = scaleOf(r.width, el.clientHeight), x = (ev.clientX - r.left - ox) / s;
    const X = S.grid.map((g) => project([g.x, RIDGE, g.z])[0]), n = COLS - 1; let i = 0; while (i < n - 1 && X[i + 1] < x) i += 1;
    const f = Math.min(1, Math.max(0, (x - X[i]) / (X[i + 1] - X[i] || 1))); pick(Math.min(S.bars.length - 1, Math.max(0, Math.round(S.grid[i].b + f * (S.grid[i + 1].b - S.grid[i].b)))));
  };
  const end = () => pick(null);
  box.addEventListener('pointerdown', at); box.addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse' || ev.buttons || ev.pressure) at(ev); });
  for (const n of ['pointerup', 'pointercancel', 'pointerleave', 'blur']) box.addEventListener(n, end);
  box.addEventListener('keydown', (ev) => { const n = S.bars.length - 1, d = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -12, PageUp: 12 }[ev.key];
    if (n < 1 || (!d && !/^(Home|End|Escape)$/.test(ev.key))) return; ev.preventDefault(); pick(ev.key === 'Escape' ? null : ev.key === 'Home' ? 0 : ev.key === 'End' ? n : Math.max(0, Math.min(n, (S.pick ?? n) + d))); });
}
