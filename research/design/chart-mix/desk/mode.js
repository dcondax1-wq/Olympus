/* The live desk, part 2: the picture and the panel. Heat wall + front line + cockpit. Words and numbers come from logic.js; nothing here knows more than logic.js knew at T. */
(function (Mix) {
  'use strict';
  const M = window.FrontModel, X = window.MixChart, L = window.DeskLogic, { clamp, mix, f0, hm } = M, { TONE, font } = X, BUY = '120,214,255', SELL = '255,122,104', GREY = '178,198,220', FB = '70,170,255', FS = '255,96,78', FG = '120,150,185', $ = (s, r) => (r || document).querySelector(s), ease = (x) => x * x * (3 - 2 * x);
  let S = null; const live = (a) => !!a && a.goal != null && (a.state === 'touched' || a.state === 'ready' || a.state === 'on');   // a plan with a goal and an exit to show

  // ------------------------------------------------------------------ on the chart: the levels
  const WEIGHT = (n) => /^Overnight|New York/.test(n) ? 5 : /^First/.test(n) ? 4 : /^(London|Asia)/.test(n) ? 3 : /week/.test(n) ? 3 : /close$/.test(n) ? 2.4 : 1;
  /** the levels that matter, known at T. The ones ATLAS waits at always come first; two that sit on each other become one */
  function choose(ch) {
    const P = ch.plot, a = S.a, foc = S.foc, yn = ch.y(ch.last), side = ch.big ? 4 : 2, C = S.cand; C.length = 0; S.pickL.length = 0; foc.length = 0; if (a) { if (a.q) foc.push(a.q.lvl); else if (a.drop) foc.push(a.drop.px); else if (a.state === 'wait') { if (a.up) foc.push(a.up.lvl); if (a.dn) foc.push(a.dn.lvl); } }
    for (const l of S.levels) { const y = ch.y(l.px); if (y < P.y + 22 || y > P.y + P.h - 6 || ch.x(l.from) > P.x + P.w) continue; l.y = y; l.on = foc.some((p) => Math.abs(p - l.px) < .01); l.sc = l.on ? -1e6 : Math.abs(y - yn) - WEIGHT(l.name) * 16 + (l.taken != null ? 22 : 0); C.push(l); }
    C.sort((x, y) => x.sc - y.sc); let up = 0, dn = 0; for (const l of C) { let hit = false; for (const q of S.pickL) if (Math.abs(q.y - l.y) < 24) { hit = true; break; } if (hit) continue; if (!l.on) { if (l.y < yn) { if (up >= side) continue; up++; } else { if (dn >= side) continue; dn++; } } S.pickL.push(l); }
    return S.pickL;
  }
  const BESIDE = [-12, -17, 12], NEARBY = [-12, -17, 12, 17, -22, 22];                  // how far a name may stand from its line; the level ATLAS looks at tries harder
  function levels(g, ch) {
    const P = ch.plot, xr = P.x + P.w, xn = ch.x(ch.now), deal = !!S.k, xe = deal ? Math.min(xr, xn + 4) : xr, xsL = S.xs; xsL.length = 0; xsL.push(P.x + 5, P.x + P.w * .14, P.x + P.w * .28, P.x + P.w * .42, P.x + P.w * .56); if (!deal) xsL.push(xn + 12, xr); let n = 0;
    if (ch.still && S.twice !== ch.T) { S.twice = ch.T; requestAnimationFrame(() => ch.need()); }
    for (const l of choose(ch)) {
      const id = 'lv' + l.id + l.from, m = ch.labels.mem.get(id), to = l.on || m && ch.frameNo - m.no <= 2 ? 1 : .34; l.v = l.v == null || ch.still ? to : l.v + clamp(to - l.v, -.08, .08); if (Math.abs(l.v - to) > .01) ch.busy = true; g.globalAlpha = l.v;
      const end1 = l.on ? xr : xe, yy = Math.round(l.y) + .5, x0 = clamp(ch.x(l.from), P.x, end1), tk = l.taken != null ? clamp(ch.x(l.taken), x0, end1) : null, end = tk == null ? end1 : tk;
      if (x0 > P.x) { g.strokeStyle = l.on ? 'rgba(236,247,255,.34)' : 'rgba(180,212,244,.20)'; g.lineWidth = 1; g.setLineDash([1.5, 5]); g.beginPath(); g.moveTo(P.x, yy); g.lineTo(x0, yy); g.stroke(); }
      if (end > x0) { g.setLineDash([]); if (l.on) { g.fillStyle = 'rgba(190,232,255,.10)'; g.fillRect(x0, yy - 4, end - x0, 8); } g.strokeStyle = l.on ? 'rgba(246,251,255,.96)' : 'rgba(196,224,250,.52)'; g.lineWidth = l.on ? 1.6 : 1; g.beginPath(); g.moveTo(x0, yy); g.lineTo(end, yy); g.stroke(); }
      if (tk != null && tk < end1) { g.strokeStyle = l.on ? 'rgba(236,247,255,.62)' : 'rgba(190,216,244,.30)'; g.lineWidth = l.on ? 1.3 : 1; g.setLineDash([3, 5]); g.beginPath(); g.moveTo(tk, yy); g.lineTo(end1, yy); g.stroke(); } g.setLineDash([]);
      g.globalAlpha = 1; ch.labels.put({ id, x: P.x + 6, y: l.y, text: `${l.name} ${L.px(l.px)}`, side: 'r', tone: l.on ? 'atlas' : l.taken != null ? 'dim' : 'ink', pri: l.on ? 9 : 6.5 - n++ * .2, weight: l.on ? 620 : 500, xs: xsL, dy: l.on ? NEARBY : BESIDE, alt: ch.big ? null : l.name });
    }
    const m = S.most; if (m) { const y = ch.y(m.p), k = ch.labels.mem.get('most'), seen = k && ch.frameNo - k.no <= 2, xm = S.xm; if (y > P.y + 8 && y < P.y + P.h - 8) { xm.length = 0; if (!deal) xm.push(ch.big ? xr - 10 : xr); if (ch.big) xm.push(xn - 10, P.x + P.w * .6, P.x + P.w * .4, P.x + P.w * .22); else xm.push(P.x + P.w * .42, P.x + P.w * .55, P.x + P.w * .3, xn - 10);
      if (seen && !deal && (ch.big || S.a.state !== 'wait') && Math.abs(y - ch.y(ch.last)) > 17) { g.fillStyle = 'rgba(235,248,255,.95)'; g.beginPath(); g.moveTo(xr - 1, y - 4.5); g.lineTo(xr - 7, y); g.lineTo(xr - 1, y + 4.5); g.fill(); }
      const pr = m.exact ? f0(m.p) : 'about ' + f0(m.p); ch.labels.put({ id: 'most', x: xr - 10, y, side: 'l', text: ch.big ? `Most contracts traded here, ${pr}` : `Most traded ${pr}`, alt: ch.big ? `Most traded ${pr}` : 'Most traded', tone: 'ice', pri: 6.6, xs: xm, dy: ch.big ? [-12, 12] : [-15, 15] }); } }
  }

  // ------------------------------------------------------------------ on the chart: the two roads
  /** entry, exit and goal glide to their new prices; a new plan opens its roads once */
  function glide(ch, dt) {
    const a = S.a; if (!live(a)) { S.in = 0; S.k = null; S.uid = null; return; } const to = S.to; to.e = a.e; to.s = a.stop; to.t = a.goal; if (!S.k || S.uid !== a.uid || ch.still) { S.in = ch.still ? 1 : S.uid === a.uid ? S.in : 0; S.k = { e: to.e, s: to.s, t: to.t }; S.uid = a.uid; }
    const q = ch.still ? 1 : 1 - Math.exp(-dt * 7); for (const i in to) { S.k[i] = mix(S.k[i], to[i], q); if (Math.abs(S.k[i] - to[i]) > .05) ch.busy = true; } S.in = ch.still ? 1 : Math.min(1, S.in + dt * 1.25); if (S.in < 1) ch.busy = true;
  }
  /** one edge of a road: leaves the point thin and lands on its line */
  function edge(g, x0, y0, x1, y1, bend, k, back) {
    const ax = mix(x0, x1, bend), ay = y0, bx = x1, by = mix(y0, y1, .38), q1x = mix(x0, ax, k), q1y = mix(y0, ay, k), mx = mix(ax, bx, k), my = mix(ay, by, k), q2x = mix(q1x, mx, k), q2y = mix(q1y, my, k), nx = mix(bx, x1, k), ny = mix(by, y1, k), rx = mix(mx, nx, k), ry = mix(my, ny, k), ex = mix(q2x, rx, k), ey = mix(q2y, ry, k);
    if (back) { g.lineTo(ex, ey); g.bezierCurveTo(q2x, q2y, q1x, q1y, x0, y0); } else { g.moveTo(x0, y0); g.bezierCurveTo(q1x, q1y, q2x, q2y, ex, ey); }
  }
  function road(g, sx, sy, xc, y1, w, c, f, a, k, lim) {                             // lim: off the picture, the light ends at this height
    const l = xc - w / 2, r = xc + w / 2; if (Math.abs(y1 - sy) >= 3) { g.beginPath(); edge(g, sx, sy, l, y1, .62, k, false); edge(g, sx, sy, r, y1, .74, k, true); g.closePath(); const q = g.createLinearGradient(0, sy, 0, y1); q.addColorStop(0, `rgba(${f},${.16 * a})`); q.addColorStop(.55, `rgba(${f},${.42 * a})`); q.addColorStop(1, `rgba(${c},${.86 * a})`); if (lim != null) { const z = g.createLinearGradient(0, sy, 0, lim); z.addColorStop(0, `rgba(${f},${.16 * a})`); z.addColorStop(.6, `rgba(${c},${.46 * a})`); z.addColorStop(1, `rgba(${c},0)`); g.fillStyle = g.strokeStyle = z; g.fill(); g.lineWidth = 1; g.stroke(); return; } g.fillStyle = q; g.fill(); g.strokeStyle = `rgba(${c},${.55 * a})`; g.lineWidth = 1; g.stroke(); }
    if (k > .9) { const e = (k - .9) * 10 * a, R = w * .5 + 22, z = g.createRadialGradient(0, 0, 0, 0, 0, R); z.addColorStop(0, `rgba(${c},${.75 * e})`); z.addColorStop(.45, `rgba(${c},${.34 * e})`); z.addColorStop(1, `rgba(${c},0)`); g.save(); g.translate(xc, y1); g.scale(1, 17 / R); g.fillStyle = z; g.fillRect(-R, -R, R * 2, R * 2); g.restore(); g.fillStyle = `rgba(255,255,255,${.95 * e})`; g.fillRect(l, y1 - 1.3, w, 2.6); }
  }
  /** a line of light at a price: bright in the middle, gone at both ends */
  function beam(g, x0, x1, y, c, a, h) {
    if (x1 - x0 < 4) return; const q = g.createLinearGradient(x0, 0, x1, 0); q.addColorStop(0, `rgba(${c},0)`); q.addColorStop(.25, `rgba(${c},${a})`); q.addColorStop(.75, `rgba(${c},${a})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(x0, y - .9, x1 - x0, 1.8);
    const R = (x1 - x0) / 2, z = g.createRadialGradient(0, 0, 0, 0, 0, R); z.addColorStop(0, `rgba(${c},${.42 * a})`); z.addColorStop(.35, `rgba(${c},${.20 * a})`); z.addColorStop(.7, `rgba(${c},${.06 * a})`); z.addColorStop(1, `rgba(${c},0)`); g.save(); g.translate((x0 + x1) / 2, y); g.scale(1, h / R); g.fillStyle = z; g.fillRect(-R, -R, R * 2, R * 2); g.restore();
  }
  /** goal and exit take their place before every other word: outside their line at the right edge; off the picture they are pinned to it. rows = the same words, longest first: [first row, second row] */
  function sign(g, ch, id, price, dir, rows, tone) {
    const P = ch.plot, y0 = ch.y(price), off = y0 < P.y + 4 ? -1 : y0 > P.y + P.h - 4 ? 1 : 0, z = ch.big ? 14 : 13, fa = font(z, 660), fb = font(13, 500), xr = P.x + P.w - 3; let at = null;
    for (const [t1, t2] of rows) { const w = Math.ceil(Math.max(ch.labels.width(t1, fa), t2 ? ch.labels.width(t2, fb) : 0)) + 12, h = t2 ? 38 : 22, x = xr - w; for (let i = 0; i < 9 && !at; i++) { const y = off ? (off < 0 ? P.y + 3 + i * 9 : P.y + P.h - h - 3 - i * 9) : i < 6 ? y0 + dir * (h / 2 + 7 + i * 7) - h / 2 : y0 - dir * (h / 2 + 7 + (i - 6) * 7) - h / 2; if (ch.labels.free(x, y, w, h)) at = { x, y, w, h, t1, t2 }; } if (at) break; }
    if (!at) { const [t1] = rows[rows.length - 1], w = Math.ceil(ch.labels.width(t1, fa)) + 12, h = 22; at = { x: xr - w, y: clamp(off ? off < 0 ? P.y + 3 : P.y + P.h - h - 3 : y0 + dir * (h / 2 + 7) - h / 2, P.y + 2, P.y + P.h - h - 2), w, h, t1, t2: '' }; }
    ch.labels.block(at.x - 2, at.y - 1, at.w + 4, at.h + 2); ch.labels.placed.push({ id, x: at.x, y: at.y, w: at.w, h: at.h, o: { id, text: at.t1 } }); g.globalAlpha = .72; g.fillStyle = '#01040a'; g.beginPath(); g.roundRect(at.x, at.y, at.w, at.h, 5); g.fill(); g.globalAlpha = 1; g.textAlign = 'right'; g.textBaseline = 'middle'; g.font = fa; g.fillStyle = TONE[tone] || tone; g.fillText(at.t1, xr - 6, at.y + 11.5); if (at.t2) { g.font = fb; g.fillStyle = TONE.soft; g.fillText(at.t2, xr - 6, at.y + 28); } g.textAlign = 'left';
  }
  /** where the light of a road has to end when its line is off the picture */
  const limit = (ch, y) => { const P = ch.plot; return y < P.y + 4 ? P.y + 27 : y > P.y + P.h - 4 ? P.y + P.h - 27 : null; };
  const away = (ch, p) => { const d = p - ch.last, y = ch.y(p), P = ch.plot; return y < P.y + 4 || y > P.y + P.h - 4 ? `, ${L.pts(d)} ${d > 0 ? 'up' : 'down'}` : ''; };
  function roads(g, ch, dt) {
    glide(ch, dt); trades(g, ch); way(g, ch); if (S.a && S.a.state === 'far' && S.a.q.to != null) back(g, ch, ch.y(S.a.q.to), ch.x(ch.now) + (ch.big ? 46 : 20), 1); if (!S.k) return; const a = S.a, P = ch.plot, big = ch.big, on = a.state === 'on', xn = ch.x(ch.now), xr = P.x + P.w, yn = ch.y(ch.last), k = ease(S.in), sx = on ? xn + 4 : xn + (big ? 46 : 20), x1 = xr - (big ? 12 : 4), room = x1 - sx, ye = ch.y(S.k.e), yt = ch.y(S.k.t), ys = ch.y(S.k.s), sy = on ? yn : ye, r = a.rec; if (room < 24) return;
    const full = Math.min(big ? 150 : 78, room * .80), odds = !on && r, wg = odds ? clamp(full * r.goal / r.n / .6, 8, full) : full * .42, we = odds ? clamp(full * r.exit / r.n / .6, 8, full) : full * .42, xc = sx + room * .56, up = yt < sy; beam(g, sx, x1, yt, BUY, .8 * k, 15); beam(g, sx, x1, ys, a.even ? GREY : SELL, (a.even ? .45 : .8) * k, 15);
    road(g, sx, sy, xc, ys, a.even ? 9 : we, a.even ? GREY : SELL, a.even ? FG : FS, a.even ? .6 : .92, k, limit(ch, ys)); road(g, sx, sy, xc, yt, wg, BUY, FB, 1, k, limit(ch, yt));
    if (!on) back(g, ch, sy, sx, k, a.state === 'ready');
    const min = a.state === 'touched' && !(a.q && a.q.back), G = `Goal +${L.usd(a.win)}`, R = a.even ? 'Exit about $0' : `Risk ${L.usd(a.risk)}`, G2 = min && a.kind === 'sr' ? G + ' or more' : min ? G.replace('+', 'about +') : G, R2 = min ? R + ' or more' : R, ga = away(ch, a.goal), ra = away(ch, a.stop), n1 = odds ? big ? `${r.goal} of ${r.n} got here` : `${Math.round(r.goal / r.n * 100)}% got here` : '', n2 = odds ? big ? `${r.exit} of ${r.n} ended here` : `${Math.round(r.exit / r.n * 100)}% ended here` : '';
    sign(g, ch, 'goal', a.goal, up ? -1 : 1, ga ? [[G + ga, n1], [G + ga, ''], [G, '']] : [[G2, n1], [G, n1], [G2, ''], [G, '']], 'buy'); sign(g, ch, 'risk', a.stop, up ? 1 : -1, ra ? [[R + ra, n2], [R + ra, ''], [R, '']] : [[R2, n2], [R, n2], [R2, ''], [R, '']], a.even ? 'soft' : 'sell'); const y0 = clamp(Math.min(yt, ys, sy), P.y, P.y + P.h), y1 = clamp(Math.max(yt, ys, sy), P.y, P.y + P.h); ch.labels.block(sx, y0, xr - sx, y1 - y0);
    ch.tag({ p: a.goal, tone: 'buy', pri: 3 }); ch.tag({ p: a.stop, tone: a.even ? 'soft' : 'sell', pri: 2 }); if (!on) ch.tag({ p: a.q && a.q.to != null && !a.q.back ? a.q.to : a.e, tone: 'white', pri: 2.5 });
  }
  /** the way back: a dotted path from now to the price where ATLAS wants the candle to end */
  function back(g, ch, y, x, k, only) {
    const xn = ch.x(ch.now), yn = ch.y(ch.last); if (!only) { g.strokeStyle = `rgba(240,249,255,${.85 * k})`; g.lineWidth = 1.6; g.setLineDash([1.6, 5]); g.lineCap = 'round'; g.beginPath(); g.moveTo(xn + 5, yn); g.bezierCurveTo(xn + (x - xn) * .75, yn, xn + (x - xn) * .5, y, x, y); g.stroke(); g.setLineDash([]); g.lineCap = 'butt'; }
    g.fillStyle = '#02060c'; g.strokeStyle = '#fff'; g.lineWidth = 1.8; g.beginPath(); g.arc(x, y, 4.4, 0, 7); g.fill(); g.stroke(); const a = S.a; if (a.state === 'far') { g.strokeStyle = 'rgba(236,247,255,.5)'; g.lineWidth = 1.2; g.setLineDash([3, 5]); g.beginPath(); g.moveTo(x + 7, Math.round(y) + .5); g.lineTo(ch.plot.x + ch.plot.w, Math.round(y) + .5); g.stroke(); g.setLineDash([]); ch.tag({ p: a.q.to, tone: 'white', pri: 2.5 }); }
  }
  /** before a level is touched: how far price still is, up and down */
  const ALONG = [0, -22, 22, -44, 44, -66, 66];
  function way(g, ch) {
    const a = S.a; if (!a || a.state !== 'wait') return; const P = ch.plot, xn = ch.x(ch.now), big = ch.big, x = Math.round(big ? Math.min(P.x + P.w - 40, xn + 64) : P.x + P.w - 8) + .5, y0 = ch.y(ch.last), off = big ? 5 : 15;
    for (const q of [a.up, a.dn]) { if (!q) continue; const yl = ch.y(q.lvl), y1 = clamp(yl, P.y + 5, P.y + P.h - 5), s = q.up ? -1 : 1, in_ = yl === y1, main = q === a.near; if (in_) ch.tag({ p: q.lvl, tone: main ? 'white' : 'soft', pri: main ? 2.6 : 2.2 }); if ((y1 - y0) * s < 34) continue;
      const c = main ? 1 : .55, z = g.createLinearGradient(0, y0, 0, y1); z.addColorStop(0, 'rgba(166,225,255,.10)'); z.addColorStop(1, `rgba(236,248,255,${.95 * c})`); g.strokeStyle = z; g.lineWidth = 1.6; g.setLineDash([2, 6]); g.lineCap = 'round'; g.beginPath(); g.moveTo(x, y0 + s * off); g.lineTo(x, y1 - s * 9); g.stroke(); g.setLineDash([]); g.lineCap = 'butt'; g.fillStyle = `rgba(242,250,255,${c})`; g.beginPath(); g.moveTo(x, y1 - s * 2); g.lineTo(x - 5, y1 - s * 11); g.lineTo(x + 5, y1 - s * 11); g.closePath(); g.fill();
      ch.labels.block(x - 6, Math.min(y0 + s * off, y1), 12, Math.abs(y1 - y0) - off); const w = q.up ? 'up' : 'down', ym = mix(y0, y1, .62), dy = q.up ? S.dyU : S.dyD; dy.length = 0; for (const e of ALONG) if (!in_ || (ym + e - y0) * s > 12 && (y1 - ym - e) * s > 13) dy.push(e); if (!dy.length) continue; ch.labels.put({ id: 'way' + w, x, y: ym, side: big ? 'r' : 'l', text: in_ ? `${L.pts(q.dist)} ${w}` : `${q.name.replace(/^the /, '')}, ${L.pts(q.dist)} ${w}`, alt: `${L.n0(q.dist)} ${w}`, tone: main ? 'white' : 'soft', pri: main ? 8.8 : 8.4, weight: 600, xs: big ? [x + 8, x - 8] : [x - 8], dy }); }
  }
  /** the trades of the day: where in, where out, what it made. A win lights its goal line and stops there */
  function trades(g, ch) {
    const T = ch.T, P = ch.plot, xr = P.x + P.w; for (const t of S.trades) { const over = T >= t.out, x0 = ch.x(t.on), x1 = over ? ch.x(t.out) : ch.x(ch.now); if (t.on > T || x1 < P.x || x0 > xr) continue; const y0 = ch.y(t.entry), y1 = over ? ch.y(t.won ? t.goal : t.x) : ch.y(ch.last), c = over ? t.won ? BUY : SELL : '236,248,255';
      if (over && T - t.out < 2400) { const f = 1 - clamp((T - t.out - 1800) / 600, 0, 1); beam(g, Math.max(P.x, x0 - 20), Math.min(xr, x1 + (ch.big ? 220 : 90)), y1, c, .95 * f, 22); }
      g.strokeStyle = `rgba(${c},${over ? .9 : .6})`; g.lineWidth = over ? 1.6 : 1.2; g.setLineDash(over ? [5, 4] : [2, 4]); g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); g.setLineDash([]); g.fillStyle = '#02060c'; g.strokeStyle = '#fff'; g.lineWidth = 1.7; g.beginPath(); g.arc(x0, y0, 4.2, 0, 7); g.fill(); g.stroke();
      if (!over) { ch.labels.put({ id: 'entry', x: x0 - 8, y: y0, side: 'l', text: `${t.dr > 0 ? 'Bought' : 'Sold'} at ${L.px(t.entry)}`, tone: 'white', pri: 8.6, weight: 600, xs: [x0 - 8, x0 - 40, x0 - 90, x0 - 150], dy: [0, 13, -13] }); continue; }
      const q = g.createRadialGradient(x1, y1, 0, x1, y1, 16); q.addColorStop(0, `rgba(${c},.85)`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(x1 - 16, y1 - 16, 32, 32); g.fillStyle = t.won ? '#eafaff' : '#ffe1da'; g.beginPath(); g.arc(x1, y1, 4.4, 0, 7); g.fill();
      ch.labels.put({ id: 'res' + t.uid, x: x1 + 9, y: y1, side: 'r', text: `ATLAS ${t.won ? 'won' : 'lost'} ${L.usd(t.usd)}`, alt: L.money(t.usd), tone: t.won ? 'buy' : 'sell', pri: 9, weight: 660, size: 14, xs: [x1 + 9, x1 - 112, x1 - 54], dy: t.won === t.dr > 0 ? [-16, 16, 0, -34, 34] : [16, -16, 0, 34, -34] }); }
  }

  // ------------------------------------------------------------------ the front line under the candles: bought minus sold, counted per five minutes
  function flow(g, ch) {
    const B = ch.stripBox; if (B.h < 12) return; const D = Mix.app.day, one = ch.tf < 5, V = one ? S.five : ch.vis, v = ch.view, xe = Math.min(B.x + B.w, ch.x(ch.now)); if (one) { V.length = 0; const n = D.at(ch.T).n; for (let i = n - 1; i >= 0 && D.bars[i].t + 300 > v.t0; i--) if (D.bars[i].t < v.t1) V.push(D.bars[i]); }
    const m = B.y + B.h / 2, bw = one ? ch.bw * 5 / ch.tf : ch.bw, w = Math.max(1, Math.min(17, bw * .62)), H = B.h / 2 - 1; let top = 1; for (const b of V) if (b.d != null) top = Math.max(top, Math.abs(b.d)); S.top = S.top && !ch.still ? mix(S.top, top, .12) : top; if (Math.abs(S.top - top) > top * .01) ch.busy = true;
    g.save(); g.beginPath(); g.rect(B.x, B.y - 1, B.w, B.h + 2); g.clip(); g.fillStyle = 'rgba(180,212,244,.22)'; g.fillRect(B.x, Math.round(m), xe - B.x, 1); const said = S.said, foc = S.asked && said ? said.t : null, xf = ch.x(D.flow0), words = D.flow0 > D.t0 && xf - B.x > ch.labels.width('Recorded from 9:30 AM on', font(13, 500)) + 18;
    for (const b of V) { const x = ch.x(b.t) + bw / 2 - w / 2; g.globalAlpha = foc == null || (foc < b.t + Math.max(300, ch.tf * 60) && foc + 300 > b.t) ? 1 : .36; if (b.d == null) { if (!b.forming && !(words && b.t < D.flow0)) { g.fillStyle = 'rgba(160,190,222,.28)'; g.fillRect(x + w / 2 - .75, m - .5, 1.5, 1.5); } continue; } const h = Math.max(1.5, Math.sqrt(Math.abs(b.d) / S.top) * H), up = b.d > 0, y = up ? m - h : m + 1, q = g.createLinearGradient(0, m, 0, up ? m - h : m + h); q.addColorStop(0, `rgba(${up ? BUY : SELL},.35)`); q.addColorStop(1, `rgba(${up ? BUY : SELL},1)`); g.fillStyle = q; g.fillRect(x, y, w, h); } g.globalAlpha = 1; g.restore();
    g.textBaseline = 'middle'; if (words) { g.font = font(13, 500); g.textAlign = 'left'; g.fillStyle = TONE.dim; g.fillText('Recorded from 9:30 AM on', B.x + 8, m - 8); }
    const d = said && said.bar.d, x = ch.W - 6; g.textAlign = 'right'; if (d != null && ch.tf <= 5) { g.font = font(13, 660); g.fillStyle = d < 0 ? TONE.sell : TONE.buy; g.fillText(d === 0 ? 'even' : `${d > 0 ? '+' : '−'}${L.n0(d)}`, x, m - 9); g.font = font(13, 500); if (d) g.fillText(d > 0 ? 'bought' : 'sold', x, m + 9); } else { g.font = font(13, 500); g.fillStyle = TONE.buy; g.fillText('bought', x, m - 9); g.fillStyle = TONE.sell; g.fillText('sold', x, m + 9); } g.textAlign = 'left';
  }

  // ------------------------------------------------------------------ the panel
  const row = (l) => { const s = l.size == null ? 0 : clamp(l.size / 3, .04, 1), up = l.dir > 0; return `<li data-t="${l.t}" class="${up ? 'up' : 'dn'}"><b>${hm(l.t, false)}</b><p>${Mix.esc(l.short)}<small>${Mix.esc(l.flow2)}</small>${l.atlas.map((x) => `<em>${Mix.esc(x)}</em>`).join('')}</p><i style="--s:${s.toFixed(3)}"></i></li>`; };
  function panel(app) {
    app.panel.innerHTML = `<section class="atlas"><div class="top"><ol class="steps">${'<li><u></u><span></span></li>'.repeat(4)}</ol><div class="track" hidden><div class="rail"><i class="r"></i><i class="g"></i><u></u><b></b></div><p><span class="x"></span><span class="t"></span></p></div><div class="today" hidden><b></b><p></p></div></div><h2></h2><p class="deal"></p><p class="more1"></p><div class="two" hidden><div class="risk"><small></small><b></b></div><div class="goal"><small></small><b></b></div></div><div class="ends" hidden><div class="bar"><i class="g"></i><i class="m"></i><i class="r"></i></div><p></p></div><p class="won"></p><p class="won2"></p></section><section class="cock">${['size', 'push', 'place'].map((c) => `<div class="${c}"><svg viewBox="0 0 120 66" aria-hidden="true"><path class="t" d="M12 60A48 48 0 0 1 108 60"/><path class="v" pathLength="100" d="${c === 'push' ? 'M60 12A48 48 0 0 1 108 60' : 'M12 60A48 48 0 0 1 108 60'}"/><circle r="5"/></svg><b></b><small></small></div>`).join('')}</section><section class="tape"><button class="more" aria-expanded="false"><span class="l">Every candle in plain words</span><span class="s">All candles</span></button><ul></ul></section>`;
    const q = (s) => $(s, app.panel); S.el = { at: q('.atlas'), steps: q('.steps'), li: [...app.panel.querySelectorAll('.steps li')], track: q('.track'), rail: q('.rail'), tx: q('.track .x'), tt: q('.track .t'), today: q('.today'), tb: q('.today b'), tp: q('.today p'), h: q('h2'), deal: q('.deal'), more: q('.more1'), two: q('.two'), risk: q('.risk b'), riskS: q('.risk small'), goal: q('.goal b'), goalS: q('.goal small'), ends: q('.ends'), bar: q('.ends .bar'), endP: q('.ends p'), won: q('.won'), won2: q('.won2'), ul: q('.tape ul'), ck: ['size', 'push', 'place'].map((c) => { const e = q('.' + c); return { e, v: $('.v', e), dot: $('circle', e), b: $('b', e), s: $('small', e) }; }) };
    const more = q('.more'); S.open = (on) => { if (!app.phone) on = false; app.panel.classList.toggle('open', on); more.setAttribute('aria-expanded', on); app.panel.scrollTop = 0; }; more.onclick = () => S.open(!app.panel.classList.contains('open'));
    S.el.ul.onclick = (e) => { const li = e.target.closest('li'); if (!li) return; const t = +li.dataset.t; S.open(false); pick(app, t); show(app, t); }; S.el.ul.onpointerover = (e) => { if (e.pointerType !== 'mouse') return; const li = e.target.closest('li'); if (li) pick(app, +li.dataset.t); }; S.el.ul.onpointerleave = (e) => { if (e.pointerType === 'mouse') pick(app, null); };
  }
  const set = (e, t) => { if (e.textContent !== t) e.textContent = t; }, hide = (e, v) => { if (e.hidden !== v) e.hidden = v; };
  function drawAtlas(app, a) {
    const E = S.el, ph = app.phone, on = a.state === 'on', none = a.state === 'none' || a.state === 'pass'; if (E.at.dataset.s !== a.state) E.at.dataset.s = a.state; hide(E.steps, on || none); hide(E.track, !on); hide(E.today, !none);
    if (on) { const t = a.trade, f = (p) => clamp((p - t.stop0) / (t.goal - t.stop0), 0, 1) * 100, st = E.rail.style; st.setProperty('--e', f(t.entry).toFixed(2) + '%'); st.setProperty('--x', f(a.stop).toFixed(2) + '%'); st.setProperty('--n', f(t.entry + (a.usd + L.COST) / L.MNQ * t.dr).toFixed(2) + '%'); E.track.classList.toggle('even', a.even); E.track.classList.toggle('neg', a.usd < 0); set(E.tx, a.even ? 'Exit about even' : `Exit −${L.usd(a.risk)}`); set(E.tt, `Goal +${L.usd(a.win)}`); }
    else if (none) { const d = a.day; set(E.tb, d.big); E.tb.className = d.n ? d.sum < 0 ? 'dn' : 'up' : ''; set(E.tp, d.small); }
    else E.li.forEach((li, i) => { set(li.lastChild, a.steps[i]); const c = a.cross === i ? 'no' : i < a.lit ? 'on' : i === a.lit && !a.cross ? 'now' : ''; if (li.className !== c) li.className = c; const v = (i < a.lit ? 1 : i === a.lit && !a.cross ? a.part : 0).toFixed(3); if (li._f !== v) { li._f = v; li.style.setProperty('--f', v); } });
    set(E.h, a.need); set(E.deal, none && (a.deal === a.day.small || ph && app.free < 690 && a.need.length + (a.deal || '').length > 170) ? '' : a.deal || '');   // on the smallest phones the older reason is in the candle list only
     const key = [a.uid, a.state, a.lit, a.risk, a.win, a.rec && a.rec.n, ph, app.free < 780].join(); if (key === S.aKey) return; S.aKey = key; const over = a.state === 'won' || a.state === 'lost', r = a.rec, odds = r && !on;
    set(E.more, [a.more, a.grow].filter(Boolean).join(' ')); hide(E.two, ph || a.risk == null || a.win == null); if (a.risk != null && a.win != null) { set(E.risk, a.even ? 'about $0' : L.usd(a.risk)); set(E.goal, '+' + L.usd(a.win)); const min = a.state === 'touched' && !(a.q && a.q.back); set(E.riskS, over ? 'It risked' : on ? 'It can lose' : min ? 'Risk, at least' : 'Risk with one micro'); set(E.goalS, over ? 'The goal was' : on ? 'It can make' : min ? a.kind === 'sr' ? 'Goal, at least' : 'Goal, about' : 'Goal'); }
    hide(E.ends, !odds || ph); if (odds) { const s = E.bar.style; s.setProperty('--g', (r.goal / r.n * 100).toFixed(2) + '%'); s.setProperty('--r', (r.exit / r.n * 100).toFixed(2) + '%'); set(E.endP, ph ? '' : r.ends); } set(E.won, !r || on && ph ? '' : ph ? app.free < 780 ? r.brief : r.line : r.text); set(E.won2, !r || on || !ph ? '' : r.split);
  }
  /** three instruments: how big the candle was, who pushed, where price stands in the day so far */
  const spot = (e, k) => { const a = Math.PI * (1 - clamp(k, 0, 1)); e.setAttribute('cx', (60 + 48 * Math.cos(a)).toFixed(1)); e.setAttribute('cy', (60 - 48 * Math.sin(a)).toFixed(1)); };
  function cock(app, l, T) {
    const [A, B, C] = S.el.ck, z = l && l.size, b = l && l.bar; set(A.b, z == null ? '-' : L.times(z) + 'x'); set(A.s, z == null ? 'no count' : 'the usual size'); A.v.style.strokeDashoffset = 100 - (z == null ? 0 : clamp(z / 3, .01, 1) * 100); spot(A.dot, 1 / 3); A.e.dataset.d = l && l.dir > 0 ? 'up' : 'dn';
    const d = b && b.d; set(B.b, d == null ? '-' : d === 0 ? 'even' : (d > 0 ? '+' : '−') + L.n0(d)); set(B.s, d == null ? 'not recorded' : d === 0 ? 'bought and sold' : d > 0 ? 'more bought' : 'more sold'); const f = d == null ? 0 : clamp(Math.abs(d) / Math.max(1, b.v) / .2, .01, 1); B.v.style.strokeDashoffset = 100 - f * 100; B.e.dataset.d = d >= 0 ? 'up' : 'dn'; B.v.setAttribute('d', d >= 0 ? 'M60 12A48 48 0 0 1 108 60' : 'M60 12A48 48 0 0 0 12 60'); spot(B.dot, .5);
    const r = L.range(app.day, T); set(C.b, L.n0(r.hi - r.lo)); set(C.s, 'points today'); C.v.style.strokeDashoffset = 0; spot(C.dot, r.at);
  }
  /** point at one candle and say it; null = back to the newest */
  function pick(app, t) { S.pick = t; S.lineKey = ''; app.need(); }
  /** bring a candle from the list into view */
  function show(app, t) { const ch = app.ch, P = ch.plot, x = ch.x(t); if (x > P.x + 24 && x < P.x + P.w - 24) return; app.pause(); const s = ch.view.t1 - ch.view.t0; ch.fit({ t0: t - s * .62, t1: t + s * .38 }, 520); ch.away(true); }
  function drawTape(app, T) { const n = app.day.at(T).n, k = app.phone ? 14 : 30, key = app.dayId + n + ':' + S.trades.filter((t) => t.out <= T).length; if (S.tapeKey === key) return; const one = S.tapeN === app.dayId + (n - 1), A = L.tape(app.day, T, app.brain, k), ul = S.el.ul; S.tapeKey = key; S.tapeN = app.dayId + n; ul.innerHTML = A.map(row).join(''); if (one && ul.firstChild) ul.firstChild.classList.add('new'); }

  // ------------------------------------------------------------------ the top line: first the answer, then one candle in plain words
  /** the candle to speak about while nobody points at one. While the day plays only candles that matter speak, each for 3.5 seconds or more; when ATLAS's answer changes, the newest candle comes with it */
  function speak(app, T) {
    const l = L.last(app.day, T, app.brain, app.tf !== 5); if (!l || !app.playing) { S.held = l; S.until = 0; return l; } const now = performance.now(), h = S.held; if (!h || h.t > T || h.t + 300 > T || T - h.t > 7200) { S.held = l; S.until = now + (l.hot ? 3500 : 0); return l; }
    if (l.t !== h.t && now >= S.until && (l.hot || S.fresh || T - h.t > 2700)) { S.fresh = false; S.held = l; if (l.hot) S.until = now + 3500; } return S.held;
  }
  function talk(app, a, l, asked) {
    const e = S.line, ph = app.phone, big = a.state === 'on' ? L.money(a.usd) : '', w = app.side ? document.getElementById('line').clientWidth : innerWidth, key = asked ? 'a' + l.t + app.tf : [a.answer, big, ph ? l && l.t : a.need, w, app.tf].join('|'); if (key === S.lineKey && (asked || S.q1.isConnected)) return; S.lineKey = key;
    if (asked) { app.say(l.text); return; } let t = '', c = a.need; if (ph) { c = ''; if (l) { const f = font(13, 500), room = (q) => w - 30 - app.ch.labels.width(q, font(13, 640)) - 8, fits = (q) => l.tight.find((x) => app.ch.labels.width(x, f) <= room(q)); t = app.tf === 5 ? hm(l.t, false) : `${hm(l.t, false)} to ${hm(l.t + 300, false)}`; c = fits(t); if (!c) c = fits(t = hm(l.t, false)) || ''; if (!c) t = ''; } }
    app.say(`${a.answer}${big ? ` ${big} ${a.tail}.` : ''} ${c}`); e.className = 'say'; set(S.q1.firstChild, a.answer); set(S.q1.lastChild, big ? big + ' now' : ''); S.q1.lastChild.className = a.usd < 0 ? 'dn' : ''; set(S.q2.firstChild, t); set(S.q2.lastChild, c); e.textContent = ''; e.append(S.q1, S.q2);
  }
  const two = () => { const s = document.createElement('span'); s.append(document.createElement('b'), document.createElement('i')); return s; };

  Mix.modes.desk = {
    id: 'desk', name: 'Desk', line: '',
    /** every day starts at the same minute, so the start gives nothing away */
    start: (app) => app.day.d0 + 3 * 3600,
    mount(app) {
      S = { levels: [], cand: [], pickL: [], foc: [], xs: [], xm: [], five: [], to: {}, trades: [], a: null, k: null, in: 0, pick: null, most: null, until: 0, slow: 0, dyU: [], dyD: [], line: document.getElementById('line'), q1: two(), q2: two() }; S.q1.className = 'q1'; S.q2.className = 'q2'; const ch = app.ch; ch.grow = true; panel(app);
      ch.addLayer({ id: 'levels', z: -3, draw: levels }); ch.addLayer({ id: 'roads', z: 4, draw: roads }); ch.addLayer({ id: 'flow', z: 5, clip: false, draw: flow });
      const five = (e) => Math.floor((app.tf === 5 ? e.bar.t : e.t) / 300) * 300; ch.on('tap', (e) => { const l = e.bar && L.line(app.day, five(e), app.T, app.brain); pick(app, l && l.t !== S.pick ? l.t : null); }); ch.opts.cross = true; const read = (e) => { const t = e && e.on !== false && e.bar ? five(e) : null; if (t !== S.hov) { S.hov = t; app.need(); } }; ch.on('hold', read); ch.on('hover', read); ch.on('back', () => pick(app, null)); app.panel.parentNode.addEventListener('pointerdown', S.out = (e) => { if (S && app.panel.classList.contains('open') && !e.target.closest('#panel')) S.open(false); });
      /** the replay slows down where there is something to read, by what is known at that second only */
      app.pace = (T) => { const a = S.a, up = Math.max(1, Math.sqrt(app.speed / 240)), k = (v) => Math.min(1, v * up / app.speed); return a && a.state === 'on' && T - a.trade.on < 300 ? k(40) : performance.now() < S.slow || performance.now() < S.until ? k(72) : a && /touched|ready|far/.test(a.state) ? k(130) : 1; };
    },
    resize(app) { if (S) { S.lineKey = S.aKey = ''; S.stripH = null; } },
    day() { S.pick = null; S.k = null; S.uid = null; S.held = null; S.at = null; S.min = S.tapeKey = S.tapeN = S.lineKey = S.aKey = ''; },
    update(app, T) {
      const D = app.day, ch = app.ch, n = D.at(T).n, min = app.dayId + Math.floor(T / 60) + ':' + n, strip = D.flow0 === D.t0 || T >= D.flow0 + 300 ? app.phone ? 40 : 58 : 0; if (S.stripH !== strip) { S.stripH = strip; ch.setStrip(strip); }
      const a = S.a = L.atlas(D, T), st = a.uid + a.state; const jump = S.at == null || Math.abs(T - S.at) > 90; S.at = T; if (st !== S.st) { if (S.st && app.playing && !jump && a.state !== 'none') S.slow = performance.now() + 2600; S.fresh = !!S.st; S.st = st; } if (S.min !== min) { S.min = min; S.levels = L.levels(D, T); S.trades = L.trades(D, T); S.most = L.most(D, T, ch.light); }
      const deal = live(a); ch.at = app.phone && deal ? .66 : .72; const air = (ch.view.p1 - ch.view.p0) / ch.plot.h * (app.phone ? 46 : 44), up = deal && a.goal > a.stop ? 1 : -1; ch.keep = deal ? [a.e, a.stop - up * air, a.goal + up * air] : a.state === 'wait' ? [a.up && a.up.lvl, a.dn && a.dn.lvl] : a.q ? [a.q.lvl] : a.state === 'won' ? [a.goal] : null; ch.rayDim = deal ? .30 : 1;
      if (S.pick != null && S.pick + 300 > T) S.pick = null; const wide = app.tf !== 5, ask = (t) => t != null && L.line(D, t, T, app.brain, wide), own = ask(S.hov) || ask(S.pick), l = own || speak(app, T), mk = l ? l.t + ':' + app.tf : ''; S.said = l; S.asked = !!own; if (mk !== S.mk) { S.mk = mk; ch.mark(l && !wide ? l.bar : null); for (const li of S.el.ul.children) li.classList.toggle('sel', !!l && +li.dataset.t === l.t); }
      talk(app, a, l, !!own); drawAtlas(app, a); drawTape(app, T); if (!app.phone && S.ckKey !== mk + min) { S.ckKey = mk + min; cock(app, l, T); }
    },
    unmount(app) { app.panel.parentNode.removeEventListener('pointerdown', S.out); app.ch.grow = false; app.say(''); S = null; }
  };
})(window.Mix);
