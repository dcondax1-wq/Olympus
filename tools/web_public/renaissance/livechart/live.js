/* The running day. ChartData (his PC's prices over his private link, else the last recorded session) -> KIT's day "live", in the shape of the recorded ones: KIT.snap('live', T),
   KIT.fine('live'), the candle reader, the levels and ATLAS's plan work on it unchanged. No drawing. Nothing here trades. Prices stay on this device.

   After kit.js:  <script src="today.js"> (or fetch today.json)  <script src="chartdata.js">  <script src="live.js">
     const L = LIVE.create({ today: window.NQ_TODAY });        more: base (folder of of_strip.json and replay/), files, link, fetch, storage, now, mono, setTimeout, clearTimeout: handed on to ChartData
     L.on((s) => { ... });   s = { id: 'live', why, date, T, last, mode, words, src, link, linkWhy, sym, rev, n, plan, first }
        why    'reset' a new day or a new picture: forget everything about 'live' | 'bar' a candle closed or got its contracts (rev grew) | 'tick' the price moved | 'age' only the words
        mode   'live' | 'delayed' (link lost, or the PC sees no new trade: price grey) | 'last' (closed, or no link: the last session)      words: for the head, as they are ("Live, 1 s ago")
        first  true while the first candle of the session is still open: there is a price, but no finished candle yet
     L.start(); L.now() = the newest second that may be shown, glides between two answers: call it every picture; L.stop(); L.link() ; L.data = the ChartData

   The day D = KIT.day('live') is ONE object that grows (never cache by its id alone, use D.rev):
     D.date '2026-12-28' (D.day is 'live')   D.t0 6 PM   D.t1 = now   D.tEnd 5 PM   D.rev   D.mode, D.words, D.src, D.sym
     D.bars       finished candles only. A finished candle never changes; only a candle that came without contracts (evening hours after midnight) gets them later
     KIT.snap().form   the open candle as the PC counts it, at every second that was heard. form.flow = { b, s, d, k0, f } what was bought and sold in it so far
     D.mins, D.fair    one-minute candles gathered from the answers, only whole ones; hours before the page was open have none, so they are NOT one per minute since 6 PM: use D.fairAt(T), not D.fair[i]
     D.fairFrom   the average price counts from here: the first candle with recorded contracts (6 PM, or midnight when the page was opened later)
     D.noPlan     null, or why ATLAS has no plan today (KIT.snap().atlas says it calmly) */
