// Jarvis core: the animated centrepiece of Jarvis mode on the owner's phone.
// Default design "reactor": the owner's violet Gimbal Reactor, ported from his old Jarvis (specs/old_jarvis_ui/reactor_r3d2.html):
// a faceted plasma core with lightning, 3 chrome gimbal rings with energy strips, orbiting cubes, a particle disk, a glass and
// hex shell, a hologram globe and a projector dial on a grid floor. "singularity": a black hole with a white-violet accretion
// ring. Real 3D with Three.js (./three.module.min.js, r160, loaded on demand) through the OLYMPUS render core
// (../olympus/render.js: real bloom, 4x MSAA / FXAA, the film finish; docs/OLYMPUS_RENDER.md). A 2D canvas draws the ticked HUD ring on top
// (clock, state, level gauge) at once, and is the whole core (a flat arc-reactor) when WebGL or three is missing.
// "nexus" (12-29): the core of the owner's October home, rebuilt from its own pictures of Oct 7 (shape, colours) and Oct 17 and the notes on its geometry: a plasma ball in
// faceted shells, one pale segmented ring, two dark ones, cubes and crystals on light trails, a thin disc of light below.
//   mountCore(el, {size, design: 'reactor'|'singularity'|'nexus', theme: {c, c2, c3, tint} or an old key ('eclipse', 'reactor',
//                  'reactor-stark', 'reactor-ice', 'reactor-emerald'), effects: 'ultra'|'high'|'low'|'off',
//                  adapt: true (step effects down on slow frames), motion: 'always' (ignore the OS reduce-motion switch), webgl: true,
//                  hud: true (12-29: the October ring round the core: ticks, a sweep, CPU / RAM / DISK on the ring, the clock and the state)})
//     -> {setState(s), setStats({on, asked, cpu, ram, disk, battery}, full), setLevel(v), setTheme(theme), setDesign(name), hold(on), destroy(), stats()}      hold = stand still (battery)
//   idle: calm breathing · listening: faster, the core turns red, rings flare with the level · thinking: fast orbit, lightning
//   speaking: pulses with setLevel, shock rings · alert: red / amber flare
// setLevel(0..1) drives the voice pulse; with no call for 0.6 s a built-in envelope per state keeps it alive.
// devicePixelRatio capped at 2; slow frames step the effects down to 'low'; pauses when the page is hidden or the core is
// off-screen; one static frame under prefers-reduced-motion or effects 'off'; no gyro, no sway. iPhone Safari 16 safe.

const STATES = ['idle', 'listening', 'thinking', 'speaking', 'alert'];
const WORD = ['STANDBY', 'LISTENING', 'THINKING', 'SPEAKING', 'ALERT'];
const LETTERING = false;      // AGORA: the core has no HUD text ring, no projector dial, no grid floor, no hologram globe
const SUB = ['CORE ONLINE', 'VOICE IN', 'PROCESSING', 'VOICE OUT', 'ATTENTION'];
const EFFECTS = ['off', 'low', 'high', 'ultra'];
const DESIGNS = ['reactor', 'singularity', 'nexus'];
const VIOLET = { c: '#9c6b3c', c2: '#9c6b3c', c3: '#6aa3c9', tint: '#e9ddff' };      // Eclipse, the owner's violet
const NAMED = { eclipse: VIOLET, reactor: { c: '#9c6b3c', c2: '#9c6b3c', c3: '#4b7a99', tint: '#f5d0fe' },   // the old theme keys
  'reactor-stark': { c: '#3db1ff', c2: '#d6281f', c3: '#7fa6bd', tint: '#d0ecff' }, 'reactor-ice': { c: '#4b7a99', c2: '#4b7a99', c3: '#7fa6bd', tint: '#e6fbff' },
  'reactor-emerald': { c: '#7f8a52', c2: '#059669', c3: '#b4ff3c', tint: '#dcfff0' } };
