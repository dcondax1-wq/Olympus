/* The cockpit, part 5: the seat. Layout, clock, fingers, words. window.look = { set(state), probe(T), setDay(day) } */
(function (G) {
  'use strict';
  const $ = id => document.getElementById(id), cl = G.cl, Q = new URLSearchParams(location.search), RM = matchMedia('(prefers-reduced-motion: reduce)').matches, still = RM || Q.get('s') === 'still' || Q.has('still');
  const pic = $('pic'), c = pic.getContext('2d'), glass = new G.Glass(), light = new G.Light($('room'));
  const P = PLANNER.open(COCKPIT_PLANS.doc, COCKPIT_PLANS.state), DAYS = {}, order = Object.keys(COCKPIT_DATA).sort().reverse(), get = k => DAYS[k] || (DAYS[k] = Object.assign(new G.Day(COCKPIT_DATA[k], P), k === order[0] ? { next: P.next() } : {}));
  const NOTE = { '2026-12-23': 'The newest session. No trade.', '2026-12-22': 'One plan lost, one won.', '2026-12-21': 'A plan that lost.', '2026-12-04': 'Jobs report day. A plan that won.' };
  const S = { day: null, T: 0, tf: 5, autoTf: true, play: false, rate: 60, follow: true, spp: 0, tR: 0, plan: null, pick: null, focus: null, fz: 0, read: null, readA: 0, dirty: true, nx: 1, nr: 0, grow: 1, inset: 0, page: 0, pg: 0, tilt: 0, roll: null, shown: null, story: false };
  let W, H, dpr, geo, q = 1;

  function layout() {
    W = innerWidth; H = innerHeight; const wide = W >= 900 && H < W * 1.1; dpr = Math.min(2, devicePixelRatio || 1) * q; if (Q.has('dpr')) dpr = +Q.get('dpr');
    pic.width = Math.round(W * dpr); pic.height = Math.round(H * dpr); const bot = H - 34, m = wide ? 18 : 7, ch = 46; let sy1, I; const st = parseFloat(getComputedStyle($('safe')).paddingTop) || 0, short = !wide && H - st < 830;
    const cy = bot - ch;
    if (wide) { sy1 = Math.round(cy - 268); const py = sy1 + 50, ph = cy - 14 - py, u = W - 2 * m - 24; let x = m + 12; const add = (id, w, r) => { const b = { id, x, y: py, w, h: ph, r: r || 16, a: 1 }; x += w + 22; return b; }; const g = 22 * 5, r = u - g; I = [add('speed', ph, ph / 2), add('radar', (r - ph) * .27), add('balance', (r - ph) * .155), add('range', (r - ph) * .155), add('clock', (r - ph) * .13), add('plan', (r - ph) * .29)]; }
    else { const k = cl((H - 667) / 207, 0, 1.4), pl = H - st < 700 ? 64 : 97, rb = 74 + 4 * k, ra = 106 + 14 * k, gp = 13, y3 = cy - 11 - pl - (short ? 4 : 0), y2 = short ? y3 - 22 - ra : y3 - gp - rb, y1 = short ? y2 : y2 - gp - ra; sy1 = Math.round(y1 - 50); const x = m + 6, w = W - 2 * x, t = (w - 2 * gp) / 3; I = [{ id: 'speed', x, y: y1, w: ra, h: ra, r: ra / 2 }, { id: 'radar', x: x + ra + gp, y: y1, w: w - ra - gp, h: ra, r: 20 }, { id: 'trio', x, y: y2, w, h: short ? ra : rb, r: 26 }, { id: 'balance', x: x + 5, y: y2, w: w * .36, h: short ? ra : rb, r: 12, sub: 1 }, { id: 'range', x: x + w * .37, y: y2, w: w * .32, h: short ? ra : rb, r: 12, sub: 1 }, { id: 'clock', x: x + w * .70, y: y2, w: w * .29, h: short ? ra : rb, r: 12, sub: 1 }, { id: 'plan', x, y: y3, w, h: pl, r: 9 }]; }
    if (short) for (const b of I) if (b.id !== 'plan') b.pg = b.id === 'speed' || b.id === 'radar' ? 0 : 1;
    const S0 = [wide ? -2 : -3, -70, W + (wide ? 2 : 3), sy1], pr = I.reduce((a, b) => ({ x: Math.min(a.x, b.x), y: Math.min(a.y, b.y), x1: Math.max(a.x1, b.x + b.w), y1: Math.max(a.y1, b.y + b.h) }), { x: 1e4, y: 1e4, x1: 0, y1: 0 });
    geo = { W, S: S0, bow: wide ? 16 : 9, crest: sy1 + 9, base: I, panel: pr, wide, short, y0: (wide ? 126 : 112) + st, nuts: wide ? [12, sy1 + 62, W - 12, sy1 + 62, 12, H - 14, W - 12, H - 14] : [11, I[2].y - 7, W - 11, I[2].y - 7, 11, H - 14, W - 11, H - 14], msg: sy1 + (wide ? 32 : 22), plot: { x0: m + 9, x1: W - m - (wide ? 86 : 62), y0: (wide ? 126 : 112) + st, y1: sy1 - (wide ? 104 : 74) }, vol: [sy1 - (wide ? 94 : 66), sy1 - (wide ? 58 : 42)], del: [sy1 - (wide ? 54 : 39), sy1 - (wide ? 32 : 23)], timeY: sy1 - (wide ? 12 : 6), stripY: (wide ? 88 : 80) + st };
    glass.lay(geo); light.size(W, H, dpr); const C0 = $('ctl'); C0.style.top = cy + 'px'; $('days').style.bottom = H - cy + 8 + 'px'; if (wide) { C0.style.left = m + 12 + 'px'; C0.style.right = m + 12 + 'px'; } const z = $('scrub'); z.width = Math.max(1, z.clientWidth * dpr); z.height = 46 * dpr; if (!S.spp) S.spp = 300 / (wide ? 9 : 5.6); S.dirty = true;
  }
  const fut = () => { const z = cl((300 / S.spp - 40) / 40, 0, 1); return geo.wide ? 210 - 90 * z : 116 - 66 * z; };
  const setT = t => { S.T = cl(t, S.day.t0 + 60, S.day.tLast); S.dirty = true; };
  function open(k, T) { S.day = get(k); S.pick = null; S.follow = true; S.lo = null; S.shown = null; setT(T ?? S.day.tLast); $('dayb').textContent = G.date(S.day.nyo).replace(/,.* /, ' '); document.querySelectorAll('#days button').forEach(b => b.setAttribute('aria-pressed', b.dataset.d === k)); }

  function view(dt) {
    const v = glass.v, d = S.day, snap = !dt || still, e = snap ? 1 : 1 - Math.exp(-dt * 9), p = geo.plot, T = Math.min(S.T, d.tLast); if (S.follow) S.tR = T + fut() * S.spp; v.spp += (S.spp - v.spp) * e; v.tR += (S.tR - v.tR) * (S.follow && !S.jump ? (snap ? 1 : Math.min(1, e * 1.6)) : e); if (snap || Math.abs(v.tR - S.tR) > 86400) { v.tR = S.tR; v.spp = S.spp; }
    if (S.autoTf) { const s5 = 300 / v.spp; S.tf = s5 < .72 ? 60 : s5 < 3 ? 15 : 5; } S.bars = d.bars(S.T, S.tf);
    const s = S.tf * 60, a = v.tR - (p.x1 - p.x0) * v.spp; let lo = 1e9, hi = -1e9; for (const b of S.bars) if (b.t + s > a && b.t < v.tR) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); } if (lo > hi) { lo = d.lo; hi = d.hi; }
    const m = S.plan, r0 = Math.max(20, hi - lo); if (m && m.entry != null && S.T > a && 300 / v.spp < 60) for (const x of [m.entry, m.stop, m.target, m.px]) if (x != null && x > lo - r0 * .3 && x < hi + r0 * .3) { lo = Math.min(lo, x); hi = Math.max(hi, x); }
    const pad = (hi - lo) * .07 + 2, inset = S.read ? 0 : 0; lo -= pad; hi += pad + (hi - lo) * inset; if (S.lo == null || snap) { S.lo = lo; S.hi = hi; } else { S.lo += (lo - S.lo) * e * .7; S.hi += (hi - S.hi) * e * .7; if (Math.abs(lo - S.lo) + Math.abs(hi - S.hi) > .05 || Math.abs(v.spp - S.spp) > .02 || Math.abs(v.tR - S.tR) > v.spp * .3) S.dirty = true; } v.lo = S.lo; v.hi = S.hi;
  }

  function data() {
    const d = S.day, T = S.T, pl = d.plans(T); S.plans = pl; let i = pl.findIndex(m => m.id === S.pick); if (i < 0) { S.pick = null; i = 0; } S.plan = pl[i] || null; const f = d.fight(T, 3);
    return { day: d, T, tf: S.tf, closed: T >= d.tLast, sess: d.session(T), speed: d.speed(T), around: d.around(T), fight: f, range: d.range(T), plan: S.plan, nPlans: pl.length, pi: i, badge: 'Mock-up. Trading is off.', get f1() { return d.fight(T, 1); }, get f12() { return d.fight(T, 12); }, get fday() { return d.fight(T, 999); } };
  }
  function draw(now, dt) {
    const D = S.D = data(); view(dt); const d = S.day, T = S.T, px = d.price(T), e = still || !dt ? 1 : 1 - Math.exp(-dt * 6);
    const go = (k, to) => { S[k] += (to - S[k]) * e; if (Math.abs(S[k] - to) > .002) S.dirty = true; else S[k] = to; return S[k]; };
    D.nx = go('nx', D.speed.x); D.nr = go('nr', D.range.r / D.range.day); D.tilt = go('tilt', D.fight ? cl(D.fight.d / (D.fight.bought + D.fight.sold) * 2.5, -.16, .16) : 0);
    go('fz', S.focus ? 1 : 0); const pk = S.plan ? S.plan.id + S.plan.level : ''; if (pk !== S.pk) { S.pk = pk; S.grow = still || !dt ? 1 : 0; } go('pg', geo.short ? S.page : 0); go('grow', 1); go('inset', S.read ? 1 : 0); geo.plot.y0 = geo.y0 + S.inset * 36; const sw = d.known(T).filter(l => l.taken).reduce((a, l) => Math.max(a, l.taken), 0); D.ping = !still && sw && T - sw < 420 ? (T - sw) / 420 : null;
    if (px !== S.shown) { const calm = now - (S.rt || 0) > 420; S.rt = now; S.roll = S.shown != null && !still && calm ? { from: G.fmt(S.shown), t: now, dir: px > S.shown ? 1 : -1 } : null; S.shown = px; } if (S.roll) { S.roll.e = cl((now - S.roll.t) / 140, 0, 1); if (S.roll.e < 1) S.dirty = true; else S.roll = null; }
    c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H);
    glass.draw(c, d, T, { tf: S.tf, bars: S.bars, px, tn: Math.min(T, d.tLast), plan: S.plan, roll: S.roll, motion: !still, read: S.read, grow: S.grow });
    // the line on the dashboard's edge: what matters now
    const mt = d.matters(T), y = geo.msg, mid = W / 2; if (geo.wide) G.text(c, mt.join('  '), mid, y, { al: 'center', s: 16 }); else { c.font = G.font(14); const f0 = c.measureText(mt[0]).width > W - 26 ? 13 : 14; G.text(c, mt[0], mid, y, { al: 'center', s: f0, c: '#fff' }); G.text(c, mt[1], mid, y + 18, { al: 'center', s: 13, c: '#c2d2e4' }); } const say = mt.join(' ');
    // instruments
    const z = S.fz, pn = geo.panel; const inst = geo.base.map(b => { const f = b.id === (S.focus || S.was), t = f ? z : 0, L = (a, q) => a + (q - a) * t; return { ...b, x: L(b.x + (b.pg == null ? 0 : (b.pg - S.pg) * W), pn.x), y: L(b.y, pn.y), w: L(b.w, pn.x1 - pn.x), h: L(b.h, pn.y1 - pn.y), r: L(b.r, 18), a: f ? 1 : 1 - Math.min(1, z * 1.6), f, ga: b.sub ? (f ? Math.min(1, z * 3) : 0) : undefined }; }); geo.inst = inst;
    for (const b of inst) { if (b.a < .02 || b.x > W || b.x + b.w < 0) continue; const big = b.f && z > .55, al = b.f && z > 0 && z < 1 ? Math.abs(z - .55) / .45 : b.a; c.save(); G.zone(c, b.x, b.y, b.w, b.h, b.r); c.clip(); if (al < 1) { S.tmp = al; c.filter = 'none'; } if (al > .3 && b.id !== 'trio') { const k = (geo.wide || geo.short) && !big && /balance|range|clock/.test(b.id) ? cl(b.w / 126, 1, 1.6) : 0; if (k) { c.translate(b.x, b.y + b.h / 2 - 42 * k); c.scale(k, k); G.GAUGE[b.id](c, { x: 0, y: 0, w: b.w / k, h: 84 }, D, false); } else G.GAUGE[b.id](c, b, D, big); } if (b.id === 'trio') { c.fillStyle = 'rgba(150,185,220,.16)'; for (const q of ['range', 'clock']) c.fillRect(inst.find(o => o.id === q).x - 2, b.y + 12, 1, b.h - 24); } if (al < 1) { c.fillStyle = `rgba(4,7,11,${1 - al})`; c.fillRect(b.x, b.y, b.w, b.h); } c.restore(); }
    if (geo.short && z < .02) for (const i of [0, 1]) { c.fillStyle = Math.round(S.pg) === i ? '#fff' : 'rgba(170,190,215,.45)'; c.beginPath(); c.arc(W / 2 - 6 + i * 12, geo.base[0].y + geo.base[0].h + 11.5, 2.4, 0, 7); c.fill(); }
    light.draw(pic, geo); if (!light.ok) { c.globalCompositeOperation = 'destination-over'; c.fillStyle = '#06090e'; c.fillRect(0, 0, W, H); c.globalCompositeOperation = 'source-over'; }
    $('last').textContent = G.fmt(px); $('when').textContent = D.closed ? `${G.date(d.nyo)}. Recorded to ${G.clock(d.tLast)}` : `${G.date(d.nyo)}, ${G.clock(T)} ET`; document.querySelectorAll('#tfs button').forEach(b => b.setAttribute('aria-pressed', +b.dataset.tf === S.tf));
    if (say !== S.said && !S.play) { S.said = say; $('say').textContent = say; } scrub(d, T);
  }
  function scrub(d, T) {
    const cv = $('scrub'), x = cv.getContext('2d'), w = cv.width / dpr, m = d.min, a = d.t0, b = a + 82800, X = t => 6 + (t - a) / (b - a) * (w - 12), Y = p => 37 - (p - d.lo) / (d.hi - d.lo) * 26; x.setTransform(dpr, 0, 0, dpr, 0, 0); x.clearRect(0, 0, w, 46);
    x.fillStyle = 'rgba(150,185,220,.10)'; x.fillRect(X(d.nyo), 6, X(d.nyo + 23400) - X(d.nyo), 34); const path = (i0, i1, col, lw) => { x.beginPath(); for (let i = i0; i < i1; i += 6) x.lineTo(X(m[i].t), Y(m[i].c)); x.strokeStyle = col; x.lineWidth = lw; x.lineJoin = 'round'; x.stroke(); }; const n = Math.max(0, d.idx(T)); path(0, n, 'rgba(165,225,255,.95)', 1.6); path(Math.floor(n / 6) * 6, m.length, 'rgba(150,175,205,.4)', 1.2);
    const h = X(Math.min(T, b)); x.fillStyle = '#fff'; x.fillRect(h - 1, 5, 2, 36); x.beginPath(); x.roundRect(h - 5, 17, 10, 12, 3); x.fill(); cv.setAttribute('aria-valuenow', Math.round((T - a) / 60)); cv.setAttribute('aria-valuetext', G.clock(T));
  }

  // ------------------------------------------------------------------ time
  let last = 0, raf = 0, slow = 0, cnt = 0;
  function frame(now) {
    raf = 0; const dt = Math.min(.05, last ? (now - last) / 1000 : .016), gap = now - last; last = now;
    if (S.play) { let r = S.rate; if (S.story) { r = story(); } setT(S.T + dt * r); if (S.T >= S.day.tLast) { if (S.story) { S.autoTf = true; S.spp = 76500 / (geo.plot.x1 - geo.plot.x0 - fut()); } S.story = false; setPlay(false); } }
    if (S.dirty) { S.dirty = false; draw(now, dt); if (!still && gap < 300 && !Q.has('dpr')) { cnt++; if (gap > 24) slow++; if (cnt > 90) { if (slow > 45 && q > .6) { q = Math.max(.6, q - .2); layout(); } cnt = slow = 0; } } }
    if ((S.play || S.dirty) && !document.hidden) kick();
  }
  const kick = () => { if (!raf) raf = requestAnimationFrame(frame); }, touch = () => { S.dirty = true; if (!raf) last = 0; kick(); };
  const setPlay = p => { S.play = p; $('play').setAttribute('aria-label', p ? 'Pause' : 'Play'); $('play').innerHTML = p ? '<svg viewBox="0 0 18 18"><path d="M4 2h3.6v14H4zM10.4 2H14v14h-3.6z"/></svg>' : '<svg viewBox="0 0 18 18"><path d="M4 1.5v15l12-7.5z"/></svg>'; if (p) touch(); };
  /* the first run: the New York morning at one minute a second, then faster to the close; any finger ends it */
  const story = () => { const k = (S.T - S.day.nyo) / 60; return k < 55 ? 60 : k < 70 ? 60 + (k - 55) * 34 : 570; };
  const hand = () => { S.story = false; S.rate = 60; };
  document.addEventListener('visibilitychange', () => { if (!document.hidden) touch(); });

  // ------------------------------------------------------------------ fingers
  const F = new Map(); let g0 = null, hold = 0, moved = 0, tapT = 0, tapX = 0;
  const onGlass = (x, y) => y > 64 && y < geo.S[3] && x < W;
  function reader(x, y) {
    const d = S.day, p = geo.plot; x = cl(x, p.x0, p.x1 - 2); const t = glass.T(x), s = S.tf * 60; let b = S.bars[0]; for (const k of S.bars) if (k.t <= t) b = k; x = glass.X(b.t + s / 2); if (x > p.x1) return; const price = Math.round(glass.P(cl(y, glass.bend(p.y0 - 10, x), glass.bend(p.y1 + 4, x)), x) * 4) / 4; S.read = { x, px: price, b };
    const n = d.known(Math.min(S.T, d.tLast)).map(l => ({ l, d: l.px - price })).sort((a, k) => Math.abs(a.d) - Math.abs(k.d))[0], m = S.plan; const live = b.live ? ' (forming)' : '';
    let pw = 'No plan here.'; if (m && m.entry != null) { const L = m.side === 'long' ? 1 : -1; pw = m.target != null && (price - m.target) * L >= 0 ? 'Past the plan\'s goal.' : m.stop != null && (price - m.stop) * L <= 0 ? 'Past the plan\'s stop: the plan is wrong here.' : m.target != null && (price - m.entry) * L > 0 ? `Between the plan\'s entry and goal, ${G.pts(m.target - price)} points to go.` : m.stop != null ? `Between the plan\'s stop and entry, ${G.pts(price - m.stop)} points above the risk line.`.replace('above', L > 0 ? 'above' : 'under') : 'Near the plan\'s level.'; }
    $('read').innerHTML = `<h2>${G.clock(b.t)}${live}, line at ${G.fmt(price)}</h2><div class="g"><i>Open</i><b>${G.fmt(b.o)}</b><i>High</i><b>${G.fmt(b.h)}</b><i>Low</i><b>${G.fmt(b.l)}</b><i>Close</i><b>${G.fmt(Math.round(b.c * 4) / 4)}</b><i>Bought</i><b>${b.rec ? G.int(b.bought) : 'not recorded'}</b><i>Sold</i><b>${b.rec ? G.int(b.sold) : 'not recorded'}</b></div><p>${n ? `${G.pts(n.d)} points ${n.d > 0 ? 'under' : 'above'} ${G.low(n.l.name)}. ` : ''}${pw}</p>`; $('read').classList.add('on'); touch();
  }
  const unread = () => { S.read = null; $('read').classList.remove('on'); touch(); };
  pic.addEventListener('pointerdown', e => { pic.setPointerCapture(e.pointerId); F.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; $('days').classList.remove('on'); if (!onGlass(e.clientX, e.clientY)) { g0 = geo.short && !S.focus && e.clientY > geo.base[0].y && e.clientY < geo.base[0].y + geo.base[0].h ? { page: 1, x: e.clientX, y: e.clientY } : null; return; }
    if (F.size === 1) { g0 = { x: e.clientX, y: e.clientY, tR: glass.v.tR, spp: glass.v.spp }; clearTimeout(hold); hold = setTimeout(() => { if (F.size === 1 && moved < 9) { hand(); setPlay(false); g0.read = true; reader(e.clientX, e.clientY); } }, 260); }
    if (F.size === 2) { clearTimeout(hold); if (S.read) unread(); const [a, b] = [...F.values()]; const mx = (a[0] + b[0]) / 2; g0 = { pinch: Math.max(24, Math.hypot(a[0] - b[0], a[1] - b[1])), mx, tm: glass.T(mx), spp: glass.v.spp }; hand(); } });
  pic.addEventListener('pointermove', e => { if (!F.has(e.pointerId)) { return; } F.set(e.pointerId, [e.clientX, e.clientY]); if (!g0) return; if (g0.pinch && F.size >= 2) { const [a, b] = [...F.values()], z = Math.hypot(a[0] - b[0], a[1] - b[1]) / g0.pinch; zoomTo(g0.spp / z, (a[0] + b[0]) / 2, g0.tm); moved = 99; return; }
    if (g0.page) { const q = e.clientX - g0.x; moved = Math.max(moved, Math.abs(q)); if (Math.abs(q) > 32) { S.page = q < 0 ? 1 : 0; touch(); } return; } if (g0.pinch) return; moved = Math.max(moved, Math.hypot(e.clientX - g0.x, e.clientY - g0.y)); if (g0.read) return reader(e.clientX, e.clientY); if (moved > 9) { clearTimeout(hold); hand(); S.follow = false; S.tR = glass.v.tR = cl(g0.tR - (e.clientX - g0.x) * S.spp, S.day.t0 + 60 * S.spp, Math.min(S.T, S.day.tLast) + (geo.plot.x1 - geo.plot.x0) * .7 * S.spp); touch(); } });
  const up = e => { const n = F.size; F.delete(e.pointerId); clearTimeout(hold); if (S.read) { unread(); g0 = null; return; } if (n > 1) { g0 = null; return; } if (moved > 9) { g0 = null; return; } const x = e.clientX, y = e.clientY; if (e.type === 'pointercancel') return;
    if (onGlass(x, y)) { const now = e.timeStamp; if (now - tapT < 320 && Math.abs(x - tapX) < 40) { tapT = 0; hand(); if (S.follow && 300 / S.spp < 2) S.spp = 300 / (geo.wide ? 9 : 5.6); else if (S.follow) S.spp = (Math.min(S.T, S.day.tLast) - S.day.t0) / (geo.plot.x1 - geo.plot.x0 - fut()); S.follow = true; S.autoTf = true; touch(); } else { tapT = now; tapX = x; } g0 = null; return; }
    if (S.focus) { S.was = S.focus; if (S.focus === 'plan' && S.plans.length > 1 && x > W * .5) next(); else S.focus = null; touch(); return; } const b = [...geo.base].reverse().find(b => b.id !== 'trio' && (b.pg == null || !geo.short || b.pg === S.page) && x > b.x - 6 && x < b.x + b.w + 6 && y > b.y - 6 && y < b.y + b.h + 6); if (b) { S.focus = S.was = b.id; hand(); touch(); } };
  const near5 = () => { S.autoTf = true; S.spp = 300 / (geo.wide ? 9 : 5.6); };
  const next = () => { const i = S.plans.indexOf(S.plan); S.pick = S.plans[(i + 1) % S.plans.length].id; };
  pic.addEventListener('pointerup', up); pic.addEventListener('pointercancel', up);
  function zoomTo(spp, mx, tm) { const p = geo.plot, w = p.x1 - p.x0; spp = cl(spp, 300 / 150, 82800 / (w * .8)); S.autoTf = true; if (S.follow) { S.spp = glass.v.spp = spp; } else { S.spp = glass.v.spp = spp; S.tR = glass.v.tR = tm + (p.x1 - mx) * spp; } touch(); }
  pic.addEventListener('wheel', e => { e.preventDefault(); hand(); if (e.ctrlKey || Math.abs(e.deltaY) > Math.abs(e.deltaX)) zoomTo(glass.v.spp * Math.exp(e.deltaY * .0022), e.clientX, glass.T(e.clientX)); else { S.follow = false; S.tR = glass.v.tR += e.deltaX * S.spp; touch(); } }, { passive: false });
  $('play').onclick = () => { const was = S.story; hand(); if (S.play) return setPlay(false); if (S.T >= S.day.tLast) { setT(S.day.nyo); near5(); } S.follow = true; setPlay(true); };
  const sc = $('scrub'), sk = e => { const r = sc.getBoundingClientRect(); hand(); setPlay(false); S.follow = true; setT(S.day.t0 + cl((e.clientX - r.left - 6) / (r.width - 12), 0, 1) * 82800); touch(); }; sc.onpointerdown = e => { sc.setPointerCapture(e.pointerId); sk(e); sc.onpointermove = sk; }; sc.onpointerup = sc.onpointercancel = () => { sc.onpointermove = null; };
  sc.onkeydown = e => { const k = { ArrowRight: 300, ArrowLeft: -300, PageUp: 3600, PageDown: -3600 }[e.key]; if (k) { e.preventDefault(); hand(); setPlay(false); setT(S.T + k); touch(); } };
  document.querySelectorAll('#tfs button').forEach(b => { b.onclick = () => { const k = +b.dataset.tf; hand(); S.autoTf = false; S.tf = k; S.spp = k * 60 / (geo.wide ? 11 : k === 5 ? 5.6 : 6.4); S.follow = true; touch(); }; });
  $('days').innerHTML = order.map(k => `<button role="menuitemradio" data-d="${k}"><b>${G.date(get(k).nyo)}</b><span>${NOTE[k] || ''}</span></button>`).join(''); $('days').onclick = e => { const b = e.target.closest('button'); if (!b) return; hand(); near5(); open(b.dataset.d, get(b.dataset.d).nyo - 300); $('days').classList.remove('on'); setPlay(!still); touch(); }; $('dayb').onclick = () => { const o = $('days').classList.toggle('on'); $('dayb').setAttribute('aria-expanded', o); };

  // ------------------------------------------------------------------ states
  const at = (d, h, m, s = 0) => Date.parse(d + 'T00:00:00Z') / 1000 + h * 3600 + m * 60 + s;
  const STATE = { still: ['2026-12-23', 10, 17, 20], calm: ['2026-12-23', 12, 40], plan: ['2026-12-04', 10, 7, 30], on: ['2026-12-04', 10, 47], won: ['2026-12-04', 11, 44], lost: ['2026-12-21', 4, 45], sweep: ['2026-12-23', 10, 5, 40], wide: ['2026-12-23', 15, 15], close: ['2026-12-23', 10, 3], next: ['2026-12-23', 15, 15] };
  function set(s) { const z = STATE[s] || STATE.still; hand(); setPlay(false); S.focus = null; S.autoTf = true; S.spp = 300 / (geo.wide ? 9 : 5.6); open(z[0], at(...z)); if (s === 'wide') S.spp = 76500 / (geo.plot.x1 - geo.plot.x0 - fut()); if (s === 'close') S.spp = 300 / 92; if (G.GAUGE[Q.get('f')]) { S.focus = S.was = Q.get('f'); S.fz = 1; } glass.v.tR = 0; last = 0; draw(performance.now(), 0); touch(); }
  window.look = { set, setDay: (k, T) => { open(k, T); touch(); }, S, glass, geo: () => geo, day: () => S.day };
  addEventListener('resize', () => { layout(); touch(); });
  layout(); const s0 = Q.get('s'); const start = () => { S.dirty = true; if (s0 && s0 !== 'story') set(s0); else { set('still'); if (!still) { setT(S.day.nyo + 38 * 60); S.story = true; setPlay(true); } } window.look.ready = true; };
  start(); if (document.fonts) Promise.all([document.fonts.load('400 13px B612'), document.fonts.load('700 13px B612')]).then(() => touch(), () => {});
})(window.CP);
