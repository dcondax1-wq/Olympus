/* THE REACTOR: the one JARVIS (owner 2026-12-29: "It should only be one, and it should be that very detailed purple screen we had"). The violet plasma
 * core of October 7 with its chrome rings, the globe, the dust and the neon floor, the parts of his business around it. Left out on purpose: columns,
 * gold, a purple sky, the old Greek names (his own rules). His core is loved exactly as it is: its look, colours and detail are not to be changed.
 *
 *   window.ROOM.mount(canvas, { still, onTap, onReady }) -> { set, level, screens, focus, read, space, rect, stop, start, destroy, front, visual, state, stats, holo, unfold }
 * What he sees     home     the core, eight points of light round it; a tap on the globe (or "My numbers") unfolds them into the eight parts and two boxes; a tap on the core = talk
 *                  listen   his real voice runs round the globe as fine ticks, inward, newest on top; speak: the real sound of JARVIS, outward
 *                  think    the core grows, lightning; the part being read lights up          done / a warning: one ring of light goes out from the core, once
 *                  answer   the core goes small to the top; what can be seen stands in light in front of it (jarvis-holo.js), a part he tapped the same way, the words start under it. No picture = the core and the words, never a panel
 *                  show     the same with no words: the hologram has the whole screen
 *                  a computer: the same parts hang left and right as live screens; while he works and answers the left side says what he does, the right side holds the hologram
 * The core is jarvis/core-visual.js with { hud: true, design: 'nexus' } (three.js; without WebGL its flat 2D core). The pictures are the monitors' own draw()
 * (jarvis-screens.js) and ROOM.paint, in three inks (ROOM.ink below), tinted here. The sky behind = reactor-scene.js; the ring says CPU / RAM / DISK / POWER of
 * the computer (reactor-stats.js; none = "computer not connected", or, while the engine runs inside this page: waking up, this phone · 302 abilities ready); a computer also gets SYSTEM CORE (reactor-panels.js).
 * Black ground; violet and lilac are light, never paint. Nothing follows the gyro, nothing flashes. Test: tests/test_jarvis_reactor.cjs */
(() => {
'use strict';
const D = document, R = D.documentElement; R.dataset.look = 'reactor';
const V = '169,92,255', C = '197,139,255', FONT = '-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display",Inter,system-ui,sans-serif';
const HERE = new URL('.', D.currentScript.src).href, THEME = { c: '#a95cff', c2: '#6d28d9', c3: '#C58BFF', tint: '#f5d0fe' };
const TAU = Math.PI * 2, lerp = (a, b, t) => a + (b - a) * t, cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), out = (t) => 1 - (1 - cl(t)) ** 3;
const el = (tag, cls, text) => { const e = D.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const wideNow = () => innerWidth >= 1021 && innerWidth > innerHeight, OCT = R.dataset.oct === '1' && wideNow(), PH7 = R.dataset.oct === 'p';      // OCT = the screen of October 7 (jarvis-october.js): the same core and globe in their old places, no side screens of today. PH7 = the phone of that evening: as wide as the phone, under the head, while it is held upright (window.JOCT_AT = where)
const CORE = { idle: 'idle', answer: 'idle', listen: 'listening', think: 'thinking', speak: 'speaking', alert: 'alert' };
const NAME = { trading: 'Trading', payout: 'Payout', planner: 'Planner', data: 'Data', accounts: 'Accounts', agency: 'Agency', bots: 'Bots', news: 'News' };
const ICON = {
  trading: 'M7 3.500v3M7 15.500v5M5 6.500h4v9H5zM17 3.500v5M17 16.500v4M15 8.500h4v8h-4z', payout: 'M12 3v18M16.500 7.500c-.8-1.500-2.400-2.200-4.500-2.200-2.600 0-4.500 1.200-4.500 3.300 0 4.600 9.300 2.200 9.300 6.900 0 2.100-2 3.300-4.800 3.300-2.400 0-4.200-.9-5-2.600',
  planner: 'M5 5.500h14v14H5zM5 10h14M9 3.500v4M15 3.500v4M9 14.500l2 2 4-4', data: 'M5 6c0-1.400 3.100-2.500 7-2.500S19 4.600 19 6s-3.100 2.500-7 2.500S5 7.400 5 6zM5 6v12c0 1.400 3.100 2.500 7 2.500s7-1.100 7-2.500V6M5 12c0 1.400 3.100 2.500 7 2.500s7-1.100 7-2.500',
  accounts: 'M4 7.500h16v11H4zM4 11h16M15 15h2.500M7 5h10', agency: 'M4 8h16v11H4zM9 8V5.500h6V8M4 13h16', bots: 'M6 9h12v9H6zM12 9V5M9.500 13h.01M14.500 13h.01M3.500 12v3M20.500 12v3M10 16h4', news: 'M4 5.500h13v13H6a2 2 0 0 1-2-2zM17 9h3v7.500a2 2 0 0 1-2 2M7 9h7M7 12.500h7M7 16h4',
};
/* what a picture is drawn with: three inks, h = 'r' the bright one, 'g' the dim grid, 'b' the accent; tint() below turns them into his light */
const col = (h, a) => (h === 'r' ? `rgba(255,0,0,${a})` : h === 'g' ? `rgba(0,255,0,${a})` : `rgba(0,0,255,${a})`);
function ink(g) {
  const I = {
    font: (z, w = 500) => { g.font = `${w} ${z}px ${FONT}`; },
    /* one line of words; never wider than max: it gets shorter with an ellipsis, never squeezed */
    text(s, x, y, z, h = 'r', a = 1, w = 500, al = 'left', max = 0) {
      s = String(s == null ? '' : s); I.font(z, w); if (max && g.measureText(s).width > max) { while (s.length > 1 && g.measureText(s + '…').width > max) s = s.slice(0, -1); s = s.replace(/[\s,.:;]+$/, '') + '…'; }
      g.textAlign = al; g.textBaseline = 'alphabetic'; g.fillStyle = col(h, a); g.fillText(s, x, y); return g.measureText(s).width; },
    width: (s, z, w = 500) => { I.font(z, w); return g.measureText(String(s)).width; },
    /* words over several lines: returns the lines */
    wrap(s, max, z, w = 500, n = 2) { I.font(z, w); const out = []; let l = ''; for (const k of String(s).split(' ')) { const q = l ? l + ' ' + k : k; if (g.measureText(q).width <= max || !l) l = q; else { out.push(l); l = k; } } if (l) out.push(l); if (out.length > n) { out[n - 1] = out.slice(n - 1).join(' '); out.length = n; } return out; },
    line(p, h, a, w) { if (p.length < 4) return; g.strokeStyle = col(h, a); g.lineWidth = w; g.beginPath(); for (let i = 0; i < p.length; i += 2) if (i) g.lineTo(p[i], p[i + 1]); else g.moveTo(p[i], p[i + 1]); g.stroke(); },
    box(x, y, w, q, h, a) { g.fillStyle = col(h, a); g.fillRect(x, y, w, q); },
    round(x, y, w, q, r, h, a, lw) { if (w <= 0 || q <= 0) return; r = Math.min(r, w / 2, q / 2); g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + q, r); g.arcTo(x + w, y + q, x, y + q, r); g.arcTo(x, y + q, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); if (lw) { g.strokeStyle = col(h, a); g.lineWidth = lw; g.stroke(); } else { g.fillStyle = col(h, a); g.fill(); } },
    dot(x, y, r, h, a) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = col(h, a); g.fill(); },
    ring(x, y, r, a0, a1, h, a, w) { g.beginPath(); g.arc(x, y, r, a0, a1); g.strokeStyle = col(h, a); g.lineWidth = w; g.stroke(); },
  };
  return I;
}
/** the three inks in his light */
function tint(c) {
  const g = c.getContext('2d', { willReadFrequently: true }), im = g.getImageData(0, 0, c.width, c.height), d = im.data, [A, B, E] = [[226, 236, 255], [46, 34, 104], [169, 92, 255]];
  for (let i = 0; i < d.length; i += 4) { const r = d[i] / 255, k = d[i + 1] / 255, b = d[i + 2] / 255; for (let j = 0; j < 3; j++) d[i + j] = A[j] * r + B[j] * k + E[j] * b; d[i + 3] = 255 * cl(Math.max(r, k, b) * 1.6); }
  g.putImageData(im, 0, 0);
}
/** one picture, w x h CSS px at k: the answer's own shape when there is one, else the monitor's */
let SMALL = null, WALL = null; const fewOn = () => R.dataset.few === '1', walls0 = () => Promise.all([import(HERE + 'reactor-screens.js?v=1').then((m) => { SMALL = m.SMALL; }), import(HERE + 'jarvis-walls.js?v=1').then((m) => { WALL = m.WALL; })].map((p) => p.catch(() => { /* the monitors' own drawings stay */ }))); let small = null;      // only a wide screen has walls: a phone never loads them
function picture(c, scr, w, h, k, t, visual, front) {
  c.width = Math.max(2, Math.round(w * k)); c.height = Math.max(2, Math.round(h * k)); const g = c.getContext('2d', { willReadFrequently: true });
  const clean = () => { g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.setTransform(k, 0, 0, k, 0, 0); g.globalCompositeOperation = 'lighter'; g.lineJoin = g.lineCap = 'round'; };
  let ok = false; clean(); if (visual && window.ROOM.paint) { try { ok = window.ROOM.paint(g, w, h, t, visual) !== false; } catch (_) { ok = false; } if (!ok) clean(); }
  if (!visual && !front && fewOn() && WALL && WALL[scr.id]) { try { ok = WALL[scr.id](g, w, h, scr.data, ICON[scr.id]) !== false; } catch (_) { ok = false; } if (!ok) clean(); }      // few words: one number and its picture (jarvis-walls.js)
  if (!ok && !visual && !front && SMALL && SMALL[scr.id]) { try { ok = SMALL[scr.id](g, w, h, scr.data) !== false; } catch (_) { ok = false; } if (!ok) clean(); }      // a small screen has its own layout (reactor-screens.js)
  if (!ok) { try { scr.draw(g, w, h, t, scr.data, front); } catch (_) { ink(g).text(scr.name, 18, 34, 20, 'r', 1, 600); } }
  tint(c);
}

