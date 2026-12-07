# TREND lane: time-series momentum, breakout and last-half-hour (paper research, 2026-12-07)
Result: **0 survivors out of 8.** All 8 variants were fixed in the script header before any run. Nothing was tuned or re-run.
Script: `trend_lane.py`, run with `python3 -B trend_lane.py [VARIANT]`. Raw numbers: `results_all.json`.
Setup: harness simulate on NQ 5m, 1 MNQ, 1 tick slippage on every fill plus $1.90 per round trip. One position at a time, max one
entry per side per day, flat 15:55 (V4-V6 exit at 16:00). Placebos: 200 direction runs plus 200 time runs. Deflated Sharpe uses n_variants=8.

| Variant | Trades/wk | PF 21-24 / 25 / 26H1 / 26H2 | Net $ 21-24 / 25 / 26H1 / 26H2 | ALL PF | ALL net $ | $/mo | Max DD $ | Worst year | p dir / p time | DSR |
|---|---|---|---|---|---|---|---|---|---|---|
| V1 Turtle 20-day (2N stop) | 1.12 | 0.85 / 0.65 / 1.63 / 3.79 | -3218 / -3550 / +2447 / +4597 | 1.01 | +276 | +4 | 7815 | 2025 -3550 | 0.42 / 0.96 | 0.08 |
| V2 Turtle 55-day | 0.73 | 0.78 / 0.58 / 2.64 / 9.64 | -3352 / -3302 / +2623 / +4316 | 1.01 | +286 | +5 | 7864 | 2022 -4333 | 0.38 / 0.83 | 0.08 |
| V3 Donchian 20 on 1h bars | 4.56 | 1.07 / 1.01 / 1.01 / 1.11 | +5099 / +230 / +131 / +1637 | 1.06 | +7098 | +115 | 5360 | 2024 -358 | 0.31 / 0.24 | 0.22 |
| V4 Baltussen (prior close to 15:30 sign, trade 15:30-16:00) | 4.70 | 0.97 / 0.62 / 0.86 / 0.77 | -837 / -4927 / -890 / -1364 | 0.84 | -8018 | -130 | 12236 | 2025 -4927 | 0.89 / 0.96 | 0.00 |
| V5 Baltussen, large-move days only | 1.97 | 1.10 / 0.69 / 0.80 / 0.34 | +1032 / -1439 / -676 / -1951 | 0.86 | -3034 | -49 | 6538 | 2026 -2626 | 0.68 / 0.76 | 0.00 |
| V6 Gao joint (r1 and r12 agree) | 2.53 | 0.87 / 0.71 / 1.40 / 0.70 | -1889 / -1724 / +924 / -1028 | 0.86 | -3717 | -60 | 5866 | 2025 -1724 | 0.75 / 0.74 | 0.00 |
| V7 TSMOM 12-1 + SMA 50/200 + overnight all agree, RTH hold | 2.02 | 0.98 / 0.71 / 1.14 / 1.04 | -652 / -6189 / +1738 / +440 | 0.94 | -4662 | -76 | 9311 | 2025 -6189 | 0.64 / 0.40 | 0.02 |
| V8 1h Keltner (EMA20 ± 2 ATR10) with SMA 50/200 | 1.12 | 1.10 / 0.61 / 0.76 / 1.13 | +1481 / -2729 / -959 / +295 | 0.93 | -1911 | -31 | 4703 | 2025 -2729 | 0.57 / 0.52 | 0.03 |

Survivor test: net > 0 and PF >= 1.15 in all 4 periods, both placebo p < 0.05, and DSR >= 0.95. No variant passes even the per-period part.

## What it says
- Daily Turtle breakouts (V1, V2) made all their money in 2026, with 2026 H2 PF 3.8 and 9.6. They lost 2021-24 and 2025.
  - This looks like the 2026 trend regime, not an edge.
  - Its time placebo is p 0.96: random days at the same clock time earn more.
  - Do not chase it.
- V3 (1h Donchian) is the only one positive in every period, but PF is only 1.01-1.11 and both placebo p are about 0.3.
  - It is a weak trend tilt that coin-flip sides nearly match.
  - The intraday Donchian 20/10 on 5m was already rejected (2026-11-23), and the 1h version does not rescue it.
- Last-half-hour momentum is dead on NQ futures in both its newer forms (V4-V6).
  - Gao r1-only was rejected 2026-11-17 for the wrong sign.
  - The Baltussen whole-day version and the joint r1+r12 version lose too; 2025 is the worst year.
- Daily-trend agreement (V7 TSMOM + 50/200 + overnight) does not survive.
  - 2025 alone is -$6,189 on 1 micro (the April tariff whipsaws).
  - 12-month TSMOM in day-trade form was already rejected; adding the agreement filters did not change that.
- Correlation of daily P&L with LIT / ATLAS is within ±0.04 for every variant. They would diversify if they made money, but none does.

## Not run and why (counted as 0)
- Plain overnight-to-intraday momentum (gap-and-go): already rejected twice ("gap-and-go x2"), along with overnight drift.
  - A day-flat version is the same rule, so it was not re-tested.
- TSMOM as a pure "hold every RTH session in the 12-1 direction" rule: already rejected (2026-11-17, 12-month and 20/60-day).
  - V7 is the materially different version (three-signal agreement).

## Honest limits
- V7 and V8 need 200-253 days of history, so they start in about Sep 2022. Their first period is shorter.
- The V1/V2 Turtle 2N stop is roughly 400-800 pts, which is not prop-sized.
  - For prop use the stop would be cut, and that changes the strategy. Per-micro P&L is reported as is.
- V4-V6 exit at 16:00, which is legal under MFFU's flat-by-16:10 rule. The live bots flatten at 15:55.
- Prices are back-adjusted, so all signals use point differences. Entries never cross a roll seam (harness rule).
- The 2026 H2 period ends 2026-12-03.
- No per-trade csv is written because there are no survivors.
