/* KALSHI LAB, the charts: plain SVG drawn at the size of its box, text always textContent. Blue = gain / YES / ours, rose = loss / NO
 * (that pair is told apart by colour-blind readers too). Every chart: a tooltip on touch or pointer + a table under it. */
import { pct, cents, int, words, num } from './model.js?v=1';
const NS = 'http://www.w3.org/2000/svg';
export const h = (tag, cls, ...kids) => {
  const e = document.createElement(tag); if (cls) e.className = cls;
  for (const k of kids.flat()) if (k !== null && k !== undefined && k !== false) e.append(k.nodeType ? k : document.createTextNode(String(k)));
  return e;
};
export const s = (tag, at, text) => { const e = document.createElementNS(NS, tag); for (const k in at) if (at[k] !== null && at[k] !== undefined) e.setAttribute(k, at[k]); if (text !== undefined) e.textContent = text; return e; };
const TZ = { timeZone: 'America/New_York' };
export const day = t => new Date(t).toLocaleDateString('en-US', { ...TZ, month: 'short', day: 'numeric' });
export const clock = t => new Date(t).toLocaleTimeString('en-US', { ...TZ, hour: 'numeric', minute: '2-digit' });
export const stamp = t => day(t) + ', ' + clock(t) + ' ET';

/* round ticks */
export function ticks(a, b, n = 4) {
  if (!(b > a)) { b = a + 1; }
  const raw = (b - a) / n, p = 10 ** Math.floor(Math.log10(raw)), st = [1, 2, 2.5, 5, 10].map(x => x * p).find(x => x >= raw - 1e-12), o = [];
  for (let v = Math.ceil(a / st - 1e-9) * st; v <= b + st * 1e-6; v += st) o.push(+v.toPrecision(12));
  return o;
}

/* a chart in its box: redrawn when the box changes width */
export function box(height, draw, label) {
  const el = h('div', 'cv'), tip = h('div', 'tip'); tip.hidden = true; let w0 = 0;
  const ro = new ResizeObserver(() => {
    const w = Math.round(el.clientWidth); if (!w || w === w0) return; w0 = w;
    const H = typeof height === 'function' ? height(w) : height, g = s('svg', { width: w, height: H, viewBox: `0 0 ${w} ${H}`, role: 'img', 'aria-label': label || 'Chart' });
    draw(g, w, H, tipper(el, tip, w)); el.replaceChildren(g, tip);
  });
  ro.observe(el); return el;
}
function tipper(el, tip, w) {
  return { show(x, y, title, rows) {
    tip.replaceChildren(h('b', '', title), ...rows.map(r => { const d = h('div', '', h('span', '', r[0]), h('i', '', r[1])); if (r[2]) { const k = h('em'); k.style.background = r[2]; d.prepend(k); } return d; }));
    tip.hidden = false; const tw = tip.offsetWidth; tip.style.transform = `translate(${Math.max(0, Math.min(w - tw, x + (x > w / 2 ? -tw - 12 : 12)))}px,${Math.max(0, y)}px)`;
  }, hide() { tip.hidden = true; } };
}
function hot(node, on, off) {
  for (const e of ['pointerenter', 'pointermove', 'pointerdown']) node.addEventListener(e, on);
  for (const e of ['pointerleave', 'pointercancel']) node.addEventListener(e, off);
}
export const table = (head, rows) => {
  const t = h('table', 'tb', h('thead', '', h('tr', '', head.map(x => { const c = h('th', '', x); c.scope = 'col'; return c; }))), h('tbody', '', rows.map(r => h('tr', '', r.map(c => h('td', '', c))))));
  const d = h('details', 'as-table', h('summary', '', 'Show the numbers'), h('div', 'tbw', t)); return d;
};
const every = (a, n) => a.length <= n ? a : Array.from({ length: n }, (_, i) => a[Math.round(i * (a.length - 1) / (n - 1))]);

