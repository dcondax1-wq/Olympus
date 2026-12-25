/* The grain, the look: camera, clock, story, hands and words. window.look = { set(state) }. */
(function () {
  'use strict';
  const G = window.GRAIN, SRC = window.GRAIN_DATA, H0 = SRC.hist, $ = id => document.getElementById(id);
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches, Q = new URLSearchParams(location.search);
  const fmt = (p, d = 2) => p.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const usd = v => '$' + fmt(v, v % 1 ? 2 : 0), clamp = (x, a, b) => Math.min(b, Math.max(a, x)), lerp = (a, b, f) => a + (b - a) * f;
  const ease = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
  const hm = t => { const d = new Date(t * 1000); return (d.getUTCHours() + 11) % 12 + 1 + ':' + String(d.getUTCMinutes()).padStart(2, '0'); };
  const FONT = getComputedStyle(document.body).fontFamily;
  const R = window.GRAIN_GL($('gl')), ink = $('ink'), g2 = ink.getContext('2d');
  if (!R) { $('say').textContent = 'This phone cannot draw the chart (WebGL 2 is missing).'; return; }

  /* ---- sessions */
  const days = {}, dayKeys = Object.keys(SRC.days); let D = null;
  const load = k => days[k] = days[k] || G.buildDay(SRC.days[k]);
  const dayName = (k, long) => { const d = new Date(k + 'T12:00:00Z'); return d.toLocaleDateString('en-US', { weekday: long ? 'long' : 'short', timeZone: 'UTC' }) + (long ? ', ' : ' ') + d.toLocaleDateString('en-US', { month: long ? 'long' : 'short', day: 'numeric', timeZone: 'UTC' }); };

  /* ---- state */
  const S = { T: 0, playing: false, speed: 0, fall: 0, k: 0, mode: 'follow', manual: false, focus: null, clock: 0, story: null, cam: null };
  let W = 0, HH = 0, dpr = 1, cap = 2, box = { l: 0, t: 0, r: 0, b: 0 }, brainXY = [0, 0, 0];
  const LA = { k: 0, K: 5, m: 4 }, LB = { k: 0, K: 5, m: 4 }, bright = [1, 1, 1]; let mix = 1, mixDur = 1;
  const wide = () => W >= 900;

  function layout() {
    W = innerWidth; HH = innerHeight; dpr = Math.min(cap, devicePixelRatio || 1); R.size(W, HH, dpr);
    const id = Math.min(3, devicePixelRatio || 1); ink.width = Math.round(W * id); ink.height = Math.round(HH * id); ink._d = id;
    box = wide() ? { l: 12, t: 104, r: W - 88, b: HH - 190 } : { l: 4, t: 104, r: W - 74, b: HH - 268 };
    const c = $('card').style, bs = wide() ? 34 : 27; brainXY = [wide() ? 58 : 38, box.b + (wide() ? 82 : 68), bs];
    c.left = (wide() ? 112 : 78) + 'px'; c.top = (box.b + (wide() ? 42 : 32)) + 'px'; c.width = Math.min(620, W - (wide() ? 740 : 92)) + 'px';
    const L = $('legend').style; L.left = (wide() ? 14 : 8) + 'px'; L.top = (wide() ? 66 : 68) + 'px';
    const h = $('how').style; h.left = '12px'; h.top = '112px'; mini();
  }

  /* ---- the mock-up's own light: sketch, risk, goal, the mark */
  (function lightBuffer() {
    const a = [], f = G.fract, P1 = .7548776662466927;
    for (let i = 0; i < 360; i++) a.push(0, i / 360, f(i * P1), f(i * .61803));
    for (let i = 0; i < 4500; i++) a.push(1, i, 0, f(i * .61803));
    for (let i = 0; i < 8500; i++) a.push(2, i, 0, f(i * .61803));
    for (let i = 0; i < 90; i++) a.push(3, (i + .5) / 90, f(i * P1), f(i * .61803));
    const from = a.length / 4, c = document.createElement('canvas'), n = 120; c.width = c.height = n; const x = c.getContext('2d', { willReadFrequently: true });
    x.lineWidth = 5; x.lineCap = 'round'; x.translate(60, 60);          // a brain from above: two halves, folds, the gap between
    for (const s of [-1, 1]) { x.save(); x.scale(s, 1); x.beginPath(); x.moveTo(5, -46); x.bezierCurveTo(30, -56, 46, -36, 44, -18); x.bezierCurveTo(56, -2, 52, 22, 42, 28); x.bezierCurveTo(38, 48, 16, 54, 5, 46); x.closePath(); x.stroke();
      x.beginPath(); x.moveTo(6, -24); x.bezierCurveTo(20, -30, 18, -12, 31, -18); x.moveTo(6, 2); x.bezierCurveTo(16, -8, 24, 10, 40, 2); x.moveTo(6, 25); x.bezierCurveTo(18, 14, 20, 34, 31, 24); x.stroke(); x.restore(); }
    const im = x.getImageData(0, 0, n, n).data; for (let v = 0; v < n; v += 3.1) for (let u = (Math.round(v / 3.1) % 2) * 1.6; u < n; u += 3.1) if (im[(Math.floor(v) * n + Math.floor(u)) * 4 + 3] > 120) a.push(4, (u - 60) / 60, (v - 60) / 60, f(a.length * .1545));
    R.mock(new Float32Array(a), from);
  })();

  /* ---- camera */
  const X = t => box.l + (t - S.cam.t) * S.cam.sx, Y = p => box.b - (p - S.cam.p) * S.cam.sy;
  const barPx = () => [wide() ? 44 : 33, wide() ? 70 : 52, wide() ? 160 : 92][S.k];
  function goal(plan) {
    const w = box.r - box.l, tf = G.TF[S.k] * 60, end = Math.min(D.t1, (Math.floor(Math.max(S.T, D.t0) / tf) + 1) * tf); let sx, t;
    if (S.mode === 'day') { const a = Math.floor(D.t0 / tf) * tf, z = Math.ceil(D.t1 / tf) * tf; sx = (w - 10) / (z - a); t = a - 5 / sx; }
    else { sx = barPx() / tf; const room = plan ? (wide() ? 460 : 122) : (wide() ? 90 : 12); sx *= clamp((w - room - 12) / ((end - Math.floor(D.t0 / tf) * tf) * sx), 1, wide() ? 2.1 : 1.9); t = Math.max(Math.floor(D.t0 / tf) * tf - 6 / sx, end + room / sx - w / sx); }
    let lo = 1e9, hi = -1e9; const t1 = t + w / sx;
    for (const b of S.bars) if (b.t + tf > t && b.t < t1) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); }
    if (lo > hi) lo = hi = S.price;
    if (plan) { for (const p of [plan.stop, plan.target, plan.level]) if (Math.abs(p - S.price) < 200) { lo = Math.min(lo, p); hi = Math.max(hi, p); } }
    const h = box.b - box.t, span = Math.max(70, hi - lo), c = (hi + lo) / 2, sy = (h - 52) / span; return { t, sx, sy, p: c - (h / 2 - 8) / sy };
  }
  function moveCam(dt, plan, snap) {
    if (S.manual && S.cam) { S.aim = null; return; } const q = S.aim = goal(plan); if (!S.cam || snap) { S.cam = q; return; }
    const hurry = S.story && S.story.i === 1 ? 8 : 3.4 + S.speed / 110, f = 1 - Math.exp(-dt * hurry),   /* keeps up when the day runs fast */
      c = S.cam, r = t => t.t + (box.r - box.l) / t.sx, rr = lerp(r(c), r(q), 1 - Math.exp(-dt * 6)); c.sx = Math.exp(lerp(Math.log(c.sx), Math.log(q.sx), f)); c.t = rr - (box.r - box.l) / c.sx;
    const top = lerp(c.p + (box.b - box.t) / c.sy, q.p + (box.b - box.t) / q.sy, f); c.p = lerp(c.p, q.p, f); c.sy = (box.b - box.t) / (top - c.p);
  }

  /* ---- packing: the finest speck that still reads, moved to in one smooth flight */
  function pack(dt, snap) {
    const A = S.aim || S.cam, tf = G.TF[S.k] * 60, bw = tf * A.sx, H = D.day.bucket * A.sy, room = bw < 26 ? 1 + (26 - bw) / 7 : 1, body = bodyW(bw), gap = body / 2 + (bw > 14 ? 1.6 : .6), half = Math.max(1, bw / 2 - gap - (bw > 14 ? 1.5 : .3));
    const a = Math.floor(A.t / tf), z = Math.floor(Math.min(A.t + (box.r - box.l) / A.sx, S.T + 1) / tf); const ck = [D.day.day, S.k, a, z].join(); if (S.seenK !== ck) { S.seenK = ck; S.seen = []; for (const [k, v] of D.cellAll[S.k]) if (k >= a && k <= z) S.seen.push(...v); S.seen.sort((p, q) => p - q); } const seen = S.seen, mx = seen.length ? seen[Math.floor((seen.length - 1) * .8)] : 1;   // four steps in five fit side by side; the heaviest pack tighter and glow
    const smin = Math.min(2.3 / Math.min(2, dpr) * (dpr < 1.5 ? .75 : 1), Math.max(.8, H * .62)); S.gap = bodyW(tf * S.cam.sx) / 2 + (tf * S.cam.sx > 14 ? 1.6 : .6); S.maxN = mx; 
    if (mix < 1) { mix = Math.min(1, mix + dt / mixDur); if (mix >= 1) Object.assign(LA, LB); if (!snap) return shade(dt); }
    const changed = LB.k !== S.k, ok = !changed && G.fits(LB, H, half * room, mx, smin), P = G.choosePack(H, half * room * .985, mx, D.atom, smin);
    if (changed || !ok || P.K < LB.K * .55) if (changed || P.K !== LB.K || P.m !== LB.m) { Object.assign(LA, LB); Object.assign(LB, P, { k: S.k }); mix = snap || still ? 1 : 0; mixDur = changed ? 1.25 : .55; if (mix) Object.assign(LA, LB); }
    shade(snap ? 9 : dt);
  }
  function shade(dt) { for (const L of [LA, LB]) { let m = L.k === S.k ? S.maxN : bright[L.k]; bright[L.k] = lerp(bright[L.k] || m, m, 1 - Math.exp(-dt * 4)); } const s = $('speck'), v = LB.K * D.atom, w = '1 speck = ' + v + (v > 1 ? ' contracts' : ' contract'); if (s.textContent !== w) s.textContent = w; }
  const bodyW = bw => bw > 60 ? 5 : bw > 30 ? 4 : bw > 14 ? 3.4 : Math.max(1.4, bw * .34);

  /* ---- the bot's plans */
  const anim = {}; const HOLD = 260, GONE = 150;
  function plans() {
    const px = { now: S.price, ext: (a, T, dr) => G.extreme(D, a, T, dr) }, out = [], seen = new Set();
    for (const m of D.day.mock) {
      if (S.T < m.tOn0 || S.T > m.tEnd + HOLD + GONE || (S.T >= D.t1 - 1)) continue; if (m.tHit === undefined) m.tHit = m.end === 'won' ? G.firstTouch(D, m.tOn, m.target, m.side === 'long' ? 1 : -1) : m.tEnd;
      const o = G.mockAt(m, S.T, px, H0, m.end === 'won' && m.tHit ? m.tHit - m.tEnd : 0); if (!o || seen.has(m.level)) continue; seen.add(m.level);
      const ended = o.state === 'cancelled' || o.state === 'won' || o.state === 'lost'; if (ended && o.since > HOLD + GONE) continue;
      if (ended && o.state === 'cancelled' && !m.tSwept) { if (o.since > GONE) continue; }
      o.dist = Math.abs(S.price - m.level); if (o.dist > (wide() ? 170 : 130) && !(o.state === 'on' || o.state === 'won')) continue; out.push(o);
    }
    const rank = o => o.state === 'on' || o.state === 'won' || o.state === 'lost' ? -1e4 : (S.focus === o.m.id ? -5e3 : 0) + (o.state === 'cancelled' ? (o.m.tSwept ? 5 : 900) : o.swept ? 0 : o.dist) - (S.lastFocus === o.m.id ? 14 : 0);
    out.sort((a, b) => rank(a) - rank(b)); if (out[0]) S.lastFocus = out[0].m.id; return out;
  }
  function animate(P, dt) {
    const live = new Set(); P.filter((o, i) => !i || (i < 3 && o.state !== 'cancelled')).slice(0, 2).forEach((o, i) => { const id = o.m.id; live.add(id); const a = anim[id] = anim[id] || { draw: 0, alpha: 0, zone: 0, from: 0, e: o.entry, s: o.stop, g: o.target, x: o.ext };
      a.o = o; const f = 1 - Math.exp(-dt * 5), al = i ? .3 : o.state === 'waiting' ? .5 + .2 * o.near : o.state === 'close' ? .8 : 1, z = i ? 0 : o.exact ? 1 : o.state === 'close' ? .62 : .34;
      a.draw = Math.min(1, a.draw + dt / 2.7); a.alpha = lerp(a.alpha, al, f); a.zone = lerp(a.zone, z, f); a.from = lerp(a.from, o.exact ? .3 : o.swept ? .165 : 0, f); a.e = lerp(a.e, o.entry, f); a.s = lerp(a.s, o.stop, f); a.g = lerp(a.g, o.target, f); a.x = lerp(a.x, o.ext, f); });
    for (const id in anim) if (!live.has(id)) { anim[id].alpha -= dt * 2.2; if (anim[id].alpha <= 0) delete anim[id]; }
  }
  function mockUniforms(a) {
    const o = a.o, ended = o.since !== undefined && o.since >= 0 && o.state !== 'on', bx = [box.l, box.t, box.r, box.b], xNow = X(S.T), xE = o.exact ? X(o.m.tOn) : xNow + (wide() ? 90 : 28), nowR = barC(S.T) + G.TF[S.k] * 30 * S.cam.sx + 5;
    const run = o.exact ? clamp(o.dr * (G.extreme(D, o.m.tOn, S.T, -o.dr) - o.entry) / (o.dr * (o.target - o.entry)), 0, 1) : 0; a.run = run;
    const c = barC(S.T), xr = Math.max(xE + 60, Math.min(box.r - 3, wide() ? Math.max(nowR, xE) + 400 : box.r)); a.xE = xE; a.xR = xr; a.lx = o.exact ? Math.min(nowR, xr - 56) : Math.max(xE, Math.min(nowR, xr - 60)); a.fade = a.alpha * (ended ? 1 - ease(o.state === 'won' ? o.since / 110 : o.since / GONE) : 1);
    return { uDraw: a.draw, uAlpha: a.alpha, uClock: S.clock, uRun: run, uWin: o.state === 'won' ? ease(o.since / 110) : 0, uGone: ended ? (o.state === 'won' ? clamp((o.since - HOLD) / GONE, 0, 1) : clamp(o.since / GONE, 0, 1)) : 0,
      uZone: a.zone, uHot: o.near || 0, uWonShare: H0.won / H0.n, uFrom: a.from, uX: [c + 4, xE, xr, o.dr], uY: [Y(o.level), Y(a.x), Y(a.e), Y(a.s)], uE: [Y(a.g), Y(S.price)], uRunFrom: o.exact ? [Math.min(nowR, xr - 30), Y(S.price), Math.min(nowR, xr - 56), wide() ? 5 : 3.7] : [xE, Y(a.e), Math.max(xE, Math.min(nowR, xr - 60)), wide() ? 5 : 3.7], uBrain: brainXY, uBox: bx };
  }
  const barC = t => { const w = G.TF[S.k] * 60; return X(Math.floor(t / w) * w + w / 2); };

  /* ---- words */
  let said = ''; function say(t, odds, off) { const k = t + odds + off; if (k === said) return; said = k; $('say').textContent = t; $('odds').textContent = odds; $('off').hidden = !off; }
  const share = Math.round(H0.won / H0.n * 100), ODDS = `Since ${H0.since.slice(0, 4)}: ${H0.n} trades like this, ${share} in 100 won.`;
  function words(o) {
    if (!o) { const e = S.T >= D.t1 - 1, noon = D.t0 - 34200 + 43200; say(e ? `${dayName(D.day.day, true)}. The session is over and no plan is open.` : D.day.mock.some(m => m.tOn && S.T > m.tEnd) ? 'No plan open. ATLAS takes one trade a day, and today\'s is done.' : S.T > noon ? 'No plan open. ATLAS only takes this trade before noon.' : 'No plan yet. ATLAS waits for the next level to come close.', e ? `${fmt(D.total, 0)} contracts recorded that session.` : '', false); return; }
    const m = o.m, L = o.dr > 0, lv = fmt(m.level), risk = Math.abs(o.entry - o.stop) * 2, win = risk * 2, act = L ? 'buy' : 'sell';
    if (o.state === 'waiting' || (o.state === 'close' && !o.swept)) say(`If NQ ${L ? 'dips under' : 'pops over'} ${lv} and closes back ${L ? 'above' : 'below'}, ATLAS would ${act}. Usual risk ${usd(risk)}, goal ${usd(win)}.`, ODDS, true);
    else if (o.state === 'close') say(`NQ went ${L ? 'under' : 'over'} ${lv}. If it closes back ${L ? 'above' : 'below'} with strength, ATLAS would ${act}. Risk so far ${usd(risk)}, goal ${usd(win)}.`, ODDS, true);
    else if (o.state === 'on') say(`NQ closed back ${L ? 'above' : 'below'} ${lv}. ATLAS would ${act} at ${fmt(o.entry)}. Risk ${usd(m.risk)}, goal ${usd(m.win)}.`, ODDS, true);
    else if (o.state === 'won') say(`Goal reached at ${hm(m.tHit)}. That is ${usd(m.win)} on one micro, ${usd(Math.round(m.rNet * m.risk))} after costs.`, ODDS, true);
    else if (o.state === 'lost') say(`Stopped at ${hm(m.tEnd)}. That is ${usd(m.risk)} lost on one micro.`, ODDS, true);
    else say(`Plan cancelled. ${m.why}`, ODDS, true);
  }

  /* ---- ink: spine, levels, axis */
  function text(s, x, y, c, w = 500, al = 'left', size = 13, halo) { g2.font = `${w} ${size}px ${FONT}`; g2.textAlign = al; g2.textBaseline = 'middle'; if (halo) { g2.lineWidth = 4; g2.lineJoin = 'round'; g2.strokeStyle = 'rgba(2,2,5,.82)'; g2.strokeText(s, x, y); } g2.fillStyle = c; g2.fillText(s, x, y); }
  function pill(s, y, bg, fg) { const x = box.r + 3, w = W - x - 3; g2.fillStyle = bg; g2.beginPath(); g2.roundRect(x, y - 10.5, w, 21, 6); g2.fill(); text(s, x + w / 2, y + .5, fg, 600, 'center'); }
  function drawInk(P) {
    const d = ink._d; g2.setTransform(d, 0, 0, d, 0, 0); g2.clearRect(0, 0, W, HH); const tf = G.TF[S.k] * 60, bw = tf * S.cam.sx, sn = v => (Math.round(v * d) + .5) / d, tk = [];
    const clipBox = () => { g2.save(); g2.beginPath(); g2.rect(box.l - 4, box.t, box.r - box.l + 4, box.b - box.t); g2.clip(); };
    // price and time scale
    const step = [5, 10, 20, 25, 50, 100, 200, 500].find(s => s * S.cam.sy >= 46) || 1000, p1 = S.cam.p + (box.b - box.t) / S.cam.sy; g2.lineWidth = 1;
    const o0 = P[0], marks = [S.price]; if (o0 && o0.exact) marks.push(o0.stop, o0.target); 
    for (let p = Math.ceil(S.cam.p / step) * step; p < p1; p += step) { const y = Y(p); if (y < box.t + 8 || y > box.b - 4) continue; g2.strokeStyle = 'rgba(130,170,235,.075)'; g2.beginPath(); g2.moveTo(box.l, sn(y)); g2.lineTo(box.r, sn(y)); g2.stroke(); if (marks.every(m => Math.abs(Y(m) - y) > 19)) text(fmt(p, 0), box.r + 9, y, '#93a7c6'); }
    const ts = [300, 600, 900, 1800, 3600, 7200].find(s => s * S.cam.sx >= 62) || 14400; for (let t = Math.ceil(S.cam.t / ts) * ts; X(t) < box.r - 14; t += ts) if (X(t) > box.l + 18 && t <= D.t1) text(hm(t), X(t), box.b + 13, '#93a7c6', 500, 'center');
    clipBox();
    // levels the plans watch
    for (const o of P) {
      const y = Y(o.level), f = o === o0, gone = o.state === 'cancelled' ? 1 - clamp(o.since / GONE, 0, 1) : o.state === 'won' ? 1 - clamp((o.since - HOLD) / GONE, 0, 1) : 1, a = (f ? .45 + .4 * (o.near || 0) : .24) * gone;
      const gr = g2.createLinearGradient(box.l, 0, box.r, 0); gr.addColorStop(0, `rgba(200,225,255,${a * .25})`); gr.addColorStop(clamp((X(S.T) - box.l) / (box.r - box.l), .1, .9), `rgba(215,236,255,${a})`); gr.addColorStop(1, `rgba(200,225,255,${a * .5})`); g2.strokeStyle = gr; g2.lineWidth = f ? 1.4 : 1; g2.beginPath(); g2.moveTo(box.l, y); g2.lineTo(box.r, y); g2.stroke();
      if (o.m.tSwept) { const ft = o.m.ft = o.m.ft || G.firstTouch(D, o.m.tSwept, o.level - o.dr * .25, -o.dr); const e = ft ? (S.T - ft) : -1; if (e >= 0 && e < 170) { const u = e / 170, x = X(ft), r = 20 + 230 * ease(u * 1.2), k = (1 - u) * (1 - u); const q = g2.createLinearGradient(x - r, 0, x + r, 0); q.addColorStop(0, 'rgba(190,160,255,0)'); q.addColorStop(.5, `rgba(240,248,255,${.95 * k})`); q.addColorStop(1, 'rgba(190,160,255,0)'); g2.strokeStyle = q; g2.lineWidth = 1.2 + 3 * k; g2.beginPath(); g2.moveTo(x - r, y); g2.lineTo(x + r, y); g2.stroke(); } }
    }
    const am = o0 && anim[o0.m.id]; if (am && am.lx && am.alpha > .01) for (const [p, c] of [[am.g, '70,185,255'], [am.s, '130,85,255']]) { const y0 = Y(am.e), y1 = Y(p), q = g2.createLinearGradient(0, y0, 0, y1), k = am.fade * am.zone * clamp(am.draw * 2 - 1, 0, 1); q.addColorStop(0, `rgba(${c},0)`); q.addColorStop(1, `rgba(${c},${.2 * k})`); g2.fillStyle = q; g2.fillRect(am.lx, Math.min(y0, y1), am.xR - am.lx, Math.abs(y1 - y0)); }
    // the spine: rising bars are filled, falling bars are hollow
    const w = bodyW(bw), up = '#e9f8ff', dn = '#b9a1ff';
    for (const b of S.bars) { const x = X(b.t + tf / 2); if (x < box.l - bw || x > box.r + bw) continue; const u = b.c >= b.o, c = u ? up : dn, a = Y(Math.max(b.o, b.c)), z = Y(Math.min(b.o, b.c)), h = Math.max(1, z - a); g2.strokeStyle = c; g2.fillStyle = c; g2.lineWidth = bw > 14 ? 1.3 : 1;
      g2.beginPath(); g2.moveTo(x, Y(b.h)); g2.lineTo(x, a); g2.moveTo(x, z); g2.lineTo(x, Y(b.l)); g2.stroke();
      if (u || w < 3) g2.fillRect(x - w / 2, a, w, h); else { g2.fillStyle = '#05040c'; g2.fillRect(x - w / 2, a, w, h); g2.strokeRect(x - w / 2 + .6, a + .6, w - 1.2, Math.max(.4, h - 1.2)); } }
    // plan words in the drawing
    if (o0 && anim[o0.m.id]) { const a = anim[o0.m.id], k = clamp((a.draw - .72) / .25, 0, 1) * (o0.state === 'cancelled' ? 0 : 1), won = o0.state === 'won', late = won ? 1 - clamp((o0.since - HOLD) / GONE, 0, 1) : 1, soon = won ? 1 - ease(o0.since / 90) : 1, xr = Math.min(a.xR, box.r) - 6, xl = (a.lx || 0) + 7, ex = o0.exact, r = Math.abs(o0.entry - o0.stop) * 2; g2.globalAlpha = k;
      if (k > 0) { const up1 = o0.dr > 0 ? -1 : 1; g2.globalAlpha = k * late; text(won ? 'Goal reached' : `Goal ${usd(ex ? o0.m.win : r * 2)}`, won ? xr : xl, Y(a.g) + (won ? -up1 : up1) * 13, '#fff', 600, won ? 'right' : 'left', 14, 1); g2.globalAlpha = k * soon; text(`Risk ${usd(ex ? o0.m.risk : r)}`, xl, Y(a.s) + up1 * 13, '#dccfff', 600, 'left', 14, 1); if (ex) text(`${o0.dr > 0 ? 'Buy' : 'Sell'} ${fmt(o0.entry)}`, xr, Y(a.e) + (o0.dr > 0 ? -12 : 12), '#e9f8ff', 600, 'right', 13, 1);
        if (ex) { g2.strokeStyle = 'rgba(235,248,255,.8)'; g2.lineWidth = 1.2; g2.beginPath(); g2.moveTo(a.xE - 4, Y(a.e)); g2.lineTo(a.xR, Y(a.e)); g2.stroke(); } }
      g2.globalAlpha = 1; }
    // now
    const yl = clamp(Y(S.fine), box.t, box.b), xn = clamp(barC(Math.min(S.T, D.t1 - 1)), box.l, box.r); g2.setLineDash([2, 4]); g2.strokeStyle = 'rgba(190,230,255,.5)'; g2.lineWidth = 1; g2.beginPath(); g2.moveTo(xn, sn(yl)); g2.lineTo(box.r, sn(yl)); g2.stroke(); g2.setLineDash([]); g2.restore();
    if (o0 && o0.exact && o0.state !== 'cancelled') { for (const [p, c, f] of [[o0.target, 'rgba(120,205,255,.24)', '#dff5ff'], [o0.stop, 'rgba(150,110,255,.30)', '#e4d9ff']]) { if (o0.state === 'won' && p === o0.stop) continue; const y = Y(p); if (y > box.t && y < box.b && Math.abs(y - yl) > 20) pill(fmt(p), y, c, f); } }
    pill(fmt(S.price), yl, '#c9efff', '#04121c');
    if (S.read) reader();
  }
  /* press and hold */
  function reader() {
    const tf = G.TF[S.k] * 60, t = S.cam.t + (S.read[0] - box.l) / S.cam.sx, b = S.bars.reduce((a, z) => Math.abs(z.t + tf / 2 - t) < Math.abs(a.t + tf / 2 - t) ? z : a), x = X(b.t + tf / 2), y = clamp(S.read[1], box.t, box.b), p = S.cam.p + (box.b - y) / S.cam.sy, bk = D.day.bucket, row = Math.floor(p / bk) * bk;
    let buy = 0, sell = 0, rb = 0, rs = 0; for (const i of b.parts) { const live = i === b.liveBar; if (!live) for (const c of D.bars[i].cells) { buy += c[1]; sell += c[2]; if (c[0] === row) { rb += c[1]; rs += c[2]; } } else for (let j = D.start[i]; j < D.start[i + 1]; j++) if (D.f32[j * 4 + 2] <= S.T) { const v = D.atom, s = D.f32[j * 4 + 3] > 0, r = D.f32[j * 4] + D.p0 === row; if (s) { buy += v; if (r) rb += v; } else { sell += v; if (r) rs += v; } } }
    g2.strokeStyle = 'rgba(215,236,255,.55)'; g2.lineWidth = 1; g2.beginPath(); g2.moveTo(x, box.t); g2.lineTo(x, box.b); g2.moveTo(box.l, y); g2.lineTo(box.r, y); g2.stroke(); pill(fmt(p), y, '#1b2744', '#fff');
    const r = $('read'), li = (a, z) => `<div class="r"><span>${a}</span><b>${z}</b></div>`; r.hidden = false;
    r.innerHTML = `<b>${hm(b.t)} to ${hm(b.t + tf)} ET</b>${b.live ? ' so far' : ''}` + li('Open', fmt(b.o)) + li('High', fmt(b.h)) + li('Low', fmt(b.l)) + li('Close', fmt(b.c)) + li('Bought', fmt(buy, 0)) + li('Sold', fmt(sell, 0)) + (row + bk > b.l && row <= b.h ? li(`${fmt(row, 0)} to ${fmt(row + bk, 0)}`, `${fmt(rb, 0)} / ${fmt(rs, 0)}`) : '');
    r.style.left = (x < (box.l + box.r) / 2 ? Math.min(x + 18, W - 200) : Math.max(8, x - 200)) + 'px'; r.style.top = clamp(y - 220, box.t + 4, box.b - 190) + 'px';
  }

  /* the plans you can tap */
  let tagKey = ''; function tags(P) {
    const T = $('tags'), show = P.filter(o => o.state !== 'cancelled' && Y(o.level) > box.t + 10 && Y(o.level) < box.b - 8), ys = []; const key = show.map(o => o.m.id).join();
    if (key !== tagKey) { tagKey = key; T.innerHTML = ''; show.forEach(o => { const b = document.createElement('button'); b.textContent = o.m.levelName[0].toUpperCase() + o.m.levelName.slice(1); b.onclick = () => { S.focus = o.m.id; if (anim[o.m.id]) anim[o.m.id].draw = 0; kick(); }; b.dataset.id = o.m.id; T.append(b); }); }
    show.forEach((o, i) => { const b = T.children[i], f = o === P[0]; let y = Y(o.level) + (o.dr > 0 ? 12 : -12); b.style.left = (box.l + 2) + 'px'; b.style.top = y + 'px'; b.className = f ? 'f' : ''; b.style.opacity = ys.some(v => Math.abs(v - y) < 17) ? 0 : f ? 1 : .8; ys.push(y); });
  }

  /* ---- the strip under the chart: the day's price, dragged to scrub */
  function mini() {
    if (!D) return; const c = $('mini'), w = c.clientWidth, h = c.clientHeight, d = Math.min(3, devicePixelRatio || 1); if (!w) return; if (c.width !== Math.round(w * d)) { c.width = Math.round(w * d); c.height = Math.round(h * d); } const x = c.getContext('2d'); x.setTransform(d, 0, 0, d, 0, 0); x.clearRect(0, 0, w, h);
    let lo = 1e9, hi = -1e9; for (const b of D.bars) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); } const f = (S.T - D.t0) / (D.t1 - D.t0), xs = i => 6 + i / D.bars.length * (w - 12), ys = p => h - 8 - (p - lo) / (hi - lo) * (h - 16);
    const line = () => { x.beginPath(); x.moveTo(xs(0), ys(D.bars[0].o)); D.bars.forEach((b, i) => x.lineTo(xs(i + 1), ys(b.c))); x.stroke(); }; x.lineWidth = 1.5; x.strokeStyle = 'rgba(150,180,235,.3)'; line(); x.save(); x.beginPath(); x.rect(0, 0, 6 + f * (w - 12), h); x.clip(); x.strokeStyle = '#a5e2ff'; line(); x.restore();
    const px = 6 + f * (w - 12); x.strokeStyle = 'rgba(200,235,255,.5)'; x.beginPath(); x.moveTo(px, 3); x.lineTo(px, h - 3); x.stroke(); x.fillStyle = '#eefaff'; x.beginPath(); x.arc(px, ys(D.path.at(S.T)), 4.5, 0, 7); x.fill();
  }

  /* ---- clock and story. Time slows while a level is being taken, so the turn can be read */
  function pace(T) {
    const m = D.day.mock.find(m => m.tOn), s = T - D.t0; if (!m) return s < 9000 ? 150 : 800; const a = m.tSwept, z = (m.tHit || m.tEnd);
    if (T < m.tOn0) return 175; if (T < a) return 80; if (T < z + 60) return 44; if (T < z + HOLD) return 62; if (T < z + HOLD + 900) return 260; return 900;
  }
  function step(dt, snap) {
    S.clock += dt; const st = S.story;
    if (st) { st.t += dt;
      if (st.i === 0 && st.t > 3) { st.i = 1; st.t = 0; tf(0); S.mode = 'follow'; }
      else if (st.i === 1) { const u = ease(st.t / 2.9); S.T = lerp(D.t1, D.t0 + 1, u); if (st.t >= 2.9) { st.i = 2; S.playing = true; } }
    }
    const want = S.playing ? pace(S.T) : 0; S.speed = lerp(S.speed, want, 1 - Math.exp(-dt * 5)); S.fall = Math.max(.01, S.speed * .62);
    if (S.playing) { S.T += S.speed * dt; if (S.T >= D.t1) { S.T = D.t1; S.playing = false; if (st) { S.story = null; S.mode = 'day'; tf(2); } } playIcon(); }
    S.price = Math.round(D.path.at(S.T) * 4) / 4; S.fine = D.path.at(S.T); S.bars = G.barsAt(D, G.TF[S.k], S.T); if (!S.bars.length) S.bars = [{ t: Math.floor(D.t0 / (G.TF[S.k] * 60)) * G.TF[S.k] * 60, o: S.price, h: S.price, l: S.price, c: S.price, parts: [0], liveBar: 0, live: true }];
    const P = S.P = plans(); moveCam(dt, S.mode === 'follow' ? P[0] : null, snap); pack(dt, snap); animate(P, dt); return P;
  }
  function uniforms() {
    const c = S.cam, k = L => [L.k, L.K, L.m, Math.max(1, bright[L.k])]; let sw = [0, 0, 0, 1], tu = [0, 0, 0, 0];
    for (const m of D.day.mock) if (m.tSwept && S.T >= m.tSwept - S.fall) { const z = m.tReclaim || m.tEnd; if (S.T > z + 400 || (sw[1] && m.tSwept < sw[0] + D.t0)) continue; const dr = m.side === 'long' ? 1 : -1; sw = [m.tSwept - D.t0, Math.max(z, m.tSwept + 300) - D.t0, m.level - D.p0, dr]; tu = m.tReclaim ? [barC(m.tReclaim - 60), Y(D.path.at(m.tReclaim)), clamp((S.T - m.tReclaim) / 95, 0, 1), 1] : tu; }
    return { uCam: [c.t - D.t0, c.sx, c.p - D.p0, c.sy], uBox: [box.l, box.t, box.r, box.b], uLa: k(LA), uLb: k(LB), uFit: [LA, LB].map(L => Math.max(1, G.TF[L.k] * 30 * c.sx - S.gap - 1.2)), uMix: mix, uT: S.T - D.t0, uFall: S.fall, uBucket: D.day.bucket, uGap: S.gap, uTf0: D.t0 % 3600, uDim: S.P[0] && S.P[0].exact ? .9 : 1, uGrow: 1, uSw: sw, uTurn: tu };
  }
  function render() {
    const u = uniforms(), n = D.bars.length, b0 = clamp(Math.floor((S.cam.t - D.t0) / 300) - 14, 0, n), b1 = clamp(Math.ceil((Math.min(S.cam.t + (box.r - box.l) / S.cam.sx, S.T + S.fall) - D.t0) / 300) + 14, b0, n), last = clamp(Math.floor((S.T + S.fall - D.t0) / 300) + 1, 0, n);
    const ms = Object.values(anim).map(mockUniforms); S.range = [D.start[b0], D.start[Math.max(b0, Math.min(b1, last))]]; S.u = u;
    R.draw(D, u, S.range, ms, { uBrain: brainXY, uClock: S.clock, uAlpha: 1, uX: [0, 0, 0, 0], uY: [0, 0, 0, 0], uE: [0, 0], uBox: [0, 0, W, HH] });
    drawInk(S.P); tags(S.P); words(S.P[0]); mini(); const a = fmt(S.price); if ($('px').textContent !== a) $('px').textContent = a;
    const end = S.T >= D.t1 - 1, sub = end ? `NQ closed. ${dayName(D.day.day)}, recorded to ${hm(D.t1)} PM ET` : `NQ replay, ${dayName(D.day.day)}, ${hm(S.T)} ET`; if ($('sub').textContent !== sub) $('sub').textContent = sub; if (document.activeElement !== $('scrub') || S.playing) $('scrub').value = (S.T - D.t0) / (D.t1 - D.t0) * 1000;
  }
  let lastT = 0, slow = 0, fast = 0, need = true; const kick = () => { need = true; };
  function frame(now) {
    requestAnimationFrame(frame); const raw = (now - lastT) / 1000; lastT = now; if (!D || S.frozen) return; const dt = Math.min(.05, raw);
    if (still && !need) return; need = false; if (document.hidden) return;
    if (raw < .2) { if (raw > .024) slow++; else slow = Math.max(0, slow - .5); if (slow > 50 && !still) { slow = 0; if (cap > 1.5) { cap = 1.5; layout(); } else if (R.bloom) R.setBloom(false); else if (cap > 1) { cap = 1; layout(); } } }
    step(still ? .5 : dt, still); render();
  }

  /* ---- hands */
  function tf(k) { S.k = k; S.manual = false; $('tf').querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-checked', i === k)); kick(); }
  function playIcon() { const d = S.playing ? 'M6 4.5h4.2v15H6zM13.8 4.5H18v15h-4.2z' : 'M7 4.5v15l12-7.5z', p = $('playp'); if (p.getAttribute('d') !== d) { p.setAttribute('d', d); $('play').setAttribute('aria-label', S.playing ? 'Pause' : 'Play'); } }
  function useDay(k) { D = load(k); S.cam = null; S.manual = false; S.focus = null; for (const a in anim) delete anim[a]; $('day').querySelectorAll('button').forEach(b => b.setAttribute('aria-checked', b.dataset.d === k)); mini(); kick(); }
  const own = () => { if (S.story) { S.story = null; } };
  dayKeys.forEach(k => { const b = document.createElement('button'); b.dataset.d = k; b.setAttribute('role', 'radio'); b.textContent = dayName(k).replace(/ \w+ /, ' '); b.onclick = () => { own(); S.playing = false; useDay(k); S.T = D.t1; S.mode = 'day'; tf(2); settle(1); playIcon(); }; $('day').append(b); });
  $('tf').onclick = e => { const b = e.target.closest('button'); if (b) { own(); tf(+b.dataset.k); } };
  $('play').onclick = () => { own(); if (S.T >= D.t1 - 1) S.T = D.t0 + 1; S.playing = !S.playing; S.mode = 'follow'; if (S.playing) S.manual = false; playIcon(); kick(); };
  $('scrub').oninput = e => { own(); S.playing = false; S.mode = 'follow'; S.T = lerp(D.t0 + 1, D.t1, e.target.value / 1000); playIcon(); kick(); };
  $('legend').onclick = () => { const h = $('how'); h.hidden = !h.hidden; $('legend').setAttribute('aria-expanded', !h.hidden); }; $('how').onclick = () => { $('how').hidden = true; };
  const pts = new Map(); let hold = 0, tapT = 0, tapXY = null, moved = 0, pin = null;
  const inBox = (x, y) => y > box.t - 10 && y < box.b + 20;
  ink.addEventListener('pointerdown', e => { if (!inBox(e.clientX, e.clientY)) return; ink.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; clearTimeout(hold); $('how').hidden = true;
    if (pts.size === 1) hold = setTimeout(() => { if (pts.size === 1 && moved < 8) { S.read = [...pts.values()][0]; kick(); } }, 330); else { S.read = null; $('read').hidden = true; pin = null; } });
  ink.addEventListener('pointermove', e => { const p = pts.get(e.pointerId); if (!p) { return; } const n = [e.clientX, e.clientY], dx = n[0] - p[0], dy = n[1] - p[1]; moved += Math.hypot(dx, dy); pts.set(e.pointerId, n); kick(); if (S.read) { S.read = n; return; } if (moved < 5) return; const c = S.cam;
    if (pts.size === 1) { S.manual = true; c.t -= dx / c.sx; c.p += dy / c.sy; bound(); }
    else if (pts.size === 2) { S.manual = true; const [a, b] = [...pts.values()], w = Math.max(24, Math.abs(a[0] - b[0])), h = Math.max(24, Math.abs(a[1] - b[1])), cx = (a[0] + b[0]) / 2, cy = (a[1] + b[1]) / 2; if (pin) { const f = Math.hypot(a[0] - b[0], a[1] - b[1]) / pin.d; zoom(cx, cy, f, f); c.t -= (cx - pin.cx) / c.sx; c.p += (cy - pin.cy) / c.sy; bound(); } pin = { d: Math.max(20, Math.hypot(a[0] - b[0], a[1] - b[1])), cx, cy }; } });
  const up = e => { if (!pts.delete(e.pointerId)) return; clearTimeout(hold); pin = null; if (S.read) { S.read = null; $('read').hidden = true; kick(); return; } if (moved < 8 && e.type === 'pointerup') { const n = performance.now(); if (n - tapT < 320 && Math.hypot(e.clientX - tapXY[0], e.clientY - tapXY[1]) < 30) { S.manual = false; if (!S.playing && !S.story) S.mode = S.mode === 'day' ? 'follow' : 'day'; tapT = 0; kick(); } else { tapT = n; tapXY = [e.clientX, e.clientY]; } } };
  ink.addEventListener('pointerup', up); ink.addEventListener('pointercancel', up);
  function zoom(x, y, fx, fy) { const c = S.cam, t = c.t + (x - box.l) / c.sx, p = c.p + (box.b - y) / c.sy; c.sx = clamp(c.sx * fx, .008, 1.6); c.sy = clamp(c.sy * fy, .5, 80); c.t = t - (x - box.l) / c.sx; c.p = p - (box.b - y) / c.sy; }
  function bound() { const c = S.cam, w = (box.r - box.l) / c.sx, h = (box.b - box.t) / c.sy; c.t = clamp(c.t, D.t0 - w * .8, D.t1 - w * .2); const s = S.price; c.p = clamp(c.p, s - 900, s + 900 - h * .1); }
  ink.addEventListener('wheel', e => { if (!inBox(e.clientX, e.clientY)) return; e.preventDefault(); own(); S.manual = true; const f = Math.exp(-e.deltaY * .0016); zoom(e.clientX, e.clientY, f, e.shiftKey ? 1 : f); bound(); kick(); }, { passive: false });
  addEventListener('keydown', e => { if (e.key === ' ' && e.target === document.body) { $('play').click(); e.preventDefault(); } }); addEventListener('resize', () => { layout(); S.cam = null; kick(); });

  /* ---- states */
  function settle(n = 90) { step(1 / 30, true); for (let i = 0; i < n; i++) step(1 / 30, false); if (!S.manual) { moveCam(0, S.mode === 'follow' ? S.P[0] : null, true); pack(9, true); } kick(); }
  const at = (h, m, s = 0) => D.t0 - 34200 + h * 3600 + m * 60 + s;
  function set(s) {
    S.story = null; S.playing = false; S.speed = 0; S.read = null; $('read').hidden = true; if (D) for (const a in anim) delete anim[a]; const A = dayKeys[0];
    if (s === 'calm') { useDay(dayKeys[1]); S.T = D.t1; S.mode = 'day'; tf(2); }
    else if (s === 'wide') { useDay(A); S.T = D.t1; S.mode = 'day'; tf(0); }
    else { useDay(A); S.mode = 'follow'; tf(0); S.T = s === 'on' ? at(10, 16, 40) : s === 'won' ? at(10, 19, 10) : at(10, 13, 48); }
    settle(); playIcon();
  }
  function story() { useDay(dayKeys[0]); S.T = D.t1; S.mode = 'day'; tf(2); settle(4); S.story = { i: 0, t: 0 }; }
  window.look = { set, story, S, step, render, freeze: v => { S.frozen = v; }, probe: () => { render(); const [a, b] = S.range, o = R.probe(D, S.u, a, b - a); return { a, b, o, D, X, Y, LB, box }; }, seek: t => { S.T = t; settle(); }, finish: R.finish, day: () => D, tf };
  layout(); const want = Q.get('s'); if (still) set(want || 'plan'); else if (want) set(want); else story(); playIcon(); requestAnimationFrame(frame);
})();
