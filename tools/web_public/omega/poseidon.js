// POSEIDON (omega/poseidon.html, 2026-12-08, BRAIN screens): the liquidity ocean. ES module, GET only, market data only, never trades.
// Sources (all published by the site): nq/of_strip.json (the newest recorded day's RTH 5-minute footprint: cells [low, buy lots, sell lots],
// absorption marks), nq/of_days.json (one row per recorded day: delta, volume, open, close, running delta), nq/of_room.json (the paper
// research verdicts), the PC's status post "ods" (the drive-stack test on the PC's own order-flow year). No file = "waiting for data".
import { boot, getJSON, esc, mode, fresh } from './kit.js';
import { pcPost, ageText, when, int, usd } from './cortex.js?v=1';

const $ = (id) => document.getElementById(id);
const C = { buy: [92, 232, 214], sell: [255, 122, 146], gold: [241, 193, 75], lit: [120, 200, 255] };
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
const sgn = (v) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(Math.round(v)).toLocaleString('en-US');
const pxf = (v) => (typeof v === 'number' && Number.isFinite(v) ? v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—');
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const dayW = (d) => (/^\d{4}-\d{2}-\d{2}$/.test(String(d)) ? MON[+d.slice(5, 7) - 1] + ' ' + (+d.slice(8, 10)) : String(d || ''));
const kf = (v) => (Math.abs(v) >= 10000 ? (v < 0 ? '−' : v > 0 ? '+' : '') + (Math.abs(v) / 1000).toFixed(1) + 'k' : sgn(v));
// US holiday sessions that close early or run thin (a calendar rule, not data): Thanksgiving = 4th Thursday of November
function holiday(d) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(d || '')); if (!m) return '';
  const y = +m[1], mo = +m[2], dd = +m[3];
  if (mo === 11) { const first = new Date(Date.UTC(y, 10, 1)).getUTCDay(), thu = 1 + ((4 - first + 7) % 7) + 21; if (dd === thu) return 'Thanksgiving'; if (dd === thu + 1) return 'the day after Thanksgiving'; }
  if (mo === 12 && dd === 24) return 'Christmas Eve';
  if (mo === 7 && dd === 3) return 'the eve of Independence Day';
  return '';
}
const wkd = (d) => { try { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' }); } catch (e) { return ''; } };

boot({ art: 'sq-poseidon', nav: 'intel', motes: 'blue', back: 'prometheus.html', backLabel: 'Brain', glows: [[50, 18, 200, 'c', 0], [16, 44, 110, 'c', 2.5], [84, 40, 110, 'c', 4.5]] });

let strip = null, days = null, room = null, lite = null, D = null, sel = -1, fpStart = 0;

// ------------------------------------------------------------------------------------------------ the day's numbers (pure)
function analyse(s) {
  const bars = s && Array.isArray(s.bars) ? s.bars.filter((b) => b && typeof b.t === 'string' && Number.isFinite(b.v)) : [];
  if (!bars.length) return null;
  const bucket = Number(s.bucket) || 2;
  let lo = Infinity, hi = -Infinity, vmax = 1, cvd = 0, dmax = 1;
  const prof = new Map(), cv = [];
  bars.forEach((b) => {
    lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); dmax = Math.max(dmax, Math.abs(b.d || 0));
    (b.cells || []).forEach((c) => { const v = (c[1] || 0) + (c[2] || 0); vmax = Math.max(vmax, v); const p = prof.get(c[0]) || [0, 0]; p[0] += c[1] || 0; p[1] += c[2] || 0; prof.set(c[0], p); });
    cvd += b.d || 0; cv.push(cvd);
  });
  const levels = [...prof.entries()].map(([p, a]) => ({ p, buy: a[0], sell: a[1], v: a[0] + a[1] })).sort((a, b) => a.p - b.p);
  const vol = levels.reduce((s2, x) => s2 + x.v, 0), poc = levels.reduce((m, x) => (x.v > m.v ? x : m), levels[0] || { v: 0 });
  // value area: 70% of the volume, grown from the POC one side at a time (the bigger neighbour first)
  let iLo = levels.indexOf(poc), iHi = iLo, acc = poc ? poc.v : 0;
  while (acc < vol * 0.7 && (iLo > 0 || iHi < levels.length - 1)) {
    const a = iLo > 0 ? levels[iLo - 1].v : -1, b = iHi < levels.length - 1 ? levels[iHi + 1].v : -1;
    if (b >= a) { iHi++; acc += b; } else { iLo--; acc += a; }
  }
  const lvmax = levels.reduce((m, x) => Math.max(m, x.v), 1);
  const d = bars.reduce((s2, b) => s2 + (b.d || 0), 0), v = bars.reduce((s2, b) => s2 + (b.v || 0), 0);
  const absN = bars.reduce((s2, b) => s2 + ((b.abs || []).length), 0);
  return { bars, bucket, lo, hi, vmax, dmax, cv, levels, lvmax, poc, val: levels[iLo] ? levels[iLo].p : null, vah: levels[iHi] ? levels[iHi].p + bucket : null, d, v, absN, day: String(s.day || ''), first: bars[0].t, last: bars[bars.length - 1].t };
}
export function describe(b) {
  if (!b) return '';
  const parts = [b.t + ' ET'];
  const ab = (b.abs || []).slice().sort((x, y) => Math.abs(y.dz || 0) - Math.abs(x.dz || 0))[0];
  if (ab) parts.push(`${ab.who} absorbed the ${ab.who === 'buyers' ? 'selling' : 'buying'} at ${pxf(ab.px)} (${int(ab.vz)} lots in the zone)`);
  else { const share = b.v ? Math.abs(b.d) / b.v : 0; parts.push(share < 0.08 ? 'two-sided, nobody in control' : `${b.d > 0 ? 'buyers' : 'sellers'} in control`); }
  parts.push(`delta ${sgn(b.d || 0)} of ${int(b.v)} lots`, `close ${pxf(b.c)}`);
  if (b.big) parts.push(`big prints ${sgn(b.big)}`);
  return parts.join(' · ');
}

// ------------------------------------------------------------------------------------------------ the ocean (canvas 2D)
const cv = $('ocean'), ctx = cv.getContext('2d');
let W = 0, H = 0, dpr = 1, geo = null, parts = [], stopLoop = null;
function tier() { const P = window.OlyPerf; try { if (P && P.tier) return typeof P.tier === 'function' ? P.tier() : P.tier; } catch (e) { /* none */ } return 'full'; }
const animate = () => tier() === 'full' && mode() !== 'terminal' && !(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
function fit() {
  const r = cv.getBoundingClientRect(); W = Math.max(1, r.width); H = Math.max(1, r.height);
  dpr = Math.min(2, window.devicePixelRatio || 1); cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (!D) return;
  const PR = 74, x0 = 6, x1 = W - PR - 10, y0 = 14, y1 = H - 58, dy0 = H - 46, dy1 = H - 8;
  const n = D.bars.length, colW = (x1 - x0) / n, pad = (D.hi - D.lo) * 0.04;
  const lo = D.lo - pad, hi = D.hi + pad, Y = (p) => y0 + (y1 - y0) * (1 - (p - lo) / (hi - lo));
  geo = { x0, x1, y0, y1, dy0, dy1, colW, X: (i) => x0 + (i + 0.5) * colW, Y, lo, hi, PR };
  // currents: particles in each bar, rising for net buying, sinking for net selling; how many follows the bar's volume
  parts = [];
  const vbar = D.bars.reduce((m, b) => Math.max(m, b.v || 0), 1);
  D.bars.forEach((b, i) => {
    const k = Math.max(1, Math.round(9 * (b.v || 0) / vbar)), share = b.v ? (b.d || 0) / b.v : 0;
    for (let j = 0; j < k; j++) parts.push({ i, u: Math.random(), sp: 0.18 + 1.6 * Math.min(0.5, Math.abs(share)), dir: share >= 0 ? 1 : -1, w: Math.random() });
  });
  paintBase();
}
// the still layer (water, pooled volume, price, absorption, profile, delta) is painted once per size / pick; each frame only adds the currents
let base = null;
function txt(c, t, x, y) { c.lineWidth = 3; c.strokeStyle = 'rgba(3,9,20,.85)'; c.strokeText(t, x, y); c.fillText(t, x, y); }
function paintBase() {
  if (!D || !geo) return;
  base = base || document.createElement('canvas'); base.width = cv.width; base.height = cv.height;
  const c = base.getContext('2d'); c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H);
  const g = geo, cellH = Math.max(1.5, (g.y1 - g.y0) * D.bucket / (g.hi - g.lo));
  const bg = c.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, 'rgba(10,40,70,.35)'); bg.addColorStop(1, 'rgba(4,10,24,.55)');
  c.fillStyle = bg; c.fillRect(0, 0, W, H);
  if (D.val != null && D.vah != null) { c.fillStyle = 'rgba(120,200,255,.06)'; c.fillRect(g.x0, g.Y(D.vah), g.x1 - g.x0 + g.PR + 4, g.Y(D.val) - g.Y(D.vah)); }
  // lit regions: every cell glows by its volume; its tint says who was the aggressor. A 1/6-size copy, smoothed up, is the glow of the pools.
  const cells = (cx, k, amp) => D.bars.forEach((b, i) => {
    const x = g.x0 + i * g.colW;
    (b.cells || []).forEach((q) => {
      const v = (q[1] || 0) + (q[2] || 0); if (!v) return;
      const a = Math.min(0.95, amp * (0.06 + 0.8 * Math.pow(v / D.vmax, 0.7))), m = (q[1] - q[2]) / v;
      cx.fillStyle = rgba(m > 0.15 ? C.buy : m < -0.15 ? C.sell : C.lit, (a * (sel < 0 || i === sel ? 1 : 0.85)).toFixed(3));
      cx.fillRect((x + 0.6) * k, g.Y(q[0] + D.bucket) * k, Math.max(1, g.colW - 1.2) * k, cellH * k);
    });
  });
  const gl = document.createElement('canvas'), k = 1 / 6; gl.width = Math.max(1, Math.round(W * k)); gl.height = Math.max(1, Math.round(H * k));
  const gc = gl.getContext('2d'); gc.globalCompositeOperation = 'lighter'; cells(gc, k, 1.15);
  c.globalCompositeOperation = 'lighter'; c.imageSmoothingEnabled = true; c.imageSmoothingQuality = 'high';
  c.globalAlpha = 0.9; c.drawImage(gl, 0, 0, W, H); c.globalAlpha = 1;
  cells(c, 1, 1);
  c.globalCompositeOperation = 'source-over';
  // the price path: faint wicks, a gold line through the closes
  c.strokeStyle = 'rgba(255,227,154,.22)'; c.lineWidth = 1;
  D.bars.forEach((b, i) => { c.beginPath(); c.moveTo(g.X(i), g.Y(b.h)); c.lineTo(g.X(i), g.Y(b.l)); c.stroke(); });
  c.beginPath(); D.bars.forEach((b, i) => { const y = g.Y(b.c); if (i) c.lineTo(g.X(i), y); else c.moveTo(g.X(i), y); });
  c.strokeStyle = rgba(C.gold, 0.92); c.lineWidth = 1.5; c.lineJoin = 'round'; c.shadowColor = 'rgba(241,193,75,.7)'; c.shadowBlur = 6; c.stroke(); c.shadowBlur = 0;
  // absorption: a small gold notch at the bar's extreme where the data marks it (the strongest of the day are larger)
  const dzMax = Math.max(1e-9, ...D.bars.flatMap((b) => (b.abs || []).map((x) => Math.abs(x.dz || 0))));
  D.bars.forEach((b, i) => (b.abs || []).forEach((x) => {
    const y = g.Y(x.px) + (x.side === 'high' ? -2.5 : 2.5), r = 1.6 + 2.2 * Math.abs(x.dz || 0) / dzMax;
    c.fillStyle = rgba(C.gold, 0.95); c.shadowColor = 'rgba(241,193,75,.9)'; c.shadowBlur = 5;
    c.beginPath(); c.moveTo(g.X(i), y - r); c.lineTo(g.X(i) + r, y); c.lineTo(g.X(i), y + r); c.lineTo(g.X(i) - r, y); c.closePath(); c.fill(); c.shadowBlur = 0;
  }));
  // the volume profile on the right: aqua/coral split, POC in gold
  const px0 = g.x1 + 8, pw = g.PR - 4;
  D.levels.forEach((l) => {
    const y = g.Y(l.p + D.bucket), h = Math.max(1, cellH - 0.6), len = pw * l.v / D.lvmax, bl = len * (l.buy / (l.v || 1));
    if (l === D.poc) { c.fillStyle = rgba(C.gold, 0.95); c.fillRect(px0, y, len, h); return; }
    c.fillStyle = rgba(C.buy, 0.55); c.fillRect(px0, y, bl, h);
    c.fillStyle = rgba(C.sell, 0.55); c.fillRect(px0 + bl, y, len - bl, h);
  });
  c.font = '600 10px -apple-system, system-ui, sans-serif'; c.textAlign = 'right'; c.fillStyle = 'rgba(255,227,154,.95)';
  if (D.poc) txt(c, 'POC ' + pxf(D.poc.p + D.bucket / 2), W - 6, Math.max(12, g.Y(D.poc.p + D.bucket) - 4));
  c.font = '500 10px -apple-system, system-ui, sans-serif'; c.textAlign = 'left'; c.fillStyle = 'rgba(200,214,230,.9)';
  txt(c, pxf(D.hi), g.x0 + 2, g.Y(D.hi) - 3); txt(c, pxf(D.lo), g.x0 + 2, g.Y(D.lo) - 4);
  // delta strip + cumulative delta
  const mid = (g.dy0 + g.dy1) / 2, hh = (g.dy1 - g.dy0) / 2;
  c.fillStyle = 'rgba(255,255,255,.08)'; c.fillRect(g.x0, mid, g.x1 - g.x0, 1);
  D.bars.forEach((b, i) => { const h = hh * Math.abs(b.d || 0) / D.dmax; c.fillStyle = rgba((b.d || 0) >= 0 ? C.buy : C.sell, sel < 0 || i === sel ? 0.95 : 0.7); c.fillRect(g.X(i) - g.colW * 0.32, (b.d || 0) >= 0 ? mid - h : mid, g.colW * 0.64, Math.max(1, h)); });
  const cmax = Math.max(1, ...D.cv.map(Math.abs));
  c.beginPath(); D.cv.forEach((q, i) => { const y = mid - hh * q / cmax; if (i) c.lineTo(g.X(i), y); else c.moveTo(g.X(i), y); });
  c.strokeStyle = 'rgba(244,241,248,.85)'; c.lineWidth = 1.2; c.stroke();
  c.fillStyle = 'rgba(164,175,190,.9)'; c.textAlign = 'left'; c.fillText('delta · cumulative', g.x0 + 2, g.dy0 - 3);
  c.textAlign = 'right'; c.fillText(D.first + '–' + D.last + ' ET', g.x1, g.dy0 - 3);
}
function draw(tm) {
  ctx.clearRect(0, 0, W, H);
  if (!D || !geo) return;
  if (base) { ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(base, 0, 0); ctx.restore(); }
  const g = geo, t = (tm || 0) / 1000, moving = animate();
  // the currents: rising in bars the buyers won, sinking where the sellers won; speed follows how one-sided the bar was
  ctx.globalCompositeOperation = 'lighter';
  parts.forEach((p) => {
    const b = D.bars[p.i], top = g.Y(b.h), bot = g.Y(b.l), span = Math.max(4, bot - top);
    const u = ((p.u + (moving ? t * p.sp * 0.22 : 0)) % 1 + 1) % 1, yy = p.dir > 0 ? bot - u * span : top + u * span;
    const x = g.X(p.i) + (p.w - 0.5) * g.colW * 0.5, fade = Math.sin(Math.PI * u);
    ctx.fillStyle = rgba(p.dir > 0 ? C.buy : C.sell, (0.9 * fade).toFixed(3));
    ctx.fillRect(x - 0.8, yy - (p.dir > 0 ? 3.2 : 0), 1.6, 3.2);
  });
  ctx.globalCompositeOperation = 'source-over';
  if (sel >= 0) { ctx.strokeStyle = 'rgba(233,248,255,.6)'; ctx.lineWidth = 1; ctx.strokeRect(g.x0 + sel * g.colW + 0.5, g.y0 - 4, g.colW - 1, g.dy1 - g.y0 + 4); }
}
function loop() {
  if (stopLoop || !animate() || !D) return;
  const P = window.OlyPerf;
  if (P && P.raf) stopLoop = P.raf((tm) => { if (!animate()) { stopLoop = null; return false; } draw(tm); return true; }, { el: cv, fps: 30 });
  else { let id = 0; const f = (tm) => { if (!animate()) { stopLoop = null; return; } draw(tm); id = requestAnimationFrame(f); }; id = requestAnimationFrame(f); stopLoop = () => cancelAnimationFrame(id); }
}
function pick(i) {
  if (!D) return;
  sel = Math.max(0, Math.min(D.bars.length - 1, i));
  $('slider').value = String(sel); $('info').textContent = describe(D.bars[sel]);
  fpStart = Math.max(0, Math.min(D.bars.length - FP_N, sel - Math.floor(FP_N / 2))); footprint();
  paintBase(); draw(performance.now());
}
cv.addEventListener('click', (e) => { if (!geo) return; const r = cv.getBoundingClientRect(), x = e.clientX - r.left; if (x > geo.x1 + 4) return; pick(Math.floor((x - geo.x0) / geo.colW)); });
$('slider').addEventListener('input', () => pick(+$('slider').value));

