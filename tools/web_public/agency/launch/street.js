/* The street in the hero (lane a-site, 2026-12-26): five shopfronts at dusk whose lights come on, one of them carrying the visitor's own name.
   Two canvases are painted once: what the street is made of (colour), and the light each shop gives. A small shader adds them up, with wet
   asphalt that mirrors them. No library, no picture files. Taps switch a shop on or off, a sideways drag walks along the street.
   mount(canvas, {name, day, still, played, onState, top, onTap}) -> {name(v, relight), day(b), lights(b), fit(), state(), destroy()} */
const U = 640, H = 1000, N = 5, YOU = 2;                       // one shop = 640 x 1000 texture pixels, five shops, the middle one is yours

function rng(s) { return () => (s = (s * 16807) % 2147483647) / 2147483647; }
const rgb = (c, k = 1) => `rgb(${c.map((v) => Math.max(0, Math.min(255, Math.round(v * k)))).join(',')})`;

const SHOPS = [
  { word: 'Bakery', wall: [150, 86, 70], trim: [214, 208, 198], front: [38, 58, 62], top: 118, bays: 3, awn: [168, 52, 40], stripe: [232, 228, 220], glow: [255, 214, 178], kind: 'bake' },
  { word: 'Barber', wall: [178, 184, 188], trim: [92, 100, 110], front: [30, 40, 66], top: 210, bays: 2, glow: [226, 238, 255], kind: 'barber', flip: true },
  { word: '', wall: [112, 62, 54], trim: [222, 216, 208], front: [22, 30, 42], top: 60, bays: 3, glow: [255, 226, 198], kind: 'you' },
  { word: 'Flowers', wall: [96, 122, 118], trim: [226, 226, 218], front: [44, 74, 62], top: 170, bays: 2, awn: [58, 104, 84], stripe: [222, 230, 222], glow: [255, 224, 206], kind: 'flower', flip: true },
  { word: 'Repairs', wall: [134, 112, 100], trim: [60, 62, 68], front: [120, 46, 34], top: 130, bays: 3, glow: [236, 242, 255], kind: 'fix' },
];

function bricks(g, x, y, w, h, c, r) {
  g.fillStyle = rgb(c, 0.72); g.fillRect(x, y, w, h);
  for (let j = 0, yy = y; yy < y + h; yy += 11, j++) for (let xx = x - (j % 2) * 15; xx < x + w; xx += 30) {
    const a = Math.max(x, xx), b = Math.min(x + w, xx + 28.4); if (b <= a) continue;
    g.fillStyle = rgb(c, 0.86 + r() * 0.26); g.fillRect(a, yy, b - a, Math.min(9.6, y + h - yy));
  }
}
function boards(g, x, y, w, h, c, r) { for (let yy = y; yy < y + h; yy += 17) { g.fillStyle = rgb(c, 0.95 + r() * 0.09); g.fillRect(x, yy, w, 17); g.fillStyle = rgb(c, 0.66); g.fillRect(x, yy + 14.6, w, 2.4); } }
function ledge(g, x, y, w, h, c) { g.fillStyle = rgb(c); g.fillRect(x, y, w, h); g.fillStyle = rgb(c, 1.14); g.fillRect(x, y, w, h * 0.22); g.fillStyle = rgb(c, 0.55); g.fillRect(x, y + h * 0.8, w, h * 0.2); g.fillStyle = 'rgba(0,0,0,.32)'; g.fillRect(x, y + h, w, h * 0.5); }
function soft(g, x, y, r, c, a) { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${c},${a})`); q.addColorStop(0.4, `rgba(${c},${a * 0.36})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); }
function person(g, x, f, h, c, k = 1, apron) {               // f = the floor line, h = height, k = which way they face
  const q = (a) => a * h; g.fillStyle = c; g.beginPath(); g.ellipse(x + k * q(0.012), f - q(0.925), q(0.056), q(0.07), 0, 0, 7); g.fill(); g.fillRect(x - q(0.026), f - q(0.88), q(0.052), q(0.06));
  g.beginPath(); g.moveTo(x - q(0.03), f - q(0.85)); g.quadraticCurveTo(x - q(0.13), f - q(0.835), x - q(0.142), f - q(0.76)); g.lineTo(x - q(0.165), f - q(0.5)); g.lineTo(x - q(0.115), f - q(0.49)); g.lineTo(x - q(0.1), f - q(0.66)); g.lineTo(x - q(0.112), f - q(0.42)); g.lineTo(x - q(0.095), f); g.lineTo(x + q(0.095), f); g.lineTo(x + q(0.112), f - q(0.42)); g.lineTo(x + q(0.1), f - q(0.68));
  g.lineTo(x + k * q(0.13) + q(0.01), f - q(0.58)); g.lineTo(x + q(0.03) + k * q(0.2), f - q(0.6)); g.lineTo(x + q(0.02) + k * q(0.2), f - q(0.645)); g.lineTo(x + q(0.16), f - q(0.63)); g.lineTo(x + q(0.142), f - q(0.76)); g.quadraticCurveTo(x + q(0.13), f - q(0.835), x + q(0.03), f - q(0.85)); g.fill();
  if (apron) { g.fillStyle = apron; g.beginPath(); g.roundRect(x - q(0.075), f - q(0.72), q(0.15), q(0.42), 5); g.fill(); g.fillRect(x - q(0.06), f - q(0.84), 4, q(0.13)); g.fillRect(x + q(0.045), f - q(0.84), 4, q(0.13)); }
}

