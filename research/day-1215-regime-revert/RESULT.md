# Fades / absorption / mean reversion with a regime gate: RESULT (day-1215-regime-revert, 2026-12-15). Paper research only.

**Window: 2024-01-01 .. 2026-12-11 only (owner override).** Gates are walk-forward: each month's gate is learned only from the
12 months before that month and refit monthly. 2024 is warm-up. **Out-of-sample = 2025-01 .. 2026-12-11 (502 sessions).**
Pre-registered in `DESIGN.md`, commit 9b707672, before any result was computed. All $ are per 1 micro (MNQ), with $2.90 round trip costs in.

## The answer in one paragraph
In 2024-26 there was **no period when these setups "peaked"** in a way you could have caught in time. All 12 that fire on
bars lost money over the window (PF 0.17-1.03). Each had only 2-16 winning months out of 36. Good months did not carry over
into the next month (lag-1 correlation -0.31 to +0.27, about zero). Every one also lost in 2025 or in 2026. The theory for when fades work holds
up on paper (WHY.md): dealers long gamma sell rallies and buy dips, and news days and high volatility favour momentum. But it
does not rescue NQ fades. Prior-day GEX was positive on **97% of 2024-26 sessions**, so the market sat in the "fade-friendly"
regime almost all the time, and fades still lost. They lost in every third of GEX, VIX, VIX/VIX3M, DIX, VVIX, prior-day range
and overnight range (basket -$3.9 to -$9.7 a trade). They even lost before costs (about -$3.8 a trade gross). **None of the 126 pre-registered
gated variants survives** (Holm-adjusted p = 1.0 for all; none has PF >= 1.2 in both 2025 and 2026). The learned walk-forward
gate lowered PF for 7 of the 8 setups it traded and sat out the other 4 entirely. The one pattern that recurs is that a fade is less bad after a **quiet prior day**
(H4: prior-day range below its trailing median; the best pre-registered gate for 6 of 12 setups). It only reaches break-even (PF 0.6-1.31), and
only the trend lane can use that information. On the 91 real order-flow days the footprint versions also lose, gated or not,
on 1-58 trades each. **Owner decision: none. Nothing to switch on; no paper module built (nothing survived).** Keep NQ fades
in "Tested and rejected", now including the regime-gated version.

## WHY (WHY.md has the sources), pre-registered hypothesis -> what 2025-26 out-of-sample said
| # | hypothesis (known before 09:30) | source | OOS result (sum over 12 setups) |
|---|---|---|---|
| H1 | prior GEX >= trailing median (dealers long gamma) | SqueezeMetrics GEX paper; Baltussen et al. JFE 2021 | lower PF than ungated for 7 of 12; GEX < 0 on only 2.9% of days, so the split is "very long vs long gamma" |
| H2 | VIX9D/VIX <= median (calm near term) | Gao et al. JFE 2018 (momentum on volatile days) | best gate for ORR only (+$464, n 36, lost 2025) |
| H3 | VIX/VIX3M <= median (contango) | Cboe term structure; link to fades is opinion | small PF changes either way; no setup reaches PF 1 |
| H4 | prior-day range/ATR <= median (balance yesterday) | Dalton balance / trend-day logic | **best pre-registered gate for 6 of 12**, but at best break-even (AP +$126, NPOC +$21, ONI +$269 on 13 trades) |
| H5 | overnight range/ATR <= median | vendor claims, conflicting | worse for most setups |
| H6 | skip CPI / NFP / FOMC days | Gao et al.; Lucca-Moench | **wrong sign**: fades lost less on news days (-$2.7 vs -$7.2 a trade) |
| H7 | H1 and H6 | combination | no setup above PF 0.89 |
| H8 | 3 of H1-H5 and H6 | combination | AKP closest (PF 0.96, -$211) |
| L | learned gate (best of 19, refit monthly) | walk-forward | lower PF for 7 of the 8 it traded; sat out every month for 4 (LT, VCP, ONI, BALFAIL) |

