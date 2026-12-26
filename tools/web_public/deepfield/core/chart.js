// Deep Field: chart core on TradingView Lightweight Charts (vendored, Apache 2.0). Every chart follows the light / dark switch and frees itself.
//   base(el, {height, options})            -> {chart, L, colors(), destroy()}             the themed empty chart
//   nq(el, {feed, store, tf, height, onHover}) -> {chart, series, setTf, tf, overlay(id, points, o), clear(id), full(), destroy()}
//       overlay points: [{t (New York wall seconds), v}]; o: {tone, dash, label}
//   line(el, series, {height, fmt, zero, area}) -> {destroy()}       series: [{name, tone, data:[[x, y]...], dash}]; x = 'YYYY-MM-DD', wall seconds or 1,2,3...
//   bars(el, [{k, v, n, tone}], {fmt, height})  -> svg bars with a zero line (by year, by regime ...); n = sample size, shown
//   hist(el, values, {bins, mark, fmt})         -> a distribution with an optional marker
import { h, fmt, fill } from './ui.js';
const LW = () => window.LightweightCharts;
const TONES = { up: '--up', down: '--down', accent: '--accent', ai: '--ai', warn: '--warn', mute: '--mute', text: '--text' };
export function colors() { const s = getComputedStyle(document.documentElement), g = (k) => s.getPropertyValue(k).trim(); return { text: g('--mute'), ink: g('--text'), grid: g('--grid'), line: g('--line'), up: g('--up'), down: g('--down'), accent: g('--accent'), ai: g('--ai'), warn: g('--warn'), mute: g('--mute'), panel: g('--panel'), shade: g('--shade'), body: g('--candle-dn'), bodyUp: g('--candle-up') }; }
export const tone = (t) => colors()[t] || t || colors().accent;
export const fade = (hex, a) => { const m = /^#(..)(..)(..)/.exec(hex); return m ? `rgba(${parseInt(m[1], 16)},${parseInt(m[2], 16)},${parseInt(m[3], 16)},${a})` : hex; };
const ready = () => (LW() ? Promise.resolve() : new Promise((ok) => addEventListener('load', ok, { once: true })));
const font = { fontFamily: "'JetBrains Mono', ui-monospace, Menlo, monospace", fontSize: 11 };
const look = (c) => ({ layout: { background: { color: 'transparent' }, textColor: c.text, attributionLogo: false, ...font }, grid: { vertLines: { color: c.grid }, horzLines: { color: c.grid } }, rightPriceScale: { borderColor: c.line }, timeScale: { borderColor: c.line }, crosshair: { vertLine: { color: c.mute, width: 1, style: 3, labelBackgroundColor: c.line }, horzLine: { color: c.mute, width: 1, style: 3, labelBackgroundColor: c.line } } });

export async function base(el, o = {}) {
  await ready(); const L = LW(); if (!L) throw new Error('chart library missing');
  const chart = L.createChart(el, { autoSize: true, ...look(colors()), localization: { locale: 'en-US' }, handleScale: { axisPressedMouseMove: true }, ...(o.options || {}) }), paint = []; chart.applyOptions(look(colors()));   // again: a caller's own axis options replace the axis colours
  const mo = new MutationObserver(() => { chart.applyOptions(look(colors())); paint.forEach((f) => f(colors())); }); mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });
  let dead = false; return { chart, L, onTheme: (f) => { paint.push(f); f(colors()); }, destroy: () => { if (dead) return; dead = true; mo.disconnect(); chart.remove(); } };
}

