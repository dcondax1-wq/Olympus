// NQ TICKS view (day-ascend-chart 2026-12-09, PROJECT ASCEND 3.1-3.3; docs/NQ_PRICE_TRUTH.md). The real-time chart:
//   history  GET /api/next/ticks/history?base=tick|1s|1m   (engine/tickstream.py on the PC, same origin over the private link)
//   stream   EventSource /api/next/ticks/stream?epoch=&since=   hello / t (numbered trades) / hb / reset / bye
//   model    window.TICKAGG (tickagg.js, pure): one trade touches one bar; duplicates skipped; a gap reconnects from the last seq and the
//            PC replays the missing trades; reset / roll = start again from history (one contract on the chart, always labelled)
//   paint    batched to requestAnimationFrame: series.update() of the touched bars only, never setData per trade
// Never fake prices: no data = a plain sentence; an old price always shows its time and a STALE / QUIET / OFFLINE badge.
// Public site (not the private link): no request to any market source at all; the page says where the live chart is.
import * as L from './livecore.js?v=4e7';
import * as P from './pricetruth.js?v=1';

const LIB = 'vendor/lightweight-charts.standalone.production.js?v=5.2.1';
const API = '/api/next/ticks/';
const $ = (id) => document.getElementById(id);
const A = window.TICKAGG;
const BASE_OF = (tf) => (tf === 'tick' ? 'tick' : ['1s', '5s', '15s', '30s'].includes(tf) ? '1s' : '1m');
const DAYS_OF = (tf) => (tf === 'W' || tf === 'D' ? 30 : tf === '4h' ? 20 : tf === '1h' || tf === '30m' ? 10 : 3);
const store = { get(k, d) { try { const v = JSON.parse(localStorage.getItem(k) || 'null'); return v == null ? d : v; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode: this visit only */ } } };

const S = {
  priv: /^\/site\//.test(location.pathname) || /[?&]priv=1\b/.test(location.search),
  tf: store.get('nq.rt.tf', '1m'), tfs: [], agg: null, es: null, connected: false, lastMsg: 0, lastHb: null, lastTickMs: null, skew: 0,
  epoch: '', sym: '', symSrc: '', queue: [], raf: 0, backoff: 1000, retryT: 0, loading: false, ready: false,
  lib: null, chart: null, series: null, vol: null, shade: null, marks: null, tradeLines: [], levelLines: [],
  levels: store.get('nq.rt.levels', []), alerts: store.get('nq.rt.alerts', []), levelMode: false,
  diag: { reconnects: 0, resets: 0, gaps: 0, backfills: 0, events: 0, tps: 0, tpsN: 0, tpsAt: Date.now(), lastErr: '', hello: '' },
};
window.RTCHART = { S, ready: () => S.ready, state: () => ({ tf: S.tf, tfs: S.tfs, epoch: S.epoch, seq: S.agg ? S.agg.seq : 0, bars: S.agg ? S.agg.bars.length : 0,
  quote: S.agg && S.agg.quote, stats: S.agg && S.agg.stats, connected: S.connected, diag: S.diag, sym: S.sym, priv: S.priv }) };

function msg(t) { $('rtMsg').textContent = t || ''; }
function loadLib() {
  if (window.LightweightCharts) return Promise.resolve(window.LightweightCharts);
  return new Promise((res) => { const s = document.createElement('script'); s.src = LIB; s.onload = () => res(window.LightweightCharts || null); s.onerror = () => res(null); document.head.appendChild(s); });
}
async function getJSON(url, ms) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, t = ac ? setTimeout(() => ac.abort(), ms || 8000) : 0;
  try { const r = await fetch(url, { cache: 'no-store', ...(ac ? { signal: ac.signal } : {}) }); return r.ok ? await r.json() : { ok: false, why: `HTTP ${r.status}` }; }
  catch (e) { return { ok: false, why: 'the PC did not answer' }; } finally { clearTimeout(t); }
}
const hms = (tSec) => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }).format(new Date(tSec * 1000)) + ' ET'; } catch (e) { return ''; } };

