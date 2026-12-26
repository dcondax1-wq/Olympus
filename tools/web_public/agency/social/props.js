/* THE DRAWINGS (a-social 12-26): every picture in a post is drawn here in code, three per trade. No stock photo, no AI image, nothing to license.
 * Each prop draws inside a -1..1 box (y down). `T` runs 0..1 over one clip and every motion comes back to where it started, so a clip loops.
 * c = { a: main, b: light, p: pop, d: dark, w: near white, s: soft } from the client's palette. */
const TAU = Math.PI * 2;
export const sin = (T, n = 1, o = 0) => Math.sin(TAU * (T * n + o));
const lerp = (a, b, k) => a + (b - a) * k;

function hex(c) { const n = parseInt(c.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
export function mix(a, b, k) { const x = hex(a), y = hex(b); return '#' + x.map((v, i) => Math.round(lerp(v, y[i], k)).toString(16).padStart(2, '0')).join(''); }
export function lum(c) { const [r, g, b] = hex(c).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; }
export function contrast(a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); }

const P2 = {};
const path = d => P2[d] || (P2[d] = new Path2D(d));
function rr(x, y, w, h, r) { const p = new Path2D(); p.roundRect(x, y, w, h, r); return p; }
function circ(x, y, r) { const p = new Path2D(); p.arc(x, y, r, 0, TAU); return p; }
function ell(x, y, a, b, r = 0) { const p = new Path2D(); p.ellipse(x, y, a, b, r, 0, TAU); return p; }
function poly(pts) { const p = new Path2D(); pts.forEach((q, i) => i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1])); p.closePath(); return p; }
/* a solid with light from the upper left: flat colour, a darker right side, a thin light edge */
function solid(g, p, col, sh = .16, x = .18) {
  g.fillStyle = col; g.fill(p);
  if (sh) { g.save(); g.clip(p); const l = g.createLinearGradient(-.9 + x, -.5, 1 + x, .5); l.addColorStop(0, 'rgba(255,255,255,.16)'); l.addColorStop(.42, 'rgba(255,255,255,0)'); l.addColorStop(.43, 'rgba(0,0,0,' + sh * .45 + ')'); l.addColorStop(1, 'rgba(0,0,0,' + sh + ')'); g.fillStyle = l; g.fillRect(-2, -2, 4, 4); g.restore(); }
}
function flat(g, p, col) { g.fillStyle = col; g.fill(p); }
function line(g, d, col, w, cap = 'round') { g.strokeStyle = col; g.lineWidth = w; g.lineCap = cap; g.lineJoin = 'round'; g.stroke(typeof d === 'string' ? path(d) : d); }
function at(g, x, y, r, s, f) { g.save(); g.translate(x, y); if (r) g.rotate(r); if (s !== 1) g.scale(s, s); f(); g.restore(); }
function ground(g, x, y, w, col = 'rgba(0,0,0,.16)') { flat(g, ell(x, y, w, w * .11), col); }
function steam(g, x, y, T, col, n = 3, h = .62) {
  for (let i = 0; i < n; i++) {
    const p = new Path2D(), ox = x + (i - (n - 1) / 2) * .2; g.save(); g.globalAlpha *= .8;
    for (let k = 0; k <= 24; k++) { const f = k / 24, yy = y - f * h, xx = ox + Math.sin(TAU * (f * 1.2 - T * 2 + i * .3)) * .07 * (.3 + f); k ? p.lineTo(xx, yy) : p.moveTo(xx, yy); }
    line(g, p, col, .045); g.restore();
  }
}
function star4(x, y, r) { const p = new Path2D(); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2 - Math.PI / 2; const nx = x + Math.cos(a + Math.PI / 2) * r, ny = y + Math.sin(a + Math.PI / 2) * r; if (!i) p.moveTo(x + Math.cos(a) * r, y + Math.sin(a) * r); p.quadraticCurveTo(x + Math.cos(a + Math.PI / 4) * r * .16, y + Math.sin(a + Math.PI / 4) * r * .16, nx, ny); } p.closePath(); return p; }
function twinkle(g, x, y, r, T, col, o = 0) { const k = .55 + .45 * Math.abs(sin(T, 1, o)); flat(g, star4(x, y, r * k), col); }

