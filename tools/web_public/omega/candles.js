// OMEGA candles (night-omega-trade 2026-12-08): a lean canvas candlestick chart for Titan. No library, no network, draws only what it is given.
//   const c = candles(canvas, { onCross })   c.set({ bars, tf, quote, lines, now, staleS, label })   c.reset()   c.destroy()
//   bars  [[t, o, h, l, c]] oldest first (t = bar open, unix s)        quote {px, t, label} = a price NEWER than the last bar (never joined to it)
//   lines [{price, kind: 'entry'|'stop'|'target', title}] only for a real open position
// What it shows: candles (gold up, violet down), session bands + boundaries (Asia / London / New York, ET, DST-correct via nqbars.sessionOf),
// time gaps inside the bars (the daily halt, a weekend) as a dotted divider, a grey hatched "no bars" zone after a stale last bar with its age,
// the quote as a hollow marker at the right edge (a gap marker, no line), right-side price labels that never overlap (pushed apart, with a
// leader to the true price), crosshair (tap / hover) with an OHLC readout, drag to pan, pinch / wheel to zoom, double-tap to reset.
import { B } from './tradedata.js';

const C = {
  up: '#F1C14B', upBody: 'rgba(241,193,75,.92)', down: '#7a7d80', downBody: 'rgba(122,125,128,.9)', grid: 'rgba(239,242,245,.055)', axis: 'rgba(239,242,245,.42)',
  text: '#eff2f5', text2: '#9b9ea1', gold: '#F1C14B', mint: '#77DB89', red: '#F26A79', violet: '#abaeb1', stale: 'rgba(155,158,161,.10)', hatch: 'rgba(155,158,161,.16)',
  band: { asia: 'rgba(122,125,128,.075)', london: 'rgba(80,220,255,.045)', ny: 'rgba(241,193,75,.05)' }, bandLine: 'rgba(241,193,75,.30)',
};
const SNAME = { asia: 'ASIA', london: 'LONDON', ny: 'NEW YORK' };
const px = (v) => (typeof v === 'number' && Number.isFinite(v) ? v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '-');
function niceStep(raw) { const p = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / p; return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * p; }
function hmOf(t) { const p = B.et(t); return p ? p.hm : ''; }
function dayOf(t) { const p = B.et(t); return p ? ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][p.wd] : ''; }

/** push labels apart: items [{y, h}] -> sets .ly (the drawn y), never overlapping, inside [top, bottom] */
export function declutter(items, top, bottom, gap) {
  const L = items.slice().sort((a, b) => a.y - b.y), g = gap || 2;
  for (const it of L) it.ly = Math.max(top + it.h / 2, Math.min(bottom - it.h / 2, it.y));
  for (let i = 1; i < L.length; i++) { const p = L[i - 1], c = L[i], min = p.ly + p.h / 2 + g + c.h / 2; if (c.ly < min) c.ly = min; }
  for (let i = L.length - 1; i >= 0; i--) {
    const c = L[i], max = i === L.length - 1 ? bottom - c.h / 2 : L[i + 1].ly - L[i + 1].h / 2 - g - c.h / 2;
    if (c.ly > max) c.ly = max;
  }
  return L;
}