// ---------------------------------------------------------------- the chart
function build(LC) {
  const el = $('rtChart');
  // the x axis: candle times are New York wall clock (as nqbars.js); the tick chart's x is the trade number, labelled with its real time
  const tickFmt = (time) => { const t = S.agg ? S.agg.timeOf(time) : null; return t == null ? '' : hms(t).slice(0, 8); };
  const fullFmt = (time) => { if (S.tf === 'tick') return tickFmt(time); const d = new Date(time * 1000), p = (n) => String(n).padStart(2, '0');
    const day = `${p(d.getUTCMonth() + 1)}-${p(d.getUTCDate())}`; return S.tf === 'D' || S.tf === 'W' ? day : `${day} ${p(d.getUTCHours())}:${p(d.getUTCMinutes())}${/s$/.test(S.tf) ? ':' + p(d.getUTCSeconds()) : ''} ET`; };
  const chart = LC.createChart(el, {
    autoSize: true, layout: { background: { type: 'solid', color: '#050608' }, textColor: '#9fa2a6', fontFamily: 'ui-monospace, Menlo, monospace', attributionLogo: false },
    grid: { vertLines: { color: 'rgba(47, 50, 54, 0.35)' }, horzLines: { color: 'rgba(47, 50, 54, 0.35)' } },
    rightPriceScale: { borderColor: '#2f3236' }, crosshair: { mode: LC.CrosshairMode.Normal, vertLine: { color: '#4baff1', labelBackgroundColor: '#2f3236' }, horzLine: { color: '#4baff1', labelBackgroundColor: '#2f3236' } },
    timeScale: { borderColor: '#2f3236', timeVisible: true, secondsVisible: true, rightOffset: 6, tickMarkFormatter: (t) => (S.tf === 'tick' ? tickFmt(t) : null) },
    localization: { timeFormatter: (t) => fullFmt(t), priceFormatter: (p) => P.pxText(p) },
    handleScroll: true, handleScale: true,
  });
  S.shade = chart.addSeries(LC.HistogramSeries, { priceScaleId: 'shade', lastValueVisible: false, priceLineVisible: false, base: 0 });
  chart.priceScale('shade').applyOptions({ scaleMargins: { top: 0, bottom: 0 }, visible: false });
  S.series = chart.addSeries(LC.CandlestickSeries, { upColor: '#77db89', downColor: '#ff5d73', borderUpColor: '#77db89', borderDownColor: '#ff5d73', wickUpColor: '#77db89', wickDownColor: '#ff5d73',
    priceFormat: { type: 'price', precision: 2, minMove: 0.25 }, priceLineColor: '#4baff1' });
  S.vol = chart.addSeries(LC.HistogramSeries, { priceScaleId: 'vol', priceFormat: { type: 'volume' }, lastValueVisible: false, priceLineVisible: false });
  chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.82, bottom: 0 }, visible: false });
  S.marks = LC.createSeriesMarkers(S.series, []);
  chart.subscribeCrosshairMove((p) => legend(p));
  chart.subscribeClick((p) => { if (!S.levelMode || !p || !p.point) return; const px = S.series.coordinateToPrice(p.point.y); if (px == null) return;
    S.levels.push(Math.round(px * 4) / 4); store.set('nq.rt.levels', S.levels.slice(-20)); S.levelMode = false; $('rtLevel').setAttribute('aria-pressed', 'false'); drawLevels(); });
  chart.timeScale().subscribeVisibleLogicalRangeChange(() => liveBtn());
  S.chart = chart;
  const x = document.createElement('button'); x.type = 'button'; x.className = 'rt-fsx'; x.textContent = '✕'; x.setAttribute('aria-label', 'Leave full screen'); x.addEventListener('click', () => fullscreen(false)); $('rtBox').appendChild(x);
}
const candle = (b) => ({ time: b.time, open: b.open, high: b.high, low: b.low, close: b.close });
const volBar = (b) => ({ time: b.time, value: b.volume, color: b.close >= b.open ? 'rgba(119,219,137,0.45)' : 'rgba(255,93,115,0.45)' });
const shadeBar = (b) => ({ time: b.time, value: 1, color: S.tf === 'tick' || S.tf === 'D' || S.tf === 'W' || A.isRTH(S.agg.timeOf(b.time) || 0) ? 'rgba(0,0,0,0)' : 'rgba(47, 50, 54, 0.22)' });
function paintAll() {
  if (!S.series || !S.agg) return;
  const bars = S.agg.bars;
  S.series.setData(bars.map(candle)); S.vol.setData(bars.map(volBar)); S.shade.setData(bars.map(shadeBar));
  drawTrades(); drawLevels(); quote(); legend(null);
}
function paintBars(changed, late) {
  if (late && changed.length > 50) { paintAll(); return; }
  const last = S.agg.last();
  for (const b of changed) {
    const hist = last && b.time < last.time;
    try { S.series.update(candle(b), hist); S.vol.update(volBar(b), hist); S.shade.update(shadeBar(b), hist); } catch (e) { paintAll(); return; }
  }
}
function legend(p) {
  const el = $('rtLeg'); if (!S.agg) { el.textContent = ''; return; }
  let b = null;
  if (p && p.time != null && p.seriesData) { const d = p.seriesData.get(S.series); if (d) b = S.agg.bars[S.agg.idx.get(p.time)] || null; }
  b = b || S.agg.last();
  el.textContent = '';
  if (!b) return;
  const t = S.agg.timeOf(b.time);
  const add = (k, v) => { const s = document.createElement('span'); s.append(k + ' '); const bb = document.createElement('b'); bb.textContent = v; s.append(bb, '  '); el.append(s); };
  add(S.tf, t ? hms(t).slice(0, 8) : ''); add('O', P.pxText(b.open)); add('H', P.pxText(b.high)); add('L', P.pxText(b.low)); add('C', P.pxText(b.close)); add('V', String(b.volume));
}
function liveBtn() {
  const b = $('rtLive'); if (!S.chart || !S.agg) return;
  let away = false; try { const r = S.chart.timeScale().getVisibleLogicalRange(); away = !!r && r.to < S.agg.bars.length - 2; } catch (e) { away = false; }
  b.hidden = !away;
}

