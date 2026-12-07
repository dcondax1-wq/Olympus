# Is LIT's slump normal, or is the edge gone? (2026-12-07)

Data: `research/lab/decay.json`. Refresh with `python research/kit/decay.py`. Monitor only; nothing here changes live.

## Verdict

- **LIT's slump:** 10 trades from 2026-10-15 to 2026-12-04, -6.2R, -$1,382 at base size, PF 0.02.
- **Per trade (in R) it is unusual against every reference.**
  - Only 4.1% of 10-trade stretches resampled from the 2026 Jan-Jun pick window are this bad or worse, and 6.2% from 2021-25.
  - In dollars it looks milder (7.0% / 31.4%) only because the wide stops of Oct-Nov cut the size to 1-4 micros: 1R at base size was $127-$340 (average $195) instead of about $800.
- **Very few trades came:** 10 in 37 sessions.
  - Jan-Jun would give 23; none of 5,000 resampled windows had so few.
  - Even 2021-25 would give 18; 10 is in its bottom 1.4%.
- **The decay tests do not alarm yet.**
  - They test against what the pick window promised: about +$439 a trade, +$4,387 for 10 trades.
  - Measured false-alarm rates are 8% (SPRT edge-gone) and 10% (CUSUM) per 100 trades.
  - The SPRT log-ratio is 1.26 of 3.00; the CUSUM is 12.5 of 37.0.
- **If the next trades keep averaging -0.62R,** the SPRT trips after about 14 more trades and the CUSUM after about 20. That is 6-8 weeks at LIT's usual 2.5 trades a week, or 10-15 weeks at the slump's 1.4.
- **Against the whole 2021-26 backtest (+0.16R a trade) the tests have almost no power.** An edge going to zero would be flagged within 100 trades in only 40% of runs by the CUSUM and 0.3% by the SPRT.
- **What it means.**
  - The slump is real evidence that LIT is not trading like its hot 2026 first half.
  - It fits LIT drifting back toward its 2021-25 self: about breakeven after costs (-$3 a trade).
  - 10 trades cannot yet separate "edge gone" from "bad run"; the tests need about 14-20 more trades like these to call it.
- **ATLAS in the same weeks:** 21 trades, +23.1R, +$10,133 at base size. It sits at percentile 72 of its Jan-Jun fan, with no decay signal.
- **Caveats.**
  - The forward trades are the backtest twin of the live params, not broker fills. Live matched the twin when nobody touched the trades.
  - 10 LIT trades is a tiny sample.
  - The percentiles come from resampling one 2026 half-year (80 LIT trades).
- **No reason to change live from this.** A live change needs the owner and the full proof protocol.

## 1. Forward bands (where the forward result sits in the backtest's fan)

Forward = backtest twin, not broker fills. "Pct" = share of resampled paths this bad or worse.

| bot | reference | ref trades | ref $/trade | ref trades/wk | forward pct (R) | forward pct ($) | calendar view: $ pct / trade-count pct |
|---|---|---|---|---|---|---|---|
| LIT (10 tr, -$1,382) | 2026 Jan-Jun (pick) | 80 | +$439 | 3.12 | 4.1 | 7.0 (below p10 at trades 9-10) | 2.6 / 0.0 (typical 23 trades) |
| LIT | 2021-25 | 511 | -$3 | 2.36 | 6.2 | 31.4 | 36.0 / 1.4 (typical 18) |
| LIT | full backtest 2021-Oct 14 2026 | 631 | +$69 | 2.46 | 4.9 | 25.3 | 25.2 / 1.0 |
| ATLAS (21 tr, +$10,133) | 2026 Jan-Jun (pick) | 112 | +$333 | 4.38 | 63.9 | 72.4 | 61.6 / 9.6 |
| ATLAS | 2021-25 | 1,125 | +$13 | 5.20 | 98.0 | 96.1 | 93.8 / 1.1 |

## 2. Decay tests, LIT vs the 2026 Jan-Jun pick window

Reference: mean +0.84R, sd 2.64R per trade. The rates are simulated, not theory. "Within 100" = share of runs flagged within 100 trades.

| test | false alarm / 100 trades | edge halved: within 100 | edge gone: within 100 (median trades) | 2021-25-like trades: within 100 | now | more trades to alarm at -0.62R |
|---|---|---|---|---|---|---|
| SPRT edge-gone (alpha 0.04) | 7.9% | 48.4% | 89.5% (44) | 91.8% | 1.26 of 3.00, no alarm | 14 |
| SPRT edge-halved (alpha 0.05) | 1.8% | 28.3% | 79.3% (67) | 89.5% | 0.76 of 2.77, no alarm | 27 |
| CUSUM (k 0.63, h 37) | 9.5% | 56.8% | 94.1% (46) | 97.5% | 12.5 of 37, no alarm | 20 |

LIT vs the full backtest (mean +0.16R, sd 1.79):
- No alarm; the CUSUM is at 7.4 of 29.
- Power is near zero: edge-gone is flagged within 100 trades in 39.6% of runs by the CUSUM and 0.3% by the SPRT.

ATLAS: no alarm on any test against either reference. Its forward average is positive, so "trades to alarm" does not apply.

## Method

- **Forward window:** "Oct 14 onward" means Oct 15 onward, because the book ends Oct 14. LIT's first forward trade is Oct 26. The ATLAS twin starts Oct 26.
- **Fans:** 5-trade block bootstrap (`kit.stats.block_indices`), 5,000 paths. The calendar view uses the same number of sessions with 5-day blocks, as in `kit/mc.py`.
- **SPRT:** repeated testing inflates alpha, so alpha was lowered on a grid until the simulated false alarms were at most 10% per 100 trades. For LIT "edge gone" that gives alpha 0.04 (threshold 3.00 instead of 2.77).
- **CUSUM:** h is the smallest value with at most 10% false alarms per 100 trades.
- **Error rates:** 2,000 runs x 400 resampled trades each.

## Limits

- The twin is not broker fills. When the PC's real Oct 15 - Dec 4 fills are in, append them and re-run.
- LIT forward is 10 trades; the pick window has 80.
- The block bootstrap keeps short-run streaks but not regime length.
- No live change is suggested. Any change needs the owner and the full proof protocol (`strategy-test`).