/* lines over time. series: [{name, color, pts:[[t,v]], area}], o: {fmt, ref:{v,name}, height, floor, bare, x: label of an x value, zero} */
export function line(series, o = {}) {
  const all = series.flatMap(q => q.pts), xs = all.map(p => p[0]), vs = all.map(p => p[1]).concat(o.ref ? [o.ref.v] : []);
  let a = Math.min(...vs), b = Math.max(...vs); const pad = Math.max((b - a) * .12, o.min || .2); if (!o.top0) b += pad; a -= pad; if (o.top0) b = 0;
  const x0 = Math.min(...xs), x1 = Math.max(...xs), fx = o.x || (t => x1 - x0 < 2 * 864e5 ? clock(t) : day(t)), fmt = o.fmt || (v => String(v));
  return box(o.height || 210, (g, w, H, tip) => {
    const L = o.bare ? 2 : 54, R = o.bare ? 6 : 10, Tp = 10, B = o.bare ? 6 : 24;
    const X = t => x1 === x0 ? (L + w - R) / 2 : L + (t - x0) / (x1 - x0) * (w - L - R), Y = v => Tp + (b - v) / (b - a) * (H - Tp - B);
    if (!o.bare) {
      const tk = ticks(a, b, 5), whole = tk.every(v => /\.0%$/.test(fmt(v))); for (const v of tk) { if (Y(v) < Tp - 1 || Y(v) > H - B + 1) continue; g.append(s('line', { x1: L, x2: w - R, y1: Y(v), y2: Y(v), class: 'grid' }), s('text', { x: L - 8, y: Y(v) + 4, class: 'ax', 'text-anchor': 'end' }, whole ? fmt(v).replace('.0%', '%') : fmt(v))); }
      g.append(s('text', { x: L, y: H - 5, class: 'ax' }, fx(x0))); if (x1 > x0) g.append(s('text', { x: w - R, y: H - 5, class: 'ax', 'text-anchor': 'end' }, fx(x1)));
      if (x1 > x0 && w > 520 && !o.x) g.append(s('text', { x: (L + w - R) / 2, y: H - 5, class: 'ax', 'text-anchor': 'middle' }, fx((x0 + x1) / 2)));
    }
    if (o.ref) { g.append(s('line', { x1: L, x2: w - R, y1: Y(o.ref.v), y2: Y(o.ref.v), class: 'ref' })); if (!o.bare && o.ref.name) g.append(s('text', { x: w - R, y: Y(o.ref.v) - 6, class: 'ax', 'text-anchor': 'end' }, o.ref.name)); }
    for (const q of series) {
      const d = q.pts.map((p, i) => (i ? o.step ? 'H' + X(p[0]).toFixed(1) + 'V' : 'L' + X(p[0]).toFixed(1) + ' ' : 'M' + X(p[0]).toFixed(1) + ' ') + Y(p[1]).toFixed(1)).join('');
      if (q.area && q.pts.length > 1) { const y0 = Y(Math.max(a, Math.min(b, q.base ?? a))).toFixed(1); g.append(s('path', { d: d + `L${X(q.pts[q.pts.length - 1][0]).toFixed(1)} ${y0}L${X(q.pts[0][0]).toFixed(1)} ${y0}Z`, fill: q.color, opacity: .12 })); }
      g.append(s('path', { d, class: 'ln', stroke: q.color })); const e = q.pts[q.pts.length - 1]; g.append(s('circle', { cx: X(e[0]), cy: Y(e[1]), r: 4, fill: q.color, class: 'ring' }));
    }
    if (o.bare) return;
    const cur = s('line', { y1: Tp, y2: H - B, class: 'cur', visibility: 'hidden' }), hit = s('rect', { x: L, y: 0, width: Math.max(1, w - L), height: H, fill: 'transparent' }); g.append(cur, hit);
    const T0 = [...new Set(xs)].sort((m, n) => m - n);
    hot(hit, ev => { const px = ev.clientX - g.getBoundingClientRect().left; const t = T0.reduce((m, v) => Math.abs(X(v) - px) < Math.abs(X(m) - px) ? v : m, T0[0]);
      cur.setAttribute('x1', X(t)); cur.setAttribute('x2', X(t)); cur.setAttribute('visibility', 'visible');
      tip.show(X(t), Tp, o.x ? o.x(t) : stamp(t), series.map(q => { let v = null; for (const p of q.pts) if (p[0] <= t) v = p[1]; return [q.name, v === null ? '–' : fmt(v, true), q.color]; })); }, () => { tip.hide(); cur.setAttribute('visibility', 'hidden'); });
  }, o.label);
}
export const lineTable = (series, o = {}) => table(['When', ...series.map(q => q.name)], every(series[0].pts, 24).map(p => [o.x ? o.x(p[0]) : stamp(p[0]), ...series.map(q => { let v = null; for (const r of q.pts) if (r[0] <= p[0]) v = r[1]; return v === null ? '–' : o.fmt(v, true); })]));
export const legend = items => h('div', 'lg', items.map(([n, c, dash]) => { const k = h('i', dash ? 'dash' : ''); k.style.setProperty('--c', c); return h('span', '', k, n); }));

