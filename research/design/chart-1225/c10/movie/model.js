/* The numbers of one session, as known at any second T (New York wall time as unix seconds). No screen, no future: every function takes T. */
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(); else root.FilmModel = make(); })(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MO = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const two = (n) => ('0' + n).slice(-2);
  const clock = (t, short) => { const m = Math.floor((((t % 86400) + 86400) % 86400) / 60), h = Math.floor(m / 60); return (h % 12 || 12) + (short && m % 60 === 0 ? '' : ':' + two(m % 60)) + (h < 12 ? ' AM' : ' PM'); };
  const fp = (x) => { const s = Math.abs(x).toFixed(2).split('.'); return (x < 0 ? '-' : '') + s[0].replace(/\B(?=(\d{3})+$)/g, ',') + (s[1] === '00' ? '' : '.' + s[1]); };
  const fp2 = (x) => { const s = x.toFixed(2).split('.'); return s[0].replace(/\B(?=(\d{3})+$)/g, ',') + '.' + s[1]; };
  const fn = (x) => String(Math.round(Math.abs(x))).replace(/\B(?=(\d{3})+$)/g, ',');
  const pts = (x) => { const v = Math.abs(x) >= 10 ? Math.round(Math.abs(x)) : Math.round(Math.abs(x) * 4) / 4; return v + (v === 1 ? ' point' : ' points'); };
  const SHORT = { pdh: 'high', pdl: 'low', onh: 'Overnight high', onl: 'Overnight low', ash: 'Asia high', asl: 'Asia low', loh: 'London high', lol: 'London low', orh: '30 min high', orl: '30 min low', pwh: 'Week high', pwl: 'Week low' };

  function open(day, D, P) {
    const d = D.days[day], n = d.m.length / 5, t0 = d.t0, O = new Float64Array(n), H = new Float64Array(n), L = new Float64Array(n), C = new Float64Array(n), V = new Float64Array(n);
    let pc = d.p0;
    for (let i = 0; i < n; i++) { const k = i * 5, o = pc + d.m[k]; O[i] = o / 4; H[i] = (o + d.m[k + 1]) / 4; L[i] = (o - d.m[k + 2]) / 4; C[i] = (o + d.m[k + 3]) / 4; V[i] = d.m[k + 4]; pc = o + d.m[k + 3]; }
    const end = t0 + n * 60, midnight = Date.parse(day + 'T00:00:00Z') / 1000, ny = midnight + 34200, dow = new Date(midnight * 1000).getUTCDay();
    const cells = {};                                              // bar start -> [[price, bought, sold]]: recorded, never guessed
    if (d.cells) for (const k in d.cells) { const c = d.cells[k], out = []; for (let i = 0; i < c[1].length; i += 3) out.push([c[0] + c[1][i] * 2, c[1][i + 1], c[1][i + 2]]); cells[k] = out; }
    const vw = new Float64Array(n); { let a = 0, b = 0; for (let i = 0; i < n; i++) { a += (H[i] + L[i] + C[i]) / 3 * V[i]; b += V[i]; vw[i] = b ? a / b : C[i]; } }
    const idx = (T) => Math.max(0, Math.min(n - 1, Math.floor((T - t0) / 60)));
    /** price at second T: inside a minute it walks open, the nearer extreme, the other, close (drawn; the minute itself is exact) */
    function px(T) {
      if (T >= end) return C[n - 1]; if (T <= t0) return O[0];
      const i = idx(T), u = (T - t0) / 60 - i, up = C[i] >= O[i], a = up ? L[i] : H[i], b = up ? H[i] : L[i];
      if (u === 0 && i > 0) return C[i - 1];
      const q = u < 0.25 ? O[i] + (a - O[i]) * u * 4 : u < 0.7 ? a + (b - a) * (u - 0.25) / 0.45 : b + (C[i] - b) * (u - 0.7) / 0.3;
      return Math.round(q * 4) / 4;
    }
    const agg = {};
    function make(t, i0, i1, tf) {
      let h = -1e9, l = 1e9, v = 0; for (let i = i0; i < i1; i++) { if (H[i] > h) h = H[i]; if (L[i] < l) l = L[i]; v += V[i]; }
      const b = { t, tf, o: O[i0], h, l, c: C[i1 - 1], v, buy: null, sell: null, d: null, cells: null, i0, i1 };
      if (tf >= 300) { let all = true, m = {}, B = 0, S = 0; for (let q = t; q < t + tf; q += 300) { const c = cells[q]; if (!c) { all = false; break; } for (const r of c) { const z = m[r[0]] || (m[r[0]] = [r[0], 0, 0]); z[1] += r[1]; z[2] += r[2]; B += r[1]; S += r[2]; } }
        if (all) { b.buy = B; b.sell = S; b.d = B - S; b.cells = Object.keys(m).map((k) => m[k]).sort((p, q) => p[0] - q[0]); } }
      return b;
    }
    /** all bars of tf seconds for the whole recording; draw only those with t + tf <= T, plus forming(tf, T) */
    function bars(tf) { if (agg[tf]) return agg[tf]; const a = []; for (let t = t0; t < end; t += tf) { const i0 = (t - t0) / 60; a.push(make(t, i0, Math.min(n, i0 + tf / 60), tf)); } return (agg[tf] = a); }
    function forming(tf, T) {
      if (T >= end || T <= t0) return null; const s = Math.floor((T - t0) / tf) * tf + t0; if (T === s) return null;
      const i0 = (s - t0) / 60, i = idx(T), p = px(T), u = (T - t0) / 60 - i, b = i > i0 ? make(s, i0, i, 60) : { t: s, o: O[i0], h: O[i0], l: O[i0], c: O[i0], v: 0, buy: null, sell: null, d: null, cells: null };
      b.tf = tf; b.form = true;
      if (u > 0) { const up = C[i] >= O[i]; if (up ? u >= 0.25 : u >= 0.7) b.l = Math.min(b.l, L[i]); if (up ? u >= 0.7 : u >= 0.25) b.h = Math.max(b.h, H[i]); b.h = Math.max(b.h, O[i], p); b.l = Math.min(b.l, O[i], p); b.v += V[i] * u; }
      b.c = p; return b;
    }
    // volume by price, 2-point steps, grown bar by bar. Recorded hours: the bar's volume shared out as the recorder saw it by price (its own count is smaller). Other hours: each minute's volume spread evenly over its range.
    let lo = 1e9, hi = -1e9; for (let i = 0; i < n; i++) { lo = Math.min(lo, L[i]); hi = Math.max(hi, H[i]); }
    const b0 = Math.floor(lo / 2) * 2, nb = Math.floor((hi - b0) / 2) + 1, prof = { base: b0, step: 2, v: new Float64Array(nb), k: 0, max: 0, top: 0, va: [0, 0] };
    function profile(T) {
      const K = Math.floor((Math.min(T, end) - t0) / 300); if (K === prof.k) return prof;
      if (K < prof.k) { prof.v.fill(0); prof.k = 0; }
      for (let k = prof.k; k < K; k++) { const t = t0 + k * 300, c = cells[t];
        if (c) { let a = 0, q = 0; for (const r of c) a += r[1] + r[2]; for (let i = k * 5; i < k * 5 + 5 && i < n; i++) q += V[i]; for (const r of c) { const j = Math.floor((r[0] - b0) / 2); if (j >= 0 && j < nb) prof.v[j] += (r[1] + r[2]) * q / a; } }
        else for (let i = k * 5; i < k * 5 + 5 && i < n; i++) { const a = Math.floor((L[i] - b0) / 2), z = Math.floor((H[i] - b0) / 2), q = V[i] / (z - a + 1); for (let j = a; j <= z; j++) prof.v[j] += q; } }
      prof.k = K; let m = 0, sum = 0; for (let j = 0; j < nb; j++) { sum += prof.v[j]; if (prof.v[j] > prof.v[m]) m = j; }
      let a = m, z = m, s = prof.v[m]; while (s < sum * 0.7 && (a > 0 || z < nb - 1)) { const dn = a > 0 ? prof.v[a - 1] : -1, up = z < nb - 1 ? prof.v[z + 1] : -1; if (up >= dn) s += prof.v[++z]; else s += prof.v[--a]; }
      prof.max = prof.v[m]; prof.top = b0 + m * 2 + 1; prof.va = [b0 + a * 2, b0 + z * 2 + 2]; return prof;
    }
    const U = d.utc, pd = new Date((midnight - 86400 * (dow === 1 ? 3 : 1)) * 1000).getUTCDay(), pds = WD[pd].slice(0, 3);
    let lvKey = null, lv = null;
    /** named levels known at T; taken = when a trade first went through (from the one-minute bars) */
    function levels(T) {
      const key = Math.floor(T / 60); if (key === lvKey) return lv; lvKey = key;
      const a = P.levels(day, T + U).map((l) => { const id = l.id, up = /h$/.test(id), k = (l.k || 0) - U, pdx = id === 'pdh' || id === 'pdl';
        let taken = null; for (let i = Math.max(0, Math.ceil((k - t0) / 60)); i < n && t0 + i * 60 < T; i++) if (up ? H[i] > l.px : L[i] < l.px) { taken = t0 + i * 60; break; }
        return { id, name: l.name, short: pdx ? pds + ' ' + SHORT[id] : SHORT[id] || l.name, px: l.px, up, from: k, taken }; });
      a.push({ id: 'pdc', name: WD[pd] + "'s close", short: pds + ' close', px: d.prevClose, from: t0, taken: null, line: true });
      if (T >= ny && ny < end) a.push({ id: 'open', name: 'the 9:30 open', short: '9:30 open', px: O[(ny - t0) / 60], from: ny, taken: null, line: true });
      return (lv = a);
    }
    let plKey = null, pl = null;
    function plans(T) {
      const key = Math.floor(T); if (key === plKey) return pl; plKey = key;
      const cv = (x) => (x == null ? null : x - U);
      return (pl = P.day(day, T + U).filter(Boolean).map((m) => Object.assign({}, m, { t0: cv(m.t0), since: cv(m.since), tOn: cv(m.tOn), tEnd: cv(m.tEnd), steps: m.steps.map((s) => Object.assign({}, s, { t: cv(s.t) })) })));
    }
    const sessions = [['Asia', midnight - 21600, midnight], ['London', midnight + 10800, ny], ['New York', ny, midnight + 57600]];
    const news = d.news.map((e) => ({ t: midnight + +e[0].slice(0, 2) * 3600 + +e[0].slice(3) * 60, title: e[1], high: e[2] === 'high' }));
    function near(p, T) {
      let a = null, b = null; for (const l of levels(T)) { if (l.id === 'pwh' || l.id === 'pwl') { if (Math.abs(l.px - p) > 400) continue; } if (l.px >= p && (!a || l.px < a.px)) a = l; if (l.px < p && (!b || l.px > b.px)) b = l; } return { above: a, below: b };
    }
    /** one plain line: what matters at T */
    function matter(T) {
      const p = px(T), q = near(p, T), out = [], c = !q.above ? q.below : !q.below ? q.above : q.above.px - p < p - q.below.px ? q.above : q.below;
      if (c) { const g = c.px - p; out.push(Math.abs(g) < 0.25 ? `Price is right at ${c.name}.` : `Price is ${pts(g)} ${g > 0 ? 'under' : 'above'} ${c.name}.`); }
      const f = bars(300), k = Math.floor((Math.min(T, end) - t0) / 300) - 1;
      if (k >= 0) { const rec = f[k].d != null, s = (b) => Math.sign(rec ? b.d : b.c - b.o), z = s(f[k]); let m = 1; while (k - m >= 0 && (f[k - m].d != null) === rec && s(f[k - m]) === z) m++;
        if (z) out.push(rec ? `${z > 0 ? 'Buyers' : 'Sellers'} won the last ${m === 1 ? 'bar' : m + ' bars'}.` : `The last ${m === 1 ? 'bar' : m + ' bars'} closed ${z > 0 ? 'higher' : 'lower'}.`); }
      const w = vw[idx(T - 1)], g = p - w; out.push(`${pts(g)[0].toUpperCase() + pts(g).slice(1)} ${g >= 0 ? 'above' : 'under'} the day's fair price.`);
      return out.join(' ');
    }
    /** the reader: exact numbers of the bar at time t, price p, as known at T */
    function read(tf, t, p, T) {
      const lim = Math.min(T, end); t = Math.max(t0, Math.min(lim - 1, t)); const s = Math.floor((t - t0) / tf) * tf + t0, b = s + tf <= lim || lim === end ? bars(tf)[(s - t0) / tf] : forming(tf, T) || bars(tf)[(s - t0) / tf];
      const q = near(p, T), c = !q.above ? q.below : !q.below ? q.above : q.above.px - p < p - q.below.px ? q.above : q.below, at = Math.min(lim, s + tf);
      return { bar: b, px: p, level: c, gap: c ? c.px - p : null, plans: plans(at), at, vwap: vw[idx(at - 1)] };
    }
    return { day, title: WD[dow] + ', ' + MO[+day.slice(5, 7) - 1] + ' ' + +day.slice(8), tag: WD[dow].slice(0, 3) + ' ' + MO[+day.slice(5, 7) - 1].slice(0, 3) + ' ' + +day.slice(8),
      n, t0, end, midnight, ny, O, H, L, C, V, vw, idx, px, bars, forming, profile, levels, plans, sessions, news, near, matter, read, prevClose: d.prevClose, prevName: WD[pd], lo, hi, recorded: !!d.cells, cellsOf: (t) => cells[t] || null };
  }
  return { open, clock, fp, fp2, fn, pts };
});