/* the room behind the glass, painted as light */
function room(g, kind, x, y, w, h, glow, r) {
  g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
  const q = g.createLinearGradient(0, y, 0, y + h);
  q.addColorStop(0, rgb([glow[0], glow[1] * 0.98, glow[2] * 0.95], 0.94)); q.addColorStop(0.5, rgb([glow[0], glow[1] * 0.94, glow[2] * 0.86], 0.7)); q.addColorStop(1, rgb([glow[0], glow[1] * 0.86, glow[2] * 0.74], 0.36)); g.fillStyle = q; g.fillRect(x, y, w, h);
  const d1 = rgb(glow, 0.5), d2 = rgb(glow, 0.3), d3 = rgb(glow, 0.16), hi = rgb(glow, 1.2);
  g.fillStyle = 'rgba(0,0,0,.1)'; g.fillRect(x, y + h * 0.7, w, h * 0.3);
  const shelf = (yy, a, b) => { g.fillStyle = d2; g.fillRect(x + w * a, yy, w * (b - a), 5); };
  if (kind === 'bake') {
    for (let j = 0; j < 3; j++) { const yy = y + h * (0.3 + j * 0.15); shelf(yy, 0.05, 0.95); for (let xx = x + w * 0.08; xx < x + w * 0.9; xx += 34) { const lw = 22 + r() * 8; g.fillStyle = rgb([224, 150 + r() * 34, 104], 0.62 + r() * 0.26); g.beginPath(); g.ellipse(xx + 13, yy - 8, lw / 2, 10 + r() * 3, 0, Math.PI, 0); g.lineTo(xx + 13 + lw / 2, yy); g.lineTo(xx + 13 - lw / 2, yy); g.fill(); } }
    g.fillStyle = d3; g.fillRect(x, y + h * 0.78, w, h * 0.22); g.fillStyle = rgb(glow, 0.86); g.fillRect(x, y + h * 0.76, w, 7);
    for (let k = 0; k < 4; k++) { const cx = x + w * (0.16 + k * 0.23), cy = y + h * 0.76; g.fillStyle = d2; g.fillRect(cx - 2, cy - 20, 4, 20); g.fillRect(cx - 26, cy - 23, 52, 4); g.fillStyle = [rgb([240, 214, 206], 0.9), rgb([176, 92, 84], 0.9), rgb([236, 230, 220], 0.96), rgb([150, 98, 76], 0.9)][k]; g.beginPath(); g.roundRect(cx - 21, cy - 48, 42, 26, 5); g.fill(); }
    person(g, x + w * 0.62, y + h * 1.26, 272, rgb(glow, 0.27), -1, rgb([226, 220, 212], 0.72)); g.fillStyle = d3; g.fillRect(x, y + h * 0.78, w, h * 0.22); g.fillStyle = rgb(glow, 0.86); g.fillRect(x, y + h * 0.76, w, 7);
  } else if (kind === 'barber') {
    for (let k = 0; k < 3; k++) { const mx = x + w * (0.09 + k * 0.31); g.fillStyle = hi; g.fillRect(mx - 4, y + h * 0.2, w * 0.21 + 8, h * 0.33); g.fillStyle = rgb(glow, 0.64); g.fillRect(mx, y + h * 0.2 + 4, w * 0.21, h * 0.33 - 8); g.fillStyle = d2; g.fillRect(mx - 6, y + h * 0.57, w * 0.21 + 12, 6);
      const cx = mx + w * 0.1, cy = y + h * 0.9; g.fillStyle = d3; g.beginPath(); g.roundRect(cx - 21, cy - 128, 42, 28, 9); g.roundRect(cx - 27, cy - 98, 54, 60, 10); g.roundRect(cx - 38, cy - 58, 76, 24, 8); g.fill(); g.fillRect(cx - 5, cy - 36, 10, 32); g.fillRect(cx - 24, cy - 6, 48, 6); }
    person(g, x + w * 0.62, y + h * 1.18, 276, rgb(glow, 0.2), -1);
  } else if (kind === 'flower') {
    for (let j = 0; j < 3; j++) { const yy = y + h * (0.42 + j * 0.22); shelf(yy, 0, 1); for (let xx = x + 16; xx < x + w - 8; xx += 46) { g.fillStyle = rgb([120, 132, 136], 0.5 + r() * 0.2); g.beginPath(); g.moveTo(xx, yy - 27); g.lineTo(xx + 32, yy - 27); g.lineTo(xx + 27, yy); g.lineTo(xx + 5, yy); g.fill();
      const pc = [[236, 92, 104], [246, 236, 232], [240, 150, 168], [226, 74, 58], [214, 226, 240]][Math.floor(r() * 5)]; for (let m = 0; m < 16; m++) { const a = r() * 6.28, rr = r() * 23, fx = xx + 16 + Math.cos(a) * rr, fy = yy - 46 + Math.sin(a) * rr * 0.8; g.fillStyle = m % 3 ? rgb(pc, 0.62 + r() * 0.44) : rgb([84, 128, 92], 0.6 + r() * 0.4); g.beginPath(); g.arc(fx, fy, 4 + r() * 4.4, 0, 7); g.fill(); } } }
  } else if (kind === 'fix') {
    g.strokeStyle = d3; for (let k = 0; k < 2; k++) { const cx = x + w * (0.24 + k * 0.5), cy = y + h * 0.36; g.lineWidth = 5; for (const dx of [-42, 42]) { g.beginPath(); g.arc(cx + dx, cy, 32, 0, 7); g.stroke(); } g.lineWidth = 4.5; g.beginPath(); g.moveTo(cx - 42, cy); g.lineTo(cx - 14, cy - 40); g.lineTo(cx + 30, cy - 38); g.lineTo(cx + 2, cy); g.lineTo(cx - 14, cy - 40); g.moveTo(cx - 42, cy); g.lineTo(cx + 2, cy); g.moveTo(cx + 42, cy); g.lineTo(cx + 26, cy - 54); g.lineTo(cx + 40, cy - 58); g.moveTo(cx - 26, cy - 50); g.lineTo(cx - 6, cy - 50); g.stroke(); }
    g.fillStyle = d2; g.fillRect(x, y + h * 0.78, w, h * 0.22); g.fillStyle = rgb(glow, 0.8); g.fillRect(x, y + h * 0.76, w, 7); for (let xx = x + 12; xx < x + w; xx += 30) { g.fillStyle = r() > 0.5 ? rgb([200, 70, 52], 0.7) : d3; g.fillRect(xx, y + h * 0.76 - 10 - r() * 22, 15, 32); g.fillStyle = d2; g.fillRect(xx, y + h * 0.76, 15, 6); }
    person(g, x + w * 0.5, y + h * 1.24, 270, rgb(glow, 0.22), 1, rgb([176, 66, 50], 0.7)); g.fillStyle = d2; g.fillRect(x, y + h * 0.78, w, h * 0.22); g.fillStyle = rgb(glow, 0.8); g.fillRect(x, y + h * 0.76, w, 7);
  } else if (kind === 'you') {
    const fr = [[0.08, 0.2, 0.2, 0.2], [0.33, 0.16, 0.14, 0.26], [0.52, 0.22, 0.22, 0.17], [0.8, 0.18, 0.13, 0.23]];
    fr.forEach(([a, b, c, e], i) => { g.fillStyle = d2; g.fillRect(x + w * a, y + h * b, w * c, h * e); g.fillStyle = [rgb([236, 240, 246]), rgb([214, 96, 78], 0.9), rgb([120, 156, 176], 0.9), rgb([232, 226, 220])][i]; g.fillRect(x + w * a + 5, y + h * b + 5, w * c - 10, h * e - 10); });
    person(g, x + w * 0.68, y + h * 1.24, 276, rgb(glow, 0.24), -1, rgb([226, 220, 212], 0.7)); g.fillStyle = d3; g.fillRect(x + w * 0.3, y + h * 0.66, w * 0.62, h * 0.34); g.fillStyle = rgb(glow, 0.94); g.fillRect(x + w * 0.28, y + h * 0.64, w * 0.66, 8);
    person(g, x + w * 0.17, y + h * 1.26, 268, rgb([120, 58, 50], 0.72), 1);
    g.fillStyle = rgb([70, 110, 86], 0.8); for (let m = 0; m < 26; m++) { g.beginPath(); g.ellipse(x + w * 0.42 + (r() - 0.5) * 44, y + h * 0.58 + (r() - 0.5) * 44, 12, 4.4, r() * 3, 0, 7); g.fill(); } g.fillStyle = d3; g.fillRect(x + w * 0.42 - 13, y + h * 0.64 - 24, 26, 24);
  }
  for (let k = 0, n = kind === 'door' ? 0 : Math.round(w / 130); k < n; k++) { const lx = x + (w * (k + 0.5)) / n; g.fillStyle = d3; g.fillRect(lx - 1, y, 2, h * 0.11); g.beginPath(); g.moveTo(lx - 6, y + h * 0.11); g.lineTo(lx + 6, y + h * 0.11); g.lineTo(lx + 20, y + h * 0.155); g.lineTo(lx - 20, y + h * 0.155); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.ellipse(lx, y + h * 0.158, 15, 4.5, 0, 0, 7); g.fill(); soft(g, lx, y + h * 0.18, h * 0.3, '255,248,240', 0.5); }
  g.restore();
}

