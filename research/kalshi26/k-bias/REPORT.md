# k-bias: which Kalshi questions are badly priced?

Written by `report.py`, 2026-12-26T23:32Z. Paper study. Rules set first in `PREREG.md`. Profit is after the real ask, the next hour's price if worse, and the fee.

## In plain words
- Prices read: 527 older markets to pick from, 744 newer ones to check (1904 + 3049 possible bets).
- 531 price / time / kind cells exist, 29 had enough bets to count. The luck bar for that many looks is t 2.92. **0 passed, 0 held on the newer part.**
- With made-up results and no edge at all, the best of these cells still reaches t 1.42 in a normal run and 2.39 in 1 of 20.
- 14 of 29 cells made money on the older part, 7 of those did again on the newer part (10+ bets).

## Best cells, older part and then the newer part
| Bet | Older (pick) | Newer (check, read once) | |
|---|---|---|---|
| say: other, first hour with a real book, buy NO, all prices | +15.2c (+26% per $1, +8% to +44%), n 47, 28 events, t 2.42 | -4.1c (-7% per $1, -21% to +6%), n 277, 19 events, t -1.01 | luck range |
| say: all four, first hour with a real book, buy NO, 25-50c | +14.5c (+37% per $1, +4% to +69%), n 52, 44 events, t 2.18 | +0.9c (+2% per $1, -23% to +28%), n 147, 30 events, t 0.14 | luck range |
| say: sports broadcast, first hour with a real book, buy NO, all prices | +12.9c (+22% per $1, +1% to +42%), n 48, 28 events, t 2.11 | no bets | luck range |
| say: all four, 12 PM NY on the day in its name, buy NO, all prices | +10.9c (+22% per $1, +2% to +41%), n 64, 39 events, t 2.07 | +7.2c (+12% per $1, -3% to +31%), n 73, 5 events, t 0.93 | luck range |
| say: all four, first hour with a real book, buy NO, all prices | +6.0c (+11% per $1, -0% to +21%), n 204, 115 events, t 1.94 | -1.8c (-3% per $1, -14% to +7%), n 568, 33 events, t -0.53 | luck range |
| entertainment, 1 day after it opened, buy NO, all prices | +11.1c (+21% per $1, -8% to +40%), n 83, 16 events, t 1.81 | +13.5c (+22% per $1, +4% to +49%), n 31, 5 events, t 2.12 | luck range |
| word record says 5c+ cheap, first hour with a real book, buy NO | +11.0c (+23% per $1, -3% to +50%), n 46, 37 events, t 1.69 | +3.5c (+8% per $1, -20% to +35%), n 78, 18 events, t 0.44 | luck range |
| entertainment, first hour with a real book, buy NO, 25-50c | +15.4c (+42% per $1, -8% to +96%), n 42, 12 events, t 1.53 | +60.1c (+151% per $1, +138% to +161%), n 13, 3 events, t 4.5 | luck range |
| entertainment, first hour with a real book, buy NO, all prices | +6.2c (+12% per $1, -7% to +32%), n 152, 16 events, t 1.18 | +22.8c (+43% per $1, +11% to +73%), n 58, 6 events, t 3.01 | luck range |
| say: all four, 7 PM NY on the day in its name, buy NO, all prices | +4.9c (+7% per $1, -8% to +23%), n 54, 33 events, t 0.91 | -4.9c (-8% per $1, -39% to +9%), n 69, 8 events, t -0.66 | luck range |
| say: all four, 4 PM NY on the day in its name, buy NO, all prices | +3.9c (+7% per $1, -10% to +23%), n 71, 44 events, t 0.8 | -0.4c (-1% per $1, -22% to +16%), n 208, 15 events, t -0.07 | luck range |
| say: all four, 8 AM NY on the day in its name, buy NO, all prices | +3.9c (+7% per $1, -11% to +23%), n 63, 43 events, t 0.74 | -0.4c (-1% per $1, -23% to +23%), n 209, 14 events, t -0.05 | luck range |