function mount(cv, opts = {}) {
  const view = cv.parentElement, g = cv.getContext('2d'), STILL = !!opts.still, HOLD = /[?&]gpu=1/.test(location.search), K = Math.min(3, window.devicePixelRatio || 1);
  const coreBox = el('div', 'rx-core'), orbit = el('div', 'rx-orbit'), walls = el('div', 'rx-walls'); view.append(walls, orbit, coreBox); let holo = null, H1 = null, free = false, open = false, raw = 0, env = 0, vz = 0, histT = 0, out1 = null; const hist = new Float32Array(56); let sky = null, desk = null, pcs = null, pcNow = null, skyT = 0, slow = 0;
  let list = [], chips = [], scrs = [], front = null, visual = null, vkey = '', state = 'idle', reading = null, lvl = 0, core = null, dead = false, pad = { top: 62, bottom: 300 }, cw = 0, ch = 0, wide = wideNow(), base = 0, hudB = 0, room4 = 300;
  let first = opts.still ? null : el('img', 'rx-first'); if (first) { first.alt = ''; first.src = HERE + 'jarvis-reactor-still.webp'; first.onerror = () => { if (first) first.remove(); first = null; }; coreBox.append(first); }      // the first picture: the reactor itself, painted once, there before its 3D is
  const real = () => { if (!first || !core) return; const s = core.stats(), t = s.three; if (t === 'loading' || (t === 'on' && (s.post ? s.post.draws : s.frames3) < 2)) return; const f = first; first = null; boot = 1; f.classList.add('out'); setTimeout(() => f.remove(), 700); };
  let raf = 0, last = 0, on = false, want = true, frames = 0, em = 16, t0 = 0, drawT = 1, now = 0;
  let veil = 1, veil0 = 1, suit = null;      // the suit-up scene: how much of the real reactor is there (1 = all of it)
  const M = { depth: 0, speed: 1, warn: 0 }, MT = { ...M }; let quiet = false, stood = false;      // his core's mood: the colour of its light, how fast its sky runs. Never its size, never its shape. quiet = the calm view
  const hue = () => { const c = [112, 44, 230], to = M.depth > 0 ? [158, 74, 255] : [52, 22, 138], k = Math.abs(M.depth); return c.map((v, i) => Math.round(lerp(lerp(v, to[i], k), [214, 34, 96][i], M.warn * .8))).join(); };
  let boot = 1; try { if (!STILL && !sessionStorage.getItem('rx.woke')) { boot = 0; sessionStorage.setItem('rx.woke', '1'); } } catch (_) { /* private mode */ }
  const S = { x: 0, y: 0, d: 0, o: 1, p: 0, f: 1, c: 1, g: 1 }, T = { ...S }, lit = () => !!holo && holo.cards.length > 0;      // the core's place and width, the circle's light, the pane's, the floor's, the wires', the globe's

  /* ---------------------------------------------------------------- where everything goes */
  const jm = () => R.dataset.jm || 'home', p7 = () => PH7 && ch >= cw;
  const place = () => (lit() || (H1 && (free || (visual && H1.build(visual, 360, 240)))) ? stand() : { x: 14, y: pad.top, w: cw - 28, h: Math.max(60, ch * .4 - pad.top) });      // with a hologram: where it stands; without one the core has the place
  /** where a hologram stands: on a phone under the small core, on a computer at the right side, on a phone held sideways beside it */
  function stand() {
    const m = jm(), only = m === 'show', two = lit() && holo.cards.length > 1;
    if (wide) { const w = cl((cw - 560) / 2 - 56, 300, only ? 620 : 500), h = cl(ch * .5, 300, 460); if (only) { const W = Math.min(cw - 120, two ? 1060 : 720), H = cl(ch - pad.bottom - pad.top - 210, 240, 560); return { x: (cw - W) / 2, y: pad.top + 200, w: W, h: H }; } return { x: cw - w - 34, y: Math.max(pad.top + 30, (ch - h) / 2 - 40), w, h }; }
    if (cw > ch) { const x = cw * .5, y = pad.top + 2; return { x, y, w: Math.min(cw - x - 22, 560), h: Math.max(130, ch - y - (only ? pad.bottom : 74) - 8) }; }
    const w = Math.min(cw - 32, 560), y = pad.top + (ch < 600 ? 50 : ch < 720 ? 88 : cw > 700 ? 142 : 118), end = only ? ch - pad.bottom - 16 : ch * (ch < 600 ? .46 : ch < 720 ? .50 : .52); return { x: (cw - w) / 2, y, w, h: cl(end - y, ch < 600 ? 150 : 170, only ? 560 : cw > 700 ? 420 : 340) };
  }
  function aim() {
    cw = cv.clientWidth || innerWidth; ch = cv.clientHeight || innerHeight; const m = jm(), hud = D.getElementById('rxHud'), hb = hud ? hud.offsetTop + hud.offsetHeight : 0; R.toggleAttribute('data-open', open && !p7()); if (hb) hudB = hb;
    const top = Math.max(pad.top, wide ? 0 : hudB) + 6, bot = Math.max(top + 160, ch - (m === 'home' || m === 'think' || m === 'mission' ? pad.bottom : 300) - 6), z = bot - top; if (m === 'home') room4 = z;
    // October 7: the reactor fills the phone, the parts stand left and right of it
    const home = wide ? cl(Math.min(z * .94, cw * .4), 260, 640) : cl(Math.min(z * .86, cw * .75), 130, 460); if (!base || (!quiet && Math.abs(home - base) > base * .12)) { base = Math.round(home); coreBox.style.width = coreBox.style.height = base + 'px'; coreBox.style.margin = `${-base / 2}px 0 0 ${-base / 2}px`; }
    T.x = cw / 2; T.o = 1; T.p = 0; T.f = 1; T.c = state === 'listen' || state === 'speak' ? 0 : 1; T.g = m === 'home' || m === 'think' ? 1 : 0; const st = m !== 'think' && m !== 'home' && (front || free) && H1 && lit();
    if (st && wide) { T.y = m === 'show' ? pad.top + 96 : pad.top + (ch * .42 - pad.top) / 2; T.d = m === 'show' ? 210 : Math.min(home * .8, ch * .36); T.o = 0; T.p = .6; T.f = .6; }
    else if (st && cw > ch) { T.x = cw - Math.max(44, (cw - 620) / 4); T.y = ch - 40; T.d = Math.min(76, (cw - 600) / 2 - 20); if (T.d < 44) { T.x = cw * .5; T.y = 26; T.d = 44; } T.o = 0; T.p = .6; T.f = .1; }
    else if (st) { const k = ch < 600 ? 50 : ch < 720 ? 84 : cw > 700 ? 130 : 108; T.y = pad.top + k * .5; T.d = k; T.o = 0; T.p = .7; T.f = .12; }
    else if (m === 'answer' && pad.full) { const z2 = ch - pad.bottom - pad.top; T.y = pad.top + z2 * .5; T.d = wide ? Math.min(home, z2 * .96) : Math.min(home, z2 * .86); T.o = 0; T.g = .85; T.f = .9; }      // one short line and no picture: he keeps the screen, the words stand at the bottom
    else if ((m === 'answer' || m === 'mon' || m === 'mission') && !(wide && m === 'mission')) { const h = ch * (m === 'mission' ? .345 : .4) - pad.top; T.y = pad.top + h * .5; T.d = Math.min(home, h * 1.05); T.o = 0; T.f = .5; }
    else if (m === 'think' && pad.full) { const z2 = ch - pad.bottom - pad.top; T.y = pad.top + z2 * .5; T.d = wide ? Math.min(home * 1.04, z2 * .96) : Math.min(home * 1.04, z2 * .86); T.o = .85; }
    else if (m === 'think') { const a = pad.top, b = ch * .6; T.y = (a + b) / 2; T.d = wide ? Math.min(cw * .92, (b - a) * .96, home * 1.12) : Math.min(cw * .84, (b - a) * .80, home * 1.08); T.o = .85; }
    else { T.y = (top + bot) / 2; T.d = home * (state === 'listen' ? 1.05 : 1); }
    if (quiet && m === 'home') { const side = cw > ch && ch < 600; T.x = side ? cw * .27 : cw / 2; T.y = side ? ch / 2 : cw > ch ? ch * .36 : ch * .40; T.d = side ? Math.min(ch * .74, cw * .4) : cw > ch ? Math.min(ch * .52, cw * .5) : Math.min(cw * .74, ch * .46); T.c = 0; const want = Math.round(cl(T.d, 130, 640)); if (Math.abs(want - base) > base * .12) { base = want; coreBox.style.width = coreBox.style.height = base + 'px'; coreBox.style.margin = `${-base / 2}px 0 0 ${-base / 2}px`; }; }
    if (OCT && (m === 'home' || m === 'think') && !quiet) { const only = R.hasAttribute('data-ocore'); T.x = cw / 2; T.y = ch * (only ? .47 : .4583); T.d = Math.min(ch * (only ? .68 : .5456), cw * (only ? .5 : .341)); const want = Math.round(T.d); if (Math.abs(want - base) > base * .04) { base = want; coreBox.style.width = coreBox.style.height = base + 'px'; coreBox.style.margin = `${-base / 2}px 0 0 ${-base / 2}px`; } }
    else if (OCT && !quiet && m !== 'show') { if (pad.full) { const z2 = ch - pad.bottom - pad.top; T.d = Math.min(T.d, z2 * .84); } else if (m === 'answer' || m === 'mon') { T.y = ch * .318; T.d = ch * .265; } }      // an answer: the globe stays under the four words
    if (p7() && !quiet && (m === 'home' || m === 'think' || (m === 'answer' && pad.full))) {      // the phone of October 7: the globe touches both edges and never moves for a question
      const a = window.JOCT_AT || {}, d = a.d || Math.min(cw * .875, ch * .5), want = Math.round(d); T.x = cw / 2; T.y = R.hasAttribute('data-ocore') ? ch * .46 : a.y || Math.max(9, pad.top - 56) + 180 + d * .42; T.d = d; T.o = T.f = T.g = 1; T.p = T.c = 0; if (Math.abs(want - base) > base * .03) { base = want; coreBox.style.width = coreBox.style.height = base + 'px'; coreBox.style.margin = `${-base / 2}px 0 0 ${-base / 2}px`; }
    } else if (p7()) T.c = 0;
    if (jb) {      // something is being built (jarvis-build.js): the core stands aside, the model has the room
      if (wide) { T.x = cw * .265; T.y = ch * .45; T.d = Math.min(ch * .50, cw * .33); } else if (cw > ch) { T.x = cw * .2; T.y = ch * .46; T.d = Math.min(ch * .6, cw * .3); } else { T.d = cl(ch * .205, 104, 210); T.y = Math.max(20, jb.top || 0) + T.d * .56; T.x = cw / 2; }
      T.o = T.f = 1; T.g = .9; T.p = T.c = 0;
    }
    if (!S.d) Object.assign(S, T);
  }
  let jb = null;
  const HY = (r) => (OCT || PH7 ? S.y + S.d * .27 : S.y + r * (wide ? .94 : .9));      // where the floor begins
  const ring = () => ({ x: Math.min(cw / 2 - 33, S.d * .69), y: Math.min(S.d * .69, room4 / 2 - (innerHeight <= 660 ? 24 : 34), jm() === 'think' && !wide ? ((pad.full ? ch - pad.bottom : ch * .6) - pad.top) / 2 - 40 : 1e4) });       // a chip with its word is 62 px high: it never touches the boxes above or his line below

  /* ---------------------------------------------------------------- the floor, the light, the lines */
  const dust = Array.from({ length: 46 }, (_, i) => { const r = (n) => { const v = Math.sin((i + 1) * n) * 43758.5453; return v - Math.floor(v); }; return [r(12.9898), r(78.233), .3 + .7 * r(37.719), r(4.1414)]; });
  function ground(t) {
    const k = Math.min(1.5, K), W = Math.round(cw * k), H = Math.round(ch * k); if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
    g.setTransform(k, 0, 0, k, 0, 0); g.globalCompositeOperation = 'source-over'; g.fillStyle = '#000'; g.fillRect(0, 0, cw, ch); g.globalCompositeOperation = 'lighter';
    const R0 = wide ? Math.min(S.d * (OCT ? .569 : .56), cw * .27) : Math.min(S.d * (PH7 ? .569 : .735), cw * (PH7 ? .498 : .485)), old = S.y + S.d * .30, live = !!sky && !sky.lost, hy = live ? old : S.y + R0 * .92, fl = S.f * boot;
    const hot = state === 'think' ? 1.3 : state === 'listen' || state === 'speak' ? 1.1 + lvl * .5 : 1; gl(S.x, S.y, Math.max(S.d * 1.9, cw * .5), '104,56,150', .17 * boot); gl(cw * .16, ch * .06, S.d * 1.1, '84,44,134', .12 * boot); gl(cw * .9, ch * .8, S.d * 1.1, '84,44,134', .10 * boot); gl(S.x, S.y, S.d * .98, hue(), (.20 + .10 * M.depth + .10 * M.warn) * hot * boot * (OCT || PH7 ? .5 : 1));
    if (sky && t - skyT !== 0) { const dt = cl(t - skyT, 0, .1); skyT = t; sky.draw({ w: cw, h: ch, x: S.x, y: S.y, r: R0, phone: p7(), hy: p7() ? S.y + S.d * .56 : HY(R0), t: STILL ? 40 : t, dt: STILL ? 0 : dt * M.speed, lvl, bands: bd, ear: bh, steps: stepRing(dt), fade: (OCT || PH7 ? 1.55 : 1) * lerp(.12, boot * (1 + .22 * M.depth) * (S.o > .5 ? .35 + .65 * S.o : .85), S.g), floor: (OCT || PH7 ? 1.5 : 1) * fl * (1 + .3 * M.depth), state }); } else if (sky && STILL) sky.draw({ w: cw, h: ch, x: S.x, y: S.y, r: R0, phone: p7(), hy: p7() ? S.y + S.d * .56 : HY(R0), t: 40, dt: 0, lvl: 0, steps: stepRing(0), fade: (OCT || PH7 ? 1.55 : 1) * (.35 + .65 * S.o), floor: (OCT || PH7 ? 1.5 : 1) * fl, state });
    if (live && fl > .02) {                                                   // air: the horizon stands in a thin haze, and the floor shines where the core hangs over it
      const y = HY(R0) + 6, q = g.createLinearGradient(0, y - ch * .10, 0, y + ch * .12); q.addColorStop(0, 'rgba(96,44,190,0)'); q.addColorStop(.45, `rgba(96,44,190,${((OCT || PH7 ? .09 : .20) * fl).toFixed(3)})`); q.addColorStop(1, 'rgba(96,44,190,0)'); g.fillStyle = q; g.fillRect(0, y - ch * .10, cw, ch * .22);
      g.save(); g.translate(S.x, y + S.d * .16); g.scale(1, .17); gl(0, 0, S.d * .92, state === 'listen' || state === 'alert' ? '255,70,130' : state === 'think' ? '120,120,255' : '178,104,255', ((OCT || PH7 ? .22 : .34) + .30 * env * vz) * fl); g.restore();
    }
    if (!live) wires(R0, state === 'listen' ? '255,77,109' : state === 'think' ? '107,148,255' : '192,70,250', .6 * boot * (.2 + .8 * S.o));
    if (((wide && !OCT) || p7()) && S.o > .05) { g.fillStyle = `rgba(169,92,255,${(.55 * S.o * boot).toFixed(3)})`; for (let i = -16; i < 16; i++) { g.beginPath(); g.arc(S.x + (i + .5) * S.d * .021, S.y + S.d * (PH7 ? .469 : .505), S.d * .0055, 0, TAU); g.fill(); } }
    if (!live && fl > .02) {                                                   // the neon floor, running slowly toward him
      const far = Math.max(cw, ch) * .9, run = STILL ? 0 : (t * .12) % 1, lx = wide ? 92 : 46;
      for (let j = 0; j < 15; j++) { const z = (j + 1 - run) / 15, y = hy + 9 + far * z * z * .78; if (y > ch) continue; const a = cl(z * 2.4) * cl(1.45 - z) * .5 * fl; g.strokeStyle = `rgba(139,72,246,${a.toFixed(3)})`; g.lineWidth = .7 + z * 1.1; g.beginPath(); g.moveTo(0, y); g.lineTo(cw, y); g.stroke(); }
      const q = g.createLinearGradient(0, hy, 0, hy + far * .6); q.addColorStop(0, 'rgba(139,72,246,0)'); q.addColorStop(.12, `rgba(139,72,246,${(.24 * fl).toFixed(3)})`); q.addColorStop(1, `rgba(139,72,246,${(.42 * fl).toFixed(3)})`); g.strokeStyle = q; g.lineWidth = 1; g.beginPath();
      for (let i = -16; i <= 16; i++) { g.moveTo(cw / 2 + i * lx * .16, hy + 4); g.lineTo(cw / 2 + i * lx * 2.6, hy + far * .78); } g.stroke();
      g.save(); g.translate(S.x, hy + S.d * .13); g.scale(1, .2); gl(0, 0, S.d * .66, '197,139,255', .34 * fl); g.restore();
    }
    if (!live) { cloud(R0); g.globalAlpha = boot * (.35 + .65 * S.o); g.drawImage(haze, S.x - haze.width / 2, S.y - haze.height / 2); g.globalAlpha = 1; }
    if (!live) for (const p of dust) { const y = (1 - ((p[1] + (STILL ? 0 : t * .008 * p[2])) % 1)) * ch, a = .5 * p[2] * boot * (.55 + .45 * Math.sin(t * .5 + p[3] * 9)); g.fillStyle = p[3] > .7 ? `rgba(197,139,255,${a.toFixed(3)})` : `rgba(203,176,255,${a.toFixed(3)})`; g.beginPath(); g.arc(p[0] * cw, y, .5 + p[2] * .8, 0, TAU); g.fill(); }
    voice(t, R0); if (S.p > .02 && !(wide && lit())) {                                                  // the core throws the picture down on the pane
      const L = place(), q = g.createLinearGradient(0, S.y, 0, L.y + L.h * .7), hol = lit(), a = S.p * (hol ? .5 : 1) * out(drawT * 2.2); q.addColorStop(0, `rgba(${V},${(.42 * a).toFixed(3)})`); q.addColorStop(1, `rgba(${C},0)`); g.fillStyle = q; g.beginPath(); g.moveTo(S.x - 9, S.y); g.lineTo(L.x, L.y + L.h * .7); g.lineTo(L.x + L.w, L.y + L.h * .7); g.lineTo(S.x + 9, S.y); g.fill();
    }
    const wire = (x, y, i, lit) => { const dx = x - S.x, dy = y - S.y, n = Math.hypot(dx, dy) || 1, r0 = S.d * .47, x0 = S.x + dx / n * r0, y0 = S.y + dy / n * r0, a = S.o * boot * (wide ? 1 : S.c); if (n < r0 + 8 || a < .03) return; const q = g.createLinearGradient(x0, y0, x, y); q.addColorStop(0, `rgba(${C},${.05 * a})`); q.addColorStop(1, `rgba(${lit ? C : V},${(lit ? .95 : .5) * a})`); g.strokeStyle = q; g.lineWidth = lit ? 1.8 : 1; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x, y); g.stroke();
      if (STILL) return; const u = (t * (lit ? .9 : .16) + i * .37) % 1; g.fillStyle = `rgba(214,240,255,${(.9 * Math.sin(u * Math.PI) * a).toFixed(3)})`; g.beginPath(); g.arc(lerp(x, x0, u), lerp(y, y0, u), lit ? 2.3 : 1.4, 0, TAU); g.fill(); };
    if (wide) scrs.forEach((s, i) => { if (s.r) wire(s.r.side < 0 ? s.r.x + s.r.w : s.r.x, s.r.y + s.r.h / 2, i, s.id === reading || s.id === front); }); else if (S.o * S.c > .03 && (open || jm() !== 'home')) chips.forEach((c, i) => wire(c.x, c.y, i, c.id === reading));
  }
  /* the ring of his steps (reactor-scene.js): one eighth for each real jarvis:step while he thinks, the newest turns to the front; gone when he answers */
  let steps = 0; const sr = { n: 0, grow: 1, turn: 0, y: 0, r: 1, a: 0, on: false, done: false, still: STILL };
  function stepRing(dt) {
    const w = cw > ch, k = (v) => 1 - Math.exp(-dt * v); if (STILL) { sr.a = sr.on ? 1 : 0; sr.turn = sr.n - .5; } else { sr.a += ((sr.on ? 1 : 0) - sr.a) * k(sr.on ? 7 : 3.2); sr.turn += (sr.n - .5 - sr.turn) * k(5.5); if (sr.grow < 1) sr.grow = Math.min(1, sr.grow + dt / .5); }
    const low = w && !(mis && !jb); sr.y = low ? -.74 : -.43; sr.r = low ? .92 : .96;      /* a job's name stands right under the globe on a computer */ return sr.a > .01 ? sr : null;
  }
  /* what is heard, 24 bands from low to high (jarvis:level { bands }): only real sound has bands; without them the quieter line of loudness below stays as it was */
  const bd = new Float32Array(24), bt = new Float32Array(24), bh = [0, 0, 0]; let bAt = -9, bz = 0;
  const onBands = (e) => { const b = e.detail && e.detail.bands; if (!b || b.length !== 24) return; for (let i = 0; i < 24; i++) bt[i] = cl(+b[i] || 0); bAt = performance.now() / 1000; }; addEventListener('jarvis:level', onBands); addEventListener('jarvis:bands', onBands);
  function hearing(dt) {
    const live = performance.now() / 1000 - bAt < .25 && (state === 'speak' || state === 'listen'); bz += ((live ? 1 : 0) - bz) * (1 - Math.exp(-dt * 8)); if (bz < .002 && !live) { if (bh[0] + bh[1] + bh[2] > 0) { bd.fill(0); bh.fill(0); } bz = 0; return; }
    for (let i = 0; i < 24; i++) { const v = live ? bt[i] : 0; bd[i] += (v - bd[i]) * (1 - Math.exp(-dt * (v > bd[i] ? 24 : 7))); } const m = (a, b) => { let x = 0; for (let i = a; i < b; i++) x += bd[i]; return x / (b - a); }; bh[0] = m(0, 7); bh[1] = m(7, 16); bh[2] = m(16, 24);
  }
  /** the sound itself, round the globe: 56 moments a side, the newest on top. His voice points at the core, JARVIS's voice away from it. Then the one ring that goes out: done, or a warning */
  function voice(t, R0) {
    if (vz > .02 && S.d > 0) {
      const inn = state !== 'speak', c = inn ? '255,150,176' : '226,206,255', r0 = Math.min(cw / 2 - 5, R0 * 1.0), r1 = inn ? r0 : Math.max(S.d * .56, r0 - 34), n = hist.length; g.lineCap = 'round';
      if (bz > .01) for (const hotter of [0, 1]) {                       // what is heard, by its pitch: low at the bottom, high on top, both sides alike
        g.lineWidth = hotter ? 2 : 1; g.strokeStyle = `rgba(${c},${((hotter ? .95 : .30) * vz * bz * boot).toFixed(3)})`; g.beginPath(); for (let i = 0; i <= 64; i++) { const f = i / 64 * 23, j = Math.min(22, f | 0), v = lerp(bd[j], bd[j + 1], f - j), hot = v > .12; if (hot !== !!hotter) continue; const L = 3 + 34 * v; for (const s of i && i < 64 ? [1, -1] : [1]) { const a = Math.PI / 2 - s * i / 64 * Math.PI, x = Math.cos(a), y = Math.sin(a), e = inn ? r1 - L : r1 + L; g.moveTo(S.x + x * r1, S.y + y * r1); g.lineTo(S.x + x * e, S.y + y * e); } } g.stroke();
      }
      if (bz < .99) for (const hotter of [0, 1]) { g.lineWidth = hotter ? 1.8 : 1; g.strokeStyle = `rgba(${c},${((hotter ? .95 : .34) * vz * boot * (1 - bz)).toFixed(3)})`; g.beginPath(); for (let i = 0; i < n; i++) { const v = STILL ? .18 + .3 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * .43)) : hist[i], far = 1 - i / n * .55, on = v > .10; if (on !== !!hotter) continue; const L = 3 + 30 * v * far; for (const s of i ? [1, -1] : [1]) { const a = -Math.PI / 2 + s * (i + .0) / n * Math.PI * .995, x = Math.cos(a), y = Math.sin(a), e = inn ? r1 - L : r1 + L; g.moveTo(S.x + x * r1, S.y + y * r1); g.lineTo(S.x + x * e, S.y + y * e); } } g.stroke(); }
      gl(S.x, S.y, S.d * (.66 + .16 * env), inn ? '255,77,130' : '169,92,255', .30 * env * vz);
    }
    if (out1) { const u = STILL ? 1 : cl((t - out1.t) / (out1.bad ? 1.6 : 1.05)); if (u >= 1) out1 = null; else { const e = out(u), a = (1 - u) ** 1.6; for (const [k, w, b] of [[1, 2, .9], [.955, 1, .4], [.9, 1, .2]]) { g.strokeStyle = `rgba(${out1.bad ? '255,92,122' : '214,190,255'},${(a * b).toFixed(3)})`; g.lineWidth = w; g.beginPath(); g.arc(S.x, S.y, lerp(S.d * .34, R0 * 1.25, e) * k, 0, TAU); g.stroke(); } } }
  }
  const gl = (x, y, r, c, a) => { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${c},${a})`); q.addColorStop(.45, `rgba(${c},${a * .32})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); };
  let haze = null, hazeR = 0;
  function cloud(r) {                                                 // his two clouds of dust and the soft discs without WebGL: painted once for this size, then only placed
    if (haze && Math.abs(hazeR - r) < r * .04) return; haze = haze || el('canvas'); hazeR = r; haze.width = Math.min(1600, Math.round(r * 4.4)); haze.height = Math.min(1100, Math.round(r * 3)); const q = haze.getContext('2d'), X = haze.width / 2, Y = haze.height / 2; let n = 7; const f = () => (n = n * 16807 % 2147483647) / 2147483647, bell = () => (f() + f() + f() + f() - 2) / 1.15, INK = ['169,92,255', '192,70,250', '191,38,211', '87,69,250', '184,66,117', '245,217,255']; q.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 26; i++) { const x = f() * haze.width, y = f() * haze.height, z = 9 + 29 * f() * f(), d = q.createRadialGradient(x, y, 0, x, y, z), c = INK[i % 5], a = .06 + .1 * f(); d.addColorStop(0, `rgba(${c},${a})`); d.addColorStop(.84, `rgba(${c},${a * 1.5})`); d.addColorStop(1, `rgba(${c},0)`); q.fillStyle = d; q.fillRect(x - z, y - z, 2 * z, 2 * z); }
    for (let i = 0; i < 1500; i++) { const side = f() < .5 ? -1 : 1, far = f(), x = X + side * (.86 + .34 * bell() + .25 * far * far) * r, y = Y - (-.1 * side + .62 * bell() + .5 * far * far * side) * r, s = Math.pow(f(), 1.6), c = INK[Math.floor(f() * 6)]; q.fillStyle = `rgba(${c},${(.62 - .46 * s).toFixed(3)})`; q.beginPath(); q.arc(x, y, .7 + 4.2 * s, 0, TAU); q.fill(); }
  }
  function wires(r, c, a) {                                           // the globe without WebGL: the same wires, drawn flat
    const T0 = .30; g.lineWidth = .8; g.strokeStyle = `rgba(${c},${a.toFixed(3)})`; g.beginPath(); const p = (th, ph) => { const x = Math.sin(th) * Math.cos(ph), y = Math.cos(th), z = Math.sin(th) * Math.sin(ph); return [S.x + x * r, S.y - (y * Math.cos(T0) - z * Math.sin(T0)) * r]; };
    for (let i = 0; i < 8; i++) for (let j = 0; j <= 48; j++) { const q = p(j / 48 * TAU, i / 8 * Math.PI + .4); if (j) g.lineTo(...q); else g.moveTo(...q); } for (let i = 1; i < 9; i++) for (let j = 0; j <= 48; j++) { const q = p(i / 9 * Math.PI, j / 48 * TAU); if (j) g.lineTo(...q); else g.moveTo(...q); } g.stroke();
  }
  /* the parts, circling (a phone) */
  function circle() {
    const r = ring(), n = chips.length, b = out(boot); const o = S.o * S.c; orbit.style.opacity = (o * veil).toFixed(3); orbit.style.visibility = o < .01 ? 'hidden' : ''; orbit.classList.toggle('live', o > .7 && jm() === 'home'); orbit.classList.toggle('rest', !open && jm() === 'home'); if (o < .01) return;
    chips.forEach((c, i) => { const a = -Math.PI / 2 + Math.PI / n + i * TAU / n, q = Math.cos(a), k = Math.abs(q) > .6 ? q : Math.sign(q) * .62; c.x = S.x + k * r.x * b; c.y = S.y + Math.sin(a) * r.y * b; c.e.style.transform = `translate3d(${c.x.toFixed(1)}px,${c.y.toFixed(1)}px,0) translate(-50%,-50%) scale(${(.4 + .6 * b).toFixed(3)})`; });
  }
  /* the same parts as live screens left and right (a computer) */
  let asked = false;
  function hang() {
    walls.hidden = !wide || OCT; orbit.hidden = wide; if (!wide || !cw || OCT) return; if (!asked) { asked = true; (small = small || walls0()).then(() => { if (dead) return; for (const s of scrs) s.key = ''; hang(); }); import('./reactor-panels.js?v=5').then((b) => { if (dead) return; desk = b.mountPanels(walls, (id) => (opts.onTap ? opts.onTap(id) : room.focus(id))); if (pcNow) desk.stats(pcNow); hang(); const money = () => { if (desk && window.__rxNums) desk.money(window.__rxNums.map((m) => ({ ...m, tap: () => (opts.onTap ? opts.onTap(m.id) : room.focus(m.id)) }))); }; addEventListener('rx:nums', money); money(); }).catch(() => { /* the walls stand without it */ }); } const gap = 12, w = cl(cw * .225, 250, 340), top = 66, x1 = 26, few = fewOn(), pcs0 = !!(pcNow && pcNow.on), low = !few && ch < 830, hp = low ? 176 : 164, y0 = top + hp + gap, n = low ? 3 : 4, yOf = (side) => (few && (side || !pcs0) ? top + 6 : y0), hOf = (side) => cl((ch - yOf(side) - 26 - gap * (n - 1)) / n, 84, 190), use = (a) => a.filter((s) => { s.e.hidden = low && (s.id === 'planner' || s.id === 'news'); if (s.e.hidden) s.r = null; return !s.e.hidden; }), L = use(scrs.slice(0, 4)), Q = use(scrs.slice(4, 8)); R.style.setProperty('--wx', x1 + 'px'); R.style.setProperty('--ww', w + 'px'); R.style.setProperty('--wy', y0 + 'px'); walls.classList.toggle('pc', pcs0); if (desk) desk.more(low);      // a low window: three tall screens a side, Planner and News as buttons under the clock
     if (desk) [desk.left, desk.right].forEach((e, i) => (e.dataset.side = i ? 'r' : 'l') && Object.assign(e.style, { left: (i ? cw - x1 - w : x1) + 'px', top: top + 'px', width: w + 'px', height: hp + 'px' })), desk.slim(w < 285);
    [L, Q].forEach((col, side) => { const y = yOf(side), h = hOf(side); col.forEach((s, i) => { s.r = { x: side ? cw - x1 - w : x1, y: y + i * (h + gap), w, h, side: side ? 1 : -1 }; s.e.dataset.side = side ? 'r' : 'l'; Object.assign(s.e.style, { left: s.r.x + 'px', top: s.r.y + 'px', width: w + 'px', height: h + 'px' }); const key = `${s.sig}|${w | 0}|${h | 0}|${few}`; if (s.key !== key) { s.key = key; picture(s.c, s.scr, w, h, Math.min(2, K), 1, null, false); } }); });
  }
  function light() { for (const c of chips) c.e.classList.toggle('rd', c.id === reading); for (const s of scrs) { s.e.classList.toggle('rd', s.id === reading || s.id === front); s.e.classList.toggle('dim', !!front && s.id !== front); } }

  /* ---------------------------------------------------------------- one step, one frame */
  function step(dt) {
    aim(); const f = 1 - Math.exp(-dt * 7.5); for (const k in S) S[k] = Math.abs(T[k] - S[k]) < .002 ? T[k] : lerp(S[k], T[k], f); boot = Math.min(1, boot + dt / .8); lvl *= Math.exp(-dt * 3.2); raw *= Math.exp(-dt * 11); env += (raw - env) * (1 - Math.exp(-dt * (raw > env ? 26 : 7))); vz += ((state === 'listen' || state === 'speak' ? 1 : 0) - vz) * (1 - Math.exp(-dt * 7)); histT += dt; if (vz > .01 && histT > .034) { histT = 0; hist.copyWithin(1, 0); hist[0] = env; } if (front) drawT = Math.min(1, drawT + dt / .75);
    if (core && (state === 'listen' || state === 'speak')) core.setLevel(lvl); const e = 1 - Math.exp(-dt * .9); for (const k in M) M[k] += (MT[k] - M[k]) * e; hearing(dt);
  }
  function draw() {
    if (!cw) aim(); if (veil > 0) ground(now); circle(); const b = out(boot * 1.15); coreBox.style.transform = `translate3d(${S.x.toFixed(1)}px,${S.y.toFixed(1)}px,0) scale(${(S.d / base * (first ? 1 : .55 + .45 * b) * (1 + .075 * env * vz)).toFixed(4)})`; coreBox.classList.toggle('mini', S.d < 230 && !!core && core.stats().three === 'on'); if (holo && lit()) holo.src({ x: S.x, y: S.y }); coreBox.style.opacity = ((first ? 1 : b) * veil).toFixed(3); if (veil !== veil0) { veil0 = veil; const o = veil < 1 ? veil.toFixed(3) : ''; for (const e of [cv, sky && sky.canvas]) if (e) { if (o) { e.style.setProperty('transition', 'none', 'important'); e.style.setProperty('opacity', o, 'important'); } else { e.style.removeProperty('opacity'); e.style.removeProperty('transition'); } } walls.style.opacity = o; }
    if (first) real(); frames += 1; if (!t0) { t0 = 1; setTimeout(() => { if (opts.onReady && !dead) opts.onReady(); }, 0); }
  }
  const busy = () => state !== 'idle' || !!suit || !!out1 || vz > .02 || boot < 1 || (front && drawT < 1) || Object.keys(S).some((k) => Math.abs(T[k] - S[k]) > .4 * ('opfcg'.includes(k) ? .02 : 1));
  const loop = (n) => { if (!on) return; raf = requestAnimationFrame(loop); const ms = n - last; if (ms < 12 || (!busy() && ms < (quiet ? 47 : 31))) return; last = n; const dt = cl(ms / 1000, 0, .05); now += dt; em += (ms - em) * .05; if (sky && !HOLD) { slow = busy() && em > 21 ? slow + ms : Math.max(0, slow - ms * .5); if (slow > 1500 && sky.level > 1) { sky.quality(sky.level - 1); slow = 0; } } step(dt); draw(); };
  const settle = () => { if (dead) return; boot = 1; aim(); Object.assign(S, T); Object.assign(M, MT); drawT = 1; draw(); }; let wait = 0, still0 = ''; const later = () => { cancelAnimationFrame(wait); wait = requestAnimationFrame(() => { if (!STILL && on) return; if (quiet) { aim(); const k = JSON.stringify([T, MT, state, cv.clientWidth, cv.clientHeight]); if (k === still0) return; still0 = k; } else still0 = ''; settle(); }); };      // the night view is drawn again only when something in it changed
  const go = () => { if (on || dead || STILL || !want || D.hidden) return; on = true; last = performance.now(); raf = requestAnimationFrame(loop); if (core && core.hold) core.hold(false); if (pcs) pcs.rest(false); }, halt = () => { on = false; if (pcs && !STILL) pcs.rest(true); cancelAnimationFrame(raf); raf = 0; if (core && core.hold) core.hold(true); };
  const vis = () => (D.hidden ? halt() : go()), size = () => { const w = wideNow(), k = [cv.clientWidth, cv.clientHeight, innerWidth, innerHeight, hudB].join(); if (w !== wide) { wide = w; base = 0; } tell(); aim(); hang(); stage(); if (k !== sizeK) { sizeK = k; later(); } }; let sizeK = '';
  const few1 = () => { hang(); later(); }; addEventListener('jarvis:few', few1); D.addEventListener('visibilitychange', vis); addEventListener('resize', size); const ro = window.ResizeObserver ? new ResizeObserver(size) : null; if (ro) ro.observe(cv);
  let stepT = '', mis = 0; const job = (n) => { if (n === steps) return; steps = n; if (n) { if (!sr.on) { sr.a = 0; sr.turn = n - 1; } sr.on = true; sr.done = false; sr.n = n; sr.grow = STILL ? 1 : 0; if (STILL || !on) later(); } else { stepT = ''; sr.on = false; sr.done = true; } if (core && core.setWork) core.setWork(n ? 1 - .74 ** n : 0); };
  const onStep = (e) => { const d = e.detail || {}; if (d.text && state === 'think' && d.text !== stepT) { if (!stepT && mis) job(0); stepT = d.text; job(steps + 1); } if (d.text || d.page) room.read(`${d.page || ''} ${d.text || ''}`); }; addEventListener('jarvis:step', onStep);
  const talk = () => { const m = D.getElementById('mic'); if (m && jm() === 'home') m.click(); }; coreBox.addEventListener('click', (e) => { const b = coreBox.getBoundingClientRect(), far = Math.hypot(e.clientX - b.x - b.width / 2, e.clientY - b.y - b.height / 2); if (far > b.width * .40) unfold(!open); else talk(); }); cv.addEventListener('click', () => { if (!wide && jm() === 'home') unfold(!open); });
  try { open = localStorage.getItem('jarvis.open') === '1'; } catch (_) { /* private mode */ }
  function unfold(v) { if (open === !!v || (p7() && v)) return; open = !!v; try { localStorage.setItem('jarvis.open', open ? '1' : '0'); } catch (_) { /* not kept */ } R.toggleAttribute('data-open', open); aim(); dispatchEvent(new CustomEvent('rx:open', { detail: open })); if (STILL || !on) later(); }
  /* holograms */
  const stage = () => { if (!holo) return; view.dataset.holo = lit() ? '1' : '0'; if (lit()) { const L = stand(), m = jm(); holo.el.style.visibility = m === 'home' || m === 'think' ? 'hidden' : ''; if (m !== 'home' && m !== 'think') holo.place(L, { x: T.x, y: T.y }); } else holo.el.style.visibility = ''; }, bring = (v) => { if (!holo || !v || !holo.can(v)) return false; aim(); holo.el.style.visibility = ''; holo.place(stand(), { x: S.x, y: S.y }); return holo.show(v); };
  import('./jarvis-holo.js?v=5').then((m) => { if (dead) return; H1 = m; holo = m.mountHolo(view, { still: STILL, into: (v, i, hit) => (window.JPICTURE && window.JPICTURE.into ? window.JPICTURE.into(v, i, hit) : null), onPull: (d) => dispatchEvent(new CustomEvent('rx:pull', { detail: d })), onChange: () => { view.dataset.holo = lit() ? '1' : '0'; if (free && !lit()) free = false; aim(); stage(); dispatchEvent(new Event('rx:holo')); if (STILL || !on) later(); } }); if (front && visual) { bring(visual); aim(); if (STILL || !on) later(); } dispatchEvent(new Event('rx:holo')); }).catch(() => { /* the words stand alone */ });

  /* ---------------------------------------------------------------- the page's handle */
  const room = {
    set(s) { if (!CORE[s]) return; if (s === state) { aim(); stage(); return; } const was = state; state = s; if (!STILL && s === 'alert') out1 = { t: now, bad: true }; else if (!STILL && (was === 'think' || was === 'speak') && (s === 'answer' || s === 'idle')) out1 = { t: now }; if (s === 'listen' || s === 'speak') hist.fill(0); stage(); if (s !== 'think') { room.read(null); stepT = ''; job(mis); } if (core) core.setState(CORE[s]); view.dataset.s = s; aim(); if (STILL || !on) later(); },
    level(v) { v = cl(+v || 0); lvl = Math.max(lvl, v); raw = Math.max(raw, v); },
    /** the suit-up scene (jarvis-suit.js): dark, then the reactor builds itself where it stands. -> a promise of true when it ran; hurry() ends it kindly */
    async suitUp(x = {}) { if (STILL || dead || suit) return false; const m = await import('./jarvis-suit.js?v=1').catch(() => null); if (!m || dead || suit || D.hidden) return false;
      const three = () => (core && core.stats ? core.stats().three : 'loading'); if (three() === 'loading') { const t1 = performance.now(); while (three() === 'loading') { if (dead || D.hidden || performance.now() - t1 > (x.wait || 2500) || (x.off && x.off())) return false; await new Promise((k) => setTimeout(k, 60)); } await new Promise((k) => setTimeout(k, 450)); if (dead || suit || D.hidden || (x.off && x.off())) return false; }      // the drawing gives way to the real one: it has to be there first
      if (x.onStart) x.onStart(); want = true; go(); veil = 0; if (core && core.hold) core.hold(true);      // nobody sees them in the dark: the real ones rest until the light
      return new Promise((ok) => { suit = m.playSuit(view, { at: () => ({ x: S.x, y: S.y, d: S.d }), onLock: x.onLock, onLight(k) { if (k > 0 && veil === 0) { if (core && core.hold && on) core.hold(false); stood = true; tell(); if (x.onLight) x.onLight(); } veil = k; }, onEnd() { suit = null; veil = 1; ok(true); } }); }); },
    get suit() { return suit; },
    /** what the core answers to, slowly and never as a beat: depth -1..1 (money, the hour), speed .4..1.6, warn 0..1 */
    mood(m) { const was = JSON.stringify(MT); for (const [k, a, b] of [['depth', -1, 1], ['speed', .4, 1.6], ['warn', 0, 1]]) if (m && Number.isFinite(m[k])) MT[k] = cl(m[k], a, b); if ((STILL || !on) && JSON.stringify(MT) !== was) later(); return { ...MT }; }, get feels() { return { ...M }; },
    /** the calm view (jarvis-scenes.js): the core has the screen, about twenty pictures a second */
    calm(v) { quiet = !!v; tell(); aim(); if (STILL || !on) later(); },
    get holo() { return holo; }, get words() { return H1 ? H1.words : null; }, get open() { return open; }, unfold,
    /** something is being built: v = { top } -> the core makes room; null = it comes back. at() = where the core is this moment, px of the window */
    /** a job that runs on its own (a mission): how many of its steps are truly done. Steps of a question he asks meanwhile come first */
    mission(n) { n = Math.max(0, n | 0); if (n === mis && n === steps) return; mis = n; if (D.documentElement.dataset.jm === 'think') return; stepT = ''; job(n); },
    build(v) { jb = v || null; aim(); if (STILL || !on) later(); }, at() { const b = cv.getBoundingClientRect(); return { x: b.left + S.x, y: b.top + S.y, d: S.d }; }, get steps() { return { n: sr.on ? sr.n : 0, on: sr.on, a: sr.a }; }, get heard() { return bh.slice(); },
    /** a hologram with no part behind it (jarvis:show): the page calls this, then gives the place 'show' or 'answer' */
    light(v, beside) { if (!holo || !holo.can(v)) return false; free = true; aim(); holo.el.style.visibility = ''; holo.place(stand(), { x: S.x, y: S.y }); drawT = STILL ? 1 : 0; return beside && lit() ? holo.beside(v) : holo.show(v); }, dark() { free = false; if (holo) holo.drop(); aim(); if (STILL || !on) later(); },
    screens(l) {
      list = (Array.isArray(l) ? l : []).filter((x) => x && x.id && typeof x.draw === 'function').map((s) => { let sig = ''; try { sig = JSON.stringify(s.data); } catch (_) { sig = String(Math.random()); } return { ...s, sig }; });
      const use = list.filter((s) => NAME[s.id]).slice(0, 8), key = use.map((s) => s.id).join();
      if (orbit.dataset.k !== key) {
        orbit.dataset.k = key; orbit.textContent = walls.textContent = ''; if (desk) walls.append(desk.left, desk.right); const tap = (id) => () => { if (opts.onTap) opts.onTap(id); else room.focus(id); };
        chips = use.map((s) => { const e = el('div', 'rx-chip'); e.dataset.id = s.id; e.innerHTML = `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.700" stroke-linecap="round" stroke-linejoin="round"><path d="${ICON[s.id]}"/></svg>`; e.append(el('span', '', NAME[s.id])); e.addEventListener('click', tap(s.id)); orbit.append(e); return { id: s.id, e, x: 0, y: 0 }; });
        scrs = use.map((s) => { const e = el('div', 'rx-scr'), c = el('canvas'); e.dataset.id = s.id; e.dataset.name = NAME[s.id]; e.append(c, el('i'), el('i')); e.addEventListener('click', tap(s.id)); walls.append(e); return { id: s.id, e, c }; });
      }
      for (const s of scrs) { s.scr = use.find((x) => x.id === s.id); s.sig = s.scr.sig; } if (front && !list.some((s) => s.id === front)) room.focus(null); aim(); hang(); light(); if (STILL || !on) later();
    },
    focus(id, v) { const s = id ? list.find((x) => x.id === id) : null, nv = s && v && v.kind ? v : s && v === undefined && s.visual ? s.visual : null, k = nv ? JSON.stringify(nv) : ''; if ((s ? s.id : null) === front && k === vkey && !(nv && H1 && !lit())) return; if (s) free = false; front = s ? s.id : null; visual = nv; vkey = k; drawT = STILL ? 1 : 0; if (s) reading = null; light(); if (!(nv && bring(nv)) && !free && holo && holo.cards.length) holo.drop(); aim(); stage(); if (STILL || !on) later(); },
    read(x) { const s = String(x || ''), p = x ? list.find((q) => q.id === s) || list.find((q) => q.reads instanceof RegExp && q.reads.test(s)) || list.find((q) => s.toLowerCase().includes(q.name.toLowerCase())) : null; if ((p ? p.id : null) === reading) return; reading = p ? p.id : null; light(); if (STILL) later(); },
    space(p) { const q = { ...pad, full: false, ...(p || {}) }; if (OCT) q.top = Math.max(q.top, ch * .15); const same = ['top', 'bottom', 'full'].every((k) => q[k] === pad[k]); pad = q; aim(); hang(); stage(); if (!same && (STILL || !on)) later(); },
    rect() { const b = cv.getBoundingClientRect(); cw = cv.clientWidth || cw; ch = cv.clientHeight || ch; const L = wide && H1 && lit() && jm() !== 'show' ? { x: (cw - 560) / 2, y: pad.top, w: 560, h: ch * .42 - pad.top } : !wide && cw > ch && lit() ? { x: 0, y: pad.top, w: cw, h: ch - pad.top } : place(); return { x: b.left + L.x, y: b.top + L.y, w: L.w, h: L.h }; },
    stop() { want = false; halt(); if (holo) holo.rest(true); }, start() { want = true; if (holo) holo.rest(false); if (STILL) later(); else go(); },
    destroy() { if (suit) suit.end(); dead = true; halt(); D.removeEventListener('visibilitychange', vis); removeEventListener('resize', size); removeEventListener('jarvis:few', few1); removeEventListener('jarvis:step', onStep); removeEventListener('jarvis:level', onBands); removeEventListener('jarvis:bands', onBands); if (ro) ro.disconnect(); if (core) core.destroy(); if (sky) sky.destroy(); if (holo) holo.destroy(); if (pcs) pcs.stop(); if (desk) desk.stop(); for (const e of [walls, orbit, coreBox]) e.remove(); },
    where(id) { const c = wide ? scrs.find((s) => s.id === id) : chips.find((s) => s.id === id); if (!c) return null; const b = cv.getBoundingClientRect(); return wide ? (c.r ? { x: b.left + c.r.x + c.r.w / 2, y: b.top + c.r.y + c.r.h / 2 } : null) : { x: b.left + c.x, y: b.top + c.y }; },
    get frames() { return frames; }, get lost() { return false; }, get state() { return state; }, get front() { return front; }, get visual() { return visual; }, get reading() { return reading; }, get core() { return core; }, get sky() { return sky; }, get pc() { return pcNow; }, get parts() { return list; }, get stats() { const c = core && core.stats ? core.stats() : null; return { ms: Math.round(em * 10) / 10, dpr: K, frames, running: on, flat: !!c && !/^(on|loading)$/.test(c.three), core: c }; },
  };
  aim(); hang(); view.dataset.s = state; if (STILL) later(); else { draw(); go(); }
  const tell = () => { if (core && p7() && !quiet) core.setStats(pcNow && pcNow.on ? pcNow : { on: false, asked: true, cpu: null, ram: null, disk: null, battery: null, word: (window.JOCT_AT || {}).word || ' ' }, true, false); else if (core && OCT && !quiet) { const s = pcNow && pcNow.on ? pcNow : { cpu: null, ram: null, disk: null, battery: null }; core.setStats({ ...s, on: true }, true, false); } else if (core && (quiet || (stood && !(pcNow && pcNow.on) && engine() === 'waking up'))) core.setStats(null, wide, !wide && innerHeight <= 760);      /* resting, or he just stood up: the ring says what he is, not what still loads */ else if (core && pcNow) core.setStats({ ...pcNow, word: engine().toUpperCase() }, wide, !wide && innerHeight <= 760); }; for (const k of ['olympus:os', 'olympus:load']) addEventListener(k, () => tell());
  const ready = () => { core.setState(CORE[state]); tell(); if (!STILL && !on && core.hold) core.hold(true); };
  import(OCT || PH7 ? './reactor-scene.js?v=3' : './jarvis-reactor-sky.js?v=1').then((m) => { if (dead) return; sky = m.mountScene(view, coreBox); if (sky && !HOLD && Math.min(screen.width, screen.height) < 380) sky.quality(1); if (STILL || !on) later(); }).catch(() => { /* the flat sky stays */ });
  import('../jarvis/core-visual.js?v=14').then((m) => {
    if (dead) return; core = m.mountCore(coreBox, { hud: true, design: 'nexus', theme: THEME, effects: STILL ? 'off' : 'ultra', least: 'high', adapt: !HOLD }); ready();      // ?gpu=1 holds the quality (tests, pictures)
  }).catch(() => { if (!dead) coreBox.classList.add('plain'); });
  import('./reactor-stats.js?v=2').then((a) => {
    if (dead) return;
    pcs = a.watch((s) => { pcNow = s; if (s.on) hadPc = true; if (desk) desk.stats(s); tell(); view.dataset.pc = s.on ? 'on' : s.asked ? 'off' : 'ask'; dispatchEvent(new CustomEvent('rx:pc', { detail: s })); }); if (!STILL && !on) pcs.rest(true);
  }).catch(() => { /* the ring keeps its first words */ });
  return room;
}

