/* A QR code maker, byte mode, no library: the same maths as agency/upsells/qr.py (tests/test_w26_a-reviews.mjs compares the two dot by dot).
 * make('https://...', 'Q') -> { size, rows: ['1011...'], path(x, y, w) } ; Q = a quarter of the code can be scuffed and it still reads. */
const LEVELS = { L: [0, 1], M: [1, 0], Q: [2, 3], H: [3, 2] };
const ECC = [
  [-1, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28],
  [-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26],
  [-1, 13, 22, 18, 26, 18, 24, 18, 22, 20, 24, 28, 26, 24, 20, 30, 24, 28, 28, 26, 30],
  [-1, 17, 28, 22, 16, 22, 28, 26, 26, 24, 28, 24, 28, 22, 24, 24, 30, 28, 28, 26, 28]];
const BLOCKS = [
  [-1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8],
  [-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16],
  [-1, 1, 1, 2, 2, 4, 4, 6, 6, 8, 8, 8, 10, 12, 16, 12, 17, 16, 18, 21, 20],
  [-1, 1, 1, 2, 4, 4, 4, 5, 6, 8, 8, 11, 11, 16, 16, 18, 16, 19, 21, 25, 25]];
const MASKS = [(x, y) => (x + y) % 2, (x, y) => y % 2, x => x % 3, (x, y) => (x + y) % 3, (x, y) => ((x / 3 | 0) + (y / 2 | 0)) % 2,
  (x, y) => x * y % 2 + x * y % 3, (x, y) => (x * y % 2 + x * y % 3) % 2, (x, y) => ((x + y) % 2 + x * y % 3) % 2];
const raw = v => { let n = (16 * v + 128) * v + 64; if (v >= 2) { const k = (v / 7 | 0) + 2; n -= (25 * k - 10) * k - 55; if (v >= 7) n -= 36; } return n; };
const mul = (x, y) => { let z = 0; for (let i = 7; i >= 0; i--) { z = (z << 1) ^ ((z >> 7) * 0x11D); z ^= ((y >> i) & 1) * x; } return z; };
function divisor(d) { const o = Array(d).fill(0); o[d - 1] = 1; let r = 1; for (let i = 0; i < d; i++) { for (let j = 0; j < d; j++) { o[j] = mul(o[j], r); if (j + 1 < d) o[j] ^= o[j + 1]; } r = mul(r, 2); } return o; }
function remainder(data, div) { const o = Array(div.length).fill(0); for (const b of data) { const f = b ^ o.shift(); o.push(0); div.forEach((c, i) => { o[i] ^= mul(c, f); }); } return o; }

