/* THE SUPERCOMPUTER'S LIVE SCREENS, the pictures (wave 12-26). DRAW[id](g, w, h, d, o) paints one screen's real data (super-data.js model().d) on a 2D canvas.
 *   o = { big: the large view with its labels, p: 0..1 the one time it draws itself in, t: seconds, fs: label size in px }
 * No number is made here. Colours: ice blue = the thing itself, violet = the second thing, grey = context. Ups and downs are told apart by place, not only colour. */
const ICE = '#8fdcff', VIO = '#a58bff', INK = '#eaf6ff', DIM = '#9db4c6', BAD = '#ff8fa3', OK = '#7fe8c3', LINE = 'rgba(143,220,255,.18)';
const MONO = '"JetBrains Mono",ui-monospace,Menlo,Consolas,monospace', TAU = Math.PI * 2;
const ice = (a) => `rgba(143,220,255,${a})`, vio = (a) => `rgba(165,139,255,${a})`;
const cl = (v, a, b) => Math.max(a, Math.min(b, v)), ease = (x) => 1 - Math.pow(1 - cl(x, 0, 1), 3);
const n0 = (v) => Math.round(v).toLocaleString('en-US'), usd = (v) => (v < 0 ? '-' : '') + '$' + n0(Math.abs(v));
const md = (s) => { const m = /^\d{4}-(\d\d)-(\d\d)/.exec(s || ''); return m ? ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m[1] - 1] + ' ' + +m[2] : ''; };
function txt(g, s, x, y, o) { const k = o || {}; g.font = `${k.b ? 600 : 500} ${k.s}px ${MONO}`; g.textAlign = k.a || 'left'; g.textBaseline = k.v || 'middle'; g.fillStyle = k.c || DIM; let v = String(s); if (k.max) { while (v.length > 3 && g.measureText(v).width > k.max) v = v.slice(0, -2).trimEnd() + '…'; if (v.endsWith('……')) v = v.slice(0, -1); } g.fillText(v, x, y); return g.measureText(v).width; }
function line(g, x0, y0, x1, y1, c, w) { g.strokeStyle = c; g.lineWidth = w || 1; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); }
function glow(g, c, r) { g.shadowColor = c; g.shadowBlur = r; }
const off = (g) => { g.shadowBlur = 0; };