const themeOf = (th) => Object.assign({}, VIOLET, typeof th === 'string' ? NAMED[th] : th);
const BAD = [255, 77, 109], WARN = [251, 191, 36], WHITE = [255, 255, 255];
const TAU = Math.PI * 2;
// per state: spin, scan rev/s, breath, wave gain, particle speed, brightness, pulse Hz (old core: 3 s / .8 s / 1 s / .5 s), bolts/s
const PRM = [
  [1, 0.09, 1, 0.1, 1, 0.9, 1 / 3, 1.1],
  [2, 0.2, 0.3, 0.45, 1.6, 1, 1.25, 2.2],
  [8, 1.4, 0.15, 0.08, 7, 1, 1, 9],
  [1.8, 0.3, 0.2, 1, 2, 1.1, 2, 3],
  [3, 0.7, 0, 0.3, 3.5, 1.15, 1.25, 6],
];
const SEG = [0, 0.19, 0.23, 0.07, 0.34, 0.15, 0.53, 0.04, 0.61, 0.2, 0.85, 0.1];   // segmented ring: start, length (turns)
const NP = [24, 50, 90, 150], NB = [36, 48, 72, 96], NT = [60, 72, 120, 120];     // 2D detail per tier
const STATIC_L = [0.08, 0.5, 0.35, 0.75, 0.6];
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const rgb = (h) => { h = String(h || '').replace('#', ''); if (h.length === 3) h = h.replace(/./g, '$&$&'); const n = parseInt(h, 16) || 0; return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
const mix = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
// colours per state: [rings, accent, hot centre, core body, deep]; listening turns the core red as the old Jarvis did
function palette(th) {
  const c = rgb(th.c), c3 = rgb(th.c3), ti = rgb(th.tint), deep = mix(rgb(th.c2), [0, 0, 0], 0.45);
  return [
    [c, c3, ti, c, deep],
    [c, c3, [255, 150, 172], BAD, [110, 8, 38]],
    [mix(c, [90, 120, 255], 0.45), mix(c3, [150, 175, 255], 0.5), ti, mix(c3, [110, 140, 255], 0.4), deep],
    [c, mix(c3, WHITE, 0.3), mix(ti, WHITE, 0.5), c3, deep],
    [BAD, WARN, [255, 190, 150], [255, 90, 60], [96, 12, 12]],
  ];
}

export function mountCore(el, opts) {
  if (!el || !el.appendChild) throw new TypeError('mountCore(el): an element is required');
  opts = opts || {};
  const size = +opts.size > 0 ? +opts.size : 0;
  let theme = themeOf(opts.theme), PAL = palette(theme); const reds = () => { if (opts.hud) { PAL[1][0] = mix(PAL[1][0], BAD, 0.88); PAL[1][1] = mix(PAL[1][1], [255, 120, 140], 0.8); PAL[1][2] = [255, 168, 172]; PAL[1][3] = [255, 50, 74]; } }; reds();      // listening = red all through, as in October
  let design = DESIGNS.indexOf(opts.design) > 0 ? opts.design : 'reactor';
  const eff = EFFECTS.indexOf(opts.effects) >= 0 ? EFFECTS.indexOf(opts.effects) : 2;
  const least = Math.max(0, EFFECTS.indexOf(opts.least)), cap = eff || 2, auto = opts.adapt !== false, hud = !!opts.hud || LETTERING;
  const box = document.createElement('div');
  box.className = 'jcore'; box.setAttribute('aria-hidden', 'true');
  const fade = 'radial-gradient(closest-side,#000 86%,transparent 100%)';    // glows and the floor fade out round, no square edge
  box.style.cssText = 'position:relative;margin:0 auto;max-width:100%;aspect-ratio:1/1;' + (hud ? '' : '-webkit-mask-image:' + fade + ';mask-image:' + fade + ';') + 'width:' + (size ? size + 'px' : '100%');
  const cv = document.createElement('canvas');
  cv.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;z-index:1;pointer-events:none';
  box.appendChild(cv); el.appendChild(box);
  const g = cv.getContext('2d'), lab = document.createElement('canvas'), lg = lab.getContext('2d');
  const mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  const always = opts.motion === 'always';                 // the old Jarvis ignored the OS reduce-motion switch; opt-in here
  let reduced = !!(mq && mq.matches) && !always, dead = false, raf = 0, last = 0, t = 0, onScreen = true, still = reduced || eff === 0;
  let S = 0, dpr = 1, tier = cap, st = 0, lvIn = 0, lvAt = -1e9, L = 0, flareAt = -9, frames = 0, frames3 = 0, pph = 0, pulse = 0;
  let acc = 0, nAcc = 0, good = 0, drops = 0, warm = 0, fps = 0, rAcc = 0, ms0 = 0, labKey = '';
  let r3 = null, cv3 = null, three = 'loading';
  const W = [1, 0, 0, 0, 0], P = [0, 0, 0, 0, 0, 0, 0, 0], C = [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]];
  const rot = [0, 0, 0, 0, 0, 0, 0], orb = [0, 2.1, 4.2], rip = [], tips = new Float32Array(NB[3] * 2), lit4 = new Float32Array(NT[3] * 4);
  const F = { t: 0, dt: 0, W, L: 0, P, C, pulse: 0, stb: 0, fl: 0, tier };
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const N = NP[3], pr = new Float32Array(N), pa = new Float32Array(N), pw = new Float32Array(N), ps = new Float32Array(N);
  for (let i = 0; i < N; i++) { pr[i] = 0.3 + 0.7 * rnd(); pa[i] = rnd() * TAU; pw[i] = (0.04 + 0.22 * rnd()) * (rnd() < 0.7 ? 1 : -1); ps[i] = 0.6 + 1.5 * rnd(); }
  const col = (c, a) => 'rgba(' + (c[0] | 0) + ',' + (c[1] | 0) + ',' + (c[2] | 0) + ',' + clamp(a, 0, 1).toFixed(3) + ')';

  // ---------------------------------------------------------------- size, visibility, motion preference
  function fit() {
    const w = box.clientWidth || size || 300, d = Math.min(2, window.devicePixelRatio || 1);
    const px = Math.max(1, Math.round(w * d * (tier ? 1 : 0.75)));
    if (cv.width !== px || cv.height !== px) { cv.width = cv.height = lab.width = lab.height = px; labKey = ''; }
    S = w; dpr = px / w;
    if (r3) r3.size(w, Math.min(d, tier > 1 ? 2 : tier ? 1.5 : 1));
  }
  let now3 = null, w3 = 0;                  // the 3D canvas on the screen and the width it was last drawn at
  let scrolling = false, scrollT = 0;       // revamp 2026-11-20: no core frame while a finger scrolls the page (the owner's "lag"); back 250 ms after
  let held = false;
  const live = () => !dead && !still && !held && !document.hidden && onScreen && !scrolling;
  const onScroll = () => { if (!scrolling) { scrolling = true; kick(); } clearTimeout(scrollT); scrollT = setTimeout(() => { scrolling = false; kick(); }, 250); };
  document.addEventListener('scroll', onScroll, { capture: true, passive: true });
  // off-screen (an app open over Jarvis): the render core releases its buffers (MSAA scene buffer, bloom chain), not just the loop
  function kick() {
    if (r3) {
      if (!onScreen && !dead) r3.sleep();
      else if (onScreen && r3.asleep()) { r3.wake(); if (still) snap(); }
    }
    if (live()) { if (!raf) { last = 0; raf = requestAnimationFrame(frame); } }
    else if (raf) { cancelAnimationFrame(raf); raf = 0; }
  }
  function snap() {                        // one static frame: the state as it settles, no loop
    for (let i = 0; i < 5; i++) W[i] = i === st ? 1 : 0;
    L = STATIC_L[st]; t = 1.9; pulse = 0.6; flareAt = -9; rip.length = 0; blend(); fit(); render();
  }
  const onVis = () => kick();
  const onMq = () => { reduced = !!mq.matches && !always; still = reduced || eff === 0; if (still) { kick(); snap(); } else kick(); };
  document.addEventListener('visibilitychange', onVis);
  if (mq) { if (mq.addEventListener) mq.addEventListener('change', onMq); else if (mq.addListener) mq.addListener(onMq); }
  const io = typeof IntersectionObserver === 'function' ? new IntersectionObserver((es) => { onScreen = es[es.length - 1].isIntersecting; kick(); }) : null;
  if (io) io.observe(box);
  const resized = () => { const w = box.clientWidth; if (!w || Math.abs(w - S) < 0.5) return; if (still) snap(); else { fit(); if (live() && raf) render(); } };      // a new size empties the canvas too
  const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(resized) : null;
  if (ro) ro.observe(box);

  // ---------------------------------------------------------------- the 3D reactor (three loads on demand; WebGL missing -> 2D)
  // WebGL2 is probed first (no context: the 2D core stays, three is never fetched); three then renders into that context.
  // A lost context (iOS drops them in the background) falls back to the 2D core and tries the reactor again, 3 times at most.
  let tries = 0, retry = 0;
  const onLost = (e) => { e.preventDefault(); drop3D(); if (!dead && tries < 3) retry = setTimeout(start3D, 1500); };
  function drop3D() {
    const r = r3, c = cv3;
    r3 = cv3 = null; three = 'off'; labKey = '';
    if (c) { c.removeEventListener('webglcontextlost', onLost); c.remove(); }
    if (r) { try { r.dispose(); } catch (e) { /* the context is already gone */ } }
    else if (c && c.gl) { const x = c.gl.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); }   // destroyed while three loaded
    if (still && !dead) snap();
  }
  function start3D() {
    retry = 0;
    if (dead || opts.webgl === false) { three = 'off'; return; }
    tries++;
    // no context antialias: the render core anti-aliases its own buffer (an MSAA screen buffer would be wasted memory)
    const c = document.createElement('canvas'), A = { alpha: true, antialias: false, premultipliedAlpha: true, depth: true, stencil: false, powerPreference: 'high-performance' };
    try { c.gl = c.getContext('webgl2', A); } catch (e) { c.gl = null; }
    if (!c.gl) { three = 'off'; return; }
    three = 'loading'; cv3 = c;
    // the render core is optional: missing (an old cached shell), the reactor draws straight to the screen as before
    Promise.all([import('./three.module.min.js'), import('../olympus/render.js').catch(() => null)]).then(([T, RC]) => {
      if (dead || cv3 !== c) return;
      c.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;opacity:0' + (hud ? ';-webkit-mask-image:' + fade + ';mask-image:' + fade : '') + (still ? '' : ';transition:opacity .8s ease');
      try { r3 = makeReactor(T, RC, c, c.gl, A, design, tier, theme, hud); } catch (e) { console.warn('reactor: ' + e.message); r3 = null; drop3D(); return; }
      c.addEventListener('webglcontextlost', onLost);
      box.insertBefore(c, cv); now3 = c; w3 = 0; three = 'on'; labKey = ''; fit(); rewarm();
      if (still) snap(); else kick();
      void c.offsetWidth; c.style.opacity = '1';
    }, () => { if (cv3 === c) drop3D(); });
  }
  start3D();

  // ---------------------------------------------------------------- per frame
  function frame(now) {
    raf = 0;
    if (!live()) return;
    let ms = last ? now - last : 16.7;
    last = now;
    if (ms > 250) ms = 16.7; else adapt(ms);
    step(Math.min(ms, 50) / 1000);
    const a = performance.now();
    render();
    ms0 += (performance.now() - a - ms0) * 0.1;
    raf = requestAnimationFrame(frame);
  }
  function render() {
    const stb = W[4] * Math.pow(0.5 + 0.5 * Math.sin(t * TAU * 1.25), 6), fe = (t - flareAt) / 1.6;
    F.t = t; F.L = L; F.pulse = pulse; F.stb = stb; F.fl = W[4] * (fe >= 0 && fe < 1 ? (1 - fe) * (1 - fe) : 0); F.tier = tier;
    draw(!r3);
    if (r3) { r3.render(F); frames3++; if (now3 && now3.width !== w3) { if (w3) r3.render(F); w3 = now3.width; } }      // the page lowers the resolution after a draw, and that empties the canvas: drawn again at once, or the core blinks (01-01)
  }
  // quality: every 30 frames look at the mean frame time; under ~45 fps step down, a steady 58+ fps for ~3 s climbs back
  function rewarm() { warm = acc = nAcc = good = 0; }   // shader compiles and uploads are not a slow device
  // the governor can still lower this canvas's pixel ratio (render core stats: dpr above its range's floor, frames not CPU-bound)
  function roomy() {
    let s = null;
    try { s = r3 && r3.post ? r3.post() : null; } catch (e) { s = null; }
    return !!(s && s.range && s.rq && s.dpr > s.range.floor + 0.01 && !/cpu/.test(s.rq.why || ''));
  }
  function adapt(ms) {
    if (warm < 20) { warm++; return; }
    acc += ms; nAcc++;
    if (nAcc < 30) return;
    const avg = acc / nAcc; acc = nAcc = 0; fps = Math.round(1000 / avg);
    if (!auto) return;
    // perf v2: on the render core the page's render-scale governor lowers the resolution first (one controller, no two stepping on the same
    // slow frames); the effects step down once it is at its floor, or when the frames are slow for the page's own JavaScript
    if (avg > 22 && tier > least && roomy()) { good = 0; return; }
    if (avg > 22 && tier > least) { tier--; drops++; good = 0; fit(); if (r3) r3.quality(tier); }
    else if (avg < 17.5 && tier < cap && drops < 4) { if (++good >= 6) { tier++; good = 0; fit(); if (r3) r3.quality(tier); } }
    else good = 0;
  }
  function blend() {
    for (let k = 0; k < 8; k++) { let v = 0; for (let i = 0; i < 5; i++) v += W[i] * PRM[i][k]; P[k] = v; }
    for (let c = 0; c < 5; c++) for (let j = 0; j < 3; j++) { let v = 0; for (let i = 0; i < 5; i++) v += W[i] * PAL[i][c][j]; C[c][j] = v; }
  }
  function synth() {                      // a built-in level per state when the page sends none
    const syl = Math.max(0, Math.sin(t * 7.3)) * (0.6 + 0.4 * Math.sin(t * 1.7)), pause = Math.sin(t * 0.6) > -0.6 ? 1 : 0.15;
    return clamp(W[0] * (0.06 + 0.04 * Math.sin(t * 1.3))
      + W[1] * (0.32 + 0.22 * Math.sin(t * 5.1) * Math.sin(t * 2.3) + 0.08 * Math.sin(t * 13))
      + W[2] * (0.35 + 0.1 * Math.sin(t * 2.2))
      + W[3] * (0.12 + 0.8 * syl * pause) * (0.85 + 0.15 * Math.sin(t * 23))
      + W[4] * (0.45 + 0.55 * Math.pow(Math.max(0, Math.sin(t * TAU * 1.25)), 4)), 0, 1);
  }
  function step(dt) {
    t += dt; F.dt = dt;
    const k = 1 - Math.exp(-dt * 8);
    let sum = 0;
    for (let i = 0; i < 5; i++) { W[i] += ((i === st ? 1 : 0) - W[i]) * k; sum += W[i]; }
    for (let i = 0; i < 5; i++) W[i] /= sum;
    blend();
    const want = performance.now() - lvAt < 600 ? lvIn : synth();
    L += (want - L) * (1 - Math.exp(-dt * (want > L ? 30 : 7)));
    pph += dt * P[6]; pulse = 0.5 - 0.5 * Math.cos(TAU * pph);
    const sp = P[0] * dt;
    rot[0] -= sp * 0.02; rot[1] += sp * 0.05; rot[2] += sp * 0.11; rot[3] -= sp * 0.08; rot[4] += sp * 0.16; rot[5] -= sp * 0.3;
    rot[6] += dt * P[1] * TAU;
    for (let i = 0; i < 3; i++) orb[i] += dt * (2.2 + i * 0.7) * (0.3 + W[2]);
    const pv = P[4] * dt;
    for (let i = 0; i < N; i++) pa[i] += pw[i] * pv;
    // ripples: inward while listening, outward while speaking, a shock wave per beat on alert
    rAcc += dt * (W[1] * (0.3 + 2 * L) + W[3] * (0.25 + 2.6 * L) + W[4] * 1.25);
    if (rAcc >= 1) { rAcc = 0; ring(st === 1 ? -1 : 1, 0.45 + 0.55 * L); }
    while (rip.length && t - rip[0][0] > 1.3) rip.shift();
  }
  function ring(dir, s) { rip.push([t, dir, s]); if (rip.length > 8) rip.shift(); }

  // ---------------------------------------------------------------- 2D: the HUD ring always, the whole core without WebGL
  function glow(c, a, w) {                // stroke the current path with a soft bloom under a crisp line
    if (tier > 2) { g.lineWidth = w * 5; g.strokeStyle = col(c, a * 0.06); g.stroke(); }
    if (tier > 0) { g.lineWidth = w * 2.4; g.strokeStyle = col(c, a * 0.16); g.stroke(); }
    g.lineWidth = w; g.strokeStyle = col(c, a); g.stroke();
  }
  function circle(r) { g.beginPath(); g.arc(0, 0, r, 0, TAU); }
  function arcs(r, a0, list, scale) {     // several arcs in one path, no joining lines
    g.beginPath();
    for (let i = 0; i < list.length; i += 2) {
      const s = a0 + list[i] * TAU, e = s + list[i + 1] * TAU * scale;
      g.moveTo(r * Math.cos(s), r * Math.sin(s)); g.arc(0, 0, r, s, e);
    }
  }
  function curved(txt, r, mid, inv, sp) { // text along an arc; inv = bottom half (reads left to right)
    let w = 0; const ws = [];
    for (let i = 0; i < txt.length; i++) { const x = lg.measureText(txt[i]).width + sp; ws.push(x); w += x; }
    let a = mid + (inv ? 1 : -1) * w / r / 2;
    for (let i = 0; i < ws.length; i++) {
      const da = ws[i] / r, ac = a + (inv ? -da : da) / 2;
      lg.save(); lg.translate(r * Math.cos(ac), r * Math.sin(ac)); lg.rotate(ac + (inv ? -1 : 1) * Math.PI / 2); lg.fillText(txt[i], 0, 0); lg.restore();
      a += inv ? -da : da;
    }
    return w / r / 2 + 0.05;
  }
  // the October ring's words. `pc` = what the computer said last (renaissance/reactor-stats.js); a number it did not send is "--", never a guess
  let pc = null, wideHud = false, bare = false, jobAt = 0;
  const pv = (v) => (v === null || v === undefined ? '--' : Math.round(v) + '%');
  function words(k) {
    const d = new Date(), p2 = (n) => String(n).padStart(2, '0'), clock = p2(d.getHours()) + ':' + p2(d.getMinutes()) + ':' + p2(d.getSeconds()), on = !!(pc && pc.on);
    if (!on && document.documentElement.dataset.few === '1' && !(document.documentElement.dataset.oct && wideHud)) return ['', k === 1 || k === 4 ? WORD[k] : '', '', ''];          // few words (jarvis-few.js): the ring says LISTENING (the microphone is open) and a warning; thinking and speaking are seen and heard
    return [on && !wideHud && pc.battery !== null ? 'POWER ' + pv(pc.battery) : on || !pc || wideHud ? 'JARVIS // CORE' : '', clock + ' · ' + WORD[k], on ? 'DISK ' + pv(pc.disk) : '',
      on ? 'CPU ' + pv(pc.cpu) + ' · RAM ' + pv(pc.ram) : !pc ? 'J.A.R.V.I.S · ' + SUB[k] : pc.asked ? pc.word || 'COMPUTER NOT CONNECTED' : 'READING THE COMPUTER'];
  }
  function labels(r, k) {                 // redrawn only when it changes (the clock once a second)
    const txt = words(k), cc = mix(C[0], WHITE, 0.30), key = txt.join('|') + (cc[0] | 0) + (cc[1] | 0) + (cc[2] | 0) + S + dpr;
    if (key === labKey) return;
    labKey = key;
    lg.setTransform(1, 0, 0, 1, 0, 0); lg.clearRect(0, 0, lab.width, lab.height);
    lg.setTransform(dpr, 0, 0, dpr, S * dpr / 2, S * dpr / 2);
    const oct = !!document.documentElement.dataset.oct, big = clamp(S * 0.028, S < 200 ? 9 : 12, 17) * (oct ? .88 : 1), low = big * 0.84, face = 'px "Orbitron","Bahnschrift","Segoe UI",sans-serif';
    lg.textAlign = 'center'; lg.textBaseline = 'middle'; lg.shadowColor = col(C[0], 0.9); lg.shadowBlur = 4 * dpr;
    const put = (i, mid, inv, fs, al) => { if (!txt[i]) return; lg.font = (oct ? '500 ' : '600 ') + fs.toFixed(1) + face; lg.fillStyle = col(cc, al * (oct ? (document.documentElement.dataset.oct === 'p' ? .9 : .62) : 1));      // the screen of October 7 (jarvis-october.js) says them softer
       curved(txt[i], r, mid, inv, fs * 0.12); };
    put(3, Math.PI * 1.5, false, big, 1); put(1, Math.PI / 2, true, low, 0.85); put(2, Math.PI, false, big, 0.95); put(0, 0, false, /^P/.test(txt[0]) ? big : low, /^P/.test(txt[0]) ? 0.95 : 0.6);
  }
  // the ring itself: 120 ticks with a long one every 30 degrees, a band of light that sweeps round it; from the top, the left side fills with the
  // processor and the right side with the memory
  function hudRing(k, gb, stb) {
    const r = S * (window.innerWidth < 700 ? 0.402 : 0.432), on = !!(pc && pc.on), cpu = on && pc.cpu !== null ? pc.cpu / 100 : 0, ram = on && pc.ram !== null ? pc.ram / 100 : 0, c0 = C[0], c1 = C[1], dim = col(c0, 0.20 * gb);
    circle(r + 3); g.lineWidth = 1; g.strokeStyle = col(c0, 0.20 * gb); g.stroke(); circle(r * 0.9); g.strokeStyle = col(c0, 0.12 * gb); g.stroke();
    const h = rot[6], n = tier ? 120 : 60;
    for (let i = 0; i < 12; i++) { g.beginPath(); g.arc(0, 0, r - 4, h - (i + 1) * 0.095, h - i * 0.095 + 0.004); g.lineWidth = S * 0.032; g.strokeStyle = col(c0, 0.42 * (1 - i / 12) * gb); g.stroke(); }
    const sets = [[], [], []];
    for (let i = 0; i < n; i++) {
      const u = i / n, a = -Math.PI / 2 + u * TAU, right = u < 0.5, side = right ? u * 2 : (1 - u) * 2, lit = side < (right ? ram : cpu) - 1e-6;
      sets[lit ? (!right && cpu >= 0.9 ? 2 : 1) : 0].push(a, i % (n / 12) === 0 ? 0.034 : lit ? 0.02 : 0.014);
    }
    sets.forEach((q, j) => {
      if (!q.length) return; g.beginPath();
      for (let i = 0; i < q.length; i += 2) { const x = Math.cos(q[i]), y = Math.sin(q[i]), e = r - S * q[i + 1]; g.moveTo(r * x, r * y); g.lineTo(e * x, e * y); }
      if (j) { g.lineWidth = 1; g.strokeStyle = col(j === 2 && !document.documentElement.dataset.oct ? BAD : c1, (!!document.documentElement.dataset.oct ? 0.24 : 0.42) * gb); g.stroke(); } else { g.lineWidth = 1; g.strokeStyle = dim; g.stroke(); }
    });
    g.beginPath(); for (const a of [0, Math.PI]) { g.moveTo(r * 1.0 * Math.cos(a - 0.16), r * Math.sin(a - 0.16)); g.arc(0, 0, r, a - 0.16, a + 0.16); } glow(stb > 0.5 ? c1 : c0, 0.6 * gb, 2);
    if (bare) return; labels(S * 0.459, k);
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.globalAlpha = clamp(gb + 0.1, 0, 1); g.drawImage(lab, 0, 0); g.restore();
  }
  // the nexus without WebGL: the same ball, shells, rings and cubes, turned in space here and drawn flat (u = px of one unit of the 3D scene)
  let ico = null;
  function flatNexus(u, gb, lv, br, fl) {
    const c0 = C[0], cb = mix(C[3], [255, 110, 235], 0.5 * clamp(W[0] + W[3], 0, 1)), fore = (z) => 17.8 / (17.8 - z), wT = W[2], hi = mix(cb, WHITE, 0.55), deep = mix(c0, [20, 6, 60], 0.45);
    if (!ico) {                            // a ball of 42 corners, 120 edges
      const p = (1 + Math.sqrt(5)) / 2, v = [], e = []; for (const a of [-1, 1]) for (const b of [-p, p]) v.push([0, a, b], [a, b, 0], [b, 0, a]); const m = v.map((q) => { const l = Math.hypot(...q); return q.map((x) => x / l); }), mid = {}, far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
      for (let i = 0; i < 12; i++) for (let j = i + 1; j < 12; j++) if (far(m[i], m[j]) < 1.1) { const q = m[i].map((x, k) => x + m[j][k]), l = Math.hypot(...q); mid[i + '_' + j] = m.length; m.push(q.map((x) => x / l)); e.push([i, m.length - 1], [m.length - 1, j]); }
      const k = Object.values(mid); for (let i = 0; i < k.length; i++) for (let j = i + 1; j < k.length; j++) if (far(m[k[i]], m[k[j]]) < 0.66) e.push([k[i], k[j]]); ico = { m, e };
    }
    const turn = (v, a, b, c) => { let [x, y, z] = v, s = Math.sin(c), k = Math.cos(c); [x, y] = [x * k - y * s, x * s + y * k]; s = Math.sin(b); k = Math.cos(b); [x, z] = [x * k + z * s, z * k - x * s]; s = Math.sin(a + 0.12); k = Math.cos(a + 0.12); [y, z] = [y * k - z * s, y * s + z * k]; const f = fore(z) * u * 1.05; return [x * f, -y * f, z]; };
    const ball = (r, stops) => { const q = g.createRadialGradient(0, 0, 0, 0, 0, r); for (const [o, c, a] of stops) q.addColorStop(o, col(c, a)); g.fillStyle = q; circle(r); g.fill(); };
    g.save(); g.translate(0, 4.05 * u); g.scale(1, 0.2); ball(3.9 * u, [[0, c0, 0.75 * gb], [0.6, c0, 0.3 * gb], [1, c0, 0]]); circle(3.2 * u); g.lineWidth = 1.6; g.strokeStyle = col(hi, 0.65 * gb); g.stroke(); g.restore();      // the disc of light below
    const RING = [[2.95, 0.15, [-0.35, -1.05, -0.35], 0], [2.6, 0.14, [-0.5, 0.5, 0.2], 0], [3.55, 0.2, [-1.16, 0.3, 0], 1]].map(([r, w, a, pale], i) => { const y = a[1] + (i < 2 ? 0.24 : 0.1) * Math.sin(t * 0.11 + i * 2.1), x = a[0] + wT * 0.22 * Math.sin(t * 2.1 + i * 2), P0 = []; for (let j = 0; j <= 84; j++) P0.push(turn([r * Math.cos(j / 84 * TAU), r * Math.sin(j / 84 * TAU), 0], x, y, a[2])); return { P0, w: w * 2 * u, pale, n: pale ? 28 : 24, r, x, y, c: a[2], s: t * [0.26, -0.39, 0.157][i] * (1 + 4 * wT) }; });
    const half = (front) => { g.globalCompositeOperation = 'source-over'; g.lineCap = 'butt'; for (const q of RING) {
      const path = (dy) => { g.beginPath(); let on = false; for (let j = 0; j < 84; j++) { const a = q.P0[j], b = q.P0[j + 1]; if ((a[2] + b[2] >= 0) !== front) { on = false; continue; } if (!on) g.moveTo(a[0], a[1] + dy); g.lineTo(b[0], b[1] + dy); on = true; } }, pass = (c, a, w, dy) => { path(dy); g.lineWidth = Math.max(0.8, q.w * w); g.strokeStyle = col(c, a); g.stroke(); };
      if (q.pale) { pass(mix(c0, [10, 6, 24], 0.55), 1, 1, 0); pass(mix(c0, WHITE, front ? 0.42 : 0.25), 1, 0.76, -q.w * 0.1); pass(mix(c0, WHITE, front ? 0.82 : 0.5), 0.9, 0.3, -q.w * 0.2); } else { pass(mix(c0, [6, 3, 16], 0.62), 1, 1, 0); pass([18, 12, 32], 1, 0.74, 0); pass(mix(c0, WHITE, 0.3), 0.75, 0.13, -q.w * 0.26); }
      g.beginPath(); for (let i = 0; i < q.n; i++) { const a = i / q.n * TAU + q.s, m = turn([(q.r - q.w / u * 0.5) * Math.cos(a), (q.r - q.w / u * 0.5) * Math.sin(a), 0], q.x, q.y, q.c), o = turn([(q.r + q.w / u * 0.5) * Math.cos(a), (q.r + q.w / u * 0.5) * Math.sin(a), 0], q.x, q.y, q.c); if ((m[2] >= 0) === front) { g.moveTo(m[0], m[1]); g.lineTo(o[0], o[1]); } } g.lineWidth = 1; g.strokeStyle = col(q.pale ? mix(cb, c0, 0.4) : hi, q.pale ? 0.8 : 0.6); g.stroke();
    } };
    const cubes = (front) => { for (let i = 0; i < 6; i++) { const a = [1.25, 0.5, -1.1, 0.9, -0.55, 1.5][i], b = [0.2, 1.3, 0.8, -0.9, 0.5, -0.4][i], c = [0.1, 0.5, -0.3, 0.6, -0.5, 0.3][i], h = i * TAU / 6 + 0.5 + t * (0.2 + 0.035 * i) * (1 + 6 * wT), rr = 3.86 + (i % 3) * 0.17, at = (q) => turn([rr * Math.cos(q), rr * Math.sin(q), 0], a, b, c), p = at(h); if ((p[2] >= 0) !== front) continue;
      g.globalCompositeOperation = 'lighter'; for (let j = 0; j < 8; j++) { const m = at(h - j * 0.11), o = at(h - (j + 1) * 0.11); g.beginPath(); g.moveTo(m[0], m[1]); g.lineTo(o[0], o[1]); g.lineWidth = 1.7 * (1 - j / 9); g.strokeStyle = col(hi, 0.75 * (1 - j / 8)); g.stroke(); }
      g.globalCompositeOperation = 'source-over'; const z = u * fore(p[2]) * 0.24, w = t * 0.5 + i, V = i % 2 ? [[0, -1.35], [1, 0], [0, 1.35], [-1, 0]] : [0, 1, 2, 3, 4, 5].map((j) => [Math.cos(w + j * TAU / 6), Math.sin(w + j * TAU / 6)]), X = (q) => [p[0] + q[0] * z, p[1] + q[1] * z], face = (L, s) => { g.beginPath(); L.forEach((q, j) => (j ? g.lineTo(...X(q)) : g.moveTo(...X(q)))); g.closePath(); g.fillStyle = col(i % 2 ? [22, 14, 40] : mix(c0, WHITE, s), 1); g.fill(); g.lineWidth = 1; g.strokeStyle = col(hi, 0.85); g.stroke(); };
      if (i % 2) face(V, 0); else for (let j = 0; j < 3; j++) face([[0, 0], V[j * 2], V[j * 2 + 1], V[(j * 2 + 2) % 6]], [0.75, 0.35, 0.55][j]);
    } };
    cubes(false); half(false);
    const R0 = 2.42 * u; ball(R0, [[0, deep, 1], [0.8, deep, 0.95], [1, mix(deep, c0, 0.5), 0.9]]); g.globalCompositeOperation = 'lighter'; ball(R0 * 1.25, [[0, c0, 0.55 * gb], [0.7, c0, 0.34 * gb], [1, c0, 0]]);
    [[2.4, 0.09, 0.45], [2.12, -0.07, 0.7], [1.68, 0.11, 0.95]].forEach(([r, w, al], i) => { const b = i * 0.7 + t * w * (1 + 5 * wT), a = 0.3 * i + t * w * 0.45, Q = ico.m.map((v) => turn([v[0] * r, v[1] * r, v[2] * r], a, b, 0.2)), lay = [[], [], []]; for (const [m, n] of ico.e) { const z = (Q[m][2] + Q[n][2]) / 2 / r; lay[z < 0 ? 0 : z > 0.72 ? 1 : 2].push(Q[m], Q[n]); } lay.forEach((q, j) => { g.beginPath(); for (let k = 0; k < q.length; k += 2) { g.moveTo(q[k][0], q[k][1]); g.lineTo(q[k + 1][0], q[k + 1][1]); } g.lineWidth = j === 2 && i ? 1.3 : 0.9; g.strokeStyle = col(j === 2 ? mix(cb, WHITE, 0.3) : cb, al * [0.2, 0.22, 0.85][j] * (gb + 0.4 * lv)); g.stroke(); }); });
    const r1 = 1.2 * u * (1 + 0.035 * br + 0.14 * lv + 0.1 * fl); ball(r1 * 1.75, [[0, cb, 0.7 * gb], [0.5, cb, 0.36 * gb], [1, c0, 0]]); g.globalCompositeOperation = 'source-over'; ball(r1, [[0, mix(cb, WHITE, 0.62), 1], [0.55, mix(cb, WHITE, 0.4), 1], [0.86, mix(cb, WHITE, 0.12), 1], [1, mix(cb, c0, 0.5), 0.9]]);      // the plasma ball, with its currents
    g.save(); circle(r1 * 0.97); g.clip(); g.beginPath(); for (let i = 0; i < 26; i++) { const a = i * 2.4 + t * 0.06, d0 = Math.sqrt((i + 0.5) / 26) * r1, x = Math.cos(a) * d0, y = Math.sin(a) * d0, q = r1 * 0.2, s = Math.sin(t * 0.5 + i * 1.7); g.moveTo(x, y); g.bezierCurveTo(x + q * s, y + q, x - q, y - q * s, x + q * Math.cos(i * 5), y + q * Math.sin(i * 7)); } g.lineWidth = Math.max(0.8, r1 * 0.022); g.strokeStyle = col(mix(cb, c0, 0.45), 0.32); g.stroke(); g.restore();
    half(true); cubes(true); g.globalCompositeOperation = 'lighter';
  }
  function draw(full) {
    frames++;
    const d = dpr, R = S * (hud ? 0.385 : 0.47), c0 = C[0], c1 = C[1], c2 = C[2], cb = C[3];
    const wL = W[1], wT = W[2], wS = W[3], wA = W[4], gb = P[5];
    const br = (0.5 + 0.5 * Math.sin(t * TAU / 4.8)) * P[2], stb = F.stb, fl = F.fl;
    const lv = L * (wL + wS), hot = gb + 0.35 * lv + 0.5 * fl + 0.25 * stb;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalCompositeOperation = 'source-over';
    g.clearRect(0, 0, cv.width, cv.height);
    if (!S) return;
    g.setTransform(d, 0, 0, d, S * d / 2, S * d / 2);
    g.globalCompositeOperation = 'lighter';
    g.lineCap = 'butt';
    let gr;
    if (full) {                            // halo + anamorphic streak
      gr = g.createRadialGradient(0, 0, R * 0.08, 0, 0, R * 1.04);
      const ha = (0.14 + 0.06 * br + 0.16 * lv + 0.3 * fl + 0.1 * stb) * hot;
      gr.addColorStop(0, col(c0, ha)); gr.addColorStop(0.45, col(c0, ha * 0.32)); gr.addColorStop(1, col(c0, 0));
      g.fillStyle = gr; g.fillRect(-R * 1.04, -R * 1.04, R * 2.08, R * 2.08);
      g.save(); g.scale(1, 0.035);
      gr = g.createRadialGradient(0, 0, 0, 0, 0, R * 1.05);
      gr.addColorStop(0, col(c2, (0.35 + 0.3 * lv + 0.6 * fl) * hot)); gr.addColorStop(1, col(c0, 0));
      g.fillStyle = gr; g.fillRect(-R * 1.05, -R * 1.05, R * 2.1, R * 2.1);
      g.restore();
    }

    let k = 0; for (let i = 1; i < 5; i++) if (W[i] > W[k]) k = i;
    if (hud) hudRing(k, gb, stb);
    // outer graduations; the level lights them like a meter rising from the bottom
    if (!hud) {
    const nt = NT[tier], lit = L * (wL + 0.5 * wS) + 0.08 * (1 - wL - wS) * (0.5 + 0.5 * Math.sin(t * 1.3));
    g.beginPath();
    let nl = 0;
    for (let i = 0; i < nt; i++) {
      const a = rot[0] * (full ? 1 : 0) + (i * TAU) / nt, m = i % 10 === 0 ? 0.075 : i % 5 === 0 ? 0.05 : 0.028;
      const ca = Math.cos(a), sa = Math.sin(a), r0 = R * 0.975, r1 = R * (0.975 - m);
      const u = Math.abs(((a - Math.PI / 2) % TAU + TAU) % TAU - Math.PI) / Math.PI;   // 1 at the bottom, 0 at the top
      if (1 - u < lit * 1.05 || (wA > 0.3 && i % 10 < 3)) { lit4[nl++] = ca; lit4[nl++] = sa; lit4[nl++] = r0; lit4[nl++] = r1; }
      else { g.moveTo(r0 * ca, r0 * sa); g.lineTo(r1 * ca, r1 * sa); }
    }
    g.lineWidth = 1; g.strokeStyle = col(c0, 0.42 * gb); g.stroke();
    if (nl) {
      g.beginPath();
      for (let i = 0; i < nl; i += 4) { g.moveTo(lit4[i + 2] * lit4[i], lit4[i + 2] * lit4[i + 1]); g.lineTo(lit4[i + 3] * lit4[i], lit4[i + 3] * lit4[i + 1]); }
      glow(wA > 0.5 ? c1 : c2, 0.85 * (wA > 0.3 ? 0.35 + 0.65 * stb : 1), 1.4);
    }
    g.beginPath();                          // cardinal notches
    for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2 + Math.PI / 4; g.moveTo(R * Math.cos(a - 0.05), R * Math.sin(a - 0.05)); g.arc(0, 0, R, a - 0.05, a + 0.05); }
    glow(c1, 0.7 * gb, 2);

    }
    if (!hud || (full && design !== 'nexus')) {                    // segmented ring (the old orb's dashed r1): listening thickens it with the level, alert strobes it
    arcs(R * (0.835 + 0.02 * L * wL), rot[2], SEG, 1);
    glow(stb > 0.5 ? c1 : c0, (0.62 + 0.3 * lv + 0.4 * stb) * gb * (full ? 1 : 0.8), R * (0.018 + 0.016 * L * wL));
    // scanning comet (two in thinking)
    const nc = wT > 0.5 ? 2 : 1, rr = R * (full ? 0.775 : 0.8);
    for (let j = 0; j < nc; j++) {
      const h = rot[6] + j * Math.PI;
      for (let i = 0; i < 8; i++) {
        g.beginPath(); g.arc(0, 0, rr, h - (i + 1) * 0.2, h - i * 0.2);
        g.lineWidth = R * 0.01; g.strokeStyle = col(c2, (1 - i / 8) * (1 - i / 8) * 0.8 * gb); g.stroke();
      }
      g.beginPath(); g.arc(rr * Math.cos(h), rr * Math.sin(h), R * 0.011, 0, TAU); g.fillStyle = col(c2, 0.95); g.fill();
    }
    }
    // ripples
    for (let i = 0; i < rip.length; i++) {
      const q = rip[i], kk = (t - q[0]) / 1.3;
      if (kk < 0 || kk > 1) continue;
      const e = 1 - (1 - kk) * (1 - kk) * (1 - kk);
      circle(R * (q[1] > 0 ? (full ? 0.36 : 0.62) + (full ? 0.66 : 0.4) * e : 0.96 - (full ? 0.56 : 0.3) * e));
      glow(wA > 0.5 ? c0 : c2, q[2] * (1 - kk) * (1 - kk) * 0.7, 1.5);
    }
    if (wA > 0.02) {                       // alert: warning marks on the diagonals
      g.beginPath();
      for (let i = 0; i < 4; i++) {
        const a = Math.PI / 4 + i * Math.PI / 2, ca = Math.cos(a), sa = Math.sin(a), r = R * 0.93, z = R * 0.045;
        g.moveTo((r - z) * ca, (r - z) * sa); g.lineTo(r * ca - z * 0.7 * sa, r * sa + z * 0.7 * ca); g.lineTo(r * ca + z * 0.7 * sa, r * sa - z * 0.7 * ca); g.closePath();
      }
      g.fillStyle = col(c1, wA * (0.3 + 0.7 * stb)); g.fill();
    }
    if (!full) return;

    if (design === 'nexus') { if (three !== 'loading') flatNexus(S * 0.106, gb, lv, br, fl); return; }      // while the real one loads: the ring alone, never a second look
    // ---- the flat core (no WebGL): dotted ring, reactor coils, waveform, electrons, particles, lens
    g.beginPath(); g.arc(0, 0, R * 0.745, rot[4], rot[4] + TAU);
    g.setLineDash([1, R * 0.03]); g.lineWidth = 1.6; g.strokeStyle = col(c1, 0.55 * gb); g.stroke(); g.setLineDash([]);
    const r0 = R * (0.62 + 0.02 * L * wL), r1 = R * (0.71 + 0.03 * L * (wL + wS));
    const coil = (i) => {
      const a = rot[3] * 1.5 + i * TAU / 10, b = a + TAU / 10 * 0.74;
      g.moveTo(r1 * Math.cos(a), r1 * Math.sin(a)); g.arc(0, 0, r1, a, b); g.arc(0, 0, r0, b, a, true); g.closePath();
    };
    for (let i = 0; i < 10; i++) {
      const on = wS * L * (0.5 + 0.5 * Math.sin(i * 1.9 + t * 7)) + wL * L * 0.5 + wA * ((i + Math.floor(t * 2.5)) % 2 ? stb : 0.1) + 0.06 + 0.04 * br;
      g.beginPath(); coil(i); g.fillStyle = col(wA > 0.5 && i % 2 ? c1 : c0, on * 0.55 * gb); g.fill();
    }
    g.beginPath();
    for (let i = 0; i < 10; i++) coil(i);
    glow(c0, 0.55 * gb, 1);
    circle(R * 0.585); g.lineWidth = 1; g.strokeStyle = col(c0, 0.3 * gb); g.stroke();
    if (wL > 0.02) {                       // listening: three thin rings breathe with the level
      for (let i = 0; i < 3; i++) {
        const e = 0.5 + 0.5 * Math.sin(t * (3.1 + i * 1.7) + i * 2);
        circle(R * (0.455 + i * 0.05 + (0.025 + 0.02 * i) * L * e));
        glow(i === 1 ? c2 : c0, wL * (0.18 + 0.6 * L * e) * gb, 1);
      }
    }
    const nb = NB[tier], rb = R * (0.4 + 0.03 * br), amp = L * P[3];
    g.beginPath();
    for (let i = 0; i < nb; i++) {
      const a = -Math.PI / 2 + (i * TAU) / nb, m = Math.min(i, nb - i), q = m / (nb / 2), h = Math.sin(m * 12.9898) * 43758.5453 % 1;
      const s = (0.55 + 0.45 * Math.sin(q * 11 + t * 9.3) * Math.cos(q * 5.3 - t * 6.1)) * (0.55 + 0.45 * Math.sin(t * 13 + h * 40));
      const len = R * (0.012 + 0.24 * amp * s * (1.15 - 0.5 * q) + 0.03 * wT * (0.5 + 0.5 * Math.sin(i * 0.8 - t * 12)));
      const ca = Math.cos(a), sa = Math.sin(a), ri = rb - Math.min(len * 0.35, R * 0.05);
      g.moveTo(ri * ca, ri * sa); g.lineTo((rb + len) * ca, (rb + len) * sa);
      tips[i * 2] = (rb + len) * ca; tips[i * 2 + 1] = (rb + len) * sa;
    }
    g.lineCap = 'round';
    glow(wS > 0.5 ? c2 : c0, (0.55 + 0.4 * lv) * gb, Math.max(1, (TAU * rb / nb) * 0.38));
    g.lineCap = 'butt';
    if (tier > 1 && amp > 0.05) {
      g.beginPath(); g.moveTo(tips[0], tips[1]);
      for (let i = 2; i < nb * 2; i += 2) g.lineTo(tips[i], tips[i + 1]);
      g.closePath(); g.lineWidth = 1; g.strokeStyle = col(c0, clamp(amp * 2, 0, 0.7) * gb); g.stroke();
    }
    if (wT > 0.02) {                       // thinking: electrons on three orbits
      for (let i = 0; i < 3; i++) {
        const tilt = rot[5] * 0.3 + i * TAU / 3, rx = R * 0.56, ry = R * 0.17, ph = orb[i];
        g.beginPath(); g.ellipse(0, 0, rx, ry, tilt, 0, TAU); g.lineWidth = 1; g.strokeStyle = col(c1, 0.22 * wT); g.stroke();
        for (let j = 0; j < 4; j++) {
          g.beginPath(); g.ellipse(0, 0, rx, ry, tilt, ph - (j + 1) * 0.28, ph - j * 0.28);
          g.lineWidth = 2.2 - j * 0.4; g.strokeStyle = col(c2, (1 - j / 4) * 0.8 * wT); g.stroke();
        }
        const x = rx * Math.cos(ph), y = ry * Math.sin(ph), ct = Math.cos(tilt), sn = Math.sin(tilt);
        g.beginPath(); g.arc(x * ct - y * sn, x * sn + y * ct, R * 0.018, 0, TAU); g.fillStyle = col(c2, wT); g.fill();
      }
    }
    const np = NP[tier], pull = 1 - 0.18 * L * wL, push = 0.14 * L * wS, trail = Math.min(0.5, P[4] * 0.05);
    for (let b = 0; b < 3; b++) {
      g.beginPath();
      for (let i = b; i < np; i += 3) {
        const r = R * pr[i] * (pull + push * (0.5 + 0.5 * Math.sin(pa[i] * 3 + t * 6)) + wA * 0.03 * Math.sin(t * 40 + i));
        if (trail > 0.12) {
          const a = pa[i], len = trail * Math.abs(pw[i]) * 3, a0 = pw[i] > 0 ? a - len : a;
          g.moveTo(r * Math.cos(a0), r * Math.sin(a0)); g.arc(0, 0, r, a0, a0 + len);
        } else { const z = ps[i] * (0.7 + 0.3 * gb); g.rect(r * Math.cos(pa[i]) - z / 2, r * Math.sin(pa[i]) - z / 2, z, z); }
      }
      const tw = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(t * (1.2 + b * 0.7) + b * 2.1));
      if (trail > 0.12) { g.lineWidth = 1.2; g.strokeStyle = col(b ? c0 : c2, tw * 0.75 * gb); g.stroke(); }
      else { g.fillStyle = col(b ? c0 : c2, tw * 0.8 * gb); g.fill(); }
    }
    const cr = R * (0.33 + 0.025 * pulse * P[2] + 0.05 * L * (wS + 0.6 * wL) + 0.05 * fl);
    circle(cr); glow(c0, (0.85 + 0.15 * lv) * gb, R * 0.016);
    if (wT > 0.02) {
      g.beginPath();
      for (let j = 0; j < 2; j++) { const a = rot[6] * 1.7 + j * Math.PI; g.moveTo(cr * Math.cos(a), cr * Math.sin(a)); g.arc(0, 0, cr, a, a + 1.1); }
      glow(c2, wT, R * 0.022);
    }
    arcs(R * 0.22, -rot[4] * 1.4, [0, 0.13, 0.166, 0.13, 0.333, 0.13, 0.5, 0.13, 0.666, 0.13, 0.833, 0.13], 1);
    glow(c1, 0.6 * gb, R * 0.01);
    gr = g.createRadialGradient(0, 0, 0, 0, 0, cr * 1.15);
    const ci = clamp((0.75 + 0.25 * br + 0.45 * lv + 0.8 * fl + 0.4 * stb) * gb, 0, 1.4);
    gr.addColorStop(0, col(c2, ci)); gr.addColorStop(0.18, col(c2, ci * 0.85)); gr.addColorStop(0.45, col(cb, ci * 0.45)); gr.addColorStop(1, col(c0, 0));
    g.fillStyle = gr; g.fillRect(-cr * 1.15, -cr * 1.15, cr * 2.3, cr * 2.3);
  }

  // ---------------------------------------------------------------- API
  fit(); blend();
  if (still) snap(); else kick();
  return {
    setState(s) {
      const i = STATES.indexOf(s);
      if (dead || i < 0 || i === st) return;
      st = i;
      if (i === 4) flareAt = t;
      ring(1, i === 4 ? 1 : 0.5);
      if (r3) r3.burst(i);
      if (still) snap(); else kick();
    },
    /** the computer's numbers for the ring; full = a computer's wide page (its own panel shows the power), quiet = no words on the ring (a short screen) */
    setStats(x, full, quiet) { if (dead) return; pc = x || null; wideHud = !!full; bare = !!quiet; labKey = ''; if (still) snap(); },
    /** how far a job is, 0..1: the plates of the ring stay lit that far (0 = no job) */
    setWork(v) { jobAt = clamp(+v || 0, 0, 1); if (r3 && r3.work) r3.work(jobAt); },
    setLevel(v) {
      if (dead) return;
      v = +v; lvIn = v > 0 ? (v > 1 ? 1 : v) : 0; lvAt = performance.now();
    },
    setTheme(th) {
      if (dead || !th || (typeof th === 'string' && !NAMED[th])) return;
      theme = themeOf(th); PAL = palette(theme); reds(); blend(); labKey = '';
      if (r3) { r3.theme(theme); rewarm(); }
      if (still) snap();
    },
    setDesign(name) {
      if (dead || DESIGNS.indexOf(name) < 0 || name === design) return;
      design = name;
      if (r3) { r3.design(name); rewarm(); }
      if (still) snap();
    },
    hold(on) { if (dead || held === !!on) return; held = !!on; last = 0; if (!held) kick(); },
    destroy() {
      if (dead) return;
      dead = true;
      if (raf) cancelAnimationFrame(raf);
      raf = 0;
      document.removeEventListener('visibilitychange', onVis);
      document.removeEventListener('scroll', onScroll, true); clearTimeout(scrollT);
      if (mq) { if (mq.removeEventListener) mq.removeEventListener('change', onMq); else if (mq.removeListener) mq.removeListener(onMq); }
      if (io) io.disconnect();
      if (ro) ro.disconnect();
      clearTimeout(retry);
      drop3D();
      box.remove();
    },
    stats: () => ({ state: STATES[st], level: +L.toFixed(3), design, effects: EFFECTS[tier ? Math.min(tier, 3) : 1], tier, three, fps, ms: +ms0.toFixed(2),
      frames, frames3, running: !!raf, reduced: still, dpr, post: r3 ? r3.post() : null }),
  };
}