// ------------------------------------------------------------------------------------------------ Terminal: the professional footprint
const FP_N = 6;
function footprint() {
  const tb = $('fp');
  if (!D) { tb.innerHTML = '<tr><td class="pd-wait">Waiting for data: no footprint published.</td></tr>'; $('fpRange').textContent = '—'; return; }
  const bars = D.bars.slice(fpStart, fpStart + FP_N), hiP = Math.max(...bars.map((b) => b.h)), loP = Math.min(...bars.map((b) => b.l));
  const cells = []; for (let p = Math.floor(hiP / D.bucket) * D.bucket; p >= Math.floor(loP / D.bucket) * D.bucket - 1e-9; p -= D.bucket) cells.push(+p.toFixed(2));
  const vmax = Math.max(1, ...bars.flatMap((b) => (b.cells || []).map((c) => (c[1] || 0) + (c[2] || 0))));
  const head = '<thead><tr><th>Price</th>' + bars.map((b, j) => `<th class="${fpStart + j === sel ? 'on' : ''}">${esc(b.t)}</th>`).join('') + '</tr></thead>';
  const rows = cells.map((p) => '<tr><td class="px">' + pxf(p) + '</td>' + bars.map((b) => {
    const c = (b.cells || []).find((x) => Math.abs(x[0] - p) < 1e-6);
    if (!c) return '<td></td>';
    const buy = c[1] || 0, sell = c[2] || 0, v = buy + sell, busiest = (b.cells || []).every((x) => (x[1] || 0) + (x[2] || 0) <= v);
    const imb = buy >= 10 && buy >= 3 * sell ? ' ▲' : sell >= 10 && sell >= 3 * buy ? ' ▼' : '';
    const ab = (b.abs || []).some((a) => a.px >= p && a.px < p + D.bucket);
    const tint = buy > sell ? C.buy : sell > buy ? C.sell : C.lit;
    return `<td class="${busiest ? 'poc' : ''}${ab ? ' ab' : ''}" style="background:${rgba(tint, (0.06 + 0.5 * v / vmax).toFixed(3))}">${sell}×${buy}${imb}</td>`;
  }).join('') + '</tr>').join('');
  let run = fpStart ? D.cv[fpStart - 1] : 0;
  const foot = '<tfoot><tr><td>Delta</td>' + bars.map((b) => `<td class="${(b.d || 0) >= 0 ? 'up' : 'down'}">${sgn(b.d || 0)}</td>`).join('') + '</tr>'
    + '<tr><td>Volume</td>' + bars.map((b) => `<td>${int(b.v)}</td>`).join('') + '</tr>'
    + '<tr><td>Cum. delta</td>' + bars.map((b) => { run += b.d || 0; return `<td class="${run >= 0 ? 'up' : 'down'}">${sgn(run)}</td>`; }).join('') + '</tr></tfoot>';
  tb.innerHTML = head + '<tbody>' + rows + '</tbody>' + foot;
  $('fpRange').textContent = bars[0].t + '–' + bars[bars.length - 1].t + ' ET · ' + dayW(D.day);
  $('fpNote').textContent = (fpStart + 1) + '–' + (fpStart + bars.length) + ' of ' + D.bars.length + ' bars';
}
$('fpPrev').onclick = () => { if (!D) return; fpStart = Math.max(0, fpStart - FP_N); footprint(); };
$('fpNext').onclick = () => { if (!D) return; fpStart = Math.min(D.bars.length - FP_N, fpStart + FP_N); footprint(); };

