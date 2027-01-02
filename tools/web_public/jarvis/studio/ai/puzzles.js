// PUZZLES, WORKED OUT BY US (STUDIOAI, 2027-01-02): the AI gives words and clues, the grid is never its work, so it always comes out right. The same words and seed give the same grid.
// Used by ./any.js (draws them) and ./fill.js (counts what found a place). Plain ES2020, no DOM. Test: node tests/test_studio_ai.mjs
export const rng = (seed) => { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
export const shuffle = (r, L) => { const a = L.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
export const letters = (x) => String(x).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase().replace(/[^A-Z]/g, '');
let kept = [];
/** a crossword out of [[word, clue]]: every word crosses another one, nothing touches that should not. { w, h, cells: { 'x,y': letter }, across: [{ n, x, y, word, clue }], down } */
export function crossword(items, seed, maxW = 13, maxH = 17) {
  const W = []; for (const [a, b] of items) { const k = letters(a); if (k.length >= 3 && k.length <= 11 && !W.some((x) => x[0] === k)) W.push([k, b]); } const key = JSON.stringify([W, seed, maxW, maxH]); if (kept[0] === key) return kept[1]; let best = null;          // never by the clock: a slow phone must get the very same grid
  for (let run = 0; run < 110; run++) {
    const r = rng(seed + run * 977), tall = [1, 0.4, 1.6, 0][run % 4], tight = [0.6, 0.15, 1.4][run % 3], L = W.map((x) => [x, x[0].length * tall + r() * 6]).sort((a, b) => b[1] - a[1]).map((x) => x[0]), G = {}, put = [], box = [0, 0, 0, 0], at = (x, y) => G[`${x},${y}`];
    const fits = (w, x, y, d) => { const dx = d ? 0 : 1, dy = d ? 1 : 0; if (at(x - dx, y - dy) || at(x + dx * w.length, y + dy * w.length)) return -1; let n = 0; for (let i = 0; i < w.length; i++) { const cx = x + dx * i, cy = y + dy * i, c = at(cx, cy); if (c) { if (c !== w[i]) return -1; n++; } else if (at(cx + dy, cy + dx) || at(cx - dy, cy - dx)) return -1; } const X0 = Math.min(box[0], x), Y0 = Math.min(box[1], y), X1 = Math.max(box[2], x + dx * (w.length - 1)), Y1 = Math.max(box[3], y + dy * (w.length - 1)); return X1 - X0 >= maxW || Y1 - Y0 >= maxH ? -1 : n * 10 - (X1 - X0 + Y1 - Y0) * tight + r() * 4; };
    const lay = (w, clue, x, y, d) => { for (let i = 0; i < w.length; i++) G[`${x + (d ? 0 : i)},${y + (d ? i : 0)}`] = w[i]; put.push({ word: w, clue, x, y, d }); box[0] = Math.min(box[0], x); box[1] = Math.min(box[1], y); box[2] = Math.max(box[2], x + (d ? 0 : w.length - 1)); box[3] = Math.max(box[3], y + (d ? w.length - 1 : 0)); };
    let rest = L.slice(); if (!rest.length) return null; lay(rest[0][0], rest[0][1], 0, 0, 0); rest = rest.slice(1);
    for (let pass = 0; pass < 6 && rest.length; pass++) rest = rest.filter(([w, clue]) => { let top = null; for (const k of Object.keys(G)) { const [gx, gy] = k.split(',').map(Number); for (let i = 0; i < w.length; i++) if (w[i] === G[k]) for (const d of [0, 1]) { const x = gx - (d ? 0 : i), y = gy - (d ? i : 0), s = fits(w, x, y, d); if (s > -1 && (!top || s > top[0])) top = [s, x, y, d]; } } if (!top) return true; lay(w, clue, top[1], top[2], top[3]); return false; });
    if (!best || put.length > best.put.length) best = { put, G, box }; if (best.put.length === W.length) break;
  }
  if (!best || best.put.length < 4) return null; const [X, Y, X1, Y1] = best.box, cells = {}, num = {}; for (const [k, c] of Object.entries(best.G)) { const [x, y] = k.split(',').map(Number); cells[`${x - X},${y - Y}`] = c; } const P = best.put.map((p) => ({ ...p, x: p.x - X, y: p.y - Y })).sort((a, b) => a.y - b.y || a.x - b.x); let n = 0; for (const p of P) { const k = `${p.x},${p.y}`; num[k] = num[k] || ++n; p.n = num[k]; }
  kept = [key, null]; return kept[1] = { w: X1 - X + 1, h: Y1 - Y + 1, cells, num, across: P.filter((p) => !p.d), down: P.filter((p) => p.d) };
}
/** a word search: { n, rows: ['ABC..'], words: [{ word, clue, from: [x, y], to: [x, y] }] } */
export function search(items, seed, n = 12) {
  const r = rng(seed), W = []; for (const [a, b] of items) { const k = letters(a); if (k.length >= 3 && k.length <= n && !W.some((x) => x[0].includes(k) || k.includes(x[0]))) W.push([k, b]); } const G = Array.from({ length: n }, () => Array(n).fill('')), out = []; W.sort((a, b) => b[0].length - a[0].length);
  for (const [w, clue] of W) for (let tries = 0; tries < 300; tries++) { const [dx, dy] = [[1, 0], [0, 1], [1, 1], [1, -1]][Math.floor(r() * 4)], x = Math.floor(r() * n), y = Math.floor(r() * n), ex = x + dx * (w.length - 1), ey = y + dy * (w.length - 1); if (ex >= n || ey >= n || ey < 0) continue; if ([...w].some((c, i) => G[y + dy * i][x + dx * i] && G[y + dy * i][x + dx * i] !== c)) continue; [...w].forEach((c, i) => { G[y + dy * i][x + dx * i] = c; }); out.push({ word: w, clue, from: [x, y], to: [ex, ey] }); break; }
  const fillers = out.map((x) => x.word).join('') || 'ETAOINSHRDLU'; return { n, rows: G.map((row) => row.map((c) => c || fillers[Math.floor(r() * fillers.length)]).join('')), words: out };
}
export function bingo(items, seed, cards) { const size = items.length >= 24 ? 5 : items.length >= 16 ? 4 : 3, r = rng(seed); return { size, cards: Array.from({ length: cards }, () => { const L = shuffle(r, items).slice(0, size * size); if (size === 5) L.splice(12, 0, '*'); return L.slice(0, size * size); }) }; }
/** the one solution of a sudoku, or how many there are (it stops at two). G = 81 numbers, 0 = empty */
export function solve(G, most = 2) {
  const g = G.slice(), R = new Array(9).fill(0), C = R.slice(), B = R.slice(), box = (i) => Math.floor(i / 27) * 3 + Math.floor((i % 9) / 3); let n = 0, first = null; for (let i = 0; i < 81; i++) if (g[i]) { const b = 1 << g[i], r = Math.floor(i / 9), c = i % 9, q = box(i); if ((R[r] | C[c] | B[q]) & b) return { n: 0, grid: null }; R[r] |= b; C[c] |= b; B[q] |= b; }
  const go = () => { let at = -1, few = 10, can = 0; for (let i = 0; i < 81; i++) if (!g[i]) { const used = R[Math.floor(i / 9)] | C[i % 9] | B[box(i)]; let k = 0; for (let v = 1; v < 10; v++) if (!(used & (1 << v))) k++; if (k < few) { few = k; at = i; can = used; if (k < 2) break; } } if (at < 0) { n++; first = first || g.slice(); return; } const r = Math.floor(at / 9), c = at % 9, q = box(at); for (let v = 1; v < 10 && n < most; v++) { const b = 1 << v; if (can & b) continue; g[at] = v; R[r] |= b; C[c] |= b; B[q] |= b; go(); g[at] = 0; R[r] &= ~b; C[c] &= ~b; B[q] &= ~b; } };
  go(); return { n, grid: first };
}
/** a sudoku with exactly one solution: { open: 81 numbers, 0 = his to find, grid: the solution } */
export function sudoku(seed, level = 2) {
  const r = rng(seed), three = () => shuffle(r, [0, 1, 2]), lines = () => three().flatMap((b) => three().map((x) => b * 3 + x)), D = shuffle(r, [1, 2, 3, 4, 5, 6, 7, 8, 9]), rows = lines(), cols = lines(), grid = []; for (const y of rows) for (const x of cols) grid.push(D[(y * 3 + Math.floor(y / 3) + x) % 9]);
  const open = grid.slice(), want = [0, 44, 35, 27][level] || 35; let have = 81; for (const i of shuffle(r, Array.from({ length: 41 }, (_, k) => k))) { if (have <= want) break; const j = 80 - i, a = open[i], b = open[j]; open[i] = 0; open[j] = 0; if (solve(open).n === 1) have -= i === j ? 1 : 2; else { open[i] = a; open[j] = b; } } return { open, grid };
}
/** a maze where every place can be reached on exactly one way. right[i] / down[i] = a wall there; way = the cells from the door to the exit */
export function maze(seed, w = 14, h = 17) {
  const r = rng(seed), N = w * h, right = new Array(N).fill(1), down = right.slice(), seen = new Array(N).fill(0), from = new Array(N).fill(-1), next = (i) => [[i % w ? i - 1 : -1], [i % w < w - 1 ? i + 1 : -1], [i - w], [i + w < N ? i + w : -1]].map((x) => x[0]).filter((j) => j >= 0 && !seen[j]), S = [0]; seen[0] = 1;
  while (S.length) { const i = S[S.length - 1], L = next(i); if (!L.length) { S.pop(); continue; } const j = L[Math.floor(r() * L.length)]; if (j === i + 1 && j % w) right[i] = 0; else if (j === i - 1 && i % w) right[j] = 0; else if (j === i + w) down[i] = 0; else down[j] = 0; seen[j] = 1; from[j] = i; S.push(j); } const way = [N - 1]; while (way[0]) way.unshift(from[way[0]]); return { w, h, right, down, way };
}
