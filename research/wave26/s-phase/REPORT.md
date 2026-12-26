# How much of ATLAS is the clock, 2021-25? What would a shift-proof ATLAS earn?

**In a year like 2026, about $1,400 a month. In years like 2021-25, about $70 a month, which is nothing after real-life friction.** All at $250 a trade.
A real effect should not care whether a 5-minute candle starts at 9:35 or 9:37. Shift-proof means the average over all five possible starts.

Paper research only, nothing live changed. $1.90 a micro + 1 tick a market fill. Rules in PREREG.md before the runs; both addenda are marked with what had been seen.

## The $ table
| ATLAS, $250 a trade | $ a month as tested | $ a month shift-proof | Max drawdown as tested / shift-proof | 25K eval passed | First payout |
|---|---|---|---|---|---|
| Oct 2021-Dec 2025, all three | $333 | **$71** | $11,980 / $18,768 | 30% / 29% | 16% / 14% |
| Jan-Dec 2026, all three | $2,623 | **$1,388** | $1,321 / $3,261 | 83% / 58% | 80% / 44% |
| Oct 2021-Dec 2025, EMA alone | $110 | $65 | $11,088 / $12,040 | 28% / 30% | 13% / 11% |
| Jan-Dec 2026, EMA alone | $1,238 | $813 | $1,566 / $2,283 | 73% / 53% | 61% / 32% |

One single start or fill in 2021-25 gave anything from -$333 to $405 a month. Eval odds use every session as a start, so they overlap: compare them, don't bank on them.
Shift-proof is a yardstick. One account cannot trade five candle sets.

## How it was measured without 1-minute bars
There are only 5-minute bars before 2026. Each old candle was filled with the inner path of a real 2026 candle of the same shape, stretched to its exact open, high, low and close, then the candles were cut 1-4 minutes later (5 fills x 4 starts).
First it had to pass on 2026, where the true minutes are known. **It passed:**

| R a trade before costs, shifted, 2026 | True minutes | Filled minutes | Allowed miss |
|---|---|---|---|
| ATLAS | 0.35 | 0.32 | 0.12 |
| EMA | 0.44 | 0.35 | 0.25 |
| MACD | 0.56 | 0.74 | 0.25 |
| S/R | -0.03 | -0.06 | 0.25 |

## How much of each member is the clock
| R a trade before costs, 2021-25 | Normal | Shifted | Kept | 90% range of the gap |
|---|---|---|---|---|
| EMA | 0.11 | 0.09 | 85% (robust) | -0.08 to 0.11: no real gap |
| MACD | 0.18 | 0.04 | 23% (mostly luck or clock) | -0.02 to 0.30: likely, not proven |
| S/R | 0.12 | -0.01 | nothing | 0.02 to 0.23: a real gap |
| **ATLAS** | **0.14** | **0.07** | **48% (partly)** | **0.00 to 0.15: borderline** |

- After costs the shifted ATLAS made 0.00R a trade in 2021-25 (90% range -0.06 to 0.07) and 0.28R in 2026 (0.07 to 0.51).
- **S/R needs clock candles in both eras.** Shift them and it has nothing, in 2021-25 as in 2026. That could be real (traders watch clock candles) or luck: 0.12R on normal candles is thin either way.
- **EMA is the honest member.** It does not care about the clock in 2021-25, but it earned little then: 0.04R after costs.
- **2026 is a different kind of year, not only tuning.** Shifted candles still made far more in 2026 than in 2021-25. Nobody can say if 2027 will be like it.

## Bigger candles say nothing useful
On 10 and 15-minute candles ATLAS loses its edge before any shift (-0.04R and -0.07R in 2021-25). The rules only work on 5-minute candles, so there is no kept share to quote. That narrowness is a small warning by itself.

## What it cannot prove
- The filled minutes are borrowed from 2026, not true. Their miss on 2026 (0.03R for ATLAS, up to 0.18R for a member) is not small next to a 0.07R gap. True 1-minute history from the PC would settle it:
  `build.py true` is the same cut on true minutes; point `true_minutes()` at the new file.
- The rules were chosen on data that includes 2021-25 and part of 2026, so even the normal column is a little flattered.

## What follows
1. Judge ATLAS as "$70 a month in a dull market, about $1,400 in one like 2026", not $2,600. This replaces the $250 to $1,000 guess in the s-es report.
2. The next thing worth knowing is how to tell the two kinds of market apart early (s-decay's monitor, s-rangegate).
3. No card, no live change. Count: 25 looks at one unchanged rule set.
