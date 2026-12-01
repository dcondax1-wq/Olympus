# Lane factory-2: four pro-trader setups as strategy-factory specs (PRE-REGISTERED, written 2026-12-01 before any run)

PAPER RESEARCH ONLY. Harness: `tools/factory/` unchanged (costs $1.90/micro RT, 1 tk entry slip, 2 tk stop/time slip, target needs
1 tk through; PICK = 2026 Jan-Jun picks ONE variant by net $; CHECK = 2026 Jul-Nov; REF = 2021-25 (NQ 5m bars from 2021-11, VIX
daily from 2021-10-15); 500-run direction-flip placebo on CHECK+REF; Holm across the 4 specs; MFFU Builder 50K / 25K rolling evals;
portfolio "adds" vs LIT+ATLAS books). Run through `run_f2.py` = the same `run.main()` with `OUT_DIR` pointed at this folder so
nothing is written into the shared checkout. Batch tag `night-f2`. 4 specs x 4 variants = 16 pre-registered variants.

Common: NQ (MNQ $2/pt), 5m bars handed to signals(), $500 risk a trade (size follows the stop, qty = floor(500 / per-micro risk)),
market entry at the next 5m open, stop 1 tick beyond the structural extreme, one target, flat by 15:55 ET.
Rejected-list check: 9/21 EMA pullback and VWAP trend pullback (textbook lane) had no ADX thrust gate / first-pullback-only rule;
no H1/H2 two-leg count was ever tested; VIX was only a sizing / filter for LIT/ATLAS, never a stand-alone panic-day long;
ORB 5/15/30 + IB breaks were rejected ungated: ACD adds acceptance (2 closes past OR + A) + pivot-range side + narrow-CPR gate.

## 5. holy_grail_15m (Raschke Holy Grail)
- 15m bars built from the session's 5m bars (bucket = 15 min since 18:00 ET); a 15m bar exists only once its 3rd 5m bar (:10) is in
  (buckets missing it are dropped) -> only bars <= i are used. EMA20 and Wilder ADX(14) (+DI/-DI, Wilder smoothing) on those 15m
  bars from the 18:00 session open (overnight = warm-up; no prior-session carry).
- ARM long at a 15m bar k when ADX[k] > thr AND ADX[k] > ADX[k-1] > ADX[k-2] AND h[k] = highest high of the last 20 15m bars
  (a 20-bar high made while ADX > thr). Short mirror (20-bar low). A newer opposite arm replaces the current one.
- While armed: swing extreme = highest high (long) since the arm bar. TOUCH bar = the first later 15m bar with low <= EMA20
  (short: high >= EMA20). Target (variant "swing") = the swing high before the touch bar.
- TRIGGER: a 5m bar inside the next two 15m buckets after the touch bar that closes above the touch-bar high (short: below its low),
  signal bar open in 08:00-15:00 ET; enter next 5m open. Stop = 1 tick below the lowest low from the touch bar through the signal
  bar. Target = swing high, or 2R off the signal close (variant). If the swing target is not above the signal close: no trade.
- DISARM: ADX < 20, after one trigger attempt (trade or not), or if the 2-bucket window passes with no trigger (first pullback only).
  Max 2 signals a day.
- Variants (4): ADX thr {30, 25} x target {swing, 2R}. Expected 1.5-2.5 / week.

## 6. brooks_h2_5m (Al Brooks High 2 / Low 2)
- 5m bars, EMA20 on the whole session from 18:00 (warm-up overnight), ATR5 = mean true range of the last 14 5m bars.
- Bull context (checked on the bar before the pullback starts): EMA20[k] > EMA20[k-6] AND >= N of the last 20 closes above EMA20.
- Pullback start = the first lower-high bar (h < prior h) in a bull context. Trend high = highest high of the 20 bars before it.
- H1 = the first later bar with h > prior h (skipped). Then another lower-high bar. H2 = the next bar with h > prior h; it is a
  signal only if close in its top third ((c-l) >= 2/3 (h-l)) AND |low - EMA20| <= 0.3 x ATR5; else the count resets.
- Abort/reset: a close < EMA20 - 0.5 x ATR5, or a high above the trend high before H2.
- Signal bar open 09:40-15:00 ET, enter next open. Stop 1 tick below the pullback low (lowest low from the pullback start to H2).
  Target 2R off the signal close, or the trend high (no trade if it is not above the close). Max 2 a day. Mirror L2 for bears.
- Variants (4): context N {15, 12} of 20 x target {2R, trend high}. Expected 2-4 / week.

## 7. vix_stretch_long (Connors/Alvarez VIX stretch, day-2 intraday long)
- Signal from prior VIX closes only (data/VIX_1d.csv, dates < session date): "stretch3" = each of the last 3 VIX closes >= 1.05 x
  its own SMA10 (SMA ending at that close); "jump15" = last close / the close before >= 1.15.
- Long only. OR = 09:30-10:00 RTH high. Signal = the first 5m bar with open 10:00-12:25 (close by 12:30) that closes above the OR
  high; enter next open. Stop 1 tick below the RTH low so far (09:30 through the signal bar). Exit 15:55, or 2R off the signal close.
  1 a day. The optional NQ > 200-day SMA filter is NOT used (not in the 4 pre-registered variants).
- Variants (4): signal {stretch3, jump15} x exit {15:55, 2R}. Expected 0.3-0.6 / week: can pass only as an add-on (fails the
  1.5-5 / week gate by design; reported anyway).

## 8. fisher_acd_cpr (Mark Fisher ACD + pivot range)
- OR = 09:30-09:45 (three 5m bars). A = k x atr_d (factory 14-session daily ATR). Pivot range from the prior RTH H/L/C:
  P = (H+L+C)/3, M = (H+L)/2, band = [min(M, 2P-M), max(M, 2P-M)].
- Long: two consecutive 5m closes >= OR high + A, both bars opening 09:45-11:25 (second close by 11:30), AND the second close >
  band top. Short mirror (<= OR low - A, < band bottom). Enter next open. Stop 1 tick beyond the OR midpoint. Exit 15:55. 1 a day.
- Narrow-CPR gate: today's band width / prior RTH close < the 25th percentile of the same ratio over the 20 sessions before.
- Variants (4): k {0.10, 0.15} x gate {any day, narrow CPR}. Expected ~2 / week ungated, ~0.5 gated.

## Metrics / verdict (unchanged harness gates + owner rule)
Per split: trades, trades/week, win %, PF, net $, $/month, max DD $, 50K / 25K eval pass/fail % and median sessions. PASS = PICK
net > 0 & PF >= 1.2, CHECK net > 0 & PF >= 1.1, REF net > 0 & PF >= 1.05, 1.5-5 trades/week on CHECK (owner 2-4), Holm p < 0.05,
no look-ahead, adds to LIT+ATLAS. Adversarial extras on the picked variant of anything that is not a clear NO: +1 tick each side
(entry slip 2, exits 3) re-run, and a per-year table for 2022-2025.
