# POSEIDON lane A: risk cap options (day-poscap, research only)

Book: lane A first-of-day, E5 entry, after the Monday fix (the live lane), 43 real NQ tick days 2026-09-28..2026-11-25, 39 trades, 1 MNQ micro.
Stop $ per micro = (|fill − stop| + 0.25) × $2 + $1.90; median 65. A trade above the cap is SKIPPED (1 micro is the smallest size).
Eval sims: 5-day blocks of the real days resampled, 2,000 paths, lane A ALONE (no LIT / ATLAS), up to 60 trading days; MFFU Builder 25K (+$1,500 target, $1,000 EOD trailing) and 50K (+$3,000, $2,000).

| cap | trades | /week | win % | mean R | PF | net $ (43 days) | max DD | 25K pass / blown / days | 50K pass / blown / days |
|---|---|---|---|---|---|---|---|---|---|
| $50 | 15 | 1.74 | 53.3 | +0.58 | 2.89 | +$272 | $107 | 0.0% / 0.0% / - | 0.0% / 0.0% / - |
| $75 | 22 | 2.56 | 50.0 | +0.49 | 2.05 | +$400 | $285 | 2.1% / 0.1% / 55 | 0.0% / 0.0% / - |
| $100 | 23 | 2.67 | 47.8 | +0.42 | 1.7 | +$323 | $285 | 1.1% / 0.1% / 55 | 0.0% / 0.0% / - |
| $150 | 26 | 3.02 | 50.0 | +0.46 | 2.03 | +$606 | $285 | 17.0% / 0.3% / 49 | 0.1% / 0.0% / 54 |
| none (all) | 39 | 4.53 | 51.3 | +0.51 | 2.4 | +$2,931 | $542 | 91.1% / 7.3% / 18 | 77.0% / 0.3% / 35 |

## Read
- **The caps throw away the money.** ≤ $150 keeps 26 of 39 trades but only +$606 of the book's +$2,931: lane A's big winners are its wide-stop trades.
- **At $50 / $75 / $100 lane A alone almost never passes an eval in 60 days** (0-2%): too few trades, too little $. It also almost never blows one.
- **Uncapped 1 micro** passes a 25K 91% (blown 7%, ~18 days) and a 50K 77% (~35 days) AS MEASURED; that is the edge-is-real case. The size study (lanea_proof, writeup 2026-11-27) showed the same 1 micro at ZERO edge fails a third of 25K evals.
- So the cap is a safety knob, not a money knob: keep $50 while the forward ladder runs; the money case for a wider cap (or uncapped on a 50K) only opens if the forward gate proves the edge.
- Small sample (43 days, 39 trades). Research only: nothing here changes the lane, the ladder or a live setting.

Rerun: `python -X utf8 research/orderflow/poscap/run.py` (needs data/pc_days/<day>/of = branch of-days' research/orderflow/real_days).