// ---------------------------------------------------------------- quote + freshness
function quote() {
  const q = S.agg && S.agg.quote;
  const last = $('rtLast');
  if (!q) { last.textContent = '-'; $('rtLastT').textContent = 'no trade yet'; return; }
  last.textContent = P.pxText(q.px); last.dataset.side = String(q.side || 0);
  $('rtLastT').textContent = `${q.sz} @ ${hms(q.t)} · ${P.parseSym(S.sym) ? P.parseSym(S.sym).label : S.sym || 'contract ?'}`;
  $('rtBid').textContent = q.bid ? P.pxText(q.bid) : '-'; $('rtAsk').textContent = q.ask ? P.pxText(q.ask) : '-';
  $('rtSpread').textContent = q.bid && q.ask ? `${((q.ask - q.bid) / 0.25).toFixed(0)} tick${q.ask - q.bid === 0.25 ? '' : 's'}` : '-';
  const lb = S.agg.last(); $('rtVol').textContent = lb ? String(lb.volume) : '-';
}
function badge() {
  const f = A.freshness({ connected: S.connected, nowMs: Date.now(), skewMs: S.skew, lastTickMs: S.lastTickMs, lastHbMs: S.lastHb });
  const b = $('rtBadge'); b.dataset.level = f.level; b.textContent = f.text;
  return f;
}
function symChip() {
  const c = $('rtSym'), ps = P.parseSym(S.sym), front = P.frontSym(ps ? ps.root : 'NQ', Date.now() / 1000);
  c.textContent = ps ? ps.label + (S.symSrc === 'roll rule' ? ' (by the roll date)' : '') : 'contract ?';
  if (ps && P.sameMonth(S.sym, front) === false) { c.dataset.warn = '1'; c.title = `Old contract: the front is ${front} since the roll (8 days before expiry). Your PC's recorder is still on ${S.sym}.`; }
  else { delete c.dataset.warn; c.title = 'The contract every price on this page is from'; }
}

