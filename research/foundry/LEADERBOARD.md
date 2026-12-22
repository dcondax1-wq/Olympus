# Strategy Foundry leaderboard (2026-12-22 03:25 UTC)

**69 tested, 0 survived.** 219 variants across 7 lanes (auction, calendar, ict, orb, revert, trend, xmarket); every deflated Sharpe uses that wave total and the placebo p values are Holm-adjusted across every strategy. Research only, $ per 1 micro, costs in. A survivor is not a live change: it becomes a yes/no card.

**11 more pre-registered, waiting for their data** (not counted as tested): DIV CVD divergence at a new session high/low (orderflow), ABS absorption at the session extreme (orderflow), STK stacked imbalances 3x300% continuation (orderflow), EXH exhaustion print / finished auction (orderflow), CVDC CVD confirms the breakout (orderflow), OFI order-flow imbalance burst (book) (orderflow), BKI 5-level book imbalance before a move (orderflow), PULL offers pulled at a breakout (DOM) (orderflow), WALL big resting order holds (iceberg/wall) (orderflow), BLK follow the big trades (orderflow), IBOF failed IB break with trapped aggressors (orderflow)

## Survivors

None.

## Closest misses (fewest rules failed first)

| # | strategy | lane | 2021-25 net | PF | DSR (wave) | failed | first rule failed |
|---|---|---|---|---|---|---|---|
| 1 | Power of Three / AMD | ict | $11,179 | 1.21 | 0.3225 | 3 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.0149 -> Holm 0.9387) |
| 2 | Overnight inventory correction | auction | $4,666 | 1.07 | 0.0001 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $4,666, PF 1.07; 2026Jul1-Oct16: net $-2,197, PF 0.58; FRESH Oct17-Dec17: net $-1,474, PF 0.69) |
| 3 | Night after a down day | calendar | $3,757 | 1.08 | 0.0147 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $3,757, PF 1.08; 2026Jul1-Oct16: net $146, PF 1.02) |
| 4 | Fisher ACD A trade | orb | $22,669 | 1.26 | 0.3585 | 5 | net > 0 and PF >= 1.15 in every period (2026Jul1-Oct16: net $-2,637, PF 0.73) |
| 5 | Dual Thrust (day version) | orb | $11,850 | 1.56 | 0.1671 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-458, PF 0.88; 2026Jul1-Oct16: net $-990, PF 0.42) |
| 6 | Macro announcement-day premium | calendar | $9,428 | 1.33 | 0.0019 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-466, PF 0.93; 2026Jul1-Oct16: net $423, PF 1.13; FRESH Oct17-Dec17: net $-3,365, PF 0.32) |
| 7 | POC magnet inside value | auction | $6,876 | 1.8 | 0.0042 | 5 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.0796 -> Holm 1.0000) |
| 8 | Open-Drive | auction | $6,739 | 1.4 | 0.0234 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $348, PF 1.13) |
| 9 | Fisher ACD C trade (failed A) | orb | $3,937 | 1.27 | 0.0614 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $196, PF 1.1) |
| 10 | Wide IB -> contained day, fade the break | auction | $1,992 | 1.07 | 0.0005 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,992, PF 1.07; FRESH Oct17-Dec17: net $-1,355, PF 0.17) |
| 11 | Single-print fill | auction | $1,860 | 1.06 | 0.0001 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,860, PF 1.06; 2026H1: net $-4,158, PF 0.23; FRESH Oct17-Dec17: net $-1,371, PF 0.38) |
| 12 | Dow Theory non-confirmation at PDH/PDL | xmarket | $-20 | 0.98 | 0.0078 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-20, PF 0.98; 2026Jul1-Oct16: net $-630, PF 0.55; FRESH Oct17-Dec17: net $-142, PF 0.47) |
| 13 | GGR-INTRA pairs (open 2 sigma, close at crossing) | xmarket | $-123 | 0.87 | 0.0032 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-123, PF 0.87; 2026Jul1-Oct16: net $-223, PF 0.57; FRESH Oct17-Dec17: net $-427, PF 0.0) |
| 14 | Poor high / low repair | auction | $-1,724 | 0.91 | 0.0 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-1,724, PF 0.91; 2026H1: net $-1,773, PF 0.16; 2026Jul1-Oct16: net $-680, PF 0.16) |
| 15 | 5-minute ORB, first-candle direction | orb | $13,433 | 1.07 | 0.0087 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $13,433, PF 1.07; 2026H1: net $-5,682, PF 0.73; FRESH Oct17-Dec17: net $-2,054, PF 0.76) |
| 16 | Elder Triple Screen intraday (1h MACD-hist tide, 15m Force Index wave) | trend | $7,138 | 1.07 | 0.0151 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $7,138, PF 1.07; 2026H1: net $166, PF 1.01; 2026Jul1-Oct16: net $618, PF 1.08; FRESH Oct17-Dec17: net $-2,255, PF 0.75) |
| 17 | NY AM session reversal (London H/L raid) | ict | $5,295 | 1.08 | 0.0034 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $5,295, PF 1.08; 2026H1: net $-943, PF 0.79; 2026Jul1-Oct16: net $-2,642, PF 0.27; FRESH Oct17-Dec17: net $-1,015, PF 0.0) |
| 18 | Trend day after the first hour (open at one end, holding the other) | trend | $2,984 | 1.21 | 0.1796 | 6 | net > 0 and PF >= 1.15 in every period (2026H1: net $-263, PF 0.89) |
| 19 | Open-Test-Drive | auction | $2,644 | 1.18 | 0.0 | 6 | net > 0 and PF >= 1.15 in every period (2026H1: net $-2,819, PF 0.42; 2026Jul1-Oct16: net $-779, PF 0.57) |
| 20 | Variance risk premium long | calendar | $840 | 1.02 | 0.0016 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $840, PF 1.02; 2026Jul1-Oct16: net $-594, PF 0.91; FRESH Oct17-Dec17: net $-414, PF 0.95) |
| 21 | Holy Grail 15m | trend | $249 | 1.09 | 0.0012 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $249, PF 1.09; 2026H1: net $-966, PF 0.31; FRESH Oct17-Dec17: net $-69, PF 0.64) |
| 22 | VIX term-structure backwardation long | calendar | $243 | 1.01 | 0.0002 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $243, PF 1.01; 2026Jul1-Oct16: no trades/data; FRESH Oct17-Dec17: net $401, PF 1.06) |
| 23 | Prior-day close magnet | revert | $-236 | 0.99 | 0.0011 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-236, PF 0.99; 2026H1: net $-1,398, PF 0.6; FRESH Oct17-Dec17: net $-2,758, PF 0.23) |
| 24 | ICT Silver Bullet (NY AM 10-11) | ict | $-3,043 | 0.92 | 0.0001 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-3,043, PF 0.92; 2026H1: net $-1,855, PF 0.48; 2026Jul1-Oct16: net $-811, PF 0.74; FRESH Oct17-Dec17: net $-267, PF 0.65) |
| 25 | Raschke Turtle Soup | revert | $-7,683 | 0.4 | 0.0 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-7,683, PF 0.4; 2026H1: net $-689, PF 0.58; 2026Jul1-Oct16: net $69, PF 1.1; FRESH Oct17-Dec17: net $-732, PF 0.0) |

Rules: net > 0 and PF >= 1.15 in every period; random-side placebo p < 0.05 after Holm (wave-wide); random-time placebo p < 0.05 after Holm (wave-wide); deflated Sharpe >= 0.95 with n_variants = the wave total; same rules on ES: net > 0 over 2021-25; both neighbours net > 0 in 2021-25; no single month > 40% of total profit; trades a week (shown only; any count since owner 12-21); prop numbers shown (max DD, 50K / 25K pass odds + days, correlation with LIT / ATLAS)
