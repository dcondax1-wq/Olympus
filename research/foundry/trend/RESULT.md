# Foundry lane TREND AND INTRADAY MOMENTUM: result (2026-12-21, branch day-1221-f-trend)

**0 survivors.** The best-known trend / momentum rules make no reliable money on NQ futures as day trades.
PREREG committed first: f9bf2e17. Nothing was changed after a run. 24 variants run (6 rules x main + 2 neighbours on NQ, + 6 ES mains).

## Plain words
- 7 famous ones were already tested and rejected on the same data, so they were NOT re-run (list below): Gao intraday momentum,
  late-day / close momentum, time-series momentum, Turtle, Donchian, 9/21 EMA pullback, Zarattini noise-area.
- 6 not tested before were run: Holy Grail (15m and daily), ADX Gapper, Momentum Pinball, Raschke trend day after the first hour,
  Elder Triple Screen. All fail.
- Closest: **N4 trend day after the first hour** (+$6,978 per micro over 5 years, ~0.7 trades a week). It lost Jan-Jun 2026
  (PF 0.89), the time placebo is p 0.07 (not significant), deflated Sharpe 0.46, ES lost, and the tighter neighbour lost 2021-25.
  It is the same idea as the 2026-12-15 opening-drive (ODR) lead; nothing new.
- Elder Triple Screen trades 7 a week and makes +$7,138 in 2021-25 but 68% of it is one month (2022), and it loses the fresh
  window (-$2,255) and ES (-$3,110).

## Numbers (1 micro, $1.90 + 1 tick a fill; periods 2021-10..2025-12 / 2026 H1 / 2026 Jul 1-Oct 16 / fresh Oct 17-Dec 17)
| id | rule (source) | trades/wk | PF | net $ | p side / time | DSR (n=24) | ES Apr-Dec 2025 | neighbours 2021-25 | 50K / 25K pass in 40 days | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| N1 | Holy Grail 15m (Connors & Raschke 1995) | 0.2 | 1.09 / 0.31 / 2.91 / 0.64 | +249 / -966 / +390 / -69 | 0.55 / 0.55 | 0.01 | +363 (5 tr) | +33 / +929 | 0% / 0% | FAIL |
| N1d | Holy Grail daily, day-flat (same) | 0.01 | 0.22 / - / - / - | -523 / 0 / 0 / 0 | 1.0 / 0.85 | 0.00 | 0 trades | -204 / -143 | 0% / 0% | FAIL |
| N2 | ADX Gapper (same) | 0.1-0.5 | 0.84 / 0.05 / 0.00 / 1.04 | -441 / -909 / -351 / +41 | 0.70 / 0.93 | 0.00 | -11 (1 tr) | -1,130 / +225 | 0% / 2% | FAIL |
| N3 | Momentum Pinball (same) | 0.3-0.6 | 0.91 / 0.50 / 1.77 / 0.21 | -1,065 / -761 / +409 / -400 | 0.59 / 0.75 | 0.01 | -764 | -909 / +2,128 | 0% / 0% | FAIL |
| N4 | Trend day after the first hour (Raschke) | 0.7 | 1.21 / 0.89 / 6.47 / inf | +2,984 / -263 / +2,011 / +2,246 | **0.015** / 0.070 | 0.46 | -246 | -272 / +4,457 | 0% / 0% | FAIL |
| N5 | Elder Triple Screen intraday (Elder 1993) | 7.2 | 1.07 / 1.01 / 1.08 / 0.75 | +7,138 / +166 / +618 / -2,255 | 0.20 / 0.11 | 0.09 | -3,110 | +4,692 / +8,635 | 26% / 25% | FAIL |

Max drawdown 2021-25 (1 micro): N1 $1,266, N2 $1,224, N3 $2,791, N4 $2,429, N5 $6,454. Correlation with live LIT / ATLAS days:
all within +/-0.07. Biggest month share: N4 23%, N5 68%. Full table: `results.md`; every field: `results.json`; trades `trades_*.csv`.
Eval odds at $250 risk a trade (size follows the stop): no rule passes a 50K or 25K eval inside 40 trading days more than 26% of
the time (N5, which then fails on drawdown the rest); N4's "100% 50K" is after a median 1,007 trading days = useless.

## Already rejected, not re-run (rule 3)
T01 Gao-Han-Li-Zhou (2018) first half-hour -> last half-hour: 2026-11-17 (wrong sign), 2026-12-07 V6, 2026-12-15 IMOM.
T02 Baltussen et al. (2021) late-day momentum: 2026-12-07 V4/V5, 2026-11-24 pro edges. T03 Moskowitz-Ooi-Pedersen TSMOM:
2026-11-17, 2026-12-07 V7. T04 Faith Turtle 20/55: 2026-12-07 V1/V2. T05 Donchian 20/10 5m + 1h: 2026-11-23, 2026-12-07 V3.
T06 9/21 EMA pullback: 2026-11-23. T07 Zarattini noise-area: 2026-10-26, 2026-12-17 C06.
The 1-minute history does not change these tests (30-minute / daily / 1h signals, market fills).

## Honest limits
- Stop-order entries fill at the next 5m open after the price trades through (no stop fill on 5m bars). On a breakout that is
  usually worse than a real stop fill, so N1/N1d/N2/N3/N5 are slightly pessimistic. The 1-minute history fixes most of it.
- ES 5m exists only from 2025-04-14: the ES check is Apr-Dec 2025 (N1/N1d/N2 have 0-5 ES trades: no information).
- The Holy Grail's "ADX > 30 and rising, then a touch of the 20 EMA" is rare on NQ (51 trades in 5 years on 15m, 3 on daily).

## Re-run on the PC's new data
`python -X utf8 research/foundry/trend/run_trend.py` (or `--data <folder>` to point the harness at the new history).
`--md --evals` rebuilds the tables and eval odds from the saved trades without re-running.
