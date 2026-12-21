# Strategy Foundry leaderboard (2026-12-21 14:30 UTC)

**59 tested, 0 survived.** 189 variants across 6 lanes (auction, calendar, ict, revert, trend, xmarket); every deflated Sharpe uses that wave total and the placebo p values are Holm-adjusted across every strategy. Research only, $ per 1 micro, costs in. A survivor is not a live change: it becomes a yes/no card.

## Survivors

None.

## Closest misses (fewest rules failed first)

| # | strategy | lane | 2021-25 net | PF | DSR (wave) | failed | first rule failed |
|---|---|---|---|---|---|---|---|
| 1 | Power of Three / AMD | ict | $11,179 | 1.21 | 0.3406 | 4 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.0149 -> Holm 0.8195) |
| 2 | Overnight inventory correction | auction | $4,666 | 1.07 | 0.0001 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $4,666, PF 1.07; 2026Jul1-Oct16: net $-2,197, PF 0.58; FRESH Oct17-Dec17: net $-1,474, PF 0.69) |
| 3 | Night after a down day | calendar | $3,757 | 1.08 | 0.0166 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $3,757, PF 1.08; 2026Jul1-Oct16: net $146, PF 1.02) |
| 4 | Macro announcement-day premium | calendar | $9,428 | 1.33 | 0.0022 | 6 | net > 0 and PF >= 1.15 in every period (2026H1: net $-466, PF 0.93; 2026Jul1-Oct16: net $423, PF 1.13; FRESH Oct17-Dec17: net $-3,365, PF 0.32) |
| 5 | POC magnet inside value | auction | $6,876 | 1.8 | 0.0048 | 6 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.0796 -> Holm 1.0000) |
| 6 | Open-Drive | auction | $6,739 | 1.4 | 0.0262 | 6 | net > 0 and PF >= 1.15 in every period (2026H1: net $348, PF 1.13) |
| 7 | NY AM session reversal (London H/L raid) | ict | $5,295 | 1.08 | 0.004 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $5,295, PF 1.08; 2026H1: net $-943, PF 0.79; 2026Jul1-Oct16: net $-2,642, PF 0.27; FRESH Oct17-Dec17: net $-1,015, PF 0.0) |
| 8 | Wide IB -> contained day, fade the break | auction | $1,992 | 1.07 | 0.0006 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,992, PF 1.07; FRESH Oct17-Dec17: net $-1,355, PF 0.17) |
| 9 | Single-print fill | auction | $1,860 | 1.06 | 0.0001 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,860, PF 1.06; 2026H1: net $-4,158, PF 0.23; FRESH Oct17-Dec17: net $-1,371, PF 0.38) |
| 10 | Dow Theory non-confirmation at PDH/PDL | xmarket | $-20 | 0.98 | 0.009 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-20, PF 0.98; 2026Jul1-Oct16: net $-630, PF 0.55; FRESH Oct17-Dec17: net $-142, PF 0.47) |
| 11 | GGR-INTRA pairs (open 2 sigma, close at crossing) | xmarket | $-123 | 0.87 | 0.0037 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-123, PF 0.87; 2026Jul1-Oct16: net $-223, PF 0.57; FRESH Oct17-Dec17: net $-427, PF 0.0) |
| 12 | Poor high / low repair | auction | $-1,724 | 0.91 | 0.0 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-1,724, PF 0.91; 2026H1: net $-1,773, PF 0.16; 2026Jul1-Oct16: net $-680, PF 0.16) |
| 13 | Opening gap 50% fill | revert | $-9,007 | 0.76 | 0.0 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-9,007, PF 0.76; 2026H1: net $-1,907, PF 0.58; FRESH Oct17-Dec17: net $-940, PF 0.42) |
| 14 | Raschke Holy Grail | revert | $-23,702 | 0.68 | 0.0001 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-23,702, PF 0.68; 2026H1: net $550, PF 1.08; 2026Jul1-Oct16: net $230, PF 1.05) |
| 15 | Elder Triple Screen intraday (1h MACD-hist tide, 15m Force Index wave) | trend | $7,138 | 1.07 | 0.017 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $7,138, PF 1.07; 2026H1: net $166, PF 1.01; 2026Jul1-Oct16: net $618, PF 1.08; FRESH Oct17-Dec17: net $-2,255, PF 0.75) |
| 16 | Trend day after the first hour (open at one end, holding the other) | trend | $2,984 | 1.21 | 0.1927 | 7 | net > 0 and PF >= 1.15 in every period (2026H1: net $-263, PF 0.89) |
| 17 | Open-Test-Drive | auction | $2,644 | 1.18 | 0.0 | 7 | net > 0 and PF >= 1.15 in every period (2026H1: net $-2,819, PF 0.42; 2026Jul1-Oct16: net $-779, PF 0.57) |
| 18 | Variance risk premium long | calendar | $840 | 1.02 | 0.0018 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $840, PF 1.02; 2026Jul1-Oct16: net $-594, PF 0.91; FRESH Oct17-Dec17: net $-414, PF 0.95) |
| 19 | Holy Grail 15m | trend | $249 | 1.09 | 0.0014 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $249, PF 1.09; 2026H1: net $-966, PF 0.31; FRESH Oct17-Dec17: net $-69, PF 0.64) |
| 20 | VIX term-structure backwardation long | calendar | $243 | 1.01 | 0.0003 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $243, PF 1.01; 2026Jul1-Oct16: no trades/data; FRESH Oct17-Dec17: net $401, PF 1.06) |
| 21 | Prior-day close magnet | revert | $-236 | 0.99 | 0.0013 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-236, PF 0.99; 2026H1: net $-1,398, PF 0.6; FRESH Oct17-Dec17: net $-2,758, PF 0.23) |
| 22 | ES-confirms-NQ 30-min ORB | xmarket | $-999 | 0.91 | 0.0219 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-999, PF 0.91; 2026H1: net $918, PF 1.09; 2026Jul1-Oct16: net $330, PF 1.07) |
| 23 | Opening gap full fill | revert | $-2,872 | 0.94 | 0.0001 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-2,872, PF 0.94; 2026H1: net $-939, PF 0.83; FRESH Oct17-Dec17: net $-1,209, PF 0.43) |
| 24 | ICT Silver Bullet (NY AM 10-11) | ict | $-3,043 | 0.92 | 0.0001 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-3,043, PF 0.92; 2026H1: net $-1,855, PF 0.48; 2026Jul1-Oct16: net $-811, PF 0.74; FRESH Oct17-Dec17: net $-267, PF 0.65) |
| 25 | Value-area acceptance | auction | $-4,368 | 0.93 | 0.0 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-4,368, PF 0.93; 2026H1: net $715, PF 1.09; 2026Jul1-Oct16: net $-986, PF 0.82) |

Rules: net > 0 and PF >= 1.15 in every period; random-side placebo p < 0.05 after Holm (wave-wide); random-time placebo p < 0.05 after Holm (wave-wide); deflated Sharpe >= 0.95 with n_variants = the wave total; same rules on ES: net > 0 over 2021-25; both neighbours net > 0 in 2021-25; no single month > 40% of total profit; 2-4 trades a week (or marked as a filter / add-on); prop numbers shown (max DD, 50K / 25K pass odds + days, correlation with LIT / ATLAS)