const SIGN = { x: 52, y: 548, w: 536, h: 78 };                 // the board every shop name sits on
function signText(g, word, x0, lit, glow, col) {
  g.save(); g.textAlign = 'center'; g.textBaseline = 'middle';
  let px = 60; const face = (p) => `750 ${p}px Bricolage, "Arial Narrow", Arial, sans-serif`;
  g.font = face(px); const wide = g.measureText(word).width, max = SIGN.w - 56; if (wide > max) px = Math.max(20, (px * max) / wide);
  g.font = face(px); const cx = x0 + SIGN.x + SIGN.w / 2, cy = SIGN.y + SIGN.h / 2 + px * 0.04;
  if (lit) { g.shadowColor = rgb(glow); g.shadowBlur = 26; g.fillStyle = rgb(glow); g.fillText(word, cx, cy, max); g.shadowBlur = 9; g.fillStyle = '#fff'; g.fillText(word, cx, cy, max); }
  else { g.fillStyle = 'rgba(0,0,0,.5)'; g.fillText(word, cx + 2.4, cy + 3, max); g.fillStyle = col; g.fillText(word, cx, cy, max); }
  g.restore();
}

function shop(a, b, i, word) {                                 // a = what it is made of, b = the light it gives
  const s = SHOPS[i], x0 = i * U, r = rng(91 + i * 137), g = a;
  (s.kind === 'barber' || s.kind === 'flower' ? boards : bricks)(g, x0, s.top, U, H - s.top, s.wall, r);
  // cornice
  ledge(g, x0, s.top - 26, U, 28, s.trim); for (let k = 0; k < 16; k++) { g.fillStyle = rgb(s.trim, 0.82); g.fillRect(x0 + 12 + k * 40.2, s.top + 2, 13, 20); g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(x0 + 25 + k * 40.2, s.top + 4, 4, 20); }
  ledge(g, x0 + 8, s.top + 26, U - 16, 10, s.trim);
  // upstairs windows
  const bw = 104, wy = s.top + 92, wh = Math.min(226, 470 - wy);
  for (let k = 0; k < s.bays; k++) {
    const cx = x0 + (U * (k + 0.5)) / s.bays + (s.bays === 3 ? (1 - k) * 22 : (0.5 - k) * 60), x = cx - bw / 2;
    g.fillStyle = 'rgba(0,0,0,.34)'; g.fillRect(x - 8, wy - 4, bw + 24, wh + 16);
    ledge(g, x - 15, wy - 22, bw + 30, 17, s.trim); g.fillStyle = rgb(s.trim, 0.95); g.fillRect(x - 9, wy - 6, bw + 18, wh + 8);
    const q = g.createLinearGradient(0, wy, bw * 0.4, wy + wh); q.addColorStop(0, 'rgb(120,138,166)'); q.addColorStop(0.45, 'rgb(58,68,88)'); q.addColorStop(1, 'rgb(34,40,54)'); g.fillStyle = q; g.fillRect(x, wy, bw, wh);
    g.fillStyle = 'rgba(214,210,204,.34)'; g.beginPath(); g.moveTo(x, wy); g.lineTo(x + 27, wy); g.quadraticCurveTo(x + 22, wy + wh * 0.6, x + 7, wy + wh); g.lineTo(x, wy + wh); g.moveTo(x + bw, wy); g.lineTo(x + bw - 27, wy); g.quadraticCurveTo(x + bw - 22, wy + wh * 0.6, x + bw - 7, wy + wh); g.lineTo(x + bw, wy + wh); g.fill();
    g.fillStyle = rgb(s.trim, 0.9); g.fillRect(x, wy + wh / 2 - 4, bw, 8); g.fillRect(cx - 2.4, wy, 4.8, wh); ledge(g, x - 15, wy + wh + 2, bw + 30, 11, s.trim);
    if ((i * 3 + k) % 4 === 1) { const l = b.createLinearGradient(0, wy, 0, wy + wh); l.addColorStop(0, rgb([214, 176, 148], 0.5)); l.addColorStop(1, rgb([214, 176, 148], 0.22)); b.fillStyle = l; for (const [px, py] of [[0, 0], [1, 0], [0, 1], [1, 1]]) b.fillRect(x + px * (bw / 2 + 2.4), wy + py * (wh / 2 + 4), bw / 2 - 2.4, wh / 2 - 4); }
  }
  // the shopfront
  const F0 = 524; ledge(g, x0 + 14, F0 - 14, U - 28, 18, s.front.map((v) => v * 1.25 + 14)); g.fillStyle = rgb(s.front); g.fillRect(x0 + 22, F0 + 4, U - 44, H - F0 - 4);
  g.fillStyle = rgb(s.front, 0.62); g.fillRect(x0 + SIGN.x - 6, SIGN.y - 6, SIGN.w + 12, SIGN.h + 12); g.fillStyle = rgb(s.front, 0.92); g.fillRect(x0 + SIGN.x, SIGN.y, SIGN.w, SIGN.h);
  for (const px of [24, U - 62]) { g.fillStyle = rgb(s.front, 1.3); g.fillRect(x0 + px, F0 + 6, 38, H - F0 - 6); g.fillStyle = rgb(s.front, 0.74); g.fillRect(x0 + px + 7, F0 + 130, 24, H - F0 - 190); g.fillRect(x0 + px, H - 44, 38, 6); g.fillStyle = 'rgba(0,0,0,.3)'; g.fillRect(x0 + px + 38, F0 + 6, 4, H - F0 - 6); }
  const wY = 652, wB = 912, dw = 132, winW = U - 124 - dw - 18, wx = x0 + (s.flip ? 62 + dw + 18 : 62), dx = x0 + (s.flip ? 62 : U - 62 - dw);
  const glass = (x, y, w, h) => { const q = g.createLinearGradient(x, y, x + w * 0.7, y + h); q.addColorStop(0, 'rgb(96,112,138)'); q.addColorStop(0.3, 'rgb(44,52,68)'); q.addColorStop(1, 'rgb(22,26,36)'); g.fillStyle = q; g.fillRect(x, y, w, h); };
  g.fillStyle = rgb(s.front, 1.5); g.fillRect(wx - 5, wY - 5, winW + 10, wB - wY + 10); glass(wx, wY, winW, wB - wY);
  g.fillStyle = rgb(s.front, 1.18); g.fillRect(wx, wB + 12, winW, H - wB - 24); g.fillStyle = rgb(s.front, 0.72); for (let k = 0; k < 3; k++) g.fillRect(wx + 12 + (k * winW) / 3, wB + 22, winW / 3 - 24, H - wB - 46);
  g.fillStyle = rgb(s.front, 1.7); g.fillRect(dx, wY - 5, dw, H - wY + 5); g.fillStyle = rgb(s.front, 1.2); g.fillRect(dx + 7, wY + 4, dw - 14, H - wY - 4); glass(dx + 20, wY + 18, dw - 40, 224); g.fillStyle = rgb(s.front, 0.8); g.fillRect(dx + 20, 908, dw - 40, 66); g.fillStyle = 'rgb(200,206,214)'; g.fillRect(s.flip ? dx + dw - 17 : dx + 9, 806, 5, 50);
  room(b, s.kind, wx, wY, winW, wB - wY, s.glow, r); room(b, 'door', dx + 20, wY + 18, dw - 40, 224, s.glow.map((v) => v * 0.8), r);
  b.save(); b.globalCompositeOperation = 'destination-out'; b.fillStyle = '#000'; for (const k of [1 / 3, 2 / 3]) b.fillRect(wx + winW * k - 2.5, wY, 5, wB - wY); b.fillRect(wx, wY + 52, winW, 4); b.restore();
  g.fillStyle = rgb(s.front, 1.5); for (const k of [1 / 3, 2 / 3]) g.fillRect(wx + winW * k - 2.5, wY, 5, wB - wY); g.fillRect(wx, wY + 52, winW, 4);
  // the light it throws on its own front and step
  b.save(); b.globalCompositeOperation = 'lighter'; const gl = s.glow.join(','); soft(b, x0 + U / 2, SIGN.y + 30, 330, gl, 0.13); soft(b, wx + winW / 2, H - 40, 300, gl, 0.16);
  for (const k of [0.2, 0.5, 0.8]) { const lx = x0 + SIGN.x + SIGN.w * k; soft(b, lx, SIGN.y + 16, 88, gl, 0.3); b.fillStyle = '#fff'; b.fillRect(lx - 13, SIGN.y - 16, 26, 4); g.fillStyle = 'rgb(30,34,42)'; g.fillRect(lx - 16, SIGN.y - 25, 32, 9); g.fillRect(lx - 2, SIGN.y - 40, 4, 16); }
  // the red OPEN sign on every door
  b.font = '750 25px Bricolage, Arial, sans-serif'; b.textAlign = 'center'; b.textBaseline = 'middle'; const ox = dx + dw / 2, oy = wY + 74; b.globalCompositeOperation = 'source-over'; b.fillStyle = 'rgb(40,10,8)'; b.beginPath(); b.roundRect(ox - 41, oy - 21, 82, 42, 6); b.fill(); b.strokeStyle = 'rgb(255,86,64)'; b.lineWidth = 2.6; b.shadowColor = 'rgb(255,60,36)'; b.shadowBlur = 14; b.stroke(); b.fillStyle = 'rgb(255,150,132)'; b.fillText('OPEN', ox, oy + 1.5); b.fillText('OPEN', ox, oy + 1.5); b.restore();
  if (s.awn) awning(a, b, x0, s);
  if (s.kind === 'barber') { const px = x0 + U - 42, py = 716; g.save(); g.fillStyle = 'rgb(210,214,220)'; g.fillRect(px - 15, py - 14, 30, 14); g.fillRect(px - 15, py + 124, 30, 14); g.beginPath(); g.rect(px - 12, py, 24, 124); g.clip(); g.fillStyle = 'rgb(240,242,246)'; g.fillRect(px - 12, py, 24, 124); for (let k = -1; k < 6; k++) { for (const [o, c] of [[0, 'rgb(196,44,36)'], [15, 'rgb(44,74,140)']]) { g.fillStyle = c; g.beginPath(); g.moveTo(px - 12, py + k * 30 + o + 14); g.lineTo(px + 12, py + k * 30 + o); g.lineTo(px + 12, py + k * 30 + o + 8); g.lineTo(px - 12, py + k * 30 + o + 22); g.fill(); } } g.restore(); b.save(); b.globalAlpha = 0.5; b.drawImage(a.canvas, px - 12, py, 24, 124, px - 12, py, 24, 124); b.restore(); }
  if (s.kind === 'you' || s.kind === 'flower') for (const px of s.kind === 'you' ? [dx - 24, dx + dw + 16] : [wx + 30, wx + 120, wx + 214]) { g.fillStyle = 'rgb(74,78,86)'; g.beginPath(); g.moveTo(px - 24, H - 56); g.lineTo(px + 24, H - 56); g.lineTo(px + 18, H); g.lineTo(px - 18, H); g.fill(); for (let m = 0; m < 60; m++) { g.fillStyle = s.kind === 'flower' && m % 3 === 0 ? rgb([[226, 96, 104], [240, 226, 222], [232, 150, 164]][m % 9 / 3]) : rgb([72, 108, 80], 0.6 + r() * 0.6); g.beginPath(); g.ellipse(px + (r() - 0.5) * 56, H - 62 - r() * (s.kind === 'you' ? 74 : 34), 9, 5, r() * 3, 0, 7); g.fill(); } }
  signText(a, word, x0, false, s.glow, 'rgb(196,204,216)'); signText(b, word, x0, true, s.glow);
}
function awning(a, b, x0, s) {
  const y = 634, h = 56, n = 14, w = (U - 60) / n; for (let k = 0; k < n; k++) { const x = x0 + 30 + k * w; a.fillStyle = rgb(k % 2 ? s.stripe : s.awn); a.beginPath(); a.moveTo(x, y); a.lineTo(x + w, y); a.lineTo(x + w, y + h); a.arc(x + w / 2, y + h, w / 2, 0, Math.PI); a.fill(); }
  const q = a.createLinearGradient(0, y, 0, y + h + 20); q.addColorStop(0, 'rgba(255,255,255,.12)'); q.addColorStop(0.7, 'rgba(0,0,0,.12)'); q.addColorStop(1, 'rgba(0,0,0,.4)'); a.fillStyle = q; a.fillRect(x0 + 30, y, U - 60, h);
  b.save(); b.beginPath(); b.rect(x0 + 30, y, U - 60, h); for (let k = 0; k < n; k++) { b.moveTo(x0 + 30 + k * w + w, y + h); b.arc(x0 + 30 + k * w + w / 2, y + h, w / 2, 0, Math.PI); } b.clip(); b.clearRect(x0 + 30, y, U - 60, h + 30); const l = b.createLinearGradient(0, y, 0, y + h + 20); l.addColorStop(0, rgb(s.glow, 0.05)); l.addColorStop(1, rgb(s.awn, 0.42)); b.fillStyle = l; b.fillRect(x0 + 30, y, U - 60, h + 30); b.restore();
}