/* columns: how often a trade returned this much */
export function columns(b, o = {}) {
  const m = Math.max(...b.map(x => x.n));
  return box(o.height || (w => w > 400 ? Math.min(340, w * .7) : 200), (g, w, H, tip) => {
    const L = 30, R = 6, Tp = 12, B = 26, bw = (w - L - R) / b.length, Y = v => H - B - v / m * (H - B - Tp);
    for (const v of ticks(0, m, 3).filter(v => v % 1 === 0)) g.append(s('line', { x1: L, x2: w - R, y1: Y(v), y2: Y(v), class: 'grid' }), s('text', { x: L - 7, y: Y(v) + 4, class: 'ax', 'text-anchor': 'end' }, v));
    b.forEach((q, i) => {
      const cw = Math.min(24, bw - 2), x = L + bw * i + (bw - cw) / 2, y = Y(q.n), r = Math.min(4, H - B - y, cw / 2), c = q.a >= 0 ? 'var(--up)' : 'var(--dn)';
      if (q.n) g.append(s('path', { d: `M${x} ${H - B}V${y + r}q0 ${-r} ${r} ${-r}H${x + cw - r}q${r} 0 ${r} ${r}V${H - B}Z`, fill: c }));
      if (Math.abs(q.a) < 1e-9 || i === 0) g.append(s('text', { x: L + bw * i, y: H - 7, class: 'ax', 'text-anchor': i ? 'middle' : 'start' }, o.fmt(q.a)));
      if (i === b.length - 1 && q.a > 0) g.append(s('text', { x: w - R, y: H - 7, class: 'ax', 'text-anchor': 'end' }, o.fmt(q.b)));
      const hit = s('rect', { x: L + bw * i, y: 0, width: bw, height: H - B, fill: 'transparent' }); g.append(hit); hot(hit, () => tip.show(x, 0, `${o.fmt(q.a)} to ${o.fmt(q.b)}`, [['Trades', int(q.n)]]), tip.hide);
    });
  }, o.label);
}

/* calibration: what we said against what happened, whiskers = 95% range */
export function calib(b, o = {}) {
  return box(w => Math.min(360, Math.max(250, w * .8)), (g, w, H, tip) => {
    const L = 40, R = 10, Tp = 10, B = 36, X = v => L + v * (w - L - R), Y = v => H - B - v * (H - B - Tp), m = Math.max(...b.map(q => q.n));
    for (const v of [0, .25, .5, .75, 1]) g.append(s('line', { x1: L, x2: w - R, y1: Y(v), y2: Y(v), class: 'grid' }), s('text', { x: L - 7, y: Y(v) + 4, class: 'ax', 'text-anchor': 'end' }, v * 100 + '%'),
      s('text', { x: X(v), y: H - B + 16, class: 'ax', 'text-anchor': v === 0 ? 'start' : v === 1 ? 'end' : 'middle' }, v * 100 + '%'));
    g.append(s('line', { x1: X(0), y1: Y(0), x2: X(1), y2: Y(1), class: 'ref' }), s('text', { x: (L + w - R) / 2, y: H - 4, class: 'ax', 'text-anchor': 'middle' }, o.xname || 'What the model said'));
    for (const q of b) if (q.lo !== null && q.hi !== null) g.append(s('line', { x1: X(q.p), x2: X(q.p), y1: Y(q.lo), y2: Y(q.hi), class: 'wh' }));
    for (const q of b) {
      const r = 4 + 5 * Math.sqrt(q.n / m); g.append(s('circle', { cx: X(q.p), cy: Y(q.a), r, fill: 'var(--up)', class: 'ring' }));
      const hit = s('circle', { cx: X(q.p), cy: Y(q.a), r: 20, fill: 'transparent' }); g.append(hit);
      hot(hit, () => tip.show(X(q.p), Math.max(0, Y(q.a) - 40), 'Said ' + pct(q.p * 100), [['Happened', pct(q.a * 100)], ['95% range', q.lo === null ? '–' : pct(q.lo * 100, 0) + ' to ' + pct(q.hi * 100, 0)], ['Contracts', int(q.n)]]), tip.hide);
    }
  }, o.label);
}