/** what is true when no computer answers: one that was here is gone; this phone does it itself; its engine wakes; or there is nothing */
let hadPc = false; const engine = () => { const o = window.OS, l = window.OS_LOAD; return hadPc ? 'computer not connected' : o && o.phone ? `this phone · ${o.tools ? `${o.tools} abilities ready` : 'ready'}` : o || (l && l.off) ? 'computer not connected' : l ? 'waking up' : 'computer not connected'; };

/* ------------------------------------------------------------------ the head-up lines: hello, the day, the market, two boxes with his numbers */
function hud() {
  const h = D.getElementById('jh'), top = D.querySelector('#jhud .rm-top'); if (!h || !top) return; h.setAttribute('aria-label', 'JARVIS'); h.textContent = ''; h.append(el('small', '', 'OLYMPUS'), el('span', '', 'J.A.R.V.I.S.'));
  const box = el('div', 'rx-hud'); box.id = 'rxHud'; const hi = el('p', 'rx-hi'), row = el('div', 'rx-row'); box.append(hi, row); top.after(box);
  const mk = (id) => { const b = el('button', 'rx-box'), l = el('span', 'l'), v = el('b'), s = el('small'); b.type = 'button'; b.append(l, v, s); b.addEventListener('click', () => { const r = window.JHOME && window.JHOME.room; if (r && window.JHOME.tap) window.JHOME.tap(id); }); row.append(b); return { b, l, v, s }; }, A = mk('payout'), B = mk('bots');
  let ses = null, off = null, pc = null; const p0 = (v) => (v === null ? '--' : Math.round(v) + '%');
  const say = () => {
    const n = new Date(), f = (o) => new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', ...o }).format(n), hr = +f({ hour: 'numeric', hourCycle: 'h23' }); hi.textContent = ''; hi.append(el('b', '', hr >= 4 && hr < 12 ? 'Good morning' : hr >= 12 && hr < 18 ? 'Good afternoon' : 'Good evening'), ` · ${f({ weekday: 'short', month: 'short', day: 'numeric' }).replace(',', '')} · ${f({ hour: 'numeric', minute: '2-digit' })}`);
    if (innerWidth < 1021 && innerHeight <= 760) { hi.textContent = ''; hi.append(el('b', '', f({ hour: 'numeric', minute: '2-digit' })), !pc || !pc.asked ? '' : pc.on ? ` · CPU ${p0(pc.cpu)} · RAM ${p0(pc.ram)} · DISK ${p0(pc.disk)}` : ` · ${engine()}`); return; }      // a short screen: the ring has no room for words, they stand here
    if (ses && off) { try { hi.append(` · NQ ${ses(Date.now(), off).open ? 'open' : 'closed'}`); } catch (_) { /* no word on the market */ } }
  };
  /** a number is never cut: first the label gives way, then the type gets smaller */
  const whole = () => { for (const [x, long, short] of [[A, 'Funded 25K', 'Funded'], [B, 'Bots', 'Bots']]) { x.l.textContent = long; x.v.style.fontSize = ''; const cut = () => x.v.scrollWidth > x.v.clientWidth + .5; if (!x.v.clientWidth || !cut()) continue; x.l.textContent = short; for (let z = parseFloat(getComputedStyle(x.v).fontSize); cut() && z > 13; z -= 1) x.v.style.fontSize = z + 'px'; } };
  const nums = () => {
    const d = window.__jhud && window.__jhud.data, at = (k) => (d && d.arcs.find((x) => x.k === k)) || null, a = at('a'), b = at('b'); if (!a) return;
    A.l.textContent = 'Funded 25K'; A.v.textContent = a.big; A.s.textContent = a.sub.replace('1st', 'first'); A.b.dataset.tone = a.tone === 'off' ? 'off' : a.big[0] === '+' ? 'ok' : a.big[0] === '-' ? 'bad' : 'ice';
    B.l.textContent = 'Bots'; B.v.textContent = b.big; B.s.textContent = b.sub; B.b.dataset.tone = b.tone; whole(); if (document.fonts && document.fonts.status !== 'loaded') document.fonts.ready.then(whole);
    window.__rxNums = [{ id: 'payout', name: 'Funded 25K', big: a.big, sub: A.s.textContent, tone: A.b.dataset.tone }, { id: 'bots', name: 'Bots', big: b.big, sub: b.sub, tone: b.tone }]; dispatchEvent(new Event('rx:nums'));
  };
  addEventListener('rx:pc', (e) => { pc = e.detail; say(); }); for (const k of ['olympus:os', 'olympus:load']) addEventListener(k, () => say()); addEventListener('resize', say); say(); setInterval(say, 20e3); for (const k of ['ren:data', 'jarvis:numbers']) addEventListener(k, () => setTimeout(nums, 0)); addEventListener('resize', () => whole()); addEventListener('rx:open', () => whole()); const wait = setInterval(() => { if (window.__jhud && window.__jhud.data) { clearInterval(wait); nums(); } }, 200);
  import('./live-screens.js?v=1').then((m) => { ses = m.session; return fetch('../nq/hubs/vol.json').then((r) => r.json()).then((v) => { off = m.daysOff(v); say(); }); }).catch(() => { /* the line stays without the market */ });
  const line = D.getElementById('jline'), fit = () => { line.dataset.long = line.textContent.length > 62 ? '1' : '0'; }; new MutationObserver(fit).observe(line, { childList: true, characterData: true, subtree: true }); fit();
  const form = D.getElementById('ask'), send = el('button', 'rx-send', 'SEND'); send.type = 'submit'; if (form) form.append(send);
}
window.ROOM = { mount, ink, look: 'reactor' }; hud();
})();
