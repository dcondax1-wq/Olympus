# ATLAS NY-pre / London variants - RESULT 2026-11-28: REJECTED (all 3)
Pre-registered in DESIGN.md before running. Stored live-code trades re-weighted (costs in, $250 risk); numbers in results.json (run.py).
Note: trades/wk in results.json is overstated (divides by days with trades); real ATLAS rate is 5.1 / 4.3 / 3.4 a week (2021-25 / H1 / Jul-Oct).

| Variant | 2021-25 net / PF | Jan-Jun 2026 net / PF | Jul-Oct 2026 net / PF | Verdict |
|---|---|---|---|---|
| Today | +$15,162 / 1.09 | +$25,737 / 3.02 | +$8,228 / 2.73 | - |
| V1 EMA x1.25 08:00-09:30 | +$14,260 / 1.08 | +$25,671 / 3.01 | +$8,228 / 2.73 | worse or equal everywhere |
| V2 skip MACD+S/R London 02-05 | +$4,939 / 1.04 | +$15,982 / 2.74 | +$7,488 / 3.43 | loses $ in all 3 |
| V3 both | +$4,037 / 1.03 | +$15,916 / 2.72 | +$7,489 / 3.43 | loses $ in all 3 |

Why: V1 touches only 3 (H1) and 2 (Jul-Oct) trades, and 2021-25 NY-pre EMA (56 trades) loses money, so sizing up costs $900. The recent big NY-pre winners are in the Oct14-Nov26 fresh window, which is outside this data. V2 removes 232 / 25 / 11 trades that made about +$10.2k / +$9.8k / +$0.7k.
Funded 25K first payout (sessions to +$2,100, simplified): today 38 / 25 / 8; V1 41 / 25 / 8; V2 and V3 45 / 38 / 11 = slower.
Verdict: NO, as expected. Nothing changed, no live file touched. The fresh 4-trade NY-pre streak is 4 trades, not evidence.
For docs/TESTED_AND_REJECTED.md on landing: "ATLAS EMA x1.25 NY-pre / skip MACD+S/R London (2026-11-28, research/atlas/pre-2026-11-28): 0 of 3 pass."
