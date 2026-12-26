# Strategy Foundry leaderboard (2026-12-23 03:18 UTC)

**128 tested, 0 survived.** 1405 variants across 17 lanes (auction, calendar, ict, orb, revert, s-atlasx, s-book, s-calendar2, s-dailyrev, s-ml, s-momentum, s-trend, s-volbreak, s-volume, s-vwap, trend, xmarket); every deflated Sharpe uses that wave total and the placebo p values are Holm-adjusted across every strategy. Research only, $ per 1 micro, costs in. A survivor is not a live change: it becomes a yes/no card.

**23 more pre-registered, waiting for their data** (not counted as tested): OIR 30-min order-imbalance continuation (d-flow), IMPR impact-residual absorption (d-flow), VPIN toxic informed flow continues (d-flow), SMD big lots vs small lots, follow the big (d-flow), IMOMF intraday momentum confirmed by flow (d-flow), META metaorder persistence (d-flow), LIQ balanced-flow shock fades (d-flow), INF one-sided-flow shock continues (d-flow), POCM pullback to a migrating developing POC (d-flow), INT trade-intensity burst (d-flow), PBS P/b profile bar at a 60-min extreme (d-flow), ESL ES flow leads NQ (d-flow), DIV CVD divergence at a new session high/low (orderflow), ABS absorption at the session extreme (orderflow), STK stacked imbalances 3x300% continuation (orderflow), EXH exhaustion print / finished auction (orderflow), CVDC CVD confirms the breakout (orderflow), OFI order-flow imbalance burst (book) (orderflow), BKI 5-level book imbalance before a move (orderflow), PULL offers pulled at a breakout (DOM) (orderflow), WALL big resting order holds (iceberg/wall) (orderflow), BLK follow the big trades (orderflow), IBOF failed IB break with trapped aggressors (orderflow)

## Survivors

None.

## Closest misses (fewest rules failed first)

