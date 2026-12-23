# s-gatecheck: why every strategy came back FAILED (night 12-23, research only)

## Plain words
- **The test could not pass anything.** It was the test, not just the strategies. On 18,036 made-up strategies run on
  real NQ / ES 5m bars with a KNOWN edge planted in them, the foundry gauntlet passed **0%**, even a true PF 1.50 at 10 trades a week.
- **Two rules can never pass:**
  1. **Placebo + Holm.** 200 shuffles means the best possible p is 0.005. Holm across the wave's 125 strategies multiplies
     it by 125, so the best possible result is 0.62. The rule needs < 0.05. No strategy can pass this, whatever its edge.
     Both placebo rules failed all 128 real strategies for this reason alone.
  2. **Deflated Sharpe with n = 1405.** This needs an annual Sharpe of about 2.2. A real PF 1.20 strategy at 3 trades a week
     has about 0.9. It failed all 128 too.
- Even without those two, the rest of the gauntlet passes 0-3% of real PF 1.1-1.2 edges. The killers are: PF >= 1.15
  inside the 2-month FRESH window (only ~9 trades at 1 a week), and the ES rule, which only has 8.5 months of ES data.
- **Fix (pre-registered BEFORE re-scoring, commit 0a82588d, GATE_PREREG.md):** gate CG-1. False pass 0.0-0.7%, so about 1
  lucky pass per 128-strategy wave. It catches a real PF 1.20 edge 11% / 28% / 62% of the time (1 / 3 / 10 trades a week),
  and a PF 1.30 edge 21% / 51% / 87%.
- **Re-score of the 128 real strategies under CG-1 (no re-runs, no tuning): 1 passes, "Power of Three / AMD" (ICT lane).**
  CG-1 lets through about 1 lucky strategy per 128 (0.7% x 128 = 0.9), so one pass is what luck alone would give. It is a
  candidate for forward paper tracking. It is not proof and not a live change.

## Power: % of strategies with a known true edge that pass (1,002 simulated strategies per cell)
| true edge (after costs) | current gauntlet 1 / 3 / 10 a wk | killer | gauntlet minus the Holm placebo | CG-1 1 / 3 / 10 a wk |
|---|---|---|---|---|
| random entry (PF ~0.96) | 0 / 0 / 0 % | placebo Holm | 0 / 0 / 0 % | 0.1 / 0.4 / 0.0 % |
| PF 1.00 (no edge) | 0 / 0 / 0 % | placebo Holm | 0 / 0 / 0 % | 0.7 / 0.4 / 0.3 % |
| PF 1.10 | 0 / 0 / 0 % | placebo Holm, then DSR | 0 / 0 / 0 % | 3.7 / 8.3 / 20.1 % |
| PF 1.20 | 0 / 0 / 0 % | placebo Holm, then DSR | 0 / 0.1 / 3.3 % | 11.0 / 27.7 / 61.7 % |
| PF 1.30 | 0 / 0 / 0 % | placebo Holm, then DSR / periods | 0 / 1.4 / 30.8 % | 21.3 / 50.7 / 87.1 % |
| PF 1.50 | 0 / 0 / 0 % | placebo Holm, then DSR / periods | 0.3 / 20.9 / 74.3 % | 41.8 / 82.3 / 98.4 % |

What these edges are worth at $250 risk a trade (median of the simulations): PF 1.20 = $105 / $334 / $1,125 a month at
1 / 3 / 10 a week; PF 1.30 = $168 / $503 / $1,681; PF 1.50 = $265 / $805 / $2,680.

Rule by rule, PF 1.20 at 3 a week, current gauntlet: placebo side 100% fail, placebo time 100%, DSR(1405) 100%, neighbours 9%,
periods (PF >= 1.15 each) 91%, ES 2021-25 66%, best month 13%. (power.json has every cell and rule.)

## False pass: random-entry strategies (same costs, same trade counts)
Current gauntlet 0% (it passes nothing). CG-1: 0.1% / 0.4% / 0.0% at 1 / 3 / 10 a week. Worst no-edge cell (true PF 1.00, 1 a week): 0.7%.