// ==================================================================== the 3D scene (Three.js)
const NOISE = `vec3 mod289(vec3 x){return x-floor(x*(1./289.))*289.;} vec4 mod289(vec4 x){return x-floor(x*(1./289.))*289.;}
vec4 permute(vec4 x){return mod289(((x*34.)+1.)*x);} vec4 taylorInvSqrt(vec4 r){return 1.79284291400159-.85373472095314*r;}
float snoise(vec3 v){ const vec2 C=vec2(1./6.,1./3.); const vec4 D=vec4(0.,.5,1.,2.);
  vec3 i=floor(v+dot(v,C.yyy)); vec3 x0=v-i+dot(i,C.xxx); vec3 g=step(x0.yzx,x0.xyz); vec3 l=1.-g; vec3 i1=min(g.xyz,l.zxy); vec3 i2=max(g.xyz,l.zxy);
  vec3 x1=x0-i1+C.xxx; vec3 x2=x0-i2+C.yyy; vec3 x3=x0-D.yyy; i=mod289(i);
  vec4 p=permute(permute(permute(i.z+vec4(0.,i1.z,i2.z,1.))+i.y+vec4(0.,i1.y,i2.y,1.))+i.x+vec4(0.,i1.x,i2.x,1.));
  float n_=.142857142857; vec3 ns=n_*D.wyz-D.xzx; vec4 j=p-49.*floor(p*ns.z*ns.z); vec4 x_=floor(j*ns.z); vec4 y_=floor(j-7.*x_);
  vec4 x=x_*ns.x+ns.yyyy; vec4 y=y_*ns.x+ns.yyyy; vec4 h=1.-abs(x)-abs(y); vec4 b0=vec4(x.xy,y.xy); vec4 b1=vec4(x.zw,y.zw);
  vec4 s0=floor(b0)*2.+1.; vec4 s1=floor(b1)*2.+1.; vec4 sh=-step(h,vec4(0.)); vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy; vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
  vec3 p0=vec3(a0.xy,h.x); vec3 p1=vec3(a0.zw,h.y); vec3 p2=vec3(a1.xy,h.z); vec3 p3=vec3(a1.zw,h.w);
  vec4 norm=taylorInvSqrt(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3))); p0*=norm.x; p1*=norm.y; p2*=norm.z; p3*=norm.w;
  vec4 m=max(.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.); m=m*m;
  return 42.*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3))); }
float fbm(vec3 p){ float f=0., a=.5; for(int i=0;i<OCT;i++){ f+=a*snoise(p); p*=2.03; a*=.5; } return f; }`;
const VN = 'varying vec3 vN, vP, vV; void main(){ vN = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position, 1.); vV = normalize(-mv.xyz); vP = position; gl_Position = projectionMatrix * mv; }';
const VUV = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }';
const TAIL = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}';