| # | strategy | lane | 2021-25 net | PF | DSR (wave) | failed | first rule failed | CG-1 (12-23) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Power of Three / AMD | ict | $11,179 | 1.21 | 0.1498 | 3 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.0149 -> Holm 1.0000) | **PASS** | **PASS** | **PASS** |
| 2 | the book + live ATLAS ($250 a trade) | s-book | $74,498 | 1.19 | 0.915 | 4 | random-side placebo p < 0.05 after Holm (wave-wide) (no p value) | fail 2 (placebo, es) | fail 2 (placebo, es) | fail 2 (placebo, es) |
| 3 | Equal-risk book of wave-1 near-misses (rule M) | s-book | $59,336 | 1.27 | 0.6902 | 4 | net > 0 and PF >= 1.15 in every period (2026Jul1-Oct16: net $-404, PF 0.97) | fail 1 (periods) | fail 1 (periods) | fail 1 (periods) |
| 4 | Turtle System 1 rules on 1h bars, held multi-day [multi-day reference] | s-trend | $17,107 | 1.18 | 0.0996 | 4 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.015 -> Holm 1.0000) | fail 1 (es) | fail 1 (es) | fail 1 (es) |
| 5 | Turtle System 1 rules on 1h bars, held multi-day [session form] | s-trend | $14,064 | 1.15 | 0.0611 | 4 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.015 -> Holm 1.0000) | fail 2 (placebo, es) | fail 2 (placebo, es) | fail 2 (placebo, es) |
| 6 | Monthly effect: long trading days -1..+9 | s-calendar2 | $5,078 | 1.1 | 0.001 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $5,078, PF 1.1; FRESH Oct17-Dec17: net $-453, PF 0.81) | fail 2 (placebo, sharpe) | fail 2 (placebo, sharpe) | fail 2 (placebo, sharpe) |
| 7 | Overnight inventory correction | auction | $4,666 | 1.07 | 0.0 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $4,666, PF 1.07; 2026Jul1-Oct16: net $-2,197, PF 0.58; FRESH Oct17-Dec17: net $-1,474, PF 0.69) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) |
| 8 | Night after a down day | calendar | $3,757 | 1.08 | 0.0031 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $3,757, PF 1.08; 2026Jul1-Oct16: net $146, PF 1.02) | fail 2 (placebo, sharpe) | fail 2 (placebo, sharpe) | fail 2 (placebo, sharpe) |
| 9 | Hourly direction 10:00-15:00, logistic (triple barrier 1 sigma, 60 min) | s-ml | $-2,625 | 0.96 | 0.001 | 4 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-2,625, PF 0.96; 2026H1: net $-2,656, PF 0.42) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) |
| 10 | Fisher ACD A trade | orb | $22,669 | 1.26 | 0.1705 | 5 | net > 0 and PF >= 1.15 in every period (2026Jul1-Oct16: net $-2,637, PF 0.73) | fail 1 (periods) | fail 1 (periods) | fail 1 (periods) |
| 11 | Williams volatility breakout, swing (first profitable open) | s-volbreak | $19,543 | 1.2 | 0.0286 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-2,448, PF 0.87; FRESH Oct17-Dec17: net $-545, PF 0.93) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) |
| 12 | Dual Thrust (day version) | orb | $11,850 | 1.56 | 0.0601 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-458, PF 0.88; 2026Jul1-Oct16: net $-990, PF 0.42) | fail 1 (periods) | fail 1 (periods) | fail 1 (periods) |
| 13 | Wyckoff spring / upthrust, daily range | s-volume | $9,768 | 1.88 | 0.0003 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-1,042, PF 0.0; 2026Jul1-Oct16: net $-248, PF 0.82; FRESH Oct17-Dec17: no trades/data) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) |
| 14 | Macro announcement-day premium | calendar | $9,428 | 1.33 | 0.0003 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $-466, PF 0.93; 2026Jul1-Oct16: net $423, PF 1.13; FRESH Oct17-Dec17: net $-3,365, PF 0.32) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) |
| 15 | POC magnet inside value | auction | $6,876 | 1.8 | 0.0007 | 5 | random-side placebo p < 0.05 after Holm (wave-wide) (p 0.0796 -> Holm 1.0000) | fail 4 (placebo, sharpe, es, month_share) | fail 4 (placebo, sharpe, es, month_share) | fail 4 (placebo, sharpe, es, month_share) |
| 16 | Open-Drive | auction | $6,739 | 1.4 | 0.0055 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $348, PF 1.13) | fail 2 (sharpe, es) | fail 2 (sharpe, es) | fail 2 (sharpe, es) |
| 17 | Fisher ACD C trade (failed A) | orb | $3,937 | 1.27 | 0.0149 | 5 | net > 0 and PF >= 1.15 in every period (2026H1: net $196, PF 1.1) | fail 2 (placebo, sharpe) | fail 2 (placebo, sharpe) | fail 2 (placebo, sharpe) |
| 18 | Wide IB -> contained day, fade the break | auction | $1,992 | 1.07 | 0.0001 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,992, PF 1.07; FRESH Oct17-Dec17: net $-1,355, PF 0.17) | fail 3 (placebo, sharpe, month_share) | fail 3 (placebo, sharpe, month_share) | fail 3 (placebo, sharpe, month_share) |
| 19 | Single-print fill | auction | $1,860 | 1.06 | 0.0 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $1,860, PF 1.06; 2026H1: net $-4,158, PF 0.23; FRESH Oct17-Dec17: net $-1,371, PF 0.38) | fail 4 (periods, placebo, sharpe, neighbours) | fail 4 (periods, placebo, sharpe, neighbours) | fail 4 (periods, placebo, sharpe, neighbours) |
| 20 | Dow Theory non-confirmation at PDH/PDL | xmarket | $-20 | 0.98 | 0.0014 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-20, PF 0.98; 2026Jul1-Oct16: net $-630, PF 0.55; FRESH Oct17-Dec17: net $-142, PF 0.47) | fail 4 (periods, placebo, sharpe, neighbours) | fail 4 (periods, placebo, sharpe, neighbours) | fail 4 (periods, placebo, sharpe, neighbours) |
| 21 | GGR-INTRA pairs (open 2 sigma, close at crossing) | xmarket | $-123 | 0.87 | 0.0005 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-123, PF 0.87; 2026Jul1-Oct16: net $-223, PF 0.57; FRESH Oct17-Dec17: net $-427, PF 0.0) | fail 4 (periods, placebo, sharpe, neighbours) | fail 4 (periods, placebo, sharpe, neighbours) | fail 4 (periods, placebo, sharpe, neighbours) |
| 22 | Poor high / low repair | auction | $-1,724 | 0.91 | 0.0 | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-1,724, PF 0.91; 2026H1: net $-1,773, PF 0.16; 2026Jul1-Oct16: net $-680, PF 0.16) | fail 4 (periods, placebo, sharpe, month_share) | fail 4 (periods, placebo, sharpe, month_share) | fail 4 (periods, placebo, sharpe, month_share) |
| 23 | Meta-label live ATLAS signals (take / skip), boosting regressor on trade R | s-ml | $-2,162 | 0.98 | ? | 5 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $-2,162, PF 0.98; FRESH Oct17-Dec17: no trades/data) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) | fail 4 (periods, placebo, sharpe, es) |
| 24 | 5-minute ORB, first-candle direction | orb | $13,433 | 1.07 | 0.0016 | 6 | net > 0 and PF >= 1.15 in every period (2021-10..2025-12: net $13,433, PF 1.07; 2026H1: net $-5,682, PF 0.73; FRESH Oct17-Dec17: net $-2,054, PF 0.76) | fail 5 (periods, placebo, sharpe, es, month_share) | fail 5 (periods, placebo, sharpe, es, month_share) | fail 5 (periods, placebo, sharpe, es, month_share) |
| 25 | IBS < 0.2 long / > 0.8 short, close to next close | s-dailyrev | $12,973 | 1.22 | 0.0052 | 6 | net > 0 and PF >= 1.15 in every period (2026H1: net $-2,670, PF 0.73; FRESH Oct17-Dec17: net $-2,433, PF 0.58) | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |

