# POSEIDON (order-flow lane A): 6 new variants - RESULT 2026-12-01 (paper research only)

Pre-registered in DESIGN.md before any variant ran. Code `poseidon_lane.py` (pre-registered run, `results.json`, `run.log`),
`extra.py` (POST-HOC decomposition, `results_posthoc.json`, cannot change a verdict). Nothing in the repo, battery_results.json,
live_model*.json or any config was touched.

## Where POSEIDON stands (honest)
- Real tick order flow exists only for 2026-09-28..11-25 (43 trading days). None for 2026 Jan-Jun or 2021-25, and no new day
  reached the cloud since 11-26, so the "full-year out-of-sample" check has never run (research/orderflow/oos = 0 new days).
- Lane A today (first absorbed signal a day, E5, 2R), on the 1m path, costs in: 39 trades, 4.5/week, PF 1.83, +0.44R a trade,
  +$4,318 at $250 risk (= about $2,100 a month), max DD $1,735; first half +$3,391, second half only +$926.
  Engine's own 1-micro number: +$2,931, PF 2.40. Top 3 trades are most of the profit (levels-2026-11-28).
- The same level fade WITHOUT absorption (bar twin on NQ 5m bars) loses everywhere: 2021-25 PF 0.54 (-$2,007 a month at
  $250), 2026 H1 PF 0.66 (-$1,366 a month), Jul-Nov PF 0.98 (-$55). So all of POSEIDON's edge is the absorption read, and
  that read has only 43 days behind it.

## The 6 variants (tick days; $ at $250 risk a trade; A = Sep 28-Oct 26, B = Oct 27-Nov 25)
| variant | trades/wk | PF | $/month | A $ | B $ | max DD | +1 tick each side $/mo | p | Holm | Builder 25K pass/blow (43 days) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 lane A today | 4.5 | 1.83 | +$2,109 | +$3,391 | +$926 | $1,735 | +$1,970 | - | - | 41.9 / 27.9% | reference |
| V1 absorption + delta flip | 0.1 | 0 | -$124 | -$254 | 0 | $254 | -$125 | 0.97 | 1.0 | 0 / 0% | NO (fires once: a 10% delta flip after absorption almost never happens; median flip 0%) |
| V2 only at a higher-timeframe level (1h swing / prior week) | 2.6 | 0.86 | -$282 | -$150 | -$428 | $2,591 | -$362 | 0.99 | 1.0 | 0 / 65% | NO (loses both halves; twin also worse in H1 / Jul-Nov) |
| V3 exit on absorption at the profit side (4R cap) | 4.5 | 2.95 | +$3,974 | +$5,548 | +$2,590 | $1,818 | +$3,836 | 0.024 | 0.145 | 58.1 / 11.6% | NO, nearest miss (Holm > 0.10; the gain is the 4R cap, not the absorption exit) |
| V4 target = RTH VWAP | 4.5 | 2.02 | +$3,007 | +$5,730 | +$426 | $2,041 | +$2,868 | 0.25 | 1.0 | 51.2 / 18.6% | NO (loses to B0 in half B) |
| V5 half at 1R, rest 3R with stop to break-even | 4.5 | 1.95 | +$1,940 | +$3,043 | +$929 | $1,480 | +$1,801 | 0.63 | 1.0 | 44.2 / 25.6% | NO (less $ in A, tie in B) |
| V6 NY open only (first hour) | 4.0 | 1.74 | +$1,678 | +$2,423 | +$1,013 | $1,151 | +$1,563 | 0.59 | 1.0 | 41.9 / 25.6% | NO (loses A; = B0 minus 5 trades) |

Bar twin (no absorption, NQ 5m, $/month at $250; reference twin B0 = -$2,007 / -$1,366 / -$55 for 2021-25 / 2026 H1 / Jul-Nov):
V2 -$1,264 / -$1,589 / -$198; V4 VWAP -$1,602 / +$1,445 (PF 1.35) / +$402; V5 -$2,120 / -$1,167 / -$54; V6 -$1,744 / -$1,064 / -$92.
VWAP target is the only change that helps the plain level fade in all three spans (+$405 / +$2,811 / +$457 a month vs twin B0)
but the plain fade still loses in 2021-25, and on real ticks VWAP lost to 2R in half B. Not a pass.

## Post-hoc (descriptive, NOT tested, written after the run)
- V3 split in two: the absorption exit with the normal 2R target makes LESS than today (+$3,917 vs +$4,318; half B +$590 vs
  +$926). A plain 4R target alone makes +$10,964 (A +$7,710, B +$3,255). So V3's gain is the wider target on tight-stop trades
  (9 trades went 2R -> 4R), which v5/targets already saw as T3R (paired p 0.22). On the bar twin, 3R / 4R targets do not help
  consistently (2026 H1: 3R -$168 a month, 4R +$138; 2021-25 +$121 a month, p 0.15-0.23). Lead only, for the forward days.
- Eval numbers use 43 days and skip 8 of 39 trades whose 1-micro risk is above $250: a smoke test, not a forecast.

## Verdict
0 of 6 pass the pre-registered bar. POSEIDON stays paper on Sim; nothing to change. The only thing that can prove or kill it is
new tick days (the PC holds ~313 tick days per the 11-28 feed; the backfill never reached the cloud). Forward-log 2R vs 4R
target side by side on the paper lane (no order change) so the next 20+ days decide the target question honestly.
