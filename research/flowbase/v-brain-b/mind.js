/* Camera, touch, words. One frame loop; everything eases with critically damped springs, nothing shakes. */
(async function () {
  const $ = (i) => document.getElementById(i), Q = new URLSearchParams(location.search), D = document, still = matchMedia('(prefers-reduced-motion:reduce)').matches || Q.has('still');
  let data = window.BRAIN; try { if (location.protocol !== 'file:') { const r = await fetch('brain.json', { cache: 'no-cache' }); if (r.ok) data = await r.json(); } } catch (e) { /* the copy is fine */ }
  const cv = $('c'); let S = null; try { S = await makeScene(cv, data); } catch (e) { console.error(e); }
  if (!S) { $('msg').textContent = 'This device cannot draw the figure (WebGL 2 is missing).'; return; }
  const { REG, at } = S, R = {}; data.regions.forEach((r) => { R[r.id] = r; });
  // where a region sits in the brain, and why there
  const SEAT = {
    tape: ['Tape', 'Sits where a person feels with the hands.'], book: ['Order book', 'Sits where a person feels the shape of things.'], levels: ['Levels', 'Sits where a person sees.'], options: ['Options', 'Sits where a person works with numbers.'],
    clock: ['Clock', 'Sits where a person keeps time.'], cross: ['Other markets', 'Sits where a person hears others.'], fills: ['Fills', 'Sits where a person starts a movement.'], risk: ['Risk', 'Sits where a person weighs a loss.'],
    mind: ['Mind', 'Sits where a person decides.'], news: ['News', 'Sits where a person understands words.'], data: ['Data', 'Sits where everything enters the brain.'], memory: ['Memory', 'Sits where a person remembers.'] };
  const total = data.regions.reduce((a, r) => a + r.count, 0); $('sum').textContent = `${total} findings in 12 regions`;
  const know = REG.map((id) => { const r = R[id]; if (!r) return .2; const g = r.grades, k = g.A * 1.6 + g.B + g.C * .35 + g.D * .22; return Math.min(1, .22 + .78 * (1 - Math.exp(-k / 6))); });
  // ---- camera places: target, yaw, pitch (below zero = the eye is low), distance, field of view, shift of the picture
  const ov = { x: 0, y: .86, z: .05, yaw: 0, pit: -.355, d: 2.12, fov: 56, sy: .045 }, bc = at.brain;
  const brainCam = { x: bc[0], y: bc[1] + .002, z: bc[2], yaw: .86, pit: .03, d: 1.04, fov: 30, sy: .06 };
  const regCam = (i) => { const c = at.regions[i], v = [Math.max(c[0], .012) - bc[0], c[1] - bc[1], c[2] - bc[2]], yaw = Math.atan2(v[0] * 1.25, v[2]), pit = Math.max(-.65, Math.min(.75, Math.atan2(v[1], Math.hypot(v[0], v[2]))));
    return { x: c[0] * .8, y: c[1] * .8 + bc[1] * .2, z: c[2] * .8 + bc[2] * .2, yaw: i === 10 ? .9 : yaw, pit: i === 10 ? -.25 : pit * .8, d: .46, fov: 30, sy: .40 }; };
  const handCam = (k) => { const h = at.hands[k]; return { x: h[0] * .82, y: h[1] + .05, z: h[2] - .04, yaw: k ? -.42 : .42, pit: -.02, d: 1.02, fov: 34, sy: .54 }; };
  const heartCam = { x: 0, y: 1.30, z: .06, yaw: .22, pit: -.26, d: 1.15, fov: 34, sy: .30 }, eyeCam = { x: 0, y: 1.67, z: .12, yaw: .38, pit: -.14, d: .72, fov: 32, sy: .12 };
  const cam = Object.assign({}, ov), vel = {}; Object.keys(cam).forEach((k) => { vel[k] = 0; }); let goal = ov, drag = { yaw: 0, pit: 0, vy: 0 }, speed = 2.5;
  // ---- light levels, eased the same way
  const L = { clear: 0, close: 0, dim: 0, fib: .5, lev0: 1, lev1: 1, lev2: 1, nerve: 1.05, brain: 1.6, expo: 1.0, stream: 1, foot: .55, link: 0, wavez: 0 }, LG = Object.assign({}, L), sel = new Float32Array(12), selG = new Float32Array(12), act = new Float32Array(6), actG = new Float32Array(6);
  let wave = [0, .16, 0], waveV = 0, waveL = new Float32Array([.12, 0, 1, 1, 0, 0]), link = [0, 0, 0], shot = [0, .14, 0], shotV = 0, mode = 'body', open = null, from = 'body', steps = null, si = 0, stT = 0, fade = still ? 1 : 0;
  const rest = () => { selG.fill(0); actG.fill(.18); actG[2] = actG[3] = .5; Object.assign(LG, { clear: 0, close: 0, dim: 0, fib: .5, lev0: 1, lev1: 1, lev2: 1, nerve: 1.05, brain: 1.6, stream: 1, foot: .55, link: 0 }); };
  const inBrain = () => Object.assign(LG, { clear: 1, close: 1, brain: 1.15, nerve: .9, stream: 0, fib: 1, foot: .35 });
  // ---- views
  const show = (id, v) => $(id).classList.toggle('off', !v); const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  function ui() { const b = mode === 'body', br = mode === 'brain', rg = mode === 'region', th = mode === 'think'; show('top', b || br); show('sheet', rg); show('cap', th); $('back').hidden = b; $('back').textContent = th ? 'Stop' : 'Back'; $('think').hidden = rg || th; $('bar').classList.toggle('solid', rg); $('top').querySelector('h1').textContent = br ? 'Twelve regions' : 'What we know about order flow'; $('sum').textContent = br ? 'Tap one to open it' : `${total} findings in 12 regions`; marks(); poke(); }
  function toBody() { mode = 'body'; goal = ov; steps = null; open = null; rest(); drag.yaw = drag.pit = 0; ui(); }
  function toBrain() { mode = 'brain'; goal = brainCam; steps = null; open = null; rest(); inBrain(); drag.yaw = drag.pit = 0; ui(); }
  function toRegion(id, place) {
    const i = REG.indexOf(id), r = R[id]; if (!r) return; from = mode === 'region' ? from : mode; mode = 'region'; open = id; rest(); drag.yaw = drag.pit = 0;
    if (place === 'hand0' || place === 'hand1') { const k = +place[4]; goal = handCam(k); actG[k ? 3 : 2] = 1.1; LG['lev0'] = 1.6; LG.foot = .75; } else if (place === 'heart') { goal = heartCam; actG[0] = 1; LG.foot = .75; } else { goal = regCam(i); inBrain(); selG[i] = 1; LG.dim = 1; LG.fib = .3; LG.foot = .6; }
    const s = r.status, list = [['in use', s.kept], ['known', s.known], ['waiting for data', s.waiting], ['dropped', s.rejected]].filter((x) => x[1]);
    $('sheet').innerHTML = `<h2>${esc(r.name)}</h2><p class="line">${esc(r.line)}</p><p class="seat">${place ? (place === 'heart' ? 'The last gate before a decision leaves.' : 'Comes in through the hand.') : SEAT[id][1]}</p><p class="dots">${list.map((x) => `<span><b>${x[1]}</b> ${x[0]}</span>`).join('')}</p><ol>${r.best.slice(0, 3).map((b) => `<li><span class="g g${b.grade}">${esc(b.word[0].toUpperCase() + b.word.slice(1))}</span><span>${esc(b.claim)}.<span class="do">${esc(b.so_what)}.</span></span></li>`).join('')}</ol>`; $('sheet').scrollTop = 0; ui();
  }
  // ---- one question walked from data to decision
  const best = (id) => { const b = R[id] && R[id].best[0]; return b ? `${b.claim}.` : ''; };
  const WALK = [
    { t: 'Price ran the stops under yesterday’s low. Buy it?', s: 'One example question, from data to decision.', g: ov, f() { rest(); LG.lev0 = 1.5; } },
    { t: 'Hands: the tape comes in', id: 'tape', g: handCam(0), f() { rest(); LG.lev0 = 1.9; actG[2] = actG[3] = .95; wave = [1.7, .13, 1]; waveV = -.5; waveL = new Float32Array([.12, 0, 1, 1, 0, 0]); } },
    { t: 'Levels', id: 'levels' }, { t: 'Clock', id: 'clock' }, { t: 'Options', id: 'options' }, { t: 'Memory', id: 'memory' }, { t: 'Mind', id: 'mind' }, { t: 'Risk', id: 'risk' },
    { t: 'Heart: the decision leaves', s: 'Only if the run fails and price comes back. One stop, one target, size set first.', g: heartCam, f() { rest(); actG[0] = .6; LG.lev2 = 1.7; wave = [0, .10, 1]; waveV = .30; waveL = new Float32Array([.55, .3, .2, .2, .2, .2]); shot = [0, .12, 1]; shotV = .34; } },
    { t: 'Otherwise it passes', s: 'Passing is a decision too.', g: ov, f() { rest(); LG.lev2 = 1.5; shotV = .9; } } ];
  function think() { steps = WALK; si = -1; mode = 'think'; next(); ui(); }
  function next() {
    si++; stT = 0; if (si >= steps.length) { toBody(); return; } const w = steps[si], p = steps[si - 1]; drag.yaw = drag.pit = 0; wave[2] = shot[2] = 0;
    if (w.g) { goal = w.g; w.f(); } else { const i = REG.indexOf(w.id), c = regCam(i), j = p && !p.g ? REG.indexOf(p.id) : 10; goal = { x: bc[0] * .7 + c.x * .3, y: bc[1] * .7 + c.y * .3, z: bc[2] * .7 + c.z * .3, yaw: c.yaw * .8 + .12, pit: c.pit * .55, d: .60, fov: 30, sy: .16 }; rest(); inBrain(); LG.dim = .8; selG[i] = 1; if (j !== i) selG[j] = .25; link = [j, i, 0]; LG.link = 1; LG.fib = .5; LG.foot = .55; }
    $('cap').innerHTML = `<b>${esc(w.t)}</b><span>${esc(w.s || best(w.id))}</span>`; poke();
  }
  // ---- marks: names with a hairline to the place they belong to
  const SHORT = [{ k: 'brain', n: 'Brain', s: '12 regions', go: toBrain, p: () => [bc[0], bc[1] + .02, bc[2]], side: 1, dy: -8 }, { k: 'hl', n: 'Tape', s: 'comes in', go: () => toRegion('tape', 'hand0'), p: () => at.hands[0], side: 1, dy: -58 }, { k: 'hr', n: 'Book', s: 'comes in', go: () => toRegion('book', 'hand1'), p: () => at.hands[1], side: -1, dy: -58 }, { k: 'heart', n: 'Heart', s: 'decision out', go: () => toRegion('risk', 'heart'), p: () => at.heart, side: -1, dy: -96 }];
  let live = [], vpNow = null, W = 0, Hh = 0;
  function marks() { live.forEach((m) => m.el.remove()); live = []; $('wires').setAttribute('d', ''); const add = (o) => { const b = D.createElement('button'); b.className = 'mark' + (o.side > 0 ? ' r' : ''); b.innerHTML = esc(o.n) + (o.s ? `<small>${esc(o.s)}</small>` : ''); b.style.opacity = 0; b.onclick = (e) => { e.stopPropagation(); o.go(); }; $('marks').appendChild(b); live.push(Object.assign({ el: b }, o)); };
    if (mode === 'body') SHORT.forEach(add); else if (mode === 'brain') { const vp = matrices(brainCam).vp, L_ = REG.map((id, i) => { const c = at.regions[i], q = M4.pt(vp, c); return { id, i, x: q[0], y: q[1] }; }).sort((a, b) => a.x - b.x); [L_.slice(0, 6), L_.slice(6)].forEach((col, k) => col.sort((a, b) => b.y - a.y).forEach((o, j) => add({ n: SEAT[o.id][0], s: `${R[o.id] ? R[o.id].count : 0}`, go: () => toRegion(o.id), p: () => at.regions[o.i], side: k ? 1 : -1, row: j }))); } markT = 0; }
  let markT = 0;
  function place(dt) { if (!live.length) return; if (Math.abs(cam.d - goal.d) < .05 * goal.d && Math.abs(cam.y - goal.y) < .03) markT += dt; const a = still ? 1 : Math.max(0, Math.min(1, markT / .4)); let d = ''; const wide = Math.min(W, 760), x0 = (W - wide) / 2;
    live.forEach((m) => { const q = M4.pt(vpNow, m.p()), px = (q[0] * .5 + .5) * W, py = (.5 - q[1] * .5) * Hh, w = m.w || (m.w = m.el.offsetWidth), h = m.h || (m.h = m.el.offsetHeight); let x, y; const edge = 24;
      if (m.row !== undefined) { const top = Hh * .20, gap = Hh * .60 / 5; x = m.side > 0 ? x0 + wide - edge - w : x0 + edge; y = top + gap * m.row - h / 2; } else { x = m.side > 0 ? x0 + wide - edge - w : x0 + edge; y = py + m.dy * Hh / 874 - h / 2; }
      m.el.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; m.el.style.opacity = a; const ex = m.side > 0 ? x - 8 : x + w + 8, ey = y + (m.row !== undefined ? h / 2 : 15); const kx = m.side > 0 ? Math.max(px, ex - 28) : Math.min(px, ex + 28); if (a > .02) d += `M${ex.toFixed(1)} ${ey.toFixed(1)}L${kx.toFixed(1)} ${ey.toFixed(1)}L${px.toFixed(1)} ${py.toFixed(1)}M${(px - 1.5).toFixed(1)} ${py.toFixed(1)}h3`; });
    $('wires').setAttribute('d', d); $('wires').style.opacity = a * .8; }
  // ---- size and quality
  let scale = Math.min(devicePixelRatio || 1, +Q.get('dpr') || 2), slow = 0;
  function size() { W = innerWidth; Hh = innerHeight; const w = Math.round(W * scale), h = Math.round(Hh * scale); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; S.G.size(w, h); } poke(); live.forEach((m) => { m.w = m.h = 0; }); }
  function matrices(c) { const a = W / Hh, wide = a > .8, fy = c.fov * Math.PI / 180, cp = Math.cos(c.pit), eye = [c.x + Math.sin(c.yaw) * cp * c.d, c.y + Math.sin(c.pit) * c.d, c.z + Math.cos(c.yaw) * cp * c.d]; eye[1] = Math.max(eye[1], .035); const V = M4.look(eye, [c.x, c.y, c.z]), P = M4.persp(fy, a, c.d < 1 ? .05 : .25, 80), ty = Math.tan(fy / 2); const sx = wide && mode === 'region' ? -.35 : 0; P[9] = -c.sy * (wide ? .45 : 1); P[8] = -sx; return { eye, vp: M4.mul(P, V), bx: [V[0], V[4], V[8]], by: [V[1], V[5], V[9]], bz: [V[2], V[6], V[10]], fr: [ty * a, ty, -sx * -1 * -1, -c.sy * (wide ? .45 : 1)], px: 2 * ty / cv.height }; }
  // ---- frame
  let last = 0, T = still ? 14 : 0, req = 0, frames = [], fpsEl = null; if (Q.has('fps')) { fpsEl = D.createElement('p'); fpsEl.className = 'fps'; D.body.appendChild(fpsEl); }
  const spring = (o, v, k, g, w, dt) => { const x = o[k] - g, e = Math.exp(-w * dt), t = (v[k] + w * x) * dt; v[k] = (v[k] - w * t) * e; o[k] = g + (x + t) * e; };
  function step(dt) {
    T += dt; const g = goal; for (const k in cam) { let q = g[k]; if (k === 'yaw') q += drag.yaw; if (k === 'pit') q += drag.pit; spring(cam, vel, k, q, k === 'd' || k === 'fov' ? speed * .95 : speed, dt); }
    const e = 1 - Math.exp(-dt * 3.2); for (const k in L) L[k] += (LG[k] - L[k]) * e; for (let i = 0; i < 12; i++) sel[i] += (selG[i] - sel[i]) * e; for (let i = 0; i < 6; i++) act[i] += (actG[i] - act[i]) * e;
    wave[0] += waveV * dt; shot[0] += shotV * dt; link[2] = Math.min(1.15, link[2] + dt * .55); if (fade < 1) fade = Math.min(1, fade + dt / 1.4);
    if (!drag.on && mode !== 'body' && mode !== 'brain') { drag.yaw *= Math.exp(-dt); drag.pit *= Math.exp(-dt); }
    if (steps) { stT += dt; const n = si === 0 || !WALK[si] || WALK[si].g ? 5.2 : 4.4; if (stT > n && !Q.has('hold')) next(); }
  }
  function render(dt) {
    const c = Object.assign({}, cam); if (!still) { c.yaw += Math.sin(T * .16) * .035; c.pit += Math.sin(T * .11 + 1) * .006; } const m = matrices(c); vpNow = m.vp; const world = 1 - Math.max(0, Math.min(1, (L.close - .75) * 4));
    S.draw(Object.assign(m, { t: T, breath: Math.sin(T * 1.25), still, world, focus: bc, clear: L.clear, close: L.close, dim: L.dim, lit: 1, act, nerve: L.nerve, nerveW: 1, wl: waveL, wave: [wave[0], wave[1], wave[2], 0], brain: L.brain, reg: know, sel, fib: L.fib, link: [link[0], link[1], link[2], L.link], stream: L.stream, lev: [L.lev0, L.lev1, L.lev2], shot: [...shot, 0], glow: 1, halo: 1 - L.close * .92, cloud: 1, bloom: .13, expo: L.expo, footShade: L.foot, fade: fade * fade * (3 - 2 * fade) })); place(dt);
  }
  function loop(n) { req = 0; const dt = Math.min(.05, last ? (n - last) / 1000 : .016); const real = last ? n - last : 16; last = n; step(dt); render(dt); frames.push(real); if (frames.length > 60) { frames.shift(); const a = frames.slice().sort((x, y) => x - y)[36]; if (fpsEl && Math.random() < .05) fpsEl.textContent = `${Math.round(1000 / a)} fps · ${cv.width}×${cv.height}`; if (a > 19.5 && !Q.has('dpr') && scale > 1.1) { slow++; if (slow > 45) { scale = Math.max(1.1, scale * .85); slow = 0; frames = []; size(); } } else slow = 0; } if (!D.hidden) req = requestAnimationFrame(loop); }
  // reduced motion: go straight to the end of every move and draw one finished picture
  function settle() { for (let i = 0; i < 90; i++) step(.05); T = 14; if (mode === 'think') { wave[0] = si === 1 ? .78 : .5; shot[0] = .8; link[2] = .55; } render(1); }
  let poked = 0; function poke() { if (!W) return; if (still) { if (!poked) { poked = 1; requestAnimationFrame(() => { poked = 0; const s = steps, q = stT; steps = null; settle(); steps = s; stT = q; }); } } else if (!req && !D.hidden) { last = 0; req = requestAnimationFrame(loop); } }
  D.addEventListener('visibilitychange', () => { last = 0; if (!D.hidden) poke(); });
  // ---- touch
  let p0 = null; cv.addEventListener('pointerdown', (e) => { p0 = { x: e.clientX, y: e.clientY, yaw: drag.yaw, pit: drag.pit, t: performance.now(), m: 0 }; drag.on = 1; try { cv.setPointerCapture(e.pointerId); } catch (_) { /* fine */ } });
  cv.addEventListener('pointermove', (e) => { if (!p0) return; const x = e.clientX - p0.x, y = e.clientY - p0.y; p0.m = Math.max(p0.m, Math.hypot(x, y)); if (p0.m < 8) return; const lim = mode === 'body' ? .75 : 3.2; drag.yaw = Math.max(-lim, Math.min(lim, p0.yaw - x * .0065)); drag.pit = Math.max(mode === 'body' ? -.02 : -.7, Math.min(mode === 'body' ? .30 : .8, p0.pit + y * .004)); poke(); });
  const upp = (e) => { drag.on = 0; if (!p0) return; const tap = p0.m < 8 && performance.now() - p0.t < 600; p0 = null; if (tap && e.type === 'pointerup') hit(e.clientX, e.clientY); }; cv.addEventListener('pointerup', upp); cv.addEventListener('pointercancel', upp);
  function hit(x, y) {
    if (mode === 'think') { next(); return; } if (mode === 'region') { back(); return; }
    if (mode === 'brain') { const i = S.pick(vpNow, x, y, W, Hh, 16); i >= 0 ? toRegion(REG[i]) : toBody(); return; }
    const near = [[bc, toBrain, .075], [at.hands[0], () => toRegion('tape', 'hand0'), .06], [at.hands[1], () => toRegion('book', 'hand1'), .06], [at.heart, () => toRegion('risk', 'heart'), .06]].map(([p, f, r]) => { const q = M4.pt(vpNow, p); return { f, d: Math.hypot((q[0] * .5 + .5) * W - x, (.5 - q[1] * .5) * Hh - y) }; }).sort((a, b) => a.d - b.d)[0]; if (near.d < 64) near.f(); }
  function back() { if (mode === 'region' && from === 'brain') toBrain(); else toBody(); }
  $('back').onclick = back; $('think').onclick = think; addEventListener('keydown', (e) => { if (e.key === 'Escape' && mode !== 'body') back(); else if (mode === 'think' && (e.key === 'ArrowRight' || e.key === ' ')) next(); });
  cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); $('msg').textContent = 'The picture was paused by the phone. Reload to bring it back.'; $('msg').hidden = false; });
  $('msg').hidden = true; rest(); Object.assign(L, LG); act.set(actG); size(); ui(); addEventListener('resize', size); size();
  const v = Q.get('view') || ''; if (v === 'brain') toBrain(); else if (v.startsWith('region:')) { mode = 'brain'; const [, id, pl] = v.split(':'); toRegion(id, pl); } else if (v.startsWith('think:')) { think(); while (si < +v.slice(6)) next(); }
  window.MIND = { S, info: () => Object.assign(S.G.info(), S.counts), bench(n) { const g = S.G.gl, px = new Uint8Array(4), t = performance.now(); for (let i = 0; i < n; i++) { step(.016); render(.016); } g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); return (performance.now() - t) / n; }, ready: true };
})();
