# day-1215-regime-revert: DESIGN (pre-registered 2026-12-15 ~16:55 UTC, committed BEFORE any result was computed)

Paper research only. Nothing here trades, nothing is wired into server.py / engine/live.py / engine/lit_live.py.

## Question
Owner 2026-12-15: "research when these strategies were peaking, why they were peaking, not just a set rule". Family = mean
reversion / absorption / fades. Do they work only in a regime that is knowable BEFORE the entry, and does a walk-forward
regime gate make any of them tradeable now?

## Window (OWNER OVERRIDE, stated)
**2024-01-01 .. 2026-12-11 only.** Nothing before 2024 is used, not even for thresholds. This replaces the repo's usual
"2021-25 + both 2026 halves" check for this lane only.
- Training-only months: 2024-01 .. 2024-12 (gates warm up here; never reported as a result).
- **Out-of-sample (OOS): 2025-01 .. 2026-12-11** (the only numbers that count). OOS halves for stability: 2025 and 2026.

## Setups (all already coded in the repo; no new entry logic, no parameter changes)
Price versions on `data/NQ_5m.csv` (TradingView NQ1!), RTH, one trade per setup per day (first valid event), $2.90 per micro RT:
| code | what | source code |
|---|---|---|
| LT | level touch + close back inside (Jigsaw / classic absorption twin) | engine/of_flow.py (AJ/AS twin) |
| AKP | level touch + confirmation bar (Axia absorption + confirm twin) | of_flow (AK twin) |
| EXP | new session extreme + weak close (Valtos exhaustion twin) | of_flow (EX twin) |
| VCP | prior-day POC first touch (Trader Dale cluster twin; bar POC) | of_flow (VC twin) |
| PBP | absorption pullback pattern | of_flow (PB twin) |
| AP | new extreme bar closing back (absorption-at-extreme twin) | engine/of_hunt.py (AB twin) |
| DP | new extreme + failed follow-through (delta-exhaustion twin) | of_hunt (DE twin) |
| BP | VWAP 2-SD band fade | of_hunt (VB twin) |
| LP | LVN pullback | of_hunt (LV twin) |
| ZP | stacked-imbalance zone twin (included only if it fires on bars) | of_hunt (SZ twin) |
| ORR | Dalton open rejection reverse | research/day-1215-amt/amt.py |
| BALFAIL | look above / below a balance area and fail | amt.py |
| NPOC | naked POC magnet | amt.py |
| ONI | overnight inventory correction (fade the overnight imbalance) | amt.py |
Excluded as not this family: HPX/HCX, DPX/DFX, PD (drive continuation), OTD, BALGO, VMIG (trend lane).
Real footprint versions (AJ, AS, AK, EX, VC, PB, AB, DE, VB, LV, SZ) run on the ~110 real order-flow days
(2026-07-23..12-11) restored from night-1215-ofdata. Those days are all inside the OOS window; with ~2-60 trades each they are
reported as descriptive only, never as a verdict.

## Regime variables (all known before 09:30 ET of the trading day)
Daily values are taken from the **prior** trading day's row (strictly date < trade date):
- `gex` SqueezeMetrics GEX, `dix` DIX (data/GEX_1d.csv)
- `vix` VIX close, `vxn` VXN close
- `ts9` VIX9D / VIX, `ts3` VIX / VIX3M, `vvix` (data/CBOE_vol_1d.csv)
- `prng` prior RTH range / 20-day mean RTH range (ATR20 of prior days)
- `onr` overnight range (18:00 prior..09:25 today) / ATR20 (known at 09:30, every entry is >= 09:35)
- `news` CPI, NFP or FOMC-decision day (data/news/events.csv)

## Pre-registered hypotheses (direction fixed from theory BEFORE results; see WHY.md for sources)
Threshold = the median of that variable over the trailing 12 months of sessions strictly before the month it is applied to
(refit monthly). "Pass" = the day is allowed to trade.
- H1 positive gamma: trade only if prior GEX >= trailing median (dealers long gamma sell rallies / buy dips).
- H2 short-term calm: trade only if VIX9D/VIX <= trailing median.
- H3 contango: trade only if VIX/VIX3M <= trailing median.
- H4 balance yesterday: trade only if prior range/ATR20 <= trailing median.
- H5 quiet overnight: trade only if overnight range/ATR20 <= trailing median.
- H6 no news: skip CPI / NFP / FOMC-decision days.
- H7 = H1 and H6.
- H8 calm score: at least 3 of H1..H5 true, and H6.
- L (learned, walk-forward): each month, for each setup, on the trailing 12 months of that setup's trades, choose among
  {ungated} + {each of the 10 variables (gex, dix, vix, vxn, ts9, ts3, vvix, prng, onr) above / below its trailing median} +
  {H6} the gate with the highest training $/trade among gates with >= 20 training trades and training PF >= 1.2; if none
  qualifies the setup sits that month out. Applied to the next month only.
- Sensitivity only (not counted for survival): the same with a 6-month trailing window.

## Variants counted and correction
14 setups x 9 gated schemes (H1..H8, L) = **126 variants** (+14 ungated references). For each variant on OOS trades:
- p_mean: one-sided p that the mean $ per trade > 0 (t-test). **Holm over all 126.**
- p_placebo: share of 5,000 random subsets (same size) of that setup's ungated OOS trades with net $ >= the gated net
  (does the gate pick better than chance?).

## Survivor bar (all must hold, on OOS 2025-01..2026-12-11 only)
1. Holm-adjusted p_mean < 0.05 **or** (PF >= 1.3 and placebo p < 0.05 and both OOS halves net > 0) - the second branch is
   reported as a "lead", not a survivor.
2. PF >= 1.2 and net $ > 0 in 2025 and in 2026 separately.
3. >= 0.5 trades/week on its own (a portfolio of survivors can reach 2-4/week).
Survivors get: trades/week, win %, PF, net $, $/month, max DD $, Builder 25K (+$1,500, $1,000 EOD trailing) and 50K
(+$3,000, $2,000) pass / fail % within 10 and 30 trading days at 0.4 x room (research/day-1215-amt/amt.py eval_sim; the
worst intratrade excursion is taken as the full stop, conservative), and overlap with LIT / ATLAS trade days.
Only a survivor gets a paper module (OFF by default, imported by nothing live). Nothing goes live without the owner's yes.

## WHEN table
Monthly $ and PF per setup 2024-01..2026-12 (ungated, per micro) + the correlation of each month's $ with the monthly mean
of each regime variable (descriptive; selection is only ever made inside the walk-forward).
