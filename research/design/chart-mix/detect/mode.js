/* The move detective, part 2: the page. Tap a candle: the camera glides to it, the candle stretches open and shows who bought and who sold at every price inside it.
   The numbers come from logic.js. Light = one WebGL layer (light.js), ink = 2D layers here. The candle opens by stretching TIME: ch.x() gives its five minutes a wide slot,
   prices keep the chart's own scale, so every row, level and price lines up exactly. Every word about a price stands in one column on the right, at that price.
   Mix.modes.detect.open('0940') opens a candle from code. */
(function (Mix) {
  'use strict';
  const M = window.FrontModel, MC = window.MixChart, { clamp, mix, f0, f2, hm } = M, font = MC.font, BUY = '#9fe3ff', SELL = '#ffa294', ICE = '#c3eaff', INK = '#f4faff', SOFT = '#b7c7dc', DIM = '#93a6be';
  const ease = (k) => 1 - Math.pow(1 - clamp(k, 0, 1), 3), sm = MC.smooth, $line = () => document.getElementById('line');
  let D = null, app = null, ch = null, G = null, X = null;
  const S = { c: null, want: null, k: 0, ex: 0, n: -1, T: 0, focus: null, fk: 1, fd: 0, row: null, html: '', wait: 0, peek: 0, lens: [], lv: 0 };

  // ------------------------------------------------------------------ where things stand: context | sold numbers | the glass | bought numbers | words
  let Q = null, Qk = -1;
  function geo() {
    if (Q && Qk === ch.frameNo && Q.W0 === ch.W && Q.H0 === ch.H && Q.c === S.c) return Q; const c = S.c || S.want, P = ch.plot, big = ch.big, num = big ? 66 : c && c.flow && Math.max(c.flow.b, c.flow.s) > 9999 ? 52 : 44, col = big ? 186 : 103, right = big ? P.x + P.w - 12 : ch.W - 7, end = right - col, ctx = big ? 280 : 65, gw = clamp((end - P.x - ctx - num * 2) / 2, 54, 205), W = 2 * (gw + num), tiles = big ? 0 : 68, band = big ? 0 : tiles - (ch.H - P.y - P.h) + 2, tail = c && !c.flow ? (big ? 58 : 46) : big ? 34 : 14;
    Qk = ch.frameNo; return (Q = { W0: ch.W, H0: ch.H, c: S.c, P, big, num, gw, W, col, right, end, band, tiles, x0: end - W, top: P.y + (big ? 62 : 48), bot: P.y + P.h - band - tail, z: big ? 14 : 13 });
  }
  function view(c) {
    const was = S.c; S.c = c; Q = null; const g = geo(); S.c = was; Q = null; const s = (g.big ? 15 : 9) / 300, t0 = c.t - (g.x0 - g.P.x) / s, h = g.bot - g.top, own = Math.max(c.h - c.l, 1); let hi = c.h, lo = c.l;
    for (const b of app.day.bars.slice(Math.max(0, c.i - (g.big ? 9 : 6)), c.i)) { hi = Math.max(hi, b.o, b.c); lo = Math.min(lo, b.o, b.c); } hi -= Math.min(hi - c.h, 34 * own / h);                                 // the candles before it stay whole (they may stand beside the words on top) ...
    const room = own / .74, over = hi - c.h + c.l - lo; if (own + over > room) { const k = (room - own) / over; hi = c.h + (hi - c.h) * k; lo = c.l - (c.l - lo) * k; }                                            // ... as long as the opened one keeps three quarters of the height
    const ppt = Math.min(h / (hi - lo), h / (g.big ? 26 : 20)), p1 = (hi + lo) / 2 + ((g.top + g.bot) / 2 - g.P.y) / ppt; return { t0, t1: t0 + g.P.w / s, p1, p0: p1 - g.P.h / ppt };
  }
  const at = (t) => D.look(app.day, t), count = (T) => D.closed(app.day, T), lastClosed = (T) => { const n = count(T); return n ? app.day.bars[n - 1].t : null; };

  // ------------------------------------------------------------------ a case opens and closes
  function open(t, o) {
    o = o || {}; const c = at(t), now = ch.still || o.quick; if (!c) { app.say(`The recording stopped inside the ${hm(t)} candle, so it is not read.`); return; } S.peek = 0; if (app.T < c.end) { S.own = true; app.seek(c.end); } if (ch.tf !== 5) app.setTf(5); S.want = c; S.focus = null; S.fk = 1; S.row = null; S.T = app.T; S.n = count(app.T); ch.mark(null); axes(false); ch.fit(view(c), now ? 0 : 950); S.wait = S.c && S.c !== c ? 0 : .16;
    if (now) { S.c = c; S.k = 1; } tell(c, !now); panel(); app.need();
  }
  const axes = (on) => { ch.opts.sessions = ch.opts.now = ch.opts.axis = on; }, IDLE = 'Every lens marks a move worth a look. Tap one, or any candle, to open it.';
  function shut(follow) { if (!S.want && !S.c) return; S.want = null; S.peek = 0; S.focus = S.row = null; S.html = ''; axes(true); if (ch.still) { S.c = null; S.k = 0; } if (follow !== false) ch.follow(true); app.say(IDLE); panel(); app.need(); }
  function step(d) {
    const day = app.day, from = S.want ? S.want.t : (lastClosed(app.T) || day.t0) + (d > 0 ? 0 : 300), t = D.step(day, from, d); app.pause(); if (t != null) return open(t);
    if (d > 0) { const e = day.bars[D.whole(day) - 1].t; if (!S.want || S.want.t !== e) open(e); app.say(`No other move worth a look came after that. This is the last candle recorded, ${hm(e)}.`); }                   // said only once he gets there
  }
  /** a finger or the wheel moved the chart: the candle closes and the chart is free again, with the core's way back to now */
  function drop() { if (!S.want || S.peek) return; shut(false); ch.autoP = true; ch.away(true); app.need(); }
  /** the lens: 0 = a normal candle, 1 = wide open. One thing moves at a time: the old candle closes, the camera glides, the new one opens (the edges of the glass, then the bars outward from the most traded price, then the numbers, then the verdict) */
  function lens(dt) {
    let more = false; const f = S.focus ? 1 : 0; if (S.fd !== f) { S.fd = clamp(S.fd + (f ? dt : -dt) / .22, 0, 1); more = true; } if (S.fk < 1) { S.fk = Math.min(1, S.fk + dt / .8); more = true; } if (ch.still) S.fk = 1, S.fd = f;
    const W = S.peek ? null : S.want; if (S.c !== W) { if (S.c && S.k > 0) { S.k = Math.max(0, S.k - dt / .26); if (S.k <= 0) S.c = null; return true; } S.c = W; S.k = 0; if (!S.c) return false; }
    if (!S.c) return more; if (S.wait > 0) { S.wait -= dt; return true; } if (S.k < 1) { S.k = Math.min(1, S.k + dt / 1.1); if (S.k > .84) unveil(); return true; } return more;
  }
  /** the top line of an open case: which candle, the verdict, and the reason in smaller words. The verdict waits until the candle stands open */
  function tell(c, wait) {
    app.say(c.say); const e = $line(); if (!e) return; const x = app.esc, col = c.verdict.tone > 0 ? '#a9e6ff' : c.verdict.tone < 0 ? '#ffb0a4' : '#f4faff', v = `opacity:${wait ? 0 : 1};transition:opacity .35s`; e.className = '';
    e.innerHTML = app.phone ? `<span style="display:block;white-space:nowrap;font-size:17px;line-height:21px;font-weight:640;letter-spacing:-.15px">${x(c.clock)} candle: <b data-v style="font-weight:700;color:${col};${v}">${x(c.verdict.text)}</b></span><span data-v data-w style="display:block;white-space:nowrap;font-size:13.5px;line-height:18px;color:#d3e2f3;${v}">${x(c.why)}</span>` : `<span style="font-weight:620">${x(c.clock)} candle: <b data-v style="font-weight:700;color:${col};${v}">${x(c.verdict.text)}.</b></span> <span data-v style="color:#cfdff1;${v}">${x(c.why)}</span>`;
    const w = e.querySelector('[data-w]'); if (w && w.scrollWidth > e.clientWidth - 28) { w.style.fontSize = '13px'; w.style.letterSpacing = '-.2px'; } S.veil = !!wait;
  }
  function unveil() { if (!S.veil) return; S.veil = false; for (const b of $line().querySelectorAll('[data-v]')) b.style.opacity = 1; }
  /** no case open: the candle that forms right now, or where the recording ends */
  function live(T, now) { const t = performance.now(); if (!now && t - S.lv < 240) return; S.lv = t; const day = app.day, i = D.whole(day), l = lastClosed(T); app.say(i < day.bars.length && T >= D.stops(day) ? `The recording of this day stops at ${hm(D.stops(day))}.` : D.forming(day, T) || (l != null ? at(l).say : IDLE)); }

  // ------------------------------------------------------------------ one floor on its own: the same moment with longer or shorter candles. The case stays open behind it
  const floorOf = () => S.want && S.want.floors.find((q) => q.f === S.peek);
  function look(f) {
    const c = S.want; S.peek = f; S.c = null; S.k = S.ex = 0; S.focus = S.row = null; S.fk = 0; axes(true); ch.opts.axis = !geo().band; ch.follow(false); const n = (ch.big ? 46 : 24) * f * 60, t1 = c.end + n * .16, t0 = Math.max(app.day.t0 - 1800, c.end - n), r = ch.range(t0, Math.min(t1, app.T)), g = geo(), up = 40 / ch.plot.h, k = up + (g.band ? (g.band + 24) / ch.plot.h : .04), h = (r[1] - r[0]) / (1 - k), p1 = r[1] + h * up; ch.fit({ t0, t1: Math.max(t1, t0 + n * .6), p1, p0: p1 - h }, ch.still ? 0 : 700);
    const q = floorOf(), nm = f === 60 ? 'an hour' : `${f} minutes`; app.say(!q ? c.say : q.none ? `There is no price ${nm} earlier: the market was closed. Tap the floor again to go back.` : `${f === 1 ? `In its last minute price ${q.v ? `${q.v > 0 ? 'rose' : 'fell'} ${D.ptw(q.pts)}` : 'did not move'}` : `At ${hm(c.end)} price was ${q.v ? `${D.ptw(q.pts)} ${q.v > 0 ? 'higher' : 'lower'} than` : 'the same as'} ${nm} earlier`}. Tap the floor again to go back.`); panel(); app.need();
  }
  function unlook() { const c = S.want; S.peek = 0; if (c) { axes(false); ch.fit(view(c), ch.still ? 0 : 700); S.wait = .16; S.k = 0; if (ch.still) { S.c = c; S.k = 1; } tell(c, !ch.still); panel(); } app.need(); }
  /** the floor's comparison on the chart itself: from the earlier close to this one */
  function span(g) {
    const c = S.want, q = floorOf(), P = ch.plot; if (!c || !q || !q.from || q.from[1] == null) return; const k = ease(S.fk), xa = ch.x(q.from[0]), xb = ch.x(c.end), ya = ch.y(q.from[1]), yb = ch.y(c.c), col = q.v > 0 ? BUY : q.v < 0 ? SELL : ICE, x = mix(xa, xb, k), y = mix(ya, yb, k);
    g.fillStyle = 'rgba(166,225,255,.07)'; g.fillRect(xa, P.y, xb - xa, P.h); g.strokeStyle = 'rgba(190,228,255,.42)'; g.lineWidth = 1; g.setLineDash([3, 4]); g.beginPath(); for (const v of [xa, xb]) { g.moveTo(Math.round(v) + .5, P.y); g.lineTo(Math.round(v) + .5, P.y + P.h); } g.stroke(); g.setLineDash([]);
    g.shadowColor = col; g.shadowBlur = 10; g.strokeStyle = '#fff'; g.lineWidth = 2; g.beginPath(); g.moveTo(xa, ya); g.lineTo(x, y); g.stroke(); g.fillStyle = '#fff'; for (const [u, v] of [[xa, ya], [x, y]]) { g.beginPath(); g.arc(u, v, 3.6, 0, 7); g.fill(); } g.shadowBlur = 0;
const T = q.v ? `${D.ptw(q.pts)} ${q.v > 0 ? 'higher' : 'lower'}` : 'no change', z = 14, w = ch.labels.width(T, font(z, 680)) + 20, X = clamp((xa + xb) / 2 - w / 2, P.x + 4, P.x + P.w - w - 4); g.globalAlpha = sm(.5, 1, S.fk); plate(g, X, P.y + 6, w, 27); g.textBaseline = 'middle'; put(g, T, X + w / 2, P.y + 20, 'center', col, 680, z); g.globalAlpha = 1; ch.labels.block(X - 4, P.y, w + 8, 38);
  }

  // ------------------------------------------------------------------ ink
  /** the levels this candle met: a line from the past up to the numbers. The opened candle itself is drawn by light.js, so the core leaves it (and its dark plate) out */
  function under(g) {
    const c = S.c; if (!c) return; if (S.k > 0 && ch.tf === 5) { const i = ch.vis.findIndex((b) => b.t === c.t); if (i >= 0) ch.vis.splice(i, 1); } const q = geo(), a = ease(S.k * 1.6), foc = S.focus && S.focus.mark.levels, x1 = ch.x(c.t) - 4;
    for (const L of [c.cross, c.poke, c.near]) for (const w of L) { const y = Math.round(ch.y(w.px)) + .5; g.strokeStyle = `rgba(214,238,255,${(foc ? .95 : .7 - .5 * S.fd) * a})`; g.lineWidth = foc ? 1.8 : 1.1; if (L !== c.cross) g.setLineDash([4, 4]); g.beginPath(); g.moveTo(q.P.x, y); g.lineTo(x1, y); g.stroke(); g.setLineDash([]); }
  }
  const put = (g, s, x, y, al, col, w, size) => { g.font = font(size, w); g.textAlign = al; g.fillStyle = col; g.fillText(s, x, y); if (S.log) { const n = g.measureText(s).width; S.log.push([s, al === 'right' ? x - n : al === 'center' ? x - n / 2 : x, y - size * .4, n, size * .78, g.globalAlpha]); } };
  function over(g, _, dt) {
    const more = lens(dt), c = S.c; Q = null; const q = geo(); S.ex = c ? (q.W - ch.bw) * ease(S.k * 1.7) : 0; if (!c) { S.off = 0; if (S.peek && S.want) { span(g); if (q.band) band(g, S.want, q, 1); } else marks(g); return more; }
    S.off = S.want === c && S.k >= 1 && !ch.anim && ch.tf === 5 ? Math.abs(ch.x(c.t) - q.x0) : 0; if (S.off > 14 && !S.go) S.go = setTimeout(() => { S.go = 0; if (S.off > 14) drop(); }, 0); else if (S.off > .5 && S.off !== S.o1) { S.o1 = S.off; clearTimeout(S.back); S.back = setTimeout(() => { if (S.want && !S.peek && S.off > .5 && S.off <= 14) ch.fit(view(S.want), 220); }, 500); }   // a small slip glides back
    const P = q.P, xa = ch.x(c.t), xb = ch.x(c.end), cx = (xa + xb) / 2, a = sm(.62, .96, S.k), z = q.z, gl = cx - q.gw, gr = cx + q.gw, y1 = P.y + (q.big ? 17 : 11), y2 = y1 + (q.big ? 19 : 16);
    if (S.k > .3) ch.labels.block(xa - 2, P.y, P.x + P.w - xa, P.h);
    if (a > .01 && S.want === c) {
      g.globalAlpha = a; g.textBaseline = 'middle'; const tone = c.dir > 0 ? BUY : c.dir < 0 ? SELL : SOFT;
      put(g, c.dir ? `${c.dir > 0 ? 'Up' : 'Down'} ${D.ptw(c.pts)}` : 'It ended flat', cx, y1, 'center', tone, 680, z); put(g, `$${D.usd(c.usd)} per micro`, cx, y2, 'center', INK, 600, z);
      if (c.flow) {
        const hw = g.measureText(`$${D.usd(c.usd)} per micro`).width / 2 + 12, hl = Math.min(gl - 7, cx - hw), hr = Math.max(gr + 7, cx + hw);   // a slim candle: the side counts keep clear of the middle words
        put(g, 'sold', hl, y1, 'right', SELL, 600, z); put(g, 'bought', hr, y1, 'left', BUY, 600, z); put(g, f0(c.flow.s), hl, y2, 'right', SELL, 700, z); put(g, f0(c.flow.b), hr, y2, 'left', BUY, 700, z);
        const id = S.focus && S.focus.id, quiet = id && id !== 'soak' ? 1 - .8 * S.fd : 1; for (const r of rowsOf(c, q)) { const y = r.at, w = r.so, top = r.k === c.top.k; g.globalAlpha = a * quiet; put(g, f0(r.s), gl - 7, y, 'right', top || S.row != null ? '#fff' : w < 0 ? SELL : '#c4a9a4', w < 0 || top ? 700 : 560, z); put(g, f0(r.b), gr + 7, y, 'left', top || S.row != null ? '#fff' : w > 0 ? BUY : '#9fb8c9', w > 0 || top ? 700 : 560, z); } g.globalAlpha = a;
      } else { const y = P.y + P.h - q.band - (q.big ? 40 : 30); put(g, 'Who bought and who sold', cx, y, 'center', SOFT, 500, z); put(g, c.bar.bad ? 'was not recorded cleanly here.' : 'is not recorded at this hour.', cx, y + (q.big ? 18 : 16), 'center', SOFT, 500, z); }
      if (S.focus && S.fd > 0) proof(g, c, q, cx, y2 + z);
    }
    g.globalAlpha = 1; if (q.band) band(g, c, q, S.want === c ? sm(.3, .85, S.k) : S.k); return more;
  }
  /** the exact pairs that matter: the most traded price and the ones that soaked a push up (a finger on the glass gives any other) */
  function rowsOf(c, q) {
    if (S.row != null) { const r = c.rows.find((x) => x.k === S.row); return r ? [{ ...r, so: 0, at: clamp(ch.y(r.k + 1), q.top + 4, q.P.y + q.P.h - q.band - 8) }] : []; }
    const R = c._rw || (c._rw = [{ ...c.top, so: (c.shown.find((x) => x.k === c.top.k) || { who: 0 }).who }].concat(c.shown.filter((x) => x.k !== c.top.k).slice(0, 4).map((x) => ({ k: x.k, b: x.b, s: x.s, n: x.n, so: x.who }))).sort((a, b) => b.k - a.k)), h = q.z + 4; let last = -1e9;
    for (const r of R) { r.at = Math.max(ch.y(r.k + 1), last + h, q.top + 4); last = r.at; } let lim = q.P.y + q.P.h - q.band - 8; for (let i = R.length - 1; i >= 0; i--) { R[i].at = Math.min(R[i].at, lim); lim = R[i].at - h; } return R;
  }

  // ------------------------------------------------------------------ the proof of a clue, on the opened candle. Everything else steps back while it speaks
  function plate(g, x, y, w, h) { g.fillStyle = 'rgba(2,8,15,.92)'; g.beginPath(); g.roundRect(x, y, w, h, 11); g.fill(); g.strokeStyle = 'rgba(166,225,255,.24)'; g.lineWidth = 1; g.stroke(); }
  function proof(g, c, q, cx, y0) {
    const id = S.focus.id, F = S.focus, a0 = g.globalAlpha, k = ease(S.fk), z = q.z, big = q.big, P = q.P, yh = ch.y(c.h), yl = ch.y(c.l), mid = clamp((yh + yl) / 2, y0 + 50, P.y + P.h - q.band - 60), ppt = P.h / (ch.view.p1 - ch.view.p0); g.globalAlpha = a0 * S.fd;
    const note = (L, x, y) => { let w = 0; for (const l of L) w = Math.max(w, ch.labels.width(l[0], font(z, l[1] || 600))); w += 20; const h = L.length * (z + 4) + 10, X = clamp(x - w / 2, P.x + 4, P.x + P.w - w - 4), Y = clamp(y - h / 2, y0 + 4, P.y + P.h - q.band - h - 4); plate(g, X, Y, w, h); L.forEach((l, i) => put(g, l[0], X + w / 2, Y + 7 + (i + .5) * (z + 4), 'center', l[2] || INK, l[1] || 600, z)); };
    if (id === 'flow' || id === 'odd') {                                       // one scale: all that was sold against all that was bought
      const W = Math.min(q.W - 8, 380), h = big ? 128 : 104, x = cx - W / 2, y = mid - h / 2, f = c.flow, m = Math.max(f.b, f.s), L = W / 2 - 14, ls = L * f.s / m * k, lb = L * f.b / m * k, less = L * Math.min(f.b, f.s) / m * k, bh = big ? 24 : 18, by = y + (big ? 42 : 34); plate(g, x, y, W, h);
      put(g, `${f0(f.s)} sold`, x + 14, y + (big ? 22 : 18), 'left', SELL, 700, z + 1); put(g, `${f0(f.b)} bought`, x + W - 14, y + (big ? 22 : 18), 'right', BUY, 700, z + 1);
      for (const [d, l, col] of [[-1, ls, '#ff6b59'], [1, lb, '#58c4ff']]) { g.fillStyle = col; g.shadowColor = col; g.shadowBlur = 12; g.fillRect(d < 0 ? cx - l : cx, by, l, bh); g.shadowBlur = 0; const e = l - less; if (e > .5) { g.fillStyle = '#fff'; g.fillRect(d < 0 ? cx - l : cx + less, by, e, bh); } } g.fillStyle = 'rgba(0,0,0,.8)'; g.fillRect(cx - 1, by, 2, bh);
      put(g, `${f0(Math.abs(f.d))} more ${f.d > 0 ? 'bought' : 'sold'}`, cx, by + bh + (big ? 20 : 16), 'center', '#fff', 700, z + 1); put(g, id === 'odd' ? `Yet price ${c.dir > 0 ? 'rose' : 'fell'} ${D.ptw(c.pts)}.` : `${(Math.abs(f.share) * 100).toFixed(1)} of every 100 contracts`, cx, by + bh + (big ? 41 : 34), 'center', id === 'odd' ? (c.dir > 0 ? BUY : SELL) : SOFT, 600, z);
    } else if (id === 'size') note([[`A usual ${hm(c.t, false)} candle`, 650], [`is ${f0(c.med)} points tall.`, 600, SOFT]], cx, (yh + yl) / 2);
    else if (id === 'busy') { const V = D.crowd(app.day, c); if (V) { const W = Math.min(q.W - 8, 380), h = big ? 170 : 138, x = cx - W / 2, y = mid - h / 2, s = (W - 28) / V.length, H = h - (big ? 74 : 62), b = y + h - (big ? 34 : 28); plate(g, x, y, W, h); put(g, `Contracts at ${hm(c.t, false)}, 21 days`, cx, y + (big ? 21 : 17), 'center', INK, 650, z); V.forEach((v, i) => { const me = i === V.length - 1, t = clamp(k * 1.8 - i / V.length * .8, 0, 1), l = Math.max(1.5, H * v * t); g.fillStyle = me ? '#eaf8ff' : '#4c7ea3'; if (me) { g.shadowColor = '#7fd4ff'; g.shadowBlur = 14; } g.fillRect(x + 14 + i * s + s * .14, b - l, s * .72, l); g.shadowBlur = 0; }); put(g, 'The bright bar is this candle.', cx, b + (big ? 17 : 14), 'center', SOFT, 560, z); } }
    else if (id === 'close') { const e = c.dir > 0 ? c.h : c.l, g0 = Math.abs(e - c.c); note([[D.ptw(g0), 700, '#fff']], cx - q.gw * .1, (ch.y(e) + ch.y(c.c)) / 2); }
    else if ((id === 'poke' || id === 'near') && F.mark.past) { const e = F.mark.past > 0 ? c.h : c.l, p = F.mark.levels[0]; note([[Math.abs(e - p) < 1 ? 'Touched' : id === 'near' ? `${D.ptw(e - p)} short` : `${D.ptw(e - p)} past`, 700, '#fff']], cx - q.gw * .1, (ch.y(e) + ch.y(p)) / 2); }
    else if (F.mark.news) note([[F.mark.at, 700, '#fff']].concat(F.mark.news.map((n) => [n, 600, INK])), cx, mid);
    g.globalAlpha = a0;
  }

  // ------------------------------------------------------------------ the word column: every price that matters, said at its own height
  const lvName = (w, big) => big ? w.name : w.name.replace(/^First half hour's /, 'Half-hour ');
  function items(c, q) {
    const big = q.big, L = [], one = (y, name, px, col, tick, is) => L.push(big && ch.labels.width(`${name} ${px}`, font(q.z, 600)) < q.col - 8 ? { y, is, lines: [[`${name} ${px}`, 600, col]], tick } : { y, is, lines: [[name, 600, col], [px, 500, SOFT]], tick }), many = c.cross.length > 2;
    if (S.row != null) { const r = c.rows.find((x) => x.k === S.row); L.push({ y: ch.y(r.k + 1), lines: [[big ? `${f0(r.k)} to ${f0(r.k + 2)}` : `At ${f0(r.k)}`, 700, '#fff'], [`${f0(r.b)} bought`, 600, BUY], [`${f0(r.s)} sold`, 600, SELL]], tick: 'rgba(255,255,255,.8)' }); }
    one(ch.y(c.c), 'Closed', f2(c.c), INK, 'rgba(255,255,255,.7)', 'c'); one(ch.y(c.o), 'Opened', f2(c.o), SOFT, 'rgba(190,210,235,.45)');
    for (const w of c.cross.concat(c.poke, c.near)) { const key = w.key || /^pd/.test(w.id) || !many; if (key || big) one(ch.y(w.px), lvName(w, big), f2(w.px), ICE, 'rgba(195,234,255,.7)', 'lv'); else L.push({ y: ch.y(w.px), is: 'lv', lines: [[lvName(w, big), 600, ICE]], tick: 'rgba(195,234,255,.7)' }); }
    for (const t of c.atlas) { if (t.in) one(ch.y(t.entry), 'ATLAS in', f2(t.entry), '#fff', '#fff', 'at'); if (t.out) one(ch.y(t.px), 'ATLAS out', f2(t.px), '#fff', '#fff', 'at'); }
    if (c.top && S.row == null) { const s = c.shown.find((x) => x.k === c.top.k), so = c.shown[0], took = (w) => [w > 0 ? 'buying soaked up' : 'selling soaked up', 600, w > 0 ? SELL : BUY], T = big ? [[`Most traded price ${f0(c.top.k)}`, 650, '#fff'], [`${f0(c.top.n)} contracts`, 500, SOFT]] : [['Most traded', 500, SOFT], [f0(c.top.k), 700, '#fff']]; if (s) T.push(big ? took(s.who) : ['soaked up', 600, took(s.who)[2]]); L.push({ y: ch.y(c.top.k + 1), is: 'top', lines: T, tick: 'rgba(255,255,255,.8)' });
      if (!s && so && S.focus && S.focus.id === 'soak') L.push({ y: ch.y(so.k + 1), is: 'top', lines: big ? [[`Soaked-up price ${f0(so.k)}`, 650, '#fff'], took(so.who)] : [['Soaked-up price', 500, SOFT], [f0(so.k), 700, took(so.who)[2]]], tick: 'rgba(255,255,255,.8)' }); }
    if (!c.flow && c.mins.length) { const m = c.clues.find((x) => x.mark.minute), t = m && c.mins.find((x) => x.t === m.mark.minute); if (t) L.push({ y: ch.y((t.o + t.c) / 2), is: 'min', lines: big ? [[`Biggest minute ${hm(t.t)}`, 600, INK]] : [['Biggest minute', 500, SOFT], [hm(t.t), 600, INK]], tick: 'rgba(255,255,255,.6)' }); }
    return L;
  }
  /** words that would touch move apart as little as possible: neighbours merge into one block that sits at their middle */
  function settle(L, lh, a, b) {
    for (const o of L) o.h = o.lines.length * lh + 3; L.sort((p, r) => p.y - r.y); const C = [];
    for (const o of L) { C.push({ L: [o], h: o.h, s: o.y - o.h / 2, n: 1, t: clamp(o.y - o.h / 2, a, Math.max(a, b - o.h)) }); while (C.length > 1 && C[C.length - 2].t + C[C.length - 2].h > C[C.length - 1].t) { const B = C.pop(), A = C[C.length - 1]; A.s += B.s - B.n * A.h; A.n += B.n; A.L.push(...B.L); A.h += B.h; A.t = clamp(A.s / A.n, a, Math.max(a, b - A.h)); } }
    for (const z of C) { let y = z.t; for (const o of z.L) { o.at = y + o.h / 2; y += o.h; } }
  }
  /** the price scale and the clock, drawn like the core's own, but the clock stops at the open candle */
  function scales(g, al) {
    const P = ch.plot, big = ch.big, c = S.c, ps = ch.stepP(), px = Math.round(ch.last * 4) / 4, y0 = clamp(ch.y(px), P.y + 10, P.y + P.h - 10), st = ch.stepT(), low = S.peek ? geo().band : 0, yb = P.y + P.h - low - (low ? 22 : 0), stop = c && S.k > .1 ? c.t : ch.T + st * 9;
    if (al > .01) { g.globalAlpha = al; for (let p = Math.ceil(ch.view.p0 / ps) * ps; p <= ch.view.p1; p += ps) { const y = ch.y(p); if (y < P.y + 9 || y > yb - 7 || Math.abs(y - y0) < 19) continue; g.fillStyle = 'rgba(170,205,245,.35)'; g.fillRect(P.x + P.w, Math.round(y), 4, 1); put(g, f0(p), ch.W - 6, y + .5, 'right', DIM, 500, 13); }
      const s = big ? f2(px) : f2(px).replace(/\.00$/, ''), w = Math.max(44, ch.labels.width(s, font(13, 700)) + 12); g.fillStyle = '#f3faff'; g.beginPath(); g.roundRect(ch.W - w - 2, y0 - 11, w, 22, 6); g.fill(); put(g, s, ch.W - 8, y0 + .5, 'right', '#02060c', 700, 13); }
    g.globalAlpha = big ? 1 : al; if (g.globalAlpha > .01) for (let t = Math.ceil(ch.view.t0 / st) * st; t < stop; t += st) { const x = ch.x(t), s = hm(t, t % 3600 === 0).replace(':00', ''), w = ch.labels.width(s, font(13, 500)) / 2; if (x > P.x + P.w - 4) break; if (x - w < P.x + 2) continue; g.fillStyle = 'rgba(170,205,245,.35)'; g.fillRect(Math.round(x), yb + 1, 1, 4); put(g, s, x, yb + 13, 'center', DIM, 500, 13); } g.globalAlpha = 1;
  }
  function words(g) {
    const c = S.c, q = geo(), P = q.P, a = c && S.want === c ? sm(.55, 1, S.k) * (1 - sm(3, 14, S.off || 0)) : 0; g.textBaseline = 'middle'; g.lineJoin = 'round';
    if (!ch.opts.axis) scales(g, q.big ? 1 : c ? 1 - sm(.05, .4, S.k) : S.want && !S.peek ? 0 : 1);
    if (a <= .01) return; const lh = q.big ? 18 : 15.5, L = items(c, q), gx = ch.x(c.end) + (q.big ? -3 : 4); settle(L, lh, P.y + (q.big ? 4 : 44), P.y + P.h - q.band - 3); const id = S.focus && S.focus.id, keep = !id ? null : /^(level|poke|near)$/.test(id) ? 'lv' : { soak: 'top', atlas: 'at', minute: 'min', close: 'c' }[id] || '-';
    for (const o of L) { let w = 0; for (const l of o.lines) w = Math.max(w, ch.labels.width(l[0], font(q.z, l[1]))); const x = q.right - w, y = o.at; g.globalAlpha = a * (keep && o.is !== keep ? 1 - .68 * S.fd : 1); o.lines.forEach((l, i) => put(g, l[0], q.big ? x : q.right, y + (i - (o.lines.length - 1) / 2) * lh + .5, q.big ? 'left' : 'right', l[2], l[1], q.z)); const far = x - 5; if (far > gx + 3) { g.strokeStyle = o.tick; g.lineWidth = 1; g.beginPath(); g.moveTo(gx, o.y); if (Math.abs(o.y - y) > 1.5) { g.lineTo(Math.min(gx + 4, far - 4), o.y); g.lineTo(Math.min(gx + 11, far), y); } g.lineTo(far, Math.abs(o.y - y) > 1.5 ? y : o.y); g.stroke(); } }
    g.globalAlpha = 1;
  }

  // ------------------------------------------------------------------ no case open: a small lens over every candle worth a look so far
  /** where a lens stands: over a rise and under a fall, unless other candles, the names of the hours or the edge are in the way there. It keeps its side until the other one is clearly freer */
  const seats = new Map();
  function crowd(x, y) { const P = ch.plot, T = ch.occT, B = ch.occB, a = Math.max(0, Math.floor(x - 7)), e = Math.min(ch.occN - 1, Math.ceil(x + 9)); let n = y - 8 < P.y || y + 9 > P.y + P.h ? 99 : 0; for (let i = a; i <= e; i++) if (T[i] < y + 9 && B[i] > y - 7) n++; for (const o of ch.labels.q) if (o.mid && o.tone === 'dim' && y < o.y + 18 && x > o.x - 9 && x < o.x + o.text.length * 7.2 + 9) n += 40; return n; }
  function seat(t, x, hi, lo, up) { const k = app.dayId + ch.tf + t; let top = seats.get(k); if (top == null) top = up; if (crowd(x, top ? hi : lo) > crowd(x, top ? lo : hi) + 3) top = !top; if (seats.size > 400) seats.clear(); seats.set(k, top); return top ? hi : lo; }
  function marks(g) { const P = ch.plot, bw = ch.bw, tf = ch.tf, L = S.lens; L.length = 0; if (tf >= 5 && bw < 2.5) return; let was = null; for (const t of list()) { const c = at(t), b = tf <= 5 ? c.bar : ch.barAt(t + 1); if (!b || b.t === was) continue; was = b.t; const x = tf < 5 ? ch.x(t + 150) : ch.x(b.t) + bw / 2; if (x < P.x || x > P.x + P.w) continue; const up = c.dir > 0, hi = ch.y(b.h) - 14, lo = ch.y(b.l) + 14, y = seat(b.t, x, hi, lo, up); L.push({ x, y, t }); g.strokeStyle = up ? BUY : SELL; g.lineWidth = 1.8; g.beginPath(); g.arc(x, y, 5, 0, 7); g.moveTo(x + 3.7, y + 3.7); g.lineTo(x + 7.6, y + 7.6); g.stroke(); } }
  function list() { const n = count(app.T); if (S.ln !== n || S.ld !== app.dayId) { S.ln = n; S.ld = app.dayId; S.list = D.worth(app.day, app.T); } return S.list; }

  // ------------------------------------------------------------------ the four time floors. Phone: four plates in a row under the candle. Desktop: a tower in the panel. A floor that agrees with the move is lit
  const TRI = (g, x, y, r, up) => { g.beginPath(); g.moveTo(x, y - r * (up ? 1 : -1)); g.lineTo(x + r, y + r * .75 * (up ? 1 : -1)); g.lineTo(x - r, y + r * .75 * (up ? 1 : -1)); g.fill(); };
  const say4 = (q, c) => q.f === 5 ? 'this candle' : q.none ? 'no price yet' : !q.v ? 'flat' : !c.dir ? (q.v > 0 ? 'up' : 'down') : q.v === c.dir ? 'agrees' : 'against', rgba = (h, a) => { const n = parseInt(h.slice(1), 16); return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${a})`; };
  function minis(g, q, x, y, w, h, on, n) { const B = q.bars.slice(-n); if (!B.length) return; let hi = -1e9, lo = 1e9; for (const b of B) { hi = Math.max(hi, b.h); lo = Math.min(lo, b.l); } const s = w / n, Y = (p) => y + h - (p - lo) / Math.max(hi - lo, 1) * h; B.forEach((b, i) => { const last = i === B.length - 1, cx = x + w - (B.length - i - .5) * s, up = b.c >= b.o, col = up ? '#7fd8ff' : '#ff7a69', a = Y(Math.max(b.o, b.c)), e = Math.max(a + 1.4, Y(Math.min(b.o, b.c))), bw = Math.max(2, s * .58); g.globalAlpha = on * (last ? 1 : .5); g.fillStyle = col; if (last) { g.shadowColor = col; g.shadowBlur = 11; } g.fillRect(cx - .5, Y(b.h), 1, Y(b.l) - Y(b.h)); g.fillRect(cx - bw / 2, a, bw, e - a); if (last) { g.shadowBlur = 0; g.fillStyle = 'rgba(255,255,255,.55)'; g.fillRect(cx - bw / 2, up ? a : e - 1.2, bw, 1.2); } }); g.shadowBlur = 0; g.globalAlpha = 1; }
  const side = (c) => (c.dir > 0 ? ['#4fc3ff', BUY] : c.dir < 0 ? ['#ff6250', SELL] : ['#9fb8d2', INK]);          // a candle that ended flat has no side: grey
  let bandC = null, bandK = '';
  function band(g, c, q, a) {
    const W = ch.W, H = q.tiles, d = ch.dpr, key = `${app.dayId}|${c.t}|${W}|${d}|${S.peek}|${S.focus && S.focus.id === 'floors' ? 1 : 0}`; if (key !== bandK) { bandK = key; bandC = bandC || document.createElement('canvas'); bandC.width = Math.round(W * d); bandC.height = Math.round(H * d); const b = bandC.getContext('2d'); b.setTransform(d, 0, 0, d, 0, 0); b.clearRect(0, 0, W, H); floors(b, c, W, H); }
    S.band = { y: ch.H - H, a };
  }
  function bandDraw(g) { if (!S.band || !(S.c || (S.peek && S.want)) || !bandC) return; const q = geo(); if (!q.band) return; const a = S.c ? sm(0, .3, S.k) : 1; g.globalAlpha = a; const f = g.createLinearGradient(0, S.band.y - 14, 0, S.band.y + 5); f.addColorStop(0, 'rgba(0,0,0,0)'); f.addColorStop(1, '#000'); g.fillStyle = f; g.fillRect(0, S.band.y - 14, ch.W, 19); g.fillStyle = '#000'; g.fillRect(0, S.band.y + 5, ch.W, q.tiles); g.globalAlpha = S.c ? S.band.a : 1; g.drawImage(bandC, 0, S.band.y, ch.W, q.tiles); g.globalAlpha = 1; }
  function floors(g, c, W, H) {
    const F = c.floors, gap = 8, m = 7, w = (W - m * 2 - gap * 3) / 4, y0 = 5, h = H - y0 - 4, [hue, tone] = side(c);
    const lit = S.focus && S.focus.id === 'floors', open5 = S.peek || 5; F.forEach((q, i) => { const x = m + i * (w + gap), ok = q.f === 5 || (q.v && q.v === c.dir), p = g.createLinearGradient(0, y0, 0, y0 + h); p.addColorStop(0, ok ? rgba(hue, .06) : 'rgba(120,150,185,.03)'); p.addColorStop(1, ok ? rgba(hue, .27) : 'rgba(120,150,185,.08)'); g.fillStyle = p; g.beginPath(); g.roundRect(x, y0, w, h, 7); g.fill(); g.strokeStyle = ok ? rgba(hue, .62) : 'rgba(150,175,205,.32)'; g.lineWidth = 1; if (!ok) g.setLineDash([3, 3]); g.stroke(); g.setLineDash([]); if (lit || (S.peek && q.f === open5)) { g.strokeStyle = '#eaf8ff'; g.lineWidth = 1.8; g.beginPath(); g.roundRect(x, y0, w, h, 7); g.stroke(); }
      g.font = font(13, 600); g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillStyle = ok ? '#f3f9ff' : SOFT; g.fillText(q.name, x + 8, y0 + 11); g.fillStyle = q.v > 0 ? '#7fd8ff' : q.v < 0 ? '#ff7a69' : DIM; if (q.v) TRI(g, x + w - 13, y0 + 11, 4.8, q.v > 0); minis(g, q, x + 8, y0 + 21, w - 16, h - 40, ok ? 1 : .8, 9); g.font = font(13, 550); g.textAlign = 'center'; g.fillStyle = ok ? tone : SOFT; g.fillText(say4(q, c), x + w / 2, y0 + h - 9); });
    for (let i = 0; i < 3; i++) { const A = F[i], B = F[i + 1], x = m + (i + 1) * w + i * gap, y = y0 + h / 2, ok = (q) => q.f === 5 || (q.v && q.v === c.dir); if (ok(A) && ok(B)) { g.fillStyle = hue; g.shadowColor = hue; g.shadowBlur = 9; g.fillRect(x - 1, y - 1.5, gap + 2, 3); g.shadowBlur = 0; g.fillStyle = '#fff'; g.fillRect(x, y - .6, gap, 1.2); } else { g.strokeStyle = 'rgba(190,210,235,.6)'; g.lineWidth = 1.2; g.beginPath(); g.moveTo(x + 2, y - 4); g.lineTo(x + 3.5, y + 1); g.moveTo(x + 5, y - 1); g.lineTo(x + 6.5, y + 4); g.stroke(); } }
  }
  function tower(cv, c) {
    const W = cv.clientWidth, H = cv.clientHeight, d = Math.min(3, devicePixelRatio || 1); if (!W) return; cv.width = Math.round(W * d); cv.height = Math.round(H * d); const g = cv.getContext('2d'); g.setTransform(d, 0, 0, d, 0, 0); const F = c.floors, n = 4, lh = H / n, [hue, tone] = side(c), sk = 34, x0 = 76, x1 = W - 74, bx = x1 - 42, ok = (q) => q.f === 5 || (q.v && q.v === c.dir), top = (i) => i * lh + 4, hh = lh - 15;
    const slab = (y, h) => { g.beginPath(); g.moveTo(x0 + sk, y); g.lineTo(x1 + sk * .3, y); g.lineTo(x1 - sk * .7, y + h); g.lineTo(x0, y + h); g.closePath(); };
    F.forEach((q, i) => { const y = top(i), h = hh, on = ok(q); g.save(); slab(y, h); const p = g.createLinearGradient(0, y, 0, y + h); p.addColorStop(0, on ? rgba(hue, .05) : 'rgba(120,150,185,.03)'); p.addColorStop(1, on ? rgba(hue, .30) : 'rgba(120,150,185,.10)'); g.fillStyle = p; g.fill(); if (on) { const r = g.createRadialGradient(bx, y + h * .62, 2, bx, y + h * .62, 74); r.addColorStop(0, rgba(hue, .42)); r.addColorStop(1, rgba(hue, 0)); g.fillStyle = r; g.fill(); } g.strokeStyle = on ? rgba(hue, .6) : 'rgba(150,175,205,.32)'; g.lineWidth = 1; if (!on) g.setLineDash([4, 4]); g.stroke(); g.setLineDash([]); if (on) { g.strokeStyle = rgba(hue, 1); g.shadowColor = hue; g.shadowBlur = 14; g.lineWidth = 1.6; g.beginPath(); g.moveTo(x0, y + h); g.lineTo(x1 - sk * .7, y + h); g.stroke(); g.shadowBlur = 0; g.fillStyle = rgba(hue, .16); g.beginPath(); g.moveTo(x0, y + h); g.lineTo(x1 - sk * .7, y + h); g.lineTo(x1 - sk * .7, y + h + 4); g.lineTo(x0, y + h + 4); g.fill(); } g.restore();
      const s = (bx - x0 - 32) / 11, wd = s * 12; minis(g, q, bx + s / 2 - wd, y + 6, wd, h - 13, on ? 1 : .85, 12); g.textBaseline = 'middle'; g.textAlign = 'left'; g.font = font(14, 620); g.fillStyle = on ? '#f3f9ff' : SOFT; g.fillText(q.name, 0, y + h / 2 - 8); if ((S.focus && S.focus.id === 'floors') || (S.peek && q.f === S.peek)) { slab(y, h); g.strokeStyle = '#eaf8ff'; g.lineWidth = 1.8; g.stroke(); } g.font = font(13, 520); g.fillStyle = on ? tone : SOFT; g.fillText(say4(q, c), 0, y + h / 2 + 9); g.textAlign = 'right'; g.font = font(14, 640); g.fillStyle = q.v > 0 ? BUY : q.v < 0 ? SELL : DIM; const t = q.none ? '' : q.v ? D.pts(q.pts) : '0'; g.fillText(t, W - 1, y + h / 2 + .5); if (q.v) TRI(g, W - 11 - g.measureText(t).width, y + h / 2, 5, q.v > 0); });
    for (let i = 0; i < 3; i++) { const y = top(i), h = hh, a = y + h * .84, b = top(i + 1) + h * .16; if (ok(F[i]) && ok(F[i + 1])) { const q = g.createLinearGradient(0, a, 0, b); q.addColorStop(0, rgba(hue, 0)); q.addColorStop(.5, rgba(hue, 1)); q.addColorStop(1, rgba(hue, 0)); g.fillStyle = q; g.shadowColor = hue; g.shadowBlur = 16; g.fillRect(bx - 2, a, 4, b - a); g.shadowBlur = 0; g.fillStyle = 'rgba(255,255,255,.95)'; g.fillRect(bx - .6, a + 3, 1.2, b - a - 6); } else { const m = (y + h + top(i + 1)) / 2; g.strokeStyle = 'rgba(200,220,245,.7)'; g.lineWidth = 1.4; g.beginPath(); g.moveTo(bx - 4, m - 5); g.lineTo(bx + 1, m); g.moveTo(bx - 1, m + 1); g.lineTo(bx + 4, m + 6); g.stroke(); } }
  }

  // ------------------------------------------------------------------ words in the panel
  const ARR = (d) => `<svg width="20" height="20" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="${d < 0 ? 'M13.5 4.5 7 11l6.5 6.5' : 'M8.5 4.5 15 11l-6.5 6.5'}"/></svg>`, tn = (t) => t > 0 ? 'up' : t < 0 ? 'dn' : '', HINT = 'Tap a clue for its proof on the chart. The bar shows how rare it is. Tap any candle to open it.';
  /** the arrows say where they lead: the time of a move that has already closed, or only "Next" (nobody knows yet whether one comes) */
  const nav = (d, t, end) => { const known = t != null && t + 300 <= app.T, w = known ? hm(t, false) : d > 0 ? 'Next' : ''; return `<button class="nav" data-go="${d}" aria-label="${d < 0 ? 'The move worth a look before this one' : 'The next move worth a look'}${known ? `, ${hm(t)}` : ''}"${end ? ' disabled' : ''}>${d < 0 ? ARR(-1) : ''}<span>${w}</span>${d > 0 ? ARR(1) : ''}</button>`; };
  function panel() {
    const e = app.panel, c = S.want, phone = app.phone, x = app.esc, day = app.day; let h = '';
    if (X) X.style.display = c && phone ? 'grid' : 'none';
    if (c) {
      const pv = D.step(day, c.t, -1), nx = D.step(day, c.t, 1), L = c.like, A = D.after(day, c, app.T), last = c.t === day.bars[D.whole(day) - 1].t;
      const a1 = A && phone ? A.text : `Next half hour: ${L.head}.`, a2 = L.few ? (L.n ? `Only ${L.n} candles like it since ${D.since}.` : L.text) : A && phone ? `${L.P} of 100 like it ${L.did}, ${L.B} is normal.` : `${L.P} of 100 ${L.did}, ${L.B} is normal (${f0(L.n)} cases).`;
      h = `<div class="top">${nav(-1, pv, pv == null)}${phone ? `<button class="ans" data-more="1"><b>${x(a1)}</b><span>${x(a2)}</span></button>` : `<div class="ans"><b>${c.clock} to ${hm(c.end)}</b><span>${c.dir ? `One micro moved ${c.dir > 0 ? 'up' : 'down'} $${D.usd(c.usd)}.` : 'One micro ended flat.'}</span></div>`}${nav(1, nx, last)}</div>`;
      if (phone) h += `<div class="chips" style="--n:${c.clues.length}">${c.clues.map((q, i) => `<button data-i="${i}" class="${tn(q.tone)}" aria-pressed="false" aria-label="${x(q.text)}"><b>${x(q.num)}</b><i${q.w == null ? ' class="no"' : ` style="--w:${q.w.toFixed(3)}"`}></i><span>${x(q.tag)}</span></button>`).join('')}</div><p class="proof">${HINT}</p>`;
      else h += `<h3>Do the time floors agree?<small>Tap a floor to see it.</small></h3><canvas class="tower" aria-label="${x(c.floors.map((q) => q.name + ' ' + say4(q, c)).join(', '))}"></canvas><h3>Clues, the rarest first<small>Tap one for its proof.</small></h3><ol class="clues">${c.clues.map((q, i) => `<li><button data-i="${i}" class="${tn(q.tone)}" aria-expanded="false"><b>${x(q.num)}${q.w == null ? '' : `<i style="--w:${q.w.toFixed(3)}"></i>`}</b><span>${x(q.text)}</span></button></li>`).join('')}</ol>`;
      const bar = (p, t, s, cl) => `<div class="bar ${cl}"><span>${t}<small>${s}</small></span><b>${Math.round(p * 100)} in 100</b><i><u style="width:${(p * 100).toFixed(1)}%"></u></i></div>`, K = c.odd ? D.soakedBefore(day, c) : null;
      h += `<section class="next"><h3>Next half hour: ${x(L.head)}.</h3>${L.few ? `<p>${x(L.text)}</p>` : `${bar(L.p, 'Candles like it', `${f0(L.same)} of ${f0(L.n)} ${L.did}`, 'a')}${bar(L.base.p, phone ? 'Any candle near this time' : 'Any candle near this time', `${f0(L.base.same)} of ${f0(L.base.n)}`, 'b')}<p>${L.luck ? 'The gap is within luck. ' : ''}Like it means ${x(L.what)}, since ${D.since}. Near means within half an hour.${K != null ? ` Soaked-up New York candles were recorded only ${K} time${K === 1 ? '' : 's'} before this one, too few to count.` : ''}</p>`}${A ? `<p class="did">${x(A.text)}</p>` : ''}</section>`;
      h += `<div class="foot"><button class="back" data-x="1">Show every move worth a look</button></div>`;
    } else { const W = list().slice().reverse(), n = count(app.T); h = `<div class="top">${nav(-1, W.length ? W[0] : null, !W.length)}<div class="ans"><b>${W.length ? `${W.length} ${W.length > 1 ? 'moves' : 'move'} worth a look` : 'Nothing stands out yet'}</b><span>${f0(n)} five-minute candles read so far.</span></div>${nav(1, null, false)}</div><div class="cases">${W.length ? '<p class="cap"><span>What happened</span><span>What one micro moved</span></p>' : ''}${W.map((t) => { const q = at(t); return `<button data-t="${t}" class="${tn(q.dir)}"><b>${q.clock}</b><span>${x(q.atlas.length ? (q.atlas.some((a) => a.in && a.out) ? 'ATLAS in and out' : q.atlas[0].in ? 'ATLAS got in' : 'ATLAS got out') : q.verdict.text)}</span><em>${q.dir > 0 ? '+' : '\u2212'}$${D.usd(q.usd)}</em></button>`; }).join('')}</div>`; }
    if (phone) { const room = e.clientHeight - 46, rest = Math.max(0, Math.floor((room - 63) / 17)); e.style.setProperty('--ch', (rest < 2 ? room : room - rest * 17).toFixed(0) + 'px'); e.style.setProperty('--rest', rest < 2 ? '68px' : rest * 17 + 'px'); }                 // whole rows only, on every phone
    if (h === S.html) return; S.html = h; e.innerHTML = h; e.scrollTop = 0; const cv = e.querySelector('.tower'); if (cv) tower(cv, c);
  }
  /** a clue speaks: its sentence on the top line, its proof on the opened candle, the rest of it in the panel */
  function focus(i) {
    const c = S.want, q = c && c.clues[i]; if (!q) return; if (S.peek) app.setTf(5), unlook(); const on = S.focus !== q; S.focus = on ? q : null; S.fk = 0; S.row = null; if (ch.still) { S.fk = 1; S.fd = on ? 1 : 0; } const e = app.panel;
    for (const o of e.querySelectorAll('[data-i]')) { const y = on && +o.dataset.i === i, k = c.clues[+o.dataset.i]; o.setAttribute(app.phone ? 'aria-pressed' : 'aria-expanded', y); if (app.phone) { o.classList.toggle('on', y); continue; } o.parentNode.classList.toggle('on', y); const sp = o.querySelector('span'); sp.textContent = k.text; if (y) { const s = document.createElement('small'); s.textContent = k.more + (k.rare || ''); sp.appendChild(s); } }
    const p = e.querySelector('.proof'); if (p) p.textContent = !on ? HINT : q.more + (q.rare && (q.more + q.rare).length < 172 ? q.rare : ''); if (on && app.phone) app.say(q.text); else tell(c); const cv = e.querySelector('.tower'); if (cv) { tower(cv, c); if (on) e.querySelector('.clues .on').scrollIntoView({ block: 'nearest' }); } if (app.phone) e.scrollTop = 0; app.need();
  }
  function click(e) {
    const cv = e.target.closest('.tower'); if (cv && S.want) { const r = cv.getBoundingClientRect(), f = S.want.floors[clamp(Math.floor((e.clientY - r.top) / r.height * 4), 0, 3)]; peek(f.f); return; }
    const b = e.target.closest('button'); if (!b) return; if (b.dataset.go) step(+b.dataset.go); else if (b.dataset.x) shut(); else if (b.dataset.t) { app.pause(); open(+b.dataset.t); } else if (b.dataset.i != null) focus(+b.dataset.i);
    else if (b.dataset.more) { const s = app.panel.querySelector('.next'); app.panel.scrollTo({ top: app.panel.scrollTop > 10 ? 0 : s.offsetTop - 46, behavior: ch.still ? 'auto' : 'smooth' }); }
  }
  /** a floor was tapped: see the chart at that candle size, a second tap comes back */
  function peek(f) { if (!S.want) return; app.pause(); app.setTf(f === 5 || S.peek === f ? 5 : f); if (ch.tf === 5) unlook(); else look(ch.tf); }
  function tap(e) {
    const c = S.c, q0 = geo(), day = app.day; if (q0.band && S.want && (c || S.peek) && e.y > q0.P.y + q0.P.h - q0.band - 4) { peek(S.want.floors[clamp(Math.floor(e.x / ch.W * 4), 0, 3)].f); return; }
    if (c && e.x > ch.x(c.t) && e.x < ch.x(c.end)) { if (!c.rows) return; let r = c.rows.find((q) => q.k === Math.floor(e.p / 2) * 2); if (!r) return; if (S.focus) focus(c.clues.indexOf(S.focus)); S.row = ch.big || S.row !== r.k ? r.k : null; app.need(); return; }
    if (c && e.x >= ch.x(c.end)) return; if (S.peek) { peek(5); return; }
    let near = null; if (!c) for (const l of S.lens) { const d = Math.hypot(l.x - e.x, l.y - e.y); if (d <= 24 && (!near || d < near.d)) near = { d, t: l.t }; } if (near) { app.pause(); open(near.t); return; }                    // a lens is caught from 24 px around it
    const n = count(app.T); if (!n) return; if (ch.tf !== 5) { const w = ch.tf * 60, a = Math.floor(e.t / w) * w, A = ch.tf < 5 ? [] : day.bars.filter((b) => b.t >= a && b.t < a + w && b.t + 300 <= app.T && at(b.t)), z = A.length ? A.reduce((p, b) => (b.h - b.l > p.h - p.l ? b : p)).t : Math.floor(e.t / 300) * 300; if (at(z) && z + 300 <= app.T) { app.pause(); open(z); } return; }
    let best = null; for (let i = 0; i < n; i++) { const b = day.bars[i], d = Math.abs(ch.x(b.t + 150) - e.x); if (!best || d < best.d) best = { d, t: b.t }; } const f = day.at(app.T).form; if (f && e.t >= f.t && best.d > ch.bw * .9 && Math.abs(ch.x(f.t + 150) - e.x) < ch.bw) { app.say('This candle is still forming. It can be opened when it closes.'); return; } if (best.d <= 44) { app.pause(); open(best.t); }                 // else the nearest finished candle
  }

  function hover(e) { const c = S.c; if (!ch.big || !c || !c.rows || S.want !== c || S.k < 1) return; let k = null; if (e && e.x > ch.x(c.t) && e.x < ch.x(c.end)) { const v = Math.floor(e.p / 2) * 2; if (c.rows.some((q) => q.k === v)) k = v; } if (k !== S.row) { S.row = k; app.need(); } }

  Mix.modes.detect = { id: 'detect', name: 'Detective', line: 'Tap any candle to see what moved it.',
    mount(a) {
      app = a; ch = a.ch; D = D || window.DETECTIVE.open(M, window.DETECT_DATA, window.FRONT_DATA, window.CandleReader); Object.assign(S, { c: null, want: null, k: 0, ex: 0, html: '', focus: null, fk: 1, fd: 0, row: null, ln: -1, band: null, peek: 0, lens: [], tf0: ch.tf }); Q = null; bandK = '';
      const px = MC.prototype.x, pt = MC.prototype.tAt; ch.x = function (t) { const x = px.call(ch, t), c = S.c; return !c || !S.ex || t <= c.t ? x : t >= c.end ? x + S.ex : x + S.ex * (t - c.t) / 300; };
      ch.tAt = function (x) { const c = S.c; if (!c || !S.ex) return pt.call(ch, x); const a = px.call(ch, c.t), b = px.call(ch, c.end) + S.ex; return x <= a ? pt.call(ch, x) : x >= b ? pt.call(ch, x - S.ex) : c.t + (x - a) / (b - a) * 300; };
      ch.candleAt = (b) => { const c = S.c; if (!c || ch.tf !== 5) return 1; return b.t === c.t ? (S.k > 0 ? 0 : 1) : b.t > c.t ? 1 - sm(0, .5, S.k) : mix(1, .82, S.k); }; ch.glowAt = (b) => { const c = S.c; if (!c || ch.tf !== 5) return 1; return b.t >= c.t ? 1 - sm(0, .4, S.k) : mix(1, .5, S.k); };
      G = window.DetectLight(S, geo, sm, ease); ch.addGL({ id: 'detect', z: -1, init: G.init, draw: G.draw, dispose: G.dispose }); ch.addLayer({ id: 'detect-under', z: -1, draw: under }); ch.addLayer({ id: 'detect', z: 2, draw: over }); ch.addLayer({ id: 'detect-words', z: 3, clip: false, draw: (g) => { words(g); bandDraw(g); } });
      X = document.createElement('button'); X.setAttribute('aria-label', 'Close this candle and show every move'); X.style.cssText = 'position:absolute;z-index:4;right:0;top:0;width:44px;height:44px;display:none;place-items:center;color:#c3d6ea'; X.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="11" stroke-opacity=".38" stroke-width="1.2"/><path d="M8.3 8.3l7.4 7.4M15.7 8.3l-7.4 7.4"/></svg>'; X.onclick = (e) => { e.stopPropagation(); shut(); }; ch.host.appendChild(X);
      ch.on('tap', tap); ch.on('hover', hover); ch.on('free', drop); ch.on('back', () => shut(false)); a.panel.onclick = click; a.panel.onscroll = () => a.panel.classList.toggle('moved', a.panel.scrollTop > 2); start();
    },
    update(a, T) {
      const day = a.day, n = count(T); if (S.want && ch.tf !== 5 && S.peek !== ch.tf) look(ch.tf); else if (S.peek && ch.tf === 5) unlook(); else if (!S.want && S.tf0 !== ch.tf) panel(); S.tf0 = ch.tf;             // the candle size button keeps the case, like a tap on a floor
      if (a.playing) {
        if (S.want && T > S.want.end + 20) { if (S.peek) a.setTf(5); shut(); } if (n !== S.n) { const from = S.n; S.n = n; for (let i = Math.max(0, from); i < n; i++) { const b = day.bars[i]; if (T - b.t - 300 < 900 && ch.tf === 5 && at(b.t).worth) { a.pause(); S.own = true; a.seek(b.t + 300); open(b.t); S.T = a.T; return; } } S.html = ''; panel(); } if (!S.want) live(T);
      } else if (T !== S.T && !S.own) { const d = T - S.T; if (Math.abs(d) === 300 && T % 300 === 0 && n && ch.tf === 5) { S.T = T; S.n = n; open(day.bars[n - 1].t); return; } S.n = n; if (S.peek) a.setTf(5); if (S.want || S.c) shut(); else panel(); live(T, true); }
      S.own = false; S.T = T; const e = $line(); if (S.want && !S.peek && !S.focus && e && !e.firstElementChild && e.textContent === S.want.say) tell(S.want);
    },
    day() { S.want = S.c = null; S.k = S.ex = 0; S.peek = 0; S.focus = null; S.html = ''; S.ln = -1; S.band = null; bandK = ''; Q = null; if (ch.tf !== 5) app.setTf(5); axes(true); start(); }, resize() { bandK = ''; S.html = ''; Q = null; panel(); if (S.want) { if (S.peek) look(S.peek); else { axes(false); ch.fit(view(S.want), 0); } } },
    unmount(a) { delete ch.x; delete ch.tAt; if (X) X.remove(); X = null; a.panel.onclick = a.panel.onscroll = null; for (const v of ['--ch', '--rest']) a.panel.style.removeProperty(v); clearTimeout(S.back); S.want = S.c = null; S.k = S.ex = 0; S.peek = 0; S.focus = null; S.html = ''; S.band = null; },
    open(s) { const [h, m] = [+String(s).padStart(4, '0').slice(0, 2), +String(s).padStart(4, '0').slice(2, 4)]; open(app.day.d0 + (h >= 18 ? h - 24 : h) * 3600 + m * 60); }, state: S
  };
  /** the first look: the last move worth a look that had closed by now, else the newest closed candle. The clock stays where it is */
  function start() { const T = app.T, W = list(), t = W.length ? W[W.length - 1] : lastClosed(T); S.T = T; S.n = count(T); if (t != null) open(t); else { panel(); app.say('Tap any candle to see what moved it.'); } }
})(window.Mix);