// ---------------------------------------------------------------- the bots' trades (the shared status post, NQ_FEED)
function drawTrades() {
  if (!S.marks || !S.agg || !S.agg.bars.length) return;
  for (const l of S.tradeLines) { try { S.series.removePriceLine(l); } catch (e) { /* gone */ } }
  S.tradeLines = [];
  if (S.tf === 'tick') { S.marks.setMarkers([]); return; }
  let rows = [];
  try { rows = L.trades(S.lite, null) || []; } catch (e) { rows = []; }
  const first = S.agg.bars[0].time, lastB = S.agg.last().time, mk = [];
  for (const r of rows) {
    const e = A.bucket(r.t, S.tf);
    if (e >= first && e <= lastB) mk.push({ time: e, position: r.dir > 0 ? 'belowBar' : 'aboveBar', shape: r.dir > 0 ? 'arrowUp' : 'arrowDown', color: '#4baff1', text: `${r.dir > 0 ? 'L' : 'S'} ${P.pxText(r.entry)}` });
    if (r.xt != null) { const x = A.bucket(r.xt, S.tf); if (x >= first && x <= lastB) mk.push({ time: x, position: 'inBar', shape: 'circle', color: r.usd >= 0 ? '#77db89' : '#ff5d73', text: r.usd == null ? 'exit' : L.usd(r.usd, true) }); }
    if (r.open) {
      if (r.stop != null) S.tradeLines.push(S.series.createPriceLine({ price: r.stop, color: '#ff5d73', lineWidth: 1, lineStyle: 2, title: 'stop' }));
      if (r.target != null) S.tradeLines.push(S.series.createPriceLine({ price: r.target, color: '#77db89', lineWidth: 1, lineStyle: 2, title: 'target' }));
      if (r.entry != null) S.tradeLines.push(S.series.createPriceLine({ price: r.entry, color: '#7a7d81', lineWidth: 1, lineStyle: 1, title: 'entry' }));
    }
  }
  mk.sort((a, b) => a.time - b.time);
  S.marks.setMarkers(mk);
}
function drawLevels() {
  for (const l of S.levelLines) { try { S.series.removePriceLine(l); } catch (e) { /* gone */ } }
  S.levelLines = (S.series ? S.levels : []).map((p) => S.series.createPriceLine({ price: p, color: '#4baff1', lineWidth: 1, lineStyle: 0, title: 'level' }));
  for (const a of S.alerts) if (S.series) S.levelLines.push(S.series.createPriceLine({ price: a.px, color: '#7a7d81', lineWidth: 1, lineStyle: 3, title: 'alert' }));
  const ul = $('rtAlerts'); ul.textContent = '';
  S.alerts.forEach((a, i) => { const li = document.createElement('li'); li.append(`${a.px >= (a.from || 0) ? '≥' : '≤'} ${P.pxText(a.px)}`);
    const x = document.createElement('button'); x.type = 'button'; x.textContent = '×'; x.setAttribute('aria-label', 'Remove the alert at ' + P.pxText(a.px));
    x.addEventListener('click', () => { S.alerts.splice(i, 1); store.set('nq.rt.alerts', S.alerts); drawLevels(); }); li.append(x); ul.append(li); });
}
function checkAlerts(q) {
  if (!q || !S.alerts.length) return;
  const hit = S.alerts.filter((a) => (a.up ? q.px >= a.px : q.px <= a.px));
  if (!hit.length) return;
  S.alerts = S.alerts.filter((a) => !hit.includes(a)); store.set('nq.rt.alerts', S.alerts); drawLevels();
  const text = `NQ ${hit[0].up ? 'reached' : 'fell to'} ${P.pxText(hit[0].px)}: last trade ${P.pxText(q.px)} at ${hms(q.t)}`;
  const el = $('rtAlarm'); el.textContent = text; el.hidden = false; setTimeout(() => { el.hidden = true; }, 12000);
  try { if (navigator.vibrate) navigator.vibrate([200, 100, 200]); } catch (e) { /* none */ }
  try { if (window.Notification && Notification.permission === 'granted') new Notification('NQ alert', { body: text }); } catch (e) { /* the banner */ }
}

