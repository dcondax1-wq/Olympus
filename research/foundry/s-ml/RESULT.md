# s-ml RESULT: 0 STRONG, 0 WATCH, 5 FAIL (walk-forward machine learning, out of sample only)

**Plain words:** no model could call NQ's direction well enough to pay after costs, daily or hourly, and the ATLAS take/skip
model cut money. The models were right 51-52% of the time (OOS AUC 0.50-0.53): close to a coin flip. Nothing to wire, nothing for the owner.
This matches the 2026-12-07 ML lane and the WAVE 1211 meta-label study, now also with GEX / DIX, overnight move, de Prado triple
barriers, a threshold picked only on training folds, an hourly horizon and a $-based ATLAS label.

PREREG `0b7d6ca3` (committed alone, before any run). 15 variants (5 models x main + 2 neighbours). Costs in ($1.90 a micro + 1 tick
every fill). $ = $250 risk a trade, size follows the stop. **Out-of-sample months only** (first 252 trading days = training warm-up,
so "2021-25" here = Nov/Dec 2022 .. Dec 2025). ES-NQ spread feature OFF (ES intraday only from 2025-04-14), as pre-registered.

## The table ($/month at $250 risk; periods 2021-25 OOS / 2026 H1 / 2026 Jul 1-Oct 16 / fresh Oct 17-Dec 17)
| id | what | trades/wk | PF | $/month | max DD $ (2021-25) | p side / time | DSR | ES Apr-Dec 2025 | neighbours 2021-25 | 50K / 25K pass (median days) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ML1 | daily direction, logistic | 1.5 / 1.6 / 1.4 / 3.7 | 0.96 / 1.15 / 0.60 / 1.30 | -$21 / +$88 / -$248 / +$433 | 3,678 | 0.55 / 0.63 | 0.03 | $0 (stood aside) | -$1,507 / -$2,100 | 1% / 16% (40d) | FAIL |
| ML2 | daily direction, boosting | 0.9 / 3.4 / 1.0 / 1.7 | 0.92 / 1.14 / 2.04 / 0.86 | -$29 / +$174 / +$262 / -$117 | 3,156 | 0.38 / 0.31 | 0.06 | -$729 | -$251 / -$5,560 | 3% / 36% (129d) | FAIL |
| ML3 | hourly direction, logistic | 5.0 / 1.3 / 7.6 / 10.7 | 0.96 / 0.42 / 1.34 / 1.78 | -$69 / -$447 / +$747 / +$2,170 | 9,249 | **0.02** / 0.07 | 0.07 | +$350 | +$1,312 / +$687 | 39% (132d) / 27% (42d) | FAIL |
| ML4 | hourly direction, boosting | 9.4 / 7.7 / 6.8 / 10.3 | 0.96 / 0.91 / 1.11 / 1.33 | -$142 / -$251 / +$229 / +$1,090 | 8,841 | 0.26 / 0.40 | 0.01 | -$47 | -$372 / +$5,242 | 28% (68d) / 28% (29d) | FAIL |
| ML5 | ATLAS take/skip filter (R label) | 3.8 / 3.9 / 2.7 / 3.1 | 0.98 / 2.77 / 2.93 / 3.47 | filtered vs all ATLAS: -$2,162 vs +$1,683 / +$21,174 vs +$23,822 / +$7,867 vs +$7,597 / +$6,974 vs +$6,714 (net $) | 16,094 | random-skip 0.62 | - | - | depth 2 / 4 beat all-ATLAS (+$586 / +$4,470 total) | 46% (22d) / 38% (7d) vs all 48% / 38% | FAIL |

Correlation with live LIT / ATLAS days: ML1-4 between -0.05 and +0.04 (unrelated); ML5 0.79 with ATLAS (it is ATLAS).
Holding: all intraday, flat 15:55 -> fits every MFFU account. Full numbers: `results.json`, per-month thresholds in `theta_log`.

## The 3 closest and why they failed
1. **ML3 hourly logistic**: the only one with a real-looking side placebo (p 0.02) and both neighbours positive in 2021-25, and it
   made +$2,170/month in the fresh window. But it LOST in 2021-25 (PF 0.96, -$2,625) and in 2026 H1 (PF 0.42, -$2,656), placebo
   time p 0.07, DSR 0.07. A recent hot streak, not an edge.
2. **ML5 ATLAS filter**: better than all-ATLAS in Jul-Oct and fresh (+$270 / +$260) but cut -$3,845 in 2021-25 and -$2,648 in 2026 H1;
   random skips do as well (p 0.62). The neighbours did beat all-ATLAS overall, the main did not: noise, not skill (IC 0.06).
3. **ML2 daily boosting**: positive in both 2026 halves (PF 1.14 / 2.04) but lost 2021-25 and the fresh window, ES lost, and the
   depth-4 neighbour lost $5,560: a knife edge.

## Honest limits
- ES is a short check (Apr-Dec 2025 only); ML1 stood aside all of May 2025-Jan 2026 (its training folds showed no edge), so its ES
  2025 is $0. The ES-NQ spread feature could not be used; it switches on by itself when the PC's ES 2021-25 history lands.
- One feature set and one threshold rule per model (pre-registered). Trying more would be the overfitting this lane exists to avoid.
- Re-run (picks up new data automatically): `python -X utf8 research/foundry/s-ml/run_ml.py` (needs `pip install scikit-learn`).
