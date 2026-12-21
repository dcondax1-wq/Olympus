# Strategy Foundry leaderboard (2026-12-21 14:28 UTC)

**33 tested, 0 survived.** 105 variants across 4 lanes (auction, calendar, revert, xmarket); every deflated Sharpe uses that wave total and the placebo p values are Holm-adjusted across every strategy. Research only, $ per 1 micro, costs in. A survivor is not a live change: it becomes a yes/no card.

## Survivors

None.

## Closest misses (fewest rules failed first)

| # | strategy | lane | 2021-25 net | PF | DSR (wave) | failed | first rule failed |
|---|---|---|---|---|---|---|---|
| 1 | Overnight inventory correction | auction | $4,666 | 1.07 | 0.0002 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $4,666, PF 1.07; 2026Jul1-Oct16: net $-2,197, PF 0.58; FRESH Oct17-Dec17: net $-1,474, PF 0.69) |
| 2 | Night after a down day | calendar | $3,757 | 1.08 | 0.0268 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $3,757, PF 1.08; 2026Jul1-Oct16: net $146, PF 1.02) |
| 3 | Macro announcement-day premium | calendar | $9,428 | 1.33 | 0.0041 | 6 | net > 0 and PF >= 1.15 in every period (2026H1: net $-466, PF 0.93; 2026Jul1-Oct16: net $423, PF 1.13; FRESH Oct17-Dec17: net $-3,365, PF 0.32) |
| 4 | POC magnet inside value | auction | $6,876 | 1.8 | 0.0084 | 6 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.0796 -> Holm 1.0000) |
| 5 | Open-Drive | auction | $6,739 | 1.4 | 0.0409 | 6 | net > 0 and PF >= 1.15 in every period (2026H1: net $348, PF 1.13) |
| 6 | Wide IB -> contained day, fade the break | auction | $1,992 | 1.07 | 0.0012 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,992, PF 1.07; FRESH Oct17-Dec17: net $-1,355, PF 0.17) |
| 7 | Single-print fill | auction | $1,860 | 1.06 | 0.0002 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,860, PF 1.06; 2026H1: net $-4,158, PF 0.23; FRESH Oct17-Dec17: net $-1,371, PF 0.38) |
| 8 | Dow Theory non-confirmation at PDH/PDL | xmarket | $-20 | 0.98 | 0.0153 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-20, PF 0.98; 2026Jul1-Oct16: net $-630, PF 0.55; FRESH Oct17-Dec17: net $-142, PF 0.47) |
| 9 | GGR-INTRA pairs (open 2 sigma, close at crossing) | xmarket | $-123 | 0.87 | 0.0068 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-123, PF 0.87; 2026Jul1-Oct16: net $-223, PF 0.57; FRESH Oct17-Dec17: net $-427, PF 0.0) |
| 10 | Poor high / low repair | auction | $-1,724 | 0.91 | 0.0 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-1,724, PF 0.91; 2026H1: net $-1,773, PF 0.16; 2026Jul1-Oct16: net $-680, PF 0.16) |
| 11 | Opening gap 50% fill | revert | $-9,007 | 0.76 | 0.0 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-9,007, PF 0.76; 2026H1: net $-1,907, PF 0.58; FRESH Oct17-Dec17: net $-940, PF 0.42) |
| 12 | Raschke Holy Grail | revert | $-23,702 | 0.68 | 0.0002 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-23,702, PF 0.68; 2026H1: net $550, PF 1.08; 2026Jul1-Oct16: net $230, PF 1.05) |
| 13 | Open-Test-Drive | auction | $2,644 | 1.18 | 0.0001 | 7 | net > 0 and PF >= 1.15 in every period (2026H1: net $-2,819, PF 0.42; 2026Jul1-Oct16: net $-779, PF 0.57) |
| 14 | Variance risk premium long | calendar | $840 | 1.02 | 0.0034 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $840, PF 1.02; 2026Jul1-Oct16: net $-594, PF 0.91; FRESH Oct17-Dec17: net $-414, PF 0.95) |
| 15 | VIX term-structure backwardation long | calendar | $243 | 1.01 | 0.0006 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $243, PF 1.01; 2026Jul1-Oct16: no trades/data; FRESH Oct17-Dec17: net $401, PF 1.06) |
| 16 | Prior-day close magnet | revert | $-236 | 0.99 | 0.0024 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-236, PF 0.99; 2026H1: net $-1,398, PF 0.6; FRESH Oct17-Dec17: net $-2,758, PF 0.23) |
| 17 | ES-confirms-NQ 30-min ORB | xmarket | $-999 | 0.91 | 0.0346 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-999, PF 0.91; 2026H1: net $918, PF 1.09; 2026Jul1-Oct16: net $330, PF 1.07) |
| 18 | Opening gap full fill | revert | $-2,872 | 0.94 | 0.0002 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-2,872, PF 0.94; 2026H1: net $-939, PF 0.83; FRESH Oct17-Dec17: net $-1,209, PF 0.43) |
| 19 | Value-area acceptance | auction | $-4,368 | 0.93 | 0.0 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-4,368, PF 0.93; 2026H1: net $715, PF 1.09; 2026Jul1-Oct16: net $-986, PF 0.82) |
| 20 | Bollinger Method III W-bottom / M-top | revert | $-5,444 | 0.94 | 0.0013 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-5,444, PF 0.94; 2026H1: net $-1,352, PF 0.87; 2026Jul1-Oct16: net $581, PF 1.1) |
| 21 | Raschke Turtle Soup | revert | $-7,683 | 0.4 | 0.0 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-7,683, PF 0.4; 2026H1: net $-689, PF 0.58; 2026Jul1-Oct16: net $69, PF 1.1; FRESH Oct17-Dec17: net $-732, PF 0.0) |
| 22 | Overnight high/low fade at the open | revert | $-10,011 | 0.89 | 0.0004 | 7 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-10,011, PF 0.89; 2026H1: net $1,119, PF 1.11; 2026Jul1-Oct16: net $-4,256, PF 0.43) |
| 23 | Open-Rejection-Reverse | auction | $3,451 | 1.08 | 0.0006 | 8 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $3,451, PF 1.08; 2026H1: net $120, PF 1.02; 2026Jul1-Oct16: net $-1,083, PF 0.37) |
| 24 | 80% rule | auction | $-1,033 | 0.93 | 0.0 | 8 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-1,033, PF 0.93; 2026H1: net $-268, PF 0.79; FRESH Oct17-Dec17: net $-2,170, PF 0.0) |
| 25 | Market and VXN same direction -> fade next day | xmarket | $-1,036 | 0.8 | 0.0002 | 8 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-1,036, PF 0.8; 2026H1: net $-3,001, PF 0.01; 2026Jul1-Oct16: net $-502, PF 0.0) |

Rules: net > 0 and PF >= 1.15 in every period; random-side placebo p < 0.05 after Holm (wave-wide); random-time placebo p < 0.05 after Holm (wave-wide); deflated Sharpe >= 0.95 with n_variants = the wave total; same rules on ES: net > 0 over 2021-25; both neighbours net > 0 in 2021-25; no single month > 40% of total profit; 2-4 trades a week (or marked as a filter / add-on); prop numbers shown (max DD, 50K / 25K pass odds + days, correlation with LIT / ATLAS)
