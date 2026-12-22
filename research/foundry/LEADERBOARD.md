# Strategy Foundry leaderboard (2026-12-22 03:39 UTC)

**112 tested, 0 survived.** 1347 variants across 14 lanes (auction, calendar, ict, orb, revert, s-atlasx, s-book, s-calendar2, s-trend, s-volbreak, s-volume, s-vwap, trend, xmarket); every deflated Sharpe uses that wave total and the placebo p values are Holm-adjusted across every strategy. Research only, $ per 1 micro, costs in. A survivor is not a live change: it becomes a yes/no card.

**11 more pre-registered, waiting for their data** (not counted as tested): DIV CVD divergence at a new session high/low (orderflow), ABS absorption at the session extreme (orderflow), STK stacked imbalances 3x300% continuation (orderflow), EXH exhaustion print / finished auction (orderflow), CVDC CVD confirms the breakout (orderflow), OFI order-flow imbalance burst (book) (orderflow), BKI 5-level book imbalance before a move (orderflow), PULL offers pulled at a breakout (DOM) (orderflow), WALL big resting order holds (iceberg/wall) (orderflow), BLK follow the big trades (orderflow), IBOF failed IB break with trapped aggressors (orderflow)

## Survivors

None.

## Closest misses (fewest rules failed first)