// ------------------------------------------------------------------------------------------------ cumulative delta, volume profile, the tide
function cvdChart() {
  const s = $('cvd');
  if (!D) { s.innerHTML = '<text x="180" y="80" text-anchor="middle" class="pd-svgw">Waiting for data</text>'; return; }
  const n = D.cv.length, mx = Math.max(1, ...D.cv.map(Math.abs)), X = (i) => 34 + (i / Math.max(1, n - 1)) * 316, Y = (v) => 75 - 62 * v / mx;
  const line = D.cv.map((v, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1)).join('');
  const area = line + `L${X(n - 1).toFixed(1)} 75L${X(0).toFixed(1)} 75Z`;
  const last = D.cv[n - 1];
  s.innerHTML = `<defs><linearGradient id="pdA" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="rgb(${C.buy})" stop-opacity=".35"/><stop offset=".5" stop-color="rgb(${C.buy})" stop-opacity="0"/><stop offset=".5" stop-color="rgb(${C.sell})" stop-opacity="0"/><stop offset="1" stop-color="rgb(${C.sell})" stop-opacity=".35"/></linearGradient></defs>
    <line x1="34" x2="350" y1="75" y2="75" stroke="rgba(255,255,255,.18)"/><path d="${area}" fill="url(#pdA)"/><path d="${line}" fill="none" stroke="rgb(${C.gold})" stroke-width="1.8"/>
    <text x="30" y="${(Y(mx) + 4).toFixed(1)}" text-anchor="end" class="pd-ax">${kf(mx)}</text><text x="30" y="79" text-anchor="end" class="pd-ax">0</text><text x="30" y="${(Y(-mx) + 4).toFixed(1)}" text-anchor="end" class="pd-ax">${kf(-mx)}</text>
    <text x="34" y="146" class="pd-ax">${esc(D.first)}</text><text x="350" y="146" text-anchor="end" class="pd-ax">${esc(D.last)} ET</text>
    <circle cx="${X(n - 1).toFixed(1)}" cy="${Y(last).toFixed(1)}" r="3" fill="rgb(${C.gold})"/>`;
  $('cvdNote').textContent = 'ended ' + sgn(last) + ' lots · ' + dayW(D.day);
}
function profile() {
  const box = $('vp');
  if (!D) { box.innerHTML = '<p class="pd-wait">Waiting for data</p>'; return; }
  const rows = D.levels.slice().reverse(), inVA = (p) => D.val != null && p >= D.val && p < D.vah;
  box.innerHTML = `<div class="pd-vp-head"><span>POC <b>${pxf(D.poc.p)}–${pxf(D.poc.p + D.bucket)}</b></span><span>Value area <b>${pxf(D.val)}–${pxf(D.vah)}</b></span></div>`
    + '<div class="pd-vp-rows">' + rows.map((l) => `<div class="pd-vp-r${l === D.poc ? ' poc' : ''}${inVA(l.p) ? ' va' : ''}"><span class="p">${pxf(l.p)}</span><span class="bar"><i class="b" style="width:${(100 * l.buy / D.lvmax).toFixed(1)}%"></i><i class="s" style="width:${(100 * l.sell / D.lvmax).toFixed(1)}%"></i></span><span class="v">${int(l.v)}</span></div>`).join('') + '</div>';
  $('vpNote').textContent = int(D.v) + ' lots · ' + D.levels.length + ' cells of ' + D.bucket + ' pts';
}
let tideSel = -1;
function tide() {
  const s = $('tide'), rows = days && Array.isArray(days.days) ? days.days.filter((r) => Array.isArray(r) && r.length >= 6) : [];
  if (!rows.length) { s.innerHTML = '<text x="180" y="80" text-anchor="middle" class="pd-svgw">Waiting for data</text>'; $('tideNote').textContent = ''; return; }
  const n = rows.length, dm = Math.max(1, ...rows.map((r) => Math.abs(r[1]))), cm = Math.max(1, ...rows.map((r) => Math.abs(r[5]))), bw = 316 / n;
  const X = (i) => 34 + (i + 0.5) * bw, Y = (v) => 70 - 56 * v / dm, YC = (v) => 70 - 56 * v / cm;
  let h = `<line x1="34" x2="350" y1="70" y2="70" stroke="rgba(255,255,255,.18)"/>`;
  rows.forEach((r, i) => { const y = Y(r[1]); h += `<rect x="${(X(i) - bw * 0.36).toFixed(1)}" y="${Math.min(y, 70).toFixed(1)}" width="${(bw * 0.72).toFixed(1)}" height="${Math.max(0.8, Math.abs(70 - y)).toFixed(1)}" fill="rgb(${r[1] >= 0 ? C.buy : C.sell})" opacity="${i === tideSel ? 1 : 0.7}" data-i="${i}"/>`; });
  h += `<path d="${rows.map((r, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + YC(r[5]).toFixed(1)).join('')}" fill="none" stroke="rgb(${C.gold})" stroke-width="1.6"/>`;
  h += `<text x="30" y="18" text-anchor="end" class="pd-ax">${kf(dm)}</text><text x="30" y="74" text-anchor="end" class="pd-ax">0</text><text x="30" y="130" text-anchor="end" class="pd-ax">${kf(-dm)}</text>`;
  h += `<text x="34" y="152" class="pd-ax">${esc(dayW(rows[0][0]))}</text><text x="350" y="152" text-anchor="end" class="pd-ax">${esc(dayW(rows[n - 1][0]))}</text>`;
  h += `<rect x="34" y="0" width="316" height="140" fill="transparent" class="pd-hit"/>`;
  s.innerHTML = h;
  $('tideNote').textContent = n + ' days';
}
$('tide').addEventListener('click', (e) => {
  const rows = days && Array.isArray(days.days) ? days.days : []; if (!rows.length) return;
  const s = $('tide'), pt = s.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; const m = s.getScreenCTM(); if (!m) return;
  const p = pt.matrixTransform(m.inverse()), i = Math.max(0, Math.min(rows.length - 1, Math.floor((p.x - 34) / (316 / rows.length))));
  tideSel = i; tide(); const r = rows[i];
  $('tideInfo').textContent = `${wkd(r[0])} ${dayW(r[0])} · delta ${sgn(r[1])} of ${int(r[2])} lots · ${pxf(r[3])} → ${pxf(r[4])} · running total ${sgn(r[5])}`;
});

