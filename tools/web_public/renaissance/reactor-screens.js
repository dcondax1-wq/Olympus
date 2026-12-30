/* THE SMALL SCREENS of the reactor on a computer, drawn for the height they really have (a desk window is low: 130 to 190 px a screen).
 *   SMALL[id](g, w, h, data) -> false when it has nothing to draw (then jarvis-screens.js says so in its own words)
 * Same data and the same inks as jarvis-screens.js; only the layout is its own: nothing under 15 px, no word on another word. Test: tests/test_jarvis_reactor.cjs */
const X0 = 15, ink = (g) => window.ROOM.ink(g), cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), n2 = (v) => Number(v).toLocaleString('en-US', { maximumFractionDigits: 2 }), usd = (v) => (v < 0 ? '-$' : '$') + Math.round(Math.abs(v)).toLocaleString('en-US'), sg = (v) => (v > 0 ? '+' : '') + n2(v);
const fit = (I, list, max, z, w) => list.find((s) => I.width(s, z, w) <= max) || '';
function head(I, w, name, right) { const a = I.text(name, X0, 30, 20, 'r', 1, 600), s = fit(I, [].concat(right || []), w - 2 * X0 - a - 14, 15); if (s) I.text(s, w - X0, 30, 15, 'r', .66, 500, 'right'); }
function big(I, w, s, subs, y = 60, z = 27) { const a = I.text(s, X0, y, z, 'r', 1, 600), t = fit(I, subs, w - 2 * X0 - a - 9, 15); if (t) I.text(t, X0 + a + 9, y - 1, 15, 'r', .7); return a; }
const day = (ymd, o) => new Date(ymd + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', ...o }), hm = (s) => { const m = /^(\d{1,2}):(\d\d)/.exec(String(s || '')); return m ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? 'AM' : 'PM'}` : ''; };

export const SMALL = {
  trading(g, w, h, d) {
    if (!d || !d.b || d.b.length < 3) return false; const I = ink(g), lo = Math.min(...d.b.map((x) => x[3])), hi = Math.max(...d.b.map((x) => x[2])), hours = h >= 126, x1 = w - 66, y0 = 74, y1 = h - (hours ? 30 : 12), N = d.b.length, bw = (x1 - X0) / N, X = (i) => X0 + (i + .5) * bw, Y = (v) => y1 - (v - lo) / (hi - lo || 1) * (y1 - y0);
    head(I, w, 'Trading', d.day); big(I, w, n2(d.last), [`${sg(d.ch)} on the day`, `${sg(d.ch)} that day`, sg(d.ch)]);
    const st = [10, 20, 25, 50, 100, 200, 250, 500, 1000].find((s) => (hi - lo) / s < 5) || 1000, L = []; for (let v = Math.ceil(lo / st) * st; v <= hi; v += st) L.push(v); const pick = L.length > 1 && Y(L[0]) - Y(L[L.length - 1]) >= 20 ? [L[0], L[L.length - 1]] : L.slice(L.length >> 1, (L.length >> 1) + 1);      // two prices when both fit, else one
    for (const v of pick) { const y = Y(v); I.line([X0, y, x1 + 3, y], 'g', .5, 1); I.text(n2(v), w - 11, cl(y + 5, y0 + 6, y1 + 5), 15, 'r', .62, 500, 'right'); }
    let last = -99; if (hours) d.b.forEach((b, i) => { if (b[5] == null) return; const x = X(i), q = I.width(b[5], 15) / 2; I.line([x, y0 - 2, x, y1], 'g', .4, 1); if (x - q < X0 || x + q > x1 || x - q < last + 12) return; last = x + q; I.text(b[5], x, h - 10, 15, 'r', .56, 500, 'center'); });
    d.b.forEach(([, o, H, Lw, c], i) => { const x = X(i), up = c >= o, a = Y(Math.max(o, c)), q = Math.max(Y(Math.min(o, c)) - a, 1.1), W = Math.max(1.1, bw * .62); I.line([x, Y(H), x, Y(Lw)], up ? 'r' : 'b', up ? .78 : 1, Math.min(1.1, bw * .4)); I.box(x - W / 2, a, W, q, up ? 'r' : 'b', up ? .95 : .85); });
  },
  payout(g, w, h, d) {
    if (!d) return false; const I = ink(g), f = cl(d.now / d.goal), n = 27, W = (w - 2 * X0) / n, y1 = h - 12, H = Math.max(14, y1 - 74); head(I, w, 'Payout', 'ATLAS'); big(I, w, usd(d.now), [`of ${usd(d.goal)}`], 62, 30);
    for (let i = 0; i < n; i++) { const q = (i + 1) / n * H, x = X0 + i * W, on = cl(f * n - i); if (on > 0) I.box(x + 1, y1 - q, W - 2, q, 'r', .3 + .5 * on); else { I.round(x + 1.2, y1 - q, W - 2.4, q, .5, 'b', .6, .8); I.box(x + 1.2, y1 - q, W - 2.4, q, 'b', .08); } }
  },
  data(g, w, h, d) {
    if (!d || (d.vix == null && !d.gex)) return false; const I = ink(g); head(I, w, 'Data', ''); if (d.vix != null) big(I, w, n2(d.vix), [`VIX, ${d.vixWord || ''}`.replace(/, $/, ''), 'VIX']); if (!d.gex || !d.gex.length) return;
    const n = 30, L = d.gex.slice(-n), up = Math.max(0, ...L), dn = Math.max(0, ...L.map((v) => -v)), words = h >= 126, y0 = 74, y1 = h - (words ? 32 : 12), k = (y1 - y0) / (up + dn || 1), z = y0 + up * k, W = (w - 2 * X0) / L.length;      // the bars take all the height there is
    I.line([X0, z, w - X0, z], 'g', .8, 1); L.forEach((v, i) => { const q = Math.max(1, Math.abs(v) * k); I.box(X0 + i * W, v > 0 ? z - q : z, W - 1.4, q, v > 0 ? 'r' : 'b', v > 0 ? .8 : 1); });
    if (words) { const v = `${sg(d.gex[d.gex.length - 1])} bn`, a = I.width(v, 15, 600); I.text(fit(I, ['Dealer gamma, 30 days', 'Dealer gamma', 'Gamma'], w - 2 * X0 - a - 12, 15), X0, h - 11, 15, 'r', .66); I.text(v, w - X0, h - 11, 15, 'r', .95, 600, 'right'); }
  },
  accounts(g, w, h, d) {
    if (!d || !d.rows || !d.rows.length) return false; const I = ink(g), L = d.rows.slice(0, Math.max(1, Math.floor((h - 42) / 17))), rh = Math.min(30, (h - 46) / L.length), x = X0 + Math.max(...L.map((r) => I.width(r.short, 15, 600))) + 12, W = w - X0 - x; head(I, w, 'Accounts', `${d.rows.length}`);
    L.forEach((r, i) => { const y = 40 + (i + .5) * rh; I.text(r.short, X0, y + 5, 15, 'r', .92, 600); I.round(x, y - 3, W, 6.5, 3.2, 'b', .26); I.round(x, y - 3, Math.max(6.5, W * cl(r.f)), 6.5, 3.2, 'r', .92); });
  },
  bots(g, w, h, d) {
    if (!d) return false; const I = ink(g), W = w - 2 * X0; head(I, w, 'The bots', ''); let z = 21; while (z > 17 && I.width(d.state, z, 600) > W) z -= 1; const S = I.wrap(d.state, W, z, 600, 2); S.forEach((s, i) => I.text(s, X0, 62 + i * z * 1.2, z, 'r', 1, 600, 'left', W)); const y = 62 + (S.length - 1) * z * 1.2 + 25;
    d.lines.slice(0, Math.max(0, Math.floor((h - 9 - y) / 21) + 1)).forEach(([a, b], i) => { const q = I.width(b, 15); I.text(b, w - X0, y + i * 21, 15, 'r', .62, 500, 'right', W * .6); I.text(a, X0, y + i * 21, 15, 'r', .86, 500, 'left', W - Math.min(q, W * .6) - 10); });
  },
  news(g, w, h, d) {
    if (!d || !d.list || !d.list.length) return false; const I = ink(g), W = w - 2 * X0, e = d.list[0], t = e.title.replace(/^FOMC\b/, 'Fed'), line = h >= 154; head(I, w, 'News', e.n <= 0 ? 'today' : e.n === 1 ? 'tomorrow' : `in ${e.n} days`);
    const S = I.wrap(t, W, 18, 600, h >= 176 ? 2 : 1); S.forEach((s, i) => I.text(s, X0, 60 + i * 21, 18, 'r', 1, 600, 'left', W)); let y = 60 + (S.length - 1) * 21 + 23; const at = hm(e.time); I.text(fit(I, [`${day(e.date, { weekday: 'short', month: 'short', day: 'numeric' })}${at ? ', ' + at : ''}`.replace(/^(\w+), /, '$1 '), at], W, 15), X0, y, 15, 'r', .74);
    y = line ? h - 38 : h - 17; const X = (n) => X0 + 5 + cl(n / 30) * (W - 10); I.line([X0, y, w - X0, y], 'r', .4, 1); for (let i = 0; i <= 30; i += 5) I.line([X(i), y - 3, X(i), y + 3], 'r', .4, 1); d.list.forEach((q, i) => { if (q.n <= 30) I.dot(X(q.n), y, i ? 3 : 4.6, i ? 'b' : 'r', 1); }); I.ring(X(e.n), y, 8, 0, 7, 'r', .6, 1);
    if (line) { I.text('today', X0, h - 11, 15, 'r', .56); I.text('30 days', w - X0, h - 11, 15, 'r', .56, 500, 'right'); }
  },
};