export function make(text, ecl = 'Q') {
  if (/[^\x20-\x7e]/.test(text)) throw new Error('A link for a QR code must be plain letters, numbers and signs');
  const [row, bitsEcl] = LEVELS[ecl], data = [...text].map(c => c.charCodeAt(0));
  let v = 1, cap = 0;
  for (; v <= 20; v++) { cap = ((raw(v) >> 3) - ECC[row][v] * BLOCKS[row][v]) * 8; if (4 + (v < 10 ? 8 : 16) + data.length * 8 <= cap) break; }
  if (v > 20) throw new Error('This link is too long for a small code');
  const bits = [], put = (x, n) => { for (let i = n - 1; i >= 0; i--) bits.push((x >> i) & 1); };
  put(4, 4); put(data.length, v < 10 ? 8 : 16); data.forEach(b => put(b, 8)); put(0, Math.min(4, cap - bits.length)); put(0, (8 - bits.length % 8) % 8);
  const words = []; for (let i = 0; i < bits.length; i += 8) words.push(parseInt(bits.slice(i, i + 8).join(''), 2));
  for (let p = 0xEC; words.length < cap / 8; p ^= 0xEC ^ 0x11) words.push(p);

  const n = v * 4 + 17, M = Array.from({ length: n }, () => Array(n).fill(false)), F = Array.from({ length: n }, () => Array(n).fill(false));
  const set = (x, y, d) => { M[y][x] = !!d; F[y][x] = true; };
  const format = mask => {
    const d = bitsEcl << 3 | mask; let r = d; for (let i = 0; i < 10; i++) r = (r << 1) ^ ((r >> 9) * 0x537);
    const b = (d << 10 | r) ^ 0x5412, bit = i => (b >> i) & 1;
    for (let i = 0; i < 6; i++) set(8, i, bit(i)); set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8));
    for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i)); for (let i = 0; i < 8; i++) set(n - 1 - i, 8, bit(i)); for (let i = 8; i < 15; i++) set(8, n - 15 + i, bit(i)); set(8, n - 8, 1);
  };
  for (let i = 0; i < n; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }
  for (const [cx, cy] of [[3, 3], [n - 4, 3], [3, n - 4]]) for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) { const x = cx + dx, y = cy + dy, m = Math.max(Math.abs(dx), Math.abs(dy)); if (x >= 0 && x < n && y >= 0 && y < n) set(x, y, m !== 2 && m !== 4); }
  let pos = []; if (v > 1) { const k = (v / 7 | 0) + 2, st = ((v * 8 + k * 3 + 5) / (k * 4 - 4) | 0) * 2; pos = [6, ...Array.from({ length: k - 1 }, (_, i) => n - 7 - i * st).reverse()]; }
  const L = pos.length - 1;
  pos.forEach((a, i) => pos.forEach((b, j) => { if ((i === 0 && j === 0) || (i === 0 && j === L) || (i === L && j === 0)) return; for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(a + dx, b + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1); }));
  format(0);
  if (v >= 7) { let r = v; for (let i = 0; i < 12; i++) r = (r << 1) ^ ((r >> 11) * 0x1F25); const b = v << 12 | r; for (let i = 0; i < 18; i++) { const x = n - 11 + i % 3, y = i / 3 | 0; set(x, y, (b >> i) & 1); set(y, x, (b >> i) & 1); } }

  const nb = BLOCKS[row][v], el = ECC[row][v], rw = raw(v) >> 3, ns = nb - rw % nb, sl = rw / nb | 0, div = divisor(el), blocks = [];
  for (let i = 0, k = 0; i < nb; i++) { const d = words.slice(k, k + sl - el + (i < ns ? 0 : 1)); k += d.length; const e = remainder(d, div); if (i < ns) d.push(0); blocks.push(d.concat(e)); }
  const out = []; for (let i = 0; i < blocks[0].length; i++) blocks.forEach((b, j) => { if (i !== sl - el || j >= ns) out.push(b[i]); });
  let i = 0; for (let right = n - 1; right >= 1; right -= 2) { if (right === 6) right = 5; for (let t = 0; t < n; t++) for (let j = 0; j < 2; j++) { const x = right - j, y = ((right + 1) & 2) === 0 ? n - 1 - t : t; if (!F[y][x] && i < out.length * 8) { M[y][x] = !!((out[i >> 3] >> (7 - (i & 7))) & 1); i++; } } }

  const flip = m => { for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!F[y][x] && MASKS[m](x, y) === 0) M[y][x] = !M[y][x]; };
  const add = (run, h) => { if (h[0] === 0) run += n; h.unshift(run); h.pop(); };
  const finder = h => { const c = h[1] > 0 && h[2] === h[1] && h[4] === h[1] && h[5] === h[1] && h[3] === h[1] * 3; return (c && h[0] >= h[1] * 4 && h[6] >= h[1] ? 1 : 0) + (c && h[6] >= h[1] * 4 && h[0] >= h[1] ? 1 : 0); };
  const penalty = () => {
    let s = 0; const lines = M.map(r => r).concat(M.map((_, x) => M.map(r => r[x])));
    for (const line of lines) { let c = false, run = 0; const h = Array(7).fill(0); for (const cell of line) { if (cell === c) { run++; if (run === 5) s += 3; else if (run > 5) s++; } else { add(run, h); if (!c) s += finder(h) * 40; c = cell; run = 1; } } if (c) { add(run, h); run = 0; } add(run + n, h); s += finder(h) * 40; }
    for (let y = 0; y < n - 1; y++) for (let x = 0; x < n - 1; x++) if (M[y][x] === M[y][x + 1] && M[y][x] === M[y + 1][x] && M[y][x] === M[y + 1][x + 1]) s += 3;
    let dark = 0; M.forEach(r => r.forEach(c => { if (c) dark++; })); const t = n * n; return s + (Math.floor((Math.abs(dark * 20 - t * 10) + t - 1) / t) - 1) * 10;
  };
  let best = null; for (let m = 0; m < 8; m++) { flip(m); format(m); const p = penalty(); if (!best || p < best[0]) best = [p, m]; flip(m); }
  flip(best[1]); format(best[1]);
  const rows = M.map(r => r.map(c => c ? '1' : '0').join(''));
  return { size: n, version: v, mask: best[1], rows, path(x0, y0, w) {   /* w = the whole code including its 4-dot white edge */
    const u = w / (n + 8), f = q => +q.toFixed(3); let d = '';
    rows.forEach((r, y) => { for (const m of r.matchAll(/1+/g)) d += `M${f(x0 + (m.index + 4) * u)} ${f(y0 + (y + 4) * u)}h${f(m[0].length * u)}v${f(u * 1.01)}h${f(-m[0].length * u)}z`; }); return d; } };
}
