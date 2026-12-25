/* Glass chart, part 3: the camera, the hand, the words. window.look = { set(state), setData(day), probe() } */
(function (G) {
  'use strict';
  const $ = i => document.getElementById(i), q = new URLSearchParams(location.search), still = matchMedia('(prefers-reduced-motion:reduce)').matches || q.has('still');
  const cl = (v, a, b) => Math.max(a, Math.min(b, v)), mix = (a, b, t) => a + (b - a) * t, ease = t => t * t * (3 - 2 * t);
  const days = {}; const STORY = '2026-12-02', LASTDAY = '2026-12-23', LOSTDAY = '2026-12-22';
  const PL = window.PLANNER && window.GLASS_PLANS ? PLANNER.open(GLASS_PLANS.doc, GLASS_PLANS.state) : null, NEXT = PL && PL.next(), badge = PL ? PL.badge(Date.now() / 1000) : 'Mock-up. Not an order.';
  for (const k in window.GLASS_DATA) days[k] = new G.Day({ ...window.GLASS_DATA[k], planner: PL, skip: k === STORY ? ['macd1'] : [] });   // Dec 2: the story's own drawing of that same trade
  let D = days[STORY], R;
  try { R = new G.Renderer($('gl')); } catch (e) { $('words').textContent = 'This phone cannot draw the glass chart.'; console.error(e); return; }
  const ink = $('ink').getContext('2d');
  const at = (h, m = 0, d = D) => d.t0 + ((h < 18 ? h + 6 : h - 18) * 60 + m) * 60;
  const st = { T: at(0, 40), tf: 5, play: false, auto: true, story: false, focus: null, lean: 0, leanTo: 0, mode: 'story', time: 0, hold: 0 };
  // the view: which time sits at the right edge, seconds per pixel, price in the middle, pixels per point
  const v = { tr: 0, spx: 0, pc: 0, ppt: 0 }, to = { tr: 0, spx: 0, pc: 0, ppt: 0 }, u = { bars: 0, dy: 0, dx: 0 };
  let W = 0, H = 0, dpr = 1, B = {}, wide = false, snap = true, dprCap = Math.min(2, devicePixelRatio || 1);
  const fx = {}, lv = {}, live = { t: 0 };          // eased appearances per plan and per level, and the bar that is forming
  function layout() {
    W = innerWidth; H = innerHeight; wide = W >= 900; dpr = q.has('dpr') ? +q.get('dpr') : dprCap;
    const s = getComputedStyle($('plan')).bottom, sb = wide ? 0 : Math.max(0, parseFloat(s) - 118 || 0);
    B = wide ? { l: 26, r: W - 86, t: 104, b: H - 158, vol: 84 } : { l: 0, r: W - 64, t: 92, b: H - sb - 306, vol: 58 };
    B.b0 = B.b; B.b1 = wide ? B.b : H - sb - 176; box(0);
    R.size(W, H, dpr); const c = $('ink'), k = Math.min(3, Math.max(2, devicePixelRatio || 1)); c.width = W * k; c.height = H * k; ink.setTransform(k, 0, 0, k, 0, 0); snap = true;
  }
  function box(k) { B.b = mix(B.b0, B.b1, k); B.w = B.r - B.l; B.cx = (B.l + B.r) / 2; B.cy = (B.t + B.b) / 2; B.pb = B.b - B.vol - 14; B.pcY = (B.t + 18 + B.pb) / 2; }
  const X = t => B.r - (v.tr - t) / v.spx, Y = p => B.pcY - (p - v.pc) * v.ppt;     // exact, flat, in screen pixels
  /* never a crowd: the one in focus, whatever is on or just ended, then the nearest ones */
  const plansAt = T => { const all = D.day === LASTDAY && T >= D.tLast && NEXT ? D.next(NEXT.mock) : D.plans(T), max = wide ? 4 : 3;
    const w = p => p.m.id === st.focus ? 0 : p.state === 'on' ? 1 : p.state === 'won' || p.state === 'lost' ? 2 : p.state === 'close' ? 3 : p.state === 'waiting' ? 4 + Math.abs(p.dist) / 1e4 : 9;
    const keep = new Set(all.filter(p => p.state !== 'cancelled' || p.m.id === st.focus || fx[p.m.id]?.seen).sort((a, b) => w(a) - w(b)).slice(0, max)); return all.filter(p => keep.has(p)); };
  function wantView(T, plans, bars) {
    const f = plans.find(p => p.m.id === st.focus), s = st.tf * 60; let n = u.bars || (wide ? 88 : 34), pad = 2.5;
    if (st.mode === 'wide' && !u.bars) { n = bars.length + 4; pad = 3; }
    if (f && !u.bars) { pad = wide ? 30 : 13; n = (wide ? 84 : 36); if (f.state === 'on' || f.state === 'won' || f.state === 'lost') { const b = (Math.min(T, (f.m.tEnd || T) + 1500) - f.m.tOn) / s; n = Math.max(n, b + (wide ? 44 : 14) + pad * .6); pad = Math.max(6, pad - b * .35); } if (wide) pad = n * (f.est ? 660 : f.state === 'on' ? 560 : 400) / B.w; }
    to.spx = n * s / B.w; to.tr = T + pad * s + (u.dx || 0);
    const a = to.tr - n * s; let hi = -1e9, lo = 1e9; for (const b of bars) if (b.t >= a - s && b.t < to.tr) { hi = Math.max(hi, b.h); lo = Math.min(lo, b.l); }
    if (hi < lo) { hi = D.price(T) + 20; lo = hi - 40; }
    if (f) { const k = f.est || f.state === 'cancelled' ? f.nums : f.m; if (!f.none) { hi = Math.max(hi, k.target, k.stop, k.entry, f.m.level); lo = Math.min(lo, k.target, k.stop, k.entry, f.m.level, f.ext || 1e9); } else { hi = Math.max(hi, f.m.level); lo = Math.min(lo, f.m.level); } }
    const h = B.pb - B.t - 34, r = Math.max(hi - lo, 40); to.ppt = h / r * .93; to.pc = (hi + lo) / 2 + (u.dy || 0);
  }
  function text(plan) {
    const f = G.fmt, m = plan.m, n = plan.nums, buy = plan.s > 0, usd = a => '$' + Math.round(Math.abs(a)).toLocaleString('en-US'), lead = buy ? 'dips under' : 'pushes over';
    const V = f(m.level, m.level % 1 ? 2 : 0), about = `Smallest stop: about ${usd(n.risk)} at risk for ${usd(n.win)}, one micro.`; if (plan.say) return plan.say;
    if (plan.state === 'cancelled') return `Dropped. ATLAS was already in a trade, and it takes one at a time.`;
    if (plan.state === 'on') return `ATLAS bought ${f(m.entry)} at ${G.clock(m.tOn)}. Stop ${f(m.stop)}, target ${f(m.target)}. Now ${plan.usd >= 0 ? 'up' : 'down'} ${usd(plan.usd)}; risk ${usd(m.risk)}, goal ${usd(m.win)}.`.replace('bought', buy ? 'would have bought' : 'would have sold');
    if (plan.state === 'won') return `Target ${f(m.target)} reached at ${G.clock(m.tEnd)}. One micro would have made ${usd(m.net)} after costs.`;
    if (plan.state === 'lost') return `Stopped at ${f(m.stop)}, ${G.clock(m.tEnd)}. One micro would have lost ${usd(m.net)} after costs.`;
    if (plan.swept) return `NQ ${buy ? 'dipped under' : 'pushed over'} ${V}. If it turns back ${buy ? 'up' : 'down'}, ATLAS would ${buy ? 'buy' : 'sell'} near it, stop just ${buy ? 'under' : 'over'} ${f(plan.ext)}. About ${usd(n.risk)} at risk for ${usd(n.win)}.`;
    const early = st.T < at(2) ? 'From 2:00 AM: if' : 'If';
    return `${early} NQ ${lead} ${V} and turns back ${buy ? 'up' : 'down'}, ATLAS would ${buy ? 'buy' : 'sell'}. ${about}`;
  }
  let said = '', saidPick = '';
  function words(plans, T) {
    const px = D.price(T); $('last').textContent = G.fmt(Math.round(px * 4) / 4);
    $('words').textContent = D.words && T >= D.tLast ? D.words : T >= D.tLast ? (D.day === LASTDAY ? `Closed. ${D.name}'s session, to ${G.clock(D.tLast)}` : `${G.date(T)}. Session over`) : `${st.play ? 'Replay' : 'Paused'}. ${G.date(T)}, ${G.clock(T)} ET`;
    const f = plans.find(p => p.m.id === st.focus), h = f ? f.m.hist : null, name = f ? `ATLAS, ${f.s > 0 ? 'buy' : 'sell'}${f.m.next ? ', ' + G.date(Date.parse(NEXT.day) / 1000).slice(0, 3) : ''}` : '';
    const key = f ? name + text(f) : ''; $('plan').classList.toggle('on', !!f);
    if (key && key !== said) { said = key; $('pname').textContent = name; $('ptext').textContent = text(f); $('pnote').textContent = badge; $('phist').textContent = h ? `${h.won} of ${h.n} won since ${String(h.since).slice(0, 4)}, ${Math.round(h.avg) < 0 ? '-' : Math.round(h.avg) > 0 ? '+' : ''}$${Math.abs(Math.round(h.avg))} a trade after costs.` : ''; }
    const pk = plans.map(p => p.m.id + p.state + (p.m.id === st.focus)).join(); if (pk !== saidPick) { saidPick = pk; $('picks').innerHTML = plans[0]?.m.next ? `<span>${G.date(Date.parse(NEXT.day) / 1000).slice(0, 3)}</span>` : '';
      for (const p of plans) { const b = document.createElement('button'); b.setAttribute('aria-pressed', p.m.id === st.focus); b.innerHTML = '<i></i>'; if (p.m.next) b.className = 'nx'; const nm = { waiting: '', close: ' (close)', on: ' (on)', won: ' (won)', lost: ' (lost)', cancelled: ' (dropped)' }[p.state]; b.append(`${p.s > 0 ? 'Buy' : 'Sell'} ${G.fmt(p.est ? p.m.level : p.m.entry, 0)}${nm}`); b.onclick = () => { st.focus = st.focus === p.m.id ? null : p.m.id; st.leanTo = st.focus ? 1 : 0; u.bars = u.dx = u.dy = 0; st.story = st.story && !!st.focus; kick(); }; $('picks').append(b); } }
    const k = (T - D.t0) / (D.tLast - D.t0) * 1000; if (document.activeElement !== $('scrub') || st.play) $('scrub').value = k; $('scrub').style.setProperty('--p', k / 10 + '%'); $('scrub').setAttribute('aria-valuetext', G.clock(T) + ' Eastern');
    $('pi').setAttribute('d', st.play ? 'M6.5 5h3.6v14H6.5zM13.9 5h3.6v14h-3.6z' : 'M7 4.5v15l12-7.5z'); $('play').setAttribute('aria-label', st.play ? 'Pause' : 'Play the day');
  }
  /* ---- one frame */
  let cam = {}, frame = null, moving = 0;
  function rot(yaw, pit) { const a = Math.cos(yaw), b = Math.sin(yaw), c = Math.cos(pit), d = Math.sin(pit); return [a, d * b, -c * b, 0, c, d, b, -d * a, c * a]; }
  function chase(o, k, t, rate, dt) { const c = o[k] ?? t; const n = snap ? t : c + (t - c) * (1 - Math.exp(-rate * dt)); o[k] = Math.abs(n - t) < 1e-4 * (1 + Math.abs(t)) * .01 ? t : n; if (o[k] !== t) moving = 2; return o[k]; }
  function build(dt) {
    const T = st.T, bars = D.bars(T, st.tf).slice(), plans = plansAt(T), s = st.tf * 60; if (st.focus && !plans.some(p => p.m.id === st.focus)) { st.focus = null; st.leanTo = 0; }
    chase(st, 'tall', st.focus || D.mock.some(m => m.tOn && T < m.tEnd && T >= m.tSeen) ? 0 : 1, 2.2, dt); box(ease(st.tall)); wantView(T, plans, bars); const rt = st.drag ? 30 : st.play ? 3.2 : 5; for (const k of ['spx', 'tr', 'pc', 'ppt']) chase(v, k, to[k], k === 'tr' && st.play && !snap ? 6 : (k === 'pc' || k === 'ppt') && !st.drag && plans.some(p => p.m.id === st.focus && p.est && p.swept) ? 9 : rt, dt);
    chase(st, 'lean', still && false ? 0 : st.leanTo, 1.9, dt); const L = ease(cl(st.lean, 0, 1));
    // the bar that is forming slides to its price, never jumps
    const lb = bars[bars.length - 1]; if (lb && (T < D.tLast || D.live)) { if (live.t !== lb.t || snap) Object.assign(live, { t: lb.t, h: snap ? lb.h : lb.o, l: snap ? lb.l : lb.o, c: snap ? lb.c : lb.o, v: snap ? lb.v : 0 }); for (const k of ['h', 'l', 'c', 'v']) chase(live, k, lb[k], k === 'v' ? 6 : 11, dt); bars[bars.length - 1] = { ...lb, live: true, h: Math.max(live.h, live.c, lb.o), l: Math.min(live.l, live.c, lb.o), c: live.c, v: live.v }; }
    const px = lb && (T < D.tLast || D.live) ? live.c : D.price(T);
    const cx = t => X(t) - B.cx, cy = p => Y(p) - B.cy, bw = s / v.spx, hw = Math.max(.6, bw * .385), floor = B.b - B.cy, a = new Float32Array(bars.length * 32); let n = 0;
    let vm = 1; for (const b of bars) { const x = X(b.t + s / 2); if (x > -40 && x < W + 40) vm = Math.max(vm, b.v); } chase(st, 'vm', vm, 4, dt);
    const ok = st.only, put = (...z) => { if (ok && (z[6] !== ok.kind || ok.i % ok.m !== ok.k)) return; a.set(z, n); n += 8; }, vis = [];
    for (const b of bars) { if (ok) ok.i = Math.round(b.t / s); const x = cx(b.t + s / 2), sx = x + B.cx; if (sx < B.l - 30 || sx > B.r + 8) continue;
      const up = b.c >= b.o ? 1 : -1, r = b.h - b.l, str = b.rec ? cl(Math.abs(b.bought - b.sold) / (b.bought + b.sold || 1) / .10, .04, 1) : cl(r ? Math.pow(Math.abs(b.c - b.o) / r, 1.3) : 0, .04, 1);
      let y0 = cy(Math.max(b.o, b.c)), y1 = cy(Math.min(b.o, b.c)); if (y1 - y0 < 1) { const m = (y0 + y1) / 2; y0 = m - .5; y1 = m + .5; } const fade = cl((B.r + 8 - sx) / 14, 0, 1) * (wide ? cl((sx - B.l + 20) / 40, 0, 1) : 1), ww = Math.min(cl(hw * .20, .55, 1.6), hw * .5), yh = cy(b.h), yl = cy(b.l);
      if (y0 - yh > .3) put(x, ww, yh, y0, up, str, 1, fade); if (yl - y1 > .3) put(x, ww, y1, yl, up, str, 1, fade); put(x, hw, y0, y1, up, str, 0, fade);
      const vh = Math.max(1.5, b.v / st.vm * B.vol); if (!b.nv) put(x, hw, floor - vh, floor, up, Math.sqrt(b.v / st.vm), 2, fade); vis.push({ b, x: sx, y0: y0 + B.cy, y1: y1 + B.cy, yh: yh + B.cy, yl: yl + B.cy, up }); }
    // levels
    const foc = plans.find(p => p.m.id === st.focus), levels = [], tags = [], own = foc && !D.levels.some(l => l.px === foc.m.level && T >= l.from && !(l.until && T >= l.until)) ? [{ id: 'f' + foc.m.id, name: G.cap(String(foc.m.levelName || 'Level').replace(/^its /, '')), px: foc.m.level, side: foc.s > 0 ? 'below' : 'above', from: foc.m.tSeen || D.t0, taken: null }] : [];
    for (const l of D.levels.concat(own)) { const e = lv[D.day + l.id] || (lv[D.day + l.id] = { a: 0, g: 0, u: 0, k: 0 }), on = T >= l.from && !(l.until && T >= l.until); chase(e, 'a', on ? 1 : 0, 3, dt); if (e.a < .01) continue;
      const hit = l.taken != null && T >= l.taken; if (!hit) { e.k = 0; e.u = 0; } else if (snap && T - l.taken > 600 || still) { e.k = 1; e.u = st.crack ?? 9; } else if (e.u < 9) { e.u += dt; e.k = ease(cl(e.u / 3.4, 0, 1)); moving = 2; }
      const w = plans.filter(p => p.m.level === l.px && (p.state === 'waiting' || p.state === 'close')).map(p => p.state === 'close' ? .62 + .38 * cl(1 - p.dist / 30, 0, 1) : p === foc ? .5 : .3); chase(e, 'g', Math.max(0, ...w), 3, dt);
      const y = cy(l.px), sy = y + B.cy; if (sy < B.t - 6 || sy > B.pb + 26) continue; const xa = Math.max(B.l - 8 - B.cx, cx(l.from));
      const top = cam.R && !snap ? cl((P3(Math.max(xa, -B.cx), y)[1] - B.t + 34) / 16, 0, 1) : 1; levels.push({ L: [xa, B.r - B.cx + 4, y, e.a * top], K: [hit ? cx(l.taken) : 0, e.k, e.u, l.side === 'below' ? 1 : -1], M: [e.g, hit ? cl(e.u / 5, 0, 1) : 0, 0, 0] }); tags.push({ l, y, sy, xa, a: e.a * top, g: e.g, hit }); }
    // the mock-ups
    const vols = [], cases = [], planes = [], paths = [], dots = []; st.hit = [];
    for (const p of plans) { const m = p.m, e = fx[m.id] || (fx[m.id] = { a: 0, open: 0, on: 0, ghost: 0, end: 0 }), F = p === foc, end = p.state === 'won' || p.state === 'lost' || p.state === 'cancelled';
      e.seen = true; if (p.state !== 'won') e.w = -1; else if (F) { e.w = still ? 1.5 : snap && !st.play ? .0 : Math.max(0, e.w ?? 0) + dt; } if (p.none) { p.g = null; e.a = 0; continue; } chase(e, 'a', p.state === 'cancelled' ? (F ? .16 : 0) : F ? 1 : .26, 2.2, dt); chase(e, 'ghost', p.est && !end ? 1 : 0, 1.0, dt); chase(e, 'open', e.ghost > .55 || !p.est ? 1 : 0, 1.5, dt); chase(e, 'on', p.est || !m.tOn ? 0 : 1, 2, dt); chase(e, 'end', end && p.state !== 'cancelled' ? 1 : 0, 1.2, dt); if (e.a < .012) continue; if (!F && (Y(m.level) < B.t || Y(m.level) > B.pb)) continue;
      const k = p.est ? p.nums : m; for (const z of ['entry', 'stop', 'target']) chase(e, z, k[z], 2.4, dt);
      const pre = p.est || !m.tOn, nx = cx(T), x0 = pre ? nx + (p.swept ? 1.6 : 4.6) * bw : cx(m.tOn), x1 = pre || p.state === 'on' ? Math.max(B.r - B.cx - (wide && F ? 350 : 4), x0 + 60) : cx(m.tEnd), ye = cy(e.entry), ys = cy(e.stop), yt = cy(e.target);
      if (!F && x0 + B.cx > B.r - 24) { p.g = null; continue; }
      const sol = e.on, str = e.a * mix(.55, 1, sol) * mix(1, .42, e.end) * (p.state === 'close' ? 1.25 : 1), o = ease(e.open), bx = (y0, y1) => { const y = mix(y0, y1, o); return [x0, Math.min(y0, y), x1, Math.max(y0, y)]; };
      if (o > .01) { const won = p.state === 'won', lost = p.state === 'lost'; vols.push({ box: bx(ye, ys), v: [0, str * (won ? .35 : lost ? 1.6 : 1), ye, sol] }, { box: bx(ye, yt), v: [1, str * (won ? 1.8 : lost ? .3 : 1), ye, sol] }); }
      if (o > .01 && F) cases.push({ box: [x0, mix(ye, Math.min(ys, yt), o), x1, mix(ye, Math.max(ys, yt), o)], v: [e.a * o * (p.state === 'won' ? 1 : mix(1, .6, e.end)), still ? .30 : st.time / 13 + .1, ye, p.s], won: e.w ?? -1 });
      planes.push({ L: [x0, x1, ye, e.a * mix(1, .5, e.end) * cl(e.ghost + e.on + (end ? 1 : 0), 0, 1)], solid: sol }); st.hit.push({ id: m.id, x0: x0 + B.cx, x1: x1 + B.cx, y0: Math.min(ys, yt) + B.cy, y1: Math.max(ys, yt) + B.cy });
      if (F) { const run = still ? -1 : (st.time * .30) % 1.35, yl = cy(m.level), y0 = cy(px), pts = [];
        const curve = (P, seg = 22) => { const out = []; for (let i = 0; i < P.length - 1; i++) { const a0 = P[Math.max(0, i - 1)], b0 = P[i], c0 = P[i + 1], d0 = P[Math.min(P.length - 1, i + 2)]; for (let j = 0; j < seg; j++) { const t = j / seg, h = (a, b, c, d) => { const mA = (c - a) * .42, mB = (d - b) * .42; return (2 * t ** 3 - 3 * t * t + 1) * b + (t ** 3 - 2 * t * t + t) * mA + (-2 * t ** 3 + 3 * t * t) * c + (t ** 3 - t * t) * mB; }; out.push([h(a0[0], b0[0], c0[0], d0[0]), h(a0[1], b0[1], c0[1], d0[1])]); } } out.push(P[P.length - 1]); return out; };
        if (p.est && e.ghost > .02) { // the ghost of the setup: the sweep, the turn back
          const dip = cy(p.swept ? p.ext : e.stop + p.s * .25), P = p.swept ? [[nx, y0], [x0, ye]] : [[nx, y0], [nx + 1.5 * bw, mix(y0, yl, .72)], [nx + 3 * bw, dip], [x0, ye]];
          paths.push({ pts: curve(P), w: 9, col: [.72, .84, 1], P: [cl(e.ghost * 1.15, 0, 1), -1, e.a * .75, 1] }); }
        // what comes next, honestly: both ends, each as bright as its real odds
        if (!end) { const xs = p.est ? x0 : Math.max(nx, x0), y1 = p.est ? ye : y0, xe = x1 - 7; for (const [win, yy, col] of [[true, yt, [.42, .80, 1]], [false, ys, [.56, .42, 1]]]) { const od = G.odds(m.hist, win), br = od ? .16 + .62 * od.p : .3, dy = yy - y1; if (xe - xs < 14) continue;
          paths.push({ pts: curve([[xs, y1], [mix(xs, xe, .34), y1 + dy * .13], [mix(xs, xe, .70), y1 + dy * .56], [xe, yy]], 26), w: 11, k: od ? .5 + 2 * od.p : 1, col, P: [cl(e.open * 1.15, 0, 1), -1, e.a * br, 1] }); dots.push({ d: [xe, yy, 2.2, e.a * o * br], col }); } }
        else if (p.state === 'won') dots.push({ d: [x1, yt, 3.2, e.a], col: [.5, .85, 1] }); else if (p.state === 'lost') dots.push({ d: [x1, ys, 3.2, e.a], col: [.6, .4, 1] }); }
      p.g = { x0, x1, ye, ys, yt, o, e, k }; }
    dots.push({ d: [cx(Math.min(T, D.tLast)), cy(px), 1.9, st.reader ? .3 : 1], col: [.6, .85, 1] });
    // the camera
    const fg = foc && foc.g, FX = fg ? mix(mix(cx(T), fg.x0, .5), fg.x1, .25) : (cam.FX ?? 0), FY = fg ? mix(fg.ye, fg.yt, .25) : (cam.FY ?? 0); chase(cam, 'FX', FX, 3, dt); chase(cam, 'FY', FY, 3, dt);
    const sway = still ? 0 : Math.sin(st.time * .23) * .012 * L, yaw = (wide ? .20 : .185) * L + sway, pit = -.095 * L, DD = Math.max(760, (B.b - B.t) * 1.75);
    cam.c = [B.cx, B.cy]; cam.D = DD; cam.R = rot(yaw, pit); cam.F = [cam.FX, cam.FY, 0]; cam.F2 = [cam.FX * (1 - .10 * L), cam.FY * (1 - .10 * L), (wide ? 34 : 18) * L]; cam.dof = L;
    if (L === 0) { cam.R = rot(0, 0); cam.F2 = cam.F; }
    const prof = D.profile(T); if (prof !== st.pf || st.pn !== D._pi) { st.pf = prof; st.pn = D._pi; R.setProfile(prof); }
    frame = { bars: a.subarray(0, n), cam, floor, depth: cl(bw * 1.7, 6, wide ? 30 : 26), time: st.time, vols, cases, planes, paths, dots, levels, relief: { box: [B.l - B.cx - 30, B.t - B.cy - 40, B.r - B.cx + 6, floor], pm: [v.pc + (B.pcY - B.cy) / v.ppt, v.ppt, D.lo, D.rows], w: B.w * .40, show: wide ? 1 - .55 * L : 1 } };
    return { bars, plans, foc, tags, vis, px, T };
  }
  const P3 = (x, y, z = 0) => { const p = [x - cam.F[0], y - cam.F[1], z - cam.F[2]], m = cam.R, a = m[0] * p[0] + m[3] * p[1] + m[6] * p[2] + cam.F2[0], b = m[1] * p[0] + m[4] * p[1] + m[7] * p[2] + cam.F2[1], c = m[2] * p[0] + m[5] * p[1] + m[8] * p[2] + cam.F2[2], w = (cam.D - c) / cam.D; return [a / w + B.cx, b / w + B.cy]; };
  /* ---- ink: every word and number, crisp, on the same projection */
  const F1 = '13px -apple-system,"SF Pro Text","Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif';
  function inkDraw(s) {
    const c = ink; c.clearRect(0, 0, W, H); if (R.debug) return; c.font = F1; c.textBaseline = 'middle'; const lastY = P3(B.r - B.cx, Y(s.px) - B.cy)[1], busy = [[lastY - 13, lastY + 13]], put = (t, x, y, col, al, a = 1) => { c.globalAlpha = a; c.fillStyle = col; c.textAlign = al; c.shadowColor = '#000'; c.shadowBlur = 5; c.fillText(t, x, y); c.shadowBlur = 0; c.globalAlpha = 1; };
    const nb = [], free = (y, h = 9) => !busy.some(b => y + h > b[0] && y - h < b[1]), rx = W - (wide ? 14 : 8);
    if (s.foc && s.foc.g && s.foc.state !== 'cancelled') { const p = s.foc, g = p.g, k = g.k; for (const [n, pr, y] of [['target', k.target, g.yt], ['entry', k.entry, g.ye], ['stop', k.stop, g.ys]]) { if (Math.abs(g.e[n] - pr) * v.ppt > 2) continue; /* still sliding: no number until it stands on its price */ const sy = P3(B.r - B.cx, y)[1]; if (g.o > .5 && free(sy)) { put(G.fmt(pr, 0), rx, sy, n === 'stop' ? '#c9b8ff' : '#bfe6ff', 'right', g.e.a); busy.push([sy - 9, sy + 9]); }
        if (n === 'entry' || g.o < .6 || (p.state === 'won' && n === 'stop') || (p.state === 'lost' && n === 'target')) continue; const win = n === 'target', od = G.odds(p.m.hist, win), done = p.state === 'won' || p.state === 'lost', $$ = a => (a < 0 ? '-$' : '+$') + Math.abs(Math.round(a)).toLocaleString('en-US');
        const t = done ? $$(p.m.net) : `${win ? $$(k.win ?? p.m.win) : $$(-(k.risk ?? p.m.risk))}${od ? ', ' + od.say : ''}`, q0 = P3(g.x1, y), w = c.measureText(t).width, x = Math.min(q0[0], B.r) - 4, yy = q0[1] + (y < g.ye ? -20 : 20); c.fillStyle = `rgba(2,4,9,${.62 * g.e.a * cl((yy - B.t + 14) / 10, 0, 1)})`; c.beginPath(); c.roundRect(x - w - 6, yy - 10, w + 12, 20, 6); c.fill(); put(t, x, yy, win ? '#d8efff' : '#d3c6ff', 'right', cl((g.o - .6) * 2.5, 0, 1) * g.e.a * cl((yy - B.t + 14) / 10, 0, 1)); nb.push({ x: x - w, y: yy, w }); } }
    for (const t of s.tags) { const sy = P3(B.r - B.cx, t.y)[1]; if (t.a > .4 && sy > B.t - 6 && free(sy)) { put(G.fmt(t.l.px, t.l.px % 1 ? 2 : 0), rx, sy, '#d3deee', 'right', t.a); busy.push([sy - 9, sy + 9]); } }
    const step = [5, 10, 20, 25, 50, 100, 200, 250, 500].find(z => z * v.ppt >= (wide ? 46 : 50)) || 1000, p0 = v.pc - (B.pb + 20 - B.pcY) / v.ppt, p1 = v.pc + (B.pcY - B.t) / v.ppt;
    for (let p = Math.ceil(p0 / step) * step; p < p1; p += step) { const y = P3(B.r - B.cx, Y(p) - B.cy)[1]; if (free(y)) put(G.fmt(p, 0), rx, y, '#a3b1c8', 'right'); }
    // last price
    const lt = G.fmt(Math.round(D.price(s.T) * 4) / 4); c.fillStyle = '#d9f0ff'; const tw = c.measureText(lt).width; c.beginPath(); c.roundRect(rx - tw - 5, lastY - 11, tw + 10, 22, 5); c.fill(); c.fillStyle = '#04101c'; c.textAlign = 'right'; c.fillText(lt, rx, lastY + .5);
    const lp = P3(X(Math.min(s.T, D.tLast)) - B.cx + 5, Y(s.px) - B.cy); c.strokeStyle = 'rgba(200,232,255,.42)'; c.setLineDash([1.5, 4]); c.beginPath(); c.moveTo(lp[0], lp[1]); const le = wide && s.foc && s.foc.g ? P3(s.foc.g.x1, Y(s.px) - B.cy) : [rx - tw - 7, lastY]; if (le[0] > lp[0]) { c.lineTo(le[0], le[1]); c.stroke(); } c.setLineDash([]);
    // level names, never on top of each other
    // a name never sits on a candle: far left above or below its line, then further along it, then on two short lines
    const bx = s.vis.map(z => { const a = P3(z.x - B.cx, z.yh - B.cy), b = P3(z.x - B.cx, z.yl - B.cy); return [a[0], a[1], b[1]]; }), g = s.foc && s.foc.g, gb = g && [P3(g.x0, g.ye)[0] - 14, P3(g.x1, g.ye)[0] + 14, Math.min(P3(g.x0, g.yt)[1], P3(g.x0, g.ys)[1]), Math.max(P3(g.x0, g.yt)[1], P3(g.x0, g.ys)[1])], hw = B.w / Math.max(1, B.w * v.spx / (st.tf * 60)) * .4;
    for (const t of s.tags.slice().sort((a, b) => b.g - a.g || a.hit - b.hit)) { const x0 = Math.max(P3(Math.max(t.xa, B.l - B.cx), t.y)[0] + 10, wide ? 26 : 9), one = [t.l.name], sp = t.l.name.lastIndexOf(' '), two = sp > 0 ? [t.l.name.slice(0, sp), t.l.name.slice(sp + 1)] : one; let best = null;
      const at1 = (ln, x, side) => { const w = Math.max(...ln.map(q => c.measureText(q).width)), h = ln.length * 17, ly = P3(x + w / 2 - B.cx, t.y)[1], y = side ? ly + 5 + h / 2 : ly - 4 - h / 2; if (x + w > B.r - 24 || y - h / 2 < B.t - 14 || y + h / 2 > P3(x - B.cx, B.b - B.vol - B.cy)[1] - 2) return null; if (nb.some(b => Math.abs(b.y - y) < (h + 17) / 2 && x < b.x + b.w + 10 && b.x < x + w + 10)) return null; if (bx.some(b => b[0] > x - hw - 3 && b[0] < x + w + hw + 3 && b[1] < y + h / 2 && b[2] > y - h / 2)) return null; if (gb && x + w > gb[0] && x < gb[1] && y + h / 2 > gb[2] && y - h / 2 < gb[3]) return null; return { ln, x, y, w, h }; };
      for (const side of [1, 0]) best = best || at1(one, x0, side); for (const side of [1, 0]) best = best || at1(two, x0, side); for (let x = x0 + 12; !best && x < B.r - 60; x += 12) best = at1(one, x, 1) || at1(one, x, 0);
      if (!best) continue; const { ln, x, y, w, h } = best, al = t.a * .7; nb.push({ x, y, w }); c.fillStyle = `rgba(2,4,9,${al})`; c.beginPath(); c.roundRect(x - 7, y - h / 2 - 1, w + 14, h + 2, 6); c.fill(); ln.forEach((q, i) => put(q, x, y - h / 2 + 8.5 + i * 17, t.g > .3 ? '#eef7ff' : '#b4c3da', 'left', t.a * (t.hit && t.g < .2 ? .88 : 1))); }
    // time
    const mins = [15, 30, 60, 120, 180, 240, 360].find(m => m * 60 / v.spx > (wide ? 96 : 74)) || 720, tl = v.tr - B.w * v.spx; for (let t = Math.ceil(tl / (mins * 60)) * mins * 60; t < v.tr; t += mins * 60) { const x = X(t); if (x < 26 || x > B.r - 14 || t < D.t0) continue; const q0 = P3(x - B.cx, B.b - B.cy, 0); if (q0[0] < 28 || (t > D.tLast && s.foc && s.foc.m.next)) continue; put(G.clock(t), q0[0], q0[1] + 15, '#a3b1c8', 'center'); }
    if (st.reader) reader(s);
  }
  function reader(s) {
    const r = st.reader, z = s.vis.reduce((a, b) => Math.abs(b.x - r.x) < Math.abs(a.x - r.x) ? b : a, s.vis[0]); if (!z) return; const c = ink, b = z.b, src = b.live ? D.bars(s.T, st.tf).slice(-1)[0] : b;
    c.strokeStyle = 'rgba(215,238,255,.5)'; c.lineWidth = 1; c.beginPath(); c.moveTo(z.x, B.t); c.lineTo(z.x, B.b); const y = cl(r.y, B.t, B.pb + 20); c.moveTo(B.l, y); c.lineTo(B.r, y); c.stroke();
    const p = G.fmt(Math.round((v.pc + (B.pcY - y) / v.ppt) * 4) / 4), tw = c.measureText(p).width, rx = W - (wide ? 14 : 8); c.fillStyle = '#10192a'; c.beginPath(); c.roundRect(rx - tw - 5, y - 11, tw + 10, 22, 5); c.fill(); c.fillStyle = '#eef7ff'; c.textAlign = 'right'; c.fillText(p, rx, y);
    const e = $('read'), row = (a, d) => `<div><span>${a}</span>${d}</div>`, i = x => Math.round(x).toLocaleString('en-US'); e.innerHTML = `<b>${G.clock(src.t)} ET</b>` + row('Open', G.fmt(src.o)) + row('High', G.fmt(src.h)) + row('Low', G.fmt(src.l)) + row('Close', G.fmt(src.c)) + row(D.unit, src.nv ? 'not recorded' : i(src.v)) + (src.rec ? row('NQ bought', i(src.bought)) + row('NQ sold', i(src.sold)) : row('Bought, sold', 'not recorded'));
    e.hidden = false; const bw = e.offsetWidth, L = z.x > W / 2 ? z.x - bw - 22 : z.x + 22; e.style.transform = `translate(${cl(L, 8, W - bw - 8)}px,${B.t + 6}px)`;
  }
  /* ---- the clock of the replay */
  const speed = T => { if (!st.story) return 540; const h = (T - D.t0) / 3600 - 6; return h < 1.3 ? 400 : h < 2 ? 330 : h < 2.6 ? 190 : h < 7.3 ? 860 : 600; };
  function step(dt) {
    st.time += dt; if (st.hold > 0) { st.hold -= dt; if (st.hold <= 0 && st.story) st.play = true; moving = 2; }
    if (st.play) { const a = st.T; st.T = Math.min(D.tLast, st.T + dt * speed(st.T)); moving = 2;
      if (!st.focus && !st.noFocus) { const p = D.mock.find(m => m.tSeen > a - 1 && m.tSeen <= st.T && m.tOn) || (st.story && D.mock.find(m => m.tOn && a >= m.tSeen && a < m.tEnd)); if (p) { st.focus = p.id; st.leanTo = 1; } }
      const f = D.mock.find(m => m.id === st.focus); if (f && f.tEnd && a < f.tEnd && st.T >= f.tEnd) { st.T = f.tEnd; if (st.story) { st.play = false; st.after = 7; } }
      if (st.T >= D.tLast) st.play = false; }
    if (st.after > 0) { st.after -= dt; moving = 2; if (st.after <= 0 && st.story) { st.leanTo = 0; st.focus = null; st.noFocus = true; st.mode = 'wide'; st.story = false; } }
  }
  let prev = 0, raf = 0, slow = 0, n60 = 0, lastS = null;
  function tick(now) {
    raf = 0; if (st.manual) return; if (document.hidden) return; const dt = prev ? Math.min(.05, (now - prev) / 1000) : .016; const raw = prev ? now - prev : 16; prev = now; moving = Math.max(0, moving - 1);
    step(dt); lastS = build(dt); snap = false; R.draw(frame); inkDraw(lastS); words(lastS.plans, st.T);
    if (moving && !q.has('dpr') && ++n60 > 30) { slow = slow * .94 + raw * .06; if (n60 > 90 && slow > 21 && dprCap > 1.25) { dprCap = Math.max(1.25, dprCap - .25); n60 = 0; slow = 16; layout(); } }
    if (moving || (!still && (st.focus || st.lean > 0))) raf = requestAnimationFrame(tick); else prev = 0;
  }
  const kick = () => { moving = 2; if (!raf) { raf = requestAnimationFrame(tick); } };
  /* ---- states */
  function set(name) {
    const go = (day, T, o = {}) => { D = days[day]; Object.assign(st, { T, tf: 5, play: false, story: false, focus: null, lean: 0, leanTo: 0, mode: '', hold: 0, after: 0, noFocus: false, crack: null, reader: null }, o); u.bars = u.dx = u.dy = 0; for (const k in fx) delete fx[k]; for (const k in lv) delete lv[k]; cam.FX = cam.FY = undefined; if (st.focus) st.lean = st.leanTo = 1; $('read').hidden = true; document.querySelectorAll('#tf button').forEach(b => b.setAttribute('aria-pressed', b.dataset.tf === '5')); snap = true; };
    const S2 = STORY, id = days[S2].mock[0].id, a2 = (h, m) => at(h, m, days[S2]);
    ({ plan: () => go(S2, a2(1, 56), { focus: id }), sweep: () => go(S2, a2(2, 12), { focus: id, crack: 1.9 }), next: () => go(LASTDAY, days[LASTDAY].tLast, { focus: 'next-sr-short' }), lost: () => go(LOSTDAY, at(4, 48, days[LOSTDAY]), { focus: 'macd1' }), dropped: () => go(S2, a2(10, 1), { focus: 'sr5' }), on: () => go(S2, a2(4, 20), { focus: id }), won: () => go(S2, a2(7, 22), { focus: id }), calm: () => go(LASTDAY, days[LASTDAY].tLast), wide: () => go(S2, days[S2].tLast, { mode: 'wide' }),
      story: () => { go(S2, a2(0, 40), { story: true, hold: 2.6 }); if (still) set('plan'); } }[name] || (() => set('story')))(); kick();
  }
  /* ---- the hand */
  const pad = $('pad'), pt = new Map(); let g0 = null, lp = 0, tap = 0;
  const mine = () => { st.auto = false; }, flat = () => { st.leanTo = 0; };
  pad.addEventListener('pointerdown', e => { pad.setPointerCapture(e.pointerId); pt.set(e.pointerId, [e.offsetX, e.offsetY]); const a = [...pt.values()]; g0 = { a: a.map(p => [...p]), bars: B.w * v.spx / (st.tf * 60), dx: u.dx, dy: u.dy, moved: false, spx: v.spx, ppt: v.ppt, t: e.timeStamp }; clearTimeout(lp); st.reader = null; $('read').hidden = true; if (a.length === 1) lp = setTimeout(() => { if (g0 && !g0.moved) { st.reader = { x: g0.a[0][0], y: g0.a[0][1] }; flat(); kick(); } }, 260); kick(); });
  pad.addEventListener('pointermove', e => { if (!pt.has(e.pointerId)) return; pt.set(e.pointerId, [e.offsetX, e.offsetY]); const a = [...pt.values()]; if (st.reader && g0 && e.timeStamp - g0.t < 260 && Math.hypot(a[0][0] - g0.a[0][0], a[0][1] - g0.a[0][1]) > 7) { st.reader = null; $('read').hidden = true; } if (st.reader) { st.reader = { x: a[0][0], y: a[0][1] }; kick(); return; }
    if (a.length === 2 && g0.a.length === 2) { const d = p => Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]); u.bars = cl(g0.bars * d(g0.a) / Math.max(20, d(a)), 10, 290); g0.moved = true; flat(); mine(); st.drag = true; }
    else if (a.length === 1) { const dx = a[0][0] - g0.a[0][0], dy = a[0][1] - g0.a[0][1]; if (!g0.moved && Math.hypot(dx, dy) < 7) return; g0.moved = true; clearTimeout(lp); if (!u.bars) u.bars = g0.bars; const span = st.T - D.t0; u.dx = cl(g0.dx - dx * g0.spx, -span, B.w * g0.spx * .6); u.dy = cl(g0.dy + dy / g0.ppt, -300, 300); mine(); st.drag = true; } kick(); });
  const up = e => { clearTimeout(lp); if (st.reader && g0 && e.timeStamp - g0.t < 260) { st.reader = null; $('read').hidden = true; } const was = g0 && !g0.moved && !st.reader; pt.delete(e.pointerId); st.drag = false; if (st.reader) { st.reader = null; $('read').hidden = true; } else if (was && e.type === 'pointerup') { const n = e.timeStamp; if (n - tap < 320) { fit(); tap = 0; } else { tap = n; const h = (st.hit || []).filter(z => e.offsetX > z.x0 - 6 && e.offsetX < z.x1 + 6 && e.offsetY > z.y0 - 10 && e.offsetY < z.y1 + 10).sort((a, b) => (a.y1 - a.y0) - (b.y1 - b.y0))[0]; if (h) { st.focus = h.id; st.leanTo = 1; u.bars = u.dx = u.dy = 0; } } }
    if (pt.size) { const a = [...pt.values()]; g0 = { a: a.map(p => [...p]), bars: B.w * v.spx / (st.tf * 60), dx: u.dx, dy: u.dy, moved: true, spx: v.spx, ppt: v.ppt }; } kick(); };
  pad.addEventListener('pointerup', up); pad.addEventListener('pointercancel', up);
  pad.addEventListener('wheel', e => { e.preventDefault(); if (e.ctrlKey || Math.abs(e.deltaY) > Math.abs(e.deltaX)) { u.bars = cl((u.bars || B.w * to.spx / (st.tf * 60)) * Math.exp(e.deltaY * .0015), 10, 290); flat(); } else u.dx = cl(u.dx + e.deltaX * v.spx, D.t0 - st.T, B.w * v.spx * .6); kick(); }, { passive: false });
  function fit() { u.bars = u.dx = u.dy = 0; st.mode = st.focus || st.mode === 'wide' ? '' : 'wide'; if (!st.focus) st.leanTo = 0; kick(); }
  pad.addEventListener('keydown', e => { const k = e.key, b = u.bars || B.w * to.spx / (st.tf * 60); if (k === 'ArrowLeft' || k === 'ArrowRight') u.dx = cl(u.dx + (k === 'ArrowLeft' ? -4 : 4) * st.tf * 60, D.t0 - st.T, 3600 * 3); else if (k === '+' || k === '=') u.bars = cl(b * .8, 10, 290); else if (k === '-') u.bars = cl(b * 1.25, 10, 290); else if (k === '0') fit(); else if (k === ' ') $('play').click(); else return; e.preventDefault(); kick(); });
  $('play').onclick = () => { if (st.after > 0) st.after = 0; if (!st.play && st.T >= D.tLast) { st.T = D.t0 + 1800; st.noFocus = false; snap = true; } st.play = !st.play; st.hold = 0; if (st.mode === 'wide') st.mode = ''; kick(); };
  $('scrub').oninput = e => { st.play = false; st.story = false; st.hold = st.after = 0; if (st.mode === 'wide') st.mode = ''; st.crack = null; const T = D.t0 + 60 + (D.tLast - D.t0 - 60) * e.target.value / 1000; if (Math.abs(T - st.T) > 900) live.t = 0; st.T = T; const m = D.mock.find(z => z.tOn && T >= z.tSeen && T < z.tEnd + 1800); if (m && !st.focus && !st.noFocus) { st.focus = m.id; st.leanTo = 1; } kick(); };
  $('scrub').onchange = e => e.target.blur(); $('fit').onclick = fit;
  $('tf').onclick = e => { const b = e.target.closest('button'); if (!b) return; st.tf = +b.dataset.tf; u.bars = u.dx = 0; live.t = 0; document.querySelectorAll('#tf button').forEach(z => z.setAttribute('aria-pressed', z === b)); kick(); };
  addEventListener('resize', () => { layout(); kick(); }); document.addEventListener('visibilitychange', () => { prev = 0; kick(); });
  $('gl').addEventListener('webglcontextlost', e => { e.preventDefault(); setTimeout(() => location.reload(), 400); });
  /* desktop: the words sit beside the hologram */
  const place = () => { if (!wide) { $('plan').style.cssText = ''; return; } const f = lastS && lastS.foc; if (f && f.g) { const p = P3(f.g.x1, mix(f.g.ye, f.g.yt, .5)); $('plan').style.left = cl(p[0] + 30, 30, B.r - 312) + 'px'; $('plan').style.top = cl(p[1] - 70, 110, H - 420) + 'px'; } };
  const _w = words; words = (a, b) => { _w(a, b); place(); };
  window.look = { set, setData(raw) { const same = D.live && D.day === raw.day; days[raw.day] = D = new G.Day(raw); st.T = D.tLast; st.play = st.story = false; if (!same) { st.focus = null; st.leanTo = 0; st.mode = ''; live.t = 0; snap = true; } kick(); },
    probe() { return { bars: lastS.vis.map(z => ({ t: z.b.t, x: z.x, o: z.b.o, h: z.b.h, l: z.b.l, c: z.b.c, up: z.up })), levels: lastS.tags.map(t => ({ px: t.l.px, name: t.l.name })), v: { ...v }, B: { ...B }, lean: st.lean, T: st.T, dpr }; },
    debug(n) { R.debug = n; kick(); }, tune: { st, fx, cam, kick, view: v, at }, frame(dt = 1 / 60, draw = true) { st.manual = true; step(dt); lastS = build(dt); snap = false; if (draw) { R.draw(frame); inkDraw(lastS); words(lastS.plans, st.T); R.gl.finish(); } return { T: st.T, y: Y(lastS.px), x: X(st.T), lean: st.lean, focus: st.focus, play: st.play }; } };
  layout(); set(q.get('s') || 'story');
})(window.Glass);
