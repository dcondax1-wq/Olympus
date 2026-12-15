# day-1215-flow: pre-registration (committed BEFORE any real-data run). Paper research only.

Owner 2026-12-15 ~10:50 ET: "Research famous strategies that revolve around absorption, order flow, AMT, DOM... Learn it. Learn
the data and come back good." This lane = order flow proper (footprint + DOM). AMT / Market Profile = lane day-1215-amt.

## What is frozen
The exact rules are the docstring + code of `engine/of_flow.py` (this commit). Any change after this commit = a new
pre-registration. 8 candidates, each with a price-only twin (same price event, flow condition ignored):

| id | setup (source) | flow condition | twin |
|---|---|---|---|
| HCX | HC first-hour CVD continuation, COMPLETE (Dalton/Axia trend day: hold the runner) | 09:30-10:25 CVD agrees with the price move | HPX price sign only |
| DFX | DF delta flip after a sweep of PDH/PDL/ONH/ONL, COMPLETE (Axia "stop run then reversal"; runner to the opposite RTH extreme) | close-back bar's delta against the sweep | DPX |
| AJ | absorption at a level, Jigsaw "3x the regular volume at a level" | footprint volume at L +/-2 ticks >= 3 x typical, aggressor into the level dominates | LT level touch + close back |
| AS | absorption, classic footprint: high volume, small range, delta against price, at a level | vol >= 1.5x 12-bar median, range <= median, delta into the level, close did not follow | LT |
| AK | AS + confirmation bar (Axia: wait for the turn), enter after confirmation | as AS | AKP touch + confirmation |
| EX | exhaustion print at a new RTH extreme (Valtos) | aggressor volume at the extreme tick <= 0.10 x bar mean per tick | EXP new extreme + weak close |
| VC | volume cluster: prior session footprint POC, first touch, responsive (Trader Dale) | bar delta responsive (buyers when touched from above) | VCP touch + close on approach side |
| PB | absorption pullback, one-time-framing continuation (Axia) | initiative bar high volume + delta with; pullback bar delta against, volume <= 0.6x | PBP price pattern |

Levels (AJ/AS/AK): PDH/PDL, ONH/ONL (15.5 h before 09:30), IB high/low (09:30-10:25, from 10:30), VWAP +/- 2 sd.

## Mechanics (all)
Entry next bar open; stop 1 tick beyond the structure extreme; risk 3..CAP pts; one trade/day/rule; out by 15:55.
Management "SO" as the sources teach (Jigsaw: "stop to break-even after the first scale-out"; Dale: target the next volume area;
Axia: hold while the line in the sand holds): half at +1R, then BE on the rest, runner to T2 = 3R (fades/PB), the opposite RTH
extreme (>= 2R) for DFX, the 15:55 close for HCX. 1 micro-equivalent ($2/pt), $2.90 a round trip. STRESS: -$2.45 per trade
(+4.9 ticks measured ATLAS slippage). HC / DF old fixed-2R numbers shown only as the known reference.

## Tests and the multiple-testing count
1. IN-SAMPLE SMOKE on the 110 real order-flow days (2026-07-23..12-11; never a verdict: all in SAMPLE forever).
   Per rule: trades, /week, win %, PF, net $, $/month, max DD, mean R, stress net, halves (split 2026-10-01), twin, flow-against,
   placebo p (2,000 random same-size picks from the pool of all price events), Holm over 8.
2. History (2021-10..2026-12) on TradingView NQ1! 5m: every TWIN (price-only, VC twin with a bar-spread POC) per year + 2026
   halves; HCX and DFX with the calibrated delta proxy (research/night-1215/ofdata, r 0.71 per 5m bar; first-hour CVD proxy is
   weaker, r ~0.5 at 30m). AJ/AS/AK/EX/VC/PB flow needs the real footprint / bar delta against price: NOT testable on the proxy.
3. Eval speed: Builder 25K (+$1,500 / $1,000 EOD trail) and 50K (+$3,000 / $2,000), rolling starts, 40% of room, size follows
   the stop (research/ofhunt-2026-12-14/run.py eval_speed).
4. The PC grades the real year (Nov 2025..Jul 22 2026 = outside SAMPLE) nightly: engine/of_flow_night.py (OFF switch
   LE_OFFLOW=0), ext post key "ofw". Frozen bar: >= 30 OOS trades, PF >= 1.3, net > 0, stress net > 0, both 2026 halves >= 0,
   beats its twin on mean R, placebo p < 0.10; else FAIL. Holm over 8 reported.
5. Diagnostic (no strategy): Cont-Kukanov-Stoikov style trade-flow imbalance at 5m: corr(delta/vol this bar, next bar return)
   vs same-bar, on the 110 days.

Variants counted: 8 candidates + 8 twins, one management each. Nothing tuned after this commit.

## DOM (no strategy claims)
engine/dom_detect.py: iceberg/reload, pull/stack at a level, spoof (size pulled before touch) on the LE_DepthRec CSV format,
synthetic tests only (0 depth days exist).
