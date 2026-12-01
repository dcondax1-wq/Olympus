# DOL engine (learned draw map + hybrid exits) for LIT + ATLAS: RESULT

**Verdict: NO. 0 of 60 pass.** None of the 12 hybrid exits beats today's exits in both 2026 halves for any bot. Keep every exit as it is.
No yes/no card. The map and the learned probabilities work and are honest (see "The engine"). Using them to exit trades still costs money.
Pre-registered in `DESIGN.md` (commit d11f5efc6, pushed before any number). Paper only. Nothing live changed.
Code: `engine/dol_map.py` (map + model), `draws.py` (training samples, walk-forward models), `hyb.py` (the 12 exit plans),
`lit_run.py`, `atlas_run.py`, `verdict.py`. Numbers: `lit_results.json`, `atlas_results.json`, `verdict.json`, `draw_stats.json`,
`models.json`. Hub data: `hub.json`. Tests: `tests/test_dol_map.py` (26/26).

## The engine (what's new)
- **Map** at any 5m bar, from closed bars only. It covers equal highs and lows, PDH/PDL, PWH/PWL, Asia / London / NY highs and lows,
  today's opening range, untapped 1h and 4h FVGs, old 1h swing highs and lows, and 00/50 round numbers. Each pool carries its distance
  (points, ATR, R), age, touches, tier, swept or not, side, clear path, obstacles, HTF bias (daily + 4h structure) and the
  30-minute displacement toward it. It takes 0.7 ms a map. The test changes every later bar and checks that the map stays identical.
- **Learned probability** that a pool is touched before the stop and before 16:00 ET. The model is a logistic regression, refit every
  month on the past only (first model 2022-02). Training used 815k pool-samples over 2021-10 .. 2026-11.
  Out of sample: AUC 0.83, Brier 0.120 vs 0.162 for the base rate. It is well calibrated: when it says 20% the pool hits 21%,
  and when it says 72% the pool hits 69%. On 2026 alone the structure features add a little over distance alone
  (AUC 0.827 vs 0.793).
- **What the draws do** (hit rate before the stop, all samples): a CLEAR pool (nothing in the way) is hit 41% of the time vs 14%
  for a blocked one. Opening range 25%, session H/L 24%, equal H/L 23%, round numbers 22%, 1h FVG 20%, PDH/PDL 15%,
  old 1h swings 12%, PWH/PWL 6%. Most of that is distance: the far pools are hit less often.

## The money ($ a month at fixed size; ATLAS $500 a trade, LIT live size; costs in)
| bot | exit | Jan-Jun 2026 (pick) | Jul-Nov 2026 | 2021-25 | PF H1 / H2 | max DD H1 / H2 | trades/wk H1 / H2 | eval 2-wk pass H1 / H2 | verdict |
|---|---|---:|---:|---:|---|---|---|---|---|
| **LIT (Zlarior)** | **today** | **$5,456** | **$1,698** | -$85 | 4.74 / 2.41 | -$2,247 / -$1,466 | 3.1 / 2.2 | 50K 42.9 / 33.0% | - |
| LIT | EVMAX (draw extends target) = the pick | $5,512 | $1,541 | -$72 | 4.78 / 2.28 | -$2,247 / -$1,471 | same | 46.2 / 39.0% | NO (loses Jul-Nov) |
| LIT | TRAIL (stop behind swept pools) | $3,578 | $1,517 | -$10 | 3.46 / 2.27 | -$2,283 / -$1,083 | same | 31.1 / 28.0% | NO |
| LIT | P13 (1/3 at most likely draw) | $4,626 | $1,431 | -$50 | 3.95 / 2.15 | -$2,384 / -$1,215 | same | 28.6 / 26.0% | NO |
| LIT | BLEND (half RR, half draw) | $3,947 | $1,323 | -$163 | 3.70 / 2.10 | -$2,247 / -$1,471 | same | 24.4 / 34.0% | NO |
| LIT | REV30 (exit when other side likelier) | $3,328 | $1,472 | -$371 | 3.61 / 2.19 | -$1,716 / -$1,766 | same | 36.1 / 34.0% | NO |
| **ATLAS all 3** | **today** | **$7,705** | **$3,234** | -$1,514 | 2.58 / 1.81 | -$3,064 / -$5,367 | 4.6 / 3.7 | 25K 57.1 / 41.0% | - |
| ATLAS all 3 | EVMAX | $7,355 | $3,412 | -$1,510 | 2.43 / 1.83 | -$4,158 / -$4,561 | same | 54.6 / 42.0% | NO (loses Jan-Jun) |
| ATLAS all 3 | TRAIL | $6,513 | **$4,012** | -$1,763 | 2.37 / 2.05 | -$3,064 / -$4,833 | same | 50.4 / 44.0% | NO (loses Jan-Jun, 2021-25) |
| ATLAS all 3 | P13 | $6,410 | $2,840 | -$1,672 | 2.37 / 1.75 | -$3,064 / -$4,516 | same | 50.4 / 36.0% | NO |
| ATLAS all 3 | BLEND | $5,819 | $3,427 | -$1,865 | 2.18 / 1.86 | -$3,064 / -$4,964 | same | 46.2 / 39.0% | NO |
| ATLAS all 3 | REV30 | $5,081 | $2,762 | -$2,501 | 2.11 / 1.70 | -$2,875 / -$4,745 | same | 39.5 / 43.0% | NO |
| **ATLAS EMA** | **today** | **$2,506** | **$2,316** | -$1,106 | 1.98 / 2.48 | -$4,764 / -$2,791 | 2.3 / 1.7 | | - |
| EMA | EVMAX | $2,506 (same) | $2,568 | -$1,123 | 1.98 / 2.64 | same | same | 57.1 / 43.0% | NO (not better Jan-Jun) |
| EMA | TRAIL | $2,264 | $2,702 | -$997 | 1.90 / 2.74 | -$4,764 / -$2,791 | same | 55.5 / 43.0% | NO (loses Jan-Jun) |
| **ATLAS MACD** | **today** | **$3,343** | **$480** | -$183 | 3.21 / 1.35 | -$3,107 / -$2,247 | 1.1 / 1.0 | | - |
| MACD | TRAIL | $2,437 | $884 | -$394 | 2.70 / 1.74 | -$3,107 / -$1,651 | same | 53.8 / 42.0% | NO |
| **ATLAS S/R** | **today** | **$1,856** | **$438** | -$226 | 3.32 / 1.41 | -$1,061 / -$3,143 | 1.1 / 1.0 | | - |
| S/R | REV30 | $1,768 | $500 | -$355 | 3.21 / 1.47 | -$1,061 / -$2,822 | same | 57.1 / 41.0% | NO |