## Which rules are too strict for the data we have
| rule | problem | CG-1 instead |
|---|---|---|
| placebo p < 0.05 after Holm over the wave | impossible with 200 shuffles (best 0.62) | raw side p <= 0.05 AND time p <= 0.05; the whole gate is calibrated so the wave gets about 1 false pass, not each rule |
| deflated Sharpe, n = 1405 | needs Sharpe ~2.2; kills every realistic edge | the plain Sharpe must be real (DSR n=1 >= 0.95) |
| PF >= 1.15 in each of 4 periods | a 2-month window with 9-26 trades is mostly noise | net > 0 in 2021-25, 2026 H1, Jul-Oct, AND net > 0 over all 2026 |
| ES net > 0 over "2021-25" | ES 5m only starts 2025-04-14 (8.5 months) | ES net > 0 over all the ES data |
| neighbours, best month <= 40% | fine | kept |

## Re-score (RESCORE.md, rescore.json): 128 pre-registered strategies (1405 variants; neighbours are sensitivity, not candidates)
**1 pass.** Fail counts per CG-1 rule: periods 115, placebo 121, Sharpe 119, ES 99, neighbours 94, best month 99.

**PASS: Power of Three / AMD** (ICT; Asia range, London takes one side, NY closes back over the midnight open; stop beyond
the London extreme). $ at $250 risk a trade, size follows the stop, costs in:
| period | trades | /wk | PF | net | $/month | max DD |
|---|---|---|---|---|---|---|
| 2021-10..2025-12 | 386 | 1.76 | 1.21 | $11,179 | $222 | $3,885 |
| 2026 H1 | 27 | 1.04 | 2.24 | $3,590 | $604 | $595 |
| 2026 Jul-Oct 16 | 11 | 0.71 | 1.15 | $236 | $66 | $1,267 |
| FRESH Oct 17-Dec 17 | 3 | 0.34 | all won | $1,477 | $725 | $0 |
Placebo side 0.015 / time 0.005; annual Sharpe 1.02 (DSR n=1 0.993); ES all data +$12,213 (but -$5,244 in Jul-Oct);
neighbours +$11,051 / +$11,508; best month 18%. MFFU evals: 50K 8.8% pass in ~49 days, 25K 30.9% in ~29 days.
Correlation with LIT / ATLAS days: 0.05 / 0.04.
**Red flags:** it trades less and less (1.8 a week, then 0.3 a week in FRESH, only 3 trades). The same rules on 1-minute
bars LOST in Jul-Oct (ICT lane, S4-1m). ES lost in Jul-Oct. One pass in 128 is what luck alone gives under CG-1.
Verdict: **forward paper tracking candidate, not a live card.**

**Closest misses (fail 1 rule):** Equal-risk book of wave-1 near-misses (s-book): fails periods (Jul-Oct -$404).
Fisher ACD A (orb): fails periods (Jul-Oct -$2,637). Turtle System 1 on 1h, multi-day (s-trend): fails ES (-$22,298).
Dual Thrust day (orb): fails periods (2026 H1 -$458, Jul-Oct -$990).

## The honest bottom line
- The old 0 survivors told us nothing. The test was blind.
- Under a fair test, 1 of 128 passes. That is about what luck gives, so this wave found no proven edge. That is "not proven", not
  "no edge": at 1-3 trades a week, 5 years of 5m data finds a real PF 1.2 edge only 11-28% of the time.
- To find small edges, you need more trades: faster setups (10 a week lifts PF 1.2 power to 62%), the 1-minute 2021-25
  history, or pooling markets. Wave design should aim for those.

## Files / re-run
universe.py (outcome table, 5 s), gatecheck.py (simulations, ~6 min on 3 cores: `--reps 334 --seed 1|2|3 --out sims_partN.csv.gz`),
gates.py (power tables -> power.json), search.py (the 720-gate calibration family -> search.csv), GATE_PREREG.md (the gate),
rescore.py (-> RESCORE.md / rescore.json). Method limits: the planted edge lives in the trade's side and stays the same size
all 5 years. Real edges fade, so real power is lower than these tables. Timings are random 15-minute RTH slots, stop 1.5x
ATR(14), one target at 2R, flat at the end of the day.