## WHEN: 2024 / 2025 / 2026 per setup (all trades, ungated; trades, net $ per micro)
| setup | 2024 | 2025 | 2026 (to 12-11) | PF 24-26 | winning months | best quarter | month-to-month persistence |
|---|---|---|---|---|---|---|---|
| LT level touch + close back | 253, -821 | 247, -2,450 | 234, -1,544 | 0.74 | 9/36 | 2024Q4 +292 | -0.17 |
| AKP touch + confirmation | 227, -1,489 | 214, -1,605 | 185, -1,259 | 0.80 | 10/36 | 2024Q2 +353 | 0.00 |
| EXP exhaustion (new extreme, weak close) | 246, -1,401 | 231, -826 | 204, -3,202 | 0.76 | 13/36 | 2024Q1 +638 | -0.05 |
| VCP prior POC first touch | 42, -409 | 36, -893 | 19, +58 | 0.52 | 12/36 | 2026Q1 +270 | 0.16 |
| PBP absorption pullback | 229, -861 | 212, -1,589 | 189, -1,105 | 0.79 | 11/36 | 2025Q4 +205 | 0.23 |
| AP absorption at a new extreme | 247, -1,288 | 231, -78 | 204, -2,457 | 0.86 | 16/36 | 2024Q1 +781 | -0.15 |
| DP delta-exhaustion twin | 253, -2,597 | 241, +1,048 | 214, -2,499 | 0.89 | 13/36 | 2025Q2 +1,462 | 0.27 |
| BP VWAP 2-SD band fade | 209, -360 | 197, -810 | 176, -2,019 | 0.86 | 15/36 | 2024Q3 +929 | -0.31 |
| ORR open rejection reverse | 50, +1,095 | 44, -1,979 | 26, +1,229 | 1.03 | 15/36 | 2026Q1 +1,040 | 0.00 |
| BALFAIL look above / below and fail | 7, -26 | 8, -880 | 4, -288 | 0.17 | 2/36 | 2024Q1 +104 | -0.17 |
| NPOC naked POC | 44, +37 | 45, -800 | 21, -726 | 0.78 | 11/36 | 2024Q3 +938 | -0.03 |
| ONI overnight inventory fade | 28, -255 | 19, -696 | 20, -89 | 0.78 | 7/36 | 2026Q3 +774 | 0.05 |
| LP LVN pullback, ZP stacked-imbalance zone | never fire on bars (need a real profile / footprint) | | | | | | |
The basket of all 12 had **6 winning months out of 36**. Its best stretch (2024-06/07, +$1,519) was followed by five losing months.

## Gates: out-of-sample 2025-01 .. 2026-12-11 (per micro)
| setup | ungated: n, /wk, win %, PF, net $, $/mo, max DD | best pre-registered gate: n, PF, net (2025 / 2026), placebo p | learned gate L: n, PF, net | B25K pass % 10d / 30d (ungated) | B50K | days LIT/ATLAS don't trade |
|---|---|---|---|---|---|---|
| LT | 481, 4.8, 42, 0.71, -3,992, -167, -4,280 | H8 211, 0.78, -1,070 (-1,222 / +152), 0.14 | 0 trades | 6.3 / 7.6 | 6.8 / 7.6 | 21% |
| AKP | 399, 4.0, 48, 0.80, -2,865, -120, -2,865 | H8 183, 0.96, -211 (-756 / +545), 0.07 | 80, 0.69, -1,067 | 4.7 / 7.6 | 5.3 / 8.9 | 20% |
| EXP | 435, 4.3, 45, 0.74, -4,025, -168, -5,043 | H4 222, 0.94, -429, 0.015 | 39, 0.81, -274 | 5.4 / 9.2 | 7.1 / 10.7 | 20% |
| VCP | 55, 0.6, 38, 0.50, -834, -35, -927 | H4 32, 0.67, -273, 0.16 | 0 trades | 0 / 0.4 | 0 / 0.4 | 18% |
| PBP | 401, 4.0, 47, 0.78, -2,696, -113, -2,799 | H8 183, 0.81, -975, 0.35 | 40, 0.61, -548 | 5.3 / 6.6 | 6.6 / 7.4 | 20% |
| AP | 435, 4.3, 32, 0.87, -2,533, -106, -3,515 | H4 222, 1.01, +126 (+28 / +98), 0.07 | 81, 0.82, -683 | 6.5 / 11.4 | 8.0 / 13.3 | 20% |
| DP | 455, 4.5, 33, 0.94, -1,451, -61, -5,098 | H4 232, 1.00, -57 (+724 / -782), 0.32 | 137, 0.84, -1,211 | 13.9 / 21.5 | 15.4 / 20.8 | 20% |
| BP | 373, 3.7, 32, 0.82, -2,827, -118, -3,147 | H1 184, 0.94, -385 (+20 / -404), 0.12 | 86, 0.62, -1,344 | 6.5 / 9.3 | 6.9 / 9.9 | 19% |
| ORR | 70, 0.7, 36, 0.89, -749, -31, -2,630 | H2 36, 1.16, +464 (-289 / +753), 0.16 | 14, 0.25, -1,278 | 0 / 0 | 0.2 / 0.4 | 14% |
| BALFAIL | 12, 0.1, 0, 0.00, -1,168 | every gate 0 wins | 0 trades | 0 | 0 | 8% |
| NPOC | 66, 0.7, 21, 0.67, -1,527, -64, -2,576 | H4 33, 1.01, +21 (-162 / +183), 0.09 | 33, 0.57, -778 | 1.1 / 3.0 | 1.1 / 3.0 | 15% |
| ONI | 39, 0.4, 23, 0.75, -785, -33, -1,456 | H4 13, 1.31, +269 (-672 / +942), 0.16 | 0 trades | 3.4 / 7.2 | 3.4 / 7.2 | 23% |
- Holm over all 126 gated variants: **every adjusted p = 1.0**. No survivor and no lead (a lead needed PF >= 1.3, placebo p
  < 0.05 and both years positive; EXP|H4 has placebo p 0.015 but loses money). The 6-month-window sensitivity run is no better.
