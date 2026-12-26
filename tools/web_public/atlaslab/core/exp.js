// ATLAS Research: the experiment engine in the browser. Same numbers as atlaslab/exp_ref.py (pinned by data/golden_exp_browser.json; read
// that file's head for what each number means). No page needed: runs in the page, in exp.worker.js and in node.
//   run(table, spec, { draws }) -> result     table = { cols, rows }, date first
//   check(table, spec, features) -> [plain words]   what is wrong with a spec before it runs (unknown column, look-ahead)
//   hash(spec) -> string                       the same test = the same hash, whatever its order or wording
export const SEED = 7, DRAWS = 2000, MIN_N = 30;

export function rng(seed, skip) {
  let a = (seed + Math.imul(skip || 0, 0x6D2B79F5)) | 0;
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const num = (v) => (v === true ? 1 : v === false ? 0 : v === undefined ? null : v);
const r6 = (x) => (x == null ? null : Math.floor(x * 1e6 + 0.5) / 1e6);

export function getter(table, f) {
  if (f === '_year') return (r) => +r[0].slice(0, 4);
  if (f === '_month') return (r) => +r[0].slice(5, 7);
  if (f === '_dow') return (r) => new Date(r[0] + 'T00:00:00Z').getUTCDay() || 7;
  const i = table.cols.indexOf(f);
  if (i < 0) throw new Error('unknown feature ' + f);
  return (r) => num(r[i]);
}
export function holds(x, op, v) {
  if (op === 'in') return v.some((k) => num(k) === x);
  v = num(v);
  if (op === '==') return x === v;
  if (typeof x === 'string' || typeof v === 'string') return false;
  return op === '>' ? x > v : op === '<' ? x < v : op === '>=' ? x >= v : op === '<=' ? x <= v : false;
}
function mean(a, n) { let t = 0; for (let i = 0; i < n; i++) t += a[i]; return t / n; }
function median(a, n) { const s = Float64Array.from(a.subarray(0, n)).sort(), h = n >> 1; return n % 2 ? s[h] : (s[h - 1] + s[h]) / 2; }
const statOf = (stat) => (stat === 'median' ? median : mean);

function boot(x, stat, draws) {
  const n = x.length, u = rng(SEED), st = statOf(stat), out = new Float64Array(draws), a = new Float64Array(n);
  for (let d = 0; d < draws; d++) { for (let i = 0; i < n; i++) a[i] = x[Math.floor(u() * n)]; out[d] = st(a, n); }
  out.sort();
  return [r6(out[Math.floor(draws * 0.025)]), r6(out[Math.floor(draws * 0.975) - 1])];
}
function shuffler(N, n, seed) {
  const u = rng(seed), a = new Int32Array(N);
  return () => { for (let i = 0; i < N; i++) a[i] = i; for (let i = 0; i < n; i++) { const j = i + Math.floor(u() * (N - i)), t = a[j]; a[j] = a[i]; a[i] = t; } return a; };
}
function groupsOf(vals) {
  const text = vals.some((v) => typeof v === 'string');
  const u = [...new Set(vals)].sort((a, b) => (typeof a === 'string') - (typeof b === 'string') || (a < b ? -1 : a > b ? 1 : 0));
  if (u.length <= 12 || text) { const m = new Map(u.map((k, i) => [k, i])); return [u.map((v) => ({ v })), vals.map((v) => m.get(v))]; }
  const s = Float64Array.from(vals).sort(), n = s.length, e = [1, 2, 3, 4].map((k) => s[Math.floor(n * k / 5)]);
  return [[0, 1, 2, 3, 4].map((k) => ({ v: k, lo: k ? e[k - 1] : s[0], hi: k === 4 ? s[n - 1] : e[k] })), vals.map((v) => e.reduce((t, c) => t + (v >= c), 0))];
}

/** the sessions a spec is about: { x, sel, dates, by, rows } (sel = met every condition) */
export function pick(table, spec) {
  const o = spec.outcome, W = spec.where || [], go = getter(table, o.f), gw = W.map((w) => getter(table, w.f)), gb = spec.by ? getter(table, spec.by) : null;
  const lo = spec.from || '', hi = spec.to || '9999', x = [], sel = [], dates = [], by = [], rows = [];
  for (const r of table.rows) {
    if (r[0] < lo || r[0] > hi) continue;
    const y = go(r), c = gw.map((g) => g(r)), b = gb ? gb(r) : 0;
    if (y == null || b == null || c.some((k) => k == null)) continue;
    if (o.stat !== 'prob' && typeof y === 'string') throw new Error('outcome is not a number');
    x.push(o.stat === 'prob' ? (holds(y, o.op, o.v) ? 1 : 0) : y);
    sel.push(c.every((k, i) => holds(k, W[i].op, W[i].v))); dates.push(r[0]); by.push(b); rows.push(r);
  }
  return { x: Float64Array.from(x), sel, dates, by, rows };
}

export function run(table, spec, opts) {
  const draws = (opts && opts.draws) || DRAWS, stat = spec.outcome.stat, st = statOf(stat), W = spec.where || [];
  const { x, sel, dates, by } = pick(table, spec), N = x.length;
  const at = []; for (let i = 0; i < N; i++) if (sel[i]) at.push(i);
  const n = at.length;
  const out = { id: spec.id === undefined ? null : spec.id, n, base: { n: N, val: N ? r6(st(x, N)) : null }, val: null, diff: null, ci: null, p: null, pShift: null, years: [], verdict: 'too few' };
  if (!n) return out;
  const base = st(x, N), sx = Float64Array.from(at, (i) => x[i]), val = st(sx, n), diff = val - base, eps = 1e-9 * Math.max(1, Math.abs(base)), far = Math.abs(diff) - eps;
  out.val = r6(val); out.diff = r6(diff); out.ci = boot(sx, stat, draws);
  let same = 0, tot = 0;
  const ys = [...new Set(dates.map((d) => d.slice(0, 4)))].sort();
  for (const y of ys) {
    const all = [], a = [];
    for (let i = 0; i < N; i++) if (dates[i].slice(0, 4) === y) { all.push(x[i]); if (sel[i]) a.push(x[i]); }
    if (!a.length) continue;
    const v = st(Float64Array.from(a), a.length), b0 = st(Float64Array.from(all), all.length);
    out.years.push({ y: +y, n: a.length, val: r6(v), base: r6(b0) });
    if (a.length >= 5 && a.length < all.length) { tot++; if ((v - b0) * diff > 0) same++; }
  }
  const t = new Float64Array(n);
  if (n < N) {
    let hit = 0; const next = shuffler(N, n, SEED + 1);
    for (let d = 0; d < draws; d++) { const a = next(); for (let i = 0; i < n; i++) t[i] = x[a[i]]; if (Math.abs(st(t, n) - base) >= far) hit++; }
    out.p = r6((hit + 1) / (draws + 1));
    hit = 0;
    for (let k = 1; k < N; k++) { for (let i = 0; i < n; i++) t[i] = x[(at[i] + k) % N]; if (Math.abs(st(t, n) - base) >= far) hit++; }
    out.pShift = r6((hit + 1) / N);
  }
  let gsame = 0, gtot = 0;
  if (spec.by) {
    const [lab, g] = groupsOf(at.map((i) => by[i])), K = lab.length;
    const cut = (arr) => { const c = lab.map(() => []); for (let i = 0; i < n; i++) c[g[i]].push(arr[i]); return c.map((a) => Float64Array.from(a)); };
    cut(sx).forEach((a, i) => { lab[i].n = a.length; lab[i].val = a.length ? r6(st(a, a.length)) : null; lab[i].ci = a.length ? boot(a, stat, draws) : null; });
    out.groups = lab;
    const spread = (arr) => cut(arr).reduce((s, a) => s + (a.length ? a.length * (st(a, a.length) - val) ** 2 : 0), 0);
    const obs = spread(sx) * (1 - 1e-9), next = shuffler(n, n, SEED + 2); let hit = 0;
    for (let d = 0; d < draws; d++) { const a = next(); for (let i = 0; i < n; i++) t[i] = sx[a[i]]; if (spread(t) >= obs) hit++; }
    out.pBy = r6((hit + 1) / (draws + 1));
    const full = []; for (let i = 0; i < K; i++) if (lab[i].n >= 10) full.push(i);
    if (full.length > 1) {
      const top = full.reduce((a, b) => (lab[b].val > lab[a].val ? b : a)), low = full.reduce((a, b) => (lab[b].val < lab[a].val ? b : a));
      for (const y of ys) {
        const a = [], b = [];
        at.forEach((i, k) => { if (dates[i].slice(0, 4) === y) { if (g[k] === top) a.push(x[i]); else if (g[k] === low) b.push(x[i]); } });
        if (a.length >= 3 && b.length >= 3) { gtot++; if (st(Float64Array.from(a), a.length) > st(Float64Array.from(b), b.length)) gsame++; }
      }
    }
  }
  out.verdict = verdict(out, W.length > 0, n, N, same, tot, gsame, gtot);
  return out;
}
function verdict(r, cond, n, N, same, tot, gsame, gtot) {
  if (n < MIN_N) return 'too few';
  if (cond && n === N) return 'describe';
  let p;
  if (cond) { if (N - n < MIN_N) return 'too few'; p = Math.max(r.p, r.pShift); }
  else if (r.pBy != null) { if (r.groups.filter((g) => g.n >= 10).length < 2) return 'too few'; p = r.pBy; same = gsame; tot = gtot; }
  else return 'describe';
  if (p < 0.01 && tot >= 3 && same * 3 >= tot * 2) return 'holds up';
  return p < 0.05 ? 'weak' : 'no edge';
}

/** the order of conditions, the wording and the id do not make a new test */
export function hash(spec) {
  const o = spec.outcome, s = JSON.stringify([(spec.where || []).map((w) => [w.f, w.op, w.v]).map((w) => JSON.stringify(w)).sort(), [o.f, o.stat, o.op || '', o.v === undefined ? '' : o.v], spec.by || '', spec.from || '', spec.to || '']);
  let a = 0x811c9dc5, b = 5381;
  for (let i = 0; i < s.length; i++) { a = Math.imul(a ^ s.charCodeAt(i), 0x01000193); b = (Math.imul(b, 33) + s.charCodeAt(i)) | 0; }
  return (a >>> 0).toString(36) + (b >>> 0).toString(36);
}
