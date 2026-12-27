// EVAL ECONOMICS core (day-evalroi 2026-11-27). Pure ES module: no DOM, no fetch (node-tested: tests/test_evalroi.py).
// model(roi, lite) -> { best, earned, spent, rows: [{ key, name, price, slot, lines[], oldText, mixText, verdict, lvl }], caveat }
//   roi  = ./roi.json (tools/roi_build.py: `checked` = the 12-26 eval test at real fills, the owner's real prices, MFFU's slots)
//   lite = the PC's newest status post (pc_feed.js): the payouts actually paid to you so far (mf rows' funded tracker "pt" / "pn")
// Plain words and $. Never made-up numbers: a missing field is "not simulated" / "not recorded".

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
export function usd(v, sign) {
  const n = num(v); if (n === null) return '-';
  const a = Math.abs(n), s = a >= 100 || Number.isInteger(a) ? Math.round(a).toLocaleString('en-US') : a.toFixed(2);
  return (n < 0 ? '-' : sign && n > 0 ? '+' : '') + '$' + s;
}

/** the payouts already paid to you (the PC's funded trackers: pt = $ to you, pn = payouts taken) */
export function earned(lite) {
  const rows = arr(isObj(lite) && isObj(lite.mf) ? lite.mf.a : null).filter((r) => isObj(r) && isObj(r.f));
  const usdSum = rows.map((r) => num(r.f.pt)).filter((v) => v !== null).reduce((a, b) => a + b, 0);
  const n = rows.map((r) => num(r.f.pn)).filter((v) => v !== null).reduce((a, b) => a + b, 0);
  return { has: rows.length > 0, usd: usdSum, n };
}

/** [lo, hi] -> '$0.72 to $1.06'; [null, hi] = only an upper limit is known -> 'less than $1.63' */
export const band = (v) => { const a = arr(v), lo = num(a[0]), hi = num(a[1]); return hi === null ? 'not tested' : lo === null ? `less than $${hi.toFixed(2)}` : `$${lo.toFixed(2)} to $${hi.toFixed(2)}`; };

/** one account type, from roi.json's `checked` block (12-26: the fills the bot really gets), never the November runs it replaced */
export function row(r) {
  const c = isObj(r.checked) ? r.checked : {}, old = arr(c.old), hi = num(old[1]), soft = num(old[0]) === null, pays = num(c.pays);
  const lines = [
    pays !== null ? `Ever pays you: at most ${pays} in 100 evals in a market like 2021-25` : 'Its average comes from a few big years: the typical year loses',
    soft ? 'Not tested at the fills the bot really gets, so the true number is lower' : `Tested at the fills the bot really gets, with ${r.key === 'mffu_builder_50k' ? 'both bots' : 'ATLAS'} trading`,
  ];
  const slot = r.free > 0 ? `${r.free} free MFFU slot${r.free === 1 ? '' : 's'}` : `MFFU slots full (${r.used} of ${r.cap}): a re-buy only if one of yours fails`;
  const verdict = hi === null ? 'Not tested' : soft ? 'Not proven to pay for itself' : hi < 1 ? 'Loses money if the market is like 2021-25' : 'About breaks even at best if the market is like 2021-25';
  return { key: r.key, name: r.name, price: r.price, priceText: usd(r.price), slot, free: r.free > 0, lines, lvl: hi !== null && hi < 1 ? 'bad' : 'warn',
    oldText: band(c.old), mixText: band(c.mix), verdict };
}

export function model(roi, lite) {
  const R = isObj(roi) ? roi : {}, rows = arr(R.rows).filter(isObj).map(row);
  const E = earned(lite), lo = num(R.spent_lo), hi = num(R.spent_hi);
  const spent = lo === null ? null : { lo, hi: hi ?? lo, text: hi && hi !== lo ? `${usd(lo)}-${usd(hi)}` : usd(lo), items: arr(R.spent) };
  const net = spent ? { lo: (E.usd || 0) - spent.hi, hi: (E.usd || 0) - spent.lo } : null;
  return {
    rows, best: isObj(R.best) ? R.best : null, spent, earned: E, net, held: num(R.held), funded: num(R.funded),
    earnedText: !E.has ? 'none recorded yet' : E.n ? `${usd(E.usd)} from ${E.n} payout${E.n === 1 ? '' : 's'}` : '$0 so far (no payout taken yet)',
    caveat: 'Nobody knows which market comes next, and the strategies were picked with 2026 in view, so do not plan on the higher number. '
      + 'LIT is paused now, so a 50K would run on ATLAS alone and do a little worse than shown.',
    made: isObj(R.checked) ? String(R.checked.asof || '') : '', src: isObj(R.checked) ? String(R.checked.src || '') : '',
  };
}