Rules: net > 0 and PF >= 1.15 in every period; random-side placebo p < 0.05 after Holm (wave-wide); random-time placebo p < 0.05 after Holm (wave-wide); deflated Sharpe >= 0.95 with n_variants = the wave total; same rules on ES: net > 0 over 2021-25; both neighbours net > 0 in 2021-25; no single month > 40% of total profit; trades a week (shown only; any count since owner 12-21); prop numbers shown (max DD, 50K / 25K pass odds + days, correlation with LIT / ATLAS)


<!-- CG-1 (s-gate-rescore) -->

## CG-1 verdict, every strategy (the research verdict since 2026-12-23; the rules above were blind)

CG-1 = research/foundry/s-gatecheck/GATE_PREREG.md (six rules: periods net > 0, raw placebos <= 0.05, DSR(n=1) >= 0.95, ES net > 0, both neighbours > 0, best month <= 40%). False pass ~0.7% per strategy. **179 strategies scored, 5 pass**: waves 1-2 1 of 128 (s-gatecheck), tonight 4 of 51 (s-gate-rescore). A pass = forward paper tracking, never a live change. $ at the lane's sizing ($250 risk a trade for the new lanes).

**Red team 12-26** (`research/wave26/s-redteam/`): the 5 passes are about 3 ideas. Only the opening-range break with the gap keeps its grade, and it was the best of 300 cells, so it is a candidate, not a proven edge. Taking only trades that fit $250, its 2026 is +$1,001, not +$6,518. The book of four in whole micros: $52,550 / $10,070.