All 60 rows are in `verdict.json` and `hub.json`. Every one is NO. Best raw p = 0.21 (EMA TRAIL); after Holm over 60 every p = 1.0.
Picks (best Jan-Jun among variants that beat today in Jan-Jun): LIT EVMAX only. It is +$56 a month in Jan-Jun and -$157 a month in Jul-Nov,
so it is NO. EMA / MACD / S/R / ATLAS-all have no pick, because nothing beats today in Jan-Jun. Identity: 0 mismatches
(LIT 638 trades, EMA 651, S/R 380, MACD 2,634 candidates, wrapped live lists 0). Trades per week never change.

## Plain answers to the owner
- **"Take partials at the draw" (P13 / P12 / P12BE / TRAILP).** The most likely draw at least 2R away is reached only about 22% of the
  time (LIT 21.9%, ATLAS 23.6%). When it is reached, the trade was usually a big runner anyway, so the partial sells a slice of the 5-8R
  days. LIT loses $830-1,360 a month in Jan-Jun and $270-380 in Jul-Nov. ATLAS all loses $1,300-2,500 a month in Jan-Jun; in Jul-Nov the partials lose $390-590 (TRAILP +$121). S/R's target is
  already 2R, so there is no draw between 2R and the target. Those rows equal today.
- **"Combination of RR and draw" (BLEND / EVMAX).** Half-and-half (BLEND) cuts the far targets and loses in Jan-Jun everywhere.
  "Keep the RR target, extend it when a strong draw sits beyond it" (EVMAX) is the closest to a win. It changes only 2-7% of trades.
  It is a coin flip: LIT +$56 then -$157, ATLAS -$350 then +$178.
- **"High / clear draws only" (CLEAR30 / CLEAR45).** A clear, HTF-aligned, likely draw at the far target almost never exists, so these
  mostly take the near draw. That repeats the rejected "first pool" result: -$2,900 a month for LIT in Jan-Jun, -$3,800 for ATLAS.
- **"Exit when the market wants the other side" (REV15 / REV30, the 12-01 hand-close).** The reversal read is right often enough to
  cut drawdown a little (LIT H1 DD -$1,716 vs -$2,247). But it also cuts trades that came back and ran, and that costs $2,100-2,600 a month
  for LIT in Jan-Jun. It is worst in 2021-25.
- **Stop trailing behind swept pools (TRAIL)** is the most interesting. It is the best Jul-Nov result for ATLAS: +$778 a month,
  with PF 2.05 vs 1.81 and the 25K 2-week pass at 44% vs 41%. EMA and MACD both gain in Jul-Nov. But it loses $1,190 a month in Jan-Jun
  and $250 a month in 2021-25. That is the same flip as the earlier lock and trail tests, so it is not a pick.

## Why it doesn't work (one line)
The learned map knows where price is LIKELY to go next (near pools, clear paths). The bots make their money on the UNLIKELY days
(5-8R runs). Any exit that listens to the likely draw sells those days, and the 2026 data says they pay for everything else.

## Latest map (hub.json, newest bar 2026-11-30 17:00 ET, 27,084.75)
HTF up (daily and 4h). Nearest draws: 27,100 / 27,150 / 27,200 above (round numbers, 92% / 67% / 50%), 27,050 / 27,000 below (83% / 62%); first real pool
below = NY low 26,892 (35%), above = PDH 27,238.
The highest probability x distance pool is the PDL at 26,768 (23%). The 12-01 hand-closed trade is after the last bar (not computable).
