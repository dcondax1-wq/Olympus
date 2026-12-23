# s-vix PREREG (foundry wave 4, row 7; branch night-1223-s-vix). Written and committed BEFORE any P&L run.

Research only. NQ 5m (tools/quant/harness.py simulate: $1.90 per micro round trip + 1 tick slippage every fill, roll seams),
ES 5m (from 2025-04-14) for the second-market check. VIX / VXN daily closes from data/VIX_1d.csv, data/VXN_1d.csv, VIX3M
from data/CBOE_vol_1d.csv (CBOE indexes, already in data/; no new data). Every daily input uses closes up to D-1 only
(published 16:15 ET D-1, before the 09:30 ET entry on D). All rules intraday, flat 15:55 ET (fits every MFFU account).
Sizing: $250 risk a trade, micros = floor(250 / (stop pts x $2)), 1..40. Also shown at 1 MNQ.
ADR20 = mean of the prior 20 RTH ranges (09:30-16:00), D-1 and earlier.

Event counts were looked at before writing (counts only, no P&L): VIX < 13 has 0 days in 2021-22, 2025 and 2026, so the
absolute "VIX < 13" rule cannot be judged on 2026 at all; V3 uses the VIX's own 1-year percentile instead (the same idea,
regime-free). VIX/VIX3M >= 1 exits have 0 cases in Jul-Oct 2026, so V4 uses the one-day term-structure relief instead.

## Already tested (not re-run)
- Connors VIX stretch (VIX >= 1.05 x SMA10, long next day), VIX > SMA20 long, stretch + SMA200: 2026-12-07 quant vol lane, all FAIL.
- VIX/VIX3M >= 1 backwardation long (calendar C2, 2026-12-21) and VRP long (C3): FAIL.
- VXN/VIX ratio z >= 2 long NQ (xmarket S5): FAIL. VXN-VIX spread as a LIT/ATLAS gate (edge-b 11-22, quant step 4): FAIL.
- Vol-managed size for LIT / ATLAS (Moreira-Muir 2a-2c, 12-07): FAIL. Not yet tried on s-ibext, the first CG-1 pass.
What is new here: a ONE-DAY VIX jump (not the 10-day stretch) traded intraday, the spread as a regime for an opening-drive
rule (not a gate on LIT), low-VIX percentile ORB, a one-day term-structure relief, and vol-managed size on s-ibext.

## Rules (one parameter set each; neighbours = sensitivity only, never selection)
| id | name | source | rule | neighbours |
|---|---|---|---|---|
| V1 | VIX 1-day spike reversion | Whaley 2000 "investor fear gauge"; Connors & Alvarez, Short Term Trading Strategies That Work (buy fear spikes) | VIX close D-1 / close D-2 - 1 >= +0.15 -> day D long at the 09:30 open; stop entry - 0.5 x ADR20; no target; flat 15:55 | +0.10 / +0.20 |
| V2 | VXN-VIX gap regime, opening drive | Gao, Han, Li, Zhou 2018 (intraday momentum stronger on high-vol days); VXN-VIX = tech-specific fear | s = VXN - VIX at D-1; z = (s - mean60) / std60 over D-60..D-1. If z >= +1: at 10:00 go with the 09:30-10:00 move (sign of 09:55 bar close - 09:30 open; none if 0); stop 1 tick beyond the opposite extreme of 09:30-10:00; no target; flat 15:55 | z >= 0.5 / 1.5 |
| V3 | low-VIX range expansion (ORB) | Crabel, Day Trading with Short Term Price Patterns (range contraction -> expansion); low implied vol = compression | VIX D-1 at or below the 20th percentile of its trailing 252 closes (D-1 inclusive): 09:30-10:00 opening range; first 5m bar closing outside it between 10:00 and 12:00 -> enter at the next bar open that way; stop 1 tick beyond the other side; target 2R; one trade a day; flat 15:55 | 10th / 30th pct |
| V4 | term-structure relief | Simon & Campasano 2014; Fassas & Hourvouliades 2019 (VIX term structure predicts equity returns) | VIX/VIX3M at D-1 minus at D-2 <= -0.05 -> day D long at the 09:30 open; stop entry - 0.5 x ADR20; no target; flat 15:55 | -0.03 / -0.07 |
| V5 | vol-managed s-ibext | Moreira & Muir 2017 "Volatility-managed portfolios" on the first CG-1 pass (research/foundry/s-ibext, PREREG 043650cd) | exact s-ibext main signals (gap 0.10 ADR in the gap's direction, IB-mid stop, 2R, news skip); micros = floor(250 x w / (stop pts x 2)), 1..40, w = clip(median VXN of trailing 252 closes / VXN D-1, 0.5, 2) | clip [0.75, 1.5] / [0.33, 3] |

Variants: 5 main + 10 neighbours = 15 (plus s-ibext's own 315 for V5's signal selection, reported).

## Verdict
Main verdict CG-1 (WAVE2_BRIEF "Gate update 2026-12-23", research/foundry/s-gatecheck/gates.py CG): (1) net > 0 in
2021-25, 2026 H1, Jul1-Oct16 and all of 2026 (FRESH shown); (2) raw placebo side p <= 0.05 AND time p <= 0.05 (H.placebo,
300 shuffles); (3) DSR n=1 >= 0.95; (4) ES net > 0 over all ES data; (5) both neighbours net > 0 in 2021-25; (6) best month
<= 40% of net. Old STRONG / WATCH shown for reference (DSR with n = 15). Any CG-1 pass -> s-funded's MFFU sim
(research/foundry/s-funded/sprop mffu_sim, via the s-ibext wrapper). V5 also reported against unscaled s-ibext (same trades).
A pass is forward paper + red team, never a live change.
