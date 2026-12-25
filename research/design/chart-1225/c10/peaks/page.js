/* The mountain range, part 3: camera, fingers, words. */
(function (G) {
  'use strict';
  const $ = id => document.getElementById(id), Q = new URLSearchParams(location.search), clamp = G.clamp, mix = (a, b, f) => a + (b - a) * f, ease = x => x * x * (3 - 2 * x), lmix = (a, b, f) => Math.exp(mix(Math.log(a), Math.log(b), f));
  const PL = PLANNER.open(PEAKS_PLANS.doc, PEAKS_PLANS.state), DAYS = Object.keys(PEAKS_DATA), days = {}, STILL = Q.get('s') === 'still' || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const get = d => { if (!days[d]) { days[d] = new G.Day(PEAKS_DATA[d], PL); days[d].isLast = d === DAYS[0]; } return days[d]; };
  const gl = new G.GL($('gl')), ink = $('ink'), cx = ink.getContext('2d'), sc = $('scrub'), sx = sc.getContext('2d');
  const ICE = [.50, .86, 1], VIO = [.70, .52, 1], WHT = [.86, .94, 1], SLT = [.42, .56, .80];
  let W = 0, H = 0, dpr = 1, q = 1, day, D, S, plans, plan, T = 0, playing = false, dirty = true, hold = null, orbit = 0, wide = false, tour = 0;
  const v3 = { z: 1, dz: 1, dp: 0, dt: 0, yaw: -.21, pitch: .60, pc: 0, kp: 1 }, vf = { pc: 0, tc: 0, kp: 1, kt: 3, auto: true };
  let f = 0, fTo = 0, cam = {}, FUT = 14;
  const boost = () => clamp(225 / S.u, 1, 2), futOf = () => (roads(plan) ? 26 : 14) / mix(boost(), 1, ease(f));

  function size() {
    W = innerWidth; H = innerHeight; wide = W >= 900; dpr = Math.min(2, +Q.get('dpr') || devicePixelRatio || 1);
    const g = $('gl'); g.width = Math.round(W * dpr * q); g.height = Math.round(H * dpr * q); ink.width = W * dpr; ink.height = H * dpr; sc.width = sc.clientWidth * dpr; sc.height = 48 * dpr; dirty = true; drawScrub.key = null;
  }
  const area = () => wide ? { l: 24, r: W - 92, t: 128, b: H - 326 } : { l: 8, r: W - 74, t: 124, b: H - 322 };

  /* what the eye should hold: today's range so far, and the plan in front */
  function want() {
    let lo = S.lo, hi = S.hi; if (plan && plan.odds && plan.entry != null) { const a = Math.min(plan.entry, plan.stop, plan.target ?? plan.entry), b = Math.max(plan.entry, plan.stop, plan.target ?? plan.entry); if (a > lo - 160) lo = Math.min(lo, a); if (b < hi + 160) hi = Math.max(hi, b); }
    const m = Math.max(180, hi - lo); return { pc: mix((lo + hi) / 2, S.last, .25), span: m * 1.1, lo, hi };
  }
  let W3 = { pc: 0, span: 500 };
  function settle(k) { const w = want(); FUT = mix(FUT, futOf(), k); W3.pc = mix(W3.pc, w.pc, k); W3.span = mix(W3.span, w.span, k); if (vf.auto) fitFlat(k); }
  function fitFlat(k) {
    const A = area(), n = wide ? 190 : 78, i = Math.max(0, Math.floor(S.u - n)); let lo = 1e9, hi = -1e9; for (const b of S.bars.slice(i)) if (b) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); }
    if (plan && plan.odds && plan.entry != null) for (const x of [plan.stop, plan.target]) if (x != null && x > lo - 150 && x < hi + 150) { lo = Math.min(lo, x); hi = Math.max(hi, x); }
    const m = Math.max(60, hi - lo) * 1.12, kt = (A.r - A.l) / (n + 24), kp = (A.b - A.t - 62) / m;
    vf.pc = mix(vf.pc, (lo + hi) / 2, k); vf.kp = lmix(vf.kp, kp, k); vf.kt = lmix(vf.kt, kt, k); vf.tc = mix(vf.tc, S.u + 24 - (A.r - A.l) / 2 / kt, k);
  }
  function camera() {
    const e = ease(f), A = area(), z = v3.z, kp = (wide ? Math.min(900, W * .56) : W * .76) / W3.span * z, kt = (wide ? 4.8 : 3.9) * z * boost(), c = cam;
    c.W = W; c.H = H; const yaw = v3.yaw + orbit, D0 = wide ? 1150 : 860;
    const near = ease(clamp((z - 1) / 1.2, 0, 1)), a = { pc: mix(W3.pc, S.last, near * .8) + v3.dp, tc: S.u + v3.dt, kp, kt, yaw, pitch: v3.pitch, D: D0, x: W * .5, y: wide ? H * .70 : H * .578 };
    const o = G.cam({ ...a, x: 0 }), n0 = G.to(o, a.pc, S.u, 0)[0], n1 = G.to(o, a.pc, Math.max(0, S.u - 190), 0)[0]; a.x = W * (wide ? .56 : .455) - (n0 * .8 + n1 * .2) * (1 - clamp((z - 1) / 2, 0, 1)); 
    c.pc = mix(a.pc, vf.pc, e); c.tc = mix(a.tc, vf.tc, e); c.kp = lmix(a.kp, vf.kp, e); c.kt = lmix(a.kt, vf.kt, e); c.yaw = mix(a.yaw, Math.PI / 2, e); c.pitch = mix(a.pitch, Math.PI / 2, e); c.D = a.D; c.x = mix(a.x, (A.l + A.r) / 2, e); c.y = mix(a.y, (A.t + A.b - 62) / 2, e);
    c.hs = (wide ? 250 : 215) * Math.pow(z, .7) * (1 - e); return G.cam(c);
  }

  /* ---------- the things that stand on the land ---------- */
  const tri = [], cut = [], lines = [], over = [];
  const L = (to, a, b, ca, cb, w, per) => to.push(a[0], a[1], a[2], a[3], b[0], b[1], b[2], b[3], ca[0], ca[1], ca[2], ca[3], cb[0], cb[1], cb[2], cb[3], w, per ? 1 : 0, per === 2 ? 0 : 1);
  const C4 = (c, a) => [c[0], c[1], c[2], a];
  const quad = (to, a, b, c, d, ca, cb) => { const P = (p, k) => to.push(p[0], p[1], p[2], p[3], k[0], k[1], k[2], k[3]); P(a, ca); P(b, ca); P(c, cb); P(b, ca); P(d, cb); P(c, cb); };   // a b = bottom, c d = top
  const alive = m => m && (m.state === 'waiting' || m.state === 'close' || m.state === 'on');
  const roads = m => m && m.odds && m.odds.ok && alive(m) && m.entry != null && m.stop != null && m.target != null;
  function build() {
    tri.length = cut.length = lines.length = over.length = 0; const e = ease(f), k3 = 1 - e, u = S.u, st = G.STEP, U = t => (t - D.t0) / st, bars = S.bars, w = W3, far = 0;
    const pr = D.profile(S.row), pL = w.pc - w.span * .56, step = G.step, F = FUT;
    // the cut face: the land's cross-section at now
    if (k3 > .01) { const r = S.row * D.cols; for (let k = 0; k < D.cols - 1; k++) { const a = D.tex[(r + k) * 4], b = D.tex[(r + k + 1) * 4]; if (a < .004 && b < .004) continue; const t = D.tex[(r + k) * 4 + 1], c = t > .06 ? [.34, .70, 1] : t < -.06 ? VIO : SLT, p = D.p0 + k * 2 + 1, C = C4(c, 1); quad(cut, [p, u, 0, 0], [p + 2, u, 0, 0], [p, u, 0, 1], [p + 2, u, 0, 1], C, C); } }
    // the skyline: the day's volume at every price. From above it folds down at the left edge
    const left = e > 0 ? mix(far, vf.tc + (area().l - (area().l + area().r) / 2) / vf.kt, e) : far, hh = (wide ? 120 : 92) * k3, len = (wide ? 150 : 74) / vf.kt * e; let prev = null;
    for (let k = 0; k < pr.v.length; k++) { const p = D.p0 + k * 4, y = pr.v[k] / pr.max; if (y < .004) { prev = null; continue; } const inn = p >= pr.lo && p < pr.hi, top = Math.abs(p + 2 - pr.top) < 1, c = top ? WHT : inn ? [.40, .66, .95] : [.30, .36, .60], al = (top ? .75 : inn ? .34 : .17) * mix(1, .8, e), a = [p, left, 0, 0], b = [p + 3.6, left, 0, 0];
      quad(tri, a, b, [p, left + y * len, y * hh, 0], [p + 3.6, left + y * len, y * hh, 0], C4(c, al * .35), C4(c, al)); const q0 = [p + 2, left + y * len, y * hh, 0]; if (prev && k3 > .3) L(lines, prev, q0, C4(c, .7 * k3), C4(c, .7 * k3), 1, 0); prev = q0; }
    // each bar's contracts as posts along the left edge, bought over sold where it was recorded
    if (k3 > .05) { const P = pL; for (const b of bars) if (b) { const y = Math.pow(b.v / 90000, .7) * 74 * v3.z * k3, t = b.i + .5, s = b.rec ? b.sold / (b.bought + b.sold) : 0, a = .62 * k3; if (b.rec) { L(lines, [P, t, 0, 0], [P, t, y * s, 0], C4(VIO, a), C4(VIO, a), 1.6, 2); L(lines, [P, t, y * s, 0], [P, t, y, 0], C4(ICE, a), C4(ICE, a), 1.6, 2); } else L(lines, [P, t, 0, 0], [P, t, y, 0], C4(SLT, a * .4), C4(SLT, a), 1.6, 2); } }
    // levels: blades of glass through the land. Swept = the glass ends there
    const hot = plan && plan.px; S.show = [];
    for (const l of S.levels) {
      if (l.past && Math.abs(l.px - S.last) > w.span * .6) continue; if (e < .5 && (l.px < w.pc - w.span * .54 || l.px > w.pc + w.span * .54)) continue; const isP = l.px === hot && alive(plan), a = Math.max(far, U(l.from)), z = l.taken ? U(l.taken) : u, soft = l.id === 'open' || l.id === 'pdc' || l.past, c = isP ? WHT : soft ? SLT : [.55, .74, 1], up = (isP ? 30 : 15) * k3 * v3.z, al = isP ? 1 : soft ? .45 : .72;
      S.show.push({ ...l, a, z, isP });
      if (k3 > .02) { const n = Math.max(1, Math.ceil((z - a) / 2)); for (let i = 0; i < n; i++) { const t0 = mix(a, z, i / n), t1 = mix(a, z, (i + 1) / n), g0 = mix(.45, 1, i / n), g1 = mix(.45, 1, (i + 1) / n); if (!soft) quad(tri, [l.px, t0, 0, 1], [l.px, t1, 0, 1], [l.px, t0, up, 1], [l.px, t1, up, 1], C4(c, .26 * al * g0), C4(c, .10 * al * g1)); L(lines, [l.px, t0, soft ? 1.5 : up, 1], [l.px, t1, soft ? 1.5 : up, 1], C4(c, al * g0 * .8 * k3), C4(c, al * g1 * .8 * k3), isP ? 1.4 : .9, 0); } }
      if (e > .02) L(lines, [l.px, a, 0, 0], [l.px, z, 0, 0], C4(c, al * .62 * e), C4(c, al * .62 * e), isP ? 1.3 : .8, 0);
      if (l.taken) { L(lines, [l.px, z, 0, 1], [l.px, z, up * 2.2 + 3 * k3, 1], C4(WHT, .9 * k3), C4(WHT, 0), 1.4, 0); L(lines, [l.px, z, 1, 1], [l.px, u, 1, 1], C4(c, .20), C4(c, .10), .6, 0); const age = u - z; if (age < 5) { const g = 1 - age / 5; L(over, [l.px, Math.max(a, z - 7), up, 1], [l.px, z, up, 1], C4(WHT, 0), C4(WHT, g), 2, 0); } }
      else L(lines, [l.px, u, 0, 0], [l.px, u + F, 0, 0], C4(c, al * .6), C4(c, isP ? .5 : .1), isP ? 1.3 : .8, 0);
    }
    // the route price flew
    if (k3 > .02) { let p0 = null; for (const b of bars) { if (!b) continue; const t = Math.min(b.i + 1, u), p1 = [b.c, t, 7 * k3 * v3.z, 1]; if (p0) { const g = Math.exp(-(u - t) / 34), c = b.c >= p0[0] ? ICE : VIO; L(lines, p0, p1, C4(c, (.09 + .7 * g) * k3), C4(c, (.09 + .7 * g) * k3), .8 + .9 * g, 0); } p0 = p1; } }
    // the open floor in front: what has not happened yet
    const A = w.pc - w.span * .54, B = w.pc + w.span * .54, st0 = Math.ceil(A / step) * step; if (k3 > .02) for (let p = st0; p <= B; p += step) L(lines, [p, u, 0, 0], [p, u + F, 0, 0], C4(SLT, .24 * k3), C4(SLT, .10 * k3), .7, 0);
    if (k3 > .02) for (let i = Math.ceil(u / 12) * 12; i <= u + F; i += 12) L(lines, [A, i, 0, 0], [B, i, 0, 0], C4(SLT, .14 * k3), C4(SLT, .14 * k3), .6, 0);
    if (k3 > .02) L(lines, [A, u, 0, 0], [B, u, 0, 0], C4(WHT, .34 * k3), C4(WHT, .34 * k3), .8, 0);
    if (roads(plan) && !G.nums) {
      const m = plan, s = m.side === 'long' ? 1 : -1, t0 = u + 2, t1 = u + F, yw = 22 * k3 * v3.z, box = (p, c, al) => { quad(tri, [m.entry, t0, 0, 0], [p, t0, 0, 0], [m.entry, t1, 0, 0], [p, t1, 0, 0], C4(c, al * .5), C4(c, al)); if (k3 > .02) { quad(tri, [p, t0, 0, 0], [p, t1, 0, 0], [p, t0, yw, 0], [p, t1, yw, 0], C4(c, .5), C4(c, .06)); quad(tri, [m.entry, t1, 0, 0], [p, t1, 0, 0], [m.entry, t1, yw * .5, 0], [p, t1, yw * .5, 0], C4(c, .22), C4(c, 0)); L(lines, [p, t0, yw, 0], [p, t1, yw, 0], C4(c, .5 * k3), C4(c, .9 * k3), 1, 0); } L(lines, [p, t0, 0, 0], [p, t1, 0, 0], C4(c, .7), C4(c, 1), 1.5, 0); };
      box(m.target, ICE, .17); box(m.stop, VIO, .22);
      for (let i = 1; i < 9; i++) { const g = i / 9; L(lines, [mix(m.entry, m.stop, g), t0, 0, 0], [mix(m.entry, m.stop, g), t1, 0, 0], C4(VIO, .10), C4(VIO, .26), .7, 0); }        // ribs: the risk side also differs in shape
      L(lines, [m.entry, t0, 0, 0], [m.entry, t1, 0, 0], C4(WHT, .8), C4(WHT, .9), 1.2, 0);
      const pw = m.odds.won / m.odds.n, on = m.state === 'on', te = on ? u + 1 : u + F * .42, dip = on ? S.last : m.px - s * Math.abs(m.entry - m.stop) * .55, near = u + F * .24;
      const base = []; const been = /swept|signal|touch/.test(m.code); if (!on) for (let i = 0; i <= 18; i++) { const g = i / 18; base.push(been ? [mix(S.last, m.entry, ease(g)), mix(u, te, g)] : g < .6 ? [mix(S.last, dip, ease(g / .6)), mix(u, near, g / .6)] : [mix(dip, m.entry, ease((g - .6) / .4)), mix(near, te, (g - .6) / .4)]); }
      const run = (pts, c, w, a0, a1) => { for (let i = 1; i < pts.length; i++) { if (i % 3 === 0) continue; const g = i / pts.length; L(over, [pts[i - 1][0], pts[i - 1][1], 1.5 * k3, 0], [pts[i][0], pts[i][1], 1.5 * k3, 0], C4(c, mix(a0, a1, g)), C4(c, mix(a0, a1, g)), w, 0); } };
      const go = (to, tz) => { const r = []; for (let i = 0; i <= 27; i++) { const g = i / 27; r.push([mix(on ? S.last : m.entry, to, g * g * (3 - 2 * g) * .7 + g * .3), mix(te, tz, g)]); } return r; };
      if (base.length) run(base, WHT, 1.6, .75, .75); run(go(m.target, u + F - 1.5), ICE, 1.5 + 8 * pw, .55 + .4 * pw, .6 + .4 * pw); run(go(m.stop, u + F - 1.5), VIO, 1.5 + 8 * (1 - pw), .55 + .4 * (1 - pw), .6 + .4 * (1 - pw));
      S.entryAt = [m.entry, te];
    }
    // a trade that ran: its own box in time, with a post where it began and where it ended
    if (plan && !plan.next && plan.tOn && plan.entry != null) {
      const m = plan, a = U(m.tOn) - 0, z = m.tEnd ? U(m.tEnd) : u, won = m.usd > 0, bx = (p, c, al) => { if (p == null) return; quad(tri, [m.entry, a, 0, 0], [p, a, 0, 0], [m.entry, z, 0, 0], [p, z, 0, 0], C4(c, al * e), C4(c, al * e)); L(lines, [p, a, 0, 0], [p, z, 0, 0], C4(c, .8 * e), C4(c, .8 * e), 1.2, 0); };
      if (e > .02 && z > a) { bx(m.target, ICE, .13); bx(m.stop, VIO, .16); L(lines, [m.entry, a, 0, 0], [m.entry, z, 0, 0], C4(WHT, .9 * e), C4(WHT, .9 * e), 1.2, 0); }
      const post = (p, t, c) => { L(over, [p, t, 0, 1], [p, t, 34 * k3 * v3.z, 1], C4(c, .95 * k3), C4(c, .95 * k3), 1.6, 0); };
      if (k3 > .02) { post(m.entry, a, WHT); if (m.x != null) post(m.x, z, won ? ICE : VIO); }
      S.ran = { a, z, won, m };
    }
    for (const n of D.news) { const t = U(n[0]); if (t <= u && k3 > .02) L(lines, [A, t, 2, 1], [B, t, 2, 1], C4(WHT, .30), C4(WHT, .30), .8, 2); }
    if (k3 > .02) for (const [nm, x, z] of G.SESS) { const a = (x + 6) * 12, z1 = Math.min((z + 6) * 12, u), c = nm === 'New York' ? ICE : nm === 'London' ? VIO : [.45, .58, .85]; if (z1 > a) { L(lines, [w.pc + w.span * .545, a, 0, 0], [w.pc + w.span * .545, z1, 0, 0], C4(c, .9 * k3), C4(c, .9 * k3), 2.2, 2); } }
  }

  /* ---------- words on the glass ---------- */
  const FONT = '-apple-system,BlinkMacSystemFont,"SF Pro Text",Inter,"Segoe UI",Roboto,sans-serif'; let used = [];
  function txt(s, x, y, o = {}) {
    cx.font = `${o.w || 560} ${o.s || 13}px ${FONT}`; const w = cx.measureText(s).width, al = o.al || 'center', l = al === 'center' ? x - w / 2 : al === 'right' ? x - w : x, b = [l - 4, y - 9, l + w + 4, y + 9];
    if (!o.force) { if (b[0] < 2 || b[2] > W - 2) { if (!o.keep) return false; const dx = b[0] < 2 ? 2 - b[0] : W - 2 - b[2]; b[0] += dx; b[2] += dx; } for (const r of used) if (b[0] < r[2] && b[2] > r[0] && b[1] < r[3] && b[3] > r[1]) return false; } used.push(b);
    if (o.pill) { cx.globalAlpha = o.a ?? 1; cx.fillStyle = o.pill; cx.beginPath(); cx.roundRect(b[0] - 3, b[1] - 1, b[2] - b[0] + 6, 20, 7); cx.fill(); } else if (o.back) { cx.globalAlpha = (o.a ?? 1) * o.back; cx.fillStyle = '#000'; cx.beginPath(); cx.roundRect(b[0], b[1], b[2] - b[0], 18, 6); cx.fill(); }
    cx.globalAlpha = o.a ?? 1; cx.fillStyle = o.c || '#c3d2ea'; cx.textAlign = 'left'; cx.textBaseline = 'middle'; cx.fillText(s, b[0] + 4, y + .5); cx.globalAlpha = 1; return true;
  }
  const to = (p, t, y = 0) => G.to(cam, p, t, y), money = v => '$' + G.int(v), pts = v => G.px(Math.round(v * 4) / 4) + ' points';
  function words() {
    cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.clearRect(0, 0, W, H); used = []; const e = f, c = cam;
    if (e < .35) words3(1 - e / .35); else if (e > .65) wordsF((e - .65) / .35);
  }
  function words3(a) {
    const cardT = $('card').getBoundingClientRect().top, sh = (y0, y1, a0, a1) => { const g = cx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, `rgba(0,0,0,${a0})`); g.addColorStop(1, `rgba(0,0,0,${a1})`); cx.fillStyle = g; cx.globalAlpha = a; cx.fillRect(0, y0, wide ? 560 : W, y1 - y0); cx.globalAlpha = 1; };
    sh(0, 150, .85, 0); sh(cardT - 40, cardT, 0, .93); sh(cardT, H, .93, 1);
    const u = S.u, w = W3, lo = w.pc - w.span * .52, hi = w.pc + w.span * .52, F = FUT; used.push([0, 0, W, wide ? 112 : 118]);
    const bot = wide ? H - 92 : cardT - 4;
    // the light: the price, on a tag over the ridge
    const y0 = D.height(S.last, u) * cam.hs, P = to(S.last, u, y0); 
    // front ruler
    const m = plan, R = roads(m), yR = to(w.pc, u + F)[1]; 
    if (R) { const g = to((m.entry + m.target) / 2, u + F), r = to((m.entry + m.stop) / 2, u + F), lg = to(m.target, u + F), ls = to(m.stop, u + F), left = m.target < m.stop;
      const yy = Math.min(bot - 30, Math.max(lg[1], ls[1]) + 14), o1 = { a, w: 660, keep: 1, s: 14, back: .6 }, o2 = { a, keep: 1, back: .6 }; let xg = clamp(lg[0], 80, W - 80), xs = clamp(ls[0], 80, W - 80); if (Math.abs(xg - xs) < 150) { const c = clamp((xg + xs) / 2, 154, W - 154), k = xg < xs ? -1 : 1; xg = c + k * 77; xs = c - k * 77; }
      txt(`Goal +${money(m.win)}`, xg, yy, { ...o1, c: '#a9e8ff' }); txt(`${pts(Math.abs(m.target - m.entry))}, won ${m.odds.won}`, xg, yy + 18, { ...o2, c: '#a9cfe8' }); txt(`Risk -${money(m.risk)}`, xs, yy, { ...o1, c: '#d3bcff' }); txt(`${pts(Math.abs(m.entry - m.stop))}, lost ${m.odds.n - m.odds.won}`, xs, yy + 18, { ...o2, c: '#bfb0e6' }); }
    if (R) { for (let p = Math.ceil(lo / G.step) * G.step; p <= hi; p += G.step) { const s = to(p, u), inz = p > Math.min(m.target, m.stop) - G.step * .3 && p < Math.max(m.target, m.stop) + G.step * .3; if (!inz) txt(G.px(p), s[0] + (p < m.entry ? -6 : 6), s[1] + 13, { a: a * .85, c: '#93a7c6' }); } const q = [[m.target, u], [m.stop, u], [m.target, u + F], [m.stop, u + F]].map(z => to(z[0], z[1])); used.push([Math.min(...q.map(z => z[0])), Math.min(...q.map(z => z[1])) - 6, Math.max(...q.map(z => z[0])), Math.max(...q.map(z => z[1]))]); }
    const yb = y => Math.min(y, bot - 12);
    txt(G.px(S.last, 2), P[0], P[1] - 26, { a, w: 700, s: 15, c: '#02121c', pill: '#dff5ff', keep: 1, force: 0 }); used.push([P[0] - 14, P[1] - 14, P[0] + 14, P[1] + 14]);
    if (S.ran && S.ran.m.x != null) { const r = S.ran, m = r.m, yy = (p, t) => D.height(p, t) * cam.hs + 34 * v3.z, q = to(m.x, r.z, yy(m.x, r.z)), o = to(m.entry, r.a, yy(m.entry, r.a)); txt(`${m.usd >= 0 ? '+' : '-'}${money(Math.abs(m.usd))}`, q[0], q[1] - 12, { a, w: 700, s: 14, c: r.won ? '#02121c' : '#160728', pill: r.won ? '#9fe4ff' : '#c9b0ff' }); txt(m.side === 'long' ? 'Bought' : 'Sold', o[0], o[1] - 12, { a, c: '#fff', w: 620, back: .6 }); }
    const pr = S.pr, t = to(pr.top, 0, (wide ? 120 : 92)); txt('Most traded ' + G.px(pr.top), t[0], t[1] - 13, { a, c: '#e4f1ff', w: 620, keep: 1 });
    // levels: the nearest two and the plan's own say their name, the rest wait
    const n = D.near(S.last, { levels: S.levels.filter(l => !l.taken && !l.past) }), key = S.show.filter(l => l.isP || l === l && ((n.up && l.id === n.up.id) || (n.dn && l.id === n.dn.id)));
    for (const l of key) { const z = to(l.px, u + F * .32, 0); let ok = false; for (const dy of [14, 32, 50]) { if (ok) break; ok = txt(`${G.cap(l.name)} ${G.px(l.px)}`, z[0], yb(z[1] + dy), { a, c: l.isP ? '#fff' : '#b9cbe6', w: l.isP ? 660 : 540, keep: 1, back: .55 }); } }
    // hours on the right edge
    for (const z of D.news) { const nm = NEWS(z[1]), t = (z[0] - D.t0) / 300; if (nm && t < u) { const s = to(w.pc + w.span * .55, t); txt(nm, W - 6, s[1], { a, al: 'right', c: '#fff', w: 620, back: .6 }); } }
    const pe = w.pc + w.span * .55; for (const [nm, x, z] of G.SESS) { const q0 = (x + 6) * 12, q1 = (z + 6) * 12; if (q0 > u) continue; const s = to(pe, Math.min((q0 + q1) / 2, (q0 + u) / 2)); txt(nm, s[0] + 6, s[1], { a: a * .95, al: 'left', c: '#d9e6fa', w: 640 }) || s[0] < W + 24 && txt(nm, W - 6, s[1], { a, al: 'right', c: '#d9e6fa', w: 640 }); }
    for (let i = 0; i <= u; i += 12) { const s = to(pe, i), h = (i / 12 + 18) % 24; if (s[1] < 118) continue; txt(`${h % 12 || 12} ${h < 12 ? 'AM' : 'PM'}`, s[0] + 6, s[1], { a: a * .8, al: 'left', c: '#8fa3c2' }); }
    for (let p = Math.ceil(lo / G.step) * G.step; p <= hi; p += G.step) { const s = to(p, u + F); if (R) break; txt(G.px(p), s[0], yb(s[1] + 12), { a: a * .85, c: '#93a7c6' }); }
  }
  function wordsF(a) {
    const A = area(), y = p => to(p, S.u)[1], x = t => to(S.last, t)[0], base = A.b, gs = G.gs, B = S.grp, hw = c => c; cx.globalAlpha = a;
    const xl = A.l - 8, xr = A.r; // frame: the axis column and the strip stay clean
    cx.fillStyle = '#000'; cx.fillRect(xr, A.t - 20, W - xr, H); cx.fillRect(0, base - 52, W, H - base + 52); if (!wide) cx.fillRect(0, 0, W, A.t - 10); 
    // contracts per bar: bought over sold where recorded
    const vis = B.filter(b => b && x(b.i + gs) > xl && x(b.i) < xr); const mx = Math.max(...vis.map(b => b.v), 1); cx.save(); cx.beginPath(); cx.rect(0, base - 52, xr, 60); cx.clip();
    for (const b of vis) { const x0 = x(b.i) + cam.kt * gs * .14, w = Math.max(1, cam.kt * gs * .72), h = 40 * b.v / mx, s = b.rec ? b.sold / (b.bought + b.sold) : 0; if (b.rec) { cx.fillStyle = '#9b78f0'; cx.fillRect(x0, base - h * s, w, h * s); cx.fillStyle = '#7fd6f8'; cx.fillRect(x0, base - h, w, h * (1 - s) - .6); if (Math.abs(b.d) / (b.bought + b.sold) > .03) { cx.fillStyle = b.d > 0 ? '#dff6ff' : '#e3d6ff'; cx.fillRect(x0, b.d > 0 ? base - h - 3 : base + 2, w, 1.6); } } else { cx.fillStyle = '#50658a'; cx.fillRect(x0, base - h, w, h); } } cx.restore(); cx.globalAlpha = 1;
    // price scale
    const n = D.near(S.last, S); txt(G.px(S.last, 2), W - 10, clamp(y(S.last), A.t, base - 60), { al: 'right', a, w: 700, c: '#02121c', pill: '#dff5ff', force: 1 }); const yy = y(S.last); cx.globalAlpha = .5 * a; cx.strokeStyle = '#dff5ff'; cx.setLineDash([2, 4]); cx.beginPath(); cx.moveTo(x(S.u), yy); cx.lineTo(xr, yy); cx.stroke(); cx.setLineDash([]); cx.globalAlpha = 1;
    const R = roads(plan) && !G.nums, m = plan; if (R) for (const [p, c, k] of [[m.target, '#a9e8ff', 'rgba(24,74,98,.95)'], [m.entry, '#fff', 'rgba(52,64,86,.95)'], [m.stop, '#dccbff', 'rgba(62,38,112,.95)']]) if (y(p) > A.t && y(p) < base - 56) txt(G.px(p, 0), W - 10, y(p), { al: 'right', a, w: 640, c, pill: k });
    for (let p = Math.ceil((vf.pc - 9e2) / G.step) * G.step; p < vf.pc + 9e2; p += G.step) if (y(p) > A.t && y(p) < base - 58) txt(G.px(p, 0), W - 10, y(p), { al: 'right', a, c: '#9fb2cf' });
    if (S.ran && S.ran.m.x != null) { const r = S.ran, m = r.m, X = x(r.z) + 6; for (const yy of [y(m.x), y(m.x) - 22, y(m.x) + 22]) if (txt(`${m.usd >= 0 ? '+' : '-'}${money(Math.abs(m.usd))}`, X + 6, yy, { al: 'left', a, w: 700, s: 14, c: r.won ? '#02121c' : '#160728', pill: r.won ? '#9fe4ff' : '#c9b0ff' })) break; }
    // the numbers inside each bar: sold at the left, bought at the right
    if (G.nums) { const g = G.nums; cx.save(); cx.beginPath(); cx.rect(0, A.t - 8, xr, base - 50 - A.t); cx.clip(); cx.font = `600 13px ${FONT}`; cx.textBaseline = 'middle';
      for (const b of vis) { if (!b.rec) continue; const M = new Map(); for (let i = b.i; i < b.i + gs; i++) { const q = S.bars[i]; if (q && q.cells) for (const z of q.cells) { const k = Math.floor(z[0] / g) * g, o = M.get(k) || [0, 0]; o[0] += z[1]; o[1] += z[2]; M.set(k, o); } } const x0 = x(b.i) + cam.kt * gs * .13, w = cam.kt * gs * .85, mid = x0 + w / 2, big = Math.max(...[...M.values()].map(o => o[0] + o[1])); for (const [k, o] of M) { const yy = y(k + g / 2); if (yy < A.t - 10 || yy > base) continue; const r = (o[0] + o[1]) / big, h = g * cam.kp - 1; cx.globalAlpha = a * (.10 + .42 * r); cx.fillStyle = o[0] >= o[1] ? '#2d86b0' : '#5f3fb4'; cx.fillRect(x0, yy - h / 2, w, h); cx.globalAlpha = a; cx.textAlign = 'right'; cx.fillStyle = o[1] > o[0] * 1.5 ? '#fff' : '#d0beff'; cx.fillText(G.int(o[1]), mid - 5, yy); cx.textAlign = 'left'; cx.fillStyle = o[0] > o[1] * 1.5 ? '#fff' : '#a8e6ff'; cx.fillText(G.int(o[0]), mid + 5, yy); if (o[0] + o[1] === big) { cx.strokeStyle = '#e8f6ff'; cx.lineWidth = 1.2; cx.strokeRect(x0 + .5, yy - h / 2, w - 1, h); } } } cx.restore(); cx.globalAlpha = 1; for (const b of vis) if (b.rec) used.push([x(b.i), y(b.h), x(b.i + gs), y(b.l)]); }
    const hit = (x0, x1, yy) => { for (const b of B) { if (!b) continue; const q0 = x(b.i), q1 = x(b.i + gs); if (q1 > x0 && q0 < x1 && y(b.h) - 3 < yy + 9 && y(b.l) + 3 > yy - 9) return true; } return false; };
    // hours, sessions, news under the strip
    const every = [1, 2, 3, 6, 12, 24, 48].find(k => k * cam.kt > 62) || 72; for (let i = Math.ceil((vf.tc - 400 / cam.kt - 20) / every) * every; i < S.u + 60; i += every) { const X = x(i); if (X < 24 || X > xr - 24 || i < 0) continue; txt(every >= 12 ? G.clock(D.t0 + i * 300).replace(':00', '') : G.clock(D.t0 + i * 300, false), X, base + 14, { a, c: '#9fb2cf' }); }
    for (const [nm, s0, s1] of G.SESS) { const p = Math.max(x((s0 + 6) * 12), 4), q0 = Math.min(x((s1 + 6) * 12), xr); if (q0 - p < 6) continue; cx.globalAlpha = a * .8; cx.fillStyle = nm === 'New York' ? '#8fdcff' : nm === 'London' ? '#a98cf0' : '#5d79a8'; cx.fillRect(p, base + 27, q0 - p, 2); cx.globalAlpha = 1; txt(nm, clamp((p + q0) / 2, 40, xr - 40), base + 39, { a, c: '#d3e0f5', w: 620 }); }
    for (const z of D.news) { const X = x((z[0] - D.t0) / 300); if (X < 10 || X > xr || z[0] > S.T) continue; cx.globalAlpha = a; cx.fillStyle = '#fff'; cx.beginPath(); cx.arc(X, base + 28, 3.5, 0, 7); cx.fill(); cx.globalAlpha = .25 * a; cx.fillRect(X - .5, A.t, 1, base - A.t); cx.globalAlpha = 1; if (NEWS(z[1])) { cx.font = `600 13px ${FONT}`; const w = cx.measureText(NEWS(z[1])).width; for (const yy of [A.t + 8, base - 66]) if (!hit(X + 2, X + w + 14, yy) && txt(NEWS(z[1]), X + 6, yy, { al: 'left', a, c: '#fff', w: 600, back: .5 })) break; } }
    // names of the levels: only where no candle is
    if (R) { const X = x(S.u + 3), o = { al: 'left', a, w: 640, back: .5, keep: 1 }; const s = m.side === 'long' ? 1 : -1; txt(`Goal +${money(m.win)}`, X, y(m.target) - 11 * s, { ...o, c: '#a9e8ff' }); txt(`Risk -${money(m.risk)}`, X, y(m.stop) + 11 * s, { ...o, c: '#d3bcff' }); }
    if (R) used.push([x(S.u + 1), Math.min(y(m.target), y(m.stop)) , xr, Math.max(y(m.target), y(m.stop))]);
    const seen = new Set(), pr = S.pr, vw = S.vwap, L = [...S.show.map(l => ({ s: `${G.cap(l.name)}${l.taken ? ', swept ' + G.clock(l.taken, false) : ''}`, p: l.px, isP: l.isP, from: x(l.a), near: Math.abs(l.px - S.last) })), { s: 'Most traded price', p: pr.top, near: 30 }, { s: 'Fair price of the day', p: vw, near: 20, vw: 1 }, { s: 'Value area, top', p: pr.hi, near: 900 }, { s: 'Value area, bottom', p: pr.lo, near: 900 }].sort((a, b) => (b.isP ? 1 : 0) - (a.isP ? 1 : 0) || a.near - b.near);
    for (const l of L) { const yy = y(l.p); if (yy < A.t + 4 || yy > base - 62 || seen.has(l.p)) continue; cx.font = `560 13px ${FONT}`; const w = cx.measureText(l.s).width; let done = false; for (const dy of [-10, 10]) { for (const X of l.vw ? [xr - w - 10] : [10, 10 + (xr - w) * .25, (xr - w) * .5, (xr - w) * .75, xr - w - 8]) { if (X + w < l.from || hit(X - 3, X + w + 3, yy + dy)) continue; if (txt(l.s, X, yy + dy, { al: 'left', a, c: l.isP ? '#fff' : '#c0d0ea', w: l.isP ? 660 : 540, back: .45 })) { done = true; break; } } if (done) break; } if (done) seen.add(l.p); }
  }

  /* ---------- the card, the header ---------- */
  const NEWS = n => /payroll/i.test(n) ? 'Jobs report' : /sentiment/i.test(n) ? 'Consumer mood' : /inflation exp/i.test(n) ? '' : n.replace(/\s*\(.*\)/, '');
  const STATE = { waiting: 'Waiting', close: 'Close', on: 'On', won: 'Won', lost: 'Lost', cancelled: 'No trade' }, KIND = { sr: 'New York turn-back', macd: 'Fading push', ema: 'London pullback' };
  const set = (id, s) => { const e = $(id); if (e._s !== s) e.textContent = e._s = s; };
  function panel() {
    set('last', G.px(S.last, 2)); set('sub', `${G.date(day)}, ${S.done ? 'recorded to ' : ''}${G.clock(Math.min(S.T, D.t0 + D.uEnd * 300))} ET`); set('now', D.now(S)); const m = plan, h = m && m.hist;
    if (!m) { set('chip', 'Quiet'); $('chip').className = 'q'; set('ttl', 'ATLAS sees no plan right now'); set('say', 'It works from 2 AM to noon New York time, at the levels drawn here.'); set('odds', ''); }
    else { const no = !m.odds && alive(m); set('chip', m.next ? 'Next session' : no ? 'Skips it' : STATE[m.state]); $('chip').className = m.state === 'lost' ? 'v' : m.state === 'waiting' || m.state === 'cancelled' || no ? 'q' : ''; set('ttl', G.cap(m.level)); set('say', m.when); set('odds', !h ? '' : `${KIND[m.kind]}: ${m.odds && !m.odds.ok ? m.odds.text : `won ${h.won} of ${h.n} since ${h.since.slice(0, 4)}, ${h.avg >= 0 ? '+' : '-'}$${Math.round(Math.abs(h.avg))} a trade after costs.`}`); }
    set('mock', PL.badge(Date.now() / 1000));
  }
  function drawScrub() {
    const w = sc.clientWidth, key = day + w; if (drawScrub.key !== key) { drawScrub.key = key; } sx.setTransform(dpr, 0, 0, dpr, 0, 0); sx.clearRect(0, 0, w, 48); const X = u => 8 + (w - 16) * u / D.n, Y = p => 33 - 22 * (p - D.lo) / (D.hi - D.lo);
    for (const [nm, a, b] of G.SESS) { sx.fillStyle = nm === 'New York' ? '#8fdcff' : nm === 'London' ? '#a98cf0' : '#5d79a8'; sx.globalAlpha = .75; sx.fillRect(X((a + 6) * 12), 40, Math.min(X((b + 6) * 12), w - 8) - X((a + 6) * 12) - 1, 2); }
    sx.lineWidth = 1.3; for (const k of [0, 1]) { sx.globalAlpha = 1; sx.strokeStyle = k ? '#aee6ff' : '#3c4e6e'; sx.beginPath(); let on = 0; for (const b of k ? S.bars : D.bars) if (b) { const x = X(b.i + 1), y = Y(b.c); on ? sx.lineTo(x, y) : sx.moveTo(x, y); on = 1; } sx.stroke(); }
    for (const n of D.news) { sx.fillStyle = '#fff'; sx.beginPath(); sx.arc(X((n[0] - D.t0) / 300), 41, 2.5, 0, 7); sx.fill(); }
    const x = X(S.u); sx.fillStyle = '#fff'; sx.globalAlpha = .35; sx.fillRect(x - .5, 6, 1, 36); sx.globalAlpha = 1; sx.beginPath(); sx.arc(x, Y(S.last), 5, 0, 7); sx.fill(); sc.setAttribute('aria-valuetext', G.clock(S.T));
  }
  function reader() {
    const el = $('read'); $('now').style.opacity = hold ? 0 : 1; if (!hold) { el.hidden = true; return null; } const h = spot(hold.x, hold.y), i = clamp(Math.floor(h.t), 0, S.bars.length - 1), b = S.bars[i]; if (!b) { el.hidden = true; return null; }
    const p = Math.round(h.p * 4) / 4, tb = b.t, Tq = Math.min(tb + 300, S.T), ls = S.levels.filter(l => l.from <= Tq).sort((a, c) => Math.abs(a.px - p) - Math.abs(c.px - p))[0], pl = D.pick(D.plans(Tq).list.filter(m => !m.next), b.c, Tq), k = Math.floor(p / 2) * 2, c = b.cells && b.cells.find(z => z[0] === k);
    const cell = (t, d) => `<div><dt>${t}</dt><dd>${d}</dd></div>`;
    el.innerHTML = `<h3>${G.px(p, 2)} at ${G.clock(tb)}${b.forming ? ', still forming' : ''}</h3><dl>${cell('Open', G.px(b.o, 2))}${cell('High', G.px(b.h, 2))}${cell('Low', G.px(b.l, 2))}${cell('Close', G.px(b.c, 2))}${b.rec ? cell('NQ bought', G.int(b.bought)) + cell('NQ sold', G.int(b.sold)) + cell('Balance', (b.d > 0 ? '+' : '-') + G.int(Math.abs(b.d))) : cell('Bought', 'no record') + cell('Sold', 'no record')}${cell(`${D.unit} traded`, G.int(b.v))}</dl><p>${c ? `At ${G.px(k)} to ${G.px(k + 2)}: ${G.int(c[1])} bought, ${G.int(c[2])} sold. ` : ''}${ls ? `${G.px(Math.abs(ls.px - p))} points ${ls.px > p ? 'under' : 'over'} ${ls.name}.` : ''}</p><p>${pl ? 'ATLAS then: ' + pl.when : 'ATLAS had no plan then.'}</p>`; el.hidden = false; el.classList.toggle('low', hold.y < 330); return [p, i + .5];
  }
  /* the spot under a finger: walk down the line of sight until it meets the land */
  function spot(x, y) { const hs = cam.hs; if (hs < 1) { const r = G.from(cam, x, y, 0); return { p: r[0], t: r[1] }; } for (let h = hs; h >= 0; h -= hs / 60) { const r = G.from(cam, x, y, h); if (r[2] > 0 && r[1] <= S.u && r[1] >= 0 && D.height(r[0], r[1]) * hs >= h) return { p: r[0], t: r[1] }; } const r = G.from(cam, x, y, 0); return { p: r[0], t: r[1] }; }

  /* ---------- time ---------- */
  let gKey = '';
  function world() {
    S = D.at(T); T = S.T; if (D.touched != null) { gl.row(D.touched); D.touched = null; } const r = D.plans(T); plans = r.list; plan = D.pick(plans, S.last, T); S.pr = D.profile(S.row);
  }
  function detail() {
    const kt = vf.kt; let gs = f > .5 ? (kt >= 2.4 ? 1 : kt >= .8 ? 3 : 12) : 1; G.gs = gs; S.grp = D.group(S.bars, gs); gl.bars(gs === 1 ? S.bars : S.grp, D.vw);
    const kp = f > .5 ? vf.kp : cam.kp, need = f > .5 ? 38 : 58; G.step = [1, 2, 5, 10, 25, 50, 100, 200, 500].find(s => s * kp >= need) || 1000;
    G.nums = 0; if (f > .9 && kt * gs > 84) { const g = [2, 4, 8, 16, 32].find(s => s * vf.kp >= 15); if (g && S.grp.some(b => b && b.rec)) G.nums = g; }
  }
  function render() {
    camera(); detail(); build(); const rd = reader(); const e = ease(f), y = D.height(S.last, S.u);
    gl.draw({ cam, f: e, u: S.u, u0: 0, light: [S.last, S.u, 1], vwap: 1, step: G.step, hour: 0, ink: 1, slim: G.nums ? 1 : 0, va: [S.pr.lo, S.pr.hi, S.pr.top, 1], gs: G.gs, read: rd, cut, tri, lines, over, dot: [S.last, S.u, 7 * (1 - e) * v3.z, 1, G.nums ? 1 : mix(74, 26, e), G.nums ? 0 : 1] }); words(); panel(); drawScrub();
  }
  let lt = 0, slow = 0;
  function speed() { if (!plan) return 1; if (plan.state === 'on' || plan.code === 'signal' || /swept/.test(plan.code)) return .28; if (plan.state === 'won' || plan.state === 'lost') return T - plan.tEnd < 900 ? .22 : .7; return plan.state === 'close' ? .6 : 1; }
  function tick(now) {
    requestAnimationFrame(tick); if (document.hidden) { lt = now; return; } const dt = Math.min(.05, (now - lt) / 1000 || .016); lt = now; let go = dirty; dirty = false;
    if (f !== fTo) { FUT = futOf(); const s = STILL ? 1 : dt / 1.1; f = fTo > f ? Math.min(fTo, f + s) : Math.max(fTo, f - s); go = true; }
    if (playing) { const end = D.t0 + D.uEnd * 300; T = Math.min(end, T + dt * 300 * 7 * speed()); world(); if (T >= end) { play(false); if (tour) { tour = 0; } } settle(1 - Math.exp(-dt * 1.6)); go = true; }
    else if (settle.on) { settle(1 - Math.exp(-dt * 4)); if (now > settle.on) settle.on = 0; go = true; }
    if (tour && !STILL) { orbit = Math.sin((now - tour) / 9000) * .16; go = true; }
    else if (Math.abs(orbit) > 1e-4) { orbit *= Math.exp(-dt * 2); go = true; }
    if (go) { render(); if (dt > .030 && !Q.get('dpr')) { if (++slow > 40 && q > .55) { q *= .82; slow = 0; size(); } } else slow = Math.max(0, slow - 1); }
  }
  function play(on) { playing = on; $('pi').setAttribute('d', on ? 'M4 3h4.5v14H4zM11.5 3H16v14h-4.5z' : 'M5 3l12 7-12 7z'); if (on && S.done) { T = D.t0 + 8 * 3600; world(); } dirty = true; }
  function pickDay(d, t) { day = d; D = get(d); gl.setDay(D); T = t ?? D.t0 + D.uEnd * 300; world(); settle(1); $('day').value = d; set('dayl', G.date(d).slice(4)); dirty = true; }
  function view(flat) { fTo = flat ? 1 : 0; if (flat) { vf.auto = true; fitFlat(1); } $('view').querySelector('em').textContent = flat ? 'Land' : 'Flat'; if (STILL) f = fTo; dirty = true; }
  const mine = () => { tour = 0; };

  /* ---------- fingers ---------- */
  const F = new Map(); let two = null, moved = 0, timer = 0, lastTap = 0, tapT = 0; const cv = $('gl');
  const flat = () => f > .5;
  cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); F.set(e.pointerId, { x: e.clientX, y: e.clientY }); mine(); clearTimeout(timer); if (F.size === 1) { moved = 0; timer = setTimeout(() => { if (moved < 8 && F.size === 1) { const p = [...F.values()][0]; hold = { x: p.x, y: p.y - 0 }; play(false); dirty = true; } }, 330); } else { hold = null; two = pair(); moved = 99; } dirty = true; });
  const pair = () => { const [a, b] = [...F.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, dx: Math.abs(a.x - b.x) + 24, dy: Math.abs(a.y - b.y) + 24, a: Math.atan2(b.y - a.y, b.x - a.x), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; };
  function zoomFlat(kx, ky, x, y) { vf.auto = false; const a = G.from(cam, x, y, 0); vf.kt = clamp(vf.kt * kx, .5, 260); vf.kp = clamp(vf.kp * ky, .08, 40); const e = f; f = 1; camera(); const b = G.from(cam, x, y, 0); vf.pc += a[0] - b[0]; vf.tc += a[1] - b[1]; f = e; bound(); }
  function bound() { vf.tc = clamp(vf.tc, 0, S.u + 30); vf.pc = clamp(vf.pc, D.lo - 60, D.hi + 60); v3.dt = clamp(v3.dt, -S.u, 10); v3.dp = clamp(v3.dp, -W3.span * .6, W3.span * .6); v3.z = clamp(v3.z, .6, 5); v3.pitch = clamp(v3.pitch, .28, 1.35); }
  cv.addEventListener('pointermove', e => {
    const p = F.get(e.pointerId); if (!p) { return; } const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY; moved += Math.abs(dx) + Math.abs(dy); if (moved > 8 && !hold) clearTimeout(timer);
    if (hold) { hold.x = p.x; hold.y = p.y; dirty = true; return; }
    if (F.size >= 2) { const n = pair(), o = two; two = n; if (flat()) { zoomFlat(n.dx / o.dx, n.dy / o.dy, n.x, n.y); vf.tc -= (n.x - o.x) / cam.kt; vf.pc += (n.y - o.y) / cam.kp; } else { let da = n.a - o.a; if (da > 3) da -= 6.2832; if (da < -3) da += 6.2832; v3.z *= n.d / o.d; v3.yaw += -da - (n.x - o.x) * .004; v3.pitch += (n.y - o.y) * .004; } bound(); dirty = true; return; }
    if (moved < 8) return;
    if (flat()) { vf.auto = false; vf.tc -= dx / cam.kt; vf.pc += dy / cam.kp; } else { const a = G.from(cam, p.x - dx, p.y - dy, 0), b = G.from(cam, p.x, p.y, 0); if (a[2] > .05 && b[2] > .05 && a[2] < 4) { v3.dp += clamp(a[0] - b[0], -60, 60); v3.dt += clamp(a[1] - b[1], -12, 12); } } bound(); dirty = true;
  });
  const up = e => { if (!F.delete(e.pointerId)) return; clearTimeout(timer); if (hold) { hold = null; moved = 99; dirty = true; return; } if (F.size) { two = F.size > 1 ? pair() : null; return; } if (moved < 8 && e.type === 'pointerup') { const t = performance.now(); clearTimeout(tapT); if (t - lastTap < 300) { lastTap = 0; fit(); } else { lastTap = t; if (!flat()) tapT = setTimeout(() => view(true), 300); } } };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('wheel', e => { e.preventDefault(); mine(); const k = Math.exp(-e.deltaY * .0016); if (flat()) zoomFlat(k, e.shiftKey ? 1 : k, e.clientX, e.clientY); else if (e.shiftKey) v3.yaw += e.deltaY * .001; else v3.z *= k; bound(); dirty = true; }, { passive: false });
  function fit() { Object.assign(v3, { z: 1, dp: 0, dt: 0, yaw: -.21, pitch: .60 }); vf.auto = true; settle.on = performance.now() + 900; if (STILL) settle(1); dirty = true; }
  const seek = e => { const r = sc.getBoundingClientRect(); T = D.t0 + clamp((e.clientX - r.left - 8) / (r.width - 16) * D.n, 3, D.uEnd) * 300; world(); settle(.35); settle.on = performance.now() + 700; dirty = true; };
  sc.addEventListener('pointerdown', e => { sc.setPointerCapture(e.pointerId); sc._on = 1; play(false); mine(); seek(e); }); sc.addEventListener('pointermove', e => sc._on && seek(e)); for (const n of ['pointerup', 'pointercancel']) sc.addEventListener(n, () => { sc._on = 0; });
  sc.addEventListener('keydown', e => { const k = { ArrowLeft: -300, ArrowRight: 300 }[e.key]; if (k) { T = clamp(T + k, D.t0 + 900, D.t0 + D.uEnd * 300); world(); settle(1); dirty = true; } });
  $('play').onclick = () => { mine(); play(!playing); }; $('view').onclick = () => { mine(); view(!fTo); };
  for (const d of DAYS) { const o = document.createElement('option'), r = PL.day(d, Infinity).filter(m => m.usd != null), n = PEAKS_DATA[d].news.length; o.value = d; o.textContent = `${G.date(d)}: ${r.length ? r.map(m => (m.usd >= 0 ? 'won $' : 'lost $') + Math.round(Math.abs(m.usd))).join(', ') : 'no trade'}${n ? ', news' : ''}`; $('day').append(o); }
  $('day').onchange = e => { mine(); play(false); pickDay(e.target.value); fit(); };
  addEventListener('resize', size); document.addEventListener('visibilitychange', () => { dirty = true; });

  /* look.set: s = still | flat | close | won | lost | on | wait, d = day, t = "10:05" */
  function state(s, o = {}) { tour = 0; play(false); const at = (d, h, m) => pickDay(d, Date.parse(d + 'T00:00:00Z') / 1000 + h * 3600 + m * 60); Object.assign(v3, { z: 1, dp: 0, dt: 0 });
    if (o.t) { const [h, m] = o.t.split(':'); at(o.d || day || DAYS[0], +h, +m); } else if (s === 'won') at('2026-12-04', 11, 41); else if (s === 'on') at('2026-12-04', 10, 40); else if (s === 'wait') at('2026-12-22', 9, 56); else if (s === 'lost') at('2026-12-08', 11, 7); else pickDay(o.d || DAYS[0]);
    f = fTo = 0; view(s === 'flat' || s === 'close' || o.flat); f = fTo; if (s === 'close') { vf.auto = false; vf.kt = 98; vf.kp = 5.2; vf.tc = S.u - .72; vf.pc = S.last; } dirty = true; }
  window.look = { render, gl: gl.g, set: state, get: () => ({ day, T, S, D, cam, plan, f, v3, vf }), to: (p, t, y) => G.to(cam, p, t, y), setData: raw => { days[raw.day] = new G.Day(raw, PL); pickDay(raw.day); fit(); } };
  size(); state(Q.get('s') || 'open', { d: Q.get('d'), t: Q.get('t'), flat: Q.get('flat') != null }); if (Q.get('feed') != null && window.CHART_SAMPLE) window.look.setData(window.CHART_SAMPLE); if (Q.get('yaw')) v3.yaw = +Q.get('yaw'); if (Q.get('pitch')) v3.pitch = +Q.get('pitch'); if (Q.get('z')) v3.z = +Q.get('z'); render(); 
  if (!STILL && !Q.get('s') && !Q.get('t')) { tour = performance.now(); setTimeout(() => { if (tour) play(true); }, 3200); }
  requestAnimationFrame(tick);
})(window.Peaks = window.Peaks || {});
