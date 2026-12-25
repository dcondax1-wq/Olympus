# d-itch: do the stocks inside NQ tell us what NQ does next?

**No, not in a way we can trade.** Buying in the 15 biggest stocks explains the NQ bar that is closing right now very well, but on these days it
told us nothing we could see about the next 5 or 15 minutes. Inside a few seconds there are real but tiny links, worth about 11 cents at most on
one MNQ against $2.90 of cost. A model that traded them lost on all 9 days (about -$778 a day per MNQ). QQQ usually moves before the stocks, not after.
Money meaning: do not pay for stock depth data, and do not add a stock-flow filter to the strategies. Nothing here changes a live rule.

Best grade in this lane: C. Nine days is context and mechanics, not proof.

## What was tested
12 free full days from Nasdaq (every order in QQQ and 15 big names) were rebuilt second by second. The questions were written first
(`PREREG.md`). Two days set the weights (Nov 28, Dec 8 2025). One look at 9 test days: Dec 9, 10, 11, 12, 16, 17, 18 2025, May 15 and 18 2026.
Planned were 10: **Jun 12 2026 landed 33 seconds after the written cut-off**, so it counts in no test and is shown apart as a hold-out day.
74 tests run; 8 are description only (1 minute bars, now 2 days) and 2 could not give a p value, so 64 went into the check for many tests.
10 passed: 6 tiny links in QQQ inside 5 seconds, and 4 that say "worse" (2 forecasts and 2 money rules).

| question | answer | number (9 test days) | hold-out day |
|---|---|---|---|
| Stock buying and NQ, same 5 min | strong | rank corr 0.80 (0.69 to 0.86) | 0.55 |
| Stock buying, NQ next 5 min | nothing seen | +0.006, p 0.68 | -0.065 |
| Stock buying, NQ next 15 min | nothing seen | -0.043, p 0.34 | -0.198 |
| Basket ahead of QQQ, next 1 s | tiny, gone 1 s later | +0.023, p 0.0005, $0.08 | -0.018 |
| QQQ book leaning, next 1 s | tiny, gone 1 s later | +0.015, p 0.0004, $0.09 | +0.030 |
| Stock burst, next 5 s | tiny give-back | -0.022, p 0.002, $0.11 | -0.061 |
| Stock buying, QQQ next 30 s | fails the check | +0.019, p 0.057, about $1.00 | -0.016 |
| Do stocks add to QQQ's own tape? | no, at 6 of 6 horizons | R2 change +0.00006 to -0.041 | same |
| Trade it, hold 30 s | loses | $0.06 before, -$2.84 after cost, 2,467 trades | -$4.66 |
| Trade it, 30 s to 15 min | 8 of 8 rules lose | -$2.84 to -$9.56 a trade | 6 of 8 lose |
| Who moves first (0.1 s steps) | QQQ | 0.172 QQQ first, 0.024 stocks first | 0.191 / 0.065 |
| New 30 min high/low without stock flow | too rare to judge | 3 of 131 | 1 of 10 |

The two money rules that won on the hold-out day had 39 and 17 trades, and both lost over the 9 test days.
$ figures = QQQ's move put on 1 MNQ (about $5.50 per basis point), as if NQ moved the same. They are a size check, not an NQ result.

## Limits
- Smallest link we would catch 4 times in 5: rank corr about 0.05 for NQ's next 5 min, 0.13 for its next 15 min; about 0.11 and 0.15 in QQQ. A weaker one could still hide.
- Nasdaq's own book only; other exchanges are not in it. About 19% of the stocks' volume there traded against hidden orders (QQQ 3%).
- "QQQ first" is partly mechanical: a stock quoted in coarser steps updates its price later. It is an average, not a rule for every move.
- No NQ ticks on these days, so the seconds results are about QQQ. NQ itself was tested on 5 minute bars.
- The model learned on 2 days, one of them a half day, so "stocks add nothing" is a statement about this simple model.
- Seven of the 9 test days sit in two December weeks (Fed, jobs and CPI days among them). The stock list is the late-2025 top names.
- Placebo (flow of one day against returns of another): average |t| 0.4 to 1.3, as luck should give; the largest of 96 was 3.5.

## Checks
Clock: QQQ against NQ 5 minute bars 0.998 or better at zero shift on all 11 days. Parser: 0 unmatched orders and 0 crossed books on all 12 days
(`DATA_CHECK.md`). `smoke.py` plants a known signal and finds it, and finds nothing in an empty one.

Re-run: `python fetch.py DAYS`, `python analyze.py DAYS`, `python export.py DAYS`. Code: `itch.cpp`, `fetch.py`, `analyze.py`, `export.py`, `smoke.py`.
Statistics only: `stats.json`, `tests.csv`, `holdout.json`. No market records are in this folder. Source: Nasdaq's public ITCH sample files, https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/