## The one near miss, read a third time
Film review scores (KXRT): buy NO in the first hour with a real book. It was noticed after both parts were read, so only new data counts: older films, none seen before.

| Side | Older films (closed before Nov 5) |
|---|---|
| NO | -1.7c (-4% per $1, -22% to +15%), n 124, 64 events, t -0.38 |
| YES | -3.8c (-6% per $1, -22% to +8%), n 123, 64 events, t -0.79 |

It does not hold: the range includes a loss. Dropped.

## The word's own record
20,689 listed words in 941 speeches and broadcasts (results only, no prices needed).

| Said in earlier events of the same series | Times | Said again |
|---|---|---|
| 0-20% | 2,615 | 15% |
| 20-40% | 2,817 | 32% |
| 40-60% | 3,232 | 50% |
| 60-80% | 2,230 | 61% |
| 80-100% | 1,327 | 79% |

And betting on that record at the real price:

| Bet | Older | Newer |
|---|---|---|
| word record says 5c+ cheap, first hour with a real book, buy NO | +11.0c (+23% per $1, -3% to +50%), n 46, 37 events, t 1.69 | +3.5c (+8% per $1, -20% to +35%), n 78, 18 events, t 0.44 |

## Price against what happened (first quote of each market)
| Kind | Price band | Older: price / happened | Newer: price / happened |
|---|---|---|---|
| entertainment | 0-10c | 5% / 4% (n 27, 12 events) | 4% / 0% (n 29, 6 events) |
| entertainment | 10-25c | 17% / 10% (n 21, 11 events) | - |
| entertainment | 25-50c | 38% / 33% (n 42, 14 events) | - |
| entertainment | 50-75c | 64% / 43% (n 35, 12 events) | - |
| entertainment | 75-90c | 81% / 74% (n 23, 10 events) | - |
| say: other | 0-10c | - | 6% / 4% (n 24, 12 events) |
| say: other | 10-25c | - | 18% / 26% (n 62, 19 events) |
| say: other | 25-50c | 34% / 12% (n 16, 12 events) | 38% / 42% (n 71, 19 events) |
| say: other | 50-75c | - | 63% / 64% (n 76, 19 events) |
| say: other | 75-90c | - | 83% / 73% (n 37, 17 events) |
| say: politics | 0-10c | - | 5% / 15% (n 20, 7 events) |
| say: politics | 10-25c | 18% / 16% (n 19, 17 events) | 17% / 19% (n 79, 14 events) |
| say: politics | 25-50c | 36% / 39% (n 33, 25 events) | 36% / 38% (n 100, 13 events) |
| say: politics | 50-75c | 60% / 50% (n 32, 27 events) | 62% / 49% (n 74, 12 events) |
| say: politics | 75-90c | 81% / 81% (n 16, 14 events) | 82% / 68% (n 22, 10 events) |
| say: sports broadcast | 25-50c | 40% / 25% (n 16, 15 events) | - |
| science and tech | 0-10c | 4% / 0% (n 15, 6 events) | - |

## Buying every "say" market blindly
| Side | Older | Newer |
|---|---|---|
| YES | -11.5c (-25% per $1, -38% to -10%), n 551, 117 events, t -3.45 | -4.8c (-10% per $1, -23% to +4%), n 1367, 33 events, t -1.4 |
| NO | +5.8c (+10% per $1, -2% to +21%), n 553, 115 events, t 1.75 | -0.9c (-1% per $1, -14% to +10%), n 1344, 33 events, t -0.24 |

## What this cannot tell
- The older "say" prices are a random sample, not all: one request buys one market and ten lanes share two requests a second. 47 events stand behind the best cell.
- Hourly quotes show the best price, not how many contracts were on offer there.
- Blind quotes at several times of one market are the same bet again: that is why whole events, not bets, are the unit of luck.
- Earnings calls, politics, companies and science have too few priced markets here to judge.

## Run it again
`python listing.py; python candles.py; python candles.py say; python hist.py 420; python words.py; python study.py pick; python study.py check; python third.py fetch; python third.py read; python report.py`