// ------------------------------------------------------------------------------------------------ coverage, research, honesty
function coverage() {
  const rows = days && Array.isArray(days.days) ? days.days : [];
  const vols = rows.map((r) => r[2]).filter((v) => typeof v === 'number').sort((a, b) => a - b), med = vols.length ? vols[Math.floor(vols.length / 2)] : null;
  if (D) {
    $('sDay').textContent = dayW(D.day); $('sDayI').textContent = wkd(D.day) + ' · ' + ageText(when(D.day)).replace(' ago', ' old');
    $('sDelta').textContent = sgn(D.d); $('sDelta').className = D.d >= 0 ? 'up' : 'down'; $('sDeltaI').textContent = int(D.v) + ' lots traded';
    $('oceanNote').textContent = dayW(D.day) + ' · ' + D.first + '–' + D.last + ' ET';
  } else { $('sDay').textContent = '—'; $('sDayI').textContent = 'waiting for data'; }
  if (rows.length) {
    $('sDays').textContent = String(rows.length); $('sDaysI').textContent = dayW(rows[0][0]) + ' – ' + dayW(rows[rows.length - 1][0]);
    $('notDays').textContent = 'the phone has ' + rows.length + ' harvested days (' + dayW(rows[0][0]) + ' to ' + dayW(rows[rows.length - 1][0]) + '); a missing day is missing, never filled in.';
  }
  const made = days && days.made ? Number(days.made) : null;
  // freshness: a recorded day is 'live' for 3 days (covers a weekend), the nightly harvest file for 36 h; older = marked old with its age
  fresh($('frDay'), D ? when(D.day) : null, 3 * 86400, 'Day');
  fresh($('frMade'), made, 36 * 3600, 'Harvest file');
  const bits = [];
  const hol = D ? holiday(D.day) : '';
  if (D) bits.push(`Last recorded day ${wkd(D.day)} ${dayW(D.day)}${hol ? ' (' + hol + ')' : ''}: ${D.bars.length} five-minute bars, ${D.first}–${D.last} ET${D.last < '15:55' ? (hol ? ' (the session ended early that day)' : ' (the recording stops there)') : ''}`);
  if (D && med) bits.push(`${int(D.v)} lots, ${Math.max(1, Math.round(100 * D.v / med))}% of the median harvested day (${int(med)})${D.v < med * 0.4 ? ': a thin day, read it with care' : ''}`);
  if (rows.length) bits.push(`${rows.length} days harvested`);
  if (made) bits.push('day file built ' + ageText(made));
  const rm = room && room.verdict && room.verdict.made ? when(room.verdict.made) : null;
  if (rm) bits.push('research verdict made ' + ageText(rm));
  const ods = lite && lite.ods;
  if (ods && ods.sd) bits.push(`the PC itself holds ${int(ods.sd)} days of order-flow summaries (to ${dayW(ods.l)}), not published here`);
  $('cov').textContent = bits.length ? bits.join(' · ') + '.' : 'Waiting for data: no order-flow file is published yet.';
}
function research() {
  const R = [];
  const v = room && room.verdict;
  if (v) {
    if (v.absorption) R.push(['Absorption (lane A)', v.absorption, `${v.days || '?'} real tick days · ${v.first || ''} to ${v.last || ''} · ${v.sides || ''}`]);
    const A = v.a, r2 = (x) => (x >= 0 ? '+' : '−') + Math.abs(Math.round(x * 100) / 100) + 'R';
    if (A && A.taken && A.skipped) R.push(['Absorbed vs not, same setups', `with absorption ${A.taken.n} trades: ${r2(A.taken.mean_R)} avg (${usd(A.taken.usd_1, true)}) · without ${A.skipped.n}: ${r2(A.skipped.mean_R)} avg (${usd(A.skipped.usd_1, true)})`, 'paper backtest on 1 micro, not money · p ' + A.p]);
    if (v.of1_lit) R.push(['Order flow on LIT entries', v.of1_lit, v.b && v.b.verdict ? v.b.verdict : '']);
  }
  const f = room && room.forward, lad = room && room.control && room.control.ladder;
  if (f && f.line) R.push(['Forward paper score', f.line, lad && lad.why ? 'ladder ' + (lad.step_name || '') + ': ' + (lad.status || '') + ' · ' + lad.why : 'needs ' + (f.need || 20) + ' paper trades before any verdict']);
  const c = room && room.control && room.control.v5_line;
  if (c) R.push(['Other order-flow ideas', c, Array.isArray(room.control.v5) ? room.control.v5.length + ' families scored' : '']);
  const ods = lite && lite.ods;
  if (ods && ods.n != null) R.push(['Drive-stack test (PC’s own year)', `${ods.v === 'P' ? 'PASS' : ods.v === 'F' ? 'FAIL' : 'weak, too few'} out of sample: ${int(ods.n)} trades, PF ${ods.pf}, net ${usd(ods.net, true)}, max drawdown ${usd(ods.dd)}`, `paper, 1 micro, costs in · ${int(ods.s)} sessions to ${dayW(ods.l)} · PC post ${ageText(Number(ods.t) || lite.t)}`]);
  $('research').innerHTML = R.length ? R.map((r) => `<div class="o-row"><div class="t"><div>${esc(r[0])}</div><small class="wrap">${esc(r[1])}</small>${r[2] ? `<small class="dim">${esc(r[2])}</small>` : ''}</div></div>`).join('')
    : '<div class="o-row"><div class="t"><div>Waiting for data</div><small>nq/of_room.json and the PC post are not here yet</small></div></div>';
}

