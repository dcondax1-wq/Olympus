# Re-score under the calibrated gate CG-1 (128 strategies, 1405 variants)

**1 pass.** Rule fail counts: periods 115, placebo 121, sharpe 119, es 99, neighbours 94, month_share 99

| # | strategy | lane | /wk | PF 21-25 | net 21-25 | $/mo (1 micro) | max DD | failed | why (first failed) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Power of Three / AMD | ict | 1.76 | 1.21 | 11179.0 | 222.0 | 3885.0 | 0 (PASS) | all six hold |
| 2 | Equal-risk book of wave-1 near-misses (rule M) | s-book | 10.6 | 1.27 | 59336.0 | 1176.0 | 6010.0 | 1 (periods) | nets $59,336, $4,233, $-404, $2,598; all 2026 $6,427 |
| 3 | Fisher ACD A trade | orb | 4.25 | 1.26 | 22669.0 | 449.0 | 3052.0 | 1 (periods) | nets $22,669, $2,194, $-2,637, $3,268; all 2026 $2,825 |
| 4 | Turtle System 1 rules on 1h bars, held multi-day [multi-day reference] | s-trend | 3.73 | 1.18 | 17107.0 | 339.0 | 8125.0 | 1 (es) | ES all $-22,298 |
| 5 | Dual Thrust (day version) | orb | 1.21 | 1.56 | 11850.0 | 235.0 | 2723.0 | 1 (periods) | nets $11,850, $-458, $-990, $1,480; all 2026 $32 |
| 6 | the book + live ATLAS ($250 a trade) | s-book | 15.73 | 1.19 | 74498.0 | 1476.0 | 12599.0 | 2 (placebo, es) | side None, time None |
| 7 | Turtle System 1 rules on 1h bars, held multi-day [session form] | s-trend | 3.73 | 1.15 | 14064.0 | 279.0 | 7866.0 | 2 (placebo, es) | side 0.015, time 0.055 |
| 8 | Open-Drive | auction | 0.82 | 1.4 | 6739.0 | 134.0 | 2193.0 | 2 (sharpe, es) | DSR(n=1) 0.790 (approx), annual Sharpe 0.36 |
| 9 | Monthly effect: long trading days -1..+9 | s-calendar2 | 2.26 | 1.1 | 5078.0 | 100.0 | 5499.0 | 2 (placebo, sharpe) | side 0.1891, time 0.1144 |
| 10 | Fisher ACD C trade (failed A) | orb | 0.75 | 1.27 | 3937.0 | 78.0 | 3656.0 | 2 (placebo, sharpe) | side 0.1244, time 0.0199 |
| 11 | Night after a down day | calendar | 2.26 | 1.08 | 3757.0 | 74.0 | 5737.0 | 2 (placebo, sharpe) | side 0.1642, time 0.0647 |
| 12 | Trend day after the first hour (open at one end, holding the other) | trend | 0.72 | 1.21 | 2984.0 | 59.0 | 2429.0 | 3 (periods, placebo, neighbours) | nets $2,984, $-263, $2,011, $2,246; all 2026 $3,994 |
| 13 | Wide IB -> contained day, fade the break | auction | 0.72 | 1.07 | 1992.0 | 39.0 | 5219.0 | 3 (placebo, sharpe, month_share) | side 0.4925, time 0.0498 |
| 14 | Dash for cash: short the month-end liquidity sale day (T-3 under T+2, T-2 under T+1) | s-calendar2 | 0.23 | 1.4 | 1349.0 | 26.0 | 501.0 | 3 (placebo, sharpe, neighbours) | side 0.1194, time 0.0398 |
| 15 | Williams volatility breakout, swing (first profitable open) | s-volbreak | 3.46 | 1.2 | 19543.0 | 387.0 | 3511.0 | 4 (periods, placebo, sharpe, es) | nets $19,543, $-2,448, $2,733, $-545; all 2026 $-260 |
| 16 | Wyckoff spring / upthrust, daily range | s-volume | 0.21 | 1.88 | 9768.0 | 194.0 | 4075.0 | 4 (periods, placebo, sharpe, es) | nets $9,768, $-1,042, $-248, $0; all 2026 $-1,290 |
| 17 | Macro announcement-day premium | calendar | 0.79 | 1.33 | 9428.0 | 187.0 | 4578.0 | 4 (periods, placebo, sharpe, es) | nets $9,428, $-466, $423, $-3,365; all 2026 $-3,408 |
| 18 | POC magnet inside value | auction | 0.41 | 1.8 | 6876.0 | 136.0 | 1620.0 | 4 (placebo, sharpe, es, month_share) | side 0.0796, time 0.005 |
| 19 | Overnight inventory correction | auction | 2.19 | 1.07 | 4666.0 | 92.0 | 8980.0 | 4 (periods, placebo, sharpe, es) | nets $4,666, $2,638, $-2,197, $-1,474; all 2026 $-1,033 |
| 20 | Connors RSI(2) (long > SMA200 / short < SMA200, exit SMA5) | s-dailyrev | 0.1 | 2.48 | 3933.0 | 78.0 | 2517.0 | 4 (periods, placebo, sharpe, neighbours) | nets $3,933, $-872, $330, $1,286; all 2026 $744 |
| 21 | Open-Test-Drive | auction | 0.61 | 1.18 | 2644.0 | 52.0 | 1932.0 | 4 (periods, placebo, sharpe, month_share) | nets $2,644, $-2,819, $-779, $589; all 2026 $-3,009 |
| 22 | Single-print fill | auction | 0.86 | 1.06 | 1860.0 | 37.0 | 5664.0 | 4 (periods, placebo, sharpe, neighbours) | nets $1,860, $-4,158, $18,112, $-1,371; all 2026 $12,583 |
| 23 | Pre-holiday, one session (last NYSE day before each holiday) | s-calendar2 | 0.2 | 1.42 | 945.0 | 19.0 | 386.0 | 4 (periods, placebo, sharpe, es) | nets $945, $-57, $-204, $-250; all 2026 $-511 |
| 24 | Variance risk premium long | calendar | 1.54 | 1.02 | 840.0 | 17.0 | 5796.0 | 4 (periods, placebo, sharpe, es) | nets $840, $7,923, $-594, $-414; all 2026 $6,915 |
| 25 | Holy Grail 15m | trend | 0.17 | 1.09 | 249.0 | 5.0 | 1266.0 | 4 (periods, placebo, sharpe, month_share) | nets $249, $-966, $390, $-69; all 2026 $-645 |
| 26 | VIX term-structure backwardation long | calendar | 0.25 | 1.01 | 243.0 | 5.0 | 5575.0 | 4 (periods, placebo, sharpe, neighbours) | nets $243, $860, $0, $401; all 2026 $1,261 |
| 27 | Dow Theory non-confirmation at PDH/PDL | xmarket | 1.28 | 0.98 | -20.0 | -2.0 | 749.0 | 4 (periods, placebo, sharpe, neighbours) | nets $-20, $1,359, $-630, $-142; all 2026 $587 |
| 28 | GGR-INTRA pairs (open 2 sigma, close at crossing) | xmarket | 0.69 | 0.87 | -123.0 | -14.0 | 650.0 | 4 (periods, placebo, sharpe, neighbours) | nets $-123, $952, $-223, $-427; all 2026 $302 |
| 29 | Poor high / low repair | auction | 0.54 | 0.91 | -1724.0 | -34.0 | 4610.0 | 4 (periods, placebo, sharpe, month_share) | nets $-1,724, $-1,773, $-680, $238; all 2026 $-2,215 |
| 30 | Meta-label live ATLAS signals (take / skip), boosting regressor on trade R | s-ml | 3.82 | 0.98 | -2162.0 | -56.0 | 16094.0 | 4 (periods, placebo, sharpe, es) | nets $-2,162, $21,174, $7,867, ?; all 2026 $29,041 |

## PASS: Power of Three / AMD (ict)

| period | trades | /wk | PF | net $ | $/month | max DD |
|---|---|---|---|---|---|---|
| 2021-10..2025-12 | 386 | 1.76 | 1.21 | 11179.0 | 222.0 | 3885.0 |
| 2026H1 | 27 | 1.04 | 2.24 | 3590.0 | 604.0 | 595.0 |
| 2026Jul1-Oct16 | 11 | 0.71 | 1.15 | 236.0 | 66.0 | 1267.0 |
| FRESH Oct17-Dec17 | 3 | 0.34 | inf | 1477.0 | 725.0 | 0.0 |

periods: nets $11,179, $3,590, $236, $1,477; all 2026 $5,303; placebo: side 0.0149, time 0.005; sharpe: DSR(n=1) 0.993 (exact), annual Sharpe 1.02; es: ES all $24,426; neighbours: $11,051, $11,508; month_share: 18%
eval: {'p50k': 8.8, 'days50k': 49, 'p25k': 30.9, 'days25k': 29, 'usd_per_pass_50k': 1043.0, 'usd_per_pass_25k': 204.0}; corr live: {'lit_usd': 0.047, 'atlas_usd': 0.041, 'bots_usd': 0.056, 'days': 1292}
