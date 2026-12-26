/* localmap's arithmetic (no page, no 3D): what each filter counts, and the best areas for it. Tested by tests/test_w26_d-local.mjs. */
export const NT = 8;                                  // trades in a grid row, then 'other', then 'down' (site broken)
/** how many doors a grid row holds for a lens: 'all' | 'down' | a trade id */
export function inCell(D, c, lens) {
  if (lens === 'down') return c[3 + NT];
  if (lens === 'all') { let s = 0; for (let i = 2; i < 3 + NT; i++) s += c[i]; return s; }
  return c[2 + D.trades.findIndex((t) => t.id === lens)];
}
export function total(D, lens) { let s = 0; for (const c of D.grid) s += inCell(D, c, lens); return s; }
export const latOf = (D, c) => D.box[0] + (c[0] + 0.5) * D.box[2], lonOf = (D, c) => D.box[1] + (c[1] + 0.5) * D.box[3];

/** the k best areas: 3 x 3 squares (about 2.5 x 2.5 miles), most doors first, never overlapping */
export function best(D, lens, k = 5) {
  const at = new Map(D.grid.map((c) => [c[0] + ',' + c[1], c])), sums = [];
  for (const c of D.grid) {
    let n = 0; const mem = [];
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) { const x = at.get((c[0] + i) + ',' + (c[1] + j)), v = x ? inCell(D, x, lens) : 0; if (v) { n += v; mem.push([x, v]); } }
    if (n) sums.push({ c, n, mem });
  }
  sums.sort((a, b) => b.n - a.n || inCell(D, b.c, lens) - inCell(D, a.c, lens) || a.c[0] - b.c[0] || a.c[1] - b.c[1]);
  const out = [];
  for (const s of sums) {
    if (out.length >= k) break;
    if (out.some((o) => Math.abs(o.c[0] - s.c[0]) < 3 && Math.abs(o.c[1] - s.c[1]) < 3)) continue;
    const by = {}, zip = {};
    for (const [x, v] of s.mem) { const t = D.towns[x[4 + NT]] || ''; by[t] = (by[t] || 0) + v; if (x[5 + NT]) zip[x[5 + NT]] = (zip[x[5 + NT]] || 0) + v; }
    const top = (o) => Object.keys(o).sort((a, b) => o[b] - o[a] || (a < b ? -1 : 1))[0] || '';
    s.town = top(by); s.zip = top(zip); out.push(s);
  }
  return out;
}
export const int = (x) => Math.round(x).toLocaleString('en-US');
/** the one sentence for a lens */
export function say(D, lens) {
  const b = Math.round(D.base.per100);
  if (lens === 'all') return D.headline;
  if (lens === 'down') return int(D.down) + ' listed websites were broken in November' + (D.check.down_looked ? ' and still are.' : '.') + ' The easiest first line on a call: "your website is down".';
  const t = D.trades.find((x) => x.id === lens), r = Math.round(t.per100);
  return t.name + ': ' + r + ' of every 100 list a phone but no working website. All trades together: ' + b + ' of 100. ' + (t.per100 >= D.base.per100 * 1.25 ? 'Better than average.' : t.per100 <= D.base.per100 * 0.8 ? 'Below average.' : 'About average.');
}