/* ---------- barber ---------- */
function pole(g, T, c) {
  ground(g, 0, .97, .5);
  const tube = rr(-.3, -.62, .6, 1.24, .06);
  flat(g, tube, c.w); g.save(); g.clip(tube);
  for (let i = -4; i < 9; i++) { const y = i * .42 + (T * 3 % 1) * .84 - .84; flat(g, poly([[-.34, y + .34], [.34, y], [.34, y + .2], [-.34, y + .54]]), (i & 1) ? c.p : c.a === c.w ? c.d : mix(c.d, '#2f6fb5', .55)); }
  const l = g.createLinearGradient(-.3, 0, .3, 0); l.addColorStop(0, 'rgba(0,0,0,.28)'); l.addColorStop(.22, 'rgba(255,255,255,.35)'); l.addColorStop(.36, 'rgba(255,255,255,0)'); l.addColorStop(1, 'rgba(0,0,0,.36)'); g.fillStyle = l; g.fillRect(-.4, -1, .8, 2); g.restore();
  const met = mix(c.s, '#ffffff', .35);
  solid(g, rr(-.4, -.74, .8, .16, .05), met, .3); solid(g, rr(-.4, .58, .8, .16, .05), met, .3);
  solid(g, path('M-.32 -.74 A.32 .3 0 0 1 .32 -.74 Z'), met, .3); solid(g, circ(0, -1.06, .09), c.p, .25);
  solid(g, path('M-.3 .74 L.3 .74 L.2 .92 L-.2 .92 Z'), met, .32);
}
function scissors(g, T, c) {
  const o = .2 + .13 * Math.max(0, sin(T, 4)), met = mix(c.w, c.s, .35);
  for (const s of [-1, 1]) {
    g.save(); g.rotate(s * o); g.scale(s, 1);
    solid(g, path('M-.09 .1 L-.05 -1 Q.06 -.9 .1 .1 Z'), s > 0 ? met : mix(met, '#000000', .1), .22);
    solid(g, path('M-.08 .05 L.1 .05 L.02 .5 L-.16 .5 Z'), s > 0 ? met : mix(met, '#000000', .1), .2);
    g.lineWidth = .13; g.strokeStyle = c.p; g.beginPath(); g.ellipse(-.2, .72, .2, .27, .25, 0, TAU); g.stroke();
    g.restore();
  }
  solid(g, circ(0, .06, .075), c.d, .1); line(g, 'M-.03 .03 L.03 .09', c.w, .022);
}
function clipper(g, T, c) {
  const j = Math.sin(T * TAU * 30) * .006;
  at(g, 0, .02, .18, 1, () => {
    line(g, 'M0 .9 C0 1.2 .3 1.2 .32 1.5', c.d, .07);
    solid(g, path('M-.3 -.5 L.3 -.5 Q.36 -.1 .27 .3 L.22 .9 Q0 1.02 -.22 .9 L-.27 .3 Q-.36 -.1 -.3 -.5 Z'), c.p, .26);
    solid(g, rr(-.3, -.64, .6, .18, .03), mix(c.w, c.s, .3), .2);
    for (let i = 0; i < 11; i++) solid(g, rr(-.29 + i * .054 + j, -.82, .03, .2, .012), mix(c.w, c.s, .25), 0);
    solid(g, rr(-.09, -.2, .18, .5, .09), c.d, .1); solid(g, rr(-.07, -.18 + .06 * 0, .14, .2, .07), c.w, .12);
  });
}
/* ---------- salon ---------- */
function strands(g, T, c) {
  const hair = ['#5B2E1E', '#7A4128', '#96553A', '#6B3724', '#B06F4E', '#50281B', '#87492F'];
  for (let i = 0; i < 64; i++) {
    const f = i / 63, p = new Path2D(), x0 = -1.15 + f * 1.25, w = .07 * sin(T, 1, f * .45); p.moveTo(x0, -2.6);
    p.bezierCurveTo(x0 + .95 - f * .45, -1.5, x0 - .75 + f * .45 + w, -.5, x0 + .5 + w, .34 + f * .2);
    p.bezierCurveTo(x0 + .85 + w, .8 + f * .12, x0 + 1.5 - f * .5 + w, .9 - f * .2, x0 + 1.42 - f * .42 + w, .36 + f * .12); line(g, p, hair[(i * 5) % 7], .05);
  }
  g.save(); g.globalAlpha *= .5; for (let i = 0; i < 7; i++) { const f = .3 + i * .05, p = new Path2D(), x0 = -1.15 + f * 1.25, w = .07 * sin(T, 1, f * .45); p.moveTo(x0, -2.6); p.bezierCurveTo(x0 + .95 - f * .45, -1.5, x0 - .75 + f * .45 + w, -.5, x0 + .5 + w, .34 + f * .2); line(g, p, '#E0A98C', .014); } g.restore();
}
function dryer(g, T, c) {
  for (let i = 0; i < 4; i++) { const p = new Path2D(), y = -.62 + i * .2; for (let k = 0; k <= 20; k++) { const f = k / 20, x = -.62 - f * .75, yy = y + (y + .32) * f * .7 + Math.sin(TAU * (f * 1.1 + T * 3 + i * .2)) * .035; k ? p.lineTo(x, yy) : p.moveTo(x, yy); } line(g, p, c.w, .045); }
  solid(g, path('M.2 -.1 L.52 -.1 L.42 .92 Q.28 1.02 .12 .92 Z'), c.d, .2);
  solid(g, path('M-.55 -.62 L.2 -.78 A.46 .46 0 1 1 .2 .14 L-.55 -.02 Z'), c.p, .24);
  solid(g, rr(-.66, -.66, .14, .68, .04), c.d, .2); solid(g, circ(.27, -.32, .24), mix(c.p, '#000000', .18), .1);
  at(g, .27, -.32, T * TAU * 4, 1, () => { for (let i = 0; i < 5; i++) { g.rotate(TAU / 5); solid(g, ell(.1, 0, .09, .035), c.w, 0); } });
}
function bottle(g, T, c) {
  ground(g, 0, .96, .55); const down = Math.max(0, sin(T, 2)) * .06;
  solid(g, rr(-.06, -.72 + down, .12, .3, .02), mix(c.w, c.s, .4), .2); solid(g, path(`M-.34 -.86 L.16 -.86 Q.2 -.7 .12 -.7 L-.3 -.72 Z`), c.d, .1);
  solid(g, rr(-.18, -.5, .36, .14, .03), c.d, .2); solid(g, path('M-.18 -.36 L.18 -.36 Q.42 -.28 .42 -.05 L.42 .82 Q.42 .94 .3 .94 L-.3 .94 Q-.42 .94 -.42 .82 L-.42 -.05 Q-.42 -.28 -.18 -.36 Z'), c.p, .26);
  solid(g, rr(-.3, .12, .6, .5, .03), c.w, .08); line(g, 'M-.16 .3 H.16 M-.16 .42 H.06', c.d, .035);
  const y = -.72 + (T * 2 % 1) * .5; g.save(); g.globalAlpha *= 1 - (T * 2 % 1); flat(g, circ(-.36, y, .06), c.w); g.restore();
}
/* ---------- food ---------- */
function plate(g, T, c) {
  flat(g, circ(.05, .07, .98), 'rgba(0,0,0,.14)'); solid(g, circ(0, 0, .96), c.w, .1); g.strokeStyle = 'rgba(0,0,0,.09)'; g.lineWidth = .02; g.stroke(circ(0, 0, .7));
  const sauce = mix(c.p, '#B3301C', .4); flat(g, path('M-.5 -.1 C-.56 -.46 -.2 -.62 .08 -.52 C.42 -.6 .62 -.26 .5 .04 C.62 .36 .3 .58 .02 .5 C-.3 .62 -.62 .3 -.5 -.1 Z'), sauce);
  at(g, 0, 0, T * TAU * .5 * 0 + .06 * sin(T), 1, () => { for (let i = 0; i < 15; i++) { const r = .44 - i * .027; g.beginPath(); g.ellipse(0, 0, r, r * (.86 + .1 * Math.sin(i)), i * .7, i * .4, i * .4 + TAU * .86); g.strokeStyle = i % 2 ? '#F1CAA8' : '#E8B68B'; g.lineWidth = .05; g.lineCap = 'round'; g.stroke(); } });
  for (const [x, y, r] of [[-.2, -.18, .13], [.22, .1, .15], [-.08, .26, .11]]) solid(g, circ(x, y, r), mix(sauce, '#5a1a10', .35), .22);
  at(g, .12, -.2, .5 + .08 * sin(T), 1, () => { solid(g, path('M0 0 Q.2 -.26 .42 -.06 Q.24 .12 0 0 Z'), '#3E8E4E', .2); solid(g, path('M0 0 Q-.02 -.3 -.24 -.34 Q-.26 -.08 0 0 Z'), '#2F7A40', .16); });
}
function pot(g, T, c) {
  steam(g, 0, -.52, T, c.w, 4, .75); ground(g, 0, .9, .85); const l = Math.max(0, sin(T, 3)) * .035;
  solid(g, rr(-.98, -.08, .3, .14, .07), c.d, .1); solid(g, rr(.68, -.08, .3, .14, .07), c.d, .1);
  solid(g, path('M-.72 -.22 L.72 -.22 L.66 .72 Q.64 .88 .48 .88 L-.48 .88 Q-.64 .88 -.66 .72 Z'), c.p, .28);
  at(g, 0, -l, l * .5, 1, () => { solid(g, path('M-.78 -.22 Q-.7 -.5 0 -.52 Q.7 -.5 .78 -.22 Z'), mix(c.p, '#000000', .16), .2); solid(g, circ(0, -.58, .09), c.d, .1); });
  line(g, 'M-.5 .02 L-.46 .56', 'rgba(255,255,255,.35)', .05);
}
function tomato(g, T, c) {
  ground(g, 0, .86, .8);
  at(g, 0, 0, .05 * sin(T), 1, () => {
    solid(g, path('M0 -.5 C.3 -.72 .92 -.5 .92 .1 C.92 .62 .5 .86 0 .84 C-.5 .86 -.92 .62 -.92 .1 C-.92 -.5 -.3 -.72 0 -.5 Z'), '#D93A25', .24); flat(g, ell(-.5, -.1, .1, .22, .5), 'rgba(255,255,255,.35)');
    for (let i = 0; i < 5; i++) at(g, 0, -.46, i * TAU / 5 + .3, 1, () => solid(g, path('M-.07 0 Q0 -.5 .07 0 Q0 .1 -.07 0 Z'), '#2F7A40', .16)); line(g, 'M0 -.48 Q.02 -.74 .16 -.82', '#2F7A40', .08);
  });
}
/* ---------- plumbing + hvac ---------- */
function faucet(g, T, c) {
  const met = '#C9D5DF'; solid(g, rr(-.86, .28, .56, .24, .05), met, .24); solid(g, rr(-.74, -.3, .34, .62, .06), met, .24);
  g.lineCap = 'butt'; g.lineWidth = .3; g.strokeStyle = met; g.stroke(path('M-.57 -.2 C-.57 -.82 .5 -.92 .5 -.12')); g.lineWidth = .05; g.strokeStyle = 'rgba(255,255,255,.75)'; g.stroke(path('M-.6 -.28 C-.58 -.82 .36 -.9 .46 -.36')); g.lineWidth = .07; g.strokeStyle = 'rgba(0,0,0,.13)'; g.stroke(path('M-.47 -.2 C-.45 -.66 .4 -.72 .39 -.12'));
  solid(g, rr(.32, -.16, .36, .13, .03), mix(met, '#000000', .12), .2);
  at(g, -.57, -.36, -.1 * Math.max(0, sin(T)), 1, () => { solid(g, rr(-.09, -.3, .18, .2, .04), c.p, .2); solid(g, rr(-.38, -.44, .76, .18, .09), c.p, .22); });
  const k = T * 3 % 1, y = k < .35 ? 0 : (k - .35) / .65, s = Math.min(1, k / .35); at(g, .5, -.02 + y * y * 1.05, 0, s, () => { solid(g, path('M0 -.12 C.1 .04 .13 .1 .13 .17 A.13 .13 0 0 1 -.13 .17 C-.13 .1 -.1 .04 0 -.12 Z'), mix(c.s, '#3aa0e6', .6), .16); });
  g.save(); g.globalAlpha *= k < .2 ? 1 - k * 5 : 0; g.strokeStyle = c.w; g.lineWidth = .03; g.stroke(ell(.5, 1.12, .12 + k * 1.4, .03 + k * .3)); g.restore();
}
function thermostat(g, T, c) {
  flat(g, circ(.05, .08, .9), 'rgba(0,0,0,.16)'); solid(g, circ(0, 0, .9), c.w, .14); solid(g, circ(0, 0, .7), c.d, .16);
  const a0 = Math.PI * .75, k = .5 + .22 * sin(T); g.lineCap = 'round'; g.lineWidth = .08; g.strokeStyle = 'rgba(255,255,255,.16)'; g.beginPath(); g.arc(0, 0, .54, a0, a0 + Math.PI * 1.5); g.stroke(); g.strokeStyle = c.p; g.beginPath(); g.arc(0, 0, .54, a0, a0 + Math.PI * 1.5 * k); g.stroke();
  const a = a0 + Math.PI * 1.5 * k; flat(g, circ(Math.cos(a) * .54, Math.sin(a) * .54, .075), c.w);
  g.fillStyle = c.w; g.font = '800 .5px Manrope, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.save(); g.scale(.01, .01); g.font = '800 52px Manrope, sans-serif'; g.fillText(String(Math.round(62 + k * 16)), 0, 2); g.restore();
  for (let i = 0; i < 40; i++) at(g, 0, 0, i * TAU / 40, 1, () => line(g, 'M0 -.84 V-.78', 'rgba(0,0,0,.22)', .012));
}
function fan(g, T, c) {
  flat(g, rr(-.82, -.8, 1.76, 1.76, .16), 'rgba(0,0,0,.15)'); solid(g, rr(-.88, -.88, 1.76, 1.76, .16), '#EEF3F7', .16); flat(g, circ(0, 0, .74), c.d);
  at(g, 0, 0, T * TAU * 5, 1, () => { for (let i = 0; i < 5; i++) { g.rotate(TAU / 5); solid(g, path('M0 -.06 C.16 -.3 .1 -.62 -.06 -.7 C-.34 -.66 -.42 -.44 -.3 -.3 C-.2 -.2 -.1 -.12 0 -.06 Z'), '#B9CCDB', .12); } });
  solid(g, circ(0, 0, .15), c.p, .2); g.strokeStyle = '#EEF3F7'; g.lineWidth = .02; for (const r of [.3, .45, .6, .74]) g.stroke(circ(0, 0, r)); for (const [x, y] of [[-.76, -.76], [.76, -.76], [-.76, .76], [.76, .76]]) flat(g, circ(x, y, .035), 'rgba(0,0,0,.3)');
}
/* ---------- outside ---------- */
function sprig(g, T, c) {
  at(g, 0, 1, .035 * sin(T), 1, () => {
    line(g, 'M0 .2 C-.04 -.6 .06 -1.2 .02 -1.8', mix(c.p, c.d, .5), .05);
    for (let i = 0; i < 9; i++) { const s = i % 2 ? 1 : -1, y = -.2 - i * .19, z = 1 - i * .045; at(g, 0, y, s * (.95 - i * .05) + .05 * sin(T, 1, i * .09), z, () => { solid(g, path('M0 0 C.26 -.16 .28 -.52 0 -.78 C-.28 -.52 -.26 -.16 0 0 Z'), i % 3 ? c.p : mix(c.p, c.w, .25), .22); line(g, 'M0 -.04 V-.64', 'rgba(255,255,255,.35)', .016); }); }
  });
}
function hills(g, T, c) {
  solid(g, circ(.35, -.42 + .03 * sin(T), .34), mix(c.w, '#FF9C6B', .55), .06);
  const hill = path('M-1.6 .1 C-.8 -.42 .1 -.32 1.8 .22 L1.8 1.9 L-1.6 1.9 Z'); flat(g, hill, c.p); g.save(); g.clip(hill);
  for (let i = -5; i < 9; i++) flat(g, path(`M${i * .16 - .05} -.6 L${i * .16 + .03} -.6 L${i * .62 + .3} 2 L${i * .62 - .01} 2 Z`), i % 2 ? mix(c.p, c.d, .24) : mix(c.p, c.w, .16)); g.restore();
  const x = -.52 + .3 * sin(T, 1, -.25) * 0 + .16 * sin(T); at(g, x, .16, -.05, .62, () => { line(g, 'M.42 -.02 L.98 -.62', c.d, .06); solid(g, path('M-.52 -.2 Q-.4 -.42 0 -.4 L.34 -.36 Q.52 -.3 .52 0 L-.52 0 Z'), '#D8392B', .24); solid(g, rr(-.2, -.54, .34, .18, .04), c.d, .1); for (const X of [-.36, .36]) { solid(g, circ(X, .06, .17), c.d, .1); flat(g, circ(X, .06, .07), c.w); } });
}
function can(g, T, c) {
  const r = -.32 - .1 * Math.max(0, sin(T)); ground(g, .1, .98, .6);
  at(g, .1, .1, r, 1, () => { g.lineWidth = .1; g.strokeStyle = mix(c.p, c.d, .35); g.stroke(path('M.4 -.2 C.98 -.3 .98 .5 .44 .46')); solid(g, path('M-.4 .2 L-.98 -.38 L-.86 -.46 L-.34 -.08 Z'), mix(c.p, c.d, .2), .16); at(g, -.94, -.44, -.8, 1, () => solid(g, path('M-.14 0 L.14 0 L.22 -.12 L-.22 -.12 Z'), c.d, .1)); solid(g, path('M-.4 -.32 L.46 -.32 L.52 .6 L-.46 .6 Z'), c.p, .24); solid(g, ell(.03, -.32, .43, .1), mix(c.p, '#000000', .3), 0); });
  for (let i = 0; i < 9; i++) { const k = (T * 3 + i * .137) % 1; g.save(); g.globalAlpha *= 1 - k; flat(g, circ(-.96 - (i % 3) * .1 - k * .16, -.02 + k * .95, .026), mix(c.s, '#3aa0e6', .5)); g.restore(); }
}
function house(g, T, c) {
  ground(g, 0, .82, 1.05); solid(g, rr(-.72, -.08, 1.44, .9, .01), c.w, .12); const roof = poly([[-1.02, 0], [0, -.92], [1.02, 0]]);
  solid(g, rr(.4, -.86, .22, .5, .01), mix(c.p, '#000000', .3), .2); flat(g, roof, mix(c.p, '#000000', .25)); g.save(); g.clip(roof);
  for (let r = 0; r < 8; r++) for (let i = -6; i < 7; i++) { const y = -.98 + r * .135; solid(g, rr(i * .18 + (r % 2) * .09, y, .17, .16, [0, 0, .05, .05]), (i * 7 + r * 3) % 5 ? c.p : mix(c.p, c.w, .16), .1); } g.restore();
  line(g, 'M-1.04 .02 L0 -.93 L1.04 .02', mix(c.d, '#ffffff', .08), .07, 'butt'); solid(g, rr(-.14, .3, .28, .52, .02), c.d, .1); flat(g, circ(.08, .56, .02), c.w);
  for (const x of [-.54, .28]) { solid(g, rr(x, .16, .26, .28, .01), mix(c.s, '#FFD9B8', .5 + .3 * Math.abs(sin(T, .5))), .1); line(g, `M${x + .13} .16 V.44 M${x} .3 H${x + .26}`, c.w, .024); }
}
function hammer(g, T, c) {
  const k = (T * 3) % 1, a = k < .2 ? lerp(.62, 0, (k / .2) ** 2) : k < .34 ? 0 : lerp(0, .62, 1 - (1 - (k - .34) / .66) ** 2), hit = k > .19 && k < .36 ? .035 : 0;
  solid(g, rr(-1.1, .56, 2.2, .3, .02), '#A8704F', .16); line(g, 'M-1 .65 H1 M-.8 .74 H.5 M0 .8 H.9', 'rgba(60,25,10,.22)', .014); solid(g, rr(-.565, .36 + hit, .07, .22, .01), c.d, 0); solid(g, rr(-.62, .33 + hit, .18, .05, .01), c.d, 0);
  if (hit) for (const r of [-1, -.5, .5, 1]) at(g, -.53, .3, r, 1, () => line(g, 'M0 -.42 V-.56', c.p, .04));
  g.save(); g.translate(.84, .02 + hit); g.rotate(a); solid(g, rr(-1.3, -.085, 1.5, .17, .07), c.p, .2); solid(g, rr(-.36, -.095, .56, .19, .08), mix(c.p, '#000000', .35), .16); solid(g, path('M-1.56 .3 L-1.56 .16 L-1.47 .06 L-1.47 -.14 Q-1.5 -.4 -1.7 -.56 Q-1.34 -.56 -1.2 -.2 L-1.2 .06 L-1.17 .16 L-1.17 .3 Z'), '#8C9AA8', .3); g.restore();
}
function shingles(g, T, c) {
  for (let r = 9; r >= 0; r--) for (let i = -5; i < 6; i++) { const x = i * .42 + (r % 2) * .21, y = -1.3 + r * .27, lift = (r === 4 && i === 0) ? .16 * Math.max(0, sin(T)) : 0; at(g, x, y, lift, 1, () => { flat(g, rr(-.2, .02, .4, .45, [0, 0, .08, .08]), 'rgba(0,0,0,.2)'); solid(g, rr(-.2, -.02, .395, .42, [0, 0, .08, .08]), r === 4 && i === 0 ? c.w : (i * 5 + r * 3 + 20) % 4 ? c.p : mix(c.p, c.d, .22), .12); }); }
}
/* ---------- auto ---------- */
function wheel(g, T, c) {
  ground(g, 0, 1, .8); solid(g, circ(0, 0, .98), mix(c.d, '#000000', .35), .3); at(g, 0, 0, T * TAU, 1, () => { for (let i = 0; i < 44; i++) at(g, 0, 0, i * TAU / 44, 1, () => flat(g, rr(-.022, -1, .044, .09, .01), 'rgba(255,255,255,.12)')); });
  g.strokeStyle = 'rgba(255,255,255,.1)'; g.lineWidth = .015; g.stroke(circ(0, 0, .8)); solid(g, circ(0, 0, .68), mix(c.w, c.s, .3), .16); solid(g, circ(0, 0, .58), c.d, .1); solid(g, circ(0, 0, .46), mix(c.s, c.d, .35), .2); solid(g, path('M.24 -.4 A.46 .46 0 0 1 .46 .08 L.3 .05 A.3 .3 0 0 0 .16 -.26 Z'), c.p, .1);
  at(g, 0, 0, T * TAU, 1, () => { for (let i = 0; i < 5; i++) { g.rotate(TAU / 5); solid(g, path('M-.1 -.1 L-.06 -.62 L.06 -.62 L.1 -.1 Z'), mix(c.w, c.s, .15), .12); flat(g, circ(.06, -.14, .022), c.d); } }); solid(g, circ(0, 0, .13), c.p, .16);
}
function car(g, T, c) {
  ground(g, 0, .72, 1.1); const bob = .012 * sin(T, 4); for (const x of [-.7, .7]) solid(g, rr(x - .15, .3, .3, .42, .07), mix(c.d, '#000000', .4), .1);
  at(g, 0, bob, 0, 1, () => {
    solid(g, path('M-.62 -.18 L-.46 -.62 Q-.42 -.72 -.3 -.72 L.3 -.72 Q.42 -.72 .46 -.62 L.62 -.18 Z'), c.p, .2); solid(g, path('M-.5 -.2 L-.38 -.56 Q-.36 -.62 -.28 -.62 L.28 -.62 Q.36 -.62 .38 -.56 L.5 -.2 Z'), mix(c.d, c.s, .3), .1); flat(g, path('M-.36 -.22 L-.18 -.6 L.02 -.6 L-.16 -.22 Z'), 'rgba(255,255,255,.16)');
    solid(g, path('M-.96 .08 Q-.94 -.2 -.66 -.2 L.66 -.2 Q.94 -.2 .96 .08 L.96 .42 Q.96 .52 .86 .52 L-.86 .52 Q-.96 .52 -.96 .42 Z'), c.p, .24); solid(g, rr(-.42, .06, .84, .22, .06), c.d, .1); for (let i = 0; i < 4; i++) line(g, `M-.36 ${.1 + i * .046} H.36`, 'rgba(255,255,255,.16)', .012);
    const on = .7 + .3 * Math.abs(sin(T)); for (const x of [-.7, .7]) { g.save(); g.globalAlpha *= .25 * on; const l = g.createRadialGradient(x, .1, .02, x, .1, .6); l.addColorStop(0, '#fff'); l.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = l; g.fillRect(x - .7, -.6, 1.4, 1.4); g.restore(); solid(g, ell(x, .08, .17, .11), c.w, .06); }
    solid(g, rr(-.9, .4, 1.8, .1, .05), mix(c.w, c.s, .4), .2); for (const x of [-1.04, .9]) solid(g, rr(x, -.34, .16, .14, .05), c.p, .1);
  });
}
function gauge(g, T, c) {
  flat(g, circ(.05, .08, .94), 'rgba(0,0,0,.16)'); solid(g, circ(0, 0, .94), mix(c.w, c.s, .35), .2); solid(g, circ(0, 0, .82), c.d, .12); const a0 = Math.PI * .8, sp = Math.PI * 1.4; g.lineWidth = .07; g.lineCap = 'butt';
  g.strokeStyle = 'rgba(255,255,255,.22)'; g.beginPath(); g.arc(0, 0, .64, a0, a0 + sp * .76); g.stroke(); g.strokeStyle = c.p; g.beginPath(); g.arc(0, 0, .64, a0 + sp * .78, a0 + sp); g.stroke();
  for (let i = 0; i <= 20; i++) at(g, 0, 0, a0 + sp * i / 20 + Math.PI / 2, 1, () => line(g, i % 5 ? 'M0 -.56 V-.52' : 'M0 -.56 V-.44', c.w, i % 5 ? .014 : .026)); const k = .56 + .26 * sin(T) + .02 * sin(T, 9); at(g, 0, 0, a0 + sp * k + Math.PI / 2, 1, () => solid(g, poly([[-.045, .14], [0, -.58], [.045, .14]]), c.p, .1)); solid(g, circ(0, 0, .11), c.w, .2);
}
/* ---------- gym ---------- */
function plates(g, T, c) {
  at(g, 0, 0, .1 * sin(T), 1, () => {
    flat(g, circ(.06, .08, .98), 'rgba(0,0,0,.2)'); solid(g, circ(0, 0, .98), c.p, .2); g.strokeStyle = 'rgba(0,0,0,.18)'; g.lineWidth = .025; g.stroke(circ(0, 0, .84)); g.stroke(circ(0, 0, .5));
    for (let i = 0; i < 3; i++) at(g, 0, 0, i * TAU / 3 + .5, 1, () => { const s = new Path2D(); s.arc(0, 0, .74, -.42, .42); s.arc(0, 0, .6, .42, -.42, true); s.closePath(); flat(g, s, 'rgba(0,0,0,.62)'); }); solid(g, circ(0, 0, .3), mix(c.s, c.w, .5), .24); solid(g, circ(0, 0, .16), c.d, .1); solid(g, circ(0, 0, .11), mix(c.w, c.s, .25), .22);
    g.save(); g.scale(.01, .01); g.fillStyle = c.d; g.font = '800 17px Manrope, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('45', 0, -40); g.restore();
  });
}
function kettle(g, T, c) {
  const h = Math.max(0, sin(T)) * .16; ground(g, 0, .9, .74 - h, `rgba(0,0,0,${.22 - h * .5})`);
  at(g, 0, -h, .07 * sin(T, 1, .1), 1, () => { g.lineWidth = .19; g.strokeStyle = mix(c.s, c.d, .4); g.lineCap = 'butt'; g.stroke(path('M-.42 -.12 C-.6 -.98 .6 -.98 .42 -.12')); g.lineWidth = .035; g.strokeStyle = 'rgba(255,255,255,.35)'; g.stroke(path('M-.46 -.3 C-.52 -.86 .3 -.92 .42 -.5')); solid(g, path('M-.5 -.16 Q0 -.36 .5 -.16 Q.84 .14 .7 .56 Q.6 .88 .36 .9 L-.36 .9 Q-.6 .88 -.7 .56 Q-.84 .14 -.5 -.16 Z'), c.p, .28); solid(g, circ(0, .36, .28), c.d, .1); g.save(); g.scale(.01, .01); g.fillStyle = c.w; g.font = '800 24px Manrope, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('24', 0, 37); g.restore(); });
}
function dumbbell(g, T, c) {
  at(g, 0, -.1 * Math.max(0, sin(T)), -.42 + .06 * sin(T), 1, () => { solid(g, rr(-.5, -.08, 1, .16, .04), mix(c.w, c.s, .3), .2); for (let i = 0; i < 12; i++) line(g, `M${-.26 + i * .045} -.07 L${-.24 + i * .045} .07`, 'rgba(0,0,0,.22)', .01); for (const s of [-1, 1]) { g.save(); g.scale(s, 1); solid(g, rr(.4, -.5, .2, 1, .07), c.p, .24); solid(g, rr(.61, -.4, .17, .8, .07), mix(c.p, c.d, .2), .24); solid(g, rr(.79, -.27, .13, .54, .05), mix(c.p, c.d, .4), .2); solid(g, rr(.92, -.07, .1, .14, .03), mix(c.w, c.s, .3), .1); g.restore(); } });
}
/* ---------- dentist ---------- */
const TOOTH = 'M0 -.62 C.22 -.82 .74 -.8 .74 -.28 C.74 .1 .56 .2 .5 .56 C.46 .86 .4 .96 .28 .94 C.12 .9 .18 .36 0 .34 C-.18 .36 -.12 .9 -.28 .94 C-.4 .96 -.46 .86 -.5 .56 C-.56 .2 -.74 .1 -.74 -.28 C-.74 -.8 -.22 -.82 0 -.62 Z';
function tooth(g, T, c) { ground(g, 0, 1, .5); at(g, 0, .02 * sin(T), 0, 1, () => { solid(g, path(TOOTH), '#FFFFFF', .12); g.save(); g.clip(path(TOOTH)); const x = -1.6 + (T * 2 % 1) * 3.4; flat(g, poly([[x, -1], [x + .22, -1], [x - .3, 1], [x - .52, 1]]), 'rgba(140,215,225,.4)'); g.restore(); line(g, 'M-.5 -.42 Q-.48 -.6 -.32 -.6', 'rgba(120,200,210,.55)', .05); }); twinkle(g, .72, -.72, .28, T, c.p); twinkle(g, -.84, -.12, .17, T, c.w, .25); twinkle(g, .82, .3, .12, T, c.w, .4); }
function brush(g, T, c) {
  at(g, .05 * sin(T, 4), 0, -.5, 1.05, () => { solid(g, path('M-1 -.06 Q-1.04 -.16 -.9 -.17 L-.3 -.17 Q-.12 -.17 .1 -.1 L1.2 -.12 Q1.34 -.02 1.2 .12 L.1 .1 Q-.12 .08 -.3 .08 L-.9 .08 Q-1 .06 -1 -.06 Z'), c.p, .22); for (let i = 0; i < 8; i++) solid(g, rr(-.92 + i * .078, -.45 - (i % 2) * .03, .062, .3, .02), i > 2 && i < 5 ? c.a === '#FFFFFF' ? c.s : c.s : c.w, .1); solid(g, path('M-.9 -.46 C-.94 -.66 -.72 -.6 -.68 -.68 C-.6 -.8 -.46 -.62 -.36 -.62 C-.22 -.62 -.26 -.44 -.38 -.44 Z'), '#FFFFFF', .08); solid(g, rr(.55, -.05, .5, .09, .045), 'rgba(255,255,255,.4)', 0); }); for (let i = 0; i < 6; i++) { const k = (T * 2 + i / 6) % 1; g.save(); g.globalAlpha *= Math.sin(k * Math.PI); g.strokeStyle = c.w; g.lineWidth = .025; g.stroke(circ(-.75 + (i * .27) % .9, -.1 - k * .9, .05 + (i % 3) * .035)); g.restore(); }
}
function smile(g, T, c) { const o = .03 * sin(T), m = new Path2D(`M-.98 -.3 Q0 ${-.02 - o} .98 -.3 Q.78 ${.68 + o} 0 ${.7 + o} Q-.78 ${.68 + o} -.98 -.3 Z`); solid(g, m, '#7E1F2F', 0); g.save(); g.clip(m); flat(g, ell(0, .78, .5, .3), '#EE8088'); for (let i = -4; i < 5; i++) solid(g, rr(i * .215 - .105, -.5, .205, .62 - Math.abs(i) * .035, .07), '#FFFFFF', .05); g.restore(); line(g, m, '#E2566A', .13); twinkle(g, .46, -.06, .24, T, c.p); twinkle(g, .92, -.62, .18, T, c.p, .3); }
/* ---------- cafe ---------- */
function latte(g, T, c) {
  flat(g, circ(.08, .1, 1), 'rgba(0,0,0,.18)'); solid(g, circ(0, 0, .98), c.w, .1); solid(g, rr(.62, -.12, .62, .24, .12), c.w, .12); solid(g, circ(0, 0, .74), mix(c.w, c.s, .12), .16); solid(g, circ(0, 0, .66), '#8A4B2A', .12); flat(g, circ(0, 0, .6), '#A9683F');
  at(g, 0, .06, .05 * sin(T), 1, () => { for (let i = 0; i < 6; i++) { const s = 1 - i * .17; g.save(); g.translate(0, .32 - i * .125); g.scale(s, s); flat(g, path('M0 .2 C-.2 .1 -.52 -.06 -.44 -.28 C-.36 -.44 -.1 -.38 0 -.2 C.1 -.38 .36 -.44 .44 -.28 C.52 -.06 .2 .1 0 .2 Z'), i % 2 ? '#A9683F' : '#F8E6D6'); g.restore(); } line(g, 'M0 .5 V-.44', '#F8E6D6', .022); });
}
function cup(g, T, c) { steam(g, -.08, -.5, T, c.w, 3, .8); ground(g, -.06, .82, .95); solid(g, ell(-.06, .76, .86, .11), c.w, .14); g.lineWidth = .13; g.strokeStyle = c.p; g.stroke(path('M.5 -.24 C1 -.34 1 .34 .42 .32')); solid(g, path('M-.7 -.42 L.58 -.42 Q.56 .7 -.06 .72 Q-.68 .7 -.7 -.42 Z'), c.p, .26); solid(g, ell(-.06, -.42, .64, .11), mix(c.p, '#000000', .25), 0); flat(g, ell(-.06, -.4, .56, .08), '#5A2F1A'); line(g, 'M-.54 -.2 Q-.5 .22 -.34 .42', 'rgba(255,255,255,.35)', .05); }
function beans(g, T, c) { const Q = [[-.6, -.5, .4, .4], [.35, -.62, -.6, .38], [-.05, .02, .15, .5], [.72, .1, .9, .36], [-.74, .42, -.5, .38], [.3, .68, .5, .42]]; Q.forEach(([x, y, r, s], i) => at(g, x, y + .03 * sin(T, 1, i * .17), r + .08 * sin(T, 1, i * .13), s, () => { flat(g, ell(.1, .14, .74, 1), 'rgba(0,0,0,.16)'); solid(g, ell(0, 0, .74, 1), i % 2 ? '#6B3B22' : '#7F4A2C', .28); line(g, 'M.1 -.96 C-.3 -.4 .3 .3 -.08 .96', '#3A1E10', .1); })); }
/* ---------- bakery ---------- */
function croissant(g, T, c) {
  ground(g, 0, .66, .95); at(g, 0, .02, .04 * sin(T), 1, () => { const seg = [[-.92, .4, -1.05, .3], [.92, .4, 1.05, .3], [-.66, .02, -.72, .46], [.66, .02, .72, .46], [-.32, -.22, -.34, .58], [.32, -.22, .34, .58], [0, -.28, 0, .64]]; seg.forEach(([x, y, r, s], i) => at(g, x, y, r, s, () => { solid(g, path('M-.46 -.9 Q0 -1.06 .46 -.9 Q.72 0 .5 .9 Q0 1.12 -.5 .9 Q-.72 0 -.46 -.9 Z'), i % 2 ? '#C9733A' : '#D07F45', .3); line(g, 'M-.3 -.7 Q-.44 0 -.32 .7', 'rgba(255,235,210,.5)', .08); line(g, 'M.06 -.84 Q0 0 .08 .86 M.3 -.8 Q.36 0 .32 .8', 'rgba(110,50,20,.35)', .045); })); }); for (let i = 0; i < 7; i++) flat(g, circ(-.9 + i * .3, .74 + (i % 3) * .06, .02 + (i % 2) * .012), '#C9733A'); steam(g, 0, -.86, T, c.w, 3, .45);
}
function cake(g, T, c) {
  ground(g, 0, .92, .95); solid(g, rr(-.86, .78, 1.72, .1, .05), c.w, .14); solid(g, rr(-.7, .1, 1.4, .68, .05), c.s, .16); solid(g, rr(-.5, -.42, 1, .54, .05), c.w, .14);
  flat(g, path('M-.7 .1 H.7 V.28 Q.6 .46 .5 .28 Q.42 .2 .34 .34 Q.24 .54 .14 .32 Q.04 .2 -.06 .3 Q-.18 .48 -.28 .28 Q-.38 .18 -.48 .36 Q-.6 .5 -.7 .28 Z'), c.p); flat(g, path('M-.5 -.42 H.5 V-.28 Q.4 -.14 .32 -.28 Q.2 -.36 .1 -.18 Q0 -.06 -.1 -.26 Q-.22 -.36 -.32 -.2 Q-.42 -.12 -.5 -.28 Z'), c.p);
  for (const x of [-.26, 0, .26]) { solid(g, rr(x - .028, -.74, .056, .32, .015), x ? c.p : c.d, .1); const f = 1 + .14 * sin(T, 8, x); at(g, x, -.76, .08 * sin(T, 5, x), f, () => { flat(g, path('M0 -.2 C.08 -.08 .07 0 0 .02 C-.07 0 -.08 -.08 0 -.2 Z'), '#FF7A3C'); flat(g, path('M0 -.1 C.04 -.04 .03 0 0 .01 C-.03 0 -.04 -.04 0 -.1 Z'), '#FFE9D6'); }); }
}
function loaf(g, T, c) { ground(g, 0, .62, 1); solid(g, path('M-.98 .2 C-1 -.4 -.5 -.6 0 -.6 C.5 -.6 1 -.4 .98 .2 C.98 .5 .8 .6 .6 .6 L-.6 .6 C-.8 .6 -.98 .5 -.98 .2 Z'), '#B9652F', .3); for (let i = 0; i < 4; i++) at(g, -.52 + i * .35, -.16 + Math.abs(i - 1.5) * .04, .42, 1, () => { solid(g, path('M-.08 -.36 Q.16 0 -.02 .36 Q-.2 0 -.08 -.36 Z'), '#F0C9A6', .1); }); for (let i = 0; i < 26; i++) flat(g, circ(-.8 + ((i * 37) % 100) / 62, -.36 + ((i * 53) % 60) / 100, .012), 'rgba(255,245,230,.75)'); steam(g, 0, -.7, T, c.w, 4, .6); }
/* ---------- groomer ---------- */
function dog(g, T, c) {
  const e = .1 * Math.max(0, sin(T, 2)), fur = '#F2E4D4', ear = '#9A5B3A', bl = (T * 2 % 1) > .94 ? .12 : 1;
  for (const s of [-1, 1]) { g.save(); g.scale(s, 1); at(g, .56, -.5, -.18 - e, 1, () => solid(g, path('M-.1 -.14 C.24 -.3 .5 .1 .42 .62 C.36 .92 .06 .86 0 .56 C-.06 .3 -.2 .1 -.1 -.14 Z'), ear, .2)); g.restore(); }
  solid(g, path('M0 -.86 C.5 -.86 .7 -.5 .68 -.06 C.68 .5 .42 .84 0 .84 C-.42 .84 -.68 .5 -.68 -.06 C-.7 -.5 -.5 -.86 0 -.86 Z'), fur, .1); flat(g, path('M.06 -.85 C.5 -.85 .69 -.5 .67 -.04 C.5 .16 .16 .1 .14 -.2 C.14 -.46 .02 -.6 .06 -.85 Z'), ear);
  solid(g, ell(0, .4, .42, .34), '#FFFFFF', .06); solid(g, path('M-.14 .14 Q0 .06 .14 .14 Q.14 .28 0 .32 Q-.14 .28 -.14 .14 Z'), '#22201F', .1); flat(g, ell(-.05, .15, .04, .02), 'rgba(255,255,255,.6)');
  const tl = .28 + .07 * sin(T, 4); g.save(); g.beginPath(); g.rect(-.5, .46, 1, 1); g.clip(); solid(g, rr(-.12, .4, .24, tl + .1, .12), '#EF7A85', .12); line(g, `M0 .48 V${.4 + tl}`, 'rgba(150,40,60,.45)', .018); g.restore(); line(g, 'M0 .32 V.42 M-.22 .4 Q-.12 .54 0 .44 Q.12 .54 .22 .4', '#22201F', .03);
  for (const x of [-.3, .3]) { g.save(); g.translate(x, -.12); g.scale(1, bl); solid(g, circ(0, 0, .095), '#22201F', 0); flat(g, circ(-.03, -.035, .03), '#fff'); g.restore(); }
  at(g, 0, -.94, .05 * sin(T), 1, () => { solid(g, path('M0 0 L-.32 -.16 Q-.4 0 -.32 .16 Z'), c.p, .16); solid(g, path('M0 0 L.32 -.16 Q.4 0 .32 .16 Z'), c.p, .2); solid(g, circ(0, 0, .08), mix(c.p, '#000000', .16), .1); });
}
function paw(g, T, c) { at(g, 0, .06, -.14 + .05 * sin(T), 1, () => { solid(g, path('M0 -.02 C.26 -.02 .4 .2 .54 .4 C.68 .64 .46 .86 .22 .78 C.08 .74 -.08 .74 -.22 .78 C-.46 .86 -.68 .64 -.54 .4 C-.4 .2 -.26 -.02 0 -.02 Z'), c.p, .22); for (const [x, y, r] of [[-.68, -.02, -.4], [-.27, -.42, -.12], [.27, -.42, .12], [.68, -.02, .4]]) solid(g, ell(x, y, .19, .27, r), c.p, .2); }); for (let i = 0; i < 9; i++) { const k = (T * 1 + i * .37) % 1, r = .06 + (i % 4) * .035, x = -.9 + ((i * 41) % 100) / 54 + .05 * Math.sin(k * 9); g.save(); g.globalAlpha *= Math.min(1, Math.sin(k * Math.PI) * 1.4) * .9; flat(g, circ(x, .9 - k * 1.9, r), 'rgba(255,255,255,.35)'); g.strokeStyle = '#fff'; g.lineWidth = .018; g.stroke(circ(x, .9 - k * 1.9, r)); flat(g, circ(x - r * .35, .9 - k * 1.9 - r * .35, r * .2), '#fff'); g.restore(); } }
function tub(g, T, c) { g.save(); g.translate(0, -.12); g.scale(.62, .62); g.translate(0, -.2 + .03 * sin(T)); dog(g, T, c); g.restore(); ground(g, 0, .96, .95); for (const x of [-.6, .6]) solid(g, circ(x, .9, .09), mix(c.w, c.s, .5), .2); solid(g, path('M-.96 .16 H.96 Q.94 .9 .5 .9 H-.5 Q-.94 .9 -.96 .16 Z'), c.p, .24); for (let i = 0; i < 13; i++) solid(g, circ(-.9 + i * .15, .13 + .025 * sin(T, 1, i * .21), .12 + (i % 3) * .03), '#FFFFFF', .05); solid(g, rr(-1.04, .2, 2.08, .11, .055), mix(c.p, c.w, .2), .14); }
/* ---------- med spa ---------- */
function drop(g, T, c) { const y = .04 * sin(T); for (let i = 0; i < 3; i++) { const k = (T + i / 3) % 1; g.save(); g.globalAlpha *= (1 - k) * .7; g.strokeStyle = c.w; g.lineWidth = .02; g.stroke(ell(0, .86, .2 + k * .85, .04 + k * .15)); g.restore(); } at(g, 0, y, 0, 1, () => { const d = path('M0 -.98 C.2 -.56 .6 -.2 .6 .18 A.6 .6 0 0 1 -.6 .18 C-.6 -.2 -.2 -.56 0 -.98 Z'); solid(g, d, c.p, .14); g.save(); g.clip(d); const l = g.createRadialGradient(-.2, -.1, .02, 0, .1, .8); l.addColorStop(0, 'rgba(255,255,255,.75)'); l.addColorStop(.5, 'rgba(255,255,255,.12)'); l.addColorStop(1, 'rgba(0,0,0,.18)'); g.fillStyle = l; g.fillRect(-1, -1, 2, 2); g.restore(); line(g, 'M-.36 .22 A.38 .38 0 0 0 -.08 .56', 'rgba(255,255,255,.8)', .05); }); }
function jar(g, T, c) { ground(g, 0, .8, .95); solid(g, rr(-.72, -.04, 1.44, .82, .14), c.w, .14); solid(g, rr(-.72, .22, 1.44, .3, 0), c.p, .12); solid(g, ell(0, -.02, .7, .13), mix(c.w, '#000000', .08), 0); flat(g, path('M-.62 -.03 C-.4 -.34 -.2 -.1 .02 -.3 C.2 -.42 .42 -.1 .62 -.02 A.62 .11 0 0 1 -.62 -.03 Z'), '#FFFFFF'); at(g, .3, -.62 - .06 * sin(T), .5 + .06 * sin(T), 1, () => { solid(g, rr(-.62, -.05, 1.2, .1, .05), mix(c.p, c.d, .35), .16); solid(g, ell(-.62, 0, .2, .11), mix(c.p, c.d, .35), .16); flat(g, ell(-.62, .05, .16, .1), '#FFFFFF'); }); }
function sun(g, T, c) { at(g, 0, 0, T * TAU / 12, 1, () => { for (let i = 0; i < 12; i++) at(g, 0, 0, i * TAU / 12, 1, () => solid(g, rr(-.045, -1, .09, .26 + .05 * (i % 2 ? sin(T) : -sin(T)), .045), c.p, 0)); }); solid(g, circ(0, 0, .58), c.p, .14); g.save(); g.scale(.01, .01); g.fillStyle = c.w; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '800 24px Manrope, sans-serif'; g.fillText('SPF', 0, -18); g.font = '800 48px Manrope, sans-serif'; g.fillText('30+', 0, 18); g.restore(); }
/* ---------- law ---------- */
function paper(g, T, c) {
  at(g, 0, 0, -.07, 1, () => { flat(g, rr(-.62, -.86, 1.4, 1.86, .03), 'rgba(0,0,0,.18)'); solid(g, rr(-.7, -.94, 1.4, 1.86, .03), '#FFFFFF', .06); flat(g, rr(-.52, -.74, .56, .1, .02), c.d); for (let i = 0; i < 7; i++) flat(g, rr(-.52, -.52 + i * .13, i % 3 === 2 ? .7 : 1.04, .045, .02), 'rgba(20,35,58,.16)'); line(g, 'M-.52 .66 H.3', 'rgba(20,35,58,.4)', .015);
    const k = Math.min(1, Math.max(0, (T % 1) * 2.2 - .1)) * (T > .93 ? (1 - T) / .07 : 1), n = 60, p = new Path2D(); let X = 0, Y = 0; for (let i = 0; i <= n * k; i++) { const f = i / n; X = -.48 + f * .7; Y = .56 - Math.sin(f * 21) * .1 * (1 - f * .6) - Math.sin(f * 5) * .03; i ? p.lineTo(X, Y) : p.moveTo(X, Y); } line(g, p, c.p, .03); if (!k) { X = -.48; Y = .56; }
    at(g, X, Y, .62, 1, () => { solid(g, poly([[0, 0], [-.055, -.2], [.055, -.2]]), mix(c.w, c.s, .5), .1); solid(g, rr(-.075, -1.25, .15, 1.06, .05), c.d, .2); solid(g, rr(-.08, -.34, .16, .08, .01), c.p, .1); }); });
}
function door(g, T, c) { ground(g, 0, .98, .85); solid(g, rr(-.74, -1, 1.48, 1.98, .02), c.w, .1); flat(g, rr(-.56, -.82, 1.12, 1.8, .01), mix(c.w, '#FFE9D6', .7)); const o = .8 + .12 * sin(T), w = 1.12 * o; g.save(); g.translate(-.56, 0); g.transform(o, .06 * (1 - o) * 4, 0, 1, 0, 0); solid(g, rr(0, -.82, 1.12, 1.8, .01), c.p, .2); for (const [x, y, W, H] of [[.13, -.66, .38, .62], [.61, -.66, .38, .62], [.13, .14, .38, .66], [.61, .14, .38, .66]]) { flat(g, rr(x, y, W, H, .01), 'rgba(0,0,0,.18)'); flat(g, rr(x + .03, y + .03, W - .03, H - .03, .01), mix(c.p, '#ffffff', .07)); } solid(g, circ(.99, .05, .05), c.w, .2); g.restore(); solid(g, rr(-.9, .94, 1.8, .1, .01), mix(c.s, c.w, .3), .12); }
function folder(g, T, c) { ground(g, 0, .82, 1); const y = .07 * Math.max(0, sin(T)); solid(g, path('M-.92 -.52 Q-.92 -.6 -.84 -.6 L-.3 -.6 L-.16 -.44 L.84 -.44 Q.92 -.44 .92 -.36 L.92 .72 L-.92 .72 Z'), mix(c.p, '#000000', .25), .16); at(g, -.1, -.3 - y, -.05, 1, () => solid(g, rr(-.62, -.42, 1.24, 1, .02), '#FFFFFF', .05)); at(g, .08, -.2 - y * .6, .04, 1, () => { solid(g, rr(-.62, -.42, 1.24, 1, .02), '#F4F6F8', .05); for (let i = 0; i < 3; i++) flat(g, rr(-.46, -.28 + i * .1, i === 2 ? .5 : .9, .035, .015), 'rgba(20,35,58,.22)'); }); solid(g, path('M-1.02 -.04 H1.02 L.92 .72 Q.91 .8 .82 .8 L-.82 .8 Q-.91 .8 -.92 .72 Z'), c.p, .22); solid(g, rr(-.34, .22, .68, .24, .03), c.w, .06); }

/* ---------- the year ---------- */
const HOL = {
  snow(g, T, c) { for (let i = 0; i < 6; i++) at(g, 0, 0, i * TAU / 6 + T * TAU / 6, 1, () => line(g, 'M0 0 V-.92 M0 -.42 L-.2 -.62 M0 -.42 L.2 -.62 M0 -.66 L-.15 -.82 M0 -.66 L.15 -.82', c.w, .075)); solid(g, circ(0, 0, .12), c.p, 0); },
  heart(g, T, c) { const k = 1 + .035 * sin(T, 2); at(g, 0, .04, -.08, k, () => { solid(g, path('M0 .86 C-.5 .5 -.98 .14 -.94 -.34 C-.9 -.8 -.26 -.86 0 -.4 C.26 -.86 .9 -.8 .94 -.34 C.98 .14 .5 .5 0 .86 Z'), c.p, .2); line(g, 'M-.7 -.34 Q-.66 -.56 -.46 -.58', 'rgba(255,255,255,.55)', .08); }); },
  spark(g, T, c) { for (let j = 0; j < 3; j++) { const [x, y, s, o] = [[0, -.12, 1, 0], [-.66, .52, .5, .33], [.66, .5, .56, .66]][j], k = (T * 2 + o) % 1; for (let i = 0; i < 16; i++) at(g, x, y, i * TAU / 16, s, () => { const a = .1 + .72 * (1 - (1 - k) ** 3), b = Math.min(a, .08 + .8 * k * k); g.save(); g.globalAlpha *= 1 - k * k * k; line(g, `M0 ${-b} V${-a - .02}`, i % 2 ? c.p : c.w, .05); flat(g, circ(0, -a - .08, .035), i % 2 ? c.w : c.p); g.restore(); }); } },
  star(g, T, c) { at(g, 0, .04, .05 * sin(T), 1, () => { const p = []; for (let i = 0; i < 10; i++) { const a = i * TAU / 10 - Math.PI / 2, r = i % 2 ? .4 : .98; p.push([Math.cos(a) * r, Math.sin(a) * r]); } solid(g, poly(p), c.w, .12); }); },
  leaf(g, T, c) { [[-.35, -.3, .5, .7, '#C5472A'], [.42, -.1, -.7, .62, c.p], [-.1, .5, 1.5, .6, '#8A3B1E']].forEach(([x, y, r, s, col], i) => at(g, x, y + .05 * sin(T, 1, i * .3), r + .15 * sin(T, 1, i * .3), s, () => { solid(g, path('M0 .8 C-.6 .5 -.72 -.2 0 -.95 C.72 -.2 .6 .5 0 .8 Z'), col, .2); line(g, 'M0 1.05 V-.6 M0 .3 L.3 .02 M0 .3 L-.3 .02 M0 -.05 L.24 -.3 M0 -.05 L-.24 -.3', 'rgba(255,255,255,.4)', .035); })); },
  flower(g, T, c) { line(g, 'M0 .1 C.06 .5 0 .7 .02 .98', '#2F7A40', .07); at(g, .02, .72, .4, .9, () => solid(g, path('M0 0 Q.3 -.3 .6 -.1 Q.3 .16 0 0 Z'), '#3E8E4E', .16)); at(g, 0, -.2, .1 * sin(T), 1, () => { for (let i = 0; i < 8; i++) { g.rotate(TAU / 8); solid(g, ell(0, -.42, .19, .36), i % 2 ? c.p : mix(c.p, '#ffffff', .22), .12); } solid(g, circ(0, 0, .22), '#FFFFFF', .14); }); },
  gift(g, T, c) { ground(g, 0, .9, .9); const h = .06 * Math.max(0, sin(T, 2)); solid(g, rr(-.72, -.1, 1.44, .98, .04), c.p, .22); solid(g, rr(-.13, -.1, .26, .98, 0), c.w, .1); at(g, 0, -h, -h * .4, 1, () => { solid(g, rr(-.82, -.36, 1.64, .3, .04), mix(c.p, '#000000', .14), .2); solid(g, rr(-.13, -.36, .26, .3, 0), c.w, .1); g.lineWidth = .11; g.strokeStyle = c.w; g.stroke(path('M0 -.38 C-.2 -.86 -.66 -.8 -.52 -.52 C-.44 -.38 -.2 -.38 0 -.38 C.2 -.38 .44 -.38 .52 -.52 C.66 -.8 .2 -.86 0 -.38')); }); },
  sunrise(g, T, c) { solid(g, circ(0, .2 - .06 * sin(T), .5), c.p, .1); for (let i = 0; i < 9; i++) at(g, 0, .2 - .06 * sin(T), -Math.PI / 2 + i * Math.PI / 8, 1, () => line(g, `M0 -.64 V${-.88 - .06 * sin(T, 1, i * .2)}`, c.p, .07)); for (let i = 0; i < 3; i++) flat(g, rr(-1.4, .42 + i * .24, 2.8, .1, .05), c.w); },
  clock(g, T, c) { flat(g, circ(.05, .08, .92), 'rgba(0,0,0,.16)'); solid(g, circ(0, 0, .92), c.p, .18); solid(g, circ(0, 0, .76), '#FFFFFF', .08); for (let i = 0; i < 12; i++) at(g, 0, 0, i * TAU / 12, 1, () => line(g, i % 3 ? 'M0 -.66 V-.6' : 'M0 -.66 V-.54', c.d, .035)); at(g, 0, 0, T * TAU, 1, () => line(g, 'M0 .06 V-.52', c.d, .05)); at(g, 0, 0, T * TAU / 1 * 0 + 1, 1, () => line(g, 'M0 .04 V-.36', c.d, .07)); solid(g, circ(0, 0, .06), c.p, 0); },
  pumpkin(g, T, c) { ground(g, 0, .82, .95); for (const [x, w] of [[-.58, .36], [.58, .36], [-.32, .42], [.32, .42], [0, .36]]) solid(g, ell(x, .12, w, .68), '#E8662B', .2); solid(g, path('M-.08 -.5 Q-.1 -.8 .12 -.88 L.2 -.78 Q.08 -.7 .1 -.5 Z'), '#2F7A40', .2); const gl = mix('#FFB27A', '#FFE3C4', .5 + .5 * sin(T, 5)); flat(g, poly([[-.42, .02], [-.26, -.24], [-.1, .02]]), gl); flat(g, poly([[.42, .02], [.26, -.24], [.1, .02]]), gl); flat(g, path('M-.52 .22 Q0 .44 .52 .22 Q.4 .66 0 .66 Q-.4 .66 -.52 .22 Z'), gl); flat(g, rr(-.18, .3, .12, .12, .01), '#E8662B'); flat(g, rr(.08, .54, .12, .12, .01), '#E8662B'); },
  clover(g, T, c) { at(g, 0, 0, .06 * sin(T), 1, () => { line(g, 'M0 .1 Q.06 .6 .34 .96', '#1F6B38', .09); for (let i = 0; i < 4; i++) at(g, 0, 0, i * TAU / 4 + .78, 1, () => solid(g, path('M0 .02 C-.26 -.2 -.56 -.4 -.42 -.72 C-.32 -.92 -.08 -.88 0 -.68 C.08 -.88 .32 -.92 .42 -.72 C.56 -.4 .26 -.2 0 .02 Z'), i % 2 ? '#2F9A52' : '#38AC5F', .16)); }); },
  candle(g, T, c, n = 9) { for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * (1.8 / n), mid = i === (n - 1) / 2; const y = mid ? -.42 : -.14; solid(g, rr(x - .045, y, .09, .62 + (mid ? .28 : 0), .02), mid ? c.w : c.s, .12); at(g, x, y - .02, .06 * sin(T, 4, i * .17), 1 + .1 * sin(T, 6, i * .3), () => { flat(g, path('M0 -.2 C.08 -.08 .07 0 0 .02 C-.07 0 -.08 -.08 0 -.2 Z'), '#FF7A3C'); }); } solid(g, rr(-.98, .48, 1.96, .12, .04), c.p, .2); solid(g, rr(-.07, .6, .14, .26, 0), c.p, .1); solid(g, rr(-.4, .82, .8, .1, .04), c.p, .16); },
};
export const HOLIDAY_ART = { new_year: 'spark', mlk: 'star', valentines: 'heart', presidents: 'star', st_patricks: 'clover', easter: 'flower', earth_day: 'sprig', mothers_day: 'flower', memorial_day: 'star', fathers_day: 'heart', juneteenth: 'star', july4: 'spark', labor_day: 'sunrise', halloween: 'pumpkin', veterans_day: 'star', thanksgiving: 'leaf', small_business_saturday: 'gift', dst_start: 'clock', dst_end: 'clock', spring: 'flower', summer: 'sunrise', fall: 'leaf', winter: 'snow', back_to_school: 'clock', hanukkah: 'candle', christmas_eve: 'gift', christmas: 'gift', kwanzaa: 'candle', nye: 'spark' };

export const PROPS = {
  barber: { pole, scissors, clipper }, salon: { strands, dryer, bottle }, restaurant: { plate, pot, tomato }, plumber: { faucet, thermostat, fan }, landscaper: { sprig, hills, can },
  auto: { wheel, car, gauge }, gym: { plates, kettle, dumbbell }, dentist: { tooth, brush, smile }, roofer: { house, hammer, shingles }, cafe: { latte, cup, beans },
  bakery: { croissant, cake, loaf }, groomer: { dog, paw, tub }, medspa: { drop, jar, sun }, law: { paper, door, folder },
};
export const propNames = trade => Object.keys(PROPS[trade]);
export function drawProp(g, trade, name, T, c, key) {
  const f = (PROPS[trade] || {})[name] || HOL[name] || (name === 'sprig' ? sprig : null); if (!f) return;
  g.save(); if (name === 'candle' && key === 'kwanzaa') HOL.candle(g, T, c, 7); else f(g, T, c); g.restore();
}
