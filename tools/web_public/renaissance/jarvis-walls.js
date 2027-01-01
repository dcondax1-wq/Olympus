/* THE WALLS OF THE COMMAND ROOM, FEW WORDS (owner 12-31: "to much words on screen"): on a computer every part of his business is one picture and one number.
 *   WALL[id](g, w, h, data, icon) -> false when it has nothing to draw (then reactor-screens.js draws it with its words)
 * Same data as jarvis-screens.js. What it is called: its icon, and its name in the desk, by a tap and when he asks. Nothing here is under 15 px. Off: Settings, "Few words on the screen".
 * Test: tests/test_n0101_screen_page.cjs */
const X = 18, ink = (g) => window.ROOM.ink(g), cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), n0 = (v) => Math.round(Number(v)).toLocaleString('en-US'), usd = (v) => (v < 0 ? '-$' : '$') + n0(Math.abs(v));
/** the sign and the number, always in the same place; -> where the picture may start */
function top(g, w, icon, big, tone = 1) {
  const I = ink(g); g.save(); g.translate(X - 2, 15); g.scale(1.06, 1.06); g.strokeStyle = 'rgba(0,0,255,1)'; g.lineWidth = 1.7; g.stroke(new Path2D(icon)); g.restore();
  let z = 31; while (z > 18 && I.width(big, z, 600) > w - X * 2 - 36) z -= 1; I.text(big, w - X, 38, z, 'r', tone, 600, 'right'); return 58;
}
export const WALL = {
  trading(g, w, h, d, icon) {
    if (!d || !d.b || d.b.length < 3) return false; const I = ink(g), y0 = top(g, w, icon, n0(d.last)), y1 = h - 16, lo = Math.min(...d.b.map((x) => x[3])), hi = Math.max(...d.b.map((x) => x[2])), N = d.b.length, bw = (w - 2 * X) / N, Y = (v) => y1 - (v - lo) / (hi - lo || 1) * (y1 - y0);
    d.b.forEach(([, o, H, L, c], i) => { const x = X + (i + .5) * bw, up = c >= o, a = Y(Math.max(o, c)), q = Math.max(Y(Math.min(o, c)) - a, 1.1), W = Math.max(1.1, bw * .62); I.line([x, Y(H), x, Y(L)], up ? 'r' : 'b', up ? .78 : 1, Math.min(1.1, bw * .4)); I.box(x - W / 2, a, W, q, up ? 'r' : 'b', up ? .95 : .85); });
    const y = Y(d.b[N - 1][4]); I.line([X, y, w - X, y], 'b', .7, 1); I.dot(w - X, y, 3, 'r', 1);
  },
  payout(g, w, h, d, icon) {
    if (!d || !(d.goal > 0)) return false; const I = ink(g), y0 = top(g, w, icon, usd(d.now)), f = cl(d.now / d.goal), n = 27, W = (w - 2 * X) / n, y1 = h - 16, H = Math.max(14, y1 - y0);
    for (let i = 0; i < n; i++) { const q = (i + 1) / n * H, x = X + i * W, on = cl(f * n - i); if (on > 0) I.box(x + 1, y1 - q, W - 2, q, 'r', .3 + .6 * on); else { I.round(x + 1.2, y1 - q, W - 2.4, q, .5, 'b', .55, .8); I.box(x + 1.2, y1 - q, W - 2.4, q, 'b', .07); } }
  },
  planner(g, w, h, d, icon) {
    const I = ink(g), N = d && Array.isArray(d.days) && d.days.length ? d.days.slice(0, 7) : Array.from({ length: 7 }, () => ({ n: 0 })), y0 = top(g, w, icon, String(N.reduce((a, x) => a + (+x.n || 0), 0))), y1 = h - 16, W = (w - 2 * X) / N.length, r = Math.min(5, (y1 - y0) / 14), most = Math.max(2, Math.floor((y1 - y0 - 8) / (r * 2 + 4)));      // a week, a dot for each thing
    N.forEach((x, i) => { const c = X + (i + .5) * W; I.round(c - W / 2 + 3, y1 - 4, W - 6, 3, 1.5, i ? 'b' : 'r', i ? .5 : .95); for (let j = 0; j < Math.min(most, +x.n || 0); j++) I.dot(c, y1 - 14 - j * (r * 2 + 4), r, i ? 'b' : 'r', i ? 1 : .95); });
  },
  data(g, w, h, d, icon) {
    if (!d || d.vix == null) return false; const I = ink(g), y0 = top(g, w, icon, Number(d.vix).toFixed(1)), L = (d.gex || []).slice(-30); if (!L.length) return; const up = Math.max(0, ...L), dn = Math.max(0, ...L.map((v) => -v)), y1 = h - 16, k = (y1 - y0) / (up + dn || 1), z = y0 + up * k, W = (w - 2 * X) / L.length;
    I.line([X, z, w - X, z], 'g', .8, 1); L.forEach((v, i) => { const q = Math.max(1, Math.abs(v) * k); I.box(X + i * W, v > 0 ? z - q : z, W - 1.4, q, v > 0 ? 'r' : 'b', v > 0 ? .8 : 1); });
  },
  accounts(g, w, h, d, icon) {
    if (!d || !d.rows || !d.rows.length) return false; const I = ink(g), y0 = top(g, w, icon, String(d.rows.length)), L = d.rows.slice(0, 6), rh = Math.min(26, (h - 14 - y0) / L.length), W = w - 2 * X;
    L.forEach((r, i) => { const y = y0 + (i + .5) * rh; I.round(X, y - 3.5, W, 7, 3.5, 'b', .24); I.round(X, y - 3.5, Math.max(7, W * cl(r.f)), 7, 3.5, 'r', .92); });
  },
  agency(g, w, h, d, icon) {
    if (!d) return false; const v = [d.drafts, d.wait, d.ok, d.n].find((x) => Number.isFinite(x)); if (v === undefined) return false; const I = ink(g), y0 = top(g, w, icon, n0(v)), n = 5, W = (w - 2 * X - 4 * 7) / n, H = Math.min(h - 16 - y0, W * 1.15);
    for (let i = 0; i < n; i++) { const x = X + i * (W + 7), y = h - 16 - H, on = i < v; I.round(x, y, W, H, 4, on ? 'r' : 'b', on ? .9 : .6, 1.2); I.box(x + 4, y + 5, W - 8, H * .34, 'b', on ? .8 : .34); I.box(x + 4, y + H * .58, (W - 11) / 2, H * .30, 'b', on ? .6 : .2); I.box(x + 7 + (W - 11) / 2, y + H * .58, (W - 11) / 2, H * .30, 'b', on ? .6 : .2); }
  },
  bots(g, w, h, d, icon) {
    if (!d || !d.state) return false; const I = ink(g), off = /paus|off|stop|closed|down/i.test(d.state), y0 = top(g, w, icon, off ? 'Paused' : /run|on\b|live|armed/i.test(d.state) ? 'On' : String(d.state).split(/\s+/).slice(0, 2).join(' ')), y1 = h - 16, m = (y0 + y1) / 2, n = 60, W = (w - 2 * X) / n;      // a heart line: flat while it rests, a wave while it works
    const p = []; for (let i = 0; i <= n; i++) p.push(X + i * W, m + (off ? 0 : Math.sin(i * .9) * Math.sin(i / n * Math.PI) * (y1 - y0) * .36)); I.line(p, 'b', 1, 1.6); if (off) { I.round(w / 2 - 17, m - 17, 34, 34, 17, 'b', .30); I.box(w / 2 - 7, m - 8, 4.5, 16, 'r', .95); I.box(w / 2 + 2.5, m - 8, 4.5, 16, 'r', .95); }
  },
  news(g, w, h, d, icon) {
    if (!d || !d.list || !d.list.length) return false; const e = d.list[0], day = new Date(e.date + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric' }), I = ink(g), y0 = top(g, w, icon, e.n <= 0 ? 'Today' : day), y = (y0 + h - 16) / 2, W = w - 2 * X - 10, at = (n) => X + 5 + cl(n / 30) * W;
    I.line([X, y, w - X, y], 'b', .9, 1.2); for (let i = 0; i <= 30; i += 1) I.line([at(i), y - (i % 5 ? 3 : 7), at(i), y + (i % 5 ? 3 : 7)], 'b', i % 5 ? .5 : .9, 1); d.list.forEach((q, i) => { if (q.n <= 30) I.dot(at(q.n), y, i ? 3.4 : 6, 'r', i ? .6 : 1); }); I.ring(at(e.n), y, 12, 0, 7, 'r', .7, 1.2);
  },
};
