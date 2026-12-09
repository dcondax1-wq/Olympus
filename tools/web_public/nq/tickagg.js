// TICK AGGREGATOR (day-ascend-chart 2026-12-09, docs/NQ_PRICE_TRUTH.md): PURE (no DOM, no network, no storage). Classic script:
// window.TICKAGG in the page, module.exports in node (tests/test_nq_rtchart.py: duplicates, out-of-order, gaps, sessions, roll).
// The PC's tick stream (engine/tickstream.py) numbers every NQ trade (seq) inside an epoch; this turns those trades into the candles
// of one timeframe, incrementally: a trade touches ONE bar (the forming one, or an older one for a late trade), never a re-render.
//   TF / TFS                    the timeframes: tick 1s 5s 15s 30s 1m 2m 3m 5m 15m 30m 1h 4h D W
//   wall(t)                     unix s -> New York wall-clock seconds (what the chart shows; = nqbars.js candles)
//   bucket(t, tf)               the bar a trade at unix s t belongs to (wall-clock time of the bar's open; 4h from 18:00 ET,
//                               D = the CME trading day from 18:00 ET, W = its Monday)
//   create(tf)                  an aggregator: loadBars / loadTicks (history) then push(firstSeq, rows) (the stream)
//   marketState(t)              'open' | 'halt' (17:00-18:00 ET) | 'weekend' : CME Globex NQ hours (holidays: see freshness)
//   isRTH(t)                    09:30-16:00 ET on a weekday (session shading)
//   freshness(o)                {level: live | quiet | stale | offline | closed, text} for the badge: never "live" on an old price
(function (root) {
  'use strict';
  const TF = { tick: 0, '1s': 1, '5s': 5, '15s': 15, '30s': 30, '1m': 60, '2m': 120, '3m': 180, '5m': 300, '15m': 900, '30m': 1800, '1h': 3600, '4h': '4h', D: 'D', W: 'W' };
  const TFS = Object.keys(TF);
  const MAX_BARS = 20000, MAX_TICK_BARS = 6000, DAY = 86400;
  const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);

  // ---------------------------------------------------------------- New York wall time (offset cached per UTC hour; DST-safe)
  const OFF = new Map();
  let FMT = null;
  function offsetAt(t) {
    const h = Math.floor(t / 3600);
    if (OFF.has(h)) return OFF.get(h);
    let off = -5 * 3600;
    try {
      if (FMT === null) FMT = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
      const p = {}; for (const x of FMT.formatToParts(new Date(h * 3600 * 1000))) p[x.type] = x.value;
      off = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second) / 1000 - h * 3600;
    } catch (e) { /* the winter offset */ }
    if (OFF.size > 5000) OFF.clear();
    OFF.set(h, off);
    return off;
  }
  const wall = (t) => t + offsetAt(t);
  const unwall = (w) => w - offsetAt(w - offsetAt(w));       // wall-clock s -> unix s (good away from the DST hour itself)

  function bucket(t, tf) {
    const w = Math.floor(wall(t));
    const s = typeof tf === 'string' ? TF[tf] : tf;
    if (typeof s === 'number' && s > 0) return Math.floor(w / s) * s;
    if (s === '4h') return Math.floor((w - 18 * 3600) / 14400) * 14400 + 18 * 3600;
    const d = Math.floor((w + 6 * 3600) / DAY) * DAY;                 // the CME day: 18:00 ET opens the next day
    if (s === 'D') return d;
    if (s === 'W') { const idx = d / DAY; return d - ((idx + 3) % 7) * DAY; }   // epoch day 0 = Thursday -> back to Monday
    return w;
  }
  function etParts(t) { const w = wall(t), d = new Date(w * 1000); return { wd: d.getUTCDay(), m: d.getUTCHours() * 60 + d.getUTCMinutes() }; }
  function marketState(t) {
    const { wd, m } = etParts(t);
    if (wd === 6 || (wd === 0 && m < 18 * 60) || (wd === 5 && m >= 17 * 60)) return 'weekend';
    if (m >= 17 * 60 && m < 18 * 60) return 'halt';
    return 'open';
  }
  function isRTH(t) { const { wd, m } = etParts(t); return wd >= 1 && wd <= 5 && m >= 570 && m < 960; }

  // ---------------------------------------------------------------- the aggregator
  function create(tf) {
    const key = TF[tf] === undefined ? '1m' : tf, isTick = key === 'tick';
    const A = {
      tf: key, bars: [], idx: new Map(), epoch: '', seq: 0, quote: null, sym: '',
      stats: { ticks: 0, dups: 0, late: 0, gaps: 0, resets: 0, bad: 0 }, realT: new Map(),
    };
    function trim() {
      const cap = isTick ? MAX_TICK_BARS : MAX_BARS;
      if (A.bars.length <= cap) return;
      const drop = A.bars.splice(0, A.bars.length - cap);
      for (const b of drop) { A.idx.delete(b.time); A.realT.delete(b.time); }
      A.bars.forEach((b, i) => A.idx.set(b.time, i));
    }
    function place(k, mk) {                    // the bar at key k (made by mk when new); -> [bar, late]
      let i = A.idx.get(k);
      if (i !== undefined) return [A.bars[i], k < A.bars[A.bars.length - 1].time];
      const b = mk();
      const last = A.bars[A.bars.length - 1];
      if (!last || k > last.time) { A.bars.push(b); A.idx.set(k, A.bars.length - 1); return [b, false]; }
      let lo = 0, hi = A.bars.length;                                   // a late trade opens an older bar: sorted insert
      while (lo < hi) { const mid = (lo + hi) >> 1; if (A.bars[mid].time < k) lo = mid + 1; else hi = mid; }
      A.bars.splice(lo, 0, b);
      for (let j = lo; j < A.bars.length; j++) A.idx.set(A.bars[j].time, j);
      return [b, true];
    }
    function mergeBar(k, o, h, l, c, v, tLast) {
      const [b, late] = place(k, () => ({ time: k, open: o, high: h, low: l, close: c, volume: 0, lastT: -Infinity }));
      b.high = Math.max(b.high, h); b.low = Math.min(b.low, l); b.volume += v || 0;
      if (tLast >= b.lastT) { b.close = c; b.lastT = tLast; }
      return [b, late];
    }
    function apply(seq, tMs, px, sz, bid, ask, side) {
      const t = tMs / 1000;
      let b, late = false;
      if (isTick) {
        const k = seq;                                                     // the tick chart's x = the trade's number (each trade one bar)
        [b] = place(k, () => ({ time: k, open: px, high: px, low: px, close: px, volume: 0, lastT: t }));
        b.volume = sz; A.realT.set(k, t);
      } else {
        [b, late] = mergeBar(bucket(t, key), px, px, px, px, sz, t);
      }
      if (late) A.stats.late++;
      if (!A.quote || t >= A.quote.t) A.quote = { px, t, sz, bid: bid > 0 ? bid : null, ask: ask > 0 ? ask : null, side, seq };
      return [b, late];
    }
    A.reset = function (epoch, seq, sym) {
      A.bars = []; A.idx = new Map(); A.realT = new Map(); A.quote = null; A.epoch = String(epoch || ''); A.seq = num(seq) || 0; A.sym = sym || '';
    };
    /** history bars [[t, o, h, l, c, v]] of base seconds (1 or 60), re-bucketed into this timeframe */
    A.loadBars = function (rows, base) {
      if (isTick) return 0;
      let n = 0;
      for (const r of Array.isArray(rows) ? rows : []) {
        if (!Array.isArray(r) || r.length < 5 || r.slice(0, 5).some((x) => num(x) === null)) { A.stats.bad++; continue; }
        const t = r[0];
        mergeBar(bucket(t, key), r[1], r[2], r[3], r[4], num(r[5]) || 0, t + (base || 60) - 0.001);
        n++;
      }
      trim();
      return n;
    };
    /** history ticks [[seq, t_ms, px, sz, bid, ask, side]] */
    A.loadTicks = function (rows) {
      let n = 0;
      for (const r of Array.isArray(rows) ? rows : []) {
        if (!Array.isArray(r) || r.length < 4 || num(r[0]) === null || num(r[1]) === null || num(r[2]) === null) { A.stats.bad++; continue; }
        apply(r[0], r[1], r[2], num(r[3]) || 0, num(r[4]) || 0, num(r[5]) || 0, num(r[6]) || 0); n++;
      }
      trim();
      return n;
    };
    /**
     * The stream: rows [[t_ms, px, sz, bid, ask, side]] numbered first, first+1, ... in A.epoch.
     * -> { applied, dups, gap: {from, to} | null, changed: [bars], late: bool }. A duplicate (seq <= A.seq) is skipped; a GAP stops
     * at the hole (the page reconnects from A.seq and the PC replays the missing trades) so a bar never silently misses trades.
     */
    A.push = function (first, rows) {
      const out = { applied: 0, dups: 0, gap: null, changed: [], late: false };
      const f = num(first);
      if (f === null || !Array.isArray(rows)) { A.stats.bad++; return out; }
      const seen = new Set();
      for (let i = 0; i < rows.length; i++) {
        const s = f + i, r = rows[i];
        if (s <= A.seq) { out.dups++; A.stats.dups++; continue; }
        if (s > A.seq + 1) { out.gap = { from: A.seq + 1, to: s - 1 }; A.stats.gaps++; break; }
        if (!Array.isArray(r) || num(r[0]) === null || num(r[1]) === null || !(r[1] > 0)) { A.stats.bad++; A.seq = s; continue; }
        const [b, late] = apply(s, r[0], r[1], num(r[2]) || 0, num(r[3]) || 0, num(r[4]) || 0, num(r[5]) || 0);
        A.seq = s; A.stats.ticks++; out.applied++;
        if (late) out.late = true;
        if (!seen.has(b)) { seen.add(b); out.changed.push(b); }
      }
      if (out.applied) trim();
      out.changed.sort((a, b) => a.time - b.time);
      return out;
    };
    A.last = () => A.bars[A.bars.length - 1] || null;
    A.timeOf = (barTime) => (isTick ? (A.realT.get(barTime) ?? null) : unwall(barTime));   // a bar's real unix s (labels, markers)
    return A;
  }

  /**
   * The freshness badge. o = { connected, nowMs, skewMs (PC clock - phone clock), lastTickMs, lastHbMs, sym }.
   * live: connected and a trade in the last 10 s; quiet: connected, heartbeat fresh, no trade for longer (says how long, and
   * "halt" / "weekend" / "holiday?" when the clock explains it); stale: no heartbeat for 15 s; offline: not connected.
   */
  function freshness(o) {
    const phone = num(o.nowMs) || Date.now(), now = phone + (num(o.skewMs) || 0);   // trade times are the PC's clock; the heartbeat's arrival is the phone's
    const tick = num(o.lastTickMs), hb = num(o.lastHbMs);
    const age = tick === null ? null : Math.max(0, (now - tick) / 1000);
    const words = (s) => (s < 60 ? `${Math.round(s)} s` : s < 3600 ? `${Math.floor(s / 60)} min` : s < DAY ? `${Math.floor(s / 3600)} h ${Math.floor((s % 3600) / 60)} min` : `${Math.floor(s / DAY)} d`);
    const lastTxt = age === null ? 'no trade yet' : `last trade ${words(age)} ago`;
    if (!o.connected) return { level: 'offline', text: `OFFLINE · ${lastTxt}`, age };
    if (hb !== null && (phone - hb) / 1000 > 15) return { level: 'stale', text: `STALE · no heartbeat ${words((phone - hb) / 1000)} · ${lastTxt}`, age };
    if (age !== null && age <= 10) return { level: 'live', text: 'LIVE', age };
    const ms = marketState(now / 1000);
    if (ms !== 'open') return { level: 'closed', text: `${ms === 'halt' ? 'Daily halt 17:00-18:00 ET' : 'Market closed (weekend)'} · ${lastTxt}`, age };
    return { level: 'quiet', text: `QUIET · ${lastTxt}${age !== null && age > 300 ? ' (holiday or a halt?)' : ''}`, age };
  }

  const api = { TF, TFS, MAX_BARS, wall, unwall, bucket, create, marketState, isRTH, freshness, offsetAt };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TICKAGG = api;
})(typeof window !== 'undefined' ? window : globalThis);