export const TFS = [[5, '5m'], [15, '15m'], [60, '1h'], [240, '4h'], [1380, '1D']];
const SHOW = { 5: 120, 15: 110, 60: 100, 240: 90, 1380: 30 };
export async function nq(el, o = {}) {
  const feed = o.feed, box = h('div.nqc-canvas', { style: o.height ? { height: o.height } : null }), leg = h('div.nqc-leg.num', { 'aria-hidden': 'true' }), names = h('div.nqc-names'); el.classList.add('nqc'); fill(el, box, leg, names);
  const B = await base(box, { options: { rightPriceScale: { entireTextOnly: true, scaleMargins: { top: 0.09, bottom: 0.16 } }, timeScale: { timeVisible: true, secondsVisible: false, rightOffset: 4, minBarSpacing: 1.2 } } }), { chart, L } = B;
  const shade = chart.addSeries(L.AreaSeries, { priceScaleId: 'bg', lastValueVisible: false, priceLineVisible: false, lineType: 1, lineVisible: false, crosshairMarkerVisible: false, autoscaleInfoProvider: () => ({ priceRange: { minValue: 0, maxValue: 1 } }) }); chart.priceScale('bg').applyOptions({ scaleMargins: { top: 0, bottom: 0 }, visible: false });
  const vol = chart.addSeries(L.HistogramSeries, { priceScaleId: 'vol', lastValueVisible: false, priceLineVisible: false, priceFormat: { type: 'volume' } }); chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.87, bottom: 0 }, visible: false });
  const series = chart.addSeries(L.CandlestickSeries, { priceFormat: { type: 'price', precision: 2, minMove: 0.25 }, priceLineStyle: 2 });
  const over = new Map(); let raw = [], bars = [], tf = o.tf || 5, last = null, lines = [], lv = [], dead = false, follow = true;
  const rth = (t) => { const m = Math.floor((t % 86400) / 60); return m >= 570 && m < 960; };
  const cs = () => { const c = colors(); series.applyOptions({ upColor: c.bodyUp, downColor: c.body, borderUpColor: c.up, borderDownColor: c.down, wickUpColor: c.up, wickDownColor: c.down, priceLineColor: c.accent }); return c; };
  function draw(reset) {
    if (dead) return; const c = cs(); bars = feed.resample(raw, tf);
    series.setData(bars.map((b) => ({ time: b.t, open: b.o, high: b.h, low: b.l, close: b.c })));
    vol.setData(bars.filter((b) => b.v != null).map((b) => ({ time: b.t, value: b.v, color: fade(b.c >= b.o ? c.up : c.down, 0.28) })));
    shade.applyOptions({ topColor: c.shade, bottomColor: c.shade }); shade.setData(tf < 240 ? bars.map((b) => ({ time: b.t, value: rth(b.t) ? 1 : 0 })) : []);   // regular hours sit on a slightly lighter ground
    over.forEach((x) => put(x)); if (reset) home(); legend(null);
  }
  function home() { const n = bars.length, w = box.clientWidth, k = Math.min(SHOW[tf] || 100, Math.max(30, Math.round(w / 7))); if (n) chart.timeScale().setVisibleLogicalRange({ from: n - k, to: n + 3 }); }
  function legend(b) {
    const x = b || bars[bars.length - 1]; if (!x) { leg.textContent = ''; return; } const d = new Date(x.t * 1000), up = x.c >= x.o;
    fill(leg, h('span', d.toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric' }) + (tf < 1380 ? ' ' + d.toISOString().slice(11, 16) : '')), ['o', 'h', 'l', 'c'].map((k) => h('span' + (k === 'o' ? '.wide' : ''), h('i', k.toUpperCase()), h('b.t-' + (up ? 'up' : 'down'), fmt.num(x[k], innerWidth < 821 ? 0 : 2)))));
  }
  function put(x) { x.s.applyOptions({ color: tone(x.o.tone || 'ai'), lineStyle: x.o.dash === false ? 0 : 2 }); const seen = new Set(); x.s.setData(x.pts.filter((p) => { if (seen.has(p.t)) return false; seen.add(p.t); return true; }).map((p) => ({ time: p.t, value: p.v }))); }
  function levels() {
    lines.forEach((l) => series.removePriceLine(l)); lines = []; if (!lv.length || api.noLevels) return; const c = colors();
    lv.forEach((l) => lines.push(series.createPriceLine({ price: l.px, color: fade(c.mute, l.taken ? 0.35 : 0.8), lineWidth: 1, lineStyle: l.taken ? 1 : 2, axisLabelVisible: innerWidth > 820, axisLabelColor: c.line, axisLabelTextColor: c.ink, title: l.name.replace('First half hour', 'First 30m') })));
  }
  const api = {
    chart, series, box, get tf() { return tf; }, get bars() { return bars; }, noLevels: false,
    setTf(m) { tf = m; draw(true); if (o.onTf) o.onTf(m); }, home, levels(on) { api.noLevels = !on; levels(); },
    overlay(id, pts, op = {}) { let x = over.get(id); if (!x) { x = { s: chart.addSeries(L.LineSeries, { lineWidth: 2, lastValueVisible: false, priceLineVisible: false, crosshairMarkerVisible: false }) }; over.set(id, x); } x.pts = pts; x.o = op; put(x); return () => api.clear(id); },
    clear(id) { const x = over.get(id); if (x) { chart.removeSeries(x.s); over.delete(id); } },
    full() { const on = !el.classList.contains('full'); if (on && el.requestFullscreen) el.requestFullscreen().catch(() => el.classList.toggle('full', on)); else if (document.fullscreenElement) document.exitFullscreen(); else el.classList.toggle('full', on); if (on && !el.requestFullscreen) el.classList.add('full'); },
    destroy() { if (dead) return; dead = true; un(); B.destroy(); },
  };
  chart.subscribeCrosshairMove((p) => { const d = p && p.time && p.seriesData.get(series); legend(d ? { t: p.time, o: d.open, h: d.high, l: d.low, c: d.close } : null); if (o.onHover) o.onHover(d ? p.time : null); });
  B.onTheme(() => { if (raw.length) draw(false); levels(); });
  let un = () => {};
  un = feed.subscribe(async (s, why) => {
    if (dead) return; if (!last || last !== s.day || why === 'reset') { last = s.day; const all = await feed.history(o.days || 24); if (dead) return; raw = all; lv = s.levels || []; draw(follow); levels(); follow = false; if (o.onReady) o.onReady(api, s); return; }
    if (why === 'age') return; const m = new Map(raw.map((b) => [b.t, b])); s.bars.forEach((b) => m.set(b.t, b)); raw = [...m.values()].sort((a, b) => a.t - b.t); lv = s.levels || lv; draw(false);
  });
  return api;
}

export async function line(el, list, o = {}) {
  const box = h('div.lc', { style: { height: (o.height || 200) + 'px' } }); fill(el, box, list.length > 1 ? h('div.key', list.map((s) => h('span', h('i', { style: { background: `var(${TONES[s.tone] || '--accent'})` } }), s.name))) : null);
  const index = list.some((s) => s.data.some((p) => typeof p[0] === 'number' && p[0] < 1e6));
  const B = await base(box, { options: { handleScroll: false, handleScale: false, timeScale: { tickMarkFormatter: index ? (t) => String(t) : undefined, fixLeftEdge: true, fixRightEdge: true }, localization: { locale: 'en-US', priceFormatter: o.fmt || ((x) => fmt.num(x, Math.abs(x) < 10 ? 2 : 0)), timeFormatter: index ? (t) => '#' + t : undefined } } });
  const ss = list.map((s) => { const x = B.chart.addSeries(o.area && list.length === 1 ? B.L.BaselineSeries : B.L.LineSeries, { lineWidth: 2, lineStyle: s.dash ? 2 : 0, lastValueVisible: false, priceLineVisible: false, baseValue: { type: 'price', price: 0 } }); x.setData(s.data.filter((p) => Number.isFinite(p[1])).map((p) => ({ time: p[0], value: p[1] }))); return [x, s]; });
  B.onTheme((c) => ss.forEach(([x, s]) => { const k = c[s.tone] || c.accent; x.applyOptions(o.area && list.length === 1 ? { topLineColor: c.up, bottomLineColor: c.down, topFillColor1: fade(c.up, 0.16), topFillColor2: fade(c.up, 0), bottomFillColor1: fade(c.down, 0), bottomFillColor2: fade(c.down, 0.16) } : { color: k }); }));
  if (o.zero && !o.area && ss[0]) ss[0][0].createPriceLine({ price: 0, color: colors().mute, lineWidth: 1, lineStyle: 2, axisLabelVisible: false });
  B.chart.timeScale().fitContent(); return B;
}

export function bars(el, rows, o = {}) {
  const f = o.fmt || ((x) => fmt.num(x, 1)), v = rows.map((r) => r.v).filter(Number.isFinite); if (!v.length) { fill(el, h('p.mute', 'No numbers yet.')); return el; }
  const base0 = o.base || 0, max = Math.max(...v.map((x) => Math.abs(x - base0))) || 1;
  fill(el, h('div.hb', { role: 'list' }, rows.map((r) => { const d = r.v - base0, w = (Math.abs(d) / max) * 50, t = r.tone || (d >= 0 ? 'up' : 'down'); return h('div.hb-r', { role: 'listitem' }, h('span.hb-k', r.k), h('span.hb-t', h('i.b-' + t, { style: { width: w + '%', [d >= 0 ? 'left' : 'right']: '50%' } })), h('span.hb-v.num', Number.isFinite(r.v) ? f(r.v) : '\u2013'), h('span.hb-n.num', r.n == null ? '' : 'n ' + r.n)); }))); return el;
}
export function hist(el, values, o = {}) {
  const v = values.filter(Number.isFinite).sort((a, b) => a - b); if (v.length < 5) { fill(el, h('p.mute', 'Too few numbers for a distribution.')); return el; }
  const q = (p) => v[Math.floor(p * (v.length - 1))], lo = q(0.01), hi = q(0.99), n = o.bins || 32, w = (hi - lo) / n || 1, c = new Array(n).fill(0), f = o.fmt || ((x) => fmt.num(x, 1)); v.forEach((x) => { c[Math.max(0, Math.min(n - 1, Math.floor((x - lo) / w)))]++; });
  const m = Math.max(...c), at = (x) => Math.max(0, Math.min(100, ((x - lo) / (hi - lo || 1)) * 100));
  fill(el, h('div.hist', { style: { height: (o.height || 110) + 'px' } }, c.map((x, i) => h('i' + (lo + i * w < 0 ? '.neg' : ''), { style: { height: (x / m) * 100 + '%' }, title: f(lo + i * w) + ' to ' + f(lo + (i + 1) * w) + ': ' + x })), Number.isFinite(o.mark) ? h('b.hist-m', { style: { left: at(o.mark) + '%' } }) : null), h('div.hist-x.num', h('span', f(lo)), h('span', 'median ' + f(q(0.5))), h('span', f(hi)))); return el;
}
export default { base, nq, line, bars, hist, colors, tone, fade, TFS };