// ------------------------------------------------------------------------------------------------ load
function renderAll() {
  D = analyse(strip);
  $('oceanEmpty').hidden = !!D; cv.hidden = !D;
  if (D) { $('slider').max = String(D.bars.length - 1); fit(); if (sel < 0) { let i = D.bars.length - 1, best = 0; D.bars.forEach((b, j) => (b.abs || []).forEach((x) => { if (Math.abs(x.dz || 0) > best) { best = Math.abs(x.dz || 0); i = j; } })); pick(i); } else draw(performance.now()); loop(); }
  footprint(); cvdChart(); profile(); tide(); coverage(); research();
}
renderAll();
Promise.all([getJSON('nq/of_strip.json'), getJSON('nq/of_days.json'), getJSON('nq/of_room.json'), pcPost()]).then(([s, d, r, l]) => { strip = s; days = d; room = r; lite = l; renderAll(); });
let rz = 0; window.addEventListener('resize', () => { cancelAnimationFrame(rz); rz = requestAnimationFrame(() => { fit(); draw(performance.now()); }); });
window.addEventListener('omega:mode', () => { if (stopLoop) { try { stopLoop(); } catch (e) { /* gone */ } stopLoop = null; } setTimeout(() => { fit(); draw(performance.now()); loop(); }, 30); });
