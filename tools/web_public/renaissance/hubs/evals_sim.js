/* The try machine's rules, nothing drawn here (wave 12-26, d-odds). One try = one evaluation traded day by day until it passes, fails or the
 * days run out. MFFU's rules come from nq/hubs/evals.json (tools/hubs/evals_build.py reads research/lit/mffu_rules.json). Seeded: the same
 * settings and the same seed always give the same answer. Checked against closed forms in tests/test_w26_d-odds.py. */

export function rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

export const PASS = 1, FAIL = 2, OPEN = 0, EPS = 1e-6;

/** one try. P = the plan's phase { target, dd, lock, dll, min, cons }, o = { win, rr, risk, per, cost, days }.
 *  Money starts at 0. The floor starts dd below, follows the best CLOSE up and stops at lock. A loss that reaches the floor fails at once; the
 *  daily stop only ends the day. line(day, share) gets 0 = on the floor, 1 = on the target, after every day. Returns [end, day, money]. */
export function run(P, o, r, line) {
  const up = o.risk * o.rr - o.risk * o.cost, dn = o.risk + o.risk * o.cost; let eq = 0, floor = -P.dd, best = 0, end = OPEN, d = 0;
  const seen = (day) => { if (line) line(day, Math.max(0, Math.min(1, (eq - floor) / (P.target - floor)))); };
  while (d < o.days && end === OPEN) {
    d++; let day = 0;
    for (let k = 0; k < o.per; k++) {
      if (P.dll && day <= -P.dll + EPS) break;
      const m = r() < o.win ? up : -dn; eq += m; day += m;
      if (eq <= floor + EPS) { end = FAIL; break; }
      if (eq >= P.target - EPS && d >= (P.min || 1) && (!P.cons || Math.max(best, day) <= P.cons * eq + EPS)) { end = PASS; break; }
    }
    if (day > best) best = day;
    if (P.trail !== false) floor = Math.max(floor, Math.min(eq - P.dd, P.lock));
    if (end === FAIL) { if (line) line(d, 0); } else if (end === PASS) { if (line) line(d, 1); } else seen(d);
  }
  return [end, d, eq];
}

/** n tries. keep = also store every try's path for the machine: path[i * (days + 1) + d] = share of the way from the floor to the target */
export function many(P, o, n, seed, keep) {
  const r = rng(seed), W = o.days + 1, path = keep ? new Float32Array(n * W) : null, end = new Uint8Array(n), day = new Uint16Array(n), s0 = P.dd / (P.dd + P.target);
  let pass = 0, fail = 0; const when = [];
  for (let i = 0; i < n; i++) {
    let line = null; if (keep) { path[i * W] = s0; line = (d, s) => { path[i * W + d] = s; }; }
    const q = run(P, o, r, line); end[i] = q[0]; day[i] = q[1];
    if (q[0] === PASS) { pass++; when.push(q[1]); } else if (q[0] === FAIL) fail++;
  }
  when.sort((a, b) => a - b);
  return { n, pass, fail, open: n - pass - fail, p: pass / n, days: when.length ? when[when.length >> 1] : null, end, day, path, W, s0 };
}

/** the simulation's own wobble: 95 of 100 repeats land inside p +- this */
export const wobble = (p, n) => 1.96 * Math.sqrt(p * (1 - p) / n);
/** the win rate at which wins and losses cancel before costs */
export const coin = (rr) => 1 / (1 + rr);
