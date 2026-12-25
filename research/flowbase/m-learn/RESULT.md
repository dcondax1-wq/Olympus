# m-learn RESULT: what can a model learn from order flow? A little, nearly all of it already in the price, and not enough to pay

**Plain words:** we let three kinds of models study seven years of Bitcoin and Ether futures trades (about 6.7 billion prints, each with a known
buyer or seller side). They do learn something real: short moves tend to give a little back. But they learn it from price alone. Adding order flow made
them no better. Being right 57-59% of the time on their strongest calls still did not cover costs. On our 88 NQ sessions the best model showed a
faint trace of the same pattern, again without needing flow, and trading it would have lost **$2.09 per micro per trade** after costs. **What it means in $:
do not build a 5-minute order flow prediction bot. Nothing here changes LIT or ATLAS.**

Crypto numbers teach method. None of them is an NQ result. NQ sessions were used by earlier studies, so the NQ look is in-sample, grade C at most.

## 1. Skill (each year predicted only by models trained on earlier years; rank correlation with the next move, 0 = none)
| horizon | price only (trees) | price + flow (trees) | + every trade's size, sweeps (trees) | logistic, price + flow | neural net, price + flow | strongest 10%: right |
|---|---|---|---|---|---|---|
| 1 min | 0.085 | 0.086 | 0.090 | 0.079 | 0.084 | 59% |
| 5 min | 0.062 | 0.062 | 0.062 | 0.058 | 0.058 | 58% |
| 15 min | 0.065 | 0.065 | 0.066 | 0.061 | 0.061 | 58% |
| 60 min | 0.058 | 0.058 | 0.059 | 0.048 | 0.049 | 57% |

- All 12 price + flow models are positive in all 6 years and on both coins (kept by the pre-set rule, corrected p far below 0.05).
- **What flow adds: -0.001 to +0.001.** 0 of 8 price-vs-flow tests is kept: the one with corrected p < 0.05 (logistic, 5 min, +0.0007) is positive in only 4 of 6 years.
  Trade-level detail: one of 8 meets the letter of the rule (logistic, 5 min, +0.0007), too small to matter; the 1-minute tree gain (+0.0035) comes from 2021.
- The biggest single input is where price sits in the last hour's range (28% of the 5-minute tree model). Best flow input: 4%.

## 2. Per year, and does it fade?
| trees, price + flow | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to Nov) |
|---|---|---|---|---|---|---|
| 1 min | 0.106 | 0.098 | 0.134 | 0.069 | 0.057 | 0.049 |
| 5 min | 0.072 | 0.069 | 0.081 | 0.050 | 0.045 | 0.055 |
| 15 min | 0.067 | 0.066 | 0.084 | 0.062 | 0.049 | 0.062 |
| 60 min | 0.047 | 0.070 | 0.076 | 0.069 | 0.034 | 0.052 |
| last 5 min flow, price removed, next 5 min | -0.023 | -0.018 | -0.019 | -0.009 | -0.002 | +0.003 |

- The fastest skill halved. The slower ones wobble without a clear trend.
- The part of flow that price does not show (heavy buying was followed by a dip) went to zero by 2025-26.
- Model age hardly matters: 5-minute trees trained only to 2020 score 0.050 in 2026, trees trained to 2025 score 0.055.

## 3. Money (basis points a trade; 1 bp = 0.01%)
Real crypto cost = 11 bp a round trip. "MNQ-like" = a **what-if**: crypto charged the same share of its normal 5-minute move as MNQ charges ($1.90 + 1 tick a
fill = 1.45 points = 0.065 of a normal day-session 5-minute move), about 1.3 bp.

| trees, price + flow | before cost | 5 s late | after real cost | after MNQ-like cost | same, 2026 | price-only model, MNQ-like |
|---|---|---|---|---|---|---|
| 1 min, strongest 10% | 1.34 | 0.78 | -9.7 | +0.04 | -0.76 | +0.02 |
| 1 min, strongest 1% | 2.20 | 1.29 | -8.8 | +0.90 | -0.39 | +0.72 |
| 5 min, strongest 10% | 1.08 | 0.85 | -9.9 | -0.22 | -0.74 | -0.22 |
| 5 min, strongest 1% | 3.18 | 2.47 | -7.8 | +1.88 | +0.04 | +1.33 |
| 15 min, strongest 10% | 1.47 | 1.35 | -9.5 | +0.17 | -0.59 | +0.15 |
| 15 min, strongest 1% | 2.41 | 2.06 | -8.6 | +1.10 | +0.69 | +0.86 |
| 60 min, strongest 10% | 2.16 | 2.10 | -8.8 | +0.85 | +0.16 | +1.14 |
| 60 min, strongest 1% | 3.52 | 3.40 | -7.5 | +2.23 | -0.73 | +2.70 |