(function (root) {
  'use strict';
  const K = root.KIT, DL = root.DeskLogic, CR = root.CandleReader, PL = root.PLANNER, M = root.FrontModel, CD = root.ChartData, ID = 'live', BAR = 300, BK = 2, SLOTS = 276;
  const GRACE = 4, HEAR = 5, RUN = 1.6, KEY = 'olympus.nq.roll.v1';           // seconds: a candle without a later trade is closed this long after its end; a hole in the answers longer than HEAR breaks the minute; the clock runs on this far between answers
  const WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], noon = (d) => Date.parse(d + 'T12:00:00Z') / 1000, weekday = (d) => WD[new Date(noon(d) * 1000).getUTCDay()], r2 = (x) => Math.round(x * 100) / 100;
  const NAMES = { on: 'Overnight ', as: 'Asia ', lo: 'London ', or: "First half hour's " }, SAY = { on: 'the overnight ', as: 'the Asia ', lo: 'the London ', or: "the first half hour's " }, BOX = [['on', 0, 186], ['as', 24, 72], ['lo', 96, 132], ['or', 186, 192]];   // 5-minute slots since 6 PM, the planner's own

  /** one bar of ChartData -> one bar of the kit */
  function barOf(x) {
    const o = { t: x.t, o: x.o, h: x.h, l: x.l, c: x.c, v: x.v || 0, d: null, b: null, s: null, k0: null, f: null }; let n = 0, tot = 0; if (x.cells) for (const c of x.cells) { tot += c[1] + c[2]; if (c[1] + c[2]) n++; }
    if (n) { const C = x.cells.filter((c) => c[1] + c[2]), a = C[0][0], z = C[C.length - 1][0]; o.k0 = a; o.f = new Array(((z - a) / BK + 1) * 2).fill(0); o.b = o.s = 0; for (const c of C) { const i = (c[0] - a) / BK * 2; o.f[i] += c[1]; o.f[i + 1] += c[2]; o.b += c[1]; o.s += c[2]; } o.v = o.b + o.s; o.d = o.b - o.s; } return o;
  }

  /** the kit's day, but the open candle and the past seconds are what was heard, never a path made from a candle */
  class LiveDay extends M.Day {
    get t1() { return this.nowT; }
    at(T) {
      T = Math.min(T, this.nowT); if (this._c && this._c.T === T) return this._c; const B = this.bars, q = this.heard; let a = 0, b = B.length; while (a < b) { const m = (a + b) >> 1; if (B[m].t + BAR <= T) a = m + 1; else b = m; } const n = a; let form = null;
      a = 0; b = q.length; while (a < b) { const m = (a + b) >> 1; if (q[m].T <= T) a = m + 1; else b = m; } const s = q[a - 1];
      if (s && s.t <= T && T < s.t + BAR && !(n && B[n - 1].t >= s.t)) form = { t: s.t, o: s.o, h: s.h, l: s.l, c: s.c, v: s.v, d: null, b: null, s: null, f: null, forming: true, flow: a === q.length && this.open5 && this.open5.f ? this.open5 : null };
      return (this._c = { T, n, form, last: form ? form.c : n ? B[n - 1].c : this.first, lastT: T });
    }
    fairAt(T) { const F = this.fairLine; let a = 0, b = F.length; while (a < b) { const m = (a + b) >> 1; if (F[m][0] <= T) a = m + 1; else b = m; } if (T >= this.nowT && this.fairNow != null) return this.fairNow; return a ? F[a - 1][1] : null; }
    levelsAt(units, list) { const x = Object.create(this, { levels: { value: list }, mins: { value: units }, bars: { value: [] } }); return M.Day.prototype.makeLevels.call(x); }
  }

  // without a plan that fits, ATLAS's part says so and nothing else
  const atlas0 = DL.atlas; DL.atlas = (day, T) => day.noPlan ? { state: 'none', uid: 'none', lit: 0, steps: DL.STEPS.sr, part: 0, rec: null, answer: 'ATLAS has no plan for today.', need: day.noPlan, deal: 'Price and candles are not touched by that.' } : atlas0(day, T);

  function create(opts) {
    const O = opts || {}, today = () => O.today || root.NQ_TODAY || null, wallMs = O.now || (() => Date.now()), mono = O.mono || O.now || (() => root.performance.now()), subs = [];
    const PC = { server: 0, at: 0, lag: Infinity, behind: false, prev: [], acc: {}, epoch: '', files: {}, asks: 0, has: {} }, store = () => { try { return O.storage === undefined ? root.localStorage : O.storage; } catch (e) { return null; } };
    let D = null, st = null, ctx = null, FO = null, src = '', roll = null, min = null, units = [], sess = null, link0 = null, taken = {}, Tnow = 0;

    // ---------------- what the answers say besides ChartData's picture: the PC's clock, the session before, the last bars whole
    const net = O.fetch || ((u, o) => root.fetch(u, o));
    function tap(u, o) {
      const a = mono(); return Promise.resolve(net(u, o)).then((r) => ({ ok: r.ok, status: r.status, text: () => r.text(), json: () => r.json().then((j) => { try { peek(String(u), j, a); } catch (e) { /* only extra */ } return j; }) }));
    }
    function peek(u, j, a) {
      const f = /replay\/(\d{4}-\d\d-\d\d)\.json/.exec(u); if (f) PC.files[f[1]] = j; if (!/\/api\/chartlink\//.test(u) || !j || !j.ok || !isFinite(j.server_ms)) return; const z = mono();
      if (/\/bars/.test(u)) { if (j.building && j.fp && j.fp.rows) j.fp.rows.pop();             // still catching up: its newest row may be half a candle
        PC.asks++; PC.prev = (j.bars || []).concat(j.fp && j.fp.rows || []); return; }
      PC.next = { j, at: (a + z) / 2 }; if (j.epoch !== PC.epoch) { PC.epoch = j.epoch; PC.acc = {}; } for (const r of j.bars || []) { const q = PC.acc[r[0]] || (PC.acc[r[0]] = { m: {} }); q.r = r; for (const c of r[7] || []) q.m[c[0]] = c; }
    }

    /** the PC's clock and the bars of its last answer count only from the moment ChartData's picture holds that answer: between the two a candle could end with its last trades missing */
    function heard(s) {
      const N = PC.next; if (!N || Math.abs(N.j.last_ms / 1000 - s.asOf) > .002) return; PC.next = null; const j = N.j, t = j.server_ms / 1000, z = mono(); PC.has = {}; for (const r of j.bars || []) PC.has[r[0]] = 1; PC.behind = !!j.behind;
      if (t > PC.server || z - PC.at > 60000 || t < PC.server - 30) { if (t < PC.server - 30) PC.lag = Infinity; PC.server = t; PC.at = N.at; } PC.lag = Math.min(PC.lag, (j.server_ms - j.last_ms) / 1000);
    }

    // ---------------- the clock: never past what the PC has counted, never back, and a candle ends only when nothing can still be missing from it
    const clockPC = () => CD.wall(PC.server - (isFinite(PC.lag) ? PC.lag : 0));   // the PC's clock set right by the trades themselves: the freshest answer had the smallest gap (a PC clock that is off by minutes must not end a candle early)
    function calc() {
      if (!D) return 0; if (src !== 'link') return D.end; heard(st); const L = CD.wall(st.asOf), S = Math.max(clockPC(), L), quiet = (mono() - PC.at) / 1000; let t = PC.behind ? L : S + (st.link === 'ok' ? Math.min(Math.max(0, quiet), RUN) : 0); const B = Math.floor(L / BAR) * BAR + BAR;
      if (t >= B - .001 && (PC.behind || S < B + GRACE)) t = B - .001; return Math.min(t, B + BAR - 1, D.tEnd);
    }
    function now() { if (!D) return 0; const t = calc(); if (t > Tnow) { const was = Tnow; Tnow = D.nowT = t; D._c = {}; if (src === 'link' && D.open5 && t >= D.open5.t + BAR && was < D.open5.t + BAR) { closeOpen(); tell('bar'); } } return D.nowT; }

    // ---------------- a new day
    function reset(s) {
      src = s.src; const d0 = noon(s.day) - 43200, t0 = d0 - 21600, x = t0 + 18000; if (!root.FRONT_DATA[ID]) root.FRONT_DATA[ID] = { day: ID, bars: [{ t: t0, o: 1, h: 1, l: 1, c: 1 }] };
      D = K.day(ID); if (!(D instanceof LiveDay)) { delete D.t1; Object.setPrototypeOf(D, LiveDay.prototype); }
      sess = (today() && today().sessions || {})[s.day] || null; taken = {}; min = null; units = []; link0 = null; Tnow = 0;
      Object.assign(D, { day: ID, date: s.day, name: weekday(s.day), t0, d0, open: d0 + 34200, off: x - CD.wall(x), tEnd: t0 + 82800, end: 0, nowT: t0, step: 60, src, sym: s.sym || null, news: sess && sess.news || [], bars: [], mins: [], fair: [], fairLine: [], hi: -1e9, lo: 1e9, k0: null, rows: 0, flow0: null, fairNow: null, fairFrom: null, heard: [], open5: null, first: null, rev: (D.rev || 0) + 1, asks: PC.asks, slots: SLOTS, slot: new Int32Array(SLOTS).fill(-1), _c: {} });
      const old = before(s), T = today(), fits = !s.sym || !/\d/.test(s.sym) || !T || T.contract === s.sym;
      D.prev = old; D.close = old && old.close != null ? { name: old.name, px: old.close } : null; D.why = !sess ? 'Its levels for this session are not here yet.' : !fits ? "NQ moved to a new contract, so last night's levels do not fit." : !sess.prev.ok ? 'The prices of the session before are not complete, so its levels would be wrong.' : link0 && link0.day > sess.prev.day ? 'The prices of the session before are newer than its levels.' : null;
      root.CHART_HISTORY.days[ID] = { t0, base: 0, levels: [], med: null, bars: [] }; ctx = CR.ctx(ID); Object.assign(ctx, { t0, levels: [], med: sess && sess.med || null, bars: [], reads: [] });
      const X = root.DESK_DATA; for (const k of ['ema', 'sr', 'macd']) X.record[k][ID] = sess ? { ...sess.record[k], with: null } : null; X.line[ID] = null; root.FRONT_PLANS.doc.days[ID] = { mock: [], levels: [] }; D.raw = [];
      for (const q of ['_p', '_g', '_pl', '_desk']) D[q] = null; D.noPlan = D.why;
    }
    /** the session before: the evening file, or the PC's own bars when that file misses it, or nothing */
    function before(s) {
      const T = today(), sym = s.sym; if (roll || (sym && T && /\d/.test(sym) && T.contract !== sym)) return null; const ok = sess && sess.prev.ok, t0 = noon(s.day) - 43200 - 21600, by = {}; let rows = src === 'link' ? PC.prev : [];
      if (src === 'file') { const at = Object.keys(PC.files).concat(Object.keys(O.files || {}).map((f) => (/replay\/(\d{4}-\d\d-\d\d)/.exec(f) || [])[1]).filter(Boolean)).filter((d) => d < s.day).sort().pop(); rows = at ? (PC.files[at] || O.files[`replay/${at}.json`]).bars : []; }
      for (const r of rows) { const w = CD.wall(r[0]); if (w < t0) by[w] = r; } const W = Object.keys(by).map(Number).sort((a, b) => a - b), last = W.length ? CD.sessionOf(W[W.length - 1]) : null;
      if (last) { const a = noon(last) - 43200 + 34200, end = sess && sess.prev.want === last ? sess.prev.end : 960, G = W.filter((w) => w >= a && w < a - 34200 + end * 60), whole = G.length >= (end - 570) / 5 - 2 && G[G.length - 1] >= a - 34200 + end * 60 - BAR; if (whole) link0 = { day: last, name: weekday(last), high: Math.max(...G.map((w) => by[w][2])), low: Math.min(...G.map((w) => by[w][3])), close: by[G[G.length - 1]][4] }; }
      if (ok && !(link0 && link0.day > sess.prev.day)) return sess.prev; return link0;
    }

    // ---------------- one picture of ChartData
    function take(s, why) {
      if (!s) return; const was = st; st = s; if (s.src === 'link') heard(s);
      if (why === 'age' && D && was) { D.mode = s.mode; D.words = s.words; pulse(); now(); return tell('age'); }
      const rolled = D && src === 'link' && s.src === 'link' && D.date === s.day && D.sym && s.sym && D.sym !== s.sym, last = s.bars[s.bars.length - 1];
      if (rolled) { roll = { day: s.day, sym: s.sym, from: last.t, own: true }; try { store().setItem(KEY, JSON.stringify({ day: roll.day, sym: roll.sym, from: roll.from })); } catch (e) { /* only for the next opening */ } }
      const other = D && src === 'link' && !D.sym && /\d/.test(s.sym || '') && today() && today().contract !== s.sym, fresh = !D || rolled || other || D.date !== s.day || src !== s.src; if (fresh) { if (!rolled) { roll = null; if (s.src === 'link') try { const r = JSON.parse(store().getItem(KEY) || 'null'); if (r && r.day === s.day && r.sym === s.sym) roll = { ...r, own: false }; } catch (e) { /* none */ } } reset(s); }
      if (!D.sym && s.sym) D.sym = s.sym; D.mode = s.mode; D.words = s.words; let list = s.bars.filter((b) => b.t >= D.t0 && b.t < D.tEnd);
      if (fresh && !roll && s.src === 'link' && today() && /\d/.test(s.sym || '') && today().contract !== s.sym) {   // the contract changed before this device looked: his PC's old candles do not say which one they are, only the step does
        let at = 0, big = .005; list.forEach((b, i) => { const q = i ? Math.max(Math.abs(b.c - list[i - 1].c), Math.abs(b.o - list[i - 1].c)) / b.c : 0; if (q > big) { big = q; at = b.t; } }); if (at) roll = { day: s.day, sym: s.sym, from: at, own: false }; }
      if (roll) { list = list.filter((b) => b.t > roll.from); const q = PC.acc[roll.from + D.off]; if (roll.own && q) { const r = q.r; list.unshift({ t: roll.from, o: r[1], h: r[2], l: r[3], c: r[4], v: r[5], cells: Object.values(q.m).sort((a, b) => a[0] - b[0]) }); } }   // never one candle, one level or one path of two contracts
      if (!list.length) return; const z = list[list.length - 1]; let grew = false; if (D.first == null) { D.first = list[0].o; D.opened = !D.close; if (D.opened) D.close = { name: list[0].t === D.t0 ? '6 PM' : K.clock(list[0].t), px: D.first, open: true }; }
      if (src !== 'link') { D.end = z.t + BAR; Tnow = D.nowT = D.end; grew = fill(list); D.open5 = null; }
      else {
        const o5 = D.open5; let seen = 0; if (o5 && z.t > o5.t && !PC.has[o5.t + D.off] && PC.asks === D.asks) list = list.filter((b) => b.t !== o5.t);   // the link was lost in this candle and its rest is not here yet: wait for it
        else if (o5 && z.t > o5.t) { seen = o5.t; const own = list.find((b) => b.t === o5.t); if (own) D.open5 = barOf(own); minuteEnd(own && own.c); } const done = calc() >= z.t + BAR;
        grew = fill(list.slice(0, -1), seen); if (!(D.bars.length && D.bars[D.bars.length - 1].t >= z.t)) { D.open5 = barOf(z); hear(s); D.asks = PC.asks; } const t = calc(); if (t > Tnow) Tnow = D.nowT = t; else D.nowT = Tnow; D._c = {}; if (done && D.open5) { closeOpen(); grew = true; }
      }
      D._c = {}; look(fresh || grew); tell(fresh ? 'reset' : grew ? 'bar' : 'tick');
    }
    /** finished candles: new ones, and contracts for those that came without. true = something changed */
    function fill(list, seen) {
      let add = false, all = false; for (const x of list) { const i = D.slot[(x.t - D.t0) / BAR], b = i >= 0 ? D.bars[i] : null; if (b) { if (b.sure || !x.cells || !x.cells.length) continue; const o = barOf(x); if (!o.f || (b.f && o.v <= b.v)) continue; Object.assign(b, o); all = true; } else { const o = barOf(x); o.sure = seen === o.t && !PC.behind && !!PC.has[o.t + D.off]; if (D.bars.length && D.bars[D.bars.length - 1].t > o.t) all = true; D.bars.push(o); D.slot[(o.t - D.t0) / BAR] = D.bars.length - 1; add = true; if (!all) read(D.bars.length - 1); } }
      if (all) { D.bars.sort((a, b) => a.t - b.t); D.slot.fill(-1); D.bars.forEach((b, i) => { D.slot[(b.t - D.t0) / BAR] = i; }); ctx.bars = []; ctx.reads = []; D.bars.forEach((b, i) => read(i)); }
      if (add || all) { if (D.open5 && D.bars[D.bars.length - 1].t >= D.open5.t) D.open5 = null; settle(all); } return add || all;
    }
    function closeOpen() { const o = D.open5; if (!o) return; minuteEnd(o.c); D.open5 = null; o.sure = true; D.bars.push(o); D.slot[(o.t - D.t0) / BAR] = D.bars.length - 1; read(D.bars.length - 1); settle(false); look(true); }
    /** the candle reader reads candle i from candles 0..i and the levels known when it opened */
    function read(i) {
      const b = D.bars[i], L = [], p = D.prev, add = (id, name, px, slot) => L.push({ id, name, px, from: D.t0 + slot * BAR }); if (p) { add('pdh', p.name + "'s high", p.high, 0); add('pdl', p.name + "'s low", p.low, 0); }
      for (const [id, a, z] of BOX) { const x = box(a, z, i); if (x) { add(id + 'h', SAY[id] + 'high', x[0], z); add(id + 'l', SAY[id] + 'low', x[1], z); } } if (sess && sess.week && sess.week.ok && D.prev === sess.prev) { add('pwh', "last week's high", sess.week.high, 0); add('pwl', "last week's low", sess.week.low, 0); }
      const m = D.mins.find((q) => q.t === b.t + 240 && !q.open); ctx.levels = L; ctx.bars[i] = { t: b.t, o: b.o, h: b.h, l: b.l, c: b.c, m1: m ? Math.sign(m.c - m.o) : null, ...(b.f ? { b: b.b, s: b.s } : {}) }; ctx.reads[i] = CR.read(ctx, i);
    }
    /** high and low of slots a..z once they are over and at most two candles are missing */
    function box(a, z, i) { if (D.bars[i].t < D.t0 + (z - 1) * BAR) return null; let h = -Infinity, l = Infinity, n = 0; for (let s = a; s < z; s++) { const k = D.slot[s]; if (k < 0 || k > i) continue; h = Math.max(h, D.bars[k].h); l = Math.min(l, D.bars[k].l); n++; } return n >= Math.max(2, z - a - 2) ? [h, l] : null; }
    /** after a candle ended or changed: price rows, contracts by price, the average line */
    function settle(redo) {
      D.rev++; for (const q of ['_p', '_g', '_pl']) D[q] = null; const B = D.bars; D.flow0 = (B.find((b) => b.f) || {}).t || null; range(); refine(); if (redo) units = [];
      // the average price paid, from the first candle with contracts on, as long as none is missing after it
      let pv = 0, sv = 0; D.fairLine = []; D.fairFrom = null; for (const b of B) { if (!b.f) { if (src !== 'link' && b.v) { pv += (b.h + b.l + b.c) / 3 * b.v; sv += b.v; } if (D.fairFrom != null) D.fairLine.push([b.t + BAR, pv / sv]); continue; } if (D.fairFrom == null) D.fairFrom = b.t; for (let j = 0; j < b.f.length; j += 2) { const v = b.f[j] + b.f[j + 1]; pv += (b.k0 + j + .875) * v; sv += v; } D.fairLine.push([b.t + BAR, pv / sv]); } D._pv = pv; D._sv = sv;
    }
    function range() {
      const b0 = D.open5, B = b0 ? D.bars.concat(b0) : D.bars; let h = -1e9, l = 1e9, a = 1e9, z = -1e9; for (const b of B) { h = Math.max(h, b.h); l = Math.min(l, b.l); if (b.f && b !== b0) { a = Math.min(a, b.k0); z = Math.max(z, b.k0 + b.f.length); } } D.hi = h; D.lo = l;
      if (D.k0 == null || l < D.k0 || a < D.k0 || Math.max(h, z) > D.k0 + D.rows * BK) { D.k0 = Math.floor(Math.min(l, a) / BK) * BK - 40; D.rows = Math.ceil((Math.max(h, z) - D.k0) / BK) + 21; D._p = null; }
    }
    /** KIT.fine('live') hands out one object: keep it filled */
    function refine() {
      if (!FO) FO = K.fine(ID); const R = D.bars.filter((b) => b.f), n = R.length; let k = 0; for (const r of R) k += r.f.length / 2; Object.assign(FO, { step: BK, n, t: new Float64Array(n), p0: new Float64Array(n), at: new Uint32Array(n), len: new Uint32Array(n), b: new Uint16Array(k), s: new Uint16Array(k), max: 0 }); k = 0;
      R.forEach((r, i) => { FO.t[i] = r.t; FO.p0[i] = r.k0; FO.at[i] = k; FO.len[i] = r.f.length / 2; for (let j = 0; j < r.f.length; j += 2, k++) { FO.b[k] = r.f[j]; FO.s[k] = r.f[j + 1]; FO.max = Math.max(FO.max, r.f[j] + r.f[j + 1]); } });
    }

    // ---------------- every answer: the second that was heard, and the minute it belongs to
    function hear(s) {
      const T = CD.wall(s.asOf), b = D.open5, q = D.heard, p = q[q.length - 1], srv = clockPC(); if (T < b.t || T >= b.t + BAR) return;   // (after a roll the first answers may still speak of the old candle)
      if (b.c !== s.last) { b.c = s.last; b.h = Math.max(b.h, s.last); b.l = Math.min(b.l, s.last); }
      if (!min) min = { srv, gap: srv }; pulse(); const m0 = Math.floor(T / 60) * 60, same = p && p.t === b.t;
      if (!(same && p.T === T && p.c === b.c && p.v === b.v)) { if (p && p.T >= T) q.pop(); q.push({ T, t: b.t, o: b.o, h: b.h, l: b.l, c: b.c, v: b.v }); }
      const up = !same || b.h > p.h ? b.h : b.c, dn = !same || b.l < p.l ? b.l : b.c, dv = same ? b.v - p.v : b.v, x = min.x;
      if (x && x.t === m0) { x.h = Math.max(x.h, up, b.c); x.l = Math.min(x.l, dn, b.c); x.c = b.c; x.v += dv; }
      else { minuteEnd(); const o = m0 === b.t ? b.o : b.c, y = { t: m0, o, h: Math.max(up, o, b.c), l: Math.min(dn, o, b.c), c: b.c, v: dv, open: true, bad: m0 < min.gap - (m0 === b.t ? HEAR : 1) }; min.x = y; if (!y.bad) { D.mins.push(y); D.fair.push(null); } }
      let pv = D._pv || 0, sv = D._sv || 0; if (b.f) for (let j = 0; j < b.f.length; j += 2) { const v = b.f[j] + b.f[j + 1]; pv += (b.k0 + j + .875) * v; sv += v; } D.fairNow = sv && (D.fairFrom != null || b.f) ? pv / sv : null; if (D.fairFrom == null && b.f) D.fairFrom = b.t; if (!min.x.bad && D.mins.length) D.fair[D.fair.length - 1] = D.fairNow; else drop();
      D.hi = Math.max(D.hi, b.h); D.lo = Math.min(D.lo, b.l);
    }
    function drop() { const i = D.mins.length - 1; if (i >= 0 && min && D.mins[i] === min.x) { D.mins.pop(); D.fair.pop(); } }
    function minuteEnd(c) { if (!min || !min.x) return; const x = min.x; if (c != null && x.t % BAR === 240) { x.c = c; x.h = Math.max(x.h, c); x.l = Math.min(x.l, c); } if (x.bad) drop(); delete x.open; min.x = null; }
    /** a hole in the answers: the minutes it touches are never drawn */
    function pulse() { const srv = clockPC(); if (!min || src !== 'link') return; if (srv - min.srv > HEAR) { if (min.x && min.srv < min.x.t + 60) min.x.bad = true; min.gap = srv; } if (srv > min.srv) min.srv = srv; }

    // ---------------- levels and ATLAS
    function look(bar) {
      const L = [], p = D.prev, add = (id, name, px, from, side) => L.push({ id, name, px, from, side }), n = D.bars.length, o5 = D.open5; if (p) { add('pdh', p.name + "'s high", p.high, D.t0, 'above'); add('pdl', p.name + "'s low", p.low, D.t0, 'below'); }
      if (n) for (const [id, a, z] of BOX) { const x = box(a, z, n - 1); if (x) { add(id + 'h', NAMES[id] + 'high', x[0], D.t0 + z * BAR, 'above'); add(id + 'l', NAMES[id] + 'low', x[1], D.t0 + z * BAR, 'below'); } }
      const i9 = D.slot[(D.open - D.t0) / BAR], b9 = i9 >= 0 ? D.bars[i9] : o5 && o5.t === D.open ? o5 : null; if (b9) add('open', 'The open', b9.o, D.open, null);
      while (units.length && units[units.length - 1].tmp) units.pop(); if (bar || !units.length) { units = []; const by = {}; for (const m of D.mins) if (!m.open) (by[Math.floor(m.t / BAR) * BAR] = by[Math.floor(m.t / BAR) * BAR] || []).push(m); for (const b of D.bars) { const u = by[b.t]; if (u && u.length === 5) units.push(...u); else units.push({ t: b.t + BAR - 1, h: b.h, l: b.l }); } }   // without minutes a level counts as broken when the candle ended
      if (o5) units.push({ t: Math.floor(D.nowT / 60) * 60, h: o5.h, l: o5.l, tmp: true }); const R = D.levelsAt(units, L).filter((l) => l.id !== 'pdc' || !D.opened); for (const l of R) { if (l.taken == null) continue; const k = l.id + l.px; if (taken[k] == null || taken[k] > l.taken) taken[k] = l.taken; l.taken = taken[k]; } D.levels = R; 
      plan(bar);
    }
    function plan(bar) {
      const doc = root.FRONT_PLANS.doc, n = D.bars.length, o5 = D.open5, slot = n ? (D.bars[n - 1].t - D.t0) / BAR + 1 : 0; D.noPlan = D.why || (roll ? 'NQ moved to a new contract today, so its levels do not fit.' : slot - n > 2 || (n && D.bars[0].t > D.t0 + 600) ? 'Some candles of this session are missing, so its levels would be wrong.' : null);
      if (D.noPlan) { doc.days[ID] = { mock: [], levels: [] }; D.raw = []; D._pl = null; return; }
      const open = D.raw.some((m) => m.steps[m.steps.length - 1].s === 'on'), key = n + ':' + (o5 ? o5.t : 0) + (open && o5 ? ':' + o5.h + ':' + o5.l : ''); if (!bar && key === D._plk) return; D._plk = key;
      const B = D.bars.map((b) => [b.t + D.off, b.o, b.h, b.l, b.c]); if (o5) B.push([o5.t + D.off, o5.o, o5.h, o5.l, o5.c]); if (!B.length) return;
      const T0 = D.bars.length && D.bars[0].t === D.t0 ? D.bars[0].o : D.first; root.DESK_DATA.line[ID] = [T0, Math.round(sess.vix.close / 100 / Math.sqrt(252) * T0 * 1e4) / 1e4, sess.vix.close];
      const ones = () => D.mins.filter((m) => !m.open).map((m) => [m.t + D.off, m.o, m.h, m.l, m.c]);
      const S = PL.session(sess.plan.ctx, B, (O.typ || sess.plan.typ), { now: D.nowT + D.off, ones: ones() }); D.raw = S.mock; let at1 = null; const f0 = o5 ? o5.t + D.off : 0;
      const mock = S.mock.map((m) => { const z = m.steps[m.steps.length - 1]; if (z.s === 'on') return { ...m, steps: m.steps.concat({ t: D.tEnd + D.off + 86400, s: 'won', c: 'won.open', x: z.e, usd: 0 }) };   // a running trade has no end yet: far away, so nothing can show it
        if (o5 && z.t === f0 + 1 && /^(won|lost)$/.test(z.s) && !m.steps.some((q) => q.c === 'on')) {   // opened and over inside this very candle: the planner keeps one step for that moment, so its entry is read from the candle's opening price
          const sg = m.steps.find((q) => q.c === 'signal'), I = at1 || (at1 = PL.session(sess.plan.ctx, B.slice(0, -1).concat([[f0, o5.o, o5.o, o5.o, o5.o]]), (O.typ || sess.plan.typ), { now: f0 + 1, ones: ones() }).mock), w = I.find((q) => q.kind === m.kind && q.side === m.side && q.steps.some((x) => x.c === 'on' && x.t === z.t) && (!sg || q.steps.some((x) => x.c === 'signal' && x.t === sg.t)));
          if (w) return { ...m, steps: m.steps.slice(0, -1).concat(w.steps.find((x) => x.c === 'on'), { ...z, t: f0 + BAR }) }; }
        if (o5 && z.t === f0 + 1 && /\.(stop|be|target)$/.test(z.c)) return { ...m, steps: m.steps.slice(0, -1).concat({ ...z, t: f0 + BAR }) }; return m; });   // the record books an exit when that candle ends
      doc.days[ID] = { mock, levels: S.levels }; D._pl = null; D._desk = {}; for (const k of ['ema', 'sr', 'macd']) root.DESK_DATA.record[k][ID].with = null;
      for (const m of mock) { const z = m.steps[m.steps.length - 1], on = m.steps.find((q) => q.c === 'on'); if (!on || z.c === 'won.open' || !/^(won|lost)$/.test(z.s)) continue;
        const dr = m.side === 'long' ? 1 : -1, r = sess.record[m.kind], u = z.usd - (/target$/.test(z.c) ? 5.5 : 10), k = /target$/.test(z.c) ? 'goal' : /stop$/.test(z.c) ? 'exit' : /be$/.test(z.c) ? 'even' : 'other'; root.DESK_DATA.record[m.kind][ID].with = { ...r, n: r.n + 1, won: r.won + (u > 0), avg: r2((r.oldSum + r.newSum + u) / (r.n + 1)), [k]: r[k] + 1, new: [r.new[0] + 1, r2((r.newSum + u) / (r.new[0] + 1))] };
        if (/target$/.test(z.c)) { const p = D.P.day(ID, z.t).find((q) => q.id === m.id), h = D.heard.find((q) => q.T > on.t - 1 - D.off && q.T < z.t - D.off && (dr > 0 ? q.h >= on.tg : q.l <= on.tg)); if (p && h && z.t - D.off - h.T <= BAR) { const t = DL.trade(D, D.plan(p)); t.touch = Math.floor(h.T / 60) * 60; t.out = Math.ceil(h.T); } } }
    }
    let snapN = -1; function tell(why) {
      if (why === 'reset' || (why === 'bar' && D.bars.length === snapN)) K.snap(ID, Math.max(D.t0, D.nowT - 61));   // KIT keeps its last snapshot for the running minute: make it look again
      snapN = D.bars.length; const s = state(why); subs.slice().forEach((f) => { try { f(s); } catch (e) { root.console && root.console.error(e); } });
    }
    const state = (why) => D && { id: ID, why: why || '', date: D.date, T: D.nowT, last: D.at(D.nowT).last, mode: D.mode, words: D.words, src, link: st.link, linkWhy: st.linkWhy, sym: D.sym, rev: D.rev, n: D.bars.length, plan: !D.noPlan, first: !D.bars.length };

    const data = O.data || CD.create({ ...O, fetch: tap }); data.subscribe(take);
    return { id: ID, data, on(f) { subs.push(f); if (D) f(state('reset')); return () => { const i = subs.indexOf(f); if (i >= 0) subs.splice(i, 1); }; }, start: () => data.start(), stop: () => data.stop(), now, state: () => state(), link: () => data.link(), day: () => D };
  }
  root.LIVE = { create, ID, LiveDay, barOf };
})(typeof window !== 'undefined' ? window : globalThis);
