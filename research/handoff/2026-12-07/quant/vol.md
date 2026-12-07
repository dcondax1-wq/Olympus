# Volatility-regime lane: 0 survivors out of 8 variants (paper research only)
Variants were written down before any run (DESIGN.md). Reproduce with `python3 vol_lane.py` (about 6 min).
Trades are NQ 5m, 1 MNQ, costs in, flat at 15:55, entry at the 09:30 open, stop 0.5 x ATR20, no target. Each day uses only data up to the prior close.
Skipped because they were already rejected: NR7/NR4/NR7-ID and inside-day breakouts (11-17, 11-23), VIX/GEX bucket sizing (11-17),
GEX day-type switch (11-22), VIX>25 downtrend gate (11-24). NR, inside-day and GEX appear only as labels in regime_daily.csv.

## Trade ideas (per 1 MNQ). Periods: 2021-10..24 / 2025 / 26H1 / 26Jul-Dec3
| variant | tr/wk | PF by period | net $ by period | ALL net, $/mo | maxDD | worst yr | p dir/time | DSR |
|---|---|---|---|---|---|---|---|---|
| 1a VIX >= 1.05xSMA10, long next day (Connors) | 1.26 | 0.97/1.27/1.37/0.48 | -734/+3538/+2061/-4698 | +166, $3 | 5619 | 2026 -2637 | .70/.39 | .07 |
| 1b VIX > SMA20, long (Whaley fear) | 2.10 | 1.00/1.19/1.04/0.61 | +161/+3226/+511/-4502 | -604, -$10 | 6877 | 2026 -3991 | .78/.47 | .06 |
| 1c 1a + NQ > SMA200 | 0.75 | 1.06/1.20/1.32/0.65 | +674/+1536/+1343/-1471 | +2082, $34 | 3245 | 2024 -1066 | .41/.30 | .15 |
| 3a range-expansion day (>=1.5xATR20, close in outer 25%) follow-through | 0.49 | 0.64/0.28/0.34/1.14 | -4348/-3187/-1435/+409 | -8561, -$139 | 12382 | 2025 -3187 | .99/1.0 | .00 |
| 3b 3a only when VIX > SMA20 | 0.34 | 0.86/0.27/0.00/1.13 | -1119/-2717/-1851/+325 | -5362, -$87 | 9801 | 2025 -2717 | .93/.99 | .01 |
Note: 3a loses in every period (the direction placebo gives p 0.99), so the fade looks attractive. That was not pre-declared,
and fading needs its own fresh test (it is close to the rejected "Crabel stretch / IB fade" family). Not counted as a survivor.

## Filters for the current bots: volatility-managed size (Moreira-Muir), w = clip(median-to-date sigma / sigma(D-1), 0.5, 2)
These use the stored base-size $ (current_trades.csv usd_base), 2021-10-19..2026-10-16. Pass needs a better daily Sharpe in 3 of 4 periods and in ALL, plus a permutation p < .05.
| variant | Sharpe base -> managed (4 periods) | ALL net $ base -> managed | ALL maxDD | periods better | perm p |
|---|---|---|---|---|---|
| 2a LIT, sigma = RV20 | -0.11->-0.42, .32->.30, 3.94->3.85, 3.28->3.22 | 44,551 -> 23,748 | 20.2k -> 30.3k | 0/4 | 1.00 |
| 2b ATLAS, sigma = RV20 | .29->.15, -.13->-.27, 4.48->4.30, 2.58->2.38 | 58,934 -> 36,398 | 28.2k -> 35.1k | 0/4 | 0.99 |
| 2c LIT+ATLAS, sigma = VXN(D-1) | .20->.04, .04->.06, 5.53->5.32, 4.10->3.96 | 103,484 -> 87,642 | 43.4k -> 54.5k | 1/4 | 1.00 |
Cutting size in high volatility hurts both bots in nearly every period. This matches the earlier ledger note that VIX 25+ is LIT's
best band. The opposite rule (more size when volatility is high) was NOT tested; doing it after seeing this would be post hoc.
Treat it as a hypothesis for a future pre-registered test. Do not use it as a rule.

## regime_daily.csv for the combine step (one row per CME trading day, 2021-10-18..2026-12-03)
Every column uses only information known before day D opens (closes up to D-1):
vix_prev, vix_sma20, vix_above_ma20, vix_stretch (>=1.05xSMA10), vxn_prev, vix_vix3m, backwardation (VIX > VIX3M),
gex_prev_bn (SqueezeMetrics GEX, $bn; the file has price/dix/gex, and GEX < 0 on 11.7% of days), gex_negative, dix_prev,
atr20_pts, rv20_pts, prev_range_x_atr, prev_nr7, prev_nr4, prev_inside, prev_exp (expansion day), volmgd_w_rv20/_vxn (the 2a-2c weights),
vol_regime: stress = backwardation; high = VIX >= its expanding 67th percentile; calm = <= 33rd percentile; else normal
(counts 74 / 124 / 553 / 573).
These are labels only. None of them has been shown to be a profitable filter here.

## Honest limits
- All 8 variants fail. Five are trade rules and none of those passes the per-period test or the placebo. Three are sizing filters,
  and all three lower the bots' Sharpe. VIX-based direction signals were positive in 2025 and 2026H1 and lost heavily in Jul-Dec 2026
  (Nov 2026 was VXN 27 and choppy). This repeats the 12-02 regime-brain result: VIX predicts range, not direction.
- The current-bot series end 2026-10-16, so the "Jul-Dec" period in the filter tests is really Jul to mid-October.
- The base-size $ ignores whole-micro rounding and the MFFU room and daily-loss caps. The verdict is the same at any scale, since the weights only rescale days.
- The 1a/1b/1c signals overlap heavily (correlated variants), so DSR with n=8 is, if anything, lenient. They fail anyway.