- **After real costs: 0 of 24 made money.**
- At the what-if cost, 3 of 24 meet the pre-set rule: trees at 1 and 5 min and the net at 1 min, strongest 1% only. In 2026 they made -0.39, +0.04 and -0.07 bp.
  The price-only trees get about 70-80% of the tree results. This is not proof of anything for NQ.
- A no-model rule ("fade the biggest 5-minute moves") loses at 5 minutes at the what-if cost (-0.1 to -0.6 bp).

## 4. The one NQ look (frozen and pushed first, commit 8f11794e; taken once)
Models trained on crypto to 2026-07-20, NQ 2026-07-23 .. 11-26, 88 sessions; 09-11 and 09-14 left out (contract change), as amended before the look.

| model | horizon | rank corr on NQ | p | strongest 10%: $ per micro a trade after $2.90 |
|---|---|---|---|---|
| **trees, price + flow (the pre-chosen one)** | 5 min | **0.014** | 0.033 | **-$2.09** (2,174 trades) |
| trees, price only | 5 min | 0.016 | 0.021 | -$2.44 |
| logistic, price + flow | 5 min | 0.015 | 0.020 | -$3.42 |
| trees, price + flow | 15 min | 0.011 | 0.17 | -$2.49 |
| trees, price + flow | 60 min | 0.001 | 0.45 | -$0.99 |

- The pre-chosen one clears both pre-set bars, narrowly (0.0139; 95% of 120 random-walk paths stay under 0.0125). Corrected for the 12 NQ tests: p 0.33.
- So: a trace of price reversal carries over, about a quarter of its crypto strength. Flow adds nothing. After costs it loses.
- **After the look** the captain sent a list of six Friday 15:55 bars with a wrong close (21 to 130 points off). Same frozen test with those bars repaired from
  `data/NQ_5m.csv` (`nq_fix.py`, `nq_look_repaired.json`): the pre-chosen model 0.0141, p 0.031, -$2.03 a trade. Nothing changes. The table shows the original look.
- Too small a sample for the longer horizons: only a rank correlation above 0.028 (15 min) or 0.048 (60 min) would have been visible 4 times in 5.

## 5. Checks
- Reversal confirmed by separate code on the raw files. Features do not change when the future is cut off (`smoke.py`).
- Labels shuffled by day: average 0.003, and 0.001 once the clock is broken too (42 runs; a real clock effect explains the difference); the real model scores 0.039. A
  feature allowed to peek ahead lights up (0.26). Flow against its own bar's move: +0.57 (the buy / sell sign is right).
- Random-walk dry run before the NQ look gave one false "pass" (t 3.0), so the bar was raised first (PREREG amendment 2).

## 6. Data and limits
- data.binance.vision, BTCUSDT and ETHUSDT perpetual futures, 2020-01 .. 2026-11. The monthly trade files miss whole days and repeat others: 1.8% (BTC) and
  1.0% (ETH) of minutes disagree with Binance's own minute bars. Those minutes are blanked in the trade-level inputs; price and flow come from the minute bars.
- No order book, so resting-order signals (seconds) are not covered. China futures not used (license unclear).
- The brief's NQ file holds 53 day files, not 91 sessions; the 110-day store on branch `night-1215-ofdata` was used.
- 180 rows in `tests.csv`: 88 pre-registered, 80 comparison rows (48 of them after the fact), 12 repeats of the NQ look with repaired bars. The MNQ-like cost is a scaling, not a quote. One seed for the net.

## Rerun
`python smoke.py` (seconds). Full: fetch klines and trades to `<scratch>/k`, `<scratch>/a` (`agg.c`), then `feats.py --rich`, `wf.py`, `stats.py`, `extra.py`, `transfer.py crypto`. The NQ look refuses to run twice.
