/* closemath's arithmetic (no page, no 3D). Money in is counted before tax and before the agency's own costs; the only cost that can be
 * switched on is the caller's commission from the price book. Tested by tests/test_w26_d-local.mjs against tools/hubs/closemath_build.py. */
export const WEEKS = 52 / 12;
/** new clients a month from calls a week, answers of 100 calls, yes of 100 talks */
export const perMonth = (calls, reach, yes) => calls * WEEKS * reach / 100 * yes / 100;

/** twelve months: each with clients on the books, repeat money, one-time money, commission paid and the total */
export function year(plan, isNew, leave = 0, commission = 0, n = 12) {
  const out = []; let active = 0;
  for (let m = 1; m <= n; m++) {
    active = active * (1 - leave / 100) + isNew;
    const repeat = active * plan.monthly, once = isNew * plan.setup, cost = isNew * commission;
    out.push({ m, active, repeat, once, cost, total: repeat + once - cost });
  }
  return out;
}
/** new clients a month that make `goal` in month 12 (the year is linear in new clients); null when the plan can never get there */
export function needNew(plan, goal, leave = 0, commission = 0) { const one = year(plan, 1, leave, commission)[11].total; return one > 0 ? goal / one : null; }
/** yes of 100 talks needed for that pace */
export function needYes(plan, goal, calls, reach, leave, commission) { const n = needNew(plan, goal, leave, commission), t = calls * WEEKS * reach / 100; return n == null || !t ? null : 100 * n / t; }
/** calls a week needed at a given yes rate */
export function needCalls(plan, goal, reach, yes, leave, commission) { const n = needNew(plan, goal, leave, commission); return n == null || !reach || !yes ? null : n / (WEEKS * reach / 100 * yes / 100); }

/** luck: the range that holds the middle 80 of 100 tries when `mean` clients are expected (Poisson) */
export function range80(mean) {
  let p = Math.exp(-mean), c = p, k = 0, lo = null;
  while (k < 2000) { if (lo == null && c >= 0.1) lo = k; if (c >= 0.9) return [lo, k]; k++; p *= mean / k; c += p; }
  return [lo || 0, k];
}
export const none = (mean) => Math.exp(-mean);
/** calls after which at least one yes is 95 of 100 likely */
export function callsForOne(reach, yes) { const p = reach / 100 * yes / 100; return p > 0 && p < 1 ? Math.ceil(Math.log(0.05) / Math.log(1 - p)) : null; }
/** k of n seen: the range (of 100) the true rate sits in, 95 of 100 times (Wilson) */
export function wilson(k, n) {
  if (!n) return [0, 100]; const z = 1.96, p = k / n, d = 1 + z * z / n, m = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d;
  return [Math.max(0, 100 * (m - h)), Math.min(100, 100 * (m + h))];
}

export const int = (x) => Math.round(x).toLocaleString('en-US');
export const usd = (x) => (x < 0 ? '-$' : '$') + int(Math.abs(x));
export const one = (x) => (x >= 9.95 ? String(Math.round(x)) : (Math.round(x * 10) / 10).toString());
