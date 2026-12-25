# d-nqbook: the NQ order book, order by order, on one real day (Mon 2026-08-24)

**In plain words.** We rebuilt every order of a full NQ day and the rebuild is right (checks below). What it says: the book you see is mostly
machines placing 1 contract and pulling it again within a blink (half of all US-day orders live under 0.04 seconds, 94% never trade). What the book
shows does predict the next tick, but that is over in about a tenth of a second and is worth 5 cents of a point ($0.11 on a micro), while a round trip costs
us about 1.6 points ($3.20). **None of the 10 book and flow signals we tested paid its costs within 1 minute at our speed, and none of the 48 tests
survives the correction for having asked 48 questions.** "Absorption" as taught (a big seller holds the price, so fade it) did not show up: when 50+ contracts
traded into one price that was still standing, price went back only 28% of the time. The useful part is stops: triggered stop orders can be recognised in this data,
they are 4% of the day's volume but 28% of what trades beyond a 15-minute high or low, and small ones filled close to the last price. **What it means in $:** do not
pay for or build anything that needs the visible book to time entries by the second; the money is in fewer, larger moves and in not paying the spread.
**One day describes how the machine works. It never proves an edge, and it cannot fully rule one out either.**

## Is the rebuilt book right?
| check | result |
|---|---|
| first print of each trade order at the rebuilt best price | 322,973 of 323,103 (99.96%) |
| filled resting orders found, at the right price | 475,651 of 475,662 |
| fills in first-in first-out order | 472,948 of 475,661 (99.4%) |
| book crossed at the end of an event | 0 of 20,302,567 |
| second, separately written replay at 5 clock times (best price, sizes, 10-point depth) | 5 of 5 identical |
| our own 5-minute bars of that day (contract-roll shift 571.5 removed) | 276 bars: every high and low equal, volume within 0.04% |
| buyer or seller side, against our own tick-made 5-minute bars of that day (204 bars in common) | buy and sell volume each equal within 0.001%, delta correlation 0.99994 |

## What the book looks like (points; one side of the book)
| New York time | spread | contracts within 2.5 pts | within 10 pts | traded / min | orders pulled / min | taking 10 / 50 costs (from the middle) |
|---|---|---|---|---|---|---|
| 18:00-03:00 | 1.30 | 22 | 100 | 133 | 3,185 | 1.26 / 3.44 |
| 03:00-08:30 | 1.09 | 23 | 100 | 116 | 3,087 | 1.14 / 3.22 |
| 08:30-09:30 | 0.88 | 25 | 101 | 218 | 4,438 | 0.98 / 3.03 |
| 09:30-10:00 | 0.76 | 32 | 143 | 2,862 | 37,193 | 0.82 / 2.31 |
| 10:00-11:30 | 0.67 | 44 | 195 | 1,199 | 17,231 | 0.68 / 1.80 |
| 11:30-14:00 | 0.61 | 51 | 219 | 690 | 8,964 | 0.60 / 1.57 |
| 14:00-15:30 | 0.57 | 58 | 239 | 549 | 6,989 | 0.55 / 1.41 |
| 15:30-16:00 | 0.57 | 66 | 257 | 1,175 | 9,006 | 0.53 / 1.32 |

- The best price shows about **2 contracts**. The spread is 2 or 3 ticks 97% of the US day; 1 tick only 1.5%. The first minute is the thinnest (23 contracts
  within 2.5 points, spread 0.95), the last minute the thickest (100, spread 0.46). Busy minutes have a thinner book (r -0.56), not a thicker one.
- **Orders (US day, 5.25 million):** 98.8% are 1 contract. Life: median 0.04 s, 86% gone within a second, 1.5% live over a minute. 6.4% trade. Around the
  best prices 13 contracts are pulled for each one traded. Orders of 5 to 19 shown trade about half the time (47-57%), 1-lots 6%.