| # | strategy | lane | 2021-25 net | PF | DSR (wave) | failed | first rule failed |
|---|---|---|---|---|---|---|---|
| 1 | Power of Three / AMD | ict | $11,179 | 1.21 | 0.1527 | 3 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.0149 -> Holm 1.0000) |
| 2 | the book + live ATLAS ($250 a trade) | s-book | $74,498 | 1.19 | 0.9169 | 4 | random-side placebo p < 0.05 after Holm (wave-wide) (no p value) |
| 3 | Equal-risk book of wave-1 near-misses (rule M) | s-book | $59,336 | 1.27 | 0.6945 | 4 | net > 0 and PF >= 1.15 in every period (2026Jul1-Oct16: net $-404, PF 0.97) |
| 4 | Turtle System 1 rules on 1h bars, held multi-day [multi-day reference] | s-trend | $17,107 | 1.18 | 0.1017 | 4 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.015 -> Holm 1.0000) |
| 5 | Turtle System 1 rules on 1h bars, held multi-day [session form] | s-trend | $14,064 | 1.15 | 0.0625 | 4 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.015 -> Holm 1.0000) |
| 6 | Monthly effect: long trading days -1..+9 | s-calendar2 | $5,078 | 1.1 | 0.0023 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $5,078, PF 1.1; FRESH Oct17-Dec17: net $-453, PF 0.81) |
| 7 | Overnight inventory correction | auction | $4,666 | 1.07 | 0.0 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $4,666, PF 1.07; 2026Jul1-Oct16: net $-2,197, PF 0.58; FRESH Oct17-Dec17: net $-1,474, PF 0.69) |
| 8 | Night after a down day | calendar | $3,757 | 1.08 | 0.0033 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $3,757, PF 1.08; 2026Jul1-Oct16: net $146, PF 1.02) |
| 9 | Fisher ACD A trade | orb | $22,669 | 1.26 | 0.1736 | 5 | net > 0 and PF >= 1.15 in every period (2026Jul1-Oct16: net $-2,637, PF 0.73) |
| 10 | Williams volatility breakout, swing (first profitable open) | s-volbreak | $19,543 | 1.2 | 0.0295 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-2,448, PF 0.87; FRESH Oct17-Dec17: net $-545, PF 0.93) |
| 11 | Dual Thrust (day version) | orb | $11,850 | 1.56 | 0.0616 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-458, PF 0.88; 2026Jul1-Oct16: net $-990, PF 0.42) |
| 12 | Wyckoff spring / upthrust, daily range | s-volume | $9,768 | 1.88 | 0.0003 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-1,042, PF 0.0; 2026Jul1-Oct16: net $-248, PF 0.82; FRESH Oct17-Dec17: no trades/data) |
| 13 | Macro announcement-day premium | calendar | $9,428 | 1.33 | 0.0003 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-466, PF 0.93; 2026Jul1-Oct16: net $423, PF 1.13; FRESH Oct17-Dec17: net $-3,365, PF 0.32) |
| 14 | POC magnet inside value | auction | $6,876 | 1.8 | 0.0007 | 5 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.0796 -> Holm 1.0000) |
| 15 | Open-Drive | auction | $6,739 | 1.4 | 0.0057 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $348, PF 1.13) |
| 16 | Fisher ACD C trade (failed A) | orb | $3,937 | 1.27 | 0.0154 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $196, PF 1.1) |
| 17 | Wide IB -> contained day, fade the break | auction | $1,992 | 1.07 | 0.0001 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,992, PF 1.07; FRESH Oct17-Dec17: net $-1,355, PF 0.17) |
| 18 | Single-print fill | auction | $1,860 | 1.06 | 0.0 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,860, PF 1.06; 2026H1: net $-4,158, PF 0.23; FRESH Oct17-Dec17: net $-1,371, PF 0.38) |
| 19 | Dow Theory non-confirmation at PDH/PDL | xmarket | $-20 | 0.98 | 0.0015 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-20, PF 0.98; 2026Jul1-Oct16: net $-630, PF 0.55; FRESH Oct17-Dec17: net $-142, PF 0.47) |
| 20 | GGR-INTRA pairs (open 2 sigma, close at crossing) | xmarket | $-123 | 0.87 | 0.0005 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-123, PF 0.87; 2026Jul1-Oct16: net $-223, PF 0.57; FRESH Oct17-Dec17: net $-427, PF 0.0) |
| 21 | Poor high / low repair | auction | $-1,724 | 0.91 | 0.0 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-1,724, PF 0.91; 2026H1: net $-1,773, PF 0.16; 2026Jul1-Oct16: net $-680, PF 0.16) |
| 22 | 5-minute ORB, first-candle direction | orb | $13,433 | 1.07 | 0.0017 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $13,433, PF 1.07; 2026H1: net $-5,682, PF 0.73; FRESH Oct17-Dec17: net $-2,054, PF 0.76) |
| 23 | Supertrend(10,3) 1h, stop and reverse [multi-day reference] | s-trend | $8,575 | 1.12 | 0.0025 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $8,575, PF 1.12; 2026H1: net $-2,300, PF 0.77; 2026Jul1-Oct16: net $-1,488, PF 0.76; FRESH Oct17-Dec17: net $199, PF 1.08) |
| 24 | Supertrend(10,3) 1h, stop and reverse [session form] | s-trend | $8,219 | 1.11 | 0.0029 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $8,219, PF 1.11; 2026H1: net $-2,363, PF 0.76; 2026Jul1-Oct16: net $-866, PF 0.85; FRESH Oct17-Dec17: net $239, PF 1.08) |
| 25 | Elder Triple Screen intraday (1h MACD-hist tide, 15m Force Index wave) | trend | $7,138 | 1.07 | 0.0033 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $7,138, PF 1.07; 2026H1: net $166, PF 1.01; 2026Jul1-Oct16: net $618, PF 1.08; FRESH Oct17-Dec17: net $-2,255, PF 0.75) |

Rules: net > 0 and PF >= 1.15 in every period; random-side placebo p < 0.05 after Holm (wave-wide); random-time placebo p < 0.05 after Holm (wave-wide); deflated Sharpe >= 0.95 with n_variants = the wave total; same rules on ES: net > 0 over 2021-25; both neighbours net > 0 in 2021-25; no single month > 40% of total profit; trades a week (shown only; any count since owner 12-21); prop numbers shown (max DD, 50K / 25K pass odds + days, correlation with LIT / ATLAS)
