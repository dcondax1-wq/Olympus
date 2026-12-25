/* The page: the film's clock, fingers, words and the strip. window.look = { set(state), ready, state() } */
(function () {
  'use strict';
  const $ = (i) => document.getElementById(i), Q = new URLSearchParams(location.search), D = window.FILM_DATA, F = window.FilmModel, Dir = window.FilmDirector, { clock, fp, fp2, fn, pts } = F;
  const STATE = Object.assign({}, D.plan), P = PLANNER.open(STATE, { pause: { from: '2026-12-22', until: '2027-01-05' } }), BADGE = 'Mock-up. Trading is off.';
  const still = Q.get('s') === 'still' || Q.has('still') || matchMedia('(prefers-reduced-motion: reduce)').matches, keys = Object.keys(D.days);
  const glc = $('gl'), inkc = $('ink'), g = inkc.getContext('2d'), stripc = $('strip'), sg = stripc.getContext('2d'), S = FilmStage.Stage(glc);
  const models = {}; let M, scenes, len, lay, dpr = 1;
  const A = { f: 0, play: false, mode: 'film', s: 1, sTo: 1, mix: 1, scene: -1, view: null, to: null, vel: 0, hair: null, pick: 0, words: '', dirty: true };   // f = film second
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), mixn = (a, b, u) => a + (b - a) * u, smooth = (u) => u * u * (3 - 2 * u);

  function layout() {
    if (!$('px').textContent) $('px').textContent = $('when').textContent = '0'; const W = innerWidth, H = innerHeight, cs = getComputedStyle($('bar')), head = $('when').getBoundingClientRect().bottom, barTop = $('bar').getBoundingClientRect().top, wide = W >= 900, capH = wide ? 178 : 164, cap = barTop - capH - 4;
    dpr = Math.min(2, window.devicePixelRatio || 1) * (A.q || 1); const R = W - (wide ? 132 : 106), top = head + (wide ? 34 : 30), floor = clamp((cap - top) * 0.2, 74, 170), bot = cap - 12 - floor - 24;
    lay = { W, H, box: [wide ? 30 : 10, top, R, bot], floor, D: wide ? 1500 : 880, inset: wide ? 190 : 46, prof: wide ? 210 : 74, names: wide ? 8 : 5, gx: W - (wide ? 34 : 6), cap };
    $('cap').style.top = $('reader').style.top = cap + 'px'; S.resize(W, H, dpr); const d2 = Math.min(3, window.devicePixelRatio || 1); inkc.width = W * d2; inkc.height = H * d2; lay.d2 = d2; const r = stripc.getBoundingClientRect(); stripc.width = r.width * d2; stripc.height = r.height * d2; lay.sw = r.width; lay.pps = wide ? 26 : 21; thumbs = {}; A.dirty = true;
  }
  let thumbs = {};
  function load(day) { M = models[day] || (models[day] = F.open(day, D, P)); if (!M.scenes) M.scenes = Dir.scenes(M); scenes = M.scenes; len = Dir.length(scenes); thumbs = {}; $('day').textContent = M.tag; A.scene = -1; }
  const sceneAt = (f) => { let k = 0; while (k < scenes.length - 1 && f >= scenes[k + 1].start) k++; return k; };
  function shotView(x, s) { const u = clamp(s / x.dur, 0, 1), e = mixn(u, smooth(u), 0.65), a = x.a, b = x.b, ca = (a.w0 + a.w1) / 2, cb = (b.w0 + b.w1) / 2, w = Math.exp(mixn(Math.log(a.w1 - a.w0), Math.log(b.w1 - b.w0), e)), c = mixn(ca, cb, e), h = Math.exp(mixn(Math.log(a.p1 - a.p0), Math.log(b.p1 - b.p0), e)), p = mixn((a.p0 + a.p1) / 2, (b.p0 + b.p1) / 2, e);
    return { w0: c - w / 2, w1: c + w / 2, p0: p - h / 2, p1: p + h / 2, yaw: mixn(a.yaw, b.yaw, e), pitch: mixn(a.pitch, b.pitch, e), roll: mixn(a.roll, b.roll, e), s: b.flat ? 1 - smooth(clamp((u - 0.35) / 0.6, 0, 1)) : 1 }; }
  const now = () => { const x = scenes[A.scene < 0 ? 0 : A.scene]; return Dir.timeAt(x, A.f - x.start); };
  /** the price span that shows every bar in the window (and a plan that is on) */
  function fit(v, T, plan) { const a = M.idx(Math.max(M.t0, v.w0)), z = M.idx(Math.min(T - 1, v.w1)); let lo = 1e9, hi = -1e9; for (let i = Math.min(a, z); i <= z; i++) { if (M.H[i] > hi) hi = M.H[i]; if (M.L[i] < lo) lo = M.L[i]; } if (plan && plan.odds && v.w1 > plan.t0 && v.w0 < (plan.tEnd || T)) { const w = hi - lo + 60; for (const p of [plan.stop, plan.target]) if (p != null && p > lo - w && p < hi + w) { lo = Math.min(lo, p); hi = Math.max(hi, p); } } if (hi - lo < 8) { hi += 4; lo -= 4; } return [lo, hi]; }
  function active(T) { const rank = { on: 0, won: 1, lost: 1, close: 2, waiting: 3, cancelled: 9 }; return M.plans(T).filter((m) => m.state !== 'cancelled' && (!m.tEnd || T - m.tEnd < 1800)).sort((a, b) => rank[a.state] - rank[b.state] || Math.abs(a.px - M.px(T)) - Math.abs(b.px - M.px(T))); }
  function planAt(T) { if (A.mode === 'film') { const x = scenes[A.scene]; return x.plan ? M.plans(T).find((m) => m.id === x.plan) || null : null; } const a = active(T); if (a.length) return a[A.pick % a.length]; const v = A.to || A.view; if (!v || v.w1 - v.w0 > 18000) return null; const old = M.plans(T).filter((m) => m.tOn && m.tOn < v.w1 && m.tEnd > v.w0); return old[old.length - 1] || null; }   // zoomed into the past: the trade that was there

  function setWords(T, plan) {
    const x = scenes[A.scene]; let t, s, m = '';
    if (A.mode === 'film') { t = x.title; s = Dir.words(x, T); } else { const w = M.matter(T).split(/(?<=\.) /); t = w[0]; s = w.slice(1).join(' '); if (plan) s = plan.when; }
    if (plan) { const n = A.mode === 'film' ? 1 : active(T).length; m = `${plan.odds && plan.odds.ok === false ? plan.odds.text + ' ' : plan.odds ? (plan.odds.text || '').replace(/ Each \$1.*/, '') + (plan.hist && plan.hist.n >= 30 ? ` About ${plan.hist.avg < 0 ? '-' : ''}$${fn(plan.hist.avg)} a trade after costs. ` : ' ') : ''}<b>${BADGE}${n > 1 ? ` ${n} plans: tap the chart to change.` : ''}</b>`; }
    else if (A.mode !== 'film' && !M.news.length) m = 'No big news on file for this day.'; else if (A.mode !== 'film') m = 'News that day: ' + M.news.map((e) => clock(e.t) + ' ' + e.title.replace(/\s*\(.*\)/, '')).slice(0, 2).join(', ') + '.';
    const key = t + '|' + s + '|' + m; if (key === A.words) return; const first = !A.words || still || A.mode !== 'film'; A.words = key; const c = $('cap'), put = () => { $('title').textContent = t; $('say').textContent = s; $('small').innerHTML = m; c.classList.remove('out'); }; c.classList.toggle('free', A.mode !== 'film'); clearTimeout(A.wt); if (first) put(); else { c.classList.add('out'); A.wt = setTimeout(put, 130); }
  }
  function drawStrip() {
    const d = lay.d2, W = lay.sw, H = 60, gate = Math.round(W * 0.38), x0 = gate - A.f * lay.pps; sg.setTransform(d, 0, 0, d, 0, 0); sg.clearRect(0, 0, W, H);
    scenes.forEach((x, k) => { const a = x0 + x.start * lay.pps + 1.5, w = x.dur * lay.pps - 3; if (a > W || a + w < 0) return; const id = k; let th = thumbs[id];
      if (!th) { th = thumbs[id] = document.createElement('canvas'); th.width = w * d; th.height = 52 * d; const c = th.getContext('2d'); c.scale(d, d); c.fillStyle = '#0a1019'; c.fillRect(0, 0, w, 52); const v = x.key === 'end' ? x.a : x.b, span = v.w1 - v.w0, tf = [60, 300, 900, 1800, 3600].find((q) => q / span * w >= 3) || 3600, h = v.p1 - v.p0, Y = (p) => 48 - (p - v.p0) / h * 28;
        for (const b of M.bars(tf)) { if (b.t < v.w0 || b.t > Math.min(v.w1, x.T1 - 1)) continue; const X = (b.t + tf / 2 - v.w0) / span * w, up = b.c >= b.o, q = tf / span * w * 0.34; c.fillStyle = up ? '#8fd2ff' : '#9a74f5'; c.fillRect(X - 0.4, Y(b.h), 0.8, Math.max(0.8, Y(b.l) - Y(b.h))); c.fillRect(X - q, Math.min(Y(b.o), Y(b.c)), q * 2, Math.max(1, Math.abs(Y(b.o) - Y(b.c)))); }
        c.fillStyle = '#c3cfdf'; c.font = '500 13px -apple-system,Inter,sans-serif'; c.fillText(x.key === 'day' ? 'The day' : clock(x.at).replace(/ [AP]M/, (m) => (w > 74 ? m : '')), 6, 14); }
      sg.globalAlpha = k === A.scene ? 1 : 0.7; sg.drawImage(th, a, 4, w, 52); sg.globalAlpha = 1; if (k === A.scene) { sg.strokeStyle = '#a5dcff'; sg.lineWidth = 1; sg.strokeRect(a + 0.5, 4.5, w - 1, 51); } });
    sg.fillStyle = '#fff'; sg.fillRect(gate - 1, 0, 2, H);
  }
  function frame(dt) {
    if (A.play) { A.f += dt; if (A.f >= len) { A.f = len - 1e-4; takeOver(true); } }
    const k = sceneAt(A.f); let cut = false; if (k !== A.scene) { cut = A.scene >= 0 && A.play; A.scene = k; if (cut) { S.hold(); A.mix = 0; } }
    if (A.mix < 1) A.mix = Math.min(1, A.mix + dt / 0.42);
    const x = scenes[A.scene], T = A.play || A.mode === 'film' ? now() : Math.round(now() / 60) * 60, plan = planAt(T);
    let V;
    if (A.mode === 'film') { V = shotView(x, A.f - x.start); V.s *= A.s; A.view = V; }
    else { V = A.view; const q = 1 - Math.exp(-dt * 11); if (A.to) for (const n of ['w0', 'w1', 'p0', 'p1']) V[n] = still ? A.to[n] : Math.abs(A.to[n] - V[n]) < 1e-3 * (A.to.w1 - A.to.w0) * (n[0] === 'p' ? 0.001 : 1) ? A.to[n] : mixn(V[n], A.to[n], q); V.s = Math.max(0, V.s - (still ? 1 : dt / 0.75) * 1); A.flat = V.s; }
    const Vd = A.mode === 'film' ? V : Object.assign({}, V, { s: smooth(V.s) });
    g.setTransform(lay.d2, 0, 0, lay.d2, 0, 0); g.clearRect(0, 0, lay.W, lay.H); S.last = null;
    const key = plan ? plan.id + (plan.tOn || plan.odds ? 1 : 0) : ''; if (key !== A.pk) { A.pk = key; A.pa = still ? 1 : 0; } A.pa = Math.min(1, (A.pa || 0) + dt / 0.9);
    const E = FilmSet.build({ S, g, M, V: Vd, T, lay, plan, level: A.mode === 'film' ? x.level : null, open: smooth(A.pa), lamp: A.mode === 'film' && x.key === 'day' ? M.t0 + (M.end - M.t0) * Math.min(1, 0.06 + 0.94 * smooth(clamp((A.f - x.start) / x.dur / 0.72, 0, 1))) : null, hair: A.hair, snap: cut || still, ink: smooth(A.mix) }); A.E = E; A.T = T;
    const at = E.nowAt; S.draw({ M: E.cam.M, box: lay.box, lens: [Vd.s, at[2], 11 * Vd.s, E.cam.k], now: [E.nx, E.ny, mixn(0.80, 0.52, Vd.s), lay.W * 0.42], clip: [lay.box[2] + 1, lay.cap - 2, 0], at: [at[0] / lay.W, 1 - at[1] / lay.H], rays: 0.95 * Vd.s, bloom: 0.32 + 0.22 * Vd.s, grain: still ? 0 : 0.045 * Vd.s, mix: smooth(A.mix) });
    const px = fp2(M.px(T)); if ($('px').textContent !== px) $('px').textContent = px; const w = M.tag.slice(0, 3) + ', ' + clock(T) + ' New York'; if ($('when').textContent !== w) $('when').textContent = w;
    setWords(T, plan); drawStrip();
    const moving = A.play || A.mix < 1 || A.pa < 1 || (A.mode === 'explore' && (V.s > 0 || (A.to && ['w0', 'w1', 'p0', 'p1'].some((n) => V[n] !== A.to[n])))) || Math.abs(A.vel) > 1; return moving;
  }
  let raf = 0, last = 0, slow = 0; function kick() { if (!raf && !document.hidden) { last = 0; raf = requestAnimationFrame(loop); } }
  function loop(t) { raf = 0; const dt = last ? Math.min(0.05, (t - last) / 1000) : 0.016; if (last && t - last > 24) slow++; else slow = Math.max(0, slow - 0.5); last = t; if (slow > 40 && (A.q || 1) > 0.6) { A.q = (A.q || 1) * 0.82; slow = 0; layout(); }
    if (Math.abs(A.vel) > 1 && A.to && !ptr.size) { pan(A.vel * dt); A.vel *= Math.exp(-dt * 4.2); } const more = frame(dt); if (more) raf = requestAnimationFrame(loop); }
  // ---- film and hands
  const ICO = { play: 'M7 4.5v15l12.5-7.5z', pause: 'M6.5 4.5h4v15h-4zM13.5 4.5h4v15h-4z' };
  function play(on) { if (on) { if (A.f >= len - 0.01) A.f = 0; A.mode = 'film'; A.s = 1; A.hair = null; showReader(null); A.pick = 0; } A.play = on; $('ico').setAttribute('d', on ? ICO.pause : ICO.play); $('play').setAttribute('aria-label', on ? 'Pause' : 'Play the film'); kick(); }
  function takeOver(end) { if (A.mode === 'explore') return; A.play = false; A.mode = 'explore'; A.vel = 0; const v = A.view || shotView(scenes[A.scene], 0); A.view = v; A.to = { w0: v.w0, w1: v.w1 }; if (end) { A.to.w0 = M.t0; A.to.w1 = M.end + (M.end - M.t0) * 0.05; } refit(); $('ico').setAttribute('d', ICO.play); $('play').setAttribute('aria-label', 'Play the film'); kick(); }
  function refit() { const T = Math.round(now() / 60) * 60, p = fit(A.to, T, planAt(T)); A.to.p0 = p[0]; A.to.p1 = p[1]; }
  function bound() { const v = A.to, mx = (M.end - M.t0) * 1.12, w = clamp(v.w1 - v.w0, 600, mx), c = (v.w0 + v.w1) / 2; v.w0 = c - w / 2; v.w1 = c + w / 2; const lo = M.t0 - w * 0.3, hi = Math.max(now(), M.t0 + 3600) + w * 0.5; if (v.w0 < lo) { v.w1 += lo - v.w0; v.w0 = lo; } if (v.w1 > hi && hi - w > lo) { v.w0 += hi - v.w1; v.w1 = hi; } }
  function pan(dx) { const d = dx / (lay.box[2] - lay.box[0]) * (A.to.w1 - A.to.w0); A.to.w0 -= d; A.to.w1 -= d; bound(); refit(); A.view.w0 = A.to.w0; A.view.w1 = A.to.w1; }
  function zoom(q, x) { const v = A.to, c = v.w0 + (x - lay.box[0]) / (lay.box[2] - lay.box[0]) * (v.w1 - v.w0); v.w0 = c - (c - v.w0) / q; v.w1 = c + (v.w1 - c) / q; bound(); refit(); A.view.w0 = v.w0; A.view.w1 = v.w1; }
  function fitDay() { const T = now(); A.to.w0 = M.t0; A.to.w1 = Math.max(M.t0 + 3600, T) + (T - M.t0) * 0.05; bound(); refit(); kick(); }
  function hold(x, y) { const E = A.E, tf = FilmSet.lod(E.pps).tf, t = clamp(E.t(x), M.t0, Math.min(A.T, M.end) - 1), p = Math.round(E.p(clamp(y, lay.box[1], lay.box[3])) * 4) / 4, r = M.read(tf, t, p, A.T), b = r.bar, wx = E.X(b.t + tf / 2); A.hair = { x: wx, wx, y: E.Y(p), p }; showReader(r, tf); kick(); }
  function brief(m) { const e = fp(m.about ? Math.round(m.entry) : m.entry == null ? m.px : m.entry), L = m.side === 'long'; return m.state === 'on' ? `in, ${L ? 'bought' : 'sold'} at ${e}, $${fn(m.risk)} at risk for $${fn(m.win)}.` : m.state === 'won' || m.state === 'lost' ? m.when : m.state === 'cancelled' ? 'no trade.' : `waiting to ${L ? 'buy' : 'sell'} near ${e}${m.odds ? `, $${fn(m.risk)} at risk for $${fn(m.win)}` : ''}.`; }
  function showReader(r, tf) { const el = $('reader'); el.hidden = !r; $('cap').style.visibility = r ? 'hidden' : ''; if (!r) return; const b = r.bar, a = [[clock(b.t), tf === 300 ? '5 min bar' : tf === 900 ? '15 min bar' : '1 hour bar'], ['Open', fp2(b.o)], ['High', fp2(b.h)], ['Low', fp2(b.l)], ['Close', fp2(b.c)], ['Contracts', fn(b.v)], ['Bought', b.buy == null ? 'no record' : fn(b.buy)], ['Sold', b.sell == null ? 'no record' : fn(b.sell)]];
    const pl = r.plans.filter((m) => m.state !== 'cancelled' || r.at - (m.tEnd || 0) < 600), m = pl[pl.length - 1]; let h = a.map((q) => `<div><dt>${q[0]}</dt><dd>${q[1]}</dd></div>`).join(''); h += `<div class="w"><dt>Your finger is at ${fp2(r.px)}</dt><dd>${r.level ? `${pts(r.gap)} ${r.gap > 0 ? 'under' : 'above'} ${r.level.name} (${fp(r.level.px)}). ` : ''}${m ? 'ATLAS then: ' + brief(m) : 'ATLAS had no plan here.'}</dd></div>`; el.innerHTML = h; }
  const ptr = new Map(); let g0 = null, lastTap = 0, holdT = 0;
  glc.addEventListener('pointerdown', (e) => { if (!$('days').hidden) { $('days').hidden = true; return; } glc.setPointerCapture(e.pointerId); ptr.set(e.pointerId, { x: e.clientX, y: e.clientY }); A.vel = 0; clearTimeout(holdT);
    g0 = { x: e.clientX, y: e.clientY, moved: false, t: performance.now(), film: A.mode === 'film' }; if (ptr.size === 1) holdT = setTimeout(() => { if (g0 && !g0.moved && ptr.size === 1) { takeOver(); A.view.s = 0; frame(0); g0.hold = true; hold(g0.x, g0.y); } }, 330); });
  glc.addEventListener('pointermove', (e) => { const p = ptr.get(e.pointerId); if (!p || !g0) return; const x = e.clientX, y = e.clientY; if (!g0.moved && Math.hypot(x - g0.x, y - g0.y) < 7 && ptr.size < 2) return; if (g0.hold && ptr.size === 1) { hold(x, y); return; } if (!g0.moved) { g0.moved = true; clearTimeout(holdT); takeOver(); }
    if (ptr.size === 2) { const o = [...ptr.values()], before = Math.hypot(o[0].x - o[1].x, o[0].y - o[1].y), mx = (o[0].x + o[1].x) / 2; p.x = x; p.y = y; const after = Math.hypot(o[0].x - o[1].x, o[0].y - o[1].y), m2 = (o[0].x + o[1].x) / 2; zoom(after / Math.max(20, before), m2); pan(m2 - mx); }
    else { const dx = x - p.x, n = performance.now(); A.vel = A.vel * 0.6 + dx / Math.max(4, n - (p.t || n - 16)) * 1000 * 0.4; p.t = n; p.x = x; p.y = y; pan(dx); } kick(); });
  const up = (e) => { if (!ptr.delete(e.pointerId) || !g0) return; clearTimeout(holdT); if (ptr.size) { g0.moved = true; A.vel = 0; return; } const n = performance.now(); if (g0.hold) { A.hair = null; showReader(null); } else if (!g0.moved) { A.vel = 0; if (n - lastTap < 320) { takeOver(); fitDay(); lastTap = 0; } else { lastTap = n; if (g0.film && A.play) takeOver(); else if (!g0.film) tap(e.clientX, e.clientY); } } else if (n - (ptr.t || 0) > 0 && Math.abs(A.vel) < 60) A.vel = 0; g0 = null; kick(); };
  glc.addEventListener('pointerup', up); glc.addEventListener('pointercancel', up);
  function tap(x, y) { const a = active(A.T); if (a.length < 2) return; let b = 0, bd = 1e9; a.forEach((m, i) => { const d = Math.abs(A.E.Y(m.px) - y); if (i !== A.pick % a.length && d < bd) { bd = d; b = i; } }); A.pick = b; refit(); }
  glc.addEventListener('wheel', (e) => { e.preventDefault(); takeOver(); if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) pan(-e.deltaX); else zoom(Math.exp(-e.deltaY * 0.0022), e.clientX); kick(); }, { passive: false });
  let sd = null; stripc.addEventListener('pointerdown', (e) => { stripc.setPointerCapture(e.pointerId); sd = { x: e.clientX, f: A.f, was: A.play, moved: false }; });
  stripc.addEventListener('pointermove', (e) => { if (!sd) return; const dx = e.clientX - sd.x; if (!sd.moved && Math.abs(dx) < 5) return; sd.moved = true; seek(sd.f - dx / lay.pps); });
  const su = (e) => { if (!sd) return; if (!sd.moved && e.type === 'pointerup') { const r = stripc.getBoundingClientRect(), f = A.f + (e.clientX - r.left - Math.round(lay.sw * 0.38)) / lay.pps; if (f >= 0 && f < len) { const k = sceneAt(f); if (A.play) { S.hold(); A.mix = 0; } seek(scenes[k].start + 0.001); if (sd.was || A.mode === 'explore') play(!still); } } else if (sd.was) play(true); sd = null; };
  stripc.addEventListener('pointerup', su); stripc.addEventListener('pointercancel', su);
  stripc.addEventListener('keydown', (e) => { const k = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (k) { seek(A.f + k); e.preventDefault(); } });
  function seek(f) { A.f = clamp(f, 0, len - 1e-4); A.play = false; A.mode = 'film'; A.s = 1; A.hair = null; showReader(null); A.mix = Math.max(A.mix, 0.99); $('ico').setAttribute('d', ICO.play); kick(); }
  $('play').onclick = () => { if (A.play) takeOver(); else play(true); };
  function result(d) { const m = models[d] || (models[d] = F.open(d, D, P)), a = m.plans(m.end).filter((x) => x.tOn), w = a.filter((x) => x.state === 'won').length, l = a.filter((x) => x.state === 'lost').length, u = a.reduce((q, x) => q + (x.usd || 0), 0); return a.length ? `${w ? w + ' plan' + (w > 1 ? 's' : '') + ' won' : ''}${w && l ? ', ' : ''}${l ? (w ? l : l + ' plan' + (l > 1 ? 's' : '')) + ' lost' : ''}: ${u < 0 ? '-' : '+'}$${fn(u)} on one micro` : 'ATLAS found no trade'; }
  $('day').onclick = () => { const el = $('days'); if (el.hidden) { el.innerHTML = keys.map((d) => { const m = models[d] || (models[d] = F.open(d, D, P)); return `<button data-d="${d}" aria-current="${d === M.day}"><b>${m.title}</b><span>${result(d)}</span></button>`; }).join(''); el.hidden = false; el.querySelector('button').focus({ preventScroll: true }); } else el.hidden = true; };
  $('days').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; $('days').hidden = true; set({ day: b.dataset.d, f: 0, play: !still }); };
  addEventListener('keydown', (e) => { if (e.key === 'Escape') $('days').hidden = true; if (e.key === ' ' && e.target === document.body) { $('play').click(); e.preventDefault(); } });
  /** look.set('still' | 'plan' | 'result' | ... a scene's key) or look.set({ day, f, scene, at (0..1 inside the scene), play, flat, w0, w1 }) */
  function set(st) {
    if (typeof st === 'string') st = st === 'still' || st === 'calm' ? { f: 4.6 } : st === 'film' ? { f: 0, play: true } : { scene: st, at: 0.8 };
    if (st.day && st.day !== M.day) load(st.day); let f = st.f == null ? A.f : st.f; if (st.scene) { const n = st.scene.split('.'), a = scenes.filter((x) => x.key === n[0]), x = a[+n[1] || 0]; if (x) f = x.start + x.dur * (st.at == null ? 0.8 : st.at); }
    A.words = ''; A.pk = null; seek(f); A.mix = 1; A.scene = sceneAt(A.f); if (st.flat) { frame(0.001); takeOver(); A.view.s = 0; if (st.w0 != null) { A.to.w0 = st.w0; A.to.w1 = st.w1; refit(); } Object.assign(A.view, A.to); } if (st.play) play(true); frame(1); A.pa = 1; frame(0.02); if (!A.play) kick(); }
  addEventListener('resize', () => { layout(); kick(); }); document.addEventListener('visibilitychange', () => { if (!document.hidden) kick(); }); S.onback = kick;
  window.look = { set, state: () => ({ day: M.day, f: A.f, len, play: A.play, mode: A.mode, scene: scenes[A.scene].key, T: A.T, scenes: scenes.map((x) => [x.key, x.title, +x.start.toFixed(2)]) }), _: { A, get M() { return M; }, get lay() { return lay; }, hold, S } };
  load(D.days[Q.get('d')] ? Q.get('d') : keys[0]); layout(); const s0 = Q.get('s'); set(still ? 'still' : s0 ? s0 : 'film'); if (s0 && s0 !== 'still' && !still) A.words = ''; window.look.ready = true;
})();
