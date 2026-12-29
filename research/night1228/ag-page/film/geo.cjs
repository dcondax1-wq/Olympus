// writes the house and the shingles of agency-roof.js as plain numbers, so the renderer builds exactly the same house
const fs = require('fs'), R = require('path').join(__dirname, '../../../../tools/web_public/renaissance/agency-roof.js');
const src = fs.readFileSync(R, 'utf8'), head = src.slice(0, src.indexOf('export function mount')).replace(/export const/g, 'const').replace(/^import .*$/gm, '');
const fn = new Function(head + '; return { house: house(), I: pieces(), k: { PW, EX, W, L, A, T, LEN, RY, RZ, BASE, COURSE, COURSES } };'), { house: h, I, k } = fn();
const D = h.data, quads = []; for (let i = 0; i < D.length; i += 54) { const v = (j) => Array.from(D.slice(i + j * 9, i + j * 9 + 3)), uv = (j) => Array.from(D.slice(i + j * 9 + 6, i + j * 9 + 8)); quads.push({ m: D[i + 8], cap: i / 9 >= h.n ? 1 : 0, p: [v(0), v(1), v(2), v(5)], uv: [uv(0), uv(1), uv(2), uv(5)] }); }
fs.writeFileSync('geo.json', JSON.stringify({ quads, I: Array.from(I), k })); console.log(quads.length, 'quads', I.length / 6, 'shingles', JSON.stringify(k));
// what each screen sees, in the camera's own flat units
const on = (u, v, hh) => [u, v * Math.sin(k.A) + hh * Math.cos(k.A), -v * Math.cos(k.A) + hh * Math.sin(k.A)];
const views = { phone: [390, 779, [0, 290, 390, 430], 'P'], se: [375, 583, [0, 255, 375, 300], 'P'], ipad: [820, 1100, [0, 390, 820, 560], 'P'], mac: [1440, 808, [600, 60, 800, 730], 'M'], big: [1920, 1000, [780, 60, 1040, 900], 'M'], land: [844, 330, [330, 40, 480, 290], 'M'] };
for (const [n, [cw, ch, b, w]] of Object.entries(views)) { const cam = w === 'P' ? { yaw: .34, el: .16, dist: 24, top: .24 } : { yaw: .44, el: -.055, dist: 23, top: .16 };
  const D_ = cam.dist, aim = [0, k.RY * .46, k.RZ * .5], eye = [aim[0] + D_ * Math.sin(cam.yaw), aim[1] + D_ * Math.sin(cam.el), aim[2] + D_ * Math.cos(cam.yaw)], c = Math.cos(cam.yaw), s = Math.sin(cam.yaw);
  const see = (p) => { const d = p.map((x, i) => x - eye[i]), X = d[0] * c - d[2] * s, Z = -(d[0] * s + d[2] * c); return [X / Z, d[1] / Z]; };
  const E = k.W / 2 + .3, P = [on(-E, -.1, 0), on(E, -.1, 0), on(E, k.L + .3, 0), on(-E, k.L + .3, 0), [E - .3, -2.35, -.6], [-E, -2.35, -.6]].map(see), xs = P.map((p) => p[0]), ys = P.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const top = b[3] * cam.top, room = b[3] - top, K = Math.min(b[2] / (x1 - x0), room / (y1 - y0)), ox = b[0] + b[2] * .5 - K * (x0 + x1) / 2, oy = b[1] + b[3] + K * y0;
  const f = (x) => x.toFixed(3); console.log(n, 'eye', eye.map(f).join(), 'house', [x0, x1, y0, y1].map(f).join(), 'screen x', f(-ox / K), f((cw - ox) / K), 'y', f((oy - ch) / K), f(oy / K), 'px per unit', K.toFixed(0)); }