const VS = 'attribute vec2 p;varying vec2 v;void main(){v=p*.5+.5;gl_Position=vec4(p,0.,1.);}';
const FS = `precision highp float;varying vec2 v;uniform sampler2D A,B,C;uniform vec2 res;uniform float t,cam,span,gnd,day,on[5];
float h1(float n){return fract(sin(n*127.1)*43758.5453);}float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float lamp(float i){return i<.5?on[0]:i<1.5?on[1]:i<2.5?on[2]:i<3.5?on[3]:on[4];}
float near(float x){float s=x-.5,i=floor(s);return mix(lamp(mod(i,5.)),lamp(mod(i+1.,5.)),smoothstep(0.,1.,s-i));}
vec3 amb(){return mix(vec3(.15,.19,.30),vec3(.74,.77,.82),day);}
vec3 sky(vec2 w){float k=clamp(w.y/2.6,0.,1.);vec3 n=mix(vec3(.17,.255,.36),vec3(.036,.055,.094),pow(k,.55));n=mix(n,vec3(.50,.30,.27),exp(-pow(max(w.y-1.1,0.)*2.6,2.))*.62);vec3 d=mix(vec3(.975,.925,.91),vec3(.957,.965,.98),smoothstep(.2,.75,k));return mix(n,d,day);}
vec3 far(vec2 w,vec3 s){float x=w.x*.62+cam*.38+7.;float c=x*2.3,i=floor(c);float h=1.20+.30*h1(i)+.12*step(.7,h1(i+9.))*step(abs(fract(c)-.5),.12);float m=smoothstep(h+.006,h-.006,w.y);vec3 b=mix(vec3(.085,.115,.18),vec3(.80,.83,.875),day);
vec2 q=vec2(fract(c)*7.,w.y*13.);float l=step(.62,h2(floor(q)+i*7.))*step(.25,fract(q.x))*step(fract(q.x),.7)*step(.3,fract(q.y))*step(fract(q.y),.72)*step(w.y,h-.05);b+=vec3(.34,.27,.24)*l*(1.-day)*.55;return mix(s,b,m);}
vec3 shops(vec2 w){float x=mod(w.x+2.5,5.);vec2 u=vec2(x/5.,w.y*.64);vec3 s=far(w,sky(w));if(u.y>.995)return s;vec4 a=texture2D(A,u);float i=floor(x);vec3 c=mix(s,a.rgb*a.rgb*amb()*1.15,a.a);c+=texture2D(B,u).rgb*lamp(i)*mix(1.,.62,day)*a.a;return c;}
void main(){vec2 w=vec2((v.x-.5)*span+cam,(v.y-gnd)*span*res.y/res.x);vec3 c;float x=mod(w.x+2.5,5.);
if(w.y>0.){c=shops(w);}else{float d=-w.y;float wk=smoothstep(.088,.084,d),kb=smoothstep(.112,.108,d)*(1.-wk);
float g=ns(w*vec2(90.,170.))*.5+ns(w*vec2(260.,420.))*.5;vec3 base=mix(mix(vec3(.17,.18,.2),vec3(.50,.52,.56),day)*mix(.7+.6*g,.93+.14*g,day),mix(vec3(.52,.53,.55),vec3(.70,.71,.73),day)*(.9+.14*g),wk);base=mix(base,mix(vec3(.6,.61,.63),vec3(.78,.79,.81),day),kb);if(wk>.5){float j=step(.988,fract(w.x*2.2));base*=1.-.4*j;}
float pud=smoothstep(.36,.66,ns(vec2(w.x*1.3+3.,d*6.))*.65+ns(vec2(w.x*3.1,d*13.))*.35);float rp=ns(vec2(w.x*13.,d*46.-t*.55))+.5*ns(vec2(w.x*29.+t*.3,d*90.+t*.4))-.75;
vec3 r=vec3(0.);float sp=mix(.42,.08,pud)*(.12+d);float tw=0.;for(int k=0;k<9;k++){float f=float(k)/8.;float gk=1.-abs(f*2.-1.)*.7;float jx=rp*(.012+d*mix(.07,.035,pud))+(h2(w*913.+f)-.5)*mix(.03,.004,pud);vec2 q=vec2(w.x+jx,d*1.12+.02+(f-.35)*sp*1.7);r+=shops(vec2(q.x,max(q.y,.004)))*gk;tw+=gk;}r/=tw;
float fr=mix(.30,.62,pud)*mix(1.,.55,day);fr=mix(fr,.13,wk);fr=mix(fr,.06,kb);c=base*base*amb()*1.5+r*fr;c+=base*texture2D(C,vec2(x/5.,.12)).rgb*near(x)*.9*exp(-d*5.)*mix(1.,.3,day);c*=1.-.5*exp(-d*70.);}
vec2 cu=vec2(x/5.,max(w.y,-w.y*.8)*.64);if(cu.y<1.)c+=texture2D(C,cu).rgb*near(x)*mix(.40,.07,day)*(w.y>0.?1.:.5);
c=mix(c,1.-exp(-c*1.55),.55*(1.-day));vec2 z=v-.5;c*=1.-dot(z,z)*mix(.35,.0,day);c=pow(max(c,0.),vec3(mix(.86,1.,day)));c+=(h2(gl_FragCoord.xy+17.)-.5)*.014;gl_FragColor=vec4(c,1.);}`;