export const DRAW = {
  /* room behind him, road ahead of him, one $ scale */
  accounts(g, w, h, d, o) {
    const n = d.length, f = o.fs, L = o.big ? f * 10.5 : Math.min(w * .36, f * 9.2), pad = o.big ? f * 5 : 4, max = Math.max(...d.map((a) => a.room || 0)) + Math.max(...d.map((a) => a.go)), W = w - L - pad * 2, k = W / max, x0 = L + pad + Math.max(...d.map((a) => a.room || 0)) * k, top = o.big ? f * 2.6 : 2, R = (h - top - 2) / n, p = ease(o.p);
    if (o.big) { txt(g, 'room left', x0 - f, f, { s: f, a: 'right', c: VIO }); txt(g, 'still to make', x0 + f, f, { s: f, c: ICE }); }
    line(g, x0, o.big ? f * 2 : 0, x0, h, ice(.55), 1.5);
    d.forEach((a, i) => { const y = top + R * (i + .5), b = Math.min(R * .42, o.big ? 34 : 11), wr = (a.room || 0) * k * p, wg = a.go * k * p;
      txt(g, a.name, 0, y, { s: f, c: INK, max: L - f * .6 }); g.fillStyle = vio(.75); g.fillRect(x0 - wr - 1, y - b / 2, wr, b); g.fillStyle = ice(.20); g.fillRect(x0 + 1, y - b / 2, wg, b); g.strokeStyle = ice(.75); g.lineWidth = 1; g.strokeRect(x0 + 1.5, y - b / 2 + .5, Math.max(0, wg - 1), b - 1);
      if (o.big && p > .9) { if (a.room != null) txt(g, usd(a.room), x0 - wr - f * .5, y, { s: f, a: 'right', c: '#cfc2ff' }); txt(g, usd(a.go), x0 + wg + f * .5, y, { s: f, c: INK, b: 1 }); } });
  },
  /* 24 hours, New York time: midnight on top */
  clock(g, w, h, d, o) {
    const s = d.s, m = s.min + s.sec / 60, r = Math.min(w, h) / 2 - (o.big ? o.fs * 2.4 : 4), cx = w / 2, cy = h / 2, A = (x) => x / 1440 * TAU - Math.PI / 2, W = o.big ? Math.max(12, r * .11) : Math.max(6, r * .16), p = ease(o.p);
    for (let i = 0; i < 288; i++) { const a = A(i * 5), on = i % 12 === 0; line(g, cx + Math.cos(a) * (r - W - (on ? 9 : 5)), cy + Math.sin(a) * (r - W - (on ? 9 : 5)), cx + Math.cos(a) * (r - W - 2), cy + Math.sin(a) * (r - W - 2), ice(i * 5 < m ? .75 : .2), 1); }
    [['Asia', 1080, 1560, VIO], ['London', 1560, 2010, '#5fa8ff'], ['New York', 2010, 2400, ICE]].forEach(([nm, a, b, c]) => { const on = s.open && s.part === nm; g.strokeStyle = c; g.globalAlpha = on ? 1 : .3; g.lineWidth = W; if (on) glow(g, c, 18); g.beginPath(); g.arc(cx, cy, r - W / 2, A(a) + .012, A(a) + (A(b) - A(a)) * p - .012); g.stroke(); off(g); g.globalAlpha = 1; if (o.big) { const q = A((a + b) / 2), R = r + o.fs * 1.05; txt(g, nm, cx + Math.cos(q) * R, cy + Math.sin(q) * R, { s: o.fs, c: on ? INK : DIM, b: on, a: Math.cos(q) > .25 ? 'left' : Math.cos(q) < -.25 ? 'right' : 'center' }); } });
    const a = A(m); glow(g, '#fff', 12); line(g, cx + Math.cos(a) * (r - W * 2.4), cy + Math.sin(a) * (r - W * 2.4), cx + Math.cos(a) * (r + 3), cy + Math.sin(a) * (r + 3), '#fff', 3); off(g);
    d.ev.forEach((e) => { const q = A(e.min); g.fillStyle = e.hi ? '#fff' : DIM; g.beginPath(); g.arc(cx + Math.cos(q) * (r - W / 2), cy + Math.sin(q) * (r - W / 2), e.hi ? 5 : 3.5, 0, TAU); g.fill(); });
    const H = Math.floor(s.min / 60), t = `${H % 12 || 12}:${String(s.min % 60).padStart(2, '0')}`, z = r * (o.big ? .40 : .44); txt(g, t, cx, cy - (o.big ? z * .1 : 0), { s: z, a: 'center', c: INK, b: 1 }); if (o.big) txt(g, `${H < 12 ? 'AM' : 'PM'} New York`, cx, cy + z * .62, { s: o.fs, a: 'center' });
  },
  /* releases on a road of days, tall = NQ usually jumps */
  news(g, w, h, d, o) {
    const f = o.fs, L = d.L, end = L[L.length - 1].w, b = h - (o.big ? f * 2.4 : 8), top = o.big ? f * 2.2 : 10, X = (t) => 8 + (w - 30) * (t - d.from) / (end - d.from), mx = Math.max(40, ...L.map((x) => x.m60 || 0)), p = ease(o.p); line(g, 0, b, w, b, ice(.35), 1);
    for (let t = Math.ceil(d.from / 864e5) * 864e5; t <= end; t += 864e5) { const wd = new Date(t).getUTCDay(); line(g, X(t), b, X(t), b + (wd === 1 ? 8 : 4), ice(wd === 1 ? .6 : .25), 1); if (o.big && wd === 1) txt(g, md(new Date(t).toISOString()), X(t), b + f * 1.4, { s: f, a: 'center' }); }
    const used = []; L.map((e, i) => ({ e, i })).sort((a, b2) => (b2.e.hi - a.e.hi) || (a.e.w - b2.e.w)).forEach(({ e, i }) => { const x = X(e.w), y = b - (e.m60 ? (b - top) * (.12 + .8 * e.m60 / mx) : (b - top) * .34) * p, c = i === 0 ? '#fff' : e.hi ? ICE : 'rgba(157,180,198,.8)'; line(g, x, b, x, y, e.hi ? ice(.7) : ice(.3), e.hi ? 2 : 1); g.beginPath(); g.arc(x, y, e.hi ? 5 : 3.5, 0, TAU); if (e.m60) { g.fillStyle = c; if (e.hi) glow(g, ICE, 12); g.fill(); off(g); } else { g.fillStyle = '#02070d'; g.fill(); g.strokeStyle = c; g.lineWidth = 2; g.stroke(); }
      if (o.big && p > .8 && (e.hi || i === 0)) { const s = e.t.replace(/\s*\(.*\)$/, ''), s2 = e.m60 ? `about ${e.m60} points` : 'no history kept'; g.font = `500 ${f}px ${MONO}`; const tw = Math.max(g.measureText(s).width, g.measureText(s2).width), right = x + 12 + tw > w, x1 = right ? x - 12 - tw : x + 12; let yy = y; for (let k = 0; k < 5 && used.some((u) => Math.abs(u[2] - yy) < f * 2.4 && x1 < u[1] && x1 + tw > u[0]); k++) yy += f * 2.5; used.push([x1, x1 + tw, yy]); g.fillStyle = 'rgba(1,5,10,.88)'; g.fillRect(x1 - 5, yy - f * 1.3, tw + 10, f * 2.6); txt(g, s, x1, yy - f * .6, { s: f, c: INK }); txt(g, s2, x1, yy + f * .65, { s: f * .92 }); } });
  },
  /* the ladder: price up the side, a long bar = likely to be touched */
  levels(g, w, h, d, o) {
    const f = o.fs, V = d.L, hi = Math.max(d.px, ...V.map((x) => x.px)), lo = Math.min(d.px, ...V.map((x) => x.px)), top = o.big ? f : 6, Y = (p) => top + (h - top * 2) * (hi - p) / (hi - lo || 1), lx = o.big ? f * 6 : 0, W = o.big ? (w - lx) * .46 : w, p0 = ease(o.p), used = [];
    V.forEach((x) => { const y = Y(x.px), l = W * x.p * p0, q = g.createLinearGradient(lx, 0, lx + l, 0), c = x.up ? ice : vio; q.addColorStop(0, c(.15)); q.addColorStop(1, c(.35 + .6 * x.p)); g.fillStyle = q; g.fillRect(lx, y - (o.big ? 3 : 2), l, o.big ? 6 : 4); });
    glow(g, '#fff', 10); line(g, lx, Y(d.px), lx + W * (o.big ? 1.02 : 1), Y(d.px), '#fff', 2); off(g);
    if (o.big) { txt(g, n0(d.px), lx - f * .6, Y(d.px), { s: f, a: 'right', c: '#fff', b: 1 }); used.push(Y(d.px)); const free = (y, a) => a.every((u) => Math.abs(u - y) > f * 1.3), R = [Y(d.px)]; txt(g, 'last price', lx + W * 1.05, Y(d.px), { s: f, c: '#fff', b: 1 });
      V.slice().sort((a, b) => Math.abs(b.px - d.px) - Math.abs(a.px - d.px)).forEach((x) => { const y = Y(x.px); if (free(y, used)) { used.push(y); txt(g, n0(x.px), lx - f * .6, y, { s: f, a: 'right' }); } if (free(y, R)) { R.push(y); txt(g, `${Math.round(x.p * 100)}%  ${x.name}`, lx + W * 1.05, y, { s: f, c: INK, max: w - lx - W * 1.05 }); } }); }
  },
  move(g, w, h, d, o) {
    const f = o.fs, A = d.vxn, B = d.vix, all = A.concat(o.big ? B : []).map((x) => x[1]), hi = Math.max(...all) * 1.04, lo = Math.min(...all) * .9, l = o.big ? f * 3 : 0, r = o.big ? f * 6 : 6, b = h - (o.big ? f * 2 : 2), t = o.big ? f : 8, X = (i, n) => l + (w - l - r) * i / (n - 1), Y = (v) => t + (b - t) * (1 - (v - lo) / (hi - lo)), p = ease(o.p);
    if (o.big) for (let v = Math.ceil(lo / 10) * 10; v < hi; v += 10) { line(g, l, Y(v), w - r, Y(v), LINE, 1); txt(g, v, l - f * .5, Y(v), { s: f, a: 'right' }); }
    const path = (S) => { const k = Math.max(2, Math.ceil(S.length * p)); g.beginPath(); S.slice(0, k).forEach((x, i) => (i ? g.lineTo(X(i, S.length), Y(x[1])) : g.moveTo(X(0, S.length), Y(x[1])))); return X(k - 1, S.length); };
    const xe = path(A); g.lineTo(xe, b); g.lineTo(l, b); const q = g.createLinearGradient(0, t, 0, b); q.addColorStop(0, ice(.34)); q.addColorStop(1, ice(0)); g.fillStyle = q; g.fill(); path(A); g.strokeStyle = ICE; g.lineWidth = o.big ? 3 : 2; g.lineJoin = 'round'; glow(g, ICE, 12); g.stroke(); off(g);
    if (o.big && B.length > 1) { path(B); g.strokeStyle = VIO; g.lineWidth = 2; g.stroke(); }
    const e = A[A.length - 1]; if (p > .97) { g.fillStyle = '#fff'; g.beginPath(); g.arc(X(A.length - 1, A.length), Y(e[1]), o.big ? 6 : 4, 0, TAU); g.fill(); }
    if (o.big) { txt(g, 'VXN ' + e[1].toFixed(1), w - r + f * .8, Y(e[1]), { s: f, c: INK, b: 1 }); if (B.length) txt(g, 'VIX ' + B[B.length - 1][1].toFixed(1), w - r + f * .8, Math.max(Y(B[B.length - 1][1]), Y(e[1]) + f * 1.4), { s: f, c: '#cfc2ff' }); txt(g, md(A[0][0]), l, h - f * .7, { s: f }); txt(g, md(e[0]), w - r, h - f * .7, { s: f, a: 'right' }); const pk = A.reduce((a, x, i) => (x[1] > A[a][1] ? i : a), 0); txt(g, `${A[pk][1].toFixed(0)} on ${md(A[pk][0])}`, X(pk, A.length) + f * .7, Y(A[pk][1]) + f * .2, { s: f, c: INK }); }
  },
  nq(g, w, h, d, o) {
    const f = o.fs, R = d.R, hi = Math.max(...R.map((r) => r[2])), lo = Math.min(...R.map((r) => r[3])), r = o.big ? f * 5 : 0, b = h - (o.big ? f * 2 : 2), t = o.big ? f * .8 : 4, Y = (v) => t + (b - t) * (hi - v) / (hi - lo), s = (w - r) / R.length, k = Math.ceil(R.length * ease(o.p));
    if (o.big) { const st = [250, 500, 1000, 2000].find((x) => (hi - lo) / x < 7) || 5000; for (let v = Math.ceil(lo / st) * st; v < hi; v += st) { line(g, 0, Y(v), w - r, Y(v), LINE, 1); txt(g, n0(v), w - r + f * .6, Y(v), { s: f }); } }
    R.slice(0, k).forEach((c, i) => { const x = s * (i + .5), up = c[4] >= c[1], q = Math.max(3, s * .56); line(g, x, Y(c[2]), x, Y(c[3]), up ? ice(.7) : vio(.7), o.big ? 2 : 1.2); const y = Y(Math.max(c[1], c[4])), z = Math.max(2, Math.abs(Y(c[1]) - Y(c[4]))); if (up) { g.fillStyle = ICE; g.fillRect(x - q / 2, y, q, z); } else { g.fillStyle = '#120c26'; g.fillRect(x - q / 2, y, q, z); g.strokeStyle = VIO; g.lineWidth = 1.5; g.strokeRect(x - q / 2 + .5, y + .5, q - 1, Math.max(1, z - 1)); } });
    if (o.big) { txt(g, md(R[0][0]), 0, h - f * .7, { s: f }); txt(g, md(R[R.length - 1][0]), w - r, h - f * .7, { s: f, a: 'right' }); txt(g, 'filled = up day', (w - r) / 2, h - f * .7, { s: f, a: 'center' }); }
  },
  flow(g, w, h, d, o) {
    const f = o.fs, F = d.F.slice(o.big ? 0 : -40), mx = Math.max(...F.map((r) => Math.abs(r[1]))), l = o.big ? f * 5 : 0, b = h - (o.big ? f * 2 : 0), m = b / 2, s = (w - l) / F.length, p = ease(o.p), C = F.map((r) => r[2]), chi = Math.max(...C), clo = Math.min(...C);
    if (o.big) { [mx, -mx].forEach((v) => txt(g, (v > 0 ? '+' : '-') + n0(Math.abs(v)), l - f * .6, m - v / mx * m * .86, { s: f, a: 'right' })); txt(g, 'even', l - f * .6, m, { s: f, a: 'right' }); }
    F.forEach((r, i) => { const z = r[1] / mx * m * .92 * p, now = i === F.length - 1; g.fillStyle = r[1] >= 0 ? (now ? '#fff' : ice(.8)) : now ? '#e6deff' : vio(.8); g.fillRect(l + s * i + s * .16, z >= 0 ? m - z : m, Math.max(1.5, s * .68), Math.max(1, Math.abs(z))); }); line(g, l, m, w, m, ice(.5), 1);
    if (o.big) { g.beginPath(); C.slice(0, Math.max(2, Math.ceil(C.length * p))).forEach((v, i) => { const x = l + s * (i + .5), y = b * .06 + b * .88 * (chi - v) / (chi - clo || 1); if (i) g.lineTo(x, y); else g.moveTo(x, y); }); g.strokeStyle = 'rgba(234,246,255,.8)'; g.lineWidth = 2; g.setLineDash([6, 5]); g.stroke(); g.setLineDash([]); txt(g, md(F[0][0]), l, h - f * .7, { s: f }); txt(g, md(F[F.length - 1][0]), w, h - f * .7, { s: f, a: 'right' }); txt(g, 'dashed = all days added up', l + (w - l) / 2, h - f * .7, { s: f, a: 'center' }); }
  },
  gamma(g, w, h, d, o) {
    const f = o.fs, R = d.R.slice(o.big ? 0 : -90), hi = Math.max(1, ...R.map((r) => r[1])), lo = Math.min(-1, ...R.map((r) => r[1])), l = o.big ? f * 3.4 : 0, b = h - (o.big ? f * 2 : 0), t = o.big ? f * .7 : 2, Y = (v) => t + (b - t) * (hi - v) / (hi - lo), s = (w - l) / R.length, p = ease(o.p), k = Math.ceil(R.length * p);
    if (o.big) [Math.floor(hi), 0, Math.ceil(lo)].forEach((v) => { line(g, l, Y(v), w, Y(v), v ? LINE : ice(.55), 1); txt(g, (v > 0 ? '+' : '') + v, l - f * .5, Y(v), { s: f, a: 'right' }); });
    R.slice(0, k).forEach((r, i) => { const y = Y(r[1]), z = Y(0), a = .28 + .72 * Math.pow(i / R.length, 1.4); g.fillStyle = r[1] >= 0 ? ice(a) : `rgba(255,143,163,${a})`; g.fillRect(l + s * i, Math.min(y, z), Math.max(1, s * .74), Math.max(1.5, Math.abs(y - z))); }); line(g, l, Y(0), w, Y(0), ice(.6), 1);
    if (o.big) { txt(g, md(R[0][0]), l, h - f * .7, { s: f }); txt(g, md(R[R.length - 1][0]), w, h - f * .7, { s: f, a: 'right' }); if (d.neg != null) txt(g, `below zero on ${d.neg} of ${d.days} days`, l + (w - l) / 2, h - f * .7, { s: f, a: 'center' }); }
  },
  /* one line a day, walking towards him */
  rates(g, w, h, d, o) {
    const f = o.fs, N = o.big ? 46 : 22, st = Math.max(1, Math.floor((d.C.length - 1) / (N - 1))), S = []; for (let i = d.C.length - 1; i >= 0 && S.length < N; i -= st) S.unshift(d.C[i].slice(1)); const all = S.flat().filter((v) => v != null), hi = Math.max(...all), lo = Math.min(...all), l = o.big ? f * 3.6 : 2, b = h - (o.big ? f * 2.2 : 4), D = .24, k = Math.max(1, Math.ceil(S.length * ease(o.p))), hh = b * (1 - D) - 6, M = d.y.length;
    S.slice(0, k).forEach((c, i) => { const q = i / (S.length - 1), sc = .62 + .38 * q, x0 = l + (w - l) * (1 - sc) / 2, W = (w - l - 8) * sc, y0 = b * (1 - D) + b * D * q, last = i === S.length - 1, X = (j) => x0 + W * j / (M - 1), Y = (v) => y0 - hh * sc * (v - lo) / (hi - lo || 1); g.beginPath(); c.forEach((v, j) => { if (v == null) return; if (j) g.lineTo(X(j), Y(v)); else g.moveTo(X(j), Y(v)); });
      g.strokeStyle = last ? '#fff' : `rgba(${Math.round(165 - 22 * q)},${Math.round(139 + 81 * q)},255,${(.16 + .6 * q).toFixed(2)})`; g.lineWidth = last ? (o.big ? 3.5 : 2.5) : 1.2; if (last) glow(g, ICE, 14); const gp = new Path2D(); c.forEach((v, j) => { if (v == null) return; if (j) gp.lineTo(X(j), Y(v)); else gp.moveTo(X(j), Y(v)); }); const fl = new Path2D(gp); fl.lineTo(X(M - 1), y0 + 2); fl.lineTo(X(0), y0 + 2); g.save(); off(g); g.fillStyle = 'rgba(2,7,13,.62)'; g.fill(fl); g.restore(); g.stroke(gp); off(g);
      if (last && o.big) c.forEach((v, j) => { if ([1, 4, 8, 10].includes(j)) { g.fillStyle = '#fff'; g.beginPath(); g.arc(X(j), Y(v), 5, 0, TAU); g.fill(); txt(g, `${v.toFixed(2)}%`, X(j), Y(v) - f * 1.1, { s: f, c: INK, b: 1, a: j === 10 ? 'right' : 'center' }); txt(g, d.y[j].replace('Mo', 'months').replace('Yr', 'years'), X(j), b + f * 1.2, { s: f, a: j === 10 ? 'right' : 'center' }); } }); });
    if (o.big) txt(g, `${md(d.C[0][0])} at the back`, w, f, { s: f, a: 'right' });
  },
  grade(g, w, h, d, o) {
    const f = o.fs, L = d.L, p = ease(o.p);
    if (!o.big) { const n = L.length, c = Math.ceil(n / 2), s = Math.min(w / c, h / 2); L.forEach((x, i) => { const X = (w - s * c) / 2 + s * (i % c + .5), Y = h / 2 + (i < c ? -.5 : .5) * s, r = s * .33 * p; g.beginPath(); g.arc(X, Y, r, 0, TAU); if (x.hit) { g.fillStyle = ICE; glow(g, ICE, 16); g.fill(); off(g); } else { g.strokeStyle = 'rgba(157,180,198,.7)'; g.lineWidth = 2; g.stroke(); line(g, X - r * .4, Y - r * .4, X + r * .4, Y + r * .4, DIM, 2); line(g, X + r * .4, Y - r * .4, X - r * .4, Y + r * .4, DIM, 2); } }); return; }
    const R = Math.min(h / (L.length + 1), f * 2.6), c1 = w * .52, c2 = w * .76; txt(g, 'forecast', f * 2.6, R * .5, { s: f }); txt(g, 'it said', c1, R * .5, { s: f }); txt(g, 'it was', c2, R * .5, { s: f });
    L.forEach((x, i) => { const y = R * (i + 1.5); if (i / L.length > p) return; line(g, 0, y - R / 2, w, y - R / 2, LINE, 1); g.beginPath(); g.arc(f * .9, y, f * .42, 0, TAU); if (x.hit) { g.fillStyle = ICE; glow(g, ICE, 12); g.fill(); off(g); } else { g.strokeStyle = DIM; g.lineWidth = 2; g.stroke(); } txt(g, x.name.replace('PDH', 'Prior high').replace('PDL', 'Prior low').replace('RTH', 'New York'), f * 2.6, y, { s: f, c: x.hit ? INK : DIM, max: c1 - f * 3.4 }); txt(g, x.call, c1, y, { s: f, c: INK, max: c2 - c1 - f }); txt(g, `${x.got}, ${x.hit ? 'right' : 'wrong'}`, c2, y, { s: f, c: x.hit ? ICE : DIM, max: w - c2 }); });
  },
  /* every write-up a light, oldest in the middle (a sunflower) */
  research(g, w, h, d, o) {
    const f = o.fs, F = d.F, b = h - (o.big ? f * 2.4 : 0), cx = w / 2, cy = b / 2, k = .97 / Math.sqrt(F.length), K = Math.ceil(F.length * ease(o.p)), rx = Math.min(w / 2, b * (o.big ? 1 : 1.25)) - 6, ry = b / 2 - 6, C = { kept: ICE, testing: VIO, rejected: 'rgba(255,143,163,.62)', note: 'rgba(157,180,198,.34)' };
    for (let i = 0; i < K; i++) { const a = i * 2.399963, q = Math.sqrt(i + .5) * k, v = F[i][1], r = (v === 'kept' ? 1.5 : v === 'note' ? .8 : 1.1) * (o.big ? 4.2 : 2.1); g.fillStyle = C[v] || C.note; if (v === 'kept') glow(g, ICE, o.big ? 14 : 7); g.beginPath(); g.arc(cx + Math.cos(a) * q * rx, cy + Math.sin(a) * q * ry, r, 0, TAU); g.fill(); off(g); }
    if (o.big) { const L = [['kept', `${d.c.kept} passed`], ['testing', `${d.c.testing} testing`], ['rejected', `${d.c.rejected} failed`], ['note', `${d.c.note} notes`]], s = w / 4; L.forEach(([v, t], i) => { g.fillStyle = C[v]; g.beginPath(); g.arc(s * i + f, h - f * .8, f * .36, 0, TAU); g.fill(); txt(g, t, s * i + f * 2, h - f * .8, { s: f, c: INK }); }); }
  },
  systems(g, w, h, d, o) {
    const f = o.fs, L = d.L, R = h / L.length, l = o.big ? f * 14 : Math.min(w * .56, f * 12.5), mx = Math.max(4, ...L.map((x) => x.gap || 0)), p = ease(o.p);
    L.forEach((x, i) => { const y = R * (i + .5), old = x.gap == null || x.gap > 4; if (o.big || R >= 12) txt(g, x.name, 0, y, { s: Math.min(f, 13), c: old ? '#ffc4ce' : INK, max: l - f * .5 }); const z = x.gap == null ? w - l : 3 + (w - l - (o.big ? f * 8 : 6)) * x.gap / mx * p; g.fillStyle = x.gap == null ? 'rgba(255,143,163,.25)' : old ? BAD : ICE; g.fillRect(l, y - Math.min(R * .2, 7), z, Math.min(R * .4, 14)); if (o.big) txt(g, x.gap == null ? 'missing' : x.gap === 0 ? 'today' : x.gap === 1 ? 'yesterday' : `${x.gap} days`, l + z + f * .6, y, { s: f, c: old ? '#ffc4ce' : DIM }); });
  },
};
export const LIVE = new Set(['clock']);   // painted every second; the rest only when the data or the size changes
export { OK };
