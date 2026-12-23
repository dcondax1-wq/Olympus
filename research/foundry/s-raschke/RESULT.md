# s-raschke (wave 3, night 12-23): RESULT: 0 STRONG, 0 WATCH, 7 FAIL

PREREG c256e589 (committed before any run). 21 variants (7 rules x main + 2 neighbours) + 7 ES runs. $250 risk a trade,
size follows the stop (measured from the real fill), $1.90 + 1 tick every fill. Re-run: `python -X utf8 research/foundry/s-raschke/run.py`.

**In plain words:** none of the 7 Raschke / Connors rules makes money reliably. None is positive in all 4 periods, every placebo
p is 0.055 or higher (random entries do about as well), and every DSR is under 0.17 (the bar is 0.95). Nothing goes to the owner.

| id | rule | trades/wk | $/month 2021-25 / 26H1 / Jul-Oct / FRESH | PF 2021-25 | max DD 21-25 | ES Apr-Dec 25 | 50K pass (days) | prop | why it fails |
|---|---|---|---|---|---|---|---|---|---|
| F1 | 3-10 First Cross 15m | 2.2 | -42 / +148 / +660 / +367 | 0.96 | $6,555 | -$3,545 | 17% (65 d) | fits MFFU | loses 2021-25, both neighbours lose 2021-25, ES loses, placebo 0.11 / 0.23 |
| F2 | 3-10 First Cross 60m | 0.5 | +2 / -106 / +295 / +816 | 1.01 | $1,237 | -$63 | 0% | fits MFFU | flat 2021-25, loses 2026 H1, neighbours lose |
| T1i | Taylor buy/short day, day-flat | 0.9 | +114 / -784 / -507 / +125 | 1.18 | $6,989 | -$1,933 | 17% (53 d) | fits MFFU | loses both 2026 halves, neighbour 1-day -$21.7k |
| H1 | Holy Grail 60m | 0.06 | +38 / -47 / +29 / -195 | 4.53 | $307 | -$183 | 0.5% | fits MFFU | 16 trades in 5 years; loses 26H1 + FRESH |
| S1 | Turtle Soup daily, held 4 days | 0.3 | +11 / -397 / -335 / -390 | 1.04 | $4,872 | +$3,953 | 13% | overnight: no MFFU account | loses every 2026 period, neighbours lose |
| T1 | Taylor cycle, held to sell day | 0.9 | -139 / -997 / -116 / +2,052 | 0.83 | $15,968 | +$5,650 | 16% | overnight: no MFFU account | loses 3 of 4 periods |
| S2 | Turtle Soup +1 daily, held | 0.1 | -40 / 0 / -800 / +265 | 0.56 | $3,654 | -$1,065 | 0.6% | overnight: no MFFU account | loses 2021-25 |

Closest 3: **F1** (2026 positive in all three windows, +$1,175/month combined Jul-Dec, but -$2.1k over 2021-25 and ES -$3.5k: a 2026-only fit,
the LIT trap again), **F2** (positive 3 of 4 but $2/month over 5 years), **T1i** (+$5.8k 2021-25 but -$6.5k in 2026).
Correlation with live LIT/ATLAS days: all |r| < 0.05.

Skipped as already rejected (PREREG table): Turtle Soup / TS+1 day-flat, 80-20, Momentum Pinball, Holy Grail 15m + daily, ADX Gapper,
Anti, Raschke trend day, Connors RSI(2) / 3-day / Double 7s. Not tested: 2-period ROC pivot (exact published rule not verifiable here).

Implementation note: the first smoke run sized from the trigger price while fills come at the next 5m bar's open (one trade had 23 micros on a
31-pt stop). Fixed before the judged run: size = $250 / (fill-bar open - stop). No rule or parameter changed.
Full table with neighbours: results.md; every number: results.json; per-trade files: trades_*.csv.