// ---------------------------------------------------------------- history + stream
async function start(why) {
  if (S.loading) return; S.loading = true;
  stop();
  try {
    msg(why ? `${why}. Loading the PC's ticks...` : "Loading the PC's ticks...");
    const tf = S.tf, base = BASE_OF(tf);
    const h = await getJSON(`${API}history?base=${base}&n=${base === 'tick' ? 3000 : 20000}&days=${DAYS_OF(tf)}`, 12000);
    if (!h || !h.ok) { msg(`Your PC's tick stream did not answer (${(h && h.why) || 'no answer'}). Retrying...`); S.diag.lastErr = (h && h.why) || ''; retry(); return; }
    S.tfs = Array.isArray(h.tfs) ? h.tfs.filter((x) => A.TF[x] !== undefined) : [];
    if (S.tfs.length && !S.tfs.includes(S.tf)) { S.tf = S.tfs.includes('1m') ? '1m' : S.tfs[0]; store.set('nq.rt.tf', S.tf); S.loading = false; tfChips(); return start(); }
    tfChips();
    S.epoch = String(h.epoch || ''); S.sym = String(h.sym || ''); S.symSrc = String(h.sym_src || '');
    S.skew = typeof h.server_ms === 'number' ? h.server_ms - Date.now() : 0; S.lastTickMs = typeof h.last_tick_ms === 'number' ? h.last_tick_ms : null;
    S.agg = A.create(tf); S.agg.reset(S.epoch, h.seq, S.sym);
    if (base === 'tick') S.agg.loadTicks(h.ticks); else S.agg.loadBars(h.bars, base === '1s' ? 1 : 60);
    if (base !== 'tick' && Array.isArray(h.bars) && h.bars.length) { const lb = h.bars[h.bars.length - 1]; S.agg.quote = S.agg.quote || { px: lb[4], t: S.lastTickMs ? S.lastTickMs / 1000 : lb[0], sz: 0, bid: null, ask: null, side: 0 }; }
    symChip(); paintAll();
    try { S.chart.timeScale().scrollToRealTime(); } catch (e) { /* none */ }
    msg(S.agg.bars.length ? (h.catching_up ? 'The PC is still reading today\'s file: older trades fill in.' : '') : 'No NQ trade recorded yet today (is LE_TickRec on, NinjaTrader connected?).');
    connect();
    S.ready = true;
  } finally { S.loading = false; }
}
function stop() { if (S.es) { try { S.es.close(); } catch (e) { /* none */ } S.es = null; } S.connected = false; clearTimeout(S.retryT); }
function retry() { clearTimeout(S.retryT); S.retryT = setTimeout(() => start(), S.backoff); S.backoff = Math.min(30000, S.backoff * 2); S.ready = true; }
function connect() {
  stop();
  if (!S.agg || typeof EventSource !== 'function') { msg('This browser cannot keep a live connection.'); return; }
  const es = new EventSource(`${API}stream?epoch=${encodeURIComponent(S.epoch)}&since=${S.agg.seq}`);
  S.es = es; S.lastMsg = Date.now();
  const on = (k, f) => es.addEventListener(k, (ev) => { S.lastMsg = Date.now(); S.diag.events++; let d = null; try { d = JSON.parse(ev.data); } catch (e) { return; } f(d); });
  es.onopen = () => { S.connected = true; S.backoff = 1000; };
  es.onerror = () => { if (S.es !== es) return; S.connected = false; S.diag.reconnects++; stop(); clearTimeout(S.retryT); S.retryT = setTimeout(connect, S.backoff); S.backoff = Math.min(30000, S.backoff * 2); badge(); };
  on('hello', (d) => { S.connected = true; S.diag.hello = `${d.epoch} @ ${d.seq}`; if (d.sym && d.sym !== S.sym) { S.sym = d.sym; symChip(); } });
  on('t', (d) => { S.queue.push(d); if (!S.raf) S.raf = requestAnimationFrame(flush); });
  on('hb', (d) => { S.connected = true; S.lastHb = Date.now(); if (typeof d.server_ms === 'number') S.skew = d.server_ms - Date.now(); if (typeof d.last_tick_ms === 'number') S.lastTickMs = Math.max(S.lastTickMs || 0, d.last_tick_ms);
    if (d.sym && d.sym !== S.sym) { S.sym = d.sym; symChip(); } S.diag.lastErr = d.err || ''; });
  on('reset', (d) => { S.diag.resets++; stop(); start(String(d.why || 'The PC started the stream again')); });
  on('bye', () => { stop(); connect(); });
}
function flush() {
  S.raf = 0;
  if (!S.agg) { S.queue = []; return; }
  const batch = S.queue; S.queue = [];
  const changed = new Set(); let late = false, gap = null;
  for (const d of batch) {
    const r = S.agg.push(d.s, d.a);
    r.changed.forEach((b) => changed.add(b)); late = late || r.late;
    if (r.applied) { S.diag.tpsN += r.applied; const q = S.agg.quote; if (q) S.lastTickMs = Math.max(S.lastTickMs || 0, q.t * 1000); }
    if (r.gap) { gap = r.gap; break; }
  }
  if (changed.size) paintBars([...changed].sort((a, b) => a.time - b.time), late);
  quote(); checkAlerts(S.agg.quote); legend(null); liveBtn();
  if (gap) { S.diag.gaps++; S.diag.backfills++; connect(); }        // the PC replays from our last seq: the hole is filled, never skipped
}