/* rows of bars around zero (or from the left): plain HTML, so names wrap and read well */
export function bars(rows, o = {}) {
  const m = o.max || Math.max(...rows.map(r => Math.abs(r.v)), 1e-9), two = rows.some(r => r.v < 0) && rows.some(r => r.v > 0);
  return h('ul', 'bars' + (two ? ' two' : ''), rows.map(r => {
    const f = h('i', r.v < 0 ? 'neg' : ''), w = Math.min(100, Math.abs(r.v) / m * 100) / (two ? 2 : 1); f.style.width = Math.max(r.v ? .6 : 0, w) + '%';
    if (two) f.style.left = r.v < 0 ? 50 - w + '%' : '50%'; const t = h('div', 'tr', f);
    if (r.cap !== undefined && r.cap !== null) { const c = h('u'); c.style.left = Math.min(100, r.cap / m * 100) + '%'; t.append(c); }
    return h('li', '', h('span', 'nm', r.name), h('span', 'vl', r.text), t, r.note ? h('small', '', r.note) : null);
  }));
}

/* THE EDGE GAUGE: the middle line is the break-even price after costs. The band is where the true chance probably is, the dot our best
 * guess. A bet is only good when the band clears the line on the right. Full width = 15 cents each way. */
export function gauge(o, span = .15) {
  const W = 200, H = 30, g = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'gauge', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
  const X = v => W / 2 + Math.max(-1, Math.min(1, (v - o.breakeven) / span)) * (W / 2 - 6), y = 15;
  g.append(s('line', { x1: 0, x2: W, y1: y, y2: y, class: 'g-base' }));
  if (o.breakeven === null || o.fair === null) return g;
  const lo = o.lo ?? o.fair, hi = o.hi ?? o.fair, a = X(lo), b = X(hi), z = W / 2;
  const seg = (u, v, c) => { if (v - u > .3) g.append(s('line', { x1: u, x2: v, y1: y, y2: y, class: 'g-band ' + c })); };
  seg(a, Math.min(b, z), 'neg'); seg(Math.max(a, z), b, 'pos');
  g.append(s('line', { x1: z, x2: z, y1: 3, y2: 27, class: 'g-be' }), s('line', { x1: X(o.fair), x2: X(o.fair) + .01, y1: y, y2: y, class: 'g-dot-r' }), s('line', { x1: X(o.fair), x2: X(o.fair) + .01, y1: y, y2: y, class: 'g-dot ' + (o.fair > o.breakeven ? 'pos' : 'neg') }));
  return g;
}

/* the same thing in full, on a cents scale */
export function ruler(o) {
  const v = [o.price, o.fair, o.lo, o.hi, o.breakeven, o.maxPrice].filter(x => x !== null); if (v.length < 2) return null;
  let a = Math.min(...v), b = Math.max(...v); const p = Math.max(.02, (b - a) * .18); a = Math.max(0, a - p); b = Math.min(1, b + p);
  return box(132, (g, w) => {
    const X = x => 14 + (x - a) / (b - a) * (w - 28), y = 62;
    for (const t of ticks(a, b, w > 460 ? 7 : 5)) g.append(s('line', { x1: X(t), x2: X(t), y1: y - 14, y2: y + 14, class: 'grid' }), s('text', { x: Math.max(22, Math.min(w - 22, X(t))), y: 124, class: 'ax', 'text-anchor': 'middle' }, cents(t, (b - a) < .06 ? 1 : 0)));
    g.append(s('line', { x1: 0, x2: w, y1: y, y2: y, class: 'g-base' }));
    if (o.breakeven !== null && o.fair !== null) {
      const lo = o.lo ?? o.fair, hi = o.hi ?? o.fair, z = X(o.breakeven), seg = (u, q, c) => q - u > .5 && g.append(s('line', { x1: u, x2: q, y1: y, y2: y, class: 'r-band ' + c }));
      seg(X(lo), Math.min(X(hi), z), 'neg'); seg(Math.max(X(lo), z), X(hi), 'pos');
    }
    const put = (x, text, up, cls) => { if (x === null) return; const c = X(x); g.append(s('line', { x1: c, x2: c, y1: up ? y - 26 : y - 16, y2: up ? y + 16 : y + 26, class: cls }));
      const t = s('text', { x: c, y: up ? 26 : 104, class: 'lb nm-halo', 'text-anchor': c < 80 ? 'start' : c > w - 80 ? 'end' : 'middle' }, text); if (c < 80) t.setAttribute('x', Math.max(2, c - 14)); if (c > w - 80) t.setAttribute('x', Math.min(w - 2, c + 14)); g.append(t); };
    const near = o.price !== null && o.fair !== null && Math.abs(X(o.price) - X(o.fair)) < 170;
    if (o.price !== null) g.append(s('line', { x1: X(o.price), x2: X(o.price), y1: near ? 14 : 32, y2: y - 11, class: 'r-stem' }), s('text', { x: Math.max(2, Math.min(w - 74, X(o.price) - (X(o.price) > w / 2 ? 66 : 12))), y: near ? 10 : 26, class: 'lb' }, 'Price ' + cents(o.price, 1)));
    put(o.breakeven, 'Break-even ' + cents(o.breakeven, 1), false, 'r-be');
    if (o.fair !== null) { put(o.fair, 'Our estimate ' + cents(o.fair, 1), true, 'r-stem'); g.append(s('circle', { cx: X(o.fair), cy: y, r: 7, class: 'ring', fill: o.fair > (o.breakeven ?? 0) ? 'var(--up)' : 'var(--dn)' })); }
    if (o.price !== null) g.append(s('line', { x1: X(o.price), x2: X(o.price), y1: y - 11, y2: y + 11, class: 'r-px' }));
  }, `Price ${cents(o.price, 1)}, break-even ${cents(o.breakeven, 1)}, our estimate ${cents(o.fair, 1)}, likely range ${cents(o.lo, 1)} to ${cents(o.hi, 1)}`);
}

