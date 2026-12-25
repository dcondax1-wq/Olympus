# d-itch: do the stocks inside NQ tell us what NQ does next? (written Fri 2026-12-25 before any day was analysed)

**Data.** 12 full Nasdaq days (ITCH 5.0): Nov 28 (half day), Dec 8, 9, 10, 11, 12, 16, 17, 18 2025; May 15, May 18, Jun 12 2026.
QQQ + NVDA AAPL MSFT AVGO AMZN GOOGL GOOG TSLA META PLTR NFLX AMD COST CSCO MU (fixed list, big Nasdaq-100 names of late 2025).
Nasdaq's own book only: other exchanges' trades and quotes are not in it. NQ: data/NQ_5m.csv (all 12 days), NQ_1m.csv (the 3 days of 2026).
**Clock.** Row s = what happened in [s, s+1), book as it stood just before s+1. Signal known at s+1. Used 09:45-15:59 ET (half day to 12:59);
a target must end by 16:00 (13:00).
**Split.** Calibration = Nov 28 + Dec 8 (basket weights, model coefficients, thresholds). Test = the other 10 days, all later. One look.

**Features** (L = look-back seconds; scale = trailing 30-min RMS of the 1-s value, at least 15 min, times sqrt(L); $ = shares x mid):
A basket OFI (best-level order flow imbalance, Cont/Kukanov/Stoikov, in $) · B basket signed trades (visible + hidden, in $) · C basket book
imbalance (time-weighted best size, mean of last min(L,60) s) · D QQQ's own OFI · E QQQ's own book imbalance · F gap = basket return minus QQQ
return over L · G breadth = share of the 15 names with positive OFI, minus one half. Basket = weights from non-negative least squares of
QQQ 10-s returns on the 15 stocks' 10-s returns on the calibration days.

**Tests** (two-sided unless said; unit of evidence = the DAY, t-test over 10 daily values; never seconds)
- Q1 (42): daily rank correlation of A-G with QQQ's mid return over the next H = 1, 5, 30, 60, 300, 900 s, L = min(H, 300). Also shown,
  not tested: the same with 1, 2, 5 s delay.
- Q2 (6): do the stocks ADD anything to QQQ's own tape? Out-of-sample R2 of a linear model (fit on calibration) with D, E, QQQ's own past return
  (L) against the same plus A, B, C, F; target scaled by trailing volatility; paired by day; per H.
- Q3a (8): NQ itself. At each 5m bar open: A, B, F (L=300), C (last 60 s) against NQ's open-to-close move of the next 5 and 15 minutes.
- Q3b (8, 3 days, description only): the same at each 1m bar open (L=60), next 1 and 5 minutes.
- Q4 (8): money. The full Q2 model; trade its sign when |forecast| is above the 95th / 99th percentile of calibration, H = 30, 60, 300, 900 s, enter
  2 s late, no overlap, QQQ move put on 1 MNQ at that day's NQ price. Cost $1.90 + 1 tick each fill = $2.90. Net $ per trade and per day.
- Q5 (2): QQQ at a new 30-min high / low (first touch, 10-min cool-down): basket OFI of the last 60 s against the move vs with it: does the
  next 5 / 15 min differ?
- Described, not tested: who moves first at 100 ms steps, same-second explanation per stock, hidden trades, sweeps.
Total 74 tests (66 without Q3b). Pass inside the lane: Benjamini-Hochberg 5%. Placebo: features of day i against returns of day i+k (k=1..9).

**Known limits, fixed now.** 10 days cannot prove an NQ rule: nothing here can be graded A. A forecast of QQQ's next seconds is NOT a forecast
NQ traders can use: NQ may have moved first and these files have no NQ ticks. Only Q3 tests NQ itself. Any rule that looks good = a new
pre-registered test on tick data, never a trade.

## Addendum, 2026-12-25 16:17 ET (before any test day was looked at)

Cut-off by the clock, not by results: the single look at the test days happens when all 12 files are in, or at 18:10 ET (23:10 UTC)
with every test day complete at that moment, whichever comes first. Days not in by then are left out and named. Questions,
features and tests do not change; the p values use the number of days actually in. Grade C at best either way.
At this moment 8 of 12 days are in (2 calibration, 6 test). No result on a test day has been computed.
