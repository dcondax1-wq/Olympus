# NQ PLAYBOOK: which setup, in which context (lane d-playbook, night 12-23)

Research only. Nothing here changes a bot. PREREG `PREREG.md` (commit 4287fdea, addendum A 27015197), code `run.py`,
every cell in `cells.csv`, machine copy `playbook.json`, every trade in `trades.csv.gz`.
Data: NQ 5m futures 2021-10-18 .. 2026-12-22, costs in (1 tick slip each fill, $1.90 per micro), one target at 2R,
stop 1 tick beyond the setup's extreme, flat 15:55. **A = 2021-25, B = 2026**, judged separately.

## The honest headline
- **300 cells tested** (10 setups x 12 contexts, one context at a time), **224 had enough trades**
  (minimum **30 trades in 2021-25 and 20 in 2026**).
- **8 cells are good in both periods** (avg R > 0 and PF >= 1.15 in each), **20 are bad in both**
  (avg R < 0 and PF < 0.87 in each).
- **Multiple-testing check (Benjamini-Hochberg, 10% false-discovery rate, p = the weaker period's one-sided t-test): 0 good
  and 0 bad cells pass.** Holm: 0. With 224 cells, a few "good in both" cells are what luck alone produces. So everything
  below is a **lean, not a proven edge**. None of it is ready for money.
- No setup is profitable on its own in both periods (table "Baseline"). Context matters more than the setup, but not by enough
  to prove it yet.
- Sizing warning: at a fixed $250 risk, tight-stop setups (SWEEP, VWAP_REJECT, EMA_PULLBACK) lose much more than at 1 MNQ,
  because a 6-10 point stop means 12-20 micros and the commission eats the edge. Pros' tight sweeps don't survive our costs.

## Plain-words playbook (leans, strongest first)
1. **Trade the IB break only in the gap's direction** (gap up -> only the upside break of the 10:30 range). 2021-25 PF 1.37,
   2026 PF 1.61, +$10,121 / +$6,830 at 1 MNQ, ~2 trades a week. Closest to significant (p 0.07).
2. **IB breaks that come at midday (12:00-14:00) are better than the morning ones.** PF 1.39 / 1.69.
3. **Opening drive (first 15 min runs >= 10% of a normal day with almost no pullback through the open): go with it only when
   the overnight range was normal** (not tiny, not huge) or VIX did not move much yesterday. PF 1.34 / 1.28 and 1.38 / 1.33.
   Only ~0.6 trades a week.
4. **Trend-day EMA20 pullback only after a big overnight range.** PF 1.48 / 1.49; after a normal overnight range it loses.
5. **IB break after a VIX down day** is mildly better (PF 1.26 / 1.50).

## Never trade this (bad in both periods; still not proven, but no reason to take them)
- **Break-and-retest of the prior-day / overnight high-low**: loses in every way we cut it; worst after a trend day, on a medium
  gap, against the gap, and on positive-GEX days. Drop the setup.
- **Anything trend-following on a high-impact news day** (IB break, EMA pullback, VWAP reject): PF 0.62-0.81 both periods.
- **Gap fade at the open after a big overnight range** (PF 0.79 / 0.41).
- **Sweep-and-reclaim after a small overnight range** (PF 0.73 / 0.62). The sweep setup as a whole lost 2021-25 (PF 0.73) and
  only worked in 2026 (PF 1.23): a 2026-only edge, the same thing the LIT research found.
- **VWAP reclaim on imbalance days (open outside yesterday's range), after 14:00, or on no-gap days.**
- **Failed auction at the overnight extreme between 10:30 and 12:00, and on balance days.**

## Baseline (each setup with no filter)
| setup | when | trades 21-25 / 26 | win % | avg R | PF | $ at 1 MNQ | $ at $250 risk | trades/wk | p (weaker period) |
|---|---|---|---|---|---|---|---|---|---|
| EMA_PULLBACK | all = all | 975 / 214 | 34% / 37% | -0.04 / +0.03 | 0.95 / 1.03 | $-1,347 / $+349 | $-20,142 / $-547 | 4.45 / 4.22 | 0.615 |
| FAILED_AUCTION | all = all | 547 / 116 | 35% / 36% | -0.03 / +0.03 | 0.90 / 1.01 | $-3,806 / $+113 | $-9,675 / $+807 | 2.49 / 2.29 | 0.583 |
| IB_EXT | all = all | 1106 / 237 | 46% / 44% | +0.03 / +0.01 | 1.07 / 1.11 | $+5,440 / $+3,116 | $+6,382 / $+2,192 | 5.04 / 4.67 | 0.433 |
| OPEN_DRIVE | all = all | 5 / 5 | 60% / 40% | +0.80 / +0.19 | 2.74 / 1.02 | $+482 / $+12 | $+523 / $-112 | 0.02 / 0.10 | 0.406 |
| OPEN_DRIVE_A | all = all | 324 / 60 | 45% / 45% | +0.20 / +0.15 | 1.38 / 0.96 | $+9,186 / $-422 | $+11,337 / $-183 | 1.48 / 1.18 | 0.189 |
| OPEN_FADE | all = all | 433 / 114 | 34% / 32% | -0.02 / -0.09 | 0.98 / 0.74 | $-470 / $-3,413 | $-4,752 / $-3,065 | 1.97 / 2.25 | 0.372 |
| RETEST | all = all | 985 / 198 | 32% / 29% | -0.06 / -0.15 | 0.82 / 0.88 | $-7,328 / $-1,598 | $-23,942 / $-7,843 | 4.49 / 3.90 | 0.103 |
| SWEEP | all = all | 504 / 117 | 30% / 38% | -0.16 / +0.10 | 0.73 / 1.23 | $-4,487 / $+1,418 | $-27,009 / $+2,402 | 2.30 / 2.31 | 0.763 |
| VWAP_RECLAIM | all = all | 1277 / 288 | 40% / 44% | +0.00 / +0.03 | 0.93 / 1.11 | $-7,173 / $+3,301 | $-4,488 / $+2,749 | 5.82 / 5.68 | 0.481 |
| VWAP_REJECT | all = all | 885 / 196 | 31% / 37% | -0.11 / +0.08 | 0.87 / 1.08 | $-3,394 / $+743 | $-33,969 / $+1,318 | 4.04 / 3.86 | 0.774 |

OPEN_DRIVE as first written fired 10 times in 5 years (too strict on 5m bars); OPEN_DRIVE_A (addendum A) is the usable version.

## Best 10 (good in both periods; only 8 cells qualify)
| setup | when | trades 21-25 / 26 | win % | avg R | PF | $ at 1 MNQ | $ at $250 risk | trades/wk | p (weaker period) |
|---|---|---|---|---|---|---|---|---|---|
| OPEN_DRIVE_A | onr = mid | 145 / 30 | 44% / 47% | +0.17 / +0.17 | 1.34 / 1.28 | $+3,772 / $+1,086 | $+4,744 / $+980 | 0.66 / 0.59 | 0.233 |
| IB_EXT | gapdir = with | 411 / 108 | 53% / 51% | +0.16 / +0.15 | 1.37 / 1.61 | $+10,121 / $+6,830 | $+13,578 / $+6,608 | 1.87 / 2.13 | 0.073 |
| OPEN_DRIVE_A | vixchg = flat | 197 / 30 | 45% / 43% | +0.22 / +0.14 | 1.38 / 1.33 | $+5,454 / $+1,162 | $+7,525 / $+1,158 | 0.90 / 0.59 | 0.289 |
| IB_EXT | tod = 1200-1400 | 212 / 45 | 49% / 53% | +0.11 / +0.18 | 1.39 / 1.69 | $+4,709 / $+2,445 | $+4,803 / $+2,413 | 0.97 / 0.89 | 0.087 |
| EMA_PULLBACK | onr = high | 237 / 59 | 36% / 44% | +0.04 / +0.23 | 1.48 / 1.49 | $+3,418 / $+1,212 | $+14 / $+2,230 | 1.08 / 1.16 | 0.331 |
| IB_EXT | vixchg = down | 218 / 50 | 48% / 52% | +0.04 / +0.06 | 1.26 / 1.50 | $+3,970 / $+2,545 | $+3,179 / $+2,271 | 0.99 / 0.99 | 0.318 |
| OPEN_DRIVE_A | pdtype = trend | 105 / 21 | 39% / 52% | +0.03 / +0.48 | 1.23 / 1.26 | $+1,992 / $+654 | $+780 / $+1,016 | 0.48 / 0.41 | 0.394 |
| EMA_PULLBACK | vixchg = up | 190 / 50 | 35% / 40% | +0.02 / +0.08 | 1.32 / 1.18 | $+2,033 / $+446 | $-17 / $+488 | 0.87 / 0.99 | 0.421 |

## Worst 10 (lowest avg R in the better period, all are bad in both)
| setup | when | trades 21-25 / 26 | win % | avg R | PF | $ at 1 MNQ | $ at $250 risk | trades/wk | p (weaker period) |
|---|---|---|---|---|---|---|---|---|---|
| IB_EXT | news = news | 104 / 37 | 31% / 30% | -0.26 / -0.22 | 0.65 / 0.78 | $-3,979 / $-1,568 | $-5,324 / $-1,763 | 0.47 / 0.73 | 0.123 |
| OPEN_FADE | onr = high | 122 / 39 | 29% / 28% | -0.16 / -0.23 | 0.79 / 0.41 | $-2,127 / $-3,298 | $-4,330 / $-2,689 | 0.56 / 0.77 | 0.124 |
| SWEEP | onr = low | 172 / 40 | 29% / 30% | -0.18 / -0.15 | 0.73 / 0.62 | $-1,321 / $-950 | $-10,910 / $-850 | 0.78 / 0.79 | 0.247 |
| EMA_PULLBACK | news = news | 82 / 30 | 30% / 20% | -0.14 / -0.47 | 0.81 / 0.63 | $-580 / $-656 | $-4,153 / $-3,435 | 0.37 / 0.59 | 0.176 |
| VWAP_REJECT | news = news | 79 / 42 | 30% / 29% | -0.14 / -0.16 | 0.62 / 0.79 | $-1,167 / $-447 | $-3,763 / $-2,017 | 0.36 / 0.83 | 0.223 |
| RETEST | pdtype = trend | 368 / 65 | 30% / 26% | -0.11 / -0.22 | 0.72 / 0.78 | $-4,622 / $-917 | $-13,583 / $-3,361 | 1.68 / 1.28 | 0.096 |
| EMA_PULLBACK | onr = mid | 406 / 102 | 30% / 32% | -0.14 / -0.11 | 0.68 / 0.80 | $-4,000 / $-1,022 | $-18,343 / $-3,319 | 1.85 / 2.01 | 0.196 |
| FAILED_AUCTION | tod = 1030-1200 | 169 / 40 | 31% / 32% | -0.16 / -0.11 | 0.74 / 0.71 | $-2,873 / $-1,228 | $-8,991 / $-809 | 0.77 / 0.79 | 0.292 |
| RETEST | onr = low | 359 / 58 | 31% / 29% | -0.09 / -0.14 | 0.78 / 0.84 | $-3,160 / $-609 | $-11,365 / $-2,742 | 1.64 / 1.14 | 0.215 |
| RETEST | gap = med | 345 / 59 | 32% / 24% | -0.08 / -0.30 | 0.75 / 0.81 | $-3,621 / $-678 | $-9,426 / $-5,111 | 1.57 / 1.16 | 0.155 |

## All "never trade" cells (bad in both, sorted by p)
| setup | when | trades 21-25 / 26 | win % | avg R | PF | $ at 1 MNQ | $ at $250 risk | trades/wk | p (weaker period) |
|---|---|---|---|---|---|---|---|---|---|
| RETEST | pdtype = trend | 368 / 65 | 30% / 26% | -0.11 / -0.22 | 0.72 / 0.78 | $-4,622 / $-917 | $-13,583 / $-3,361 | 1.68 / 1.28 | 0.096 |
| IB_EXT | news = news | 104 / 37 | 31% / 30% | -0.26 / -0.22 | 0.65 / 0.78 | $-3,979 / $-1,568 | $-5,324 / $-1,763 | 0.47 / 0.73 | 0.123 |
| OPEN_FADE | onr = high | 122 / 39 | 29% / 28% | -0.16 / -0.23 | 0.79 / 0.41 | $-2,127 / $-3,298 | $-4,330 / $-2,689 | 0.56 / 0.77 | 0.124 |
| RETEST | gap = med | 345 / 59 | 32% / 24% | -0.08 / -0.30 | 0.75 / 0.81 | $-3,621 / $-678 | $-9,426 / $-5,111 | 1.57 / 1.16 | 0.155 |
| RETEST | gex = pos | 848 / 188 | 32% / 29% | -0.05 / -0.17 | 0.86 / 0.83 | $-4,709 / $-2,062 | $-19,193 / $-8,286 | 3.87 / 3.71 | 0.161 |
| VWAP_RECLAIM | daytype = imbalance | 492 / 133 | 39% / 40% | -0.06 / -0.08 | 0.83 / 0.81 | $-7,114 / $-2,623 | $-7,917 / $-2,816 | 2.24 / 2.62 | 0.163 |
| EMA_PULLBACK | news = news | 82 / 30 | 30% / 20% | -0.14 / -0.47 | 0.81 / 0.63 | $-580 / $-656 | $-4,153 / $-3,435 | 0.37 / 0.59 | 0.176 |
| VWAP_RECLAIM | tod = 1400-1500 | 141 / 37 | 42% / 38% | -0.06 / -0.16 | 0.63 / 0.41 | $-3,920 / $-1,580 | $-2,662 / $-1,850 | 0.64 / 0.73 | 0.180 |
| EMA_PULLBACK | onr = mid | 406 / 102 | 30% / 32% | -0.14 / -0.11 | 0.68 / 0.80 | $-4,000 / $-1,022 | $-18,343 / $-3,319 | 1.85 / 2.01 | 0.196 |
| RETEST | onr = low | 359 / 58 | 31% / 29% | -0.09 / -0.14 | 0.78 / 0.84 | $-3,160 / $-609 | $-11,365 / $-2,742 | 1.64 / 1.14 | 0.215 |
| VWAP_REJECT | news = news | 79 / 42 | 30% / 29% | -0.14 / -0.16 | 0.62 / 0.79 | $-1,167 / $-447 | $-3,763 / $-2,017 | 0.36 / 0.83 | 0.223 |
| SWEEP | onr = low | 172 / 40 | 29% / 30% | -0.18 / -0.15 | 0.73 / 0.62 | $-1,321 / $-950 | $-10,910 / $-850 | 0.78 / 0.79 | 0.247 |
| RETEST | gapdir = against | 311 / 56 | 32% / 20% | -0.05 / -0.46 | 0.76 / 0.40 | $-3,489 / $-2,691 | $-6,853 / $-6,216 | 1.42 / 1.10 | 0.255 |
| VWAP_RECLAIM | gapdir = none | 302 / 30 | 37% / 43% | -0.05 / -0.10 | 0.83 / 0.64 | $-3,880 / $-1,259 | $-3,762 / $-1,126 | 1.38 / 0.59 | 0.291 |
| VWAP_RECLAIM | gap = small | 302 / 30 | 37% / 43% | -0.05 / -0.10 | 0.83 / 0.64 | $-3,880 / $-1,259 | $-3,762 / $-1,126 | 1.38 / 0.59 | 0.291 |
| FAILED_AUCTION | tod = 1030-1200 | 169 / 40 | 31% / 32% | -0.16 / -0.11 | 0.74 / 0.71 | $-2,873 / $-1,228 | $-8,991 / $-809 | 0.77 / 0.79 | 0.292 |
| FAILED_AUCTION | daytype = balance | 337 / 66 | 34% / 33% | -0.06 / -0.09 | 0.85 / 0.71 | $-3,469 / $-2,221 | $-7,458 / $-1,836 | 1.54 / 1.30 | 0.295 |
| RETEST | vix = 15-20 | 375 / 130 | 32% / 28% | -0.03 / -0.21 | 0.86 / 0.71 | $-2,119 / $-2,484 | $-5,980 / $-7,008 | 1.71 / 2.56 | 0.341 |
| VWAP_REJECT | vixchg = flat | 542 / 116 | 31% / 34% | -0.12 / -0.05 | 0.82 / 0.77 | $-2,742 / $-1,218 | $-24,279 / $-2,036 | 2.47 / 2.29 | 0.348 |
| SWEEP | gapdir = with | 193 / 50 | 32% / 34% | -0.11 / -0.01 | 0.70 / 0.83 | $-1,898 / $-499 | $-8,203 / $+350 | 0.88 / 0.99 | 0.486 |

(VWAP_RECLAIM gap = small and gapdir = none are the same trades by definition.)

## How it was done
- 10 setups defined mechanically in PREREG.md before any run (sweep + reclaim, break and retest, VWAP reclaim, VWAP reject,
  IB extension, opening drive (+ addendum A), gap fade, failed auction at the overnight extreme, trend-day EMA20 pullback).
- Contexts, all known before entry: day-type forecast (open inside / outside yesterday's range), overnight range vs 20-day,
  gap size, gap direction vs trade, VIX level, VIX change, GEX sign, high-impact news day, time of day, prior-day type,
  ES moving with / against the trade (ES data starts 2025-04-14, so its 2021-25 column is Apr-Dec 2025 only).
- Correction: Benjamini-Hochberg q = 0.10 over the 224 eligible cells, separately for "good" and "bad", with p = max of the two
  periods' one-sided t-test p (both periods must show it); Holm 0.05 as the strict line.
- Prior work reused, not redone: research/foundry auction (Open-Drive, IB narrow/wide), ict (turtle soup at PDH/PDL), s-vwap, orb
  all failed as stand-alone strategies; this map agrees (no setup works unfiltered in both periods).

## What would make a lean real
The IB-with-gap cell is the one to watch: re-test it on 1-minute bars once the 2021-25 1m history lands, with the strategy-test
protocol (placebo, ES check, fresh window). Re-run: `python -X utf8 research/discretion/d-playbook/run.py` (20 s).
