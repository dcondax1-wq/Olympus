/* Oxbow's hero: a 20 by 14 ft addition that goes up piece by piece on its own plan. Every stud, joist and board is a real box with a week. */
import { make, loop, trs, boxGeo, lathe, rgb } from '../gl.js?v=1';
const $ = i => document.getElementById(i), calm = window.site.calm, slider = $('wk'), lot = $('lot');
const STEPS = [[0, 'The plan', 'Drawings and permit'], [1, 'Footings and slab', 'Dig, pour, wait for it to cure'], [3, 'Framing', 'Walls stand up in a few days'], [6, 'Roof', 'Rafters, decking, metal'], [8, 'Windows and door', 'Now it is dry inside'], [9.5, 'Siding', 'Board by board'], [12, 'Inside', 'Wiring, insulation, drywall'], [14.5, 'Deck and lights', 'The last inspection'], [16, 'Keys', 'You walk through it with a list']];
let want = +slider.value, now = want, yaw = .58, spin = 0, kick = () => {};
function words() { const s = [...STEPS].reverse().find(s => want >= s[0] - .01), w = Math.round(want); $('wn').textContent = w; $('wt').textContent = s[1]; $('wd').textContent = s[2]; slider.setAttribute('aria-valuetext', 'Week ' + w + ', ' + s[1]); }
slider.addEventListener('input', () => { want = +slider.value; words(); kick(); }); words();