/* spread of outcomes for one sizing policy, on a log scale of bankroll multiples */
export function spreads(rows, o = {}) {
  const v = rows.flatMap(r => [r.p5, r.p95, r.median]).filter(x => num(x) !== null && x > 0); let a = Math.max(.01, Math.min(...v, .9)), b = Math.max(...v, 1.1); const la = Math.log(a) - .08, lb = Math.log(b) + .08;
  return box(rows.length * 58 + 26, (g, w, H, tip) => {
    const X = x => 8 + (Math.log(Math.max(a, x)) - la) / (lb - la) * (w - 16);
    let last = -99; for (const t of [.01, .02, .05, .1, .25, .5, .75, .9, 1, 1.1, 1.25, 1.5, 2, 3, 5, 10, 25, 100, 1000]) { const x = X(t); if (Math.log(t) < la || Math.log(t) > lb) continue; if (t === 1) { g.append(s('line', { x1: x, x2: x, y1: 0, y2: H - 22, class: 'ref' })); }
      if (x - last < 40 && t !== 1) continue; if (t !== 1 && Math.abs(x - X(1)) < 40) continue; last = x; if (t !== 1) g.append(s('line', { x1: x, x2: x, y1: 0, y2: H - 22, class: 'grid' })); g.append(s('text', { x: Math.max(18, Math.min(w - 16, x)), y: H - 5, class: 'ax', 'text-anchor': 'middle' }, t + '×')); }
    rows.forEach((r, i) => { const y = i * 58 + 38; g.append(s('text', { x: 2, y: y - 18, class: 'lb nm-halo' }, r.name));
      if (num(r.median) === null) return; const q = (u, z, c) => num(u) !== null && num(z) !== null && g.append(s('line', { x1: X(u), x2: X(z), y1: y, y2: y, class: c })); q(r.p5, r.p95, 'sp-o'); q(r.p10, r.p90, 'sp-i');
      g.append(s('circle', { cx: X(r.median), cy: y, r: 6, fill: 'var(--ink)', class: 'ring' })); const hit = s('rect', { x: 0, y: y - 34, width: w, height: 56, fill: 'transparent' }); g.append(hit);
      hot(hit, () => tip.show(X(r.median), Math.max(0, y - 60), r.name, [['Typical', o.x(r.median)], ['Bad 1 in 20', o.x(r.p5)], ['Good 1 in 20', o.x(r.p95)]]), tip.hide); });
  }, o.label);
}