- Eval speed is ungated at 0.4 x room. "Fail 30d" is 0% everywhere only because the size shrinks to under 1 micro after
  losses; the account stalls, so in practice those are dead evals. Only about 20% of fade days are days when LIT and ATLAS
  don't trade, so fades would not add much new activity either.

## Real order flow (91 usable real footprint days 2026-07-23..12-11; descriptive only, all inside OOS)
| rule | ungated n, PF, net | gated by H8 (calm score + no news) n, PF, net |
|---|---|---|
| EX Valtos exhaustion | 58, 0.61, -873 | 27, 0.73, -251 (H2: 31, 1.23, +180) |
| LV LVN pullback | 30, 0.68, -437 | 17, 1.48, +256 |
| PB Axia absorption pullback | 27, 0.81, -122 | 13, 1.66, +105 |
| VB VWAP band fade (delta against) | 26, 0.62, -429 | 13, 0.30, -348 |
| SZ stacked imbalance zone | 23, 0.96, -26 | 13, 1.38, +127 |
| AB footprint absorption at extreme | 20, 0.63, -385 | 11, 0.59, -215 |
| DE delta exhaustion | 9, 0.65, -183 | 3, 1.16, +19 |
| AJ Jigsaw absorption / VC volume cluster | 2 / 1 trades | - |
The H8-gated LV / PB / SZ rows are +$105 to +$256 on 13-17 trades. That is noise-sized, chosen after the fact from 8 gates x 11
rules, and their bar twins lose out-of-sample under the same gate. Not a lead. The PC's tick year can re-grade these later.

## Post-hoc (not pre-registered; `explore.py` -> `explore.json`), fade basket $ a trade, 2024-26
GEX thirds low / mid / high: -5.9 / -6.7 / -7.4 (high gamma slightly WORSE). VIX: -5.2 / -6.6 / -8.3. Prior-day range: -3.9 /
-6.5 / -9.7. News days -2.7 vs other days -7.2. Every bucket of every variable is negative.

## Why it fails on NQ, in plain words
1. **The gamma story is about the S&P, and NQ outruns it.** SPX dealer gamma was positive 97% of the time, but NQ's
   2024-26 moves (AI rally, the April 2025 tariff crash and rebound, 2026 range expansion) ran through levels anyway.
2. **The stops sit where everyone's stops sit.** A stop 1 tick beyond a 5-minute extreme gets taken out by the next push
   most of the time (win rates of 32-48% at about 2R reward).
3. **Costs.** $2.90 a trade on 20-60 point risks is small, but the edge before costs is already negative (about -$3.8 a trade).

## Files
`DESIGN.md` (pre-registration), `WHY.md` (sources + hypotheses), `run.py` (study, about 1 min: `python -X utf8
research/day-1215-regime-revert/run.py`), `results.json` (tables only), `explore.py` / `explore.json` (post-hoc, labelled),
`test_regime_revert.py` (no look-ahead, walk-forward, Holm checks). Real order-flow days are restored per DATA.md, never committed.
The study reuses the setup code from `engine/of_flow.py`, `engine/of_hunt.py` and `research/day-1215-amt/amt.py`, copied
unchanged from branches day-1215-flow / day-1215-amt.