const cv = document.createElement('canvas'), g = make(cv); if (!g) window.site.still(lot);
if (g) {
  cv.setAttribute('aria-hidden', 'true'); lot.append(cv);
  const ball = g.mesh(lathe(Array.from({ length: 9 }, (_, i) => { const a = Math.PI * i / 8; return [-.5 * Math.cos(a), .5 * Math.sin(a) + .0001]; }), 14)), B = g.mesh(boxGeo()), P = [], W = 6, D = 4.3, H = 2.6, T = .1, RISE = 1.45, OV = .38;     // metres; the house sits on x (long) by z
  const add = (t, p, s, c, o = {}) => P.push({ t, p, s, c: typeof c === 'string' ? rgb(c) : c, ...o });
  const pine = ['#d9b48a', '#cfa679', '#e0bf98', '#c99e70'], pk = i => pine[i % 4], conc = '#b9bdc2', board = ['#f3f5f6', '#eceff1', '#f7f8f9'], roof = '#1d242f', dark = '#20262f';
  add(1.1, [0, .06, 0], [W + .3, .3, D + .3], conc, { r: .9 }); add(1.7, [0, .22, 0], [W, .06, D], '#c9ccd0', { r: .8 });
  const y0 = .25;
  /* openings per wall: [from, to, sill, head] along the wall */
  const walls = [{ n: 's', o: [0, D / 2], dir: [1, 0], len: W, ax: 0, open: [[-2.35, -1.15, .75, 2.15], [-.35, 2.35, 0, 2.2]] }, { n: 'n', o: [0, -D / 2], dir: [1, 0], len: W, ax: 0, open: [[-1.6, -.4, .9, 2.1], [.6, 1.8, .9, 2.1]] },
    { n: 'e', o: [W / 2, 0], dir: [0, 1], len: D, ax: 1, open: [[-.95, .95, .7, 2.15]] }, { n: 'w', o: [-W / 2, 0], dir: [0, 1], len: D, ax: 1, open: [] }];
  walls.forEach((w, wi) => {
    const L = w.len / 2, inset = w.ax ? -Math.sign(w.o[0]) * T / 2 : -Math.sign(w.o[1]) * T / 2;
    const at = (u, y, d = 0) => w.ax ? [w.o[0] + inset + d * Math.sign(w.o[0]), y, u] : [u, y, w.o[1] + inset + d * Math.sign(w.o[1])], sz = (u, y, d) => w.ax ? [d, y, u] : [u, y, d];
    const t0 = 3 + wi * .55; let k = 0;
    add(t0, at(0, y0 + .02), sz(w.len, .04, T), pk(wi)); add(t0 + .5, at(0, y0 + H - .02), sz(w.len, .04, T), pk(wi + 1)); add(t0 + .55, at(0, y0 + H - .06), sz(w.len, .04, T), pk(wi + 2));
    for (let u = -L + .02; u <= L + .001; u += .406) { const o = w.open.find(o => u > o[0] - .02 && u < o[1] + .02), t = t0 + .05 + (k++) * .035;
      if (!o) add(t, at(u, y0 + H / 2), sz(.04, H - .08, T), pk(k)); else { if (o[2]) add(t, at(u, y0 + o[2] / 2), sz(.04, o[2] - .06, T), pk(k)); add(t, at(u, y0 + (o[3] + H) / 2), sz(.04, H - o[3] - .08, T), pk(k)); } }
    for (const o of w.open) { const m = (o[0] + o[1]) / 2, l = o[1] - o[0]; for (const u of [o[0], o[1]]) add(t0 + .5, at(u, y0 + H / 2), sz(.05, H - .08, T), pk(k++)); add(t0 + .6, at(m, y0 + o[3] + .07), sz(l, .14, T), pk(k)); if (o[2]) add(t0 + .6, at(m, y0 + o[2] - .02), sz(l, .04, T), pk(k + 1));
      /* the window or the glass door */
      const door = !o[2], y = y0 + (o[2] + o[3]) / 2, h = o[3] - o[2], n = door ? 3 : l > 1.5 ? 2 : 1, tw = 8 + wi * .3 + (door ? .3 : 0);
      add(tw, at(m, y, -.01), sz(l, h, .02), '#9fc0d8', { r: .06, glass: 1 }); for (const e of [-1, 1]) { add(tw, at(m + e * l / 2, y, .055), sz(.07, h + .07, .13), dark); add(tw, at(m, y + e * h / 2, .055), sz(l + .07, .07, .13), dark); }
      for (let i = 1; i < n; i++) add(tw, at(o[0] + l * i / n, y, .04), sz(.06, h, .08), dark); if (!door) add(tw + .1, at(m, y0 + o[2] - .06, .11), sz(l + .2, .05, .16), '#ffffff'); }
    /* siding, board by board, round the openings and up the gable */
    const bh = .155; let row = 0;
    for (let y = y0 - .1; y < y0 + H + (w.ax ? RISE : .02); y += bh) {
      let half = L + .06; const top = y0 + H; if (y > top) half = Math.max(0, (D / 2 + .06) * (1 - (y + bh * .6 - top) / RISE)); if (half < .08) break;
      const cuts = w.open.filter(o => y + bh * .5 > y0 + o[2] - .02 && y + bh * .5 < y0 + o[3] + .02).sort((a, b) => a[0] - b[0]); let a = -half; const segs = []; cuts.forEach(o => { segs.push([a, o[0]]); a = o[1]; }); segs.push([a, half]);
      segs.forEach(s => { if (s[1] - s[0] > .03) add(9.4 + row * .075 + wi * .22, at((s[0] + s[1]) / 2, y + bh / 2, .075), sz(s[1] - s[0], bh - .012, .035), board[(row + wi) % 3], { r: .55 }); }); row++;
    }
    /* sheathing behind it, so the house closes when the roof is on */
    const pan = 1.2; for (let u = -L; u < L - .01; u += pan) { const e = Math.min(L, u + pan), bits = [[u, e, 0, H]]; let out = bits;
      w.open.forEach(o => { out = out.flatMap(b => { const x0 = Math.max(b[0], o[0]), x1 = Math.min(b[1], o[1]); if (x1 <= x0) return [b]; const r = []; if (x0 > b[0]) r.push([b[0], x0, b[2], b[3]]); if (x1 < b[1]) r.push([x1, b[1], b[2], b[3]]); if (o[2] > 0) r.push([x0, x1, 0, o[2]]); r.push([x0, x1, o[3], H]); return r; }); });
      out.forEach(b => add(7 + wi * .25 + (u + L) * .05, at((b[0] + b[1]) / 2, y0 + (b[2] + b[3]) / 2, .055), sz(b[1] - b[0] - .01, b[3] - b[2] - .01, .012), '#c8a36f', { r: .85 })); }
    if (w.ax) for (let i = 0; i < 9; i++) { const y = i * RISE / 9, h = (D / 2) * (1 - (y + .08) / RISE); if (h > .1) add(7.3 + i * .05, at(0, y0 + H + y + RISE / 18, .055), sz(h * 2, RISE / 9, .012), '#c8a36f', { r: .85 }); }
  });
  /* roof: ridge along x */
  const ang = Math.atan2(RISE, D / 2), run = Math.hypot(RISE, D / 2) + OV, ym = y0 + H, mid = run / 2 - OV;
  const slope = (x, off, s, lift) => { const d = mid + off, z = D / 2 - d * Math.cos(ang); return [x, ym + d * Math.sin(ang) + lift * Math.cos(ang), s * (z + lift * Math.sin(ang))]; };
  add(5.6, [0, ym + RISE + .02, 0], [W + .5, .2, .04], pk(1));
  for (let i = 0, x = -W / 2 + .02; x <= W / 2 + .001; x += .597, i++) { for (const s of [1, -1]) add(5.7 + i * .07, slope(x, 0, s, .06), [.04, .16, run], pk(i + (s > 0 ? 1 : 0)), { rx: s * ang }); add(5.65 + i * .07, [x, ym + .06, 0], [.04, .14, D], pk(i + 2)); }
  for (const s of [1, -1]) { for (let r = 0; r < 3; r++) for (let c = 0; c < 5; c++) add(6.7 + r * .2 + c * .06 + (s < 0 ? .3 : 0), slope(-W / 2 - .2 + (c + .5) * (W + .4) / 5, (r - 1) * run / 3, s, .155), [(W + .4) / 5 - .01, .015, run / 3 - .01], '#c8a36f', { rx: s * ang, r: .85 });
    const n = 14, pw = (W + .5) / n; for (let c = 0; c < n; c++) { const x = -W / 2 - .25 + (c + .5) * pw; add(7.5 + c * .05 + (s < 0 ? .4 : 0), slope(x, -.02, s, .175), [pw, .02, run + .06], roof, { rx: s * ang, r: .38, k: .35 }); add(7.55 + c * .05 + (s < 0 ? .4 : 0), slope(x - pw / 2, -.02, s, .2), [.022, .05, run + .06], roof, { rx: s * ang, r: .38, k: .35 }); }
    add(8.2, slope(0, -run / 2 - .03, s, .12), [W + .54, .17, .03], '#ffffff', { rx: s * ang }); for (const e of [1, -1]) add(8.3, slope(e * (W / 2 + .26), 0, s, .1), [.03, .2, run + .06], '#ffffff', { rx: s * ang }); }
  add(8.2, [0, ym + RISE + .2, 0], [W + .52, .05, .2], roof, { r: .4, k: .3 });
  for (const x of [-1, 1]) for (const z of [-1, 1]) add(11.7, [x * (W / 2 + .035), y0 + H / 2 - .05, z * (D / 2 + .035)], [.14, H + .1, .14], '#ffffff');
  /* deck, steps, path, planting */
  for (let i = 0; i < 15; i++) add(14.2 + i * .05, [.95, .2, D / 2 + .22 + i * .145], [4.1, .04, .135], i % 2 ? '#a9876a' : '#b39275', { r: .7 }); add(14, [.95, .08, D / 2 + 1.25], [4, .18, 2.1], '#7d6550');
  add(15, [.95, .06, D / 2 + 2.55], [1.7, .1, .36], '#b39275'); for (let i = 0; i < 3; i++) add(15.2 + i * .1, [.95, .012, D / 2 + 3.15 + i * .62], [1.2, .03, .5], '#aeb4bb', { r: .9 });
  const leaf = ['#5f8f5a', '#4d7d50', '#76a268']; let q = 7; const rnd = () => (q = q * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < 90; i++) { const x = i < 40 ? -W / 2 - .1 + rnd() * 1.9 : i < 70 ? W / 2 + .4 + rnd() * .35 : -1.15 + rnd() * .15, z = i < 40 ? D / 2 + .4 + rnd() * .5 : i < 70 ? -1.6 + rnd() * 3 : D / 2 + .3 + rnd() * .7, s = .16 + rnd() * .22; add(15.3 + rnd() * .5, [x, s * .4, z], [s, s, s], leaf[i % 3], { r: .95, ball: 1 }); }
  for (const x of [-1.62, 2.75]) add(15.4, [x > 0 ? 2.68 : -.7, y0 + 2.02, D / 2 + .15], [.1, .2, .12], '#fff0d8', { lamp: 1 });

  /* the plan on the ground */
  const N = 2048, S = 16, c = document.createElement('canvas'); c.width = c.height = N; const x = c.getContext('2d'), m = N / S, X = v => (v + S / 2) * m;
  const plan = () => { x.clearRect(0, 0, N, N); x.strokeStyle = x.fillStyle = '#fff'; x.lineWidth = 1.5; x.globalAlpha = .16; for (let i = 0; i <= S * 2; i++) { x.beginPath(); x.moveTo(i * m / 2, 0); x.lineTo(i * m / 2, N); x.moveTo(0, i * m / 2); x.lineTo(N, i * m / 2); x.stroke(); }
    x.globalAlpha = 1; const wall = (a, b, l, h) => x.fillRect(X(a), X(b), l * m, h * m); walls.forEach(w => { const L = w.len / 2; let a = -L; [...w.open, [L, L]].forEach(o => { const l = o[0] - a; if (l > 0) w.ax ? wall(w.o[0] - (w.o[0] > 0 ? .14 : 0), a, .14, l) : wall(a, w.o[1] - (w.o[1] > 0 ? .14 : 0), l, .14); if (o[1] > o[0]) { x.lineWidth = 3; x.beginPath(); const q = w.ax ? w.o[0] - Math.sign(w.o[0]) * .07 : w.o[1] - Math.sign(w.o[1]) * .07; w.ax ? (x.moveTo(X(q), X(o[0])), x.lineTo(X(q), X(o[1]))) : (x.moveTo(X(o[0]), X(q)), x.lineTo(X(o[1]), X(q))); x.stroke(); } a = o[1]; }); });
    x.lineWidth = 3; x.setLineDash([18, 12]); x.strokeRect(X(-1.1), X(D / 2 + .15), 4.1 * m, 2.2 * m); x.setLineDash([]); x.font = '600 50px OverpassMono, monospace'; x.textAlign = 'center';
    const dim = (x0, z0, x1, z1, t, side) => { x.save(); x.translate(X((x0 + x1) / 2), X((z0 + z1) / 2)); const l = Math.hypot(x1 - x0, z1 - z0) * m; if (side) x.rotate(-Math.PI / 2); x.beginPath(); x.moveTo(-l / 2, 0); x.lineTo(-104, 0); x.moveTo(104, 0); x.lineTo(l / 2, 0); for (const e of [-1, 1]) { x.moveTo(e * l / 2 - 14, 14); x.lineTo(e * l / 2 + 14, -14); x.moveTo(e * l / 2, -26); x.lineTo(e * l / 2, 26); } x.stroke(); x.fillText(t, 0, 17); x.restore(); };
    dim(-W / 2, D / 2 + 3, W / 2, D / 2 + 3, "19'-8\"", 0); dim(W / 2 + 1.15, -D / 2, W / 2 + 1.15, D / 2, "14'-1\"", 1); x.font = '600 44px OverpassMono, monospace'; x.fillText('FAMILY ROOM', X(0), X(-.2)); x.fillText('DECK', X(.95), X(D / 2 + 1.3)); g.ground(c); kick(); };
  plan(); if (document.fonts) document.fonts.load('600 50px OverpassMono').then(plan, () => {});

  const ease = t => 1 - Math.pow(1 - t, 3); let first = true, grab = null;
  const step = dt => {
    const gap = want - now; now = calm || Math.abs(gap) < .004 ? want : now + gap * Math.min(1, dt * 7); yaw += spin * dt; spin *= Math.pow(.02, dt);
    const css = getComputedStyle(lot).backgroundColor.match(/\d+/g).slice(0, 3).map(v => Math.pow(v / 255, 2.2)), items = [{ g: B, m: trs([0, -.05, 0], [40, .1, 40]), c: css.map(v => v * 1.02), r: .95, t: 2 }], lit = Math.max(0, Math.min(1, (now - 14.8) / .8));
    for (const p of P) { const a = (now - p.t) / .55; if (a <= 0) continue; const e = a >= 1 ? 1 : ease(a), up = (1 - e) * 1.5; if (e < .04) continue;
      items.push({ g: p.ball ? ball : B, m: trs([p.p[0], p.p[1] + up, p.p[2]], e < 1 ? p.s.map(v => v * Math.min(1, .25 + e)) : p.s, p.rx || 0, p.ry || 0, 0), c: p.glass ? [.24 + lit * .46, .36 + lit * .04, .47 - lit * .29] : p.c, r: p.r ?? .72, k: p.k || 0, e: p.glass ? lit * .5 : p.lamp ? .3 + lit : 0 }); }
    const wide = cv.width > cv.height * 1.2, R = wide ? 15.2 : 15.5, el = .52;
    g.draw({ items, eye: [Math.sin(yaw) * R * Math.cos(el), R * Math.sin(el), Math.cos(yaw) * R * Math.cos(el)], at: [0, 1.25, .5], fov: wide ? 34 : Math.min(48, 35 / Math.min(1, cv.width / cv.height)), shift: wide ? Math.min(.4, .16 + (cv.width / cv.height - 1.2) * .4) : 0, lift: wide ? .02 : -.02,
      focus: [0, 1, .5], span: 7, sun: [.55, .95, .75], sunC: [3.5, 3.35, 3.1], sky: [.62, .74, 1], gnd: css.map(v => v * .9 + .05), bg: css, fog: [6.2, 9.4], plan: S, soft: 1.5 });
    if (first) { first = false; lot.classList.add('on'); } return now !== want || Math.abs(spin) > .01;
  };
  cv.addEventListener('pointerdown', e => { grab = [e.pointerId, e.clientX]; cv.setPointerCapture(e.pointerId); }); cv.addEventListener('pointermove', e => { if (!grab || grab[0] !== e.pointerId) return; const d = (grab[1] - e.clientX) * .008; yaw += d; spin = d * 22; grab[1] = e.clientX; kick(); });
  for (const n of ['pointerup', 'pointercancel']) cv.addEventListener(n, () => { grab = null; });
  cv.addEventListener('gl:lost', () => window.site.still(lot)); kick = loop(lot, cv, step); addEventListener('site:theme', () => setTimeout(kick, 30));
  /* once: it builds itself up to week nine, then the slider is yours */
  if (!calm && !/[?&]still/.test(location.search)) { now = 0; want = 0; setTimeout(() => { want = +slider.value; kick(); }, 700); }
}
