/* What happens next, part 1: the numbers. No drawing. Works in a page (window.NextLogic) and in node.
   Data: hist.js (window.NEXT_HIST, made by build_hist.py; the definitions are in its header and in README.md).
     const H = NextLogic.open(NEXT_HIST)
     H.query('onh', { day: '2026-12-23', hour: 9, fast: true })   counts of past first touches BEFORE that day, and the same for random prices
     const D = H.day(frontModelDay)                               the day's own ten levels and their first touches
     H.now(D, T, pick)                                            what is going on at second T, from what was known at T
     H.pace(D, T)  H.next(D, T)  H.sample(y, idx, share, 48)      replay speed, the next first touch, the threads that are drawn */
(function (root) {
  'use strict';
  const AB = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#%()*+,-./:;=?@[]^_{|}', IX = new Int16Array(128).fill(-1); for (let i = 0; i < AB.length; i++) IX[AB.charCodeAt(i)] = i;
  const KINDS = ['pdh', 'pdl', 'ash', 'asl', 'loh', 'lol', 'onh', 'onl', 'orh', 'orl'], RANK = { pd: 5, on: 4, or: 3, lo: 2, as: 1 }, HOUR = 3600, HOLD = 600, MIN = 30;
  const KIND = { pdh: "the day before's high", pdl: "the day before's low", ash: 'the Asia high', asl: 'the Asia low', loh: 'the London high', lol: 'the London low', onh: 'the overnight high', onl: 'the overnight low', orh: "the first half hour's high", orl: "the first half hour's low" };
  const KNOWN = { pd: 0, as: 72, lo: 132, on: 186, or: 192 };                    // slot of the session (5 minutes each, 0 = 6 PM) from which the level is known
  const BOX = { as: [24, 72], lo: [96, 132], on: [0, 186], or: [186, 192] };      // the candles a box level is made of
  const rank = (id) => RANK[id.slice(0, 2)], up = (id) => id[2] === 'h';
  const hourName = (h) => { const n = (x) => x % 12 || 12, a = h < 12 ? 'AM' : 'PM', b = (h + 1) % 24 < 12 ? 'AM' : 'PM', z = (h + 1) % 24; return (h === 0 ? 'midnight' : h === 12 ? 'noon' : n(h) + (a === b && z !== 0 && z !== 12 ? '' : ' ' + a)) + ' to ' + (z === 0 ? 'midnight' : z === 12 ? 'noon' : n(z) + ' ' + b); };

  function open(D) {
    const day0 = D.d0, serial = new Int32Array(D.sessions); serial[0] = day0; for (let i = 1; i < D.sessions; i++) serial[i] = serial[i - 1] + IX[D.dd.charCodeAt(i - 1)];
    const dates = Array.from(serial, (d) => new Date(d * 864e5).toISOString().slice(0, 10)), at = new Map(dates.map((d, i) => [d, i])), K = {};
    const n2 = (s, p) => IX[s.charCodeAt(p)] * 85 + IX[s.charCodeAt(p + 1)], n3 = (s, p) => n2(s, p) * 85 + IX[s.charCodeAt(p + 2)];
    const path = (s, p, y, o) => { let v = 0; for (let k = 0; k < 13; k++) { v += n2(s, p + k * 2) - 3612; y[o + k] = v / 4; } };
    /** kind -> typed arrays. s = session index, slot = the touching candle, y = 13 distances to the level, + = past it: the touching candle's close, then every 5 minutes for an hour */
    function kind(id) {
      if (K[id]) return K[id]; const q = D.kinds[id], e = q.e, r = q.r, n = e.length / 35, m = r.length / 34, o = { id, n, up: up(id), s: new Uint16Array(n), slot: new Uint16Array(n), px: new Float64Array(n), size: new Float32Array(n), y: new Float32Array(n * 13),
        rn: m, rs: new Uint16Array(m), rday: new Uint16Array(m), rslot: new Uint16Array(m), rsize: new Float32Array(m), ry: new Float32Array(m * 13), info: { sessions: q.sessions, past_already: q.past_already, untouched: q.untouched, nohour: q.nohour } };
      for (let i = 0; i < n; i++) { const p = i * 35; o.s[i] = n2(e, p); o.slot[i] = n2(e, p + 2); o.px[i] = n3(e, p + 4) / 4; o.size[i] = n2(e, p + 7) / 100; path(e, p + 9, o.y, i * 13); }
      for (let i = 0; i < m; i++) { const p = i * 34; o.rs[i] = n2(r, p); o.rday[i] = n2(r, p + 2); o.rslot[i] = n2(r, p + 4); o.rsize[i] = n2(r, p + 6) / 100; path(r, p + 8, o.ry, i * 13); }
      return (K[id] = o);
    }
    const hourOf = (slot) => Math.floor(18 + slot * 5 / 60) % 24, isFast = (z) => z >= D.fast;
    const before = (day) => { if (at.has(day)) return at.get(day); let i = 0; while (i < dates.length && dates[i] < day) i++; return i; };   // how many recorded sessions lie before this day
    const cut = (day) => { const i = D.cuts.indexOf(day); if (i >= 0) return i; if (day > D.to) return D.cuts.length; throw Error('no random counts for ' + day); };

    /** f = { day: the shown day (only sessions before it count), hour: 0..23 or null, fast: true or false }. one hour later: past or back; the same for random prices */
    function query(id, f) {
      const k = kind(id), lim = before(f.day), idx = [], ends = []; let past = 0;
      for (let i = 0; i < k.n; i++) { if (k.s[i] >= lim) break; if (f.hour != null && hourOf(k.slot[i]) !== f.hour) continue; if (f.fast && !isFast(k.size[i])) continue; idx.push(i); const y = k.y[i * 13 + 12]; ends.push(y); if (y > 0) past++; }
      const c = D.rnd[id][cut(f.day)]; let bn = 0, bp = 0; for (let j = 0; j < c.length; j += 4) if ((f.hour == null || c[j] === f.hour) && (!f.fast || c[j + 1])) { bn += c[j + 2]; bp += c[j + 3]; }
      const n = idx.length, p = n ? past / n : 0, b = bn ? bp / bn : 0, enough = n >= MIN && bn >= MIN, gap = (p - b) * 100, luckGap = n ? 2.8 * Math.sqrt(Math.max(.01, b * (1 - b)) * (1 / n + 1 / Math.max(1, bn / 8))) * 100 : 100;   // 2.8 and not 2: ten kinds of level are looked at. bn / 8: random tries share their days
      ends.sort((x, y) => x - y); const q = (u) => { if (!n) return 0; const x = u * (n - 1), i = Math.floor(x); return ends[i] + (ends[Math.min(n - 1, i + 1)] - ends[i]) * (x - i); };
      const mv = ends.map(Math.abs).sort((x, y) => x - y);
      return { id, f, n, past, back: n - past, idx, pct: p * 100, base: { n: bn, past: bp, pct: b * 100 }, enough, gap, luckGap, luck: Math.abs(gap) <= luckGap, q10: q(.1), q25: q(.25), q50: q(.5), q75: q(.75), q90: q(.9), move: n ? (mv[(n - 1) >> 1] + mv[n >> 1]) / 2 : 0, since: D.since };
    }
    /** the random twins of a query: one random price for each real touch, for drawing only (the counts use every random price) */
    function twins(id, f) { const k = kind(id), lim = before(f.day), out = []; for (let i = 0; i < k.rn; i++) { if (k.rs[i] >= lim) break; if (k.rday[i] >= lim || (f.hour != null && hourOf(k.rslot[i]) !== f.hour) || (f.fast && !isFast(k.rsize[i]))) continue; out.push(i); } return out; }
    /** the middle path and the middle half of a set of cases at every 5 minutes */
    function middle(y, idx) { const n = idx.length, o = []; for (let k = 0; k < 13; k++) { const v = idx.map((i) => y[i * 13 + k]).sort((a, b) => a - b), q = (u) => { const x = u * (n - 1), i = Math.floor(x); return v[i] + (v[Math.min(n - 1, i + 1)] - v[i]) * (x - i); }; o.push(n ? [q(.25), q(.5), q(.75)] : [0, 0, 0]); } return o; }

    // ---------------------------------------------------------------- the shown day
    /** the ten levels of a FrontModel day and their first touches. Every field with a time in it is only to be shown from that time on. */
    function day(M) {
      const L = [], norm = D.norm[M.day] || [], raw = M.P ? M.P.levels(M.day) : []; if (!raw.length) throw Error('no levels for ' + M.day); const close = M.d0 + 17 * HOUR;
      for (const id of KINDS) {
        const l = raw.find((x) => x.id === id); if (!l) continue; const u = up(id), from = l.k - M.off, i0 = M.bars.findIndex((b) => b.t >= from), first = M.bars[i0]; if (!first) continue; const px = drawn(M, id, l.px);
        const e = { id, up: u, px, file: l.px, from, name: l.name.replace(/^the /, ''), said: l.name, rank: rank(id), t: null, tm: null, tt: null, tc: null, te: null, y: null, end: null, size: null, gone: false, first: first.t };
        if (u ? first.o >= px : first.o <= px) { e.gone = true; L.push(e); continue; }
        let i = i0; while (i < M.bars.length && !(u ? M.bars[i].h >= px : M.bars[i].l <= px)) i++;
        if (i < M.bars.length) { const b = M.bars[i], s = Math.round((b.t - M.t0) / 300); e.t = b.t; e.tc = b.t + 300; e.te = e.tc + HOUR; e.late = e.te > close; e.slot = s; e.hour = hourOf(s); e.size = norm[s] ? (b.h - b.l) / norm[s] : null; e.fast = e.size != null && isFast(e.size);
          const m = M.mins.find((q) => q.t >= b.t && (u ? q.h >= px : q.l <= px)); e.tm = m && m.t < e.tc ? m.t : b.t; e.tt = Math.min(e.tm + 60, e.tc);                    // tm = the minute it traded there (for words). tt = the second the drawn candle gets there
          for (let k = 1; k < 60; k++) { const f = M.at(e.tm + k).form; if (f && f.t === b.t && (u ? f.h >= px : f.l <= px)) { e.tt = e.tm + k; break; } }
          e.y = []; for (let k = 0; k <= 12; k++) { const q = M.bars[i + k]; e.y.push(q && q.t === b.t + k * 300 ? (q.c - px) * (u ? 1 : -1) : null); } e.end = e.y[12]; }
        L.push(e);
      }
      const o = { M, day: M.day, levels: L, norm, close }; o.touches = L.filter((e) => e.tt != null).sort((a, b) => a.tt - b.tt || b.rank - a.rank); return o;
    }
    /** a box level is read off the candles that are drawn (from 9:30 AM on Dec 22 and 23 they are NQ, the planner's file is MNQ: half a point apart). Anything further off than 2.5 points stays as the planner has it */
    function drawn(M, id, px) { const w = BOX[id.slice(0, 2)]; if (!w) return px; const u = up(id); let v = null; for (const b of M.bars) { const s = (b.t - M.t0) / 300; if (s >= w[0] && s < w[1]) v = v == null ? (u ? b.h : b.l) : u ? Math.max(v, b.h) : Math.min(v, b.l); } return v != null && Math.abs(v - px) <= 2.5 ? v : px; }
    /** the normal 5-minute range at T (middle of the 60 sessions before) */
    const normal = (o, T) => { const s = Math.floor((T - o.M.t0) / 300); for (let k = 0; k < 40; k++) for (const j of [s - k, s + k]) if (o.norm[j]) return o.norm[j]; return 20; };
    /** NQ was already past the level when it could first be touched. Known from the second after that opening trade */
    const past = (e, T) => e.gone && T > e.first;
    /** at second T, from what was known at T: { e: the level, phase, gap, near, also, others, live }. phase: far | near | touch | run | done | late | gone | early | none.
        The newest touch holds the stage for its hour and ten minutes more. Hours of older touches that still run are in .others, levels touched by the same candle in .also.
        near = one and a half usual candles away; a level that was already near stays near up to two (stay = its id), so that the fan does not flicker */
    function now(o, T, pick, stay) {
      const last = Math.round(o.M.at(T).last * 4) / 4, known = o.levels.filter((e) => e.from <= T), N = normal(o, T), dist = (e) => (e.up ? e.px - last : last - e.px), over = T >= o.M.t1 - 1, tooLate = T >= o.close - HOUR;   // + = still to go. over = the recording ends here. tooLate = no full hour left before 5 PM
      const near = (e) => !over && !tooLate && Math.max(0, dist(e)) <= (e.id === stay ? 2 : 1.5) * N, hit = (e) => e.tt != null && e.tt <= T, phase = (e) => (e.from > T ? 'early' : past(e, T) ? 'gone' : !hit(e) ? (near(e) ? 'near' : 'far') : e.late ? 'late' : T < e.tc ? 'touch' : T < e.te ? 'run' : 'done');
      const open = known.filter((e) => !past(e, T) && !hit(e)).sort((a, b) => dist(a) - dist(b)), ran = o.touches.filter((e) => e.tt <= T && !e.late), best = (L) => L.slice().sort((a, b) => b.tc - a.tc || b.rank - a.rank)[0], s = best(ran);
      const out = (e, x) => { const f = e ? phase(e) : 'none', live = !!e && (['near', 'touch', 'run', 'done'].includes(f) || (!!x.picked && f === 'far')); return Object.assign({ e, phase: f, gap: e ? dist(e) : 0, N, last, over, open, known, ran, live, also: e && hit(e) ? ran.filter((q) => q !== e && q.tc === e.tc) : [], others: over ? [] : ran.filter((q) => q !== e && T < q.te).sort((a, b) => b.tc - a.tc || b.rank - a.rank), main: null }, x); };
      const top = !over && s && T < s.te + HOLD ? s : null, closest = stay && open.find((e) => e.id === stay && near(e) && dist(e) - dist(open[0]) < .55 * N) || open[0] || null;
      if (pick) { const e = o.levels.find((x) => x.id === pick); if (e && e.from <= T) return out(e, { picked: true, main: top || (closest && near(closest) ? closest : null) }); }
      return top ? out(top, {}) : out(closest, {});
    }
    /** how fast the replay runs, only from what is known at that second: slow near a level and while an hour is counted, quick when nothing is near */
    function pace(o, T) { const s = now(o, T, null); return s.phase === 'touch' ? .3 : s.phase === 'run' ? .85 : s.phase === 'done' ? 1.4 : s.phase === 'near' ? Math.min(1, Math.max(.34, .34 + .5 * Math.max(0, s.gap) / s.N)) : s.phase === 'far' ? Math.min(3.2, Math.max(1, .9 * s.gap / s.N - .35)) : 3.2; }
    /** "Next touch": the next first touch after T. to = where to jump (four minutes before it, never backwards), null = it is so close that the day simply plays on */
    function next(o, T) { const e = o.touches.find((x) => x.tt > T && !x.late); return e ? { e, to: e.tt - 240 > T ? Math.max(e.from, e.tt - 240) : null } : null; }
    /** which cases are drawn as clear threads: at most m real days, spread evenly from the worst to the best hour, split past / back exactly like the count (share = part that went past) */
    function sample(y, idx, share, m) {
      const n = idx.length; if (!n) return []; if (n <= m) return idx.slice(); const end = (i) => y[i * 13 + 12], A = idx.filter((i) => end(i) > 0).sort((a, b) => end(a) - end(b)), B = idx.filter((i) => end(i) <= 0).sort((a, b) => end(a) - end(b)); let a = Math.min(A.length, Math.round(m * share)); const b = Math.min(B.length, m - a); a = Math.min(A.length, m - b);
      const even = (L, k) => Array.from({ length: k }, (_, i) => L[Math.floor((i + .5) / k * L.length)]); return even(B, b).concat(even(A, a));
    }
    return { D, dates, kind, query, twins, middle, day, now, next, pace, past, sample, normal, hourOf, isFast, before, MIN, HOLD };
  }
  const api = { open, KINDS, KIND, KNOWN, rank, up, hourName, HOUR, HOLD, MIN }; root.NextLogic = api; if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