export function mount(cv, o = {}) {
  const gl = cv.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'low-power', preserveDrawingBuffer: !!o.keep }); if (!gl) throw new Error('no WebGL');
  const mk = () => { const c = document.createElement('canvas'); c.width = U * N; c.height = H; return c; }, ca = mk(), cb = mk(), a = ca.getContext('2d'), b = cb.getContext('2d'), cc = document.createElement('canvas'); cc.width = 320; cc.height = 100;
  let word = o.name || 'Your name here', day = o.day ? 1 : 0, dead = false;
  for (let i = 0; i < N; i++) { a.save(); a.beginPath(); a.rect(i * U, 0, U, H); a.clip(); b.save(); b.beginPath(); b.rect(i * U, 0, U, H); b.clip(); shop(a, b, i, i === YOU ? word : SHOPS[i].word); a.restore(); b.restore(); }
  const hold = (c) => { const k = document.createElement('canvas'); k.width = SIGN.w + 90; k.height = SIGN.h + 90; return k; }, ba = hold(), bb = hold(), sx = YOU * U + SIGN.x - 45, sy = SIGN.y - 45;   // the bare board, to repaint your name on
  { const p = document.createElement('canvas'); p.width = U; p.height = H; const q = document.createElement('canvas'); q.width = U; q.height = H; const pa = p.getContext('2d'), pb = q.getContext('2d'); pa.translate(-YOU * U, 0); pb.translate(-YOU * U, 0); shop(pa, pb, YOU, ''); ba.getContext('2d').drawImage(p, SIGN.x - 45, SIGN.y - 45, ba.width, ba.height, 0, 0, ba.width, ba.height); bb.getContext('2d').drawImage(q, SIGN.x - 45, SIGN.y - 45, ba.width, ba.height, 0, 0, ba.width, ba.height); }
  const sh = (ty, src) => { const s = gl.createShader(ty); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) || 'shader'); return s; };
  const P = gl.createProgram(); gl.attachShader(P, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(P, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(P); if (!gl.getProgramParameter(P, gl.LINK_STATUS)) throw new Error('link'); gl.useProgram(P);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const loc = gl.getAttribLocation(P, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const u = {}; for (const k of ['A', 'B', 'C', 'res', 't', 'cam', 'span', 'gnd', 'day', 'on']) u[k] = gl.getUniformLocation(P, k);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); [0, 1, 2].forEach((k) => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + k); gl.bindTexture(gl.TEXTURE_2D, x); for (const [p, val] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, p, val); });
  const up = (k, c) => { gl.activeTexture(gl.TEXTURE0 + k); gl.texImage2D(gl.TEXTURE_2D, 0, k ? gl.RGB : gl.RGBA, k ? gl.RGB : gl.RGBA, gl.UNSIGNED_BYTE, c); };
  const bloom = () => { const g = cc.getContext('2d'); g.globalAlpha = 1; g.fillStyle = '#000'; g.fillRect(0, 0, 320, 100); g.imageSmoothingQuality = 'high'; g.drawImage(cb, 0, 0, 320, 100); const s = document.createElement('canvas'); s.width = 40; s.height = 13; const q = s.getContext('2d'); q.imageSmoothingQuality = 'high'; for (let k = 0; k < 2; k++) { q.drawImage(cc, 0, 0, 40, 13); g.globalAlpha = k ? 0.5 : 0.8; g.drawImage(s, 0, 0, 320, 100); g.globalAlpha = 1; } };
  const black = (c) => { const g = c.getContext('2d'); g.globalCompositeOperation = 'destination-over'; g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.globalCompositeOperation = 'source-over'; }; black(cb); black(bb);
  const push = () => { bloom(); up(0, ca); up(1, cb); up(2, cc); }; push();

  const on = new Float32Array(N), goal = new Float32Array(N).fill(1), lit = new Float32Array(N).fill(-9); let cam = 0, camV = 0, zoom = 1, last = 0, tt = 0, raf = 0, seen = true, film = !o.still && !o.played, filmT = 0, W = 0, Hh = 0;
  if (!film) on.fill(1);
  const start = [1.75, 1.25, 0.12, 1.5, 2.15];            // yours first, in the first blink; then the neighbours
  const ease = (k) => { k = Math.max(0, Math.min(1, k)); return k * k * (3 - 2 * k); };
  const flick = (s) => (s < 0 ? 0 : s < 0.07 ? 0.7 : s < 0.2 ? 0.06 : s < 0.27 ? 0.9 : s < 0.46 ? 0.16 : Math.min(1, 0.5 + (s - 0.46) * 1.3));   // a tube catching
  let base = 2, gnd = 0.15;
  function lay() {                                              // the street fills what the words leave free: o.top() = where the text ends, px
    const w = cv.clientWidth, h = cv.clientHeight, top = (o.top ? o.top() : h * 0.4) + 22, tall = 1.5; base = w < 700 ? 1.5 : Math.max(2.6, w / 330);
    if (h - top - (tall * w) / base < h * 0.12) base = (tall * w) / Math.max(120, h * 0.88 - top); gnd = Math.max(0.1, Math.min(0.3, (h - top - (tall * w) / base) / h));
  }
  function size() { lay();  const r = cv.getBoundingClientRect(), k = Math.min(window.devicePixelRatio || 1, r.width < 700 ? 2 : 1.5); W = Math.max(2, Math.round(r.width * k)); Hh = Math.max(2, Math.round(r.height * k)); if (cv.width !== W || cv.height !== Hh) { cv.width = W; cv.height = Hh; } }
  function frame(now) {
    raf = 0; if (dead) return; const dt = Math.min(0.05, last ? (now - last) / 1000 : 0.016); last = now; tt += dt;
    if (film) { filmT += dt; for (let i = 0; i < N; i++) on[i] = flick(filmT - start[i]) * goal[i]; zoom = 0.74 + 0.26 * ease((filmT - 0.6) / 3); if (filmT > 3.8) { film = false; zoom = 1; if (o.onState) o.onState('open'); } }
    else for (let i = 0; i < N; i++) { const s = tt - lit[i]; if (goal[i] && s < 1.1) on[i] = flick(s); else on[i] += (goal[i] - on[i]) * Math.min(1, dt * 9); }
    if (!drag) { cam += camV * dt; camV *= Math.pow(0.02, dt); }
    draw(); if (seen && !document.hidden && !o.still) raf = requestAnimationFrame(frame); else last = 0;
  }
  function draw() {
    gl.viewport(0, 0, W, Hh); gl.uniform1i(u.A, 0); gl.uniform1i(u.B, 1); gl.uniform1i(u.C, 2); gl.uniform2f(u.res, W, Hh); gl.uniform1f(u.t, tt % 1000); gl.uniform1f(u.cam, cam); gl.uniform1f(u.span, base * zoom); gl.uniform1f(u.gnd, gnd - ((1.5 * cv.clientWidth) / base) * (1 / zoom - 1) / cv.clientHeight);   // the camera pulls back with the roof line held still, so no roof ever crosses the words
    gl.uniform1f(u.day, day); gl.uniform1fv(u.on, on); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  const wake = () => { if (dead) return; if (o.still) { for (let i = 0; i < N; i++) on[i] = goal[i]; draw(); } else if (!raf) raf = requestAnimationFrame(frame); };
  let drag = false, px = 0, moved = 0;
  const spanNow = () => base * zoom;
  cv.addEventListener('pointerdown', (e) => { drag = true; px = e.clientX; moved = 0; camV = 0; });
  const mv = (e) => { if (!drag) return; const dx = e.clientX - px; px = e.clientX; moved += Math.abs(dx); const k = (-dx / cv.clientWidth) * spanNow(); cam += k; camV = Math.max(-2.5, Math.min(2.5, k * 40)); if (o.still) wake(); };
  const end = (e) => { if (!drag) return; drag = false; if (e.type === 'pointerup' && moved < 6 && !film) { const r = cv.getBoundingClientRect(), x = ((e.clientX - r.left) / r.width - 0.5) * spanNow() + cam, i = ((Math.floor(x + 2.5) % 5) + 5) % 5; goal[i] = goal[i] > 0.5 ? 0 : 1; if (goal[i]) lit[i] = tt; if (o.onTap) o.onTap(goal[i] > 0.5); camV = 0; wake(); } if (o.still) camV = 0; };
  cv.addEventListener('pointermove', mv); cv.addEventListener('pointerup', end); cv.addEventListener('pointercancel', end); cv.addEventListener('pointerleave', end);
  const io = new IntersectionObserver((es) => { seen = es[es.length - 1].isIntersecting; if (seen) wake(); }); io.observe(cv);
  const vis = () => { if (!document.hidden && seen) wake(); }; document.addEventListener('visibilitychange', vis);
  const ro = new ResizeObserver(() => { size(); draw(); }); ro.observe(cv); size(); wake();
  return {
    name(v, relight) { word = String(v || '').trim() || 'Your name here'; a.drawImage(ba, sx, sy); b.drawImage(bb, sx, sy); const s = SHOPS[YOU]; signText(a, word, YOU * U, false, s.glow, 'rgb(196,204,216)'); signText(b, word, YOU * U, true, s.glow); push(); goal[YOU] = 1; if (relight && !o.still) { on[YOU] = 0; lit[YOU] = tt + 0.12; } if (!drag) { camV = 0; const d = ((cam + 2.5) % 5 + 5) % 5 - 2.5; cam = d; if (Math.abs(d) > 0.02) camV = -d * 3.9; } wake(); },
    fit() { size(); draw(); },
    day(v) { day = v ? 1 : 0; wake(); if (!raf) draw(); }, lights(v) { goal.fill(v ? 1 : 0); wake(); }, state: () => ({ film, roof: cv.clientHeight * (1 - gnd) - 1.51 * cv.clientWidth / base, on: [...on], cam, zoom, day }), destroy() { dead = true; cancelAnimationFrame(raf); io.disconnect(); ro.disconnect(); document.removeEventListener('visibilitychange', vis); },
  };
}