- **A price level is not a wall.** The best price stays the best for 3 ms (median). When it gives way, in 82% of cases nothing traded there at all: it was pulled.
- **Trades:** 76% of trade orders are 1 contract (half of the volume). 10+ contracts: 0.8% of orders, 9% of volume. Biggest: 553.
- **Icebergs** (the exchange's own kind: same order id refilled): 769 in the US day, only **2.3% of volume**. Typical: shows 1, fills 5; one in ten fills 24+;
  biggest 361. Half are done in 0.6 s. Icebergs run by a trader's own software get new ids and are invisible here, so this is a floor.
- **Round numbers:** a price ending in 00 or 50 holds 3.6 / 3.3 times the normal size for its distance, other 10s 2.4, 25 / 75 1.9, other 5s 1.6.

## How far buying moves price
| net buying | in 1 s | in 10 s | in 60 s |
|---|---|---|---|
| 10-25 | 1.2 pts | 1.3 | 0.1 |
| 25-50 | 2.1 | 2.7 | 1.8 |
| 50-100 | 2.8 | 4.9 | 4.5 |
| 100-200 | 5.0 | 5.6 | 8.9 |
| 200-400 | too few | 5.9 | 16.3 |

About **5 points per 100 net contracts**, at every speed from 1 second to 5 minutes. But trades explain only 20-28% of the move; changes in the resting orders
(order flow imbalance) explain 79% of the 1-second move, 63% at 10 s, 37% at 60 s, 11% at 5 min. Price moves mostly because quotes move, not because someone bought. All of this
is *while* it happens. A single order of 50+ contracts moves price 2.4 points at once and 3.1 after a second (91 cases).

## How long does a signal last?
In the first second (after the fact, 100 ms samples; half the spread is 0.31 points, round trip about 1.6):

| strongest signals | 5 ms | 50 ms | 100 ms | 1 s | 5 s |
|---|---|---|---|---|---|
| best-price imbalance | 0.014 | 0.038 | 0.043 | 0.054 | 0.054 (noise ±0.024) |
| 10-level imbalance | 0.006 | 0.016 | 0.021 | 0.054 | 0.113 (±0.067) |
| order flow of the last 100 ms | 0.00 | 0.00 | 0.01 | 0.00 | -0.04 (±0.02) |

Imbalance is real, and 80% of its one-second value is gone after 100 ms. Acting 1 second later there is nothing left: -0.04 points at 1 s, -0.07 at 5 s.

All ten signals at our speed (entry 1 s later, points, US day; ± = one standard error; costs measured: real spread + $1.90):

| signal, strongest tenth | 5 s | 60 s | 300 s | after costs 60 s / 300 s |
|---|---|---|---|---|
| best-price imbalance | -0.07 ±0.04 | -0.15 ±0.15 | +0.64 ±0.31 | -1.7 / -0.9 |
| 10-level imbalance | +0.04 ±0.07 | +0.94 ±0.52 | +3.69 ±1.50 | -0.6 / +2.1 |
| order flow imbalance 10 s | +0.21 ±0.23 | +1.31 ±1.05 | +3.40 ±2.51 | -0.3 / +1.8 |
| signed trades 1 s | -0.10 ±0.07 | -0.22 ±0.28 | -0.09 ±0.56 | -1.8 / -1.7 |
| signed trades 10 s | +0.12 ±0.14 | -0.94 ±0.50 | -0.18 ±1.47 | -2.5 / -1.8 |
| signed trades 60 s | -0.22 ±0.07 | -2.08 ±1.03 | +3.75 ±2.51 | -3.7 / +2.2 |
| large orders 10 s | -0.16 ±0.10 | -1.00 ±0.69 | +0.78 ±1.92 | -2.6 / -0.8 |
| triggered stops 10 s | +0.10 ±0.13 | +0.11 ±0.69 | -1.15 ±1.19 | -1.5 / -2.7 |
| pulled orders 10 s | +0.25 ±0.22 | +0.38 ±1.33 | -1.44 ±3.13 | -1.2 / -3.0 |
| iceberg refills 60 s | +0.09 ±0.09 | +1.49 ±0.81 | +3.32 ±2.73 | -0.1 / +1.8 |

- The four positive 5-minute numbers are **not** a find: none survives the correction (best corrected p in the whole set 0.19), and the overnight hours of the same session do not repeat
  them (10-level imbalance -0.6 ±0.8, order flow -0.3 ±0.7, iceberg +0.4 ±1.7, trades +1.2 ±1.2). 10 and 15 minute numbers are larger and noisier still (in `stats_signals.json`).
- Turned around, "fade the last minute's flow" made at most 2.1 points before about 1.6 of costs, p 0.04 uncorrected, mostly in the morning. Not a find.

## 20-point moves
- 30 in the US day (20 points inside 60 seconds, 5 quiet minutes between), 15 of them before 11:00. The typical one took the whole minute: they were not explosions.
- **Before the start nothing stands out:** depth, spread and pulled orders in the last 60 seconds sit within a few percent of the previous 5 minutes for most of the windows
  (28 moves). The start is only known afterwards. There is no visible "book empties first" warning.
- **The fair question, at the 8-point mark:** 540 times price had moved 8 points in a minute; 67% went on to 20 before giving 8 back, a coin with the same distances gives 69%.
  None of 8 facts (volume, buying share, stops, spread, depth ahead, depth behind, speed, pulled orders) told the two apart after correction. Best: more stops in the move (0.557, 0.5 = useless).
- **After the 20 points:** price on average came back 3.7 points in 1 minute and 11.5 in 5 minutes (30 cases, p 0.09 and 0.22 uncorrected: noise so far). Chasing lost 13 points a trade after costs
  on this day. A lead for years of bars, not a rule.

## What absorption really looks like
- One price taking 20+ contracts while it stays best: 250 times in the day; 50+: 50 times. 82% of what they absorbed was **already shown** when the price became best, 16% came from
  iceberg refills, 1% from new orders. They live 8 ms (median).
- **They mostly break:** 70% of the 20+ levels and 82% of the 50+ levels end with price going through.
- If the level still stood when the 20th contract traded, price went back 4 points before going 4 through in 46% of 162 cases; at 50 contracts 28% of 25 (p 0.02, 0.34 corrected). Coin = 50%.
- "Heavy buying, price does not move" over a minute: only 18 cases. Fading it: +5.4 points at 60 s, p 0.61. Nothing to say from one day.
- A 20+ contract order appearing within 2.5 points of the price: 149 cases, no direction afterwards (p 0.48 / 0.74).

## Stops (new for us)
The order id is a clock: ids are handed out in time order. An aggressive order with an old id that was never in the visible book is, almost surely, a triggered stop. It fits: 56% of them trade at a fresh
one-minute extreme against 8.5% of all other orders. This is an inference, the file has no "stop" label.
- 8,357 triggered stops, 15,538 contracts, **4.1% of US-day volume**, but **28%** of the volume beyond a 15-minute high or low (25% for 5 minutes).
- Half were placed in the last 39 seconds, three quarters in the last 2.5 minutes, one in ten over 8 minutes before. Most stops in NQ are short-term trailing orders, not "retail stops under yesterday's low".
- Beyond a 15-minute extreme they fire at a median 1.25 points past it, three quarters within 2.5, nine in ten within 6.75.
- 15-minute high / low sweeps: 30. In the first 5 seconds stops are 19% of the with-move volume, over a minute 7%. Overshoot in 5 minutes: median 11 points, a quarter over 22. Half were back inside after 5 minutes: no better than a coin.
- After a burst of 10+ stop contracts in a second (151 times) price has no direction (p 0.45 / 0.51).
- **Fill quality:** a 1-lot stop filled 0.13 points beyond the last trade before it (95% within 1 tick, worst 1.0 point). 20+ lots: 1.28 on average, worst 8. The true cost from the trigger price can
  only be equal or higher, because the last trade is at or past the trigger. So 1 tick of stop slippage is about right for a small order in the NQ book on a day like this; MNQ has its own book (lane d-fills).

## What we do with this
1. No tool, bot or purchase that times entries by the visible NQ book. Best-price imbalance is worth a thirtieth of the cost; nothing else in the book paid its cost within a minute.
2. Do not read a big size on the screen as support: on this day heavy levels mostly broke. The waiting absorption and DOM rules (S02, S07, S08) stay frozen as agreed; expect little from them.
3. Flow describes the move it is in (100 contracts = 5 points). That fits what we knew on 5-minute bars (r +0.47 same bar, -0.02 next bar).
4. Worth a real test with more days: fade after 20 points in a minute (can be tested on NQ 1-minute bars; not run here; check old fade tests first), and stop share beyond a level (needs order-level days).
5. More days would settle it quickly *if* they behave like this one: to see a 1.6-point effect (break-even), 1 to 6 days for the 60-second signals, 1 to 30 for the 5-minute ones. The seller offers a free week by email code (owner's hands)
   and 4 weeks for $49. **Not recommended to buy now:** the 60-second numbers are already below cost.

## Method, limits, honesty
- NQU6 only. `PREREG.md` was pushed (9ba851d3) before any outcome was looked at. 48 tests, all in `stats_signals.json` with raw and corrected (Benjamini-Hochberg over 48) p; 6 have raw p < 0.05, 2.4 expected by luck. `tests.csv` also lists every other number we looked at, with p left blank.
- After the fact, no p value claimed: millisecond decay, overnight / morning / afternoon split, 15-minute sweeps, stop slippage by size, supply of heavy levels, share of "through" levels with no trade.
- Small choices not spelled out in the plan: absorption counts only levels still standing at the end of the event that crossed V, and its two 4-point barriers are measured from the mid price at the next full second; event tests flip the
  sign of whole blocks, a stricter version of the planned event flip; "with it" returns stop at 16:00.
- **Changed after the first look** (z-skeptic's advice): 30-minute blocks were added to the planned 5-minute ones, because neighbouring 5-minute blocks share a 300 s move. One day has only 13 such blocks, so they were sometimes *kinder*, not stricter; we therefore
  report the larger p and the larger error bar of the two. Both are in the stats file. No conclusion changed.
- Prices here are the contract's real prices, so the round-number result is not touched by the roll shift in `data/`.
- The millisecond table picks its strongest tenth from the whole day (fine for describing, not tradable as shown).
- One Monday in August with a 295-point first half hour. Spread and depth on other days will differ.
- Rerun: `./run.sh <folder outside the repo>` (about 30 seconds after the download), `./run.sh --smoke` (10 seconds). License: results may be published, raw records may not; only statistics are committed.