function makeReactor(T, RC, canvas, context, attrs, design0, tier0, theme0, hud) {
  const ren = new T.WebGLRenderer(Object.assign({ canvas, context }, attrs));
  ren.setClearColor(0x000000, 0);
  ren.toneMapping = T.ACESFilmicToneMapping; ren.toneMappingExposure = 0.95; ren.outputColorSpace = T.SRGBColorSpace;
  const scene = new T.Scene(), cam = new T.PerspectiveCamera(30, 1, 0.1, 200);
  cam.position.set(0, 2.1, 17.8); cam.lookAt(0, -0.35, 0);
  const aimCam = (name) => { if (name === 'nexus') { cam.position.set(0, 2.2, 17.8); cam.lookAt(0, 0, 0); } else { cam.position.set(0, 2.1, 17.8); cam.lookAt(0, -0.35, 0); } };
  // the OLYMPUS render core on this renderer: the reactor keeps its own studio environment (tinted per theme), its own
  // effects tiers (the core's adapt() steps them) and its look (display space: its glows were tuned on screen colours);
  // a transparent canvas, so the bloom lights the page behind the core
  const rc = RC ? RC.createRenderer({ renderer: ren, scene, camera: cam, alpha: true, env: 'none', exposure: 0.95, space: 'display',
    quality: EFFECTS[tier0], adapt: false, autoSize: false, fitCamera: false, bloom: hud ? { strength: 0.55, radius: 0.6, threshold: 0.85 } : { strength: 0.25, radius: 0.5, threshold: 0.9 },
    grade: { vignette: 0, grain: 0.02, saturation: 1.1 } }) : null;
  const bloomTint = { tint: new T.Color() }, WHITE3 = new T.Color(1, 1, 1);
  // additive that keeps the canvas transparent (alpha untouched), so glows light the page behind instead of covering it
  const ADD = { transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.SrcAlphaFactor, blendDst: T.OneFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor };
  const K = { main: new T.Color(), acc: new T.Color(), hot: new T.Color(), core: new T.Color(), deep: new T.Color(), bad: new T.Color(1, 0.08, 0.15) };
  const KEYS = ['main', 'acc', 'hot', 'core', 'deep'];
  const U = { uT: { value: 0 }, uPix: { value: 500 }, uSw: { value: 0 }, uB: { value: 1 }, uW: { value: 1 }, uE: { value: 0.3 }, uRun: { value: 0 }, uAmt: { value: 0 }, uFill: { value: 0 }, uFillA: { value: 0 } };      // uE = how bright the ball shines on the rings; uRun / uAmt = light that runs through their plates; uFill = the plates that stay lit while a job runs
  const OCT = tier0 > 2 ? 5 : tier0 > 1 ? 4 : 3;
  const tiny = tier0 < 2;
  let seed = 11, root = null, env = null, tier = tier0, bAcc = 0, shAcc = 0;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, R = (a, b) => a + rnd() * (b - a);
  let job = 0, glows, rings, bolts, shocks, sats, spin, parts, X;        // per design
  const dummy = new T.Object3D(), V = (x, y, z) => new T.Vector3(x, y, z);
  const gm = (key, k, boost, add) => { const m = new T.MeshBasicMaterial(add ? Object.assign({}, ADD, add) : {}); glows.push([m, key, k, boost || 0]); return m; };
  const sh = (fs, uniforms, x) => new T.ShaderMaterial(Object.assign({}, ADD, { uniforms, vertexShader: VN, fragmentShader: fs + TAIL }, x));
  // glow falloff for halo tubes / shells: bright where the surface faces you, fading to the silhouette
  const halo = (key, k, boost, p) => { const u = { c: { value: new T.Color() }, p: { value: p || 2 } }; glows.push([u.c, key, k, boost || 0, 1]);
    return sh('uniform vec3 c; uniform float p; varying vec3 vN, vP, vV; void main(){ gl_FragColor = vec4(c * pow(abs(dot(vN, vV)), p), 1.);', u); };
  const texs = [];
  function tex(n, paint) { const c = document.createElement('canvas'); c.width = c.height = n; paint(c.getContext('2d'), n); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; texs.push(t); return t; }
  const dot = tex(128, (g, n) => { const r = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); r.addColorStop(0, '#fff'); r.addColorStop(0.25, 'rgba(255,255,255,.45)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, n, n); });
  const streak = tex(256, (g, n) => {
    const l = g.createLinearGradient(0, 0, n, 0); l.addColorStop(0, 'rgba(255,255,255,0)'); l.addColorStop(0.5, '#fff'); l.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = l; for (let k = 0; k < 6; k++) { g.globalAlpha = 0.18; g.fillRect(0, n / 2 - k, n, k * 2 + 1); }
    const r = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 4); r.addColorStop(0, 'rgba(255,255,255,.9)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.globalAlpha = 0.6; g.fillStyle = r; g.fillRect(0, 0, n, n);
  });
  const sprite = (map, key, k, sx, sy, boost, dt) => { const m = new T.SpriteMaterial(Object.assign({}, ADD, { map, depthTest: !!dt })); glows.push([m, key, k, boost || 0]); const s = new T.Sprite(m); s.scale.set(sx, sy || sx, 1); s.renderOrder = 10; return s; };
  function inst(geo, mat, list) {
    const m = new T.InstancedMesh(geo, mat, list.length);
    list.forEach((p, i) => { dummy.position.set(p[0], p[1], p[2]); dummy.rotation.set(p[3], 0, p[4], 'ZYX'); dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix); });
    return m;
  }
  function envMap() {                      // studio reflections for the chrome: black room, strip lights, tinted panels
    const e = new T.Scene(), main = K.main.clone(), acc = K.acc.clone();
    const box = (w, h, c, i, x, y, z) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: c.clone().multiplyScalar(i), side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); e.add(m); };
    const w = new T.Color(1, 1, 1);
    box(14, 0.5, w, 9, 0, 7, 1); box(0.5, 12, w, 7, -7, 0, 4); box(0.6, 12, w, 6, 7, 1, 3); box(10, 0.4, w, 5, 0, -3, 8);
    box(9, 6, new T.Color(0.68, 0.64, 0.8), 1, 0, 3, 10); box(4, 3, main, 1.8, -5, -3, 9); box(6, 10, main, 3.2, -8, 0, -5); box(6, 10, acc, 2.4, 8, 0, -5); box(16, 4, main, 1.6, 0, -8, 0);
    const pm = new T.PMREMGenerator(ren), t = pm.fromScene(e, 0.015).texture;
    pm.dispose(); e.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } });
    if (env) env.dispose();
    env = t; scene.environment = t;
  }
  function colours(th) {                   // the theme's idle colours, for building (per-frame colours come from the page state)
    const p = palette(th)[0];
    KEYS.forEach((k, i) => K[k].setRGB(p[i][0] / 255, p[i][1] / 255, p[i][2] / 255, T.SRGBColorSpace));
  }
  scene.add(new T.AmbientLight(0xffffff, 0.12));
  const key = new T.DirectionalLight(0xffffff, 1.4); key.position.set(3, 6, 8); scene.add(key);
  const rimA = new T.PointLight(0xffffff, 70, 30); rimA.position.set(-5, 2, -3); scene.add(rimA);
  const rimB = new T.PointLight(0xffffff, 45, 30); rimB.position.set(5, -1, -2); scene.add(rimB);
  const metal = new T.Color();

  // ---------------------------------------------------------------- shared pieces
  function particles(n, place, sz) {      // swirling points: aP = (radius, angle, height) when swirl, else xyz
    const p = new Float32Array(n * 3), s = new Float32Array(n), c = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) { p.set(place(i), i * 3); s[i] = R(sz[0], sz[1]) * (rnd() < 0.03 ? 3 : 1); c[i * 2] = (rnd() * 4) | 0; c[i * 2 + 1] = R(0.6, 1.6); }
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('aP', new T.BufferAttribute(p, 3));
    g.setAttribute('aS', new T.BufferAttribute(s, 1)); g.setAttribute('aC', new T.BufferAttribute(c, 2));
    g.boundingSphere = new T.Sphere(V(0, 0, 0), 12);
    const u = { uPix: U.uPix, uSw: U.uSw, uB: U.uB, uK: { value: 1 }, c0: { value: K.main }, c1: { value: K.hot }, c2: { value: K.acc } };
    const m = new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: u,
      vertexShader: `attribute vec3 aP; attribute float aS; attribute vec2 aC; uniform float uPix, uSw, uK; uniform vec3 c0, c1, c2; varying vec3 vC;
        void main(){ float a = aP.y + uSw / pow(max(aP.x, .5), 1.5); vec3 p = uK > .5 ? vec3(cos(a) * aP.x, aP.z, sin(a) * aP.x) : aP;
          vC = (aC.x < .5 || aC.x > 2.5 ? c0 : aC.x < 1.5 ? c1 : c2) * aC.y;
          vec4 mv = modelViewMatrix * vec4(p, 1.); gl_PointSize = aS * uPix / -mv.z; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: 'uniform float uB; varying vec3 vC; void main(){ float d = length(gl_PointCoord - .5); float a = smoothstep(.5, 0., d); gl_FragColor = vec4(vC * a * a * .9 * uB, 1.);' + TAIL }));
    const pts = new T.Points(g, m); pts.frustumCulled = false; parts.push([g, n]); return [pts, u];
  }
  function bolt() {                        // a jagged lightning arc: a hot core tube inside a glow tube, regrown on each strike
    const b = new T.Group(); b.add(new T.Mesh(new T.BufferGeometry(), X.boltHot), new T.Mesh(new T.BufferGeometry(), X.boltGlow)); b.visible = false; b.life = 0; return b;
  }
  function strike(b, r0, r1) {
    const u = V(R(-1, 1), R(-1, 1), R(-0.2, 1)).normalize(), a = u.clone().multiplyScalar(r0), e = u.clone().multiplyScalar(R(r1[0], r1[1]));
    const d = e.clone().sub(a), p1 = V(0, 0, 0).crossVectors(d, V(0, 1, 0.3)).normalize(), p2 = V(0, 0, 0).crossVectors(d, p1).normalize(), pts = [], jit = R(0.12, 0.25);
    for (let i = 0; i <= 12; i++) { const k = i / 12, en = Math.sin(k * Math.PI); pts.push(a.clone().lerp(e, k).addScaledVector(p1, R(-1, 1) * jit * en).addScaledVector(p2, R(-1, 1) * jit * en)); }
    const cu = new T.CatmullRomCurve3(pts);
    b.children[0].geometry.dispose(); b.children[0].geometry = new T.TubeGeometry(cu, 28, 0.014, 4);
    b.children[1].geometry.dispose(); b.children[1].geometry = new T.TubeGeometry(cu, 28, 0.065, 5);
    b.life = R(0.12, 0.34);
  }
  function techRing(R0, tube, tilt, ns, gb) {     // chrome torus, energy strips, machined blocks and bolt heads (instanced)
    const piv = new T.Group(), tg = new T.Group(), sp = new T.Group();
    piv.add(tg); tg.add(sp); tg.rotation.set(tilt[0], tilt[1], tilt[2]);
    sp.add(new T.Mesh(new T.TorusGeometry(R0, tube, tiny ? 12 : 20, tiny ? 120 : 200), X.chrome));
    for (let i = 0; i < ns; i++) {
      const s = new T.Mesh(new T.TorusGeometry(R0 + tube * 0.84, tube * 0.24, 6, 60, TAU / ns * R(0.35, 0.8)), X.strip);
      s.rotation.z = i * TAU / ns + rnd(); sp.add(s);
    }
    sp.add(new T.Mesh(new T.TorusGeometry(R0, tube * 2.6, 8, 120), X.ringGlow));
    const Lz = [[], [], [], []], bl = new T.BoxGeometry(tube * 1.5, tube * 2.6, tube * 2.6), bo = new T.CylinderGeometry(tube * 0.35, tube * 0.35, tube * 2.9, 10);
    for (let i = 0; i < gb; i++) {
      const a = (i / gb) * TAU + 0.13, c = Math.cos(a), s = Math.sin(a), r1 = R0 + tube * 0.2;
      Lz[i % 4 ? 1 : 0].push([R0 * c, R0 * s, 0, 0, a]);
      if (i % 2 === 0) Lz[i % 4 ? 3 : 2].push([r1 * c, r1 * s, 0, Math.PI / 2, a]);
    }
    [[bl, X.chrome2], [bl, X.gun], [bo, X.boltH], [bo, X.boltM]].forEach((q, i) => { if (Lz[i].length) sp.add(inst(q[0], q[1], Lz[i])); });
    const a = rnd() * TAU, nd = new T.Mesh(new T.SphereGeometry(tube * 1.4, 16, 12), X.node); nd.position.set(Math.cos(a) * R0, Math.sin(a) * R0, 0); sp.add(nd);
    return { piv, tg, sp, tilt };
  }
  function floor(r, y, dialR) {           // grid floor, holographic projector dial, light pool and beam
    {
      const gu = { c: { value: new T.Color() } }; glows.push([gu.c, 'main', 0.2, 0, 1]);
      const grid = new T.Mesh(new T.PlaneGeometry(40, 40), new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: gu, vertexShader: VUV, extensions: { derivatives: true },
        fragmentShader: `uniform vec3 c; varying vec2 vUv; void main(){ vec2 p = vUv * 40.; vec2 g = abs(fract(p - .5) - .5) / fwidth(p); float l = 1. - min(min(g.x, g.y), 1.);
          float d = length(vUv - .5) * 40.; gl_FragColor = vec4(c * l * smoothstep(10., 2.5, d), 1.);` + TAIL })));
      grid.rotation.x = -Math.PI / 2; grid.position.y = y + 0.01; r.add(grid); X.grid = grid;
    }
    const dt = tex(512, (g) => {
      const C = 256; g.strokeStyle = g.fillStyle = '#fff';
      const ring = (rr, w, a0, a1, al) => { g.globalAlpha = al; g.lineWidth = w; g.beginPath(); g.arc(C, C, rr, a0, a1); g.stroke(); };
      ring(250, 1.5, 0, 7, 0.9); ring(235, 0.8, 0, 7, 0.5); ring(165, 1, 0, 7, 0.6); ring(150, 5, 0.3, 1.9, 0.5); ring(150, 5, 2.4, 3.3, 0.5); ring(150, 5, 3.9, 5.6, 0.5);
      for (let i = 0; i < 180; i++) { const a = i * Math.PI / 90, l = i % 15 ? 7 : 17; g.globalAlpha = i % 15 ? 0.55 : 1; g.lineWidth = i % 15 ? 1 : 2; g.beginPath(); g.moveTo(C + Math.cos(a) * 234, C + Math.sin(a) * 234); g.lineTo(C + Math.cos(a) * (234 - l), C + Math.sin(a) * (234 - l)); g.stroke(); }
      for (let i = 0; i < 48; i++) { const a = i * Math.PI / 24; g.globalAlpha = 0.7; g.beginPath(); g.arc(C + Math.cos(a) * 197, C + Math.sin(a) * 197, i % 4 ? 1.5 : 3.5, 0, 7); g.fill(); }
    });
    const du = { t: { value: dt }, c: { value: new T.Color() } }; glows.push([du.c, 'dial', 1.25, 0, 1]);
    const dial = new T.Mesh(new T.PlaneGeometry(dialR * 2, dialR * 2), new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: du, vertexShader: VUV,
      fragmentShader: 'uniform sampler2D t; uniform vec3 c; varying vec2 vUv; void main(){ gl_FragColor = vec4(c * texture2D(t, vUv).r, 1.);' + TAIL })));
    dial.rotation.x = -Math.PI / 2; dial.position.y = y + 0.02; r.add(dial);
    const pu = { c: { value: new T.Color() } }; glows.push([pu.c, 'dial', 0.8, 0, 1]);
    const pool = new T.Mesh(new T.PlaneGeometry(10, 10), new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: pu, vertexShader: VUV,
      fragmentShader: 'uniform vec3 c; varying vec2 vUv; void main(){ float d = length(vUv - .5) * 2.; gl_FragColor = vec4(c * pow(max(0., 1. - d), 2.4), 1.);' + TAIL })));
    pool.rotation.x = -Math.PI / 2; pool.position.y = y + 0.03; r.add(pool);
    const bu = { c: { value: new T.Color() } }; glows.push([bu.c, 'dial', 0.07, 0, 1]);
    const h = -1.2 - y, beam = new T.Mesh(new T.CylinderGeometry(1.1, dialR * 0.95, h, 48, 1, true), new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: bu, vertexShader: VUV, side: T.DoubleSide,
      fragmentShader: 'uniform vec3 c; varying vec2 vUv; void main(){ float v = vUv.y; gl_FragColor = vec4(c * (1. - v) * (1. - v) * (.85 + .15 * sin(vUv.x * 150.8)), 1.);' + TAIL })));
    beam.position.y = y + h / 2; r.add(beam);
    return dial;
  }
  function eq(d, rad, n) {
    const m = new T.InstancedMesh(new T.BoxGeometry(0.045, 1, 0.045), gm('hot', 1.3, 1, { opacity: 0.9 }), n);
    m.frustumCulled = false; d.add(m); X.eq = [m, rad, n];
  }
  function globe(r, rad) {                 // the hologram globe of the old scene: meridians and parallels
    const p = [], s = (a, b) => [rad * Math.sin(a) * Math.cos(b), rad * Math.cos(a), rad * Math.sin(a) * Math.sin(b)];
    for (let i = 0; i < 12; i++) for (let j = 0; j < 48; j++) p.push(...s(j / 48 * TAU, i / 12 * Math.PI), ...s((j + 1) / 48 * TAU, i / 12 * Math.PI));
    for (let i = 1; i < 8; i++) for (let j = 0; j < 48; j++) p.push(...s(i / 8 * Math.PI, j / 48 * TAU), ...s(i / 8 * Math.PI, (j + 1) / 48 * TAU));
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3));
    const m = new T.LineBasicMaterial(Object.assign({}, ADD, { opacity: 0.16 })); glows.push([m, 'main', 1, 0]);
    const l = new T.LineSegments(g, m); r.add(l); return l;
  }

  // ---- the October core's own parts
  /** faceted glass: every triangle's edge glows, its face is a breath of light that thickens toward the silhouette */
  function facets(geo, key, k, o) {
    const g = geo.index ? geo.toNonIndexed() : geo, n = g.attributes.position.count, b = new Float32Array(n * 3); if (g !== geo) geo.dispose();
    for (let i = 0; i < n; i++) b[i * 3 + i % 3] = 1; g.setAttribute('aB', new T.BufferAttribute(b, 3));
    const u = { c: { value: new T.Color() }, h: { value: K.hot }, w: { value: o.w || 1.2 }, f: { value: o.face || 0.05 }, hol: { value: o.hollow || 0 }, uT: U.uT }; glows.push([u.c, key, k, o.boost || 0, 1]);
    return new T.Mesh(g, new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: u, side: T.DoubleSide, extensions: { derivatives: true },
      vertexShader: 'attribute vec3 aB; varying vec3 vB, vN, vV, vP; void main(){ vB = aB; vP = position; vN = normalize(normalMatrix * normalize(position)); vec4 m = modelViewMatrix * vec4(position, 1.); vV = normalize(-m.xyz); gl_Position = projectionMatrix * m; }',
      fragmentShader: `uniform vec3 c, h; uniform float w, f, uT, hol; varying vec3 vB, vN, vV, vP; void main(){ vec3 d = fwidth(vB), e = vB / max(d, vec3(1e-5)); float m = min(min(e.x, e.y), e.z);
        float l = 1. - smoothstep(w * .5, w * .5 + 1., m), g = exp(-m / (w * 2.2)) * .16, z = dot(vN, vV), front = gl_FrontFacing ? 1. : .38, rim = pow(1. - abs(z), 2.);
        float run = .7 + .3 * sin(vP.y * 5. + vP.x * 3. - uT * 1.3); gl_FragColor = vec4((c * (g + rim * .16 + f) + mix(c, h, .35) * l * .8 * mix(1., .06 + .94 * smoothstep(.14, .52, 1. - abs(z)), hol)) * front * run, 1.);` + TAIL })));
  }
  /** a ring made of machined segments with light showing through the joints */
  function segRing(R0, tube, tilt, n, mat, seam, pale) {
    const piv = new T.Group(), tg = new T.Group(), sp = new T.Group(); piv.add(tg); tg.add(sp); tg.rotation.set(tilt[0], tilt[1], tilt[2]);
    const arc = TAU / n * (pale ? 0.955 : 0.93), m = new T.InstancedMesh(new T.TorusGeometry(R0, tube, tiny ? 10 : 18, Math.max(3, Math.round((tiny ? 110 : 190) / n)), arc), mat, n);
    for (let i = 0; i < n; i++) { dummy.position.set(0, 0, 0); dummy.scale.setScalar(1); dummy.rotation.set(0, 0, i * TAU / n); dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix); }
    sp.add(m, new T.Mesh(new T.TorusGeometry(R0, tube * (pale ? 0.86 : 0.8), 8, tiny ? 90 : 160), seam)); if (pale && !X.nexus) sp.add(new T.Mesh(new T.TorusGeometry(R0, tube * 2.3, 8, 110), X.ringGlow));
    return { piv, tg, sp, tilt };
  }
  function comet(rr, len) {                // a light trail that dies away behind its satellite
    const n = 40, p = new Float32Array((n + 1) * 6), a = new Float32Array((n + 1) * 2), ix = [];
    for (let i = 0; i <= n; i++) { const q = -len * i / n, w = 0.032 * (1 - i / n); for (let j = 0; j < 2; j++) { const r = rr + (j ? w : -w); p.set([Math.cos(q) * r, Math.sin(q) * r, 0], (i * 2 + j) * 3); a[i * 2 + j] = Math.pow(1 - i / n, 1.6); } if (i < n) { const v = i * 2; ix.push(v, v + 1, v + 2, v + 1, v + 3, v + 2); } }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('aA', new T.BufferAttribute(a, 1)); g.setIndex(ix);
    const u = { c: { value: K.hot } }; return new T.Mesh(g, new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: u, side: T.DoubleSide, vertexShader: 'attribute float aA; varying float vA; void main(){ vA = aA; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'uniform vec3 c; varying float vA; void main(){ gl_FragColor = vec4(c * vA * .34, 1.);' + TAIL })));
  }

  // ---------------------------------------------------------------- designs
  const BUILD = {
    nexus(r) {                             // measured off his picture of October 7 (1440 x 900): sizes against the ring = 3.55, every tilt from the ring's outline on the screen
      const oc = !!document.documentElement.dataset.oct, ph = document.documentElement.dataset.oct === 'p';      // the screen of October 7: the finer wire, the marbled heart; ph = the phone of that evening: fewer and larger facets, violet outside, a heart with flames (measured ring by ring on his own picture)
      const g = new T.Group(); g.scale.setScalar(1.0); r.add(g); X.nexus = true; X.own = [];
      const toWorld = (x, y, z) => V(x, y, z).applyQuaternion(cam.quaternion), own = (m) => { X.own.push(m); return m; }, L0 = toWorld(0, 0.86, 0.5).normalize();
      // ---- metal: one shader for the three rings and the cubes. seg = plates, w1 / w2 = the bright and the grey plates, rib = fine grooves, dark = 0 satin lavender .. 1 black violet glass
      const METAL = `uniform vec3 uc, uh, up_, L; uniform float seg, rib, dark, glow, way, uE, uRun, uAmt, uFill, uFillA; uniform vec4 w1, w2; varying vec3 vN, vV, vP, vW; varying vec2 vA;
        float is(vec4 w, float i){ vec4 d = abs(w - i); return step(min(min(d.x, d.y), min(d.z, d.w)), .5); }
        void main(){ vec3 c = pow(uc, vec3(.4545)), h = pow(uh, vec3(.4545)), pk = pow(up_, vec3(.4545)); vec3 N = normalize(vN), V = normalize(vV), W = normalize(vW), R = reflect(-V, N); float k = dot(W, L), up = smoothstep(.12, .62, k), f = pow(1. - max(dot(N, V), 0.), 3.);
          float a = vA.x * seg, i = floor(a), e = min(fract(a), 1. - fract(a)) / max(fwidth(a), 1e-5), seam = seg > 0. ? smoothstep(.1, 1.1, e) : 1., b1 = seg > 0. ? is(w1, i) : 0., b2 = seg > 0. ? is(w2, i) : 0.;
          float near = 1. / (1. + dot(vP, vP) * .06), line = exp(-pow((N.y + .52) / .075, 2.)), edge = exp(-pow((N.y - .30) / .10, 2.));
          float q2 = cos(vA.y * 6.2832); vec3 satin = mix(c * .16 + vec3(.02, .0, .05), vec3(.70, .625, .78) * (.24 + .56 * k) * (.90 + .16 * q2), up) + vec3(.95, .85, 1.) * line * .55 - vec3(.10, .09, .10) * edge * (1. - up);
          float s1 = smoothstep(.15, .05, abs(R.x - .60)) * smoothstep(-.55, -.1, R.z + R.y * .3), s2 = smoothstep(.16, .04, abs(R.x + .70)), s3 = smoothstep(.62, .92, R.y);
          vec3 glass = vec3(.17, .115, .245) * (.35 + .85 * pow(max(dot(N, V), 0.), 1.4)) + mix(c, vec3(.93, .88, 1.), .7) * (s1 * (rib > 0. ? .12 : mix(.30, .95, smoothstep(.6, -1.2, vP.y))) + s2 * .16 + s3 * .22) + mix(c, h, .3) * f * .38;
          if (rib > 0.) glass = glass * (.8 + .4 * smoothstep(-.3, .6, sin(vA.x * 6.2832 * rib))) + vec3(.40, .36, .50) * max(k - .30, 0.) * (.55 + .45 * smoothstep(-.4, .6, sin(vA.x * 6.2832 * rib))); vec3 plate = vec3(.47, .42, .58) * (.42 + .62 * max(k, 0.)) + s3 * .25;
          vec3 o = mix(satin, glass, dark); o = mix(o, mix(vec3(.93, .86, .98) * (.50 + .48 * up), plate, dark), b1); o = mix(o, mix(vec3(.30, .24, .42) * (.4 + .7 * up), plate * .62, dark), b2);
          o += pk * near * (.05 + .30 * up * smoothstep(-.6, 1.6, vP.z)) * mix(1., .35, dark) * glow;
          float dist = length(vP), inner = max(dot(W, -vP / max(dist, .001)), 0.); o += mix(pk, h, .25) * inner * inner * uE * 1.5 / (1. + dist * dist * .10) * mix(1., .8, dark);          // the ball is a lamp: the side of a ring that looks at it is lit by it
          if (seg > 0.) { float at = (i + .5) / seg, d1 = fract((uRun - at) * way), d2 = fract(d1 + .5), run = pow(1. - d1, 13.) + pow(1. - d2, 13.), fill = smoothstep(-.02, .02, uFill - at) * uFillA; o += mix(pk, vec3(1.), .30) * (run * uAmt + fill) * mix(.62, 1., dark) * smoothstep(.0, .35, e); }          // plate by plate
          o *= mix(.50, 1., smoothstep(-3.6, 1.4, vP.z));          // what is far away stands in the dark: depth
          o *= mix(mix(.74, .84, dark), 1., seam); gl_FragColor = vec4(pow(clamp(o, 0., 1.4), vec3(2.2)), 1.);` + TAIL;
      const metal = (o) => own(new T.ShaderMaterial({ extensions: { derivatives: true }, uniforms: Object.assign({ uc: { value: K.main }, uh: { value: K.hot }, up_: { value: K.core }, L: { value: L0 }, uE: U.uE, uRun: U.uRun, uAmt: U.uAmt, uFill: U.uFill, uFillA: U.uFillA }, Object.fromEntries(Object.entries(Object.assign({ seg: 0, rib: 0, dark: 0, glow: 1, way: 1, w1: [-9, -9, -9, -9], w2: [-9, -9, -9, -9] }, o)).map(([k, v]) => [k, { value: Array.isArray(v) ? new T.Vector4(...v) : v }]))),
        vertexShader: 'attribute vec2 aA; varying vec3 vN, vV, vP, vW; varying vec2 vA; void main(){ vA = aA; vN = normalize(normalMatrix * normal); vW = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position, 1.); vP = w.xyz; vec4 m = viewMatrix * w; vV = -m.xyz; gl_Position = projectionMatrix * m; }', fragmentShader: METAL }));
      /** a ring with a flat or a round section: w = half its width across, t = half its height, p = 1 round .. .35 nearly a flat band */
      const band = (R0, w, t, p) => { const A = tiny ? 128 : 256, B = tiny ? 14 : 28, P = [], N = [], Q = [], I = [], pw = (v, k) => Math.sign(v) * Math.pow(Math.abs(v), k);
        for (let i = 0; i <= A; i++) for (let j = 0; j <= B; j++) { const a = i / A * TAU, b = j / B * TAU, ca = Math.cos(a), sa = Math.sin(a), u = w * pw(Math.cos(b), p), z = t * pw(Math.sin(b), p), nu = pw(Math.cos(b), 2 - p) / w, nz = pw(Math.sin(b), 2 - p) / t, l = Math.hypot(nu, nz) || 1; P.push((R0 + u) * ca, (R0 + u) * sa, z); N.push(nu / l * ca, nu / l * sa, nz / l); Q.push(i / A, j / B); if (i < A && j < B) { const v = i * (B + 1) + j; I.push(v, v + B + 1, v + 1, v + 1, v + B + 1, v + B + 2); } }
        const q = new T.BufferGeometry(); q.setAttribute('position', new T.Float32BufferAttribute(P, 3)); q.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); q.setAttribute('aA', new T.Float32BufferAttribute(Q, 2)); q.setIndex(I); return q; };
      const ring = (geo, mat, n, turn) => { const piv = new T.Group(), tg = new T.Group(), sp = new T.Group(); piv.add(tg); tg.add(sp); tg.quaternion.setFromUnitVectors(V(0, 0, 1), toWorld(...n).normalize()); sp.rotation.z = turn || 0; sp.add(new T.Mesh(geo, mat)); g.add(piv); return { piv, tg, sp, tilt: [tg.rotation.x, tg.rotation.y, tg.rotation.z] }; };
      rings = [ring(band(3.04, 0.15, 0.15, 1), metal({ seg: 40, dark: 1, w1: [2, 5, 23, 36], w2: [3, 22, 35, 24] }), [-0.839, 0.213, 0.5], 0.4),
        ring(band(2.42, 0.10, 0.08, 0.8), metal({ seg: 64, rib: 210, dark: 1, glow: 0, way: -1, w1: [16, 18, 20, 24], w2: [22, 26, 32, 34] }), [0.12, -0.2, 0.97], 0.2),
        ring(band(3.40, 0.24, 0.16, 0.62), metal({ seg: 36, w1: [18, 32, 34, -9], w2: [33, -9, -9, -9] }), [0.16, 0.876, 0.455], 0)];
      // ---- the ball: a glowing heart with fine currents, a rose shell, a shell of large facets, a skin of very fine wire
      const cu = { uA: { value: K.core }, cB: { value: K.hot }, uT: U.uT, uB: U.uB };
      X.core = new T.Mesh(new T.IcosahedronGeometry(0.955, tiny ? 8 : 20), new T.ShaderMaterial({ uniforms: cu,
        vertexShader: 'varying vec3 vN, vP, vV; void main(){ vN = normalize(normalMatrix * normalize(position)); vec4 mv = modelViewMatrix * vec4(position, 1.); vV = normalize(-mv.xyz); vP = position; gl_Position = projectionMatrix * mv; }',
        fragmentShader: '#define OCT ' + OCT + '\n' + NOISE + (ph ? `uniform vec3 uA, cB; uniform float uT, uB; varying vec3 vN, vP, vV;
        void main(){ vec3 cA = pow(uA, vec3(.4545)), p = normalize(vP); vec3 q = p + .42 * vec3(snoise(p * 1.5 + uT * .07), snoise(p * 1.5 + 7. - uT * .06), snoise(p * 1.5 + 13.)); q += .16 * vec3(snoise(q * 3.1 + 3.), snoise(q * 3.1 + 17.), snoise(q * 3.1 + 31.)); float z = max(dot(vN, vV), 0.);
          float n = snoise(q * 1.35 + uT * .05), m = snoise(q * 2.2 + 21. - uT * .04), curl = pow(.5 + .5 * cos(n * 12. + m * 4.), 5.), flame = smoothstep(.16, .60, snoise(q * 1.25 + 5. + uT * .05)) * smoothstep(-.35, .25, m), deep = pow(.5 + .5 * cos(n * 12. + m * 4. + 2.1), 4.) * .55 + .45 * smoothstep(.05, .6, -n);
          vec3 c = mix(cA, vec3(1., .66, .98), .78); c = mix(c, vec3(.86, .34, .95), .72 * deep); c = mix(c, vec3(1., .92, 1.), .55 * curl); c = mix(c, vec3(1.12), clamp(flame, 0., 1.)); c *= .90 + .34 * z * z;
          c += vec3(1., .9, 1.) * smoothstep(.40, .10, z) * .16; gl_FragColor = vec4(pow(c * (.74 + .26 * uB), vec3(2.2)) * .27, 1.);` : oc ? `uniform vec3 uA, cB; uniform float uT, uB; varying vec3 vN, vP, vV;
        void main(){ vec3 cA = pow(uA, vec3(.4545)), p = normalize(vP); vec3 q = p + .34 * vec3(snoise(p * 2.2 + uT * .07), snoise(p * 2.2 + 7. - uT * .06), snoise(p * 2.2 + 13.)); q += .10 * vec3(snoise(q * 4.6 + 3.), snoise(q * 4.6 + 17.), snoise(q * 4.6 + 31.)); float z = max(dot(vN, vV), 0.);
          float a = pow(1. - abs(snoise(q * 2.0 + uT * .05)), 9.), b = pow(1. - abs(snoise(q * 3.3 + 3. - uT * .07)), 9.), d = pow(1. - abs(snoise(q * 2.5 + 21.)), 6.);
          vec3 c = mix(cA, vec3(1., .62, .97), .72) * .93; c = mix(c, vec3(.80, .36, .90), .62 * d); c = mix(c, vec3(1., .97, 1.), clamp(a * .85 + b * .60, 0., .92));
          c += vec3(1., .9, 1.) * smoothstep(.34, .12, z) * .45; gl_FragColor = vec4(pow(c * (.74 + .26 * uB), vec3(2.2)) * .25, 1.);` : `uniform vec3 uA, cB; uniform float uT, uB; varying vec3 vN, vP, vV;
        void main(){ vec3 cA = pow(uA, vec3(.4545)), p = normalize(vP); vec3 q = p + .22 * vec3(snoise(p * 2.7 + uT * .08), snoise(p * 2.7 + 7. - uT * .07), snoise(p * 2.7 + 13.)); float z = max(dot(vN, vV), 0.);
          float a = pow(1. - abs(snoise(q * 5.2 + uT * .06)), 7.), b = pow(1. - abs(snoise(q * 9.5 + 3. - uT * .09)), 6.), n = snoise(q * 2.1);
          vec3 c = mix(cA, vec3(1., .66, .97), .75) * (.86 + .06 * n); c = mix(c, vec3(1., .96, 1.), clamp(a * .55 + b * .30, 0., .75)); c = mix(c, vec3(.84, .32, .92), .55 * pow(1. - abs(snoise(q * 7.4 + 21.)), 9.));
          c += vec3(1., .9, 1.) * smoothstep(.34, .12, z) * .55; gl_FragColor = vec4(pow(c * (.74 + .26 * uB), vec3(2.2)) * .40, 1.);`) + TAIL }));
      g.add(X.core);
      const ico = (rr, d) => new T.IcosahedronGeometry(rr, d), VI = new T.Color(0.34, 0.13, 0.95), shell = (geo, o) => { const q = geo.index ? geo.toNonIndexed() : geo, n = q.attributes.position.count, b = new Float32Array(n * 3); if (q !== geo) geo.dispose(); for (let i = 0; i < n; i++) b[i * 3 + i % 3] = 1; q.setAttribute('aB', new T.BufferAttribute(b, 3));
        const u = Object.fromEntries(Object.entries(Object.assign({ w: 1, line: 0.5, face: 0.1, rim: 0.3, star: 0, blue: 0, back: 0.4, hollow: 0, belt: 0, rag: 0, warm: 0 }, o)).map(([k, v]) => [k, { value: v }])); Object.assign(u, { c: { value: K.core }, m: { value: K.main }, h: { value: K.hot }, vi: { value: VI }, uT: U.uT, uB: U.uB, uW: U.uW });
        const m = new T.Mesh(q, new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: u, side: T.DoubleSide, extensions: { derivatives: true },
          vertexShader: 'attribute vec3 aB; uniform float rag; varying vec3 vB, vN, vV, vP; varying float vY; vec3 hv(vec3 p){ p = floor(p * 400. + .5); return fract(sin(vec3(dot(p, vec3(12.99, 78.23, 37.72)), dot(p, vec3(39.35, 11.14, 83.16)), dot(p, vec3(73.16, 52.24, 9.15)))) * 4375.85) - .5; } void main(){ vB = aB; vP = normalize(position); vN = normalize(normalMatrix * vP); vec3 p = position + hv(position) * rag; vY = (mat3(modelMatrix) * vP).y; vec4 q = modelViewMatrix * vec4(p, 1.); vV = normalize(-q.xyz); gl_Position = projectionMatrix * q; }',
          fragmentShader: `uniform vec3 c, m, h, vi; uniform float w, line, face, rim, star, blue, back, hollow, belt, warm, uT, uB, uW; varying vec3 vB, vN, vV, vP; varying float vY;
                    void main(){ vec3 e = vB / max(fwidth(vB), vec3(1e-5)); float d = min(min(e.x, e.y), e.z), z = abs(dot(vN, vV)), front = gl_FrontFacing ? 1. : back, W = w * uW;
            float l = 1. - smoothstep(W * .5, W * .5 + 1., d), s = pow(max(max(vB.x, vB.y), vB.z), 9.) * star, wave = .62 + .38 * sin(vP.y * 5.1 + vP.x * 4.3 + sin(vP.z * 6. + uT * .4) * 1.4 - uT * .5);
            vec3 ink = mix(mix(c * vec3(1., .55, 1.), vec3(.95, .30, .95), warm), mix(m, vi, .55), clamp(blue + (.5 - wave) * .5 * step(.01, blue), 0., 1.)); float r = pow(1. - z, 2.4), eq = mix(1., .34 + 1.1 * exp(-pow((vY - .02) / .42, 2.)), belt), hol = mix(1., .10 + .90 * smoothstep(.30, .75, 1. - z), hollow);
            vec3 o = (ink * (face * (.75 + .5 * wave) + rim * r) + ${oc ? 'mix(ink, vec3(.84, .62, 1.), .58)' : 'mix(ink, h, .42)'} * l * line * hol * (.35 + .95 * wave * wave) + mix(ink, vec3(1.), .5) * s * hol) * eq;
            gl_FragColor = vec4(o * front * (.8 + .2 * uB) * .42, 1.);` + TAIL }))); m.renderOrder = 2; g.add(m); return m; };
      X.shell = [shell(ico(1.5, 1), { w: 1.1, line: 0.95, face: 0.36, rim: 0.42, star: 0.1, back: 0.06, hollow: 0.85, warm: 1 }), shell(ico(1.87, 1), { w: 1.3, line: 1.1, face: 0.17, rim: 0.36, blue: 0.62, star: 0.25, back: 0.12, hollow: 0.9 }),
        shell(ico(2.3, ph ? 4 : tiny ? 7 : 11), { w: 0.5, line: 0.5, face: 0.12, rim: 0.42, blue: 0.62, back: 0.45, belt: 1, rag: 0.16, hollow: 0.8 }), shell(ico(2.24, ph ? 3 : tiny ? 6 : 17), { w: 0.4, line: 0.5, face: 0.05, rim: 0.1, blue: 0.75, back: 0.3, belt: 1, rag: 0.12, hollow: 0.85 }),
        shell(ico(1.70, tiny ? 2 : 4), { w: 0.5, line: 0.2, face: 0.02, rim: 0.05, blue: 0.4, star: 0.16, back: 0.2, hollow: 0.8, rag: 0.18 })];
      if (oc) [{ face: .24, line: 1.05, w: 1.2, hollow: .97 }, { face: .10, line: 1.15, w: 1.3, star: .35, blue: .36, hollow: .95 }, { face: .12, line: .56, hollow: .80, rag: .2, belt: .6, blue: .46 }, { line: .20, face: .04, hollow: .86, belt: .5, blue: .46 }, { line: .34, star: .9, hollow: .66, face: .01, rag: .26, blue: .30 }].forEach((o, i) => { for (const k in o) X.shell[i].material.uniforms[k].value = o[k]; });
      if (ph) [{ face: .21, line: .95, w: 1.0, rim: .34 }, { face: .20, line: .90, w: 1.0, blue: .80, rim: .36, star: .5, hollow: .88 }, { face: .05, line: .34, w: .8, rim: .12, blue: .9, belt: .25, rag: .12, hollow: .55, back: .12 }, { face: .02, line: .10, w: .7, rim: .04, blue: .9, belt: .2, rag: .10, hollow: .5, back: 0 }, { line: .07, star: .9, blue: .55, hollow: .5, back: .05 }].forEach((o, i) => { for (const k in o) X.shell[i].material.uniforms[k].value = o[k]; });
      X.shell.forEach((m, i) => m.rotation.set(0.3 * i + 0.1, 0.7 * i, 0.2));
      const sg = new T.Group(), sm = gm('hot', 2.2, 1, { side: T.DoubleSide, depthTest: false }); [[1.22, 0.62, 1.5, 0.78, 0.30, -0.2], [-0.55, -1.32, 1.6, 0.26, 0.66, 0.1], [2.02, -0.33, 1.0, 0.30, 0.66, -0.6], [-1.12, -0.02, 1.75, 0.13, 0.24, 0.6], [0.92, -0.46, 1.75, 0.24, 0.1, -0.3], [0.28, -1.5, 1.5, 0.08, 0.34, 0.3], [1.95, -0.75, 0.9, 0.36, 0.09, -0.15]].forEach(([x, y, z, w, h, a]) => {
        const p = [[-w / 2, 0], [w / 2, h / 2], [w / 2.4, -h / 2]], P = [], k = 0.58; for (let i = 0; i < 3; i++) { const A = p[i], B = p[(i + 1) % 3], C = [A[0] * k, A[1] * k], D = [B[0] * k, B[1] * k]; P.push(...A, 0, ...B, 0, ...C, 0, ...C, 0, ...B, 0, ...D, 0); }
        const q = new T.BufferGeometry(); q.setAttribute('position', new T.Float32BufferAttribute(P, 3)); const m = new T.Mesh(q, sm); m.position.copy(toWorld(x, y, z)); m.quaternion.copy(cam.quaternion); m.rotateZ(a); m.renderOrder = 3; sg.add(m); }); g.add(sg); X.shards = sg;      // splinters of light
      bolts = []; for (let i = 0; i < (tiny ? 2 : 4); i++) { const b = bolt(); g.add(b); bolts.push(b); } X.bolt = [1.0, [1.7, 2.3]];
      const d = new T.Group(); d.rotation.set(0.1, 0, -0.04); g.add(d); X.disk = d;
      const [dust, du] = particles(tier > 2 ? 420 : tier > 1 ? 260 : 120, () => { const q = R(0, TAU), z = R(-1, 1), w = R(2.3, 4.6), c = Math.sqrt(1 - z * z); return [Math.cos(q) * c * w, z * w, Math.sin(q) * c * w]; }, [0.02, 0.06]); du.uK.value = 0; g.add(dust); X.motes = dust;
      shocks = []; for (let i = 0; i < 4; i++) { const m = new T.Mesh(new T.TorusGeometry(1, 0.012, 4, 96), gm('hot', 0.9, 0, { opacity: 0 })); m.rotation.x = Math.PI / 2; m.visible = false; m.t0 = -9; d.add(m); shocks.push(m); }
      // ---- three framed boxes and three crystals, where they were: place, the way it flies, box or crystal, size
      sats = []; const boxM = metal({ glow: 0.1 }), cryM = metal({ dark: 1, glow: 0 }), rod = new T.CylinderGeometry(0.015, 0.015, 1, 5), rodM = gm('hot', 1.0, 1);
      [[0.23, 3.18, 1.2, -1, 0.1, 0.2, 1, 0.46, 0.55], [3.81, -1.17, 0.9, -0.28, -1, 0, 1, 0.40, 0.2], [2.24, 3.08, -0.6, 1, 0.45, 0.2, 0, 0.2, 0.3], [0.45, 2.47, -2.9, -0.4, -0.5, 0.2, 0, 0.17, 0.1], [-4.45, -0.36, 0.6, 0.1, 1, 0.3, 0, 0.22, 0.4], [0.6, -0.4, -4.0, -1, 0.5, 0, 1, 0.3, 0.9]].forEach(([x, y, z, a, b, c, box, size, tilt], i) => {
        const p = toWorld(x, y, z), rr = p.length(), X1 = p.clone().normalize(), Z1 = V(0, 0, 0).crossVectors(X1, toWorld(a, b, c)).normalize(), Y1 = V(0, 0, 0).crossVectors(Z1, X1), o = new T.Group(), q = new T.Group(), k = new T.Group(); o.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(X1, Y1, Z1)); o.add(q); k.position.x = rr; k.rotation.set(0.5 + tilt, 0.75 + i, 0.3);
        const geo = box ? new T.BoxGeometry(size, size, size * 1.2) : new T.OctahedronGeometry(size), n = geo.attributes.position.count; geo.setAttribute('aA', new T.Float32BufferAttribute(new Float32Array(n * 2), 2)); k.add(new T.Mesh(geo, box ? boxM : cryM)); const eg = new T.EdgesGeometry(geo), pos = eg.attributes.position;
        for (let j = 0; j < pos.count; j += 2) { const A = V(pos.getX(j), pos.getY(j), pos.getZ(j)), B = V(pos.getX(j + 1), pos.getY(j + 1), pos.getZ(j + 1)), m = new T.Mesh(rod, rodM); m.position.copy(A).add(B).multiplyScalar(0.5); m.scale.y = A.distanceTo(B); m.quaternion.setFromUnitVectors(V(0, 1, 0), B.clone().sub(A).normalize()); k.add(m); }
        eg.dispose(); q.add(k, comet(rr, 1.15)); if (!box) { const s = sprite(dot, 'hot', 0.2, size * 5, size * 5, 1, true); k.add(s); } g.add(o); sats.push([q, k, 0.12 + 0.02 * i]); });
      // ---- the disc of light below, seen as flat as in the picture: a thin rim that splits its colours, a pool of violet, a pale spot, a row of ticks
      const pu = { m: { value: K.main }, h: { value: K.hot }, uT: U.uT, uB: U.uB }, pool = new T.Mesh(new T.PlaneGeometry(6.6, 6.6), new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: pu, vertexShader: VUV, extensions: { derivatives: true }, fragmentShader: `uniform vec3 m, h; uniform float uT, uB; varying vec2 vUv;
        float rim(float d, float w){ return exp(-pow(d / w, 2.)); }
        void main(){ vec2 p = (vUv - .5) * 2.2; const float PH = ${ph ? '1.' : '0.'}; float d = length(p), a = atan(p.y, p.x), fw = max(fwidth(d), .004), sideL = ${oc ? '.34 + .50' : '.22 + .78'} * pow(abs(cos(a)), 6.); vec3 o = vec3(rim(d - 1. - fw, fw), rim(d - 1., fw), rim(d - 1. + fw, fw)) * .55 * sideL + m * rim(d - 1., fw * 1.2) * .45 + m * rim(d - .8, fw) * .05; o *= mix(.5, .17, PH);
          o += mix(1., .42, PH) * m * exp(-dot(p * vec2(1.7, 1.25) - vec2(-.02, .1), p * vec2(1.7, 1.25) - vec2(-.02, .1)) * 1.5) * .30 + mix(m, mix(h, vec3(1.), .4 * PH), .75) * exp(-dot((p - vec2(mix(.36, .06, PH), -.18)) * vec2(2.2, 2.6), (p - vec2(mix(.36, .06, PH), -.18)) * vec2(2.2, 2.6)) * 1.9) * mix(.26, .22, PH);
          float u = a / 6.2832 * 72., tk = smoothstep(.16, .06, abs(fract(u) - .5)) * step(.86, d) * step(d, .95) * smoothstep(.0, .3, -sin(a)) * smoothstep(.75, .3, abs(a + 1.95)); o += mix(m, h, .5) * tk * .5;
          gl_FragColor = vec4(o * (.8 + .2 * uB), 1.);` + TAIL }))); pool.position.y = -3.92; if (oc) pool.scale.setScalar(.97); pool.rotation.x = -Math.PI / 2 - 0.165; r.add(pool); X.dial = new T.Group();
      g.add(sprite(dot, 'core', 0.10, 8.5, 8.5, 2)); X.flare = sprite(streak, 'hot', 0.05, 8, 1.2, 2); X.flare.position.set(0, 0, 1.6); r.add(X.flare); X.g = g;
    },
    reactor(r) {
      X.dial = floor(r, -3.95, 3.0);
      X.globe = globe(r, 5.4); X.globe.position.y = 0.3;
      const g = new T.Group(); g.position.y = 0.3; g.scale.setScalar(1.17); g.rotation.set(0.05, -0.2, 0); r.add(g);
      const cu = { cA: { value: K.deep }, cB: { value: K.core }, cH: { value: K.hot }, uT: U.uT, uB: U.uB };
      X.core = new T.Mesh(new T.IcosahedronGeometry(0.92, tiny ? 4 : 6), new T.ShaderMaterial({ uniforms: cu, vertexShader: VN,
        fragmentShader: '#define OCT ' + OCT + '\n' + NOISE + `uniform vec3 cA, cB, cH; uniform float uT, uB; varying vec3 vN, vP, vV;
        void main(){ vec3 p = normalize(vP); float n = fbm(p * 2.1 + vec3(3.7, 3.7 - uT * .16, 3.7)); float n2 = fbm(p * 5.3 - 1.9 + uT * .11);
          float veins = pow(1. - abs(snoise(p * 3.2 + n + uT * .23)), 6.); float fres = pow(1. - max(dot(vN, vV), 0.), 2.2);
          vec3 c = mix(cA, cB, smoothstep(-.35, .55, n)) * (.4 + .8 * smoothstep(.1, .8, n2));
          c += mix(cB, cH, .45) * veins * 1.05 * uB + cB * fres * .8 * uB; gl_FragColor = vec4(c, 1.);` + TAIL }));
      g.add(X.core);
      X.tori = [];
      for (let i = 0; i < 5; i++) { const m = new T.Mesh(new T.TorusGeometry(1.0 + i * 0.035, 0.012, 6, 140), X.hotLine); m.rotation.set(R(0, 3), R(0, 3), 0); g.add(m); X.tori.push(m); }
      const gu = { c: { value: K.core }, h: { value: K.hot }, a: { value: 0.85 } };
      g.add(new T.Mesh(new T.SphereGeometry(1.3, 48, 32), sh(`uniform vec3 c, h; uniform float a; varying vec3 vN, vP, vV;
        void main(){ float f = 1. - abs(dot(vN, vV)); float rim = pow(f, 2.6); vec3 ir = .5 + .5 * cos(6.2832 * (f * 1.3 + vec3(0., .33, .67)));
          gl_FragColor = vec4((c * rim * 1.1 + h * pow(f, 7.) * 1.3 + ir * rim * .2) * a, 1.);`, gu)));
      X.hex = new T.Mesh(new T.IcosahedronGeometry(1.48, 3), gm('main', 0.9, 0, { wireframe: true, opacity: 0.22 })); g.add(X.hex);
      rings = [techRing(2.05, 0.11, [1.15, 0.25, 0], 4, 14), techRing(2.62, 0.125, [0.35, 1.05, 0.4], 5, 18), techRing(3.2, 0.14, [1.6, 0, 0.75], 6, 22)];
      rings.forEach((q) => g.add(q.piv));
      bolts = []; for (let i = 0; i < (tiny ? 4 : 8); i++) { const b = bolt(); g.add(b); bolts.push(b); }
      X.bolt = [0.95, [1.9, 2.5]];
      const d = new T.Group(); d.rotation.set(0.28, 0, -0.22); g.add(d); X.disk = d;
      const n = tier > 2 ? 3200 : tier > 1 ? 1800 : 700;
      d.add(particles(n, () => [Math.pow(rnd(), 0.7) * 3.4 + 1.45, rnd() * TAU, 0], [0.03, 0.1])[0]);
      parts[parts.length - 1][0].attributes.aP.array.forEach((v, i, a) => { if (i % 3 === 2) a[i] = R(-0.06, 0.06) * a[i - 2] * 0.4; });
      const [dust, du] = particles(tier > 2 ? 700 : tier > 1 ? 400 : 160, () => [R(-6, 6), R(-3, 4.5), R(-6, 3)], [0.02, 0.07]); du.uK.value = 0; g.add(dust);
      shocks = []; for (let i = 0; i < 4; i++) { const m = new T.Mesh(new T.TorusGeometry(1, 0.02, 4, 96), gm('acc', 1, 0, { opacity: 0 })); m.rotation.x = Math.PI / 2; m.visible = false; m.t0 = -9; d.add(m); shocks.push(m); }
      eq(d, 1.72, tier > 1 ? 72 : 48);
      sats = [];
      for (let i = 0; i < 6; i++) {
        const o = new T.Group(), s = new T.Group(), rr = R(3.5, 4.0), dir = i % 2 ? -1 : 1; o.rotation.set(R(-1.1, 1.1), R(0, TAU), R(-0.5, 0.5)); o.add(s); s.rotation.z = rnd() * TAU;
        const c = new T.Mesh(i % 2 ? new T.OctahedronGeometry(0.12) : new T.BoxGeometry(0.15, 0.15, 0.15), X.chrome); c.position.x = rr;
        const tr = new T.Mesh(new T.TorusGeometry(rr, 0.012, 3, 40, 0.9), X.trail); tr.rotation.z = dir > 0 ? -0.9 : 0;
        s.add(c, tr); g.add(o); sats.push([s, c, R(0.25, 0.45) * dir]);
      }
      g.add(sprite(dot, 'core', 0.3, 9, 9, 2));
      g.add(sprite(dot, 'hot', 0.16, 3.4, 3.4, 2));
      X.flare = sprite(streak, 'hot', 0.5, 9, 2.2, 2); X.flare.position.set(0, 0.3, 1.8); r.add(X.flare);
      X.g = g;
    },
    singularity(r) {
      X.dial = floor(r, -3.7, 3.4);
      X.globe = globe(r, 5.4); X.globe.position.y = 0.2;
      const g = new T.Group(); g.position.y = 0.2; g.rotation.set(0.12, 0, 0); r.add(g);
      // event horizon: a black ball (opaque, hides what is behind) ringed by a thin photon ring and a lensing glow
      g.add(new T.Mesh(new T.SphereGeometry(1.15, 48, 32), new T.MeshBasicMaterial({ color: 0x000000 })));
      const pu = { c: { value: K.hot }, m: { value: K.main }, uT: U.uT, uB: U.uB };
      X.core = new T.Mesh(new T.PlaneGeometry(6.4, 6.4), new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: pu, vertexShader: VUV, depthTest: false,
        fragmentShader: `uniform vec3 c, m; uniform float uT, uB; varying vec2 vUv;
        void main(){ vec2 p = (vUv - .5) * 6.4; float r = length(p), a = atan(p.y, p.x);
          float ring = exp(-pow((r - 1.22) * 9., 2.)) * (1.3 + .5 * sin(a * 3. - uT * 2.) * .3) * uB;
          float lens = exp(-pow((r - 1.25) * 2.2, 2.)) * .55 * (1. + .25 * sin(a * 5. + uT));
          float dop = .65 + .55 * cos(a - .35);
          vec3 col = (c * ring * 1.7 + m * lens) * dop * step(1.13, r);
          gl_FragColor = vec4(col, 1.);` + TAIL })));
      X.core.renderOrder = 3; X.core.position.set(0, 0.2, 0); X.core.quaternion.copy(cam.quaternion); r.add(X.core); X.bill = X.core;
      const d = new T.Group(); d.rotation.set(0.32, 0, -0.12); g.add(d); X.disk = d;
      const n = tier > 2 ? 4200 : tier > 1 ? 2400 : 900;
      d.add(particles(n, () => [Math.pow(rnd(), 1.6) * 3.6 + 1.35, rnd() * TAU, 0], [0.025, 0.09])[0]);
      parts[parts.length - 1][0].attributes.aP.array.forEach((v, i, a) => { if (i % 3 === 2) a[i] = R(-0.03, 0.03) * a[i - 2] * 0.3; });
      const disc = new T.Mesh(new T.RingGeometry(1.3, 4.6, 128, 1), new T.ShaderMaterial(Object.assign({}, ADD, { uniforms: { c: { value: K.main }, h: { value: K.hot }, uT: U.uT, uB: U.uB }, vertexShader: VUV, side: T.DoubleSide,
        fragmentShader: `uniform vec3 c, h; uniform float uT, uB; varying vec2 vUv;
        void main(){ vec2 p = vUv - .5; float r = length(p) * 2.; float a = atan(p.y, p.x);
          float sw = .5 + .5 * sin(a * 6. + r * 18. - uT * 1.6); float f = smoothstep(1., .3, r) * smoothstep(.27, .34, r);
          gl_FragColor = vec4(mix(c, h, smoothstep(.6, .3, r)) * f * (.35 + .65 * sw) * .55 * uB, 1.);` + TAIL })));
      disc.rotation.x = -Math.PI / 2; d.add(disc);
      const [dust, du] = particles(tier > 2 ? 700 : tier > 1 ? 400 : 160, () => [R(-6, 6), R(-3, 4.5), R(-6, 3)], [0.02, 0.07]); du.uK.value = 0; g.add(dust);
      rings = [techRing(2.5, 0.06, [1.35, 0.2, 0], 3, 0), techRing(3.1, 0.05, [0.5, 1.1, 0.3], 4, 0)];
      rings.forEach((q) => { q.piv.scale.setScalar(1); g.add(q.piv); });
      bolts = []; for (let i = 0; i < (tiny ? 3 : 6); i++) { const b = bolt(); g.add(b); bolts.push(b); }
      X.bolt = [1.3, [2.1, 2.9]];
      shocks = []; for (let i = 0; i < 4; i++) { const m = new T.Mesh(new T.TorusGeometry(1, 0.02, 4, 96), gm('hot', 1.2, 0, { opacity: 0 })); m.rotation.x = Math.PI / 2; m.visible = false; m.t0 = -9; d.add(m); shocks.push(m); }
      sats = [];
      const hs = sprite(dot, 'core', 0.7, 10, 10, 2, true); hs.position.z = -1.6; g.add(hs);
      X.flare = sprite(streak, 'hot', 0.45, 10, 2.4, 2, true); X.flare.position.set(0, 0.2, -1.5); r.add(X.flare);
      X.g = g;
    },
  };
  function free() {
    if (!root) return;
    scene.remove(root);
    root.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); });
    glows.forEach((q) => { if (q[0].dispose) q[0].dispose(); });
    ['chrome', 'chrome2', 'gun'].forEach((k) => X[k].dispose()); (X.own || []).forEach((m) => m.dispose());
    texs.splice(2).forEach((x) => x.dispose());
  }
  function build(name) {
    free();
    glows = []; parts = []; rings = []; bolts = []; shocks = []; sats = []; spin = 0;
    X = { chrome: new T.MeshStandardMaterial({ metalness: 1, roughness: 0.08, envMapIntensity: 1.25 }), chrome2: new T.MeshStandardMaterial({ metalness: 1, roughness: 0.15, envMapIntensity: 1.25 }),
      gun: new T.MeshStandardMaterial({ color: 0x1c1a23, metalness: 0.9, roughness: 0.34, envMapIntensity: 0.55 }) };
    X.strip = gm('acc', 1.7, 1); X.boltH = gm('hot', 2.5, 1); X.boltM = gm('main', 0.85, 1); X.node = gm('hot', 3, 1);
    X.hotLine = gm('hot', 2.1, 2); X.trail = gm('acc', 1.4, 0, { opacity: 0.8 }); X.ringGlow = halo('acc', 0.14, 1, 2.5);
    X.boltHot = gm('hot', 3.8, 3); X.boltGlow = gm('main', 0.6, 3, { opacity: 1 });
    root = new T.Group(); scene.add(root);
    seed = 11; aimCam(name); BUILD[name](root);
    quality(tier);
  }
  function quality(q) {
    tier = q;
    if (rc) rc.setQuality(EFFECTS[q]);
    parts.forEach(([g, n]) => g.setDrawRange(0, q > 1 ? n : Math.ceil(n * 0.45)));
    if (X.globe) X.globe.visible = !!hud && q > 0;
    if (X.grid) X.grid.visible = false;               // AGORA: no grid floor, no hologram globe
    if (X.dial) X.dial.visible = !!hud;
  }
  colours(theme0); envMap(); build(design0);

  const tc = new T.Color(), tv = new T.Vector2(), PREC = [0.05, -0.04, 0.03], SPD = [0.26, -0.39, 0.157];
  let sz = [0, 0];
  return {
    render(F) {
      const W = F.W, L = F.L, dt = F.dt, t = F.t, wL = W[1], wT = W[2], wS = W[3], wA = W[4], C = F.C, beat = X.nexus ? 0.5 + 0.12 * Math.sin(t * 0.21) + 0.08 * Math.sin(t * 0.13 + 2) : F.pulse;      // the nexus has no beat (owner: no pulse): its light drifts, half a minute a wave
      KEYS.forEach((k, i) => K[k].setRGB(C[i][0] / 255, C[i][1] / 255, C[i][2] / 255, T.SRGBColorSpace));
      const B = [1, 1 + 1.6 * L * wL + 0.7 * wT + 2.2 * F.stb + 0.9 * L * wS, 1 + 0.6 * beat + 0.8 * L * (wS + wL) + F.fl, 1 + wT + F.stb];
      K.dial = tc.copy(K.main).lerp(K.bad, wL * 0.85);
      for (let i = 0; i < glows.length; i++) { const q = glows[i]; (q[4] ? q[0].value : q[0].color).copy(K[q[1]]).multiplyScalar(q[2] * B[q[3]]); }
      metal.copy(K.hot).lerp(K.main, 0.15).lerp(K.bad, wA * 0.55);
      X.chrome.color.copy(metal); X.chrome2.color.copy(metal);
      if (X.nexus) { X.shell.forEach((m, i) => { const q = dt * (i % 2 ? -0.06 : 0.05) * (1 + 5 * wT); m.rotation.y += q; m.rotation.x += q * 0.45; m.scale.setScalar(1 + 0.05 * L * (wL + wS)); }); X.motes.rotation.y += dt * 0.03; X.shards.children.forEach((m, i) => { m.scale.setScalar(0.75 + 0.35 * Math.sin(t * (0.5 + 0.13 * i) + i * 2 + 1.3)); }); }
      rimA.color.copy(K.main); rimB.color.copy(K.acc);
      U.uT.value = t; U.uB.value = 0.75 + 0.3 * beat + 0.7 * L * (wS + 0.6 * wL) + (X.nexus ? 0.1 : 0.35) * wT + 1.1 * F.fl + 0.6 * F.stb;
      U.uSw.value += dt * 0.35 * F.P[4];
      if (X.nexus) {                      // listening: the light runs in toward him and follows his voice; thinking: fast and thin; speaking: it swells with the words; a job: the plates fill up, step by step
        U.uE.value = 0.30 + 0.05 * beat + wL * (0.10 + 0.55 * L) + wT * 0.28 + wS * (0.10 + 0.95 * L) + wA * 0.35 + 0.5 * F.fl; U.uRun.value = (U.uRun.value + dt * (0.022 * W[0] - 0.10 * wL + 0.42 * wT + (0.07 + 0.16 * L) * wS + 0.12 * wA)) % 1;
        U.uAmt.value = (0.16 * W[0] + wL * (0.22 + 0.75 * L) + wT * 0.72 + wS * (0.16 + 0.85 * L) + wA * 0.5) * (1 - 0.6 * U.uFillA.value); U.uFill.value += (job - U.uFill.value) * (1 - Math.exp(-dt * 2.6)); U.uFillA.value += ((job > 0 ? 0.55 : 0) - U.uFillA.value) * (1 - Math.exp(-dt * 3)); if (job <= 0 && U.uFillA.value < 0.01) U.uFill.value = 0;
      }
      U.uPix.value = 900 * ren.getDrawingBufferSize(tv).y / 1024; U.uW.value = Math.max(1, tv.y / Math.max(1, sz[0]));
      // motion: gimbal spin (old orb: 24 s / 16 s reversed / 40 s; thinking ~8x), the core breathes with the pulse and the voice
      const s = F.P[0];
      rings.forEach((q, i) => {
        if (X.nexus) q.piv.rotation.y = (i < 2 ? 0.16 : 0.07) * Math.sin(t * (0.11 + 0.03 * i)) + (i < 2 ? 0.2 * wT * Math.sin(t * 1.7 + i) : 0); else q.piv.rotation.y += dt * PREC[i] * s; q.sp.rotation.z += dt * SPD[i] * s * (X.nexus ? 0.35 : 1);
        q.tg.rotation.x = q.tilt[0] + wT * 0.22 * Math.sin(t * 2.1 + i * 2);
        q.piv.scale.setScalar(X.nexus ? 1 - 0.02 * wL + 0.02 * L * wS : 1 + 0.07 * L * wL * (1 + 0.4 * Math.sin(t * 9 + i * 2)) + 0.05 * F.fl);
      });
      if (X.core && !X.bill) { X.core.scale.setScalar(1 + (X.nexus ? 0 : 0.07 * F.pulse * (1 - wS)) + (X.nexus ? 0.10 : 0.17) * L * (wS + 0.5 * wL) + 0.1 * F.fl); X.core.rotation.y += dt * 0.1 * (1 + 2 * wT); }
      if (X.tori) X.tori.forEach((m, i) => { m.rotation.x += dt * (0.2 + 0.05 * i) * (1 + 3 * wT); m.rotation.y += dt * 0.13 * (1 + 3 * wT); });
      if (X.hex) X.hex.rotation.y -= dt * 0.05 * (1 + 4 * wT);
      if (X.globe) X.globe.rotation.y += dt * 0.03 * (1 + 2 * wT);
      X.dial.rotation.z += dt * (0.12 + 1.6 * wL + 0.6 * wT);
      sats.forEach((q) => { q[0].rotation.z += dt * q[2] * (1 + 6 * wT + wA); q[1].rotation.x += dt * 1.3; q[1].rotation.y += dt * 0.9; });
      X.flare.scale.set(9 * (1 + 0.35 * L * wS + 0.6 * F.fl + 0.2 * F.stb), 2.2 * (1 + 0.5 * F.fl), 1);
      if (X.nexus) X.flare.scale.set(8 * (1 + 0.35 * L * wS + 0.6 * F.fl), 1.3, 1);
      if (X.eq) {                         // the voice crown: a mirrored spectrum, tiny at rest, tall while speaking
        const [m, rad, n] = X.eq, amp = L * F.P[3];
        for (let i = 0; i < n; i++) {
          const a = (i / n) * TAU, q = Math.min(i, n - i) / (n / 2), h = Math.abs(Math.sin(i * 12.9898) * 43758.5453) % 1;
          const v = (0.55 + 0.45 * Math.sin(q * 11 + t * 9.3) * Math.cos(q * 5.3 - t * 6.1)) * (0.55 + 0.45 * Math.sin(t * 13 + h * 40));
          dummy.position.set(Math.cos(a) * rad, 0, Math.sin(a) * rad); dummy.rotation.set(0, -a, 0); dummy.scale.set(1, 0.04 + 1.5 * amp * v + 0.05 * wT, 1);
          dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix);
        }
        m.instanceMatrix.needsUpdate = true;
      }
      // lightning: a few strikes a second at rest, a storm while thinking or on alert
      bAcc += dt * F.P[7] * (tier > 1 ? 1 : 0.5) * (X.nexus ? 0.45 : 1);
      for (const b of bolts) {
        if (bAcc >= 1 && b.life <= 0) { bAcc -= 1; strike(b, X.bolt[0], X.bolt[1]); }
        b.life -= dt; b.visible = b.life > 0 && (X.nexus || rnd() > 0.2);
      }
      if (bAcc > 1) bAcc = 1;
      // shock rings: outward while speaking (with the voice) and on alert, inward while listening
      shAcc += dt * (wS * (0.25 + 2.4 * L) + wA * 1.25 + wL * (0.2 + 1.6 * L));
      if (shAcc >= 1) { shAcc = 0; const m = shocks.find((x) => !x.visible) || shocks[0]; m.t0 = t; m.dir = wL > 0.5 ? -1 : 1; m.visible = true; }
      shocks.forEach((m) => {
        const k = (t - m.t0) / 1.2;
        if (k < 0 || k > 1) { m.visible = false; return; }
        const e = 1 - (1 - k) * (1 - k);
        m.scale.setScalar(m.dir > 0 ? 1.4 + 3.2 * e : 4 - 2.5 * e); m.material.opacity = Math.pow(Math.sin(k * Math.PI), 1.5) * 0.75;
      });
      if (rc) { bloomTint.tint.copy(WHITE3).lerp(K.core, 0.7); if (X.nexus) bloomTint.strength = 0.3; rc.setBloom(bloomTint); rc.render(); }   // the glow takes the state's colour
      else ren.render(scene, cam);
    },
    size(w, d) {
      if (w === sz[0] && d === sz[1]) return;
      sz = [w, d];
      if (rc) rc.resize(w, w); else { ren.setPixelRatio(d); ren.setSize(w, w, false); }
    },
    quality,
    /** the render core's stats (passes, bloom, MSAA / FXAA), or null when it is missing */
    post: () => (rc ? rc.stats() : null),
    work(v) { job = v; },
    sleep: () => { if (rc) rc.suspend(); },
    wake: () => { if (rc) rc.resume(); },
    asleep: () => !!(rc && rc.asleep()),
    burst(i) { if (i === 4) bAcc = 3; },
    theme(th) { colours(th); envMap(); },
    design(name) { build(name); },
    dispose() {
      free(); texs.forEach((x) => x.dispose()); if (env) env.dispose();
      if (rc) rc.dispose();
      ren.dispose(); if (!context.isContextLost()) ren.forceContextLoss();
    },
  };
}