/* results with their 95% range against zero */
export function forest(rows, o = {}) {
  const v = rows.flatMap(r => [r.lo, r.hi, r.v, 0]).filter(x => num(x) !== null), a0 = Math.min(...v), b0 = Math.max(...v), p = (b0 - a0) * .05 || 1, a = a0 - p, b = b0 + p;
  return box(rows.length * 54 + 26, (g, w, H, tip) => {
    const X = x => 8 + (x - a) / (b - a) * (w - 16);
    for (const t of ticks(a, b, w > 500 ? 8 : 5)) g.append(s('line', { x1: X(t), x2: X(t), y1: 0, y2: H - 22, class: t === 0 ? 'zero' : 'grid' }), s('text', { x: Math.max(16, Math.min(w - 16, X(t))), y: H - 5, class: 'ax', 'text-anchor': 'middle' }, pct(t, 0, true)));
    rows.forEach((r, i) => { const y = i * 54 + 36, c = r.lo > 0 ? 'var(--up)' : r.hi < 0 ? 'var(--dn)' : 'var(--mut)'; g.append(s('text', { x: 2, y: y - 14, class: 'lb nm-halo' }, r.name));
      g.append(s('line', { x1: X(r.lo), x2: X(r.hi), y1: y, y2: y, stroke: c, 'stroke-width': 6, 'stroke-linecap': 'round', opacity: .55 }), s('circle', { cx: X(r.v), cy: y, r: 6, fill: c, class: 'ring' }));
      const hit = s('rect', { x: 0, y: y - 30, width: w, height: 52, fill: 'transparent' }); g.append(hit); hot(hit, () => tip.show(X(r.v), Math.max(0, y - 40), r.name, [['Result', pct(r.v, 1, true)], ['95% range', pct(r.lo, 0, true) + ' to ' + pct(r.hi, 0, true)]]), tip.hide); });
  }, o.label);
}

/* the fan of the what-if simulator */
export function fan(f, o = {}) {
  const vals = f.flatMap(q => [q.p5, q.p95]).concat([1]), mx = Math.max(...vals), mn = Math.min(...vals), log = mx / Math.max(mn, .001) > 12, tr = v => log ? Math.log(Math.max(v, .01)) : v;
  let a = tr(mn), b = tr(mx); const p = Math.max((b - a) * .06, .01); a -= p; b += p;
  return box(o.height || 260, (g, w, H, tip) => {
    const L = 44, R = 8, Tp = 8, B = 24, n = f[f.length - 1].x, X = x => L + x / n * (w - L - R), Y = v => Tp + (b - tr(v)) / (b - a) * (H - Tp - B);
    const tk = log ? [.01, .03, .1, .3, 1, 3, 10, 30, 100, 1000, 10000].filter(v => tr(v) >= a && tr(v) <= b) : ticks(a, b, 6);
    for (const v of tk) g.append(s('line', { x1: L, x2: w - R, y1: Y(v), y2: Y(v), class: 'grid' }), s('text', { x: L - 7, y: Y(v) + 4, class: 'ax', 'text-anchor': 'end' }, +v.toFixed(3) + '×'));
    const band = (l, u, c) => g.append(s('path', { d: f.map((q, i) => (i ? 'L' : 'M') + X(q.x).toFixed(1) + ' ' + Y(q[u]).toFixed(1)).join('') + [...f].reverse().map(q => 'L' + X(q.x).toFixed(1) + ' ' + Y(q[l]).toFixed(1)).join('') + 'Z', class: c }));
    band('p5', 'p95', 'fan-o'); band('p25', 'p75', 'fan-i');
    g.append(s('line', { x1: L, x2: w - R, y1: Y(1), y2: Y(1), class: 'ref' }), s('path', { d: f.map((q, i) => (i ? 'L' : 'M') + X(q.x).toFixed(1) + ' ' + Y(q.p50).toFixed(1)).join(''), class: 'ln', stroke: 'var(--up)' }),
      s('text', { x: L, y: H - 5, class: 'ax' }, 'Start'), s('text', { x: w - R, y: H - 5, class: 'ax', 'text-anchor': 'end' }, int(n) + ' bets'));
    const cur = s('line', { y1: Tp, y2: H - B, class: 'cur', visibility: 'hidden' }), hit = s('rect', { x: L, y: 0, width: w - L, height: H, fill: 'transparent' }); g.append(cur, hit);
    hot(hit, ev => { const px = ev.clientX - g.getBoundingClientRect().left, q = f.reduce((m, r) => Math.abs(X(r.x) - px) < Math.abs(X(m.x) - px) ? r : m, f[0]); cur.setAttribute('x1', X(q.x)); cur.setAttribute('x2', X(q.x)); cur.setAttribute('visibility', 'visible');
      tip.show(X(q.x), 8, 'After ' + int(q.x) + ' bets', [['Good 1 in 20', o.x(q.p95)], ['Typical', o.x(q.p50)], ['Bad 1 in 20', o.x(q.p5)]]); }, () => { tip.hide(); cur.setAttribute('visibility', 'hidden'); });
  }, o.label);
}

/* the 0-5 evidence ladder as six small steps */
export function rungs(n) { const e = h('span', 'rungs'); e.setAttribute('aria-hidden', 'true'); for (let i = 0; i < 6; i++) e.append(h('i', n !== null && i <= n ? 'on' : '')); return e; }