// ---------------------------------------------------------------- controls
function tfChips() {
  const nav = $('rtTfs'); nav.textContent = '';
  const list = S.tfs.length ? S.tfs : [S.tf];
  for (const k of list) {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = k; b.setAttribute('aria-pressed', String(k === S.tf));
    b.addEventListener('click', () => { if (k === S.tf) return; S.tf = k; store.set('nq.rt.tf', k); tfChips(); start(); });
    nav.append(b);
  }
}
function fullscreen(on) {
  document.body.classList.toggle('rt-fs', on); $('rtFs').setAttribute('aria-pressed', String(on));
  try { if (on && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => {}); else if (!on && document.fullscreenElement) document.exitFullscreen().catch(() => {}); } catch (e) { /* the fixed layer */ }
  try { if (on && screen.orientation && screen.orientation.lock) screen.orientation.lock('landscape').catch(() => {}); } catch (e) { /* portrait */ }
}
function diag() {
  const box = $('rtDiag'); if (box.hidden) return;
  S.diag.tps = Math.round(S.diag.tpsN / Math.max(1, (Date.now() - S.diag.tpsAt) / 1000)); if (Date.now() - S.diag.tpsAt > 10000) { S.diag.tpsAt = Date.now(); S.diag.tpsN = 0; }
  const st = S.agg ? S.agg.stats : {};
  const rows = [['link', S.priv ? 'private (same origin)' : 'public: no stream'], ['connected', S.connected ? 'yes' : 'no'], ['contract', S.sym ? `${S.sym} (${S.symSrc || '?'})` : '?'],
    ['epoch', S.epoch || '-'], ['last seq', S.agg ? String(S.agg.seq) : '-'], ['last event', S.lastMsg ? `${((Date.now() - S.lastMsg) / 1000).toFixed(1)} s ago` : '-'],
    ['heartbeat', S.lastHb ? `${((Date.now() - S.lastHb) / 1000).toFixed(1)} s ago` : '-'], ['PC clock', `${S.skew >= 0 ? '+' : ''}${(S.skew / 1000).toFixed(1)} s vs this phone`],
    ['trades/s', String(S.diag.tps)], ['trades', String(st.ticks || 0)], ['duplicates', String(st.dups || 0)], ['late', String(st.late || 0)], ['gaps refilled', String(S.diag.backfills)],
    ['reconnects', String(S.diag.reconnects)], ['resets', String(S.diag.resets)], ['bars', S.agg ? String(S.agg.bars.length) : '0'], ['PC says', S.diag.lastErr || 'ok']];
  const dl = $('rtDiagList'); dl.textContent = '';
  for (const [k, v] of rows) { const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = k; dd.textContent = v; dl.append(dt, dd); }
}
function wire() {
  $('rtLive').addEventListener('click', () => { try { S.chart.timeScale().scrollToRealTime(); } catch (e) { /* none */ } liveBtn(); });
  $('rtFs').addEventListener('click', () => fullscreen(!document.body.classList.contains('rt-fs')));
  $('rtLevel').addEventListener('click', () => { S.levelMode = !S.levelMode; $('rtLevel').setAttribute('aria-pressed', String(S.levelMode)); msg(S.levelMode ? 'Tap the chart where the level goes.' : ''); });
  $('rtClear').addEventListener('click', () => { S.levels = []; store.set('nq.rt.levels', []); drawLevels(); });
  $('rtDiagBtn').addEventListener('click', () => { const b = $('rtDiag'); b.hidden = !b.hidden; $('rtDiagBtn').setAttribute('aria-pressed', String(!b.hidden)); diag(); });
  $('rtAlertF').addEventListener('submit', (e) => {
    e.preventDefault();
    const v = Number(String($('rtAlertPx').value).replace(/[^0-9.]/g, '')); const q = S.agg && S.agg.quote;
    if (!(v > 1000) || !q) { msg(q ? 'Type a price like 26500.25.' : 'Alerts need a live price first.'); return; }
    S.alerts.push({ px: Math.round(v * 4) / 4, up: v > q.px, from: q.px }); store.set('nq.rt.alerts', S.alerts.slice(-10)); $('rtAlertPx').value = ''; drawLevels();
    try { if (window.Notification && Notification.permission === 'default') Notification.requestPermission(); } catch (e) { /* the banner */ }
  });
  document.addEventListener('visibilitychange', () => { if (!document.hidden && S.priv && S.agg && !S.connected) connect(); });
  setInterval(() => {
    if (!S.priv) return;
    const f = badge(); diag();
    if (S.es && Date.now() - S.lastMsg > 15000) { S.diag.reconnects++; connect(); }       // the heartbeat watchdog: a silent link is reconnected
    if (f.level !== 'live' && S.agg && S.agg.quote) $('rtLastT').dataset.stale = '1'; else delete $('rtLastT').dataset.stale;
  }, 1000);
}
function feed() {
  const F = window.NQ_FEED;
  const take = (j) => { if (j) { S.lite = j; drawTrades(); } };
  try { if (F && F.cached) take(F.cached()); if (F && F.on) F.on((j) => take(j)); } catch (e) { /* no markers */ }
  addEventListener('nq-feed', () => { try { take(window.NQ_FEED.cached()); } catch (e) { /* none */ } });
}

async function main() {
  wire(); tfChips();
  if (!S.priv) {
    $('rt').dataset.state = 'public'; $('rtOff').hidden = false;
    $('rtBadge').dataset.level = 'offline'; $('rtBadge').textContent = 'No live data here';
    $('rtOffWhy').textContent = 'This page is open on the public site, so it shows no price at all.';
    S.ready = true; return;
  }
  $('rt').dataset.state = 'live';
  S.lib = await loadLib();
  if (!S.lib || !S.lib.createChart) { msg('This phone could not load the chart drawing (vendor/lightweight-charts).'); S.ready = true; return; }
  build(S.lib);
  if (document.readyState === 'complete') feed(); else addEventListener('load', feed, { once: true });
  start();
}
main();