| # | strategy | lane | wave | /wk | 2021-25 net | 2026 net (H1+Jul-Oct+fresh) | CG-1 |
|---|---|---|---|---|---|---|---|
| 1 | s-combo book A: O5 + WVB + S4-5m + ACDC, equal $250 risk | s-combo | 4 (12-23) | 7.12 | $57,311 | $5,058 | **PASS** |
| 2 | IB extension in the gap's direction, no high-impact news days | s-ibext | 4 (12-23) | 1.67 | $13,263 | $6,518 | **PASS** |
| 3 | Power of Three / AMD | ict | 1-2 | 1.76 | $11,179 | $5,303 | **PASS** |
| 4 | Playbook cell: OPEN_DRIVE_A when vixchg = flat | d-playbook | 4 (12-23) | 0.9 | $7,525 | $795 | **PASS** |
| 5 | Playbook cell: IB_EXT when tod = 1200-1400 | d-playbook | 4 (12-23) | 0.97 | $4,803 | $2,413 | **PASS** |
| 6 | Equal-risk book of wave-1 near-misses (rule M) | s-book | 1-2 | 10.6 | $59,336 | $6,427 | fail 1 (periods) |
| 7 | neighbour A- (cap 0.20) = O5 + S4-5m + ACDC (= the MFFU-fit intraday part of A) | s-combo | 4 (12-23) | 3.62 | $33,480 | $5,077 | fail 1 (neighbours) |
| 8 | Fisher ACD A trade | orb | 1-2 | 4.25 | $22,669 | $2,825 | fail 1 (periods) |
| 9 | Regime switch: 4-vote day class (gamma, compression, slope, vol stretch), |S|>=2, VXN>q90 stand aside | s-regime | 4 (12-23) | 3.5 | $21,927 | $12,363 | fail 1 (placebo) |
| 10 | Turtle System 1 rules on 1h bars, held multi-day [multi-day reference] | s-trend | 1-2 | 3.73 | $17,107 | $6,776 | fail 1 (es) |
| 11 | Dual Thrust (day version) | orb | 1-2 | 1.21 | $11,850 | $32 | fail 1 (periods) |
| 12 | the book + live ATLAS ($250 a trade) | s-book | 1-2 | 15.73 | $74,498 | $44,333 | fail 2 (placebo, es) |
| 13 | Turtle System 1 rules on 1h bars, held multi-day [session form] | s-trend | 1-2 | 3.73 | $14,064 | $6,084 | fail 2 (placebo, es) |
| 14 | Open-Drive | auction | 1-2 | 0.82 | $6,739 | $3,316 | fail 2 (sharpe, es) |
| 15 | Monthly effect: long trading days -1..+9 | s-calendar2 | 1-2 | 2.26 | $5,078 | $1,704 | fail 2 (placebo, sharpe) |
| 16 | Fisher ACD C trade (failed A) | orb | 1-2 | 0.75 | $3,937 | $2,765 | fail 2 (placebo, sharpe) |
| 17 | Night after a down day | calendar | 1-2 | 2.26 | $3,757 | $8,917 | fail 2 (placebo, sharpe) |
| 18 | Opening drive vs fade after a large overnight move (gap >= 0.5 ATR; 10:00 close vs open decides, stop beyond the 30-min range) | s-overnight | 4 (12-23) | 1.07 | $19,339 | $-1,264 | fail 3 (periods, placebo, sharpe) |
| 19 | Regime switch by VXN stretch vs 10-day mean only | s-regime | 4 (12-23) | 9.78 | $16,415 | $13,523 | fail 3 (placebo, sharpe, neighbours) |
| 20 | Playbook cell: IB_EXT when gapdir = with | d-playbook | 4 (12-23) | 1.87 | $13,578 | $6,818 | fail 3 (periods, es, neighbours) |
| 21 | New RTH extreme at lunch (12:00-13:25) continues to 15:55 | s-tod | 4 (12-23) | 2.13 | $9,759 | $1,403 | fail 3 (periods, sharpe, es) |
| 22 | Lunch-range break after 13:30 toward the late side | s-tod | 4 (12-23) | 1.79 | $6,431 | $-991 | fail 3 (periods, sharpe, es) |
| 23 | Trend day after the first hour (open at one end, holding the other) | trend | 1-2 | 0.72 | $2,984 | $3,994 | fail 3 (periods, placebo, neighbours) |
| 24 | London continuation into NY (London move >= 0.25 ATR -> with it at 09:30, stop beyond the London extreme, flat 15:55) | s-overnight | 4 (12-23) | 1.75 | $2,741 | $4,023 | fail 3 (placebo, sharpe, neighbours) |
| 25 | Wide IB -> contained day, fade the break | auction | 1-2 | 0.72 | $1,992 | $8,473 | fail 3 (placebo, sharpe, month_share) |
| 26 | Dash for cash: short the month-end liquidity sale day (T-3 under T+2, T-2 under T+1) | s-calendar2 | 1-2 | 0.23 | $1,349 | $544 | fail 3 (placebo, sharpe, neighbours) |
| 27 | Day-after-FOMC drift (direction of the 14:00-15:55 Fed-day move, next RTH session) | s-events | 4 (12-23) | 0.15 | $673 | $-337 | fail 3 (periods, placebo, sharpe) |
| 28 | Same members, no gate (reference) | s-regime | 4 (12-23) | 40.61 | $163,186 | $4,293 | fail 4 (placebo, sharpe, es, neighbours) |
| 29 | Williams volatility breakout, swing (first profitable open) | s-volbreak | 1-2 | 3.46 | $19,543 | $-260 | fail 4 (periods, placebo, sharpe, es) |
| 30 | Wyckoff spring / upthrust, daily range | s-volume | 1-2 | 0.21 | $9,768 | $-1,290 | fail 4 (periods, placebo, sharpe, es) |
| 31 | Macro announcement-day premium | calendar | 1-2 | 0.79 | $9,428 | $-3,408 | fail 4 (periods, placebo, sharpe, es) |
| 32 | Overnight -> intraday reversal (fade the overnight return at 09:30, stop beyond the ON extreme, flat 15:55) | s-overnight | 4 (12-23) | 4.86 | $7,446 | $-16,557 | fail 4 (periods, placebo, sharpe, month_share) |
| 33 | POC magnet inside value | auction | 1-2 | 0.41 | $6,876 | $962 | fail 4 (placebo, sharpe, es, month_share) |
| 34 | Overnight inventory correction | auction | 1-2 | 2.19 | $4,666 | $-1,033 | fail 4 (periods, placebo, sharpe, es) |
| 35 | Connors RSI(2) (long > SMA200 / short < SMA200, exit SMA5) | s-dailyrev | 1-2 | 0.1 | $3,933 | $744 | fail 4 (periods, placebo, sharpe, neighbours) |
| 36 | Open-Test-Drive | auction | 1-2 | 0.61 | $2,644 | $-3,009 | fail 4 (periods, placebo, sharpe, month_share) |
| 37 | Holy Grail 60m (ADX14 > 30 rising, EMA20 touch) | s-raschke | 4 (12-23) | 0.04 | $1,901 | $-573 | fail 4 (periods, placebo, sharpe, es) |
| 38 | Single-print fill | auction | 1-2 | 0.86 | $1,860 | $12,583 | fail 4 (periods, placebo, sharpe, neighbours) |
| 39 | Release-hour range (08:30-09:30) break at the open, CPI/NFP/PPI/RS days | s-events | 4 (12-23) | 0.73 | $1,735 | $846 | fail 4 (periods, placebo, sharpe, month_share) |
| 40 | Pre-holiday, one session (last NYSE day before each holiday) | s-calendar2 | 1-2 | 0.2 | $945 | $-511 | fail 4 (periods, placebo, sharpe, es) |
| 41 | Variance risk premium long | calendar | 1-2 | 1.54 | $840 | $6,915 | fail 4 (periods, placebo, sharpe, es) |
| 42 | T1 on Thursdays only | s-tod | 4 (12-23) | 0.77 | $398 | $1,174 | fail 4 (placebo, sharpe, es, month_share) |
| 43 | Holy Grail 15m | trend | 1-2 | 0.17 | $249 | $-645 | fail 4 (periods, placebo, sharpe, month_share) |
| 44 | VIX term-structure backwardation long | calendar | 1-2 | 0.25 | $243 | $1,261 | fail 4 (periods, placebo, sharpe, neighbours) |
| 45 | Playbook cell: EMA_PULLBACK when onr = high | d-playbook | 4 (12-23) | 1.08 | $14 | $2,230 | fail 4 (placebo, sharpe, es, neighbours) |
| 46 | Dow Theory non-confirmation at PDH/PDL | xmarket | 1-2 | 1.28 | $-20 | $587 | fail 4 (periods, placebo, sharpe, neighbours) |
| 47 | GGR-INTRA pairs (open 2 sigma, close at crossing) | xmarket | 1-2 | 0.69 | $-123 | $302 | fail 4 (periods, placebo, sharpe, neighbours) |
| 48 | Poor high / low repair | auction | 1-2 | 0.54 | $-1,724 | $-2,215 | fail 4 (periods, placebo, sharpe, month_share) |
| 49 | Meta-label live ATLAS signals (take / skip), boosting regressor on trade R | s-ml | 1-2 | 3.82 | $-2,162 | $36,015 | fail 4 (periods, placebo, sharpe, es) |
| 50 | Hourly direction 10:00-15:00, logistic (triple barrier 1 sigma, 60 min) | s-ml | 1-2 | 5.03 | $-2,625 | $4,413 | fail 4 (periods, placebo, sharpe, es) |
| 51 | Power of Three / AMD | ict | 1-2 | ? | $0 | $6,339 | fail 4 (periods, es, neighbours, month_share) |
| 52 | Regime switch by prior range / ATR20 only | s-regime | 4 (12-23) | 13.24 | $79,724 | $-5,584 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 53 | book A + live ATLAS ($250 a trade) | s-combo | 4 (12-23) | 12.31 | $72,467 | $42,963 | fail 5 (placebo, sharpe, es, neighbours, month_share) |
| 54 | Regime switch by 20-day slope / ATR20 only | s-regime | 4 (12-23) | 11.99 | $58,886 | $1,475 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 55 | A- + live ATLAS ($250 a trade) | s-combo | 4 (12-23) | 8.81 | $48,636 | $42,981 | fail 5 (placebo, sharpe, es, neighbours, month_share) |
| 56 | Regime switch, families swapped (diagnostic) | s-regime | 4 (12-23) | 8.49 | $26,210 | $-4,053 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 57 | 5-minute ORB, first-candle direction | orb | 1-2 | 4.93 | $13,433 | $-5,072 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 58 | Double 7s (long > SMA200, 7-day low close in, 7-day high close out) | s-dailyrev | 1-2 | 0.16 | $10,708 | $-4,891 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 59 | Supertrend(10,3) 1h, stop and reverse [multi-day reference] | s-trend | 1-2 | 3.03 | $8,575 | $-3,589 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 60 | Supertrend(10,3) 1h, stop and reverse [session form] | s-trend | 1-2 | 3.03 | $8,219 | $-2,990 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 61 | Regime switch by dealer gamma sign only | s-regime | 4 (12-23) | 8.48 | $7,266 | $19,416 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 62 | Elder Triple Screen intraday (1h MACD-hist tide, 15m Force Index wave) | trend | 1-2 | 7.43 | $7,138 | $-1,471 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 63 | Turtle System 1 rules on 4h bars, held multi-day [multi-day reference] | s-trend | 1-2 | 0.84 | $6,687 | $-1,693 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 64 | Turtle System 1 rules on 4h bars, held multi-day [session form] | s-trend | 1-2 | 0.84 | $6,625 | $-1,318 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 65 | NY AM session reversal (London H/L raid) | ict | 1-2 | 2.18 | $5,295 | $-4,600 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 66 | Playbook cell: OPEN_DRIVE_A when onr = mid | d-playbook | 4 (12-23) | 0.66 | $4,744 | $616 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 67 | Volume breakout, 5m | s-volume | 1-2 | 2.27 | $4,155 | $308 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 68 | Open-Rejection-Reverse | auction | 1-2 | 1.51 | $3,451 | $1,277 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 69 | Afternoon trade toward the late extreme, first-hour extreme as the stop (14:00) | s-tod | 4 (12-23) | 3.8 | $3,266 | $160 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 70 | Playbook cell: IB_EXT when vixchg = down | d-playbook | 4 (12-23) | 0.99 | $3,179 | $1,703 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 71 | Crabel NR4 breakout, 3-session hold | s-volbreak | 1-2 | 0.94 | $3,084 | $-2,752 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 72 | Lunar cycle: long the new-moon window (+-7 calendar days) | s-calendar2 | 1-2 | 2.49 | $2,804 | $-733 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 73 | Crabel NR7 breakout, 3-session hold | s-volbreak | 1-2 | 0.6 | $1,905 | $-1,471 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 74 | Clenow core: EMA50/100 filter, 50-day close breakout, 3 ATR(100) trailing [multi-day reference] | s-trend | 1-2 | 0.05 | $1,406 | $-592 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 75 | No demand / no supply, 5m | s-volume | 1-2 | 2.49 | $1,269 | $2,760 | fail 5 (placebo, sharpe, es, neighbours, month_share) |
| 76 | 3-Day High/Low method (exit SMA5) | s-dailyrev | 1-2 | 0.12 | $1,154 | $617 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 77 | Playbook cell: OPEN_DRIVE_A when pdtype = trend | d-playbook | 4 (12-23) | 0.48 | $780 | $1,017 | fail 5 (placebo, sharpe, es, neighbours, month_share) |
| 78 | Supertrend(10,3) daily, stop and reverse [multi-day reference] | s-trend | 1-2 | 0.14 | $563 | $979 | fail 5 (placebo, sharpe, es, neighbours, month_share) |
| 79 | Retail-sales 08:30 15-min range break (RS-only days) | s-events | 4 (12-23) | 0.17 | $537 | $-779 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 80 | Raschke 3-10 First Cross, 60m | s-raschke | 4 (12-23) | 0.55 | $93 | $2,077 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 81 | ISM 10:00 15-min range break | s-events | 4 (12-23) | 0.36 | $66 | $2,036 | fail 5 (placebo, sharpe, es, neighbours, month_share) |
| 82 | Playbook cell: EMA_PULLBACK when vixchg = up | d-playbook | 4 (12-23) | 0.87 | $-17 | $488 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 83 | Turn of the month, one session at a time (NYSE days -1..+3) | s-calendar2 | 1-2 | 0.9 | $-35 | $1,530 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 84 | GGR daily NQ/ES ratio (60-day z) | xmarket | 1-2 | 0.05 | $-296 | $-2,226 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 85 | Daily direction, logistic (triple barrier 1 sigma, 09:30 -> 15:55) | s-ml | 1-2 | 1.5 | $-783 | $525 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 86 | 80% rule | auction | 1-2 | 0.99 | $-1,033 | $-1,859 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 87 | Daily direction, gradient boosting (triple barrier 1 sigma, 09:30 -> 15:55) | s-ml | 1-2 | 0.89 | $-1,091 | $1,725 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 88 | 15:50 close-imbalance window: day move >= 1% -> with it 15:50 -> 16:00 | s-tod | 4 (12-23) | 1.14 | $-1,929 | $-602 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 89 | Turtle Soup Plus One daily, held 4 days | s-raschke | 4 (12-23) | 0.1 | $-2,012 | $-2,299 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 90 | Raschke 3-10 First Cross, 15m | s-raschke | 4 (12-23) | 2.19 | $-2,115 | $3,972 | fail 5 (periods, placebo, sharpe, es, neighbours) |
| 91 | Raschke Turtle Soup Plus One | revert | 1-2 | 0.1 | $-2,180 | $-1,017 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 92 | Oops! (open beyond the prior RTH extreme, stop entry back through it, stop beyond the day's extreme, exit at the close) | s-overnight | 4 (12-23) | 1.26 | $-4,282 | $-7,134 | fail 5 (periods, placebo, sharpe, es, month_share) |
| 93 | Crabel ID/NR4 ORB | orb | 1-2 | 0.26 | $-6,515 | $-1,770 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 94 | Taylor 3-day cycle buy / short-sell day, held to the sell day | s-raschke | 4 (12-23) | 0.92 | $-6,993 | $-2,164 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 95 | CISD after a key-level sweep | ict | 1-2 | 1.57 | $-15,790 | $-229 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 96 | Raschke Holy Grail | revert | 1-2 | 2.42 | $-23,702 | $2,650 | fail 5 (periods, placebo, sharpe, neighbours, month_share) |
| 97 | neighbour A+ (cap 0.40) = O5 + ACDA + DUAL + S4-5m + ACDC | s-combo | 4 (12-23) | 9.14 | $55,558 | $6,325 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 98 | IBS < 0.2 long / > 0.8 short, close to next close | s-dailyrev | 1-2 | 1.66 | $12,973 | $-3,062 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 99 | Taylor buy / short-sell day, day-flat | s-raschke | 4 (12-23) | 0.92 | $5,767 | $-6,203 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 100 | Narrow IB -> range extension | auction | 1-2 | 1.24 | $1,452 | $201 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 101 | Turtle Soup (Raschke) | ict | 1-2 | 0.24 | $1,018 | $148 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 102 | Climax / stopping volume, daily | s-volume | 1-2 | ? | $591 | $-787 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 103 | Turtle Soup daily, held 4 days | s-raschke | 4 (12-23) | 0.26 | $559 | $-4,347 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 104 | Clenow core: EMA50/100 filter, 50-day close breakout, 3 ATR(100) trailing [session form] | s-trend | 1-2 | 0.05 | $344 | $-367 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 105 | Turtle System 2 daily 55/20, 2N [multi-day reference] | s-trend | 1-2 | 0.1 | $111 | $-582 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 106 | ICT Turtle Soup at PDH/PDL | ict | 1-2 | 1.03 | $-88 | $-8 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 107 | Supertrend(10,3) daily, stop and reverse [session form] | s-trend | 1-2 | 0.14 | $-184 | $1,305 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 108 | Both break together: prior-day high / low breakout only when ES also broke | s-leadlag | 4 (12-23) | 2.38 | $-225 | $1 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 109 | Prior-day close magnet | revert | 1-2 | 1.49 | $-236 | $-1,769 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 110 | ADX Gapper | trend | 1-2 | 0.13 | $-441 | $-1,219 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 111 | Overnight NQ/ES relative move z at the RTH open, fade, two-leg dollar-neutral spread | s-leadlag | 4 (12-23) | 0.32 | $-483 | $1,713 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 112 | Holy Grail daily signal, day-flat | trend | 1-2 | 0.01 | $-523 | $0 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 113 | AVWAP from overnight high/low: acceptance break | s-vwap | 1-2 | 4.62 | $-695 | $-1,571 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 114 | Supertrend(10,3) 4h, stop and reverse [session form] | s-trend | 1-2 | 0.95 | $-804 | $-1,141 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 115 | ES-confirms-NQ 30-min ORB | xmarket | 1-2 | 3.34 | $-999 | $4,498 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 116 | EMA ema_lon_vix in NY AM 09:30-12:00 | s-atlasx | 1-2 | 0.92 | $-1,011 | $-1,855 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 117 | Market and VXN same direction -> fade next day | xmarket | 1-2 | 0.25 | $-1,036 | $-3,000 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 118 | Momentum Pinball (LBR/RSI first-hour break) | trend | 1-2 | 0.6 | $-1,065 | $-752 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 119 | Turtle System 2 daily 55/20, 2N [session form] | s-trend | 1-2 | 0.1 | $-1,099 | $-117 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 120 | VXN/VIX ratio stretch -> long NQ next day | xmarket | 1-2 | 0.11 | $-1,539 | $-300 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 121 | Full gap and go (open outside the prior range, unfilled and still outside at 10:00 -> with the gap) | s-overnight | 4 (12-23) | 1.34 | $-1,798 | $1,628 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 122 | AVWAP from prior-day high/low: acceptance break | s-vwap | 1-2 | 3.32 | $-1,851 | $-834 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 123 | No demand / no supply, daily | s-volume | 1-2 | 0.05 | $-2,009 | $-1,132 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 124 | EMA ema_lon_vix in Asia 18:00-02:00 | s-atlasx | 1-2 | 0.07 | $-2,037 | $1,010 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 125 | Turtle System 1 daily 20/10, 2N, skip-after-winner [session form] | s-trend | 1-2 | 0.15 | $-2,524 | $-1,266 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 126 | SMT divergence at the overnight (Globex) high / low, NY AM, reclaim confirm | s-leadlag | 4 (12-23) | 1.55 | $-2,582 | $-1,130 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 127 | Turtle System 1 daily 20/10, 2N, skip-after-winner [multi-day reference] | s-trend | 1-2 | 0.15 | $-2,649 | $-1,177 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 128 | Opening gap full fill | revert | 1-2 | 2.23 | $-2,872 | $-1,759 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 129 | ICT Silver Bullet (NY AM 10-11) | ict | 1-2 | 1.12 | $-3,043 | $-2,933 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 130 | Keltner 10-day moving-average rule (daily) | s-volbreak | 1-2 | 0.53 | $-3,150 | $-6,823 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 131 | Supertrend(10,3) 4h, stop and reverse [multi-day reference] | s-trend | 1-2 | 0.95 | $-3,201 | $-1,498 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 132 | Asia range -> London breakout | orb | 1-2 | 4.21 | $-3,362 | $-1,668 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 133 | ID/NR4 breakout, 3-session hold | s-volbreak | 1-2 | 0.25 | $-3,585 | $-2,588 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 134 | ES leads NQ: 15-minute residual catch-up (NQ fades its residual vs ES) | s-leadlag | 4 (12-23) | 9.38 | $-4,348 | $3,809 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 135 | Value-area acceptance | auction | 1-2 | 2.19 | $-4,368 | $1,980 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 136 | Afternoon drift with the day from the open (14:00 -> 15:55) | s-tod | 4 (12-23) | 4.7 | $-4,419 | $2,153 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 137 | Climax / stopping volume, 5m | s-volume | 1-2 | 1.1 | $-4,606 | $-2,896 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 138 | First 5-minute candle break | orb | 1-2 | 4.94 | $-4,709 | $-8,294 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 139 | ON extreme as the NY target (10:00, neither ON extreme taken -> toward the nearer one, target = it) | s-overnight | 4 (12-23) | 1.51 | $-5,213 | $-2,072 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 140 | Halloween indicator (Nov-Apr long) | calendar | 1-2 | 2.48 | $-5,294 | $-674 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 141 | Hourly direction 10:00-15:00, gradient boosting (triple barrier 1 sigma, 60 min) | s-ml | 1-2 | 9.41 | $-5,408 | $1,539 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 142 | Bollinger Method III W-bottom / M-top | revert | 1-2 | 3.82 | $-5,444 | $1,190 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 143 | VWAP pullback on a trend day (one-sided first hour) | s-vwap | 1-2 | 0.3 | $-5,638 | $-1,254 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 144 | Raschke 80-20 | revert | 1-2 | 0.69 | $-6,416 | $-4,913 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 145 | Gao r1 on high first-half-hour volume days | s-momentum | 1-2 | 1.56 | $-7,311 | $-15 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 146 | Partial gap fill (open inside the prior range, gap >= 0.10 ATR -> fade to the prior close, 1:1) | s-overnight | 4 (12-23) | 1.95 | $-7,325 | $1,831 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 147 | Gao r1 on high first-half-hour volatility days | s-momentum | 1-2 | 1.56 | $-7,507 | $778 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 148 | Raschke Turtle Soup | revert | 1-2 | 0.28 | $-7,683 | $-1,352 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 149 | Dealer-gamma regime switch: last 30 min momentum if GEX < median, reversal if >= | s-momentum | 1-2 | 4.48 | $-7,732 | $188 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 150 | London killzone reversal | ict | 1-2 | 1.63 | $-8,196 | $216 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 151 | Crabel NR7 ORB | orb | 1-2 | 0.72 | $-8,218 | $-4,012 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 152 | Volume breakout, daily | s-volume | 1-2 | 0.04 | $-8,220 | $-3,497 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 153 | Opening gap 50% fill | revert | 1-2 | 2.23 | $-9,007 | $-2,374 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 154 | Overnight high/low fade at the open | revert | 1-2 | 3.08 | $-10,011 | $-1,559 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 155 | London open range breakout | orb | 1-2 | 4.92 | $-10,787 | $3,784 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 156 | Judas swing at the NY open | ict | 1-2 | 2.45 | $-11,020 | $-4,499 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 157 | ATR channel breakout EMA20 +/- 2 ATR10 (daily) | s-volbreak | 1-2 | 0.24 | $-11,028 | $-3,909 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 158 | Gao timing: first and second-to-last half hour agree | s-momentum | 1-2 | 2.42 | $-12,196 | $-67 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 159 | MACD macd_sweep in Asia 18:00-02:00 | s-atlasx | 1-2 | 1.65 | $-12,966 | $-9,488 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 160 | First-30-min direction (RTH only) traded 14:00 -> 15:55 | s-tod | 4 (12-23) | 4.7 | $-14,898 | $3,792 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 161 | SMT divergence NQ vs ES | ict | 1-2 | 0.85 | $-18,984 | $-22,267 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 162 | ICT 2022 Mentorship model | ict | 1-2 | 2.29 | $-19,368 | $-6,777 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 163 | AVWAP from overnight low/high: support/resistance hold | s-vwap | 1-2 | 4.48 | $-23,477 | $-10,942 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 164 | VWAP 2-SD band re-entry fade | s-vwap | 1-2 | 4.64 | $-28,403 | $-6,408 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 165 | AVWAP from prior-day low/high: support/resistance hold | s-vwap | 1-2 | 3.24 | $-35,487 | $4,895 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 166 | VWAP 2-SD band fade | revert | 1-2 | 4.08 | $-50,224 | $-8,065 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 167 | Crabel stretch ORB | orb | 1-2 | 4.65 | $-74,649 | $-22,832 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 168 | Intraday periodicity: each half hour traded in the sign of its own 40-day mean | s-momentum | 1-2 | 60.69 | $-88,302 | $-20,621 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 169 | ICT Silver Bullet (NY AM 10-11) | ict | 1-2 | ? | $0 | $2,900 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 170 | ICT 2022 Mentorship model | ict | 1-2 | ? | $0 | $-8,263 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 171 | Judas swing at the NY open | ict | 1-2 | ? | $0 | $-2,867 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 172 | London killzone reversal | ict | 1-2 | ? | $0 | $-496 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 173 | SMT divergence NQ vs ES | ict | 1-2 | ? | ? | ? | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 174 | CISD after a key-level sweep | ict | 1-2 | ? | $0 | $-447 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 175 | Turtle Soup (Raschke) | ict | 1-2 | ? | $0 | $-938 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 176 | ICT Turtle Soup at PDH/PDL | ict | 1-2 | ? | $0 | $-3,024 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 177 | NY AM session reversal (London H/L raid) | ict | 1-2 | ? | $0 | $-2,258 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 178 | Dual momentum NQ vs ES (monthly) | xmarket | 1-2 | ? | $0 | $-14 | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
| 179 | ATLAS only on event days (derived from quant/events V1, 12-20; no run) | s-events | 4 (12-23) | ? | ? | ? | fail 6 (periods, placebo, sharpe, es, neighbours, month_share) |