export function candles(canvas, opts) {
  const O = opts || {}, ctx = canvas.getContext('2d');
  if (!ctx) return null;
  const S = { bars: [], tf: 300, quote: null, lines: [], now: Date.now() / 1000, staleS: 20 * 60, from: 0, n: 78, cross: null, W: 0, H: 0, dpr: 1, dirty: false, alive: true };
  const AX = 66, TOP = 20, BOT = 20;
  const plotW = () => S.W - AX, plotH = () => S.H - TOP - BOT;
  const pad = () => Math.max(S.quote ? 6 : 3, Math.round(S.n * (S.quote ? 0.3 : 0.14)));
  const bw = () => plotW() / (S.n + pad());
  const xOf = (i) => (i - S.from + 0.5) * bw();
  const iOf = (x) => Math.floor(x / bw() + S.from);
  let yMin = 0, yMax = 1;
  const yOf = (p) => TOP + (1 - (p - yMin) / (yMax - yMin || 1)) * plotH();
  const pOf = (y) => yMin + (1 - (y - TOP) / plotH()) * (yMax - yMin);

  function fit() {
    const r = canvas.getBoundingClientRect(), dpr = Math.min(2.5, window.devicePixelRatio || 1);
    S.W = Math.max(200, Math.round(r.width)); S.H = Math.max(160, Math.round(r.height)); S.dpr = dpr;
    canvas.width = Math.round(S.W * dpr); canvas.height = Math.round(S.H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
  }
  function clampView() {
    const len = S.bars.length;
    S.n = Math.max(12, Math.min(Math.max(12, len + 4), S.n));
    S.from = Math.max(-Math.round(S.n * 0.3), Math.min(len - 4, S.from));
  }
  function reset() {
    const len = S.bars.length, want = S.tf >= 3600 ? 36 : S.tf >= 900 ? 48 : 60;
    S.n = Math.min(Math.max(12, len), want); S.from = Math.max(0, len - S.n); S.cross = null; request();
  }
  function request() { if (S.dirty || !S.alive) return; S.dirty = true; requestAnimationFrame(() => { S.dirty = false; draw(); }); }

  function draw() {
    const W = S.W, H = S.H, len = S.bars.length;
    ctx.clearRect(0, 0, W, H);
    if (!len) { ctx.fillStyle = C.text2; ctx.font = '13px -apple-system, system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.fillText('waiting for bars', W / 2, H / 2); return; }
    const i0 = Math.max(0, Math.floor(S.from)), i1 = Math.min(len - 1, Math.ceil(S.from + S.n));
    // y range: the visible bars + a position's lines + the quote (so they stay on screen)
    let lo = Infinity, hi = -Infinity;
    for (let i = i0; i <= i1; i++) { const b = S.bars[i]; if (b[3] < lo) lo = b[3]; if (b[2] > hi) hi = b[2]; }
    for (const l of S.lines) { if (l.price < lo) lo = l.price; if (l.price > hi) hi = l.price; }
    if (S.quote && S.from + S.n >= len - 1) { lo = Math.min(lo, S.quote.px); hi = Math.max(hi, S.quote.px); }
    if (!Number.isFinite(lo)) { lo = S.bars[len - 1][3]; hi = S.bars[len - 1][2]; }
    const span = Math.max(hi - lo, 2), m = span * 0.08; yMin = lo - m; yMax = hi + m;
    const pw = plotW(), b0 = bw();
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, pw, H); ctx.clip();
    // session bands + boundaries
    let runK = null, runX = null;
    const flush = (endX) => {
      if (runK && C.band[runK]) { ctx.fillStyle = C.band[runK]; ctx.fillRect(runX, TOP, endX - runX, plotH()); }
      if (runK && endX - runX > 44) { ctx.fillStyle = 'rgba(241,193,75,.72)'; ctx.font = '600 9.5px -apple-system, system-ui, sans-serif'; ctx.textAlign = 'left'; ctx.fillText(SNAME[runK] || '', Math.max(runX, 0) + 5, TOP - 6); }
    };
    for (let i = i0; i <= i1; i++) {
      const t = S.bars[i][0], k = B.sessionOf(t) || 'closed', x = xOf(i) - b0 / 2;
      const gapped = i > 0 && t - S.bars[i - 1][0] > S.tf * 3;
      if (k !== runK || gapped) {
        flush(x);
        if (i > i0 || i === 0) {
          ctx.strokeStyle = gapped ? 'rgba(239,242,245,.28)' : C.bandLine; ctx.setLineDash(gapped ? [1, 3] : [3, 4]); ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, TOP); ctx.lineTo(Math.round(x) + 0.5, TOP + plotH()); ctx.stroke(); ctx.setLineDash([]);
          if (gapped && i > i0) { ctx.fillStyle = C.text2; ctx.font = '9px -apple-system, system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.fillText('gap', x, TOP + plotH() - 4); }
        }
        runK = k; runX = x;
      }
    }
    flush(xOf(i1) + b0 / 2);
    // grid + tick values (kept for the axis pass)
    const step = niceStep((yMax - yMin) / 5), ticks = [];
    ctx.strokeStyle = C.grid; ctx.lineWidth = 1;
    for (let p = Math.ceil(yMin / step) * step; p <= yMax; p += step) { const y = Math.round(yOf(p)) + 0.5; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(pw, y); ctx.stroke(); ticks.push({ p, y }); }
    // the "no bars" zone after a stale last bar (grey, hatched) + the gap marker
    const lastEnd = S.bars[len - 1][0] + S.tf, age = S.now - lastEnd, stale = age > S.staleS;
    const xl = xOf(len - 1) + b0 / 2;
    if (xl < pw && (stale || S.quote)) {
      ctx.fillStyle = C.stale; ctx.fillRect(xl, TOP, pw - xl, plotH());
      ctx.strokeStyle = C.hatch; ctx.lineWidth = 1; ctx.beginPath();
      for (let x = xl - plotH(); x < pw; x += 7) { ctx.moveTo(x, TOP + plotH()); ctx.lineTo(x + plotH(), TOP); }
      ctx.save(); ctx.beginPath(); ctx.rect(xl, TOP, pw - xl, plotH()); ctx.clip(); ctx.stroke(); ctx.restore();
      ctx.strokeStyle = 'rgba(239,242,245,.45)'; ctx.setLineDash([2, 3]); ctx.beginPath(); ctx.moveTo(Math.round(xl) + 0.5, TOP); ctx.lineTo(Math.round(xl) + 0.5, TOP + plotH()); ctx.stroke(); ctx.setLineDash([]);
      if (pw - xl >= 14) {   // the zone names itself: no bars here
        ctx.save(); ctx.translate(Math.round(xl + 5), TOP + plotH() - 6); ctx.rotate(-Math.PI / 2);
        ctx.fillStyle = 'rgba(209,212,215,.62)'; ctx.font = '600 8.5px -apple-system, system-ui, sans-serif'; ctx.textAlign = 'left'; ctx.fillText('NO BARS', 0, 3); ctx.restore();
      }
    }
    // candles
    const cw = Math.max(1, Math.min(14, b0 * 0.64));
    for (let i = i0; i <= i1; i++) {
      const [, o, h, l, c] = S.bars[i], x = Math.round(xOf(i)) + 0.5, up = c >= o;
      ctx.strokeStyle = up ? C.up : C.down; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, yOf(h)); ctx.lineTo(x, yOf(l)); ctx.stroke();
      const yo = yOf(o), yc = yOf(c), top = Math.min(yo, yc), hh = Math.max(1, Math.abs(yc - yo));
      ctx.fillStyle = up ? C.upBody : C.downBody; ctx.fillRect(x - cw / 2, top, cw, hh);
    }
    // a real position's lines
    for (const l of S.lines) {
      const y = Math.round(yOf(l.price)) + 0.5, col = l.kind === 'stop' ? C.red : l.kind === 'target' ? C.mint : C.text;
      ctx.strokeStyle = col; ctx.globalAlpha = 0.85; ctx.setLineDash(l.kind === 'entry' ? [5, 4] : []); ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(pw, y); ctx.stroke(); ctx.setLineDash([]); ctx.globalAlpha = 1;
    }
    // the quote: a hollow diamond at the right edge (no line back to the bars)
    if (S.quote) {
      const y = yOf(S.quote.px), x = xl < pw - 24 ? Math.round(xl + 12) : pw - 9;
      ctx.strokeStyle = 'rgba(241,193,75,.45)'; ctx.setLineDash([1, 3]); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x + 6, Math.round(y) + 0.5); ctx.lineTo(pw, Math.round(y) + 0.5); ctx.stroke(); ctx.setLineDash([]);
      ctx.strokeStyle = C.gold; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(x, y - 5); ctx.lineTo(x + 5, y); ctx.lineTo(x, y + 5); ctx.lineTo(x - 5, y); ctx.closePath(); ctx.stroke();
      ctx.fillStyle = 'rgba(241,193,75,.18)'; ctx.fill();
    }
    // crosshair lines
    if (S.cross) {
      const ci = Math.max(i0, Math.min(i1, S.cross.i)), x = Math.round(xOf(ci)) + 0.5, y = Math.round(Math.max(TOP, Math.min(TOP + plotH(), S.cross.y))) + 0.5;
      ctx.strokeStyle = 'rgba(239,242,245,.5)'; ctx.setLineDash([3, 3]); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, TOP); ctx.lineTo(x, TOP + plotH()); ctx.moveTo(0, y); ctx.lineTo(pw, y); ctx.stroke(); ctx.setLineDash([]);
    }
    ctx.restore();
    // ---- the right axis: specials never overlap; plain ticks hide where a special sits
    const LH = 17, specials = [];
    const last = S.bars[len - 1];
    specials.push({ y: yOf(last[4]), h: LH, text: px(last[4]), tag: stale ? 'LAST BAR' : 'LAST', fg: '#0d1013', bg: last[4] >= last[1] ? C.up : C.down });
    if (S.quote) specials.push({ y: yOf(S.quote.px), h: LH, text: px(S.quote.px), tag: S.quote.tag || 'QUOTE', fg: C.gold, bg: '#14171a', ring: C.gold });
    for (const l of S.lines) specials.push({ y: yOf(l.price), h: LH, text: px(l.price), tag: (l.title || l.kind).toUpperCase().slice(0, 12), fg: '#0d1013', bg: l.kind === 'stop' ? C.red : l.kind === 'target' ? C.mint : '#e2e5e8' });
    if (S.cross) specials.push({ y: Math.max(TOP, Math.min(TOP + plotH(), S.cross.y)), h: LH, text: px(pOf(S.cross.y)), tag: '', fg: C.text, bg: '#232629', cross: true });
    const placed = declutter(specials.filter((s) => !s.cross), TOP + 1, TOP + plotH() - 1, 2);
    ctx.font = '10.5px -apple-system, system-ui, sans-serif'; ctx.textAlign = 'left'; ctx.fillStyle = C.axis;
    for (const t of ticks) if (!placed.some((s) => Math.abs(s.ly - t.y) < LH * 0.9) && t.y > TOP + 6 && t.y < TOP + plotH() - 4) ctx.fillText(px(t.p), pw + 6, t.y + 3.5);
    const crossL = specials.find((s) => s.cross);
    for (const s of placed.concat(crossL ? [{ ...crossL, ly: crossL.y }] : [])) {
      const bx = pw + 2, by = Math.round(s.ly - s.h / 2);
      if (Math.abs(s.ly - s.y) > 1.5) { ctx.strokeStyle = s.ring || s.bg; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(pw - 4, s.y); ctx.lineTo(bx, s.ly); ctx.stroke(); }
      ctx.fillStyle = s.bg; roundRect(bx, by, AX - 4, s.h, 4); ctx.fill();
      if (s.ring) { ctx.strokeStyle = s.ring; ctx.lineWidth = 1; roundRect(bx + 0.5, by + 0.5, AX - 5, s.h - 1, 4); ctx.stroke(); }
      ctx.fillStyle = s.fg; ctx.font = '600 10.5px -apple-system, system-ui, sans-serif'; ctx.textAlign = 'right'; ctx.fillText(s.text, bx + AX - 8, by + s.h / 2 + 3.6);
      if (s.tag) {   // the tag rides inside the plot on the same (decluttered) row
        ctx.font = '600 8.5px -apple-system, system-ui, sans-serif'; const tw = ctx.measureText(s.tag).width + 10;
        ctx.fillStyle = 'rgba(4,7,10,.78)'; roundRect(pw - tw - 2, by + 1, tw, s.h - 2, 4); ctx.fill();
        ctx.fillStyle = s.ring ? C.gold : s.bg; ctx.textAlign = 'center'; ctx.fillText(s.tag, pw - 2 - tw / 2, by + s.h / 2 + 3);
      }
    }
    // ---- the time axis
    ctx.fillStyle = C.axis; ctx.font = '10px -apple-system, system-ui, sans-serif'; ctx.textAlign = 'center';
    const every = Math.max(1, Math.ceil(64 / b0)), unit = S.tf * every, nice = [300, 900, 1800, 3600, 7200, 10800, 14400, 21600, 43200, 86400].find((u) => u >= unit) || 86400;
    let lastX = -99, lastDay = '';
    for (let i = i0; i <= i1; i++) {
      const t = S.bars[i][0], p = B.et(t); if (!p) continue;
      const [hh, mi] = p.hm.split(':').map(Number), secOfDay = hh * 3600 + mi * 60;
      if (secOfDay % nice !== 0 && !(i > 0 && t - S.bars[i - 1][0] > S.tf * 3)) continue;
      const x = xOf(i); if (x - lastX < 52 || x > pw - 18) continue;
      const lab = p.day !== lastDay && lastDay !== '' ? dayOf(t) + ' ' + p.hm : p.hm;
      ctx.fillText(lab, x, H - 6); lastX = x; lastDay = p.day;
      if (lastDay === '') lastDay = p.day;
    }
    // ---- the crosshair's OHLC readout
    if (S.cross) {
      const ci = Math.max(0, Math.min(len - 1, S.cross.i)), b = S.bars[ci], up = b[4] >= b[1];
      const rows = [`${dayOf(b[0])} ${hmOf(b[0])} ET`, `O ${px(b[1])}   H ${px(b[2])}`, `L ${px(b[3])}   C ${px(b[4])}`];
      ctx.font = '600 10px -apple-system, system-ui, sans-serif';
      const w = Math.min(pw - 12, Math.max(...rows.map((r) => ctx.measureText(r).width)) + 16), h = 46, x0 = 6, y0 = TOP + 4;
      ctx.fillStyle = 'rgba(7,10,13,.92)'; roundRect(x0, y0, w, h, 8); ctx.fill();
      ctx.strokeStyle = up ? 'rgba(241,193,75,.45)' : 'rgba(122,125,128,.55)'; ctx.lineWidth = 1; roundRect(x0 + 0.5, y0 + 0.5, w - 1, h - 1, 8); ctx.stroke();
      ctx.textAlign = 'left'; rows.forEach((r, k) => { ctx.fillStyle = k ? C.text : (up ? C.gold : C.violet); ctx.fillText(r, x0 + 8, y0 + 13 + k * 13.5); });
      if (O.onCross) O.onCross(b);
    }
  }
  function roundRect(x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }

  // ---- input: tap = crosshair, horizontal drag = pan, pinch / wheel = zoom, double tap = reset; vertical swipes scroll the page (touch-action: pan-y)
  const P = new Map(); let g = null, lastTap = 0;
  const local = (e) => { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  function down(e) {
    P.set(e.pointerId, local(e));
    if (P.size === 1) { const p = local(e); g = { kind: 'maybe', x0: p.x, y0: p.y, from0: S.from, t0: Date.now(), id: e.pointerId }; }
    else if (P.size === 2) { const [a, b] = [...P.values()]; g = { kind: 'pinch', d0: Math.hypot(a.x - b.x, a.y - b.y) || 1, n0: S.n, from0: S.from, cx: (a.x + b.x) / 2 }; try { canvas.setPointerCapture(e.pointerId); } catch (x) { /* old */ } }
  }
  function move(e) {
    const p = local(e);
    if (!P.has(e.pointerId)) { if (e.pointerType === 'mouse') { S.cross = { i: iOf(p.x), y: p.y }; request(); } return; }
    P.set(e.pointerId, p);
    if (!g) return;
    if (g.kind === 'pinch' && P.size >= 2) {
      const [a, b] = [...P.values()], d = Math.hypot(a.x - b.x, a.y - b.y) || 1, ci = g.from0 + g.cx / (plotW() / (g.n0 + Math.max(3, Math.round(g.n0 * 0.14))));
      S.n = g.n0 * g.d0 / d; clampView(); S.from = ci - g.cx / bw(); clampView(); request(); e.preventDefault(); return;
    }
    const dx = p.x - g.x0, dy = p.y - g.y0;
    if (g.kind === 'maybe' && Math.abs(dx) > 7 && Math.abs(dx) > Math.abs(dy)) { g.kind = 'pan'; try { canvas.setPointerCapture(e.pointerId); } catch (x) { /* old */ } }
    if (g.kind === 'pan') { S.from = g.from0 - dx / bw(); clampView(); S.cross = null; request(); e.preventDefault(); }
    else if (e.pointerType === 'mouse') { S.cross = { i: iOf(p.x), y: p.y }; request(); }
  }
  function up(e) {
    const p = local(e), was = g;
    P.delete(e.pointerId);
    if (P.size === 0) g = null;
    if (was && was.kind === 'maybe' && Date.now() - was.t0 < 450 && Math.hypot(p.x - was.x0, p.y - was.y0) < 10 && p.x < plotW()) {
      const now = Date.now();
      if (now - lastTap < 300) { reset(); lastTap = 0; return; }
      lastTap = now;
      S.cross = S.cross && Math.abs(xOf(S.cross.i) - p.x) < 6 ? null : { i: iOf(p.x), y: p.y }; request();
    }
  }
  function wheel(e) {
    if (!e.ctrlKey && Math.abs(e.deltaY) < Math.abs(e.deltaX)) { S.from += e.deltaX / bw(); clampView(); request(); e.preventDefault(); return; }
    const p = local(e), ci = S.from + p.x / bw();
    S.n *= e.deltaY > 0 ? 1.12 : 1 / 1.12; clampView(); S.from = ci - p.x / bw(); clampView(); request(); e.preventDefault();
  }
  canvas.style.touchAction = 'pan-y';
  canvas.addEventListener('pointerdown', down); canvas.addEventListener('pointermove', move);
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', (e) => { P.delete(e.pointerId); g = null; });
  canvas.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse' && !P.size) { S.cross = null; request(); } });
  canvas.addEventListener('wheel', wheel, { passive: false });
  let ro = null;
  if (typeof ResizeObserver === 'function') { ro = new ResizeObserver(() => fit()); ro.observe(canvas); } else addEventListener('resize', fit);

  const api = {
    set(d) {
      const D = d || {}, keep = S.bars.length && D.tf === S.tf && D.bars && D.bars.length >= S.bars.length;
      S.bars = Array.isArray(D.bars) ? D.bars : []; S.tf = D.tf || 300; S.quote = D.quote || null; S.lines = Array.isArray(D.lines) ? D.lines : [];
      S.now = D.now || Date.now() / 1000; S.staleS = D.staleS || 20 * 60;
      if (D.label) canvas.setAttribute('aria-label', D.label);
      if (!keep) reset(); else { clampView(); request(); }
      if (!S.W) fit();
    },
    reset, fit,
    clearCross() { S.cross = null; request(); },
    state: () => ({ from: S.from, n: S.n, len: S.bars.length, cross: S.cross }),
    destroy() { S.alive = false; if (ro) ro.disconnect(); },
  };
  fit();
  return api;
}
